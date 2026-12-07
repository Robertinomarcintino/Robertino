# -*- coding: utf-8 -*-
"""Luck expectation (PLAN 11.6 point 3): deterministic seeds from the unit id, the benchmark through the same three-zone rule, a list without trades gives 0. Hand-made daily bars across the three zones."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import luck as LK  # noqa: E402
from research.p3_exact import stats as ST  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from research.p3_exact import zones as Z  # noqa: E402

DAY = 86400
N = 3000


def chart():
    t0 = (1451606400 // DAY) * DAY                       # 2016-01-01
    i = np.arange(N)
    c = 100.0 + 5.0 * np.sin(i / 50.0) + 2.0 * np.sin(i / 9.0) + 0.001 * i
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c) + 0.4, np.minimum(o, c) - 0.4
    return E.ChartData(symbol="TST", tf="D1", t=t0 + i * DAY, o=o, h=h, l=l, c=c, sp=np.full(N, 0.02), ok=np.ones(N, bool), comm=0.03, track="long")


RULE = U.normalize_exit({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.5}})


def trades_of(ch, every=8):
    idx = np.arange(30, N - 1, every)
    lo, sh = np.zeros(N, bool), np.zeros(N, bool)
    lo[idx[::2]] = True
    sh[idx[1::2]] = True
    atr = E.atr_of(ch, 14)
    tr, _ = E.simulate(ch, lo, sh, np.zeros(N, bool), np.zeros(N, bool), exit_rule=RULE, atr=atr, warmup=14)
    return tr, atr


def test_the_chart_reaches_all_three_zones_and_the_unit_trades_in_each():
    ch = chart()
    tr, _ = trades_of(ch)
    assert set(np.unique(tr["zone"])) == {1, 2, 3} and all((tr["zone"] == z).sum() >= 30 for z in (1, 2, 3))


def test_luck_is_deterministic_for_a_fixed_unit_id_and_changes_with_it():
    ch = chart()
    tr, atr = trades_of(ch)
    a = LK.benchmark_unit(ch, atr, 14, tr, "S1|TST|D1", "D1", n_sets=60)
    b = LK.benchmark_unit(ch, atr, 14, tr, "S1|TST|D1", "D1", n_sets=60)
    c = LK.benchmark_unit(ch, atr, 14, tr, "S2|TST|D1", "D1", n_sets=60)
    assert a["p_luck"] == b["p_luck"] and a["seeds"] == b["seeds"] and np.array_equal(a["classified"], b["classified"])
    for z in (1, 2, 3):
        assert np.array_equal(a["per_zone"][z]["mean"], b["per_zone"][z]["mean"], equal_nan=True)
    assert a["seeds"] != c["seeds"] and not np.array_equal(a["per_zone"][1]["mean"], c["per_zone"][1]["mean"], equal_nan=True)
    assert a["n_sets"] == 60 and 0.0 <= a["p_luck"] <= 1.0


def test_luck_sets_have_the_units_trade_counts_and_pass_through_the_same_rule():
    ch = chart()
    tr, atr = trades_of(ch)
    res = LK.benchmark_unit(ch, atr, 14, tr, "S1|TST|D1", "D1", n_sets=80)
    for z in (1, 2, 3):
        p = res["per_zone"][z]
        assert p["target"] == int((tr["zone"] == z).sum())
        assert (p["n"] <= p["target"]).all() and p["n"].mean() >= 0.9 * p["target"]       # at most the unit's count; position blocking can make a set slightly smaller (reported as shortfall)
    need = Z.min_trades("D1")
    by_hand = np.ones(80, bool)
    for z in (1, 2, 3):
        p = res["per_zone"][z]
        with np.errstate(invalid="ignore"):
            by_hand &= (p["mean"] > 0) & (p["n"] >= need) & (p["t"] >= ST.T_MIN)
    assert np.array_equal(by_hand, res["classified"]) and res["p_luck"] == pytest.approx(by_hand.mean())
    assert 0.0 <= res["shortfall_share"] <= 1.0


def test_luck_random_entries_start_after_the_warmup_end_and_keep_the_direction_mix():
    ch = chart()
    tr, atr = trades_of(ch)
    # warm-up past the first zone's start: with the warm-up end beyond bar 1500 no random entry can lie before it, so zone 1 sets hold fewer or no trades
    res = LK.benchmark_unit(ch, atr, 1500, tr, "S1|TST|D1", "D1", n_sets=30)
    assert res["per_zone"][1]["n"].max() < res["per_zone"][1]["target"]
    assert res["per_zone"][2]["n"].mean() > 0 and not res["classified"].any()


def test_a_unit_without_trades_gives_zero_luck():
    ch = chart()
    tr, atr = trades_of(ch)
    empty = {k: (v[:0] if isinstance(v, np.ndarray) else v) for k, v in tr.items()}
    r = LK.benchmark_unit(ch, atr, 14, empty, "S1|TST|D1", "D1", n_sets=20)
    assert r["p_luck"] == 0.0 and r["n_sets"] == 0 and r["reason"]
    assert LK.expected_by_luck([r, r]) == 0.0
    assert LK.expected_by_luck([]) == 0.0


def test_expected_number_is_the_sum_of_the_shares():
    assert LK.expected_by_luck([{"p_luck": 0.25}, {"p_luck": 0.5}, {"p_luck": 0.0}]) == pytest.approx(0.75)


def test_default_number_of_sets_is_plan_section_5_not_the_earlier_code_default():
    import inspect
    assert LK.N_SETS == 1000                                       # PLAN section 5 (A4); the earlier benchmark code defaults to 500 and is not changed
    assert inspect.signature(LK.benchmark_unit).parameters["n_sets"].default == 1000
