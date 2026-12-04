"""Lock-step episode runner: EmuBAS (EnergyPlus) + human streams + salience gate + agent + technician."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import time
import traceback
from collections import deque
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("ENERGYPLUS_DIR", str(ROOT / "tools/EnergyPlus-23-2-0"))
BUILDING = ROOT / "external/Virtual-BAS/buildings/large_office"

from virtualbas.core import Building, VirtualBAS  # noqa: E402

from .agents import LLMAgent, NoAI, RuleBased  # noqa: E402
from .conventional import ConventionalStack, FDDModel, FDD_PATH  # noqa: E402
from .ftest import TestBench  # noqa: E402
from .items import score_items  # noqa: E402
from .llm import LLM  # noqa: E402
from .metrics import Collector, fault_metrics, message_metrics  # noqa: E402
from .salience import NormalBehaviourModel, SalienceGate, features, monitored_points  # noqa: E402
from .streams import OccupantStream, OperatorStream  # noqa: E402
from .technician import Technician  # noqa: E402
from .tools import ToolContext  # noqa: E402

ALL_TIERS = ("standard", "advanced", "next_gen")
_BUILDING = None


def building() -> Building:
    global _BUILDING
    if _BUILDING is None:
        _BUILDING = Building(str(BUILDING))
    return _BUILDING


def load_scenario(path) -> dict:
    return yaml.safe_load(Path(path).read_text())


def train_nbm(scn: dict, tiers, cache_dir: Path, control: dict | None = None) -> NormalBehaviourModel:
    start = dt.datetime.fromisoformat(str(scn["start"]))
    prof = (control or {}).get("profile", "baseline")
    key = f"nbm_{start:%m%d}_{'-'.join(tiers)}.pkl" if prof == "baseline" else f"nbm_{start:%m%d}_{'-'.join(tiers)}_{prof}.pkl"
    path = cache_dir / key
    if path.exists():
        return NormalBehaviourModel.load(path)
    cache_dir.mkdir(parents=True, exist_ok=True)
    tr_start = max(start - dt.timedelta(days=21), dt.datetime(start.year, 1, 1))
    tr_end = start - dt.timedelta(days=1)
    pts = monitored_points(tiers)
    buf = {"X": [], "Y": [], "points": pts}
    oat = deque(maxlen=36)
    v = VirtualBAS(building(), scenario={"start": tr_start.date().isoformat(), "end": tr_end.date().isoformat(), "seed": 991,
                                         "realism": 1.0, "occupancy": {"stochastic": True}, "point_tiers": list(tiers),
                                         **({"control": dict(control)} if control else {})}, speed="max")

    def hook(vv, t):
        if vv.warmup:
            return
        NormalBehaviourModel.collect(vv, buf, oat)
    v.step_hooks.append(hook)
    v.run()
    X, Y = np.asarray(buf["X"], float), np.asarray(buf["Y"], float)
    m = NormalBehaviourModel(pts).fit(X, Y)
    m.save(path)
    return m


def make_agent(cfg: dict, tiers, transcript):
    kind = cfg["agent"]
    if kind == "no_ai":
        return NoAI()
    if kind == "rule_based":
        return RuleBased()
    if kind == "cas":
        from .nlu import NLU
        return ConventionalStack("full", FDDModel(FDD_PATH) if cfg.get("fdd", True) else None, NLU(),
                                 use_ft=cfg.get("ftest", True), standby=cfg.get("standby", True),
                                 complaint_offsets=cfg.get("complaint_offsets", True))
    cas = None
    if cfg.get("cas"):                       # "copilot" (CAS automates, LLM handles language) | "advisor" (LLM decides)
        cas = ConventionalStack(cfg["cas"], FDDModel(FDD_PATH) if cfg.get("fdd", True) else None, None,
                                use_ft=cfg.get("cas_ftest", cfg["cas"] == "copilot"))
    llm = LLM(cfg.get("llm", "glm-5.3-flash"), temperature=cfg.get("temperature", 0.2))
    return LLMAgent(cfg["mode"], llm, tiers, use_memory=cfg.get("memory", True), use_occupant=cfg.get("occupant", True),
                    use_events=cfg.get("events", True), poll_hours=cfg.get("poll_hours", 2.0), transcript=transcript,
                    cas=cas, ftest=cfg.get("ftest", False), sched_tool=cfg.get("sched_tool", False),
                    card_version=cfg.get("card", 1), use_operator=cfg.get("operator", True),
                    g36=(cfg.get("control") or {}).get("profile") == "g36")


def run_episode(scn: dict, cfg: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    tiers = tuple(cfg.get("tiers", ALL_TIERS))
    sc = {"start": str(scn["start"]), "end": str(scn["end"]), "seed": int(scn.get("seed", 1)), "realism": 1.0,
          "occupancy": {"stochastic": True}, "point_tiers": list(tiers), "injections": scn.get("injections", [])}
    if scn.get("random_faults"):
        sc["random_faults"] = scn["random_faults"]
    if cfg.get("control"):                      # e.g. {"profile": "g36"}: ASHRAE Guideline 36 sequences in the BAS
        sc["control"] = dict(cfg["control"])
    nbm = train_nbm(scn, tiers, ROOT / "results/nbm", cfg.get("control")) if (cfg.get("agent") != "no_ai" or cfg.get("force_nbm")) else None
    v = VirtualBAS(building(), scenario=sc, speed="max")
    hist = {p: deque(maxlen=288 * 3) for p in list(v.sensor_ids) + list(v.soft_ids)}
    gate = SalienceGate(nbm, tiers, use_nbm=cfg.get("nbm", True) and cfg.get("agent") != "rule_based")
    tech = Technician()
    log: list[dict] = []
    ctx = ToolContext(v, hist, gate, tech, tiers, log, use_memory=cfg.get("memory", True))
    ctx.bench, ctx.bench_done = TestBench(), {"cas": [], "ai": []}
    occ = OccupantStream(seed=int(scn.get("seed", 1)) * 13 + 5)
    op = OperatorStream(scn.get("operator_script", []) + scn.get("occupant_script", []), v.start_date)
    dr_w = []
    for inj in scn.get("injections", []):
        if inj["type"] == "demand_response":
            a = dt.datetime.fromisoformat(str(inj["start"]))
            dur = float(str(inj.get("duration", "3h")).rstrip("h"))
            dr_w.append((a, a + dt.timedelta(hours=dur)))
    col = Collector(dr_w)
    transcript = open(out_dir / "transcript.jsonl", "w")
    agent = make_agent(cfg, tiers, transcript)
    events_log, msgs_log, errors = [], [], []
    t_wall = time.time()

    def hook(vv, t):
        if vv.warmup:
            return
        try:
            for p, dq in hist.items():
                x = vv.pv.get(p) if p in vv.pv else vv.cmd.get(p)
                dq.append(x if x is not None else math.nan)
            if vv.truth:
                col.step(t, vv.truth, cmd=vv.cmd)
            msgs = occ.step(t, vv.truth, 300.0) + op.step(t) if vv.truth else op.step(t)
            evs = gate.step(t, vv.pv, vv.cmd, vv.alarms.active())
            for m in msgs:
                msgs_log.append({"id": m.id, "time": m.time.isoformat(), "channel": m.channel, "text": m.text,
                                 "truth_zone": m.truth_zone, "truth_kind": m.truth_kind})
            for e in evs:
                events_log.append(dict(e.brief(), time=e.time.isoformat(), data=e.data))
            for x in ctx.bench.step(vv):
                ctx.bench_done.setdefault(x.owner, []).append(x)
                ctx.test_log.append(x.result)
            tech.step(t, vv)
            agent.on_step(t, msgs, evs, ctx)
        except Exception:  # noqa: BLE001
            errors.append(traceback.format_exc())
            if len(errors) < 3:
                print(errors[-1])

    v.step_hooks.append(hook)
    res = v.run()
    transcript.close()
    if col._acc is not None:
        col.hourly.append(col._acc)
    end = v.end_date + dt.timedelta(days=1)
    inj_table = [i.to_dict() for i in v.inj.injections.values()]
    for m in msgs_log:
        mm = ctx.inbox.get(m["id"])
        if mm is not None:
            m["agent_zone"], m["agent_cat"] = getattr(mm, "agent_zone", None), getattr(mm, "agent_cat", None)
            m["reply"] = ctx.replied.get(m["id"])
    out = {
        "scenario": scn["name"], "config": cfg, "kpi": res["kpi"], "comfort": col.summary(),
        "zone_discomfort": col.zone_disc, "raw_complaints": occ.raw_complaints,
        "faults": fault_metrics(inj_table, tech.table(), end), "messages": message_metrics(ctx.inbox, log),
        "items": score_items(scn.get("items", []), log, ctx.operator_notes, tech.table(), inj_table, msgs_log, col.hourly, ctx.replied),
        "tests": ctx.test_log, "n_human_tasks": len(ctx.operator_notes),
        "agent": agent.stats(), "n_events": len(events_log), "guardrail_rejections": ctx.guardrail_rejections,
        "n_writes": sum(1 for a in log if a["tool"] in ("adjust_zone_setpoint", "write_setpoint") and a["source"] in ("ai", "rule")),
        "tech_visits": tech.visits(), "operator_notes": len(ctx.operator_notes),
        "sim_wall_s": round(time.time() - t_wall, 1), "errors": errors[:5], "engine_error": res.get("error"),
    }
    (out_dir / "result.json").write_text(json.dumps(out, indent=1, default=str))
    (out_dir / "actions.json").write_text(json.dumps(log, indent=1, default=str))
    (out_dir / "events.json").write_text(json.dumps(events_log, indent=1, default=str))
    (out_dir / "messages.json").write_text(json.dumps(msgs_log, indent=1, default=str))
    (out_dir / "work_orders.json").write_text(json.dumps(tech.table(), indent=1, default=str))
    (out_dir / "operator_notes.json").write_text(json.dumps(ctx.operator_notes, indent=1, default=str))
    (out_dir / "injections.json").write_text(json.dumps(inj_table, indent=1, default=str))
    (out_dir / "hourly.json").write_text(json.dumps(col.hourly, default=str))
    return out
