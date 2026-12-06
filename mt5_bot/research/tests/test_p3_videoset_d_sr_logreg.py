# -*- coding: utf-8 -*-
"""sr_logreg: fast port == reference port on the three real pairs, META, source hash, content, hand-made case with NaN at the start. Engineering only."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_sr_logreg as F  # noqa: E402
from research.p3_videoset_d import ref_sr_logreg as RF  # noqa: E402

N = 2500


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, N)
    f, r = F.compute(b), RF.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_content(sym, tf):
    f = F.compute(H.real_bars(sym, tf, N))
    for k in ("sup_new", "res_new", "res_retest", "sup_break", "res_break"):
        assert np.asarray(f[k]).any(), k
    assert np.isfinite(f["sup_prob"]).any() and np.isfinite(f["res_near"]).any()
    ok = f["sup_score_all"][np.isfinite(f["sup_score_all"])]
    assert ((ok > 0) & (ok < 1)).all()
    # near is never farther from the far one in the wrong direction
    m = np.isfinite(f["sup_near"])
    assert (f["sup_near"][m] >= f["sup_far"][m]).all()
    m = np.isfinite(f["res_near"])
    assert (f["res_near"][m] <= f["res_far"][m]).all()


def test_support_retest_somewhere():
    tot = sum(int(F.compute(H.real_bars(s, t, N))["sup_retest"].sum()) for s, t in H.REAL_PAIRS)
    assert tot > 0


def test_non_default_params_agree():
    b = H.real_bars("EURUSD", "D1", 1200)
    kw = dict(pivot_len=8, target_respects=2, prob_threshold=0.6, retest_cooldown=1, lr=0.02)
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def _hand(nan_start):
    rng = np.random.default_rng(3)
    n = 400
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = c + rng.normal(0, 0.5, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.5, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.5, n))
    b = {"t": np.arange(n, dtype=np.int64) * 60, "o": o, "h": h, "l": l, "c": c, "v": np.ones(n)}
    if nan_start:
        for k in ("o", "h", "l", "c"):
            b[k][:5] = np.nan
    return b


@pytest.mark.parametrize("nan_start", [False, True])
def test_hand_made(nan_start):
    b = _hand(nan_start)
    f, r = F.compute(b), RF.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isfinite(f["pivot_high"]).any()
    assert not np.isfinite(f["pivot_high"][:28]).any()


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)
