# -*- coding: utf-8 -*-
"""Reference port of the 'Machine Learning Adaptive SuperTrend' indicator, written bar by bar from the Pine v5 source with plain Python lists that behave like Pine arrays (unshift = insert at index 0).
Independent of ind_ml_adaptive_st.py. Built-ins from pine_ref. Same keyword arguments and output keys."""
from __future__ import annotations

import numpy as np

from . import pine_ref as P

NAN = float("nan")


def _isn(v):
    return v != v


def _array_avg(arr):
    # sum from index 0, divided by the size; an empty array has no average (na)
    if not arr:
        return NAN
    s = 0.0
    for x in arr:
        s = s + x
    return s / len(arr)


def _array_min(arr, skip):
    vals = [x for x in arr if not _isn(x)]
    if not skip and len(vals) != len(arr):
        return NAN
    return min(vals) if vals else NAN


def _indexof(arr, val):
    if _isn(val):
        return -1
    for j, x in enumerate(arr):
        if x == val:
            return j
    return -1


def compute(bars, atr_len=10, factor=3.0, train_len=100, high_pct=0.75, mid_pct=0.5, low_pct=0.25,
            na_not_equal="false", min_skips_na=True, window_na="propagate", max_iter=5000):
    if na_not_equal not in ("false", "ieee") or window_na not in ("propagate", "skip"):
        raise ValueError("bad switch value")
    ieee = na_not_equal == "ieee"

    def ne(a, b):
        if ieee:
            return a != b
        return (not _isn(a)) and (not _isn(b)) and a != b

    H = [float(x) for x in bars["h"]]
    L = [float(x) for x in bars["l"]]
    C = [float(x) for x in bars["c"]]
    n = len(C)
    volatility = P.atr(H, L, C, atr_len)
    skip = window_na == "skip"
    upper_s = P.highest(volatility, train_len, skip)
    lower_s = P.lowest(volatility, train_len, skip)

    out = {k: [] for k in ("trend", "dir_raw", "st_line", "up_line", "dn_line", "cluster", "atr", "assigned_centroid", "centroid_high", "centroid_mid", "centroid_low",
                           "size_high", "size_mid", "size_low", "iterations", "atr_max", "atr_min")}
    dirs, sts, clusters = [], [], []
    lowerband_hist, upperband_hist = [], []
    assigned_hist = []
    for i in range(n):
        vol = volatility[i]
        up_, lo_ = upper_s[i], lower_s[i]
        hv_g = lo_ + (up_ - lo_) * high_pct
        mv_g = lo_ + (up_ - lo_) * mid_pct
        lv_g = lo_ + (up_ - lo_) * low_pct
        iterations = 0
        size_a = size_b = size_c = 0
        amean, bmean, cmean = [hv_g], [mv_g], [lv_g]
        if (0.0 if _isn(vol) else vol) > 0 and i >= train_len - 1:
            def cont():
                ca = True if len(amean) == 1 else ne(amean[0], amean[1])
                cb = True if len(bmean) == 1 else ne(bmean[0], bmean[1])
                cc = True if len(cmean) == 1 else ne(cmean[0], cmean[1])
                return ca or cb or cc
            while cont():
                if iterations >= max_iter:
                    raise ValueError("k-means pass limit reached")
                hv, mv, lv = [], [], []
                for k in range(train_len - 1, -1, -1):
                    v = volatility[i - k]
                    e1 = abs(v - amean[0])
                    e2 = abs(v - bmean[0])
                    e3 = abs(v - cmean[0])
                    if e1 < e2 and e1 < e3:
                        hv.insert(0, v)
                    if e2 < e1 and e2 < e3:
                        mv.insert(0, v)
                    if e3 < e1 and e3 < e2:
                        lv.insert(0, v)
                amean.insert(0, _array_avg(hv))
                bmean.insert(0, _array_avg(mv))
                cmean.insert(0, _array_avg(lv))
                size_a, size_b, size_c = len(hv), len(mv), len(lv)
                iterations += 1
        hv_new, mv_new, lv_new = amean[0], bmean[0], cmean[0]
        distances = [abs(vol - hv_new), abs(vol - mv_new), abs(vol - lv_new)]
        centroids = [hv_new, mv_new, lv_new]
        cluster = _indexof(distances, _array_min(distances, min_skips_na))
        assigned = NAN if cluster == -1 else centroids[cluster]
        assigned_hist.append(assigned)
        clusters.append(cluster)

        # user-defined SuperTrend function, called once per bar
        src = (H[i] + L[i]) / 2.0
        ub = src + factor * assigned
        lb = src - factor * assigned
        plb = 0.0 if (i == 0 or _isn(lowerband_hist[i - 1])) else lowerband_hist[i - 1]
        pub = 0.0 if (i == 0 or _isn(upperband_hist[i - 1])) else upperband_hist[i - 1]
        pclose = C[i - 1] if i > 0 else NAN
        lb = lb if (lb > plb or pclose < plb) else plb
        ub = ub if (ub < pub or pclose > pub) else pub
        lowerband_hist.append(lb)
        upperband_hist.append(ub)
        pst = sts[i - 1] if i > 0 else NAN
        patr = assigned_hist[i - 1] if i > 0 else NAN
        if _isn(patr):
            d = 1
        elif pst == pub:
            d = -1 if C[i] > ub else 1
        else:
            d = 1 if C[i] < lb else -1
        st = lb if d == -1 else ub
        dirs.append(float(d))
        sts.append(st)

        out["trend"].append(float(-d))
        out["dir_raw"].append(float(d))
        out["st_line"].append(st)
        out["up_line"].append(st if C[i] > st else NAN)
        out["dn_line"].append(st if C[i] < st else NAN)
        out["cluster"].append(float(cluster))
        out["atr"].append(vol)
        out["assigned_centroid"].append(assigned)
        out["centroid_high"].append(hv_new)
        out["centroid_mid"].append(mv_new)
        out["centroid_low"].append(lv_new)
        out["size_high"].append(float(size_a))
        out["size_mid"].append(float(size_b))
        out["size_low"].append(float(size_c))
        out["iterations"].append(float(iterations))
        out["atr_max"].append(up_)
        out["atr_min"].append(lo_)
    zero = [0.0] * n
    out["buy"] = P.crossunder(dirs, zero)
    out["sell"] = P.crossover(dirs, zero)
    for key, kk in (("vol_high_alert", 0), ("vol_mid_alert", 1), ("vol_low_alert", 2)):
        out[key] = [bool(clusters[i] == kk and i > 0 and clusters[i - 1] != kk) for i in range(n)]
    return {k: np.asarray(v, dtype=np.float64 if not isinstance(v[0] if v else 0.0, bool) else bool) for k, v in out.items()}
