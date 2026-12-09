"""Model v6, step 2: Pareto front by the augmented epsilon-constraint method (AUGMECON, Mavrotas 2009)
and a compromise plan (weighted Chebyshev distance to the ideal point).

min f1 - delta * (s2/r2 + s3/r3 + s4/r4)
s.t. f_k + s_k = eps_k (k = 2, 3, 4), s_k >= 0, model constraints.
r_k = range of f_k in the payoff table; the slack term removes weakly efficient solutions.

Usage:  python analysis_v6/step2_pareto.py
Output: results/v6_pareto_front.csv, results/v6_compromise_plan.csv, results/v6_tradeoff_f1_f2.csv, results/v6_tradeoff_f1_f4.csv
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NAMES, ROOT, Model, load_v5, payoff, value  # noqa: E402

GAMMA, SEED = 0.8, 11
DELTA = 1e-3

ns = load_v5()
model = Model(ns["train"], ns["people"], ns["TYPES"], ns["n_quarters"])
L, U = model.intervals(GAMMA, SEED)
F = model.criteria(L, U)
A_eq, b_eq, A_ub, b_ub, bounds = model.constraints()
nv = 2 * model.n

table, _ = payoff(model, F)
ideal = table.iloc[:4].min().values
nadir = table.iloc[:4].max().values          # payoff-table estimate of the nadir point
rng_ = np.maximum(nadir - ideal, 1e-9)
print(f"gamma = {GAMMA}\nideal: {np.round(ideal, 1)}\nnadir (payoff table): {np.round(nadir, 1)}")


def eps_constraint(eps):
    """min f1 with f_k <= eps_k (k=2,3,4); variables [v, s2, s3, s4]."""
    obj = np.r_[F[0][1], -DELTA / rng_[1:]]
    A_eq2 = [np.r_[row, 0, 0, 0] for row in A_eq]
    b_eq2 = list(b_eq)
    for k in (1, 2, 3):                       # f_k + s_k = eps_k  ->  g_k v + s_k = eps_k - const_k
        s = np.zeros(3); s[k - 1] = 1.0
        A_eq2.append(np.r_[F[k][1], s]); b_eq2.append(eps[k - 1] - F[k][0])
    A_ub2 = np.c_[A_ub, np.zeros((len(A_ub), 3))]
    r = linprog(obj, A_ub=A_ub2, b_ub=b_ub, A_eq=np.array(A_eq2), b_eq=np.array(b_eq2),
                bounds=bounds + [(0, None)] * 3, method="highs")
    if not r.success:
        return None
    v = r.x[:nv]
    return [value(f, v) for f in F], v


# epsilon grids: denser where decisions are made (low risk / few moves), up to the payoff-table maximum
grid2 = [0, 50, 100, 250, 500, 1000, 2500, nadir[1]]
grid3 = [0, 2, 4, 8, 12, 16, 24, nadir[2]]
grid4 = [ideal[3], 30, 45, 63.4, 100, nadir[3]]
points = []
for e2, e3, e4 in itertools.product(grid2, grid3, grid4):
    res = eps_constraint((e2 + 1e-6, e3 + 1e-6, e4 + 1e-6))
    if res is not None:
        points.append(res)
print(f"epsilon problems: {len(grid2) * len(grid3) * len(grid4)}, feasible: {len(points)}")

# keep unique non-dominated points
vals = np.round(np.array([p[0] for p in points]), 4)
_, uniq = np.unique(vals, axis=0, return_index=True)
cand = [points[i] for i in sorted(uniq)]
V = np.array([p[0] for p in cand])
nd = [i for i in range(len(V))
      if not any((V[j] <= V[i] + 1e-6).all() and (V[j] < V[i] - 1e-6).any() for j in range(len(V)))]
front = pd.DataFrame(V[nd], columns=NAMES).sort_values(NAMES[0]).reset_index(drop=True)
print(f"non-dominated plans on the front: {len(front)}")

# compromise: min z  s.t.  w_k (f_k - ideal_k) / range_k <= z, equal weights
w = np.ones(4)
obj = np.r_[np.zeros(nv), 1.0]
A_ub_c = [np.r_[row, 0.0] for row in A_ub]
b_ub_c = list(b_ub)
for k in range(4):
    A_ub_c.append(np.r_[w[k] * F[k][1] / rng_[k], -1.0])
    b_ub_c.append(-w[k] * (F[k][0] - ideal[k]) / rng_[k])
r = linprog(obj, A_ub=np.array(A_ub_c), b_ub=np.array(b_ub_c), A_eq=np.c_[A_eq, np.zeros(len(A_eq))], b_eq=b_eq,
            bounds=bounds + [(None, None)], method="highs")
v_c = r.x[:nv]
# second stage: among plans with the same max distance, take an efficient one (min sum of normalised criteria)
g2 = sum(F[k][1] / rng_[k] for k in range(4))
r2 = linprog(np.r_[g2, 0.0], A_ub=np.vstack([A_ub_c, np.r_[np.zeros(nv), 1.0]]), b_ub=np.r_[b_ub_c, r.fun + 1e-9],
             A_eq=np.c_[A_eq, np.zeros(len(A_eq))], b_eq=b_eq, bounds=bounds + [(None, None)], method="highs")
v_c = r2.x[:nv]
comp = [value(f, v_c) for f in F]
print("\nCompromise plan (equal weights, Chebyshev):")
for nm, val, i0, n0 in zip(NAMES, comp, ideal, nadir):
    print(f"  {nm:30s} {val:9.1f}   (ideal {i0:8.1f}, nadir {n0:8.1f})")
actual = [value(f, np.zeros(nv)) for f in F]
print(f"  -> time saving vs actual: {1 - comp[0] / actual[0]:.1%}, urgent worst case {actual[3]:.1f} -> {comp[3]:.1f} days")

plan = model.plan(v_c).unstack("urgency").round(2)
plan["actual N"] = pd.Series(model.a, index=model.plan(v_c).index).unstack("urgency")["N"].round(2)
plan["actual S"] = pd.Series(model.a, index=model.plan(v_c).index).unstack("urgency")["S"].round(2)
moved = (pd.Series(model.a, index=model.plan(v_c).index) - model.plan(v_c)).clip(lower=0)
print("\nCompromise plan, cells that change (issues per quarter):")
chg = (model.plan(v_c) - pd.Series(model.a, index=model.plan(v_c).index)).round(2)
print(chg[chg.abs() > 0.05].to_string())

# two readable 2-D trade-offs (other criteria unconstrained)
def tradeoff(k, grid):
    rows = []
    for e in grid:
        eps = [nadir[1] + 1, nadir[2] + 1, nadir[3] + 1]
        eps[k - 1] = e + 1e-6
        res = eps_constraint(eps)
        if res:
            rows.append({f"eps {NAMES[k].split()[0]}": round(e, 2), **{nm: round(x, 2) for nm, x in zip(NAMES, res[0])},
                         "time saving (%)": round((1 - res[0][0] / actual[0]) * 100, 1)})
    return pd.DataFrame(rows)

t12 = tradeoff(1, [0, 25, 50, 100, 250, 500, 1000, 2000, 3000, nadir[1]])
t14 = tradeoff(3, [ideal[3], 25, 30, 40, 50, 63.4, 80, 100, nadir[3]])
print("\nTrade-off f1 x f2 (risk limited, others free):"); print(t12[[t12.columns[0], NAMES[0], NAMES[1], "time saving (%)"]].to_string(index=False))
print("\nTrade-off f1 x f4 (urgent worst case limited, others free):"); print(t14[[t14.columns[0], NAMES[0], NAMES[3], "time saving (%)"]].to_string(index=False))

front.round(2).to_csv(ROOT / "results" / "v6_pareto_front.csv", index=False)
plan.to_csv(ROOT / "results" / "v6_compromise_plan.csv")
t12.to_csv(ROOT / "results" / "v6_tradeoff_f1_f2.csv", index=False)
t14.to_csv(ROOT / "results" / "v6_tradeoff_f1_f4.csv", index=False)
print("\nWritten: results/v6_pareto_front.csv, v6_compromise_plan.csv, v6_tradeoff_f1_f2.csv, v6_tradeoff_f1_f4.csv")
