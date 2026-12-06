# -*- coding: utf-8 -*-
"""Tests of the ml_adaptive_st rebuild: fast port == reference port on three real bar sets, META, source hash, non-empty signals, NaN at the start. Equality with the platform is NOT tested here."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_ml_adaptive_st as F  # noqa: E402
from research.p3_videoset_d import ref_ml_adaptive_st as R  # noqa: E402

N = 2500


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, N)
    f, r = F.compute(b), R.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
        assert len(f[k]) == len(b["t"])


@pytest.mark.parametrize("kw", [{"window_na": "skip"}, {"min_skips_na": False}, {"train_len": 30, "atr_len": 5}])
def test_switches(kw):
    b = H.real_bars("XAUUSD", "H4", 800)
    f, r = F.compute(b, **kw), R.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_signals_not_empty(sym, tf):
    f = F.compute(H.real_bars(sym, tf, N))
    for k in ["buy", "sell", "vol_high_alert", "vol_mid_alert", "vol_low_alert"]:
        assert np.asarray(f[k], dtype=bool).any(), k
    assert (f["cluster"] >= 0).any() and (f["iterations"] > 0).any()


def _hand(n=300, nan_first=5, cols=("o", "h", "l", "c", "v")):
    rng = np.random.RandomState(7)
    c = 100 + np.cumsum(rng.randn(n))
    o = np.r_[c[0], c[:-1]] + rng.randn(n) * 0.1
    h = np.maximum(o, c) + np.abs(rng.randn(n)) * 0.5
    l = np.minimum(o, c) - np.abs(rng.randn(n)) * 0.5
    v = np.abs(rng.randn(n)) * 100 + 10
    d = {"t": np.arange(n, dtype=np.int64) * 3600, "o": o, "h": h, "l": l, "c": c, "v": v}
    for k in cols:
        d[k][:nan_first] = np.nan
    return d


@pytest.mark.parametrize("n,nan_first,cols", [(3, 0, ()), (50, 0, ()), (300, 0, ()), (300, 5, ("o", "v"))])
def test_start_up_na(n, nan_first, cols):
    # NaN in the unused columns o / v at the start: NaN in h / l / c at the start is not compared because the base atr functions (pine_ta vs pine_ref) differ there, see open points
    b = _hand(n=n, nan_first=nan_first, cols=cols)
    f, r = F.compute(b), R.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_na_start_is_na():
    f = F.compute(_hand(n=300, nan_first=0))
    assert np.isnan(f["atr"][:9]).all() and np.isfinite(f["atr"][9])
    assert (f["cluster"][:108] == -1).all() and f["cluster"][110] >= 0
    assert (f["dir_raw"][:1] == 1).all()
