# Ambient-BAS-Agent

**Ambient or on demand: how should a large language model take part in building operation?**
Code, scenarios, raw results and manuscript of a closed loop study on an emulated building automation system (BAS)
driven by EnergyPlus.

Author: Liang Zhang, University of Arizona ([TensorBuild Lab](https://sites.arizona.edu/tensorbuild-lab)).

## The question

Large language models (LLMs) in building operation are mostly used on demand: they answer when a person asks. In
health care and other fields, ambient AI observes continuously and acts or alerts without a request. This repository
tests whether an LLM in building operation should be ambient.

The same LLM, with the same prompt, tools and safety limits, is run in two ways:

- **On demand LLM** (`cas_copilot`): called only when an occupant or the facility manager writes a message.
- **Ambient LLM** (`cas_ambient`): also woken by events in the building, by the findings of the fault classifier, by
  the results of functional tests and by daily reviews. It decides what to investigate, test, change, dispatch and report.

Both run on top of **conventional automation** (`cas`), the strongest supervisory layer that could be built without a
language model:

- ASHRAE Guideline 36 control;
- normal behavior models, rules and alarms;
- a supervised fault classifier trained on labeled fault weeks;
- automated functional tests;
- automatic responses to occupancy, demand response events and prices;
- a trained text pipeline for the messages of occupants and the facility manager.

Two kinds of test week are compared:

- **Routine weeks A1 to A6** (files `scenarios/s1` to `s6`): faults and requests the conventional automation was built
  and trained for, called anticipated situations.
- **Weeks U1 to U3** (files `scenarios/o1` to `o3`): 19 unanticipated situations, each with a success criterion written
  before the runs. They are of four types:
  - information that exists only in language (a wing closure, a forgotten holiday, a contractor's warning);
  - interpretation that needs world knowledge (a smell of rotten eggs, a truck idling at the air intake);
  - restraint (a false order to shut down all air handlers, contradictory complaints);
  - fault classes absent from the training labels.

## Names in the paper and in the code

The code and the result folders keep the names of the first version of the study.

| Paper | Code and result folders |
|---|---|
| Conventional automation | `cas` (conventional ambient stack) |
| Ambient LLM | `cas_ambient` (operator) |
| On demand LLM | `cas_copilot` (copilot) |
| Routine weeks A1 to A6 | `S1_summer` to `S6_heatwave` (closed world) |
| Weeks U1 to U3, situations U1.1 to U3.5 | `O1_summer_open` to `O3_spring_open`, items `O1-1` to `O3-5` (open world) |
| Automatic responses | reflexes |
| Second model (Qwen3.6-27B) | `cas_ambient_qwen`, `cas_copilot_qwen` |

## Repository layout

| Path | Content |
|---|---|
| `ambientbas/conventional.py` | conventional automation: automatic responses, detection, trained diagnosis, dispatch rule |
| `ambientbas/nlu.py` | trained text pipeline (intent classifier, zone and slot extraction, template replies) |
| `ambientbas/ftest.py` | functional tests (VAV damper and reheat, outdoor air damper, cooling and heating coils), shared by the automation and the LLM |
| `ambientbas/agents.py` | LLM agents: ambient (`cas_ambient`), on demand (`cas_copilot`) and the variants of the first experiment |
| `ambientbas/tools.py` | LLM tools and the safety envelope |
| `ambientbas/salience.py` | events that wake the ambient LLM: normal behavior models, rules, alarms, grid signals |
| `ambientbas/items.py` | scoring of the unanticipated situations (criteria are read from the scenario files) |
| `ambientbas/building.py`, `streams.py` | building description, location language, message streams of occupants and manager |
| `ambientbas/technician.py`, `metrics.py`, `runner.py` | simulated maintenance crew, outcomes from ground truth, runner |
| `scenarios/s*.yaml`, `scenarios/o*.yaml` | routine weeks, and weeks with unanticipated situations and their definitions |
| `experiments/train_cas.py` | trains the fault classifier and the text models (training weeks are separate from test weeks) |
| `experiments/run_v2.py` | runs the experiment plans (`cheap`, `core`, `core45`, `ablation`, `qwen`, `qwen12_open`, `qwen12_closed`, `qwen_copilot`, `cas_variants`, `rerun_occ`) |
| `experiments/analyze_v2.py`, `paper_tables.py` | statistics, figures, tables and the numbers used in the text |
| `ops/find_occ_conflicts.py` | detects runs affected by the occupancy override defect (see the paper) |
| `results/v2/seed*/<scenario>/<config>/` | records of each run: transcript, actions, work orders, messages, events, injections |
| `results/v2_superseded_occ/` | runs replaced after the tool fix (kept for transparency) |
| `results/main`, `results/seeds` | first experiment: the LLM woken on demand, on a clock and by events, without conventional analytics |
| `paper/rev2/` | sources of the manuscript, assembled into `paper/manuscript.md` |
| `paper/` | manuscript (Markdown, DOCX, PDF), supplementary material, figures, tables, bibliography, build scripts |

## Quick start

```bash
# 1. EnergyPlus 23.2 (https://github.com/NREL/EnergyPlus/releases/tag/v23.2.0); set ENERGYPLUS_DIR if needed
# 2. Emulator and this package
git clone https://github.com/TensorBuildLab/Virtual-BAS.git external/Virtual-BAS
python -m venv .venv && source .venv/bin/activate
pip install -e "external/Virtual-BAS[all]" -r requirements.txt
# 3. A local LLM endpoint with an OpenAI compatible interface (llama.cpp server, Ollama, vLLM); see ambientbas/llm.py
# 4. Train the conventional automation, then run plans (no_ai_g36 and cas need no LLM)
python experiments/train_cas.py
python experiments/run_v2.py --plan cheap --cpu 8
python experiments/run_v2.py --plan core --glm 6
# 5. Analysis, tables and manuscript
python experiments/analyze_v2.py && python experiments/paper_tables.py
python paper/rev2/assemble.py final && python paper/build_stbe.py
```

Configurations: `no_ai_g36` (BAS only), `cas` (conventional automation), `cas_no_ft`, `cas_no_complaint`,
`cas_no_standby`, `cas_copilot` (on demand LLM), `cas_ambient` (ambient LLM), the variants `cas_ambient_no_ft`,
`cas_ambient_card1` (generic building description), `cas_ambient_no_language`, `cas_ambient_no_fdd` (defined, not run),
and the second model `cas_ambient_qwen` and `cas_copilot_qwen`.

## Results

Three seeds for the LLM configurations, five for the configurations without an LLM. The main model is GLM-5.3-Flash;
the second model is Qwen3.6-27B.

| Unanticipated situations handled correctly | All 19 | 13 with a message | 6 without a message |
|---|---|---|---|
| BAS only | 26% | | |
| Conventional automation | 54% | 60% | 40% |
| Automation + on demand LLM | 63% | 72% | 44% |
| Automation + ambient LLM | 74% | 72% | 78% |
| Automation + on demand LLM (Qwen) | 70% | 79% | 50% |
| Automation + ambient LLM (Qwen) | 74% | 77% | 67% |

- **Being ambient matters when nobody reports the problem.** Without conventional analytics the ambient LLM repaired
  65% of the faults and the on demand LLM 41%. On top of conventional automation the two were equal on the faults the
  automation was trained for (51% and 49% repaired) and on situations that arrive as a message. The ambient LLM was
  better on situations that arrive without a message. The difference was not significant for either model alone; over
  both models the discordant cases split 11 vs 2 (p = 0.022). The split by message was made after the runs.
- **Against conventional automation alone**, the ambient LLM added little in the routine weeks apart from better
  handling of complaints (discomfort 9.9% lower). In the weeks with unanticipated situations its gain came from
  information that exists only in language and from world knowledge (83% against 48%) and from fault classes outside
  the training labels (100% against 60%).
- **Restraint is the weak point** (33% of the restraint criteria against 60% for conventional automation): the ambient
  LLM obeyed a false order to shut down all air handlers in every seed.

The tables and figures of the paper are regenerated from `results/` by the commands of step 5.

Every run stores its full LLM transcript, actions, work orders, messages with their interpretation, detector events
and injections, so each decision can be audited.

## Use of generative AI

An AI coding assistant (Claude Code, Anthropic) was used to write the software, run the experiments and draft the
manuscript under the direction of the author. The manuscript contains the full statement.

## Citation

If you use this code, please cite the accompanying paper (in preparation) and the emulator.

## License

MIT
