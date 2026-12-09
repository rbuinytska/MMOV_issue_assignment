"""Model v8, final main experiment (docs/model_v8.md, docs/dennik_prace.md 29.11.2026).

Changes against analysis_v8/experiment8.py, after the checks of analysis_v8/checks8.py and service_sens8.py:
- service times from each pair's own empirical distribution of cleaned days (service="cell"); the log-normal with one
  sigma reproduced the medians but not the mean (history-like policy 11.3 days against 14.1 in the data);
- slot levels with median estimates {2.0, 1.25, 1.0} x the S-DABT estimate (94, 62, 47 slots);
- random flags with the same flagged share as the classifiers (7.5 %) separate the effect of starting flagged issues
  earlier from the information about urgency; "all" flags every issue (the start delay of all issues as f2);
- greedy benchmark: flagged issues to the earliest planned start, the rest by the original S-DABT program.

- planner estimates: shrunk means of the pair times, as S-DABT (section 4.1); slot levels {1.5, 1, 0.65} x the S-DABT
  estimate (73, 47, 27 slots; original S-DABT about 22 %, 29 % and 34 % overdue). With medians the original S-DABT
  congests already at 47 slots (57 % overdue); that variant is kept as a sensitivity check.

Usage:  python analysis_v8/main8.py [n_rep] [mean|median]  ->  results/v8_main_runs.csv (median: v8_main_median_runs.csv)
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
# planner's estimate of a pair's time: mean as in S-DABT (section 4.1: average fixing time of each developer per
# category) - main specification; median - sensitivity (results/v8_main_median_*)
ESTIMATE = sys.argv[2] if len(sys.argv) > 2 else "mean"
CAPS = {"mean": (1.5, 1.0, 0.65), "median": (2.0, 1.25, 1.0)}[ESTIMATE]
SUFFIX = "" if ESTIMATE == "mean" else "_median"
SERVICE = "cell"
FLAGGED = 0.075                                    # share flagged by both classifiers (Tab. 3 x urgent share 7.7 %)
LABELS = {"random": ("trained", (FLAGGED, FLAGGED)), "zero-shot": ("zero-shot", None),
          "trained": ("trained", None), "perfect": ("perfect", None), "all": ("trained", (1.0, 1.0))}
E_GRID = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
# (labels, E or None for no urgency constraint, policy)
POLICIES = ([("history", None, "history"), ("none", None, "ip")]
            + [(lab, e, "ip") for lab in ("random", "zero-shot", "trained", "perfect") for e in E_GRID]
            + [(lab, None, "greedy") for lab in ("random", "zero-shot", "trained", "perfect")]
            + [("all", 0.0, "ip"), ("all", 2.0, "ip")])


def scen(lab, cap):
    if lab in ("none", "history"):
        return sim8.Scen(labels="none", capacity=cap, service=SERVICE, estimate=ESTIMATE)
    base, m = LABELS[lab]
    return sim8.Scen(labels=base, capacity=cap, service=SERVICE, estimate=ESTIMATE,
                     urg_tpr=None if m is None else m[0], urg_fpr=None if m is None else m[1])


def job(args):
    k, rep = args
    rows = []
    for lab, e, pol in POLICIES:
        sc = scen(lab, CAPS[k])
        r = sim8.run(sc, 1.0 if lab in ("none", "history") else 0.0, seed=1000 * k + rep,
                     eps_days=None if pol != "ip" or lab in ("none",) else e, policy=pol)
        rows.append({"capacity": CAPS[k], "slots": int(sc.slots().sum()), "rep": rep, "labels": lab,
                     "policy": pol, "E": np.nan if e is None else e, **r})
    return rows


PART = sim8.ROOT / "results" / f"v8_main{SUFFIX}_parts"   # one file per (slot level, replication): resumable


def job_saved(args):
    k, rep = args
    f = PART / f"{k}_{rep}.csv"
    if not f.exists():
        tmp = f.with_suffix(".tmp")
        pd.DataFrame(job(args)).to_csv(tmp, index=False)
        tmp.rename(f)
    return f


if __name__ == "__main__":
    t0 = time.time()
    PART.mkdir(exist_ok=True)
    with Pool() as pool:
        files = list(pool.imap_unordered(job_saved, [(k, r) for k in range(len(CAPS)) for r in range(N_REP)]))
    df = pd.concat([pd.read_csv(f) for f in sorted(files)], ignore_index=True)
    df.to_csv(sim8.ROOT / "results" / f"v8_main{SUFFIX}_runs.csv", index=False)
    print(f"Runs: {len(df)} ({len(CAPS)} slot levels x {len(POLICIES)} policies x {N_REP} replications), {time.time() - t0:.0f} s")
