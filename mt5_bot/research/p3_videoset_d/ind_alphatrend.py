# -*- coding: utf-8 -*-
"""Fast port of the 'AlphaTrend' overlay (Pine version 5): a stepping line that follows low - k*range while the money-flow test is bullish and high + k*range otherwise, never moving against
the previous value; crossings of the line with its own 2-bar-old copy give the Buy / Sell marks. Engineering rebuild only: no strategy, no result.

Volume: the default branch uses the money flow index of hlc3, which needs volume (tick volume here). The switch `no_volume=True` uses the RSI of the source instead (as the script's own switch).
"""
from __future__ import annotations

import numba as nb
import numpy as np

from . import pine_ta as ta

META = {
    "name": "AlphaTrend",
    "author": "KivancOzbilgic (publication handle)",
    "source_file": "/home/user/owner_private/indicators/videos/alphatrend__KivancOzbilgic__v3.0.pine",
    "source_sha256": "04fa48af113037b86212c5e614d4767c63a4b03473c50263f878f9d63c3752cd",
    "pine_version": 5,
    "defaults": {"coeff": 1.0, "period": 14, "no_volume": False, "show_signals": True},
    "outputs": {
        "alphatrend": {"kind": "line", "desc": "the AlphaTrend line (blue); NaN until bar `period` (the range needs the true range, which is na on bar 0); can be 0.0 for a stretch at the start (see open points)"},
        "alphatrend_lag2": {"kind": "line", "desc": "the line shifted by 2 bars (red); the Buy / Sell crossings are between the two lines; zone role (trailing level)"},
        "range_sma": {"kind": "value", "desc": "average of the true range over `period` bars (sma of the na-on-bar-0 true range), the width used for the line"},
        "flow_index": {"kind": "value", "desc": "the score deciding the side: money flow index of hlc3 (default) or RSI of the source (no_volume=True); >= 50 puts the line below the price"},
        "flow_up": {"kind": "value", "desc": "1 if flow_index >= 50 (line follows low - k*range), else 0 (also 0 while flow_index is na)"},
        "trend": {"kind": "side", "desc": "fill colour state: +1 green (line above its 2-bar-old copy, or equal and the 1-bar-old line above the 3-bar-old one), -1 maroon; 0 where the fill is not drawn (line or its lag-2 copy is na); direction role"},
        "buy_cross": {"kind": "event", "desc": "AlphaTrend crosses over its 2-bar-old copy (before the script's label filter)"},
        "sell_cross": {"kind": "event", "desc": "AlphaTrend crosses under its 2-bar-old copy (before the script's label filter)"},
        "buy_label": {"kind": "event", "desc": "BUY label: buy_cross, signals shown, and the bars-since test (a sell happened after the previous buy cross, one bar later or more); signal role"},
        "sell_label": {"kind": "event", "desc": "SELL label: mirror of buy_label; signal role"},
        "buy_label_level": {"kind": "line", "desc": "price at which the BUY label sits (lag-2 line * 0.9999) on a buy_label bar, else NaN"},
        "sell_label_level": {"kind": "line", "desc": "price at which the SELL label sits (lag-2 line * 1.0001) on a sell_label bar, else NaN"},
        "alert_buy": {"kind": "event", "desc": "alert 'Potential BUY': buy_cross and the bars-since test (no show switch)"},
        "alert_sell": {"kind": "event", "desc": "alert 'Potential SELL'"},
        "alert_buy_conf": {"kind": "event", "desc": "alert 'Confirmed BUY': the previous bar's buy_cross with the previous bar's bars-since value compared to the CURRENT sell counter (as written); fires one bar after the cross"},
        "alert_sell_conf": {"kind": "event", "desc": "alert 'Confirmed SELL' (mirror)"},
        "alert_price_cross": {"kind": "event", "desc": "alert: close crosses the line in either direction"},
        "alert_candle_over": {"kind": "event", "desc": "alert: low crosses over the line (whole candle above)"},
        "alert_candle_under": {"kind": "event", "desc": "alert: high crosses under the line (whole candle below)"},
        "alert_price_cross_c": {"kind": "event", "desc": "alert 'after bar close': the same crossing test as alert_price_cross on the previous bar's close and line"},
        "alert_candle_over_c": {"kind": "event", "desc": "alert 'after bar close': low[1] crosses over line[1]"},
        "alert_candle_under_c": {"kind": "event", "desc": "alert 'after bar close': high[1] crosses under line[1]"},
    },
}


@nb.njit(cache=True)
def _line_k(up_t, down_t, flow_up):
    n = len(up_t)
    out = np.empty(n)
    prev = np.nan
    for i in range(n):
        p = 0.0 if prev != prev else prev          # nz(previous value)
        if flow_up[i]:
            v = p if up_t[i] < p else up_t[i]
        else:
            v = p if down_t[i] > p else down_t[i]
        out[i] = v
        prev = v
    return out


def compute(bars: dict, coeff: float = 1.0, period: int = 14, no_volume: bool = False, show_signals: bool = True) -> dict:
    h = np.asarray(bars["h"], dtype=np.float64)
    l = np.asarray(bars["l"], dtype=np.float64)
    c = np.asarray(bars["c"], dtype=np.float64)
    v = np.asarray(bars["v"], dtype=np.float64)
    rng = ta.sma(ta.tr(h, l, c, False), period)
    up_t = l - rng * coeff
    down_t = h + rng * coeff
    if no_volume:
        flow = ta.rsi(c, period)
    else:
        flow = ta.mfi(ta.hlc3(h, l, c), v, period)
    with np.errstate(invalid="ignore"):
        flow_up = flow >= 50.0
    at = _line_k(up_t, down_t, flow_up)
    at2, at1, at3 = ta.shift(at, 2), ta.shift(at, 1), ta.shift(at, 3)
    with np.errstate(invalid="ignore"):
        green = np.where(at > at2, True, np.where(at < at2, False, at1 > at3))
    trend = np.where(np.isnan(at) | np.isnan(at2), 0.0, np.where(green, 1.0, -1.0))
    buy = ta.crossover(at, at2)
    sell = ta.crossunder(at, at2)
    k1, k2 = ta.barssince(buy), ta.barssince(sell)
    o1, o2 = ta.barssince(ta.shift(buy, 1, False)), ta.barssince(ta.shift(sell, 1, False))
    with np.errstate(invalid="ignore"):
        gate_b = o1 > k2
        gate_s = o2 > k1
        gate_b_prev = ta.shift(o1, 1) > k2          # O1[1] > K2: only O1 is shifted, as written
        gate_s_prev = ta.shift(o2, 1) > k1
    buy_label = buy & bool(show_signals) & gate_b
    sell_label = sell & bool(show_signals) & gate_s
    cl1, lo1, hi1, at_1 = ta.shift(c, 1), ta.shift(l, 1), ta.shift(h, 1), ta.shift(at, 1)
    return {
        "alphatrend": at, "alphatrend_lag2": at2, "range_sma": rng, "flow_index": flow, "flow_up": flow_up.astype(float), "trend": trend,
        "buy_cross": buy, "sell_cross": sell, "buy_label": buy_label, "sell_label": sell_label,
        "buy_label_level": np.where(buy_label, at2 * 0.9999, np.nan), "sell_label_level": np.where(sell_label, at2 * 1.0001, np.nan),
        "alert_buy": buy & gate_b, "alert_sell": sell & gate_s,
        "alert_buy_conf": ta.shift(buy, 1, False) & gate_b_prev, "alert_sell_conf": ta.shift(sell, 1, False) & gate_s_prev,
        "alert_price_cross": ta.cross(c, at), "alert_candle_over": ta.crossover(l, at), "alert_candle_under": ta.crossunder(h, at),
        "alert_price_cross_c": ta.cross(cl1, at_1), "alert_candle_over_c": ta.crossover(lo1, at_1), "alert_candle_under_c": ta.crossunder(hi1, at_1),
    }
