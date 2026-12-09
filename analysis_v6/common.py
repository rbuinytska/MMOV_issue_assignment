"""Shared parts of model v6 (docs/model_v6.md): data, variables, criteria, constraints.

Variables: p (added work) then m (removed work) for every index k = (assignee, type, urgency) on an edge;
plan x = a + p - m. Every criterion is written as  const + g . v  with v = [p, m].
"""
import contextlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "MMOV_issue_assignment_v5_local.ipynb"
URGENT_LABELS = {"release-blocker", "deferred-blocker", "type-crash", "type-security"}
URG = ["N", "S"]                         # normal, urgent
B_INT = 200                              # bootstrap repetitions for the intervals (as in v5)
NAMES = ["f1 time (days/quarter)", "f2 worst-case change (days)",
         "f3 moved (issues/quarter)", "f4 urgent worst-case (days)"]


def load_v5():
    cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
    ns = {"ISSUES_FILE": str(ROOT / "data/data/issues/python/cpython/0.parquet"), "PROJECT_DIR": "/dev/null"}
    with contextlib.redirect_stdout(io.StringIO()):
        for i in (3, 5, 7):
            src = cells[i]["source"]
            exec(src if isinstance(src, str) else "".join(src), ns)
    return ns


class Model:
    def __init__(self, train, people, types, n_quarters):
        train = train.copy()
        train["r"] = np.where(train["label_list"].apply(lambda z: bool(URGENT_LABELS & set(z))), "S", "N")
        self.train, self.people, self.types = train, people, types
        raw = pd.crosstab(train["assignee"], train["type"]).reindex(index=people, columns=types).fillna(0)
        edge = raw >= 5
        c = train.pivot_table(index="assignee", columns="type", values="days", aggfunc="median").reindex(index=people, columns=types)
        self.E = [(j, i) for j in people for i in types if edge.loc[j, i]]
        self.K = [(j, i, r) for (j, i) in self.E for r in URG]
        self.n = len(self.K)
        load = train.groupby(["assignee", "type", "r"])["w"].sum() / n_quarters
        self.a = np.array([load.get(k, 0.0) for k in self.K])
        self.c = np.array([c.loc[j, i] for (j, i, r) in self.K])
        self.S = np.array([r == "S" for _, _, r in self.K], dtype=float)

    def intervals(self, level, seed):
        rng = np.random.default_rng(seed)
        low, high = {}, {}
        for (j, i) in self.E:
            v = self.train[(self.train["assignee"] == j) & (self.train["type"] == i)]["days"].values
            meds = np.median(rng.choice(v, size=(B_INT, len(v)), replace=True), axis=1)
            low[(j, i)], high[(j, i)] = np.quantile(meds, [(1 - level) / 2, (1 + level) / 2])
        L = np.array([low[(j, i)] for (j, i, r) in self.K])
        U = np.array([high[(j, i)] for (j, i, r) in self.K])
        return L, U

    def cell_vector(self, per_edge):
        """Dict {(assignee, type): value} -> vector over the variable index K."""
        return np.array([per_edge[(j, i)] for (j, i, r) in self.K])

    def criteria(self, L, U, c=None):
        """List of (const, g) for f1..f4, g over v = [p, m]. c: optional medians over K (default: training)."""
        c = self.c if c is None else c
        a, S, n = self.a, self.S, self.n
        return [
            (float(c @ a), np.r_[c, -c]),
            (0.0, np.r_[U, -L]),
            (0.0, np.r_[np.zeros(n), np.ones(n)]),
            (float((U * S) @ a), np.r_[U * S, -U * S]),
        ]

    def constraints(self):
        K, n = self.K, self.n
        A_eq = []
        for i in self.types:
            for r in URG:
                row = np.array([1.0 if (i2, r2) == (i, r) else 0.0 for (_, i2, r2) in K])
                A_eq.append(np.r_[row, -row])                     # sum_j (p - m) = 0   (demand b_ir)
        A_ub = []
        for j in self.people:
            row = np.array([1.0 if j2 == j else 0.0 for (j2, _, _) in K])
            A_ub.append(np.r_[row, -row])                         # sum (p - m) <= 0    (capacity u_j)
        bounds = [(0, None)] * n + [(0, float(x)) for x in self.a]
        return np.array(A_eq), np.zeros(len(A_eq)), np.array(A_ub), np.zeros(len(A_ub)), bounds

    def plan(self, v):
        x = self.a + v[:self.n] - v[self.n:]
        return pd.Series(x, index=pd.MultiIndex.from_tuples(self.K, names=["assignee", "type", "urgency"]))


def value(f, v):
    return f[0] + f[1] @ v


def payoff(model, F, cons=None):
    """Lexicographic payoff table: rows = criterion minimised; also returns the plans."""
    A_eq, b_eq, A_ub, b_ub, bounds = cons or model.constraints()
    actual = np.zeros(2 * model.n)
    # tie-break scales in natural units: days -> actual total time, issues -> actual total load
    days = value(F[0], actual)
    scale = [days, days, float(model.a.sum()), days]
    rows, plans = [], []
    for k, f in enumerate(F):
        r1 = linprog(f[1], A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
        best = r1.fun
        g2 = sum(F[o][1] / scale[o] for o in range(len(F)) if o != k)
        r2 = linprog(g2, A_ub=np.vstack([A_ub, f[1]]), b_ub=np.r_[b_ub, best + 1e-7 * max(1, abs(best))],
                     A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
        rows.append([value(g, r2.x) for g in F]); plans.append(r2.x)
    rows.append([value(g, actual) for g in F]); plans.append(actual)
    table = pd.DataFrame(rows, columns=NAMES, index=[f"min {nm.split()[0]}" for nm in NAMES] + ["(actual state)"])
    return table, plans


DELTA = 1e-3


def eps_constraint(model, F, eps, rng_, cons=None):
    """AUGMECON: min f1 - DELTA * sum(s_k / r_k)  s.t.  f_k + s_k = eps_k (k = 2, 3, 4).
    eps: three bounds (use a large number for 'free'). Returns (values, v) or None."""
    A_eq, b_eq, A_ub, b_ub, bounds = cons or model.constraints()
    nv = 2 * model.n
    obj = np.r_[F[0][1], -DELTA / np.asarray(rng_)[1:]]
    A_eq2 = [np.r_[row, 0, 0, 0] for row in A_eq]
    b_eq2 = list(b_eq)
    for k in (1, 2, 3):
        s = np.zeros(3); s[k - 1] = 1.0
        A_eq2.append(np.r_[F[k][1], s]); b_eq2.append(eps[k - 1] - F[k][0])
    r = linprog(obj, A_ub=np.c_[A_ub, np.zeros((len(A_ub), 3))], b_ub=b_ub, A_eq=np.array(A_eq2),
                b_eq=np.array(b_eq2), bounds=bounds + [(0, None)] * 3, method="highs")
    if not r.success:
        return None
    v = r.x[:nv]
    return [value(f, v) for f in F], v


def compromise(model, F, ideal, rng_, w=None, cons=None):
    """Weighted Chebyshev distance to the ideal point (criteria normalised by rng_), then an efficient tie-break."""
    A_eq, b_eq, A_ub, b_ub, bounds = cons or model.constraints()
    nv = 2 * model.n
    w = np.ones(len(F)) if w is None else np.asarray(w)
    A_ub_c = [np.r_[row, 0.0] for row in A_ub]
    b_ub_c = list(b_ub)
    for k in range(len(F)):
        A_ub_c.append(np.r_[w[k] * F[k][1] / rng_[k], -1.0])
        b_ub_c.append(-w[k] * (F[k][0] - ideal[k]) / rng_[k])
    A_eq_c = np.c_[A_eq, np.zeros(len(A_eq))]
    bnd = bounds + [(None, None)]
    r = linprog(np.r_[np.zeros(nv), 1.0], A_ub=np.array(A_ub_c), b_ub=np.array(b_ub_c), A_eq=A_eq_c, b_eq=b_eq,
                bounds=bnd, method="highs")
    g2 = sum(F[k][1] / rng_[k] for k in range(len(F)))
    r2 = linprog(np.r_[g2, 0.0], A_ub=np.vstack([A_ub_c, np.r_[np.zeros(nv), 1.0]]), b_ub=np.r_[b_ub_c, r.fun + 1e-9],
                 A_eq=A_eq_c, b_eq=b_eq, bounds=bnd, method="highs")
    v = r2.x[:nv]
    return [value(f, v) for f in F], v
