# -*- coding: utf-8 -*-
"""Gap definitions of programme v1.27 s3t, on D1 bars (and, with a D1-derived A / trend / run-in, on the first H1 bar after a break).

A = ATR(14) (Wilder) of D1 at bar t-1; g = open[t] - close[t-1]; r = g / A rounded to 10 decimals (so that the edges 0.1, 0.25, ... A are exact).
Direction: up when r >= 0.1, down when r <= -0.1. Bands of |r|: B0 [0.1, 0.25), B1 [0.25, 0.5), B2 [0.5, 1), B3 [1, 2), B4 >= 2.
Location: INSIDE when low[t-1] <= open[t] <= high[t-1], else OUTSIDE.
Trend at t-1: UP when close > EMA200 and EMA50 > EMA200, DOWN when both below, else NONE (EMAs of the close, pandas ewm adjust=False, min_periods = span).
Relation: WITH (gap up in UP, gap down in DOWN), AGAINST (the opposite pairs), NEUTRAL otherwise. Run-in: R5 = close[t-1] - close[t-6];
continuation when sign(g) = sign(R5) and |R5| >= 1 A, reversal when the signs differ and |R5| >= 1 A, else plain.
Everything uses bars <= t-1 and the open of bar t; nothing else of bar t or later."""
from __future__ import annotations

import numpy as np
import pandas as pd

ATR_N = 14
EDGE = 0.1
BAND_EDGES = (0.25, 0.5, 1.0, 2.0)
BANDS = ("B0", "B1", "B2", "B3", "B4")
LOCS = ("INSIDE", "OUTSIDE")
RELS = ("WITH", "AGAINST", "NEUTRAL")
RUNINS = ("continuation", "reversal", "plain")
HORIZONS = (1, 2, 3, 5, 10, 20)           # "within k bars" = filled on bars t .. t+k-1 (k = 1: the gap day)
MAXK = 20
ELIG_MAX_SHARE = 0.20


def atr14(h, l, c) -> np.ndarray:
    pc = np.r_[np.nan, c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    tr[0] = h[0] - l[0] if len(h) else np.nan
    return pd.Series(tr).ewm(alpha=1.0 / ATR_N, adjust=False, min_periods=ATR_N).mean().to_numpy()


def emas(c):
    s = pd.Series(c)
    return (s.ewm(span=50, adjust=False, min_periods=50).mean().to_numpy(), s.ewm(span=200, adjust=False, min_periods=200).mean().to_numpy())


def band_of(absr: np.ndarray) -> np.ndarray:
    """0..4 = B0..B4 for |r| >= 0.1, -1 below."""
    out = np.digitize(absr, BAND_EDGES).astype(np.int8)
    return np.where(absr >= EDGE, out, -1).astype(np.int8)


def trend_state(c, e50, e200) -> np.ndarray:
    """+1 UP, -1 DOWN, 0 NONE (also while the EMAs are not defined)."""
    with np.errstate(invalid="ignore"):
        up = (c > e200) & (e50 > e200)
        dn = (c < e200) & (e50 < e200)
    return np.where(up, 1, np.where(dn, -1, 0)).astype(np.int8)


def gap_arrays(o, h, l, c, A, e50, e200) -> dict:
    """Per bar t (index 6 onward meaningful): everything about the gap into bar t from bars <= t-1 and open[t]. Arrays are aligned to bar t; invalid -> dir 0."""
    n = len(c)
    out = {k: np.zeros(n, np.int8) for k in ("dir", "band", "loc", "rel", "runin")}
    out["band"][:] = -1
    r = np.full(n, np.nan)
    if n < 7:
        out["r"] = r
        return out
    a1 = np.r_[np.nan, A[:-1]]                          # A at t-1
    c1 = np.r_[np.nan, c[:-1]]
    h1 = np.r_[np.nan, h[:-1]]
    l1 = np.r_[np.nan, l[:-1]]
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.round((o - c1) / a1, 10)
    valid = np.isfinite(r) & (a1 > 0)
    direction = np.where(valid & (r >= EDGE), 1, np.where(valid & (r <= -EDGE), -1, 0)).astype(np.int8)
    out["dir"] = direction
    out["band"] = np.where(direction != 0, band_of(np.abs(np.where(valid, r, 0.0))), -1).astype(np.int8)
    inside = (o >= l1) & (o <= h1)
    out["loc"] = np.where(inside, 0, 1).astype(np.int8)                       # 0 INSIDE, 1 OUTSIDE
    ts = np.r_[0, trend_state(c, e50, e200)[:-1]]                             # trend at t-1
    rel = np.where(direction * ts > 0, 0, np.where(direction * ts < 0, 1, 2))   # 0 WITH, 1 AGAINST, 2 NEUTRAL
    out["rel"] = rel.astype(np.int8)
    r5 = np.full(n, np.nan)
    r5[6:] = c[5:-1] - c[:-6] if n > 6 else np.nan                           # close[t-1] - close[t-6]
    with np.errstate(invalid="ignore"):
        big = np.abs(r5) >= a1
        same = np.sign(r5) == direction
    out["runin"] = np.where(big & same, 0, np.where(big & ~same & np.isfinite(r5), 1, 2)).astype(np.int8)
    out["r"] = r
    out["A_prev"] = a1
    out["c_prev"] = c1
    return out


def fill_offsets(o, h, l, c, direction, c_prev, n_bars: int = MAXK):
    """For every bar t with a gap: offset (0-based, 0 = gap day) of the first bar t+d (d < n_bars) whose low (gap up) / high (gap down) reaches close[t-1],
    and of the first bar reaching the middle of the gap; -1 = not within ``n_bars`` bars; -2 = fewer than n_bars bars of data after (and incl.) t."""
    n = len(c)
    fill = np.full(n, -2, np.int16)
    half = np.full(n, -2, np.int16)
    idx = np.nonzero(direction != 0)[0]
    idx = idx[idx + n_bars <= n]
    if not len(idx):
        return fill, half
    ar = np.arange(n_bars)[None, :]
    ii = idx[:, None] + ar
    d = direction[idx][:, None]
    lv = c_prev[idx][:, None]
    mid = (o[idx][:, None] + lv) / 2.0
    hit_f = np.where(d > 0, l[ii] <= lv, h[ii] >= lv)
    hit_h = np.where(d > 0, l[ii] <= mid, h[ii] >= mid)
    fill[idx] = np.where(hit_f.any(axis=1), hit_f.argmax(axis=1), -1)
    half[idx] = np.where(hit_h.any(axis=1), hit_h.argmax(axis=1), -1)
    return fill, half


def excursions(o, h, l, A_prev, direction_none_mask, horizons=HORIZONS) -> dict:
    """For ordinary bars (mask): the largest move from the open against... in A, over bars t..t+k-1: down[k] = (open - min low) / A, up[k] = (max high - open) / A."""
    n = len(o)
    out = {}
    idx = np.nonzero(direction_none_mask & (np.arange(n) + MAXK <= n))[0]
    for k in horizons:
        ii = idx[:, None] + np.arange(k)[None, :]
        out[("down", k)] = np.sort((o[idx] - l[ii].min(axis=1)) / A_prev[idx])
        out[("up", k)] = np.sort((h[ii].max(axis=1) - o[idx]) / A_prev[idx])
    return out


def control_shares(exc: dict, direction, absr, idx) -> np.ndarray:
    """[len(idx), len(HORIZONS)]: for each gap, the share of ordinary bars of the instrument whose excursion in the filling direction (gap up: down) over k bars
    reaches the gap's size |r| (in A)."""
    res = np.full((len(idx), len(HORIZONS)), np.nan)
    for q, k in enumerate(HORIZONS):
        for dd, key in ((1, ("down", k)), (-1, ("up", k))):
            m = direction[idx] == dd
            arr = exc[key]
            if len(arr) and m.any():
                res[m, q] = 1.0 - np.searchsorted(arr, absr[idx][m] - 1e-9, side="left") / len(arr)
    return res


# ------------------------------------------------------------------------------------------ eligibility
def load_eligibility(path) -> pd.DataFrame:
    return pd.read_csv(path)


def eligible_mask(t: np.ndarray, symbol: str, elig: pd.DataFrame) -> tuple:
    """Per bar: True when the bar's calendar year of this instrument has a share of bars opening within one tick of the previous close below 20%.
    Instrument-years missing from the file are NOT eligible. Returns (mask, table of the years: year, bars, share, used)."""
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    e = elig[elig["symbol"] == symbol].set_index("year")["share_open_eq_prev_close"]
    share = pd.Series(years).map(e).to_numpy(float)
    ok = np.isfinite(share) & (share < ELIG_MAX_SHARE)
    ys = np.unique(years)
    tab = pd.DataFrame({"year": ys, "bars": [int((years == y).sum()) for y in ys], "share_open_eq_prev_close": [e.get(y, np.nan) for y in ys]})
    tab["used"] = tab["share_open_eq_prev_close"] < ELIG_MAX_SHARE
    return ok, tab
