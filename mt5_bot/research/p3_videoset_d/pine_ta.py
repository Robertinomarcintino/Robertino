# -*- coding: utf-8 -*-
"""Pine Script built-ins as numpy / numba functions (fast version). Engineering base only: no strategy, no result.

Conventions (shared by all functions)
 * a series is a float64 numpy array, one value per bar, oldest first; Pine `na` is NaN. A bool series is passed and returned as a numpy bool array (NaN in a comparison gives False, as in Pine).
 * "bar k" below is the 0-based position in the array handed in. "first value on bar k" means bars 0..k-1 are NaN.
 * every start-up rule is labelled DOCUMENTED (stated by the Pine reference manual as far as the author of this file knows it, nothing here was looked up online) or ASSUMED (chosen here; the probe
   scripts `probe_builtins_*.pine` exist to confirm or refute it on the platform; `probe_check.py` prints which candidate rule matched). Where two readings are plausible the function takes a
   keyword that selects the reading; the default is the author's best guess and is ASSUMED unless said otherwise.
 * NaN inside a window (sma, wma, stdev, linreg, sum ...) gives NaN for every window that contains it (ASSUMED, probed with the "gap" series: close with na on every bar whose bar_index % 50 == 10).
 * the platform's own start (the first bar the script calculates, `calc_bars_count`) is bar 0 here. History before it does not exist for the script (ASSUMED; probed through `h_c3`, `tr0`).

Division by zero: `div()` returns NaN where the divisor is 0 (ASSUMED; probed by m_div0 / m_div00). All other code in this file uses numpy division under errstate-ignore and so gives +-inf where
the rest of the formula yields it; where the Pine reference code is written with `?:` guards (rsi) the guards are reproduced.
"""
from __future__ import annotations

import math

import numba as nb
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

NAN = float("nan")


def _f(x) -> np.ndarray:
    return np.ascontiguousarray(x, dtype=np.float64)


def _win(x: np.ndarray, n: int) -> np.ndarray:
    """Sliding windows (view) of length n; row j = x[j..j+n-1]. Empty (0, n) view if len(x) < n."""
    if n < 1:
        raise ValueError("length must be >= 1")
    if len(x) < n:
        return np.empty((0, n))
    return sliding_window_view(x, n)


_BLOCK_ELEMS = 1 << 22        # round seven: window reductions run over blocks of rows of at most this many window elements (32 MB as float64), so that a long window on a long series never builds an (n_bars x n) matrix


def _blocks(m: int, n: int):
    """Row slices covering 0..m-1 in blocks of at most _BLOCK_ELEMS // n rows. Every row is reduced by the same numpy call on the same strides as before; only the number of rows per call changes."""
    step = max(1, _BLOCK_ELEMS // max(1, n))
    for s0 in range(0, m, step):
        yield slice(s0, min(m, s0 + step))


def _lead(x: np.ndarray, n: int, vals: np.ndarray) -> np.ndarray:
    """Pad with n-1 NaN in front: result[i] = vals[i-n+1]."""
    out = np.full(len(x), np.nan)
    if len(vals):
        out[n - 1:] = vals
    return out


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- basics
def shift(x, n: int = 1, fill=np.nan) -> np.ndarray:
    """History operator x[n] (n >= 0): value n bars ago; the first n bars are `fill` (NaN = na). DOCUMENTED (history reference before the first bar is na). Works for float and bool arrays
    (for bool use fill=False; Pine treats na bool as false in conditions)."""
    x = np.asarray(x)
    if n < 0:
        raise ValueError("history offset must be >= 0")
    out = np.full(x.shape, fill, dtype=x.dtype if x.dtype == bool else np.float64)
    if n == 0:
        return x.astype(out.dtype)
    if n < len(x):
        out[n:] = x[:-n]
    return out


def isna(x) -> np.ndarray:
    """na(x). DOCUMENTED."""
    return np.isnan(_f(x))


def nz(x, repl: float = 0.0) -> np.ndarray:
    """nz(x, repl): replace na by repl (default 0). DOCUMENTED."""
    x = _f(x)
    return np.where(np.isnan(x), repl, x)


def iff(cond, a, b) -> np.ndarray:
    """v4 iff(cond, a, b) = cond ? a : b, per bar. DOCUMENTED. cond NaN-free bool array (na cond is treated as false, ASSUMED)."""
    return np.where(np.asarray(cond, dtype=bool), _f(a), _f(b))


def div(a, b) -> np.ndarray:
    """a / b with NaN where b == 0 (ASSUMED: Pine float division by zero gives na; probe keys m_div0, m_div00 check NaN against +-inf)."""
    a, b = _f(a), _f(b)
    with np.errstate(all="ignore"):
        return np.where(b == 0.0, np.nan, a / b)


def change(x, n: int = 1) -> np.ndarray:
    """ta.change(x, n) = x - x[n]. First value on bar n. DOCUMENTED."""
    x = _f(x)
    return x - shift(x, n)


def hl2(h, l):
    return (_f(h) + _f(l)) / 2.0


def hlc3(h, l, c):
    return (_f(h) + _f(l) + _f(c)) / 3.0


def ohlc4(o, h, l, c):
    return (_f(o) + _f(h) + _f(l) + _f(c)) / 4.0


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- math.*
def math_max(*xs):
    """math.max(a, b, ...) elementwise; NaN if any argument is NaN (ASSUMED)."""
    out = _f(xs[0])
    for x in xs[1:]:
        out = np.maximum(out, _f(x))     # np.maximum propagates NaN
    return out


def math_min(*xs):
    """math.min(a, b, ...) elementwise; NaN if any argument is NaN (ASSUMED; probe keys m_max_na, m_min_na)."""
    out = _f(xs[0])
    for x in xs[1:]:
        out = np.minimum(out, _f(x))
    return out


def math_avg(*xs):
    """math.avg(a, b, ...) = arithmetic mean of the arguments; NaN if any argument is NaN (ASSUMED; probe m_avg_na)."""
    s = _f(xs[0]).copy()
    for x in xs[1:]:
        s = s + _f(x)
    return s / len(xs)


def math_abs(x):
    """math.abs. DOCUMENTED."""
    return np.abs(_f(x))


def math_round(x, precision: int | None = None):
    """math.round(x): nearest integer; exact .5 ties go AWAY FROM ZERO (ASSUMED; probe m_round has ties at -1.5, -0.5, 0.5, 1.5). With precision: rounded to that many decimals (same tie rule)."""
    x = _f(x)
    if precision is None:
        return np.sign(x) * np.floor(np.abs(x) + 0.5)
    k = 10.0 ** precision
    return np.sign(x) * np.floor(np.abs(x) * k + 0.5) / k


def math_floor(x):
    """math.floor. DOCUMENTED."""
    return np.floor(_f(x))


def math_ceil(x):
    """math.ceil. DOCUMENTED."""
    return np.ceil(_f(x))


def math_sqrt(x):
    """math.sqrt; NaN for negative input (ASSUMED; probe m_sqrtneg)."""
    with np.errstate(all="ignore"):
        return np.sqrt(_f(x))


def math_pow(a, b):
    """math.pow(a, b); NaN for negative base with fractional exponent (ASSUMED; probe m_pow_neg)."""
    with np.errstate(all="ignore"):
        return np.power(_f(a), _f(b))


def math_exp(x):
    """math.exp. DOCUMENTED."""
    with np.errstate(all="ignore"):
        return np.exp(_f(x))


def math_log(x):
    """math.log (natural); NaN for x < 0, -inf for x == 0 (numpy behaviour, ASSUMED; probe keys m_logneg, m_log0 - the platform may give NaN for 0)."""
    with np.errstate(all="ignore"):
        r = np.log(_f(x))
    return r


def math_log10(x):
    """math.log10; same remarks as math_log. ASSUMED for x <= 0 (probe m_log10 covers x > 0 only)."""
    with np.errstate(all="ignore"):
        return np.log10(_f(x))


def math_sin(x):
    """math.sin (radians). DOCUMENTED."""
    return np.sin(_f(x))


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- windows
def sma(x, n: int) -> np.ndarray:
    """ta.sma(x, n): mean of the last n values. First value on bar n-1 (DOCUMENTED). A window holding NaN gives NaN (ASSUMED)."""
    x = _f(x)
    w = _win(x, n)
    v = np.empty(len(w))
    for b in _blocks(len(w), n):
        v[b] = w[b].mean(axis=1)
    return _lead(x, n, v)


def msum(x, n: int) -> np.ndarray:
    """math.sum(x, n) (v4 sum): sum of the last n values. First value on bar n-1 (ASSUMED; the alternative reading, cum(x) - cum(x)[n], would give the first value on bar n; probe keys sum_c9,
    sum_absch10 (the latter has NaN on bar 0 from ta.change) decide). NaN in window gives NaN (ASSUMED)."""
    x = _f(x)
    w = _win(x, n)
    v = np.empty(len(w))
    for b in _blocks(len(w), n):
        v[b] = w[b].sum(axis=1)
    return _lead(x, n, v)


def wma(x, n: int) -> np.ndarray:
    """ta.wma(x, n): weights 1..n, newest bar weight n, divided by n(n+1)/2. First value on bar n-1 (DOCUMENTED). NaN in window gives NaN (ASSUMED)."""
    x = _f(x)
    w = np.arange(1, n + 1, dtype=np.float64)
    win = _win(x, n)
    v = np.empty(len(win))
    for b in _blocks(len(win), n):
        v[b] = win[b] @ w
    return _lead(x, n, v / (n * (n + 1) / 2.0))


def vwma(x, v, n: int) -> np.ndarray:
    """ta.vwma(x, n) = sma(x*volume, n) / sma(volume, n). First value on bar n-1 (DOCUMENTED, the manual gives this equivalence)."""
    x, v = _f(x), _f(v)
    with np.errstate(all="ignore"):
        return sma(x * v, n) / sma(v, n)


def stdev(x, n: int, biased: bool = True) -> np.ndarray:
    """ta.stdev(x, n, biased=true): population standard deviation (divisor n) of the last n values (DOCUMENTED: biased is the default; unbiased divides by n-1). First value on bar n-1
    (DOCUMENTED). NaN in window gives NaN (ASSUMED). Computed by the two-pass formula; the platform may use another formula, so equality to ~1e-12 relative is expected, not bit equality."""
    x = _f(x)
    w = _win(x, n)
    if len(w) == 0:
        return np.full(len(x), np.nan)
    ss = np.empty(len(w))
    for b in _blocks(len(w), n):
        wb = w[b]
        d = wb - wb.mean(axis=1, keepdims=True)
        ss[b] = (d * d).sum(axis=1)
    return _lead(x, n, np.sqrt(ss / (n if biased else n - 1)))


@nb.njit(cache=True)
def _roll_ext(x, n, want_max, skipna):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        best = np.nan
        bad = False
        for j in range(i - n + 1, i + 1):
            v = x[j]
            if v != v:
                if not skipna:
                    bad = True
                    break
                continue
            if best != best or (v > best if want_max else v < best):
                best = v
        if not bad:
            out[i] = best
    return out


def highest(x, n: int, skipna: bool = False) -> np.ndarray:
    """ta.highest(x, n): maximum of the last n values. First value on bar n-1 (ASSUMED; probe hi_h10 etc.). A window holding NaN gives NaN when skipna=False (ASSUMED default); skipna=True ignores NaN
    and gives NaN only if all n values are NaN. probe keys hi_gap10, hi_rsi12 decide between the two. The one-argument form `ta.highest(n)` is highest(high, n) (DOCUMENTED): pass the high series."""
    return _roll_ext(_f(x), int(n), True, bool(skipna))


def lowest(x, n: int, skipna: bool = False) -> np.ndarray:
    """ta.lowest(x, n); same rules as highest, all ASSUMED (the one-argument form is lowest(low, n), DOCUMENTED)."""
    return _roll_ext(_f(x), int(n), False, bool(skipna))


def linreg(x, n: int, offset: int = 0) -> np.ndarray:
    """ta.linreg(x, n, offset): least-squares line through the last n values (x-axis 0..n-1, oldest 0), value at position n-1-offset: intercept + slope*(n-1-offset). DOCUMENTED (manual formula).
    So offset 0 = value of the line at the current bar, offset 1 = one bar before it (the 'previous bar' end of the line). First value on bar n-1 (DOCUMENTED). n == 1 gives NaN (slope undefined, ASSUMED).
    NaN in window gives NaN (ASSUMED)."""
    x = _f(x)
    if n < 2:
        return np.full(len(x), np.nan)
    w = _win(x, n)
    k = np.arange(n, dtype=np.float64)
    sx = k.sum()
    sxx = (k * k).sum()
    sy = np.empty(len(w))
    sxy = np.empty(len(w))
    for b in _blocks(len(w), n):
        sy[b] = w[b].sum(axis=1)
        sxy[b] = w[b] @ k
    slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    icpt = (sy - slope * sx) / n
    return _lead(x, n, icpt + slope * (n - 1 - offset))


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- recursive
@nb.njit(cache=True)
def _ema_k(x, alpha, n):
    m = len(x)
    out = np.full(m, np.nan)
    prev = np.nan
    cnt = 0
    acc = 0.0
    for i in range(m):
        v = x[i]
        if v != v:
            continue                      # an empty value: empty output on this bar, the state is kept
        if prev != prev:
            acc += v                      # start-up: collect the first n values
            cnt += 1
            if cnt == n:
                prev = acc / n
                out[i] = prev
            continue
        prev = alpha * v + (1.0 - alpha) * prev
        out[i] = prev
    return out


def ema(x, n: int) -> np.ndarray:
    """ta.ema(x, n): alpha = 2/(n+1); value = alpha*x + (1-alpha)*previous value.
    START-UP - PROVEN on the platform 2026-12-07 (self-check probe keys ema2 .. ema250 and ema2x20, identical on all 6,715 daily bars): the output is empty until n values exist; the first value
    is the plain average of the first n values. (The reading used before, first value = first source value as in the manual's equivalent code, differed from the platform at the start.)
    EMPTY VALUE INSIDE THE SERIES - PROVEN the same day (key ema_gap10): the output is empty on that bar only and the next value continues from the last state.
    ASSUMED (not covered by a probe key): an empty value among the first n values is skipped as well, the first value being the average of the first n non-empty values. DOCUMENTED for the formula."""
    return _ema_k(_f(x), 2.0 / (n + 1.0), int(n))


@nb.njit(cache=True)
def _rma_k(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    prev = np.nan
    alpha = 1.0 / n
    for i in range(m):
        v = x[i]
        if v != v:
            prev = np.nan
            continue
        if prev != prev:
            if i >= n - 1:
                s = 0.0
                ok = True
                for j in range(i - n + 1, i + 1):
                    if x[j] != x[j]:
                        ok = False
                        break
                    s += x[j]
                cur = s / n if ok else np.nan
            else:
                cur = np.nan
        else:
            cur = alpha * v + (1.0 - alpha) * prev
        out[i] = cur
        prev = cur
    return out


def rma(x, n: int) -> np.ndarray:
    """ta.rma(x, n): alpha = 1/n; first value = sma(x, n) at the first bar where n non-NaN values exist (bar n-1 for a series without NaN), then alpha*x + (1-alpha)*previous. DOCUMENTED (the manual's
    equivalent code seeds with ta.sma). After a NaN the output is NaN and the recursion re-seeds with the sma once n clean values exist again - ASSUMED, probe key rma_gap10."""
    return _rma_k(_f(x), int(n))


def tr(h, l, c, handle_na: bool = False) -> np.ndarray:
    """ta.tr / ta.tr(handle_na): max(h-l, |h-c[1]|, |l-c[1]|). On bar 0 there is no previous close: handle_na=False gives NaN (DOCUMENTED: the variable `ta.tr` / v4 `tr`), handle_na=True gives h-l
    on every bar whose previous close is NaN (DOCUMENTED; ta.atr uses the True form). Probe keys tr0 / tr1."""
    h, l, c = _f(h), _f(l), _f(c)
    pc = shift(c, 1)
    out = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))   # NaN wherever the previous close is NaN (bar 0 always)
    if handle_na and len(out):
        no_prev = np.isnan(pc)                                             # corrected 2026-12-06: every bar without a previous close, not only bar 0 (as pine_ref)
        out[no_prev] = (h - l)[no_prev]
    return out


def atr(h, l, c, n: int) -> np.ndarray:
    """ta.atr(n) = rma(tr(handle_na=True), n). First value on bar n-1 (the sma of the first n true ranges, bar 0 using h-l). DOCUMENTED (manual: atr is rma of true range; rma seeds with sma)."""
    return rma(tr(h, l, c, True), n)


def rsi(x, n: int) -> np.ndarray:
    """ta.rsi(x, n): up = rma(max(change,0), n), down = rma(max(-change,0), n); down == 0 -> 100, else up == 0 -> 0, else 100 - 100/(1+up/down). change is NaN on bar 0, so the first value is on
    bar n (DOCUMENTED via the manual's rma-based code). The flat case up == down == 0 gives 100 (ASSUMED; the guards are those of the old built-in definition as the author remembers it)."""
    x = _f(x)
    d = change(x)
    with np.errstate(invalid="ignore"):
        up = rma(np.where(np.isnan(d), np.nan, np.maximum(d, 0.0)), n)
        dn = rma(np.where(np.isnan(d), np.nan, np.maximum(-d, 0.0)), n)
        with np.errstate(all="ignore"):
            r = 100.0 - 100.0 / (1.0 + up / dn)
        r = np.where(dn == 0.0, 100.0, np.where(up == 0.0, 0.0, r))
    return np.where(np.isnan(up) | np.isnan(dn), np.nan, r)


def hma(x, n: int, half: str = "floor", outer: str = "round") -> np.ndarray:
    """ta.hma(x, n) = wma(2*wma(x, n/2) - wma(x, n), r) with r made from sqrt(n).
    Sub-length n/2: PROVEN on the platform 2026-12-07 for n = 55 (key hma_c55): rounded DOWN (half='floor'); half='round' (ties up) was rejected there.
    Outer length r: outer='round' (round(sqrt(n)), the default so far) or outer='floor' (floor(sqrt(n))). OPEN: for n = 55 both give 7 and the platform agrees; for n = 14 and n = 21 the
    platform differs from outer='round' (run of 2026-12-07), outer='floor' is the candidate reading (probe keys hma_c14, hma_c21); the default is ASSUMED until that run is in. First value on bar n-1+r-1 (consequence of the formula)."""
    x = _f(x)
    h = n // 2 if half == "floor" else int(math.floor(n / 2.0 + 0.5))
    h = max(h, 1)
    r = int(math.floor(math.sqrt(n) + 0.5)) if outer == "round" else int(math.floor(math.sqrt(n)))
    r = max(r, 1)
    return wma(2.0 * wma(x, h) - wma(x, n), r)


def cum(x) -> np.ndarray:
    """ta.cum(x): running sum, cum[i] = nz(cum[i-1]) + x[i]; first value on bar 0 = x[0]. DOCUMENTED. A NaN input gives NaN on that bar and the sum restarts from 0 afterwards (literal nz reading, ASSUMED;
    probe key cum_chg has NaN on bar 0 only)."""
    x = _f(x)
    out = np.full(len(x), np.nan)
    s = 0.0
    for i in range(len(x)):
        if x[i] != x[i]:
            s = 0.0
            continue
        s += x[i]
        out[i] = s
    return out


def mfi(src, vol, n: int, bar0: str = "literal") -> np.ndarray:
    """ta.mfi(src, n) = 100 - 100/(1 + upper/lower), upper = math.sum(volume * (change(src) <= 0 ? 0 : src), n), lower = math.sum(volume * (change(src) >= 0 ? 0 : src), n) (the manual's equivalent code as
    the author remembers it) - DOCUMENTED formula, ASSUMED start. On bar 0 change is NaN, so both conditions are false and both branches take src: bar0='literal' (default) keeps that, first value on
    bar n-1; bar0='skip' leaves bar 0 out of both sums and gives the first value on bar n. Probe key mfi14 decides. lower == 0: 100 if upper > 0 (ASSUMED division by zero = +inf), NaN if both 0."""
    src, vol = _f(src), _f(vol)
    d = change(src)
    with np.errstate(invalid="ignore"):
        up_term = np.where(d <= 0, 0.0, src) * vol
        lo_term = np.where(d >= 0, 0.0, src) * vol
    if bar0 == "skip":
        up_term[:1] = np.nan
        lo_term[:1] = np.nan
    up = msum(up_term, n)
    lo = msum(lo_term, n)
    with np.errstate(all="ignore"):
        return 100.0 - 100.0 / (1.0 + up / lo)


def macd(x, fast: int, slow: int, signal: int):
    """ta.macd(x, fast, slow, signal) -> (macd, signal, hist): macd = ema(x,fast) - ema(x,slow), signal = ema(macd, signal), hist = macd - signal. Start-up follows from the ema start-up (macd from the bar where the slow ema exists, signal after `signal` further values).
    ASSUMED: signal is an EMA (not an SMA) of the macd line; probe keys macd_l, macd_s, macd_h."""
    ml = ema(x, fast) - ema(x, slow)
    sg = ema(ml, signal)
    return ml, sg, ml - sg


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- cross, since, pivots
def crossover(a, b) -> np.ndarray:
    """ta.crossover(a, b): a > b now and a[1] <= b[1]. Bool; False on bar 0 and wherever a comparison involves NaN. DOCUMENTED (definition); the False-on-NaN part is ASSUMED."""
    a, b = _f(a), _f(b)
    with np.errstate(invalid="ignore"):
        return (a > b) & (shift(a) <= shift(b))


def crossunder(a, b) -> np.ndarray:
    """ta.crossunder(a, b): a < b now and a[1] >= b[1]. Same rules as crossover (DOCUMENTED definition, ASSUMED NaN handling)."""
    a, b = _f(a), _f(b)
    with np.errstate(invalid="ignore"):
        return (a < b) & (shift(a) >= shift(b))


def cross(a, b) -> np.ndarray:
    """ta.cross(a, b) = crossover or crossunder. DOCUMENTED (it is true when the two series cross in either direction)."""
    return crossover(a, b) | crossunder(a, b)


def barssince(cond) -> np.ndarray:
    """ta.barssince(cond): bars since cond was last true, 0 on a bar where it is true; NaN until it has been true once. DOCUMENTED. NaN cond counts as false (ASSUMED)."""
    cond = np.asarray(cond)
    c = np.where(np.isnan(cond), False, cond != 0) if cond.dtype != bool else cond
    out = np.full(len(c), np.nan)
    last = -1
    for i in range(len(c)):
        if c[i]:
            last = i
        if last >= 0:
            out[i] = i - last
    return out


@nb.njit(cache=True)
def _pivot_k(x, left, right, want_max, strict_left, strict_right):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(left + right, m):
        c = i - right
        v = x[c]
        if v != v:
            continue
        ok = True
        for j in range(c - left, c + right + 1):
            if x[j] != x[j]:
                ok = False
                break
        if not ok:
            continue
        for j in range(c - left, c):
            if want_max:
                if x[j] > v or (strict_left and x[j] == v):
                    ok = False
                    break
            else:
                if x[j] < v or (strict_left and x[j] == v):
                    ok = False
                    break
        if ok:
            for j in range(c + 1, c + right + 1):
                if want_max:
                    if x[j] > v or (strict_right and x[j] == v):
                        ok = False
                        break
                else:
                    if x[j] < v or (strict_right and x[j] == v):
                        ok = False
                        break
        if ok:
            out[i] = v
    return out


_TIES = {"all": (False, False), "left_strict": (True, False), "right_strict": (False, True), "both_strict": (True, True)}


def pivothigh(x, left: int, right: int, ties: str = "all") -> np.ndarray:
    """ta.pivothigh(x, left, right): on bar i the value x[i-right] if it is a pivot high, else NaN (the pivot is only known `right` bars after it, so the value appears on the confirming bar i). A pivot:
    no value among the `left` bars before and the `right` bars after it is higher. First possible bar left+right (DOCUMENTED). Equal values: ties='all' (default) = a value equal to a neighbour still counts;
    'left_strict' / 'right_strict' / 'both_strict' = equal neighbours on that side cancel the pivot - ASSUMED, probe key ph_tie (synthetic plateaus) decides, probe_check prints which one matched.
    A NaN anywhere in the window gives NaN (ASSUMED). The two-argument source form `ta.pivothigh(left, right)` is pivothigh(high, left, right) (DOCUMENTED)."""
    sl, sr = _TIES[ties]
    return _pivot_k(_f(x), int(left), int(right), True, sl, sr)


def pivotlow(x, left: int, right: int, ties: str = "all") -> np.ndarray:
    """ta.pivotlow(x, left, right); mirror of pivothigh (two-argument form uses low). Same ASSUMED tie rules; probe key pl_tie."""
    sl, sr = _TIES[ties]
    return _pivot_k(_f(x), int(left), int(right), False, sl, sr)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- supertrend, heikinashi
@nb.njit(cache=True)
def _st_k(h, l, c, atrv, factor):
    m = len(c)
    st = np.full(m, np.nan)
    dr = np.full(m, np.nan)
    lo = np.full(m, np.nan)
    up = np.full(m, np.nan)
    for i in range(m):
        src = (h[i] + l[i]) / 2.0
        a = atrv[i]
        ub = src + factor * a            # NaN while atr is NaN
        lb = src - factor * a
        plb = 0.0
        pub = 0.0
        pst = np.nan
        pc = np.nan
        pa = np.nan
        if i > 0:
            plb = lo[i - 1] if lo[i - 1] == lo[i - 1] else 0.0
            pub = up[i - 1] if up[i - 1] == up[i - 1] else 0.0
            pst = st[i - 1]
            pc = c[i - 1]
            pa = atrv[i - 1]
        # lowerBand := lowerBand > prevLowerBand or close[1] < prevLowerBand ? lowerBand : prevLowerBand   (comparisons with NaN are false)
        if lb > plb or pc < plb:
            lo[i] = lb
        else:
            lo[i] = plb
        if ub < pub or pc > pub:
            up[i] = ub
        else:
            up[i] = pub
        if pa != pa:
            d = 1.0
        elif pst == pub:
            d = -1.0 if c[i] > up[i] else 1.0
        else:
            d = 1.0 if c[i] < lo[i] else -1.0
        dr[i] = d
        st[i] = lo[i] if d == -1.0 else up[i]
    return st, dr


def supertrend(h, l, c, factor: float, period: int, warmup: str = "literal"):
    """ta.supertrend(factor, atrPeriod) -> (supertrend, direction); direction -1 = up-trend (line = lower band), +1 = down-trend. A line-by-line port of the reference manual's equivalent code as the
    author remembers it (DOCUMENTED as remembered, to be confirmed by probe keys st21, d21, st31, d31): source hl2, atr = ta.atr(period), bands src -+ factor*atr, band ratchet with the previous
    close, previous bands nz()-ed to 0, direction 1 while atr[1] is NaN, line = lower band if direction == -1 else upper band.
    warmup='literal' (default): exactly that code. Consequence: direction is 1 on bars 0..period-1, the line is 0.0 on bar 0 (nz of a NaN band), NaN on bars 1..period-2 and finite from bar period-1.
    warmup='na': the line and the direction are NaN on every bar where atr is NaN (bars 0..period-2) - the reading in which the built-in shows nothing during warm-up (ASSUMED alternative; the probe
    prints which reading matched)."""
    h, l, c = _f(h), _f(l), _f(c)
    a = atr(h, l, c, period)
    st, d = _st_k(h, l, c, a, float(factor))
    if warmup == "na":
        bad = np.isnan(a)
        st = np.where(bad, np.nan, st)
        d = np.where(bad, np.nan, d)
    return st, d


def heikinashi(o, h, l, c):
    """Heikin-Ashi candles (what `heikinashi(...)` / `ticker.heikinashi(...)` feeds to security): close = (o+h+l+c)/4, open = (previous open + previous close)/2 with the first open = (o+c)/2, high =
    max(h, open, close), low = min(l, open, close). Formula DOCUMENTED (standard); the seed of the first open is ASSUMED, probe file `_3` (keys ha_o, ha_c). Returns (ho, hh, hl, hc)."""
    o, h, l, c = _f(o), _f(h), _f(l), _f(c)
    hc = (o + h + l + c) / 4.0
    ho = np.empty(len(c))
    for i in range(len(c)):
        ho[i] = (o[i] + c[i]) / 2.0 if i == 0 else (ho[i - 1] + hc[i - 1]) / 2.0
    return ho, np.maximum(h, np.maximum(ho, hc)), np.minimum(l, np.minimum(ho, hc)), hc


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- catalogue
#: name -> (start-up rule, DOCUMENTED / ASSUMED); used by the README table and the report. Keep in step with the docstrings.
STARTUP = {
    "sma": ("first value bar n-1; NaN in window -> NaN", "DOCUMENTED (start) / ASSUMED (NaN)"),
    "msum": ("first value bar n-1; NaN in window -> NaN", "ASSUMED"),
    "wma": ("first value bar n-1; weights 1..n, newest n", "DOCUMENTED"),
    "vwma": ("sma(x*v)/sma(v); first value bar n-1", "DOCUMENTED"),
    "stdev": ("biased (divisor n); first value bar n-1", "DOCUMENTED"),
    "highest": ("first value bar n-1; NaN in window -> NaN (skipna=False)", "ASSUMED"),
    "lowest": ("first value bar n-1; NaN in window -> NaN (skipna=False)", "ASSUMED"),
    "linreg": ("first value bar n-1; value at n-1-offset on the fitted line", "DOCUMENTED"),
    "ema": ("empty until n values exist; first value bar n-1 = plain average of the first n; alpha 2/(n+1); an empty source value gives an empty output on that bar only", "PROVEN on the platform 2026-12-07 (was DOCUMENTED as remembered, and wrong)"),
    "rma": ("seeded with sma(x,n), first value bar n-1", "DOCUMENTED (as remembered) / ASSUMED (after NaN)"),
    "tr": ("bar 0 NaN (handle_na=False) or h-l (True)", "DOCUMENTED"),
    "atr": ("rma(tr(True), n); first value bar n-1", "DOCUMENTED"),
    "rsi": ("rma of up/down moves; first value bar n; flat -> 100", "DOCUMENTED (start) / ASSUMED (flat)"),
    "hma": ("wma(2*wma(x,n/2)-wma(x,n), round(sqrt n)); n/2 floored (or rounded)", "ASSUMED (n/2 integerisation)"),
    "cum": ("running sum, first value bar 0", "DOCUMENTED"),
    "mfi": ("sum of vol*src by change sign; first value bar n-1 (literal) or n (skip)", "ASSUMED (bar 0)"),
    "macd": ("ema fast - ema slow; signal = ema of the line; the line starts on bar slow-1, the signal on bar slow+signal-2", "ASSUMED (signal type); not compared with the platform after the EMA correction"),
    "crossover": ("a>b and a[1]<=b[1]; False on bar 0 / NaN", "DOCUMENTED / ASSUMED (NaN)"),
    "crossunder": ("a<b and a[1]>=b[1]; False on bar 0 / NaN", "DOCUMENTED / ASSUMED (NaN)"),
    "cross": ("crossover or crossunder", "DOCUMENTED"),
    "barssince": ("NaN until first true; 0 on a true bar", "DOCUMENTED"),
    "change": ("x - x[n]; first value bar n", "DOCUMENTED"),
    "pivothigh": ("value x[i-right] shown on bar i; first bar left+right; ties 'all'", "DOCUMENTED (timing) / ASSUMED (ties)"),
    "pivotlow": ("mirror of pivothigh", "DOCUMENTED (timing) / ASSUMED (ties)"),
    "supertrend": ("manual's equivalent code; direction 1 while atr[1] NaN", "DOCUMENTED (as remembered)"),
    "heikinashi": ("first open (o+c)/2", "ASSUMED (seed)"),
    "shift/nz/na/iff": ("x[n] NaN for first n bars; nz 0; na = NaN", "DOCUMENTED"),
    "div": ("x/0 -> NaN", "ASSUMED"),
    "math_*": ("NaN propagates; round ties away from zero; log/sqrt of negative NaN", "ASSUMED (ties, domain edges)"),
}
