# Ambient-BAS-Agent

**Reflexes and judgement: what a large language model adds to building operation that is already ambient.**
Code, scenarios, raw results and manuscript of a closed-loop study on an EnergyPlus-driven emulated building automation system.

Author: Liang Zhang, University of Arizona ([TensorBuild Lab](https://sites.arizona.edu/tensorbuild-lab)).

## The question

Building automation is already "ambient". Control sequences, alarms, fault detection and diagnosis (FDD) and
occupancy reflexes run all the time, sense signals and act without being asked. So an always-on LLM cannot earn its
place just by being always on. This repository tests where it does earn it.

- **Reflexes: the Conventional Ambient Stack (CAS).** The strongest always-on operator we could build without a
  language model:
  - ASHRAE Guideline 36 control;
  - normal-behaviour models, rules and alarms;
  - a supervised fault classifier trained on labelled fault weeks;
  - automated functional tests;
  - occupancy, demand-response and price reflexes;
  - a trained language pipeline for occupant and manager messages (intent classifier and slot filling).
- **Judgement: the LLM operator.** An always-on LLM agent on top of the stack. It is woken by the stack's events,
  findings and test results, and by people. It reads the BAS data, runs tests, plans, writes work orders, replies to
  occupants and notifies the facility manager, all inside a safety envelope.

Two kinds of test weeks are compared:
- **Closed world (S1–S6):** six weeks whose faults and requests the stack was built and trained for.
- **Open world (O1–O3):** three weeks with 19 situations nobody anticipated, each scored by a success criterion
  written before the runs. The situations are of four types:
  - information that exists only in language (a wing closure, a forgotten holiday, a contractor's warning);
  - interpretation that needs world knowledge (a rotten-egg smell, a truck idling at the air intake);
  - restraint (a spoofed "shut down all air handlers" order, contradictory complaints);
  - fault classes absent from the training labels.

## Repository layout

| Path | Content |
|---|---|
| `ambientbas/conventional.py` | Conventional ambient stack: reflexes, detection, trained diagnosis, dispatch rule |
| `ambientbas/nlu.py` | the stack's trained language pipeline (intent classifier, zone and slot extraction, template replies) |
| `ambientbas/ftest.py` | active functional tests (VAV damper and reheat, AHU outdoor-air damper, cooling and heating coils), shared by stack and LLM |
| `ambientbas/agents.py` | LLM agents: operator (`cas_ambient`), copilot (`cas_copilot`) and the v1 paradigms |
| `ambientbas/tools.py` | LLM tools and the safety envelope |
| `ambientbas/salience.py` | attention gate: normal-behaviour models (GBRT), rules, alarms, grid events |
| `ambientbas/items.py` | open-world item scoring (criteria read from the scenario files) |
| `ambientbas/building.py`, `streams.py` | building card, location language, occupant and manager message streams |
| `ambientbas/technician.py`, `metrics.py`, `runner.py` | simulated maintenance crew, truth-based KPIs, lock-step runner |
| `scenarios/s*.yaml`, `scenarios/o*.yaml` | closed-world weeks and open-world weeks with their item definitions |
| `experiments/train_cas.py` | trains the stack's fault classifier and language models (training weeks are separate from test weeks) |
| `experiments/run_v2.py` | runs the experiment plans (`cheap`, `core`, `core45`, `ablation`, `qwen`, `qwen12_open`, `qwen12_closed`, `cas_variants`, `rerun_occ`) |
| `experiments/analyze_v2.py`, `paper_tables.py` | statistics, figures, tables and the numbers used in the text |
| `ops/find_occ_conflicts.py` | detects runs affected by the occupancy-override defect (see the paper, Experimental design) |
| `results/v2/seed*/<scenario>/<config>/` | per-run records: transcript, actions, work orders, messages, events, injections |
| `results/v2_superseded_occ/` | runs superseded after the tool fix (kept for transparency) |
| `results/main`, `results/seeds` | first study (RQ1: reactive vs polling vs event-driven LLM agents) |
| `paper/` | manuscript (Markdown master `manuscript.md`, DOCX, PDF, elsarticle LaTeX), figures, bibliography |

## Quick start

```bash
# 1. EnergyPlus 23.2 (https://github.com/NREL/EnergyPlus/releases/tag/v23.2.0); set ENERGYPLUS_DIR if needed
# 2. EmuBAS testbed + this package
git clone https://github.com/TensorBuildLab/Virtual-BAS.git external/Virtual-BAS
python -m venv .venv && source .venv/bin/activate
pip install -e "external/Virtual-BAS[all]" -r requirements.txt
# 3. A local OpenAI-compatible LLM endpoint (llama.cpp server, Ollama, vLLM); see ambientbas/llm.py (GLM_BASE, OLLAMA_BASE)
# 4. Train the stack, then run plans (no_ai_g36 and cas need no LLM)
python experiments/train_cas.py
python experiments/run_v2.py --plan cheap --cpu 8
python experiments/run_v2.py --plan core --glm 6
# 5. Analysis, tables and manuscript
python experiments/analyze_v2.py && python experiments/paper_tables.py && python paper/build.py
```

Configurations: `no_ai_g36` (BAS only), `cas` (stack), `cas_no_ft`, `cas_no_complaint`, `cas_no_standby`,
`cas_copilot` (stack + LLM that answers messages), `cas_ambient` (stack + LLM operator), and operator ablations
`cas_ambient_no_ft`, `cas_ambient_card1` (generic building card), `cas_ambient_no_language`, `cas_ambient_no_fdd` (defined, not run),
`cas_ambient_qwen`.

## Results

Main comparison: three seeds for the LLM configurations (GLM-5.3-Flash), five for the configurations without an LLM.

| Open world (19 situations per seed) | Handled correctly |
|---|---|
| G36 BAS only | 26% |
| Conventional stack | 54% |
| Stack + LLM copilot | 63% |
| Stack + LLM operator | 74% |
| Stack + LLM operator, Qwen3.6-27B instead of GLM-5.3-Flash (three seeds) | 74% |

- **Closed world.** The stack alone repaired 50% of the faults; the LLM operator on top repaired 51% and
  cut thermal discomfort by 9.9% relative to the stack, through better handling of occupant complaints.
- **Open world.** The operator's gain came from language-only information and world knowledge (83% against
  48% for the stack) and from fault classes outside the training labels (100% against 60%).
- **Restraint is the weak point** (33% against 60%): the operator obeyed a spoofed order to shut down all
  air handlers in every seed.

The tables and figures of the paper are regenerated from `results/` by the three commands of step 5.

Every run stores its full LLM transcript, actions, work orders, messages with their interpretation, detector events
and injections, so each decision can be audited.

## Citation

If you use this code, please cite the accompanying paper (in preparation) and EmuBAS.

## License

MIT
