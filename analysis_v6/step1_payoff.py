"""Model v6, step 1: payoff table of the four criteria (docs/model_v6.md).

Each criterion is minimised on its own (lexicographic: ties broken by the sum of the other
criteria, each scaled by its value in the actual state) and all four values are recorded.

Usage:  python analysis_v6/step1_payoff.py
Output: results/v6_payoff_table.csv
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, Model, load_v5  # noqa: E402
from common import payoff as payoff_table  # noqa: E402

ns = load_v5()
model = Model(ns["train"], ns["people"], ns["TYPES"], ns["n_quarters"])
print(f"Edges {len(model.E)}, variables p and m: {model.n} each | urgent load "
      f"{(model.a * model.S).sum():.1f} of {model.a.sum():.1f} issues per quarter")

out = []
for level, seed in [(0.5, 11), (0.8, 11)]:
    L, U = model.intervals(level, seed)
    t, _ = payoff_table(model, model.criteria(L, U))
    t = t.round(2)
    print(f"\n=== Payoff table, gamma = {level} (rows: criterion minimised; columns: value of each criterion) ===")
    print(t.to_string())
    t.insert(0, "gamma", level)
    out.append(t.rename_axis("minimised").reset_index())

pd.concat(out).to_csv(ROOT / "results" / "v6_payoff_table.csv", index=False)
print("\nWritten: results/v6_payoff_table.csv")
