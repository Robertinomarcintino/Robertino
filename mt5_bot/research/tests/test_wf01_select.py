# -*- coding: utf-8 -*-
"""WF01-SELECT walk-forward (research/p3_exact_audit/wf01_select.py) on synthetic rows: weekly t equals mining.weekly_t_events,
the pick is the highest learning-window score (ties: lower unit id), the test year is the next calendar year only."""
import numpy as np
import pandas as pd

from research.p3_exact_audit import wf01_select as W
from research.p3_search import mining as M


def _rows(units, rng, years, per_year=60, drift=None):
    out = []
    for ui, u in enumerate(units):
        for y in years:
            t0 = int(pd.Timestamp("%d-01-03" % y, tz="UTC").timestamp())
            t = t0 + np.sort(rng.integers(0, 360 * 86400, per_year))
            r = rng.normal(drift[ui] if drift is not None else 0.0, 1.0, per_year)
            out.append(pd.DataFrame({"u": ui, "t": t, "r": r}))
    d = pd.concat(out, ignore_index=True)
    d["y"] = W.year_of(d["t"])
    d["w"] = M.week_index(d["t"]).astype(np.int32)
    return d


def _agg(d):
    return d.groupby(["u", "y", "w"]).agg(s=("r", "sum"), n=("r", "size")).reset_index()


def test_tstat_equals_mining():
    rng = np.random.default_rng(1)
    d = _rows(["A|X|D1"], rng, [2010, 2011, 2012], per_year=80)
    t_ref, W_ref, _ = M.weekly_t_events(M.week_index(d["t"]), d["r"])
    wk = d.groupby("w")["r"].sum()
    t_me = W.tstat(np.array([wk.sum()]), np.array([(wk ** 2).sum()]), np.array([float(len(wk))]))[0]
    assert abs(t_ref - t_me) < 1e-12 and W_ref == len(wk)


def test_pick_and_test_year():
    rng = np.random.default_rng(2)
    names = np.array(["U1|EURUSD|D1", "U2|EURUSD|D1", "U3|GBPUSD|D1"], dtype=object)
    chart = np.array(["EURUSD|D1", "EURUSD|D1", "GBPUSD|D1"], dtype=object)
    d = _rows(list(names), rng, [2012, 2013, 2014, 2015], per_year=50, drift=[0.6, 0.0, 0.1])
    df = _agg(d)
    old = W.TEST_YEARS
    W.TEST_YEARS = [2015]
    try:
        picks, pooled, _ = W.walk_forward(df, names, chart, min_trades=30, topk=5)
    finally:
        W.TEST_YEARS = old
    pk = picks.set_index("chart")
    assert pk.loc["EURUSD|D1", "pick"] == "U1|EURUSD|D1"
    assert pk.loc["GBPUSD|D1", "pick"] == "U3|GBPUSD|D1"
    # test-year trades are those of 2015 only, of the picked units only
    exp = d[(d["y"] == 2015) & d["u"].isin([0, 2])]
    assert int(pooled["n"].sum()) == len(exp)
    assert abs(pooled["s"].sum() - exp["r"].sum()) < 1e-9
    # baseline of EURUSD = mean of the two units' 2015 mean R
    b = d[(d["y"] == 2015) & d["u"].isin([0, 1])].groupby("u")["r"].mean().mean()
    assert abs(pk.loc["EURUSD|D1", "baseline_mean_r"] - b) < 1e-12


def test_tie_goes_to_lower_unit_id():
    rng = np.random.default_rng(3)
    names = np.array(["B|EURUSD|D1", "A|EURUSD|D1"], dtype=object)
    chart = np.array(["EURUSD|D1", "EURUSD|D1"], dtype=object)
    d = _rows(["B|EURUSD|D1"], rng, [2012, 2013, 2014, 2015], per_year=40, drift=[0.3])
    d2 = d.copy()
    d2["u"] = 1
    df = _agg(pd.concat([d, d2], ignore_index=True))
    old = W.TEST_YEARS
    W.TEST_YEARS = [2015]
    try:
        picks, _, _ = W.walk_forward(df, names, chart, min_trades=30)
    finally:
        W.TEST_YEARS = old
    assert picks.iloc[0]["pick"] == "A|EURUSD|D1"


def test_min_trades_excludes():
    rng = np.random.default_rng(4)
    names = np.array(["U1|EURUSD|H1"], dtype=object)
    chart = np.array(["EURUSD|H1"], dtype=object)
    d = _rows(list(names), rng, [2012, 2013, 2014, 2015], per_year=15)
    old = W.TEST_YEARS
    W.TEST_YEARS = [2015]
    try:
        picks, _, _ = W.walk_forward(_agg(d), names, chart, min_trades=60)
    finally:
        W.TEST_YEARS = old
    assert len(picks) == 0
