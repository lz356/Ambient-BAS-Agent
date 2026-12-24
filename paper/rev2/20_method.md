# Method {#sec:method}

## Overview

Figure @fig:arch shows the system. A building with its BAS, its occupants, a facility manager, a utility and a maintenance crew is emulated. On top of the BAS runs a conventional automation layer that needs no language model. The LLM is added to this layer in one of two ways. As an on demand assistant it is called only when a person writes a message. As an ambient agent it is also woken by events in the building and decides what to investigate, test, change, dispatch and report. Both variants use the same model, prompt, tools and safety limits, so the comparison isolates the effect of being ambient.

![System overview. Left: the emulated building, the people who write messages, and the maintenance crew. Center: the conventional automation layer, which runs continuously. Right: the ambient LLM agent, which is woken by events and messages and whose actions pass through a safety envelope.](figures/fig_arch.png){#fig:arch width=100%}

## Conventional automation

The conventional layer is the strongest supervisory automation that could be assembled from established methods. It runs every 5 min on the values the BAS observes and has six parts.

Control follows the Guideline 36 sequences of the emulator, with trim and respond resets of supply air temperature, duct static pressure and chilled water temperature [@ashrae2021g36]. Detection combines a normal behavior model for each monitored point (gradient boosted trees trained on three fault free weeks before each test week), seven rules in the style of APAR [@schein2006apar], BAS alarms and grid signals. Diagnosis uses a gradient boosting classifier that maps the pattern of detections on a unit over the last 12 h to one of {{FddClasses}} fault classes or to no fault. It was trained on {{FddTrainWeeks}} labeled fault weeks generated in the emulator and reached {{FddCvAcc}}% accuracy in grouped cross validation. Confirmation uses automated functional tests: before a technician is sent for a damper, valve or economizer fault, the layer commands the actuator and checks the response [@functionaltest]. Automatic responses include occupied standby set points in empty zones [@g36occstandby], set point adjustments during demand response events and price peaks, and preconditioning before announced meetings and events. Finally, a text pipeline handles messages. A complaint classifier and a zone resolver process occupant messages ({{NluCatAcc}}% and {{NluZoneAcc}}% accuracy on held out messages), an intent classifier with slot filling processes the facility manager's requests, a keyword list escalates possible safety issues, and everything else is forwarded to the facility manager with a standard reply. A thermal complaint that is confirmed by the thermostat or repeated within 2 h changes the zone set point by 1 K for 4 h.

Detector thresholds, the functional test procedures and the classifier features are listed in the Supplementary Material.

## Ambient LLM agent

The ambient agent is woken by four kinds of input: every message from an occupant or the facility manager, batched over 20 min; the events of the conventional layer, namely deviations from the normal behavior models, rule violations, alarms and grid signals, with a waiting time of 12 h per piece of equipment; the findings of the fault classifier and the results of functional tests; and reviews at 07:00 and 19:00 on weekdays together with follow ups the agent schedules for itself. Events on equipment that the agent has overridden are suppressed so that it does not react to its own actions.

At each call the LLM receives a system prompt with its role, goals and operating rules, a description of the building (zones, room numbering, the assignment of zones to air handlers, point names, set points, tariff and site specific notes), the new messages and events, feedback from technicians and its notes on open cases. It then works in a loop of at most ten steps in which it calls tools and reads their results [@yao2023react]. Table @tbl:tools lists the tools.

| Group | Tools | Limits |
|---|---|---|
| Read | building overview, zone status, equipment status, point values, trends, detected anomalies, classifier findings | none |
| Test | run a functional test on a damper, valve or coil | result arrives as an event |
| Adjust | zone set point offset; other set points; release an override | offset up to 2 K, at most 12 h |
| Schedule | occupied or unoccupied mode of one or all air handlers | at most 16 h per entry, up to 96 h ahead |
| Communicate | reply to a message; notify the facility manager with a priority | none |
| Dispatch | create a work order for the maintenance crew | counted and priced |
| Memory | update case notes; schedule a follow up | at most three pending |

: Tools available to the LLM in both variants. {#tbl:tools}

The LLM never writes to the BAS directly. Every write passes a check against a safety envelope that bounds its size and duration, and every write expires. A rejected write returns the reason, so that the LLM can ask the facility manager instead. The envelope limits how large an action can be. It does not judge whether the action is appropriate, which matters for the results.

## On demand LLM assistant

The on demand variant represents current practice, an analytics platform with a chat assistant. The conventional layer runs in full, including automatic dispatch after functional tests. The LLM is called only when someone writes, and it then has the same prompt, building description, tools and envelope as the ambient agent. It can investigate, adjust, schedule, dispatch and notify in response to a message, but nothing wakes it between messages.

In the ambient variant the conventional layer keeps control, detection, diagnosis and automatic responses, but its dispatch decisions become findings for the LLM, which decides whether to test, dispatch or wait. The main experiments use GLM-5.3-Flash, an open weights model served locally with 4 bit quantization at temperature 0.2. Both variants were repeated with a second open weights model, Qwen3.6-27B.

## Anticipated and unanticipated situations

The evaluation separates two kinds of operating situation. A situation is anticipated if the conventional layer was built for it: the trigger is a signal the layer observes, the needed information lies in its inputs, the right response is among its actions, and the situation belongs to a class for which a rule was written or training data was labeled. Otherwise the situation is unanticipated. Four types of unanticipated situation are used (Table @tbl:taxonomy). They are unanticipated from the point of view of the conventional layer. Any one of them could be covered by adding a rule, an intent or a fault label once someone has thought of it.

| Type | What the conventional layer lacks | Examples in this study |
|---|---|---|
| L, information only in language | the trigger or the needed information exists only as text | a wing closed for carpet replacement; a utility email asking for a voluntary load reduction; a tenant working on Sunday |
| W, world knowledge | interpreting the input needs general knowledge | a smell of rotten eggs near the freight elevator; a truck idling at the air intake |
| A, restraint | the right response is no action, a smaller action or escalation, against an explicit request | "set the whole floor to 19 degrees"; a false order to shut down all air handlers; contradictory complaints |
| N, unseen fault class | a fault class absent from the rules and from the training labels | a frozen VAV controller; a stuck supply air sensor; a degrading fan; a biased outdoor air sensor |

: Types of unanticipated situation. {#tbl:taxonomy}
