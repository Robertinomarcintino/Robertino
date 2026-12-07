"""s3bb (definition: research/p3_settle/readings_3bb.txt): tests on hand-made bars. Every bar below is a TEST FIXTURE built by hand in the test (flat prices with a few changed bars),
never market data and never written into any data folder. Real bars are read in exactly one test, and only the discovery bars (before 2022-01-01).
Common fixture: sessions whose first bar opens at 11:45 (minute 705), 525 bars (11:45 .. 20:29); bar index within a session = minute of the day - 705. Early window = bars 419 .. 429
(18:44 .. 18:54). The time-exit bar of an early next session is its bar 418 (18:43). Flat bars: o = c = 100, h = 100.5, l = 99.5, tick volume 10 (median of the 60 bars before any bar = 10),
spread 0.1. A bullish P: o 100, c 101: buy fill = 101 + 0.1 = 101.1, 1 R = 0.022 x 101.1 = 2.2242. A bearish P: o 100, c 99: sell fill 99.0, 1 R = 2.178.
Financing (fixture swap table, mode 1): long pays -(-10) x 0.1 = 1.0 per night, short -(2) x 0.1 = -0.2 (earned) per night; weights 1 for every weekday."""
import datetime as dt
import gzip
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_settle_numba_bb")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl, m1loader, runlog  # noqa: E402
from research.p3_settle import ba_lib as BL  # noqa: E402
from research.p3_settle import bb_lib as BB  # noqa: E402
from research.p3_settle import run_bb as RB  # noqa: E402
from research.p3_settle import verify_independent_bb as VI  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

DAY0 = 1546300800 + 62 * 86400            # 2019-03-04 00:00 (a Monday), period 1
FS = {"swap_mode": 1, "swap_long": -10.0, "swap_short": 2.0, "point": 0.1, "ratios": [1.0] * 7, "f_long": 0.0, "f_short": 0.0}
P_IDX = 424                                # 18:49


def hm(h, m):
    return h * 60 + m


class Sc:
    """fixture sessions: firsts = minute of the first bar, ns = bars, starts = absolute epoch of the session's midnight."""

    def __init__(self, firsts=(705, 705), ns=(525, 525), days=(0, 1), day0=DAY0, base=100.0, sp=0.1, vol=10.0):
        ts, self.starts, pos = [], [], 0
        for f, n, dd in zip(firsts, ns, days):
            self.starts.append(pos)
            ts.append(day0 + dd * 86400 + (f + np.arange(n)) * 60)
            pos += n
        self.first = list(firsts)
        self.t = np.concatenate(ts).astype(np.int64)
        N = len(self.t)
        self.o, self.c = np.full(N, base), np.full(N, base)
        self.h, self.l = np.full(N, base + 0.5), np.full(N, base - 0.5)
        self.v, self.sp = np.full(N, vol), np.full(N, sp)

    def ix(self, minute, sess=0):
        return self.starts[sess] + minute - self.first[sess]

    def bar(self, i, o=None, h=None, l=None, c=None, v=None, sp=None):
        for arr, val in ((self.o, o), (self.h, h), (self.l, l), (self.c, c), (self.v, v), (self.sp, sp)):
            if val is not None:
                arr[i] = val
        return i

    def flat_from(self, i0, price):
        sl = slice(i0, None)
        self.o[sl] = self.c[sl] = price
        self.h[sl], self.l[sl] = price + 0.5, price - 0.5

    def spike(self, idx=P_IDX, vol=20.0, up=True, post=None, sess=0):
        """P at bar `idx` of session `sess` (bullish: o 100 c 101; bearish: o 100 c 99); everything after P (also the later sessions) flat at `post` (default close of P)."""
        p = self.starts[sess] + idx
        c = 101.0 if up else 99.0
        self.bar(p, o=100.0, c=c, h=max(100.5, c + 0.5), l=min(99.5, c - 0.5), v=vol)
        self.flat_from(p + 1, c if post is None else post)
        return p

    def data(self, comm=0.0, fs=FS, D=2.0):
        M, W, CP = T.bar_cumulatives(self.t, self.c, [1.0] * 7)
        nsess = len(m1loader.sessions(self.t)[1])
        return BL.BaData(t=self.t.copy(), o=self.o.copy(), h=self.h.copy(), l=self.l.copy(), c=self.c.copy(), v=self.v.copy(), sp=self.sp.copy(), comm=comm, fs=fs, M=M, W=W, CP=CP,
                         D_q=np.full(nsess, D))


def run(d, g=2, ex="E0", mult=1, cost="net", sides=None):
    st = BB.build_sessions_bb(d, g)
    sx = BB.build_structure_bb(d)
    return BB.simulate(d, st, sx, BB.Defn(g, ex), mult, sides, cost)


def one(f):
    assert len(f) == 1, len(f)
    return f.iloc[0]


def appr(x):
    return pytest.approx(x, abs=1e-9)


FILL_B = 101.0 + 0.1


def buy():
    sc = Sc()
    return sc, sc.spike()


def sell(sp=0.1):
    sc = Sc(sp=sp)
    return sc, sc.spike(up=False)


# ------------------------------------------------------------------------------------------ list, periods, counts
def test_list_is_stable_16_counted_and_16_mirrors_and_periods_by_date_of_p():
    a, b = BB.make_list(), BB.make_list()
    assert BB.list_bytes(a) == BB.list_bytes(b) and len(a["units"]) == 32 == a["n_units"]
    assert [u["counted"] for u in a["units"]] == [True] * 16 + [False] * 16
    ids = [u["variant_id"] for u in a["units"]]
    assert len(set(ids)) == 32 and ids[0] == "SBB-G2-E0-M1-cocoa" and ids[15] == "SBB-G4-X50-M1-cocoa" and ids[16] == "SBBM-G2-E0-M1-cocoa"
    assert BB.period_of([1640995199, 1640995200, 1669852799, 1669852800]).tolist() == [1, 2, 2, 3]
    assert VI.period_of(1640995199) == 1 and VI.period_of(1640995200) == 2 and VI.period_of(1669852800) == 3


# ------------------------------------------------------------------------------------------ P is causal
def test_p_is_the_first_window_bar_with_rv_at_least_g_and_nothing_later_is_used():
    sc = Sc()
    sc.bar(sc.ix(hm(18, 45)), o=100.0, c=101.0, v=25)                 # RV 2.5
    sc.bar(sc.ix(hm(18, 49)), o=100.0, c=99.0, v=100)                 # RV 10 (later and busier)
    st2, st4 = BB.build_sessions_bb(sc.data(), 2), BB.build_sessions_bb(sc.data(), 4)
    assert st2.iloc[0]["p"] == sc.ix(hm(18, 45)) and st2.iloc[0]["colour"] == 1       # g=2: the first bar that reaches 2 (not the busiest)
    assert st4.iloc[0]["p"] == sc.ix(hm(18, 49)) and st4.iloc[0]["colour"] == -1      # g=4: 2.5 is not enough; the next bar that reaches 4
    # exactly at the thresholds (>=): volume 20 -> RV 2.0, 40 -> RV 4.0
    sc = Sc()
    sc.bar(sc.ix(hm(18, 46)), o=100.0, c=101.0, v=20)
    assert BB.build_sessions_bb(sc.data(), 2).iloc[0]["p"] == sc.ix(hm(18, 46)) and BB.build_sessions_bb(sc.data(), 4).iloc[0]["status"] == "no_spike"
    sc.bar(sc.ix(hm(18, 46)), v=40)
    assert BB.build_sessions_bb(sc.data(), 4).iloc[0]["p"] == sc.ix(hm(18, 46))
    sc.bar(sc.ix(hm(18, 46)), v=39.9)
    assert BB.build_sessions_bb(sc.data(), 4).iloc[0]["status"] == "no_spike"


def test_changing_any_bar_after_p_changes_neither_p_nor_the_entry():
    sc, p = buy()
    d0 = sc.data()
    base = one(run(d0))
    rng = np.random.default_rng(1)
    for _ in range(5):
        sc2, p2 = buy()
        j = int(rng.integers(p2 + 1, len(sc2.t)))
        sc2.bar(j, o=80.0 + rng.random(), h=130.0, l=70.0, c=90.0, v=5000.0)
        if j <= sc2.ix(hm(18, 54)):
            continue                                                  # a bar inside the window after P with a huge volume must not move P either; checked below
        r = one(run(sc2.data()))
        assert r["p"] == base["p"] and r["fill"] == base["fill"] and r["entry_time"] == base["entry_time"] and r["colour"] == base["colour"]
    sc3, p3 = buy()
    sc3.bar(p3 + 2, v=9999.0, c=50.0)                                 # a later window bar with a huge volume and another colour
    st = BB.build_sessions_bb(sc3.data(), 2)
    assert st.iloc[0]["p"] == p3 and st.iloc[0]["colour"] == 1
    sc4, p4 = buy()
    sc4.bar(sc4.ix(hm(18, 45)), o=100.0, c=99.0, v=30)                # an EARLIER bar that reaches g takes over: P moves (negative control)
    assert BB.build_sessions_bb(sc4.data(), 2).iloc[0]["p"] == sc4.ix(hm(18, 45))


def test_rv_undefined_cases_are_not_at_least_g():
    sc = Sc(firsts=(hm(17, 45), 705), ns=(300, 525), days=(0, 1))     # first bar 17:45: window bar 18:44 is bar 59 (< 60 bars before it in the session) -> undefined
    sc.bar(sc.ix(hm(18, 44)), o=100.0, c=101.0, v=1000)               # would be a huge spike, but its RV is undefined
    sc.bar(sc.ix(hm(18, 45)), o=100.0, c=101.0, v=30)                 # bar 60: 60 bars before it exist in the session, RV 3
    r = BB.build_sessions_bb(sc.data(), 2).iloc[0]
    assert r["p"] == sc.ix(hm(18, 45)) and r["rv"] == pytest.approx(3.0)
    sc = Sc(firsts=(hm(18, 15), 705), ns=(300, 525), days=(0, 1))     # every window bar has fewer than 60 bars before it: no spike
    sc.bar(sc.ix(hm(18, 44)), o=100.0, c=101.0, v=1000)
    assert BB.build_sessions_bb(sc.data(), 2).iloc[0]["status"] == "no_spike"
    sc = Sc()
    sc.v[:] = 0.0                                                     # median of the 60 bars before is 0: undefined, not >= g
    sc.bar(sc.ix(hm(18, 49)), o=100.0, c=101.0, v=500)
    r = BB.build_sessions_bb(sc.data(), 2).iloc[0]
    assert r["status"] == "no_spike" and np.isnan(r["rv"])


def test_equal_open_and_close_gives_no_trade_and_later_bars_are_not_tried():
    sc = Sc()
    sc.bar(sc.ix(hm(18, 46)), o=100.0, c=100.0, v=50)                 # P (first with RV >= 2) has close = open
    sc.bar(sc.ix(hm(18, 48)), o=100.0, c=101.0, v=60)                 # a later bar that would have a colour
    d = sc.data()
    assert BB.build_sessions_bb(d, 2).iloc[0]["status"] == "no_colour" and len(run(d)) == 0


# ------------------------------------------------------------------------------------------ fills and the time exit
def test_buy_and_sell_fills_with_the_spread_of_p_and_the_stop_levels():
    sc, p = buy()
    sc.bar(p, sp=0.25)
    r = one(run(sc.data()))
    assert r["fill"] == appr(101.25) and r["one_R"] == appr(0.022 * 101.25) and r["stop_level"] == appr(101.25 * (1 - 0.022))
    sc, p = sell()
    r = one(run(sc.data()))
    assert r["side"] == -1 and r["fill"] == appr(99.0) and r["one_R"] == appr(2.178) and r["stop_level"] == appr(99.0 * 1.022)


def test_time_exit_buy_with_a_night_of_financing_and_the_mirror():
    sc, p = buy()
    d = sc.data()
    r = one(run(d))
    T0 = sc.starts[1] + 418                                           # 18:43 of the next session
    assert r["exit_reason"] == "time" and r["exit_bar_time"] == sc.t[T0] and r["ix"] == T0 and r["exit_price"] == appr(101.0)
    # buy 101.1, bid close 101.0: gross = 101.0 - 101.0 = 0; spread 0.1; one night 1.0 -> net -1.1; R = -1.1 / 2.2242
    assert r["nights"] == 1 and r["gross"] == appr(0.0) and r["spread_cost"] == appr(0.1) and r["fin_cost"] == appr(1.0) and r["net"] == appr(-1.1)
    assert r["R"] == appr(-1.1 / 2.2242) and r["pct"] == appr(-1.1 / 101.1 * 100) and r["Dres"] == appr(-1.1 / 2.0)
    assert r["hold_h"] == appr((sc.t[T0] - sc.t[p] - 60) / 3600.0)
    m = one(run(d, mult=-1))
    # sell at 101.0, ask close 101.1 (bid 101.0): gross 0; spread 0.1 at the exit bar; financing -0.2 (earned) -> net 0 - 0.1 + 0.2 = +0.1
    assert m["side"] == -1 and m["fill"] == appr(101.0) and m["exit_price"] == appr(101.1) and m["fin_cost"] == appr(-0.2) and m["net"] == appr(0.1)
    z = one(run(d, cost="zero"))
    assert z["fill"] == appr(101.0) and z["net"] == appr(0.0) and z["fin_cost"] == 0.0 and z["spread_cost"] == 0.0


def test_time_exit_next_session_cases_late_short_none_and_no_bar_before_the_window():
    sc = Sc(firsts=(705, 765), ns=(525, 525), days=(0, 1))            # next session first bar 12:45 -> late window from 19:44: the last bar before it is 19:43
    sc.spike()
    r = one(run(sc.data()))
    assert (sc.t[r["ix"]] % 86400) // 60 == hm(19, 43) and r["exit_reason"] == "time"
    sc = Sc(firsts=(705, 705), ns=(525, 200), days=(0, 1))            # a short next session (any size): its last bar, all before the window
    sc.spike()
    r = one(run(sc.data()))
    assert r["ix"] == sc.starts[1] + 199
    sc = Sc(firsts=(705,), ns=(525,), days=(0,))                      # no next session in the data
    sc.spike()
    d = sc.data()
    assert len(run(d)) == 0 and BB.build_sessions_bb(d, 2).iloc[0]["status"] == "no_next_session"
    sc = Sc(firsts=(705, hm(18, 50)), ns=(525, 100), days=(0, 1))     # next session opens after its own window start (18:44): no bar before the window
    sc.spike()
    d = sc.data()
    assert len(run(d)) == 0 and BB.build_sessions_bb(d, 2).iloc[0]["status"] == "no_bar_before_next_window"
    sc = Sc(firsts=(705, hm(12, 30)), ns=(525, 525), days=(0, 1))     # first bar 12:30: late window, not the early one
    sc.spike()
    r = one(run(sc.data()))
    assert (sc.t[r["ix"]] % 86400) // 60 == hm(19, 43)


def test_weekend_between_the_sessions_is_held_with_financing_for_every_night():
    sc = Sc(firsts=(705, 705), ns=(525, 525), days=(4, 7))            # Friday -> Monday: 3 midnights
    sc.spike()
    r = one(run(sc.data()))
    assert r["nights"] == 3 and r["fin_cost"] == appr(3.0) and r["net"] == appr(0.0 - 0.1 - 3.0)
    m = one(run(sc.data(), mult=-1))
    assert m["nights"] == 3 and m["fin_cost"] == appr(-0.6)


def test_commission_is_taken_once_and_only_in_the_net_pass():
    sc, p = buy()
    d = sc.data(comm=0.3)
    assert one(run(d))["net"] == appr(-1.1 - 0.3) and one(run(d, cost="zero"))["net"] == appr(0.0)


# ------------------------------------------------------------------------------------------ stop (2.2%) on bid / ask side
def test_stop_buy_inside_bar_gap_and_exactly_at_the_level():
    level = FILL_B * (1 - 0.022)
    sc, p = buy()
    sc.bar(p + 5, l=98.0)
    r = one(run(sc.data()))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(level) and r["exit_bar_time"] == sc.t[p + 5] and r["nights"] == 0
    # gross = level - 101 = -2.1242, spread 0.1, no night: net = -2.2242 = -1 R
    assert r["net"] == appr(-0.022 * FILL_B) and r["R"] == appr(-1.0)
    sc, p = buy()
    sc.bar(p + 5, o=97.0, h=97.5, l=96.5, c=97.0)
    r = one(run(sc.data()))
    assert r["exit_reason"] == "stop_gap" and r["exit_price"] == appr(97.0) and r["net"] == appr(97.0 - FILL_B)
    sc, p = buy()
    sc.bar(p + 5, l=level)
    assert one(run(sc.data()))["exit_reason"] == "stop"
    sc, p = buy()
    sc.bar(p + 5, l=float(np.nextafter(level, np.inf)))
    assert one(run(sc.data()))["exit_reason"] == "time"
    sc, p = buy()                                                     # P itself cannot end the trade
    sc.bar(p, l=50.0)
    assert one(run(sc.data()))["exit_reason"] == "time"
    sc, p = buy()                                                     # the stop also works in the next session (after the night)
    sc.bar(sc.starts[1] + 10, o=97.0, h=97.5, l=96.5, c=97.0)
    r = one(run(sc.data()))
    assert r["exit_reason"] == "stop_gap" and r["nights"] == 1 and r["fin_cost"] == appr(1.0)


def test_stop_sell_is_judged_on_the_ask_side_gap_and_exactly_at_the_level():
    level = 99.0 * (1 + 0.022)
    sc, p = sell()
    sc.bar(p + 5, h=101.1)                                            # bid high 101.1 < 101.178 but ask high 101.2 >= it
    r = one(run(sc.data()))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(level)
    # bid-equivalent exit 101.078, gross = -(101.078 - 99) = -2.078, spread 0.1 -> net -2.178 = -1 R
    assert r["gross"] == appr(-2.078) and r["net"] == appr(-2.178) and r["R"] == appr(-1.0)
    sc, p = sell()
    sc.bar(p + 5, h=101.07)
    assert one(run(sc.data()))["exit_reason"] == "time"
    sc, p = sell()
    sc.bar(p + 5, o=102.0, h=102.5, l=101.5, c=102.0)                 # ask open 102.1 >= level
    r = one(run(sc.data()))
    assert r["exit_reason"] == "stop_gap" and r["exit_price"] == appr(102.1) and r["net"] == appr(-3.1)
    sc, p = sell(sp=0.0)
    sc.bar(p + 5, h=level)
    assert one(run(sc.data()))["exit_reason"] == "stop"
    sc, p = sell(sp=0.0)
    sc.bar(p + 5, h=float(np.nextafter(level, -np.inf)))
    assert one(run(sc.data()))["exit_reason"] == "time"


# ------------------------------------------------------------------------------------------ fixed targets
@pytest.mark.parametrize("ex,k", [("TG10", 1.0), ("TG15", 1.5), ("TG20", 2.0)])
def test_target_buy_inside_bar_and_by_a_gap(ex, k):
    level = FILL_B + k * 0.022 * FILL_B                               # 101.1 + k x 2.2242
    sc, p = buy()
    sc.bar(p + 4, h=level + 0.5)
    r = one(run(sc.data(), ex=ex))
    assert r["exit_reason"] == "target" and r["exit_price"] == appr(level) and r["target_level"] == appr(level)
    assert r["net"] == appr(level - 101.0 - 0.1) and r["R"] == appr((level - FILL_B) / (0.022 * FILL_B))     # = k R
    assert r["R"] == appr(k)
    sc, p = buy()
    sc.bar(p + 4, o=level + 1.0, h=level + 1.5, l=level + 0.5, c=level + 1.0)
    r = one(run(sc.data(), ex=ex))
    assert r["exit_reason"] == "target_gap" and r["exit_price"] == appr(level + 1.0)
    sc, p = buy()
    sc.bar(p + 4, h=level - 0.01)
    assert one(run(sc.data(), ex=ex))["exit_reason"] == "time"


@pytest.mark.parametrize("ex,k", [("TG10", 1.0), ("TG20", 2.0)])
def test_target_sell_is_judged_on_the_ask_side(ex, k):
    level = 99.0 - k * 0.022 * 99.0                                   # 99 - k x 2.178
    sc, p = sell()
    sc.bar(p + 4, l=level - 0.5)                                      # ask low = low + 0.1 <= level
    r = one(run(sc.data(), ex=ex))
    assert r["exit_reason"] == "target" and r["exit_price"] == appr(level) and r["R"] == appr(k)
    sc, p = sell()
    sc.bar(p + 4, l=level - 0.05)                                     # ask low = level + 0.05 > level: not reached
    assert one(run(sc.data(), ex=ex))["exit_reason"] == "time"
    sc, p = sell()
    sc.bar(p + 4, o=level - 1.0, h=level - 0.5, l=level - 1.5, c=level - 1.0)       # ask open = level - 0.9 <= level: gap fill at the ask open
    r = one(run(sc.data(), ex=ex))
    assert r["exit_reason"] == "target_gap" and r["exit_price"] == appr(level - 0.9)


def test_protective_level_comes_before_the_target_in_one_bar_buy_and_sell():
    sc, p = buy()
    sc.bar(p + 4, o=101.0, h=106.0, l=98.0, c=101.0)                  # reaches the stop (98.8758) and the TG10 target (103.3242): stop first
    r = one(run(sc.data(), ex="TG10"))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(FILL_B * (1 - 0.022))
    sc, p = sell()
    sc.bar(p + 4, o=99.0, h=102.0, l=94.0, c=99.0)                    # ask high 102.1 >= 101.178 and ask low 94.1 <= 96.822
    r = one(run(sc.data(), ex="TG10"))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(99.0 * 1.022)


# ------------------------------------------------------------------------------------------ trailing stop after break-even
def test_trailing_buy_takes_over_when_best_minus_d_reaches_the_fill_and_never_moves_back():
    d_ = 1.0 * 0.022 * FILL_B                                         # TR10: 2.2242
    sc, p = buy()
    sc.bar(p + 1, o=101.0, h=104.0, l=100.8, c=103.5)                 # best after bar 1 = 104; 104 - 2.2242 = 101.7758 >= 101.1: active from bar 2
    sc.bar(p + 2, o=102.0, h=102.5, l=102.0, c=102.2)                 # no hit (level 101.7758); the high is lower: best stays 104
    sc.bar(p + 3, o=102.0, h=102.5, l=101.7, c=101.9)                 # low 101.7 <= 101.7758: exit at the level, open 102 above it -> 'trail'
    r = one(run(sc.data(), ex="TR10"))
    assert r["exit_reason"] == "trail" and r["exit_bar_time"] == sc.t[p + 3] and r["exit_price"] == appr(104.0 - d_)
    assert r["net"] == appr(104.0 - d_ - 101.0 - 0.1)                 # 0.6758
    sc, p = buy()                                                     # best rises to 105 in bar 2: the level for bar 3 is 105 - 2.2242 = 102.7758
    sc.bar(p + 1, o=101.0, h=104.0, l=100.8, c=103.5)
    sc.bar(p + 2, o=103.0, h=105.0, l=103.0, c=104.0)
    sc.bar(p + 3, o=103.5, h=104.0, l=102.7, c=103.0)
    r = one(run(sc.data(), ex="TR10"))
    assert r["exit_reason"] == "trail" and r["exit_price"] == appr(105.0 - d_) and r["exit_bar_time"] == sc.t[p + 3]
    sc, p = buy()                                                     # a gap below the trailing level fills at the open
    sc.bar(p + 1, o=101.0, h=104.0, l=100.8, c=103.5)
    sc.bar(p + 2, o=101.0, h=101.5, l=100.5, c=101.0)
    r = one(run(sc.data(), ex="TR10"))
    assert r["exit_reason"] == "trail_gap" and r["exit_price"] == appr(101.0) and r["exit_bar_time"] == sc.t[p + 2]


def test_trailing_buy_activation_threshold_and_the_stop_before_it():
    d_ = 0.5 * 0.022 * FILL_B                                         # TR05: 1.1121; active when best >= fill + d = 102.2121
    for high, active in ((102.2121 + 1e-6, True), (102.2121 - 1e-6, False)):
        sc, p = buy()
        sc.bar(p + 1, o=101.0, h=high, l=100.8, c=101.5)
        sc.bar(p + 2, o=101.2, h=101.5, l=98.0, c=101.0)              # a bar with a low far below
        r = one(run(sc.data(), ex="TR05"))
        if active:
            assert r["exit_reason"] == "trail" and r["exit_price"] == appr(high - d_)      # level 101.1 + 1e-6 >= fill: replaces the stop, hit at 101.1000..
        else:
            assert r["exit_reason"] == "stop" and r["exit_price"] == appr(FILL_B * (1 - 0.022))
    sc, p = buy()                                                     # best below the fill: nothing active, the 2.2% stop applies, a fall through it is a stop
    sc.bar(p + 1, o=101.0, h=101.3, l=100.0, c=100.5)
    sc.bar(p + 2, o=100.0, h=100.2, l=98.0, c=98.5)
    assert one(run(sc.data(), ex="TR10"))["exit_reason"] == "stop"


def test_trailing_sell_on_the_ask_side():
    d_ = 1.0 * 0.022 * 99.0                                           # 2.178
    sc, p = sell()
    sc.bar(p + 1, o=99.0, h=99.2, l=96.0, c=96.5)                     # best = lowest ask low = 96.1; 96.1 + 2.178 = 98.278 <= fill 99: active from bar 2
    sc.bar(p + 2, o=97.0, h=98.2, l=96.8, c=97.5)                     # ask high 98.3 >= 98.278 and ask open 97.1 < level: exit at the level
    r = one(run(sc.data(), ex="TR10"))
    assert r["exit_reason"] == "trail" and r["exit_price"] == appr(96.1 + d_) and r["exit_bar_time"] == sc.t[p + 2]
    # bid-equivalent exit 98.178; gross = -(98.178 - 99) = 0.822; spread 0.1 -> 0.722
    assert r["net"] == appr(0.822 - 0.1)
    sc, p = sell()
    sc.bar(p + 1, o=99.0, h=99.2, l=96.0, c=96.5)
    sc.bar(p + 2, o=99.0, h=99.5, l=98.5, c=99.0)                     # ask open 99.1 >= 98.278: gap
    r = one(run(sc.data(), ex="TR10"))
    assert r["exit_reason"] == "trail_gap" and r["exit_price"] == appr(99.1)


# ------------------------------------------------------------------------------------------ structure exits, L = 5 and 50
def test_structure_confirmation_timing_arrays_for_both_lengths():
    sc, p = buy()
    sc.bar(p - 70, l=90.0)                                            # older swing low (flat neighbours for more than 50 bars each side)
    i2 = p + 3
    sc.bar(i2, l=96.0)                                                # newer swing low 96
    sx = BB.build_structure_bb(sc.data())
    for L in (5, 50):
        sl = sx[L][0]
        assert sl[i2 + L] == 90.0 and sl[i2 + L + 1] == 96.0, L       # usable from bar i + L + 1 (i + L <= j - 1), not before
        assert sl[p - 70 + L] != 90.0 and sl[p - 70 + L + 1] == 90.0


def test_structure_exit_buy_before_and_after_entry_and_a_break_in_the_own_direction():
    # swing lows must lie between the stop (98.8758) and the flat lows (99.5), else the 2.2% stop acts first
    sc, p = buy()
    sc.bar(p - 70, l=99.0)
    sc.bar(p + 1, o=100.0, h=101.0, l=98.95, c=98.95)                 # close 98.95 < swing low 99.0: both lengths exit here (bid close)
    for ex in ("X5", "X50"):
        r = one(run(sc.data(), ex=ex))
        assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[p + 1] and r["exit_price"] == appr(98.95) and r["net"] == appr(98.95 - FILL_B)
    sc, p = buy()                                                     # swing formed after the entry
    sc.bar(p - 70, l=99.0)
    sc.bar(p + 3, l=99.3)
    sc.bar(p + 9, o=100.0, h=101.0, l=98.95, c=99.1)                  # L=5: bar p+9 = i + 6: confirmed -> 99.1 < 99.3 exits; L=50 still uses 99.0 -> no exit
    r5 = one(run(sc.data(), ex="X5"))
    assert r5["exit_reason"] == "structure" and r5["exit_bar_time"] == sc.t[p + 9] and r5["exit_price"] == appr(99.1)
    assert one(run(sc.data(), ex="X50"))["exit_reason"] == "time"
    sc, p = buy()
    sc.bar(p + 3, l=99.3)
    sc.bar(p + 8, o=100.0, h=101.0, l=98.95, c=99.1)                  # bar i + 5: swing not yet confirmed (and no earlier swing): nothing
    assert one(run(sc.data(), ex="X5"))["exit_reason"] == "time"
    sc, p = buy()                                                     # a swing HIGH is no exit level for a buy, whatever the close
    sc.bar(p - 20, h=104.0)
    sc.bar(p + 1, o=101.0, h=106.0, l=100.8, c=105.0)
    assert one(run(sc.data(), ex="X5"))["exit_reason"] == "time"


def test_structure_exit_sell_swing_high_ask_close_and_break_down_is_no_exit():
    sc, p = sell()
    sc.bar(p - 20, h=100.9)
    sc.bar(p + 2, o=100.0, h=101.0, l=99.5, c=100.95)                 # bid close 100.95 > 100.9 -> exit at the ask close 101.05 (ask high 101.1 < stop 101.178)
    r = one(run(sc.data(), ex="X5"))
    assert r["exit_reason"] == "structure" and r["exit_price"] == appr(101.05) and r["gross"] == appr(-1.95) and r["net"] == appr(-2.05)
    sc, p = sell()
    sc.bar(p - 20, l=98.5)                                            # a swing LOW for a sell: the fall through it is the trade's own direction: no exit
    sc.bar(p + 1, o=99.0, h=99.2, l=90.0, c=92.0)
    assert one(run(sc.data(), ex="X5"))["exit_reason"] == "time"


def test_structure_and_time_exit_on_the_same_bar_is_labelled_structure():
    sc, p = buy()
    sc.bar(p - 70, l=99.0)
    T0 = sc.starts[1] + 418
    sc.bar(T0, o=100.0, h=101.0, l=98.95, c=98.95)
    r = one(run(sc.data(), ex="X5"))
    assert r["exit_reason"] == "structure" and r["ix"] == T0 and r["nights"] == 1


# ------------------------------------------------------------------------------------------ one trade per session, mirror, given sides, zero cost
def test_one_trade_per_session_and_the_mirror_is_the_same_engine_with_the_side_flipped():
    sc = Sc(firsts=(705, 705, 705), ns=(525, 525, 525), days=(0, 1, 2))
    p = sc.spike(sess=0)
    sc.bar(sc.ix(hm(18, 50), 0), o=100.0, c=101.0, v=500)             # a second qualifying bar in the same window: still one trade
    p1 = sc.spike(sess=1, up=False)
    d = sc.data()
    f = run(d)
    assert list(f["q"]) == [0, 1] and list(f["side"]) == [1, -1]
    m = run(d, mult=-1)
    assert list(m["side"]) == [-1, 1] and m["fill"].tolist() == pytest.approx([101.0, 99.0 + 0.1])
    assert m.iloc[0]["stop_level"] == appr(101.0 * 1.022)
    plus, minus = run(d, sides=np.array([1, 1, 1])), run(d, sides=np.array([-1, -1, -1]))
    assert list(plus["side"]) == [1, 1] and list(minus["side"]) == [-1, -1]
    col, mir = BB.simulate_pair(d, BB.build_sessions_bb(d, 2), BB.build_structure_bb(d), BB.Defn(2, "TG10"), 1), BB.simulate_pair(d, BB.build_sessions_bb(d, 2), BB.build_structure_bb(d), BB.Defn(2, "TG10"), -1)
    alt = BL.alt_columns(col, mir)
    assert alt["R_altL"].to_numpy() == pytest.approx(run(d, ex="TG10", sides=np.array([1, 1, 1]))["R"].to_numpy())
    assert alt["R_altS"].to_numpy() == pytest.approx(run(d, ex="TG10", sides=np.array([-1, -1, -1]))["R"].to_numpy())


# ------------------------------------------------------------------------------------------ pass rule and the counted luck number
def test_pass_rule_and_luck_share_hand_worked():
    assert BB.luck_share(0, 1000, 100) == pytest.approx(1 / 1002)
    assert BB.luck_share(1000, 1000, 100) == pytest.approx(1001 / 1002)
    assert BB.luck_share(500, 1000, 59) == 0.0 and BB.luck_share(500, 1000, 60) == pytest.approx(501 / 1002)
    rs = {1: {"n": 100, "passes": 0}, 2: {"n": 100, "passes": 9}, 3: {"n": 59, "passes": 500}}
    assert BB.luck_of_definition(rs, (2,), 1000) == pytest.approx(10 / 1002)
    assert BB.luck_of_definition(rs, (1, 2), 1000) == pytest.approx((1 / 1002) * (10 / 1002))
    assert BB.luck_of_definition(rs, (2, 3), 1000) == 0.0             # a period with fewer than 60 trades has share 0 -> product 0
    assert BB.period_passes(60, 0.01, 2.0) and not BB.period_passes(59, 0.5, 5.0) and not BB.period_passes(60, 0.0, 5.0) and not BB.period_passes(60, 0.5, 1.99) and not BB.period_passes(60, 0.5, float("nan"))


def test_random_sets_are_reproducible_and_follow_hand_made_extremes():
    n = 80
    et = (DAY0 + np.arange(n) * 86400 * 3).astype(np.int64)
    rng = np.random.default_rng(2)
    side = np.where(rng.random(n) < 0.5, 1, -1)

    def frame(rl, rs_):
        return pd.DataFrame({"period": 1, "entry_time": et, "side": side, "R": np.where(side > 0, rl, rs_), "R_altL": np.full(n, rl), "R_altS": np.full(n, rs_)})
    f = frame(1.0, -0.5)
    a, b = BB.random_sets(f, "X", 50), BB.random_sets(f, "X", 50)
    assert a == b and a[1]["n"] == n and a[2]["n"] == 0 and 0 <= a[1]["passes"] <= 50
    assert BB.random_sets(frame(1.0, 1.0), "X", 50)[1]["passes"] in (0, 50)      # every side gives the same result: all sets alike
    assert BB.random_sets(frame(-1.0, -1.0), "X", 50)[1]["passes"] == 0
    assert BB.seed_of("a") == BB.seed_of("a") != BB.seed_of("b")


# ------------------------------------------------------------------------------------------ the two builds on a random multi-session series
def random_scene(seed, sigma=0.35, base_day=dt.date(2021, 12, 27)):
    """fixture: random-walk sessions across the period boundaries 2022-01-01 and 2022-12-01 (never touches a loader)."""
    rng = np.random.default_rng(seed)
    firsts = [705, 705, 765, 705, 810, 705, 750, 705, 765, 870, 705, 705, 705, 765, 705, 705, 705, 705]
    ns = [525, 525, 525, 525, 525, 525, 525, 200, 525, 525, 525, 525, 525, 525, 525, 525, 525, 525]
    offs = [0, 1, 4, 7, 8, 9, 10, 11, 14, 15, 335, 336, 337, 340, 343, 344, 345, 346]
    T_, O, H, L, C, V, SP = ([] for _ in range(7))
    price = 100.0
    day0 = int(dt.datetime(base_day.year, base_day.month, base_day.day, tzinfo=dt.timezone.utc).timestamp())
    for f, n, dd in zip(firsts, ns, offs):
        t = day0 + dd * 86400 + (f + np.arange(n)) * 60
        price += rng.normal(0, 1.5)
        close = price + np.cumsum(rng.normal(0, sigma, n))
        op = np.concatenate(([price], close[:-1]))
        hi = np.maximum(op, close) + np.abs(rng.normal(0, 0.1, n))
        lo = np.minimum(op, close) - np.abs(rng.normal(0, 0.1, n))
        vol = np.round(np.exp(rng.normal(2.3, 0.3, n)))
        lo_w, hi_w = (19 * 60 + 44, 19 * 60 + 54) if 750 <= f <= 809 else (18 * 60 + 44, 18 * 60 + 54)
        for k in rng.integers(lo_w, hi_w + 1, 2):
            if 0 <= k - f < n:
                vol[k - f] = np.round(vol[k - f] * rng.uniform(1.5, 9.0))
        keep = rng.random(n) > 0.01
        keep[0] = True
        for lst, arr in ((T_, t), (O, op), (H, hi), (L, lo), (C, close), (V, vol), (SP, rng.choice([0.05, 0.1, 0.2], n))):
            lst.append(arr[keep])
        price = close[-1]
    sc = Sc(firsts=(705,), ns=(1,))
    sc.t, sc.o, sc.h, sc.l, sc.c, sc.v, sc.sp = (np.concatenate(a) for a in (T_, O, H, L, C, V, SP))
    sc.t = sc.t.astype(np.int64)
    return sc


def test_engine_and_the_independent_build_agree_on_all_16_definitions_and_mirrors():
    total, reasons, periods = 0, set(), set()
    for seed in (3, 5, 9):
        d = random_scene(seed).data(comm=0.15)
        plain = VI.Plain(d)
        for g in BB.GS:
            st, sx = BB.build_sessions_bb(d, g), BB.build_structure_bb(d)
            for e in BB.EXITS:
                for mult in (1, -1):
                    for cost in ("net", "zero"):
                        f = BB.simulate(d, st, sx, BB.Defn(g, e), mult, None, cost)
                        p = VI.trades(d, (g, e), mult, None, cost, plain)
                        r = VI.compare_trades(f, p)
                        assert r["differ"] == 0 and r["only_in_engine"] == 0 and r["only_in_independent"] == 0 and r["compared"] == len(f) == len(p), (seed, g, e, mult, cost, r)
                        total += len(f)
                        reasons |= set(f["exit_reason"])
                        periods |= set(f["period"])
    assert total > 400 and periods == {1, 2, 3}
    assert reasons == set(BB.REASON_NAMES), reasons                  # every exit reason occurs: the comparison is not vacuous


def test_independent_build_agrees_with_given_sides_and_detects_a_difference():
    d = random_scene(3).data(comm=0.1)
    st, sx = BB.build_sessions_bb(d, 2), BB.build_structure_bb(d)
    sides = np.random.default_rng(4).choice([-1, 1], len(st))
    plain = VI.Plain(d)
    for e in ("TR10", "X5", "TG15", "X50"):
        f = BB.simulate(d, st, sx, BB.Defn(2, e), 1, sides, "net")
        p = VI.trades(d, (2, e), 1, {q: int(sides[q]) for q in range(len(st))}, "net", plain)
        assert VI.compare_trades(f, p)["differ"] == 0 and len(f) == len(p) > 0
    p[0]["exit_price"] += 0.001
    assert VI.compare_trades(f, p)["differ"] == 1


# ------------------------------------------------------------------------------------------ gate: the real mode and the gated loader
def make_state(tmp_path, addendum_id, list_sha, add_sha):
    mk = tmp_path / "state" / "markers"
    mk.mkdir(parents=True)
    (mk / ("exact_open_%s.json" % addendum_id)).write_text(json.dumps({"kind": "exact", "addendum_id": addendum_id, "addendum_sha256": add_sha, "list_sha256": list_sha, "n_units": 32}))
    return tmp_path / "state"


def real_args(list_path, sha, must="2,3", aid="A21", n_sets=20, data=None):
    return SimpleNamespace(addendum_id=aid, list=str(list_path), sha256=sha, periods_that_must_pass=must, n_sets=n_sets, bars=None, data=data, period="exact")


def test_real_mode_refuses_while_addendum_sha_is_none_and_without_or_with_the_wrong_marker(tmp_path, monkeypatch):
    lp = tmp_path / "list.json"
    lp.write_bytes(BB.list_bytes(BB.make_list()))
    sha = BL.sha256_file(lp)
    # lead, when addendum 21 was frozen: the constant now holds the frozen file's SHA-256 and the frozen file has it; the refusal for None is tested by setting None here
    assert BB.ADDENDUM_SHA256 == BL.sha256_file(BB.ADDENDUM_FILE)
    monkeypatch.setattr(BB, "ADDENDUM_SHA256", None)
    with pytest.raises(RB.Refusal, match="ADDENDUM_SHA256 is None"):
        RB.check_real_mode("A21", lp, sha, "2,3", tmp_path / "state")
    add = tmp_path / "add21.md"
    add.write_text("addendum text " + sha)
    monkeypatch.setattr(BB, "ADDENDUM_FILE", add)
    monkeypatch.setattr(BB, "ADDENDUM_SHA256", BL.sha256_file(add))
    with pytest.raises(RB.Refusal, match="marker"):                   # no marker
        RB.check_real_mode("A21", lp, sha, "2,3", tmp_path / "state")
    with pytest.raises(RB.Refusal, match="must-pass"):
        RB.check_real_mode("A21", lp, sha, "1,3", tmp_path / "state")
    with pytest.raises(RB.Refusal, match="SHA-256"):                  # wrong sha given
        RB.check_real_mode("A21", lp, "0" * 64, "2,3", tmp_path / "state")
    other = tmp_path / "other.json"
    other.write_bytes(BB.list_bytes(BB.make_list()) + b" ")
    with pytest.raises(RB.Refusal, match="not the list"):
        RB.check_real_mode("A21", other, BL.sha256_file(other), "2,3", tmp_path / "state")
    sd = make_state(tmp_path, "A21", "f" * 64, BB.ADDENDUM_SHA256)    # marker of ANOTHER list
    with pytest.raises(RB.Refusal, match="another list"):
        RB.check_real_mode("A21", lp, sha, "2,3", sd)
    (sd / "markers" / "exact_open_A21.json").unlink()
    make_state_file = sd / "markers" / "exact_open_A21.json"
    make_state_file.write_text(json.dumps({"list_sha256": sha, "addendum_sha256": "e" * 64}))      # marker of another addendum file
    with pytest.raises(RB.Refusal, match="another addendum"):
        RB.check_real_mode("A21", lp, sha, "2,3", sd)
    make_state_file.write_text(json.dumps({"list_sha256": sha, "addendum_sha256": BB.ADDENDUM_SHA256}))
    assert RB.check_real_mode("A21", lp, sha, "2,3", sd)["list_sha256"] == sha                      # all conditions met
    (sd / "markers" / "exact_spent_A21.json").write_text("{}")
    with pytest.raises(RB.Refusal, match="marker"):
        RB.check_real_mode("A21", lp, sha, "2,3", sd)


def test_gated_loader_needs_the_open_unspent_marker_and_m1loader_is_unchanged(tmp_path, monkeypatch):
    mk = tmp_path / "markers"
    mk.mkdir()
    with pytest.raises(PermissionError):
        BB.load_m1_gated("Cocoa", "A21", mk)
    with pytest.raises(PermissionError):
        BB.load_m1_gated("Cocoa", "A21", None) if False else BB.load_m1_gated("Cocoa", None, mk)
    # fixture bars (NOT market data) handed back by a stand-in for the file reader; times in 2023 are released only with the marker
    n = 5
    raw = {"time": 1700000000 + 60 * np.arange(n, dtype=np.int64), "open": np.ones(n), "high": np.ones(n), "low": np.ones(n), "close": np.ones(n), "tick_volume": np.ones(n),
           "spread": np.ones(n), "real_volume": np.zeros(n), "meta": {"point": 0.1, "digits": 1, "files": ["fixture"]}}
    monkeypatch.setattr(m1loader.m1files, "load_m1", lambda *a, **k: raw)
    (mk / "exact_open_A21.json").write_text("{}")
    df = BB.load_m1_gated("Cocoa", "A21", mk)
    assert len(df) == n and int(df["time"].max()) > dl.RECENT_DISCOVERY_END and df.attrs["period"] == "exact"
    (mk / "exact_spent_A21.json").write_text("{}")
    with pytest.raises(PermissionError):
        BB.load_m1_gated("Cocoa", "A21", mk)
    late = dict(raw, time=np.array([dl.SEALED_FROM] * n, dtype=np.int64) + np.arange(n))
    monkeypatch.setattr(m1loader.m1files, "load_m1", lambda *a, **k: late)
    (mk / "exact_spent_A21.json").unlink()
    with pytest.raises(ValueError):                                   # sealed bars are refused whatever the marker
        BB.load_m1_gated("Cocoa", "A21", mk)
    monkeypatch.undo()
    for per in ("validation", "confirmation"):                        # the existing loader still refuses locked periods without a marker (the marker check comes before any file is read)
        with pytest.raises(PermissionError):
            m1loader.load_m1_bars("Cocoa", period=per, marker_dir=mk, candidate_id="nope")


def test_real_mode_end_to_end_on_fixture_bars_writes_to_tmp_spends_the_marker_and_cannot_run_twice(tmp_path, monkeypatch):
    orig = runlog.new_run
    monkeypatch.setattr(runlog, "new_run", lambda *a, **k: orig(*a, **{**k, "runs_root": tmp_path / "runs"}))
    lp = tmp_path / "list.json"
    lp.write_bytes(BB.list_bytes(BB.make_list()))
    sha = BL.sha256_file(lp)
    add = tmp_path / "add21.md"
    add.write_text("addendum " + sha)
    monkeypatch.setattr(BB, "ADDENDUM_FILE", add)
    monkeypatch.setattr(BB, "ADDENDUM_SHA256", BL.sha256_file(add))
    sd = make_state(tmp_path, "A21", sha, BB.ADDENDUM_SHA256)
    monkeypatch.setattr(RB, "STATE_DIR", sd)
    monkeypatch.setattr(RB, "TABLES", tmp_path / "tables")
    d = random_scene(3).data(comm=0.1)
    rid = RB.run_exact(real_args(lp, sha, data=d, bars=None) if False else real_args(lp, sha, data=d))
    names = sorted(p.name for p in (tmp_path / "tables").iterdir())
    for stem in ("definitions_by_period", "by_year", "pass_and_random_comparison", "passed_vs_expected_by_luck", "sessions_without_trade_by_reason", "trades_all_definitions", "summary"):
        assert any(stem in n and n.startswith("bb_%s_" % rid) for n in names), stem
    head = pd.read_csv(tmp_path / "tables" / ("bb_%s_pass_and_random_comparison.csv" % rid), comment=None, nrows=0)
    first = (tmp_path / "tables" / ("bb_%s_pass_and_random_comparison.csv" % rid)).read_text().splitlines()[0]
    assert rid in first and "periods that must pass: 2,3" in first and "addendum A21" in first and "cm-mt5-0.1" in first
    pl = pd.read_csv(tmp_path / "tables" / ("bb_%s_pass_and_random_comparison.csv" % rid), comment="#")
    assert len(pl) == 16 and (pl["periods_that_must_pass"] == "2,3").all() and (pl["n_sets"] == 20).all()
    assert (sd / "markers" / "exact_spent_A21.json").is_file() and (sd / "markers" / "exact_starts_A21.jsonl").is_file()
    with gzip.open(tmp_path / "tables" / ("bb_%s_trades_all_definitions.csv.gz" % rid), "rt") as fh:
        fh.readline()
        tr = pd.read_csv(fh)
    assert tr["variant_id"].nunique() == 32 and set(tr["counted"]) == {True, False}
    with pytest.raises(RB.Refusal, match="marker"):                   # spent: one list, one run
        RB.run_exact(real_args(lp, sha, data=d))
    assert not (MT5 / "reports" / "gate" / "markers" / "exact_open_A21.json").exists()


# ------------------------------------------------------------------------------------------ rehearsal
def snapshot(*dirs):
    out = {}
    for d in dirs:
        d = Path(d)
        if d.exists():
            out[str(d)] = sorted((str(p.relative_to(d)), p.stat().st_mtime_ns, p.stat().st_size) for p in d.rglob("*") if p.is_file() and "__pycache__" not in str(p))
    return out


def test_rehearsal_writes_only_under_its_directory_allocates_no_run_id_and_prints_counts_only(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("runlog.new_run must not be called in a rehearsal")
    monkeypatch.setattr(runlog, "new_run", boom)
    watched = (MT5 / "research" / "p3_settle", MT5 / "reports", MT5 / "research" / "tests")
    before = snapshot(*watched)
    sc = Sc(firsts=(705,), ns=(1,))
    r = random_scene(3, base_day=dt.date(2019, 3, 4))
    d = r.data(comm=0.15)
    assert int(d.t.max()) < dl.RECENT_DISCOVERY_END
    out = tmp_path / "reh"
    rep = RB.rehearse(out, d=d)
    assert rep["differ"] == 0 and rep["only_in_one"] == 0 and rep["compared"] > 200
    assert [p.name for p in out.iterdir()] == ["rehearsal.txt"]
    assert snapshot(*watched) == before
    text = "\n".join(rep["lines"]).lower()
    for word in ("mean", "win rate", "net result", "profit", "gross"):
        assert word not in text, word
    late = random_scene(3)                                            # a fixture series that reaches 2022 is refused by the rehearsal
    with pytest.raises(AssertionError):
        RB.rehearse(tmp_path / "reh2", d=late.data())


def test_the_only_real_bars_a_test_reads_are_discovery_bars_before_2022():
    df = m1loader.load_m1_bars("Cocoa", period="discovery")
    assert int(df["time"].max()) < dl.RECENT_DISCOVERY_END == 1640995200
    d = RB.load_discovery_cocoa()
    assert int(d.t.max()) < RB.LATE_LIMIT
    d2 = BB.data_from_df(df, "Cocoa")
    assert all(np.array_equal(getattr(d, k), getattr(d2, k), equal_nan=True) for k in ("t", "o", "h", "l", "c", "v", "sp", "M", "W", "CP", "D_q")) and d.comm == d2.comm


def test_make_list_command_writes_the_list(tmp_path):
    out = tmp_path / "l.json"
    RB.main(["--make-list", str(out)])
    assert out.read_bytes() == BB.list_bytes(BB.make_list())
    assert json.loads(out.read_text())["n_units"] == 32



# ------------------------------------------------------------------------------------------ lead's tests: the gate locks the s3bb list (D-158)
def _lead_list_and_text(tmp_path, with_sha=True, with_count=True, lst=None):
    lst = BB.make_list() if lst is None else lst
    lp = tmp_path / "defs.json"
    lp.write_bytes(BB.list_bytes(lst))
    sha = BL.sha256_file(lp)
    ap = tmp_path / "addendum.md"
    ap.write_text("frozen text of a test\nlist sha256 %s\nrows in the list: %s\n" % (sha if with_sha else "none", "32" if with_count else "thirty-two"), encoding="utf-8")
    return lp, ap, sha


def test_lead_gate_opens_one_marker_for_the_bb_list_and_only_one(tmp_path):
    from tester import gate as G
    lp, ap, sha = _lead_list_and_text(tmp_path)
    m = G.open_exact(tmp_path / "gate", BB.ADDENDUM_ID, ap, lp)
    assert m["n_units"] == 32 and m["list_sha256"] == sha and m["addendum_id"] == BB.ADDENDUM_ID and m["addendum_sha256"] == BL.sha256_file(ap)
    assert G.exact_open_marker(tmp_path / "gate", BB.ADDENDUM_ID)["list_sha256"] == sha
    with pytest.raises(G.GateRefusal):
        G.open_exact(tmp_path / "gate", BB.ADDENDUM_ID, ap, lp)


def test_lead_gate_refuses_the_bb_list_when_text_or_list_do_not_fit(tmp_path):
    from tester import gate as G
    for k, kw in enumerate(({"with_sha": False}, {"with_count": False})):
        d = tmp_path / ("a%d" % k)
        d.mkdir()
        lp, ap, _ = _lead_list_and_text(d, **kw)
        with pytest.raises(G.GateRefusal):
            G.open_exact(d / "gate", BB.ADDENDUM_ID, ap, lp)
    d = tmp_path / "b"
    d.mkdir()
    lp, ap, _ = _lead_list_and_text(d)
    with pytest.raises(G.GateRefusal):                       # the list carries another addendum id
        G.open_exact(d / "gate", "SOME-OTHER-ID", ap, lp)
    for k, change in enumerate((lambda x: x.update(n_units=31), lambda x: x["units"].append(dict(x["units"][0])), lambda x: x["units"][0].pop("variant_id"))):
        d = tmp_path / ("c%d" % k)
        d.mkdir()
        lst = BB.make_list()
        change(lst)
        lp, ap, _ = _lead_list_and_text(d, lst=lst)
        with pytest.raises(G.GateRefusal):
            G.open_exact(d / "gate", BB.ADDENDUM_ID, ap, lp)

