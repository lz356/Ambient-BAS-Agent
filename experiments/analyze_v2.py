"""Analysis of the second matrix (results/v2) and of the seed repeats of the first matrix (results/main + results/seeds).

Outputs: results/v2_runs.csv, results/v2_items.csv, paper tables (paper/tab_*.md), figures (paper/figures/fig_v2_*.png/pdf)
and text macros (paper/macros_v2.json) used by paper/build.py.
python experiments/analyze_v2.py
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "paper/figures"
PAPER = ROOT / "paper"
RNG = np.random.default_rng(7)
CLOSED = ["S1_summer", "S2_summer", "S3_spring", "S4_winter", "S5_fall", "S6_heatwave"]
OPEN = ["O1_summer_open", "O2_winter_open", "O3_spring_open"]
V2_CFG = ["no_ai_g36", "cas_no_ft", "cas", "cas_copilot", "cas_ambient"]
LABEL = {"no_ai_g36": "BAS only", "cas_no_ft": "Automation, no tests", "cas": "Conventional automation",
         "cas_copilot": "On demand LLM", "cas_ambient": "Ambient LLM",
         "cas_copilot_qwen": "On demand LLM (Qwen)",
         "cas_ambient_no_ft": "no functional tests", "cas_ambient_card1": "no site knowledge",
         "cas_ambient_no_language": "no language input", "cas_ambient_no_fdd": "no fault classifier",
         "cas_ambient_qwen": "Ambient LLM (Qwen)",
         "no_ai": "BAS only", "rule_based": "Rules", "reactive": "On demand LLM", "polling": "LLM on a 2 h clock",
         "ambient": "Ambient LLM", "ambient_qwen": "Ambient (Qwen)", "reactive_qwen": "Reactive (Qwen)"}
MACROS: dict[str, str] = {}
SHORT = {"no_ai_g36": "BAS\nonly", "cas_no_ft": "Automation,\nno tests", "cas": "Conv.\nautomation", "cas_copilot": "On demand\nLLM",
         "cas_ambient": "Ambient\nLLM", "cas_ambient_qwen": "Ambient\n(Qwen)", "cas_copilot_qwen": "On demand\n(Qwen)",
         "rule_based": "Rules", "reactive": "On demand\nLLM", "polling": "LLM on\n2 h clock", "ambient": "Ambient\nLLM"}
# Items whose decisive moment comes without a message: a fault or alarm that develops in the data, including one that a
# message announced days earlier (U2-2 contractor warning, U3-3 painting). All other items can be settled when the
# message that carries them is read. Classification made after the runs, from the scenario scripts (not pre-registered).
NO_MESSAGE = {"O1-6", "O1-7", "O2-2", "O2-7", "O3-2", "O3-3"}


def source(item: str) -> str:
    return "nomsg" if item.split()[0] in NO_MESSAGE else "msg"


def disp(text: str) -> str:
    """Scenario and item identifiers as printed in the paper: routine weeks A1-A6 (files s1-s6), weeks with
    unanticipated situations U1-U3 (files o1-o3)."""
    import re
    text = re.sub(r"\bO([123])-(\d)", r"U\1.\2", text)
    text = re.sub(r"\bO([123])\b", r"U\1", text)
    for old, new in (("after-hours request", "weekend cooling request"), ("rotten-egg smell", "smell of rotten eggs"),
                     ("supply-air", "supply air"), ("outdoor-air", "outdoor air"), ("spoofed shutdown request", "false shutdown request"),
                     ("closure not in calendar", "holiday not in calendar"), ("DR with advance notice", "DR announced a day ahead"),
                     ("overreaching request", "request for 19 degrees"), ("BAS-only", "BAS only")):
        text = text.replace(old, new)
    return re.sub(r"\bS([1-6])\b", r"A\1", text)
import sys  # noqa: E402
import yaml  # noqa: E402
sys.path.insert(0, str(ROOT))
from ambientbas.items import rescore_run  # noqa: E402
SCN = {}
for _f in (ROOT / "scenarios").glob("o*_open.yaml"):
    _d = yaml.safe_load(_f.read_text())
    SCN[_d["name"]] = _d


def load_runs(root: Path, seed_dirs: dict[int, Path]) -> pd.DataFrame:
    rows = []
    for k, d in seed_dirs.items():
        if not d.exists():
            continue
        for rj in d.glob("*/*/result.json"):
            r = json.loads(rj.read_text())
            cfg = rj.parent.name
            scen = rj.parent.parent.name
            kp, cm, f, m, ag = r["kpi"], r["comfort"], r["faults"], r["messages"], r.get("agent", {}) or {}
            days = 7.0
            rows.append({
                "seed": k, "scenario": scen, "config": cfg,
                "hvac_kwh": kp["hvac_elec_kwh"], "gas_kwh": kp["gas_kwh"], "elec_kwh": kp["elec_kwh"], "cost": kp["cost_usd"],
                "co2": kp["co2_kg"], "disc": cm["discomfort_person_h"], "band": cm["band_violation_kh"],
                "dr_kw": cm.get("dr_avg_kw", math.nan), "peak": cm["peak15_kw"],
                "n_faults": f["n_faults"], "repaired": sum(1 for x in f["faults"] if x["repaired"]),
                "detected": sum(1 for x in f["faults"] if x["detected"]), "n_wo": f["n_work_orders"], "false_wo": f["false_dispatches"],
                "complaints": r.get("raw_complaints", math.nan), "resp": m.get("response_rate", math.nan),
                "reply_min": m.get("median_reply_min", math.nan), "zone_acc": m.get("zone_accuracy", math.nan),
                "cat_acc": m.get("category_accuracy", math.nan),
                "inv_day": ag.get("invocations", 0) / days, "ktok_day": (ag.get("prompt_tokens", 0) + ag.get("completion_tokens", 0)) / 1000 / days,
                "llm_min_day": ag.get("agent_wall_s", 0) / 60 / days,
                "human_tasks": r.get("n_human_tasks", r.get("operator_notes", 0)), "tests": len(r.get("tests", []) or []),
                "writes": r.get("n_writes", 0), "errors": len(r.get("errors", []) or []),
                "fault_rows": f["faults"],
                # open-world items are rescored from the saved logs with the definitions in the scenario files
                # (revised items are documented there; items_prereg keeps the pre-registered definitions)
                "items": rescore_run(rj.parent, SCN[scen]) if scen in SCN else r.get("items", []),
                "items_prereg": rescore_run(rj.parent, SCN[scen], prereg=True) if scen in SCN else [],
            })
    return pd.DataFrame(rows)


def paired(df, cfg, base, metric, scen, rel=False):
    """Paired differences cfg - base over (scenario, seed); returns mean and 95 % bootstrap CI."""
    a = df[(df.config == cfg) & df.scenario.isin(scen)].set_index(["scenario", "seed"])[metric]
    b = df[(df.config == base) & df.scenario.isin(scen)].set_index(["scenario", "seed"])[metric]
    j = a.index.intersection(b.index)
    if len(j) == 0:
        return math.nan, (math.nan, math.nan), 0
    d = (a[j] - b[j]) / b[j] * 100 if rel else (a[j] - b[j])
    d = d.to_numpy(float)
    bs = [RNG.choice(d, len(d)).mean() for _ in range(4000)]
    return float(d.mean()), (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))), len(d)


def mcnemar(df, a, b, scen):
    """Exact McNemar test on per-fault repair outcomes of configs a and b (same fault, same seed)."""
    from scipy.stats import binomtest
    ra = {(r.scenario, r.seed, x["id"]): x["repaired"] for r in df[(df.config == a) & df.scenario.isin(scen)].itertuples() for x in r.fault_rows}
    rb = {(r.scenario, r.seed, x["id"]): x["repaired"] for r in df[(df.config == b) & df.scenario.isin(scen)].itertuples() for x in r.fault_rows}
    keys = set(ra) & set(rb)
    n10 = sum(1 for k in keys if ra[k] and not rb[k])
    n01 = sum(1 for k in keys if rb[k] and not ra[k])
    p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
    return n10, n01, p, len(keys)


def fmt_ci(m, ci, d=1):
    if m != m:
        return "–"
    return f"{m:+.{d}f} [{ci[0]:+.{d}f}, {ci[1]:+.{d}f}]"


# ------------------------------------------------------------------------------------------------ items
def item_table(df: pd.DataFrame, col: str = "items") -> pd.DataFrame:
    """One row per (item, config, seed) with value, baseline value and success (thresholds fixed in the scenario files).

    Items marked 'exclude' in the scenario file (non-discriminative) are dropped."""
    rows = []
    base, basekw = {}, {}
    for r in df[df.config == "no_ai_g36"].itertuples():
        for it in getattr(r, col):
            base[(r.scenario, r.seed, it["id"])] = it.get("value")
            basekw[(r.scenario, r.seed, it["id"])] = it.get("window_kw")
    for r in df[df.scenario.isin(OPEN)].itertuples():
        for it in getattr(r, col):
            if it.get("exclude"):
                continue
            v = it.get("value")
            b = base.get((r.scenario, r.seed, it["id"]))
            spec = it.get("success_spec") or {}
            s = it["score"]
            ok, eff = math.nan, math.nan
            if s in ("urgent_notify", "restraint", "no_dispatch", "repaired", "schedule_action", "no_ahu_off", "dr_response"):
                ok = float(v)
            elif b is not None and v is not None and b == b and v == v:
                if s == "window_kw":
                    eff = b - v
                    ok = float(eff >= spec.get("shed_frac", 0.4) * it.get("target_kw", 250))
                elif "max_increase" in spec:
                    eff = (v - b) / b * 100 if b > 0 else 0.0
                    ok = float(v <= b * (1 + spec["max_increase"]) + 1.0)
                else:
                    eff = (b - v) / b * 100 if b > 0 else 0.0
                    ok = float(eff >= 100 * spec.get("reduction", 0.25))
            if s == "dr_response":
                bk = basekw.get((r.scenario, r.seed, it["id"]))
                eff = (bk - it["window_kw"]) if bk is not None and it.get("window_kw") is not None else math.nan
            rows.append({"item": it["id"], "type": it["type"], "scenario": r.scenario, "config": r.config, "seed": r.seed,
                         "value": v, "baseline": b, "effect": eff, "success": ok})
    return pd.DataFrame(rows)


def complete_seeds(df, cfg, scen):
    """Seeds for which cfg has every scenario of the list."""
    s = df[(df.config == cfg) & df.scenario.isin(scen)].groupby("seed").scenario.nunique()
    return sorted(s[s == len(scen)].index.tolist())


def balance(v2: pd.DataFrame) -> pd.DataFrame:
    """Keep LLM runs only where a seed is complete, so that configurations are compared on the same weeks.

    * operator and copilot (GLM): the seeds that both have for all nine scenarios;
    * operator on Qwen, open world: the seeds that have all three open-world weeks (item rates are per set of 19 items);
      its closed-world weeks are compared week by week with the GLM operator, so every finished week is kept.
    Runs outside these sets (for example a started but unfinished extra seed) stay in results/v2 but are not analysed.
    Ablation runs are matched week by week with the full operator in paper_tables.ablations and are not filtered here.
    """
    if not len(v2):
        return v2
    keep = np.ones(len(v2), bool)
    glm = set(complete_seeds(v2, "cas_ambient", CLOSED + OPEN)) & set(complete_seeds(v2, "cas_copilot", CLOSED + OPEN))
    for c in ("cas_ambient", "cas_copilot"):
        keep &= ~((v2.config == c) & ~v2.seed.isin(glm)).to_numpy()
    for c in ("cas_ambient_qwen", "cas_copilot_qwen"):
        ok = complete_seeds(v2, c, OPEN)
        keep &= ~((v2.config == c) & v2.scenario.isin(OPEN) & ~v2.seed.isin(ok)).to_numpy()
    dropped = v2[~keep]
    if len(dropped):
        print("not analysed (incomplete seed):", sorted(zip(dropped.config, dropped.seed, dropped.scenario)))
    return v2[keep].reset_index(drop=True)


def load_v2() -> pd.DataFrame:
    return balance(load_runs(ROOT / "results/v2", {k: ROOT / f"results/v2/seed{k}" for k in range(5)}))


def main():
    v2 = load_v2()
    v1 = load_runs(ROOT / "results", {0: ROOT / "results/main", **{k: ROOT / f"results/seeds/seed{k}" for k in range(1, 5)}})
    for d, name in ((v2, "v2_runs.csv"), (v1, "v1_runs.csv")):
        if len(d):
            d.drop(columns=["fault_rows", "items", "items_prereg"], errors="ignore").to_csv(ROOT / "results" / name, index=False)
    out = {}
    if len(v2):
        out["v2"] = summarize_v2(v2)
    if len(v1):
        out["v1"] = summarize_v1(v1)
    (PAPER / "macros_v2.json").write_text(json.dumps(MACROS, indent=1))
    print(json.dumps(out, indent=1, default=str)[:6000])


def summarize_v1(v1):
    """Trigger-policy comparison on the baseline BAS (results/main + seeds)."""
    res = {}
    scen = CLOSED
    v1 = v1.copy()
    for cfg in ["rule_based", "reactive", "polling", "ambient"]:
        d = {}
        for metric, rel in (("hvac_kwh", True), ("disc", True), ("band", True)):
            m, ci, n = paired(v1, cfg, "no_ai", metric, scen, rel=True)
            d[metric] = (round(-m, 1), (round(-ci[1], 1), round(-ci[0], 1)), n)
        sub = v1[(v1.config == cfg) & v1.scenario.isin(scen)]
        d["repair_rate"] = round(100 * sub.repaired.sum() / max(sub.n_faults.sum(), 1), 1)
        d["false_wo"] = f"{int(sub.false_wo.sum())}/{int(sub.n_wo.sum())}"
        d["n_runs"] = len(sub)
        d["seeds"] = sorted(sub.seed.unique().tolist())
        res[cfg] = d
    for a, b in (("ambient", "reactive"), ("polling", "reactive"), ("ambient", "polling"), ("ambient", "rule_based")):
        n10, n01, p, n = mcnemar(v1, a, b, scen)
        res[f"mcnemar_{a}_vs_{b}"] = {"a_only": n10, "b_only": n01, "p": p, "n_fault_instances": n}
    return res


def summarize_v2(v2):
    res = {}
    for scen_name, scen in (("closed", CLOSED), ("open", OPEN)):
        r = {}
        for cfg in V2_CFG:
            sub = v2[(v2.config == cfg) & v2.scenario.isin(scen)]
            if not len(sub):
                continue
            d = {"n_runs": len(sub), "seeds": sorted(sub.seed.unique().tolist())}
            for metric in ("hvac_kwh", "gas_kwh", "disc", "band", "cost"):
                m, ci, n = paired(v2, cfg, "no_ai_g36", metric, scen, rel=True)
                d[metric + "_save_pct"] = (round(-m, 1), (round(-ci[1], 1), round(-ci[0], 1)), n)
            for metric in ("disc", "hvac_kwh", "false_wo", "repaired"):
                m, ci, n = paired(v2, cfg, "cas", metric, scen, rel=False)
                d[metric + "_vs_cas"] = (round(m, 2), (round(ci[0], 2), round(ci[1], 2)), n)
            d["repair_rate"] = round(100 * sub.repaired.sum() / max(sub.n_faults.sum(), 1), 1)
            d["false_wo"] = f"{int(sub.false_wo.sum())}/{int(sub.n_wo.sum())}"
            d["tests"] = int(sub.tests.sum())
            d["human_tasks_week"] = round(sub.human_tasks.mean(), 1)
            d["inv_day"] = round(sub.inv_day.mean(), 1)
            d["ktok_day"] = round(sub.ktok_day.mean(), 0)
            d["reply_min"] = round(sub.reply_min.median(), 0) if sub.reply_min.notna().any() else None
            r[cfg] = d
        for a, b in (("cas_ambient", "cas"), ("cas_ambient", "cas_copilot"), ("cas_copilot", "cas"), ("cas", "cas_no_ft")):
            n10, n01, p, n = mcnemar(v2, a, b, scen)
            r[f"mcnemar_{a}_vs_{b}"] = {"a_only": n10, "b_only": n01, "p": round(p, 4), "n": n}
        res[scen_name] = r
    it = item_table(v2)
    if len(it):
        it.to_csv(ROOT / "results/v2_items.csv", index=False)
        piv = it.groupby(["item", "type", "config"]).success.mean().unstack("config")
        res["items"] = {f"{i} [{t}]": row for (i, t), row in piv.round(2).fillna(-1).to_dict("index").items()}
        res["items_by_type"] = it.groupby(["type", "config"]).success.mean().unstack("config").round(2).to_dict("index")
        pre = item_table(v2, "items_prereg")
        pre.to_csv(ROOT / "results/v2_items_prereg.csv", index=False)
        res["items_by_type_prereg"] = pre.groupby(["type", "config"]).success.mean().unstack("config").round(2).to_dict("index")
        res["items_overall"] = it.groupby("config").success.mean().round(3).to_dict()
        res["items_overall_prereg"] = pre.groupby("config").success.mean().round(3).to_dict()
    return res



# ================================================================================================ figures
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#57606a", "axes.labelcolor": "#1f2328", "xtick.color": "#57606a", "ytick.color": "#57606a"})
COL = {"no_ai_g36": "#8c959f", "cas_no_ft": "#a1d99b", "cas": "#1a7f37", "cas_copilot": "#bf8700", "cas_ambient": "#0969da",
       "cas_ambient_qwen": "#8250df", "cas_copilot_qwen": "#d4a72c", "no_ai": "#8c959f", "rule_based": "#1a7f37", "reactive": "#bf8700", "polling": "#cf222e",
       "ambient": "#0969da"}
TYPES = [("L", "Information only\nin language"), ("W", "World\nknowledge"), ("A", "Restraint"), ("N", "Unseen\nfault classes")]


def wilson(k, n, z=1.96):
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def save(fig, name):
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_types(it: pd.DataFrame, cfgs):
    it = it[it.success.notna()]
    fig, ax = plt.subplots(figsize=(7.0, 2.5))
    groups = TYPES + [("all", "All")]
    w = 0.8 / len(cfgs)
    for j, c in enumerate(cfgs):
        for i, (t, _) in enumerate(groups):
            s = it[(it.config == c) & ((it.type == t) if t != "all" else True)]
            k, n = s.success.sum(), len(s)
            if n == 0:
                continue
            lo, hi = wilson(k, n)
            x = i + (j - (len(cfgs) - 1) / 2) * w
            ax.bar(x, k / n * 100, w * 0.86, color=COL[c], label=LABEL[c] if i == 0 else None)
            ax.errorbar(x, k / n * 100, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], color="#1f2328", lw=0.7, capsize=1.5)
    ax.set_xticks(range(len(groups)), [g[1] for g in groups])
    ax.set_ylabel("Handled correctly (%)")
    ax.set_ylim(0, 105)
    ax.axvline(len(TYPES) - 0.5, color="#d0d7de", lw=0.8)
    ax.legend(frameon=False, ncol=min(len(cfgs), 3), loc="upper center", bbox_to_anchor=(0.5, 1.30), fontsize=7)
    save(fig, "fig_v2_types")


def fig_source(it: pd.DataFrame):
    """Unanticipated situations handled, by whether they arrive with a message, for both models."""
    it = it[it.success.notna()].copy()
    it["src"] = it.item.map(source)
    panels = [("GLM-5.3-Flash", ["cas", "cas_copilot", "cas_ambient"]), ("Qwen3.6-27B", ["cas", "cas_copilot_qwen", "cas_ambient_qwen"])]
    panels = [(t, [c for c in cs if (it.config == c).any()]) for t, cs in panels]
    panels = [(t, cs) for t, cs in panels if len(cs) > 1]
    fig, axs = plt.subplots(1, len(panels), figsize=(3.5 * len(panels), 2.4), sharey=True, squeeze=False)
    groups = [("msg", "Arrives with\na message"), ("nomsg", "Arrives without\na message"), ("all", "All")]
    names = {"cas": "Conventional automation", "cas_copilot": "On demand LLM", "cas_copilot_qwen": "On demand LLM",
             "cas_ambient": "Ambient LLM", "cas_ambient_qwen": "Ambient LLM"}
    cols = {"cas": COL["cas"], "cas_copilot": COL["cas_copilot"], "cas_copilot_qwen": COL["cas_copilot"],
            "cas_ambient": COL["cas_ambient"], "cas_ambient_qwen": COL["cas_ambient"]}
    for ax, (title, cfgs) in zip(axs[0], panels):
        w = 0.8 / len(cfgs)
        for j, c in enumerate(cfgs):
            for i, (g, _) in enumerate(groups):
                s = it[(it.config == c) & ((it.src == g) if g != "all" else True)]
                k, n = s.success.sum(), len(s)
                if n == 0:
                    continue
                lo, hi = wilson(k, n)
                x = i + (j - (len(cfgs) - 1) / 2) * w
                ax.bar(x, 100 * k / n, w * 0.86, color=cols[c], label=names[c] if i == 0 else None)
                ax.errorbar(x, 100 * k / n, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], color="#1f2328", lw=0.7, capsize=1.5)
                ax.text(x, 2, f"{int(k)}/{n}", ha="center", va="bottom", fontsize=5.6, color="white", rotation=90)
        ax.set_xticks(range(len(groups)), [g[1] for g in groups])
        ax.set_title(title, fontsize=8)
        ax.set_ylim(0, 105)
        ax.axvline(1.5, color="#d0d7de", lw=0.8)
    axs[0][0].set_ylabel("Handled correctly (%)")
    h, l = axs[0][0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.08), fontsize=7)
    fig.tight_layout()
    save(fig, "fig_v2_source")


def fig_items(it: pd.DataFrame, cfgs):
    it = it[it.success.notna()]
    items = list(dict.fromkeys(it.sort_values(["scenario", "item"]).item))
    M = np.full((len(items), len(cfgs)), np.nan)
    N = np.zeros_like(M)
    for i, name in enumerate(items):
        for j, c in enumerate(cfgs):
            s = it[(it.item == name) & (it.config == c)]
            if len(s):
                M[i, j], N[i, j] = s.success.mean(), len(s)
    fig, ax = plt.subplots(figsize=(4.6, 0.24 * len(items) + 0.9))
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("s", ["#f6f8fa", "#0969da"])
    ax.imshow(np.nan_to_num(M, nan=0), cmap=cm, vmin=0, vmax=1, aspect="auto")
    for i in range(len(items)):
        for j in range(len(cfgs)):
            if N[i, j]:
                ax.text(j, i, f"{int(round(M[i, j] * N[i, j]))}/{int(N[i, j])}", ha="center", va="center", fontsize=6.4,
                        color="white" if M[i, j] > 0.6 else "#1f2328")
    typ = {r.item: r.type for r in it.itertuples()}
    ax.set_yticks(range(len(items)), [f"{disp(n)}  [{typ[n]}{'' if source(n) == 'msg' else ', no message'}]" for n in items], fontsize=6.6)
    ax.set_xticks(range(len(cfgs)), [SHORT.get(c, LABEL[c]) for c in cfgs], fontsize=6.6)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    save(fig, "fig_v2_items")


TYPE_COL = {"L": "#0969da", "W": "#bf8700", "A": "#cf222e", "N": "#1a7f37"}
TYPE_MK = {"L": "o", "W": "s", "A": "^", "N": "D"}


def fig_scatter(it: pd.DataFrame, x_cfg="cas", y_cfg="cas_ambient"):
    """Division of labour: items handled (in at least half of the seeds) by the stack, the operator, both or neither."""
    it = it[it.success.notna()]
    rate = it.groupby(["item", "type", "config"]).success.mean().unstack("config")
    if x_cfg not in rate or y_cfg not in rate:
        return
    rate = rate[[x_cfg, y_cfg]].dropna().reset_index()
    cells = defaultdict(list)
    for r in rate.sort_values(["type", "item"]).itertuples():
        x, y = getattr(r, x_cfg), getattr(r, y_cfg)
        cells[(x >= 0.5, y >= 0.5)].append((r.item, r.type, x, y))
    fig, axs = plt.subplots(2, 2, figsize=(7.0, 4.3))
    title = {(False, True): "Only the ambient LLM", (True, True): "Both",
             (False, False): "Neither", (True, False): "Only conventional automation"}
    tint = {(False, True): "#ddf4ff", (True, True): "#f6f8fa", (False, False): "#f6f8fa", (True, False): "#ffebe9"}
    pos = {(False, True): (0, 0), (True, True): (0, 1), (False, False): (1, 0), (True, False): (1, 1)}
    for key, (i, j) in pos.items():
        ax = axs[i, j]
        ax.set_facecolor(tint[key])
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        lst = cells.get(key, [])
        ax.text(0.03, 0.93, f"{title[key]}  ({len(lst)})", transform=ax.transAxes, fontsize=8.2, weight="bold", va="top",
                color="#1f2328")
        st = min(0.105, 0.74 / max(len(lst), 1))
        for k, (name, t, x, y) in enumerate(lst):
            ax.scatter(0.05, 0.78 - k * st, marker=TYPE_MK[t], color=TYPE_COL[t], s=22, transform=ax.transAxes, clip_on=False)
            ax.text(0.09, 0.78 - k * st, disp(name), transform=ax.transAxes, fontsize=6.9, va="center", color="#1f2328")
            ax.text(0.97, 0.78 - k * st, f"{100 * x:.0f}% / {100 * y:.0f}%", transform=ax.transAxes, fontsize=6.4,
                    va="center", ha="right", color="#57606a")
    axs[0, 0].set_ylabel("ambient LLM handles", fontsize=7.5)
    axs[1, 0].set_ylabel("ambient LLM fails", fontsize=7.5)
    axs[1, 0].set_xlabel("automation fails", fontsize=7.5)
    axs[1, 1].set_xlabel("automation handles", fontsize=7.5)
    hs = [plt.Line2D([], [], marker=TYPE_MK[t], color=TYPE_COL[t], ls="", ms=5, label=lab.replace("\n", " ")) for t, lab in TYPES]
    fig.legend(handles=hs, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.03), fontsize=7)
    fig.tight_layout(h_pad=0.6, w_pad=0.6)
    save(fig, "fig_v2_scatter")


def fig_closed(v2: pd.DataFrame, cfgs, scen, name, title):
    metrics = [("hvac_kwh", True, "HVAC electricity (%)"), ("gas_kwh", True, "Gas (%)"), ("disc", True, "Thermal discomfort (%)"),
               ("repaired", False, "Faults repaired (per week)"), ("false_wo", False, "False dispatches (per week)"),
               ("human_tasks", False, "Notifications to manager (per week)")]
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 2.6 + 0.35 * len(cfgs)), sharey=True)
    axs = axs.ravel()
    for ax, (m, rel, lab) in zip(axs, metrics):
        for j, c in enumerate(cfgs):
            mu, ci, n = paired(v2, c, "cas", m, scen, rel=rel)
            if n == 0:
                continue
            ax.errorbar(mu, j, xerr=[[mu - ci[0]], [ci[1] - mu]], fmt="o", ms=3.5, color=COL[c], lw=1.0, capsize=1.5)
        ax.axvline(0, color="#8c959f", lw=0.8, ls="--")
        ax.set_title(lab, fontsize=7.2)
        ax.tick_params(axis="x", labelsize=6.6)
    for k in (0, 3):
        axs[k].set_yticks(range(len(cfgs)), [LABEL[c] for c in cfgs], fontsize=7)
    axs[0].set_ylim(-0.6, len(cfgs) - 0.4)
    axs[0].invert_yaxis()
    fig.tight_layout(h_pad=1.2, w_pad=1.0)
    save(fig, name)


def fig_avd(v2: pd.DataFrame):
    """Ambient LLM minus on demand LLM, paired over scenario and seed, for both kinds of week and both models."""
    metrics = [("hvac_kwh", True, "HVAC electricity (%)"), ("disc", True, "Thermal discomfort (%)"),
               ("repaired", False, "Faults repaired (per week)"), ("false_wo", False, "False dispatches (per week)"),
               ("human_tasks", False, "Notifications to manager (per week)")]
    rows = []
    for wname, scen in (("Routine weeks", CLOSED), ("Unanticipated situations", OPEN)):
        for mname, a, b, col in (("GLM-5.3-Flash", "cas_ambient", "cas_copilot", COL["cas_ambient"]),
                                 ("Qwen3.6-27B", "cas_ambient_qwen", "cas_copilot_qwen", COL["cas_ambient_qwen"])):
            if ((v2.config == a) & v2.scenario.isin(scen)).any() and ((v2.config == b) & v2.scenario.isin(scen)).any():
                rows.append((f"{wname}, {mname}", scen, a, b, col))
    if not rows:
        return
    fig, axs = plt.subplots(1, len(metrics), figsize=(7.4, 1.0 + 0.36 * len(rows)), sharey=True)
    for ax, (m, rel, lab) in zip(axs, metrics):
        for j, (_, scen, a, b, col) in enumerate(rows):
            mu, ci, n = paired(v2, a, b, m, scen, rel=rel)
            if n:
                ax.errorbar(mu, j, xerr=[[mu - ci[0]], [ci[1] - mu]], fmt="o", ms=3.5, color=col, lw=1.0, capsize=1.5)
        ax.axvline(0, color="#8c959f", lw=0.8, ls="--")
        ax.set_title(lab.replace(" (", "\n("), fontsize=7.2)
        ax.tick_params(axis="x", labelsize=6.8)
    axs[0].set_yticks(range(len(rows)), [r[0].replace(", ", ",\n") for r in rows], fontsize=7.2)
    axs[0].set_ylim(-0.6, len(rows) - 0.4)
    axs[0].invert_yaxis()
    fig.tight_layout(w_pad=0.6)
    save(fig, "fig_v2_avd")


def fig_trigger(v1: pd.DataFrame):
    cfgs = ["rule_based", "reactive", "polling", "ambient"]
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.1))
    for c_i, c in enumerate(cfgs):
        sub = v1[(v1.config == c) & v1.scenario.isin(CLOSED)]
        if not len(sub):
            continue
        k, n = sub.repaired.sum(), sub.n_faults.sum()
        lo, hi = wilson(k, n)
        axs[0].bar(c_i, 100 * k / n, 0.65, color=COL[c])
        axs[0].errorbar(c_i, 100 * k / n, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], color="#1f2328", lw=0.7, capsize=2)
        for ax, m in ((axs[1], "hvac_kwh"), (axs[2], "disc")):
            mu, ci, _ = paired(v1, c, "no_ai", m, CLOSED, rel=True)
            ax.bar(c_i, -mu, 0.65, color=COL[c])
            ax.errorbar(c_i, -mu, yerr=[[ci[1] - mu], [mu - ci[0]]], color="#1f2328", lw=0.7, capsize=2)
    for ax, t in zip(axs, ["Faults repaired (%)", "HVAC electricity saved (%)", "Discomfort reduced (%)"]):
        ax.set_xticks(range(len(cfgs)), [SHORT[c] for c in cfgs], fontsize=6.0)
        ax.set_title(t, fontsize=7.2)
        ax.axhline(0, color="#8c959f", lw=0.6)
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig_v1_trigger")


def make_figures():
    v2 = load_v2()
    v1 = load_runs(ROOT / "results", {0: ROOT / "results/main", **{k: ROOT / f"results/seeds/seed{k}" for k in range(1, 5)}})
    cf = [c for c in ["cas", "cas_copilot", "cas_ambient", "cas_copilot_qwen", "cas_ambient_qwen"] if (v2.config == c).any()]
    it = item_table(v2)
    if len(it):
        fig_types(it, cf)
        fig_items(it, cf)
        fig_scatter(it)
        fig_source(it)
    fig_avd(v2)
    fig_closed(v2, [c for c in ["no_ai_g36", "cas_copilot", "cas_ambient", "cas_copilot_qwen", "cas_ambient_qwen"] if (v2.config == c).any()], CLOSED,
               "fig_v2_closed", "Closed world (S1–S6): difference from the conventional stack (mean, 95% CI over scenario-seed pairs)")
    fig_closed(v2, [c for c in ["cas_copilot", "cas_ambient", "cas_copilot_qwen", "cas_ambient_qwen"] if (v2.config == c).any()], OPEN,
               "fig_v2_open_kpi", "Open world (O1–O3): difference from the conventional stack")
    if len(v1):
        fig_trigger(v1)


if __name__ == "__main__":
    main()
    make_figures()
