# -*- coding: utf-8 -*-
"""Part S: the structure exit ("break of structure", the owner's BOS / CHoCH idea, O-215 / O-217; the lead's values L = 5 and L = 50) on the chart's own candles.

Swing low at candle i: low[i] is strictly below the lows of the L candles before it and of the L candles after it. Swing high: mirrored, on the highs. A swing is confirmed once candle i + L has completed,
and it is USED from candle i + L + 1 on: at candle j the last swing is the one with the greatest i with i + L <= j - 1. A long ends at the close of candle j when the bid close of j is below the last swing
low; a short when the bid close is above the last swing high (the short is bought back at the ask close, the kernel's close fill). No confirmed swing yet: no exit. A break in the trade's own direction
(a long closing above the swing high) is no exit. The arrays here are chart-only: they do not depend on any indicator, so they are the same for every unit of a chart and bar size and for the random entries.
"""
from __future__ import annotations

import numpy as np


def swing_points(low, high, L: int) -> tuple:
    """(swing low value per candle, swing high value per candle): the candle's own low / high where it is a swing of L candles each side, NaN elsewhere. Needs L candles on both sides: the first and last L
    candles are never swings."""
    low, high = np.asarray(low, np.float64), np.asarray(high, np.float64)
    n = len(low)
    sl, sh = np.full(n, np.nan), np.full(n, np.nan)
    if L < 1 or n < 2 * L + 1:
        return sl, sh
    from numpy.lib.stride_tricks import sliding_window_view as swv
    for src, out, fn, cmp in ((low, sl, np.min, np.less), (high, sh, np.max, np.greater)):
        before = fn(swv(src, L), axis=1)[: n - 2 * L]            # window i-L .. i-1 for the candle i = L .. n-L-1 (window starting at i-L)
        after = fn(swv(src, L), axis=1)[L + 1: L + 1 + (n - 2 * L)]    # window i+1 .. i+L
        mid = src[L: n - L]
        is_sw = cmp(mid, before) & cmp(mid, after)
        out[L: n - L] = np.where(is_sw, mid, np.nan)
    return sl, sh


def last_confirmed(sw, L: int) -> np.ndarray:
    """At candle j the value of the last swing with i + L <= j - 1 (forward-filled); NaN before the first one."""
    sw = np.asarray(sw, np.float64)
    n = len(sw)
    avail = np.full(n, np.nan)
    if n > L + 1:
        avail[L + 1:] = sw[: n - L - 1]
    idx = np.where(np.isfinite(avail), np.arange(n), -1)
    np.maximum.accumulate(idx, out=idx)
    out = np.where(idx >= 0, avail[np.maximum(idx, 0)], np.nan)
    return out


def exit_arrays(low, high, close, L: int) -> tuple:
    """(long exit flag, short exit flag) per candle: bid close below the last confirmed swing low / above the last confirmed swing high."""
    sl, sh = swing_points(low, high, int(L))
    ll, lh = last_confirmed(sl, int(L)), last_confirmed(sh, int(L))
    c = np.asarray(close, np.float64)
    with np.errstate(invalid="ignore"):
        return c < ll, c > lh
