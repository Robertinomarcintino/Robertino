# -*- coding: utf-8 -*-
"""Figure of stage 3i: mean R of the original E1 and of the mirror per setup (all cells pooled, filter none, net and zero cost)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


def pooled(compare, tf=None, groups=None):
    d = compare[(compare["part"] == "all") & (compare["filter"] == "none")]
    if tf is not None:
        d = d[d["tf"] == tf]
    if groups is not None:
        d = d[d["group"].isin(groups)]
    g = d.groupby(["setup", "kind"], as_index=False)[["n", "n_win", "sum_win", "n_loss", "sum_loss", "sum_r"]].sum()
    g["mean_r"] = g["sum_r"] / g["n"].where(g["n"] > 0)
    return g


def make_figures(compare, ctx):
    if not len(compare):
        return
    fig, axs = plt.subplots(1, 3, figsize=(15, 5), sharey=True)
    for ax, tf in zip(axs, ("H1", "H4", "D1")):
        g = pooled(compare, tf)
        setups = sorted(g["setup"].unique(), key=lambda s: (s[0] != "S", int(s[1:])))
        x = np.arange(len(setups))
        for off, kind, col in ((-0.3, "original_net", "tab:blue"), (-0.1, "original_zero", "lightblue"), (0.1, "mirror_net", "tab:red"), (0.3, "mirror_zero", "salmon")):
            v = g[g["kind"] == kind].set_index("setup")["mean_r"].reindex(setups)
            ax.bar(x + off, v.to_numpy(), width=0.2, color=col, label=kind)
        ax.axhline(0, color="grey", lw=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(setups, rotation=90, fontsize=6)
        ax.set_title("%s: mean R by setup, filter none, own risk" % tf, fontsize=8)
    axs[0].legend(fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.text(0.01, 0.005, ctx.footer, fontsize=6, ha="left", va="bottom")
    p = ctx.figures / "mean_r_by_setup.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    ctx.outputs.append(str(p))
