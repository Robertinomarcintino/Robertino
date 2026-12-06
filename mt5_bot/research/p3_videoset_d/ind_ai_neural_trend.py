# -*- coding: utf-8 -*-
"""Fast port of the 'AI Neural Trend Predictor' indicator (Pine v5, source in the private folder). Engineering rebuild only.

Logic (own words, despite the name there is no learning in it): a Hull average of the close, plus / minus a multiple of the ATR, forms a trailing line. While the state is up the line may only rise
(it takes the larger of its previous value and the lower band); when the close falls below it the state flips to down and the line jumps to the upper band; mirror image in the down state. The
script keeps two persistent variables (the line and the state), so the result depends on where the calculation starts (see the open points). A dashboard drawn on the last bar uses a volatility
ratio (ATR 14 over the 50-bar average true range, below 0.8 = "choppy"); the per-bar series are exposed.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "AI Neural Trend Predictor (Hull + ATR trailing line)",
    "author": "identityKa",
    "source_file": "/home/user/owner_private/indicators/videos/ai_neural_trend_predictor__identityKa__vNA_owner_paste.pine",
    "source_sha256": "04192277285e8551fbd24d66e32d97d37e68dda7b70dd896bb7e17e8efbbb07a",
    "pine_version": 5,
    "defaults": {"ai_speed": 14, "atr_len": 14, "atr_mult": 2.0},
    "outputs": {
        "ai_line": {"kind": "line", "desc": "the trailing line (plotted, green in an up state, red in a down state; na until the Hull average and the ATR exist). Stop / zone role."},
        "trend_dir": {"kind": "side", "desc": "+1 up state, -1 down state (starts +1). Direction role."},
        "buy": {"kind": "event", "desc": "state turned from -1 to +1 on this bar ('AI BUY' mark and alert). Signal role, long."},
        "sell": {"kind": "event", "desc": "state turned from +1 to -1 on this bar ('AI SELL' mark and alert). Signal role, short."},
        "volatility_ratio": {"kind": "value", "desc": "ATR(14) divided by the 50-bar SMA of the true range (the dashboard's choppiness ratio; na until bar 50)."},
        "is_choppy": {"kind": "value", "desc": "1 when the ratio is below 0.8 (dashboard 'CHOPPY / RANGING'), else 0 (also while the ratio is na)."},
        "ai_suggestion": {"kind": "side", "desc": "dashboard 'AI Suggestion': 0 'Dangerous' when choppy, else the trend state (+1 LONG, -1 SHORT). Direction / filter role."},
    },
}


def compute(bars, ai_speed=14, atr_len=14, atr_mult=2.0, hma_half="floor"):
    """hma_half (ASSUMED 'floor'): how the half length of the Hull average is made whole for an odd ai_speed (see pine_ta.hma); no effect for even values such as the default 14."""
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    n = len(c)
    smooth = T.hma(c, ai_speed, half=hma_half)
    atr_val = T.atr(h, l, c, atr_len) * atr_mult
    line = np.full(n, np.nan)
    d = np.ones(n)
    prev_line = 0.0                      # nz(line[1]) : the variable starts at 0 and na is replaced by 0
    state = 1
    for i in range(n):
        lo = smooth[i] - atr_val[i]
        up = smooth[i] + atr_val[i]
        if state == 1:
            v = float(np.maximum(prev_line, lo))
            if c[i] < v:
                state = -1
                v = up
        else:
            v = float(np.minimum(prev_line, up))
            if c[i] > v:
                state = 1
                v = lo
        line[i] = v
        d[i] = state
        prev_line = v if v == v else 0.0
    prev = T.shift(d, 1)
    ratio = T.div(T.atr(h, l, c, 14), T.sma(T.tr(h, l, c), 50))
    choppy = ratio < 0.8
    return {
        "ai_line": line, "trend_dir": d,
        "buy": (d == 1) & (prev == -1), "sell": (d == -1) & (prev == 1),
        "volatility_ratio": ratio, "is_choppy": choppy.astype(np.float64),
        "ai_suggestion": np.where(choppy, 0.0, d),
    }
