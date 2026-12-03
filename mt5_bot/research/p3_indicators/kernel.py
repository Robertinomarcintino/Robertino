# -*- coding: utf-8 -*-
"""Trade simulator of stage 3f: the stage-3 kernel (research/p3_setups/sim/core.py, same conventions, same code path for market and
limit entries, so trades are identical there; tested) extended by ADDITIONS only, in a separate kernel so that the stage-3 kernel stays
untouched:

  Stop entry (s3f "New order type"), entry_type "stop", pending for ``expire_bars`` bars after i_sig (bars i_sig+1 .. i_sig+expire):
      long buy stop at P fills in the first bar whose ask high (high + spread) >= P, at max(P, open + spread) (a bar that opens beyond
      P fills at that open); short sell stop at P fills when bid low <= P, at min(P, open). In the bar that fills it the protective
      stop counts if touched and the target does not (as for limits). A bar whose hour fails the D-035 test cannot fill (as limits).
      No cancel level. The skip rule (> 4 A) is decided at signal time from |P - stop|, as for limits.
  OCO pair: two adjacent rows with the same i_sig, ``oco`` = 1 and opposite sides are one one-cancels-other pair (I9 / I10 each bar,
      I13 for 3 bars). The first to fill cancels the other (status ST_OCO). If both would fill in the same bar the one whose trigger is
      nearer to the open of that bar fills (a trigger already passed by the open has priority; tie: the long row), and the protective
      stop of the filled order then counts in that same bar, so such a bar normally ends as a loss. A lone row (the other side removed
      by the trend filter or by a skip) behaves as a single stop order. One position or order per instrument and definition at a time:
      the pair as a whole follows the rule of s3c (frees the bar at which the position exits or the orders expire).
  The open of the bar that fills a stop entry is not tested against the protective stop (the order was not yet live at the open);
      the stop counts there when the bar's low (long) / high + spread (short) touches it, at the stop price.
  Fixed stop distance: ``sdist_a`` finite -> stop distance = sdist_a * A measured from the ACTUAL fill (I9 / I10: 2 A below the entry).
  Exit EC (channel trail): at the close of every bar the stop is raised (lowered for shorts) to the lowest low (highest high) of the
      previous k bars (bars x-k+1..x, given by the arrays ``ecl`` / ``ech``) when that is better than the current stop, effective from the
      next bar; at most 256 bars. Exit EM = EN with 64 bars (target in natural_target).
Everything else is core.py (see its docstring): floor 0.5 A, skip 4 A, stop before target, bid bars, spread / commission.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numba as nb
import pandas as pd

from research.p3_setups.sim import core
from research.p3_setups.sim.core import (RS_BE, RS_GAP, RS_NONE, RS_STOP, RS_TARGET, RS_TIME, RS_TRAIL, ST_BAD, ST_BEHIND, ST_BLOCKED,
                                         ST_FAR, ST_INCOMPLETE, ST_NOBAR, ST_NOFILL, ST_NOTGT, ST_OK, ST_SPREAD, writable)

ST_OCO = 10
STATUS_NAMES = core.STATUS_NAMES + ["cancelled_other_side_of_pair"]
REASON_NAMES = core.REASON_NAMES
ET_MARKET, ET_LIMIT, ET_STOP = 0, 1, 2


@dataclass(frozen=True)
class XSpec(core.ExitSpec):
    ec: bool = False            # channel trail


EXITS = {k: XSpec(v.name, v.target_r, v.be_r, v.trail_swing, v.max_bars, v.natural) for k, v in core.EXITS.items()}
EXITS["EC"] = XSpec("EC", max_bars=256, ec=True)
EXITS["EM"] = XSpec("EM", max_bars=64, natural=True)


@nb.njit(cache=True)
def _position(o, h, l, c, sp, swh, swl, ecl, ech, d, start, fill, S, a, sd, lim_first, stop_ent, tgt_r, be_r, trail_on, ec_on, max_bars,
              use_ntgt, nt, floor_a, trail_off):
    """Manage one filled position. Returns (code, k_exit, exit_px, reason, stop0, dist, floored, wrong, tgt);
    code 0 done, 1 target behind the fill, 2 incomplete at the data end."""
    n = len(o)
    has_tr = tgt_r == tgt_r
    has_be = be_r == be_r
    if sd == sd:
        raw = sd * a
    elif d > 0:
        raw = fill - S
    else:
        raw = S - fill
    dd = raw
    fl = False
    if raw < floor_a * a:
        dd = floor_a * a
        fl = True
    if d > 0:
        stop = fill - dd
    else:
        stop = fill + dd
    tgt = np.nan
    if use_ntgt:
        tgt = nt
        if (d > 0 and tgt <= fill) or (d < 0 and tgt >= fill):
            return 1, -1, 0.0, 0, 0.0, 0.0, False, False, np.nan
    elif has_tr:
        tgt = fill + d * tgt_r * dd
    has_tgt = tgt == tgt
    stop0 = fill - d * dd
    kind = RS_STOP
    be_done = False
    kend = start + max_bars - 1
    k = start
    while k <= kend and k <= n - 1:
        xpx = 0.0
        rs = RS_NONE
        if d > 0:
            if o[k] <= stop and not (stop_ent and k == start):
                xpx = o[k]
                rs = RS_GAP
            elif l[k] <= stop:
                xpx = stop
                rs = kind
            elif has_tgt and not (lim_first and k == start) and h[k] >= tgt:
                xpx = tgt
                rs = RS_TARGET
        else:
            ao = o[k] + sp[k]
            if ao >= stop and not (stop_ent and k == start):
                xpx = ao
                rs = RS_GAP
            elif h[k] + sp[k] >= stop:
                xpx = stop
                rs = kind
            elif has_tgt and not (lim_first and k == start) and l[k] + sp[k] <= tgt:
                xpx = tgt
                rs = RS_TARGET
        if rs == RS_NONE and k == kend:
            xpx = c[k] if d > 0 else c[k] + sp[k]
            rs = RS_TIME
        if rs != RS_NONE:
            return 0, k, xpx, rs, stop0, dd, fl, raw <= 0.0, tgt
        if has_be and not be_done:
            if d > 0:
                prof = c[k] - fill
            else:
                prof = fill - (c[k] + sp[k])
            if prof >= be_r * dd:
                be_done = True
                if (d > 0 and fill > stop) or (d < 0 and fill < stop):
                    stop = fill
                    kind = RS_BE
        if trail_on:
            if d > 0:
                v = swl[k]
                if v == v:
                    cand = v - trail_off * a
                    if cand > stop:
                        stop = cand
                        kind = RS_TRAIL
            else:
                v = swh[k]
                if v == v:
                    cand = v + trail_off * a
                    if cand < stop:
                        stop = cand
                        kind = RS_TRAIL
        if ec_on:
            if d > 0:
                v = ecl[k]
                if v == v and v > stop:
                    stop = v
                    kind = RS_TRAIL
            else:
                v = ech[k]
                if v == v and v < stop:
                    stop = v
                    kind = RS_TRAIL
        k += 1
    return 2, -1, 0.0, 0, 0.0, 0.0, False, False, np.nan


@nb.njit(cache=True)
def _core2(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig_i, side, etype, eprice, sprice, expire, clevel, cside, ntgt, A, sdist, oco,
           tgt_r, be_r, trail_on, ec_on, max_bars, use_ntgt, floor_a, skip_a, trail_off,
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
        res = _position(o, h, l, c, sp, swh, swl, ecl, ech, d, start, fill, sprice[q], A[q], sdist[q], etype[q] != ET_MARKET,
                        etype[q] == ET_STOP, tgt_r, be_r, trail_on, ec_on, max_bars, use_ntgt, ntgt[q], floor_a, trail_off)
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


SIGNAL_COLUMNS = core.SIGNAL_COLUMNS + ["sdist_a", "oco"]


def signal_arrays(signals: pd.DataFrame) -> dict:
    """Validated numpy view of a signal table (entry_type market / limit / stop, plus sdist_a and oco)."""
    base = signals.copy()
    et = base["entry_type"].to_numpy()
    if len(et) and not np.isin(et, ("market", "limit", "stop")).all():
        raise ValueError("entry_type must be 'market', 'limit' or 'stop'")
    tmp = base.assign(entry_type=np.where(et == "stop", "limit", et)) if len(et) else base
    sig = core.signal_arrays(tmp)
    sig["etype"] = np.ascontiguousarray(np.where(et == "stop", ET_STOP, np.where(et == "limit", ET_LIMIT, ET_MARKET)).astype(np.int64))
    m = len(sig["i_sig"])
    sig["sdist_a"] = (np.ascontiguousarray(signals["sdist_a"].to_numpy(np.float64)) if "sdist_a" in signals.columns else np.full(m, np.nan))
    sig["oco"] = (np.ascontiguousarray(signals["oco"].to_numpy(np.int64)) if "oco" in signals.columns else np.zeros(m, np.int64))
    return sig


def run_arrays(o, h, l, c, sp, ok, swh, swl, sig: dict, exit: XSpec, ecl=None, ech=None, floor_a=core.FLOOR_A, skip_a=core.SKIP_A):
    o, h, l, c, sp, swh, swl = (writable(a, np.float64) for a in (o, h, l, c, sp, swh, swl))
    n = len(o)
    ecl = writable(np.full(n, np.nan) if ecl is None else ecl, np.float64)
    ech = writable(np.full(n, np.nan) if ech is None else ech, np.float64)
    ok = writable(ok, np.bool_)
    sig = {k: writable(v) for k, v in sig.items()}
    m = len(sig["i_sig"])
    st = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    nanf = lambda: np.full(m, np.nan)           # noqa: E731
    fill, stop0, dist, xpx, tgt = nanf(), nanf(), nanf(), nanf(), nanf()
    rs = np.zeros(m, np.int8)
    fl = np.zeros(m, np.bool_)
    wr = np.zeros(m, np.bool_)
    _core2(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig["i_sig"], sig["side"], sig["etype"], sig["entry_price"], sig["stop_price"],
           sig["expire_bars"], sig["cancel_level"], sig["cancel_side"], sig["natural_target"], sig["A"], sig["sdist_a"], sig["oco"],
           np.nan if exit.target_r is None else float(exit.target_r), np.nan if exit.be_r is None else float(exit.be_r),
           bool(exit.trail_swing), bool(exit.ec), int(exit.max_bars), bool(exit.natural), float(floor_a), float(skip_a),
           core.TRAIL_OFFSET_A, st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    return core.RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)


def channel(low, high, k: int):
    """(lowest low, highest high) of the k bars ending at every bar (bars x-k+1..x); NaN before bar k-1."""
    return (pd.Series(np.asarray(low, float)).rolling(k, min_periods=k).min().to_numpy(),
            pd.Series(np.asarray(high, float)).rolling(k, min_periods=k).max().to_numpy())


def simulate(bars, signals: pd.DataFrame, exit, spread_price_per_bar, commission: float = 0.0, *, ok=None, channel_k: int | None = None,
             swings=None, floor_a: float = core.FLOOR_A, skip_a: float = core.SKIP_A) -> pd.DataFrame:
    """Trades of one instrument and one exit (name or XSpec). Same output as ``core.simulate`` (via ``core.build_trades``)."""
    ex = EXITS[exit] if isinstance(exit, str) else exit
    t, (o, h, l, c) = core._bar_arrays(bars)
    n = len(t)
    sp = core._spread_array(spread_price_per_bar, n, 1.0)
    okb = np.ones(n, np.bool_) if ok is None else np.ascontiguousarray(np.asarray(ok, dtype=np.bool_))
    swh, swl = core.swing_known(h, l) if swings is None else swings
    ecl = ech = None
    if ex.ec:
        if channel_k is None:
            raise ValueError("exit EC needs channel_k")
        ecl, ech = channel(l, h, channel_k)
    sig = signal_arrays(signals)
    res = run_arrays(o, h, l, c, sp, okb, swh, swl, sig, ex, ecl, ech, floor_a, skip_a)
    tr = core.build_trades(t, sp, signals, {**sig, "etype": np.where(sig["etype"] == ET_MARKET, 0, 1)}, res, float(commission), ex.name)
    tr["entry_type"] = np.array(["market", "limit", "stop"], dtype=object)[sig["etype"][tr["sig_row"].to_numpy()]]
    tr.attrs["status_counts"] = {STATUS_NAMES[k]: int((res.status == k).sum()) for k in range(len(STATUS_NAMES))}
    return tr
