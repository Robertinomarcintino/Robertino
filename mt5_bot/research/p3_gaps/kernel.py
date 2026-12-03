# -*- coding: utf-8 -*-
"""Trade kernel of the gap rules (programme v1.27 s3t, part 2). The position manager is the stage-3f ``_position`` (research/p3_indicators/kernel.py),
unchanged: spread on the buy side of longs and the cover side of shorts (bid bars), stop-first inside a bar (D1: the stop is taken first when stop and target both
lie inside one bar), floor 0.5 A on the stop distance, time exit at the close of the last allowed bar, fixed target price.
Entry: market at open[j] (+ spread for a buy), j = the gap bar (D1) or the second H1 bar after the break. One position per instrument and definition; a signal for
bar j is blocked while the previous position of the definition is open at the close of bar j-1.
  FADE : target = close[t-1] (fixed price), stop = 1 A beyond the entry fill (sd = 1).
  FOLLOW: no target, stop at close[t-1] (distance from the fill), floor 0.5 A (in _position), cap 4 A (sd = min(distance / A, 4)).
``maxb`` = bars held at most (bar j counts as the first): G1 = to the close of the gap day, G5 = 5 bars (H1: 32)."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_indicators import kernel as K
from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable

ST_OK_ = K.ST_OK
FADE, FOLLOW = 0, 1


@nb.njit(cache=True)
def _core_gap(o, h, l, c, sp, ok, nanarr, j_arr, side, kind, A, cprev, maxb, floor_a,
              status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px):
    n = len(o)
    m = len(j_arr)
    free_from = 0
    for s in range(m):
        j = j_arr[s]
        d = side[s]
        i = j - 1
        status[s] = ST_OK_
        if i < free_from:
            status[s] = K.ST_BLOCKED
            continue
        if j < 1 or j > n - 1:
            status[s] = K.ST_NOBAR
            continue
        a = A[s]
        if not (a > 0.0) or not np.isfinite(a) or not np.isfinite(cprev[s]):
            status[s] = K.ST_BAD
            continue
        if not ok[j]:
            status[s] = K.ST_SPREAD
            continue
        if d > 0:
            fill = o[j] + sp[j]
        else:
            fill = o[j]
        S = cprev[s]
        sd = np.nan
        use_nt = False
        nt = np.nan
        if kind[s] == 0:
            sd = 1.0
            use_nt = True
            nt = S
        else:
            raw = fill - S if d > 0 else S - fill
            sd = raw / a
            if sd > 4.0:
                sd = 4.0
            if not (sd > 0.0):
                status[s] = K.ST_BAD
                continue
        res = K._position(o, h, l, c, sp, nanarr, nanarr, nanarr, nanarr, d, j, fill, S, a, sd, False, False, np.nan, np.nan, False, False,
                          maxb[s], use_nt, nt, floor_a, 0.0)
        code = res[0]
        if code == 1:
            status[s] = K.ST_BEHIND
        elif code == 2:
            status[s] = K.ST_INCOMPLETE
            free_from = n
        else:
            status[s] = K.ST_OK
            i_ent[s] = j
            i_exit[s] = res[1]
            fill_px[s] = fill
            stop0[s] = res[4]
            dist[s] = res[5]
            exit_px[s] = res[2]
            reason[s] = res[3]
            floored[s] = res[6]
            wrong[s] = res[7]
            tgt_px[s] = res[8]
            free_from = res[1]


def run_arrays(o, h, l, c, sp, ok, j, side, kind, A, cprev, maxb, floor_a=core.FLOOR_A) -> core.RawResult:
    """All arrays per signal, sorted by entry bar j."""
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    nanarr = writable(np.full(len(o), np.nan), np.float64)
    j = writable(np.asarray(j, np.int64), np.int64)
    if len(j) > 1 and (np.diff(j) < 0).any():
        raise ValueError("signals must be sorted by entry bar")
    side = writable(np.asarray(side, np.int64), np.int64)
    kind = writable(np.asarray(kind, np.int64), np.int64)
    A = writable(np.asarray(A, np.float64), np.float64)
    cprev = writable(np.asarray(cprev, np.float64), np.float64)
    maxb = writable(np.asarray(maxb, np.int64), np.int64)
    m = len(j)
    st = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    nanf = lambda: np.full(m, np.nan)           # noqa: E731
    fill, stop0, dist, xpx, tgt = nanf(), nanf(), nanf(), nanf(), nanf()
    rs = np.zeros(m, np.int8)
    fl = np.zeros(m, np.bool_)
    wr = np.zeros(m, np.bool_)
    _core_gap(o, h, l, c, sp, ok, nanarr, j, side, kind, A, cprev, maxb, float(floor_a), st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    return core.RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
