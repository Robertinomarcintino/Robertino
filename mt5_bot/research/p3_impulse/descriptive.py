# -*- coding: utf-8 -*-
"""Part 1 (descriptive, part A only, not counted): how often and how far price retraces after an event, against how far it falls anyway (programme v1.33 s3y).

Everything is computed in the "up" view (runs down are negated). For an event at bar i: run high R, origin O, D = R - O, level_r = R - r x D for r in
38.2%, 50%, 61.8%, 100%. Within H = 8, 16, 32, 64 bars after the event (bars i+1 .. i+H):
 reach_all    : some bar's low <= level_r.
 reach_before : the first such bar k comes strictly before the first bar whose high exceeds R + 0.5 A (a bar that does both counts as NOT before: the order inside a
                bar is unknown, decision y3).
 bars         : k - i of the first reaching bar.
 excess       : largest (high - R) / A (not below 0) over bars i+1 .. min(k, i+H) (to i+H when the level is not reached).
Control (decision y4): non-event bars j of the same instrument, in part A, in the same UTC hour window as the event bar, any bar that is not an event bar of that side
(either K); the fall of cases = (close_j - lowest low of bars j+1..j+H) / A_j with A_j = ATR(14) at bar j; the control share for an event is the share of control
bars whose fall is >= the number of A that the event's price has to fall to reach the level: (close_i - level_r) / A of the event."""
from __future__ import annotations

import numba as nb
import numpy as np

LEVELS = (0.382, 0.5, 0.618, 1.0)
HORIZONS = (8, 16, 32, 64)
WINDOWS = ((0, 7), (7, 13), (13, 19), (19, 24))
WINDOW_NAMES = ("00-06", "07-12", "13-18", "19-23")
EXCEED_A = 0.5


def hour_window(hours):
    h = np.asarray(hours)
    return np.where(h < 7, 0, np.where(h < 13, 1, np.where(h < 19, 2, 3))).astype(np.int64)


@nb.njit(cache=True)
def _retrace(vh, vl, vc, i_ev, R, O, A, levels, hmax, exc_a):
    m = len(i_ev)
    nl = len(levels)
    n = len(vh)
    reach = np.full((m, nl), -1, np.int64)
    exc_reach = np.zeros((m, nl))
    exc_h = np.zeros((m, 4))
    e_bar = np.full(m, -1, np.int64)
    for s in range(m):
        i = i_ev[s]
        D = R[s] - O[s]
        mx = 0.0
        last = min(i + hmax, n - 1)
        for k in range(i + 1, last + 1):
            x = (vh[k] - R[s]) / A[s]
            if x > mx:
                mx = x
            if e_bar[s] < 0 and vh[k] > R[s] + exc_a * A[s]:
                e_bar[s] = k - i
            for q in range(nl):
                if reach[s, q] < 0 and vl[k] <= R[s] - levels[q] * D:
                    reach[s, q] = k - i
                    exc_reach[s, q] = mx
            b = k - i
            if b == 8:
                exc_h[s, 0] = mx
            elif b == 16:
                exc_h[s, 1] = mx
            elif b == 32:
                exc_h[s, 2] = mx
            elif b == 64:
                exc_h[s, 3] = mx
    return reach, exc_reach, exc_h, e_bar


@nb.njit(cache=True)
def _falls(vl, vc, A, hmax_list, out):
    """out[j, q] = (close_j - min low of bars j+1..j+H_q) / A_j; NaN where the window runs past the data or A is undefined."""
    n = len(vl)
    for j in range(n):
        a = A[j]
        mn = np.inf
        qi = 0
        for b in range(1, hmax_list[len(hmax_list) - 1] + 1):
            k = j + b
            if k >= n:
                break
            if vl[k] < mn:
                mn = vl[k]
            if b == hmax_list[qi]:
                out[j, qi] = (vc[j] - mn) / a if (a == a and a > 0.0) else np.nan
                qi += 1
                if qi >= len(hmax_list):
                    break


def control_tables(vl, vc, atr, win_of_bar, eligible):
    """sorted fall arrays per (window, horizon) over the eligible control bars."""
    n = len(vl)
    out = np.full((n, len(HORIZONS)), np.nan)
    _falls(np.ascontiguousarray(vl), np.ascontiguousarray(vc), atr, np.array(HORIZONS, np.int64), out)
    tabs = {}
    for w in range(4):
        m = eligible & (win_of_bar == w)
        for q in range(len(HORIZONS)):
            v = out[m, q]
            tabs[(w, q)] = np.sort(v[np.isfinite(v)])
    return tabs


def retrace_table(vh, vl, vc, ev, tabs, win_ev):
    """Per-event arrays: reach_all / reach_before / bars / excess / control share for every (horizon, level); a dict of arrays shaped (events,)."""
    i, R, O, A = ev["i"], ev["R"], ev["O"], ev["A"]
    reach, exc_reach, exc_h, e_bar = _retrace(vh, vl, vc, i.astype(np.int64), R, O, A, np.array(LEVELS), HORIZONS[-1], EXCEED_A)
    out = {}
    D = R - O
    for q, H in enumerate(HORIZONS):
        for r, lev in enumerate(LEVELS):
            k = reach[:, r]
            ra = (k > 0) & (k <= H)
            rb = ra & ((e_bar < 0) | (e_bar > k))
            exc = np.where(ra, exc_reach[:, r], exc_h[:, q])
            X = (vc[i] - (R - lev * D)) / A
            ctrl = np.full(len(i), np.nan)
            for w in range(4):
                m = win_ev == w
                if not m.any():
                    continue
                tb = tabs[(w, q)]
                if len(tb):
                    ctrl[m] = (len(tb) - np.searchsorted(tb, X[m], side="left")) / len(tb)
            tag = "%d_%d" % (H, int(round(lev * 1000)))
            out["all_" + tag] = ra
            out["before_" + tag] = rb
            out["bars_" + tag] = np.where(ra, k, -1)
            out["exc_" + tag] = exc
            out["ctrl_" + tag] = ctrl
    return out
