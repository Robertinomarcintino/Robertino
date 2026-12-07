# -*- coding: utf-8 -*-
"""C10: fill at the close of the signal bar (fill_at "signal_close", the owner's definition) against the lead's earlier M1 ("next_open", kept: test_p3_exact_mechanics.py runs the kernel with it).
Hand-made bars with every number worked out by hand; bars are built as in test_p3_exact_mechanics.mk: high = open + 0.1, low = open - 0.1, close = open, spread 0.2, ATR 2, stop 1.0 x ATR = 2.0 from the fill."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import luck as LK  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_mechanics import FLAT, ev, mk  # noqa: E402
from test_p3_exact_round3 import _flat_chart, _run_state, _state, _state_unit  # noqa: E402


def run(b, long_idx=(), short_idx=(), xl=(), xs=(), **kw):
    n = len(b["o"])
    kw.setdefault("stop_mult", 1.0)
    kw.setdefault("fill_at", "signal_close")
    return K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(n, *long_idx), ev(n, *short_idx), ev(n, *xl), ev(n, *xs), **kw)


def test_unit_default_is_signal_close_and_part_of_the_hash_and_setup_id():
    comps = [{"name": "a", "indicator": "x", "role": "signal", "keys": ["b", "s"], "params": {}, "tf": None, "warmup": 5}]
    d = {"instrument": "TST", "tf": "H1", "htf": None, "components": comps, "entry": {"op": "marks", "comp": "a", "long_key": "b", "short_key": "s"}}
    a, b = U.Unit.from_dict(d), U.Unit.from_dict(dict(d, fill_at="next_open"))
    assert a.fill_at == "signal_close" and b.fill_at == "next_open"
    assert a.rules_hash != b.rules_hash and a.setup_id != b.setup_id
    assert U.Unit.from_dict(a.to_dict(with_hash=True)).rules_hash == a.rules_hash
    with pytest.raises(ValueError):
        U.Unit.from_dict(dict(d, fill_at="open"))


def test_long_entry_at_the_close_pays_the_ask_and_the_entry_bar_cannot_stop_it():
    b = mk(FLAT, {2: {"l": 90.0}, 5: {"l": 98.0}})          # bar 2 (the signal bar) dips far below, bar 5 touches the stop 98.2
    r = run(b, long_idx=[2])
    assert len(r["r"]) == 1 and r["ie"][0] == 2 and r["ix"][0] == 5 and r["sig_i"][0] == 2
    assert r["fill"][0] == pytest.approx(100.2) and r["dist"][0] == pytest.approx(2.0)
    assert r["exit_px"][0] == pytest.approx(98.2) and r["reason"][0] == K.R_STOP and r["r"][0] == pytest.approx(-1.0)
    assert r["held"][0] == 3                                  # bars 3, 4, 5 after the fill bar


def test_short_entry_at_the_close_stop_is_on_the_ask_side():
    b = mk(FLAT, {6: {"h": 101.9}})                           # high + spread = 102.1 >= stop 102.0
    r = run(b, short_idx=[2])
    assert len(r["r"]) == 1 and r["ie"][0] == 2 and r["ix"][0] == 6 and r["side"][0] == -1
    assert r["fill"][0] == pytest.approx(100.0) and r["exit_px"][0] == pytest.approx(102.0) and r["r"][0] == pytest.approx(-1.0)


def test_gap_through_the_stop_at_the_next_open_long_and_short():
    r = run(mk(FLAT, {3: {"o": 97.0}}), long_idx=[2])
    assert r["ie"][0] == 2 and r["ix"][0] == 3 and r["reason"][0] == K.R_GAP
    assert r["exit_px"][0] == pytest.approx(97.0) and r["r"][0] == pytest.approx((97.0 - 100.2) / 2.0) and r["held"][0] == 0
    r = run(mk(FLAT, {3: {"o": 103.0}}), short_idx=[2])
    assert r["ix"][0] == 3 and r["reason"][0] == K.R_GAP and r["exit_px"][0] == pytest.approx(103.2) and r["r"][0] == pytest.approx((100.0 - 103.2) / 2.0)


def test_reversal_at_a_close_closes_and_opens_the_opposite_at_the_same_close():
    r = run(mk(FLAT), long_idx=[2, 9], short_idx=[6])
    # long filled at close 2 (100.2), short event at 6: long exits at the bid close 100.0 and the short opens at 100.0 at that same close; long event at 9 closes the short at 100.2 and opens a long
    assert list(r["side"]) == [1, -1] and list(r["ie"]) == [2, 6] and list(r["ix"]) == [6, 9]
    assert list(r["reason"]) == [K.R_XCC, K.R_XCC]
    assert r["fill"][1] == pytest.approx(100.0) and r["exit_px"][1] == pytest.approx(100.2)
    assert r["r"][0] == pytest.approx((100.0 - 100.2) / 2.0) and r["r"][1] == pytest.approx(-(100.2 - 100.0) / 2.0)
    assert r["skips"]["reversal_entries_taken_at_exit_open"] == 2 and r["skips"]["incomplete_open_at_data_end"] == 1      # the long opened at close 9 is open at the data end
    # sides = one-sided: the opposite event only closes
    r1 = run(mk(FLAT), long_idx=[2], short_idx=[6], allow_short=False)
    assert len(r1["r"]) == 1 and r1["reason"][0] == K.R_XCC and r1["skips"]["side_not_traded"] == 1 and r1["skips"]["incomplete_open_at_data_end"] == 0


def test_stop_and_event_in_the_same_bar_stop_first_then_the_event_is_a_new_entry_at_that_close():
    b = mk(FLAT, {5: {"l": 98.0}})
    r = run(b, long_idx=[2, 7], short_idx=[5])               # long stopped inside bar 5; the short event of bar 5 enters at its close; the long event at 7 closes it and enters long
    assert list(r["side"]) == [1, -1] and list(r["ie"]) == [2, 5] and list(r["ix"]) == [5, 7]
    assert list(r["reason"]) == [K.R_STOP, K.R_XCC]
    assert r["fill"][1] == pytest.approx(100.0)
    assert r["skips"]["reversal_entries_taken_at_exit_open"] == 1      # only the entry at 7; the one at bar 5 followed a stop, not a close exit


def test_event_on_the_last_bar_gives_no_trade():
    n = len(FLAT)
    r = run(mk(FLAT), long_idx=[n - 1])
    assert len(r["r"]) == 0 and r["skips"]["no_entry_bar_signal_on_last_bar"] == 1 and r["skips"]["incomplete_open_at_data_end"] == 0
    r = run(mk(FLAT), long_idx=[2], short_idx=[n - 1])         # reversal on the last bar: the long closes, the short is not entered
    assert len(r["r"]) == 1 and r["reason"][0] == K.R_XCC and r["skips"]["no_entry_bar_signal_on_last_bar"] == 1


def test_own_exit_closes_at_the_close_and_atr_and_levels_are_read_at_the_signal_bar():
    b = mk(FLAT)
    b["atr"] = np.array([1, 1, 4.0] + [1.0] * 9)               # ATR 4 at the signal bar 2
    r = run(b, long_idx=[2], xl=[6], stop_mult=1.5)
    assert r["dist"][0] == pytest.approx(6.0) and r["ix"][0] == 6 and r["reason"][0] == K.R_OWNC and r["exit_px"][0] == pytest.approx(100.0)
    # own fixed stop read at bar 2 (the signal bar), not at bar 3
    sl = np.full(12, np.nan)
    sl[2], sl[3] = 99.0, 50.0
    r = run(mk(FLAT, {4: {"l": 98.9}}), long_idx=[2], stop_mode="own_fixed", stop_long=sl)
    assert r["dist"][0] == pytest.approx(100.2 - 99.0) and r["ix"][0] == 4 and r["exit_px"][0] == pytest.approx(99.0)


def test_bar_limit_counts_bars_after_the_fill_bar():
    r = run(mk(FLAT), long_idx=[2], max_bars=3)
    assert r["ix"][0] == 5 and r["reason"][0] == K.R_TIME and r["held"][0] == 3 and r["exit_px"][0] == pytest.approx(100.0)


def test_cost_arrays_at_the_close_time_are_the_ones_used():
    b = mk(FLAT)
    spc = np.full(12, 0.2)
    spc[2] = 0.5
    okc = np.ones(12, bool)
    okc[4] = False
    r = run(b, long_idx=[2, 4], xl=[6], sp_close=spc, ok_close=okc)
    assert r["fill"][0] == pytest.approx(100.5)                # spread at the close time of bar 2
    r = run(b, long_idx=[4], sp_close=spc, ok_close=okc)
    assert len(r["r"]) == 0 and r["skips"]["entry_hour_fails_spread_test"] == 1      # spread test at the close time of bar 4
    # without the arrays the values of the bar that opens at that time (bar i + 1) are used
    b2 = mk(FLAT)
    b2["sp"] = np.array([0.2] * 3 + [0.7] + [0.2] * 8)
    assert run(b2, long_idx=[2], xl=[6])["fill"][0] == pytest.approx(100.7)
    slip = np.full(12, 0.0)
    slip[2] = 0.3
    r = run(b, long_idx=[2], slip=np.full(12, 0.1), slip_close=slip, xl=[6])
    assert r["fill"][0] == pytest.approx(100.5) and r["exit_px"][0] == pytest.approx(100.0 - 0.3 * 0 - 0.0)    # fill at the close time slip 0.3, exit slip at bar 6's close time (0)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- engine level
def _exit_rule(**kw):
    return U.normalize_exit(dict({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.0}}, **kw))


def _chart(n=12, gap_after=None, o3=None, step=3600):
    c = np.full(n, 100.0)
    o = c.copy()
    if o3 is not None:
        o[3] = o3
    t = np.arange(n, dtype=np.int64) * step + 1_500_000_000
    if gap_after is not None:
        t[gap_after + 1:] += 2 * 86400                                   # a weekend between bar gap_after and the next
    return E.ChartData(symbol="TST", tf="H1", t=t, o=o, h=np.maximum(o, c) + 0.1, l=np.minimum(o, c) - 0.1, c=c, sp=np.full(n, 0.2), ok=np.ones(n, bool), comm=0.0, key="c10%s%s" % (gap_after, o3))


def test_engine_times_zone_of_the_fill_and_next_open_columns_with_a_weekend():
    ch = _chart(gap_after=2, o3=99.0)
    ev_ = ev(12, 2)
    tr, counts = E.simulate(ch, ev_, ev(12), ev(12), ev(12), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=-1, fill_at="signal_close")
    assert counts["trades_taken"] == 0 and counts["incomplete_open_at_data_end"] == 1
    tr, counts = E.simulate(ch, ev_, ev(12), ev(12, 6), ev(12), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=-1, fill_at="signal_close")
    assert counts["trades_taken"] == 1
    assert int(tr["t_entry"][0]) == int(ch.t[2]) + 3600 and int(tr["t_exit"][0]) == int(ch.t[6]) + 3600        # the close times of bars 2 and 6
    assert tr["next_bar_not_at_close"][0] == 1.0                      # the next bar opens two days later
    # long fill 100.2 (ask) .. the next open 99.0 is 1.0 below the fill close 100.0 -> worse for a long by 1.0 / dist (dist 2.0)
    assert tr["next_open_worse_r"][0] == pytest.approx(0.5)
    assert tr["sp_cost"][0] == pytest.approx(0.2)
    ch2 = _chart(o3=101.0)                                             # next open above the close: better for a long
    tr, _ = E.simulate(ch2, ev_, ev(12), ev(12, 6), ev(12), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=-1, fill_at="signal_close")
    assert tr["next_bar_not_at_close"][0] == 0.0 and tr["next_open_worse_r"][0] == pytest.approx(-0.5)
    trs, _ = E.simulate(ch2, ev_, ev(12), ev(12, 6), ev(12), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=-1, fill_at="signal_close")
    sh, _ = E.simulate(ch2, ev(12), ev_, ev(12), ev(12, 6), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=-1, fill_at="signal_close")
    assert sh["next_open_worse_r"][0] == pytest.approx(0.5) and sh["side"][0] == -1      # a short: the higher next open is worse
    no, _ = E.simulate(ch2, ev_, ev(12), ev(12, 6), ev(12), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=-1, fill_at="next_open")
    assert np.isnan(no["next_open_worse_r"][0]) and int(no["t_entry"][0]) == int(ch2.t[3])


def test_warmup_discards_events_before_the_close_fill():
    ch = _chart()
    tr, counts = E.simulate(ch, ev(12, 2, 3), ev(12), ev(12, 8), ev(12), exit_rule=_exit_rule(), atr=np.full(12, 2.0), warmup=2, fill_at="signal_close")
    assert counts["discarded_by_warmup_long"] == 1 and list(tr["sig_i"]) == [3]


def test_state_exit_at_the_close():
    chart = _flat_chart()
    run_ = _run_state(_state_unit(fill_at="signal_close"), chart, _state(60, [(25, 30, 1.0)]))          # +1 on bars 25..29, 0 from bar 30
    tr = run_.trades
    assert list(tr["ie"]) == [25] and list(tr["ix"]) == [30] and list(tr["reason"]) == [K.R_OWNC]
    assert np.allclose(tr["r"], 0.0)
    run_ = _run_state(_state_unit(fill_at="signal_close"), chart, _state(60, [(25, 26, 1.0)]))          # flat already at the close of the bar after the fill bar
    assert list(run_.trades["ie"]) == [25] and list(run_.trades["ix"]) == [26]
    run_ = _run_state(_state_unit(fill_at="signal_close"), _flat_chart(low_at=28), _state(60, [(25, 28, 1.0)]))   # state flat at bar 28 and a stop in bar 28: the stop wins, one trade
    tr = run_.trades
    assert list(tr["ix"]) == [28] and list(tr["reason"]) == [K.R_STOP] and len(tr["r"]) == 1
    run_ = _run_state(_state_unit(fill_at="signal_close"), chart, _state(60, [(25, 30, 1.0), (30, 36, -1.0)]))   # jump to the other side: close and reverse at the close of bar 30
    tr = run_.trades
    assert list(tr["side"]) == [1, -1] and list(tr["ie"]) == [25, 30] and list(tr["ix"]) == [30, 36]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- luck benchmark
def _core_close(b, cand, side, sd, maxb, spc=None):
    m = len(cand)
    n = len(b["o"])
    st, ie, ix = np.zeros(m, np.int8), np.full(m, -1, np.int64), np.full(m, -1, np.int64)
    fp, do, xp = np.full(m, np.nan), np.full(m, np.nan), np.full(m, np.nan)
    LK._core_close(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["sp"] if spc is None else spc, b["atr"], np.asarray(cand, np.int64), np.asarray(sd, float), np.asarray(maxb, np.int64),
                   np.asarray(side, np.int64), st, ie, ix, fp, do, xp)
    return st, ie, ix, fp, do, xp


def test_luck_close_core_hand_worked():
    b = mk(FLAT, {5: {"l": 98.0}})
    st, ie, ix, fp, do, xp = _core_close(b, [2, 4, 5], [1, 1, 1], [1.0, 1.0, 1.0], [20, 20, 20])
    assert list(st) == [0, 1, 9] and ie[0] == 2 and ix[0] == 5 and fp[0] == pytest.approx(100.2) and xp[0] == pytest.approx(98.2) and do[0] == pytest.approx(2.0)
    assert st[2] == 9                                                   # not blocked: an entry at the close of the stop bar is allowed (the stop was inside the bar); the data end comes first
    st, ie, ix, fp, do, xp = _core_close(mk(FLAT), [2], [-1], [1.0], [3])
    assert st[0] == 0 and ix[0] == 5 and fp[0] == pytest.approx(100.0) and xp[0] == pytest.approx(100.2)      # bar limit of 3 bars: close of bar 5 (a short pays the ask)
    st = _core_close(mk(FLAT), [11], [1], [1.0], [3])[0]
    assert st[0] == 2                                                   # nothing to enter on the last bar
    st = _core_close(mk(FLAT), [9], [1], [1.0], [20])[0]
    assert st[0] == 9                                                   # the data end before the exit


def test_luck_close_benchmark_runs_is_deterministic_and_differs_from_next_open():
    rng = np.random.default_rng(3)
    n = 4000
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c) + 0.2, np.minimum(o, c) - 0.2
    t = np.arange(n, dtype=np.int64) * 3600 + 1_300_000_000
    ch = E.ChartData(symbol="TST", tf="H1", t=t, o=o, h=h, l=l, c=c, sp=np.full(n, 0.05), ok=np.ones(n, bool), comm=0.02, key="lk", track="long")
    atr = np.full(n, 0.6)
    ev_l = np.zeros(n, bool)
    ev_l[50::74] = True
    ev_s = np.zeros(n, bool)
    ev_s[87::74] = True
    tr, _ = E.simulate(ch, ev_l, ev_s, np.zeros(n, bool), np.zeros(n, bool), exit_rule=_exit_rule(), atr=atr, warmup=10, fill_at="signal_close")
    assert len(tr["r"]) > 20
    a = LK.benchmark_unit(ch, atr, 10, tr, "u", "H1", n_sets=40, fill_at="signal_close")
    b2 = LK.benchmark_unit(ch, atr, 10, tr, "u", "H1", n_sets=40, fill_at="signal_close")
    assert a["n_sets"] == 40 and a["p_luck"] == b2["p_luck"] and a["seeds"] == b2["seeds"]
    for z in (1, 2, 3):
        assert np.array_equal(a["per_zone"][z]["n"], b2["per_zone"][z]["n"])
    assert a["per_zone"][1]["n"].max() > 0                              # the sets did draw trades (zone 1 holds the bars)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- the close-time costs on real discovery bars
@pytest.mark.parametrize("tf", ["M15", "H1", "H4", "D1"])
def test_close_time_costs_equal_the_prepared_values_of_the_bar_that_opens_at_that_time(tf):
    from research.p3_exact import data as DA
    ch = DA.prepare("EURUSD", tf)
    step = U.TF_SECONDS[tf]
    assert ch.sp_c is not None and len(ch.sp_c) == len(ch.t) == len(ch.ok_c) == len(ch.slip_c)
    contig = np.nonzero(ch.t[1:] - ch.t[:-1] == step)[0]
    assert len(contig) > 100
    assert np.array_equal(ch.sp_c[contig], ch.sp[contig + 1])
    assert np.array_equal(ch.ok_c[contig], ch.ok[contig + 1])
    assert np.array_equal(ch.slip_c[contig], ch.slip[contig + 1])
    if (~ch.ok).any():                                              # refused hours of the preparation are refused at the close time as well (I-058: M15 once had none)
        assert (~ch.ok_c).any() and (~ch.ok_c[contig]).sum() == (~ch.ok[contig + 1]).sum()
    brk = np.nonzero(ch.t[1:] - ch.t[:-1] != step)[0]
    assert len(brk) > 0 and np.isfinite(ch.sp_c[brk]).all()          # at a break the cost functions are still evaluated at the close time


def test_runner_tables_carry_the_next_open_columns_and_the_summary_line(tmp_path):
    from research.p3_exact import run_level as RL
    from test_p3_exact_round2 import fixture_unit, write_list
    units = [fixture_unit("EURUSD", "H1", every=40, start=40)]
    p, sha = write_list(tmp_path, units)
    out = RL.run_level(p, sha, tmp_path / "runs", smoke=True, n_sets=10, log=lambda *_: None)
    import pandas as pd
    d = Path(out["run_dir"]) / "tables"
    zr = pd.read_csv(d / "unit_zone_rows.csv", comment="#")
    sm = pd.read_csv(d / "unit_summary.csv", comment="#")
    assert {"fill_at", "mean_next_open_worse_r", "share_next_bar_not_at_close"} <= set(zr.columns) and {"fill_at", "mean_next_open_worse_r", "share_next_bar_not_at_close"} <= set(sm.columns)
    assert set(sm["fill_at"]) == {"signal_close"} and sm["trades_total"].iloc[0] > 0 and np.isfinite(sm["mean_next_open_worse_r"].iloc[0])
    assert "fill at the signal close" in (Path(out["run_dir"]) / "summary.txt").read_text()
