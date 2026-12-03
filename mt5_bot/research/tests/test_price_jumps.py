# -*- coding: utf-8 -*-
"""Price-jump scan (research/p3_search/scan_price_jumps.py): pure functions on SYNTHETIC bars. Scan only: nothing is changed."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_search import scan_price_jumps as J  # noqa: E402


def _bars(n=60, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    o = np.concatenate([[100.0], c[:-1]]) * (1 + rng.normal(0, 0.002, n))
    h = np.maximum(o, c) * 1.005
    l = np.minimum(o, c) * 0.995
    return pd.DataFrame({"time": 86400 * np.arange(n) + 1_500_000_000, "open": o, "high": h, "low": l, "close": c,
                         "tick_volume": rng.integers(900, 1100, n)})


def _split(b, t, ratio):
    """Scale every price from bar t on by `ratio` (a pure overnight gap), the way an unadjusted split looks."""
    b = b.copy()
    for k in ("open", "high", "low", "close"):
        b.loc[t:, k] = b.loc[t:, k] * ratio
    return b


def test_reverting_rule_matches_portfolio_implementation():
    from research.p3_portfolio import universe as U
    rng = np.random.default_rng(4)
    for _ in range(20):
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.06, 400)))
        assert (J.reverting_jump_bars(c) == U.reverting_jump_bars(c)).all()
    c = np.array([100, 100, 115, 100, 100, 130, 130, 130.0])
    assert list(J.reverting_jump_bars(c)) == [2]            # +15% reversed by all; +30% not reversed
    assert list(J.big_moves(c)) == [2, 3, 5]


def test_nearest_split():
    s, d = J.nearest_split(0.3315)
    assert abs(s - 1 / 3) < 1e-12 and d < 0.01
    s, d = J.nearest_split(2.02)
    assert s == 2.0 and abs(d - 0.01) < 1e-9
    assert J.nearest_split(0.75)[1] < 1e-12


def test_split_like_gap_classified_and_features():
    b = _split(_bars(), 40, 1 / 3)
    f = J.jump_features(b, 40)
    assert f["nearest_split"] == 1 / 3 or abs(f["nearest_split"] - 1 / 3) < 1e-9
    assert f["gap_share_of_move"] > 0.8 and f["reversed_half_within_5"] == 0 and f["pure_gap_ordinary_range"] == 1
    assert J.classify(f) == "split-like gap"


def test_reverting_error_classified():
    b = _bars()
    b = _split(b, 40, 1 / 3)
    b.loc[41:, ["open", "high", "low", "close"]] *= 3.0     # back to the old level one bar later
    f = J.jump_features(b, 40)
    assert f["reversed_half_within_5"] == 1 and J.classify(f) == "reverting error"


def test_real_move_like_classified():
    b = _bars()
    t = 40
    b.loc[t, "close"] = b.loc[t - 1, "close"] * 0.55         # intraday crash, wide range, heavy volume, ratio not simple
    b.loc[t, "low"] = b.loc[t, "close"] * 0.9
    b.loc[t, "tick_volume"] = 8000
    b.loc[t + 1:, ["open", "high", "low", "close"]] = b.loc[t + 1:, ["open", "high", "low", "close"]].to_numpy() * 0.55
    b.loc[t + 1:, "tick_volume"] = 1000
    f = J.jump_features(b, t)
    assert f["vol_unusual"] == 1 and f["split_dist"] > J.SPLIT_TOL and f["reversed_half_within_5"] == 0
    assert J.classify(f) == "real-move-like"


def test_scan_functions_do_not_modify_frames():
    b = _split(_bars(), 30, 0.5)
    before = b.copy(deep=True)
    J.jump_features(b, 30, h1=b, h4=b)
    J.reverting_jump_bars(b["close"].to_numpy())
    pd.testing.assert_frame_equal(b, before, check_exact=True)


def test_h1_same_step_detected():
    d1 = _split(_bars(), 40, 1 / 3)
    t0 = int(d1["time"].iloc[40])
    ht = t0 - 3600 * 2 + 3600 * np.arange(30)
    hc = np.where(ht < t0, 100.0, 100.0 / 3)
    h1 = pd.DataFrame({"time": ht, "close": hc})
    f = J.jump_features(d1, 40, h1=h1)
    assert f["h1_same_step"] == 1 and abs(f["h1_step_ratio"] - 1 / 3) < 1e-9
