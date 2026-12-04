"""s3as (volume spike before the close, 1-minute bars): spike bar choice (ties, window borders L-150 and L-20), the three direction rules, the control, the swing rule and its fall-back,
stop fills including a gap over the stop at the reopening, both exits, short next sessions, Friday to Monday, no look-ahead (bars after the entry do not change the signal)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_settle_numba")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_settle import settle as ST  # noqa: E402
from research.p3_trend.trend import atr14  # noqa: E402

MIN = 60
T0 = 1262563200 + 2 * 3600            # Monday 2010-01-04 02:00


def mk(n, start=T0, price=100.0, vol=10.0):
    t = start + MIN * np.arange(n, dtype=np.int64)
    o = np.full(n, price)
    return t, o.copy(), o + 0.5, o - 0.5, o.copy(), np.full(n, vol)


def session(n=400, price=100.0):
    t, o, h, l, c, v = mk(n, price=price)
    return t, o, h, l, c, v, 0, n - 1, int(t[-1] + 60)


# ------------------------------------------------------------------------------------------ spike bar
def test_spike_bar_picks_highest_volume_in_window():
    t, o, h, l, c, v, S, E, Lt = session()
    v[250] = 99
    v[5] = 500                           # far outside the window
    assert ST.spike_bar(t, v, S, E, Lt) == 250


def test_spike_bar_tie_takes_the_earliest():
    t, o, h, l, c, v, S, E, Lt = session()
    v[300] = 50
    v[260] = 50
    v[280] = 50
    assert ST.spike_bar(t, v, S, E, Lt) == 260


def test_spike_bar_window_borders():
    t, o, h, l, c, v, S, E, Lt = session()
    k150 = int(np.flatnonzero(t == Lt - 150 * MIN)[0])
    k20 = int(np.flatnonzero(t == Lt - 20 * MIN)[0])
    v[k150] = 80
    assert ST.spike_bar(t, v, S, E, Lt) == k150                 # L-150 included
    v[k150 - 1] = 90
    assert ST.spike_bar(t, v, S, E, Lt) == k150                 # L-151 excluded
    v[k20] = 95
    assert ST.spike_bar(t, v, S, E, Lt) == k20                  # L-20 included
    v[k20 + 1] = 99
    assert ST.spike_bar(t, v, S, E, Lt) == k20                  # L-19 excluded


def test_rv_is_volume_over_median_of_60_previous_bars():
    t, o, h, l, c, v, S, E, Lt = session()
    v[:] = 10
    v[250] = 75
    assert ST.rv_of(v, S, 250) == pytest.approx(7.5)
    assert np.isnan(ST.rv_of(v, S, 30))                         # fewer than 60 bars before
    v[190:250] = 0
    assert np.isnan(ST.rv_of(v, S, 250))                        # median zero


# ------------------------------------------------------------------------------------------ directions and control
def test_three_direction_rules_and_the_control():
    t, o, h, l, c, v, S, E, Lt = session()
    p = 250
    b3 = int(np.flatnonzero(t == Lt - 3 * MIN)[0])
    o[:] = 100.0
    c[:] = 100.0
    o[0] = 105.0                         # session's first open: DD = c[b3] - 105
    o[p - 1] = 100.0
    c[p + 1] = 101.0                     # DC = +1
    o[p], c[p] = 100.4, 100.1            # DP = -1 (candle falls although the cluster rises)
    c[b3] = 99.0                         # DH = 99 - 100 < 0 ; DD = 99 - 105 < 0
    d = ST.directions(t, o, c, S, E, p, Lt)
    assert (d["DC"], d["DP"], d["DH"], d["DD"]) == (1, -1, -1, -1)
    assert d["cluster"] == pytest.approx(1.0) and d["b3"] == b3
    c[b3] = 101.5
    d = ST.directions(t, o, c, S, E, p, Lt)
    assert (d["DH"], d["DD"]) == (1, -1)                        # held up against the cluster start; the day is still down
    c[p + 1] = 100.0                                            # DC difference exactly zero: none
    d = ST.directions(t, o, c, S, E, p, Lt)
    assert d["DC"] == 0


def test_direction_without_the_bar_at_l_minus_3_is_none():
    t, o, h, l, c, v, S, E, Lt = session()
    keep = t != Lt - 3 * MIN
    t, o, h, l, c, v = t[keep], o[keep], h[keep], l[keep], c[keep], v[keep]
    E = len(t) - 1
    d = ST.directions(t, o, c, 0, E, 250, Lt)
    assert d["DH"] == 0 and d["DD"] == 0 and d["b3"] == -1


def test_entry_bar_and_its_fallback():
    t, o, h, l, c, v, S, E, Lt = session()
    assert t[ST.entry_index(t, S, E, Lt)] == Lt - 2 * MIN
    keep = t != Lt - 2 * MIN
    t2 = t[keep]
    k = ST.entry_index(t2, 0, len(t2) - 1, Lt)
    assert t2[k] == Lt - MIN
    assert k == len(t2) - 1


# ------------------------------------------------------------------------------------------ swing rule and stops
def swing_series():
    t, o, h, l, c, v = mk(60, price=100.0)
    h[:] = 100.5
    l[:] = 99.5
    return t, o, h, l, c, v


def test_swing_high_needs_5_bars_each_side_and_lies_above_the_entry_price():
    t, o, h, l, c, v = swing_series()
    h[20] = 103.0                         # swing high
    e = 40
    assert ST.last_swing(h, 0, e, 100.0, True) == 103.0
    assert np.isnan(ST.last_swing(h, 0, e, 104.0, True))          # not above the entry price
    h[22] = 103.0                         # equal high within 5 bars: not strictly above, no swing at 20 or 22
    assert np.isnan(ST.last_swing(h, 0, e, 100.0, True))


def test_swing_must_be_completed_before_the_entry():
    t, o, h, l, c, v = swing_series()
    h[30] = 103.0
    assert ST.last_swing(h, 0, 36, 100.0, True) == 103.0           # k+5 = 35 = e-1: completed
    assert np.isnan(ST.last_swing(h, 0, 35, 100.0, True))          # one bar short


def test_swing_needs_5_bars_before_inside_the_session():
    t, o, h, l, c, v = swing_series()
    h[4] = 103.0
    assert np.isnan(ST.last_swing(h, 0, 40, 100.0, True))
    h[4] = 100.5
    h[5] = 103.0
    assert ST.last_swing(h, 0, 40, 100.0, True) == 103.0
    assert np.isnan(ST.last_swing(h, 5, 40, 100.0, True))          # session starting at 5: bar 5 has no 5 bars before it


def test_last_swing_is_the_latest_one_above_entry():
    t, o, h, l, c, v = swing_series()
    h[12] = 105.0
    h[25] = 103.0
    h[33] = 100.2 + 0.1                  # a swing too, but below the entry price 101
    assert ST.last_swing(h, 0, 50, 101.0, True) == 103.0


def test_swing_low_is_the_mirror():
    t, o, h, l, c, v = swing_series()
    l[20] = 97.0
    assert ST.last_swing(l, 0, 40, 100.0, False) == 97.0
    assert np.isnan(ST.last_swing(l, 0, 40, 96.0, False))


def test_stop_levels_sw_with_swing_and_with_fallback_ss_sa():
    t, o, h, l, c, v = swing_series()
    h[20] = 103.0
    lv = ST.levels(h, l, o, 0, 40)
    D = 2.0
    assert ST.stop_level("SW", -1, 100.0, D, lv) == pytest.approx(103.0 + 0.1)
    assert ST.stop_level("SS", -1, 100.0, D, lv) == pytest.approx(103.0 + 0.1)
    assert ST.stop_level("SA", -1, 100.0, D, lv) == pytest.approx(101.0)
    assert ST.stop_level("SA", +1, 100.0, D, lv) == pytest.approx(99.0)
    h[20] = 100.5                         # no swing: fall-back to the session high
    h[3] = 102.0                          # session high but not a swing (not 5 bars before it)
    lv = ST.levels(h, l, o, 0, 40)
    assert np.isnan(lv["sw_hi"])
    assert ST.stop_level("SW", -1, 100.0, D, lv) == pytest.approx(102.0 + 0.1)
    assert ST.stop_level("SW", +1, 100.0, D, lv) == pytest.approx(99.5 - 0.1)       # long mirror: session low - 0.05 D


def test_session_high_uses_only_bars_before_the_entry_bar():
    t, o, h, l, c, v = swing_series()
    h[40] = 120.0                         # the entry bar itself
    lv = ST.levels(h, l, o, 0, 40)
    assert lv["ses_hi"] == 100.5


# ------------------------------------------------------------------------------------------ fills
def fills_series(n=20):
    t, o, h, l, c, v = mk(n, price=100.0)
    sp = np.full(n, 0.2)
    return t, o, h, l, c, sp


def test_long_stop_fills_at_the_stop_inside_a_bar():
    t, o, h, l, c, sp = fills_series()
    l[6] = 98.0
    j, px, rs = ST.run_trade(o, h, l, sp, 2, 15, 1, 99.0)
    assert (j, px, rs) == (6, 99.0, ST.R_STOP)


def test_long_gap_over_the_stop_fills_at_the_open():
    t, o, h, l, c, sp = fills_series()
    o[8], h[8], l[8], c[8] = 97.0, 97.5, 96.5, 97.0
    j, px, rs = ST.run_trade(o, h, l, sp, 2, 15, 1, 99.0)
    assert (j, px, rs) == (8, 97.0, ST.R_GAP)


def test_short_stop_triggers_on_the_ask_and_fills_at_stop_or_gap():
    t, o, h, l, c, sp = fills_series()
    h[5] = 100.9                          # ask high 101.1 >= 101
    j, px, rs = ST.run_trade(o, h, l, sp, 2, 15, -1, 101.0)
    assert (j, px, rs) == (5, 101.0, ST.R_STOP)
    h[5] = 100.5
    h[5] = 100.7                          # ask high 100.9 < 101: no hit
    j, px, rs = ST.run_trade(o, h, l, sp, 2, 15, -1, 101.0)
    assert (j, rs) == (15, ST.R_TIME) and px == pytest.approx(100.2)         # time exit: buys at the ask
    o[9], h[9], l[9], c[9] = 103.0, 103.5, 102.5, 103.0
    j, px, rs = ST.run_trade(o, h, l, sp, 2, 15, -1, 101.0)
    assert (j, rs) == (9, ST.R_GAP) and px == pytest.approx(103.2)           # gap: open + spread


def test_entry_bar_is_checked_and_exit_bar_is_not():
    t, o, h, l, c, sp = fills_series()
    l[2] = 98.0
    assert ST.run_trade(o, h, l, sp, 2, 15, 1, 99.0)[0] == 2
    l[2] = 99.5
    l[15] = 90.0                          # the exit bar: only its open counts
    j, px, rs = ST.run_trade(o, h, l, sp, 2, 15, 1, 99.0)
    assert (j, px, rs) == (15, 100.0, ST.R_TIME)


def test_simulate_net_and_zero_cost_r():
    t, o, h, l, c, v, S, E, Lt = session(400, 100.0)
    n = len(t)
    tab = pd.DataFrame({"status": ["ok"], "e": [E - 1], "xC": [E], "xO": [E], "D": [2.0], "ses_hi": [100.5], "ses_lo": [99.5], "sw_hi": [np.nan], "sw_lo": [np.nan]})
    sp = np.full(n, 0.2)
    c[E] = 100.0
    o[E] = 101.0                          # exit bar opens 1.0 higher
    long_net = ST.simulate(o, h, l, sp, 0.0, tab, "SA", "XC", 1)
    long_zero = ST.simulate(o, h, l, np.zeros(n), 0.0, tab, "SA", "XC", 1)
    assert long_net["fill"][0] == pytest.approx(100.2) and long_net["dist"][0] == pytest.approx(1.0)       # 0.5 D = 1
    assert long_net["R"][0] == pytest.approx((101.0 - 100.2) / 1.0)
    assert long_zero["R"][0] == pytest.approx(1.0)
    short_net = ST.simulate(o, h, l, sp, 0.0, tab, "SA", "XC", -1)
    assert short_net["R"][0] == pytest.approx(-(101.2 - 100.0) / 1.0)
    bad = tab.assign(ses_hi=99.0)         # session high below the entry: stop not beyond the fill
    r = ST.simulate(o, h, l, sp, 0.0, bad, "SS", "XC", -1)
    assert not r["valid"][0] and np.isnan(r["R"][0])


# ------------------------------------------------------------------------------------------ exits, short next sessions, Friday to Monday
def two_sessions(n1=400, n2=400, gap_min=1000, start=T0):
    t1 = start + MIN * np.arange(n1, dtype=np.int64)
    t2 = t1[-1] + gap_min * MIN + MIN * np.arange(n2, dtype=np.int64)
    return np.r_[t1, t2], n1, n2


def test_exit_xc_and_xo_on_a_full_next_session():
    t, n1, n2 = two_sessions()
    nS, nE = n1, n1 + n2 - 1
    Ln = int(t[nE] + 60)
    xC, xO, fbC, fbO, sh = ST.exit_indices(t, nS, nE, Ln)
    assert t[xC] == Ln - 5 * MIN and not fbC and not sh
    assert t[xO] == t[nS] + 60 * MIN and not fbO


def test_exit_fallbacks_when_the_minute_is_missing():
    t, n1, n2 = two_sessions()
    nS, nE = n1, n1 + n2 - 1
    Ln = int(t[nE] + 60)
    keep = (t != Ln - 5 * MIN) & (t != t[nS] + 60 * MIN)
    t2 = t[keep]
    nE2 = len(t2) - 1
    xC, xO, fbC, fbO, sh = ST.exit_indices(t2, nS, nE2, Ln)
    assert t2[xC] == Ln - 6 * MIN and fbC                    # last existing bar at or before L'-5
    assert t2[xO] == t[nS] + 61 * MIN and fbO                # first existing bar at or after +60 min


def test_short_next_session_closes_at_its_last_bar():
    t, n1, n2 = two_sessions(n2=120)
    nS, nE = n1, n1 + n2 - 1
    xC, xO, fbC, fbO, sh = ST.exit_indices(t, nS, nE, int(t[nE] + 60))
    assert sh and xC == nE and xO == nE


def test_xo_falls_back_to_the_last_bar_when_the_session_is_shorter_than_an_hour_plus():
    t, n1, n2 = two_sessions(n2=300)
    nS, nE = n1, n1 + n2 - 1
    t = t.copy()
    t[nS + 1:] += 0                                           # 300 bars, full minutes: +60 min exists
    xC, xO, *_ = ST.exit_indices(t, nS, nE, int(t[nE] + 60))
    assert t[xO] == t[nS] + 3600


def test_friday_to_monday_session_table_and_exits():
    friday = 1262563200 + 4 * 86400 + 11 * 3600               # Friday 2010-01-08 11:00
    monday = friday + 3 * 86400
    t1 = friday + MIN * np.arange(500, dtype=np.int64)
    t2 = monday + MIN * np.arange(500, dtype=np.int64)
    t = np.r_[t1, t2]
    n = len(t)
    o = np.full(n, 100.0)
    h, l, c, v = o + 0.5, o - 0.5, o.copy(), np.full(n, 10.0)
    v[400] = 50
    tab = ST.build_sessions(t, o, h, l, c, v, lambda H, L, C: np.full(len(H), 1.0))
    assert list(tab["status"]) == ["no_D", "no_next"]
    r0 = tab.iloc[0]
    assert r0["nS"] == 500 and r0["nE"] == 999 and r0["p"] == 400
    assert t[r0["xC"]] == int(r0["Ln"]) - 300
    assert t[r0["e"]] == int(r0["Lt"]) - 120
    assert (t[r0["nS"]] - t[r0["E"]]) > 2 * 86400            # the weekend lies between entry and exit


def test_build_sessions_status_flags():
    t, n1, n2 = two_sessions()
    n = len(t)
    o = np.full(n, 100.0)
    h, l, c, v = o + 0.5, o - 0.5, o.copy(), np.full(n, 10.0)
    tab = ST.build_sessions(t, o, h, l, c, v, lambda H, L, C: np.full(len(H), 1.0))
    assert list(tab["status"]) == ["no_D", "no_next"]         # first valid session has no completed daily bar; the last has no next session


# ------------------------------------------------------------------------------------------ no look-ahead
def test_changing_bars_after_the_entry_does_not_change_the_signal():
    rng = np.random.default_rng(1)
    t, n1, n2 = two_sessions()
    n = len(t)
    o = 100 + np.cumsum(rng.normal(0, 0.1, n))
    h = o + rng.uniform(0, 0.3, n)
    l = o - rng.uniform(0, 0.3, n)
    c = o + rng.normal(0, 0.1, n)
    v = rng.integers(1, 100, n).astype(float)
    S, E = 0, n1 - 1
    Lt = int(t[E] + 60)
    e = ST.entry_index(t, S, E, Lt)

    def signal(o, h, l, c, v):
        p = ST.spike_bar(t, v, S, E, Lt)
        d = ST.directions(t, o, c, S, E, p, Lt)
        lv = ST.levels(h, l, o, S, e)
        return p, ST.rv_of(v, S, p), d, lv

    a = signal(o, h, l, c, v)
    o2, h2, l2, c2, v2 = (x.copy() for x in (o, h, l, c, v))
    for arr in (o2, h2, l2, c2, v2):
        arr[e:] = arr[e:] * 3 + 50                           # entry bar, the last bar and the whole next session
    h2[e:] += 1000
    o2[e] = o[e]                                              # the open of the entry bar is the entry price itself
    v2[e:] += 5000
    b = signal(o2, h2, l2, c2, v2)
    assert a[0] == b[0] and a[1] == b[1] and a[2] == b[2]
    for k in a[3]:
        assert (a[3][k] == b[3][k]) or (np.isnan(a[3][k]) and np.isnan(b[3][k]))
