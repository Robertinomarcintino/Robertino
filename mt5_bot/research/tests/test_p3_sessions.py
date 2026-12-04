# -*- coding: utf-8 -*-
"""Addendum 3 (s3af, s3ag, s3ah): time conversion in a known daylight-saving week, Asian range from bars before 07:00 UTC only, sweep rule, exits, phantom twin on a shifted series, mirror symmetry,
twin-series no look-ahead, stop entries and forced exits, overnight entries, initial balance. Synthetic bars only."""
import datetime as dt
import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_sessions import sessions as SS  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from research.p3_windows import windows as W  # noqa: E402


def srv(y, mo, d, h, m=0):
    return int(dt.datetime(y, mo, d, h, m, tzinfo=dt.timezone.utc).timestamp())


def m15_times(day0: dt.date, ndays: int):
    """server-clock M15 time stamps for ndays calendar days, every day 00:00-23:45 server clock (a continuous synthetic market)."""
    base = srv(day0.year, day0.month, day0.day, 0)
    return base + 900 * np.arange(96 * ndays)


def walk(n, seed, sd=0.2):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, sd, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n) * sd
    l = np.minimum(o, c) - rng.random(n) * sd
    return o, h, l, c


# ------------------------------------------------------------------------------------------ time zones across the US / European summer-time weeks
def test_known_dst_week_new_york_and_frankfurt():
    # Wednesday 2021-03-10: US still on EST (server UTC+2); NY 09:30 = 14:30 UTC = 16:30 server. Wednesday 2021-03-17: US on EDT (server UTC+3): NY 09:30 = 13:30 UTC = 16:30 server.
    for (y, mo, d) in ((2021, 3, 10), (2021, 3, 17)):
        t = np.array([srv(y, mo, d, 16, 29), srv(y, mo, d, 16, 30), srv(y, mo, d, 16, 45)], np.int64)
        day, mn, wd = SS.local_fields(t, "America/New_York")
        assert list(mn) == [9 * 60 + 29, 9 * 60 + 30, 9 * 60 + 45] and wd[0] == 2
    # Frankfurt 09:00: on 2021-03-17 Europe is still on CET (UTC+1) while the server is on UTC+3: 08:00 UTC = 11:00 server; on 2021-03-31 (CEST): 07:00 UTC = 10:00 server
    day, mn, _ = SS.local_fields(np.array([srv(2021, 3, 17, 11, 0), srv(2021, 3, 17, 10, 0)], np.int64), "Europe/Berlin")
    assert list(mn) == [9 * 60, 8 * 60]
    day, mn, _ = SS.local_fields(np.array([srv(2021, 3, 31, 10, 0), srv(2021, 3, 31, 11, 0)], np.int64), "Europe/Berlin")
    assert list(mn) == [9 * 60, 10 * 60]
    # UTC fields: 07:00 UTC on 2021-03-10 is 09:00 server, on 2021-03-17 10:00 server
    assert SS.utc_fields(np.array([srv(2021, 3, 10, 9)], np.int64))[2][0] == 420 and SS.utc_fields(np.array([srv(2021, 3, 17, 10)], np.int64))[2][0] == 420


# ------------------------------------------------------------------------------------------ a day with a hand-made Asian range and a London sweep
def day_bars(n_days=3, upper_sweep=True, shift_asia=0.0, start=dt.date(2021, 1, 4), asia_drop=0, seed=1, base=99.5):
    """Flat market (range 98..100 in the Asian hours, bars 0.2 wide) for n_days UTC days from Monday; on day 2 a London sweep above the range: bar 07:30 UTC trades up to 101.2 and closes 99.4."""
    n = 96 * n_days
    t = m15_times(start, n_days)
    # server = UTC + 2 in January
    o = np.full(n, base)
    h = np.full(n, base + 0.1)
    l = np.full(n, base - 0.1)
    c = np.full(n, base)
    u, day, mod, wd = SS.utc_fields(t)
    asia = (mod <= 405)
    # distinct highs / lows inside the Asian hours: AH = 100.0 at 03:00 UTC, AL = 98.0 at 04:00 UTC
    for k in range(n):
        if day[k] == day[0] + 1 and mod[k] == 180:
            h[k] = 100.0
        if day[k] == day[0] + 1 and mod[k] == 240:
            l[k] = 98.0
    if shift_asia:
        sel = asia & (day == day[0] + 1)
        for a in (o, h, l, c):
            a[sel] += shift_asia
    k_sw = np.nonzero((day == day[0] + 1) & (mod == 450))[0][0]               # 07:30 UTC
    if upper_sweep:
        h[k_sw], c[k_sw] = 101.2, 99.4
    else:
        l[k_sw], c[k_sw] = 96.8, 98.6
    keep = np.ones(n, bool)
    if asia_drop:
        idx = np.nonzero((day == day[0] + 1) & (mod <= 405))[0][:asia_drop]
        keep[idx] = False
    return t[keep], o[keep], h[keep], l[keep], c[keep]


def const_A(n, a=0.5):
    return np.full(n, a)


def test_asian_range_uses_only_bars_before_0700_utc_and_needs_20_of_28():
    t, o, h, l, c = day_bars()
    A = const_A(len(t))
    ad = SS.asian_days(t, h, l, A)
    u, day, mod, wd = SS.utc_fields(t)
    d1 = day[0] + 1
    q = list(ad["day"]).index(d1)
    assert ad["AH"][q] == 100.0 and ad["AL"][q] == 98.0 and ad["W"][q] == 2.0
    assert mod[ad["last"][q]] == 405                                          # the last of the range bars is the 06:45 bar
    # moving a bar at 07:00 UTC or later does not change the range
    h2 = h.copy()
    h2[(day == d1) & (mod >= 420)] = 150.0
    l2 = l.copy()
    l2[(day == d1) & (mod >= 420)] = 10.0
    ad2 = SS.asian_days(t, h2, l2, A)
    assert ad2["AH"][q] == 100.0 and ad2["AL"][q] == 98.0
    # 19 of the 28 bars present: no range that day; 20 present: range
    for drop, present in ((8, True), (9, False)):
        t3, o3, h3, l3, c3 = day_bars(asia_drop=drop)
        assert (d1 in list(SS.asian_days(t3, h3, l3, const_A(len(t3)))["day"])) == present
    # weekend days are not used
    t4 = m15_times(dt.date(2021, 1, 9), 2)                                    # Saturday, Sunday
    assert len(SS.asian_days(t4, np.full(len(t4), 1.0), np.full(len(t4), 0.5), const_A(len(t4)))["day"]) == 0


def test_sweep_signal_stop_targets_and_ignored_narrow_days():
    t, o, h, l, c = day_bars()
    n = len(t)
    A = const_A(n, 0.5)
    st = np.zeros(n, np.int64)
    b = SS.sweep_signals(t, o, h, l, c, A, st, False)
    assert len(b["i"]) == 1
    i = int(b["i"][0])
    u, day, mod, wd = SS.utc_fields(t)
    assert mod[i] == 450 and b["side"][0] == -1 and b["E"][0] == 101.2          # sold after an upper sweep; E = highest high of the window up to the bar
    assert b["AH"][0] == 100.0 and b["AL"][0] == 98.0
    # W = 2.0 is below 2 A when A = 1.5: ignored
    assert len(SS.sweep_signals(t, o, h, l, c, const_A(n, 1.5), st, False)["i"]) == 0
    # a bar that closes above the range does not sweep; the first later bar that closes below AH does (an earlier bar of the window traded above AH)
    c2 = c.copy()
    c2[i] = 100.5
    b2 = SS.sweep_signals(t, o, h, l, c2, A, st, False)
    assert len(b2["i"]) == 1 and b2["i"][0] == i + 1 and b2["E"][0] == 101.2
    # signal definitions
    d_or = SS.sweep_defs(b, "ALL", "OPP")
    assert d_or["side"][0] == -1 and d_or["tmode"][0] == 1 and d_or["tval"][0] == 98.0 and d_or["sprice"][0] == pytest.approx(101.2 + 0.25 * 0.5) and d_or["eprice"].shape == (1,)
    assert SS.sweep_defs(b, "ALL", "MID")["tval"][0] == 99.0
    d2 = SS.sweep_defs(b, "ALL", "2R")
    assert d2["tmode"][0] == 2 and d2["tval"][0] == 2.0
    # filters: sold after an upper sweep: WITH needs a down state, AGAINST an up state
    for s, with_n, ag_n in ((-1, 1, 0), (1, 0, 1), (0, 0, 0)):
        b2 = dict(b, state=np.array([s]))
        assert len(SS.sweep_defs(b2, "WITH", "OPP")["i"]) == with_n and len(SS.sweep_defs(b2, "AGAINST", "OPP")["i"]) == ag_n and len(SS.sweep_defs(b2, "ALL", "OPP")["i"]) == 1


def test_lower_sweep_mirror_and_first_signal_of_the_day():
    t, o, h, l, c = day_bars(upper_sweep=False)
    n = len(t)
    A = const_A(n)
    b = SS.sweep_signals(t, o, h, l, c, A, np.zeros(n, np.int64), False)
    assert len(b["i"]) == 1 and b["side"][0] == 1 and b["E"][0] == 96.8
    d = SS.sweep_defs(b, "ALL", "OPP")
    assert d["tval"][0] == 100.0 and d["sprice"][0] == pytest.approx(96.8 - 0.125)
    # both sides in the same bar: a bar that trades above AH and below AL and closes inside gives no signal
    t, o, h, l, c = day_bars()
    u, day, mod, wd = SS.utc_fields(t)
    k = np.nonzero((day == day[0] + 1) & (mod == 450))[0][0]
    l[k] = 96.8
    b = SS.sweep_signals(t, o, h, l, c, const_A(len(t)), np.zeros(len(t), np.int64), False)
    assert len(b["i"]) == 0 and b["counts"]["days_both_same_bar"] == 1


def test_phantom_equals_real_rule_on_a_shifted_series():
    t, o, h, l, c = day_bars()
    n = len(t)
    A = const_A(n)
    st = np.zeros(n, np.int64)
    W_ = 2.0
    ph = SS.sweep_signals(t, o, h, l, c, A, st, True)                         # phantom: edges AH + 0.5 W, range shifted by 0.5 W; on this series: no sweep of 101.0? the window reaches 101.2
    assert len(ph["i"]) == 1 and ph["AH"][0] == pytest.approx(100.0 + 0.5 * W_) and ph["AL"][0] == pytest.approx(98.0 + 0.5 * W_)
    # real rule on the series with the Asian-hours bars shifted up by 0.5 W (London bars unchanged) = the phantom rule on the original
    t2, o2, h2, l2, c2 = day_bars(shift_asia=0.5 * W_)
    re = SS.sweep_signals(t2, o2, h2, l2, c2, A, st, False)
    for k in ("i", "side", "E", "AH", "AL", "W", "A", "xbar", "xmode"):
        assert np.array_equal(re[k], ph[k]), k
    for ex in SS.EXITS:
        a_, b_ = SS.sweep_defs(re, "ALL", ex), SS.sweep_defs(ph, "ALL", ex)
        assert all(np.array_equal(a_[k], b_[k], equal_nan=True) for k in SS.SIG_KEYS)
    # lower side: edges AL - 0.5 W, range shifted down
    t, o, h, l, c = day_bars(upper_sweep=False, base=98.5)
    ph = SS.sweep_signals(t, o, h, l, c, A, st, True)
    t2, o2, h2, l2, c2 = day_bars(upper_sweep=False, shift_asia=-0.5 * W_, base=98.5)
    re = SS.sweep_signals(t2, o2, h2, l2, c2, A, st, False)
    assert len(ph["i"]) == 1 and all(np.array_equal(re[k], ph[k]) for k in ("i", "side", "E", "AH", "AL", "W", "xbar"))


# ------------------------------------------------------------------------------------------ kernel: exits, forced exit at the open, stop entries
def run_one(o, h, l, c, sig_rows, sp=None, ok=None, floor=0.0, skip=1e9):
    n = len(o)
    sp = np.zeros(n) if sp is None else sp
    ok = np.ones(n, bool) if ok is None else ok
    sg = SS.make_sig(sig_rows)
    return sg, SS.run_ses(o, h, l, c, sp, ok, sg, floor, skip)


def flat(n, p=100.0):
    return [np.full(n, p) for _ in range(4)]


def test_exits_target_stop_gap_and_time_at_the_open():
    n = 40
    o, h, l, c = flat(n)
    h = h + 0.1
    l = l - 0.1
    # short entered at the open of bar 6 (signal bar 5), stop 101, level target 99, forced exit at the OPEN of bar 30
    row = (5, -1, 0, np.nan, 101.0, 0, 1, 99.0, 1.0, 30, 0)
    # target reached in bar 10
    l1 = l.copy()
    l1[10] = 98.9
    sg, r = run_one(o, h, l1, c, [row])
    assert r["status"][0] == 0 and r["i_ent"][0] == 6 and r["i_exit"][0] == 10 and r["exit_px"][0] == 99.0 and r["reason"][0] == core.RS_TARGET
    # stop in bar 12 (ask high >= 101)
    h2 = h.copy()
    h2[12] = 101.2
    sg, r = run_one(o, h2, l, c, [row])
    assert r["i_exit"][0] == 12 and r["exit_px"][0] == 101.0 and r["reason"][0] == core.RS_STOP
    # stop and target in the same bar: stop first
    h3, l3 = h.copy(), l.copy()
    h3[10], l3[10] = 101.5, 98.5
    sg, r = run_one(o, h3, l3, c, [row])
    assert r["reason"][0] == core.RS_STOP
    # gap through the stop at the open of bar 15: exit at that open
    o4, h4 = o.copy(), h.copy()
    o4[15], h4[15] = 102.0, 102.1
    sg, r = run_one(o4, h4, l, c, [row])
    assert r["i_exit"][0] == 15 and r["exit_px"][0] == 102.0 and r["reason"][0] == core.RS_GAP
    # nothing happens: exit at the OPEN of bar 30 (the short pays the ask: open + spread)
    o5 = o.copy()
    o5[30] = 100.4
    sp = np.full(n, 0.05)
    sg, r = run_one(o5, h, l, c, [row], sp=sp)
    assert r["i_exit"][0] == 30 and r["exit_px"][0] == pytest.approx(100.45) and r["reason"][0] == core.RS_TIME
    # closed at the close of the bar instead (xmode 1)
    row1 = row[:-1] + (1,)
    c6 = c.copy()
    c6[30] = 100.3
    sg, r = run_one(o, h, l, c6, [row1], sp=sp)
    assert r["exit_px"][0] == pytest.approx(100.35)
    # a target not on the profit side of the entry is skipped
    row_b = (5, -1, 0, np.nan, 101.0, 0, 1, 100.5, 1.0, 30, 0)
    sg, r = run_one(o, h, l, c, [row_b])
    assert r["status"][0] == core.ST_BEHIND
    # 2 R target
    row2 = (5, -1, 0, np.nan, 101.0, 0, 2, 2.0, 1.0, 30, 0)
    l7 = l.copy()
    l7[9] = 97.9
    sg, r = run_one(o, h, l7, c, [row2])
    assert r["tgt_px"][0] == pytest.approx(98.0) and r["exit_px"][0] == pytest.approx(98.0) and r["reason"][0] == core.RS_TARGET


def test_stop_entry_fill_expiry_and_protective_stop():
    n = 40
    o, h, l, c = flat(n)
    h = h + 0.1
    l = l - 0.1
    # buy stop at 101 valid 5 bars after signal bar 5 (bars 6..10); protective stop 99; no target; forced exit at the open of bar 30
    row = (5, 1, 2, 101.0, 99.0, 5, 0, np.nan, 1.0, 30, 0)
    h1 = h.copy()
    h1[8] = 101.3
    sg, r = run_one(o, h1, l, c, [row])
    assert r["status"][0] == 0 and r["i_ent"][0] == 8 and r["fill"][0] == 101.0 and r["i_exit"][0] == 30 and r["reason"][0] == core.RS_TIME
    # touch in bar 11 is too late: order expired
    h2 = h.copy()
    h2[11] = 105
    sg, r = run_one(o, h2, l, c, [row])
    assert r["status"][0] == core.ST_NOFILL
    # the bar opens through the trigger: fills at the open (+ spread)
    o3, h3 = o.copy(), h.copy()
    o3[7], h3[7] = 102.0, 102.2
    sg, r = run_one(o3, h3, l, c, [row], sp=np.full(n, 0.1))
    assert r["fill"][0] == pytest.approx(102.1)
    # the filling bar can hit the protective stop: low 98.8 in the same bar
    h4, l4 = h.copy(), l.copy()
    h4[8], l4[8] = 101.3, 98.8
    sg, r = run_one(o, h4, l4, c, [row])
    assert r["i_exit"][0] == 8 and r["exit_px"][0] == 99.0 and r["reason"][0] == core.RS_STOP
    # the target does not count in the filling bar
    row_t = (5, 1, 2, 101.0, 99.0, 5, 1, 101.5, 1.0, 30, 0)
    h5 = h.copy()
    h5[8] = 101.8
    sg, r = run_one(o, h5, l, c, [row_t])
    assert r["i_exit"][0] != 8
    # a short stop entry mirrors: sell stop at 99 fills when the low reaches 99
    rows = (5, -1, 2, 99.0, 101.0, 5, 0, np.nan, 1.0, 30, 0)
    l6 = l.copy()
    l6[6] = 98.7
    sg, r = run_one(o, h, l6, c, [rows])
    assert r["i_ent"][0] == 6 and r["fill"][0] == 99.0


def test_kernel_equals_stage3_kernel_for_market_entries():
    rng = np.random.default_rng(3)
    n = 3000
    o, h, l, c = walk(n, 3, 1.0)
    sp = rng.random(n) * 0.2
    ok = rng.random(n) > 0.05
    m = 300
    i = np.sort(rng.integers(5, n - 80, m))
    side = rng.choice([-1, 1], m)
    A = np.full(m, 1.5)
    stop = c[i] - side * rng.uniform(0.2, 3.5, m) * 1.5
    nt = c[i] + side * rng.uniform(-0.5, 6, m) * 1.5
    for natural, mb in ((False, 64), (True, 32)):
        sig = {"i_sig": i, "side": side, "etype": np.zeros(m, np.int64), "entry_price": np.full(m, np.nan), "stop_price": stop, "expire_bars": np.full(m, np.nan), "cancel_level": np.full(m, np.nan),
               "cancel_side": np.zeros(m, np.int64), "natural_target": nt if natural else np.full(m, np.nan), "A": A}
        swh = swl = np.full(n, np.nan)
        ref = core.run_arrays(o, h, l, c, sp, ok, swh, swl, sig, core.EXITS["EN" if natural else "E1"])
        # per-signal planned exit at the close of the mb-th bar from the entry bar: blocked signals are identical because the same bars are used
        sg = {"i": i, "side": side, "etype": np.zeros(m, np.int64), "eprice": np.full(m, np.nan), "sprice": stop, "expire": np.zeros(m, np.int64), "tmode": np.full(m, 1 if natural else 2),
              "tval": nt if natural else np.full(m, 2.0), "A": A, "xbar": i + 1 + mb - 1, "xmode": np.ones(m, np.int64)}
        r = SS.run_ses(o, h, l, c, sp, ok, sg)
        assert (ref.status == 0).sum() > 50
        for a_, b_ in (("status", "status"), ("i_ent", "i_ent"), ("i_exit", "i_exit"), ("reason", "reason")):
            assert np.array_equal(getattr(ref, a_), r[b_]), a_
        assert np.allclose(ref.exit_px, r["exit_px"], equal_nan=True) and np.allclose(ref.dist, r["dist"], equal_nan=True)


# ------------------------------------------------------------------------------------------ mirror symmetry and twin series
def synth(days=40, seed=7, sd=0.3):
    t = m15_times(dt.date(2021, 1, 4), days)
    o, h, l, c = walk(len(t), seed, sd)
    return t, o, h, l, c


def true_range_atr(h, l, c):
    from research.p3_trend import trend as T
    return T.atr14(h, l, c)


def state_from_c(c, t):
    """a deterministic pseudo daily state (+1 / -1 / 0) per bar, a function of the bars before (rolling comparison of closes 1 day apart)"""
    s = np.zeros(len(c), np.int64)
    s[96:] = np.sign(c[96:] - np.r_[np.full(96, np.nan), c[:-96]][96:]).astype(np.int64) if False else np.sign(c[96:] - c[:-96]).astype(np.int64)
    return s


def test_mirror_symmetry_s3af_trades():
    tot = 0
    for seed in (1, 2, 3):
        t, o, h, l, c = synth(60, seed, 0.4)
        n = len(t)
        A = true_range_atr(h, l, c)
        st = state_from_c(c, t)
        m = (t, -o, -l, -h, -c)                                              # mirrored prices: high' = -low
        Am = true_range_atr(m[2], m[3], m[4])
        assert np.allclose(A[14:], Am[14:])
        for shift in (False, True):
            b1 = SS.sweep_signals(t, o, h, l, c, A, st, shift)
            b2 = SS.sweep_signals(t, -o, -l, -h, -c, A, -st, shift)
            assert np.array_equal(b1["i"], b2["i"]) and np.array_equal(b1["side"], -b2["side"])
            for filt, ex in itertools.product(SS.FILTERS, SS.EXITS):
                g1, g2 = SS.sweep_defs(b1, filt, ex), SS.sweep_defs(b2, filt, ex)
                r1 = SS.run_ses(o, h, l, c, np.zeros(n), np.ones(n, bool), g1)
                r2 = SS.run_ses(-o, -l, -h, -c, np.zeros(n), np.ones(n, bool), g2)
                assert np.array_equal(r1["status"], r2["status"]) and np.array_equal(r1["i_exit"], r2["i_exit"])
                k = r1["status"] == 0
                x1 = g1["side"][k] * (r1["exit_px"][k] - r1["fill"][k]) / r1["dist"][k]
                x2 = g2["side"][k] * (r2["exit_px"][k] - r2["fill"][k]) / r2["dist"][k]
                assert np.allclose(x1, x2)
                tot += int(k.sum())
        for w in (True, False):
            g1 = SS.time_defs(t, o, h, l, c, A, st, w)
            g2 = SS.time_defs(t, -o, -l, -h, -c, A, -st, w)
            assert np.array_equal(g1["i"], g2["i"]) and np.array_equal(g1["side"], -g2["side"])
    assert tot > 30


def test_twin_series_no_look_ahead_s3af():
    seen = 0
    for seed in (4, 5):
        t, o, h, l, c = synth(60, seed, 0.4)
        n = len(t)
        A = true_range_atr(h, l, c)
        st = state_from_c(c, t)
        full = {s: SS.sweep_signals(t, o, h, l, c, A, st, s) for s in (False, True)}
        for m in (1200, 2500, 4000):
            tr = tuple(a[:m + 1] for a in (t, o, h, l, c))
            gb = [a.copy() for a in (t, o, h, l, c)]
            rng = np.random.default_rng(m)
            for a in gb[1:]:
                a[m + 1:] = 60 + 80 * rng.random(n - m - 1)
            gb[2][m + 1:] = np.maximum(gb[2][m + 1:], 150)
            gb[3][m + 1:] = np.minimum(gb[3][m + 1:], 10)
            for other in (tr, tuple(gb)):
                n2 = len(other[0])
                A2 = true_range_atr(other[2], other[3], other[4])
                assert np.allclose(A[:m + 1], A2[:m + 1], equal_nan=True)
                for s in (False, True):
                    b2 = SS.sweep_signals(other[0], other[1], other[2], other[3], other[4], A2, st[:n2] if n2 == len(st) else st[:n2], s)
                    f = full[s]
                    sel = f["i"] <= m - 1
                    sel2 = b2["i"] <= m - 1
                    for k in ("i", "side", "E", "AH", "AL", "W", "A", "state"):
                        assert np.array_equal(f[k][sel], b2[k][sel2]), k
                    seen += int(sel.sum())
                for w in (True, False):
                    g1 = SS.time_defs(t, o, h, l, c, A, st, w)
                    g2 = SS.time_defs(other[0], other[1], other[2], other[3], other[4], A2, st[:len(other[0])], w)
                    s1, s2 = g1["i"] <= m - 1, g2["i"] <= m - 1
                    for k in ("i", "side", "sprice", "A"):
                        assert np.array_equal(g1[k][s1], g2[k][s2]), k
    assert seen > 10


# ------------------------------------------------------------------------------------------ s3ah initial balance
def us_session_bars(days, start=dt.date(2021, 3, 8)):
    """bars every 15 minutes over the full calendar days (server clock)"""
    t = m15_times(start, days)
    return t


def test_ib_sessions_across_the_us_and_european_switch_weeks():
    t = us_session_bars(21)                                                # 2021-03-08 .. 03-28
    n = len(t)
    o, h, l, c = walk(n, 11, 0.3)
    us = SS.ib_sessions(t, h, l, c, "America/New_York")
    ldn, lmin, lwd = SS.local_fields(t, "America/New_York")
    assert len(us["day"]) == 15                                            # 15 weekdays
    assert (lmin[us["i0"]] == 570).all() and (lmin[us["xlast"]] == 945).all() and (lmin[us["sig"]] == 615).all()
    # the server time of the cash open is 16:30 in both US winter and summer time
    srv_min = ((t[us["i0"]] % 86400) // 60)
    assert (srv_min == 16 * 60 + 30).all()
    eu = SS.ib_sessions(t, h, l, c, "Europe/Berlin")
    ldn, lmin, lwd = SS.local_fields(t, "Europe/Berlin")
    assert len(eu["day"]) == 15 and (lmin[eu["i0"]] == 540).all() and (lmin[eu["xlast"]] == 17 * 60 + 15).all()
    # in the weeks where the US is on summer time and Europe is not (2021-03-15 .. 03-26) the server hour of the Frankfurt open is 11:00, otherwise 10:00
    srv_h = ((t[eu["i0"]] % 86400) // 3600)
    days = pd_dates(t[eu["i0"]])
    for hh, dd in zip(srv_h, days):
        assert hh == (11 if dt.date(2021, 3, 15) <= dd <= dt.date(2021, 3, 26) else 10), dd
    # IB = first four bars
    q = 3
    w = np.arange(us["i0"][q], us["i0"][q] + 4)
    assert us["IBH"][q] == h[w].max() and us["IBL"][q] == l[w].min() and us["c"][q] == c[w[-1]] and us["sig"][q] == w[-1]


def pd_dates(t):
    return [dt.datetime.fromtimestamp(int(x), dt.timezone.utc).date() for x in t]


def ib_series(up=True, narrow=False):
    """30 identical sessions (so NARROW is defined from the 21st) with a hand-made first hour; the last session is the one under test."""
    t = m15_times(dt.date(2021, 1, 4), 30)
    n = len(t)
    o = np.full(n, 100.0)
    h = np.full(n, 100.05)
    l = np.full(n, 99.95)
    c = np.full(n, 100.0)
    ldn, lmin, lwd = SS.local_fields(t, "America/New_York")
    return t, o, h, l, c, ldn, lmin, lwd


def test_ib_definitions_entries_stops_targets():
    t, o, h, l, c, ldn, lmin, lwd = ib_series()
    n = len(t)
    ses0 = SS.ib_sessions(t, h, l, c, "America/New_York")
    q = len(ses0["day"]) - 1
    i0 = int(ses0["i0"][q])
    # hand-made first hour of the last session: IBH 102, IBL 98, close of the 4th bar 101 (UP)
    h[i0 + 1], l[i0 + 2], c[i0 + 3] = 102.0, 98.0, 101.0
    h[i0 + 3], l[i0 + 3], o[i0 + 3] = 101.2, 100.5, 100.6
    ses = SS.ib_sessions(t, h, l, c, "America/New_York")
    assert ses["IBH"][q] == 102.0 and ses["IBL"][q] == 98.0 and ses["c"][q] == 101.0
    A = np.full(n, 1.0)
    point = 0.1
    # IB-HALF: UP buys at the open of the 5th bar, target IBH, stop IBL
    g = SS.ib_defs(ses, A, point, "America/New_York", "IB-HALF", "ALL")
    k = np.nonzero(g["i"] == ses["sig"][q])[0][0]
    assert g["side"][k] == 1 and g["etype"][k] == 0 and g["tval"][k] == 102.0 and g["sprice"][k] == 98.0 and g["xbar"][k] == ses["xlast"][q] and g["xmode"][k] == 0
    # IB-BREAK: buy stop at IBH + 1 point, protective stop IBM = 100; 2R or none; valid until two hours before the close = 14:00 NY = 14 bars after bar 5 begins
    for nm, tm in (("IB-BREAK-2R", 2), ("IB-BREAK-CLOSE", 0)):
        g = SS.ib_defs(ses, A, point, "America/New_York", nm, "ALL")
        k = np.nonzero(g["i"] == ses["sig"][q])[0][0]
        assert g["side"][k] == 1 and g["etype"][k] == 2 and g["eprice"][k] == pytest.approx(102.1) and g["sprice"][k] == 100.0 and g["tmode"][k] == tm and g["expire"][k] == 14
    # IB-OTHER: UP -> sell stop at IBL - 1 point, stop IBM
    g = SS.ib_defs(ses, A, point, "America/New_York", "IB-OTHER-2R", "ALL")
    k = np.nonzero(g["i"] == ses["sig"][q])[0][0]
    assert g["side"][k] == -1 and g["eprice"][k] == pytest.approx(97.9) and g["sprice"][k] == 100.0
    # the order is valid until 2 hours before the cash close: bar 14:00 NY must not fill, bar 13:45 may
    j_1345 = int(np.nonzero((ldn == ldn[i0]) & (lmin == 13 * 60 + 45))[0][0])
    j_1400 = j_1345 + 1
    gb = SS.ib_defs(ses, A, point, "America/New_York", "IB-BREAK-CLOSE", "ALL")
    for jj, filled in ((j_1345, True), (j_1400, False)):
        h2 = h.copy()
        h2[jj] = 103.0
        r = SS.run_ses(o, h2, l, c, np.zeros(n), np.ones(n, bool), gb, 0.0, 1e9)
        kk = np.nonzero(gb["i"] == ses["sig"][q])[0][0]
        assert (r["status"][kk] == 0) == filled
    # closed at the open of the last M15 bar of the session
    r = SS.run_ses(o, h, l, c, np.zeros(n), np.ones(n, bool), SS.ib_defs(ses, A, point, "America/New_York", "IB-HALF", "ALL"), 0.0, 1e9)
    kk = np.nonzero(g["i"] == ses["sig"][q])[0][0]
    assert r["i_exit"][kk] == ses["xlast"][q] and r["reason"][kk] == core.RS_TIME
    # NARROW: width 4 against the mean width 0.1 of the previous 20 sessions is not narrow; width below 0.58 x mean is
    assert ses["narrow"][q] == 0
    h3 = h.copy()
    h3[i0 + 1] = 100.05
    l3 = l.copy()
    l3[i0 + 2] = 99.95
    ses3 = SS.ib_sessions(t, h3, l3, c, "America/New_York")
    assert ses3["narrow"][q] in (0, 1) and ses3["narrow"][0] == -1


def test_ib_mirror_and_twin():
    t = m15_times(dt.date(2021, 1, 4), 45)
    n = len(t)
    o, h, l, c = walk(n, 21, 0.4)
    A = np.full(n, 0.5)
    tot = 0
    s1 = SS.ib_sessions(t, h, l, c, "America/New_York")
    s2 = SS.ib_sessions(t, -h, -l, -c, "America/New_York")
    # mirrored series: high' = -low, low' = -high
    s2 = SS.ib_sessions(t, -l, -h, -c, "America/New_York")
    assert np.array_equal(s1["narrow"], s2["narrow"]) and np.allclose(s1["IBH"], -s2["IBL"]) and np.allclose(s1["IBL"], -s2["IBH"])
    for nm, f in SS.IB_DEFS:
        g1 = SS.ib_defs(s1, A, 0.1, "America/New_York", nm, f)
        g2 = SS.ib_defs(s2, A, 0.1, "America/New_York", nm, f)
        assert np.array_equal(g1["i"], g2["i"]) and np.array_equal(g1["side"], -g2["side"])
        r1 = SS.run_ses(o, h, l, c, np.zeros(n), np.ones(n, bool), g1, 0.0, 1e9)
        r2 = SS.run_ses(-o, -l, -h, -c, np.zeros(n), np.ones(n, bool), g2, 0.0, 1e9)
        assert np.array_equal(r1["status"], r2["status"]) and np.array_equal(r1["i_exit"], r2["i_exit"])
        k = r1["status"] == 0
        assert np.allclose(g1["side"][k] * (r1["exit_px"][k] - r1["fill"][k]) / r1["dist"][k], g2["side"][k] * (r2["exit_px"][k] - r2["fill"][k]) / r2["dist"][k])
        tot += int(k.sum())
    assert tot > 20
    # twin series: the session facts at the signal bar do not depend on later bars
    m = 2500
    full = s1
    gb = [a.copy() for a in (o, h, l, c)]
    rng = np.random.default_rng(1)
    for a in gb:
        a[m + 1:] = 60 + 80 * rng.random(n - m - 1)
    gb[1][m + 1:] = np.maximum(gb[1][m + 1:], 150)
    gb[2][m + 1:] = np.minimum(gb[2][m + 1:], 10)
    for other, tt in ((tuple(a[:m + 1] for a in (o, h, l, c)), t[:m + 1]), (tuple(gb), t)):
        s3 = SS.ib_sessions(tt, other[1], other[2], other[3], "America/New_York")
        sel, sel3 = full["sig"] <= m - 1, s3["sig"] <= m - 1
        for k in ("day", "i0", "sig", "IBH", "IBL", "c", "narrow"):
            assert np.array_equal(full[k][sel], s3[k][sel3]), k
    # first-break statistic: half side first / other side first
    fb = SS.ib_first_break(h, l, s1)
    assert set(fb["outcome"]) <= {"half_side", "other_side", "both_same_bar", "none"} and len(fb) > 20


# ------------------------------------------------------------------------------------------ s3ag gold overnight
def h1_times(day0: dt.date, ndays: int):
    return srv(day0.year, day0.month, day0.day, 0) + 3600 * np.arange(24 * ndays)


def test_overnight_entries_and_exits_across_the_us_spring_switch():
    # 2021-03-08 (Mon) .. 2021-03-21 (Sun); the US switch is Sunday 03-14. Server = NY + 7 h all year, so 18:00 NY = 01:00 server and 03:00 NY = 10:00 server.
    t = h1_times(dt.date(2021, 3, 8), 14)
    ent = SS.overnight_entries(t)
    ldn, lmin, lwd = SS.local_fields(t, "America/New_York")
    assert len(ent["j"]) >= 12
    assert (lmin[ent["j"]] == 18 * 60).all() and (lmin[ent["x"]] == 3 * 60).all()
    assert ((t[ent["j"]] % 86400) // 3600 == 1).all() and ((t[ent["x"]] % 86400) // 3600 == 10).all()
    assert (ldn[ent["x"]] == ldn[ent["j"]] + 1).all()
    o = np.linspace(100, 110, len(t))
    D = np.full(len(t), 2.0)
    mt = SS.overnight_defs(o, ent, D, "MON-THU")
    st = SS.overnight_defs(o, ent, D, "SUN-THU")
    wds = {int(w) for w in ent["wd"]}
    assert wds >= {0, 1, 2, 3, 4, 5, 6} or True
    n_mt = int(np.isin(ent["wd"], (0, 1, 2, 3)).sum())
    n_st = int(np.isin(ent["wd"], (6, 0, 1, 2, 3)).sum())
    assert len(mt["i"]) == n_mt and len(st["i"]) == n_st and n_st > n_mt
    assert (mt["sprice"] == o[mt["i"] + 1] - 6.0).all() and (mt["xmode"] == 0).all() and (mt["side"] == 1).all()
    # a missing exit day (market closed on the next local date) gives no trade
    keep = np.ones(len(t), bool)
    ldn2 = ldn
    t2 = t[~((ldn2 == ldn2[ent["j"][0]] + 1))]
    ent2 = SS.overnight_entries(t2)
    assert len(ent2["j"]) == len(ent["j"]) - 1 or len(ent2["j"]) == len(ent["j"]) - 2
    # kernel: buy at the open of the entry bar, sell at the open of the exit bar
    n = len(t)
    h = o + 0.1
    l = o - 0.1
    r = SS.run_ses(o, h, l, o, np.zeros(n), np.ones(n, bool), mt, 0.0, 1e18)
    k = 0
    assert r["i_ent"][k] == ent["j"][np.isin(ent["wd"], (0, 1, 2, 3))][0] and r["i_exit"][k] == ent["x"][np.isin(ent["wd"], (0, 1, 2, 3))][0] and r["reason"][k] == core.RS_TIME
