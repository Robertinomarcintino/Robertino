# -*- coding: utf-8 -*-
"""Signal side of stage 3f (programme v1.9 s3f): ``build(bars, tf, setup)`` for I1..I16.

Same interface and columns as ``research.p3_setups.signals`` plus two columns for the simulator: ``sdist_a`` (fixed stop distance
in A measured from the ACTUAL fill; NaN = structural ``stop_price``) and ``oco`` (1 = the row belongs to a one-cancels-other
pair with the other-side row of the same bar). entry_type is "market" or "stop". No outcome is computed here.
Indicators: RSI Wilder (ewm alpha 1/N, adjust=False, seeded with the first change, as the engine's ATR); MACD = EMA12 - EMA26,
signal = EMA9 of it, histogram = MACD - signal (EMA = ewm span, adjust=False, min_periods = span); Bollinger = SMA20 +/- 2 population
standard deviations of the last 20 closes. See findings.md for the numbered decisions.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_MT5 = str(Path(__file__).resolve().parents[2])
if _MT5 not in sys.path:
    sys.path.insert(0, _MT5)

from research.p3_setups.signals import api as SA  # noqa: E402
from research.p3_setups.signals import _kernels as K0  # noqa: E402

from . import _kernels as K  # noqa: E402

SETUPS = ["I%d" % i for i in range(1, 17)]
NAMES = {"I1": "RSI oversold turn", "I2": "RSI divergence", "I3": "RSI(2) pullback in an up-trend", "I4": "MACD signal cross",
         "I5": "MACD zero cross", "I6": "MACD divergence", "I7": "Bollinger re-entry", "I8": "Bollinger squeeze breakout",
         "I9": "Turtle 20", "I10": "Turtle 55", "I11": "Engulfing", "I12": "Pin bar", "I13": "Inside-bar break",
         "I14": "Double bottom", "I15": "Inverse head and shoulders", "I16": "Flag"}
GROUP = {"I1": "RSI", "I2": "RSI", "I3": "RSI", "I4": "MACD", "I5": "MACD", "I6": "MACD", "I7": "Bollinger", "I8": "Bollinger",
         "I9": "Turtle", "I10": "Turtle", "I11": "Candle", "I12": "Candle", "I13": "Candle", "I14": "Chart", "I15": "Chart",
         "I16": "Chart"}
STOP_SETUPS = {"I9", "I10", "I13"}
EXPIRE = {"I9": 1, "I10": 1, "I13": 3}
SDIST_A = {"I9": 2.0, "I10": 2.0}
TURTLE_N = {"I9": 20, "I10": 55}
EC_K = {"I9": 10, "I10": 20}
NATURAL_EN = {"I3", "I7"}
NATURAL_EM = {"I14", "I15"}
COLUMNS = SA.COLUMNS + ["sdist_a", "oco"]
STEP = SA.STEP


def applicable(setup: str, tf: str, group: str) -> bool:
    if setup not in SETUPS:
        raise ValueError("unknown setup %r" % (setup,))
    return True


# ------------------------------------------------------------------------------------------ indicators
def rsi_wilder(c: np.ndarray, n: int) -> np.ndarray:
    """RSI(n), Wilder smoothing: ewm(alpha=1/n, adjust=False, min_periods=n) of gains and losses (first change seeds), NaN
    before bar n. avg loss = 0 and avg gain > 0 -> 100; both 0 -> 50."""
    d = np.diff(c, prepend=np.nan)
    g = np.where(d > 0, d, 0.0)
    ls = np.where(d < 0, -d, 0.0)
    g[0] = np.nan
    ls[0] = np.nan
    ag = pd.Series(g).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy()
    al = pd.Series(ls).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        r = 100.0 - 100.0 / (1.0 + ag / al)
    r = np.where(al > 0, r, np.where(ag > 0, 100.0, 50.0))
    return np.where(np.isfinite(ag) & np.isfinite(al), r, np.nan)


def _ema(x: np.ndarray, span: int) -> np.ndarray:
    return pd.Series(x).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()


class _Ind:
    """Indicator arrays of one (possibly mirrored) series."""

    def __init__(self, c, wr_sq=None):
        s = pd.Series(c)
        self.rsi14 = rsi_wilder(c, 14)
        self.rsi2 = rsi_wilder(c, 2)
        self.sma5 = s.rolling(5).mean().to_numpy()
        self.sma20 = s.rolling(20).mean().to_numpy()
        self.sma200 = s.rolling(200).mean().to_numpy()
        sd = s.rolling(20).std(ddof=0).to_numpy()
        self.lower = self.sma20 - 2.0 * sd
        self.upper = self.sma20 + 2.0 * sd
        m = _ema(c, 12) - _ema(c, 26)
        sig = np.full(len(c), np.nan)
        ok = np.isfinite(m)
        if ok.any():
            f = int(np.nonzero(ok)[0][0])
            sig[f:] = _ema(m[f:], 9)
        self.macd, self.sig = m, sig
        self.hist = m - sig
        if wr_sq is None:     # squeeze flag: band width / |SMA20| is the lowest of the last 120 bars (ties count)
            with np.errstate(divide="ignore", invalid="ignore"):
                wr = 4.0 * sd / np.abs(self.sma20)
            rm = pd.Series(wr).rolling(120, min_periods=120).min().to_numpy()
            wr_sq = np.isfinite(rm) & (wr <= rm)
        self.sq = wr_sq


class _Ext:
    """Base inputs of the stage-3 library (A, trend, session, swings) + indicators, for the long view and the mirrored view."""

    def __init__(self, x: SA._Inputs):
        self.x = x
        self.long = _Ind(x.c)
        self.mir = _Ind(-x.c, wr_sq=self.long.sq)       # the squeeze flag is a property of the instrument, shared by both sides
        self.xm = x.mirrored()
        self.ec = {}
        for st, k in EC_K.items():
            self.ec[st] = (pd.Series(x.l).rolling(k, min_periods=k).min().to_numpy(),
                           pd.Series(x.h).rolling(k, min_periods=k).max().to_numpy())


_CACHE = {}


def _ext(bars, tf) -> _Ext:
    x = SA._inputs_cached(bars, tf)
    key = SA._CACHE["key"]
    if _CACHE.get("key") != key:
        _CACHE["key"] = key
        _CACHE["e"] = _Ext(x)
    return _CACHE["e"]


def channel_arrays(bars, tf, setup):
    """(lowest low of the previous k bars, highest high of the previous k bars) at the close of every bar, k = EC_K[setup]."""
    return _ext(bars, tf).ec[setup]


def _long_kernel(setup, xs, ind: _Ind):
    h, l, c, o, A = xs.h, xs.l, xs.c, xs.o, xs.A
    if setup == "I1":
        return K.k_i1(l, A, ind.rsi14)
    if setup == "I2":
        _, slp = K0.swing_arrays(h, l)
        return K.k_div(l, A, ind.rsi14, slp, 0)
    if setup == "I3":
        return K.k_i3(l, c, A, ind.rsi2, ind.sma200, ind.sma5)
    if setup == "I4":
        return K.k_i4(l, A, ind.macd, ind.sig)
    if setup == "I5":
        return K.k_i5(l, A, ind.macd)
    if setup == "I6":
        _, slp = K0.swing_arrays(h, l)
        return K.k_div(l, A, ind.hist, slp, 1)
    if setup == "I7":
        return K.k_i7(l, c, A, ind.lower, ind.sma20)
    if setup == "I8":
        return K.k_i8(c, A, ind.upper, ind.sma20, ind.sq)
    if setup in TURTLE_N:
        return K.k_turtle(h, A, TURTLE_N[setup])
    if setup == "I11":
        return K.k_i11(o, l, c, A)
    if setup == "I12":
        return K.k_i12(o, h, l, c, A)
    if setup == "I13":
        return K.k_i13(h, l, A)
    if setup == "I14":
        _, slp = K0.swing_arrays(h, l)
        return K.k_i14(h, l, c, A, slp)
    if setup == "I15":
        _, slp = K0.swing_arrays(h, l)
        return K.k_i15(h, l, c, A, slp)
    if setup == "I16":
        return K.k_i16(h, l, c, A)
    raise ValueError("unknown setup %r" % (setup,))


def _empty():
    d = {"i_sig": np.zeros(0, np.int64), "side": np.zeros(0, np.int8), "entry_type": np.zeros(0, object),
         "entry_price": np.zeros(0), "stop_price": np.zeros(0), "expire_bars": np.zeros(0, np.int64),
         "cancel_level": np.zeros(0), "cancel_side": np.zeros(0, np.int8), "natural_target": np.zeros(0),
         "A": np.zeros(0), "trend_ok": np.zeros(0, bool), "session_ok": np.zeros(0, bool),
         "uses_entry_open": np.zeros(0, bool), "setup": np.zeros(0, object), "sdist_a": np.zeros(0), "oco": np.zeros(0, np.int64)}
    return pd.DataFrame(d, columns=COLUMNS)


def build(bars: pd.DataFrame, tf: str, setup: str) -> pd.DataFrame:
    """Signals of one family on one instrument (see module doc). Sorted by i_sig, long before short on the same bar."""
    if setup not in SETUPS:
        raise ValueError("unknown setup %r" % (setup,))
    if tf not in STEP:
        raise ValueError("unknown timeframe %r" % (tf,))
    if len(bars) == 0:
        return _empty()
    e = _ext(bars, tf)
    x = e.x
    parts = []
    for side, xs, ind in ((1, x, e.long), (-1, e.xm, e.mir)):
        flag, entry, stop, target = _long_kernel(setup, xs, ind)
        idx = np.nonzero(flag)[0]
        if len(idx) == 0:
            continue
        sg = float(side)
        n_ = len(idx)
        stp = setup in STOP_SETUPS
        part = {
            "i_sig": idx.astype(np.int64), "side": np.full(n_, side, np.int8),
            "entry_type": np.full(n_, "stop" if stp else "market", dtype=object),
            "entry_price": sg * entry[idx] if stp else np.full(n_, np.nan),
            "stop_price": sg * stop[idx], "expire_bars": np.full(n_, EXPIRE.get(setup, 0), np.int64),
            "cancel_level": np.full(n_, np.nan), "cancel_side": np.zeros(n_, np.int8),
            "natural_target": sg * target[idx], "A": x.A[idx],
            "trend_ok": (x.trend_long if side == 1 else x.trend_short)[idx],
            "session_ok": (x.session_ok_all[idx] if tf == "H1" else np.ones(n_, bool)),
            "uses_entry_open": np.zeros(n_, bool), "setup": np.full(n_, setup, dtype=object),
            "sdist_a": np.full(n_, SDIST_A.get(setup, np.nan)), "oco": np.full(n_, 1 if stp else 0, np.int64)}
        parts.append(pd.DataFrame(part, columns=COLUMNS))
    if not parts:
        return _empty()
    out = pd.concat(parts, ignore_index=True)
    out = out.sort_values(["i_sig", "side"], ascending=[True, False], kind="stable").reset_index(drop=True)
    out["side"] = out["side"].astype(np.int8)
    out["cancel_side"] = out["cancel_side"].astype(np.int8)
    out["oco"] = out["oco"].astype(np.int64)
    return out
