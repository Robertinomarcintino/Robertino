# -*- coding: utf-8 -*-
"""Second, independent port of the 'CM Ultimate MA MTF V2' overlay (Pine version 1), written from the Pine text with the script's own helper structure (hull, tema, two gd / t3 chains, a selector for
each of the two averages). Built-ins from pine_ref. Does not import the fast port. Only the chart's own bar size is ported."""
from __future__ import annotations

import math

import numpy as np

from . import pine_ref as pr

NAN = float("nan")


def _round_half_up(x):
    return int(math.floor(x + 0.5))


def compute(bars: dict, use_current_res: bool = True, length: int = 20, t3_factor: int = 7, ma_type: int = 1, smoothing: int = 2, length2: int = 50, t3_factor2: int = 7, ma_type2: int = 1,
            colour_by_direction: bool = True, colour_by_direction2: bool = True, half: str = "floor", cross_tie: str = "le") -> dict:
    if not use_current_res:
        raise NotImplementedError("the 'different time frame' setting needs security(), which is not in the base")
    n = len(bars["t"])
    src = [float(x) for x in bars["c"]]
    opn = [float(x) for x in bars["o"]]
    vol = [float(x) for x in bars["v"]]

    def halfof(m):
        return max(m // 2 if half == "floor" else _round_half_up(m / 2.0), 1)

    # first average
    hullma = pr.wma([2 * a - b for a, b in zip(pr.wma(src, halfof(length)), pr.wma(src, length))], _round_half_up(math.sqrt(length)))
    ema1 = pr.ema(src, length)
    ema2 = pr.ema(ema1, length)
    ema3 = pr.ema(ema2, length)
    tema = [3 * (ema1[i] - ema2[i]) + ema3[i] for i in range(n)]

    def gd(x, ln, fc):
        e = pr.ema(x, ln)
        ee = pr.ema(e, ln)
        return [e[i] * (1 + fc) - ee[i] * fc for i in range(len(x))]

    def t3(x, ln, fc):
        return gd(gd(gd(x, ln, fc), ln, fc), ln, fc)

    factor = t3_factor * 0.10
    til = t3(src, length, factor)
    sel = {1: None, 2: None}
    # second average
    hullma2 = pr.wma([2 * a - b for a, b in zip(pr.wma(src, halfof(length2)), pr.wma(src, length2))], _round_half_up(math.sqrt(length2)))
    sfactor = t3_factor2 * 0.10

    def sgd(x, ln, fc):
        e = pr.ema(x, ln)
        ee = pr.ema(e, ln)
        return [e[i] * (1 + fc) - ee[i] * fc for i in range(len(x))]

    def st3(x, ln, fc):
        return sgd(sgd(gd(x, ln, fc), ln, fc), ln, fc)

    stil = st3(src, length2, sfactor)

    def pick(kind, ln, tl, hm):
        if kind == 1:
            return pr.sma(src, ln)
        if kind == 2:
            return pr.ema(src, ln)
        if kind == 3:
            return pr.wma(src, ln)
        if kind == 4:
            return hm
        if kind == 5:
            return pr.vwma(src, vol, ln)
        if kind == 6:
            return pr.rma(src, ln)
        if kind == 7:
            return tema                                  # also for the second average: the first average's emas are used (as written)
        if kind == 8:
            return tl
        raise ValueError("ma type must be 1..8")

    out1 = pick(ma_type, length, til, hullma)
    out2 = pick(ma_type2, length2, stil, hullma2)
    keys = ["ma1", "ma2", "ma_dir", "ma1_color", "ma2_color", "price_cross_up_1", "price_cross_dn_1", "price_cross_up_2", "price_cross_dn_2", "ma_cross", "ma_cross_level"]
    out = {k: [] for k in keys}
    for i in range(n):
        a, b = out1[i], out2[i]
        ap, bp = pr.back(out1, i, 1), pr.back(out2, i, 1)
        ps = pr.back(out1, i, smoothing)
        ma_up = a >= ps
        ma_down = a < ps
        d = 1.0 if ma_up else (-1.0 if ma_down else 0.0)
        if cross_tie == "le":
            crossed = (a > b and ap <= bp) or (a < b and ap >= bp)
        else:
            crossed = (a > b and ap < bp) or (a < b and ap > bp)
        out["ma1"].append(a)
        out["ma2"].append(b)
        out["ma_dir"].append(d)
        out["ma1_color"].append(d if colour_by_direction else 0.0)
        out["ma2_color"].append(d if colour_by_direction2 else 0.0)
        out["price_cross_up_1"].append(opn[i] < a and src[i] > a)
        out["price_cross_dn_1"].append(opn[i] > a and src[i] < a)
        out["price_cross_up_2"].append(opn[i] < b and src[i] > b)
        out["price_cross_dn_2"].append(opn[i] > b and src[i] < b)
        out["ma_cross"].append(crossed)
        out["ma_cross_level"].append(b if crossed else NAN)
    return {k: np.array(v, dtype=float) for k, v in out.items()}
