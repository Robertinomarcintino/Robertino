# -*- coding: utf-8 -*-
"""Numba kernels of the stage-3f families I1-I16 (programme v1.9 s3f). LONG side only; the short side is the same kernel
on the mirrored series (o,h,l,c -> -o,-l,-h,-c), see ``signals.py``.

Every kernel returns ``(flag, entry, stop, target)`` (length n, one candidate per bar, ``flag[i]`` = signal bar i_sig = i).
``entry`` is NaN except for the stop-entry families (I9, I10, I13: the stop trigger price). Nothing after bar i_sig
influences row i_sig (prefix invariance); forward-scanning families (I14, I15, I16) write their row at the bar of the
first close above the neckline / flag high, using bars up to that bar only.
"""
import numpy as np
from numba import njit

SWING_HALF = 3


@njit(cache=True)
def _alloc(n):
    return np.zeros(n, np.bool_), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)


@njit(cache=True)
def _minl(l, a, b):
    m = l[a]
    for k in range(a + 1, b + 1):
        if l[k] < m:
            m = l[k]
    return m


@njit(cache=True)
def _maxh(h, a, b):
    m = h[a]
    for k in range(a + 1, b + 1):
        if h[k] > m:
            m = h[k]
    return m


# ------------------------------------------------------------------------------------------ I1
@njit(cache=True)
def k_i1(l, A, rsi):
    """RSI(14) > 30 and at least one RSI < 30 among the previous 10 bars. Stop: lowest low of the last 10 bars - 0.25 A."""
    n = len(l)
    flag, entry, stop, target = _alloc(n)
    for i in range(10, n):
        a = A[i]
        r = rsi[i]
        if not (a == a and r == r) or i < 9:
            continue
        if not r > 30.0:
            continue
        found = False
        for k in range(i - 10, i):
            rk = rsi[k]
            if rk == rk and rk < 30.0:
                found = True
                break
        if found:
            flag[i] = True
            stop[i] = _minl(l, i - 9, i) - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I2 / I6
@njit(cache=True)
def k_div(l, A, osc, slp, mode):
    """Divergence of consecutive swing lows. mode 0 (I2): osc = RSI(14); mode 1 (I6): osc = MACD histogram.
    Signal bar = the bar at which the second swing is known (j2 + 3)."""
    n = len(l)
    flag, entry, stop, target = _alloc(n)
    last = -1
    for i in range(n):
        j2 = i - SWING_HALF
        if j2 < SWING_HALF or not (slp[j2] == slp[j2]):
            continue
        j1 = last
        last = j2
        if j1 < 0:
            continue
        a = A[i]
        if not (a == a):
            continue
        gap = j2 - j1
        if gap < 5 or gap > 40:
            continue
        o1 = osc[j1]
        o2 = osc[j2]
        if not (o1 == o1 and o2 == o2):
            continue
        if not (slp[j1] - slp[j2] >= 0.1 * a):
            continue
        if mode == 0:
            if not (o2 - o1 >= 3.0 and o1 < 35.0):
                continue
        else:
            if not (o1 < 0.0 and o2 < 0.0 and o2 > o1):
                continue
        flag[i] = True
        stop[i] = slp[j2] - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I3
@njit(cache=True)
def k_i3(l, c, A, rsi2, sma200, sma5):
    """Close above SMA200 and RSI(2) < 10. Stop: bar low - 1 A. Natural target: SMA5 of the signal bar."""
    n = len(l)
    flag, entry, stop, target = _alloc(n)
    for i in range(n):
        a = A[i]
        r = rsi2[i]
        s2 = sma200[i]
        s5 = sma5[i]
        if not (a == a and r == r and s2 == s2 and s5 == s5):
            continue
        if c[i] > s2 and r < 10.0:
            flag[i] = True
            stop[i] = l[i] - 1.0 * a
            target[i] = s5
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I4
@njit(cache=True)
def k_i4(l, A, macd, sig):
    """MACD crosses above its signal line (previous bar macd <= signal) while both are below zero."""
    n = len(l)
    flag, entry, stop, target = _alloc(n)
    for i in range(10, n):
        a = A[i]
        m1, s1, m0, s0 = macd[i], sig[i], macd[i - 1], sig[i - 1]
        if not (a == a and m1 == m1 and s1 == s1 and m0 == m0 and s0 == s0):
            continue
        if m1 > s1 and m0 <= s0 and m1 < 0.0 and s1 < 0.0:
            flag[i] = True
            stop[i] = _minl(l, i - 9, i) - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I5
@njit(cache=True)
def k_i5(l, A, macd):
    """MACD > 0 after the 10 closes immediately before were all below zero."""
    n = len(l)
    flag, entry, stop, target = _alloc(n)
    for i in range(10, n):
        a = A[i]
        m = macd[i]
        if not (a == a and m == m and m > 0.0):
            continue
        ok = True
        for k in range(i - 10, i):
            mk = macd[k]
            if not (mk == mk and mk < 0.0):
                ok = False
                break
        if ok:
            flag[i] = True
            stop[i] = _minl(l, i - 9, i) - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I7
@njit(cache=True)
def k_i7(l, c, A, lower, sma20):
    """A close below the lower Bollinger band (episode start b), then the first close back above the lower band at bar i
    with i - b <= 5. Stop: lowest low of bars b..i - 0.25 A. Natural target: SMA20 of the signal bar."""
    n = len(l)
    flag, entry, stop, target = _alloc(n)
    active = False
    b = -1
    for i in range(n):
        lo = lower[i]
        if not (lo == lo):
            active = False
            continue
        if active and i - b > 5:
            active = False
        if active:
            if c[i] > lo:
                a = A[i]
                if a == a and sma20[i] == sma20[i]:
                    flag[i] = True
                    stop[i] = _minl(l, b, i) - 0.25 * a
                    target[i] = sma20[i]
                active = False
        elif c[i] < lo:
            active = True
            b = i
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I8
@njit(cache=True)
def k_i8(c, A, upper, sma20, sq):
    """Squeeze (band width / SMA20 lowest of the last 120 bars) at some bar among the previous 5, and a close above the
    upper band. Stop: SMA20 - 0.25 A."""
    n = len(c)
    flag, entry, stop, target = _alloc(n)
    for i in range(5, n):
        a = A[i]
        u = upper[i]
        s = sma20[i]
        if not (a == a and u == u and s == s):
            continue
        if not c[i] > u:
            continue
        found = False
        for k in range(i - 5, i):
            if sq[k]:
                found = True
                break
        if found:
            flag[i] = True
            stop[i] = s - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I9 / I10
@njit(cache=True)
def k_turtle(h, A, nbars):
    """Buy stop for the next bar at the highest high of the previous ``nbars`` bars (bars i-nbars+1..i, placed at the close
    of bar i). entry = that price; stop = entry - 2 A (the simulator measures 2 A from the actual fill)."""
    n = len(h)
    flag, entry, stop, target = _alloc(n)
    for i in range(nbars - 1, n):
        a = A[i]
        if not (a == a):
            continue
        hh = _maxh(h, i - nbars + 1, i)
        flag[i] = True
        entry[i] = hh
        stop[i] = hh - 2.0 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I11
@njit(cache=True)
def k_i11(o, l, c, A):
    n = len(c)
    flag, entry, stop, target = _alloc(n)
    for i in range(9, n):
        a = A[i]
        if not (a == a):
            continue
        if not (c[i] > o[i] and c[i - 1] < o[i - 1]):
            continue
        if not (o[i] <= c[i - 1] and c[i] >= o[i - 1]):
            continue
        if not (c[i] - o[i] >= 0.75 * a):
            continue
        lo2 = min(l[i], l[i - 1])
        if lo2 <= _minl(l, i - 9, i):
            flag[i] = True
            stop[i] = lo2 - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I12
@njit(cache=True)
def k_i12(o, h, l, c, A):
    n = len(c)
    flag, entry, stop, target = _alloc(n)
    for i in range(9, n):
        a = A[i]
        if not (a == a):
            continue
        rg = h[i] - l[i]
        if not (rg >= 1.0 * a):
            continue
        wick = min(o[i], c[i]) - l[i]
        if not (wick >= (2.0 / 3.0) * rg):
            continue
        if l[i] <= _minl(l, i - 9, i):
            flag[i] = True
            stop[i] = l[i] - 0.25 * a
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I13
@njit(cache=True)
def k_i13(h, l, A):
    """Inside bar i (inside bar i-1, the mother bar, range >= 1 A). entry = mother high (buy stop), stop = mother low."""
    n = len(h)
    flag, entry, stop, target = _alloc(n)
    for i in range(1, n):
        a = A[i]
        if not (a == a):
            continue
        if h[i] <= h[i - 1] and l[i] >= l[i - 1] and (h[i - 1] - l[i - 1]) >= 1.0 * a:
            flag[i] = True
            entry[i] = h[i - 1]
            stop[i] = l[i - 1]
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I14
@njit(cache=True)
def k_i14(h, l, c, A, slp):
    """Double bottom. At the bar kn = j2 + 3 where the second swing low is known: neckline = highest high of bars
    j1+1..j2-1; first close above it in kn..kn+20 gives the signal bar q; shape tests use A[q]."""
    n = len(c)
    flag, entry, stop, target = _alloc(n)
    last = -1
    for kn in range(n):
        j2 = kn - SWING_HALF
        if j2 < SWING_HALF or not (slp[j2] == slp[j2]):
            continue
        j1 = last
        last = j2
        if j1 < 0:
            continue
        gap = j2 - j1
        if gap < 10 or gap > 60:
            continue
        neck = _maxh(h, j1 + 1, j2 - 1)
        low2 = min(slp[j1], slp[j2])
        for q in range(kn, min(kn + 20, n - 1) + 1):
            if c[q] > neck:
                a = A[q]
                if a == a and abs(slp[j1] - slp[j2]) <= 0.25 * a and neck - low2 >= 2.0 * a and not flag[q]:
                    flag[q] = True
                    stop[q] = low2 - 0.25 * a
                    target[q] = neck + (neck - low2)
                break
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I15
@njit(cache=True)
def k_i15(h, l, c, A, slp):
    """Inverse head and shoulders: three consecutive swing lows j1 < j2 < j3 (j3 known at kn = j3 + 3)."""
    n = len(c)
    flag, entry, stop, target = _alloc(n)
    p1 = -1
    p2 = -1
    for kn in range(n):
        j3 = kn - SWING_HALF
        if j3 < SWING_HALF or not (slp[j3] == slp[j3]):
            continue
        j1 = p1
        j2 = p2
        p1 = p2
        p2 = j3
        if j1 < 0:
            continue
        if j3 - j1 > 120 or j2 - j1 < 2 or j3 - j2 < 2:
            continue
        neck = max(_maxh(h, j1 + 1, j2 - 1), _maxh(h, j2 + 1, j3 - 1))
        for q in range(kn, min(kn + 20, n - 1) + 1):
            if c[q] > neck:
                a = A[q]
                if a == a and slp[j2] <= slp[j1] - 0.5 * a and slp[j2] <= slp[j3] - 0.5 * a \
                        and abs(slp[j1] - slp[j3]) <= 1.0 * a and not flag[q]:
                    flag[q] = True
                    stop[q] = slp[j3] - 0.25 * a
                    target[q] = neck + (neck - slp[j2])
                break
    return flag, entry, stop, target


# ------------------------------------------------------------------------------------------ I16
@njit(cache=True)
def k_i16(h, l, c, A):
    """Flag. Pole = the 8 bars p-7..p (rise from the lowest low to the highest high, low before high, size >= 4 A tested at
    the signal bar). Flag = bars p+1..q-1 (4 to 15 bars), range <= 40% of the pole, lows above the pole midpoint. Signal bar
    q = the first close above the highest high of the flag bars."""
    n = len(c)
    flag, entry, stop, target = _alloc(n)
    for p in range(7, n - 1):
        la = p - 7
        hb = p - 7
        lo = l[la]
        hi = h[hb]
        for k in range(p - 6, p + 1):
            if l[k] < lo:
                lo = l[k]
                la = k
            if h[k] >= hi:
                hi = h[k]
                hb = k
        if not la < hb:
            continue
        pole = hi - lo
        mid = 0.5 * (hi + lo)
        fh = -1e300
        fl = 1e300
        for q in range(p + 1, min(p + 16, n - 1) + 1):
            m = q - 1 - p
            if m >= 1:
                if h[q - 1] > fh:
                    fh = h[q - 1]
                if l[q - 1] < fl:
                    fl = l[q - 1]
                if fl <= mid or (fh - fl) > 0.4 * pole:
                    break
                if c[q] > fh:
                    if m >= 4:
                        a = A[q]
                        if a == a and pole >= 4.0 * a and not flag[q]:
                            flag[q] = True
                            stop[q] = fl - 0.25 * a
                    break
    return flag, entry, stop, target
