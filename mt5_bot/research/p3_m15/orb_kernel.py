# -*- coding: utf-8 -*-
"""Order loop of the M15 opening-range work (programme v1.15 s3k part 2).

``_core3`` is the stage-3f loop ``research.p3_indicators.kernel._core2`` copied line for line with TWO changes. (1) The maximum
holding time is ``mb_rel`` bars (scalar, as ``max_bars`` there). (2) ``kabs`` is the absolute index of the last bar a position may use
(exit ED: the bar before the 22:45 bar of the day; one value per signal row), so ED needs a different number of bars for every entry. Position management is the
unchanged ``kernel._position``. Everything else (fill rules, OCO pairs, floor, skip, one position at a time) is unchanged;
the test file checks that ``_core3`` with ``mb_rel`` = max_bars and no absolute limit (``kabs`` huge) gives the same trades as ``_core2``.
An entry that leaves no bar before it is not a trade (status ST_LATE = 11).
"""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_indicators.kernel import (ET_LIMIT, ET_MARKET, ET_STOP, ST_BAD, ST_BEHIND, ST_BLOCKED, ST_FAR, ST_INCOMPLETE,  # noqa: F401
                                           ST_NOBAR, ST_NOFILL, ST_NOTGT, ST_OCO, ST_OK, ST_SPREAD, _position)

ST_LATE = 11
STATUS_EXTRA = ["entry_too_late_for_the_exit"]


@nb.njit(cache=True)
def _core3(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig_i, side, etype, eprice, sprice, expire, clevel, cside, ntgt, A, sdist, oco,
           tgt_r, be_r, trail_on, ec_on, mb_rel, kabs, use_ntgt, floor_a, skip_a, trail_off,
           status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px):
    n = len(o)
    m = len(sig_i)
    free_from = 0
    lv = np.zeros(2, np.bool_)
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
        # ---- validation per row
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
            if use_ntgt and not np.isfinite(ntgt[q]):
                status[q] = ST_NOTGT
                continue
            if etype[q] == ET_MARKET:
                j = i + 1
                if not ok[j]:
                    status[q] = ST_SPREAD
                    continue
                if d > 0:
                    dopen = o[j] - S
                    fill = o[j] + sp[j]
                else:
                    dopen = S - o[j]
                    fill = o[j]
                if dopen > skip_a * a:
                    status[q] = ST_FAR
                    continue
                start = j
                win = r
                lv[r] = True
                nlive += 1
            else:
                L = eprice[q]
                if not np.isfinite(L):
                    status[q] = ST_BAD
                    continue
                if d > 0:
                    dl = L - S
                else:
                    dl = S - L
                if dl > skip_a * a:
                    status[q] = ST_FAR
                    continue
                lv[r] = True
                nlive += 1
        if nlive == 0:
            s += nr
            continue
        if etype[s] != ET_MARKET:
            # ---- pending orders (limit / stop), one row or an OCO pair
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
                        d = side[q]
                        hit = False
                        fp = 0.0
                        key = 0.0
                        if etype[q] == ET_LIMIT:
                            if d > 0:
                                if l[k] + sp[k] <= L:
                                    fp = min(L, o[k] + sp[k])
                                    hit = True
                            else:
                                if h[k] >= L:
                                    fp = max(L, o[k])
                                    hit = True
                        else:
                            if d > 0:
                                if h[k] + sp[k] >= L:
                                    fp = max(L, o[k] + sp[k])
                                    hit = True
                                    key = L - (o[k] + sp[k])
                            else:
                                if l[k] <= L:
                                    fp = min(L, o[k])
                                    hit = True
                                    key = o[k] - L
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
        d = side[q]
        mbq = min(mb_rel, kabs[q] - start + 1)
        if mbq < 1:                                    # filled at or after the last bar the exit allows: no trade (status ST_LATE)
            status[q] = ST_LATE
            free_from = start
            s += nr
            continue
        res = _position(o, h, l, c, sp, swh, swl, ecl, ech, d, start, fill, sprice[q], A[q], sdist[q], etype[q] != ET_MARKET,
                        etype[q] == ET_STOP, tgt_r, be_r, trail_on, ec_on, mbq, use_ntgt, ntgt[q], floor_a, trail_off)
        code = res[0]
        if code == 1:
            status[q] = ST_BEHIND
        elif code == 2:
            status[q] = ST_INCOMPLETE
            free_from = n
        else:
            status[q] = ST_OK
            i_ent[q] = start
            i_exit[q] = res[1]
            fill_px[q] = fill
            stop0[q] = res[4]
            dist[q] = res[5]
            exit_px[q] = res[2]
            reason[q] = res[3]
            floored[q] = res[6]
            wrong[q] = res[7]
            tgt_px[q] = res[8]
            free_from = res[1]
        s += nr
