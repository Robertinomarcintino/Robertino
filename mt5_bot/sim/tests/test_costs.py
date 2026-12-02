"""Tests for sim/costs.py (cost model cm-mt5-0.1). Fixtures are tiny hand-written TSVs."""
import numpy as np
import pytest

from sim import costs

REAL = "/home/user/robertino-mt5-data/mt5bot_export_quicktest/small/spread_by_hour_ticks.tsv"

HEADER = "symbol\tweekday\thour\tn_ticks\tn_days\tspread_min\tp25\tmedian\tp75\tp90\tp99\tmax\tpoint\tdigits\n"


def _row(sym, wd, hr, n_days, med, point="0.00001"):
    return f"{sym}\t{wd}\t{hr}\t10\t{n_days}\t0\t0\t{med}\t0\t0\t0\t0\t{point}\t5\n"


@pytest.fixture
def tsv(tmp_path):
    p = tmp_path / "sp.tsv"
    rows = [_row("XXX", 0, 0, 1, 10), _row("XXX", 0, 1, 1, 20), _row("XXX", 0, 1, 3, 30),  # dup: last wins
            _row("XXX", 2, 5, 2, 40), _row("XXX", 4, 23, 1, 0)]
    p.write_text(HEADER + "".join(rows))
    return p


def test_table_last_row_wins_and_gap_fill(tsv):
    st = costs.SpreadTable.from_tsv(tsv)
    assert st.tables["XXX"][0, 1] == 30                     # last duplicate
    assert np.isnan(st.tables["XXX"][1, 1])
    # weighted median of [10 (w1), 30 (w3), 40 (w2), 0 (w1)] : sorted 0(1),10(1),30(3),40(2); half = 3.5 -> 30
    assert st.overall["XXX"] == 30
    # time: Monday 1970-01-05 01:00 -> t = 4*86400 + 3600 ; weekday formula
    t = np.array([4 * 86400 + 3600, 5 * 86400 + 3600])      # Mon 01h, Tue 01h (no data -> overall)
    assert list(costs.weekday_hour(t)[0]) == [0, 1]
    assert list(st.median_points("XXX", t)) == [30, 30]
    t2 = np.array([4 * 86400 + 0])
    assert st.median_points("XXX", t2)[0] == 10
    np.testing.assert_allclose(st.spread_price("XXX", t2, 0.00001), [10 * 0.00001])


def test_stress_slip_min_one_point(tsv):
    st = costs.SpreadTable.from_tsv(tsv)
    t_fri23 = np.array([(4 + 4) * 86400 + 23 * 3600])        # Friday (weekday 4) 23h: median 0
    assert costs.weekday_hour(t_fri23)[0][0] == 4
    np.testing.assert_allclose(st.stress_slip_price("XXX", t_fri23, 1e-5), [1e-5])   # floor 1 point
    t_mon1 = np.array([4 * 86400 + 3600])                     # median 30 -> 15 points
    np.testing.assert_allclose(st.stress_slip_price("XXX", t_mon1, 1e-5), [15e-5])


def test_commission_default_and_flag():
    assert costs.COMMISSION_MEASURED is False
    assert costs.commission_price("EURUSD") == 0.0
    assert costs.commission_price("EURUSD", {"EURUSD": 0.00007}) == 0.00007
    assert costs.commission_price("GBPUSD", {"EURUSD": 0.00007}) == 0.0
    assert "not yet measured" in costs.commission_notice()
    assert costs.cost_info()["cost_model"] == "cm-mt5-0.1"


import os


@pytest.mark.skipif(not os.path.exists(REAL), reason="real tick spread file absent")
def test_real_table_loads():
    st = costs.SpreadTable.from_tsv(REAL)
    assert {"EURUSD", "AUDUSD", "GBPUSD"} <= set(st.symbols())
    t = np.arange(0, 7 * 86400, 3600)
    sp = st.spread_price("EURUSD", t)
    assert np.all(np.isfinite(sp)) and np.all(sp >= 0)
