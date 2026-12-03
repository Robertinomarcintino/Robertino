"""s3x session gaps on M15: break detection at 45 minutes, weekend flag, daily ATR from M15 bars without look-ahead, entries N1 / N2 / N5, the not-yet-filled
condition, both stops, FADE target, exit at the last bar before the next break, fills and controls, twin series, small real-data smoke runs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_gaps import kernel_x as KX  # noqa: E402
from research.p3_gaps import libx as X  # noqa: E402
from research.p3_gaps import m15 as M  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402

DAY = 86400
BPD = 8                  # bars per server day in the hand-made series


def series(days=40, bpd=BPD, t0=0):
    """Flat M15 bars (open = close = 100, range 99..101) for ``days`` server days, ``bpd`` bars from 00:00 each day; one break per day, weekends not modelled."""
    t = np.concatenate([t0 + d * DAY + np.arange(bpd) * 900 for d in range(days)]).astype(np.int64)
    n = len(t)
    return t, np.full(n, 100.0), np.full(n, 101.0), np.full(n, 99.0), np.full(n, 100.0)


def first_bar(d, bpd=BPD):
    return d * bpd


def test_break_is_a_pause_of_more_than_45_minutes_between_bars():
    t = np.array([0, 900, 900 * 2 + 2700, 900 * 3 + 2700 + 3600], np.int64)       # pauses: 0, 2700 (not > 2700), 3600
    brk, pause = M.find_breaks(t)
    assert list(brk) == [3] and list(pause) == [3600]
    t2 = np.array([0, 900, 900 + 900 + 2701], np.int64)
    assert list(M.find_breaks(t2)[0]) == [2]


def test_weekend_flag_above_40_hours():
    t, o, h, l, c = series(40)
    t = t.copy()
    t[first_bar(20):] += 2 * DAY                                     # a two-day hole before day 20: pause > 40 hours
    b = M.break_arrays(t, o, h, l, c)
    wk = b["weekend"]
    assert wk[19] and wk.sum() == 1                                  # break index 19 = first bar of day 20
    t3 = series(40)[0].copy()
    t3[first_bar(20):] += 17 * 3600                                   # the daily pause of 22 h becomes 39 h: not a weekend
    assert M.break_arrays(t3, o, h, l, c)["weekend"].sum() == 0
    t3[first_bar(20):] += 3600 + 900                                  # 40 h 15 min
    assert M.break_arrays(t3, o, h, l, c)["weekend"].sum() == 1
    t3 = series(40)[0].copy()
    t3[first_bar(20):] += 17 * 3600
    assert M.break_arrays(t3, o, h, l, c)["weekend"].sum() == 0


def test_daily_atr_from_m15_bars_and_gap_arrays():
    t, o, h, l, c = series(40)
    j = first_bar(30)
    o[j] = 101.0
    h[j] = 101.5
    c[j] = 101.0
    b = M.break_arrays(t, o, h, l, c)
    k = list(b["j"]).index(j)
    assert b["A"][k] == pytest.approx(2.0) and b["dir"][k] == 1 and b["cprev"][k] == 100.0 and b["band"][k] == 2   # 1.0 / 2 = 0.5 A -> B2
    assert not b["weekend"][k]


def test_atr_uses_completed_days_only_no_lookahead():
    t, o, h, l, c = series(40)
    j = first_bar(30)
    base = M.daily_atr_for_bars(t, o, h, l, c, np.array([j]))[0]
    h2, l2, c2, o2 = h.copy(), l.copy(), c.copy(), o.copy()
    h2[j:] += 50.0                                                   # the day of the break and everything later changed
    l2[j:] -= 50.0
    c2[j:] += 7.0
    o2[j + 1:] += 3.0
    assert M.daily_atr_for_bars(t, o2, h2, l2, c2, np.array([j]))[0] == base
    h3 = h.copy()
    h3[first_bar(28):first_bar(29)] += 10.0                          # an earlier day changed: A changes
    assert M.daily_atr_for_bars(t, o, h3, l, c, np.array([j]))[0] != base


def test_atr_is_nan_before_14_days():
    t, o, h, l, c = series(20)
    assert np.isnan(M.daily_atr_for_bars(t, o, h, l, c, np.array([first_bar(5)]))[0])
    assert np.isfinite(M.daily_atr_for_bars(t, o, h, l, c, np.array([first_bar(16)]))[0])


def gap_world(open_gap=-3.0, day=30):
    """Flat series; from the first bar of ``day`` the whole level is shifted by ``open_gap`` (a gap of 1.5 A for A = 2), no other gap."""
    t, o, h, l, c = series(40)
    j = first_bar(day)
    for x in (o, h, l, c):
        x[j:] += open_gap
    return t, o, h, l, c, j


def ev_for(t, o, h, l, c):
    return X.events(t, o, h, l, c)


def test_events_band_and_session_end():
    t, o, h, l, c, j = gap_world(-3.0)
    ev = ev_for(t, o, h, l, c)
    assert len(ev) == 1 and ev["j"][0] == j and ev["dir"][0] == -1 and ev["band"][0] == 3 and ev["send"][0] == j + BPD - 1 and ev["cprev"][0] == 100.0


def sp(n, v=0.1):
    return np.full(n, v)


def test_entry_types_start_bars_and_fill_prices():
    t, o, h, l, c, j = gap_world(-3.0)
    ev = ev_for(t, o, h, l, c)
    n = len(t)
    for e, off in (("N1", 0), ("N2", 1), ("N5", 4)):
        sg, n0 = X.build_signals(("FADE", "B3", e, 1.0), ev, o, h, l, sp(n))
        assert n0 == 1 and sg["start"][0] == j + off
        assert sg["side"][0] == 1 and sg["fillp"][0] == pytest.approx(o[j + off] + 0.1) and sg["nt"][0] == 100.0
        assert sg["maxb"][0] == (j + BPD - 1) - (j + off) + 1                 # to the last bar before the next break
    sg, _ = X.build_signals(("FOLLOW", "B3", "N1", 0.5), ev, o, h, l, sp(n))
    assert sg["side"][0] == -1 and sg["fillp"][0] == pytest.approx(o[j]) and np.isnan(sg["nt"][0]) and sg["sd"][0] == 0.5


def test_n2_and_n5_only_if_the_gap_is_not_yet_filled():
    t, o, h, l, c, j = gap_world(-3.0)
    n = len(t)
    h[j + 1] = 100.2                                                  # bar j+1 reaches the close before the break (100): filled before the N5 bar, not before N2 bar j+1
    ev = ev_for(t, o, h, l, c)
    assert X.build_signals(("FADE", "B3", "N2", 1.0), ev, o, h, l, sp(n))[0] is not None
    sg, n0 = X.build_signals(("FADE", "B3", "N5", 1.0), ev, o, h, l, sp(n))
    assert sg is None and n0 == 1
    h[j] = 100.0                                                      # reaching the level exactly at the first bar counts as filled
    ev = ev_for(t, o, h, l, c)
    assert X.build_signals(("FADE", "B3", "N2", 1.0), ev, o, h, l, sp(n))[0] is None
    assert X.build_signals(("FADE", "B3", "N1", 1.0), ev, o, h, l, sp(n))[0] is not None


def test_entry_bar_outside_the_session_is_not_taken():
    t, o, h, l, c = series(40, bpd=3)                                 # sessions of 3 bars: N5 (bar +4) lies in the next session
    j = 30 * 3
    o[j], h[j] = 98.5, 99.0
    ev = X.events(t, o, h, l, c)
    n = len(t)
    assert X.build_signals(("FADE", "B2", "N5", 1.0), ev, o, h, l, sp(n))[0] is None
    assert X.build_signals(("FADE", "B2", "N2", 1.0), ev, o, h, l, sp(n))[0] is not None


def run(t, o, h, l, c, sg, spread=0.1):
    n = len(t)
    return KX.run_x(o, h, l, c, sp(n, spread), np.ones(n, bool), sg["start"], sg["fillp"], sg["side"], sg["nt"], sg["A"], sg["sd"], sg["maxb"])


def test_fade_target_stop_and_exit_at_the_last_bar_before_the_next_break():
    t, o, h, l, c, j = gap_world(-3.0)
    ev = ev_for(t, o, h, l, c)
    sg, _ = X.build_signals(("FADE", "B3", "N1", 1.0), ev, o, h, l, sp(len(t)))
    r = run(t, o, h, l, c, sg)
    assert r.status[0] == core.ST_OK and r.reason[0] == core.RS_TIME and r.i_exit[0] == j + BPD - 1 and r.dist[0] == pytest.approx(2.0)   # stop 1 A = 2.0
    assert r.fill[0] == pytest.approx(97.1)
    h[j + 3] = 100.4                                                  # the target (100) is reached on bar j+3
    r = run(t, o, h, l, c, sg)
    assert r.reason[0] == core.RS_TARGET and r.exit_px[0] == pytest.approx(100.0) and r.i_exit[0] == j + 3
    l[j + 2] = 94.0                                                   # the stop 97.1 - 2 = 95.1 is hit first
    r = run(t, o, h, l, c, sg)
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(95.1) and r.i_exit[0] == j + 2


def test_half_A_stop_and_stop_first_inside_a_bar():
    t, o, h, l, c, j = gap_world(-3.0)
    ev = ev_for(t, o, h, l, c)
    sg, _ = X.build_signals(("FADE", "B3", "N1", 0.5), ev, o, h, l, sp(len(t)))
    r = run(t, o, h, l, c, sg)
    assert r.dist[0] == pytest.approx(1.0)
    l[j + 1], h[j + 1] = 95.5, 100.5                                  # stop 96.1 and target 100 both inside the bar: stop first
    r = run(t, o, h, l, c, sg)
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(96.1)


def test_follow_has_no_target_and_short_side_pays_no_entry_spread():
    t, o, h, l, c, j = gap_world(-3.0)
    ev = ev_for(t, o, h, l, c)
    sg, _ = X.build_signals(("FOLLOW", "B3", "N1", 1.0), ev, o, h, l, sp(len(t)))
    r = run(t, o, h, l, c, sg)
    assert r.fill[0] == pytest.approx(97.0) and r.reason[0] == core.RS_TIME                      # no target, runs to the session end
    h[j + 2] = 100.0                                                  # the stop of the short is 97 + 2 = 99
    r = run(t, o, h, l, c, sg)
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(99.0) and r.i_exit[0] == j + 2


def test_gap_up_fade_is_short_and_follow_is_long():
    t, o, h, l, c, j = gap_world(+3.0)
    ev = ev_for(t, o, h, l, c)
    n = len(t)
    f, _ = X.build_signals(("FADE", "B3", "N1", 1.0), ev, o, h, l, sp(n))
    w, _ = X.build_signals(("FOLLOW", "B3", "N1", 1.0), ev, o, h, l, sp(n))
    assert f["side"][0] == -1 and w["side"][0] == 1 and w["fillp"][0] == pytest.approx(103.1)


def test_signal_arrays_use_nothing_after_the_entry_bar_twin():
    t, o, h, l, c, j = gap_world(-3.0)
    n = len(t)
    a, _ = X.build_signals(("FADE", "B3", "N2", 1.0), ev_for(t, o, h, l, c), o, h, l, sp(n))
    o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
    o2[j + 2:], h2[j + 2:], l2[j + 2:], c2[j + 2:] = 300.0, 400.0, 10.0, 50.0                     # everything after the entry bar j + 1 changed
    b, _ = X.build_signals(("FADE", "B3", "N2", 1.0), ev_for(t, o2, h2, l2, c2), o2, h2, l2, sp(n))
    for k in ("start", "fillp", "side", "nt", "A", "sd"):
        assert np.array_equal(a[k], b[k])


def test_definitions_48_unique_ids():
    ds = X.definitions()
    assert len(ds) == 48 and len({X.variant_id(d, "M15", "long", "index") for d in ds}) == 48


def test_break_records_fill_flags_and_control_and_incomplete_window():
    t, o, h, l, c, j = gap_world(-3.0)
    o[first_bar(32)] = 97.1                                            # an ordinary break (|g| = 0.05 A)
    rec = M.add_controls(M.break_records(t, o, h, l, c, "X"))
    g = rec[rec["dir"] != 0]
    assert len(g) == 1 and g["band"].iloc[0] == 3 and g["dir"].iloc[0] == -1
    assert g["fill"].iloc[0] == -1 or g["fill"].iloc[0] > -2
    tail = rec[rec["t"] >= t[first_bar(36)]]
    assert not tail["complete"].any()                                  # the last sessions have no complete 5-session window
    h[j + 2] = 100.0
    rec = M.break_records(t, o, h, l, c, "X")
    g = rec[rec["dir"] != 0].iloc[0]
    assert g["fill"] == 2 and g["adv_before"] == pytest.approx(1.0)


def test_part_a_guard_of_the_map_worker(tmp_path):
    from research.p3_gaps import gapmap as GM
    with pytest.raises(AssertionError):
        GM.assert_part_a(np.array([5, 10]), 10, "x")


def test_small_real_data_smoke_runs(tmp_path):
    from research.p3_atlas import common as C
    try:
        C.universe_table()
        from research.p3_gaps import run_m15map as R
        from research.p3_gaps import run_m15rules as R2
    except Exception as e:                                          # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    R.main(["--limit", "3", "--out", str(tmp_path / "a"), "--nproc", "1"])
    inst = pd.read_csv(tmp_path / "a" / "tables" / "m15m_instruments.csv", comment="#")
    assert (inst["t_last"] < inst["boundary_epoch"]).all()
    assert not list((tmp_path / "a").rglob("registry*"))
    R2.main(["--limit", "2", "--out", str(tmp_path / "b"), "--nproc", "1", "--n-sets", "5"])
    c = pd.read_csv(tmp_path / "b" / "tables" / "xr_counts.csv", comment="#")
    assert int(c[c["scope"] == "all"]["tested"].iloc[0]) % 48 == 0
