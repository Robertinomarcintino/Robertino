# -*- coding: utf-8 -*-
"""DEV-2 engine addition: optional ``lock_r`` on the break-even stop (E2). Once the trigger is reached the stop moves to fill + lock_r x R (long) / fill - lock_r x R (short) from the NEXT bar on,
instead of the fill. lock_r absent or 0 = the old break-even, unchanged. Hand-made bars as in test_p3_exact_exits: high = open + 0.1, low = open - 0.1, spread 0.2, ATR 2, first stop 1.0 x ATR.
Long fill 100.2 (ask), R = 2.0, trigger (1.0 R) at 102.2; short fill 100.0 (bid), R = 2.0, trigger at 98.0. Every number worked out by hand."""
import sys
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_exits import run  # noqa: E402
from test_p3_exact_mechanics import FLAT, mk  # noqa: E402


def test_lock_long_stop_moves_to_fill_plus_lock_from_the_next_bar_and_exits_with_the_locked_profit():
    # bar 4 high 102.3 >= 102.2 -> from bar 5 the stop is 100.2 + 0.25 x 2.0 = 100.7; bar 5 opens 101.0 (above the stop), low 100.6 <= 100.7 -> exit 100.7, R = (100.7 - 100.2) / 2 = +0.25
    b = mk(FLAT, {4: {"h": 102.3}, 5: {"o": 101.0, "h": 101.1, "l": 100.6, "c": 101.0}})
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, lock_r=0.25)
    assert len(r["r"]) == 1 and r["ie"][0] == 2 and r["ix"][0] == 5 and r["reason"][0] == K.R_TRAIL
    assert r["fill"][0] == pytest.approx(100.2) and r["dist"][0] == pytest.approx(2.0) and r["exit_px"][0] == pytest.approx(100.7) and r["r"][0] == pytest.approx(0.25)
    # the same bars without the lock: stop 100.2, bar 5 low 100.6 stays above it -> no exit on bar 5
    r0 = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert r0["ix"][0] != 5


def test_lock_long_gap_below_the_locked_stop_exits_at_the_open():
    # bar 5 opens 100.5 (bid) < 100.7 -> gap exit at the open 100.5: R = (100.5 - 100.2) / 2 = +0.15
    b = mk(FLAT, {4: {"h": 102.3}, 5: {"o": 100.5, "h": 100.6, "l": 100.4, "c": 100.5}})
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, lock_r=0.25)
    assert r["ix"][0] == 5 and r["reason"][0] == K.R_GAP and r["exit_px"][0] == pytest.approx(100.5) and r["r"][0] == pytest.approx(0.15)


def test_lock_short_mirror():
    # bar 4 low 97.9 <= 98.0 -> from bar 5 the stop is 100.0 - 0.5 = 99.5; bar 5 ask open 99.0 + 0.2 = 99.2 (below the stop), ask high 99.4 + 0.2 = 99.6 >= 99.5 -> exit 99.5, R = (100.0 - 99.5) / 2 = +0.25
    b = mk(FLAT, {4: {"l": 97.9}, 5: {"o": 99.0, "h": 99.4, "l": 98.9, "c": 99.0}})
    r = run(b, short_idx=[2], stop_mode="breakeven", trigger_r=1.0, lock_r=0.25)
    assert len(r["r"]) == 1 and r["ix"][0] == 5 and r["reason"][0] == K.R_TRAIL
    assert r["fill"][0] == pytest.approx(100.0) and r["exit_px"][0] == pytest.approx(99.5) and r["r"][0] == pytest.approx(0.25)


def test_lock_trigger_bar_keeps_the_first_stop_and_before_the_trigger_nothing_changes():
    # trigger never reached: first stop 98.2 acts on bar 5 (low 98.0) -> -1 R, with or without the lock
    b = mk(FLAT, {5: {"l": 98.0}})
    for lock in (0.0, 0.25, 0.5):
        r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, lock_r=lock)
        assert r["ix"][0] == 5 and r["exit_px"][0] == pytest.approx(98.2) and r["r"][0] == pytest.approx(-1.0)
    # trigger bar 4 (high 102.3) also trades down to 100.6: still the first stop 98.2 in that bar -> no exit on bar 4
    b = mk(FLAT, {4: {"h": 102.3, "l": 100.6}})
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, lock_r=0.25)
    assert r["ix"][0] > 4


def test_lock_zero_equals_the_old_break_even_on_every_column():
    b = mk(FLAT, {4: {"h": 102.3, "l": 100.1}, 5: {"o": 100.5, "h": 100.6, "l": 100.1, "c": 100.5}})
    a = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    z = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, lock_r=0.0)
    for k in ("ie", "ix", "fill", "dist", "exit_px", "r", "reason"):
        assert list(a[k]) == list(z[k])


def test_lock_with_a_larger_trigger():
    # trigger 1.5 R = 103.2, lock 0.5 R = 101.2: bar 4 high 103.3 -> bar 5 opens 102.0, low 101.1 <= 101.2 -> exit 101.2, R = +0.5
    b = mk(FLAT, {4: {"h": 103.3}, 5: {"o": 102.0, "h": 102.1, "l": 101.1, "c": 102.0}})
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.5, lock_r=0.5)
    assert r["ix"][0] == 5 and r["exit_px"][0] == pytest.approx(101.2) and r["r"][0] == pytest.approx(0.5)


def _be(**extra):
    st = {"mode": "breakeven", "atr_len": 14, "mult": 1.5, "trigger_r": 1.0}
    st.update(extra)
    return {"stop": st}


def test_normalize_drops_lock_zero_so_earlier_units_keep_their_hash_and_keeps_a_real_lock():
    assert U.canonical(U.normalize_exit(_be(lock_r=0.0))) == U.canonical(U.normalize_exit(_be()))
    assert "lock_r" not in U.normalize_exit(_be())["stop"]
    assert U.normalize_exit(_be(lock_r=0.25))["stop"]["lock_r"] == 0.25
    assert U.canonical(U.normalize_exit(_be(lock_r=0.25))) != U.canonical(U.normalize_exit(_be()))


@pytest.mark.parametrize("bad", [-0.1, 1.0, 1.5])
def test_normalize_refuses_a_lock_below_zero_or_at_or_above_the_trigger(bad):
    with pytest.raises(ValueError):
        U.normalize_exit(_be(lock_r=bad))
