# -*- coding: utf-8 -*-
"""Part F1: the benchmark through the unit's own exit frame with the same kernel. Hand-made flat bars, every number worked out by hand."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import luck as LK  # noqa: E402
from research.p3_exact import units as U  # noqa: E402

N = 3000


def chart(hi=100.1, lo=99.9):
    c = np.full(N, 100.0)
    return E.ChartData(symbol="TST", tf="H1", t=np.arange(N, dtype=np.int64) * 3600 + 1_300_000_000, o=c, h=np.full(N, hi), l=np.full(N, lo), c=c, sp=np.zeros(N), ok=np.ones(N, bool), comm=0.0, key="lf%s%s" % (hi, lo), track="long")


def own_trades(reason=K.R_STOP, held=1, n=100):
    """100 long trades of the unit, all in zone 1 (the times of the chart are in 2011)."""
    return {"r": np.zeros(n), "zone": np.ones(n, np.int64), "side": np.ones(n, np.int64), "held": np.full(n, held), "reason": np.full(n, reason)}


def ev_of(n=N, **kw):
    d = {"atr": np.ones(n), "stop_l": None, "stop_s": None, "tgt_l": None, "tgt_s": None}
    d.update(kw)
    return d


def test_fixed_stop_every_random_trade_is_minus_one_r():
    # flat close 100, low 98.0 on every bar: a long at the close 100.0 (spread 0) has its stop 98.5 (1.5 x ATR 1.0) hit in the next bar at the stop price: R = -1.0 exactly
    ex = U.normalize_exit({"opposite_exits": False})
    r = LK.benchmark_frame(chart(lo=98.0), ev_of(), ex, 10, own_trades(), "u1", "H1", n_sets=20)
    z1 = r["per_zone"][1]
    assert r["n_sets"] == 20 and np.all(z1["n"] == 100) and np.allclose(z1["mean"], -1.0) and z1["emp"] == 0.0 and z1["k_pass"] == 0
    assert z1["p_count"] == pytest.approx(1.0 / 22.0)                                  # (0 + 1) / (20 + 2)
    assert r["per_zone"][2]["p_count"] == 0.0 and r["p_count_product"] == 0.0         # the unit has no trades in zones 2 and 3: it cannot classify there
    assert r["shortfall_share"] == 0.0 and r["hold_pool"].startswith("no bar limit")


def test_target_in_r_through_the_frame_and_break_even_and_trailing_blocks_run():
    # high 101.5 on every bar: with a 1 R target (fill 100 + 1.0 x 1.5) the target 101.5 is reached in the next bar: R = +1.0 exactly, stop before target inside a bar is not in play (low 99.9 above the stop 98.5)
    ex = U.normalize_exit({"opposite_exits": False, "target": {"mode": "r_multiple", "r": 1.0}})
    r = LK.benchmark_frame(chart(hi=101.5), ev_of(), ex, 10, own_trades(), "u2", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 100) and np.allclose(r["per_zone"][1]["mean"], 1.0)
    # break-even stop, trigger 1 R: bar k+1 reaches +1 R (high 101.5) and keeps the first stop; bar k+2 low 99.9 > stop (still 98.5? no: the stop is now the fill 100.0 from bar k+2, low 99.9 <= 100.0): exit at 100.0 = R 0
    ex = U.normalize_exit({"opposite_exits": False, "stop": {"mode": "breakeven"}})
    r = LK.benchmark_frame(chart(hi=101.5), ev_of(), ex, 10, own_trades(), "u3", "H1", n_sets=10)
    assert np.allclose(r["per_zone"][1]["mean"], 0.0) and np.all(r["per_zone"][1]["n"] == 100)
    # trailing line 99.5 on every bar (below the close): stop 99.5 from the fill bar; low 99.9 never reaches it, nothing ends: no trades, every set falls short
    ex = U.normalize_exit({"opposite_exits": False, "stop": {"mode": "trail_band", "comp": "t", "long_key": "x", "short_key": "x"}})
    r = LK.benchmark_frame(chart(), ev_of(stop_l=np.full(N, 99.5), stop_s=np.full(N, 99.5)), ex, 10, own_trades(), "u4", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 0) and r["shortfall_share"] == 1.0


def test_signal_path_exit_is_replaced_by_the_drawn_bar_limit_and_only_frames_have_none():
    # the unit's trades ended by an opposite signal after 3 bars: the random trades are limited to 3 bars: exit at the close of bar i + 3 (100.0), R = 0, 100 of them per set
    ex = U.normalize_exit({})
    r = LK.benchmark_frame(chart(), ev_of(), ex, 10, own_trades(reason=K.R_XCC, held=3), "u5", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 100) and np.allclose(r["per_zone"][1]["mean"], 0.0) and r["hold_pool"].startswith("signal-path exits")
    # no signal-path trade in the unit: from all its holding times
    r = LK.benchmark_frame(chart(), ev_of(), ex, 10, own_trades(reason=K.R_STOP, held=2), "u6", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 100) and r["hold_pool"].startswith("all holding times")
    # ONLY frame: no signal path exit, no bar limit: nothing ends on flat bars
    r = LK.benchmark_frame(chart(), ev_of(), U.normalize_exit({"opposite_exits": False}), 10, own_trades(held=2), "u7", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 0)


def test_same_seed_same_result_and_no_trades_no_benchmark():
    ex = U.normalize_exit({"opposite_exits": False})
    a = LK.benchmark_frame(chart(lo=98.0), ev_of(), ex, 10, own_trades(), "same", "H1", n_sets=8)
    b = LK.benchmark_frame(chart(lo=98.0), ev_of(), ex, 10, own_trades(), "same", "H1", n_sets=8)
    assert a["seeds"] == b["seeds"] and a["p_count_product"] == b["p_count_product"]
    z = LK.benchmark_frame(chart(), ev_of(), ex, 10, own_trades(n=0), "none", "H1", n_sets=8)
    assert z["reason"].startswith("no trades") and z["p_count_product"] == 0.0
