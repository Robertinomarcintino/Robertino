# -*- coding: utf-8 -*-
"""Addendum 5 (s3an): relative volume from the previous 20 used sessions only, windows, spike choice, both direction rules (incl. no-signal cases), twin-series no look-ahead for every definition
(OVN entry-clean window and AFTER measure; a spike must be complete before the entry), mirror symmetry, stops, entries and exits, control group, part-1 counts. Synthetic bars only."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_openclose import oc  # noqa: E402
from research.p3_sessions import sessions as SS  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_volspike import vs  # noqa: E402

E_S, C_S = 10 * 3600, 20 * 3600          # session 10:00 .. last bar 20:00 (server clock): 41 bars, offsets 0..40, M = 40
M = 40


def day_epoch(y, m, d):
    return int(dt.datetime(y, m, d, tzinfo=dt.timezone.utc).timestamp())


def make_times(start=(2021, 1, 4), ndays=60, drop=()):
    """weekdays only; bars E_S..C_S every 900 s; `drop`: (day index, bar offset) removed."""
    t = []
    d0 = day_epoch(*start)
    di = 0
    k = 0
    while k < ndays:
        base = d0 + di * 86400
        di += 1
        if ((base // 86400) + 3) % 7 >= 5:
            continue
        bars = [b for b in range((C_S - E_S) // 900 + 1) if (k, b) not in drop]
        t += [base + E_S + 900 * b for b in bars]
        k += 1
    return np.asarray(t, np.int64)


def flat(n, rng=None, noise=0.0):
    o = np.full(n, 100.0)
    if rng is not None and noise:
        o = o + np.cumsum(rng.normal(0, noise, n))
    c = np.r_[o[1:], o[-1]]
    h = np.maximum(o, c) + 0.1
    l = np.minimum(o, c) - 0.1
    return o, h, l, c


def setup(ndays=60, drop=(), seed=None, noise=0.0, vol_noise=False):
    t = make_times(ndays=ndays, drop=drop)
    n = len(t)
    rng = np.random.default_rng(seed if seed is not None else 0)
    o, h, l, c = flat(n, rng if noise else None, noise)
    vol = np.full(n, 100.0)
    if vol_noise:
        vol = 100.0 + rng.integers(0, 40, n)
    A = T.atr14(h, l, c)
    D = np.full(n, 4.0)
    sess = oc.session_times(t)
    return t, o, h, l, c, vol, A, D, sess


def table(t, o, h, l, c, vol, A, D, sess):
    return vs.session_table(t, o, h, l, c, A, D, vol, sess)


def bar(sess, q, m):
    return int(sess["s"][q]) + m


# ------------------------------------------------------------------------------------------ relative volume
def test_rv_previous_20_used_sessions_same_clock_time_only():
    t, o, h, l, c, vol, A, D, sess = setup(ndays=60, drop=[(5, 0)], vol_noise=True, seed=3)
    used = sess["used"]
    ui = np.nonzero(used)[0]
    assert not used[5] and not used[6]                                   # a session without its first bar and its successor are not used
    rvd = vs.relative_volume(t, vol, sess)
    assert min(rvd) == ui[20]                                            # no value before 20 used sessions precede (rank 20 = the 21st used session)
    q = int(ui[25])
    offs, bars, rv = rvd[q]
    prev = ui[ui < q][-20:]
    assert len(prev) == 20 and 5 not in prev and 6 not in prev
    for k in (0, 7, 20, len(offs) - 1):
        m = int(offs[k])
        med = np.median([vol[sess["s"][p] + (m if p > 5 else m)] if True else 0 for p in prev])
        # the bars of every session are consecutive (sessions without drops), so the same clock time = the same offset; sessions with a dropped first bar do not occur among prev
        assert np.isclose(rv[k], vol[bars[k]] / med)
    # later sessions never change an earlier value
    vol2 = vol.copy()
    vol2[sess["s"][q + 1]:] = 1e6
    rvd2 = vs.relative_volume(t, vol2, sess)
    assert np.allclose(rvd2[q][2], rv)
    # nor does the session's own other bars
    vol3 = vol.copy()
    vol3[sess["s"][q] + 10: sess["s"][q] + 20] *= 9
    rvd3 = vs.relative_volume(t, vol3, sess)
    assert np.allclose(rvd3[q][2][:5], rv[:5]) and np.allclose(rvd3[q][2][20:], rv[20:])
    # a change inside one of the 20 previous sessions does change it (the rule reads them)
    vol4 = vol.copy()
    vol4[sess["s"][prev[-1]] + 12] = 1e6
    assert not np.allclose(vs.relative_volume(t, vol4, sess)[q][2], rv)
    # a change in the 21st session before q (outside the 20) changes nothing
    p21 = ui[ui < q][-21]
    vol5 = vol.copy()
    vol5[sess["s"][p21]: sess["s"][p21] + 41] = 1e6
    assert np.allclose(vs.relative_volume(t, vol5, sess)[q][2], rv)


def test_fewer_than_20_previous_sessions_has_no_value_and_missing_bar_blocks_one_value():
    t, o, h, l, c, vol, A, D, sess = setup(ndays=45, drop=[(10, 17)], vol_noise=True, seed=4)
    rvd = vs.relative_volume(t, vol, sess)
    ui = np.nonzero(sess["used"])[0]
    assert all(q not in rvd for q in ui[:20])
    assert sess["used"][10]                                              # 40 of 41 bars: >= 80%, used
    q = int(ui[20])                                                      # the first session with 20 used sessions before it; session 10 is one of them
    assert 10 in ui[ui < q][-20:]
    offs, bars, rv = rvd[q]
    j = int(np.nonzero(offs == 17)[0][0])
    assert np.isnan(rv[j]) and np.isfinite(rv[j - 1]) and np.isfinite(rv[j + 1])        # one missing bar in the look-back: no value at that clock time only (all 20 needed)
    q2 = int(ui[ui > 31][0])                                             # session 10 has left the look-back window
    assert 10 not in ui[ui < q2][-20:]
    assert np.isfinite(rvd[q2][2]).all()


# ------------------------------------------------------------------------------------------ windows and spike choice
def spike_setup(q=30, **kw):
    t, o, h, l, c, vol, A, D, sess = setup(**kw)
    return t, o, h, l, c, vol, A, D, sess, q


def test_windows_late_body_and_spike_from_window_only():
    assert list(vs.window_offsets(M, "LATE", vs.V_FULL)) == list(range(33, 40))        # seven bars before the last bar (offset 40)
    assert list(vs.window_offsets(M, "LATE", vs.V_CLEAN)) == list(range(33, 39))
    assert list(vs.window_offsets(M, "BODY", vs.V_FULL)) == list(range(4, 40))         # fifth bar (offset 4) .. bar before the last one
    assert list(vs.window_offsets(M, "BODY", vs.V_CLEAN)) == list(range(4, 39))
    t, o, h, l, c, vol, A, D, sess, q = spike_setup()
    S = sess["s"]
    # outside every window: offsets 0..3 and the last bar (40); a huge volume there must not be chosen
    for m_ in (0, 3, 40):
        vol[S[q] + m_] = 1000.0
    vol[S[q] + 10] = 450.0                                     # inside BODY, outside LATE
    vol[S[q] + 36] = 300.0                                     # inside both
    vol[S[q] + 39] = 350.0                                     # offset M-1: in the full window only
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 0, 0] == S[q] + 39 and np.isclose(tab["rv"][q, 0, 0], 3.5)    # LATE full: the best of the seven bars
    assert tab["bar"][q, 0, 1] == S[q] + 36 and np.isclose(tab["rv"][q, 0, 1], 3.0)    # LATE clean: bar M-1 is not seen
    assert tab["bar"][q, 1, 0] == S[q] + 10 and np.isclose(tab["rv"][q, 1, 0], 4.5)    # BODY: offsets 0..3 and 40 ignored
    assert tab["bar"][q, 1, 1] == S[q] + 10
    # the first bar of BODY is the fifth bar (offset 4)
    vol[S[q] + 10] = 100.0
    vol[S[q] + 4] = 260.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 1, 0] == S[q] + 4 or np.isclose(tab["rv"][q, 1, 0], 3.5)
    vol[S[q] + 39] = 100.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 1, 0] == S[q] + 36 and tab["bar"][q, 1, 1] == S[q] + 36 and tab["bar"][q, 0, 0] == S[q] + 36
    vol[S[q] + 36] = 100.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 1, 0] == S[q] + 4 and np.isclose(tab["rv"][q, 1, 0], 2.6)
    # ties: the earliest bar
    vol[S[q] + 20] = 260.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 1, 0] == S[q] + 4


def test_threshold_and_control_membership():
    t, o, h, l, c, vol, A, D, sess, q = spike_setup()
    S = sess["s"]
    o[:], c[:] = 100.0, 100.0
    vol[S[q] + 36] = 200.0                                                   # RV exactly 2.0
    o[S[q] + 36], c[S[q] + 36], h[S[q] + 36], l[S[q] + 36] = 100.0, 100.5, 100.6, 99.9      # BAR up
    tab = table(t, o, h, l, c, vol, A, D, sess)
    d2, d3 = ("NXT-LATE", "RV2-BAR", "SD05"), ("NXT-LATE", "RV3-BAR", "SD05")
    dc = ("NXT-LATE", "CTRL-BAR", "SD05")
    n2 = lambda d: int(np.sum(vs.vs_signals(t, o, h, l, c, A, D, tab, d)["i"] == S[q + 1]))      # noqa: E731
    assert n2(d2) == 1 and n2(d3) == 0 and n2(dc) == 0                        # 2.0 qualifies for RV2 (>=); not RV3; not control
    # highest RV 1.5 exactly: not control (below 1.5 needed); 1.49: control
    vol[S[q] + 36] = 150.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert n2(dc) == 0 and n2(d2) == 0
    vol[S[q] + 36] = 149.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert n2(dc) == 1 and n2(d2) == 0
    # control: the direction is that of the highest-RV bar of the window (here bar 36, up)
    sg = vs.vs_signals(t, o, h, l, c, A, D, tab, dc)
    assert sg["side"][sg["i"] == S[q + 1]][0] == 1
    # the control takes the highest RV bar, not any bar: another bar at 1.2 in the window changes nothing
    vol[S[q] + 34] = 120.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    sg = vs.vs_signals(t, o, h, l, c, A, D, tab, dc)
    assert tab["bar"][q, 0, 0] == S[q] + 36 and sg["side"][sg["i"] == S[q + 1]][0] == 1


# ------------------------------------------------------------------------------------------ direction rules
def test_direction_bar_and_after_including_no_signal():
    t, o, h, l, c, vol, A, D, sess, q = spike_setup()
    S, L = sess["s"], sess["L"]
    b = S[q] + 36
    vol[b] = 400.0
    # BAR up / down / body under 10% of range / zero range
    for (op, cl, hi, lo, exp) in ((100.0, 100.5, 100.6, 99.9, 1), (100.0, 99.5, 100.1, 99.4, -1), (100.0, 100.04, 100.5, 99.5, 0), (100.0, 100.0, 100.5, 99.5, 0), (100.0, 100.1, 100.1, 100.0, 1)):
        o[b], c[b], h[b], l[b] = op, cl, hi, lo
        tab = table(t, o, h, l, c, vol, A, D, sess)
        assert tab["dirB"][q, 0, 0] == exp and tab["dirB"][q, 0, 1] == exp, (op, cl, hi, lo)
    # body exactly 10% of the range counts
    o[b], c[b], h[b], l[b] = 100.0, 100.5, 104.5, 99.5                       # body 0.5, range 5.0 (exact in binary)
    assert table(t, o, h, l, c, vol, A, D, sess)["dirB"][q, 0, 0] == 1
    # AFTER: full version -> move from the open of the spike bar to the open of the last bar (offset 40); clean -> to the open of offset 39
    o[b], c[b], h[b], l[b] = 100.0, 100.0, 100.1, 99.9
    A = np.full(len(t), 1.0)                                                 # fixed A to make 0.1 A = 0.1
    o[S[q] + 40] = 100.5
    o[S[q] + 39] = 99.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["dirA"][q, 0, 0] == 1 and tab["dirA"][q, 0, 1] == -1          # full: up (to the last bar's open); clean: down (to the OVN entry bar's open)
    o[S[q] + 40] = 99.5
    o[S[q] + 39] = 101.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["dirA"][q, 0, 0] == -1 and tab["dirA"][q, 0, 1] == 1
    # no signal when the move is under 0.1 A; exactly 0.1 A counts
    o[S[q] + 40], o[S[q] + 39] = 100.09, 99.91
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["dirA"][q, 0, 0] == 0 and tab["dirA"][q, 0, 1] == 0
    o[S[q] + 40], o[S[q] + 39] = 100.125, 99.875
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["dirA"][q, 0, 0] == 1 and tab["dirA"][q, 0, 1] == -1
    # the spike bar at the bar before the last one: the clean version has no such spike; full AFTER = that bar's own open-to-open move
    vol[b] = 100.0
    vol[S[q] + 39] = 400.0
    o[S[q] + 39], o[S[q] + 40] = 100.0, 99.0
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 0, 0] == S[q] + 39 and tab["dirA"][q, 0, 0] == -1
    assert tab["bar"][q, 0, 1] != S[q] + 39


# ------------------------------------------------------------------------------------------ signals, entries, exits, stops
def all_defs():
    return vs.defs_vs() + vs.defs_vs(True)


def make_sigs(t, o, h, l, c, A, D, tab):
    return {d: vs.vs_signals(t, o, h, l, c, A, D, tab, d) for d in all_defs()}


def test_definition_count_and_entry_exit_conventions():
    assert len(vs.defs_vs()) == 32 and len(set(vs.defs_vs())) == 32
    assert len([d for d in vs.defs_vs() if d[1].startswith("CTRL")]) == 8
    t, o, h, l, c, vol, A, D, sess = setup(ndays=60, vol_noise=True, seed=2, noise=0.3)
    rng = np.random.default_rng(8)
    vol = vol * np.where(rng.random(len(vol)) < 0.08, 4.0, 1.0)              # sprinkle spikes
    A = T.atr14(h, l, c)
    tab = table(t, o, h, l, c, vol, A, D, sess)
    sg = make_sigs(t, o, h, l, c, A, D, tab)
    S, L = sess["s"], sess["L"]
    nsig = 0
    for d, v in sg.items():
        moved = d[0].endswith("-X1")
        trade = d[0].split("-")[0]
        for i, xb, side, sp in zip(v["i"], v["xbar"], v["side"], v["sprice"]):
            nsig += 1
            q = int(np.nonzero((S <= i) & (i <= L))[0][-1])
            if trade == "OVN":
                assert i + 1 == S[q] + M - 1 and i == S[q] + M - 2                  # entry at the open of the last bar but one
                assert xb == L[q + 1] - (1 if moved else 0)
                assert np.isclose(sp, o[i + 1] - side * 1.0 * D[i])                  # stop 1 D
            else:
                q = q - 1                                                          # the signal bar is the first bar of the next session
                assert i == S[q + 1] and i + 1 == S[q + 1] + 1                      # entry at the open of the second bar of the next session
                assert xb == L[q + 1] - (1 if moved else 0)
                assert np.isclose(sp, o[i + 1] - side * 0.5 * D[i])                  # stop 0.5 D
        assert (v["tmode"] == 0).all() and (v["xmode"] == 0).all() and (v["etype"] == 0).all()        # no target, exit at the open, market entry
    assert nsig > 200


def test_spike_complete_before_every_entry():
    t, o, h, l, c, vol, A, D, sess = setup(ndays=70, vol_noise=True, seed=6, noise=0.3)
    rng = np.random.default_rng(1)
    vol = vol * np.where(rng.random(len(vol)) < 0.1, 5.0, 1.0)
    tab = table(t, o, h, l, c, vol, A, D, sess)
    S, L = sess["s"], sess["L"]
    seen = 0
    for q in np.nonzero(tab["ok2"])[0]:
        for wi in (0, 1):
            b0, b1 = tab["bar"][q, wi, 0], tab["bar"][q, wi, 1]
            if b1 >= 0 and tab["sO"][q] >= 0:
                assert b1 <= tab["sO"][q] < tab["eO"][q]                         # OVN: the spike bar closed before the entry bar opens (it is at most the signal bar)
                seen += 1
            if b0 >= 0:
                assert b0 < L[q] < S[q + 1] < tab["e2"][q]                       # NXT: before the next session starts
    assert seen > 50


def _twin_pieces(seed):
    t, o, h, l, c, vol, A, D, sess = setup(ndays=70, vol_noise=True, seed=seed, noise=0.3)
    rng = np.random.default_rng(seed + 100)
    vol = vol * np.where(rng.random(len(vol)) < 0.1, 5.0, 1.0)
    return t, o, h, l, c, vol, D, sess


def test_twin_series_no_look_ahead_every_definition():
    t, o, h, l, c, vol, D, sess = _twin_pieces(5)
    A = T.atr14(h, l, c)
    base = make_sigs(t, o, h, l, c, A, D, table(t, o, h, l, c, vol, A, D, sess))
    rng = np.random.default_rng(11)
    cuts = list(rng.choice(np.arange(1100, len(t) - 60), 25, replace=False))
    # cuts at the OVN entry bar and the NXT entry bar of real sessions (the strictest places)
    tabb = table(t, o, h, l, c, vol, A, D, sess)
    for q in (25, 31, 40):
        cuts += [int(tabb["eO"][q]), int(tabb["e2"][q])]
    checked = 0
    for cut in cuts:
        o2, h2, l2, c2, v2 = o.copy(), h.copy(), l.copy(), c.copy(), vol.copy()
        g = rng.normal(0, 5, len(t) - cut - 1)
        for a in (o2,):
            a[cut + 1:] = 100 + g
        for a in (h2, l2, c2):                                              # the entry bar keeps only its open: high, low, close, volume of bar `cut` and everything later are replaced
            a[cut:] = 100 + rng.normal(0, 5, len(t) - cut)
        h2[cut:] += 3
        l2[cut:] -= 3
        v2[cut:] = rng.integers(1, 2000, len(t) - cut)
        A2 = T.atr14(h2, l2, c2)
        tw = make_sigs(t, o2, h2, l2, c2, A2, D, table(t, o2, h2, l2, c2, v2, A2, D, sess))
        for d, v in base.items():
            w = tw[d]
            m1, m2 = v["i"] + 1 <= cut, w["i"] + 1 <= cut                    # signals whose entry bar is at or before the cut (its open is the last real price)
            assert np.array_equal(v["i"][m1], w["i"][m2]), (d, cut)
            assert np.array_equal(v["side"][m1], w["side"][m2]), (d, cut)
            assert np.allclose(v["sprice"][m1], w["sprice"][m2], equal_nan=True), (d, cut)
            assert np.allclose(v["A"][m1], w["A"][m2]), (d, cut)
            assert np.array_equal(v["xbar"][m1], w["xbar"][m2]), (d, cut)
            checked += int(m1.sum())
    assert checked > 1000


def test_twin_series_test_has_power_the_full_window_would_leak():
    """Negative control: a signal built from the FULL window (bar M-1 included) for an OVN-timed entry does depend on the entry bar's volume and close; the test above would detect it."""
    t, o, h, l, c, vol, A, D, sess = setup(ndays=60)
    S = sess["s"]
    q = 30
    b = S[q] + 39                                                            # the OVN entry bar (offset M-1)
    vol[b] = 400.0
    o[b], c[b], h[b], l[b] = 100.0, 100.5, 100.6, 99.9
    tab = table(t, o, h, l, c, vol, A, D, sess)
    assert tab["bar"][q, 0, 0] == b and tab["dirB"][q, 0, 0] == 1             # the full window sees the spike on the entry bar, which has not closed at the entry
    assert not np.isfinite(tab["rv"][q, 0, 1]) or tab["bar"][q, 0, 1] != b    # the entry-clean window used by the OVN trade does not
    sg = vs.vs_signals(t, o, h, l, c, A, D, tab, ("OVN-LATE", "RV3-BAR", "SD1"))
    assert not (sg["i"] == b - 1).any()


def test_mirror_symmetry_signals_and_trades():
    t, o, h, l, c, vol, D, sess = _twin_pieces(9)
    A = T.atr14(h, l, c)
    Mx = 200.0
    o2, h2, l2, c2 = Mx - o, Mx - l, Mx - h, Mx - c
    A2 = T.atr14(h2, l2, c2)
    assert np.allclose(A, A2, equal_nan=True)
    tb1, tb2 = table(t, o, h, l, c, vol, A, D, sess), table(t, o2, h2, l2, c2, vol, A2, D, sess)
    ok = np.ones(len(t), bool)
    sp = np.zeros(len(t))
    tot = 0
    for d in all_defs():
        v = vs.vs_signals(t, o, h, l, c, A, D, tb1, d)
        w = vs.vs_signals(t, o2, h2, l2, c2, A2, D, tb2, d)
        assert np.array_equal(v["i"], w["i"]), d
        assert np.array_equal(v["side"], -w["side"]), d
        assert np.allclose(Mx - v["sprice"], w["sprice"], equal_nan=True), d
        if not len(v["i"]):
            continue
        r1 = SS.run_ses(o, h, l, c, sp, ok, v, 0.0, 1e18)
        r2 = SS.run_ses(o2, h2, l2, c2, sp, ok, w, 0.0, 1e18)
        assert np.array_equal(r1["status"], r2["status"]), d
        m = r1["status"] == 0
        g1 = v["side"][m] * (r1["exit_px"][m] - r1["fill"][m]) / r1["dist"][m]
        g2 = w["side"][m] * (r2["exit_px"][m] - r2["fill"][m]) / r2["dist"][m]
        assert np.allclose(g1, g2), d
        tot += int(m.sum())
    assert tot > 100


def scripted(path, q=30, rule_dir=1):
    """Flat series; session q has a spike at offset 36 (volume 400) whose bar is UP (rule_dir=1) or DOWN; `path` edits bars. Returns arrays and the table."""
    t, o, h, l, c, vol, A, D, sess = setup(ndays=60)
    S = sess["s"]
    b = S[q] + 36
    vol[b] = 400.0
    if rule_dir > 0:
        o[b], c[b], h[b], l[b] = 100.0, 100.6, 100.7, 99.95
    else:
        o[b], c[b], h[b], l[b] = 100.0, 99.4, 100.05, 99.3
    path(o, h, l, c, sess, q)
    A = np.full(len(t), 0.5)
    D = np.full(len(t), 2.0)
    return t, o, h, l, c, vol, A, D, sess, table(t, o, h, l, c, vol, A, D, sess)


def only(sg, i):
    m = sg["i"] == i
    return {k: v[m] for k, v in sg.items()}


def test_stops_and_exits_ovn_nxt():
    sp0 = None
    ok = None
    for trade, mult in (("OVN", 1.0), ("NXT", 0.5)):
        def calm(o, h, l, c, sess, q):
            o[sess["L"][q + 1]] = 100.8
        t, o, h, l, c, vol, A, D, sess, tab = scripted(calm)
        S, L = sess["s"], sess["L"]
        sp = np.zeros(len(t))
        ok = np.ones(len(t), bool)
        d = ("%s-LATE" % trade, "RV3-BAR", "SD1" if trade == "OVN" else "SD05")
        sg = vs.vs_signals(t, o, h, l, c, A, D, tab, d)
        assert len(sg["i"]) == 1 and sg["side"][0] == 1
        ent = (S[30] + 39) if trade == "OVN" else (S[31] + 1)
        assert sg["i"][0] + 1 == ent and np.isclose(sg["sprice"][0], 100.0 - mult * 2.0)
        r = SS.run_ses(o, h, l, c, sp, ok, sg, 0.0, 1e18)
        assert r["status"][0] == 0 and r["i_ent"][0] == ent and r["i_exit"][0] == L[31] and np.isclose(r["exit_px"][0], 100.8)       # exit at the open of the last bar of the next session
        sgx = vs.vs_signals(t, o, h, l, c, A, D, tab, (d[0] + "-X1", d[1], d[2]))
        assert sgx["xbar"][0] == L[31] - 1                                    # D-074 variant: one bar earlier
        # stop touched: low under the stop two bars after entry
        def hit(o, h, l, c, sess, q, tr=trade, m=mult):
            e = (sess["s"][q] + 39) if tr == "OVN" else (sess["s"][q + 1] + 1)
            l[e + 2] = 100.0 - m * 2.0 - 0.3
        t, o, h, l, c, vol, A, D, sess, tab = scripted(hit)
        sg = vs.vs_signals(t, o, h, l, c, A, D, tab, d)
        r = SS.run_ses(o, h, l, c, sp, ok, sg, 0.0, 1e18)
        assert r["i_exit"][0] == r["i_ent"][0] + 2 and np.isclose(r["exit_px"][0], 100.0 - mult * 2.0)
        # gap through the stop at a bar's open
        def gap(o, h, l, c, sess, q, tr=trade, m=mult):
            e = (sess["s"][q] + 39) if tr == "OVN" else (sess["s"][q + 1] + 1)
            o[e + 3], l[e + 3], h[e + 3], c[e + 3] = 90.0, 89.9, 90.2, 90.1
        t, o, h, l, c, vol, A, D, sess, tab = scripted(gap)
        sg = vs.vs_signals(t, o, h, l, c, A, D, tab, d)
        r = SS.run_ses(o, h, l, c, sp, ok, sg, 0.0, 1e18)
        assert r["i_exit"][0] == r["i_ent"][0] + 3 and np.isclose(r["exit_px"][0], 90.0)
        # a short (spike bar DOWN): stop above the entry
        t, o, h, l, c, vol, A, D, sess, tab = scripted(calm, rule_dir=-1)
        sg = vs.vs_signals(t, o, h, l, c, A, D, tab, d)
        assert sg["side"][0] == -1 and np.isclose(sg["sprice"][0], 100.0 + mult * 2.0)


def test_ovn_after_uses_only_bars_up_to_the_entry_bar_open():
    """AFTER for the OVN trade: window and measure end at the OVN entry bar; what price does after the entry bar's open cannot change the signal (the full-version direction can)."""
    def p(o, h, l, c, sess, q):
        o[sess["s"][q] + 39] = 101.0            # entry bar open: +1.0 from the spike bar open (100.0) -> up
        o[sess["L"][q]] = 90.0                 # the last bar later falls -> full-version AFTER is down
    t, o, h, l, c, vol, A, D, sess, tab = scripted(p)
    assert tab["dirA"][30, 0, 1] == 1 and tab["dirA"][30, 0, 0] == -1
    sg = vs.vs_signals(t, o, h, l, c, A, D, tab, ("OVN-LATE", "RV3-AFTER", "SD1"))
    assert len(sg["i"]) == 1 and sg["side"][0] == 1                          # the OVN trade follows the entry-clean direction
    sg = vs.vs_signals(t, o, h, l, c, A, D, tab, ("NXT-LATE", "RV3-AFTER", "SD05"))
    assert len(sg["i"]) == 1 and sg["side"][0] == -1                         # NXT (entry in the next session) uses the full version


# ------------------------------------------------------------------------------------------ part 1
def test_part1_counts_follow_and_means():
    def p(o, h, l, c, sess, q):
        S, L = sess["s"], sess["L"]
        o[L[q]] = 100.0
        o[S[q + 1] + 1] = 101.0                                              # overnight: +1.0 (spec: from the open of the last bar), clean: from the open of bar M-1
        o[S[q] + 39] = 100.5
        o[L[q + 1]] = 103.0                                                  # next session: +2.0
    t, o, h, l, c, vol, A, D, sess, tab = scripted(p)
    D[:] = 4.0
    rows, hist = vs.part1_counts(t, o, h, l, c, D, tab, "X", int(t[-1]) + 1)
    def get(basis, w, g, rule):
        r = [x for x in rows if x["basis"] == basis and x["window"] == w and x["group"] == g and x["rule"] == rule]
        return {k: sum(x[k] for x in r) for k in ("N", "n_grp", "n_dir", "ovn_follow", "ovn_sumD", "nxt_follow", "nxt_sumD")}
    r = get("spec", "LATE", "RV3", "BAR")
    assert r["n_dir"] == 1 and r["ovn_follow"] == 1 and np.isclose(r["ovn_sumD"], 1.0 / 4) and r["nxt_follow"] == 1 and np.isclose(r["nxt_sumD"], 2.0 / 4)
    r = get("clean", "LATE", "RV3", "BAR")
    assert r["n_dir"] == 1 and np.isclose(r["ovn_sumD"], 0.5 / 4)          # from the open of the last bar but one (100.5) to the open of the second bar (101.0)
    a = get("spec", "LATE", "RV3", "ANY")
    assert a["n_grp"] == 1 and a["N"] >= 30
    assert get("spec", "LATE", "RV5", "ANY")["n_grp"] == 0
    assert get("spec", "LATE", "CTRL", "ANY")["n_grp"] == a["N"] - 1
    assert sum(x["n"] for x in hist if x["thr"] == 3 and x["window"] == "LATE" and x["basis"] == "spec") == 1
    h1 = [x for x in hist if x["thr"] == 3 and x["window"] == "LATE" and x["basis"] == "spec"][0]
    assert h1["bars_before_last"] == 4 and h1["tod_min"] == (E_S + 36 * 900) // 60
    # part A only: boundary before the session -> nothing
    rows2, _ = vs.part1_counts(t, o, h, l, c, D, tab, "X", int(t[sess["s"][30]]))
    assert sum(x["n_grp"] for x in rows2 if x["rule"] == "ANY" and x["group"] == "RV3") == 0
