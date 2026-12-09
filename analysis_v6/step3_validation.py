"""Model v6, step 3: plans of the Pareto front judged on issues the plan has not seen (half-split, as in v5 7c/7d).

In every split the issues of each cell are divided at random into halves A and B. From half A: medians,
intervals (gamma = 0.8), payoff table and five plans. Each plan is judged by the medians of half B:
  promised  = time saving judged by half A (what the plan expects),
  delivered = time saving judged by half B,
  urgent    = saving of the expected time of urgent issues judged by half B.

Usage:  python analysis_v6/step3_validation.py
Output: results/v6_validation_halfsplit.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, B_INT, Model, compromise, eps_constraint, load_v5, payoff  # noqa: E402

GAMMA = 0.8
N_SPLITS = 200
BIG = 1e9

ns = load_v5()
model = Model(ns["train"], ns["people"], ns["TYPES"], ns["n_quarters"])
cons = model.constraints()
a, S = model.a, model.S
cells = {(j, i): model.train[(model.train["assignee"] == j) & (model.train["type"] == i)]["days"].values for (j, i) in model.E}


def plans_from(c_vec, L, U):
    """The five plans built from one set of parameters; returns {name: v}."""
    F = model.criteria(L, U, c=c_vec)
    table, payoff_plans = payoff(model, F, cons=cons)
    ideal = table.iloc[:4].min().values
    nadir = table.iloc[:4].max().values
    rng_ = np.maximum(nadir - ideal, 1e-9)
    out = {"min time (v5 model)": payoff_plans[0]}
    for name, eps in [("risk <= 0", (0, BIG, BIG)), ("risk <= 250", (250, BIG, BIG))]:
        out[name] = eps_constraint(model, F, tuple(e + 1e-6 for e in eps), rng_, cons=cons)[1]
    for name, risk in [("urgent reliable, risk <= 0", 0), ("urgent reliable, risk <= 250", 250)]:
        # lexicographic: min f4 under f2 <= risk, then min f1 keeping f4 at that minimum
        r = eps_constraint(model, [F[3], F[1], F[2], F[0]], (risk + 1e-6, BIG, BIG), rng_[[3, 1, 2, 0]], cons=cons)
        out[name] = eps_constraint(model, F, (risk + 1e-6, BIG, r[0][0] + 1e-6), rng_, cons=cons)[1]
    out["compromise (equal weights)"] = compromise(model, F, ideal, rng_, cons=cons)[1]
    return out


def saving(v, c_vec, mask=None):
    x = a + v[:model.n] - v[model.n:]
    m = np.ones_like(a) if mask is None else mask
    return 1 - (c_vec * x * m).sum() / (c_vec * a * m).sum()


def intervals_from(cell_values, rng):
    low, high = {}, {}
    for key, v in cell_values.items():
        meds = np.median(rng.choice(v, size=(B_INT, len(v)), replace=True), axis=1)
        low[key], high[key] = np.quantile(meds, [(1 - GAMMA) / 2, (1 + GAMMA) / 2])
    return model.cell_vector(low), model.cell_vector(high)


# sanity check on all data: the compromise must equal step 2 (f1 = 777.1)
L0, U0 = model.intervals(GAMMA, 11)
full = plans_from(model.c, L0, U0)
print("All training data, promised time saving:",
      {k: f"{saving(v, model.c):.1%}" for k, v in full.items()})

rng = np.random.default_rng(7)
rec = []
for s in range(N_SPLITS):
    half_a, half_b = {}, {}
    for key, v in cells.items():
        v = rng.permutation(v); h = (len(v) + 1) // 2
        half_a[key], half_b[key] = v[:h], v[h:]
    c_a = model.cell_vector({k: np.median(v) for k, v in half_a.items()})
    c_b = model.cell_vector({k: np.median(v) for k, v in half_b.items()})
    L, U = intervals_from(half_a, rng)
    for name, v in plans_from(c_a, L, U).items():
        rec.append({"split": s, "plan": name, "promised": saving(v, c_a), "delivered": saving(v, c_b),
                    "urgent delivered": saving(v, c_b, S), "moved": float(v[model.n:].sum())})

df = pd.DataFrame(rec)
order = list(full)
summary = df.groupby("plan").agg(
    promised=("promised", "mean"),
    delivered_mean=("delivered", "mean"),
    delivered_median=("delivered", "median"),
    delivered_p5=("delivered", lambda x: np.percentile(x, 5)),
    delivered_p95=("delivered", lambda x: np.percentile(x, 95)),
    urgent_median=("urgent delivered", "median"),
    urgent_p5=("urgent delivered", lambda x: np.percentile(x, 5)),
    moved=("moved", "mean"),
).reindex(order)
base = df[df["plan"] == "min time (v5 model)"].set_index("split")["delivered"]
summary["not worse than v5 model (% splits)"] = [
    (df[df["plan"] == p].set_index("split")["delivered"] >= base - 1e-9).mean() * 100 for p in order]
pct = [c for c in summary.columns if c not in ("moved", "not worse than v5 model (% splits)")]
summary[pct] = summary[pct] * 100
print(f"\nHalf-split exam, {N_SPLITS} splits, gamma = {GAMMA} (savings in %, moved in issues per quarter):")
print(summary.round(1).to_string())
summary.round(2).to_csv(ROOT / "results" / "v6_validation_halfsplit.csv")
print("\nWritten: results/v6_validation_halfsplit.csv")
