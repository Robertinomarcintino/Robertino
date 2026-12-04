# -*- coding: utf-8 -*-
"""Addendum 4 (s3am): session times from the clock rule on hand-made data with holes, candles, no look-ahead on twin series for every definition, mirror symmetry, stops and the session-end exit, and the part-3
choice using past trades only. Synthetic bars only."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_openclose import oc  # noqa: E402
from research.p3_sessions import sessions as SS  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

E_S, C_S = 10 * 3600, 20 * 3600          # session 10:00 .. last bar 20:00 (server clock)


def day_epoch(y, m, d):
    return int(dt.datetime(y, m, d, tzinfo=dt.timezone.utc).timestamp())


def make_times(start=(2021, 1, 4), ndays=60, drop=(), cut_mid=()):
    """weekdays only; bars E_S..C_S every 900 s; `drop`: (day index, bar index) removed; cut_mid: (day index, first bar, last bar) removed range (a hole)."""
    t = []
    d0 = day_epoch(*start)
    di = 0
    k = 0
    while k < ndays:
        base = d0 + di * 86400
        di += 1
        if ((base // 86400) + 3) % 7 >= 5:
            continue
        bars = list(range((C_S - E_S) // 900 + 1))
        for (dd, b) in drop:
            if dd == k and b in bars:
                bars.remove(b)
        for (dd, a, z) in cut_mid:
            if dd == k:
                bars = [b for b in bars if not (a <= b <= z)]
        t += [base + E_S + 900 * b for b in bars]
        k += 1
    return np.asarray(t, np.int64)


def walk(n, seed, sd=0.2):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, sd, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n) * sd
    l = np.minimum(o, c) - rng.random(n) * sd
    return o, h, l, c


def test_session_times_from_clock_rule_with_holes():
    # day 5: the first bar is missing (no session); day 8: half of the bars missing (< 80%) ; day 20: a hole of 60 minutes inside the session (does not change E)
    t = make_times(drop=[(5, 0)], cut_mid=[(8, 10, 30), (20, 12, 16), (21, 3, 5)])
    s = oc.session_times(t)
    tab = s["table"]
    assert int(tab["E"].iloc[0]) == E_S and int(tab["C"].iloc[0]) == C_S
    assert bool(tab["has_break"].iloc[0])
    S = s["s"]
    ud = np.unique(t // 86400)
    day_idx = np.searchsorted(ud, t[S] // 86400)
    assert len(S) == 60 and (day_idx == np.arange(60)).all()          # one slot per day, also the one whose first bar is missing
    ok = dict(zip(day_idx.tolist(), s["ok"].tolist()))
    used = dict(zip(day_idx.tolist(), s["used"].tolist()))
    assert not ok[5] and not used[5] and not used[6] and used[7]       # first bar missing: not used; the next day's previous session fails
    assert not ok[8] and not used[8] and not used[9] and used[10]      # 21 of 41 bars missing: not used; the day after has a failing previous session
    assert ok[20] and ok[21] and used[20] and used[21]                 # 5 and 3 of 41 bars missing: >= 80% present
    assert used[2] and used[30]


def test_instrument_without_daily_break_has_no_sessions():
    d0 = day_epoch(2021, 1, 4)
    t = d0 + 900 * np.arange(96 * 30)                         # continuous 24 h
    s = oc.session_times(t)
    assert not s["table"]["has_break"].any() and len(s["s"]) == 0


def test_candle_direction_and_shift():
    t = make_times(ndays=30)
    n = len(t)
    o = np.full(n, 100.0)
    c = o.copy()
    h = o + 1
    l = o - 1
    s = oc.session_times(t)
    S = s["s"]
    # day 2, first bar: close 101.5 -> range 3 (99..101.5? high 102 low 99): set explicitly
    q = S[2]
    o[q], c[q], h[q], l[q] = 100.0, 100.5, 101.0, 99.0                 # body 0.5 / range 2 = 25%: UP
    o[q + 1], c[q + 1], h[q + 1], l[q + 1] = 100.0, 100.1, 101.0, 99.0  # body 0.1 / range 2 = 5%: NEUTRAL
    o[q + 2], c[q + 2], h[q + 2], l[q + 2] = 100.0, 99.0, 100.2, 98.9
    op1 = oc.candle_open(t, o, h, l, c, S, 1, 0)
    assert op1["dir"][2] == 1
    op1s = oc.candle_open(t, o, h, l, c, S, 1, 1)
    assert op1s["dir"][2] == 0                                          # one bar away: the second bar, neutral
    op2 = oc.candle_open(t, o, h, l, c, S, 2, 0)                         # bars 1-2: open 100, close 100.1, range 2 (99..101): body 5%: neutral
    assert op2["dir"][2] == 0
    op3 = oc.candle_open(t, o, h, l, c, S, 3, 0)                         # open 100, close 99, hi 101, lo 98.9: body 1 / 2.1 -> DOWN
    assert op3["dir"][2] == -1 and np.isclose(op3["hi"][2], 101.0) and np.isclose(op3["lo"][2], 98.9)
    # closing candle of session 3 = the last k bars of session 2
    L2 = s["L"][2]
    o[L2], c[L2], h[L2], l[L2] = 100.0, 99.0, 100.1, 98.8
    cl = oc.candle_close(t, o, h, l, c, S, s["L"], s["prev"], 1, 0)
    assert cl["dir"][3] == -1 and cl["ok"][3]
    cls = oc.candle_close(t, o, h, l, c, S, s["L"], s["prev"], 1, 1)
    assert cls["dir"][3] == 0                                          # one bar before the last one: the plain bar (neutral by 0 body)


def _prep(seed=3, ndays=40, sd=0.3):
    t = make_times(ndays=ndays, drop=[(7, 4), (11, 9)], cut_mid=[(15, 20, 24)])
    o, h, l, c = walk(len(t), seed, sd)
    A = T.atr14(h, l, c)
    D = np.full(len(t), 6.0)
    return t, o, h, l, c, A, D


def _sigs(t, o, h, l, c, A, D, sess):
    return {d: oc.am_signals(t, o, h, l, c, A, D, sess, d) for d in oc.defs_am() + oc.defs_am(True)}


def test_signals_exist_and_entry_conventions():
    t, o, h, l, c, A, D = _prep()
    sess = oc.session_times(t)
    sg = _sigs(t, o, h, l, c, A, D, sess)
    assert sum(len(v["i"]) for v in sg.values()) > 0
    S, L = sess["s"], sess["L"]
    for d, v in sg.items():
        k = int(d[1][1:])
        for i, xb in zip(v["i"], v["xbar"]):
            q = np.nonzero((S <= i) & (L >= xb))[0][-1]
            ent = i + 1
            exp_ent = (S[q] + 1) if d[0].startswith("CL-F") else (S[q] + k)
            assert ent == exp_ent                                       # entry at the open of bar k + 1 (CL-F: bar 2)
            assert xb == (L[q] - 1 if d[0].endswith("-X1") else L[q])    # exit at the open of the last bar (X1: one earlier)
        assert (v["tmode"] == 0).all() and (v["xmode"] == 0).all()      # no target, exit at the open


def test_twin_series_no_look_ahead_every_definition():
    t, o, h, l, c, A, D = _prep(seed=5, ndays=50)
    sess = oc.session_times(t)
    base = _sigs(t, o, h, l, c, A, D, sess)
    rng = np.random.default_rng(1)
    for cut in rng.choice(np.arange(200, len(t) - 50), 12, replace=False):
        o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
        g = rng.normal(0, 5, len(t) - cut - 1)
        for a in (o2, h2, l2, c2):
            a[cut + 1:] = 100 + g
        h2[cut + 1:] += 3
        l2[cut + 1:] -= 3
        A2 = T.atr14(h2, l2, c2)
        tw = _sigs(t, o2, h2, l2, c2, A2, D, sess)
        for d, v in base.items():
            w = tw[d]
            m1 = v["i"] + 1 <= cut                               # signals whose entry bar is known at the cut (its open is the last real price)
            m2 = w["i"] + 1 <= cut
            assert np.array_equal(v["i"][m1], w["i"][m2]), d
            assert np.array_equal(v["side"][m1], w["side"][m2]), d
            assert np.allclose(v["sprice"][m1], w["sprice"][m2], equal_nan=True), d
            assert np.allclose(v["A"][m1], w["A"][m2]), d


def test_mirror_symmetry_signals_and_trades():
    t, o, h, l, c, A, D = _prep(seed=9, ndays=45, sd=0.35)
    sess = oc.session_times(t)
    M = 200.0
    o2, h2, l2, c2 = M - o, M - l, M - h, M - c
    A2 = T.atr14(h2, l2, c2)
    assert np.allclose(A, A2, equal_nan=True)
    ok = np.ones(len(t), bool)
    sp = np.zeros(len(t))
    for d in oc.defs_am() + oc.defs_am(True):
        v = oc.am_signals(t, o, h, l, c, A, D, sess, d)
        w = oc.am_signals(t, o2, h2, l2, c2, A2, D, sess, d)
        assert np.array_equal(v["i"], w["i"]), d
        assert np.array_equal(v["side"], -w["side"]), d
        assert np.allclose(M - v["sprice"], w["sprice"], equal_nan=True), d
        if not len(v["i"]):
            continue
        r1 = SS.run_ses(o, h, l, c, sp, ok, v)
        r2 = SS.run_ses(o2, h2, l2, c2, sp, ok, w)
        assert np.array_equal(r1["status"], r2["status"]), d
        m = r1["status"] == 0
        g1 = v["side"][m] * (r1["exit_px"][m] - r1["fill"][m]) / r1["dist"][m]
        g2 = w["side"][m] * (r2["exit_px"][m] - r2["fill"][m]) / r2["dist"][m]
        assert np.allclose(g1, g2), d


def _one_session_series(path):
    """Three identical sessions of 41 bars; the third has the scripted path. Returns t, o, h, l, c, sess."""
    t = make_times(ndays=30)
    n = len(t)
    o = np.full(n, 100.0)
    h = o + 0.1
    l = o - 0.1
    c = o.copy()
    s = oc.session_times(t)
    q = s["s"][25]
    # opening candle (k=1): UP, far end (low) 99.7; previous sessions give direction by their candles
    for qq in s["s"][23:25]:
        o[qq], c[qq], h[qq], l[qq] = 100.0, 100.3, 100.4, 99.9
    o[q], c[q], h[q], l[q] = 100.0, 100.5, 100.6, 99.7
    path(o, h, l, c, q, s["L"][25])
    return t, o, h, l, c, s


def last(v):
    return {k: x[-1:] for k, x in v.items()}


def test_stop_so_stop_sd_gap_and_session_end_exit():
    A = np.full(41 * 30, 0.5)
    D = np.full(41 * 30, 2.0)
    sp = np.zeros(41 * 30)
    ok = np.ones(41 * 30, bool)
    d_so, d_sd = ("OPEN-F", "k1", "SO"), ("OPEN-F", "k1", "SD")
    # a) nothing happens: exit at the open of the last bar
    def calm(o, h, l, c, q, L):
        o[L] = 100.8
    t, o, h, l, c, s = _one_session_series(calm)
    v = last(oc.am_signals(t, o, h, l, c, A, D, s, d_so))
    assert len(v["i"]) == 1 and v["side"][0] == 1
    assert np.isclose(v["sprice"][0], 99.7 - 0.1 * 0.5)                 # far end of the opening candle - 0.1 A
    r = SS.run_ses(o, h, l, c, sp, ok, v)
    assert r["status"][0] == 0 and r["i_exit"][0] == s["L"][25] and np.isclose(r["exit_px"][0], 100.8)
    # b) SO stop touched: low <= 99.65 at bar q + 5
    def hit_so(o, h, l, c, q, L):
        l[q + 5] = 99.60
    t, o, h, l, c, s = _one_session_series(hit_so)
    v = last(oc.am_signals(t, o, h, l, c, A, D, s, d_so))
    r = SS.run_ses(o, h, l, c, sp, ok, v)
    assert r["i_exit"][0] == s["s"][25] + 5 and np.isclose(r["exit_px"][0], 99.65)
    # c) SD stop: 0.5 D = 1.0 below the entry open (100.0 of bar 2): stop 99.0; low 98.9 at bar q + 8
    def hit_sd(o, h, l, c, q, L):
        l[q + 8] = 98.9
    t, o, h, l, c, s = _one_session_series(hit_sd)
    v = last(oc.am_signals(t, o, h, l, c, A, D, s, d_sd))
    assert np.isclose(v["sprice"][0], 100.0 - 1.0)
    r = SS.run_ses(o, h, l, c, sp, ok, v)
    assert r["i_exit"][0] == s["s"][25] + 8 and np.isclose(r["exit_px"][0], 99.0)
    # d) gap through the stop at the open of a bar: exit at that open
    def gap(o, h, l, c, q, L):
        o[q + 6], l[q + 6], h[q + 6], c[q + 6] = 98.0, 97.9, 98.2, 98.1
    t, o, h, l, c, s = _one_session_series(gap)
    r = SS.run_ses(o, h, l, c, sp, ok, last(oc.am_signals(t, o, h, l, c, A, D, s, d_sd)))
    assert r["i_exit"][0] == s["s"][25] + 6 and np.isclose(r["exit_px"][0], 98.0)
    # e) moved variant exits one bar earlier
    t, o, h, l, c, s = _one_session_series(calm)
    v = last(oc.am_signals(t, o, h, l, c, A, D, s, ("OPEN-F-X1", "k1", "SO")))
    assert v["xbar"][0] == s["L"][25] - 1


def test_rule_filters_agree_disagree_agree3_and_clf():
    A = np.full(41 * 30, 0.5)
    D = np.full(41 * 30, 2.0)
    def calm(o, h, l, c, q, L):
        pass
    t, o, h, l, c, s = _one_session_series(calm)
    # previous session: opening candle UP (whole session up: last close above first open?) closing candle of session 2 (last bar): set UP -> agree
    L1 = s["L"][24]
    o[L1], c[L1], h[L1], l[L1] = 100.0, 100.4, 100.5, 99.95
    first = s["s"][24]
    c[L1] = 100.4
    # session 1 as a whole: first open 100.0, last close 100.4 -> UP
    def get(d):
        v = oc.am_signals(t, o, h, l, c, A, D, s, d)
        m = v["i"] >= s["s"][25]
        return {k: x[m] for k, x in v.items()}
    assert len(get(("AGREE-F", "k1", "SO"))["i"]) == 1 and len(get(("DISAGREE-F", "k1", "SO"))["i"]) == 0
    assert len(get(("AGREE3-F", "k1", "SO"))["i"]) == 1
    cf = get(("CL-F", "k1", "SD"))
    assert len(cf["i"]) == 1 and cf["side"][0] == 1 and cf["i"][0] == s["s"][25]            # entry at the open of the second bar
    # closing candle DOWN: DISAGREE; AGREE3 not; CL-F short
    o[L1], c[L1], h[L1], l[L1] = 100.4, 100.0, 100.5, 99.95
    assert len(get(("AGREE-F", "k1", "SO"))["i"]) == 0 and len(get(("DISAGREE-F", "k1", "SO"))["i"]) == 1
    assert len(get(("AGREE3-F", "k1", "SO"))["i"]) == 0
    assert get(("CL-F", "k1", "SD"))["side"][0] == -1


def test_part3_choice_uses_past_trades_only():
    rng = np.random.default_rng(4)
    T0 = oc.half_year_starts(1546300800, 1640995200)
    T = [x for x in T0 if x >= 1609459200][0]                      # 2021-01-01
    n = 400
    te = np.sort(rng.integers(1546300800, 1640995200, n))
    tx = te + 3600
    r = rng.normal(0.05, 1.0, n)
    u = {"a": {"t_entry": te, "t_exit": tx, "r": r.copy(), "t_first": 1546300800}}
    base = oc.choose(u, T, "W12")
    base6 = oc.choose(u, T, "W6")
    # change every trade that exits at or after T (including one that entered before and exits after): the choice must not change
    r2 = r.copy()
    late = tx >= T
    r2[late] = 50.0
    te2 = te.copy()
    tx2 = tx.copy()
    # a trade that entered before T and exits after it
    j = np.nonzero(te < T)[0][-1]
    tx2[j] = T + 10
    r2[j] = -999.0
    u2 = {"a": {"t_entry": te2, "t_exit": tx2, "r": r2, "t_first": 1546300800}}
    assert oc.choose(u2, T, "W12")["a"][2:] != (None,)                # evaluate
    c1, c2 = base["a"], oc.choose({"a": {"t_entry": te, "t_exit": tx, "r": np.where(tx >= T, 50.0, r), "t_first": 1546300800}}, T, "W12")["a"]
    assert c1 == c2
    assert base6["a"] == oc.choose({"a": {"t_entry": te, "t_exit": tx, "r": np.where(tx >= T, 50.0, r), "t_first": 1546300800}}, T, "W6")["a"]
    # the straddling trade is not used: result with it moved after T equals the base result computed without that trade
    keep = np.ones(n, bool)
    keep[j] = False
    c3 = oc.choose({"a": {"t_entry": te[keep], "t_exit": tx[keep], "r": r[keep], "t_first": 1546300800}}, T, "W12")["a"]
    c4 = oc.choose(u2, T, "W12")["a"]
    assert c3[2:] == c4[2:]
    # needs 12 months of history
    assert "a" not in oc.choose({"a": {"t_entry": te, "t_exit": tx, "r": r, "t_first": T - 100 * 86400}}, T, "W12")
    # thresholds: 29 trades never chosen under W12, 30 with a strong mean are
    tt = T - 86400 * 100 + np.arange(30) * 3600
    uu = {"b": {"t_entry": tt[:29], "t_exit": tt[:29] + 60, "r": np.linspace(1, 3, 29), "t_first": 0}}
    assert not oc.choose(uu, T, "W12")["b"][0]
    uu = {"b": {"t_entry": tt, "t_exit": tt + 60, "r": np.linspace(1, 3, 30), "t_first": 0}}
    assert oc.choose(uu, T, "W12")["b"][0]
