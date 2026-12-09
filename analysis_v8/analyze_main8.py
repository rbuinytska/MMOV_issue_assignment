"""Model v8: analysis of the final main experiment results/v8_main_runs.csv (analysis_v8/main8.py).

Paired differences to the original S-DABT (labels none) in the same slot level and replication (common random
numbers), mean with 95 % t interval.
  validation  history-like policy against the cleaned data
  RQ1         effect of urgency at E = 0 and its price; greedy benchmark; trade-off curve along E
  RQ2         decomposition of the text effect: random flags (earlier start of 7.5 % of issues, no information) +
              information; share of the perfect-label information kept by text labels (bootstrap over replications)

Usage:  python analysis_v8/analyze_main8.py [median]
Output: results/v8_main_effects.csv, v8_main_levels.csv, v8_main_information.csv, v8_main_output.txt
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SUFFIX = "_median" if len(sys.argv) > 1 and sys.argv[1] == "median" else ""     # main: mean estimates as S-DABT
df = pd.read_csv(RES / f"v8_main{SUFFIX}_runs.csv")
df["point"] = np.where(df.policy == "history", "history", np.where(df.policy == "greedy", "greedy",
                       np.where(df.E.notna(), "E=" + df.E.map("{:g}".format), "none")))
MET = ["urgent_overdue_share", "normal_overdue_share", "overdue_share", "urgent_mean_wait", "mean_flow",
       "median_flow", "mean_value"]
LABS = ["random", "zero-shot", "trained", "perfect"]
CAPS = sorted(df.capacity.unique(), reverse=True)
SLOTS = {c: int(df.loc[df.capacity == c, "slots"].iloc[0]) for c in CAPS}
out = []


def say(s=""):
    print(s); out.append(s)


def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


# ---- validation ----
sys.path.insert(0, str(ROOT / "analysis_v8"))
sys.path.insert(0, str(ROOT / "analysis_v6"))
try:
    import sim8
    from common import load_v5
    u = load_v5()["train"].drop_duplicates("number")["days"]
    u = u[u <= sim8.THR]
    data = {"mean": u.mean(), "median": u.median(), "above L": (u > sim8.L).mean(), "p90": u.quantile(0.9)}
except Exception as e:                              # data file missing: validation line from the journal
    data = None
    print("validation data not available:", e)
h = df[(df.policy == "history") & (df.capacity == 1.0)]
say("Validation (47 slots, history-like policy, per-pair empirical service) against the cleaned data")
if data:
    say(f"  data      mean {data['mean']:.1f} d, median {data['median']:.1f} d, 90th pct {data['p90']:.1f} d, above L {data['above L']:.1%}")
say(f"  simulated mean {h.mean_flow.mean():.1f} d, median {h.median_flow.mean():.1f} d, 90th pct {h.p90_flow.mean():.1f} d, "
    f"above L {h.overdue_share.mean():.1%} (30 replications)")

# ---- levels ----
lev = df.groupby(["capacity", "labels", "point"])[MET + ["utilization", "mean_service", "mean_wait"]].mean().reset_index()
lev["slots"] = lev.capacity.map(SLOTS)
lev.to_csv(RES / f"v8_main{SUFFIX}_levels.csv", index=False)
say("\nLevels of the original S-DABT and of the history-like policy")
for cap in CAPS:
    for lab in ("none", "history"):
        r = lev[(lev.capacity == cap) & (lev.labels == lab)].iloc[0]
        say(f"  {SLOTS[cap]:3d} slots {lab:8s} urgent overdue {r.urgent_overdue_share:.1%}, other {r.normal_overdue_share:.1%}, "
            f"mean flow {r.mean_flow:.1f} d (service {r.mean_service:.1f}, wait {r.mean_wait:.1f}), utilization {r.utilization:.2f}, "
            f"value {r.mean_value:.4f}")

# ---- paired effects ----
ref = df[df.labels == "none"].set_index(["capacity", "rep"])
rows = []
for (cap, lab, pt), g in df[~df.labels.isin(["none", "history"])].groupby(["capacity", "labels", "point"]):
    g = g.set_index(["capacity", "rep"])
    r = {"capacity": cap, "slots": SLOTS[cap], "labels": lab, "point": pt}
    for m in MET:
        r[m], r[m + " ci95"] = ci(g[m] - ref.loc[g.index, m])
    rows.append(r)
eff = pd.DataFrame(rows)
eff.to_csv(RES / f"v8_main{SUFFIX}_effects.csv", index=False)


def pp(r, m):
    return f"{100 * r[m]:+5.1f} ±{100 * r[m + ' ci95']:.1f}"


say("\nRQ1  E = 0, difference to the original S-DABT (pp; value per issue), 95 % CI")
for cap in CAPS:
    say(f"  {SLOTS[cap]} slots")
    for lab in LABS + ["all"]:
        for pt in ("E=0", "greedy"):
            t = eff[(eff.capacity == cap) & (eff.labels == lab) & (eff.point == pt)]
            if len(t):
                r = t.iloc[0]
                say(f"    {lab:9s} {pt:6s} urgent {pp(r, 'urgent_overdue_share')}, other {pp(r, 'normal_overdue_share')}, "
                    f"value {r.mean_value:+.4f} ±{r['mean_value ci95']:.4f} ({100 * r.mean_value / lev[(lev.capacity == cap) & (lev.labels == 'none')].mean_value.iloc[0]:+.1f} %)")
say("\nGreedy - epsilon (E = 0), paired")
for cap in CAPS:
    for lab in LABS:
        a = df[(df.capacity == cap) & (df.labels == lab) & (df.point == "greedy")].set_index("rep")
        b = df[(df.capacity == cap) & (df.labels == lab) & (df.point == "E=0")].set_index("rep")
        m1, h1 = ci(a.urgent_overdue_share - b.loc[a.index, "urgent_overdue_share"])
        m2, h2 = ci(a.normal_overdue_share - b.loc[a.index, "normal_overdue_share"])
        m3, h3 = ci(a.mean_value - b.loc[a.index, "mean_value"])
        say(f"  {SLOTS[cap]:3d} slots {lab:9s}: urgent {100 * m1:+.1f} ±{100 * h1:.1f} pp, other {100 * m2:+.1f} ±{100 * h2:.1f} pp, "
            f"value {m3:+.4f} ±{h3:.4f}")

say("\nRQ1  Trade-off curve (levels): E: urgent overdue / S-DABT value per issue; (dom) = dominated on the curve")
CURVE = ["E=0", "E=0.5", "E=1", "E=2", "E=4", "E=8"]
for cap in CAPS:
    s = lev[(lev.capacity == cap) & (lev.labels == "none")].iloc[0]
    for lab in LABS:
        g = lev[(lev.capacity == cap) & (lev.labels == lab) & lev.point.isin(CURVE)].copy()
        g["o"] = g.point.map(CURVE.index); g = g.sort_values("o")
        V = np.c_[-g.mean_value.values, g.urgent_overdue_share.values]
        nd = [not any((V[j] <= V[i]).all() and (V[j] < V[i]).any() for j in range(len(V))) for i in range(len(V))]
        say(f"  {SLOTS[cap]:3d} {lab:9s} " + "  ".join(f"{p[2:]}:{100 * u_:.1f}%/{v:.4f}{'' if k else '(dom)'}"
                                                 for p, u_, v, k in zip(g.point, g.urgent_overdue_share, g.mean_value, nd))
            + f"  inf:{100 * s.urgent_overdue_share:.1f}%/{s.mean_value:.4f}")
    for pt in ("E=0", "E=2"):
        r = lev[(lev.capacity == cap) & (lev.labels == "all") & (lev.point == pt)].iloc[0]
        say(f"  {SLOTS[cap]:3d} all {pt}: urgent {100 * r.urgent_overdue_share:.1f}%, other {100 * r.normal_overdue_share:.1f}%, value {r.mean_value:.4f}")

# ---- RQ2: information ----
say("\nRQ2  Reduction of urgent overdue at E = 0 (pp vs S-DABT): random flags = earlier start without information;"
    " information = text - random; share of the perfect-label information kept = (random - text) / (random - perfect)")
rows = []
for cap in CAPS:
    get = lambda lab: df[(df.capacity == cap) & (df.labels == lab) & (df.point == "E=0")].set_index("rep").urgent_overdue_share
    n0 = df[(df.capacity == cap) & (df.labels == "none")].set_index("rep").urgent_overdue_share
    rnd, per = get("random"), get("perfect")
    for lab in ("zero-shot", "trained"):
        a = get(lab)
        rng = np.random.default_rng(0); reps = n0.index.values; bs = []
        for _ in range(4000):
            s = rng.choice(reps, len(reps))
            den = (rnd[s] - per[s]).mean()
            bs.append((rnd[s] - a[s]).mean() / den if den > 0 else np.nan)
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        mi, hi_i = ci(rnd - a)
        rows.append({"capacity": cap, "slots": SLOTS[cap], "labels": lab,
                     "random effect (pp)": -100 * (n0 - rnd).mean(), "text effect (pp)": -100 * (n0 - a).mean(),
                     "perfect effect (pp)": -100 * (n0 - per).mean(), "information (pp)": -100 * mi,
                     "information ci95 (pp)": 100 * hi_i, "share kept": (rnd - a).mean() / (rnd - per).mean(),
                     "share kept lo": lo, "share kept hi": hi})
voi = pd.DataFrame(rows)
voi.to_csv(RES / f"v8_main{SUFFIX}_information.csv", index=False)
for _, r in voi.iterrows():
    say(f"  {r.slots:3d} slots {r.labels:9s}: random {r['random effect (pp)']:+.1f}, text {r['text effect (pp)']:+.1f}, "
        f"perfect {r['perfect effect (pp)']:+.1f}; information {r['information (pp)']:+.1f} ±{r['information ci95 (pp)']:.1f}; "
        f"share kept {r['share kept']:.0%} [{r['share kept lo']:.0%}, {r['share kept hi']:.0%}]")
say("\nWritten: results/v8_main_effects.csv, v8_main_levels.csv, v8_main_information.csv, v8_main_output.txt")
(RES / f"v8_main{SUFFIX}_output.txt").write_text("\n".join(out) + "\n")
