"""Model v6, step 4: urgency of an issue from its text (zero-shot, no training on our data).

Texts and cleaning are exactly those of notebook v5 (cells 31, 33). Reference = urgency labels
(release-blocker, deferred-blocker, type-crash, type-security). One hypothesis, multi_label scoring
-> probability that the issue is urgent. The threshold 0.5 is fixed in advance (not tuned on these data).

Usage:  python analysis_v6/step4_urgency_nlp.py
Output: results/nlp_urgency_<hash>.csv (cache), results/v6_urgency_eval.csv
"""
import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_fscore_support, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NB, ROOT, URGENT_LABELS  # noqa: E402

MODEL = "MoritzLaurer/deberta-v3-base-zeroshot-v2.0"
LABEL = "urgent: it reports a crash, a security vulnerability or a problem that blocks a release"
TEMPLATE = "This GitHub issue is {}."
THRESHOLD = 0.5

cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
ns = {"ISSUES_FILE": str(ROOT / "data/data/issues/python/cpython/0.parquet"), "PROJECT_DIR": "/dev/null"}
with contextlib.redirect_stdout(io.StringIO()):
    for i in (3, 5, 7, 31, 33):
        src = cells[i]["source"]
        exec(src if isinstance(src, str) else "".join(src), ns)
texts, top, in_period = ns["texts"], ns["top_data"], ns["in_period"]
labels = top.drop_duplicates("number").set_index("number")["label_list"]
texts["urgent"] = texts["number"].map(lambda n: bool(URGENT_LABELS & set(labels[n])))
print(f"Texts: {len(texts)}, urgent by label: {int(texts['urgent'].sum())} ({texts['urgent'].mean():.1%})")

key = hashlib.md5(("\n".join(texts["number"].astype(str) + "|" + texts["input"]) + MODEL + LABEL + TEMPLATE)
                  .encode("utf-8")).hexdigest()[:12]
cache = ROOT / "results" / f"nlp_urgency_{key}.csv"
if cache.exists():
    preds = pd.read_csv(cache)
    print("Loaded cached predictions:", cache.name)
else:
    import torch
    from transformers import pipeline
    device = "mps" if torch.backends.mps.is_available() else -1
    print("Device:", device)
    clf = pipeline("zero-shot-classification", model=MODEL, device=device)
    out = clf(texts["input"].tolist(), candidate_labels=[LABEL], hypothesis_template=TEMPLATE,
              multi_label=True, batch_size=16)
    preds = pd.DataFrame({"number": texts["number"].values, "p_urgent": [o["scores"][0] for o in out]})
    preds.to_csv(cache, index=False)
    print("Saved predictions:", cache.name)

ev = texts[["number", "type", "created", "urgent"]].merge(preds, on="number")
y, p = ev["urgent"].values, ev["p_urgent"].values
yhat = p >= THRESHOLD
prec, rec, f1, _ = precision_recall_fscore_support(y, yhat, average="binary", zero_division=0)
cm = confusion_matrix(y, yhat, labels=[False, True])
print(f"\nThreshold {THRESHOLD}: predicted urgent {yhat.sum()} | precision {prec:.2f}, recall {rec:.2f}, F1 {f1:.2f}")
print("Confusion matrix (rows true not urgent / urgent; columns predicted not urgent / urgent):"); print(cm)
print(f"Threshold-free: ROC-AUC {roc_auc_score(y, p):.3f}, PR-AUC (average precision) {average_precision_score(y, p):.3f} "
      f"(random = base rate {y.mean():.3f})")

# precision among the k most urgent-looking issues (how a triager would use it)
order = np.argsort(-p)
topk = {k: y[order[:k]].mean() for k in (25, 50, 100)}
print("Share truly urgent among the k highest scores:", {k: f"{v:.0%}" for k, v in topk.items()})
for period, d in [("training", in_period(ev, ns["TRAIN_START"], ns["TRAIN_END"])), ("2025", in_period(ev, ns["TEST_START"], ns["TEST_END"]))]:
    if d["urgent"].sum():
        print(f"  {period}: n = {len(d)}, urgent {int(d['urgent'].sum())}, ROC-AUC {roc_auc_score(d['urgent'], d['p_urgent']):.3f}, "
              f"PR-AUC {average_precision_score(d['urgent'], d['p_urgent']):.3f}")

pd.DataFrame([{"n": len(ev), "urgent": int(y.sum()), "base_rate": y.mean(), "threshold": THRESHOLD,
               "predicted_urgent": int(yhat.sum()), "precision": prec, "recall": rec, "f1": f1,
               "roc_auc": roc_auc_score(y, p), "pr_auc": average_precision_score(y, p),
               **{f"precision_top{k}": v for k, v in topk.items()}}]).round(4).to_csv(ROOT / "results" / "v6_urgency_eval.csv", index=False)
ev.to_csv(ROOT / "results" / "v6_urgency_predictions.csv", index=False)
print("\nWritten: results/v6_urgency_eval.csv, results/v6_urgency_predictions.csv")
