"""Figures of model v8 (docs/model_v8.md) from results/v8_tradeoff.csv (written by analysis_v8/analyze8.py).

Obr. 4  trade-off curve of the daily epsilon-constraint: S-DABT objective value per issue vs share of urgent issues
        overdue, one panel per capacity, one line per urgency labelling (points: allowed extra delay E = 0, 0.5, 1, 2,
        4, 8 days per urgent issue and no constraint), original S-DABT as reference.
Obr. 5  overdue shares of urgent and of other issues by number of slots: original S-DABT vs urgency from text (lam = 0).

Usage:  python tools/make_figures_v8.py   ->  results/figures/obr4_kompromis.{png,pdf}, obr5_hodnota_informacie.{png,pdf}
Labels in Slovak (figures go into the paper).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
lev = pd.read_csv(ROOT / "results" / "v8_tradeoff.csv")

# palette (validated: CVD-safe for 3 series; aqua is low-contrast -> direct labels + own marker)
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID, REF = "#0b0b0b", "#52514e", "#e4e3df", "#8a8984"
SERIES = [("zero-shot", "bez trénovania", BLUE, "o"), ("trained", "natrénovaný", ORANGE, "s"),
          ("perfect", "dokonalé štítky", AQUA, "D")]
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False})
CAPS = sorted(lev["capacity"].unique(), reverse=True)
SLOTS = {1.0: 47, 0.75: 41, 0.65: 27}

# ---------- Obr. 4: trade-off curve ----------
fig, axes = plt.subplots(1, 3, figsize=(10, 3.4))
for ax, cap in zip(axes, CAPS):
    s = lev[(lev.capacity == cap) & (lev.labels == "none")].iloc[0]
    for lab, name, col, mk in SERIES:
        g = lev[(lev.capacity == cap) & (lev.labels == lab) & lev.E.notna()].sort_values("E")
        ax.plot(g["mean_value"], 100 * g["urgent_overdue_share"], "-", color=col, lw=2, marker=mk, ms=5,
                mec="white", mew=1.2, label=name, zorder=3)
    ax.plot(s["mean_value"], 100 * s["urgent_overdue_share"], marker="X", ms=9, color=REF, mec="white", mew=1.2,
            ls="none", label="pôvodná S-DABT", zorder=4)
    g = lev[(lev.capacity == cap) & (lev.labels == "perfect")]
    for pt, txt in (("lam=0", "E = 0"), ("E=2", "E = 2")):
        r = g[g.point == pt].iloc[0]
        ax.annotate(txt, (r["mean_value"], 100 * r["urgent_overdue_share"]), xytext=(8, 5),
                    textcoords="offset points", fontsize=8, color=INK2)
    ax.set_title(f"{SLOTS[cap]} miest riešiteľov", fontsize=9, color=INK)
    ax.set_xlabel("hodnota cieľa S-DABT na požiadavku")
    ax.set_ylim(bottom=0)
axes[0].set_ylabel("súrne po termíne (%)")
h, lab_ = axes[0].get_legend_handles_labels()
fig.legend(h, lab_, loc="lower center", ncol=4, fontsize=8)
fig.tight_layout(rect=(0, 0.08, 1, 1))
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"obr4_kompromis.{ext}", dpi=300)
plt.close(fig)

# ---------- Obr. 5: value of the text indicator by number of slots ----------
fig, axes = plt.subplots(1, 2, figsize=(8, 3.2), sharey=False)
xs = [SLOTS[c] for c in CAPS]
for ax, col_name, title in ((axes[0], "urgent_overdue_share", "súrne požiadavky"),
                            (axes[1], "normal_overdue_share", "ostatné požiadavky")):
    base = [100 * lev[(lev.capacity == c) & (lev.labels == "none")][col_name].iloc[0] for c in CAPS]
    ax.plot(xs, base, "-", color=REF, lw=2, marker="X", ms=7, mec="white", mew=1, label="pôvodná S-DABT", zorder=3)
    for lab, name, col, mk in SERIES:
        y = [100 * lev[(lev.capacity == c) & (lev.labels == lab) & (lev.point == "lam=0")][col_name].iloc[0] for c in CAPS]
        ax.plot(xs, y, "-", color=col, lw=2, marker=mk, ms=5, mec="white", mew=1.2, label=name, zorder=3)
    ax.set_title(title, fontsize=9, color=INK)
    ax.set_xlabel("počet miest riešiteľov")
    ax.set_xticks(xs)
    ax.invert_xaxis()
    ax.set_ylim(bottom=0)
axes[0].set_ylabel("po termíne (%)")
axes[0].legend(loc="upper left", fontsize=8)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"obr5_hodnota_informacie.{ext}", dpi=300)
plt.close(fig)
print("Written: results/figures/obr4_kompromis.{png,pdf}, obr5_hodnota_informacie.{png,pdf}")
