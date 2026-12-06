# -*- coding: utf-8 -*-
"""Second port of the pivot-level logistic-regression indicator: plain Python, bar by bar, one object per pivot, the way the script executes (written from the source, not from ind_sr_logreg.py).
Same compute() signature and keys as the fast port. Built-ins from pine_ref only."""
from __future__ import annotations

import math

from . import pine_ref as R
from .ind_sr_logreg import META  # same contract; only the logic below is independent

NAN = float("nan")


class Pivot:
    def __init__(self, is_support, level, x_rsi, x_body):
        self.is_support = is_support
        self.level = level
        self.end_index = None
        self.times_respected = 0
        self.x_rsi = x_rsi
        self.x_body = x_body
        self.by_regression = False
        self.latest_retest = 0
        self.prediction = NAN


def _lg(v):
    if v != v or v < 0:
        return NAN
    return -math.inf if v == 0 else math.log(v)


def _logistic(a, b, w0, w1, w2):
    ex = math.exp(-(w0 + w1 * a + w2 * b))
    return 1.0 / (1.0 + ex)


def _loss(y, p):
    return -y * _lg(p) - (1 - y) * _lg(1 - p)


def _predict(all_pivots, is_sup, rsi_b, body_b, target, lr):
    base, w_rsi, w_body = 1.0, 1.0, 1.0
    size = 0
    for q in all_pivots:
        if q.is_support == is_sup:
            size += 1
    res = 0.0
    if size > 0:
        for q in all_pivots:
            if q.is_support != is_sup:
                continue
            y = 1.0 if q.times_respected >= target else -1.0
            p = _logistic(q.x_rsi, q.x_body, base, w_rsi, w_body)
            ls = _loss(y, p)
            w_rsi -= lr * (p + ls) * q.x_rsi
            w_body -= lr * (p + ls) * q.x_body
            res = _logistic(rsi_b, body_b, base, w_rsi, w_body)
    return res


def compute(bars: dict, pivot_len: int = 14, target_respects: int = 3, prob_threshold: float = 0.7, retest_cooldown: int = 3,
            lr: float = 0.008, pivot_ties: str = "all") -> dict:
    O, H, L, C = ([float(v) for v in bars[k]] for k in ("o", "h", "l", "c"))
    m = len(C)
    ph = R.pivothigh(H, pivot_len, pivot_len, pivot_ties)
    pl = R.pivotlow(L, pivot_len, pivot_len, pivot_ties)
    rsi = R.nz(R.rsi(C, pivot_len), 0.0)
    body = [abs(C[i] - O[i]) for i in range(m)]
    atr = R.atr(H, L, C, pivot_len)

    allp = []
    keys = list(META["outputs"])
    out = {k: [] for k in keys}
    for i in range(m):
        row = {k: NAN for k in keys}
        for k in ("sup_retest", "sup_break", "res_retest", "res_break", "res_new", "sup_new"):
            row[k] = False
        p_rsi = R.back(rsi, i, pivot_len)
        p_body = R.back(body, i, pivot_len)
        for is_sup, pv in ((False, ph[i]), (True, pl[i])):
            if not R.isn(pv):
                xr = 1 if p_rsi > 50 else -1
                xb = 1 if p_body > atr[i] else -1
                q = Pivot(is_sup, pv, float(xr), float(xb))
                allp.append(q)
                pred = _predict(allp, is_sup, float(xr), float(xb), target_respects, lr)
                tag = "sup" if is_sup else "res"
                row[tag + "_score_all"] = pred
                row["pivot_low" if is_sup else "pivot_high"] = pv
                if pred >= prob_threshold:
                    q.by_regression = True
                    q.prediction = pred
                    row[tag + "_new"] = True
                    row[tag + "_prob"] = pred
        f_sr = f_sb = f_rr = f_rb = False
        for q in allp:
            rt = False
            br = False
            if q.end_index is None:
                if q.is_support:
                    if L[i] < q.level:
                        if C[i] > q.level:
                            if q.by_regression and i > q.latest_retest + retest_cooldown:
                                rt = True
                                q.latest_retest = i
                            q.times_respected += 1
                        else:
                            if q.by_regression:
                                br = True
                            q.end_index = i
                else:
                    if H[i] > q.level:
                        if C[i] < q.level:
                            if q.by_regression and i > q.latest_retest + retest_cooldown:
                                rt = True
                                q.latest_retest = i
                            q.times_respected += 1
                        else:
                            if q.by_regression:
                                br = True
                            q.end_index = i
            if q.is_support:
                f_sr = f_sr or rt
                f_sb = f_sb or br
            else:
                f_rr = f_rr or rt
                f_rb = f_rb or br
        row["sup_retest"], row["sup_break"], row["res_retest"], row["res_break"] = f_sr, f_sb, f_rr, f_rb
        sup_lv = [q.level for q in allp if q.by_regression and q.end_index is None and q.is_support]
        res_lv = [q.level for q in allp if q.by_regression and q.end_index is None and not q.is_support]
        row["sup_open_n"] = float(len(sup_lv))
        row["res_open_n"] = float(len(res_lv))
        if sup_lv:
            row["sup_near"], row["sup_far"] = max(sup_lv), min(sup_lv)
        if res_lv:
            row["res_near"], row["res_far"] = min(res_lv), max(res_lv)
        for k in keys:
            out[k].append(row[k])
    return out
