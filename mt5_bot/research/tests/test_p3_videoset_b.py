# -*- coding: utf-8 -*-
"""Addendum 17 (s3az) rows A9 and A10 (V5, V6): hand-checkable cases on small made-up arrays (fixtures only, never market data), and the frozen addendum hash."""
import datetime as dt
import hashlib
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_homehours import homehours as HH  # noqa: E402
from research.p3_videoset_b import v5_thirds as V5  # noqa: E402
from research.p3_videoset_b import v6_eurusd as V6  # noqa: E402

D = dt.date
ADDENDUM17_SHA = "e87bf30308d5624fad60e13bc6b2973d64143735bce107398e2b790dbd587e37"


def test_addendum17_hash():
    assert hashlib.sha256((MT5 / "library" / "00_phase3_programme_addendum17.md").read_bytes()).hexdigest() == ADDENDUM17_SHA


# =============================================================================================================== V5
def test_above_counts_and_shares():
    # ns = (2, 3, 4); bars before the 4th close have no target
    c = [10, 11, 12, 11, 13, 9]
    n = V5.above_counts(c, (2, 3, 4))
    assert np.isnan(n[:3]).all()
    # k=3: close 11; sma2 11.5, sma3 11.33, sma4 11.0 (11 is not strictly above 11.0) -> 0 ; k=4: 13 > 12, 12, 11.75 -> 3 ; k=5: 9 below 11, 11, 11.25 -> 0
    assert list(n[3:]) == [0, 3, 0]


@pytest.mark.parametrize("c, k, count", [
    ([9, 10, 12, 11, 10.6], 3, 1),       # 11 > sma4 10.5 only (sma2 11.5, sma3 11.0: equal is not above)
    ([10, 12, 9, 8, 9.6], 4, 2),         # 9.6 > sma2 8.8 and sma3 8.867, not sma4 9.65
    ([9, 10, 12, 11, 10.6], 4, 0),
    ([10, 11, 12, 11, 13], 4, 3),
])
def test_target_share_values(c, k, count):
    s = V5.target_share(c, (2, 3, 4))
    assert s[k] == pytest.approx(count / 3.0)


def test_target_share_all_four_levels_with_real_windows():
    # default windows 50 / 150 / 200: 200 closes of 100, then a rise: the close is above the three averages, then a fall below the 50 only is not possible; use the shape of the averages
    c = np.r_[np.full(200, 100.0), 101.0]
    s = V5.target_share(c)
    assert np.isnan(s[:199]).all() and s[199] == 0.0           # flat: the close equals every average, not above
    assert s[200] == 1.0                                       # 101 above all three
    c2 = np.r_[np.linspace(200.0, 100.0, 150), np.full(50, 100.0), 100.5]     # falling then flat: above the 50-average (flat 100) only after flat; sma150 and sma200 are higher
    s2 = V5.target_share(c2)
    assert s2[-1] == pytest.approx(1 / 3)


def test_account_known_sequence_costs_and_financing_free():
    # buy 100% at the open of bar 1 (spread 2, round-trip commission 1 -> 0.5 per side), sell everything at the open of bar 2
    o = np.array([100.0, 100.0, 110.0, 110.0])
    c = np.array([100.0, 100.0, 110.0, 110.0])
    sp = np.full(4, 2.0)
    share = np.array([1.0, 0.0, 0.0, 0.0])
    r = V5.simulate_account(o, c, sp, 1.0, share, start=1)
    assert r["changed"].tolist() == [False, True, True, False]
    # bar 1: equity 1, units 0.01, cost 0.01*(2+0.5)=0.025, cash 1-1-0.025=-0.025, close equity -0.025+1 = 0.975
    assert r["cost_frac"][1] == pytest.approx(0.025) and r["e_close"][1] == pytest.approx(0.975) and r["ret"][1] == pytest.approx(-0.025)
    # bar 2: open equity -0.025 + 0.01*110 = 1.075; sell 0.01 units at the bid, commission 0.5*0.01=0.005 -> cash 1.07
    assert r["e_open"][2] == pytest.approx(1.075) and r["cost_frac"][2] == pytest.approx(0.005 / 1.075)
    assert r["e_close"][2] == pytest.approx(1.07) and r["held"][2] == 0.0 and r["units"][2] == 0.0
    assert r["ret"][2] == pytest.approx(1.07 / 0.975 - 1.0)
    assert r["e_close"][3] == pytest.approx(1.07) and r["ret"][3] == pytest.approx(0.0)


def test_account_without_costs_flag():
    o = np.array([100.0, 100.0, 110.0])
    c = np.array([100.0, 100.0, 110.0])
    r = V5.simulate_account(o, c, np.full(3, 2.0), 1.0, np.array([1.0, 1.0, 1.0]), start=1, with_costs=False)
    assert r["cost_frac"][1] == 0.0 and r["e_close"][1] == pytest.approx(1.0) and r["e_close"][2] == pytest.approx(1.1)


def test_account_thirds_drift_and_rebalance_only_at_a_change():
    o = np.array([100.0, 100.0, 120.0, 120.0, 120.0])
    c = np.array([100.0, 110.0, 120.0, 120.0, 130.0])
    third = 1.0 / 3.0
    share = np.array([third, third, 2 * third, 2 * third, 2 * third])
    r = V5.simulate_account(o, c, np.zeros(5), 0.0, share, start=1)
    # bar 1: buy a third: units = (1/3)/100, cash 2/3
    u1 = third / 100.0
    assert r["units"][1] == pytest.approx(u1) and r["e_close"][1] == pytest.approx(2 * third + u1 * 110.0)
    # bar 2: the target is still 1/3 -> no trade, the units stay (the share drifts up with the price)
    assert not r["changed"][2] and r["units"][2] == pytest.approx(u1)
    assert r["e_open"][2] == pytest.approx(2 * third + u1 * 120.0)
    # bar 3: target 2/3 decided at the close of bar 2 -> bought at the open of bar 3 to 2/3 of the equity at that open
    eo3 = 2 * third + u1 * 120.0
    assert r["changed"][3] and r["units"][3] == pytest.approx(2 * third * eo3 / 120.0)
    assert r["units"][3] * 120.0 == pytest.approx(2 * third * eo3)
    assert r["e_open"][3] == pytest.approx(eo3)          # no costs: the trade does not change the equity
    assert r["e_close"][4] == pytest.approx(r["e_open"][3] + r["units"][3] * 10.0)


def test_account_financing_is_booked_per_unit_and_bar():
    o = np.full(4, 100.0)
    c = np.full(4, 100.0)
    fin = np.array([0.0, 0.5, 1.0, 0.0])
    r = V5.simulate_account(o, c, np.zeros(4), 0.0, np.array([1.0, 1.0, 1.0, 1.0]), start=1, fin_unit=fin)
    # units 0.01: financing 0.005 in bar 1, 0.01 in bar 2
    assert r["fin_frac"][1] == pytest.approx(0.005) and r["e_close"][1] == pytest.approx(0.995)
    assert r["fin_frac"][2] == pytest.approx(0.01 / 0.995) and r["e_close"][2] == pytest.approx(0.985)
    assert r["e_close"][3] == pytest.approx(0.985)


def test_always_fully_invested_is_buy_and_hold_one_purchase():
    o = np.array([50.0, 100.0, 100.0, 120.0, 90.0])
    c = np.array([50.0, 100.0, 110.0, 90.0, 150.0])
    r = V5.simulate_account(o, c, np.zeros(5), 0.0, np.ones(5), start=1)
    assert int(r["changed"].sum()) == 1
    assert np.allclose(r["e_close"][1:], c[1:] / o[1])      # equity = close / first open
    assert np.allclose(r["held"][1:], 1.0)


def test_drawdown_and_return_a_year():
    t0, t1 = 0, int(365.25 * 86400) - 86400                 # exactly one year
    s = V5.equity_stats([0.1, -0.2, 0.05], t0, t1)
    assert s["years"] == pytest.approx(1.0)
    assert s["max_drawdown_pct"] == pytest.approx(20.0)     # equity 1.1, 0.88, 0.924: 1 - 0.88/1.1
    assert s["return_a_year_pct"] == pytest.approx(100 * (1.1 * 0.8 * 1.05 - 1))
    assert s["ratio"] == pytest.approx(s["return_a_year_pct"] / 20.0)
    s2 = V5.equity_stats([-0.1, 0.2], t0, t1)
    assert s2["max_drawdown_pct"] == pytest.approx(10.0)    # the account before the first bar (1.0) is the first peak
    s3 = V5.equity_stats([0.01, 0.01], t0, t1)
    assert s3["max_drawdown_pct"] == 0.0 and np.isnan(s3["ratio"])
    s4 = V5.equity_stats([0.21], t0, 2 * int(365.25 * 86400) - 86400)       # two years: (1.21)^(1/2) - 1 = 10%
    assert s4["return_a_year_pct"] == pytest.approx(10.0)


# =============================================================================================================== V6
def srv(y, mo, d, h):
    return int(dt.datetime(y, mo, d, h, tzinfo=dt.timezone.utc).timestamp())


class Bars:
    """Hourly bid bars for whole server days (hours 0..23): open 100, high 100.2, spread 0.01, all pass the spread test; individual cells can be changed."""

    def __init__(self, days):
        t0 = srv(days[0].year, days[0].month, days[0].day, 0)
        self.t = np.arange(t0, t0 + 24 * 3600 * len(days), 3600, dtype=np.int64)
        self.o = np.full(len(self.t), 100.0)
        self.h = np.full(len(self.t), 100.2)
        self.sp = np.full(len(self.t), 0.01)
        self.ok = np.ones(len(self.t), bool)

    def i(self, y, mo, d, h):
        return int(np.searchsorted(self.t, srv(y, mo, d, h)))

    def run(self, days, comm=0.02):
        return V6.build_trades_v6(self.t, self.o, self.h, self.sp, self.ok, comm, days)


@pytest.mark.parametrize("day, eh, xh", [
    (D(2013, 1, 14), 11, 15),      # winter week, K = 2: London 9:00 = server 11:00
    (D(2013, 7, 15), 11, 15),      # summer week, K = 2 (the server clock follows New York + 7, London +1 in summer too)
    (D(2015, 1, 12), 12, 16),      # K = 3 stretch (2014-11-24 .. 2017-06-12), winter
    (D(2015, 7, 13), 12, 16),      # K = 3 stretch, summer
    (D(2017, 8, 14), 11, 15),      # K = 2 again (2017-06-19 .. 2017-10-23)
    (D(2017, 12, 4), 12, 16),      # K = 3 (2017-11-06 .. 2018-02-19)
    (D(2018, 7, 16), 11, 15),      # New York + 7 h from 2018-02-26, summer
    (D(2018, 12, 10), 11, 15),     # winter
    (D(2018, 3, 12), 12, 16),      # mismatch week (US on summer time, UK still on GMT): K = 3
])
def test_v6_entry_and_exit_bars_on_the_measured_clock(day, eh, xh):
    b = Bars([day])
    ie, ix = b.i(day.year, day.month, day.day, eh), b.i(day.year, day.month, day.day, xh)
    tr, sk = b.run([day])
    assert len(tr) == 1 and len(sk) == 0
    r = tr.iloc[0]
    assert (r["i_entry"], r["i_exit"], r["entry_server_hour"], r["exit_server_hour"]) == (ie, ix, eh, xh)
    assert r["side"] == -1 and not r["stopped"] and r["exit_kind"] == "time"


def test_v6_skipped_weeks_are_not_traded_and_counted():
    days = V6.trading_days(D(2017, 3, 13), D(2017, 3, 17))
    b = Bars([D(2017, 3, 13), D(2017, 3, 14), D(2017, 3, 15), D(2017, 3, 16), D(2017, 3, 17)])
    tr, sk = b.run(days)
    assert len(tr) == 0 and len(sk) == 5 and set(sk["reason"]) == {"clock of the week not decidable (addendum 16)"}
    for monday in (D(2017, 3, 20), D(2017, 10, 30)):
        tr, sk = Bars([monday]).run([monday])
        assert len(tr) == 0 and len(sk) == 1
    tr, sk = Bars([D(2017, 3, 27)]).run([D(2017, 3, 27)])        # the week after is decided (K = 3)
    assert len(tr) == 1


def test_v6_monday_to_friday_only():
    days = V6.trading_days(D(2013, 1, 12), D(2013, 1, 20))       # Saturday .. Sunday
    assert [d.weekday() for d in days] == [0, 1, 2, 3, 4] and days[0] == D(2013, 1, 14) and days[-1] == D(2013, 1, 18)


def test_v6_round_trip_cost_planned_exit():
    day = D(2013, 1, 14)
    b = Bars([day])
    b.o[b.i(2013, 1, 14, 15)] = 99.0            # exit bar open 99: the short wins 1.0 on the bid
    b.h[b.i(2013, 1, 14, 15)] = 105.0           # the high of the exit bar is not checked against the stop
    tr, _ = b.run([day])
    r = tr.iloc[0]
    # fill 100 (bid open of the 11:00 bar); buy back at the ask 99 + 0.01; commission 0.02
    assert r["gross_bp"] == pytest.approx(100.0) and r["spread_bp"] == pytest.approx(1.0) and r["comm_bp"] == pytest.approx(2.0)
    assert r["net_bp"] == pytest.approx(97.0) and r["net_bp"] == pytest.approx(r["gross_bp"] - r["spread_bp"] - r["comm_bp"])
    assert r["exit_kind"] == "time" and not r["stopped"]


def test_v6_matches_homehours_for_trades_that_are_not_stopped():
    days = [D(2013, 1, 14), D(2013, 1, 15), D(2013, 1, 16)]
    b = Bars(days)
    rng = np.random.default_rng(1)
    b.o += rng.normal(0, 0.05, len(b.o))
    b.h = b.o + 0.1
    tr, _ = b.run(days)
    ref, _ = HH.build_trades(b.t, b.o, b.sp, b.ok, 0.02, days, "W1", costs=True, mapper=lambda d, h: HH.london_to_server_epoch_c(d, {5: 9, 13: 13}[h]))
    assert len(tr) == len(ref) == 3 and not tr["stopped"].any()
    assert np.allclose(tr["gross_bp"], ref["gross_bp"]) and np.allclose(tr["net_bp"], ref["net_bp"]) and np.allclose(tr["spread_bp"], ref["spread_bp"])


def test_v6_stop_in_a_later_bar_is_at_the_stop_price():
    day = D(2013, 1, 14)
    b = Bars([day])
    j = b.i(2013, 1, 14, 12)
    b.h[j] = 101.0                                # 101.0 + spread 0.01 reaches the stop 101.0 (1% above the fill 100)
    tr, _ = b.run([day])
    r = tr.iloc[0]
    assert r["stopped"] and r["exit_kind"] == "stop" and r["i_exit"] == j
    # exit at the stop price (an ask price, no further spread): net = 100 - 101 - 0.02 = -1.02 ; before costs = 100 - (101 - 0.01) = -0.99
    assert r["net_bp"] == pytest.approx(-102.0) and r["gross_bp"] == pytest.approx(-99.0) and r["spread_bp"] == pytest.approx(1.0)


def test_v6_stop_in_the_entry_bar():
    day = D(2013, 1, 14)
    b = Bars([day])
    ie = b.i(2013, 1, 14, 11)
    b.h[ie] = 101.0
    tr, _ = b.run([day])
    r = tr.iloc[0]
    assert r["stopped"] and r["exit_kind"] == "stop" and r["i_exit"] == ie and r["net_bp"] == pytest.approx(-102.0)


def test_v6_stop_not_reached_one_tick_short():
    day = D(2013, 1, 14)
    b = Bars([day])
    b.h[b.i(2013, 1, 14, 12)] = 100.98            # + spread 0.01 = 100.99 < 101
    tr, _ = b.run([day])
    assert not tr.iloc[0]["stopped"]


def test_v6_gap_through_the_stop_exits_at_the_open():
    day = D(2013, 1, 14)
    b = Bars([day])
    j = b.i(2013, 1, 14, 13)
    b.o[j], b.h[j] = 101.5, 101.8                 # ask open 101.51 is beyond the stop 101.0
    tr, _ = b.run([day])
    r = tr.iloc[0]
    assert r["exit_kind"] == "gap" and r["stopped"] and r["i_exit"] == j
    assert r["net_bp"] == pytest.approx((100.0 - 101.51 - 0.02) / 100.0 * 1e4) and r["gross_bp"] == pytest.approx(-150.0)


def test_v6_first_hit_wins_and_exit_bar_is_not_checked():
    day = D(2013, 1, 14)
    b = Bars([day])
    b.h[b.i(2013, 1, 14, 13)] = 101.5             # first hit in bar 13 (stop price), later bars ignored
    b.o[b.i(2013, 1, 14, 14)], b.h[b.i(2013, 1, 14, 14)] = 103.0, 104.0
    tr, _ = b.run([day])
    r = tr.iloc[0]
    assert r["exit_kind"] == "stop" and r["i_exit"] == b.i(2013, 1, 14, 13) and r["net_bp"] == pytest.approx(-102.0)


def test_v6_skips_missing_bar_and_failed_spread_test():
    day = D(2013, 1, 14)
    b = Bars([day])
    b.ok[b.i(2013, 1, 14, 11)] = False
    tr, sk = b.run([day])
    assert len(tr) == 0 and sk.iloc[0]["reason"] == "entry hour fails D-035 spread test"
    b2 = Bars([day])
    keep = b2.t != srv(2013, 1, 14, 15)
    tr, sk = V6.build_trades_v6(b2.t[keep], b2.o[keep], b2.h[keep], b2.sp[keep], b2.ok[keep], 0.02, [day])
    assert len(tr) == 0 and sk.iloc[0]["reason"] == "no exit bar"
