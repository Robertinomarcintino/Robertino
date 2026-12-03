# -*- coding: utf-8 -*-
"""Plain figures for stage 3f; every figure carries the run footer."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from research.p3_setups.sim import stats  # noqa: E402

TF_COL = {"H1": "#1f5fa8", "H4": "#e08a1e", "D1": "#2a9d5c"}


def _save(fig, ctx, name):
    fig.text(0.005, 0.004, ctx.footer, fontsize=6, color="#444444", ha="left", va="bottom")
    p = ctx.figures / name
    fig.savefig(p, dpi=110)
    ctx.outputs.append(str(p))


def pooled_by_family(wide):
    rows = []
    for s, d in wide.groupby("setup", sort=False):
        r = {"setup": s}
        for p in ("A", "B"):
            n, m = d["n_" + p].fillna(0).to_numpy(), d["mean_r_" + p].fillna(0).to_numpy()
            r["n_" + p] = n.sum()
            r["mean_" + p] = (n * m).sum() / n.sum() if n.sum() else np.nan
        rows.append(r)
    return rows


def make_figures(wide, ctx):
    rows = pooled_by_family(wide)
    x = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(x - 0.2, [r["mean_A"] for r in rows], 0.4, label="part A", color="#1f5fa8")
    ax.bar(x + 0.2, [r["mean_B"] for r in rows], 0.4, label="part B", color="#e08a1e")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels([r["setup"] for r in rows])
    ax.set_ylabel("pooled mean R per trade, after costs")
    ax.legend(fontsize=8)
    ax.set_title("Stage 3f: pooled mean R by family (all definitions and cells, trade-weighted)", fontsize=10)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    _save(fig, ctx, "i_mean_r_by_family.png")
    plt.close(fig)
    d = wide[np.isfinite(wide["t_weekly_A"]) & np.isfinite(wide["t_weekly_B"])]
    fig, ax = plt.subplots(figsize=(7, 6))
    for tf, g in d.groupby("tf"):
        ax.scatter(g["t_weekly_A"], g["t_weekly_B"], s=7, alpha=0.45, color=TF_COL.get(tf, "grey"), label="%s (%d)" % (tf, len(g)))
    sv = d[d["survivor"]]
    if len(sv):
        ax.scatter(sv["t_weekly_A"], sv["t_weekly_B"], s=40, facecolors="none", edgecolors="#c0392b", lw=1.5, label="survivors (%d)" % len(sv))
    ax.axvline(stats.A_T_MIN, color="#c0392b", lw=0.8)
    ax.axhline(stats.B_T_MIN, color="#c0392b", lw=0.8)
    ax.axhline(0, color="k", lw=0.5)
    ax.axvline(0, color="k", lw=0.5)
    ax.set_xlabel("weekly t, part A")
    ax.set_ylabel("weekly t, part B")
    ax.legend(fontsize=7)
    ax.set_title("Stage 3f: weekly t of every definition x cell (n = %d); red lines = survivor thresholds" % len(d), fontsize=9)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    _save(fig, ctx, "i_partA_vs_partB.png")
    plt.close(fig)
