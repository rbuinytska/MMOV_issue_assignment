"""Model v7: designed simulation experiment (docs/model_v7.md, section 5).

Base block, full factorial: sigma {1.0, 2.13} x labels {perfect, zero-shot, trained} x load {1, 2} x history {1, 4}
= 24 scenarios with the S-DABT slot estimate (capacity 1). In these scenarios practically no issue waits for a slot.
Congested block: capacity 0.35 of the S-DABT slots (47 slots), sigma 2.13, load 1, labels x history = 6 scenarios.
Capacity 0.5 still gives no queue and 0.25 overloads the system (probe, docs/dennik_prace.md, 26.11.2026).

20 policies:
  P0 random by history;
  P1 S-DABT alpha {0.5, 0.0} x selection {model (as the paper), FIFO};
  P2 beta {0, .5, 1} x w {0, 2, 5} (FIFO, urgent first when w > 0), and w {2, 5} without the urgent-first rule.
Replications use common random numbers (the same seed gives the same issues and planner estimates for every policy).

Usage:  python analysis_v7/experiment.py [n_rep] [output.csv]
Output: results/v7_runs.csv (one row per scenario x policy x replication)
"""
import itertools
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim import ROOT, Policy, Scenario, prepare, run  # noqa: E402

N_REP = int(sys.argv[1]) if len(sys.argv) > 1 else 20
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results" / "v7_runs.csv"
BETAS, WS = (0.0, 0.5, 1.0), (0.0, 2.0, 5.0)
POLICIES = ([Policy("random")]
            + [Policy("sdabt", alpha=a, select=s) for a in (0.5, 0.0) for s in ("model", "fifo")]
            + [Policy("robust", beta=b, w=w) for b in BETAS for w in WS]
            + [Policy("robust", beta=b, w=w, urgent_first=False) for b in BETAS for w in WS if w > 0])
LABELS = ("perfect", "zero-shot", "trained")
SCENARIOS = ([Scenario(sigma=s, labels=lab, load=ld, history=h)
              for s, lab, ld, h in itertools.product((1.0, 2.13), LABELS, (1.0, 2.0), (1.0, 4.0))]
             + [Scenario(sigma=2.13, labels=lab, load=1.0, history=h, capacity=0.35)
                for lab, h in itertools.product(LABELS, (1.0, 4.0))])
assert len({p.label for p in POLICIES}) == len(POLICIES), "policy labels must be unique"


def job(args):
    k, rep = args
    sc = SCENARIOS[k]
    seed = 1000 * k + rep
    prep = prepare(sc, seed)
    rows = []
    for pol in POLICIES:
        r = run(pol, sc, seed, prepared=prep)
        rows.append({"sigma": sc.sigma, "labels": sc.labels, "load": sc.load, "history": sc.history,
                     "capacity": sc.capacity, "rep": rep, "policy": pol.label, "name": pol.name, "alpha": pol.alpha,
                     "select": pol.select, "beta": pol.beta, "w": pol.w, "urgent_first": pol.urgent_first, **r})
    return rows


if __name__ == "__main__":
    t0 = time.time()
    tasks = [(k, rep) for k in range(len(SCENARIOS)) for rep in range(N_REP)]
    with Pool() as pool:
        out = [row for rows in pool.imap_unordered(job, tasks, chunksize=2) for row in rows]
    df = pd.DataFrame(out)
    df.to_csv(OUT, index=False)
    print(f"Runs: {len(df)} ({len(SCENARIOS)} scenarios x {len(POLICIES)} policies x {N_REP} replications), "
          f"{time.time() - t0:.0f} s")
    print(f"Written: {OUT}")
