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
