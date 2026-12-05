# -*- coding: utf-8 -*-
"""Addendum 14 (s3aw): London -> server time across winter, summer and the two US / UK summer-time mismatch periods; trades enter and exit at the open of the bar that starts at the hour; costs of
cm-mt5-0.1 (long pays the entry spread, short pays the exit spread, commission, D-035 entry test); skipped days counted; frozen addendum hash. Synthetic bars only."""
import datetime as dt
import hashlib
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_homehours import homehours as HH  # noqa: E402

D = dt.date


def srv(y, mo, d, h):
    return int(dt.datetime(y, mo, d, h, tzinfo=dt.timezone.utc).timestamp())


# server = New York + 7 h, London = zone database
@pytest.mark.parametrize("day, expect", [
    (D(2015, 1, 14), (srv(2015, 1, 14, 7), srv(2015, 1, 14, 15), srv(2015, 1, 14, 23))),      # winter: UK GMT, US EST: 05:00 London = 00:00 NY = 07:00 server
    (D(2015, 7, 15), (srv(2015, 7, 15, 7), srv(2015, 7, 15, 15), srv(2015, 7, 15, 23))),      # summer: BST, EDT
    (D(2015, 3, 16), (srv(2015, 3, 16, 8), srv(2015, 3, 16, 16), srv(2015, 3, 17, 0))),       # mismatch March: US on EDT (since 8 Mar), UK still GMT (until 29 Mar): one hour later; 21:00 London = 17:00 NY = 00:00 next server day
    (D(2016, 3, 14), (srv(2016, 3, 14, 8), srv(2016, 3, 14, 16), srv(2016, 3, 15, 0))),       # US DST began 13 Mar 2016, UK 27 Mar
    (D(2015, 10, 28), (srv(2015, 10, 28, 8), srv(2015, 10, 28, 16), srv(2015, 10, 29, 0))),   # mismatch late October: UK GMT since 25 Oct, US EDT until 1 Nov
    (D(2016, 10, 31), (srv(2016, 10, 31, 8), srv(2016, 10, 31, 16), srv(2016, 11, 1, 0))),    # UK GMT since 30 Oct, US EDT until 6 Nov
    (D(2005, 3, 30), (srv(2005, 3, 30, 6), srv(2005, 3, 30, 14), srv(2005, 3, 30, 22))),      # before 2007: UK BST since 27 Mar, US still EST until 3 Apr: London 6 h ahead, one hour EARLIER on the server clock
    (D(2015, 11, 2), (srv(2015, 11, 2, 7), srv(2015, 11, 2, 15), srv(2015, 11, 2, 23))),      # both on standard time again
])
def test_london_to_server_known_dates(day, expect):
    got = tuple(HH.london_to_server_epoch(day, h) for h in (5, 13, 21))
    assert got == expect


def test_mismatch_flag():
    assert not HH.dst_mismatch(D(2015, 1, 14)) and not HH.dst_mismatch(D(2015, 7, 15))
    assert HH.dst_mismatch(D(2005, 3, 30)) and HH.dst_mismatch(D(2015, 3, 16)) and HH.dst_mismatch(D(2015, 10, 28)) and HH.dst_mismatch(D(2016, 10, 31))
    assert not HH.dst_mismatch(D(2015, 3, 30)) and not HH.dst_mismatch(D(2015, 11, 2))


def test_inverse_round_trip_on_trade_days():
    for day in (D(2015, 1, 14), D(2015, 7, 15), D(2015, 3, 16), D(2015, 10, 28), D(2012, 3, 13), D(2012, 10, 30)):
        for h in range(24):
            t = HH.london_to_server_epoch(day, h)
            lon = HH.server_epoch_to_london(t)
            assert (lon.date(), lon.hour) == (day, h)


def test_london_hours_of_vector():
    ts = np.array([srv(2015, 1, 14, 7), srv(2015, 3, 16, 8), srv(2015, 3, 16, 7)], np.int64)
    h, d = HH.london_hours_of(ts)
    assert list(h) == [5, 5, 4] and str(d[1]) == "2015-03-16"


def hour_series(day0: dt.date, ndays: int):
    """continuous synthetic H1 bars (server clock), open = hour index * 0.0001 + 1.1."""
    base = srv(day0.year, day0.month, day0.day, 0)
    t = base + 3600 * np.arange(24 * ndays)
    o = 1.1 + 0.0001 * np.arange(len(t))
    return t, o


def test_trades_enter_at_open_of_bar_and_costs():
    t, o = hour_series(D(2015, 1, 12), 5)                       # Mon 12 Jan .. Fri 16 Jan 2015 (winter)
    sp = np.full(len(t), 0.00002)
    ok = np.ones(len(t), bool)
    days = HH.weekdays(D(2015, 1, 12), D(2015, 1, 16))
    tr, sk = HH.build_trades(t, o, sp, ok, 0.00007, days, "W3")
    assert len(tr) == 10 and len(sk) == 0
    w1 = tr[(tr["leg"] == "W1")].iloc[0]
    i_e = (srv(2015, 1, 12, 7) - t[0]) // 3600
    assert w1["t_entry"] == srv(2015, 1, 12, 7) and w1["t_exit"] == srv(2015, 1, 12, 15)
    assert o[w1["i_entry"]] == o[i_e]
    # sell at the bid open of 07:00, buy back at the ask (open + spread) of 15:00: 8 bars * 0.0001 up = loss, plus spread and commission
    gross_px = -(o[i_e + 8] - o[i_e])
    assert w1["gross_bp"] == pytest.approx(gross_px / o[i_e] * 1e4)
    assert w1["net_bp"] == pytest.approx((gross_px - 0.00002 - 0.00007) / o[i_e] * 1e4)
    w2 = tr[(tr["leg"] == "W2")].iloc[0]
    i2 = (srv(2015, 1, 12, 15) - t[0]) // 3600
    assert w2["gross_bp"] == pytest.approx((o[i2 + 8] - o[i2]) / o[i2] * 1e4)               # long: pays the entry spread
    assert w2["net_bp"] == pytest.approx(((o[i2 + 8] - o[i2]) - 0.00002 - 0.00007) / o[i2] * 1e4)


def test_spread_of_the_leg_side_and_zero_cost_mode():
    t, o = hour_series(D(2015, 1, 12), 2)
    sp = np.zeros(len(t))
    sp[(srv(2015, 1, 12, 7) - t[0]) // 3600] = 0.0010            # entry bar of W1: a short does not pay it
    ok = np.ones(len(t), bool)
    tr, _ = HH.build_trades(t, o, sp, ok, 0.0, [D(2015, 1, 12)], "W1")
    assert tr["spread_bp"].iloc[0] == 0.0
    sp[(srv(2015, 1, 12, 15) - t[0]) // 3600] = 0.0010           # exit bar of W1: the short buys back at the ask
    tr, _ = HH.build_trades(t, o, sp, ok, 0.0, [D(2015, 1, 12)], "W1")
    assert tr["spread_bp"].iloc[0] == pytest.approx(0.0010 / o[(srv(2015, 1, 12, 7) - t[0]) // 3600] * 1e4)
    tr0, _ = HH.build_trades(t, o, sp, ok, 0.00007, [D(2015, 1, 12)], "W1", costs=False)
    assert tr0["net_bp"].iloc[0] == tr0["gross_bp"].iloc[0] and tr0["comm_bp"].iloc[0] == 0.0


def test_missing_bars_and_spread_test_are_skipped_and_counted():
    t, o = hour_series(D(2015, 1, 12), 5)
    keep = np.ones(len(t), bool)
    keep[(srv(2015, 1, 13, 15) - t[0]) // 3600] = False         # Tuesday: no 13:00 London bar
    keep[(srv(2015, 1, 14, 23) - t[0]) // 3600] = False         # Wednesday: no 21:00 London bar
    t2, o2 = t[keep], o[keep]
    ok = np.ones(len(t2), bool)
    ok[np.searchsorted(t2, srv(2015, 1, 15, 7))] = False         # Thursday: 05:00 London bar fails D-035
    sp = np.zeros(len(t2))
    days = HH.weekdays(D(2015, 1, 12), D(2015, 1, 16))
    tr, sk = HH.build_trades(t2, o2, sp, ok, 0.0, days, "W3")
    reasons = {(str(r.day), r.leg): r.reason for r in sk.itertuples()}
    assert reasons[("2015-01-13", "W1")] == "no exit bar" and reasons[("2015-01-13", "W2")] == "no entry bar"
    assert reasons[("2015-01-14", "W2")] == "no exit bar"
    assert reasons[("2015-01-15", "W1")] == "entry hour fails D-035 spread test"
    assert len(tr) == 10 - 4 and len(sk) == 4


def test_mismatch_week_w2_exit_is_next_server_day_hour_zero():
    t, o = hour_series(D(2015, 3, 15), 6)
    ok = np.ones(len(t), bool)
    tr, sk = HH.build_trades(t, o, np.zeros(len(t)), ok, 0.0, [D(2015, 3, 16)], "W2")
    r = tr.iloc[0]
    assert r["dst_mismatch"] and r["entry_server_hour"] == 16 and r["exit_server_hour"] == 0 and r["exit_next_day"]


def test_weekdays_only():
    ds = HH.weekdays(D(2015, 1, 9), D(2015, 1, 13))
    assert [d.isoformat() for d in ds] == ["2015-01-09", "2015-01-12", "2015-01-13"]


def test_addendum_is_the_frozen_one():
    p = MT5 / "library" / "00_phase3_programme_addendum14.md"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == "6efdc545c91dcf164ba11ef159eadebe1b908eaaae9b0ae7dfff21f1a9712098"


# ------------------------------------------------------------------------------------------ s3ay (addendum 16): the measured clock
def cs(y, mo, d, h):
    """server epoch of a naive server date-time"""
    return srv(y, mo, d, h)


@pytest.mark.parametrize("monday, k", [
    (D(2014, 11, 17), 2), (D(2014, 11, 24), 3),                  # K 2 -> 3
    (D(2017, 3, 6), 3), (D(2017, 3, 27), 3), (D(2017, 6, 12), 3), (D(2017, 6, 19), 2),
    (D(2017, 10, 23), 2), (D(2017, 11, 6), 3), (D(2018, 2, 19), 3), (D(2018, 2, 26), "NY"),
    (D(2010, 6, 7), 2), (D(2003, 3, 3), 2)])
def test_clock_k_at_boundary_mondays(monday, k):
    assert HH.clock_k(monday) == k
    assert HH.clock_k(monday + dt.timedelta(days=4)) == k        # the Friday of the week has the Monday's K
    if k not in (None, "NY"):
        assert HH.london_to_server_epoch_c(monday, 5) == cs(monday.year, monday.month, monday.day, 5 + k)
        assert HH.london_to_server_epoch_c(monday, 13) == cs(monday.year, monday.month, monday.day, 13 + k)


def test_clock_both_sides_of_each_change():
    assert HH.clock_k(D(2014, 11, 21)) == 2 and HH.clock_k(D(2014, 11, 24)) == 3       # Friday of the last K=2 week, Monday of the first K=3 week
    assert HH.clock_k(D(2017, 6, 16)) == 3 and HH.clock_k(D(2017, 6, 19)) == 2
    assert HH.clock_k(D(2017, 10, 27)) == 2 and HH.clock_k(D(2017, 11, 6)) == 3
    assert HH.clock_k(D(2018, 2, 23)) == 3 and HH.clock_k(D(2018, 2, 26)) == "NY"


def test_london_21_with_k3_is_server_midnight_of_the_next_day():
    assert HH.london_to_server_epoch_c(D(2015, 3, 3), 21) == cs(2015, 3, 4, 0)


def test_mismatch_week_before_2014_differs_from_new_york_plus_7_by_one_hour():
    day = D(2012, 3, 12)                         # US on EDT since 11 Mar 2012, UK on GMT until 25 Mar: New York + 7 gives London + 3
    assert HH.london_to_server_epoch(day, 5) == cs(2012, 3, 12, 8)
    assert HH.london_to_server_epoch_c(day, 5) == cs(2012, 3, 12, 7)          # measured: K = 2
    day = D(2012, 1, 16)                         # normal week: both agree
    assert HH.london_to_server_epoch_c(day, 13) == HH.london_to_server_epoch(day, 13) == cs(2012, 1, 16, 15)


def test_2018_mismatch_week_equals_new_york_plus_7():
    for day in (D(2018, 3, 12), D(2018, 3, 19), D(2018, 10, 29), D(2018, 7, 16)):
        for h in (5, 13, 21):
            assert HH.london_to_server_epoch_c(day, h) == HH.london_to_server_epoch(day, h)
    assert HH.london_to_server_epoch_c(D(2018, 3, 12), 5) == cs(2018, 3, 12, 8)


def test_three_weeks_are_skipped_and_counted():
    for monday in (D(2017, 3, 13), D(2017, 3, 20), D(2017, 10, 30)):
        for i in range(5):
            day = monday + dt.timedelta(days=i)
            assert HH.clock_k(day) is None and HH.london_to_server_epoch_c(day, 5) is None
    t = np.array([cs(2017, 3, 13, 8), cs(2017, 3, 13, 16)], np.int64)
    n = len(t)
    tr, sk = HH.build_trades(t, np.ones(n), np.zeros(n), np.ones(n, bool), 0.0, [D(2017, 3, 13)], "W1", mapper=HH.london_to_server_epoch_c)
    assert len(tr) == 0 and len(sk) == 1 and "not decidable" in sk["reason"].iloc[0]


def test_old_mapping_and_old_build_trades_unchanged():
    assert HH.london_to_server_epoch(D(2015, 3, 16), 21) == cs(2015, 3, 17, 0)
    assert HH.london_to_server_epoch(D(2016, 3, 14), 5) == cs(2016, 3, 14, 8)
    assert HH.london_to_server_epoch(D(2015, 1, 14), 13) == cs(2015, 1, 14, 15)
    t = np.array([cs(2015, 1, 14, 7), cs(2015, 1, 14, 15)], np.int64)
    o = np.array([1.2, 1.1])
    tr, sk = HH.build_trades(t, o, np.zeros(2), np.ones(2, bool), 0.0, [D(2015, 1, 14)], "W1")
    assert len(tr) == 1 and len(sk) == 0 and tr["side"].iloc[0] == -1


def test_server_epoch_to_london_hour_c_inverts_the_clock():
    for day in (D(2012, 3, 12), D(2015, 3, 3), D(2017, 7, 5), D(2017, 12, 5), D(2018, 3, 12), D(2018, 7, 17)):
        for h in (5, 13, 21):
            te = HH.london_to_server_epoch_c(day, h)
            assert HH.server_epoch_to_london_hour_c(te) == (h, day)
    assert HH.server_epoch_to_london_hour_c(cs(2017, 3, 14, 10)) is None


def test_addendum_16_is_the_frozen_one():
    p = MT5 / "library" / "00_phase3_programme_addendum16.md"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == "509eb8a470fd517d0687229ea6c9200597cadb155ce847a67c2e848528ca492c"
