# -*- coding: utf-8 -*-
"""Addendum 6 (s3ao) parts 1-2: weekday by server date of the session's first bar, union proof (five weekday versions = the unrestricted s3am definition), twin-series no look-ahead of the weekday filter,
mirror symmetry of part 1, part 2 entry / stop / exit / both sides. Synthetic bars only."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_openclose import oc  # noqa: E402
from research.p3_sessions import sessions as SS  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_weekday import wd  # noqa: E402


def day_epoch(y, m, d):
    return int(dt.datetime(y, m, d, tzinfo=dt.timezone.utc).timestamp())


def make_times(ndays=70, E=10 * 3600, C=20 * 3600, include_weekend=False, start=(2021, 1, 4)):
    """Sessions E..C every 900 s. Weekend days are skipped unless include_weekend (then Saturdays and Sundays hold a session too). Calendar days are consecutive."""
    t = []
    d0 = day_epoch(*start)
    for k in range(ndays):
        base = d0 + k * 86400
        if not include_weekend and ((base // 86400) + 3) % 7 >= 5:
            continue
        t += [base + E + 900 * b for b in range((C - E) // 900 + 1)]
    return np.asarray(t, np.int64)


def walk(n, seed, sd=0.3):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, sd, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n) * sd
    l = np.minimum(o, c) - rng.random(n) * sd
    return o, h, l, c


def prep(seed=3, ndays=70, weekend=False, E=10 * 3600, C=20 * 3600):
    t = make_times(ndays, E, C, weekend)
    o, h, l, c = walk(len(t), seed)
    A = T.atr14(h, l, c)
    D = np.full(len(t), 6.0)
    sess = oc.session_times(t)
    return t, o, h, l, c, A, D, sess, wd.weekday_of_sessions(t, sess)


def test_weekday_by_server_date_of_first_bar_incl_session_crossing_midnight():
    # session 22:00 .. 03:00 next day: the last bar is on the next calendar date; the weekday is that of the first bar
    t = make_times(ndays=40, E=22 * 3600, C=27 * 3600, include_weekend=True)
    sess = oc.session_times(t)
    wk = wd.weekday_of_sessions(t, sess)
    S = sess["s"]
    assert len(S) > 20
    first_days = (t[S] // 86400)
    expect = ((first_days + 3) % 7)
    assert np.array_equal(wk, expect)
    L = sess["L"]
    ok = L >= 0
    last_days = t[L[ok]] // 86400
    assert (last_days > first_days[ok]).all()                         # last bar on the next calendar date
    # 2021-01-04 was a Monday
    assert wk[np.nonzero(t[S] == day_epoch(2021, 1, 4) + 22 * 3600)[0][0]] == 0
    assert wk[np.nonzero(t[S] == day_epoch(2021, 1, 10) + 22 * 3600)[0][0]] == 6                # Sunday
    assert wd.WD.index("FRI") == 4


def _union(t, o, h, l, c, A, D, sess, wk, base, moved=False):
    sb = wd.wd_signals(t, o, h, l, c, A, D, sess, wk, (base[0] + ("-X1" if moved else "") + "@ALL", base[1], base[2]), all_days=True)
    parts = [wd.wd_signals(t, o, h, l, c, A, D, sess, wk, (base[0] + ("-X1" if moved else "") + "@" + w, base[1], base[2])) for w in wd.WD]
    cat = {k: np.concatenate([p[k] for p in parts]) for k in sb}
    o_ = np.argsort(cat["i"], kind="stable")
    return sb, {k: v[o_] for k, v in cat.items()}


def test_union_proof_all_definitions_including_weekend_sessions():
    t, o, h, l, c, A, D, sess, wk = prep(seed=4, ndays=84, weekend=True)
    S = sess["s"]
    assert (wk[sess["used"]] > 4).sum() > 5                                       # Saturday / Sunday sessions exist and are used
    ok = np.ones(len(t), bool)
    sp = np.full(len(t), 0.02)
    nsig = 0
    nweek = 0
    bases = [(d[0], d[1], d[2]) for d in oc.defs_am()] + [("SESS", "LONG", "SD05"), ("SESS", "SHORT", "SD05")]
    for moved in (False, True):
        for b in bases:
            sb, cat = _union(t, o, h, l, c, A, D, sess, wk, b, moved)
            qb = np.searchsorted(S, sb["i"] + 1, side="right") - 1
            weekend = wk[qb] > 4
            nweek += int(weekend.sum())
            keep = ~weekend
            for k in sb:
                v = sb[k][keep]
                assert len(v) == len(cat[k]), (b, k)
                assert np.allclose(v, cat[k], equal_nan=True), (b, k)
            if len(cat["i"]):
                r1 = SS.run_ses(o, h, l, c, sp, ok, {k: v[keep] for k, v in sb.items()})
                r2 = SS.run_ses(o, h, l, c, sp, ok, cat)
                for f in ("status", "i_ent", "i_exit"):
                    assert np.array_equal(r1[f], r2[f]), (b, f)
                for f in ("fill", "exit_px", "dist"):
                    assert np.allclose(r1[f], r2[f], equal_nan=True), (b, f)
            nsig += int(keep.sum())
    assert nsig > 500 and nweek > 20                                                  # weekend sessions are in the unrestricted definition and in none of the five


def test_weekday_filter_only_sessions_of_that_day():
    t, o, h, l, c, A, D, sess, wk = prep(seed=6)
    S = sess["s"]
    for wi, w in enumerate(wd.WD):
        for d in (("OPEN-F", "k1", "SO"), ("SESS", "LONG", "SD05")):
            sg = wd.wd_signals(t, o, h, l, c, A, D, sess, wk, (d[0] + "@" + w, d[1], d[2]))
            q = np.searchsorted(S, sg["i"] + 1, side="right") - 1
            assert len(q) and (wk[q] == wi).all()


def test_twin_series_no_look_ahead_weekday_filter():
    t, o, h, l, c, A, D, sess, wk = prep(seed=5, ndays=90)
    defs = wd.defs_wd() + wd.defs_wd(True)
    base = {d: wd.wd_signals(t, o, h, l, c, A, D, sess, wk, d) for d in defs}
    rng = np.random.default_rng(1)
    chk = 0
    for cut in rng.choice(np.arange(300, len(t) - 60), 8, replace=False):
        o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
        g = rng.normal(0, 5, len(t) - cut - 1)
        for a in (o2, h2, l2, c2):
            a[cut + 1:] = 100 + g
        h2[cut + 1:] += 3
        l2[cut + 1:] -= 3
        A2 = T.atr14(h2, l2, c2)
        sess2 = oc.session_times(t)                                            # times unchanged: the sessions and their weekdays are known from the clock
        wk2 = wd.weekday_of_sessions(t, sess2)
        assert np.array_equal(wk, wk2)
        for d in defs:
            v, w = base[d], wd.wd_signals(t, o2, h2, l2, c2, A2, D, sess2, wk2, d)
            m1, m2 = v["i"] + 1 <= cut, w["i"] + 1 <= cut
            assert np.array_equal(v["i"][m1], w["i"][m2]), d
            assert np.array_equal(v["side"][m1], w["side"][m2]), d
            assert np.allclose(v["sprice"][m1], w["sprice"][m2], equal_nan=True), d
            chk += int(m1.sum())
    assert chk > 1000
    # the weekday of a session comes from its first bar's time only
    S = sess["s"]
    assert np.array_equal(wk, ((t[S] // 86400) + 3) % 7)


def test_mirror_symmetry_part1_and_part2():
    t, o, h, l, c, A, D, sess, wk = prep(seed=9, ndays=84)
    M = 200.0
    o2, h2, l2, c2 = M - o, M - l, M - h, M - c
    A2 = T.atr14(h2, l2, c2)
    ok, sp = np.ones(len(t), bool), np.zeros(len(t))
    tot = 0
    for d in wd.defs_wd(False)[:135] + wd.defs_wd(True)[:135]:
        v = wd.wd_signals(t, o, h, l, c, A, D, sess, wk, d)
        w = wd.wd_signals(t, o2, h2, l2, c2, A2, D, sess, wk, d)
        assert np.array_equal(v["i"], w["i"]) and np.array_equal(v["side"], -w["side"]), d
        assert np.allclose(M - v["sprice"], w["sprice"], equal_nan=True), d
        if len(v["i"]):
            r1, r2 = SS.run_ses(o, h, l, c, sp, ok, v), SS.run_ses(o2, h2, l2, c2, sp, ok, w)
            assert np.array_equal(r1["status"], r2["status"])
            m = r1["status"] == 0
            g1 = v["side"][m] * (r1["exit_px"][m] - r1["fill"][m]) / r1["dist"][m]
            g2 = w["side"][m] * (r2["exit_px"][m] - r2["fill"][m]) / r2["dist"][m]
            assert np.allclose(g1, g2)
            tot += int(m.sum())
    assert tot > 200
    # part 2: LONG on the series = SHORT on the mirrored series
    for w_ in wd.WD:
        a = wd.wd_signals(t, o, h, l, c, A, D, sess, wk, ("SESS@" + w_, "LONG", "SD05"))
        b = wd.wd_signals(t, o2, h2, l2, c2, A2, D, sess, wk, ("SESS@" + w_, "SHORT", "SD05"))
        assert np.array_equal(a["i"], b["i"]) and np.allclose(M - a["sprice"], b["sprice"])


def test_part2_entry_stop_exit_both_sides():
    t, o, h, l, c, A, D, sess, wk = prep(seed=2, ndays=40)
    o[:], h[:], l[:], c[:] = 100.0, 100.1, 99.9, 100.0
    A = np.full(len(t), 0.5)
    D = np.full(len(t), 2.0)
    S, L = sess["s"], sess["L"]
    q = int(np.nonzero(sess["used"] & (wk == 2))[0][3])                           # a Wednesday session
    ok, sp = np.ones(len(t), bool), np.zeros(len(t))
    for side_name, sd in (("LONG", 1), ("SHORT", -1)):
        o[L[q]] = 100.8
        sg = wd.wd_signals(t, o, h, l, c, A, D, sess, wk, ("SESS@WED", side_name, "SD05"))
        m = sg["i"] == S[q]
        assert m.sum() == 1 and (sg["i"] + 1)[m][0] == S[q] + 1                      # entry at the open of the second bar
        assert sg["side"][m][0] == sd and np.isclose(sg["sprice"][m][0], 100.0 - sd * 1.0)    # 0.5 D = 1.0
        sgq = {k: v[m] for k, v in sg.items()}
        r = SS.run_ses(o, h, l, c, sp, ok, sgq, 0.0, 1e18)
        assert r["i_exit"][0] == L[q] and np.isclose(r["exit_px"][0], 100.8)             # exit at the open of the last bar
        sgx = wd.wd_signals(t, o, h, l, c, A, D, sess, wk, ("SESS-X1@WED", side_name, "SD05"))
        assert sgx["xbar"][sgx["i"] == S[q]][0] == L[q] - 1
        # stop: LONG low 0.3 under the stop three bars after entry / SHORT high above it
        o[L[q]] = 100.0
        if sd > 0:
            l[S[q] + 4] = 98.7
        else:
            h[S[q] + 4] = 101.3
        r = SS.run_ses(o, h, l, c, sp, ok, sgq, 0.0, 1e18)
        assert r["i_exit"][0] == S[q] + 4 and np.isclose(r["exit_px"][0], 100.0 - sd * 1.0)
        l[S[q] + 4], h[S[q] + 4] = 99.9, 100.1
        # gap through the stop
        o[S[q] + 6], l[S[q] + 6], h[S[q] + 6], c[S[q] + 6] = 100.0 - sd * 3.0, 90, 110, 100.0 - sd * 3.0
        r = SS.run_ses(o, h, l, c, sp, ok, sgq, 0.0, 1e18)
        assert r["i_exit"][0] == S[q] + 6 and np.isclose(r["exit_px"][0], 100.0 - sd * 3.0)
        o[S[q] + 6], l[S[q] + 6], h[S[q] + 6], c[S[q] + 6] = 100.0, 99.9, 100.1, 100.0
    # 405 + 30 per three cells: 135 + 10 definitions per cell
    assert len(wd.defs_wd()) == 145 and len(set(wd.defs_wd())) == 145


def test_part2_moves_by_weekday():
    t, o, h, l, c, A, D, sess, wk = prep(seed=2, ndays=40)
    D = np.full(len(t), 2.0)
    rows = wd.session_moves(t, o, D, sess, wk, int(t[-1]) + 1)
    assert sum(r["n"] for r in rows) == int(sess["used"].sum()) and all(r["part"] == "A" for r in rows)
    assert {r["weekday"] for r in rows} == {0, 1, 2, 3, 4}
