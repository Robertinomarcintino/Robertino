# -*- coding: utf-8 -*-
"""Impulsive runs and their events (programme v1.33 s3y). Everything here uses closed bars only: the event at bar i is known at the close of bar i.

A run up is 1 to 3 consecutive bars that each close above their open. It starts at the first bar of an unbroken streak of such bars (decision y1: the bar before
it did not close above its open); only the first three bars of a streak can carry an event. The event is the close of the first bar at which
(close - open of the run's first bar) >= K x A, A = ATR(14) at the bar BEFORE the run. Run high = highest high from the run's first bar to the event bar;
origin = open of the run's first bar; origin zone = low of the first bar .. origin. No new event for that side until a bar has closed below its open
(a bar that closes at its open neither continues a run nor re-arms: decision y2). Runs down are the mirror (prices negated).

The functions work on the "up" view; ``views(o, h, l, c, side)`` returns the negated arrays for runs down so that the same code serves both sides."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_cz34 import features as FT

MAX_RUN = 3
KS = (2, 3)


def atr14(h, l, c):
    return FT.atr14(np.ascontiguousarray(h, np.float64), np.ascontiguousarray(l, np.float64), np.ascontiguousarray(c, np.float64))


def view(o, h, l, c, side):
    """The series as seen by a run UP: side +1 unchanged; side -1 negated (high <-> low swapped)."""
    if side > 0:
        return o, h, l, c
    return -o, -l, -h, -c


@nb.njit(cache=True)
def _events(o, h, l, c, atr, k):
    """Events of runs up for one K. Returns arrays (i_event, i_first) ."""
    n = len(o)
    ev = np.full(n, -1, np.int64)
    first = np.full(n, -1, np.int64)
    m = 0
    armed = True
    start = -1
    for i in range(n):
        bull = c[i] > o[i]
        bear = c[i] < o[i]
        if bear:
            armed = True
        if bull:
            if start < 0:
                start = i
            ln = i - start + 1
            if armed and ln <= MAX_RUN and start >= 1:
                a = atr[start - 1]
                if a == a and a > 0.0 and (c[i] - o[start]) >= k * a:
                    ev[m] = i
                    first[m] = start
                    m += 1
                    armed = False
        else:
            start = -1
    return ev[:m], first[:m]


def find_events(o, h, l, c, atr, k, side):
    """Event table of one K and one side: dict of arrays i (event bar), i0 (first bar), A, run_ext (run high for up, run low for down, in REAL prices), origin, zone_end
    (low of the first bar for up, high of the first bar for down, real prices), first_ext (same as zone_end; kept for the stop of RETEST)."""
    vo, vh, vl, vc = view(o, h, l, c, side)
    i, i0 = _events(np.ascontiguousarray(vo), np.ascontiguousarray(vh), np.ascontiguousarray(vl), np.ascontiguousarray(vc), atr, float(k))
    A = atr[i0 - 1] if len(i) else np.zeros(0)
    run_ext = np.array([vh[a:b + 1].max() for a, b in zip(i0, i)]) if len(i) else np.zeros(0)
    sgn = float(side)
    return {"i": i, "i0": i0, "A": A, "run_ext": sgn * run_ext, "origin": o[i0] if len(i) else np.zeros(0), "zone_end": (l[i0] if side > 0 else h[i0]) if len(i) else np.zeros(0),
            "side": np.full(len(i), side, np.int64), "K": np.full(len(i), k, np.int64)}
