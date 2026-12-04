# -*- coding: utf-8 -*-
"""s3ac: segments in UTC, instances, entry / exit at bar opens, LATE over the break and the weekend, no look-ahead in D and in the trend state, kernel stops. Synthetic bars only."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_segments import analysis as AN  # noqa: E402
from research.p3_segments import segments as SG  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

H = 3600


def srv(y, mo, d, h, m=0):
    """server-clock timestamp (epoch of the server clock)."""
    return int(dt.datetime(y, mo, d, h, m, tzinfo=dt.timezone.utc).timestamp())


def lab(t):
    return list(SG.seg_labels(np.array([t], np.int64)))[0]


# ------------------------------------------------------------------------------------------ UTC segments across summer time
def test_segment_boundaries_in_utc_across_the_spring_and_autumn_changes():
    # winter, server = UTC+2: 07:00 UTC = 09:00 server
    assert lab(srv(2021, 1, 13, 8)) == 0 and lab(srv(2021, 1, 13, 9)) == 1
    assert lab(srv(2021, 1, 13, 14)) == 1 and lab(srv(2021, 1, 13, 15)) == 2          # 13:00 UTC = 15:00 server
    assert lab(srv(2021, 1, 13, 21)) == 2 and lab(srv(2021, 1, 13, 22)) == 3          # 20:00 UTC = 22:00 server
    assert lab(srv(2021, 1, 13, 1)) == 3 and lab(srv(2021, 1, 13, 2)) == 0            # 00:00 UTC = 02:00 server
    # summer, server = UTC+3: 07:00 UTC = 10:00 server
    assert lab(srv(2021, 7, 14, 9)) == 0 and lab(srv(2021, 7, 14, 10)) == 1
    assert lab(srv(2021, 7, 14, 15)) == 1 and lab(srv(2021, 7, 14, 16)) == 2
    assert lab(srv(2021, 7, 14, 22)) == 2 and lab(srv(2021, 7, 14, 23)) == 3
    assert lab(srv(2021, 7, 14, 2)) == 3 and lab(srv(2021, 7, 14, 3)) == 0
    # spring change 2021-03-14 (US): Friday 2021-03-12 still +2, Monday 2021-03-15 +3
    assert lab(srv(2021, 3, 12, 9)) == 1 and lab(srv(2021, 3, 15, 9)) == 0 and lab(srv(2021, 3, 15, 10)) == 1
    # autumn change 2021-11-07: Friday 2021-11-05 +3, Monday 2021-11-08 +2
    assert lab(srv(2021, 11, 5, 9)) == 0 and lab(srv(2021, 11, 5, 10)) == 1 and lab(srv(2021, 11, 8, 9)) == 1 and lab(srv(2021, 11, 8, 8)) == 0
    # before 2007 the rule differs (first Sunday of April): 2005-03-30 still winter time
    assert lab(srv(2005, 3, 30, 9)) == 1 and lab(srv(2005, 4, 6, 9)) == 0


# ------------------------------------------------------------------------------------------ instances, entry and exit bars
def day_bars(y, mo, d, hours_utc, off=2):
    return [srv(y, mo, d, h) + off * H for h in hours_utc]


def test_instances_enter_at_first_bar_and_leave_at_next_segments_first_bar():
    t = np.array(sum([day_bars(2021, 1, d, range(24)) for d in (11, 12, 13)], []), np.int64)      # Mon, Tue, Wed full 24 h, winter
    ins = SG.instances(t)
    assert list(ins["nbars"][:4]) == [7, 6, 7, 4]                                    # ASIA 00-06, EUROPE 07-12, US 13-19, LATE 20-23
    assert list(ins["start"][:4]) == [0, 7, 13, 20]
    assert list(ins["xbar"][:4]) == [7, 13, 20, 24]                                  # each exits at the next instance's first bar
    assert ins["xbar"][-1] == -1                                                     # last instance has no exit: not tradable
    # UTC times of the first bars
    utc = t - 2 * H
    assert [int(utc[s] % 86400 // H) for s in ins["start"][:4]] == [0, 7, 13, 20]


def prices(n, base=100.0):
    o = base + np.arange(n, dtype=float)
    return o, o + 0.5, o - 0.5, o + 0.2


def test_kernel_fill_at_open_plus_spread_and_exit_at_open_of_next_segment():
    n = 30
    o, h, l, c = prices(n)
    sp = np.full(n, 0.1)
    ok = np.ones(n, bool)
    st, ie, ix, fill, dist, xpx, rs = SG.run_seg(o, h, l, c, sp, ok, [7], [13], [1], [2.0], 1.0)
    assert st[0] == 0 and ie[0] == 7 and ix[0] == 13 and rs[0] == SG.R_TIME
    assert fill[0] == pytest.approx(o[7] + 0.1) and xpx[0] == pytest.approx(o[13]) and dist[0] == pytest.approx(2.0)      # long: ask in, bid out
    st, ie, ix, fill, dist, xpx, rs = SG.run_seg(o, h, l, c, sp, ok, [7], [13], [-1], [20.0], 1.0)
    assert fill[0] == pytest.approx(o[7]) and xpx[0] == pytest.approx(o[13] + 0.1)                                          # short: bid in, ask out


def test_kernel_stop_gap_and_blocked_and_spread_skip():
    n = 20
    o = np.full(n, 100.0)
    h, l, c = o + 0.3, o - 0.3, o.copy()
    sp = np.full(n, 0.0)
    ok = np.ones(n, bool)
    l2 = l.copy()
    l2[5] = 98.9                                                                        # stop at 100 - 1 = 99 (D = 1) is hit inside bar 5
    st, ie, ix, fill, dist, xpx, rs = SG.run_seg(o, h, l2, c, sp, ok, [3], [10], [1], [1.0], 1.0)
    assert ix[0] == 5 and rs[0] == SG.R_STOP and xpx[0] == pytest.approx(99.0)
    o2 = o.copy()
    o2[6] = 97.0                                                                         # gap through the stop at the open of bar 6
    st, ie, ix, fill, dist, xpx, rs = SG.run_seg(o2, h, l, c, sp, ok, [3], [10], [1], [1.0], 1.0)
    assert ix[0] == 6 and rs[0] == SG.R_GAP and xpx[0] == pytest.approx(97.0)
    h2 = h.copy()
    h2[4] = 101.2                                                                        # short stop on the ask
    st, ie, ix, fill, dist, xpx, rs = SG.run_seg(o, h2, l, c, sp, ok, [3], [10], [-1], [1.0], 1.0)
    assert ix[0] == 4 and rs[0] == SG.R_STOP and xpx[0] == pytest.approx(101.0)
    ok2 = ok.copy()
    ok2[3] = False
    st = SG.run_seg(o, h, l, c, sp, ok2, [3], [10], [1], [1.0], 1.0)[0]
    assert st[0] != 0                                                                    # spread test fails: not traded
    # consecutive segments: the next entry sits at the exit bar of the first and is not blocked
    st, ie, ix, *_ = SG.run_seg(o, h, l, c, sp, ok, [3, 10], [10, 15], [1, 1], [1.0, 1.0], 1.0)
    assert list(st) == [0, 0] and ix[0] == 10 and ie[1] == 10


# ------------------------------------------------------------------------------------------ LATE over the daily break and the weekend
def test_late_runs_over_the_daily_break_and_the_weekend():
    # Thursday: full day to 23 UTC; Friday: ASIA, EUROPE, US, LATE 20-22 (market closes after 22:00 UTC); Sunday evening 22-23 UTC (LATE label); Monday from 00:00 UTC
    thu = day_bars(2021, 1, 14, range(24))
    fri = day_bars(2021, 1, 15, list(range(0, 23)))
    sun = day_bars(2021, 1, 17, [22, 23])
    mon = day_bars(2021, 1, 18, range(0, 24))
    t = np.array(thu + fri + sun + mon, np.int64)
    ins = SG.instances(t)
    late = np.nonzero(ins["label"] == 3)[0]
    fri_late = [k for k in late if (t[ins["start"][k]] - 2 * H) // 86400 == (srv(2021, 1, 15, 0) // 86400)][0]
    s, x = ins["start"][fri_late], ins["xbar"][fri_late]
    assert (t[s] - 2 * H) % 86400 == 20 * H                                                       # enters at 20:00 UTC Friday
    assert t[x] - 2 * H == srv(2021, 1, 18, 0)                                                    # leaves at Monday 00:00 UTC: through the weekend, the Sunday-evening bars belong to it
    assert ins["nbars"][fri_late] == 3 + 2
    assert len([k for k in late if (t[ins["start"][k]] - 2 * H) // 86400 == srv(2021, 1, 17, 0) // 86400]) == 0     # no separate Sunday instance
    # an index that has no ASIA bars: LATE ends at the next day's first bar (EUROPE)
    t2 = np.array(day_bars(2021, 1, 12, range(7, 22)) + day_bars(2021, 1, 13, range(7, 22)), np.int64)
    ins2 = SG.instances(t2)
    late2 = np.nonzero(ins2["label"] == 3)[0][0]
    assert t2[ins2["xbar"][late2]] - 2 * H == srv(2021, 1, 13, 7)
    # a LATE bar on two consecutive dates with nothing in between are two instances, not one
    t3 = np.array(day_bars(2021, 1, 12, [21, 22]) + day_bars(2021, 1, 13, [21, 22]), np.int64)
    assert len(SG.instances(t3)["start"]) == 2


def test_skip_when_fewer_than_half_the_usual_bars():
    days = [day_bars(2021, 1, d, range(24)) for d in (11, 12, 13, 14)]
    days[2] = day_bars(2021, 1, 13, [7, 8, 20, 21, 22, 23])                         # Wednesday: EUROPE has 2 of the usual 6 bars, US none
    t = np.array(sum(days, []), np.int64)
    ins = SG.instances(t)
    eu = np.nonzero(ins["label"] == 1)[0]
    assert [bool(ins["short"][k]) for k in eu] == [False, False, True, False]
    assert len(SG.eligible(ins, "EUROPE")) == 3


# ------------------------------------------------------------------------------------------ no look-ahead in D and the trend state
def synth_daily(n=300, seed=3):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0.05, 1.0, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.5, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.5, n))
    t0 = srv(2020, 1, 1, 0)
    return pd.DataFrame({"time": t0 + np.arange(n) * 86400, "open": o, "high": h, "low": l, "close": c})


def test_D_and_trend_state_use_only_completed_daily_bars():
    d1 = synth_daily()
    t_chart = np.array([d1["time"][200] + 5 * H, d1["time"][200] + 23 * H, d1["time"][201] + 0 * H], np.int64)       # inside day 200 (twice) and at the open of day 201
    dr = T.daily_arrays(d1)
    kd = T.completed_index(t_chart, dr["time"])
    assert list(kd) == [199, 199, 200]                                                  # a bar sees the daily bars that ended at or before its open
    D, ta = SG.entry_daily(t_chart, dr, kd)
    # change the daily bar of the current day (in progress) and every later one: nothing known at those chart bars moves
    d2 = d1.copy()
    d2.loc[200:, ["open", "high", "low", "close"]] *= 1.5
    dr2 = T.daily_arrays(d2)
    D2, ta2 = SG.entry_daily(t_chart, dr2, T.completed_index(t_chart, dr2["time"]))
    assert D[0] == D2[0] and D[1] == D2[1] and ta[0] == ta2[0] and ta[1] == ta2[1]
    assert D[2] != D2[2]                                                                # the third bar opens after day 200 completed: day 200 is known to it
    # D equals ATR(14) of the first 200 daily bars
    assert D[0] == pytest.approx(T.atr14(d1["high"].to_numpy()[:200], d1["low"].to_numpy()[:200], d1["close"].to_numpy()[:200])[199])
    # state equals the s3z state of the completed bars (re-defined nowhere): TA from the 200 bars
    assert ta[0] == T.state_ta(d1["close"].to_numpy()[:200])[199]


# ------------------------------------------------------------------------------------------ part 1 pieces
def test_hold_returns_cost_and_selection_on_synthetic_instances():
    o = np.array([100.0, 101.0, 103.0, 102.0])
    sp = np.array([0.2, 0.2, 0.4, 0.4])
    r = SG.hold_returns(o, sp, 0.1, np.array([0, 2]), np.array([1, 3]), np.array([2.0, 2.0]))
    assert r["ret_d"].tolist() == pytest.approx([0.5, -0.5])
    assert r["cost_long_d"].tolist() == pytest.approx([0.15, 0.25]) and r["cost_short_d"].tolist() == pytest.approx([0.15, 0.25])
    rng = np.random.default_rng(1)
    n = 800
    t = srv(2017, 1, 2, 0) + np.arange(n) * 86400
    ret = rng.normal(0.06, 0.2, n)
    fr = pd.DataFrame({"symbol": "X", "segment": "ASIA", "t_entry": t, "ret_d": ret, "ret_pct": ret, "cost_long_d": 0.01, "cost_short_d": 0.01, "year": pd.to_datetime(t, unit="s").year})
    c = AN.cells_table(fr, {"X": "index"}).iloc[0]
    assert c["carried_long"] and not c["carried_short"]
    fr["ret_d"] = rng.normal(0.0, 0.2, n)
    assert not AN.cells_table(fr, {"X": "index"}).iloc[0]["carried_long"]
