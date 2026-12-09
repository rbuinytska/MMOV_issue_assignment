"""Figures for the paper (labels in Slovak, code in English).

Figure 1 is computed from the data (same filters as notebook v5, sections 1-2).
Figures 2 and 3 use the numbers of the Colab run of v5 = the tables in docs/clanok_SK.md,
so the figures and the tables of the paper show exactly the same values.

Usage:
    python tools/make_figures.py
    -> results/figures/obr1_rozptyl_casov.png, obr2_robustny_model.png, obr3_istota_klasifikatora.png (+ .pdf)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "MMOV_issue_assignment_v5_local.ipynb"
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# palette (validated: CVD-safe for 3 series; aqua is low-contrast -> always direct-labelled + own marker)
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight", "figure.facecolor": "white",
})


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}")
    plt.close(fig)
    print("Written:", OUT / f"{name}.png")


def load_train():
    # run notebook cells 3, 5, 7 (setup, filters, periods) to get exactly the same training rows
    cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
    ns = {"ISSUES_FILE": str(ROOT / "data/data/issues/python/cpython/0.parquet"), "PROJECT_DIR": str(OUT)}
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        for i in (3, 5, 7):
            src = cells[i]["source"]
            exec(src if isinstance(src, str) else "".join(src), ns)
    return ns["train"]


# ---------- Figure 1: spread of handling times, own vs others' issues ----------
def figure1():
    train = load_train()
    types = [("type-bug", "Chyba"), ("type-feature", "Nová funkcia"), ("docs", "Dokumentácia")]
    groups = [(True, "vlastné (autor = riešiteľ)", BLUE), (False, "cudzie", ORANGE)]
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    ypos, labels = [], []
    for k, (t, t_sk) in enumerate(types):
        for g, (own, _, color) in enumerate(groups):
            d = train[(train["type"] == t) & (train["self_assigned"] == own)]["days"].clip(lower=0.1).values
            y = k * 3 + g
            q5, q25, q50, q75, q95 = np.percentile(d, [5, 25, 50, 75, 95])
            ax.plot([q5, q95], [y, y], color=color, lw=1.2, solid_capstyle="round")
            ax.add_patch(plt.Rectangle((q25, y - 0.3), q75 - q25, 0.6, facecolor=color, alpha=0.25,
                                       edgecolor=color, lw=1.0))
            ax.plot([q50, q50], [y - 0.3, y + 0.3], color=color, lw=2.2)
            ax.text(q95 * 1.25, y, f"medián {q50:.1f} d  (n = {len(d)})".replace(".", ","),
                    va="center", fontsize=8, color=INK2)
        ypos.append(k * 3 + 0.5); labels.append(t_sk)
    ax.set_xscale("log")
    ax.set_xticks([0.1, 1, 10, 100, 1000])
    ax.set_xticklabels(["0,1", "1", "10", "100", "1 000"])
    ax.set_xlim(0.08, 12000)
    ax.set_yticks(ypos); ax.set_yticklabels(labels); ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Dni od vytvorenia po uzavretie (logaritmická os)")
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, alpha=0.5, edgecolor=c) for _, _, c in groups]
    ax.legend(handles, [l for _, l, _ in groups], loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=2)
    fig.text(0.0, -0.06, "Obdĺžnik: 25. – 75. percentil, zvislá čiara: medián, vodorovná čiara: 5. – 95. percentil. "
             "Trénovacie obdobie, 15 riešiteľov, 951 riadkov.", fontsize=7.5, color=INK2)
    save(fig, "obr1_rozptyl_casov")


# ---------- Figure 2: robust model by caution level gamma ----------
def figure2():
    gam = ["0", "0,5", "0,8", "0,9", "0,95"]
    x = np.arange(len(gam))
    promised = [52.7, 30.1, 10.3, 3.9, 1.7]                       # exam, promised (mean)
    exam_med = [-47.2, -19.4, 0.0, 0.0, 0.0]                      # exam, delivered (median)
    exam_lo, exam_hi = [-158, -120, -92, -63, -28], [9, 11, 7, 1, 0]
    sim = [23.2, 18.1, 11.8, 7.5, 5.0]                            # world with known truth (mean)
    sim_lo, sim_hi = [13, 11, 4, 0, 0], [29, 24, 19, 16, 12]

    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    ax.axhline(0, color=INK2, lw=0.9)
    off = 0.18
    h1, = ax.plot(x - off, promised, "o", color=ORANGE, ms=6, zorder=3)
    h2 = ax.errorbar(x, exam_med, yerr=[np.subtract(exam_med, exam_lo), np.subtract(exam_hi, exam_med)],
                     fmt="s", color=BLUE, ms=6, lw=1.2, capsize=0, zorder=3)
    h3 = ax.errorbar(x + off, sim, yerr=[np.subtract(sim, sim_lo), np.subtract(sim_hi, sim)],
                     fmt="^", color=AQUA, ms=7, lw=1.2, capsize=0, zorder=3)
    ax.legend([h1, h2, h3], ["sľúbená úspora (priemer)", "dosiahnutá na nevidených\npožiadavkách (medián)",
                             "nájdená vo svete so\nznámou pravdou (priemer)"],
              loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=3, fontsize=8, handletextpad=0.4)
    ax.set_xticks(x); ax.set_xticklabels(gam); ax.set_xlim(-0.5, len(gam) - 0.5)
    ax.set_xlabel("Úroveň opatrnosti γ (γ = 0: deterministický model)")
    ax.set_ylabel("Úspora času (%)")
    ax.set_ylim(-165, 62)
    ax.grid(axis="x", visible=False)
    fig.text(0.0, -0.05, "Zvislé čiary: 5. – 95. percentil (200 delení na polovice, resp. 100 simulácií). "
             "Pri γ ≥ 0,8 je typický výsledok na nevidených dátach 0 %.", fontsize=7.5, color=INK2)
    save(fig, "obr2_robustny_model")


# ---------- Figure 3: classifier accuracy by its confidence ----------
def figure3():
    bins = ["≤ 0,5", "0,5 – 0,7", "0,7 – 0,9", "> 0,9"]
    acc = [45.0, 57.1, 69.0, 91.1]
    n = [40, 168, 248, 730]
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    x = np.arange(len(bins))
    ax.bar(x, acc, width=0.55, color=BLUE, zorder=2)
    for xi, a, ni in zip(x, acc, n):
        ax.text(xi, a + 2, f"{a:.1f} %".replace(".", ","), ha="center", fontsize=8.5, color=INK)
        ax.text(xi, 4, f"n = {ni}", ha="center", fontsize=8, color="white")
    ax.axhline(68.3, color=INK2, lw=1, ls="--", zorder=3)
    ax.text(-0.45, 68.3 + 1.5, "základná úroveň „vždy chyba“ 68,3 %", ha="left", fontsize=8, color=INK2)
    ax.axhline(80.1, color=ORANGE, lw=1, ls=":", zorder=3)
    ax.text(-0.45, 80.1 + 1.5, "celková presnosť 80,1 %", ha="left", fontsize=8, color=INK2)
    ax.set_xticks(x); ax.set_xticklabels(bins)
    ax.set_xlabel("Istota klasifikátora (pravdepodobnosť zvoleného typu)")
    ax.set_ylabel("Správne určený typ (%)")
    ax.set_ylim(0, 102)
    ax.grid(axis="x", visible=False)
    fig.text(0.0, -0.06, "1 186 požiadaviek 15 riešiteľov; klasifikácia bez trénovania (DeBERTa-v3, zero-shot).",
             fontsize=7.5, color=INK2)
    save(fig, "obr3_istota_klasifikatora")


if __name__ == "__main__":
    figure1()
    figure2()
    figure3()
