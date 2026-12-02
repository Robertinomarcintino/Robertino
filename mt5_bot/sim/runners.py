"""Runner labels for the market-behaviour atlas (A1/A2).

LOOK-AHEAD: descriptive targets only. These labels are built from FUTURE bars by definition. They
may be used as the thing to explain (target / label), NEVER as a feature or an entry condition.
``features.py`` must not import this module (a test enforces it).

Definition (zigzag with an ATR-scaled reversal threshold): an UP leg starts at a swing low s and runs
while price does not fall ``max_setback_atr * A[s]`` below the running highest high; the leg ends at the
first bar k whose low is <= running extreme - threshold. (Bar order inside a bar is unknown: the
setback is tested against the extreme of the PREVIOUS bars before the bar's own high is added.) The
leg is a runner if (extreme - swing low) >= ``min_move_atr * A[s]``. The next leg starts from the
extreme and is tested the same way (down legs mirror up legs). A leg still open at the end of the
data is reported with ``censored = True``.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

TABLE_COLUMNS = ["start_idx", "direction", "end_idx", "extreme_idx", "length_bars", "size_atr",
                 "max_pullback_atr", "censored"]


@dataclass
class RunnerLabels:
    """LOOK-AHEAD: descriptive targets only. Never use as a feature.

    table: one row per runner. start_idx = swing bar, direction +1/-1, end_idx = bar where the setback
    rule ended the move (n-1 if censored), extreme_idx = bar of the running extreme,
    length_bars = end_idx - start_idx, size_atr = |extreme - start| / A[start],
    max_pullback_atr = deepest pullback from the running extreme inside the move, in A[start]."""
    table: pd.DataFrame
    n_bars: int
    min_move_atr: float
    max_setback_atr: float

    def start_mask(self, direction=None) -> np.ndarray:
        m = np.zeros(self.n_bars, bool)
        t = self.table if direction is None else self.table[self.table["direction"] == direction]
        m[t["start_idx"].to_numpy(np.int64)] = True
        return m


def _pullback(x_ext, x_adv, s, e, sign):
    """Deepest pullback inside the move: max over bars k in s+2..e of (highest high over s+1..k-1) -
    low[k] (sign=+1, up move); mirrored for sign=-1. 0 if the move is shorter than 3 bars."""
    if e - s < 2:
        return 0.0
    run = np.maximum.accumulate(x_ext[s + 1:e + 1] * sign)
    prev = run[:-1]
    adv = x_adv[s + 2:e + 1] * sign
    return float(max((prev - adv).max(), 0.0))


def find_runners(bars, A, min_move_atr=6.0, max_setback_atr=2.0) -> RunnerLabels:
    """Find runners (see module doc). A: ATR array aligned to bars (price units, NaN in warm-up);
    legs can only start at bars with finite positive A."""
    h = np.asarray(bars["high"], dtype=np.float64)
    l = np.asarray(bars["low"], dtype=np.float64)
    A = np.asarray(A, dtype=np.float64)
    n = len(h)
    rows = []

    def emit(s, e_idx, end, sign, censored):
        a = A[s]
        if sign > 0:
            size = (h[e_idx] - l[s]) / a
            pb = _pullback(h, l, s, e_idx, 1) / a
        else:
            size = (h[s] - l[e_idx]) / a
            pb = _pullback(l, h, s, e_idx, -1) / a
        if size >= min_move_atr:
            rows.append((s, sign, end, e_idx, end - s, size, pb, censored))

    # state: sign of the current leg, its start bar s (swing), running extreme bar
    k = 0
    while k < n and not (np.isfinite(A[k]) and A[k] > 0):
        k += 1
    if k >= n:
        return RunnerLabels(pd.DataFrame(rows, columns=TABLE_COLUMNS), n, min_move_atr, max_setback_atr)
    # Initial phase: track both a candidate low and a candidate high until one of them is confirmed
    lo_i, hi_i = k, k
    sign = 0
    s = ext = k
    for k in range(k + 1, n):
        if sign == 0:
            # candidate swing low: rally of thr(lo_i) from it -> up leg; candidate high: drop -> down leg
            if l[k] < l[lo_i]:
                lo_i = k
            if h[k] > h[hi_i]:
                hi_i = k
            a_lo = A[lo_i] if np.isfinite(A[lo_i]) and A[lo_i] > 0 else np.nan
            a_hi = A[hi_i] if np.isfinite(A[hi_i]) and A[hi_i] > 0 else np.nan
            up = np.isfinite(a_lo) and h[k] - l[lo_i] >= max_setback_atr * a_lo and lo_i < k
            dn = np.isfinite(a_hi) and h[hi_i] - l[k] >= max_setback_atr * a_hi and hi_i < k
            if up and (not dn or lo_i >= hi_i):
                sign, s, ext = 1, lo_i, k
            elif dn:
                sign, s, ext = -1, hi_i, k
            continue
        a = A[s]
        if sign > 0:
            # setback test against extreme of previous bars, then update extreme with this bar
            if l[k] <= h[ext] - max_setback_atr * a:
                emit(s, ext, k, 1, False)
                # new down leg from the extreme (swing high); lowest low so far is this bar
                s, sign, ext = ext, -1, k
                continue
            if h[k] > h[ext]:
                ext = k
        else:
            if h[k] >= l[ext] + max_setback_atr * a:
                emit(s, ext, k, -1, False)
                s, sign, ext = ext, 1, k
                continue
            if l[k] < l[ext]:
                ext = k
        # a leg's swing bar must have a usable A; if not, restart from the extreme when it has one
    if sign != 0:
        emit(s, ext, n - 1, sign, True)
    tab = pd.DataFrame(rows, columns=TABLE_COLUMNS)
    for c in ("start_idx", "direction", "end_idx", "extreme_idx", "length_bars"):
        tab[c] = tab[c].astype(np.int64)
    tab["censored"] = tab["censored"].astype(bool)
    return RunnerLabels(tab, n, float(min_move_atr), float(max_setback_atr))
