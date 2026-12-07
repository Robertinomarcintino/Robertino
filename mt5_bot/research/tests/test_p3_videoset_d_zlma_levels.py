import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_zlma_levels as F, ref_zlma_levels as R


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
        # box edges are held between signals: the number of distinct tops is the number of signals with a finite ATR
        assert np.isfinite(f["box_top"][-1])
    assert all(v > 0 for v in tot.values()), tot


def test_show_levels_off():
    b = H.real_bars("EURUSD", "D1", 800)
    f, r = F.compute(b, show_levels=False), R.compute(b, show_levels=False)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isnan(f["box_top"]).all() and not f["retest_dn"].any() and f["signal_up"].any()


def _mk(c):
    n = len(c)
    return {"t": np.arange(n, dtype=np.int64) * 3600, "o": c.copy(), "h": c + 1, "l": c - 1, "c": c, "v": np.ones(n)}


def test_handmade_nan_start():
    # NaN on the first 4 bars. Keys that depend on the ATR are left out: on the first valid bar the previous close is na and the base functions
    # pine_ta.tr / pine_ref.tr treat that case differently (reported to the lead); the ATR itself is not part of this check.
    rng = np.random.RandomState(3)
    n = 80
    c = 100 + np.cumsum(rng.randn(n)) * 2
    c[:4] = np.nan
    b = _mk(c)
    f, r = F.compute(b, length=3, atr_len=5), R.compute(b, length=3, atr_len=5)
    for k in ("zlma", "ema", "zlma_dir", "ema_state", "signal_up", "signal_dn", "box_side"):
        H.assert_nan_equal(f[k], r[k], k)
    # proven EMA start-up (length 3): the first 3 non-empty closes are bars 4, 5, 6 -> ema first value on bar 6 = their plain average, then alpha = 2/4 = 0.5.
    # zlma = ema(c + (c - ema)): that source exists from bar 6 -> its ema (3 values on bars 6, 7, 8) first value on bar 8 = their plain average.
    assert np.isnan(f["ema"][:6]).all() and np.isfinite(f["ema"][6])
    assert np.isnan(f["zlma"][:8]).all() and np.isfinite(f["zlma"][8])
    e6 = (c[4] + c[5] + c[6]) / 3.0
    e7 = 0.5 * c[7] + 0.5 * e6
    e8 = 0.5 * c[8] + 0.5 * e7
    assert abs(f["ema"][6] - e6) < 1e-9 and abs(f["ema"][7] - e7) < 1e-9 and abs(f["ema"][8] - e8) < 1e-9
    s6, s7, s8 = 2 * c[6] - e6, 2 * c[7] - e7, 2 * c[8] - e8
    assert abs(f["zlma"][8] - (s6 + s7 + s8) / 3.0) < 1e-9


def test_handmade_box_values():
    rng = np.random.RandomState(3)
    n = 120
    c = 100 + np.cumsum(rng.randn(n)) * 2
    b = _mk(c)
    f, r = F.compute(b, length=3, atr_len=5), R.compute(b, length=3, atr_len=5)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    up = np.flatnonzero(f["signal_up"])
    assert len(up) > 0
    i = int(up[0])
    assert f["box_top"][i] == f["zlma"][i] and f["box_side"][i] == 1.0
    assert f["box_bottom"][i] == pytest.approx(f["zlma"][i] - f["atr_level"][i], nan_ok=True)
    nxt = np.flatnonzero(f["signal_up"] | f["signal_dn"])
    nxt = nxt[nxt > i]
    j = int(nxt[0]) if len(nxt) else n
    assert (f["box_side"][i:j] == 1.0).all()
    chk = f["signal_up"].astype(bool) | f["signal_dn"].astype(bool)
    ret = f["retest_dn"].astype(bool) | f["retest_up"].astype(bool)
    assert not (ret & (chk | np.r_[False, chk[:-1]])).any()
