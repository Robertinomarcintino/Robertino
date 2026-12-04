"""s3z (indices and commodities with the daily trend): daily states TA / TB, completed-daily-bar rule, entries E0 / E1 / E2 (long and mirrored), kernel exits X5 / XT / X2
with spread on hand-made bars, trading-day exit bars, financing against the event simulator's own swap formula, random benchmark smoke, part-A guard of part 0."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_trend_numba")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_trend import libz as Z  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from sim import specs as SP  # noqa: E402

DAY, HOUR = 86400, 3600
T0 = 1262563200 + 2 * HOUR            # Monday 2010-01-04 00:00 server time


# ------------------------------------------------------------------------------------------ daily states
def test_ta_up_down_none():
    c = 100 + np.arange(120) * 1.0
    s = T.state_ta(c)
    assert (s[:59] == 0).all() and s[-1] == 1                        # EMA50 defined after 50 bars, plus the 10-bar lag
    assert T.state_ta(-c + 300)[-1] == -1
    flat = np.full(120, 100.0)
    assert (T.state_ta(flat) == 0).all()


def test_tb_break_window_and_cancel():
    c = np.full(60, 100.0)
    c[40] = 101.0                                                    # break above the highest close of the 20 bars before it
    s = T.state_tb(c)
    assert (s[:40] == 0).all() and (s[40:45] == 1).all() and s[45] == 0      # qualifies for the break bar and the next 4 bars
    c2 = c.copy()
    c2[42] = 99.0                                                    # a close below the lowest close of those 20 since the break cancels it
    s2 = T.state_tb(c2)
    assert s2[40] == 1 and s2[41] == 1 and s2[42] == -1             # and 99 is itself a break below the lowest of the 20 before it (100)
    c3 = np.full(60, 100.0)
    c3[40] = 99.0
    assert (T.state_tb(c3)[40:45] == -1).all()
    c4 = np.full(60, 100.0)
    c4[40], c4[43] = 101.0, 99.0                                     # the later opposite break wins
    s4 = T.state_tb(c4)
    assert s4[42] == 1 and s4[43] == -1 and s4[44] == -1


def test_tb_no_state_before_21_bars():
    c = np.arange(30, dtype=float)
    s = T.state_tb(c)
    assert (s[:20] == 0).all() and s[20] == 1


def test_completed_index_and_no_lookahead():
    d_time = T0 + np.arange(10) * DAY
    t = np.array([T0 + 3 * DAY, T0 + 3 * DAY + 5 * HOUR, T0 + 4 * DAY - HOUR, T0 + 4 * DAY, T0 + 100])
    k = T.completed_index(t, d_time)
    assert list(k) == [2, 2, 2, 3, -1]                             # day 3 is not complete while it is being traded; day 2 is complete at 00:00 of day 3
    # twin: changing daily bars from index 3 on cannot change any state used by chart bars before day 4
    c = 100 + np.cumsum(np.random.default_rng(0).normal(0, 1, 200))
    h, l = c + 1, c - 1
    d1 = pd.DataFrame({"time": T0 + np.arange(200) * DAY, "high": h, "low": l, "close": c})
    a = T.daily_arrays(d1)
    c2, h2, l2 = c.copy(), h.copy(), l.copy()
    c2[120:] += 50
    h2[120:] += 50
    l2[120:] += 50
    b = T.daily_arrays(pd.DataFrame({"time": d1["time"], "high": h2, "low": l2, "close": c2}))
    for key in ("D", "TA", "TB"):
        assert np.array_equal(a[key][:120], b[key][:120], equal_nan=True), key


def test_day_structure_and_exit_bars():
    # three days: 3 bars, 2 bars, 4 bars (weekend gaps do not matter: days with bars are the trading days)
    t = np.r_[T0 + np.arange(3) * HOUR, T0 + DAY + np.arange(2) * HOUR, T0 + 4 * DAY + np.arange(4) * HOUR]
    dayidx, last, first = T.day_structure(t)
    assert list(dayidx) == [0, 0, 0, 1, 1, 2, 2, 2, 2] and list(last) == [2, 4, 8] and list(first.astype(int)) == [1, 0, 0, 1, 0, 1, 0, 0, 0]
    eb = T.exit_bars(np.array([1, 3, 5]), dayidx, last, 1)
    assert list(eb) == [4, 8, -1]                                  # the day after the entry day; none after the last day
    assert list(T.exit_bars(np.array([0]), dayidx, last, 2)) == [8]


# ------------------------------------------------------------------------------------------ signals
def make_chart(n_days=4, bars=6):
    t = np.concatenate([T0 + d * DAY + np.arange(bars) * HOUR for d in range(n_days)])
    return t


def dr_const(state_val, n=10, D=2.0, hi=110.0, lo=100.0):
    return {"time": T0 + np.arange(n) * DAY, "h": np.full(n, hi), "l": np.full(n, lo), "c": np.full(n, 105.0), "D": np.full(n, D),
            "TA": np.full(n, state_val, np.int8), "TB": np.full(n, state_val, np.int8)}


def test_e0_first_bar_of_day_long_and_short_and_none():
    t = make_chart(3)
    n = len(t)
    ones = np.ones(n)
    dayidx, last, first = T.day_structure(t)
    dr = dr_const(1, n=3)
    kd = T.completed_index(t, dr["time"])
    sg = T.build_signals("TA", "E0", t, ones, ones, ones, ones, np.ones(n, bool), dr, kd, dayidx, first, np.full(n, np.nan))
    assert list(sg["start"]) == [6, 12] and list(sg["side"]) == [1, 1] and (sg["D"] == 2.0).all()      # day 0 has no completed daily bar
    sg2 = T.build_signals("TA", "E0", t, ones, ones, ones, ones, np.ones(n, bool), dr_const(-1, n=3), kd, dayidx, first, np.full(n, np.nan))
    assert list(sg2["side"]) == [-1, -1]
    sg3 = T.build_signals("TA", "E0", t, ones, ones, ones, ones, np.ones(n, bool), dr_const(0, n=3), kd, dayidx, first, np.full(n, np.nan))
    assert len(sg3["start"]) == 0
    sg4 = T.build_signals("NS", "E0", t, ones, ones, ones, ones, np.ones(n, bool), dr_const(1, n=3), kd, dayidx, first, np.full(n, np.nan), -1)
    assert list(sg4["side"]) == [-1, -1]                           # no-trend variant: always short


def test_e1_pullback_long_and_window():
    t = make_chart(3, bars=10)
    n = len(t)
    c = np.full(n, 110.0)
    h = c + 0.5
    l = c - 0.5
    ema = np.full(n, 100.0)
    # bar 14 (day 1): low touches EMA20 (100); bar 17 closes above bar 16's high -> signal at 17, entry at 18
    l[14] = 99.5
    c[17] = 111.0
    dayidx, last, first = T.day_structure(t)
    dr = dr_const(1, n=3)
    kd = T.completed_index(t, dr["time"])
    sg = T.build_signals("TA", "E1", t, c, h, l, c, np.ones(n, bool), dr, kd, dayidx, first, ema)
    assert 18 in list(sg["start"]) and (sg["side"] == 1).all()
    # the touch bar 7 steps before the trigger is outside the 6-bar window
    l2 = c - 0.5
    l2[10] = 99.5
    h2 = c + 0.5
    c2 = c.copy()
    c2[17] = 111.0
    sg2 = T.build_signals("TA", "E1", t, c2, h2, l2, c2, np.ones(n, bool), dr, kd, dayidx, first, ema)
    assert 18 not in list(sg2["start"])
    c2b = c.copy()
    c2b[16] = 111.0                                                  # within 6 bars of bar 10
    sg2b = T.build_signals("TA", "E1", t, c2b, h2, l2, c2b, np.ones(n, bool), dr, kd, dayidx, first, ema)
    assert 17 in list(sg2b["start"])


def test_e1_pullback_short_mirror():
    t = make_chart(3, bars=10)
    n = len(t)
    c = np.full(n, 90.0)
    h, l = c + 0.5, c - 0.5
    ema = np.full(n, 100.0)
    h[14] = 100.5                                                   # high touches EMA20
    c[17] = 89.0                                                    # closes below the previous bar's low (89.5)
    dayidx, last, first = T.day_structure(t)
    dr = dr_const(-1, n=3)
    kd = T.completed_index(t, dr["time"])
    sg = T.build_signals("TA", "E1", t, c, h, l, c, np.ones(n, bool), dr, kd, dayidx, first, ema)
    assert 18 in list(sg["start"]) and (sg["side"] == -1).all()


def test_e2_first_close_above_previous_high_once_per_day():
    t = make_chart(3, bars=10)
    n = len(t)
    c = np.full(n, 105.0)
    c[13], c[14] = 111.0, 112.0                                      # day 1: first close above the previous day's high (110) is bar 13, then 14 again
    c[25] = 111.0                                                    # day 2
    ones = np.ones(n)
    dayidx, last, first = T.day_structure(t)
    dr = dr_const(1, n=3)
    kd = T.completed_index(t, dr["time"])
    sg = T.build_signals("TA", "E2", t, ones, ones * 120, ones * 90, c, np.ones(n, bool), dr, kd, dayidx, first, np.full(n, np.nan))
    assert list(sg["start"]) == [14, 26]
    dr2 = dr_const(-1, n=3)
    c3 = np.full(n, 105.0)
    c3[12], c3[13] = 99.0, 98.0
    sg3 = T.build_signals("TA", "E2", t, ones, ones * 120, ones * 90, c3, np.ones(n, bool), dr2, kd, dayidx, first, np.full(n, np.nan))
    assert list(sg3["start"]) == [13] and list(sg3["side"]) == [-1]


def test_signals_do_not_use_future_bars():
    rng = np.random.default_rng(3)
    n_days, bars = 120, 6
    t = make_chart(n_days, bars)
    n = len(t)
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    h, l = c + 0.4, c - 0.4
    d = pd.DataFrame({"time": T0 + np.arange(n_days) * DAY, "high": h.reshape(n_days, bars).max(1), "low": l.reshape(n_days, bars).min(1), "close": c.reshape(n_days, bars)[:, -1]})
    dr = T.daily_arrays(d)
    m = 70 * bars + 2
    c2, h2, l2 = c.copy(), h.copy(), l.copy()
    c2[m + 1:] += 30
    h2[m + 1:] += 30
    l2[m + 1:] += 30
    d2 = pd.DataFrame({"time": d["time"], "high": h2.reshape(n_days, bars).max(1), "low": l2.reshape(n_days, bars).min(1), "close": c2.reshape(n_days, bars)[:, -1]})
    dr2 = T.daily_arrays(d2)
    dayidx, last, first = T.day_structure(t)
    kd = T.completed_index(t, dr["time"])
    e20 = Z.ema20_of(c)
    e20b = Z.ema20_of(c2)
    for st in ("TA", "TB"):
        for en in T.ENTRIES:
            a = T.build_signals(st, en, t, c, h, l, c, np.ones(n, bool), dr, kd, dayidx, first, e20)
            b = T.build_signals(st, en, t, c2, h2, l2, c2, np.ones(n, bool), dr2, kd, dayidx, first, e20b)
            ia, ib = a["start"] <= m, b["start"] <= m             # entry bar index <= m uses the signal bar <= m - 1 (E1 / E2) or the bar itself (E0)
            ia &= a["start"] <= m
            ib &= b["start"] <= m
            assert np.array_equal(a["start"][ia], b["start"][ib]) and np.array_equal(a["side"][ia], b["side"][ib]), (st, en)


# ------------------------------------------------------------------------------------------ kernel
def bars(n, price=100.0, rng_=0.2):
    o = np.full(n, price)
    return o.copy(), o + rng_, o - rng_, o.copy(), np.zeros(n), np.ones(n, bool)


def run1(o, h, l, c, sp, ok, j, side, D, sd, ex, dayidx_last):
    dayidx, last = dayidx_last
    sg = {"start": np.array([j]), "side": np.array([side]), "D": np.array([D])}
    kend = T.exit_bars(sg["start"], dayidx, last, T.EXIT_DAYS[ex])
    return T.run_z(o, h, l, c, sp, ok, sg, sd, T.EXIT_MODE[ex], kend)


def one_day_bars(n_days, per=4):
    t = np.concatenate([T0 + d * DAY + np.arange(per) * HOUR for d in range(n_days)])
    return T.day_structure(t)[:2], len(t)


def test_kernel_long_stop_and_spread():
    (dayidx, last), n = one_day_bars(8)
    o, h, l, c, sp, ok = bars(n)
    sp[:] = 0.1
    l[2] = 97.0                                                       # stop = fill - 1 D = 100.1 - 2 = 98.1 hit in bar 2
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, 1, 2.0, 1.0, "X5", (dayidx, last))
    assert st[0] == 0 and ie[0] == 1 and ix[0] == 2 and fill[0] == pytest.approx(100.1) and xpx[0] == pytest.approx(98.1) and rs[0] == T.R_STOP and dist[0] == 2.0


def test_kernel_gap_through_stop():
    (dayidx, last), n = one_day_bars(8)
    o, h, l, c, sp, ok = bars(n)
    o[3], h[3], l[3], c[3] = 95.0, 95.2, 94.8, 95.0
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, 1, 2.0, 1.0, "X5", (dayidx, last))
    assert ix[0] == 3 and xpx[0] == 95.0 and rs[0] == T.R_GAP


def test_kernel_x5_time_exit_close_of_fifth_day_and_short_spread():
    (dayidx, last), n = one_day_bars(8)
    o, h, l, c, sp, ok = bars(n)
    sp[:] = 0.1
    # long entered on day 0 (bar 1): exit = last bar of day 5 (bar 23), at its close
    c[23] = 103.0
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, 1, 5.0, 2.0, "X5", (dayidx, last))
    assert ix[0] == 23 and xpx[0] == 103.0 and rs[0] == T.R_TIME
    # short: fill at the open (bid), exit at close + spread
    st, ie, ix, fill, dist, xpx, rs = run1(o, h + 0.0, l, c, sp, ok, 1, -1, 5.0, 2.0, "X5", (dayidx, last))
    assert fill[0] == 100.0 and xpx[0] == pytest.approx(103.1) and ix[0] == 23
    # short stop: ask high = h + sp >= stop
    h2 = h.copy()
    h2[5] = 109.95
    st, ie, ix, fill, dist, xpx, rs = run1(o, h2, l, c, sp, ok, 1, -1, 5.0, 1.0, "X5", (dayidx, last))
    assert ix[0] == 5 and xpx[0] == pytest.approx(105.0) and rs[0] == T.R_STOP
    h3 = h.copy()
    h3[5] = 104.8                                                   # 104.8 + 0.1 < 105
    st, ie, ix, fill, dist, xpx, rs = run1(o, h3, l, c, sp, ok, 1, -1, 5.0, 1.0, "X5", (dayidx, last))
    assert ix[0] == 23


def test_kernel_incomplete_and_blocked():
    (dayidx, last), n = one_day_bars(4)
    o, h, l, c, sp, ok = bars(n)
    st = run1(o, h, l, c, sp, ok, 1, 1, 2.0, 1.0, "X5", (dayidx, last))[0]
    assert st[0] != 0                                               # the fifth day after the entry day does not exist
    (dayidx, last), n = one_day_bars(12)
    o, h, l, c, sp, ok = bars(n)
    sg = {"start": np.array([1, 2, 24]), "side": np.array([1, 1, 1]), "D": np.full(3, 2.0)}
    kend = T.exit_bars(sg["start"], dayidx, last, 5)
    r = T.run_z(o, h, l, c, sp, ok, sg, 1.0, 0, kend)
    assert r[0][0] == 0 and r[0][1] != 0 and r[0][2] == 0 and r[1][2] == 24      # second blocked while the first is open
    ok2 = ok.copy()
    ok2[1] = False
    assert T.run_z(o, h, l, c, sp, ok2, {"start": np.array([1]), "side": np.array([1]), "D": np.array([2.0])}, 1.0, 0, kend[:1])[0][0] != 0


def test_kernel_trail_ratchets_and_exits():
    (dayidx, last), n = one_day_bars(30)
    o, h, l, c, sp, ok = bars(n, 100.0, 0.1)
    # price climbs 1 per bar from bar 1 to bar 20 (close), D = 2: trail = highest close - 6; then drops
    for k in range(1, 21):
        c[k] = 100.0 + k
        o[k] = c[k - 1] if k > 1 else 100.0
        h[k] = c[k] + 0.1
        l[k] = o[k] - 0.1
    o[21], h[21], l[21], c[21] = 120.0, 120.1, 112.0, 113.0         # trail after bar 20 = 120 - 6 = 114: hit in bar 21 at 114
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, 1, 2.0, 2.0, "XT", (dayidx, last))
    assert ix[0] == 21 and xpx[0] == pytest.approx(114.0) and rs[0] == T.R_TRAIL
    # the trail never goes down: after a dip in the close the stop stays
    c2 = c.copy()
    c2[10] = 105.0
    h2, l2 = h.copy(), l.copy()
    st, ie, ix, fill, dist, xpx, rs = run1(o, h2, l2, c2, sp, ok, 1, 1, 2.0, 2.0, "XT", (dayidx, last))
    assert xpx[0] == pytest.approx(114.0)
    # the initial stop stays beside the trail: early drop hits the initial stop
    o3, h3, l3, c3, sp3, ok3 = bars(n, 100.0, 0.1)
    l3[2] = 95.0
    st, ie, ix, fill, dist, xpx, rs = run1(o3, h3, l3, c3, sp3, ok3, 1, 1, 2.0, 2.0, "XT", (dayidx, last))
    assert ix[0] == 2 and xpx[0] == pytest.approx(96.0) and rs[0] == T.R_STOP


def test_kernel_trail_short_and_20_day_limit():
    (dayidx, last), n = one_day_bars(30)
    o, h, l, c, sp, ok = bars(n, 100.0, 0.1)
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, -1, 2.0, 2.0, "XT", (dayidx, last))
    assert ix[0] == 21 * 4 - 1 and rs[0] == T.R_TIME               # 20th trading day after day 0 = day 20, last bar
    for k in range(1, 12):                                          # short: price falls 1 per bar; trail = lowest close + 6
        c[k] = 100.0 - k
        o[k] = c[k - 1] if k > 1 else 100.0
        h[k] = o[k] + 0.1
        l[k] = c[k] - 0.1
    o[12], h[12], l[12], c[12] = 89.0, 95.5, 88.9, 94.0             # lowest close 89 -> trail 95: ask high 95.5 + 0 >= 95 -> exit at 95
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, -1, 2.0, 2.0, "XT", (dayidx, last))
    assert ix[0] == 12 and xpx[0] == pytest.approx(95.0) and rs[0] == T.R_TRAIL


def test_kernel_x2_target_and_stop_first():
    (dayidx, last), n = one_day_bars(8)
    o, h, l, c, sp, ok = bars(n)
    h[3] = 104.5                                                    # fill 100, dist 2, target 104: hit in bar 3
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, 1, 2.0, 1.0, "X2", (dayidx, last))
    assert ix[0] == 3 and xpx[0] == pytest.approx(104.0) and rs[0] == T.R_TARGET
    l[3] = 97.0                                                     # the same bar reaches the stop (98) first: stop before target
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, 1, 2.0, 1.0, "X2", (dayidx, last))
    assert ix[0] == 3 and xpx[0] == pytest.approx(98.0) and rs[0] == T.R_STOP
    o, h, l, c, sp, ok = bars(n)
    l[3] = 95.5                                                     # short: target 96
    st, ie, ix, fill, dist, xpx, rs = run1(o, h, l, c, sp, ok, 1, -1, 2.0, 1.0, "X2", (dayidx, last))
    assert xpx[0] == pytest.approx(96.0) and rs[0] == T.R_TARGET


def test_kernel_matches_naive_loop_on_random_walk():
    rng = np.random.default_rng(11)
    (dayidx, last), n = one_day_bars(200, per=6)
    c = 100 + np.cumsum(rng.normal(0, 0.4, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.05, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.2, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.2, n))
    sp = np.full(n, 0.05)
    ok = np.ones(n, bool)
    starts = np.arange(1, n - 200, 7)
    for ex, side, sd in (("X5", 1, 1.0), ("XT", -1, 2.0), ("X2", 1, 2.0), ("X2", -1, 1.0)):
        sg = {"start": starts, "side": np.full(len(starts), side), "D": np.full(len(starts), 1.5)}
        kend = T.exit_bars(starts, dayidx, last, T.EXIT_DAYS[ex])
        st, ie, ix, fill, dist, xpx, rs = T.run_z(o, h, l, c, sp, ok, sg, sd, T.EXIT_MODE[ex], kend)
        free = -1
        for s, j in enumerate(starts):
            if j <= free or kend[s] < j:
                assert st[s] != 0
                continue
            assert st[s] == 0
            res = naive(o, h, l, c, sp, j, side, 1.5, sd, ex, kend[s])
            assert (ix[s], rs[s]) == (res[0], res[2]) and xpx[s] == pytest.approx(res[1])
            free = res[0]


def naive(o, h, l, c, sp, j, d, D, sd, ex, kend):
    fill = o[j] + sp[j] if d > 0 else o[j]
    dist = sd * D
    stop = fill - d * dist
    tgt = fill + d * 2 * dist if ex == "X2" else None
    hc = None
    for k in range(j, kend + 1):
        ask_o, ask_h, ask_l = o[k] + sp[k], h[k] + sp[k], l[k] + sp[k]
        if d > 0:
            if o[k] <= stop:
                return k, o[k], 2
            if l[k] <= stop:
                return k, stop, 5 if stop > fill - dist + 1e-12 else 1
            if tgt is not None and h[k] >= tgt:
                return k, tgt, 3
        else:
            if ask_o >= stop:
                return k, ask_o, 2
            if ask_h >= stop:
                return k, stop, 5 if stop < fill + dist - 1e-12 else 1
            if tgt is not None and ask_l <= tgt:
                return k, tgt, 3
        if k == kend:
            return k, (c[k] if d > 0 else c[k] + sp[k]), 4
        if ex == "XT":
            hc = c[j] if hc is None else hc
            if d > 0:
                hc = max(hc, c[k])
                stop = max(stop, hc - 3 * D)
            else:
                hc = min(hc, c[k])
                stop = min(stop, hc + 3 * D)


# ------------------------------------------------------------------------------------------ financing
def test_cum_w_matches_brute_force():
    ratios = [0, 1, 1, 3, 1, 1, 0]
    for x in (0, 1, 6, 7, 8, 100, 1000):
        tot = sum(ratios[((d - 1) + 4) % 7] for d in range(1, x + 1))
        assert T.cum_w(np.array([x]), ratios)[0] == pytest.approx(tot)


def event_sim_swap_price(spec, side, t_entry, t_exit, fill, closes_at):
    """Money of the event simulator's accrue loop for 1 lot of contract size 1, converted back to price units (positive = paid)."""
    nm = (t_entry // 86400 + 1) * 86400
    tot = 0.0
    while nm <= t_exit:
        ratio = spec.swap_ratios[((nm // 86400 - 1) + 4) % 7]
        if ratio:
            tot += SP.swap_amount(spec, side, 1.0, ratio, closes_at(nm), fill, 1.0)
        nm += 86400
    return -tot


@pytest.mark.parametrize("mode,rate_l,rate_s", [(1, -69.55, 20.0), (5, -3.5, 1.2), (6, -2.0, 0.5), (0, 0.0, 0.0)])
def test_financing_table_matches_event_simulator(mode, rate_l, rate_s):
    ratios = (0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0)
    spec = SimpleNamespace(name="X", swap_mode=mode, swap_long=rate_l, swap_short=rate_s, point=0.01, contract_size=1.0, swap_ratios=ratios)
    if mode == 1:
        # mode 1 is not supported by swap_amount's 'px' branch: it uses point and contract size only
        pass
    rng = np.random.default_rng(5)
    n_days = 40
    t = np.concatenate([T0 + d * DAY + np.arange(24) * HOUR for d in range(n_days)])           # 7 days a week so every midnight has a bar before it
    c = 100 + np.cumsum(rng.normal(0, 0.5, len(t)))
    M, W, CP = T.bar_cumulatives(t, c, ratios)
    fspec = {"swap_mode": mode, "swap_long": rate_l, "swap_short": rate_s, "point": 0.01, "f_long": np.nan, "f_short": np.nan}
    pairs = [(3, 30), (5, 400), (47, 48), (20, 700), (100, 101)]
    for side in (1, -1):
        ie = np.array([p[0] for p in pairs])
        ix = np.array([p[1] for p in pairs])
        fill = c[ie]
        got = T.financing_price(np.full(len(ie), side), ie, ix, fill, M, W, CP, fspec)
        for q, (a, b) in enumerate(pairs):
            price_of_day = lambda nm: c[np.searchsorted(t, nm, side="left") - 1]          # close of the last bar before the midnight    # noqa: E731
            exp = event_sim_swap_price(spec, side, t[a], t[b], c[a], price_of_day)
            assert got["tab"][q] == pytest.approx(exp, abs=1e-9), (mode, side, a, b)
            assert got["nights"][q] == (t[b] // 86400 - t[a] // 86400)


def test_financing_pct_uses_price_of_the_day_and_night_fraction():
    ratios = (0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0)
    t = np.concatenate([T0 + d * DAY + np.arange(24) * HOUR for d in range(20)])
    c = np.linspace(100, 200, len(t))
    M, W, CP = T.bar_cumulatives(t, c, ratios)
    ie, ix = np.array([0]), np.array([24 * 7])                       # one week: 7 nights, ratios sum to 7
    fs = {"swap_mode": 1, "swap_long": -10.0, "swap_short": 5.0, "point": 0.01, "f_long": 0.0001, "f_short": -0.00005}
    r = T.financing_price(np.array([1]), ie, ix, c[ie], M, W, CP, fs)
    # price of each night = close of the last bar before midnight; cumulative over the 7 midnights with their ratios
    exp = 0.0
    for d in range(1, 8):
        m = (T0 // DAY + d) * DAY                                   # T0 is 02:00 of its day: the midnights after it
        k = np.searchsorted(t, m, side="left") - 1
        exp += ratios[((m // DAY - 1) + 4) % 7] * c[k]
    assert r["pct"][0] == pytest.approx(0.0001 * exp)
    assert r["nights"][0] == 7 and r["wn"][0] == pytest.approx(7.0)
    assert r["tab"][0] == pytest.approx(10.0 * 0.01 * 7.0)


def test_finance_spec_reads_swap_table():
    spec = Z.finance_spec("XAUUSD")
    assert spec is not None and spec["swap_mode"] in (0, 1, 5, 6) and len(spec["ratios"]) == 7 and np.isfinite(spec["f_long"])
    assert Z.finance_spec("NOT_A_SYMBOL") is None


# ------------------------------------------------------------------------------------------ benchmark, loader
def test_random_benchmark_runs_and_is_reproducible():
    rng = np.random.default_rng(2)
    n_days = 400
    t = np.concatenate([T0 + d * DAY + np.arange(6) * HOUR for d in range(n_days)])
    n = len(t)
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + 0.2, np.minimum(o, c) - 0.2
    dayidx, last, first = T.day_structure(t)
    u = {"t": t, "o": o, "h": h, "l": l, "c": c, "sp": np.full(n, 0.02), "ok": np.ones(n, bool), "Dbar": np.full(n, 1.0), "dayidx": dayidx, "last_of_day": last, "comm": 0.0}
    real = [{"nlA": 60, "nsA": 40, "nlB": 30, "nsB": 20}]
    a = Z.run_benchmark_z([u], real, int(t[n // 2]), 1.0, 0, 5, 30, (1, 2))
    b = Z.run_benchmark_z([u], real, int(t[n // 2]), 1.0, 0, 5, 30, (1, 2))
    assert np.array_equal(a["mean_A"], b["mean_A"], equal_nan=True) and np.isfinite(a["mean_A"]).all()
    assert (a["n_A"] > 0).all() and (a["n_A"] <= 100).all() and (a["n_B"] <= 50).all()
    assert abs(np.nanmean(a["mean_A"])) < 0.5


def test_loader_assertion_and_lists():
    fr = pd.DataFrame({"a": [1]})
    fr.attrs["price_rule"] = {"rules_version": "loader rules v5: D-034"}
    Z.assert_loader_v5(fr, "x")
    fr.attrs["price_rule"] = {"rules_version": "loader rules v4"}
    with pytest.raises(AssertionError):
        Z.assert_loader_v5(fr, "x")
    here = Path(__file__).resolve().parents[1] / "p3_trend"
    for tf in ("H1", "H4"):
        lines = (here / ("cm_group_%s.txt" % tf)).read_text().splitlines()
        assert len(lines) >= 5 and all(len(x.split("\t")) == 4 for x in lines)


def test_definitions_count():
    assert len(T.definitions()) == 36 and len(set(T.definitions())) == 36 and len(T.notrend_definitions()) == 36
    ids = {T.variant_id(d, "H1", "long", "index") for d in T.definitions()}
    assert len(ids) == 36 and all(i.startswith("TRZ-") for i in ids)
