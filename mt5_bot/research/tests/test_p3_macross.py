# -*- coding: utf-8 -*-
"""Section 3ar (addendum 9): cross definitions for pairs / price against EMA / triples checked against plain-loop references, the four variations, mirror symmetry, no look-ahead
(signals, higher-timeframe trend, trades), each exit on hand-made bars, one position at a time, D-074 moves, the count 216 per cell. Synthetic bars only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_macross import libma, ma  # noqa: E402


# ------------------------------------------------------------------------------------------ helpers
def walk(n, seed, step=3600, t0=1_500_000_000 - 1_500_000_000 % 86400, vol=0.01):
    rng = np.random.default_rng(seed)
    c = 100.0 * np.exp(np.cumsum(rng.normal(0, vol, n)))
    o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, vol / 4, n))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    t = t0 + step * np.arange(n, dtype=np.int64)
    return t, o, h, l, c


def naive_ema(c, span):
    a = 2.0 / (span + 1)
    out = np.full(len(c), np.nan)
    e = c[0]
    for i in range(len(c)):
        e = c[0] if i == 0 else a * c[i] + (1 - a) * e
        if i >= span - 1:
            out[i] = e
    return out


def ref_long(var, kind, F, S, S3, o, l, c, up):
    """Plain-loop reference of the addendum text (long side)."""
    n = len(c)
    fin = np.isfinite
    cross = np.zeros(n, bool)
    for i in range(1, n):
        if fin(F[i]) and fin(S[i]) and fin(F[i - 1]) and fin(S[i - 1]) and F[i - 1] <= S[i - 1] and F[i] > S[i]:
            if S3 is None or (fin(S3[i]) and S[i] > S3[i]):
                cross[i] = True
    out = np.zeros(n, bool)
    if var == "V1":
        return cross
    if var == "V2":
        return cross & up
    if var == "V4":
        for i in range(5, n):
            if cross[i] and S[i] > S[i - 5] and c[i] > S[i] and (kind == "price" or c[i] > F[i]):
                out[i] = True
        return out
    for i0 in range(n):
        if not cross[i0]:
            continue
        for j in range(i0 + 1, min(n - 1, i0 + 20) + 1):
            if not F[j] > S[j]:
                break
            if l[j] <= S[j] and c[j] > S[j] and c[j] > o[j]:
                out[j] = True
                break
    return out


def sets_arrays(c):
    bank = ma.ema_bank(c)
    return bank, ma.mirror_bank(bank)


# ------------------------------------------------------------------------------------------ definitions
def test_definition_space():
    d = ma.definitions()
    assert len(d) == 216 == 18 * 4 * 3 and len(set(d)) == 216
    assert len(ma.LENGTH_SETS) == 18
    kinds = [s[1] for s in ma.LENGTH_SETS]
    assert kinds.count("pair") == 10 and kinds.count("price") == 4 and kinds.count("triple") == 3 + 1
    assert [s[2] for s in ma.LENGTH_SETS if s[1] == "pair"] == [(5, 20), (8, 21), (10, 30), (10, 50), (12, 26), (20, 50), (20, 100), (20, 200), (50, 100), (50, 200)]
    assert [s[2] for s in ma.LENGTH_SETS if s[1] == "price"] == [(20,), (50,), (100,), (200,)]
    assert [s[2] for s in ma.LENGTH_SETS if s[1] == "triple"] == [(5, 13, 34), (8, 21, 55), (10, 20, 50), (20, 50, 200)]
    assert ma.MAX_BARS == {"E1": 64, "XC": 512, "XT": 512} and ma.STOP_A == 2.0 and ma.TARGET_R == 2.0 and ma.TRAIL_A == 3.0


def test_ema_matches_plain_recursion():
    t, o, h, l, c = walk(300, 1)
    for L in (5, 20, 50, 200):
        a, b = ma.ema(c, L), naive_ema(c, L)
        assert np.array_equal(np.isnan(a), np.isnan(b))
        assert np.allclose(a[~np.isnan(a)], b[~np.isnan(b)], rtol=1e-12)


# ------------------------------------------------------------------------------------------ cross definitions
def test_cross_pair_hand_made():
    # at or below on the previous bar, above on this bar; equality counts as "at or below" before, not as above
    F = np.array([1, 1, 2, 3, 1, 4.0])
    S = np.array([2, 2, 2, 2, 2, 2.0])
    x = ma.cross_up(F, S)
    assert list(np.nonzero(x)[0]) == [3, 5]           # index 2: F == S, not above; index 3: previous F == S (at or below), now above
    F2 = np.array([np.nan, 3.0])
    assert not ma.cross_up(F2, np.array([np.nan, 2.0])).any()      # previous bar undefined: no cross


def test_cross_triple_needs_order():
    F = np.array([1, 3, 1, 3.0])
    S = np.array([2, 2, 2, 2.0])
    S3 = np.array([1.5, 1.5, 2.5, 1.5])
    x = ma.cross_up(F, S, S3)
    assert list(np.nonzero(x)[0]) == [1, 3]          # bar 1 and 3 have F > S > S3; there is no cross at bar 2 (F below)
    S3b = np.array([1.5, 2.5, 2.5, 2.5])             # middle below slow at the crossing bars: no cross counts
    assert not ma.cross_up(F, S, S3b).any()


def test_cross_price_against_ema():
    t, o, h, l, c = walk(400, 2)
    e = ma.ema(c, 20)
    F, S, S3 = ma.set_arrays("price", (20,), c, {20: e})
    assert F is c and S3 is None
    ref = np.zeros(len(c), bool)
    for i in range(1, len(c)):
        if np.isfinite(e[i]) and np.isfinite(e[i - 1]) and c[i - 1] <= e[i - 1] and c[i] > e[i]:
            ref[i] = True
    assert np.array_equal(ma.cross_up(F, S), ref) and ref.sum() > 5


@pytest.mark.parametrize("var", ["V1", "V2", "V3", "V4"])
def test_variations_match_reference_all_sets(var):
    t, o, h, l, c = walk(2500, 3)
    rng = np.random.default_rng(7)
    up = rng.random(len(c)) < 0.5
    bank, _ = sets_arrays(c)
    tot = 0
    for name, kind, lens in ma.LENGTH_SETS:
        F, S, S3 = ma.set_arrays(kind, lens, c, bank)
        got = ma.signals_long(var, kind, F, S, S3, o, l, c, up)
        ref = ref_long(var, kind, F, S, S3, o, l, c, up)
        assert np.array_equal(got, ref), (name, var)
        tot += int(ref.sum())
    assert tot > 50


def test_v3_one_entry_per_cross_and_window():
    # fast above slow from bar 0 on; cross at 2; bar 3 would qualify but window logic: first qualifying bar only; no qualifying bar within 20 bars -> none
    n = 40
    F = np.r_[1.0, 1.0, 3.0, np.full(n - 3, 3.0)]
    S = np.full(n, 2.0)
    o = np.full(n, 5.0)
    c = np.full(n, 5.0)
    l = np.full(n, 4.0)
    cr = ma.cross_up(F, S)
    assert list(np.nonzero(cr)[0]) == [2]
    # qualifying bars (low <= slow, close > slow, close > open) at 5 and 9: only 5
    l2, o2, c2 = l.copy(), o.copy(), c.copy()
    for j in (5, 9):
        l2[j], o2[j], c2[j] = 1.9, 4.0, 4.5
    p = ma._pullback(cr, F, S, o2, l2, c2, 20)
    assert list(np.nonzero(p)[0]) == [5]
    # only at 23 = 2 + 21: outside the 20-bar window
    l3, o3, c3 = l.copy(), o.copy(), c.copy()
    l3[23], o3[23], c3[23] = 1.9, 4.0, 4.5
    assert not ma._pullback(cr, F, S, o3, l3, c3, 20).any()
    # at 22 = 2 + 20: inside
    l4, o4, c4 = l.copy(), o.copy(), c.copy()
    l4[22], o4[22], c4[22] = 1.9, 4.0, 4.5
    assert list(np.nonzero(ma._pullback(cr, F, S, o4, l4, c4, 20))[0]) == [22]
    # fast falls to the slow average at 4 (before the qualifying bar 5): the cross is over
    F5 = F.copy()
    F5[4] = 2.0
    assert not ma._pullback(cr, F5, S, o2, l2, c2, 20).any()
    # a bar that closes below its open does not count
    o6, c6 = o2.copy(), c2.copy()
    o6[5], c6[5] = 4.6, 4.5
    assert list(np.nonzero(ma._pullback(cr, F, S, o6, l2, c6, 20))[0]) == [9]


def test_v4_conditions_hand_made():
    S = np.array([1, 1, 1, 1, 1, 1, 2.0])
    c = np.array([3, 3, 3, 3, 3, 3, 3.0])
    F = np.full(7, 2.5)
    assert ma.v4_filter(S, c, F, "pair")[6]             # slow above its value five bars earlier (2 > 1), close above both
    F2 = np.full(7, 3.5)
    assert not ma.v4_filter(S, c, F2, "pair")[6]        # close below the fast average
    assert ma.v4_filter(S, c, c, "price")[6]            # price kind: only the one average counts
    S_flat = np.full(7, 2.0)
    assert not ma.v4_filter(S_flat, c, F, "pair")[6]    # slow not rising


def test_mirror_symmetry_of_signals():
    t, o, h, l, c = walk(2500, 4)
    rng = np.random.default_rng(1)
    up = rng.random(len(c)) < 0.5
    dn = ~up
    bank, bs = sets_arrays(c)
    mo, mh, ml, mc = -o, -l, -h, -c                       # the same instrument upside down
    mbank, mbs = sets_arrays(mc)
    for name, kind, lens in ma.LENGTH_SETS[::3]:
        for var in ma.VARIATIONS:
            a = ma.build_signals(var, kind, lens, o, h, l, c, bank, bs, up, dn)
            b = ma.build_signals(var, kind, lens, mo, mh, ml, mc, mbank, mbs, dn, up)
            assert np.array_equal(a["i"], b["i"]) and np.array_equal(a["side"], -b["side"]), (name, var)
            assert len(a["i"]) > 0 or var in ("V3",) or kind == "triple"


# ------------------------------------------------------------------------------------------ no look-ahead
def test_signals_do_not_use_future_bars():
    t, o, h, l, c = walk(2000, 5)
    rng = np.random.default_rng(3)
    up = rng.random(len(c)) < 0.5
    m = 1200
    c2, o2, h2, l2 = c.copy(), o.copy(), h.copy(), l.copy()
    c2[m:] = c[m:] * rng.uniform(0.7, 1.4, len(c) - m)
    o2[m:] = o[m:] * 1.3
    h2[m:] = np.maximum(h[m:], c2[m:]) * 1.1
    l2[m:] = np.minimum(l[m:], c2[m:]) * 0.9
    b1, s1 = sets_arrays(c)
    b2, s2 = sets_arrays(c2)
    for name, kind, lens in ma.LENGTH_SETS:
        for var in ma.VARIATIONS:
            a = ma.build_signals(var, kind, lens, o, h, l, c, b1, s1, up, ~up)
            b = ma.build_signals(var, kind, lens, o2, h2, l2, c2, b2, s2, up, ~up)
            ka, kb = a["i"] < m, b["i"] < m
            assert np.array_equal(a["i"][ka], b["i"][kb]) and np.array_equal(a["side"][ka], b["side"][kb]), (name, var)
            # truncating the series gives the same signals before the cut as well
            bt, st_ = sets_arrays(c[:m])
            at = ma.build_signals(var, kind, lens, o[:m], h[:m], l[:m], c[:m], bt, st_, up[:m], ~up[:m])
            assert np.array_equal(at["i"], a["i"][ka]) and np.array_equal(at["side"], a["side"][ka]), (name, var, "cut")


def test_higher_timeframe_trend_uses_only_closed_bars():
    n = 3200
    t, o, h, l, c = walk(n, 6, vol=0.003)
    fr = pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": np.ones(n)})
    up, dn = ma.htf_trend(fr, 3600)
    assert up.sum() > 100 and dn.sum() > 100
    m = 2000
    fr2 = fr.copy()
    for col in ("open", "high", "low", "close"):
        fr2.loc[m:, col] = fr2.loc[m:, col] * 1.5
    up2, dn2 = ma.htf_trend(fr2, 3600)
    # the group (24 hours) of bar m may be partly changed; every bar before the first bar of that group is unaffected, and bars of the group see only earlier groups
    g0 = m - (t[m] % (24 * 3600)) // 3600
    assert np.array_equal(up[:m + 1], up2[:m + 1]) or np.array_equal(up[:g0 + 24], up2[:g0 + 24])
    assert np.array_equal(up[:m], up2[:m]) and np.array_equal(dn[:m], dn2[:m])


# ------------------------------------------------------------------------------------------ kernel: exits
def bars(n, o=100.0):
    o_ = np.full(n, o)
    return {"o": o_.copy(), "h": o_ + 0.5, "l": o_ - 0.5, "c": o_.copy(), "sp": np.zeros(n), "ok": np.ones(n, bool), "st": np.ones(n, np.int8)}


def run1(b, i, side, mode, maxb=64, A=1.0, d074=0, brk=None, st=None):
    n = len(b["o"])
    z = np.zeros(n, bool)
    brk = brk or (z, z)
    return ma.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["st"] if st is None else st, brk, np.array([i]), np.array([side]), np.array([A]), maxb, mode, d074)


def test_entry_next_open_stop_2A_and_spread():
    b = bars(12)
    b["sp"][:] = 0.4
    r = run1(b, 2, 1, 0, maxb=5)
    assert r["status"][0] == 0 and r["i_ent"][0] == 3
    assert r["fill"][0] == pytest.approx(100.4) and r["dist"][0] == pytest.approx(2.0)      # long pays the spread; stop distance 2 A
    r = run1(b, 2, -1, 0, maxb=5)
    assert r["fill"][0] == pytest.approx(100.0) and r["dist"][0] == pytest.approx(2.0)      # short sells on the bid


def test_exit_E1_target_stop_gap_time():
    b = bars(20)
    b["h"][5] = 104.5                                    # 2 R = 4 above the fill 100
    r = run1(b, 2, 1, 0)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (5, 104.0, ma.R_TARGET)
    b = bars(20)
    b["l"][4] = 97.9
    r = run1(b, 2, 1, 0)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (4, 98.0, ma.R_STOP)
    b = bars(20)
    b["l"][4], b["h"][4] = 97.0, 105.0                  # both in one bar: stop first
    assert run1(b, 2, 1, 0)["reason"][0] == ma.R_STOP
    b = bars(20)
    b["o"][6] = 95.0
    b["h"][6], b["l"][6], b["c"][6] = 95.5, 94.5, 95.0
    r = run1(b, 2, 1, 0)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (6, 95.0, ma.R_GAP)
    b = bars(20)
    b["c"][5] = 100.3
    r = run1(b, 2, 1, 0, maxb=3)                        # bars 3, 4, 5: exit at the close of bar 5
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (5, 100.3, ma.R_TIME)
    b = bars(20)
    r = run1(b, 2, -1, 0)                               # short: target 96 on the ask side
    b["l"][5] = 95.4
    r = run1(b, 2, -1, 0)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (5, 96.0, ma.R_TARGET)


def test_exit_XC_next_open_after_opposite_cross():
    b = bars(20)
    st = np.ones(20, np.int8)
    st[7] = -1                                           # fast below slow at the close of bar 7
    b["o"][8] = 101.0
    r = run1(b, 2, 1, 1, maxb=512, st=st)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (8, 101.0, ma.R_XC)
    assert r["held"][0] == 8 - 3                         # bars 3..7 held, the exit is the open of bar 8
    # a short leaves on the first close with fast above slow
    st2 = -np.ones(20, np.int8)
    st2[6] = 1
    r = run1(b, 2, -1, 1, maxb=512, st=st2)
    assert (r["i_exit"][0], r["reason"][0]) == (7, ma.R_XC)
    # time cap wins over a cross at the last bar: maxb 4 -> bars 3..6, exit at close of 6
    st3 = np.ones(20, np.int8)
    st3[6] = -1
    r = run1(b, 2, 1, 1, maxb=4, st=st3)
    assert (r["i_exit"][0], r["reason"][0]) == (6, ma.R_TIME)
    # the stop still works first
    b2 = bars(20)
    b2["l"][5] = 97.0
    r = run1(b2, 2, 1, 1, maxb=512, st=st)
    assert (r["i_exit"][0], r["reason"][0]) == (5, ma.R_STOP)


def test_exit_XT_trail_never_lowered():
    b = bars(30)
    closes = {3: 101.0, 4: 104.0, 5: 106.0, 6: 105.0}
    for k, v in closes.items():
        b["c"][k] = v
        b["h"][k] = v + 0.2
        b["l"][k] = v - 0.2
        b["o"][k] = v - 0.1
    b["o"][3] = 100.0
    # after bar 5 the stop is 106 - 3 = 103; bar 6 closes lower (stop stays 103); bar 7 touches 102.9
    b["l"][7] = 102.9
    b["o"][7] = 105.0
    b["c"][7] = 104.0
    b["h"][7] = 105.2
    r = run1(b, 2, 1, 2, maxb=512)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (7, 103.0, ma.R_TRAIL)
    assert r["held"][0] == 5
    # initial stop 2 A below the entry is used while the trail is lower: 100 - 2 = 98 beats close 101 - 3
    b = bars(30)
    b["c"][3] = 101.0
    b["l"][4] = 97.9
    r = run1(b, 2, 1, 2, maxb=512)
    assert (r["exit_px"][0], r["reason"][0]) == (98.0, ma.R_STOP)
    # short mirror: lowest close + 3 A
    b = bars(30)
    for k, v in {3: 99.0, 4: 96.0, 5: 94.0}.items():
        b["c"][k] = v
        b["o"][k] = v + 0.1
        b["h"][k] = v + 0.2
        b["l"][k] = v - 0.2
    b["o"][6] = 95.0
    b["h"][6], b["l"][6], b["c"][6] = 97.1, 94.9, 96.0           # stop = 94 + 3 = 97 touched by the high 97.1
    b["o"][3] = 100.0
    r = run1(b, 2, -1, 2, maxb=512)
    assert (r["i_exit"][0], r["exit_px"][0], r["reason"][0]) == (6, 97.0, ma.R_TRAIL)


def test_exit_modes_use_constants():
    assert ma.EXIT_MODE["E1"] == 0 and ma.EXIT_MODE["XC"] == 1 and ma.EXIT_MODE["XT"] == 2


def test_one_position_at_a_time_and_xc_flip():
    b = bars(40)
    st = np.ones(40, np.int8)
    st[10:20] = -1
    st[20:] = 1                                           # long exits after bar 10's close: exit at open 11, the short signal bar 10 enters at the same open
    z = np.zeros(40, bool)
    sig = np.array([2, 4, 6, 10])
    side = np.array([1, 1, 1, -1])
    r = ma.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], st, (z, z), sig, side, np.ones(4), 512, 1, 0)
    assert list(r["status"]) == [0, 1, 1, 0]               # 4 and 6 blocked while the long runs; the reversal at the exit open is taken
    assert r["i_exit"][0] == 11 and r["i_ent"][3] == 11 and r["i_exit"][3] == 21
    # E1: a signal whose entry bar is the exit bar of the previous position is blocked (exit inside or at the close of the bar)
    b = bars(40)
    b["h"][6] = 105.0
    r = ma.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], st, (z, z), np.array([2, 5, 6]), np.array([1, 1, 1]), np.ones(3), 10, 0, 0)
    assert list(r["status"]) == [0, 1, 0] and r["i_exit"][0] == 6 and r["i_ent"][2] == 7


def test_trades_never_overlap_on_random_data():
    t, o, h, l, c = walk(3000, 8, vol=0.006)
    sp = np.full(len(c), 0.02)
    ok = np.ones(len(c), bool)
    bank, bs = sets_arrays(c)
    up = np.ones(len(c), bool)
    z = np.zeros(len(c), bool)
    for name, kind, lens in ma.LENGTH_SETS[::4]:
        F, S, S3 = ma.set_arrays(kind, lens, c, bank)
        st = ma.state_sign(F, S)
        for var in ma.VARIATIONS:
            sg = ma.build_signals(var, kind, lens, o, h, l, c, bank, bs, up, ~up)
            A = np.full(len(sg["i"]), 1.0)
            for e in ma.EXITS:
                r = ma.run(o, h, l, c, sp, ok, st, (z, z), sg["i"], sg["side"], A, ma.MAX_BARS[e], ma.EXIT_MODE[e], 0)
                tk = np.nonzero(r["status"] == 0)[0]
                ie, ix, rs = r["i_ent"][tk], r["i_exit"][tk], r["reason"][tk]
                assert (ix >= ie).all() and (np.diff(ie) > 0).all()
                for q in range(1, len(tk)):
                    open_exit = rs[q - 1] in (ma.R_XC, ma.R_GAP)
                    assert ie[q] > ix[q - 1] or (open_exit and ie[q] == ix[q - 1]), (name, var, e)
                assert (ix - ie + 1 <= ma.MAX_BARS[e]).all()


def test_trades_do_not_use_future_bars():
    t, o, h, l, c = walk(2500, 9, vol=0.006)
    sp = np.full(len(c), 0.02)
    ok = np.ones(len(c), bool)
    z = np.zeros(len(c), bool)
    bank, bs = sets_arrays(c)
    m = 1500
    c2, o2, h2, l2 = c.copy(), o.copy(), h.copy(), l.copy()
    c2[m:] *= 1.2
    o2[m:] *= 1.2
    h2[m:] *= 1.25
    l2[m:] *= 1.15
    b2, s2 = sets_arrays(c2)
    for name, kind, lens in ma.LENGTH_SETS[::5]:
        for e in ma.EXITS:
            outs = []
            for (oo, hh, ll, cc, bk, sk) in ((o, h, l, c, bank, bs), (o2, h2, l2, c2, b2, s2)):
                F, S, S3 = ma.set_arrays(kind, lens, cc, bk)
                st = ma.state_sign(F, S)
                sg = ma.build_signals("V1", kind, lens, oo, hh, ll, cc, bk, sk, np.ones(len(cc), bool), z)
                A = np.full(len(sg["i"]), 1.0)
                r = ma.run(oo, hh, ll, cc, sp, ok, st, (z, z), sg["i"], sg["side"], A, ma.MAX_BARS[e], ma.EXIT_MODE[e], 0)
                tk = np.nonzero((r["status"] == 0) & (r["i_exit"] < m - 1))[0]
                outs.append((r["i_ent"][tk], r["i_exit"][tk], r["exit_px"][tk], r["reason"][tk]))
            for x, y in zip(*outs):
                assert np.array_equal(x, y), (name, e)


# ------------------------------------------------------------------------------------------ D-074
def test_d074_moves():
    n = 30
    b = bars(n)
    z = np.zeros(n, bool)
    ba = z.copy()
    bb = z.copy()
    ba[3] = True                                           # bar 3 is the first bar after a break
    b["o"][4] = 101.0
    r0 = run1(b, 2, 1, 0, maxb=3)
    r1 = run1(b, 2, 1, 0, maxb=3, d074=1, brk=(ba, bb))
    assert r0["i_ent"][0] == 3 and r1["i_ent"][0] == 4 and r1["fill"][0] == pytest.approx(101.0)
    # time exit on the last bar before a break moves one bar earlier
    b = bars(n)
    bb2 = z.copy()
    bb2[5] = True
    b["c"][4] = 100.7
    r1 = run1(b, 2, 1, 0, maxb=3, d074=1, brk=(z, bb2))
    assert (r1["i_exit"][0], r1["exit_px"][0]) == (4, 100.7)
    assert run1(b, 2, 1, 0, maxb=3)["i_exit"][0] == 5
    # an XC open exit on the first bar after a break moves one bar later
    b = bars(n)
    st = np.ones(n, np.int8)
    st[6] = -1
    ba2 = z.copy()
    ba2[7] = True
    b["o"][7], b["o"][8] = 101.0, 102.0
    r1 = run1(b, 2, 1, 1, maxb=512, st=st, d074=1, brk=(ba2, z))
    assert (r1["i_exit"][0], r1["exit_px"][0]) == (8, 102.0)
    assert run1(b, 2, 1, 1, maxb=512, st=st)["i_exit"][0] == 7


# ------------------------------------------------------------------------------------------ pipeline: 216 per cell
@pytest.fixture()
def toy_env(monkeypatch):
    from research.p3_setups.sim.pipeline import toy_unit

    def prep(task):
        u = toy_unit(task["tf"], "long", task["row"]["symbol"], task["row"]["seed"])
        up, dn = ma.htf_trend(u.frame, ma.STEP[task["tf"]])
        return u, up, dn
    monkeypatch.setattr(libma, "prep", prep)
    monkeypatch.setattr(libma.Z, "finance_spec", lambda s: None)


def test_216_definitions_per_cell_on_toy_cell(tmp_path, toy_env):
    from research.p3_setups.sim import stats
    rows = [{"symbol": "TOYA%d" % k, "file_name": "toy", "seed": 40 + k} for k in range(5)]
    names, fun = [], 0
    for ii, r in enumerate(rows):
        res = libma.inst_worker({"tf": "H1", "track": "long", "group": "toy", "row": r, "inst_idx": ii, "raw": str(tmp_path), "didx": list(range(216))})
        assert res["name"] is not None and res["funnel"].shape == (216, 12)
        names.append(res["name"])
        fun += res["funnel"][:, 0].sum()
    assert fun > 0
    cr = libma.CellRaw(tmp_path, "H1", "long", "toy", names, "net")
    bnd = int(np.median(np.concatenate(cr.times())))
    kinds = {s[0]: s[1] for s in ma.LENGTH_SETS}
    out = libma.cell_stats_worker({"tf": "H1", "track": "long", "group": "toy", "raw": str(tmp_path), "names": names, "boundary": bnd, "kinds": kinds, "symbols": ["x"] * 5, "defs": list(range(216))})
    wide = stats.wide_table(pd.DataFrame(out["rows"]))
    assert len(wide) == 216 and wide["variant_id"].is_unique
    assert len(out["reg"]) == 216 and len(out["rows0"]) == 216 * 9 and len(out["rows"]) == 216 * 9
    assert wide["n_all"].fillna(0).gt(0).sum() >= 200
    # zero-cost pass never worse in total than the cost pass on the same signals (XC has identical trades: a pure cost shift)
    xc = [k for k, d in enumerate(ma.definitions()) if d[2] == "XC"]
    a, a0 = cr.def_arrays(xc[0]), libma.CellRaw(tmp_path, "H1", "long", "toy", names, "zero").def_arrays(xc[0])
    assert len(a["r"]) == len(a0["r"]) and a0["r"].mean() >= a["r"].mean()
    # trade columns: nights, financing columns exist (NaN without a swap table), costs positive
    assert (a["cost"] > 0).all() and np.isnan(a["ft"]).all()
    # long and short both traded by one definition
    assert (a["side"] > 0).any() and (a["side"] < 0).any()
    # benchmark and always-long run on the toy cell
    task = {"tf": "H1", "track": "long", "group": "toy", "raw": str(tmp_path), "names": names, "boundary": bnd, "cell_id": 0, "n_sets": 6}
    obs = {"mean_A": 0.0, "t_A": 0.0, "mean_B": 0.0, "t_B": 0.0}
    items = [{"def_id": k, "variant_id": "v%d" % k, "obs": obs} for k in (0, 1, 2)]
    br = libma.bench_worker({**task, "passers": items})
    assert len(br["rows"]) == 3 and br["rows"][0]["n_sets"] == 6
    al = libma.bench_worker({**task, "passers": items, "long_only": True})
    assert len(al["rows"]) == 3 and al["rows"][0]["n_long_A"] > 0


def test_d074_variant_run_on_toy_cell(tmp_path, toy_env):
    rows = [{"symbol": "TOYB%d" % k, "file_name": "toy", "seed": 60 + k} for k in range(2)]
    didx = [0, 1, 2, 7]
    res = [libma.inst_worker({"tf": "H1", "track": "long", "group": "toy", "row": r, "inst_idx": ii, "raw": str(tmp_path), "didx": didx, "passes": ("net",), "d074": 1}) for ii, r in enumerate(rows)]
    cr = libma.CellRaw(tmp_path, "H1", "long", "toy", [r["name"] for r in res], "net")
    a = cr.def_arrays(7)
    assert len(a["r"]) > 0 and a["entry_break"].sum() == 0 or a["entry_break"].mean() < 1


def test_part0_worker_counts(monkeypatch):
    from research.p3_setups.sim.pipeline import toy_unit

    def prep(task):
        u = toy_unit("H1", "long", "TOYP", 3)
        return u, np.zeros(len(u.t), bool), np.zeros(len(u.t), bool)
    monkeypatch.setattr(libma, "prep", prep)
    r = libma.part0_worker({"tf": "H1", "row": {"symbol": "TOYP", "seed": 3}})
    d = pd.DataFrame(r["rows"])
    assert set(d["set"]) == set(ma.SET_NAMES)
    g = d[d["set"] == "EMA5/20"]
    assert g["n_above"].sum() + g["n_below"].sum() <= g["n_valid"].sum()
    assert g["n_up_cross"].sum() > 0 and abs(g["n_up_cross"].sum() - g["n_down_cross"].sum()) <= 1
