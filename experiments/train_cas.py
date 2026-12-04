"""Train the conventional ambient stack's models.

1. NLU (complaint category, zone, manager intent) - see ambientbas/nlu.py.
2. FDD classifier: labelled fault weeks are generated with EmuBAS (G36 control, BAS only, the same attention gate as all
   operators). Each training week carries four random faults drawn from the *closed-world* fault classes, i.e. the
   classes that occur in scenarios S1-S6, on random equipment and onset times. Training weeks never overlap a test week.
   At every hour, each unit (zone/VAV, AHU, chilled-water plant, hot-water plant) with recent detector events or
   complaints becomes a sample: features = counts of event kinds, residual signs and complaint kinds over 12 h plus
   context; label = category of the fault active on that unit, or "none".

python experiments/train_cas.py [--jobs 15]
"""
import argparse
import datetime as dt
import json
import multiprocessing as mp
import random
import zlib
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

WEEKS = ["2023-01-30", "2023-02-27", "2023-03-13", "2023-03-27", "2023-05-01", "2023-06-05", "2023-06-12", "2023-07-31",
         "2023-08-28", "2023-09-11", "2023-09-18", "2023-10-23", "2023-11-06", "2023-11-13", "2023-12-04"]
SEEDS = [11, 12, 13]
CONTROL = {"profile": "g36"}
TEST_STARTS = ["2023-07-10", "2023-08-14", "2023-05-15", "2023-01-16", "2023-10-09", "2023-06-19",
               "2023-07-24", "2023-02-06", "2023-04-17"]


def season(month):
    return "heat" if month in (11, 12, 1, 2, 3) else ("cool" if month in (6, 7, 8, 9) else "shoulder")


def make_faults(week: str, seed: int) -> list[dict]:
    from ambientbas.building import vav_of, zone_ids
    rng = random.Random(zlib.crc32(f"{week}|{seed}".encode()))
    start = dt.datetime.fromisoformat(week)
    sea = season(start.month)
    zones = zone_ids()
    ahus = ["AHU-1", "AHU-2", "AHU-3", "AHU-4"]
    menu = [
        ("sensor_drift", "zone_pt", lambda: {"rate_per_day": rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), "max_abs": 3.0}),
        ("sensor_bias", "zone_pt", lambda: {"bias": rng.choice([-2.0, -1.5, 1.5, 2.0])}),
        ("oa_damper_stuck", "ahu", lambda: {"position": rng.choice([0, 100])}),
        ("reheat_valve_stuck_open", "vav", lambda: {"force_temp": 26.0}),
        ("vav_damper_stuck", "vav", lambda: {"position": rng.choice([10, 15, 100])}),
        ("schedule_error_always_on", "ahu", dict),
        ("economizer_disabled", "ahu", dict),
        ("supply_fan_failure", "ahu", dict),
        ("setpoint_override", "zone", lambda: {"delta": rng.choice([-3.0, 3.0])}),
        ("pid_mistuning", "vav", lambda: {"multiplier": 8.0}),
        ("sat_reset_disabled", "ahu", lambda: {"setpoint": 12.8}),
        ("window_open", "zone", lambda: {"ach": rng.uniform(2.0, 3.0)}),
        ("indoor_pollutant_source", "zone", lambda: {"tvoc_mg_h": 3000}),
    ]
    if sea in ("cool", "shoulder"):
        menu += [("chiller_fouling", "chiller", lambda: {"ratio": 0.6}), ("cooling_coil_valve_stuck_closed", "ahu", dict)]
    if sea in ("heat", "shoulder"):
        menu += [("boiler_fouling", "boiler", lambda: {"ratio": 0.6}), ("heating_coil_valve_stuck_closed", "ahu", dict),
                 ("reheat_valve_stuck_closed", "vav", dict)]
    used_units, out = set(), []
    tries = 0
    while len(out) < 4 and tries < 100:
        tries += 1
        typ, tsel, par = rng.choice(menu)
        if tsel in ("zone_pt", "zone", "vav"):
            z = rng.choice(zones)
            unit = "Z:" + z[3:]
            target = f"{z}/ZN-T" if tsel == "zone_pt" else (z if tsel == "zone" else vav_of(z))
        elif tsel == "ahu":
            target = rng.choice(ahus)
            unit = "A:" + target
        elif tsel == "chiller":
            target, unit = "CH-1", "P:CHW"
        else:
            target, unit = "BLR-1", "P:HW"
        if unit in used_units:
            continue
        used_units.add(unit)
        onset = start + dt.timedelta(hours=7 + rng.randint(0, 3 * 24 + 5) // 1 * 1)
        f = {"type": typ, "target": target, "start": onset.isoformat(), "params": par()}
        if typ in ("chiller_fouling", "boiler_fouling"):
            f.update({"profile": "ramp", "ramp_s": 86400})
        if typ == "indoor_pollutant_source":
            f["duration"] = "2d"
        out.append(f)
    return out


def run_week(week: str):
    from ambientbas.runner import run_episode
    res = []
    for seed in SEEDS:
        out = ROOT / f"results/cas_train/{week}_{seed}"
        if (out / "result.json").exists():
            res.append(str(out))
            continue
        start = dt.datetime.fromisoformat(week)
        scn = {"name": f"T{week}_{seed}", "start": week, "end": (start + dt.timedelta(days=6)).date().isoformat(), "seed": seed,
               "injections": make_faults(week, seed), "operator_script": []}
        run_episode(scn, {"agent": "no_ai", "force_nbm": True, "control": CONTROL, "name": "train"}, out)
        res.append(str(out))
    return res


def pretrain_nbm(start: str):
    from ambientbas.runner import ALL_TIERS, ROOT as R, train_nbm
    train_nbm({"start": start}, ALL_TIERS, R / "results/nbm", CONTROL)
    return start


def build_dataset(dirs):
    from ambientbas.conventional import FEATURES, event_key, featurize, unit_of
    from ambientbas.nlu import NLU
    from ambientbas.technician import TYPE2CAT, inj_equipment
    nlu = NLU()
    X, y, g = [], [], []
    for gi, d in enumerate(sorted(dirs)):
        d = Path(d)
        evs = json.loads((d / "events.json").read_text())
        msgs = json.loads((d / "messages.json").read_text())
        injs = json.loads((d / "injections.json").read_text())
        hourly = json.loads((d / "hourly.json").read_text())
        ue = defaultdict(list)
        for e in evs:
            u, k = unit_of(e["equipment"]), event_key(e)
            if u and k:
                ue[u].append((dt.datetime.fromisoformat(e["time"]), k))
        um = defaultdict(list)
        for m in msgs:
            if m["channel"] != "occupant":
                continue
            cat, _ = nlu.category(m["text"])
            if cat in ("too_hot", "too_cold", "air_quality", "odour"):
                z = nlu.locate(m["text"])
                if z:
                    um[unit_of(z)].append((dt.datetime.fromisoformat(m["time"]), cat))
        faults = []
        for i in injs:
            if i["type"] not in TYPE2CAT:
                continue
            units = {unit_of(x) for x in inj_equipment(i["type"], i["target"])} - {None}
            faults.append((dt.datetime.fromisoformat(i["start"]), dt.datetime.fromisoformat(i["end"]) if i["end"] else None,
                           units, TYPE2CAT[i["type"]]))
        t0 = dt.datetime.fromisoformat(str(hourly[0]["t"]))
        oat = 15.0
        for h in range(len(hourly)):
            t = t0 + dt.timedelta(hours=h + 1)
            act = {}
            for u in set(ue) | set(um):
                e12 = [x for x in ue.get(u, []) if t - dt.timedelta(hours=12) <= x[0] < t]
                m12 = [x for x in um.get(u, []) if t - dt.timedelta(hours=12) <= x[0] < t]
                if e12 or len(m12) >= 3:
                    act[u] = (e12, m12)
            occ = t.weekday() < 6 and 6 <= t.hour < 22
            for u, (e12, m12) in act.items():
                lab = "none"
                for (a, b, units, cat) in faults:
                    if u in units and a <= t and (b is None or t <= b):
                        lab = cat
                        break
                X.append(featurize(u, e12, m12, t, oat, len(act), occ))
                y.append(lab)
                g.append(gi)
    return np.asarray(X, float), np.asarray(y), np.asarray(g)


def train(X, y, g):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import GroupKFold
    rep = {"n_samples": int(len(y)), "class_counts": {c: int((y == c).sum()) for c in sorted(set(y))}}
    pred = np.empty_like(y)
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, random_state=0)
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    rep["cv_accuracy"] = float((pred == y).mean())
    rep["cv_recall"] = {c: float((pred[y == c] == c).mean()) for c in sorted(set(y))}
    rep["cv_precision"] = {c: float((y[pred == c] == c).mean()) if (pred == c).any() else None for c in sorted(set(y))}
    m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, random_state=0).fit(X, y)
    return m, rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=15)
    a = ap.parse_args()
    from ambientbas import nlu
    print("NLU", nlu.train(), flush=True)
    ctx = mp.get_context("spawn")
    with ctx.Pool(a.jobs, maxtasksperchild=1) as pool:
        print("NBM", pool.map(pretrain_nbm, TEST_STARTS), flush=True)
    with ctx.Pool(a.jobs, maxtasksperchild=1) as pool:
        dirs = [d for r in pool.map(run_week, WEEKS) for d in r]
    X, y, g = build_dataset(dirs)
    m, rep = train(X, y, g)
    import pickle
    (ROOT / "results/cas").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/cas/fdd.pkl").write_bytes(pickle.dumps({"clf": m, "classes": list(m.classes_)}))
    (ROOT / "results/cas/fdd_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
