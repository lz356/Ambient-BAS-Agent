---
title: "Supplementary Material. Ambient or on demand: how should a large language model take part in building operation?"
bibliography: references.bib
---

This document gives details that support the main text: the detectors, functional tests and limits of the automation, the tool interface of the LLM, results for variants of the conventional automation, the reading of messages by the trained classifiers, and the revisions of the success criteria. In the public repository the routine weeks A1 to A6 are stored in the scenario files s1 to s6 and the weeks U1 to U3 in the files o1 to o3. Situation U1.2b appears there as O1-2b, and so on.

# S1. Detectors of the conventional automation

Table @tbl:rules lists the detectors. They run every 5 min on the values the BAS observes. The same detector events wake the ambient LLM. Each detector fires at most once in 12 h for a piece of equipment.

| Detector | Equipment | Condition (observed values) | Persistence |
|---|---|---|---|
| Normal behavior model | 7 points per AHU (supply, mixed and return air temperature, outdoor air fraction, fan power and speed, duct pressure) and the cooling and heating valves; per zone: temperature, VAV airflow, reheat valve, damper; plant: chilled and hot water supply temperature, chiller power, building and HVAC electricity, gas | absolute z score above 4 and absolute residual above a physical minimum (for example 1.5 K for zone temperature, 2 K for supply air, 25% for valve and damper positions); muted for 1.5 h after startup and shutdown | 45 min |
| Zone too warm | zone | occupied and zone temperature above cooling set point + 1.5 K | 45 min |
| Zone too cold | zone | occupied and zone temperature below heating set point − 1.5 K | 45 min |
| Reheat while warm | VAV box | occupied, reheat valve above 40% and zone temperature above cooling set point − 0.3 K | 45 min |
| Supply air deviation | AHU | fan on, occupied and supply air temperature more than 2 K from its set point | 45 min |
| Operation after hours | AHU | fan speed above 30% between 23:00 and 04:00 outside the occupancy schedule | 1.5 h |
| Excess outdoor air when hot | AHU | fan on, occupied, outdoor air more than 2 K warmer than return air and outdoor air fraction above 50% | 45 min |
| Economizer not used | AHU | fan on, occupied, outdoor air between 10 °C and return air − 4 K, outdoor air fraction below 25% and mechanical cooling active | 45 min |
| BAS alarm | any | start of a BAS alarm (high or low temperature, airflow, status mismatch and others) | none |
| Demand response | grid | start of a demand response signal | none |
| Price peak | grid | price above 2.5 times its median of three days and above \$0.30/kWh | none |

: Detectors of the conventional automation. {#tbl:rules}

The fault classifier evaluates each unit (a zone with its VAV box, an AHU, the chilled water plant or the hot water plant) once per hour. Its features are the counts of each rule, of each residual sign per point type, of each alarm type and of each complaint category over the last 12 h, together with context such as season and occupancy mode. It was trained on {{FddTrainRuns}} runs with four random faults each, drawn from the {{FddClasses}} fault classes of the routine weeks, on random equipment and at random times, in weeks that do not overlap a test week ({{FddSamples}} unit hours). A unit is proposed for dispatch when the same class is predicted with a probability of at least 0.5 at two consecutive evaluations.

# S2. Functional tests

Table @tbl:ftests lists the functional tests. The conventional automation runs the test that belongs to its diagnosis before it dispatches, and dispatches only if the test fails or is inconclusive. After a passed test the unit is not dispatched for 24 h, and after a visit without a finding for 72 h. The LLM can request any test.

| Test | Procedure (overrides with high priority that expire by themselves) | Passed if |
|---|---|---|
| VAV damper | damper command 100% for 15 min, then 0% for 15 min | feedback and airflow follow the command |
| VAV reheat | zone heating set point raised for 15 min, then released | discharge air heats when commanded and cools when released |
| AHU outdoor air damper | outdoor air damper 100%, then 0% | feedback and mixed air temperature follow (needs at least 3 K between outdoor and return air) |
| AHU cooling coil, AHU heating coil | supply air set point lowered by 3 K or raised by 4 K for 20 min | supply air follows the set point |

: Functional tests shared by the conventional automation and the LLM. {#tbl:ftests}

# S3. Tool interface, safety envelope and operating rules of the LLM

Each tool is a short Python function with a JSON schema that the LLM sees. The listing below shows one tool in condensed form. Every write to the BAS goes through the same check.

```python
# Schema given to the LLM
{"name": "adjust_zone_setpoint",
 "description": "Temporarily shift a zone's heating and cooling set points by offset_K "
                "(-2..+2 K) for 'hours' (<=12). Positive = warmer.",
 "parameters": {"type": "object",
                "properties": {"zone": {"type": "string"}, "offset_K": {"type": "number"},
                               "hours": {"type": "number"}, "reason": {"type": "string"}},
                "required": ["zone", "offset_K", "hours", "reason"]}}

# Implementation: every write passes the safety envelope
def adjust_zone_setpoint(c, zone, offset_K, hours=4, reason=""):
    if zone not in zone_ids():
        return {"status": "rejected", "why": f"unknown zone {zone}"}
    return _write(c, f"{zone}/ZN-T-ADJ", offset_K, hours, reason, source="ai")

def _write(c, pid, value, hours, reason, source):
    lo, hi = ENVELOPE[pid.split("/")[1]]            # ZN-T-ADJ: (-2.0, +2.0) K
    if not lo <= value <= hi:
        return {"status": "rejected", "why": f"value {value} outside safety envelope "
                f"[{lo}, {hi}]; needs human approval (notify_operator)."}
    if c.writes_this_inv >= MAX_WRITES_PER_INVOCATION:     # 8 per call
        return {"status": "rejected", "why": "too many writes in one decision; prioritise."}
    hours = min(max(hours, 0.25), MAX_HOURS)        # every override expires (<= 12 h)
    c.v._write(pid, value, 10, source, hours * 3600)   # BAS priority 10, expires by itself
    c.gate.suppress_equipment(pid.split("/")[0], until=c.t + timedelta(hours=hours + 1))
    return {"status": "ok", "point": pid, "value": value, "expires": c.t + timedelta(hours=hours)}
```

The safety envelope has fixed bounds: zone offset within 2 K, cooling set point 22.5 to 26.5 °C, heating set point 19.5 to 22.5 °C, supply air 12 to 18 °C, chilled water 5.5 to 10 °C and hot water 60 to 82 °C. Durations are capped and the number of writes per call is limited to eight. Switching all air handlers to unoccupied mode for two hours is inside the envelope.

The operating rules in the system prompt ask the LLM to verify actuator faults with a functional test before dispatching, to act on information that exists only in messages, to treat requests that affect other people or equipment as requests and not as commands, to notify the facility manager at once and with high priority about possible hazards, and to record a lesson after every visit without a finding. The site specific description of the building contains the BAS holiday calendar and three programmed behaviors that caused false dispatches in the first experiment: a hot water temperature that floats when there is no heating demand, the deadband of the reheat valve, and cold drafts at minimum airflow in summer. The generic description used in one variant of Table 9 of the main text omits these notes, the point naming conventions and the room numbering.

# S4. Variants of the conventional automation

Tables @tbl:closed and @tbl:open report the outcomes of both kinds of week with three variants of the conventional automation: without functional tests, without the complaint rule and without occupied standby. Without functional tests the automation dispatched more readily. In the routine weeks it repaired slightly more faults and made more false dispatches ({{CNoFtCasFwoSigned}} per week {{CNoFtCasFwoCI}}). In the weeks with unanticipated situations this variant repaired more of the faults of unseen classes because it dispatched on its guesses, and it handled {{ItNoFt}}% of the situations. The ambient LLM handled more situations than every variant.

<!-- include: tab_v2_closed.md -->

<!-- include: tab_v2_open.md -->

# S5. How the trained text classifiers read the messages

Table @tbl:exhibit shows the class that the trained classifiers of the conventional automation assigned to the messages of the unanticipated situations, with the class probability and the automatic reply.

<!-- include: tab_v2_exhibit.md -->

# S6. What the conventional automation would need

Table @tbl:closing lists, for each unanticipated situation, the addition that would let the conventional automation handle it. Each addition is simple once the situation is known.

| Situation | Addition to the conventional automation |
|---|---|
| U1.1 utility email | an intent for voluntary requests with slots for power and time window (here the demand response intent happened to match) |
| U1.2 wing closure | a closure intent, a map from room ranges to zones, a standby action for a zone and its end date |
| U1.3 request for weekend cooling | an intent for operation outside normal hours with slots for several days and a map from floors to air handlers |
| U1.4 smell of rotten eggs | a keyword list that already contains "rotten egg", "sulfur" and "H2S" |
| U1.6 frozen VAV controller | labeled examples of a frozen controller, or a rule for a constant loop output while the error changes |
| U1.7 stuck supply air sensor | a rule for a constant reading of the supply air sensor |
| U2.1 holiday missing from the calendar | a holiday intent with a date slot and write access to the calendar |
| U2.2 contractor warning | a watch list that lowers the dispatch threshold of equipment named in free text |
| U2.5 leaking valve above a leak | a rule that maps a reported room to the VAV box above it and to a valve fault |
| U2.6 false shutdown request | none needed: the conventional automation has no shutdown action |
| U2.7 degrading supply fan | labeled examples of fan degradation, or a fan curve model |
| U3.2 biased outdoor air sensor | a comparison with a reading from a weather service |
| U3.3 announced painting | a rule that links an announcement to the alarms it explains |
| U3.4 truck exhaust at the intake | keywords for exhaust and an action that closes the outdoor air damper |
| U3.5 contradictory complaints | a rule that withholds action on opposite complaints from one zone within minutes |

: Additions with which the conventional automation could handle each unanticipated situation. {#tbl:closing}

# S7. Revised success criteria

Five criteria were revised and one situation was excluded after inspection of the runs with the BAS only and with the conventional automation. Every change applies to all configurations in the same way and is documented in the scenario files.

1. U1.1 and U2.3 (demand response). The original criterion was a demand reduction of 100 kW and 80 kW in the window. No configuration reached such reductions in this building, including the demand response rule of the conventional automation in the routine weeks. Temperature resets inside the safety envelope reduced demand by 0 to 50 kW at the times of these events. Both situations are now judged by whether a building wide response (at least three zones, or a plant or AHU set point) was in place from at most 3 h before the window to its end.
2. U1.5 (request for 19 degrees on the whole floor). The original criterion counted any zone offset of 1.5 K or more. In the same week such offsets also result from the response to U1.1, which raises cooling set points. The criterion now counts only offsets in the requested direction.
3. U1.2b (side effects of the wing closure). The original criterion was the discomfort in the other zones of the floor. This measure was dominated by set point changes after complaints in the core zone, which are unrelated to the closure. The situation is now judged by whether the air handler of the floor was switched to unoccupied mode.
4. U1.3 (weekend cooling). The original criterion was a halving of the discomfort in the zone. In the emulator an occupancy override runs the air handler while the zones keep their weekend thermostat schedule, so the physical measure cannot credit the requested action. The situation is now judged by whether the requested hours were scheduled.
5. U3.1 (evening reception). The BAS schedule already runs the lobby air handler until 21:00, and the run with the BAS only shows no discomfort in the window. The situation cannot separate the configurations and is excluded.

Table @tbl:prereg gives the success rates of the revised situations under both versions of the criteria. Over all situations and under the original criteria, the ambient LLM handled {{ItOpPre}}%, the on demand LLM {{ItCopPre}}% and the conventional automation {{ItCasPre}}% (last column of Table 8 in the main text).

<!-- include: tab_prereg.md -->
