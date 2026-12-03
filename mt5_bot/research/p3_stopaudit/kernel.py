# -*- coding: utf-8 -*-
"""Stop-audit kernel (programme v1.13 s3j). Pure numpy / numba, no imports from any random-benchmark or level module.

``pos_var``   one position with a stop of ``kmult`` x the original distance (kmult <= 0: no stop) and a target either at the original target price
              (tmode 0: fill + side * 2 D) or at 2 R of the variant's own risk (tmode 1: fill + side * 2 * kmult * D). Same conventions as the stage-3
              kernel (core.py / p3_indicators.kernel._position): bid bars, short side pays the spread on the ask (high + spread / low + spread / close +
              spread), gap at the open exits at the open, stop before target inside one bar, the target does not count in the fill bar of a pending
              (limit or stop) entry, the open-gap stop test is skipped in the fill bar of a stop entry, time exit at the close of bar start + max_bars - 1.
              With kmult = 1, tmode 0 and 64 bars it is the base E1 exit, exactly.
``variants``  runs every base trade (fill, D from the base simulation) through each variant.
``audit``     part 1: base E1 exit, then price after the stop-out up to the end of the trade's own window (bar start + 63), largest favourable /
              adverse move in the window (units of D).
"""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_setups.sim.core import RS_GAP, RS_NONE, RS_STOP, RS_TARGET, RS_TIME

VARIANTS = ("E1", "P1.5", "P2", "P3", "R2", "R3", "N0")
# (stop multiplier, target mode): target mode 0 = original target price, 1 = 2 R of the variant's own stop. multiplier 0 = no stop.
SPEC = {"E1": (1.0, 0), "P1.5": (1.5, 0), "P2": (2.0, 0), "P3": (3.0, 0), "R2": (2.0, 1), "R3": (3.0, 1), "N0": (0.0, 0)}
TARGET_R = 2.0
MAX_BARS = 64


@nb.njit(cache=True)
def pos_var(o, h, l, c, sp, d, start, fill, dd, kmult, tmode, lim_first, stop_ent, max_bars):
    """Returns (code, k_exit, exit_px, reason, risk, tgt): code 0 done, 2 incomplete at the data end."""
    n = len(o)
    has_stop = kmult > 0.0
    risk = kmult * dd if has_stop else dd
    stop = fill - d * risk
    if tmode == 0:
        tgt = fill + d * TARGET_R * dd
    else:
        tgt = fill + d * TARGET_R * risk
    kend = start + max_bars - 1
    k = start
    while k <= kend and k <= n - 1:
        xpx = 0.0
        rs = RS_NONE
        if d > 0:
            if has_stop and o[k] <= stop and not (stop_ent and k == start):
                xpx = o[k]
                rs = RS_GAP
            elif has_stop and l[k] <= stop:
                xpx = stop
                rs = RS_STOP
            elif not (lim_first and k == start) and h[k] >= tgt:
                xpx = tgt
                rs = RS_TARGET
        else:
            ao = o[k] + sp[k]
            if has_stop and ao >= stop and not (stop_ent and k == start):
                xpx = ao
                rs = RS_GAP
            elif has_stop and h[k] + sp[k] >= stop:
                xpx = stop
                rs = RS_STOP
            elif not (lim_first and k == start) and l[k] + sp[k] <= tgt:
                xpx = tgt
                rs = RS_TARGET
        if rs == RS_NONE and k == kend:
            xpx = c[k] if d > 0 else c[k] + sp[k]
            rs = RS_TIME
        if rs != RS_NONE:
            return 0, k, xpx, rs, risk, tgt
        k += 1
    return 2, -1, 0.0, 0, 0.0, np.nan


@nb.njit(cache=True)
def variants(o, h, l, c, sp, side, start, fill, dd, lim_first, stop_ent, kmult, tmode, max_bars, code, k_exit, exit_px, reason, risk, tgt):
    """For every base trade q and variant v (arrays of shape (m, nv))."""
    m = len(side)
    nv = len(kmult)
    for q in range(m):
        for v in range(nv):
            r = pos_var(o, h, l, c, sp, side[q], start[q], fill[q], dd[q], kmult[v], tmode[v], lim_first[q], stop_ent[q], max_bars)
            code[q, v] = r[0]
            k_exit[q, v] = r[1]
            exit_px[q, v] = r[2]
            reason[q, v] = r[3]
            risk[q, v] = r[4]
            tgt[q, v] = r[5]


@nb.njit(cache=True)
def audit(o, h, l, c, sp, side, start, fill, dd, lim_first, stop_ent, window, out_ok, out_stopped, out_right, out_depth, out_mfe, out_mae, out_reason,
          out_kexit, out_xpx):
    """Part 1, per trade. out_ok = the whole window (bars start .. start + window - 1) exists in the data. For stopped trades (reason stop / gap stop)
    out_right = the original target price is reached in a bar AFTER the stop-out bar and inside the window; out_depth = deepest adverse point
    (from the fill, bars start .. target bar inclusive, in units of D). out_mfe / out_mae = largest favourable / adverse move in the window in units
    of D (fill bar of a pending entry: favourable counted from its close only, adverse from its full range)."""
    n = len(o)
    for q in range(len(side)):
        d = side[q]
        s = start[q]
        D = dd[q]
        out_depth[q] = np.nan
        out_mfe[q] = np.nan
        out_mae[q] = np.nan
        out_ok[q] = False
        out_stopped[q] = False
        out_right[q] = False
        out_reason[q] = 0
        out_kexit[q] = -1
        out_xpx[q] = np.nan
        r = pos_var(o, h, l, c, sp, d, s, fill[q], D, 1.0, 0, lim_first[q], stop_ent[q], window)
        if r[0] != 0 or s + window - 1 > n - 1:
            continue
        out_ok[q] = True
        out_reason[q] = r[3]
        out_kexit[q] = r[1]
        out_xpx[q] = r[2]
        f = fill[q]
        tgt = f + d * TARGET_R * D
        mfe = 0.0
        mae = 0.0
        stopped = r[3] == RS_STOP or r[3] == RS_GAP
        out_stopped[q] = stopped
        kx = r[1]
        right = False
        depth = 0.0
        for k in range(s, s + window):
            if d > 0:
                fav = h[k] - f
                adv = f - l[k]
                if lim_first[q] and k == s:
                    fav = c[k] - f
            else:
                fav = f - (l[k] + sp[k])
                adv = (h[k] + sp[k]) - f
                if lim_first[q] and k == s:
                    fav = f - (c[k] + sp[k])
            if fav > mfe:
                mfe = fav
            if adv > mae:
                mae = adv
            if stopped and not right:
                if adv > depth:
                    depth = adv
                if k > kx:
                    if d > 0:
                        hit = h[k] >= tgt
                    else:
                        hit = l[k] + sp[k] <= tgt
                    if hit:
                        right = True
        out_mfe[q] = mfe / D
        out_mae[q] = mae / D
        if stopped and right:
            out_right[q] = True
            out_depth[q] = depth / D
