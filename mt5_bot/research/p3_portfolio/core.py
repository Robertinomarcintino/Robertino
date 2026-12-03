# -*- coding: utf-8 -*-
"""Glue: universes by name (from the same builder that wrote tables/universes.csv), one account run, figures."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_portfolio import account as AC  # noqa: E402
from research.p3_portfolio import book as BK  # noqa: E402
from research.p3_portfolio import plans as PL  # noqa: E402
from research.p3_portfolio import pairs as PR  # noqa: E402
from research.p3_portfolio import intraday as IN  # noqa: E402
from research.p3_portfolio import universe as U  # noqa: E402
from research.p3_portfolio import build_universes as BU  # noqa: E402
from sim import event_sim as es  # noqa: E402

START = 10_000.0


def get_universe(effect, name, limit=0):
    for eff, nm, track, tf, rows, left, prep in BU.universes():
        if eff == effect and nm == name:
            return U.build(nm, rows, left, track=track, tf=tf, prep=prep, limit=limit)
    raise KeyError((effect, name))


def years_of(Un) -> float:
    return float((max(int(u.t[-1]) for u in Un.units) - min(int(u.t[0]) for u in Un.units)) / (365.25 * 86400))


def simulate(Un, strategy, zero_cost=False, start=START):
    inst = U.instruments(Un, zero_cost=zero_cost)
    return es.simulate(strategy, inst, Un.conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=start))


def run_book(Un, plans, stop, extra=None, start=START):
    return run_strategy(Un, lambda: BK.Book(Un.units, plans, stop), extra, start)


def run_strategy(Un, factory, extra=None, start=START):
    """(figures, result, strategy) of one definition on the real cost model; ``zero_*`` figures from the same definition at zero cost (not counted)."""
    bk = factory()
    res = simulate(Un, bk, start=start)
    yrs = years_of(Un)
    cnt = dict(bk.cnt)
    orders = max(cnt.get("orders", 0), 1)
    ex = {"orders": cnt.get("orders", 0), "declined_min_volume": cnt.get("declined_min_volume", 0),
          "declined_total": int(res.counters.get("declined_at_fill", 0)) + int(res.counters.get("rejected_margin", 0) if "rejected_margin" in res.counters else 0)}
    ex["declined_share"] = ex["declined_min_volume"] / orders
    fig = AC.account(res, Un.boundary, yrs, start, ex)
    bz = factory()
    rz = simulate(Un, bz, zero_cost=True, start=start)
    fz = AC.account(rz, Un.boundary, yrs, start)
    for k in ("mean_w", "t_w", "A_mean", "A_t", "B_mean", "B_t", "ret_per_year", "max_dd", "net_usd", "passed_A"):
        fig["zero_" + k] = fz[k]
    return fig, res, bk


def run_definition(Un, d, start=START):
    """(figures, result, strategy) of one definition on its (already built) universe."""
    e = d["effect"]
    if e == "L1":
        plans = PL.build_l1(Un.units, d["k"])
    elif e == "L2":
        plans = PL.build_l2(Un.units, d["k"])
    elif e == "L4":
        key = id(Un)
        if getattr(Un, "_cond", None) is None:
            Un._cond = PL.vol_condition(Un.units)
        plans = PL.build_l4(Un.units, d["formation"], d["hold"], d["cond"], Un._cond if d["cond"] == "vol" else None)
    elif e == "L5":
        ev, table = PR.build_pairs(Un.units, d["stop"])
        fig, res, bk = run_strategy(Un, lambda: PR.PairsBook(Un.units, ev), {"pairs_formed": len(table)}, start)
        return fig, res, bk
    elif e == "L3":
        pl = {u.symbol: IN.build_l3(u, d["pred"]) for u in Un.units}
        return run_strategy(Un, lambda: IN.IntradayBook(Un.units, pl, d["stop"]), None, start)
    else:
        raise NotImplementedError(e)
    return run_book(Un, plans, d["stop"], start=start)
