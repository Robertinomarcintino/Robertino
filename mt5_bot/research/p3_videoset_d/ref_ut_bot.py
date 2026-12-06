# -*- coding: utf-8 -*-
"""Second port of the UT Bot Alerts indicator (Pine v4), written bar by bar from the source with pine_ref. Independent of ind_ut_bot.py."""
from __future__ import annotations

import numpy as np

from . import pine_ref as R

NAN = float("nan")


def _nz(x):
    return 0.0 if x != x else x


def _max(a, b):
    return NAN if (a != a or b != b) else max(a, b)


def _min(a, b):
    return NAN if (a != a or b != b) else min(a, b)


def compute(bars, key_value=1, atr_period=10, heikin_ashi=False):
    if heikin_ashi:
        raise NotImplementedError("Heikin-Ashi input goes through a security() request; not in the base")
    H, L, C = (list(map(float, bars[k])) for k in ("h", "l", "c"))
    n = len(C)
    atr_s = R.atr(H, L, C, atr_period)
    src = C
    xs, ps = [], []
    for i in range(n):
        n_loss = key_value * atr_s[i]
        prev = _nz(R.back(xs, i, 1))
        s, s1 = src[i], R.back(src, i, 1)
        if s > prev and s1 > prev:
            v = _max(_nz(R.back(xs, i, 1)), s - n_loss)
        elif s < prev and s1 < prev:
            v = _min(_nz(R.back(xs, i, 1)), s + n_loss)
        elif s > prev:
            v = s - n_loss
        else:
            v = s + n_loss
        xs.append(v)
        if s1 < prev and s > prev:
            p = 1.0
        elif s1 > prev and s < prev:
            p = -1.0
        else:
            p = _nz(R.back(ps, i, 1))
        ps.append(p)
    em = R.ema(src, 1)
    above = R.crossover(em, xs)
    below = R.crossover(xs, em)
    buy = [src[i] > xs[i] and above[i] for i in range(n)]
    sell = [src[i] < xs[i] and below[i] for i in range(n)]
    bs = [1.0 if src[i] > xs[i] else (-1.0 if src[i] < xs[i] else 0.0) for i in range(n)]
    return {"stop": np.asarray(xs), "pos": np.asarray(ps), "bar_state": np.asarray(bs), "buy": np.asarray(buy, dtype=float), "sell": np.asarray(sell, dtype=float)}
