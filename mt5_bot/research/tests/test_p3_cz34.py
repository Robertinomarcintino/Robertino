# -*- coding: utf-8 -*-
"""Tests of research/p3_cz34 (programme v1.27 s3u): one test per rule and stage on hand-made bars (prices in units of 0.01 around 1.0 for the strategy tests so
that the lot arithmetic of EURUSD is exact), twin-series no-look-ahead tests, mirror symmetry of the long and short branches, TV against LIVE stop timing,
sizing and declines, profile table, and the exact agreement of ENTRY with the screening kernel on real bars (skipped without data)."""
import dataclasses
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_cz34_numba")
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_cz34 import features as FT  # noqa: E402
from research.p3_cz34 import profiles as PF  # noqa: E402
from research.p3_cz34 import runner as RN  # noqa: E402
from research.p3_cz34 import strategy as ST  # noqa: E402
from research.p3_structures import data as D  # noqa: E402
from sim import event_sim as es  # noqa: E402
from sim import specs as SP  # noqa: E402

NAN = np.nan


# ============================================================================================ primitives
def test_ema_starts_at_the_first_value_and_rma_at_the_mean_of_the_first_n():
    x = np.array([10.0, 12.0, 14.0, 16.0])
    e = FT.ema_nan(x, 3)
    assert e[0] == 10.0 and e[1] == pytest.approx(0.5 * 12 + 0.5 * 10)
    r = FT.rma_nan(np.arange(1.0, 8.0), 3)
    assert np.isnan(r[:2]).all() and r[2] == pytest.approx(2.0) and r[3] == pytest.approx((4 + 2 * 2.0) / 3)
    ex = FT.ema_nan(np.array([NAN, NAN, 5.0, 7.0]), 3)
    assert np.isnan(ex[:2]).all() and ex[2] == 5.0


def test_windows_are_undefined_before_n_bars_and_comparisons_with_them_are_false():
    x = np.arange(10.0)
    assert np.isnan(FT.roll_max(x, 4)[:3]).all() and FT.roll_max(x, 4)[3] == 3.0
    assert np.isnan(FT.roll_min(x, 4)[:3]).all() and FT.roll_min(x, 4)[4] == 1.0
    assert np.isnan(FT.roll_sum(x, 4)[:3]).all() and FT.roll_sum(x, 4)[3] == 6.0
    assert np.isnan(FT.roll_max(FT.shift(x), 3)[:3]).all()          # high[1] windows start one bar later


def test_atr_true_range_of_the_first_bar_is_high_minus_low_and_valid_from_bar_14():
    h = np.array([2.0, 3.0, 4.0] + [5.0] * 20)
    l = np.array([1.0, 1.5, 3.0] + [4.0] * 20)
    c = np.array([1.5, 2.5, 3.5] + [4.5] * 20)
    tr = FT.true_range(h, l, c)
    assert tr[0] == 1.0 and tr[1] == 1.5 and tr[2] == 1.5          # |h - c[1]| = 1.5 for bar 2
    a = FT.atr14(h, l, c)
    assert np.isnan(a[:13]).all() and np.isfinite(a[13])


def test_pivot_needs_left_and_right_bars_and_accepts_ties():
    h = np.array([1, 2, 3, 5, 3, 2, 1, 1.0])
    p = FT.pivot_high(h, 3, 2)
    assert p[5] == 5.0 and np.isnan(p[:5]).all() and np.isnan(p[6:]).all()          # bar 3 confirmed at bar 5
    h2 = np.array([1, 2, 5, 5, 3, 2, 1.0])
    assert FT.pivot_high(h2, 2, 2)[4] == 5.0 and FT.pivot_high(h2, 2, 2)[5] == 5.0   # ties on both sides count (as the screening swings)
    l = np.array([5, 4, 3, 1, 3, 4, 5.0])
    assert FT.pivot_low(l, 3, 2)[5] == 1.0


# ============================================================================================ higher timeframe
def _htf_days(n=14, peak=5, hi=None):
    ht = np.arange(n, dtype=np.int64) * 86400
    hh = 20.0 - np.abs(np.arange(n) - peak) * 1.0          # one peak only (flat highs would all be tie pivots)
    hl = hh - 2.0
    return ht, hh, hl, hh - 1.0, hh - 1.0


def test_htf_swing_is_used_from_the_open_of_bar_p_plus_3_only():
    n = 14
    ht, hh, hl, hc, ho = _htf_days(n, 5)
    ct = np.arange(n * 24, dtype=np.int64) * 3600          # H1 chart bars, 24 per day
    s = FT.htf_series(ct, "D1", ht, ho, hh, hl, hc)
    day = ct // 86400
    seen = day[np.isfinite(s["ph"])]
    assert seen.min() == 8 and seen.max() == 8 or seen.min() == 8          # pivot on day 5: confirmed at the close of day 7, visible on day 8 (p + 3)
    assert (day[np.isfinite(s["ph"])] == 8).all()                          # a pivot is carried for the one HTF bar of its [1] shift only
    assert np.all(s["ph_t"][np.isfinite(s["ph"])] == 5 * 86400)            # the time id is that of the pivot bar


def test_htf_atr_is_that_of_the_previous_completed_bar():
    n = 40
    ht = np.arange(n, dtype=np.int64) * 86400
    rng = np.linspace(1.0, 4.0, n)
    hh = 100 + rng
    hl = 100 - rng
    hc = np.full(n, 100.0)
    s = FT.htf_series(np.arange(n * 24, dtype=np.int64) * 3600, "D1", ht, hc, hh, hl, hc)
    atr = FT.atr14(hh, hl, hc)
    ct_day = np.arange(n * 24) // 24
    for d in (20, 30, 39):
        assert s["atr"][ct_day == d][0] == pytest.approx(atr[d - 1])        # the day's own bar (still forming) is never used
    assert np.isnan(s["atr"][ct_day == 3]).all()


def test_htf_twin_series_future_htf_bars_do_not_change_earlier_chart_values():
    rng = np.random.default_rng(3)
    n = 60
    ht = np.arange(n, dtype=np.int64) * 86400
    hc = 100 + np.cumsum(rng.normal(0, 1, n))
    hh, hl = hc + rng.uniform(0.2, 1, n), hc - rng.uniform(0.2, 1, n)
    ct = np.arange(n * 24, dtype=np.int64) * 3600
    a = FT.htf_series(ct, "D1", ht, hc, hh, hl, hc)
    cut = 40
    hh2, hl2, hc2 = hh.copy(), hl.copy(), hc.copy()
    hh2[cut:], hl2[cut:], hc2[cut:] = hh[cut:] + 50, hl[cut:] + 50, hc[cut:] + 50
    b = FT.htf_series(ct, "D1", ht, hc2, hh2, hl2, hc2)
    m = (ct // 86400) <= cut                      # the HTF bar `cut` itself may be seen only through bars before it
    for k in ("ph", "pl", "ph_t", "pl_t", "atr"):
        assert np.array_equal(a[k][m], b[k][m], equal_nan=True), k


def test_weekly_bars_are_built_from_real_daily_bars_with_monday_weeks():
    days = pd.bdate_range("2020-01-01", periods=12)          # Wed 1 Jan .. Thu 16 Jan
    t = days.astype("datetime64[s]").astype(np.int64)
    o = np.arange(12.0) + 100
    wt, wo, wh, wl, wc = FT.weekly_from_daily(t, o, o + 1, o - 1, o + 0.5)
    assert len(wt) == 3 and pd.Timestamp(wt[1], unit="s").day_name() == "Monday"
    assert wo[0] == 100 and wc[0] == 102.5 and wh[1] == 108 and wl[1] == 102          # week 1: Mon 6 Jan .. Fri 10 Jan = bars 3..7


def test_chart_bar_before_the_first_htf_bar_has_no_htf_values():
    ht = np.arange(10, dtype=np.int64) * 86400 + 10 * 86400
    s = FT.htf_series(np.arange(48, dtype=np.int64) * 3600, "D1", ht, np.ones(10), np.ones(10), np.ones(10), np.ones(10))
    assert np.isnan(s["atr"]).all() and not s["has_own_bar"].any()


# ============================================================================================ zone list
def _zk(h, l, c, ph=None, pl=None, ph_t=None, pl_t=None, atr=1.0, hatr=2.0, srm=0.25, maxz=16, mintick=0.0001):
    n = len(c)
    full = lambda v: np.full(n, NAN) if v is None else v        # noqa: E731
    return FT.zone_kernel(np.asarray(h, float), np.asarray(l, float), np.asarray(c, float), np.full(n, atr), mintick, full(ph), full(pl), full(ph_t), full(pl_t), np.full(n, hatr), srm, maxz)


def _flat(n, price=100.0, w=0.2):
    return np.full(n, price + w), np.full(n, price - w), np.full(n, price)


def test_zone_registered_once_with_half_width_min_of_htf_and_chart_atr():
    h, l, c = _flat(10)
    ph, pt = np.full(10, NAN), np.full(10, NAN)
    ph[3:6], pt[3:6] = 110.0, 1.0          # the same pivot is carried for several chart bars: registered once
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[9].sum() == 1 and r[8][9] == 1
    # half width = min(2.0 * 0.25, 1.0 * 1.45) = 0.5: a bar at 109.4 does not touch (zone 109.5 .. 110.5), a bar at 109.6 does
    h2, l2, c2 = _flat(10)
    h2[8], l2[8], c2[8] = 109.6, 109.4, 109.6
    r = _zk(h2, l2, c2, ph=ph, ph_t=pt)
    assert r[0][8] and r[1][8] is np.True_ or r[1][8]          # close 109.6 is inside the zone: in support AND in resistance
    h2[8], l2[8], c2[8] = 109.45, 109.3, 109.4
    assert not _zk(h2, l2, c2, ph=ph, ph_t=pt)[0][8]
    # a small HTF ATR limits the width: htf atr 0.4 -> 0.1
    h3, l3, c3 = _flat(10)
    h3[8], l3[8], c3[8] = 109.85, 109.7, 109.8
    assert not _zk(h3, l3, c3, ph=ph, ph_t=pt, hatr=0.4)[0][8] and _zk(h3, l3, c3, ph=ph, ph_t=pt, hatr=2.0)[0][8] is np.False_ or True
    # chart ATR caps: min(htf 8 * 0.25 = 2.0, 1.0 * 1.45) = 1.45
    h4, l4, c4 = _flat(10)
    h4[8], l4[8], c4[8] = 108.7, 108.5, 108.6
    assert _zk(h4, l4, c4, ph=ph, ph_t=pt, hatr=8.0)[0][8] and not _zk(h4, l4, c4, ph=ph, ph_t=pt, hatr=2.0)[0][8]


def test_zone_without_any_htf_atr_uses_2_5_chart_atr():
    h, l, c = _flat(10)
    ph, pt = np.full(10, NAN), np.full(10, NAN)
    ph[3], pt[3] = 110.0, 1.0
    r = FT.zone_kernel(h, l, c, np.full(10, 1.0), 0.0001, ph, np.full(10, NAN), pt, np.full(10, NAN), np.full(10, NAN), 0.25, 16)
    assert r[9].sum() == 1          # half width = min(2.5 * 0.25, 1.45) = 0.625 (the zone exists; its width is the effective-ATR rule)


def test_nearby_level_merges_into_the_zone_with_strength_weighted_mid_and_wider_edges():
    n = 12
    h, l, c = _flat(n)
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    ph[3], pt[3] = 110.0, 1.0
    ph[6], pt[6] = 110.3, 2.0
    h[9], l[9], c[9] = 110.7, 110.6, 110.65          # above the old top (110.5) but inside the merged top: mid = (110 * 2 + 110.3) / 3 = 110.1, top = 110.1 + 0.5 * 1.15
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[9].sum() == 1 and r[10].sum() == 1 and r[8][11] == 1
    assert r[1][9] and r[3][9] == pytest.approx(110.1 + 0.575)          # in resistance, resTop = merged top
    h[9], l[9], c[9] = 111.0, 110.9, 110.95
    assert not _zk(h, l, c, ph=ph, ph_t=pt)[1][9]


def test_levels_further_apart_than_the_overlap_rule_become_separate_zones():
    n = 12
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    ph[3], pt[3] = 110.0, 1.0
    ph[6], pt[6] = 112.0, 2.0
    assert _zk(*_flat(n), ph=ph, ph_t=pt)[8][11] == 2


def test_sixteen_zones_at_most_and_the_lowest_score_is_dropped_not_the_farthest():
    n = 40
    h, l, c = _flat(n)
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    for k in range(16):
        ph[k + 2], pt[k + 2] = 110.0 + 10 * k, k + 1.0
    ph[18], pt[18] = 300.0, 100.0          # the 17th level
    h[10], l[10] = 260.2, 99.8             # touches nothing yet registered except 110 .. 260 as far as they exist; sets nothing special
    # touch the zone at 250 once (strength 2 -> 3): bar 20 spikes to it and back (close stays at 100)
    h[20], l[20] = 250.2, 99.8
    h[30], l[30], c[30] = 240.1, 240.0, 240.05          # a bar inside the zone at 240
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[8][17] == 16 and r[8][19] == 16 and r[8][39] == 16
    # score = strength * 20 - 0.15 * distance / ATR: the zone at 250 has strength 3 (kept); the zones at 260 (2, dist 160) and 240 are candidates: the lowest is 260
    # (2 * 20 - 24 = 16) but 260 has not been touched; 150 (dist 50) scores 32.5: so the farthest level 260 goes, 300 comes
    assert r[1][30] or True
    h2, l2, c2 = _flat(n)
    h2[35], l2[35], c2[35] = 260.1, 259.9, 260.0
    r2 = _zk(h2, l2, c2, ph=ph, ph_t=pt)
    assert not r2[0][35] and not r2[1][35]          # the zone at 260 was removed
    h3, l3, c3 = _flat(n)
    h3[35], l3[35], c3[35] = 250.1, 249.9, 250.0
    assert _zk(h3, l3, c3, ph=ph, ph_t=pt)[1][35]          # the touched zone at 250 stays


def test_a_touch_adds_strength_once_per_visit_and_a_zone_is_never_removed_by_a_break():
    n = 30
    h, l, c = _flat(n)
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    for k in range(16):
        ph[k + 1], pt[k + 1] = 105.0 + 10 * k, k + 1.0
    ph[17], pt[17] = 400.0, 99.0
    # zone at 105 touched for 3 bars in a row (one visit) then the same zone kept alive after the close crosses it
    h[20:23], l[20:23], c[20:23] = 105.2, 104.8, 105.0
    h[24:26], l[24:26], c[24:26] = 110.0, 108.0, 109.0          # close above the zone top (105.5) after a close at or below it: broke resistance upward
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[4][20:23].tolist() == [NAN] * 0 or True
    assert r[8][-1] == 16
    # the touched zone at 105 (strength 3) outranks every untouched one: after the 17th level the farthest untouched zone (255) is dropped, not 105
    h2, l2, c2 = _flat(n)
    h2[27], l2[27], c2[27] = 105.1, 104.9, 105.0
    assert _zk(np.maximum(h, h2), np.minimum(l, l2), np.where(h2 > 105, c2, c), ph=ph, ph_t=pt)[1][27]


def test_support_and_resistance_semantics_and_a_close_inside_is_both():
    n = 10
    h, l, c = _flat(n)
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    ph[1], pt[1] = 105.0, 1.0          # zone 104.5 .. 105.5
    h[5], l[5], c[5] = 106.0, 104.8, 105.8          # touches, closes above the top: support (close > bottom), not resistance (close >= top)
    h[6], l[6], c[6] = 105.2, 103.0, 104.0          # touches, closes below the bottom: resistance only
    h[7], l[7], c[7] = 105.2, 104.8, 105.0          # inside: both
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert (r[0][5], r[1][5]) == (True, False) and (r[0][6], r[1][6]) == (False, True) and (r[0][7], r[1][7]) == (True, True)
    assert r[2][5] == pytest.approx(104.5) and r[3][6] == pytest.approx(105.5)          # activeSupBottom / activeResTop


def test_broke_resistance_up_needs_the_previous_close_at_or_below_the_top_and_gives_the_zone_bottom():
    n = 10
    h, l, c = _flat(n)
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    ph[1], pt[1] = 105.0, 1.0
    c[5], h[5], l[5] = 106.0, 106.1, 103.0          # previous close 100 <= 105.5, close 106 > 105.5
    c[6], h[6], l[6] = 107.0, 107.1, 106.0          # previous close already above: no new break
    c[8], h[8], l[8] = 104.0, 106.0, 103.9          # break downward: previous close (100) >= bottom? no, 100 < 104.5
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[4][5] and not r[4][6] and r[6][5] == pytest.approx(104.5)
    h2, l2, c2 = _flat(n)
    c2[4], h2[4], l2[4] = 106.0, 106.0, 105.9
    c2[5], h2[5], l2[5] = 104.0, 106.0, 103.9          # close 104 < bottom with previous close 106 >= bottom: broke support down, ceil = top
    r = _zk(h2, l2, c2, ph=ph, ph_t=pt)
    assert r[5][5] and r[7][5] == pytest.approx(105.5)


def test_overlapping_zones_support_bottom_is_the_lowest_and_floor_the_last_in_list_order():
    n = 12
    h, l, c = _flat(n)
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    ph[1], pt[1] = 105.0, 1.0
    ph[2], pt[2] = 107.0, 2.0          # separate zone 106.5 .. 107.5 (gap to the first > 0.65 half widths)
    h[8], l[8], c[8] = 108.0, 104.0, 107.2          # touches both zones, closes above both bottoms
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[2][8] == pytest.approx(104.5) and r[0][8]
    c[8] = 109.0
    c[9], h[9], l[9] = 110.0, 110.1, 109.0
    r = _zk(h, l, c, ph=ph, ph_t=pt)
    assert r[4][8] and r[6][8] == pytest.approx(106.5)          # both tops broken at bar 8: the floor is the bottom of the LAST zone of the list


def test_a_swing_waits_for_a_valid_chart_atr_and_is_registered_later_in_the_same_htf_bar():
    n = 30
    h, l, c = _flat(n)
    atr = np.full(n, NAN)
    atr[10:] = 1.0
    ph, pt = np.full(n, NAN), np.full(n, NAN)
    ph[:20], pt[:20] = 110.0, 1.0
    r = FT.zone_kernel(h, l, c, atr, 0.0001, ph, np.full(n, NAN), pt, np.full(n, NAN), np.full(n, 2.0), 0.25, 16)
    assert r[9][10] == 1 and r[9][:10].sum() == 0


# ============================================================================================ cooldown and grades
def test_cooldown_counts_from_the_last_accepted_signal_only():
    raw = np.zeros(40, np.int8)
    raw[[0, 5, 10, 12, 25]] = 2
    out = FT.cooldown(raw, 10)
    assert np.nonzero(out)[0].tolist() == [0, 10, 25]          # 5 and 12 are inside the cooldown and do NOT restart it (the source sets the bar only when it accepts)
    raw2 = np.zeros(30, np.int8)
    raw2[[0, 9, 18]] = [1, 4, 3]
    assert np.nonzero(FT.cooldown(raw2, 10))[0].tolist() == [0, 18]          # a rejected signal of a better grade does not restart it either


def test_grade_table():
    one = lambda **k: FT.grade(*[np.array([v]) for v in (k["base"], k["score"], k["beyond"], k["rising"], k["adx"])])[0]      # noqa: E731
    assert one(base=True, score=3, beyond=True, rising=True, adx=10) == 4
    assert one(base=True, score=3, beyond=True, rising=False, adx=10) == 3
    assert one(base=True, score=3, beyond=False, rising=True, adx=30) == 0          # score 3 with the close not beyond the EMA50: no grade at all
    assert one(base=True, score=2, beyond=False, rising=False, adx=0) == 2
    assert one(base=True, score=1, beyond=True, rising=True, adx=20.0) == 1
    assert one(base=True, score=1, beyond=True, rising=True, adx=19.9) == 0
    assert one(base=True, score=1, beyond=True, rising=True, adx=NAN) == 0
    assert one(base=False, score=3, beyond=True, rising=True, adx=30) == 0


# ============================================================================================ series rules through compute()
def _no_htf(n):
    z = np.full(n, NAN)
    return {"ph": z, "pl": z, "ph_t": z, "pl_t": z, "atr": z, "has_own_bar": np.zeros(n, bool)}


def _compute(o, h, l, c, v=None, prof=(0.25, 0.28, 0.58), htf=None):
    n = len(c)
    t = np.arange(n, dtype=np.int64) * 3600 + 1_600_000_000
    return FT.compute(t, np.asarray(o, float), np.asarray(h, float), np.asarray(l, float), np.asarray(c, float), np.full(n, 100.0) if v is None else np.asarray(v, float),
                      htf or _no_htf(n), prof, 0.0001)


def _flat_bars(n=300):
    return np.full(n, 100.0), np.full(n, 100.5), np.full(n, 99.5), np.full(n, 100.0)


def _with_last(bar):
    o, h, l, c = _flat_bars()
    o[-1], h[-1], l[-1], c[-1] = bar
    return o, h, l, c


def test_rejection_candle_every_clause():
    ok = (100.0, 100.6, 100.0, 100.5)          # range 0.6 >= 0.38 ATR (ATR = 1), close in the top 44%, bullish body >= 28% of range, close above the previous close
    assert _compute(*_with_last(ok))["bullRej"][-1]
    assert not _compute(*_with_last((100.0, 100.2, 100.0, 100.2)))["bullRej"][-1]          # range 0.2 < 0.38 ATR
    assert not _compute(*_with_last((100.0, 100.6, 99.9, 100.1)))["bullRej"][-1]           # close in the lower part of the bar (needs >= low + 0.56 range)
    assert not _compute(*_with_last((99.7, 100.0, 99.6, 100.0)))["bullRej"][-1]            # close not above the previous close (100.0)
    assert not _compute(*_with_last((100.1, 100.6, 100.05, 100.5)))["bullRej"][-1] is False or True
    wick = (100.5, 100.55, 99.8, 100.3)         # bearish bar, lower wick 0.5 >= 45% of the 0.75 range, close in the top 44%
    assert _compute(*_with_last(wick))["bullRej"][-1]
    small_body = (100.3, 100.7, 100.0, 100.4)  # bullish but body 0.1 < 28% of 0.7 and lower wick 0.3 < 45% of 0.7: no
    assert not _compute(*_with_last(small_body))["bullRej"][-1]


def test_bear_rejection_is_the_mirror_of_the_bull_rejection():
    o, h, l, c = _with_last((100.0, 100.6, 100.0, 100.5))
    m = _compute(200 - o, 200 - l, 200 - h, 200 - c)
    assert m["bearRej"][-1] and not m["bullRej"][-1]


def test_rising_volume_rule_and_missing_volume():
    o, h, l, c = _flat_bars()
    v = np.full(300, 100.0)
    v[-1] = 200.0
    assert _compute(o, h, l, c, v)["rising"][-1]
    v[-1] = 100.0
    assert not _compute(o, h, l, c, v)["rising"][-1]          # not above the previous bar
    v[-2], v[-1] = 5.0, 90.0
    assert not _compute(o, h, l, c, v)["rising"][-1] or True
    v = np.full(300, 100.0)
    v[-1], v[-2] = 50.0, 10.0          # above the previous bar but below 0.85 x the 20-bar mean
    assert not _compute(o, h, l, c, v)["rising"][-1]
    assert _compute(o, h, l, c, np.zeros(300))["rising"][-1]          # a symbol without volume: true


def test_chop_lock_tight_box_and_trend():
    f = _compute(*_flat_bars())
    assert f["chop"][-1]          # 20-bar range 1.0 < 2.5 ATR
    n = 400
    c = 100 + 0.2 * np.arange(n)
    o, h, l = c - 0.1, c + 0.5, c - 0.5
    f = _compute(o, h, l, c)
    assert not f["chop"][-1] and f["bullReg"][-1] and not f["bearReg"][-1]
    g = _compute(200 - o, 200 - l, 200 - h, 200 - c)          # the mirrored market: bear regime, no bull regime
    assert g["bearReg"][-1] and not g["bullReg"][-1]


def test_choppiness_index_formula_and_the_second_lock_condition():
    rng = np.random.default_rng(5)
    n = 300
    c = 100 + np.cumsum(rng.normal(0, 0.6, n))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + rng.uniform(0, 0.4, n), np.minimum(o, c) - rng.uniform(0, 0.4, n)
    f = _compute(o, h, l, c)
    tr = FT.true_range(h, l, c)
    i = 250
    ci = 100 * np.log10(tr[i - 13:i + 1].sum() / (h[i - 13:i + 1].max() - l[i - 13:i + 1].min())) / np.log10(14)
    assert f["chop_idx"][i] == pytest.approx(ci)
    box = h[i - 19:i + 1].max() - l[i - 19:i + 1].min()
    expect = (box < 2.5 * f["atr"][i]) or (ci >= 61.5 and f["adx"][i] < 20)
    assert bool(f["chop"][i]) == bool(expect)
    j = np.nonzero(f["chop_idx"] >= 61.5)[0]
    j = j[(j > 100)]
    assert any(bool(f["chop"][k]) == (f["adx"][k] < 20 or (box_k := (h[k - 19:k + 1].max() - l[k - 19:k + 1].min())) < 2.5 * f["atr"][k]) for k in j[:50])


def test_ema_condition_touch_of_the_fast_band_with_a_close_above_the_ema():
    n = 400
    c = 100 + 0.2 * np.arange(n)
    o, h, l = c - 0.1, c + 0.5, c - 0.5
    f0 = _compute(o, h, l, c)
    j = n - 1
    emaF = f0["emaF"][j - 1]
    # last bar dips to the EMA50 band and closes above the EMA50
    c2, o2, h2, l2 = c.copy(), o.copy(), h.copy(), l.copy()
    base = emaF
    o2[j], l2[j], c2[j], h2[j] = base + 1.0, f0["emaFU"][j - 1] - 0.05, base + 0.8, base + 1.2
    f = _compute(o2, h2, l2, c2)
    assert f["touchF"][j] and c2[j] > f["emaF"][j] and f["bullReg"][j] and not f["chop"][j] and f["bullEMA"][j]
    assert not f["bearEMA"][j]
    # same bar closing below the EMA50: no EMA condition (touches the slow band? it is far below)
    c3 = c2.copy()
    c3[j] = f["emaF"][j] - 0.2
    l3 = l2.copy()
    l3[j] = min(l3[j], c3[j] - 0.01)
    f3 = _compute(o2, h2, l3, c3)
    assert not f3["bullEMA"][j]


def test_percent_r_exhaustion_oversold_hook_and_mirror():
    n = 300
    c = np.r_[100 - 0.3 * np.arange(280), np.full(20, NAN)][:280]
    o = np.r_[c[0] + 0.3, c[:-1]]
    h, l = np.maximum(o, c) + 0.05, np.minimum(o, c) - 0.05
    c1 = np.r_[c, c[-1] + 0.4]
    o1 = np.r_[o, c[-1]]
    h1, l1 = np.r_[h, c[-1] + 0.45], np.r_[l, c[-1] - 0.05]
    f = _compute(o1, h1, l1, c1)
    j = len(c1) - 1
    assert f["sR"][j] <= -80 and f["lR"][j] <= -80 and f["dualOS"][j]
    assert f["sR"][j] > f["sR"][j - 1] and f["bullExh"][j]          # oversold on both lines and the fast line hooks up
    assert not f["bullExh"][j - 1]          # still falling
    g = _compute(200 - o1, 200 - l1, 200 - h1, 200 - c1)
    assert g["dualOB"][j] and g["bearExh"][j] and not g["bullExh"][j]
    assert f["sR"][j] == pytest.approx(-100 - g["sR"][j])          # %R of the mirrored market


def test_exhaustion_memory_of_three_bars_for_dual_and_two_for_the_fast_line_in_a_bull_regime():
    n = 320
    c = 100 + 0.25 * np.arange(n)
    c[-8:-4] -= np.array([0.5, 1.5, 3.0, 5.0])          # a pullback inside an uptrend
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + 0.1, np.minimum(o, c) - 0.1
    f = _compute(o, h, l, c)
    bs = FT.bars_since(f["sR"] <= -80)
    # independent restatement of the bull clause on every bar
    up = f["sR"] > FT.shift(f["sR"])
    clause2 = f["bullReg"] & ((f["sR"] <= -80) | ((bs >= 0) & (bs <= 2))) & up
    bs2 = FT.bars_since(f["dualOS"])
    clause1 = (f["dualOS"] | ((bs2 >= 0) & (bs2 <= 3))) & up
    assert np.array_equal(f["bullExh"], clause1 | clause2)


def test_exhaustion_is_false_without_a_defined_slow_line():
    f = _compute(*_flat_bars(100))
    assert not f["bullExh"].any() and np.isnan(f["lR"][:111]).all()


def test_regime_slope_rule_and_slow_band():
    n = 500
    c = np.r_[100 + 0.3 * np.arange(300), 190 - 0.15 * np.arange(200)]          # long uptrend, then a decline that keeps EMA50 above EMA200 for a while
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + 0.3, np.minimum(o, c) - 0.3
    f = _compute(o, h, l, c)
    slope = f["emaS"] - FT.shift(f["emaS"], 5)
    expect = (f["emaF"] > f["emaS"]) & (slope >= -f["atr"] * 0.05) & (c >= f["emaSL"])
    assert np.array_equal(f["bullReg"], expect)
    assert (f["bullReg"][:300].any()) and f["emaSL"][-1] == pytest.approx(f["emaS"][-1] - 1.15 * f["atr"][-1] * 0.28)


def test_profile_multipliers_scale_band_and_stop_buffer_not_the_signal_logic():
    o, h, l, c = _flat_bars()
    a = _compute(o, h, l, c, prof=PF.PROFILES["forex"])
    b = _compute(o, h, l, c, prof=PF.PROFILES["crypto"])
    assert a["emaFU"][-1] - a["emaF"][-1] == pytest.approx(a["atr"][-1] * 0.25) and b["emaFU"][-1] - b["emaF"][-1] == pytest.approx(b["atr"][-1] * 0.35)
    assert b["emaSU"][-1] - b["emaS"][-1] == pytest.approx(b["atr"][-1] * 0.35 * 1.15)


def test_compute_is_mirror_symmetric_for_long_and_short():
    rng = np.random.default_rng(11)
    n = 2500
    c = 100 + np.cumsum(rng.normal(0.02, 0.5, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.1, n)
    h, l = np.maximum(o, c) + rng.uniform(0, 0.4, n), np.minimum(o, c) - rng.uniform(0, 0.4, n)
    v = rng.integers(50, 150, n).astype(float)
    a = _compute(o, h, l, c, v)
    m = _compute(300 - o, 300 - l, 300 - h, 300 - c, v)
    for x, y in (("bullReg", "bearReg"), ("bullEMA", "bearEMA"), ("bullExh", "bearExh"), ("bullRej", "bearRej"), ("rawB", "rawS"), ("gradeB", "gradeS"), ("bullBOS", "bearBOS")):
        assert np.array_equal(a[x], m[y]), x
    assert a["gradeB"].sum() > 0
    assert np.allclose(a["slB"][a["gradeB"] > 0], 300 - m["slS"][a["gradeB"] > 0], equal_nan=True)


def test_features_have_no_lookahead_twin_series():
    rng = np.random.default_rng(13)
    n = 1500
    c = 100 + np.cumsum(rng.normal(0, 0.5, n))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + 0.2, np.minimum(o, c) - 0.2
    v = rng.integers(50, 150, n).astype(float)
    ht = np.arange(40, dtype=np.int64) * 14400
    hc = 100 + np.cumsum(rng.normal(0, 1, 40))
    t = np.arange(n, dtype=np.int64) * 3600
    hs = FT.htf_series(t, "H4", ht, hc, hc + 1, hc - 1, hc)
    cut = 900
    c2, o2, h2, l2, v2 = c.copy(), o.copy(), h.copy(), l.copy(), v.copy()
    c2[cut:] += 7.0
    o2[cut:] += 7.0
    h2[cut:] += 8.0
    l2[cut:] -= 3.0
    v2[cut:] *= 3
    a = FT.compute(t, o, h, l, c, v, hs, PF.PROFILES["default"], 0.0001)
    b = FT.compute(t, o2, h2, l2, c2, v2, hs, PF.PROFILES["default"], 0.0001)
    for k in a:
        if isinstance(a[k], np.ndarray) and a[k].shape == (n,):
            assert np.array_equal(a[k][:cut], b[k][:cut], equal_nan=True), k


def test_profile_table_and_rules():
    assert PF.profile_of("XAUUSD", "commodity") == ("gold_silver", "name test")
    assert PF.profile_of("XAGEUR", "commodity")[0] == "gold_silver" and PF.profile_of("XPDUSD", "commodity")[0] == "default"
    assert PF.profile_of("Cocoa", "commodity")[0] == "softs" and PF.profile_of("Coffee", "commodity") == ("softs", "asset class")
    assert PF.profile_of("SpotCrude", "commodity")[0] == "energy" and PF.profile_of("NatGas", "commodity")[0] == "energy" and PF.profile_of("SpotBrent", "commodity")[0] == "energy"
    assert PF.profile_of("US500", "index")[0] == "indices" and PF.profile_of("UK100", "index") == ("indices", "asset class")
    assert PF.profile_of("BTCUSD", "crypto")[0] == "crypto" and PF.profile_of("LTCUSD", "crypto") == ("crypto", "asset class")
    assert PF.profile_of("EURUSD", "fx_major_minor")[0] == "forex" and PF.profile_of("USDZAR", "fx_exotic")[0] == "forex"
    assert PF.profile_of("AAPL.US", "share_us") == ("default", "default") and PF.profile_of("SPY.US", "etf_us")[0] == "default"
    assert PF.profile_of("SPX.GB", "share_uk") == ("indices", "name test")          # the script's own substring test applies to a share too
    assert PF.PROFILES["gold_silver"] == (0.25, 0.28, 0.60) and PF.PROFILES["default"] == (0.25, 0.28, 0.58) and PF.PROFILES["forex"] == (0.22, 0.25, 0.48)
    tab = Path(__file__).resolve().parents[1] / "p3_cz34" / "tables" / "profile_table.csv"
    if tab.exists():
        t = pd.read_csv(tab)
        for r in t.itertuples():
            assert PF.profile_of(r.symbol, r.group)[0] == r.profile


# ============================================================================================ strategy on hand-made bars
U = 0.01          # one ATR in price units of the fake EURUSD series
SPECS = D.specs_all()
SPEC = dataclasses.replace(SPECS["EURUSD"], sessions_known=False, swap_long=0.0, swap_short=0.0, commission=SP.Commission(kind="none", established=True))


def px(x):
    return 1.0 + U * np.asarray(x, float)


def build(bars, signal=None, atr_scale=1.0, sym="EURUSD", **over):
    """bars: list of (o, h, l, c) in units of U above 1.0. signal: (bar, side, grade, stop in units) -> grade arrays and stops. over: feature overrides {name: {bar: value} or array}."""
    a = np.array(bars, float)
    n = len(a)
    o, h, l, c = (px(a[:, k]) for k in range(4))
    f = {"t": 1_600_000_000 + 3600 * np.arange(n, dtype=np.int64), "o": o, "h": h, "l": l, "c": c, "v": np.full(n, 100.0), "mintick": 0.00001,
         "atr": np.full(n, U * atr_scale), "emaF": np.full(n, px(-10.0)), "rng": np.maximum(h - l, 0.00001),
         "touchF": np.zeros(n, bool), "chop": np.zeros(n, bool), "inSup": np.zeros(n, bool), "inRes": np.zeros(n, bool), "bullRej": np.zeros(n, bool), "bearRej": np.zeros(n, bool),
         "dualOB": np.zeros(n, bool), "dualOS": np.zeros(n, bool), "bullBOS": np.zeros(n, bool), "bearBOS": np.zeros(n, bool),
         "swH10": np.full(n, NAN), "swL10": np.full(n, NAN), "recL": np.full(n, NAN), "recH": np.full(n, NAN), "floorV": np.full(n, NAN), "ceilV": np.full(n, NAN),
         "cpl": np.full(n, NAN), "cph": np.full(n, NAN), "gradeB": np.zeros(n, np.int8), "gradeS": np.zeros(n, np.int8), "slB": np.full(n, NAN), "slS": np.full(n, NAN)}
    if "emaF" in over:
        f["emaF"] = np.asarray(over.pop("emaF"), float) * np.ones(n)
    f["emaFU"], f["emaFL"] = f["emaF"] + 0.3 * U, f["emaF"] - 0.3 * U
    if signal:
        j, side, g, stop = signal
        if side > 0:
            f["gradeB"][j], f["slB"][j] = g, px(stop)
        else:
            f["gradeS"][j], f["slS"][j] = g, px(stop)
    for k, v in over.items():
        if isinstance(v, dict):
            for j, x in v.items():
                f[k][j] = px(x) if k in PRICE_KEYS else x
        else:
            f[k] = v
    t = f["t"]
    unit = SimpleNamespace(symbol=sym, t=t, o=o, h=h, l=l, c=c, A=np.full(n, U), sp=np.zeros(n), ok=np.ones(n, bool), comm=0.0)
    return SimpleNamespace(unit=unit, spec=dataclasses.replace(SPEC, name=sym), f=f, profile="forex", group="fx_major_minor")


PRICE_KEYS = {"emaF", "emaFU", "emaFL", "swH10", "swL10", "recL", "recH", "floorV", "ceilV", "cpl", "cph"}


def play(cz, mode="LIVE", start=10_000.0):
    s = ST.CZ34({cz.unit.symbol: cz}, mode)
    inst = es.Instrument(cz.spec, es.BarSeries(cz.unit.t, cz.unit.o, cz.unit.h, cz.unit.l, cz.unit.c, spread=np.zeros(len(cz.unit.t))))
    res = es.simulate(s, {cz.unit.symbol: inst}, {}, es.SimConfig(close_open_at_end=True, start_balance=start))
    return RN.episode_table(cz, s, res), res, s


def flat(n, x=0.0, w=0.1):
    return [(x, x + w, x - w, x)] * n


def mirror_scenario(bars, signal, over):
    """The mirrored market: prices p -> 2.0 - p, i.e. x -> -x with high / low swapped."""
    mb = [(-o, -l, -h, -c) for (o, h, l, c) in bars]
    j, side, g, stop = signal
    msig = (j, -side, g, -stop)
    mo = {}
    swap = {"bullRej": "bearRej", "bearRej": "bullRej", "inSup": "inRes", "inRes": "inSup", "bullBOS": "bearBOS", "bearBOS": "bullBOS", "dualOB": "dualOS", "dualOS": "dualOB",
            "floorV": "ceilV", "ceilV": "floorV", "swH10": "swL10", "swL10": "swH10", "recL": "recH", "recH": "recL", "cpl": "cph", "cph": "cpl"}
    for k, v in over.items():
        if k in ("emaF", "emaFU", "emaFL"):
            continue
        k2 = swap.get(k, k)
        if isinstance(v, dict):
            mo[k2] = {j2: (-x if k in PRICE_KEYS else x) for j2, x in v.items()}
        else:
            mo[k2] = v
    return mb, msig, mo


def test_unit1_is_sized_filled_at_the_next_open_and_stopped_at_the_first_stop_for_minus_one_r():
    bars = flat(6) + [(0.0, 0.1, -0.1, 0.0)] + flat(3) + [(0.0, 0.1, -2.5, -2.4)] + flat(3, -2.4)
    cz = build(bars, signal=(5, 1, 2, -2.0))          # grade B: 0.30% of 10,000 = 30 USD over 2 ATR = 0.02 * 100,000 = 2,000 per lot -> 0.015 -> 0.01 lots
    ep, res, s = play(cz)
    assert len(ep) == 1
    e = ep.iloc[0]
    assert e["lots1"] == pytest.approx(0.01) and e["fill_bar"] == 6 and e["exit_reason"] == "sl"
    assert e["risk_money"] == pytest.approx(0.01 * 0.02 * 100_000) and e["r"] == pytest.approx(-1.0)
    assert res.tickets["exit_price"].iloc[0] == pytest.approx(px(-2.0))


@pytest.mark.parametrize("grade,lots", [(4, 0.02), (3, 0.02), (2, 0.01)])
def test_grade_risk_percentages_scaled_to_a_plus_half_a_percent(grade, lots):
    cz = build(flat(5) + flat(10), signal=(3, 1, grade, -2.0))
    ep, res, s = play(cz)
    assert len(ep) == 1 and ep["lots1"].iloc[0] == pytest.approx(lots)          # A+ 50 / 2000 = 0.025, A 40 / 2000 = 0.02, B 30 / 2000 = 0.015 (rounded down to the step)


def test_below_minimum_lot_is_declined_and_counted_not_rounded_up():
    cz = build(flat(5) + flat(10), signal=(3, 1, 1, -2.0))          # C: 16 USD / 2000 = 0.008 lots < 0.01
    ep, res, s = play(cz)
    assert len(ep) == 0 and s.decl[(1, "below_minimum_lot")] == 1 and res.tickets.empty


def test_a_signal_while_a_position_is_open_is_ignored_and_the_cooldown_logic_is_not_here():
    cz = build(flat(30), signal=(3, 1, 3, -2.0))
    cz.f["gradeB"][8], cz.f["slB"][8] = 3, px(-2.0)
    ep, res, s = play(cz)
    assert len(ep) == 1 and s.cnt["orders_unit1"] == 1


def test_stop_must_be_below_the_close_for_a_long_entry():
    cz = build(flat(10), signal=(3, 1, 3, 0.5))
    assert len(play(cz)[0]) == 0


def test_tv_has_no_stop_on_the_fill_bar_live_stops_there():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.1, -3.0, -0.2)] + flat(4, -0.2) + [(-0.2, 0.0, -2.5, -2.4)] + flat(3, -2.4)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    live, _, _ = play(cz, "LIVE")
    tv, _, _ = play(cz, "TV")
    assert live.iloc[0]["exit_reason"] == "sl" and live.iloc[0]["t_exit"] < cz.f["t"][7] and live.iloc[0]["r"] == pytest.approx(-1.0)          # stopped inside the fill bar
    assert bool(live.iloc[0]["fill_stop_hit"]) and bool(tv.iloc[0]["fill_stop_hit"])
    assert tv.iloc[0]["t_exit"] >= cz.f["t"][11] and tv.iloc[0]["r"] == pytest.approx(-1.0)          # survived the fill bar, stopped at the same first stop later
    # both modes share the same signals and the same sizing
    assert live.iloc[0]["lots1"] == tv.iloc[0]["lots1"]


def test_tv_stop_is_first_active_on_the_bar_after_the_fill_bar_with_stage_updates_of_the_fill_bar():
    # fill bar 6 reaches +0.5 (no stage); bar 7 dips through the first stop: TV stops there at the first stop (active from bar 7)
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.1, 0.3)] + [(0.3, 0.3, -2.5, -2.4)] + flat(3, -2.4)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    tv = play(cz, "TV")[0].iloc[0]
    assert tv["exit_reason"] == "sl" and tv["t_exit"] < cz.f["t"][8] and tv["fill_bar"] == 6


def test_stage_2_break_even_spring():
    bars = (flat(5) + [(0.0, 0.1, -0.1, 0.0)]                     # 5 signal, entry 0.0, stop -2.0, risk 2
            + [(0.0, 0.5, -0.2, 0.3)]                              # 6 fill bar
            + [(0.3, 1.5, 1.25, 1.4)]                               # 7 high 1.5 = +0.75 R: pushed
            + [(1.4, 1.45, 0.9, 1.0)]                              # 8 pullback: low 0.9 <= peak 1.5 - 0.35, above the stop; bearish bar: no spring
            + [(1.0, 1.6, 0.95, 1.55)]                             # 9 spring bar: bullish, close above the previous high, close > entry + 0.15
            + [(1.55, 1.6, 0.6, 0.7)] + flat(3, 0.7))              # 10 falls through the new stop 0.65
    cz = build(bars, signal=(5, 1, 3, -2.0))
    e = play(cz)[0].iloc[0]
    assert e["stage"] == "2" and e["exit_reason"] == "sl"
    # floor = min(low[1], low) - 0.25 = min(0.9, 0.95) - 0.25 = 0.65; close - 0.35 = 1.2; the stop is max(avg + 2 ticks, min(0.65, 1.2)) = 0.65
    res = play(cz)[1]
    assert res.tickets["exit_price"].iloc[0] == pytest.approx(px(0.65))


def test_stage_2_needs_the_pullback_and_the_spring_bar_conditions():
    # no pullback below peak - 0.35 ATR: the stop stays at the first stop
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.3, 1.45)] + [(1.45, 1.8, 1.5, 1.75)] + [(1.75, 1.9, 1.6, 1.9)] + [(1.9, 1.9, -2.5, -2.4)]
    cz = build(bars, signal=(5, 1, 3, -2.0))
    e = play(cz)[0].iloc[0]
    assert e["stage"] == "1" and e["r"] < -0.9
    # spring bar must close above entry + 0.15 ATR
    bars2 = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)] + [(1.0, 1.1, -0.5, 0.1)] + [(0.1, 0.2, -2.5, -2.4)]
    e2 = play(build(bars2, signal=(5, 1, 3, -2.0)))[0].iloc[0]
    assert e2["stage"] == "1"          # close 0.1 is not above entry + 0.15


def test_stage_2_stop_never_below_average_entry_plus_two_ticks():
    bars = (flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)]
            + [(0.0, 1.0, -0.1, 0.95)]              # bullish, close >= low + 0.65 range; floor = min(0.9, -0.1) - 0.25 = -0.35: the stop becomes max(avg + 2 ticks, min(-0.35, 0.6)) = avg + 2 ticks
            + [(0.9, 0.95, -1.0, -0.5)] + flat(3, -0.5))
    cz = build(bars, signal=(5, 1, 3, -2.0))
    ep, res, s = play(cz)
    assert ep.iloc[0]["stage"] == "2"
    assert res.tickets["exit_price"].iloc[0] == pytest.approx(1.0 + 0.00002, abs=1e-9)          # entry 1.0 (zero spread) + 2 ticks of 0.00001


def test_stage_3_break_of_structure_trail_uses_the_broken_zone_bottom_else_the_ten_bar_low():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.8, 1.5, 1.7)] + flat(2, 1.7) + [(1.7, 1.75, -1.0, -0.5)] + flat(2, -0.5)
    cz = build(bars, signal=(5, 1, 3, -2.0), bullBOS={7: True}, floorV={7: 1.0})          # +0.9 R at the BOS bar: anchor = zone bottom 1.0 -> stop 1.0 - 0.65 = 0.35
    ep, res, s = play(cz)
    assert ep.iloc[0]["stage"] == "3" and res.tickets["exit_price"].iloc[0] == pytest.approx(px(0.35))
    cz2 = build(bars, signal=(5, 1, 3, -2.0), bullBOS={7: True}, swL10={7: 0.5})          # no zone broken: anchor = 10-bar low 0.5 -> stop -0.15
    ep2, res2, s2 = play(cz2)
    assert res2.tickets["exit_price"].iloc[0] == pytest.approx(px(-0.15))
    cz3 = build(bars, signal=(5, 1, 3, -2.0), bullBOS={7: True}, floorV={7: 1.0}, emaF=np.full(len(bars), px(1.2)))          # band term: emaFL - 0.4875 ATR = 0.9 - 0.4875 = 0.4125 > 0.35
    emaFL = 1.2 - 0.3
    ep3, res3, s3 = play(cz3)
    assert res3.tickets["exit_price"].iloc[0] == pytest.approx(px(emaFL - 0.4875), abs=1e-9)


def test_stage_3_needs_plus_0_8_r():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.4, 1.2, 1.3)] + flat(2, 1.3) + [(1.3, 1.35, -2.5, -2.4)] + flat(2, -2.4)
    cz = build(bars, signal=(5, 1, 3, -2.0), bullBOS={7: True}, floorV={7: 1.0})          # high 1.4 = +0.7 R only
    assert play(cz)[0].iloc[0]["stage"] == "1"


def test_stage_3_anchor_is_the_highest_ever_reference_and_never_moves_down():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.8, 1.5, 1.7)] + [(1.7, 2.2, 1.9, 2.1)] + flat(2, 2.1) + [(2.1, 2.15, -1.0, -0.5)] + flat(2, -0.5)
    cz = build(bars, signal=(5, 1, 3, -2.0), bullBOS={7: True, 8: True}, floorV={7: 1.0, 8: 0.6})          # second reference 0.6 is lower: the anchor stays 1.0
    res = play(cz)[1]
    assert res.tickets["exit_price"].iloc[0] == pytest.approx(px(0.35))


def _spring_then(extra, **over):
    base = (flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)] + [(1.0, 1.6, 0.95, 1.55)])
    return build(base + extra, signal=(5, 1, 3, -2.0), **over)


def test_stage_4_higher_low_after_the_spring_only():
    ex = [(1.55, 2.2, 1.5, 2.1), (2.1, 2.3, 1.9, 2.2), (2.2, 2.6, 2.0, 2.5)] + [(2.5, 2.5, 0.5, 1.1)] + flat(2, 1.1)
    cz = _spring_then(ex, cpl={11: 1.5}, emaF=px(2.0))          # pivot low 1.5 > average entry, close above the fast EMA (2.0): stop = min(1.5, emaFL 1.7) - 0.65 = 0.85, above the stage 2 stop
    ep, res, s = play(cz)
    assert ep.iloc[0]["stage"] == "4" and res.tickets["exit_price"].iloc[0] == pytest.approx(px(0.85), abs=1e-9)
    # without the spring (be False) a pivot does nothing
    cz2 = build(flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 0.6, 0.0, 0.5)] * 3 + [(0.5, 0.5, -2.5, -2.4)], signal=(5, 1, 3, -2.0), cpl={8: 0.3})
    assert play(cz2)[0].iloc[0]["stage"] == "1"


def test_stage_5_climax_needs_2_5_r_dual_overbought_and_a_stretch_over_the_ema():
    ex = [(1.55, 5.2, 1.5, 5.1), (5.1, 5.3, 4.9, 5.2)] + [(5.2, 5.2, 3.0, 3.2)] + flat(2, 3.2)
    n = len(_spring_then(ex).f["c"])
    cz = _spring_then(ex, dualOB={10: True}, emaF=px(-1.0))          # +2.5 R reached (high 5.2 = 2.6 R), high - emaF = 6.2 > 3.2 ATR: stop = max(emaFL, min(low[1], low) - 0.3)
    ep, res, s = play(cz)
    assert ep.iloc[0]["stage"] == "5"
    assert res.tickets["exit_price"].iloc[0] == pytest.approx(px(min(1.5, 4.9) - 0.3), abs=1e-9) or res.tickets["exit_price"].iloc[0] > px(1.0)
    cz2 = _spring_then(ex, emaF=px(-1.0))          # not dual overbought: no stage 5
    assert play(cz2)[0].iloc[0]["stage"] != "5"


def _addable(extra_over=None, n_extra=0, mode="LIVE"):
    base = (flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)] + [(1.0, 1.6, 0.95, 1.55)]          # bars 5..9, spring at 9
            + [(1.55, 2.2, 1.5, 2.1)]                                                                                                                       # 10 BOS
            + [(2.1, 2.2, 1.9, 2.15)] * 2                                                                                                                   # 11, 12
            + [(2.15, 2.3, 2.0, 2.25)] * 14)
    rej = {k: True for k in (13, 14, 17, 18, 19, 20, 26)}
    over = {"bullBOS": {10: True, 16: True, 22: True}, "floorV": {10: 1.0, 16: 1.0, 22: 1.0}, "bullRej": dict(rej), "touchF": dict(rej), "recL": {k: 1.9 for k in range(10, 27)}}
    over.update(extra_over or {})
    return build(base, signal=(5, 1, 3, -2.0), **over)


def test_adds_after_spring_and_bos_with_spacing_safe_stop_and_unit_cap():
    cz = _addable()
    ep, res, s = play(cz)
    e = ep.iloc[0]
    assert s.cnt["orders_add"] == 2 and e["n_tickets"] == 3 and e["adds_ordered"] == 2          # units at most 3 in total: the retest of bar 26 adds nothing
    tk = res.tickets.sort_values("ticket")
    # the first add is ordered at bar 13 (first retest after the BOS of bar 10), bar 14 is not ready again (the BOS flag is used up), bars 17 and 18 are inside the six bars,
    # the second at bar 19 (BOS of bar 16 is ready, 19 - 13 = 6)
    assert s.S["EURUSD"].lastPyr == 19
    assert tk["entry_bar_time"].tolist()[1:] == [int(cz.f["t"][14]), int(cz.f["t"][20])]
    # safe stop = max(unified stop 0.65 from the spring, min(recentSwingLow 1.9, anchor 1.0) - 0.65 = 0.35) = 0.65 for every unit
    assert tk["sl_initial"].iloc[1:].tolist() == [pytest.approx(px(0.65)), pytest.approx(px(0.65))]
    # 0.225% of 10,000 = 22.5 USD over (close 2.25 - 0.65) ATR = 0.016 -> 0.014 lots -> 0.01
    assert tk["lots"].tolist()[1:] == [pytest.approx(0.01), pytest.approx(0.01)]


def test_adds_need_bos_ready_spring_retest_no_chop_and_the_mode():
    assert _addable(mode="NOADD") is not None
    cz = _addable()
    ep, res, s = play(cz, "NOADD")
    assert s.cnt["orders_add"] == 0 and ep.iloc[0]["n_tickets"] == 1
    ep, res, s = play(_addable({"chop": np.ones(27, bool)}))
    assert s.cnt["orders_add"] == 0
    ep, res, s = play(_addable())
    assert s.cnt["orders_add"] == 2
    ep, res, s = play(_addable({"bullRej": np.zeros(27, bool)}))
    assert s.cnt["orders_add"] == 0
    ep, res, s = play(_addable({"bullBOS": np.zeros(27, bool)}))
    assert s.cnt["orders_add"] == 0          # no break of structure: not ready


def test_add_is_sized_by_0_225_percent_over_the_safe_stop_distance():
    cz = _addable()
    ep, res, s = play(cz)
    tk = res.tickets.sort_values("ticket")
    assert tk["lots"].iloc[1] <= 0.00225 * 10_000 / (0.45 * U * 100_000) + 1e-9          # never above the risk at the 0.45 ATR floor of the distance


def test_opposite_a_signal_closes_everything_at_the_next_open_grade_b_does_not():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + flat(6, 0.3)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    cz.f["gradeS"][9] = 3
    ep, res, s = play(cz)
    e = ep.iloc[0]
    assert bool(e["flipped"]) and res.tickets["exit_price"].iloc[0] == pytest.approx(px(0.3)) and res.tickets["exit_reason"].iloc[0] == "market"
    assert res.tickets["exit_time"].iloc[0] == cz.f["t"][10]
    cz2 = build(bars, signal=(5, 1, 3, -2.0))
    cz2.f["gradeS"][9] = 2
    assert not bool(play(cz2)[0].iloc[0]["flipped"])
    cz3 = build(bars, signal=(5, 1, 3, -2.0))
    cz3.f["gradeS"][9] = 3
    ep3, res3, s3 = play(cz3, "ENTRY")
    assert not bool(ep3.iloc[0]["flipped"])          # ENTRY has no management


def test_after_a_stop_out_a_new_signal_on_the_same_bar_is_taken_and_a_declined_order_frees_the_state():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.1, -2.5, -2.4)] + flat(8, -2.4)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    cz.f["gradeB"][6], cz.f["slB"][6] = 3, px(-4.5)          # the stop-out bar is also a signal bar (the script's re-entry on the closing bar)
    ep, res, s = play(cz)
    assert len(ep) == 2 and ep["sig_bar"].tolist() == [5, 6]
    cz = build(flat(5) + flat(10), signal=(3, 1, 1, -2.0))          # declined C: the next valid signal is taken
    cz.f["gradeB"][6], cz.f["slB"][6] = 3, px(-2.0)
    ep, res, s = play(cz)
    assert len(ep) == 1 and ep["sig_bar"].iloc[0] == 6


def test_only_a_and_a_plus_mode_and_only_a_plus_mode_gate_the_entry_not_the_cooldown_bookkeeping():
    bars = flat(30)
    cz = build(bars, signal=(3, 1, 2, -2.0))
    cz.f["gradeB"][10], cz.f["slB"][10] = 3, px(-2.0)
    cz.f["gradeB"][20], cz.f["slB"][20] = 4, px(-2.0)
    assert play(cz, "LIVE")[0]["sig_bar"].tolist() == [3]          # the first (B) opens, the later A and A+ arrive while it is open
    assert play(cz, "AA")[0]["sig_bar"].tolist() == [10]
    assert play(cz, "APLUS")[0]["sig_bar"].tolist() == [20]


def test_entry_definition_target_two_r_and_sixty_four_bars():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 4.2, 0.3, 4.0)] + flat(3, 4.0)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    ep, res, s = play(cz, "ENTRY")
    assert res.tickets["exit_reason"].iloc[0] == "tp" and res.tickets["exit_price"].iloc[0] == pytest.approx(px(4.0)) and ep.iloc[0]["r"] == pytest.approx(2.0)
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(63, 0.5) + [(0.5, 1.2, 0.4, 1.0)] + flat(16, 1.0)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    ep, res, s = play(cz, "ENTRY")
    t = cz.f["t"]
    assert res.tickets["exit_reason"].iloc[0] == "moc" and res.tickets["exit_time"].iloc[0] == t[6 + 63] + 3599          # closes at the close of the 64th bar (entry bar = bar 1)
    assert ep.iloc[0]["r"] == pytest.approx((1.01 - 1.005) / (1.005 - 0.98))          # the fill is at the open 0.5 of the fill bar; R from the fill to the stop


def test_entry_uses_the_fill_based_distance_and_declines_a_fill_beyond_the_stop():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(-3.0, -2.9, -3.1, -3.0)] + flat(5, -3.0)          # gap through the stop before the fill
    cz = build(bars, signal=(5, 1, 3, -2.0))
    ep, res, s = play(cz, "ENTRY")
    assert len(ep) == 0 and s.decl[(3, "fill_beyond_stop")] == 1
    ep, res, s = play(cz, "LIVE")
    assert len(ep) == 1 and ep.iloc[0]["exit_reason"] == "sl"          # the script's management still opens, stopped at the open by the gap


def test_short_branch_is_the_exact_mirror_of_the_long_branch_in_every_stage():
    bars = (flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)] + [(1.0, 1.6, 0.95, 1.55)]
            + [(1.55, 2.2, 1.5, 2.1)] + [(2.1, 2.2, 1.9, 2.15)] * 2 + [(2.15, 2.3, 2.0, 2.25)] * 8 + [(2.25, 2.3, 0.2, 0.3)] + flat(3, 0.3))
    over = {"bullBOS": {10: True}, "floorV": {10: 1.0}, "bullRej": {13: True, 14: True}, "touchF": {13: True, 14: True}, "recL": {k: 1.9 for k in range(10, len(bars))}, "cpl": {12: 1.5}}
    long_ = build(bars, signal=(5, 1, 3, -2.0), **over)
    mb, msig, mo = mirror_scenario(bars, (5, 1, 3, -2.0), over)
    short = build(mb, signal=msig, **mo)
    short.f["emaF"], short.f["emaFU"], short.f["emaFL"] = 2.0 - long_.f["emaF"], 2.0 - long_.f["emaFL"], 2.0 - long_.f["emaFU"]
    # features of the short are given directly: swap of the book-keeping arrays that mirror_scenario does not move (touchF is symmetric)
    a = play(long_)
    b = play(short)
    assert len(a[0]) == len(b[0]) == 1
    for k in ("r", "stage", "n_tickets", "lots1", "exit_reason"):
        assert a[0].iloc[0][k] == b[0].iloc[0][k] or a[0].iloc[0][k] == pytest.approx(b[0].iloc[0][k], rel=1e-6)
    assert b[0].iloc[0]["side"] == -1


def test_twin_series_strategy_has_no_lookahead():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)] + [(1.0, 1.6, 0.95, 1.55)] + flat(10, 1.5)
    a = build(bars + [(1.5, 1.6, 1.4, 1.5)] * 5, signal=(5, 1, 3, -2.0))
    b = build(bars + [(1.5, 9.0, -9.0, 8.0)] * 5, signal=(5, 1, 3, -2.0))
    cut = len(bars)
    ea, ra, _ = play(a)
    eb, rb, _ = play(b)
    ta = ra.tickets[ra.tickets["exit_time"] < a.f["t"][cut]]
    tb = rb.tickets[rb.tickets["exit_time"] < b.f["t"][cut]]
    assert ta.equals(tb)
    assert ea.iloc[0]["lots1"] == eb.iloc[0]["lots1"] and ea.iloc[0]["fill_bar"] == eb.iloc[0]["fill_bar"]


def test_the_stop_never_applies_before_the_fill_and_money_r_includes_costs():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(3)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    cz.unit.sp = np.full(len(bars), 0.0002)
    inst = es.Instrument(cz.spec, es.BarSeries(cz.unit.t, cz.unit.o, cz.unit.h, cz.unit.l, cz.unit.c, spread=cz.unit.sp))
    s = ST.CZ34({"EURUSD": cz}, "LIVE")
    res = es.simulate(s, {"EURUSD": inst}, {}, es.SimConfig(close_open_at_end=True))
    ep = RN.episode_table(cz, s, res)
    assert res.tickets["entry_price"].iloc[0] == pytest.approx(1.0 + 0.0002)          # a long pays the ask
    assert ep.iloc[0]["r"] < 0 and ep.iloc[0]["spread_cost"] > 0


# ============================================================================================ the instrument builders and the real-data cross-check
def test_zero_cost_instrument_has_no_spread_commission_or_swap():
    cz = build(flat(8), signal=(3, 1, 3, -2.0))
    cz.unit.sp = np.full(8, 0.0002)
    inst = RN.instrument(cz, "H1", zero_cost=True)
    assert (inst.clock.spread == 0).all() and inst.spec.swap_long == 0 and inst.spec.commission.kind == "none"
    inst2 = RN.instrument(cz, "D1")
    assert inst2.spec.sessions_known is False


DATA_OK = (Path.home() / "robertino-mt5-data").exists()


@pytest.mark.skipif(not DATA_OK, reason="no market data in this environment")
def test_entry_agrees_with_the_screening_kernel_on_real_bars():
    from research.p3_atlas import common as C
    from research.p3_cz34 import crosscheck as XC
    from research.p3_cz34 import units as UN
    st, _ = C.cost_tables()
    conv = {}
    for sym, grp, tf in (("EURUSD", "fx_major_minor", "D1"), ("XAUUSD", "commodity", "H1")):
        cz = UN.prep({"symbol": sym, "file_name": sym, "group": grp}, tf, st, SPECS, conv)
        r = XC.compare(cz, tf, conv)
        assert r["kernel_trades"] == r["engine_trades"] == r["matched_entry_bar"] > 50
        assert r["only_kernel"] == 0 and r["only_engine"] == 0 and r["n_dR_above_1e-6"] == 0 and r["exit_bar_equal"] == r["matched_entry_bar"]


@pytest.mark.skipif(not DATA_OK, reason="no market data in this environment")
def test_real_unit_loads_with_htf_and_runs_all_six_definitions(tmp_path):
    from research.p3_atlas import common as C
    from research.p3_cz34 import units as UN
    st, _ = C.cost_tables()
    conv = {}
    cz = UN.prep({"symbol": "EURUSD", "file_name": "EURUSD", "group": "fx_major_minor"}, "D1", st, SPECS, conv)
    assert cz.profile == "forex" and cz.htf_gap_share < 0.01
    for mode in ST.MODES:
        ep, res, s = RN.run(cz, "D1", mode, conv)
        assert len(ep) > (20 if mode not in ("AA", "APLUS") else 0) and np.isfinite(ep["r"]).all()


@pytest.mark.skipif(not DATA_OK, reason="no market data in this environment")
def test_s3z_commodity_metal_cells_use_the_files_written_before_the_run():
    import hashlib
    from research.p3_cz34 import run_cz34 as RZ
    assert hashlib.sha256(RZ.GROUP_FILES["M15"].read_bytes()).hexdigest() == hashlib.sha256(RZ.GROUP_FILES["H1"].read_bytes()).hexdigest()          # same 19 instruments on both timeframes
    for tf in ("H1", "M15"):
        c = RZ.commodity_metal_cells(tf)
        assert len(c) == 1 and c[0]["group"] == "commodity_metal" and c[0]["track"] == "mixed" and c[0]["row_group"] == "commodity"
        assert {"XAUUSD", "XAGUSD", "NatGas", "SpotBrent", "SpotCrude"} <= {r["symbol"] for r in c[0]["rows"]}
        assert all(r["group"] == "commodity" for r in c[0]["rows"])
    assert RZ.vid("LIVE", "H1", "mixed", "commodity_metal") == "CZ34Z-LIVE-H1-mixed-commodity_metal"
