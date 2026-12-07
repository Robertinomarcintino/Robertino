import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_cm_slingshot as F, ref_cm_slingshot as R


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f, r = F.compute(b), R.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


def test_signals_not_empty():
    tot = {k: 0 for k, o in F.META["outputs"].items() if o["kind"] == "event"}
    for sym, tf in H.REAL_PAIRS:
        f = F.compute(H.real_bars(sym, tf, 2500))
        for k in tot:
            tot[k] += int(np.asarray(f[k]).sum())
    assert all(v > 0 for v in tot.values()), tot


def test_handmade_nan_start():
    n = 12
    c = np.array([np.nan, np.nan, 10, 10, 10, 11, 12, 11, 9, 8, 9, 12], float)
    b = {"t": np.arange(n, dtype=np.int64) * 86400, "o": c.copy(), "h": c + 1, "l": c - 1, "c": c, "v": np.ones(n)}
    f, r = F.compute(b, slow_len=4, fast_len=2), R.compute(b, slow_len=4, fast_len=2)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    # proven EMA start-up: empty until n values exist, first value = plain average of the first n values (the two empty bars are not values).
    # fast (2): values on bars 2, 3 -> first value on bar 3 = (10+10)/2 = 10; bar 4 = 10; bar 5 = 2/3*11 + 1/3*10 = 32/3 = 10.667.
    # slow (4): values on bars 2..5 -> first value on bar 5 = (10+10+10+11)/4 = 10.25.
    assert np.isnan(f["ema_fast"][:3]).all() and not np.isnan(f["ema_fast"][3])
    assert f["ema_fast"][3] == 10.0 and f["ema_fast"][4] == 10.0 and abs(f["ema_fast"][5] - 32.0 / 3.0) < 1e-12
    assert np.isnan(f["ema_slow"][:5]).all() and f["ema_slow"][5] == 10.25
    assert (f["trend"][:5] == 0).all() and f["trend"][5] == 1
    assert not f["entry_up"][:5].any() and not f["pullback_up"][:5].any()
    # bar 5: fast EMA (2) = 10.667 > slow EMA (4) = 10.25, previous close 10 < current fast, close 11 > fast: conservative long entry (the previous close is compared with the CURRENT fast EMA)
    assert f["entry_up"][5] and not f["pullback_up"][5]
    assert f["letter_b_level"][5] == 8.0   # low - true range, true range = max(2, |12-10|, |10-10|) = 2
