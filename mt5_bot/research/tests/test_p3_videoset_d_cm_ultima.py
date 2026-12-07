import itertools

import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_cm_ultima as F, ref_cm_ultima as R, pine_ta as ta

SMOOTHING = 2


def _near(a, b, rel=1e-12):
    """True where a and b are equal up to rounding but not bit-identical (a bit-identical pair is decided the same way by both ports)."""
    with np.errstate(invalid="ignore"):
        return (np.abs(a - b) <= rel * np.maximum(np.abs(a), np.abs(b))) & (a != b)


def compare(f, r, b, smoothing=2, tag=""):
    """Equality of every key. Two readings of the SAME formula may differ in the last bit of a moving average (summation order), which flips a comparison of two mathematically equal numbers
    (>=, <, crossing through a level). Those bars are listed (and must be rare), everything else must be equal."""
    o, c = b["o"], b["c"]

    def lag(x, k):
        return np.r_[np.full(k, np.nan), x[:-k]]

    masks = {"dir": np.zeros(len(c), bool), "p1": np.zeros(len(c), bool), "p2": np.zeros(len(c), bool), "x": np.zeros(len(c), bool)}
    for src in (f, r):
        ma1, ma2 = src["ma1"], src["ma2"]
        masks["dir"] |= _near(ma1, lag(ma1, smoothing))
        masks["p1"] |= _near(o, ma1) | _near(c, ma1)
        masks["p2"] |= _near(o, ma2) | _near(c, ma2)
        masks["x"] |= _near(ma1, ma2) | lag(_near(ma1, ma2), 1).astype(bool)
    mask_for = {"ma_dir": "dir", "ma1_color": "dir", "ma2_color": "dir", "price_cross_up_1": "p1", "price_cross_dn_1": "p1", "price_cross_up_2": "p2", "price_cross_dn_2": "p2",
                "ma_cross": "x", "ma_cross_level": "x"}
    n_tie = 0
    for k in F.META["outputs"]:
        a, bb = np.asarray(f[k], float), np.asarray(r[k], float)
        mk = mask_for.get(k)
        if mk is None:
            H.assert_nan_equal(a, bb, k + tag)
        else:
            m = masks[mk]
            n_tie += int(m.sum())
            H.assert_nan_equal(np.where(m, 0.0, a), np.where(m, 0.0, bb), k + tag)
    assert n_tie <= 0.002 * len(c) * len(mask_for), n_tie


COMBOS = [(a, b) for a, b in itertools.product(range(1, 9), range(1, 9)) if a == b or (a, b) in [(1, 2), (2, 7), (4, 8), (5, 3), (7, 1), (8, 6)]]


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("t1,t2", COMBOS)
def test_fast_equals_reference(sym, tf, t1, t2):
    b = H.real_bars(sym, tf, 1500)
    f, r = F.compute(b, ma_type=t1, ma_type2=t2), R.compute(b, ma_type=t1, ma_type2=t2)
    assert set(f) >= set(F.META["outputs"])
    compare(f, r, b, tag=" %d/%d" % (t1, t2))


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_default_full_length_and_options(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    for kw in ({}, {"cross_tie": "strict"}, {"colour_by_direction": False, "colour_by_direction2": False}, {"length": 21, "length2": 55, "ma_type": 4, "ma_type2": 4}, {"half": "round", "length": 21, "ma_type": 4}):
        f, r = F.compute(b, **kw), R.compute(b, **kw)
        compare(f, r, b, smoothing=2, tag=" %s" % kw)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


def test_other_timeframe_not_ported():
    b = H.real_bars("EURUSD", "D1", 100)
    with pytest.raises(NotImplementedError):
        F.compute(b, use_current_res=False)
    with pytest.raises(NotImplementedError):
        R.compute(b, use_current_res=False)


def test_signals_not_empty():
    tot = {k: 0 for k, o in F.META["outputs"].items() if o["kind"] == "event"}
    for sym, tf in H.REAL_PAIRS:
        f = F.compute(H.real_bars(sym, tf, 2500), ma_type=2, ma_type2=2)
        for k in tot:
            tot[k] += int(np.asarray(f[k]).sum())
    assert all(v > 0 for v in tot.values()), tot


def test_quirks():
    b = H.real_bars("EURUSD", "D1", 600)
    c = b["c"]
    f = F.compute(b, ma_type2=7)
    # second average of type 7 equals the TEMA of the FIRST average's length (20), not of length2 (50)
    e1 = ta.ema(c, 20); e2 = ta.ema(e1, 20); e3 = ta.ema(e2, 20)
    H.assert_nan_equal(f["ma2"], 3 * (e1 - e2) + e3, "type 7 of the second average")
    # the colour of the second average follows the first average's slope
    H.assert_nan_equal(f["ma2_color"], f["ma1_color"], "ma2_color")
    # T3 with factor 0: each stage is gd = ema(x) * 1 - ema(ema(x)) * 0. Under the proven start-up an empty ema(ema(x)) times 0 is still empty, so a stage exists only from the first bar of its SECOND ema:
    # stage 1 (input c from bar 0): ema first on bar 19, second ema on bar 38 -> stage exists from 38, equal to ema(x) there; stage 2 (input from 38): 38+19 = 57, 57+19 = 76 -> from 76;
    # stage 3 (input from 76): 95, 114 -> from 114. Each plain ema of a later stage is seeded on its own first values, so the chain is built stage by stage with the masks.
    g = F.compute(b, ma_type=8, t3_factor=0)
    i = np.arange(len(c))
    y1 = np.where(i >= 38, ta.ema(c, 20), np.nan)
    y2 = np.where(i >= 76, ta.ema(y1, 20), np.nan)
    y3 = np.where(i >= 114, ta.ema(y2, 20), np.nan)
    assert np.isnan(g["ma1"][:114]).all() and np.isfinite(g["ma1"][114:]).all()
    H.assert_nan_equal(g["ma1"], y3, "t3 factor 0")


def _mk(c):
    n = len(c)
    c = np.asarray(c, float)
    return {"t": np.arange(n, dtype=np.int64) * 3600, "o": c - 0.5, "h": c + 1, "l": c - 1, "c": c, "v": np.ones(n)}


def test_handmade_nan_start():
    rng = np.random.RandomState(11)
    c = 50 + np.cumsum(rng.randn(70))
    c[:3] = np.nan
    b = _mk(c)
    for t1, t2 in [(1, 2), (3, 6), (4, 5), (7, 8)]:
        f = F.compute(b, length=5, length2=9, ma_type=t1, ma_type2=t2)
        r = R.compute(b, length=5, length2=9, ma_type=t1, ma_type2=t2)
        for k in F.META["outputs"]:
            H.assert_nan_equal(f[k], r[k], "%s %d/%d" % (k, t1, t2))
    f = F.compute(b, length=5, length2=9)
    assert np.isnan(f["ma1"][:7]).all() and np.isfinite(f["ma1"][7])        # sma(5) over bars 3..7 first complete on bar 7
    assert (f["ma_dir"][:7] == 0).all()
    assert f["ma1"][7] == pytest.approx(np.mean(c[3:8]))
