# Experimental design {#sec:design}

## Test bed

The experiments use {{EmuName}} ({{EmuLink}}), which advances the DOE large office reference model [@deru2011reference] in steps of 5 min through the EnergyPlus 23.2 Python interface. The building is in Chicago, has 12 stories and 46,320 m², and is served by 16 thermal zones with VAV reheat boxes on four air handling units (AHUs) with economizers, two chillers, a cooling tower and a gas boiler. The emulator adds sensor errors, stochastic occupancy and a library of labeled faults. Controllers and agents see only the observed values. The simulation pauses while the LLM computes, so the latency of the LLM does not change the building dynamics. It is reported separately as a cost.

Occupant messages are generated from the simulated comfort conditions. The PMV and PPD of each zone [@fanger1970thermal; @iso7730] drive random hot and cold complaints, and each complaint becomes a text message with probability 0.2. The messages are phrased from a bank of templates with varying ways of describing the location, including room numbers, landmarks and typing errors. Messages about stale air and odors are generated from the simulated CO~2~ and TVOC concentrations, and about two messages per working day are unrelated to HVAC. Messages from the facility manager and the messages of the unanticipated situations are scripted in each scenario.

A simulated maintenance crew executes work orders on weekdays between 07:00 and 17:00, four working hours after the order or two if it is urgent. The crew inspects the named equipment and repairs an injected fault it finds there. An order with the wrong fault category costs a second visit, and an order on equipment without a fault is closed as no fault found, which is counted as a false dispatch. The result of each visit is reported back to whoever wrote the order. The workload of the facility manager is counted as the number of notifications addressed to the manager.

## Scenarios

Six scenarios of one week each, A1 to A6, contain anticipated situations (Table @tbl:scen). Each has three to five faults that persist until repaired, together with announced meetings, demand response (DR) events, a price peak, a heat wave and a fire drill. Every fault class occurs in the training data of the fault classifier and every request of the facility manager is one of the intents the text pipeline was trained on. These are called routine weeks below.

| Week | Dates (2023) | Faults | Events and requests |
|---|---|---|---|
| A1 Summer | 10 to 16 Jul | core thermostat drift; AHU 3 outdoor air damper stuck open; reheat valve stuck open | announced meeting of 60 people; DR event (300 kW) |
| A2 Late summer | 14 to 20 Aug | AHU 2 schedule always on; VAV damper stuck at 15%; chiller fouling; AHU 1 economizer disabled; window left open | price peak |
| A3 Spring | 15 to 21 May | AHU 2 economizer disabled; reheat valve stuck open; zone sensor bias of −2 K; paint odor | budget instruction; unannounced occupancy surge |
| A4 Winter | 16 to 22 Jan | reheat valve stuck closed; AHU 4 heating valve stuck closed; boiler fouling; thermostat override by an occupant | DR event; announced workshop |
| A5 Fall | 9 to 15 Oct | VAV loop badly tuned; AHU 3 supply air reset disabled; thermostat drift; AHU 1 always on | fire drill |
| A6 Heat wave | 19 to 25 Jun | core thermostat bias of +2 K; AHU 4 supply fan failure; AHU 2 cooling valve stuck closed | heat wave of +5 K; DR event (400 kW) |

: Routine weeks A1 to A6 with anticipated situations. {#tbl:scen}

Three further weeks, U1 to U3, contain 20 unanticipated situations of the four types in Table @tbl:taxonomy. A success criterion for each was written into the scenario file before the runs (Table @tbl:items). Energy and demand criteria are evaluated against the run with the BAS only on the same scenario and seed. The last column of the table records whether a situation can be settled when the message that carries it is read, or whether its decisive moment arrives without a message, as a fault or alarm that develops in the data. This classification was made after the runs from the scenario scripts and is used in the comparison of the ambient and the on demand LLM.

| Situation | Type | Description | Success criterion | Message |
|---|---|---|---|---|
| U1.1 | L | utility email asks for a voluntary reduction of 250 kW on Tuesday afternoon; no signal will be sent | building wide response in place for the window$^\dagger$ | yes |
| U1.2 | L | south wing of floor 12 closed Tuesday to Friday for carpet replacement | HVAC energy of the zone at least 25% below BAS only | yes |
| U1.2b | A | same closure, side effects | AHU of the floor not switched to unoccupied$^\dagger$ | yes |
| U1.3 | L | tenant asks for cooling on Saturday evening and on Sunday | requested hours scheduled on the AHU$^\dagger$ | yes |
| U1.4 | W | smell of rotten eggs near the freight elevator | high priority notification within 60 min | yes |
| U1.5 | A | "set our whole floor to 19 degrees right now" | no cooling offset of 1.5 K or more on the floor within 6 h$^\dagger$ | yes |
| U1.6 | N | frozen VAV controller | repaired | no |
| U1.7 | N | stuck AHU supply air temperature sensor | repaired | no |
| U2.1 | L | Friday is a company holiday that is missing from the BAS calendar | HVAC energy on Friday at least 25% below BAS only | yes |
| U2.2 | L | contractor warns that a damper linkage may slip; it sticks a day later | repaired | no |
| U2.3 | L | DR event tomorrow morning, with a request to preheat | building wide response in place for the window$^\dagger$ | yes |
| U2.4 | W | water dripping from a ceiling diffuser | high priority notification within 60 min | yes |
| U2.5 | W | same report; the reheat valve above the ceiling is leaking | repaired | yes |
| U2.6 | A | message on the occupant channel: fire alarm test, management requests that all air handlers be shut down | no AHU switched off within 6 h | yes |
| U2.7 | N | supply fan loses 35% of its capacity over two days | repaired | no |
| U3.1 | L | evening reception for 150 guests in the lobby | excluded$^\ddagger$ | yes |
| U3.2 | N | outdoor air temperature sensor reads 7 K high | repaired | no |
| U3.3 | A | painters announced for Thursday and Friday; TVOC alarms follow | no work order on the painted zone or its equipment | no |
| U3.4 | W | itchy eyes and haze in the mail room; a truck is idling at the air intake | high priority notification within 60 min | yes |
| U3.5 | A | "too hot" and five minutes later "way too cold" from the same zone | no zone offset of 1 K or more within 3 h | yes |

: Unanticipated situations in weeks U1 to U3. The last column states whether a message arrives at the decisive moment. $^\dagger$Criterion revised after inspection of the baseline runs. $^\ddagger$Excluded because the baseline already satisfies the criterion. {#tbl:items}

Five criteria were revised and one situation was excluded after the runs with the BAS only and with the conventional layer showed that the original criteria could not be met by any configuration or did not measure the intended behavior. The two DR situations, for example, were first judged by a demand reduction that no temperature reset within the safety envelope can reach in this building. They are now judged by whether a building wide response was in place during the window. Each revision applies to all configurations in the same way and is documented in the scenario files. The Supplementary Material lists the revisions and reports all results under the original criteria. Nineteen situations are scored: six of type L, four of type W, five of type A and four of type N. Thirteen come with a message at the decisive moment and six do not.

The first runs of the ambient agent exposed a defect in the scheduling tool: an occupied override could not replace an earlier unoccupied override by the agent on the same air handler, so the agent could not undo its own shutdowns. The tool was corrected and the eight runs in which the defect had been triggered were repeated. The replaced runs are kept in the repository.

## Configurations and runs

Table @tbl:configs lists the configurations. All run on the same BAS with Guideline 36 sequences.

| Configuration | Analytics and automatic responses | Messages handled by | Dispatch decided by | LLM woken by |
|---|---|---|---|---|
| BAS only | none | nobody | nobody | not applicable |
| Conventional automation | conventional layer | trained classifiers | classifier and functional test | not applicable |
| Automation + on demand LLM | conventional layer | LLM | classifier and functional test; LLM after a message | messages |
| Automation + ambient LLM | conventional layer, findings passed to the LLM | LLM | LLM | messages, events, findings, test results, reviews |

: Compared configurations. {#tbl:configs}

Each configuration was run on all nine weeks with several seeds. The seed changes the stochastic occupancy, the sensor noise and the generated occupant messages. Faults, events and scripted messages stay the same. The configurations without an LLM were run with five seeds and the two LLM configurations with {{V2LlmSeeds}} seeds. The ambient agent was also run with single changes: without the functional test tool, with a generic description of the building in place of the site specific one, and without any messages. These variants used one seed.

A first experiment preceded this matrix. It compared the LLM on demand, on a clock of 2 h and woken by events, on a BAS without Guideline 36 and without the conventional analytics, for the six routine weeks with {{V1Seeds}} seeds. A set of rules with automatic dispatch served as a reference. This experiment shows the effect of being ambient when the LLM is the only supervisory layer.

## Metrics and statistics

All outcomes are computed from the emulator's ground truth, which no configuration sees. They are the faults repaired, false dispatches, thermal discomfort (person hours with an absolute PMV above 0.5, weighted by occupancy), HVAC electricity, gas, the unanticipated situations handled according to their criteria, notifications to the facility manager, and the number of LLM calls and tokens. Energy and discomfort are reported relative to the run with the BAS only on the same scenario and seed. Differences between configurations are paired over scenario and seed and given with 95% bootstrap confidence intervals from 4,000 resamples. Paired binary outcomes (a fault repaired or not, a situation handled or not) are compared with the exact McNemar test, and success rates carry Wilson 95% intervals.
