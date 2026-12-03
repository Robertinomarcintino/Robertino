# -*- coding: utf-8 -*-
"""Figures of stage 3h (matplotlib, Agg). Footers: run ID, data hash, date range, cost model."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import runlog  # noqa: E402


def _save(fig, ctx, name):
    fig.text(0.01, 0.005, ctx.footer, fontsize=6, ha="left", va="bottom")
    p = ctx.figures / name
    fig.savefig(p, dpi=130)
    plt.close(fig)
    ctx.outputs.append(str(p))


def reading_pooled(reading: pd.DataFrame, kind: str, mode: str, part: str = "all") -> pd.DataFrame:
    d = reading[(reading["kind"] == kind) & (reading["mode"] == mode) & (reading["part"] == part)]
    g = d.groupby(["tf", "bucket"], as_index=False)[["n_signals", "n_trades", "sum_r"]].sum()
    g["mean_r"] = g["sum_r"] / g["n_trades"].where(g["n_trades"] > 0)
    return g


def make_figures(reading, h2df, deciles, ctx, pre=""):
    if len(reading):
        fig, axs = plt.subplots(2, 2, figsize=(10, 7))
        for r, kind in enumerate(("agree", "levels")):
            for c, mode in enumerate(("net", "zero")):
                ax = axs[r, c]
                g = reading_pooled(reading, kind, mode)
                for tf, d in g.groupby("tf"):
                    d = d.set_index("bucket").reindex(["0", "1", "2", "3+"])
                    ax.plot(d.index, d["mean_r"], marker="o", label=tf)
                ax.axhline(0, color="grey", lw=0.5)
                ax.set_title("mean R by %s, %s (every base signal alone, E1)" % (kind, "net of costs" if mode == "net" else "zero cost"), fontsize=8)
                ax.set_xlabel(kind)
                ax.set_ylabel("mean R")
                ax.legend(fontsize=7)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        _save(fig, ctx, pre + "reading_agree_levels.png")
    if len(deciles):
        fig, ax = plt.subplots(figsize=(6, 4))
        for tf, d in deciles[deciles["sample"] == "B"].groupby("tf"):
            ax.plot(d["decile"], d["mean_r"], marker="o", label=tf)
        ax.axhline(0, color="grey", lw=0.5)
        ax.set_title("H2: mean R in part B by decile of the prediction (frozen model)", fontsize=8)
        ax.set_xlabel("prediction decile (1 = lowest)")
        ax.set_ylabel("mean R net")
        ax.legend(fontsize=7)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        _save(fig, ctx, pre + "h2_deciles_B.png")
