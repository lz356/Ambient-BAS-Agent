"""Repeat the main comparison over extra seeds: results/seeds/seed{k}/<scenario>/<config>/.

Seed k replaces each scenario's seed s by s + 1000*k (occupancy, sensor noise, occupant messages);
faults, events and manager requests stay the same. k = 0 is the original run in results/main.
python experiments/run_seeds.py --seeds 1 2 3 4 --configs no_ai rule_based reactive polling ambient
"""
import argparse
import subprocess
import sys
import threading
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from run import CONFIGS  # noqa: E402
from run_matrix import NAMES, SCN, backend  # noqa: E402


def worker(q, lock, log_dir):
    while True:
        with lock:
            if not q:
                return
            k, s, c, out = q.pop(0)
        if (Path(out) / NAMES[s] / c / "result.json").exists():
            continue
        base = int(yaml.safe_load((ROOT / f"scenarios/{s}.yaml").read_text())["seed"])
        t0 = time.time()
        with open(Path(log_dir) / f"seed{k}__{s}__{c}.log", "w") as log:
            p = subprocess.run([sys.executable, str(ROOT / "experiments/run.py"), "--scenario", str(ROOT / f"scenarios/{s}.yaml"),
                                "--config", c, "--out", out, "--seed", str(base + 1000 * k)], stdout=log, stderr=subprocess.STDOUT)
        print(f"[{time.strftime('%H:%M:%S')}] seed{k} {s} {c} rc={p.returncode} {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--scenarios", nargs="+", default=SCN)
    ap.add_argument("--out", default=str(ROOT / "results/seeds"))
    ap.add_argument("--glm", type=int, default=6)
    ap.add_argument("--ollama", type=int, default=1)
    ap.add_argument("--cpu", type=int, default=8)
    a = ap.parse_args()
    # seed-major order so that complete seeds become available early
    jobs = [(k, s, c, str(Path(a.out) / f"seed{k}")) for k in a.seeds for c in a.configs for s in a.scenarios]
    log_dir = ROOT / "logs/seeds"
    log_dir.mkdir(parents=True, exist_ok=True)
    threads = []
    for b, n in {"glm": a.glm, "ollama": a.ollama, "cpu": a.cpu}.items():
        q = [j for j in jobs if backend(j[2]) == b]
        lock = threading.Lock()
        for _ in range(min(n, len(q))):
            th = threading.Thread(target=worker, args=(q, lock, log_dir))
            th.start()
            threads.append(th)
    for th in threads:
        th.join()
    print("all done", flush=True)
