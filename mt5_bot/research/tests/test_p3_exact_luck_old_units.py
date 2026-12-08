# -*- coding: utf-8 -*-
"""R1 (round six): units of the frames that existed before part E, with the default entry, get the benchmark of the main copy (``luck.benchmark_unit``) - their luck table is the same, every column, as
the table written by the code of commit c4353a8. Golden file: written by that commit's code from the fixture list in luck_golden_fixture.py."""
import sys
from pathlib import Path

import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import luck_golden_fixture as GF  # noqa: E402
from research.p3_exact import luck as LK  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_round2 import fixture_unit  # noqa: E402


def test_old_frame_units_give_the_luck_table_of_commit_c4353a8_in_every_column(tmp_path):
    new = GF.run(tmp_path)
    old = pd.read_csv(Path(__file__).resolve().parent / "golden_luck_by_unit_c4353a8.csv", comment="#")
    assert list(new.columns) == list(old.columns) and len(new) == len(old) == 6
    skip = [c for c in old.columns if "seconds" in c]
    pd.testing.assert_frame_equal(new.drop(columns=skip), old.drop(columns=skip), check_exact=True)
    assert (new["n_sets"] == 12).all() and all(len(str(x).split(";")) == 2 for x in new["seeds"])          # two seeds, as the main copy


def test_routing_old_units_to_benchmark_unit_and_new_frames_or_pullback_to_benchmark_frame():
    base = fixture_unit()
    assert LK.needs_frame_benchmark(base) is False
    d = base.to_dict()
    d["exit"] = {"sides": "long"}
    assert LK.needs_frame_benchmark(U.Unit.from_dict(d)) is False
    d["exit"] = {"opposite_exits": False}
    assert LK.needs_frame_benchmark(U.Unit.from_dict(d)) is True                    # a new frame (E: the ONLY frames)
    d["exit"] = {"stop": {"mode": "breakeven", "trigger_r": 1.0}}
    assert LK.needs_frame_benchmark(U.Unit.from_dict(d)) is True
    d["exit"] = {"target": {"mode": "r_multiple", "r": 2.0}}
    assert LK.needs_frame_benchmark(U.Unit.from_dict(d)) is True
    d["exit"] = {"structure": {"L": 5}}
    assert LK.needs_frame_benchmark(U.Unit.from_dict(d)) is True
    d = base.to_dict()
    d["entry_mode"] = {"mode": "pullback", "level": 0.5, "wait": 5, "trigger": "close_back"}
    assert LK.needs_frame_benchmark(U.Unit.from_dict(d)) is True


def test_benchmark_frame_refuses_a_unit_with_a_bar_limit():
    with pytest.raises(ValueError):
        LK.benchmark_frame(None, {}, {"max_bars": 5}, 0, {}, "u", "H1", 4)
