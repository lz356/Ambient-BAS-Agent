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
    a = ap.parse_args()
    scn = load_scenario(a.scenario)
    if a.days:
        scn["end"] = (dt.date.fromisoformat(str(scn["start"])) + dt.timedelta(days=a.days - 1)).isoformat()
    cfg = dict(CONFIGS[a.config], name=a.config)
    if cfg.get("fault_free"):
        scn["injections"], scn["operator_script"] = [], []
    out = Path(a.out) / scn["name"] / a.config
    r = run_episode(scn, cfg, out)
    print(json.dumps({k: r[k] for k in ("scenario", "kpi", "comfort", "raw_complaints", "agent", "n_events", "errors")}, default=str)[:3000])
    f = r["faults"]
    print({k: f[k] for k in f if k != "faults"})
    print(r["messages"])
