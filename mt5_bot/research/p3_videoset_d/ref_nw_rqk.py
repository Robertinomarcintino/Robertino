# -*- coding: utf-8 -*-
"""Second, independent port of the Nadaraya-Watson rational quadratic kernel overlay (Pine version 5), bar by bar from the Pine text (inner loop per bar, as the script's function). Does not import the fast port."""
from __future__ import annotations

import math

import numpy as np

from . import pine_ref as pr

NAN = float("nan")


def _kernel_at(src, t, size, h, r, x0):
    cur = 0.0
    cum = 0.0
    for i in range(0, size + x0 + 1):
        y = src[t - i] if t - i >= 0 else NAN            # history before the first bar is na
        w = math.pow(1 + (math.pow(i, 2) / ((math.pow(h, 2) * 2 * r))), -r)
        cur += y * w                                     # na propagates
        cum += w
    return cur / cum


def compute(bars: dict, source: str = "c", bandwidth: float = 8.0, rel_weight: float = 8.0, start_bar: int = 25, smooth_colors: bool = False, lag: int = 2) -> dict:
    n = len(bars["t"])
    src = [float(v) for v in bars[source]]
    size = len([0.0])                                    # array.size(array.from(src))
    y1 = [_kernel_at(src, t, size, bandwidth, rel_weight, start_bar) for t in range(n)]
    y2 = [_kernel_at(src, t, size, bandwidth - lag, rel_weight, start_bar) for t in range(n)]
    bull_x = pr.crossover(y2, y1)
    bear_x = pr.crossunder(y2, y1)
    keys = ["yhat1", "yhat2", "trend", "rate_state", "cross_state", "bullish_change", "bearish_change", "bullish_cross", "bearish_cross", "alert_turn_bearish", "alert_turn_bullish", "alert_stream"]
    out = {k: [] for k in keys}
    for i in range(n):
        a, a1, a2 = y1[i], pr.back(y1, i, 1), pr.back(y1, i, 2)
        was_bear = a2 > a1
        was_bull = a2 < a1
        is_bear = a1 > a
        is_bull = a1 < a
        bear_chg = is_bear and was_bull
        bull_chg = is_bull and was_bear
        smooth_bull = y2[i] > y1[i]
        isna = a != a
        rate = 0.0 if isna else (1.0 if is_bull else -1.0)
        crs = 0.0 if isna else (1.0 if smooth_bull else -1.0)
        alert_bullish = bear_x[i] if smooth_colors else bear_chg
        alert_bearish = bull_x[i] if smooth_colors else bull_chg
        out["yhat1"].append(a)
        out["yhat2"].append(y2[i])
        out["trend"].append(crs if smooth_colors else rate)
        out["rate_state"].append(rate)
        out["cross_state"].append(crs)
        out["bullish_change"].append(bull_chg)
        out["bearish_change"].append(bear_chg)
        out["bullish_cross"].append(bull_x[i])
        out["bearish_cross"].append(bear_x[i])
        out["alert_turn_bearish"].append(alert_bullish)
        out["alert_turn_bullish"].append(alert_bearish)
        out["alert_stream"].append(-1.0 if alert_bearish else (1.0 if alert_bullish else 0.0))
    return {k: np.array(v, dtype=float) for k, v in out.items()}
