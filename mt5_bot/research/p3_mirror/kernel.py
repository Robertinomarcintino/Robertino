# -*- coding: utf-8 -*-
"""Mirror trades (programme v1.12 s3i). For every signal the ORIGINAL E1 trade is defined as in stages 3c / 3f (entry, stop D away, target 2 D
away, D = max(raw stop distance, 0.5 A), signal dropped when the raw distance exceeds 4 A). The MIRROR enters at the same moment on the
opposite side; its stop is the original's TARGET level, its target the original's STOP level, at most 64 bars (E1's limit).

 Levels. Fo = the original's nominal fill: market = the original's fill at the next open (ask open for a long original, bid open for a short),
   limit / stop = the order price. Original stop level = Fo -+ D, original target level = Fo +- 2 D (long original: stop below, target above).
   Mirror (side -d): stop = Fo + d 2 D, target = Fo - d D. These are fixed price levels; they do not move with the mirror's own fill.
 Order types. market <-> market (same open); original limit <-> mirror STOP entry at the same price on the opposite side; original stop <->
   mirror LIMIT entry at the same price. Pending orders keep the original's expiry and cancel level. OCO pairs (I9, I10, I13) stay pairs of
   the mirrored orders (first fill cancels the other; on a tie the first row, long original first). Bid / ask: mirror long fills at the ask
   (open + spread, stop entry max(P, open + spread), limit min(P, open + spread)), exits at the bid (target when bid high >= target, stop when
   bid low <= stop, time exit at the bid close); mirror short fills at the bid and exits at the ask (stop when ask high >= stop, target when
   ask low <= target, time exit at close + spread). Same bar: stop before target; in the fill bar of a pending order the target does not count.
 Risk. dist = the mirror's own distance from its actual fill to its stop (2 D plus or minus the spread); R = P&L / dist - commission / dist.
   If a gap puts the fill beyond the stop (dist <= 0) the nominal 2 D is used as the divisor.
 One position or pending order per instrument and definition (free_from rule of the stage-3f kernel)."""
from __future__ import annotations

import numpy as np
import numba as nb

from research.p3_indicators.kernel import ET_LIMIT, ET_MARKET, ET_STOP, ST_OCO  # noqa: F401
from research.p3_setups.sim import core
from research.p3_setups.sim.core import (RS_GAP, RS_STOP, RS_TARGET, RS_TIME, RS_NONE, ST_BAD, ST_BLOCKED, ST_FAR, ST_INCOMPLETE, ST_NOBAR,
                                         ST_NOFILL, ST_OK, ST_SPREAD, writable)

TGT_R = 2.0
MAX_BARS = 64


@nb.njit(cache=True)
def _mpos(o, h, l, c, sp, dm, start, fill, stop, tgt, lim_first, stop_ent, max_bars, dnom):
    n = len(o)
    dist = dm * (fill - stop)
    wrong = False
    if dist <= 0.0:
        dist = dnom
        wrong = True
    kend = start + max_bars - 1
    k = start
    while k <= kend and k <= n - 1:
        xpx = 0.0
        rs = RS_NONE
        if dm > 0:
            if o[k] <= stop and not (stop_ent and k == start):
                xpx = o[k]
                rs = RS_GAP
            elif l[k] <= stop:
                xpx = stop
                rs = RS_STOP
            elif not (lim_first and k == start) and h[k] >= tgt:
                xpx = tgt
                rs = RS_TARGET
        else:
            ao = o[k] + sp[k]
            if ao >= stop and not (stop_ent and k == start):
                xpx = ao
                rs = RS_GAP
            elif h[k] + sp[k] >= stop:
                xpx = stop
                rs = RS_STOP
            elif not (lim_first and k == start) and l[k] + sp[k] <= tgt:
                xpx = tgt
                rs = RS_TARGET
        if rs == RS_NONE and k == kend:
            xpx = c[k] if dm > 0 else c[k] + sp[k]
            rs = RS_TIME
        if rs != RS_NONE:
            return 0, k, xpx, rs, dist, wrong
        k += 1
    return 2, -1, 0.0, 0, 0.0, False


@nb.njit(cache=True)
def _core_m(o, h, l, c, sp, ok, sig_i, side, etype, eprice, sprice, expire, clevel, cside, A, sdist, oco, floor_a, skip_a, tgt_r, max_bars,
            status, i_ent, i_exit, fill_px, stop_px, dist, exit_px, reason, floored, wrong, tgt_px, dorig):
    n = len(o)
    m = len(sig_i)
    free_from = 0
    lv = np.zeros(2, np.bool_)
    stm = np.zeros(2)
    tgm = np.zeros(2)
    ddd = np.zeros(2)
    fll = np.zeros(2, np.bool_)
    s = 0
    while s < m:
        i = sig_i[s]
        nr = 1
        if oco[s] == 1 and s + 1 < m and sig_i[s + 1] == i and oco[s + 1] == 1 and side[s + 1] != side[s]:
            nr = 2
        for r in range(nr):
            status[s + r] = ST_OK
        if i < free_from:
            for r in range(nr):
                status[s + r] = ST_BLOCKED
            s += nr
            continue
        if i < 0 or i + 1 > n - 1:
            for r in range(nr):
                status[s + r] = ST_NOBAR
            s += nr
            continue
        nlive = 0
        start = -1
        fill = 0.0
        win = -1
        for r in range(nr):
            q = s + r
            lv[r] = False
            a = A[q]
            S = sprice[q]
            d = side[q]
            if not (a > 0.0) or not np.isfinite(a) or not np.isfinite(S) or (d != 1 and d != -1):
                status[q] = ST_BAD
                continue
            if etype[q] == ET_MARKET:
                j = i + 1
                if not ok[j]:
                    status[q] = ST_SPREAD
                    continue
                if d > 0:
                    dopen = o[j] - S
                    fo = o[j] + sp[j]
                else:
                    dopen = S - o[j]
                    fo = o[j]
                if dopen > skip_a * a:
                    status[q] = ST_FAR
                    continue
                raw = fo - S if d > 0 else S - fo
                if np.isfinite(sdist[q]):
                    raw = sdist[q] * a
                if d > 0:
                    fill = o[j]                                     # mirror of a long original is a short: fills at the bid open
                else:
                    fill = o[j] + sp[j]                             # mirror of a short original is a long: fills at the ask open
                start = j
                win = r
            else:
                L = eprice[q]
                if not np.isfinite(L):
                    status[q] = ST_BAD
                    continue
                dl = L - S if d > 0 else S - L
                if dl > skip_a * a:
                    status[q] = ST_FAR
                    continue
                fo = L
                raw = dl
                if np.isfinite(sdist[q]):
                    raw = sdist[q] * a
            dd = raw
            fl = False
            if raw < floor_a * a:
                dd = floor_a * a
                fl = True
            stm[r] = fo + d * tgt_r * dd
            tgm[r] = fo - d * dd
            ddd[r] = dd
            fll[r] = fl
            lv[r] = True
            nlive += 1
        if nlive == 0:
            s += nr
            continue
        if etype[s] != ET_MARKET:
            ex = expire[s]
            if not np.isfinite(ex):
                ex = 0.0
            last = min(i + int(ex), n - 1)
            ended = last
            k = i + 1
            win = -1
            start = -1
            while k <= last:
                if ok[k]:
                    best = -1
                    bestkey = 0.0
                    bestfill = 0.0
                    for r in range(nr):
                        if not lv[r]:
                            continue
                        q = s + r
                        L = eprice[q]
                        dm = -side[q]
                        hit = False
                        fp = 0.0
                        key = 0.0
                        if etype[q] == ET_LIMIT:                 # original limit -> mirror STOP entry on the opposite side
                            if dm > 0:
                                if h[k] + sp[k] >= L:
                                    fp = max(L, o[k] + sp[k])
                                    hit = True
                                    key = L - (o[k] + sp[k])
                            else:
                                if l[k] <= L:
                                    fp = min(L, o[k])
                                    hit = True
                                    key = o[k] - L
                        else:                                    # original stop -> mirror LIMIT entry on the opposite side
                            if dm > 0:
                                if l[k] + sp[k] <= L:
                                    fp = min(L, o[k] + sp[k])
                                    hit = True
                            else:
                                if h[k] >= L:
                                    fp = max(L, o[k])
                                    hit = True
                        if hit and (best < 0 or key < bestkey):
                            best = r
                            bestkey = key
                            bestfill = fp
                    if best >= 0:
                        win = best
                        start = k
                        fill = bestfill
                        break
                nalive = 0
                for r in range(nr):
                    if not lv[r]:
                        continue
                    q = s + r
                    cl = clevel[q]
                    if cl == cl:
                        if (cside[q] < 0 and c[k] < cl) or (cside[q] > 0 and c[k] > cl):
                            lv[r] = False
                            continue
                    nalive += 1
                if nalive == 0:
                    ended = k
                    break
                k += 1
            if win < 0:
                for r in range(nr):
                    if status[s + r] == ST_OK:
                        status[s + r] = ST_NOFILL
                free_from = ended if ended > i else i
                s += nr
                continue
            for r in range(nr):
                if r != win and status[s + r] == ST_OK:
                    status[s + r] = ST_OCO
        q = s + win
        dm = -side[q]
        me = etype[q]
        mirror_stop_entry = me == ET_LIMIT
        res = _mpos(o, h, l, c, sp, dm, start, fill, stm[win], tgm[win], me != ET_MARKET, mirror_stop_entry, max_bars, tgt_r * ddd[win])
        if res[0] == 2:
            status[q] = ST_INCOMPLETE
            free_from = n
        else:
            status[q] = ST_OK
            i_ent[q] = start
            i_exit[q] = res[1]
            fill_px[q] = fill
            stop_px[q] = stm[win]
            dist[q] = res[4]
            exit_px[q] = res[2]
            reason[q] = res[3]
            floored[q] = fll[win]
            wrong[q] = res[5]
            tgt_px[q] = tgm[win]
            dorig[q] = ddd[win]
            free_from = res[1]
        s += nr


class MirrorResult:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def run_arrays(o, h, l, c, sp, ok, sig: dict, floor_a=core.FLOOR_A, skip_a=core.SKIP_A, tgt_r=TGT_R, max_bars=MAX_BARS) -> MirrorResult:
    """sig: dict from ``research.p3_indicators.kernel.signal_arrays`` of the ORIGINAL signal table. Result arrays per signal row; ``side`` of
    the trades is the mirror's, -sig['side']."""
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    sg = {k: writable(v) for k, v in sig.items()}
    m = len(sg["i_sig"])
    st = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    nanf = lambda: np.full(m, np.nan)           # noqa: E731
    fill, stop, dist, xpx, tgt, dor = nanf(), nanf(), nanf(), nanf(), nanf(), nanf()
    rs = np.zeros(m, np.int8)
    fl = np.zeros(m, np.bool_)
    wr = np.zeros(m, np.bool_)
    _core_m(o, h, l, c, sp, ok, sg["i_sig"], sg["side"], sg["etype"], sg["entry_price"], sg["stop_price"], sg["expire_bars"], sg["cancel_level"],
            sg["cancel_side"], sg["A"], sg["sdist_a"], sg["oco"], float(floor_a), float(skip_a), float(tgt_r), int(max_bars),
            st, ie, ix, fill, stop, dist, xpx, rs, fl, wr, tgt, dor)
    return MirrorResult(status=st, i_ent=ie, i_exit=ix, fill=fill, stop=stop, dist=dist, exit_px=xpx, reason=rs, floored=fl, wrong=wr, tgt_px=tgt,
                        d_orig=dor, side=-sg["side"])


def net_r(res: MirrorResult, comm: float):
    """(index of filled rows, gross R, net R) of the mirror trades."""
    tk = np.nonzero(res.status == ST_OK)[0]
    dist = res.dist[tk]
    gross = res.side[tk] * (res.exit_px[tk] - res.fill[tk]) / dist
    return tk, gross, gross - comm / dist
