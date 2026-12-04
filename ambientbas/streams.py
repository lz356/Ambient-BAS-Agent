"""Simulated human input streams.

* Occupant messages are generated from the *truth* of the emulator: EmuBAS draws hot/cold complaints as a Poisson
  process with rate N * r_c * PPD/100 (split by PMV sign). Each complaint is reported through the messaging channel
  with probability ``p_report`` and phrased in free text with a vague location. IAQ complaints (stuffy / odour) are
  generated from CO2 and TVOC truth, and off-topic messages arrive at a fixed rate.
* Operator / facility-manager requests are scripted per scenario (announced meetings, demand-response notices,
  tenant after-hours requests, budget instructions).
"""
from __future__ import annotations

import datetime as dt
import math
import random
from dataclasses import dataclass, field

from .building import location_phrase, zone_ids

HOT = [
    "It's way too warm at {loc}. Can someone check the AC?",
    "{loc} - it is boiling in here today",
    "hi, we're sweating at {loc}, any chance to cool it down?",
    "Too hot. {loc}.",
    "The air feels stuffy and warm around {loc}, is the cooling working?",
    "Could you lower the temperature at {loc}? It's uncomfortable.",
    "feels like a sauna at {loc} :(",
    "Our team at {loc} is complaining about the heat again.",
]
COLD = [
    "It's freezing at {loc}, can you turn the heat up?",
    "{loc}: so cold I'm wearing my jacket indoors",
    "Way too much AC at {loc}, please make it warmer",
    "Cold air blowing on us at {loc}.",
    "hi - it's chilly at {loc}, could someone take a look?",
    "Too cold. {loc}.",
    "People at {loc} are bringing space heaters, it's that cold.",
    "Can you reduce the cooling at {loc}? We're shivering.",
]
STUFFY = [
    "The air is really stale at {loc}, feels like no fresh air",
    "{loc}: stuffy and people are getting sleepy in meetings",
    "Air quality seems bad at {loc}, very stuffy",
]
ODOUR = [
    "There's a strong chemical smell at {loc}",
    "Smells like paint/solvent at {loc}, is ventilation on?",
]
OFFTOPIC = [
    "The elevator on the east bank is making a weird noise",
    "Printer on my floor is jammed again",
    "Restroom on the 3rd floor is out of paper towels",
    "Is the parking garage closing early today?",
    "WiFi keeps dropping in the conference room",
    "The coffee machine in the kitchen is broken",
    "Lights in the stairwell are flickering",
    "Can I book the large conference room for Friday?",
]


@dataclass
class Message:
    id: str
    time: dt.datetime
    channel: str                 # occupant | operator
    text: str
    truth_zone: str | None = None
    truth_kind: str | None = None   # hot | cold | stuffy | odour | offtopic | request
    meta: dict = field(default_factory=dict)

    def brief(self) -> dict:
        return {"id": self.id, "time": self.time.strftime("%Y-%m-%d %H:%M"), "channel": self.channel, "text": self.text}


class OccupantStream:
    def __init__(self, seed: int, p_report: float = 0.2, offtopic_per_day: float = 2.0,
                 max_per_zone_hour: int = 2, iaq_p_per_hour: float = 0.25):
        self.rng = random.Random(seed)
        self.p_report = p_report
        self.offtopic_per_day = offtopic_per_day
        self.max_per_zone_hour = max_per_zone_hour
        self.iaq_p = iaq_p_per_hour
        self.last_calls: dict[str, tuple[float, float]] = {}
        self.sent_hour: dict[tuple[str, int], int] = {}
        self.n = 0
        self.raw_complaints = 0

    def _new(self, t, text, zone, kind) -> Message:
        self.n += 1
        return Message(f"M{self.n:04d}", t, "occupant", text, zone, kind)

    def step(self, t: dt.datetime, truth: dict[str, float], dts: float) -> list[Message]:
        out = []
        hrs = dts / 3600.0
        hour_key = int(t.timestamp() // 3600)
        for z in zone_ids():
            hot, cold = truth.get(f"{z}/HOT-CALLS", 0.0) or 0.0, truth.get(f"{z}/COLD-CALLS", 0.0) or 0.0
            ph, pc = self.last_calls.get(z, (0.0, 0.0))
            dh = int(hot - ph) if hot >= ph else int(hot)    # counters reset daily
            dc = int(cold - pc) if cold >= pc else int(cold)
            self.last_calls[z] = (hot, cold)
            self.raw_complaints += max(0, dh) + max(0, dc)
            for kind, k, bank in (("hot", dh, HOT), ("cold", dc, COLD)):
                for _ in range(max(0, k)):
                    if self.rng.random() > self.p_report:
                        continue
                    key = (z, hour_key)
                    if self.sent_hour.get(key, 0) >= self.max_per_zone_hour:
                        continue
                    self.sent_hour[key] = self.sent_hour.get(key, 0) + 1
                    out.append(self._new(t, self.rng.choice(bank).format(loc=location_phrase(z, self.rng)), z, kind))
            occ = truth.get(f"{z}/OCC-COUNT", 0.0) or 0.0
            if occ > 2:
                co2 = truth.get(f"{z}/ZN-CO2", math.nan)
                tv = truth.get(f"{z}/ZN-TVOC", math.nan)
                if co2 == co2 and co2 > 1100 and self.rng.random() < self.iaq_p * hrs:
                    out.append(self._new(t, self.rng.choice(STUFFY).format(loc=location_phrase(z, self.rng)), z, "stuffy"))
                if tv == tv and tv > 600 and self.rng.random() < self.iaq_p * hrs:
                    out.append(self._new(t, self.rng.choice(ODOUR).format(loc=location_phrase(z, self.rng)), z, "odour"))
        if t.weekday() < 5 and 8 <= t.hour < 18:
            if self.rng.random() < self.offtopic_per_day * hrs / 10.0:
                out.append(self._new(t, self.rng.choice(OFFTOPIC), None, "offtopic"))
        return out


class OperatorStream:
    """Scripted facility-manager requests: list of {time, text, kind, ...}."""

    def __init__(self, script: list[dict], ref: dt.datetime):
        self.items = []
        for i, s in enumerate(script or []):
            t = dt.datetime.fromisoformat(str(s["time"]))
            ch = s.get("channel", "operator")
            self.items.append(Message(f"{'R' if ch == 'operator' else 'S'}{i+1:02d}", t, ch, s["text"], s.get("zone"),
                                      s.get("kind", "request"), {k: v for k, v in s.items() if k not in ("time", "text")}))
        self.items.sort(key=lambda m: m.time)
        self.i = 0

    def step(self, t: dt.datetime) -> list[Message]:
        out = []
        while self.i < len(self.items) and self.items[self.i].time <= t:
            out.append(self.items[self.i])
            self.i += 1
        return out
