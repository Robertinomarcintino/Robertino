# -*- coding: utf-8 -*-
"""Figures of stage 3j: mean R net by variant and timeframe (filter none, pooled over cells) and the share 'stopped, then right' of the setups against
random entries (filter none, pooled over cells and timeframes)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from research.p3_stopaudit import kernel as Q  # noqa: E402


def make_figures(compare, part1, ctx):
    if len(compare):
        d = compare[(compare["part"] == "all") & (compare["filter"] == "none") & (compare["kind"] == "net")]
        g = d.groupby(["tf", "exit"], as_index=False)[["n", "sum_r"]].sum()
        g["mean_r"] = g["sum_r"] / g["n"].where(g["n"] > 0)
        fig, ax = plt.subplots(figsize=(7, 4))
        x = np.arange(len(Q.VARIANTS))
        for off, tf in zip((-0.25, 0, 0.25), ("H1", "H4", "D1")):
            v = g[g["tf"] == tf].set_index("exit")["mean_r"].reindex(Q.VARIANTS)
            ax.bar(x + off, v.to_numpy(), width=0.25, label=tf)
        ax.axhline(0, color="grey", lw=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(Q.VARIANTS)
        ax.set_ylabel("mean R net, own risk")
        ax.set_title("Stop audit: mean R net by variant (filter none, all setups and cells pooled)", fontsize=8)
        ax.legend(fontsize=7)
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        fig.text(0.01, 0.005, ctx.footer, fontsize=6, ha="left", va="bottom")
        p = ctx.figures / "mean_r_by_variant.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        ctx.outputs.append(str(p))
    if len(part1):
        d = part1[(part1["level"] == "setup") & (part1["filter"] == "none") & (part1["part"] == "all")]
        if len(d):
            d = d.sort_values("setup", key=lambda s: [(x[0] != "S", int(x[1:])) for x in s])
            fig, ax = plt.subplots(figsize=(10, 4))
            x = np.arange(len(d))
            ax.errorbar(x, d["share_right_rand_mean"], yerr=[d["share_right_rand_mean"] - d["share_right_rand_lo"], d["share_right_rand_hi"] - d["share_right_rand_mean"]],
                        fmt="o", color="grey", capsize=2, label="random entries: mean and 95% band of 20 sets")
            ax.plot(x, d["share_right_real"], "rs", label="setups")
            ax.set_xticks(x)
            ax.set_xticklabels(d["setup"], rotation=90, fontsize=6)
            ax.set_ylabel("share of stopped trades that later reach the target")
            ax.set_title("Stopped, then right: setups against random entries (filter none, all cells, parts A and B)", fontsize=8)
            ax.legend(fontsize=7)
            fig.tight_layout(rect=(0, 0.04, 1, 1))
            fig.text(0.01, 0.005, ctx.footer, fontsize=6, ha="left", va="bottom")
            p = ctx.figures / "stopped_then_right.png"
            fig.savefig(p, dpi=130)
            plt.close(fig)
            ctx.outputs.append(str(p))
