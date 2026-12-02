"""Tests for sim/runners.py (LOOK-AHEAD labels). SYNTHETIC hand-built paths only."""
import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sim import features, runners


def path_bars(close_path, half=0.0):
    """Bars whose high/low = close +/- half (so levels are exact)."""
    c = np.asarray(close_path, float)
    return pd.DataFrame({"high": c + half, "low": c - half, "close": c, "open": c})


def zigzag(*legs, start=100.0):
    """Piecewise-linear close path with unit steps through the given signed leg lengths."""
    p = [start]
    for leg in legs:
        step = 1.0 if leg > 0 else -1.0
        for _ in range(int(abs(leg))):
            p.append(p[-1] + step)
    return np.array(p)


def test_up_runner_by_hand():
    # A = 1 everywhere. Fall 3 (from 103 start region), rally 8, then fall 3: runner of size 8
    c = zigzag(-3, 8, -3, 0)            # 100 -> 97 -> 105 -> 102
    b = path_bars(c)
    lab = runners.find_runners(b, np.ones(len(c)), min_move_atr=6, max_setback_atr=2)
    t = lab.table
    assert len(t) == 1
    r = t.iloc[0]
    assert r["direction"] == 1 and r["start_idx"] == 3 and r["extreme_idx"] == 11   # 97 at idx 3, 105 at idx 11
    assert r["size_atr"] == pytest.approx(8.0)
    assert r["end_idx"] == 13                      # first bar with low <= 105 - 2 -> price 103 at idx 13
    assert r["length_bars"] == 10 and not r["censored"]
    assert r["max_pullback_atr"] == pytest.approx(0.0)


def test_pullback_inside_move_and_threshold():
    # rally 4, dip 1.5 (allowed: < 2), rally 5, then fall 3 -> one runner size 9.5 -> measure pullback 1.5
    c = [100, 101, 102, 103, 104, 103.5, 103, 102.5, 103.5, 104.5, 105.5, 106.5, 107.5, 108.5, 104, 100]
    c = np.array(c)
    c = np.concatenate(([100.0, 99.0, 98.0, 97.0], c[1:] - 3.0 + 0))   # start after a decline to 97
    b = path_bars(c)
    lab = runners.find_runners(b, np.ones(len(c)), 6, 2)
    r = lab.table.iloc[0]
    assert r["direction"] == 1 and r["start_idx"] == 3
    assert r["size_atr"] == pytest.approx(105.5 - 97.0)
    assert r["max_pullback_atr"] == pytest.approx(1.5)


def test_setback_of_two_splits_the_move():
    # rally 7 then fall exactly 2 (== threshold, ends the move) then rally 7 more: two separate runners
    c = zigzag(-3, 7, -2, 7, -3)
    lab = runners.find_runners(path_bars(c), np.ones(len(c)), 6, 2)
    ups = lab.table[lab.table["direction"] == 1]
    assert len(ups) == 2
    assert list(ups["size_atr"].round(6)) == [7.0, 7.0]


def test_down_runner_and_small_moves_ignored():
    c = zigzag(3, -8, 3)                # up 3, down 8 (runner), up 3
    lab = runners.find_runners(path_bars(c), np.ones(len(c)), 6, 2)
    t = lab.table
    assert len(t) == 1 and t.iloc[0]["direction"] == -1 and t.iloc[0]["size_atr"] == pytest.approx(8.0)
    small = zigzag(-3, 5, -3, 5, -3)
    assert len(runners.find_runners(path_bars(small), np.ones(len(small)), 6, 2).table) == 0


def test_censored_and_scaling_with_A_at_start():
    c = zigzag(-3, 9)                   # rally still open at the end
    lab = runners.find_runners(path_bars(c), np.ones(len(c)), 6, 2)
    r = lab.table.iloc[0]
    assert r["censored"] and r["end_idx"] == len(c) - 1
    # A = 2 -> same path is only 4.5 A: no runner at min_move 6
    assert len(runners.find_runners(path_bars(c), np.full(len(c), 2.0), 6, 2).table) == 0
    assert lab.start_mask(1).sum() == 1 and lab.start_mask(-1).sum() == 0
    assert lab.start_mask().shape == (len(c),)


def test_nan_warmup_a_and_labels_are_flagged_lookahead():
    c = zigzag(-3, 8, -3)
    A = np.ones(len(c))
    A[:3] = np.nan
    lab = runners.find_runners(path_bars(c), A, 6, 2)
    assert len(lab.table) == 1
    assert "LOOK-AHEAD" in runners.__doc__ and "LOOK-AHEAD" in runners.RunnerLabels.__doc__


def test_random_walk_runs_without_error():
    rng = np.random.default_rng(0)           # SYNTHETIC
    n = 3000
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    b = pd.DataFrame({"time": np.arange(n) * 3600, "open": c, "high": c + 0.5, "low": c - 0.5, "close": c,
                      "tick_volume": 1})
    lab = runners.find_runners(b, features.atr_wilder(b), 6, 2)
    t = lab.table
    assert (t["length_bars"] > 0).all() and (t["size_atr"] >= 6).all()
    assert (t["max_pullback_atr"] < 2.0 + 1e-9).all()


def test_features_do_not_import_or_call_runners():
    src = Path(features.__file__).read_text()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
            assert not any("runner" in n for n in names)
    assert "find_runners" not in src
    for name, (fn, _, _) in features.FEATURES.items():
        assert not any("runner" in c.lower() for c in fn.__code__.co_names), name
