# -*- coding: utf-8 -*-
"""One instrument x one definition on the event simulator, and the episode table (programme v1.27 s3u)."""
from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_cz34 import strategy as ST  # noqa: E402
from sim import event_sim as es  # noqa: E402
from sim import specs as SP  # noqa: E402

START = 10_000.0
SESSIONS_OFF = ("H4", "D1")       # bars open before the first trade-session second: the engine's session check would hold every order for the next bar (decision c6)


def instrument(cz, tf, zero_cost=False, sessions_off=False):
    u, spec, sp = cz.unit, cz.spec, cz.unit.sp
    if (tf in SESSIONS_OFF or sessions_off) and spec.sessions_known:
        spec = dataclasses.replace(spec, sessions_known=False)
    if zero_cost:
        sp = np.zeros_like(sp)
        spec = dataclasses.replace(spec, commission=SP.Commission(kind="none", established=True), swap_long=0.0, swap_short=0.0)
    return es.Instrument(spec, es.BarSeries(u.t, u.o, u.h, u.l, u.c, spread=sp))


def run(cz, tf, mode, conversions, zero_cost=False, strat=None):
    """(episodes DataFrame, SimResult, strategy). Episodes: one row per FILLED unit 1; R = net money / planned risk of unit 1 (lots x distance x value)."""
    s = strat or ST.CZ34({cz.unit.symbol: cz}, mode)
    res = es.simulate(s, {cz.unit.symbol: instrument(cz, tf, zero_cost)}, conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=START))
    return episode_table(cz, s, res), res, s


def episode_table(cz, s, res) -> pd.DataFrame:
    sym = cz.unit.symbol
    metas = [m for m in s.episodes if m.get("fill_bar", -1) >= 0 and m.get("lots1", 0) > 0]
    tk = res.tickets
    rows = []
    if len(tk):
        g = tk.groupby("group_id")
        tsum = g.agg(net=("net_pnl", "sum"), comm=("commission", "sum"), swap=("swap", "sum"), spread=("spread_cost", "sum"), n_tickets=("ticket", "nunique"),
                     t_exit=("exit_time", "max"), t_entry=("entry_time", "min"), bar_entry=("entry_bar_time", "min"))
        last = tk.sort_values(["group_id", "exit_time", "ticket"]).groupby("group_id").tail(1).set_index("group_id")["exit_reason"]
    for m in metas:
        if not len(tk) or m["gid"] not in tsum.index:
            continue
        a = tsum.loc[m["gid"]]
        rows.append({"gid": m["gid"], "symbol": sym, "group": m["group"], "profile": m["profile"], "side": m["side"], "grade": m["grade"], "sig_bar": m["sig_bar"], "fill_bar": m["fill_bar"],
                     "t_entry": int(a["bar_entry"]), "t_exit": int(a["t_exit"]), "net": float(a["net"]), "risk_money": m["risk_money"], "r": float(a["net"]) / m["risk_money"],
                     "n_tickets": int(a["n_tickets"]), "adds_ordered": m["adds"], "stage": m["stage"], "flipped": m["flipped"], "exit_reason": last.loc[m["gid"]],
                     "commission": float(a["comm"]), "swap": float(a["swap"]), "spread_cost": float(a["spread"]), "lots1": m["lots1"],
                     "dist": m["dist"], "atr": m["atr"], "atr20": m["atr20"], "stop_a": m["dist"] / m["atr20"], "fill_stop_hit": m["fill_stop_hit"],
                     "spring_lowered": m["spring_lowered"], "fill_dist": m.get("fill_dist", m["dist"]), "bars": int(m["bars"]) if "bars" in m else -1})
    return pd.DataFrame(rows)
