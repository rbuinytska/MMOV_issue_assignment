"""Model v8: simulation experiment (docs/model_v8.md).

Factors: capacity {1 (47 slots), 0.75 (41), 0.65 (27)} x urgency labels {none = original S-DABT, zero-shot, trained,
perfect} x lam {0, 0.25, 0.5, 0.75, 1} (lam only with labels). Capacity levels: original S-DABT has 15 %, 29 % and 54 %
overdue issues (probe, docs/dennik_prace.md). Type is predicted by the zero-shot classifier in every scenario.
30 replications; common random numbers: the same seed gives the same arrivals, true labels, service quantiles and
planner estimates under every policy and labelling.

Usage:  python analysis_v8/experiment8.py [n_rep] [base|extra|eps]
  extra: lam {0.9, 0.95, 0.99, 0.999} appended; eps: absolute epsilon E {0.5, 1, 2, 4, 8} days per urgent issue appended
Output: results/v8_runs.csv
"""
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim8  # noqa: E402

N_REP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
MODE = sys.argv[2] if len(sys.argv) > 2 else "base"   # base | extra (lam near 1) | eps (absolute E days)
CAPS = (1.0, 0.75, 0.65)
LAMS = {"base": (0.0, 0.25, 0.5, 0.75, 1.0), "extra": (0.9, 0.95, 0.99, 0.999), "eps": (np.nan,)}[MODE]
EPS_DAYS = (0.5, 1.0, 2.0, 4.0, 8.0) if MODE == "eps" else (None,)
POLICIES = (([("none", 1.0, None)] if MODE == "base" else [])
            + [(lab, lam, e) for lab in ("zero-shot", "trained", "perfect") for lam in LAMS for e in EPS_DAYS])


def job(args):
    k, rep = args
    rows = []
    for lab, lam, e in POLICIES:
        sc = sim8.Scen(labels=lab, capacity=CAPS[k])
        r = sim8.run(sc, 0.0 if np.isnan(lam) else lam, seed=1000 * k + rep, eps_days=e)
        rows.append({"capacity": CAPS[k], "slots": int(sc.slots().sum()), "rep": rep, "labels": lab, "lam": lam,
                     "eps_days": np.nan if e is None else e, **r})
    return rows


if __name__ == "__main__":
    t0 = time.time()
    with Pool() as pool:
        out = [row for rows in pool.imap_unordered(job, [(k, r) for k in range(len(CAPS)) for r in range(N_REP)])
               for row in rows]
    df = pd.DataFrame(out)
    path = sim8.ROOT / "results" / "v8_runs.csv"
    if MODE != "base":
        old = pd.read_csv(path)
        if "eps_days" not in old:
            old["eps_days"] = np.nan
        drop = old["eps_days"].isin(EPS_DAYS) if MODE == "eps" else (old["lam"].isin(LAMS) & (old["labels"] != "none"))
        df = pd.concat([old[~drop], df], ignore_index=True)
    df.to_csv(path, index=False)
    print(f"Runs: {len(df)} ({len(CAPS)} capacities x {len(POLICIES)} policies x {N_REP} replications), {time.time() - t0:.0f} s")
