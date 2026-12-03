# -*- coding: utf-8 -*-
"""Plain figures for stage 3. Every figure carries the run footer (run ID, data hash, date range, cost model, date)."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import stats  # noqa: E402

EXIT_COL = {"E1": "#1f5fa8", "E2": "#e08a1e", "E3": "#2a9d5c", "EN": "#7b3f98"}
TF_COL = {"H1": "#1f5fa8", "H4": "#e08a1e", "D1": "#2a9d5c"}


def _save(fig, ctx, name):
    fig.text(0.005, 0.004, ctx.footer, fontsize=6, color="#444444", ha="left", va="bottom")
    p = ctx.figures / name
    fig.savefig(p, dpi=110)
    ctx.outputs.append(str(p))


def pooled_mean(wide: pd.DataFrame) -> pd.DataFrame:
    """Trade-weighted mean R over cells (part all, both sides) per tf, setup, filter, exit."""
    d = wide.copy()
    d["w"] = d["n_all"].fillna(0)
    d["wr"] = d["w"] * d["mean_r_all"].fillna(0)
    g = d.groupby(["tf", "setup", "filter", "exit"], sort=False).agg(n=("w", "sum"), wr=("wr", "sum")).reset_index()
    g["mean_r"] = np.where(g["n"] > 0, g["wr"] / g["n"].where(g["n"] > 0, 1), np.nan)
    return g


def mean_r_by_setup(wide, ctx):
    g = pooled_mean(wide)
    for tf in sorted(g["tf"].unique()):
        d = g[g["tf"] == tf]
        filters = [f for f in ("none", "trend", "trend_session") if f in set(d["filter"])]
        setups = list(dict.fromkeys(d["setup"]))
        fig, axes = plt.subplots(len(filters), 1, figsize=(max(8, 0.9 * len(setups) + 3), 3.6 * len(filters)), squeeze=False, sharey=True)
        for fi, f in enumerate(filters):
            ax = axes[fi][0]
            exits = [e for e in ("E1", "E2", "E3", "EN") if e in set(d["exit"])]
            wbar = 0.8 / max(len(exits), 1)
            for ei, e in enumerate(exits):
                y = [d[(d["setup"] == s) & (d["filter"] == f) & (d["exit"] == e)]["mean_r"].mean() for s in setups]
                ax.bar(np.arange(len(setups)) + (ei - (len(exits) - 1) / 2) * wbar, y, wbar, color=EXIT_COL[e], label=e)
            ax.axhline(0, color="k", lw=0.6)
            ax.set_xticks(range(len(setups)))
            ax.set_xticklabels(setups)
            ax.set_ylabel("mean R per trade\n(all cells, filter: %s)" % f, fontsize=8)
            if fi == 0:
                ax.legend(fontsize=7, ncol=4)
        fig.suptitle("Stage 3 %s: mean R after costs by setup and exit (trade-weighted over cells, parts A and B together)" % tf, fontsize=10)
        fig.tight_layout(rect=(0, 0.02, 1, 0.97))
        _save(fig, ctx, "s3_mean_r_by_setup_exit_%s.png" % tf)
        plt.close(fig)


def a_vs_b_scatter(wide, ctx):
    d = wide[np.isfinite(wide["t_weekly_A"]) & np.isfinite(wide["t_weekly_B"])]
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    ax = axes[0]
    for tf, g in d.groupby("tf"):
        ax.scatter(g["t_weekly_A"], g["t_weekly_B"], s=7, alpha=0.45, color=TF_COL.get(tf, "grey"), label="%s (%d)" % (tf, len(g)))
    sv = d[d["survivor"]]
    if len(sv):
        ax.scatter(sv["t_weekly_A"], sv["t_weekly_B"], s=40, facecolors="none", edgecolors="#c0392b", lw=1.5, label="survivors (%d)" % len(sv))
    xl, yl = ax.get_xlim(), ax.get_ylim()
    ax.axvspan(stats.A_T_MIN, max(xl[1], stats.A_T_MIN + 1), ymin=0, ymax=1, color="#c0392b", alpha=0.05)
    ax.fill_betweenx([stats.B_T_MIN, max(yl[1], stats.B_T_MIN + 1)], stats.A_T_MIN, max(xl[1], stats.A_T_MIN + 1), color="#c0392b", alpha=0.15,
                     label="survivor region (t_A >= 3 and t_B >= 2)")
    ax.axhline(0, color="k", lw=0.5)
    ax.axvline(0, color="k", lw=0.5)
    ax.set_xlim(xl)
    ax.set_ylim(yl)
    ax.set_xlabel("weekly t, part A")
    ax.set_ylabel("weekly t, part B")
    ax.legend(fontsize=7, loc="best")
    ax.set_title("weekly t: every definition x cell (n = %d)" % len(d), fontsize=10)
    ax = axes[1]
    dm = d[(d["n_A"] > 0) & (d["n_B"] > 0)]
    for tf, g in dm.groupby("tf"):
        ax.scatter(g["mean_r_A"], g["mean_r_B"], s=7, alpha=0.45, color=TF_COL.get(tf, "grey"), label=tf)
    sv = dm[dm["survivor"]]
    if len(sv):
        ax.scatter(sv["mean_r_A"], sv["mean_r_B"], s=40, facecolors="none", edgecolors="#c0392b", lw=1.5, label="survivors")
    ax.axhline(0, color="k", lw=0.5)
    ax.axvline(0, color="k", lw=0.5)
    xl, yl = ax.get_xlim(), ax.get_ylim()
    ax.fill_between([0, max(xl[1], 0.1)], 0, max(yl[1], 0.1), color="#c0392b", alpha=0.08, label="positive in both parts")
    ax.set_xlim(xl)
    ax.set_ylim(yl)
    ax.set_xlabel("mean R, part A")
    ax.set_ylabel("mean R, part B")
    ax.legend(fontsize=7)
    ax.set_title("mean R after costs, part A against part B", fontsize=10)
    fig.suptitle("Stage 3: part A against part B for all %d definitions x cells with trades in both parts" % len(d), fontsize=10)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    _save(fig, ctx, "s3_partA_vs_partB.png")
    plt.close(fig)


def make_figures(wide, ctx):
    mean_r_by_setup(wide, ctx)
    a_vs_b_scatter(wide, ctx)
