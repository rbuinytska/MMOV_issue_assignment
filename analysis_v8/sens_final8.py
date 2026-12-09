"""Model v8: classifier-quality sensitivity of the final main experiment (service="cell", planner with means as S-DABT).

Urgency flags with P(flag | urgent) in {0.1, 0.25, 0.5, 0.75} and 7.5 % of issues flagged (P(flag | normal) set
accordingly), E = 0, at 47 and 27 slots; the effect of any classifier that flags 7.5 % of issues can be read off the
curve. Paired differences to the original S-DABT of results/v8_main_runs.csv (same seeds as analysis_v8/main8.py).
(The planner-estimate sensitivity - medians instead of means - is the full run `main8.py 30 median`.)

Usage:  python analysis_v8/sens_final8.py [n_rep]  ->  results/v8_sens_final_runs.csv, results/v8_sens_final_output.txt
"""
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim8  # noqa: E402

N_REP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
FLAGGED = 0.075
K_MAIN = {1.0: 1, 0.65: 2}                           # index of the slot level in main8 CAPS (mean) -> same seeds
P_URG = sim8.RATES[:, 1].sum() / sim8.RATES.sum()
TPRS = (0.1, 0.25, 0.5, 0.75)


def fpr(t):
    return (FLAGGED - P_URG * t) / (1 - P_URG)


def job(args):
    cap, rep = args
    rows = []
    for t in TPRS:
        sc = sim8.Scen(labels="trained", capacity=cap, service="cell", estimate="mean", urg_tpr=t, urg_fpr=fpr(t))
        r = sim8.run(sc, 0.0, seed=1000 * K_MAIN[cap] + rep, eps_days=0.0)
        rows.append({"capacity": cap, "slots": int(sc.slots().sum()), "rep": rep, "tpr": t, "fpr": fpr(t), **r})
    return rows


def ci(x):
    x = np.asarray(x, float)
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


if __name__ == "__main__":
    t0 = time.time()
    with Pool() as pool:
        rows = [r for rr in pool.imap_unordered(job, [(c, r) for c in K_MAIN for r in range(N_REP)]) for r in rr]
    df = pd.DataFrame(rows)
    df.to_csv(sim8.ROOT / "results" / "v8_sens_final_runs.csv", index=False)
    main = pd.read_csv(sim8.ROOT / "results" / "v8_main_runs.csv")
    out = [f"Runs {len(df)} in {time.time() - t0:.0f} s; classifier quality at 7.5 % flagged, E = 0, difference to S-DABT"]
    for cap in K_MAIN:
        ref = main[(main.capacity == cap) & (main.labels == "none")].set_index("rep")
        out.append(f"\n{int(df[df.capacity == cap].slots.iloc[0])} slots (S-DABT urgent overdue {ref.urgent_overdue_share.mean():.1%})")
        pts = [("random (main)", FLAGGED, main[(main.capacity == cap) & (main.labels == "random") & (main.E == 0.0)
                                                & (main.policy == "ip")].set_index("rep"))]
        pts += [(f"tpr {t:g}", t, df[(df.capacity == cap) & (df.tpr == t)].set_index("rep")) for t in TPRS]
        for name, t, h in pts:
            a = ci(h.urgent_overdue_share - ref.loc[h.index, "urgent_overdue_share"])
            b = ci(h.normal_overdue_share - ref.loc[h.index, "normal_overdue_share"])
            out.append(f"  TPR {t:.3f} FPR {fpr(t):.3f} ({name}): urgent {100 * a[0]:+5.1f} ±{100 * a[1]:.1f} pp, "
                       f"other {100 * b[0]:+5.1f} ±{100 * b[1]:.1f} pp")
    txt = "\n".join(out)
    print(txt)
    (sim8.ROOT / "results" / "v8_sens_final_output.txt").write_text(txt + "\n")
