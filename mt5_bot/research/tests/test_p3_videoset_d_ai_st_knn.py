# -*- coding: utf-8 -*-
"""Tests of the ai_st_knn rebuild: fast port == reference port on three real bar sets, META, source hash, non-empty signals, NaN at the start. Equality with the platform is NOT tested here."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_ai_st_knn as F  # noqa: E402
from research.p3_videoset_d import ref_ai_st_knn as R  # noqa: E402

N = 2500
SMALL = dict(learn_window=100, norm_window=80, stride=5, k=6, ma_len=10, rsi_len=8, signal_len=5, chop_len=7)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, N)
    f, r = F.compute(b), R.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
        assert len(f[k]) == len(b["t"])


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("kw", [dict(), {"use_pca": False}, {"ma_type": "THMA"}, {"sort_na": "first"}, {"na_not_equal": "ieee"}, {"warmup": "na"}, {"div0": "ieee"}])
def test_small_windows_all_switches(sym, tf, kw):
    """Small windows so that the vote runs on a few hundred bars; every switch and the non-default parameters."""
    b = H.real_bars(sym, tf, 700)
    f, r = F.compute(b, **SMALL, **kw), R.compute(b, **SMALL, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("mt", ["SMA", "EMA", "DEMA", "TEMA", "LSMA", "WMA", "HMA", "ZLSMA", "SMMA", "THMA"])
def test_all_ma_types(mt):
    b = H.real_bars("EURUSD", "D1", 500)
    f, r = F.compute(b, ma_type=mt, **SMALL), R.compute(b, ma_type=mt, **SMALL)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_signals_not_empty(sym, tf):
    """default windows need ~2000 bars of history before the features exist; small windows prove the vote and the gate produce signals on real bars."""
    f = F.compute(H.real_bars(sym, tf, 1500), **SMALL)
    for k in ["major_long", "major_short", "st_long_mark", "st_short_mark", "raw_long", "raw_short"]:
        assert np.asarray(f[k], dtype=bool).any(), k
    assert (f["prob_up"] > 0).any() and (f["prob_down"] > 0).any()
    d = F.compute(H.real_bars(sym, tf, N))
    assert np.asarray(d["st_long_mark"]).any() and np.asarray(d["st_short_mark"]).any()


def _hand(n=300, nan_first=5):
    rng = np.random.RandomState(7)
    c = 100 + np.cumsum(rng.randn(n))
    o = np.r_[c[0], c[:-1]] + rng.randn(n) * 0.1
    h = np.maximum(o, c) + np.abs(rng.randn(n)) * 0.5
    l = np.minimum(o, c) - np.abs(rng.randn(n)) * 0.5
    v = np.abs(rng.randn(n)) * 100 + 10
    for a in (o, v):
        a[:nan_first] = np.nan
    return {"t": np.arange(n, dtype=np.int64) * 3600, "o": o, "h": h, "l": l, "c": c, "v": v}


@pytest.mark.parametrize("n", [3, 12, 60, 400])
def test_start_up_na(n):
    """hand-made bars: short series (look-backs not filled) and a longer one; NaN in the unused open / volume columns at the start (NaN in h / l / c at the start is not compared: the base atr functions differ there)."""
    b = _hand(n=n)
    f, r = F.compute(b, **SMALL), R.compute(b, **SMALL)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isnan(F.compute(b, **SMALL)["pc1"][:3]).all()
