# Reflexes and judgement: the layered operator {#sec:method}

![Architecture. Left: the emulated building, its occupants, facility manager and utility, and a simulated maintenance crew. Centre: the conventional ambient stack (reflexes), always on. Right: the LLM operator (judgement), woken by events and messages; its actions pass through a safety envelope.](figures/fig_arch.png){#fig:arch width=100%}

## Conventional ambient stack (reflexes)

The stack is the strongest always-on operator we could build without a language model. All of its layers run every 5 min on the *observed* BAS values.

**Control.** The BAS runs the Guideline 36 sequences of EmuBAS: trim-and-respond resets of supply-air temperature (12.8–18.3 °C), duct static pressure and chilled-water supply temperature, outdoor-air reset of hot water, economizer in occupied mode only [@ashrae2021g36].

**Detection.** The attention gate of the previous version of this work: per-point normal-behaviour models (gradient-boosted trees on time, day type, occupancy mode and weather, trained on three fault-free weeks before each test week under the same control sequences; a persistent residual beyond $\max(4\sigma, \delta)$ for 45 min raises an event), APAR-style rules on standard points [@schein2006apar], BAS alarm onsets, and grid signals (demand-response flag, price spikes).

**Diagnosis.** A gradient-boosting classifier maps the symptom pattern of a unit (a zone with its VAV box, an AHU, the chilled-water plant or the hot-water plant) over the last 12 h—counts of each rule, each residual sign per point type, each alarm type and each complaint category, plus context—to a fault category or to *none*. It is trained on {{FddTrainWeeks}} labelled fault weeks generated in EmuBAS ({{FddTrainRuns}} runs, four random faults each, drawn from the {{FddClasses}} closed-world fault classes of scenarios S1–S6, on random equipment and onset times, in weeks that never overlap a test week). Grouped cross-validation by run gives an accuracy of {{FddCvAcc}}% over {{FddSamples}} unit-hours. A unit is dispatched when the same category is predicted with probability ≥ 0.5 (and above *none*) at two consecutive hourly evaluations.

**Confirmation.** For damper, valve and economizer diagnoses the stack runs an automated functional test before dispatch (Table @tbl:ftests) and dispatches only if the test fails or is inconclusive; after a pass, the unit is not dispatched for 24 h, and after a "no fault found" for 72 h.

| Test | Procedure (high-priority, self-expiring overrides) | Verdict |
|---|---|---|
| vav_damper | damper command 100% for 15 min, then 0% for 15 min | feedback and airflow follow the command |
| vav_reheat | zone heating set point raised for 15 min, then released | discharge air heats when commanded and cools when released |
| ahu_oa_damper | outdoor-air damper 100%, then 0% | feedback and mixed-air temperature follow (needs \|OA − RA\| ≥ 3 K) |
| ahu_cooling_coil / ahu_heating_coil | supply-air set point −3 K / +4 K for 20 min | supply air follows the set point |

: Functional tests shared by the conventional stack and the LLM operator. {#tbl:ftests}

**Reflexes.** Occupied-standby set points (±1 K) in zones whose occupancy sensor has shown nobody for 30 min [@g36occstandby]; during a demand-response signal a global temperature adjustment (+2 K cooling, −2 K heating) and a chilled-water reset; +1 K during price spikes; pre-cooling an hour before announced DR events; pre-conditioning of zones with announced meetings.

**Language.** A conventional natural-language pipeline, trained in-distribution and therefore an optimistic upper bound for what such a pipeline achieves in practice: a complaint classifier (TF-IDF word and character n-grams, logistic regression) trained on messages from the same template bank and location generator that drive the simulation, with other seeds ({{NluCatAcc}}% held-out accuracy); a zone resolver (regex with the room-numbering convention, falling back to a character n-gram classifier; {{NluZoneAcc}}%); and an intent classifier with regex slot filling (day, time window, zone) trained on paraphrases of the facility-manager requests that occur in S1–S6 (DR notice, price notice, meeting, budget, evacuation, weather). Confirmed or repeated thermal complaints trigger a ±1 K zone offset for 4 h; recognised manager intents are scheduled; a keyword list escalates possible safety issues (gas, smoke, fire, leak, water …); everything else is forwarded to the facility manager with a template reply.

## LLM operator (judgement)

**Wake-up.** The operator is woken, not clocked. Occupant and manager messages always wake it (batched for 20 min); so do the stack's events—normal-behaviour-model deviations, rule hits, alarm onsets, grid signals—after a 12-h cooldown per equipment item, the classifier's findings and the verdicts of functional tests (high-severity events at once). Weekday reviews at 07:00 and 19:00 and self-scheduled follow-ups (at most three pending, at least 1 h ahead) complete the policy. Events about equipment that the operator itself has overridden are suppressed, so it does not chase its own actions. This event-driven trigger is the one that, in the first part of this study, matched a two-hourly polling clock on outcomes and outperformed an on-demand copilot (Section @sec:results).

**Reasoning.** At each wake-up the LLM receives a system prompt with its role and goals (safety and comfort, faults repaired, energy and cost, communication), an operating protocol, a building card (zones and their locations, room-numbering convention, AHU–zone map, point naming, set points, tariff, sequences of operation, and the site knowledge described below), the new messages and events, technician feedback and its working memory of open cases. It then runs a ReAct-style tool loop [@yao2023react] of at most ten turns with the tools of Table @tbl:tools.

| Tool | Purpose | Tier |
|---|---|---|
| get_building_overview, get_zone_status, get_equipment_status, read_points, get_trend, get_anomalies, get_fdd_findings | present values, trends, deviations, alarms, classifier findings | read |
| run_functional_test | one of the tests of Table @tbl:ftests; the verdict arrives as an event | test |
| adjust_zone_setpoint (±2 K), write_setpoint, release_override | temporary override (≤12 h) inside the envelope | autonomous |
| set_occupancy_override | timed occupied/unoccupied mode of one or all AHUs (≤16 h, ≤96 h ahead) | autonomous |
| reply_to_message, link_message_to_zone | answer people; record the interpretation of a message | autonomous |
| create_work_order | dispatch the maintenance crew (equipment, category, description, urgency) | dispatch |
| notify_operator (priority) | escalate to the facility manager | escalate |
| update_case_notes, schedule_followup | working memory, follow-up | – |

: Tools of the LLM operator. {#tbl:tools}

**Safety envelope.** Every write is checked against fixed bounds (zone offset ±2 K, cooling set point 22.5–26.5 °C, heating 19.5–22.5 °C, supply air 12–18 °C, chilled water 5.5–10 °C, hot water 60–82 °C), durations are capped and the number of writes per wake-up is limited; rejected writes return the reason, so the operator can escalate instead. The envelope bounds the size of an action, not its wisdom: switching all air handlers to unoccupied for two hours is inside it.

**Protocol and site knowledge.** The protocol asks the operator to verify actuator faults with a functional test before dispatching, to act on information that exists only in messages, to treat requests that affect other people or equipment as requests rather than commands, to escalate possible hazards to the facility manager at once with high priority, and to record a lesson after every "no fault found". The building card carries commissioning-level site knowledge of the kind a new operator learns in the first weeks: the BAS holiday calendar and three as-programmed behaviours that caused false dispatches in the first part of this study (a hot-water temperature that floats without heating demand, the reheat valve's deadband, cold drafts at minimum airflow in summer).

**Layering.** The two LLM configurations are layered on the stack and differ only in their trigger and their authority:

- **Stack + LLM copilot.** The stack runs fully, including automatic dispatch after functional tests; a reactive LLM, woken only when someone writes, handles all language. This is today's typical deployment: an FDD platform plus a chatbot.
- **Stack + LLM operator** (proposed). The stack provides control, detection, diagnosis and reflexes; its dispatch candidates become findings for the always-on LLM, which decides what to test, dispatch, change, say and escalate, and handles all language.

Both use GLM-5.3-Flash (open weights, 4-bit, served locally by llama.cpp on three H100 GPUs, low reasoning effort, temperature 0.2); the operator was also run with Qwen3.6-27B (dense, served by Ollama).
