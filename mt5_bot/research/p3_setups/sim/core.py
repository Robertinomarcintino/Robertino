# -*- coding: utf-8 -*-
"""Stage-3 trade simulator (programme v1.6 s3c). Bars are BID prices; one numba loop over the signals of one
instrument and one exit definition.

CONVENTIONS (all from s3c unless marked DECISION; the numbered decisions are listed in the hand-over report)
  Market entry : open of bar i_sig+1. Long pays ask = open + spread[bar], short sells at the bid open.
                 H1 entry-hour spread test (D-035, array ``ok``): a failing entry bar -> the signal is skipped.
  Limit entry  : pending for ``expire_bars`` bars after i_sig (bars i_sig+1 .. i_sig+expire_bars). Long fills in the first bar
                 with low + spread <= limit, at min(limit, open + spread); short when high >= limit, at max(limit, open).
                 A bar that CLOSES beyond ``cancel_level`` (cancel_side -1: below, +1: above) cancels the order at that
                 close; a bar that touches the limit and closes beyond is filled (fill is checked first).
                 DECISION: a touch in a bar whose hour fails the D-035 test (H1) is ignored (order stays pending).
  Stop         : structural ``stop_price``. Distance = |fill - stop|, measured from the ACTUAL fill. If it is closer than
                 0.5 A (or on the wrong side of the fill: DECISION, literal reading) the stop is moved out to exactly
                 0.5 A from the fill. R = that distance. Skip rule (> 4 A): decided at signal time, market orders with
                 the bid OPEN of the entry bar (distance open->stop), limits with the limit price. DECISION: for a market
                 long the distance from the ask fill can exceed 4 A by up to the spread; it is not re-tested.
  Stop hit     : long when bid low <= stop, fill min(stop, open) (a gap through the stop fills at the open, reason
                 gap-stop); short when ask high (high + spread) >= stop, fill max(stop, open + spread).
  Target       : long when bid high >= target; short when ask low (low + spread) <= target; fills at the target price.
  Same bar     : stop before target. In the bar that fills a LIMIT order the target does not count (the stop does);
                 in the entry bar of a MARKET order both count, stop first.
  Time exit    : at the close of the ``max_bars``-th bar counted from the entry bar (entry bar = bar 1). Long exits at the
                 bid close, short at close + spread of that bar.
  E1 target 2 R, 64 bars. E2 target 3 R; once a bar CLOSES >= 1 R in profit (measured at the exit-side price: bid close for
  long, ask close = close + spread for short; DECISION) the stop moves to the entry fill from the next bar; 64 bars.
  E3 no target; 256 bars; when a swing low (long) / swing high (short) becomes known at the close of a bar (a swing is
  the extreme of 7 bars, 3 each side, known 3 bars later; DECISION: ties count as extremes, any swing known at or after
  the close of the entry bar counts) the stop is raised to swing low - 0.25 A (lowered to swing high + 0.25 A) if that
  is better than the current stop, effective from the next bar. A = ATR(20) at the signal bar.
  EN target at ``natural_target`` (finite only), stop as given, 32 bars; target already behind the fill -> no trade.
  One position or pending order at a time: a signal at bar i is ignored when the previous position / order is still alive at
  the close of bar i. A position that exits during bar x (stop, target, or time exit at its close) frees bar x itself;
  an order cancelled or expired at the close of bar x frees bar x. Signals with equal i_sig are taken in row order.
  Costs: spread as above; commission = round trip, price units, charged as commission / distance in R. NO FINANCING.
  A trade that has not exited when the data end is not reported (status ``incomplete``).
Nothing is generated or interpolated: non-finite bar prices or spreads raise.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

import numba as nb

# signal status codes
ST_OK, ST_BLOCKED, ST_NOBAR, ST_BAD, ST_SPREAD, ST_FAR, ST_BEHIND, ST_NOTGT, ST_NOFILL, ST_INCOMPLETE = range(10)
STATUS_NAMES = ["taken", "blocked_one_position", "no_entry_bar", "bad_input", "entry_hour_fails_spread_test",
                "stop_beyond_4A", "natural_target_behind_entry", "no_natural_target", "limit_not_filled",
                "incomplete_at_data_end"]
# exit reasons
RS_NONE, RS_STOP, RS_TARGET, RS_TIME, RS_BE, RS_TRAIL, RS_GAP = range(7)
REASON_NAMES = ["none", "stop", "target", "time", "breakeven-stop", "trail-stop", "gap-stop"]

FLOOR_A = 0.5
SKIP_A = 4.0
TRAIL_OFFSET_A = 0.25
SWING_HALF = 3


@dataclass(frozen=True)
class ExitSpec:
    name: str
    target_r: float | None = None      # target at fill +/- target_r * R
    be_r: float | None = None          # move the stop to the fill once a bar closes this many R in profit
    trail_swing: bool = False          # trail behind newly known swings
    max_bars: int = 64
    natural: bool = False              # target at the signal's natural_target (signals without one: no trade)


EXITS = {
    "E1": ExitSpec("E1", target_r=2.0, max_bars=64),
    "E2": ExitSpec("E2", target_r=3.0, be_r=1.0, max_bars=64),
    "E3": ExitSpec("E3", trail_swing=True, max_bars=256),
    "EN": ExitSpec("EN", natural=True, max_bars=32),
}


def time_only(max_bars: int) -> ExitSpec:
    """Exit used by the cross-checks: stop and time exit only."""
    return ExitSpec("T%d" % max_bars, max_bars=int(max_bars))


# ------------------------------------------------------------------------------------------
# swings
# ------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def _swing_known(h, l, half):
    n = len(h)
    swh = np.full(n, np.nan)
    swl = np.full(n, np.nan)
    for c in range(half, n - half):
        hi = h[c]
        lo = l[c]
        okh = True
        okl = True
        for q in range(c - half, c + half + 1):
            if h[q] > hi:
                okh = False
            if l[q] < lo:
                okl = False
        if okh:
            swh[c + half] = hi
        if okl:
            swl[c + half] = lo
    return swh, swl


def swing_known(high, low, half: int = SWING_HALF):
    """(swh_known, swl_known): arrays over bars; entry k = price of the swing high / low that becomes KNOWN at the close of
    bar k (centre bar k - half; highest high / lowest low of the 2 half + 1 bars, ties count), NaN where none."""
    return _swing_known(writable(high, np.float64), writable(low, np.float64), int(half))


# ------------------------------------------------------------------------------------------
# kernel
# ------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def _core(o, h, l, c, sp, ok, swh, swl, sig_i, side, etype, eprice, sprice, expire, clevel, cside, ntgt, A,
          tgt_r, be_r, trail_on, max_bars, use_ntgt, floor_a, skip_a, trail_off,
          status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px):
    n = len(o)
    m = len(sig_i)
    free_from = 0
    has_tr = tgt_r == tgt_r
    has_be = be_r == be_r
    for s in range(m):
        i = sig_i[s]
        d = side[s]
        status[s] = ST_OK
        if i < free_from:
            status[s] = ST_BLOCKED
            continue
        if i < 0 or i + 1 > n - 1:
            status[s] = ST_NOBAR
            continue
        a = A[s]
        S = sprice[s]
        if not (a > 0.0) or not np.isfinite(a) or not np.isfinite(S) or (d != 1 and d != -1):
            status[s] = ST_BAD
            continue
        if use_ntgt and not np.isfinite(ntgt[s]):
            status[s] = ST_NOTGT
            continue
        start = -1
        fill = 0.0
        if etype[s] == 0:
            j = i + 1
            if not ok[j]:
                status[s] = ST_SPREAD
                continue
            if d > 0:
                dopen = o[j] - S
                fill = o[j] + sp[j]
            else:
                dopen = S - o[j]
                fill = o[j]
            if dopen > skip_a * a:
                status[s] = ST_FAR
                continue
            start = j
        else:
            L = eprice[s]
            if not np.isfinite(L):
                status[s] = ST_BAD
                continue
            if d > 0:
                dl = L - S
            else:
                dl = S - L
            if dl > skip_a * a:
                status[s] = ST_FAR
                continue
            ex = expire[s]
            if not np.isfinite(ex):
                ex = 0.0
            last = min(i + int(ex), n - 1)
            ended = last
            k = i + 1
            while k <= last:
                if ok[k]:
                    if d > 0:
                        if l[k] + sp[k] <= L:
                            fill = min(L, o[k] + sp[k])
                            start = k
                            break
                    else:
                        if h[k] >= L:
                            fill = max(L, o[k])
                            start = k
                            break
                cl = clevel[s]
                if cl == cl:
                    if (cside[s] < 0 and c[k] < cl) or (cside[s] > 0 and c[k] > cl):
                        ended = k
                        break
                k += 1
            if start < 0:
                status[s] = ST_NOFILL
                free_from = ended if ended > i else i
                continue
        # ---- stop distance from the actual fill, floor
        if d > 0:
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
            tgt = ntgt[s]
            if (d > 0 and tgt <= fill) or (d < 0 and tgt >= fill):
                status[s] = ST_BEHIND
                continue
        elif has_tr:
            tgt = fill + d * tgt_r * dd
        has_tgt = tgt == tgt
        kind = RS_STOP
        be_done = False
        kend = start + max_bars - 1
        k = start
        done = False
        lim_first = etype[s] == 1
        while k <= kend and k <= n - 1:
            xpx = 0.0
            rs = RS_NONE
            if d > 0:
                if o[k] <= stop:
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
                if ao >= stop:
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
                status[s] = ST_OK
                i_ent[s] = start
                i_exit[s] = k
                fill_px[s] = fill
                stop0[s] = fill - d * dd
                dist[s] = dd
                exit_px[s] = xpx
                reason[s] = rs
                floored[s] = fl
                wrong[s] = raw <= 0.0
                tgt_px[s] = tgt
                free_from = k
                done = True
                break
            # ---- stop management for the next bar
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
            k += 1
        if not done:
            status[s] = ST_INCOMPLETE
            free_from = n


# ------------------------------------------------------------------------------------------
# python interface
# ------------------------------------------------------------------------------------------
SIGNAL_COLUMNS = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "cancel_level",
                  "cancel_side", "natural_target", "A"]


def _bar_arrays(bars):
    cols = []
    for k in ("open", "high", "low", "close"):
        a = np.ascontiguousarray(np.asarray(bars[k], dtype=np.float64))
        if not np.isfinite(a).all():
            raise ValueError("non-finite %s in bars (no fill-in is allowed)" % k)
        cols.append(a)
    t = np.ascontiguousarray(np.asarray(bars["time"], dtype=np.int64))
    return t, cols


def _spread_array(spread, n, point):
    sp = np.ascontiguousarray(np.broadcast_to(np.asarray(spread, dtype=np.float64) * float(point), (n,)).copy())
    if not np.isfinite(sp).all():
        raise ValueError("non-finite spread")
    return sp


@dataclass
class RawResult:
    status: np.ndarray
    i_ent: np.ndarray
    i_exit: np.ndarray
    fill: np.ndarray
    stop0: np.ndarray
    dist: np.ndarray
    exit_px: np.ndarray
    reason: np.ndarray
    floored: np.ndarray
    wrong: np.ndarray
    tgt_px: np.ndarray


def writable(a, dtype=None):
    """C-contiguous, writeable array (read-only views would make numba compile a second specialisation of the kernel)."""
    return np.require(np.asarray(a) if dtype is None else np.asarray(a, dtype=dtype), requirements=("C", "W"))


def run_arrays(o, h, l, c, sp, ok, swh, swl, sig: dict, exit: ExitSpec, floor_a=FLOOR_A, skip_a=SKIP_A) -> RawResult:
    """Kernel call on prepared arrays. sig: dict of numpy arrays (see SIGNAL_COLUMNS; etype 0 market / 1 limit)."""
    o, h, l, c, sp, swh, swl = (writable(a, np.float64) for a in (o, h, l, c, sp, swh, swl))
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
    _core(o, h, l, c, sp, ok, swh, swl, sig["i_sig"], sig["side"], sig["etype"], sig["entry_price"], sig["stop_price"],
          sig["expire_bars"], sig["cancel_level"], sig["cancel_side"], sig["natural_target"], sig["A"],
          np.nan if exit.target_r is None else float(exit.target_r), np.nan if exit.be_r is None else float(exit.be_r),
          bool(exit.trail_swing), int(exit.max_bars), bool(exit.natural), float(floor_a), float(skip_a),
          TRAIL_OFFSET_A, st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    return RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)


_WARM = [False]


def warmup():
    """Load / compile the kernel once per process (so that timings of real calls exclude it)."""
    if _WARM[0]:
        return
    n = 8
    z = np.full(n, 100.0)
    sig = {"i_sig": np.array([0], np.int64), "side": np.array([1], np.int64), "etype": np.array([0], np.int64),
           "entry_price": np.array([np.nan]), "stop_price": np.array([98.0]), "expire_bars": np.array([np.nan]),
           "cancel_level": np.array([np.nan]), "cancel_side": np.array([0], np.int64), "natural_target": np.array([np.nan]),
           "A": np.array([1.0])}
    run_arrays(z, z, z, z, np.zeros(n), np.ones(n, np.bool_), np.full(n, np.nan), np.full(n, np.nan), sig, EXITS["E1"])
    _WARM[0] = True


def signal_arrays(signals: pd.DataFrame) -> dict:
    """Validated numpy view of a signal table (columns as in the fixed interface)."""
    miss = [k for k in SIGNAL_COLUMNS if k not in signals.columns]
    if miss:
        raise ValueError("signal table lacks columns %s" % miss)
    i = np.ascontiguousarray(signals["i_sig"].to_numpy(np.int64))
    if len(i) > 1 and (np.diff(i) < 0).any():
        raise ValueError("signals must be sorted by i_sig")
    side = np.ascontiguousarray(signals["side"].to_numpy(np.int64))
    if len(side) and not np.isin(side, (-1, 1)).all():
        raise ValueError("side must be +1 / -1")
    et = signals["entry_type"].to_numpy()
    bad = ~np.isin(et, ("market", "limit"))
    if bad.any():
        raise ValueError("entry_type must be 'market' or 'limit'")
    f = lambda k: np.ascontiguousarray(signals[k].to_numpy(np.float64))     # noqa: E731
    cs = f("cancel_side")
    return {"i_sig": i, "side": side, "etype": np.ascontiguousarray((et == "limit").astype(np.int64)),
            "entry_price": f("entry_price"), "stop_price": f("stop_price"), "expire_bars": f("expire_bars"),
            "cancel_level": f("cancel_level"), "cancel_side": np.ascontiguousarray(np.nan_to_num(cs).astype(np.int64)),
            "natural_target": f("natural_target"), "A": f("A")}


def simulate(bars, signals: pd.DataFrame, exit, spread_points_per_bar, commission: float = 0.0, *, ok=None,
             point: float = 1.0, swings=None, floor_a: float = FLOOR_A, skip_a: float = SKIP_A) -> pd.DataFrame:
    """Trades of one instrument and one exit definition.

    bars: DataFrame / dict with time, open, high, low, close (BID). signals: table as the fixed interface, sorted by i_sig
    (the filter must already be applied). exit: "E1" | "E2" | "E3" | "EN" or an ExitSpec. spread_points_per_bar: spread per bar
    in POINTS; the price spread is that times ``point`` (default 1.0: pass price units, as research.p3_search2.conv.Unit.sp).
    commission: round trip in price units. ok: bool per bar, the D-035 entry-hour test (None = all pass). swings: optional
    (swh_known, swl_known) from ``swing_known`` (computed from the bars if None).
    Returns one row per trade; ``trades.attrs['status_counts']`` counts every signal by outcome (see STATUS_NAMES)."""
    ex = EXITS[exit] if isinstance(exit, str) else exit
    t, (o, h, l, c) = _bar_arrays(bars)
    n = len(t)
    sp = _spread_array(spread_points_per_bar, n, point)
    okb = np.ones(n, np.bool_) if ok is None else np.ascontiguousarray(np.asarray(ok, dtype=np.bool_))
    swh, swl = swing_known(h, l) if swings is None else swings
    sig = signal_arrays(signals)
    res = run_arrays(o, h, l, c, sp, okb, swh, swl, sig, ex, floor_a, skip_a)
    return build_trades(t, sp, signals, sig, res, float(commission), ex.name)


def build_trades(t, sp, signals, sig, res: RawResult, commission: float, exit_name: str = "") -> pd.DataFrame:
    tk = np.nonzero(res.status == ST_OK)[0]
    d = sig["side"][tk]
    fill, dist, xpx = res.fill[tk], res.dist[tk], res.exit_px[tk]
    gross = d * (xpx - fill) / dist
    comm_r = commission / dist
    A = sig["A"][tk]
    out = pd.DataFrame({
        "sig_row": tk, "i_sig": sig["i_sig"][tk], "i_entry": res.i_ent[tk], "i_exit": res.i_exit[tk],
        "t_sig": t[sig["i_sig"][tk]], "t_entry": t[res.i_ent[tk]], "t_exit": t[res.i_exit[tk]], "side": d,
        "entry_type": np.where(sig["etype"][tk] == 1, "limit", "market"),
        "entry_px": fill, "stop_px": res.stop0[tk], "stop_dist": dist, "stop_dist_A": dist / A,
        "floor_applied": res.floored[tk], "stop_wrong_side": res.wrong[tk], "target_px": res.tgt_px[tk],
        "target_dist_A": np.abs(res.tgt_px[tk] - fill) / A, "exit_px": xpx,
        "r_gross": gross, "comm_r": comm_r, "r_net": gross - comm_r,
        "reason": np.array(REASON_NAMES, dtype=object)[res.reason[tk]],
        "bars_held": res.i_exit[tk] - res.i_ent[tk] + 1,
        "gap_stop": res.reason[tk] == RS_GAP, "exit": exit_name})
    if "setup" in signals.columns:
        out.insert(0, "setup", signals["setup"].to_numpy()[tk])
    out.attrs["status_counts"] = {STATUS_NAMES[k]: int((res.status == k).sum()) for k in range(len(STATUS_NAMES))}
    return out


# ------------------------------------------------------------------------------------------
# filters
# ------------------------------------------------------------------------------------------
FILTERS = ("none", "trend", "trend_session")


def apply_filter(signals: pd.DataFrame, filt: str, tf: str) -> pd.DataFrame:
    """none: all signals; trend: ``trend_ok``; trend_session: ``trend_ok & session_ok`` (H1 only). Applied BEFORE the
    one-position rule (it is applied to the signal list that ``simulate`` then runs through that rule)."""
    if filt == "none":
        return signals
    if filt == "trend":
        return signals[signals["trend_ok"].to_numpy(bool)]
    if filt == "trend_session":
        if tf != "H1":
            raise ValueError("trend_session exists on H1 only")
        return signals[signals["trend_ok"].to_numpy(bool) & signals["session_ok"].to_numpy(bool)]
    raise ValueError("unknown filter %r" % filt)


def filters_for(tf: str) -> tuple:
    return FILTERS if tf == "H1" else FILTERS[:2]
