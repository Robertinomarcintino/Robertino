import math

import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_nw_rqk as F, ref_nw_rqk as R


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("smooth", [False, True])
def test_fast_equals_reference(sym, tf, smooth):
    b = H.real_bars(sym, tf, 2500)
    f, r = F.compute(b, smooth_colors=smooth), R.compute(b, smooth_colors=smooth)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


def test_signals_not_empty():
    tot = {k: 0 for k, o in F.META["outputs"].items() if o["kind"] == "event"}
    for sym, tf in H.REAL_PAIRS:
        for sm in (False, True):
            f = F.compute(H.real_bars(sym, tf, 2500), smooth_colors=sm)
            for k in tot:
                tot[k] += int(np.asarray(f[k]).sum())
    assert all(v > 0 for v in tot.values()), tot


def test_start_bar_and_no_dependence_on_history_length():
    b = H.real_bars("EURUSD", "D1", 2500)
    f = F.compute(b)
    first = int(np.argmax(~np.isnan(f["yhat1"])))
    assert first == 26                                   # 1 (array size) + 25 (start bar): 27 terms need 26 earlier bars
    # a value does not change when the history in front of the window is cut (it only reads the last 27 bars)
    cut = {k: v[900:] for k, v in b.items()}
    g = F.compute(cut)
    H.assert_nan_equal(f["yhat1"][900 + 26:], g["yhat1"][26:], "yhat1 tail")


def test_handmade_nan_start_and_known_value():
    n = 60
    c = np.r_[np.full(5, np.nan), 100 + np.sin(np.arange(n - 5) / 3.0) * 5]
    b = {"t": np.arange(n, dtype=np.int64), "o": c, "h": c, "l": c, "c": c, "v": np.ones(n)}
    f, r = F.compute(b), R.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isnan(f["yhat1"][:31]).all() and np.isfinite(f["yhat1"][31])
    # flat series: the weighted average of equal values is that value
    c2 = np.full(40, 7.0)
    b2 = {"t": np.arange(40, dtype=np.int64), "o": c2, "h": c2, "l": c2, "c": c2, "v": np.ones(40)}
    g = F.compute(b2)
    assert g["yhat1"][30] == pytest.approx(7.0, abs=1e-12) and g["yhat2"][30] == pytest.approx(7.0, abs=1e-12)
    # value at bar 31 of the NaN-start series from the formula written out with numpy (27 terms, i = 0..26)
    i_ = np.arange(27)
    w = (1 + i_ ** 2 / (8.0 ** 2 * 2 * 8.0)) ** -8.0
    y = c[31 - i_]
    assert f["yhat1"][31] == pytest.approx((y * w).sum() / w.sum(), rel=1e-12)
