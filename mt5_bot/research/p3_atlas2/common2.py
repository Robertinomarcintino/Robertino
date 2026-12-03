# -*- coding: utf-8 -*-
"""Shared helpers of atlas batch 2 (A8 gaps over breaks, A5 cross-market). Reuses batch 1 (`p3_atlas.common`)
by import without modifying it.

DISCOVERY DATA ONLY: bars enter through `dataloader.load_bars(..., period="discovery")` (via batch 1's
`load_unit`, or the D1 reader below). Nothing is generated, filled or altered.
Outputs go under p3_atlas2/ (the batch-1 context would write into p3_atlas/, so `Ctx2` redirects).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_atlas import common as C  # noqa: E402
from research.common import dataloader as dl  # noqa: E402
from sim import features as F  # noqa: E402

TABLES2 = HERE / "tables"
FIGURES2 = HERE / "figures"
H = 3600
DAILY_MAX = 6 * H          # > 1 h and <= 6 h
OVERNIGHT_MAX = 30 * H     # > 6 h and <= 30 h; longer = weekend or holiday
CLASS_NAMES = ("daily", "overnight", "weekend_holiday")


class Ctx2(C.Ctx):
    """Batch-1 run context with the output folders of batch 2."""

    def __init__(self, study, script, args=None, runs_root=None):
        super().__init__(study, script, args=args, runs_root=runs_root)
        TABLES2.mkdir(parents=True, exist_ok=True)
        FIGURES2.mkdir(parents=True, exist_ok=True)

    def table(self, df, name):
        p = TABLES2 / name
        C.write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p

    def figure(self, fig, name):
        fig.text(0.005, 0.004, self.footer, fontsize=6, color="#444444", ha="left", va="bottom")
        p = FIGURES2 / name
        fig.savefig(p, dpi=110)
        self.outputs.append(str(p))
        return p


def read_table(name):
    return C.read_table(TABLES2 / name)


def md(df, floatfmt="%.3g"):
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join((floatfmt % v if isinstance(v, (float, np.floating)) and np.isfinite(v)
                                      else ("" if isinstance(v, (float, np.floating)) else str(v))) for v in r) + " |")
    return "\n".join(out)


# ------------------------------------------------------------------------------------------
# data start rule (run log D-031 (1)) and D1 reader
# ------------------------------------------------------------------------------------------
def start_epoch_from_h1(h1: pd.DataFrame):
    """Epoch (Jan 1 00:00, raw server time) of the first calendar year with >= 1,000 H1 bars. If no year
    reaches 1,000 (nothing to anchor on) the first bar's own year is used, as in `trim_sparse_history`."""
    h1 = F.trim_sparse_history(h1[C.PRICE_COLS])
    if len(h1) == 0:
        return None
    y0 = pd.Timestamp(int(h1["time"].iloc[0]), unit="s").year
    return int(pd.Timestamp(year=y0, month=1, day=1).value // 10 ** 9)


def load_unit_d31(file_name: str, tf: str) -> pd.DataFrame:
    """Discovery bars of one unit on `tf`. H1 and H4 as in batch 1 (H1 trim rule; H4 = resampled H1).
    D1: the D1 file clipped to the track's discovery end by the loader and to start at the first calendar
    year in which the unit's H1 series has >= 1,000 bars (D-031 (1)). FileNotFoundError if there is no H1
    file to anchor on (the caller records the skip)."""
    if tf != "D1":
        return C.load_unit(file_name, tf)
    h1 = dl.load_bars(C.REPO, C.EXPORT, "H1", file_name, period="discovery")
    start = start_epoch_from_h1(h1)
    d1 = dl.load_bars(C.REPO, C.EXPORT, "D1", file_name, period="discovery")[C.PRICE_COLS]
    if start is None:
        raise FileNotFoundError("empty H1 series for %s: no start year" % file_name)
    return d1[d1["time"] >= start].reset_index(drop=True)


def group_tasks(tf: str, min_n: int, tracks=("long", "recent")):
    """[(tf, track, group, row)] for every instrument of every group with >= min_n affordable units."""
    g = C.universe_table()
    out = []
    for tr, grp, d in C.active_groups(g, tf, min_n=min_n):
        if tr not in tracks:
            continue
        if C.LIMIT:
            d = d.head(C.LIMIT)
        for r in d.to_dict("records"):
            out.append((tf, tr, grp, r))
    return out
