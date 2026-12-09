# -*- coding: utf-8 -*-
"""WF02-RULES walk-forward (research/p3_exact_audit/wf02_rules.py) on synthetic rows: the 5 rules with the highest pooled
learning-window score are picked, ties to the lower rule code, and only their test-year trades are pooled."""
import numpy as np
import pandas as pd

from research.p3_exact_audit import wf01_select as W1
from research.p3_exact_audit import wf02_rules as W2
from research.p3_search import mining as M


def _agg(n_rules, drifts, rng, years=(2012, 2013, 2014, 2015), per_year=120):
    out = []
    for u in range(n_rules):
        for y in years:
            t0 = int(pd.Timestamp("%d-01-03" % y, tz="UTC").timestamp())
            t = t0 + np.sort(rng.integers(0, 360 * 86400, per_year))
            out.append(pd.DataFrame({"u": u, "t": t, "r": rng.normal(drifts[u], 1.0, per_year)}))
    d = pd.concat(out, ignore_index=True)
    d["y"] = W1.year_of(d["t"])
    d["w"] = M.week_index(d["t"]).astype(np.int32)
    return d, d.groupby(["u", "y", "w"]).agg(s=("r", "sum"), n=("r", "size")).reset_index()


def test_top5_and_pooling():
    rng = np.random.default_rng(5)
    drifts = [0.8, 0.0, 0.7, 0.0, 0.6, 0.0, 0.5, 0.0, 0.4, -0.2]
    d, agg = _agg(10, drifts, rng)
    rules = np.array(["R%02d" % i for i in range(10)], dtype=object)
    old = W1.TEST_YEARS
    W1.TEST_YEARS = [2015]
    try:
        picks, pk, p1 = W2.walk_forward_rules(agg, rules, min_trades=300, topk=5)
    finally:
        W1.TEST_YEARS = old
    assert sorted(picks["rule"]) == ["R00", "R02", "R04", "R06", "R08"]
    exp = d[(d["y"] == 2015) & d["u"].isin([0, 2, 4, 6, 8])]
    assert int(pk["n"].sum()) == len(exp) and abs(pk["s"].sum() - exp["r"].sum()) < 1e-9
    assert int(p1["u"].unique()[0]) == int(picks.loc[picks["rank"] == 1, "rule"].iloc[0][1:])
    base = d[d["y"] == 2015].groupby("u")["r"].mean().mean()
    assert abs(picks["baseline_mean_r"].iloc[0] - base) < 1e-12


def test_min_trades():
    rng = np.random.default_rng(6)
    d, agg = _agg(6, [0.5] * 6, rng, per_year=50)       # 150 learning trades < 300
    rules = np.array(["R%d" % i for i in range(6)], dtype=object)
    old = W1.TEST_YEARS
    W1.TEST_YEARS = [2015]
    try:
        import pytest
        with pytest.raises(ValueError):
            W2.walk_forward_rules(agg, rules, min_trades=300, topk=5)   # no year with an eligible rule: nothing to pool
    finally:
        W1.TEST_YEARS = old
