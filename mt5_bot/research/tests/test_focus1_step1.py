# -*- coding: utf-8 -*-
"""FOCUS-1 step 1 (research/p3_exact_audit/focus1_step1.py) on synthetic trades: the filter with the highest pooled
learning score is chosen, the setup per chart needs 60 trades and a positive mean in each learning year, the test year holds
the pick's filtered trades only, and the last window gives picks without a test."""
import numpy as np
import pandas as pd

from research.p3_exact_audit import focus1_step1 as F
from research.p3_exact_audit import wf01_select as W1
from research.p3_search import mining as M


def _df(rng):
    rows = []
    # chart 0: unit 0 good only when tb == 1; unit 1 noise. chart 1: unit 2 good everywhere; unit 3 good but negative in 2013
    for y in (2012, 2013, 2014, 2015):
        t0 = int(pd.Timestamp("%d-01-05" % y, tz="UTC").timestamp())
        for u, ch in ((0, 0), (1, 0), (2, 1), (3, 1)):
            n = 400
            t = t0 + np.sort(rng.integers(0, 350 * 86400, n))
            tb = rng.integers(0, 2, n).astype(np.int8)
            mu = {0: np.where(tb == 1, 0.6, -0.4), 1: np.zeros(n), 2: np.full(n, 0.25), 3: np.full(n, -0.5 if y == 2013 else 0.9)}[u]
            rows.append(pd.DataFrame({"u": u, "chart": ch, "y": W1.year_of(t), "w": M.week_index(t).astype(np.int32),
                                      "net": rng.normal(mu, 1.0), "tb": tb, "vb": rng.integers(0, 3, n).astype(np.int8),
                                      "hb": rng.integers(0, 4, n).astype(np.int8)}))
    return pd.concat(rows, ignore_index=True)


def test_walk_choices():
    rng = np.random.default_rng(21)
    df = _df(rng)
    names = np.array(["U0|A|H1", "U1|A|H1", "U2|B|H1", "U3|B|H1"], dtype=object)
    cells = df.groupby(["y", "w", "tb", "vb", "hb"]).agg(s=("net", "sum"), n=("net", "size")).reset_index()
    old = W1.TEST_YEARS, F.LAST_WINDOW_Y
    W1.TEST_YEARS, F.LAST_WINDOW_Y = [2015], 2016
    try:
        picks, tr, _ = F.walk("H1", df, names, cells, use_filters=True)
    finally:
        W1.TEST_YEARS, F.LAST_WINDOW_Y = old
    p15 = picks[picks["year"] == 2015].set_index("chart")
    assert p15.loc[0, "filters"].startswith("trend ABOVE")
    assert p15.loc[0, "pick"] == "U0|A|H1"
    assert p15.loc[1, "pick"] == "U2|B|H1"              # U3 has a negative learning year (2013)
    exp = df[(df["y"] == 2015) & (df["u"].isin([0, 2])) & (df["tb"] == 1)]
    want = exp
    c = F.combos("H1")
    assert int(tr["n"].sum()) == len(want[F.combo_mask(next(x for x in c if F.combo_label("H1", x) == p15.loc[0, "filters"]),
                                                       want["tb"].to_numpy(), want["vb"].to_numpy(), want["hb"].to_numpy())])
    assert set(picks["year"]) == {2015, 2016}
    assert picks[picks["year"] == 2016]["test_trades"].isna().all()


def test_finalists_rule():
    picks = pd.DataFrame({"chart": ["A", "B", "C"], "year": [F.LAST_WINDOW_Y] * 3, "learn_trades": [250, 150, 300], "pick": ["a", "b", "c"]})
    tr = pd.DataFrame({"chart": ["A"] * 30 + ["B"] * 30 + ["C"] * 30, "w": list(range(30)) * 3,
                       "s": [0.2 + 0.01 * i for i in range(30)] + [0.3] * 30 + [-0.1 - 0.01 * i for i in range(30)], "n": 1})
    f, pc = F.finalists(picks, tr)
    assert list(f.loc[f["finalist"], "chart"]) == ["A"]      # B: too few learning trades; C: negative walk-forward mean
