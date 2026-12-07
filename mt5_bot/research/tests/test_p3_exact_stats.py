# -*- coding: utf-8 -*-
"""Classification (PLAN 11.4) on synthetic trade lists, the equity at standard sizing on a hand-worked case, and the consistency of the full statistics (PLAN 11.5) on hand-made bars."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import stats as ST  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from research.p3_exact import zones as Z  # noqa: E402

WEEK = 7 * 86400
START = {1: 1_262_649_600, 2: dl.DISCOVERY_END + 3 * 86400, 3: dl.VALIDATION_FROM + 3 * 86400}          # a Monday-ish start inside each zone


def zone_trades(n, mean, a=1.0, z=1):
    """n trades, one per week, r = mean +- a alternating (weekly t = mean / (a / sqrt(n)) about)."""
    t = START[z] + np.arange(n) * WEEK
    r = mean + a * np.where(np.arange(n) % 2 == 0, 1.0, -1.0)
    return r, t


def book(spec):
    """spec: {zone: (n, mean)} -> r, t, zone arrays (all three zones)."""
    rs, ts = [], []
    for z, (n, m) in spec.items():
        r, t = zone_trades(n, m, 1.0, z)
        rs.append(r)
        ts.append(t)
    r, t = np.concatenate(rs), np.concatenate(ts)
    return r, t, Z.zone_of_times(t, "long")


GOOD = {1: (60, 0.6), 2: (60, 0.6), 3: (60, 0.6)}


def test_zone_assignment_uses_the_loader_constants():
    t = np.array([dl.DISCOVERY_END - 1, dl.DISCOVERY_END, dl.VALIDATION_FROM - 1, dl.VALIDATION_FROM, dl.SEALED_FROM - 1, dl.SEALED_FROM])
    assert list(Z.zone_of_times(t, "long")) == [1, 2, 2, 3, 3, 4]
    t = np.array([dl.RECENT_DISCOVERY_END - 1, dl.RECENT_DISCOVERY_END])
    assert list(Z.zone_of_times(t, "recent")) == [1, 2]
    assert Z.min_trades("D1") == 30 and Z.min_trades("H1") == 60 and Z.min_trades("M15") == 60 and Z.min_trades("H4") == 60


def test_a_unit_that_meets_all_three_conditions_in_all_zones_classifies():
    r, t, z = book(GOOD)
    cl = ST.classify_zones(r, t, z, "H1")
    assert cl["classified"] and all(cl["zones"][k]["ok"] for k in (1, 2, 3))
    assert cl["zones"][1]["n"] == 60 and cl["zones"][1]["t_weekly"] >= 2.0


@pytest.mark.parametrize("zone", [1, 2, 3])
@pytest.mark.parametrize("miss", ["mean", "trades", "t"])
def test_missing_one_condition_in_one_zone_means_no_classification(zone, miss):
    spec = dict(GOOD)
    if miss == "mean":
        spec[zone] = (60, -0.6)                                          # mean below zero (t negative too)
    elif miss == "trades":
        spec[zone] = (59, 0.6)                                           # one trade too few (t still high)
    else:
        spec[zone] = (60, 0.1)                                           # mean above zero, 60 trades, weekly t below 2
    r, t, zz = book(spec)
    cl = ST.classify_zones(r, t, zz, "H1")
    assert not cl["classified"]
    b = cl["zones"][zone]
    assert not b["ok"]
    assert b["ok_mean"] == (miss != "mean") and b["ok_n"] == (miss != "trades") and b["ok_t"] == (miss not in ("t", "mean"))
    assert all(cl["zones"][k]["ok"] for k in (1, 2, 3) if k != zone)       # the other zones are untouched


def test_daily_bars_need_30_trades_not_60():
    r, t, z = book({1: (30, 0.6), 2: (30, 0.6), 3: (30, 0.6)})
    assert ST.classify_zones(r, t, z, "D1")["classified"]
    assert not ST.classify_zones(r, t, z, "H4")["classified"]
    r, t, z = book({1: (29, 0.6), 2: (30, 0.6), 3: (30, 0.6)})
    assert not ST.classify_zones(r, t, z, "D1")["classified"]


def test_threshold_boundaries_mean_zero_fails_and_t_nan_fails():
    r, t, z = book({1: (60, 0.0), 2: (60, 0.6), 3: (60, 0.6)})
    r[z == 1] = np.where(np.arange((z == 1).sum()) % 2 == 0, 1.0, -1.0)    # mean exactly 0
    cl = ST.classify_zones(r, t, z, "H1")
    assert cl["zones"][1]["mean_r"] == 0.0 and not cl["zones"][1]["ok_mean"]
    # 60 trades but all in 5 weeks: fewer than 10 weeks, the weekly t is undefined and does not pass
    t2 = START[1] + (np.arange(60) // 12) * WEEK
    cl = ST.classify_zones(np.full(60, 0.5) + np.where(np.arange(60) % 2 == 0, .1, -.1), t2, np.ones(60, int), "H1")
    assert np.isnan(cl["zones"][1]["t_weekly"]) and not cl["zones"][1]["ok_t"]


def test_zone_with_no_trade_fails():
    r, t, z = book({1: (60, 0.6), 2: (60, 0.6)})
    cl = ST.classify_zones(r, t, z, "H1")
    assert cl["zones"][3]["n"] == 0 and not cl["classified"]


def test_the_weekly_t_is_the_earlier_tracks_definition():
    from research.p3_search import mining as M
    r, t = zone_trades(40, 0.4)
    got = ST.classify_zones(r, t, np.ones(40, int), "H1")["zones"][1]["t_weekly"]
    wk = M.week_index(t)
    sums = np.array([r[wk == w].sum() for w in np.unique(wk)])
    assert got == pytest.approx(sums.mean() / (sums.std(ddof=1) / np.sqrt(len(sums))))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- equity at standard sizing, hand worked
def test_daily_equity_at_standard_sizing_by_hand():
    day = 86400
    t0 = (dl.DISCOVERY_END // day - 10) * day
    t = t0 + np.arange(5) * day
    o = np.array([100, 100, 101, 104.2, 104.2])
    c = np.array([100, 101.2, 102.2, 104.2, 104.2])
    h, l = np.maximum(o, c) + 0.05, np.minimum(o, c) - 0.05
    n = 5
    ev = lambda *i: np.isin(np.arange(n), i)         # noqa: E731
    tr = K.run(o, h, l, c, np.full(n, 0.2), np.ones(n, bool), np.full(n, 2.0), ev(0), ev(), ev(2), ev(), stop_mult=1.0)
    assert len(tr["r"]) == 1 and tr["ie"][0] == 1 and tr["ix"][0] == 3 and tr["r"][0] == pytest.approx(2.0)
    eq, pnl = ST.daily_equity(tr, tr["r"], t, c, int(t[0] // day), int(t[-1] // day))
    assert pnl[0] == pytest.approx(100.0)                                 # 0.5% of 10,000 = 50 at risk, R = 2
    # end of day 1: open, marked at the close 101.2: 50 * (101.2 - 100.2) / 2 = 25; day 2: 50; day 3: exited at the open, realised 100; day 4: flat
    assert list(np.round(eq.to_numpy(), 6)) == [10000.0, 10025.0, 10050.0, 10100.0, 10100.0]
    assert isinstance(eq.index, pd.DatetimeIndex) and eq.index.is_monotonic_increasing


def test_compounding_risks_half_a_percent_of_the_equity_before_the_trade():
    e_before, pnl = ST.sequential_account([2.0, -1.0], None, None)
    assert e_before[0] == 10000.0 and pnl[0] == pytest.approx(100.0)
    assert e_before[1] == pytest.approx(10100.0) and pnl[1] == pytest.approx(-50.5)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- full statistics, consistency on hand-made bars
def synthetic_chart(n=2400, step=14400):
    t0 = dl.DISCOVERY_END - 1200 * step                                   # half of the bars in zone 1, half in zone 2
    i = np.arange(n)
    c = 100.0 + 4.0 * np.sin(i / 30.0) + 2.0 * np.sin(i / 7.3) + 0.002 * i
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c) + 0.3, np.minimum(o, c) - 0.3
    return E.ChartData(symbol="TST", tf="H4", t=t0 + i * step, o=o, h=h, l=l, c=c, sp=np.full(n, 0.02), ok=np.ones(n, bool), comm=0.04, track="long", slip=np.full(n, 0.01)), n


def test_full_statistics_are_consistent_and_deterministic():
    ch, n = synthetic_chart()
    idx = np.arange(60, n - 1, 25)
    lo = np.zeros(n, bool)
    sh = np.zeros(n, bool)
    lo[idx[::2]] = True
    sh[idx[1::2]] = True
    rule = U.normalize_exit({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.5}})
    atr = E.atr_of(ch, 14)
    tr, cnt = E.simulate(ch, lo, sh, np.zeros(n, bool), np.zeros(n, bool), exit_rule=rule, atr=atr, warmup=14)
    st, _ = E.simulate(ch, lo, sh, np.zeros(n, bool), np.zeros(n, bool), exit_rule=rule, atr=atr, warmup=14, stress=True)
    assert len(tr["r"]) > 40 and set(np.unique(tr["zone"])) == {1, 2}
    spans = ST.zone_spans(ch)
    rows = {}
    for zz in (1, 2, 0):
        m = (tr["zone"] == zz) if zz else np.ones(len(tr["r"]), bool)
        sm = (st["zone"] == zz) if zz else np.ones(len(st["r"]), bool)
        rows[zz] = ST.full_stats(tr, m, chart=ch, tf="H4", seed=11, stress_trades=st, stress_mask=sm, bench={"mean_r": np.array([0.0, 0.1, -0.1, 0.05])}, span=spans[zz])
    a, b, tot = rows[1], rows[2], rows[0]
    assert a["n"] + b["n"] == tot["n"] and a["n_long"] + b["n_long"] == tot["n_long"] and a["n_short"] + b["n_short"] == tot["n_short"]
    assert a["total_net_r"] + b["total_net_r"] == pytest.approx(tot["total_net_r"])
    assert a["mean_r"] * a["n"] + b["mean_r"] * b["n"] == pytest.approx(tot["mean_r"] * tot["n"])
    for k in ("win_rate", "pf_r", "reward_risk_r", "median_r", "t_weekly", "longest_losing_streak", "mae_r_mean", "mfe_r_mean", "avg_holding_bars", "time_in_market_share", "trades_per_month",
              "cost_spread_r_mean", "cost_commission_r_mean", "mean_r_before_costs", "boot_ci95_mean_r_lo", "boot_ci95_mean_r_hi", "acct_max_drawdown", "acct_annual_return", "acct_return_over_dd",
              "acct_profitable_month_share", "acct_best_month_share", "longest_under_water_days", "sharpe_annualised", "stress_mean_r", "stress_acct_profit_factor", "diff_to_bench_mean_r",
              "pctile_mean_r_among_bench", "gate_T1", "gate_T8", "gate_T9", "by_year_entry_r", "boot_label"):
        assert k in tot, k
    assert tot["mean_r_before_costs"] > tot["mean_r"]                     # costs are positive: the result before them is larger
    assert tot["cost_spread_r_mean"] > 0 and tot["cost_commission_r_mean"] > 0
    assert tot["boot_ci95_mean_r_lo"] <= tot["mean_r"] <= tot["boot_ci95_mean_r_hi"] or tot["n"] < 10
    assert sum(tot["by_year_entry_r"].values()) == pytest.approx(tot["total_net_r"])
    assert tot["stress_mean_r"] <= tot["mean_r"] + 1e-9                    # the stress case is never better on average (every fill is worse)
    assert 0 <= tot["time_in_market_share"] <= 1 and tot["longest_losing_streak"] >= 0
    tot2 = ST.full_stats(tr, np.ones(len(tr["r"]), bool), chart=ch, tf="H4", seed=11, stress_trades=st, stress_mask=np.ones(len(st["r"]), bool), bench={"mean_r": np.array([0.0, 0.1, -0.1, 0.05])}, span=spans[0])
    assert tot2["boot_ci95_mean_r_lo"] == tot["boot_ci95_mean_r_lo"] and tot2["boot_ci95_mean_r_hi"] == tot["boot_ci95_mean_r_hi"]       # seeded
    assert ST.seed_from_text("u|EURUSD|H1") == ST.seed_from_text("u|EURUSD|H1") != ST.seed_from_text("u|XAUUSD|H1")


def test_financing_is_outside_net_r_unless_asked():
    tr = {"r": np.array([1.0, -1.0, 0.5])}
    fin = np.array([0.1, np.nan, 0.2])
    assert list(ST.net_r(tr, fin)) == [1.0, -1.0, 0.5]
    assert list(ST.net_r(tr, fin, include_financing=True)) == pytest.approx([0.9, -1.0, 0.3])
