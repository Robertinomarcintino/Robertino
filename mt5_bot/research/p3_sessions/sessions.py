# -*- coding: utf-8 -*-
"""Programme addendum 3 (s3af, s3ag, s3ah): session-based setups. Time conversion = s3ac (server -> UTC, research/p3_windows) and the time-zone database for New York and Frankfurt.
Kernel `_core_ses`: the stage-3 conventions (bid bars, ask for longs, stop before target, floor / skip on the structural stop, one position per definition) with per-signal
forced exit at the OPEN (or the close) of a given bar, stop entries, and targets as a level, a multiple of R, or none."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable
from research.p3_windows import windows as W

STEP15 = 900
ASIA_MIN, ASIA_BARS, ASIA_NEED = 0, 28, 20
LON_START, LON_END = 7 * 60, 9 * 60 + 45        # bar open minutes, inclusive
T08, T20 = 8 * 60, 20 * 60
FILTERS = ("ALL", "WITH", "AGAINST")
EXITS = ("OPP", "MID", "2R")
MIN_W_A = 2.0
STOP_E_A = 0.25
PH_SHIFT = 0.5


# ------------------------------------------------------------------------------------------ time
def utc_fields(t_server):
    """(utc epoch, UTC day number, UTC minute of day, UTC weekday 0=Mon) of server time stamps (conversion of s3ac)."""
    u = W.utc_epoch(t_server)
    day = u // 86400
    return u, day, (u % 86400) // 60, (day + 3) % 7


def local_fields(t_server, tz: str):
    """(local date as day number, local minute of day, local weekday 0=Mon) of server time stamps, from the time-zone database (UTC -> tz)."""
    u = W.utc_epoch(t_server)
    idx = pd.DatetimeIndex(pd.to_datetime(u, unit="s", utc=True)).tz_convert(tz)
    loc = idx.tz_localize(None)                                  # wall clock as naive
    day = (loc.values.astype("datetime64[D]").astype(np.int64))
    mod = (loc.hour.to_numpy() * 60 + loc.minute.to_numpy()).astype(np.int64)
    return day, mod, loc.weekday.to_numpy().astype(np.int64)


# ------------------------------------------------------------------------------------------ kernel
@nb.njit(cache=True)
def _core_ses(o, h, l, c, sp, ok, sig_i, side, etype, eprice, sprice, expire, tmode, tval, A, xbar, xmode, floor_a, skip_a,
              status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, tgt_px):
    """etype 0 market at the open of i+1; 2 stop entry pending in bars i+1 .. i+expire (long fills at max(P, open + spread) when high + spread >= P, short at min(P, open) when low <= P; a touch in a bar
    whose hour fails D-035 is ignored; in the filling bar the open is not tested against the protective stop and the target does not count). tmode 0 no target, 1 level tval, 2 tval x R. The position is closed
    at the open (xmode 0; long at the bid open, short at the ask open) or at the close (xmode 1) of bar xbar."""
    n = len(o)
    free_from = 0
    for s in range(len(sig_i)):
        i = sig_i[s]
        d = side[s]
        status[s] = core.ST_OK
        if i < free_from:
            status[s] = core.ST_BLOCKED
            continue
        if i < 0 or i + 1 > n - 1:
            status[s] = core.ST_NOBAR
            continue
        a = A[s]
        S = sprice[s]
        if not (a > 0.0) or not np.isfinite(a) or not np.isfinite(S) or (d != 1 and d != -1):
            status[s] = core.ST_BAD
            continue
        if tmode[s] == 1 and not np.isfinite(tval[s]):
            status[s] = core.ST_NOTGT
            continue
        kend = xbar[s]
        if kend > n - 1 or kend < 0:
            status[s] = core.ST_INCOMPLETE
            continue
        start = -1
        fill = 0.0
        pend = etype[s] == 2
        if not pend:
            j = i + 1
            if not ok[j]:
                status[s] = core.ST_SPREAD
                continue
            if d > 0:
                dopen = o[j] - S
                fill = o[j] + sp[j]
            else:
                dopen = S - o[j]
                fill = o[j]
            if dopen > skip_a * a:
                status[s] = core.ST_FAR
                continue
            start = j
        else:
            P = eprice[s]
            if not np.isfinite(P):
                status[s] = core.ST_BAD
                continue
            dl = P - S if d > 0 else S - P
            if dl > skip_a * a:
                status[s] = core.ST_FAR
                continue
            last = min(i + int(expire[s]), n - 1)
            k = i + 1
            while k <= last:
                if ok[k]:
                    if d > 0:
                        if h[k] + sp[k] >= P:
                            fill = max(P, o[k] + sp[k])
                            start = k
                            break
                    else:
                        if l[k] <= P:
                            fill = min(P, o[k])
                            start = k
                            break
                k += 1
            if start < 0:
                status[s] = core.ST_NOFILL
                free_from = last if last > i else i
                continue
        if xmode[s] == 0 and kend <= start:
            status[s] = core.ST_BAD
            continue
        raw = fill - S if d > 0 else S - fill
        dd = raw
        fl = False
        if raw < floor_a * a:
            dd = floor_a * a
            fl = True
        if not (dd > 0.0):
            status[s] = core.ST_BAD
            continue
        stop = fill - dd if d > 0 else fill + dd
        tgt = np.nan
        if tmode[s] == 1:
            tgt = tval[s]
            if (d > 0 and tgt <= fill) or (d < 0 and tgt >= fill):
                status[s] = core.ST_BEHIND
                continue
        elif tmode[s] == 2:
            tgt = fill + d * tval[s] * dd
        has_tgt = tgt == tgt
        k = start
        done = False
        while k <= kend:
            xpx = 0.0
            rs = core.RS_NONE
            if xmode[s] == 0 and k == kend:
                xpx = o[k] if d > 0 else o[k] + sp[k]
                rs = core.RS_TIME
            elif d > 0:
                if o[k] <= stop and not (pend and k == start):
                    xpx = o[k]
                    rs = core.RS_GAP
                elif l[k] <= stop:
                    xpx = stop
                    rs = core.RS_STOP
                elif has_tgt and not (pend and k == start) and h[k] >= tgt:
                    xpx = tgt
                    rs = core.RS_TARGET
            else:
                ao = o[k] + sp[k]
                if ao >= stop and not (pend and k == start):
                    xpx = ao
                    rs = core.RS_GAP
                elif h[k] + sp[k] >= stop:
                    xpx = stop
                    rs = core.RS_STOP
                elif has_tgt and not (pend and k == start) and l[k] + sp[k] <= tgt:
                    xpx = tgt
                    rs = core.RS_TARGET
            if rs == core.RS_NONE and k == kend:
                xpx = c[k] if d > 0 else c[k] + sp[k]
                rs = core.RS_TIME
            if rs != core.RS_NONE:
                i_ent[s] = start
                i_exit[s] = k
                fill_px[s] = fill
                stop0[s] = fill - d * dd
                dist[s] = dd
                exit_px[s] = xpx
                reason[s] = rs
                floored[s] = fl
                tgt_px[s] = tgt
                free_from = k
                done = True
                break
            k += 1
        if not done:
            status[s] = core.ST_INCOMPLETE
            free_from = n


SIG_KEYS = ("i", "side", "etype", "eprice", "sprice", "expire", "tmode", "tval", "A", "xbar", "xmode")
SIG_DT = (np.int64, np.int64, np.int64, np.float64, np.float64, np.int64, np.int64, np.float64, np.float64, np.int64, np.int64)


def empty_sig() -> dict:
    return {k: np.zeros(0, t) for k, t in zip(SIG_KEYS, SIG_DT)}


def make_sig(rows: list) -> dict:
    """rows: tuples in SIG_KEYS order (+ any extra trailing fields are ignored); sorted by signal bar (stable)."""
    if not rows:
        return empty_sig()
    cols = list(zip(*[r[:len(SIG_KEYS)] for r in rows]))
    out = {k: np.asarray(c_, t) for k, c_, t in zip(SIG_KEYS, cols, SIG_DT)}
    o = np.argsort(out["i"], kind="stable")
    return {k: v[o] for k, v in out.items()}


def run_ses(o, h, l, c, sp, ok, sg: dict, floor_a: float = core.FLOOR_A, skip_a: float = core.SKIP_A) -> dict:
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    m = len(sg["i"])
    r = {"status": np.zeros(m, np.int8), "i_ent": np.full(m, -1, np.int64), "i_exit": np.full(m, -1, np.int64), "fill": np.full(m, np.nan), "stop0": np.full(m, np.nan),
         "dist": np.full(m, np.nan), "exit_px": np.full(m, np.nan), "reason": np.zeros(m, np.int8), "floored": np.zeros(m, np.bool_), "tgt_px": np.full(m, np.nan)}
    _core_ses(o, h, l, c, sp, ok, *(writable(sg[k], t) for k, t in zip(SIG_KEYS[:1] + ("side", "etype", "eprice", "sprice", "expire", "tmode", "tval", "A", "xbar", "xmode"),
                                                                         (np.int64, np.int64, np.int64, np.float64, np.float64, np.int64, np.int64, np.float64, np.float64, np.int64, np.int64))),
              float(floor_a), float(skip_a), r["status"], r["i_ent"], r["i_exit"], r["fill"], r["stop0"], r["dist"], r["exit_px"], r["reason"], r["floored"], r["tgt_px"])
    return r


# ------------------------------------------------------------------------------------------ s3af: Asian range, London sweep
def asian_days(t, h, l, A) -> dict:
    """Per UTC day Monday-Friday: AH, AL (bars opening 00:00 .. 06:45 UTC, at least 20 of the 28 present), W, A at the last of these bars, index of that bar. Uses only bars that open before 07:00 UTC."""
    u, day, mod, wd = utc_fields(t)
    asia = (mod >= 0) & (mod <= 405) & (wd < 5)
    idx = np.nonzero(asia)[0]
    if not len(idx):
        return {k: np.zeros(0) for k in ("day", "AH", "AL", "W", "A", "last")}
    d_ = day[idx]
    first = np.r_[True, d_[1:] != d_[:-1]]
    starts = np.nonzero(first)[0]
    cnt = np.diff(np.r_[starts, len(idx)])
    AH = np.maximum.reduceat(h[idx], starts)
    AL = np.minimum.reduceat(l[idx], starts)
    last = idx[np.r_[starts[1:] - 1, len(idx) - 1]]
    okd = cnt >= ASIA_NEED
    Aa = A[last]
    return {"day": d_[starts][okd], "AH": AH[okd], "AL": AL[okd], "W": (AH - AL)[okd], "A": Aa[okd], "last": last[okd]}


def sweep_signals(t, o, h, l, c, A, state, shift: bool) -> dict:
    """Base signals of the London sweep, real (shift False) or phantom edge (True). Returns dict of arrays per signal: i (signal bar), side (+1 buy after a lower sweep, -1 sell after an upper sweep),
    E (extreme of the window up to the bar), AH, AL (the range used: shifted by 0.5 W for the phantom), W, A (at the signal bar), state (daily trend state at the signal bar), day, xbar, xmode, plus counts."""
    u, day, mod, wd = utc_fields(t)
    n = len(t)
    ad = asian_days(t, h, l, A)
    ok_w = np.isfinite(ad["A"]) & (ad["A"] > 0) & (ad["W"] >= MIN_W_A * ad["A"]) if len(ad["day"]) else np.zeros(0, bool)
    out = {k: [] for k in ("i", "side", "E", "AH", "AL", "W", "A", "state", "day", "xbar", "xmode", "AH0", "AL0")}
    cnt = {"days_with_range": int(len(ad["day"])), "days_range_ok": int(ok_w.sum()), "days_both_same_bar": 0, "days_signal": 0, "next_bar_gap": 0}
    lon = (mod >= LON_START) & (mod <= LON_END) & (wd < 5)
    # day boundaries over the whole series
    dayarr = day
    lon_idx = np.nonzero(lon)[0]
    if not len(lon_idx):
        return {**{k: np.asarray(v) for k, v in out.items()}, "counts": cnt}
    ld = dayarr[lon_idx]
    lfirst = np.r_[True, ld[1:] != ld[:-1]]
    lstarts = np.nonzero(lfirst)[0]
    lends = np.r_[lstarts[1:], len(lon_idx)]
    pos_of_day = {int(d_): q for q, d_ in enumerate(ld[lstarts])}
    for q in np.nonzero(ok_w)[0]:
        dd = int(ad["day"][q])
        if dd not in pos_of_day:
            continue
        a0, b0 = lstarts[pos_of_day[dd]], lends[pos_of_day[dd]]
        w = lon_idx[a0:b0]
        AH, AL, Wd = ad["AH"][q], ad["AL"][q], ad["W"][q]
        up_edge = AH + (PH_SHIFT * Wd if shift else 0.0)
        lo_edge = AL - (PH_SHIFT * Wd if shift else 0.0)
        sh = PH_SHIFT * Wd if shift else 0.0
        hi, lo, cl = h[w], l[w], c[w]
        cmx, cmn = np.maximum.accumulate(hi), np.minimum.accumulate(lo)
        su = np.nonzero((cmx > up_edge) & (cl < up_edge))[0]
        sl = np.nonzero((cmn < lo_edge) & (cl > lo_edge))[0]
        pu = su[0] if len(su) else 10 ** 9
        pl = sl[0] if len(sl) else 10 ** 9
        if pu == 10 ** 9 and pl == 10 ** 9:
            continue
        if pu == pl:
            cnt["days_both_same_bar"] += 1
            continue
        if pu < pl:
            p, side, E = pu, -1, cmx[pu]
            R_AH, R_AL = AH + sh, AL + sh                     # the range the targets are taken from (shifted outward on the swept side)
        else:
            p, side, E = pl, 1, cmn[pl]
            R_AH, R_AL = AH - sh, AL - sh
        i = int(w[p])
        if i + 1 > n - 1 or int(t[i + 1] - t[i]) != STEP15:
            cnt["next_bar_gap"] += 1
            continue
        cnt["days_signal"] += 1
        same = np.nonzero((day == dd) & (mod >= T20))[0]
        if len(same):
            xb, xm = int(same[0]), 0
        else:
            sd = np.nonzero(day == dd)[0]
            xb, xm = int(sd[-1]), 1
        for k, v in (("i", i), ("side", side), ("E", E), ("AH", R_AH), ("AL", R_AL), ("W", Wd), ("A", A[i]), ("state", state[i]), ("day", dd), ("xbar", xb), ("xmode", xm), ("AH0", AH), ("AL0", AL)):
            out[k].append(v)
    res = {k: np.asarray(v) for k, v in out.items()}
    res["counts"] = cnt
    return res


def sweep_defs(base: dict, filt: str, ex: str) -> dict:
    """Signal arrays of one real / phantom definition from the base signals."""
    n = len(base["i"])
    if not n:
        return empty_sig()
    side, st = base["side"], base["state"]
    if filt == "WITH":
        keep = (side * st) > 0
    elif filt == "AGAINST":
        keep = (side * st) < 0
    else:
        keep = np.ones(n, bool)
    rows = []
    for q in np.nonzero(keep)[0]:
        d = int(side[q])
        stop = base["E"][q] + STOP_E_A * base["A"][q] if d < 0 else base["E"][q] - STOP_E_A * base["A"][q]
        if ex == "OPP":
            tm, tv = 1, (base["AL"][q] if d < 0 else base["AH"][q])
        elif ex == "MID":
            tm, tv = 1, 0.5 * (base["AH"][q] + base["AL"][q])
        else:
            tm, tv = 2, 2.0
        rows.append((int(base["i"][q]), d, 0, np.nan, stop, 0, tm, tv, base["A"][q], int(base["xbar"][q]), int(base["xmode"][q])))
    return make_sig(rows)


def time_defs(t, o, h, l, c, A, state, with_trend: bool) -> dict:
    """TIME control: on days with an up or down state and a valid Asian range, enter at the open of the 08:00 UTC bar, with / against the trend; stop 0.5 W from the fill; 2 R; closed at the 20:00 bar."""
    u, day, mod, wd = utc_fields(t)
    n = len(t)
    ad = asian_days(t, h, l, A)
    if not len(ad["day"]):
        return empty_sig()
    ok_w = np.isfinite(ad["A"]) & (ad["A"] > 0) & (ad["W"] >= MIN_W_A * ad["A"])
    b08 = np.nonzero((mod == T08) & (wd < 5))[0]
    pos = {int(day[j]): j for j in b08}
    rows = []
    for q in np.nonzero(ok_w)[0]:
        dd = int(ad["day"][q])
        j = pos.get(dd)
        if j is None or j < 1 or int(t[j] - t[j - 1]) != STEP15:
            continue
        i = j - 1
        s = int(state[i])
        if s == 0:
            continue
        d = s if with_trend else -s
        Wd = ad["W"][q]
        stop = o[j] - d * 0.5 * Wd
        same = np.nonzero((day == dd) & (mod >= T20))[0]
        if len(same):
            xb, xm = int(same[0]), 0
        else:
            sd = np.nonzero(day == dd)[0]
            xb, xm = int(sd[-1]), 1
        rows.append((i, d, 0, np.nan, stop, 0, 2, 2.0, A[i], xb, xm))
    return make_sig(rows)


@nb.njit(cache=True)
def reach_levels(o, h, l, c, sp, i, d, stop, mid, opp, kend):
    """Descriptive: from the entry bar i+1 to bar kend (inclusive), did price reach the middle / the opposite side before the protective stop? (stop tested before the level inside a bar; bid / ask as the
    kernel). Returns (reached_mid, reached_opp)."""
    rm = False
    for k in range(i + 1, kend + 1):
        if d > 0:
            if l[k] <= stop:
                return rm, False
            if h[k] >= mid:
                rm = True
            if h[k] >= opp:
                return True, True
        else:
            if h[k] + sp[k] >= stop:
                return rm, False
            if l[k] + sp[k] <= mid:
                rm = True
            if l[k] + sp[k] <= opp:
                return True, True
    return rm, False


# ------------------------------------------------------------------------------------------ s3ah: index cash open, initial balance
IB_BARS = 4
NARROW_F = 0.58
NARROW_N = 20
IB_DEFS = (("IB-HALF", "ALL"), ("IB-HALF", "WIDE"), ("IB-BREAK-2R", "ALL"), ("IB-BREAK-2R", "WIDE"), ("IB-BREAK-CLOSE", "ALL"), ("IB-BREAK-CLOSE", "WIDE"), ("IB-OTHER-2R", "ALL"), ("IB-OTHER-CLOSE", "ALL"))
SESSION = {"America/New_York": (9 * 60 + 30, 16 * 60), "Europe/Berlin": (9 * 60, 17 * 60 + 30)}


def ib_sessions(t, h, l, c, tz: str) -> dict:
    """Cash sessions of one instrument (local date in the time zone of its cash session): index of the first bar (i0 = bar of the cash open), IBH, IBL, IBW, c (close of the fourth bar), index of the
    fourth bar (sig), last M15 bar of the session (xlast), NARROW flag (1 narrow, 0 not, -1 fewer than 20 previous sessions). A session needs the first four bars to open at the cash open + 0, 15, 30, 45 minutes
    and the fifth bar to follow without a gap."""
    ldn, lmin, lwd = local_fields(t, tz)
    o_min, c_min = SESSION[tz]
    ins = (lmin >= o_min) & (lmin < c_min) & (lwd < 5)
    idx = np.nonzero(ins)[0]
    keys = ("day", "i0", "sig", "xlast", "IBH", "IBL", "c")
    out = {k: [] for k in keys}
    if not len(idx):
        return {k: np.zeros(0) for k in keys} | {"narrow": np.zeros(0, np.int8), "IBW": np.zeros(0)}
    d_ = ldn[idx]
    first = np.r_[True, d_[1:] != d_[:-1]]
    starts = np.nonzero(first)[0]
    ends = np.r_[starts[1:], len(idx)]
    for a, b in zip(starts, ends):
        w = idx[a:b]
        if len(w) < IB_BARS + 1:
            continue
        i0 = w[0]
        if lmin[i0] != o_min:
            continue
        if not (np.diff(t[w[:IB_BARS + 1]]) == STEP15).all():
            continue
        ibh, ibl = h[w[:IB_BARS]].max(), l[w[:IB_BARS]].min()
        for k, v in (("day", int(d_[a])), ("i0", int(i0)), ("sig", int(w[IB_BARS - 1])), ("xlast", int(w[-1])), ("IBH", ibh), ("IBL", ibl), ("c", c[w[IB_BARS - 1]])):
            out[k].append(v)
    res = {k: np.asarray(v) for k, v in out.items()}
    ibw = res["IBH"] - res["IBL"] if len(res["day"]) else np.zeros(0)
    nar = np.full(len(ibw), -1, np.int8)
    for q in range(NARROW_N, len(ibw)):
        nar[q] = 1 if ibw[q] < NARROW_F * ibw[q - NARROW_N:q].mean() else 0
    res["narrow"], res["IBW"] = nar, ibw
    return res


def ib_defs(ses: dict, A, point: float, tz: str, name: str, filt: str) -> dict:
    """Signal arrays of one definition for one instrument."""
    o_min, c_min = SESSION[tz]
    expire = int((c_min - 120 - (o_min + 60)) / 15)
    rows = []
    for q in range(len(ses["day"])):
        if filt == "WIDE" and ses["narrow"][q] != 0:
            continue
        IBH, IBL, cc = ses["IBH"][q], ses["IBL"][q], ses["c"][q]
        IBM = 0.5 * (IBH + IBL)
        if cc == IBM or not ses["IBW"][q] > 0:
            continue
        up = cc > IBM
        i, xb, a = int(ses["sig"][q]), int(ses["xlast"][q]), A[int(ses["sig"][q])]
        if name == "IB-HALF":
            d = 1 if up else -1
            rows.append((i, d, 0, np.nan, IBL if up else IBH, 0, 1, IBH if up else IBL, a, xb, 0))
            continue
        other = name.startswith("IB-OTHER")
        buy = up != other                      # BREAK: UP -> buy above IBH; OTHER: UP -> sell below IBL
        tm, tv = (2, 2.0) if name.endswith("2R") else (0, np.nan)
        if buy:
            rows.append((i, 1, 2, IBH + point, IBM, expire, tm, tv, a, xb, 0))
        else:
            rows.append((i, -1, 2, IBL - point, IBM, expire, tm, tv, a, xb, 0))
    return make_sig(rows)


def ib_first_break(h, l, ses: dict) -> pd.DataFrame:
    """For each session with c != IBM: which side of the opening range is exceeded first after the fourth bar (till the last bar of the session): the side of the half price sits in, the other side,
    both in the same bar, or none."""
    rows = []
    for q in range(len(ses["day"])):
        IBH, IBL, cc = ses["IBH"][q], ses["IBL"][q], ses["c"][q]
        IBM = 0.5 * (IBH + IBL)
        if cc == IBM:
            continue
        up = cc > IBM
        i, xb = int(ses["sig"][q]) + 1, int(ses["xlast"][q])
        hh, ll = h[i:xb + 1], l[i:xb + 1]
        ah, al = hh > IBH, ll < IBL
        fh = int(np.argmax(ah)) if ah.any() else 10 ** 9
        fl = int(np.argmax(al)) if al.any() else 10 ** 9
        if fh == 10 ** 9 and fl == 10 ** 9:
            res = "none"
        elif fh == fl:
            res = "both_same_bar"
        else:
            res = "half_side" if (fh < fl) == up else "other_side"
        rows.append({"day": int(ses["day"][q]), "narrow": int(ses["narrow"][q]), "up": bool(up), "outcome": res})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ s3ag: gold overnight
def overnight_entries(t, tz: str = "America/New_York", entry_min: int = 18 * 60, exit_min: int = 3 * 60) -> dict:
    """Entry bar j = first H1 bar at or after 18:00 New York time of a local date d; exit bar x = first H1 bar at or after 03:00 New York time of d + 1 (must be on d + 1). Returns arrays
    j, x, weekday of d (0 = Monday .. 6 = Sunday)."""
    ldn, lmin, lwd = local_fields(t, tz)
    ent = np.nonzero(lmin >= entry_min)[0]
    z = np.zeros(0, np.int64)
    if not len(ent):
        return {"j": z, "x": z, "wd": z}
    d_ = ldn[ent]
    ej = ent[np.r_[True, d_[1:] != d_[:-1]]]
    ex = np.nonzero(lmin >= exit_min)[0]
    exd = ldn[ex]
    xmap = {int(dd): int(ix) for dd, ix in zip(exd[np.r_[True, exd[1:] != exd[:-1]]], ex[np.r_[True, exd[1:] != exd[:-1]]])}
    J, X, WD = [], [], []
    for j in ej:
        x = xmap.get(int(ldn[j]) + 1)
        if x is None or x <= j or j < 1:
            continue
        J.append(int(j))
        X.append(x)
        WD.append(int(lwd[j]))
    return {"j": np.asarray(J, np.int64), "x": np.asarray(X, np.int64), "wd": np.asarray(WD, np.int64)}


def overnight_defs(o, ent: dict, D, name: str, stop_d: float = 3.0) -> dict:
    wd_ok = (0, 1, 2, 3) if name == "MON-THU" else (6, 0, 1, 2, 3)
    rows = []
    for j, x, w in zip(ent["j"], ent["x"], ent["wd"]):
        if w not in wd_ok or not np.isfinite(D[j]) or not D[j] > 0:
            continue
        rows.append((int(j) - 1, 1, 0, np.nan, o[j] - stop_d * D[j], 0, 0, np.nan, D[j], int(x), 0))
    return make_sig(rows)
