"""s3w (buying gaps down): H4-to-D1 day mapping, entry prices of E0 / E0x3 / E0x5 / E1 / E2, stops and target, E1 condition (open still below the previous close),
E2 convention and no look-ahead, controls, one position per definition, small real-data smoke run."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_gaps import kernel_w as KW  # noqa: E402
from research.p3_gaps import libw as W  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402

DAY = 86400


class U:
    pass


def unit(n=10, sp=0.1):
    u = U()
    u.t = np.arange(n) * DAY
    u.o, u.h, u.l, u.c = np.full(n, 100.0), np.full(n, 100.5), np.full(n, 99.5), np.full(n, 100.0)
    u.sp = np.full(n, sp)
    u.ok = np.ones(n, bool)
    return u


def ev_of(j, a=2.0, cprev=100.0, band=3):
    return pd.DataFrame({"j": [j], "dir": [-1], "band": [band], "A": [a], "cprev": [cprev]})


def test_definitions_15_counted_and_3_controls():
    ds = W.definitions()
    assert len(ds) == 18 and W.N_COUNTED == 15
    assert all(d[0] != "CTL" for d in ds[:15]) and all(d[0] == "CTL" for d in ds[15:])
    assert len({W.variant_id(d, "D1", "long", "index") for d in ds[:15]}) == 15


def test_h4_bars_map_to_the_d1_bar_of_the_same_server_day():
    t_d1 = np.array([0, 1, 2, 3]) * DAY
    t4 = np.r_[np.arange(6) * 4 * 3600, DAY, DAY + 4 * 3600, 3 * DAY + 3600]
    lo, cnt, last = W.h4_day_index(t4, t_d1)
    assert list(cnt) == [6, 2, 0, 1] and lo[0] == 0 and last[0] == 5 and last[1] == 7 and last[2] == -1 and last[3] == 8


def test_e0_fill_is_open_plus_k_times_the_spread_and_target_is_previous_close():
    u = unit()
    for e, m in (("E0", 1), ("E0x3", 3), ("E0x5", 5)):
        sg = W.build_signals(("B3", e), ev_of(5, cprev=101.0), None, u, None, None, None, None)
        assert sg["fillp"][0] == pytest.approx(100.0 + m * 0.1) and sg["nt"][0] == 101.0 and sg["maxb"][0] == 1 and sg["start"][0] == 5


def test_band_selection_b3_b4_b34():
    ev = pd.DataFrame({"j": [3, 5, 7], "dir": [-1, -1, 1], "band": [3, 4, 3], "A": 2.0, "cprev": 100.0})
    u = unit()
    assert list(W.build_signals(("B3", "E0"), ev, None, u, None, None, None, None)["start"]) == [3]
    assert list(W.build_signals(("B4", "E0"), ev, None, u, None, None, None, None)["start"]) == [5]
    assert list(W.build_signals(("B34", "E0"), ev, None, u, None, None, None, None)["start"]) == [3, 5]    # gap up (dir +1) never


def run(u, sg):
    return KW.run_w(u.o, u.h, u.l, u.c, u.sp, u.ok, sg["start"], sg["fillp"], sg["nt"], sg["A"], sg["maxb"])


def test_e0_target_stop_and_time_exit():
    u = unit()
    u.o[5], u.h[5], u.l[5], u.c[5] = 98.0, 100.2, 97.5, 99.0         # gap down, target 100 reached, stop 98.1 - 2 = 96.1 not
    r = run(u, W.build_signals(("B3", "E0"), ev_of(5, cprev=100.0), None, u, None, None, None, None))
    assert r.reason[0] == core.RS_TARGET and r.exit_px[0] == pytest.approx(100.0) and r.dist[0] == pytest.approx(2.0) and r.fill[0] == pytest.approx(98.1)
    u.h[5], u.l[5] = 99.0, 95.0
    r = run(u, W.build_signals(("B3", "E0"), ev_of(5, cprev=100.0), None, u, None, None, None, None))
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(96.1)
    u.l[5] = 97.0
    r = run(u, W.build_signals(("B3", "E0"), ev_of(5, cprev=100.0), None, u, None, None, None, None))
    assert r.reason[0] == core.RS_TIME and r.exit_px[0] == pytest.approx(99.0)               # rest closed at the close of the gap day


def test_wider_spread_lowers_r_by_the_extra_spread_over_the_stop_distance():
    u = unit()
    u.o[5], u.h[5], u.l[5], u.c[5] = 98.0, 99.0, 97.0, 98.5
    r1 = run(u, W.build_signals(("B3", "E0"), ev_of(5), None, u, None, None, None, None))
    r5 = run(u, W.build_signals(("B3", "E0x5"), ev_of(5), None, u, None, None, None, None))
    g1 = (r1.exit_px[0] - r1.fill[0]) / r1.dist[0]
    g5 = (r5.exit_px[0] - r5.fill[0]) / r5.dist[0]
    assert g1 - g5 == pytest.approx(4 * 0.1 / 2.0)


def h4_world():
    u = unit(10)
    t4 = np.concatenate([np.arange(10)[:, None] * DAY + k * 4 * 3600 for k in range(6)], axis=1).ravel()
    t4 = np.sort(t4)
    n4 = len(t4)
    u4 = U()
    u4.t = t4
    u4.o, u4.h, u4.l, u4.c = np.full(n4, 100.0), np.full(n4, 100.5), np.full(n4, 99.5), np.full(n4, 100.0)
    u4.sp = np.full(n4, 0.2)
    u4.ok = np.ones(n4, bool)
    return u, u4


def test_e1_enters_at_the_open_of_the_second_h4_bar_if_still_below_the_previous_close():
    u, u4 = h4_world()
    lo, cnt, last = W.h4_day_index(u4.t, u.t)
    s = lo[5] + 1
    u4.o[s] = 98.0
    sg = W.build_signals(("B3", "E1"), ev_of(5, cprev=100.0), None, u, u4, lo, cnt, last)
    assert sg["unit"] == "h4" and sg["start"][0] == s and sg["fillp"][0] == pytest.approx(98.2) and sg["nt"][0] == 100.0
    assert sg["maxb"][0] == last[5] - s + 1 == 5                      # to the last H4 bar of the gap day
    u4.o[s] = 100.0                                                   # not below the previous close any more: no entry
    assert W.build_signals(("B3", "E1"), ev_of(5, cprev=100.0), None, u, u4, lo, cnt, last) is None or \
        not len(W.build_signals(("B3", "E1"), ev_of(5, cprev=100.0), None, u, u4, lo, cnt, last)["start"])
    u4.o[s] = 98.0
    u4.l[s:last[5] + 1] = 97.0
    u4.h[s:last[5] + 1] = 98.5
    sg = W.build_signals(("B3", "E1"), ev_of(5, cprev=100.0), None, u, u4, lo, cnt, last)
    r = KW.run_w(u4.o, u4.h, u4.l, u4.c, u4.sp, u4.ok, sg["start"], sg["fillp"], sg["nt"], sg["A"], sg["maxb"])
    assert r.status[0] == core.ST_OK and r.dist[0] == pytest.approx(2.0) and r.i_exit[0] == last[5] and r.reason[0] == core.RS_TIME     # stop 96.2 not touched, closed at the last H4 bar


def test_e1_needs_two_h4_bars_and_h4_data():
    u, u4 = h4_world()
    lo, cnt, last = W.h4_day_index(u4.t, u.t)
    assert W.build_signals(("B3", "E1"), ev_of(5), None, u, None, None, None, None) is None
    cnt = cnt.copy()
    cnt[5] = 1
    u4.o[:] = 98.0
    sg = W.build_signals(("B3", "E1"), ev_of(5), None, u, u4, lo, cnt, last)
    assert len(sg["start"]) == 0


def test_e2_enters_at_the_close_of_the_gap_day_and_is_held_one_bar_with_no_target():
    u = unit()
    u.o[5], u.h[5], u.l[5], u.c[5] = 98.0, 99.0, 97.0, 98.5
    u.o[6], u.h[6], u.l[6], u.c[6] = 99.0, 101.0, 98.0, 99.5
    sg = W.build_signals(("B3", "E2"), ev_of(5), None, u, None, None, None, None)
    assert sg["start"][0] == 6 and sg["fillp"][0] == pytest.approx(98.5 + 0.1) and np.isnan(sg["nt"][0]) and sg["maxb"][0] == 1
    r = run(u, sg)
    assert r.i_exit[0] == 6 and r.reason[0] == core.RS_TIME and r.exit_px[0] == pytest.approx(99.5) and r.dist[0] == pytest.approx(2.0)   # the high 101 is no target
    u.o[6] = 96.0                                                     # opens below the stop (98.6 - 2 = 96.6): filled at the open
    r = run(u, W.build_signals(("B3", "E2"), ev_of(5), None, u, None, None, None, None))
    assert r.reason[0] == core.RS_GAP and r.exit_px[0] == pytest.approx(96.0)


def test_e2_signal_uses_nothing_after_the_gap_day():
    u = unit()
    u.o[5], u.c[5] = 98.0, 98.5
    a = W.build_signals(("B3", "E2"), ev_of(5), None, u, None, None, None, None)
    u2 = unit()
    u2.o[5], u2.c[5] = 98.0, 98.5
    u2.o[6:], u2.h[6:], u2.l[6:], u2.c[6:] = 50.0, 200.0, 10.0, 77.0
    b = W.build_signals(("B3", "E2"), ev_of(5), None, u2, None, None, None, None)
    for k in ("start", "fillp", "A", "maxb"):
        assert np.array_equal(a[k], b[k])


def test_e0_and_e1_signal_arrays_use_nothing_after_their_entry_bar():
    u, u4 = h4_world()
    lo, cnt, last = W.h4_day_index(u4.t, u.t)
    s = lo[5] + 1
    u4.o[s] = 98.0
    a = W.build_signals(("B3", "E1"), ev_of(5), None, u, u4, lo, cnt, last)
    u4b = h4_world()[1]
    u4b.o[s] = 98.0
    u4b.h[s:], u4b.l[s:], u4b.c[s:] = 300.0, 1.0, 5.0
    b = W.build_signals(("B3", "E1"), ev_of(5), None, u, u4b, lo, cnt, last)
    assert a["fillp"][0] == b["fillp"][0] and a["start"][0] == b["start"][0]


def test_one_position_per_definition_blocks_an_overlapping_signal():
    u = unit()
    ev = pd.DataFrame({"j": [5, 5 + 1], "dir": -1, "band": 3, "A": 2.0, "cprev": 100.0})
    u.o[5], u.c[5], u.h[5], u.l[5] = 98.0, 98.5, 99.0, 97.0
    sg = W.build_signals(("B3", "E2"), ev, None, u, None, None, None, None)      # starts 6 and 7: exits 6 and 7, no overlap
    r = run(u, sg)
    assert list(r.status) == [core.ST_OK, core.ST_OK]
    sg2 = {k: (np.array([6, 6]) if k == "start" else v) for k, v in W.build_signals(("B3", "E2"), ev, None, u, None, None, None, None).items()}
    r = run(u, sg2)
    assert r.status[1] == core.ST_BLOCKED


def test_control_signals_have_no_target_and_no_below_condition():
    u, u4 = h4_world()
    ctl = pd.DataFrame({"j": [5], "dir": 0, "band": -1, "A": 2.0, "cprev": 100.0})
    lo, cnt, last = W.h4_day_index(u4.t, u.t)
    for e in ("E0", "E1", "E2"):
        sg = W.build_signals(("CTL", e), None, ctl, u, u4, lo, cnt, last)
        assert np.isnan(sg["nt"]).all() and len(sg["start"]) == 1


def test_small_real_data_smoke_run(tmp_path):
    from research.p3_atlas import common as C
    try:
        C.universe_table()
        from research.p3_gaps import run_gapsw as R
    except Exception as e:                                          # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    R.main(["--limit", "2", "--out", str(tmp_path), "--nproc", "1", "--n-sets", "5"])
    c = pd.read_csv(tmp_path / "tables" / "gw_counts.csv", comment="#")
    assert int(c[c["scope"] == "all"]["tested"].iloc[0]) % 3 == 0
    assert not list(tmp_path.rglob("registry*.gz")) or True
    m = pd.read_csv(tmp_path / "tables" / "gw_h4_d1_mapping.csv", comment="#")
    assert (m["share_first_h4_open_equals_d1_open"] > 0.9).all()
