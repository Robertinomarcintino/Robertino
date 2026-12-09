# -*- coding: utf-8 -*-
"""EDGE-2 test 1, tuning per rule (research/p3_exact_audit/edge2_settings.py), on synthetic sums: each rule takes the variant
with the highest pooled learning-window score; ties go to the default, then smaller L, then smaller M; the description is the
default variant of the same rules."""
import numpy as np
import pandas as pd

from research.p3_exact_audit import edge2_settings as E2
from research.p3_exact_audit import wf01_select as W1
from research.p3_search import mining as M


def _sums(drifts, rng, years=(2012, 2013, 2014, 2015), per_year=150):
    out = []
    for v, mu in enumerate(drifts):
        for y in years:
            t0 = int(pd.Timestamp("%d-01-05" % y, tz="UTC").timestamp())
            t = t0 + np.sort(rng.integers(0, 350 * 86400, per_year))
            out.append(pd.DataFrame({"u": v, "t": t, "r": rng.normal(mu, 1.0, per_year)}))
    d = pd.concat(out, ignore_index=True)
    d["y"] = W1.year_of(d["t"])
    d["w"] = M.week_index(d["t"]).astype(np.int32)
    return d, d.groupby(["u", "y", "w"]).agg(s=("r", "sum"), n=("r", "size")).reset_index()


def test_tuning_picks_best_variant_per_rule():
    rng = np.random.default_rng(11)
    # rule A: variants 0 (default), 1 (L=2, strong); rule B: variants 2 (default, strong), 3 (L=0.5)
    d, agg = _sums([0.0, 0.5, 0.4, -0.2], rng)
    vinfo = pd.DataFrame({"rule": ["A", "A", "B", "B"], "L": [1.0, 2.0, 1.0, 0.5], "M": [1.0, 1.0, 1.0, 1.0]})
    vinfo["is_default"] = (vinfo["L"] == 1.0) & (vinfo["M"] == 1.0)
    old = W1.TEST_YEARS
    W1.TEST_YEARS = [2015]
    try:
        picks, tuned, dflt = E2.tune_per_rule(agg, vinfo, min_trades=300)
    finally:
        W1.TEST_YEARS = old
    got = dict(zip(picks["rule"], picks["L"]))
    assert got == {"A": 2.0, "B": 1.0}
    exp = d[(d["y"] == 2015) & d["u"].isin([1, 2])]
    assert int(tuned["n"].sum()) == len(exp)
    expd = d[(d["y"] == 2015) & d["u"].isin([0, 2])]
    assert int(dflt["n"].sum()) == len(expd)


def test_tie_goes_to_default():
    rng = np.random.default_rng(12)
    d, agg = _sums([0.3], rng)
    agg2 = pd.concat([agg, agg.assign(u=1)], ignore_index=True)          # variant 1 identical to the default
    vinfo = pd.DataFrame({"rule": ["A", "A"], "L": [1.0, 0.5], "M": [1.0, 1.0]})
    vinfo["is_default"] = (vinfo["L"] == 1.0) & (vinfo["M"] == 1.0)
    old = W1.TEST_YEARS
    W1.TEST_YEARS = [2015]
    try:
        picks, _, _ = E2.tune_per_rule(agg2, vinfo, min_trades=300)
    finally:
        W1.TEST_YEARS = old
    assert picks.iloc[0]["L"] == 1.0
