"""Active functional tests: command an actuator for a short time and check that the plant responds.

This is what a commissioning agent does before calling a technician ("stroke the damper and watch the airflow").
Tests run for 20-30 min of simulated time with high-priority, self-expiring overrides, then return a verdict computed
from the BAS trend. Both the conventional stack (fixed mapping from diagnosis to test) and the LLM operator
(chooses whether and which test to run) use the same library.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field

import numpy as np

PRIORITY = 9          # above the AI (10) and the conventional stack (11, 12)

TESTS = {
    "vav_damper": "VAV box: command the damper fully open for 15 min, then to minimum for 15 min; airflow and damper "
                  "feedback should follow.",
    "vav_reheat": "VAV box: raise the zone heating set point for 15 min, then release it for 15 min; the reheat valve "
                  "should open and the discharge-air temperature should rise, then fall back.",
    "ahu_oa_damper": "AHU: command the outdoor-air damper fully open for 15 min, then closed for 15 min; damper feedback and "
                     "mixed-air temperature should follow (needs |OA-T - RA-T| >= 3 K).",
    "ahu_cooling_coil": "AHU: lower the supply-air set point by 3 K for 20 min; supply-air temperature and cooling-valve "
                        "position should follow.",
    "ahu_heating_coil": "AHU: raise the supply-air set point by 4 K for 20 min; supply-air temperature and heating-valve "
                        "position should follow.",
}


@dataclass
class Test:
    id: str
    equipment: str
    kind: str
    owner: str
    start: dt.datetime
    phases: list            # [(t_end, {point: value})]
    baseline: dict = field(default_factory=dict)
    samples: list = field(default_factory=list)   # (phase_index, {point: value})
    done: bool = False
    result: dict | None = None

    @property
    def end(self) -> dt.datetime:
        return self.phases[-1][0]


def _obs_points(kind: str, eq: str) -> list[str]:
    if kind == "vav_damper":
        return [f"{eq}/DMPR-POS", f"{eq}/DA-F", f"{eq}/DMPR-CMD"]
    if kind == "vav_reheat":
        return [f"{eq}/DA-T", f"{eq}/RHV-POS", f"{eq}/HTG-LOOP"]
    if kind == "ahu_oa_damper":
        return [f"{eq}/OAD-POS", f"{eq}/MA-T", f"{eq}/OA-T", f"{eq}/RA-T", f"{eq}/OAD-CMD"]
    if kind in ("ahu_cooling_coil", "ahu_heating_coil"):
        return [f"{eq}/SA-T", f"{eq}/SA-T-SP", f"{eq}/CCV-POS", f"{eq}/HCV-POS", f"{eq}/MA-T"]
    return []


def applicable(kind: str, eq: str) -> bool:
    if kind.startswith("vav_"):
        return eq.startswith("VAV-")
    if kind.startswith("ahu_"):
        return eq.startswith("AHU-")
    return False


class TestBench:
    def __init__(self):
        self.tests: list[Test] = []
        self.n = 0

    def busy(self, eq: str) -> bool:
        return any(not x.done and x.equipment == eq for x in self.tests)

    def start(self, v, gate, eq: str, kind: str, owner: str) -> dict:
        if kind not in TESTS:
            return {"status": "rejected", "why": f"unknown test; available: {sorted(TESTS)}"}
        if not applicable(kind, eq):
            return {"status": "rejected", "why": f"test {kind} does not apply to {eq}"}
        if eq not in v.cat.equipment:
            return {"status": "rejected", "why": f"unknown equipment {eq}"}
        if self.busy(eq):
            return {"status": "rejected", "why": "a test is already running on this equipment"}
        t = v.t
        g = lambda p: v.pv.get(p, v.cmd.get(p, math.nan))  # noqa: E731
        m15, m20 = dt.timedelta(minutes=15), dt.timedelta(minutes=20)
        if kind == "vav_damper":
            phases = [(t + m15, {f"{eq}/DMPR-CMD": 100.0}), (t + 2 * m15, {f"{eq}/DMPR-CMD": 0.0})]
        elif kind == "vav_reheat":
            z = "ZN-" + eq[4:]
            phases = [(t + m15, {f"{z}/ZN-T-ADJ": 3.0, f"{z}/OCC-HTG-SP": 22.5, f"{z}/OCC-CLG-SP": 26.5}), (t + 2 * m15, {})]
        elif kind == "ahu_oa_damper":
            phases = [(t + m15, {f"{eq}/OAD-CMD": 100.0}), (t + 2 * m15, {f"{eq}/OAD-CMD": 0.0})]
        elif kind == "ahu_cooling_coil":
            sat = g(f"{eq}/SA-T")
            sp = max(10.0, (sat if sat == sat else 13.0) - 3.0)
            phases = [(t + m20, {f"{eq}/SA-T-SP": sp})]
        else:
            sat = g(f"{eq}/SA-T")
            sp = min(22.0, (sat if sat == sat else 13.0) + 4.0)
            phases = [(t + m20, {f"{eq}/SA-T-SP": sp})]
        self.n += 1
        x = Test(f"FT{self.n:03d}", eq, kind, owner, t, phases)
        x.baseline = {p: g(p) for p in _obs_points(kind, eq)}
        # the first phase starts now; later phases are written when their predecessor ends (see step)
        tend0, w0 = phases[0]
        for p, val in w0.items():
            if p in v.cat.points:
                v._write(p, val, PRIORITY, "test", (tend0 - t).total_seconds())
        self.tests.append(x)
        gate.suppress_equipment(eq, x.end + dt.timedelta(minutes=45))
        if eq.startswith("VAV-"):
            gate.suppress_equipment("ZN-" + eq[4:], x.end + dt.timedelta(minutes=45))
        return {"status": "started", "test": x.id, "kind": kind, "equipment": eq,
                "result_at": x.end.strftime("%a %H:%M"), "procedure": TESTS[kind]}

    def step(self, v) -> list[Test]:
        """Call every sample: applies phase writes, records observations, returns tests that just finished."""
        t = v.t
        out = []
        for x in self.tests:
            if x.done:
                continue
            pi = next((i for i, (tend, _) in enumerate(x.phases) if t < tend), None)
            g = lambda p: v.pv.get(p, v.cmd.get(p, math.nan))  # noqa: E731
            if pi is not None:
                # (re)write the current phase so later phases start on time
                prev = x.phases[pi - 1][0] if pi > 0 else x.start
                if pi > 0 and t - prev < dt.timedelta(minutes=5):
                    for p, val in x.phases[pi][1].items():
                        if p in v.cat.points:
                            v._write(p, val, PRIORITY, "test", (x.phases[pi][0] - t).total_seconds())
                x.samples.append((pi, {p: g(p) for p in _obs_points(x.kind, x.equipment)}))
            else:
                x.samples.append((len(x.phases) - 1, {p: g(p) for p in _obs_points(x.kind, x.equipment)}))
                x.done = True
                for (_, w) in x.phases:
                    for p in w:
                        s = v.overrides.get(p)
                        if s:
                            s.pop(PRIORITY, None)
                x.result = evaluate(x)
                out.append(x)
        return out


def _last(x: Test, phase: int, p: str, n: int = 2) -> float:
    vals = [s[p] for (pi, s) in x.samples if pi == phase and p in s and s[p] is not None and np.isfinite(s[p])]
    return float(np.mean(vals[-n:])) if vals else math.nan


def evaluate(x: Test) -> dict:
    eq, k = x.equipment, x.kind
    r = {"test": x.id, "kind": k, "equipment": eq, "started": x.start.strftime("%a %H:%M")}
    f = lambda v: None if v != v else round(v, 2)  # noqa: E731
    if k == "vav_damper":
        pa, pb = _last(x, 0, f"{eq}/DMPR-POS"), _last(x, 1, f"{eq}/DMPR-POS")
        fa, fb = _last(x, 0, f"{eq}/DA-F"), _last(x, 1, f"{eq}/DA-F")
        r["observed"] = {"damper_pos_cmd100": f(pa), "damper_pos_cmd0": f(pb), "airflow_cmd100": f(fa), "airflow_cmd0": f(fb)}
        ok = (pa - pb) > 40 and fa > 1.3 * max(fb, 1e-3)
        r["verdict"] = "pass: damper and airflow follow the command" if ok else \
            f"FAIL: damper does not follow the command (feedback {f(pa)}% vs {f(pb)}%, airflow {f(fa)} vs {f(fb)} m3/s)"
    elif k == "vav_reheat":
        b = x.baseline.get(f"{eq}/DA-T", math.nan)
        ta, tb = _last(x, 0, f"{eq}/DA-T"), _last(x, 1, f"{eq}/DA-T")
        va, vb = _last(x, 0, f"{eq}/RHV-POS"), _last(x, 1, f"{eq}/RHV-POS")
        r["observed"] = {"DA-T_before": f(b), "DA-T_heating_commanded": f(ta), "DA-T_released": f(tb),
                         "valve_pos_heating_commanded": f(va), "valve_pos_released": f(vb)}
        rise = ta - b if b == b else math.nan
        if rise == rise and rise < 2.0 and (va != va or va < 20):
            r["verdict"] = "FAIL: no heating response when heating was commanded (valve stuck closed or no hot water)"
        elif b == b and b > 30 and tb > 30:
            r["verdict"] = "FAIL: discharge air stays hot when heating is not commanded (valve leaking or stuck open)"
        else:
            r["verdict"] = "pass: reheat responds to the command"
    elif k == "ahu_oa_damper":
        oa, ra = x.baseline.get(f"{eq}/OA-T", math.nan), x.baseline.get(f"{eq}/RA-T", math.nan)
        pa, pb = _last(x, 0, f"{eq}/OAD-POS"), _last(x, 1, f"{eq}/OAD-POS")
        ma, mb = _last(x, 0, f"{eq}/MA-T"), _last(x, 1, f"{eq}/MA-T")
        r["observed"] = {"OA-T": f(oa), "RA-T": f(ra), "OAD-POS_cmd100": f(pa), "OAD-POS_cmd0": f(pb), "MA-T_cmd100": f(ma), "MA-T_cmd0": f(mb)}
        if pa == pa and pb == pb and abs(pa - pb) < 25:
            r["verdict"] = f"FAIL: outdoor-air damper does not follow the command (feedback {f(pa)}% vs {f(pb)}%)"
        elif abs(oa - ra) < 3:
            r["verdict"] = "inconclusive for mixed-air response (OA-T close to RA-T); damper feedback follows the command"
        else:
            fa = (ma - ra) / (oa - ra)
            fb = (mb - ra) / (oa - ra)
            ok = fa - fb > 0.35
            r["observed"]["OA_fraction_cmd100"], r["observed"]["OA_fraction_cmd0"] = f(100 * fa), f(100 * fb)
            r["verdict"] = "pass: damper feedback and mixed-air temperature follow the command" if ok else \
                "FAIL: mixed-air temperature does not follow the damper command (damper or linkage, or MA/OA sensor)"
    else:
        sp = _last(x, 0, f"{eq}/SA-T-SP")
        b = x.baseline.get(f"{eq}/SA-T", math.nan)
        a = _last(x, 0, f"{eq}/SA-T")
        cv = _last(x, 0, f"{eq}/CCV-POS" if k == "ahu_cooling_coil" else f"{eq}/HCV-POS")
        r["observed"] = {"SA-T_before": f(b), "SA-T_test": f(a), "SA-T-SP_test": f(sp), "valve_pos_test": f(cv)}
        if k == "ahu_cooling_coil":
            ok = (b - a) >= 1.5 or abs(a - sp) < 0.8
            r["verdict"] = "pass: supply air follows the lower set point" if ok else \
                "FAIL: supply air does not cool when commanded (cooling valve, coil or chilled-water supply)"
        else:
            ma = _last(x, 0, f"{eq}/MA-T")
            if ma == ma and ma >= sp - 0.5:
                r["verdict"] = "inconclusive: mixed air is already warmer than the test set point"
            else:
                ok = (a - b) >= 2.0 or abs(a - sp) < 1.0
                r["verdict"] = "pass: supply air follows the higher set point" if ok else \
                    "FAIL: supply air does not heat when commanded (heating valve, coil or hot-water supply)"
    r["passed"] = r["verdict"].startswith("pass")
    return r
