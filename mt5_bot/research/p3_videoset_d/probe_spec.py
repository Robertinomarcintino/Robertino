# -*- coding: utf-8 -*-
"""Single list of the platform probes: key, Pine v5 expression, and the python recomputation (with candidate readings where the start-up rule is ASSUMED).

`gen_probes.py` turns this list into the Pine files `probe_builtins_*.pine`; `probe_check.py` reads the same list to recompute every plotted key from the series the probe itself plots
(bi = bar_index, tm = time in ms, o, h, l, c, v). Add a probe here, regenerate, and both sides stay in step.

The parameter values are those found by scanning the 22 sources in /home/user/owner_private/indicators/videos (lengths 5/7/10/14/22/50/200 for atr, 2..250 for ema, ...). Third-party text is not copied.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

# Pine lines placed before the plots (derived series). Python twins are built in `derived()`.
PREAMBLE = """float gapc = bar_index % 50 == 10 ? na : close
int pp = bar_index % 12
float tiev = (pp == 2 or pp == 3 or pp == 7 or pp == 8 or pp == 9) ? 1.0 : 0.0
float ema21v = ta.ema(close, 21)
float rsi14v = ta.rsi(close, 14)
float chgv = ta.change(close)"""


def derived(S: dict) -> dict:
    """Python twins of the PREAMBLE series (computed from the plotted bar_index / ohlcv)."""
    bi = S["bi"]
    D = dict(S)
    gap = S["c"].copy()
    gap[(bi.astype(np.int64) % 50) == 10] = np.nan
    D["gapc"] = gap
    pp = bi.astype(np.int64) % 12
    D["tiev"] = np.isin(pp, [2, 3, 7, 8, 9]).astype(float)
    D["ema21v"] = T.ema(S["c"], 21)
    D["rsi14v"] = T.rsi(S["c"], 14)
    D["chgv"] = T.change(S["c"])
    D["pp"] = pp
    return D


PROBES: list = []
_FILE = {"n": 1}


def P(key, pine, fn, variants=None, kind="float", file=None):
    """pine: expression (bool expressions are written as `(...) ? 1 : 0` by the caller). fn(D) -> array. variants: {name: fn} readings to compare when the rule is ASSUMED."""
    PROBES.append({"key": key, "pine": pine, "fn": fn, "variants": variants or {}, "file": file or _FILE["n"]})


def _b(x):
    return np.asarray(x, dtype=float)


def _sma_last_n(x, n, on_gap):
    """Candidate reading: mean of the last n NON-EMPTY values (empty values are passed over). on_gap: 'na' = empty output on a bar whose own value is empty, 'hold' = output there as well."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    buf = []
    for i in range(len(x)):
        v = x[i]
        if v == v:
            buf.append(v)
            if len(buf) > n:
                buf.pop(0)
        if len(buf) == n and (v == v or on_gap == "hold"):
            s = 0.0
            for b in buf:
                s += b
            out[i] = s / n
    return out


def _sma_window(x, n, div):
    """Candidate reading: the window is the last n BARS; empty values inside are left out of the sum. div: 'count' = divide by the number of values present, 'n' = divide by n."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        ok = w[~np.isnan(w)]
        if len(ok):
            out[i] = ok.sum() / (len(ok) if div == "count" else n)
    return out


def _rma_gap(x, n, mode):
    """Candidate readings of the smoothed average over empty values. 'hold': empty output on the gap bar, the state continues (the rule proven for the EMA). 'reseed': empty output on the gap
    bar and the next value is the plain mean of the last n non-empty values, from where the recursion goes on."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    a = 1.0 / n
    prev = np.nan
    buf = []
    for i in range(len(x)):
        v = x[i]
        if v != v:
            if mode == "reseed":
                prev = np.nan
            continue
        buf.append(v)
        if len(buf) > n:
            buf.pop(0)
        if prev != prev:
            if len(buf) == n:
                s = 0.0
                for b in buf:
                    s += b
                prev = s / n
                out[i] = prev
            continue
        prev = a * v + (1.0 - a) * prev
        out[i] = prev
    return out


_SMA_GAP = {"window=na": lambda D: T.sma(D["gapc"], 10), "last_n,gap=na": lambda D: _sma_last_n(D["gapc"], 10, "na"), "last_n,gap=hold": lambda D: _sma_last_n(D["gapc"], 10, "hold"),
            "window/count": lambda D: _sma_window(D["gapc"], 10, "count"), "window/n": lambda D: _sma_window(D["gapc"], 10, "n")}
_RMA_GAP = {"restart": lambda D: T.rma(D["gapc"], 10), "hold": lambda D: _rma_gap(D["gapc"], 10, "hold"), "reseed": lambda D: _rma_gap(D["gapc"], 10, "reseed")}


# ====================================================================================================================================================== file 1: moving averages, true range, rsi
_FILE["n"] = 1
P("tr0", "ta.tr", lambda D: T.tr(D["h"], D["l"], D["c"], False))
P("tr1", "ta.tr(true)", lambda D: T.tr(D["h"], D["l"], D["c"], True))
for n in (5, 7, 10, 14, 22, 50, 200):
    P("atr%d" % n, "ta.atr(%d)" % n, (lambda n: lambda D: T.atr(D["h"], D["l"], D["c"], n))(n))
for n in (2, 15, 21, 34, 38, 55, 62, 120, 200, 250):
    P("ema%d" % n, "ta.ema(close, %d)" % n, (lambda n: lambda D: T.ema(D["c"], n))(n))
P("ema2x20", "ta.ema(ta.ema(close, 20), 20)", lambda D: T.ema(T.ema(D["c"], 20), 20))
P("ema_gap10", "ta.ema(gapc, 10)", lambda D: T.ema(D["gapc"], 10))          # settled on the platform 2026-12-07: seed = plain average, an empty value pauses the state (see pine_ta.ema)
P("sma_c20", "ta.sma(close, 20)", lambda D: T.sma(D["c"], 20))
P("sma_c50", "ta.sma(close, 50)", lambda D: T.sma(D["c"], 50))
for n in (5, 15, 20, 50):
    P("sma_v%d" % n, "ta.sma(volume, %d)" % n, (lambda n: lambda D: T.sma(D["v"], n))(n))
for n in (10, 14, 50):
    P("smatr%d" % n, "ta.sma(ta.tr, %d)" % n, (lambda n: lambda D: T.sma(T.tr(D["h"], D["l"], D["c"], False), n))(n))
P("sma_gap10", "ta.sma(gapc, 10)", lambda D: T.sma(D["gapc"], 10), variants=_SMA_GAP)
for n in (10, 21, 55):
    P("wma_c%d" % n, "ta.wma(close, %d)" % n, (lambda n: lambda D: T.wma(D["c"], n))(n))
for n in (14, 21, 55):
    P("hma_c%d" % n, "ta.hma(close, %d)" % n, (lambda n: lambda D: T.hma(D["c"], n, "floor", "round"))(n),
      variants={"sqrt=round": (lambda n: lambda D: T.hma(D["c"], n, "floor", "round"))(n), "sqrt=floor": (lambda n: lambda D: T.hma(D["c"], n, "floor", "floor"))(n)})   # half length: settled (floor)
for n in (20, 50):
    P("vwma_c%d" % n, "ta.vwma(close, %d)" % n, (lambda n: lambda D: T.vwma(D["c"], D["v"], n))(n))
for n in (14, 20, 50):
    P("rma_c%d" % n, "ta.rma(close, %d)" % n, (lambda n: lambda D: T.rma(D["c"], n))(n))
P("rma_gap10", "ta.rma(gapc, 10)", lambda D: T.rma(D["gapc"], 10), variants=_RMA_GAP)
P("rma_tr14", "ta.rma(ta.tr, 14)", lambda D: T.rma(T.tr(D["h"], D["l"], D["c"], False), 14))
for n in (12, 13, 14, 20):
    P("rsi%d" % n, "ta.rsi(close, %d)" % n, (lambda n: lambda D: T.rsi(D["c"], n))(n))

# ====================================================================================================================================================== file 2: windows, pivots, crosses, supertrend, macd
_FILE["n"] = 2
for n in (20, 50):
    P("stdev_c%d" % n, "ta.stdev(close, %d)" % n, (lambda n: lambda D: T.stdev(D["c"], n))(n))
P("stdev_ch30", "ta.stdev(close - close[1], 30)", lambda D: T.stdev(D["c"] - T.shift(D["c"], 1), 30))
P("stdev_c1_20", "ta.stdev(close[1], 20)", lambda D: T.stdev(T.shift(D["c"], 1), 20))
P("chg1", "ta.change(close)", lambda D: T.change(D["c"]))
P("chg3", "ta.change(close, 3)", lambda D: T.change(D["c"], 3))
for n in (10, 50, 100):
    P("hi_h%d" % n, "ta.highest(%d)" % n, (lambda n: lambda D: T.highest(D["h"], n))(n))
    P("lo_l%d" % n, "ta.lowest(%d)" % n, (lambda n: lambda D: T.lowest(D["l"], n))(n))
for n in (22, 63):
    P("hi_c%d" % n, "ta.highest(close, %d)" % n, (lambda n: lambda D: T.highest(D["c"], n))(n))
P("lo_c22", "ta.lowest(close, 22)", lambda D: T.lowest(D["c"], 22))
_both = lambda f: {"skipna=False": (lambda D: f(D, False)), "skipna=True": (lambda D: f(D, True))}          # noqa: E731
P("hi_gap10", "ta.highest(gapc, 10)", lambda D: T.highest(D["gapc"], 10, False), variants=_both(lambda D, s: T.highest(D["gapc"], 10, s)))
P("lo_gap10", "ta.lowest(gapc, 10)", lambda D: T.lowest(D["gapc"], 10, False), variants=_both(lambda D, s: T.lowest(D["gapc"], 10, s)))
P("hi_rsi12", "ta.highest(rsi14v, 12)", lambda D: T.highest(D["rsi14v"], 12, False), variants=_both(lambda D, s: T.highest(D["rsi14v"], 12, s)))
P("lo_rsi12", "ta.lowest(rsi14v, 12)", lambda D: T.lowest(D["rsi14v"], 12, False), variants=_both(lambda D, s: T.lowest(D["rsi14v"], 12, s)))
P("hi_atr100", "ta.highest(ta.atr(10), 100)", lambda D: T.highest(T.atr(D["h"], D["l"], D["c"], 10), 100))
P("lo_atr100", "ta.lowest(ta.atr(10), 100)", lambda D: T.lowest(T.atr(D["h"], D["l"], D["c"], 10), 100))
for n, off in ((20, 0), (20, 1), (2, 0), (2, 1)):
    P("lr_c%d_%d" % (n, off), "ta.linreg(close, %d, %d)" % (n, off), (lambda n, off: lambda D: T.linreg(D["c"], n, off))(n, off))
for n in ((2, 2), (5, 5), (14, 14)):
    a, b = n
    P("ph%d%d" % n, "ta.pivothigh(high, %d, %d)" % n, (lambda a, b: lambda D: T.pivothigh(D["h"], a, b))(a, b))
    P("pl%d%d" % n, "ta.pivotlow(low, %d, %d)" % n, (lambda a, b: lambda D: T.pivotlow(D["l"], a, b))(a, b))
_ties = lambda fn, s: {"ties=" + t: (lambda t: lambda D: fn(D[s], 2, 2, t))(t) for t in ("all", "left_strict", "right_strict", "both_strict")}   # noqa: E731
P("ph_tie", "ta.pivothigh(tiev, 2, 2)", lambda D: T.pivothigh(D["tiev"], 2, 2), variants=_ties(T.pivothigh, "tiev"))
P("pl_tie", "ta.pivotlow(tiev, 2, 2)", lambda D: T.pivotlow(D["tiev"], 2, 2), variants=_ties(T.pivotlow, "tiev"))
P("co_ema21", "ta.crossover(close, ema21v) ? 1 : 0", lambda D: _b(T.crossover(D["c"], D["ema21v"])))
P("cu_ema21", "ta.crossunder(close, ema21v) ? 1 : 0", lambda D: _b(T.crossunder(D["c"], D["ema21v"])))
P("cx_ema21", "ta.cross(close, ema21v) ? 1 : 0", lambda D: _b(T.cross(D["c"], D["ema21v"])))
P("bs_co", "ta.barssince(ta.crossover(close, ema21v))", lambda D: T.barssince(T.crossover(D["c"], D["ema21v"])))
P("bs_cu", "ta.barssince(ta.crossunder(close, ema21v))", lambda D: T.barssince(T.crossunder(D["c"], D["ema21v"])))
P("bs_co_1", "ta.barssince(ta.crossover(close, ema21v)[1])", lambda D: T.barssince(T.shift(T.crossover(D["c"], D["ema21v"]), 1, False)))


def _st(D, f, which, w="literal"):
    return T.supertrend(D["h"], D["l"], D["c"], f, 10, w)[which]


def _stv(f, which):
    return {"warmup=literal": lambda D: _st(D, f, which, "literal"), "warmup=na": lambda D: _st(D, f, which, "na")}


P("st21", "supt21_v", lambda D: _st(D, 2.0, 0), variants=_stv(2.0, 0))
P("d21", "supt21_d", lambda D: _st(D, 2.0, 1), variants=_stv(2.0, 1))
P("st31", "supt31_v", lambda D: _st(D, 3.0, 0), variants=_stv(3.0, 0))
P("d31", "supt31_d", lambda D: _st(D, 3.0, 1), variants=_stv(3.0, 1))
P("macd_l", "macd_line", lambda D: T.macd(D["c"], 12, 26, 9)[0])
P("macd_s", "macd_sig", lambda D: T.macd(D["c"], 12, 26, 9)[1])
P("macd_h", "macd_hist", lambda D: T.macd(D["c"], 12, 26, 9)[2])

# ====================================================================================================================================================== file 3: sums, mfi, cum, math edges
_FILE["n"] = 3
P("mfi14", "ta.mfi(hlc3, 14)", lambda D: T.mfi(T.hlc3(D["h"], D["l"], D["c"]), D["v"], 14, "literal"),
  variants={"bar0=literal": lambda D: T.mfi(T.hlc3(D["h"], D["l"], D["c"]), D["v"], 14, "literal"), "bar0=skip": lambda D: T.mfi(T.hlc3(D["h"], D["l"], D["c"]), D["v"], 14, "skip")})
P("sum_c9", "math.sum(close, 9)", lambda D: T.msum(D["c"], 9))
P("sum_absch10", "math.sum(math.abs(ta.change(close)), 10)", lambda D: T.msum(T.math_abs(T.change(D["c"])), 10))
P("sum_v3", "math.sum(volume, 3)", lambda D: T.msum(D["v"], 3))
P("sum_tr14", "math.sum(ta.tr, 14)", lambda D: T.msum(T.tr(D["h"], D["l"], D["c"], False), 14))
P("cum_v", "ta.cum(volume)", lambda D: T.cum(D["v"]))
P("cum_chg", "ta.cum(ta.change(close))", lambda D: T.cum(T.change(D["c"])))
P("m_round", "math.round(bar_index % 8 * 0.5 - 2.0)", lambda D: T.math_round((D["bi"].astype(np.int64) % 8) * 0.5 - 2.0))
P("m_sqrtneg", "math.sqrt(-close)", lambda D: T.math_sqrt(-D["c"]))
P("m_logneg", "math.log(-close)", lambda D: T.math_log(-D["c"]))
P("m_log0", "math.log(close * 0)", lambda D: T.math_log(D["c"] * 0.0), variants={"-inf": lambda D: np.full(len(D["c"]), -np.inf), "nan": lambda D: np.full(len(D["c"]), np.nan)})
P("m_pow_neg", "math.pow(-close, 0.5)", lambda D: T.math_pow(-D["c"], 0.5))
P("m_div0", "close / (close * 0)", lambda D: T.div(D["c"], D["c"] * 0.0), variants={"nan": lambda D: T.div(D["c"], D["c"] * 0.0), "inf": lambda D: np.full(len(D["c"]), np.inf)})
P("m_div00", "(close * 0) / (close * 0)", lambda D: T.div(D["c"] * 0.0, D["c"] * 0.0))
P("m_max_na", "math.max(close, chgv)", lambda D: T.math_max(D["c"], D["chgv"]))
P("m_min_na", "math.min(close, chgv)", lambda D: T.math_min(D["c"], D["chgv"]))
P("m_avg_na", "math.avg(close, chgv)", lambda D: T.math_avg(D["c"], D["chgv"]))
P("m_sin", "math.sin(bar_index)", lambda D: T.math_sin(D["bi"]))
P("m_exp", "math.exp(close * 0.0001)", lambda D: T.math_exp(D["c"] * 0.0001))
P("m_log10", "math.log10(close)", lambda D: T.math_log10(D["c"]))
P("m_nz", "nz(chgv)", lambda D: T.nz(D["chgv"]))
P("h_c3", "close[3]", lambda D: T.shift(D["c"], 3))

PINE_EXTRA = {
    # derived Pine lines needed by some expressions (placed after PREAMBLE in the file that uses them)
    "supt": """[supt21_v, supt21_d] = ta.supertrend(2, 10)
[supt31_v, supt31_d] = ta.supertrend(3, 10)""",
    "macd": """[macd_line, macd_sig, macd_hist] = ta.macd(close, 12, 26, 9)""",
}
NEEDS = {"supt21_v": "supt", "supt31_v": "supt", "macd_line": "macd"}

# Heikin-Ashi probe (separate file: security + ticker.heikinashi may not compile everywhere)
HA_PINE = {
    "ha_o": "request.security(ticker.heikinashi(syminfo.tickerid), timeframe.period, open)",
    "ha_h": "request.security(ticker.heikinashi(syminfo.tickerid), timeframe.period, high)",
    "ha_l": "request.security(ticker.heikinashi(syminfo.tickerid), timeframe.period, low)",
    "ha_c": "request.security(ticker.heikinashi(syminfo.tickerid), timeframe.period, close)",
}
HA_PY = {
    "ha_o": lambda D: T.heikinashi(D["o"], D["h"], D["l"], D["c"])[0],
    "ha_h": lambda D: T.heikinashi(D["o"], D["h"], D["l"], D["c"])[1],
    "ha_l": lambda D: T.heikinashi(D["o"], D["h"], D["l"], D["c"])[2],
    "ha_c": lambda D: T.heikinashi(D["o"], D["h"], D["l"], D["c"])[3],
}
for _k in HA_PINE:
    PROBES.append({"key": _k, "pine": HA_PINE[_k], "fn": HA_PY[_k], "variants": {}, "file": 4})

BASE = [("bi", "bar_index"), ("tm", "time"), ("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume")]
