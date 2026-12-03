# -*- coding: utf-8 -*-
"""Signal side of search stage 3 (programme v1.6 s3c): ``build(bars, tf, setup)`` and helpers.

Input ``bars``: DataFrame of ONE instrument, columns as produced by ``research.p3_search.harness.load_unit``:
``time`` (epoch s, server time), ``open``, ``high``, ``low``, ``close``, ``tick_volume`` (``p3_atlas.common.PRICE_COLS``).
Rows are in time order; the caller has already trimmed the history (D-034). No outcome is computed here.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_MT5 = str(Path(__file__).resolve().parents[3])
if _MT5 not in sys.path:
    sys.path.insert(0, _MT5)

from sim import features as F  # noqa: E402

from . import _kernels as K  # noqa: E402

SETUPS = ["S%d" % i for i in range(1, 14)]
STEP = {"H1": 3600, "H4": 14400, "D1": 86400}
COLUMNS = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "cancel_level", "cancel_side",
           "natural_target", "A", "trend_ok", "session_ok", "uses_entry_open", "setup"]
EXPIRE = {"S2": 24, "S3": 48, "S6": 24}
LIMIT_SETUPS = {"S2", "S3", "S6"}
H1_ONLY = {"S7", "S8", "S10"}
S10_GROUPS = ("index", "etf_us", "commodity")


def applicable(setup: str, tf: str, group: str) -> bool:
    """Whether the setup is defined for the timeframe and instrument group (programme s3c table)."""
    if setup not in SETUPS:
        raise ValueError("unknown setup %r" % (setup,))
    if setup in ("S7", "S8"):
        return tf == "H1"
    if setup == "S10":
        return tf == "H1" and (group in S10_GROUPS or str(group).startswith("share_"))
    return True


def swings(bars):
    """(swing_high_price, swing_low_price, known_at_index), arrays of length n aligned to ``bars``.

    swing_high_price[j] = high[j] when high[j] is the highest high of bars j-3..j+3 (ties count), else NaN;
    swing_low_price[j] likewise for the lowest low. known_at_index[j] = j + 3 (the swing is known at the close of
    bar j+3; it may be used from the bar after that for a trailing stop). NaN for j < 3 and j > n-4."""
    df = F.bars_to_frame(bars)
    h = df["high"].to_numpy(np.float64)
    l = df["low"].to_numpy(np.float64)
    sh, sl = K.swing_arrays(h, l)
    return sh, sl, np.arange(len(h), dtype=np.int64) + K.SWING_HALF


# ------------------------------------------------------------------------------------------
def _prev_group_extremes(key, h, l):
    """High and low of the previous existing group (day / week) for every bar; NaN in the first group."""
    n = len(key)
    first = np.concatenate(([0], np.nonzero(np.diff(key) != 0)[0] + 1))
    gh = np.maximum.reduceat(h, first)
    gl = np.minimum.reduceat(l, first)
    gid = np.cumsum(np.concatenate(([0], (np.diff(key) != 0).astype(np.int64))))
    pdh = np.where(gid > 0, gh[np.maximum(gid - 1, 0)], np.nan)
    pdl = np.where(gid > 0, gl[np.maximum(gid - 1, 0)], np.nan)
    return pdh, pdl


class _Inputs:
    """Per-instrument arrays shared by all setups (computed once)."""

    def __init__(self, bars, tf):
        df = F.bars_to_frame(bars)
        self.n = len(df)
        self.tf = tf
        self.step = STEP[tf]
        self.t = df["time"].to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (df[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
        v = df["tick_volume"].to_numpy(np.float64) if "tick_volume" in df.columns else np.zeros(self.n)
        self.v = np.nan_to_num(v, nan=0.0)
        self.A = F.atr_wilder(df, 20)
        ser = pd.Series(self.c)
        self.ema20 = ser.ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()
        self.ema50 = ser.ewm(span=50, adjust=False, min_periods=50).mean().to_numpy()
        day = self.t // 86400
        self.day = day
        # S5 period: previous server day; on D1 the previous week (Monday-based server weeks)
        self.pkey = (day + 3) // 7 if tf == "D1" else day
        if self.n:
            self.pdh, self.pdl = _prev_group_extremes(self.pkey, self.h, self.l)
        else:
            self.pdh = self.pdl = np.zeros(0)
        # higher-timeframe trend: the engine's causal htf24 features (last COMPLETED higher bar only)
        if self.n:
            ft = F.compute_features(df, ["htf24_close_vs_ema20_A", "htf24_ema20_slope_A"], step=self.step,
                                    dtype=np.float64)
            vs = ft["htf24_close_vs_ema20_A"].to_numpy()
            sl = ft["htf24_ema20_slope_A"].to_numpy()
        else:
            vs = sl = np.zeros(0)
        self.trend_long = (vs > 0) & (sl > 0)
        self.trend_short = (vs < 0) & (sl < 0)
        nxt = np.empty(self.n, np.int64)
        if self.n:
            nxt[:-1] = self.t[1:]
            nxt[-1] = self.t[-1] + self.step          # last bar: expected next open
        self.t_next = nxt
        self.session_ok_all = ((nxt // 3600) % 24 >= 9) & ((nxt // 3600) % 24 <= 18)

    def mirrored(self):
        """The same instrument seen upside down: o,h,l,c -> -o,-l,-h,-c."""
        m = _Inputs.__new__(_Inputs)
        m.n, m.tf, m.step, m.t, m.v, m.A, m.day, m.pkey = self.n, self.tf, self.step, self.t, self.v, self.A, self.day, self.pkey
        m.o, m.h, m.l, m.c = -self.o, -self.l, -self.h, -self.c
        m.ema20, m.ema50 = -self.ema20, -self.ema50
        m.pdh, m.pdl = -self.pdl, -self.pdh
        m.trend_long, m.trend_short = self.trend_short, self.trend_long
        m.t_next, m.session_ok_all = self.t_next, self.session_ok_all
        return m


_CACHE = {}


def _inputs_cached(bars, tf):
    """One-slot cache so that the 13 setups of one instrument share the arrays (keyed by a digest of the bars)."""
    df = F.bars_to_frame(bars)
    hsh = hashlib.blake2b(digest_size=16)
    hsh.update(tf.encode())
    for k in ("time", "open", "high", "low", "close", "tick_volume"):
        if k in df.columns:
            hsh.update(np.ascontiguousarray(df[k].to_numpy()).tobytes())
    key = hsh.digest()
    if _CACHE.get("key") != key:
        _CACHE["key"] = key
        _CACHE["x"] = _Inputs(df, tf)
    return _CACHE["x"]


def _long_kernel(setup, x: _Inputs):
    """Long-direction signals of ``setup`` on the arrays of ``x`` -> (flag, entry, stop, cancel, target)."""
    if setup == "S1":
        return K.k_s1(x.h, x.l, x.c, x.A, x.ema50)
    if setup == "S2":
        return K.k_s2(x.o, x.h, x.l, x.c, x.A)
    if setup == "S3":
        shp, _ = K.swing_arrays(x.h, x.l)
        return K.k_s3(x.o, x.h, x.l, x.c, x.A, shp)
    if setup == "S4":
        _, slp = K.swing_arrays(x.h, x.l)
        return K.k_s4(x.l, x.c, x.A, slp)
    if setup == "S5":
        return K.k_s5(x.l, x.c, x.A, x.pdl, x.pkey)
    if setup == "S6":
        _, slp = K.swing_arrays(x.h, x.l)
        f4 = K.k_s4(x.l, x.c, x.A, slp)[0]
        f5 = K.k_s5(x.l, x.c, x.A, x.pdl, x.pkey)[0]
        return K.k_s6(x.o, x.h, x.l, x.c, x.A, f4 | f5)
    if setup == "S7":
        return K.k_s7(x.h, x.l, x.c, x.v, x.A, x.day)
    if setup == "S8":
        return K.k_s8(x.h, x.l, x.c, x.v, x.A, x.day)
    if setup == "S9":
        return K.k_s9(x.h, x.l, x.c, x.v, x.A)
    if setup == "S10":
        return K.k_s10(x.o, x.c, x.A, x.t)
    if setup == "S11":
        shp, slp = K.swing_arrays(x.h, x.l)
        return K.k_s11(x.h, x.l, x.c, x.A, shp, slp)
    if setup == "S12":
        shp, slp = K.swing_arrays(x.h, x.l)
        return K.k_s12(x.l, x.c, x.A, shp, slp)
    if setup == "S13":
        return K.k_s13(x.o, x.l, x.c, x.A, x.ema20, x.ema50, x.trend_long)
    raise ValueError("unknown setup %r" % (setup,))


def _empty():
    d = {"i_sig": np.zeros(0, np.int64), "side": np.zeros(0, np.int8), "entry_type": np.zeros(0, object),
         "entry_price": np.zeros(0), "stop_price": np.zeros(0), "expire_bars": np.zeros(0, np.int64),
         "cancel_level": np.zeros(0), "cancel_side": np.zeros(0, np.int8), "natural_target": np.zeros(0),
         "A": np.zeros(0), "trend_ok": np.zeros(0, bool), "session_ok": np.zeros(0, bool),
         "uses_entry_open": np.zeros(0, bool), "setup": np.zeros(0, object)}
    return pd.DataFrame(d, columns=COLUMNS)


def build(bars: pd.DataFrame, tf: str, setup: str) -> pd.DataFrame:
    """Signals of one setup on one instrument. See the package README for the exact rules and the column meanings.

    Raises ValueError for an unknown setup/timeframe and for S7, S8, S10 on a timeframe other than H1 (check
    ``applicable`` first)."""
    if setup not in SETUPS:
        raise ValueError("unknown setup %r" % (setup,))
    if tf not in STEP:
        raise ValueError("unknown timeframe %r" % (tf,))
    if setup in H1_ONLY and tf != "H1":
        raise ValueError("%s is defined on H1 only" % setup)
    if len(bars) == 0:
        return _empty()
    x = _inputs_cached(bars, tf)
    parts = []
    for side, xs in ((1, x), (-1, x.mirrored())):
        flag, entry, stop, cancel, target = _long_kernel(setup, xs)
        idx = np.nonzero(flag)[0]
        if len(idx) == 0:
            continue
        sg = float(side)
        limit = setup in LIMIT_SETUPS
        n_ = len(idx)
        part = {
            "i_sig": idx.astype(np.int64),
            "side": np.full(n_, side, np.int8),
            "entry_type": np.full(n_, "limit" if limit else "market", dtype=object),
            "entry_price": sg * entry[idx] if limit else np.full(n_, np.nan),
            "stop_price": sg * stop[idx],
            "expire_bars": np.full(n_, EXPIRE.get(setup, 0), np.int64),
            "cancel_level": sg * cancel[idx] if limit else np.full(n_, np.nan),
            "cancel_side": np.full(n_, -side if limit else 0, np.int8),
            "natural_target": sg * target[idx],
            "A": x.A[idx],
            "trend_ok": (x.trend_long if side == 1 else x.trend_short)[idx],
            "session_ok": (x.session_ok_all[idx] if tf == "H1" else np.ones(n_, bool)),
            "uses_entry_open": np.full(n_, setup == "S10", bool),
            "setup": np.full(n_, setup, dtype=object)}
        parts.append(pd.DataFrame(part, columns=COLUMNS))
    if not parts:
        return _empty()
    out = pd.concat(parts, ignore_index=True)
    out = out.sort_values(["i_sig", "side"], ascending=[True, False], kind="stable").reset_index(drop=True)
    out["side"] = out["side"].astype(np.int8)
    out["cancel_side"] = out["cancel_side"].astype(np.int8)
    return out
