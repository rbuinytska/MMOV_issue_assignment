"""Model v8: sensitivity of the main result to the service-time distribution.

The main runs use a log-normal with one sigma (mean 10.4 days under the historical mix against 14.1 in the data); here
every pair draws from its own empirical distribution of cleaned days (service="cell", mean 13.4 days; analysis_v8/residuals8.py).
Policies: history-like (validation), original S-DABT, epsilon-constraint at E = 0 for the three labellings, E = 2 with
perfect labels. Paired differences to the original S-DABT under the same service distribution.

Usage:  python analysis_v8/service_sens8.py [n_rep]  ->  results/v8_service_sens_runs.csv, results/v8_service_sens_output.txt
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
CAPS = (1.0, 0.75, 0.65)
SERVICE = "cell"
# name, labels, lam, E, policy
VARIANTS = [("history", "none", 1.0, None, "history"), ("S-DABT", "none", 1.0, None, "ip")] + \
           [(f"E=0 {lab}", lab, 0.0, None, "ip") for lab in ("zero-shot", "trained", "perfect")] + \
           [("E=2 perfect", "perfect", 0.0, 2.0, "ip")]


def job(args):
    k, rep = args
    rows = []
    for name, lab, lam, e, pol in VARIANTS:
        sc = sim8.Scen(labels=lab, capacity=CAPS[k], service=SERVICE)
        r = sim8.run(sc, lam, seed=1000 * k + rep, eps_days=e, policy=pol)
        rows.append({"capacity": CAPS[k], "slots": int(sc.slots().sum()), "rep": rep, "variant": name, **r})
    return rows


def ci(x):
    x = np.asarray(x, float)
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


if __name__ == "__main__":
    t0 = time.time()
    with Pool() as pool:
        rows = [r for rr in pool.imap_unordered(job, [(k, r) for k in range(len(CAPS)) for r in range(N_REP)]) for r in rr]
    df = pd.DataFrame(rows)
    df.to_csv(sim8.ROOT / "results" / "v8_service_sens_runs.csv", index=False)
    out = [f"Service distribution: {SERVICE}; runs {len(df)} in {time.time() - t0:.0f} s"]
    for cap in CAPS:
        g = df[df.capacity == cap]
        ref = g[g.variant == "S-DABT"].set_index("rep")
        out.append(f"\ncap {cap} ({g.slots.iloc[0]} slots)")
        for v in ("history", "S-DABT"):
            h = g[g.variant == v]
            out.append(f"  {v:8s} levels: mean flow {h.mean_flow.mean():.1f} d (service {h.mean_service.mean():.1f}), median "
                       f"{h.median_flow.mean():.1f} d, overdue {h.overdue_share.mean():.1%}, urgent overdue {h.urgent_overdue_share.mean():.1%}")
        for v in [x[0] for x in VARIANTS[2:]]:
            h = g[g.variant == v].set_index("rep")
            parts = []
            for m, unit in (("urgent_overdue_share", "pp"), ("normal_overdue_share", "pp"), ("mean_value", "")):
                a, b = ci(h[m] - ref.loc[h.index, m])
                parts.append(f"{m.split('_')[0]} {100 * a:+.1f} ±{100 * b:.1f} pp" if unit else f"value {a:+.4f} ±{b:.4f}")
            out.append(f"  {v:15s} vs S-DABT: " + ", ".join(parts) + f"  (level urgent overdue {h.urgent_overdue_share.mean():.1%})")
    # share of the perfect-label effect kept by text labels (ratio of mean reductions)
    out.append("\nShare of the perfect-label reduction of urgent overdue kept (E = 0):")
    for cap in CAPS:
        g = df[df.capacity == cap]
        base = g[g.variant == "S-DABT"].urgent_overdue_share.mean()
        per = base - g[g.variant == "E=0 perfect"].urgent_overdue_share.mean()
        out.append(f"  cap {cap}: " + ", ".join(
            f"{lab} {(base - g[g.variant == f'E=0 {lab}'].urgent_overdue_share.mean()) / per:.0%}" for lab in ("trained", "zero-shot")))
    txt = "\n".join(out)
    print(txt)
    (sim8.ROOT / "results" / "v8_service_sens_output.txt").write_text(txt + "\n")
