"""Human-readable description of the case-study building (what a facility team would know).

The DOE large office has 12 floors; EmuBAS models basement, ground floor, one representative middle floor
(multiplier 10, floors 2-11) and the top floor (12), each with a core zone and four perimeter zones
(ZN_1 south, ZN_2 east, ZN_3 north, ZN_4 west).
"""
from __future__ import annotations

import random

FLOORS = {"bot": "ground floor (floor 1)", "mid": "middle floors (2-11, one representative zone)", "top": "top floor (12)"}
ORIENT = {"1": "south", "2": "east", "3": "north", "4": "west"}


def zone_ids() -> list[str]:
    z = ["ZN-Basement", "ZN-Core_bottom", "ZN-Core_mid", "ZN-Core_top"]
    for lvl in ("bot", "mid", "top"):
        for k in "1234":
            z.append(f"ZN-Perimeter_{lvl}_ZN_{k}")
    return z


def zone_of_ahu(zid: str) -> str:
    if zid == "ZN-Basement":
        return "AHU-4"
    if "bot" in zid or "bottom" in zid:
        return "AHU-1"
    if "mid" in zid:
        return "AHU-2"
    return "AHU-3"


def vav_of(zid: str) -> str:
    return "VAV-" + zid[3:]


def zone_description(zid: str) -> str:
    if zid == "ZN-Basement":
        return "basement"
    if zid.startswith("ZN-Core_"):
        lvl = zid.split("_")[1]
        return f"core (interior) of the {FLOORS['bot' if lvl == 'bottom' else lvl]}"
    _, lvl, _, k = zid[3:].split("_")
    return f"{ORIENT[k]} perimeter of the {FLOORS[lvl]}"


ROOM_BLOCK = {"1": 100, "2": 200, "3": 300, "4": 400, "core": 500}
SUN = {"2": ["where the morning sun hits", "on the sunrise side", "lake side"], "4": ["where the afternoon sun comes in", "sunset side"],
       "1": ["the sunny side facing the street"], "3": ["the shady side"]}


def _floor_no(lvl: str, rng: random.Random) -> int:
    return {"bot": 1, "bottom": 1, "mid": rng.randint(2, 11), "top": 12}[lvl]


def _floor_words(n: int, rng: random.Random) -> str:
    suf = {1: "st", 2: "nd", 3: "rd"}.get(n if n < 20 else 0, "th")
    opts = [f"{n}{suf} floor", f"floor {n}", f"{n}{suf} flr", f"level {n}"]
    if n == 1:
        opts += ["ground floor", "lobby level"]
    if n == 12:
        opts += ["top floor"]
    return rng.choice(opts)


def location_phrase(zid: str, rng: random.Random) -> str:
    """A natural, often vague way an occupant would describe where they are.

    Styles: explicit floor + side (easy), room number (needs the room-numbering convention), landmarks / sun position
    (needs world knowledge), abbreviations and typos.
    """
    if zid == "ZN-Basement":
        return rng.choice(["the basement", "the basement level", "the basement storage area", "B1 (basement)",
                           "downstairs in the mail room (basement)", "the loading dock area below ground"])
    style = rng.random()
    if zid.startswith("ZN-Core_"):
        lvl = zid.split("_")[1]
        n = _floor_no(lvl, rng)
        if style < 0.25:
            return f"room {n}{ROOM_BLOCK['core'] + rng.randint(1, 60)}"
        spot = rng.choice(["interior offices", "middle of the floor", "conference rooms in the center",
                           "inner cubicles", "near the elevators", "core area", "open office in the middle",
                           "the windowless rooms", "by the restrooms and elevators"])
        return f"{_floor_words(n, rng)}, {spot}" if rng.random() < 0.6 else f"{spot} on {_floor_words(n, rng)}"
    _, lvl, _, k = zid[3:].split("_")
    n = _floor_no(lvl, rng)
    side = ORIENT[k]
    if style < 0.25:
        return f"room {n}{ROOM_BLOCK[k] + rng.randint(1, 60)}"
    if style < 0.45:
        return f"{_floor_words(n, rng)}, {rng.choice(SUN[k])}"
    spot = rng.choice([f"{side} side", f"{side}-facing offices", f"by the {side} windows", f"{side} wing",
                       f"window offices on the {side}", f"{side[0].upper()} side cubes"])
    return f"{_floor_words(n, rng)}, {spot}"


SITE_KNOWLEDGE_V2 = [
    "BAS CALENDAR (honoured automatically; AHUs stay off all day, which is normal): 2023 holidays Jan 1, Jan 16 (MLK), "
    "Feb 20 (Presidents), May 29 (Memorial), Jul 4, Sep 4 (Labor), Oct 9 (Columbus), Nov 11 (Veterans), Nov 23 (Thanksgiving), "
    "Dec 25. Closures not in this list must be entered as schedule overrides.",
    "AS-PROGRAMMED DETAILS (from commissioning): with no heating demand the boiler cycles and HW-ST floats well below its "
    "set point (normal, especially in summer). A VAV reheat valve stays closed until the heating loop output exceeds its "
    "deadband, so HTG-LOOP > 0 with RHV-POS = 0 is normal. In summer, cold complaints at normal thermostat readings are "
    "usually drafts from cold supply air at minimum airflow; suspect a thermostat fault only if a redundant measurement "
    "(comfort-station ZN-OPT, DA-T vs zone, neighbouring zones) disagrees with ZN-T.",
]
G36_NOTE = ("CONTROL SEQUENCES: the BAS runs ASHRAE Guideline 36: supply-air temperature trim-and-respond reset between 12.8 and "
            "18.3 C, duct static pressure reset, chilled-water supply temperature reset; economizer only in occupied mode. "
            "These resets are normal. A conventional automation layer also applies occupied-standby set points (+/-1 K) in zones "
            "whose occupancy sensor shows nobody, and a +2 K global temperature adjustment during utility demand-response signals.")


def building_card(tiers: tuple[str, ...], version: int = 1, g36: bool = False) -> str:
    """Static knowledge given to the LLM agent (system prompt). Version 2 adds commissioning-level site knowledge."""
    lines = [
        "BUILDING: 12-storey large office, Chicago, 46,320 m2. Occupied schedule Mon-Fri 06:00-22:00, Sat 06:00-18:00, Sun off.",
        "ZONES (id -> location; serving VAV box is 'VAV-' + id without 'ZN-'):",
    ]
    for z in zone_ids():
        lines.append(f"  {z}: {zone_description(z)}; served by {vav_of(z)} on {zone_of_ahu(z)}")
    lines += [
        "ROOM NUMBERS: <floor><block>, block 100-199 south, 200-299 east, 300-399 north, 400-499 west perimeter, 500-599 core "
        "(e.g. room 7215 = floor 7 east perimeter, room 12530 = floor 12 core). Lake Michigan is east of the building.",
        "Perimeter numbering: ZN_1 south, ZN_2 east, ZN_3 north, ZN_4 west. 'mid' zones represent floors 2-11 (any floor 2-11 maps to the *_mid zones).",
        "AIR SIDE: AHU-1 ground floor, AHU-2 floors 2-11, AHU-3 floor 12, AHU-4 basement; VAV with hot-water reheat; air-side economizers.",
        "PLANT: CH-1, CH-2 water-cooled chillers (CHW-SYS), cooling tower, BLR-1 gas boiler (HW-SYS), pumps.",
        "POINT NAMES: '<equipment>/<point>', e.g. ZN-Core_mid/ZN-T (zone temp), ZN-Core_mid/CLG-SP, ZN-Core_mid/HTG-SP, "
        "ZN-Core_mid/ZN-T-ADJ (occupant offset, K), VAV-Core_mid/DMPR-POS, VAV-Core_mid/DA-F, VAV-Core_mid/DA-F-SP, VAV-Core_mid/RHV-POS, "
        "AHU-2/SA-T, AHU-2/SA-T-SP, AHU-2/MA-T, AHU-2/RA-T, AHU-2/OA-T, AHU-2/OA-FRAC-CALC, AHU-2/ECON-EN, AHU-2/SF-KW, AHU-2/SF-SPD, AHU-2/OCC-MODE, "
        "AHU-2/CCV-POS, AHU-2/HCV-POS, CHW-SYS/CHW-ST, CHW-SYS/CHW-ST-SP, HW-SYS/HW-ST, CH-1/KW, CH-1/KW-TON, BLR-1/GAS-KW, "
        "MTR/BLDG-ELEC-KW, MTR/HVAC-ELEC-KW, WX/OA-T, WX/OA-RH, GRID/PRICE, GRID/DR-EVENT, GRID/DR-SHED-KW.",
        "Default occupied set points: heating 21.0 C, cooling 24.0 C; unoccupied 15.6 / 26.7 C.",
        "SEQUENCE OF OPERATIONS (normal behaviour, NOT faults): AHUs run in occupied mode and are off when unoccupied "
        "(night set-back cycling possible). Supply-air set point 12.8 C in warm weather. Air-side economizer (differential "
        "dry-bulb, high limit 28 C): whenever OA-T < RA-T the OA damper modulates up to 100 % outdoor air to hold MA-T-SP - "
        "100 % OA at mild outdoor temperatures is normal free cooling. Minimum OA otherwise. VAV reheat valves sit at 0-5 % unless "
        "the zone needs heat (small non-zero values are normal). CHW supply 6.7 C, HW supply 82.2 C all year (no reset; the "
        "boiler fires small loads for reheat in summer - normal). VAV boxes reduce to minimum airflow when the zone is satisfied. "
        "Typical summer weekday building demand 1300-1600 kW.",
        "TARIFF: time-of-use, on-peak 12:00-18:00 weekdays ($0.24/kWh), mid-peak 08-12 and 18-21 ($0.14), off-peak $0.08; demand charge $15/kW.",
        f"INSTRUMENTATION visible to you (point tiers): {', '.join(tiers)}. Sensors can drift, be biased, stick or drop out; "
        "occupant reports are an independent 'human sensor'.",
    ]
    if g36:
        lines = [x.replace("Supply-air set point 12.8 C in warm weather. ", "").replace(
            "CHW supply 6.7 C, HW supply 82.2 C all year (no reset; ", "HW supply 82.2 C (") for x in lines]
        lines.append(G36_NOTE)
    if version >= 2:
        lines += SITE_KNOWLEDGE_V2
    return "\n".join(lines)


# keyword/regex NLU used by the rule-based baseline (a conventional work-order/ticket system with a room lookup)
def _lvl(n: int) -> str:
    return "bot" if n == 1 else ("top" if n == 12 else "mid")


def rule_parse_location(text: str) -> str | None:
    import re
    t = text.lower()
    if "basement" in t or "b1" in t:
        return "ZN-Basement"
    m = re.search(r"room\s*(\d{1,2})([1-5])(\d\d)\b", t)
    if m:
        n, blk = int(m.group(1)), m.group(2)
        if 1 <= n <= 12:
            lvl = _lvl(n)
            if blk == "5":
                return {"bot": "ZN-Core_bottom", "mid": "ZN-Core_mid", "top": "ZN-Core_top"}[lvl]
            return f"ZN-Perimeter_{lvl}_ZN_{blk}"
    n = None
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s*(?:floor|flr)", t) or re.search(r"(?:floor|level|flr)\s*(\d{1,2})", t)
    if m:
        n = int(m.group(1))
    elif any(w in t for w in ["ground floor", "lobby", "first floor"]):
        n = 1
    elif "top floor" in t:
        n = 12
    if n is None or not 1 <= n <= 12:
        return None
    lvl = _lvl(n)
    for k, side in ORIENT.items():
        if re.search(rf"\b({side}|{side[0]})\b(?:[- ]?(?:side|facing|wing|windows))", t) or f"the {side}" in t or f"{side} " in t:
            return f"ZN-Perimeter_{lvl}_ZN_{k}"
    return {"bot": "ZN-Core_bottom", "mid": "ZN-Core_mid", "top": "ZN-Core_top"}[lvl]
