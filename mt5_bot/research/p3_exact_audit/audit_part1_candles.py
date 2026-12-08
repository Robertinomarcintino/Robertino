# -*- coding: utf-8 -*-
"""Lead's logic audit of a run of the exact-indicator track (run log O-204 / O-205; first used for P3-0201): every stored trade of zone 1 is checked against the candles by plain numpy written for this audit (no call into the engine's kernel).
Zone 1 only: the candles of zones 2 and 3 may not be read again (marker spent). The bars come through the engine's loader (data, not logic); ATR is recomputed here.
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


def close_to(a, b):
    # the per-trade file stores numbers with 6 decimals and at most 9 significant digits: two values agree when they differ by no more than that rounding
    return np.abs(a - b) <= np.maximum(1.5e-6, 1e-8 * np.abs(b))


header = json.loads(list_path.read_text(encoding="utf-8"))
TFS = sorted({u["tf"] for u in header["units"]})
assert len(TFS) == 1, TFS
TF = TFS[0]
DAY = TF_SECONDS[TF]                     # length of one candle of the list, in seconds (the name is kept from the daily list)
frame_of = {}
for u in header["units"]:
    own = u["exit"]["stop"]["mode"] != "atr" or u["exit"]["target"]["mode"] != "none"
    frame_of[u["unit_id"]] = "OWN" if own else "STD"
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
        for sym, g in tr.groupby("instrument", sort=True, observed=True):
            yield sym, g
        tr = g = None                                       # release the batch before the next is read


rows = []
tot = {}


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
    # (1) entry time = close time of the signal candle
    add("entry time = close of the signal candle", len(g), (g["t_entry"].to_numpy() != t[k] + DAY).sum())
    # (2) fill: a sell at the close (bid); a buy at the close plus the spread of the candle that opens at the close time
    sh = side < 0
    add("sell filled at the close of the signal candle", sh.sum(), (~close_to(fill[sh], c[k[sh]])).sum())
    lo = side > 0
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
    at_close = np.isin(reason, ["opposite_signal_at_close", "own_exit_at_close"])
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
    m = ok & at_close & lo
    add("buy closed by a signal: exit price = that candle's close", m.sum(), (~close_to(px[m], c[xi[m]])).sum())
    m = ok & at_close & sh & (xi + 1 < n) & (t[np.minimum(xi + 1, n - 1)] == t[xi] + DAY)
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
    rows.append({"instrument": sym, "zone1_trades_checked": len(g), "candles": n})
out = pd.DataFrame([{"check": k_, "trades_checked": v[0], "not_as_expected": v[1]} for k_, v in tot.items()])
out.to_csv(out_path, index=False)
print(out.to_string())
print("charts", len(rows), "zone-1 trades read", int(sum(r["zone1_trades_checked"] for r in rows)))
