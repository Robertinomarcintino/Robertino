"""s3ax (addendum 15): the ICT Unicorn setup as coded by the indicator, UN-1. Hand-made bar arrays with short parameters (swing 3, ATR 3, stop window 5) so that each rule can be pinned;
the real run uses the indicator's defaults only. Also: the addendum hash, the cost helper, the random control."""
import hashlib
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_unicorn_numba")
import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_unicorn import unicorn as U  # noqa: E402

ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum15.md"
ADDENDUM_SHA = "0bf1442f69d424573ad0672162320d62c9228170945a27fb0ac1d2d90f9c3c51"
SMALL = dict(swing=3, atr_len=3, atr_sl=3, sl_len=5)

# bars (open, high, low, close). Bar 3 is a swing low (17.0), bar 8 the highest candle (zone 20.5 .. 21.5), bar 11 closes below the swing low (bearish order block),
# bar 18 closes with its body above the zone (breaker), bar 19 completes a bullish gap that overlaps the zone (signal), bar 20 is the entry bar.
BASE = [
    (20.0, 20.4, 19.6, 19.8), (19.8, 20.0, 19.0, 19.2), (19.2, 19.4, 18.2, 18.4), (18.4, 18.6, 17.0, 17.2),
    (17.2, 18.0, 17.1, 17.9), (17.9, 19.0, 17.8, 18.9), (18.9, 20.0, 18.8, 19.9), (19.9, 21.0, 19.8, 20.9),
    (20.9, 21.5, 20.5, 20.6), (20.6, 20.7, 19.5, 19.6), (19.6, 19.7, 18.0, 18.1), (18.1, 18.2, 16.4, 16.5),
    (16.5, 16.8, 16.2, 16.4), (16.4, 16.7, 16.1, 16.5), (16.5, 16.9, 16.3, 16.8),
    (16.8, 17.5, 16.7, 17.4), (17.4, 19.0, 17.3, 18.9), (18.9, 20.5, 18.8, 20.4), (20.4, 22.5, 20.3, 22.4), (22.4, 23.0, 22.3, 22.9),
    (22.9, 24.0, 22.8, 23.9),                       # bar 20 = entry bar, close 23.9
]


def run(extra=(), **kw):
    p = dict(SMALL)
    p.update(kw)
    a = np.array(list(BASE) + list(extra), float)
    o, h, l, c = a.T
    tr, st, ev, ser = U.simulate(o, h, l, c, log_cap=500, **p)
    return tr, st, ev, ser, a


def events(ev, kind):
    return [r for r in ev if int(r[0]) == kind]


# ------------------------------------------------------------------------------------------ frozen text, Pine series
def test_addendum_hash():
    assert hashlib.sha256(ADDENDUM.read_bytes()).hexdigest() == ADDENDUM_SHA


def test_atr_wilder_seed_and_recursion():
    h = np.array([2.0, 3.0, 4.0, 5.0, 4.5])
    l = np.array([1.0, 1.5, 2.0, 3.0, 3.5])
    c = np.array([1.5, 2.5, 3.5, 4.5, 4.0])
    a = U.atr_wilder(h, l, c, 3)
    tr = [1.0, max(1.5, 1.5, 0.0), max(2.0, 1.5, 0.5), max(2.0, 1.5, 0.5), max(1.0, 0.0, 1.0)]
    assert np.isnan(a[0]) and np.isnan(a[1])
    assert a[2] == pytest.approx(np.mean(tr[:3]))                       # seed = SMA of the first 3 true ranges, first TR = high - low
    assert a[3] == pytest.approx((a[2] * 2 + tr[3]) / 3)                # Wilder recursion
    assert a[4] == pytest.approx((a[3] * 2 + tr[4]) / 3)


def test_highest_lowest_include_current_bar():
    x = np.array([1.0, 5.0, 2.0, 3.0, 4.0])
    assert np.isnan(U.highest(x, 3)[1])
    assert list(U.highest(x, 3)[2:]) == [5.0, 5.0, 4.0]
    assert list(U.lowest(x, 3)[2:]) == [1.0, 2.0, 2.0]


# ------------------------------------------------------------------------------------------ swings
def test_swing_confirmed_len_bars_late_and_only_on_flip():
    tr, st, ev, ser, a = run()
    lows = events(ev, U.EV_SWING_LOW)
    assert (int(lows[0][1]), int(lows[0][2]), lows[0][3]) == (6, 3, 17.0)      # swing low at bar 3 is known at bar 6 (3 bars later), never before
    assert all(int(r[1]) >= int(r[2]) + 3 for r in ev if int(r[0]) in (U.EV_SWING_HIGH, U.EV_SWING_LOW))
    # a falling staircase: every bar passes the raw test 'high[3] > highest(3)', the indicator makes ONE swing high on the flip from low-type to high-type
    up = [(10 + k, 10.5 + k, 9.5 + k, 10.2 + k) for k in range(8)]
    dn = [(18 - k, 18.5 - k, 17.5 - k, 17.8 - k) for k in range(12)]
    arr = np.array(up + dn, float)
    o, h, l, c = arr.T
    _, st, ev2, _ = U.simulate(o, h, l, c, log_cap=100, **SMALL)
    raw = sum(1 for i in range(3, len(h)) if h[i - 3] > h[i - 2:i + 1].max())
    assert raw >= 5
    assert len(events(ev2, U.EV_SWING_HIGH)) == 1


# ------------------------------------------------------------------------------------------ order block, size cap, breaker
def test_order_block_created_on_breaking_close_with_highest_high_candle():
    tr, st, ev, ser, a = run()
    ob = [r for r in events(ev, U.EV_OB_NEW) if int(r[2]) == 1][0]
    assert int(ob[1]) == 11                                   # dated at the breaking close (close 16.5 < swing low 17.0), not at the candle
    assert (ob[3], ob[4], int(ob[5])) == (21.5, 20.5, 8)      # zone = full range of the highest-high candle after the swing low (bar 8)


def test_order_block_size_cap_3_5_atr():
    tr, st, ev, ser, a = run()
    atr11 = ser["atr_s"][11]
    ok = U.simulate(*a.T, log_cap=100, ob_mult=1.0 / atr11 * (1 + 1e-9), **SMALL)
    no = U.simulate(*a.T, log_cap=100, ob_mult=1.0 / atr11 * (1 - 1e-9), **SMALL)
    assert any(int(r[2]) == 1 for r in events(ok[2], U.EV_OB_NEW))                   # height 1.0 <= cap: kept (equality allowed)
    assert not any(int(r[2]) == 1 for r in events(no[2], U.EV_OB_NEW))
    assert any(int(r[2]) == 1 for r in events(no[2], U.EV_OB_TOO_BIG))
    assert len(no[0]["side"]) == 0                                                    # without the zone there is no setup


def test_breaker_created_by_body_close_and_deleted_by_close_back():
    tr, st, ev, ser, a = run()
    br = [r for r in events(ev, U.EV_BREAKER) if int(r[2]) == 1]
    assert [int(r[1]) for r in br] == [18]                    # bar 18: max(open, close) = 22.4 > top 21.5; bars 12..17 (wick 20.5 on bar 17) did not break it
    assert not events(ev, U.EV_BREAKER_GONE)
    # close back below the bottom (20.5) after the breaker exists: removed on that bar, not on a close inside the box
    inside = run(extra=[(23.9, 24.0, 20.8, 21.0)])
    assert not events(inside[2], U.EV_BREAKER_GONE)
    below = run(extra=[(23.9, 24.0, 20.0, 20.4)])
    g = events(below[2], U.EV_BREAKER_GONE)
    assert len(g) == 1 and int(g[0][1]) == 21


# ------------------------------------------------------------------------------------------ FVG detection and its filters
def trio(bars):
    a = np.array(bars, float)
    return a.T


BULL = [(10.0, 10.6, 9.9, 10.5), (10.6, 12.2, 10.5, 12.1), (12.2, 13.0, 11.5, 12.9)]      # gap 10.6 .. 11.5
ATR = 1.0


def fv(bars, atr=ATR, same=True, gap=True, sens=1.5):
    o, h, l, c = trio(bars)
    return U.fvg_at(o, h, l, c, 2, atr, sens, same, gap)


def test_fvg_bullish_and_bearish_detected_with_edges():
    d, mx, mn = fv(BULL)
    assert (d, mx, mn) == (1, 11.5, 10.6)                      # max = low of the third bar, min = high of the first bar
    bear = [(30 - o, 30 - l, 30 - h, 30 - c) for o, h, l, c in BULL]       # mirror image
    d, mx, mn = fv(bear)
    assert d == -1 and mx == pytest.approx(19.4) and mn == pytest.approx(18.5)    # max = low of the first bar, min = high of the third bar


def test_fvg_filter_same_type_all_three_bars():
    mixed = [BULL[0], (12.0, 12.2, 10.7, 11.9), BULL[2]]      # middle bar closes below its open
    assert fv(mixed, same=True, gap=False)[0] == 0
    assert fv(mixed, same=False, gap=False)[0] == 1            # without the rule it is a gap (close[1] 11.9 > high[0] 10.6)


def test_fvg_filter_no_gap_between_close_and_next_open():
    big_gap = [BULL[0], (11.75, 12.3, 10.5, 12.1), BULL[2]]    # |close[0] - open[1]| = |10.5 - 11.75| = 1.25
    assert fv(big_gap, atr=1.0, gap=True)[0] == 0
    assert fv(big_gap, atr=1.0, gap=False)[0] == 1
    assert fv(big_gap, atr=1.25, gap=True)[0] == 1             # equal is allowed (<=)


def test_fvg_filter_average_range_and_gap_size():
    # gap size 0.9; 0.9 * 1.5 = 1.35 > atr needs atr < 1.35
    assert fv(BULL, atr=1.3)[0] == 1
    assert fv(BULL, atr=1.4)[0] == 0
    # small bodies, big gap: bodies sum 0.3; 0.3 * 1.5 = 0.45 > atr / 1.5 needs atr < 0.675; the gap (2.3 * 1.5) would allow atr < 3.45
    tiny = [(10.0, 10.2, 9.9, 10.1), (11.9, 12.1, 10.1, 12.0), (13.0, 13.2, 12.5, 13.1)]
    assert fv(tiny, atr=0.6, gap=False)[0] == 1
    assert fv(tiny, atr=0.7, gap=False)[0] == 0


def test_fvg_needs_atr():
    assert fv(BULL, atr=float("nan"))[0] == 0


def test_fvg_deleted_when_closed_through_and_after_untouched_bars():
    tr, st, ev, ser, a = run()
    # the bullish gap of bar 19 [20.5 .. 22.3]: lows above 22.3 afterwards (never touched again)
    stale = run(extra=[(23.9, 24.2, 23.4, 24.0), (24.0, 24.6, 23.9, 24.5), (24.5, 25.0, 24.3, 24.9)], del_after=2)
    s = [r for r in events(stale[2], U.EV_FVG_STALE) if int(r[3]) == 19]
    assert len(s) == 1 and int(s[0][1]) == 22                  # lastTouched = 19 (its own bar); 22 - 19 = 3 > 2
    # a close below the far side (min 20.5) ends it at once
    ended = run(extra=[(23.9, 24.0, 20.0, 20.4)])
    e = [r for r in events(ended[2], U.EV_FVG_ENDED) if int(r[3]) == 19]
    assert len(e) == 1 and int(e[0][1]) == 21


def test_fvg_list_capped():
    tr, st, ev, ser, a = run(max_fvg=1)
    assert st[9] > 0


# ------------------------------------------------------------------------------------------ overlap, creation-bar rule, entry, stop, target
def test_overlap_on_fvg_creation_bar_entry_next_bar_close_levels():
    tr, st, ev, ser, a = run(extra=[(23.9, 24.1, 23.5, 24.0)])
    assert len(tr["side"]) == 1
    assert tr["side"][0] == 1 and tr["i_sig"][0] == 19 and tr["i_entry"][0] == 20
    assert tr["fvg_start"][0] == 19 and tr["ob_break"][0] == 18 and tr["ob_created"][0] == 11
    assert tr["entry"][0] == a[20, 3] == 23.9                                  # close of the bar after the overlap bar
    ll = a[16:21, 2].min()                                                      # lowest low of the last 5 bars, entry bar included
    stop = ll - ser["atr_l"][20] * 4.75
    assert tr["stop"][0] == pytest.approx(stop)
    assert tr["target"][0] == pytest.approx(23.9 + (23.9 - stop) * 0.57)
    assert tr["i_exit"][0] == -1 and tr["reason"][0] == U.X_OPEN               # bar 21 touched neither level


def test_overlap_rule_needs_price_overlap_and_a_creation_bar():
    # zone price overlap is strict: a gap that only touches the zone edge does not count
    assert U.zones_overlap(21.5, 20.5, 22.3, 20.5)
    assert not U.zones_overlap(21.5, 20.5, 23.0, 21.5)
    assert not U.zones_overlap(21.5, 20.5, 20.5, 19.0)
    # the setup is taken at bar 19 (FVG created on that bar) and not at bar 18 (breaker created there, but the gap of bar 18 [19.0 .. 20.3] lies below the zone)
    tr, *_ = run()
    assert tr["i_sig"][0] == 19


def test_no_zone_used_before_known():
    rng = np.random.default_rng(7)
    n = 6000
    cl = 100 + np.cumsum(rng.normal(0, 1.0, n))
    op = np.r_[cl[0], cl[:-1]] + rng.normal(0, 0.2, n)
    hi = np.maximum(op, cl) + np.abs(rng.normal(0, 0.5, n))
    lo = np.minimum(op, cl) - np.abs(rng.normal(0, 0.5, n))
    tr, st, ev, ser = U.simulate(op, hi, lo, cl, swing=4, atr_len=5, atr_sl=10, sl_len=20)
    assert len(tr["side"]) > 15
    # each setup uses a breaker that was made after its order block, a gap that exists, and fires on the creation bar of the gap or of the breaker
    assert np.all(tr["ob_break"] > tr["ob_created"])
    assert np.all(tr["i_sig"] >= tr["ob_break"]) and np.all(tr["i_sig"] >= tr["fvg_start"])
    assert np.all((tr["fvg_start"] == tr["i_sig"]) | (tr["ob_break"] == tr["i_sig"]))
    assert np.all(tr["i_entry"] == tr["i_sig"] + 1)
    # one trade at a time: a new setup only on a bar after the previous exit bar; exits only from the bar after the entry
    done = tr["i_exit"] >= 0
    assert np.all(tr["i_exit"][done] > tr["i_entry"][done])
    ix = tr["i_exit"][:-1]
    assert np.all(tr["i_sig"][1:] > ix)
    # levels: stop beyond the 20-bar extreme, target = 0.57 x distance
    for k in range(len(tr["side"])):
        s, e, stp, tg = tr["side"][k], tr["entry"][k], tr["stop"][k], tr["target"][k]
        assert (e - stp) * s > 0 and (tg - e) * s > 0
        assert abs(tg - e) == pytest.approx(0.57 * abs(e - stp))


# ------------------------------------------------------------------------------------------ exit order
def test_exit_order_target_first_but_stop_wins_both_touched():
    L, S, T = 1, 90.0, 110.0
    assert U.bar_exit(100.0, 112.0, 99.0, L, S, T) == (U.X_TARGET, T)
    assert U.bar_exit(100.0, 99.5, 89.0, L, S, T) == (U.X_STOP, S)
    assert U.bar_exit(100.0, 112.0, 89.0, L, S, T) == (U.X_STOP, S)                   # both touched: stop wins
    assert U.bar_exit(100.0, 105.0, 95.0, L, S, T)[0] == 0
    Ss, Ts = 110.0, 90.0
    assert U.bar_exit(100.0, 99.0, 88.0, -1, Ss, Ts) == (U.X_TARGET, Ts)
    assert U.bar_exit(100.0, 111.0, 95.0, -1, Ss, Ts) == (U.X_STOP, Ss)
    assert U.bar_exit(100.0, 111.0, 88.0, -1, Ss, Ts) == (U.X_STOP, Ss)


def test_exit_gap_fills_at_open_and_equality_touches():
    assert U.bar_exit(85.0, 92.0, 84.0, 1, 90.0, 110.0) == (U.X_GAP_STOP, 85.0)
    assert U.bar_exit(115.0, 118.0, 114.0, 1, 90.0, 110.0) == (U.X_GAP_TARGET, 115.0)
    assert U.bar_exit(115.0, 118.0, 114.0, -1, 120.0, 90.0)[0] == 0
    assert U.bar_exit(95.0, 99.0, 90.0, 1, 90.0, 110.0) == (U.X_STOP, 90.0)            # low equal to the stop is a touch
    assert U.bar_exit(95.0, 110.0, 96.0, 1, 90.0, 110.0) == (U.X_TARGET, 110.0)


def test_exits_start_the_bar_after_entry_and_one_trade_at_a_time_in_the_scenario():
    tr0, _, _, ser, a = run()
    stop = tr0["stop"][0]
    tgt = tr0["target"][0]
    # bar 21 reaches the target: exit there at the level; a later setup could only be searched from bar 22
    t1 = run(extra=[(23.9, tgt + 1.0, 23.5, tgt + 0.5)])[0]
    assert t1["i_exit"][0] == 21 and t1["exit"][0] == pytest.approx(tgt) and t1["reason"][0] == U.X_TARGET
    # bar 21 touches both: stop
    t2 = run(extra=[(23.9, tgt + 1.0, stop - 1.0, 24.0)])[0]
    assert t2["i_exit"][0] == 21 and t2["exit"][0] == pytest.approx(stop) and t2["reason"][0] == U.X_STOP
    # open beyond the stop: filled at the open
    t3 = run(extra=[(stop - 2.0, stop - 1.0, stop - 3.0, stop - 2.5)])[0]
    assert t3["reason"][0] == U.X_GAP_STOP and t3["exit"][0] == pytest.approx(stop - 2.0)


def test_unknown_stop_means_no_trade_and_is_counted():
    # sl window longer than the data: lowest(100) undefined at the entry bar -> the source would keep a trade with no levels open for ever; here it is skipped and counted
    tr, st, ev, ser, a = run(sl_len=100)
    assert len(tr["side"]) == 0 and st[12] == 1


# ------------------------------------------------------------------------------------------ costs and control helpers (used by the run script)
def test_cost_helpers():
    from research.p3_unicorn import costs as K
    side = np.array([1, -1])
    ie = np.array([0, 0])
    ix = np.array([1, 1])
    entry = np.array([100.0, 100.0])
    exitp = np.array([101.0, 99.0])
    stop = np.array([98.0, 102.0])
    sp = np.array([0.2, 0.3])
    r = K.price_trades(side, ie, ix, entry, exitp, stop, sp, comm=0.1, fin=np.zeros(2))
    assert r["risk"].tolist() == [2.0, 2.0]
    assert r["gross_r"].tolist() == [0.5, 0.5]
    assert r["net_r"][0] == pytest.approx((1.0 - 0.2 - 0.1) / 2.0)           # long pays the ask at the entry bar
    assert r["net_r"][1] == pytest.approx((1.0 - 0.3 - 0.1) / 2.0)           # short buys back at the ask of the exit bar (sp[ix] = sp[1])
    assert r["cost_r"][0] == pytest.approx(0.15) and r["cost_r"][1] == pytest.approx(0.2)


def test_random_control_same_counts_one_at_a_time():
    from research.p3_unicorn import control as CT
    rng = np.random.default_rng(3)
    n = 4000
    cl = 100 + np.cumsum(rng.normal(0, 0.3, n))
    op = np.r_[cl[0], cl[:-1]]
    hi = np.maximum(op, cl) + 0.2
    lo = np.minimum(op, cl) - 0.2
    ser = U.simulate(op, hi, lo, cl, swing=4, atr_len=5, atr_sl=10, sl_len=20)[3]
    cand = np.arange(30, n - 2)
    out = CT.draw(op, hi, lo, cl, ser["ll"], ser["hh"], ser["atr_l"], [(cand, 40, 25)], np.random.default_rng(11), np.zeros(n, bool), sl_off=4.75, rr=0.57)
    assert len(out["ie"]) == 40 and int((out["side"] > 0).sum()) == 25
    o = np.argsort(out["ie"])
    ie, ix = out["ie"][o], out["ix"][o]
    assert np.all(ix > ie) and np.all(ie[1:] > ix[:-1])                       # one at a time
    assert np.all(out["entry"] == cl[out["ie"]])


def test_plain_python_port_gives_the_same_trades():
    from research.p3_unicorn import verify_independent as VI
    rng = np.random.default_rng(5)
    n = 12000
    cl = 100 + np.cumsum(rng.normal(0, 1.0, n))
    op = np.r_[cl[0], cl[:-1]] + rng.normal(0, 0.3, n)
    hi = np.maximum(op, cl) + np.abs(rng.normal(0, 0.6, n))
    lo = np.minimum(op, cl) - np.abs(rng.normal(0, 0.6, n))
    for kw in (dict(swing=4, atr_len=5, atr_sl=10, sl_len=20), dict(swing=3, atr_len=4, atr_sl=8, sl_len=12, max_fvg=3, use_ob=3, max_ob=5, del_after=10)):
        tr = U.simulate(op, hi, lo, cl, **kw)[0]
        pr = VI.run(op, hi, lo, cl, **kw)
        assert len(tr["side"]) == len(pr) > 10
        for k, p in enumerate(pr):
            assert (tr["side"][k], tr["i_entry"][k]) == (p["dir"], p["ie"])
            assert tr["stop"][k] == pytest.approx(p["sl"]) and tr["target"][k] == pytest.approx(p["tp"])
            if p["exit"] is None:
                assert tr["i_exit"][k] == -1
            else:
                assert tr["i_exit"][k] == p["ix"] and tr["exit"][k] == pytest.approx(p["exit"])
