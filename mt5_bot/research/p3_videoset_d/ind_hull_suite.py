# -*- coding: utf-8 -*-
"""Fast port of the 'Hull Suite' indicator (Pine v4, source in the private folder). Engineering rebuild only.

Logic (own words): one Hull-type moving average (three variants by input: the classic Hull, a triple-weighted Hull, and an EMA-based Hull) of the source, length = int(length * multiplier). The
two plotted lines are the average and the average two bars earlier; the colour (and the up / down alerts) come from comparing them. The input that shows the average from a higher bar size goes
through a security request and is not in the base: NotImplementedError when switched on.
"""
from __future__ import annotations

import math

import numpy as np

from . import pine_ta as T

META = {
    "name": "Hull Suite (HMA / THMA / EHMA band)",
    "author": "InSilico",
    "source_file": "/home/user/owner_private/indicators/videos/hull_suite__InSilico__vNA_owner_paste.pine",
    "source_sha256": "7d54f854626df9b4d951ca6c5aa3cb1594b46e0e7fb68182c40392c6240ed626",
    "pine_version": 4,
    "defaults": {"src": "close", "mode": "Hma", "length": 55, "length_mult": 1.0, "use_htf": False},
    "outputs": {
        "mhull": {"kind": "line", "desc": "the Hull average of the current bar (first plotted line). Stop / zone role."},
        "shull": {"kind": "line", "desc": "the Hull average of two bars earlier (second plotted line; the band is the area between the two lines)."},
        "hull_color": {"kind": "side", "desc": "+1 green when the average is above its value two bars earlier, -1 red otherwise (also when na). The script colours the lines (and optionally the candles) with it. Direction role."},
        "up": {"kind": "event", "desc": "the first line crosses over the second (alert 'Hull trending up'). Signal role, long."},
        "down": {"kind": "event", "desc": "the second line crosses over the first (alert 'Hull trending down'). Signal role, short."},
    },
}

_SRC = ("close", "open", "high", "low", "hl2", "hlc3", "ohlc4")
_MODES = ("Hma", "Thma", "Ehma")


def _source(bars, src):
    if not isinstance(src, str):
        return np.asarray(src, dtype=np.float64)
    if src not in _SRC:
        raise ValueError("src must be one of %s" % (_SRC,))
    if src == "hl2":
        return T.hl2(bars["h"], bars["l"])
    if src == "hlc3":
        return T.hlc3(bars["h"], bars["l"], bars["c"])
    if src == "ohlc4":
        return T.ohlc4(bars["o"], bars["h"], bars["l"], bars["c"])
    return np.asarray(bars[{"close": "c", "open": "o", "high": "h", "low": "l"}[src]], dtype=np.float64)


def compute(bars, src="close", mode="Hma", length=55, length_mult=1.0, use_htf=False, frac_len="floor"):
    """frac_len (ASSUMED 'floor'): how a non-whole length such as 55/2 = 27.5 is turned into the whole length the moving-average built-ins use: 'floor' (cut) or 'round' (half up). Same switch as
    pine_ta.hma(half=...); settled by probe keys hma_c21 / hma_c55 of the base."""
    if use_htf:
        raise NotImplementedError("the higher-bar-size input goes through a security() request; not in the base. See open_points/hull_suite.md")
    if mode not in _MODES:
        raise ValueError("mode must be one of %s" % (_MODES,))
    if frac_len not in ("floor", "round"):
        raise ValueError("frac_len must be 'floor' or 'round'")
    s = _source(bars, src)

    def L(x):
        return max(int(math.floor(x)) if frac_len == "floor" else int(math.floor(x + 0.5)), 1)

    def outer(x):
        return max(int(T.math_round(np.array([math.sqrt(x)]))[0]), 1)

    n = int(length * length_mult)           # int() cuts towards zero
    if mode == "Hma":
        hull = T.wma(2 * T.wma(s, L(n / 2)) - T.wma(s, n), outer(n))
    elif mode == "Ehma":
        hull = T.ema(2 * T.ema(s, L(n / 2)) - T.ema(s, n), outer(n))
    else:
        m = n / 2                            # the variant is called with half the length (a float, e.g. 27.5)
        hull = T.wma(T.wma(s, L(m / 3)) * 3 - T.wma(s, L(m / 2)) - T.wma(s, L(m)), L(m))
    shull = T.shift(hull, 2)
    return {
        "mhull": hull, "shull": shull,
        "hull_color": np.where(hull > shull, 1.0, -1.0),
        "up": T.crossover(hull, shull), "down": T.crossover(shull, hull),
    }
