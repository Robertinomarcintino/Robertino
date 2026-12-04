# -*- coding: utf-8 -*-
"""Tests of s3aa (research/p3_backward): features use the decision bar and earlier only (twin series), labels use later bars only, a bar that contains both
barriers is not UP / DOWN, walk-forward fits never see labels that reach past the fit date, part B is read once after the freeze."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_bwd_numba")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from research.p3_backward import features as Fe  # noqa: E402
from research.p3_backward import cell as Ce  # noqa: E402


def synth(n=900, tf="D1", seed=3, start="2015-01-05"):
    rng = np.random.default_rng(seed)
    step = 86400 if tf == "D1" else 3600
    t0 = int(pd.Timestamp(start).timestamp())
    if tf == "D1":
        t = t0 + np.arange(n) * step
        t = t[pd.to_datetime(t, unit="s").dayofweek < 5][:n]
        n = len(t)
    else:
        t = t0 + np.arange(n) * step
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.2, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.5, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.5, n))
    v = rng.integers(100, 1000, n).astype(float)
    return pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": v})


@pytest.mark.parametrize("tf", ["D1", "H1"])
def test_features_twin_series(tf):
    """Features of bars 0..k are identical when everything after bar k is changed (and when the series ends at k)."""
    fr = synth(1500 if tf == "H1" else 900, tf)
    k = len(fr) - 300
    base = Fe.unit_features(fr, tf)["f"]
    tw = fr.copy()
    rng = np.random.default_rng(9)
    for col in ("open", "high", "low", "close"):
        tw.loc[k + 1:, col] = tw.loc[k + 1:, col].to_numpy() * rng.uniform(0.5, 1.5, len(tw) - k - 1)
    tw.loc[k + 1:, "tick_volume"] = 1.0
    twin = Fe.unit_features(tw, tf)["f"]
    cut = Fe.unit_features(fr.iloc[:k + 1].reset_index(drop=True), tf)["f"]
    assert set(base) == set(twin) == set(cut)
    for name in base:
        a, b, c_ = base[name][:k + 1], twin[name][:k + 1], cut[name][:k + 1]
        np.testing.assert_allclose(a, b, equal_nan=True, err_msg=name)
        np.testing.assert_allclose(a, c_, equal_nan=True, err_msg=name)
    # and the twin really differs after k (the test can fail)
    assert any(not np.allclose(base[n_][k + 1:], twin[n_][k + 1:], equal_nan=True) for n_ in base)


def test_feature_list_matches_programme():
    assert len(Fe.FEATURES["D1"]) == 37 and len(Fe.FEATURES["H1"]) == 37
    assert "usdx20" in Fe.FEATURES["D1"] and "usdx20" not in Fe.FEATURES["H1"]
    assert "hour_utc" in Fe.FEATURES["H1"] and "hour_utc" not in Fe.FEATURES["D1"]
    assert len(set(Fe.FEATURES["D1"])) == 37 and len(set(Fe.FEATURES["H1"])) == 37


def _bars(rows):
    a = np.array(rows, float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


def test_label_target_before_stop_is_up():
    # A = 1, decision bar 0, entry = open of bar 1 = 100: target 103, stop 99. bar 1 reaches 101.. bar 2 reaches 103, never 99
    o, h, l, c = _bars([[100, 100, 100, 100], [100, 101, 99.5, 100.5], [100.5, 103.2, 100.2, 103], [103, 103, 102, 102], [102, 102, 101, 101]])
    lab, reach = Fe.make_labels(o, h, l, c, np.ones(5), 3)
    assert lab[0] == Fe.UP and reach[0] == 3
    assert lab[1] != Fe.UNKNOWN and lab[2] == Fe.UNKNOWN     # bar 1 has three later bars; bar 2 has only two


def test_label_stop_first_is_not_up():
    o, h, l, c = _bars([[100, 100, 100, 100], [100, 100.5, 98.9, 99], [99, 104, 99, 103], [103, 103, 102, 102], [102, 102, 101, 101]])
    lab, _ = Fe.make_labels(o, h, l, c, np.ones(5), 3)
    assert lab[0] != Fe.UP


def test_label_bar_with_both_barriers_is_neither_up_nor_down():
    o, h, l, c = _bars([[100, 100, 100, 100], [100, 103.5, 98.5, 100], [100, 100, 100, 100], [100, 100, 100, 100], [100, 100, 100, 100]])
    lab, _ = Fe.make_labels(o, h, l, c, np.ones(5), 3)
    assert lab[0] == Fe.NONE                 # the bar holds +3A and -1A (UP side) and -3A is not reached; the DOWN side: -3A at 97 not reached


def test_label_down_mirror_and_both_barriers_down():
    o, h, l, c = _bars([[100, 100, 100, 100], [100, 100.5, 99.5, 99.7], [99.7, 99.8, 96.9, 97], [97, 97, 96, 96], [96, 96, 95, 95]])
    lab, _ = Fe.make_labels(o, h, l, c, np.ones(5), 3)
    assert lab[0] == Fe.DOWN
    o, h, l, c = _bars([[100, 100, 100, 100], [100, 101.5, 96.5, 100], [100, 100, 100, 100], [100, 100, 100, 100], [100, 100, 100, 100]])
    lab, _ = Fe.make_labels(o, h, l, c, np.ones(5), 3)
    assert lab[0] == Fe.NONE                 # bar 1 contains -3A and +1A: not DOWN; it holds +3A? no (101.5 < 103): not UP either


def test_label_uses_only_later_bars_and_window():
    fr = synth(600, "D1", seed=5)
    A = Fe.atr(fr["high"].to_numpy(), fr["low"].to_numpy(), fr["close"].to_numpy(), 14)
    o, h, l, c = (fr[k].to_numpy() for k in ("open", "high", "low", "close"))
    lab, reach = Fe.make_labels(o, h, l, c, A, 5)
    i = 300
    # changing bars at or before i (except A[i], kept fixed) or after i+5 leaves the label unchanged
    o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
    h2[:i + 1] *= 1.7
    l2[:i + 1] *= 0.4
    h2[i + 6:] *= 3.0
    l2[i + 6:] *= 0.1
    lab2, _ = Fe.make_labels(o2, h2, l2, c2, A, 5)
    assert lab2[i] == lab[i] and reach[i] == i + 5
    # the last 5 bars have no label
    assert (lab[-5:] == Fe.UNKNOWN).all() and (reach[-5:] == -1).all()


def test_label_classes_exclusive_on_random_data():
    fr = synth(3000, "H1", seed=11)
    A = Fe.atr(fr["high"].to_numpy(), fr["low"].to_numpy(), fr["close"].to_numpy(), 14)
    lab, _ = Fe.make_labels(*(fr[k].to_numpy() for k in ("open", "high", "low", "close")), A, 24)
    k = lab >= 0
    assert set(np.unique(lab[k])) <= {0, 1, 2} and (lab[k] == 1).any() and (lab[k] == 2).any()


def test_part_b_guard():
    arrs = {"x": np.arange(10)}
    t = np.arange(10)
    a, g = Ce.split_guard(arrs, t, 6)
    assert len(a["x"]) == 6
    with pytest.raises(RuntimeError):
        g.take()                              # before the freeze
    g.freeze()
    b = g.take()
    assert len(b["x"]) == 4
    with pytest.raises(RuntimeError):
        g.take()                              # once only


def test_other5_uses_no_future_bar():
    from research.p3_search2 import conv as V
    units = []
    for s, sd in (("A", 1), ("B", 2), ("C", 3)):
        fr = synth(1500, "H1", seed=sd)
        n = len(fr)
        units.append(V.Unit(s, "H1", fr["time"].to_numpy(np.int64), fr["open"].to_numpy(), fr["high"].to_numpy(), fr["low"].to_numpy(), fr["close"].to_numpy(),
                            np.ones(n), np.zeros(n), np.ones(n, bool), 0.0, True, 0, fr))
    cell = {"cdef": {"tf": "H1"}, "units": units}
    base = Ce.build_arrays(cell)
    k = 1200
    fr2 = units[1].frame.copy()
    for col in ("open", "high", "low", "close"):
        fr2.loc[k + 1:, col] = fr2.loc[k + 1:, col] * 1.3
    units2 = list(units)
    units2[1] = V.Unit("B", "H1", units[1].t, fr2["open"].to_numpy(), fr2["high"].to_numpy(), fr2["low"].to_numpy(), fr2["close"].to_numpy(), np.ones(len(fr2)), np.zeros(len(fr2)),
                       np.ones(len(fr2), bool), 0.0, True, 0, fr2)
    chg = Ce.build_arrays({"cdef": {"tf": "H1"}, "units": units2})
    j = base["names"].index("other5")
    for ii in range(3):
        m = (base["inst"] == ii) & (base["t"] <= units[0].t[k])
        np.testing.assert_allclose(base["X"][m, j], chg["X"][m, j], equal_nan=True)
    m = (base["inst"] == 0) & (base["t"] > units[0].t[k])
    assert not np.allclose(base["X"][m, j], chg["X"][m, j], equal_nan=True)


# ------------------------------------------------------------------------------------------ part 2
from research.p3_backward import part2 as P2  # noqa: E402


def synth_rows(n_inst=3, per=2600, h=5, seed=11, start="2010-01-04"):
    """Rows of a fake cell: D1-like times, random features (some informative), labels with reach = row + h."""
    rng = np.random.default_rng(seed)
    ts = []
    t0 = int(pd.Timestamp(start).timestamp())
    for ii in range(n_inst):
        ts.append(t0 + np.arange(per) * 86400)
    t = np.concatenate(ts)
    inst = np.repeat(np.arange(n_inst), per).astype(np.int16)
    X = rng.normal(size=(len(t), 6)).astype(np.float32)
    y = (X[:, 0] + 0.5 * rng.normal(size=len(t)) > 1.2)
    lab = np.where(y, 1, 0).astype(np.int8)
    reach = t + h * 86400
    last = np.concatenate([np.arange(per) >= per - h for _ in range(n_inst)])
    lab[last] = -1
    reach[last] = -1
    loc = np.tile(np.arange(per), n_inst)
    return {"X": X, "lab": lab, "reach_t": reach, "t": t, "inst": inst, "valid": lab >= 0, "featok": np.ones(len(t), bool), "loc": loc, "F_final": 0}


def test_fit_dates_rules():
    t0 = int(pd.Timestamp("2000-01-03").timestamp())
    bnd = int(pd.Timestamp("2013-01-01").timestamp())
    d, rule = P2.fit_dates(t0, bnd)
    assert "text rule" in rule
    assert pd.Timestamp(d[0], unit="s") == pd.Timestamp("2004-01-01")                 # max(3 y, 30% of 13 y = 3.9 y) -> next 1 Jan
    assert all(pd.Timestamp(x, unit="s").month == 1 and pd.Timestamp(x, unit="s").day == 1 for x in d) and d[-1] < bnd and len(d) == 9
    t1 = int(pd.Timestamp("2016-01-04").timestamp())
    bnd2 = int(pd.Timestamp("2020-01-01").timestamp())
    d2, rule2 = P2.fit_dates(t1, bnd2)
    assert "D-070" in rule2
    # 12 months after 2016-01-04 is 2017-01-04: the first half-year end on or after it is 2017-07-01 (checked in the next test)


def test_fit_dates_short_rule_first_date():
    t1 = int(pd.Timestamp("2016-01-04").timestamp())
    d2, _ = P2.fit_dates(t1, int(pd.Timestamp("2020-01-01").timestamp()))
    assert pd.Timestamp(d2[0], unit="s") == pd.Timestamp("2017-07-01")
    assert [pd.Timestamp(x, unit="s").month for x in d2] == [7, 1, 7, 1, 7]


def test_training_rows_never_reach_past_fit_date():
    A = synth_rows()
    for F in (int(pd.Timestamp(x).timestamp()) for x in ("2012-01-01", "2013-07-01", "2015-01-01")):
        m = P2.training_mask(A, F, np.ones(3, bool))
        assert m.sum() > 0
        assert (A["reach_t"][m] < F).all() and (A["t"][m] < F).all()
        # the last h bars before F have labels that reach F or later: they must be out
        late = (A["t"] < F) & (A["reach_t"] >= F)
        assert late.any() and not (m & late).any()


def test_fifth_limits_use_bars_before_fit_date_only():
    A = synth_rows()
    F = int(pd.Timestamp("2013-01-01").timestamp())
    l1 = P2.limits_at(A["X"], A["inst"], A["t"], F, 3, A["featok"])
    X2 = A["X"].copy()
    X2[A["t"] >= F] = 1000.0 * np.random.default_rng(1).normal(size=(int((A["t"] >= F).sum()), 6)).astype(np.float32)
    l2 = P2.limits_at(X2, A["inst"], A["t"], F, 3, A["featok"])
    for a, b in zip(l1, l2):
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x, y)
    l3 = P2.limits_at(A["X"], A["inst"], A["t"], int(pd.Timestamp("2010-03-01").timestamp()), 3, A["featok"])
    assert l3[0] is None                                   # fewer than 100 bars before F: no limits, the instrument is not used
    l4 = P2.limits_at(A["X"], A["inst"], A["t"], int(pd.Timestamp("2010-07-01").timestamp()), 3, A["featok"])
    assert l4[0] is not None


@pytest.mark.parametrize("kind", ["L", "G"])
def test_walk_forward_predictions_do_not_see_later_labels_or_features(kind):
    A = synth_rows()
    bnd = int(pd.Timestamp("2016-01-01").timestamp())
    fd = [int(pd.Timestamp(x).timestamp()) for x in ("2013-01-01", "2014-01-01", "2015-01-01")]
    Aa = {k: (v[A["t"] < bnd] if isinstance(v, np.ndarray) else v) for k, v in A.items()}
    w1 = P2.walk_forward(Aa, fd, bnd, kind, 1, 3)
    # scramble every label whose window ends at or after the second fit date, and all features after the second block
    B = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in Aa.items()}
    late = B["reach_t"] >= fd[1]
    B["lab"][late & B["valid"]] = np.random.default_rng(5).integers(0, 2, int((late & B["valid"]).sum())).astype(np.int8)
    after = B["t"] >= fd[2]
    B["X"][after] = np.random.default_rng(6).normal(size=(int(after.sum()), 6)).astype(np.float32) * 50
    w2 = P2.walk_forward(B, fd, bnd, kind, 1, 3)
    first = Aa["t"][w1["rows"]] < fd[1]
    first2 = B["t"][w2["rows"]] < fd[1]
    assert first.sum() == first2.sum() > 0
    np.testing.assert_allclose(w1["preds"][first], w2["preds"][first2], rtol=0, atol=1e-12)
    second = (Aa["t"][w1["rows"]] >= fd[1]) & (Aa["t"][w1["rows"]] < fd[2])
    second2 = (B["t"][w2["rows"]] >= fd[1]) & (B["t"][w2["rows"]] < fd[2])
    assert second.sum() == second2.sum()
    np.testing.assert_allclose(w1["preds"][second], w2["preds"][second2], rtol=0, atol=1e-12)
    third = Aa["t"][w1["rows"]] >= fd[2]                              # sensitivity of the test: the block that is allowed to see the scrambled data does change
    third2 = B["t"][w2["rows"]] >= fd[2]
    assert not np.allclose(w1["preds"][third], w2["preds"][third2])


def test_thresholds_from_strictly_earlier_predictions_match_brute_force():
    rng = np.random.default_rng(2)
    m = 2500
    tt = np.sort(rng.integers(0, 900, m)).astype(np.int64)            # many ties in time
    p = rng.random(m)
    th = P2.earlier_thresholds(tt, p, (95, 99), 1000)
    for r in (0, 500, 1200, 1999, 2499):
        e = p[tt < tt[r]]
        if len(e) < 1000:
            assert np.isnan(th[r]).all()
        else:
            s = np.sort(e)
            assert th[r, 0] == s[(95 * len(s) + 99) // 100 - 1] and th[r, 1] == s[(99 * len(s) + 99) // 100 - 1]
    # a prediction never enters its own threshold or one of its own time
    same = tt == tt[1500]
    assert (th[same, 0] == th[same, 0][0]).all()
    p2 = p.copy()
    p2[1500:] = 5.0                                                    # change this and later predictions: thresholds up to bar time tt[1500] must not change
    th2 = P2.earlier_thresholds(tt, p2, (95, 99), 1000)
    before = tt <= tt[1500]
    first_same = np.nonzero(same)[0][0]
    np.testing.assert_array_equal(th[:first_same + 0], th2[:first_same + 0])
    assert P2.percentile_nearest(np.arange(1, 101, dtype=float), 95) == 95.0


def test_process_cell_freezes_before_part_b_and_part_b_read_once():
    A = synth_rows()
    bnd = int(pd.Timestamp("2016-01-01").timestamp())
    inA = A["t"] < bnd
    Aa = {k: (v[inA] if isinstance(v, np.ndarray) else v) for k, v in A.items()}
    Bb = {k: v[~inA] for k, v in A.items() if isinstance(v, np.ndarray)}
    events = []

    class Rec(Ce.PartBGuard):
        def freeze(self):
            events.append("freeze")
            super().freeze()

        def take(self):
            events.append("take")
            return super().take()

    g = Rec(Bb)
    fd = [int(pd.Timestamp(x).timestamp()) for x in ("2013-01-01", "2014-01-01", "2015-01-01")]
    out = P2.process_cell(Aa, g, fd, bnd, 3, ["a", "b", "c", "d", "e", "f"])
    assert events == ["freeze", "take"]
    with pytest.raises(RuntimeError):
        g.take()
    assert set(out["wf"]) == {("L", "long"), ("L", "short"), ("G", "long"), ("G", "short")}
    assert len(out["predB"][("L", "long")][1]) > 0


def mk_unit(o, h, l, c, sp=0.0, comm=0.0):
    from research.p3_backward import sim2
    n = len(o)

    class U:
        pass
    u = U()
    u.symbol, u.t = "ZZTEST", np.arange(n, dtype=np.int64) * 86400 + 1_400_000_000
    u.o, u.h, u.l, u.c = (np.asarray(x, float) for x in (o, h, l, c))
    u.sp, u.ok, u.comm = np.full(n, sp), np.ones(n, bool), comm
    return sim2.SimUnit(u, np.full(n, 2.0)), sim2


def test_trade_rule_target_stop_time_and_both_barriers():
    n = 30
    base = np.full(n, 100.0)
    # signal at bar 5, entry open of bar 6 = 100, A = 2: stop 98, target 106
    o, c = base.copy(), base.copy()
    h, l = base + 0.5, base - 0.5
    h2 = h.copy(); h2[8] = 106.5                                        # target in bar 8
    su, sim2 = mk_unit(o, h2, l, c)
    r = sim2.run_unit(su, np.array([5]), 1, 5)
    assert len(r["r"]) == 1 and abs(r["r"][0] - 3.0) < 1e-9 and r["i_ent"][0] == 6 and r["i_exit"][0] == 8
    l2 = l.copy(); l2[7] = 97.5                                         # stop in bar 7
    su, _ = mk_unit(o, h, l2, c)
    r = sim2.run_unit(su, np.array([5]), 1, 5)
    assert abs(r["r"][0] + 1.0) < 1e-9 and r["i_exit"][0] == 7
    l3, h3 = l.copy(), h.copy(); l3[7] = 97.5; h3[7] = 106.5            # both barriers in one bar: stop first, never a win
    su, _ = mk_unit(o, h3, l3, c)
    r = sim2.run_unit(su, np.array([5]), 1, 5)
    assert abs(r["r"][0] + 1.0) < 1e-9
    c4 = c.copy(); c4[10] = 101.0                                       # time exit at the close of bar i + 5 = 10
    su, _ = mk_unit(o, h, l, c4)
    r = sim2.run_unit(su, np.array([5]), 1, 5)
    assert r["i_exit"][0] == 10 and abs(r["r"][0] - 0.5) < 1e-9
    # a second signal while the first position is open is not traded (one position at a time)
    r = sim2.run_unit(su, np.array([5, 7]), 1, 5)
    assert len(r["r"]) == 1
    # short side mirrors
    l5 = l.copy(); l5[8] = 93.5
    su, _ = mk_unit(o, h, l5, c)
    r = sim2.run_unit(su, np.array([5]), -1, 5)
    assert abs(r["r"][0] - 3.0) < 1e-9
