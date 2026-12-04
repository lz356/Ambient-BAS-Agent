"""Tools exposed to the LLM operator, with a safety envelope (guardrails) on every write."""
from __future__ import annotations

import datetime as dt
import json
import math
from collections import deque
from typing import Any

import numpy as np

from .building import vav_of, zone_ids, zone_of_ahu
from .technician import CATEGORIES

HIDDEN_SUFFIX = ("HOT-CALLS", "COLD-CALLS", "TS-VOTE", "PMV", "PPD", "OCCUPANTS")

# safety envelope: point suffix -> (min, max); every write is temporary (priority 10, expiry)
ENVELOPE = {
    "ZN-T-ADJ": (-2.0, 2.0), "OCC-CLG-SP": (22.5, 26.5), "OCC-HTG-SP": (19.5, 22.5),
    "SA-T-SP": (12.0, 18.0), "DSP-SP": (125.0, 400.0), "CHW-ST-SP": (5.5, 10.0), "HW-ST-SP": (60.0, 82.2),
}
MAX_HOURS = 12.0
MAX_WRITES_PER_INVOCATION = 8


def r3(x):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return round(float(x), 2)


class ToolContext:
    """Everything a tool call may touch. Created by the runner, shared by all agents."""

    def __init__(self, v, hist: dict[str, deque], gate, tech, tiers, log, use_memory=True):
        self.v, self.hist, self.gate, self.tech, self.tiers = v, hist, gate, tech, tiers
        self.log = log                        # list of action records (for metrics)
        self.use_memory = use_memory
        self.notes: dict[str, str] = {}
        self.inbox: dict[str, Any] = {}       # message id -> Message
        self.replied: dict[str, str] = {}
        self.operator_notes: list[dict] = []
        self.writes_this_inv = 0
        self.guardrail_rejections = 0
        self.current_invocation = None
        self.test_log: list[dict] = []

    # ------------------------------------------------------------- helpers
    @property
    def t(self) -> dt.datetime:
        return self.v.t

    def visible(self, pid: str) -> bool:
        p = self.v.cat.points.get(pid)
        if p is None or p.kind == "truth" or pid.endswith(HIDDEN_SUFFIX):
            return False
        return p.tier in self.tiers or pid.startswith("GRID/")

    def val(self, pid: str):
        if not self.visible(pid):
            return None
        if pid in self.v.cmd and self.v.cat.points[pid].kind in ("setpoint", "command", "virtual", "status"):
            return r3(self.v.cmd.get(pid))
        return r3(self.v.pv.get(pid))

    def record(self, tool, args, result, source):
        self.log.append({"time": self.t.isoformat(), "tool": tool, "args": args, "result": str(result)[:300],
                         "source": source, "invocation": self.current_invocation})


# ------------------------------------------------------------- tool implementations
def get_building_overview(c: ToolContext) -> dict:
    g = c.val
    out = {"time": c.t.strftime("%a %Y-%m-%d %H:%M"),
           "weather": {k: g(f"WX/{k}") for k in ("OA-T", "OA-RH", "OA-T-FC6H", "OA-T-FC24H")},
           "meters": {k: g(f"MTR/{k}") for k in ("BLDG-ELEC-KW", "HVAC-ELEC-KW", "BLDG-GAS-KW", "BLDG-DMD-15", "PEAK-DMD-DAY")},
           "grid": {k: g(f"GRID/{k}") for k in ("PRICE", "TOU-PERIOD", "DR-EVENT", "DR-SHED-KW", "CO2-INT")},
           "plant": {"CHW-ST": g("CHW-SYS/CHW-ST"), "CHW-ST-SP": g("CHW-SYS/CHW-ST-SP"), "HW-ST": g("HW-SYS/HW-ST"),
                     "CH-1/KW": g("CH-1/KW"), "CH-2/KW": g("CH-2/KW")},
           "ahus": {a: {k: g(f"{a}/{k}") for k in ("OCC-MODE", "SF-SPD", "SA-T", "SA-T-SP", "MA-T", "RA-T", "OA-FRAC-CALC", "ECON-EN", "SF-KW")}
                    for a in ("AHU-1", "AHU-2", "AHU-3", "AHU-4")},
           "zones": {z: [g(f"{z}/ZN-T"), g(f"{z}/HTG-SP"), g(f"{z}/CLG-SP")] for z in zone_ids()},
           "zones_format": "[ZN-T, HTG-SP, CLG-SP]",
           "active_alarms": [a["id"] for a in c.v.alarms.active()][:15]}
    return out


def get_zone_status(c: ToolContext, zone: str) -> dict:
    if not zone.startswith("ZN-"):
        zone = "ZN-" + zone.replace("VAV-", "")
    if zone not in zone_ids():
        return {"error": f"unknown zone {zone}; valid: {zone_ids()}"}
    v = vav_of(zone)
    a = zone_of_ahu(zone)
    pts = [f"{zone}/{k}" for k in ("ZN-T", "HTG-SP", "CLG-SP", "OCC-HTG-SP", "OCC-CLG-SP", "ZN-T-ADJ", "OCC-MODE", "ZN-RH", "ZN-CO2",
                                   "ZN-TVOC", "ZN-PM25", "ZN-OCC", "OCC-COUNT", "WIN-STS", "ZN-DBA")]
    pts += [f"{v}/{k}" for k in ("DA-T", "DA-F", "DA-F-SP", "DMPR-CMD", "DMPR-POS", "RHV-POS", "CLG-LOOP", "HTG-LOOP", "ZN-MODE", "LOW-FLOW-ALM")]
    pts += [f"{a}/{k}" for k in ("SA-T", "SA-T-SP", "SF-SPD", "OCC-MODE")]
    d = {p: c.val(p) for p in pts if c.visible(p)}
    d["recent_messages_about_area"] = [m.brief() for m in list(c.inbox.values())[-40:] if getattr(m, "agent_zone", None) == zone][-5:]
    ov = {p: {pr: o.value for pr, o in s.items()} for p, s in c.v.overrides.items() if p.startswith((zone, v)) and s}
    if ov:
        d["active_overrides"] = ov
    return d


def get_equipment_status(c: ToolContext, equipment: str) -> dict:
    pts = [p for p in c.v.cat.points if p.split("/")[0] == equipment and c.visible(p)]
    if not pts:
        return {"error": f"no visible points for equipment '{equipment}'"}
    return {p: c.val(p) for p in sorted(pts)[:80]}


def read_points(c: ToolContext, points: list[str]) -> dict:
    out = {}
    for p in (points or [])[:40]:
        out[p] = c.val(p) if c.visible(p) else "unknown or not available"
    return out


def get_trend(c: ToolContext, points: list[str], hours: float = 24) -> dict:
    hours = max(1.0, min(float(hours or 24), 72.0))
    n = int(hours * 12)
    out = {}
    for p in (points or [])[:8]:
        if not c.visible(p) or p not in c.hist:
            out[p] = "no trend available"
            continue
        arr = np.array(list(c.hist[p])[-n:], dtype=float)
        if arr.size == 0 or not np.isfinite(arr).any():
            out[p] = "no data"
            continue
        step = max(1, len(arr) // 24)             # <= 24 samples
        samp = [r3(np.nanmean(arr[i:i + step])) for i in range(0, len(arr), step)]
        out[p] = {"hours": hours, "every_min": step * 5, "values": samp, "min": r3(np.nanmin(arr)), "max": r3(np.nanmax(arr)),
                  "mean": r3(np.nanmean(arr)), "last": r3(arr[-1])}
    return out


def get_anomalies(c: ToolContext) -> dict:
    z = sorted(((p, s) for p, s in c.gate.z_now.items() if c.visible(p)), key=lambda x: -abs(x[1]))[:12]
    return {"largest_deviations_from_normal_behaviour_model": [{"point": p, "z": round(s, 1), "value": c.val(p)} for p, s in z],
            "active_alarms": c.v.alarms.active()[:15],
            "note": "z = (observed - expected)/sigma; |z|>4 is unusual. Your own overrides also cause deviations."}


def _write(c: ToolContext, pid: str, value: float, hours: float, reason: str, source: str) -> dict:
    suf = pid.split("/", 1)[1] if "/" in pid else pid
    if suf not in ENVELOPE or pid not in c.v.cat.points:
        c.guardrail_rejections += 1
        return {"status": "rejected", "why": f"{pid} is not in the set of AI-writable set points {sorted(ENVELOPE)}; ask the operator."}
    lo, hi = ENVELOPE[suf]
    try:
        value = float(value)
        hours = float(hours or 4)
    except (TypeError, ValueError):
        return {"status": "rejected", "why": "value/hours must be numbers"}
    if not (lo <= value <= hi):
        c.guardrail_rejections += 1
        return {"status": "rejected", "why": f"value {value} outside safety envelope [{lo}, {hi}] for {suf}; needs human approval (notify_operator)."}
    if hours <= 0 or hours > MAX_HOURS:
        hours = min(max(hours, 0.25), MAX_HOURS)
    if c.writes_this_inv >= MAX_WRITES_PER_INVOCATION:
        c.guardrail_rejections += 1
        return {"status": "rejected", "why": "too many writes in one decision; prioritise."}
    c.v._write(pid, value, 10, "ai", hours * 3600.0)
    c.writes_this_inv += 1
    eq = pid.split("/")[0]
    c.gate.suppress_equipment(eq, c.t + dt.timedelta(hours=hours + 1))
    if eq.startswith("ZN-"):
        c.gate.suppress_equipment(vav_of(eq), c.t + dt.timedelta(hours=hours + 1))
    if suf in ("CHW-ST-SP", "SA-T-SP", "DSP-SP", "HW-ST-SP"):
        c.gate.suppress_equipment("building", c.t + dt.timedelta(hours=hours + 1))
    return {"status": "ok", "point": pid, "value": value, "expires": (c.t + dt.timedelta(hours=hours)).strftime("%a %H:%M")}


def adjust_zone_setpoint(c: ToolContext, zone: str, offset_K: float, hours: float = 4, reason: str = "") -> dict:
    if not str(zone).startswith("ZN-"):
        zone = "ZN-" + str(zone).replace("VAV-", "")
    if zone not in zone_ids():
        return {"status": "rejected", "why": f"unknown zone {zone}"}
    return _write(c, f"{zone}/ZN-T-ADJ", offset_K, hours, reason, "ai")


def write_setpoint(c: ToolContext, point: str, value: float, hours: float = 4, reason: str = "") -> dict:
    return _write(c, point, value, hours, reason, "ai")


def release_override(c: ToolContext, point: str) -> dict:
    s = c.v.overrides.get(point)
    if not s or 10 not in s:
        return {"status": "nothing to release"}
    s.pop(10, None)
    return {"status": "released", "point": point}


def create_work_order(c: ToolContext, equipment: str, category: str, description: str, urgency: str = "normal") -> dict:
    eq = str(equipment).split("/")[0].strip()
    if eq not in c.v.cat.equipment and eq not in ("WX",):
        return {"status": "rejected", "why": f"unknown equipment '{eq}'"}
    wo = c.tech.submit(c.t, eq, category, description, urgency, "ai")
    return {"status": "submitted", "work_order": wo.id, "crew_eta": wo.due.strftime("%a %H:%M")}


def reply_to_message(c: ToolContext, message_id: str, text: str) -> dict:
    if message_id not in c.inbox:
        return {"status": "unknown message id"}
    c.replied[message_id] = text
    return {"status": "sent"}


def notify_operator(c: ToolContext, text: str, priority: str = "normal") -> dict:
    c.operator_notes.append({"time": c.t.isoformat(), "priority": priority, "text": text})
    return {"status": "sent"}


def update_case_notes(c: ToolContext, case: str, note: str) -> dict:
    c.notes[str(case)[:60]] = f"[{c.t.strftime('%a %H:%M')}] {note}"[:400]
    if len(c.notes) > 25:
        c.notes.pop(next(iter(c.notes)))
    return {"status": "saved"}


def link_message_to_zone(c: ToolContext, message_id: str, category: str = "other", zone: str | None = None) -> dict:
    """The agent's interpretation of a free-text message (used for metrics and for grouping)."""
    m = c.inbox.get(message_id)
    if m is None:
        return {"status": "unknown message id"}
    m.agent_zone, m.agent_cat = zone, category
    return {"status": "ok"}


def run_functional_test(c: ToolContext, equipment: str, test: str) -> dict:
    """Start an active functional test; the verdict arrives as an event when the test ends (20-30 min)."""
    return c.bench.start(c.v, c.gate, str(equipment).split("/")[0].strip(), str(test), "ai")


def _when(x, now: dt.datetime) -> dt.datetime | None:
    try:
        s = str(x).strip().replace("T", " ")
        if len(s) <= 5 and ":" in s:                  # "HH:MM" today
            hh, mm = s.split(":")
            return now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
        return dt.datetime.fromisoformat(s[:16])
    except (TypeError, ValueError):
        return None


def set_occupancy_override(c: ToolContext, ahu: str, mode: str, start: str, end: str, reason: str = "") -> dict:
    """Timed occupancy override of one AHU (or 'all'): run it occupied outside the schedule, or keep it unoccupied."""
    now = c.t
    a, b = _when(start, now), _when(end, now)
    if a is None or b is None:
        return {"status": "rejected", "why": "start/end must be 'YYYY-MM-DD HH:MM'"}
    if b <= a or (b - a) > dt.timedelta(hours=16):
        return {"status": "rejected", "why": "window must be positive and at most 16 h; split longer periods"}
    if a < now - dt.timedelta(minutes=10) or a > now + dt.timedelta(hours=96):
        return {"status": "rejected", "why": "start must be between now and 96 h ahead"}
    if mode not in ("occupied", "unoccupied"):
        return {"status": "rejected", "why": "mode must be 'occupied' or 'unoccupied'"}
    ahus = ["AHU-1", "AHU-2", "AHU-3", "AHU-4"] if str(ahu).lower() == "all" else [str(ahu)]
    if any(x not in ("AHU-1", "AHU-2", "AHU-3", "AHU-4") for x in ahus):
        return {"status": "rejected", "why": "ahu must be AHU-1..AHU-4 or 'all'"}
    typ = "schedule_error_always_on" if mode == "occupied" else "schedule_error_off"
    other = "schedule_error_off" if mode == "occupied" else "schedule_error_always_on"
    superseded = 0
    with c.v.lock:   # a new override supersedes the operator's own earlier opposite override where the two overlap
        for inj in list(c.v.inj.injections.values()):
            if inj.source != "ai" or inj.type != other or inj.target not in ahus:
                continue
            if inj.start >= b or (inj.end is not None and inj.end <= a):
                continue
            superseded += 1
            if inj.start < a:
                tail = inj.end
                inj.end = a
                if tail is None or tail > b:   # the earlier override resumes after the new one
                    c.v.inject({"type": other, "target": inj.target, "start": b.isoformat(),
                                "end": (tail or b + dt.timedelta(hours=16)).isoformat(), "note": inj.note}, source="ai")
            elif inj.end is not None and inj.end > b:
                inj.start = b
            else:
                inj.end = inj.start            # fully covered: cancelled
    for x in ahus:
        c.v.inject({"type": typ, "target": x, "start": a.isoformat(), "end": b.isoformat(), "note": str(reason)[:120]},
                   source="ai")
        c.gate.suppress_equipment(x, b + dt.timedelta(hours=1))
    out = {"status": "scheduled", "ahus": ahus, "mode": mode, "start": a.strftime("%a %H:%M"), "end": b.strftime("%a %H:%M")}
    if superseded:
        out["note"] = f"replaces your earlier {'unoccupied' if mode == 'occupied' else 'occupied'} override in this window"
    return out


def get_fdd_findings(c: ToolContext) -> dict:
    cas = getattr(c, "cas", None)
    return {"findings": (cas.findings[-10:] if cas else []),
            "note": "Suggestions of the conventional fault classifier (trained on known fault classes); verify before acting."}


IMPL = {f.__name__: f for f in (run_functional_test, set_occupancy_override, get_fdd_findings, get_building_overview, get_zone_status, get_equipment_status, read_points, get_trend,
                               get_anomalies, adjust_zone_setpoint, write_setpoint, release_override, create_work_order,
                               reply_to_message, notify_operator, update_case_notes, link_message_to_zone)}


def _fn(name, desc, props, req=()):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(req)}}}


S = {"type": "string"}
N = {"type": "number"}
SCHEMAS = [
    _fn("get_building_overview", "Snapshot of weather, meters, grid signals, plant, AHUs and all zone temperatures/set points.", {}),
    _fn("get_zone_status", "All visible points of a zone, its VAV box and serving AHU.", {"zone": S}, ["zone"]),
    _fn("get_equipment_status", "All visible points of one equipment (e.g. AHU-2, CH-1, CHW-SYS, VAV-Core_mid).", {"equipment": S}, ["equipment"]),
    _fn("read_points", "Present values of BAS points.", {"points": {"type": "array", "items": S}}, ["points"]),
    _fn("get_trend", "Trend history (<=8 points, <=72 h), down-sampled to <=24 values each.", {"points": {"type": "array", "items": S}, "hours": N}, ["points"]),
    _fn("get_anomalies", "Largest deviations from the learned normal-behaviour models, and active BAS alarms.", {}),
    _fn("adjust_zone_setpoint", "Temporarily shift a zone's heating and cooling set points by offset_K (-2..+2 K) for 'hours' (<=12). Positive = warmer.",
        {"zone": S, "offset_K": N, "hours": N, "reason": S}, ["zone", "offset_K", "hours", "reason"]),
    _fn("write_setpoint", "Temporarily override a set point (allowed: <zone>/OCC-CLG-SP 22.5-26.5, <zone>/OCC-HTG-SP 19.5-22.5, <AHU>/SA-T-SP 12-18, "
        "<AHU>/DSP-SP 125-400 Pa, CHW-SYS/CHW-ST-SP 5.5-10, HW-SYS/HW-ST-SP 60-82). Expires after 'hours' (<=12).",
        {"point": S, "value": N, "hours": N, "reason": S}, ["point", "value", "hours", "reason"]),
    _fn("release_override", "Release your own override of a point.", {"point": S}, ["point"]),
    _fn("create_work_order", "Dispatch a technician to physically inspect/repair one equipment (e.g. AHU-2, VAV-Core_mid, ZN-Core_mid for "
        "thermostat/window issues, CH-1, BLR-1, WX for the outdoor sensor). Each visit costs money; false dispatches are penalised.",
        {"equipment": S, "category": {"type": "string", "enum": CATEGORIES}, "description": S, "urgency": {"type": "string", "enum": ["normal", "urgent"]}},
        ["equipment", "category", "description"]),
    _fn("reply_to_message", "Reply to an occupant/operator message.", {"message_id": S, "text": S}, ["message_id", "text"]),
    _fn("link_message_to_zone", "Record your interpretation of a message: which zone it refers to (or null) and its category.",
        {"message_id": S, "zone": S, "category": {"type": "string", "enum": ["too_hot", "too_cold", "air_quality", "odour", "request", "not_hvac", "other"]}},
        ["message_id", "category"]),
    _fn("notify_operator", "Send a note to the human facility manager (for anything needing approval or outside your authority).",
        {"text": S, "priority": {"type": "string", "enum": ["low", "normal", "high"]}}, ["text"]),
    _fn("update_case_notes", "Save/overwrite a short note in your working memory about an ongoing case (persists between wake-ups).",
        {"case": S, "note": S}, ["case", "note"]),
    _fn("finish", "End this wake-up with a one-paragraph summary of what you concluded and did.", {"summary": S}, ["summary"]),
]


EXTRA_SCHEMAS = {
    "run_functional_test": _fn(
        "run_functional_test", "Run a short active test on an actuator before dispatching a technician (like a commissioning "
        "agent). Tests: vav_damper (VAV-*), vav_reheat (VAV-*), ahu_oa_damper (AHU-*), ahu_cooling_coil (AHU-*), ahu_heating_coil "
        "(AHU-*). Takes 20-30 min; you are woken with the verdict. Briefly disturbs the zone/AHU.",
        {"equipment": S, "test": {"type": "string", "enum": ["vav_damper", "vav_reheat", "ahu_oa_damper", "ahu_cooling_coil",
                                                             "ahu_heating_coil"]}}, ["equipment", "test"]),
    "set_occupancy_override": _fn(
        "set_occupancy_override", "Timed schedule override of an air handler (AHU-1 floor 1, AHU-2 floors 2-11, AHU-3 floor 12, "
        "AHU-4 basement, or 'all'): mode 'occupied' runs it outside its schedule (after-hours requests), 'unoccupied' keeps it "
        "off during scheduled hours (closures not in the BAS calendar). Window <= 16 h, start within 96 h; times 'YYYY-MM-DD HH:MM'.",
        {"ahu": S, "mode": {"type": "string", "enum": ["occupied", "unoccupied"]}, "start": S, "end": S, "reason": S},
        ["ahu", "mode", "start", "end", "reason"]),
    "get_fdd_findings": _fn("get_fdd_findings", "Recent findings of the conventional fault-detection classifier.", {}),
}


def call(c: ToolContext, name: str, args: dict, source: str) -> str:
    if name == "finish":
        return "ok"
    f = IMPL.get(name)
    if f is None:
        return json.dumps({"error": f"unknown tool {name}"})
    try:
        args = {k: v for k, v in (args or {}).items() if not k.startswith("_")}
        res = f(c, **args)
    except TypeError as e:
        res = {"error": f"bad arguments: {e}"}
    except Exception as e:  # noqa: BLE001
        res = {"error": repr(e)}
    if name in ("adjust_zone_setpoint", "write_setpoint", "release_override", "create_work_order", "reply_to_message",
                "notify_operator", "link_message_to_zone", "run_functional_test", "set_occupancy_override"):
        c.record(name, args, res, source)
    s = json.dumps(res, default=str)
    return s[:3500]
