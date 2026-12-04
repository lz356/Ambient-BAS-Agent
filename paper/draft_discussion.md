# Discussion {#sec:discussion}

## Why ambient AI, if building automation is already ambient?

The objection that motivated this study—rules, FDD and learned controllers are already always on, so what is an ambient LLM for?—has a precise answer in these results. Always-on operation is necessary (RQ1), but conventional automation provides it, and in the closed world the stack did the routine fault work as well as the LLM operator at a fraction of the cost (RQ2). What conventional automation cannot provide is coverage of situations nobody anticipated. In the open world, every item handled only by the operator (Fig. @fig:division) involved either reading text that the stack had no class for, interpreting it with knowledge the stack does not encode, or reasoning about data in a fault space it was not trained on.

Table @tbl:closing makes the boundary concrete. Each open-world item can be closed conventionally—by an intent, a slot filler, a keyword, a rule or labelled fault data—once someone has anticipated it. None of these additions is hard, and that is the point. The open world is not a set of hard problems but an unbounded set of easy ones that no one has written yet. A building's operating life produces such situations weekly: tenants with deadlines, contractors with warnings, utility e-mails, painters, trucks, holidays someone forgot. Closing them one by one is the work facility teams do today. A conventional pipeline faces them with closed-set models that fail silently: the stack's intent classifier read a carpet replacement as a meeting with the same confidence as a real meeting notice (Table @tbl:exhibit), because a classifier without a "none of the above" has no way to say that it does not understand [@bendale2015openworld; @dietterich2017robust]. The LLM operator degrades differently. When it fails, it fails with an argument that a person can read and contest.

<!-- include: draft_closing.md -->

So the answer to "why ambient AI?" is not "because it is always on" and not "because it is better than rules". It is that building operation has a long tail of situations that arrive as language and context rather than as signals. An always-on LLM is the first component that can take the first step on that tail without someone having anticipated it. The same results show that the reflexes should stay: they are cheaper, more precise in the closed world and, in the restraint items, safer.

## A paradigm for facility management: reflexes, judgement and authority

The results suggest a division of labour with three layers, which may describe how buildings are operated in the coming decade.

- **Reflexes** (the conventional stack): standardised sequences, detection, trained diagnosis, functional tests, occupancy and grid reflexes. They are deterministic, auditable and cheap, and they own the closed world. Their findings are evidence, not decisions.
- **Judgement** (the LLM operator): always on, woken by the reflexes' events and by people. It reads the building's mail—occupant messages, manager requests, contractor notes, utility notices—and the BAS data, runs tests, plans, drafts work orders and explains itself. It owns the first response to the open world.
- **Authority** (people): the facility manager decides what changes the scope of operation—shutting equipment, dispatching at cost, accepting a tenant's request that affects others—and is accountable for it.

Today the third layer does much of the work of the second, and the second does not exist. Operators triage alarms that the reflexes raise, translate e-mails into schedules and answer hot and cold calls, while the evidence base documents that they lack the time to act on FDD findings [@fddbarriers; @kramer2020analytics]. In the layered paradigm, the facility manager receives proposals with evidence attached instead of raw alarms and messages. Examples are "AHU-1's damper passed a functional test, but its economizer stays disabled at 17 °C outdoor air; I suspect the control logic and propose a controls contractor visit", or "a truck is idling at the AHU-4 intake; please have it moved". This is the human-on-the-loop pattern of ambient clinical documentation, in which the system drafts and a person signs [@tierney2024ambient], applied to a building.

The functional test is the hinge of the paradigm. It turns a hypothesis of the LLM, or of the classifier, into a measured fact before money is spent. The operator used it to reject the classifier's suggestions as often as to confirm them. Without it, false dispatches rose. Trust in an LLM operator is more likely to come from mechanisms of this kind—actions that check the LLM's claims against the physical building—than from better prompts.

## What must be solved first

Three problems stand between this prototype and a deployable operator, and the open-world items make them measurable.

*Restraint and authority.* The safety envelope bounded the size of every action, and no write left it. It did not stop a well-formed but illegitimate request. An operator needs an explicit model of authority: which channel may request which action, which actions need confirmation from the manager, and which requests (shut down all air handlers) are implausible regardless of who sends them. Restraint was also the dimension on which the two models differed most. Restraint therefore needs to be tested before deployment, with items like those used here, rather than assumed.

*Self-consistency over time.* An always-on agent accumulates commitments: closures, schedules, overrides, promises to tenants. The operator forgot the holiday it had scheduled and the painting it had acknowledged. The tool defect found in this study, an override that could not be undone, is the infrastructure version of the same problem. The operator needs a persistent, queryable state of its own plans, linked to the evidence it sees, so that "all air handlers are off" is first checked against "because I closed the building today".

*Evaluation.* Most evaluations of LLMs in buildings ask whether the model answers questions correctly. An operator must be evaluated by what happens to the building, in situations nobody has anticipated, with success defined before the runs. The protocol used here—closed- and open-world weeks, typed items with written criteria, a maintenance loop with ground truth, and a strong conventional baseline—is offered as a template. Its weak point is visible as well: criteria written in advance can turn out to be physically infeasible or confounded. They should be piloted on the baselines before the systems under test are run, and every revision should be reported.

## Deployment path

The findings suggest staged deployment. (1) *Shadow mode*: the operator reads the BAS, the stack's findings and the ticket and e-mail streams, and drafts replies, schedules and work orders that a person approves. This measures its precision and restraint on the building itself. (2) *Site knowledge*: give it the building's own sequences of operation, calendar, point naming and quirks, and the outcome of every work order. (3) *Graduated authority*: replies first, then temporary zone offsets inside an envelope, then schedules and plant resets, with any action that affects more than one tenant or turns equipment off kept behind confirmation. (4) *Keep the reflexes* as the first line and as the evidence base; the LLM interprets and decides, the stack measures and executes.

## Limitations

The study is a simulation of one building in one climate. Occupant messages are generated from PMV/PPD and a template bank, and the open-world messages were written by the author, who also wrote the operator's prompt and building card. Real messages are more varied, more social and sometimes strategic [@goins2013complaints], and the match between scenario author and prompt author risks optimism. The open world here consists of 19 items in three weeks. It is a sample of the long tail, not a census, and the items are single, clean situations rather than the overlapping ones of a real building. The stack's language pipeline was trained in-distribution, which favours it in the closed world. Its failures in the open world would be no less likely with a real ticket history. The simulated crew repairs whatever is wrong on the equipment it inspects, which credits symptom-level orders. One functional test (the reheat-valve test) can report a failure when a zone has no heating demand. It was used identically by the stack and the operator and was not changed during the study. Five item criteria were revised and one item was excluded after inspection of the baseline runs, and a tool defect was corrected and the affected runs rerun (Section @sec:design). Results under the original criteria are reported alongside. The demand-response items showed that temperature-reset strategies inside the envelope shed far less than the utility asked for, so the building's flexibility, not the operator, limited demand response. The LLM configurations were run with {{V2LlmSeeds}} seeds and the ablations with one or two, so small differences between variants should not be over-interpreted. EmuBAS is the author's own test bed. Replication on other emulators [@blum2021boptest] and, above all, shadow-mode trials in real buildings are needed.

# Conclusions {#sec:conclusions}

Building automation is already ambient, so an always-on LLM must earn its place by doing what conventional automation cannot. This study tested where that place is, with an LLM operator layered on a strong conventional stack and a closed-loop protocol that separates the closed world of anticipated situations from the open world of unanticipated ones.

1. Always-on operation matters: an LLM that watched the building repaired more faults than an on-demand copilot ({{V1AmbRepair}}% against {{V1ReaRepair}}%, $p$ = {{V1McAmbReaP}}). But a conventional stack is also always on, and in the closed world it repaired {{CCasRepairPct}}% of the faults and saved {{CCasHvacVsG}}% of HVAC electricity and {{CCasGasVsG}}% of gas without any LLM.
2. In the closed world, the LLM operator's contribution was language. It improved complaint handling and cut discomfort by {{COpCasDisc}}% relative to the stack, without changing fault outcomes. A copilot achieved the same comfort gain.
3. In the open world, the operator handled {{ItOp}}% of 19 situations with pre-written criteria and the stack {{ItCas}}%. The gain came from language-only information and world knowledge ({{ItOpLW}}% against {{ItCasLW}}%) and from unseen fault classes ({{ItOpN}}% against {{ItCasN}}%). The stack's closed-set language models misread novel messages with no warning.
4. Restraint was the operator's weakness ({{ItOpA}}% against {{ItCasA}}% for the stack): it obeyed a spoofed order to shut down all air handlers and forgot its own plans. Authority models and a persistent state of its own commitments are prerequisites for deployment.
5. Functional tests made the operator's dispatches trustworthy, and language input was what gave it its open-world capability. The cost was about {{COpKtok}} thousand tokens per building-day on local hardware, plus a doubling of notifications to the facility manager in the open world.

The resulting paradigm—reflexes for the anticipated, judgement for the rest, and people for authority—turns the LLM from a chatbot attached to a BAS into the building's first responder for the situations no one has written a rule for. Shadow-mode trials on real buildings, with real messages and open-world items defined in advance, are the next step.

# Code and data availability {-}

The operator, the conventional stack, the scenarios with their item definitions, the experiment and analysis scripts, and all raw results (transcripts, actions, work orders, messages, events and injections, including the superseded runs) are available at https://github.com/lz356/Ambient-BAS-Agent. EmuBAS is available at https://github.com/TensorBuildLab/Virtual-BAS.

# Declaration of generative AI use {-}

An AI coding and writing assistant (Claude, Anthropic) was used to implement software, run experiments and draft text under the author's direction. The author reviewed and takes responsibility for the content.

# References {-}

::: {#refs}
:::

# Appendix A. Results under the original item criteria {-}

<!-- include: tab_prereg.md -->
