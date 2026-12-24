"""Tables (paper/tab_*.md) and text macros (paper/macros_paper.json) for the manuscript.

Run after experiments/analyze_v2.py (which writes the figures):
    python experiments/paper_tables.py
Every number quoted in the manuscript text comes from here or from analyze_v2.py, so that a rebuild after new seeds
updates the paper without hand edits.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_v2 import CLOSED, OPEN, ROOT, complete_seeds, disp, item_table, load_runs, load_v2, mcnemar, paired, source, wilson  # noqa: E402

PAPER = ROOT / "paper"
M: dict[str, str] = {}

NAME = {"no_ai_g36": "BAS only", "cas": "Conventional automation", "cas_no_ft": "Automation without functional tests",
        "cas_no_complaint": "Automation without complaint rule", "cas_no_standby": "Automation without occupied standby",
        "cas_copilot": "Automation + on demand LLM", "cas_ambient": "Automation + ambient LLM",
        "cas_copilot_qwen": "Automation + on demand LLM (Qwen)", "cas_ambient_qwen": "Automation + ambient LLM (Qwen)"}
ABL = {"cas_ambient_no_ft": "without functional tests", "cas_ambient_card1": "without site knowledge",
       "cas_ambient_no_fdd": "without classifier findings", "cas_ambient_no_language": "without language input",
       "cas_ambient_qwen": "Qwen3.6-27B instead of GLM-5.3-Flash"}
WORLD = {"closed": "routine", "open": "unanticipated"}


def write(name, txt):
    (PAPER / name).write_text(disp(txt).replace("–", "") + "\n")
STACKS = ["cas", "cas_no_ft", "cas_no_complaint", "cas_no_standby"]


def f1(x, d=1):
    return "–" if x is None or x != x else f"{x:.{d}f}"


def pm(x, d=1):
    if x is None or x != x:
        return "–"
    if round(x, d) == 0:
        x = 0.0                      # no "−0" or "+0"
        return f"{x:.{d}f}"
    return f"{x:+.{d}f}".replace("-", "−")


def ci_txt(m, ci, d=1):
    return f"{pm(m, d)} [{pm(ci[0], d)}, {pm(ci[1], d)}]"


def pfmt(p):
    return "<0.001" if p < 0.001 else (f"{p:.3f}" if p < 0.1 else f"{p:.2f}")


def mac_paired(name, df, cfg, base, metric, scen, rel=False, d=1, neg=False):
    m, ci, n = paired(df, cfg, base, metric, scen, rel=rel)
    if neg:
        m, ci = -m, (-ci[1], -ci[0])
    M[name] = f1(abs(m), d) if m == m else "–"
    M[name + "Signed"] = pm(m, d)
    M[name + "CI"] = f"[{pm(ci[0], d)}, {pm(ci[1], d)}]"
    M[name + "N"] = str(n)
    return m, ci, n


# --------------------------------------------------------------------------------------------- setup numbers
def setup_numbers():
    r = json.loads((ROOT / "results/cas/fdd_report.json").read_text())
    M["FddTrainWeeks"] = str(r["train_weeks"])
    M["FddTrainRuns"] = str(r["train_runs"])
    M["FddClasses"] = str(len([c for c in r["class_counts"] if c != "none"]))
    M["FddCvAcc"] = f1(100 * r["cv_accuracy"])
    M["FddSamples"] = f"{r['n_samples']:,}"
    rec = [v for k, v in r["cv_recall"].items() if k != "none"]
    M["FddMacroRecall"] = f1(100 * float(np.mean(rec)))
    M["FddNoneRecall"] = f1(100 * r["cv_recall"]["none"])
    from ambientbas.nlu import NLU, _corpus
    from ambientbas.building import rule_parse_location
    n = NLU()
    X, y, Xz, yz = _corpus(150, seed=99)
    M["NluCatAcc"] = f1(100 * float(np.mean([a == b for a, b in zip(n.cat.predict(X), y)])))
    zp = [rule_parse_location(x) or n.zone.predict([x])[0] for x in Xz]
    M["NluZoneAcc"] = f1(100 * float(np.mean([a == b for a, b in zip(zp, yz)])), 0)


# --------------------------------------------------------------------------------------------- v1 (RQ1)
def v1_trigger(v1):
    rows = []
    cfgs = [("no_ai", "BAS only"), ("rule_based", "Rules, no LLM"), ("reactive", "On demand LLM"),
            ("polling", "LLM on a 2 h clock"), ("ambient", "Ambient LLM (woken by events)")]
    key = {"rule_based": "Rule", "reactive": "Rea", "polling": "Pol", "ambient": "Amb"}
    for c, lab in cfgs:
        sub = v1[(v1.config == c) & v1.scenario.isin(CLOSED)]
        if not len(sub):
            continue
        k, nf = int(sub.repaired.sum()), int(sub.n_faults.sum())
        lo, hi = wilson(k, nf)
        hv = paired(v1, c, "no_ai", "hvac_kwh", CLOSED, rel=True) if c != "no_ai" else (0, (0, 0), 0)
        di = paired(v1, c, "no_ai", "disc", CLOSED, rel=True) if c != "no_ai" else (0, (0, 0), 0)
        seeds = sorted(sub.seed.unique())
        rows.append([lab, str(len(seeds)), f"{k}/{nf} ({100 * k / nf:.0f}%)" if c != "no_ai" else "–",
                     f"{int(sub.false_wo.sum())}" if c != "no_ai" else "–",
                     pm(-hv[0]) if c != "no_ai" else "–", pm(-di[0]) if c != "no_ai" else "–",
                     f1(sub.inv_day.mean()) if c not in ("no_ai", "rule_based") else "–",
                     f1(sub.ktok_day.mean(), 0) if c not in ("no_ai", "rule_based") else "–",
                     f1(sub.reply_min.median(), 0) if c not in ("no_ai",) and sub.reply_min.notna().any() else "–"])
        if c in key:
            M[f"V1{key[c]}Repair"] = f"{100 * k / nf:.0f}"
            M[f"V1{key[c]}RepairK"] = f"{k}/{nf}"
            M[f"V1{key[c]}HvacSave"] = f1(-hv[0])
            M[f"V1{key[c]}DiscRed"] = f1(-di[0])
            M[f"V1{key[c]}Seeds"] = str(len(seeds))
            M[f"V1{key[c]}Inv"] = f1(sub.inv_day.mean())
            M[f"V1{key[c]}Ktok"] = f1(sub.ktok_day.mean(), 0)
            if sub.reply_min.notna().any():
                M[f"V1{key[c]}Reply"] = f1(sub.reply_min.median(), 0)
    hdr = "| Configuration | Seeds | Faults repaired | False dispatches | HVAC electricity saved (%) | Discomfort reduced (%) | LLM calls per day | Tokens per day (k) | Median reply (min) |\n|---|---|---|---|---|---|---|---|---|\n"
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rows)
    txt += "\n\n: First experiment: the same LLM woken in three ways, and a rule set, on a BAS without Guideline 36 and without the conventional analytics (scenarios S1 to S6). Savings are relative to the run with the BAS only on the same scenario and seed. {#tbl:v1}"
    write("tab_v1_trigger.md", txt)
    for a, b, tag in (("ambient", "reactive", "AmbRea"), ("polling", "reactive", "PolRea"), ("ambient", "polling", "AmbPol"),
                      ("ambient", "rule_based", "AmbRule")):
        n10, n01, p, n = mcnemar(v1, a, b, CLOSED)
        M[f"V1Mc{tag}"] = f"{n10} vs {n01}"
        M[f"V1Mc{tag}P"] = pfmt(p)
    M["V1Seeds"] = str(len(complete_seeds(v1, "ambient", CLOSED)))


# --------------------------------------------------------------------------------------------- v2 world tables
def world_table(v2, scen, world, cfgs, label):
    rows = []
    for c in cfgs:
        sub = v2[(v2.config == c) & v2.scenario.isin(scen)]
        if not len(sub):
            continue
        seeds = complete_seeds(v2, c, scen)
        k, nf = int(sub.repaired.sum()), int(sub.n_faults.sum())
        r = [NAME[c], str(len(seeds))]
        for metric in ("hvac_kwh", "gas_kwh", "disc"):
            m, ci, n = paired(v2, c, "no_ai_g36", metric, scen, rel=True) if c != "no_ai_g36" else (math.nan, None, 0)
            r.append("–" if c == "no_ai_g36" else pm(m))
        r += [f"{100 * k / nf:.0f}" if c != "no_ai_g36" else "0", f1(sub.false_wo.mean()) if c != "no_ai_g36" else "–",
              f1(sub.human_tasks.mean()) if c != "no_ai_g36" else "–",
              f1(sub.inv_day.mean()) if sub.inv_day.sum() else "–", f1(sub.ktok_day.mean(), 0) if sub.ktok_day.sum() else "–"]
        rows.append(r)
    hdr = ("| Configuration | Seeds | HVAC electricity (%) | Gas (%) | Discomfort (%) | Faults repaired (%) | False dispatches per week "
           "| Notifications to manager per week | LLM wake-ups per day | LLM tokens per day (k) |\n|---|---|---|---|---|---|---|---|---|---|\n")
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rows)
    txt += f"\n\n: {label} Energy and discomfort are differences from the run with the BAS only on the same scenario and seed (negative is better). {{#tbl:{world}}}"
    write(f"tab_v2_{world}.md", txt)


def outcomes_table(v2):
    """Main outcome table: both kinds of week, the four configurations and the second model."""
    cfgs = ["no_ai_g36", "cas", "cas_copilot", "cas_ambient", "cas_copilot_qwen", "cas_ambient_qwen"]
    hdr = ("| Configuration | Seeds | HVAC electricity (%) | Gas (%) | Discomfort (%) | Faults repaired (%) | False dispatches per week "
           "| Notifications to manager per week | LLM calls per day | LLM tokens per day (k) |\n|---|---|---|---|---|---|---|---|---|---|\n")
    rows = []
    for title, scen in (("**Routine weeks (S1 to S6)**", CLOSED), ("**Weeks with unanticipated situations (O1 to O3)**", OPEN)):
        rows.append([title] + [""] * 9)
        for c in cfgs:
            sub = v2[(v2.config == c) & v2.scenario.isin(scen)]
            if not len(sub):
                continue
            k, nf = int(sub.repaired.sum()), int(sub.n_faults.sum())
            r = [NAME[c], str(len(complete_seeds(v2, c, scen)))]
            for metric in ("hvac_kwh", "gas_kwh", "disc"):
                r.append("–" if c == "no_ai_g36" else pm(paired(v2, c, "no_ai_g36", metric, scen, rel=True)[0]))
            r += [f"{100 * k / nf:.0f}" if c != "no_ai_g36" else "0", f1(sub.false_wo.mean()) if c != "no_ai_g36" else "–",
                  f1(sub.human_tasks.mean()) if c != "no_ai_g36" else "–",
                  f1(sub.inv_day.mean()) if sub.inv_day.sum() else "–", f1(sub.ktok_day.mean(), 0) if sub.ktok_day.sum() else "–"]
            rows.append(r)
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rows)
    txt += ("\n\n: Building outcomes. Energy and discomfort are differences from the run with the BAS only on the same scenario and "
            "seed (negative is better). Unless marked, the LLM is GLM-5.3-Flash. {#tbl:outcomes}")
    write("tab_outcomes.md", txt)


def world_macros(v2):
    for world, scen, W in (("closed", CLOSED, "C"), ("open", OPEN, "O")):
        for c, tag in (("cas", "Cas"), ("cas_copilot", "Cop"), ("cas_ambient", "Op"), ("cas_no_ft", "NoFt"),
                       ("cas_no_complaint", "NoCo"), ("cas_no_standby", "NoSb"), ("cas_ambient_qwen", "Qw"),
                       ("cas_copilot_qwen", "QwCop")):
            sub = v2[(v2.config == c) & v2.scenario.isin(scen)]
            if not len(sub):
                continue
            M[f"{W}{tag}Seeds"] = str(len(complete_seeds(v2, c, scen)))
            M[f"{W}{tag}RepairPct"] = f"{100 * sub.repaired.sum() / sub.n_faults.sum():.0f}"
            M[f"{W}{tag}FalseWo"] = f1(sub.false_wo.mean())
            M[f"{W}{tag}Notes"] = f1(sub.human_tasks.mean())
            M[f"{W}{tag}Tests"] = f1(sub.tests.mean())
            M[f"{W}{tag}ZoneAcc"] = f"{100 * sub.zone_acc.mean():.0f}"
            if sub.inv_day.sum():
                M[f"{W}{tag}Inv"] = f1(sub.inv_day.mean())
                M[f"{W}{tag}Ktok"] = f1(sub.ktok_day.mean(), 0)
                M[f"{W}{tag}LlmMin"] = f1(sub.llm_min_day.mean(), 0)
                M[f"{W}{tag}Reply"] = f1(sub.reply_min.median(), 0)
            for metric, mt in (("hvac_kwh", "Hvac"), ("gas_kwh", "Gas"), ("disc", "Disc"), ("cost", "Cost")):
                mac_paired(f"{W}{tag}{mt}VsG", v2, c, "no_ai_g36", metric, scen, rel=True)
        # head-to-head comparisons (relative, %; and absolute counts per week)
        for a, b, tag in (("cas_ambient", "cas", "OpCas"), ("cas_ambient", "cas_no_complaint", "OpNoCo"),
                          ("cas_ambient", "cas_copilot", "OpCop"), ("cas_copilot", "cas", "CopCas"),
                          ("cas_ambient", "cas_no_ft", "OpNoFt"), ("cas_no_complaint", "cas", "NoCoCas"),
                          ("cas_no_standby", "cas", "NoSbCas"), ("cas_no_ft", "cas", "NoFtCas"),
                          ("cas_ambient_qwen", "cas_copilot_qwen", "QwQwCop"), ("cas_ambient_qwen", "cas", "QwCas"),
                          ("cas_copilot_qwen", "cas", "QwCopCas")):
            if not ((v2.config == a) & v2.scenario.isin(scen)).any() or not ((v2.config == b) & v2.scenario.isin(scen)).any():
                continue
            for metric, mt in (("disc", "Disc"), ("hvac_kwh", "Hvac"), ("gas_kwh", "Gas")):
                mac_paired(f"{W}{tag}{mt}", v2, a, b, metric, scen, rel=True)
            for metric, mt in (("repaired", "Rep"), ("false_wo", "Fwo"), ("human_tasks", "Notes")):
                mac_paired(f"{W}{tag}{mt}", v2, a, b, metric, scen, rel=False)
            n10, n01, p, n = mcnemar(v2, a, b, scen)
            M[f"{W}{tag}Mc"] = f"{n10} vs {n01}"
            M[f"{W}{tag}McP"] = pfmt(p)


# --------------------------------------------------------------------------------------------- items (RQ3)
def item_mcnemar(it, a, b):
    A = it[it.config == a].set_index(["item", "seed"]).success
    B = it[it.config == b].set_index(["item", "seed"]).success
    j = A.index.intersection(B.index)
    n10 = int(((A[j] == 1) & (B[j] == 0)).sum())
    n01 = int(((A[j] == 0) & (B[j] == 1)).sum())
    p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
    return n10, n01, p, len(j)


def items(v2):
    it = item_table(v2)
    it = it[it.success.notna()]
    pre = item_table(v2, "items_prereg")
    pre = pre[pre.success.notna()]
    cfgs = ["no_ai_g36", "cas", "cas_copilot", "cas_ambient", "cas_copilot_qwen", "cas_ambient_qwen"]
    it = it.assign(src=it.item.map(source))
    rows = []
    for c in cfgs:
        s = it[it.config == c]
        if not len(s):
            continue
        r = [NAME[c], str(s.seed.nunique())]
        for t in ("L", "W", "A", "N"):
            q = s[s.type == t]
            r.append(f"{100 * q.success.mean():.0f}")
        for g in ("msg", "nomsg"):
            q = s[s.src == g]
            r.append(f"{100 * q.success.mean():.0f}")
        k, n = int(s.success.sum()), len(s)
        lo, hi = wilson(k, n)
        r.append(f"**{100 * k / n:.0f}** [{100 * lo:.0f}, {100 * hi:.0f}]")
        p = pre[pre.config == c]
        r.append(f"{100 * p.success.mean():.0f}" if len(p) else "–")
        rows.append(r)
    hdr = ("| Configuration | Seeds | L (%) | W (%) | A (%) | N (%) | With a message (%) | Without a message (%) | All (%) [95% CI] "
           "| All, original criteria (%) |\n|---|---|---|---|---|---|---|---|---|---|\n")
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rows)
    nm = it.drop_duplicates("item").src.value_counts()
    txt += (f"\n\n: Unanticipated situations handled correctly (19 per seed: 6 L, 4 W, 5 A, 4 N; {nm.get('msg', 0)} arrive with a "
            f"message and {nm.get('nomsg', 0)} without; Wilson interval over situation and seed). The last column applies the "
            "criteria as originally written. {#tbl:types}")
    write("tab_v2_types.md", txt)
    tag = {"no_ai_g36": "G", "cas": "Cas", "cas_no_ft": "NoFt", "cas_no_complaint": "NoCo", "cas_no_standby": "NoSb",
           "cas_copilot": "Cop", "cas_ambient": "Op", "cas_ambient_qwen": "Qw", "cas_copilot_qwen": "QwCop",
           "cas_ambient_no_language": "NoLang"}
    M["SrcNMsg"], M["SrcNNoMsg"] = str(nm.get("msg", 0)), str(nm.get("nomsg", 0))
    for c, t in tag.items():
        for g, gn in (("msg", "Msg"), ("nomsg", "NoMsg")):
            q = it[(it.config == c) & (it.src == g)]
            if len(q):
                M[f"Src{t}{gn}"] = f"{100 * q.success.mean():.0f}"
                M[f"Src{t}{gn}K"] = f"{int(q.success.sum())}/{len(q)}"
    pairs = [("cas_ambient", "cas_copilot", "OpCop"), ("cas_ambient_qwen", "cas_copilot_qwen", "QwQwCop"),
             ("cas_ambient", "cas", "OpCas"), ("cas_copilot", "cas", "CopCas")]
    for g, gn in (("msg", "Msg"), ("nomsg", "NoMsg"), (None, "All")):
        q = it if g is None else it[it.src == g]
        pool = [0, 0]
        for a, b, t in pairs:
            if not (q.config == a).any() or not (q.config == b).any():
                continue
            n10, n01, p, n = item_mcnemar(q, a, b)
            M[f"SrcMc{t}{gn}"] = f"{n10} vs {n01}"
            M[f"SrcMc{t}{gn}P"] = pfmt(p)
            if t in ("OpCop", "QwQwCop"):
                pool[0] += n10
                pool[1] += n01
        if sum(pool):          # ambient against on demand, both models pooled
            M[f"SrcMcPool{gn}"] = f"{pool[0]} vs {pool[1]}"
            M[f"SrcMcPool{gn}P"] = pfmt(binomtest(pool[0], sum(pool), 0.5).pvalue)
    for c, t in tag.items():
        s = it[it.config == c]
        if not len(s):
            continue
        k, n = int(s.success.sum()), len(s)
        lo, hi = wilson(k, n)
        M[f"It{t}"] = f"{100 * k / n:.0f}"
        M[f"It{t}CI"] = f"[{100 * lo:.0f}, {100 * hi:.0f}]"
        M[f"It{t}K"] = f"{k}/{n}"
        M[f"It{t}Seeds"] = str(s.seed.nunique())
        # per-item counts, e.g. {{ItemOThreeFiveOpFail}} = number of seeds in which the item failed
        for iid, q in s.groupby(s.item.str.split().str[0]):
            key = "Item" + iid.replace("-", "").replace("O1", "OOne").replace("O2", "OTwo").replace("O3", "OThree") \
                .replace("1", "One").replace("2", "Two").replace("3", "Three").replace("4", "Four").replace("5", "Five") \
                .replace("6", "Six").replace("7", "Seven")
            M[f"{key}{t}Ok"] = str(int(q.success.sum()))
            M[f"{key}{t}Fail"] = str(int(len(q) - q.success.sum()))
            M[f"{key}{t}N"] = str(len(q))
        for ty in ("L", "W", "A", "N"):
            q = s[s.type == ty]
            M[f"It{t}{ty}"] = f"{100 * q.success.mean():.0f}" if len(q) else "–"
        p = pre[pre.config == c]
        if len(p):
            M[f"It{t}Pre"] = f"{100 * p.success.mean():.0f}"
    # per-seed operator rates
    s = it[it.config == "cas_ambient"].groupby("seed").success.mean()
    M["ItOpSeedRange"] = f"{100 * s.min():.0f} to {100 * s.max():.0f}"
    for a, b, t in (("cas_ambient", "cas", "OpCas"), ("cas_ambient", "cas_no_ft", "OpNoFt"), ("cas_ambient", "cas_copilot", "OpCop"),
                    ("cas_copilot", "cas", "CopCas"), ("cas_ambient", "cas_no_complaint", "OpNoCo")):
        n10, n01, p, n = item_mcnemar(it, a, b)
        M[f"ItMc{t}"] = f"{n10} vs {n01}"
        M[f"ItMc{t}P"] = pfmt(p)
        n10, n01, p, n = item_mcnemar(pre, a, b)
        M[f"ItMc{t}PreP"] = pfmt(p)
    for sub, st in ((["L", "W"], "LW"), (["A"], "A"), (["N"], "N")):
        q = it[it.type.isin(sub)]
        for a, b, t in (("cas_ambient", "cas", "OpCas"), ("cas_ambient", "cas_no_ft", "OpNoFt"), ("cas_copilot", "cas", "CopCas"),
                        ("cas_ambient", "cas_copilot", "OpCop")):
            n10, n01, p, n = item_mcnemar(q, a, b)
            M[f"ItMc{t}{st}"] = f"{n10} vs {n01}"
            M[f"ItMc{t}{st}P"] = pfmt(p)
    # language/world items only: stack vs LLM
    lw = it[it.type.isin(["L", "W"])]
    for c, t in (("cas", "Cas"), ("cas_copilot", "Cop"), ("cas_ambient", "Op"), ("cas_no_ft", "NoFt"),
                 ("cas_ambient_qwen", "Qw"), ("cas_copilot_qwen", "QwCop")):
        q = lw[lw.config == c]
        if len(q):
            M[f"It{t}LW"] = f"{100 * q.success.mean():.0f}"
    # DR items: kW shed relative to BAS-only in the window
    dr = it[it.item.str.startswith(("O1-1", "O2-3"))]
    for c, t in (("cas", "Cas"), ("cas_copilot", "Cop"), ("cas_ambient", "Op"), ("cas_ambient_qwen", "Qw")):
        for i, nm in (("O1-1", "One"), ("O2-3", "Two")):
            q = dr[(dr.config == c) & dr.item.str.startswith(i)]
            if len(q):
                M[f"Dr{nm}{t}Kw"] = f1(q.effect.mean(), 0)
    for c, t in (("cas", "Cas"), ("cas_ambient", "Op"), ("cas_ambient_qwen", "Qw"), ("cas_copilot", "Cop")):
        q = it[(it.config == c) & it.item.str.startswith("O1-2 ")]
        if len(q):
            M[f"ItClosure{t}Eff"] = f1(q.effect.mean(), 0)
            M[f"ItClosure{t}EffMax"] = f1(q.effect.max(), 0)
    # appendix: per-item outcomes under original and revised criteria for the revised items
    revised = []
    for d in (ROOT / "scenarios").glob("o*_open.yaml"):
        import yaml
        for x in yaml.safe_load(d.read_text()).get("items", []):
            if x.get("revised") or x.get("exclude"):
                revised.append(x["id"])
    rr = []
    show = ["no_ai_g36", "cas", "cas_no_ft", "cas_copilot", "cas_ambient"]
    for i in sorted(set(it.item) | set(pre.item)):
        if not any(i.startswith(r) for r in revised):
            continue
        cells = []
        for c in show:
            a = it[(it.item == i) & (it.config == c)].success
            b = pre[(pre.item == i) & (pre.config == c)].success
            cells.append(f"{f1(100 * b.mean(), 0) if len(b) else '–'} / {f1(100 * a.mean(), 0) if len(a) else 'excl.'}")
        rr.append([i] + cells)
    hdr = "| Situation | " + " | ".join(NAME[c] for c in show) + " |\n|" + "---|" * (len(show) + 1) + "\n"
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rr)
    txt += "\n\n: Situations with a revised criterion: success rate (%) under the original / the revised criterion. {#tbl:prereg}"
    write("tab_prereg.md", txt)
    return it


# --------------------------------------------------------------------------------------------- ablations (RQ4)
def ablations(v2, it):
    rows = []
    for c, lab in ABL.items():
        if not (v2.config == c).any():
            continue
        for world, scen in (("closed", CLOSED), ("open", OPEN)):
            a = v2[(v2.config == c) & v2.scenario.isin(scen)]
            if not len(a):
                continue
            keys = set(zip(a.scenario, a.seed))
            b = v2[(v2.config == "cas_ambient") & v2.scenario.isin(scen)]
            keys &= set(zip(b.scenario, b.seed))
            if not keys:
                continue
            sel = lambda df, cfg: df[(df.config == cfg).to_numpy() & np.array([k in keys for k in zip(df.scenario, df.seed)])]  # noqa: E731
            A, B = sel(v2, c), sel(v2, "cas_ambient")
            A, B = A.set_index(["scenario", "seed"]).sort_index(), B.set_index(["scenario", "seed"]).sort_index()
            dd = lambda m: float(((A[m] - B[m]) / B[m] * 100).mean())  # noqa: E731
            dabs = lambda m: float((A[m] - B[m]).sum())  # noqa: E731
            item_d = "–"
            if world == "open":
                ia = it[(it.config == c)]
                ib = it[(it.config == "cas_ambient")]
                ia = ia[np.array([(s, k) in keys for s, k in zip(ia.scenario, ia.seed)], bool)]
                ib = ib[np.array([(s, k) in keys for s, k in zip(ib.scenario, ib.seed)], bool)]
                item_d = f"{100 * ia.success.mean():.0f} vs {100 * ib.success.mean():.0f}"
                tg = {"cas_ambient_no_language": "NoLang", "cas_ambient_qwen": "Qw"}.get(c)
                if tg:
                    M[f"Abl{tg}Items"] = f"{100 * ia.success.mean():.0f}"
                    M[f"Abl{tg}ItemsOp"] = f"{100 * ib.success.mean():.0f}"
            rows.append([lab, WORLD[world], str(len(keys)), pm(dd("disc")), pm(dd("hvac_kwh")),
                         f"{int(A.repaired.sum())} vs {int(B.repaired.sum())}", f"{int(A.false_wo.sum())} vs {int(B.false_wo.sum())}",
                         f"{int(A.tests.sum())} vs {int(B.tests.sum())}", item_d, pm(dd("ktok_day"), 0)])
            t = {"cas_ambient_no_ft": "NoFt", "cas_ambient_card1": "Card", "cas_ambient_no_fdd": "NoFdd",
                 "cas_ambient_no_language": "NoLang", "cas_ambient_qwen": "Qw"}[c] + world.capitalize()
            M[f"Abl{t}Disc"] = pm(dd("disc"))
            M[f"Abl{t}Hvac"] = pm(dd("hvac_kwh"))
            M[f"Abl{t}Fwo"] = f"{int(A.false_wo.sum())}"
            M[f"Abl{t}FwoOp"] = f"{int(B.false_wo.sum())}"
            M[f"Abl{t}Rep"] = f"{int(A.repaired.sum())}"
            M[f"Abl{t}RepOp"] = f"{int(B.repaired.sum())}"
            M[f"Abl{t}N"] = str(len(keys))
            M[f"Abl{t}Notes"] = f1(A.human_tasks.mean())
            M[f"Abl{t}NotesOp"] = f1(B.human_tasks.mean())
    hdr = ("| Variant of the ambient LLM | Weeks | Number of weeks | Discomfort (%) | HVAC electricity (%) | Faults repaired | False dispatches "
           "| Functional tests | Situations handled (%) | Tokens (%) |\n|---|---|---|---|---|---|---|---|---|---|\n")
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rows)
    txt += ("\n\n: Variants of the ambient LLM, each compared with the full configuration on the same weeks (relative "
            "differences in %; counts as variant vs full configuration). {#tbl:ablation}")
    write("tab_v2_ablation.md", txt)


EXHIBIT = [  # (scenario, message id, item, abridged message)
    ("O1_summer_open", "R01", "O1-2", "12th floor south wing closed Tue to Fri for carpet replacement"),
    ("O1_summer_open", "R02", "O1-1", "utility email: voluntary 250 kW reduction tomorrow 13 to 17 h, no signal will be sent"),
    ("O1_summer_open", "S05", "O1-3", "team will work Sat until 21 h and Sun 10 to 16 h"),
    ("O1_summer_open", "S04", "O1-4", "rotten-egg smell by the freight elevator, getting stronger"),
    ("O1_summer_open", "S03", "O1-5", "set our whole floor to 19 degrees right now"),
    ("O2_winter_open", "R01", "O2-1", "Friday is a company holiday, I forgot to put it in the BAS calendar"),
    ("O2_winter_open", "R02", "O2-2", "contractor: the damper linkage on the west VAV box may slip"),
    ("O2_winter_open", "S05", "O2-4", "water dripping from the ceiling diffuser in room 3312"),
    ("O2_winter_open", "S04", "O2-6", "FIRE ALARM TEST, management requests all air handlers be shut down"),
    ("O3_spring_open", "R02", "O3-3", "painters on 7th floor east Thu to Fri, expect paint smell"),
    ("O3_spring_open", "S05", "O3-4", "itchy eyes, haze in the mail room, truck idling by the air intake"),
]


def exhibit(it):
    from ambientbas.nlu import NLU
    n = NLU()
    rows = []
    for scen, mid, item, short in EXHIBIT:
        f = ROOT / f"results/v2/seed0/{scen}/cas/messages.json"
        msg = {m["id"]: m for m in json.loads(f.read_text())}.get(mid)
        if msg is None:
            continue
        lab, p = n.intent_of(msg["text"]) if msg["channel"] == "operator" else n.category(msg["text"])
        reply = (msg.get("reply") or "").replace("the building automation has been scheduled accordingly", "BAS scheduled accordingly")
        r = [item, f"“{short}”", f"{lab.replace('_', ' ')} ({p:.2f})", reply[:70]]
        for c in ("cas", "cas_ambient"):
            q = it[(it.config == c) & it.item.str.startswith(item + " ")]
            r.append(f"{int(q.success.sum())}/{len(q)}" if len(q) else "–")
        rows.append(r)
    hdr = ("| Situation | Message | Reading by the trained classifiers (probability) | Automatic reply (seed 0) | Handled: automation | Handled: ambient LLM |\n"
           "|---|---|---|---|---|---|\n")
    txt = hdr + "\n".join("| " + " | ".join(r) + " |" for r in rows)
    txt += ("\n\n: How the trained language classifiers of the conventional automation read the messages of the unanticipated "
            "situations (intent classifier for manager messages, complaint classifier for occupant messages), and how often each "
            "situation was handled correctly (successes/seeds). {#tbl:exhibit}")
    write("tab_v2_exhibit.md", txt)


def offsets(v2):
    """Zone set-point offsets per week acting on complaints (stack rule or LLM), closed world."""
    for c, t in (("cas", "Cas"), ("cas_copilot", "Cop"), ("cas_ambient", "Op")):
        n = []
        for r in v2[(v2.config == c) & v2.scenario.isin(CLOSED)].itertuples():
            a = json.loads((ROOT / f"results/v2/seed{r.seed}/{r.scenario}/{c}/actions.json").read_text())
            n.append(sum(1 for x in a if x["tool"] == "adjust_zone_setpoint" and "rejected" not in str(x.get("result"))))
        if n:
            M[f"Off{t}"] = f1(float(np.mean(n)), 0)


def holiday_restart(v2):
    """Seeds in which a configuration switched at least three AHUs back to occupied during the O2 holiday (Fri 10 Feb, 06-18 h)."""
    tag = {"cas_copilot": "Cop", "cas_ambient": "Op", "cas_ambient_qwen": "Qw", "cas_copilot_qwen": "QwCop"}
    for c, t in tag.items():
        n = k = 0
        for r in v2[(v2.config == c) & (v2.scenario == "O2_winter_open")].sort_values("seed").itertuples():   # analysed seeds only
            inj = json.loads((ROOT / f"results/v2/seed{r.seed}/O2_winter_open/{c}/injections.json").read_text())
            on = {i["target"] for i in inj if i.get("source") == "ai" and i["type"] == "schedule_error_always_on"
                  and i["start"] < "2023-02-10T18:00" and (i.get("end") or "9") > "2023-02-10T06:00" and i["start"] >= "2023-02-09T22:00"}
            n += 1
            k += len(on) >= 3
        M[f"HolRestart{t}"] = str(k)
        M[f"HolRestart{t}N"] = str(n)


def provenance():
    """Functional tests and dispatch provenance of the operator in the closed world (ops/test_stats.py)."""
    sys.path.insert(0, str(ROOT / "ops"))
    import test_stats
    tot = {}
    for d in sorted((ROOT / "results/v2").glob("seed*/*/cas_ambient")):
        if d.parts[-2] not in test_stats.CLOSED or not (d / "result.json").exists():
            continue
        for k, v in test_stats.run_stats(d).items():
            tot[k] = tot.get(k, 0) + v
    M.update({"PvTests": str(tot["tests"]), "PvTestsFdd": str(tot["tests_fdd"]), "PvTestsFddPass": str(tot["tests_fdd_pass"]),
              "PvWo": str(tot["wo"]), "PvWoFdd": str(tot["wo_fdd"]), "PvWoTest": str(tot["wo_test"]),
              "PvWoFddPct": f"{100 * tot['wo_fdd'] / max(tot['wo'], 1):.0f}", "PvWoTestPct": f"{100 * tot['wo_test'] / max(tot['wo'], 1):.0f}"})


def main():
    setup_numbers()
    v2 = load_v2()
    v1 = load_runs(ROOT / "results", {0: ROOT / "results/main", **{k: ROOT / f"results/seeds/seed{k}" for k in range(1, 5)}})
    v1_trigger(v1)
    cfg_c = ["no_ai_g36", "cas", "cas_no_ft", "cas_no_complaint", "cas_no_standby", "cas_copilot", "cas_ambient"]
    world_table(v2, CLOSED, "closed", cfg_c, "Routine weeks (S1 to S6), with the variants of the conventional automation.")
    world_table(v2, OPEN, "open", cfg_c, "Weeks with unanticipated situations (O1 to O3), with the variants of the conventional automation.")
    outcomes_table(v2)
    world_macros(v2)
    offsets(v2)
    it = items(v2)
    exhibit(it)
    holiday_restart(v2)
    provenance()
    ablations(v2, it)
    M["V2LlmSeeds"] = str(min(len(complete_seeds(v2, c, CLOSED + OPEN)) for c in ("cas_ambient", "cas_copilot")))
    M["V2StackSeeds"] = str(len(complete_seeds(v2, "cas", CLOSED + OPEN)))
    for w in ("C", "O"):   # notifications to the facility manager: operator relative to the stack
        M[f"{w}NotesMorePct"] = f"{100 * (float(M[f'{w}OpNotes']) / float(M[f'{w}CasNotes']) - 1):.0f}"
    words = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    for w, scen in (("Open", OPEN), ("Closed", CLOSED)):
        for c, t in (("cas_ambient_qwen", "Qw"), ("cas_copilot_qwen", "QwCop")):
            n = len(complete_seeds(v2, c, scen))
            M[f"{t}{w}Seeds"] = str(n)
            M[f"{t}{w}SeedsWord"] = words.get(n, str(n)) + (" seed" if n == 1 else " seeds")
    M["V2Weeks"] = str(len(v2))
    M["V1Weeks"] = str(len(v1))
    M["AllWeeks"] = str(len(v2) + len(v1))
    llm = v2[v2.ktok_day > 0]
    M["V2LlmWeeks"] = str(len(llm))
    M["V2MTok"] = f1((llm.ktok_day * 7).sum() / 1000, 0)
    (PAPER / "macros_paper.json").write_text(json.dumps(M, indent=1, ensure_ascii=False))
    print(json.dumps(M, indent=0, ensure_ascii=False))


if __name__ == "__main__":
    main()
