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
