"""Helper code of atlas batch 2 (research/p3_atlas2): A8 gaps over breaks and A5 cross-market.
Synthetic fixtures only; no market data."""
import numpy as np
import pandas as pd
import pytest

from research.p3_atlas2 import a5_crossmarket as A5
from research.p3_atlas2 import a8_gaps as A8
from research.p3_atlas2 import common2 as C2

H = 3600


def _bars(times, o=None, c=None):
    t = np.asarray(times, np.int64)
    n = len(t)
    o = np.full(n, 100.0) if o is None else np.asarray(o, float)
    c = np.full(n, 100.0) if c is None else np.asarray(c, float)
    return pd.DataFrame({"time": t, "open": o, "high": np.maximum(o, c) + 1, "low": np.minimum(o, c) - 1,
                         "close": c, "tick_volume": np.full(n, 10, np.int64)})


# --- A8 break classification ------------------------------------------------------------------
def test_classify_break_boundaries():
    dt = np.array([H, 2 * H, 6 * H, 6 * H + 1, 30 * H, 30 * H + 1, 65 * H])
    assert list(A8.classify_break(dt)) == [-1, 0, 0, 1, 1, 2, 2]


def test_gap_events_gap_in_A_uses_A_before_the_break():
    t = np.array([0, 1, 2, 3, 6, 7, 8]) * H          # one 3-hour step (daily break) between index 3 and 4
    o = np.array([10, 10, 10, 10, 13, 13, 13.0])
    c = np.array([10, 10, 10, 11, 13, 13, 13.0])
    A = np.array([np.nan, 2, 2, 2, 5, 5, 5.0])        # the A of the bar BEFORE the break (2) is what counts
    ev = A8.gap_events(t, o, c, A)
    assert list(ev["j"]) == [4]
    assert ev["gap"][0] == pytest.approx((13 - 11) / 2.0)
    assert list(ev["cls"]) == [0]


def test_gap_events_drops_break_without_valid_A_and_counts_only_steps_above_one_hour():
    t = np.array([0, 1, 3, 4, 5]) * H                # step of 2 h at index 2 (A warm-up there)
    ev = A8.gap_events(t, np.ones(5), np.ones(5), np.array([np.nan, np.nan, 1, 1, 1.0]))
    assert len(ev["j"]) == 0
    ev = A8.gap_events(t, np.ones(5), np.ones(5), np.array([1, 1, 1, 1, 1.0]))
    assert list(ev["j"]) == [2] and ev["gap"][0] == 0.0


def test_forward_return_signed_and_contiguity():
    t = np.concatenate([[0], H * np.arange(10, 16), [H * 40]])   # break between idx 0 and 1, bars 1..6 contiguous, then a break
    o = np.arange(8, dtype=float) + 100
    c = o + 0.5
    j = np.array([1])
    a = np.array([2.0])
    r, cont = A8.forward_return_A(t, o, c, j, a, 3)
    assert r[0] == pytest.approx((c[3] - o[1]) / 2.0) and cont[0]
    r6, cont6 = A8.forward_return_A(t, o, c, j, a, 6)
    assert r6[0] == pytest.approx((c[6] - o[1]) / 2.0) and cont6[0]
    r7, cont7 = A8.forward_return_A(t, o, c, j, a, 7)           # window reaches the next break
    assert np.isfinite(r7[0]) and not cont7[0]
    r8, cont8 = A8.forward_return_A(t, o, c, j, a, 8)           # runs past the end of the series
    assert np.isnan(r8[0]) and not cont8[0]


def test_gap_stats_percentiles_shares_and_jumped_stop():
    gap = np.array([-3.0, -1.2, -0.4, 0.0, 0.3, 0.7, 1.8, 2.5])
    s = A8.gap_stats(gap, years=2.0)
    a = np.abs(gap)
    assert s["n_breaks"] == 8 and s["breaks_per_year"] == 4.0
    assert s["median_abs"] == pytest.approx(np.median(a)) and s["max_abs"] == 3.0
    assert s["mean_signed"] == pytest.approx(gap.mean())
    assert s["share_gt_0.5"] == pytest.approx(5 / 8) and s["share_gt_1"] == pytest.approx(4 / 8)
    # stop 1 A: long jumped by gap < -1 (-3, -1.2) ; short jumped by gap > 1 (1.8, 2.5) -> 4 of 16 positions
    assert s["js1_share_positions"] == pytest.approx(4 / 16)
    assert s["js1_share_breaks"] == pytest.approx(4 / 8)
    # excess beyond 1 A: 2.0, 0.2, 0.8, 1.5 -> median 1.15
    assert s["js1_excess_median"] == pytest.approx(1.15)
    # stop 3 A: nothing beyond -> shares 0, excess NaN
    assert s["js3_share_positions"] == 0.0 and np.isnan(s["js3_excess_median"])


def test_gap_stats_empty():
    s = A8.gap_stats(np.array([]), 1.0)
    assert s["n_breaks"] == 0 and np.isnan(s["median_abs"]) and np.isnan(s["js1_share_positions"])


def test_modal_reopen_hours_needs_minimum_events():
    wd = np.array([0] * 30 + [1] * 10)
    hr = np.array([1] * 20 + [0] * 10 + [5] * 10)
    m = A8.modal_reopen_hours(wd, hr, min_events=20)
    assert m == {0: (1, 30)}


def test_continuation_stats_splits():
    signed = np.array([1.0, -1.0, 2.0, np.nan, 3.0])
    contig = np.array([True, False, True, True, False])
    half = np.array([0, 0, 1, 1, 1])
    s = A8.continuation_stats(signed, contig, half)
    assert s["n"] == 4 and s["mean"] == pytest.approx(1.25) and s["share_continue"] == pytest.approx(0.75)
    assert s["n_contig"] == 2 and s["mean_contig"] == pytest.approx(1.5)
    assert s["n_h1"] == 2 and s["mean_h1"] == 0.0 and s["n_h2"] == 2 and s["median_h2"] == 2.5


def test_hourly_year_mask_flags_sparse_years():
    t_sparse = np.arange(0, 100) * 4 * H                           # 1970: 4-hour bars
    start_2000 = int(pd.Timestamp("2000-01-03").value // 10 ** 9)
    t_dense = start_2000 + np.arange(0, 200) * H                   # 2000: hourly bars
    t = np.concatenate([t_sparse, t_dense])
    m = A8.hourly_year_bar_mask(t)
    assert not m[:100].any() and m[100:].all()
    tot, hrs = A8.exposure_years(t, m)
    assert hrs == pytest.approx(199 * H / (365.25 * 86400)) and tot > hrs


# --- start year rule --------------------------------------------------------------------------
def test_start_epoch_first_year_with_1000_bars():
    y1 = int(pd.Timestamp("1999-03-01").value // 10 ** 9) + H * np.arange(300)         # 300 bars in 1999
    y2 = int(pd.Timestamp("2000-01-03").value // 10 ** 9) + H * np.arange(1200)        # 1200 bars in 2000
    df = _bars(np.concatenate([y1, y2]))
    assert C2.start_epoch_from_h1(df) == int(pd.Timestamp("2000-01-01").value // 10 ** 9)


# --- A5 lead-lag ------------------------------------------------------------------------------
def test_align_inner_has_no_filling():
    tx, ty = np.array([0, 1, 2, 3, 5]), np.array([1, 2, 4, 5])
    t, lx, ly = A5.align_inner(tx, np.exp(np.arange(5.0)), ty, np.exp(np.arange(4.0) + 10))
    assert list(t) == [1, 2, 5]
    assert list(lx) == pytest.approx([1.0, 2.0, 4.0]) and list(ly) == pytest.approx([10.0, 11.0, 13.0])


def test_back_fwd_alignment():
    lx = np.array([0.0, 1, 3, 6, 10])
    back, fwd = A5.back_fwd(lx, 2)
    assert np.isnan(back[:2]).all() and list(back[2:]) == [3, 5, 7]
    assert np.isnan(fwd[-2:]).all() and list(fwd[:3]) == [3, 5, 7]


def test_lagged_corr_detects_a_planted_lead_and_not_the_reverse():
    rng = np.random.default_rng(1)
    n = 6000
    rx = rng.normal(0, 1, n)
    ry = np.zeros(n)
    ry[1:] = 0.8 * rx[:-1] + 0.6 * rng.normal(0, 1, n - 1)     # y(t) follows x(t-1)
    lx, ly = np.cumsum(rx), np.cumsum(ry)
    t = np.arange(n) * H
    res = A5.lead_lag_row(t, lx, ly, 1)
    assert res["x_leads_y"]["corr_all"] > 0.6
    assert abs(res["y_leads_x"]["corr_all"]) < 0.06
    assert res["x_leads_y"]["corr_h1"] > 0.5 and res["x_leads_y"]["corr_h2"] > 0.5
    assert abs(res["x_leads_y"]["control_corr_h1"]) < 0.1               # shifting the target destroys it
    assert abs(res["x_leads_y"]["same_time_corr_all"]) < 0.06


def test_meets_bar_needs_same_sign_and_size_in_both_halves():
    assert A5.meets_bar(0.04, 0.031) and A5.meets_bar(-0.05, -0.03)
    assert not A5.meets_bar(0.04, -0.04) and not A5.meets_bar(0.04, 0.0299) and not A5.meets_bar(np.nan, 0.05)


def test_pair_list_counts_and_no_duplicates():
    idx = ["A%d" % i for i in range(10)]
    fx = ["EURUSD", "AUDUSD", "NZDUSD", "USDJPY"] + ["F%d" % i for i in range(14)]
    p = A5.pair_list(idx, fx)
    assert len(p) == 45 + 3 + 17 + 4
    assert len({frozenset(x[:2]) for x in p}) == len(p)
    assert ("AUDUSD", "XAUUSD", "audusd_nzdusd_vs_xau_us500") in p


# --- A5 rank spread ---------------------------------------------------------------------------
def test_rank_spread_exact_on_a_planted_pattern():
    # 9 instruments, L = 2. Instrument i changes by i per axis step (persistent): top third wins.
    n_axis, n_i, L = 9, 9, 2
    C_ = np.cumsum(np.tile(np.arange(n_i, dtype=float), (n_axis, 1)), axis=0)
    A_ = np.ones_like(C_)
    js, sp, npart = A5.rank_spread(C_, A_, L, min_names=8)
    assert list(js) == [2, 4, 6] and list(npart) == [9, 9, 9]
    # next-L change of instrument i = 2 i; top third = i 6,7,8 -> 14, bottom third i 0,1,2 -> 2; spread 12
    assert sp == pytest.approx([12.0, 12.0, 12.0])


def test_rank_spread_reversal_and_participation_rules():
    n_i = 9
    base = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0.0])
    # past move ranks instruments 0..8; next move is the reverse -> negative spread
    C_ = np.zeros((5, n_i))
    C_[2] = np.arange(n_i)               # t = L = 2
    C_[4] = C_[2] + (8 - np.arange(n_i))
    A_ = np.ones_like(C_)
    js, sp, _ = A5.rank_spread(C_, A_, 2, min_names=8)
    assert list(js) == [2] and sp[0] == pytest.approx((np.mean([2, 1, 0]) - np.mean([8, 7, 6])))
    # an instrument without a bar at t-L is not used; fewer than min_names -> the rebalance is skipped
    C2_ = C_.copy()
    C2_[0, :3] = np.nan
    js2, _, _ = A5.rank_spread(C2_, A_, 2, min_names=8)
    assert len(js2) == 0


def test_spread_summary_t_share_and_halves():
    sp = np.array([1.0, 2.0, 3.0, -1.0, 1.0, 2.0])
    s = A5.spread_summary(np.arange(6) * 100, sp)
    assert s["n_rebalances"] == 6 and s["mean_spread_A"] == pytest.approx(sp.mean())
    assert s["t_stat"] == pytest.approx(sp.mean() / (sp.std(ddof=1) / np.sqrt(6)))
    assert s["share_positive"] == pytest.approx(5 / 6)
    assert s["n_h1"] == 3 and s["n_h2"] == 3 and s["mean_h1"] == pytest.approx(2.0) and s["mean_h2"] == pytest.approx(2 / 3)


def test_median_pairwise_corr_and_min_periods():
    rng = np.random.default_rng(3)
    z = rng.normal(size=200)
    R = pd.DataFrame({"a": z + 0.1 * rng.normal(size=200), "b": z + 0.1 * rng.normal(size=200),
                      "c": rng.normal(size=200), "d": np.where(np.arange(200) < 20, 0.1, np.nan)})
    d = A5.median_pairwise_corr(R, min_periods=60)
    assert d["n_instruments"] == 3 and d["n_pairs"] == 3          # 'd' has too few returns
    assert 0.0 < d["median_corr"] < 0.3 and d["q75"] > 0.4
    assert d["median_abs_corr"] >= abs(d["median_corr"])
    assert A5.median_pairwise_corr(R[["a"]])["n_pairs"] == 0


def test_group_calendar_ignores_sparse_extra_bars():
    # 10 instruments on days 0..9 plus one extra time stamp held by only 2 of them
    t = list(range(10)) + [100]
    os_ = []
    for i in range(10):
        tt = np.array(t if i < 2 else t[:-1], np.int64) * 86400
        os_.append({"t": tt, "c": np.ones(len(tt)), "A": np.ones(len(tt))})
    axis, Cm, Am = A5._matrices(os_)
    assert len(axis) == 10 and axis[-1] == 9 * 86400 and Cm.shape == (10, 10)
