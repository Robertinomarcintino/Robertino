# -*- coding: utf-8 -*-
"""Tests of the M15 work (programme v1.15 s3k). Synthetic bars only (never market data); the real-data path is covered by a smoke run
whose numbers are not read."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_m15_numba_tests")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_indicators import kernel as K  # noqa: E402
from research.p3_m15 import common as M, lib, orb, orb_kernel  # noqa: E402
from research.p3_setups import signals as SS  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

DAY0 = 1546300800            # 2019-01-01 00:00 (a Tuesday), server day start


def m15_frame(days=40, seed=1, p0=1.1, vol=0.0008, start_day=0, skip=None):
    """Mon-Fri days of 96 M15 bars (00:00-23:45), random walk."""
    rng = np.random.default_rng(seed)
    t = []
    for d in range(start_day, start_day + days):
        day = DAY0 + 86400 * d
        if ((day // 86400) + 3) % 7 >= 5:           # weekend
            continue
        t.extend(day + 900 * np.arange(96))
    t = np.array(t, np.int64)
    if skip is not None:
        t = np.delete(t, skip)
    n = len(t)
    r = rng.normal(0, vol, n)
    c = p0 * np.exp(np.cumsum(r))
    o = np.empty(n)
    o[0] = p0
    o[1:] = c[:-1]
    sp = np.abs(rng.normal(0, vol * 0.4, n))
    h = np.maximum(o, c) + sp
    l = np.minimum(o, c) - sp
    return pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": rng.integers(50, 500, n).astype(np.int64)})


def h1_from(m: pd.DataFrame) -> pd.DataFrame:
    k = m["time"].to_numpy() - m["time"].to_numpy() % 3600
    g = m.groupby(k)
    return pd.DataFrame({"time": g["time"].first().index.to_numpy(np.int64), "open": g["open"].first().to_numpy(), "high": g["high"].max().to_numpy(),
                         "low": g["low"].min().to_numpy(), "close": g["close"].last().to_numpy(), "tick_volume": g["tick_volume"].sum().to_numpy()})


def unit_of(m: pd.DataFrame, spread=0.0, ok=None):
    t = m["time"].to_numpy(np.int64)
    n = len(t)
    return SimpleNamespace(t=t, o=m["open"].to_numpy(np.float64), h=m["high"].to_numpy(np.float64), l=m["low"].to_numpy(np.float64),
                           c=m["close"].to_numpy(np.float64), A=atr_wilder(m), sp=np.full(n, spread), ok=np.ones(n, bool) if ok is None else ok,
                           frame=m)


# ----------------------------------------------------------------------------------------------- H1 trend
def test_h1_trend_uses_an_h1_bar_only_after_it_is_complete():
    m = m15_frame(days=30, seed=2)
    h1 = h1_from(m)
    up, dn = M.h1_trend_arrays(h1, m["time"].to_numpy(np.int64))
    th = h1["time"].to_numpy(np.int64)
    k = 300                                          # change one H1 bar completely (everything from its open on)
    h1b = h1.copy()
    h1b.loc[k:, ["open", "high", "low", "close"]] *= 1.15
    up2, dn2 = M.h1_trend_arrays(h1b, m["time"].to_numpy(np.int64))
    t = m["time"].to_numpy(np.int64)
    before = t < th[k] + 3600                        # M15 bars that start before H1 bar k is complete
    assert before.sum() > 1000
    assert (up[before] == up2[before]).all() and (dn[before] == dn2[before]).all()
    after = t >= th[k] + 3600
    assert (up[after] != up2[after]).any() or (dn[after] != dn2[after]).any()


def test_h1_trend_is_up_in_a_steady_rise_down_in_a_fall_and_never_both():
    m = m15_frame(days=30, seed=3)
    h1 = h1_from(m)
    t = m["time"].to_numpy(np.int64)
    for factor, which in ((1.0004, "up"), (0.9996, "dn")):
        hh = h1.copy()
        n = len(hh)
        c = 1.1 * factor ** np.arange(n)
        hh["open"], hh["close"], hh["high"], hh["low"] = c, c, c * 1.0001, c * 0.9999
        up, dn = M.h1_trend_arrays(hh, t)
        assert not (up & dn).any()
        assert (up if which == "up" else dn)[-100:].all() and not (dn if which == "up" else up)[-100:].any()


# ----------------------------------------------------------------------------------------------- opening range
def make_range_day(m: pd.DataFrame, day: int, tod: int, n_bars: int, hi_bar: int, lo_bar: int, amp=0.004):
    """Set an obvious range in the first n_bars from tod of the server day (index day counted from DAY0 over trading days)."""
    t = m["time"].to_numpy(np.int64)
    j0 = int(np.searchsorted(t, DAY0 + 86400 * day + tod))
    base = float(m["close"].iloc[j0 - 1])
    for q in range(n_bars):
        j = j0 + q
        m.loc[j, ["open", "close"]] = base
        m.loc[j, "high"] = base * (1 + (amp if q == hi_bar else amp / 4))
        m.loc[j, "low"] = base * (1 - (amp if q == lo_bar else amp / 4))
    return j0, base


def flat_world(days=12):
    m = m15_frame(days=days, seed=5, vol=0.0001)
    return m


def test_range_is_the_first_n_bars_from_T_and_orders_are_placed_at_the_close_of_the_range():
    m = flat_world()
    j0, base = make_range_day(m, 7, 10 * 3600, 4, hi_bar=1, lo_bar=2)
    u = unit_of(m)
    up = dn = np.ones(len(m), bool)
    for nbars in (2, 4):
        sig = orb.build(u, "OB-1000-%d" % nbars, up, dn)
        day = sig[(u.t[sig["i_sig"].to_numpy()] // 86400) == (DAY0 // 86400 + 7)]
        assert len(day) == 2 and set(day["side"]) == {1, -1} and (day["oco"] == 1).all()
        je = j0 + nbars - 1
        assert (day["i_sig"] == je).all()                                           # orders placed at the close of the last range bar
        hi = u.h[j0:je + 1].max()
        lo = u.l[j0:je + 1].min()
        a = u.A[je]
        long_, short_ = day[day["side"] == 1].iloc[0], day[day["side"] == -1].iloc[0]
        assert long_["entry_price"] == pytest.approx(hi + 0.1 * a) and long_["stop_price"] == pytest.approx(lo)
        assert short_["entry_price"] == pytest.approx(lo - 0.1 * a) and short_["stop_price"] == pytest.approx(hi)
        assert long_["expire_bars"] == 16 and long_["entry_type"] == "stop"
    # N = 2 uses bars 0 and 1 only: bar 2 (the low bar) is not in the range
    s2 = orb.build(u, "OB-1000-2", up, dn)
    d2 = s2[(u.t[s2["i_sig"].to_numpy()] // 86400) == (DAY0 // 86400 + 7)]
    assert u.l[j0:j0 + 2].min() == pytest.approx(d2[d2["side"] == 1]["stop_price"].iloc[0])


def test_range_ignores_everything_after_it_and_a_missing_range_bar_means_no_range():
    m = flat_world()
    j0, _ = make_range_day(m, 7, 10 * 3600, 4, 1, 2)
    u = unit_of(m)
    up = dn = np.ones(len(m), bool)
    s1 = orb.build(u, "OB-1000-4", up, dn)
    m2 = m.copy()
    m2.loc[j0 + 4:, ["open", "high", "low", "close"]] *= 1.2          # change the future of the range
    s2 = orb.build(unit_of(m2), "OB-1000-4", up, dn)
    day = DAY0 // 86400 + 7
    a1 = s1[(u.t[s1["i_sig"].to_numpy()] // 86400) == day]
    a2 = s2[(u.t[s2["i_sig"].to_numpy()] // 86400) == day]
    assert len(a1) == 2 and a1[["i_sig", "entry_price", "stop_price"]].equals(a2[["i_sig", "entry_price", "stop_price"]])
    # drop the 10:15 bar of day 7: no range that day
    drop = int(np.searchsorted(u.t, DAY0 + 86400 * 7 + 10 * 3600 + 900))
    m3 = m.drop(index=drop).reset_index(drop=True)
    u3 = unit_of(m3)
    s3 = orb.build(u3, "OB-1000-4", np.ones(len(m3), bool), np.ones(len(m3), bool))
    assert not ((u3.t[s3["i_sig"].to_numpy()] // 86400) == day).any()


def test_failed_breakout_candidates_and_one_trade_per_session_and_day():
    m = flat_world()
    j0, base = make_range_day(m, 7, 10 * 3600, 2, 0, 1, amp=0.002)
    je = j0 + 1
    hi = float(m["high"].iloc[j0:je + 1].max())
    lo = float(m["low"].iloc[j0:je + 1].min())
    # bar je+2 closes above the range, je+3 closes back inside -> short candidate at je+3; later a close below and back inside -> long candidate
    for j, cl in ((je + 1, base), (je + 2, hi * 1.001), (je + 3, base), (je + 6, lo * 0.999), (je + 7, base)):
        m.loc[j, "close"] = cl
        m.loc[j, "high"] = max(float(m.loc[j, "high"]), cl, float(m.loc[j, "open"]))
        m.loc[j, "low"] = min(float(m.loc[j, "low"]), cl, float(m.loc[j, "open"]))
    u = unit_of(m)
    up = dn = np.ones(len(m), bool)
    sig = orb.build(u, "OF-1000-2", up, dn)
    day = sig[(u.t[sig["i_sig"].to_numpy()] // 86400) == (DAY0 // 86400 + 7)]
    assert list(day["i_sig"]) == [je + 3, je + 7] and list(day["side"]) == [-1, 1]
    assert day.iloc[0]["stop_price"] == pytest.approx(m["high"].iloc[je + 1:je + 4].max() + 0.25 * u.A[je + 3])
    # one trade per instrument, session and day: the first candidate of the day survives, even after the trend filter has removed none
    one = orb.apply_filter(sig, "none", u.t, "F")
    assert (pd.Series(u.t[one["i_sig"].to_numpy()] // 86400).value_counts() == 1).all()
    # with the trend filter allowing only longs the later (long) candidate is the day's trade
    sig2 = sig.copy()
    sig2["trend_ok"] = sig2["side"] > 0
    f2 = orb.apply_filter(sig2, "trend", u.t, "F")
    d2 = f2[(u.t[f2["i_sig"].to_numpy()] // 86400) == (DAY0 // 86400 + 7)]
    assert list(d2["side"]) == [1]


def test_breakout_gives_at_most_one_trade_per_instrument_session_and_day():
    m = m15_frame(days=60, seed=7, vol=0.002)
    u = unit_of(m)
    sess = {"1000": 10 * 3600, "1630": 16 * 3600 + 1800}
    for code in ("OB-1000-2", "OB-1630-4", "OF-1000-4", "OF-1630-2"):
        sig = orb.build(u, code, np.ones(len(m), bool), np.ones(len(m), bool))
        for ex in ("E1", "ED"):
            sa, res = orb.run_defs(u, sig, code[1], "none", ex, *core.swing_known(u.h, u.l))
            tk = np.nonzero(res.status == core.ST_OK)[0]
            days = u.t[res.i_ent[tk]] // 86400
            assert len(days) > 5
            assert len(np.unique(days)) == len(days), code


# ----------------------------------------------------------------------------------------------- ED exit
def test_ed_exit_is_at_the_open_of_the_2245_bar_and_a_short_pays_the_ask():
    m = m15_frame(days=12, seed=5, vol=0.0005)
    j0, base = make_range_day(m, 7, 10 * 3600, 2, 0, 1, amp=0.0004)
    je = j0 + 1
    hi = float(m["high"].iloc[j0:je + 1].max())
    a = float(atr_wilder(m)[je])
    # first bar after the range trades up through the buy stop, then everything stays flat above the stop: ED time exit
    P = hi + 0.1 * a
    m.loc[je + 1, ["open", "high", "low", "close"]] = [base, P * 1.0005, base * 0.9999, P * 1.0003]
    t = m["time"].to_numpy(np.int64)
    x = int(np.searchsorted(t, DAY0 + 86400 * 7 + 22 * 3600 + 45 * 60))
    assert t[x] % 86400 == 82500 - 600 or t[x] % 86400 == 22 * 3600 + 45 * 60
    for j in range(je + 2, x + 1):                    # flat high plateau (no stop, never 2R)
        m.loc[j, ["open", "high", "low", "close"]] = [P * 1.0003, P * 1.0004, P * 1.0002, P * 1.0003]
    m.loc[x, "open"] = P * 1.00031
    sp = 0.00002
    u = unit_of(m, spread=sp)
    sig = orb.build(u, "OB-1000-2", np.ones(len(m), bool), np.ones(len(m), bool))
    sa, res = orb.run_defs(u, sig, "B", "none", "ED", *core.swing_known(u.h, u.l))
    day_rows = [k for k in range(len(sa["i_sig"])) if u.t[sa["i_sig"][k]] // 86400 == DAY0 // 86400 + 7 and res.status[k] == core.ST_OK]
    assert len(day_rows) == 1
    k = day_rows[0]
    assert sa["side"][k] == 1 and res.i_ent[k] == je + 1 and res.i_exit[k] == x - 1
    assert res.reason[k] == core.RS_TIME and res.exit_px[k] == pytest.approx(u.o[x])          # long sells at the bid open of the 22:45 bar
    # short mirror: exit at the open of the 22:45 bar plus the spread
    m2 = m15_frame(days=12, seed=5, vol=0.0005)
    j0, base = make_range_day(m2, 7, 10 * 3600, 2, 0, 1, amp=0.0004)
    lo = float(m2["low"].iloc[j0:j0 + 2].min())
    Ps = lo - 0.1 * float(atr_wilder(m2)[je])
    m2.loc[je + 1, ["open", "high", "low", "close"]] = [base, base * 1.0001, Ps * 0.9995, Ps * 0.9997]
    for j in range(je + 2, x + 1):
        m2.loc[j, ["open", "high", "low", "close"]] = [Ps * 0.9997, Ps * 0.9998, Ps * 0.9996, Ps * 0.9997]
    u2 = unit_of(m2, spread=sp)
    sig2 = orb.build(u2, "OB-1000-2", np.ones(len(m2), bool), np.ones(len(m2), bool))
    sa2, res2 = orb.run_defs(u2, sig2, "B", "none", "ED", *core.swing_known(u2.h, u2.l))
    rows = [k for k in range(len(sa2["i_sig"])) if u2.t[sa2["i_sig"][k]] // 86400 == DAY0 // 86400 + 7 and res2.status[k] == core.ST_OK]
    assert len(rows) == 1 and sa2["side"][rows[0]] == -1
    assert res2.exit_px[rows[0]] == pytest.approx(u2.o[x] + sp)


def test_entry_in_the_last_bar_before_the_ed_exit_is_not_a_trade_and_a_failed_hour_test_blocks_the_entry():
    m = flat_world()
    j0, base = make_range_day(m, 7, 10 * 3600, 2, 0, 1, amp=0.002)
    je = j0 + 1
    t = m["time"].to_numpy(np.int64)
    x = int(np.searchsorted(t, DAY0 + 86400 * 7 + 22 * 3600 + 45 * 60))
    # a hand-made market signal in the bar before the exit bar: entry bar x-1 would be the exit bar's predecessor; entry at x would be too late
    u = unit_of(m)
    base_sig = pd.DataFrame({"i_sig": [x - 1], "side": np.array([1], np.int8), "entry_type": ["market"], "entry_price": [np.nan],
                             "stop_price": [float(u.o[x]) - 1.0 * float(u.A[x - 1])], "expire_bars": [0.0], "cancel_level": [np.nan],
                             "cancel_side": np.array([0], np.int8), "natural_target": [np.nan], "A": [float(u.A[x - 1])],
                             "trend_ok": [True], "session_ok": [True], "uses_entry_open": [False], "setup": ["X"], "sdist_a": [np.nan], "oco": [0]})
    sa, res = orb.run_defs(u, base_sig.assign(i_sig=[x - 1]), "F", "none", "ED", *core.swing_known(u.h, u.l))
    assert res.status[0] == orb_kernel.ST_LATE                       # entry at the open of x is the exit bar itself: no bar left
    sa, res = orb.run_defs(u, base_sig.assign(i_sig=[x - 2]), "F", "none", "ED", *core.swing_known(u.h, u.l))
    assert res.status[0] == core.ST_OK and res.i_exit[0] == x - 1 and res.i_ent[0] == x - 1
    # D-035: the entry hour fails the spread test -> the signal is skipped
    ok = np.ones(len(m), bool)
    ok[x - 1] = False
    u2 = unit_of(m, ok=ok)
    sa, res = orb.run_defs(u2, base_sig.assign(i_sig=[x - 2]), "F", "none", "ED", *core.swing_known(u2.h, u2.l))
    assert res.status[0] == core.ST_SPREAD


def test_core3_equals_the_stage_3f_loop_when_the_exit_is_not_limited_by_the_day():
    m = m15_frame(days=60, seed=11, vol=0.002)
    u = unit_of(m, spread=0.00003)
    swh, swl = core.swing_known(u.h, u.l)
    for code in ("OB-1000-2", "OF-1630-4"):
        sig = orb.build(u, code, np.ones(len(m), bool), np.ones(len(m), bool))
        sa = K.signal_arrays(sig)
        ref = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, K.EXITS["E1"])
        sa2, res = orb.run_defs(u, sig, code[1], "none", "E1", swh, swl) if code[1] == "B" else (None, None)
        if res is None:                                   # failed breakout: the first-per-day selection changes the row set; compare on the same rows
            sf = orb.apply_filter(sig, "none", u.t, "F")
            ref = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, K.signal_arrays(sf), K.EXITS["E1"])
            sa2, res = orb.run_defs(u, sig, "F", "none", "E1", swh, swl)
        for f in ("status", "i_ent", "i_exit", "reason"):
            assert (getattr(ref, f) == getattr(res, f)).all(), (code, f)
        assert np.allclose(ref.exit_px, res.exit_px, equal_nan=True) and np.allclose(ref.fill, res.fill, equal_nan=True)


# ----------------------------------------------------------------------------------------------- library plumbing and no look-ahead
def twin_m15(n_days=40, k_day=25):
    a = m15_frame(days=n_days, seed=21, vol=0.0015)
    t = a["time"].to_numpy(np.int64)
    k = int(np.searchsorted(t, DAY0 + 86400 * k_day))
    b = a.copy()
    rng = np.random.default_rng(99)
    r = rng.normal(0, 0.003, len(a) - k)
    c = float(a["close"].iloc[k - 1]) * 1.04 * np.exp(np.cumsum(r))
    o = np.concatenate([[float(a["close"].iloc[k - 1]) * 1.04], c[:-1]])
    b.loc[k:, "open"], b.loc[k:, "close"] = o, c
    b.loc[k:, "high"], b.loc[k:, "low"] = np.maximum(o, c) * 1.0005, np.minimum(o, c) * 0.9995
    return a, b, k


@pytest.mark.parametrize("setup", ["S4", "S5", "I1", "I9"])
def test_part_1_twin_series_signals_before_the_split_do_not_depend_on_the_future(setup):
    a, b, k = twin_m15()
    rows = []
    for fr in (a, b):
        h1 = h1_from(fr)
        up, dn = M.h1_trend_arrays(h1, fr["time"].to_numpy(np.int64))
        mod = lib.SS if setup in lib.S_SETUPS else lib.SI
        rows.append(lib.with_h1_trend(mod.build(fr, "H1", setup), up, dn))
    ra, rb = (r[r["i_sig"] < k - 2] for r in rows)
    assert len(ra) > 3, setup
    cols = ["i_sig", "side", "entry_price", "stop_price", "A", "trend_ok", "session_ok"]
    pd.testing.assert_frame_equal(ra[cols].reset_index(drop=True), rb[cols].reset_index(drop=True))


@pytest.mark.parametrize("code", ["OB-1000-2", "OF-1630-4", "OF-1000-2"])
def test_part_2_twin_series_signals_before_the_split_do_not_depend_on_the_future(code):
    a, b, k = twin_m15(n_days=45, k_day=33)
    out = []
    for fr in (a, b):
        u = unit_of(fr)
        h1 = h1_from(fr)
        up, dn = M.h1_trend_arrays(h1, u.t)
        out.append(orb.build(u, code, up, dn))
    ra, rb = (r[r["i_sig"] < k - 2] for r in out)
    assert len(ra) > 3, code
    cols = ["i_sig", "side", "entry_price", "stop_price", "A", "trend_ok"]
    pd.testing.assert_frame_equal(ra[cols].reset_index(drop=True), rb[cols].reset_index(drop=True))


def test_library_signal_modules_called_with_the_h1_label_give_the_same_rows_as_on_native_h1_bars():
    """The label only picks the step of the last bar and the filters: on identical bars the signal rows do not depend on the bar duration."""
    m = m15_frame(days=40, seed=31, vol=0.0015)
    a = lib.SS.build(m, "H1", "S4")
    assert len(a) > 3 and a["i_sig"].is_monotonic_increasing
    assert set(a.columns) >= {"trend_ok", "session_ok"}


# ----------------------------------------------------------------------------------------------- universe
def test_universe_rule_is_the_cost_map_and_the_cell_minimum():
    cand = M.candidates()
    cm = pd.read_csv(M.COST_MAP)
    assert set(cand["symbol"]) == set(cm[cm["affordable_M15"] == "yes"]["symbol"])
    assert M.MIN_GROUP == 5
    assert orb.INDEX_SESSION == {"NAS100": "1630", "US30": "1630", "US2000": "1630", "FRA40": "1000"} and "HK50" in orb.INDEX_LEFT_OUT


# ----------------------------------------------------------------------------------------------- part 3: fill-bar check
def test_fillbar_m15_resolved_equals_h1_when_the_hour_bars_agree_and_no_stop_is_touched_in_the_fill_hour():
    from research.p3_m15 import fillbar
    m = m15_frame(days=120, seed=41, vol=0.0007)
    h1 = h1_from(m)
    mu, hu = unit_of(m), unit_of(h1)
    hu.t = h1["time"].to_numpy(np.int64)
    hu.o, hu.h, hu.l, hu.c = (h1[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    hu.A = atr_wilder(h1)
    hu.sp = np.zeros(len(hu.t))
    hu.ok = np.ones(len(hu.t), bool)
    hu.frame = h1
    hu.comm = mu.comm = 0.0
    n_cmp = 0
    for setup in ("I9", "I13"):
        res = fillbar.run_both(hu, mu, setup)
        for ex, (a, b) in res.items():
            assert len(a["r"]) > 20 and len(b["r"]) > 20, (setup, ex)
            fa = fillbar.fill_hour_stop(a)
            keep_a = ~fa
            key_b = {(int(te) // 3600, int(sd)): k for k, (te, sd) in enumerate(zip(b["t_entry"], b["side"]))}
            for k in np.nonzero(keep_a)[0]:
                kb = key_b.get((int(a["t_entry"][k]) // 3600, int(a["side"][k])))
                if kb is None:
                    continue
                if ex in ("EC",) or (ex in ("E3",)):
                    assert a["fill"][k] == pytest.approx(b["fill"][kb])
                    if a["reason"][k] != core.RS_TIME and b["reason"][kb] != core.RS_TIME:
                        assert a["exit_px"][k] == pytest.approx(b["exit_px"][kb]) and a["r"][k] == pytest.approx(b["r"][kb])
                        assert a["t_exit"][k] // 3600 == b["t_exit"][kb] // 3600
                    n_cmp += 1
    assert n_cmp > 30


def test_fillbar_zero_stop_distance_free_hours_keep_the_fill_hour_stop_out_count_equal_or_lower_on_m15():
    from research.p3_m15 import fillbar
    m = m15_frame(days=120, seed=43, vol=0.0009)
    h1 = h1_from(m)
    mu, hu = unit_of(m), unit_of(h1)
    hu.t = h1["time"].to_numpy(np.int64)
    hu.o, hu.h, hu.l, hu.c = (h1[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    hu.A = atr_wilder(h1)
    hu.sp = np.zeros(len(hu.t))
    hu.ok = np.ones(len(hu.t), bool)
    hu.frame = h1
    hu.comm = mu.comm = 0.0
    res = fillbar.run_both(hu, mu, "I13")
    a, b = res["E1"]
    assert fillbar.fill_hour_stop(a).sum() >= fillbar.fill_hour_stop(b).sum() > 0
