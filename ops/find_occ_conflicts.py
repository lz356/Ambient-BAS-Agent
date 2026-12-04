"""List finished runs in which the occupancy-override defect was triggered (fixed in ambientbas/tools.py on 2026-11-11):
an AI 'occupied' override created after, and overlapping, the AI's own 'unoccupied' override on the same AHU (the latter silently won).
With the fix, overlapping windows are truncated, so a run on the fixed code never shows an overlap.
    python ops/find_occ_conflicts.py [--move]   (--move: move affected runs to results/v2_superseded_occ/ and print rerun jobs)
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME2FILE = {"S1_summer": "s1_summer", "S2_summer": "s2_summer", "S3_spring": "s3_spring", "S4_winter": "s4_winter",
             "S5_fall": "s5_fall", "S6_heatwave": "s6_heatwave", "O1_summer_open": "o1_summer_open",
             "O2_winter_open": "o2_winter_open", "O3_spring_open": "o3_spring_open"}


def conflicts(run: Path) -> int:
    inj = json.loads((run / "injections.json").read_text())
    ai = [i for i in inj if i.get("source") == "ai" and i["type"] in ("schedule_error_off", "schedule_error_always_on")]
    on = [i for i in ai if i["type"] == "schedule_error_always_on"]
    off = [i for i in ai if i["type"] == "schedule_error_off"]
    return sum(1 for o in on if any(x["target"] == o["target"] and x["start"] < o["end"] and o["start"] < x["end"]
                                    and x["start"] < x["end"] and x.get("created", "") <= o.get("created", "") for x in off))


if __name__ == "__main__":
    move = "--move" in sys.argv
    for rj in sorted((ROOT / "results/v2").glob("seed*/*/*/result.json")):
        run = rj.parent
        n = conflicts(run)
        if not n:
            continue
        seed, scen, cfg = run.parts[-3], run.parts[-2], run.parts[-1]
        print(f"{seed[4:]} {NAME2FILE[scen]} {cfg} {n}")
        if move:
            dst = ROOT / "results/v2_superseded_occ" / seed / scen / cfg
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(run), str(dst))
