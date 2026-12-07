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
