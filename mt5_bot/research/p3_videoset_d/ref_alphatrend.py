# -*- coding: utf-8 -*-
"""Second, independent port of the 'AlphaTrend' overlay (Pine version 5), bar by bar from the Pine text. Does not import the fast port. Built-ins from pine_ref (sma, tr, mfi, rsi, crossover, crossunder)."""
from __future__ import annotations

import numpy as np

from . import pine_ref as pr

NAN = float("nan")


def _gt(a, b):
    return (not (a != a)) and (not (b != b)) and a > b


def compute(bars: dict, coeff: float = 1.0, period: int = 14, no_volume: bool = False, show_signals: bool = True) -> dict:
    n = len(bars["t"])
    hi = [float(x) for x in bars["h"]]
    lo = [float(x) for x in bars["l"]]
    cl = [float(x) for x in bars["c"]]
    vo = [float(x) for x in bars["v"]]
    trv = pr.tr(hi, lo, cl, False)
    atr_ = pr.sma(trv, period)
    hlc3 = [(hi[i] + lo[i] + cl[i]) / 3.0 for i in range(n)]
    flow = pr.rsi(cl, period) if no_volume else pr.mfi(hlc3, vo, period)
    keys = ["alphatrend", "alphatrend_lag2", "range_sma", "flow_index", "flow_up", "trend", "buy_cross", "sell_cross", "buy_label", "sell_label", "buy_label_level", "sell_label_level",
            "alert_buy", "alert_sell", "alert_buy_conf", "alert_sell_conf", "alert_price_cross", "alert_candle_over", "alert_candle_under", "alert_price_cross_c", "alert_candle_over_c", "alert_candle_under_c"]
    out = {k: [] for k in keys}
    at = []                                   # AlphaTrend history
    buy_h, sell_h, o1_h, o2_h = [], [], [], []
    cnt_k1 = cnt_k2 = cnt_o1 = cnt_o2 = NAN   # barssince counters
    # crossings of the line need the whole line first for the library cross functions; so run the line recursion first
    for i in range(n):
        up_t = lo[i] - atr_[i] * coeff
        dn_t = hi[i] + atr_[i] * coeff
        prev = pr.back(at, i, 1)
        prev = 0.0 if prev != prev else prev
        if flow[i] >= 50.0:                   # na compares false
            v = prev if _gt(prev, up_t) else up_t
        else:
            v = prev if _gt(dn_t, prev) else dn_t
        at.append(v)
    at_lag = [pr.back(at, i, 2) for i in range(n)]
    cross_up = pr.crossover(at, at_lag)
    cross_dn = pr.crossunder(at, at_lag)
    c_cross = pr.cross(cl, at)
    l_over = pr.crossover(lo, at)
    h_under = pr.crossunder(hi, at)
    cl_p = [pr.back(cl, i, 1) for i in range(n)]
    at_p = [pr.back(at, i, 1) for i in range(n)]
    lo_p = [pr.back(lo, i, 1) for i in range(n)]
    hi_p = [pr.back(hi, i, 1) for i in range(n)]
    c_cross_c = pr.cross(cl_p, at_p)
    l_over_c = pr.crossover(lo_p, at_p)
    h_under_c = pr.crossunder(hi_p, at_p)
    for i in range(n):
        b, s = cross_up[i], cross_dn[i]
        b_prev = buy_h[i - 1] if i >= 1 else False
        s_prev = sell_h[i - 1] if i >= 1 else False
        # ta.barssince: 0 on a true bar, then +1 per bar, na before the first true
        cnt_k1 = 0.0 if b else (cnt_k1 + 1.0 if cnt_k1 == cnt_k1 else NAN)
        cnt_k2 = 0.0 if s else (cnt_k2 + 1.0 if cnt_k2 == cnt_k2 else NAN)
        cnt_o1 = 0.0 if b_prev else (cnt_o1 + 1.0 if cnt_o1 == cnt_o1 else NAN)
        cnt_o2 = 0.0 if s_prev else (cnt_o2 + 1.0 if cnt_o2 == cnt_o2 else NAN)
        buy_h.append(b); sell_h.append(s); o1_h.append(cnt_o1); o2_h.append(cnt_o2)
        gate_b = _gt(cnt_o1, cnt_k2)
        gate_s = _gt(cnt_o2, cnt_k1)
        o1_prev = o1_h[i - 1] if i >= 1 else NAN
        o2_prev = o2_h[i - 1] if i >= 1 else NAN
        lab_b = b and show_signals and gate_b
        lab_s = s and show_signals and gate_s
        a, a2, a1, a3 = at[i], at_lag[i], pr.back(at, i, 1), pr.back(at, i, 3)
        if _gt(a, a2):
            green = True
        elif _gt(a2, a):
            green = False
        else:
            green = _gt(a1, a3)
        out["alphatrend"].append(a)
        out["alphatrend_lag2"].append(a2)
        out["range_sma"].append(atr_[i])
        out["flow_index"].append(flow[i])
        out["flow_up"].append(1.0 if flow[i] >= 50.0 else 0.0)
        out["trend"].append(0.0 if (a != a or a2 != a2) else (1.0 if green else -1.0))
        out["buy_cross"].append(b)
        out["sell_cross"].append(s)
        out["buy_label"].append(lab_b)
        out["sell_label"].append(lab_s)
        out["buy_label_level"].append(a2 * 0.9999 if lab_b else NAN)
        out["sell_label_level"].append(a2 * 1.0001 if lab_s else NAN)
        out["alert_buy"].append(b and gate_b)
        out["alert_sell"].append(s and gate_s)
        out["alert_buy_conf"].append(b_prev and _gt(o1_prev, cnt_k2))
        out["alert_sell_conf"].append(s_prev and _gt(o2_prev, cnt_k1))
        out["alert_price_cross"].append(c_cross[i])
        out["alert_candle_over"].append(l_over[i])
        out["alert_candle_under"].append(h_under[i])
        out["alert_price_cross_c"].append(c_cross_c[i])
        out["alert_candle_over_c"].append(l_over_c[i])
        out["alert_candle_under_c"].append(h_under_c[i])
    return {k: np.array(v, dtype=float) for k, v in out.items()}
