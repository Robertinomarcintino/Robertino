from datetime import datetime, timezone

import numpy as np
import pytest

from research.p3_videoset_d import harness as H, ind_tma_overlay as F, ref_tma_overlay as R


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
    sess = 0
    for sym, tf in H.REAL_PAIRS:
        f = F.compute(H.real_bars(sym, tf, 2500))
        for k in tot:
            tot[k] += int(np.asarray(f[k]).sum())
        sess += int(f["session_main"].sum())
        assert np.isfinite(f["smma_200"][-1]) and set(np.unique(f["trend_fill"])) <= {-1.0, 0.0, 1.0}
    assert all(v > 0 for v in tot.values()), tot
    assert sess > 0


def _mk(c, o=None):
    c = np.asarray(c, float)
    o = c.copy() if o is None else np.asarray(o, float)
    n = len(c)
    return {"t": (1700000000 + np.arange(n, dtype=np.int64) * 3600), "o": o, "h": np.maximum(o, c) + 1, "l": np.minimum(o, c) - 1, "c": c, "v": np.ones(n)}


def test_handmade_nan_start_and_smoothing():
    c = [np.nan, np.nan, 10, 11, 12, 13, 12, 11, 12, 13]
    b = _mk(c)
    f = F.compute(b, len1=3, len2=4, len3=5, len4=6)
    r = R.compute(b, len1=3, len2=4, len3=5, len4=6)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    # length 3: first sma on bar 4 (bars 2..4 = 10, 11, 12 -> 11), then (prev*2 + close)/3
    assert np.isnan(f["smma_21"][:4]).all()
    assert f["smma_21"][4] == pytest.approx(11.0)
    assert f["smma_21"][5] == pytest.approx((11.0 * 2 + 13) / 3)


def test_patterns_hand_made():
    # three rising bars (close > open), then a bar closing below the open of the previous bar -> bearish strike on the last bar
    o = [10, 11, 12, 13, 11.5]
    c = [11, 12, 13, 14, 11.0]
    b = _mk(c, o)
    f, r = F.compute(b), R.compute(b)
    assert f["strike_bear"].tolist() == [False, False, False, False, True] == [bool(x) for x in r["strike_bear"]]
    assert not f["strike_bull"].any()
    # bearish engulfing on the last bar too: open 11.5 >= previous close 14? no -> False
    assert not f["engulf_bear"][4]


def test_session_known_dates():
    # Monday 2024-01-08 and Monday 2024-07-08 (summer time), Saturday 2024-01-06; times in UTC
    def ts(y, m, d, h, mi=0):
        return int(datetime(y, m, d, h, mi, tzinfo=timezone.utc).timestamp())
    tt = [ts(2024, 1, 8, 12, 59), ts(2024, 1, 8, 13, 0), ts(2024, 1, 8, 14, 30), ts(2024, 1, 8, 18, 0), ts(2024, 1, 8, 18, 1),      # Chicago winter: 7:00 = 13:00Z, 8:30 = 14:30Z, 12:00 = 18:00Z
          ts(2024, 7, 8, 11, 59), ts(2024, 7, 8, 12, 0), ts(2024, 7, 8, 13, 30), ts(2024, 7, 8, 17, 0), ts(2024, 7, 8, 17, 1),      # summer: 7:00 = 12:00Z
          ts(2024, 1, 6, 15, 0)]
    n = len(tt)
    b = {"t": np.array(tt, dtype=np.int64), "o": np.ones(n), "h": np.ones(n), "l": np.ones(n), "c": np.ones(n), "v": np.ones(n)}
    f, r = F.compute(b), R.compute(b)
    exp_a = [0, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0]
    exp_m = [0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0]
    assert f["session_analysis"].tolist() == exp_a == r["session_analysis"].tolist()
    assert f["session_main"].tolist() == exp_m == r["session_main"].tolist()
