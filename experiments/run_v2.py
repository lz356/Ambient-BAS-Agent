"""Second experiment matrix: the conventional ambient stack (CAS) vs the LLM operator layered on it, in the closed
world (S1-S6) and the open world (O1-O3), over several seeds. Output: results/v2/seed{k}/<scenario>/<config>/.

Seed k replaces each scenario's seed s by s + 1000*k (occupancy, sensor noise, occupant messages); faults, events and
messages written into the scenario stay the same.

python experiments/run_v2.py --plan core          # see PLANS; jobs are run in the listed (priority) order
"""
import argparse
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from run import CONFIGS  # noqa: E402

CLOSED = ["s1_summer", "s2_summer", "s3_spring", "s4_winter", "s5_fall", "s6_heatwave"]
OPEN = ["o1_summer_open", "o2_winter_open", "o3_spring_open"]
CHEAP = ["no_ai_g36", "cas", "cas_no_ft"]


def jobs(scen, cfgs, seeds):
    return [(s, c, k) for k in seeds for s in scen for c in cfgs]


PLANS = {
    "cheap": jobs(OPEN + CLOSED, CHEAP, [0, 1, 2, 3, 4]),
    # main comparison, seeds first so that complete seeds become available early
    "core": jobs(OPEN, ["cas_ambient", "cas_copilot"], [0]) + jobs(CLOSED, ["cas_ambient", "cas_copilot"], [0])
            + jobs(OPEN, ["cas_ambient", "cas_copilot"], [1, 2]) + jobs(CLOSED, ["cas_ambient", "cas_copilot"], [1, 2]),
    "core45": jobs(OPEN + CLOSED, ["cas_ambient", "cas_copilot"], [3, 4]),
    # ablations of the operator (seed 0 first; language ablation also on seed 1)
    "ablation": jobs(OPEN, ["cas_ambient_no_language"], [0]) + jobs(CLOSED, ["cas_ambient_no_ft"], [0])
                + jobs(CLOSED, ["cas_ambient_card1"], [0]) + jobs(CLOSED, ["cas_ambient_no_fdd"], [0])
                + jobs(OPEN, ["cas_ambient_no_language"], [1]),
    "cas_variants": jobs(OPEN + CLOSED, ["cas_no_standby", "cas_no_complaint"], [0, 1, 2, 3, 4]),
    "qwen": jobs(OPEN + CLOSED, ["cas_ambient_qwen"], [0]),
    # second-model replication over seeds (open world first: it carries the main claim)
    "qwen12_open": jobs(OPEN, ["cas_ambient_qwen"], [1, 2]),
    "qwen12_closed": jobs(CLOSED, ["cas_ambient_qwen"], [1, 2]),
    # on-demand copilot on the second model, so that ambient versus on demand is compared on both models
    "qwen_copilot": jobs(OPEN, ["cas_copilot_qwen"], [0, 1, 2]) + jobs(CLOSED, ["cas_copilot_qwen"], [0, 1, 2]),
    # runs in which the occupancy-override defect was triggered (ops/find_occ_conflicts.py), rerun on the fixed tool
    "rerun_occ": [(l.split()[1], l.split()[2], int(l.split()[0])) for l in (ROOT / "ops/rerun_occ.txt").read_text().splitlines()
                  if l.strip()] if (ROOT / "ops/rerun_occ.txt").exists() else [],
}


def backend(cfg):
    c = CONFIGS[cfg]
    if c.get("agent") != "llm":
        return "cpu"
    return "ollama" if "qwen" in c.get("llm", "") else "glm"


def worker(q, lock, out_root, log_dir, env=None):
    while True:
        with lock:
            if not q:
                return
            s, c, k = q.pop(0)
        sc = yaml.safe_load((ROOT / f"scenarios/{s}.yaml").read_text())
        out = Path(out_root) / f"seed{k}"
        if (out / sc["name"] / c / "result.json").exists():
            continue
        t0 = time.time()
        with open(Path(log_dir) / f"seed{k}__{s}__{c}.log", "w") as log:
            p = subprocess.run([sys.executable, str(ROOT / "experiments/run.py"), "--scenario", str(ROOT / f"scenarios/{s}.yaml"),
                                "--config", c, "--out", str(out), "--seed", str(int(sc["seed"]) + 1000 * k)],
                               stdout=log, stderr=subprocess.STDOUT, env=env)
        print(f"[{time.strftime('%m-%d %H:%M:%S')}] seed{k} {s} {c} rc={p.returncode} {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", nargs="+", required=True)
    ap.add_argument("--out", default=str(ROOT / "results/v2"))
    ap.add_argument("--glm", type=int, default=6)
    ap.add_argument("--ollama", type=int, default=1)
    ap.add_argument("--cpu", type=int, default=12)
    ap.add_argument("--ollama-bases", default="", help="comma-separated OpenAI-compatible base URLs of Ollama instances; "
                    "one worker per URL (the qwen35 runner serves one request at a time), overrides --ollama")
    a = ap.parse_args()
    js = [j for p in a.plan for j in PLANS[p]]
    log_dir = ROOT / "logs/v2"
    log_dir.mkdir(parents=True, exist_ok=True)
    threads = []
    for b, n in {"glm": a.glm, "ollama": a.ollama, "cpu": a.cpu}.items():
        q = [j for j in js if backend(j[1]) == b]
        lock = threading.Lock()
        bases = [u for u in a.ollama_bases.split(",") if u] if b == "ollama" else []
        for i in range(min(len(bases) or n, len(q))):
            env = {**os.environ, "OLLAMA_BASE": bases[i]} if bases else None
            th = threading.Thread(target=worker, args=(q, lock, a.out, log_dir, env))
            th.start()
            threads.append(th)
    for th in threads:
        th.join()
    print("all done", flush=True)
