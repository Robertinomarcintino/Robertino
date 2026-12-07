# -*- coding: utf-8 -*-
"""Second, independent implementation of the Pine built-ins of `pine_ta.py`: plain Python, no numpy, no numba, bar by bar the way a Pine script executes (state kept in variables that carry from
one bar to the next, history read with an explicit `back()`). It makes the SAME choices about start-up and NaN as `pine_ta.py` (see the docstrings there; the choices are listed once, there). Its job is to catch
coding errors in the fast version, not to settle the choices: the platform probe does that.

Inputs: any sequence of floats (NaN = na) or bools; outputs: python lists.
"""
from __future__ import annotations

import math

NAN = float("nan")


def isn(v) -> bool:
    return v != v


def back(x, i, k):
    """x[k] seen from bar i."""
    return x[i - k] if i - k >= 0 else NAN


def _list(x):
    return [float(v) for v in x]


def _cond(x):
    return [bool(v) if not (isinstance(v, float) and v != v) else False for v in x]


# ------------------------------------------------------------------------------------------------------------------------------------------------------------ basics
def shift(x, n=1, fill=NAN):
    return [back(x, i, n) if i - n >= 0 else fill for i in range(len(x))]


def nz(x, repl=0.0):
    return [repl if isn(v) else float(v) for v in x]


def iff(cond, a, b):
    return [float(a[i]) if cond[i] else float(b[i]) for i in range(len(cond))]


def div(a, b):
    return [NAN if b[i] == 0.0 else a[i] / b[i] for i in range(len(a))]


def change(x, n=1):
    return [x[i] - back(x, i, n) for i in range(len(x))]


# ------------------------------------------------------------------------------------------------------------------------------------------------------------ math
def _map1(f):
    def g(x):
        return [f(float(v)) for v in x]
    return g


def _round(v):
    if isn(v) or math.isinf(v):
        return v
    return math.floor(v + 0.5) if v >= 0 else -math.floor(-v + 0.5)


def math_round(x, precision=None):
    if precision is None:
        return [_round(float(v)) for v in x]
    k = 10.0 ** precision
    return [_round(float(v) * k) / k for v in x]


def _sqrt(v):
    return NAN if (isn(v) or v < 0) else math.sqrt(v)


def _log(v):
    if isn(v) or v < 0:
        return NAN
    return -math.inf if v == 0 else math.log(v)


def _log10(v):
    if isn(v) or v < 0:
        return NAN
    return -math.inf if v == 0 else math.log10(v)


def _exp(v):
    if isn(v):
        return NAN
    try:
        return math.exp(v)
    except OverflowError:
        return math.inf


def _pow(a, b):
    if isn(a) or isn(b):
        return NAN
    try:
        r = a ** b
    except ZeroDivisionError:
        return math.inf
    except OverflowError:
        return math.inf
    return NAN if isinstance(r, complex) else float(r)


math_abs = _map1(lambda v: abs(v))
math_floor = _map1(lambda v: v if (isn(v) or math.isinf(v)) else float(math.floor(v)))
math_ceil = _map1(lambda v: v if (isn(v) or math.isinf(v)) else float(math.ceil(v)))
math_sqrt = _map1(_sqrt)
math_log = _map1(_log)
math_log10 = _map1(_log10)
math_exp = _map1(_exp)
math_sin = _map1(lambda v: NAN if (isn(v) or math.isinf(v)) else math.sin(v))


def math_pow(a, b):
    return [_pow(float(a[i]), float(b[i])) for i in range(len(a))]


def _nanany(vals):
    return any(isn(v) for v in vals)


def math_max(*xs):
    n = len(xs[0])
    return [NAN if _nanany([x[i] for x in xs]) else max(float(x[i]) for x in xs) for i in range(n)]


def math_min(*xs):
    n = len(xs[0])
    return [NAN if _nanany([x[i] for x in xs]) else min(float(x[i]) for x in xs) for i in range(n)]


def math_avg(*xs):
    n = len(xs[0])
    out = []
    for i in range(n):
        vals = [float(x[i]) for x in xs]
        out.append(NAN if _nanany(vals) else sum(vals) / len(vals))
    return out


# ------------------------------------------------------------------------------------------------------------------------------------------------------------ windows
def _window(x, i, n):
    """x[i-n+1..i] or None when fewer than n bars exist or a value is NaN."""
    if i < n - 1:
        return None
    w = [x[j] for j in range(i - n + 1, i + 1)]
    return None if _nanany(w) else w


def sma(x, n):
    out = []
    for i in range(len(x)):
        w = _window(x, i, n)
        out.append(NAN if w is None else sum(w) / n)
    return out


def msum(x, n):
    out = []
    for i in range(len(x)):
        w = _window(x, i, n)
        out.append(NAN if w is None else sum(w))
    return out


def wma(x, n):
    out = []
    for i in range(len(x)):
        w = _window(x, i, n)
        if w is None:
            out.append(NAN)
            continue
        num = 0.0
        for k, v in enumerate(w):               # k = 0 is the oldest bar of the window
            num += (k + 1) * v
        out.append(num / (n * (n + 1) / 2.0))
    return out


def vwma(x, v, n):
    a = sma([x[i] * v[i] for i in range(len(x))], n)
    b = sma(v, n)
    out = []
    for i in range(len(x)):
        out.append(NAN if (isn(a[i]) or isn(b[i])) else (a[i] / b[i] if b[i] != 0 else (NAN if a[i] == 0 else math.copysign(math.inf, a[i]))))
    return out


def stdev(x, n, biased=True):
    out = []
    for i in range(len(x)):
        w = _window(x, i, n)
        if w is None:
            out.append(NAN)
            continue
        m = sum(w) / n
        out.append(math.sqrt(sum((v - m) ** 2 for v in w) / (n if biased else n - 1)))
    return out


def _ext(x, n, want_max, skipna):
    out = []
    for i in range(len(x)):
        if i < n - 1:
            out.append(NAN)
            continue
        vals = [x[j] for j in range(i - n + 1, i + 1)]
        if _nanany(vals):
            if not skipna:
                out.append(NAN)
                continue
            vals = [v for v in vals if not isn(v)]
            if not vals:
                out.append(NAN)
                continue
        out.append(max(vals) if want_max else min(vals))
    return out


def highest(x, n, skipna=False):
    return _ext(x, n, True, skipna)


def lowest(x, n, skipna=False):
    return _ext(x, n, False, skipna)


def linreg(x, n, offset=0):
    out = []
    xm = (n - 1) / 2.0
    sxx = sum((k - xm) ** 2 for k in range(n))
    for i in range(len(x)):
        w = _window(x, i, n)
        if w is None or n < 2:
            out.append(NAN)
            continue
        ym = sum(w) / n
        slope = sum((k - xm) * (w[k] - ym) for k in range(n)) / sxx
        out.append(ym + slope * ((n - 1 - offset) - xm))      # line through (xm, ym) evaluated at n-1-offset
    return out


# ------------------------------------------------------------------------------------------------------------------------------------------------------------ recursive (state carried bar to bar)
def ema(x, n):
    """Platform rule, proven 2026-12-07 by the self-check probes: empty until n values exist, first value = plain average of the first n values, then the recursion; an empty source value gives
    an empty output on that bar and leaves the state untouched (see pine_ta.ema for what is proven and what is assumed)."""
    alpha = 2.0 / (n + 1.0)
    out = []
    state = NAN
    first = []                               # the values collected before the first output
    for i in range(len(x)):
        if isn(x[i]):
            out.append(NAN)
            continue
        if isn(state):
            first.append(float(x[i]))
            if len(first) == n:
                state = sum(first) / n
                out.append(state)
            else:
                out.append(NAN)
            continue
        state = alpha * x[i] + (1 - alpha) * state
        out.append(state)
    return out


def rma(x, n):
    alpha = 1.0 / n
    out = []
    s = NAN
    for i in range(len(x)):
        prev = s
        if isn(x[i]):
            s = NAN
        elif isn(prev):
            w = _window(x, i, n)
            s = NAN if w is None else sum(w) / n
        else:
            s = alpha * x[i] + (1 - alpha) * prev
        out.append(s)
    return out


def tr(h, l, c, handle_na=False):
    out = []
    for i in range(len(c)):
        pc = back(c, i, 1)
        if isn(pc):
            out.append(h[i] - l[i] if handle_na else NAN)
        else:
            out.append(max(h[i] - l[i], abs(h[i] - pc), abs(l[i] - pc)))
    return out


def atr(h, l, c, n):
    return rma(tr(h, l, c, True), n)


def rsi(x, n):
    ch = change(x)
    u = [NAN if isn(d) else max(d, 0.0) for d in ch]
    d_ = [NAN if isn(d) else max(-d, 0.0) for d in ch]
    ru, rd = rma(u, n), rma(d_, n)
    out = []
    for i in range(len(x)):
        if isn(ru[i]) or isn(rd[i]):
            out.append(NAN)
        elif rd[i] == 0:
            out.append(100.0)
        elif ru[i] == 0:
            out.append(0.0)
        else:
            out.append(100.0 - 100.0 / (1.0 + ru[i] / rd[i]))
    return out


def hma(x, n, half="floor", outer="round"):
    h = n // 2 if half == "floor" else int(math.floor(n / 2.0 + 0.5))
    h = max(h, 1)
    r = int(math.floor(math.sqrt(n) + 0.5)) if outer == "round" else int(math.floor(math.sqrt(n)))
    r = max(r, 1)
    a, b = wma(x, h), wma(x, n)
    return wma([2.0 * a[i] - b[i] for i in range(len(x))], r)


def cum(x):
    out = []
    s = NAN
    for i in range(len(x)):
        if isn(x[i]):
            s = NAN
        else:
            s = (0.0 if isn(s) else s) + x[i]
        out.append(s)
    return out


def mfi(src, vol, n, bar0="literal"):
    ch = change(src)
    up_t, lo_t = [], []
    for i in range(len(src)):
        if bar0 == "skip" and i == 0:
            up_t.append(NAN)
            lo_t.append(NAN)
            continue
        c = ch[i]
        up_t.append(vol[i] * (0.0 if (not isn(c) and c <= 0) else src[i]))
        lo_t.append(vol[i] * (0.0 if (not isn(c) and c >= 0) else src[i]))
    su, sl = msum(up_t, n), msum(lo_t, n)
    out = []
    for i in range(len(src)):
        if isn(su[i]) or isn(sl[i]):
            out.append(NAN)
        elif sl[i] == 0:
            out.append(NAN if su[i] == 0 else 100.0)
        else:
            out.append(100.0 - 100.0 / (1.0 + su[i] / sl[i]))
    return out


def macd(x, fast, slow, signal):
    ml = [a - b for a, b in zip(ema(x, fast), ema(x, slow))]
    sg = ema(ml, signal)
    return ml, sg, [a - b for a, b in zip(ml, sg)]


# ------------------------------------------------------------------------------------------------------------------------------------------------------------ cross, since, pivots
def crossover(a, b):
    out = []
    for i in range(len(a)):
        pa, pb = back(a, i, 1), back(b, i, 1)
        out.append(bool(a[i] > b[i] and pa <= pb))
    return out


def crossunder(a, b):
    out = []
    for i in range(len(a)):
        pa, pb = back(a, i, 1), back(b, i, 1)
        out.append(bool(a[i] < b[i] and pa >= pb))
    return out


def cross(a, b):
    co, cu = crossover(a, b), crossunder(a, b)
    return [p or q for p, q in zip(co, cu)]


def barssince(cond):
    c = _cond(cond)
    out = []
    counter = NAN
    for i in range(len(c)):
        if c[i]:
            counter = 0.0
        elif not isn(counter):
            counter += 1.0
        out.append(counter)
    return out


def _pivot(x, left, right, want_max, ties):
    sl = ties in ("left_strict", "both_strict")
    sr = ties in ("right_strict", "both_strict")
    out = []
    for i in range(len(x)):
        c = i - right
        if c - left < 0:
            out.append(NAN)
            continue
        win = [x[j] for j in range(c - left, c + right + 1)]
        if _nanany(win):
            out.append(NAN)
            continue
        v = x[c]
        ok = True
        for j in range(c - left, c):
            if (x[j] > v if want_max else x[j] < v) or (sl and x[j] == v):
                ok = False
        for j in range(c + 1, c + right + 1):
            if (x[j] > v if want_max else x[j] < v) or (sr and x[j] == v):
                ok = False
        out.append(v if ok else NAN)
    return out


def pivothigh(x, left, right, ties="all"):
    return _pivot(x, left, right, True, ties)


def pivotlow(x, left, right, ties="all"):
    return _pivot(x, left, right, False, ties)


def supertrend(h, l, c, factor, period):
    a = atr(h, l, c, period)
    st, dr, up, lo = [], [], [], []
    for i in range(len(c)):
        src = (h[i] + l[i]) / 2.0
        ub = src + factor * a[i]
        lb = src - factor * a[i]
        prev_lb = 0.0 if (i == 0 or isn(lo[i - 1])) else lo[i - 1]
        prev_ub = 0.0 if (i == 0 or isn(up[i - 1])) else up[i - 1]
        pc = back(c, i, 1)
        lb = lb if (lb > prev_lb or pc < prev_lb) else prev_lb
        ub = ub if (ub < prev_ub or pc > prev_ub) else prev_ub
        prev_st = st[i - 1] if i > 0 else NAN
        if isn(back(a, i, 1)):
            d = 1
        elif prev_st == prev_ub:
            d = -1 if c[i] > ub else 1
        else:
            d = 1 if c[i] < lb else -1
        lo.append(lb)
        up.append(ub)
        dr.append(float(d))
        st.append(lb if d == -1 else ub)
    return st, dr


def heikinashi(o, h, l, c):
    ho, hh, hl, hc = [], [], [], []
    for i in range(len(c)):
        cl = (o[i] + h[i] + l[i] + c[i]) / 4.0
        op = (o[i] + c[i]) / 2.0 if i == 0 else (ho[i - 1] + hc[i - 1]) / 2.0
        ho.append(op)
        hc.append(cl)
        hh.append(max(h[i], op, cl))
        hl.append(min(l[i], op, cl))
    return ho, hh, hl, hc
