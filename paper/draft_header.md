---
title: "Reflexes and judgement: what a large language model adds to building operation that is already ambient"
author: Liang Zhang
affiliation: University of Arizona, Tucson, AZ, USA
email: liangzhang1@arizona.edu
keywords: ambient artificial intelligence; large language model agent; building automation system; facility management; fault detection and diagnosis; open-world operation
bibliography: references.bib
---

<!-- Master text. Build: python experiments/analyze_v2.py && python experiments/paper_tables.py && python paper/build.py -->

# Highlights {-}

- Building automation is already ambient; LLMs must earn their place elsewhere
- A strong rules-and-ML stack is the baseline; an LLM operator is layered on top
- Open world: LLM operator handled {{ItOp}}% of 19 situations, the stack {{ItCas}}%
- The stack's trained language models misread novel messages with no warning
- Restraint is the weak point: the operator obeyed a spoofed shutdown order

# Abstract {-}

Building automation is already ambient: control sequences, alarms, fault detection and diagnosis and occupancy reflexes run continuously, sense signals and act without being asked. If a large language model (LLM) is to add value as an always-on agent in building operation, the value cannot come from being always on. We hypothesise that it comes from the *open world*: situations that conventional automation was not designed or trained for, such as information that exists only in language, interpretation that needs knowledge of the world, judgement about when not to act, and faults outside the classes of the rule base and the training labels. We test this hypothesis with a layered architecture, *reflexes and judgement*. A strong conventional ambient stack provides the reflexes: Guideline 36 control, normal-behaviour models, rules, a trained fault classifier, automated functional tests, occupancy and demand-response reflexes and a trained language pipeline. An always-on LLM operator on top provides the judgement. In {{AllWeeks}} closed-loop building-weeks of a 12-storey office on an EnergyPlus-driven emulated building automation system with a simulated maintenance crew, an always-on LLM repaired more faults than an on-demand copilot ({{V1AmbRepair}}% against {{V1ReaRepair}}%). In six closed-world weeks, whose faults and requests the stack had been built and trained for, the LLM layers added little to fault handling, but they cut thermal discomfort by handling occupant complaints (operator: {{COpCasDisc}}% below the stack). In three open-world weeks with 19 situations judged by success criteria written before the runs, the stack handled {{ItCas}}% and the LLM operator {{ItOp}}%. The difference came from language-only information and world knowledge ({{ItOpLW}}% against {{ItCasLW}}%) and from unseen fault classes ({{ItOpN}}% against {{ItCasN}}%). The stack's trained classifiers read a wing closure and a contractor's warning as meeting notices and gave no sign of doubt. Restraint was the operator's weak point ({{ItOpA}}% against {{ItCasA}}%): it obeyed a spoofed order to shut down all air handlers. The results support a division of labour, with reflexes for anticipated situations and LLM judgement for the rest, and identify restraint and self-consistency as the problems to solve before such operators can be trusted.
