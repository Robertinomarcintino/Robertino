# -*- coding: utf-8 -*-
"""Tests of the ml_nn_engine rebuild: fast port == reference port on three real bar sets (also non-daily ones with the daily refusal switched off), META, source hash, non-empty signals, NaN at
the start, the refusal. Equality with the platform is NOT tested here."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_ml_nn_engine as F  # noqa: E402
from research.p3_videoset_d import ref_ml_nn_engine as R  # noqa: E402

N = 2500


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, N)
    f, r = F.compute(b, enforce_daily=False), R.compute(b, enforce_daily=False)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
        assert len(f[k]) == len(b["t"])


@pytest.mark.parametrize("kw", [{"response": "Fast", "selectivity": "Responsive"}, {"response": "Smooth", "selectivity": "Selective"}, {"mintick": 0.5, "cost_pct": 0.3},
                                {"audit_start_ms": 1500000000000}])
def test_options(kw):
    b = H.real_bars("XAUUSD", "H4", 1500)
    f, r = F.compute(b, enforce_daily=False, **kw), R.compute(b, enforce_daily=False, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_daily_refusal_and_inference():
    d = H.real_bars("EURUSD", "D1", 400)
    F.compute(d)                                            # daily: runs with the published default
    R.compute(d)
    for mod in (F, R):
        with pytest.raises(RuntimeError):
            mod.compute(H.real_bars("XAUUSD", "H4", 400))
        with pytest.raises(RuntimeError):
            mod.compute(H.real_bars("NAS100", "H1", 400))
        mod.compute(H.real_bars("NAS100", "H1", 400), enforce_daily=False)
        mod.compute(H.real_bars("NAS100", "H1", 400), is_daily=True)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_signals_not_empty(sym, tf):
    f = F.compute(H.real_bars(sym, tf, N), enforce_daily=False)
    assert f["cash_exit"].any() and f["long_entry"].any()
    assert f["raw_entry"].any() and f["raw_exit"].any()
    assert (f["resolved_samples"] > 0).any() and np.isfinite(f["bull_prob"]).any()
    assert set(np.unique(f["model_long"])) == {0.0, 1.0}


def _hand(n=400, nan_first=5):
    rng = np.random.RandomState(7)
    c = 100 + np.cumsum(rng.randn(n))
    o = np.r_[c[0], c[:-1]] + rng.randn(n) * 0.1
    h = np.maximum(o, c) + np.abs(rng.randn(n)) * 0.5
    l = np.minimum(o, c) - np.abs(rng.randn(n)) * 0.5
    v = np.abs(rng.randn(n)) * 100 + 10
    d = {"t": 1420000000 + np.arange(n, dtype=np.int64) * 86400, "o": o, "h": h, "l": l, "c": c, "v": v}
    d["v"][:nan_first] = np.nan
    return d


@pytest.mark.parametrize("n", [3, 15, 120, 400])
def test_start_up_na(n):
    """hand-made daily bars; NaN volume on the first 5 bars (the script treats na volume as 1)."""
    b = _hand(n=n)
    f, r = F.compute(b), R.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert (f["model_long"][:5] == 1.0).all()                       # the position state starts long
    assert (f["neural_out"][:14] == 0.0).all()                       # features not ready: output 0.0
