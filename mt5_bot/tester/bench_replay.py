# -*- coding: utf-8 -*-
"""Phase-2 bench: Python replay of the Mt5BotBench.mq5 rule and comparison with the tester output.

    python bench_replay.py --bench-folder DIR --repo /home/user/robertino-mt5-data \
        --export mt5bot_export --symbol EURUSD

DIR is the folder copied from Common\\Files\\mt5bot_bench\\<symbol>_H1 (bars.tsv, deals.tsv, run_info.tsv).
Exit code: 0 if (a) actions and (b) fills fully match, 1 if not, 2 if the bench run was refused
(deals on or after 2019-01-01, or unreadable input). Every number written comes from a logged P2 run.

The rule (see BENCH.md): on the first tick of each new H1 bar, h = bar_open_time // 3600;
(1) an open position is closed when bar_open_time >= entry_bar_time + hold_hours * 3600;
(2) then, if flat and h % entry_every_hours == 0, open BUY when (h // entry_every_hours) % 2 == 0 else SELL.
Only bar open times are used, so the replay needs no state shared with the EA.
"""
import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parent
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402

DISCOVERY_END = dl.DISCOVERY_END          # 1546300800 = 2019-01-01 00:00 on the raw server-time axis
DEAL_BUY, DEAL_SELL = 0, 1
ENTRY_IN, ENTRY_OUT, ENTRY_INOUT, ENTRY_OUT_BY = 0, 1, 2, 3
TIME_EXIT_ENTRIES = (ENTRY_OUT, ENTRY_OUT_BY)
ACTIONS = ("open_buy", "open_sell", "close")
FAIL_ACTIONS = ("open_failed", "close_failed")
BARS_COLS = ["bar_open_time", "first_tick_time_msc", "bid", "ask", "spread_points", "action", "position_ticket"]
DEALS_COLS = ["ticket", "order", "position_id", "time", "time_msc", "symbol", "type", "entry", "volume", "price",
              "commission", "fee", "swap", "profit", "magic", "reason", "comment"]
DEALS_NUM = ["ticket", "order", "position_id", "time", "time_msc", "type", "entry", "volume", "price",
             "commission", "fee", "swap", "profit", "magic", "reason"]
BARS_NUM = ["bar_open_time", "first_tick_time_msc", "bid", "ask", "spread_points", "position_ticket",
            "symbol_spread_prop"]
DAY_MS = 86400000


class BenchRefused(ValueError):
    """The bench run cannot be used (period rule or unreadable input)."""


# ---------------------------------------------------------------------------------------------
# 1. replay of the EA rule
# ---------------------------------------------------------------------------------------------
def session_open(sessions, t, first_tick_offset_seconds=0):
    """True if the moment t (+ offset) lies inside a trade session of its weekday. sessions = list of
    (day_of_week, from_seconds, to_seconds), day 0 = Sunday, raw server-time axis; None = always open.
    A session covers from <= second-of-day < to."""
    if sessions is None:
        return True
    off = first_tick_offset_seconds
    if hasattr(off, "get"):
        off = off.get(int(t), 0)
    tt = int(t) + int(off)
    dow = (tt // 86400 + 4) % 7
    sec = tt % 86400
    return any(int(d) == dow and int(f) <= sec < int(e) for d, f, e in sessions)


def replay(bars_h1, entry_every_hours=40, hold_hours=30, first_time=None, last_time=None, sessions=None,
           first_tick_offset_seconds=0, return_failures=False):
    """Intended trades from H1 bars, exactly as the EA rule defines them (bar open times only).

    Returns a list of dicts: entry_time, direction ('buy'|'sell'), exit_time (None = still open at the end),
    entry_bar_open, exit_bar_open (open price of those bars, bid), hours_held.
    first_time / last_time (inclusive) restrict the bars the EA saw (run_info first_bar_time/last_bar_time).
    sessions: trade sessions of the symbol (see session_open). An order sent at a bar whose first tick (bar open +
    first_tick_offset_seconds, assumed 0; a dict {bar_open_time: offset} is also accepted, used only for the diagnostic
    replay with the offsets logged by the bench) is outside every session fails like in the EA ("Market closed"): a failed
    entry is skipped (the bar is not retried), a failed close is retried on every following bar until it succeeds.
    With return_failures=True the result is (trades, failures), failures = [{"time", "action"}] with action
    'open_failed' or 'close_failed' as the EA logs them."""
    if entry_every_hours < 1 or hold_hours < 1:
        raise ValueError("entry_every_hours and hold_hours must be >= 1")
    t = np.asarray(bars_h1["time"], dtype=np.int64)
    o = np.asarray(bars_h1["open"], dtype=np.float64) if "open" in bars_h1 else np.full(len(t), np.nan)
    if len(t) > 1 and not np.all(np.diff(t) > 0):
        raise ValueError("bar times must be strictly increasing")
    keep = np.ones(len(t), dtype=bool)
    if first_time is not None:
        keep &= t >= int(first_time)
    if last_time is not None:
        keep &= t <= int(last_time)
    trades, failures = [], []
    cur = None
    hold_s = int(hold_hours) * 3600
    for ti, oi in zip(t[keep].tolist(), o[keep].tolist()):
        h = ti // 3600
        ok = session_open(sessions, ti, first_tick_offset_seconds)
        close_failed = False
        if cur is not None and ti >= cur["entry_time"] + hold_s:
            if ok:
                cur["exit_time"] = ti
                cur["exit_bar_open"] = oi
                cur["hours_held"] = (ti - cur["entry_time"]) / 3600.0
                cur = None
            else:
                close_failed = True
                failures.append({"time": ti, "action": "close_failed"})
        if cur is None and not close_failed and h % entry_every_hours == 0:
            if not ok:
                failures.append({"time": ti, "action": "open_failed"})
                continue
            side = "buy" if (h // entry_every_hours) % 2 == 0 else "sell"
            cur = {"entry_time": ti, "direction": side, "exit_time": None, "entry_bar_open": oi,
                   "exit_bar_open": None, "hours_held": None}
            trades.append(cur)
    return (trades, failures) if return_failures else trades


# ---------------------------------------------------------------------------------------------
# 2. loading
# ---------------------------------------------------------------------------------------------
def _read(folder, name):
    p = Path(folder) / name
    if not p.is_file():
        raise FileNotFoundError("bench file missing: %s" % p)
    return p


def _read_info(path):
    info = {}
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        for ln in f.read().split("\n"):
            ln = ln.rstrip("\r")
            if ln == "" or ln == "key\tvalue":
                continue
            k, _, v = ln.partition("\t")
            info[k] = v
    return info


def load_bench_run(folder):
    """Read bars.tsv, deals.tsv and run_info.tsv. Returns dict(folder, bars, deals, info, notes)."""
    bars = dl.read_tsv(_read(folder, "bars.tsv"))
    deals = dl.read_tsv(_read(folder, "deals.tsv"))
    info = _read_info(_read(folder, "run_info.tsv"))
    miss = [c for c in BARS_COLS if c not in bars.columns]
    if len(bars.columns) and miss:
        raise BenchRefused("bars.tsv lacks columns %s" % miss)
    miss = [c for c in DEALS_COLS if c not in deals.columns]
    if len(deals.columns) and miss:
        raise BenchRefused("deals.tsv lacks columns %s" % miss)
    if len(bars.columns) == 0:
        bars = pd.DataFrame(columns=BARS_COLS)
    if len(deals.columns) == 0:
        deals = pd.DataFrame(columns=DEALS_COLS)
    bars = dl.numeric(bars, BARS_NUM)
    deals = dl.numeric(deals, DEALS_NUM)
    bars["action"] = bars["action"].astype(str)
    deals["symbol"] = deals["symbol"].astype(str)
    notes = {"bars_bad_rows": list(bars.attrs.get("n_bad", [])), "deals_bad_rows": list(deals.attrs.get("n_bad", []))}
    return {"folder": str(folder), "bars": bars.reset_index(drop=True), "deals": deals.reset_index(drop=True),
            "info": info, "notes": notes}


def info_float(info, key, default=None):
    try:
        v = float(info.get(key, ""))
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def info_int(info, key, default=None):
    v = info_float(info, key, None)
    return default if v is None else int(round(v))


def check_period(bench, cutoff=DISCOVERY_END):
    """Refuse a bench run that reaches the confirmation period (PLAN section 4)."""
    d = bench["deals"]
    if len(d):
        tt = d["time"].dropna()
        late = tt[tt >= cutoff]
        if len(late):
            raise BenchRefused(
                "REFUSED: %d deal(s) at or after 2019-01-01 (raw time %d, first at %s). The bench period must lie "
                "before 2019-01-01 (discovery); later data belongs to the locked confirmation period."
                % (len(late), cutoff, dl.epoch_text(int(late.min()))))
    b = bench["bars"]
    if len(b):
        bt = b["bar_open_time"].dropna()
        late = bt[bt >= cutoff]
        if len(late):
            raise BenchRefused("REFUSED: bars.tsv has %d bar(s) at or after 2019-01-01 (first %s); the bench period "
                               "must lie before 2019-01-01." % (len(late), dl.epoch_text(int(late.min()))))
    lb = info_int(bench["info"], "last_bar_time")
    if lb is not None and lb >= cutoff:
        raise BenchRefused("REFUSED: run_info last_bar_time %s is on or after 2019-01-01." % dl.epoch_text(lb))


# ---------------------------------------------------------------------------------------------
# 3. comparison
# ---------------------------------------------------------------------------------------------
def _positions(deals, symbol=None):
    """Positions from deals (buy/sell deals only), sorted by entry time. A position without exit deal is open."""
    d = deals[deals["type"].isin([DEAL_BUY, DEAL_SELL])]
    if symbol:
        d = d[d["symbol"] == symbol]
    out = {}
    for _, r in d.sort_values(["time_msc", "ticket"]).iterrows():
        pid = int(r["position_id"])
        p = out.setdefault(pid, {"position_id": pid, "entry": None, "exit": None, "extra": []})
        e = int(r["entry"])
        if e == ENTRY_IN and p["entry"] is None:
            p["entry"] = r
        elif e in TIME_EXIT_ENTRIES and p["exit"] is None:
            p["exit"] = r
        else:
            p["extra"].append(r)
    ps = [p for p in out.values() if p["entry"] is not None]
    ps.sort(key=lambda p: (p["entry"]["time_msc"], p["position_id"]))
    return ps


def _bar_of(t_sec):
    return int(t_sec) // 3600 * 3600


def _dir_of_deal(r):
    return "buy" if int(r["type"]) == DEAL_BUY else "sell"


def _tol(point):
    return 0.5 * point + 1e-12


def _round(x, n=6):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), n)


def end_of_test_close(bench, p):
    """True if the exit deal of position p is the tester's own close at the end of the test: no 'close' row in
    bars.tsv for its bar, and the deal falls in or after the last bar the EA saw."""
    x = p["exit"]
    if x is None:
        return False
    lb = info_int(bench["info"], "last_bar_time")
    if lb is None or int(x["time"]) < lb:
        return False
    b = bench["bars"]
    bt = _bar_of(x["time"])
    return not bool(((b["bar_open_time"] == bt) & (b["action"] == "close")).any())


def compare_actions(replay_trades, bench, symbol=None, expected_failures=None):
    """(a) every action bar time equal, from bars.tsv and from the deals."""
    exp = []
    for tr in replay_trades:
        exp.append((int(tr["entry_time"]), "open_" + tr["direction"]))
        if tr["exit_time"] is not None:
            exp.append((int(tr["exit_time"]), "close"))
    for f in expected_failures or []:
        exp.append((int(f["time"]), f["action"]))
    b = bench["bars"]
    got = [(int(r.bar_open_time), r.action) for r in b.itertuples() if r.action in ACTIONS or r.action in FAIL_ACTIONS]
    ce, cg = Counter(exp), Counter(got)
    missing = sorted((ce - cg).elements())
    extra = sorted((cg - ce).elements())
    out = {"n_replay_actions": len(exp), "n_bench_actions": len(got),
           "missing_in_bench": [(dl.epoch_text(t), a) for t, a in missing],
           "extra_in_bench": [(dl.epoch_text(t), a) for t, a in extra]}
    key = lambda x: (x[0], 0 if x[1] == "close" else 1)  # noqa: E731
    out["order_equal"] = (sorted(exp, key=key) == sorted(got, key=key)) and not missing and not extra
    # from the deals
    pos = _positions(bench["deals"], symbol)
    eot = []
    pm = []
    n = max(len(pos), len(replay_trades))
    for i in range(n):
        tr = replay_trades[i] if i < len(replay_trades) else None
        p = pos[i] if i < len(pos) else None
        if tr is None or p is None:
            pm.append({"index": i, "problem": "position only in %s" % ("bench deals" if tr is None else "replay"),
                       "replay_entry": dl.epoch_text(tr["entry_time"]) if tr else None,
                       "bench_entry": dl.epoch_text(_bar_of(p["entry"]["time"])) if p is not None else None})
            continue
        probs = []
        if _bar_of(p["entry"]["time"]) != tr["entry_time"]:
            probs.append("entry bar %s != replay %s" % (dl.epoch_text(_bar_of(p["entry"]["time"])),
                                                         dl.epoch_text(tr["entry_time"])))
        if _dir_of_deal(p["entry"]) != tr["direction"]:
            probs.append("direction %s != replay %s" % (_dir_of_deal(p["entry"]), tr["direction"]))
        if tr["exit_time"] is None and p["exit"] is not None and end_of_test_close(bench, p):
            eot.append({"position_id": p["position_id"], "entry": dl.epoch_text(_bar_of(p["entry"]["time"])),
                        "tester_close_time": dl.epoch_text(p["exit"]["time"]),
                        "tester_close_price": float(p["exit"]["price"]), "comment": str(p["exit"]["comment"])})
        elif (p["exit"] is None) != (tr["exit_time"] is None):
            probs.append("exit %s in bench, %s in replay" % ("absent" if p["exit"] is None else "present",
                                                              "absent" if tr["exit_time"] is None else "present"))
        elif p["exit"] is not None and _bar_of(p["exit"]["time"]) != tr["exit_time"]:
            probs.append("exit bar %s != replay %s" % (dl.epoch_text(_bar_of(p["exit"]["time"])),
                                                       dl.epoch_text(tr["exit_time"])))
        if probs:
            pm.append({"index": i, "problem": "; ".join(probs), "replay_entry": dl.epoch_text(tr["entry_time"]),
                       "bench_entry": dl.epoch_text(_bar_of(p["entry"]["time"]))})
    out["n_replay_trades"] = len(replay_trades)
    out["n_bench_positions"] = len(pos)
    out["position_mismatches"] = pm
    out["closed_by_tester_at_end"] = eot
    out["n_expected_failed"] = len(expected_failures or [])
    out["ok"] = bool(out["order_equal"] and not pm)
    return out


def compare_fills(bench, bars=None, symbol=None):
    """(b) deal price vs logged ask/bid, logged bid vs exported bar open."""
    info = bench["info"]
    point = info_float(info, "point")
    if point is None or point <= 0:
        raise BenchRefused("run_info has no valid 'point'")
    tol = _tol(point)
    b = bench["bars"]
    rows = {}
    for r in b.itertuples():
        kind = "close" if r.action == "close" else ("open" if r.action in ("open_buy", "open_sell") else None)
        if kind:
            rows[(int(r.bar_open_time), kind)] = r
    pos = _positions(bench["deals"], symbol)
    deal_checks, mism, skipped = [], [], []
    for p in pos:
        eot_p = end_of_test_close(bench, p)
        if eot_p:
            skipped.append({"position_id": p["position_id"], "exit_time": dl.epoch_text(p["exit"]["time"]),
                            "exit_price": float(p["exit"]["price"]), "comment": str(p["exit"]["comment"])})
        for kind, d in (("open", p["entry"]), ("close", p["exit"])):
            if d is None or (kind == "close" and eot_p):
                continue
            row = rows.get((_bar_of(d["time"]), kind))
            side = "ask" if int(d["type"]) == DEAL_BUY else "bid"
            if row is None:
                rec = {"position_id": p["position_id"], "kind": kind, "deal_time": dl.epoch_text(d["time"]),
                       "problem": "no %s row in bars.tsv for this bar" % kind, "match": False}
                deal_checks.append(rec)
                mism.append(rec)
                continue
            ref = float(row.ask if side == "ask" else row.bid)
            diff = float(d["price"]) - ref
            rec = {"position_id": p["position_id"], "kind": kind, "deal_time": dl.epoch_text(d["time"]),
                   "deal_type": "buy" if side == "ask" else "sell", "deal_price": float(d["price"]),
                   "logged_" + side: ref, "diff_points": diff / point, "match": bool(abs(diff) <= tol)}
            deal_checks.append(rec)
            if not rec["match"]:
                mism.append(rec)
    out = {"point": point, "tolerance_points": 0.5, "n_deals_checked": len(deal_checks),
           "n_deals_match": sum(1 for r in deal_checks if r["match"]), "deal_mismatches": mism,
           "excluded_end_of_test_closes": skipped}
    out["deal_share"] = _round(out["n_deals_match"] / len(deal_checks)) if deal_checks else None
    # bid at first tick vs exported bar open
    if bars is None:
        out["bar_open"] = {"checked": False, "note": "no exported bars given"}
        bar_ok = True
    else:
        bt = np.asarray(bars["time"], dtype=np.int64)
        bo = np.asarray(bars["open"], dtype=np.float64)
        idx = {int(t): i for i, t in enumerate(bt.tolist())}
        n_tot, n_ok, bm = 0, 0, []
        for r in b.itertuples():
            n_tot += 1
            i = idx.get(int(r.bar_open_time))
            if i is None:
                bm.append({"bar": dl.epoch_text(r.bar_open_time), "action": r.action, "problem": "bar not in exported H1"})
                continue
            diff = float(r.bid) - float(bo[i])
            if abs(diff) <= tol:
                n_ok += 1
            else:
                bm.append({"bar": dl.epoch_text(r.bar_open_time), "action": r.action, "logged_bid": float(r.bid),
                           "bar_open": float(bo[i]), "diff_points": diff / point})
        out["bar_open"] = {"checked": True, "n_rows": n_tot, "n_match": n_ok,
                           "share": _round(n_ok / n_tot) if n_tot else None, "mismatches": bm}
        bar_ok = (n_ok == n_tot)
    out["ok"] = bool(not mism and bar_ok and len(deal_checks) > 0)
    return out


def _value_per_point_per_lot(info):
    """Account currency per point per lot, from tick value and tick size (static snapshot of the symbol)."""
    tv, ts, pt = (info_float(info, k) for k in ("tick_value", "tick_size", "point"))
    if not tv or not ts or not pt:
        return None
    return tv * pt / ts


def compare_profit(bench, symbol=None, tol=0.0101):
    """(c) gross profit recomputed from prices, volume, contract size and tick value vs deal profit."""
    info = bench["info"]
    ccy_profit = info.get("currency_profit", "")
    ccy_acc = info.get("account_currency", "")
    cs = info_float(info, "contract_size")
    ts = info_float(info, "tick_size")
    tvp, tvl, tv = (info_float(info, k) for k in ("tick_value_profit", "tick_value_loss", "tick_value"))
    out = {"currency_profit": ccy_profit, "account_currency": ccy_acc, "contract_size": cs, "tick_size": ts,
           "tick_value": tv, "tick_value_profit": tvp, "tick_value_loss": tvl}
    pos = [p for p in _positions(bench["deals"], symbol) if p["exit"] is not None]
    out["n_closed_positions"] = len(pos)
    if ccy_profit != ccy_acc or not ccy_profit:
        out["comparable"] = False
        out["note"] = (
            "Profit currency %s differs from account currency %s, so the profit is not compared. To compare, "
            "the gross profit in %s (price difference x contract size x volume) must be converted to %s at the "
            "%s/%s rate at the close time (the tester takes it from the bars/ticks of the conversion symbol: "
            "for %s%s use 1/%s%s, for %s%s use %s%s itself, otherwise a USD cross of the profit currency), "
            "which needs bars of that pair. The tick_value fields above are snapshots at the end of the run "
            "and are not valid for every trade." % (ccy_profit or "?", ccy_acc or "?", ccy_profit, ccy_acc,
                                                     ccy_profit, ccy_acc, ccy_acc, ccy_profit, ccy_acc, ccy_profit,
                                                     ccy_profit, ccy_acc, ccy_profit, ccy_acc))
        out["ok"] = None
        return out
    out["comparable"] = True
    rows, worst = [], 0.0
    n_ok_cs = n_ok_tv = 0
    for p in pos:
        e, x = p["entry"], p["exit"]
        sign = 1.0 if int(e["type"]) == DEAL_BUY else -1.0
        vol = float(e["volume"])
        dp = sign * (float(x["price"]) - float(e["price"]))
        gross_cs = dp * cs * vol if cs else None
        gross_tv = None
        if ts and (tvp or tv):
            tvv = (tvp or tv) if dp >= 0 else (tvl or tv)
            gross_tv = dp / ts * tvv * vol
        got = float(x["profit"])
        rec = {"position_id": p["position_id"], "entry": dl.epoch_text(e["time"]), "volume": vol,
               "direction": _dir_of_deal(e), "entry_price": float(e["price"]), "exit_price": float(x["price"]),
               "deal_profit": got, "gross_contract_size": _round(gross_cs, 4), "gross_tick_value": _round(gross_tv, 4)}
        if gross_cs is not None:
            rec["diff_contract_size"] = _round(got - gross_cs, 4)
            worst = max(worst, abs(got - gross_cs))
            n_ok_cs += abs(got - gross_cs) <= tol
        if gross_tv is not None:
            rec["diff_tick_value"] = _round(got - gross_tv, 4)
            n_ok_tv += abs(got - gross_tv) <= tol
        rows.append(rec)
    out.update({"tolerance": tol, "n_within_tol_contract_size": int(n_ok_cs), "n_within_tol_tick_value": int(n_ok_tv),
                "max_abs_diff_contract_size": _round(worst, 4), "positions": rows,
                "ok": bool(rows) and n_ok_cs == len(rows)})
    return out


def compare_commission(bench, symbol=None):
    """(d) commission per deal, per lot per side, per round trip (account ccy and points), at entry/exit/both."""
    info = bench["info"]
    vpp = _value_per_point_per_lot(info)
    pos = _positions(bench["deals"], symbol)
    ent, ext, rt, per_deal = [], [], [], []
    for p in pos:
        for side, d in (("entry", p["entry"]), ("exit", p["exit"])):
            if d is None:
                continue
            vol = float(d["volume"])
            tot = float(d["commission"]) + float(d["fee"])
            per_lot = tot / vol if vol else float("nan")
            per_deal.append({"position_id": p["position_id"], "side": side, "volume": vol,
                             "commission": float(d["commission"]), "fee": float(d["fee"]), "per_lot": per_lot})
            (ent if side == "entry" else ext).append(per_lot)
        if p["exit"] is not None:
            vol = float(p["entry"]["volume"])
            tot = sum(float(d["commission"]) + float(d["fee"]) for d in (p["entry"], p["exit"]))
            rt.append(-tot / vol if vol else float("nan"))

    def stats(a):
        a = [x for x in a if math.isfinite(x)]
        return {"n": len(a), "mean": _round(np.mean(a)) if a else None, "min": _round(min(a)) if a else None,
                "max": _round(max(a)) if a else None}

    se, sx = stats(ent), stats(ext)
    e_nz = se["n"] > 0 and abs(se["mean"]) > 1e-9
    x_nz = sx["n"] > 0 and abs(sx["mean"]) > 1e-9
    where = ("both" if e_nz and x_nz else "entry only" if e_nz else "exit only" if x_nz
             else "none (zero commission)" if se["n"] else "no deals")
    rt_mean = float(np.mean(rt)) if rt else None
    rt_pts = (rt_mean / vpp) if (rt_mean is not None and vpp) else None
    allpl = [x for x in ent + ext if math.isfinite(x)]
    uniform = False
    if allpl and per_deal:
        minvol = max(min(float(r["volume"]) for r in per_deal), 1e-12)
        uniform = bool((max(allpl) - min(allpl)) <= 0.01 / minvol + 1e-9)
    return {"entry_per_lot_account_ccy": se, "exit_per_lot_account_ccy": sx, "charged": where,
            "n_round_trips": len(rt), "round_trip_cost_per_lot_account_ccy": _round(rt_mean),
            "round_trip_cost_points": _round(rt_pts), "value_per_point_per_lot_account_ccy": _round(vpp, 8),
            "per_lot_uniform_within_rounding": uniform,
            "volumes_used": sorted({float(r["volume"]) for r in per_deal}),
            "account_currency": info.get("account_currency"),
            "note": "commission is negative in MT5 (a cost); costs are reported as positive numbers. Deal commissions "
                    "are rounded to the account currency digits, so a small volume gives a coarse per-lot value.",
            "deals": per_deal}


def _swap_mults(info):
    names = ["swap_sunday", "swap_monday", "swap_tuesday", "swap_wednesday", "swap_thursday", "swap_friday",
             "swap_saturday"]
    vals = [info_float(info, k) for k in names]
    if all(v is not None for v in vals):
        return vals, "swap_<weekday> ratios from run_info"
    r3 = info_int(info, "swap_rollover3days")
    m = [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]
    if r3 is not None and 0 <= r3 <= 6:
        m[r3] = 3.0
    return m, "fallback: 1 per weekday night, 3 on swap_rollover3days"


def swap_nights(entry_msc, exit_msc, mults):
    """Rollover boundaries at server midnight with entry < midnight <= exit. mults[d] (d=0 Sunday) is the charge
    ratio for the night that ENDS the weekday d at midnight. Returns (n_boundaries, weighted, triple_crossed,
    edge_case) where edge_case means a boundary lies within 2 s of either deal."""
    k0 = int(entry_msc) // DAY_MS + 1
    k1 = int(exit_msc) // DAY_MS
    n, w, triple, edge = 0, 0.0, False, False
    for k in range(k0, k1 + 1):
        dow = ((k - 1) + 4) % 7           # 1970-01-01 was a Thursday; 0 = Sunday
        n += 1
        w += mults[dow]
        triple = triple or mults[dow] >= 3.0
        m = k * DAY_MS
        if abs(m - entry_msc) < 2000 or abs(m - exit_msc) < 2000:
            edge = True
    return n, w, triple, edge


def compare_swap(bench, symbol=None, tol=0.0101):
    """(e) swap per position vs nights held (incl. triple-swap day)."""
    info = bench["info"]
    mode = info_int(info, "swap_mode")
    sl, ss = info_float(info, "swap_long"), info_float(info, "swap_short")
    vpp = _value_per_point_per_lot(info)
    mults, mult_src = _swap_mults(info)
    out = {"swap_mode": mode, "swap_mode_text": info.get("swap_mode_text"), "swap_long": sl, "swap_short": ss,
           "multipliers_sun_to_sat": mults, "multipliers_source": mult_src,
           "swap_rollover3days": info_int(info, "swap_rollover3days")}
    rows = []
    for p in _positions(bench["deals"], symbol):
        if p["exit"] is None:
            continue
        e, x = p["entry"], p["exit"]
        vol = float(e["volume"])
        sw = float(e["swap"]) + float(x["swap"])
        n, w, trip, edge = swap_nights(e["time_msc"], x["time_msc"], mults)
        rec = {"position_id": p["position_id"], "direction": _dir_of_deal(e), "entry": dl.epoch_text(e["time"]),
               "exit": dl.epoch_text(x["time"]), "volume": vol, "rollovers_crossed": n, "weighted_nights": w,
               "triple_day_crossed": bool(trip), "boundary_within_2s": bool(edge), "swap_deal": sw,
               "swap_per_weighted_night_per_lot": _round(sw / (w * vol)) if w and vol else None}
        if mode == 1 and sl is not None and ss is not None and vpp:
            pts = sl if int(e["type"]) == DEAL_BUY else ss
            rec["swap_recomputed"] = _round(w * pts * vpp * vol, 4)
            rec["diff"] = _round(sw - rec["swap_recomputed"], 4)
        rows.append(rec)
    out["positions"] = rows
    out["n_closed_positions"] = len(rows)
    out["n_triple_positions"] = sum(1 for r in rows if r["triple_day_crossed"])
    if mode == 1 and vpp:
        out["recomputed"] = True
        out["n_within_tol"] = sum(1 for r in rows if abs(r["diff"]) <= tol)
        out["tolerance"] = tol
        out["ok"] = bool(rows) and out["n_within_tol"] == len(rows)
        out["formula"] = ("swap = sum over midnights crossed of ratio[weekday ending] x swap_points(long|short) "
                          "x value_per_point_per_lot x volume; positive swap_points earn, negative pay")
    else:
        out["recomputed"] = False
        out["ok"] = None
        out["note"] = "swap mode %s is not 'points' (1): swap reported raw, not recomputed" % mode
    return out


def spread_by_year(bench, bars=None):
    """(f) spread the tester applied, from bars.tsv, by calendar year of the bar (server time)."""
    b = bench["bars"]
    if not len(b):
        return {"rows": []}
    yr = pd.to_datetime(b["bar_open_time"].astype("int64"), unit="s").dt.year
    rows = []
    for y, g in b.groupby(yr):
        sp = g["spread_points"].astype(float)
        rec = {"year": int(y), "n_bars": int(len(g)), "min": _round(sp.min(), 2), "median": _round(sp.median(), 2),
               "mean": _round(sp.mean(), 3), "max": _round(sp.max(), 2)}
        if "symbol_spread_prop" in g.columns and g["symbol_spread_prop"].notna().any():
            rec["symbol_spread_prop_median"] = _round(g["symbol_spread_prop"].median(), 2)
        if bars is not None and "spread" in bars.columns:
            m = bars[bars["time"].isin(g["bar_open_time"].astype("int64"))]
            if len(m):
                rec["exported_bar_spread_median"] = _round(float(m["spread"].median()), 2)
        rows.append(rec)
    return {"rows": rows}


def load_sessions(path, symbol):
    """Trade sessions of the symbol from the export's sessions.tsv: (list of (dow, from_s, to_s) or None, note).
    None (= always open) when the file or the symbol's trade rows are missing."""
    if path is None or not Path(path).is_file():
        return None, "sessions file not found (%s): trade sessions assumed always open" % path
    df = dl.read_tsv(path)
    need = {"symbol", "kind", "day_of_week", "from_seconds", "to_seconds"}
    if not need.issubset(df.columns):
        return None, "sessions file lacks columns %s: trade sessions assumed always open" % sorted(need)
    d = df[(df["symbol"] == symbol) & (df["kind"] == "trade")]
    d = dl.numeric(d, ["day_of_week", "from_seconds", "to_seconds"]).dropna(subset=["day_of_week", "from_seconds", "to_seconds"])
    if not len(d):
        return None, "no trade sessions for %s in %s: trade sessions assumed always open" % (symbol, path)
    ses = [(int(r.day_of_week), int(r.from_seconds), int(r.to_seconds)) for r in d.itertuples()]
    return ses, "trade sessions of %s from %s (%d rows)" % (symbol, path, len(ses))


def present_spread_median(path, symbol):
    """n_days-weighted median of the (weekday, hour) bucket medians of the recent tick spread, or None."""
    if path is None or not Path(path).is_file():
        return None
    df = dl.read_tsv(path)
    if "symbol" not in df.columns:
        return None
    d = dl.numeric(df[df["symbol"] == symbol], ["n_days", "median"]).dropna(subset=["n_days", "median"])
    d = d[d["n_days"] > 0]
    if not len(d):
        return None
    d = d.sort_values("median")
    cw = d["n_days"].cumsum()
    med = float(d["median"][cw >= cw.iloc[-1] / 2.0].iloc[0])
    return {"median_points": med, "n_buckets": int(len(d)), "n_days_total": int(d["n_days"].sum()), "source": str(path),
            "method": "n_days-weighted median of the bucket medians over all weekday x hour buckets"}


def broker_rules(bench, sessions, sessions_note, present):
    """Facts read from the data: orders rejected outside the trade session, and the applied vs present spread."""
    b = bench["bars"]
    info = bench["info"]
    fails = b[b["action"].isin(FAIL_ACTIONS)]
    last = info.get("last_error", "")
    m = re.search(r"retcode=(\d+)", last)
    c = re.search(r"comment=(.*)$", last)
    inside = outside = 0
    by_hour = Counter()
    for r in fails.itertuples():
        t = int(r.bar_open_time)
        by_hour[(((t // 86400 + 4) % 7), (t % 86400) // 3600)] += 1
        if session_open(sessions, t):
            inside += 1
        else:
            outside += 1
    acted = b[b["action"].isin(ACTIONS)]
    acted_outside = sum(1 for t in acted["bar_open_time"].astype("int64") if not session_open(sessions, int(t)))
    sp = b["spread_points"].astype(float)
    out = {"sessions_note": sessions_note, "sessions_used": sessions is not None,
           "n_failed_open": int((fails["action"] == "open_failed").sum()),
           "n_failed_close": int((fails["action"] == "close_failed").sum()),
           "failed_bars_outside_session": outside, "failed_bars_inside_session": inside,
           "successful_actions_outside_session": int(acted_outside),
           "failed_by_weekday_hour": {"%d@%02d" % k: v for k, v in sorted(by_hour.items())},
           "last_error_text": last, "retcode": int(m.group(1)) if m else None, "retcode_comment": c.group(1) if c else None,
           "tester_spread_median_points_logged_bars": _round(float(sp.median()), 2) if len(sp) else None,
           "tester_spread_mean_points_all_ticks": info_float(info, "spread_points_mean"),
           "tester_spread_median_points_all_ticks": info_float(info, "spread_points_median_hist"),
           "present_measured": present}
    return out


def compare(replay_trades, bench, bars=None, symbol=None, failures=None, sessions=None, sessions_note=None,
            present_spread=None):
    """All comparisons (a)-(f) and the broker rules. bars = exported H1 DataFrame (time, open, spread) for the
    bar-open check. failures = expected failed actions from replay(..., return_failures=True)."""
    check_period(bench)
    sym = symbol or bench["info"].get("symbol")
    res = {"a_actions": compare_actions(replay_trades, bench, sym, failures),
           "b_fills": compare_fills(bench, bars, sym),
           "c_profit": compare_profit(bench, sym),
           "d_commission": compare_commission(bench, sym),
           "e_swap": compare_swap(bench, sym),
           "f_spread": spread_by_year(bench, bars),
           "g_broker_rules": broker_rules(bench, sessions, sessions_note or "no sessions given: always open",
                                          present_spread)}
    res["all_ok"] = bool(res["a_actions"]["ok"] and res["b_fills"]["ok"])
    return res


# ---------------------------------------------------------------------------------------------
# 4. report
# ---------------------------------------------------------------------------------------------
def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp,)):
        return str(o)
    return str(o)


def _tbl(rows, cols):
    if not rows:
        return ["(none)", ""]
    L = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        L.append("| " + " | ".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + " |")
    L.append("")
    return L


def commission_csv(res, symbol):
    """DataFrame in the format build_cost_map.py --commission reads (needs symbol, round_trip_commission_points)."""
    d = res["d_commission"]
    return pd.DataFrame([{"symbol": symbol,
                          "round_trip_commission_account_ccy_per_lot": d["round_trip_cost_per_lot_account_ccy"],
                          "round_trip_commission_points": d["round_trip_cost_points"]}])


def make_markdown(res, footer, meta):
    a, b, c, d, e, f = (res[k] for k in ("a_actions", "b_fills", "c_profit", "d_commission", "e_swap", "f_spread"))
    ok = lambda v: "PASS" if v else ("n/a" if v is None else "FAIL")  # noqa: E731
    L = ["# Phase 2 bench report", "", "*" + footer + "*", "",
         "Symbol %s, period H1, tester server window %s .. %s, lots %s. Rule: entry every %s h, hold %s h." % (
             meta["symbol"], meta["window_first"], meta["window_last"], meta["lots"], meta["entry_every_hours"],
             meta["hold_hours"]), "",
         "## Verdict", "", "| item | result |", "|---|---|",
         "| (a) action bar times equal replay | **%s** |" % ok(a["ok"]),
         "| (b) fill prices equal logged ask/bid, bid equals bar open | **%s** |" % ok(b["ok"]),
         "| (c) profit recomputed | %s |" % ok(c.get("ok")),
         "| (e) swap recomputed | %s |" % ok(e.get("ok")),
         "| overall (a and b) | **%s** |" % ok(res["all_ok"]), ""]
    L += ["## (a) Actions", "",
          "Replay: %d actions, %d trades. Bench bars.tsv: %d actions. Bench deals: %d positions." % (
              a["n_replay_actions"], a["n_replay_trades"], a["n_bench_actions"], a["n_bench_positions"]), ""]
    if a["missing_in_bench"]:
        L += ["Missing in bench:", ""] + ["- %s %s" % x for x in a["missing_in_bench"]] + [""]
    if a["extra_in_bench"]:
        L += ["Extra in bench (including failed orders):", ""] + ["- %s %s" % x for x in a["extra_in_bench"]] + [""]
    L += ["Expected failed orders from the trade-session rule (replay): %d, compared with the bench `open_failed` / "
          "`close_failed` rows. Sessions: %s." % (a["n_expected_failed"], res["g_broker_rules"]["sessions_note"]), ""]
    if a["closed_by_tester_at_end"]:
        L += ["Closed by the tester at the end of the test (not by the EA; no `close` row in bars.tsv; replay has it "
              "still open; not counted as a mismatch):", ""]
        L += _tbl(a["closed_by_tester_at_end"], ["position_id", "entry", "tester_close_time", "tester_close_price", "comment"])
    if a["position_mismatches"]:
        L += ["Position mismatches:", ""] + _tbl(a["position_mismatches"], ["index", "replay_entry", "bench_entry", "problem"])
    dg = res.get("diagnostic_logged_first_tick")
    if dg and "a_ok" in dg:
        L += ["### Diagnostic (information only, not the verdict): session test at the logged first-tick time", "",
              dg["note"], "",
              "Result with logged first-tick times: (a) **%s**, (b) %s; missing %d, extra %d, position mismatches %d." % (
                  "PASS" if dg["a_ok"] else "FAIL", "PASS" if dg["b_ok"] else "FAIL", len(dg["missing_in_bench"]),
                  len(dg["extra_in_bench"]), len(dg["position_mismatches"])),
              "Seconds between the 00:00 bar open and the first tick the EA received, by action: %s." %
              dg["offset_at_00_00_bars_by_action"], ""]
        if dg["missing_in_bench"]:
            L += ["Still missing: %s" % dg["missing_in_bench"][:20], ""]
        if dg["extra_in_bench"]:
            L += ["Still extra: %s" % dg["extra_in_bench"][:20], ""]
    L += ["## (b) Fills", "",
          "Deals whose price equals the logged ask (buy deals) or bid (sell deals) within half a point: %d of %d (%s)." % (
              b["n_deals_match"], b["n_deals_checked"], b["deal_share"]),
          "A buy deal (opening a buy, or closing a sell) is compared with the ask, a sell deal with the bid.", ""]
    if b["deal_mismatches"]:
        L += _tbl(b["deal_mismatches"], ["position_id", "kind", "deal_time", "deal_type", "deal_price", "diff_points", "problem"])
    if b["excluded_end_of_test_closes"]:
        L += ["Excluded from the fill-price check (closed by the tester at the end of the test), listed separately:", ""]
        L += _tbl(b["excluded_end_of_test_closes"], ["position_id", "exit_time", "exit_price", "comment"])
    bo = b["bar_open"]
    if bo.get("checked"):
        L += ["Logged bid at the first tick vs exported bar open (within half a point): %d of %d (%s)." % (
            bo["n_match"], bo["n_rows"], bo["share"]), ""]
        if bo["mismatches"]:
            L += _tbl(bo["mismatches"][:50], ["bar", "action", "logged_bid", "bar_open", "diff_points", "problem"])
            if len(bo["mismatches"]) > 50:
                L += ["(first 50 of %d mismatches; all are in the JSON)" % len(bo["mismatches"]), ""]
    L += ["## (c) Profit", ""]
    if not c["comparable"]:
        L += [c["note"], ""]
    else:
        L += ["%d closed positions. Deal profit equals price difference x contract size (%s) x volume within %s: %d of %d; "
              "tick-value convention within tolerance: %d of %d. Largest absolute difference (contract size): %s." % (
                  c["n_closed_positions"], c["contract_size"], c["tolerance"], c["n_within_tol_contract_size"],
                  c["n_closed_positions"], c["n_within_tol_tick_value"], c["n_closed_positions"],
                  c["max_abs_diff_contract_size"]), ""]
        bad = [r for r in c["positions"] if abs(r.get("diff_contract_size") or 0) > c["tolerance"]]
        if bad:
            L += _tbl(bad[:30], ["position_id", "entry", "direction", "volume", "entry_price", "exit_price", "deal_profit",
                                 "gross_contract_size", "diff_contract_size"])
    L += ["## (d) Commission", "",
          "Charged at: **%s**. Account currency %s. Volumes used: %s." % (d["charged"], d["account_currency"], d["volumes_used"]),
          "", "| side | n | mean per lot | min | max |", "|---|---|---|---|---|"]
    for nm, k in (("entry", "entry_per_lot_account_ccy"), ("exit", "exit_per_lot_account_ccy")):
        s = d[k]
        L.append("| %s | %s | %s | %s | %s |" % (nm, s["n"], s["mean"], s["min"], s["max"]))
    L += ["", "Round trip (cost, positive): **%s %s per lot** = **%s points** of price (%d closed positions; value of one point "
           "per lot %s). Per-lot value the same on every deal within rounding: %s." % (
               d["round_trip_cost_per_lot_account_ccy"], d["account_currency"], d["round_trip_cost_points"],
               d["n_round_trips"], d["value_per_point_per_lot_account_ccy"], d["per_lot_uniform_within_rounding"]),
          "", d["note"], ""]
    L += ["## (e) Swap", "",
          "Swap mode %s (%s), swap_long %s, swap_short %s, ratios Sunday..Saturday %s (%s), 3-day rollover day %s." % (
              e["swap_mode"], e["swap_mode_text"], e["swap_long"], e["swap_short"], e["multipliers_sun_to_sat"],
              e["multipliers_source"], e["swap_rollover3days"]), ""]
    if e["recomputed"]:
        L += ["%d closed positions, %d crossed the triple-swap night. Deal swap equals the recomputed value within %s: %d of %d. "
              "Formula: %s." % (e["n_closed_positions"], e["n_triple_positions"], e["tolerance"], e["n_within_tol"],
                                e["n_closed_positions"], e["formula"]), ""]
    else:
        L += [e["note"], ""]
    L += _tbl(e["positions"][:60], ["position_id", "direction", "entry", "exit", "volume", "weighted_nights",
                                    "triple_day_crossed", "boundary_within_2s", "swap_deal", "swap_recomputed", "diff",
                                    "swap_per_weighted_night_per_lot"])
    L += ["## (f) Spread applied by the tester (from bars.tsv, by year)", ""]
    L += _tbl(f["rows"], ["year", "n_bars", "min", "median", "mean", "max", "symbol_spread_prop_median",
                          "exported_bar_spread_median"])
    g = res["g_broker_rules"]
    pm_ = g["present_measured"]
    L += ["## Broker rules observed", "",
          "- Orders sent on a bar that opens outside the trade session are rejected: %d `open_failed` and %d `close_failed` "
          "rows in bars.tsv; %d of them on bars outside the session, %d inside; successful actions outside the session: %d. "
          "Last logged error in run_info: `%s` (retcode %s, \"%s\")." % (
              g["n_failed_open"], g["n_failed_close"], g["failed_bars_outside_session"], g["failed_bars_inside_session"],
              g["successful_actions_outside_session"], g["last_error_text"], g["retcode"], g["retcode_comment"]),
          "- Sessions used: %s." % g["sessions_note"],
          "- Whether an order at a 00:00 bar is rejected follows the time of the FIRST TICK, not the bar open time: %s" % (
              ("seconds between bar open and first tick on 00:00 bars: %s (see the diagnostic under (a))." %
               dg["offset_at_00_00_bars_by_action"]) if dg and "a_ok" in dg else "not evaluated (no sessions)."),
          "- Failed orders by weekday (0 = Sunday) @ hour: %s." % g["failed_by_weekday_hour"],
          "- Spread the tester applied (generated ticks): median %s points on the logged bars, all-tick median %s and "
          "mean %s points (run_info). Present measured median spread of this symbol: %s." % (
              g["tester_spread_median_points_logged_bars"], g["tester_spread_median_points_all_ticks"],
              g["tester_spread_mean_points_all_ticks"],
              ("%s points (%s)" % (pm_["median_points"], pm_["method"])) if pm_ else "not available"), ""]
    L += ["Spread is ask minus bid at the first tick of each logged bar, in points. `exported_bar_spread_median` is the "
          "spread field stored in the exported history bars for the same bars (a placeholder before about 2019).", ""]
    return "\n".join(L)


def run_bench(bench_folder, repo, export_name, symbol, file_name=None, runs_root=None, entry_every_hours=None,
              hold_hours=None, argv=None, sessions_path=None):
    """Full job: load, replay, compare, write report files into a new P2 run. Returns (run, result, exit_code)."""
    bench = load_bench_run(bench_folder)
    check_period(bench)
    info = bench["info"]
    ee = entry_every_hours or info_int(info, "InpEntryEveryHours", 40)
    hh = hold_hours or info_int(info, "InpHoldHours", 30)
    fn = file_name or dl.barsbin.safe_bars_file_name(symbol)
    bars = dl.load_bars(repo, export_name, "H1", fn, period="discovery")
    ft, lt = info_int(info, "first_bar_time"), info_int(info, "last_bar_time")
    if ft is None or lt is None:
        raise BenchRefused("run_info.tsv has no first_bar_time / last_bar_time (incomplete run)")
    small = dl.small_dir(repo, export_name)
    sessions, sessions_note = load_sessions(sessions_path or (small / "sessions.tsv"), symbol)
    present = present_spread_median(small / "spread_by_hour_ticks.tsv", symbol)
    trades, failures = replay(bars, ee, hh, first_time=ft, last_time=lt, sessions=sessions, return_failures=True)
    run = runlog.new_run("P2", script=str(Path(__file__).name), args=argv if argv is not None else sys.argv[1:],
                         data_hash=dl.data_hash(repo, export_name), export_name=export_name, runs_root=runs_root)
    res = compare(trades, bench, bars, symbol, failures, sessions, sessions_note, present)
    res["diagnostic_logged_first_tick"] = diagnostic_logged_offsets(bars, bench, ee, hh, ft, lt, sessions, symbol)
    meta = {"symbol": symbol, "window_first": dl.epoch_text(ft), "window_last": dl.epoch_text(lt),
            "lots": info.get("lots_used"), "entry_every_hours": ee, "hold_hours": hh}
    footer = dl_footer(run, ft, lt)
    md = make_markdown(res, footer, meta)
    out = {"run_id": run.run_id, "data_hash": dl.data_hash(repo, export_name), "meta": meta, "footer": footer,
           "bench_folder": str(bench_folder), "result": res, "replay_trades": trades, "replay_expected_failures": failures,
           "bench_notes": bench["notes"], "bench_info": info}
    (run.dir / "bench_report.md").write_text(md, encoding="utf-8")
    (run.dir / "bench_report.json").write_text(json.dumps(out, indent=2, default=_json_default), encoding="utf-8")
    commission_csv(res, symbol).to_csv(run.dir / "commission_measured.csv", index=False)
    code = 0 if res["all_ok"] else 1
    runlog.finish_run(run, ["bench_report.md", "bench_report.json", "commission_measured.csv"],
                      status="ok" if code == 0 else "mismatch",
                      notes="exit code %d; (a) %s, (b) %s" % (code, res["a_actions"]["ok"], res["b_fills"]["ok"]))
    return run, res, code


def logged_offsets(bench):
    """{bar_open_time: seconds between bar open and the first tick the EA saw} from bars.tsv (diagnostic only)."""
    b = bench["bars"]
    return {int(t): int(m // 1000 - t) for t, m in zip(b["bar_open_time"], b["first_tick_time_msc"])}


def diagnostic_logged_offsets(bars, bench, ee, hh, ft, lt, sessions, symbol):
    """INFORMATION ONLY, not the verdict: replay again, taking the session test at the logged first-tick time of each bar
    (bars without a log row keep offset 0) instead of the assumed 0, and compare actions and fills."""
    if sessions is None:
        return {"note": "no trade sessions: not applicable"}
    off = logged_offsets(bench)
    tr, fl = replay(bars, ee, hh, first_time=ft, last_time=lt, sessions=sessions, first_tick_offset_seconds=off,
                    return_failures=True)
    a = compare_actions(tr, bench, symbol, fl)
    bf = compare_fills(bench, bars, symbol)
    b0 = bench["bars"]
    z = b0[(b0["bar_open_time"] % 86400 == 0) & b0["action"].isin(list(ACTIONS) + list(FAIL_ACTIONS))]
    off_by_action = {}
    for act, g in z.groupby("action"):
        o = [off[int(t)] for t in g["bar_open_time"]]
        off_by_action[act] = {"n": len(o), "min_offset_s": min(o), "max_offset_s": max(o)}
    return {"note": "Replay with the first-tick offset of each bar taken from bars.tsv. Not a tuned parameter: it is the "
                    "logged time of the first tick the EA actually received.",
            "a_ok": a["ok"], "n_expected_failed": a["n_expected_failed"], "missing_in_bench": a["missing_in_bench"],
            "extra_in_bench": a["extra_in_bench"], "position_mismatches": a["position_mismatches"],
            "closed_by_tester_at_end": a["closed_by_tester_at_end"], "b_ok": bf["ok"],
            "offset_at_00_00_bars_by_action": off_by_action}


def dl_footer(run, ft, lt):
    return runlog.figure_footer(run.run_id, run.get("data_hash"),
                                "%s .. %s" % (dl.epoch_text(ft, True), dl.epoch_text(lt, True)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bench-folder", required=True)
    ap.add_argument("--repo", default=dl.DEFAULT_REPO)
    ap.add_argument("--export", default="mt5bot_export")
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--file-name", default=None, help="bars file stem if it differs from the symbol")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--sessions", default=None, help="sessions.tsv (default <repo>/<export>/small/sessions.tsv)")
    ap.add_argument("--entry-every-hours", type=int, default=None)
    ap.add_argument("--hold-hours", type=int, default=None)
    a = ap.parse_args(argv)
    try:
        run, res, code = run_bench(a.bench_folder, a.repo, a.export, a.symbol, a.file_name, a.runs_root,
                                   a.entry_every_hours, a.hold_hours, argv if argv is not None else sys.argv[1:], a.sessions)
    except (BenchRefused, FileNotFoundError, ValueError) as ex:
        print(str(ex), file=sys.stderr)
        return 2
    print("bench run %s: (a) %s (b) %s -> %s" % (run.run_id, "PASS" if res["a_actions"]["ok"] else "FAIL",
                                                  "PASS" if res["b_fills"]["ok"] else "FAIL", run.dir))
    return code


if __name__ == "__main__":
    sys.exit(main())
