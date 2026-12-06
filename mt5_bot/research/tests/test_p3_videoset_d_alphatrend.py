import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_alphatrend as F, ref_alphatrend as R, pine_ta as ta


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("no_volume", [False, True])
def test_fast_equals_reference(sym, tf, no_volume):
    b = H.real_bars(sym, tf, 2500)
    f, r = F.compute(b, no_volume=no_volume), R.compute(b, no_volume=no_volume)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


def test_signals_not_empty():
    tot = {k: 0 for k, o in F.META["outputs"].items() if o["kind"] == "event"}
    for sym, tf in H.REAL_PAIRS:
        for nv in (False, True):
            f = F.compute(H.real_bars(sym, tf, 2500), no_volume=nv)
            for k in tot:
                tot[k] += int(np.asarray(f[k]).sum())
    assert all(v > 0 for v in tot.values()), tot


def test_bar0_reading_of_mfi_does_not_reach_the_line():
    # the line starts on bar `period`, whose money-flow window (bars 1..period) never contains bar 0: both readings of ta.mfi agree from there on
    b = H.real_bars("EURUSD", "D1", 600)
    hlc3 = ta.hlc3(b["h"], b["l"], b["c"])
    a = ta.mfi(hlc3, b["v"], 14, "literal")
    s = ta.mfi(hlc3, b["v"], 14, "skip")
    H.assert_nan_equal(a[14:], s[14:], "mfi from bar 14")


def _mk(h, l, c, v=None):
    n = len(c)
    c = np.asarray(c, float)
    return {"t": np.arange(n, dtype=np.int64) * 86400, "o": c.copy(), "h": np.asarray(h, float), "l": np.asarray(l, float), "c": c, "v": np.ones(n) if v is None else np.asarray(v, float)}


def test_handmade_nan_start():
    n = 30
    rng = np.random.RandomState(7)
    c = 100 + np.cumsum(rng.randn(n))
    c[:3] = np.nan
    h, l = c + 1.0, c - 1.0
    b = _mk(h, l, c, 1 + rng.rand(n))
    f, r = F.compute(b, period=4), R.compute(b, period=4)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert np.isnan(f["alphatrend"][:6]).all()


def test_start_value_zero_stretch():
    # falling flat-volume-weighted market: money flow < 50 from the first valid bar, line would be down_t but nz(prev)=0 is below it -> stays 0.0
    n = 20
    c = 100.0 - np.arange(n) * 1.0
    b = _mk(c + 0.5, c - 0.5, c)
    f, r = F.compute(b, period=3), R.compute(b, period=3)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    first = int(np.argmax(~np.isnan(f["alphatrend"])))
    assert first == 3
    assert f["flow_up"][first] == 0.0 and f["alphatrend"][first] == 0.0


def test_label_filter_hand_made():
    # a line that is exactly known: no_volume=False, line values injected through the test of the bars-since gate on the library functions
    buy = np.array([0, 1, 0, 0, 0, 1, 0, 1], bool)
    sell = np.array([0, 0, 0, 1, 0, 0, 0, 0], bool)
    k2 = ta.barssince(sell)
    o1 = ta.barssince(ta.shift(buy, 1, False))
    # bar 5: previous buy at 1, sell at 3 -> O1 = 5-1-1 = 3, K2 = 2 -> 3 > 2: label; bar 7: previous buy at 5, no sell after: O1 = 1, K2 = 4 -> no label
    assert (o1 > k2)[5] and not (o1 > k2)[7]
