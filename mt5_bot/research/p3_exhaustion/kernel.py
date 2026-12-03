# -*- coding: utf-8 -*-
"""Trade kernel of S15 (programme v1.21 s3p). A thin variant of the stage-3f kernel (research/p3_indicators/kernel.py, whose position manager
``_position`` is reused unchanged: same stops, floor 0.5 A, break-even, swing trail, spread and commission handling). What differs, because s3p
words it differently from s3c:

  * entry reference and 4 A skip: the stop must not be more than 4 A from the entry reference = the order price for stop and limit entries,
    the CLOSE of the signal bar for market entries (the stage-3 kernel uses the next open); decided at signal time.
  * exit TM: target = EMA20 of the last closed bar before the entry bar (``ema[start - 1]``, a fixed price), at most 32 bars; the signal is skipped
    when that target is less than 0.5 R beyond the entry reference (R = max(|ref - stop|, 0.5 A)); for a stop or limit entry this is evaluated at the fill
    (the target depends on the fill bar); a skipped filled order opens no position and frees the fill bar.
  * everything else as the stage-3f kernel: stop entry fills at max(price, open + spread) (short: min(price, open)), in the bar that fills a stop or
    limit order the protective stop counts if touched and the target does not (a market entry bar: both count, stop first), limit fills as s3c.
Signals carry no cancel level: cancellation by a trade below the low of X is encoded in ``expire_bars`` by the signal builder (the order lives up to
and including the first bar that trades below the low of X; the fill is checked first in that bar)."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_indicators import kernel as K
from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable

ST_TMR = 10
STATUS_NAMES = core.STATUS_NAMES + ["target_under_half_R"]
ET_MARKET, ET_LIMIT, ET_STOP = K.ET_MARKET, K.ET_LIMIT, K.ET_STOP
TM_MAX_BARS = 32
TM_MIN_R = 0.5
EXITS = {**{k: v for k, v in K.EXITS.items() if k in ("E1", "E2", "E3")},
         "TM": K.XSpec("TM", max_bars=TM_MAX_BARS, natural=True)}


@nb.njit(cache=True)
def _core3(o, h, l, c, sp, ok, swh, swl, ema, ecl, ech, sig_i, side, etype, eprice, sprice, expire, A,
           tgt_r, be_r, trail_on, max_bars, use_tm, floor_a, skip_a, trail_off,
           status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px):
    n = len(o)
    m = len(sig_i)
    free_from = 0
    for s in range(m):
        i = sig_i[s]
        d = side[s]
        status[s] = ST_OK_
        if i < free_from:
            status[s] = K.ST_BLOCKED
            continue
        if i < 0 or i + 1 > n - 1:
            status[s] = K.ST_NOBAR
            continue
        a = A[s]
        S = sprice[s]
        if not (a > 0.0) or not np.isfinite(a) or not np.isfinite(S) or (d != 1 and d != -1):
            status[s] = K.ST_BAD
            continue
        start = -1
        fill = 0.0
        if etype[s] == ET_MARKET:
            ref = c[i]
        else:
            ref = eprice[s]
            if not np.isfinite(ref):
                status[s] = K.ST_BAD
                continue
        # 4 A skip from the entry reference, decided at signal time
        if d > 0:
            far = ref - S
        else:
            far = S - ref
        if far > skip_a * a:
            status[s] = K.ST_FAR
            continue
        if etype[s] == ET_MARKET:
            j = i + 1
            if not ok[j]:
                status[s] = K.ST_SPREAD
                continue
            if d > 0:
                fill = o[j] + sp[j]
            else:
                fill = o[j]
            start = j
        else:
            ex = expire[s]
            if not np.isfinite(ex):
                ex = 0.0
            last = min(i + int(ex), n - 1)
            k = i + 1
            while k <= last:
                if ok[k]:
                    if etype[s] == ET_LIMIT:
                        if d > 0:
                            if l[k] + sp[k] <= ref:
                                fill = min(ref, o[k] + sp[k])
                                start = k
                                break
                        else:
                            if h[k] >= ref:
                                fill = max(ref, o[k])
                                start = k
                                break
                    else:
                        if d > 0:
                            if h[k] + sp[k] >= ref:
                                fill = max(ref, o[k] + sp[k])
                                start = k
                                break
                        else:
                            if l[k] <= ref:
                                fill = min(ref, o[k])
                                start = k
                                break
                k += 1
            if start < 0:
                status[s] = K.ST_NOFILL
                free_from = last if last > i else i
                continue
        nt = np.nan
        if use_tm:
            nt = ema[start - 1] if start >= 1 else np.nan
            if not np.isfinite(nt):
                status[s] = K.ST_NOTGT
                if etype[s] != ET_MARKET:
                    free_from = start
                continue
            rr = far
            if rr < floor_a * a:
                rr = floor_a * a
            if d > 0:
                gain = nt - ref
            else:
                gain = ref - nt
            if gain < 0.5 * rr:
                status[s] = ST_TMR
                if etype[s] != ET_MARKET:
                    free_from = start
                continue
        res = K._position(o, h, l, c, sp, swh, swl, ecl, ech, d, start, fill, S, a, np.nan, etype[s] != ET_MARKET, etype[s] == ET_STOP,
                          tgt_r, be_r, trail_on, False, max_bars, use_tm, nt, floor_a, trail_off)
        code = res[0]
        if code == 1:
            status[s] = K.ST_BEHIND
            if etype[s] != ET_MARKET:
                free_from = start
        elif code == 2:
            status[s] = K.ST_INCOMPLETE
            free_from = n
        else:
            status[s] = K.ST_OK
            i_ent[s] = start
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


ST_OK_ = K.ST_OK
SIGNAL_COLUMNS = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "A"]


def signal_arrays(sig: pd.DataFrame) -> dict:
    et = sig["entry_type"].to_numpy()
    if len(et) and not np.isin(et, ("market", "limit", "stop")).all():
        raise ValueError("entry_type must be market, limit or stop")
    i = np.ascontiguousarray(sig["i_sig"].to_numpy(np.int64))
    if len(i) > 1 and (np.diff(i) < 0).any():
        raise ValueError("signals must be sorted by i_sig")
    side = np.ascontiguousarray(sig["side"].to_numpy(np.int64))
    if len(side) and not np.isin(side, (-1, 1)).all():
        raise ValueError("side must be +1 / -1")
    f = lambda k: np.ascontiguousarray(sig[k].to_numpy(np.float64))     # noqa: E731
    return {"i_sig": i, "side": side,
            "etype": np.ascontiguousarray(np.where(et == "stop", ET_STOP, np.where(et == "limit", ET_LIMIT, ET_MARKET)).astype(np.int64)),
            "entry_price": f("entry_price"), "stop_price": f("stop_price"), "expire_bars": f("expire_bars"), "A": f("A")}


def run_arrays(o, h, l, c, sp, ok, swh, swl, ema, sig: dict, exit, floor_a=core.FLOOR_A, skip_a=core.SKIP_A) -> core.RawResult:
    ex = EXITS[exit] if isinstance(exit, str) else exit
    o, h, l, c, sp, swh, swl, ema = (writable(a, np.float64) for a in (o, h, l, c, sp, swh, swl, ema))
    n = len(o)
    nanarr = writable(np.full(n, np.nan), np.float64)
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
    _core3(o, h, l, c, sp, ok, swh, swl, ema, nanarr, nanarr, sig["i_sig"], sig["side"], sig["etype"], sig["entry_price"], sig["stop_price"],
           sig["expire_bars"], sig["A"], np.nan if ex.target_r is None else float(ex.target_r), np.nan if ex.be_r is None else float(ex.be_r),
           bool(ex.trail_swing), int(ex.max_bars), bool(ex.natural), float(floor_a), float(skip_a), core.TRAIL_OFFSET_A,
           st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    return core.RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
