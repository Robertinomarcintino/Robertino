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


class NoHistory(Exception):
    """No calendar year qualifies (D-034): the instrument is left out of the timeframe."""


def first_good_year_h1(times, min_bars: int = F.SPARSE_MIN_BARS, min_hourly: float = 0.5):
    """D-034 (a): first calendar year with >= min_bars bars AND at least half of the steps between
    consecutive bars of that year exactly 3,600 s; None if there is none."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) < 2:
        return None
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    for y in np.unique(years):
        tt = t[years == y]
        if len(tt) >= min_bars and len(tt) > 1 and (np.diff(tt) == 3600).mean() >= min_hourly:
            return int(y)
    return None


# M15 history start: PROPOSAL of the data module (run-log DT-006), by analogy with D-034 (a). Constants are named so
# that a decision of the lead changes them in one place. Applied by load_unit(..., "M15") unless m15_history_rule=False.
M15_MIN_BARS = 4000
M15_MIN_STEP_SHARE = 0.5
M15_RULE_NAME = "m15-proposal-DT-006"


def first_good_year_m15(times, min_bars: int = M15_MIN_BARS, min_step: float = M15_MIN_STEP_SHARE):
    """First calendar year with >= min_bars bars AND at least `min_step` of the steps between consecutive bars of
    that year exactly 900 s; None if there is none (same construction as first_good_year_h1)."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) < 2:
        return None
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    for y in np.unique(years):
        tt = t[years == y]
        if len(tt) >= min_bars and len(tt) > 1 and (np.diff(tt) == 900).mean() >= min_step:
            return int(y)
    return None


def resolve_file_name(name: str) -> str:
    """A unit given as file name or as symbol -> the file name (universe_groups.csv); unknown names are returned
    unchanged (the loader then raises as before)."""
    g = C.universe_table()
    if (g["file_name"] == name).any():
        return name
    m = g.loc[g["symbol"] == name, "file_name"]
    return str(m.iloc[0]) if len(m) else name


def first_good_year_d1(bars: pd.DataFrame, min_bars: int = 200, max_flat: float = 0.05):
    """D-034 (b): first calendar year with >= 200 D1 bars and fewer than 5% with high == low."""
    if len(bars) == 0:
        return None
    t = bars["time"].to_numpy(np.int64)
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    flat = (bars["high"].to_numpy() == bars["low"].to_numpy())
    for y in np.unique(years):
        m = years == y
        if m.sum() >= min_bars and flat[m].mean() < max_flat:
            return int(y)
    return None


def load_unit(file_name: str, tf: str, repo=None, export=None, m15_history_rule: bool = True) -> pd.DataFrame:
    """Discovery bars of one unit on ``tf`` with the D-034 history start (H1/H4: hourly-year rule on the H1
    series; D1: rule on the D1 series). Raises NoHistory when no year qualifies.

    tf == "M15": native M15 bars from ``local/bars/M15`` (file name or symbol), the unit's track discovery cut
    (nothing after it leaves the loader, as for H1), and the M15 history start (``first_good_year_m15``, proposal
    DT-006: first year with >= 4,000 bars of which at least half follow the previous bar by 900 s) unless
    ``m15_history_rule=False``. ``df.attrs`` carries history_start_year and history_rule."""
    repo = repo or C.REPO
    export = export or C.EXPORT
    if tf == "M15":
        fn = resolve_file_name(file_name)
        b = dl.load_bars(repo, export, "M15", fn, period="discovery")[PRICE_COLS]
        if not m15_history_rule:
            b = b.reset_index(drop=True)
            b.attrs.update(history_start_year=None, history_rule="none")
            return b
        y0 = first_good_year_m15(b["time"].to_numpy())
        if y0 is None:
            raise NoHistory("no qualifying year for %s on M15" % fn)
        b = b.loc[pd.to_datetime(b["time"].to_numpy(np.int64), unit="s").year.to_numpy() >= y0].reset_index(drop=True)
        b.attrs.update(history_start_year=y0, history_rule=M15_RULE_NAME)
        return b
    if tf == "D1":
        b = dl.load_bars(repo, export, "D1", file_name, period="discovery")[PRICE_COLS]
        y0 = first_good_year_d1(b)
    else:
        b = dl.load_bars(repo, export, "H1", file_name, period="discovery")[PRICE_COLS]
        y0 = first_good_year_h1(b["time"].to_numpy())
    if y0 is None:
        raise NoHistory("no qualifying year for %s on %s" % (file_name, tf))
    b = b.loc[pd.to_datetime(b["time"].to_numpy(np.int64), unit="s").year.to_numpy() >= y0].reset_index(drop=True)
    return C.resample_h4(b) if tf == "H4" else b


def cell_boundary(track: str, times_list) -> tuple:
    """D-034 correction 2. times_list: bar-time arrays of the cell's instruments. Returns (boundary epoch,
    share of bars before the fixed date, 'fixed'|'quantile'). Boundary = first second of part B."""
    fixed = BOUNDARY[track]
    allt = np.concatenate([np.asarray(t, np.int64) for t in times_list])
    share = float((allt < fixed).mean())
    if 0.40 <= share <= 0.80:
        return fixed, share, "fixed"
    q = int(np.sort(allt)[int(0.6 * (len(allt) - 1))])
    ts = pd.Timestamp(q, unit="s")
    nxt = ts.normalize().replace(day=1) + pd.offsets.MonthBegin(1)
    return int(nxt.timestamp()), share, "quantile"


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
