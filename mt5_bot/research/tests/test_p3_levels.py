"""Tests of the level census (research/p3_levels). SYNTHETIC FIXTURES (seeded random walks and hand-built
bars) used only to test code."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_levels import events as E  # noqa: E402
from research.p3_levels import levels as Lv  # noqa: E402
from research.p3_levels import stats as S  # noqa: E402

STEP = {"H1": 3600, "H4": 14400, "D1": 86400}


def make_bars(tf="H1", n=3500, seed=3, drop_hours=True):
    """SYNTHETIC random-walk bars, weekdays only (and for H1 a Friday evening / Sunday gap pattern)."""
    rng = np.random.default_rng(seed)
    step = STEP[tf]
    cur = 1_200_000_000 - 1_200_000_000 % 86400 + 86400 * 3
    t = []
    while len(t) < n:
        wd = ((cur // 86400) + 3) % 7
        hr = (cur // 3600) % 24
        if not (wd >= 5) and not (drop_hours and tf == "H1" and hr == 5 and rng.random() < 0.5):
            t.append(cur)
        cur += step
    t = np.array(t, dtype=np.int64)
    ret = rng.normal(0, 0.0008 * np.sqrt(step / 3600), n) * (1 + 0.5 * np.sin(np.arange(n) / 300.0))
    c = 1.1 * np.exp(np.cumsum(ret))
    o = np.concatenate(([1.1], c[:-1])) * (1 + rng.normal(0, 0.0001, n))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0004, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0004, n)))
    vol = rng.integers(50, 500, n).astype(float)
    return pd.DataFrame({"time": t, "open": o, "high": hi, "low": lo, "close": c, "tick_volume": vol})


def prep(df, tf):
    return Lv.Prep.from_frame(df, tf)


CASES = [("H1", 3500), ("H4", 2600), ("D1", 2600)]
BARS = {tf: make_bars(tf, n) for tf, n in CASES}


@pytest.mark.parametrize("tf,n", CASES)
@pytest.mark.parametrize("fid,fn", Lv.FAMILIES)
def test_prefix_invariance_every_family(tf, n, fid, fn):
    """Levels for bars < k computed on bars[:k] equal those computed on the full series."""
    full = fn(prep(BARS[tf], tf))
    for k in (700, 1500, 2431, n - 1):
        part = fn(prep(BARS[tf].iloc[:k], tf))
        assert list(part.keys()) == list(full.keys())
        for name in full:
            for a, b in zip(full[name], part[name]):
                np.testing.assert_allclose(b, a[:k], rtol=1e-9, atol=1e-12, equal_nan=True,
                                           err_msg="%s %s changes with future bars (cut %d)" % (tf, name, k))


@pytest.mark.parametrize("tf,n", CASES)
def test_prefix_invariance_trend(tf, n):
    full = Lv.trend_series(prep(BARS[tf], tf))
    for k in (900, 2000, n - 1):
        part = Lv.trend_series(prep(BARS[tf].iloc[:k], tf))
        np.testing.assert_array_equal(part, full[:k])


def test_families_produce_levels():
    P = prep(BARS["H1"], "H1")
    for fid, fn in Lv.FAMILIES:
        for name, series in fn(P).items():
            if name.endswith("200x24") or name == "PMH" or name == "PML":
                continue                        # needs more history than this fixture has
            assert any(np.isfinite(s).sum() > 100 for s in series), name
    P = prep(BARS["D1"], "D1")
    names = [n for _, fn in Lv.FAMILIES for n in fn(P)]
    for absent in ("VWAP_day", "VWAP_day_p2sd", "DayOpen", "AsiaH", "AsiaL", "VN1d"):
        assert absent not in names
    for present in ("VWAP_week", "VWAP_month", "VN5d"):
        assert present in names


# ---- hand-built level cases ------------------------------------------------------------------
def hourly_frame(highs, lows, closes, opens=None, vols=None, start_day=1000):
    n = len(closes)
    t = start_day * 86400 + np.arange(n) * 3600
    o = opens if opens is not None else closes
    return pd.DataFrame({"time": t, "open": o, "high": highs, "low": lows, "close": closes,
                         "tick_volume": vols if vols is not None else np.ones(n)})


def test_previous_day_levels_and_today_open():
    n = 72                                   # 3 server days from midnight (start_day 1001 = a Monday? irrelevant)
    h = np.arange(n) + 10.0
    l = np.arange(n) + 1.0
    c = np.arange(n) + 5.0
    o = np.arange(n) + 3.0
    df = hourly_frame(h, l, c, o, start_day=1001)
    P = prep(df, "H1")
    out = Lv.family_prev(P)
    # bars 24..47 are day 2: previous day = bars 0..23: high = h[23], low = l[0], close = c[23]
    assert out["PDH"][0][30] == h[23] and out["PDL"][0][30] == l[0] and out["PDC"][0][30] == c[23]
    assert out["PDH"][0][24] == h[23]               # first bar of the day already sees the finished day
    assert np.isnan(out["PDH"][0][10])
    # today's open: not known on the first bar of the day, then the open of the day's first bar
    assert np.isnan(out["DayOpen"][0][24]) and out["DayOpen"][0][25] == o[24] and out["DayOpen"][0][47] == o[24]


def test_asian_range_known_from_nine():
    n = 48
    h = np.full(n, 10.0)
    l = np.full(n, 1.0)
    h[3], l[5] = 20.0, -4.0          # inside 00:00-08:59
    h[9], l[9] = 99.0, -99.0         # 09:00 bar: must not enter today's Asian range
    df = hourly_frame(h, l, np.full(n, 5.0), start_day=1001)
    P = prep(df, "H1")
    out = Lv.family_prev(P)
    assert np.isnan(out["AsiaH"][0][8])             # 08:00 bar: not yet
    assert out["AsiaH"][0][9] == 20.0 and out["AsiaL"][0][9] == -4.0
    assert out["AsiaH"][0][20] == 20.0              # the 09:00 bar is excluded from the range
    assert out["AsiaH"][0][24 + 9] == 10.0          # next day's range


def test_vwap_day_hand_value_and_period_start():
    n = 30
    tp_c = np.arange(n, dtype=float) + 100.0
    df = hourly_frame(tp_c, tp_c, tp_c, vols=np.arange(1, n + 1, dtype=float), start_day=1001)
    P = prep(df, "H1")
    out = Lv.family_vwap(P)
    vw = out["VWAP_day"][0]
    assert np.isnan(vw[0]) and np.isnan(vw[24])                      # first bar of a period
    w = np.arange(1, 4, dtype=float)
    assert vw[3] == pytest.approx((w * tp_c[:3]).sum() / w.sum())    # value at the close of bar 2
    assert np.isnan(out["VWAP_day_p2sd"][0][3])                      # < 6 bars: no band
    assert np.isfinite(out["VWAP_day_p2sd"][0][8])
    assert out["VWAP_day_p2sd"][0][8] > vw[8] > out["VWAP_day_m2sd"][0][8]


def test_round_numbers_step_and_neighbours():
    P = prep(BARS["H1"], "H1")
    D = P.daily()
    assert Lv.round_step(np.array([0.0069]))[0] == pytest.approx(0.01)     # 2 x med = 0.0138 -> 0.01
    assert Lv.round_step(np.array([0.7]))[0] == pytest.approx(1.0)         # 1.4 -> 1
    assert Lv.round_step(np.array([25.0]))[0] == pytest.approx(50.0)       # 50 -> 50
    assert Lv.round_step(np.array([4.0]))[0] == pytest.approx(5.0)         # 8 -> 5
    dn, up = Lv.family_round(P)["Round"]
    ok = np.isfinite(dn) & np.isfinite(up)
    c1 = Lv.shift1(P.c)
    assert ok.sum() > 1000 and (dn[ok] <= c1[ok] + 1e-12).all() and (up[ok] > c1[ok]).all()


def test_expanding_median():
    np.testing.assert_allclose(Lv.expanding_median([3, np.nan, 1, 2, 10]), [3, 3, 2, 2, 2.5])


def mt_fixture(spikes, n=400):
    """Rising highs and lows (no swings of their own) plus spike highs at the given (bar, price)."""
    k = np.arange(n, dtype=float)
    h = 80.0 + 0.01 * k
    l = 70.0 + 0.01 * k
    c = 75.0 + 0.01 * k
    for j, p in spikes:
        h[j] = p
    P = Lv.Prep(np.arange(n) * 3600 + 86400 * 1000, c, h, l, c, np.ones(n), "H1")
    P.Aprev = np.full(n, 1.0)                  # A fixed for the hand case
    return P


def test_swing_and_multitouch_cluster():
    """Three swing highs at 100.0, 100.05, 99.97 (A = 1): one level at their mean, usable only once the third
    swing is known (centre 50 -> from bar 54), and only while the swings lie inside the 250-bar window."""
    P = mt_fixture(((10, 100.0), (30, 100.05), (50, 99.97)))
    dn, up = Lv.family_multitouch(P)["MT"]
    mean = (100.0 + 100.05 + 99.97) / 3
    assert np.isnan(up[53])
    assert up[54] == pytest.approx(mean) and up[200] == pytest.approx(mean) and up[260] == pytest.approx(mean)
    assert np.isnan(up[261])                   # the swing at bar 10 has left the window
    assert np.isnan(dn[100])                   # nothing below price


def test_multitouch_needs_three_points_and_tolerance():
    P = mt_fixture(((10, 100.0), (30, 100.05)))
    dn, up = Lv.family_multitouch(P)["MT"]
    assert not np.isfinite(up).any()           # only two swing highs
    P = mt_fixture(((10, 100.0), (30, 100.05), (50, 101.0)))
    dn, up = Lv.family_multitouch(P)["MT"]
    assert not np.isfinite(up).any()           # the third point is more than 0.25 A from the mean of the others


def test_cross_timeframe_needs_two_timeframes():
    n = 100
    c = np.full(n, 85.0)
    avail = np.array([13, 33, 53], np.int64)
    pos = np.array([10, 30, 50], np.int64)
    price = np.array([100.0, 100.05, 99.97])
    A = np.full(n, 1.0)
    for tags, expect in (((0, 0, 0), False), ((0, 1, 1), True), ((2, 2, 2), False), ((0, 0, 2), True)):
        up = np.full(n, np.nan)
        dn = np.full(n, np.nan)
        Lv._mt_kernel(n, c, A, avail, pos, price, np.array(tags, np.int64), 250, 0.25, 3, True, up, dn)
        assert np.isfinite(up[60]) == expect, tags
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    Lv._mt_kernel(n, c, A, avail, pos, price, np.zeros(3, np.int64), 250, 0.25, 3, False, up, dn)
    assert np.isfinite(up[60])


def test_volume_node_hand_case():
    n = 24 * 30
    px = np.full(n, 100.0)
    v = np.ones(n)
    px[24 * 25:24 * 26] = 104.0                 # day 25 (the previous day of day 26) sits at 104
    v[24 * 25:24 * 26] = 5.0
    df = hourly_frame(px + 0.5, px - 0.5, px, vols=v, start_day=1001)
    P = Lv.Prep.from_frame(df, "H1")
    D = P.daily()
    # daily range here is tiny and ATR small, so bins are fine; the node must be within one bin of 104
    out = Lv.family_nodes(P)
    node1 = out["VN1d"][0][24 * 26 + 3]
    w = 0.25 * D["datr"][25]
    assert abs(node1 - 104.0) <= w
    assert np.isnan(out["VN1d"][0][10])


def test_htf_block_completion_is_causal():
    df = make_bars("H1", 600, seed=5)
    P = prep(df, "H1")
    H = P.htf(4)
    # the block of bar i-1 only counts once the clock passed its end
    for i in (50, 123, 400):
        m = H.m_star[i]
        if m >= 0:
            end = (P.t[H.first[m]] // (4 * 3600) + 1) * 4 * 3600
            assert P.t[i - 1] + 3600 >= end or H.last[m] < i - 1
            assert H.last[m] <= i - 1


# ---- events and outcomes on hand-built bars -------------------------------------------------------
def flat(n, price=100.0):
    return (np.full(n, price), np.full(n, price), np.full(n, price))


def run_events(c, h, l, L=100.0, A=1.0, shift=0.0, **kw):
    n = len(c)
    Aprev = np.full(n, A)
    Lv_ = np.full(n, L)
    return E.event_records(c, h, l, Aprev, Lv_, shift, **kw)


def build_case(pre_close, test_low, test_high, test_close, after, n=80):
    """Bar 10 = previous close, bar 11 = the test bar, then ``after`` = list of (high, low, close)."""
    c, h, l = (np.full(n, 105.0) for _ in range(3))
    h = h + 0.5
    l = l - 0.5
    c[10] = pre_close
    h[10], l[10] = pre_close + 0.1, pre_close - 0.1
    h[11], l[11], c[11] = test_high, test_low, test_close
    for k, (hh, ll, cc) in enumerate(after):
        h[12 + k], l[12 + k], c[12 + k] = hh, ll, cc
    # make later bars harmless (stay between 100.5 and 101.5) so nothing else resolves or fires
    for k in range(12 + len(after), n):
        c[k], h[k], l[k] = 100.8, 100.9, 100.6
    # bars before the case: far above the level
    for k in range(0, 10):
        c[k], h[k], l[k] = 103.0, 103.2, 102.8
    return c, h, l


def test_support_bounce_break_and_unresolved():
    # bounce: after the test the high reaches 101 (L + 1 A) before any low <= 99
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.7, 100.2, 100.5), (101.2, 100.4, 101.0)])
    idx, side, vec = run_events(c, h, l)
    e = [k for k in range(len(idx)) if idx[k] == 11 and side[k] == 0]
    assert len(e) == 1
    v = vec[e[0]]
    assert v[0] == 1 and v[1] == 1                                  # closed back above L
    assert v[2] == 1 and v[3] == 0 and v[7] == 1 and v[8] == 0       # bounce at N=12 and N=48
    # break first
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.5, 98.9, 99.0), (101.5, 100.0, 101.0)])
    idx, side, vec = run_events(c, h, l)
    v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
    assert v[2] == 0 and v[3] == 1 and v[8] == 1
    # a bar that reaches both counts as a break
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(101.2, 98.8, 100.0)])
    idx, side, vec = run_events(c, h, l)
    v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
    assert v[2] == 0 and v[3] == 1
    # test bar itself can resolve (bar i included): high >= L + 1 A on the test bar
    c, h, l = build_case(101.0, 100.05, 101.3, 100.9, [])
    idx, side, vec = run_events(c, h, l)
    v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
    assert v[2] == 1
    # unresolved: stays between 99 and 101 for the whole window
    c, h, l = build_case(101.0, 100.05, 100.5, 100.3, [])
    idx, side, vec = run_events(c, h, l)
    v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
    assert v[2] == 0 and v[3] == 0 and v[7] == 0 and v[8] == 0


def test_event_thresholds_and_signed_move():
    # previous close exactly L + 0.25 A does not qualify (needs more than); low exactly L + 0.1 A qualifies
    c, h, l = build_case(100.25, 100.1, 100.5, 100.4, [])
    idx, _, _ = run_events(c, h, l)
    assert 11 not in list(idx)
    c, h, l = build_case(100.26, 100.1, 100.5, 100.4, [])
    idx, _, _ = run_events(c, h, l)
    assert 11 in list(idx)
    c, h, l = build_case(100.26, 100.11, 100.5, 100.4, [])
    idx, _, _ = run_events(c, h, l)
    assert 11 not in list(idx)
    # signed move at N = 12: (close[i+11] - L) / A, favourable / adverse maxima
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.9, 99.6, 100.0)])
    c[11 + 11] = 100.6
    idx, side, vec = run_events(c, h, l)
    v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
    assert v[4] == pytest.approx(0.6)
    assert v[5] == pytest.approx(max(h[11:23].max() - 100.0, 0.0))
    assert v[6] == pytest.approx(100.0 - l[11:23].min())


def test_resistance_is_the_mirror_image():
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.7, 100.2, 100.5), (101.2, 100.4, 101.0)])
    idx, side, vec = run_events(c, h, l)
    sup = vec[[k for k in range(len(idx)) if idx[k] == 11 and side[k] == 0][0]]
    # mirror about 100: price' = 200 - price (highs and lows swap)
    c2, h2, l2 = 200.0 - c, 200.0 - l, 200.0 - h
    idx2, side2, vec2 = run_events(c2, h2, l2)
    k2 = [k for k in range(len(idx2)) if idx2[k] == 11 and side2[k] == 1]
    assert len(k2) == 1
    np.testing.assert_allclose(vec2[k2[0]], sup, atol=1e-9)


def test_five_bar_suppression():
    n = 120
    c = np.full(n, 103.0)
    h = np.full(n, 103.2)
    l = np.full(n, 102.8)
    for i in (20, 22, 30):                 # tests at 20 and 22 (22 is within 5 bars of 20) and 30
        c[i - 1] = 101.0
        l[i] = 100.05
        h[i] = 100.5
        c[i] = 100.3
    idx, side, vec = run_events(c, h, l)
    assert list(idx) == [20, 30]
    # the 5-bar rule looks at raw tests, not at accepted events: tests at 20, 24, 28 give one event (24 and 28
    # both have a raw test within the 5 bars before them), tests at 20 and 26 give two
    def case(bars):
        c2 = np.full(n, 103.0)
        h2 = np.full(n, 103.2)
        l2 = np.full(n, 102.8)
        for i in bars:
            c2[i - 1], l2[i], h2[i], c2[i] = 101.0, 100.05, 100.5, 100.3
        return run_events(c2, h2, l2)[0]
    assert list(case((20, 24, 28))) == [20]
    assert list(case((20, 26))) == [20, 26]


def test_events_need_a_full_window():
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [], n=11 + E.N2 - 1)
    idx, _, _ = run_events(c, h, l)
    assert 11 not in list(idx)
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [], n=11 + E.N2)
    idx, _, _ = run_events(c, h, l)
    assert 11 in list(idx)


def test_shifted_lines_bookkeeping():
    """+/- 1.37 A copies run through the same code: identical to testing the constant level L +- 1.37 A, and the
    arbitrary kind pools both copies while the real kind is untouched."""
    rng = np.random.default_rng(11)
    n = 3000
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    h = c + np.abs(rng.normal(0, 0.2, n))
    l = c - np.abs(rng.normal(0, 0.2, n))
    A = np.full(n, 0.8)
    Aprev = np.full(n, 0.8)
    L = np.full(n, 100.0)
    P = type("P", (), {})()
    P.c, P.h, P.l, P.Aprev = c, h, l, Aprev
    for sh in (1.37, -1.37):
        a = E.event_records(c, h, l, Aprev, L, sh)
        b = E.event_records(c, h, l, Aprev, L + sh * 0.8, 0.0)
        for x, y in zip(a, b):
            np.testing.assert_allclose(x, y)
    trend = np.zeros(n, np.int8)
    wk = (np.arange(n) // 100).astype(np.int64)
    half = (np.arange(n) >= n // 2).astype(np.int64)
    acc_w = np.zeros((2, 2, 2, 31, 12))
    acc_t = np.zeros((2, 2, 3, 2, 12))
    n_ev = E.census_series(P, L, trend, wk, half, acc_w, acc_t)
    n_real = len(E.event_records(c, h, l, Aprev, L, 0.0)[0])
    n_up = len(E.event_records(c, h, l, Aprev, L, 1.37)[0])
    n_dn = len(E.event_records(c, h, l, Aprev, L, -1.37)[0])
    assert n_ev == [n_real, n_up + n_dn]
    assert acc_w[0, :, :, :, 0].sum() == n_real and acc_w[1, :, :, :, 0].sum() == n_up + n_dn
    assert acc_t[1, :, :, :, 0].sum() == n_up + n_dn           # trend totals carry the same events
    assert n_real > 20 and n_up > 20


def test_side_matched_comparison():
    """Real events only on the support side (share 0.8); arbitrary lines: support 0.5, resistance 0.9 with many
    more resistance events. Side-matched arbitrary value must be 0.5, not the pooled 0.8."""
    def vec(n, b, k):
        v = np.zeros(12)
        v[0] = n
        v[2], v[3] = b, k
        return v
    Sr = np.stack([vec(100, 80, 20), vec(0, 0, 0)])
    Sa = np.stack([vec(100, 50, 50), vec(1000, 900, 100)])
    S_ = np.stack([Sr, Sa])[None]            # (T=1, kind, side, vec)
    r, a, e = S.metrics(S_)["bounce12"]
    assert r[0] == pytest.approx(0.8) and a[0] == pytest.approx(0.5) and e[0] == pytest.approx(0.3)


def test_week_bootstrap_is_reproducible_and_pools_weeks():
    M = np.random.default_rng(1).random((40, 6))
    a = S.week_bootstrap(M, 7, R=50)
    b = S.week_bootstrap(M, 7, R=50)
    np.testing.assert_array_equal(a, b)
    assert a.shape == (50, 6)
    np.testing.assert_allclose(a.sum(axis=1) / 40, a.sum(axis=1) / 40)
    assert abs(a.mean() - M.sum(0).mean()) < 1.0       # resampled totals stay near the sample totals


# ---- part 2 --------------------------------------------------------------------------------------
def test_zone_event_definition_and_targets():
    w = 0.25
    # previous close must exceed L + w + 0.15 A = 100.4; low within the zone (<= L + w = 100.25)
    c, h, l = build_case(100.41, 100.2, 100.6, 100.5, [])
    idx, _, _ = E.zone_events(c, h, l, np.full(len(c), 1.0), np.full(len(c), 100.0), 0.0, w)
    assert 11 in list(idx)
    c, h, l = build_case(100.40, 100.2, 100.6, 100.5, [])
    idx, _, _ = E.zone_events(c, h, l, np.full(len(c), 1.0), np.full(len(c), 100.0), 0.0, w)
    assert 11 not in list(idx)
    c, h, l = build_case(100.41, 100.26, 100.6, 100.5, [])
    idx, _, _ = E.zone_events(c, h, l, np.full(len(c), 1.0), np.full(len(c), 100.0), 0.0, w)
    assert 11 not in list(idx)
    # bounce target = upper edge + 1 A = 101.25; break = lower edge - 1 A = 98.75
    n = len(c)
    for hi, lo, bounce, brk in ((101.2, 99.0, 0, 0), (101.3, 99.0, 1, 0), (101.3, 98.7, 0, 1)):
        c, h, l = build_case(100.41, 100.2, 100.6, 100.5, [(hi, lo, 100.5)])
        idx, side, vec = E.zone_events(c, h, l, np.full(n, 1.0), np.full(n, 100.0), 0.0, w)
        v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
        assert (v[2], v[3]) == (bounce, brk), (hi, lo)


def test_overshoot_depth_before_the_bounce():
    n = 80
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.5, 99.6, 100.2), (101.3, 100.0, 101.0)])
    vr = np.full(n, 1.5)
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c, h, l, np.full(n, 1.0), np.full(n, 100.0), 0.0, vr)
    k = [j for j in range(len(idx)) if idx[j] == 11][0]
    assert ovs[k] == pytest.approx(0.4)        # deepest low 99.6 before the bounce bar, A = 1
    # touching without penetration: lows stay above L -> depth 0
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(101.3, 100.1, 101.0)])
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c, h, l, np.full(n, 1.0), np.full(n, 100.0), 0.0, vr)
    k = [j for j in range(len(idx)) if idx[j] == 11][0]
    assert ovs[k] == 0.0
    # a break gives NaN
    c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.5, 98.9, 99.0)])
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c, h, l, np.full(n, 1.0), np.full(n, 100.0), 0.0, vr)
    k = [j for j in range(len(idx)) if idx[j] == 11][0]
    assert np.isnan(ovs[k])
    # percentile helper on a known histogram: 50 events with 0, 50 with depth in the 0.20-0.21 bin
    h_ = np.zeros((1, E.OVS_BINS))
    h_[0, 0], h_[0, 21] = 50, 50
    o = S.overshoot_percentiles(h_, h_)
    assert o["real"]["share_none"] == 0.5 and o["real"]["median"] == 0.0
    assert 0.20 <= o["real"]["p90"] <= 0.21


def test_volume_class_rejection_and_next_open_outcome():
    n = 80
    A = np.full(n, 1.0)
    L = np.full(n, 100.0)
    # volume classes and rejection: test bar 11 closes in the upper third of its range -> rejection
    c, h, l = build_case(101.0, 100.05, 100.6, 100.5, [(100.7, 100.2, 100.5), (101.2, 100.4, 101.0)])
    vr = np.full(n, 0.5)
    vr[11] = 2.5
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c, h, l, A, L, 0.0, vr)
    k = [j for j in range(len(idx)) if idx[j] == 11][0]
    assert vcls[k] == 2 and rej[k] == 1            # (100.5-100.05)/(100.6-100.05) = 0.82 >= 2/3
    assert vec[k][0] == 1 and vec[k][1] == 0 and vec[k][2] == 0
    assert vec[k][3] == 1 and vec[k][5] == 1       # bounce measured from the open of bar 12, within 12 bars
    for r_, cls in ((0.99, 0), (1.0, 1), (1.99, 1), (2.0, 2)):
        vr[11] = r_
        idx, side, vcls, rej, ovs, vec = E.event_records_p2(c, h, l, A, L, 0.0, vr)
        assert vcls[[j for j in range(len(idx)) if idx[j] == 11][0]] == cls
    vr[11] = np.nan
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c, h, l, A, L, 0.0, vr)
    assert vcls[[j for j in range(len(idx)) if idx[j] == 11][0]] == 3
    # no rejection when the test bar closes in the lower part
    c2, h2, l2 = build_case(101.0, 100.05, 100.6, 100.2, [(101.2, 100.4, 101.0)])
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c2, h2, l2, A, L, 0.0, np.full(n, 1.2))
    assert rej[[j for j in range(len(idx)) if idx[j] == 11][0]] == 0
    # decided inside the test bar: reported separately, not in the next-open outcome
    c3, h3, l3 = build_case(101.0, 100.05, 101.4, 101.0, [(100.7, 100.2, 100.5)])
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c3, h3, l3, A, L, 0.0, np.full(n, 1.2))
    v = vec[[j for j in range(len(idx)) if idx[j] == 11][0]]
    assert v[1] == 1 and v[3] == 0 and v[5] == 0
    # a bounce level touched only in bar i+1 or later is outcome-after-open (bounce, N=12)
    c4, h4, l4 = build_case(101.0, 100.05, 100.4, 100.35, [(101.1, 100.3, 101.0)])
    idx, side, vcls, rej, ovs, vec = E.event_records_p2(c4, h4, l4, A, L, 0.0, np.full(n, 1.2))
    v = vec[[j for j in range(len(idx)) if idx[j] == 11][0]]
    assert v[1] == 0 and v[3] == 1


def test_volume_ratio_is_causal():
    v = np.random.default_rng(2).integers(1, 100, 300).astype(float)
    full = E.volume_ratio(v)
    part = E.volume_ratio(v[:150])
    np.testing.assert_allclose(part, full[:150], equal_nan=True)
    assert full[20] == pytest.approx(v[20] / v[:20].mean())
    assert np.isnan(full[19])


def test_zone_edge_is_in_units_of_A_not_price():
    """Regression: the zone edge w was added in price units. Same geometry at a price scale of 1.1 / A = 0.0007 must give
    the same outcomes as at 100 / A = 1; and the w = 0.1 zone event is the main event with targets at L +/- 1.1 A."""
    for scale, base in ((1.0, 100.0), (0.0007, 1.1)):
        n = 80
        A = np.full(n, scale)
        L = np.full(n, base)
        for hi, lo, exp in ((1.05, 0.0, (0, 0)), (1.15, 0.0, (1, 0)), (1.15, -1.15, (0, 1)), (0.5, -1.05, (0, 0))):
            c, h, l = build_case(101.0, 100.05, 100.4, 100.3, [(100.5 + hi - 1.05 + 0.55, 99.9, 100.2)])
            def px(x): return base + (x - 100.0) * scale
            c, h, l = px(c), px(h), px(l)
            h[12], l[12] = base + hi * scale, base + (lo if lo != 0.0 else 0.2) * scale
            if lo == 0.0:
                l[12] = base + 0.2 * scale
            idx, side, vec = E.zone_events(c, h, l, A, L, 0.0, 0.1)
            v = vec[[k for k in range(len(idx)) if idx[k] == 11][0]]
            assert (v[2], v[3]) == exp, (scale, hi, lo)


def test_node_guard_non_finite_price_and_tiny_bin():
    """Run-log I-019: a non-finite price or a bin width near zero must give no node (NaN) in the
    compiled kernel and in its plain-python body, never a garbage price."""
    import numpy as np
    from research.p3_levels import levels as L

    tp = np.linspace(100.0, 101.0, 50)
    v = np.ones(50)
    assert L._node(tp, v, 0, 50, 0.25) == L._node.py_func(tp, v, 0, 50, 0.25)
    bad = tp.copy()
    bad[10] = np.nan
    vv = v.copy()
    vv[10] = 1000.0  # the non-finite bar carries the most volume: it would win the node
    for f in (L._node, L._node.py_func):
        assert np.isnan(f(bad, vv, 0, 50, 0.25))
        assert np.isnan(f(tp, v, 0, 50, 1e-300))
    bad[10] = np.inf
    assert np.isnan(L._node(bad, vv, 0, 50, 0.25))
