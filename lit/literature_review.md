# Ambient AI for Building Automation Systems — Novelty / Prior-Art Literature Review

*Compiled 2026-11-09 for a target submission to* Energy and Buildings.
*Method: about 60 WebSearch/WebFetch queries (arXiv, ScienceDirect, MDPI, ACM/BuildSys, NeurIPS, LBNL/PNNL repositories, Cambridge, university repositories, vendor pages). Every entry below was found in a search result. I added nothing from memory. Confidence: **H** = title, authors and venue/ID confirmed by the primary page or several independent records; **M** = confirmed by one record or a secondary aggregator, or some metadata (DOI, year, full author list) still needs checking; **L** = existence confirmed, but authors or venue are missing or come from a secondary source.*

**Concept under study.** An *ambient* (always-on, standby, event-driven) LLM agent for a BAS. It continuously ingests (a) occupant and operator natural-language inputs (complaints, requests, comments) and (b) BAS telemetry (trends, alarms, setpoints), and it proactively acts or suggests actions (FDD, setpoint changes, energy saving, comfort resolution) without being explicitly invoked.

---

## 1. Search coverage (queries executed)

ambient AI building automation LLM · proactive LLM agent HVAC · LLM building energy management review · LLM occupant complaint HVAC thermal comfort · LLM fault detection diagnosis HVAC · "Human-centered Ambient AI" smart buildings · He & Jazizadeh BEMS agent · LLM Brick/BACnet/SPARQL · Office-in-the-Loop agentic HVAC · ambient intelligence smart building survey · De Paola AmI energy survey · BuildingGPT · LLM HVAC control EnergyPlus zero-shot · LLM demand response agent · LangChain ambient agents · ChatGPT EnergyPlus Ahn · proactive conversational agent survey · ambient AI scribe RCT (DAX/Abridge/Nabla) · hot/cold complaints work-order text mining · LLM benchmark BOPTEST · OptAgent · LLM-HVAC critical review · JARVIS HVAC QA · AutoControl BOPTEST · NeurIPS LLM FDD · Mulayim BAS time-series LLM · BrickQA/BuildingQA · Zhang & Chen RSER · Liu Building Simulation · Song industrial control GPT-4 · TensorBuild/Virtual-BAS · BOPTEST · Sinergym/CityLearn · ACTB · LLM AHU/chiller FDD fine-tuning · LLM personalised thermal comfort · Ly/Shojaei/Gao · ProAgent / smart-home proactive · HIT ReAct smart-building agent · AirAgent · GPT-4 data mining BEM · ThermoLLM · HEMS LLM interface · Conversational DR · LLM point tagging/Brick · UserCentrix · LLM-RL action masking · alarm-management LLM agent · LLM work-order classification · Vyas & Mercangöz fault-tolerant LLM control · BuildSys 2025 LLM papers · BrainBox ARIA · Sensors 2025 DT+LLM review · TCEval/ThermalComfortBot · CMU LLM digital twin · Cook/Augusto AmI.

---

## 2. Annotated bibliography (verified)

### A. Closest works: LLM agents that monitor and act on building operation
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 1 | **He, T., Jazizadeh, F. (2025).** Context-aware LLM-based AI Agents for Human-centered Energy Management Systems in Smart Buildings. arXiv:2512.25055 (doi:10.48550/arXiv.2512.25055). `he2025context` | BEMS agent framework with perception, brain and action modules in a closed loop, built on the OpenAI Assistants API. Tested on 120 user queries over 4 **residential** datasets. Accuracy: device control 86%, memory 97%, scheduling 74%, energy analysis 77%, cost 49%; also reports latency and tokens per query (~29k). **Query-driven**; the abstract does not claim unprompted action. | H |
| 2 | **He, T. (2025).** Human-centered Ambient Artificial Intelligence in Smart Buildings. PhD dissertation, Virginia Tech (chair: F. Jazizadeh). `he2025dissertation` | Uses the term "ambient AI" for buildings. Covers context awareness (occupant profiles, operations, physiology), a 307-person survey (users prefer **semi-automatic**, suggest-then-confirm automation), the LLM-BEMS agent, and wearable stress detection. | H |
| 3 | **Ly, R., Shojaei, A., Gao, X. (2025).** Smart Building Operations and Virtual Assistants Using LLM. *FSE Companion '25*, ACM. doi:10.1145/3696630.3728706. `ly2025smart` | LLM virtual assistant plus a separate "operation automation" agent that monitors sensors and occupancy and adjusts conditions against **predefined comfort thresholds** without human input. Prototype only. | H |
| 4 | **Ly, R., Shojaei, A. (2024).** Autonomous Building Cyber-Physical Systems Using Decentralized Autonomous Organizations, Digital Twins, and Large Language Model. arXiv:2410.19262. `ly2024autonomous` | LLM function-calling agent compares real-time sensor data with thresholds (set by DAO smart contracts) and actuates HVAC and lighting; includes a digital twin. | H |
| 5 | **Sawada, T., Mizuno, M., Hasegawa, T., Yokoyama, K., Kono, M. (2025).** Office-in-the-Loop: an investigation into Agentic AI for advanced building HVAC control systems. *Data-Centric Engineering* 6:e31. doi:10.1017/dce.2025.10010. `sawada2025office` | **Real office** (~322 m²). A generative-AI agent takes sensor data **plus occupant comfort feedback** and outputs setpoints. Reports up to 47.92% energy saving and 26.36% comfort gain. The closest *field* work. Scope is setpoint control only: no FDD, alarms, free-text complaint stream or operator channel. | H |
| 6 | **Sawada, T. et al. (2024).** Office-in-the-Loop for Building HVAC Control with Multimodal Foundation Models. ACM BuildSys '24. doi:10.1145/3671127.3698182. `sawada2024office` | Earlier conference version of #5. DOI taken from a slide deck; check it in the ACM DL. | M |
| 7 | **Jiang, Z., Xu, W., Dong, B. (2026).** OptAgent: an Agentic AI framework for Intelligent Building Operations. arXiv:2601.20005 (listed as in *Advances in Applied Energy*). `jiang2026optagent` | Physics-informed digital environment (thermal, HVAC, DER), 11 specialist agents and 72 MCP tools. Benchmark of about 4,000 runs scoring planning, agent-selection and tool-selection accuracy, tokens, time and cost. Request-driven orchestration. | H |
| 8 | **Yan, X., Yang, X., Jin, N., Chen, Y., Li, J. (2025).** A general AI agent framework for smart buildings based on large language models and ReAct strategy. *Smart Construction* 2. `yan2025general` | Prompt-only ReAct agent; 91% task completion in a virtual building; deployed on a single-board computer in a model building. | M |
| 9 | **Saleh, A., Hassaan, M., Zhang, Q., Tarkoma, S., Pirttikangas, S., Lovén, L. (2025).** LLM-powered Smart Spaces with Multi-agent User-centric Adaptation. *IEEE ICDCSW 2025*, 576–581. doi:10.1109/ICDCSW63273.2025.00109. `saleh2025llm` | Personal agents negotiate with building agents over temperature, humidity and lighting according to real-time preferences, while respecting energy efficiency. | H |
| 10 | **Saleh, A. et al. (2025).** UserCentrix: An Agentic Memory-augmented AI Framework for Smart Spaces. arXiv:2505.00472. `saleh2025usercentrix` | Memory-augmented agentic smart-space framework with "proactive scaling" by task urgency and Value-of-Information decisions. | M |

### B. LLM control of HVAC (simulation)
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 11 | **Ahn, K.U., Kim, D.W., Cho, H.M., Chae, C.U. (2023).** Alternative Approaches to HVAC Control of ChatGPT for Autonomous Building System Operations. *Buildings* 13(11):2680. doi:10.3390/buildings13112680. `ahn2023alternative` | ChatGPT coupled to an EnergyPlus office (AHUs, chillers). 16.8% energy reduction vs 24.1% for DQN, with no training. | H |
| 12 | **Song, L., Zhang, C., Zhao, L., Bian, J. (2023).** Pre-Trained Large Language Models for Industrial Control. arXiv:2308.03028. `song2023pretrained` | GPT-4 as an in-context HVAC controller using demonstrations; comparable to RL with few samples. | H |
| 13 | **Bhatt, K., Lin, X., Amos, M., Salim, F.D., Hu, W. (2026).** ThermoLLM: Thermodynamics-Aware HVAC Control with Spatial-Semantic Knowledge Graph. arXiv:2606.22911. `bhatt2026thermollm` | LLM controller grounded in a Brick-style spatial knowledge graph plus interaction history; 5-zone EnergyPlus; best energy–comfort trade-off and lowest PMV violation. | H |
| 14 | **(Authors not retrieved) (2026).** Hierarchical Control Framework Integrating Large Language Models with Reinforcement Learning for Decarbonized HVAC Operation. arXiv:2603.26050. `anon2026hierarchical` | Fine-tuned LLM produces feasible action masks for masked RL in multi-zone HVAC. | M |
| 15 | **Hu, Z., Li, M., Tang, H., Wang, Z. (2025).** AutoControl: An end-to-end fully automated workflow for control design of building energy systems. *Energy* 336:138329. doi:10.1016/j.energy.2025.138329. `hu2025autocontrol` | Two LLM agents read a Brick model and generate and tune PI controller code; evaluated on **BOPTEST** (air, hydronic, two-zone); temperature MAE 0.323 °C. | H |
| 16 | **Vyas, J., Mercangöz, M. (2025).** Autonomous Control Leveraging LLMs: An Agentic Framework for Next-Generation Industrial Automation. arXiv:2507.07115. `vyas2025autonomous` | LLM agent for fault recovery as FSM path planning combined with continuous control (process plant). Transferable pattern for BAS fault-tolerant control. | H |

### C. LLMs for BAS data access, semantics and Q&A ("chat with your building")
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 17 | **Lee, S., Kang, M., et al. (2025).** LLM-based Question-Answer Framework for Sensor-driven HVAC System Interaction (JARVIS). arXiv:2507.04748. `lee2025jarvis` | Two-stage LLM Q&A over commercial HVAC sensor data with a parameterised SQL builder; expert QA set and user study. Reactive. | H |
| 18 | **Mulayim, O.B., Prakash, A., Paul, L., Pritoni, M. (2025).** Extraction and Analysis of Time Series Data from Building Automation Systems Using Large Language Models. *ASHRAE Annual Conference*, Phoenix. doi:10.20357/B73W4C. `mulayim2025extraction` | GPT-4o generates SPARQL over a semantic model, retrieves BAS time series, and computes and plots answers. | H |
| 19 | **Mulayim, O.B., Anwar, A., Saka, M., Paul, L., et al., Fierro, G., Pritoni, M., Bergés, M. (2026).** BuildingQA: A Benchmark for Natural Language Question Answering over Building Knowledge Graphs. LBNL report. `mulayim2026buildingqa` | NL-to-SPARQL benchmark over Brick knowledge graphs; best F1 is only 0.38. | M |
| 20 | **(Authors not retrieved).** BrickQA: Bridging the Semantic Gap in Building Operations with Dynamic Graph Exploration. eScholarship qt9km6t35v. `brickqa` | Agentic NL-to-SPARQL (decomposition, schema exploration, validation); +0.29–0.36 F1 over ReAct on BuildingQA. | L |
| 21 | **Zhang, L., Chen, Z., Ford, V. (2024).** Advancing Building Energy Modeling with Large Language Models: Exploration and Case Studies. *Energy and Buildings*, 114788. doi:10.1016/j.enbuild.2024.114788 (arXiv:2402.09579). `zhang2024advancing` | ChatGPT + EnergyPlus integration case studies (BEM). | H |

### D. LLM-based FDD and anomaly detection
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 22 | **Lin, S., Hua, C. (2025).** Physics-Informed Large Language Models for HVAC Anomaly Detection with Autonomous Rule Generation (PILLM). NeurIPS 2025 UrbanAI Workshop; arXiv:2510.17146. `lin2025pillm` | LLM in an evolutionary loop generates interpretable physics-informed detection rules; state-of-the-art precision and F1 on the LBNL FDD dataset. | H |
| 23 | **Lee, X.Y., Vidyaratne, L., Farahat, A., Gupta, C. (2025).** Exploring LLM-based Frameworks for Fault Diagnosis. arXiv:2509.23113. `lee2025exploring` | Single vs multi-LLM and raw vs statistical inputs on a simulated HVAC system. Summarised statistics work best; calibration is poor under continual fault cycles. | H |
| 24 | **(Authors not retrieved) (2025).** Advancing Building Autonomy with LLM-Based Fault Detection and Preventive Maintenance. NeurIPS 2025 (workshop), poster 136665. `anon2025advancing` | LLM FDD and predictive maintenance across simulated HVAC, electrical and elevator systems. | L |
| 25 | **Zhang, J., Zhang, C., Lu, J., Zhao, Y. (2025).** Domain-specific large language models for fault diagnosis of HVAC systems by labeled-data-supervised fine-tuning. *Applied Energy* 377:124378. doi:10.1016/j.apenergy.2024.124378. `zhang2025domain` | Fine-tuned GPT-3.5: RP-1312 AHU accuracy rises from 29.5% to 100%; also VAV and chiller. | H |
| 26 | **Zhang, C., Lu, J., Zhao, Y. (2024).** Generative pre-trained transformers (GPT)-based automated data mining for building energy management: Advantages, limitations and the future. *Energy and Built Environment*. doi:10.1016/j.enbenv.2023.06.005. `zhang2024gpt` | GPT-4 on load prediction, fault diagnosis and anomaly detection; notes output instability. *(Title wording taken from press/DOAJ records; check it on the publisher page.)* | M |

### E. Occupant natural language, thermal comfort and complaints
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 27 | **Arslan, M., Munawar, S., Mahdjoubi, L., Manu, P. (2025).** ThermalComfortBot (agentic-RAG LLM for building thermal-comfort monitoring). *Energy and Buildings*, 116276. doi:10.1016/j.enbuild.2025.116276. `arslan2025thermalcomfortbot` | BIM + sensors + agentic RAG chatbot; 94% accuracy in a real case. Q&A monitoring, reactive. *(Exact title to check.)* | M |
| 28 | **Liu, D., Zhou, X., Li, Y. (2026).** Conversational preference learning for personalized thermal comfort control with a lightweight large language model. *Energy and Buildings*, 117181. doi:10.1016/j.enbuild.2026.117181. `liu2026conversational` | NL comfort requests mapped to preference models and control; per the 2026 review, **not integrated with live sensors**. | M |
| 29 | **Li, J. (2025).** TCEval: Using Thermal Comfort to Assess Cognitive and Perceptual Abilities of AI. arXiv:2512.23217. `li2025tceval` | LLM agents as synthetic occupants; near-random on discrete comfort classification (best exact match 31%). An important caveat for synthetic complaint generation. | H |
| 30 | **Yang, H., Siew, M., Joe-Wong, C. (2024).** An LLM-Based Digital Twin for Optimizing Human-in-the Loop Systems. FMSys @ CPS-IoT Week; arXiv:2403.16809. `yang2024llmdt` | LLM agents simulate the thermal preferences of mall population groups to feed RL. | H |
| 31 | **Sasaki, Techasarntikul, Ohsita, Shimonishi (2025).** LLM-Driven Agent-Based Evaluation Framework for Occupant-Centric HVAC Control Considering Individual Differences and Movement Behavior. *ACM BuildSys '25*. `sasaki2025llmdriven` | LLM occupant agents vote on thermal sensation and movement, coupled to building simulation. Useful as a synthetic occupant-stream generator. | M |
| 32 | **Gunay, H.B., Shen, W., Yang, C. (2019).** Text mining building maintenance work orders for component fault frequency. *Building Research & Information*. `gunay2019text` | Pre-LLM CMMS text mining of complaints and work orders. | M |
| 33 | **Dutta, S., Gunay, H.B., Bucking, S. (2020).** A method for extracting performance metrics using work-order data. *Science and Technology for the Built Environment* 26(3). `dutta2020method` | Hot/cold complaint patterns from work orders (e.g., a 2 pm "too hot" peak). Offline analytics. | M |

### F. Residential HEMS and demand-response LLM agents
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 34 | **Michelon, F., Zhou, Y., Morstyn, T. (2025).** Large Language Model Interface for Home Energy Management Systems. arXiv:2501.07919. `michelon2025llm` | ReAct LLM elicits user parameters for an HEMS optimiser. | H |
| 35 | **El Makroum, R., Zwickl-Bernhard, S., Kranzl, L. (2025).** Agentic AI Home Energy Management System: A Large Language Model Framework for Residential Load Scheduling. arXiv:2510.26603 (*Results in Engineering* 2026, 109857). `elmakroum2025agentic` | Multi-agent LLM HEMS for load scheduling. | H |
| 36 | **El Makroum, R., Zwickl-Bernhard, S., Kranzl, L., Auer, H. (2026).** Conversational Demand Response: Bidirectional Aggregator-Prosumer Coordination through Agentic AI. arXiv:2603.06217. `elmakroum2026conversational` | Aggregator agent and HEMS agent negotiate DR in natural language; open source. | H |
| 37 | **Jonah, S. (2026).** LLMs for Agentic Home Energy Management. arXiv:2607.04569. `jonah2026llms` | Agentic LLM HEMS. | M |
| 38 | **Men, H., Hu, Y., Gao, Y., Mou, X., Xu, Y., Xiao, X. (2026).** An Autonomous Agent Framework for Feature-Label Extraction from Device Dialogues and Automatic Multi-Dimensional Device Hosting Planning Based on LLMs (AirAgent). arXiv:2601.20194. `men2026airagent` | **Proactive** perception and orchestration for home air systems (voice + sensors + health guidelines). Residential IAQ. | H |

### G. Proactive / ambient agent foundations (outside buildings)
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 39 | **Lu, Y. et al. (2024).** Proactive Agent: Shifting LLM Agents from Reactive Responses to Active Assistance. arXiv:2410.12361. `lu2024proactive` | ProactiveBench (6,790 events) with a reward model; F1 66.47% for proactive help offers. Supplies metrics for "when to intervene". | H |
| 40 | **Yang, B., Xu, L., Zeng, L., et al., Xing, G., Yan, Z. (2025).** ProAgent: Harnessing On-Demand Sensory Contexts for Proactive LLM Agent Systems. arXiv:2512.06721. `yang2025proagent` | Tiered perception (cheap sensors always on, expensive ones on demand) plus a proactive LLM reasoner; +33.4% proactive accuracy, +16.8% tool F1. Directly reusable design for always-on cost control. | H |
| 41 | **King, E., Yu, H., Lee, S., Julien, C. (2024).** Sasha: Creative Goal-Oriented Reasoning in Smart Homes with Large Language Models. *Proc. ACM IMWUT* 8(1); arXiv:2305.09802. `king2024sasha` | LLM handles under-specified goals ("make it cozy") in smart homes. | H |
| 42 | **Deng, Y., Liao, L., Lei, W., Yang, G.H., Lam, W., Chua, T.-S. (2023).** A Survey on Proactive Dialogue Systems: Problems, Methods, and Prospects. *IJCAI 2023*; arXiv:2305.02750. Extended as *Proactive Conversational AI: A Comprehensive Survey…*, ACM TOIS, doi:10.1145/3715097. `deng2023survey` | Taxonomy of proactivity. *(Author list beyond Deng from memory; check it.)* | M |
| 43 | **Ambient AI scribe RCT (2025).** Ambient AI Scribes in Clinical Practice: A Randomized Trial. *NEJM AI* (UCLA, DAX vs Nabla vs usual care; PMID 41497288). `ambientscribe2025rct` | Evidence base and evaluation template (time saved, burden or burnout scales, error rate) for the "ambient" analogy. *(Authors not retrieved.)* | M |
| 44 | **Chase, H. / LangChain (2025).** "Ambient agents" concept: event-stream-triggered agents with human approval ("agent inbox"). Grey literature (Sequoia *Training Data* podcast; LangChain blog). `langchain2025ambient` | Source of the "ambient agent" term in software: triggered by events, not chat, with human-in-the-loop approve, edit or reject. | M (grey) |

### H. Classic Ambient Intelligence (AmI) in buildings
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 45 | **Cook, D.J., Augusto, J.C., Jakkula, V.R. (2009).** Ambient intelligence: Technologies, applications, and opportunities. *Pervasive and Mobile Computing* 5(4):277–298. doi:10.1016/j.pmcj.2009.04.001. `cook2009ambient` | Canonical AmI definition: sensitive, responsive, adaptive, transparent, ubiquitous, intelligent. | H |
| 46 | **De Paola, A., Ortolani, M., Lo Re, G., Anastasi, G., Das, S.K. (2014).** Intelligent Management Systems for Energy Efficiency in Buildings: A Survey. *ACM Computing Surveys* 47(1):13. doi:10.1145/2611779. `depaola2014intelligent` | AmI-framed BEMS survey (sensing, processing, user interaction, actuation). The pre-LLM lineage for "ambient" BEMS. | H |

### I. Reviews of LLMs for building energy
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 47 | **Neubauer, A., Hong, T., Li, H., Yu, M., Darbandi, A., Fürst, Y., Kriegel, M. (2026).** Large Language Models for HVAC Operations in Building Energy Systems: A Critical Review of Methods, Applications, and Deployment Readiness. arXiv:2609.05314. `neubauer2026llm` | 66 studies (2023 to Mar 2026). None is deployment-ready and only 4 reach pilot level. "Autonomous agentic operation and unvalidated occupant proxies remain research-stage." Calls for orchestration evaluation under operational constraints. The **most up-to-date gap statement**. | H |
| 48 | **Zhang, L., Chen, Z. (2025).** Opportunities of applying Large Language Models in building energy sector. *Renewable and Sustainable Energy Reviews* 214:115558 (arXiv:2312.11701). `zhang2025opportunities` | Survey of LLM uses (control, code, data, knowledge, education) and challenges. *(DOI is probably 10.1016/j.rser.2025.115558; check it.)* | H |
| 49 | **Liu, et al. (2025).** Large language models for building energy applications: Opportunities and challenges. *Building Simulation* 18(2):225–234. doi:10.1007/s12273-025-1235-9. `liu2025large` | Perspective with a roadmap (ICL, fine-tuning, RAG, multimodal). *(Full author list not retrieved.)* | M |
| 50 | **Wan, H., Zhang, J., Chen, Y., Xu, W., Feng, F. (2025).** Exploring Gen-AI applications in building research and industry: A review. *Building Simulation* 18(6):1251–1273. doi:10.1007/s12273-025-1279-x (arXiv:2410.01098). `wan2025exploring` | PNNL review of GenAI (LLMs and diffusion) in buildings. | H |
| 51 | **Amangeldy, B., Tasmurzayev, N., Imankulov, T., et al. (2025).** AI-Powered Building Ecosystems: A Narrative Mapping Review on the Integration of Digital Twins and LLMs for Proactive Comfort, IEQ, and Energy Management. *Sensors* 25(17):5265. doi:10.3390/s25175265. `amangeldy2025aipowered` | Uses "**proactive** comfort" framing at the conceptual and review level; proposes digital twins of building and occupants. No implemented agent. | H |
| 52 | **Choi (2026).** Research Trend Analysis on Building Energy Management Utilizing Large Language Models. *J. Korean Inst. Commun. Inf. Sci.* `choi2026research` | Trend review. | L |

### J. Testbeds and benchmarks
| # | Citation | What it does | Conf. |
|---|---|---|---|
| 53 | **Blum, D., Arroyo, J., Huang, S., Drgoňa, J., Jorissen, F., Walnum, H.T., Chen, Y., Benne, K., Vrabie, D., Wetter, M., Helsen, L. (2021).** Building optimization testing framework (BOPTEST) for simulation-based benchmarking of control strategies in buildings. *J. Building Performance Simulation* 14(5):586–610. doi:10.1080/19401493.2021.1986574. `blum2021boptest` | Containerised Modelica emulators, REST API, standard KPIs. | H |
| 54 | **Jiménez-Raboso, J. et al. (2021).** Sinergym: A Building Simulation and Control Framework for Training RL Agents. *ACM BuildSys '21*. doi:10.1145/3486611.3488729; journal version *Energy and Buildings* 327 (2025) 115075, doi:10.1016/j.enbuild.2024.115075. `sinergym2021` | Gym wrapper around the EnergyPlus API. *(First author from memory; check it.)* | M |
| 55 | **Vázquez-Canteli, J.R., Dey, S., Henze, G., Nagy, Z. (2020).** CityLearn: Standardizing Research in Multi-Agent RL for Demand Response and Urban Energy Management. arXiv:2012.10504 (v1.0: ACM BuildSys '19, doi:10.1145/3360322.3360998). `vazquez2020citylearn` | Multi-building DR and RL environment. | H |
| 56 | **Marzullo, T., Dey, S., Long, N., Leiva Vilaplana, J., Henze, G.** A high-fidelity building performance simulation test bed for the development and evaluation of advanced controls (ACTB). NREL. `marzullo2022actb` | Spawn-of-EnergyPlus plus Python controllers; G36 baseline; do-mpc and Gym interfaces. *(Year and venue to check.)* | M |
| 57 | **BrainBox AI (2024).** ARIA, generative-AI virtual building assistant (press release, 26 Mar 2024). `brainbox2024aria` | Commercial "talk to your building" copilot (FDD, reporting, control) on Amazon Bedrock. Conversational and reactive. Grey literature. | M (grey) |

*Not included because they could not be verified as academic works: "BuildingGPT" (no such paper found); "Gen-HVAC" (Hugging Face README only); a "Virtual-BAS" from TensorBuild Lab (not found online, so presumably the authors' own in-house testbed); the GitHub "AutonomousBuildingOperator" (bbartling), which is a concept repository.*

---

## 3. Novelty verdict

**Question.** Has anyone published an *ambient* (always-on, event-driven, proactive) LLM agent that **jointly fuses occupant natural-language input streams and continuous BAS telemetry monitoring** for energy and comfort management?

**Answer: No, as far as this search can tell (as of 2026-11-09).** Each half exists separately, and the word "ambient" is already in use (He 2025 dissertation; Amangeldy 2025 "proactive comfort"). No paper implements and evaluates an always-on agent that (i) subscribes to both an unstructured occupant/operator text stream and BAS trend and alarm streams, (ii) decides **on its own when to act or speak** (event-triggered rather than query-triggered), and (iii) covers FDD, comfort complaints and energy together in a commercial BAS. The newest systematic review (Neubauer et al., 2026, 66 studies) does not list one. It classes autonomous agentic operation as research-stage and the Office-in-the-Loop works as human-in-the-loop setpoint control.

**Closest works and what they lack**

| Work | Has | Lacks |
|---|---|---|
| He & Jazizadeh 2025 (+ He diss.) | "Ambient AI" framing, LLM-BEMS perception–brain–action loop, accuracy/latency/cost benchmark | Residential smart-home data, not a commercial BAS; evaluated with **user queries** (reactive); no free-text complaint stream; no FDD or alarm monitoring; no proactive trigger policy |
| Sawada et al. 2024/2025 (Office-in-the-Loop) | Real office; sensors + occupant comfort feedback feed the LLM; energy and comfort gains | Fixed-period setpoint loop, not event-driven; comfort feedback is structured votes, not free-text complaints or operator dialogue; no FDD, alarms or root cause; single small office; no proactive-communication behaviour |
| Ly, Shojaei (& Gao) 2024/2025 | Background automation agent + separate chat assistant | Threshold rules; the two channels are not fused (complaints do not trigger telemetry diagnosis); no FDD; prototype-level evaluation with no energy KPIs |
| OptAgent (Jiang, Xu, Dong 2026) | Multi-agent, MCP tools, physics-informed environment, large benchmark | Request-driven orchestration; no occupant NL stream; no always-on trigger |
| JARVIS, Mulayim 2025, BrickQA/BuildingQA, ARIA | NL access to BAS telemetry | Purely reactive "chat with your building" |
| PILLM, Lee 2025, Zhang 2025 (FDD) | LLM over telemetry for faults | Batch or offline classification; no occupant input; no action loop |
| ThermalComfortBot, Liu 2026, Sasaki 2025, TCEval | Occupant language and comfort | Q&A or preference learning; Liu is not live-sensor integrated; no BAS FDD |
| AirAgent, ProAgent, ProactiveBench | Proactive LLM agents with sensors | Home IAQ, AR glasses or desktop domains; no BAS or energy KPIs |
| Gunay/Dutta work-order mining | Complaint ↔ building performance link | Offline, pre-LLM, no agent |

---

## 4. Defensible research gaps for a feasibility study

1. **G1 – Dual-stream fusion in an always-on loop.** First agent that jointly ingests occupant and operator NL streams and BAS telemetry (trends, alarms, setpoints) and links them causally. Example: a "too hot in 3 East" complaint triggers retrieval of the zone and VAV trends, a diagnosis (stuck damper vs schedule vs setpoint), and an action or work order. Prior work has one stream at a time (Sawada uses structured votes; He uses queries; FDD work uses telemetry only).
2. **G2 – "Complaints as sensors" for FDD.** Treat free-text complaints as weak labels or triggers for fault localisation, and measure whether complaint + telemetry fusion beats telemetry-only FDD on detection latency and isolation accuracy. Prior complaint analysis (Gunay 2019; Dutta 2020) is offline and pre-LLM.
3. **G3 – Proactivity policy and autonomy tiers.** Explicit *when-to-intervene* logic (silent log / notify operator / suggest to occupant / auto-act within guardrails), evaluated for false-intervention rate and alert fatigue. This is grounded in the semi-automatic preference (He 2025) and in ProactiveBench metrics. No building paper studies this.
4. **G4 – Ambient-BAS benchmark protocol.** A reproducible scenario suite on an open emulator (BOPTEST, or your Virtual-BAS) with injected faults, schedule and setpoint anomalies, and scripted or LLM-generated occupant complaint streams. Report both control KPIs and agent KPIs. The review explicitly calls for orchestration evaluation under operational constraints. Caveat: TCEval shows synthetic LLM occupants are unreliable, so use scripted complaint templates derived from real work-order categories and/or human-in-the-loop trials.
5. **G5 – Cost and latency of always-on operation.** Event filtering and tiered perception (rule-based or statistical prefilters wake the LLM, after ProAgent) vs naive periodic polling. Report tokens/day, $/zone-month, and wake-up rate vs missed-event rate. He & Jazizadeh already flag the accuracy-vs-cost trade-off (~29k tokens per query).

**Recommended framing.** *"From reactive copilots to ambient agents: a feasibility study of an always-on, event-driven LLM agent that fuses occupant feedback and BAS telemetry for proactive comfort, fault and energy management."* Position it explicitly against (a) chat-with-your-building copilots (JARVIS, ARIA, Mulayim, He & Jazizadeh), (b) LLM-as-controller (Ahn, Song, ThermoLLM, Office-in-the-Loop) and (c) offline LLM-FDD. Borrow the evaluation logic of the ambient-scribe RCTs: burden reduction for operators, error rate, and acceptance. Claim **feasibility**, not deployment readiness, which matches the review's readiness taxonomy.

**Evaluation metrics used by the closest works (adopt or combine)**
- *Agent task metrics*: per-category accuracy, latency (s), tokens/query, $/query (He & Jazizadeh); planning, agent-selection, tool-selection and parameter-extraction accuracy (OptAgent); tool-call F1 and proactive prediction accuracy (ProAgent); proactive F1 and false-alarm rate (ProactiveBench).
- *Building metrics*: energy saving % and comfort improvement % vs baseline (Office-in-the-Loop, Ahn); PMV violation rate and comfort-violation % (ThermoLLM); BOPTEST KPIs (thermal discomfort `tdis_tot` K·h/zone, energy `ener_tot`, cost `cost_tot`, emissions `emis_tot`, IAQ `idis_tot`, computational time ratio `time_rat`); temperature MAE (AutoControl).
- *FDD metrics*: precision, recall, F1, diagnosis accuracy (PILLM, Zhang 2025); add time-to-detection.
- *Ambient-specific (proposed)*: complaint-to-resolution time, share of complaints resolved without operator, unprompted-intervention precision, operator acceptance rate of suggestions, missed-event rate, LLM wake-ups/day.

---

## 5. Open testbeds and benchmarks usable for the study

| Resource | Use for ambient-BAS study |
|---|---|
| **BOPTEST** (Blum 2021) | Best fit: Modelica emulators with baseline control, REST API for reading and overriding points, standard KPIs, fault and scenario options. Natural "virtual BAS" back end for telemetry streams. |
| **Sinergym** (EnergyPlus, Gym) | Many EnergyPlus buildings; easy setpoint actuation; weaker on low-level points and alarms. |
| **CityLearn** | Multi-building DR and flexibility scenarios (DR-agent extension). |
| **ACTB** (NREL/CU Boulder) | Spawn-of-EnergyPlus with G36 sequences; closer to real BAS sequences. |
| **BuildingQA / Brick models** (LBNL) | NL-to-SPARQL point-retrieval benchmark for the agent's grounding layer. |
| **LBNL Automated FDD / RP-1312 datasets** | Ground-truth faults for the FDD component (used by PILLM and Zhang 2025). |
| **TCEval, Sasaki BuildSys'25 occupant agents** | Synthetic occupant-feedback generators (use with caution). |
| **ProactiveBench** | Methodology for scoring proactive interventions. |
| **Your own Virtual-BAS** | No public "Virtual-BAS" paper was found. If it is in-house, describing it is itself a contribution (point-level BACnet/Brick-like interface with alarms). |
