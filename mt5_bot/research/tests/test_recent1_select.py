# -*- coding: utf-8 -*-
"""RECENT-1 selection script on made-up trades (no market data)."""
import gzip

import numpy as np
import pandas as pd
import pytest

from research.p3_exact_audit import recent1_select as R
from research.p3_search import mining as M

DAY = 86400


def _rows(uid, side, t0, t1, n, r, fin=0.0, hold=DAY):
    te = np.linspace(t0, t1 - 2 * DAY, n).astype(np.int64)
    rr = np.broadcast_to(np.asarray(r, float), (n,)) if np.ndim(r) == 0 else np.asarray(r, float)
    return pd.DataFrame({"unit_id": uid, "t_signal": te, "t_entry": te, "t_exit": te + hold, "side": side, "fill": 1.0, "exit_price": 1.0, "stop_distance": 0.01,
                         "r_before_commission": rr, "r_after_commission": rr, "exit_reason": "XCC", "zone": 2, "next_open_worse_r": 0.0, "financing_r": fin})


def _write(df, p):
    with gzip.open(p, "wt") as fh:
        df.to_csv(fh, index=False)
    return p


def _alt(n, a, b):
    """n values alternating a, b (a win / loss pattern with a known mean)."""
    return np.where(np.arange(n) % 2 == 0, a, b).astype(float)


def test_extract_windows_net_and_side(tmp_path):
    df = pd.concat([_rows("S1|AAA|H4", 1, R._ts("2018-01-01"), R._ts("2019-01-01"), 10, 1.0),          # before TUNE: dropped
                    _rows("S1|AAA|H4", 1, R._ts("2020-01-01"), R._ts("2020-06-01"), 10, 0.5, fin=0.2),
                    _rows("S2|BBB|H4", -1, R._ts("2024-01-01"), R._ts("2024-03-01"), 5, 0.3, fin=np.nan)])
    d = R.extract(_write(df, tmp_path / "t.csv.gz"), chunksize=7)
    assert list(d["names"]) == ["S1|AAA|H4", "S2|BBB|H4"]
    assert list(d["side"]) == [1, -1]
    assert len(d["u"]) == 15
    assert np.allclose(d["net"][d["u"] == 0], 0.3) and np.allclose(d["net"][d["u"] == 1], 0.3)       # 0.5 - 0.2; NaN financing counted as 0


def test_extract_refuses_a_unit_with_both_sides(tmp_path):
    df = pd.concat([_rows("S1|AAA|H4", 1, R._ts("2020-01-01"), R._ts("2020-02-01"), 3, 0.1), _rows("S1|AAA|H4", -1, R._ts("2020-03-01"), R._ts("2020-04-01"), 3, 0.1)])
    with pytest.raises(SystemExit):
        R.extract(_write(df, tmp_path / "t.csv.gz"))


def _data(units):
    """units: list of (uid, side, [(t0, t1, n, r), ...]) -> the dict extract returns."""
    names, sides, us, tes, txs, nets = [], [], [], [], [], []
    for k, (uid, side, blocks) in enumerate(units):
        names.append(uid)
        sides.append(side)
        for (t0, t1, n, r) in blocks:
            f = _rows(uid, side, t0, t1, n, r)
            us.append(np.full(n, k, np.int32))
            tes.append(f["t_entry"].to_numpy())
            txs.append(f["t_exit"].to_numpy())
            nets.append(f["r_after_commission"].to_numpy())
    return {"names": np.array(names, dtype=object), "side": np.array(sides, np.int8), "u": np.concatenate(us), "te": np.concatenate(tes), "tx": np.concatenate(txs), "net": np.concatenate(nets)}


def _tune_blocks(n_per_year, r_per_year):
    return [(a, b, n_per_year, _alt(n_per_year, r + 1.0, r - 1.0)) for (a, b), r in zip(R.TUNE_YEARS, r_per_year)]


def test_tune_stats_and_eligibility():
    d = _data([("S1|AAA|H4", 1, _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])),            # eligible
               ("S2|AAA|H4", 1, _tune_blocks(70, [0.2, -0.1, 0.2, 0.2])),           # a losing tune year
               ("S3|BBB|H4", 1, _tune_blocks(50, [0.2, 0.2, 0.2, 0.2]))])           # 200 tune trades < 240
    ts = R.tune_stats(d)
    assert list(ts["n"]) == [280, 280, 200]
    assert ts.loc[0, "y2_sum"] == pytest.approx(70 * 0.2)
    m = d["u"] == 0
    wt, _, _ = M.weekly_t_events(M.week_index(d["te"][m]), d["net"][m]) if hasattr(M, "weekly_t_events") else (None, None, None)
    if wt is not None:
        assert ts.loc[0, "t"] == pytest.approx(wt)
    assert list(R.eligible(ts)) == [True, False, False]


def test_choice_ignores_the_check_window_and_takes_one_unit_per_market():
    good = _tune_blocks(70, [0.3, 0.3, 0.3, 0.3])
    ok = _tune_blocks(70, [0.1, 0.1, 0.1, 0.1])
    base = [("S1|AAA|H4", 1, good), ("S2|AAA|H4", -1, ok), ("S3|BBB|H4", 1, ok)]
    chk_a = [(R.CHECK[0], R.CHECK[1], 150, _alt(150, 2.0, -0.5))]
    chk_b = [(R.CHECK[0], R.CHECK[1], 150, _alt(150, -2.0, 0.5))]
    picks = []
    for chk in (chk_a, chk_b):
        d = _data([(u, s, b + chk) for u, s, b in base])
        ts = R.tune_stats(d).assign(bar="H4")
        ts["eligible"] = R.eligible(ts)
        f = R.choose_finalists(ts)
        picks.append(list(f["unit_id"]))
    assert picks[0] == picks[1]                                   # the check window does not change the choice
    assert picks[0][0] == "S1|AAA|H4" and len(picks[0]) == 2       # one unit per market: AAA's best, then BBB
    assert picks[0][1] == "S3|BBB|H4"


def test_ties_go_to_the_lower_unit_id_and_at_most_max_finalists():
    blocks = _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])
    units = [("S%02d|M%02d|H4" % (k, k), 1, blocks) for k in range(R.MAX_FINALISTS + 5)]
    d = _data(units[::-1])
    ts = R.tune_stats(d).assign(bar="H4")
    ts["eligible"] = R.eligible(ts)
    f = R.choose_finalists(ts)
    assert len(f) == R.MAX_FINALISTS
    assert list(f["unit_id"]) == sorted(u for u, _, _ in units)[:R.MAX_FINALISTS]


def test_check_window_metrics_and_pass_rule():
    tune = _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])
    strong = [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.6, -0.6))]                # mean +0.5 R, steady
    weak = [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.0, -0.98))]                 # mean +0.01 R
    d = _data([("S1|AAA|H4", 1, tune + strong), ("S2|BBB|H4", 1, tune + weak)])
    a, b = R.check_one(d, 0), R.check_one(d, 1)
    assert a["check_trades"] == 300 and a["check_mean_r"] == pytest.approx(0.5)
    assert a["acct_n_episodes"] == 300 and a["T1"] and a["T2"] and a["T4"]
    assert R.base_pass(a) is True
    assert R.base_pass(b) is False and not b["T2"]


def test_account_metrics_drawdown_from_closed_trades():
    te = np.array([R.CHECK[0] + k * 10 * DAY for k in range(40)], np.int64)
    net = np.r_[np.full(20, -1.0), np.full(20, 1.0)]                               # 20 losses of 0.5 % then 20 wins
    m = R.account_metrics(te, te + DAY, net)
    assert m["max_drawdown"] == pytest.approx(1 - 0.995 ** 20, rel=1e-6)
    assert m["n_episodes"] == 40
