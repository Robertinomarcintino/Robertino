# -*- coding: utf-8 -*-
"""Shared helpers of study A9 (holding over breaks). DISCOVERY DATA ONLY.

Bars enter only through ``p3_atlas.common.load_unit`` (= ``dataloader.load_bars(..., period="discovery")``,
sparse history trimmed as in D-031, H4 = resampling of real H1). Nothing is generated, filled or altered.
Outputs go under this folder only (``tables/``, ``figures/``).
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
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from sim.costs import weekday_hour  # noqa: E402

TABLES = HERE / "tables"
FIGURES = HERE / "figures"
REG_PATH = MT5 / "reports" / "registry_weekend.csv"
WEEKEND_S = 30 * 3600            # step of more than 30 hours between consecutive bars = weekend / holiday break
DAILY_MAX = 6 * 3600
H = 3600
SPREAD_FACTOR = 2.0              # D-031
SEED = 20261204
COST_NOTE = "cost model cm-mt5-0.1; commission published (NaN = 0); spread = median by weekday and hour"


class WCtx(C.Ctx):
    """One part = one logged run. Same footer / run record as the atlas, outputs redirected to this folder."""

    def __init__(self, study, script, args=None, runs_root=None):
        super().__init__(study, script, args=args, runs_root=runs_root)
        TABLES.mkdir(parents=True, exist_ok=True)
        FIGURES.mkdir(parents=True, exist_ok=True)

    def table(self, df, name):
        p = TABLES / name
        C.write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p

    def figure(self, fig, name):
        fig.text(0.005, 0.004, self.footer, fontsize=6, color="#444444", ha="left", va="bottom")
        p = FIGURES / name
        fig.savefig(p, dpi=110)
        self.outputs.append(str(p))
        return p


def drop_24(g: pd.DataFrame):
    """D-034: symbols ending in '-24' are 24-hour copies of a share already in the universe: left out when the base
    symbol is present. Returns (filtered frame, list of dropped symbols)."""
    allsym = set(g["symbol"])
    m = g["symbol"].str.endswith("-24") & g["symbol"].str[:-3].isin(allsym)
    return g[~m].reset_index(drop=True), sorted(g.loc[m, "symbol"])


def filtered_universe() -> pd.DataFrame:
    return drop_24(C.universe_table())[0]


def dropped_24_table() -> pd.DataFrame:
    return pd.DataFrame({"symbol": drop_24(C.universe_table())[1]})


def universe_rows(extra_filter=None):
    """Every instrument of track long / recent, group not duplicate_contract (no affordability filter), '-24'
    copies left out (D-034)."""
    g = filtered_universe()
    g = g[g["track"].isin(["long", "recent"]) & (g["group"] != "duplicate_contract")]
    return g.sort_values(["track", "group", "symbol"]).reset_index(drop=True)


# ------------------------------------------------------------------------------------------
# D-034 history start (replaces the D-031 start rule)
# ------------------------------------------------------------------------------------------
class ExcludedUnit(Exception):
    """Instrument without a usable year inside discovery (D-034); recorded in the skipped-units table."""


def h1_start_year(t, min_bars=1000, min_hourly_share=0.5):
    """First calendar year with >= min_bars bars and >= min_hourly_share of the steps between consecutive bars in
    that year (both bars in the year) exactly 3600 s; None if no such year."""
    t = np.asarray(t, np.int64)
    if len(t) < 2:
        return None
    yr = pd.to_datetime(t, unit="s").year.to_numpy()
    d = np.diff(t)
    same = yr[1:] == yr[:-1]
    for y in np.unique(yr):
        if (yr == y).sum() < min_bars:
            continue
        m = same & (yr[1:] == y)
        if m.sum() > 0 and (d[m] == H).sum() / m.sum() >= min_hourly_share:
            return int(y)
    return None


def d1_start_year(t, hi, lo, min_bars=200, max_flat=0.05):
    """First calendar year with >= min_bars D1 bars and fewer than max_flat of them with high == low."""
    t = np.asarray(t, np.int64)
    yr = pd.to_datetime(t, unit="s").year.to_numpy()
    flat = np.asarray(hi) == np.asarray(lo)
    for y in np.unique(yr):
        m = yr == y
        if m.sum() >= min_bars and flat[m].mean() < max_flat:
            return int(y)
    return None


def load_unit(file_name: str, tf: str) -> pd.DataFrame:
    """Discovery bars of one unit on tf under D-034 (H4 = resampled from the trimmed H1)."""
    if tf == "D1":
        b = dl.load_bars(C.REPO, C.EXPORT, "D1", file_name, period="discovery")[C.PRICE_COLS]
        y0 = d1_start_year(b["time"].to_numpy(), b["high"].to_numpy(), b["low"].to_numpy())
        if y0 is None:
            raise ExcludedUnit("%s D1: no calendar year with >= 200 bars and < 5%% flat bars (D-034 b)" % file_name)
    else:
        b = dl.load_bars(C.REPO, C.EXPORT, "H1", file_name, period="discovery")[C.PRICE_COLS]
        y0 = h1_start_year(b["time"].to_numpy())
        if y0 is None:
            raise ExcludedUnit("%s H1: no calendar year with >= 1000 bars and >= half hourly steps (D-034 a)" % file_name)
    yr = pd.to_datetime(b["time"].to_numpy(), unit="s").year.to_numpy()
    b = b.loc[yr >= y0].reset_index(drop=True)
    return C.resample_h4(b).reset_index(drop=True) if tf == "H4" else b


def week_index(t) -> np.ndarray:
    """Monday-based week number of raw server time (= ISO week as a running integer)."""
    return ((np.asarray(t, dtype=np.int64) // 86400 + 3) // 7).astype(np.int64)


def break_ends(t, threshold: int = WEEKEND_S) -> np.ndarray:
    """wk_end[b] for every bar b: index of the LAST bar before the next break with a step of more than
    ``threshold`` seconds that is at or after bar b (n = none). So a position open at the close of bar
    wk_end[b] is carried over that break."""
    t = np.asarray(t, dtype=np.int64)
    n = len(t)
    last_before = np.nonzero(np.diff(t) > threshold)[0]            # index of last bar before each break
    pos = np.searchsorted(last_before, np.arange(n), side="left")
    ext = np.concatenate((last_before, [n]))
    return ext[pos].astype(np.int64)


def effective_spread(hourly168, overall, times, tf: str, factor: float = SPREAD_FACTOR):
    """D-031: (spread in points per bar, entry_ok per bar). hourly168: median spread points by weekday*24+hour
    (empty buckets already = overall). H1: the bar's own hour; entry_ok False where that hour's median exceeds
    factor x overall. H4: first hour at or after the bar's open (scanning forward through the week) whose median is
    <= factor x overall; every H4 entry is taken."""
    wd, hr = weekday_hour(times)
    how = (wd * 24 + hr).astype(np.int64)
    ok = hourly168 <= factor * overall
    if tf == "H1":
        return hourly168[how], ok[how]
    nxt = np.arange(168)
    for k in range(168):
        for d in range(168):
            if ok[(k + d) % 168]:
                nxt[k] = (k + d) % 168
                break
    return hourly168[nxt[how]], np.ones(len(how), bool)


def hourly_table(st, symbol: str):
    tab = st.tables[symbol]
    ov = st.overall[symbol]
    return np.where(np.isfinite(tab), tab, ov).reshape(168), float(ov)


def md_table(df: pd.DataFrame, floatfmt="%.3g") -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        cells = []
        for v in r:
            if isinstance(v, (float, np.floating)):
                cells.append("" if not np.isfinite(v) else floatfmt % v)
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


CLASS_NAMES = {0: "daily", 1: "overnight", 2: "weekend_holiday"}


def break_events(t, A):
    """Breaks of one H1 series: j = index of the first bar after each step longer than one hour, class (0 daily
    <= 6 h, 1 overnight <= 30 h, 2 weekend/holiday > 30 h), A of the last bar before the break. Breaks without a
    valid A are dropped."""
    t = np.asarray(t, np.int64)
    dt = np.diff(t)
    j = np.nonzero(dt > H)[0] + 1
    step = t[j] - t[j - 1]
    cls = np.where(step <= DAILY_MAX, 0, np.where(step <= WEEKEND_S, 1, 2)).astype(np.int8)
    a = np.asarray(A, np.float64)[j - 1]
    ok = np.isfinite(a) & (a > 0)
    return j[ok], cls[ok], a[ok]


def half_of(tb, t_first, t_last):
    """0 = first half, 1 = second half of the instrument's discovery period (midpoint in time)."""
    mid = t_first + (t_last - t_first) / 2.0
    return (np.asarray(tb) >= mid).astype(np.int8)
