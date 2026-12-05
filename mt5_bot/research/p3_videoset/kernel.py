# -*- coding: utf-8 -*-
"""Position kernel of section 3az (numba). One kernel for V1..V4 and for the random controls / benchmark.

Conventions of the programme (s3c common parts, addendum 17): bars are bid prices; a long fills at open + spread of the entry bar (market) or at max(P, open + spread) when the ask
(high + spread) reaches the buy-stop price P; a short fills at the bid open and its stop / exit prices are asks (price + spread). The stop is checked in the entry bar as well; a bar that
opens beyond the stop exits at its open (not for the open of a bar that fills a stop order: the order was not yet live at the open), otherwise at the stop price; the stop comes before any
other exit in the same bar. No floor and no cap on the stop distance (addendum 17).

Entry types: ET_MARKET (entry at the open of bar i + 1, i = signal bar) and ET_STOP (V1: buy stop at ent_px for bar i + 1 only; long only).
Stop: sdist (in A, measured from the actual fill) when finite, else the absolute price stop_px; with stop_px a fill at or beyond the stop (no positive risk distance) is not taken (status 5).
Exit modes: XM_NONE (stop and bar limit only; random controls), XM_SIG (exit at the open of the bar after a bar whose close raised xl (long) / xs (short): V2, V3), XM_TRAIL (V1: stop raised to
ecl[k], the lowest low of the 10 bars ending at k, effective from bar k + 1), XM_V4 (exit at the close of the entry bar if (close - low) / (high - low) >= 0.5 with range > 0, else at the close of
the following bar: bar limit 2).
The bar limit exit is at the close of bar j + maxb - 1 (bid close for a long, close + spread for a short).
One position at a time: a signal whose entry bar j is at or before free_from is blocked. After an exit at the open of bar kx caused by an exit signal (reason R_XC) bar kx may be an entry bar
(reversal at the same open); after any other exit at bar kx (also a stop gap at the open) the next entry bar is kx + 1."""
from __future__ import annotations

import numba as nb
import numpy as np

from .defs import (ET_MARKET, ET_STOP, R_GAP, R_STOP, R_TIME, R_TRAIL, R_UPPER, R_XC, XM_NONE, XM_SIG, XM_TRAIL, XM_V4)


@nb.njit(cache=True)
def _pos(o, h, l, c, sp, j, d, fill, stop, kend, stop_ent, xmode, xl, xs, ecl):
    """Manage one filled position from entry bar j. Returns (code, kx, exit_px, reason, at_open); code 0 done, 2 data ends before the exit."""
    n = len(o)
    kind = R_STOP
    xe = -1
    last = min(kend, n - 1)
    k = j
    while k <= last:
        if xe == k:
            px = o[k] if d > 0 else o[k] + sp[k]
            return 0, k, px, R_XC, 1
        if d > 0:
            if o[k] <= stop and not (stop_ent and k == j):
                return 0, k, o[k], R_GAP, 1
            if l[k] <= stop:
                return 0, k, stop, kind, 0
        else:
            ao = o[k] + sp[k]
            if ao >= stop and not (stop_ent and k == j):
                return 0, k, ao, R_GAP, 1
            if h[k] + sp[k] >= stop:
                return 0, k, stop, kind, 0
        if k == kend:
            return 0, k, (c[k] if d > 0 else c[k] + sp[k]), R_TIME, 0
        if xmode == XM_V4 and k == j:
            rng = h[k] - l[k]
            if rng > 0.0 and (c[k] - l[k]) / rng >= 0.5:
                return 0, k, (c[k] if d > 0 else c[k] + sp[k]), R_UPPER, 0
        if xmode == XM_SIG and xe < 0:
            if (d > 0 and xl[k]) or (d < 0 and xs[k]):
                xe = k + 1
        if xmode == XM_TRAIL and d > 0:
            v = ecl[k]
            if v == v and v > stop:
                stop = v
                kind = R_TRAIL
        k += 1
    return 2, n - 1, 0.0, 0, 0


@nb.njit(cache=True)
def _core(o, h, l, c, sp, ok, sig_i, side, A, ent_px, sdist, stop_px, maxb, etype, xmode, xl, xs, ecl, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason):
    n = len(o)
    m = len(sig_i)
    free_from = -1
    for s in range(m):
        i = sig_i[s]
        j = i + 1
        status[s] = 0
        if j <= free_from:
            status[s] = 1
            continue
        if i < 0 or j > n - 1:
            status[s] = 2
            continue
        a = A[s]
        d = side[s]
        if not (a > 0.0) or not np.isfinite(a) or (d != 1 and d != -1):
            status[s] = 3
            continue
        if not ok[j]:
            status[s] = 4
            continue
        stop_ent = False
        if etype == ET_STOP:
            P = ent_px[s]
            if not np.isfinite(P) or d != 1:
                status[s] = 3
                continue
            if h[j] + sp[j] < P:
                status[s] = 6
                continue
            fill = max(P, o[j] + sp[j])
            stop_ent = True
        elif d > 0:
            fill = o[j] + sp[j]
        else:
            fill = o[j]
        if sdist[s] == sdist[s]:
            dist = sdist[s] * a
            stop = fill - d * dist
        else:
            stop = stop_px[s]
            dist = d * (fill - stop)
            if not (dist > 0.0):
                status[s] = 5
                continue
        kend = j + maxb[s] - 1
        code, kx, xpx, rs, at_open = _pos(o, h, l, c, sp, j, d, fill, stop, kend, stop_ent, xmode, xl, xs, ecl)
        if code == 2:
            status[s] = 9
            free_from = n
            continue
        i_ent[s] = j
        i_exit[s] = kx
        fill_px[s] = fill
        dist_o[s] = dist
        exit_px[s] = xpx
        reason[s] = rs
        if rs == R_XC:
            free_from = kx - 1
        else:
            free_from = kx


def _w(x, dt):
    return np.ascontiguousarray(x, dtype=dt)


def run(o, h, l, c, sp, ok, sig: dict) -> dict:
    """Run a signal dict (see signals.build) through the kernel. Returns arrays per signal: status, i_ent, i_exit, fill, dist, exit_px, reason, held."""
    m = len(sig["sig_i"])
    status = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    fill = np.full(m, np.nan)
    dist = np.full(m, np.nan)
    xpx = np.full(m, np.nan)
    rs = np.zeros(m, np.int8)
    n = len(o)
    nanb = np.zeros(n, np.bool_)
    _core(_w(o, np.float64), _w(h, np.float64), _w(l, np.float64), _w(c, np.float64), _w(sp, np.float64), _w(ok, np.bool_), _w(sig["sig_i"], np.int64), _w(sig["side"], np.int64),
          _w(sig["A"], np.float64), _w(sig["ent_px"], np.float64), _w(sig["sdist"], np.float64), _w(sig["stop_px"], np.float64), _w(sig["maxb"], np.int64), int(sig["etype"]),
          int(sig["xmode"]), _w(sig.get("xl", nanb), np.bool_), _w(sig.get("xs", nanb), np.bool_), _w(sig.get("ecl", np.full(n, np.nan)), np.float64), status, ie, ix, fill, dist, xpx, rs)
    held = np.where(rs == R_XC, ix - ie, np.where(rs == R_GAP, ix - ie, ix - ie + 1))
    return {"status": status, "i_ent": ie, "i_exit": ix, "fill": fill, "dist": dist, "exit_px": xpx, "reason": rs, "held": held}
