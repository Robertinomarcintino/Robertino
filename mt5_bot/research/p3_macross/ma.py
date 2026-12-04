# -*- coding: utf-8 -*-
"""Section 3ar (addendum 9, owner instruction O-049): moving-average crosses, lengths and variations.

Pure functions only (no data access): length sets, EMA arrays, the four signal variations V1..V4 (long side; the short side is the exact mirror: prices and
averages negated, high and low swapped), the higher-timeframe trend, and the numba position kernel with the three exits XC, E1, XT.
Readings that had to be chosen are listed in readings.txt (MA-1 ...)."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

# ------------------------------------------------------------------------------------------ definition space
# 18 length sets: (name, kind, lengths).  kind: "pair" (EMA fast / EMA slow), "price" (close against EMA L), "triple" (fast / middle / slow).
LENGTH_SETS = (
    [("EMA%d/%d" % (f, s), "pair", (f, s)) for f, s in ((5, 20), (8, 21), (10, 30), (10, 50), (12, 26), (20, 50), (20, 100), (20, 200), (50, 100), (50, 200))]
    + [("C/EMA%d" % L, "price", (L,)) for L in (20, 50, 100, 200)]
    + [("EMA%d/%d/%d" % t, "triple", t) for t in ((5, 13, 34), (8, 21, 55), (10, 20, 50), (20, 50, 200))]
)
SET_NAMES = [s[0] for s in LENGTH_SETS]
VARIATIONS = ("V1", "V2", "V3", "V4")
EXITS = ("XC", "E1", "XT")
EXIT_MODE = {"E1": 0, "XC": 1, "XT": 2, "XH": 3}          # XH: stop and fixed holding time only (benchmark of XC)
MAX_BARS = {"E1": 64, "XC": 512, "XT": 512}
STOP_A = 2.0
TARGET_R = 2.0
TRAIL_A = 3.0
V3_WINDOW = 20
V4_LAG = 5
BREAK_MIN = 2700                  # D-074: a trading break of at least 45 minutes (as research/p3_openclose/oc.py)
STEP = {"M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}
R_STOP, R_GAP, R_TARGET, R_TIME, R_TRAIL, R_XC = 1, 2, 3, 4, 5, 6
REASONS = ("none", "stop", "gap", "target", "time", "trail", "opposite_cross")
SPANS = sorted({L for _, _, lens in LENGTH_SETS for L in lens})


def definitions() -> list:
    """216 definitions in the fixed order: length set, variation, exit. Entry k is (set_name, variation, exit)."""
    return [(s, v, e) for s in SET_NAMES for v in VARIATIONS for e in EXITS]


def variant_id(d, tf, track, group) -> str:
    return "MAX-%s-%s-%s-%s-%s:%s" % (d[0].replace("/", "_"), d[1], d[2], tf, track, group)


def rules_text(d) -> str:
    s, v, e = d
    ver = {"V1": "V1 plain cross: fast at or below slow on the previous bar, fast above slow on this bar",
           "V2": "V2 the V1 cross only when the higher-timeframe trend is up (close above the EMA20 of bars 24 times longer, and that EMA rising; M15 uses H1 bars)",
           "V3": "V3 pullback after a V1 cross: within 20 bars after the cross, while fast stays above slow, the first bar whose low touches or passes the slow average and which closes above it and above its open; one entry per cross",
           "V4": "V4 the V1 cross only when the slow average is above its value five bars earlier and the close is above both averages"}[v]
    ex = {"XC": "XC exit at the open after the opposite cross (fast below slow at a close), at most 512 bars",
          "E1": "E1 target 2 R, at most 64 bars",
          "XT": "XT trail: highest close since entry minus 3 A, never lowered, at most 512 bars"}[e]
    return ("S3ar | %s | %s | long (short is the mirror) | entry at the open of the next bar | stop 2 A from the entry (A = ATR(20) of the signal bar) | %s | one position per "
            "instrument and definition, both sides by one definition | D-034, D-035, D-046, loader rules v5, D-074 variants for part-A passers | cm-mt5-0.1" % (s, ver, ex))


# ------------------------------------------------------------------------------------------ indicators
def ema(c: np.ndarray, span: int) -> np.ndarray:
    return pd.Series(c).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()


def ema_bank(c: np.ndarray) -> dict:
    return {L: ema(c, L) for L in SPANS}


def set_arrays(kind: str, lens: tuple, c: np.ndarray, bank: dict) -> tuple:
    """(F, S, S3): fast, slow (the middle average for a triple) and the third average (NaN array unless triple)."""
    if kind == "pair":
        return bank[lens[0]], bank[lens[1]], None
    if kind == "price":
        return c, bank[lens[0]], None
    return bank[lens[0]], bank[lens[1]], bank[lens[2]]


def state_sign(F: np.ndarray, S: np.ndarray) -> np.ndarray:
    """+1 fast above slow, -1 below, 0 equal or undefined (long view). Used by exit XC: a long exits when the sign is -1 at a close; a short when it is +1."""
    with np.errstate(invalid="ignore"):
        s = np.where(F > S, 1, np.where(F < S, -1, 0))
    return np.where(np.isfinite(F) & np.isfinite(S), s, 0).astype(np.int8)


# ------------------------------------------------------------------------------------------ signals (long view)
def cross_up(F, S, S3=None) -> np.ndarray:
    """V1: fast at or below slow on the previous bar, fast above slow on this bar (both defined on both bars). Triple: counts only when the
    middle average is above the slow one on this bar (all three in order; the first bar of the order because the previous bar had fast at or below middle)."""
    n = len(F)
    out = np.zeros(n, bool)
    if n < 2:
        return out
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(F[1:]) & np.isfinite(S[1:]) & np.isfinite(F[:-1]) & np.isfinite(S[:-1])
        x = ok & (F[:-1] <= S[:-1]) & (F[1:] > S[1:])
        if S3 is not None:
            x &= np.isfinite(S3[1:]) & (S[1:] > S3[1:])
    out[1:] = x
    return out


def v4_filter(S, c, F, kind) -> np.ndarray:
    """V4 condition at each bar: slow above its value five bars earlier, close above both averages (price kind: above the one average)."""
    n = len(c)
    out = np.zeros(n, bool)
    if n <= V4_LAG:
        return out
    with np.errstate(invalid="ignore"):
        rising = np.zeros(n, bool)
        rising[V4_LAG:] = S[V4_LAG:] > S[:-V4_LAG]
        above = c > S
        if kind != "price":
            above &= c > F
    return rising & above & np.isfinite(S) & np.isfinite(c)


@nb.njit(cache=True)
def _pullback(cross, F, S, o, l, c, window):
    """V3: for every cross at i0, the first bar j in i0+1..i0+window with fast above slow on every bar from i0 to j (the window ends at the first bar where fast is at or below slow),
    low <= slow, close > slow and close > open. One entry per cross."""
    n = len(c)
    out = np.zeros(n, np.bool_)
    for i0 in range(n):
        if not cross[i0]:
            continue
        for j in range(i0 + 1, min(n - 1, i0 + window) + 1):
            if not (F[j] > S[j]):
                break
            if l[j] <= S[j] and c[j] > S[j] and c[j] > o[j]:
                out[j] = True
                break
    return out


def signals_long(variation: str, kind: str, F, S, S3, o, l, c, htf_ok) -> np.ndarray:
    """Boolean array: signal bar (the bar whose close completes the signal) of the long side."""
    cr = cross_up(F, S, S3)
    if variation == "V1":
        return cr
    if variation == "V2":
        return cr & htf_ok
    if variation == "V3":
        Fv = np.ascontiguousarray(F, np.float64)
        return _pullback(cr, Fv, np.ascontiguousarray(S, np.float64), np.ascontiguousarray(o, np.float64), np.ascontiguousarray(l, np.float64),
                         np.ascontiguousarray(c, np.float64), V3_WINDOW)
    if variation == "V4":
        return cr & v4_filter(S, c, F, kind)
    raise ValueError(variation)


def build_signals(variation: str, kind: str, lens: tuple, o, h, l, c, bank_long: dict, bank_short: dict, up: np.ndarray, dn: np.ndarray) -> dict:
    """Signals of both sides of one (length set, variation): {"i": signal bar indices ascending, "side": +1 / -1}. The short side is the mirror: o, h, l, c and all
    averages negated (EMA is linear, so EMA(-c) = -EMA(c)), high and low swapped; the higher-timeframe condition is the downtrend."""
    F, S, S3 = set_arrays(kind, lens, c, bank_long)
    sl = signals_long(variation, kind, F, S, S3, o, l, c, up)
    mc = -c
    Fm, Sm, S3m = set_arrays(kind, lens, mc, bank_short)
    ss = signals_long(variation, kind, Fm, Sm, S3m, -o, -h, mc, dn)
    il, is_ = np.nonzero(sl)[0], np.nonzero(ss)[0]
    i = np.concatenate([il, is_]).astype(np.int64)
    side = np.concatenate([np.ones(len(il), np.int64), -np.ones(len(is_), np.int64)])
    order = np.argsort(i, kind="stable")
    return {"i": i[order], "side": side[order]}


def mirror_bank(bank: dict) -> dict:
    return {k: -v for k, v in bank.items()}


# ------------------------------------------------------------------------------------------ higher-timeframe trend
def htf_trend(frame: pd.DataFrame, step: int) -> tuple:
    """(up, down) per bar of ``frame`` (columns time, open, high, low, close, tick_volume): close above the EMA20 of bars 24 times longer and that EMA rising (down: mirror), from
    the last COMPLETED higher bar only (the engine's htf24 features, as research/p3_setups/signals)."""
    from sim import features as F
    if not len(frame):
        return np.zeros(0, bool), np.zeros(0, bool)
    ft = F.compute_features(F.bars_to_frame(frame), ["htf24_close_vs_ema20_A", "htf24_ema20_slope_A"], step=step, dtype=np.float64)
    vs = ft["htf24_close_vs_ema20_A"].to_numpy()
    sl = ft["htf24_ema20_slope_A"].to_numpy()
    with np.errstate(invalid="ignore"):
        return (vs > 0) & (sl > 0), (vs < 0) & (sl < 0)


def break_flags(t: np.ndarray, step: int) -> tuple:
    """(first bar after a break, last bar before a break) per bar; a break = the next bar opens at least BREAK_MIN seconds later than one bar step (D-074)."""
    n = len(t)
    a = np.zeros(n, np.bool_)
    b = np.zeros(n, np.bool_)
    if n > 1:
        g = (np.diff(t) >= step + BREAK_MIN)
        a[1:] = g
        b[:-1] = g
    return a, b


# ------------------------------------------------------------------------------------------ kernel
@nb.njit(cache=True)
def _pos(o, h, l, c, sp, st, brk_after, brk_before, j, d, a, mode, maxb, d074):
    """One position, entry bar j (already moved for D-074). Returns (code, k_exit, exit_px, reason, dist, at_open).
    code 0 done, 2 data ends before the exit. Bars are bid prices: a long fills at open + spread and exits on the bid; a short fills on the bid (open) and exits on the ask
    (+ spread). Stop before target in a bar; a bar that opens beyond the stop exits at that open (gap). Mode 0 E1: target 2 R, at most ``maxb`` bars; mode 1 XC: the opposite cross at a
    close (long: fast below slow, short: fast above slow) exits at the open of the next bar, at most ``maxb`` bars; mode 2 XT: stop raised to highest close since entry - 3 A
    (lowered to lowest close + 3 A for a short), never moved the other way, at most ``maxb`` bars; mode 3 XH: stop and the time exit only. Time exit at the close of bar
    j + maxb - 1. D-074 (d074 = 1): the time exit moves one bar earlier when it falls on the last bar before a break, an open exit (XC) on the first bar after a break moves one bar later."""
    n = len(o)
    dist = STOP_A * a
    fill = o[j] + sp[j] if d > 0 else o[j]
    stop = fill - d * dist
    tgt = np.nan
    if mode == 0:
        tgt = fill + d * TARGET_R * dist
    kend = j + maxb - 1
    if d074 == 1 and kend <= n - 1 and brk_before[kend] and kend - 1 >= j:
        kend = kend - 1
    kind = R_STOP
    best = -1e300 if d > 0 else 1e300
    xe = -1
    k = j
    last = min(kend, n - 1)
    while k <= last:
        if xe == k:
            px = o[k] if d > 0 else o[k] + sp[k]
            if d > 0:
                if o[k] <= stop:
                    return 0, k, o[k], R_GAP, dist, 1
            else:
                if px >= stop:
                    return 0, k, px, R_GAP, dist, 1
            return 0, k, px, R_XC, dist, 1
        if d > 0:
            if o[k] <= stop:
                return 0, k, o[k], R_GAP, dist, 1
            if l[k] <= stop:
                return 0, k, stop, kind, dist, 0
            if mode == 0 and h[k] >= tgt:
                return 0, k, tgt, R_TARGET, dist, 0
        else:
            ao = o[k] + sp[k]
            if ao >= stop:
                return 0, k, ao, R_GAP, dist, 1
            if h[k] + sp[k] >= stop:
                return 0, k, stop, kind, dist, 0
            if mode == 0 and l[k] + sp[k] <= tgt:
                return 0, k, tgt, R_TARGET, dist, 0
        if k == kend:
            return 0, k, (c[k] if d > 0 else c[k] + sp[k]), R_TIME, dist, 0
        if mode == 1 and xe < 0:
            if (d > 0 and st[k] < 0) or (d < 0 and st[k] > 0):
                xe = k + 1
                if d074 == 1 and xe <= n - 1 and brk_after[xe] and xe + 1 <= kend and xe + 1 <= n - 1:
                    xe = xe + 1
        if mode == 2:
            if d > 0:
                if c[k] > best:
                    best = c[k]
                cand = best - TRAIL_A * a
                if cand > stop:
                    stop = cand
                    kind = R_TRAIL
            else:
                if c[k] < best:
                    best = c[k]
                cand = best + TRAIL_A * a
                if cand < stop:
                    stop = cand
                    kind = R_TRAIL
        k += 1
    return 2, n - 1, 0.0, 0, dist, 0


@nb.njit(cache=True)
def _core(o, h, l, c, sp, ok, st, brk_after, brk_before, sig_i, side, A, maxb, mode, d074, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason):
    n = len(o)
    free_from = -1
    for s in range(len(sig_i)):
        j = sig_i[s] + 1
        if d074 == 1 and j <= n - 1 and brk_after[j] and j + 1 <= n - 1:
            j = j + 1
        status[s] = 0
        if j <= free_from:
            status[s] = 1
            continue
        if j < 1 or j > n - 1:
            status[s] = 2
            continue
        a = A[s]
        if not (a > 0.0) or not np.isfinite(a):
            status[s] = 3
            continue
        if not ok[j]:
            status[s] = 4
            continue
        code, kx, xpx, rs, dist, at_open = _pos(o, h, l, c, sp, st, brk_after, brk_before, j, side[s], a, mode, maxb[s], d074)
        if code == 2:
            status[s] = 9
            continue
        i_ent[s] = j
        i_exit[s] = kx
        fill_px[s] = o[j] + sp[j] if side[s] > 0 else o[j]
        dist_o[s] = dist
        exit_px[s] = xpx
        reason[s] = rs
        free_from = kx - 1 if at_open == 1 else kx


def _w(a, dt):
    return np.ascontiguousarray(a, dtype=dt)


def run(o, h, l, c, sp, ok, st, brk, sig_i, side, A, maxb, mode: int, d074: int = 0) -> dict:
    """Run signals through the kernel. sig_i: signal bar index (ascending), side +1 / -1, A: ATR of the signal bar, maxb: bars per signal (int array or one number), mode 0..3.
    Returns arrays per signal: status (0 taken, 1 blocked by an open position, 2 no entry bar, 3 bad A, 4 entry hour fails the spread test, 9 data ends before the exit), i_ent, i_exit,
    fill, dist, exit_px, reason, held (bars from entry to the exit moment: an exit at an open counts the bars before it, any other exit counts the exit bar)."""
    m = len(sig_i)
    status = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    fill = np.full(m, np.nan)
    dist = np.full(m, np.nan)
    xpx = np.full(m, np.nan)
    rs = np.zeros(m, np.int8)
    mb = np.full(m, int(maxb), np.int64) if np.isscalar(maxb) else _w(maxb, np.int64)
    ba, bb = brk
    _core(_w(o, np.float64), _w(h, np.float64), _w(l, np.float64), _w(c, np.float64), _w(sp, np.float64), _w(ok, np.bool_), _w(st, np.int8), _w(ba, np.bool_), _w(bb, np.bool_),
          _w(sig_i, np.int64), _w(side, np.int64), _w(A, np.float64), mb, int(mode), int(d074), status, ie, ix, fill, dist, xpx, rs)
    held = np.where(rs == R_XC, ix - ie, ix - ie + 1)
    held = np.where(rs == R_GAP, ix - ie, held)
    return {"status": status, "i_ent": ie, "i_exit": ix, "fill": fill, "dist": dist, "exit_px": xpx, "reason": rs, "held": held}


STATUS_NAMES = ["taken", "blocked_one_position", "no_entry_bar", "bad_atr", "entry_hour_fails_spread_test", "", "", "", "", "data_ends_before_exit"]
