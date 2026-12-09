# -*- coding: utf-8 -*-
"""EDGE-1 stage A helpers (research/p3_exact_audit/edge1_conditions.py) on synthetic data: ATR rank share, weekly candles,
bucket choice in the learning window and the test-year trades kept."""
import numpy as np
import pandas as pd

from research.p3_exact_audit import edge1_conditions as E
from research.p3_exact_audit import wf01_select as W1
from research.p3_search import mining as M


def test_atr_rank_share():
    x = np.arange(300, dtype=float)
    r = E.atr_rank_share(x, win=250)
    assert np.isnan(r[:249]).all()
    assert r[249] == 1.0 and r[299] == 1.0           # rising series: every earlier value is below
    y = x[::-1].copy()
    assert E.atr_rank_share(y, win=250)[260] == 0.0
    z = x.copy()
    z[100] = np.nan
    rz = E.atr_rank_share(z, win=250)
    assert np.isnan(rz[260]) and np.isnan(rz[299])          # windows that hold the empty value


def test_weekly_from_daily():
    t0 = int(pd.Timestamp("2015-01-05", tz="UTC").timestamp())      # a Monday
    t = t0 + 86400 * np.array([0, 1, 2, 3, 4, 7, 8, 9])
    c = np.arange(8, dtype=float)
    wk, wc = E.weekly_from_daily(t, c)
    assert list(wc) == [4.0, 7.0] and wk[1] == wk[0] + 1 and wk[0] == M.week_index([t0])[0]


def test_walk_forward_condition_picks_best_bucket():
    rng = np.random.default_rng(3)
    rows = []
    for y in (2012, 2013, 2014, 2015):
        t0 = int(pd.Timestamp("%d-01-05" % y, tz="UTC").timestamp())
        for b, mu in ((0, 0.3), (1, -0.1)):
            t = t0 + np.sort(rng.integers(0, 350 * 86400, 900))
            rows.append(pd.DataFrame({"t": t, "b": b, "r": rng.normal(mu, 1.0, 900)}))
    d = pd.concat(rows, ignore_index=True)
    old = W1.TEST_YEARS
    W1.TEST_YEARS = [2015]
    try:
        ch, k, base = E.walk_forward_condition(W1.year_of(d["t"]), M.week_index(d["t"]).astype(np.int32), d["b"].to_numpy(np.int8),
                                               d["r"].to_numpy(np.float32), 2)
    finally:
        W1.TEST_YEARS = old
    assert int(ch.iloc[0]["bucket"]) == 0
    exp = d[(W1.year_of(d["t"]) == 2015) & (d["b"] == 0)]
    assert k["trades"] == len(exp) and abs(k["mean_r"] - exp["r"].astype(np.float32).astype(float).mean()) < 1e-9
    assert base["trades"] == int((W1.year_of(d["t"]) == 2015).sum())
