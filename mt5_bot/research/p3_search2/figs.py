# -*- coding: utf-8 -*-
"""Plain figures for stage 2. Every figure carries the run footer (run ID, data hash, date range, cost model, date)."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

COL = {"up": "#c0392b", "down": "#1f5fa8", "both": "#222222", "long": "#1f5fa8", "short": "#c0392b"}


def _save(fig, ctx, name):
    fig.text(0.005, 0.004, ctx.footer, fontsize=6, color="#444444", ha="left", va="bottom")
    p = ctx.figures / name
    fig.savefig(p, dpi=110)
    ctx.outputs.append(str(p))


def m1_figures(rows, series, ctx):
    cells = sorted(rows["group"].unique())
    fig, axes = plt.subplots(2, len(cells), figsize=(6.2 * len(cells), 8), squeeze=False, sharey="row")
    defs = [(g, e) for g in (0.5, 1.0) for e in ("T8", "T32", "TGT")]
    for ci, grp in enumerate(cells):
        for pi, part in enumerate(("A", "B")):
            ax = axes[pi][ci]
            d = rows[(rows["group"] == grp) & (rows["part"] == part)]
            for xi, (g, e) in enumerate(defs):
                for off, gd in ((-0.25, "up"), (0.0, "down"), (0.25, "both")):
                    r = d[(d["g"] == g) & (d["exit"] == e) & (d["gap_dir"] == gd)]
                    if not len(r):
                        continue
                    r = r.iloc[0]
                    x = xi + off
                    if np.isfinite(r.get("rand_mean_p05", np.nan)):
                        ax.plot([x, x], [r["rand_mean_p05"], r["rand_mean_p95"]], color="#bbbbbb", lw=6, solid_capstyle="butt",
                                label="random direction 5-95%" if (xi == 0 and gd == "up") else None)
                    ax.plot(x, r["mean_r"], "o", color=COL[gd], ms=6, label=("gap " + gd) if xi == 0 else None)
            ax.axhline(0, color="k", lw=0.6)
            ax.set_xticks(range(len(defs)))
            ax.set_xticklabels(["g=%g\n%s" % (g, e) for g, e in defs], fontsize=8)
            ax.set_title("%s H1 long track, part %s" % (grp, part), fontsize=10)
            ax.set_ylabel("mean R per trade (after costs)")
            if ci == 0 and pi == 0:
                ax.legend(fontsize=7, loc="best")
    fig.suptitle("M1 weekend-gap fade: mean R by definition, part and gap direction (up = short trades, down = long trades)", fontsize=11)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    _save(fig, ctx, "m1_mean_r_by_definition.png")
    plt.close(fig)
    if len(series):
        fig, ax = plt.subplots(figsize=(9, 5))
        for grp, d in series.groupby("group"):
            ax.plot(d["date"], d["cum_r"], lw=1, label="%s (%d trades)" % (grp, len(d)))
        ax.set_ylabel("cumulative R (sum over all pairs, by entry date)")
        ax.set_title("M1 g=0.5, exit T32: cumulative R of all trades (discovery, no sizing)")
        ax.legend(fontsize=8)
        ax.axhline(0, color="k", lw=0.5)
        _save(fig, ctx, "m1_cum_r_g0.5_T32.png")
        plt.close(fig)


def m2_figures(rows, series, ctx):
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), sharey="row")
    cells = list(dict.fromkeys(zip(rows["track"], rows["group"])))
    for si, side in enumerate(("long", "short")):
        for pi, part in enumerate(("A", "B")):
            ax = axes[si][pi]
            for xi, (tr, grp) in enumerate(cells):
                r = rows[(rows["track"] == tr) & (rows["group"] == grp) & (rows["side"] == side) & (rows["part"] == part)]
                if not len(r):
                    continue
                r = r.iloc[0]
                if np.isfinite(r.get("rand_mean_p05", np.nan)):
                    ax.plot([xi, xi], [r["rand_mean_p05"], r["rand_mean_p95"]], color="#bbbbbb", lw=8, solid_capstyle="butt",
                            label="random entry day 5-95%" if xi == 0 else None)
                ax.plot(xi, r["mean_r"], "o", color=COL[side], ms=6, label="mean R" if xi == 0 else None)
            ax.axhline(0, color="k", lw=0.6)
            ax.set_xticks(range(len(cells)))
            ax.set_xticklabels(["%s\n%s" % (g, tr) + ("\n(placebo)" if (tr, g) == ("long", "fx_major_minor") else "")
                                for tr, g in cells], fontsize=7, rotation=0)
            ax.set_title("%s, part %s" % (side, part), fontsize=10)
            ax.set_ylabel("mean R per trade")
            if si == 0 and pi == 0:
                ax.legend(fontsize=7)
    fig.suptitle("M2 turn of the month: mean R by cell and part against random entry days in the same month", fontsize=11)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    _save(fig, ctx, "m2_mean_r_by_cell.png")
    plt.close(fig)
    d = series[(series["group"] == "share_us") & (series["side"] == "long")]
    if len(d):
        fig, ax = plt.subplots(figsize=(9, 5))
        for tr, dd in d.groupby("track"):
            ax.plot(dd["date"], dd["cum_r"], lw=1, label="share_us, %s track (%d trades)" % (tr, len(dd)))
        ax.set_ylabel("cumulative R (sum over all shares, by entry date)")
        ax.set_title("M2 long (first three days of the month) in share_us: cumulative R (discovery, no sizing)")
        ax.legend(fontsize=8)
        ax.axhline(0, color="k", lw=0.5)
        _save(fig, ctx, "m2_cum_r_long_share_us.png")
        plt.close(fig)
