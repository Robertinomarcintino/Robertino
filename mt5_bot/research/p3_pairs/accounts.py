# -*- coding: utf-8 -*-
"""Account simulation of one s3r definition (n x group) on the event simulator, reusing p3_portfolio's universe, instruments and account figures."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_pairs import book as BK
from research.p3_pairs import pairs_def as P
from research.p3_portfolio import account as AC
from research.p3_portfolio import universe as UV
from research.p3_search import harness as H
from sim import event_sim as es

START = 10_000.0


def definition_universe(units, specs, conv, pairs, track_of, name):
    syms = sorted({s for _, a, b in pairs for s in (a, b)})
    Un = UV.Universe(name, "recent" if any(track_of[s] == "recent" for s in syms) else "long", "D1")
    Un.units = [units[s] for s in syms]
    Un.specs = {s: specs[s] for s in syms}
    Un.conversions = dict(conv)
    Un.boundary, _, Un.boundary_rule = H.cell_boundary(Un.track, [u.t for u in Un.units])
    return Un


def years_of(Un):
    return float((max(int(u.t[-1]) for u in Un.units) - min(int(u.t[0]) for u in Un.units)) / (365.25 * 86400))


def simulate(Un, events, zero_cost=False, start=START):
    bk = BK.PairBook(events)
    res = es.simulate(bk, UV.instruments(Un, zero_cost=zero_cost), Un.conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=start))
    return res, bk


def run_definition(Un, pairs, n, start=START):
    ev, rows = BK.build_events({u.symbol: u for u in Un.units}, pairs, n)
    res, bk = simulate(Un, ev, False, start)
    yrs = years_of(Un)
    cnt = dict(bk.cnt)
    sig = max(cnt.get("pair_signals", 0), 1)
    ex = {"pair_signals": cnt.get("pair_signals", 0), "declined_min_volume": cnt.get("declined_min_volume", 0), "declined_share": cnt.get("declined_min_volume", 0) / sig,
          "legs_placed": cnt.get("legs_placed", 0), "rejected_margin": int(res.counters.get("rejected_margin", 0)), "boundary": Un.boundary,
          "commission_established": bool(res.meta["commission_established"])}
    fig = AC.account(res, Un.boundary, yrs, start, ex)
    rz, _ = simulate(Un, ev, True, start)
    fz = AC.account(rz, Un.boundary, yrs, start)
    for k in ("mean_w", "t_w", "A_mean", "A_t", "B_mean", "B_t", "ret_per_year", "max_dd", "net_usd", "passed_A"):
        fig["zero_" + k] = fz[k]
    return fig, res, bk, pd.DataFrame(rows)


def per_pair(res, bk, Un):
    """Net and gross result (USD) of every pair, parts A and B by the exit time of its tickets; tickets and pair events."""
    t = res.tickets
    if not len(t):
        return pd.DataFrame(columns=["pair", "part", "tickets", "net_usd", "gross_usd"])
    t = t.assign(pair=t["group_id"].map(bk.gid_pair), part=np.where(t["exit_time"].to_numpy() < Un.boundary, "A", "B"))
    return t.groupby(["pair", "part"]).agg(tickets=("net_pnl", "size"), net_usd=("net_pnl", "sum"), gross_usd=("gross_pnl", "sum")).reset_index()
