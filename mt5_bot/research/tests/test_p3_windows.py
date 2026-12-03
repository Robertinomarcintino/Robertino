# -*- coding: utf-8 -*-
"""Tests of the Q6 time windows (programme v1.17 s3m). Synthetic bars only (never market data)."""
import datetime as dt
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_windows_numba_tests")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_indicators import kernel as K, pipeline as IPIPE  # noqa: E402
from research.p3_m15 import common as M, lib as M15LIB  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups.sim import core, pipeline as SPIPE  # noqa: E402
from research.p3_windows import lib, windows as W  # noqa: E402
from sim.features import atr_wilder  # noqa: E402


def srv(y, mo, d, h, mi=0):
    """epoch of a server-clock timestamp (the data store the server clock as if it were UTC)."""
    return int(pd.Timestamp(year=y, month=mo, day=d, hour=h, minute=mi).value // 10 ** 9)


def in_w(y, mo, d, h, win, mi=0):
    return bool(W.bar_mask(np.array([srv(y, mo, d, h, mi)]), win)[0])


# ----------------------------------------------------------------------------------------------- membership by UTC
def test_us_rule_dates():
    assert W.us_dst_dates(2023) == (dt.date(2023, 3, 12), dt.date(2023, 11, 5))
    assert W.us_dst_dates(2007) == (dt.date(2007, 3, 11), dt.date(2007, 11, 4))
    assert W.us_dst_dates(2006) == (dt.date(2006, 4, 2), dt.date(2006, 10, 29))
    assert W.us_dst_dates(2000) == (dt.date(2000, 4, 2), dt.date(2000, 10, 29))
    assert W.us_dst_dates(1999) == (dt.date(1999, 4, 4), dt.date(1999, 10, 31))


@pytest.mark.parametrize("year, spring, autumn", [(2023, (3, 12), (11, 5)), (2024, (3, 10), (11, 3)), (2008, (3, 9), (11, 2)), (2006, (4, 2), (10, 29)), (2001, (4, 1), (10, 28))])
def test_offset_on_both_sides_of_each_switch(year, spring, autumn):
    sm, sd = spring
    am, ad = autumn
    # Friday before the spring switch: winter, server = UTC+2; Monday after: summer, UTC+3
    fri = dt.date(year, sm, sd) - dt.timedelta(days=2)
    mon = dt.date(year, sm, sd) + dt.timedelta(days=1)
    assert W.server_offset_hours(np.array([srv(fri.year, fri.month, fri.day, 15)]))[0] == 2
    assert W.server_offset_hours(np.array([srv(mon.year, mon.month, mon.day, 15)]))[0] == 3
    # W1 13:00-17:59 UTC: 15:00 server on the Friday is 13:00 UTC (in); 15:00 on the Monday is 12:00 UTC (out); 16:00 is 13:00 UTC (in)
    assert in_w(fri.year, fri.month, fri.day, 15, "W1") and not in_w(mon.year, mon.month, mon.day, 15, "W1") and in_w(mon.year, mon.month, mon.day, 16, "W1")
    assert in_w(fri.year, fri.month, fri.day, 19, "W1", 59) and not in_w(fri.year, fri.month, fri.day, 20, "W1")      # winter: 17:59 UTC = 19:59 server
    # autumn: Friday before is summer (UTC+3), Monday after winter (UTC+2)
    fri = dt.date(year, am, ad) - dt.timedelta(days=2)
    mon = dt.date(year, am, ad) + dt.timedelta(days=1)
    assert W.server_offset_hours(np.array([srv(fri.year, fri.month, fri.day, 15)]))[0] == 3
    assert W.server_offset_hours(np.array([srv(mon.year, mon.month, mon.day, 15)]))[0] == 2
    assert not in_w(fri.year, fri.month, fri.day, 15, "W1") and in_w(fri.year, fri.month, fri.day, 16, "W1")
    assert in_w(mon.year, mon.month, mon.day, 15, "W1") and not in_w(mon.year, mon.month, mon.day, 14, "W1")


def test_window_edges_in_utc_minutes():
    # winter day (UTC+2): server 15:00 = 13:00 UTC
    assert in_w(2023, 1, 10, 15, "W1") and in_w(2023, 1, 10, 19, "W1", 45) and not in_w(2023, 1, 10, 20, "W1") and not in_w(2023, 1, 10, 14, "W1", 45)
    # summer day (UTC+3): server 10:00 = 07:00 UTC (W2 starts), server 12:45 = 09:45 UTC (last M15 bar of W2), server 13:00 = 10:00 UTC (out)
    assert in_w(2023, 7, 10, 10, "W2") and in_w(2023, 7, 10, 12, "W2", 45) and not in_w(2023, 7, 10, 13, "W2") and not in_w(2023, 7, 10, 9, "W2", 45)
    # W3 00:00-05:59 UTC: summer server 03:00-08:59; winter server 02:00-07:59
    assert in_w(2023, 7, 10, 3, "W3") and in_w(2023, 7, 10, 8, "W3", 59) and not in_w(2023, 7, 10, 2, "W3", 59) and not in_w(2023, 7, 10, 9, "W3")
    assert in_w(2023, 1, 10, 2, "W3") and in_w(2023, 1, 10, 7, "W3", 59) and not in_w(2023, 1, 10, 1, "W3", 59) and not in_w(2023, 1, 10, 8, "W3")


def test_the_three_windows_are_disjoint_and_a_full_day_window_is_everything():
    t = srv(2023, 1, 1, 0) + 900 * np.arange(96 * 400)
    ms = [W.bar_mask(t, w) for w in W.WINDOWS]
    assert not (ms[0] & ms[1]).any() and not (ms[0] & ms[2]).any() and not (ms[1] & ms[2]).any()
    assert W.in_window_minutes(W.utc_minute_of_day(t), W.TEST_ONLY_FULL_DAY).all()
    # share of M15 bars: W1 5 h, W2 3 h, W3 6 h of 24
    assert abs(ms[0].mean() - 5 / 24) < 0.01 and abs(ms[1].mean() - 3 / 24) < 0.01 and abs(ms[2].mean() - 6 / 24) < 0.01


# ----------------------------------------------------------------------------------------------- synthetic series
def frame(tf="M15", days=60, seed=1, p0=1.1, vol=0.0008, start=(2023, 1, 2)):
    step = 900 if tf == "M15" else 3600
    per = 96 if tf == "M15" else 24
    rng = np.random.default_rng(seed)
    t0 = srv(*start, 0)
    t = []
    for d in range(days):
        day = t0 + 86400 * d
        if ((day // 86400) + 3) % 7 >= 5:
            continue
        t.extend(day + step * np.arange(per))
    t = np.array(t, np.int64)
    n = len(t)
    c = p0 * np.exp(np.cumsum(rng.normal(0, vol, n)))
    o = np.empty(n)
    o[0] = p0
    o[1:] = c[:-1]
    sp = np.abs(rng.normal(0, vol * 0.4, n))
    df = pd.DataFrame({"time": t, "open": o, "high": np.maximum(o, c) + sp, "low": np.minimum(o, c) - sp, "close": c,
                       "tick_volume": rng.integers(50, 500, n).astype(np.int64)})
    df.attrs["broken_bar_rule"] = "D-046"
    return df


def h1_from(m):
    k = m["time"].to_numpy() - m["time"].to_numpy() % 3600
    g = m.groupby(k)
    out = pd.DataFrame({"time": g["time"].first().index.to_numpy(np.int64), "open": g["open"].first().to_numpy(), "high": g["high"].max().to_numpy(),
                        "low": g["low"].min().to_numpy(), "close": g["close"].last().to_numpy(), "tick_volume": g["tick_volume"].sum().to_numpy()})
    out.attrs["broken_bar_rule"] = "D-046"
    return out


def unit_of(fr, tf, sym="SYN"):
    t = fr["time"].to_numpy(np.int64)
    n = len(t)
    return V.Unit(sym, tf, t, *(fr[k].to_numpy(np.float64) for k in ("open", "high", "low", "close")), atr_wilder(fr),
                  np.full(n, 0.00002), np.ones(n, bool), 0.00001, True, 0, fr)


SETUPS_TESTED = ["S1", "S4", "S13", "I1", "I9", "I13"]


def sig_of(fr, setup):
    mod = lib.SS if setup in lib.S_SETUPS else lib.SI
    return mod.build(fr, "H1", setup)


@pytest.mark.parametrize("setup", SETUPS_TESTED)
def test_a_signal_outside_the_window_never_trades(setup):
    fr = frame("M15", days=300, seed=5, vol=0.0015)
    u = unit_of(fr, "M15")
    sig = sig_of(fr, setup)
    assert len(sig) >= 8
    swh, swl = core.swing_known(u.h, u.l)
    ecl = ech = None
    if setup in lib.SI.EC_K:
        ecl, ech = K.channel(u.l, u.h, lib.SI.EC_K[setup])
    n_all = 0
    for win in W.WINDOWS:
        mask = W.bar_mask(u.t, win)
        sf = W.window_signals(sig, mask)
        assert mask[sf["i_sig"].to_numpy()].all() and len(sf) < len(sig)
        res = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, K.signal_arrays(sf), K.EXITS["E1"], ecl, ech)
        ok = np.nonzero(res.status == core.ST_OK)[0]
        n_all += len(ok)
        # the signal of every trade is a signal of the filtered list, hence opens inside the window
        assert set(sf["i_sig"].to_numpy()[ok]) <= set(np.nonzero(mask)[0])
        if len(ok) and setup not in ("I13",):                        # the entry bar of a next-open entry is the bar after the signal bar
            assert mask[res.i_ent[ok] - 1].all()
    assert n_all > 0


def run_both(worker_new, worker_old, tf, fr, defs_old, tmp_path, source):
    """Run the new worker with the 24-hour window and the published worker on the same synthetic unit; return both trade files."""
    row = {"symbol": "SYN", "file_name": "syn"}
    d_new, d_old = tmp_path / "new", tmp_path / "old"
    setups = list(dict.fromkeys(s for s, _, _ in defs_old))
    task_new = {"tf": tf, "track": "long", "group": "g", "row": row, "inst_idx": 0, "raw": str(d_new), "defs": lib.definitions(setups, windows=("W24",))}
    task_old = {"tf": tf, "track": "long", "group": "g", "row": row, "inst_idx": 0, "raw": str(d_old), "defs": defs_old, "source": source}
    r1 = worker_new(task_new)
    r0 = worker_old(task_old)
    assert not r1["errors"] and not r0["errors"], (r1["errors"], r0["errors"])
    from research.p3_setups.sim.pipeline import cell_dir
    f1 = np.load(cell_dir(d_new, tf, "long", "g") / (r1["name"] + ".trades.npz"))
    f0 = np.load(cell_dir(d_old, tf, "long", "g") / (r0["name"] + ".trades.npz"))
    return f1, f0, task_new["defs"], defs_old


def compare_trades(f1, f0, defs_new, defs_old):
    idx_new = {(s, f, e): k for k, (s, f, w, e) in enumerate(defs_new)}
    n_trades = 0
    for k0, (s, f, e) in enumerate(defs_old):
        if f == "trend_session":                      # not part of Q6
            continue
        k1 = idx_new[(s, f, e)]
        m1, m0 = f1["d"] == k1, f0["d"] == k0
        assert m1.sum() == m0.sum(), (s, f, e)
        n_trades += int(m1.sum())
        for key in ("side", "i_entry", "t_entry", "t_exit", "r", "r_gross", "stop_a", "tgt_a", "floor", "reason", "bars", "etype"):
            assert np.array_equal(f1[key][m1], f0[key][m0], equal_nan=True), (s, f, e, key)
        n_st = f0["funnel"].shape[1] - 2                  # the stage-3 kernel has fewer status codes than the stage-3f kernel; the extra ones stay zero
        assert np.array_equal(f1["funnel"][k1, 3:3 + n_st], f0["funnel"][k0, 2:]) and not f1["funnel"][k1, 3 + n_st:].any(), (s, f, e, "status counts")
        assert f1["funnel"][k1, 0] == f0["funnel"][k0, 0] and f1["funnel"][k1, 2] == f0["funnel"][k0, 1]
    return n_trades


@pytest.fixture()
def full_day_window(monkeypatch):
    monkeypatch.setitem(W.WINDOWS, "W24", W.TEST_ONLY_FULL_DAY)
    monkeypatch.setattr(lib, "WINDOW_NAMES", ("W24",))


def test_a_24_hour_window_equals_the_published_unfiltered_run_h1(tmp_path, monkeypatch, full_day_window):
    fr = frame("H1", days=700, seed=7, vol=0.003)
    u = unit_of(fr, "H1")
    monkeypatch.setattr(lib, "prep_unit", lambda row, tf, st: u)
    monkeypatch.setattr(V, "prep_unit", lambda row, tf, st: u)
    monkeypatch.setattr(lib.C, "cost_tables", lambda: (None, None))
    setups_s = ["S1", "S4", "S13"]
    setups_i = ["I1", "I9", "I13"]
    # stage-3 setups against the stage-3 worker, indicator families against the stage-3f worker (filters none and trend)
    for setups, worker_old, defs_fn, source in ((setups_s, SPIPE.inst_worker, lambda ss: [(s, f, e) for s in ss for f in core.filters_for("H1") for e in lib.exits_of(s)], "real"),
                                                (setups_i, IPIPE.inst_worker, lambda ss: [(s, f, e) for s in ss for f in core.filters_for("H1") for e in lib.exits_of(s)], None)):
        defs_old = defs_fn(setups)
        if source == "real":
            w_old = lambda task, _w=worker_old: _w(task)           # noqa: E731
        else:
            w_old = lambda task, _w=worker_old: _w({k: v for k, v in task.items() if k != "source"})    # noqa: E731
        f1, f0, dn, do = run_both(lib.inst_worker, w_old, "H1", fr, defs_old, tmp_path / ("s" if source else "i"), source)
        assert compare_trades(f1, f0, dn, do) > 50


def test_a_24_hour_window_equals_the_published_unfiltered_run_m15(tmp_path, monkeypatch, full_day_window):
    fr = frame("M15", days=150, seed=11, vol=0.0015)
    u = unit_of(fr, "M15")
    h1 = h1_from(fr)
    monkeypatch.setattr(lib, "prep_unit", lambda row, tf, st: u)
    monkeypatch.setattr(M, "prep_unit_m15", lambda row, st: u)
    monkeypatch.setattr(M, "load_h1", lambda fn: h1)
    monkeypatch.setattr(lib.C, "cost_tables", lambda: (None, None))
    monkeypatch.setattr(M15LIB.C, "cost_tables", lambda: (None, None))
    setups = ["S1", "S4", "S13", "I1", "I9", "I13"]
    defs_old = [(s, f, e) for s in setups for f in ("none", "trend") for e in lib.exits_of(s)]
    task_defs = lib.definitions(setups, windows=("W24",))
    row = {"symbol": "SYN", "file_name": "syn"}
    d_new, d_old = tmp_path / "new", tmp_path / "old"
    r1 = lib.inst_worker({"tf": "M15", "track": "long", "group": "g", "row": row, "inst_idx": 0, "raw": str(d_new), "defs": task_defs})
    r0 = M15LIB.inst_worker({"track": "long", "group": "g", "row": row, "inst_idx": 0, "raw": str(d_old), "defs": [(s, f, e) for s in setups for f in core.filters_for("H1") for e in lib.exits_of(s)]})
    assert not r1["errors"] and not r0["errors"]
    from research.p3_setups.sim.pipeline import cell_dir
    f1 = np.load(cell_dir(d_new, "M15", "long", "g") / (r1["name"] + ".trades.npz"))
    f0 = np.load(cell_dir(d_old, "M15", "long", "g") / (r0["name"] + ".trades.npz"))
    old_defs3 = [(s, f, e) for s in setups for f in core.filters_for("H1") for e in lib.exits_of(s)]
    idx_new = {(s, f, e): k for k, (s, f, w, e) in enumerate(task_defs)}
    n = 0
    for k0, (s, f, e) in enumerate(old_defs3):
        if f == "trend_session":
            continue
        k1 = idx_new[(s, f, e)]
        m1, m0 = f1["d"] == k1, f0["d"] == k0
        assert m1.sum() == m0.sum(), (s, f, e)
        n += int(m1.sum())
        for key in ("side", "i_entry", "t_entry", "t_exit", "r", "stop_a", "reason"):
            assert np.array_equal(f1[key][m1], f0[key][m0], equal_nan=True), (s, f, e, key)
    assert n > 50


# ----------------------------------------------------------------------------------------------- no look-ahead, benchmark pools
def twin(n_days=70, k_day=45):
    a = frame("M15", days=n_days, seed=21, vol=0.0015)
    t = a["time"].to_numpy(np.int64)
    k = int(np.searchsorted(t, t[0] + 86400 * k_day))
    b = a.copy()
    rng = np.random.default_rng(99)
    c = float(a["close"].iloc[k - 1]) * 1.04 * np.exp(np.cumsum(rng.normal(0, 0.003, len(a) - k)))
    o = np.concatenate([[float(a["close"].iloc[k - 1]) * 1.04], c[:-1]])
    b.loc[k:, "open"], b.loc[k:, "close"] = o, c
    b.loc[k:, "high"], b.loc[k:, "low"] = np.maximum(o, c) * 1.0005, np.minimum(o, c) * 0.9995
    return a, b, k


@pytest.mark.parametrize("setup", ["S4", "S5", "I1", "I9"])
@pytest.mark.parametrize("win", ["W1", "W2", "W3"])
def test_twin_series_windowed_signals_and_trades_before_the_split_do_not_depend_on_the_future(setup, win):
    a, b, k = twin()
    outs = []
    for fr in (a, b):
        h1 = h1_from(fr)
        up, dn = M.h1_trend_arrays(h1, fr["time"].to_numpy(np.int64))
        sig = M15LIB.with_h1_trend(sig_of(fr, setup), up, dn)
        sf = W.window_signals(core.apply_filter(sig, "trend", "H1"), W.bar_mask(fr["time"].to_numpy(np.int64), win))
        u = unit_of(fr, "M15")
        swh, swl = core.swing_known(u.h, u.l)
        ecl = ech = None
        if setup in lib.SI.EC_K:
            ecl, ech = K.channel(u.l, u.h, lib.SI.EC_K[setup])
        if setup in lib.S_SETUPS:
            res = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, core.signal_arrays(sf), core.EXITS["E1"])
        else:
            res = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, K.signal_arrays(sf), K.EXITS["E1"], ecl, ech)
        outs.append((sf, res))
    (sa, ra), (sb, rb) = outs
    cut = k - 2
    ma, mb = (sa["i_sig"].to_numpy() < cut), (sb["i_sig"].to_numpy() < cut)
    assert ma.sum() == mb.sum()
    cols = ["i_sig", "side", "entry_price", "stop_price", "A", "trend_ok"]
    pd.testing.assert_frame_equal(sa[ma][cols].reset_index(drop=True), sb[mb][cols].reset_index(drop=True))
    # trades that are over before the split are identical (signals are sorted by bar, so the first n rows are the same signals)
    n = int(ma.sum())
    closed_a = (np.asarray(ra.status)[:n] == core.ST_OK) & (np.asarray(ra.i_exit)[:n] < k)
    closed_b = (np.asarray(rb.status)[:n] == core.ST_OK) & (np.asarray(rb.i_exit)[:n] < k)
    assert (closed_a == closed_b).all()
    for f in ("i_ent", "i_exit", "fill", "exit_px", "dist"):
        assert np.allclose(np.asarray(getattr(ra, f))[:n][closed_a], np.asarray(getattr(rb, f))[:n][closed_a], equal_nan=True), f


def test_random_benchmark_pools_stay_inside_the_window_and_a_full_day_window_is_the_unrestricted_pool():
    fr = frame("M15", days=30, seed=3)
    u = unit_of(fr, "M15")
    bnd = int(u.t[len(u.t) // 2])
    base_a, base_b = lib.RB.eligible_pools_unwindowed(u.t, u.ok, u.A, bnd)
    for win in W.WINDOWS:
        pa, pb = lib.window_pools(u.t, u.ok, u.A, bnd, win)
        m = W.bar_mask(u.t, win)
        assert m[pa - 1].all() and m[pb - 1].all()                       # the signal bar before the random entry bar opens inside the window
        assert set(pa) <= set(base_a) and set(pb) <= set(base_b) and len(pa) < len(base_a)
    pa, pb = lib.window_pools(u.t, u.ok, u.A, bnd, W.TEST_ONLY_FULL_DAY)
    assert np.array_equal(pa, base_a) and np.array_equal(pb, base_b)
    assert lib.RB.eligible_pools is lib._ORIG_POOLS                      # the benchmark routine is the published one unless a worker patches it


def test_definition_space_counts():
    ds = lib.definitions(["S1", "I1", "I9"])
    assert len(ds) == len(set(ds)) == 2 * 3 * (len(lib.exits_of("S1")) + len(lib.exits_of("I1")) + len(lib.exits_of("I9")))
    assert {w for _, _, w, _ in ds} == {"W1", "W2", "W3"} and {f for _, f, _, _ in ds} == {"none", "trend"}
    assert lib.variant_id("S1", "none", "W2", "E1", "H1", "long", "fx_cross") == "S1-none-W2-E1-H1-long:fx_cross"
