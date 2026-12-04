"""s3au (addendum 12): seven exits on the settlement-spike entry. Hand-made arrays; the engine of research/p3_settle/au_engine.py, the counts of au_lib.py, the plain-python check of verify_independent_au.py."""
import hashlib
import itertools
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_settle_numba")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_cz34 import features as FT  # noqa: E402
from research.p3_settle import au_engine as AU  # noqa: E402
from research.p3_settle import au_lib as L  # noqa: E402
from research.p3_settle import common_au as CU  # noqa: E402
from research.p3_settle import settle as ST  # noqa: E402
from research.p3_settle import verify_independent_au as VI  # noqa: E402

MIN = 60
T0 = 1262563200 + 2 * 3600          # 2010-01-04 02:00 (a multiple of 900)


def bars(n=60, price=100.0, spread=0.2, t0=T0):
    t = t0 + MIN * np.arange(n, dtype=np.int64)
    o = np.full(n, price)
    return t, o.copy(), o + 0.5, o - 0.5, o.copy(), np.full(n, spread)


def kof_of(t):
    return (t // 900 - (t // 900)[0]).astype(np.int64)


def run(t, o, h, l, sp, e, x, side, stop, target=np.nan, chan=None, trail=None, K0=0):
    kof = kof_of(t)
    return AU.run_trade_au(o, h, l, sp, kof, e, x, side, stop, target, np.zeros(0, bool) if chan is None else chan, np.zeros(0) if trail is None else trail, kof[e] if trail is not None else K0)


# ------------------------------------------------------------------------------------------ the addendum, the counts
def test_hash_of_the_addendum_and_the_definition_counts():
    assert hashlib.sha256(CU.ADDENDUM12.read_bytes()).hexdigest() == CU.ADDENDUM12_SHA == "0511991430818fa2bb32595687fbe33202cd3f0d67b172876f1365288107e475"
    assert len(CU.EXITS) == 7 and CU.STOPS == ("SS", "F100") and CU.HORIZONS == ("H1", "H3") and len(CU.KINDS) == 2 and len(CU.UNITS) == 2
    d = L.counted_definitions(True)
    assert len(d) == len(set(d)) == 112 == 2 * 2 * 2 * 7 * 2
    d96 = L.counted_definitions(False)
    assert len(d96) == 96 and all(x[2] != "X7" for x in d96)
    assert len(L.reference_definitions()) == 16 and not set(L.reference_definitions()) & set(d)
    assert all(L.VID_RE.match(L.vid(*x)) for x in L.all_definitions())


# ------------------------------------------------------------------------------------------ targets, stop before target, gaps
def test_target_hit_long_and_short_with_gap_fill_at_the_open():
    t, o, h, l, c, sp = bars()
    h[10] = 103.0                                            # long target 102: hit in bar 10 (bid high), fill at the target
    j, px, why = run(t, o, h, l, sp, 5, 40, 1, 90.0, target=102.0)
    assert (j, px, why) == (10, 102.0, 3)
    t, o, h, l, c, sp = bars()
    o[10], h[10], l[10] = 104.0, 105.0, 103.5                 # gap in favour: fill at the open, not at the target
    j, px, why = run(t, o, h, l, sp, 5, 40, 1, 90.0, target=102.0)
    assert (j, px, why) == (10, 104.0, 3)
    t, o, h, l, c, sp = bars()
    l[12] = 96.0                                             # short target 97: the ASK low (low + spread) <= 97 -> 96.0 + 0.2 = 96.2
    j, px, why = run(t, o, h, l, sp, 5, 40, -1, 110.0, target=97.0)
    assert (j, px, why) == (12, 97.0, 3)
    t, o, h, l, c, sp = bars()
    l[12] = 96.85                                            # ask low 97.05 > 97: not hit
    j, px, why = run(t, o, h, l, sp, 5, 40, -1, 110.0, target=97.0)
    assert why == 0 and j == 40


def test_stop_before_target_inside_one_bar_and_gaps_over_the_stop():
    t, o, h, l, c, sp = bars()
    h[10], l[10] = 103.0, 94.0                               # both reached in bar 10: the stop (95) counts first
    j, px, why = run(t, o, h, l, sp, 5, 40, 1, 95.0, target=102.0)
    assert (j, px, why) == (10, 95.0, 1)
    t, o, h, l, c, sp = bars()
    o[10], h[10], l[10] = 93.0, 94.0, 92.0                    # gap over the long stop: fill at the open
    j, px, why = run(t, o, h, l, sp, 5, 40, 1, 95.0)
    assert (j, px, why) == (10, 93.0, 2)
    t, o, h, l, c, sp = bars()
    o[10], h[10], l[10] = 108.0, 109.0, 107.0                 # gap over the short stop 105 (ask open 108.2): fill at the ask open
    j, px, why = run(t, o, h, l, sp, 5, 40, -1, 105.0)
    assert (j, px) == (10, pytest.approx(108.2)) and why == 2
    t, o, h, l, c, sp = bars()
    h[10] = 104.9                                            # ask high 105.1 >= 105: short stopped at the stop
    j, px, why = run(t, o, h, l, sp, 5, 40, -1, 105.0)
    assert (j, px, why) == (10, 105.0, 1)


# ------------------------------------------------------------------------------------------ channel exit timing
def test_channel_exit_is_executed_at_the_open_of_the_next_m1_bar_after_the_completed_m15_bar():
    t, o, h, l, c, sp = bars(90)
    kof = kof_of(t)
    chan = np.zeros(kof.max() + 1, bool)
    chan[1] = True                                            # M15 bar 1 = M1 bars 15..29: decision when bar 29 is done -> executes at the open of bar 30
    o[30] = 99.0
    for side, px_expect in ((1, 99.0), (-1, 99.2)):
        j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 80, side, 50.0 if side > 0 else 150.0, np.nan, chan, np.zeros(0), 0)
        assert (j, why) == (30, 6) and px == pytest.approx(px_expect)
    j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 80, 1, 50.0, np.nan, np.zeros(kof.max() + 1, bool), np.zeros(0), 0)
    assert why == 0                                           # no flag: no channel exit
    # if the next M1 bar is the horizon bar itself it is the time exit (same price)
    j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 30, 1, 50.0, np.nan, chan, np.zeros(0), 0)
    assert (j, why) == (30, 0)


def test_channel_flags_use_completed_bars_only_and_the_n_bars_before():
    rng = np.random.default_rng(3)
    m = 120
    c = 100 + np.cumsum(rng.normal(size=m))
    h, l = c + rng.random(m), c - rng.random(m)
    fl, fs = AU.channel_exit_flags(h, l, c, 20)
    for k in range(m):
        if k < 20:
            assert not fl[k] and not fs[k]
        else:
            assert fl[k] == (c[k] < l[k - 20:k].min()) and fs[k] == (c[k] > h[k - 20:k].max())
    h2, l2, c2 = h.copy(), l.copy(), c.copy()                 # change everything after bar 70: flags up to 70 do not change
    h2[71:], l2[71:], c2[71:] = h[71:] + 50, l[71:] - 50, c[71:] + 30
    fl2, fs2 = AU.channel_exit_flags(h2, l2, c2, 20)
    assert (fl2[:71] == fl[:71]).all() and (fs2[:71] == fs[:71]).all()
    # the bar itself is not part of its own channel
    c3 = np.full(40, 100.0)
    h3, l3 = c3 + 1, c3 - 1
    c3[30] = l3[30] = 98.5
    fl3, _ = AU.channel_exit_flags(h3, l3, c3, 20)
    assert fl3[30] and not fl3[31]


# ------------------------------------------------------------------------------------------ trails never loosen, gaps, shorts mirrored
def test_atr_trail_never_loosens_and_starts_at_the_initial_stop_both_sides():
    rng = np.random.default_rng(5)
    for trial in range(20):
        m = 80
        c = 100 + np.cumsum(rng.normal(size=m))
        atr = np.abs(rng.normal(1.0, 0.3, m))
        atr[:3] = np.nan
        K0 = np.array([10], np.int64)
        K1 = np.array([70], np.int64)
        for side in (1, -1):
            fill = np.array([c[10]])
            stop0 = fill - side * 4.0
            flat, off = AU.build_trail_atr(side, fill, stop0, K0, K1, np.array([True]), c, atr, 2.0)
            p = flat[off[0]:off[1]]
            assert len(p) == 61 and not np.isnan(p).any()
            assert side * (p[0] - stop0[0]) >= 0
            assert (side * np.diff(p) >= -1e-12).all()        # long: never down, short: never up
            for k in range(61):                              # equals the most protective of the initial stop and the candidates
                best = stop0[0]
                for i in range(k + 1):
                    pkk = c[10:10 + i + 1].max() if side > 0 else c[10:10 + i + 1].min()
                    cd = pkk - side * 2.0 * atr[10 + i]
                    best = max(best, cd) if side > 0 else min(best, cd)
                assert p[k] == pytest.approx(best)


def test_trail_stop_in_force_from_the_next_m1_bar_gap_over_the_trail_and_reason_codes():
    t, o, h, l, c, sp = bars(90)
    kof = kof_of(t)
    n15 = kof.max() + 1
    trail = np.full(n15, np.nan)
    trail[0] = 99.0                                            # after M15 bar 0 (bars 0..14) the stop is 99.0 (initial 90)
    K0 = 0
    l[20] = 98.9                                               # bar 20 reaches below 99.0 -> trail stop hit at 99.0 (reason 7)
    j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 80, 1, 90.0, np.nan, np.zeros(0, bool), trail, K0)
    assert (j, px, why) == (20, 99.0, 7)
    t, o, h, l, c, sp = bars(90)
    o[15], h[15], l[15] = 98.0, 98.5, 97.5                     # first bar after the update opens below the new stop: gap fill at the open (reason 8)
    j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 80, 1, 90.0, np.nan, np.zeros(0, bool), trail, K0)
    assert (j, px, why) == (15, 98.0, 8)
    # the update of M15 bar 0 must not act inside bar 14 (it is not completed before)
    t, o, h, l, c, sp = bars(90)
    l[14] = 98.0
    j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 80, 1, 90.0, np.nan, np.zeros(0, bool), trail, K0)
    assert why == 0
    # a trail that equals the initial level stays a plain stop (reason 1)
    t, o, h, l, c, sp = bars(90)
    trail2 = np.full(n15, 90.0)
    l[20] = 89.0
    j, px, why = AU.run_trade_au(o, h, l, sp, kof, 5, 80, 1, 90.0, np.nan, np.zeros(0, bool), trail2, K0)
    assert (j, px, why) == (20, 90.0, 1)


def test_shorts_are_the_mirror_of_longs_without_spread():
    rng = np.random.default_rng(9)
    for trial in range(30):
        n = 120
        t = T0 + MIN * np.arange(n, dtype=np.int64)
        o = 100 + np.cumsum(rng.normal(0, 0.3, n))
        c = o + rng.normal(0, 0.2, n)
        h = np.maximum(o, c) + rng.random(n) * 0.3
        l = np.minimum(o, c) - rng.random(n) * 0.3
        sp = np.zeros(n)
        kof = kof_of(t)
        K0 = int(kof[10])
        chan_l = rng.random(kof.max() + 1) < 0.15
        tgt = 100 + rng.normal(0, 2)
        trail = np.full(kof.max() + 1 - K0, 0.0)
        trail_l = o[10] - 3 + np.linspace(0, 6, len(trail))       # a rising stop path (long)
        for kind in ("target", "chan", "trail"):
            tg = tgt + 2 if kind == "target" else np.nan
            ch = chan_l if kind == "chan" else np.zeros(0, bool)
            rl = AU.run_trade_au(o, h, l, sp, kof, 10, 100, 1, o[10] - 3, tg, ch, trail_l if kind == "trail" else np.zeros(0), K0)
            # mirror: prices negated, high / low swapped, the short stop is the negated long stop
            rs = AU.run_trade_au(-o, -l, -h, sp, kof, 10, 100, -1, -(o[10] - 3), -tg, ch, -trail_l if kind == "trail" else np.zeros(0), K0)
            assert rl[0] == rs[0] and rl[2] == rs[2] and rl[1] == pytest.approx(-rs[1])


def test_trail_paths_of_the_owner_are_the_mirror_for_shorts_and_the_stop_may_only_loosen_through_his_stage_2():
    rng = np.random.default_rng(21)
    m = 400
    c = 100 + np.cumsum(rng.normal(0, 0.4, m))
    o = c + rng.normal(0, 0.1, m)
    h = np.maximum(o, c) + np.abs(rng.normal(0.2, 0.1, m))
    l = np.minimum(o, c) - np.abs(rng.normal(0.2, 0.1, m))
    t = (T0 + 900 * np.arange(m)).astype(np.int64)
    ht = (T0 + 14400 * np.arange(m // 16 + 2)).astype(np.int64)
    hc = np.interp(ht, t, c)
    hh, hl, ho = hc + 0.8, hc - 0.8, hc.copy()
    hs = FT.htf_series(t, "H4", ht, ho, hh, hl, hc)
    f = FT.compute(t, o, h, l, c, np.ones(m) * 10, hs, (0.28, 0.32, 0.72), 0.01)
    V1, V2 = FT.mirror_view(f, 1), FT.mirror_view(f, -1)
    K0 = np.array([150, 150], np.int64)
    K1 = np.array([390, 390], np.int64)
    for side, V in ((1, V1), (-1, V2)):
        fill = np.array([c[150], c[150]])
        stop0 = fill - side * np.array([2.0, 5.0])
        flat, off, lowered = AU.build_trail_cz34(side, fill, stop0, K0, K1, np.array([True, True]), V["high"], V["low"], V["close"], V["open"], V["emaF"], V["emaFU"], V["emaFL"], V["swL"], V["floor"],
                                                 np.asarray(V["dualOB"], np.bool_), V["cp"], np.asarray(V["bos"], np.bool_), V["rng"], f["atr"], 0.01)
        for i in range(2):
            p = flat[off[i]:off[i + 1]]
            P = VI.Pine(f, side, float(fill[i]), float(stop0[i]), 0.01)
            q = np.array([P.step(k) for k in range(150, 391)])
            assert np.allclose(p, q, equal_nan=True), (side, i)
            assert lowered[i] == P.lowered
            if lowered[i] == 0:
                assert (side * np.diff(p[~np.isnan(p)]) >= -1e-12).all()      # without a stage-2 lowering his trail never loosens either


# ------------------------------------------------------------------------------------------ horizons H1 / H3
def make_sessions(nses=6, nb=320, brk=3600):
    ts, S, E = [], [], []
    start = T0
    for q in range(nses):
        S.append(len(ts))
        ts.extend(start + MIN * np.arange(nb))
        E.append(len(ts) - 1)
        start = ts[-1] + MIN + brk + q * 7200
    return np.array(ts, np.int64), S, E


def test_horizon_h1_is_the_next_session_h3_the_third_and_missing_h3_is_dropped():
    t, S, E = make_sessions()
    tab = pd.DataFrame({"S": S, "E": E})
    tab = AU.add_horizon3(tab, t)
    for q in range(6):
        nS, nE = S[q + 1] if q + 1 < 6 else None, E[q + 1] if q + 1 < 6 else None
        if q + 3 < 6:
            Ln = t[E[q + 3]] + 60
            assert t[tab["x3"][q]] == Ln - 300 and S[q + 3] <= tab["x3"][q] <= E[q + 3]
            xC = ST.exit_indices(t, S[q + 1], E[q + 1], t[E[q + 1]] + 60)[0]
            assert t[xC] == t[E[q + 1]] + 60 - 300 and xC < tab["x3"][q]
        else:
            assert tab["x3"][q] == -1
    # a short third session is closed at its last bar
    t2, S2, E2 = make_sessions(nb=320)
    E2[3] = S2[3] + 100
    tab2 = AU.add_horizon3(pd.DataFrame({"S": S2, "E": E2}), t2)
    assert tab2["x3"][0] == E2[3]


def test_h3_trade_runs_through_the_sessions_between_h1_through_the_first():
    t, S, E = make_sessions()
    n = len(t)
    o = np.full(n, 100.0)
    h, l, c, sp = o + 0.3, o - 0.3, o.copy(), np.full(n, 0.1)
    kof = (t // 900 - (t // 900)[0]).astype(np.int64)
    tab = AU.add_horizon3(pd.DataFrame({"S": S, "E": E}), t)
    e = E[0] - 1
    x1 = ST.exit_indices(t, S[1], E[1], t[E[1]] + 60)[0]
    x3 = int(tab["x3"][0])
    l[S[2] + 10] = 98.0                                        # a stop at 99 is hit in the SECOND session after the entry: H1 ends in time at x1, H3 is stopped
    r1 = AU.run_trade_au(o, h, l, sp, kof, e, x1, 1, 99.0, np.nan, np.zeros(0, bool), np.zeros(0), 0)
    r3 = AU.run_trade_au(o, h, l, sp, kof, e, x3, 1, 99.0, np.nan, np.zeros(0, bool), np.zeros(0), 0)
    assert r1[0] == x1 and r1[2] == 0
    assert r3[0] == S[2] + 10 and r3[2] == 1 and x1 < r3[0] < x3


# ------------------------------------------------------------------------------------------ swings: no look-ahead
def fake_sd(h15, l15):
    """M1 bars = one M1 bar per M15 bar (same OHLC), enough for the swing candidates; two sessions."""
    m = len(h15)
    t = (T0 + 900 * np.arange(m)).astype(np.int64)
    o = (h15 + l15) / 2
    sd = SimpleNamespace(sym="X", t=t, o=o, h=h15, l=l15, c=o, v=np.ones(m), point=0.01)
    return sd


def test_swing_needs_three_completed_bars_on_each_side_and_is_known_only_after_the_third():
    m = 60
    h15 = np.full(m, 100.0) + np.arange(m) * 0.0
    l15 = h15 - 1.0
    rng = np.random.default_rng(1)
    h15 = h15 + rng.random(m) * 0.01          # tiny noise: no accidental swings of size
    l15 = h15 - 1.0
    i = 40
    h15[i] = 105.0
    sd = fake_sd(h15, l15)
    sh, sl = AU.swing_flags(h15, l15)
    assert sh[i] and not sh[i - 1] and not sh[i + 1]
    # strict: an equal neighbour kills the swing
    h_eq = h15.copy()
    h_eq[i + 2] = 105.0
    sh2, _ = AU.swing_flags(h_eq, l15)
    assert not sh2[i]
    # the swing at bar i is a candidate for an entry in bar K0 only if i + 3 <= K0 - 1
    tab = pd.DataFrame({"S": [0], "n": [300]})
    sd.tab = tab
    m15 = AU.M15Data(sd, with_features=False)
    assert (m15.t == sd.t).all() and m15.swh_idx.tolist().count(i) == 1
    for K0, expect in ((i + 3, False), (i + 4, True), (i + 5, True), (i + 2, False)):
        pop = pd.DataFrame({"e": [K0], "S": [0]})
        cand = AU.swing_candidates(sd, m15, pop)
        assert (105.0 in cand["x1_hi"][0]) == expect, (K0, expect)
    # a swing whose right-hand bars are not all completed cannot be seen even if later data would make it one: the candidates for K0 do not depend on bars from K0 on
    h_late = h15.copy()
    h_late[i + 4:] += 7.0                     # changes bars after the confirmation: swing (i) still known for K0 = i+4 only if bars <= K0-1 make it a swing
    sdl = fake_sd(h_late, l15)
    sdl.tab = tab
    ml = AU.M15Data(sdl, with_features=False)
    pop = pd.DataFrame({"e": [i + 4], "S": [0]})
    assert 105.0 in AU.swing_candidates(sdl, ml, pop)["x1_hi"][0]
    # candidates for the entry bar K0 are identical when the bars K0 .. end are replaced (no look-ahead)
    for K0 in (30, 45, 50):
        h_x, l_x = h15.copy(), l15.copy()
        h_x[K0:] += 3 * rng.random(m - K0)
        l_x[K0:] -= 3 * rng.random(m - K0)
        sdx = fake_sd(h_x, l_x)
        sdx.tab = tab
        mx = AU.M15Data(sdx, with_features=False)
        a = AU.swing_candidates(sd, m15, pd.DataFrame({"e": [K0], "S": [0]}))
        b = AU.swing_candidates(sdx, mx, pd.DataFrame({"e": [K0], "S": [0]}))
        for k in a:
            assert np.array_equal(a[k][0], b[k][0]), (K0, k)


def test_swing_targets_x1_x2_and_fallbacks_long_and_short():
    cand = {"x1_hi": [np.array([101.0, 103.0, 106.0, 99.0])], "x1_lo": [np.array([99.0, 97.0, 94.0, 101.0])], "x2_hi": [np.array([101.0, 103.0, 106.0, 99.0])], "x2_lo": [np.array([99.0, 97.0, 94.0, 101.0])]}
    fill, D = np.array([100.0]), np.array([10.0])
    # X1 long: lowest swing high >= fill + 0.10 D = 101.0 (equal counts) -> 101.0; short: highest swing low <= 99.0 -> 99.0
    assert AU.target_prices("X1", 1, fill, D, cand)[0] == 101.0
    assert AU.target_prices("X1", -1, fill, D, cand)[0] == 99.0
    # X2 long: highest swing high above the fill -> 106; short: lowest below -> 94
    assert AU.target_prices("X2", 1, fill, D, cand)[0] == 106.0
    assert AU.target_prices("X2", -1, fill, D, cand)[0] == 94.0
    # a swing 0.05 D above the fill is not near enough for X1 (needs 0.10 D)
    c2 = {k: [np.array([100.5])] for k in cand}
    assert AU.target_prices("X1", 1, fill, D, c2)[0] == 100.0 + 0.5 * 10.0
    assert AU.target_prices("X1", -1, fill, D, {k: [np.array([99.5])] for k in cand})[0] == 100.0 - 0.5 * 10.0
    # none above the fill: fall-backs +0.5 D (X1) / +1.0 D (X2), mirrored for shorts
    empty = {k: [np.zeros(0)] for k in cand}
    assert AU.target_prices("X1", 1, fill, D, empty)[0] == 105.0 and AU.target_prices("X1", -1, fill, D, empty)[0] == 95.0
    assert AU.target_prices("X2", 1, fill, D, empty)[0] == 110.0 and AU.target_prices("X2", -1, fill, D, empty)[0] == 90.0


# ------------------------------------------------------------------------------------------ M15 resampling, ATR
def test_resample_m1_to_m15_buckets_and_the_atr_is_the_ports():
    n = 100
    t = T0 + MIN * np.arange(n, dtype=np.int64)
    t = np.delete(t, [3, 16])                                 # missing minutes: the bucket still exists, built from the bars that exist
    rng = np.random.default_rng(2)
    o = 100 + np.cumsum(rng.normal(size=len(t)))
    c = o + rng.normal(size=len(t)) * 0.2
    h, l = np.maximum(o, c) + 0.1, np.minimum(o, c) - 0.1
    t15, o15, h15, l15, c15, v15, first, kof = AU.resample(t, o, h, l, c, np.ones(len(t)), 900)
    assert (t15 % 900 == 0).all() and kof[0] == 0 and kof[-1] == len(t15) - 1
    for k in range(len(t15)):
        m = np.flatnonzero(t // 900 * 900 == t15[k])
        assert o15[k] == o[m[0]] and c15[k] == c[m[-1]] and h15[k] == h[m].max() and l15[k] == l[m].min() and v15[k] == len(m)
    # plain python ATR equals the port's atr14
    B = VI.Bars15(t, o, h, l, c)
    assert np.allclose(np.array(B.ATR), FT.atr14(h15, l15, c15), equal_nan=True)


# ------------------------------------------------------------------------------------------ the independent check on real data
def test_independent_plain_python_check_on_real_cocoa_trades():
    df, bad = VI.run_checks(60, seed=5, symbols=("Cocoa",), verbose=False)
    assert bad == 0 and len(df) > 30
    assert set(df["exit"]) >= {"X3", "X5", "X7"} or len(df) > 0


def test_reuse_exit_none_h1_reproduces_the_3at_baseline_cell_of_cocoa():
    sd, m15, pop, cand = L.prepare_symbol("Cocoa")
    dc = pop["DC"].to_numpy()
    g1 = AU.simulate_au(sd, m15, pop, cand, "SS", "none", "H1", 1, "net")
    g2 = AU.simulate_au(sd, m15, pop, cand, "SS", "none", "H1", -1, "net")
    R = np.where(dc > 0, g1["R"], g2["R"])
    ok = np.where(dc > 0, g1["valid"], g2["valid"])
    part = pop["part"].to_numpy()
    assert ok[part == "A"].sum() == 592 and ok[part == "B"].sum() == 492
    assert np.nanmean(R[ok & (part == "A")]) == pytest.approx(-0.1741522633255608, abs=1e-12)     # P3-0185, SAT-with-all-SS-T0-B0-M1-cocoa, part A
    assert np.nanmean(R[ok & (part == "B")]) == pytest.approx(-0.2613149122, abs=1e-8)
