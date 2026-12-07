"""s3ba (addendum 20): tests on hand-made bars. Every bar below is a TEST FIXTURE built by hand (flat prices with a few changed bars), never market data.
Common fixture: one session whose first bar opens at 11:45 (minute 705) with 525 bars (11:45 .. 20:29). Bar index = minute of the day - 705.
The spike candle P opens at 18:49 (minute 1129) = bar 424; the last bar of the session is bar 524 (20:29). Flat bars before P: o = c = 100, h = 100.5, l = 99.5, tick volume 10,
so the median volume of the 60 bars before P is 10. Cost-model spread 0.1 on every bar unless a test says otherwise. 1 R = 0.022 x fill."""
import hashlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_settle_numba_ba")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.common import m1loader, runlog  # noqa: E402
from research.p3_settle import ba_lib as BL  # noqa: E402
from research.p3_settle import ba_part1 as BP1  # noqa: E402
from research.p3_settle import run_ba as RB  # noqa: E402
from research.p3_settle import verify_independent_ba as VI  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

DAY0 = 1546300800 + 62 * 86400            # 2019-03-04 00:00 server clock (a Monday), part A
FS = {"swap_mode": 1, "swap_long": -10.0, "swap_short": 2.0, "point": 0.1, "ratios": [1.0] * 7, "f_long": 0.0, "f_short": 0.0}
# financing by the swap table, mode 1: tab = -rate x point x weighted nights.  Long: -(-10) x 0.1 x 1 = +1.0 paid per night.  Short: -(2) x 0.1 x 1 = -0.2 (earned) per night.
BASE = BL.Defn(2, "SN", "X0", "Z0", "H1")


def hm(h, m):
    return h * 60 + m


class Scene:
    """one or more sessions of flat fixture bars."""

    def __init__(self, firsts=(705,), ns=(525,), days=(0,), base=100.0, sp=0.1, vol=10.0):
        ts, self.starts, pos = [], [], 0
        for f, n, dd in zip(firsts, ns, days):
            self.starts.append(pos)
            ts.append(DAY0 + dd * 86400 + (f + np.arange(n)) * 60)
            pos += n
        self.first = list(firsts)
        self.t = np.concatenate(ts).astype(np.int64)
        N = len(self.t)
        self.o, self.c = np.full(N, base), np.full(N, base)
        self.h, self.l = np.full(N, base + 0.5), np.full(N, base - 0.5)
        self.v = np.full(N, vol)
        self.sp = np.full(N, sp)

    def ix(self, minute, sess=0):
        return self.starts[sess] + minute - self.first[sess]

    def bar(self, i, o=None, h=None, l=None, c=None, v=None, sp=None):
        for arr, val in ((self.o, o), (self.h, h), (self.l, l), (self.c, c), (self.v, v), (self.sp, sp)):
            if val is not None:
                arr[i] = val
        return i

    def flat(self, i0, i1, price):
        """bars i0 .. i1 (inclusive) flat at `price`."""
        sl = slice(i0, i1 + 1)
        self.o[sl] = self.c[sl] = price
        self.h[sl], self.l[sl] = price + 0.5, price - 0.5

    def spike(self, sess=0, minute=hm(18, 49), vol=20.0, up=True, post=None):
        """spike candle P: bullish (o 100, c 101) or bearish (o 100, c 99); everything after P in the session flat at `post` (default: close of P). Returns the index of P."""
        p = self.ix(minute, sess)
        c = 101.0 if up else 99.0
        self.bar(p, o=100.0, c=c, h=max(100.5, c + 0.5), l=min(99.5, c - 0.5), v=vol)
        E = (self.starts[sess + 1] if sess + 1 < len(self.starts) else len(self.t)) - 1
        self.flat(p + 1, E, c if post is None else post)
        return p

    def data(self, comm=0.0, fs=FS, D=2.0):
        M, W, CP = T.bar_cumulatives(self.t, self.c, [1.0] * 7)
        nsess = len(m1loader.sessions(self.t)[1])
        return BL.BaData(t=self.t.copy(), o=self.o.copy(), h=self.h.copy(), l=self.l.copy(), c=self.c.copy(), v=self.v.copy(), sp=self.sp.copy(), comm=comm, fs=fs, M=M, W=W, CP=CP,
                         D_q=np.full(nsess, D))


def sim(d, df=BASE, mult=1, cost="net", sides=None):
    st = BL.build_session_table(d)
    sx = BL.build_structure(d)
    return BL.simulate(d, st, sx, df, mult, sides, cost)


def one(f):
    assert len(f) == 1, len(f)
    return f.iloc[0]


def appr(x):
    return pytest.approx(x, abs=1e-9)


# ------------------------------------------------------------------------------------------ the addendum, the counts
def test_addendum_hash_definition_counts_and_ids():
    assert hashlib.sha256(BL.ADDENDUM20.read_bytes()).hexdigest() == BL.ADDENDUM20_SHA == "df6a6a6cfebe56003c3a667399e2558d25892e8cd5e875732340c89029a1df36"
    d = BL.counted_definitions()
    assert len(d) == len(set(d)) == 48 == 2 * 2 * 3 * 2 * 2
    ids = [BL.vid(x) for x in d] + [BL.vid(x, True) for x in d]
    assert len(set(ids)) == 96 and all(i.startswith("SBA-") for i in ids[:48]) and all(i.startswith("SBAM-") for i in ids[48:])
    assert BL.READINGS.exists()


# ------------------------------------------------------------------------------------------ window and P
@pytest.mark.parametrize("first_min,kind,p_min", [(hm(11, 45), "early", hm(18, 49)), (hm(12, 29), "early", hm(18, 49)), (hm(12, 30), "late", hm(19, 49)), (hm(12, 45), "late", hm(19, 49)),
                                                    (hm(13, 29), "late", hm(19, 49)), (hm(13, 30), "early", hm(18, 49)), (hm(14, 30), "early", hm(18, 49))])
def test_window_kind_by_first_bar_and_the_chosen_p(first_min, kind, p_min):
    sc = Scene(firsts=(first_min,), ns=(525,))
    # busiest bars of both windows (50 at 18:49, 60 at 19:49); decoys with volume 1000 one minute outside each window (18:43, 18:55, 19:43, 19:55)
    for mm, vv in ((hm(18, 49), 50), (hm(19, 49), 60), (hm(18, 43), 1000), (hm(18, 55), 1000), (hm(19, 43), 1000), (hm(19, 55), 1000)):
        sc.bar(sc.ix(mm), o=100.0, c=101.0, h=101.5, v=vv)
    st = BL.build_session_table(sc.data())
    r = st.iloc[0]
    assert r["kind"] == kind and r["status"] == "ok"
    assert (sc.t[int(r["p"])] % 86400) // 60 == p_min              # P is the busiest bar inside this kind's window, whatever lies outside it
    assert r["colour"] == 1


def test_window_edges_are_inclusive_and_outside_bars_are_ignored():
    for mm, expect in ((hm(18, 44), hm(18, 44)), (hm(18, 54), hm(18, 54))):
        sc = Scene()
        sc.bar(sc.ix(mm), o=100.0, c=101.0, v=30)
        sc.bar(sc.ix(hm(18, 43)), v=99)
        sc.bar(sc.ix(hm(18, 55)), v=99)
        r = BL.build_session_table(sc.data()).iloc[0]
        assert (sc.t[int(r["p"])] % 86400) // 60 == expect
    sc = Scene()                                                    # only decoys outside the window: no window bar has a spike, but the window still has bars -> P exists (volume 10, earliest 18:44)
    sc.bar(sc.ix(hm(18, 43)), v=99)
    r = BL.build_session_table(sc.data()).iloc[0]
    assert (sc.t[int(r["p"])] % 86400) // 60 == hm(18, 44)


def test_no_bar_in_the_window_gives_no_trade():
    sc = Scene(firsts=(hm(11, 45),), ns=(525,))
    keep = np.ones(len(sc.t), bool)
    keep[sc.ix(hm(18, 44)):sc.ix(hm(18, 54)) + 1] = False          # the 11 bars of the window do not exist (the gap is 12 minutes, below the 45-minute break)
    for a in ("t", "o", "h", "l", "c", "v", "sp"):
        setattr(sc, a, getattr(sc, a)[keep])
    st = BL.build_session_table(sc.data())
    assert len(st) == 1 and st.iloc[0]["status"] == "no_window_bar" and st.iloc[0]["p"] == -1
    assert not st["g2"].any()


def test_tie_in_volume_takes_the_earliest_bar():
    sc = Scene()
    sc.bar(sc.ix(hm(18, 46)), o=100.0, c=101.0, v=30)
    sc.bar(sc.ix(hm(18, 50)), o=100.0, c=99.0, v=30)
    r = BL.build_session_table(sc.data()).iloc[0]
    assert r["p"] == sc.ix(hm(18, 46)) and r["colour"] == 1


@pytest.mark.parametrize("vol,g2,g4", [(19.9, False, False), (20.0, True, False), (39.9, True, False), (40.0, True, True)])
def test_rv_thresholds_exactly_at_2_and_4(vol, g2, g4):
    sc = Scene()
    sc.spike(vol=vol)                                               # median of the 60 bars before P is 10: RV = vol / 10 = 1.99, 2.0, 3.99, 4.0
    r = BL.build_session_table(sc.data()).iloc[0]
    assert r["rv"] == pytest.approx(vol / 10.0)
    assert bool(r["g2"]) is g2 and bool(r["g4"]) is g4


def test_rv_needs_60_bars_before_p_in_the_same_session_and_a_nonzero_median():
    sc = Scene(firsts=(hm(18, 0),), ns=(300,))                      # 18:00 .. 22:59; P at 18:4x has fewer than 60 bars before it in the session
    sc.bar(sc.ix(hm(18, 49)), o=100.0, c=101.0, v=500)
    r = BL.build_session_table(sc.data()).iloc[0]
    assert r["p"] == sc.ix(hm(18, 49)) and np.isnan(r["rv"]) and r["status"] == "rv_undefined" and not r["g2"]
    sc = Scene()
    sc.v[:] = 0.0                                                   # median of the 60 bars before P is 0 -> RV undefined (as s3as) -> no trade
    sc.bar(sc.ix(hm(18, 49)), o=100.0, c=101.0, v=500)
    r = BL.build_session_table(sc.data()).iloc[0]
    assert np.isnan(r["rv"]) and r["status"] == "rv_undefined"


def test_equal_open_and_close_gives_no_trade():
    sc = Scene()
    sc.bar(sc.ix(hm(18, 49)), o=100.0, c=100.0, v=50)
    d = sc.data()
    st = BL.build_session_table(d)
    assert st.iloc[0]["status"] == "no_colour" and not st["g2"].any()
    assert len(sim(d)) == 0


# ------------------------------------------------------------------------------------------ entry fills
def test_buy_and_sell_entry_fills_with_the_spread_of_bar_p():
    sc = Scene()
    p = sc.spike(up=True)
    sc.bar(p, sp=0.25)
    d = sc.data()
    b = one(sim(d))
    assert b["side"] == 1 and b["fill"] == appr(101.25)               # buy pays close + spread of P = 101 + 0.25
    assert b["one_R"] == appr(0.022 * 101.25)                         # 1 R = 2.2% of the fill = 2.2275
    s = one(sim(d, mult=-1))                                          # the mirror of a bullish P is a sell: bid close, no spread at entry
    assert s["side"] == -1 and s["fill"] == appr(101.0) and s["one_R"] == appr(0.022 * 101.0)
    sc = Scene()
    sc.spike(up=False)
    d = sc.data()
    s = one(sim(d))
    assert s["side"] == -1 and s["fill"] == appr(99.0) and s["one_R"] == appr(2.178)
    z = one(sim(d, cost="zero"))
    assert z["fill"] == appr(99.0)
    sc.bar(sc.ix(hm(18, 49)), sp=0.4)
    assert one(sim(sc.data(), cost="zero"))["fill"] == appr(99.0)


def test_first_exit_bar_is_the_bar_after_p_and_horizon_h1_is_the_last_bar_of_the_session():
    sc = Scene()
    p = sc.spike()
    sc.bar(p + 1, c=101.0)
    r = one(sim(sc.data()))
    assert r["exit_bar_time"] == sc.t[524] and r["exit_reason"] == "horizon" and r["exit_price"] == appr(101.0) and r["nights"] == 0
    # buy at 101.1, bid close at the last bar 101.0: gross = 101.0 - 101.0 = 0, spread 0.1 -> net -0.1
    assert r["gross"] == appr(0.0) and r["net"] == appr(-0.1) and r["R"] == appr(-0.1 / (0.022 * 101.1))
    assert r["pct"] == appr(-0.1 / 101.1 * 100) and r["Dres"] == appr(-0.1 / 2.0)
    # the gap columns: bar P+1 opens at 101.0 = close of P, one minute later
    assert r["gap_R"] == appr(0.0) and not r["gap_gt_1min"]


def test_gap_columns_after_p():
    sc = Scene()
    p = sc.spike()
    sc.bar(p + 1, o=102.0, h=102.5, l=101.5, c=102.0)
    r = one(sim(sc.data()))
    assert r["gap_R"] == appr(1.0 / (0.022 * 101.1)) and not r["gap_gt_1min"]      # |102 - 101| / 2.2242
    keep = np.ones(len(sc.t), bool)
    keep[p + 1] = False                                              # bar P+1 does not exist: the next stored bar opens 2 minutes after P
    for a in ("t", "o", "h", "l", "c", "v", "sp"):
        setattr(sc, a, getattr(sc, a)[keep])
    r = one(sim(sc.data()))
    assert r["gap_gt_1min"] and r["gap_R"] == appr(0.0 + abs(sc.o[p + 1] - 101.0) / (0.022 * 101.1))


# ------------------------------------------------------------------------------------------ the fixed stop SF
SFB = BL.Defn(2, "SF", "X0", "Z0", "H1")
SNB = BASE


def buy_scene():
    sc = Scene()
    p = sc.spike()
    return sc, p


def test_sf_buy_hit_inside_a_bar_costs_exactly_one_r():
    sc, p = buy_scene()
    fill = 101.0 + 0.1
    level = fill * (1 - 0.022)
    sc.bar(p + 5, l=98.0)                                            # bar opens at 101 (above the level), low 98 <= 98.8758 -> filled at the level
    r = one(sim(sc.data(), SFB))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(level) and r["exit_bar_time"] == sc.t[p + 5] and r["stop_level"] == appr(level)
    # gross = level - 101 = -2.1242; spread 0.1; net = -2.2242 = -1 R (1 R = 0.022 x 101.1 = 2.2242)
    assert r["gross"] == appr(level - 101.0) and r["net"] == appr(-0.022 * fill) and r["R"] == appr(-1.0)


def test_sf_buy_gap_below_the_level_fills_at_the_open():
    sc, p = buy_scene()
    sc.bar(p + 5, o=97.0, h=97.5, l=96.5, c=97.0)
    r = one(sim(sc.data(), SFB))
    assert r["exit_reason"] == "stop_gap" and r["exit_price"] == appr(97.0)
    # net = 97 - 101.1 = -4.1 (gross -4.0, spread 0.1); R = -4.1 / 2.2242
    assert r["net"] == appr(-4.1) and r["R"] == appr(-4.1 / (0.022 * 101.1))


def test_sf_buy_exactly_at_the_level_is_hit_and_one_tick_above_is_not():
    sc, p = buy_scene()
    level = (101.0 + 0.1) * (1 - 0.022)
    sc.bar(p + 5, l=level)
    r = one(sim(sc.data(), SFB))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(level)
    sc, p = buy_scene()
    sc.bar(p + 5, l=float(np.nextafter(level, np.inf)))
    assert one(sim(sc.data(), SFB))["exit_reason"] == "horizon"
    sc, p = buy_scene()                                              # opens exactly at the level: the open is "at or below" -> stop_gap, same price
    sc.bar(p + 5, o=level, l=level - 1.0)
    r = one(sim(sc.data(), SFB))
    assert r["exit_reason"] == "stop_gap" and r["exit_price"] == appr(level)


def test_sn_has_no_stop_at_all():
    sc, p = buy_scene()
    sc.bar(p + 5, o=50.0, h=50.5, l=40.0, c=50.0)
    sc.flat(p + 6, 524, 50.0)
    r = one(sim(sc.data(), SNB))
    assert r["exit_reason"] == "horizon" and r["exit_price"] == appr(50.0) and np.isnan(r["stop_level"])
    assert r["mae_pct"] == appr((101.1 - 40.0) / 101.1 * 100)         # largest move against: fill - lowest low = 61.1


def sell_scene(sp=0.1):
    sc = Scene(sp=sp)
    p = sc.spike(up=False)
    return sc, p


def test_sf_sell_is_judged_on_the_ask_side():
    sc, p = sell_scene()
    fill = 99.0
    level = fill * (1 + 0.022)                                       # 101.178
    sc.bar(p + 5, h=101.1)                                           # bid high 101.1 < level, ask high 101.2 >= level -> hit
    r = one(sim(sc.data(), SFB))
    assert r["side"] == -1 and r["exit_reason"] == "stop" and r["exit_price"] == appr(level)
    # bid-equivalent exit = 101.178 - 0.1 = 101.078; gross = -(101.078 - 99) = -2.078; spread 0.1 at the exit bar; net -2.178 = -1 R (1 R = 2.178)
    assert r["gross"] == appr(-2.078) and r["spread_cost"] == appr(0.1) and r["net"] == appr(-2.178) and r["R"] == appr(-1.0)
    sc, p = sell_scene()
    sc.bar(p + 5, h=101.07)                                          # ask high 101.17 < 101.178: not hit
    assert one(sim(sc.data(), SFB))["exit_reason"] == "horizon"


def test_sf_sell_gap_fills_at_the_ask_open_and_exact_level_hits():
    sc, p = sell_scene()
    sc.bar(p + 5, o=102.0, h=102.5, l=101.5, c=102.0)                # ask open 102.1 >= 101.178 -> filled at 102.1
    r = one(sim(sc.data(), SFB))
    assert r["exit_reason"] == "stop_gap" and r["exit_price"] == appr(102.1)
    # gross = -(102.0 - 99) = -3.0, spread 0.1 -> net -3.1, R = -3.1 / 2.178
    assert r["net"] == appr(-3.1) and r["R"] == appr(-3.1 / 2.178)
    sc, p = sell_scene(sp=0.0)                                       # zero spread so that ask high == bid high exactly
    level = 99.0 * (1 + 0.022)
    sc.bar(p + 5, h=level)
    r = one(sim(sc.data(), SFB))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr(level)
    sc, p = sell_scene(sp=0.0)
    sc.bar(p + 5, h=float(np.nextafter(level, -np.inf)))
    assert one(sim(sc.data(), SFB))["exit_reason"] == "horizon"


def test_the_bar_p_itself_cannot_end_the_trade():
    sc, p = buy_scene()
    sc.bar(p, l=50.0)                                                # P's own low is far below the stop level: ignored (first bar that can end the trade is P+1)
    assert one(sim(sc.data(), SFB))["exit_reason"] == "horizon"


# ------------------------------------------------------------------------------------------ X1: swings on 1-minute bars
X1B = BL.Defn(2, "SN", "X1", "Z0", "H1")


def test_x1_swing_formed_before_the_entry_buy():
    sc, p = buy_scene()
    sc.bar(p - 20, l=95.5)                                           # swing low (95.5 < the lows 99.5 of the 5 bars before and after), long confirmed
    sc.bar(p + 1, o=101.0, h=101.5, l=94.5, c=95.0)                  # close 95.0 < 95.5 -> exit at the bid close
    r = one(sim(sc.data(), X1B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[p + 1] and r["exit_price"] == appr(95.0)
    assert r["net"] == appr(95.0 - 101.1)                             # gross -6.0, spread 0.1
    sc, p = buy_scene()
    sc.bar(p - 20, l=95.5)
    sc.bar(p + 1, o=101.0, h=101.5, l=95.8, c=96.0)                  # close 96.0 is not below 95.5
    assert one(sim(sc.data(), X1B))["exit_reason"] == "horizon"


def test_x1_without_a_confirmed_swing_there_is_no_exit():
    sc, p = buy_scene()
    sc.bar(p + 1, o=101.0, h=101.5, l=50.0, c=60.0)
    assert one(sim(sc.data(), X1B))["exit_reason"] == "horizon"       # flat bars carry no swing (strict inequalities)


def test_x1_swing_formed_after_the_entry_and_the_confirmation_timing():
    sc, p = buy_scene()
    sc.bar(p - 20, l=90.0)                                           # older swing low 90
    i2 = p + 3
    sc.bar(i2, l=96.0)                                               # newer swing low 96: the 5 bars after it (p+4 .. p+8) have lows 100.5
    d0 = sc.data()
    sx = BL.build_structure(d0)
    for j in range(i2 + 1, i2 + 6):                                  # until bar i2+5 has completed (j <= i2+5) the newer swing must not be used: the older one is the last confirmed
        assert sx.sl1[j] == 90.0, j
    assert sx.sl1[i2 + 6] == 96.0                                    # bar i2+6 opens after the 5th following bar completed
    sc.bar(i2 + 6, o=101.0, h=101.5, l=95.0, c=95.5)                 # close 95.5 < 96 but > 90: exits only because the newer swing is already confirmed
    r = one(sim(sc.data(), X1B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[i2 + 6] and r["exit_price"] == appr(95.5)
    sc2, p = buy_scene()                                             # same close one bar earlier (i2+5): only the older swing (90) counts -> no exit
    sc2.bar(p - 20, l=90.0)
    sc2.bar(i2, l=96.0)
    sc2.bar(i2 + 5, o=101.0, h=101.5, l=100.5, c=100.9)
    assert one(sim(sc2.data(), X1B))["exit_reason"] == "horizon"


def test_x1_sell_uses_swing_highs_and_the_ask_close():
    sc, p = sell_scene()
    sc.bar(p - 20, h=104.0)                                          # swing high 104
    sc.bar(p + 2, o=99.0, h=105.5, l=98.5, c=105.0)                  # bid close 105 > 104 -> exit at the ask close 105.1
    r = one(sim(sc.data(), X1B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[p + 2] and r["exit_price"] == appr(105.1)
    # gross = -(105.0 - 99) = -6.0, spread 0.1 at the exit bar -> net -6.1
    assert r["gross"] == appr(-6.0) and r["net"] == appr(-6.1)


def test_x1_swings_ignore_session_breaks():
    sc = Scene(firsts=(705, 705), ns=(525, 525), days=(0, 1))
    p = sc.spike()
    sc.bar(sc.starts[1] + 2, l=95.5)                                 # swing low in the NEXT session's 3rd bar: needs 5 bars before it: 2 in its own session + 3 of the previous one
    sc.bar(sc.starts[1] + 10, o=101.0, h=101.5, l=94.5, c=95.0)
    r = one(sim(sc.data(), BL.Defn(2, "SN", "X1", "Z0", "H2")))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[sc.starts[1] + 10]


# ------------------------------------------------------------------------------------------ X15: swings on 15-minute bars
X15B = BL.Defn(2, "SN", "X15", "Z0", "H1")
# bucket = bar index // 15 here (first bar 11:45 = a quarter hour): P (bar 424) is in bucket 28 (bars 420 .. 434).


def test_x15_swing_before_entry_decision_only_when_the_15_minute_bar_completes():
    sc, p = buy_scene()
    sc.bar(365, l=95.0)                                              # bucket 24 (360 .. 374): its low 95 is below buckets 22, 23, 25, 26 -> swing low, confirmed with bucket 26
    sc.bar(430, o=101.0, h=101.5, l=93.5, c=94.0)                    # inside bucket 28, not its last bar: no decision (a 1-minute rule would exit here)
    r = one(sim(sc.data(), X15B))
    assert r["exit_reason"] == "horizon"
    sc.bar(434, o=101.0, h=101.5, l=93.5, c=94.0)                    # last bar of bucket 28 (18:59): bucket closes at 94.0 < 95.0 -> exit at that close (bid)
    r = one(sim(sc.data(), X15B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[434] and r["exit_price"] == appr(94.0)
    assert r["net"] == appr(94.0 - 101.1)
    r1 = one(sim(sc.data(), X1B))                                    # bar 365 is also a 1-minute swing low: the 1-minute rule leaves earlier, at bar 430 (close 94 < 95)
    assert r1["exit_reason"] == "structure" and r1["exit_bar_time"] == sc.t[430]


def test_x15_confirmation_timing_of_a_swing_formed_after_the_entry():
    sc, p = buy_scene()
    sc.bar(365, l=90.0)                                              # older 15-minute swing low 90 (bucket 24)
    sc.bar(440, l=96.0)                                              # newer swing low 96 in bucket 29 (435 .. 449); buckets 30, 31 have lows 100.5
    sx = BL.build_structure(sc.data())
    assert sx.sl15[479] == 90.0                                      # bucket 31 (465 .. 479) is the swing's 2nd following bar: the swing is confirmed only when it is complete, so bucket 31 is still judged with 90
    assert sx.sl15[494] == 96.0                                      # bucket 32 (480 .. 494) is judged with the newer swing
    sc.bar(494, o=101.0, h=101.5, l=95.0, c=95.5)
    r = one(sim(sc.data(), X15B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[494] and r["exit_price"] == appr(95.5)
    sc2, p = buy_scene()                                             # a close of 95.5 at the end of bucket 31 would only be judged against 90: no exit
    sc2.bar(365, l=90.0)
    sc2.bar(440, l=96.0)
    sc2.bar(479, o=101.0, h=101.5, l=100.5, c=100.9)
    assert one(sim(sc2.data(), X15B))["exit_reason"] == "horizon"


def test_x15_sell_and_a_bucket_whose_last_stored_bar_is_not_minute_14():
    sc, p = sell_scene()
    sc.bar(365, h=104.0)                                             # swing high 104 in bucket 24
    sc.bar(434, o=99.0, h=105.5, l=98.5, c=105.0)                    # sell: bid close 105 > 104 -> exit at the ask close 105.1
    r = one(sim(sc.data(), X15B))
    assert r["exit_reason"] == "structure" and r["exit_price"] == appr(105.1) and r["net"] == appr(-6.1)
    keep = np.ones(len(sc.t), bool)
    keep[434] = False                                                # bar 18:59 does not exist: the last stored bar of the bucket is 18:58 (index 433); the 15-minute bar is complete there
    sc2, p = sell_scene()
    sc2.bar(365, h=104.0)
    sc2.bar(433, o=99.0, h=105.5, l=98.5, c=105.0)
    for a in ("t", "o", "h", "l", "c", "v", "sp"):
        setattr(sc2, a, getattr(sc2, a)[keep])
    r = one(sim(sc2.data(), X15B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc2.t[433]


# ------------------------------------------------------------------------------------------ Z1: zone exit
def test_zone_level_choice_all_four_candidates_and_none():
    row = lambda a, b, c, d: SimpleNamespace(prev_hi=a, prev_lo=b, cur_hi=c, cur_lo=d)      # noqa: E731
    # buy, fill 101.1: levels above it are 105 and 103 -> the lowest is 103
    assert BL.zone_level(1, 101.1, row(105.0, 95.0, 103.0, 99.5)) == 103.0
    assert BL.zone_level(1, 101.1, row(102.0, 104.0, 103.0, 109.0)) == 102.0           # all four above: the lowest of them
    assert BL.zone_level(1, 101.1, row(101.1, 95.0, 100.5, 99.5)) != 101.1            # a level EQUAL to the fill is not above it
    assert np.isnan(BL.zone_level(1, 101.1, row(101.1, 95.0, 100.5, 99.5)))
    assert BL.zone_level(1, 101.1, row(np.nan, np.nan, 103.0, 99.5)) == 103.0         # first session: no previous session
    # sell, fill 101.0: levels below it are 95 and 99.5 -> the highest is 99.5
    assert BL.zone_level(-1, 101.0, row(105.0, 95.0, 103.0, 99.5)) == 99.5
    assert BL.zone_level(-1, 101.0, row(100.0, 90.0, 95.0, 99.0)) == 100.0            # all four below: the highest
    assert np.isnan(BL.zone_level(-1, 101.0, row(105.0, 101.0, 103.0, 102.0)))        # equal to the fill / above: none
    assert np.isnan(BL.zone_level(-1, 101.0, row(np.nan, np.nan, 101.0, 105.0)))


def test_zone_levels_come_from_the_previous_session_and_the_bars_before_p():
    sc = Scene(firsts=(705, 705), ns=(525, 525), days=(0, 1))
    sc.bar(sc.starts[0] + 50, h=105.0, l=95.0)                       # previous session (q = 0): high 105, low 95
    q1 = sc.spike(sess=1)
    sc.bar(q1 - 100, h=103.0)                                        # current session before P: high 103, low 99.5
    sc.bar(q1 + 2, h=120.0, l=60.0)                                  # AFTER P: must not count as a level
    st = BL.build_session_table(sc.data())
    r = st.iloc[1]
    assert (r["prev_hi"], r["prev_lo"], r["cur_hi"], r["cur_lo"]) == (105.0, 95.0, 103.0, 99.5)
    assert np.isnan(st.iloc[0]["prev_hi"])


Z1B = BL.Defn(2, "SN", "X0", "Z1", "H1")


def zone_scene():
    sc, p = buy_scene()
    sc.bar(100, h=103.0)                                             # a high before P: the zone for a buy at 101.1 is 103 (the only level above it)
    return sc, p


def test_zone_hit_inside_a_bar_by_a_gap_and_exactly_at_the_level_buy():
    sc, p = zone_scene()
    sc.bar(p + 4, h=103.2)
    r = one(sim(sc.data(), Z1B))
    assert r["exit_reason"] == "zone" and r["exit_price"] == appr(103.0) and r["zone_level"] == appr(103.0)
    assert r["gross"] == appr(2.0) and r["net"] == appr(1.9) and r["R"] == appr(1.9 / (0.022 * 101.1))   # 103 - 101 = 2.0, spread 0.1
    sc, p = zone_scene()
    sc.bar(p + 4, o=104.0, h=104.5, l=103.8, c=104.2)
    r = one(sim(sc.data(), Z1B))
    assert r["exit_reason"] == "zone_gap" and r["exit_price"] == appr(104.0) and r["net"] == appr(104.0 - 101.1)
    sc, p = zone_scene()
    sc.bar(p + 4, h=103.0)
    assert one(sim(sc.data(), Z1B))["exit_reason"] == "zone"
    sc, p = zone_scene()
    sc.bar(p + 4, h=102.99)
    assert one(sim(sc.data(), Z1B))["exit_reason"] == "horizon"


def test_no_level_beyond_the_entry_means_no_zone_exit():
    sc, p = buy_scene()                                              # the bars before P reach 100.5 only: nothing above the fill 101.1
    sc.bar(p + 4, o=130.0, h=140.0, l=129.0, c=135.0)
    sc.flat(p + 5, 524, 135.0)
    r = one(sim(sc.data(), Z1B))
    assert r["exit_reason"] == "horizon" and np.isnan(r["zone_level"]) and r["exit_price"] == appr(135.0)


def test_zone_sell_is_judged_on_the_ask_side():
    sc, p = buy_scene()
    sc.bar(100, h=103.0)
    sc.bar(p + 4, l=99.3)                                            # mirror = sell at 101.0; levels below: cur_lo 99.5 -> zone 99.5; ask low 99.3 + 0.1 = 99.4 <= 99.5
    r = one(sim(sc.data(), Z1B, mult=-1))
    assert r["side"] == -1 and r["zone_level"] == appr(99.5) and r["exit_reason"] == "zone" and r["exit_price"] == appr(99.5)
    # bid-equivalent exit 99.4; gross = -(99.4 - 101) = 1.6; spread 0.1 -> net 1.5
    assert r["gross"] == appr(1.6) and r["net"] == appr(1.5)
    sc, p = buy_scene()
    sc.bar(100, h=103.0)
    sc.bar(p + 4, o=99.0, h=99.5, l=98.5, c=99.0)                    # ask open 99.1 <= 99.5: gap, filled at the ask open
    r = one(sim(sc.data(), Z1B, mult=-1))
    assert r["exit_reason"] == "zone_gap" and r["exit_price"] == appr(99.1) and r["net"] == appr(1.9)     # bid 99.0: gross 2.0, spread 0.1
    sc, p = buy_scene()
    sc.bar(100, h=103.0)
    sc.bar(p + 4, l=99.45)                                           # ask low 99.55 > 99.5: not hit
    assert one(sim(sc.data(), Z1B, mult=-1))["exit_reason"] == "horizon"


def test_stop_comes_before_zone_in_the_same_bar_and_structure_before_horizon():
    sc, p = zone_scene()
    sc.bar(p + 4, o=101.0, h=104.0, l=98.0, c=101.0)                 # the bar reaches both the zone (103) and the stop (98.8758): the stop counts first
    r = one(sim(sc.data(), BL.Defn(2, "SF", "X0", "Z1", "H1")))
    assert r["exit_reason"] == "stop" and r["exit_price"] == appr((101.0 + 0.1) * (1 - 0.022))
    sc, p = buy_scene()                                              # structure and horizon on the last bar: labelled structure, same price (bid close)
    sc.bar(p - 20, l=95.5)
    sc.bar(524, o=101.0, h=101.5, l=94.5, c=95.0)
    r = one(sim(sc.data(), X1B))
    assert r["exit_reason"] == "structure" and r["exit_bar_time"] == sc.t[524] and r["exit_price"] == appr(95.0)
    sc, p = buy_scene()
    sc.bar(p - 20, l=95.5)
    r = one(sim(sc.data(), X1B))
    assert r["exit_reason"] == "horizon"


# ------------------------------------------------------------------------------------------ horizons, nights, financing, commission
def two_sessions(day2=1):
    sc = Scene(firsts=(705, 705), ns=(525, 525), days=(0, day2))
    p = sc.spike(sess=0)
    sc.flat(sc.starts[1], sc.starts[1] + 524, 105.0)
    return sc, p


def test_h2_exit_is_the_last_bar_of_the_next_session_with_financing_for_the_night():
    sc, p = two_sessions(1)
    d = sc.data()
    r = one(sim(d, BL.Defn(2, "SN", "X0", "Z0", "H2")))
    # buy 101.1, exit at the bid close of the last bar of session 2 (105.0): gross = 105 - 101 = 4.0; spread 0.1; 1 night: 1.0 paid -> net 2.9
    assert r["exit_bar_time"] == sc.t[sc.starts[1] + 524] and r["exit_reason"] == "horizon" and r["nights"] == 1
    assert r["gross"] == appr(4.0) and r["spread_cost"] == appr(0.1) and r["fin_cost"] == appr(1.0) and r["comm_cost"] == 0.0 and r["net"] == appr(2.9)
    h1 = one(sim(d, BASE))                                           # H1 of the same session: no night, exit at the close of its own last bar (101.0)
    assert h1["nights"] == 0 and h1["fin_cost"] == 0.0 and h1["net"] == appr(-0.1)
    z = one(sim(d, BL.Defn(2, "SN", "X0", "Z0", "H2"), cost="zero"))   # zero cost: no spread, no financing: gross 4.0 from fill 101.0
    assert z["fill"] == appr(101.0) and z["net"] == appr(4.0) and z["fin_cost"] == 0.0 and z["R"] == appr(4.0 / (0.022 * 101.0))


def test_h2_two_nights_commission_and_the_mirror():
    sc, p = two_sessions(2)
    d = sc.data(comm=0.3)
    r = one(sim(d, BL.Defn(2, "SN", "X0", "Z0", "H2")))
    assert r["nights"] == 2 and r["fin_cost"] == appr(2.0) and r["comm_cost"] == appr(0.3) and r["net"] == appr(4.0 - 0.1 - 0.3 - 2.0)
    m = one(sim(d, BL.Defn(2, "SN", "X0", "Z0", "H2"), mult=-1))
    # sell at 101.0, exit at the ask close 105.1 (bid 105.0): gross = -(105 - 101) = -4.0; spread 0.1 (exit bar); commission 0.3; financing -0.2 per night x 2 = -0.4 (earned)
    assert m["side"] == -1 and m["exit_price"] == appr(105.1) and m["gross"] == appr(-4.0) and m["fin_cost"] == appr(-0.4) and m["net"] == appr(-4.0 - 0.1 - 0.3 + 0.4)


def test_h2_without_a_next_session_gives_no_trade_and_is_counted():
    sc = Scene()
    sc.spike()
    d = sc.data()
    st = BL.build_session_table(d)
    assert len(sim(d, BL.Defn(2, "SN", "X0", "Z0", "H2"))) == 0 and len(sim(d, BASE)) == 1
    c = BL.no_trade_counts(st, 2, "H2")
    assert c["signal_sessions"] == 1 and c["no_next_session"] == 1 and c["trades"] == 0
    assert BL.no_trade_counts(st, 2, "H1")["trades"] == 1


def test_p_on_the_last_bar_of_the_session_gives_no_trade():
    sc = Scene(firsts=(hm(11, 45),), ns=(525,))
    keep = np.arange(len(sc.t)) <= sc.ix(hm(18, 49))                  # the session ends with bar P itself
    sc.spike()
    for a in ("t", "o", "h", "l", "c", "v", "sp"):
        setattr(sc, a, getattr(sc, a)[keep])
    d = sc.data()
    assert len(d.t) == 425                                           # still >= 300 bars
    assert len(sim(d)) == 0
    assert BL.no_trade_counts(BL.build_session_table(d), 2, "H1")["no_bar_after_P"] == 1


def test_mirror_is_the_same_engine_with_the_side_flipped_and_own_fills():
    sc, p = buy_scene()
    sc.bar(p + 5, l=98.0, h=104.0)
    d = sc.data()
    a, b = one(sim(d, SFB, 1)), one(sim(d, SFB, -1))
    assert a["side"] == 1 and b["side"] == -1 and a["colour"] == b["colour"] == 1
    assert a["fill"] == appr(101.1) and b["fill"] == appr(101.0)
    assert b["stop_level"] == appr(101.0 * 1.022) and a["stop_level"] == appr(101.1 * 0.978)


def test_given_sides_replace_the_colour_for_the_same_sessions():
    sc = Scene(firsts=(705, 705), ns=(525, 525), days=(0, 1))
    sc.spike(sess=0)
    sc.spike(sess=1, up=False)
    d = sc.data()
    st, sx = BL.build_session_table(d), BL.build_structure(d)
    base = BL.simulate(d, st, sx, SFB)
    assert list(base["side"]) == [1, -1]
    plus = BL.simulate(d, st, sx, SFB, sides=np.array([1, 1]))
    minus = BL.simulate(d, st, sx, SFB, sides=np.array([-1, -1]))
    assert list(plus["side"]) == [1, 1] and list(minus["side"]) == [-1, -1] and list(plus["q"]) == list(base["q"])
    col = BL.simulate_pair(d, st, sx, SFB, 1)
    mir = BL.simulate_pair(d, st, sx, SFB, -1)
    alt = BL.alt_columns(col, mir)
    assert alt["R_altL"].to_numpy() == pytest.approx(plus["R"].to_numpy()) and alt["R_altS"].to_numpy() == pytest.approx(minus["R"].to_numpy())
    assert alt["R_altL_zero"].to_numpy() == pytest.approx(BL.simulate(d, st, sx, SFB, sides=np.array([1, 1]), cost="zero")["R"].to_numpy())


def test_zero_cost_pass_has_no_spread_commission_or_financing_and_costs_split_adds_up():
    sc, p = two_sessions(1)
    d = sc.data(comm=0.3)
    for mult in (1, -1):
        df = BL.Defn(2, "SF", "X1", "Z1", "H2")
        n, z = sim(d, df, mult), sim(d, df, mult, cost="zero")
        for f in (n, z):
            for _, r in f.iterrows():
                assert r["net"] == appr(r["gross"] - r["spread_cost"] - r["comm_cost"] - r["fin_cost"])
        assert (z["spread_cost"] == 0).all() and (z["comm_cost"] == 0).all() and (z["fin_cost"] == 0).all()


# ------------------------------------------------------------------------------------------ the two builds
def random_scene(seed, sigma=0.3):
    """several sessions of random-walk bars (fixture): windows of both kinds, a short session, weekend gaps, missing bars, ties in volume, random spreads."""
    rng = np.random.default_rng(seed)
    firsts = [705, 705, 765, 705, 810, 705, 750, 705, 765, 870, 705, 705, 705, 765, 705]
    ns = [525, 525, 525, 525, 525, 525, 525, 200, 525, 525, 525, 525, 525, 525, 525]
    days = [0, 1, 2, 3, 6, 7, 8, 9, 10, 13, 310, 311, 312, 313, 316]      # the last five sessions lie in part B (from 2020-01-01 = day 303)
    T_, O, H, L, C, V, SP = [], [], [], [], [], [], []
    price = 100.0
    for f, n, dd in zip(firsts, ns, days):
        t = DAY0 + dd * 86400 + (f + np.arange(n)) * 60
        price += rng.normal(0, 1.5)
        steps = rng.normal(0, sigma, n)
        close = price + np.cumsum(steps)
        op = np.concatenate(([price], close[:-1]))
        hi = np.maximum(op, close) + np.abs(rng.normal(0, 0.1, n))
        lo = np.minimum(op, close) - np.abs(rng.normal(0, 0.1, n))
        vol = np.round(np.exp(rng.normal(2.3, 0.3, n)))
        lo_w, hi_w = (19 * 60 + 44, 19 * 60 + 54) if 750 <= f <= 809 else (18 * 60 + 44, 18 * 60 + 54)
        k = rng.integers(lo_w, hi_w + 1) - f
        if 0 <= k < n:
            vol[k] = np.round(vol[k] * rng.uniform(1.5, 9.0))
        sp = rng.choice([0.05, 0.1, 0.2], n)
        keep = rng.random(n) > 0.01
        keep[0] = True
        T_.append(t[keep]); O.append(op[keep]); H.append(hi[keep]); L.append(lo[keep]); C.append(close[keep]); V.append(vol[keep]); SP.append(sp[keep])
        price = close[-1]
    sc = Scene(firsts=(705,), ns=(1,))
    sc.t, sc.o, sc.h, sc.l, sc.c, sc.v, sc.sp = (np.concatenate(a) for a in (T_, O, H, L, C, V, SP))
    sc.t = sc.t.astype(np.int64)
    return sc


def test_ba_lib_and_the_independent_build_agree_on_all_48_definitions_and_mirrors():
    total, reasons = 0, set()
    for seed in (7, 11):
        sc = random_scene(seed)
        d = sc.data(comm=0.15)
        st, sx = BL.build_session_table(d), BL.build_structure(d)
        plain = VI.Plain(d)
        assert (st["status"] != "short").sum() >= 10 and st["g2"].sum() >= 3
        for df in BL.counted_definitions():
            for mult in (1, -1):
                for cost in ("net", "zero"):
                    f = BL.simulate(d, st, sx, df, mult, None, cost)
                    p = VI.trades(d, tuple(df), mult, None, cost, plain)
                    r = VI.compare_trades(f, p)
                    assert r["differ"] == 0 and r["only_in_ba_lib"] == 0 and r["only_in_independent"] == 0, (seed, df, mult, cost, r)
                    assert r["compared"] == len(f) == len(p)
                    total += len(f)
                    reasons |= set(f["exit_reason"])
    assert total > 500
    assert reasons == set(BL.REASON_NAMES), reasons                  # the series reaches every exit reason, so the comparison is not vacuous


def test_the_independent_build_agrees_with_given_sides():
    sc = random_scene(5)
    d = sc.data(comm=0.1)
    st, sx = BL.build_session_table(d), BL.build_structure(d)
    rng = np.random.default_rng(3)
    sides = rng.choice([-1, 1], len(st))
    plain = VI.Plain(d)
    for df in (BL.Defn(2, "SF", "X1", "Z1", "H2"), BL.Defn(4, "SF", "X15", "Z1", "H1"), BL.Defn(2, "SN", "X0", "Z1", "H2")):
        f = BL.simulate(d, st, sx, df, 1, sides, "net")
        p = VI.trades(d, tuple(df), 1, {q: int(sides[q]) for q in range(len(st))}, "net", plain)
        assert VI.compare_trades(f, p)["differ"] == 0 and len(f) == len(p) > 0


def test_the_comparison_detects_a_difference():
    sc = random_scene(7)
    d = sc.data()
    st, sx = BL.build_session_table(d), BL.build_structure(d)
    df = BL.Defn(2, "SF", "X1", "Z1", "H2")
    f = BL.simulate(d, st, sx, df)
    p = VI.trades(d, tuple(df), 1, None, "net")
    assert len(p) > 0
    p[0]["exit_price"] += 0.001
    assert VI.compare_trades(f, p)["differ"] == 1


# ------------------------------------------------------------------------------------------ part 1, part 2, rehearsal
def test_part1_moves_and_window_check_on_a_hand_made_session():
    sc, p = buy_scene()
    sc.bar(p + 5, c=102.0, o=101.0, h=102.5, l=100.5)                # 5 minutes after the entry: the close of bar P+5 = 102.0 -> move +1.0 in the direction (buy)
    sc.bar(p + 15, c=103.0)                                          # +2.0
    d = sc.data()
    st = BL.build_session_table(d)
    t = BP1.moves_table(d, st, "A")
    r5 = t[(t["set"] == "G2") & (t["by"] == "all") & (t["leg"] == "m5")].iloc[0]
    assert r5["n"] == 1 and r5["mean_pct"] == appr(1.0 / 101.0 * 100) and r5["mean_D"] == appr(1.0 / 2.0) and r5["share_follow"] == 1.0 and r5["missing"] == 0
    r15 = t[(t["set"] == "G2") & (t["by"] == "all") & (t["leg"] == "m15")].iloc[0]
    assert r15["mean_pct"] == appr(2.0 / 101.0 * 100)
    rl = t[(t["set"] == "G2") & (t["by"] == "all") & (t["leg"] == "to_session_last_close")].iloc[0]
    assert rl["mean_pct"] == appr(0.0)                               # last close 101.0 = close of P
    rn = t[(t["set"] == "G2") & (t["by"] == "all") & (t["leg"] == "to_next_session_last_close")].iloc[0]
    assert rn["n"] == 0 and rn["missing"] == 1                       # no next session in the data
    assert t[(t["set"] == "G4") & (t["by"] == "all") & (t["leg"] == "m5")].iloc[0]["n"] == 0      # RV is 2.0: not in the G4 set
    w = BP1.window_tables(d, st, "A")
    y = w["a_window_check_by_year"]
    assert y[(y["window_kind"] == "all") & (y["year"] == 2019)].iloc[0]["share_inside"] == 1.0
    sc.bar(sc.ix(hm(19, 30)), v=500)                                 # the busiest bar of 18:30 .. 20:10 is now outside the window
    w = BP1.window_tables(sc.data(), BL.build_session_table(sc.data()), "A")
    assert w["a_window_check_by_year"].query("window_kind == 'all' and year == 2019").iloc[0]["share_inside"] == 0.0
    m = w["a_minute_of_P"]
    assert m[(m["window_kind"] == "early") & (m["minute_of_P"] == "18:49")].iloc[0]["sessions"] == 1
    assert BP1.moves_table(d, st, "B").empty or (BP1.moves_table(d, st, "B")["n"] == 0).all()


def test_part1_tables_have_both_parts_and_no_stop_extremes():
    sc, p = buy_scene()
    sc.bar(p + 5, l=97.0, h=104.0)
    d = sc.data()
    st, sx = BL.build_session_table(d), BL.build_structure(d)
    tabs = BP1.part1_tables(d, st, sx)
    assert set(tabs) == {"A", "B"} and "c_largest_moves_no_stop" in tabs["A"] and "d_round_trip_cost" in tabs["A"]
    c = tabs["A"]["c_largest_moves_no_stop"]
    r = c[(c["set"] == "G2") & (c["horizon"] == "H1") & (c["side"] == "both")].iloc[0]
    assert r["n"] == 1 and r["against_median_pct"] == appr((101.1 - 97.0) / 101.1 * 100) and r["for_median_pct"] == appr((104.0 - 101.1) / 101.1 * 100)
    assert r["share_against_reaches_2.2pct"] == 1.0                  # 4.06% against >= 2.2%
    k = tabs["A"]["d_round_trip_cost"]
    r = k[(k["set"] == "G2") & (k["horizon"] == "H1")].iloc[0]
    assert r["mean_round_trip_pct"] == appr(0.1 / 101.1 * 100) and r["mean_round_trip_R"] == appr(0.1 / (0.022 * 101.1)) and r["mean_round_trip_D"] == appr(0.1 / 2.0)


def test_part2_computation_marks_mirrors_not_counted_and_has_every_table():
    sc = random_scene(7)
    d = sc.data(comm=0.1)
    st, sx = BL.build_session_table(d), BL.build_structure(d)
    tabs = RB.compute_part2(d, st, sx, 5)
    dt = tabs["definitions"]
    assert len(dt) == 96 and int(dt["counted"].sum()) == 48 and dt["variant_id"].is_unique
    assert not dt.loc[~dt["counted"], ["pass_A", "pass_B", "survivor"]].any().any()
    for col in ("n_A", "n_B", "win_rate_net_A", "mean_R_net_A", "mean_R_zero_A", "t_weekly_net_A", "t_weekly_zero_A", "mean_pct_net_A", "mean_D_net_A", "mean_nights_A", "largest_loss_R_A",
                "mean_R_without_top5_wins_A", "exit_stop_A", "exit_stop_gap_A", "exit_zone_A", "exit_zone_gap_A", "exit_structure_A", "exit_horizon_A", "gap_median_abs_open_P1_minus_close_P_R_A",
                "gap_share_next_bar_later_than_1min_A"):
        assert col in dt.columns, col
    x = dt[dt["counted"]].iloc[0]
    assert x["n_A"] + x["n_B"] == len(tabs["allv"][x["variant_id"]][2])
    ex = dt[["exit_" + n + "_A" for n in BL.REASON_NAMES]].sum(axis=1) + dt[["exit_" + n + "_B" for n in BL.REASON_NAMES]].sum(axis=1)
    assert (ex == dt["n_A"].fillna(0) + dt["n_B"].fillna(0)).all()
    assert tabs["counts"].iloc[0]["tested"] == 48 and not tabs["by_year"].empty
    assert len(RB.trades_all(tabs["allv"])) == sum(len(v[2]) for v in tabs["allv"].values())


def snapshot(*dirs):
    out = {}
    for d in dirs:
        d = Path(d)
        if d.exists():
            out[str(d)] = sorted((str(p.relative_to(d)), p.stat().st_mtime_ns, p.stat().st_size) for p in d.rglob("*") if p.is_file())
    return out


def test_rehearsal_writes_only_under_its_directory_allocates_no_run_id_and_prints_no_results(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("runlog.new_run must not be called in rehearsal")
    monkeypatch.setattr(runlog, "new_run", boom)
    watched = (MT5 / "research" / "p3_settle", MT5 / "reports", MT5 / "research" / "tests")      # (runs/ is not watched: another job may write there; new_run is made to fail instead)
    before = snapshot(*watched)
    sc = random_scene(7)
    d = sc.data(comm=0.15)
    out = tmp_path / "reh"
    rep = RB.rehearse(out, d=d)
    assert rep["differ"] == 0 and rep["only_in_one"] == 0 and rep["compared"] > 500
    assert sorted(p.name for p in out.iterdir()) == ["rehearsal.txt"]
    after = snapshot(*watched)
    new_py = {k: [e for e in v if "__pycache__" not in e[0]] for k, v in after.items()}
    old_py = {k: [e for e in v if "__pycache__" not in e[0]] for k, v in before.items()}
    assert new_py == old_py
    text = "\n".join(rep["lines"]).lower()
    for word in ("mean", "win rate", "net", "gross", "profit"):
        assert word not in text.replace("(net pass; colour rows, then mirror rows)", ""), word
    assert "variants x passes 192" in text


def test_benchmark_random_side_procedure_runs_and_is_reproducible():
    from research.p3_settle import au_lib as AUL
    sc = random_scene(7)
    d = sc.data(comm=0.1)
    st, sx = BL.build_session_table(d), BL.build_structure(d)
    df = BL.Defn(2, "SF", "X1", "Z1", "H2")
    f = BL.alt_columns(BL.simulate_pair(d, st, sx, df, 1), BL.simulate_pair(d, st, sx, df, -1))
    a, b = BL.benchmark_one(f, 20, 123, "R"), BL.benchmark_one(f, 20, 123, "R")
    for v in ("share", "half"):
        for p in ("A", "B"):
            assert np.array_equal(a[v][p]["mean"], b[v][p]["mean"], equal_nan=True)
    assert np.isfinite(a["half"]["A"]["mean"]).all()
    row = AUL.percentile_row({"mean_A": 0.0, "t_A": 0.0, "mean_B": 0.0, "t_B": 0.0}, a)
    assert row["n_sets"] == 20 and "beats_random_partA" in row


def test_real_mode_paths_write_only_their_tables_and_registry_on_synthetic_data(tmp_path, monkeypatch):
    """The real runs (--part 1, --part 2) exercised on synthetic bars with every output redirected to tmp_path: run id from runlog under tmp, tables named ba_<runid>_*, footers, registry of 48 rows, summary."""
    import gzip
    orig = runlog.new_run
    monkeypatch.setattr(runlog, "new_run", lambda *a, **k: orig(*a, **{**k, "runs_root": tmp_path / "runs"}))
    sc = random_scene(7)
    d = sc.data(comm=0.1)
    monkeypatch.setattr(RB, "TABLES", tmp_path / "tables")
    monkeypatch.setattr(RB, "REG_PATH", tmp_path / "reg.csv.gz")
    monkeypatch.setattr(RB, "load_cocoa", lambda: d)
    fake = {"m1_data_hash": "ab" * 32, "addendum20_sha256": BL.ADDENDUM20_SHA, "m1_rules_sha256": "x", "boundary_epoch": BL.BOUNDARY, "readings_3ba_sha256": "y"}
    monkeypatch.setattr(RB, "assert_frozen_ba", lambda real: dict(fake))
    r1 = RB.run_part1(SimpleNamespace(n_sets=5))
    names1 = sorted(p.name for p in (tmp_path / "tables").iterdir())
    assert all(n.startswith("ba_%s_part" % r1) for n in names1) and any("partA_b_moves" in n for n in names1) and any("partB_d_round_trip" in n for n in names1)
    first = (tmp_path / "tables" / names1[0]).read_text().splitlines()[0]
    assert r1 in first and "abababababababab" in first and "2017-07-14 .. 2021-12-31" in first and BL.cost_model_name() in first
    r2 = RB.run_part2(SimpleNamespace(n_sets=5))
    assert r2 != r1
    names2 = sorted(p.name for p in (tmp_path / "tables").iterdir() if p.name.startswith("ba_%s_" % r2))
    assert any(n.endswith("trades_all_definitions.csv.gz") for n in names2) and any(n.endswith("summary.txt") for n in names2) and any("definitions_parts_A_B" in n for n in names2)
    reg = pd.read_csv(tmp_path / "reg.csv.gz")
    assert len(reg) == 48 and reg["variant_id"].is_unique and (reg["run_id"] == r2).all() and reg["variant_id"].str.startswith("SBA-").all()
    with gzip.open(tmp_path / "tables" / ("ba_%s_trades_all_definitions.csv.gz" % r2), "rt") as fh:
        head = fh.readline()
        tr = pd.read_csv(fh)
    assert head.startswith("# run " + r2) and tr["variant_id"].nunique() == 96 and set(tr["counted"]) == {True, False}
    summ = (tmp_path / "tables" / ("ba_%s_summary.txt" % r2)).read_text()
    assert summ.count("\n") < 40 and "counted definitions 48" in summ
    assert (tmp_path / "runs" / r2 / "run.json").exists() and (tmp_path / "runs" / r1 / "run.json").exists()
