# -*- coding: utf-8 -*-
"""Lead's second logic audit of a run of the exact-indicator track (run log O-204 / O-205; first used for P3-0201): every unit of the frozen list is simulated once more on the zone-1 candles by a plain Python loop written for this audit from
the text of the frozen addendum (section 3), and the trades are compared one for one with the stored trades of the run. The run's position kernel is not called.

What is taken from the engine as input (not re-derived here): the candles and the cost model's spread and entry-hour test at each close (loader), and the indicator copies' output arrays (marks,
states, own levels). The turning of these arrays into entries and exits is done here: marks as they are, a state flip, both marks on one candle ignored, warm-up candles discarded, the fill at
the close of the signal candle, the stop of 1.5 x ATR(14) with an ATR computed here, own fixed levels, own trailing line, close and reverse at the opposite signal, own exit mark, state exit.
Entries of the kinds "zone" and "any" take the engine's event arrays (a table look-up of the event names), the two other kinds are derived here and compared with the engine's arrays.

Round six (part E): the break-even stop, the trailing-band stop (the line read at each close) and the r-multiple target are plain loops here too, from the briefs (frames F15/F30/BE, TR_*, T2/T3, the ONLY frames through the exit
rule's fields), cross-checked against the kernel on random candles for all 45 frames (tests/test_p3_exact_audit_resim.py).

Zone 1 only: the candles of zones 2 and 3 may not be read again (marker spent).
All units of the list have one bar size. Usage: python audit_part2_resim.py <run_dir> <units.json> <list sha256> <out_dir>"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_exact import data as DATA    # noqa: E402
from research.p3_exact import engine as E     # noqa: E402
from research.p3_exact import signals as S    # noqa: E402
from research.p3_exact import units as U      # noqa: E402
from research.p3_exact_audit.lean_trades import instrument_plan, read_instrument_batch  # noqa: E402

run_dir, list_path, list_sha, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])


def wilder_atr(h, l, c, n=14):
    tr = np.empty(len(h))
    tr[0] = h[0] - l[0]
    pc = c[:-1]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    a = np.full(len(h), np.nan)
    if len(h) >= n:
        a[n - 1] = tr[:n].mean()
        for i in range(n, len(h)):
            a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def flips(state):
    """A state that becomes +1 is a buy event, that becomes -1 a sell event; only when the candle before has a defined, different value."""
    s = [float(x) for x in state]
    lo, sh = [False] * len(s), [False] * len(s)
    for k in range(1, len(s)):
        a, b = s[k - 1], s[k]
        if a == a and b == b and a != b and abs(a) != float("inf") and abs(b) != float("inf"):
            lo[k] = b == 1.0
            sh[k] = b == -1.0
    return lo, sh


def truthy(x):
    out = []
    for v in np.asarray(x).tolist():
        if isinstance(v, bool):
            out.append(v)
        else:
            out.append(v == v and v != 0.0)
    return out


def fin(x):
    return x == x and abs(x) != float("inf")


def align_state(t, step_c, th, step_h, raw):
    """Round five (pairs with the filter on the larger bar size), plain loop: A's value at the close of chart candle i = the value of the last larger candle that has CLOSED at or before that time (a larger
    candle that closes at the same instant counts); NaN before the first. t = chart candle open times, th = larger candle open times (both sorted), raw = A's output on the larger candles."""
    out, m = [], -1
    for i in range(len(t)):
        close_i = int(t[i]) + step_c
        while m + 1 < len(th) and int(th[m + 1]) + step_h <= close_i:
            m += 1
        out.append(raw[m] if m >= 0 else float("nan"))
    return out


def gate_lists(b_lo, b_sh, both_none, state):
    """The gate of a pair unit from its three ingredients: marks of B (a candle that carries both marks is a candle with no mark when both_none), A's aligned state: buy only while the state is +1, sell only
    while it is -1 (NaN and 0 let nothing through)."""
    n = len(b_lo)
    lo = [b_lo[k] and not (both_none and b_sh[k]) and state[k] == 1.0 for k in range(n)]
    sh = [b_sh[k] and not (both_none and b_lo[k]) and state[k] == -1.0 for k in range(n)]
    return lo, sh


def own_warmup(comps, t, step_c, th):
    """Warm-up end in chart candles = the latest over the components. comps = [(warm-up bars, None for a component on the chart's own candles or the larger bar size's step in seconds)]. A larger-size component warms up at
    the first chart candle whose close is at or after the close of the larger candle number ``warm-up bars``; when the larger series is shorter than that every chart candle is warm-up (n)."""
    n, w = len(t), 0
    for bars, step in comps:
        if step is None:
            w = max(w, bars)
        elif bars >= len(th):
            w = max(w, n)
        else:
            target = int(th[bars]) + step
            first = n
            for i in range(n):
                if int(t[i]) + step_c >= target:
                    first = i
                    break
            w = max(w, first)
    return w


def swing_exit_flags(h, l, c, L):
    """Round five (structure exit), plain loops from the text of the addendum: swing low at candle i when low[i] is strictly below the lows of the L candles before and the L candles after; swing high mirrored;
    at candle j the last swing is the one with the greatest i with i + L <= j - 1. A buy ends at the close of j when the close is below that swing low, a sell when the close is above that swing high."""
    n = len(c)
    sw_lo, sw_hi = {}, {}
    for i in range(L, n - L):
        if all(l[i] < l[q] for q in range(i - L, i)) and all(l[i] < l[q] for q in range(i + 1, i + L + 1)):
            sw_lo[i] = l[i]
        if all(h[i] > h[q] for q in range(i - L, i)) and all(h[i] > h[q] for q in range(i + 1, i + L + 1)):
            sw_hi[i] = h[i]
    fl, fs = [False] * n, [False] * n
    for j in range(n):
        cand = [i for i in sw_lo if i + L <= j - 1]
        if cand and c[j] < sw_lo[max(cand)]:
            fl[j] = True
        cand = [i for i in sw_hi if i + L <= j - 1]
        if cand and c[j] > sw_hi[max(cand)]:
            fs[j] = True
    return fl, fs


PB_COUNT = {"waits started": 0, "missed": 0, "cancelled": 0, "restarted": 0, "open at the end of the data": 0}


def walk(n, o, h, l, c, sp, spc, okc, atr, lo, sh, xl, xs, warm, ex, st_l, st_s, tg_l, tg_s, not_taken, ok_open=None, em=None, qfl=None, qfs=None):
    """One setup over the candles. Returns the list of finished trades (signal index, side, exit index, fill, stop distance, exit price, reason).
    em = the unit's pullback entry mode (None = fill at the close of the signal candle); qfl / qfs = the structure exit flags of swing_exit_flags (None = no structure exit)."""
    mode, tmode = ex["stop"]["mode"], ex["target"]["mode"]
    assert mode in ("atr", "breakeven", "trail_band", "own_fixed", "own_trailing"), "stop mode %s is not in this audit" % mode
    assert tmode in ("none", "own_fixed", "r_multiple"), "target mode %s is not in this audit" % tmode
    atr_like = mode in ("atr", "breakeven", "trail_band")                  # round six (part E): first stop = mult x ATR(14) of the signal candle; R = that distance
    mult = float((ex["stop"]["init"] if mode == "trail_band" else ex["stop"]).get("mult", 1.5))
    trig_r = float(ex["stop"].get("trigger_r", 1.0))                      # break-even: once a candle has reached fill +/- trig_r x R the stop is the fill price from the NEXT candle on
    r_tgt = float(ex["target"].get("r", 0.0))                             # r_multiple target: fill +/- r x R
    as_is = bool(ex["stop"].get("follow_as_is", False))
    buy_ok, sell_ok = ex["sides"] in ("both", "long"), ex["sides"] in ("both", "short")
    opp = bool(ex["opposite_exits"])
    out = []
    pos, fill, dist, stop, tgt, moved, sig = 0, 0.0, 0.0, 0.0, None, False, -1
    wait = None                                                        # [side, signal candle, level, touched] while a pullback wait is on

    def open_checks(new, f, kk, ok_here):
        """The entry checks at candle kk with fill price f; returns (stop distance, stop price, target) or None (counted)."""
        if atr_like:
            a = atr[kk]
            if not (fin(a) and a > 0):
                not_taken["ATR not defined"] += 1
                return None
        if not ok_here:
            not_taken["entry-hour spread test not met at the close"] += 1
            return None
        t_ = None
        if atr_like:
            d_ = mult * atr[kk]
            s_ = f - new * d_
        else:
            lv = st_l[kk] if new > 0 else st_s[kk]
            if not fin(lv):
                not_taken["own stop level missing"] += 1
                return None
            d_ = new * (f - lv)
            if not d_ > 0:
                not_taken["own stop level on the wrong side"] += 1
                return None
            s_ = lv
        if tmode == "r_multiple":
            t_ = f + new * r_tgt * d_
        elif tmode == "own_fixed":
            tv = tg_l[kk] if new > 0 else tg_s[kk]
            if not fin(tv):
                not_taken["own target level missing"] += 1
                return None
            if not new * (tv - f) > 0:
                not_taken["own target level on the wrong side"] += 1
                return None
            t_ = tv
        return d_, s_, t_

    def band_read(kk):
        """trail_band: the line of candle kk is read at its close; it becomes the stop (for the later candles) when it is defined, on the protective side of that close and better than the stop; never moved back."""
        nonlocal stop, moved
        lv_ = st_l[kk] if pos > 0 else st_s[kk]
        if fin(lv_) and ((pos > 0 and lv_ < c[kk] and lv_ > stop) or (pos < 0 and lv_ > c[kk] and lv_ < stop)):
            stop, moved = lv_, True

    for k in range(n):
        if pos > 0:                                                    # an open buy inside candle k (bid prices)
            if o[k] <= stop:
                out.append((sig, 1, k, fill, dist, o[k], "gap_stop"))
                pos = 0
            elif l[k] <= stop:
                out.append((sig, 1, k, fill, dist, stop, "trailing_stop" if moved else "stop"))
                pos = 0
            elif tgt is not None and h[k] >= tgt:
                out.append((sig, 1, k, fill, dist, tgt, "target"))
                pos = 0
            elif mode == "own_trailing":
                lv = st_l[k]
                if fin(lv) and ((as_is and lv != stop) or lv > stop):
                    stop, moved = lv, True
            elif mode == "breakeven":
                if not moved and h[k] >= fill + trig_r * dist:
                    stop, moved = fill, True
            elif mode == "trail_band":
                band_read(k)
        elif pos < 0:                                                  # an open sell inside candle k (ask = bid + spread of the candle)
            if o[k] + sp[k] >= stop:
                out.append((sig, -1, k, fill, dist, o[k] + sp[k], "gap_stop"))
                pos = 0
            elif h[k] + sp[k] >= stop:
                out.append((sig, -1, k, fill, dist, stop, "trailing_stop" if moved else "stop"))
                pos = 0
            elif tgt is not None and l[k] + sp[k] <= tgt:
                out.append((sig, -1, k, fill, dist, tgt, "target"))
                pos = 0
            elif mode == "own_trailing":
                lv = st_s[k]
                if fin(lv) and ((as_is and lv != stop) or lv < stop):
                    stop, moved = lv, True
            elif mode == "breakeven":
                if not moved and l[k] <= fill - trig_r * dist:
                    stop, moved = fill, True
            elif mode == "trail_band":
                band_read(k)
        if wait is not None and pos == 0:                              # pullback wait: is the level touched inside candle k?
            side, s0, lvl, touched = wait
            hit = (l[k] <= lvl) if side > 0 else (h[k] + sp[k] >= lvl)
            if hit:
                wait[3] = True
                if em["trigger"] == "touch" and k == n - 1:            # R5 (round six): no pullback entry on the last candle of the data
                    not_taken["signal on the last candle of the data"] += 1
                    wait = None
                elif em["trigger"] == "touch":                         # limit fill at the level, or at the open when the candle opens beyond it (the lead's values, round five)
                    if side > 0:
                        f = o[k] + sp[k] if o[k] <= lvl else lvl + sp[k]
                    else:
                        f = o[k] if o[k] + sp[k] >= lvl else lvl
                    r_ = open_checks(side, f, k - 1, ok_open[k])        # ATR and own levels of the candle BEFORE the fill candle (no look-ahead); the entry-hour test of the fill candle
                    if r_ is not None:
                        pos, fill, (dist, stop, tgt), moved, sig = side, f, r_, False, s0
                        wait = None
                        if pos > 0 and l[k] <= stop:                   # the stop IS tested on the fill candle itself (bid low / ask high); targets and own trailing lines are not
                            out.append((sig, 1, k, fill, dist, stop, "stop"))
                            pos = 0
                        elif pos < 0 and h[k] + sp[k] >= stop:
                            out.append((sig, -1, k, fill, dist, stop, "stop"))
                            pos = 0
                        elif mode == "trail_band":                     # the line of the fill candle is read at its close and works from the next candle
                            band_read(k)
        if k <= warm:
            continue
        if em is not None and wait is not None and pos == 0 and k > wait[1]:        # R4 (round six): the wait is cancelled by every event that would close a trade of its side at this close: own exit mark / state
            if (wait[0] > 0 and (xl[k] or (qfl is not None and qfl[k]))) or (wait[0] < 0 and (xs[k] or (qfs is not None and qfs[k]))):       # leaving the side (in a pair the opposite mark of B), structure exit
                PB_COUNT["cancelled"] += 1
                wait = None
        b, s = lo[k], sh[k]
        if b and s:                                                    # both marks on one candle: both ignored
            b = s = False
        new = 0
        if pos == 0:
            if b or s:
                new = 1 if b else -1
                if em is not None and wait is not None and wait[0] != new:
                    PB_COUNT["cancelled"] += 1
                    wait = None
        else:
            if (b and pos < 0) or (s and pos > 0):
                if opp:                                                # the opposite signal closes at this close and opens the opposite trade
                    px = c[k] if pos > 0 else c[k] + spc[k]
                    out.append((sig, pos, k, fill, dist, px, "opposite_signal_at_close"))
                    pos = 0
                    new = 1 if b else -1
            if pos != 0 and ((pos > 0 and xl[k]) or (pos < 0 and xs[k])):           # own exit mark / state no longer on the trade's side
                px = c[k] if pos > 0 else c[k] + spc[k]
                out.append((sig, pos, k, fill, dist, px, "own_exit_at_close"))
                pos = 0
            if pos != 0 and qfl is not None and ((pos > 0 and qfl[k]) or (pos < 0 and qfs[k])):       # structure exit at the close
                px = c[k] if pos > 0 else c[k] + spc[k]
                out.append((sig, pos, k, fill, dist, px, "structure_exit_at_close"))
                pos = 0
        if new:
            if (new > 0 and not buy_ok) or (new < 0 and not sell_ok):
                not_taken["side not traded by the setup"] += 1
                new = 0
            elif k == n - 1:
                not_taken["signal on the last candle of the data"] += 1
                new = 0
        if new:
            if em is not None:                                         # a mark starts a wait (a restart when one of the same side is on); the entry cannot happen on this candle
                if wait is not None:
                    PB_COUNT["restarted"] += 1
                PB_COUNT["waits started"] += 1
                rng = h[k] - l[k]
                wait = [new, k, (h[k] - em["level"] * rng) if new > 0 else (l[k] + em["level"] * rng), False]
                new = 0
            else:
                f = c[k] + spc[k] if new > 0 else c[k]
                r_ = open_checks(new, f, k, okc[k])
                if r_ is not None:
                    pos, fill, (dist, stop, tgt), moved, sig = new, f, r_, False, k
                    if mode == "trail_band":                                   # the fill candle's own line is read at its close (the fill)
                        band_read(k)
        if em is not None and em["trigger"] == "close_back" and wait is not None and pos == 0 and wait[1] < k and wait[3]:
            if ((wait[0] > 0 and c[k] > wait[2]) or (wait[0] < 0 and c[k] < wait[2])) and k == n - 1:     # R5
                not_taken["signal on the last candle of the data"] += 1
                wait = None
            elif (wait[0] > 0 and c[k] > wait[2]) or (wait[0] < 0 and c[k] < wait[2]):
                f = c[k] + spc[k] if wait[0] > 0 else c[k]
                r_ = open_checks(wait[0], f, k, okc[k])
                if r_ is not None:
                    pos, fill, (dist, stop, tgt), moved, sig = wait[0], f, r_, False, wait[1]
                    if mode == "trail_band":
                        band_read(k)
                    wait = None
        if wait is not None and k >= wait[1] + em["wait"]:             # the window ends without an entry
            PB_COUNT["missed"] += 1
            wait = None
    if wait is not None:
        PB_COUNT["open at the end of the data"] += 1
    return out


def near(a, b):
    return abs(a - b) <= max(1.5e-6, 1e-8 * abs(b))


units, header, _ = U.load_unit_list(list_path, list_sha)
TFS = sorted({u.tf for u in units})
assert len(TFS) == 1, TFS
TF = TFS[0]
DAY = U.TF_SECONDS[TF]                   # length of one candle of the list, in seconds (the name is kept from the daily list)
RUN = run_dir.name
# zone-1 rows only (I-067): the instruments of the list are cut into batches (one pass over the unit ids); the rows of a batch are read in chunks with the columns compared, when its first instrument is
# reached, and the rows of one unit are taken by position when the unit is reached (no dict of frames). Memory is bounded by the batch, not by the file.
TRADE_COLS = ["unit_id", "t_signal", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "exit_reason"]
TRADES_FILE = run_dir / "tables" / "trades_all_units.csv.gz"
_inst_of_unit = {u.unit_id: u.instrument for u in units}
BATCHES, UNIT_INSTRUMENT = instrument_plan(TRADES_FILE, (1,), _inst_of_unit.get)
_batch_of = {sym: k for k, b in enumerate(BATCHES) for sym in b}
_cur = {"k": None, "tr": None, "order": None, "start": None, "pos": None}


def rows_of_unit(uid, sym):
    k = _batch_of.get(sym)
    if k is None:                                                     # no zone-1 trade of this instrument in the file
        return None
    if _cur["k"] != k:
        _cur.update(k=k, tr=None, order=None, start=None, pos=None)   # release the previous batch first
        tr = read_instrument_batch(TRADES_FILE, TRADE_COLS, (1,), UNIT_INSTRUMENT, BATCHES[k], cat_cols=("unit_id", "exit_reason"))
        codes = tr["unit_id"].cat.codes.to_numpy()
        order = np.argsort(codes, kind="stable")                      # rows of one unit together, in file order
        _cur.update(k=k, tr=tr, order=order, start=np.searchsorted(codes[order], np.arange(len(tr["unit_id"].cat.categories) + 1)),
                    pos={c: i for i, c in enumerate(tr["unit_id"].cat.categories)})
    i = _cur["pos"].get(uid)
    st = _cur["start"]
    return None if i is None or st[i] == st[i + 1] else _cur["tr"].iloc[_cur["order"][st[i]:st[i + 1]]]


by_sym = {}
for u in units:
    by_sym.setdefault(u.instrument, []).append(u)
tot = {"units": 0, "stored trades compared": 0, "trades of the audit": 0, "same in every field": 0, "stored trade missing in the audit": 0, "audit trade missing in the stored file": 0,
       "side differs": 0, "exit candle differs": 0, "exit reason differs": 0, "fill differs": 0, "stop distance differs": 0, "exit price differs": 0, "R differs": 0}
derive = {"entries derived here (marks, flip, pair gate)": 0, "of them equal to the engine's event arrays": 0, "entries taken from the engine (zone, any)": 0, "warm-up end derived here": 0, "of them equal to the engine's": 0}
not_taken = {k: 0 for k in ("side not traded by the setup", "signal on the last candle of the data", "ATR not defined", "entry-hour spread test not met at the close", "own stop level missing",
                            "own stop level on the wrong side", "own target level missing", "own target level on the wrong side")}
diff_rows, unit_rows = [], []
for sym in sorted(by_sym):
    ch = DATA.prepare(sym, TF)
    t = np.asarray(ch.t, np.int64)
    n = len(t)
    o, h, l, c, sp = (np.asarray(x, np.float64).tolist() for x in (ch.o, ch.h, ch.l, ch.c, ch.sp))
    spc_a, okc_a, _ = ch.close_costs()
    spc, okc = np.asarray(spc_a, np.float64).tolist(), np.asarray(okc_a, bool).tolist()
    atr = wilder_atr(np.asarray(ch.h, np.float64), np.asarray(ch.l, np.float64), np.asarray(ch.c, np.float64), 14).tolist()
    cache = {}
    hcharts = {}
    sw_cache = {}
    ok_open = np.asarray(ch.ok, bool).tolist()
    t_end = int(t[-1]) + DAY
    for u in by_sym[sym]:
        ex = u.exit
        assert u.fill_at == "signal_close" and int(ex["max_bars"]) == 0
        assert int((ex["stop"]["init"] if ex["stop"]["mode"] == "trail_band" else ex["stop"]).get("atr_len", 14)) == 14
        hch = None
        if u.htf:                                                      # pairs with the filter on the larger bar size (round five, part M)
            if u.htf not in hcharts:
                hcharts[u.htf] = DATA.prepare(sym, u.htf)
            hch = hcharts[u.htf]
        ev = E.unit_events(u, ch, hch, cache=cache)
        ctx = E.IndicatorContext(u, ch, hch, cache)
        op = u.entry["op"]
        if op == "marks":
            lk, sk = u.entry.get("long_key"), u.entry.get("short_key")
            lo = truthy(ctx.get(u.entry["comp"], lk)) if lk else [False] * n
            sh = truthy(ctx.get(u.entry["comp"], sk)) if sk else [False] * n
        elif op == "flip":
            lo, sh = flips(ctx.get(u.entry["comp"], u.entry["key"]))
        elif op == "gate" and u.entry["events"]["op"] == "marks":      # the pair: marks of B filtered by the state of A, derived here (A on the larger bar size aligned by align_state)
            nd = u.entry["events"]
            lk, sk = nd.get("long_key"), nd.get("short_key")
            b_lo = truthy(ctx.get(nd["comp"], lk)) if lk else [False] * n
            b_sh = truthy(ctx.get(nd["comp"], sk)) if sk else [False] * n
            fc_ = u.component(u.entry["state"]["comp"])
            if fc_.tf:
                raw = [float(x) for x in np.asarray(ctx._raw(fc_, hch)[u.entry["state"]["key"]], np.float64)]
                state = align_state(t, DAY, [int(x) for x in hch.t], U.TF_SECONDS[fc_.tf], raw)
            else:
                state = [float(x) for x in np.asarray(ctx.get(fc_.name, u.entry["state"]["key"]), np.float64)]
            lo, sh = gate_lists(b_lo, b_sh, u.entry.get("both_marks") == "none", state)
        else:
            lo, sh = np.asarray(ev["lo"], bool).tolist(), np.asarray(ev["sh"], bool).tolist()
        if op in ("marks", "flip") or (op == "gate" and u.entry["events"]["op"] == "marks"):
            derive["entries derived here (marks, flip, pair gate)"] += 1
            derive["of them equal to the engine's event arrays"] += int(lo == np.asarray(ev["lo"], bool).tolist() and sh == np.asarray(ev["sh"], bool).tolist())
        else:
            derive["entries taken from the engine (zone, any)"] += 1
        xl, xs = [False] * n, [False] * n
        for e in ex["own_exits"]:
            arr = truthy(ctx.get(e["comp"], e["key"]))
            if e.get("unless_also"):                                   # the mark does not count on a candle that carries the other mark of its indicator too
                oth = truthy(ctx.get(e["comp"], e["unless_also"]))
                arr = [arr[k] and not oth[k] for k in range(n)]
            for k in range(n):
                if arr[k]:
                    if e["closes"] in ("long", "both"):
                        xl[k] = True
                    if e["closes"] in ("short", "both"):
                        xs[k] = True
        for e in ex["state_exits"]:
            s_ = [float(x) for x in np.asarray(ctx.get(e["comp"], e["key"]), np.float64)]
            for k in range(n):
                if not s_[k] == 1.0:
                    xl[k] = True
                if not s_[k] == -1.0:
                    xs[k] = True
        lv = {}
        for nm in ("stop_l", "stop_s", "tgt_l", "tgt_s"):
            lv[nm] = None if ev[nm] is None else np.asarray(ev[nm], np.float64).tolist()
        em = None if u.entry_mode["mode"] == "signal_close" else u.entry_mode
        qfl = qfs = None
        if "structure" in ex:
            qk = int(ex["structure"]["L"])
            if qk not in sw_cache:
                sw_cache[qk] = swing_exit_flags(h, l, c, qk)
            qfl, qfs = sw_cache[qk]
        warm_own = own_warmup([(int(cp.warmup), None if cp.tf is None else U.TF_SECONDS[cp.tf]) for cp in u.components], t, DAY, [int(x) for x in hch.t] if hch is not None else [])
        derive["warm-up end derived here"] += 1
        derive["of them equal to the engine's"] += int(warm_own == int(ev["warmup"]))
        mine = walk(n, o, h, l, c, sp, spc, okc, atr, lo, sh, xl, xs, warm_own, ex, lv["stop_l"], lv["stop_s"], lv["tgt_l"], lv["tgt_s"], not_taken, ok_open, em, qfl, qfs)
        g = rows_of_unit(u.unit_id, sym)
        stored = {}
        if g is not None:
            g = g[g["t_exit"] <= t_end]
            for r in g.itertuples(index=False):
                stored[int(r.t_signal)] = r
        mine_d = {int(t[m[0]]): m for m in mine}
        tot["units"] += 1
        tot["stored trades compared"] += len(stored)
        tot["trades of the audit"] += len(mine_d)
        n_bad = 0
        for ts, r in stored.items():
            m = mine_d.get(ts)
            if m is None:
                tot["stored trade missing in the audit"] += 1
                n_bad += 1
                diff_rows.append((u.unit_id, ts, "stored trade missing in the audit", "", ""))
                continue
            sig, side, kx, fill, dist, px, reason = m
            at_close = reason in ("opposite_signal_at_close", "own_exit_at_close", "structure_exit_at_close")
            tx = int(t[kx]) + (DAY if at_close else 0)
            rr = side * (px - fill) / dist
            bad = []
            if side != int(r.side):
                bad.append(("side differs", side, r.side))
            if tx != int(r.t_exit):
                bad.append(("exit candle differs", tx, r.t_exit))
            if reason != r.exit_reason:
                bad.append(("exit reason differs", reason, r.exit_reason))
            if not near(fill, r.fill):
                bad.append(("fill differs", fill, r.fill))
            if not near(dist, r.stop_distance):
                bad.append(("stop distance differs", dist, r.stop_distance))
            if not near(px, r.exit_price):
                bad.append(("exit price differs", px, r.exit_price))
            if abs(rr - r.r_before_commission) > ((3e-6 + 2e-8 * abs(fill)) / dist) * (1.0 + abs(rr)) + 1.5e-6:
                bad.append(("R differs", rr, r.r_before_commission))
            if bad:
                n_bad += 1
                for nm, a, b in bad:
                    tot[nm] += 1
                    diff_rows.append((u.unit_id, ts, nm, a, b))
            else:
                tot["same in every field"] += 1
        for ts in mine_d:
            if ts not in stored:
                tot["audit trade missing in the stored file"] += 1
                n_bad += 1
                diff_rows.append((u.unit_id, ts, "audit trade missing in the stored file", "", ""))
        unit_rows.append((u.unit_id, u.components[0].indicator, u.components[0].role, op, ex["stop"]["mode"], len(stored), len(mine_d), n_bad))
out_dir.mkdir(parents=True, exist_ok=True)
rows = [("comparison", k, v) for k, v in tot.items()] + [("entry arrays", k, v) for k, v in derive.items()] + [("signals while flat that opened no trade, by reason", k, v) for k, v in not_taken.items()]
pd.DataFrame(rows, columns=["part", "item", "count"]).to_csv(out_dir / ("audit2_%s_zone1_resimulation.csv" % RUN), index=False)
pd.DataFrame(unit_rows, columns=["unit_id", "indicator", "role", "entry_kind", "stop_mode", "stored_trades", "audit_trades", "trades_not_same"]).to_csv(
    out_dir / ("audit2_%s_zone1_by_unit.csv.gz" % RUN), index=False)
pd.DataFrame(diff_rows, columns=["unit_id", "t_signal", "what", "audit", "stored"]).to_csv(out_dir / ("audit2_%s_zone1_differences.csv.gz" % RUN), index=False)
rows += [("pullback wait counters of the audit", k, v) for k, v in PB_COUNT.items()]
pd.DataFrame(rows, columns=["part", "item", "count"]).to_csv(out_dir / ("audit2_%s_zone1_resimulation.csv" % RUN), index=False)
for r in rows:
    print("%-52s %-48s %d" % r)
