# -*- coding: utf-8 -*-
"""Fast port of the 'AI-SuperTrend (KNN machine learning)' indicator (Pine v5, source in the private folder). Engineering rebuild only.

Logic (own words): the built-in SuperTrend gives a direction; the label of a past bar is minus that direction, set to 0 when the direction was not constant over the bar and its previous five
bars. Per bar, four z-scored features (three RSI / moving-average / RSI-signal triples at lags 0, stride, 2*stride, plus three choppiness values; optionally compressed to four "components")
are compared with the same four numbers at stored past bars (every stride-th bar back, from stride to learn_window+stride) by a Minkowski distance; the k nearest labelled neighbours vote with a
Gaussian weight (width = the distance of the (k/2)-th sorted neighbour). The up / down probabilities drive a crossover of a confidence threshold; a lasting state ("major side") is set when a
SuperTrend flip or a threshold crossover agrees with the last confirmed signal direction. Marks: major long / short (changes of that state), SuperTrend flips.
"""
from __future__ import annotations

import math

import numba as nb
import numpy as np

from . import pine_ta as T

META = {
    "name": "AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels)",
    "author": "SatohK",
    "source_file": "/home/user/owner_private/indicators/videos/ai_supertrend_knn__SatohK__vNA_owner_paste.pine",
    "source_sha256": "db93a302ccbe97b8c783fa274f9fe5c36961e1fea742b29cca89186b175e3866",
    "pine_version": 5,
    "defaults": {"atr_len": 10, "factor": 2.0, "k": 10, "learn_window": 1000, "stride": 10, "threshold": 0.9, "ma_type": "SMA", "rsi_len": 20, "ma_len": 20,
                 "signal_len": 10, "chop_len": 14, "norm_window": 1000, "p": 2.0, "w": 2.0, "use_pca": True},
    "outputs": {
        "major_side": {"kind": "side", "desc": "lasting AI-confirmed trend state: +1 long, -1 short, 0 before the first confirmation (lines Up Trend / Down Trend, Major marks). Direction role."},
        "trend": {"kind": "side", "desc": "built-in SuperTrend trend: +1 up (direction -1), -1 down (direction +1)."},
        "last_signal_dir": {"kind": "side", "desc": "direction of the last gated probability signal: +1 long, -1 short, 0 none yet (internal state that gates the major side)."},
        "target": {"kind": "side", "desc": "label of the bar: -direction, or 0 when direction was not constant over the bar and its previous 5 bars (training label)."},
        "bar_bias": {"kind": "side", "desc": "bar-colour side: +1 when prob_up > prob_down (bull gradient), else -1 (bear gradient)."},
        "major_long": {"kind": "event", "desc": "major side crossed above 0 (mark 'Major Long', alerts 'Long' and 'Signal'). Signal role, long."},
        "major_short": {"kind": "event", "desc": "major side crossed below 0 (mark 'Major Short', alerts 'Short' and 'Signal'). Signal role, short."},
        "st_long_mark": {"kind": "event", "desc": "SuperTrend direction turned to up (circle at the line, label with the up probability). Signal role, long."},
        "st_short_mark": {"kind": "event", "desc": "SuperTrend direction turned to down (circle at the line, label with the down probability). Signal role, short."},
        "raw_long": {"kind": "event", "desc": "up probability crossed above the threshold (before the last-direction gate)."},
        "raw_short": {"kind": "event", "desc": "down probability crossed above the threshold (before the last-direction gate)."},
        "long_signal": {"kind": "event", "desc": "raw long accepted by the gate (last signal direction was not long). Internal flag, not plotted by the script."},
        "short_signal": {"kind": "event", "desc": "raw short accepted by the gate. Internal flag, not plotted by the script."},
        "st_line": {"kind": "line", "desc": "SuperTrend line of the built-in (NaN on the first bar). Stop / zone role."},
        "up_line": {"kind": "line", "desc": "st_line where major_side == +1 (plotted 'Up Trend'), else NaN."},
        "dn_line": {"kind": "line", "desc": "st_line where major_side == -1 (plotted 'Down Trend'), else NaN."},
        "st_long_level": {"kind": "line", "desc": "st_line on the bar of an st_long_mark, else NaN (circle position)."},
        "st_short_level": {"kind": "line", "desc": "st_line on the bar of an st_short_mark, else NaN."},
        "prob_up": {"kind": "value", "desc": "weighted share of up labels among the k nearest neighbours (0.0 where the vote does not run)."},
        "prob_down": {"kind": "value", "desc": "weighted share of down labels among the k nearest neighbours."},
        "bar_conf": {"kind": "value", "desc": "the larger of prob_up / prob_down by the colour rule (the value that drives the bar-colour gradient)."},
        "knn_count": {"kind": "value", "desc": "size of the neighbour list of the last bar on which the vote ran (0 before)."},
        "pc1": {"kind": "value", "desc": "feature 1 (component 1 with PCA on, medium RSI z-score with PCA off)."},
        "pc2": {"kind": "value", "desc": "feature 2."},
        "pc3": {"kind": "value", "desc": "feature 3."},
        "pc4": {"kind": "value", "desc": "feature 4."},
    },
}

_MA_TYPES = ("SMA", "EMA", "DEMA", "TEMA", "LSMA", "WMA", "HMA", "ZLSMA", "SMMA", "THMA")


def _div(a, b, mode):
    if mode == "na":
        return T.div(a, b)
    with np.errstate(all="ignore"):
        return np.asarray(a, dtype=np.float64) / np.asarray(b, dtype=np.float64)


def _calc_ma(kind, s, ln):
    ln = max(1, int(ln))
    if kind == "SMA":
        return T.sma(s, ln)
    if kind == "EMA":
        return T.ema(s, ln)
    if kind == "DEMA":
        e1 = T.ema(s, ln)
        return 2 * e1 - T.ema(e1, ln)
    if kind == "TEMA":
        e1 = T.ema(s, ln)
        e2 = T.ema(e1, ln)
        return 3 * (e1 - e2) + T.ema(e2, ln)
    if kind == "LSMA":
        return T.linreg(s, ln, 0)
    if kind == "WMA":
        return T.wma(s, ln)
    if kind == "HMA":
        return T.hma(s, ln)
    if kind == "ZLSMA":
        ls = T.linreg(s, ln, 0)
        return ls + (ls - T.sma(s, ln))
    if kind == "SMMA":
        return T.rma(s, ln)
    if kind == "THMA":
        l3 = max(1, int(T.math_round(np.array([ln / 3.0]))[0]))
        l2 = max(1, int(T.math_round(np.array([ln / 2.0]))[0]))
        return T.wma(T.wma(s, l3) * 3 - T.wma(s, l2) - T.wma(s, ln), ln)
    raise ValueError("ma_type must be one of %s" % (_MA_TYPES,))


def _normalize(x, ln, dm):
    x = np.asarray(x, dtype=np.float64)
    prev = T.shift(x, 1)
    m = T.sma(prev, ln)
    sd = T.stdev(prev, ln)
    return _div(x - m, T.math_max(sd, np.full(len(x), 0.00001)), dm)


def _chop(h, l, c, ln, dm):
    num = T.msum(T.tr(h, l, c), ln)
    den = T.math_max(T.highest(h, ln), T.shift(c, 1)) - T.math_min(T.lowest(l, ln), T.shift(c, 1))
    return _div(100 * T.math_log10(_div(num, den, dm)), np.full(len(c), T.math_log10(np.array([float(ln)]))[0]), dm)


@nb.njit(cache=True)
def _less(a, b, na_last):
    an = a != a
    bn = b != b
    if an and bn:
        return False
    if an:
        return not na_last
    if bn:
        return na_last
    return a < b


@nb.njit(cache=True)
def _knn(pc1, pc2, pc3, pc4, target, learn, stride, k, p, w, thr_bar, na_last, ieee):
    n = len(pc1)
    pu = np.zeros(n)
    pdn = np.zeros(n)
    cnt = np.zeros(n)
    last_cnt = 0.0
    maxm = learn // stride + 2
    dist = np.empty(maxm)
    lab = np.empty(maxm)
    order = np.empty(maxm, dtype=np.int64)
    for b in range(n):
        if b > thr_bar:
            m = 0
            i = stride
            while i <= learn + stride:
                j = b - i
                t = target[j] if j >= 0 else np.nan
                if (t != 0.0) if (ieee or t == t) else False:
                    a1 = pc1[j] if j >= 0 else np.nan
                    a2 = pc2[j] if j >= 0 else np.nan
                    a3 = pc3[j] if j >= 0 else np.nan
                    a4 = pc4[j] if j >= 0 else np.nan
                    d1 = abs(pc1[b] - a1)
                    d2 = abs(pc2[b] - a2)
                    d3 = abs(pc3[b] - a3)
                    d4 = abs(pc4[b] - a4)
                    dist[m] = (d1 ** p + d2 ** p + d3 ** p + d4 ** p) ** (1.0 / p)
                    lab[m] = t
                    m += 1
                i += stride
            last_cnt = float(m)
            if m >= k:
                # stable insertion sort of the indices by distance
                for a in range(m):
                    key = a
                    pos = a
                    while pos > 0 and _less(dist[key], dist[order[pos - 1]], na_last):
                        order[pos] = order[pos - 1]
                        pos -= 1
                    order[pos] = key
                sidx = min(int(k / 2), m - 1)
                sigma = dist[order[sidx]]
                if sigma == sigma:
                    sigma = max(sigma, 0.0001)
                su = 0.0
                sd = 0.0
                tot = 0.0
                for jj in range(k):
                    idx = order[jj]
                    d = dist[idx]
                    lb = lab[idx]
                    wt = np.exp(-(d ** w) / (2 * sigma ** 2.0))
                    if lb == 1.0:
                        su += wt
                    elif lb == -1.0:
                        sd += wt
                    tot += wt
                pu[b] = su / tot if tot > 0 else 0.0
                pdn[b] = sd / tot if tot > 0 else 0.0
        cnt[b] = last_cnt
    return pu, pdn, cnt


def compute(bars, atr_len=10, factor=2.0, k=10, learn_window=1000, stride=10, threshold=0.9, ma_type="SMA", rsi_len=20, ma_len=20, signal_len=10,
            chop_len=14, norm_window=1000, p=2.0, w=2.0, use_pca=True,
            warmup="literal", na_not_equal="false", sort_na="last", div0="na"):
    """warmup (ASSUMED 'literal'): passed to pine_ta.supertrend; 'literal' = direction is 1 from bar 0 on, 'na' = direction and line are na while the ATR is na.
    na_not_equal (ASSUMED 'false'): result of `a != b` when a side is na (label test `target[i] != 0`, the five-bar direction test, the direction-change test): 'false' = comparison with na is false,
    'ieee' = true. sort_na (ASSUMED 'last'): where na distances go in array.sort / sort_indices (ascending): 'last' or 'first'; ties keep their original order (stable, ASSUMED).
    div0 (ASSUMED 'na'): float division by zero gives na ('na') or +-inf / nan as IEEE ('ieee')."""
    if ma_type not in _MA_TYPES:
        raise ValueError("ma_type must be one of %s" % (_MA_TYPES,))
    if na_not_equal not in ("false", "ieee") or sort_na not in ("last", "first") or div0 not in ("na", "ieee") or warmup not in ("literal", "na"):
        raise ValueError("bad switch value")
    h, l, c = (np.asarray(bars[x], dtype=np.float64) for x in ("h", "l", "c"))
    n = len(c)
    ieee = na_not_equal == "ieee"
    st, direction = T.supertrend(h, l, c, factor, atr_len, warmup=warmup)
    if n:
        st[0] = np.nan
    target = -direction
    with np.errstate(invalid="ignore"):
        for i in range(1, 6):
            prev = T.shift(direction, i)
            if ieee:
                chg = prev != direction
            else:
                chg = prev != direction
                chg &= ~(np.isnan(prev) | np.isnan(direction))
            target = np.where(chg, 0.0, target)

    s_m, s_l = stride, 2 * stride
    c1 = T.shift(c, 1)
    rsi_s = T.rsi(c, rsi_len)
    rsi_m = T.rsi(T.shift(c, s_m), rsi_len)
    rsi_l = T.rsi(T.shift(c, s_l), rsi_len)
    ma_s = _calc_ma(ma_type, c1, ma_len)
    ma_m = _calc_ma(ma_type, T.shift(c, s_m + 1), ma_len)
    ma_l = _calc_ma(ma_type, T.shift(c, s_l + 1), ma_len)
    dev_s = _div(c - ma_s, ma_s, div0)
    dev_m = _div(T.shift(c, s_m) - ma_m, ma_m, div0)
    dev_l = _div(T.shift(c, s_l) - ma_l, ma_l, div0)

    def sig_dist(f):
        mm = T.sma(T.shift(f, 1), signal_len)
        return _div(f - mm, mm, div0)

    sd_s, sd_m, sd_l = sig_dist(rsi_s), sig_dist(rsi_m), sig_dist(rsi_l)
    chop = _chop(h, l, c, chop_len, div0)
    chop_s, chop_m, chop_l = chop, T.shift(chop, s_m), T.shift(chop, s_l)
    nw = norm_window
    z = {nm: _normalize(v, nw, div0) for nm, v in (("rs", rsi_s), ("rm", rsi_m), ("rl", rsi_l), ("ds", dev_s), ("dm", dev_m), ("dl", dev_l),
                                                  ("ss", sd_s), ("sm", sd_m), ("sl", sd_l), ("cs", chop_s), ("cm", chop_m), ("cl", chop_l))}
    if use_pca:
        pc1 = _normalize(z["rs"] + z["ds"] + z["ss"] * 0.5, nw, div0)
        pc2 = _normalize(z["rm"] + z["dm"] + z["sm"] * 0.5, nw, div0) * 0.9
        pc3 = _normalize(z["rl"] + z["dl"] + z["sl"] * 0.5, nw, div0) * 0.8
        pc4 = _normalize(z["cs"] + z["cm"] * 0.9 + z["cl"] * 0.8, nw, div0) * 0.8
    else:
        pc1, pc2, pc3, pc4 = z["rm"], z["dm"], z["sm"], z["cm"]

    pu, pdn, cnt = _knn(pc1, pc2, pc3, pc4, target, int(learn_window), int(stride), int(k), float(p), float(w), int(norm_window + stride),
                        sort_na == "last", ieee)

    raw_l = T.crossover(pu, np.full(n, float(threshold)))
    raw_s = T.crossover(pdn, np.full(n, float(threshold)))
    long_sig = np.zeros(n, dtype=bool)
    short_sig = np.zeros(n, dtype=bool)
    last_dir = np.zeros(n)
    major = np.zeros(n)
    ld = 0
    ms = 0.0
    for i in range(n):
        if raw_l[i] and ld <= 0:
            long_sig[i] = True
            ld = 1
        if raw_s[i] and ld >= 0:
            short_sig[i] = True
            ld = -1
        d = direction[i]
        pd1 = direction[i - 1] if i > 0 else np.nan
        pd1 = 0.0 if pd1 != pd1 else pd1
        if (d != pd1 if (ieee or d == d) else False) or raw_l[i] or raw_s[i]:
            if d < 0 and ld == 1 and pu[i] > threshold:
                ms = -d
            if d > 0 and ld == -1 and pdn[i] > threshold:
                ms = -d
        last_dir[i] = ld
        major[i] = ms
    zero = np.zeros(n)
    st_long = T.crossunder(direction, zero)
    st_short = T.crossover(direction, zero)
    up_gt = pu > pdn
    return {
        "major_side": major, "trend": -direction, "last_signal_dir": last_dir, "target": target, "bar_bias": np.where(up_gt, 1.0, -1.0),
        "major_long": T.crossover(major, zero), "major_short": T.crossunder(major, zero), "st_long_mark": st_long, "st_short_mark": st_short,
        "raw_long": raw_l, "raw_short": raw_s, "long_signal": long_sig, "short_signal": short_sig,
        "st_line": st, "up_line": np.where(major == 1, st, np.nan), "dn_line": np.where(major == -1, st, np.nan),
        "st_long_level": np.where(st_long, st, np.nan), "st_short_level": np.where(st_short, st, np.nan),
        "prob_up": pu, "prob_down": pdn, "bar_conf": np.where(up_gt, pu, pdn), "knn_count": cnt, "pc1": pc1, "pc2": pc2, "pc3": pc3, "pc4": pc4,
    }
