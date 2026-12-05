import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import itre_reference as R  # noqa: E402


def bar(o, h, l, c):
    return {"o": o, "h": h, "l": l, "c": c}


def test_box_membership_gold_and_japan():
    # gold 01:05 - 08:59: first bar 01:15, last bar 08:45, 01:00 and 09:00 are out
    ok = [m for m in range(0, 24 * 60, 15) if R.box_bar_inside(m, 65, 539)]
    assert ok[0] == 75 and ok[-1] == 525 and len(ok) == 31
    # japan 19:00 - 01:59 (wrapped): 19:00..23:45 and 00:00..01:45
    ok = [m for m in range(0, 24 * 60, 15) if R.box_bar_inside(m, 19 * 60, 119)]
    assert 19 * 60 in ok and 23 * 60 + 45 in ok and 0 in ok and 105 in ok and 120 not in ok and 18 * 60 + 45 not in ok


def make_m15():
    # index 0 = forming bar; 1 = last completed; older with larger index. Lows hand-made.
    lows = [100, 105, 104, 103, 96, 103, 104, 105, 110, 111, 112]
    closes = [101, 106, 105, 104, 99, 104, 105, 106, 111, 112, 113]
    return [bar(c, l + 5, l, c) for l, c in zip(lows, closes)]


def test_fractal_pool_found_and_integrity():
    m = make_m15()
    # k = 4 is a fractal low (96 below 104,103,103,104)... min of neighbours is 103
    assert R.fractal_pools(m, 1, ref_x=105.0, j_last=1, kmin=3, kmax=8) == 96
    # a later close at or below the level kills it
    m2 = make_m15()
    m2[2]["c"] = 96
    assert R.fractal_pools(m2, 1, 105.0, 1, 3, 8) is None
    # the level must lie below the reference price
    assert R.fractal_pools(m, 1, 95.0, 1, 3, 8) is None
    # bars that closed after the sweep started (index < j_last) are not tested
    assert R.fractal_pools(m2, 1, 105.0, 3, 3, 8) == 96


def test_fractal_short_is_the_mirror():
    m = make_m15()
    mirrored = [bar(-b["o"], -b["l"], -b["h"], -b["c"]) for b in m]  # a market upside down
    long_level = R.fractal_pools(m, 1, 105.0, 1, 3, 8)
    short_level = R.fractal_pools(mirrored, -1, 105.0, 1, 3, 8)
    assert long_level == 96 and short_level == 96  # x-space of the mirrored short equals the long level


def test_depth_and_volume_bounds():
    atr = 10.0
    assert R.sweep_depth_ok(1.2, atr) and R.sweep_depth_ok(8.5, atr)
    assert not R.sweep_depth_ok(1.19, atr) and not R.sweep_depth_ok(8.51, atr)
    assert R.volume_ok(100, 130, 100.0) is True and R.volume_ok(129, 120, 100.0) is False


def m1_bars():
    # shift 0 unused. Falling then reversing: lowest low at shift 4.
    rows = [None,
            bar(100.6, 102.4, 100.5, 102.2),   # 1 trigger candidate
            bar(100.4, 100.8, 100.0, 100.5),   # 2
            bar(100.3, 100.5, 99.9, 100.4),    # 3
            bar(100.2, 100.6, 99.5, 100.3),    # 4  lowest low
            bar(100.9, 101.3, 100.1, 100.2),   # 5
            bar(101.2, 101.6, 100.8, 100.9),   # 6
            bar(101.5, 101.8, 101.1, 101.2),   # 7
            bar(101.4, 101.9, 101.3, 101.5),   # 8
            bar(101.6, 102.0, 101.2, 101.4),   # 9
            bar(101.8, 102.1, 101.5, 101.6),   # 10
            bar(101.8, 102.1, 101.5, 101.6), bar(1, 1, 1, 1), bar(1, 1, 1, 1), bar(1, 1, 1, 1), bar(1, 1, 1, 1)]
    return rows


def test_micro_lh_and_trigger():
    m1 = m1_bars()
    idx, lh = R.micro_lh(m1, 1)
    assert idx == 4 and lh == 101.9          # highest high over shifts 4..8
    # make the trigger bar clear the micro lower-high, with body and gap
    m1[1] = bar(101.0, 102.6, 101.9, 102.5)   # not a valid bar (low above open): use a proper one below
    m1[1] = bar(101.9, 102.7, 101.85, 102.6)
    s, b, f = R.trigger_ok(m1, 1, pool_x=100.0)
    assert s and b                      # close 102.6 > 101.9 and > pool, body 0.7 >= 0.55*0.85
    assert f is True or f is False
    # FVG: Low[1] > High[3]
    assert (m1[1]["l"] > m1[3]["h"]) == f
    assert f                            # 101.85 > 100.5


def test_tie_takes_most_recent_low():
    m1 = [None] + [bar(10, 11, 9, 10) for _ in range(15)]
    idx, _ = R.micro_lh(m1, 1)
    assert idx == 1


def test_stretch_cases_and_limit_price():
    assert R.stretch_case(0.75, 1.0) == "A" and R.stretch_case(0.76, 1.0) == "B"
    assert R.stretch_case(1.35, 1.0) == "B" and R.stretch_case(1.36, 1.0) == "C"
    m1 = m1_bars()
    m1[1] = bar(101.9, 102.7, 102.0, 102.6)
    assert abs(R.limit_price(m1, 1) - (m1[3]["h"] + 0.5 * (102.0 - m1[3]["h"]))) < 1e-12
    # short: Low[3] - 0.5*(Low[3] - High[1])
    sh = {1: bar(50, 51.0, 49.0, 49.5), 3: bar(52, 53, 52.0, 52.5)}
    assert abs(R.limit_price(sh, -1) - (52.0 - 0.5 * (52.0 - 51.0))) < 1e-12


def test_stop_and_clamp():
    atr = 4.0
    sl = R.initial_stop(1, 2000.0, atr, spread=0.1)
    assert abs(sl - (2000.0 - 0.6)) < 1e-12
    ss = R.initial_stop(-1, 2000.0, atr, spread=0.1)
    assert abs(ss - (2000.0 + 0.6 + 0.1)) < 1e-12
    # entry 0.3 above the stop: risk 0.3 < 0.30*4 = 1.2 -> padded to 0.35*4 = 1.4
    out = R.clamp(1, 2000.9, 2000.6, atr)
    assert out is not None and abs(out[1] - 1.4) < 1e-12 and abs(out[0] - (2000.9 - 1.4)) < 1e-12
    # risk 5.7 > 1.40*4 = 5.6 -> abort ; 5.6 exactly is allowed
    assert R.clamp(1, 2005.7, 2000.0, atr) is None
    assert R.clamp(1, 2005.6, 2000.0, atr) is not None
    # stop on the wrong side
    assert R.clamp(1, 2000.0, 2001.0, atr) is None
    # short mirror
    out = R.clamp(-1, 1999.5, 2000.0, atr)
    assert out is not None and abs(out[1] - 1.4) < 1e-12 and abs(out[0] - (1999.5 + 1.4)) < 1e-12


def test_lot_formula_gold_and_minimum():
    # gold: tick 0.01, tick value 1.0 USD per lot per tick, step 0.01. R = 3.0, equity 10000, 0.5%
    assert R.lot_size(10000, 0.005, 3.0, 0.01, 1.0, 0.01, 0.01, 100) == 0.16
    # R = 30 -> 0.016 -> floor to 0.01
    assert R.lot_size(10000, 0.005, 30.0, 0.01, 1.0, 0.01, 0.01, 100) == 0.01
    # below the minimum: minimum used (reading M19)
    assert R.lot_size(1000, 0.005, 30.0, 0.01, 1.0, 0.01, 0.01, 100) == 0.01
    # throttled risk 0.25% halves the size
    assert R.lot_size(10000, 0.0025, 3.0, 0.01, 1.0, 0.01, 0.01, 100) == 0.08
    # index: step 0.1
    assert R.lot_size(10000, 0.005, 120.0, 0.1, 0.0066, 0.1, 0.1, 100) == 6.3


def test_stage_levels_and_partials():
    lv = R.stage_levels(1, 2000.0, 3.0)
    assert lv == {"tp": 2013.5, "s1": 2004.5, "s2": 2009.0, "be": 2000.45}
    lv = R.stage_levels(-1, 2000.0, 3.0)
    assert lv["tp"] == 1986.5 and lv["s1"] == 1995.5 and lv["be"] == 1999.55
    assert R.partial_volume(0.16, 0.40, 0.01) == 0.06
    assert R.partial_volume(0.02, 0.40, 0.01) == 0.0       # below the minimum volume: nothing closed
    assert R.partial_volume(0.05, 0.40, 0.01) == 0.02


def test_stage2_whichever_comes_first():
    # opposing target at 2.5 R (>= 2.2 R) comes before +3.0 R
    assert R.stage2_level(1, 2000.0, 4.0, 2010.0) == 2010.0
    # opposing target at 2.0 R (< 2.2 R): ignored, +3.0 R is used
    assert R.stage2_level(1, 2000.0, 4.0, 2008.0) == 2012.0
    # opposing target beyond +3.0 R: +3.0 R comes first
    assert R.stage2_level(1, 2000.0, 4.0, 2020.0) == 2012.0
    # short
    assert R.stage2_level(-1, 2000.0, 4.0, 1990.0) == 1990.0


def test_trail_ratchet_invariants():
    entry, risk, atr, pt = 2000.0, 3.0, 4.0, 0.01
    # long: fractal low 2006.0 -> candidate 2005.2 ; chandelier high 2012 - 4.8 = 2007.2 (tighter)
    new = R.trail_new_sl(1, entry, risk, cur_sl=2000.45, price=2011.0, fractal_x=2006.0, chand_x=2012.0, atr=atr, point=pt)
    assert abs(new - 2007.2) < 1e-9
    # never below break-even: candidates under 2000.45 are dropped
    assert R.trail_new_sl(1, entry, risk, 2000.45, 2011.0, fractal_x=2000.0, chand_x=2003.0, atr=atr, point=pt) is None
    # must beat the current stop by more than 2 points
    assert R.trail_new_sl(1, entry, risk, 2007.19, 2011.0, 2006.0, 2012.0, atr, pt) is None
    assert R.trail_new_sl(1, entry, risk, 2007.17, 2011.0, 2006.0, 2012.0, atr, pt) is not None
    # must stay below price minus the stops distance
    assert R.trail_new_sl(1, entry, risk, 2000.45, 2005.0, 2006.0, 2012.0, atr, pt, stops_dist=0.0) is None
    # short mirror: x-space values are negated prices
    new = R.trail_new_sl(-1, entry, risk, cur_sl=1999.55, price=1989.0, fractal_x=-1994.0, chand_x=-1988.0, atr=atr, point=pt)
    assert abs(new - 1992.8) < 1e-9


def test_impulse_three_bars_long_and_short():
    up = [None, bar(102.0, 103.1, 101.9, 103.0), bar(101.0, 102.1, 100.9, 102.0), bar(100.0, 101.1, 99.9, 101.0)]
    assert R.impulse_ok(up, 1)                       # joint body 3.0 of joint range 3.2
    dn = [None, bar(101.0, 101.1, 99.9, 100.0), bar(102.0, 102.1, 100.9, 101.0), bar(103.0, 103.1, 101.9, 102.0)]
    assert R.impulse_ok(dn, -1) and not R.impulse_ok(dn, 1)
    # one bar closes against the direction: no impulse
    mixed = [None, up[1], bar(102.0, 102.1, 100.9, 101.0), up[3]]
    assert not R.impulse_ok(mixed, 1)
    # closes rise but wicks are long: joint body below 55% of joint range
    wicky = [None, bar(100.4, 103.0, 99.0, 100.6), bar(100.2, 103.0, 99.0, 100.4), bar(100.0, 103.0, 99.0, 100.2)]
    assert not R.impulse_ok(wicky, 1)
    # close not beyond the close before
    flat = [None, bar(101.9, 102.1, 101.8, 102.0), bar(101.0, 102.1, 100.9, 102.0), bar(100.0, 101.1, 99.9, 101.0)]
    assert not R.impulse_ok(flat, 1)


def test_kz2_box_is_the_session_before():
    assert R.kz2_box(9 * 60, 14 * 60 + 30) == (540, 869)        # gold: 09:00 .. 14:29
    assert R.kz2_box(2 * 60, 16 * 60 + 30) == (120, 989)        # Japan: 02:00 .. 16:29
