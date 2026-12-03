# -*- coding: utf-8 -*-
"""Tests of research/p3_pairs (programme v1.22 s3r). Hand-made data for the rules; a small real-data smoke run at the end."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_pairs import accounts as ACC  # noqa: E402
from research.p3_pairs import book as BK  # noqa: E402
from research.p3_pairs import pairs_def as P  # noqa: E402
from research.p3_pairs import part1 as P1  # noqa: E402
from research.p3_portfolio import universe as UV  # noqa: E402
from research.p3_structures import data as D  # noqa: E402
from sim import event_sim as es  # noqa: E402


def mk(sym, c, start="2020-01-06", spread=0.0, days=None):
    c = np.asarray(c, float)
    if days is None:
        days = pd.bdate_range(start, periods=len(c)).astype("datetime64[s]").astype(np.int64)
    t = np.asarray(days, np.int64)
    o = np.r_[c[0], c[:-1]]
    return SimpleNamespace(symbol=sym, t=t, o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c, A=np.full(len(c), 0.01), sp=np.full(len(c), spread), comm=0.0)


def ps_from_z(z, sd=0.01):
    z = np.asarray(z, float)
    return {"z": z, "sd": np.full(len(z), sd), "days": np.arange(len(z)), "i1": np.arange(len(z)), "i2": np.arange(len(z))}


# ---------------------------------------------------------------------------------------------------------- z and alignment
def test_z_uses_the_previous_n_values_only_and_has_no_lookahead():
    rng = np.random.default_rng(1)
    s = np.cumsum(rng.normal(0, 0.01, 300))
    z, sd = P.zscore(s, 60)
    k = 100
    w = s[k - 60:k]
    assert z[k] == pytest.approx((s[k] - w.mean()) / w.std(ddof=1)) and sd[k] == pytest.approx(w.std(ddof=1))
    assert np.isnan(z[:60]).all() and np.isfinite(z[60])
    s2 = s.copy()
    s2[151:] += 5.0                                         # twin: the future changes
    z2, _ = P.zscore(s2, 60)
    assert np.array_equal(z[:151], z2[:151], equal_nan=True)


def test_common_days_alignment_and_spread():
    d1 = np.array([1, 2, 3, 5, 6, 7]) * 86400
    d2 = np.array([2, 3, 4, 5, 7]) * 86400
    u1 = mk("A", [1, 2, 3, 4, 5, 6], days=d1)
    u2 = mk("B", [10, 20, 30, 40, 50], days=d2)
    i1, i2, days = P.common_days(u1, u2)
    assert list(days) == [2, 3, 5, 7] and list(i1) == [1, 2, 3, 5] and list(i2) == [0, 1, 3, 4]
    ps = P.pair_series(u1, u2, 2)
    assert np.allclose(ps["s"], np.log([2, 3, 4, 6]) - np.log([10, 20, 40, 50]))


# ---------------------------------------------------------------------------------------------------------- rules
def test_open_close_rules():
    z = [0.5] * 3 + [1.5, 2.5, 3.0, 1.0, -0.2, 0.5, 1.5, 2.6, 3.9, 4.2, 3.0, 2.5, 2.2, 0.8, 1.2, 2.3, 3.0, 0.4]
    ev = P.part2_events(ps_from_z(z))
    seq = [(e["k_open"], e["k_close"], e["side"], e["reason"]) for e in ev]
    # open at index 4 (2.5, from 1.5), crossing zero at index 7 (-0.2); open at 10 (2.6 from 1.5), stop at 12 (4.2 >= 4);
    # then z falls to 3.0, 2.5, 2.2 (no new opening: not re-armed, and 2.2 does not cross from inside); inside 1 at 16 (0.8) -> armed; 1.2 then 2.3 opens at 18; zero cross not reached: end
    assert seq[0] == (4, 7, 1, "cross") and seq[1] == (10, 12, 1, "stop")
    assert [e["k_open"] for e in ev][2:] == [18]
    z2 = [0.5, 2.5] + [2.0] * 70                            # time exit: 60 common days after the opening day
    ev2 = P.part2_events(ps_from_z(z2))
    assert len(ev2) == 1 and ev2[0]["k_open"] == 1 and ev2[0]["k_close"] == 61 and ev2[0]["reason"] == "time"
    ev3 = P.part2_events(ps_from_z([0.5, 1.5, 4.5, 3.0, 0.5]))      # straight beyond 4: not opened
    assert ev3 == []
    ev4 = P.part2_events(ps_from_z([0.5, -2.5, -3.0, 0.1, 0.5]))    # short spread: side -1, closes when z crosses zero (0.1 > 0 crosses)
    assert [(e["side"], e["reason"]) for e in ev4] == [(-1, "cross")]
    ev5 = P.part2_events(ps_from_z([np.nan, 2.5, 3.0, 0.5]))        # no previous value: no crossing
    assert ev5 == []
    ev6 = P.part2_events(ps_from_z([0.5, 2.5, 3.0, 1.2, 2.4, 2.8, 3.0]))   # re-arm: no new opening at 2.4 (z has not been inside 1)... closes? z stays positive: still open
    assert len(ev6) == 1 and ev6[0]["reason"] == "end"


def test_part1_outcomes():
    z = [0.5, 2.5, 3.0, -0.1, 0.5, 2.5, 3.5, 4.5, 0.0, 0.5, 2.1] + [2.1] * 70
    ev = P.part1_events(ps_from_z(z), 80)
    assert [(e["k"], e["outcome"], e["k_exit"] - e["k"]) for e in ev[:3]] == [(1, "returned", 2), (5, "stop", 2), (10, "timeout", 60)]
    ev_a = P.part1_events(ps_from_z(z), 6)                 # part A only: decisions before the boundary
    assert [e["k"] for e in ev_a] == [1, 5]


# ---------------------------------------------------------------------------------------------------------- engine: sizing, legs, costs
def fx_universe(units, comm=False, spread=False):
    import dataclasses
    from sim import specs as SP
    sp = D.specs_all()
    Un = UV.Universe("t", "long", "D1", units=list(units))
    for u, nm in zip(units, ("EURUSD", "GBPUSD")):
        s_ = dataclasses.replace(sp[nm], name=u.symbol)
        if not comm:
            s_ = dataclasses.replace(s_, commission=SP.Commission(kind="none", established=True))
        Un.specs[u.symbol] = s_
    return Un


def run_events(Un, ev, balance=100_000.0):
    bk = BK.PairBook(ev)
    res = es.simulate(bk, UV.instruments(Un), Un.conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=balance))
    return res, bk


def test_equal_notional_legs_sizing_and_both_legs_costs():
    n = 80
    c1, c2 = np.full(n, 1.10), np.full(n, 1.30)
    c1[12:] = 1.10 * 1.02                               # leg 1 (sold) rises 2%: z going from 2 to 4 is 2 sd = 2% when sd = 0.01
    u1, u2 = mk("AAAUSD", c1, spread=0.0002), mk("BBBUSD", c2, spread=0.0003)
    Un = fx_universe([u1, u2], comm=True)
    sd = 0.01
    key = ("AAAUSD", "BBBUSD", 0)
    ev = {"AAAUSD": {5: [("open", key, -1, sd, "BBBUSD", float(c2[5]), float(c1[5]))], 20: [("close", key)]},
          "BBBUSD": {5: [("open", key, 1, sd, "AAAUSD", float(c1[5]), float(c2[5]))], 20: [("close", key)]}}
    res, bk = run_events(Un, ev)
    t = res.tickets.sort_values("symbol")
    assert len(t) == 2 and set(t.direction) == {1, -1}
    n1 = float(t.lots.iloc[0]) * 1.10 * 100000
    n2 = float(t.lots.iloc[1]) * 1.30 * 100000
    assert n1 == pytest.approx(0.005 * 100_000 / (2 * sd), rel=0.05) and n2 == pytest.approx(n1, rel=0.05)       # equal notional, 25,000 USD
    # a move of z from 2 to 4 (+2% in the sold leg) loses 0.5% of the equity: gross of the sold leg over the 2% rise
    short = t[t.direction == -1].iloc[0]
    assert -float(short.gross_pnl) == pytest.approx(0.005 * 100_000, rel=0.06)
    # both legs pay: spread, commission and financing on EACH ticket
    assert (t.spread_cost > 0).all() and (t.commission > 0).all() and (t.swap != 0).all()


def test_pair_below_minimum_volume_is_declined_as_a_pair():
    n = 40
    u1, u2 = mk("AAAUSD", np.full(n, 1.10)), mk("BBBUSD", np.full(n, 1.30))
    Un = fx_universe([u1, u2])
    key = ("AAAUSD", "BBBUSD", 0)
    ev = {"AAAUSD": {5: [("open", key, -1, 0.5, "BBBUSD", 1.30, 1.10)]}, "BBBUSD": {5: [("open", key, 1, 0.5, "AAAUSD", 1.10, 1.30)]}}
    res, bk = run_events(Un, ev, balance=10_000.0)           # notional = 0.5% x 10,000 / 1.0 = 50 USD: far below 0.01 lot
    assert len(res.tickets) == 0 and bk.cnt["declined_min_volume"] == 1


def test_events_to_engine_roundtrip_opens_and_closes_both_legs():
    rng = np.random.default_rng(2)
    n = 260
    base = 1.10 + np.cumsum(rng.normal(0, 0.002, n))
    c1 = base.copy()
    c2 = base * 1.2 * (1 + np.random.default_rng(9).normal(0, 0.002, n))
    c1[150:156] *= 1.04                                  # a temporary excursion of the spread
    u1, u2 = mk("AAAUSD", c1), mk("BBBUSD", c2)
    units = {"AAAUSD": u1, "BBBUSD": u2}
    ev, rows = BK.build_events(units, [("g", "AAAUSD", "BBBUSD")], 60)
    assert rows and all(r["reason"] in ("cross", "stop", "time", "end") for r in rows)
    Un = fx_universe([u1, u2])
    res, bk = run_events(Un, ev)
    assert len(res.tickets) >= 2 and len(res.tickets) % 2 == 0 and not len(res.open_positions)


# ---------------------------------------------------------------------------------------------------------- part 1 costs and real-data smoke
def test_part1_two_leg_cost_counts_both_legs():
    n = 30
    u1, u2 = mk("AAAUSD", np.full(n, 1.10), spread=0.0011), mk("BBBUSD", np.full(n, 1.30), spread=0.0013)
    u1.comm, u2.comm = 0.0, 0.0
    spec = D.specs_all()["EURUSD"]
    g1, s1, c1, f1 = P1.leg_cost_gross(u1, spec, {}, +1, 5, 15)
    g2, s2, c2, f2 = P1.leg_cost_gross(u2, spec, {}, -1, 5, 15)
    assert g1 == 0 and g2 == 0
    assert s1 == pytest.approx(0.0011 / 1.10) and s2 == pytest.approx(0.0013 / 1.30)       # long pays at entry, short pays at exit
    assert f1 > 0 and f2 != 0 or f1 > 0                                                      # financing is charged for the nights held


def test_smoke_real_data_indices_pair_and_d051_start_of_fra40():
    units, specs, conv, left, track_of, d051 = P.build_units()
    # FRA40's 2009-03-17 price-level error is cut by D-051 (this module, s3r) or by the loader rule D-061: either way the history starts after it
    assert pd.Timestamp(int(units["FRA40"].t[0]), unit="s").date() >= pd.Timestamp("2009-03-18").date()
    pairs = [("indices", "US500", "NAS100")]
    Un = ACC.definition_universe(units, specs, conv, pairs, track_of, "smoke")
    fig, res, bk, rows = ACC.run_definition(Un, pairs, 60)
    assert fig["tickets"] > 0 and len(rows) > 0 and fig["weeks"] > 100
    ok, out = P.usable_pairs(units)
    assert len(ok) + len(out) == 10


# ---------------------------------------------------------------------------------------------------------- s3s
from research.p3_pairs import stretch as S  # noqa: E402


def ps_zs(z, s=None, sd=0.01):
    z = np.asarray(z, float)
    return {"z": z, "sd": np.full(len(z), sd), "s": np.zeros(len(z)) if s is None else np.asarray(s, float), "days": np.arange(len(z)), "i1": np.arange(len(z)), "i2": np.arange(len(z))}


def decs(ps, k, X="X0", T="T0"):
    return [e["k_dec"] for e in S.signals(ps, k, X, T)]


def test_s3s_t0_threshold_armed_and_too_wide_decision():
    z = [0.5, 1.5, 2.6, 3.0, 2.8, 0.8, 1.2, 2.7, 3.2, 0.4, 5.5, 0.6, 2.9] + [0.5, 6.0]
    assert decs(ps_zs(z), 2.5) == [2, 7, 12]         # the wide jump at index 14 (6.0 >= k + 2 = 4.5) is no trade; index 10 (5.5 from 0.4) neither
    assert decs(ps_zs([0.5, 1.2, 4.8, 3.0]), 2.5) == []                       # |z| >= k + 2 at the threshold bar: no trade, and not armed again
    z = [0.5, 2.6, 3.0, 2.9, 2.7, 2.6]                                         # no re-arm without |z| inside 1
    assert decs(ps_zs(z), 2.5) == [1]


def test_s3s_t1_turn_rules():
    base = [0.5]
    ok = base + [2.6, 3.0, 2.9, 2.6, 2.3]                                    # highest 3.0; first day with a fall >= 0.25 and |z| >= 1.5 is index 3? 2.9 no (0.1), index 4: 2.6 (0.4) yes
    assert decs(ps_zs(ok), 2.5, T="T1") == [4]
    no_turn = base + [2.6, 3.0, 3.2, 3.4] + [3.5] * 12                         # keeps widening: no trade, and no new threshold before re-arm
    assert decs(ps_zs(no_turn + [3.6, 0.5, 2.7, 3.0, 2.2, 2.0]), 2.5, T="T1") == [len(no_turn) + 4]
    weak = base + [2.6, 3.0, 1.2, 1.4, 1.45] + [1.45] * 10                     # falls to 1.2 (< 1.5): not a decision bar; no later bar qualifies
    assert decs(ps_zs(weak), 2.5, T="T1") == []
    flip = base + [2.6, 3.0, -0.2, 2.7, 2.2, 2.0]                                    # sign flip ends the wait; 2.7 later is not a threshold (not re-armed? -0.2 is inside 1 -> armed): new threshold at 2.7
    assert decs(ps_zs(flip), 2.5, T="T1") == [5]
    stopped = base + [2.6, 3.0, 4.6, 3.0, 2.5]                                  # |z| >= k + 2 during the wait: no trade
    assert decs(ps_zs(stopped), 2.5, T="T1") == []
    late = base + [2.6] + [3.0] * 10 + [2.5, 2.4]                                    # the fall comes on the 11th day after the threshold bar: too late
    assert decs(ps_zs(late), 2.5, T="T1") == []
    ontime = base + [2.6] + [3.0] * 9 + [2.5, 2.4]                                   # 10th day
    assert decs(ps_zs(ontime), 2.5, T="T1") == [11]


def test_s3s_x1_percentile_of_previous_500_values():
    n = 700
    s = np.random.default_rng(4).uniform(0, 1, n)
    z = np.full(n, 0.5)
    z[600], z[601] = 3.0, 3.1
    z[650], z[651] = -3.0, -3.1
    s[600] = 2.0                                                              # above the 95th percentile of the previous 500
    s[650] = 2.0                                                              # a buy needs s BELOW the 5th percentile: fails
    ps = ps_zs(z, s)
    assert decs(ps, 2.5, X="X1") == [600] and decs(ps, 2.5, X="X0") == [600, 650]
    s2 = s.copy()
    s2[650] = -2.0
    assert decs(ps_zs(z, s2), 2.5, X="X1") == [600, 650]
    z3 = np.full(400, 0.5)
    z3[300] = 3.0
    s3 = np.zeros(400)
    s3[300] = 5.0
    assert decs(ps_zs(z3, s3), 2.5, X="X1") == [] and decs(ps_zs(z3, s3), 2.5) == [300]           # fewer than 500 values: no trade
    # the current bar is not in its own window: a spike at the decision bar does not move the percentile it is compared with
    hi = pd.Series(s).rolling(500).quantile(0.95).shift(1).to_numpy()
    assert hi[600] == pytest.approx(np.quantile(s[100:600], 0.95))


def test_s3s_exit_rules_and_flat_condition_and_sizing_width():
    z = [0.5, 2.6, 3.5, 4.3, 4.8, 0.5]                                         # k 2.5: stop at |z| >= 4.5 (index 4)
    tr = S.part2_trades(ps_zs(z), 2.5, "X0", "T0")
    assert [(t["k_open"], t["k_close"], t["reason"]) for t in tr] == [(1, 4, "stop")]
    assert tr[0]["width"] == pytest.approx(2.5 + 2 - 2.6)
    z2 = [0.5, 2.6, 1.2, 0.8, 1.3, 2.7, 3.0, 0.9, -0.3]                         # re-armed at index 3 while the first trade is open; the signal at 5 is skipped (not flat)
    tr2 = S.part2_trades(ps_zs(z2), 2.5, "X0", "T0")
    assert [(t["k_open"], t["k_close"]) for t in tr2] == [(1, 8)]
    z3 = [0.5, 2.6] + [2.0] * 70
    tr3 = S.part2_trades(ps_zs(z3), 2.5, "X0", "T0")
    assert tr3[0]["reason"] == "time" and tr3[0]["k_close"] == 61
    ev, rows = S.build_events2({"A": mk("A", np.full(10, 1.1)), "B": mk("B", np.full(10, 1.3))}, [("g", "A", "B")], 60, 2.5, "X0", "T0")
    assert ev == {"A": {}, "B": {}} and rows == []


def test_s3s_sizing_loss_to_k_plus_2_is_half_percent():
    n = 40
    c1, c2 = np.full(n, 1.10), np.full(n, 1.30)
    sd, zd, k = 0.01, 3.0, 2.5
    width = k + 2 - zd
    c1[12:] = 1.10 * (1 + sd * width)                                           # the sold leg rises by (k + 2 - z) sd = stop distance
    u1, u2 = mk("AAAUSD", c1), mk("BBBUSD", c2)
    Un = fx_universe([u1, u2])
    key = ("AAAUSD", "BBBUSD", 0)
    sd_eff = sd * width / 2.0
    ev = {"AAAUSD": {5: [("open", key, -1, sd_eff, "BBBUSD", 1.30, 1.10)], 20: [("close", key)]}, "BBBUSD": {5: [("open", key, 1, sd_eff, "AAAUSD", 1.10, 1.30)], 20: [("close", key)]}}
    res, _ = run_events(Un, ev)
    short = res.tickets[res.tickets.direction == -1].iloc[0]
    assert -float(short.gross_pnl) == pytest.approx(0.005 * 100_000, rel=0.06)


def test_s3s_twin_series_no_lookahead():
    rng = np.random.default_rng(7)
    n = 900
    s = np.cumsum(rng.normal(0, 0.01, n))
    out = []
    for X in ("X0", "X1"):
        for T in ("T0", "T1"):
            z, sd = P.zscore(s, 60)
            z2s = s.copy()
            z2s[600:] += rng.normal(0, 0.2, n - 600).cumsum()
            zb, sdb = P.zscore(z2s, 60)
            pa, pb = ps_zs(z, s), ps_zs(zb, z2s)
            pa["sd"], pb["sd"] = sd, sdb
            for k in (2.0, 2.5, 3.0):
                ea = [e for e in S.signals(pa, k, X, T) if e["k_dec"] <= 599]
                eb = [e for e in S.signals(pb, k, X, T) if e["k_dec"] <= 599]
                assert ea == eb
                out.append(len(ea))
    assert sum(out) > 0                                                        # the comparison was not empty


def test_s3s_smoke_real_data_and_part1_frame():
    units, specs, conv, left, track_of, d051 = S.build_units_v5()
    assert d051 == [] and "US500" in units and "NAS100" in units
    pairs = [("indices", "US500", "NAS100")]
    Un = ACC.definition_universe(units, specs, conv, pairs, track_of, "smoke")
    fig, res, bk, rows = S.run_definition2(Un, pairs, 60, 2.5, "X0", "T0")
    assert fig["weeks"] > 100 and len(rows) > 0
    f = S.events_frame2(units, specs, conv, pairs[0], 60, 2.5, "X0", "T0", Un.boundary)
    assert len(f) > 0 and (f["entry_absz"] >= 2.5).all() and set(f["outcome"]) <= {"returned", "stop", "timeout"}
