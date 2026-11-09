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


def load():
    rows = []
    for f in sorted(RES.glob("*/*/result.json")):
        r = json.loads(f.read_text())
        cfg = f.parent.name
        k, c, fa, m, a = r["kpi"], r["comfort"], r["faults"], r["messages"], r.get("agent", {})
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
            "faults": fa["faults"],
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
            "band_kh": dd.band_kh.sum(),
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
        })
    return pd.DataFrame(out)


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
                        ("complaints", 0), ("discomfort_kph", 1), ("elec_mwh", 1), ("cost_k", 1), ("guard_rej", 0), ("writes", 0)]:
            put(tag + "".join(w.capitalize() for w in col.replace("_pct", "").split("_")), r[col], nd)
    nf = df[df.config == "no_ai"].n_faults.sum()
    put("NFaults", nf, 0)
    put("NScen", df[df.config == "no_ai"].shape[0], 0)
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


def fig_kpis(agg):
    import matplotlib.pyplot as plt
    A = agg.set_index("config").reindex([c for c in MAIN if c in set(agg.config)])
    panels = [("hvac_save_pct", "HVAC electricity saving vs. BAS only (%)"), ("cost_save_pct", "Energy cost saving (%)"),
              ("discomfort_red_pct", "Thermal discomfort reduction (%)"), ("complaint_red_pct", "Complaint reduction (%)"),
              ("repair_rate", "Injected faults repaired (%)"), ("mean_ttd_h", "Mean time to dispatch (h)")]
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.4))
    for ax, (col, title) in zip(axs.flat, panels):
        vals = A[col].values
        cols = [COL[c] for c in A.index]
        ax.bar(range(len(A)), np.nan_to_num(vals), color=cols, width=0.68, edgecolor="white", linewidth=1.0)
        for i, v in enumerate(vals):
            if np.isfinite(v):
                ax.text(i, v + (0.02 * (np.nanmax(np.abs(vals)) or 1)) * (1 if v >= 0 else -4), f"{v:.0f}" if abs(v) >= 10 else f"{v:.1f}",
                        ha="center", va="bottom", fontsize=7, color="#0b0b0b")
        ax.axhline(0, color="#8a8984", lw=0.8)
        ax.set_xticks(range(len(A)))
        ax.set_xticklabels([LABEL[c].replace(" LLM", "\nLLM") for c in A.index], fontsize=6.8)
        ax.set_title(title, fontsize=8.2, loc="left")
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    save(fig, "fig_kpis")
    plt.close(fig)


def fig_compute(agg):
    import matplotlib.pyplot as plt
    A = agg.set_index("config")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.7))
    llm = [c for c in ["reactive", "polling", "ambient", "ambient_qwen", "reactive_qwen"] if c in A.index]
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


def fig_ablation(agg):
    import matplotlib.pyplot as plt
    A = agg.set_index("config")
    cfgs = [c for c in ["ambient", "ambient_no_occupant", "ambient_no_nbm", "ambient_standard_tier", "ambient_no_memory",
                        "ambient_high_reasoning", "ambient_qwen"] if c in A.index]
    if len(cfgs) < 2:
        return
    panels = [("discomfort_red_pct", "Discomfort reduction (%)"), ("repair_rate", "Faults repaired (%)"),
              ("hvac_save_pct", "HVAC elec. saving (%)"), ("false_wo", "False dispatches")]
    fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.6), sharey=True)
    for ax, (col, title) in zip(axs, panels):
        v = A.loc[cfgs, col].values
        ax.barh(range(len(cfgs)), np.nan_to_num(v), color=["#2a78d6"] + ["#9fc3ee"] * (len(cfgs) - 1), height=0.62,
                edgecolor="white")
        for i, x in enumerate(v):
            if np.isfinite(x):
                ax.text(x, i, f" {x:.0f}", va="center", fontsize=6.8)
        ax.set_title(title, fontsize=8, loc="left")
        ax.axvline(0, color="#8a8984", lw=0.8)
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(range(len(cfgs)))
    axs[0].set_yticklabels([LABEL[c] + f" (n={int(A.loc[c, 'n_scen'])})" for c in cfgs], fontsize=6.8)
    axs[0].invert_yaxis()
    fig.tight_layout()
    save(fig, "fig_ablation")
    plt.close(fig)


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
                ok = o["status"] == "repaired"
                axs[1].scatter(c, {"reactive": 1, "ambient": 0}[cfg], marker="v" if ok else "x", s=30 if ok else 20,
                               color=COL[cfg], zorder=3)
        else:
            tt = [dt.datetime.fromisoformat(m["time"]) for m in msgs if m["truth_kind"] in ("hot", "cold")]
            axs[1].scatter(tt, [2] * len(tt), marker="|", s=40, color="#52514e")
    axs[0].set_ylabel("Discomfort (person-h per h)")
    axs[0].legend(ncol=3, fontsize=7, loc="upper left")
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
    for c in ["ambient_no_occupant", "ambient_no_nbm", "ambient_standard_tier", "ambient_no_memory", "ambient_high_reasoning", "ambient_qwen"]:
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
    fig_kpis(agg)
    fig_compute(agg)
    fig_faults(df)
    fig_ablation(agg)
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
