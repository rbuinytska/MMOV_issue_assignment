"""Model v8: out-of-sample validation of the simulation on 2025 (never used for calibration).

Calibration (arrival rates, per-pair service distributions, slots) comes from the training period 2022-05-01 ..
2024-12-31 only. The history-like policy (assignee drawn in proportion to the historical counts of the type, earliest
free slot) is simulated at 47 slots and compared with the 2025 issues of the same 15 assignees, cleaned by the same
threshold (95.7 days). Censoring: the snapshot is from June 2026, so every 2025 issue had at least 157 days to close,
more than the threshold.
Two runs: arrival rates of the training period, and arrival rates scaled to the 2025 volume.

Usage:  python analysis_v8/validate2025.py [n_rep]  ->  results/v8_validation_2025.csv, results/v8_validation_2025.txt
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_v6"))
import sim8  # noqa: E402

N_REP = int(sys.argv[1]) if len(sys.argv) > 1 else 30


def stats_of(days):
    days = np.asarray(days, float)
    return {"mean": days.mean(), "median": np.median(days), "p75": np.percentile(days, 75), "p90": np.percentile(days, 90),
            "above L": (days > sim8.L).mean()}


def job(args):
    load, rep = args
    sc = sim8.Scen(labels="none", capacity=1.0, service="cell", estimate="mean", load=load)
    r = sim8.run(sc, 1.0, seed=9000 + rep, policy="history", return_flows=True)
    return load, rep, r


if __name__ == "__main__":
    from common import load_v5
    ns = load_v5()
    out = []

    def say(s=""):
        print(s); out.append(s)

    rows = []
    for name, d, n_days in (("training 2022-05..2024-12", ns["train"], sim8.CAL["n_days"]), ("test 2025", ns["test"], 365)):
        u = d.drop_duplicates("number")
        removed = (u["days"] > sim8.THR).mean()
        u = u[u["days"] <= sim8.THR]
        s = stats_of(u["days"])
        rows.append({"set": name, "issues": len(u), "per day": len(u) / n_days, "removed": removed, **s})
    data = pd.DataFrame(rows).set_index("set")
    load25 = data.loc["test 2025", "per day"] / data.loc["training 2022-05..2024-12", "per day"]
    say(f"Arrivals per day after cleaning: training {data.iloc[0]['per day']:.3f}, 2025 {data.iloc[1]['per day']:.3f} "
        f"(ratio {load25:.2f}); removed above {sim8.THR:.1f} d: {data.iloc[0]['removed']:.1%} / {data.iloc[1]['removed']:.1%}")

    with Pool() as pool:
        res = pool.map(job, [(l, r) for l in (1.0, round(load25, 3)) for r in range(N_REP)])
    for load in (1.0, round(load25, 3)):
        fl = [r["flows"] for l, _, r in res if l == load]
        per_rep = pd.DataFrame([stats_of(f) for f in fl])
        m, lo, hi = per_rep.mean(), per_rep.quantile(0.025), per_rep.quantile(0.975)
        rows.append({"set": f"simulated, history-like, load {load:.2f}", "issues": np.mean([len(f) for f in fl]),
                     "per day": sim8.RATES.sum() * load, "removed": np.nan, **m.to_dict(),
                     **{f"{k} lo": v for k, v in lo.items()}, **{f"{k} hi": v for k, v in hi.items()}})
    tab = pd.DataFrame(rows).set_index("set")
    tab.to_csv(sim8.ROOT / "results" / "v8_validation_2025.csv")
    say("\nDays from arrival to closing (cleaned), simulation: mean over 30 replications [2.5 %, 97.5 % of replications]")
    for name, r in tab.iterrows():
        rng = lambda k: f" [{r[k + ' lo']:.1f}; {r[k + ' hi']:.1f}]" if f"{k} lo" in r and pd.notna(r.get(f"{k} lo")) else ""
        say(f"  {name:38s} n {r['issues']:6.0f}: mean {r['mean']:5.1f}{rng('mean')}, median {r['median']:4.1f}{rng('median')}, "
            f"p75 {r['p75']:5.1f}{rng('p75')}, p90 {r['p90']:5.1f}{rng('p90')}, above L {r['above L']:.1%}"
            + (f" [{r['above L lo']:.1%}; {r['above L hi']:.1%}]" if pd.notna(r.get("above L lo")) else ""))
    # bootstrap interval of the 2025 data statistics (small sample)
    u = ns["test"].drop_duplicates("number"); u = u[u["days"] <= sim8.THR]["days"].values
    rng_ = np.random.default_rng(0)
    bs = pd.DataFrame([stats_of(rng_.choice(u, len(u))) for _ in range(4000)])
    say("  2025 data, bootstrap 95 % interval: " + ", ".join(
        f"{k} [{bs[k].quantile(0.025):.1f}; {bs[k].quantile(0.975):.1f}]" if k != "above L" else
        f"{k} [{bs[k].quantile(0.025):.1%}; {bs[k].quantile(0.975):.1%}]" for k in bs.columns))
    (sim8.ROOT / "results" / "v8_validation_2025.txt").write_text("\n".join(out) + "\n")
    print("Written: results/v8_validation_2025.csv, results/v8_validation_2025.txt")
