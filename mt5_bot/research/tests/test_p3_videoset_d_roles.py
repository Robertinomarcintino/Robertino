# -*- coding: utf-8 -*-
"""Tests of the role inventory (research/p3_videoset_d/roles.py): consistency with every rebuild's META outputs. No data is read, no strategy is run."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import roles  # noqa: E402

NAMES = {"supertrend", "chandelier", "ut_bot", "pivot_st", "ott", "hull_suite", "ai_neural_trend", "alphatrend", "cm_ultima", "cm_slingshot", "nw_rqk", "zlma_levels", "tma_overlay",
         "ml_adaptive_st", "ai_st_knn", "ml_nn_engine", "pro_scalper", "pattern_scan", "sr_logreg", "ict_turtle", "ict_unicorn"}


def test_roles_has_exactly_the_21_names():
    assert len(NAMES) == 21
    assert set(roles.ROLES) == NAMES


def test_roles_check():
    tot = roles.check()
    assert set(tot) == {"direction", "signal", "zone"}
    assert all(v >= 0 for v in tot.values())


def test_every_entry_has_the_documented_fields():
    for name, r in roles.ROLES.items():
        for f in ("direction", "signal", "zone", "own_levels", "own_exit", "bar_sizes", "warmup", "uses_volume", "not_available", "notes", "unused"):
            assert f in r, (name, f)
        for f in ("rule", "bars_formula", "bars_default", "measured_first_valid"):
            assert f in r["warmup"], (name, f)
        assert set(r["warmup"]["measured_first_valid"]) == set(roles.PAIRS)


# ---- start-up table guard: recompute the first-defined bars of the start-up keys on one real pair per indicator and compare with `_MEAS` (a later change of the base, e.g. the EMA, cannot leave the table stale silently)
import importlib  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from research.p3_videoset_d import harness as H  # noqa: E402

_PAIR_I = 0          # EURUSD D1, the shortest series; all three pairs were measured when the table was made (the full table can be re-made with the same rules)


def _first(arr, kind):
    a = np.asarray(arr)
    if kind == "event":
        idx = np.flatnonzero(a.astype(bool))
    elif kind == "side":
        idx = np.flatnonzero(np.nan_to_num(a.astype(np.float64)) != 0)
    else:
        idx = np.flatnonzero(~np.isnan(a.astype(np.float64)))
    return int(idx[0]) if len(idx) else None


def _compute_pair(name):
    sym, tf = H.REAL_PAIRS[_PAIR_I]
    mod = importlib.import_module("research.p3_videoset_d.ind_" + name)
    kw = {}
    if name == "ict_turtle":                      # published higher size 60 is not larger than the chart size: the measured condition (see roles._CONDITIONS)
        kw = {"tf_minutes": 1440, "higher_tf_minutes": 10080}
    return mod, mod.compute(H.real_bars(sym, tf, 100000), **kw)


@pytest.mark.parametrize("name", sorted(NAMES))
def test_startup_keys_first_defined_match_the_table(name):
    mod, out = _compute_pair(name)
    w = roles.ROLES[name]["warmup"]
    for k in w["startup_keys"]:
        got = _first(out[k], mod.META["outputs"][k]["kind"])
        assert got == roles._MEAS[name][k][_PAIR_I], (name, k, got, roles._MEAS[name][k][_PAIR_I])
    if "window_start_measured" not in w:
        vals = [roles._MEAS[name][k][_PAIR_I] for k in w["startup_keys"]]
        want = max(v for v in vals if v is not None) if w["startup_agg"] == "max" else min(v for v in vals if v is not None)
        assert w["measured_first_startup"][roles.PAIRS[_PAIR_I]] == want


def test_startup_check_text_is_equal_or_explained():
    odd = {n: r["warmup"]["startup_check"] for n, r in roles.ROLES.items() if r["warmup"]["startup_check"] != "equal on all three pairs"}
    assert set(odd) == {"sr_logreg", "ict_turtle", "ict_unicorn"}, odd


# ---- test_warmup: the index of the LAST bar that does not count (the test engine discards signals on bars <= this value); figures from the code's lengths
_WINDOWED = {"ict_turtle", "ict_unicorn"}


def _stored_tf(name):
    return 15 if name == "ict_turtle" else None


@pytest.mark.parametrize("name", sorted(NAMES))
def test_test_warmup_default_equals_stored_value(name):
    w = roles.ROLES[name]["warmup"]
    assert roles.test_warmup(name, tf_minutes=_stored_tf(name)) == w["test_bars"]
    assert isinstance(w["test_bars_formula"], str) and w["test_bars_formula"]


@pytest.mark.parametrize("name", sorted(NAMES - _WINDOWED))
def test_test_bars_not_below_the_startup_end(name):
    w = roles.ROLES[name]["warmup"]
    assert w["test_bars"] >= w["bars_default"], name
    if w["startup_agg"] == "max":                     # sr_logreg uses min (first pivot of the market): not comparable
        for k in w["startup_keys"]:
            first = roles._MEAS[name][k][_PAIR_I]
            assert first is not None and first <= w["test_bars"] + 1, (name, k, first, w["test_bars"])


def test_test_warmup_errors():
    with pytest.raises(ValueError):
        roles.test_warmup("no_such_indicator")
    with pytest.raises(ValueError):
        roles.test_warmup("ict_turtle")                                  # tf_minutes missing
    with pytest.raises(ValueError):
        roles.test_warmup("ict_turtle", tf_minutes=60)                   # published higher size 60 is not larger than the chart size
    with pytest.raises(ValueError):
        roles.test_warmup("supertrend", {"no_such_param": 1})


def test_test_warmup_params_override_inside_the_formula():
    assert roles.test_warmup("supertrend", {"periods": 20}) == 19
    assert roles.test_warmup("ai_st_knn", {"learn_window": 500}) == 2050 + 510
    assert roles.test_warmup("ml_nn_engine", {"response": "Fast"}) == 249            # 60 + 5 + 60 + 100 = 225 < 249
    assert roles.test_warmup("ml_nn_engine", {"response": "Smooth"}) == 160 + 13 + 60 + 220
    for htf, tf, want in ((240, 60, 10), (1440, 60, 23), (10080, 240, 41), (43200, 1440, 29)):       # start bar S = max(N-1, mss_len, atr_len-1); the figure is S - 1
        assert roles.test_warmup("ict_turtle", {"higher_tf_minutes": htf}, tf_minutes=tf) == want - 1
        assert roles.test_warmup("ict_turtle", {"higher_tf_minutes": htf, "window_from": "published", "from_bar0": True}, tf_minutes=tf) == want
    assert roles.test_warmup("ict_turtle", {"higher_tf_minutes": 240, "window_from": "published"}, tf_minutes=60) == 4900 + 4 - 1
    assert roles.test_warmup("ict_turtle", tf_minutes=15) == 9
    assert roles.test_warmup("ict_unicorn") == 98
    assert roles.test_warmup("ict_unicorn", {"window_from": "published", "from_bar0": True}) == 99
    assert roles.test_warmup("ict_unicorn", {"window_from": "published"}) == 3100


def test_learning_figures_follow_from_the_code():
    sym, tf = H.REAL_PAIRS[_PAIR_I]
    bars = H.real_bars(sym, tf, 100000)
    # ai_st_knn: the oldest sample position of the full list must hold all four components
    knn = importlib.import_module("research.p3_videoset_d.ind_ai_st_knn").compute(bars)
    oldest = roles.test_warmup("ai_st_knn") - 10 * (1000 // 10 + 1)
    assert all(not np.isnan(np.asarray(knn[k])[oldest]) for k in ("pc1", "pc2", "pc3", "pc4"))
    assert any(np.isnan(np.asarray(knn[k])[oldest - 1]) for k in ("pc1", "pc2", "pc3", "pc4"))
    # ml_nn_engine: `warm` samples resolved first on the formula bar
    nn = importlib.import_module("research.p3_videoset_d.ind_ml_nn_engine").compute(bars)
    res = np.asarray(nn["resolved_samples"])
    assert int(np.flatnonzero(res >= 150)[0]) == 100 + 8 + 60 + 150 == roles.test_warmup("ml_nn_engine")
