# -*- coding: utf-8 -*-
"""Support / resistance from pivots, each pivot scored by a small logistic model (fast port). Engineering rebuild, no strategy, no result.

How the script works (own words):
 * every confirmed pivot high / low (left = right = pivot_len) becomes a candidate level; two binary features are stored: whether the RSI (period pivot_len, na -> 0) at the pivot bar is above 50
   and whether the pivot bar's body is larger than the ATR (period pivot_len) read on the CONFIRMING bar (+1 / -1);
 * the new pivot is appended to the list of all pivots BEFORE it is scored; the score is the output of one pass of online gradient steps over all earlier and the new pivot of the same side, in list
   order, starting from weights (1, 1, 1) (the bias weight is never changed), learning rate lr, label +1 if the pivot has been respected >= target_respects times so far else -1;
 * a pivot with score >= prob_threshold is a "regression" pivot: only those produce retest / break marks and are drawn;
 * on each closed bar every still-open pivot (also one created on that very bar) is tested: support: low < level and close > level = respected once more (retest mark only for regression pivots
   and only if bar_index > last retest bar + cooldown), low < level and close <= level = the pivot ends (break mark only for regression pivots); resistance mirrored with high / close.
Outputs describe the state at the end of each bar. Bar 0 of the input is the script's first bar (bar_index 0). The model is trained on every pivot since bar 0, so the scores depend on how much
history was given.
"""
from __future__ import annotations

import math

import numpy as np

from . import pine_ta as T

META = {
    "name": "Support and Resistance Logistic Regression (pivot levels scored by a logistic model)",
    "author": "fluxchart",
    "source_file": "/home/user/owner_private/indicators/videos/sr_logistic_regression__fluxchart__vNA_owner_paste.pine",
    "source_sha256": "73bbc7ff7f832a0e50f866de514c5f4b40467b2cd4c9c7d6e0beb83d0fa01707",
    "pine_version": 6,
    "defaults": {"pivot_len": 14, "target_respects": 3, "prob_threshold": 0.7, "retest_cooldown": 3, "lr": 0.008,
                 "pivot_ties": "all"},
    "outputs": {
        "sup_retest": {"kind": "event", "desc": "alert 'support retest': some regression support pivot was respected on this closed bar (low below level, close above), cooldown rule applied. Signal."},
        "sup_break": {"kind": "event", "desc": "alert 'support break': some regression support pivot ended on this bar (low below level, close not above). Signal."},
        "res_retest": {"kind": "event", "desc": "alert 'resistance retest': regression resistance pivot respected on this bar (high above level, close below). Signal."},
        "res_break": {"kind": "event", "desc": "alert 'resistance break': regression resistance pivot ended on this bar (high above level, close not below). Signal."},
        "res_new": {"kind": "event", "desc": "a pivot high was confirmed on this bar and its score reached the threshold (a resistance line is born). Signal / level birth."},
        "sup_new": {"kind": "event", "desc": "a pivot low was confirmed on this bar and its score reached the threshold (a support line is born). Signal / level birth."},
        "pivot_high": {"kind": "line", "desc": "price of the pivot high confirmed on this bar (it sits pivot_len bars back), else NaN. Level."},
        "pivot_low": {"kind": "line", "desc": "price of the pivot low confirmed on this bar (it sits pivot_len bars back), else NaN. Level."},
        "res_prob": {"kind": "value", "desc": "score (0..1) of the regression resistance born on this bar (the script stores it only when >= threshold), else NaN."},
        "sup_prob": {"kind": "value", "desc": "score (0..1) of the regression support born on this bar, else NaN."},
        "res_score_all": {"kind": "value", "desc": "score of EVERY pivot high confirmed on this bar (also below the threshold; the script does not keep it). Not available in the output-only copy."},
        "sup_score_all": {"kind": "value", "desc": "score of EVERY pivot low confirmed on this bar. Not available in the output-only copy."},
        "sup_near": {"kind": "zone", "desc": "highest still-open regression support level (the one nearest below price) after this bar, NaN if none. Derived summary of the script's line list. Level."},
        "sup_far": {"kind": "zone", "desc": "lowest still-open regression support level after this bar, NaN if none. Derived summary."},
        "res_near": {"kind": "zone", "desc": "lowest still-open regression resistance level (nearest above price) after this bar, NaN if none. Derived summary."},
        "res_far": {"kind": "zone", "desc": "highest still-open regression resistance level after this bar, NaN if none. Derived summary."},
        "sup_open_n": {"kind": "value", "desc": "number of still-open regression support levels after this bar."},
        "res_open_n": {"kind": "value", "desc": "number of still-open regression resistance levels after this bar."},
    },
}


def _log(v: float) -> float:
    if v != v or v < 0:
        return float("nan")
    return -math.inf if v == 0 else math.log(v)


def _score(is_sup, rsi_b, body_b, sup_arr, xr, xb, times, n, target, lr):
    """One training pass over the pivots 0..n-1 of the same side (the new pivot is already included), then the model output for the new pivot's own features."""
    w1 = 1.0
    w2 = 1.0
    res = 0.0
    for j in range(n):
        if sup_arr[j] != is_sup:
            continue
        y = 1.0 if times[j] >= target else -1.0
        e = math.exp(-(1.0 + w1 * xr[j] + w2 * xb[j]))
        p = 1.0 / (1.0 + e)
        loss = -y * _log(p) - (1 - y) * _log(1 - p)
        w1 -= lr * (p + loss) * xr[j]
        w2 -= lr * (p + loss) * xb[j]
        e2 = math.exp(-(1.0 + w1 * rsi_b + w2 * body_b))
        res = 1.0 / (1.0 + e2)
    return res


def compute(bars: dict, pivot_len: int = 14, target_respects: int = 3, prob_threshold: float = 0.7, retest_cooldown: int = 3,
            lr: float = 0.008, pivot_ties: str = "all") -> dict:
    o, h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("o", "h", "l", "c"))
    m = len(c)
    ph = T.pivothigh(h, pivot_len, pivot_len, pivot_ties)
    pl = T.pivotlow(l, pivot_len, pivot_len, pivot_ties)
    rsi = T.nz(T.rsi(c, pivot_len), 0.0)
    body = np.abs(c - o)
    p_rsi = T.shift(rsi, pivot_len)
    p_body = T.shift(body, pivot_len)
    atr = T.atr(h, l, c, pivot_len)

    cap = int(np.count_nonzero(~np.isnan(ph)) + np.count_nonzero(~np.isnan(pl)))
    lvl = np.zeros(cap)
    sup = np.zeros(cap, dtype=bool)
    reg = np.zeros(cap, dtype=bool)
    ended = np.zeros(cap, dtype=bool)
    xr = np.zeros(cap)
    xb = np.zeros(cap)
    times = np.zeros(cap, dtype=np.int64)
    last_rt = np.zeros(cap, dtype=np.int64)
    n = 0

    nan = np.nan
    out = {k: np.full(m, nan) for k in META["outputs"]}
    for k in ("sup_retest", "sup_break", "res_retest", "res_break", "res_new", "sup_new"):
        out[k] = np.zeros(m, dtype=bool)

    for i in range(m):
        for is_sup, pv in ((False, ph[i]), (True, pl[i])):
            if pv != pv:
                continue
            xr_i = 1.0 if p_rsi[i] > 50 else -1.0
            xb_i = 1.0 if p_body[i] > atr[i] else -1.0
            lvl[n], sup[n], xr[n], xb[n] = pv, is_sup, xr_i, xb_i
            n += 1
            s = _score(is_sup, xr_i, xb_i, sup, xr, xb, times, n, target_respects, lr)
            pre = "sup" if is_sup else "res"
            out[pre + "_score_all"][i] = s
            out["pivot_low" if is_sup else "pivot_high"][i] = pv
            if s >= prob_threshold:
                reg[n - 1] = True
                out[pre + "_new"][i] = True
                out[pre + "_prob"][i] = s
        if n:
            L = lvl[:n]
            S = sup[:n]
            act = ~ended[:n]
            R = reg[:n]
            hit_s = act & S & (l[i] < L)
            hit_r = act & ~S & (h[i] > L)
            keep_s = hit_s & (c[i] > L)
            keep_r = hit_r & (c[i] < L)
            rt = keep_s | keep_r
            ok = rt & R & (i > last_rt[:n] + retest_cooldown)
            if (ok & S).any():
                out["sup_retest"][i] = True
            if (ok & ~S).any():
                out["res_retest"][i] = True
            last_rt[:n][ok] = i
            times[:n][rt] += 1
            brk = (hit_s | hit_r) & ~rt
            if (brk & R & S).any():
                out["sup_break"][i] = True
            if (brk & R & ~S).any():
                out["res_break"][i] = True
            ended[:n][brk] = True
            op = R & ~ended[:n]
            os_ = op & S
            or_ = op & ~S
            out["sup_open_n"][i] = float(os_.sum())
            out["res_open_n"][i] = float(or_.sum())
            if os_.any():
                out["sup_near"][i] = L[os_].max()
                out["sup_far"][i] = L[os_].min()
            if or_.any():
                out["res_near"][i] = L[or_].min()
                out["res_far"][i] = L[or_].max()
        else:
            out["sup_open_n"][i] = 0.0
            out["res_open_n"][i] = 0.0
    return out
