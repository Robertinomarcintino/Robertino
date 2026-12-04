# -*- coding: utf-8 -*-
"""Programme addendum 1, s3ac: time-of-day drift on H1 (indices, commodities, metals). Segments in UTC, instances, the segment kernel.

Segments (UTC from server time exactly as research/p3_windows: server = UTC+3 in US summer time, UTC+2 otherwise): ASIA 00:00-06:59, EUROPE 07:00-12:59, US 13:00-19:59, LATE 20:00 to the first bar
at or after 00:00 of the next trading day (through the daily break and, on Friday, the weekend).

Instances. A bar's label comes from the UTC time of its open. An INSTANCE is a maximal run of consecutive bars with the same label; a run also ends (a) when the UTC date changes and the label is not LATE,
(b) when the label is LATE and the UTC date moves on by exactly one day (no bar of another segment in between). A Friday LATE run therefore continues over the Sunday-evening bars (UTC date +2, label LATE)
and ends at the first bar of the next run (Monday 00:00 UTC or later). The trade of an instance enters at the OPEN of its first bar and leaves at the OPEN of the first bar of the NEXT instance (whatever its label).
An instance with fewer than half of the instrument's usual number of bars for that segment (median over the instrument's instances) is skipped for that segment.
"""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_indicators import kernel as K
from research.p3_windows import windows as W

SEGS = ("ASIA", "EUROPE", "US", "LATE")
SEG_START_MIN = (0, 7 * 60, 13 * 60, 20 * 60)
SIDES = (1, -1)
FILTERS = ("none", "TA")
R_STOP, R_GAP, R_TIME = 1, 2, 4
ORDER = {"ASIA": 0, "EUROPE": 1, "US": 2, "LATE": 3}


def definitions() -> list:
    """(segment, side, filter): 4 x 2 x 2 = 16 per cell."""
    return [(s, sd, f) for s in SEGS for sd in SIDES for f in FILTERS]


def variant_id(d, tf, track, group) -> str:
    return "SEG-%s-%s-%s-%s-%s:%s" % (d[0], "L" if d[1] > 0 else "S", d[2], tf, track, group)


def rules_text(d) -> str:
    seg, sd, f = d
    segtxt = {"ASIA": "00:00-06:59 UTC", "EUROPE": "07:00-12:59 UTC", "US": "13:00-19:59 UTC", "LATE": "20:00 UTC to the first bar at or after 00:00 of the next trading day (daily break, weekend)"}[seg]
    return ("S3ac time-of-day drift | segment %s (%s) | %s | %s | enter at the open of the segment's first bar, leave at the open of the next segment's first bar | stop 1 D from the entry fill "
            "(D = ATR(14) of completed daily bars) | one trade per instrument, day and segment | skipped when the segment has fewer than half its usual bars | spread of the entry bar's hour "
            "(cost model), D-046, D-034, D-035, loader rules v5 | cm-mt5-0.1"
            % (seg, segtxt, "long" if sd > 0 else "short", "no filter" if f == "none" else "only with the daily trend state TA of s3z (long in an up state, short in a down state)"))


# ------------------------------------------------------------------------------------------ labels and instances
def seg_labels(t) -> np.ndarray:
    """0 ASIA, 1 EUROPE, 2 US, 3 LATE per bar from the UTC minute of the bar open."""
    m = W.utc_minute_of_day(t)
    return np.where(m < 420, 0, np.where(m < 780, 1, np.where(m < 1200, 2, 3))).astype(np.int8)


def instances(t) -> dict:
    """Instances of a bar series: start (first bar index), label, nbars, xbar (first bar of the next instance, -1 for the last), usual-bars skip flag ``short``."""
    t = np.asarray(t, np.int64)
    n = len(t)
    if n == 0:
        z = np.zeros(0, np.int64)
        return {"start": z, "label": z.astype(np.int8), "nbars": z, "xbar": z, "short": np.zeros(0, bool)}
    lab = seg_labels(t)
    day = W.utc_epoch(t) // 86400
    brk = np.ones(n, bool)
    brk[1:] = (lab[1:] != lab[:-1]) | ((lab[1:] != 3) & (day[1:] != day[:-1])) | ((lab[1:] == 3) & (day[1:] - day[:-1] == 1))
    start = np.nonzero(brk)[0].astype(np.int64)
    nb_ = np.diff(np.r_[start, n]).astype(np.int64)
    xbar = np.r_[start[1:], -1].astype(np.int64)
    label = lab[start]
    short = np.zeros(len(start), bool)
    for k in range(4):
        m = label == k
        if m.any():
            usual = float(np.median(nb_[m]))
            short[m] = nb_[m] < 0.5 * usual
    return {"start": start, "label": label, "nbars": nb_, "xbar": xbar, "short": short}


def eligible(inst: dict, seg: str) -> np.ndarray:
    """Indices (into the instance arrays) of the instances of one segment that are not skipped and have a next instance."""
    k = ORDER[seg]
    return np.nonzero((inst["label"] == k) & ~inst["short"] & (inst["xbar"] >= 0))[0]


# ------------------------------------------------------------------------------------------ daily side (D and trend state, as s3z)
def entry_daily(t_chart, dr: dict, kd: np.ndarray) -> tuple:
    """(D, TA state) known at each chart bar's open: the last daily bar COMPLETED before the bar opened (end = start + 86400 <= chart bar open); NaN / 0 before the first."""
    valid = kd >= 0
    kk = np.where(valid, kd, 0)
    D = np.where(valid, dr["D"][kk], np.nan)
    ta = np.where(valid, dr["TA"][kk], 0).astype(np.int64)
    ta = np.where(np.isfinite(D) & (D > 0), ta, 0)
    return D, ta


# ------------------------------------------------------------------------------------------ kernel
@nb.njit(cache=True)
def _pos_seg(o, h, l, c, sp, j, x, d, D, sd):
    """One position entered at the open of bar j, planned exit at the open of bar x (> j). Stop sd x D from the fill. Bars are bid prices: a long fills at open + spread, a short at the open; a long
    stop / exit is on the bid, a short stop / exit on the ask (high + spread). Bars j .. x-1 are checked (gap through the stop at a bar's open exits at that open). Returns (k_exit, exit_px, reason, dist)."""
    dist = sd * D
    fill = o[j] + sp[j] if d > 0 else o[j]
    stop = fill - d * dist
    for k in range(j, x):
        if d > 0:
            if o[k] <= stop:
                return k, o[k], 2, dist
            if l[k] <= stop:
                return k, stop, 1, dist
        else:
            ao = o[k] + sp[k]
            if ao >= stop:
                return k, ao, 2, dist
            if h[k] + sp[k] >= stop:
                return k, stop, 1, dist
    return x, (o[x] if d > 0 else o[x] + sp[x]), 4, dist


@nb.njit(cache=True)
def _core_seg(o, h, l, c, sp, ok, start, xbar, side, D, sd, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason):
    n = len(o)
    free_from = -1
    for s in range(len(start)):
        j = start[s]
        status[s] = K.ST_OK
        if j <= free_from:
            status[s] = K.ST_BLOCKED
            continue
        if j < 0 or j > n - 1 or xbar[s] <= j or xbar[s] > n - 1:
            status[s] = K.ST_NOBAR
            continue
        if not (D[s] > 0.0) or not np.isfinite(D[s]):
            status[s] = K.ST_BAD
            continue
        if not ok[j]:
            status[s] = K.ST_SPREAD
            continue
        kx, xpx, rs, dist = _pos_seg(o, h, l, c, sp, j, xbar[s], side[s], D[s], sd)
        i_ent[s] = j
        i_exit[s] = kx
        fill_px[s] = o[j] + sp[j] if side[s] > 0 else o[j]
        dist_o[s] = dist
        exit_px[s] = xpx
        reason[s] = rs
        # a position that ran to the planned exit at the open of bar x leaves that bar free for the next entry; one stopped earlier frees its own bar
        free_from = kx - 1 if rs == 4 else kx


def run_seg(o, h, l, c, sp, ok, start, xbar, side, D, sd: float = 1.0):
    from research.p3_setups.sim.core import writable      # noqa: PLC0415
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    m = len(start)
    status = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    fill = np.full(m, np.nan)
    dist = np.full(m, np.nan)
    xpx = np.full(m, np.nan)
    rs = np.zeros(m, np.int8)
    _core_seg(o, h, l, c, sp, ok, writable(np.asarray(start, np.int64), np.int64), writable(np.asarray(xbar, np.int64), np.int64), writable(np.asarray(side, np.int64), np.int64),
              writable(np.asarray(D, np.float64), np.float64), float(sd), status, ie, ix, fill, dist, xpx, rs)
    return status, ie, ix, fill, dist, xpx, rs


# ------------------------------------------------------------------------------------------ part 1: the raw hold of an instance
def hold_returns(o, sp, comm: float, start, xbar, D) -> dict:
    """Raw hold of each instance without a stop: long return (o[x] - o[j]) / D (bid to bid), in % of the entry open, and the round-trip cost in D of a long (spread of the entry bar + commission)
    and of a short (spread of the exit bar + commission) as the kernel pays them (a long buys at the ask, a short covers at the ask)."""
    o = np.asarray(o, float)
    j, x = np.asarray(start), np.asarray(xbar)
    ret = (o[x] - o[j])
    return {"ret_d": ret / D, "ret_pct": 100.0 * ret / o[j], "cost_long_d": (sp[j] + comm) / D, "cost_short_d": (sp[x] + comm) / D}
