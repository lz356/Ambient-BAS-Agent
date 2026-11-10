---
title: "From reactive copilots to ambient operators: a feasibility study of always-on large language model agents for building automation systems"
author: Liang Zhang
affiliation: University of Arizona, Tucson, AZ, USA
email: liangzhang1@arizona.edu
keywords: ambient artificial intelligence; large language model agent; building automation system; fault detection and diagnosis; occupant complaints; building energy management
bibliography: references.bib
---

<!-- Master text. Build: python paper/build.py (numbers in {{...}} come from results_macros.tex, written by experiments/analyze.py). -->

# Highlights {-}

- An always-on LLM operator fuses occupant messages and BAS data and acts unprompted
- Tested in closed loop on an EnergyPlus-driven emulated BAS with {{NFaults}} labelled faults
- Agents that watch the data repaired 1.5–2.3 times as many faults as reactive copilots
- Occupant messages drive the comfort gains but also most of the false dispatches
- An event-driven attention gate matched a 2-h polling clock but responded faster

# Abstract {-}

Large language models (LLMs) are entering building operation mainly as *reactive* copilots that answer when asked. Building problems, however, rarely announce themselves: a drifting thermostat or an air handler left running at night is visible only to someone who watches the data continuously and listens to the occupants. This paper studies the feasibility of an *ambient* LLM operator for building automation systems (BAS). The operator is an always-on agent that receives occupant and facility-manager messages together with BAS telemetry, investigates through tools, and acts within a safety envelope through temporary set-point changes, work orders, replies and notifications. It was evaluated in closed loop on an open-source, EnergyPlus-driven emulated BAS of a 12-storey office, in {{NScen}} seasonal one-week scenarios with {{NFaults}} injected faults, simulated occupant messages and a simulated maintenance crew, using local open-weight models. Always-on agents repaired {{AmbRepairRate}}–{{PolRepairRate}}% of the faults and saved {{AmbHvacSave}}–{{PolHvacSave}}% of HVAC electricity. A reactive copilot with the same model and tools achieved {{ReaRepairRate}}% and {{ReaHvacSave}}%, and a rule-based layer {{RuleRepairRate}}% and {{RuleHvacSave}}%. The gap came from faults that nobody feels and was reproduced with a second model. Occupant messages revealed faults hidden by the control loop and drove the comfort gains, but caused most false dispatches. An event-driven attention gate matched a two-hourly polling clock on outcomes at similar cost (about 12 wake-ups and 300–340 thousand tokens per building-day), while replying three times faster and shedding more load during demand response. Precision was the main obstacle: {{AmbFalseWo}} of {{AmbNWo}} work orders found no fault, mostly owing to missing site knowledge.

# Introduction {#sec:intro}

Commercial buildings are operated through building automation systems (BAS) that sample hundreds to thousands of points and execute control sequences on them. Faults are common and costly: drifting sensors, stuck dampers and valves, schedules left in override and degraded equipment routinely waste a substantial share of HVAC energy and cause comfort problems, and commissioning studies report median whole-building savings in the order of 15% once such problems are found and fixed [@mills2011commissioning]. Decades of research on automated fault detection and diagnosis (FDD) [@katipamula2005review1; @kim2018fddreview] and rule sets such as APAR [@schein2006apar] have produced detectors, but detection alone does not operate a building. Somebody must interpret alarms, decide which are real, connect them with what occupants report, decide whether to compensate or to dispatch a technician, and follow up. In most buildings this "somebody" is an overloaded operator who reacts to hot/cold calls and to the loudest alarm.

Large language models (LLMs) appear well suited to this interpretive layer: they read free text, know HVAC engineering, can call tools and can explain their reasoning [@yao2023react; @wang2024agentsurvey]. A rapidly growing literature applies them to building energy modelling, control and data access [@zhang2024llmbem; @zhang2024llmcontrol; @zhang2025opportunities; @neubauer2026llm]. Almost all of these systems, however, are *reactive*: they answer a question, execute a request or run a fixed control step. A recent critical review of 66 studies concludes that autonomous agentic operation remains at the research stage [@neubauer2026llm]. In medicine, by contrast, *ambient* AI—systems that listen continuously in the background and produce documentation or prompts without being asked—has moved into routine clinical practice [@tierney2024ambient], and in software engineering "ambient agents" that are triggered by event streams rather than by chat messages have become a design pattern [@langchain2025ambient]. The underlying idea, Weiser's vision of computing that recedes into the environment [@weiser1991computer] and the ambient intelligence (AmI) agenda for buildings [@cook2009ambient; @depaola2014intelligent], is old; what is new is a reasoning engine able to make sense of heterogeneous, unstructured evidence.

This paper asks whether an *ambient LLM operator* for a BAS is feasible and valuable. The operator (i) perceives two streams continuously—natural-language messages from occupants and the facility manager, and the BAS telemetry with alarms and grid signals; (ii) is woken by an inexpensive attention gate (normal-behaviour models, expert rules, alarm onsets, demand-response signals, messages, routine reviews and self-scheduled follow-ups) rather than by a fixed clock or by a person; (iii) investigates through read tools and acts through a bounded set of write tools—temporary set-point changes inside a safety envelope, work orders to a maintenance crew, replies to occupants and notes to the facility manager; and (iv) keeps a working memory of cases, actions and technician feedback.

Three questions are addressed: (RQ1) Does the ambient paradigm improve building outcomes—faults repaired, comfort, energy, cost—relative to the BAS alone, a conventional rule-based supervisory layer, a reactive LLM copilot and a clock-driven LLM agent? (RQ2) Which ingredients matter—the occupant stream, the machine detectors, the memory, the sensor tier, the model? (RQ3) What does always-on operation cost in LLM inference, and how does the attention gate change that cost?

Because faults cannot be staged in occupied buildings and ground truth is unknown there, the study is conducted in closed loop on an emulated BAS: EmuBAS [@zhang2026emubas], an open-source emulator in which EnergyPlus [@crawley2001energyplus] provides the physics of the DOE large-office reference building [@deru2011reference] and an explicit real-world layer provides sensor errors, stochastic occupancy, occupant comfort feedback and labelled faults. The contributions are:

1. The concept and an open implementation of an ambient LLM operator for BAS that fuses occupant language and telemetry, with an attention gate, tool interface, safety envelope, memory and follow-up mechanism.
2. A closed-loop evaluation protocol for proactive building agents: free-text occupant messages generated from the simulated thermal state, scripted facility-manager requests, a simulated maintenance crew that repairs faults only when a work order names the right equipment, and truth-based outcome metrics.
3. A comparison of five operating paradigms in {{NScen}} seasonal scenarios with {{NFaults}} faults, ablations of the main ingredients, and an analysis of inference cost and failure modes.

# Related work {#sec:related}

**LLMs for building operation.** LLM applications in buildings include energy modelling [@zhang2024llmbem], interpretable control [@zhang2024llmcontrol; @ahn2023alternative], HVAC set-point control in simulation [@song2023pretrained; @bhatt2026thermollm; @anon2026hierarchical] and automated control design [@hu2025autocontrol]. Office-in-the-Loop used a multimodal model with sensor data and comfort votes to adjust set points of a real office on a fixed period and reported large energy savings [@sawada2025office; @sawada2024office]. Agentic frameworks have been proposed for building operation tasks [@jiang2026optagent; @yan2025general], smart spaces [@saleh2025llm; @saleh2025usercentrix] and industrial automation [@vyas2025autonomous]. "Chat with your building" systems answer questions over BAS data and semantic models [@lee2025jarvis; @mulayim2025extraction; @mulayim2026buildingqa; @brickqa]. Commercial virtual building assistants follow the same request–response pattern [@brainbox2024aria]. Reviews [@zhang2025opportunities; @liu2025large; @wan2025exploring; @amangeldy2025aipowered; @neubauer2026llm] consistently identify autonomy, grounding and evaluation as open problems.

**Ambient AI in buildings.** He and Jazizadeh introduced "human-centred ambient AI" for smart buildings and an LLM-based energy-management agent with a perception–reasoning–action loop, evaluated on residential data with user queries [@he2025context; @he2025dissertation]; their survey found that users prefer semi-automatic operation in which the agent proposes and the user confirms. Ly et al. combined a background threshold-automation agent with a separate conversational assistant [@ly2025smart; @ly2024autonomous]. None of these systems fuses a continuous occupant message stream with continuous telemetry monitoring, closes the loop through maintenance, or is evaluated against injected faults with ground truth.

**FDD with and without LLMs.** Rule-based [@schein2006apar], model-based and data-driven FDD are mature [@katipamula2005review1; @kim2018fddreview], and labelled datasets exist [@granderson2023dataset]. LLMs have been used to diagnose faults from data descriptions [@zhang2025domain; @lee2025exploring; @anon2025advancing] and to generate detection rules [@lin2025pillm]. These works evaluate offline diagnosis accuracy; the question of who acts on a diagnosis, when, and with what consequences is not addressed.

**Occupant feedback and complaints.** Unsolicited hot/cold complaints are frequent and informative [@federspiel1998complaints; @goins2013complaints], and maintenance work-order text has been mined for fault statistics [@gunay2019text; @dutta2020method]. LLMs have been applied to comfort chatbots and preference learning [@arslan2025thermalcomfortbot; @liu2026conversational], and LLM-simulated occupants have been studied, with caution about their realism [@li2025tceval; @yang2024llmdt; @sasaki2025llmdriven]. Complaints have not been used as a sensor *jointly* with telemetry by an autonomous agent.

**Proactive agents.** Outside buildings, proactive agents that anticipate needs from context have been studied in dialogue [@deng2023survey], software assistance [@lu2024proactive], sensing-driven assistants [@yang2025proagent] and smart homes [@king2024sasha]; home energy management agents schedule loads on request [@michelon2025llm; @elmakroum2025agentic; @elmakroum2026conversational; @jonah2026llms]. ProAgent showed that on-demand sensing reduces the cost of proactivity [@yang2025proagent], a point taken up here by the attention gate.

**Gap.** To the author's knowledge, based on a structured search of more than 60 queries across journals, conference proceedings and preprint servers up to November 2026 (archived with the code), no study has evaluated an always-on LLM agent that fuses occupant/operator language with continuous BAS telemetry, acts unprompted across fault handling, comfort, energy and demand response, and is evaluated in closed loop against ground-truth faults. Test beds such as BOPTEST [@blum2021boptest], Sinergym [@sinergym2021], CityLearn [@vazquez2019citylearn] and ACTB [@marzullo2022actb] benchmark controllers but provide neither occupant language nor a maintenance loop; EmuBAS provides the labelled real-world layer used here.

# The ambient BAS operator {#sec:method}

## Design principles borrowed from ambient AI

The operator transfers five widely used ambient-AI techniques to the BAS setting (Fig. @fig:arch):

1. **Continuous multi-stream perception** (as in ambient clinical scribes that listen to the whole encounter [@tierney2024ambient]): the operator receives *all* messages and *all* telemetry, not only explicit requests.
2. **Wake-on-salience** (as in wake-word and on-demand sensing [@yang2025proagent]): cheap always-on detectors decide when the expensive reasoner is invoked.
3. **Event-driven agent inbox with human-in-the-loop tiers** (as in ambient software agents [@langchain2025ambient]): each wake-up processes a batch of events; actions are classified as *autonomous* (reversible, inside the envelope), *dispatch* (a person acts physically) and *escalate* (notify the facility manager).
4. **Persistent context**: working memory of open cases, own actions, work orders and technician feedback carried between wake-ups.
5. **Self-scheduled follow-up**: the agent may ask to be woken again to verify the effect of an action.

![Architecture of the ambient BAS operator and the closed-loop evaluation in EmuBAS.](figures/fig_arch.png){#fig:arch width=100%}

## Perception streams

**Occupant messages.** Occupants write free text through a messaging channel ("Too cold. room 7518.", "feels like a sauna at floor 12, where the afternoon sun comes in"). Location is often vague: explicit floor and orientation, room numbers that require the building's numbering convention, landmarks and sun position that require world knowledge, abbreviations and typos. Messages may also be about indoor air quality or unrelated to HVAC.

**Facility-manager requests.** Announced meetings, demand-response (DR) notices, price warnings, budget instructions and building events arrive as free text.

**Telemetry.** The operator sees the BAS present values and trends of the exposed point tiers, the active alarms and the grid signals (price, carbon intensity, DR event flag). Occupant-feedback counters and comfort indices that EmuBAS computes from the truth are hidden from the agent; occupants are observable only through what they write.

## Attention gate

At every 5-min BAS sample three detector families run on the *observed* values:

**Normal-behaviour models (NBM).** For each of $m$ monitored points (AHU temperatures, outdoor-air fraction, fan power and speed, duct pressure, valve and damper positions, zone temperatures and airflows, plant temperatures and powers, meters; $m \approx 70$) a gradient-boosted regression tree model [@pedregosa2011sklearn] $\hat y_j = f_j(\mathbf{x})$ is trained on three weeks of fault-free operation preceding the episode, with features $\mathbf{x}$ = time of day (linear and harmonic), day type corrected by the BAS's own occupancy mode (holidays), occupied flag, outdoor temperature (current and 3-h mean), humidity and solar irradiance. An anomaly event is raised when

$$ |y_j - \hat y_j| > \max\left(z^\ast \sigma_j,\ \delta_j\right) \quad \text{for } p \text{ consecutive samples}, $$

where $\sigma_j$ is the validation residual standard deviation, $z^\ast = 4$, $\delta_j$ a physically meaningful minimum deviation (e.g. 1.5 K for zone temperature, 25 percentage points for damper and valve positions) and $p = 9$ (45 min). NBMs are muted for 1.5 h after BAS mode changes, where start-up transients dominate.

**Expert rules** on standard points: persistent zone temperature excursions (>1.5 K beyond the active set point for 30 min while occupied), supply-air temperature deviation (>2 K), fan operation in unoccupied night hours, outdoor-air fraction above 50% while the outdoor air is hotter than the return air, missed economizer opportunity, and reheat while the zone is warm.

**Alarms and grid signals**: onsets of BAS alarms, the start of a DR event, price spikes.

Each event carries the equipment it concerns and is subject to a 12-h cooldown. Events suppressed for equipment the agent has itself overridden avoid the agent chasing its own actions. Occupant and facility-manager messages are always salient. Events and messages are batched for 20 min (high-severity events immediately); weekday reviews at 07:00 and 19:00 and self-scheduled follow-ups (at most one per wake-up, at least 1 h ahead, at most three pending) complete the wake-up policy.

## Reasoning and tools

At each wake-up the LLM receives a system prompt with its role, goals (safety and comfort, faults repaired, energy and cost, communication), an operating policy (verify before acting; treat messages as evidence; consider sensor faults when occupant reports contradict the thermostat; prefer root-cause repair; dispatch only on two independent pieces of evidence; keep set-point changes temporary; pre-condition announced events; shed load in DR events) and a building card (zones and their locations, room-numbering convention, AHU–zone map, point naming, set points, tariff and a short sequence of operations), followed by the new messages and events, technician feedback and its memory. It then runs a ReAct-style tool loop [@yao2023react] of at most ten turns with the tools of Table @tbl:tools.

| Tool | Purpose | Tier |
|---|---|---|
| get_building_overview, get_zone_status, get_equipment_status, read_points, get_trend, get_anomalies | read present values, trends, NBM deviations and alarms | read |
| link_message_to_zone | record the interpretation (zone, category) of a message | read |
| adjust_zone_setpoint (±2 K), write_setpoint (zone/AHU/plant set points) | temporary override, priority 10, ≤12 h, inside envelope | autonomous |
| release_override | release own override | autonomous |
| reply_to_message | answer an occupant or the manager | autonomous |
| create_work_order (equipment, category, description, urgency) | dispatch the maintenance crew | dispatch |
| notify_operator | escalate anything outside authority | escalate |
| update_case_notes, schedule_followup | working memory and follow-up | — |

: Tools available to the LLM operator. {#tbl:tools}

**Safety envelope.** Every write is checked: only listed set points may be written, values must lie inside fixed bounds (zone offset ±2 K, cooling set point 22.5–26.5 °C, heating 19.5–22.5 °C, supply-air 12–18 °C, chilled water 5.5–10 °C, hot water 60–82 °C), durations are capped at 12 h and the number of writes per wake-up is limited. Rejected writes are returned to the agent with the reason, so it can escalate instead.

# Experimental design {#sec:design}

## Test bed

EmuBAS [@zhang2026emubas] advances the DOE large-office reference model (Chicago, 12 storeys, 46,320 m²; 16 thermal zones with VAV reheat boxes on four AHUs with economizers; two chillers, a cooling tower and a gas boiler) [@deru2011reference] in 5-min steps through the EnergyPlus 23.2 Python API. Its outer layer applies realistic sensor errors, stochastic occupancy and a library of labelled faults; BAS controllers act only on observed values; and it computes per-zone PMV/PPD [@fanger1970thermal; @iso7730] and occupant feedback. Hot/cold complaints are Poisson with rate $N\, r_c\, \mathrm{PPD}/100$ split by the sign of PMV, where $N$ is the number of occupants and $r_c = 0.08\ \mathrm{h^{-1}}$. The ambient operator runs in lock-step: the simulation is suspended while the agent reasons, so wall-clock latency of the LLM does not distort the building dynamics, and a timestamp-consistent picture is obtained.

## Human streams

Each simulated complaint is reported as a message with probability 0.2 (at most two per zone and hour), phrased from a template bank with a randomly drawn location style; stale-air and odour messages are generated from CO~2~ (>1100 ppm) and TVOC (>600 µg/m³) truth, and about two off-topic messages arrive per working day. The keyword-and-regex parser of the rule-based baseline, which includes a room-number lookup, locates {{RuleZoneAcc}}% of the thermal messages correctly; landmark and sun-position descriptions defeat it by design. Facility-manager requests are scripted per scenario (Table @tbl:scen).

## Simulated maintenance crew

A work order names an equipment item and a fault category from a fixed taxonomy. The crew works weekdays 07:00–17:00 and arrives four working hours after a normal order (two for urgent ones). It inspects the named equipment (and, for zones, the VAV box and thermostat); if a repairable injected fault is active there, the fault is cleared. A wrong category does not prevent repair but adds a second visit four working hours later. If nothing is found, the order closes as "no fault found" (a false dispatch). The crew's findings are fed back to the agent. Each visit is priced at \$250.

## Scenarios

{{NScen}} one-week scenarios (Monday–Sunday) cover the seasons (Table @tbl:scen). Each contains three to five repairable faults chosen from the EmuBAS library across sensor, actuator, equipment and control layers—some that occupants feel (drifting or biased thermostats, stuck VAV dampers, failed reheat valves, a stuck cooling valve), some that only the data reveal (air handler left in occupied mode overnight, disabled economizer, chiller and boiler fouling)—and events that require foresight or coordination (announced meetings, DR events, a price spike, a heat wave, a fire drill, an open window, a paint odour). Faults persist until repaired.

| Scenario | Dates (2023) | Faults (persist until repaired) | Events and requests |
|---|---|---|---|
| S1 Summer | 10–16 Jul | core thermostat drift +0.8 K/d; AHU-3 OA damper stuck 100%; reheat valve stuck open (ground east) | announced 60-person meeting; DR event Fri 14–17 h (300 kW) |
| S2 Late summer | 14–20 Aug | AHU-2 schedule always on; VAV damper stuck 15% (top north); chiller fouling; AHU-1 economizer disabled; window left open | price spike Wed 13–17 h |
| S3 Spring | 15–21 May | AHU-2 economizer disabled; reheat valve stuck open (top core); zone sensor bias −2 K (mid west); paint odour source | budget instruction; unannounced occupancy surge |
| S4 Winter | 16–22 Jan | reheat valve stuck closed (ground west); AHU-4 heating valve stuck closed; boiler fouling; occupant thermostat override +3 K | DR event Thu 7–10 h; announced workshop |
| S5 Autumn | 9–15 Oct | VAV loop mistuned (×8 gain); AHU-3 SAT reset disabled; thermostat drift −0.8 K/d (top east); AHU-1 always on from Fri 18 h | fire drill (building empty 1 h) |
| S6 Heat wave | 19–25 Jun | core thermostat bias +2 K (ground); AHU-4 supply-fan failure; AHU-2 cooling valve stuck closed | +5 K heat wave Tue–Thu; DR event (400 kW) |

: Scenarios. {#tbl:scen}

## Compared operating paradigms

- **BAS only**: the native sequences; nobody responds to messages or alarms (status quo without supervisory intelligence).
- **Rule-based**: a conventional smart-BMS layer: keyword/regex ticket parser with room lookup; a ±1 K zone nudge after two same-direction complaints from a zone within 2 h; work orders generated from expert rules and alarms with a fixed category map; a scripted ±2 K DR shed when the DR flag rises; template replies.
- **Reactive LLM**: the same LLM, prompt, tools and envelope, woken only when a person writes (the copilot paradigm).
- **Polling LLM**: woken every 2 h on a clock, with everything accumulated since the last wake-up (messages and detector events).
- **Ambient LLM** (proposed): woken by the attention gate as described in @sec:method.

All LLM paradigms use GLM-5.3-Flash (an open-weight model, 4-bit GGUF quantisation, served locally by llama.cpp on three NVIDIA H100 GPUs, low reasoning effort, temperature 0.2). Ablations of the ambient agent remove the occupant stream (occupant messages are neither delivered nor answered), the NBM detectors, or the working memory; restrict the visible points to the standard tier of today's BAS; raise the reasoning effort; or replace the model with Qwen3.6-27B (dense, served by Ollama); the reactive paradigm was also run with Qwen3.6-27B to check that the paradigm comparison does not depend on the model. Removing the occupant stream or the detectors and changing the model were run on all scenarios; for cost reasons the standard-tier and no-memory variants were run on S1 and S6 and the high-reasoning variant on S1 only.

## Metrics

All outcomes are computed from the emulator truth, which the agents never see:

- **Faults**: share of injected faults with a work order on the owning equipment created after fault onset (dispatched), share repaired within the episode by such an order (orders written before the onset earn no credit), diagnosis accuracy (category correct among dispatched faults), time from onset to the first correct-equipment work order, number of work orders and false dispatches (closed with "no fault found").
- **Comfort**: occupant-weighted thermal discomfort (person-hours with |PMV| > 0.5), the occupied temperature-band violation (K·h outside a fixed 20.5–24.5 °C band, independent of any set-point change by the agents) and the total number of complaints occupants generate (reported or not).
- **Energy and grid**: building and HVAC electricity, gas, cost under the time-of-use tariff, CO~2~ with a time-varying marginal grid intensity, peak 15-min demand and mean demand during DR events.
- **Communication**: response rate and median reply delay; zone-localisation accuracy of thermal messages.
- **Cost of operation**: wake-ups, LLM calls, prompt and completion tokens and LLM wall time per building-day, guardrail rejections.

Relative savings are computed against the BAS-only run of the same scenario and seed, so stochastic occupancy, sensor noise and message streams are identical up to the effect of the agent's own actions.

# Results {#sec:results}

## Overall outcomes

Table @tbl:overall and Fig. @fig:kpis summarise the {{NScen}} scenarios (42 building-days). The two always-on paradigms—the ambient agent woken by the attention gate and the polling agent woken every 2 h—formed a clear group ahead of the others. They repaired {{AmbRepairRate}}% and {{PolRepairRate}}% of the faults (reactive copilot {{ReaRepairRate}}%, rules {{RuleRepairRate}}%), saved {{AmbHvacSave}}% and {{PolHvacSave}}% of HVAC electricity (copilot {{ReaHvacSave}}%, rules {{RuleHvacSave}}%) and reduced occupied temperature-band violations by {{AmbBandRed}}% and {{PolBandRed}}% (copilot {{ReaBandRed}}%, rules {{RuleBandRed}}%). Whole-building cost savings are small ({{AmbCostSave}}–{{PolCostSave}}%) because plug and lighting loads, which no agent touches, dominate the electricity bill of the large office; the HVAC share is the relevant scale for a supervisory layer.

All LLM paradigms reduced occupant-weighted thermal discomfort (ambient {{AmbDiscomfortRed}}%, polling {{PolDiscomfortRed}}%, copilot {{ReaDiscomfortRed}}%), whereas the rule-based layer, with fixed ±1 K nudges, *increased* it by {{RuleDiscomfortRed}}%. Between the two always-on paradigms the polling agent was better on discomfort in five of six scenarios. It made fewer single-zone offsets (201 against 272) and more supply-air temperature resets at the air handler (130 against 83). Seeing two hours of messages at once apparently led it to treat many "too cold" reports as one system-level cause, cold supply air at minimum flow, rather than answering them one by one.

<!-- include: table_overall.md -->

: Outcomes summed over the {{NScen}} one-week scenarios (savings relative to the BAS-only run of the same scenario and random seed). Work orders / no fault found: total orders written and those closed without finding a fault. {#tbl:overall}

![Main outcomes by operating paradigm over the {{NScen}} scenarios. Savings and reductions are relative to the BAS-only run of the same scenario.](figures/fig_kpis.png){#fig:kpis width=100%}

Per-scenario results (Table @tbl:perscen) show that the aggregate is driven by different mechanisms in each season. In the late-summer week (S2), the ambient agent saved 29.6% of HVAC electricity, mostly by catching AHU-2 running through the night 2.8 h after the schedule fault began and the disabled economizer of AHU-1, which the rule-based layer flagged about 60 h later and with a wrong category. In spring (S3) the saving (18.9%) came from the disabled economizer of AHU-2—a fault that neither the rules nor the reactive copilot dispatched—and from closing a reheat valve stuck open. In the heat wave (S6) all three faults were repaired and band violations fell from 996 to 213 K·h, while the repaired cooling valve and supply fan restored cooling and so *raised* peak demand. Energy saving and fault repair are therefore not the same objective: some faults (failed cooling, stuck-closed heating valves) save energy while they persist. The same holds for comfort. In S3 the fault-free building is {{SThreeFaultFreeDiscPct}}% *less* comfortable by the PMV metric than the faulted one, because the reheat valve stuck open warms the core zones, which are cool in spring; every paradigm that repaired it was penalised on PMV discomfort while temperature-band violations fell. In S5 discomfort is so low (about 550 person-h per week) that its relative changes are noise. The fixed-band metric is not affected by either artefact, which is why both are reported.

<!-- include: table_scenarios.md -->

: Results per scenario. Repaired: injected faults removed by the crew after a work order created after fault onset. {#tbl:perscen}

## Fault outcomes

Fig. @fig:faults shows, for every injected fault, how long each paradigm took to write the first work order naming the faulty equipment. The ambient agent dispatched {{AmbDetRate}}% of the faults, the rule-based layer {{RuleDetRate}}% and the reactive copilot {{ReaDetRate}}%. Unmatched mean dispatch times favour the rules ({{RuleMeanTtdH}} h against {{AmbMeanTtdH}} h) only because the rules find the easy faults; on the {{MatchNRule}} faults that both found, the ambient agent dispatched in {{MatchTtdAmbRule}} h on average against {{MatchTtdRule}} h for the rules, and on the {{MatchNRea}} faults shared with the reactive copilot in {{MatchTtdAmbRea}} h against {{MatchTtdRea}} h. The ambient agent found {{OnlyAmbVsRule}} faults that the rules missed (the drifting core thermostat and the stuck outdoor-air damper in S1, the disabled economizer in S3 and the biased thermostat in S6) and missed {{OnlyRuleVsAmb}} that the rules caught (the −2 K sensor bias in S3). Relative to the reactive copilot it found {{OnlyAmbVsRea}} more faults, mostly data-only faults that produce no complaints: schedules, economizers, a stuck damper and a heating-coil valve. The ambient and polling agents found largely the same faults ({{MatchNPol}} in common; {{OnlyAmbVsPol}} found only by the ambient agent, {{OnlyPolVsAmb}} only by the polling agent) at similar speed ({{MatchTtdAmbPol}} h against {{MatchTtdPol}} h on the common faults).

![Time from fault onset to the first work order on the faulty equipment. Diamonds: equipment correct, category wrong; crosses at the right: never dispatched. Faults to the right of the "never" line for all paradigms (chiller and boiler fouling, the open window, PID mistuning, the disabled supply-air reset, the S5 drift) were not found by anyone.](figures/fig_faults.png){#fig:faults width=92%}

Six faults were found by no paradigm. Slow fouling of the chiller and boiler produces a gradual efficiency change that the normal-behaviour models absorbed; a mistuned VAV loop and a disabled supply-air reset are invisible at the 5-min resolution of the trends the agent reads; and the S5 thermostat drift began two days before a weekend. The open window in S2 was reported by occupants as draughts but read as a VAV problem.

Repair rates are bounded by the crew calendar as much as by detection: in S5, AHU-1 left in occupied mode from Friday 18:00 was dispatched by the ambient agent at 00:45 on Saturday (and by the rules at a similar time), but the crew works only on weekdays, so the fault was still open at the end of the episode.

**False dispatches are the main weakness.** {{AmbFalseWo}} of the ambient agent's {{AmbNWo}} work orders were closed with "no fault found" (polling {{PolFalseWo}} of {{PolNWo}}; reactive {{ReaFalseWo}} of {{ReaNWo}}; rule-based {{RuleFalseWo}} of {{RuleNWo}}). At \$250 per visit, the ambient agent's false dispatches would cost about \$1,750 per building-week—more than its energy-cost saving in this building. Their content is instructive. Fourteen named a "stuck" reheat valve because the heating-loop output was above zero while the valve stayed closed; in the emulated building, a small heating-loop output with the zone at its heating set point does not open the valve, a relationship absent from the building card. Twelve named a zone sensor because occupants kept reporting cold while the thermostat read at the set point—the PMV-driven complaint model produces exactly this pattern for cold supply air at minimum flow, so the agent's reasoning was plausible but the remedy was not. Four concerned the hot-water loop, whose temperature floats when there is no heating demand in summer although the card states a constant 82.2 °C set point. Most false dispatches therefore trace back to missing or inaccurate site knowledge rather than to random hallucination, which matters for deployment (@sec:discussion).

## Occupant interaction

All paradigms with an occupant channel answered essentially every message (response rate > 98%). The ambient agent and the copilot replied after a median {{AmbReplyMin}} min, which equals the batching window of the gate, and the polling agent after {{PolReplyMin}} min; the rule-based layer replies instantly with a template. The LLM located {{AmbZoneAcc}}% of thermal messages in the right zone ({{RuleZoneAcc}}% for the regex parser with room lookup) and labelled {{AmbCatAcc}}% of messages with the right category (hot, cold, air quality, odour, not HVAC). Replies were specific and honest about the action taken, e.g. to *"hi – it's chilly at 5th floor, where the afternoon sun comes in"*: *"We checked the 5th-floor south zone: it's running at 23.0 °C with cold 13 °C supply air and no reheat, so it is indeed being overcooled. We've temporarily raised the cooling set point by 1 K for the next 6 hours…"*. The example also shows a typical error: the afternoon sun points to the west zone, not the south one. Off-topic messages (a broken coffee machine) were forwarded to the facility manager instead of being acted on.

## Energy, demand response and cost of operation

The ambient agent shed on average {{AmbDrShedKw}} kW during the demand-response windows, against {{PolDrShedKw}} kW for the polling agent, which may first notice the event up to 2 h after it starts, {{RuleDrShedKw}} kW for the scripted ±2 K shed of the rule-based layer and {{ReaDrShedKw}} kW for the reactive copilot, which acts on a DR event only if the facility manager mentions it. The extra shed came from combining zone cooling set-point relaxation with supply-air temperature, duct static pressure and chilled-water set-point resets inside the envelope, and from topping up the shed when the agent's own follow-up during the event found it short of the target (S1: 104 kW against 40 kW for the rules; S6: 212 kW against 96 kW). In the winter morning event (S4) none of the paradigms shed load, since the electric load at that time is not HVAC-driven.

Always-on operation was affordable. The ambient agent woke {{AmbInvPerDay}} times per building-day and processed about {{AmbKtokPerDay}} thousand tokens with {{AmbLlmMinPerDay}} min of LLM computation on local hardware, 1.7 times the cost of the reactive copilot ({{ReaInvPerDay}} wake-ups, {{ReaKtokPerDay}} thousand tokens) and about the same as the polling agent ({{PolInvPerDay}} wake-ups, {{PolKtokPerDay}} thousand tokens). Of the 531 wake-ups, 49% were caused by messages, 24% by the agent's own follow-ups, 17% by detector or grid events and 11% by the morning and evening reviews. The gate raised {{AmbEventsPerDay}} events per day in the faulted scenarios but only about 1.4 per day in the fault-free weeks (including scheduled grid events), so most of the LLM's attention went where something was happening. None of the {{AmbWrites}} set-point writes violated the envelope; the {{AmbGuardRej}} rejected writes (all in the heat wave) were attempts to exceed the write budget of a single wake-up and were returned to the agent.

![Inference cost against outcome for the LLM paradigms (circles: GLM-5.3-Flash; squares: Qwen3.6-27B).](figures/fig_compute.png){#fig:compute width=92%}

## Ablations and model choice

Table @tbl:ablation and Fig. @fig:ablation compare each variant with the full ambient agent on the scenarios it was run on.

*Occupant stream.* Without messages the agent woke half as often and its token use fell by 62%. It still repaired as many faults (57%), since most repairable faults also leave traces in the data, but discomfort rose above the BAS-only level (−5.3%), because nobody acted on the complaints. False dispatches fell from 42 to 12. The occupant stream is therefore both the source of the comfort benefit and the main source of false dispatches. Complaints are informative about *where* people are uncomfortable but ambiguous about *why*, and the agent too often turned that ambiguity into a work order.

*Detectors.* Removing the NBM detectors, while keeping rules, alarms and grid events, reduced repairs by 4 percentage points and HVAC saving by 1.4 points. Discomfort reduction and diagnosis accuracy improved. The 70 residual monitors added wake-ups (1.8 per day) that were mostly spent on explained deviations. They paid off only for faults that no rule covers, such as the stuck outdoor-air damper of S1.

*Memory.* Without working memory, the agent wrote 61 work orders on S1 and S6 instead of 16, and 43 of them found nothing. It re-dispatched the same zone up to five times because it could not see its earlier orders or the crew's findings. Memory is not optional for an always-on agent.

*Sensor tier, reasoning effort, model.* Restricting the agent to the points of a standard BAS did not reduce repairs on S1 and S6. In those scenarios the faults are visible at standard points. High reasoning effort repaired all three S1 faults with correct categories, at 2.2 times the tokens, on one scenario only. Qwen3.6-27B, a dense model of similar size, gave the same picture as GLM-5.3-Flash: a similar repair rate (61%) and HVAC saving, better diagnosis accuracy and lower discomfort reduction. Run as a reactive copilot, Qwen3.6-27B repaired only 26% of the faults, so the gap between always-on and reactive operation does not depend on the model.

These comparisons rest on one random seed per scenario. Per scenario, the difference in discomfort reduction between the ambient and polling agents ranged from −8 to +32 percentage points. Aggregate differences of a few points between LLM variants should therefore not be over-interpreted. The robust findings are those that hold across scenarios and for both models. In no scenario did a reactive agent repair more faults than an always-on agent with the same model, and it repaired fewer in three (GLM) and four (Qwen) of the six. The occupant stream and memory had large effects on comfort and false dispatches.

<!-- include: table_ablation.md -->

: Ablations, each compared with the full ambient agent on the same scenarios. {#tbl:ablation}

![Change caused by each ablation relative to the full ambient agent on the same scenarios (percentage points; for false dispatches, count). Blue: better; orange: worse.](figures/fig_ablation.png){#fig:ablation width=100%}

## Case study: one summer week (S1)

Fig. @fig:episode shows the S1 week, in which two faults illustrate the two halves of the ambient operator. On Monday 08:00 the core thermostat of floors 2–11 starts drifting upwards by 0.8 K per day. The BAS cools harder to meet the false reading, the core zone—the largest and most densely occupied in the building—becomes cold, and cold complaints arrive from "near the elevators" on several floors. Neither the thermostat value nor its NBM residual looks abnormal, because the controller holds the wrong reading at its set point; only the people notice. The rule-based layer nudged set points after pairs of complaints but never dispatched. Both LLM paradigms connected the messages across floors and wrote a work order on the core VAV box—the reactive copilot on Tuesday afternoon, the ambient agent on Wednesday: *"Recurring localised cold complaints in core zones floors 2–11 (near elevators/open office) … Zone thermostat reads at/above cooling SP (25.1 °C) while occupants feel cold."* Both attributed the cause to cold-air dumping rather than to the sensor, so the category was wrong, but the crew inspecting the VAV box and its thermostat found and corrected the drift. Language understanding, not always-on operation, is what made this fault findable.

The second fault is one nobody complains about. On Tuesday 10:00 the outdoor-air damper of AHU-3 sticks fully open in 30 °C weather; the cooling coil compensates and the zones stay comfortable. No message mentioned it, so the reactive copilot was never prompted to look, and the rules did not cover it. The ambient agent was woken by persistent mixed-air residuals and on Saturday wrote: *"OA damper stuck at 100% open: OAD-POS 100% vs OAD-CMD 41.5%, OA-FRAC ≈ 97% while OA-T 30.3 °C > RA-T 24.4 °C … Cooling coil compensating (CCV 55%, 265 kW)."* It took four days because on mild mornings a fully open damper is indistinguishable from normal free cooling, and the agent's routine reviews explained the mixed-air anomalies in exactly those terms; the order remained open at the end of the week because the crew does not work on weekends. The same pattern—data-only faults found only by the paradigm that watches the data—accounts for most of the difference in faults dispatched between the ambient agent and the copilot (economizers, schedules, dampers and coil valves in Fig. @fig:faults).

![S1 week: hourly discomfort (top) and occupant thermal messages and work orders (bottom).](figures/fig_episode_S1_summer.png){#fig:episode width=100%}

## Failure modes

Reading all transcripts revealed four recurring failure modes.

1. **Over-dispatching.** The agent preferred a work order over further observation, even though the system prompt states that dispatch costs \$250 and requires two independent pieces of evidence. After a "no fault found" it sometimes re-dispatched the same symptom under a different equipment tag (WO009–WO011 in S2: boiler, then hot-water loop, then flow sensor).
2. **Missing site knowledge.** The S5 week starts on a public holiday that the BAS honours; the agent read all air handlers off at 07:00 as a schedule fault and dispatched. The reheat-valve and hot-water-loop false dispatches above have the same root: the sequence of operations the agent was given was incomplete.
3. **Compensation instead of diagnosis.** Repeated complaints from one zone were often answered with repeated set-point offsets before a root cause was sought, as in the reactive paradigm; follow-ups mitigated but did not eliminate this.
4. **Lucky repairs.** A work order with the right equipment but a wrong explanation (the S1 drift) leads to a repair because the crew inspects the equipment, not the hypothesis. Repair credit therefore overstates diagnostic skill; diagnosis accuracy ({{AmbDiagAcc}}%) is the stricter measure.

# Discussion {#sec:discussion}

## Is there value in an ambient operator?

The results support a qualified yes, and they say where the value comes from. Against the BAS alone, the always-on agents found and had repaired more than half of the injected faults. They cut HVAC electricity by 12–13% and occupied temperature-band violations by about two-thirds, answered every occupant message with a specific reply, and shed load during demand-response events. Against the alternatives, the picture is more nuanced and more useful:

- **Watching the data is what matters most.** The reactive copilot used the same model, prompt, tools and envelope as the always-on agents but repaired roughly a third fewer faults, and the gap was reproduced with a second model. Faults that occupants do not feel (schedules, economizers, a stuck outdoor-air damper, a heating-coil valve) were dispatched only by agents that looked at the building without being asked. The energy savings and most of the DR shed came from the same source.
- **How the agent is woken matters less than whether it looks.** An event-driven gate and a plain 2-h clock produced the same fault outcomes at the same cost in this building. Faults persist for days, so detecting them one hour earlier or later hardly matters. With about six messages and several detector events per day, a 2-h clock rarely wakes to nothing. The gate did pay off where latency matters: replies came in 20 instead of 60 min, and the DR shed was 106 instead of 67 kW, because the gate wakes the agent when the event starts. The polling agent, in turn, made better comfort decisions by seeing more messages at once. A practical design may combine the two: a periodic review that batches routine messages, plus event wake-ups for time-critical signals (DR, price, alarms, urgent requests).
- **Complaints are a sensor, but a noisy one.** The S1 drift shows that people detect faults that the control loop hides from the data. All LLM paradigms used this sensor; the rules could not. Removing the occupant stream cost the comfort benefit but removed more than two-thirds of the false dispatches, because complaints say where people are uncomfortable more reliably than why.
- **Against a rule-based supervisory layer**, the LLM paradigms win on everything that involves language and on comfort, where the rules made matters worse. The rules remain more precise dispatchers ({{RuleFalseWo}} of {{RuleNWo}} orders false). This argues for keeping rules in the loop as one of the agent's evidence sources rather than replacing them.

The value is bounded by things outside the agent. The crew calendar left two detected faults unrepaired over a weekend. Six faults were invisible to every paradigm at the available data resolution. And whole-building cost savings are small ({{AmbCostSave}}–{{PolCostSave}}%) because most of the electricity in an office is not used for HVAC. In buildings with worse baseline operation, where schedules, economizers and overrides are more often wrong, the opportunity is larger, and commissioning studies suggest that this is the usual case [@mills2011commissioning].

## Is it feasible?

Three aspects of feasibility were tested.

*Computation.* Always-on operation cost {{AmbInvPerDay}} wake-ups, about {{AmbKtokPerDay}} thousand tokens and {{AmbLlmMinPerDay}} min of GPU time per building-day with an open-weight model on local hardware. Because the agent is idle more than 99% of the time, the server used here could in principle serve on the order of a hundred buildings of this size, ignoring the coincidence of busy periods. The gate woke the agent about as often as the 2-h clock, but at the moments when something happened: within 20 min of a message, within an hour of a persistent anomaly, at the start of a DR event. A clock fast enough to match that latency would wake the agent 72 (20-min) to 288 (5-min) times per day.

*Safety.* No write left the envelope, and every write expired by itself within 12 h. Bounded set-point offsets are a weak form of actuation, deliberately: the agent's most consequential actions were work orders, which pass through a human. This mirrors the "human-on-the-loop" pattern of ambient clinical AI, where the system drafts and a person signs [@tierney2024ambient].

*Trust.* The failure modes are of the kind a facility manager would recognise from a junior operator: dispatching too readily, not knowing the building's holidays or quirks, treating symptoms before causes. They are not random. That is good news for deployment, because they can be addressed by the same means one would use with a person: a richer site description (holiday calendar, sequences of operation as actually programmed), feedback from closed work orders, and an explicit evidence threshold for dispatch. It is also a warning: an ambient agent with an incomplete building description will generate confident, well-argued and wrong work orders. In this study the false-dispatch cost would have exceeded the energy-cost saving. Before deployment, dispatches should be reviewed by a person, and the agent's precision should be tracked.

## Implications for deployment

The study suggests a path. (1) Start in *shadow mode*: the agent reads the BAS and the ticket system, writes draft work orders and draft replies, and a person approves. Its precision can then be measured on the building itself. (2) Feed it the building's own sequences of operation, calendar and point naming, and close the loop on every work order. (3) Grant write access in stages—replies, then temporary zone offsets inside an envelope, then plant set-point resets for demand response—matching the envelope used here. (4) Keep conventional FDD rules and alarms as inputs to the gate; the gate is cheap, deterministic and auditable, while the LLM is used only for interpretation, investigation and communication. (5) Give the agent persistent memory of its cases and of the crew's findings; without it, false dispatches multiplied.

## Limitations

The study is a simulation. Occupant messages are generated from PMV/PPD with a fixed reporting probability and a template bank; real complaints are more varied, more social and sometimes strategic [@goins2013complaints], and the location-style mix was designed rather than measured. Faults are injected one at a time with clean onsets; real buildings have many small faults at once and a fault history. The simulated crew repairs whatever is wrong on the named equipment, which credits partly wrong diagnoses (Section @sec:results). Each scenario was run once with one random seed, so differences of a few percent between paradigms on a single scenario are within run-to-run variability; the aggregate over {{NScen}} scenarios and {{NFaults}} faults is more robust, but formal significance testing would require repeated seeds. Only one building and climate were studied. The LLM ran at low reasoning effort for cost reasons; the building card and system prompt were written by the author, who also wrote the scenarios, which risks an optimistic match between the two; the false dispatches caused by gaps in the card show that the match was far from perfect. Finally, EmuBAS is the author's own test bed; using it allows labelled faults and closed-loop evaluation, but independent replication on other emulators [@blum2021boptest] would strengthen the conclusions.

# Conclusions {#sec:conclusions}

This study proposed and tested an ambient LLM operator for building automation systems: an always-on agent that listens to occupants and the facility manager, watches the BAS, and investigates and acts through bounded tools. The operator was simulated in closed loop on a 12-storey office over {{NScen}} seasonal weeks with {{NFaults}} injected faults. The main findings are:

1. Always-on agents (event-driven or polling every 2 h) repaired {{AmbRepairRate}}–{{PolRepairRate}}% of the faults. A reactive LLM copilot with the same model and tools repaired {{ReaRepairRate}}%, and a rule-based layer {{RuleRepairRate}}%. The always-on agents saved {{AmbHvacSave}}–{{PolHvacSave}}% of HVAC electricity and reduced occupied temperature-band violations by about two-thirds. The advantage over the copilot came from faults that nobody feels, and it held for two different open-weight models.
2. All LLM paradigms reduced thermal discomfort, while the rule-based layer increased it. Occupant complaints worked as a sensor for faults that the control loop hides, such as a drifting thermostat. They were also the main source of false dispatches.
3. An event-driven attention gate and a 2-h clock gave the same fault and energy outcomes at the same cost, about 12 wake-ups and 300–340 thousand tokens per building-day on local hardware. The gate was better where timing matters: replies (20 versus 60 min) and demand response (106 versus 67 kW shed).
4. Memory of past actions and crew findings was essential. Without it, false dispatches quadrupled.
5. Precision is the main obstacle to deployment. {{AmbFalseWo}} of {{AmbNWo}} work orders found no fault, mostly because of missing or inaccurate site knowledge such as the holiday calendar and the sequences as actually programmed. Human approval of dispatches, a complete building description and feedback from closed work orders are prerequisites.

Future work should test such operators in shadow mode on real buildings and real ticket streams. It should use repeated runs, several buildings and climates, and multi-fault histories, and study learned dispatch thresholds and hybrid periodic/event-driven wake-up policies. It should also examine how occupants respond when the building answers them.

# Code and data availability {-}

The ambient operator, scenarios, experiment scripts, raw results (agent transcripts, actions, work orders, messages, events) and the literature-search protocol are available at https://github.com/lz356/Ambient-BAS-Agent. EmuBAS is available at https://github.com/TensorBuildLab/Virtual-BAS.

# Declaration of generative AI use {-}

An AI coding and writing assistant (Claude, Anthropic) was used to implement software, run experiments and draft text under the author's direction. The author reviewed and takes responsibility for the content.

# References {-}
