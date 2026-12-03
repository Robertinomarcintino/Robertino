# -*- coding: utf-8 -*-
"""Location map of programme v1.22 s3q: features P, T, L, C (fall, pushes), H for every bar, long reading; the short reading runs the same code on the
mirrored series (high <-> -low, close -> -close), so resistance levels, rise instead of fall, higher swing highs etc. are the exact mirror.

HTF bars: D1 for H1 / H4 signals, W1 (D1 bars resampled to server weeks, Monday 00:00 server time) for D1 signals. A HTF bar is COMPLETED for a signal bar
when its end time (start + 86400, or start + 7 days for a week) <= the signal bar's open time; only completed HTF bars enter any HTF value
(``completed_count``). Signal-timeframe values use bars up to and including the signal bar. Classes are small integers, -1 = not available.

P (0..4 = P1..P5), T (0 WITH, 1 AGAINST, 2 RANGE), L (0 SWEEP, 1 TOUCH, 2 NONE), CF (0..2 = C1..C3), CP (0..2 = U1..U3), H (0..2 = H1..H3)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_setups.sim import core

RANGE_BARS = 60
HTF_HALF = 2                     # 5 HTF bars, 2 each side, known 2 HTF bars later
LEVEL_NEAR_A = 0.5
FALL_LOOK, FALL_LOW = 20, 4
SWEEP_BARS = 4                   # the signal bar and the 3 bars before it
FEATURES = ("P", "T", "L", "CF", "CP", "H")
CLASS_NAMES = {"P": ["P1", "P2", "P3", "P4", "P5"], "T": ["WITH", "AGAINST", "RANGE"], "L": ["SWEEP", "TOUCH", "NONE"],
               "CF": ["C1", "C2", "C3"], "CP": ["U1", "U2", "U3"], "H": ["H1", "H2", "H3"]}
PAIRS = (("P", "T"), ("P", "L"), ("T", "L"))
DAY = 86400
WEEK = 7 * DAY


# ------------------------------------------------------------------------------------------ HTF bars
def weekly_bars(d1: pd.DataFrame) -> pd.DataFrame:
    """D1 bars -> server weeks (Monday 00:00 .. Sunday, week = (day + 3) // 7 as the project's week index). Open = first existing D1 open, high / low =
    extremes, close = last existing D1 close, time = Monday 00:00; a holiday week simply has fewer D1 bars. Real bars only, nothing filled in."""
    t = d1["time"].to_numpy(np.int64)
    w = (t // DAY + 3) // 7
    g = d1.assign(_w=w).groupby("_w", sort=True)
    out = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last()})
    out["time"] = (out.index.to_numpy(np.int64) * 7 - 3) * DAY
    return out.reset_index(drop=True)[["time", "open", "high", "low", "close"]]


def htf_end(htf_time: np.ndarray, kind: str) -> np.ndarray:
    return np.asarray(htf_time, np.int64) + (WEEK if kind == "W1" else DAY)


def completed_count(sig_time: np.ndarray, htf_end_t: np.ndarray) -> np.ndarray:
    """Number of HTF bars completed (end <= signal bar open) at each signal bar. HTF end times must be increasing."""
    return np.searchsorted(np.asarray(htf_end_t, np.int64), np.asarray(sig_time, np.int64), side="right").astype(np.int64)


def _last_two(known: np.ndarray, k: np.ndarray):
    """known: per-HTF-bar array, value where a swing becomes known at that bar's close, NaN elsewhere. For each k (completed bars = indices < k) the latest
    and the previous known swing value (NaN if none)."""
    pos = np.nonzero(np.isfinite(known))[0]
    vals = known[pos]
    m = np.searchsorted(pos, k, side="left")                  # number of known swings with index <= k - 1
    s1 = np.where(m >= 1, vals[np.maximum(m - 1, 0)] if len(vals) else np.nan, np.nan)
    s2 = np.where(m >= 2, vals[np.maximum(m - 2, 0)] if len(vals) else np.nan, np.nan)
    return s1, s2


def htf_arrays(h: np.ndarray, l: np.ndarray, k: np.ndarray) -> dict:
    """Everything HTF at each signal bar, from the HTF bars with index < k only (long orientation). NaN where fewer than 60 bars are completed."""
    h = np.ascontiguousarray(h, np.float64)
    l = np.ascontiguousarray(l, np.float64)
    n = len(h)
    k = np.asarray(k, np.int64)
    rh = pd.Series(h).rolling(RANGE_BARS, min_periods=RANGE_BARS).max().to_numpy()
    rl = pd.Series(l).rolling(RANGE_BARS, min_periods=RANGE_BARS).min().to_numpy()
    swh, swl = core.swing_known(h, l, half=HTF_HALF)
    g = lambda a, back: np.where(k - back >= 0, a[np.clip(k - back, 0, max(n - 1, 0))], np.nan) if n else np.full(len(k), np.nan)   # noqa: E731
    sh1, sh2 = _last_two(swh, k)
    sl1, sl2 = _last_two(swl, k)
    valid = k >= RANGE_BARS
    out = {"range_hi": np.where(valid, g(rh, 1), np.nan), "range_lo": np.where(valid, g(rl, 1), np.nan),
           "prev_hi": g(h, 1), "prev_lo": g(l, 1), "prev2_lo": g(l, 2),
           "sh1": sh1, "sh2": sh2, "sl1": sl1, "sl2": sl2}
    for key in ("prev_hi", "prev_lo", "prev2_lo", "sh1", "sh2", "sl1", "sl2"):
        out[key] = np.where(valid, out[key], np.nan)
    return out


# ------------------------------------------------------------------------------------------ one orientation
def push_runs(swl_known: np.ndarray) -> np.ndarray:
    """Per signal bar: length of the run of strictly lower consecutive swing lows ending at the latest KNOWN swing low (1 = just one / not lower than the
    one before), 0 where no swing low is known yet."""
    n = len(swl_known)
    out = np.zeros(n, np.int64)
    run, last = 0, np.nan
    for i in range(n):
        v = swl_known[i]
        if np.isfinite(v):
            run = run + 1 if (np.isfinite(last) and v < last) else 1
            last = v
        out[i] = run
    return out


def classes_long(h, l, c, A, k, htf: dict, swl_known) -> dict:
    """Class arrays of the long reading. h, l, c, A: signal-timeframe series (bar i uses bars <= i); k: HTF bars completed at each bar; htf: htf_arrays
    gathered at those k; swl_known: ``core.swing_known(h, l)[1]`` of the signal timeframe."""
    n = len(c)
    out = {f: np.full(n, -1, np.int8) for f in FEATURES}
    with np.errstate(invalid="ignore"):
        okA = np.isfinite(A) & (A > 0)
        # P
        rh, rl = htf["range_hi"], htf["range_lo"]
        rng = rh - rl
        okp = np.isfinite(rng) & (rng > 0)
        p = (c - rl) / np.where(okp, rng, np.nan)
        out["P"] = np.where(okp, np.digitize(p, [0.2, 0.4, 0.6, 0.8]), -1).astype(np.int8)
        # T
        sh1, sh2, sl1, sl2 = htf["sh1"], htf["sh2"], htf["sl1"], htf["sl2"]
        okt = np.isfinite(sh1) & np.isfinite(sh2) & np.isfinite(sl1) & np.isfinite(sl2) & np.isfinite(rh)
        up = (sh1 > sh2) & (sl1 > sl2)
        dn = (sh1 < sh2) & (sl1 < sl2)
        out["T"] = np.where(okt, np.where(up, 0, np.where(dn, 1, 2)), -1).astype(np.int8)
        # L: the signal bar and the 3 before it
        lows = pd.Series(l)
        minlow = lows.rolling(SWEEP_BARS, min_periods=SWEEP_BARS).min().to_numpy()
        levels = [htf["prev_lo"], htf["prev2_lo"], sl1, sl2, rl]
        sweep = np.zeros(n, bool)
        touch = np.zeros(n, bool)
        for lv in levels:
            fin = np.isfinite(lv) & np.isfinite(minlow)
            sweep |= fin & (minlow < lv) & (c > lv)
            touch |= fin & (minlow >= lv) & (minlow <= lv + LEVEL_NEAR_A * A)
        okl = okp & np.isfinite(minlow) & okA
        out["L"] = np.where(okl, np.where(sweep, 0, np.where(touch, 1, 2)), -1).astype(np.int8)
        # C: fall and pushes
        hh = pd.Series(h).rolling(FALL_LOOK, min_periods=FALL_LOOK).max().to_numpy()
        ll = pd.Series(l).rolling(FALL_LOW, min_periods=FALL_LOW).min().to_numpy()
        fall = (hh - ll) / np.where(okA, A, np.nan)
        okf = np.isfinite(fall)
        out["CF"] = np.where(okf, np.digitize(fall, [3.0, 6.0]), -1).astype(np.int8)
        run = push_runs(swl_known)
        out["CP"] = np.where(run > 0, np.minimum(run, 3) - 1, -1).astype(np.int8)
        # H: opposing levels above the signal close
        room = np.full(n, np.inf)
        for lv in (htf["prev_hi"], sh1, sh2, rh):
            fin = np.isfinite(lv) & (lv > c)
            room = np.where(fin, np.minimum(room, lv - c), room)
        roomA = room / np.where(okA, A, np.nan)
        okh = okp & okA
        out["H"] = np.where(okh, np.where(~np.isfinite(room), 2, np.digitize(roomA, [2.0, 5.0])), -1).astype(np.int8)
    return out


def bar_classes(sig: dict, htf_bars: pd.DataFrame, kind: str) -> tuple:
    """(long classes, short classes) per signal bar. sig: dict with t, h, l, c, A (numpy). htf_bars: D1 frame (kind D1) or weekly frame (kind W1)."""
    t = np.asarray(sig["t"], np.int64)
    end = htf_end(htf_bars["time"].to_numpy(np.int64), kind)
    k = completed_count(t, end)
    hh = htf_bars["high"].to_numpy(np.float64)
    hl = htf_bars["low"].to_numpy(np.float64)
    h, l, c, A = (np.asarray(sig[x], np.float64) for x in ("h", "l", "c", "A"))
    res = []
    for sgn in (1, -1):
        if sgn == 1:
            hv, lv, cv, ah, al = h, l, c, hh, hl
        else:
            hv, lv, cv, ah, al = -l, -h, -c, -hl, -hh
        ha = htf_arrays(ah, al, k)
        _, swl = core.swing_known(hv, lv)
        res.append(classes_long(hv, lv, cv, A, k, ha, swl))
    return res[0], res[1]


# ------------------------------------------------------------------------------------------ control
def forward_move(c: np.ndarray, A: np.ndarray, n_bars: int = 32) -> np.ndarray:
    """(close[i + 32] - close[i]) / A[i] over the series given (the caller passes the part-A series only); NaN where i + 32 is beyond it."""
    n = len(c)
    out = np.full(n, np.nan)
    if n > n_bars:
        out[:n - n_bars] = (c[n_bars:] - c[:n - n_bars]) / A[:n - n_bars]
    return out


def pair_code(a: np.ndarray, b: np.ndarray, nb: int) -> np.ndarray:
    return np.where((a >= 0) & (b >= 0), a.astype(np.int64) * nb + b, -1)
