# -*- coding: utf-8 -*-
"""Context conditions K1-K6 and grades of programme v1.18 s3n, computed at the signal bar from bars <= the signal bar only.

For a LONG signal (a SHORT signal is the mirror image; every function takes the side):
  K1 higher-timeframe trend in the trade direction: the signal's ``trend_ok`` (stage-3 definition; on M15 the H1 trend of s3k)
  K2 tick volume of the signal bar >= 1.5 x the mean tick volume of the 20 bars BEFORE it (the library's reading of "its 20-bar mean",
     as S9 / the engine's vol_ratio20; a zero mean is False)
  K3 liquidity taken first: an S4 sweep (a bar traded below the latest unbroken swing low at least 10 bars old and closed back above it,
     on the trade's side) on one of the bars i-10 .. i-1 (the signal bar itself is not counted: "previous 10 bars")
  K4 the signal bar opens between 07:00 and 17:59 UTC (server time converted with ``research.p3_windows.windows``)
  K5 room: the nearest level above the signal bar's close (long) among the previous existing server day's high and the latest swing
     high known at bar i, is at least 2 R away, R = max(close - stop, 0.5 A) (the 0.5 A floor of the simulator); a level counts only
     when it lies strictly beyond the close; with no such level K5 is True (nothing in the way)
  K6 the market is moving: A (ATR(20)) at the signal bar >= the median of A over bars i-99 .. i (needs 100 finite values)
Grade: g = number of true conditions; C: g <= 2, B: g = 3, A: g = 4, A+: g >= 5.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_setups.sim import core
from research.p3_setups.signals import api as SA
from research.p3_windows import windows as W
from sim.features import atr_wilder

KS = ("K1", "K2", "K3", "K4", "K5", "K6")
GRADES = ("C", "B", "A", "A+")
VOL_MULT, VOL_N = 1.5, 20
SWEEP_LOOK = 10
UTC_FROM, UTC_TO = 7 * 60, 18 * 60            # minute of the UTC day, 07:00 <= open < 18:00
ROOM_R = 2.0
MED_N = 100
FLOOR_A = 0.5


def grade_of(g) -> np.ndarray:
    g = np.asarray(g)
    return np.where(g >= 5, "A+", np.where(g == 4, "A", np.where(g == 3, "B", "C"))).astype(object)


def k2_volume(v) -> np.ndarray:
    """Per bar: tick volume >= 1.5 x mean of the 20 preceding bars' tick volume."""
    s = pd.Series(np.asarray(v, np.float64))
    m = s.rolling(VOL_N, min_periods=VOL_N).mean().shift(1).to_numpy()
    with np.errstate(invalid="ignore"):
        return np.isfinite(m) & (m > 0) & (s.to_numpy() >= VOL_MULT * m)


def k6_moving(A) -> np.ndarray:
    A = np.asarray(A, np.float64)
    med = pd.Series(A).rolling(MED_N, min_periods=MED_N).median().to_numpy()
    with np.errstate(invalid="ignore"):
        return np.isfinite(A) & np.isfinite(med) & (A >= med)


def k4_hours(t_server) -> np.ndarray:
    m = W.utc_minute_of_day(np.asarray(t_server, np.int64))
    return (m >= UTC_FROM) & (m < UTC_TO)


def sweep_recent(n, s4_sig: pd.DataFrame, side: int) -> np.ndarray:
    """Per bar i: an S4 signal of ``side`` on one of the bars i-10 .. i-1."""
    f = np.zeros(n, np.int64)
    if len(s4_sig):
        r = s4_sig["i_sig"].to_numpy(np.int64)[s4_sig["side"].to_numpy() == side]
        f[r] = 1
    cs = np.concatenate(([0], np.cumsum(f)))
    i = np.arange(n)
    lo = np.maximum(i - SWEEP_LOOK, 0)
    return (cs[i] - cs[lo]) > 0                                   # bars lo .. i-1


def known_swings(h, l):
    """Latest swing high / low KNOWN at each bar (forward fill of the stage-3 known-at-close arrays)."""
    swh, swl = core.swing_known(h, l)
    return pd.Series(swh).ffill().to_numpy(), pd.Series(swl).ffill().to_numpy()


def prev_day_levels(t, h, l):
    """High and low of the previous existing server day (day = time // 86400), NaN in the first day."""
    return SA._prev_group_extremes(np.asarray(t, np.int64) // 86400, np.asarray(h, np.float64), np.asarray(l, np.float64))


def k5_room(side, close, stop, A, pdh, pdl, swh_k, swl_k) -> np.ndarray:
    """Vectorised over signals (all arguments aligned per signal)."""
    close, stop, A = (np.asarray(x, np.float64) for x in (close, stop, A))
    side = np.asarray(side)
    pdh, pdl, swh_k, swl_k = (np.asarray(x, np.float64) for x in (pdh, pdl, swh_k, swl_k))
    R = np.maximum(np.where(side > 0, close - stop, stop - close), FLOOR_A * A)
    out = np.ones(len(close), bool)
    with np.errstate(invalid="ignore"):
        for sd in (1, -1):
            m = side == sd
            if not m.any():
                continue
            if sd > 0:
                a, b = pdh[m], swh_k[m]
                cand = np.where(np.isfinite(a) & (a > close[m]), a, np.inf)
                cand = np.minimum(cand, np.where(np.isfinite(b) & (b > close[m]), b, np.inf))
                dist = cand - close[m]
            else:
                a, b = pdl[m], swl_k[m]
                cand = np.where(np.isfinite(a) & (a < close[m]), a, -np.inf)
                cand = np.maximum(cand, np.where(np.isfinite(b) & (b < close[m]), b, -np.inf))
                dist = close[m] - cand
            out[m] = ~(dist < ROOM_R * R[m])                      # inf distance (no level) -> True
    return out


def annotate(frame: pd.DataFrame, sig: pd.DataFrame, s4_sig: pd.DataFrame) -> pd.DataFrame:
    """Signal table + columns K1..K6 (bool), g (int), grade. ``frame``: the instrument's bars; ``s4_sig``: its S4 signals."""
    sig = sig.copy()
    n = len(sig)
    if n == 0:
        for k in KS:
            sig[k] = np.zeros(0, bool)
        sig["g"] = np.zeros(0, np.int64)
        sig["grade"] = np.zeros(0, object)
        return sig
    t = frame["time"].to_numpy(np.int64)
    h, l, c = (frame[k].to_numpy(np.float64) for k in ("high", "low", "close"))
    v = frame["tick_volume"].to_numpy(np.float64) if "tick_volume" in frame.columns else np.zeros(len(t))
    i = sig["i_sig"].to_numpy(np.int64)
    side = sig["side"].to_numpy(np.int64)
    A = sig["A"].to_numpy(np.float64)
    sig["K1"] = sig["trend_ok"].to_numpy(bool)
    sig["K2"] = k2_volume(np.nan_to_num(v))[i]
    sw = {1: sweep_recent(len(t), s4_sig, 1), -1: sweep_recent(len(t), s4_sig, -1)}
    sig["K3"] = np.where(side > 0, sw[1][i], sw[-1][i])
    sig["K4"] = k4_hours(t[i])
    pdh, pdl = prev_day_levels(t, h, l)
    swh_k, swl_k = known_swings(h, l)
    sig["K5"] = k5_room(side, c[i], sig["stop_price"].to_numpy(np.float64), A, pdh[i], pdl[i], swh_k[i], swl_k[i])
    sig["K6"] = k6_moving(atr_wilder(frame))[i]            # the engine ATR(20), the array the signals carry
    g = sig[list(KS)].to_numpy(bool).sum(axis=1)
    sig["g"] = g.astype(np.int64)
    sig["grade"] = grade_of(g)
    return sig
