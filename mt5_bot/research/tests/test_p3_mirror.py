# -*- coding: utf-8 -*-
"""Tests of section 3i (research/p3_mirror). HAND-BUILT bars and seeded random walks, used only to test code."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_indicators import kernel as K  # noqa: E402
from research.p3_mirror import kernel as M  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402

NAN = float("nan")
T0 = 1_262_304_000 + 3600 * 24 * 2


def flat(n, level=100.0):
    n = n + 300
    return pd.DataFrame({"time": T0 + 3600 * np.arange(n, dtype=np.int64), "open": level, "high": level, "low": level, "close": level,
                         "tick_volume": 1.0})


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


def both(b, rows, sp=0.0, ok=None):
    """(original E1 raw result, mirror result, signal arrays, bars arrays)."""
    n = len(b)
    o, h, l, c = (b[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    spa = np.full(n, sp)
    okb = np.ones(n, bool) if ok is None else ok
    sa = K.signal_arrays(mk(rows))
    swh, swl = core.swing_known(h, l)
    orig = K.run_arrays(o, h, l, c, spa, okb, swh, swl, sa, K.EXITS["E1"])
    mir = M.run_arrays(o, h, l, c, spa, okb, sa)
    return orig, mir


def pnl(res, side, q=0):
    return side * (res.exit_px[q] - res.fill[q])


def test_mirror_is_minus_the_original_at_target_and_stop_zero_cost():
    # original long at the open of bar 5 (100), stop 98 (D = 2), target 104. Price reaches 104 on bar 8: original wins +4.
    b = flat(30)
    setbar(b, 8, 100, 104.5, 100, 104)
    orig, mir = both(b, [mrow(4, 1, 98.0)])
    assert orig.status[0] == 0 and mir.status[0] == 0 and orig.reason[0] == core.RS_TARGET and mir.reason[0] == core.RS_STOP
    assert pnl(orig, 1) == pytest.approx(4.0) and pnl(mir, -1) == pytest.approx(-4.0)
    assert mir.fill[0] == orig.fill[0] and mir.stop[0] == 104.0 and mir.tgt_px[0] == 98.0     # stop at the original's target, target at its stop
    assert mir.i_ent[0] == orig.i_ent[0] == 5 and mir.i_exit[0] == orig.i_exit[0] == 8
    assert mir.dist[0] == pytest.approx(4.0)                                                  # own risk = the original's 2 R distance
    # original ends at its stop on bar 7: the mirror reaches its target
    b = flat(30)
    setbar(b, 7, 100, 100, 97.5, 98)
    orig, mir = both(b, [mrow(4, 1, 98.0)])
    assert orig.reason[0] == core.RS_STOP and mir.reason[0] == core.RS_TARGET
    assert pnl(orig, 1) == pytest.approx(-2.0) and pnl(mir, -1) == pytest.approx(2.0)
    # R on the mirror's own risk: +2 on a 4 distance
    assert mir.side[0] == -1 and (mir.side[0] * (mir.exit_px[0] - mir.fill[0]) / mir.dist[0]) == pytest.approx(0.5)
    # short original: mirrored long
    b = flat(30)
    setbar(b, 8, 100, 100, 95.5, 96)
    orig, mir = both(b, [mrow(4, -1, 102.0)])
    assert orig.reason[0] == core.RS_TARGET and mir.reason[0] == core.RS_STOP and mir.side[0] == 1
    assert pnl(orig, -1) == pytest.approx(4.0) and pnl(mir, 1) == pytest.approx(-4.0)


def test_time_exit_price_pnl_is_minus_the_original_too():
    b = flat(100)
    setbar(b, 20, 100, 100.5, 99.5, 100.4)          # inside both bands, price drifts 0.4 up at the 64th bar close
    for i in range(5, 69):
        setbar(b, i, 100, 100.3, 99.8, 100.3)
    orig, mir = both(b, [mrow(4, 1, 98.0)])
    assert orig.reason[0] == core.RS_TIME and mir.reason[0] == core.RS_TIME
    assert orig.i_exit[0] == mir.i_exit[0] == 5 + 63
    assert pnl(mir, -1) == pytest.approx(-pnl(orig, 1))
    # the R is NOT minus: different denominators (D against 2 D)
    r_o = pnl(orig, 1) / orig.dist[0]
    r_m = pnl(mir, -1) / mir.dist[0]
    assert r_m == pytest.approx(-r_o / 2.0)


def test_floor_and_cap_decide_which_signals_exist():
    b = flat(30)
    orig, mir = both(b, [mrow(4, 1, 99.9, A=2.0)])           # raw stop 0.1 < 0.5 A = 1: floored to 1
    assert mir.floored[0] and mir.d_orig[0] == pytest.approx(1.0) and mir.stop[0] == pytest.approx(102.0) and mir.tgt_px[0] == pytest.approx(99.0)
    orig, mir = both(b, [mrow(4, 1, 90.0, A=2.0)])           # raw 10 > 4 A = 8: the original is dropped, so is the mirror
    assert orig.status[0] == core.ST_FAR and mir.status[0] == core.ST_FAR
    assert (mir.status == orig.status).all()


def test_order_type_mapping_market_limit_stop():
    n = 40
    # original LIMIT long at 98 -> mirror STOP SELL at 98 (fills when the price falls to 98, at the bid)
    b = flat(n)
    setbar(b, 6, 100, 100, 97.8, 98.5)
    orig, mir = both(b, [mrow(4, 1, 96.0, etype="limit", price=98.0, expire=5)])
    assert orig.status[0] == 0 and mir.status[0] == 0 and mir.side[0] == -1
    assert mir.i_ent[0] == 6 and mir.fill[0] == 98.0                  # stop entry at the same price
    assert mir.stop[0] == pytest.approx(98.0 + 4.0) and mir.tgt_px[0] == pytest.approx(96.0)
    # a bar that gaps BELOW the order price fills the mirror stop entry at the open (worse for the mirror's price, like any stop entry)
    b = flat(n)
    setbar(b, 6, 97.0, 97.5, 96.8, 97.2)
    orig, mir = both(b, [mrow(4, 1, 95.0, etype="limit", price=98.0, expire=5)])
    assert mir.fill[0] == 97.0 and orig.fill[0] == 97.0               # limit buy fills at the open too (price improvement); levels stay on 98
    assert mir.stop[0] == pytest.approx(98.0 + 2 * 3.0) and mir.tgt_px[0] == pytest.approx(98.0 - 3.0)
    # original STOP long at 102 -> mirror LIMIT SELL at 102 (fills when the bid high reaches 102)
    b = flat(n)
    setbar(b, 6, 100, 102.2, 100, 101)
    orig, mir = both(b, [mrow(4, 1, 99.0, etype="stop", price=102.0, expire=5)])
    assert orig.status[0] == 0 and mir.status[0] == 0 and mir.side[0] == -1
    assert mir.i_ent[0] == 6 and mir.fill[0] == 102.0
    assert mir.stop[0] == pytest.approx(102.0 + 6.0) and mir.tgt_px[0] == pytest.approx(99.0)
    # market -> market at the same open
    b = flat(n)
    setbar(b, 5, 101.0, 101.0, 101.0, 101.0)
    orig, mir = both(b, [mrow(4, 1, 99.0)])
    assert orig.i_ent[0] == mir.i_ent[0] == 5 and mir.fill[0] == 101.0
    # nothing fills -> mirror does not fill either
    orig, mir = both(flat(n), [mrow(4, 1, 96.0, etype="limit", price=98.0, expire=3)])
    assert orig.status[0] == core.ST_NOFILL and mir.status[0] == core.ST_NOFILL


def test_fill_bar_rules_for_the_mirror_orders():
    # mirror stop entry (original limit): in the fill bar the target does NOT count, the stop does
    b = flat(40)
    setbar(b, 6, 100, 100, 94.0, 95.0)               # falls through 98 and through the mirror target 96 in the fill bar
    orig, mir = both(b, [mrow(4, 1, 96.0, etype="limit", price=98.0, expire=5)])
    assert mir.i_ent[0] == 6 and mir.i_exit[0] > 6                      # the target of the fill bar is not taken
    # mirror limit entry (original stop): target does not count in the fill bar either
    b = flat(40)
    setbar(b, 6, 100, 102.5, 98.0, 99.0)             # fills the sell limit at 102 and would also touch the target 99
    orig, mir = both(b, [mrow(4, 1, 99.0, etype="stop", price=102.0, expire=5)])
    assert mir.i_ent[0] == 6 and mir.i_exit[0] > 6


def test_bid_ask_sides():
    sp = 0.4
    # mirror SHORT of a long original: fills at the bid open (original fills at the ask open)
    b = flat(40)
    orig, mir = both(b, [mrow(4, 1, 98.0)], sp=sp)
    assert orig.fill[0] == pytest.approx(100.4) and mir.fill[0] == pytest.approx(100.0)
    # levels from the ORIGINAL fill: stop level 98.4 (D = 2.4... raw = 100.4 - 98), target level = 100.4 + 4.8
    D = 100.4 - 98.0
    assert mir.stop[0] == pytest.approx(100.4 + 2 * D) and mir.tgt_px[0] == pytest.approx(100.4 - D)
    assert mir.dist[0] == pytest.approx(mir.stop[0] - 100.0)           # own risk from the bid fill
    # the short's stop is hit by the ASK: ask high = high + sp
    st_lvl = mir.stop[0]
    b = flat(40)
    setbar(b, 8, 100, st_lvl - sp - 0.01, 100, 100)                    # ask high just below the stop: no exit
    orig, mir = both(b, [mrow(4, 1, 98.0)], sp=sp)
    assert mir.reason[0] != core.RS_STOP
    b = flat(40)
    setbar(b, 8, 100, st_lvl - sp + 0.01, 100, 100)                    # ask high just above: stopped at the stop level
    orig, mir = both(b, [mrow(4, 1, 98.0)], sp=sp)
    assert mir.reason[0] == core.RS_STOP and mir.exit_px[0] == pytest.approx(st_lvl) and mir.i_exit[0] == 8
    # its target is hit by the ASK low: low + sp <= target
    tg = mir.tgt_px[0]
    b = flat(40)
    setbar(b, 8, 100, 100, tg - sp + 0.01, 100)                        # ask low just above target: no
    orig, mir = both(b, [mrow(4, 1, 98.0)], sp=sp)
    assert mir.reason[0] != core.RS_TARGET
    b = flat(40)
    setbar(b, 8, 100, 100, tg - sp - 0.01, 100)
    orig, mir = both(b, [mrow(4, 1, 98.0)], sp=sp)
    assert mir.reason[0] == core.RS_TARGET and mir.exit_px[0] == pytest.approx(tg)
    # mirror LONG of a short original: fills at the ask open; exits on the bid (stop: bid low <= stop, target: bid high >= target)
    b = flat(40)
    orig, mir = both(b, [mrow(4, -1, 102.0)], sp=sp)
    assert orig.fill[0] == pytest.approx(100.0) and mir.fill[0] == pytest.approx(100.4) and mir.side[0] == 1
    D = 102.0 - 100.0
    assert mir.stop[0] == pytest.approx(100.0 - 2 * D) and mir.tgt_px[0] == pytest.approx(100.0 + D)
    b = flat(40)
    setbar(b, 8, 100, mir.tgt_px[0] + 0.01, 100, 100)
    orig, mir = both(b, [mrow(4, -1, 102.0)], sp=sp)
    assert mir.reason[0] == core.RS_TARGET
    # the time exit: long at the bid close, short at close + spread
    b = flat(100)
    orig, mir = both(b, [mrow(4, 1, 98.0)], sp=sp)
    assert mir.reason[0] == core.RS_TIME and mir.exit_px[0] == pytest.approx(100.0 + sp)           # the short mirror covers at the ask
    orig, mir = both(b, [mrow(4, -1, 102.0)], sp=sp)
    assert mir.reason[0] == core.RS_TIME and mir.exit_px[0] == pytest.approx(100.0)                # the long mirror sells at the bid


def test_oco_pairs_become_pairs_of_limit_orders():
    # I13-like: buy stop 102 / sell stop 98 (original), each stopped at the opposite end. Mirror: sell LIMIT at 102 / buy LIMIT at 98.
    b = flat(40)
    setbar(b, 6, 100, 102.3, 100, 101)                  # touches 102 only: the mirror short limit fills, the long limit is cancelled
    rows = [mrow(4, 1, 98.0, etype="stop", price=102.0, expire=3, oco=1), mrow(4, -1, 102.0, etype="stop", price=98.0, expire=3, oco=1)]
    orig, mir = both(b, rows)
    assert mir.status[0] == 0 and mir.side[0] == -1 and mir.fill[0] == 102.0
    assert mir.status[1] == K.ST_OCO
    b = flat(40)
    setbar(b, 6, 100, 100, 97.7, 99)                    # touches 98 only
    orig, mir = both(b, rows)
    assert mir.status[1] == 0 and mir.side[1] == 1 and mir.fill[1] == 98.0 and mir.status[0] == K.ST_OCO


def test_one_position_rule_per_definition():
    b = flat(100)
    orig, mir = both(b, [mrow(4, 1, 98.0), mrow(10, 1, 98.0), mrow(80, 1, 98.0)])
    assert list(mir.status) == [0, core.ST_BLOCKED, 0]
    assert list(orig.status) == list(mir.status)


def test_prefix_invariance_of_mirror_trades():
    rng = np.random.default_rng(4)
    n = 1500
    c = 100 + np.cumsum(rng.normal(0, 0.5, n))
    o = np.concatenate(([100.0], c[:-1]))
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.3, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.3, n))
    sp = np.full(n, 0.05)
    ok = np.ones(n, bool)
    idx = np.arange(5, n - 70, 7)
    rows = pd.DataFrame({"i_sig": idx, "side": np.where(idx % 2 == 0, 1, -1), "entry_type": "market", "entry_price": NAN,
                         "stop_price": np.where(idx % 2 == 0, c[idx] - 2.0, c[idx] + 2.0), "expire_bars": 0, "cancel_level": NAN, "cancel_side": 0,
                         "natural_target": NAN, "A": 1.5, "sdist_a": NAN, "oco": 0})
    lim = rows.index[::5]
    rows.loc[lim, "entry_type"] = "limit"
    rows.loc[lim, "entry_price"] = np.where(rows.loc[lim, "side"] > 0, c[idx[lim]] - 0.8, c[idx[lim]] + 0.8)
    rows.loc[lim, "expire_bars"] = 6
    sa = K.signal_arrays(rows)
    full = M.run_arrays(o, h, l, c, sp, ok, sa)
    assert (full.status == 0).sum() > 30
    cut = 900
    pre = rows[rows["i_sig"] < cut - 80]
    sp_ = K.signal_arrays(pre)
    part = M.run_arrays(o[:cut], h[:cut], l[:cut], c[:cut], sp[:cut], ok[:cut], sp_)
    m = len(pre)
    done = full.status[:m] == 0
    assert (part.status[:m][done] == 0).all() and (full.i_exit[:m][done] < cut).all()
    for k in ("fill", "exit_px", "stop", "dist", "i_ent", "i_exit"):
        np.testing.assert_array_equal(getattr(full, k)[:m][done], getattr(part, k)[:m][done])
    np.testing.assert_array_equal(full.status[:m], part.status[:m])


def test_mirror_symmetry_on_a_mirrored_price_series_is_not_the_original():
    """Sanity: at zero cost the mirror of the long original equals the original SHORT signal's trade only up to the stop / target swap."""
    b = flat(40)
    setbar(b, 8, 100, 104.5, 100, 104)
    orig, mir = both(b, [mrow(4, 1, 98.0)])
    # a short with stop 104 / target 96 on the same bars is the mirror of nothing: it stops at 104 on bar 8, like the mirror does
    orig_s, _ = both(b, [mrow(4, -1, 104.0)])
    assert orig_s.i_exit[0] == mir.i_exit[0] and orig_s.exit_px[0] == mir.exit_px[0]
