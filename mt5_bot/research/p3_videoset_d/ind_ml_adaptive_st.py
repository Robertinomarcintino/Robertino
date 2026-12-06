# -*- coding: utf-8 -*-
"""Fast port of the 'Machine Learning Adaptive SuperTrend' indicator (Pine v5, source in the private folder). Engineering rebuild only.

Logic (own words): on every bar from bar (train_len-1) on, the ATR values of the last train_len bars are split into three groups by a k-means loop. The three start centres are fixed
fractions (between the lowest and highest ATR of that window); every pass assigns each ATR value to the strictly nearest centre (a tie between two centres assigns it to none), the new centre is the
mean of the group (summed newest value first), and the loop stops when, for all three centres, the newest centre equals the one before. The centre nearest to the current ATR then replaces the
ATR in a SuperTrend (source hl2, ratcheting bands, direction -1 = up). Marks sit on direction flips; alerts on flips and on a change of the winning cluster.
The source imports a platform library without an alias and calls `ta.`-prefixed functions; see open_points/ml_adaptive_st.md (nothing of the library is guessed: the built-in readings are used).
"""
from __future__ import annotations

import numba as nb
import numpy as np

from . import pine_ta as T

META = {
    "name": "Machine Learning Adaptive SuperTrend (k-means ATR clusters)",
    "author": "AlgoAlpha",
    "source_file": "/home/user/owner_private/indicators/videos/ml_adaptive_supertrend__AlgoAlpha__vNA_owner_paste.pine",
    "source_sha256": "5ebc97585f9754d3702b66f847b12f90c84232e9c998ae282878dd7b337ed054",
    "pine_version": 5,
    "defaults": {"atr_len": 10, "factor": 3.0, "train_len": 100, "high_pct": 0.75, "mid_pct": 0.5, "low_pct": 0.25},
    "outputs": {
        "trend": {"kind": "side", "desc": "+1 up-trend (script direction -1, line = lower band), -1 down-trend (script direction +1). Direction role."},
        "dir_raw": {"kind": "side", "desc": "the script's own direction value: -1 up, +1 down (never na)."},
        "st_line": {"kind": "line", "desc": "the SuperTrend value (lower band when up, upper band when down); NaN while the assigned centre is na. Stop / zone role."},
        "up_line": {"kind": "line", "desc": "st_line where close > st_line (plotted bullish line), else NaN."},
        "dn_line": {"kind": "line", "desc": "st_line where close < st_line (plotted bearish line), else NaN."},
        "buy": {"kind": "event", "desc": "direction turned from +1 to -1 (up-trend begins): green label mark and alert 'Bullish Trend Shift'. Signal role, long."},
        "sell": {"kind": "event", "desc": "direction turned from -1 to +1 (down-trend begins): red label mark and alert 'Bearish Trend Shift'. Signal role, short."},
        "vol_high_alert": {"kind": "event", "desc": "cluster became 0 (high volatility) on this bar (alert 'High Volatility')."},
        "vol_mid_alert": {"kind": "event", "desc": "cluster became 1 (medium volatility) on this bar (alert 'Medium Volatility')."},
        "vol_low_alert": {"kind": "event", "desc": "cluster became 2 (low volatility) on this bar (alert 'Low Volatility', declared twice in the script)."},
        "cluster": {"kind": "value", "desc": "index of the centre nearest to the current ATR: 0 high, 1 medium, 2 low, -1 none (all distances na). The label digit on the chart is 3 - cluster."},
        "atr": {"kind": "line", "desc": "ATR(atr_len), the 'volatility' series."},
        "assigned_centroid": {"kind": "line", "desc": "the centre value used in place of the ATR inside the SuperTrend."},
        "centroid_high": {"kind": "line", "desc": "final high-volatility centre of this bar (start guess on bars where the clustering does not run)."},
        "centroid_mid": {"kind": "line", "desc": "final medium-volatility centre."},
        "centroid_low": {"kind": "line", "desc": "final low-volatility centre."},
        "size_high": {"kind": "value", "desc": "points in the high cluster after the last pass (0 on bars without clustering); table cell."},
        "size_mid": {"kind": "value", "desc": "points in the medium cluster after the last pass."},
        "size_low": {"kind": "value", "desc": "points in the low cluster after the last pass."},
        "iterations": {"kind": "value", "desc": "number of k-means passes on this bar (0 where the clustering does not run)."},
        "atr_max": {"kind": "line", "desc": "highest ATR over train_len bars (range top for the start centres)."},
        "atr_min": {"kind": "line", "desc": "lowest ATR over train_len bars."},
    },
}


@nb.njit(cache=True)
def _ne(a, b, ieee):
    if ieee:
        return a != b
    return (a == a) and (b == b) and (a != b)


@nb.njit(cache=True)
def _cluster_bar(vol, bar, train_len, c0, c1, c2, ieee, max_iter):
    """k-means passes for one bar. Returns final centres, sizes, passes (-1 = pass limit hit)."""
    a1 = c0
    b1 = c1
    c1v = c2
    a2 = np.nan
    b2 = np.nan
    c2v = np.nan
    first = True
    sa = 0
    sb = 0
    sc = 0
    it = 0
    lab = np.zeros(train_len, dtype=np.int64)
    while first or _ne(a1, a2, ieee) or _ne(b1, b2, ieee) or _ne(c1v, c2v, ieee):
        if it >= max_iter:
            return a1, b1, c1v, sa, sb, sc, -1
        for i in range(train_len):
            v = vol[bar - i]
            d1 = abs(v - a1)
            d2 = abs(v - b1)
            d3 = abs(v - c1v)
            lab[i] = -1
            if d1 < d2 and d1 < d3:
                lab[i] = 0
            if d2 < d1 and d2 < d3:
                lab[i] = 1
            if d3 < d1 and d3 < d2:
                lab[i] = 2
        s0 = 0.0
        s1 = 0.0
        s2 = 0.0
        sa = 0
        sb = 0
        sc = 0
        for i in range(train_len):          # array order: the newest bar (i = 0) sits at index 0
            if lab[i] == 0:
                s0 += vol[bar - i]
                sa += 1
            elif lab[i] == 1:
                s1 += vol[bar - i]
                sb += 1
            elif lab[i] == 2:
                s2 += vol[bar - i]
                sc += 1
        na0 = s0 / sa if sa > 0 else np.nan
        nb0 = s1 / sb if sb > 0 else np.nan
        nc0 = s2 / sc if sc > 0 else np.nan
        a2 = a1
        b2 = b1
        c2v = c1v
        a1 = na0
        b1 = nb0
        c1v = nc0
        first = False
        it += 1
    return a1, b1, c1v, sa, sb, sc, it


@nb.njit(cache=True)
def _kmeans_all(vol, upper, lower, train_len, hp, mp, lp, ieee, min_skip, max_iter):
    n = len(vol)
    ha = np.full(n, np.nan)
    hb = np.full(n, np.nan)
    hc = np.full(n, np.nan)
    sza = np.zeros(n)
    szb = np.zeros(n)
    szc = np.zeros(n)
    its = np.zeros(n)
    cl = np.full(n, -1.0)
    asg = np.full(n, np.nan)
    for bar in range(n):
        rng = upper[bar] - lower[bar]
        g0 = lower[bar] + rng * hp
        g1 = lower[bar] + rng * mp
        g2 = lower[bar] + rng * lp
        a, b, c = g0, g1, g2
        v = vol[bar]
        if v == v and v > 0.0 and bar >= train_len - 1:
            a, b, c, sa, sb, sc, it = _cluster_bar(vol, bar, train_len, g0, g1, g2, ieee, max_iter)
            if it < 0:
                raise ValueError("k-means pass limit reached")
            sza[bar] = sa
            szb[bar] = sb
            szc[bar] = sc
            its[bar] = it
        ha[bar] = a
        hb[bar] = b
        hc[bar] = c
        d0 = abs(v - a)
        d1 = abs(v - b)
        d2 = abs(v - c)
        m = np.nan
        anynan = False
        for d in (d0, d1, d2):
            if d != d:
                anynan = True
            elif m != m or d < m:
                m = d
        if anynan and not min_skip:
            m = np.nan
        k = -1
        if m == m:
            if d0 == m:
                k = 0
            elif d1 == m:
                k = 1
            elif d2 == m:
                k = 2
        cl[bar] = k
        if k == 0:
            asg[bar] = a
        elif k == 1:
            asg[bar] = b
        elif k == 2:
            asg[bar] = c
    return ha, hb, hc, sza, szb, szc, its, cl, asg


@nb.njit(cache=True)
def _st_loop(h, l, c, atrv, factor):
    n = len(c)
    st = np.full(n, np.nan)
    dr = np.full(n, np.nan)
    lo = np.full(n, np.nan)
    up = np.full(n, np.nan)
    for i in range(n):
        src = (h[i] + l[i]) / 2.0
        ub = src + factor * atrv[i]
        lb = src - factor * atrv[i]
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
        lo[i] = lb if (lb > plb or pc < plb) else plb
        up[i] = ub if (ub < pub or pc > pub) else pub
        if pa != pa:
            d = 1.0
        elif pst == pub:
            d = -1.0 if c[i] > up[i] else 1.0
        else:
            d = 1.0 if c[i] < lo[i] else -1.0
        dr[i] = d
        st[i] = lo[i] if d == -1.0 else up[i]
    return st, dr


def compute(bars, atr_len=10, factor=3.0, train_len=100, high_pct=0.75, mid_pct=0.5, low_pct=0.25,
            na_not_equal="false", min_skips_na=True, window_na="propagate", max_iter=5000):
    """na_not_equal (ASSUMED 'false'): result of `first != second` when one side is na in the loop's stop test. 'false' = any comparison with na is false (the base convention); 'ieee' = true
    (then the loop cannot stop while a centre is na and the call raises once max_iter passes are used, which on the platform would be a loop-time error).
    min_skips_na (ASSUMED True): the minimum of the three distances ignores na entries; False = a single na makes the minimum na and the cluster -1.
    window_na (ASSUMED 'propagate'): highest/lowest of the ATR over the window give na while the window holds na (the base reading); 'skip' = ignore na entries (changes bars 9..107)."""
    if na_not_equal not in ("false", "ieee") or window_na not in ("propagate", "skip"):
        raise ValueError("bad switch value")
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    vol = T.atr(h, l, c, atr_len)
    skip = window_na == "skip"
    upper = T.highest(vol, train_len, skipna=skip)
    lower = T.lowest(vol, train_len, skipna=skip)
    ha, hb, hc, sza, szb, szc, its, cl, asg = _kmeans_all(vol, upper, lower, int(train_len), float(high_pct), float(mid_pct), float(low_pct),
                                                          na_not_equal == "ieee", bool(min_skips_na), int(max_iter))
    st, dr = _st_loop(h, l, c, asg, float(factor))
    up = np.where(c > st, st, np.nan)
    dn = np.where(c < st, st, np.nan)
    cl1 = np.r_[np.nan, cl[:-1]]
    with np.errstate(invalid="ignore"):
        al = [(cl == k) & (cl1 != k) & ~np.isnan(cl1) for k in (0, 1, 2)]
    return {
        "trend": -dr, "dir_raw": dr, "st_line": st, "up_line": up, "dn_line": dn,
        "buy": T.crossunder(dr, np.zeros_like(dr)), "sell": T.crossover(dr, np.zeros_like(dr)),
        "vol_high_alert": al[0], "vol_mid_alert": al[1], "vol_low_alert": al[2],
        "cluster": cl, "atr": vol, "assigned_centroid": asg, "centroid_high": ha, "centroid_mid": hb, "centroid_low": hc,
        "size_high": sza, "size_mid": szb, "size_low": szc, "iterations": its, "atr_max": upper, "atr_min": lower,
    }
