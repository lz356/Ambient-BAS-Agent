"""Conventional ambient stack (CAS): the strongest always-on operator one can build without a language model.

It is "ambient" in every sense used in the ambient-intelligence literature: it senses continuously, is triggered by
signals and acts without being asked. Layers (all deterministic or classically trained):

1. Control: the BAS runs ASHRAE Guideline 36 sequences (trim-and-respond resets of supply-air temperature, duct static
   pressure and chilled-water temperature) - configured in the BAS itself (``control.profile = g36``).
2. Reflexes (every 5 min): occupied-standby set points from occupancy sensors (G36), global temperature adjustment and
   chilled-water reset during demand-response signals, set-up during price spikes, pre-conditioning for scheduled events.
3. Detection: the same attention gate the LLM operator uses (normal-behaviour models, APAR-style rules, alarms, grid).
4. Diagnosis: a supervised fault classifier (gradient boosting) trained on labelled fault weeks of the closed-world
   fault classes; it maps the symptom pattern of a unit (events, residual signs, complaints) to a fault category or
   "none" (false alarm).
5. Confirmation: automated functional tests for actuator faults before dispatch (``ftest``).
6. Dispatch policy: persistence, de-duplication, no re-dispatch for 72 h after a "no fault found".
7. Language: trained complaint classifier + zone resolver, and an intent classifier with slot filling for manager
   messages (``nlu``); template replies; anything not understood is forwarded to the facility manager.

Modes: ``full`` (CAS alone), ``copilot`` (CAS does everything except language, which a reactive LLM copilot handles),
``advisor`` (reflexes, detection and diagnosis only; findings are handed to the LLM operator, which decides).
"""
from __future__ import annotations

import datetime as dt
import math
import pickle
import re
from collections import defaultdict, deque
from pathlib import Path

import numpy as np

from .building import vav_of, zone_ids
from .ftest import TestBench
from .salience import AHUS, Event, bas_occupied
from .tools import notify_operator, reply_to_message

ROOT = Path(__file__).resolve().parents[1]
FDD_PATH = ROOT / "results/cas/fdd.pkl"

RULE_KINDS = ["zone_too_warm", "zone_too_cold", "reheat_while_warm", "sat_deviation", "after_hours_operation",
              "excess_outdoor_air_hot", "economizer_not_used"]
NBM_SUFFIX = ["ZN-T", "DA-F", "RHV-POS", "DMPR-POS", "SA-T", "MA-T", "RA-T", "OA-FRAC-CALC", "SF-KW", "SF-SPD", "DSP",
              "CCV-POS", "HCV-POS", "CHW-ST", "HW-ST", "KW", "GAS-KW"]
ALARM_KEYS = ["FAN-FAIL", "LOW-FLOW", "FILTER", "HIGH-T", "LOW-T", "SAT-DEV", "ST-DEV", "FREEZE", "HIGH-CO2", "ALARM"]
MSG_KINDS = ["too_hot", "too_cold", "air_quality", "odour"]


def _feature_names() -> list[str]:
    f = [f"rule:{k}" for k in RULE_KINDS]
    f += [f"nbm:{s}:{sg}" for s in NBM_SUFFIX for sg in "+-"]
    f += [f"alarm:{k}" for k in ALARM_KEYS]
    f += [f"msg:{k}" for k in MSG_KINDS]
    f += ["unit:zone", "unit:ahu", "unit:chw", "unit:hw", "oat24", "hours_since_first", "n_units_active", "occupied"]
    return f


FEATURES = _feature_names()


def unit_of(equip: str) -> str | None:
    if equip.startswith(("ZN-", "VAV-")):
        return "Z:" + equip.split("-", 1)[1]
    if equip.startswith("AHU-"):
        return "A:" + equip
    if equip in ("CH-1", "CH-2", "CHW-SYS", "CT-1", "CW-SYS", "PCHWP-1", "CWP-1") or equip.startswith(("CH-", "CT-", "CHWP", "CWP")):
        return "P:CHW"
    if equip in ("BLR-1", "HW-SYS") or equip.startswith(("BLR", "HWP")):
        return "P:HW"
    return None


def event_key(e: dict) -> str | None:
    src, kind = e.get("source"), e.get("kind")
    if src == "rule" and kind in RULE_KINDS:
        return f"rule:{kind}"
    if src == "nbm":
        d = e.get("data") or {}
        p, z = d.get("point", ""), d.get("z", 0.0)
        suf = p.split("/", 1)[1] if "/" in p else ""
        if suf in NBM_SUFFIX:
            return f"nbm:{suf}:{'+' if z >= 0 else '-'}"
        return None
    if src == "alarm":
        txt = (e.get("detail") or e.get("text") or "").split(":")[0].upper()
        for k in ALARM_KEYS:
            if k in txt:
                return f"alarm:{k}"
        return "alarm:ALARM"
    return None


def featurize(unit: str, evs: list[tuple[dt.datetime, str]], msgs: list[tuple[dt.datetime, str]], t: dt.datetime,
              oat24: float, n_units_active: int, occupied: bool) -> list[float]:
    idx = {k: i for i, k in enumerate(FEATURES)}
    x = [0.0] * len(FEATURES)
    first = None
    for (te, k) in evs:
        if k in idx:
            x[idx[k]] += 1.0
        first = te if first is None or te < first else first
    for (tm, k) in msgs:
        if f"msg:{k}" in idx:
            x[idx[f"msg:{k}"]] += 1.0
        first = tm if first is None or tm < first else first
    x[idx["unit:zone"]] = float(unit.startswith("Z:"))
    x[idx["unit:ahu"]] = float(unit.startswith("A:"))
    x[idx["unit:chw"]] = float(unit == "P:CHW")
    x[idx["unit:hw"]] = float(unit == "P:HW")
    x[idx["oat24"]] = oat24 if oat24 == oat24 else 15.0
    x[idx["hours_since_first"]] = (t - first).total_seconds() / 3600 if first else 0.0
    x[idx["n_units_active"]] = float(n_units_active)
    x[idx["occupied"]] = float(occupied)
    return x


def dispatch_target(unit: str, category: str, evs_equip: list[str]) -> str:
    if unit.startswith("Z:"):
        z = unit[2:]
        return "ZN-" + z if category in ("sensor_fault", "window_or_envelope", "occupant_override", "indoor_pollutant_source") else "VAV-" + z
    if unit.startswith("A:"):
        return unit[2:]
    if unit == "P:CHW":
        ch = [e for e in evs_equip if e.startswith("CH-")]
        return max(set(ch), key=ch.count) if ch else "CH-1"
    if unit == "P:HW":
        return "BLR-1"
    return unit


SAFETY = re.compile(r"\b(gas|smoke|smoking|fire|burning|leak|leaking|flood|flooding|water|sparks?|carbon monoxide|co alarm)\b", re.I)

TEST_FOR = {("Z", "damper_stuck"): "vav_damper", ("Z", "valve_stuck_or_leaking"): "vav_reheat",
            ("A", "damper_stuck"): "ahu_oa_damper", ("A", "economizer_fault"): "ahu_oa_damper"}


class FDDModel:
    def __init__(self, path: Path = FDD_PATH):
        d = pickle.loads(path.read_bytes())
        self.clf, self.classes = d["clf"], list(d["classes"])

    def predict(self, x: list[float]) -> tuple[str, float, dict]:
        p = self.clf.predict_proba(np.asarray([x], float))[0]
        order = np.argsort(-p)
        best = None
        for i in order:
            c = self.classes[i]
            if c != "none":
                best = (c, float(p[i]))
                break
        pn = float(p[self.classes.index("none")]) if "none" in self.classes else 0.0
        return best[0], best[1], {"p_none": pn, "top": [(self.classes[i], round(float(p[i]), 2)) for i in order[:3]]}


class ConventionalStack:
    name = "cas"

    def __init__(self, mode: str = "full", fdd: FDDModel | None = None, nlu=None, use_ft: bool = True,
                 p_dispatch: float = 0.5, standby: bool = True, complaint_offsets: bool = True):
        self.mode = mode
        self.fdd = fdd
        self.nlu = nlu
        self.use_ft = use_ft
        self.p_dispatch = p_dispatch
        self.standby_on = standby
        self.complaint_on = complaint_offsets
        self.unit_events: dict[str, deque] = defaultdict(lambda: deque(maxlen=400))
        self.unit_equip: dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.unit_msgs: dict[str, deque] = defaultdict(lambda: deque(maxlen=200))
        self.candidate: dict[str, tuple[dt.datetime, str, float]] = {}
        self.blocked: dict[str, dt.datetime] = {}
        self.pending_test: dict[str, tuple[str, str]] = {}      # test id -> (unit, category)
        self.findings: list[dict] = []
        self.out_events: list[Event] = []
        self.vacant_since: dict[str, dt.datetime | None] = {}
        self.dr_active = False
        self.price_until: dt.datetime | None = None
        self.windows: list[dict] = []                            # scheduled from manager messages
        self.recent_thermal: list[tuple[dt.datetime, str, str]] = []
        self.budget = False
        self.oat = deque(maxlen=288)
        self.last_eval = None
        self.n_fb = 0
        self.stats_ = {"dispatches": 0, "tests": 0, "tests_failed": 0, "forwarded": 0, "intents_acted": 0,
                       "complaint_offsets": 0, "findings": 0}

    # ------------------------------------------------------------------ main loop
    def on_step(self, t, msgs, events, ctx):
        v = ctx.v
        self.oat.append(v.pv.get("WX/OA-T", math.nan))
        for e in events:
            u = unit_of(e.equip)
            if u is None:
                continue
            k = event_key(dict(e.brief(), data=e.data))
            if k is None:
                continue
            self.unit_events[u].append((t, k))
            self.unit_equip[u].append(e.equip)
            if k.startswith("alarm:FAN-FAIL") and self.mode != "advisor":
                self._dispatch(ctx, u, "fan_failure", 0.99, t, reason=e.text)
        if self.mode == "full":
            for m in msgs:
                ctx.inbox[m.id] = m
                self._message(m, t, ctx)
        self._reflexes(t, ctx)
        # functional tests
        if hasattr(ctx, "bench"):
            for x in ctx.bench_done.get("cas", []):
                self._test_result(x, t, ctx)
            ctx.bench_done["cas"] = []
        # technician feedback -> block re-dispatch
        for f in ctx.tech.feedback[self.n_fb:]:
            u = unit_of(f["equipment"])
            if u and "no fault" in f["result"].lower():
                self.blocked[u] = t + dt.timedelta(hours=72)
        self.n_fb = len(ctx.tech.feedback)
        if self.fdd is not None and (self.last_eval is None or t - self.last_eval >= dt.timedelta(minutes=60)):
            self.last_eval = t
            self._diagnose(t, ctx)
        out, self.out_events = self.out_events, []
        return out

    # ------------------------------------------------------------------ language (conventional NLU)
    def note_message_zone(self, m, zone, cat, t):
        if zone and cat in MSG_KINDS:
            self.unit_msgs[unit_of(zone)].append((t, cat))

    def _message(self, m, t, ctx):
        if m.channel == "operator":
            intent, p = self.nlu.intent_of(m.text)
            win = None
            from .nlu import parse_window
            win = parse_window(m.text, t)
            zone = self.nlu.locate(m.text)
            acted = False
            if p >= 0.35 and intent in ("dr_notice", "price_notice") and win:
                self.windows.append({"kind": "dr" if intent == "dr_notice" else "price", "start": win[0], "end": win[1]})
                acted = True
            elif p >= 0.35 and intent == "meeting_notice" and win and zone:
                self.windows.append({"kind": "meeting", "zone": zone, "start": win[0], "end": win[1]})
                acted = True
            elif p >= 0.35 and intent == "budget_notice":
                self.budget = True
                acted = True
            if acted:
                self.stats_["intents_acted"] += 1
                reply_to_message(ctx, m.id, f"Noted ({intent.replace('_', ' ')}); the building automation has been scheduled accordingly.")
            else:
                self.stats_["forwarded"] += 1
                reply_to_message(ctx, m.id, "Logged; forwarded to the facility team.")
                notify_operator(ctx, f"[CAS] manager message not handled automatically: {m.text}")
            ctx.record("reply_to_message", {"message_id": m.id}, f"intent={intent} p={p:.2f} acted={acted}", "rule")
            return
        if SAFETY.search(m.text):          # keyword safety escalation, as any ticketing system would have
            notify_operator(ctx, f"[CAS] possible safety issue reported: {m.text}", "high")
            self.stats_["forwarded"] += 1
        cat, p = self.nlu.category(m.text)
        zone = self.nlu.locate(m.text) if cat != "not_hvac" else None
        m.agent_zone, m.agent_cat = zone, cat
        self.note_message_zone(m, zone, cat, t)
        txt = "Thank you, your request has been logged."
        if cat in ("too_hot", "too_cold") and zone:
            kind = "hot" if cat == "too_hot" else "cold"
            self.recent_thermal = [r for r in self.recent_thermal if (t - r[0]).total_seconds() < 7200] + [(t, zone, kind)]
            n = sum(1 for r in self.recent_thermal if r[1] == zone and r[2] == kind)
            T = ctx.v.pv.get(f"{zone}/ZN-T", math.nan)
            hs, cs = ctx.v.cmd.get(f"{zone}/HTG-SP", 21.0), ctx.v.cmd.get(f"{zone}/CLG-SP", 24.0)
            confirmed = (kind == "hot" and T >= cs - 0.5) or (kind == "cold" and T <= hs + 0.5)
            if self.complaint_on and (confirmed or n >= 2):
                cur = ctx.v._override_value(f"{zone}/ZN-T-ADJ", 0.0) if hasattr(ctx.v, "_override_value") else 0.0
                new = max(-2.0, min(2.0, cur + (-1.0 if kind == "hot" else 1.0)))
                ctx.v._write(f"{zone}/ZN-T-ADJ", new, 11, "rule", 4 * 3600.0)
                ctx.record("adjust_zone_setpoint", {"zone": zone, "offset_K": new}, "complaint rule", "rule")
                self.stats_["complaint_offsets"] += 1
                self.recent_thermal = [r for r in self.recent_thermal if r[1] != zone]
                txt = "Thank you - we have adjusted the temperature in your area slightly for the next few hours."
        elif cat in ("air_quality", "odour", "not_hvac"):
            self.stats_["forwarded"] += 1
            notify_operator(ctx, f"[CAS] occupant message ({cat}): {m.text}")
        reply_to_message(ctx, m.id, txt)
        ctx.record("reply_to_message", {"message_id": m.id}, f"cat={cat} zone={zone}", "rule")

    # ------------------------------------------------------------------ reflexes
    def _reflexes(self, t, ctx):
        v = ctx.v
        oat24 = float(np.nanmean(self.oat)) if len(self.oat) else 15.0
        cooling = oat24 > 12.0
        dr = (v.pv.get("GRID/DR-EVENT", 0.0) or 0.0) > 0.5
        pr = v.pv.get("GRID/PRICE", math.nan)
        sched = [w for w in self.windows if w["start"] - dt.timedelta(hours=1) <= t < w["end"]]
        dr_win = any(w["kind"] == "dr" and w["start"] <= t < w["end"] for w in sched) or dr
        precool = cooling and any(w["kind"] == "dr" and w["start"] - dt.timedelta(hours=1) <= t < w["start"] for w in sched)
        price_win = any(w["kind"] == "price" and w["start"] <= t < w["end"] for w in sched)
        if pr == pr:
            med = getattr(self, "_pmed", deque(maxlen=864))
            self._pmed = med
            if len(med) > 288 and pr > 2.5 * float(np.median(med)) and pr > 0.3:
                price_win = True
            med.append(pr)
        exp = 20 * 60.0
        for z in zone_ids():
            occ = (v.cmd.get(f"{z}/OCC-MODE", 0.0) or 0.0) > 0.5
            pir = v.pv.get(f"{z}/ZN-OCC", 1.0)
            if occ and pir == pir and pir < 0.5:
                self.vacant_since[z] = self.vacant_since.get(z) or t
            else:
                self.vacant_since[z] = None
            dc = dh = 0.0
            vs = self.vacant_since.get(z)
            if self.standby_on and vs is not None and t - vs >= dt.timedelta(minutes=30):
                s = 1.5 if self.budget else 1.0
                dc, dh = dc + s, dh - s
            if dr_win:
                if cooling:
                    dc += 2.0
                else:
                    dh -= 2.0
            elif precool:
                dc -= 1.0
            if price_win and cooling:
                dc += 1.0
            if any(w["kind"] == "meeting" and w.get("zone") == z for w in sched):
                dc, dh = min(dc, 0.0) - 1.0, max(dh, 0.0)
            if dc or dh:
                v._write(f"{z}/OCC-CLG-SP", min(26.5, max(22.5, 24.0 + dc)), 12, "cas", exp)
                v._write(f"{z}/OCC-HTG-SP", min(22.5, max(19.5, 21.0 + dh)), 12, "cas", exp)
        if dr_win and cooling:
            v._write("CHW-SYS/CHW-ST-SP", 8.2, 12, "cas", exp)
        self.dr_active = dr_win

    # ------------------------------------------------------------------ diagnosis and dispatch
    def _diagnose(self, t, ctx):
        win = dt.timedelta(hours=12)
        active = {}
        for u, dq in self.unit_events.items():
            evs = [(te, k) for (te, k) in dq if t - te <= win]
            msgs = [(tm, k) for (tm, k) in self.unit_msgs.get(u, []) if t - tm <= win]
            if evs or len(msgs) >= 3:
                active[u] = (evs, msgs)
        for u, dq in self.unit_msgs.items():
            if u in active:
                continue
            msgs = [(tm, k) for (tm, k) in dq if t - tm <= win]
            if len(msgs) >= 3:
                active[u] = ([], msgs)
        oat24 = float(np.nanmean(self.oat)) if len(self.oat) else 15.0
        occ = bas_occupied(ctx.v.cmd)
        for u, (evs, msgs) in active.items():
            x = featurize(u, evs, msgs, t, oat24, len(active), occ)
            cat, p, info = self.fdd.predict(x)
            if p < self.p_dispatch or info["p_none"] > p:
                self.candidate.pop(u, None)
                continue
            prev = self.candidate.get(u)
            if prev is None or prev[1] != cat:
                self.candidate[u] = (t, cat, p)
                continue
            if t - prev[0] < dt.timedelta(minutes=55):
                continue
            self._dispatch(ctx, u, cat, p, t, info=info)

    def _dispatch(self, ctx, u, cat, p, t, reason="", info=None):
        if u in self.blocked and t < self.blocked[u]:
            return
        eq = dispatch_target(u, cat, list(self.unit_equip.get(u, [])))
        if any(o.status == "open" and unit_of(o.equipment) == u for o in ctx.tech.orders):
            return
        if any(pu == u for (pu, _) in self.pending_test.values()):
            return
        finding = {"time": t.isoformat(), "unit": u, "equipment": eq, "category": cat, "p": round(p, 2),
                   "evidence": sorted(set(k for (_, k) in self.unit_events.get(u, [])))[:8], "reason": reason[:200]}
        if self.mode == "advisor":
            last = next((f for f in reversed(self.findings) if f["unit"] == u and f["category"] == cat), None)
            if last and t - dt.datetime.fromisoformat(last["time"]) < dt.timedelta(hours=12):
                return
            self.findings.append(finding)
            self.stats_["findings"] += 1
            self.out_events.append(Event(t, "fdd", eq, "fdd_diagnosis",
                                         f"Conventional FDD classifier suggests '{cat}' on {eq} (p = {p:.2f}); "
                                         f"evidence: {', '.join(finding['evidence'])}", "medium", {"p": p, "category": cat}))
            return
        tk = TEST_FOR.get((u[0], cat))
        if self.use_ft and tk and hasattr(ctx, "bench") and u not in self.blocked:
            res = ctx.bench.start(ctx.v, ctx.gate, eq, tk, "cas")
            if res.get("status") == "started":
                self.pending_test[res["test"]] = (u, cat)
                self.stats_["tests"] += 1
                ctx.record("run_functional_test", {"equipment": eq, "test": tk}, res, "rule")
                return
        self._write_order(ctx, u, eq, cat, p, t, finding)

    def _write_order(self, ctx, u, eq, cat, p, t, finding, note=""):
        wo = ctx.tech.submit(t, eq, cat, f"[CAS-FDD p={p:.2f}] {', '.join(finding['evidence'])} {note}".strip(), "normal", "rule")
        ctx.record("create_work_order", {"equipment": eq, "category": cat}, wo.id, "rule")
        self.stats_["dispatches"] += 1
        self.candidate.pop(u, None)

    def _test_result(self, x, t, ctx):
        u, cat = self.pending_test.pop(x.id, (None, None))
        if u is None:
            return
        r = x.result
        ctx.record("functional_test_result", {"test": x.id, "equipment": x.equipment}, r["verdict"], "rule")
        if r["passed"]:
            self.blocked[u] = t + dt.timedelta(hours=24)          # actuator works: do not dispatch on this symptom today
            self.candidate.pop(u, None)
        else:
            self.stats_["tests_failed"] += 1
            self._write_order(ctx, u, x.equipment, cat, 0.9, t, {"evidence": [r["verdict"][:80]]})

    def stats(self):
        return dict(self.stats_)
