# -*- coding: utf-8 -*-
"""Numba kernels of the stage-3 setups (programme v1.6 s3c). LONG side only.

The short side is produced by running the same kernel on the mirrored series (o,h,l,c -> -o,-l,-h,-c; ATR is
invariant under this map and EMAs are exactly negated), so long and short are exact mirror images by construction.

Every kernel returns ``(flag, entry, stop, cancel, target)``: arrays of length n, one candidate per bar; ``flag[i]``
says that bar i is a signal bar (i_sig = i). Nothing after bar i_sig influences the row, except S10 (see its kernel).
"""
import numpy as np
from numba import njit

SWING_HALF = 3          # 3 bars each side (7-bar window), known 3 bars later
LEVEL_WINDOW = 250      # S11 / S12: swing points of the last 250 bars
LEVEL_MIN_POINTS = 3
LEVEL_TOL = 0.25        # in A


@njit(cache=True)
def _alloc(n):
    return (np.zeros(n, np.bool_), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan))


# ------------------------------------------------------------------------------------------
# swings
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def swing_arrays(h, l):
    """(swing high price at bar j or NaN, swing low price at bar j or NaN). j is a swing high when h[j] is the highest
    high of bars j-3..j+3 (ties count). Known at bar j+3; NaN for j < 3 and j > n-4."""
    n = len(h)
    sh = np.full(n, np.nan)
    sl = np.full(n, np.nan)
    for j in range(SWING_HALF, n - SWING_HALF):
        mx = h[j]
        mn = l[j]
        for k in range(j - SWING_HALF, j + SWING_HALF + 1):
            if h[k] > mx:
                mx = h[k]
            if l[k] < mn:
                mn = l[k]
        if h[j] >= mx:
            sh[j] = h[j]
        if l[j] <= mn:
            sl[j] = l[j]
    return sh, sl


# ------------------------------------------------------------------------------------------
# S1 EMA break and retest
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s1(h, l, c, A, ema):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    for b in range(10, n):
        a = A[b]
        e = ema[b]
        if not (a == a and e == e):
            continue
        if c[b] < e + 0.25 * a:                 # break by at least 0.25 A
            continue
        if not (c[b - 1] < ema[b - 1]):         # a cross: the previous close was below
            continue
        cnt = 0
        for k in range(b - 10, b):
            if c[k] < ema[k]:
                cnt += 1
        if cnt < 8:
            continue
        mn = l[b]
        for r in range(b + 1, min(b + 12, n - 1) + 1):
            if l[r] < mn:
                mn = l[r]
            ar = A[r]
            er = ema[r]
            if not (ar == ar and er == er):
                break
            if l[r] <= er + 0.1 * ar and c[r] > er:
                if not flag[r]:
                    flag[r] = True
                    stop[r] = mn - 0.25 * ar
                break
            if c[r] < er - 0.25 * ar:           # a close more than 0.25 A below the EMA: break is void
                break
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S2 fair value gap, S6 sweep then fair value gap
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def _gap_at(o, h, l, c, A, i, body_mult):
    a = A[i]
    if i < 2 or not (a == a):
        return False
    return (l[i] >= h[i - 2] + 0.3 * a) and ((c[i - 1] - o[i - 1]) >= body_mult * a)


@njit(cache=True)
def k_s2(o, h, l, c, A):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    for i in range(2, n):
        if _gap_at(o, h, l, c, A, i, 1.0):
            flag[i] = True
            entry[i] = l[i]
            stop[i] = h[i - 2] - 0.25 * A[i]
            cancel[i] = h[i - 2]
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S3 order block
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s3(o, h, l, c, A, shp):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    cur = np.nan
    broken = True
    for i in range(n):
        j = i - SWING_HALF
        if j >= SWING_HALF and shp[j] == shp[j]:    # a swing high becomes known at bar i
            cur = shp[j]
            broken = False
        if cur == cur and (not broken) and c[i] > cur:
            broken = True                           # the first close above the swing high, whatever follows
            a = A[i]
            if a == a and i >= 5:
                mn = l[i]
                for k in range(i - 4, i):
                    if l[k] < mn:
                        mn = l[k]
                if c[i] - mn >= 2.0 * a:
                    blk = -1
                    for k in range(i - 1, i - 6, -1):
                        if c[k] < o[k]:
                            blk = k
                            break
                    if blk >= 0:
                        flag[i] = True
                        entry[i] = h[blk]
                        stop[i] = l[blk] - 0.25 * a
                        cancel[i] = l[blk]
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S4 / S5 liquidity sweeps
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s4(l, c, A, slp):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    sj = np.empty(n, np.int64)
    sp = np.empty(n)
    m = 0
    for i in range(n):
        j = i - SWING_HALF
        if j >= SWING_HALF and slp[j] == slp[j]:
            sj[m] = j
            sp[m] = slp[j]
            m += 1
        lev = np.nan
        for k in range(m - 1, -1, -1):
            if i - sj[k] >= 10:
                lev = sp[k]
                break
        a = A[i]
        if lev == lev and a == a and l[i] < lev and c[i] > lev:
            flag[i] = True
            stop[i] = l[i] - 0.25 * a
        while m > 0 and sp[m - 1] > l[i]:            # traded below: no longer unbroken
            m -= 1
    return flag, entry, stop, cancel, target


@njit(cache=True)
def k_s5(l, c, A, pl, key):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    runmin = np.inf
    prev = -1
    for i in range(n):
        if i == 0 or key[i] != prev:
            runmin = np.inf
            prev = key[i]
        lev = pl[i]
        a = A[i]
        if lev == lev and a == a and l[i] < lev and c[i] > lev and runmin >= lev:
            flag[i] = True
            stop[i] = l[i] - 0.25 * a
        if l[i] < runmin:
            runmin = l[i]
    return flag, entry, stop, cancel, target


@njit(cache=True)
def k_s6(o, h, l, c, A, sweep):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    last = -1
    for i in range(2, n):
        if not _gap_at(o, h, l, c, A, i, 0.75):
            continue
        s = -1
        for k in range(i - 1, max(i - 8, last + 1) - 1, -1):
            if k >= 0 and sweep[k]:
                s = k
                break
        if s < 0:
            continue
        st = l[s] - 0.25 * A[i]
        if st < l[i]:
            flag[i] = True
            entry[i] = l[i]
            stop[i] = st
            cancel[i] = h[i - 2]
            last = i
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S7 / S8 VWAP
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s7(h, l, c, v, A, day):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    idx = 0
    sv = 0.0
    svp = 0.0
    svpp = 0.0
    base = 0.0
    for i in range(n):
        tp = (h[i] + l[i] + c[i]) / 3.0
        if i == 0 or day[i] != day[i - 1]:
            idx = 0
            sv = 0.0
            svp = 0.0
            svpp = 0.0
            base = tp
        d = tp - base
        w = v[i]
        sv += w
        svp += w * d
        svpp += w * d * d
        idx += 1
        a = A[i]
        if idx >= 6 and sv > 0.0 and a == a:
            mu = svp / sv
            vw = base + mu
            var = svpp / sv - mu * mu
            sd = np.sqrt(var) if var > 0.0 else 0.0
            if c[i] < vw - 2.0 * sd and (vw - c[i]) >= 0.5 * a:
                flag[i] = True
                stop[i] = l[i] - 1.0 * a
                target[i] = vw
    return flag, entry, stop, cancel, target


@njit(cache=True)
def k_s8(h, l, c, v, A, day):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    idx = 0
    sv = 0.0
    svp = 0.0
    base = 0.0
    allabove = True
    fired = False
    for i in range(n):
        tp = (h[i] + l[i] + c[i]) / 3.0
        if i == 0 or day[i] != day[i - 1]:
            idx = 0
            sv = 0.0
            svp = 0.0
            base = tp
            allabove = True
            fired = False
        d = tp - base
        w = v[i]
        sv += w
        svp += w * d
        a = A[i]
        if sv > 0.0:
            vw = base + svp / sv
            if idx >= 6 and allabove and (not fired) and a == a and l[i] <= vw and c[i] > vw:
                flag[i] = True
                stop[i] = l[i] - 0.5 * a
                fired = True
            if not (c[i] > vw):
                allabove = False
        else:
            allabove = False
        idx += 1
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S9 exhaustion
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s9(h, l, c, v, A):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    for i in range(20, n):
        a = A[i]
        if not (a == a):
            continue
        if h[i] - l[i] < 2.0 * a:
            continue
        if c[i] < 0.5 * (h[i] + l[i]):
            continue
        vm = 0.0
        for k in range(i - 20, i):
            vm += v[k]
        vm /= 20.0
        if not (vm > 0.0 and v[i] >= 2.0 * vm):
            continue
        mn = l[i]
        for k in range(i - 19, i):
            if l[k] < mn:
                mn = l[k]
        if l[i] > mn:
            continue
        if i < 11 or not (c[i - 11] - c[i - 1] >= 3.0 * a):
            continue
        flag[i] = True
        stop[i] = l[i] - 0.25 * a
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S10 session gap fill (uses the open of bar i_sig + 1)
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s10(o, c, A, t):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    for k in range(1, n - 1):
        if t[k] - t[k - 1] <= 6 * 3600:
            continue
        if t[k + 1] - t[k] > 6 * 3600:
            continue
        a = A[k]
        if not (a == a):
            continue
        if o[k + 1] <= c[k - 1] - 1.0 * a:
            flag[k] = True
            stop[k] = o[k + 1] - 1.5 * a
            target[k] = c[k - 1]
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# support / resistance levels (S11, S12)
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def _merge_points(shp, slp):
    """Swing points (bar index, price) of both kinds, ascending in bar index."""
    n = len(shp)
    cnt = 0
    for j in range(n):
        if shp[j] == shp[j]:
            cnt += 1
        if slp[j] == slp[j]:
            cnt += 1
    pj = np.empty(cnt, np.int64)
    pp = np.empty(cnt)
    m = 0
    for j in range(n):
        if shp[j] == shp[j]:
            pj[m] = j
            pp[m] = shp[j]
            m += 1
        if slp[j] == slp[j]:
            pj[m] = j
            pp[m] = slp[j]
            m += 1
    return pj, pp


@njit(cache=True)
def _level_below(pj, pp, i, P, tol, buf):
    """Nearest cluster mean below P among the swing points of bars [i-250, i-4] (known by bar i-1). Clusters are
    built greedily downwards from the highest point below P: a point joins while every member stays within tol of the
    cluster mean; the first cluster with at least 3 points is the level. NaN if none."""
    lo = np.searchsorted(pj, i - LEVEL_WINDOW, side="left")
    hi = np.searchsorted(pj, i - 1 - SWING_HALF, side="right")
    m = 0
    for k in range(lo, hi):
        if pp[k] < P:
            buf[m] = pp[k]
            m += 1
    if m < LEVEL_MIN_POINTS:
        return np.nan
    tmp = np.sort(buf[:m])
    cnt = 0
    s = 0.0
    top = 0.0
    for q in range(m - 1, -1, -1):
        p = tmp[q]
        if cnt == 0:
            cnt = 1
            s = p
            top = p
            continue
        nm = (s + p) / (cnt + 1)
        if top - nm <= tol and nm - p <= tol:
            cnt += 1
            s += p
        else:
            if cnt >= LEVEL_MIN_POINTS:
                return s / cnt
            cnt = 1
            s = p
            top = p
    if cnt >= LEVEL_MIN_POINTS:
        return s / cnt
    return np.nan


@njit(cache=True)
def _level_above(pj, pp, i, P, tol, buf):
    """Mirror of ``_level_below``: nearest cluster mean above P, clusters built greedily upwards."""
    lo = np.searchsorted(pj, i - LEVEL_WINDOW, side="left")
    hi = np.searchsorted(pj, i - 1 - SWING_HALF, side="right")
    m = 0
    for k in range(lo, hi):
        if pp[k] > P:
            buf[m] = pp[k]
            m += 1
    if m < LEVEL_MIN_POINTS:
        return np.nan
    tmp = np.sort(buf[:m])
    cnt = 0
    s = 0.0
    bot = 0.0
    for q in range(m):
        p = tmp[q]
        if cnt == 0:
            cnt = 1
            s = p
            bot = p
            continue
        nm = (s + p) / (cnt + 1)
        if nm - bot <= tol and p - nm <= tol:
            cnt += 1
            s += p
        else:
            if cnt >= LEVEL_MIN_POINTS:
                return s / cnt
            cnt = 1
            s = p
            bot = p
    if cnt >= LEVEL_MIN_POINTS:
        return s / cnt
    return np.nan


@njit(cache=True)
def k_s11(h, l, c, A, shp, slp):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    pj, pp = _merge_points(shp, slp)
    buf = np.empty(len(pp) + 1)
    for i in range(LEVEL_WINDOW, n):
        a = A[i]
        if not (a == a):
            continue
        if c[i] < 0.5 * (h[i] + l[i]):
            continue
        lev = _level_below(pj, pp, i, c[i - 1], LEVEL_TOL * a, buf)
        if not (lev == lev):
            continue
        if l[i] >= lev - 0.5 * a and l[i] <= lev + 0.1 * a and c[i] > lev:
            flag[i] = True
            stop[i] = min(lev - 0.75 * a, l[i] - 0.25 * a)
    return flag, entry, stop, cancel, target


@njit(cache=True)
def k_s12(l, c, A, shp, slp):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    pj, pp = _merge_points(shp, slp)
    buf = np.empty(len(pp) + 1)
    for b in range(LEVEL_WINDOW, n):
        a = A[b]
        if not (a == a):
            continue
        # cheap pre-check: the close of bar b-1 is below the close of bar b
        if not (c[b] > c[b - 1]):
            continue
        lev = _level_above(pj, pp, b, c[b - 1], LEVEL_TOL * a, buf)
        if not (lev == lev):
            continue
        if c[b] <= lev + 0.5 * a:
            continue
        ok = True
        for k in range(b - 10, b):
            if not (c[k] < lev):
                ok = False
                break
        if not ok:
            continue
        for r in range(b + 1, min(b + 12, n - 1) + 1):
            ar = A[r]
            if not (ar == ar):
                break
            if l[r] <= lev + 0.1 * ar and c[r] > lev:
                if not flag[r]:
                    flag[r] = True
                    stop[r] = l[r] - 0.25 * ar
                break
    return flag, entry, stop, cancel, target


# ------------------------------------------------------------------------------------------
# S13 trend pullback
# ------------------------------------------------------------------------------------------
@njit(cache=True)
def k_s13(o, l, c, A, ema20, ema50, trend):
    n = len(c)
    flag, entry, stop, cancel, target = _alloc(n)
    for i in range(5, n):
        a = A[i]
        e = ema20[i]
        if not (a == a and e == e and ema50[i] == ema50[i]):
            continue
        if not (trend[i] and e > ema50[i]):
            continue
        if not (l[i] <= e and c[i] > e and c[i] > o[i]):
            continue
        ok = True
        for k in range(i - 5, i):
            if not (l[k] > ema20[k]):
                ok = False
                break
        if ok:
            flag[i] = True
            stop[i] = l[i] - 0.5 * a
    return flag, entry, stop, cancel, target
