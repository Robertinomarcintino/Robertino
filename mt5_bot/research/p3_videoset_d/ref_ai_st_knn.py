# -*- coding: utf-8 -*-
"""Reference port of the 'AI-SuperTrend (KNN machine learning)' indicator, written bar by bar from the Pine v5 source (plain Python lists; built-ins from pine_ref). Independent of ind_ai_st_knn.py.
Same keyword arguments and output keys."""
from __future__ import annotations

import math

import numpy as np

from . import pine_ref as P

NAN = float("nan")
_MA_TYPES = ("SMA", "EMA", "DEMA", "TEMA", "LSMA", "WMA", "HMA", "ZLSMA", "SMMA", "THMA")


def _isn(v):
    return v != v


def _vsub(a, b):
    return [x - y for x, y in zip(a, b)]


def _vdiv(a, b, mode):
    out = []
    for x, y in zip(a, b):
        if y == 0.0 and not _isn(y):
            out.append(NAN if mode == "na" else (NAN if (x == 0.0 or _isn(x)) else math.copysign(math.inf, x) * (1.0 if math.copysign(1.0, y) > 0 else -1.0)))
        else:
            out.append(x / y)
    return out


def _calc_ma(kind, s, ln):
    ln = max(1, int(ln))
    if kind == "SMA":
        return P.sma(s, ln)
    if kind == "EMA":
        return P.ema(s, ln)
    if kind == "DEMA":
        e1 = P.ema(s, ln)
        e1b = P.ema(e1, ln)
        return [2 * a - b for a, b in zip(e1, e1b)]
    if kind == "TEMA":
        e1 = P.ema(s, ln)
        e2 = P.ema(e1, ln)
        e3 = P.ema(e2, ln)
        return [3 * (a - b) + c for a, b, c in zip(e1, e2, e3)]
    if kind == "LSMA":
        return P.linreg(s, ln, 0)
    if kind == "WMA":
        return P.wma(s, ln)
    if kind == "HMA":
        return P.hma(s, ln)
    if kind == "ZLSMA":
        ls = P.linreg(s, ln, 0)
        sm = P.sma(s, ln)
        return [a + (a - b) for a, b in zip(ls, sm)]
    if kind == "SMMA":
        return P.rma(s, ln)
    if kind == "THMA":
        l3 = max(1, int(P.math_round([ln / 3.0])[0]))
        l2 = max(1, int(P.math_round([ln / 2.0])[0]))
        a, b, cc = P.wma(s, l3), P.wma(s, l2), P.wma(s, ln)
        return P.wma([x * 3 - y - z for x, y, z in zip(a, b, cc)], ln)
    raise ValueError("ma_type must be one of %s" % (_MA_TYPES,))


def _normalize(x, ln, dm):
    prev = P.shift(x, 1)
    m = P.sma(prev, ln)
    sd = P.stdev(prev, ln)
    den = [NAN if (_isn(v)) else max(v, 0.00001) for v in sd]
    return _vdiv([a - b for a, b in zip(x, m)], den, dm)


def compute(bars, atr_len=10, factor=2.0, k=10, learn_window=1000, stride=10, threshold=0.9, ma_type="SMA", rsi_len=20, ma_len=20, signal_len=10,
            chop_len=14, norm_window=1000, p=2.0, w=2.0, use_pca=True,
            warmup="literal", na_not_equal="false", sort_na="last", div0="na"):
    if ma_type not in _MA_TYPES:
        raise ValueError("ma_type must be one of %s" % (_MA_TYPES,))
    if na_not_equal not in ("false", "ieee") or sort_na not in ("last", "first") or div0 not in ("na", "ieee") or warmup not in ("literal", "na"):
        raise ValueError("bad switch value")
    ieee = na_not_equal == "ieee"

    def ne(a, b):
        if _isn(a) or _isn(b):
            return ieee
        return a != b

    H = [float(x) for x in bars["h"]]
    L = [float(x) for x in bars["l"]]
    C = [float(x) for x in bars["c"]]
    n = len(C)
    st, direction = P.supertrend(H, L, C, factor, atr_len)
    if warmup == "na":
        a = P.atr(H, L, C, atr_len)
        st = [NAN if _isn(a[i]) else st[i] for i in range(n)]
        direction = [NAN if _isn(a[i]) else direction[i] for i in range(n)]
    if n:
        st[0] = NAN
    target = []
    for b in range(n):
        t = -direction[b]
        for i in range(1, 6):
            prev = direction[b - i] if b - i >= 0 else NAN
            if ne(prev, direction[b]):
                t = 0.0
        target.append(t)

    def lag(x, m):
        return P.shift(x, m)

    rsi_s = P.rsi(C, rsi_len)
    rsi_m = P.rsi(lag(C, stride), rsi_len)
    rsi_l = P.rsi(lag(C, 2 * stride), rsi_len)
    ma_s = _calc_ma(ma_type, lag(C, 1), ma_len)
    ma_m = _calc_ma(ma_type, lag(C, stride + 1), ma_len)
    ma_l = _calc_ma(ma_type, lag(C, 2 * stride + 1), ma_len)
    dev_s = _vdiv(_vsub(C, ma_s), ma_s, div0)
    dev_m = _vdiv(_vsub(lag(C, stride), ma_m), ma_m, div0)
    dev_l = _vdiv(_vsub(lag(C, 2 * stride), ma_l), ma_l, div0)

    def sig_dist(f):
        mm = P.sma(lag(f, 1), signal_len)
        return _vdiv(_vsub(f, mm), mm, div0)

    sd_s, sd_m, sd_l = sig_dist(rsi_s), sig_dist(rsi_m), sig_dist(rsi_l)
    tr = P.tr(H, L, C)
    sm = P.msum(tr, chop_len)
    hh = P.highest(H, chop_len)
    ll = P.lowest(L, chop_len)
    c1 = lag(C, 1)
    chop = []
    lg_len = P.math_log10([float(chop_len)])[0]
    for i in range(n):
        hi = NAN if (_isn(hh[i]) or _isn(c1[i])) else max(hh[i], c1[i])
        lo = NAN if (_isn(ll[i]) or _isn(c1[i])) else min(ll[i], c1[i])
        ratio = _vdiv([sm[i]], [hi - lo], div0)[0]
        lg = P.math_log10([ratio])[0]
        chop.append(_vdiv([100 * lg], [lg_len], div0)[0])
    chop_m, chop_l = lag(chop, stride), lag(chop, 2 * stride)
    nw = norm_window
    z = [_normalize(v, nw, div0) for v in (rsi_s, rsi_m, rsi_l, dev_s, dev_m, dev_l, sd_s, sd_m, sd_l, chop, chop_m, chop_l)]
    rs, rm, rl, ds, dm_, dl, ss, sm_, sl, cs, cm, cl = z
    if use_pca:
        pc1 = _normalize([rs[i] + ds[i] + ss[i] * 0.5 for i in range(n)], nw, div0)
        pc2 = [v * 0.9 for v in _normalize([rm[i] + dm_[i] + sm_[i] * 0.5 for i in range(n)], nw, div0)]
        pc3 = [v * 0.8 for v in _normalize([rl[i] + dl[i] + sl[i] * 0.5 for i in range(n)], nw, div0)]
        pc4 = [v * 0.8 for v in _normalize([cs[i] + cm[i] * 0.9 + cl[i] * 0.8 for i in range(n)], nw, div0)]
    else:
        pc1, pc2, pc3, pc4 = rm, dm_, sm_, cm

    prob_up = [0.0] * n
    prob_dn = [0.0] * n
    knn_count = [0.0] * n
    size_now = 0
    for b in range(n):
        if b > nw + stride:
            distances, labels = [], []
            i = stride
            while i <= learn_window + stride:
                j = b - i
                tj = target[j] if j >= 0 else NAN
                if ne(tj, 0.0):
                    ds_ = []
                    for series in (pc1, pc2, pc3, pc4):
                        pj = series[j] if j >= 0 else NAN
                        ds_.append(abs(series[b] - pj))
                    inner = P._pow(ds_[0], p) + P._pow(ds_[1], p) + P._pow(ds_[2], p) + P._pow(ds_[3], p)
                    distances.append(P._pow(inner, 1 / p))
                    labels.append(tj)
                i += stride
            size_now = len(distances)
            if len(distances) >= k:
                if sort_na == "last":
                    keyf = lambda ix: (1 if _isn(distances[ix]) else 0, 0.0 if _isn(distances[ix]) else distances[ix])
                else:
                    keyf = lambda ix: (0 if _isn(distances[ix]) else 1, 0.0 if _isn(distances[ix]) else distances[ix])
                sorted_indices = sorted(range(len(distances)), key=keyf)       # python sort is stable
                dist_sorted = [distances[ix] for ix in sorted_indices]
                sigma = dist_sorted[min(int(k / 2), len(dist_sorted) - 1)]
                if not _isn(sigma):
                    sigma = max(sigma, 0.0001)
                su = sd = tot = 0.0
                for jj in range(k):
                    idx = sorted_indices[jj]
                    d = distances[idx]
                    lbl = labels[idx]
                    wt = P._exp(-P._pow(d, w) / (2 * P._pow(sigma, 2)))
                    if lbl == 1:
                        su += wt
                    elif lbl == -1:
                        sd += wt
                    tot += wt
                prob_up[b] = su / tot if tot > 0 else 0.0
                prob_dn[b] = sd / tot if tot > 0 else 0.0
        knn_count[b] = float(size_now)

    thr = [float(threshold)] * n
    raw_l = P.crossover(prob_up, thr)
    raw_s = P.crossover(prob_dn, thr)
    long_sig, short_sig, last_dir, major = [], [], [], []
    ld = 0
    ms = 0.0
    for i in range(n):
        lsig = ssig = False
        if raw_l[i] and ld <= 0:
            lsig = True
            ld = 1
        if raw_s[i] and ld >= 0:
            ssig = True
            ld = -1
        pd1 = direction[i - 1] if i > 0 else NAN
        pd1 = 0.0 if _isn(pd1) else pd1
        if ne(direction[i], pd1) or raw_l[i] or raw_s[i]:
            if direction[i] < 0 and ld == 1 and prob_up[i] > threshold:
                ms = direction[i] * -1
            if direction[i] > 0 and ld == -1 and prob_dn[i] > threshold:
                ms = direction[i] * -1
        long_sig.append(lsig)
        short_sig.append(ssig)
        last_dir.append(float(ld))
        major.append(ms)
    zero = [0.0] * n
    st_long = P.crossunder(direction, zero)
    st_short = P.crossover(direction, zero)
    out = {
        "major_side": major, "trend": [-d for d in direction], "last_signal_dir": last_dir, "target": target,
        "bar_bias": [1.0 if prob_up[i] > prob_dn[i] else -1.0 for i in range(n)],
        "major_long": P.crossover(major, zero), "major_short": P.crossunder(major, zero), "st_long_mark": st_long, "st_short_mark": st_short,
        "raw_long": raw_l, "raw_short": raw_s, "long_signal": long_sig, "short_signal": short_sig,
        "st_line": st, "up_line": [st[i] if major[i] == 1 else NAN for i in range(n)], "dn_line": [st[i] if major[i] == -1 else NAN for i in range(n)],
        "st_long_level": [st[i] if st_long[i] else NAN for i in range(n)], "st_short_level": [st[i] if st_short[i] else NAN for i in range(n)],
        "prob_up": prob_up, "prob_down": prob_dn,
        "bar_conf": [prob_up[i] if prob_up[i] > prob_dn[i] else prob_dn[i] for i in range(n)], "knn_count": knn_count,
        "pc1": pc1, "pc2": pc2, "pc3": pc3, "pc4": pc4,
    }
    res = {}
    for key, v in out.items():
        res[key] = np.asarray(v, dtype=bool) if key in ("major_long", "major_short", "st_long_mark", "st_short_mark", "raw_long", "raw_short", "long_signal", "short_signal") \
            else np.asarray(v, dtype=np.float64)
    return res
