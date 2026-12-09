"""Model v7: analysis of the simulation experiment (results/v7_runs.csv) by research question (docs/model_v7.md).

All comparisons are paired (common random numbers): difference A - B in the same scenario and replication,
mean over replications (and scenarios) with a 95 % t confidence interval. Negative = better (except utilization).

RQ1  uncertainty: decomposition P0 / P1 / P2 and the effect of beta, by sigma, load, history and capacity.
RQ2  urgency: effect of the urgency weight w with / without the urgent-first rule, by labelling and capacity.
RQ3  Pareto set of the 20 policies in every scenario over (overdue share, P90, urgent overdue share).

Usage:  python analysis_v7/analyze.py
Output: results/v7_rq1_decomposition.csv, v7_rq1_conditions.csv, v7_rq2_urgency.csv, v7_rq3_pareto.csv,
        v7_rq3_front_count.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
df = pd.read_csv(RES / "v7_runs.csv")
SC = ["sigma", "labels", "load", "history", "capacity"]
KEY = SC + ["rep"]
CRIT = ["overdue_share", "p90_flow", "urgent_overdue_share"]
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)

S05, S0, S0F = "P1 S-DABT (alpha=0.5)", "P1 S-DABT (alpha=0.0)", "P1 S-DABT (alpha=0.0), FIFO"
S05F = "P1 S-DABT (alpha=0.5), FIFO"


def P2(b, w, uf=True):
    return f"P2 beta={b}, w={w}" + ("" if uf or w == 0 else ", no urgent-first")


def ci(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return x.mean(), h


def paired(a, b, metric, sub=None):
    d = df if sub is None else df[sub]
    x = d[d["policy"] == a].set_index(KEY)[metric]
    y = d[d["policy"] == b].set_index(KEY)[metric]
    return (x - y).dropna()


def fmt(m, h, k=2):
    return f"{m:+.{k}f} ±{h:.{k}f}"


BASE = df["capacity"] == 1.0
TIGHT = df["capacity"] == 0.35
BLOCKS = {"base (capacity 1)": BASE, "congested (capacity 0.35)": TIGHT}
MET = [("median_flow", 2), ("p90_flow", 1), ("overdue_share", 4), ("urgent_overdue_share", 4), ("mean_wait", 2)]

# ---------------------------------------------------------------- RQ1 decomposition
STEPS = [("P0 random - P1 S-DABT a=0.5", "P0 random by history", S05),
         ("suitability: P1 a=0 - P1 a=0.5", S0, S05),
         ("selection: P1 a=0 FIFO - P1 a=0 model", S0F, S0),
         ("criterion form: P2 b=0 - P1 a=0 FIFO", P2(0.0, 0.0), S0F),
         ("uncertainty: P2 b=0.5 - P2 b=0", P2(0.5, 0.0), P2(0.0, 0.0)),
         ("uncertainty: P2 b=1 - P2 b=0", P2(1.0, 0.0), P2(0.0, 0.0)),
         ("total: P2 b=0.5 - P1 S-DABT a=0.5", P2(0.5, 0.0), S05),
         ("total: P2 b=0.5 - P1 S-DABT a=0", P2(0.5, 0.0), S0)]
rows = []
for blk, mask in BLOCKS.items():
    for name, a, b in STEPS:
        r = {"block": blk, "comparison": name}
        for m, k in MET:
            mean, h = ci(paired(a, b, m, mask))
            r[m], r[m + " ci95"] = mean, h
        rows.append(r)
dec = pd.DataFrame(rows)
dec.to_csv(RES / "v7_rq1_decomposition.csv", index=False)
print("RQ1  Decomposition of differences (paired, mean ±95 % CI half-width)")
for blk in BLOCKS:
    t = dec[dec["block"] == blk].set_index("comparison")
    print(f"\n  {blk}")
    print(pd.DataFrame({m: [fmt(t.loc[c, m], t.loc[c, m + ' ci95'], k) for c in t.index] for m, k in MET},
                       index=t.index).to_string())

# levels for orientation
lev = df[df["policy"].isin([S05, S0, P2(0.5, 0.0)])].groupby(["capacity", "sigma", "policy"])[
    ["median_flow", "p90_flow", "overdue_share", "urgent_overdue_share", "utilization", "waited_share"]].mean()
print("\n  Levels (means):"); print(lev.round(3).to_string())

# RQ1 conditions: P2 beta=0.5, w=0 vs S-DABT alpha=0.5 and alpha=0, by each factor (base block) + congested block
rows = []
for ref in (S05, S0):
    for fac in ["sigma", "load", "history", "labels"]:
        for lv in sorted(df.loc[BASE, fac].unique(), key=str):
            mask = BASE & (df[fac] == lv)
            r = {"reference": ref, "factor": fac, "level": lv}
            for m, k in MET[:4]:
                mean, h = ci(paired(P2(0.5, 0.0), ref, m, mask))
                r[m], r[m + " ci95"] = mean, h
            rows.append(r)
    for (s, lv) in [(2.13, 1.0)]:
        for cap in (1.0, 0.35):
            mask = (df["sigma"] == s) & (df["load"] == lv) & (df["capacity"] == cap)
            r = {"reference": ref, "factor": "capacity (sigma 2.13, load 1)", "level": cap}
            for m, k in MET[:4]:
                mean, h = ci(paired(P2(0.5, 0.0), ref, m, mask))
                r[m], r[m + " ci95"] = mean, h
            rows.append(r)
cond = pd.DataFrame(rows)
cond.to_csv(RES / "v7_rq1_conditions.csv", index=False)
print("\nRQ1  P2 (beta 0.5, w 0) minus S-DABT, by condition (base block unless stated)")
for ref in (S05, S0):
    t = cond[cond["reference"] == ref]
    print(f"\n  reference {ref}")
    print(pd.DataFrame({m: [fmt(r[m], r[m + ' ci95'], k) for _, r in t.iterrows()] for m, k in MET[:4]},
                       index=[f"{r.factor} = {r.level}" for _, r in t.iterrows()]).to_string())

# ---------------------------------------------------------------- RQ2 urgency
rows = []
for blk, bmask in BLOCKS.items():
    for lab in ("perfect", "trained", "zero-shot"):
        mask = bmask & (df["labels"] == lab)
        for b in (0.0, 0.5, 1.0):
            for w in (2.0, 5.0):
                for uf in (False, True):
                    r = {"block": blk, "labels": lab, "beta": b, "w": w, "urgent_first": uf}
                    for m in ["urgent_overdue_share", "urgent_median_flow", "overdue_share", "p90_flow"]:
                        mean, h = ci(paired(P2(b, w, uf), P2(b, 0.0), m, mask))
                        r[m], r[m + " ci95"] = mean, h
                    rows.append(r)
urg = pd.DataFrame(rows)
urg.to_csv(RES / "v7_rq2_urgency.csv", index=False)
print("\nRQ2  Effect of the urgency weight vs w = 0 (same beta), paired; urgent overdue share in p.p.")
base_share = df[df["policy"] == P2(0.5, 0.0)].groupby(["capacity", "labels"])["urgent_overdue_share"].mean()
print("  level of urgent overdue share at beta 0.5, w 0:", (100 * base_share).round(1).to_dict())
t = urg[urg["beta"] == 0.5].copy()
t["urgent overdue (p.p.)"] = [fmt(100 * a, 100 * b) for a, b in zip(t["urgent_overdue_share"], t["urgent_overdue_share ci95"])]
t["overdue all (p.p.)"] = [fmt(100 * a, 100 * b) for a, b in zip(t["overdue_share"], t["overdue_share ci95"])]
t["P90 (days)"] = [fmt(a, b, 1) for a, b in zip(t["p90_flow"], t["p90_flow ci95"])]
print(t[["block", "labels", "w", "urgent_first", "urgent overdue (p.p.)", "overdue all (p.p.)", "P90 (days)"]]
      .to_string(index=False))

# share of the perfect-label effect kept with text labels (value of information), beta 0.5, w 5, urgent-first
print("\n  Share of the perfect-label effect kept (beta 0.5, w 5, urgent-first):")
for blk in BLOCKS:
    s = urg[(urg["block"] == blk) & (urg["beta"] == 0.5) & (urg["w"] == 5.0) & urg["urgent_first"]].set_index("labels")[
        "urgent_overdue_share"]
    print(f"   {blk}: trained {s['trained'] / s['perfect']:.0%}, zero-shot {s['zero-shot'] / s['perfect']:.0%}")

# ---------------------------------------------------------------- RQ3 Pareto
means = df.groupby(SC + ["policy"])[CRIT].mean().reset_index()
par = []
for key, g in means.groupby(SC):
    V = g[CRIT].values
    nd = [not any((V[j] <= V[i]).all() and (V[j] < V[i]).any() for j in range(len(V))) for i in range(len(V))]
    g = g.assign(nondominated=nd)
    out = {}
    for ref in (S05, S0):
        sd = g[g["policy"] == ref][CRIT].values[0]
        dom = g[(g[CRIT].values <= sd).all(axis=1) & (g[CRIT].values < sd).any(axis=1)]
        out[ref] = ", ".join(dom["policy"])
    par.append(g.assign(dominating_sdabt_05=out[S05], dominating_sdabt_0=out[S0]))
par = pd.concat(par)
par.to_csv(RES / "v7_rq3_pareto.csv", index=False)
print("\nRQ3  Pareto set over (overdue share, P90, urgent overdue share), scenario means")
for blk, cap in [("base", 1.0), ("congested", 0.35)]:
    p = par[par["capacity"] == cap]
    n = p.drop_duplicates(SC).shape[0]
    for ref in (S05, S0):
        st = p[p["policy"] == ref]
        print(f"  {blk}: {ref} non-dominated in {int(st['nondominated'].sum())} of {n} scenarios")
    print(f"  {blk}: mean size of the Pareto set {p.groupby(SC)['nondominated'].sum().mean():.1f} of 20 policies")
fc = par[par["nondominated"]].groupby(["capacity", "policy"]).size().unstack(0).fillna(0).astype(int)
fc.columns = [f"capacity {c}" for c in fc.columns]
fc = fc.sort_values(fc.columns[-1], ascending=False)
fc.to_csv(RES / "v7_rq3_front_count.csv")
print("\n  How often each policy is in the Pareto set (base: of 24, congested: of 6):"); print(fc.to_string())
print("\nWritten: results/v7_rq1_decomposition.csv, v7_rq1_conditions.csv, v7_rq2_urgency.csv, v7_rq3_pareto.csv, "
      "v7_rq3_front_count.csv")
