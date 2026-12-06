# -*- coding: utf-8 -*-
"""Tests of the hull_suite rebuild: fast port == reference port on three real bar sets, META, source hash, non-empty signals, NaN at the start. Equality with the platform is NOT tested here."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_hull_suite as F  # noqa: E402
from research.p3_videoset_d import ref_hull_suite as R  # noqa: E402


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f, r = F.compute(b), R.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
        assert len(f[k]) == len(b["t"])


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_signals_not_empty(sym, tf):
    f = F.compute(H.real_bars(sym, tf, 2500))
    for k in ['up', 'down']:
        assert np.asarray(f[k], dtype=float)[~np.isnan(np.asarray(f[k], dtype=float))].any(), k


def _hand(n=300, nan_first=5):
    rng = np.random.RandomState(7)
    c = 100 + np.cumsum(rng.randn(n))
    o = np.r_[c[0], c[:-1]] + rng.randn(n) * 0.1
    h = np.maximum(o, c) + np.abs(rng.randn(n)) * 0.5
    l = np.minimum(o, c) - np.abs(rng.randn(n)) * 0.5
    v = np.abs(rng.randn(n)) * 100 + 10
    for a in (o, h, l, c, v):
        a[:nan_first] = np.nan
    return {"t": np.arange(n, dtype=np.int64) * 3600, "o": o, "h": h, "l": l, "c": c, "v": v}


@pytest.mark.parametrize("n", [3, 8, 300])
def test_start_up_na(n):
    """hand-made bars: every indicator value is na while its look-back is not filled (n=3, 8), then defined (n=300)."""
    b = _hand(n=n, nan_first=0)
    f, r = F.compute(b), R.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_leading_nan_bars():
    b = _hand(n=300, nan_first=5)
    f, r = F.compute(b), R.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)

@pytest.mark.parametrize("mode", ["Hma", "Thma", "Ehma"])
@pytest.mark.parametrize("frac", ["floor", "round"])
@pytest.mark.parametrize("length", [21, 55, 34])
def test_every_variant_equal(mode, frac, length):
    b = H.real_bars("XAUUSD", "H4", 1200)
    f, r = F.compute(b, mode=mode, frac_len=frac, length=length), R.compute(b, mode=mode, frac_len=frac, length=length)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isfinite(f["mhull"][-1])


def test_length_multiplier_and_source():
    b = H.real_bars("EURUSD", "D1", 800)
    f, r = F.compute(b, src="hl2", length=30, length_mult=1.5), R.compute(b, src="hl2", length=30, length_mult=1.5)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_higher_bar_size_not_implemented():
    b = _hand(n=80, nan_first=0)
    for M in (F, R):
        with pytest.raises(NotImplementedError):
            M.compute(b, use_htf=True)


def test_classic_hull_equals_base_hma_for_even_length():
    """for an even length the source formula is the base Hull average (no fractional length involved)."""
    from research.p3_videoset_d import pine_ta as T
    b = H.real_bars("EURUSD", "D1", 600)
    f = F.compute(b, length=20)
    H.assert_nan_equal(f["mhull"], T.hma(b["c"], 20), "hma")
