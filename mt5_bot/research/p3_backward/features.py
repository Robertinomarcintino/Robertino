# -*- coding: utf-8 -*-
"""Programme s3aa (O-039): labels and features, exactly the fixed list of the programme text.

Every feature of bar i uses bars 0..i only (A = ATR(14) Wilder of the same timeframe at bar i). The label of bar i uses bars i+1..i+h only
(plus A[i]). Nothing is generated, filled or altered: a bar whose feature cannot be computed (not enough history, zero-range bar) gets NaN and
is left out of fits and counts (the number is reported).

Interpretation decisions are numbered in findings.md (B-1 ...)."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

H_BARS = {"D1": 5, "H1": 24}
TARGET_A, STOP_A = 3.0, 1.0
NONE, UP, DOWN, UNKNOWN = 0, 1, 2, -1

FEATURES_COMMON = ["ema20_d", "ema50_d", "ema200_d", "ema50_chg10", "ret20", "ret60", "adx14",
                   "pos20", "pos60", "pos250", "dist_hi20", "dist_lo20", "prev_hi", "prev_lo", "prev_cl",
                   "atr_ratio", "range5", "bbw_pct250", "inside5", "nr7",
                   "rsi14", "rsi2", "willr21", "willr112", "macd_hist", "stoch14_3",
                   "body_range", "close_pos", "upper_wick", "lower_wick", "run", "gap",
                   "tickvol_ratio", "dow", "last3", "other5"]
FEATURES = {"D1": FEATURES_COMMON + ["usdx20"], "H1": FEATURES_COMMON[:34] + ["hour_utc"] + FEATURES_COMMON[34:]}
FEATURES["H1"] = [f for f in FEATURES["H1"]]
ADD_KEYS = ("other5", "usdx20")      # filled from other instruments (cells), not from the unit alone


# ------------------------------------------------------------------------------------------ helpers
def wilder(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy()


def true_range(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
    if len(tr):
        tr[0] = h[0] - l[0]
    return tr


def atr(h, l, c, n):
    return wilder(true_range(h, l, c), n)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy()


def roll_max(x, n):
    return pd.Series(x).rolling(n, min_periods=n).max().to_numpy()


def roll_min(x, n):
    return pd.Series(x).rolling(n, min_periods=n).min().to_numpy()


def rsi_wilder(c, n):
    d = np.r_[np.nan, np.diff(c)]
    up, dn = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    up[0] = dn[0] = np.nan
    au = pd.Series(up).ewm(alpha=1.0 / n, adjust=False, min_periods=n, ignore_na=True).mean().to_numpy()
    ad = pd.Series(dn).ewm(alpha=1.0 / n, adjust=False, min_periods=n, ignore_na=True).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = au / ad
        out = 100.0 - 100.0 / (1.0 + rs)
    out = np.where((ad == 0) & (au > 0), 100.0, out)
    out = np.where((ad == 0) & (au == 0), 50.0, out)
    return np.where(np.isfinite(au) & np.isfinite(ad), out, np.nan)


def adx_wilder(h, l, c, n=14):
    up = np.r_[np.nan, h[1:] - h[:-1]]
    dn = np.r_[np.nan, l[:-1] - l[1:]]
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pdm[0] = mdm[0] = np.nan
    tr = true_range(h, l, c)
    atr_ = wilder(tr, n)
    pdi = 100.0 * wilder(pdm, n) / atr_
    mdi = 100.0 * wilder(mdm, n) / atr_
    with np.errstate(divide="ignore", invalid="ignore"):
        dx = 100.0 * np.abs(pdi - mdi) / (pdi + mdi)
    return pd.Series(dx).ewm(alpha=1.0 / n, adjust=False, min_periods=n, ignore_na=True).mean().to_numpy()


def server_days(t):
    return (np.asarray(t, np.int64) // 86400)


def prev_period_levels(t, h, l, c, period_id):
    """High, low, close of the previous period (previous period present in the series) for every bar; NaN in the first period. Causal: a period's
    values are used only from the first bar of the next period."""
    pid = np.asarray(period_id, np.int64)
    n = len(pid)
    starts = np.r_[0, np.nonzero(np.diff(pid) != 0)[0] + 1]
    ends = np.r_[starts[1:], n]
    hi = np.full(n, np.nan)
    lo = np.full(n, np.nan)
    cl = np.full(n, np.nan)
    for k in range(1, len(starts)):
        ps, pe = starts[k - 1], ends[k - 1]
        s, e = starts[k], ends[k]
        hi[s:e] = h[ps:pe].max()
        lo[s:e] = l[ps:pe].min()
        cl[s:e] = c[pe - 1]
    return hi, lo, cl


def iso_week_id(day):
    """Server day number -> id of its Monday-based week (1970-01-01 was a Thursday)."""
    return (np.asarray(day, np.int64) + 3) // 7


def last3_weekdays_of_month(t):
    """1.0 if the server date is among the last three Monday-Friday dates of its calendar month (calendar only, no data of other bars)."""
    d = pd.to_datetime(np.asarray(t, np.int64), unit="s")
    out = np.zeros(len(d))
    month = d.to_period("M")
    uniq = pd.unique(month)
    cache = {}
    for m in uniq:
        days = pd.date_range(m.start_time, m.end_time.normalize(), freq="D")
        wk = days[days.dayofweek < 5]
        cache[m] = set(wk[-3:].date)
    dates = d.date
    for i in range(len(d)):
        out[i] = 1.0 if dates[i] in cache[month[i]] else 0.0
    return out


def hour_utc(t):
    from research.p3_windows import windows as W
    return (W.utc_minute_of_day(np.asarray(t, np.int64)) // 60).astype(float)


# ------------------------------------------------------------------------------------------ features of one unit
def unit_features(frame: pd.DataFrame, tf: str) -> dict:
    """{feature: float64 array} for the features that need only the unit itself (all except other5, usdx20), and A."""
    t = frame["time"].to_numpy(np.int64)
    o, h, l, c = (frame[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    v = frame["tick_volume"].to_numpy(np.float64)
    n = len(t)
    A = atr(h, l, c, 14)
    f = {}
    with np.errstate(divide="ignore", invalid="ignore"):
        e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
        f["ema20_d"], f["ema50_d"], f["ema200_d"] = (c - e20) / A, (c - e50) / A, (c - e200) / A
        sh = lambda x, k: np.r_[np.full(k, np.nan), x[:-k]] if n > k else np.full(n, np.nan)      # noqa: E731
        f["ema50_chg10"] = (e50 - sh(e50, 10)) / A
        f["ret20"], f["ret60"] = (c - sh(c, 20)) / A, (c - sh(c, 60)) / A
        f["adx14"] = adx_wilder(h, l, c, 14)
        for k in (20, 60, 250):
            hh, ll = roll_max(h, k), roll_min(l, k)
            f["pos%d" % k] = (c - ll) / (hh - ll)
            if k == 20:
                f["dist_hi20"], f["dist_lo20"] = (hh - c) / A, (c - ll) / A
        day = server_days(t)
        period = day if tf == "H1" else iso_week_id(day)
        ph, pl, pc_ = prev_period_levels(t, h, l, c, period)
        f["prev_hi"], f["prev_lo"], f["prev_cl"] = (c - ph) / A, (c - pl) / A, (c - pc_) / A
        f["atr_ratio"] = A / atr(h, l, c, 100)
        f["range5"] = (roll_max(h, 5) - roll_min(l, 5)) / (5.0 * A)
        sma20 = pd.Series(c).rolling(20, min_periods=20).mean().to_numpy()
        sd20 = pd.Series(c).rolling(20, min_periods=20).std(ddof=0).to_numpy()
        bbw = 4.0 * sd20 / sma20
        f["bbw_pct250"] = (pd.Series(bbw).rolling(250, min_periods=250).apply(lambda w: float((w <= w[-1]).mean()), raw=True)).to_numpy()
        ins = np.zeros(n)
        ins[1:] = ((h[1:] < h[:-1]) & (l[1:] > l[:-1])).astype(float)
        ins[0] = np.nan
        f["inside5"] = pd.Series(ins).rolling(5, min_periods=5).sum().to_numpy()
        rg = h - l
        f["nr7"] = np.where(np.isfinite(roll_min(rg, 7)), (rg <= roll_min(rg, 7)).astype(float), np.nan)
        f["rsi14"], f["rsi2"] = rsi_wilder(c, 14), rsi_wilder(c, 2)
        for k in (21, 112):
            f["willr%d" % k] = -100.0 * (roll_max(h, k) - c) / (roll_max(h, k) - roll_min(l, k))
        macd = ema(c, 12) - ema(c, 26)
        sig = pd.Series(macd).ewm(span=9, adjust=False, min_periods=9).mean().to_numpy()
        f["macd_hist"] = (macd - sig) / A
        kk = 100.0 * (c - roll_min(l, 14)) / (roll_max(h, 14) - roll_min(l, 14))
        f["stoch14_3"] = pd.Series(kk).rolling(3, min_periods=3).mean().to_numpy()
        f["body_range"] = (c - o) / rg
        f["close_pos"] = (c - l) / rg
        f["upper_wick"] = (h - np.fmax(o, c)) / rg
        f["lower_wick"] = (np.fmin(o, c) - l) / rg
        d = np.r_[np.nan, np.sign(np.diff(c))]
        run = np.zeros(n)
        for i in range(1, n):
            if d[i] == 0:
                run[i] = 0
            elif i > 1 and np.sign(run[i - 1]) == d[i]:
                run[i] = run[i - 1] + d[i]
            else:
                run[i] = d[i]
        run[0] = np.nan
        f["run"] = run
        f["gap"] = (o - np.r_[np.nan, c[:-1]]) / A
        f["tickvol_ratio"] = v / pd.Series(v).rolling(20, min_periods=20).mean().to_numpy()
    f["dow"] = pd.to_datetime(t, unit="s").dayofweek.to_numpy().astype(float)
    f["last3"] = last3_weekdays_of_month(t)
    if tf == "H1":
        f["hour_utc"] = hour_utc(t)
    for k, x in f.items():
        x = np.asarray(x, np.float64)
        f[k] = np.where(np.isfinite(x), x, np.nan)
    return {"f": f, "A": A, "ret5": (c - np.r_[np.full(5, np.nan), c[:-5]]) / A, "ret20_raw": c / np.r_[np.full(20, np.nan), c[:-20]] - 1.0}


# ------------------------------------------------------------------------------------------ label
@nb.njit(cache=True)
def _labels(o, h, l, A, hb, lab, reach):
    n = len(o)
    for i in range(n - hb):
        a = A[i]
        if not np.isfinite(a) or a <= 0:
            continue
        e = o[i + 1]
        ut, us = e + 3.0 * a, e - 1.0 * a
        dt, ds = e - 3.0 * a, e + 1.0 * a
        us_, ds_ = 0, 0
        for k in range(i + 1, i + 1 + hb):
            if us_ == 0:
                ht = h[k] >= ut
                hs = l[k] <= us
                if ht and hs:
                    us_ = -1
                elif ht:
                    us_ = 1
                elif hs:
                    us_ = -1
            if ds_ == 0:
                ht = l[k] <= dt
                hs = h[k] >= ds
                if ht and hs:
                    ds_ = -1
                elif ht:
                    ds_ = 1
                elif hs:
                    ds_ = -1
            if us_ != 0 and ds_ != 0:
                break
        lab[i] = 1 if us_ == 1 else (2 if ds_ == 1 else 0)
        reach[i] = i + hb


def make_labels(o, h, l, c, A, hb: int):
    """(label int8, reach index int64). UP: from entry = open of bar i+1, entry + 3A reached before entry - 1A within bars i+1..i+hb; a bar that contains both
    barriers is no UP (mirror for DOWN). Otherwise NONE. UNKNOWN (-1) when A[i] is undefined or fewer than hb bars follow the decision bar. ``reach`` = i + hb,
    the last bar the label may use (-1 where unknown). Uses bars i+1.. only, plus A[i]."""
    n = len(o)
    lab = np.full(n, UNKNOWN, np.int8)
    reach = np.full(n, -1, np.int64)
    _labels(np.ascontiguousarray(o, np.float64), np.ascontiguousarray(h, np.float64), np.ascontiguousarray(l, np.float64), np.ascontiguousarray(A, np.float64), int(hb), lab, reach)
    assert not ((lab == UP) & (lab == DOWN)).any()
    return lab, reach
