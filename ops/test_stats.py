"""Functional-test and dispatch provenance for the LLM operator in the closed world (used in the paper's mechanism text)."""
import glob, json, re, sys
from pathlib import Path

CLOSED = ["S1_summer", "S2_summer", "S3_spring", "S4_winter", "S5_fall", "S6_heatwave"]


def run_stats(d: Path):
    fdd = {}  # equipment -> first time of a classifier suggestion
    for l in open(d / "transcript.jsonl"):
        for m in re.finditer(r'\{\\?"time\\?": \\?"([\d\- :]+)\\?", \\?"source\\?": \\?"fdd\\?", \\?"equipment\\?": \\?"([^"\\]+)', l):
            t, eq = m.group(1).replace(" ", "T"), m.group(2)
            fdd[eq] = min(fdd.get(eq, t), t)
    acts = json.loads((d / "actions.json").read_text())
    tstart = [(a["time"], a["args"].get("equipment")) for a in acts if a["tool"] == "run_functional_test"]
    tests = json.loads((d / "result.json").read_text()).get("tests", [])
    wos = [w for w in json.loads((d / "work_orders.json").read_text()) if w.get("source") == "ai"]
    out = {"tests": len(tests), "tests_fdd": 0, "tests_fdd_pass": 0, "wo": len(wos), "wo_fdd": 0, "wo_test": 0, "wo_either": 0}
    for (t, eq), r in zip(tstart, tests):
        if eq in fdd and fdd[eq] <= t:
            out["tests_fdd"] += 1
            out["tests_fdd_pass"] += bool(r.get("passed"))
    for w in wos:
        eq, t = w["equipment"], w["created"]
        f = eq in fdd and fdd[eq] <= t
        x = any(e == eq and ts <= t for ts, e in tstart)
        out["wo_fdd"] += f; out["wo_test"] += x; out["wo_either"] += f or x
    return out


if __name__ == "__main__":
    cfg = sys.argv[1] if len(sys.argv) > 1 else "cas_ambient"
    tot = {}
    for d in sorted(glob.glob(f"results/v2/seed*/*/{cfg}")):
        if Path(d).parts[-2] not in CLOSED or not (Path(d) / "result.json").exists():
            continue
        for k, v in run_stats(Path(d)).items():
            tot[k] = tot.get(k, 0) + v
    print(json.dumps(tot))
