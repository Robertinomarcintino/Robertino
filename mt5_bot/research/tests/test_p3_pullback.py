# -*- coding: utf-8 -*-
"""Tests of addendum 3, sections 3ai / 3aj (research/p3_pullback): no look-ahead on twin series (daily gate uses only daily bars closed before the chart bar opened; pivots are used only 3 bars
after they form), mirror symmetry, each zone / target / the 48-bar exit and the flag exit on hand-made bars, the signal window, first bar per leg. (3ak is not built: no M15 cell in the harness.)"""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_pb_numba")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from research.p3_pullback import pb  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_windows import windows as W  # noqa: E402


def rw(n, seed, drift=0.0, vol=1.0, start=100.0):
    rng = np.random.default_rng(seed)
    c = start + np.cumsum(rng.normal(drift, vol, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.2 * vol, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.4 * vol, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.4 * vol, n))
    return o, h, l, c


# ------------------------------------------------------------------------------------------ no look-ahead
def test_daily_gate_uses_only_daily_bars_closed_before_the_chart_bar_opened():
    n_d = 700
    o, h, l, c = rw(n_d, 1, drift=0.15)
    dt = (int(pd.Timestamp("2018-01-01").timestamp()) + np.arange(n_d) * 86400).astype(np.int64)
    tch = (dt[300] + np.arange(0, 86400 * 200, 3600)).astype(np.int64)              # H1 stamps from the start of daily bar 300
    kd = T.completed_index(tch, dt)
    ok = kd >= 0
    assert (dt[kd[ok]] + 86400 <= tch[ok]).all() and (dt[kd[ok] + 1] + 86400 > tch[ok]).all()     # last completed, and the next one is not
    g1 = pb.daily_gates(h, l, c)
    K = 450
    h2, l2, c2 = h.copy(), l.copy(), c.copy()
    h2[K + 1:] *= 3.0
    l2[K + 1:] *= 0.2
    c2[K + 1:] *= 1.7
    g2 = pb.daily_gates(h2, l2, c2)
    for name in ("GM", "GA"):
        for side in (0, 1):
            a = pb.gate_at_bars(g1[name][side], kd)
            b = pb.gate_at_bars(g2[name][side], kd)
            m = kd <= K                                                            # chart bars whose last completed daily bar is K or earlier
            assert m.sum() > 100
            np.testing.assert_array_equal(a[m], b[m])
    assert (kd > K).any() and any(not np.array_equal(pb.gate_at_bars(g1[nm][sd], kd), pb.gate_at_bars(g2[nm][sd], kd)) for nm in ("GM", "GA") for sd in (0, 1))   # the test can see a change


def test_pivots_are_used_only_three_bars_after_they_form():
    o, h, l, c = rw(3000, 2, vol=1.0)
    A = T.atr14(h, l, c)
    win = np.ones(len(c), bool)
    v1 = np.ones(len(c), bool)
    full = pb.candidates(o, h, l, c, A, win, v1, False)
    K = 1700
    o2, h2, l2, c2 = (x.copy() for x in (o, h, l, c))
    for x in (o2, h2, l2, c2):
        x[K + 1:] = x[K + 1:] * 1.5 + 7.0 * np.random.default_rng(5).normal(size=len(x) - K - 1)
    h2[K + 1:] = np.maximum(h2[K + 1:], np.maximum(o2[K + 1:], c2[K + 1:]))
    l2[K + 1:] = np.minimum(l2[K + 1:], np.minimum(o2[K + 1:], c2[K + 1:]))
    A2 = T.atr14(h2, l2, c2)
    cut = pb.candidates(o2, h2, l2, c2, A2, win, v1, False)
    m1, m2 = full["bar"] <= K, cut["bar"] <= K
    assert m1.sum() > 20
    for key in ("bar", "zone", "extreme", "target", "A", "vol1"):
        np.testing.assert_array_equal(full[key][m1], cut[key][m2])
    # a leg exists only from its confirmation bar: leg_k is 3 bars after the pivot bar whose high is H
    for k, Hv in zip(full["leg_k"], full["leg_H"]):
        assert h[k - 3] == Hv and (h[k - 6:k + 1] <= Hv).all()
    assert (full["bar"] >= full["leg_k"][full["leg"]]).all()


def test_mirror_symmetry_of_candidates_and_gates():
    o, h, l, c = rw(3000, 3, vol=1.0)
    A = T.atr14(h, l, c)
    win = np.random.default_rng(1).random(len(c)) < 0.6
    v1 = np.random.default_rng(2).random(len(c)) < 0.4
    up = pb.candidates(o, h, l, c, A, win, v1, False)
    dn = pb.candidates(-o, -l, -h, -c, A, win, v1, True)                           # short code on the mirrored series
    assert len(up["bar"]) > 50
    for key in ("leg", "bar", "zone", "A", "vol1"):
        np.testing.assert_array_equal(up[key], dn[key])
    np.testing.assert_allclose(dn["extreme"], -up["extreme"])
    np.testing.assert_allclose(dn["target"], -up["target"])
    assert (up["side"] == 1).all() and (dn["side"] == -1).all()
    # GA is symmetric under negation of the prices; the template GM on explicit trends
    _, hh, ll, cc = rw(800, 4, drift=0.1)
    ga_up, ga_dn = pb.daily_gates(hh, ll, cc)["GA"]
    gb_up, gb_dn = pb.daily_gates(-ll, -hh, -cc)["GA"]
    np.testing.assert_array_equal(ga_up, gb_dn)
    np.testing.assert_array_equal(ga_dn, gb_up)
    k = np.arange(500)
    cu = 100 * 1.004 ** k
    gu = pb.daily_gates(cu * 1.002, cu * 0.998, cu)["GM"]
    assert gu[0][-1] and not gu[1][-1]
    cd_ = 100 * 0.996 ** k
    gd = pb.daily_gates(cd_ * 1.002, cd_ * 0.998, cd_)["GM"]
    assert gd[1][-1] and not gd[0][-1]
    cu2 = cu.copy()
    cu2[-8:] *= np.linspace(0.97, 0.85, 8)                                          # a sharp drop: close below SMA50? only if far enough; make it explicit
    cu2[-1] = pd.Series(cu2).rolling(50).mean().iloc[-1] * 0.9
    assert not pb.daily_gates(cu2 * 1.002, cu2 * 0.998, cu2)["GM"][0][-1]            # close below SMA50 breaks the template


def test_signal_window_is_0700_to_1759_utc():
    m = np.array([419, 420, 1079, 1080])
    np.testing.assert_array_equal(W.in_window_minutes(m, pb.WIN_MIN), [False, True, True, False])
    t = int(pd.Timestamp("2020-01-06 10:00").timestamp())                          # winter: server UTC+2, so 10:00 server = 08:00 UTC
    assert W.utc_minute_of_day(np.array([t]))[0] == 8 * 60


# ------------------------------------------------------------------------------------------ zones, first bar per leg
def make_leg(depth: float, extra=None):
    """Hand-made H1 bars: flat base (ATR about 1), swing low L = 90, rally to a swing high H = 100, pullback to H - depth, a bullish bar closing near its high.
    Returns arrays and the index of the signal bar."""
    o, h, l, c = [], [], [], []

    def bar(op, hi, lo, cl):
        o.append(op); h.append(hi); l.append(lo); c.append(cl)
    for _ in range(24):
        bar(95.0, 95.5, 94.5, 95.0)
    bar(94.0, 94.2, 90.0, 91.0)                         # idx 24: swing low 90 (lowest of bars 21..27)
    for q in range(3):
        bar(91.0 + q, 92.5 + q, 90.8 + q, 92.0 + q)       # 25..27
    prev = 94.0
    for q in range(10):                                  # rally with small ranges up to 100 (idx 28..37)
        top = 95.0 + 0.5 * q
        bar(prev, top + 0.4, prev - 0.2, top)
        prev = top
    bar(99.0, 100.0, 98.8, 99.2)                         # idx 38: swing high 100 (highest of 35..41)
    for q in range(3):
        bar(99.0 - 0.3 * q, 99.4 - 0.3 * q, 98.4 - 0.3 * q, 98.8 - 0.3 * q)     # 39..41 (confirmation at 41)
    low = 100.0 - depth
    bar(98.0, 98.2, low, low + 0.1)                      # idx 42: bearish bar reaching the low of the pullback
    sig = len(o)
    bar(low + 0.1, low + 1.4, low + 0.05, low + 1.3)       # signal bar: bullish, body 1.2 > tails 0.15 + 0.1
    for q in range(12):
        bar(low + 1.3, low + 1.5, low + 1.1, low + 1.3)
    if extra:
        extra(o, h, l, c)
    return [np.array(x, float) for x in (o, h, l, c)], sig


@pytest.mark.parametrize("depth,zone", [(4.2, 1), (5.5, 2), (7.0, 3), (3.0, 0), (8.5, 0)])
def test_each_zone_on_hand_made_bars(depth, zone):
    (o, h, l, c), sig = make_leg(depth)
    A = T.atr14(h, l, c)
    cd = pb.candidates(o, h, l, c, A, np.ones(len(c), bool), np.ones(len(c), bool), False)
    assert len(cd["leg_k"]) == 1 and cd["leg_H"][0] == 100.0 and cd["leg_L"][0] == 90.0 and cd["leg_k"][0] == 41
    got = cd["zone"][cd["bar"] == sig]
    if zone == 0:
        assert len(got) == 0
    else:
        assert list(got) == [zone]
        i = int(np.nonzero(cd["bar"] == sig)[0][0])
        assert abs(cd["extreme"][i] - (100.0 - depth)) < 1e-12 and cd["target"][i] == 100.0
        r = depth / 10.0
        lo, hi = pb.ZONES[zone - 1]
        assert lo <= r < hi


def test_first_bar_per_leg_gate_and_volume_and_stop_target():
    def extra(o, h, l, c):                              # a second qualifying bullish bar later in the same leg, same zone
        o.append(95.4); h.append(96.7); l.append(95.35); c.append(96.6)
    (o, h, l, c), sig = make_leg(4.2, extra)
    n = len(c)
    A = T.atr14(h, l, c)
    cd = pb.candidates(o, h, l, c, A, np.ones(n, bool), np.ones(n, bool), False)
    assert (cd["bar"] == sig).sum() == 1 and (cd["bar"] == n - 1).sum() == 1
    empty = pb.candidates(o, h, l, c, A, np.ones(n, bool), np.ones(n, bool), True)           # nothing in the short direction
    allg = np.ones(n, bool)
    sg = pb.build_signals_ai(cd, empty, allg, allg, 1, "V0", "TH")
    assert list(sg["i"]) == [sig] and sg["side"][0] == 1
    assert abs(sg["sprice"][0] - (95.8 - 0.25 * A[sig])) < 1e-9 and sg["ntgt"][0] == 100.0 and sg["maxb"][0] == 48 and sg["tmode"][0] == 1
    sg2 = pb.build_signals_ai(cd, empty, allg, allg, 1, "V0", "T2")
    assert sg2["tmode"][0] == 2 and sg2["tval"][0] == 2.0
    nog = np.zeros(n, bool)
    assert len(pb.build_signals_ai(cd, empty, nog, nog, 1, "V0", "TH")["i"]) == 0            # the gate blocks it
    v = np.zeros(n, bool)
    v[n - 1] = True
    cdv = pb.candidates(o, h, l, c, A, np.ones(n, bool), v, False)
    assert list(pb.build_signals_ai(cdv, empty, allg, allg, 1, "V1", "TH")["i"]) == [n - 1]   # V1 uses up no leg: the first bar that qualifies for V1 is the later one
    assert pb.build_signals_ai(cd, empty, allg, allg, 2, "V0", "TH")["i"].size == 0          # no Z2 candidate


# ------------------------------------------------------------------------------------------ kernel on hand-made bars
def kbars(n=80):
    base = np.full(n, 100.0)
    return base.copy(), base + 0.5, base - 0.5, base.copy()


def run1(o, h, l, c, sg, flag=None, sp=0.0):
    n = len(o)
    return pb.run_pb(o, h, l, c, np.full(n, sp), np.ones(n, bool), np.zeros(n, bool) if flag is None else flag, sg)


def sig1(i, side, stop, tmode, tval, ntgt, a=2.0, maxb=48, xmode=0, sdist=np.nan):
    return {"i": np.array([i]), "side": np.array([side]), "sprice": np.array([stop]), "sdist": np.array([sdist]), "A": np.array([a]), "tmode": np.array([tmode]), "tval": np.array([tval]),
            "ntgt": np.array([ntgt]), "maxb": np.array([maxb]), "xmode": np.array([xmode])}


def test_targets_th_and_t2_stop_and_48_bar_exit():
    o, h, l, c = kbars()
    h[9] = 104.2                                                         # entry bar 6 at 100, stop 98 (2 R = 104 -> 2 R target hit in bar 9), TH 103 hit in bar 9 as well
    r = run1(o, h, l, c, sig1(5, 1, 98.0, 1, np.nan, 103.0))             # TH
    assert r["status"][0] == core.ST_OK and r["i_exit"][0] == 9 and r["reason"][0] == core.RS_TARGET and r["exit_px"][0] == 103.0
    r = run1(o, h, l, c, sig1(5, 1, 98.0, 2, 2.0, np.nan))               # T2: fill 100, dist 2, target 104
    assert r["exit_px"][0] == 104.0 and r["i_exit"][0] == 9
    l2 = l.copy(); l2[7] = 97.9
    r = run1(o, h, l2, c, sig1(5, 1, 98.0, 2, 2.0, np.nan))
    assert r["reason"][0] == core.RS_STOP and r["exit_px"][0] == 98.0 and r["i_exit"][0] == 7
    h3, l3 = h.copy(), l.copy(); h3[7] = 105.0; l3[7] = 97.0                # both in one bar: stop first
    r = run1(o, h3, l3, c, sig1(5, 1, 98.0, 2, 2.0, np.nan))
    assert r["reason"][0] == core.RS_STOP
    # time exit: entry bar 6, 48 bars -> last bar 53, exit at its close
    o, h, l, c = kbars()
    c4 = c.copy(); c4[53] = 100.7
    r = run1(o, h, l, c4, sig1(5, 1, 98.0, 2, 2.0, np.nan))
    assert r["i_exit"][0] == 53 and r["reason"][0] == core.RS_TIME and abs(r["exit_px"][0] - 100.7) < 1e-12
    c5 = c.copy(); c5[54] = 100.9
    assert run1(o, h, l, c5, sig1(5, 1, 98.0, 2, 2.0, np.nan))["i_exit"][0] == 53        # not 54
    # TH target already behind the fill: no trade
    assert run1(o, h, l, c, sig1(5, 1, 98.0, 1, np.nan, 99.5))["status"][0] == core.ST_BEHIND
    # short mirrors: stop above, target below
    l6 = l.copy(); l6[9] = 95.8
    r = run1(o, h, l6, c, sig1(5, -1, 102.0, 2, 2.0, np.nan))
    assert r["exit_px"][0] == 96.0 and r["i_exit"][0] == 9
    # long with spread: fill at the ask
    r = run1(o, h, l, c, sig1(5, 1, 98.0, 2, 2.0, np.nan), sp=0.1)
    assert abs(r["fill"][0] - 100.1) < 1e-12 and abs(r["dist"][0] - 2.1) < 1e-12


def test_flag_exit_at_next_open_and_fixed_distance_from_the_fill():
    o, h, l, c = kbars()
    o[20] = 101.3
    flag = np.zeros(len(o), bool)
    flag[19] = True                                                      # close below SMA50 at bar 19 -> exit at the open of bar 20
    r = run1(o, h, l, c, sig1(5, 1, np.nan, 2, 3.0, np.nan, a=1.0, maxb=10 ** 9, xmode=2, sdist=2.0), flag)
    assert r["status"][0] == core.ST_OK and r["i_exit"][0] == 20 and r["exit_px"][0] == 101.3 and abs(r["dist"][0] - 2.0) < 1e-12
    assert abs(r["stop0"][0] - 98.0) < 1e-12 and abs(r["tgt_px"][0] - 106.0) < 1e-12
    flag2 = np.zeros(len(o), bool)
    r = run1(o, h, l, c, sig1(5, 1, np.nan, 2, 3.0, np.nan, a=1.0, maxb=10 ** 9, xmode=2, sdist=2.0), flag2)
    assert r["status"][0] == core.ST_INCOMPLETE                         # no flag and no stop or target before the data ends
    h2 = h.copy(); h2[12] = 106.5
    r = run1(o, h2, l, c, sig1(5, 1, np.nan, 2, 3.0, np.nan, a=1.0, maxb=10 ** 9, xmode=2, sdist=2.0), flag2)
    assert r["reason"][0] == core.RS_TARGET and r["exit_px"][0] == 106.0
    o3 = o.copy(); o3[9] = 97.0                                          # gap through the stop at the open: exit at that open
    r = run1(o3, h, l, c, sig1(5, 1, np.nan, 2, 3.0, np.nan, a=1.0, maxb=10 ** 9, xmode=2, sdist=2.0), flag2)
    assert r["reason"][0] == core.RS_GAP and r["exit_px"][0] == 97.0


def test_aj_signal_rules():
    n = 120
    o, h, l, c = rw(n, 9, drift=0.0, vol=0.3)
    c[:] = 100.0 + np.sin(np.arange(n)) * 0.2
    h[:] = c + 0.3
    l[:] = c - 0.3
    c[60] = 101.5; h[60] = 101.7                                         # close above the 20-bar highest high
    A = T.atr14(h, l, c)
    tv = np.full(n, 100.0); tv[60] = 200.0
    gm = np.ones(n, bool)
    sg = pb.build_signals_aj(h, c, tv, A, gm, "NG", "V0")
    assert 60 in list(sg["i"]) and (sg["side"] == 1).all() and np.allclose(sg["sdist"], 2.0 * A[sg["i"]]) and (sg["tval"] == 3.0).all() and (sg["xmode"] == 2).all()
    assert list(pb.build_signals_aj(h, c, tv, A, gm, "NG", "V1")["i"]) == [60]                # volume above 1.5 x the mean of the 20 bars before
    tv2 = tv.copy(); tv2[60] = 140.0
    assert 60 not in list(pb.build_signals_aj(h, c, tv2, A, gm, "NG", "V1")["i"])
    gm2 = gm.copy(); gm2[60] = False
    assert 60 not in list(pb.build_signals_aj(h, c, tv, A, gm2, "GM", "V0")["i"])
    cc = np.r_[np.full(60, 100.0), np.full(10, 90.0)]
    fl = pb.exit_flag_aj(np.r_[np.full(60, 100.0), np.full(10, 90.0)])
    assert not fl[:55].any() and fl[69]                                                         # needs 50 bars; flagged once below the SMA50
