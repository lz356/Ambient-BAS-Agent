"""Aggregate results/main into tables, figures and LaTeX macros for the paper.

python experiments/analyze.py  ->  results/summary.csv, results/summary_by_scenario.csv, paper/figures/*.pdf|png,
                                   paper/results_macros.tex
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results/main"
FIG = ROOT / "paper/figures"
FIG.mkdir(parents=True, exist_ok=True)

SCEN = ["S1_summer", "S2_summer", "S3_spring", "S4_winter", "S5_fall", "S6_heatwave"]
MAIN = ["no_ai", "rule_based", "reactive", "polling", "ambient"]
LABEL = {"no_ai": "BAS only", "rule_based": "Rule-based", "reactive": "Reactive LLM", "polling": "Polling LLM",
         "ambient": "Ambient LLM", "fault_free": "Fault-free ref.",
         "ambient_no_occupant": "Ambient − occupant stream", "ambient_no_nbm": "Ambient − NBM detectors",
         "ambient_standard_tier": "Ambient, standard points", "ambient_no_memory": "Ambient − memory",
         "ambient_qwen": "Ambient (Qwen3.6-27B)", "reactive_qwen": "Reactive (Qwen3.6-27B)",
         "ambient_high_reasoning": "Ambient (high reasoning)"}
# categorical slots (validated reference palette, fixed order); baseline in neutral gray
COL = {"ambient": "#2a78d6", "reactive": "#eb6834", "polling": "#1baf7a", "rule_based": "#eda100", "no_ai": "#8a8984"}


ABL_ORDER = ["ambient_no_occupant", "ambient_no_nbm", "ambient_standard_tier", "ambient_no_memory", "ambient_high_reasoning",
             "ambient_qwen", "reactive_qwen"]


def load():
    rows = []
    for f in sorted(RES.glob("*/*/result.json")):
        r = json.loads(f.read_text())
        cfg = f.parent.name
        k, c, m, a = r["kpi"], r["comfort"], r["messages"], r.get("agent", {})
        # recompute fault metrics from the stored records with the current (strict) definition
        import datetime as _dt
        sys.path.insert(0, str(ROOT))
        from ambientbas.metrics import fault_metrics
        inj = json.loads((f.parent / "injections.json").read_text())
        wos = json.loads((f.parent / "work_orders.json").read_text())
        end = _dt.datetime.fromisoformat(max(i["start"] for i in inj)) + _dt.timedelta(days=8) if inj else _dt.datetime(2100, 1, 1)
        fa = fault_metrics(inj, wos, end)
        rows.append({
            "scenario": r["scenario"], "config": cfg,
            "elec_kwh": k["elec_kwh"], "gas_kwh": k["gas_kwh"], "hvac_kwh": k["hvac_elec_kwh"],
            "cost_usd": k["cost_usd"], "co2_kg": k["co2_kg"],
            "peak_kw": c["peak15_kw"], "dr_avg_kw": c["dr_avg_kw"],
            "discomfort_ph": c["discomfort_person_h"], "band_kh": c["band_violation_kh"], "mean_ppd": c["mean_ppd"],
            "complaints": r["raw_complaints"],
            "n_faults": fa["n_faults"], "detected": sum(1 for x in fa["faults"] if x["detected"]),
            "repaired": sum(1 for x in fa["faults"] if x["repaired"]),
            "cat_ok": sum(1 for x in fa["faults"] if x["category_ok"]),
            "ttd_sum": sum(x["ttd_h"] for x in fa["faults"] if x["detected"]),
            "n_wo": fa["n_work_orders"], "false_wo": fa["false_dispatches"], "visits": r.get("tech_visits", 0),
            "n_msgs": m["n_occupant_msgs"], "response_rate": m["response_rate"], "reply_min": m["median_reply_min"],
            "zone_acc": m["zone_accuracy"], "cat_acc": m["category_accuracy"],
            "invocations": a.get("invocations", 0), "llm_calls": a.get("calls", 0),
            "tokens_in": a.get("prompt_tokens", 0), "tokens_out": a.get("completion_tokens", 0),
            "llm_wall_s": a.get("llm_wall_s", 0.0), "n_writes": r.get("n_writes", 0),
            "guard_rej": r.get("guardrail_rejections", 0), "n_events": r.get("n_events", 0),
            "faults": fa["faults"], "triggers": a.get("triggers", {}),
        })
    return pd.DataFrame(rows)


def aggregate(df, configs):
    out = []
    base = df[df.config == "no_ai"].set_index("scenario")
    for cfg in configs:
        d = df[df.config == cfg]
        if d.empty:
            continue
        sc = [s for s in d.scenario if s in base.index]
        b = base.loc[sc]
        dd = d.set_index("scenario").loc[sc]
        nf = dd.n_faults.sum()
        out.append({
            "config": cfg, "label": LABEL.get(cfg, cfg), "n_scen": len(sc),
            "elec_mwh": dd.elec_kwh.sum() / 1000, "elec_save_pct": 100 * (1 - dd.elec_kwh.sum() / b.elec_kwh.sum()),
            "hvac_save_pct": 100 * (1 - dd.hvac_kwh.sum() / b.hvac_kwh.sum()),
            "gas_save_pct": 100 * (1 - dd.gas_kwh.sum() / b.gas_kwh.sum()),
            "cost_k": dd.cost_usd.sum() / 1000, "cost_save_pct": 100 * (1 - dd.cost_usd.sum() / b.cost_usd.sum()),
            "co2_t": dd.co2_kg.sum() / 1000, "co2_save_pct": 100 * (1 - dd.co2_kg.sum() / b.co2_kg.sum()),
            "discomfort_kph": dd.discomfort_ph.sum() / 1000,
            "discomfort_red_pct": 100 * (1 - dd.discomfort_ph.sum() / b.discomfort_ph.sum()),
            "complaints": dd.complaints.sum(), "complaint_red_pct": 100 * (1 - dd.complaints.sum() / b.complaints.sum()),
            "band_kh": dd.band_kh.sum(), "band_red_pct": 100 * (1 - dd.band_kh.sum() / b.band_kh.sum()),
            "det_rate": 100 * dd.detected.sum() / nf if nf else math.nan,
            "repair_rate": 100 * dd.repaired.sum() / nf if nf else math.nan,
            "diag_acc": 100 * dd.cat_ok.sum() / dd.detected.sum() if dd.detected.sum() else math.nan,
            "mean_ttd_h": dd.ttd_sum.sum() / dd.detected.sum() if dd.detected.sum() else math.nan,
            "n_wo": dd.n_wo.sum(), "false_wo": dd.false_wo.sum(),
            "wo_precision": 100 * (1 - dd.false_wo.sum() / dd.n_wo.sum()) if dd.n_wo.sum() else math.nan,
            "response_rate": 100 * np.nanmean(dd.response_rate) if dd.n_msgs.sum() else math.nan,
            "reply_min": np.nanmedian(dd.reply_min),
            "zone_acc": 100 * np.nanmean(dd.zone_acc), "cat_acc": 100 * np.nanmean(dd.cat_acc),
            "inv_per_day": dd.invocations.sum() / (7 * len(sc)), "calls_per_day": dd.llm_calls.sum() / (7 * len(sc)),
            "ktok_per_day": (dd.tokens_in.sum() + dd.tokens_out.sum()) / 1000 / (7 * len(sc)),
            "llm_min_per_day": dd.llm_wall_s.sum() / 60 / (7 * len(sc)),
            "writes": dd.n_writes.sum(), "guard_rej": dd.guard_rej.sum(),
            "dr_shed_kw": np.nanmean([b.loc[s_, "dr_avg_kw"] - dd.loc[s_, "dr_avg_kw"] for s_ in sc
                                      if np.isfinite(b.loc[s_, "dr_avg_kw"])]) if any(np.isfinite(b.dr_avg_kw)) else math.nan,
            "visits": dd.visits.sum(), "events_per_day": dd.n_events.sum() / (7 * len(sc)),
            "trig_message": sum(t.get("message", 0) for t in dd.triggers), "trig_event": sum(t.get("event", 0) for t in dd.triggers),
            "trig_heartbeat": sum(t.get("heartbeat", 0) for t in dd.triggers), "trig_followup": sum(t.get("followup", 0) for t in dd.triggers),
            "trig_poll": sum(t.get("poll", 0) for t in dd.triggers),
        })
    return pd.DataFrame(out)


def per_scenario_table(df):
    """Markdown table for the paper: per scenario and paradigm - faults repaired, false dispatches, HVAC saving, discomfort."""
    base = df[df.config == "no_ai"].set_index("scenario")
    lines = ["| Scenario | Paradigm | Repaired / faults | False dispatches | HVAC elec. saving (%) | Discomfort reduction (%) | Band violation (K·h) | Complaints |",
             "|---|---|---|---|---|---|---|---|"]
    for s in SCEN:
        if s not in base.index:
            continue
        for cfg in MAIN:
            d = df[(df.config == cfg) & (df.scenario == s)]
            if d.empty:
                continue
            r = d.iloc[0]
            b = base.loc[s]
            lines.append(f"| {s.split('_')[0] if cfg != MAIN[0] else s.replace('_', ' ')} | {LABEL[cfg]} | {r.repaired} / {r.n_faults} | {r.false_wo} | "
                         f"{100*(1-r.hvac_kwh/b.hvac_kwh):.1f} | {100*(1-r.discomfort_ph/b.discomfort_ph):.1f} | {r.band_kh:.0f} | {r.complaints} |")
    (ROOT / "paper/table_scenarios.md").write_text("\n".join(lines) + "\n")


def fmt(x, nd=1):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "--"
    return f"{x:,.{nd}f}".replace(",", "{,}")


def macros(agg, df):
    lines = []
    A = agg.set_index("config")

    def put(name, val, nd=1):
        lines.append(f"\\newcommand{{\\{name}}}{{{fmt(val, nd)}}}")
    for cfg, tag in [("ambient", "Amb"), ("reactive", "Rea"), ("polling", "Pol"), ("rule_based", "Rule"), ("no_ai", "Base")]:
        if cfg not in A.index:
            continue
        r = A.loc[cfg]
        for col, nd in [("elec_save_pct", 1), ("hvac_save_pct", 1), ("cost_save_pct", 1), ("co2_save_pct", 1), ("discomfort_red_pct", 1),
                        ("complaint_red_pct", 1), ("det_rate", 0), ("repair_rate", 0), ("diag_acc", 0), ("mean_ttd_h", 1),
                        ("false_wo", 0), ("n_wo", 0), ("wo_precision", 0), ("inv_per_day", 1), ("calls_per_day", 1),
                        ("ktok_per_day", 0), ("llm_min_per_day", 1), ("zone_acc", 0), ("cat_acc", 0), ("reply_min", 0),
                        ("complaints", 0), ("discomfort_kph", 1), ("elec_mwh", 1), ("cost_k", 1), ("guard_rej", 0), ("writes", 0),
                        ("dr_shed_kw", 0), ("visits", 0), ("events_per_day", 1), ("gas_save_pct", 1), ("n_scen", 0),
                        ("band_red_pct", 0), ("band_kh", 0), ("trig_message", 0), ("trig_event", 0), ("trig_heartbeat", 0),
                        ("trig_followup", 0), ("trig_poll", 0), ("co2_t", 1)]:
            put(tag + "".join(w.capitalize() for w in col.replace("_pct", "").split("_")), r[col], nd)
    nf = df[df.config == "no_ai"].n_faults.sum()
    put("NFaults", nf, 0)
    put("NScen", df[df.config == "no_ai"].shape[0], 0)
    # S3 artefact: the faulted building is more comfortable (PMV) than the fault-free one
    for s_ in ["S3_spring"]:
        ff = df[(df.config == "fault_free") & (df.scenario == s_)]
        bb = df[(df.config == "no_ai") & (df.scenario == s_)]
        if len(ff) and len(bb):
            put("SThreeFaultFreeDiscPct", 100 * (ff.discomfort_ph.iloc[0] / bb.discomfort_ph.iloc[0] - 1), 0)
    (ROOT / "paper/results_macros.tex").write_text("\n".join(lines) + "\n")


# ------------------------------------------------------------------------------------------------- figures
def style():
    import matplotlib as mpl
    mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#8a8984", "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e",
                         "ytick.color": "#52514e", "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6,
                         "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300, "figure.dpi": 150})


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")


def matched_ttd(df, a="ambient", b="rule_based"):
    """Mean time to dispatch over faults dispatched by both paradigms, and counts of faults only one of them found."""
    da, db = df[df.config == a].set_index("scenario"), df[df.config == b].set_index("scenario")
    both, only_a, only_b = [], 0, 0
    for s in set(da.index) & set(db.index):
        fa = {(f["type"], f["target"]): f for f in da.loc[s, "faults"]}
        for k, f2 in {(f["type"], f["target"]): f for f in db.loc[s, "faults"]}.items():
            f1 = fa.get(k)
            if f1 and f1["detected"] and f2["detected"]:
                both.append((f1["ttd_h"], f2["ttd_h"]))
            elif f1 and f1["detected"]:
                only_a += 1
            elif f2["detected"]:
                only_b += 1
    return {"n_both": len(both), "ttd_a": float(np.mean([x for x, _ in both])) if both else math.nan,
            "ttd_b": float(np.mean([y for _, y in both])) if both else math.nan, "only_a": only_a, "only_b": only_b}


def fig_kpis(agg):
    import matplotlib.pyplot as plt
    full = agg["n_scen"].max()
    A = agg.set_index("config").reindex([c for c in MAIN if c in set(agg[agg.n_scen == full].config)])
    panels = [("hvac_save_pct", "HVAC electricity saving (%)"), ("band_red_pct", "Band-violation reduction (%)"),
              ("discomfort_red_pct", "Discomfort reduction (%)"), ("complaint_red_pct", "Complaint reduction (%)"),
              ("repair_rate", "Injected faults repaired (%)"), ("false_wo", "False dispatches (no fault found)")]
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.4))
    for ax, (col, title) in zip(axs.flat, panels):
        vals = A[col].values
        cols = [COL[c] for c in A.index]
        ax.bar(range(len(A)), np.nan_to_num(vals), color=cols, width=0.68, edgecolor="white", linewidth=1.0)
        for i, v in enumerate(vals):
            if np.isfinite(v):
                pad = 0.03 * (np.nanmax(np.abs(vals)) or 1)
                ax.text(i, v + pad if v >= 0 else v - pad, f"{v:.0f}" if abs(v) >= 10 else f"{v:.1f}",
                        ha="center", va="bottom" if v >= 0 else "top", fontsize=7, color="#0b0b0b")
        lo, hi = np.nanmin(np.append(vals, 0)), np.nanmax(np.append(vals, 0))
        ax.set_ylim(lo - 0.14 * (hi - lo) if lo < 0 else 0, hi + 0.14 * (hi - lo))
        ax.axhline(0, color="#8a8984", lw=0.8)
        ax.set_xticks(range(len(A)))
        short = {"no_ai": "BAS\nonly", "rule_based": "Rule-\nbased", "reactive": "Reactive\nLLM", "polling": "Polling\nLLM",
                 "ambient": "Ambient\nLLM"}
        ax.set_xticklabels([short.get(c, LABEL[c]) for c in A.index], fontsize=6.6)
        ax.set_title(title, fontsize=8.2, loc="left")
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    save(fig, "fig_kpis")
    plt.close(fig)


def fig_compute(agg):
    import matplotlib.pyplot as plt
    A = agg.set_index("config")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.7))
    full = A["n_scen"].max()
    llm = [c for c in ["reactive", "polling", "ambient", "ambient_qwen", "reactive_qwen"] if c in A.index and A.loc[c, "n_scen"] == full]
    ax = axs[0]
    for c in llm:
        base = c.split("_")[0]
        mk = "o" if "qwen" not in c else "s"
        ax.scatter(A.loc[c, "ktok_per_day"], A.loc[c, "discomfort_red_pct"], s=46, color=COL.get(base, "#6250d6"), marker=mk,
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.annotate(LABEL[c], (A.loc[c, "ktok_per_day"], A.loc[c, "discomfort_red_pct"]), xytext=(5, 3),
                    textcoords="offset points", fontsize=6.8, color="#52514e")
    ax.set_xlabel("LLM tokens per building-day (thousands)")
    ax.set_ylabel("Discomfort reduction (%)")
    ax.set_title("Benefit vs. inference cost", loc="left", fontsize=8.5)
    ax = axs[1]
    for c in llm:
        base = c.split("_")[0]
        mk = "o" if "qwen" not in c else "s"
        ax.scatter(A.loc[c, "inv_per_day"], A.loc[c, "repair_rate"], s=46, color=COL.get(base, "#6250d6"), marker=mk,
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.annotate(LABEL[c], (A.loc[c, "inv_per_day"], A.loc[c, "repair_rate"]), xytext=(5, 3), textcoords="offset points",
                    fontsize=6.8, color="#52514e")
    ax.set_xlabel("Agent wake-ups per day")
    ax.set_ylabel("Faults repaired (%)")
    ax.set_title("Fault outcome vs. wake-ups", loc="left", fontsize=8.5)
    fig.tight_layout()
    save(fig, "fig_compute")
    plt.close(fig)


def fig_faults(df):
    """Dot plot: hours from fault onset to work order, per fault and paradigm (x = not dispatched)."""
    import matplotlib.pyplot as plt
    cfgs = [c for c in ["rule_based", "reactive", "polling", "ambient"] if c in set(df.config)]
    base = df[df.config == "no_ai"]
    faults = [(r.scenario, f["type"], f["target"]) for _, r in base.iterrows() for f in r.faults]
    if not faults:
        return
    fig, ax = plt.subplots(figsize=(7.2, 0.26 * len(faults) + 0.9))
    for j, cfg in enumerate(cfgs):
        d = df[df.config == cfg].set_index("scenario")
        for i, (s, ty, tg) in enumerate(faults):
            if s not in d.index:
                continue
            fr = next((f for f in d.loc[s, "faults"] if f["type"] == ty and f["target"] == tg), None)
            y = i + (j - (len(cfgs) - 1) / 2) * 0.17
            if fr and fr["detected"]:
                ax.scatter(min(fr["ttd_h"], 160), y, s=22, color=COL[cfg], edgecolor="white", linewidth=0.8, zorder=3,
                           marker="o" if fr["category_ok"] else "D")
            else:
                ax.scatter(168, y, s=18, color=COL[cfg], marker="x", linewidth=1.0, zorder=3)
    ax.set_yticks(range(len(faults)))
    ax.set_yticklabels([f"{s.split('_')[0]} {ty.replace('_', ' ')} ({tg.split('/')[0]})" for s, ty, tg in faults], fontsize=6.5)
    ax.invert_yaxis()
    ax.set_xlim(-3, 175)
    ax.set_xticks([0, 24, 48, 72, 96, 120, 144, 168])
    ax.set_xticklabels(["0", "24", "48", "72", "96", "120", "144", "never"])
    ax.set_xlabel("Hours from fault onset to first work order on the faulty equipment (◆ = wrong category)")
    for cfg in cfgs:
        ax.scatter([], [], color=COL[cfg], s=22, label=LABEL[cfg])
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "fig_faults")
    plt.close(fig)


def fig_ablation(ab):
    """Paired differences (variant minus full ambient agent) on the scenarios each variant was run on."""
    import matplotlib.pyplot as plt
    if ab is None or ab.empty:
        return
    rows = []
    for c in ABL_ORDER:
        if c not in set(ab.config):
            continue
        b = ab[ab.config == c].iloc[0]
        a = ab[(ab.config == "ambient") & (ab.subset == b["subset"])].iloc[0]
        rows.append((c, b["subset"], {k: b[k] - a[k] for k in ["discomfort_red_pct", "repair_rate", "hvac_save_pct", "false_wo", "ktok_per_day"]}))
    if not rows:
        return
    panels = [("discomfort_red_pct", "Discomfort red. (pp)"), ("repair_rate", "Repaired (pp)"),
              ("hvac_save_pct", "HVAC saving (pp)"), ("false_wo", "False dispatches")]
    fig, axs = plt.subplots(1, 4, figsize=(7.2, 0.5 + 0.34 * len(rows) + 0.6), sharey=True)
    for ax, (col, title) in zip(axs, panels):
        v = np.array([r[2][col] for r in rows], dtype=float)
        ax.barh(range(len(rows)), np.nan_to_num(v), color=["#2a78d6" if x >= 0 else "#eb6834" for x in v] if col != "false_wo"
                else ["#eb6834" if x > 0 else "#2a78d6" for x in v], height=0.6, edgecolor="white")
        span = max(np.nanmax(np.abs(v)), 1.0)
        for i, x in enumerate(v):
            if np.isfinite(x):
                ax.text(x + (0.04 * span if x >= 0 else -0.04 * span), i, f"{x:+.0f}" if abs(x) >= 1 or x == 0 else f"{x:+.1f}",
                        va="center", ha="left" if x >= 0 else "right", fontsize=6.6)
        ax.set_xlim(-1.45 * span, 1.45 * span)
        ax.set_title(title, fontsize=7.6, loc="left")
        ax.axvline(0, color="#8a8984", lw=0.8)
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(range(len(rows)))
    short = {"ambient_no_occupant": "No occupant stream", "ambient_no_nbm": "No NBM detectors", "ambient_standard_tier": "Standard points only",
             "ambient_no_memory": "No memory", "ambient_high_reasoning": "High reasoning effort", "ambient_qwen": "Qwen3.6-27B model",
             "reactive_qwen": "Reactive, Qwen3.6-27B"}
    axs[0].set_yticklabels([f"{short.get(c, c)} ({'all' if sub.count(',') == 5 else sub.replace(',', ', ')})" for c, sub, _ in rows], fontsize=6.6)
    axs[0].invert_yaxis()
    fig.tight_layout()
    save(fig, "fig_ablation")
    plt.close(fig)


def overall_table(agg):
    A = agg.set_index("config")
    cfgs = [c for c in MAIN if c in A.index]
    rows = [("Scenarios evaluated", "n_scen", 0), ("Electricity, building (MWh)", "elec_mwh", 1), ("HVAC electricity saving (%)", "hvac_save_pct", 1),
            ("Gas saving (%)", "gas_save_pct", 1), ("Energy cost saving (%)", "cost_save_pct", 1), ("CO~2~ saving (%)", "co2_save_pct", 1),
            ("Discomfort, PMV beyond ±0.5 (k person-h)", "discomfort_kph", 1), ("Discomfort reduction (%)", "discomfort_red_pct", 1),
            ("Band violation, 20.5–24.5 °C (K·h)", "band_kh", 0), ("Band violation reduction (%)", "band_red_pct", 0),
            ("Complaints generated", "complaints", 0), ("Faults dispatched (%)", "det_rate", 0), ("Faults repaired (%)", "repair_rate", 0),
            ("Diagnosis accuracy (%)", "diag_acc", 0), ("Work orders / no fault found", None, 0), ("Zone localisation (%)", "zone_acc", 0),
            ("Mean DR shed (kW)", "dr_shed_kw", 0), ("Wake-ups per day", "inv_per_day", 1), ("LLM tokens per day (k)", "ktok_per_day", 0),
            ("LLM time per day (min)", "llm_min_per_day", 1)]
    lines = ["| Metric | " + " | ".join(LABEL[c] for c in cfgs) + " |", "|---" * (len(cfgs) + 1) + "|"]
    for name, col, nd in rows:
        if col is None:
            vals = [f"{int(A.loc[c, 'n_wo'])} / {int(A.loc[c, 'false_wo'])}" if c != "no_ai" else "--" for c in cfgs]
        else:
            vals = []
            for c in cfgs:
                v = A.loc[c, col]
                if c == "no_ai" and col in ("diag_acc", "zone_acc", "inv_per_day", "ktok_per_day", "llm_min_per_day", "dr_shed_kw",
                                            "det_rate", "repair_rate") or (c == "rule_based" and col in ("inv_per_day", "ktok_per_day", "llm_min_per_day")):
                    vals.append("--")
                else:
                    vals.append(fmt(v, nd).replace("{,}", ","))
        lines.append(f"| {name} | " + " | ".join(vals) + " |")
    (ROOT / "paper/table_overall.md").write_text("\n".join(lines) + "\n")


def ablation_table(ab):
    """One row per variant: value on its scenarios and, in brackets, the change against the full ambient agent on the same scenarios."""
    if ab is None or ab.empty:
        return
    cols = [("discomfort_red_pct", 1), ("repair_rate", 0), ("diag_acc", 0), ("false_wo", 0), ("hvac_save_pct", 1),
            ("inv_per_day", 1), ("ktok_per_day", 0)]
    lines = ["| Variant | Scenarios | Discomfort red. (%) | Faults repaired (%) | Diagnosis acc. (%) | False dispatches | HVAC elec. saving (%) | Wake-ups / day | k tokens / day |",
             "|---|---|---|---|---|---|---|---|---|"]
    for c in ABL_ORDER:
        if c not in set(ab.config):
            continue
        b = ab[ab.config == c].iloc[0]
        a = ab[(ab.config == "ambient") & (ab.subset == b["subset"])].iloc[0]
        cells = []
        for col, nd in cols:
            v, d = b[col], b[col] - a[col]
            cells.append("--" if not np.isfinite(v) else f"{v:.{nd}f} ({d:+.{nd}f})")
        sub = b["subset"].replace(",", ", ") if b["n_scen"] < 6 else "all"
        lines.append(f"| {LABEL[c]} | {sub} | " + " | ".join(cells) + " |")
    (ROOT / "paper/table_ablation.md").write_text("\n".join(lines) + "\n")


def fig_episode(scn="S1_summer", zone="ZN-Core_mid"):
    """Time series of one episode: true vs observed zone temperature, complaints, agent actions."""
    import datetime as dt
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 3.6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    for cfg in ["no_ai", "reactive", "ambient"]:
        d = RES / scn / cfg
        if not (d / "hourly.json").exists():
            continue
        msgs = json.loads((d / "messages.json").read_text())
        wo = json.loads((d / "work_orders.json").read_text())
        acts = json.loads((d / "actions.json").read_text())
        h = json.loads((d / "hourly.json").read_text())
        t = [dt.datetime.fromisoformat(x["t"]) for x in h]
        dp = np.diff([0] + [x["disc_ph"] for x in h])
        axs[0].plot(t, dp, color=COL[cfg], lw=1.4, label=LABEL[cfg])
        if cfg != "no_ai":
            for o in wo:
                c = dt.datetime.fromisoformat(o["created"])
                st = o["status"]
                y = {"reactive": 1, "ambient": 0}[cfg]
                if st == "repaired":
                    axs[1].scatter(c, y, marker="v", s=34, color=COL[cfg], zorder=3)
                elif st == "no_fault_found":
                    axs[1].scatter(c, y, marker="x", s=22, color=COL[cfg], zorder=3)
                else:
                    axs[1].scatter(c, y, marker="o", s=26, facecolor="white", edgecolor=COL[cfg], linewidth=1.2, zorder=3)
        else:
            tt = [dt.datetime.fromisoformat(m["time"]) for m in msgs if m["truth_kind"] in ("hot", "cold")]
            axs[1].scatter(tt, [2] * len(tt), marker="|", s=40, color="#52514e")
    axs[0].set_ylabel("Discomfort (person-h per h)")
    axs[0].legend(ncol=3, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False)
    for mk, lab, kw in [("v", "repaired", {"color": "#52514e"}), ("x", "no fault found", {"color": "#52514e"}),
                        ("o", "open at end of week", {"facecolor": "white", "edgecolor": "#52514e"})]:
        axs[1].scatter([], [], marker=mk, s=24, label=lab, **kw)
    axs[1].legend(ncol=3, fontsize=6.6, loc="lower center", bbox_to_anchor=(0.5, -0.62), frameon=False)
    axs[1].set_yticks([0, 1, 2])
    axs[1].set_yticklabels(["Ambient: work orders", "Reactive: work orders", "Occupant messages"], fontsize=7)
    axs[1].set_ylim(-0.6, 2.6)
    axs[1].grid(axis="y", visible=False)
    import matplotlib.dates as mdates
    axs[1].xaxis.set_major_formatter(mdates.DateFormatter("%a"))
    fig.tight_layout()
    save(fig, f"fig_episode_{scn}")
    plt.close(fig)


def main():
    style()
    df = load()
    if df.empty:
        sys.exit("no results")
    allc = list(dict.fromkeys(MAIN + list(df.config.unique())))
    agg = aggregate(df, [c for c in allc if c != "fault_free"])
    df.drop(columns=["faults"]).to_csv(ROOT / "results/summary_by_scenario.csv", index=False)
    agg.to_csv(ROOT / "results/summary.csv", index=False)
    # ablations are compared on the scenarios they were run on
    abl = []
    for c in ABL_ORDER:
        sc = set(df[df.config == c].scenario)
        if sc:
            sub = df[df.scenario.isin(sc)]
            a2 = aggregate(sub, ["ambient", c])
            a2["subset"] = ",".join(sorted(s.split("_")[0] for s in sc))
            abl.append(a2)
    if abl:
        ab = pd.concat(abl)
        ab.to_csv(ROOT / "results/ablation_pairs.csv", index=False)
    macros(agg, df)
    per_scenario_table(df)
    extra = []
    for other, tag in [("rule_based", "Rule"), ("reactive", "Rea"), ("polling", "Pol")]:
        if other in set(df.config):
            m = matched_ttd(df, "ambient", other)
            print("matched TTD ambient vs", other, m)
            extra += [f"\\newcommand{{\\MatchN{tag}}}{{{m['n_both']}}}", f"\\newcommand{{\\MatchTtdAmb{tag}}}{{{fmt(m['ttd_a'])}}}",
                      f"\\newcommand{{\\MatchTtd{tag}}}{{{fmt(m['ttd_b'])}}}", f"\\newcommand{{\\OnlyAmbVs{tag}}}{{{m['only_a']}}}",
                      f"\\newcommand{{\\Only{tag}VsAmb}}{{{m['only_b']}}}"]
    with open(ROOT / "paper/results_macros.tex", "a") as fh:
        fh.write("\n".join(extra) + "\n")
    fig_kpis(agg)
    fig_compute(agg)
    fig_faults(df)
    fig_ablation(ab if abl else None)
    ablation_table(ab if abl else None)
    overall_table(agg)
    for s in SCEN:
        fig_episode(s)
    pd.set_option("display.width", 250)
    cols = ["label", "n_scen", "elec_save_pct", "hvac_save_pct", "cost_save_pct", "discomfort_red_pct", "complaint_red_pct", "det_rate",
            "repair_rate", "diag_acc", "mean_ttd_h", "n_wo", "false_wo", "zone_acc", "reply_min", "inv_per_day", "ktok_per_day", "llm_min_per_day"]
    print(agg[cols].round(1).to_string(index=False))
    if abl:
        print(ab[["subset"] + cols].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
