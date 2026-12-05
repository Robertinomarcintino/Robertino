# -*- coding: utf-8 -*-
"""s3ax control (addendum 15, not counted): random entries with the same stop rule, target rule and one-trade-at-a-time rule as UN-1.
Per market and part (and per bar-spacing era) the same number of entries and the same long share as UN-1, on bars drawn at random (fixed seed, 20 draws).
An entry is at the close of the drawn bar; stop = lowest low / highest high of the last 100 bars -/+ 4.75 ATR(50); target 0.57 x the distance; exits from the next bar (unicorn.bar_exit).
A drawn bar is skipped when it lies inside a trade already placed, when its trade would overlap one, when the stop is undefined, or when the data end before an exit (counted)."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_unicorn import unicorn as U

SEED = 20261221
N_DRAWS = 20


@nb.njit(cache=True)
def _place(o, h, l, c, order, sides, ll, hh, atr_l, mask, n_target, sl_off, rr):
    cap = n_target
    ie = np.zeros(cap, np.int64)
    ix = np.zeros(cap, np.int64)
    sd = np.zeros(cap, np.int64)
    ent = np.zeros(cap)
    stp = np.zeros(cap)
    tgt = np.zeros(cap)
    ext = np.zeros(cap)
    rsn = np.zeros(cap, np.int64)
    k = 0
    skipped = 0
    for q in range(len(order)):
        if k >= n_target:
            break
        i = order[q]
        if mask[i]:
            skipped += 1
            continue
        a = atr_l[i]
        if not (a == a) or not (ll[i] == ll[i]) or not (hh[i] == hh[i]):
            skipped += 1
            continue
        s = sides[k]
        px = c[i]
        if s > 0:
            st = ll[i] - a * sl_off
            tg = px + abs(px - st) * rr
        else:
            st = hh[i] + a * sl_off
            tg = px - abs(px - st) * rr
        j, xp, r = U.scan_exit(o, h, l, s, st, tg, i + 1)
        if j < 0:
            skipped += 1
            continue
        busy = False
        for m in range(i, j + 1):
            if mask[m]:
                busy = True
                break
        if busy:
            skipped += 1
            continue
        for m in range(i, j + 1):
            mask[m] = True
        ie[k] = i
        ix[k] = j
        sd[k] = s
        ent[k] = px
        stp[k] = st
        tgt[k] = tg
        ext[k] = xp
        rsn[k] = r
        k += 1
    return ie[:k], ix[:k], sd[:k], ent[:k], stp[:k], tgt[:k], ext[:k], rsn[:k], skipped


def draw(o, h, l, c, ll, hh, atr_l, strata, rng, mask, sl_off=U.SL_OFF, rr=U.RR):
    """One draw. `strata` = list of (candidate bar indices, number of entries, number of longs). `mask` (bool, one per bar) is shared by the strata of the draw and updated in place."""
    o, h, l, c = (np.ascontiguousarray(x, np.float64) for x in (o, h, l, c))
    parts = []
    short = 0
    skipped = 0
    for cand, n_target, n_long in strata:
        order = rng.permutation(np.asarray(cand, np.int64))
        sides = np.r_[np.ones(n_long, np.int64), -np.ones(n_target - n_long, np.int64)]
        sides = rng.permutation(sides)
        # keep the long count exact: the first n_target accepted trades take the sides in this order
        r = _place(o, h, l, c, order, sides, ll, hh, atr_l, mask, n_target, sl_off, rr)
        parts.append(r[:8])
        skipped += int(r[8])
        short += n_target - len(r[0])
    names = ("ie", "ix", "side", "entry", "stop", "target", "exit", "reason")
    out = {k: (np.concatenate([p[j] for p in parts]) if parts else np.zeros(0)) for j, k in enumerate(names)}
    out["n_short"] = short
    out["n_skipped_bars"] = skipped
    return out
