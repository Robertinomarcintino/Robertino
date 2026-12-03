# -*- coding: utf-8 -*-
"""Context features of H2 (programme v1.10 s3h). Every feature of a signal is a function of bars up to and including the signal bar
i_sig (plus the fixed hour-of-week spread table and the signal's own columns); prefix invariance is tested in
research/tests/test_p3_combos.py.

FEATURES (order = column order of the matrix; 0 and 17 are categorical):
 0 setup number | 1 side | 2 with the higher-timeframe trend (1) or not (0) | 3 hour (server) | 4 day of week (server, Monday 0)
 5 A as a share of the last 250 values of A (this bar included) that are <= A | 6 stop distance in A (after the 0.5 A floor)
 7 median spread of the entry hour / stop distance | 8 side * (close - EMA200) / A | 9 side * (position of the close in the 480-bar
 high-low range - 0.5) | 10 side * (close - close 24 bars ago) / A | 11 side * (RSI(14) - 50) | 12 tick volume / mean of the last 20
 bars (this bar included) | 13 (high - low) / A | 14 agree | 15 levels | 16 distance of the reference price to the nearest round
 number / A | 17 asset class (cell group code)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_indicators.signals import rsi_wilder
from research.p3_levels import levels as LV
from research.p3_setups.sim import core

NAMES = ["setup", "side", "with_trend", "hour", "weekday", "A_pct250", "stop_A", "spread_over_stop", "dist_ema200_A", "pos480",
         "ret24_A", "rsi14", "vol_ratio20", "range_A", "agree", "levels", "round_dist_A", "asset_class"]
CATEGORICAL = [0, 17]
PCT_WINDOW, POS_WINDOW, RET_BARS, VOL_BARS = 250, 480, 24, 20


def stop_distance_a(sig: pd.DataFrame, ref: np.ndarray) -> np.ndarray:
    """Stop distance in A as the simulator will use it, known at the signal bar: fixed sdist_a (I9, I10) or |reference price - stop|,
    floored at 0.5 A (the simulator's structural floor)."""
    A = sig["A"].to_numpy(np.float64)
    side = sig["side"].to_numpy(np.float64)
    raw = side * (ref - sig["stop_price"].to_numpy(np.float64)) / A
    sd = sig["sdist_a"].to_numpy(np.float64)
    raw = np.where(np.isfinite(sd), sd, raw)
    return np.maximum(raw, core.FLOOR_A)


def pct_of_last(A: np.ndarray, idx: np.ndarray, w: int = PCT_WINDOW, chunk: int = 20000) -> np.ndarray:
    """Share of A[j-w+1..j] that is <= A[j] at j = idx (NaN while fewer than w bars exist or any value is missing)."""
    out = np.full(len(idx), np.nan)
    off = np.arange(-(w - 1), 1)
    for s in range(0, len(idx), chunk):
        j = idx[s:s + chunk]
        okk = j >= w - 1
        jj = np.where(okk[:, None], j[:, None] + off[None, :], 0)
        win = A[jj]
        v = (win <= A[j][:, None]).mean(axis=1)
        fin = np.isfinite(win).all(axis=1) & okk
        out[s:s + chunk] = np.where(fin, v, np.nan)
    return out


def build(t, o, h, l, c, v, sp, Aser, sig: pd.DataFrame, agree, levels, round_lo, round_hi, asset_code: int) -> np.ndarray:
    """Feature matrix (rows = signals) of one instrument. t..sp: bar arrays, Aser: ATR series of the instrument; round_lo / round_hi: the two round-number level series of
    s3d (value at bar j from bars up to j-1). Every column uses bars <= i_sig only (round numbers and spread: bar i_sig + 1 of a
    deterministic table, see NAMES)."""
    n = len(t)
    Aser = np.asarray(Aser, np.float64)
    i = sig["i_sig"].to_numpy(np.int64)
    side = sig["side"].to_numpy(np.float64)
    A = sig["A"].to_numpy(np.float64)
    ref = np.where(sig["entry_type"].to_numpy() == "market", c[i], sig["entry_price"].to_numpy(np.float64))
    X = np.full((len(sig), len(NAMES)), np.nan)
    X[:, 0] = sig["sno"].to_numpy()
    X[:, 1] = side
    X[:, 2] = sig["trend_ok"].to_numpy(np.float64)
    X[:, 3] = (t[i] // 3600) % 24
    X[:, 4] = ((t[i] // 86400) + 3) % 7
    X[:, 5] = pct_of_last(Aser, i)
    X[:, 6] = stop_distance_a(sig, ref)
    j1 = np.minimum(i + 1, n - 1)
    X[:, 7] = sp[j1] / (X[:, 6] * A)
    ema200 = pd.Series(c).ewm(span=200, adjust=False, min_periods=200).mean().to_numpy()
    X[:, 8] = side * (c[i] - ema200[i]) / A
    hi = pd.Series(h).rolling(POS_WINDOW, min_periods=POS_WINDOW).max().to_numpy()
    lo = pd.Series(l).rolling(POS_WINDOW, min_periods=POS_WINDOW).min().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        X[:, 9] = side * ((c[i] - lo[i]) / (hi[i] - lo[i]) - 0.5)
    prev = np.where(i >= RET_BARS, c[np.maximum(i - RET_BARS, 0)], np.nan)
    X[:, 10] = side * (c[i] - prev) / A
    X[:, 11] = side * (rsi_wilder(c, 14)[i] - 50.0)
    vm = pd.Series(v).rolling(VOL_BARS, min_periods=VOL_BARS).mean().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        X[:, 12] = v[i] / vm[i]
    X[:, 13] = (h[i] - l[i]) / A
    X[:, 14] = agree
    X[:, 15] = levels
    lo_r, hi_r = round_lo[j1], round_hi[j1]
    step = hi_r - lo_r
    with np.errstate(invalid="ignore", divide="ignore"):
        near = np.round(ref / step) * step
        X[:, 16] = np.abs(ref - near) / A
    X[:, 17] = asset_code
    return X



def for_instrument(frame: pd.DataFrame, tf: str, sig: pd.DataFrame, sp, Aser, asset_code: int):
    """(X, agree, levels) of the signals ``sig`` (all base signals of the instrument, merged table) from the bars ``frame``."""
    from . import base as B
    n = len(frame)
    t = frame["time"].to_numpy(np.int64)
    c = frame["close"].to_numpy(np.float64)
    i, side = sig["i_sig"].to_numpy(np.int64), sig["side"].to_numpy(np.int64)
    agree = B.agree_counts(i, side, sig["sno"].to_numpy(np.int64), n)
    P = LV.Prep.from_frame(frame, tf)
    ref = B.reference_price(sig, c)
    levels = B.count_levels(B.level_series(P), i, side, ref, sig["A"].to_numpy(np.float64))
    rlo, rhi = B.round_levels(P)
    X = build(t, frame["open"].to_numpy(np.float64), frame["high"].to_numpy(np.float64), frame["low"].to_numpy(np.float64), c,
              frame["tick_volume"].to_numpy(np.float64), np.asarray(sp, np.float64), Aser, sig, agree, levels, rlo, rhi, asset_code)
    return X, agree, levels
