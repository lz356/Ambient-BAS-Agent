"""Run the experiment matrix with per-backend worker pools; finished runs (result.json) are skipped.

python experiments/run_matrix.py --plan main      # see PLANS
"""
import argparse
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from run import CONFIGS  # noqa: E402

SCN = ["s1_summer", "s2_summer", "s3_spring", "s4_winter", "s5_fall", "s6_heatwave"]
NAMES = {"s1_summer": "S1_summer", "s2_summer": "S2_summer", "s3_spring": "S3_spring", "s4_winter": "S4_winter",
         "s5_fall": "S5_fall", "s6_heatwave": "S6_heatwave"}
PLANS = {
    "cheap": [(s, c) for c in ("no_ai", "rule_based", "fault_free") for s in SCN],
    "main": [(s, c) for c in ("ambient", "reactive") for s in SCN],
    "polling": [(s, "polling") for s in ("s1_summer", "s2_summer", "s6_heatwave")],
    "ablation": [(s, c) for c in ("ambient_no_occupant", "ambient_no_nbm") for s in ("s1_summer", "s2_summer", "s3_spring")]
                + [(s, c) for c in ("ambient_standard_tier", "ambient_no_memory") for s in ("s1_summer", "s6_heatwave")],
    "reasoning": [(s, "ambient_high_reasoning") for s in ("s1_summer",)],
    "polling2": [(s, "polling") for s in ("s3_spring", "s4_winter", "s5_fall")],
    "ablation2": [(s, c) for c in ("ambient_no_occupant", "ambient_no_nbm") for s in ("s4_winter", "s5_fall", "s6_heatwave")],
    "qwen": [(s, c) for c in ("ambient_qwen", "reactive_qwen") for s in SCN],
}


def backend(cfg):
    c = CONFIGS[cfg]
    if c.get("agent") != "llm":
        return "cpu"
    return "ollama" if "qwen" in c.get("llm", "") or "gemma" in c.get("llm", "") else "glm"


def worker(q, lock, out, log_dir):
    while True:
        with lock:
            if not q:
                return
            s, c = q.pop(0)
        res = Path(out) / NAMES[s] / c / "result.json"
        if res.exists():
            continue
        t0 = time.time()
        log = open(Path(log_dir) / f"{s}__{c}.log", "w")
        p = subprocess.run([sys.executable, str(ROOT / "experiments/run.py"), "--scenario", str(ROOT / f"scenarios/{s}.yaml"),
                            "--config", c, "--out", out], stdout=log, stderr=subprocess.STDOUT)
        print(f"[{time.strftime('%H:%M:%S')}] {s} {c} rc={p.returncode} {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", nargs="+", required=True)
    ap.add_argument("--out", default=str(ROOT / "results/main"))
    ap.add_argument("--glm", type=int, default=3)
    ap.add_argument("--ollama", type=int, default=1)
    ap.add_argument("--cpu", type=int, default=6)
    a = ap.parse_args()
    jobs = [j for p in a.plan for j in PLANS[p]]
    log_dir = ROOT / "logs/runs"
    log_dir.mkdir(parents=True, exist_ok=True)
    pools = {"glm": a.glm, "ollama": a.ollama, "cpu": a.cpu}
    threads = []
    for b, n in pools.items():
        q = [j for j in jobs if backend(j[1]) == b]
        lock = threading.Lock()
        for _ in range(min(n, len(q))):
            th = threading.Thread(target=worker, args=(q, lock, a.out, log_dir))
            th.start()
            threads.append(th)
    for th in threads:
        th.join()
    print("all done", flush=True)
