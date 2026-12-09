"""Model v8: analysis of results/v8_runs.csv by research question (docs/model_v8.md).

Paired differences to the original S-DABT (labels none) in the same capacity and replication (common random numbers),
mean with 95 % t confidence interval.
RQ1  effect of text-derived urgency on urgent issues and its price for the others, along the epsilon level (relative lam, absolute E days per urgent issue).
RQ2  dependence on classifier quality and capacity: share of the perfect-label effect kept by text labels.

Usage:  python analysis_v8/analyze8.py
Output: results/v8_rq1_effects.csv, results/v8_rq2_value_of_information.csv, results/v8_tradeoff.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
df = pd.read_csv(RES / "v8_runs.csv")
if "eps_days" not in df:
    df["eps_days"] = np.nan
# one label per policy point: relative level lam, or absolute epsilon E days per urgent issue
df["point"] = np.where(df["eps_days"].notna(), "E=" + df["eps_days"].map("{:g}".format), "lam=" + df["lam"].map("{:g}".format))
# curve order by allowed extra delay of urgent issues: lam 0 = E 0, ..., lam 1 = no urgency constraint (E infinite)
CURVE = {"lam=0": 0.0, "E=0.5": 0.5, "E=1": 1.0, "E=2": 2.0, "E=4": 4.0, "E=8": 8.0, "lam=1": np.inf}
pd.set_option("display.width", 220)
MET = ["urgent_overdue_share", "urgent_mean_wait", "normal_overdue_share", "normal_median_flow", "overdue_share",
       "median_flow", "mean_value"]
LABS = ["zero-shot", "trained", "perfect"]


def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


ref = df[df["labels"] == "none"].set_index(["capacity", "rep"])
rows = []
for (cap, lab, pt), g in df[df["labels"] != "none"].groupby(["capacity", "labels", "point"]):
    d = g.set_index(["capacity", "rep"])[MET] - ref.loc[g.set_index(["capacity", "rep"]).index, MET]
    r = {"capacity": cap, "labels": lab, "point": pt, "lam": g["lam"].iloc[0], "eps_days": g["eps_days"].iloc[0]}
    for m in MET:
        r[m], r[m + " ci95"] = ci(d[m])
    rows.append(r)
eff = pd.DataFrame(rows)
eff.to_csv(RES / "v8_rq1_effects.csv", index=False)

lev = df.groupby(["capacity", "labels", "point"])[MET + ["mean_wait", "utilization"]].mean().reset_index()
lev["E"] = lev["point"].map(CURVE)
lev.to_csv(RES / "v8_tradeoff.csv", index=False)
print("Levels of the original S-DABT (labels none), means over replications:")
print(lev[lev["labels"] == "none"].set_index("capacity")[["urgent_overdue_share", "normal_overdue_share", "overdue_share",
                                                           "median_flow", "mean_wait", "utilization"]].round(3).to_string())


def pp(m, h):
    return f"{100 * m:+.1f} ±{100 * h:.1f}"


print("\nRQ1  Difference to the original S-DABT (p.p. for shares, days for times), paired, 95 % CI")
for cap in sorted(df["capacity"].unique(), reverse=True):
    t = eff[eff["capacity"] == cap]
    print(f"\n  capacity {cap} ({int(df.loc[df.capacity == cap, 'slots'].iloc[0])} slots)")
    out = pd.DataFrame({
        "urgent overdue (pp)": [pp(r["urgent_overdue_share"], r["urgent_overdue_share ci95"]) for _, r in t.iterrows()],
        "urgent wait (d)": [f"{r['urgent_mean_wait']:+.1f} ±{r['urgent_mean_wait ci95']:.1f}" for _, r in t.iterrows()],
        "normal overdue (pp)": [pp(r["normal_overdue_share"], r["normal_overdue_share ci95"]) for _, r in t.iterrows()],
        "normal median (d)": [f"{r['normal_median_flow']:+.2f} ±{r['normal_median_flow ci95']:.2f}" for _, r in t.iterrows()],
        "value f1/issue": [f"{r['mean_value']:+.4f} ±{r['mean_value ci95']:.4f}" for _, r in t.iterrows()]},
        index=[f"{r.labels:9s} {r.point}" for _, r in t.iterrows()])
    print(out.to_string())

# RQ1 trade-off curve along lam: levels (S-DABT objective value per issue vs urgent overdue share) and non-dominance
print("\nRQ1  Trade-off curve (means) from E = 0 (lam 0) to no urgency constraint (lam 1): S-DABT value per issue (max)"
      " vs urgent overdue share (min); (dom) = dominated on the curve")
for cap in sorted(df["capacity"].unique(), reverse=True):
    for lab in LABS:
        g = lev[(lev["capacity"] == cap) & (lev["labels"] == lab) & lev["E"].notna()].sort_values("E")
        V = np.c_[-g["mean_value"].values, g["urgent_overdue_share"].values]
        nd = [not any((V[j] <= V[i]).all() and (V[j] < V[i]).any() for j in range(len(V))) for i in range(len(V))]
        pts = "  ".join(f"{l}:{100 * u:.1f}%/{v:.4f}{'' if k else '(dom)'}"
                        for l, u, v, k in zip(g["point"], g["urgent_overdue_share"], g["mean_value"], nd))
        print(f"  cap {cap:<4} {lab:9s} {pts}")
    s = lev[(lev["capacity"] == cap) & (lev["labels"] == "none")].iloc[0]
    print(f"  cap {cap:<4} S-DABT    urgent overdue {100 * s['urgent_overdue_share']:.1f}%, value {s['mean_value']:.4f}")

# RQ2: value of information = reduction of urgent overdue share by text labels / by perfect labels (same lam, capacity)
rows = []
for (cap, pt), g in eff[eff["point"] == "lam=0"].groupby(["capacity", "point"]):
    lam = 0.0
    g = g.set_index("labels")
    per = g.loc["perfect", "urgent_overdue_share"]
    for lab in ("zero-shot", "trained"):
        # paired ratio over replications is unstable; ratio of means with a bootstrap over replications
        a = df[(df.capacity == cap) & (df.labels == lab) & (df.point == pt)].set_index("rep")["urgent_overdue_share"]
        p = df[(df.capacity == cap) & (df.labels == "perfect") & (df.point == pt)].set_index("rep")["urgent_overdue_share"]
        n0 = df[(df.capacity == cap) & (df.labels == "none")].set_index("rep")["urgent_overdue_share"]
        rng = np.random.default_rng(0); reps = n0.index.values; bs = []
        for _ in range(2000):
            s = rng.choice(reps, len(reps))
            den = (n0[s] - p[s]).mean()
            bs.append((n0[s] - a[s]).mean() / den if den > 0 else np.nan)
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        rows.append({"capacity": cap, "lam": lam, "labels": lab, "perfect effect (pp)": -100 * per,
                     "text effect (pp)": -100 * g.loc[lab, "urgent_overdue_share"],
                     "share kept": (n0 - a).mean() / (n0 - p).mean(), "share kept lo": lo, "share kept hi": hi})
voi = pd.DataFrame(rows)
voi.to_csv(RES / "v8_rq2_value_of_information.csv", index=False)
print("\nRQ2  Share of the perfect-label reduction of urgent overdue issues kept by text labels (bootstrap 95 % interval)")
v = voi[voi["lam"] == 0.0].copy()
v["share kept"] = [f"{a:.0%} [{b:.0%}, {c:.0%}]" for a, b, c in zip(v["share kept"], v["share kept lo"], v["share kept hi"])]
print(v[["capacity", "labels", "perfect effect (pp)", "text effect (pp)", "share kept"]].round({"perfect effect (pp)": 1, "text effect (pp)": 1}).to_string(index=False))
print("\nWritten: results/v8_rq1_effects.csv, v8_rq2_value_of_information.csv, v8_tradeoff.csv")
