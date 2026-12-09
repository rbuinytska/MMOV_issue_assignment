"""Model v8: calibrate the simulation from CPython after the S-DABT cleaning rule (section 4.6, criterion 5):
issues whose days to close exceed Q3 + 1.5 IQR are removed. Horizon L = ceil(Q3) of the cleaned days. See docs/model_v8.md.

Writes results/v7_calibration.json with:
  arrival rates per day by (type, urgency), true medians for every (assignee, type) pair (shrinkage k = 10),
  sigma of log days within cells, history counts, slots per assignee (S-DABT rule Q3 + 1.5 IQR of
  simultaneously open issues), suitability = assignee's share of each type.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis_v6"))
from common import NB, URGENT_LABELS  # noqa: E402

K_SHRINK, FLOOR = 10, 0.1

cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
ns = {"ISSUES_FILE": str(ROOT / "data/data/issues/python/cpython/0.parquet"), "PROJECT_DIR": "/dev/null"}
with contextlib.redirect_stdout(io.StringIO()):
    for i in (3, 5, 7):
        src = cells[i]["source"]
        exec(src if isinstance(src, str) else "".join(src), ns)
train, people, TYPES = ns["train"].copy(), ns["people"], ns["TYPES"]
t0, t1 = pd.Timestamp(ns["TRAIN_START"]), pd.Timestamp(ns["TRAIN_END"])
n_days = (t1 - t0).days
train["urgent"] = train["label_list"].apply(lambda z: bool(URGENT_LABELS & set(z)))
u = train.drop_duplicates("number")["days"]
q1_all, q3_all = u.quantile([0.25, 0.75])
THRESHOLD = float(q3_all + 1.5 * (q3_all - q1_all))
removed = float((u > THRESHOLD).mean())
train = train[train["days"] <= THRESHOLD].copy()
print(f"S-DABT cleaning: threshold {THRESHOLD:.1f} days, removed {removed:.1%} of issues")

# arrivals: unique issues handled by the 15 assignees
iss = train.drop_duplicates("number")
rates = {f"{t}|{'S' if u else 'N'}": float(((iss["type"] == t) & (iss["urgent"] == u)).sum() / n_days)
         for t in TYPES for u in (False, True)}
print(f"Training period {n_days} days, unique issues {len(iss)} -> {len(iss) / n_days:.3f} per day")
print("Arrival rates per day:", {k: round(v, 4) for k, v in rates.items()})

# true medians: log-scale shrinkage of the cell median towards the type median (v5 section 7c, k = 10)
med = train.pivot_table(index="assignee", columns="type", values="days", aggfunc="median").reindex(index=people, columns=TYPES)
cnt = pd.crosstab(train["assignee"], train["type"]).reindex(index=people, columns=TYPES).fillna(0)
type_med = train.groupby("type")["days"].median().reindex(TYPES)
lm = np.log(med.clip(lower=FLOOR)).fillna(0.0)
lt = np.log(type_med.clip(lower=FLOOR))
true_med = np.exp((cnt * lm + K_SHRINK * lt) / (cnt + K_SHRINK))
print("\nTrue medians (days):"); print(true_med.round(1))

logd = np.log(train["days"].clip(lower=FLOOR))
sigma = float(np.sqrt(((logd - logd.groupby([train["assignee"], train["type"]]).transform("mean")) ** 2).mean()))
print(f"\nsigma of log days within cells: {sigma:.2f}")

# slots: simultaneously open issues per assignee per day (created <= day < closed), S-DABT rule
days = pd.date_range(t0, t1 - pd.Timedelta(days=1), freq="D")
slots, conc_mean = {}, {}
for d in people:
    g = train[train["assignee"] == d]
    c = np.array([((g["created"] <= day) & (g["closed"] > day)).sum() for day in days])
    q1, q3 = np.percentile(c, [25, 75])
    slots[d] = int(max(1, np.floor(q3 + 1.5 * (q3 - q1))))
    conc_mean[d] = float(c.mean())
print("\nSlots per assignee (Q3 + 1.5 IQR):", slots)
print("Mean simultaneously open per assignee:", {d: round(v, 1) for d, v in conc_mean.items()})

# Little's law check: open issues = arrival rate x mean time in system
lam = len(iss) / n_days
mean_days = float(train.drop_duplicates("number")["days"].mean())
print(f"\nLittle: lambda {lam:.3f}/day x mean days {mean_days:.1f} = {lam * mean_days:.1f} open issues; "
      f"observed mean open (sum over assignees, issues with k assignees counted k times) {sum(conc_mean.values()):.1f}; "
      f"total slots {sum(slots.values())}")

share = (train.pivot_table(index="assignee", columns="type", values="w", aggfunc="sum").reindex(index=people, columns=TYPES).fillna(0))
share = share / share.sum(axis=0)

out = {"n_days": n_days, "rates_per_day": rates, "types": TYPES, "assignees": people,
       "true_median_days": true_med.round(4).to_dict(orient="index"), "type_median_days": type_med.round(4).to_dict(),
       "sigma_log_days": round(sigma, 4), "history_counts": cnt.astype(int).to_dict(orient="index"),
       "slots": slots, "mean_open": conc_mean, "suitability_share": share.round(4).to_dict(orient="index"),
       "mean_days_in_system": mean_days,
       "overdue_days_q3": float(train.drop_duplicates("number")["days"].quantile(0.75)),
       "cleaning_threshold_days": THRESHOLD, "cleaning_removed_share": removed,
       "horizon_L": int(np.ceil(train.drop_duplicates("number")["days"].quantile(0.75)))}
(ROOT / "results" / "v8_calibration.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print("\nWritten: results/v8_calibration.json")
