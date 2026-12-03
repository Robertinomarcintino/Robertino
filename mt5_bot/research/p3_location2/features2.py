# -*- coding: utf-8 -*-
"""Location map 2 (programme s3v): features D, W, AS (+AS-SWEEP), VP (POC band, LVN), WR, EN (regime, position), CH (direction, freshness), ST (size 50, 5),
PD, EQ, TL, FL (ribbon, chop lock) for every bar, long reading; the short reading runs the same code on the mirrored series (high -> -low, low -> -high,
close -> -close, tick volume unchanged). Every value at bar i uses bars <= i only (closed bars) and HTF bars completed at the open of bar i. Class codes are
small integers, -1 = not available. Decisions on every ambiguity are in findings.md (V-numbers) and in the docstrings below."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_location import features as F
from research.p3_setups.sim import core
from research.p3_windows import windows as WIN

# feature (set) name -> class names
CLASS_NAMES = {
    "D": ["BELOW", "LOWER", "UPPER", "ABOVE"],
    "W": ["BELOW", "LOWER", "UPPER", "ABOVE"],
    "AS": ["BELOW", "LOWER", "UPPER", "ABOVE"],
    "ASW": ["SWEEP", "NO-SWEEP"],
    "VP": ["POC<=-2", "POC-2..-0.5", "POC-0.5..0.5", "POC0.5..2", "POC>2"],
    "LVN": ["LVN", "NOT-LVN"],
    "WR": ["BOTH-LOW", "FAST-LOW", "MID", "FAST-HIGH", "BOTH-HIGH"],
    "ENR": ["WITH", "AGAINST", "NONE"],
    "ENP": ["<=-1", "-1..-0.33", "-0.33..0.33", "0.33..1", ">1"],
    "CHR": ["WITH", "AGAINST"],
    "CHF": ["FRESH", "OLD"],
    "ST50": ["WITH", "AGAINST"],
    "ST5": ["WITH", "AGAINST"],
    "PD": ["<=0.05", "0.05..0.475", "0.475..0.525", "0.525..0.95", ">0.95"],
    "EQ": ["NEAR", "SWEPT", "NONE"],
    "TL": ["ABOVE<=1A", "ABOVE>1A", "BELOW", "NONE"],
    "FLR": ["FLAT", "NOT-FLAT"],
    "FLC": ["CHOP-LOCK", "NO-LOCK"],
}
FEATS = tuple(CLASS_NAMES)
# timeframes on which each feature exists
FEAT_TFS = {f: ("H1", "H4", "D1") for f in FEATS}
FEAT_TFS.update({"D": ("H1", "H4"), "W": ("H1", "H4", "D1"), "AS": ("H1",), "ASW": ("H1",)})
# features that read the same on the long and on the short side (direction-blind by definition)
DIRECTION_BLIND = ("CHF", "FLR", "FLC")

VP_WINDOW, VP_ROWS, LVN_SHARE = 200, 25, 0.37
AS_END_MIN = 420                 # 07:00 UTC
AS_MIN_BARS = 3
SWEEP_BARS = 4


# ------------------------------------------------------------------------------------------ helpers
def _ema(x, span):
    return pd.Series(x).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()


def _rma(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy()


def true_range(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
    if len(tr):
        tr[0] = h[0] - l[0]
    return tr


def atr(h, l, c, n):
    return _rma(true_range(h, l, c), n)


def _roll_max(x, n):
    return pd.Series(x).rolling(n, min_periods=n).max().to_numpy()


def _roll_min(x, n):
    return pd.Series(x).rolling(n, min_periods=n).min().to_numpy()


def _fill(n):
    return np.full(n, -1, np.int8)


# ------------------------------------------------------------------------------------------ D, W
def prev_range_class(c, lo_prev, hi_prev):
    """close against the previous completed HTF bar's range: 0 BELOW the low, 1 LOWER half, 2 UPPER half, 3 ABOVE the high; -1 if no previous bar."""
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(lo_prev) & np.isfinite(hi_prev) & np.isfinite(c)
        mid = (lo_prev + hi_prev) / 2.0
        code = np.where(c < lo_prev, 0, np.where(c < mid, 1, np.where(c <= hi_prev, 2, 3)))
    return np.where(ok, code, -1).astype(np.int8)


def prev_bar_levels(t, htf: pd.DataFrame, kind: str, sgn: int):
    """(low, high) of the previous completed HTF bar at each signal bar, in the orientation ``sgn`` (-1: mirrored)."""
    end = F.htf_end(htf["time"].to_numpy(np.int64), kind)
    k = F.completed_count(t, end)
    hh = htf["high"].to_numpy(np.float64)
    hl = htf["low"].to_numpy(np.float64)
    if sgn < 0:
        hh, hl = -hl, -hh
    n = len(hh)
    ok = k >= 1
    idx = np.clip(k - 1, 0, max(n - 1, 0))
    if n == 0:
        return np.full(len(t), np.nan), np.full(len(t), np.nan)
    return np.where(ok, hl[idx], np.nan), np.where(ok, hh[idx], np.nan)


# ------------------------------------------------------------------------------------------ AS
def asian_codes(t_server, h, l, c, sgn_h=None):
    """AS and ASW classes (H1). h, l, c in the orientation of the reading (mirrored already). Signal bars: open time from 07:00 UTC to the end of that UTC day;
    range = bars of the same UTC day with open time 00:00..06:59 UTC (needs >= AS_MIN_BARS bars). ASW: one of the last 4 bars (same UTC day) traded below the
    range low and the signal bar closes back inside the range."""
    n = len(c)
    ue = WIN.utc_epoch(t_server)
    day = ue // 86400
    mod = (ue % 86400) // 60
    asia = mod < AS_END_MIN
    df = pd.DataFrame({"day": day[asia], "h": h[asia], "l": l[asia]})
    g = df.groupby("day").agg(hi=("h", "max"), lo=("l", "min"), cnt=("h", "size"))
    g = g[g["cnt"] >= AS_MIN_BARS]
    pos = np.searchsorted(g.index.to_numpy(), day)
    pos = np.clip(pos, 0, max(len(g) - 1, 0))
    if len(g) == 0:
        return _fill(n), _fill(n)
    has = (g.index.to_numpy()[pos] == day) & (mod >= AS_END_MIN)
    hi = np.where(has, g["hi"].to_numpy()[pos], np.nan)
    lo = np.where(has, g["lo"].to_numpy()[pos], np.nan)
    mid = (hi + lo) / 2.0
    with np.errstate(invalid="ignore"):
        code = np.where(c < lo, 0, np.where(c < mid, 1, np.where(c <= hi, 2, 3)))
        a = np.where(has, code, -1).astype(np.int8)
        minlow = np.full(n, np.inf)
        for k in range(SWEEP_BARS):
            lk = np.full(n, np.inf)
            if k == 0:
                lk = l.copy()
            else:
                lk[k:] = np.where(day[:-k] == day[k:], l[:-k], np.inf)
            minlow = np.minimum(minlow, lk)
        sweep = (minlow < lo) & (c >= lo) & (c <= hi)
    w = np.where(has, np.where(sweep, 0, 1), -1).astype(np.int8)
    return a, w


# ------------------------------------------------------------------------------------------ VP
@nb.njit(cache=True)
def _vp(h, l, c, v, A, win, rows, lvn_share, poc_cls, lvn_cls):
    n = len(c)
    vol = np.zeros(rows)
    for i in range(win, n):
        hi = -1e300
        lo = 1e300
        for j in range(i - win, i):
            if h[j] > hi:
                hi = h[j]
            if l[j] < lo:
                lo = l[j]
        if not (hi > lo) or not (A[i] > 0):
            continue
        w = (hi - lo) / rows
        vol[:] = 0.0
        for j in range(i - win, i):
            bl = l[j]
            bh = h[j]
            vj = v[j]
            if not (vj == vj):
                continue
            ra = int((bl - lo) / w)
            rb = int((bh - lo) / w)
            if ra < 0:
                ra = 0
            if rb > rows - 1:
                rb = rows - 1
            if bh <= bl:
                vol[ra] += vj
                continue
            rng = bh - bl
            for r in range(ra, rb + 1):
                a = lo + r * w
                b = a + w
                ov = min(b, bh) - max(a, bl)
                if ov > 0:
                    vol[r] += vj * ov / rng
        top = 0.0
        pr = 0
        for r in range(rows):
            if vol[r] > top:
                top = vol[r]
                pr = r
        if not (top > 0):
            continue
        poc = lo + (pr + 0.5) * w
        d = (c[i] - poc) / A[i]
        if d <= -2.0:
            poc_cls[i] = 0
        elif d <= -0.5:
            poc_cls[i] = 1
        elif d <= 0.5:
            poc_cls[i] = 2
        elif d <= 2.0:
            poc_cls[i] = 3
        else:
            poc_cls[i] = 4
        if c[i] >= lo and c[i] <= hi:
            rc = int((c[i] - lo) / w)
            if rc > rows - 1:
                rc = rows - 1
            lvn_cls[i] = 0 if vol[rc] < lvn_share * top else 1


def vp_codes(h, l, c, v, A):
    n = len(c)
    poc = np.full(n, -1, np.int8)
    lvn = np.full(n, -1, np.int8)
    if n > VP_WINDOW:
        _vp(np.ascontiguousarray(h, np.float64), np.ascontiguousarray(l, np.float64), np.ascontiguousarray(c, np.float64),
            np.ascontiguousarray(v, np.float64), np.ascontiguousarray(A, np.float64), VP_WINDOW, VP_ROWS, LVN_SHARE, poc, lvn)
    return poc, lvn


# ------------------------------------------------------------------------------------------ WR
def wr_codes(h, l, c):
    def pr(n):
        hh, ll = _roll_max(h, n), _roll_min(l, n)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(hh > ll, -100.0 * (hh - c) / (hh - ll), np.nan)
    fast = _ema_nan(pr(21), 7)
    slow = _ema_nan(pr(112), 3)
    ok = np.isfinite(fast) & np.isfinite(slow)
    with np.errstate(invalid="ignore"):
        fl, sl = fast <= -80.0, slow <= -80.0
        fh, sh = fast >= -20.0, slow >= -20.0
        code = np.where(fl & sl, 0, np.where(fl, 1, np.where(fh & sh, 4, np.where(fh, 3, 2))))
    return np.where(ok, code, -1).astype(np.int8)


def _ema_nan(x, span):
    """EMA with span over a series that starts with NaN: begins at the first finite value, defined after ``span`` finite values."""
    return pd.Series(x).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()


# ------------------------------------------------------------------------------------------ EN
def en_codes(h, l, c):
    basis = _rma(c, 100)
    band = 3.0 * atr(h, l, c, 100)
    with np.errstate(invalid="ignore", divide="ignore"):
        up = c > basis + band
        dn = c < basis - band
        ev = np.where(up, 1.0, np.where(dn, -1.0, np.nan))
        reg = pd.Series(ev).ffill().fillna(0.0).to_numpy()
        ok = np.isfinite(basis) & np.isfinite(band) & (band > 0)
        r = np.where(ok, np.where(reg > 0, 0, np.where(reg < 0, 1, 2)), -1).astype(np.int8)
        pos = (c - basis) / band
        p = np.where(ok, np.searchsorted(np.array([-1.0, -0.33, 0.33, 1.0]), pos, side="left"), -1).astype(np.int8)
    return r, p


# ------------------------------------------------------------------------------------------ CH
@nb.njit(cache=True)
def _chandelier(c, hc, lc, a, mult, out_dir, out_flip):
    n = len(c)
    ls_prev = np.nan
    ss_prev = np.nan
    d = 1
    started = False
    last_flip = -1
    for i in range(n):
        if not (a[i] == a[i]) or not (hc[i] == hc[i]) or not (lc[i] == lc[i]):
            continue
        ls = hc[i] - mult * a[i]
        ss = lc[i] + mult * a[i]
        if not started:
            lsp, ssp = ls, ss
            started = True
        else:
            lsp, ssp = ls_prev, ss_prev
            if c[i - 1] > lsp:
                ls = max(ls, lsp)
            if c[i - 1] < ssp:
                ss = min(ss, ssp)
        nd = d
        if c[i] > ssp:
            nd = 1
        elif c[i] < lsp:
            nd = -1
        if started and nd != d and i > 0 and ls_prev == ls_prev:
            last_flip = i
        d = nd
        ls_prev = ls
        ss_prev = ss
        out_dir[i] = d
        out_flip[i] = last_flip


CH_WARMUP = 44


def ch_codes(h, l, c):
    n = len(c)
    a = atr(h, l, c, 22)
    hc, lc = _roll_max(c, 22), _roll_min(c, 22)
    d = np.zeros(n, np.int64)
    fl = np.full(n, -1, np.int64)
    _chandelier(np.ascontiguousarray(c, np.float64), hc, lc, a, 3.0, d, fl)
    idx = np.arange(n)
    ok = (d != 0) & (idx >= CH_WARMUP)
    r = np.where(ok, np.where(d > 0, 0, 1), -1).astype(np.int8)
    f = np.where(ok, np.where((fl >= 0) & (idx - fl < 5), 0, 1), -1).astype(np.int8)
    return r, f


# ------------------------------------------------------------------------------------------ ST, PD
@nb.njit(cache=True)
def _st(c, swh, swl, out):
    n = len(c)
    sh = np.nan
    sl = np.nan
    state = 0
    for i in range(n):
        if swh[i] == swh[i]:
            sh = swh[i]
        if swl[i] == swl[i]:
            sl = swl[i]
        if sh == sh and c[i] > sh:
            state = 1
            sh = np.nan
        elif sl == sl and c[i] < sl:
            state = -1
            sl = np.nan
        out[i] = 0 if state > 0 else (1 if state < 0 else -1)


def st_codes(h, l, c, half):
    swh, swl = core.swing_known(h, l, half=half)
    out = np.full(len(c), -1, np.int8)
    _st(np.ascontiguousarray(c, np.float64), swh, swl, out)
    return out


@nb.njit(cache=True)
def _pd(h, l, c, swh, swl, half, out):
    n = len(c)
    sh = np.nan
    sl = np.nan
    ch = -1
    cl = -1
    a_prev = -1
    hi = np.nan
    lo = np.nan
    for i in range(n):
        if swh[i] == swh[i]:
            sh = swh[i]
            ch = i - half
        if swl[i] == swl[i]:
            sl = swl[i]
            cl = i - half
        if sh == sh and sl == sl:
            a = min(ch, cl)
            if a != a_prev:
                hi = -1e300
                lo = 1e300
                for j in range(a, i + 1):
                    if h[j] > hi:
                        hi = h[j]
                    if l[j] < lo:
                        lo = l[j]
                a_prev = a
            else:
                if h[i] > hi:
                    hi = h[i]
                if l[i] < lo:
                    lo = l[i]
            if hi > lo:
                p = (c[i] - lo) / (hi - lo)
                if p <= 0.05:
                    out[i] = 0
                elif p <= 0.475:
                    out[i] = 1
                elif p <= 0.525:
                    out[i] = 2
                elif p <= 0.95:
                    out[i] = 3
                else:
                    out[i] = 4


def pd_codes(h, l, c, half=50):
    swh, swl = core.swing_known(h, l, half=half)
    out = np.full(len(c), -1, np.int8)
    _pd(np.ascontiguousarray(h, np.float64), np.ascontiguousarray(l, np.float64), np.ascontiguousarray(c, np.float64), swh, swl, half, out)
    return out


# ------------------------------------------------------------------------------------------ EQ, TL
@nb.njit(cache=True)
def _eq(l, c, swl, a200, a, out):
    n = len(c)
    prev = np.nan
    level = np.nan
    swept = -1
    for i in range(n):
        if swl[i] == swl[i]:
            if prev == prev and a200[i] == a200[i] and abs(swl[i] - prev) <= 0.1 * a200[i]:
                level = min(swl[i], prev)
                swept = -1
            prev = swl[i]
        if not (a[i] > 0):
            continue
        if level != level:
            out[i] = 2
            continue
        if swept < 0 and l[i] < level:
            swept = i
        if swept >= 0:
            out[i] = 1 if (i - swept <= 3 and c[i] > level) else 2
        else:
            out[i] = 0 if (c[i] - level <= a[i]) else 2


def eq_codes(h, l, c, A):
    n = len(c)
    _, swl = core.swing_known(h, l, half=3)
    a200 = atr(h, l, c, 200)
    out = np.full(n, -1, np.int8)
    _eq(np.ascontiguousarray(l, np.float64), np.ascontiguousarray(c, np.float64), swl, a200, np.ascontiguousarray(A, np.float64), out)
    return out


@nb.njit(cache=True)
def _tl(c, swl, half, a, out):
    n = len(c)
    c1 = -1
    v1 = np.nan
    c2 = -1
    v2 = np.nan
    for i in range(n):
        if swl[i] == swl[i]:
            c1, v1 = c2, v2
            c2, v2 = i - half, swl[i]
        if not (a[i] > 0):
            continue
        if c1 < 0:
            out[i] = 3
            continue
        line = v2 + (v2 - v1) / (c2 - c1) * (i - c2)
        if c[i] < line:
            out[i] = 2
        elif c[i] - line <= a[i]:
            out[i] = 0
        else:
            out[i] = 1


def tl_codes(h, l, c, A):
    _, swl = core.swing_known(h, l, half=20)
    out = np.full(len(c), -1, np.int8)
    _tl(np.ascontiguousarray(c, np.float64), swl, 20, np.ascontiguousarray(A, np.float64), out)
    return out


# ------------------------------------------------------------------------------------------ FL
def adx14(h, l, c):
    up = np.r_[np.nan, np.diff(h)]
    dn = np.r_[np.nan, -np.diff(l)]
    with np.errstate(invalid="ignore", divide="ignore"):
        pdm = np.where(np.isfinite(up), np.where((up > dn) & (up > 0), up, 0.0), np.nan)
        mdm = np.where(np.isfinite(dn), np.where((dn > up) & (dn > 0), dn, 0.0), np.nan)
        tr = true_range(h, l, c)
        tr[0] = np.nan
        trs = _rma(tr, 14)
        pdi = 100.0 * _rma(pdm, 14) / trs
        mdi = 100.0 * _rma(mdm, 14) / trs
        s = pdi + mdi
        dx = 100.0 * np.abs(pdi - mdi) / np.where(s == 0, np.nan, s)
    return _rma(dx, 14)


def fl_codes(h, l, c, A):
    n = len(c)
    e13, e34 = _ema(c, 13), _ema(c, 34)
    with np.errstate(invalid="ignore", divide="ignore"):
        okA = np.isfinite(A) & (A > 0)
        rib = np.abs(e13 - e34) / np.where(okA, A, np.nan)
        flr = np.where(np.isfinite(rib), np.where(rib < 0.3, 0, 1), -1).astype(np.int8)
        rng20 = (_roll_max(h, 20) - _roll_min(l, 20)) / np.where(okA, A, np.nan)
        tr = true_range(h, l, c)
        sumtr = pd.Series(tr).rolling(14, min_periods=14).sum().to_numpy()
        rng14 = _roll_max(h, 14) - _roll_min(l, 14)
        ci = np.where(rng14 > 0, 100.0 * np.log10(sumtr / rng14) / np.log10(14.0), np.nan)
        adx = adx14(h, l, c)
        lock = (rng20 < 2.5) | ((ci >= 61.5) & (adx < 20.0))
        okc = np.isfinite(rng20) & np.isfinite(ci) & np.isfinite(adx)
        flc = np.where(okc, np.where(lock, 0, 1), -1).astype(np.int8)
    return flr, flc


# ------------------------------------------------------------------------------------------ all
def classes_one(t, h, l, c, v, A, tf, d1: pd.DataFrame | None, wk: pd.DataFrame, sgn: int) -> dict:
    """Class arrays of one reading. h, l, c: the series in the reading's orientation (the caller negates for sgn = -1: h' = -l, l' = -h, c' = -c).
    d1: D1 frame (None on D1); wk: weekly bars of the same instrument. D / W use ``sgn`` to mirror the HTF levels."""
    n = len(c)
    out = {f: _fill(n) for f in FEATS}
    if "D" in FEAT_TFS and tf in FEAT_TFS["D"] and d1 is not None:
        lo, hi = prev_bar_levels(t, d1, "D1", sgn)
        out["D"] = prev_range_class(c, lo, hi)
    if tf in FEAT_TFS["W"]:
        lo, hi = prev_bar_levels(t, wk, "W1", sgn)
        out["W"] = prev_range_class(c, lo, hi)
    if tf == "H1":
        out["AS"], out["ASW"] = asian_codes(t, h, l, c)
    out["VP"], out["LVN"] = vp_codes(h, l, c, v, A)
    out["WR"] = wr_codes(h, l, c)
    out["ENR"], out["ENP"] = en_codes(h, l, c)
    out["CHR"], out["CHF"] = ch_codes(h, l, c)
    out["ST50"] = st_codes(h, l, c, 50)
    out["ST5"] = st_codes(h, l, c, 5)
    out["PD"] = pd_codes(h, l, c, 50)
    out["EQ"] = eq_codes(h, l, c, A)
    out["TL"] = tl_codes(h, l, c, A)
    out["FLR"], out["FLC"] = fl_codes(h, l, c, A)
    return out


def bar_classes2(sig: dict, d1: pd.DataFrame | None, wk: pd.DataFrame, tf: str) -> tuple:
    """(long classes, short classes). sig: t (server time of the bar open), h, l, c, A, v (tick volume)."""
    t = np.asarray(sig["t"], np.int64)
    h, l, c, A = (np.asarray(sig[x], np.float64) for x in ("h", "l", "c", "A"))
    v = np.asarray(sig["v"], np.float64)
    long_ = classes_one(t, h, l, c, v, A, tf, d1, wk, 1)
    short = classes_one(t, -l, -h, -c, v, A, tf, d1, wk, -1)
    return long_, short
