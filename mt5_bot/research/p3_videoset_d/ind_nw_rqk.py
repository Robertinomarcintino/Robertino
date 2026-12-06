# -*- coding: utf-8 -*-
"""Fast port of the 'Nadaraya-Watson: Rational Quadratic Kernel (Non-Repainting)' overlay (Pine version 5).

A kernel-weighted average of the source over the current and the previous `window` bars (weights fall with the distance in bars following a rational quadratic curve), computed twice with two
bandwidths; the plotted colour follows the slope of the main estimate or its crossing with the second one. Engineering rebuild only: no strategy, no result.
No library is imported by the script; the only non-numeric call is the size of a one-element array, which is 1.
"""
from __future__ import annotations

import math

import numpy as np

from . import pine_ta as ta

META = {
    "name": "Nadaraya-Watson Rational Quadratic Kernel",
    "author": "jdehorty (publication handle)",
    "source_file": "/home/user/owner_private/indicators/videos/nadaraya_watson_rqk__jdehorty__vNA_owner_paste.pine",
    "source_sha256": "b5b8f79ba25b58d36aa2e23291fa9ba203c312e1320bd213dc904d03f7e88b3f",
    "pine_version": 5,
    "defaults": {"source": "c", "bandwidth": 8.0, "rel_weight": 8.0, "start_bar": 25, "smooth_colors": False, "lag": 2},
    "outputs": {
        "yhat1": {"kind": "line", "desc": "main kernel estimate (the plotted line); NaN on the first start_bar+1 bars"},
        "yhat2": {"kind": "line", "desc": "second estimate with the bandwidth reduced by lag (not plotted, used for the smooth colour and the crossings)"},
        "trend": {"kind": "side", "desc": "plotted colour state for the chosen mode: +1 bullish colour, -1 bearish colour, 0 while the estimate is na; direction role"},
        "rate_state": {"kind": "side", "desc": "colour by slope: +1 if yhat1 > yhat1 one bar back, else -1 (0 while na); the script's default colouring"},
        "cross_state": {"kind": "side", "desc": "colour by crossing ('smooth colours'): +1 if yhat2 > yhat1, else -1 (0 while na)"},
        "bullish_change": {"kind": "event", "desc": "slope turns up: yhat1 rising now and falling one bar ago; signal role"},
        "bearish_change": {"kind": "event", "desc": "slope turns down: yhat1 falling now and rising one bar ago; signal role"},
        "bullish_cross": {"kind": "event", "desc": "yhat2 crosses over yhat1; signal role"},
        "bearish_cross": {"kind": "event", "desc": "yhat2 crosses under yhat1; signal role"},
        "alert_turn_bearish": {"kind": "event", "desc": "the script's alert titled 'Bearish Color Change' (the first of the script's two alert variables): bearish cross in smooth mode, else bearish slope change"},
        "alert_turn_bullish": {"kind": "event", "desc": "the script's alert titled 'Bullish Color Change' (the second of the script's two alert variables): bullish cross in smooth mode, else bullish slope change"},
        "alert_stream": {"kind": "value", "desc": "the script's hidden 'Alert Stream' plot: -1 on alert_turn_bullish, +1 on alert_turn_bearish, else 0 (sign is the reverse of the colour direction, as written in the source)"},
    },
}


def _kernel(x: np.ndarray, size: int, start_bar: int, bandwidth: float, rel_weight: float) -> np.ndarray:
    """sum_{i=0..size+start_bar} x[t-i]*w_i / sum w_i, accumulated in the order i = 0, 1, 2 ... (as the script's loop). NaN where any x[t-i] is NaN or does not exist."""
    n = len(x)
    top = size + start_bar
    num = np.zeros(n)
    den = 0.0
    for i in range(top + 1):
        w = math.pow(1.0 + (math.pow(i, 2) / (math.pow(bandwidth, 2) * 2.0 * rel_weight)), -rel_weight)
        num = num + ta.shift(x, i) * w            # NaN before the first i bars and wherever a value is NaN
        den += w
    return num / den


def compute(bars: dict, source: str = "c", bandwidth: float = 8.0, rel_weight: float = 8.0, start_bar: int = 25, smooth_colors: bool = False, lag: int = 2) -> dict:
    x = np.asarray(bars[source], dtype=np.float64)
    size = 1                                           # size of a one-element array
    y1 = _kernel(x, size, start_bar, bandwidth, rel_weight)
    y2 = _kernel(x, size, start_bar, bandwidth - lag, rel_weight)
    y1_1, y1_2 = ta.shift(y1, 1), ta.shift(y1, 2)
    with np.errstate(invalid="ignore"):
        was_bear = y1_2 > y1_1
        was_bull = y1_2 < y1_1
        is_bear = y1_1 > y1
        is_bull = y1_1 < y1
        bear_chg = is_bear & was_bull
        bull_chg = is_bull & was_bear
        bull_smooth = y2 > y1
    bull_x = ta.crossover(y2, y1)
    bear_x = ta.crossunder(y2, y1)
    na = np.isnan(y1)
    rate_state = np.where(na, 0.0, np.where(is_bull, 1.0, -1.0))
    cross_state = np.where(na, 0.0, np.where(bull_smooth, 1.0, -1.0))
    trend = cross_state if smooth_colors else rate_state
    a_bull = bear_x if smooth_colors else bear_chg        # first alert variable of the script (its alert is titled 'Bearish Color Change')
    a_bear = bull_x if smooth_colors else bull_chg        # second alert variable of the script (its alert is titled 'Bullish Color Change')
    stream = np.where(a_bear, -1.0, np.where(a_bull, 1.0, 0.0))
    return {
        "yhat1": y1, "yhat2": y2, "trend": trend, "rate_state": rate_state, "cross_state": cross_state,
        "bullish_change": bull_chg, "bearish_change": bear_chg, "bullish_cross": bull_x, "bearish_cross": bear_x,
        "alert_turn_bearish": a_bull, "alert_turn_bullish": a_bear, "alert_stream": stream,
    }
