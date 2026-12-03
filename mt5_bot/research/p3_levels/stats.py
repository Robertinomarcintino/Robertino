# -*- coding: utf-8 -*-
"""Statistics of the level census: side-matched comparison with the arbitrary lines and the block
bootstrap over ISO weeks (labelled as bootstrap in every table). Pure array code."""
from __future__ import annotations

import numpy as np

BOOT_R = 500
BOOT_LO, BOOT_HI = 5.0, 95.0          # 90% interval


# ---- statistic definitions on S[..., side, vec]: each returns (numerator, denominator) per side --------
def f_share(j):          # bounce share among resolved, N index j (0 -> 12, 1 -> 48), main / zone vectors
    return lambda S: (S[..., 2 + 5 * j], S[..., 2 + 5 * j] + S[..., 3 + 5 * j])


def f_mean(col):         # mean over events of vector column ``col``
    return lambda S: (S[..., col], S[..., 0])


def f_share_p2(cb, ck):  # next-open outcome shares (columns of the 7-vector)
    return lambda S: (S[..., cb], S[..., cb] + S[..., ck])


MAIN_STATS = {"bounce12": f_share(0), "bounce48": f_share(1), "signed12": f_mean(4), "signed48": f_mean(9),
              "closeback": f_mean(1), "fav12": f_mean(5), "adv12": f_mean(6), "fav48": f_mean(10),
              "adv48": f_mean(11)}
P2_STATS = {"nb12": f_share_p2(3, 4), "nb48": f_share_p2(5, 6)}


def matched(Sr, Sa, f):
    """Real value and side-matched arbitrary-line value (arbitrary per-side ratios re-weighted to the
    real events' side mix; sides without both kinds are dropped from both). S: (..., side, vec)."""
    nr, dr = f(Sr)
    na, da = f(Sa)
    valid = (dr > 0) & (da > 0)
    w = np.where(valid, dr, 0.0)
    tot = w.sum(-1)
    with np.errstate(all="ignore"):
        real = np.where(valid, nr, 0.0).sum(-1) / tot
        arb = (w * np.where(valid, na / np.where(da > 0, da, 1.0), 0.0)).sum(-1) / tot
    real = np.where(tot > 0, real, np.nan)
    arb = np.where(tot > 0, arb, np.nan)
    return real, arb


def metrics(S, stats=MAIN_STATS):
    """S: (..., kind, side, vec). Returns {name: (real, arb, excess)}; leading dims kept."""
    Sr, Sa = S[..., 0, :, :], S[..., 1, :, :]
    out = {}
    for k, f in stats.items():
        r, a = matched(Sr, Sa, f)
        out[k] = (r, a, r - a)
    return out


def interval(x):
    return np.nanpercentile(x, [BOOT_LO, BOOT_HI], axis=0)


def week_bootstrap(M, seed, R=BOOT_R):
    """M: (Wa, features) weekly sums (active weeks only). Returns (R, features) sums of R resamples of
    weeks drawn with replacement (block bootstrap by ISO week)."""
    Wa = M.shape[0]
    rng = np.random.default_rng(seed)
    cnt = rng.multinomial(Wa, np.full(Wa, 1.0 / Wa), size=R).astype(np.float64)
    return cnt @ M


def boot_excess(WK, seed, stats=MAIN_STATS, R=BOOT_R):
    """WK: (T, kind, side, week, vec) weekly sums of one selection. Returns {name: (point_real, point_arb,
    point_excess, lo, hi)} with arrays over T; the interval is the 5th / 95th percentile of the excess over
    R week-block bootstrap resamples."""
    T = WK.shape[0]
    tot = WK.sum(axis=3)
    point = metrics(tot, stats)
    active = np.nonzero(WK[..., 0].sum(axis=(0, 1, 2)) > 0)[0] if WK.shape[-1] == 12 else \
        np.nonzero(WK[..., 0].sum(axis=(0, 1, 2)) > 0)[0]
    res = {}
    if len(active) < 5:
        for k, (r, a, e) in point.items():
            res[k] = (r, a, e, np.full(T, np.nan), np.full(T, np.nan))
        return res
    M = np.moveaxis(WK[:, :, :, active, :], 3, 0).reshape(len(active), -1)
    S = week_bootstrap(M, seed, R).reshape((R,) + WK.shape[:3] + (WK.shape[-1],))
    bm = metrics(S, stats)
    for k, (r, a, e) in point.items():
        lo, hi = interval(bm[k][2])
        res[k] = (r, a, e, lo, hi)
    return res
