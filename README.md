# Ambient-BAS-Agent

**An always-on (ambient) large-language-model operator for building automation systems, and a closed-loop
feasibility study on an EnergyPlus-driven emulated BAS.**

Author: Liang Zhang, University of Arizona ([TensorBuild Lab](https://sites.arizona.edu/tensorbuild-lab)).

Most LLM tools for buildings are *reactive copilots*: they answer when someone asks. Building problems rarely
announce themselves. A drifting thermostat, a stuck damper or an air handler left on all night are visible only to
someone who watches the data continuously **and** listens to the occupants. This repository implements and evaluates
an **ambient operator** that:

1. **perceives two streams continuously**: free-text messages from occupants and the facility manager, plus the BAS
   telemetry, alarms and grid signals;
2. **wakes itself** through a cheap always-on *attention gate*: normal-behaviour models, expert rules, alarm onsets,
   demand-response and price signals, messages, morning and evening reviews, and self-scheduled follow-ups;
3. **investigates and acts** with an LLM tool loop (ReAct). It can make temporary set-point changes inside a safety
   envelope, create work orders for a (simulated) maintenance crew, reply to occupants and notify the facility manager;
4. **remembers** cases, its own actions and technician feedback between wake-ups.

The agent runs in lock-step with [EmuBAS / Virtual-BAS](https://github.com/TensorBuildLab/Virtual-BAS), an open-source
emulator of a real BAS. In EmuBAS, EnergyPlus provides the physics of the DOE large office, and a real-world layer
provides sensor errors, stochastic occupancy, PMV/PPD-driven occupant complaints and labelled faults.

![architecture](paper/figures/fig_arch.png)

## Repository layout

| Path | Content |
|---|---|
| `ambientbas/building.py` | building card for the LLM, natural-language location generator, rule-based location parser |
| `ambientbas/streams.py` | occupant message stream (from simulated complaints, CO2 and TVOC) and scripted facility-manager requests |
| `ambientbas/salience.py` | attention gate: normal-behaviour models (GBRT), expert rules, alarms, grid events |
| `ambientbas/tools.py` | LLM tools and the safety envelope |
| `ambientbas/agents.py` | paradigms: `NoAI`, `RuleBased`, `LLMAgent` (`reactive`, `polling`, `ambient`) |
| `ambientbas/technician.py` | simulated maintenance crew, fault taxonomy |
| `ambientbas/metrics.py` | truth-based KPIs (energy, cost, CO2, discomfort, complaints, faults, messages) |
| `ambientbas/runner.py` | lock-step episode runner |
| `scenarios/*.yaml` | six one-week scenarios (faults, events, manager requests) |
| `experiments/run.py`, `run_matrix.py`, `analyze.py` | run one episode / the experiment matrix; aggregate results and figures |
| `results/` | summary tables (`summary.csv`, `summary_by_scenario.csv`, `ablation_pairs.csv`) and per-run records |
| `paper/` | manuscript (Markdown master, DOCX, PDF, elsarticle LaTeX), figures, bibliography |
| `lit/` | literature search protocol and annotated bibliography (novelty check) |

## Quick start

```bash
# 1. EnergyPlus 23.2 (https://github.com/NREL/EnergyPlus/releases/tag/v23.2.0); set ENERGYPLUS_DIR if not in a default location
# 2. EmuBAS testbed + this package
git clone https://github.com/TensorBuildLab/Virtual-BAS.git external/Virtual-BAS
python -m venv .venv && source .venv/bin/activate
pip install -e "external/Virtual-BAS[all]" -r requirements.txt
# 3. An OpenAI-compatible LLM endpoint (llama.cpp server, Ollama, vLLM ...); see ambientbas/llm.py (GLM_BASE, OLLAMA_BASE)
# 4. Run one episode
python experiments/run.py --scenario scenarios/s1_summer.yaml --config ambient
python experiments/run.py --scenario scenarios/s1_summer.yaml --config rule_based   # no LLM needed
# 5. Whole matrix and analysis
python experiments/run_matrix.py --plan cheap main polling ablation
python experiments/analyze.py && python paper/build.py
```

Configurations (`experiments/run.py`): `no_ai`, `rule_based`, `reactive`, `polling`, `ambient`, and the ablations
`ambient_no_occupant`, `ambient_no_nbm`, `ambient_no_memory`, `ambient_standard_tier`, `ambient_high_reasoning`,
`ambient_qwen`, `reactive_qwen`.

## Results

Six one-week scenarios with 23 injected faults (42 building-days), with local open-weight models (GLM-5.3-Flash and Qwen3.6-27B):

| | BAS only | Rule-based | Reactive LLM | Polling LLM (2 h) | Ambient LLM (event gate) |
|---|---|---|---|---|---|
| Faults repaired | 0% | 43% | 35% | 57% | 52% |
| HVAC electricity saving | – | 5.8% | 7.1% | 13.4% | 11.8% |
| Temperature-band violation reduction | – | 55% | 56% | 67% | 69% |
| Thermal discomfort reduction | – | −3.8% | 7.5% | 15.7% | 7.7% |
| Work orders / no fault found | – | 24 / 11 | 70 / 57 | 64 / 36 | 65 / 42 |
| Median reply to occupants | – | instant (template) | 20 min | 60 min | 20 min |
| Mean DR shed | – | 45 kW | 40 kW | 67 kW | 106 kW |
| Wake-ups / k tokens per day | – | – | 7.3 / 194 | 12.0 / 309 | 12.6 / 339 |

Main findings:
- Agents that watch the data repair far more faults than a reactive copilot. This holds for both models.
- Occupant messages drive the comfort gains but also most of the false dispatches.
- An event-driven gate matches a 2-hourly clock on outcomes but responds faster.
- Without memory, false dispatches quadruple.

Full tables: `results/summary.csv`, `results/summary_by_scenario.csv`, `results/ablation_pairs.csv`. The manuscript is in `paper/`. Every run stores its full agent transcript (`transcript.jsonl`), actions, work orders, messages with the agent's interpretation, detector events and injected faults, so each decision can be audited.

## Citation

If you use this code, please cite the accompanying paper (in preparation) and EmuBAS.

## License

MIT
