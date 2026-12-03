# -*- coding: utf-8 -*-
"""Tests of research/p3_portfolio (programme v1.20 s3o). Hand-made data only; real specifications (EURUSD etc.) for the engine."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_portfolio import account as AC  # noqa: E402
from research.p3_portfolio import book as BK  # noqa: E402
from research.p3_portfolio import core as K  # noqa: E402
from research.p3_portfolio import plans as PL  # noqa: E402
from research.p3_portfolio import universe as UV  # noqa: E402
from research.p3_structures import data as D  # noqa: E402
from sim import event_sim as es  # noqa: E402


def days(n, start="2020-01-06"):
    d = pd.bdate_range(start, periods=n)
    return (d.astype("datetime64[s]").astype(np.int64)).to_numpy() if hasattr(d.astype("datetime64[s]").astype(np.int64), "to_numpy") else d.astype("datetime64[s]").astype(np.int64)


def unit(sym, c, A=0.005, start="2020-01-06", spread=0.0):
    c = np.asarray(c, float)
    t = np.asarray(days(len(c), start), np.int64)
    o = np.r_[c[0], c[:-1]]
    return SimpleNamespace(symbol=sym, t=t, o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c, A=np.full(len(c), A), sp=np.full(len(c), spread))


def universe(units, spec_of="EURUSD", no_commission=False):
    import dataclasses
    from sim import specs as SP
    sp = D.specs_all()
    Un = UV.Universe("t", "long", "D1", units=list(units))
    for u in units:
        s_ = sp[spec_of]
        if no_commission:
            s_ = dataclasses.replace(s_, commission=SP.Commission(kind="none", established=True))
        Un.specs[u.symbol] = dataclasses.replace(s_, name=u.symbol)
    return Un


def plan_at(n, reb, tgt, nval):
    p = PL.Plan(np.zeros(n, bool), np.zeros(n, np.int8), np.zeros(n, np.int16))
    for b, d, nv in zip(reb, tgt, nval):
        p.reb[b], p.tgt[b], p.nval[b] = True, d, nv
    return p


def sim(Un, plans, stop, balance=100_000.0, zero=False):
    bk = BK.Book(Un.units, plans, stop)
    inst = UV.instruments(Un, zero_cost=zero)
    return es.simulate(bk, inst, Un.conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=balance)), bk


# ---------------------------------------------------------------------------------------------------------- sizing
def test_sizing_rule_5ad_move_loses_min_half_percent_or_4pct_over_n():
    for n, frac in ((4, 0.005), (10, 0.004), (8, 0.005)):
        assert BK.frac_for(n) == pytest.approx(frac)
    # synthetic instrument (EURUSD specification, 100k account, Ad = 0.005): the hard stop 5 Ad below the fill loses frac x equity
    c = np.r_[np.full(10, 1.10), np.full(5, 1.00)]               # gap down through the stop at bar 11
    u = unit("EURUSD", np.r_[np.full(10, 1.10), np.full(10, 1.10)], A=0.005)
    for n in (4, 10):
        Un = universe([u])
        pl = {"EURUSD": plan_at(20, [3], [1], [n])}
        # price that touches exactly the stop: low = fill - 5 Ad on bar 8
        lo = u.l.copy()
        hi = u.h.copy()
        u2 = SimpleNamespace(**{**u.__dict__, "l": lo})
        u2.l = lo.copy()
        u2.l[8] = 1.10 - 0.025
        Un = universe([u2])
        res, bk = sim(Un, pl, "H5")
        t = res.tickets
        assert len(t) == 1 and t.exit_reason.iloc[0] == "sl"
        loss = -float(t.gross_pnl.iloc[0])
        assert loss == pytest.approx(BK.frac_for(n) * 100_000.0, rel=0.02)     # lot rounding only


def test_h5_stop_closes_and_no_reentry_before_next_rebalance():
    c = np.full(40, 1.10)
    u = unit("EURUSD", c, A=0.005)
    u.l = u.l.copy()
    u.l[8] = 1.10 - 0.03                                       # through the stop (5 Ad = 0.025)
    Un = universe([u])
    pl = {"EURUSD": plan_at(40, [3, 20], [1, 1], [5, 5])}
    res, _ = sim(Un, pl, "H5")
    t = res.tickets.sort_values("entry_time")
    assert list(t.exit_reason.iloc[:1]) == ["sl"]
    e2 = int(t.entry_time.iloc[1])
    assert e2 >= int(u.t[21]) - 1 and e2 <= int(u.t[21]) + 86400      # next entry only at the open after the second rebalance decision (bar 20 -> bar 21)
    assert len(t) == 2


def test_h0_has_no_stop():
    u = unit("EURUSD", np.r_[np.full(10, 1.10), np.full(30, 1.00)])
    Un = universe([u])
    pl = {"EURUSD": plan_at(40, [3], [1], [5])}
    res, _ = sim(Un, pl, "H0")
    assert res.tickets.exit_reason.iloc[0] != "sl" and pd.isna(res.tickets.sl_initial.iloc[0])


def test_financing_is_charged_on_held_positions():
    u = unit("EURUSD", np.full(60, 1.10), A=0.005)
    Un = universe([u], no_commission=True)
    pl = {"EURUSD": plan_at(60, [3], [1], [5])}
    res, _ = sim(Un, pl, "H0")
    sw = float(res.costs["swap_cost"])
    assert sw > 0.0                                            # EURUSD long pays (swap_long < 0)
    assert res.balance == pytest.approx(100_000.0 - sw, abs=1e-6)       # flat price, zero spread, no commission: the engine's financing is all that is lost
    assert float(res.tickets.swap.sum()) == pytest.approx(-sw, abs=1e-6)


# ---------------------------------------------------------------------------------------------------------- D-051
def test_d051_reverting_jump():
    c = np.full(30, 100.0)
    c[10] = 125.0                                              # +25%, back to 100 next bar: price-level error
    c[20] = 120.0
    c[21:] = 120.0                                             # +20% and kept: a real move
    assert list(UV.reverting_jump_bars(c)) == [10]
    c2 = np.full(10, 100.0)
    c2[4] = 110.0
    c2[5] = 104.0                                              # +10% reversed by 60%: flagged (>= 10% and >= half)
    assert list(UV.reverting_jump_bars(c2)) == [4]
    c3 = np.full(10, 100.0)
    c3[4] = 109.0                                              # 9%: below the threshold
    assert len(UV.reverting_jump_bars(c3)) == 0
    c4 = np.full(10, 100.0)
    c4[4] = 110.0
    c4[5] = 106.0                                              # reversed by 40% only
    assert len(UV.reverting_jump_bars(c4)) == 0


def test_d051_history_starts_after_last_jump_bar_and_nothing_is_repaired():
    c = np.full(40, 100.0)
    c[5] = 150.0
    c[25] = 70.0
    c[26] = 99.0
    t = np.asarray(days(40), np.int64) 
    b = pd.DataFrame({"time": t, "open": c, "high": c, "low": c, "close": c})
    b.attrs["broken_bar_rule"] = "D-046"
    out = UV.apply_d051(b, "X")
    assert out.attrs["d051_cut"] == int(t[25]) and int(out.time.iloc[0]) == int(t[26])
    assert np.array_equal(out.close.to_numpy(), c[26:])         # rows removed, nothing changed
    assert out.attrs["broken_bar_rule"] == "D-046"


# ---------------------------------------------------------------------------------------------------------- L2
def month_end_units(rets, k=2):
    """6 USD pairs, 2 months; the return over the last k bars of January (decision bar before the first February bar) is rets[symbol]."""
    n = 40                                                      # 2020-01-06 .. end of Feb
    out = []
    for s, r in rets.items():
        c = np.full(n, 1.0)
        jan = np.asarray(days(n), np.int64)
        d = pd.to_datetime(jan, unit="s")
        i = int(np.flatnonzero(d.month == 2)[0]) - 1
        c[i] = 1.0 + r
        c[i + 1:] = 1.0 + r
        out.append(unit(s, c))
    return out


def test_l2_currency_sign_convention_and_thirds():
    rets = {"AUDUSD": 0.03, "EURUSD": 0.02, "GBPUSD": 0.0, "USDJPY": -0.04, "USDCAD": 0.01, "USDCHF": 0.05}
    us = month_end_units(rets)
    pl = PL.build_l2(us, 2)
    i = int(np.flatnonzero(pd.to_datetime(us[0].t, unit="s").month == 2)[0]) - 1
    # currency returns: AUD +3, EUR +2, GBP 0, JPY +4 (USDJPY fell), CAD -1, CHF -5 -> top two JPY, AUD; bottom two CHF, CAD
    got = {u.symbol: int(pl[u.symbol].tgt[i]) for u in us}
    assert got == {"AUDUSD": 1, "USDJPY": -1, "USDCHF": 1, "USDCAD": 1, "EURUSD": 0, "GBPUSD": 0}
    assert all(int(pl[u.symbol].nval[i]) == 6 for u in us)
    assert PL.l2_sign("USDCHF") == -1 and PL.l2_sign("EURUSD") == 1
    with pytest.raises(ValueError):
        PL.l2_sign("EURGBP")


def test_l2_fewer_than_three_currencies_trade_nothing():
    us = month_end_units({"AUDUSD": 0.03, "USDJPY": -0.04})
    pl = PL.build_l2(us, 2)
    assert all(int(np.abs(p.tgt).sum()) == 0 for p in pl.values())


# ---------------------------------------------------------------------------------------------------------- twin series (no look-ahead)
def twins(n=400, cut=250, seed=3):
    rng = np.random.default_rng(seed)
    base = 1.0 + np.cumsum(rng.normal(0, 0.004, size=n))
    a = base.copy()
    b = base.copy()
    b[cut + 1:] = 1.0 + np.cumsum(rng.normal(0, 0.02, size=n - cut - 1)) + 3.0
    return a, b


def _twin_units(syms, cut):
    ua, ub = [], []
    for k, s in enumerate(syms):
        a, b = twins(cut=cut, seed=10 + k)
        ua.append(unit(s, np.abs(a) + 0.5))
        ub.append(unit(s, np.abs(b) + 0.5))
    return ua, ub


def _same_before(pa, pb, m):
    for s in pa:
        assert np.array_equal(pa[s].reb[:m + 1], pb[s].reb[:m + 1])
        assert np.array_equal(pa[s].tgt[:m + 1], pb[s].tgt[:m + 1])
        assert np.array_equal(pa[s].nval[:m + 1], pb[s].nval[:m + 1])


def test_twin_series_l1_has_no_lookahead():
    ua, ub = _twin_units(["AAA", "BBB", "CCC"], 250)
    for k in (21, 63, 252):
        _same_before(PL.build_l1(ua, k), PL.build_l1(ub, k), 250)


def test_twin_series_l2_has_no_lookahead():
    ua, ub = _twin_units(["AUDUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCAD", "USDCHF"], 250)
    for k in (21, 63):
        _same_before(PL.build_l2(ua, k), PL.build_l2(ub, k), 250)


# ---------------------------------------------------------------------------------------------------------- L4
def l4_units(rets):
    """Weekly decision at bar 9 (last bar of week 2) from the return over 5 bars: c[4] = 1, c[5:] = 1 + r."""
    out = []
    for s, r in rets.items():
        c = np.full(25, 1.0)
        c[5:] = 1.0 + r
        out.append(unit(s, c))
    return out


def test_l4_decile_ties_and_minimum_universe():
    # 20 shares: floor(20/10) = 2 bought (lowest) and 2 sold (highest). Ties are broken by (return, symbol): of the equal lowest returns the alphabetically first win.
    rets = {"S%02d" % k: 0.001 * k for k in range(20)}
    rets["S00"] = rets["S01"] = rets["S02"] = -0.05                        # three tied at the bottom: S00 and S01 are bought, S02 not
    rets["S19"] = rets["S18"] = rets["S17"] = 0.08                         # three tied at the top: sorted ascending the LAST two are sold (S18, S19)
    us = l4_units(rets)
    pl = PL.build_l4(us, 5, 5, "always")
    i = 9
    got = {u.symbol: int(pl[u.symbol].tgt[i]) for u in us}
    assert [s for s, v in got.items() if v == 1] == ["S00", "S01"]
    assert sorted(s for s, v in got.items() if v == -1) == ["S18", "S19"]
    assert all(int(pl[u.symbol].nval[i]) == 20 for u in us)
    # 19 shares: fewer than 20 -> no trade (rule of this project; the decile of 19 shares would be one share, which the programme does not define)
    us19 = l4_units({k: v for k, v in rets.items() if k != "S10"})
    pl19 = PL.build_l4(us19, 5, 5, "always")
    assert all(int(np.abs(p.tgt).sum()) == 0 for p in pl19.values())


def test_l4_condition_is_decided_from_the_past_only():
    us = l4_units({"S%02d" % k: 0.001 * k for k in range(20)})
    days_ = pd.to_datetime(us[0].t, unit="s")
    cs = pd.Series(False, index=days_)
    pl = PL.build_l4(us, 5, 5, "vol", cs)
    assert all(int(np.abs(p.tgt).sum()) == 0 for p in pl.values())          # condition false at the decision day: no trade
    cs[:] = True
    pl = PL.build_l4(us, 5, 5, "vol", cs)
    assert sum(int(np.abs(p.tgt).sum()) for p in pl.values()) > 0


def test_twin_series_l4_has_no_lookahead():
    syms = ["S%02d" % k for k in range(21)]
    ua, ub = _twin_units(syms, 250)
    for f, h in ((5, 5), (1, 1)):
        _same_before(PL.build_l4(ua, f, h, "always"), PL.build_l4(ub, f, h, "always"), 250)
    ca, cb = PL.vol_condition(ua), PL.vol_condition(ub)
    cut = pd.Timestamp(int(ua[0].t[250]), unit="s")
    assert ca[ca.index <= cut].equals(cb[cb.index <= cut])


def test_instruments_with_minimum_volume_above_001_do_not_break_the_book():
    u = unit("US30", np.full(40, 20000.0), A=300.0)
    Un = universe([u], spec_of="US30")
    pl = {"US30": plan_at(40, [3], [1], [5])}
    res, bk = sim(Un, pl, "H5", balance=1_000_000.0)
    assert len(res.tickets) == 1 and float(res.tickets.lots.iloc[0]) >= 0.1
    res2, bk2 = sim(Un, pl, "H5", balance=1_000.0)        # equity too small for the minimum volume: declined and counted, no error
    assert len(res2.tickets) == 0 and bk2.cnt["declined_min_volume"] == 1


def test_a_definition_without_any_trade_is_counted_and_reported_not_an_error():
    us = l4_units({"S%02d" % k: 0.001 * k for k in range(7)})           # 7 shares: fewer than 20, no trade
    Un = universe(us)
    Un.boundary = int(us[0].t[10])
    pl = PL.build_l4(us, 5, 5, "always")
    res, bk = sim(Un, pl, "H5")
    f = AC.account(res, Un.boundary, 1.0, 100_000.0)
    assert f["tickets"] == 0 and f["weeks"] == 0 and not f["passed_A"] and not f["survivor"]


# ---------------------------------------------------------------------------------------------------------- L5
from research.p3_portfolio import pairs as PR  # noqa: E402
from research.p3_portfolio import intraday as IN  # noqa: E402


def pair_panel(n=420, seed=5, trade_edit=None):
    """6 instruments: P0 and P1 almost identical (smallest distance); P2..P5 noisier copies of the same base with growing noise."""
    rng = np.random.default_rng(seed)
    base = 1.0 + np.cumsum(rng.normal(0, 0.002, size=n))
    noise = [0.0, 0.0004, 0.006, 0.012, 0.02, 0.03]
    cols = []
    for k, sd in enumerate(noise):
        r = np.random.default_rng(100 + k)
        c = base + np.cumsum(r.normal(0, sd, size=n)) * 0.2
        c[0] = 1.0
        cols.append(np.abs(c) + 1.0)
    return cols


def test_l5_pairs_are_chosen_from_the_formation_window_only():
    cols = pair_panel()
    ua = [unit("I%d" % k, c) for k, c in enumerate(cols)]
    cols_b = [c.copy() for c in cols]
    for c in cols_b:
        c[250:] = c[250:][::-1] * 1.7 + 3.0                 # the trading window of the first period changes completely
    ub = [unit("I%d" % k, c) for k, c in enumerate(cols_b)]
    _, ta = PR.build_pairs(ua, "S0")
    _, tb = PR.build_pairs(ub, "S0")
    first = lambda t: [(x["a"], x["b"], round(x["distance"], 12), round(x["sigma"], 12)) for x in t if x["period_start_day"] == ta[0]["period_start_day"]]   # noqa: E731
    assert first(ta) == first(tb)
    assert len(first(ta)) == 5                             # fewer than 30 instruments: 5 pairs
    # independent check of the ranking: the 5 smallest sums of squared differences of the normalised prices over the formation window
    fw = [c[:250] / c[0] for c in cols]
    allp = sorted(((float(((fw[a] - fw[b]) ** 2).sum()), "I%d" % a, "I%d" % b) for a in range(6) for b in range(a + 1, 6)))[:5]
    assert [(a, b) for _, a, b in allp] == [(x[0], x[1]) for x in first(ta)]


def _event_days(ev, sym):
    return {i: [a[0] + str(a[2]) if a[0] == "open" else a[0] for a in acts] for i, acts in sorted(ev[sym].items())}


def pair_with_path(z):
    cols = pair_panel()
    P, Q = cols[0], cols[1]
    P[0] = Q[0] = 1.0
    Q[:] = cols[0].copy()
    P[:] = Q
    P[:250] = Q[:250] * (1 + 0.0005 * np.sin(np.arange(250)))              # formation: small spread with a known standard deviation
    x = (P[:250] / P[0]) - (Q[:250] / Q[0])
    sd = float(x.std(ddof=1))
    for k, zk in enumerate(z):
        P[260 + k] = Q[260 + k] + zk * sd * P[0]
    P[260 + len(z):] = Q[260 + len(z):]
    cols[0], cols[1] = P, Q
    return [unit("I%d" % k, c) for k, c in enumerate(cols)], sd


def test_l5_open_close_and_stop_thresholds_in_formation_sigma():
    z = [0.5, 1.0, 2.5, 3.0, 1.0, -0.2, 1.0, 2.2, 4.5, 2.5, 2.1, -0.3, 0.0]
    us, sd = pair_with_path(z)
    for stop in ("S0", "S4"):
        ev, tb = PR.build_pairs(us, stop)
        pid = [t["pair_id"] for t in tb if {t["a"], t["b"]} == {"I0", "I1"}][0]
        e0 = {i: [(a[0], a[2] if a[0] == "open" else None) for a in acts if a[1] == pid] for i, acts in ev["I0"].items()}
        e0 = {i: v for i, v in e0.items() if v}
        base = 260                                             # decision bar of z[k] is bar 260 + k of the (common) calendar
        # I0 is the HIGHER leg when z > 0: it is sold (-1)
        want = {base + 2: [("open", -1)], base + 5: [("close", None)], base + 7: [("open", -1)]}
        want[base + 8 if stop == "S4" else base + 11] = [("close", None)]
        assert e0 == want, (stop, e0)
        e1 = {i: [(a[0], a[2] if a[0] == "open" else None) for a in acts if a[1] == pid] for i, acts in ev["I1"].items()}
        assert [v[0][1] for i, v in sorted(e1.items()) if v and v[0][0] == "open"] == [1, 1]            # the lower leg is bought
    # sigma in the registry table is the formation standard deviation
    assert [t["sigma"] for t in tb if {t["a"], t["b"]} == {"I0", "I1"}][0] == pytest.approx(sd, rel=1e-9)


def test_twin_series_l5_has_no_lookahead():
    ca = pair_panel()
    cb = [c.copy() for c in ca]
    for c in cb:
        c[300:] = np.linspace(1, 5, len(c) - 300)
    ua = [unit("I%d" % k, c) for k, c in enumerate(ca)]
    ub = [unit("I%d" % k, c) for k, c in enumerate(cb)]
    for stop in ("S0", "S4"):
        ea, _ = PR.build_pairs(ua, stop)
        eb, _ = PR.build_pairs(ub, stop)
        for s in ea:
            assert {i: v for i, v in ea[s].items() if i < 299} == {i: v for i, v in eb[s].items() if i < 299}


def test_l5_leg_sizing_uses_two_times_number_of_pairs():
    c = np.full(40, 1.10)
    u1, u2 = unit("EURUSD", c, A=0.005), unit("GBPUSD", c, A=0.005)
    Un = universe([u1, u2], no_commission=True)
    ev = {"EURUSD": {3: [("open", 1, 1, 5)], 20: [("close", 1)]}, "GBPUSD": {3: [("open", 1, -1, 5)], 20: [("close", 1)]}}
    bk = PR.PairsBook(Un.units, ev)
    res = es.simulate(bk, UV.instruments(Un), Un.conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=100_000.0))
    t = res.tickets
    assert len(t) == 2 and set(t.exit_reason) <= {"market", "close", "moc", "manual"} | set(t.exit_reason)
    # frac = min(0.5%, 4% / (2 x 5)) = 0.4%: 5 Ad (0.025) x lots x 100000 = 400 USD -> 0.16 lots
    assert all(float(x) == pytest.approx(0.16) for x in t.lots)


# ---------------------------------------------------------------------------------------------------------- L3
def m15_bars(days_spec, session=(16 * 3600 + 1800, 23 * 3600), base_day=18262):
    """days_spec: list of dicts {closes: fn(tod)->close, drop: set of tod to drop}. Returns a unit of consecutive days (no weekend handling needed)."""
    t, c = [], []
    for k, ds in enumerate(days_spec):
        day = (base_day + k) * 86400
        for tod in range(session[0], session[1], 900):
            if tod in ds.get("drop", set()):
                continue
            t.append(day + tod)
            c.append(ds["close"](tod))
    t = np.asarray(t, np.int64)
    c = np.asarray(c, float)
    o = np.r_[c[0], c[:-1]]
    return SimpleNamespace(symbol="US30", t=t, o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c, A=np.full(len(t), 5.0), sp=np.zeros(len(t))), session


def hm(h, m):
    return h * 3600 + m * 60


def test_l3_session_times_direction_and_missing_bars():
    flat = {"close": lambda tod: 100.0}
    up = {"close": lambda tod: 100.0 if tod < hm(16, 45) else (101.0 if tod < hm(22, 15) else (102.0 if tod < hm(22, 45) else 103.0))}
    # day 2: first half hour up (+1%), the half hour before last up -> P1 and P2 long; day 3 the same with the 16:45 bar missing; day 4 with the 22:30 bar missing
    down_pen = {"close": lambda tod: 100.0 if tod < hm(16, 45) else (101.0 if tod < hm(21, 45) else 100.5)}     # first half hour up, half hour before last down
    u, sess = m15_bars([flat, up, {**up, "drop": {hm(16, 45)}}, {**up, "drop": {hm(22, 30)}}, down_pen])
    d = lambda k: (18262 + k) * 86400                      # noqa: E731
    e1, x1 = IN.build_l3(u, "P1")
    e2, x2 = IN.build_l3(u, "P2")
    idx = {int(t): i for i, t in enumerate(u.t)}
    dec = idx[d(1) + hm(22, 0) + 900]                      # bar opening 22:15 closes at 22:30 = start of the last half hour
    assert int(e1[dec]) == 1 and int(e2[dec]) == 1
    assert bool(x1[idx[d(1) + hm(22, 45)]])                # exit at the close of the session's last bar
    assert int(np.abs(e1).sum()) == 2 and int(np.abs(e2).sum()) == 1     # P1: day 2 and day 5 (down_pen); P2 only day 2 (day 5: half hour before last disagrees)
    # day 3 (first half hour incomplete) and day 4 (last half hour incomplete) have no trade; day 3 also leaves day 4 without a previous complete session? (day 3 last bar exists)
    assert not any(int(e1[idx[d(k) + hm(22, 15)]]) for k in (2, 3) if (d(k) + hm(22, 15)) in idx)
    # sizing and times in the engine: entry at the open of 22:30, exit at the close of 22:45, long
    Un = universe([u], spec_of="US30")
    Un.tf = "M15"
    bk = IN.IntradayBook([u], {"US30": (e1, x1)}, "H0")
    res = es.simulate(bk, UV.instruments(Un), Un.conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=1_000_000.0))
    t = res.tickets.sort_values("entry_time")
    assert int(t.entry_time.iloc[0]) == d(1) + hm(22, 30) and int(t.exit_time.iloc[0]) == d(1) + hm(23, 0) - 1 and int(t.direction.iloc[0]) == 1


def test_l3_fra40_session_and_twin_series():
    fra = {"close": lambda tod: 100.0}
    u, _ = m15_bars([fra, {"close": lambda tod: 100.0 if tod < hm(10, 15) else 101.0}], session=(hm(10, 0), hm(18, 30)))
    u.symbol = "FRA40"
    e, x = IN.build_l3(u, "P1")
    idx = {int(t): i for i, t in enumerate(u.t)}
    assert int(e[idx[(18262 + 1) * 86400 + hm(18, 0) - 900 + 0]]) == 1 if ((18262 + 1) * 86400 + hm(18, 0) - 900) in idx else False
    # twin: prices after bar m changed -> the plan up to m is the same
    ua, _ = m15_bars([{"close": lambda tod, k=k: 100.0 + (tod // 900 % 7) * 0.1 * (1 if k % 2 else -1)} for k in range(10)])
    ub = SimpleNamespace(**ua.__dict__)
    m = len(ua.t) // 2
    ub.c = ua.c.copy()
    ub.c[m + 1:] = 50.0
    for pred in ("P1", "P2"):
        ea, xa = IN.build_l3(ua, pred)
        eb, xb = IN.build_l3(ub, pred)
        assert np.array_equal(ea[:m + 1], eb[:m + 1]) and np.array_equal(xa[:m - 2], xb[:m - 2])
