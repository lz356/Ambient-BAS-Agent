"""Run one episode: python experiments/run.py --scenario scenarios/s1_summer.yaml --config ambient --out results/runs"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ambientbas.runner import load_scenario, run_episode  # noqa: E402

CONFIGS = {
    "no_ai": {"agent": "no_ai"},
    "fault_free": {"agent": "no_ai", "force_nbm": True, "fault_free": True},
    "ambient_high_reasoning": {"agent": "llm", "mode": "ambient", "llm": "glm-5.3-flash-high"},
    "rule_based": {"agent": "rule_based"},
    "no_ai_g36": {"agent": "no_ai", "control": {"profile": "g36"}},
    # conventional ambient stack (G36 + reflexes + trained FDD + functional tests + conventional NLU), no LLM
    "cas": {"agent": "cas", "control": {"profile": "g36"}},
    "cas_no_ft": {"agent": "cas", "control": {"profile": "g36"}, "ftest": False},
    "cas_no_standby": {"agent": "cas", "control": {"profile": "g36"}, "standby": False},
    "cas_no_complaint": {"agent": "cas", "control": {"profile": "g36"}, "complaint_offsets": False},
    # the stack plus a reactive LLM copilot for language (today's typical "FDD platform + chatbot")
    "cas_copilot": {"agent": "llm", "mode": "reactive", "cas": "copilot", "control": {"profile": "g36"}, "ftest": True,
                    "sched_tool": True, "card": 2},
    # the stack as perception and reflexes, the LLM as always-on operator that decides (proposed)
    "cas_ambient": {"agent": "llm", "mode": "ambient", "cas": "advisor", "control": {"profile": "g36"}, "ftest": True,
                    "sched_tool": True, "card": 2},
    "cas_ambient_no_ft": {"agent": "llm", "mode": "ambient", "cas": "advisor", "control": {"profile": "g36"}, "ftest": False,
                          "sched_tool": True, "card": 2},
    "cas_ambient_card1": {"agent": "llm", "mode": "ambient", "cas": "advisor", "control": {"profile": "g36"}, "ftest": True,
                          "sched_tool": True, "card": 1},
    "cas_ambient_no_language": {"agent": "llm", "mode": "ambient", "cas": "advisor", "control": {"profile": "g36"},
                                "ftest": True, "sched_tool": True, "card": 2, "occupant": False, "operator": False},
    "cas_ambient_no_fdd": {"agent": "llm", "mode": "ambient", "cas": "advisor", "control": {"profile": "g36"}, "ftest": True,
                           "sched_tool": True, "card": 2, "fdd": False},
    "cas_ambient_qwen": {"agent": "llm", "mode": "ambient", "cas": "advisor", "control": {"profile": "g36"}, "ftest": True,
                         "sched_tool": True, "card": 2, "llm": "qwen3.6-27b"},
    # the on-demand copilot on the second model (ambient versus on demand, replicated on Qwen3.6-27B)
    "cas_copilot_qwen": {"agent": "llm", "mode": "reactive", "cas": "copilot", "control": {"profile": "g36"}, "ftest": True,
                         "sched_tool": True, "card": 2, "llm": "qwen3.6-27b"},
    "reactive": {"agent": "llm", "mode": "reactive"},
    "ambient": {"agent": "llm", "mode": "ambient"},
    "polling": {"agent": "llm", "mode": "polling", "poll_hours": 2.0},
    "ambient_no_occupant": {"agent": "llm", "mode": "ambient", "occupant": False},
    "ambient_no_memory": {"agent": "llm", "mode": "ambient", "memory": False},
    "ambient_no_nbm": {"agent": "llm", "mode": "ambient", "nbm": False},
    "ambient_standard_tier": {"agent": "llm", "mode": "ambient", "tiers": ["standard"]},
    "ambient_qwen": {"agent": "llm", "mode": "ambient", "llm": "qwen3.6-27b"},
    "reactive_qwen": {"agent": "llm", "mode": "reactive", "llm": "qwen3.6-27b"},
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default=str(ROOT / "results/runs"))
    ap.add_argument("--days", type=int, default=None, help="truncate the episode (smoke tests)")
    ap.add_argument("--seed", type=int, default=None, help="override the scenario seed (occupancy, sensor noise, messages)")
    a = ap.parse_args()
    scn = load_scenario(a.scenario)
    if a.days:
        scn["end"] = (dt.date.fromisoformat(str(scn["start"])) + dt.timedelta(days=a.days - 1)).isoformat()
    if a.seed is not None:
        scn["seed"] = a.seed
    cfg = dict(CONFIGS[a.config], name=a.config)
    if cfg.get("fault_free"):
        scn["injections"], scn["operator_script"] = [], []
    out = Path(a.out) / scn["name"] / a.config
    r = run_episode(scn, cfg, out)
    print(json.dumps({k: r[k] for k in ("scenario", "kpi", "comfort", "raw_complaints", "agent", "n_events", "errors")}, default=str)[:3000])
    f = r["faults"]
    print({k: f[k] for k in f if k != "faults"})
    print(r["messages"])
