# -*- coding: utf-8 -*-
"""Second port of the Hull Suite indicator (Pine v4), written bar by bar from the source with pine_ref. Independent of ind_hull_suite.py."""
from __future__ import annotations

import math

import numpy as np

from . import pine_ref as R


def _src(bars, src):
    if not isinstance(src, str):
        return list(map(float, src))
    O, H, L, C = (list(map(float, bars[k])) for k in ("o", "h", "l", "c"))
    f = {"close": lambda i: C[i], "open": lambda i: O[i], "high": lambda i: H[i], "low": lambda i: L[i], "hl2": lambda i: (H[i] + L[i]) / 2.0,
         "hlc3": lambda i: (H[i] + L[i] + C[i]) / 3.0, "ohlc4": lambda i: (O[i] + H[i] + L[i] + C[i]) / 4.0}[src]
    return [f(i) for i in range(len(C))]


def compute(bars, src="close", mode="Hma", length=55, length_mult=1.0, use_htf=False, frac_len="floor"):
    if use_htf:
        raise NotImplementedError("security() request; not in the base")
    if mode not in ("Hma", "Thma", "Ehma"):
        raise ValueError("bad mode")
    if frac_len not in ("floor", "round"):
        raise ValueError("bad frac_len")
    S = _src(bars, src)
    N = len(S)

    def whole(x):                           # float length -> whole length
        return max(math.floor(x) if frac_len == "floor" else math.floor(x + 0.5), 1)

    def hma(s, ln):
        return R.wma([2 * a - b for a, b in zip(R.wma(s, whole(ln / 2)), R.wma(s, ln))], whole(R._round(math.sqrt(ln))))

    def ehma(s, ln):
        return R.ema([2 * a - b for a, b in zip(R.ema(s, whole(ln / 2)), R.ema(s, ln))], whole(R._round(math.sqrt(ln))))

    def thma(s, ln):
        a, b, c = R.wma(s, whole(ln / 3)), R.wma(s, whole(ln / 2)), R.wma(s, whole(ln))
        return R.wma([a[i] * 3 - b[i] - c[i] for i in range(len(s))], whole(ln))

    ln = int(length * length_mult)
    if mode == "Hma":
        HULL = hma(S, ln)
    elif mode == "Ehma":
        HULL = ehma(S, ln)
    else:
        HULL = thma(S, ln / 2)
    M = [HULL[i] for i in range(N)]
    SH = [R.back(HULL, i, 2) for i in range(N)]
    out = {
        "mhull": M, "shull": SH,
        "hull_color": [1.0 if M[i] > SH[i] else -1.0 for i in range(N)],
        "up": R.crossover(M, SH), "down": R.crossover(SH, M),
    }
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}
