"""Model v8: empirical log residuals of the service time for the sensitivity check of the service distribution.

The main simulation draws service times from a log-normal with one sigma (analysis_v8/sim8.py); it reproduces the
medians of the cleaned data but its mean under the historical mix is about 10.4 days against 14.1 in the data (heavier
right tail in the data). This script stores r = log(days) - log(true median of the pair) for every cleaned issue-assignee
row of the training period; sim8 with service="empirical" draws the u-quantile of these residuals.

It also stores the cleaned days of every pair with at least MIN_CELL rows (service="cell": u-quantile of the pair's own
empirical distribution; pairs with fewer rows fall back to the residuals).

Usage:  python analysis_v8/residuals8.py   ->  results/v8_log_residuals.csv, results/v8_cell_days.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_v6"))
import sim8  # noqa: E402
from common import load_v5  # noqa: E402

tr = load_v5()["train"]
tr = tr[(tr["days"] <= sim8.THR) & tr["assignee"].isin(sim8.PEOPLE) & tr["type"].isin(sim8.TYPES)]
m = np.array([sim8.TRUE_MED[sim8.PEOPLE.index(a), sim8.TYPES.index(t)] for a, t in zip(tr["assignee"], tr["type"])])
r = np.log(np.clip(tr["days"].values, sim8.FLOOR, None)) - np.log(m)
pd.DataFrame({"log_residual": np.sort(r)}).to_csv(sim8.ROOT / "results" / "v8_log_residuals.csv", index=False)
print(f"{len(r)} residuals, mean {r.mean():.2f}, sd {r.std():.2f}, quantiles 5/50/95 %: "
      f"{np.percentile(r, 5):.2f} / {np.median(r):.2f} / {np.percentile(r, 95):.2f}")
MIN_CELL = 5
cells = {f"{a}|{t}": sorted(g["days"].astype(float).tolist()) for (a, t), g in tr.groupby(["assignee", "type"]) if len(g) >= MIN_CELL}
(sim8.ROOT / "results" / "v8_cell_days.json").write_text(json.dumps(cells))
print(f"{len(cells)} pairs with >= {MIN_CELL} rows ({sum(map(len, cells.values()))} of {len(tr)} rows)")
print("Written: results/v8_log_residuals.csv, results/v8_cell_days.json")
