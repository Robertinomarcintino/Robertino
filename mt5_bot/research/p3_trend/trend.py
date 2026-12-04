# -*- coding: utf-8 -*-
"""Programme s3z: daily trend states, entries, kernel and financing of 'indices and commodities with the daily trend, entry intraday, held up to five days'.

Daily bars (D1 file of the instrument, server days). A chart bar sees only the daily bars COMPLETED before it opened (end = start + 86400 <= chart bar open).
D = ATR(14) of those daily bars (Wilder, defined after 14 bars). Everything is long-side code; the short side mirrors by sign arguments."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_indicators import kernel as K
from research.p3_location import features as F
from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable

DAY = 86400
STATES = ("TA", "TB")
ENTRIES = ("E0", "E1", "E2")
STOPS = (1.0, 2.0)
EXITS = ("X5", "XT", "X2")
EXIT_MODE = {"X5": 0, "XT": 1, "X2": 2}
EXIT_DAYS = {"X5": 5, "XT": 20, "X2": 5}
TRAIL_D = 3.0
TARGET_R = 2.0
PULLBACK_WINDOW = 6
EMA_N = 50
EMA_LAG = 10
BREAK_LOOK, BREAK_BARS = 20, 5
REASONS = ("none", "stop", "gap", "target", "time", "trail")
R_STOP, R_GAP, R_TARGET, R_TIME, R_TRAIL = 1, 2, 3, 4, 5


def definitions() -> list:
    return [(s, e, sd, x) for s in STATES for e in ENTRIES for sd in STOPS for x in EXITS]


def notrend_definitions() -> list:
    """The same definitions without the trend state: always long (L) and always short (S)."""
    return [(s, e, sd, x) for s in ("NL", "NS") for e in ENTRIES for sd in STOPS for x in EXITS]


def variant_id(d, tf, track, group) -> str:
    return "TRZ-%s-%s-S%g-%s-%s-%s:%s" % (d[0], d[1], d[2], d[3], tf, track, group)


def rules_text(d) -> str:
    s, e, sd, x = d
    st = {"TA": "daily trend TA: close > EMA50 and EMA50 > EMA50 ten daily bars earlier (down: mirror)",
          "TB": "daily trend TB: within the last 5 daily bars a close above the highest close of the 20 bars before it and no close below their lowest close since (down: mirror)",
          "NL": "no trend state, always long", "NS": "no trend state, always short"}[s]
    en = {"E0": "entry at the open of the first chart bar of the server day",
          "E1": "pullback: a bar's low touches or passes EMA20 of the chart and within 6 bars a later bar closes above the previous bar's high; buy at the next open",
          "E2": "break: the first chart bar of the day that closes above the previous day's high; buy at the next open"}[e]
    ex = {"X5": "exit at the close of the fifth trading day after the entry day", "XT": "trail: highest close since entry minus 3 D, never lowered, at most 20 trading days",
          "X2": "target 2 R, else the close of the fifth trading day after the entry day"}[x]
    return ("S3z | %s | %s | stop %g D from the entry (D = ATR(14) of completed daily bars) | %s | long in an up state, short in a down state (mirror) | one position per "
            "instrument | spread of the entry bar's hour (cost model), D-046, D-034, D-035, loader rules | cm-mt5-0.1" % (st, en, sd, ex))


# ------------------------------------------------------------------------------------------ daily
def wilder(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy()


def atr14(h, l, c) -> np.ndarray:
    pc = np.r_[np.nan, c[:-1]]
    tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
    if len(tr):
        tr[0] = h[0] - l[0]
    return wilder(tr, 14)


def state_ta(c: np.ndarray) -> np.ndarray:
    """+1 up, -1 down, 0 none, after each daily close. Up: close > EMA50 and EMA50 > its value 10 daily bars earlier."""
    e = pd.Series(c).ewm(span=EMA_N, adjust=False, min_periods=EMA_N).mean().to_numpy()
    prev = np.r_[np.full(EMA_LAG, np.nan), e[:-EMA_LAG]] if len(e) > EMA_LAG else np.full(len(e), np.nan)
    with np.errstate(invalid="ignore"):
        up = (c > e) & (e > prev)
        dn = (c < e) & (e < prev)
    return np.where(up, 1, np.where(dn, -1, 0)).astype(np.int8)


@nb.njit(cache=True)
def _tb(c, look, nbars, out):
    n = len(c)
    for k in range(n):
        best = -1
        bdir = 0
        for m in range(max(look, k - nbars + 1), k + 1):
            hi = -1e300
            lo = 1e300
            for q in range(m - look, m):
                if c[q] > hi:
                    hi = c[q]
                if c[q] < lo:
                    lo = c[q]
            if c[m] > hi:
                ok = True
                for q in range(m + 1, k + 1):
                    if c[q] < lo:
                        ok = False
                        break
                if ok and m > best:
                    best = m
                    bdir = 1
            if c[m] < lo:
                ok = True
                for q in range(m + 1, k + 1):
                    if c[q] > hi:
                        ok = False
                        break
                if ok and m > best:
                    best = m
                    bdir = -1
        out[k] = bdir


def state_tb(c: np.ndarray) -> np.ndarray:
    """+1 up: within the last 5 daily bars a close above the highest close of the 20 bars before it and no close below the lowest close of those 20 since
    (the latest such break; an opposite break qualifies the same way, the later one wins); mirror for down."""
    out = np.zeros(len(c), np.int8)
    _tb(np.ascontiguousarray(c, np.float64), BREAK_LOOK, BREAK_BARS, out)
    return out


def daily_arrays(d1: pd.DataFrame) -> dict:
    h, l, c = (d1[k].to_numpy(np.float64) for k in ("high", "low", "close"))
    return {"time": d1["time"].to_numpy(np.int64), "h": h, "l": l, "c": c, "D": atr14(h, l, c), "TA": state_ta(c), "TB": state_tb(c)}


def completed_index(t_chart: np.ndarray, d_time: np.ndarray) -> np.ndarray:
    """Index of the last daily bar completed (end <= chart bar open) at each chart bar; -1 if none."""
    return F.completed_count(t_chart, np.asarray(d_time, np.int64) + DAY) - 1


def day_structure(t: np.ndarray) -> tuple:
    """(dayidx per bar = running number of distinct server days with bars, last_bar_of_day per day number, first_bar flag per bar)."""
    day = np.asarray(t, np.int64) // DAY
    first = np.r_[True, day[1:] != day[:-1]] if len(day) else np.zeros(0, bool)
    dayidx = np.cumsum(first) - 1
    last = np.r_[np.nonzero(first)[0][1:] - 1, len(day) - 1] if len(day) else np.zeros(0, np.int64)
    return dayidx.astype(np.int64), last.astype(np.int64), first


# ------------------------------------------------------------------------------------------ signals
def build_signals(state: str, entry: str, t, o, h, l, c, ok, dr: dict, kd: np.ndarray, dayidx, first, ema20, sgn_fixed: int = 0):
    """Signals of one (state, entry): arrays start (entry bar), side, D (daily ATR at the signal bar). sgn_fixed: +1 / -1 for the no-trend variants.
    The state and D are read at the signal bar (E0: the entry bar itself, the day's first bar; E1 / E2: the closing bar of the trigger)."""
    n = len(c)
    valid = kd >= 0
    kk = np.where(valid, kd, 0)
    D = np.where(valid, dr["D"][kk], np.nan)
    if sgn_fixed:
        st = np.where(valid, sgn_fixed, 0).astype(np.int64)
    else:
        st = np.where(valid, dr[state][kk], 0).astype(np.int64)
    st = np.where(np.isfinite(D) & (D > 0), st, 0)
    if entry == "E0":
        sig = first & (st != 0)
        idx = np.nonzero(sig)[0]
        return {"start": idx, "side": st[idx], "D": D[idx]}
    with np.errstate(invalid="ignore"):
        if entry == "E1":
            lo_touch = l <= ema20            # long pullback: low touches or passes EMA20
            hi_touch = h >= ema20
            tl = pd.Series(lo_touch.astype(float)).shift(1).rolling(PULLBACK_WINDOW, min_periods=1).max().fillna(0).to_numpy() > 0
            th = pd.Series(hi_touch.astype(float)).shift(1).rolling(PULLBACK_WINDOW, min_periods=1).max().fillna(0).to_numpy() > 0
            ph = np.r_[np.nan, h[:-1]]
            pl = np.r_[np.nan, l[:-1]]
            long_t = tl & (c > ph) & (st > 0)
            short_t = th & (c < pl) & (st < 0)
            sig = long_t | short_t
        else:                                  # E2: first bar of the day closing beyond the previous day's extreme
            pdh = np.where(valid, dr["h"][kk], np.nan)
            pdl = np.where(valid, dr["l"][kk], np.nan)
            long_c = (c > pdh) & (st > 0)
            short_c = (c < pdl) & (st < 0)
            cond = long_c | short_c
            idx_c = np.nonzero(cond)[0]
            sig = np.zeros(n, bool)
            if len(idx_c):
                # first qualifying bar of each day (the state is constant within the day: both sides cannot qualify)
                d_ = dayidx[idx_c]
                firstq = np.r_[True, d_[1:] != d_[:-1]]
                sig[idx_c[firstq]] = True
    idx = np.nonzero(sig)[0]
    idx = idx[idx + 1 < n]
    return {"start": idx + 1, "side": st[idx], "D": D[idx]}


def exit_bars(start, dayidx, last_of_day, days: int) -> np.ndarray:
    """Last bar of the ``days``-th trading day after the entry day (-1 if the data ends before)."""
    target = dayidx[start] + days
    ok = target < len(last_of_day)
    return np.where(ok, last_of_day[np.minimum(target, len(last_of_day) - 1)], -1).astype(np.int64)


# ------------------------------------------------------------------------------------------ kernel
@nb.njit(cache=True)
def _pos(o, h, l, c, sp, j, d, D, sd, mode, kend):
    """One position. Returns (k_exit, exit_px, reason, dist). Bars are bid prices: long fills at open + spread, short at the open; a long stop / exit is on the
    bid, a short stop / exit on the ask (high + spread). Stop before target in the same bar. Mode 0: close of ``kend``; mode 1: trail (highest close since
    entry - 3 D, never lowered, kept beside the initial stop) until ``kend``; mode 2: target 2 R, else the close of ``kend``."""
    dist = sd * D
    fill = o[j] + sp[j] if d > 0 else o[j]
    stop = fill - d * dist
    tgt = np.nan
    if mode == 2:
        tgt = fill + d * 2.0 * dist
    best = c[j]
    kind = 1
    for k in range(j, kend + 1):
        if d > 0:
            if o[k] <= stop:
                return k, o[k], 2, dist
            if l[k] <= stop:
                return k, stop, kind, dist
            if tgt == tgt and h[k] >= tgt:
                return k, tgt, 3, dist
        else:
            ao = o[k] + sp[k]
            if ao >= stop:
                return k, ao, 2, dist
            if h[k] + sp[k] >= stop:
                return k, stop, kind, dist
            if tgt == tgt and l[k] + sp[k] <= tgt:
                return k, tgt, 3, dist
        if k == kend:
            return k, (c[k] if d > 0 else c[k] + sp[k]), 4, dist
        if mode == 1:
            if d > 0:
                if c[k] > best:
                    best = c[k]
                cand = best - 3.0 * D
                if cand > stop:
                    stop = cand
                    kind = 5
            else:
                if k == j or c[k] < best:
                    best = c[k]
                cand = best + 3.0 * D
                if cand < stop:
                    stop = cand
                    kind = 5
    return kend, c[kend], 4, dist


@nb.njit(cache=True)
def _core_z(o, h, l, c, sp, ok, start, side, D, sd, mode, kend, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason):
    n = len(o)
    free_from = -1
    for s in range(len(start)):
        j = start[s]
        status[s] = K.ST_OK
        if j <= free_from:
            status[s] = K.ST_BLOCKED
            continue
        if j < 1 or j > n - 1:
            status[s] = K.ST_NOBAR
            continue
        if not (D[s] > 0.0) or not np.isfinite(D[s]):
            status[s] = K.ST_BAD
            continue
        if not ok[j]:
            status[s] = K.ST_SPREAD
            continue
        if kend[s] < j:
            status[s] = K.ST_INCOMPLETE
            continue
        kx, xpx, rs, dist = _pos(o, h, l, c, sp, j, side[s], D[s], sd, mode, kend[s])
        i_ent[s] = j
        i_exit[s] = kx
        fill_px[s] = o[j] + sp[j] if side[s] > 0 else o[j]
        dist_o[s] = dist
        exit_px[s] = xpx
        reason[s] = rs
        free_from = kx


def run_z(o, h, l, c, sp, ok, sg: dict, sd: float, mode: int, kend: np.ndarray):
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    m = len(sg["start"])
    status = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    fill = np.full(m, np.nan)
    dist = np.full(m, np.nan)
    xpx = np.full(m, np.nan)
    rs = np.zeros(m, np.int8)
    _core_z(o, h, l, c, sp, ok, writable(np.asarray(sg["start"], np.int64), np.int64), writable(np.asarray(sg["side"], np.int64), np.int64),
            writable(np.asarray(sg["D"], np.float64), np.float64), float(sd), int(mode), writable(np.asarray(kend, np.int64), np.int64),
            status, ie, ix, fill, dist, xpx, rs)
    return status, ie, ix, fill, dist, xpx, rs


# ------------------------------------------------------------------------------------------ financing
def weekly_prefix(ratios) -> tuple:
    """ratios: Sunday .. Saturday. Cumulative weighted nights W(x) = sum over server midnights d = 1..x of the ratio of the weekday that ENDS at midnight d
    (weekday index ((d - 1) + 4) % 7; epoch day 0 is a Thursday), as the event simulator's ``accrue``."""
    r = np.asarray(ratios, np.float64)
    cyc = np.array([r[((d - 1) + 4) % 7] for d in range(1, 8)])
    return float(cyc.sum()), np.r_[0.0, np.cumsum(cyc)]


def cum_w(x, ratios) -> np.ndarray:
    tot, pref = weekly_prefix(ratios)
    x = np.asarray(x, np.int64)
    q, rem = np.divmod(x, 7)
    return q * tot + pref[rem]


def bar_cumulatives(t: np.ndarray, c: np.ndarray, ratios) -> tuple:
    """Per bar k: M[k] = server midnights up to and including t[k] (= t // 86400), W[k] = weighted nights up to t[k], CP[k] = sum over those midnights of
    ratio x price of the day (the close of the last bar before the midnight)."""
    M = np.asarray(t, np.int64) // DAY
    W = cum_w(M, ratios)
    dw = np.diff(W, prepend=W[0])
    CP = np.cumsum(dw * np.r_[c[0], c[:-1]])
    return M, W, CP


def financing_price(side, ie, ix, fill, M, W, CP, spec: dict) -> dict:
    """Financing per trade in price units, positive = paid. nights = server midnights in (t[ie], t[ix]]; wn = weighted nights.
    tab: today's swap table as it is (mode 1: points x point per weighted night; mode 5: percent per year / 360 of the price of the day; mode 6: of the open
    price). pct: today's swap taken as a night fraction of the reference price (``f_long`` / ``f_short``, from the holding-cost sheet) applied to the
    price of the day. NaN where the swap mode is not calculated or the sheet has no row."""
    side = np.asarray(side)
    nights = (M[ix] - M[ie]).astype(np.int64)
    wn = W[ix] - W[ie]
    cp = CP[ix] - CP[ie]
    rate = np.where(side > 0, spec["swap_long"], spec["swap_short"])
    mode = spec["swap_mode"]
    if mode == 1:
        tab = -rate * spec["point"] * wn
    elif mode == 5:
        tab = -rate / 100.0 / 360.0 * cp
    elif mode == 6:
        tab = -rate / 100.0 / 360.0 * fill * wn
    elif mode == 0:
        tab = np.zeros(len(side))
    else:
        tab = np.full(len(side), np.nan)
    f = np.where(side > 0, spec.get("f_long", np.nan), spec.get("f_short", np.nan))
    pct = f * cp
    return {"nights": nights, "wn": wn, "tab": tab, "pct": pct}
