"""Model v6, step 5: what the errors of the urgency classifier cost (analogue of section 9e of notebook v5).

The planner sees urgency only through a labelling with confusion matrix M[true, predicted] (training period).
Load and demand the planner sees are split by PREDICTED urgency; the plan routes predicted-urgent issues.
Truly urgent issues predicted normal follow the normal routing. Handling time depends on type only, so the
total time does not change; only the time of truly urgent issues does.

Exam as in step 3: 200 half-splits; plans from half A, urgent time judged by the medians of half B.

Usage:  python analysis_v6/step5_urgency_cost.py   (needs results/v6_urgency_predictions.csv from step 4)
Output: results/v6_urgency_cost.csv
"""
import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import B_INT, ROOT, URG, Model, compromise, eps_constraint, load_v5, payoff  # noqa: E402

GAMMA, N_SPLITS, BIG = 0.8, 200, 1e9

ns = load_v5()
model = Model(ns["train"], ns["people"], ns["TYPES"], ns["n_quarters"])
K, n, types = model.K, model.n, model.types
cells = {(j, i): model.train[(model.train["assignee"] == j) & (model.train["type"] == i)]["days"].values for (j, i) in model.E}

# ---- labellings: confusion matrices M[true, predicted] over (N, S), training period ----
ev = pd.read_csv(ROOT / "results" / "v6_urgency_predictions.csv", parse_dates=["created"])
tr = ev[(ev["created"] >= ns["TRAIN_START"]) & (ev["created"] < ns["TRAIN_END"])]
base_rate = tr["urgent"].mean()
cut = np.quantile(tr["p_urgent"], 1 - base_rate)          # top share = training base rate


def conf(pred):
    m = pd.crosstab(tr["urgent"], pred).reindex(index=[False, True], columns=[False, True]).fillna(0).values
    return m / m.sum(axis=1, keepdims=True)


LABELLINGS = {
    "perfect labels": np.eye(2),
    "classifier, threshold 0.5": conf(tr["p_urgent"] >= 0.5),
    f"classifier, top {base_rate:.0%} of scores": conf(tr["p_urgent"] >= cut),
    "no information (random)": np.array([[1 - base_rate, base_rate], [1 - base_rate, base_rate]]),
}
if "p_trained" in tr:                                      # step 6: trained classifier, out-of-fold scores
    cut_t = np.quantile(tr["p_trained"], 1 - base_rate)
    LABELLINGS[f"trained classifier, top {base_rate:.0%}"] = conf(tr["p_trained"] >= cut_t)
for name, M in LABELLINGS.items():
    print(f"{name:32s} P(pred S | true S) = {M[1, 1]:.2f}, P(pred S | true N) = {M[0, 1]:.3f}")

# true urgent demand per type and true urgent actual load per cell
idx = {k: t for t, k in enumerate(K)}
a_true = model.a
bS = {i: sum(a_true[idx[(j, i2, 'S')]] for (j, i2) in model.E if i2 == i) for i in types}


def predicted_model(M):
    """Copy of the model whose load is split by predicted urgency."""
    m2 = copy.copy(model)
    a2 = np.zeros(n)
    for (j, i) in model.E:
        aN, aS = a_true[idx[(j, i, 'N')]], a_true[idx[(j, i, 'S')]]
        a2[idx[(j, i, 'N')]] = aN * M[0, 0] + aS * M[1, 0]
        a2[idx[(j, i, 'S')]] = aN * M[0, 1] + aS * M[1, 1]
    m2.a = a2
    return m2


def plans(m2, c_vec, L, U):
    cons = m2.constraints()
    F = m2.criteria(L, U, c=c_vec)
    table, _ = payoff(m2, F, cons=cons)
    ideal, nadir = table.iloc[:4].min().values, table.iloc[:4].max().values
    rng_ = np.maximum(nadir - ideal, 1e-9)
    r = eps_constraint(m2, [F[3], F[1], F[2], F[0]], (250 + 1e-6, BIG, BIG), rng_[[3, 1, 2, 0]], cons=cons)
    out = {"urgent reliable, risk <= 250": eps_constraint(m2, F, (250 + 1e-6, BIG, r[0][0] + 1e-6), rng_, cons=cons)[1],
           "compromise (equal weights)": compromise(m2, F, ideal, rng_, cons=cons)[1]}
    return {k: m2.a + v[:n] - v[n:] for k, v in out.items()}


def urgent_time(x, M, c_vec):
    """Time of TRULY urgent issues: those predicted r follow the plan's shares for (type, r)."""
    total = 0.0
    for i in types:
        for r_i, r in enumerate(URG):
            ks = [idx[(j, i2, r)] for (j, i2) in model.E if i2 == i]
            share = x[ks] / max(x[ks].sum(), 1e-12)
            total += bS[i] * M[1, r_i] * float(share @ c_vec[ks])
    return total


def actual_urgent_time(c_vec):
    return float((a_true * model.S * c_vec).sum())


def intervals_from(cell_values, rng):
    low, high = {}, {}
    for key, v in cell_values.items():
        meds = np.median(rng.choice(v, size=(B_INT, len(v)), replace=True), axis=1)
        low[key], high[key] = np.quantile(meds, [(1 - GAMMA) / 2, (1 + GAMMA) / 2])
    return model.cell_vector(low), model.cell_vector(high)


# check: with perfect labels on all data the urgent saving must equal the plan's own value
L0, U0 = model.intervals(GAMMA, 11)
p0 = plans(predicted_model(np.eye(2)), model.c, L0, U0)
print("\nCheck, all data, perfect labels, urgent saving (medians):",
      {k: f"{1 - urgent_time(x, np.eye(2), model.c) / actual_urgent_time(model.c):.1%}" for k, x in p0.items()})

models = {name: predicted_model(M) for name, M in LABELLINGS.items()}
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
    base = actual_urgent_time(c_b)
    for lab, M in LABELLINGS.items():
        for plan, x in plans(models[lab], c_a, L, U).items():
            rec.append({"split": s, "labels": lab, "plan": plan, "urgent saving": 1 - urgent_time(x, M, c_b) / base})

df = pd.DataFrame(rec)
summ = df.groupby(["plan", "labels"])["urgent saving"].agg(
    mean="mean", median="median", p5=lambda x: np.percentile(x, 5), p95=lambda x: np.percentile(x, 95)) * 100
summ = summ.reindex(pd.MultiIndex.from_product([sorted(df["plan"].unique()), list(LABELLINGS)]))
print(f"\nSaving of the time of truly urgent issues on unseen halves (%), {N_SPLITS} splits:")
print(summ.round(1).to_string())
med = df.groupby(["plan", "labels"])["urgent saving"].median().unstack()
share = (med.div(med["perfect labels"], axis=0) * 100).round(0)
print("\nShare of the perfect-label urgent saving that is kept (median, %):")
print(share[list(LABELLINGS)].to_string())
summ.round(2).to_csv(ROOT / "results" / "v6_urgency_cost.csv")
print("\nWritten: results/v6_urgency_cost.csv")
