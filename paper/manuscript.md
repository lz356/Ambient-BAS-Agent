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

- An always-on LLM operator fuses occupant messages with BAS telemetry and acts unprompted
- Cheap detectors decide when the LLM wakes; the LLM decides what it means and what to do
- Evaluated closed-loop in an EnergyPlus-driven emulated BAS with {{NFaults}} labelled faults
- The ambient agent repairs more faults, sooner and with fewer false dispatches than baselines
- Occupant complaints act as a second sensor that exposes faults the telemetry hides

# Abstract {-}

Large language models (LLMs) are entering building operation mainly as *reactive* copilots that answer when a person asks. Building problems, however, rarely announce themselves: a drifting thermostat, a stuck damper or an air handler left running at night are visible only to someone who watches the data continuously and listens to the occupants. This paper studies the feasibility of an *ambient* LLM operator for building automation systems (BAS): an always-on agent that receives the stream of occupant and facility-manager messages together with the BAS telemetry, wakes itself when inexpensive detectors (normal-behaviour models, expert rules, alarms and grid signals) or people raise something, investigates through tools, and acts within a safety envelope by temporary set-point changes, work orders, replies and notifications. The agent was evaluated in closed loop on an open-source emulated BAS of a 12-storey office driven step by step by EnergyPlus, in {{NScen}} one-week scenarios across the seasons with {{NFaults}} injected faults, free-text occupant messages generated from the simulated thermal state, scripted facility-manager requests and a simulated maintenance crew that repairs what a correct work order names. Compared with the BAS alone, a conventional rule-based supervisory layer, a reactive LLM copilot and a clock-driven polling LLM agent, the ambient agent using a locally hosted open-weight model repaired {{AmbRepairRate}}% of the faults (rule-based {{RuleRepairRate}}%, reactive {{ReaRepairRate}}%) with a mean time to dispatch of {{AmbMeanTtdH}} h, reduced occupant thermal discomfort by {{AmbDiscomfortRed}}% and HVAC electricity by {{AmbHvacSave}}%, at about {{AmbInvPerDay}} wake-ups and {{AmbKtokPerDay}} thousand tokens per building-day. Ablations show that removing the occupant stream or the detectors degrades fault outcomes, confirming that the value comes from fusing human and machine signals. Failure modes—over-eager dispatching, set-point compensation instead of repair, and limited use of long-term memory—are reported to guide deployment.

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

All LLM paradigms use GLM-5.3-Flash (an open-weight model, 4-bit GGUF quantisation, served locally by llama.cpp on three NVIDIA H100 GPUs, low reasoning effort, temperature 0.2). Ablations of the ambient agent remove the occupant stream (occupant messages are neither delivered nor answered), the NBM detectors, or the working memory; restrict the visible points to the standard tier of today's BAS; raise the reasoning effort; or replace the model with Qwen3.6-27B (dense, served by Ollama).

## Metrics

All outcomes are computed from the emulator truth, which the agents never see:

- **Faults**: share of injected faults with a work order on the owning equipment (dispatched), share repaired within the episode, diagnosis accuracy (category correct), mean time from onset to the first correct-equipment work order, number of work orders and false dispatches.
- **Comfort**: occupant-weighted thermal discomfort (person-hours with |PMV| > 0.5) and the total number of complaints occupants generate (reported or not).
- **Energy and grid**: building and HVAC electricity, gas, cost under the time-of-use tariff, CO~2~ with a time-varying marginal grid intensity, peak 15-min demand and mean demand during DR events.
- **Communication**: response rate and median reply delay; zone-localisation accuracy of thermal messages.
- **Cost of operation**: wake-ups, LLM calls, prompt and completion tokens and LLM wall time per building-day, guardrail rejections.

Relative savings are computed against the BAS-only run of the same scenario and seed, so stochastic occupancy, sensor noise and message streams are identical up to the effect of the agent's own actions.

# Results {#sec:results}

RESULTS_PLACEHOLDER

# Discussion {#sec:discussion}

DISCUSSION_PLACEHOLDER

# Conclusions {#sec:conclusions}

CONCLUSIONS_PLACEHOLDER

# Code and data availability {-}

The ambient operator, scenarios, experiment scripts, raw results (agent transcripts, actions, work orders, messages, events) and the literature-search protocol are available at https://github.com/lz356/Ambient-BAS-Agent. EmuBAS is available at https://github.com/TensorBuildLab/Virtual-BAS.

# Declaration of generative AI use {-}

An AI coding and writing assistant (Claude, Anthropic) was used to implement software, run experiments and draft text under the author's direction. The author reviewed and takes responsibility for the content.

# References {-}
