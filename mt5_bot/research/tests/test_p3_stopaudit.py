# -*- coding: utf-8 -*-
"""Tests of section 3j (research/p3_stopaudit). HAND-BUILT bars and seeded random walks, used only to test code."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_stopaudit")

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_indicators import kernel as K  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from research.p3_stopaudit import kernel as Q  # noqa: E402
from research.p3_stopaudit import pipeline as P  # noqa: E402

NAN = float("nan")
T0 = 1_262_304_000 + 3600 * 24 * 2
VI = {v: i for i, v in enumerate(P.VARS)}


def flat(n, level=100.0):
    n = n + 300
    return pd.DataFrame({"time": T0 + 3600 * np.arange(n, dtype=np.int64), "open": level, "high": level, "low": level, "close": level, "tick_volume": 1.0})


def setbar(b, i, o, h, l, c):
    b.loc[i, ["open", "high", "low", "close"]] = [o, h, l, c]
    return b


def mk(rows):
    d = pd.DataFrame(rows, columns=["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "A", "sdist_a", "oco"])
    d["cancel_level"] = NAN
    d["cancel_side"] = 0
    d["natural_target"] = NAN
    d["setup"] = "T"
    return d


def mrow(i, side, stop, A=2.0, etype="market", price=NAN, expire=0, sdist=NAN, oco=0):
    return (i, side, etype, price, stop, expire, A, sdist, oco)


def arrays(b, sp=0.0):
    n = len(b)
    o, h, l, c = (b[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    return o, h, l, c, np.full(n, sp)


def run_base(b, rows, sp=0.0):
    o, h, l, c, spa = arrays(b, sp)
    sa = K.signal_arrays(mk(rows))
    swh, swl = core.swing_known(h, l)
    okb = np.ones(len(b), bool)
    orr = K.run_arrays(o, h, l, c, spa, okb, swh, swl, sa, K.EXITS["E1"])
    tk = np.nonzero(orr.status == core.ST_OK)[0]
    va = P.variant_arrays(o, h, l, c, spa, sa["side"][tk], orr.i_ent[tk], orr.fill[tk], orr.dist[tk], sa["etype"][tk])
    return orr, tk, sa, va, (o, h, l, c, spa)


def test_multiplier_one_reproduces_base_e1_on_random_walks():
    rng = np.random.default_rng(7)
    n = 6000
    c = 100 + np.cumsum(rng.normal(0, 0.4, n))
    o = np.concatenate([[100.0], c[:-1]]) + rng.normal(0, 0.05, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.3, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.3, n))
    b = pd.DataFrame({"time": T0 + 3600 * np.arange(n, dtype=np.int64), "open": o, "high": h, "low": l, "close": c, "tick_volume": 1.0})
    rows = []
    for i in range(20, n - 90, 7):
        side = 1 if rng.random() < 0.5 else -1
        kind = ("market", "limit", "stop")[int(rng.integers(0, 3))]
        px = c[i]
        if kind == "market":
            price = NAN
        elif kind == "limit":
            price = px - side * 0.6
        else:
            price = px + side * 0.6
        ref = price if kind != "market" else px
        rows.append(mrow(i, side, ref - side * float(rng.uniform(0.9, 3.0)), A=1.0, etype=kind, price=price, expire=5 if kind != "market" else 0))
    orr, tk, sa, va, (o_, h_, l_, c_, sp) = run_base(b, rows, sp=0.05)
    code, kx, xpx, rs, risk, tgt = va
    assert len(tk) > 100
    assert (code[:, 0] == 0).all()
    assert (kx[:, 0] == orr.i_exit[tk]).all()
    assert np.allclose(xpx[:, 0], orr.exit_px[tk], rtol=0, atol=1e-12)
    assert (rs[:, 0] == orr.reason[tk]).all()
    assert np.allclose(risk[:, 0], orr.dist[tk]) and np.allclose(tgt[:, 0], orr.tgt_px[tk])
    # the other variants differ (sanity: the wide stops do change something)
    assert (kx[:, 2] != kx[:, 0]).any() or (rs[:, 2] != rs[:, 0]).any()


def toy_long(sp=0.0):
    """Long at the open of bar 6 (100), stop 98 (D = 2), target 104."""
    b = flat(40)
    return b


def test_stopped_then_right_classification_and_variants():
    b = flat(40)
    setbar(b, 8, 100, 100.2, 97.9, 99.0)           # stop (98) hit at bar 8 (the signal is at bar 5, fill at the open of bar 6)
    setbar(b, 10, 99.5, 99.8, 96.5, 99.0)          # deepest point 96.5 = 3.5 below the fill = 1.75 D
    setbar(b, 12, 100, 104.5, 99.5, 104.0)         # target 104 reached at bar 12
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0)])
    assert orr.status[0] == core.ST_OK and orr.reason[0] == core.RS_STOP and orr.i_exit[0] == 8
    a = P._audit(o, h, l, c, sp, np.array([1]), orr.i_ent[tk], orr.fill[tk], orr.dist[tk], np.array([False]), np.array([False]))
    assert a["ok"][0] and a["stopped"][0] and a["right"][0]
    assert a["depth"][0] == pytest.approx(1.75)                      # deepest point before the target, in units of the original stop distance
    code, kx, xpx, rs, risk, tgt = va
    assert rs[0, VI["P1.5"]] == core.RS_STOP and kx[0, VI["P1.5"]] == 10   # 1.5 D = 97.0 is hit at bar 10 (low 96.5)
    assert rs[0, VI["P2"]] == core.RS_TARGET and xpx[0, VI["P2"]] == 104.0 and risk[0, VI["P2"]] == 4.0     # stop 96 not reached, target 104
    assert rs[0, VI["N0"]] == core.RS_TARGET and risk[0, VI["N0"]] == 2.0
    assert rs[0, VI["R2"]] == core.RS_TIME or rs[0, VI["R2"]] == core.RS_TARGET


def test_stopped_and_never_right_and_not_stopped():
    b = flat(40)
    setbar(b, 8, 100, 100.2, 97.9, 99.0)
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0)])
    a = P._audit(o, h, l, c, sp, np.array([1]), orr.i_ent[tk], orr.fill[tk], orr.dist[tk], np.array([False]), np.array([False]))
    assert a["stopped"][0] and not a["right"][0] and np.isnan(a["depth"][0])
    assert a["mae"][0] == pytest.approx(1.05) and a["mfe"][0] == pytest.approx(0.1)
    # target and stop inside the same bar: base = stop (stop before target); the target is only looked for in LATER bars
    b = flat(40)
    setbar(b, 8, 100, 105, 97.5, 100)
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0)])
    a = P._audit(o, h, l, c, sp, np.array([1]), orr.i_ent[tk], orr.fill[tk], orr.dist[tk], np.array([False]), np.array([False]))
    assert a["stopped"][0] and not a["right"][0]
    # a base trade that ends at its target is not "stopped"
    b = flat(40)
    setbar(b, 8, 100, 104.5, 99.5, 104)
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0)])
    a = P._audit(o, h, l, c, sp, np.array([1]), orr.i_ent[tk], orr.fill[tk], orr.dist[tk], np.array([False]), np.array([False]))
    assert a["ok"][0] and not a["stopped"][0] and not a["right"][0]


def test_short_side_uses_the_ask_for_stop_target_and_depth():
    b = flat(40)
    # short at the bid open 100 (spread 0.4): stop 102 (D = 2) is hit when high + 0.4 >= 102 -> high 101.6 at bar 8
    setbar(b, 8, 100, 101.6, 99.9, 100.5)
    setbar(b, 10, 100, 100.2, 99.0, 99.5)
    setbar(b, 12, 100, 100.0, 95.5, 96.0)           # target 96 reached when low + 0.4 <= 96 -> low 95.6 or lower: 95.5 does
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, -1, 102.0)], sp=0.4)
    assert orr.reason[0] == core.RS_STOP and orr.i_exit[0] == 8
    a = P._audit(o, h, l, c, sp, np.array([-1]), orr.i_ent[tk], orr.fill[tk], orr.dist[tk], np.array([False]), np.array([False]))
    assert a["right"][0] and a["depth"][0] == pytest.approx((101.6 + 0.4 - 100.0) / 2.0)
    assert a["mfe"][0] == pytest.approx((100.0 - (95.5 + 0.4)) / 2.0)


def test_n0_price_units_target_or_bar64_close_minus_entry_minus_costs():
    # (1) no target in 64 bars, price falls far below the original stop; N0 leaves at the close of bar 64 (bar start + 63)
    b = flat(120)
    for i in range(7, 100):
        setbar(b, i, 100 - 0.1 * (i - 6), 100 - 0.1 * (i - 6) + 0.05, 100 - 0.1 * (i - 6) - 0.05, 100 - 0.1 * (i - 6))
    sp = 0.2
    orr, tk, sa, va, (o, h, l, c, spa) = run_base(b, [mrow(5, 1, 98.0)], sp=sp)
    code, kx, xpx, rs, risk, tgt = va
    v = VI["N0"]
    start = orr.i_ent[0]
    assert code[0, v] == 0 and rs[0, v] == core.RS_TIME and kx[0, v] == start + 63 and xpx[0, v] == c[start + 63]
    fill = o[start] + sp
    comm = 0.03
    net_r = (1 * (xpx[0, v] - fill) - comm) / risk[0, v]
    assert risk[0, v] == orr.dist[0]                                           # R on the original stop distance
    assert net_r == pytest.approx((c[start + 63] - fill - comm) / orr.dist[0])
    assert orr.reason[0] == core.RS_GAP or orr.reason[0] == core.RS_STOP       # the base trade itself was stopped
    # (2) target reached: N0 leaves at the original target price
    b = flat(120)
    setbar(b, 20, 100, 105.0, 99.0, 104.8)
    orr, tk, sa, va, (o, h, l, c, spa) = run_base(b, [mrow(5, 1, 98.0)], sp=sp)
    assert va[3][0, v] == core.RS_TARGET and va[2][0, v] == pytest.approx(orr.tgt_px[0]) and orr.tgt_px[0] == pytest.approx(100.2 + 2 * 2.2)
    # short: close of bar 64 + spread
    b = flat(120)
    for i in range(7, 100):
        setbar(b, i, 100 + 0.1 * (i - 6), 100 + 0.1 * (i - 6) + 0.05, 100 + 0.1 * (i - 6) - 0.05, 100 + 0.1 * (i - 6))
    orr, tk, sa, va, (o, h, l, c, spa) = run_base(b, [mrow(5, -1, 102.0)], sp=sp)
    start = orr.i_ent[0]
    assert va[3][0, v] == core.RS_TIME and va[2][0, v] == pytest.approx(c[start + 63] + sp)


def test_wide_stop_targets_and_own_risk():
    b = flat(60)
    setbar(b, 9, 100, 108.5, 99.0, 108.0)            # 2 R of the 2 D stop = 8 above the fill
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0)])
    code, kx, xpx, rs, risk, tgt = va
    # base: target 104 reached in bar 9
    assert rs[0, 0] == core.RS_TARGET and xpx[0, 0] == 104.0
    for name, (km, tm) in Q.SPEC.items():
        v = VI[name]
        if name in ("E1", "P1.5", "P2", "P3", "N0"):
            assert tgt[0, v] == 104.0
    assert tgt[0, VI["R2"]] == 108.0 and risk[0, VI["R2"]] == 4.0 and rs[0, VI["R2"]] == core.RS_TARGET
    assert (xpx[0, VI["R2"]] - 100.0) / risk[0, VI["R2"]] == 2.0                  # 2 R of the wider stop
    assert tgt[0, VI["R3"]] == 112.0 and risk[0, VI["R3"]] == 6.0
    assert (xpx[0, VI["P2"]] - 100.0) / risk[0, VI["P2"]] == 1.0 and (xpx[0, VI["P3"]] - 100.0) / risk[0, VI["P3"]] == pytest.approx(4.0 / 6.0)
    assert (xpx[0, VI["P1.5"]] - 100.0) / risk[0, VI["P1.5"]] == pytest.approx(4.0 / 3.0)
    # stopped variants lose exactly 1 R of their own risk at zero cost
    b = flat(60)
    setbar(b, 9, 100, 100.5, 90.0, 91.0)
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0)])
    for name in ("E1", "P1.5", "P2", "P3", "R2", "R3"):
        v = VI[name]
        assert va[3][0, v] == core.RS_STOP and (va[2][0, v] - 100.0) / va[4][0, v] == pytest.approx(-1.0)


def test_fill_bar_rule_of_the_limit_order_is_kept():
    # limit buy 100 (stop 98): bar 6 (fill bar) trades 105 .. 97.4: the stop counts in the fill bar (base stopped), the target does NOT.
    b = flat(60)
    setbar(b, 6, 101, 105.0, 97.4, 101)
    setbar(b, 8, 100, 104.5, 99.0, 104.0)
    orr, tk, sa, va, (o, h, l, c, sp) = run_base(b, [mrow(5, 1, 98.0, etype="limit", price=100.0, expire=3)])
    code, kx, xpx, rs, risk, tgt = va
    assert orr.i_ent[0] == 6 and rs[0, 0] == core.RS_STOP and kx[0, 0] == 6
    assert rs[0, VI["P1.5"]] == core.RS_TARGET and kx[0, VI["P1.5"]] == 8        # stop 97.0 not touched (low 97.4), the target is not taken in bar 6
    assert rs[0, VI["P2"]] == core.RS_TARGET and kx[0, VI["P2"]] == 8
    # part 1: the fill bar's favourable move counts from its close only (101 - 100 = 1 = 0.5 D), not from its high
    a = P._audit(o, h, l, c, sp, np.array([1]), orr.i_ent[tk], orr.fill[tk], orr.dist[tk], np.array([True]), np.array([False]))
    assert a["stopped"][0] and a["right"][0] and a["mfe"][0] == pytest.approx(2.25)     # bar 8 high 104.5: 4.5 / 2 (bar 6 high 105 is not counted)
    assert a["depth"][0] == pytest.approx(1.3)                                          # bar 6 low 97.4: 2.6 / 2 (full range of the fill bar counts as adverse)


def test_no_lookahead_truncating_after_the_window_changes_nothing():
    rng = np.random.default_rng(11)
    n = 1500
    c = 100 + np.cumsum(rng.normal(0, 0.4, n))
    o = np.concatenate([[100.0], c[:-1]]) + rng.normal(0, 0.05, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.3, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.3, n))
    sp = np.full(n, 0.04)
    nt = 300
    start = np.arange(10, 10 + nt * 4, 4)
    side = np.where(rng.random(nt) < 0.5, 1, -1)
    fill = np.where(side > 0, o[start] + sp[start], o[start])
    dd = rng.uniform(0.5, 3.0, nt)
    kmult = np.array([Q.SPEC[v][0] for v in P.VARS])
    tmode = np.array([Q.SPEC[v][1] for v in P.VARS], np.int64)

    # the audit and the variants of a trade need bars start .. start + 63 only
    for q in (0, 57, 120, 250):
        full = P._audit(o, h, l, c, sp, side[q:q + 1], start[q:q + 1], fill[q:q + 1], dd[q:q + 1], np.zeros(1, bool), np.zeros(1, bool))
        m = start[q] + 64                                     # bars 0 .. start + 63: exactly the window
        cut = P._audit(o[:m].copy(), h[:m].copy(), l[:m].copy(), c[:m].copy(), sp[:m].copy(), side[q:q + 1], start[q:q + 1], fill[q:q + 1], dd[q:q + 1],
                       np.zeros(1, bool), np.zeros(1, bool))
        for k in full:
            assert np.array_equal(full[k], cut[k], equal_nan=True), k
        va = P.variant_arrays(o, h, l, c, sp, side[q:q + 1], start[q:q + 1], fill[q:q + 1], dd[q:q + 1], np.zeros(1, np.int64))
        vc = P.variant_arrays(o[:m].copy(), h[:m].copy(), l[:m].copy(), c[:m].copy(), sp[:m].copy(), side[q:q + 1], start[q:q + 1], fill[q:q + 1], dd[q:q + 1],
                              np.zeros(1, np.int64))
        for x, y in zip(va, vc):
            assert np.array_equal(x, y, equal_nan=True)
    # one bar fewer than the window: the trade is incomplete, not a different trade
    q = 10
    m = start[q] + 63
    vc = P.variant_arrays(o[:m].copy(), h[:m].copy(), l[:m].copy(), c[:m].copy(), sp[:m].copy(), side[q:q + 1], start[q:q + 1], fill[q:q + 1], dd[q:q + 1],
                          np.zeros(1, np.int64))
    va = P.variant_arrays(o, h, l, c, sp, side[q:q + 1], start[q:q + 1], fill[q:q + 1], dd[q:q + 1], np.zeros(1, np.int64))
    done = va[1][0] < m                                       # variants that exit before the cut are unchanged
    assert (vc[0][0][done] == 0).all() and np.array_equal(vc[1][0][done], va[1][0][done])
    assert (vc[0][0][~done] == 2).all()


def test_random_entries_same_side_same_part_complete_window_deterministic():
    n = 3000
    t = T0 + 3600 * np.arange(n, dtype=np.int64)
    rng0 = np.random.default_rng(3)
    A = np.full(n, 1.0)
    A[:5] = np.nan
    ok = np.ones(n, bool)
    ok[100:200] = False
    u = {"t": t, "o": 100 + rng0.normal(0, 1, n), "h": np.zeros(n), "l": np.zeros(n), "c": np.zeros(n), "A": A, "sp": np.full(n, 0.1), "ok": ok}
    bnd = int(t[1800])
    m = 500
    side = np.where(rng0.random(m) < 0.5, 1, -1)
    stop_a = rng0.uniform(0.5, 3, m)
    part = (rng0.random(m) < 0.4).astype(np.int64)
    s1 = P.random_entries(u, side, stop_a, part, bnd, np.random.default_rng([P.SEED_P1, 1, 0, 0]))
    s2 = P.random_entries(u, side, stop_a, part, bnd, np.random.default_rng([P.SEED_P1, 1, 0, 0]))
    assert all(np.array_equal(x, y) for x, y in zip(s1, s2))
    start, fill, dd, valid = s1
    assert valid.all()
    assert (start >= 6).all() and (start + P.WINDOW - 1 <= n - 1).all() and ok[start].all()        # complete window, hour test, A known at the signal bar
    assert ((t[start] >= bnd) == (part == 1)).all()                                                 # same part as the real trade
    assert np.allclose(dd, stop_a * A[start - 1])                                                   # same stop distance in A
    assert np.allclose(fill, np.where(side > 0, u["o"][start] + 0.1, u["o"][start]))
    s3 = P.random_entries(u, side, stop_a, part, bnd, np.random.default_rng([P.SEED_P1, 2, 0, 0]))
    assert not np.array_equal(s3[0], start)


def test_modules_do_not_use_the_random_benchmark_or_level_kernels():
    root = Path(__file__).resolve().parents[1] / "p3_stopaudit"
    for f in root.glob("*.py"):
        txt = f.read_text()
        for line in txt.splitlines():
            if line.startswith(("import ", "from ")):
                assert "randbench" not in line and "p3_levels" not in line and "levels" not in line.split()[1], (f.name, line)
