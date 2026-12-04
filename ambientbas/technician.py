"""Simulated maintenance crew and ground-truth fault matching.

A work order names an equipment (or zone/point) and a fault category. The crew arrives after a dispatch delay
(next working hour + travel), inspects the named equipment and, if a *repairable* injected fault is active on it,
clears the injection. A wrong category does not prevent the repair (the technician inspects the whole unit) but
adds half a working day. If no fault is found the order is closed as "no fault found" (false dispatch).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

CATEGORIES = [
    "sensor_fault", "damper_stuck", "valve_stuck_or_leaking", "fan_failure", "schedule_error",
    "economizer_fault", "controller_tuning_or_frozen", "setpoint_or_reset_error", "equipment_degradation",
    "window_or_envelope", "occupant_override", "indoor_pollutant_source", "other",
]

TYPE2CAT = {
    "sensor_bias": "sensor_fault", "sensor_drift": "sensor_fault", "sensor_gain": "sensor_fault",
    "sensor_noise": "sensor_fault", "sensor_stuck": "sensor_fault", "sensor_spikes": "sensor_fault",
    "sensor_dropout": "sensor_fault", "sensor_override": "sensor_fault",
    "vav_damper_stuck": "damper_stuck", "oa_damper_stuck": "damper_stuck",
    "reheat_valve_stuck_closed": "valve_stuck_or_leaking", "reheat_valve_stuck_open": "valve_stuck_or_leaking",
    "cooling_coil_valve_stuck_closed": "valve_stuck_or_leaking", "heating_coil_valve_stuck_closed": "valve_stuck_or_leaking",
    "supply_fan_failure": "fan_failure", "fan_degradation": "equipment_degradation",
    "chiller_fouling": "equipment_degradation", "boiler_fouling": "equipment_degradation", "tower_fouling": "equipment_degradation",
    "filter_fouling": "equipment_degradation", "filter_bypass": "equipment_degradation", "equipment_trip": "equipment_degradation",
    "schedule_error_always_on": "schedule_error", "schedule_error_off": "schedule_error",
    "pid_mistuning": "controller_tuning_or_frozen", "controller_frozen": "controller_tuning_or_frozen",
    "economizer_disabled": "economizer_fault", "economizer_always_on": "economizer_fault",
    "sat_reset_disabled": "setpoint_or_reset_error", "setpoint_override": "occupant_override",
    "window_open": "window_or_envelope", "indoor_pollutant_source": "indoor_pollutant_source",
    "comm_loss": "other",
}
# events that a maintenance visit can remove (others - weather, DR, meetings - are not faults)
REPAIRABLE = set(TYPE2CAT) - {"comm_loss"}
# injections that are not faults even if their type is in the catalog: schedule overrides made by the AI itself, and
# expected events announced to the operator (e.g. painting work)
NOT_FAULT_SOURCES = ("ai", "expected", "random_dummy")


def inj_equipment(inj_type: str, target: str) -> set[str]:
    """Equipment ids that 'own' an injection (a work order on any of them finds it)."""
    eq = target.split("/")[0]
    s = {eq, target}
    if eq.startswith("VAV-"):
        s.add("ZN-" + eq[4:])
    if eq.startswith("ZN-"):
        s.add("VAV-" + eq[3:])
    if inj_type in ("window_open", "indoor_pollutant_source") and not eq.startswith("ZN-"):
        s |= {"ZN-" + eq, "VAV-" + eq}
    if eq in ("CH-1", "CH-2"):
        s.add("CHW-SYS")
    if eq == "BLR-1":
        s.add("HW-SYS")
    if eq == "WX":
        s |= {"WX", "AHU-1", "AHU-2", "AHU-3", "AHU-4"}  # outdoor sensor is found when checking AHU economizers
    return s


def next_work_time(t: dt.datetime, delay_h: float) -> dt.datetime:
    """Crew works Mon-Fri 07:00-17:00 (urgent orders also Sat). Arrival = delay working hours later."""
    cur = t
    left = delay_h
    while left > 0:
        if cur.weekday() < 5 and 7 <= cur.hour < 17:
            step = min(left, 0.25)
            cur += dt.timedelta(hours=step)
            left -= step
        else:
            cur = cur.replace(minute=0, second=0) + dt.timedelta(hours=1)
    return cur


@dataclass
class WorkOrder:
    id: str
    created: dt.datetime
    equipment: str
    category: str
    description: str
    urgency: str
    source: str
    due: dt.datetime | None = None
    status: str = "open"            # open | repaired | no_fault_found
    found: list = field(default_factory=list)
    closed: dt.datetime | None = None
    note: str = ""


class Technician:
    def __init__(self, cost_per_visit: float = 250.0):
        self.orders: list[WorkOrder] = []
        self.cost_per_visit = cost_per_visit
        self.feedback: list[dict] = []    # messages back to the agent

    def submit(self, t, equipment, category, description, urgency, source) -> WorkOrder:
        for o in self.orders:            # duplicate order on the same equipment still open
            if o.status == "open" and o.equipment == equipment:
                o.description += " | " + description
                return o
        delay = 2.0 if urgency == "urgent" else 4.0
        wo = WorkOrder(f"WO{len(self.orders)+1:03d}", t, equipment, category if category in CATEGORIES else "other",
                       description, urgency, source)
        wo.due = next_work_time(t, delay)
        self.orders.append(wo)
        return wo

    def step(self, t: dt.datetime, v) -> None:
        for o in self.orders:
            if o.status != "open" or t < o.due:
                continue
            hits = []
            for inj in v.inj.injections.values():
                if inj.type not in REPAIRABLE or getattr(inj, "source", "") in NOT_FAULT_SOURCES:
                    continue
                if inj.severity(t) <= 0:
                    continue
                if o.equipment in inj_equipment(inj.type, inj.target):
                    hits.append(inj)
            if not hits:
                o.status, o.closed = "no_fault_found", t
                o.note = "Technician inspected the equipment and found no fault."
                self.feedback.append({"time": t.isoformat(), "work_order": o.id, "equipment": o.equipment, "result": o.note})
                continue
            right = any(TYPE2CAT.get(i.type) == o.category for i in hits)
            if not right and not o.note:
                o.note = "wrong_category"
                o.due = next_work_time(t, 4.0)       # second visit with the right tools / parts
                continue
            for inj in hits:
                v.inj.clear(inj.id, t)
                o.found.append({"id": inj.id, "type": inj.type, "target": inj.target})
            o.status, o.closed = "repaired", t
            desc = ", ".join(f"{h.type} on {h.target}" for h in hits)
            self.feedback.append({"time": t.isoformat(), "work_order": o.id, "equipment": o.equipment,
                                  "result": f"Repaired: {desc}."})

    def table(self) -> list[dict]:
        return [{"id": o.id, "created": o.created.isoformat(), "equipment": o.equipment, "category": o.category,
                 "urgency": o.urgency, "source": o.source, "status": o.status,
                 "closed": o.closed.isoformat() if o.closed else None, "found": o.found, "note": o.note,
                 "description": o.description[:400]} for o in self.orders]

    def visits(self) -> int:
        return sum(1 + (1 if o.note == "wrong_category" else 0) for o in self.orders if o.status != "open")
