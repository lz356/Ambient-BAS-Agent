"""Ambient attention gate: cheap, always-on detectors that decide *when* the LLM should wake up.

Three families of detectors run on the BAS-observed present values at every 5-min sample:

1. Normal-behaviour models (NBM): one gradient-boosting regressor per monitored point, trained on a fault-free
   period preceding the episode (features: time of day, day type, schedule, weather). Persistent standardised
   residuals |z| > z_thr for ``persist`` samples raise an anomaly event.
2. Expert rules (APAR-style, on standard points): persistent zone temperature excursions, supply-air temperature
   deviation, after-hours fan operation, economizer and outdoor-air faults, simultaneous heating and cooling.
3. BAS alarm onsets and grid signals (demand-response onset, price spikes).

Each event carries the equipment it concerns, so it can be grouped with human messages about the same area.
"""
from __future__ import annotations

import datetime as dt
import math
import pickle
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .building import vav_of, zone_ids, zone_of_ahu

AHUS = ["AHU-1", "AHU-2", "AHU-3", "AHU-4"]


def monitored_points(tiers) -> list[str]:
    pts = []
    for a in AHUS:
        pts += [f"{a}/SA-T", f"{a}/MA-T", f"{a}/RA-T", f"{a}/OA-FRAC-CALC", f"{a}/SF-KW", f"{a}/SF-SPD", f"{a}/DSP"]
        if "advanced" in tiers:
            pts += [f"{a}/CCV-POS", f"{a}/HCV-POS"]
    for z in zone_ids():
        pts += [f"{z}/ZN-T", f"{vav_of(z)}/DA-F"]
        if "advanced" in tiers:
            pts += [f"{vav_of(z)}/RHV-POS", f"{vav_of(z)}/DMPR-POS"]
    pts += ["CHW-SYS/CHW-ST", "HW-SYS/HW-ST", "CH-1/KW", "CH-2/KW", "MTR/BLDG-ELEC-KW", "MTR/BLDG-GAS-KW"]
    if "advanced" in tiers:
        pts += ["MTR/HVAC-ELEC-KW", "BLR-1/GAS-KW"]
    return pts


def occupied_sched(t: dt.datetime) -> bool:
    h = t.hour + t.minute / 60
    if t.weekday() == 6:
        return False
    if t.weekday() == 5:
        return 6 <= h < 18
    return 6 <= h < 22


def bas_occupied(cmd: dict) -> bool:
    """The BAS's own occupancy mode (majority of AHUs) - knows holidays from the building calendar.

    AHU mode is 2 occupied, 1 night-cycle, 0 off; night cycling (common under G36 in hot weather) is not occupancy."""
    return sum(1 for a in AHUS if (cmd.get(f"{a}/OCC-MODE", 0.0) or 0.0) > 1.5) >= 2


class DayType:
    """Calendar day type, corrected by the BAS mode: a weekday on which the BAS never enters occupied mode is a holiday."""

    def __init__(self):
        self.day = None
        self.seen = False

    def update(self, t: dt.datetime, cmd: dict) -> tuple[float, float]:
        if t.date() != self.day:
            self.day, self.seen = t.date(), False
        if bas_occupied(cmd):
            self.seen = True
        h = t.hour + t.minute / 60
        wd, sat = float(t.weekday() < 5), float(t.weekday() == 5)
        if h >= 7.0 and not self.seen:
            wd = sat = 0.0          # holiday (behaves like a Sunday)
        return wd, sat


def features(t: dt.datetime, pv: dict, oat_hist: deque, cmd: dict | None = None, daytype: DayType | None = None) -> list[float]:
    h = t.hour + t.minute / 60
    oat = pv.get("WX/OA-T", math.nan)
    oat3 = float(np.nanmean(oat_hist)) if len(oat_hist) else oat
    cmd = cmd or {}
    wd, sat = daytype.update(t, cmd) if daytype is not None else (float(t.weekday() < 5), float(t.weekday() == 5))
    return [h, math.sin(2 * math.pi * h / 24), math.cos(2 * math.pi * h / 24), wd, sat,
            float(bas_occupied(cmd)), oat, oat3, pv.get("WX/OA-RH", math.nan),
            pv.get("WX/SOLAR", pv.get("WX/GHI-FC1H", math.nan))]


@dataclass
class Event:
    time: dt.datetime
    source: str            # nbm | rule | alarm | grid | message | heartbeat
    equip: str
    kind: str
    text: str
    severity: str = "medium"
    data: dict = field(default_factory=dict)

    def brief(self) -> dict:
        return {"time": self.time.strftime("%Y-%m-%d %H:%M"), "source": self.source, "equipment": self.equip,
                "kind": self.kind, "detail": self.text, "severity": self.severity}


# minimum physically meaningful deviation per point type (absolute, or relative to the 95th percentile if < 1)
ABS_MIN = {"RHV-POS": 20.0, "DMPR-POS": 25.0, "CCV-POS": 25.0, "HCV-POS": 25.0, "OA-FRAC-CALC": 25.0, "SF-SPD": 25.0,
           "SA-T": 2.0, "MA-T": 2.5, "RA-T": 1.5, "ZN-T": 1.5, "DSP": 100.0, "CHW-ST": 1.5, "HW-ST": 8.0,
           "DA-F": 0.4, "SF-KW": 0.3, "KW": 0.3, "GAS-KW": 0.4, "BLDG-ELEC-KW": 0.12, "BLDG-GAS-KW": 0.4, "HVAC-ELEC-KW": 0.2}


def schedule_transition(t: dt.datetime, margin_h: float = 1.5) -> bool:
    """True within margin_h after a start or around a stop of the occupancy schedule (hard to model)."""
    h = t.hour + t.minute / 60
    if t.weekday() == 6:
        return h < 8.0
    edges = [6.0, 18.0] if t.weekday() == 5 else [6.0, 22.0]
    if t.weekday() == 0:
        edges = [0.0] + edges
    return any(e - 0.5 <= h < e + margin_h for e in edges)


class NormalBehaviourModel:
    def __init__(self, points: list[str]):
        self.points = points
        self.models = {}
        self.sigma = {}
        self.p95 = {}

    def min_dev(self, p: str) -> float:
        suf = p.split("/", 1)[1]
        a = ABS_MIN.get(suf, 0.25)
        return a * max(self.p95.get(p, 1.0), 1e-3) if a < 1.0 else a

    @staticmethod
    def collect(v, buf: dict, oat_hist: deque):
        """Hook body to collect training data from a fault-free run."""
        t = v.t
        oat_hist.append(v.pv.get("WX/OA-T", math.nan))
        if "daytype" not in buf:
            buf["daytype"] = DayType()
        buf["X"].append(features(t, v.pv, oat_hist, v.cmd, buf["daytype"]))
        buf["Y"].append([v.pv.get(p, math.nan) for p in buf["points"]])

    def fit(self, X: np.ndarray, Y: np.ndarray):
        from sklearn.ensemble import HistGradientBoostingRegressor
        n = len(X)
        cut = int(n * 0.75)
        for j, p in enumerate(self.points):
            y = Y[:, j]
            ok = np.isfinite(y)
            if ok.sum() < 200 or np.nanstd(y) < 1e-6:
                continue
            m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31)
            idx = np.where(ok)[0]
            tr, va = idx[idx < cut], idx[idx >= cut]
            m.fit(X[tr], y[tr])
            r = y[va] - m.predict(X[va])
            sig = float(np.nanstd(r))
            m.fit(X[idx], y[idx])            # refit on all data, keep validation residual scale
            scale = max(sig, 0.02 * (np.nanpercentile(y, 95) - np.nanpercentile(y, 5)) + 1e-3)
            self.models[p], self.sigma[p] = m, scale
            self.p95[p] = float(np.nanpercentile(np.abs(y), 95))
        return self

    def predict_one(self, p: str, x: list[float]) -> float:
        return float(self.models[p].predict(np.asarray([x], dtype=float))[0])

    def save(self, path: Path):
        path.write_bytes(pickle.dumps(self))

    @staticmethod
    def load(path: Path) -> "NormalBehaviourModel":
        return pickle.loads(path.read_bytes())


def equip_of_point(p: str) -> str:
    return p.split("/")[0]


class SalienceGate:
    def __init__(self, nbm: NormalBehaviourModel | None, tiers, z_thr: float = 4.0, persist: int = 9,
                 cooldown_h: float = 12.0, use_nbm: bool = True, use_rules: bool = True):
        self.nbm = nbm if use_nbm else None
        self.tiers = tiers
        self.z_thr, self.persist = z_thr, persist
        self.cooldown = dt.timedelta(hours=cooldown_h)
        self.use_rules = use_rules
        self.oat_hist: deque = deque(maxlen=36)
        self.count = defaultdict(int)              # (key) -> consecutive samples
        self.last_fire: dict[str, dt.datetime] = {}
        self.prev_alarms: set = set()
        self.prev_dr = 0.0
        self.price_med = deque(maxlen=288 * 3)
        self.z_now: dict[str, float] = {}
        self.suppress: dict[str, dt.datetime] = {}  # equipment -> until (agent's own overrides)
        self.k = 0
        self.daytype = DayType()

    def suppress_equipment(self, equip: str, until: dt.datetime):
        self.suppress[equip] = max(until, self.suppress.get(equip, until))

    def _fire(self, t, key, ev: Event, out: list):
        last = self.last_fire.get(key)
        if last is not None and t - last < self.cooldown:
            return
        self.last_fire[key] = t
        out.append(ev)

    def _persist(self, key, cond: bool) -> bool:
        if cond:
            self.count[key] += 1
        else:
            self.count[key] = 0
        return self.count[key] == self.persist   # fire once on reaching persistence

    def _mode_change(self, cmd) -> bool:
        """Mute NBM for 1.5 h after the BAS mode changes (start-up / shut-down transients)."""
        occ = bas_occupied(cmd)
        if getattr(self, "_last_occ", None) is not None and occ != self._last_occ:
            self._mode_k = 18
        self._last_occ = occ
        self._mode_k = max(0, getattr(self, "_mode_k", 0) - 1)
        return self._mode_k > 0

    def _suppressed(self, t, equip) -> bool:
        u = self.suppress.get(equip)
        return u is not None and t < u

    def step(self, t: dt.datetime, pv: dict, cmd: dict, alarms: list[dict]) -> list[Event]:
        out: list[Event] = []
        self.k += 1
        self.oat_hist.append(pv.get("WX/OA-T", math.nan))
        g = lambda p: pv.get(p, math.nan)  # noqa: E731
        bldg_suppressed = self._suppressed(t, "building")
        # ---- 1. normal-behaviour models (evaluated every sample on persistence counters)
        x = features(t, pv, self.oat_hist, cmd, self.daytype)
        if self.nbm is not None and not schedule_transition(t) and not self._mode_change(cmd):
            if all(np.isfinite(x[:9])):
                X = np.asarray([x])
                for p, m in self.nbm.models.items():
                    y = g(p)
                    if not np.isfinite(y):
                        continue
                    yhat = float(m.predict(X)[0])
                    z = (y - yhat) / self.nbm.sigma[p]
                    self.z_now[p] = z
                    big = abs(y - yhat) >= self.nbm.min_dev(p)
                    eq = equip_of_point(p)
                    zone_eq = "ZN-" + eq[4:] if eq.startswith("VAV-") else eq
                    if self._suppressed(t, eq) or self._suppressed(t, zone_eq) or (bldg_suppressed and eq in ("MTR", "CH-1", "CH-2", "CHW-SYS")):
                        self.count[("nbm", p)] = 0
                        continue
                    if self._persist(("nbm", p), abs(z) > self.z_thr and big):
                        exp = y - z * self.nbm.sigma[p]
                        self._fire(t, f"nbm:{p}", Event(t, "nbm", eq, "anomaly",
                                   f"{p} = {y:.2f} but the normal-behaviour model expects {exp:.2f} (z = {z:+.1f}) for 45 min",
                                   "medium", {"point": p, "z": z}), out)
        # ---- 2. expert rules on standard points
        if self.use_rules:
            occ_cal = occupied_sched(t)
            for z in zone_ids():
                occ = (cmd.get(f"{z}/OCC-MODE", 0.0) or 0.0) > 0.5
                if self._suppressed(t, z):
                    continue
                T, hs, cs = g(f"{z}/ZN-T"), cmd.get(f"{z}/HTG-SP", 21.0), cmd.get(f"{z}/CLG-SP", 24.0)
                if self._persist(("hot", z), occ and T > cs + 1.5):
                    self._fire(t, f"hot:{z}", Event(t, "rule", z, "zone_too_warm", f"{z}/ZN-T {T:.1f} C > cooling SP {cs:.1f} + 1.5 K for 30 min"), out)
                if self._persist(("cold", z), occ and T < hs - 1.5):
                    self._fire(t, f"cold:{z}", Event(t, "rule", z, "zone_too_cold", f"{z}/ZN-T {T:.1f} C < heating SP {hs:.1f} - 1.5 K for 30 min"), out)
                v = vav_of(z)
                if "advanced" in self.tiers:
                    rh = g(f"{v}/RHV-POS")
                    if self._persist(("simhc", z), occ and rh > 40 and T > cs - 0.3):
                        self._fire(t, f"simhc:{z}", Event(t, "rule", v, "reheat_while_warm",
                                   f"{v}/RHV-POS {rh:.0f}% while zone is at {T:.1f} C (cooling SP {cs:.1f}) for 30 min"), out)
            for a in AHUS:
                if self._suppressed(t, a):
                    continue
                occ = (cmd.get(f"{a}/OCC-MODE", 0.0) or 0.0) > 1.5
                sat, sp, mat, rat, oaf, spd = g(f"{a}/SA-T"), cmd.get(f"{a}/SA-T-SP", math.nan), g(f"{a}/MA-T"), g(f"{a}/RA-T"), g(f"{a}/OA-FRAC-CALC"), g(f"{a}/SF-SPD")
                oat = g("WX/OA-T")
                on = spd == spd and spd > 0.05
                if self._persist(("satdev", a), on and occ and abs(sat - sp) > 2.0):
                    self._fire(t, f"satdev:{a}", Event(t, "rule", a, "sat_deviation", f"{a}/SA-T {sat:.1f} C vs SP {sp:.1f} C for 30 min", "high"), out)
                night = (not occ_cal) and (t.hour >= 23 or t.hour < 4)
                if self._persist(("afterhrs", a), on and night and spd > 0.3):
                    pass
                if self.count[("afterhrs", a)] == 18:       # 1.5 h of night operation
                    self._fire(t, f"afterhrs:{a}", Event(t, "rule", a, "after_hours_operation",
                               f"{a} supply fan running at {spd*100 if spd <= 1.5 else spd:.0f}% speed during unoccupied hours for 1.5 h"), out)
                if self._persist(("hotoa", a), on and occ and oat > rat + 2 and oaf > 50):
                    self._fire(t, f"hotoa:{a}", Event(t, "rule", a, "excess_outdoor_air_hot",
                               f"{a} OA fraction {oaf:.0f}% while OA-T {oat:.1f} C > RA-T {rat:.1f} C", "medium"), out)
                if self._persist(("noecon", a), on and occ and 10 < oat < rat - 4 and oaf < 25 and sat < mat - 2.0):
                    self._fire(t, f"noecon:{a}", Event(t, "rule", a, "economizer_not_used",
                               f"{a} mechanical cooling (MA-T {mat:.1f} -> SA-T {sat:.1f}) with OA-T {oat:.1f} C and OA fraction only {oaf:.0f}%"), out)
        # ---- 3. alarms and grid
        act = {a["id"]: a for a in alarms}
        for aid in set(act) - self.prev_alarms:
            a = act[aid]
            if aid.startswith("GRID"):
                continue
            if self._suppressed(t, a["equip"]):
                continue
            self._fire(t, f"alarm:{aid}", Event(t, "alarm", a["equip"], "bas_alarm", f"{aid}: {a['message']}", a["severity"]), out)
        self.prev_alarms = set(act)
        dr = g("GRID/DR-EVENT")
        if dr == dr and dr > 0.5 and self.prev_dr <= 0.5:
            out.append(Event(t, "grid", "GRID", "dr_event_start",
                             f"Utility demand-response event started; requested shed {g('GRID/DR-SHED-KW'):.0f} kW", "high"))
        if dr == dr:
            self.prev_dr = dr
        pr = g("GRID/PRICE")
        if pr == pr:
            if len(self.price_med) > 288 and pr > 2.5 * float(np.median(self.price_med)) and pr > 0.3:
                self._fire(t, "price", Event(t, "grid", "GRID", "price_spike", f"Electricity price spike: ${pr:.2f}/kWh", "medium"), out)
            self.price_med.append(pr)
        return out
