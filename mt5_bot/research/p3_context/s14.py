# -*- coding: utf-8 -*-
"""S14, EMA cluster rejection (programme v1.18 s3n). Signals only; the trade simulator is the stage-3 one.

The programme describes the SHORT side; the long side is the mirror image (o, h, l, c -> -o, -l, -h, -c, EMAs negated), exactly as the
stage-3 signal library does it. A = ATR(20) at the signal bar throughout, EMA = ewm(span, adjust=False, min_periods=span) of the close.

Short side, signal bar i (all conditions use bars <= i only):
  flat cluster : |EMA50 - EMA200| <= 0.5 A, |EMA50 - EMA50[i-20]| <= 0.5 A, |EMA200 - EMA200[i-20]| <= 0.25 A (EMAs at bar i)
  price with the lines, now just below : at least 10 of the closes of bars i-20..i-1 within 1.5 A of the EMA50 of their own bar (A of
                  bar i); the closes of bars i-3..i-1 each below both EMAs of their own bar
  retest and rejection : high[i] >= min(EMA50, EMA200) - 0.1 A, high[i] <= max(EMA50, EMA200) + 0.5 A, close[i] below both EMAs
                  and close[i] <= (high + low) / 2 (lower half, the midpoint counts)
  entry next open (market); stop = high[i] + 0.25 A (structural stop only: the floor 0.5 A and the skip beyond 4 A are the simulator's)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_setups import signals as SS
from research.p3_setups.signals import api as SA

FLAT_CLUSTER_A, FLAT_E50_A, FLAT_E200_A = 0.5, 0.5, 0.25
LOOK = 20
NEAR_A, NEAR_MIN = 1.5, 10
BELOW_N = 3
REACH_A, OVER_A = 0.1, 0.5
STOP_A = 0.25


def _shift(x, k):
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def conditions_short(h, l, c, A, e50, e200) -> dict:
    """Boolean arrays of the single S14 conditions of the short side and their conjunction ``flag``; stop array."""
    n = len(c)
    with np.errstate(invalid="ignore"):
        ok_in = np.isfinite(A) & np.isfinite(e50) & np.isfinite(e200) & (A > 0)
        flat = (np.abs(e50 - e200) <= FLAT_CLUSTER_A * A) & (np.abs(e50 - _shift(e50, LOOK)) <= FLAT_E50_A * A) \
            & (np.abs(e200 - _shift(e200, LOOK)) <= FLAT_E200_A * A)
        dev = np.abs(c - e50)
        near = np.zeros(n, bool)
        if n > LOOK:
            sw = np.lib.stride_tricks.sliding_window_view(dev, LOOK)            # sw[k] = dev[k:k+20]; window of bar i is k = i-20
            cnt = (sw[: n - LOOK] <= NEAR_A * A[LOOK:, None]).sum(axis=1)       # NaN compares False
            near[LOOK:] = cnt >= NEAR_MIN
        below = (c < e50) & (c < e200)
        b3 = np.zeros(n, bool)
        if n > BELOW_N:
            b3[BELOW_N:] = below[BELOW_N - 1:n - 1] & below[BELOW_N - 2:n - 2] & below[BELOW_N - 3:n - 3]
        lo_e, hi_e = np.minimum(e50, e200), np.maximum(e50, e200)
        reach = h >= lo_e - REACH_A * A
        notover = h <= hi_e + OVER_A * A
        reject = below & (c <= (h + l) / 2.0)
        flag = ok_in & flat & near & b3 & reach & notover & reject
        stop = h + STOP_A * A
    return {"flat": flat & ok_in, "near": near, "below3": b3, "reach": reach, "not_over": notover, "reject": reject,
            "flag": flag, "stop": stop}


def build(bars, tf: str) -> pd.DataFrame:
    """S14 signals of one instrument in the stage-3 signal table format (``SS.COLUMNS``), long and short.
    ``tf`` is a stage-3 timeframe label (for M15 the caller passes "H1", as the M15 library does)."""
    if len(bars) == 0:
        return SA._empty()
    x = SA._inputs_cached(bars, tf)
    e50 = x.ema50
    e200 = pd.Series(x.c).ewm(span=200, adjust=False, min_periods=200).mean().to_numpy()
    parts = []
    for side in (-1, 1):
        if side == -1:
            cd = conditions_short(x.h, x.l, x.c, x.A, e50, e200)
            sg = 1.0
            stop = cd["stop"]
        else:
            cd = conditions_short(-x.l, -x.h, -x.c, x.A, -e50, -e200)
            sg = -1.0
            stop = cd["stop"]
        idx = np.nonzero(cd["flag"])[0]
        if not len(idx):
            continue
        k = len(idx)
        sidev = np.int8(side)
        parts.append(pd.DataFrame({
            "i_sig": idx.astype(np.int64), "side": np.full(k, sidev, np.int8), "entry_type": np.full(k, "market", dtype=object),
            "entry_price": np.full(k, np.nan), "stop_price": (-stop[idx]) if side == 1 else stop[idx],
            "expire_bars": np.zeros(k, np.int64), "cancel_level": np.full(k, np.nan), "cancel_side": np.zeros(k, np.int8),
            "natural_target": np.full(k, np.nan), "A": x.A[idx],
            "trend_ok": (x.trend_long if side == 1 else x.trend_short)[idx],
            "session_ok": x.session_ok_all[idx] if tf == "H1" else np.ones(k, bool),
            "uses_entry_open": np.zeros(k, bool), "setup": np.full(k, "S14", dtype=object)}, columns=SS.COLUMNS))
    if not parts:
        return SA._empty()
    out = pd.concat(parts, ignore_index=True)
    out = out.sort_values(["i_sig", "side"], ascending=[True, False], kind="stable").reset_index(drop=True)
    out["side"] = out["side"].astype(np.int8)
    out["cancel_side"] = out["cancel_side"].astype(np.int8)
    return out
