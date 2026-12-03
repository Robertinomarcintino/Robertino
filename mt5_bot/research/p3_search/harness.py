# -*- coding: utf-8 -*-
"""Bars, costs and outcomes for stage 1 (run log D-031 conventions). DISCOVERY DATA ONLY: bars enter
through ``dataloader.load_bars(..., period="discovery")`` (via ``p3_atlas.common`` constants).

(1) History start: on every timeframe an instrument starts at the first calendar year in which its H1
    series has >= 1,000 bars (start year taken from the H1 series, also for H4 and D1).
(2) Cost on H4 / D1: every bar's spread = median spread of the first hour at or after the bar's open whose
    median is <= 2 x the instrument's all-hours median (``SpreadTable.overall``); entry price stays the bar
    open. H1: the bar's own hour spread; a signal whose ENTRY bar (i+1) sits in an hour failing the test is
    not taken (outcome NaN).
(3) Commission from commission_published.csv (NaN = spread only = 0).
Exits use the same per-bar spread array as entries (see findings: decision list).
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

from research.common import dataloader as dl  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402  (helpers only; no outputs are written through it)
from research.p3_search import mining as M  # noqa: E402
from sim import features as F  # noqa: E402
from sim.costs import weekday_hour  # noqa: E402
from sim.features import atr_wilder  # noqa: E402
from sim.outcomes import STANDARD_EXITS, simulate_outcomes, OutcomeSet  # noqa: E402

SPREAD_FACTOR = 2.0
BOUNDARY = {"long": 1356998400, "recent": 1577836800}      # 2013-01-01 / 2020-01-01 00:00 (part B starts)
PRICE_COLS = C.PRICE_COLS


def first_good_year(times, min_bars: int = F.SPARSE_MIN_BARS):
    """First calendar year with >= min_bars bars, or None."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) == 0:
        return None
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    ys, cnt = np.unique(years, return_counts=True)
    good = ys[cnt >= min_bars]
    return int(good[0]) if len(good) else None


def load_unit(file_name: str, tf: str, repo=None, export=None) -> pd.DataFrame:
    """Discovery bars of one unit on ``tf`` with the D-031 history start taken from the H1 series."""
    repo = repo or C.REPO
    export = export or C.EXPORT
    h1 = dl.load_bars(repo, export, "H1", file_name, period="discovery")[PRICE_COLS]
    y0 = first_good_year(h1["time"].to_numpy())
    if tf == "D1":
        b = dl.load_bars(repo, export, "D1", file_name, period="discovery")[PRICE_COLS]
        tt = b["time"].to_numpy(np.int64)
    else:
        b, tt = h1, h1["time"].to_numpy(np.int64)
    if y0 is not None:
        b = b.loc[pd.to_datetime(tt, unit="s").year.to_numpy() >= y0]
    b = b.reset_index(drop=True)
    return C.resample_h4(b) if tf == "H4" else b


def hourly_table(st, symbol: str) -> tuple:
    """(168 median spreads in points by hour of week, overall median) with empty buckets = overall."""
    tab = st.tables[symbol]
    ov = st.overall[symbol]
    h = np.where(np.isfinite(tab), tab, ov).reshape(168)
    return h, float(ov)


def effective_spread_points(hourly, overall, times, tf: str, factor: float = SPREAD_FACTOR):
    """(spread in points per bar, entry_ok per bar). hourly: 168 values by weekday*24+hour."""
    wd, hr = weekday_hour(times)
    how = (wd * 24 + hr).astype(np.int64)
    ok = hourly <= factor * overall
    if tf == "H1":
        return hourly[how], ok[how]
    # first good hour at or after the open, scanning forward through the week
    nxt = np.zeros(168, np.int64)
    for k in range(168):
        for d in range(168):
            if ok[(k + d) % 168]:
                nxt[k] = (k + d) % 168
                break
        else:
            nxt[k] = k
    return hourly[nxt[how]], np.ones(len(how), bool)


def unit_outcomes(u: pd.DataFrame, symbol: str, tf: str, st, comm_price: float):
    """{exit name: OutcomeSet} on the bars u with the D-031 cost conventions applied."""
    t = u["time"].to_numpy(np.int64)
    hourly, ov = hourly_table(st, symbol)
    pts, ok = effective_spread_points(hourly, ov, t, tf)
    sp = pts * st.points[symbol]
    A = atr_wilder(u)
    o, h, l, c = (u[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    out = {}
    for e in M.EXITS:
        os_ = simulate_outcomes(o, h, l, c, A, sp, STANDARD_EXITS[e], comm_price, None, t, symbol)
        if tf == "H1":
            skip = np.zeros(len(t), bool)
            skip[:-1] = ~ok[1:]                    # signal i is skipped if bar i+1's hour fails the test
            for oc in (os_.long, os_.short):
                oc.r[skip] = np.nan
                oc.bars_held[skip] = np.nan
        out[e] = os_
    return out, int((~ok).sum())


def build_X(u: pd.DataFrame, tf: str) -> np.ndarray:
    feat = F.compute_features(u, step=C.STEP[tf])
    return M.feature_matrix(feat)


def boundary_of(track: str) -> int:
    return BOUNDARY[track]


# ------------------------------------------------------------------------------------------
# cache (npz per instrument and timeframe)
# ------------------------------------------------------------------------------------------
def write_cache(path: Path, t, X, outs: dict, meta: dict):
    d = {"t": np.asarray(t, np.int64), "X": X}
    for e, oset in outs.items():
        for dname, oc in (("long", oset.long), ("short", oset.short)):
            p = "%s_%s_" % (e, dname)
            d[p + "r"] = oc.r.astype(np.float64)
            d[p + "bh"] = oc.bars_held.astype(np.float32)
            d[p + "reason"] = oc.exit_reason.astype(np.int8)
            d[p + "mae"] = oc.mae_r.astype(np.float32)
            d[p + "mfe"] = oc.mfe_r.astype(np.float32)
    for k, v in meta.items():
        d["meta_" + k] = np.asarray(v)
    np.savez(path, **d)


def read_cache(path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def outcome_set(z: dict, e: str, symbol: str) -> OutcomeSet:
    from sim.outcomes import Outcome
    n = len(z["t"])

    def oc(d):
        p = "%s_%s_" % (e, d)
        return Outcome(z[p + "r"], z[p + "bh"].astype(np.float64), z[p + "reason"], z[p + "mae"].astype(np.float64),
                       z[p + "mfe"].astype(np.float64), np.zeros(n, np.int8))
    return OutcomeSet(z["t"], oc("long"), oc("short"), STANDARD_EXITS[e], symbol)
