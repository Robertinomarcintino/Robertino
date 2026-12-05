# -*- coding: utf-8 -*-
"""Signals of V1..V4 (addendum 17) from bar arrays: pure functions, no data access. See defs.READINGS for the readings that had to be chosen.

build(v, o, h, l, c, A) returns the dict the kernel takes: sig_i (signal bar, ascending), side, A (of the signal bar), ent_px (V1: buy-stop price), sdist (stop distance in A from the fill, NaN =
absolute stop_px), stop_px, maxb (bars limit), etype, xmode and the per-bar arrays xl / xs (exit signals at the close of the bar) and ecl (V1 channel trail)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import defs as D


def ema(c: np.ndarray, span: int) -> np.ndarray:
    return pd.Series(np.asarray(c, float)).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()


def prev_max(x: np.ndarray, k: int) -> np.ndarray:
    """Highest of the k bars before each bar (bars i-k..i-1); NaN for the first k bars."""
    return pd.Series(np.asarray(x, float)).rolling(k, min_periods=k).max().shift(1).to_numpy()


def prev_min(x: np.ndarray, k: int) -> np.ndarray:
    return pd.Series(np.asarray(x, float)).rolling(k, min_periods=k).min().shift(1).to_numpy()


def _pack(sig_i, side, A, v, **kw) -> dict:
    sig_i = np.asarray(sig_i, np.int64)
    m = len(sig_i)
    out = {"sig_i": sig_i, "side": np.asarray(side, np.int64), "A": A[sig_i] if m else np.zeros(0), "ent_px": np.full(m, np.nan), "sdist": np.full(m, np.nan), "stop_px": np.full(m, np.nan),
           "maxb": np.full(m, D.DEFS[v]["max_bars"], np.int64), "etype": D.ET_MARKET, "xmode": D.XM_NONE}
    out.update(kw)
    return out


def _merge(il, is_):
    i = np.concatenate([il, is_]).astype(np.int64)
    side = np.concatenate([np.ones(len(il), np.int64), -np.ones(len(is_), np.int64)])
    order = np.argsort(i, kind="stable")
    return i[order], side[order]


def build(v: str, o, h, l, c, A) -> dict:
    o, h, l, c, A = (np.asarray(x, np.float64) for x in (o, h, l, c, A))
    n = len(c)
    d = D.DEFS[v]
    okA = np.isfinite(A) & (A > 0)
    nanb = np.zeros(n, bool)
    if v == "V1":
        hh = pd.Series(h).rolling(d["n_entry"], min_periods=d["n_entry"]).max().to_numpy()         # bars i-19..i: the buy stop of bar i + 1
        ecl = pd.Series(l).rolling(d["n_trail"], min_periods=d["n_trail"]).min().to_numpy()         # bars k-9..k
        idx = np.nonzero(np.isfinite(hh) & okA)[0]
        s = _pack(idx, np.ones(len(idx), np.int64), A, v, etype=D.ET_STOP, xmode=D.XM_TRAIL, ecl=ecl, xl=nanb, xs=nanb)
        s["ent_px"] = hh[idx]
        s["sdist"] = np.full(len(idx), d["stop_a"])
        return s
    if v == "V2":
        hh, ll, e = prev_max(h, d["n_entry"]), prev_min(l, d["n_entry"]), ema(c, d["ema"])
        with np.errstate(invalid="ignore"):
            sl = (c > hh) & (c > e) & okA
            ss = (c < ll) & (c < e) & okA
            xl = c < ll                                   # a long exits at the next open
            xs = c > hh
        i, side = _merge(np.nonzero(sl)[0], np.nonzero(ss)[0])
        s = _pack(i, side, A, v, xmode=D.XM_SIG, xl=xl, xs=xs, ecl=np.full(n, np.nan))
        s["sdist"] = np.full(len(i), d["stop_a"])
        return s
    if v == "V3":
        f, sw, e = ema(c, d["fast"]), ema(c, d["slow"]), ema(c, d["ema"])
        up = np.zeros(n, bool)
        dn = np.zeros(n, bool)
        if n > 1:
            with np.errstate(invalid="ignore"):
                fin = np.isfinite(f[1:]) & np.isfinite(sw[1:]) & np.isfinite(f[:-1]) & np.isfinite(sw[:-1])
                up[1:] = fin & (f[1:] > sw[1:]) & (f[:-1] <= sw[:-1])
                dn[1:] = fin & (f[1:] < sw[1:]) & (f[:-1] >= sw[:-1])
        with np.errstate(invalid="ignore"):
            sl = up & (c > e) & okA
            ss = dn & (c < e) & okA
        i, side = _merge(np.nonzero(sl)[0], np.nonzero(ss)[0])
        s = _pack(i, side, A, v, xmode=D.XM_SIG, xl=dn, xs=up, ecl=np.full(n, np.nan))
        s["sdist"] = np.full(len(i), d["stop_a"])
        return s
    if v == "V4":
        rng = h - l
        with np.errstate(invalid="ignore", divide="ignore"):
            ratio = (c - l) / rng
            sg = (rng > 0) & (ratio <= d["low_frac"]) & okA
        idx = np.nonzero(sg)[0]
        s = _pack(idx, np.ones(len(idx), np.int64), A, v, xmode=D.XM_V4, xl=nanb, xs=nanb, ecl=np.full(n, np.nan))
        s["stop_px"] = l[idx] - d["stop_a"] * A[idx]
        return s
    raise ValueError(v)
