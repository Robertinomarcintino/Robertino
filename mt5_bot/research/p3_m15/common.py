# -*- coding: utf-8 -*-
"""Universe, units and higher-timeframe trend of the M15 work (programme v1.15 s3k). Data only through the Data module
(``research.p3_search.harness.load_unit``: discovery bars, M15 history rule, broken-bar rule D-046, both on)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_MT5 = Path(__file__).resolve().parents[2]
if str(_MT5) not in sys.path:
    sys.path.insert(0, str(_MT5))

from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from sim import features as F  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

COST_MAP = _MT5 / "reports" / "cost_map_m15.csv"
MIN_GROUP = 5
STEP = 900
HOUR = 3600


def candidates() -> pd.DataFrame:
    """Instruments within the 15% M15 cost rule, per the M15 cost map; one row per symbol."""
    d = pd.read_csv(COST_MAP)
    d = d[d["affordable_M15"] == "yes"].copy()
    return d[["symbol", "file_name", "group", "track", "cost_ratio_m15", "n_bars_dev"]].reset_index(drop=True)


def load_m15(file_name: str) -> pd.DataFrame:
    return H.load_unit(file_name, "M15")


def universe() -> tuple:
    """(cells, left_out). cells: list of {track, group, rows}; rows: dicts with symbol, file_name, n_bars, first year.
    left_out: list of dicts (symbol/cell, reason). Cells with fewer than MIN_GROUP instruments with M15 history are not run."""
    cand = candidates()
    left, keep = [], []
    allm = pd.read_csv(COST_MAP)
    for r in allm[allm["affordable_M15"] != "yes"].itertuples():
        left.append({"symbol": r.symbol, "group": r.group, "track": r.track,
                     "reason": "not within the 15%% M15 cost rule (%s)" % r.affordable_M15})
    for r in cand.itertuples():
        try:
            b = load_m15(r.file_name)
        except H.NoHistory as e:
            left.append({"symbol": r.symbol, "group": r.group, "track": r.track, "reason": "no M15 history in discovery: %s" % e})
            continue
        except Exception as e:      # noqa: BLE001 - recorded (rule 7)
            left.append({"symbol": r.symbol, "group": r.group, "track": r.track, "reason": "%s: %s" % (type(e).__name__, e)})
            continue
        keep.append({"symbol": r.symbol, "file_name": r.file_name, "group": r.group, "track": r.track, "n_bars": int(len(b)),
                     "first_year": int(b.attrs.get("history_start_year") or 0),
                     "t_first": int(b["time"].iloc[0]), "t_last": int(b["time"].iloc[-1])})
    k = pd.DataFrame(keep)
    cells = []
    for (tr, grp), d in (k.groupby(["track", "group"], sort=True) if len(k) else []):
        if len(d) >= MIN_GROUP:
            cells.append({"track": tr, "group": grp, "rows": d.to_dict("records")})
        else:
            for r in d.itertuples():
                left.append({"symbol": r.symbol, "group": grp, "track": tr,
                             "reason": "cell %s:%s has %d instruments with M15 history, minimum %d (listed, not run)" % (tr, grp, len(d), MIN_GROUP)})
    return cells, left


def d035_spread_m15(st, sym: str, t: np.ndarray) -> tuple:
    """(spread in points per bar, entry_ok per bar): D-035 by hour of the week of the bar (the H1 rule applied to M15 bars: an entry in
    an hour that fails the test is not taken; the spread of the hour is charged)."""
    hourly, ov = H.hourly_table(st, sym)
    return V.effective_spread_d035(hourly, ov, t, "H1")


def prep_unit_m15(row: dict, st, period: str = "discovery", lock: dict = None) -> V.Unit:
    sym = row["symbol"]
    u = H.load_unit(row["file_name"], "M15", **H._period_kw(period, lock))
    if len(u) < 200:
        raise ValueError("fewer than 200 bars")
    if sym not in st.tables or not np.isfinite(st.overall.get(sym, np.nan)):
        raise KeyError("no spread statistics for %s" % sym)
    t = u["time"].to_numpy(np.int64)
    pts, ok = d035_spread_m15(st, sym, t)
    comm, known = C.commission_price_table(sym)
    return V.Unit(sym, "M15", t, *(u[k].to_numpy(np.float64) for k in ("open", "high", "low", "close")),
                  atr_wilder(u), pts * st.points[sym], ok, float(comm[sym]), bool(known), int((~ok).sum()), u)


def h1_trend_arrays(h1: pd.DataFrame, t_m15: np.ndarray) -> tuple:
    """(trend_long, trend_short) per M15 bar from the H1 bars COMPLETED before the M15 bar starts: close above the EMA20 of H1 closes and
    that EMA rising (engine definition: EMA20 slope over 5 bars, ``ema20_slope_A`` > 0); short = both below. An H1 bar k is used for the
    M15 bar starting at t only if t_k + 3600 <= t (it is complete before the signal bar begins; the most conservative reading)."""
    th = h1["time"].to_numpy(np.int64)
    fr = F.bars_to_frame(h1)
    ft = F.compute_features(fr, ["ema20_slope_A"], step=HOUR, dtype=np.float64)
    slope = ft["ema20_slope_A"].to_numpy()
    ema = pd.Series(h1["close"].to_numpy(np.float64)).ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()
    cvs = h1["close"].to_numpy(np.float64) - ema
    k = np.searchsorted(th + HOUR, t_m15, side="right") - 1          # last H1 bar with end <= bar start
    good = k >= 0
    kk = np.where(good, k, 0)
    cv, sl = cvs[kk], slope[kk]
    up = good & (cv > 0) & (sl > 0)
    dn = good & (cv < 0) & (sl < 0)
    return up, dn


def load_h1(file_name: str) -> pd.DataFrame:
    return H.load_unit(file_name, "H1")
