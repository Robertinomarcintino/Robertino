import json
import math

import numpy as np
import pandas as pd
import pytest

from pipe import costs, forward, optimize as op
from sim import fastsim as fs

SPL = "runs/P1-0002/splits.parquet"


def test_score_formula():
    st = np.zeros(op.NSTAT)
    st[0:3] = [1000, 1000, 1000]
    st[3:6] = [100.0, 50.0, 80.0]          # expectancies .10 .05 .08
    st[9], st[10] = 3000, 40
    s, e = op.score_from_stats(st, 500)
    assert abs(s - 0.05) < 1e-12 and np.allclose(e, [.1, .05, .08])
    st[0:3] = [300, 300, 300]               # 900 trades: scaling sqrt(900/3000)
    st[3:6] = [30., 15., 24.]
    st[9] = 900
    s, _ = op.score_from_stats(st, 500)
    assert abs(s - 0.05 * math.sqrt(0.3)) < 1e-12
    st[9], st[0:3] = 299, [100, 100, 99]    # < 300 trades
    assert op.score_from_stats(st, 500)[0] == -1.0
    st[0:3], st[9], st[10] = [400, 400, 400], 1200, 9   # < 10 series trading
    assert op.score_from_stats(st, 500)[0] == -1.0
    assert op.score_from_stats(st, 20)[0] != -1.0          # small universe needs only 3
    st[0:3] = [600, 600, 0]
    assert op.score_from_stats(st, 500)[0] == -1.0          # empty third
    st[0:3], st[3:6], st[9], st[10] = [1000, 1000, 1000], [-50., 10., 10.], 3000, 40
    assert abs(op.score_from_stats(st, 500)[0] + 0.05) < 1e-12   # negative min third is kept (not clipped)


class FakeS:
    def __init__(self, ts, trades):
        self.ts, self._t, self._cache = ts, trades, {}

    def run(self, v):
        return self._t


def _trade(sig, ei, r, risk=1.0, epx=100.0):
    return [sig, ei, ei + 1, 1, 2, 1, epx, epx + r * risk, risk, 1, r]


def test_thirds_from_each_series_own_window():
    spec = costs.make_spec("world", "currencies", "eurusd", 0.01)       # tick .01: +1 tick = 0.02 price
    spec.spread_points, spec.spread_bps, spec.commission_bps = 0.0, 0.0, 0.0
    spec.tick = 0.01
    # series A window [0, 300) -> thirds at 100, 200 ; series B window [1000, 1900) -> thirds at 1300, 1600
    for w0, w1, ts in ((0, 300, np.arange(0, 300)), (1000, 1900, np.arange(1000, 1900))):
        S = FakeS(ts.astype(np.int64), np.array([_trade(w0 - w0, i, 1.0) for i in (5, 120, 250, 299)], float)
                  if w0 == 0 else np.array([_trade(0, i, 1.0) for i in (5, 350, 700, 899)], float))
        meta = dict(lo=0, hi=len(ts), c1=w0 + (w1 - w0) // 3, c2=w0 + 2 * ((w1 - w0) // 3), spec=spec)
        st = op.series_stats(S, meta, None)
        assert list(st[0:3]) == [1, 1, 2] if w0 == 0 else list(st[0:3]) == [1, 1, 2]
        # +1 tick: round-turn slippage 2*0.01 on + one-tick spread floor 0.01 -> r = 0.97
        assert np.allclose(st[3:6], np.array(st[0:3]) * 0.97)
        assert st[9] == 4 and st[10] == 1.0 and abs(st[6] - 3.96) < 1e-9
    # entries outside [lo, hi) are ignored
    S = FakeS(np.arange(100, dtype=np.int64), np.array([_trade(0, 3, 1.0), _trade(0, 50, 1.0)], float))
    st = op.series_stats(S, dict(lo=10, hi=60, c1=30, c2=40, spec=spec), None)
    assert st[9] == 1 and st[2] == 1


def _fake_eval(counter):
    def ev(vec):
        counter.append(1)
        st = np.zeros(op.NSTAT)
        st[0:3] = [1000, 1000, 1000]
        st[3:6] = [10 + vec[0], 20.0, 30.0]
        st[9], st[10] = 3000, 50
        return st
    return ev


def test_resumable(tmp_path):
    import optuna
    st = dict(key="X__fx", pair="1W-1D", universe="fx", n_series=100, target=6)
    cnt = []
    assert op.run_study(st, tmp_path, _fake_eval(cnt), max_trials=3, flush_every=1) == 3
    assert len(cnt) == 3
    # simulate a crash: a trial asked and logged-less, left RUNNING
    study = optuna.load_study(study_name="X__fx", storage=f"sqlite:///{(tmp_path / 'studies' / 'X__fx.db').resolve()}")
    tr = study.ask()
    op.suggest_vector(tr)
    assert op.run_study(st, tmp_path, _fake_eval(cnt)) == 6
    assert len(cnt) == 6                                    # only the 3 missing trials ran
    assert op.run_study(st, tmp_path, _fake_eval(cnt)) == 6 and len(cnt) == 6   # finished study: nothing runs
    rows = op.read_jsonl(tmp_path / "trials.jsonl")
    assert len(rows) == 6 and len({k[1] for k in rows}) == 6
    df = pd.read_parquet(tmp_path / "trials.parquet")
    assert len(df) == 6 and all("p_" + n in df.columns for n in fs.PARAM_NAMES)
    assert (df.p_zero_vol_mode == 1).all() and (df.p_ema_fast < df.p_ema_slow).all()
    # forward selection: distinct, gated
    df["pf_train"], df["net_r_train"] = 1.3, 5.0
    df.loc[0, "net_r_train"] = -1.0
    f = forward.select(df, k=10)["X__fx"]
    assert f["n_passing_selected"] == 5 and [c["name"] for c in f["configs"][-3:]] == ["BASE", "BASE_LONG", "BASE_SHORT"]


def test_truncation_guard_and_pool():
    st = [s for s in op.list_studies(SPL) if s["key"] == "1D-4H__index"][0]
    for sp in st["rows"]:
        S, m = op.train_series(sp)
        assert m["max_loaded"] < sp["t_train_end"] and int(S.ts[-1]) < sp["t_train_end"] and S.n == sp["i_train_end"]
    pool = op.Pool(2)
    try:
        n_ok, n_fail, guard = pool.load(st["rows"])
        assert n_ok == st["n_series"] and n_fail == 0 and guard
        a = pool.evaluate(fs.default_vector())
        b = pool.evaluate(fs.default_vector())
        assert np.array_equal(a, b) and a[11] == 0
    finally:
        pool.close()


def test_universes_partition():
    studies = op.list_studies(SPL)
    assert len(studies) == 43 and studies[0]["n_series"] == min(s["n_series"] for s in studies)
    assert {s["universe"] for s in studies} <= set(op.UNIVERSES)
    assert all(s["target"] == (100 if s["track"] == "M" else 300) for s in studies)
