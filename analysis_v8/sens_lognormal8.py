"""Model v8: service-distribution sensitivity of the final main experiment (planner with means as S-DABT).

The main runs draw true times from per-pair empirical distributions (service="cell"); here they come from a log-normal
with one sigma for all pairs (service="lognormal"), which reproduces the medians of the data but not the mean.
Policies: history-like, original S-DABT, E = 0 with the four labellings; 47 and 27 slots; paired differences to the
original S-DABT under the same distribution.

Usage:  python analysis_v8/sens_lognormal8.py [n_rep]  ->  results/v8_sens_lognormal_runs.csv, _output.txt
"""
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
N_REP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
sys.argv = sys.argv[:1] + [str(N_REP), "mean"]                # main8 reads the planner estimate from argv
import main8  # noqa: E402
import sim8  # noqa: E402

K_MAIN = {1.0: 1, 0.65: 2}                           # index of the slot level in main8 CAPS (mean) -> same seeds
LABELS = ("random", "zero-shot", "trained", "perfect")
VARIANTS = [("history", "history"), ("S-DABT", "ip")] + [(lab, "ip") for lab in LABELS]


def scen(name, cap):
    """The scenario of analysis_v8/main8.py (mean planner) with a log-normal service distribution."""
    sc = main8.scen("none" if name in ("history", "S-DABT") else name, cap)
    sc.service = "lognormal"
    return sc


def job(args):
    cap, rep = args
    rows = []
    for name, pol in VARIANTS:
        sc = scen(name, cap)
        r = sim8.run(sc, 1.0 if name in ("history", "S-DABT") else 0.0, seed=1000 * K_MAIN[cap] + rep,
                     eps_days=None if name in ("history", "S-DABT") else 0.0, policy=pol)
        rows.append({"capacity": cap, "slots": int(sc.slots().sum()), "rep": rep, "variant": name, **r})
    return rows


def ci(x):
    x = np.asarray(x, float)
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


if __name__ == "__main__":
    t0 = time.time()
    with Pool() as pool:
        rows = [r for rr in pool.imap_unordered(job, [(c, r) for c in K_MAIN for r in range(N_REP)]) for r in rr]
    df = pd.DataFrame(rows)
    df.to_csv(sim8.ROOT / "results" / "v8_sens_lognormal_runs.csv", index=False)
    lines = [f"Service distribution: lognormal, planner with means; runs {len(df)} in {time.time() - t0:.0f} s", ""]
    for cap in K_MAIN:
        g = df[df.capacity == cap]
        lines.append(f"{int(g.slots.iloc[0])} slots")
        for v in ("history", "S-DABT"):
            h = g[g.variant == v]
            lines.append(f"  {v:8s} mean flow {h.mean_flow.mean():.1f} d (service {h.mean_service.mean():.1f}), "
                         f"overdue {100 * h.overdue_share.mean():.1f}%, urgent overdue {100 * h.urgent_overdue_share.mean():.1f}%")
        base = g[g.variant == "S-DABT"].set_index("rep")
        for lab in LABELS:
            m = g[g.variant == lab].set_index("rep").loc[base.index]
            du, hu = ci(100 * (m.urgent_overdue_share - base.urgent_overdue_share))
            dn, hn = ci(100 * (m.normal_overdue_share - base.normal_overdue_share))
            dv, hv = ci(m.mean_value - base.mean_value)
            lines.append(f"  E=0 {lab:9s} vs S-DABT: urgent {du:+.1f} ±{hu:.1f} pp, normal {dn:+.1f} ±{hn:.1f} pp, "
                         f"value {dv:+.4f} ±{hv:.4f} ({100 * dv / base.mean_value.mean():+.1f} %)")
        lines.append("")
    txt = "\n".join(lines)
    (sim8.ROOT / "results" / "v8_sens_lognormal_output.txt").write_text(txt + "\n")
    print(txt)
