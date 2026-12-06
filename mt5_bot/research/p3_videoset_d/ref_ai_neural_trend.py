# -*- coding: utf-8 -*-
"""Second port of the AI Neural Trend Predictor (Pine v5), written bar by bar from the source with pine_ref. Independent of ind_ai_neural_trend.py."""
from __future__ import annotations

import numpy as np

from . import pine_ref as R

NAN = float("nan")


def _nz(x):
    return 0.0 if x != x else x


def compute(bars, ai_speed=14, atr_len=14, atr_mult=2.0, hma_half="floor"):
    H, L, C = (list(map(float, bars[k])) for k in ("h", "l", "c"))
    n = len(C)
    smooth = R.hma(C, ai_speed, hma_half)
    atr_rma = R.atr(H, L, C, atr_len)
    atr14 = R.atr(H, L, C, 14)
    sma_tr = R.sma(R.tr(H, L, C), 50)
    ai_line = 0.0                          # var float ai_line = 0.0
    trend_dir = 1                          # var int trend_dir = 1
    lines, dirs = [], []
    out = {k: [] for k in ("ai_line", "trend_dir", "buy", "sell", "volatility_ratio", "is_choppy", "ai_suggestion")}
    for i in range(n):
        atr_val = atr_rma[i] * atr_mult
        if trend_dir == 1:
            a, b = _nz(R.back(lines, i, 1)), smooth[i] - atr_val
            ai_line = NAN if (a != a or b != b) else max(a, b)
            if C[i] < ai_line:
                trend_dir = -1
                ai_line = smooth[i] + atr_val
        else:
            a, b = _nz(R.back(lines, i, 1)), smooth[i] + atr_val
            ai_line = NAN if (a != a or b != b) else min(a, b)
            if C[i] > ai_line:
                trend_dir = 1
                ai_line = smooth[i] - atr_val
        lines.append(ai_line)
        dirs.append(float(trend_dir))
        pd = R.back(dirs, i, 1)
        ratio = NAN if sma_tr[i] == 0 else atr14[i] / sma_tr[i]
        chop = ratio < 0.8
        out["ai_line"].append(ai_line)
        out["trend_dir"].append(float(trend_dir))
        out["buy"].append(trend_dir == 1 and pd == -1)
        out["sell"].append(trend_dir == -1 and pd == 1)
        out["volatility_ratio"].append(ratio)
        out["is_choppy"].append(1.0 if chop else 0.0)
        out["ai_suggestion"].append(0.0 if chop else float(trend_dir))
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}
