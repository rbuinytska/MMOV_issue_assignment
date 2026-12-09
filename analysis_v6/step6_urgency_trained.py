"""Model v6, step 6: a trained urgency classifier (TF-IDF + logistic regression), compared with zero-shot.

Training: all CPython issues (not PRs) created in the training period [2022-05-01, 2025-01-01), with the
same text cleaning as notebook v5. Regularisation C chosen by 5-fold cross-validation (average precision).
Test: issues created in 2025 (never seen in training) - those of the 15 model assignees and all of them.
For the training-period issues of the 15 assignees, out-of-fold predictions are saved (each text scored by a
model that did not see it), so that step 5 can build an honest confusion matrix.

Usage:  python analysis_v6/step6_urgency_trained.py   (needs results/v6_urgency_predictions.csv from step 4)
Output: results/v6_urgency_trained_eval.csv, adds column p_trained to results/v6_urgency_predictions.csv
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NB, ROOT, URGENT_LABELS  # noqa: E402

cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
ns = {"ISSUES_FILE": str(ROOT / "data/data/issues/python/cpython/0.parquet"), "PROJECT_DIR": "/dev/null"}
with contextlib.redirect_stdout(io.StringIO()):
    for i in (3, 5, 7, 31, 33):                       # filters, periods, texts, clean_body()
        src = cells[i]["source"]
        exec(src if isinstance(src, str) else "".join(src), ns)
issues, clean_body = ns["issues"], ns["clean_body"]


def prepare(d):
    d = d.copy()
    d["urgent"] = d["label_list"].apply(lambda z: bool(URGENT_LABELS & set(z)))
    d["input"] = d["title"].fillna("").astype(str) + ". " + d["body"].fillna("").astype(str).apply(clean_body).str[:1500]
    return d


all_tr = prepare(issues[(issues["created"] >= ns["TRAIN_START"]) & (issues["created"] < ns["TRAIN_END"])])
all_te = prepare(issues[(issues["created"] >= ns["TEST_START"]) & (issues["created"] < ns["TEST_END"])])
print(f"Training issues: {len(all_tr)} (urgent {int(all_tr['urgent'].sum())}, {all_tr['urgent'].mean():.1%}) | "
      f"test 2025: {len(all_te)} (urgent {int(all_te['urgent'].sum())})")

pipe = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=50000),
                     LogisticRegression(class_weight="balanced", max_iter=2000))
cv = StratifiedKFold(5, shuffle=True, random_state=0)
grid = GridSearchCV(pipe, {"logisticregression__C": [0.1, 0.3, 1, 3, 10]}, scoring="average_precision", cv=cv)
grid.fit(all_tr["input"], all_tr["urgent"])
print("Chosen C:", grid.best_params_["logisticregression__C"], f"(CV average precision {grid.best_score_:.3f})")
model = grid.best_estimator_

# most informative words (for interpretation)
vec, lr = model.named_steps["tfidfvectorizer"], model.named_steps["logisticregression"]
coef = pd.Series(lr.coef_[0], index=vec.get_feature_names_out()).sort_values()
print("Words pointing to urgent:", ", ".join(coef.tail(15).index[::-1]))

# ---- comparison on the 2025 issues of the 15 assignees (same texts as zero-shot) ----
ev = pd.read_csv(ROOT / "results" / "v6_urgency_predictions.csv", parse_dates=["created"])
texts = ns["texts"].set_index("number")
ev["input"] = ev["number"].map(texts["input"])
is_tr = (ev["created"] >= ns["TRAIN_START"]) & (ev["created"] < ns["TRAIN_END"])
ev["p_trained"] = model.predict_proba(ev["input"])[:, 1]
# out-of-fold scores for training-period texts: refit on all training issues except the fold
tr_numbers = set(ev.loc[is_tr, "number"])
oof = pd.Series(cross_val_predict(model, all_tr["input"], all_tr["urgent"], cv=cv, method="predict_proba")[:, 1],
                index=all_tr["number"].values)
ev.loc[is_tr, "p_trained"] = ev.loc[is_tr, "number"].map(oof).values

base_rate = all_tr["urgent"].mean()


def scores(y, p, q):
    k = max(1, int(round(q * len(y))))
    top = np.argsort(-np.asarray(p))[:k]
    return {"n": len(y), "urgent": int(np.sum(y)), "ROC-AUC": roc_auc_score(y, p), "PR-AUC": average_precision_score(y, p),
            f"precision top {q:.0%}": np.asarray(y)[top].mean(), f"recall top {q:.0%}": np.asarray(y)[top].sum() / max(np.sum(y), 1)}


te = ev[(ev["created"] >= ns["TEST_START"]) & (ev["created"] < ns["TEST_END"])]
rows = []
for name, d, col in [("2025, 15 assignees: zero-shot", te, "p_urgent"), ("2025, 15 assignees: trained", te, "p_trained"),
                     ("training period (out-of-fold), 15 assignees: zero-shot", ev[is_tr], "p_urgent"),
                     ("training period (out-of-fold), 15 assignees: trained", ev[is_tr], "p_trained")]:
    rows.append({"set": name, **scores(d["urgent"].values, d[col].values, base_rate)})
p_all = model.predict_proba(all_te["input"])[:, 1]
rows.append({"set": "2025, all issues: trained", **scores(all_te["urgent"].values, p_all, base_rate)})
res = pd.DataFrame(rows).set_index("set")
print(f"\nTest results (top share = training base rate {base_rate:.1%}):")
print(res.round(3).to_string())

res.round(4).to_csv(ROOT / "results" / "v6_urgency_trained_eval.csv")
ev.drop(columns="input").to_csv(ROOT / "results" / "v6_urgency_predictions.csv", index=False)
print("\nWritten: results/v6_urgency_trained_eval.csv; column p_trained added to results/v6_urgency_predictions.csv")
