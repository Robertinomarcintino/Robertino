# -*- coding: utf-8 -*-
"""s3ae: pivots, lines, u / l / r, the eight classes, life, mirror symmetry, twin-series no look-ahead, the five trades, kernel equal to the stage-3 kernel. Synthetic bars only."""
import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_setups.sim import core  # noqa: E402
from research.p3_sloped import sloped as SL  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

P = (30, 50, 70, 90)          # pivots: high, low, high, low
K0 = P[3] + 3                 # confirmation bar
DESIGN = {                    # (su, sl, W at the first pivot)  slopes per bar
    "CH-UP": (0.1, 0.1, 6.0), "CH-DN": (-0.1, -0.1, 6.0), "RANGE": (0.0, 0.0, 6.0), "TRI-SYM": (-0.08, 0.08, 14.0), "TRI-ASC": (0.0, 0.1, 14.0),
    "TRI-DESC": (-0.1, 0.0, 14.0), "WEDGE-UP": (0.04, 0.14, 10.0), "WEDGE-DN": (-0.14, -0.04, 10.0)}


def mk(su, sl, w0, n=260, mid0=100.0):
    x = np.arange(n, dtype=float)
    mid = mid0 + 0.5 * (su + sl) * x + 1e-6 * x
    W = w0 + (su - sl) * (x - P[0])
    U, L = mid + W / 2, mid - W / 2
    h, l = mid + 0.5, mid - 0.5
    for p in (P[0], P[2]):
        h[p] = U[p]
    for p in (P[1], P[3]):
        l[p] = L[p]
    t = 1_600_000_000 + 3600 * np.arange(n)
    return {"t": t, "o": mid.copy(), "h": h, "l": l, "c": mid.copy(), "U": U, "L": L, "mid": mid}


def det(b):
    A = T.atr14(b["h"], b["l"], b["c"])
    return A, SL.detect(b["h"], b["l"], b["c"], A)


# ------------------------------------------------------------------------------------------ pivots used 3 bars after they form
def test_pivot_known_three_bars_later_and_structure_formed_at_that_bar():
    b = mk(*DESIGN["CH-UP"])
    swh, swl = core.swing_known(b["h"], b["l"], 3)
    assert np.isfinite(swh[P[0] + 3]) and np.isfinite(swl[P[1] + 3]) and np.isfinite(swh[P[2] + 3]) and np.isfinite(swl[P[3] + 3])
    assert np.isfinite(swh).sum() == 2 and np.isfinite(swl).sum() == 2           # no other pivot in the hand-made bars
    A, st = det(b)
    assert len(st["k0"]) == 1 and st["k0"][0] == P[3] + 3 and st["p1"][0] == P[0] and st["p4"][0] == P[3] and st["S"][0] == 60
    # with the last 3 bars removed the fourth pivot is not yet known: no structure
    b2 = {k: v[:P[3] + 3] for k, v in b.items()}
    assert len(det(b2)[1]["k0"]) == 0


@pytest.mark.parametrize("name", list(DESIGN))
def test_lines_u_l_r_and_class_on_handmade_bars(name):
    su, sl, w0 = DESIGN[name]
    b = mk(su, sl, w0)
    A, st = det(b)
    assert len(st["k0"]) == 1
    a = A[K0]
    assert st["A"][0] == pytest.approx(a)
    assert st["su"][0] == pytest.approx(su, abs=1e-5) and st["sl"][0] == pytest.approx(sl, abs=1e-5)
    assert st["U0"][0] == pytest.approx(b["U"][K0]) and st["L0"][0] == pytest.approx(b["L"][K0])      # lines through the pivots, extended forward
    W0 = b["U"][P[0]] - b["L"][P[0]]
    W1 = b["U"][P[3]] - b["L"][P[3]]
    assert st["W0"][0] == pytest.approx(W0) and st["W1"][0] == pytest.approx(W1) and st["r"][0] == pytest.approx(W1 / W0)
    assert st["u"][0] == pytest.approx(su * 60 / a, abs=1e-3) and st["l"][0] == pytest.approx(sl * 60 / a, abs=1e-3)
    assert SL.CLASSES[st["cls"][0] - 1] == name


def test_exactly_one_or_none_over_a_grid():
    us = np.r_[np.linspace(-3, 3, 25), -1, 1, -1.0001, 1.0001]
    rs = np.r_[np.linspace(0.1, 2, 39), 0.6, 0.75, 1.33, 0.5999, 0.7499, 1.3301]
    n_one = 0
    for u, l, r in itertools.product(us, us, rs):
        pr = SL.class_predicates(u, l, r)
        assert sum(pr) <= 1
        cl = SL.classify(u, l, r)
        assert (cl == 0) == (sum(pr) == 0)
        if cl:
            assert pr[cl - 1]
            n_one += 1
    assert n_one > 100


def test_ignored_structures():
    # W1 below 1 A is ignored: lines nearly touching
    b = mk(-0.08, 0.08, 14.0)
    A, st = det(b)
    assert len(st["k0"]) == 1
    b = mk(0.0, 0.0, 0.8)                                                           # width 0.8 < 1 A
    assert len(det(b)[1]["k0"]) == 0
    # close not between the lines at the confirmation bar
    b = mk(0.0, 0.0, 6.0)
    b["c"][K0] = b["U"][K0] + 1.0
    b["h"][K0] = b["c"][K0]
    assert len(det(b)[1]["k0"]) == 0
    # first pivot too close (19 bars) or too far (121 bars)
    for p1 in (P[3] - 19, P[3] - 121):
        b = mk(0.0, 0.0, 6.0, n=400)
        b["h"][P[0]] = b["mid"][P[0]] + 0.5
        b["h"][p1] = b["U"][p1]
        b["h"][P[2]] = b["U"][P[2]]
        b["l"][P[1]] = b["L"][P[1]]
        assert len(det(b)[1]["k0"]) == 0


# ------------------------------------------------------------------------------------------ life
def test_life_break_time_cross_and_one_live_structure():
    b = mk(0.0, 0.0, 6.0)                                                          # RANGE
    A, st = det(b)
    a = st["A"][0]
    assert st["reason"][0] == 3 and st["end"][0] == K0 + 60                      # S bars passed
    # break up: close beyond the upper line by 0.25 A (not by less)
    for off, expect in ((0.2, 3), (0.25, 1)):
        b = mk(0.0, 0.0, 6.0)
        e = K0 + 10
        b["c"][e] = b["U"][e] + off * a
        b["h"][e] = b["c"][e]
        A, st = det(b)
        assert st["reason"][0] == expect and (expect == 3 or st["end"][0] == e)
    # break down
    b = mk(0.0, 0.0, 6.0)
    e = K0 + 7
    b["c"][e] = b["L"][e] - 0.25 * a
    b["l"][e] = b["c"][e]
    A, st = det(b)
    assert st["reason"][0] == 2 and st["end"][0] == e
    # crossing lines: triangle
    b = mk(*DESIGN["TRI-SYM"])
    A, st = det(b)
    assert st["reason"][0] == 4 and st["end"][0] < K0 + st["S"][0]
    cross = int(np.nonzero(b["U"] <= b["L"])[0][0])
    assert st["end"][0] == cross
    # a structure that forms while another is live is not taken: add a second zigzag inside the life of the first
    b = mk(0.0, 0.0, 6.0, n=400)
    A, st = det(b)
    assert (np.diff(st["k0"]) > 0).all() and (st["k0"][1:] > st["end"][:-1]).all()


# ------------------------------------------------------------------------------------------ mirror symmetry
def mirror(b):
    return {"t": b["t"], "o": -b["o"], "h": -b["l"], "l": -b["h"], "c": -b["c"]}


def rw(seed, n=4000):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n) * 0.8
    l = np.minimum(o, c) - rng.random(n) * 0.8
    return {"t": 1_600_000_000 + 3600 * np.arange(n), "o": o, "h": h, "l": l, "c": c}


def test_mirror_symmetry_of_detection_and_trades():
    MAP = {1: 2, 2: 1, 3: 3, 4: 4, 5: 6, 6: 5, 7: 8, 8: 7}
    tot = 0
    for seed in (1, 2, 3):
        b = rw(seed)
        m = mirror(b)
        A1, s1 = det(b)
        A2, s2 = det(m)
        assert np.allclose(A1[14:], A2[14:])
        assert np.array_equal(s1["k0"], s2["k0"]) and np.array_equal(s1["end"], s2["end"])
        assert np.array_equal(np.array([MAP[x] for x in s1["cls"]]), s2["cls"])
        assert np.array_equal(s1["reason"], np.array([{0: 0, 1: 2, 2: 1, 3: 3, 4: 4}[x] for x in s2["reason"]]))
        n = len(b["c"])
        sp = np.zeros(n)
        ok = np.ones(n, bool)
        for dd in SL.definitions():
            ci = SL.CLASSES.index(dd[0]) + 1
            g1 = SL.build_signals(b["h"], b["l"], b["c"], s1, ci, dd[1])
            g2 = SL.build_signals(m["h"], m["l"], m["c"], s2, MAP[ci], dd[1])
            assert np.array_equal(g1["i"], g2["i"]) and np.array_equal(g1["side"], -g2["side"])
            r1 = SL.run_sl(b["o"], b["h"], b["l"], b["c"], sp, ok, g1)
            r2 = SL.run_sl(m["o"], m["h"], m["l"], m["c"], sp, ok, g2)
            assert np.array_equal(r1["status"], r2["status"]) and np.array_equal(r1["i_exit"], r2["i_exit"])
            t1 = r1["status"] == 0
            g_1 = g1["side"][t1] * (r1["exit_px"][t1] - r1["fill"][t1]) / r1["dist"][t1]
            g_2 = g2["side"][t1] * (r2["exit_px"][t1] - r2["fill"][t1]) / r2["dist"][t1]
            assert np.allclose(g_1, g_2)
            tot += int(t1.sum())
    assert tot > 50


# ------------------------------------------------------------------------------------------ twin series, no look-ahead
def test_twin_series_detection_and_signals_do_not_look_ahead():
    seen_struct = seen_sig = 0
    for seed in (11, 12, 13):
        b = rw(seed)
        A, st = det(b)
        for m in (900, 1700, 2500):
            tr = {k: v[:m + 1] for k, v in b.items()}
            gb = {k: v.copy() for k, v in b.items()}
            rng = np.random.default_rng(seed + m)
            for k in ("o", "h", "l", "c"):
                gb[k][m + 1:] = 50 + 80 * rng.random(len(b["c"]) - m - 1)
            gb["h"][m + 1:] = np.maximum(gb["h"][m + 1:], 130)
            gb["l"][m + 1:] = np.minimum(gb["l"][m + 1:], 20)
            for other in (tr, gb):
                A2, st2 = det(other)
                assert np.allclose(A[:m + 1], A2[:m + 1], equal_nan=True)
                for s in np.nonzero(st["k0"] <= m)[0]:
                    j = np.nonzero(st2["k0"] == st["k0"][s])[0]
                    assert len(j) == 1
                    j = j[0]
                    for key in ("p1", "p4", "S", "cls", "A", "su", "sl", "U0", "L0", "W0", "W1", "u", "l", "r"):
                        assert st[key][s] == st2[key][j], key
                    if st["end"][s] <= m and st["reason"][s] > 0:
                        assert st2["end"][j] == st["end"][s] and st2["reason"][j] == st["reason"][s]
                    else:
                        assert not (st2["reason"][j] > 0 and st2["end"][j] <= m)
                    seen_struct += 1
                assert not [k for k in st2["k0"] if k <= m and k not in set(st["k0"])]
                for ci, tname in itertools.product(range(1, 9), SL.TRADES):
                    g = SL.build_signals(b["h"], b["l"], b["c"], st, ci, tname)
                    g2 = SL.build_signals(other["h"], other["l"], other["c"], st2, ci, tname)
                    for key in ("i", "side", "etype", "sprice", "eprice", "ntgt", "A", "maxb"):
                        x, y = g[key][g["i"] <= m], g2[key][g2["i"] <= m]
                        assert np.array_equal(x, y, equal_nan=True), (key, tname)
                    seen_sig += int((g["i"] <= m).sum())
    assert seen_struct > 20 and seen_sig > 50


# ------------------------------------------------------------------------------------------ the five trades
def after(name, mut, su=0.0, sl=0.0, w0=6.0):
    b = mk(su, sl, w0, n=300)
    a = det(b)[0][K0]
    mut(b, a)
    A, st = det(b)
    n = len(b["c"])
    sp, ok = np.zeros(n), np.ones(n, bool)
    return b, A, st, sp, ok


def run(b, st, ci, trade, sp, ok):
    g = SL.build_signals(b["h"], b["l"], b["c"], st, ci, trade)
    return g, SL.run_sl(b["o"], b["h"], b["l"], b["c"], sp, ok, g)


def set_bar(b, k, o, h, l, c):
    b["o"][k], b["h"][k], b["l"][k], b["c"][k] = o, h, l, c


def flat_after(b, k):
    """Bars from k on stay at the middle of the range (no further break)."""
    pass


def test_break_2r_and_break_w():
    e = K0 + 6

    def mut(b, a):
        U = b["U"][e]
        set_bar(b, e, U, U + 0.4 * a, U - 0.1, U + 0.3 * a)                          # break bar: close 0.3 A beyond the line
        set_bar(b, e + 1, U + 0.3 * a, U + 0.5 * a, U + 0.2 * a, U + 0.4 * a)        # entry bar
        set_bar(b, e + 2, U + 0.4 * a, U + 3.5 * a, U + 0.3 * a, U + 3.0 * a)        # runs up
    b, A, st, sp, ok = after("brk", mut)
    a = st["A"][0]
    assert st["reason"][0] == 1 and st["end"][0] == e
    U = b["U"][e]
    ci = 3                                                                          # RANGE
    ci = SL.CLASSES.index("RANGE") + 1
    g, r = run(b, st, ci, "BREAK-2R", sp, ok)
    assert len(g["i"]) == 1 and g["i"][0] == e and r["status"][0] == 0 and r["i_ent"][0] == e + 1
    assert r["fill"][0] == pytest.approx(U + 0.3 * a)                                # next open, long pays the (zero) spread
    assert r["stop0"][0] == pytest.approx(U - 0.75 * a)                              # 0.75 A back inside the broken line, value at the break bar
    dist = (U + 0.3 * a) - (U - 0.75 * a)
    assert r["dist"][0] == pytest.approx(dist) and r["tgt_px"][0] == pytest.approx(U + 0.3 * a + 2 * dist) and r["i_exit"][0] == e + 2
    assert r["exit_px"][0] == pytest.approx(r["tgt_px"][0]) and r["reason"][0] == core.RS_TARGET
    g, r = run(b, st, ci, "BREAK-W", sp, ok)
    W1 = st["W1"][0]
    assert r["tgt_px"][0] == pytest.approx(U + W1) and r["status"][0] == 0 and r["i_exit"][0] >= e + 2


def test_break_down_mirrors_stop_and_target():
    e = K0 + 5

    def mut(b, a):
        L = b["L"][e]
        set_bar(b, e, L, L + 0.1, L - 0.4 * a, L - 0.3 * a)
        set_bar(b, e + 1, L - 0.3 * a, L - 0.2 * a, L - 0.5 * a, L - 0.4 * a)
        set_bar(b, e + 2, L - 0.4 * a, L - 0.3 * a, L - 8 * a, L - 7.5 * a)
    b, A, st, sp, ok = after("brkd", mut)
    a = st["A"][0]
    L = b["L"][e]
    g, r = run(b, st, SL.CLASSES.index("RANGE") + 1, "BREAK-W", sp, ok)
    assert g["side"][0] == -1 and r["fill"][0] == pytest.approx(L - 0.3 * a) and r["stop0"][0] == pytest.approx(L + 0.75 * a)
    assert r["tgt_px"][0] == pytest.approx(L - st["W1"][0]) and r["i_exit"][0] == e + 2 and r["exit_px"][0] == pytest.approx(L - st["W1"][0])


def test_retest_w_limit_valid_16_bars():
    e = K0 + 6
    ci = SL.CLASSES.index("RANGE") + 1
    res = {}
    for touch in (16, 17):
        def mut(b, a):
            U = b["U"][e]
            set_bar(b, e, U, U + 0.4 * a, U - 0.1, U + 0.3 * a)
            for k in range(e + 1, e + 30):
                set_bar(b, k, U + 1.0 * a, U + 1.2 * a, U + 0.5 * a, U + 1.0 * a)    # stays above, no retest
            set_bar(b, e + touch, U + 1.0 * a, U + 1.2 * a, U - 0.05 * a, U + 0.9 * a)    # dips through the line
            set_bar(b, e + touch + 1, U + 0.9 * a, U + 20 * a, U + 0.8 * a, U + 10 * a)   # then rises through the target
        b, A, st, sp, ok = after("rt", mut)
        res[touch] = (b, st, run(b, st, ci, "RETEST-W", sp, ok))
    b, st, (g, r) = res[16]
    a, U = st["A"][0], b["U"][e]
    assert g["etype"][0] == 1 and g["eprice"][0] == pytest.approx(U) and g["expire"][0] == 16
    assert r["status"][0] == 0 and r["i_ent"][0] == e + 16 and r["fill"][0] == pytest.approx(U)
    assert r["stop0"][0] == pytest.approx(U - 0.75 * a) and r["tgt_px"][0] == pytest.approx(U + st["W1"][0]) and r["i_exit"][0] == e + 17
    b, st, (g, r) = res[17]
    assert r["status"][0] == core.ST_NOFILL                                           # order expired after 16 bars


def test_in_opp_and_in_mid_and_time_exit():
    bsig = K0 + 5
    ci = SL.CLASSES.index("RANGE") + 1

    def mut(b, a):
        L, U = b["L"], b["U"]
        set_bar(b, bsig, L[bsig] + 0.5, L[bsig] + 0.8, L[bsig] + 0.05 * a, L[bsig] + 0.4)          # low within 0.1 A of the lower line, closes above it
        set_bar(b, bsig + 1, L[bsig] + 0.4, L[bsig] + 0.9, L[bsig] + 0.3, L[bsig] + 0.7)
        set_bar(b, bsig + 2, L[bsig] + 0.7, U[bsig] + 0.5, L[bsig] + 0.6, U[bsig])                 # reaches the opposite line
    b, A, st, sp, ok = after("in", mut)
    a = st["A"][0]
    L, U = b["L"], b["U"]
    g, r = run(b, st, ci, "IN-OPP", sp, ok)
    first = int(np.nonzero(g["i"] == bsig)[0][0])
    assert g["side"][first] == 1 and r["status"][first] == 0 and r["i_ent"][first] == bsig + 1
    assert g["sprice"][first] == pytest.approx(L[bsig] - 0.5 * a) and g["ntgt"][first] == pytest.approx(U[bsig + 1])
    assert r["i_exit"][first] == bsig + 2 and r["exit_px"][first] == pytest.approx(U[bsig + 1]) and r["reason"][first] == core.RS_TARGET
    g, r = run(b, st, ci, "IN-MID", sp, ok)
    first = int(np.nonzero(g["i"] == bsig)[0][0])
    assert g["ntgt"][first] == pytest.approx(0.5 * (U[bsig + 1] + L[bsig + 1])) and r["exit_px"][first] == pytest.approx(g["ntgt"][first])
    # mirror at the upper line
    def mut2(b, a):
        L, U = b["L"], b["U"]
        set_bar(b, bsig, U[bsig] - 0.5, U[bsig] - 0.1, U[bsig] - 0.8, U[bsig] - 0.4 * a * 0 - 0.4)
        b["h"][bsig] = U[bsig] - 0.05 * a
    b, A, st, sp, ok = after("in2", mut2)
    g, r = run(b, st, ci, "IN-OPP", sp, ok)
    first = int(np.nonzero(g["i"] == bsig)[0][0])
    assert g["side"][first] == -1 and g["sprice"][first] == pytest.approx(b["U"][bsig] + 0.5 * st["A"][0])
    # time exit after at most S bars: target never reached, stop never hit
    b = mk(0.0, 0.0, 6.0, n=300)
    A, st = det(b)
    a = st["A"][0]
    k = K0 + 5
    b["l"][k] = b["L"][k] + 0.05 * a
    b["c"][k] = b["L"][k] + 0.3
    A, st = det(b)
    n = len(b["c"])
    g, r = run(b, st, ci, "IN-OPP", np.zeros(n), np.ones(n, bool))
    f = int(np.nonzero(g["i"] == k)[0][0])
    assert r["status"][f] == 0 and r["reason"][f] == core.RS_TIME and r["i_exit"][f] == k + 1 + g["maxb"][f] - 1 and r["i_exit"][f] - r["i_ent"][f] + 1 == st["S"][0]


def test_both_sides_touched_gives_no_signal():
    b = mk(0.0, 0.0, 6.0)
    A, st = det(b)
    a = st["A"][0]
    k = K0 + 3
    b["l"][k], b["h"][k] = b["L"][k], b["U"][k]
    b["c"][k] = b["mid"][k]
    A, st = det(b)
    bars, side, nb = SL.touches(b["h"], b["l"], b["c"], st, 0, len(b["c"]))
    assert k not in bars and nb >= 1


# ------------------------------------------------------------------------------------------ kernel equals the stage-3 kernel for equal maximum bars
@pytest.mark.parametrize("natural,mb", [(False, 64), (True, 32)])
def test_kernel_equals_stage3_kernel(natural, mb):
    rng = np.random.default_rng(5)
    n = 3000
    b = rw(5, n)
    sp = rng.random(n) * 0.2
    ok = rng.random(n) > 0.05
    m = 400
    i = np.sort(rng.integers(5, n - 80, m))
    side = rng.choice([-1, 1], m)
    A = np.full(m, 1.5)
    et = rng.integers(0, 2, m)
    px = b["c"][i]
    stop = px - side * rng.uniform(0.2, 3.5, m) * 1.5
    ep = np.where(et == 1, px - side * rng.uniform(0, 1.0, m), np.nan)
    ex = np.where(et == 1, 16, 0)
    nt = px + side * rng.uniform(-0.5, 6, m) * 1.5
    sig = {"i_sig": i, "side": side, "etype": et, "entry_price": ep, "stop_price": stop, "expire_bars": np.where(et == 1, 16.0, np.nan), "cancel_level": np.full(m, np.nan),
           "cancel_side": np.zeros(m, np.int64), "natural_target": nt if natural else np.full(m, np.nan), "A": A}
    swh = swl = np.full(n, np.nan)
    ref = core.run_arrays(b["o"], b["h"], b["l"], b["c"], sp, ok, swh, swl, sig, core.EXITS["EN" if natural else "E1"])
    sg = {"i": i, "side": side, "etype": et, "eprice": ep, "sprice": stop, "expire": ex, "ntgt": nt if natural else np.full(m, np.nan), "tmode": np.full(m, 1 if natural else 0), "A": A,
          "maxb": np.full(m, mb)}
    r = SL.run_sl(b["o"], b["h"], b["l"], b["c"], sp, ok, sg)
    assert (ref.status == 0).sum() > 50
    for k, kk in (("status", "status"), ("i_ent", "i_ent"), ("i_exit", "i_exit"), ("reason", "reason")):
        assert np.array_equal(getattr(ref, kk), r[k]), k
    for k, kk in (("fill", "fill"), ("dist", "dist"), ("exit_px", "exit_px")):
        assert np.allclose(getattr(ref, kk), r[k], equal_nan=True), k
