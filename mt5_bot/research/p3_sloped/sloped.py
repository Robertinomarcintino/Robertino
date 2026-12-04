# -*- coding: utf-8 -*-
"""Programme s3ae (addendum 2): sloped structures. Detection from closed bars, eight classes, life, the five trades and the screening kernel.

Everything is evaluated bar by bar on closed bars; a pivot (3 bars each side, ties count as in the stage-3 swing code) is used only at the bar 3 after it.
Numbered decisions SL-1 .. are in findings.md."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable

HALF = 3
MIN_SPAN, MAX_SPAN = 20, 120
MIN_W1_A = 1.0
BREAK_A = 0.25
TOUCH_A = 0.1
BRK_STOP_A = 0.75
IN_STOP_A = 0.5
RETEST_BARS = 16
CLASSES = ("CH-UP", "CH-DN", "RANGE", "TRI-SYM", "TRI-ASC", "TRI-DESC", "WEDGE-UP", "WEDGE-DN")
TRADES = ("BREAK-2R", "BREAK-W", "RETEST-W", "IN-OPP", "IN-MID")
END_NAMES = {0: "open_at_data_end", 1: "break_up", 2: "break_down", 3: "time", 4: "cross"}
FOLKLORE = {"WEDGE-UP": "down", "WEDGE-DN": "up", "TRI-ASC": "up", "TRI-DESC": "down"}


def definitions() -> list:
    return [(c, t) for c in CLASSES for t in TRADES]


def variant_id(d, tf, track, group) -> str:
    return "SLP-%s-%s-%s-%s:%s" % (d[0], d[1], tf, track, group)


def rules_text(d) -> str:
    c, t = d
    tr = {"BREAK-2R": "after the break bar enter at the next open in the break direction; stop 0.75 A back inside the broken line (line value at the break bar); target 2 R",
          "BREAK-W": "after the break bar enter at the next open in the break direction; stop 0.75 A back inside the broken line (line value at the break bar); target the measured move W1 from the line",
          "RETEST-W": "after a break a limit order at the broken line (value at the break bar), valid 16 bars; stop 0.75 A beyond the line on the inside; target the measured move W1 from the line",
          "IN-OPP": "while the structure is live a bar whose low comes within 0.1 A of the lower line (or below) and closes above it: buy at the next open, stop 0.5 A below the line (value at that bar), target the opposite line (value at the entry bar); mirror at the upper line",
          "IN-MID": "as IN-OPP with the target the middle between the lines (value at the entry bar)"}[t]
    return ("S3ae | class %s | pivots 3 bars each side known 3 bars later; last two highs and last two lows alternating, first pivot 20..120 bars before the confirmation bar, close between the lines; "
            "A = ATR(14) at the confirmation bar, S = bars first to last pivot; classes by u, l (rise in A over S) and r = W1/W0; live until a close 0.25 A beyond a line, S bars, or lines cross | %s | "
            "every trade closed after at most S bars | kernel floor 0.5 A, skip 4 A, stop before target, bid bars, spread and commission | one position per definition and instrument | "
            "D-046, D-034, D-035, loader rules v5 | cm-mt5-0.1" % (c, tr))


# ------------------------------------------------------------------------------------------ classes
@nb.njit(cache=True)
def classify(u, l, r):
    """0 none, else index 1..8 into CLASSES (CH-UP, CH-DN, RANGE, TRI-SYM, TRI-ASC, TRI-DESC, WEDGE-UP, WEDGE-DN)."""
    if r >= 0.75 and r <= 1.33:
        if u > 1 and l > 1:
            return 1
        if u < -1 and l < -1:
            return 2
        if abs(u) <= 1 and abs(l) <= 1:
            return 3
    if r < 0.6:
        if u < -1 and l > 1:
            return 4
        if u > 1 and l > 1:
            return 7
        if u < -1 and l < -1:
            return 8
    if r < 0.75:
        if abs(u) <= 1 and l > 1:
            return 5
        if u < -1 and abs(l) <= 1:
            return 6
    return 0


def class_predicates(u, l, r) -> list:
    """The eight class conditions written out separately (used by the test that exactly one or none holds)."""
    return [u > 1 and l > 1 and 0.75 <= r <= 1.33, u < -1 and l < -1 and 0.75 <= r <= 1.33, abs(u) <= 1 and abs(l) <= 1 and 0.75 <= r <= 1.33,
            u < -1 and l > 1 and r < 0.6, abs(u) <= 1 and l > 1 and r < 0.75, u < -1 and abs(l) <= 1 and r < 0.75, u > 1 and l > 1 and r < 0.6, u < -1 and l < -1 and r < 0.6]


# ------------------------------------------------------------------------------------------ detection
@nb.njit(cache=True)
def _detect(c, A, swh, swl, min_span, max_span):
    n = len(c)
    mx = n // 2 + 8
    k0 = np.zeros(mx, np.int64)
    p1 = np.zeros(mx, np.int64)
    p4 = np.zeros(mx, np.int64)
    S = np.zeros(mx, np.int64)
    cls = np.zeros(mx, np.int8)
    Ast = np.zeros(mx)
    su = np.zeros(mx)
    sl = np.zeros(mx)
    U0 = np.zeros(mx)
    L0 = np.zeros(mx)
    W0 = np.zeros(mx)
    W1 = np.zeros(mx)
    uA = np.zeros(mx)
    lA = np.zeros(mx)
    rr = np.zeros(mx)
    endb = np.full(mx, -1, np.int64)
    endr = np.zeros(mx, np.int8)
    ns = 0
    live = False
    ended_bar = -1
    ph1 = -1
    ph2 = -1
    hv1 = 0.0
    hv2 = 0.0
    pl1 = -1
    pl2 = -1
    lv1 = 0.0
    lv2 = 0.0
    for b in range(n):
        if live:
            s = ns - 1
            Ub = U0[s] + su[s] * (b - k0[s])
            Lb = L0[s] + sl[s] * (b - k0[s])
            a = Ast[s]
            rs = 0
            if c[b] >= Ub + BREAK_A * a:
                rs = 1
            elif c[b] <= Lb - BREAK_A * a:
                rs = 2
            elif Ub <= Lb:
                rs = 4
            elif b - k0[s] >= S[s]:
                rs = 3
            if rs > 0:
                endb[s] = b
                endr[s] = rs
                live = False
                ended_bar = b
        ish = np.isfinite(swh[b])
        isl = np.isfinite(swl[b])
        if ish:
            ph1 = ph2
            hv1 = hv2
            ph2 = b - HALF
            hv2 = swh[b]
        if isl:
            pl1 = pl2
            lv1 = lv2
            pl2 = b - HALF
            lv2 = swl[b]
        if live or ended_bar == b or not (ish or isl):
            continue
        if ph1 < 0 or pl1 < 0:
            continue
        pos = np.array([ph1, ph2, pl1, pl2])
        typ = np.array([1, 1, 0, 0])
        od = np.argsort(pos)
        okk = True
        for q in range(3):
            if pos[od[q]] == pos[od[q + 1]] or typ[od[q]] == typ[od[q + 1]]:
                okk = False
        if not okk:
            continue
        P1 = pos[od[0]]
        P4 = pos[od[3]]
        if b - P1 < min_span or b - P1 > max_span:
            continue
        a = A[b]
        if not (a > 0.0) or not np.isfinite(a):
            continue
        suu = (hv2 - hv1) / (ph2 - ph1)
        sll = (lv2 - lv1) / (pl2 - pl1)
        Uk = hv2 + suu * (b - ph2)
        Lk = lv2 + sll * (b - pl2)
        w0 = (hv2 + suu * (P1 - ph2)) - (lv2 + sll * (P1 - pl2))
        w1 = (hv2 + suu * (P4 - ph2)) - (lv2 + sll * (P4 - pl2))
        if w1 < MIN_W1_A * a or not (w0 > 0.0):
            continue
        if not (c[b] >= Lk and c[b] <= Uk):
            continue
        Sx = P4 - P1
        u_ = suu * Sx / a
        l_ = sll * Sx / a
        r_ = w1 / w0
        cl = classify(u_, l_, r_)
        if cl == 0:
            continue
        k0[ns] = b
        p1[ns] = P1
        p4[ns] = P4
        S[ns] = Sx
        cls[ns] = cl
        Ast[ns] = a
        su[ns] = suu
        sl[ns] = sll
        U0[ns] = Uk
        L0[ns] = Lk
        W0[ns] = w0
        W1[ns] = w1
        uA[ns] = u_
        lA[ns] = l_
        rr[ns] = r_
        ns += 1
        live = True
    return (k0[:ns], p1[:ns], p4[:ns], S[:ns], cls[:ns], Ast[:ns], su[:ns], sl[:ns], U0[:ns], L0[:ns], W0[:ns], W1[:ns], uA[:ns], lA[:ns], rr[:ns], endb[:ns], endr[:ns])


STRUCT_KEYS = ("k0", "p1", "p4", "S", "cls", "A", "su", "sl", "U0", "L0", "W0", "W1", "u", "l", "r", "end", "reason")


def detect(h, l, c, A) -> dict:
    """Structures of one bar series (chart bars). A: ATR(14) per bar (NaN where undefined)."""
    swh, swl = core.swing_known(h, l, HALF)
    res = _detect(writable(c, np.float64), writable(A, np.float64), swh, swl, MIN_SPAN, MAX_SPAN)
    return dict(zip(STRUCT_KEYS, res))


def line_vals(st: dict, s: int, x):
    x = np.asarray(x)
    return st["U0"][s] + st["su"][s] * (x - st["k0"][s]), st["L0"][s] + st["sl"][s] * (x - st["k0"][s])


# ------------------------------------------------------------------------------------------ signals
def last_live_bar(st: dict, s: int, n: int) -> int:
    """Last bar at whose close the structure is still live (the end bar itself is not live)."""
    return int(st["end"][s]) - 1 if st["reason"][s] > 0 else n - 1


def touches(h, l, c, st: dict, s: int, n: int):
    """Bars of structure s with a touch of the lower line (long signal) or upper line (short signal) while live. A bar that qualifies on both sides gives no signal (SL-9).
    Returns (bars, side, n_both)."""
    k0, last, a = int(st["k0"][s]), last_live_bar(st, s, n), st["A"][s]
    if last < k0:
        return np.zeros(0, np.int64), np.zeros(0, np.int64), 0
    x = np.arange(k0, last + 1)
    Ub, Lb = line_vals(st, s, x)
    tl = (l[x] <= Lb + TOUCH_A * a) & (c[x] > Lb)
    tu = (h[x] >= Ub - TOUCH_A * a) & (c[x] < Ub)
    both = tl & tu
    tl, tu = tl & ~both, tu & ~both
    bars = np.r_[x[tl], x[tu]]
    side = np.r_[np.ones(int(tl.sum()), np.int64), -np.ones(int(tu.sum()), np.int64)]
    o = np.argsort(bars, kind="stable")
    return bars[o], side[o], int(both.sum())


def build_signals(h, l, c, st: dict, cls_idx: int, trade: str) -> dict:
    """Signal arrays (sorted by signal bar) of one definition: i (signal bar), side, etype (0 market, 1 limit), eprice, sprice, expire, ntgt, tmode (0: 2 R, 1: natural), A, maxb, sid."""
    n = len(c)
    rows = []
    for s in np.nonzero(st["cls"] == cls_idx)[0]:
        a, S = st["A"][s], int(st["S"][s])
        if trade.startswith("BREAK") or trade.startswith("RETEST"):
            rs = st["reason"][s]
            if rs not in (1, 2):
                continue
            e = int(st["end"][s])
            Ue, Le = line_vals(st, s, e)
            W1 = st["W1"][s]
            if rs == 1:
                d, line, stop, tgt = 1, Ue, Ue - BRK_STOP_A * a, Ue + W1
            else:
                d, line, stop, tgt = -1, Le, Le + BRK_STOP_A * a, Le - W1
            if trade == "BREAK-2R":
                rows.append((e, d, 0, np.nan, stop, 0, np.nan, 0, a, S, s))
            elif trade == "BREAK-W":
                rows.append((e, d, 0, np.nan, stop, 0, tgt, 1, a, S, s))
            else:
                rows.append((e, d, 1, line, stop, RETEST_BARS, tgt, 1, a, S, s))
        else:
            bars, side, _ = touches(h, l, c, st, s, n)
            for b, d in zip(bars, side):
                U1, L1 = line_vals(st, s, b + 1)
                Ub, Lb = line_vals(st, s, b)
                if d > 0:
                    stop, tgt = Lb - IN_STOP_A * a, (U1 if trade == "IN-OPP" else 0.5 * (U1 + L1))
                else:
                    stop, tgt = Ub + IN_STOP_A * a, (L1 if trade == "IN-OPP" else 0.5 * (U1 + L1))
                rows.append((int(b), int(d), 0, np.nan, float(stop), 0, float(tgt), 1, a, S, s))
    if not rows:
        z = np.zeros(0)
        return {"i": z.astype(np.int64), "side": z.astype(np.int64), "etype": z.astype(np.int64), "eprice": z, "sprice": z, "expire": z.astype(np.int64), "ntgt": z,
                "tmode": z.astype(np.int64), "A": z, "maxb": z.astype(np.int64), "sid": z.astype(np.int64)}
    arr = list(zip(*rows))
    dt = [np.int64, np.int64, np.int64, np.float64, np.float64, np.int64, np.float64, np.int64, np.float64, np.int64, np.int64]
    out = dict(zip(("i", "side", "etype", "eprice", "sprice", "expire", "ntgt", "tmode", "A", "maxb", "sid"), (np.asarray(a_, t_) for a_, t_ in zip(arr, dt))))
    o = np.argsort(out["i"], kind="stable")
    return {k: v[o] for k, v in out.items()}


# ------------------------------------------------------------------------------------------ kernel
@nb.njit(cache=True)
def _core_sl(o, h, l, c, sp, ok, sig_i, side, etype, eprice, sprice, expire, ntgt, tmode, A, maxb, floor_a, skip_a,
             status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, tgt_px):
    """Stage-3 kernel conventions (core._core) with per-signal maximum bars and per-signal target (2 R of the floored distance, or a level)."""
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
        if tmode[s] == 1 and not np.isfinite(ntgt[s]):
            status[s] = core.ST_NOTGT
            continue
        start = -1
        fill = 0.0
        if etype[s] == 0:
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
            L = eprice[s]
            if not np.isfinite(L):
                status[s] = core.ST_BAD
                continue
            dl = L - S if d > 0 else S - L
            if dl > skip_a * a:
                status[s] = core.ST_FAR
                continue
            last = min(i + int(expire[s]), n - 1)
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
                k += 1
            if start < 0:
                status[s] = core.ST_NOFILL
                free_from = last if last > i else i
                continue
        raw = fill - S if d > 0 else S - fill
        dd = raw
        fl = False
        if raw < floor_a * a:
            dd = floor_a * a
            fl = True
        stop = fill - dd if d > 0 else fill + dd
        if tmode[s] == 1:
            tgt = ntgt[s]
            if (d > 0 and tgt <= fill) or (d < 0 and tgt >= fill):
                status[s] = core.ST_BEHIND
                continue
        else:
            tgt = fill + d * 2.0 * dd
        kend = start + maxb[s] - 1
        k = start
        done = False
        lim_first = etype[s] == 1
        while k <= kend and k <= n - 1:
            xpx = 0.0
            rs = core.RS_NONE
            if d > 0:
                if o[k] <= stop:
                    xpx = o[k]
                    rs = core.RS_GAP
                elif l[k] <= stop:
                    xpx = stop
                    rs = core.RS_STOP
                elif not (lim_first and k == start) and h[k] >= tgt:
                    xpx = tgt
                    rs = core.RS_TARGET
            else:
                ao = o[k] + sp[k]
                if ao >= stop:
                    xpx = ao
                    rs = core.RS_GAP
                elif h[k] + sp[k] >= stop:
                    xpx = stop
                    rs = core.RS_STOP
                elif not (lim_first and k == start) and l[k] + sp[k] <= tgt:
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


def run_sl(o, h, l, c, sp, ok, sg: dict, floor_a: float = core.FLOOR_A, skip_a: float = core.SKIP_A) -> dict:
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    m = len(sg["i"])
    r = {"status": np.zeros(m, np.int8), "i_ent": np.full(m, -1, np.int64), "i_exit": np.full(m, -1, np.int64), "fill": np.full(m, np.nan), "stop0": np.full(m, np.nan),
         "dist": np.full(m, np.nan), "exit_px": np.full(m, np.nan), "reason": np.zeros(m, np.int8), "floored": np.zeros(m, np.bool_), "tgt_px": np.full(m, np.nan)}
    _core_sl(o, h, l, c, sp, ok, writable(sg["i"], np.int64), writable(sg["side"], np.int64), writable(sg["etype"], np.int64), writable(sg["eprice"], np.float64),
             writable(sg["sprice"], np.float64), writable(sg["expire"], np.int64), writable(sg["ntgt"], np.float64), writable(sg["tmode"], np.int64), writable(sg["A"], np.float64),
             writable(sg["maxb"], np.int64), float(floor_a), float(skip_a), r["status"], r["i_ent"], r["i_exit"], r["fill"], r["stop0"], r["dist"], r["exit_px"], r["reason"], r["floored"], r["tgt_px"])
    return r


# ------------------------------------------------------------------------------------------ part 1 scans (descriptive)
CTRL_LOOK = 20
HMAX = MAX_SPAN


@nb.njit(cache=True)
def scan_break(h, l, c, e, d, k0, line0, slope, tgt, S):
    """After a break at bar e (direction d): 1 target reached (a bar's high / low counts before its close) before a close back inside the structure (close at or inside the broken line),
    2 closed back inside first, 3 S bars passed with neither, 4 data end first."""
    n = len(c)
    last = min(e + S, n - 1)
    for x in range(e + 1, last + 1):
        ln = line0 + slope * (x - k0)
        if d > 0:
            if h[x] >= tgt:
                return 1
            if c[x] <= ln:
                return 2
        else:
            if l[x] <= tgt:
                return 1
            if c[x] >= ln:
                return 2
    return 3 if e + S <= n - 1 else 4


@nb.njit(cache=True)
def control_events(h, l, c, A, d, back_a):
    """Control events of direction d: close beyond the 20-bar high (low) by 0.25 A. For each: running best excursion (in A of the event bar, from the 20-bar extreme) at horizons 1..HMAX
    of the bars after the event up to and including the first close back by back_a A (back_a 0.25: literal reading; 0: at the level), offset of that close back (0 = none within HMAX),
    and the last offset available in the data. Returns (bars, exc[nev, HMAX], cb, avail)."""
    n = len(c)
    cnt = 0
    bars = np.zeros(n, np.int64)
    for b in range(CTRL_LOOK, n):
        a = A[b]
        if not (a > 0.0) or not np.isfinite(a):
            continue
        if d > 0:
            lv = h[b - CTRL_LOOK]
            for q in range(b - CTRL_LOOK, b):
                if h[q] > lv:
                    lv = h[q]
            if c[b] >= lv + BREAK_A * a:
                bars[cnt] = b
                cnt += 1
        else:
            lv = l[b - CTRL_LOOK]
            for q in range(b - CTRL_LOOK, b):
                if l[q] < lv:
                    lv = l[q]
            if c[b] <= lv - BREAK_A * a:
                bars[cnt] = b
                cnt += 1
    exc = np.full((cnt, HMAX), np.nan)
    cb = np.zeros(cnt, np.int64)
    avail = np.zeros(cnt, np.int64)
    for q in range(cnt):
        b = bars[q]
        a = A[b]
        if d > 0:
            lv = h[b - CTRL_LOOK]
            for z in range(b - CTRL_LOOK, b):
                if h[z] > lv:
                    lv = h[z]
        else:
            lv = l[b - CTRL_LOOK]
            for z in range(b - CTRL_LOOK, b):
                if l[z] < lv:
                    lv = l[z]
        avail[q] = min(HMAX, n - 1 - b)
        best = -1e300
        stopped = False
        for off in range(1, HMAX + 1):
            x = b + off
            if x > n - 1:
                break
            if not stopped:
                ex = (h[x] - lv) / a if d > 0 else (lv - l[x]) / a
                if ex > best:
                    best = ex
                if d > 0 and c[x] <= lv - back_a * a:
                    stopped = True
                    cb[q] = off
                elif d < 0 and c[x] >= lv + back_a * a:
                    stopped = True
                    cb[q] = off
            exc[q, off - 1] = best
    return bars[:cnt], exc, cb, avail


def control_share(exc, cb, avail, m_a: float, S: int) -> tuple:
    """Share of control events that reach m_a (in A) within S bars before closing back; events whose S bars are not all available (and no close back) are not resolved. Returns (share, n_resolved)."""
    if len(cb) == 0:
        return np.nan, 0
    res = ((cb > 0) & (cb <= S)) | (avail >= S)
    if not res.any():
        return np.nan, 0
    hit = exc[:, S - 1] >= m_a
    return float(hit[res].mean()), int(res.sum())


@nb.njit(cache=True)
def scan_touch(h, l, c, b, d, k0, U0, su, L0, sl, a, S):
    """Touch of the lower (d = 1) or upper line at bar b. From the entry bar b+1 for S bars: reached the middle, reached the opposite line (values at b+1), before a close beyond the touched line by
    0.25 A. Returns (reach_mid, reach_opp, failed_first, resolved)."""
    n = len(c)
    j = b + 1
    if j > n - 1:
        return False, False, False, False
    Uj = U0 + su * (j - k0)
    Lj = L0 + sl * (j - k0)
    mid = 0.5 * (Uj + Lj)
    last = min(b + S, n - 1)
    rm = False
    for x in range(j, last + 1):
        if d > 0:
            if h[x] >= Uj:
                return True, True, False, True
            if h[x] >= mid:
                rm = True
            if c[x] <= L0 + sl * (x - k0) - BREAK_A * a:
                return rm, False, True, True
        else:
            if l[x] <= Lj:
                return True, True, False, True
            if l[x] <= mid:
                rm = True
            if c[x] >= U0 + su * (x - k0) + BREAK_A * a:
                return rm, False, True, True
    return rm, False, False, b + S <= n - 1
