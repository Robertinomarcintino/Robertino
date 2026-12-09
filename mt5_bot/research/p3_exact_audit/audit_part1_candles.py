# -*- coding: utf-8 -*-
"""Lead's logic audit of a run of the exact-indicator track (run log O-204 / O-205; first used for P3-0201): every stored trade of zone 1 is checked against the candles by plain numpy written for this audit (no call into the engine's kernel).
Zone 1 only: the candles of zones 2 and 3 may not be read again (marker spent). The bars come through the engine's loader (data, not logic); ATR is recomputed here.
Round six (part E): pullback entries (entry candle = the candle of the fill, not the signal candle) and the further exit frames (F30, BE, T2/T3, TR_*, ONLY, XS5/XS50) are checked by their own rows,
named "pullback ..." / "frames ...", written only when the list holds such a unit; for a list of the older kinds the rows and counts are exactly those of the earlier version. What is left out is counted in rows "NOT CHECKED HERE ...".
All units of the list have one bar size; it is read from the list. Usage: python audit_part1_candles.py <run_dir> <units.json> <out.csv>"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_exact import data as DATA  # noqa: E402
from research.p3_exact_audit.lean_trades import by_unit_category, instrument_plan, read_instrument_batch  # noqa: E402
from research.p3_exact.units import TF_SECONDS  # noqa: E402

run_dir, list_path, out_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TOL = 1e-9


def wilder_atr(h, l, c, n=14):
    """ATR as the chart platform defines it: true range, first value = plain mean of the first n true ranges, then a[i] = (a[i-1] * (n-1) + tr[i]) / n."""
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


def tl(x):
    return np.maximum(1.5e-6, 1e-8 * np.abs(x))


def round_six_rows(sym, g, A, k, side, fill, px, dist, reason, ok, xi, t, o, h, l, c, sp, atr, n, pos):
    """The rows for pullback entries and the round-six exit frames (only called for a list that has such a unit). Everything is plain numpy on the zone-1 candles; the entry candle j (pullback close_back) or the signal
    candle k (entry at the close) is the candle the stop distance and the stop are counted from. A trade of a touch pullback, of an own-level unit and the band's line values are counted as not checked."""
    G = len(g)
    ent, sm, tm, mult, rr, trig, Ls, opp, wait, lvl = (A[:, i] for i in range(10))
    lstd = A[:, 10] > 0
    ent, sm, tm = ent.astype(int), sm.astype(int), tm.astype(int)
    lo_all, sh_all = side > 0, side < 0
    cb, tch, ce = ent == 1, ent == 2, ent == 0
    jf = pos.reindex(g["t_entry"].to_numpy() - DAY).to_numpy()                 # the candle that closes at the entry time
    okj = cb & ~np.isnan(jf)
    ek = np.full(G, -1, dtype=np.int64)                                         # entry candle (-1: not known here)
    ek[ce] = k[ce]
    ek[okj] = jf[okj].astype(np.int64)
    eks = np.where(ek >= 0, ek, 0)
    stoplike = np.isin(reason, ["stop", "gap_stop", "trailing_stop"])
    PB = "pullback close_back: "
    # ---- pullback close_back entry
    add(PB + "entry time is the close time of a candle (a candle that closes at it exists)", cb.sum(), (cb & np.isnan(jf)).sum())
    m = okj
    add(PB + "entry candle is after the signal candle and within the wait", m.sum(), ((ek[m] <= k[m]) | (ek[m] > k[m] + wait[m])).sum())
    nxt_j = (eks + 1 < n) & (t[np.minimum(eks + 1, n - 1)] == t[eks] + DAY)
    m = okj & sh_all
    add(PB + "sell filled at the close of the entry candle", m.sum(), (~close_to(fill[m], c[eks[m]])).sum())
    m = okj & lo_all & nxt_j
    add(PB + "buy filled at the close of the entry candle plus the spread of the next candle's open time", m.sum(), (~close_to(fill[m], c[eks[m]] + sp[eks[m] + 1])).sum())
    m = okj & lo_all & ~nxt_j
    add(PB + "buy before a break (weekend): fill not below the close of the entry candle", m.sum(), (fill[m] < c[eks[m]] - TOL).sum())
    rng_ = h[k] - l[k]
    Lv = np.where(lo_all, h[k] - lvl * rng_, l[k] + lvl * rng_)                  # level of the signal candle: a buy h - level x range, a sell l + level x range
    touched = np.zeros(G, bool)
    for d in range(1, int(wait[okj].max()) + 1 if okj.any() else 1):
        q = k + d
        qq = np.minimum(q, n - 1)
        touched |= okj & (q <= ek) & (q < n) & np.where(lo_all, l[qq] <= Lv, h[qq] + sp[qq] >= Lv)
    m = okj
    add(PB + "the level was touched on the entry candle or an earlier candle of the wait (buy: low <= level; sell: ask high >= level)", m.sum(), (~touched[m]).sum())
    right = np.where(lo_all, c[eks] > Lv, c[eks] < Lv)
    add(PB + "entry candle closes on the right side of the level (buy: close above; sell: close below)", m.sum(), (~right[m]).sum())
    # ---- the first stop of the ATR-based frames: from the entry candle
    atrlike = (sm < 3) & ~lstd & (ek >= 0)
    gs = atrlike & ok
    add("frames: stop distance = the unit's multiplier x ATR(14) of the entry candle (ATR-based first stop; entry candle = signal candle at the close, candle j for a pullback)", atrlike.sum(), (~close_to(dist[atrlike], mult[atrlike] * atr[eks[atrlike]])).sum())
    stop_lv = fill - side * dist
    ts = tl(stop_lv)
    FR = "frames: "
    m = gs & (reason == "stop") & lo_all
    add(FR + "buy, first stop: exit price = fill - distance, candle's low reaches it, candle does not open beyond it", m.sum(), (~(close_to(px[m], stop_lv[m]) & (l[xi[m]] <= stop_lv[m] + ts[m]) & (o[xi[m]] > stop_lv[m] - ts[m]))).sum())
    m = gs & (reason == "stop") & sh_all
    add(FR + "sell, first stop: exit price = fill + distance, candle's ask high reaches it", m.sum(), (~(close_to(px[m], stop_lv[m]) & (h[xi[m]] + sp[xi[m]] >= stop_lv[m] - ts[m]))).sum())
    m = gs & (reason == "gap_stop") & (sm == 0) & lo_all
    add(FR + "buy, gap (fixed stop): candle opens at or below the stop, exit at its open", m.sum(), (~(close_to(px[m], o[xi[m]]) & (o[xi[m]] <= stop_lv[m] + ts[m]))).sum())
    m = gs & (reason == "gap_stop") & (sm == 0) & sh_all
    add(FR + "sell, gap (fixed stop): candle's ask open at or above the stop, exit at the ask open", m.sum(), (~(close_to(px[m], o[xi[m]] + sp[xi[m]]) & (o[xi[m]] + sp[xi[m]] >= stop_lv[m] - ts[m]))).sum())
    m = gs & (reason == "gap_stop") & ((sm == 1) | (sm == 2)) & lo_all
    add(FR + "buy, gap (break-even / band stop, which may have moved): exit at the candle's open", m.sum(), (~close_to(px[m], o[xi[m]])).sum())
    m = gs & (reason == "gap_stop") & ((sm == 1) | (sm == 2)) & sh_all
    add(FR + "sell, gap (break-even / band stop, which may have moved): exit at the candle's ask open", m.sum(), (~close_to(px[m], o[xi[m]] + sp[xi[m]])).sum())
    # break-even
    m = gs & (sm == 1) & (reason == "trailing_stop")
    reach = np.where(lo_all, l[xi] <= fill + tl(fill), h[xi] + sp[xi] >= fill - tl(fill))
    add(FR + "break-even stop hit: exit price = fill, the exit candle reaches it", m.sum(), (~(close_to(px[m], fill[m]) & reach[m])).sum())
    m = gs & (sm == 2) & (reason == "trailing_stop")
    inside = np.where(lo_all, (l[xi] <= px + tl(px)) & (px <= h[xi] + tl(px)), (l[xi] + sp[xi] <= px + tl(px)) & (px <= h[xi] + sp[xi] + tl(px)))
    add(FR + "trailing-band stop hit: exit price lies inside the exit candle's range (the line's value itself is not checked)", m.sum(), (~inside[m]).sum())
    # loops over the trades: the first stop was not reachable on an earlier candle; the break-even trigger; the target
    hs = h + sp
    early = first_bar = 0
    be_early = be_missing = be_n = be_stop_n = 0
    tgt_early = 0
    idx = np.flatnonzero(gs)
    for i in idx:
        a, b = ek[i] + 1, xi[i]
        r_ = reason[i]
        end = b if r_ in ("stop", "gap_stop", "trailing_stop") else b + 1
        if b < a - (0 if r_ in ("stop", "gap_stop", "trailing_stop", "target") else 1):
            first_bar += 1
            continue
        if end > a:
            if side[i] > 0:
                if l[a:end].min() <= stop_lv[i] - tl(stop_lv[i]):
                    early += 1
            elif hs[a:end].max() >= stop_lv[i] + tl(stop_lv[i]):
                early += 1
        if sm[i] == 1 and r_ in ("stop", "trailing_stop"):                                      # break-even: the trigger candle is strictly before the exit candle (and after the entry candle)
            lvl_t = fill[i] + side[i] * trig[i] * dist[i]
            if side[i] > 0:
                hit = b > a and h[a:b].max() >= lvl_t - tl(lvl_t)
                hit_strict = b > a and h[a:b].max() >= lvl_t + tl(lvl_t)
            else:
                hit = b > a and l[a:b].min() <= lvl_t + tl(lvl_t)
                hit_strict = b > a and l[a:b].min() <= lvl_t - tl(lvl_t)
            if r_ == "trailing_stop":
                be_n += 1
                be_missing += int(not hit)
            else:
                be_stop_n += 1
                be_early += int(hit_strict)
    add(FR + "first stop: no earlier candle of the trade reaches it (entry candle onwards)", len(idx), early)
    add(FR + "exit not before the candle after the entry candle (a target exit likewise; an exit at a close: not before the entry candle's own close)", len(idx), first_bar)
    add(FR + "break-even: a trade stopped at the break-even stop had a candle that reached the trigger before the exit candle", be_n, be_missing)
    add(FR + "break-even: a trade stopped at the first stop had no candle that reached the trigger before the exit candle", be_stop_n, be_early)
    # r-multiple target
    tg_ = (tm == 1) & (ek >= 0) & ok
    tpx = fill + side * rr * dist
    m = tg_ & (reason == "target")
    reach_t = np.where(lo_all, h[xi] >= tpx - tl(tpx), l[xi] + sp[xi] <= tpx + tl(tpx))
    add(FR + "target exit: exit price = fill + side x r x distance, the exit candle's high (ask low for a sell) reaches it", m.sum(), (~(close_to(px[m], tpx[m]) & reach_t[m])).sum())
    idt = np.flatnonzero(tg_)
    for i in idt:
        a, b = ek[i] + 1, xi[i]
        end = b if reason[i] in ("stop", "gap_stop", "trailing_stop", "target") else b + 1
        if end > a:
            if side[i] > 0:
                tgt_early += int(h[a:end].max() >= tpx[i] + tl(tpx[i]))
            else:
                tgt_early += int((l[a:end] + sp[a:end]).min() <= tpx[i] - tl(tpx[i]))
    add(FR + "target: no earlier candle of the trade reaches the target (a stop or target exit: the exit candle excluded)", len(idt), tgt_early)
    # opposite exits off (ONLY frames)
    no_opp = opp == 0
    add(FR + "units with the opposite-signal exit off (ONLY): no trade ends by an opposite signal", no_opp.sum(), (no_opp & (reason == "opposite_signal_at_close")).sum())
    # structure exit
    for L in sorted({int(x) for x in Ls[Ls > 0]}):
        sel = (Ls == L) & ok & (ek >= 0)
        lo_v, hi_v = swing_values(sym, h, l, L)
        fl, fs = c < lo_v, c > hi_v                               # a nan swing gives False
        nxt_x = (xi + 1 < n) & (t[np.minimum(xi + 1, n - 1)] == t[xi] + DAY)
        so = (reason == "structure_exit_at_close")
        m = sel & so & lo_all
        add(FR + "buy, structure exit: exit price = that candle's close", m.sum(), (~close_to(px[m], c[xi[m]])).sum())
        add(FR + "buy, structure exit: that candle's close is below the last confirmed swing low", m.sum(), (~fl[xi[m]]).sum())
        m = sel & so & sh_all & nxt_x
        add(FR + "sell, structure exit: exit price = close plus the spread of the next candle's open time", m.sum(), (~close_to(px[m], c[xi[m]] + sp[np.minimum(xi[m] + 1, n - 1)])).sum())
        m = sel & so & sh_all
        add(FR + "sell, structure exit: that candle's close is above the last confirmed swing high", m.sum(), (~fs[xi[m]]).sum())
        cs_l, cs_h = np.concatenate([[0], np.cumsum(fl)]), np.concatenate([[0], np.cumsum(fs)])
        a_ = ek + 1
        have = sel & (xi > a_)
        cnt = np.where(lo_all, cs_l[np.where(have, xi, 0)] - cs_l[np.where(have, a_, 0)], cs_h[np.where(have, xi, 0)] - cs_h[np.where(have, a_, 0)])
        add(FR + "structure exit on: no candle between the entry candle and the exit candle (both excluded) closed beyond the last swing on the trade's side", sel.sum(), (have & (cnt > 0)).sum())
    # ---- what is not checked here
    def nc(name, mask):
        not_checked[name] = not_checked.get(name, 0) + int(mask.sum())
    nc("touch trigger (entry time and fill, entry-candle stop distance, level, first-stop and target loops)", tch)
    nc("own stop or target levels (stop distance, stop and target price, first-bar rules)", (sm == 3) | (tm == 2))
    nc("trailing-band frames: the line's value that put the moved stop (only the first stop and the range of a moved-stop exit are checked)", sm == 2)
    nc("break-even / band frames: the exit price of a gap exit beyond the open (only 'at the open' is checked)", ((sm == 1) | (sm == 2)) & (reason == "gap_stop"))


def close_to(a, b):
    # the per-trade file stores numbers with 6 decimals and at most 9 significant digits: two values agree when they differ by no more than that rounding
    return np.abs(a - b) <= np.maximum(1.5e-6, 1e-8 * np.abs(b))


header = json.loads(list_path.read_text(encoding="utf-8"))
TFS = sorted({u["tf"] for u in header["units"]})
assert len(TFS) == 1, TFS
TF = TFS[0]
DAY = TF_SECONDS[TF]                     # length of one candle of the list, in seconds (the name is kept from the daily list)
frame_of = {}
ATTR, ATTR_OF_UNIT = {}, {}                  # unit attributes (see unit_attrs), kept as a table of distinct tuples
NEW = False                                  # True when the list holds a unit of the round-six kinds (pullback entry, new exit frame)
NAN = float("nan")


def unit_attrs(u):
    """(entry kind 0 close / 1 pullback close_back / 2 pullback touch, stop kind 0 atr / 1 breakeven / 2 trail_band / 3 own levels, target kind 0 none / 1 r_multiple / 2 own level, ATR multiplier of the first stop (nan: own),
    target r, break-even trigger r, structure L (0: none), opposite exits, wait, level, standard frame of the earlier lists (entry at the close, 1.5 x ATR, no target, no structure exit), new unit kind)."""
    ex = u["exit"]
    st, tg = ex["stop"], ex["target"]
    em = u.get("entry_mode")
    ent, wait, lvl = 0, 0, 0.0
    if em is not None and em.get("mode") == "pullback":
        ent = 1 if em["trigger"] == "close_back" else 2
        wait, lvl = int(em["wait"]), float(em["level"])
    sm = {"atr": 0, "breakeven": 1, "trail_band": 2}.get(st["mode"], 3)
    tm = {"none": 0, "r_multiple": 1}.get(tg["mode"], 2)
    mult = float((st["init"] if st["mode"] == "trail_band" else st).get("mult", 1.5)) if sm < 3 else NAN
    structure = "structure" in ex
    std = ent == 0 and sm == 0 and tm == 0 and mult == 1.5 and not structure
    new = ent != 0 or structure or sm in (1, 2) or tm == 1 or (sm == 0 and mult != 1.5)
    return (ent, sm, tm, mult, float(tg.get("r", 0.0)), float(st.get("trigger_r", 1.0)), int(ex["structure"]["L"]) if structure else 0, bool(ex["opposite_exits"]), wait, lvl, std), new


for u in header["units"]:
    a, nw = unit_attrs(u)
    NEW = NEW or nw
    ATTR[repr(a)] = a
    ATTR_OF_UNIT[u["unit_id"]] = repr(a)
    frame_of[u["unit_id"]] = "STD" if a[10] else "OWN"       # "STD" = the standard frame of the earlier lists; everything else (own levels, and the round-six frames) is handled by its own rows
# zone-1 rows only (I-067): the instruments are cut into batches (one pass over the unit ids), each batch read in chunks with the columns of the checks, unit ids and exit reasons as categories; memory is
# bounded by the batch, not by the file. The checks run per instrument, as before; their counts are sums, so the batches do not change them.
TRADE_COLS = ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "exit_reason"]
TRADES_FILE = run_dir / "tables" / "trades_all_units.csv.gz"
BATCHES, UNIT_INSTRUMENT = instrument_plan(TRADES_FILE, (1,), lambda u: u.split("|")[1] if u.count("|") >= 1 else None)


def zone1_by_instrument():
    for batch in BATCHES:
        tr = read_instrument_batch(TRADES_FILE, TRADE_COLS, (1,), UNIT_INSTRUMENT, batch, cat_cols=("unit_id", "exit_reason"))
        tr["instrument"] = by_unit_category(tr, UNIT_INSTRUMENT.get)
        tr["frame"] = by_unit_category(tr, frame_of.get)
        tr["attr"] = by_unit_category(tr, ATTR_OF_UNIT.get)
        for sym, g in tr.groupby("instrument", sort=True, observed=True):
            yield sym, g
        tr = g = None                                       # release the batch before the next is read


rows = []
tot = {}
not_checked = {}                              # NEW lists only: what this script leaves out, in trades
SWING = {}


def swing_values(sym, h, l, L):
    """The value of the last confirmed swing low / high at each candle j (candles i with i + L <= j - 1; a swing low at i: low[i] strictly below the L lows before and the L lows after; high mirrored); nan where there is none.
    Written here from the text of the addendum (numpy windows), not taken from the engine or from part 2."""
    key = (sym, L)
    if key not in SWING:
        nn = len(h)
        lo_v, hi_v = np.full(nn, np.nan), np.full(nn, np.nan)
        if nn > 2 * L + 1:
            W = np.lib.stride_tricks.sliding_window_view
            mn, mx = W(l, L).min(axis=1), W(h, L).max(axis=1)                  # mn[x] = min of l[x:x+L]
            i = np.arange(L, nn - L)
            sl = np.zeros(nn, bool)
            sh_ = np.zeros(nn, bool)
            sl[i] = (l[i] < mn[i - L]) & (l[i] < mn[i + 1])
            sh_[i] = (h[i] > mx[i - L]) & (h[i] > mx[i + 1])
            last_l = np.maximum.accumulate(np.where(sl, np.arange(nn), -1))
            last_h = np.maximum.accumulate(np.where(sh_, np.arange(nn), -1))
            j = np.arange(nn)
            s_ = j - 1 - L
            ok_ = s_ >= 0
            il, ih = np.where(ok_, last_l[np.maximum(s_, 0)], -1), np.where(ok_, last_h[np.maximum(s_, 0)], -1)
            lo_v[il >= 0], hi_v[ih >= 0] = l[il[il >= 0]], h[ih[ih >= 0]]
        for kk in [x for x in SWING if x[0] != sym]:
            del SWING[kk]
        SWING[key] = (lo_v, hi_v)
    return SWING[key]


def add(name, n_checked, n_bad):
    c = tot.setdefault(name, [0, 0])
    c[0] += int(n_checked)
    c[1] += int(n_bad)


for sym, g in zone1_by_instrument():
    ch = DATA.prepare(sym, TF)                       # discovery (zone-1) candles
    t, o, h, l, c, sp = (np.asarray(x) for x in (ch.t, ch.o, ch.h, ch.l, ch.c, ch.sp))
    n = len(t)
    atr = wilder_atr(h, l, c, 14)
    pos = pd.Series(np.arange(n), index=t)
    g = g[g["t_exit"] <= int(t[-1]) + DAY].copy()        # trades that end inside the zone-1 candles
    k = pos.reindex(g["t_signal"].to_numpy()).to_numpy()
    bad_k = np.isnan(k)
    add("signal candle exists", len(g), bad_k.sum())
    g = g[~bad_k]
    k = k[~bad_k].astype(np.int64)
    side = g["side"].to_numpy()
    fill, px, dist = g["fill"].to_numpy(), g["exit_price"].to_numpy(), g["stop_distance"].to_numpy()
    reason = g["exit_reason"].to_numpy()
    frame = g["frame"].to_numpy()
    cats_a = g["attr"].cat.categories
    A = np.array([ATTR[x] for x in cats_a] + [(0, 3, 2, NAN, 0.0, 1.0, 0, True, 0, 0.0, False)], dtype=float)[g["attr"].cat.codes.to_numpy()]      # attributes of each trade's unit (the last row serves a unit not in the list)
    ce = A[:, 0] == 0                                         # entry at the close of the signal candle (every unit of the earlier lists)
    # (1) entry time = close time of the signal candle
    add("entry time = close of the signal candle", ce.sum(), ((g["t_entry"].to_numpy() != t[k] + DAY) & ce).sum())
    # (2) fill: a sell at the close (bid); a buy at the close plus the spread of the candle that opens at the close time
    sh_all, lo_all = side < 0, side > 0
    sh = sh_all & ce
    add("sell filled at the close of the signal candle", sh.sum(), (~close_to(fill[sh], c[k[sh]])).sum())
    lo = lo_all & ce
    nxt_ok = (k + 1 < n) & (t[np.minimum(k + 1, n - 1)] == t[k] + DAY)
    m = lo & nxt_ok
    add("buy filled at the close plus the spread of the next candle's open time", m.sum(), (~close_to(fill[m], c[k[m]] + sp[k[m] + 1])).sum())
    m2 = lo & ~nxt_ok
    add("buy before a break (weekend): fill not below the close", m2.sum(), (fill[m2] < c[k[m2]] - TOL).sum())
    # (3) stop distance of the standard exit = 1.5 x ATR(14) of the signal candle
    std = frame == "STD"
    add("stop distance = 1.5 x ATR(14) of the signal candle (standard exit)", std.sum(), (~close_to(dist[std], 1.5 * atr[k[std]])).sum())
    # (4) result in R before commission = side x (exit - fill) / stop distance
    add("R before commission = side x (exit - fill) / stop distance", len(g), (np.abs(g["r_before_commission"].to_numpy() - side * (px - fill) / dist) > ((3e-6 + 2e-8 * np.abs(fill)) / dist) * (1.0 + np.abs(g["r_before_commission"].to_numpy())) + 1.5e-6).sum())
    # exit candle: an exit at a close is stamped with the close time, a stop with the candle's open time
    xa = pos.reindex(g["t_exit"].to_numpy()).to_numpy()              # candle that opens at t_exit
    xb = pos.reindex(g["t_exit"].to_numpy() - DAY).to_numpy()        # candle that closes at t_exit
    sig_close = np.isin(reason, ["opposite_signal_at_close", "own_exit_at_close"])
    at_close = sig_close | (reason == "structure_exit_at_close")
    x = np.where(at_close, xb, xa)
    miss = np.isnan(x)
    # a close before a weekend: the close time has no candle opening at it, the candle that closes there is the last one before the break
    add("exit candle found", len(g), miss.sum())
    ok = ~miss
    xi = np.where(ok, x, 0).astype(np.int64)
    # (5) standard exit, stop inside a candle
    stop_lv = fill - side * dist
    m = ok & std & (reason == "stop") & lo
    add("buy, stop: exit price = fill - distance, candle's low reaches it, candle does not open beyond it", m.sum(), (~(close_to(px[m], stop_lv[m]) & (l[xi[m]] <= stop_lv[m] + np.maximum(1.5e-6, 1e-8 * np.abs(stop_lv[m]))) & (o[xi[m]] > stop_lv[m] - np.maximum(1.5e-6, 1e-8 * np.abs(stop_lv[m]))))).sum())
    m = ok & std & (reason == "stop") & sh
    add("sell, stop: exit price = fill + distance, candle's ask high reaches it", m.sum(), (~(close_to(px[m], stop_lv[m]) & (h[xi[m]] + sp[xi[m]] >= stop_lv[m] - np.maximum(1.5e-6, 1e-8 * np.abs(stop_lv[m]))))).sum())
    m = ok & std & (reason == "gap_stop") & lo
    add("buy, gap: candle opens at or below the stop, exit at its open", m.sum(), (~(close_to(px[m], o[xi[m]]) & (o[xi[m]] <= stop_lv[m] + np.maximum(1.5e-6, 1e-8 * np.abs(stop_lv[m]))))).sum())
    m = ok & std & (reason == "gap_stop") & sh
    add("sell, gap: candle's ask open at or above the stop, exit at the ask open", m.sum(), (~(close_to(px[m], o[xi[m]] + sp[xi[m]]) & (o[xi[m]] + sp[xi[m]] >= stop_lv[m] - np.maximum(1.5e-6, 1e-8 * np.abs(stop_lv[m]))))).sum())
    # (6) exits at a close
    m = ok & sig_close & lo_all
    add("buy closed by a signal: exit price = that candle's close", m.sum(), (~close_to(px[m], c[xi[m]])).sum())
    m = ok & sig_close & sh_all & (xi + 1 < n) & (t[np.minimum(xi + 1, n - 1)] == t[xi] + DAY)
    add("sell closed by a signal: exit price = close plus the spread of the next candle's open time", m.sum(), (~close_to(px[m], c[xi[m]] + sp[np.minimum(xi[m] + 1, n - 1)])).sum())
    # (7) standard exit: the stop was not reachable on any earlier candle of the trade, and the first candle that can stop is the one after the signal candle
    idx = np.flatnonzero(ok & std)
    early = 0
    first_bar = 0
    for i in idx:
        a, b = k[i] + 1, xi[i]
        end = b if reason[i] in ("stop", "gap_stop") else b + 1          # candles strictly before the exit candle; for an exit at a close also that candle
        if b < a - (0 if reason[i] in ("stop", "gap_stop") else 1):
            first_bar += 1
            continue
        if end > a:
            if side[i] > 0:
                if l[a:end].min() <= stop_lv[i] - max(1.5e-6, 1e-8 * abs(stop_lv[i])):
                    early += 1
            else:
                if (h[a:end] + sp[a:end]).max() >= stop_lv[i] + max(1.5e-6, 1e-8 * abs(stop_lv[i])):
                    early += 1
    add("standard exit: no earlier candle of the trade reaches the stop", len(idx), early)
    add("exit not before the candle after the signal candle (an exit at a close: not before the signal candle's own close)", len(idx), first_bar)
    # (8) one position per unit: the next entry is not before the previous exit
    ov = 0
    cnt = 0
    for uid, gu in g.groupby("unit_id", sort=False, observed=True):
        te, tx = gu["t_entry"].to_numpy(), gu["t_exit"].to_numpy()
        o_ = np.argsort(te, kind="stable")
        te, tx = te[o_], tx[o_]
        ov += int((te[1:] < tx[:-1]).sum())
        cnt += max(len(te) - 1, 0)
    add("one position per setup: next entry not before the previous exit", cnt, ov)
    if NEW:
        round_six_rows(sym, g, A, k, side, fill, px, dist, reason, ok, xi, t, o, h, l, c, sp, atr, n, pos)
    rows.append({"instrument": sym, "zone1_trades_checked": len(g), "candles": n})
out = pd.DataFrame([{"check": k_, "trades_checked": v[0], "not_as_expected": v[1]} for k_, v in tot.items()])
if NEW:                                       # the left-out kinds as rows of their own (a column only the new lists have, so the file of an older list stays as it was)
    out["trades_not_checked_here"] = 0
    out = pd.concat([out, pd.DataFrame([{"check": "NOT CHECKED HERE: " + k_, "trades_checked": 0, "not_as_expected": 0, "trades_not_checked_here": v} for k_, v in not_checked.items()])], ignore_index=True)
out.to_csv(out_path, index=False)
print(out.to_string())
print("charts", len(rows), "zone-1 trades read", int(sum(r["zone1_trades_checked"] for r in rows)))
