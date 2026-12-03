# -*- coding: utf-8 -*-
"""Plain figures of stage 3g. Every figure carries the run footer (run ID, data hash, date range, cost model, date)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

COL = ["#1f5fa8", "#e08a1e", "#2a9d5c", "#7b3f98", "#c0392b", "#555555"]


def _save(fig, path, footer):
    fig.text(0.005, 0.004, footer, fontsize=6, color="#444444", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return str(path)


def make(part, wide, acc, figures, footer) -> list:
    out = []
    if not len(wide):
        return out
    fig, ax = plt.subplots(figsize=(7, 5.5))
    keys = list(dict.fromkeys(wide["filter"]))
    for k, key in enumerate(keys):
        d = wide[wide["filter"] == key]
        ax.scatter(d["mean_r_A"], d["mean_r_B"], s=22, color=COL[k % len(COL)], label=key, alpha=0.8)
    ax.axhline(0, color="#999999", lw=0.8)
    ax.axvline(0, color="#999999", lw=0.8)
    ax.set_xlabel("mean R per episode, part A")
    ax.set_ylabel("mean R per episode, part B")
    ax.set_title("%s: every definition x cell, part A against part B" % part)
    ax.legend(fontsize=8, title="entry / base / origin")
    out.append(_save(fig, figures / ("s3g_%s_meanR_A_vs_B.png" % part), footer))
    d = acc.copy()
    fig, ax = plt.subplots(figsize=(7, 5.5))
    for k, key in enumerate(list(dict.fromkeys(d["filter"]))):
        e = d[d["filter"] == key]
        ax.scatter(e["max_dd_pct"], e["net_usd"], s=22, color=COL[k % len(COL)], label=key, alpha=0.8)
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_xlabel("max drawdown of daily marked-to-market equity (%)")
    ax.set_ylabel("net result over the discovery period (USD, start 10,000)")
    ax.set_title("%s: account view, every definition x cell" % part)
    ax.legend(fontsize=8, title="entry / base / origin")
    out.append(_save(fig, figures / ("s3g_%s_account.png" % part), footer))
    return out
