"""TradingView-semantics indicators (numba).  Phase 2, P2-0001.

Every function takes/returns float64 numpy arrays aligned bar-for-bar with the
input.  NaN plays the role of Pine's `na`.  Semantics follow TradingView's
documented reference implementations:

  ta.rma   seed = SMA of the first `n` non-na values, then alpha=1/n recursion
  ta.ema   seed = first non-na source value (na(sum[1]) ? src : ...), alpha=2/(n+1)
  ta.atr   rma(ta.tr(true), n)
  ta.dmi   Wilder DMI/ADX exactly as the Pine reference (rma, fixnan, adx = rma of |+di - -di| / sum)
  ta.highest / ta.lowest / ta.sma / math.sum   na until a full window of non-na values exists
  ta.pivothigh / ta.pivotlow   value reported on the detection bar (right bars later)
  ta.barssince   na until the condition was first true; 0 on the bar it is true

Pivot tie handling is a parameter (`tie_mode`) because it is verified against
TradingView in indicator_check (see runs/P2-0001/indicator_check.json).
tie_mode: 0 = centre must be >= every other bar in the window (only strictly
greater neighbours disqualify), 1 = strict on the left, non-strict on the right,
2 = non-strict on the left, strict on the right, 3 = strict on both sides.
"""
from __future__ import annotations

import numpy as np
from numba import njit

NAN = np.nan


@njit(cache=True)
def tr(high, low, close, handle_na):
    n = len(close)
    out = np.empty(n)
    for i in range(n):
        if i == 0:
            out[i] = (high[i] - low[i]) if handle_na else np.nan
        else:
            a = high[i] - low[i]
            b = abs(high[i] - close[i - 1])
            c = abs(low[i] - close[i - 1])
            m = a
            if b > m:
                m = b
            if c > m:
                m = c
            out[i] = m
    return out


@njit(cache=True)
def sma(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        s = 0.0
        ok = True
        for j in range(i - n + 1, i + 1):
            v = x[j]
            if np.isnan(v):
                ok = False
                break
            s += v
        if ok:
            out[i] = s / n
    return out


@njit(cache=True)
def rsum(x, n):
    """math.sum(x, n)"""
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        s = 0.0
        ok = True
        for j in range(i - n + 1, i + 1):
            v = x[j]
            if np.isnan(v):
                ok = False
                break
            s += v
        if ok:
            out[i] = s
    return out


@njit(cache=True)
def rma(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    alpha = 1.0 / n
    run = 0  # consecutive non-na count
    for i in range(m):
        if np.isnan(x[i]):
            run = 0
            out[i] = np.nan
            continue
        run += 1
        prev = out[i - 1] if i > 0 else np.nan
        if np.isnan(prev):
            if run >= n:
                s = 0.0
                for j in range(i - n + 1, i + 1):
                    s += x[j]
                out[i] = s / n
        else:
            out[i] = alpha * x[i] + (1.0 - alpha) * prev
    return out


@njit(cache=True)
def ema(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    alpha = 2.0 / (n + 1.0)
    for i in range(m):
        prev = out[i - 1] if i > 0 else np.nan
        if np.isnan(prev):
            out[i] = x[i]
        else:
            out[i] = alpha * x[i] + (1.0 - alpha) * prev  # nan src -> nan
    return out


def atr(high, low, close, n):
    return rma(tr(high, low, close, True), n)


@njit(cache=True)
def highest(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        best = -np.inf
        ok = True
        for j in range(i - n + 1, i + 1):
            v = x[j]
            if np.isnan(v):
                ok = False
                break
            if v > best:
                best = v
        if ok:
            out[i] = best
    return out


@njit(cache=True)
def lowest(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        best = np.inf
        ok = True
        for j in range(i - n + 1, i + 1):
            v = x[j]
            if np.isnan(v):
                ok = False
                break
            if v < best:
                best = v
        if ok:
            out[i] = best
    return out


def shift(x, k):
    """x[k] in Pine (k bars back); na fill."""
    out = np.full(len(x), np.nan)
    if k == 0:
        return x.copy()
    if k < len(x):
        out[k:] = x[:-k]
    return out


@njit(cache=True)
def _fixnan(x):
    out = x.copy()
    last = np.nan
    for i in range(len(x)):
        if np.isnan(out[i]):
            out[i] = last
        else:
            last = out[i]
    return out


def dmi(high, low, close, di_len=14, adx_len=14):
    """returns (plus, minus, adx) like ta.dmi(di_len, adx_len)"""
    n = len(close)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    up[1:] = high[1:] - high[:-1]
    dn[1:] = -(low[1:] - low[:-1])
    plus_dm = np.full(n, np.nan)
    minus_dm = np.full(n, np.nan)
    for i in range(1, n):
        plus_dm[i] = up[i] if (up[i] > dn[i] and up[i] > 0) else 0.0
        minus_dm[i] = dn[i] if (dn[i] > up[i] and dn[i] > 0) else 0.0
    trur = rma(tr(high, low, close, False), di_len)
    with np.errstate(divide="ignore", invalid="ignore"):
        plus = _fixnan(100.0 * rma(plus_dm, di_len) / trur)
        minus = _fixnan(100.0 * rma(minus_dm, di_len) / trur)
        s = plus + minus
        denom = np.where(s == 0, 1.0, s)
        adx = 100.0 * rma(np.abs(plus - minus) / denom, adx_len)
    return plus, minus, adx


@njit(cache=True)
def pivot_high(x, left, right, tie_mode):
    """ta.pivothigh: out[i] = x[i-right] if x[i-right] is a pivot, else na."""
    n = len(x)
    out = np.full(n, np.nan)
    for i in range(left + right, n):
        c = i - right
        v = x[c]
        if np.isnan(v):
            continue
        ok = True
        for j in range(c - left, c):
            w = x[j]
            if np.isnan(w):
                ok = False
                break
            if tie_mode == 1 or tie_mode == 3:
                if w >= v:
                    ok = False
                    break
            else:
                if w > v:
                    ok = False
                    break
        if not ok:
            continue
        for j in range(c + 1, c + right + 1):
            w = x[j]
            if np.isnan(w):
                ok = False
                break
            if tie_mode == 2 or tie_mode == 3:
                if w >= v:
                    ok = False
                    break
            else:
                if w > v:
                    ok = False
                    break
        if ok:
            out[i] = v
    return out


@njit(cache=True)
def pivot_low(x, left, right, tie_mode):
    n = len(x)
    out = np.full(n, np.nan)
    for i in range(left + right, n):
        c = i - right
        v = x[c]
        if np.isnan(v):
            continue
        ok = True
        for j in range(c - left, c):
            w = x[j]
            if np.isnan(w):
                ok = False
                break
            if tie_mode == 1 or tie_mode == 3:
                if w <= v:
                    ok = False
                    break
            else:
                if w < v:
                    ok = False
                    break
        if not ok:
            continue
        for j in range(c + 1, c + right + 1):
            w = x[j]
            if np.isnan(w):
                ok = False
                break
            if tie_mode == 2 or tie_mode == 3:
                if w <= v:
                    ok = False
                    break
            else:
                if w < v:
                    ok = False
                    break
        if ok:
            out[i] = v
    return out


@njit(cache=True)
def barssince(cond):
    """cond: bool array.  Returns float array (nan = never true yet)."""
    n = len(cond)
    out = np.full(n, np.nan)
    last = -1
    for i in range(n):
        if cond[i]:
            last = i
        if last >= 0:
            out[i] = i - last
    return out


@njit(cache=True)
def percent_r_raw(high, low, close, n):
    """f_percentR in the script: 100*(close-hh)/(hh-ll), -50 if hh==ll.
    hh/ll are na until n bars exist; comparison `na != 0` is treated as false
    (-> -50.0), matching the (to-be-verified) TradingView behaviour; see
    indicator_check.json for the verification of the early-bar values."""
    hh = highest(high, n)
    ll = lowest(low, n)
    m = len(close)
    out = np.empty(m)
    for i in range(m):
        d = hh[i] - ll[i]
        if np.isnan(d):
            out[i] = np.nan  # replaced by caller according to na_neq_is_true
        elif d != 0.0:
            out[i] = 100.0 * (close[i] - hh[i]) / d
        else:
            out[i] = -50.0
    return out


def percent_r(high, low, close, n, smooth, na_neq_is_true=False):
    """ta.ema(f_percentR(n), smooth).  na_neq_is_true=False: when hh/ll are na the
    function returns -50.0 (na != 0.0 evaluates false); True: returns na."""
    raw = percent_r_raw(high, low, close, n)
    if not na_neq_is_true:
        raw = np.where(np.isnan(raw), -50.0, raw)
    return ema(raw, smooth)


def choppiness(high, low, close, mintick, n=14):
    """100*log10(sum(tr(true),n)/max(highest-lowest, mintick))/log10(n)"""
    s = rsum(tr(high, low, close, True), n)
    rng = np.maximum(highest(high, n) - lowest(low, n), mintick)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100.0 * np.log10(s / rng) / np.log10(float(n))
