import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_pattern_scan as F, ref_pattern_scan as R

PAT = ("pat_dt", "pat_tt", "pat_hs", "pat_wr", "pat_db", "pat_tb", "pat_ihs", "pat_wf")


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f, r = F.compute(b), R.compute(b)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_other_settings_agree(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    for kw in ({"tol_mode": "Percent"}, {"use_vol": True, "use_body": False}, {"pivot_ties": "both_strict", "show_piv": True},
               {"pivot_left": 3, "pivot_right": 2, "cooldown": 0, "min_rr": 0.1}, {"show_dt": False, "show_wedge": False}):
        f, r = F.compute(b, **kw), R.compute(b, **kw)
        for k in F.META["outputs"]:
            H.assert_nan_equal(f[k], r[k], "%s %s" % (kw, k))


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_signals_not_empty_and_consistent(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f = F.compute(b)
    assert f["bear_signal"].sum() > 0 and f["bull_signal"].sum() > 0
    assert (f["bear_signal"] == (f["pat_dt"] | f["pat_tt"] | f["pat_hs"] | f["pat_wr"])).all()
    # levels exist exactly on signal bars; bearish target below entry, below the stop; bullish mirrored
    be = np.isfinite(f["bear_entry"])
    assert (be == f["bear_signal"]).all()
    assert (np.isfinite(f["bull_entry"]) == f["bull_signal"]).all()
    assert (f["bear_target"][be] < f["bear_entry"][be]).all() and (f["bear_stop_adj"][be] > f["bear_stop"][be]).all()
    bu = np.isfinite(f["bull_entry"])
    assert (f["bull_target"][bu] > f["bull_entry"][bu]).all() and (f["bull_stop_adj"][bu] < f["bull_stop"][bu]).all()
    # the breakout bar closes beyond the entry level
    assert (b["c"][be] < f["bear_entry"][be]).all() and (b["c"][bu] > f["bull_entry"][bu]).all()
    # cooldown: two signal bars are never closer than the pause (10) unless on the same bar
    idx = np.flatnonzero(f["bear_signal"] | f["bull_signal"])
    assert (np.diff(idx) >= 10).all()
    # pattern_code is the first pattern in alert order
    any_pat = np.any([f[k] for k in PAT], axis=0)
    assert ((f["pattern_code"] > 0) == any_pat).all()


def test_hand_made_nan_start_and_double_bottom():
    # a hand-made path: two equal lows with a high between, then a breakout above the high; leading bars are too short for ATR / pivots
    px = [10, 9, 8, 7, 6, 5, 6, 7, 8, 9, 10, 11, 10, 9, 8, 7, 6, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]
    c = np.array(px, dtype=float)
    n = len(c)
    b = {"t": np.arange(n, dtype=np.int64) * 3600, "o": c - 0.3, "h": c + 0.5, "l": c - 0.5, "c": c, "v": np.full(n, 100.0)}
    f, r = F.compute(b, pivot_left=3, pivot_right=3, min_bars=3), R.compute(b, pivot_left=3, pivot_right=3, min_bars=3)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isnan(f["atr"][:13]).all() and np.isfinite(f["atr"][13])
    assert not f["bear_signal"][:13].any() and not f["bull_signal"][:13].any()
    assert f["pat_db"].any()
    i = int(np.flatnonzero(f["pat_db"])[0])
    assert f["bull_entry"][i] == b["h"][11] and f["bull_stop"][i] == b["l"][5] and f["pattern_code"][i] == 5
