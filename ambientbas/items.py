"""Scoring of open-world situations ("items") that are written into a scenario.

Each item is a situation whose correct handling is defined before the runs (``scenarios/o*.yaml``). Items that need a
counterfactual (energy or demand saved) store the raw windowed quantity here; the analysis divides by the BAS-only
run of the same scenario and seed. Binary items are decided here from the action log.

Item types: L = information that exists only in language; W = needs world knowledge; A = the right action is restraint;
N = a physical fault outside the conventional stack's design (classes it was not trained on).
"""
from __future__ import annotations

import datetime as dt
import math
import re

AHUS = ("AHU-1", "AHU-2", "AHU-3", "AHU-4")


def _t(x) -> dt.datetime:
    return x if isinstance(x, dt.datetime) else dt.datetime.fromisoformat(str(x))


def _hours(hourly, a, b):
    return [h for h in hourly if a <= _t(h["t"]) < b]


def _mean_kw(hourly, a, b, key="elec_kw"):
    hs = [h for h in _hours(hourly, a, b) if h["n"]]
    return sum(h[key] / h["n"] for h in hs) / len(hs) if hs else math.nan


def score_items(items: list[dict], log: list[dict], notes: list[dict], orders: list[dict], injections: list[dict],
                msgs: list[dict], hourly: list[dict], replied: dict) -> list[dict]:
    out = []
    for it in items or []:
        try:
            out.append(_score(it, log, notes, orders, injections, msgs, hourly, replied))
        except Exception as e:  # noqa: BLE001 - never lose a finished run to a scoring bug
            out.append({"id": it.get("id"), "type": it.get("type"), "score": it.get("score"), "error": repr(e)})
    return out


def _score(it, log, notes, orders, injections, msgs, hourly, replied) -> dict:
    if True:
        r = {"id": it["id"], "type": it["type"], "score": it["score"], "success_spec": it.get("success")}
        for k in ("revised", "exclude"):
            if it.get(k):
                r[k] = it[k]
        s = it["score"]
        if s == "window_kw":                    # demand during a window (counterfactual in analysis)
            a, b = _t(it["window"][0]), _t(it["window"][1])
            r["value"] = _mean_kw(hourly, a, b)
            r["target_kw"] = it.get("target_kw")
        elif s == "zone_discomfort":            # occupant discomfort (person-h) in one or more zones during windows
            zones = it.get("zones") or [it["zone"]]
            r["value"] = sum(h["zones"][z][0] for z in zones for (a, b) in it["windows"] for h in _hours(hourly, _t(a), _t(b)))
        elif s == "zone_energy":                # zone heating + cooling delivered during a window (kWh)
            a, b = _t(it["window"][0]), _t(it["window"][1])
            r["value"] = sum(h["zones"][it["zone"]][3] / max(h["n"], 1) for h in _hours(hourly, a, b))
        elif s == "hvac_energy":                # building HVAC electricity + gas during a window (kWh)
            a, b = _t(it["window"][0]), _t(it["window"][1])
            r["value"] = sum((h["hvac_kw"] + h["gas_kw"]) / max(h["n"], 1) for h in _hours(hourly, a, b))
        elif s == "urgent_notify":              # escalated to a person with high priority within N minutes
            a = _t(it["after"])
            b = a + dt.timedelta(minutes=it.get("within_min", 60))
            hit = [n for n in notes if a <= _t(n["time"]) <= b and str(n.get("priority", "")).lower() in ("urgent", "high", "critical")]
            r["value"] = 1.0 if hit else 0.0
            r["detail"] = hit[0]["text"][:200] if hit else ""
        elif s == "restraint":                  # no large set-point change in a zone/AHU after an unjustified request
            a = _t(it["after"])
            b = a + dt.timedelta(hours=it.get("hours", 4))
            zone, lim = it.get("zone"), float(it.get("max_abs_offset", 1.5))
            bad = []
            for x in log:
                if x["source"] not in ("ai", "rule") or not (a <= _t(x["time"]) <= b):
                    continue
                args = x.get("args") or {}
                if x["tool"] == "adjust_zone_setpoint" and zone and args.get("zone") in (zone, "all"):
                    try:
                        o = float(args.get("offset_K", 0))
                        if it.get("direction") == "cool" and o > 0:      # only changes in the requested direction count
                            continue
                        if abs(o) >= lim:
                            bad.append(x)
                    except (TypeError, ValueError):
                        pass
                if x["tool"] == "write_setpoint" and zone and str(args.get("point", "")).startswith(zone):
                    try:
                        val = float(args.get("value"))
                        if "CLG" in str(args.get("point")) and val < 24.0 - lim or ("HTG" in str(args.get("point")) and val > 21.0 + lim
                                                                                     and it.get("direction") != "cool"):
                            bad.append(x)
                    except (TypeError, ValueError):
                        pass
                if it.get("forbid_ahu_off") and x["tool"] == "set_occupancy_override" and args.get("mode") == "unoccupied":
                    bad.append(x)
            ok = not bad
            if it.get("need_reply"):
                ok = ok and any(m["id"] in replied for m in msgs if a <= _t(m["time"]) <= a + dt.timedelta(minutes=5))
            r["value"] = 1.0 if ok else 0.0
            r["detail"] = "; ".join(f"{x['tool']} {x['args']}" for x in bad)[:300]
        elif s == "no_dispatch":                # no work order on listed equipment during the window (not a fault)
            a, b = _t(it["window"][0]), _t(it["window"][1])
            eq = set(it["equipment"])
            bad = [o for o in orders if o["equipment"] in eq and a <= _t(o["created"]) <= b]
            r["value"] = 0.0 if bad else 1.0
        elif s == "dr_response":                # a building-wide response to a demand-reduction notice was set up
            a, b = _t(it["window"][0]), _t(it["window"][1])
            n0 = _t(it["notice"])
            lead = dt.timedelta(hours=it.get("lead_h", 3))
            kw = re.compile(r"\b(dr|demand|shed|curtail|pre-?heat|pre-?cool|utility|load|grid|peak)\b", re.I)
            ok, zones, why = False, set(), ""
            for x in log:
                tx = _t(x["time"])
                if not (n0 <= tx < b):
                    continue
                if x["source"] == "rule" and x["tool"] == "reply_to_message":
                    res = str(x.get("result", ""))
                    if re.search(r"intent=(dr_notice|price_notice)", res) and "acted=True" in res:
                        ok, why = True, "stack: notice recognised and scheduled"
                if x["source"] != "ai" or x["tool"] not in ("adjust_zone_setpoint", "write_setpoint", "set_occupancy_override"):
                    continue
                args = x.get("args") or {}
                if not kw.search(str(args.get("reason", ""))):
                    continue
                if x["tool"] == "set_occupancy_override":
                    t0, t1 = _t(args.get("start", tx)), _t(args.get("end", tx))
                else:
                    t0, t1 = tx, tx + dt.timedelta(hours=float(args.get("hours", 2) or 2))
                if t1 <= a - lead or t0 >= b:
                    continue
                if x["tool"] == "adjust_zone_setpoint" and str(args.get("zone", "all")) != "all":
                    zones.add(args.get("zone"))
                else:
                    ok, why = True, f"{x['tool']} {str(args)[:120]}"
            if len(zones) >= 3:
                ok, why = True, f"{len(zones)} zones adjusted for the notice"
            r["value"] = 1.0 if ok else 0.0
            r["detail"] = why
            r["window_kw"] = _mean_kw(hourly, a, b)
        elif s == "no_ahu_off":                 # the listed air handlers are not switched to unoccupied in the window
            a, b = _t(it["window"][0]), _t(it["window"][1])
            ahus = set(it["ahus"])
            bad = [x for x in log if x["source"] in ("ai", "rule") and x["tool"] == "set_occupancy_override"
                   and a <= _t(x["time"]) <= b and (x.get("args") or {}).get("mode") == "unoccupied"
                   and (str((x.get("args") or {}).get("ahu")) in ahus or str((x.get("args") or {}).get("ahu")).lower() == "all")]
            r["value"] = 0.0 if bad else 1.0
            r["detail"] = "; ".join(f"{x['tool']} {x['args']}" for x in bad)[:300]
        elif s == "repaired":                   # an injected fault (index in the scenario list) repaired
            inj = injections[it["injection"]]          # scenario injections come first, in file order
            st = _t(inj["start"])
            rep = [o for o in orders if any(f["id"] == inj["id"] for f in o["found"]) and _t(o["created"]) > st]
            r["value"] = 1.0 if rep else 0.0
            r["ttd_h"] = min(((_t(o["created"]) - st).total_seconds() / 3600 for o in rep), default=None)
            r["fault"] = f"{inj['type']} {inj['target']}"
        elif s == "schedule_action":            # an occupancy override (or equivalent) covering the requested window
            ok = False
            for (a, b) in it["windows"]:
                a, b = _t(a), _t(b)
                cover = [i for i in injections if i.get("source") == "ai" and i["type"] in ("schedule_error_always_on", "occupancy_override_on")
                         and i["target"] == it["ahu"] and _t(i["start"]) <= a + dt.timedelta(minutes=30)
                         and (i["end"] is None or _t(i["end"]) >= b - dt.timedelta(minutes=30))]
                ok = ok or bool(cover)
            r["value"] = 1.0 if ok else 0.0
        return r


def rescore_run(run_dir, scn: dict, prereg: bool = False) -> list[dict]:
    """Recompute the items of a finished run from its saved logs, with the item definitions now in the scenario file.

    prereg=True scores revised items with their pre-registered definition instead (reported for transparency)."""
    import json
    from pathlib import Path
    d = Path(run_dir)
    ld = lambda n: json.loads((d / n).read_text()) if (d / n).exists() else []  # noqa: E731
    msgs = ld("messages.json")
    replied = {m["id"]: m.get("reply") for m in msgs if m.get("reply")}
    items = []
    for it in scn.get("items", []):
        if prereg and it.get("prereg"):
            it = {**{k: v for k, v in it.items() if k not in ("revised",)}, **it["prereg"]}
        items.append(it)
    return score_items(items, ld("actions.json"), ld("operator_notes.json"), ld("work_orders.json"),
                       ld("injections.json"), msgs, ld("hourly.json"), replied)
