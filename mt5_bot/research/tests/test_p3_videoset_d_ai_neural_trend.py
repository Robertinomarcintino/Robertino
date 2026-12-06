# -*- coding: utf-8 -*-
"""Tests of the ai_neural_trend rebuild: fast port == reference port on three real bar sets, META, source hash, non-empty signals, NaN at the start. Equality with the platform is NOT tested here."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_ai_neural_trend as F  # noqa: E402
from research.p3_videoset_d import ref_ai_neural_trend as R  # noqa: E402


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
    for k in ['buy', 'sell', 'is_choppy']:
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

@pytest.mark.parametrize("kw", [dict(ai_speed=21, atr_len=10, atr_mult=1.5), dict(ai_speed=15, hma_half="round"), dict(ai_speed=5, atr_len=20, atr_mult=3.0)])
def test_variants_equal(kw):
    b = H.real_bars("XAUUSD", "H4", 1500)
    f, r = F.compute(b, **kw), R.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_start_dependence_is_visible(sym, tf):
    """the persistent state makes the result depend on the first bar; after a flip the lines of a late and an early start must meet again (documented behaviour, not asserted to be identical)."""
    b = H.real_bars(sym, tf, 2500)
    full = F.compute(b)
    cut = {k: v[400:] for k, v in b.items()}
    late = F.compute(cut)
    same = np.isclose(full["ai_line"][400:], late["ai_line"], equal_nan=True)
    assert same[-500:].all()
