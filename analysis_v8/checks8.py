"""Model v8: robustness checks of the main results (docs/model_v8.md, docs/dennik_prace.md 29.11.2026).

1. Validation: the simulation with a history-like policy (assignee drawn in proportion to the historical counts of the
   type, earliest free slot) against the cleaned CPython data (mean, median days, share above L).
2. Simple benchmark: urgent-flagged issues greedily to the earliest planned start, the rest by the original S-DABT
   program, against the epsilon-constraint program at E = 0.
3. Classifier quality: urgency confusion matrices on a grid of P(flag | urgent) with 7 % of issues flagged, the real
   ROC points of both classifiers at 3.5 % and 14 % flagged, and the matrices recomputed on the cleaned data.
All runs paired with the original S-DABT of results/v8_runs.csv (same capacity, replication, seed).

Usage:  python analysis_v8/checks8.py [n_rep]   ->  results/v8_checks_runs.csv, results/v8_checks.csv,
                                                    results/v8_checks_output.txt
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
P_URG = sim8.RATES[:, 1].sum() / sim8.RATES.sum()           # share of urgent arrivals in the simulation


def fpr_at(tpr, flagged=0.07):
    return (flagged - P_URG * tpr) / (1 - P_URG)


# name, labels, policy, (tpr, fpr) or None; ROC points from results/v6_urgency_predictions.csv (training period,
# out-of-fold, 15 assignees: 931 issues, 69 urgent; cleaned: 793 issues, 61 urgent)
VARIANTS = ([("history", "none", "history", None)]
            + [(f"greedy {lab}", lab, "greedy", None) for lab in ("zero-shot", "trained", "perfect")]
            + [(f"grid tpr {t:g}", "trained", "ip", (t, fpr_at(t))) for t in (0.1, 0.25, 0.5, 0.75)]
            + [("trained top 3.5%", "trained", "ip", (0.275, 0.016)), ("trained top 14%", "trained", "ip", (0.536, 0.108)),
               ("zero-shot top 14%", "zero-shot", "ip", (0.348, 0.123)),
               ("trained cleaned", "trained", "ip", (0.344, 0.048)), ("zero-shot cleaned", "zero-shot", "ip", (0.213, 0.059))])


def job(args):
    k, rep = args
    rows = []
    for name, lab, pol, m in VARIANTS:
        sc = sim8.Scen(labels=lab, capacity=CAPS[k], urg_tpr=None if m is None else m[0], urg_fpr=None if m is None else m[1])
        r = sim8.run(sc, 0.0, seed=1000 * k + rep, policy=pol)
        rows.append({"capacity": CAPS[k], "rep": rep, "variant": name, "tpr": np.nan if m is None else m[0],
                     "fpr": np.nan if m is None else m[1], **r})
    # reference S-DABT again with the new metrics (mean_flow, mean_service); identical decisions to v8_runs.csv
    r = sim8.run(sim8.Scen(labels="none", capacity=CAPS[k]), 1.0, seed=1000 * k + rep)
    rows.append({"capacity": CAPS[k], "rep": rep, "variant": "S-DABT", "tpr": np.nan, "fpr": np.nan, **r})
    return rows


def ci(x):
    x = np.asarray(x, float)
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def data_stats():
    """Cleaned CPython issues of the 15 assignees in the training period (as analysis_v8/calibrate8.py)."""
    sys.path.insert(0, str(sim8.ROOT / "analysis_v6"))
    from common import load_v5
    tr = load_v5()["train"]
    u = tr.drop_duplicates("number")["days"]
    u = u[u <= sim8.THR]
    return {"mean_flow": u.mean(), "median_flow": u.median(), "overdue_share": (u > sim8.L).mean(), "n": len(u)}


if __name__ == "__main__":
    out_txt = []

    def say(s=""):
        print(s); out_txt.append(s)

    t0 = time.time()
    with Pool() as pool:
        rows = [r for rr in pool.imap_unordered(job, [(k, r) for k in range(len(CAPS)) for r in range(N_REP)]) for r in rr]
    df = pd.DataFrame(rows)
    df.to_csv(sim8.ROOT / "results" / "v8_checks_runs.csv", index=False)
    say(f"Runs: {len(df)} in {time.time() - t0:.0f} s")
    main = pd.read_csv(sim8.ROOT / "results" / "v8_runs.csv")
    main = main[main["eps_days"].isna() & (main["lam"] == 0.0)]          # E = 0 runs of the main experiment

    # ---- 1. validation ----
    ds = data_stats()
    say("\n1. Validation against the cleaned data (15 assignees, training period, unique issues "
        f"n = {ds['n']}): mean {ds['mean_flow']:.1f} d, median {ds['median_flow']:.1f} d, above L {ds['overdue_share']:.1%}")
    for cap in CAPS:
        for v in ("history", "S-DABT"):
            g = df[(df.capacity == cap) & (df.variant == v)]
            say(f"  cap {cap:<4} {v:8s} mean flow {g.mean_flow.mean():5.1f} d (service {g.mean_service.mean():4.1f}, "
                f"wait {g.mean_wait.mean():4.1f}), median {g.median_flow.mean():4.1f} d, above L {g.overdue_share.mean():.1%}, "
                f"utilization {g.utilization.mean():.2f}")

    # ---- paired effects vs S-DABT ----
    ref = df[df.variant == "S-DABT"].set_index(["capacity", "rep"])
    res = []
    for (cap, v), g in df[~df.variant.isin(["S-DABT", "history"])].groupby(["capacity", "variant"]):
        g = g.set_index(["capacity", "rep"])
        r = {"capacity": cap, "variant": v, "tpr": g.tpr.iloc[0], "fpr": g.fpr.iloc[0]}
        for m in ("urgent_overdue_share", "normal_overdue_share", "mean_value"):
            r[m], r[m + " ci95"] = ci(g[m] - ref.loc[g.index, m])
        res.append(r)
    for (cap, lab), g in main[main.labels != "none"].groupby(["capacity", "labels"]):
        g = g.set_index(["capacity", "rep"])
        r = {"capacity": cap, "variant": f"eps E=0 {lab}", "tpr": np.nan, "fpr": np.nan}
        for m in ("urgent_overdue_share", "normal_overdue_share", "mean_value"):
            r[m], r[m + " ci95"] = ci(g[m] - ref.loc[g.index, m])
        res.append(r)
    res = pd.DataFrame(res)
    res.to_csv(sim8.ROOT / "results" / "v8_checks.csv", index=False)

    def show(r):
        return (f"urgent overdue {100 * r.urgent_overdue_share:+6.1f} ±{100 * r['urgent_overdue_share ci95']:.1f} pp, "
                f"normal {100 * r.normal_overdue_share:+5.1f} ±{100 * r['normal_overdue_share ci95']:.1f} pp, "
                f"value {r.mean_value:+.4f}")

    say("\n2. Greedy benchmark vs epsilon-constraint program (E = 0), difference to S-DABT, 95 % CI")
    for cap in CAPS:
        for lab in ("zero-shot", "trained", "perfect"):
            for v in (f"eps E=0 {lab}", f"greedy {lab}"):
                say(f"  cap {cap:<4} {v:22s} " + show(res[(res.capacity == cap) & (res.variant == v)].iloc[0]))
        # paired difference greedy - eps
        for lab in ("zero-shot", "trained", "perfect"):
            gr = df[(df.capacity == cap) & (df.variant == f"greedy {lab}")].set_index("rep")
            ep = main[(main.capacity == cap) & (main.labels == lab)].set_index("rep")
            m, h = ci(gr.urgent_overdue_share - ep.loc[gr.index, "urgent_overdue_share"])
            m2, h2 = ci(gr.normal_overdue_share - ep.loc[gr.index, "normal_overdue_share"])
            m3, h3 = ci(gr.mean_value - ep.loc[gr.index, "mean_value"])
            say(f"  cap {cap:<4} greedy - eps, {lab:9s}: urgent {100 * m:+.1f} ±{100 * h:.1f} pp, normal {100 * m2:+.1f} "
                f"±{100 * h2:.1f} pp, value {m3:+.4f} ±{h3:.4f}")

    say("\n3. Classifier quality (E = 0): P(flag | urgent), P(flag | normal) -> difference to S-DABT")
    for cap in CAPS:
        t = res[(res.capacity == cap) & res.tpr.notna()].sort_values("tpr")
        for _, r in t.iterrows():
            say(f"  cap {cap:<4} {r.variant:20s} TPR {r.tpr:.3f} FPR {r.fpr:.3f}: " + show(r))
    say("\nWritten: results/v8_checks_runs.csv, results/v8_checks.csv, results/v8_checks_output.txt")
    (sim8.ROOT / "results" / "v8_checks_output.txt").write_text("\n".join(out_txt) + "\n")
