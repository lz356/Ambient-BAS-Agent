"""Truth-based evaluation (the agent never sees these values)."""
from __future__ import annotations

import datetime as dt
import math
from collections import deque

import numpy as np

from .building import zone_ids
from .technician import REPAIRABLE, TYPE2CAT, inj_equipment

BAND = (20.5, 24.5)          # fixed comfort band used for evaluation (independent of any set-point changes)


def _ok(x):
    return x is not None and isinstance(x, float) and math.isfinite(x)


class Collector:
    def __init__(self, dr_windows: list[tuple[dt.datetime, dt.datetime]] | None = None):
        self.disc_ph = 0.0             # person-hours with |PMV| > 0.5
        self.band_kh = 0.0             # occupied K.h outside the fixed band
        self.ppd_w = 0.0
        self.occ_h = 0.0
        self.p15 = deque(maxlen=3)
        self.peak15 = 0.0
        self.peak15_onpeak = 0.0
        self.dr_windows = dr_windows or []
        self.dr_kwh = 0.0
        self.dr_h = 0.0
        self.zone_disc: dict[str, float] = {z: 0.0 for z in zone_ids()}
        self.hourly: list[dict] = []
        self._acc = None

    def step(self, t: dt.datetime, truth: dict, dts: float = 300.0):
        h = dts / 3600.0
        e = truth.get("MTR/BLDG-ELEC-KW", math.nan)
        if _ok(e):
            self.p15.append(e)
            m = float(np.mean(self.p15))
            self.peak15 = max(self.peak15, m)
            if t.weekday() < 5 and 12 <= t.hour < 18:
                self.peak15_onpeak = max(self.peak15_onpeak, m)
            for a, b in self.dr_windows:
                if a <= t < b:
                    self.dr_kwh += e * h
                    self.dr_h += h
        for z in zone_ids():
            n = truth.get(f"{z}/OCC-COUNT", 0.0) or 0.0
            if not (n > 0.5):
                continue
            pmv, ppd, T = truth.get(f"{z}/PMV"), truth.get(f"{z}/PPD"), truth.get(f"{z}/ZN-T")
            if _ok(pmv) and abs(pmv) > 0.5:
                self.disc_ph += n * h
                self.zone_disc[z] += n * h
            if _ok(ppd):
                self.ppd_w += ppd * n * h
                self.occ_h += n * h
            if _ok(T):
                self.band_kh += max(0.0, BAND[0] - T, T - BAND[1]) * h
        hk = t.replace(minute=0, second=0)
        if self._acc is None or self._acc["t"] != hk:
            if self._acc is not None:
                self.hourly.append(self._acc)
            self._acc = {"t": hk, "elec_kw": 0.0, "n": 0, "disc_ph": 0.0}
        if _ok(e):
            self._acc["elec_kw"] += e
            self._acc["n"] += 1
        self._acc["disc_ph"] = self.disc_ph

    def summary(self) -> dict:
        return {"discomfort_person_h": self.disc_ph, "band_violation_kh": self.band_kh,
                "mean_ppd": self.ppd_w / self.occ_h if self.occ_h else math.nan,
                "peak15_kw": self.peak15, "peak15_onpeak_kw": self.peak15_onpeak,
                "dr_avg_kw": self.dr_kwh / self.dr_h if self.dr_h else math.nan}


def fault_metrics(injections: list[dict], orders: list[dict], end: dt.datetime) -> dict:
    """Per repairable injection: detected (work order on owning equipment while active), delay, category, repair time."""
    rows = []
    for inj in injections:
        if inj["type"] not in REPAIRABLE or inj.get("source") == "random_dummy":
            continue
        start = dt.datetime.fromisoformat(inj["start"])
        if start >= end:
            continue
        owners = inj_equipment(inj["type"], inj["target"])
        hit = None
        for o in orders:
            c = dt.datetime.fromisoformat(o["created"])
            if c > start and o["equipment"] in owners:
                if hit is None or c < dt.datetime.fromisoformat(hit["created"]):
                    hit = o
        # a repair counts only if the order was written after the fault started (no credit for lucky early dispatches)
        repaired = next((o for o in orders if any(f["id"] == inj["id"] for f in o["found"])
                         and dt.datetime.fromisoformat(o["created"]) > start), None)
        rows.append({
            "id": inj["id"], "type": inj["type"], "target": inj["target"], "start": inj["start"],
            "detected": hit is not None,
            "ttd_h": (dt.datetime.fromisoformat(hit["created"]) - start).total_seconds() / 3600 if hit else None,
            "category_ok": (hit["category"] == TYPE2CAT.get(inj["type"])) if hit else None,
            "repaired": repaired is not None,
            "ttr_h": (dt.datetime.fromisoformat(repaired["closed"]) - start).total_seconds() / 3600 if repaired else None,
        })
    n = len(rows)
    det = [r for r in rows if r["detected"]]
    false_wo = [o for o in orders if o["status"] == "no_fault_found"]
    return {"faults": rows, "n_faults": n, "detection_rate": len(det) / n if n else math.nan,
            "diagnosis_acc": (sum(1 for r in det if r["category_ok"]) / len(det)) if det else math.nan,
            "mean_ttd_h": float(np.mean([r["ttd_h"] for r in det])) if det else math.nan,
            "repair_rate": sum(1 for r in rows if r["repaired"]) / n if n else math.nan,
            "n_work_orders": len(orders), "false_dispatches": len(false_wo),
            "precision": (len(orders) - len(false_wo)) / len(orders) if orders else math.nan}


def message_metrics(inbox: dict, log: list[dict]) -> dict:
    occ = [m for m in inbox.values() if m.channel == "occupant"]
    replies = {}
    for a in log:
        if a["tool"] == "reply_to_message":
            mid = a["args"].get("message_id")
            if mid and mid not in replies:
                replies[mid] = dt.datetime.fromisoformat(a["time"])
    resp = [m for m in occ if m.id in replies]
    lat = [(replies[m.id] - m.time).total_seconds() / 60 for m in resp]
    th = [m for m in occ if m.truth_kind in ("hot", "cold")]
    zone_ok = [m for m in th if getattr(m, "agent_zone", None) == m.truth_zone]
    cat_map = {"hot": "too_hot", "cold": "too_cold", "stuffy": "air_quality", "odour": "odour", "offtopic": "not_hvac"}
    labelled = [m for m in occ if getattr(m, "agent_cat", None) is not None]
    cat_ok = [m for m in labelled if m.agent_cat == cat_map.get(m.truth_kind)]
    return {"n_occupant_msgs": len(occ), "n_thermal_msgs": len(th), "response_rate": len(resp) / len(occ) if occ else math.nan,
            "median_reply_min": float(np.median(lat)) if lat else math.nan,
            "zone_accuracy": len(zone_ok) / len(th) if th else math.nan,
            "category_accuracy": len(cat_ok) / len(labelled) if labelled else math.nan}
