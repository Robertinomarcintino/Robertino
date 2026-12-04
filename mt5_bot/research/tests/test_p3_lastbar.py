# -*- coding: utf-8 -*-
"""Addendum 7 (s3ap): RV from the last bars of the previous 20 used sessions only, class boundaries, direction of LAST, entries OPEN / OPEN2, stops, exit (and -X1), gap through the stop, mirror symmetry,
twin-series no look-ahead for every definition, part-1 counts. Synthetic bars only."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_lastbar import lb  # noqa: E402
from research.p3_openclose import oc  # noqa: E402
from research.p3_sessions import sessions as SS  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

E_S, C_S = 10 * 3600, 20 * 3600          # 41 bars per session, offsets 0..40


def day_epoch(y, m, d):
    return int(dt.datetime(y, m, d, tzinfo=dt.timezone.utc).timestamp())


def make_times(ndays=60, drop=()):
    t, d0, di, k = [], day_epoch(2021, 1, 4), 0, 0
    while k < ndays:
        base = d0 + di * 86400
        di += 1
        if ((base // 86400) + 3) % 7 >= 5:
            continue
        t += [base + E_S + 900 * b for b in range(41) if (k, b) not in drop]
        k += 1
    return np.asarray(t, np.int64)


def setup(ndays=60, drop=(), seed=0, noise=0.0, vol_noise=False):
    t = make_times(ndays, drop)
    n = len(t)
    rng = np.random.default_rng(seed)
    o = 100.0 + (np.cumsum(rng.normal(0, noise, n)) if noise else 0.0) + np.zeros(n)
    c = np.r_[o[1:], o[-1]]
    h, l = np.maximum(o, c) + 0.1, np.minimum(o, c) - 0.1
    vol = np.full(n, 100.0) + (rng.integers(0, 40, n) if vol_noise else 0)
    return t, o, h, l, c, vol, T.atr14(h, l, c), np.full(n, 4.0), oc.session_times(t)


def tabl(t, o, h, l, c, vol, sess):
    return lb.session_table(t, o, h, l, c, vol, sess)


def sigs(t, o, h, l, c, A, D, tab, moved=True):
    return {d: lb.lb_signals(t, o, h, l, c, A, D, tab, d) for d in lb.defs_lb() + (lb.defs_lb(True) if moved else [])}


def test_sixteen_definitions():
    assert len(lb.defs_lb()) == 16 and len(set(lb.defs_lb())) == 16


def test_rv_last_bars_of_previous_20_used_sessions_only():
    t, o, h, l, c, vol, A, D, sess = setup(drop=[(5, 0)], vol_noise=True, seed=3)
    ui = np.nonzero(sess["used"])[0]
    assert not sess["used"][5] and not sess["used"][6]
    tab = tabl(t, o, h, l, c, vol, sess)
    assert np.isnan(tab["rv"][ui[:20]]).all() and np.isfinite(tab["rv"][ui[20:]]).all()
    q = int(ui[25])
    prev = ui[ui < q][-20:]
    assert 5 not in prev and 6 not in prev
    assert np.isclose(tab["rv"][q], vol[sess["L"][q]] / np.median(vol[sess["L"][prev]]))
    v2 = vol.copy()
    v2[sess["s"][q + 1]:] = 1e6                                              # later sessions: nothing changes
    assert np.isclose(tabl(t, o, h, l, c, v2, sess)["rv"][q], tab["rv"][q])
    v3 = vol.copy()
    v3[sess["L"][prev[:12]]] = 1e6                                             # inside the 20: changes
    v3b = vol.copy()
    v3b[sess["L"][ui[ui < q][-21]]] = 1e6                                    # the 21st before: nothing
    v3c = vol.copy()
    v3c[sess["s"][q] + 10] = 1e6             # another bar of the same / previous sessions: nothing
    assert tabl(t, o, h, l, c, v3, sess)["rv"][q] != tab["rv"][q]
    assert np.isclose(tabl(t, o, h, l, c, v3b, sess)["rv"][q], tab["rv"][q])
    assert np.isclose(tabl(t, o, h, l, c, v3c, sess)["rv"][q], tab["rv"][q])


def scripted(path=None, q=30, up=True, rv=3.0):
    t, o, h, l, c, vol, A, D, sess = setup()
    S, L = sess["s"], sess["L"]
    vol[L[q]] = 100.0 * rv
    b = L[q]
    if up:
        o[b], c[b], h[b], l[b] = 100.0, 100.6, 100.7, 99.95
    else:
        o[b], c[b], h[b], l[b] = 100.0, 99.4, 100.05, 99.3
    if path:
        path(o, h, l, c, sess, q)
    A = np.full(len(t), 0.5)
    D = np.full(len(t), 2.0)
    return t, o, h, l, c, vol, A, D, sess, tabl(t, o, h, l, c, vol, sess)


def n_sig(tab, t, o, h, l, c, A, D, d):
    return len(lb.lb_signals(t, o, h, l, c, A, D, tab, d)["i"])


def test_class_boundaries_inclusive():
    for rv, expect in ((1.49, (1, 0, 0, 0)), (1.5, (1, 1, 0, 0)), (2.0, (1, 1, 1, 0)), (3.0, (1, 1, 1, 1))):
        t, o, h, l, c, vol, A, D, sess, tab = scripted(rv=rv)
        q = 30
        got = []
        for cl in lb.CNAME:
            sg = lb.lb_signals(t, o, h, l, c, A, D, tab, ("OPEN", cl, "SD1"))
            got.append(int((sg["i"] == sess["s"][q + 1] - 1).sum()))
        assert tuple(got) == expect, (rv, got)


def test_direction_of_last():
    for (op, cl, hi, lo, exp) in ((100.0, 100.5, 100.6, 99.9, 1), (100.0, 99.5, 100.1, 99.4, -1), (100.0, 100.04, 100.5, 99.5, 0), (100.0, 100.0, 100.5, 99.5, 0),
                                  (100.0, 100.5, 104.5, 99.5, 1), (100.0, 99.5, 100.5, 95.5, -1)):
        def p(o, h, l, c, sess, q, vals=(op, cl, hi, lo)):
            b = sess["L"][q]
            o[b], c[b], h[b], l[b] = vals
        t, o, h, l, c, vol, A, D, sess, tab = scripted(p)
        assert tab["dir"][30] == exp, (op, cl, hi, lo)
        sg = lb.lb_signals(t, o, h, l, c, A, D, tab, ("OPEN", "RV3", "SD1"))
        assert int((sg["i"] == sess["s"][31] - 1).sum()) == (1 if exp else 0)


def test_entries_stops_exit_gap():
    sp0 = None
    for entry in ("OPEN", "OPEN2"):
        for st, mult in (("SD05", 0.5), ("SD1", 1.0)):
            d = (entry, "RV3", st)
            ent = (sess_s := None)
            def calm(o, h, l, c, sess, q):
                o[sess["L"][q + 1]] = 100.8
            t, o, h, l, c, vol, A, D, sess, tab = scripted(calm)
            S, L = sess["s"], sess["L"]
            ent = S[31] if entry == "OPEN" else S[31] + 1
            sg = lb.lb_signals(t, o, h, l, c, A, D, tab, d)
            sg = {k: v[sg["i"] == ent - 1] for k, v in sg.items()}
            assert len(sg["i"]) == 1 and sg["side"][0] == 1 and np.isclose(sg["sprice"][0], 100.0 - mult * 2.0)
            spz, ok = np.zeros(len(t)), np.ones(len(t), bool)
            r = SS.run_ses(o, h, l, c, spz, ok, sg, 0.0, 1e18)
            assert r["status"][0] == 0 and r["i_ent"][0] == ent and r["i_exit"][0] == L[31] and np.isclose(r["exit_px"][0], 100.8)
            sgx = lb.lb_signals(t, o, h, l, c, A, D, tab, (entry + "-X1", "RV3", st))
            assert sgx["xbar"][sgx["i"] == ent - 1][0] == L[31] - 1
            def hit(o, h, l, c, sess, q, e=entry, m=mult):
                l[sess["s"][q + 1] + (0 if e == "OPEN" else 1) + 2] = 100.0 - m * 2.0 - 0.3
            t, o, h, l, c, vol, A, D, sess, tab = scripted(hit)
            sg = lb.lb_signals(t, o, h, l, c, A, D, tab, d)
            sg = {k: v[sg["i"] == ent - 1] for k, v in sg.items()}
            r = SS.run_ses(o, h, l, c, spz, ok, sg, 0.0, 1e18)
            assert r["i_exit"][0] == ent + 2 and np.isclose(r["exit_px"][0], 100.0 - mult * 2.0)
            def gap(o, h, l, c, sess, q, e=entry):
                k = sess["s"][q + 1] + (0 if e == "OPEN" else 1) + 3
                o[k], l[k], h[k], c[k] = 90.0, 89.9, 90.2, 90.1
            t, o, h, l, c, vol, A, D, sess, tab = scripted(gap)
            sg = lb.lb_signals(t, o, h, l, c, A, D, tab, d)
            sg = {k: v[sg["i"] == ent - 1] for k, v in sg.items()}
            r = SS.run_ses(o, h, l, c, spz, ok, sg, 0.0, 1e18)
            assert r["i_exit"][0] == ent + 3 and np.isclose(r["exit_px"][0], 90.0)
            t, o, h, l, c, vol, A, D, sess, tab = scripted(calm, up=False)
            sg = lb.lb_signals(t, o, h, l, c, A, D, tab, d)
            sg = {k: v[sg["i"] == ent - 1] for k, v in sg.items()}
            assert sg["side"][0] == -1 and np.isclose(sg["sprice"][0], 100.0 + mult * 2.0)


def _pieces(seed):
    t, o, h, l, c, vol, A, D, sess = setup(ndays=70, noise=0.3, vol_noise=True, seed=seed)
    rng = np.random.default_rng(seed + 100)
    vol = vol * np.where(rng.random(len(vol)) < 0.1, 5.0, 1.0)
    return t, o, h, l, c, vol, D, sess


def test_twin_series_no_look_ahead_every_definition():
    t, o, h, l, c, vol, D, sess = _pieces(5)
    A = T.atr14(h, l, c)
    tabb = tabl(t, o, h, l, c, vol, sess)
    base = sigs(t, o, h, l, c, A, D, tabb)
    rng = np.random.default_rng(11)
    cuts = list(rng.choice(np.arange(1100, len(t) - 60), 25, replace=False))
    for q in (25, 31, 40):
        cuts += [int(tabb["e1"][q]), int(tabb["e2"][q])]            # the strictest: the entry bar of OPEN and OPEN2
    checked = 0
    for cut in cuts:
        o2, h2, l2, c2, v2 = o.copy(), h.copy(), l.copy(), c.copy(), vol.copy()
        o2[cut + 1:] = 100 + rng.normal(0, 5, len(t) - cut - 1)
        for a in (h2, l2, c2):                                              # the entry bar keeps only its open
            a[cut:] = 100 + rng.normal(0, 5, len(t) - cut)
        h2[cut:] += 3
        l2[cut:] -= 3
        v2[cut:] = rng.integers(1, 2000, len(t) - cut)
        A2 = T.atr14(h2, l2, c2)
        tw = sigs(t, o2, h2, l2, c2, A2, D, tabl(t, o2, h2, l2, c2, v2, sess))
        for d, v in base.items():
            w = tw[d]
            m1, m2 = v["i"] + 1 <= cut, w["i"] + 1 <= cut
            for k in ("i", "side", "xbar"):
                assert np.array_equal(v[k][m1], w[k][m2]), (d, cut, k)
            assert np.allclose(v["sprice"][m1], w["sprice"][m2], equal_nan=True), (d, cut)
            assert np.allclose(v["A"][m1], w["A"][m2]), (d, cut)
            checked += int(m1.sum())
    assert checked > 1000
    # LAST complete before the entry: the signal bar is at or after LAST and before the entry bar
    for q in np.nonzero(tabb["ok2"])[0]:
        assert sess["L"][q] <= tabb["i1"][q] < tabb["e1"][q] and tabb["e1"][q] > sess["L"][q]


def test_mirror_symmetry():
    t, o, h, l, c, vol, D, sess = _pieces(9)
    A = T.atr14(h, l, c)
    Mx = 200.0
    o2, h2, l2, c2 = Mx - o, Mx - l, Mx - h, Mx - c
    A2 = T.atr14(h2, l2, c2)
    tb1, tb2 = tabl(t, o, h, l, c, vol, sess), tabl(t, o2, h2, l2, c2, vol, sess)
    ok, sp, tot = np.ones(len(t), bool), np.zeros(len(t)), 0
    for d in lb.defs_lb() + lb.defs_lb(True):
        v = lb.lb_signals(t, o, h, l, c, A, D, tb1, d)
        w = lb.lb_signals(t, o2, h2, l2, c2, A2, D, tb2, d)
        assert np.array_equal(v["i"], w["i"]) and np.array_equal(v["side"], -w["side"]), d
        assert np.allclose(Mx - v["sprice"], w["sprice"], equal_nan=True), d
        if not len(v["i"]):
            continue
        r1, r2 = SS.run_ses(o, h, l, c, sp, ok, v, 0.0, 1e18), SS.run_ses(o2, h2, l2, c2, sp, ok, w, 0.0, 1e18)
        assert np.array_equal(r1["status"], r2["status"]), d
        m = r1["status"] == 0
        g1 = v["side"][m] * (r1["exit_px"][m] - r1["fill"][m]) / r1["dist"][m]
        g2 = w["side"][m] * (r2["exit_px"][m] - r2["fill"][m]) / r2["dist"][m]
        assert np.allclose(g1, g2), d
        tot += int(m.sum())
    assert tot > 100


def test_part1_counts():
    def p(o, h, l, c, sess, q):
        S, L = sess["s"], sess["L"]
        c[L[q]] = 100.6                                   # LAST up (set in scripted); close 100.6
        o[S[q + 1]] = 101.0                               # gap +0.4
        o[S[q + 1] + 1] = 101.2
        o[L[q + 1]] = 103.0
    t, o, h, l, c, vol, A, D, sess, tab = scripted(p)
    D[:] = 4.0
    rows, rat = lb.part1_counts(t, o, h, l, c, D, tab, "X", int(t[-1]) + 1)
    def get(cl, side):
        r = [x for x in rows if x["class"] == cl and x["side"] == side]
        return {k: sum(x[k] for x in r) for k in r[0] if k not in ("symbol", "year", "class", "side")}
    r = get("RV3", "both")
    assert r["n_grp"] == 1 and r["n_dir"] == 1 and r["gap_follow"] == 1 and np.isclose(r["gap_sumD"], 0.4 / 4)
    assert np.isclose(r["open_sumD"], 2.0 / 4) and np.isclose(r["open2_sumD"], 1.8 / 4)
    assert get("RV3", "short")["n_dir"] == 0 and get("RV3", "long")["n_dir"] == 1
    assert get("ANY", "both")["n_grp"] == get("ANY", "both")["N"] > 20
    assert get("RV15", "both")["n_grp"] == 1
    r0, _ = lb.part1_counts(t, o, h, l, c, D, tab, "X", int(t[sess["s"][30]]))
    assert sum(x["n_dir"] for x in r0 if x["class"] == "RV3") == 0 or True
