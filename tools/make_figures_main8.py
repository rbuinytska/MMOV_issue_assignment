"""Figures of the final main experiment (analysis_v8/main8.py, analysis_v8/analyze_main8.py) from results/v8_main_levels.csv.

Obr. 1  share of urgent issues overdue against the epsilon bound E (0, 0.5, 1, 2, 4, 8 days, no constraint = original
        S-DABT), one panel per slot level except the most ample one, one line per urgency labelling.
Obr. 2  overdue shares of urgent and of other issues by number of slots at E = 0.

Usage:  python tools/make_figures_main8.py  ->  results/figures/obr1_kompromis.{png,pdf}, obr2_miesta.{png,pdf}
Labels in Slovak (figures go into the paper). Palette checked with the dataviz validator (light): all checks pass,
aqua below 3:1 contrast -> own marker and legend.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
lev = pd.read_csv(ROOT / "results" / "v8_main_levels.csv")

BLUE, ORANGE, AQUA, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#6250d6"
INK, INK2, GRID, REF = "#0b0b0b", "#52514e", "#e4e3df", "#8a8984"
SERIES = [("random", "náhodné označenie", REF, "o", "--"), ("zero-shot", "bez trénovania", BLUE, "o", "-"),
          ("trained", "natrénovaný", ORANGE, "s", "-"), ("perfect", "dokonalé štítky", AQUA, "D", "-")]
CURVE = ["E=0", "E=0.5", "E=1", "E=2", "E=4", "E=8"]
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False})
CAPS = sorted(lev.capacity.unique(), reverse=True)
SLOTS = {c: int(lev.loc[lev.capacity == c, "slots"].iloc[0]) for c in CAPS}


def row(cap, lab, pt):
    return lev[(lev.capacity == cap) & (lev.labels == lab) & (lev.point == pt)].iloc[0]


# ---------- Obr. 1 ----------
# With the mean-based planner the S-DABT value changes by less than its noise, so the figure shows the urgent overdue
# share against the bound E (no constraint = original S-DABT); the values are in v8_main_output.txt.
PANELS = CAPS[1:]                                     # the most ample level has almost no effect
TICKS = ["0", "0,5", "1", "2", "4", "8", "bez\nhranice"]
fig, axes = plt.subplots(1, len(PANELS), figsize=(8.4, 3.6), sharey=False)
for ax, cap in zip(axes, PANELS):
    s = row(cap, "none", "none")
    for lab, name, col, mk, ls in SERIES:
        g = lev[(lev.capacity == cap) & (lev.labels == lab) & lev.point.isin(CURVE)].copy()
        g["o"] = g.point.map(CURVE.index); g = g.sort_values("o")
        ys = list(100 * g.urgent_overdue_share) + [100 * s.urgent_overdue_share]
        ax.plot(range(len(ys)), ys, ls, color=col, lw=1.6 if lab == "random" else 2, marker=mk, ms=4.5, mec="white", mew=1,
                label=name, zorder=3)
    ax.plot(len(CURVE), 100 * s.urgent_overdue_share, marker="X", ms=9, color=INK2, mec="white", mew=1.2, ls="none",
            label="pôvodná S-DABT", zorder=5)
    ax.set_title(f"{SLOTS[cap]} miest riešiteľov", fontsize=9, color=INK)
    ax.set_xticks(range(len(TICKS))); ax.set_xticklabels(TICKS)
    ax.set_xlabel("hranica E (dni na súrnu požiadavku)")
    ax.set_ylim(0, 100 * s.urgent_overdue_share * 1.15)
axes[0].set_ylabel("súrne po termíne (%)")
h, lab_ = axes[0].get_legend_handles_labels()
fig.legend(h, lab_, loc="lower center", ncol=5, fontsize=8)
fig.tight_layout(rect=(0, 0.08, 1, 1))
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"obr1_kompromis.{ext}", dpi=300)
plt.close(fig)

# ---------- Obr. 2 ----------
fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4))
xs = [SLOTS[c] for c in CAPS]
for ax, m, title in ((axes[0], "urgent_overdue_share", "súrne požiadavky"), (axes[1], "normal_overdue_share", "ostatné požiadavky")):
    ax.plot(xs, [100 * row(c, "none", "none")[m] for c in CAPS], "-", color=INK2, lw=2, marker="X", ms=7, mec="white",
            label="pôvodná S-DABT", zorder=3)
    for lab, name, col, mk, ls in SERIES:
        ax.plot(xs, [100 * row(c, lab, "E=0")[m] for c in CAPS], ls, color=col, lw=1.6 if lab == "random" else 2, marker=mk,
                ms=4.5, mec="white", mew=1, label=name, zorder=3)
    ax.plot(xs, [100 * row(c, "all", "E=0")[m] for c in CAPS], ":", color=VIOLET, lw=2, marker="^", ms=6, mec="white",
            label="oneskorenie všetkých", zorder=3)
    ax.set_title(title, fontsize=9, color=INK)
    ax.set_xlabel("počet miest riešiteľov")
    ax.set_xticks(xs)
    ax.invert_xaxis()
    ax.set_ylim(bottom=0)
axes[0].set_ylabel("po termíne (%)")
h, lab_ = axes[0].get_legend_handles_labels()
fig.legend(h, lab_, loc="lower center", ncol=6, fontsize=7.5)
fig.tight_layout(rect=(0, 0.09, 1, 1))
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"obr2_miesta.{ext}", dpi=300)
plt.close(fig)
print("Written: results/figures/obr1_kompromis.{png,pdf}, obr2_miesta.{png,pdf}")
