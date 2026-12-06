import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_pro_scalper as F, ref_pro_scalper as R


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f, r = F.compute(b), R.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_other_modes_agree(sym, tf):
    b = H.real_bars(sym, tf, 1500)
    for kw in ({"momentum_mode": "Fisher RSI"}, {"momentum_mode": "Williams %R", "use_latching": False},
               {"use_ai": True, "use_hysteresis": False}, {"use_macd_filter": True, "use_pinbar_filter": True, "use_dynamic_w": False},
               {"ai_smoothing": False, "use_ai": True}):
        f, r = F.compute(b, **kw), R.compute(b, **kw)
        # the AI bias is a difference of two regression values, so the two implementations of linreg differ by float noise there (about 1e-12 absolute)
        tol = 1e-8 if kw.get("use_ai") else 1e-12
        for k in F.META["outputs"]:
            if kw.get("use_ai") and k in ("ai_bias", "adj_upper", "adj_lower", "dyn_upper", "dyn_lower"):
                H.assert_nan_equal(f[k], r[k], "%s %s" % (kw, k), rtol=tol, atol=tol)
            elif kw.get("use_ai") and k in ("signal_code", "state_code", "active_mask") or k.startswith(("cond_", "lat_", "imm_", "strong_", "early_")) or k in ("signal_side",):
                H.assert_nan_equal(f[k], r[k], "%s %s" % (kw, k))
            else:
                H.assert_nan_equal(f[k], r[k], "%s %s" % (kw, k), rtol=tol, atol=tol)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_signals_not_empty(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f = F.compute(b)
    assert f["cond_strong_buy"].sum() > 0 and f["cond_strong_sell"].sum() > 0
    assert f["lat_early_buy"].sum() > 0 and f["lat_strong_sell"].sum() > 0
    assert np.isfinite(f["osc"]).all() and f["osc"].std() > 0
    assert np.isfinite(f["signal_side"]).all()


def test_htf_not_ported():
    b = H.real_bars("EURUSD", "D1", 300)
    with pytest.raises(NotImplementedError):
        F.compute(b, use_htf=True)
    with pytest.raises(NotImplementedError):
        R.compute(b, use_htf=True)


def test_startup_nan_hand_made():
    n = 80
    t = np.arange(n, dtype=np.int64) * 3600
    c = 100.0 + np.cumsum(np.sin(np.arange(n) * 0.37) + 0.1)
    b = {"t": t, "o": c - 0.2, "h": c + 0.5, "l": c - 0.6, "c": c, "v": np.full(n, 10.0) + np.arange(n) % 7}
    f, r = F.compute(b), R.compute(b)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    # leading values: oscillator exists from bar 0 as zero, ADX only from bar 27, thresholds from bar 49, momentum from bar 27
    assert f["osc"][0] == 0.0
    assert np.isnan(f["adx"][:27]).all() and np.isfinite(f["adx"][27])
    assert np.isnan(f["dyn_upper"][:49]).all() and np.isfinite(f["dyn_upper"][49])
    assert np.isnan(f["momentum"][:27]).all() and np.isfinite(f["momentum"][27])
    assert (f["vol_norm"][:49] == 0.0).all()
    assert not f["cond_strong_buy"][:27].any()
