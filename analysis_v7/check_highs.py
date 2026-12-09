"""Model v7: cross-check of the daily assignment solver.

Every daily problem solved in the simulation by linear_sum_assignment (modified Jonker-Volgenant) is solved again
as a 0-1 integer program by the HiGHS MILP solver (scipy.optimize.milp):
  min sum c_ij x_ij,  sum_j x_ij <= 1 (each waiting issue at most once),  sum_i x_ij <= 1 (each free slot at most once),
  sum_ij x_ij = min(rows, cols),  x_ij in {0, 1}.
The optimal values must agree (assignments may differ when there are ties).

Usage:  python analysis_v7/check_highs.py
Output: results/v7_check_highs.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.optimize import Bounds, LinearConstraint, milp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim  # noqa: E402

LOG = []
_lsa = sim.assign


def highs_value(cost):
    m, n = cost.shape
    rows = sp.kron(sp.eye(m), np.ones((1, n)))
    cols = sp.kron(np.ones((1, m)), sp.eye(n))
    cons = [LinearConstraint(rows, 0, 1), LinearConstraint(cols, 0, 1),
            LinearConstraint(np.ones((1, m * n)), min(m, n), min(m, n))]
    res = milp(cost.ravel(), constraints=cons, integrality=np.ones(m * n), bounds=Bounds(0, 1),
               options={"mip_rel_gap": 1e-9})
    assert res.success, res.message
    return res.fun


def checked_assign(cost):
    r, c = _lsa(cost)
    v_lsa, v_highs = float(cost[r, c].sum()), highs_value(cost)
    LOG.append((cost.shape[0], cost.shape[1], v_lsa, v_highs))
    return r, c


sim.assign = checked_assign
CASES = [("base: sigma 2.13, load 2", sim.Scenario(sigma=2.13, load=2.0, labels="trained")),
         ("congested: capacity 0.35", sim.Scenario(sigma=2.13, load=1.0, labels="trained", capacity=0.35))]
POLICIES = [sim.Policy("sdabt"), sim.Policy("sdabt", alpha=0.0, select="fifo"), sim.Policy("robust", beta=0.5, w=5.0)]

if __name__ == "__main__":
    out = []
    for name, sc in CASES:
        prep = sim.prepare(sc, seed=1)
        for pol in POLICIES:
            LOG.clear()
            sim.run(pol, sc, seed=1, prepared=prep)
            a = np.array(LOG)
            diff = np.abs(a[:, 2] - a[:, 3])
            out.append({"scenario": name, "policy": pol.label, "daily problems": len(a),
                        "max rows": int(a[:, 0].max()), "max cols": int(a[:, 1].max()),
                        "problems with more issues than slots": int((a[:, 0] > a[:, 1]).sum()),
                        "max abs diff": diff.max(), "max rel diff": (diff / np.maximum(np.abs(a[:, 3]), 1e-9)).max()})
            print(out[-1])
    df = pd.DataFrame(out)
    df.to_csv(sim.ROOT / "results" / "v7_check_highs.csv", index=False)
    ok = (df["max rel diff"] < 1e-7).all()
    print("\nAll optimal values agree (relative difference < 1e-7):", ok)
    print("Written: results/v7_check_highs.csv")
