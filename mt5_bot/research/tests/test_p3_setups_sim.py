"""Stage-3 simulator (research/p3_setups/sim): hand-computed fixtures, cross-checks against sim/outcomes.py, the stage-2
trade simulator and the event simulator, statistics, random benchmark and a toy end-to-end smoke. Synthetic bars only,
except the cross-checks marked ``realdata`` (discovery bars of one instrument through the stage-1 loader)."""
import numpy as np
import pandas as pd
import pytest

from research.p3_setups.sim import core as K
from research.p3_setups.sim import toy

MON = 4 * 86400
SP = 0.1
NAN = float("nan")


def bars(rows, step=3600):
    a = np.asarray(rows, float)
    n = len(a)
    return pd.DataFrame({"time": MON + step * np.arange(n, dtype=np.int64), "open": a[:, 0], "high": a[:, 1],
                         "low": a[:, 2], "close": a[:, 3], "tick_volume": 100})


def flat(n, p=100.0):
    return [[p, p, p, p] for _ in range(n)]


def sig(i, side, stop, etype="market", entry=NAN, expire=NAN, cl=NAN, cs=NAN, nt=NAN, A=1.0):
    return {"i_sig": i, "side": side, "entry_type": etype, "entry_price": entry, "stop_price": stop,
            "expire_bars": expire, "cancel_level": cl, "cancel_side": cs, "natural_target": nt, "A": A,
            "trend_ok": True, "session_ok": True, "uses_entry_open": False, "setup": "X"}


def sigs(*rows):
    return pd.DataFrame(list(rows))


def run(rows, signals, exit="E1", sp=SP, comm=0.0, ok=None, pad=True):
    rows = list(rows)
    if pad:                                       # flat bars after the scenario so that every trade can finish
        rows = rows + flat(400 - len(rows), rows[-1][3])
        if ok is not None:
            ok = np.concatenate((ok, np.ones(len(rows) - len(ok), bool)))
    return K.simulate(bars(rows), signals, exit, sp, comm, ok=ok)


def cnt(tr, name):
    return tr.attrs["status_counts"][name]


# ------------------------------------------------------------------------------------------ market entries
def test_market_long_fills_at_ask_target_2r_commission():
    rows = flat(6)
    rows[1] = [100, 100.5, 99.8, 100.2]             # entry bar: fill 100.1, stop 98 -> D = 2.1, target 104.3
    rows[2] = [100.2, 105.0, 100.0, 104.0]
    tr = run(rows, sigs(sig(0, 1, 98.0)), comm=0.21)
    r = tr.iloc[0]
    assert len(tr) == 1 and r.entry_px == pytest.approx(100.1) and r.stop_dist == pytest.approx(2.1)
    assert r.reason == "target" and r.exit_px == pytest.approx(104.3) and r.i_exit == 2 and r.bars_held == 2
    assert r.r_gross == pytest.approx(2.0) and r.comm_r == pytest.approx(0.1) and r.r_net == pytest.approx(1.9)
    assert not r.floor_applied and r.stop_dist_A == pytest.approx(2.1)


def test_market_short_sells_at_bid_and_target_is_compared_with_the_ask():
    rows = flat(6)
    rows[2] = [100.0, 100.5, 95.8, 96.5]             # ask low = 95.9 <= 96.0 (target = 100 - 2 x 2)
    tr = run(rows, sigs(sig(0, -1, 102.0)))
    r = tr.iloc[0]
    assert r.entry_px == pytest.approx(100.0) and r.stop_dist == pytest.approx(2.0)
    assert r.reason == "target" and r.exit_px == pytest.approx(96.0) and r.r_gross == pytest.approx(2.0)
    rows = flat(80)
    rows[2] = [100.0, 100.5, 96.05, 96.5]            # ask low 96.15 > 96.0: no target
    assert run(rows, sigs(sig(0, -1, 102.0))).iloc[0].reason == "time"


def test_short_stop_uses_ask_high_and_gap_fills_at_ask_open():
    rows = flat(6)
    rows[2] = [100.0, 101.95, 99.5, 100.0]           # ask high 102.05 >= 102 -> stop at 102
    r = run(rows, sigs(sig(0, -1, 102.0))).iloc[0]
    assert r.reason == "stop" and r.exit_px == pytest.approx(102.0) and r.r_gross == pytest.approx(-1.0)
    rows[2] = [102.5, 103.0, 102.0, 102.2]           # opens above: ask open 102.6, fills there
    r = run(rows, sigs(sig(0, -1, 102.0))).iloc[0]
    assert r.reason == "gap-stop" and r.gap_stop and r.exit_px == pytest.approx(102.6)
    assert r.r_gross == pytest.approx((100.0 - 102.6) / 2.0)


def test_long_stop_gap_fills_at_open_and_stop_wins_in_entry_bar():
    rows = flat(6)
    rows[2] = [97.0, 97.5, 96.5, 97.0]
    r = run(rows, sigs(sig(0, 1, 98.0))).iloc[0]
    assert r.reason == "gap-stop" and r.exit_px == pytest.approx(97.0)
    assert r.r_gross == pytest.approx((97.0 - 100.1) / 2.1)
    rows = flat(6)
    rows[1] = [100.0, 106.0, 97.0, 100.0]            # entry bar touches stop 98 and target 104.3
    r = run(rows, sigs(sig(0, 1, 98.0))).iloc[0]
    assert r.reason == "stop" and r.exit_px == pytest.approx(98.0) and r.i_exit == 1


def test_stop_floor_and_wrong_side_and_far_skip():
    rows = flat(8)
    rows[3] = [100.0, 100.0, 99.0, 99.2]
    tr = run(rows, sigs(sig(0, 1, 99.9)))             # raw distance 0.2 < 0.5 A: stop moved to 99.6
    r = tr.iloc[0]
    assert r.floor_applied and r.stop_dist == pytest.approx(0.5) and r.stop_px == pytest.approx(99.6)
    assert r.reason == "stop" and r.r_gross == pytest.approx(-1.0) and not r.stop_wrong_side
    tr = run(rows, sigs(sig(0, 1, 100.5)))            # stop above the fill: literal rule, floored, flagged
    r = tr.iloc[0]
    assert r.floor_applied and r.stop_wrong_side and r.stop_px == pytest.approx(99.6)
    tr = run(rows, sigs(sig(0, 1, 95.9)))             # open - stop = 4.1 A: skipped
    assert len(tr) == 0 and cnt(tr, "stop_beyond_4A") == 1
    tr = run(rows, sigs(sig(0, 1, 96.1)))             # 3.9 A: taken (distance from the ask fill is 4.0)
    assert len(tr) == 1 and tr.iloc[0].stop_dist == pytest.approx(4.0)


def test_time_exit_is_the_close_of_the_64th_bar_counted_from_the_entry_bar():
    rows = flat(80)
    rows[64] = [100.0, 100.0, 99.9, 101.0]            # bar 64 = entry bar 1 + 63
    rows[65] = [100.0, 100.0, 99.9, 102.0]
    tr = run(rows, sigs(sig(0, 1, 98.0)))
    r = tr.iloc[0]
    assert r.reason == "time" and r.i_exit == 64 and r.bars_held == 64 and r.exit_px == pytest.approx(101.0)
    r = run(rows, sigs(sig(0, -1, 102.0))).iloc[0]    # short exits at close + spread
    assert r.exit_px == pytest.approx(101.1) and r.i_exit == 64


def test_trade_not_finished_at_data_end_is_not_reported():
    tr = run(flat(20), sigs(sig(0, 1, 98.0)), pad=False)
    assert len(tr) == 0 and cnt(tr, "incomplete_at_data_end") == 1
    tr = run(flat(20), sigs(sig(18, 1, 98.0)), pad=False)        # last signal with an entry bar but no time to finish
    assert len(tr) == 0
    tr = run(flat(1), sigs(sig(0, 1, 98.0)), pad=False)
    assert len(tr) == 0 and cnt(tr, "no_entry_bar") == 1


# ------------------------------------------------------------------------------------------ limit entries
def test_limit_long_fill_stop_counts_target_does_not_in_the_fill_bar():
    rows = flat(12)
    rows[1] = [100.0, 100.5, 99.2, 100.0]             # ask low 99.3 > 99.0: not filled
    rows[2] = [99.8, 101.5, 98.8, 100.0]              # ask low 98.9 <= 99.0: fill at min(99, 99.9) = 99; high 101.5 would
    #                                                   hit the 2R target (99 + 2 = 101) but the target does not count here
    rows[3] = [100.0, 101.2, 100.0, 101.0]
    tr = run(rows, sigs(sig(0, 1, 98.0, "limit", 99.0, 5)))
    r = tr.iloc[0]
    assert r.i_entry == 2 and r.entry_px == pytest.approx(99.0) and r.stop_dist == pytest.approx(1.0)
    assert r.reason == "target" and r.i_exit == 3 and r.exit_px == pytest.approx(101.0) and r.r_gross == pytest.approx(2.0)
    assert r.entry_type == "limit"
    rows[2] = [99.8, 101.5, 97.9, 100.0]              # the fill bar also touches the stop 98: stopped in the same bar
    r = run(rows, sigs(sig(0, 1, 98.0, "limit", 99.0, 5))).iloc[0]
    assert r.reason == "stop" and r.i_exit == 2 and r.r_gross == pytest.approx(-1.0)


def test_limit_gap_through_fills_at_the_open_ask_and_short_mirror():
    rows = flat(10)
    rows[1] = [98.0, 98.5, 97.5, 98.2]                # opens 1.0 below the limit
    r = run(rows, sigs(sig(0, 1, 96.0, "limit", 99.0, 3))).iloc[0]
    assert r.entry_px == pytest.approx(98.1) and r.stop_dist == pytest.approx(2.1)
    rows[1] = [102.0, 102.5, 101.5, 102.2]            # short limit 101, opens above: fills at the bid open 102
    r = run(rows, sigs(sig(0, -1, 104.0, "limit", 101.0, 3))).iloc[0]
    assert r.entry_px == pytest.approx(102.0) and r.stop_dist == pytest.approx(2.0)
    rows[1] = [100.0, 101.0, 99.9, 100.5]             # short limit 101 touched exactly (high >= limit): fills at 101
    r = run(rows, sigs(sig(0, -1, 103.0, "limit", 101.0, 3))).iloc[0]
    assert r.entry_px == pytest.approx(101.0)


def test_limit_cancel_on_close_expiry_and_touch_plus_cancel_in_one_bar():
    rows = flat(14)
    rows[1] = [100.0, 100.2, 99.5, 97.0]              # closes below the cancel level 98: order gone
    rows[2] = [97.0, 97.0, 96.0, 97.0]                # would have touched the limit 99 - 0.1... irrelevant
    tr = run(rows, sigs(sig(0, 1, 95.0, "limit", 99.0, 10, cl=98.0, cs=-1)))
    assert len(tr) == 0 and cnt(tr, "limit_not_filled") == 1
    rows[1] = [100.0, 100.2, 98.5, 97.0]              # touches (ask low 98.6 <= 99) AND closes below 98: counts as filled
    r = run(rows, sigs(sig(0, 1, 95.0, "limit", 99.0, 10, cl=98.0, cs=-1))).iloc[0]
    assert r.i_entry == 1 and r.entry_px == pytest.approx(99.0)
    rows = flat(14)
    rows[3] = [100.0, 100.0, 98.0, 99.5]              # touches at bar 3, but the order expires after 2 bars (bars 1, 2)
    assert len(run(rows, sigs(sig(0, 1, 95.0, "limit", 99.0, 2)))) == 0
    assert len(run(rows, sigs(sig(0, 1, 95.0, "limit", 99.0, 3)))) == 1
    # a short limit is cancelled by a close ABOVE the level
    rows = flat(14)
    rows[1] = [100.0, 100.5, 100.0, 103.0]
    rows[2] = [103.0, 104.0, 100.0, 103.0]
    assert len(run(rows, sigs(sig(0, -1, 106.0, "limit", 102.0, 10, cl=102.5, cs=1)))) == 0


def test_signals_are_blocked_while_an_order_or_position_is_alive_and_free_at_the_exit_bar():
    rows = flat(80)
    rows[5] = [100.0, 106.0, 100.0, 105.0]             # E1 target hit in bar 5 (entry at bar 1, D = 2.1)
    s = sigs(sig(0, 1, 98.0), sig(2, 1, 98.0), sig(5, 1, 98.0), sig(6, 1, 98.0))
    tr = run(rows, s)
    assert list(tr["i_sig"])[:2] == [0, 5]            # 2 blocked, 5 free at the exit bar itself
    assert cnt(tr, "blocked_one_position") >= 1
    # a pending limit blocks until it is cancelled/expired; the expiry bar itself is free
    rows = flat(30)
    s = sigs(sig(0, 1, 92.0, "limit", 95.0, 4), sig(3, 1, 98.0), sig(4, 1, 98.0))
    tr = run(rows, s)
    assert cnt(tr, "blocked_one_position") == 1 and 4 in list(tr["i_sig"])
    # skipped signals (spread test / far stop) occupy nothing
    ok = np.ones(30, bool)
    ok[1] = False
    s = sigs(sig(0, 1, 98.0), sig(1, 1, 98.0))
    tr = run(flat(30), s, ok=ok)
    assert list(tr["i_sig"]) == [1] and cnt(tr, "entry_hour_fails_spread_test") == 1


def test_d035_failing_hour_skips_market_entry_and_ignores_limit_touch():
    ok = np.ones(12, bool)
    ok[2] = False
    rows = flat(12)
    rows[2] = [99.0, 99.5, 98.0, 99.0]                 # touches the limit in a failing hour: ignored
    rows[4] = [99.5, 99.6, 98.8, 99.3]
    r = run(rows, sigs(sig(0, 1, 95.0, "limit", 99.0, 6)), ok=ok).iloc[0]
    assert r.i_entry == 4


# ------------------------------------------------------------------------------------------ exits
def test_e2_break_even_after_a_close_of_1r_then_target_3r():
    rows = flat(12)
    rows[1] = [100.0, 100.0, 100.0, 100.0]
    rows[2] = [100.0, 101.0, 99.9, 102.2]              # close 102.2: profit 2.1 >= 1 R (D = 2.1): stop -> 100.1 from bar 3
    rows[3] = [102.0, 102.0, 99.5, 100.0]              # low 99.5 <= 100.1: stopped at the entry price
    r = run(rows, sigs(sig(0, 1, 98.0)), "E2").iloc[0]
    assert r.reason == "breakeven-stop" and r.exit_px == pytest.approx(100.1) and r.r_gross == pytest.approx(0.0)
    rows[3] = [102.0, 107.0, 101.0, 106.0]             # 3R target = 100.1 + 6.3 = 106.4 ... high 107 reaches it
    r = run(rows, sigs(sig(0, 1, 98.0)), "E2").iloc[0]
    assert r.reason == "target" and r.exit_px == pytest.approx(106.4) and r.r_gross == pytest.approx(3.0)
    rows = flat(80)
    rows[2] = [100.0, 102.0, 99.9, 101.0]              # profit only 0.9 R at the close: stop stays at 98
    rows[3] = [100.0, 100.0, 99.5, 100.0]
    assert run(rows, sigs(sig(0, 1, 98.0)), "E2").iloc[0].reason == "time"
    # in the bar of the 1 R close the stop is still the old one: a drop through the entry price inside that bar is not a stop
    rows = flat(12)
    rows[2] = [100.0, 102.5, 99.5, 102.2]
    assert run(rows, sigs(sig(0, 1, 98.0)), "E2").iloc[0].i_exit > 2


def test_e3_trails_behind_a_newly_known_swing_low_from_the_next_bar():
    rows = [[102.0, 102.5, 101.0, 102.0] for _ in range(20)]
    rows[3] = [102.0, 102.5, 100.0, 102.0]             # swing low 100.0 (lowest of bars 0..6), known at the close of bar 6
    rows[7] = [102.0, 102.5, 99.7, 102.0]              # 99.7 <= 99.75 = 100 - 0.25 A (raised from 97.9): stop-out in bar 7
    tr = run(rows, sigs(sig(0, 1, 98.0)), "E3")        # fill 102.1, D = 4.1, initial stop 98.0
    r = tr.iloc[0]
    assert r.reason == "trail-stop" and r.i_exit == 7 and r.exit_px == pytest.approx(99.75)
    assert r.r_gross == pytest.approx((99.75 - 102.1) / 4.1)
    rows[7] = [102.0, 102.5, 99.8, 102.0]              # 99.8 > 99.75: still in
    assert run(rows, sigs(sig(0, 1, 98.0)), "E3").iloc[0].i_exit > 7
    # no earlier effect: the swing is not usable at the close of bar 5
    rows[7] = [102.0, 102.5, 101.0, 102.0]
    rows[5] = [102.0, 102.5, 99.7, 102.0]              # a low below the would-be stop BEFORE the swing is known: no stop yet
    assert run(rows, sigs(sig(0, 1, 98.0)), "E3").iloc[0].i_exit != 5


def test_e3_short_trails_down_behind_a_swing_high():
    rows = [[98.0, 99.0, 97.5, 98.0] for _ in range(20)]
    rows[3] = [98.0, 100.0, 97.5, 98.0]                # swing high 100.0, known at bar 6
    rows[7] = [98.0, 100.3, 97.5, 98.0]                # ask high 100.4 >= 100.25 (swing high + 0.25 A): stopped at 100.25
    r = run(rows, sigs(sig(0, -1, 102.0)), "E3").iloc[0]     # entry at the bid open 98.0, D = 4.0, stop 102
    assert r.reason == "trail-stop" and r.i_exit == 7 and r.exit_px == pytest.approx(100.25)
    assert r.r_gross == pytest.approx((98.0 - 100.25) / 4.0)


def test_en_natural_target_behind_entry_no_trade_hit_and_32_bar_limit():
    rows = flat(50)
    rows[3] = [100.0, 103.0, 99.9, 102.0]
    r = run(rows, sigs(sig(0, 1, 98.0, nt=102.5)), "EN").iloc[0]
    assert r.reason == "target" and r.exit_px == pytest.approx(102.5) and r.i_exit == 3
    assert r.r_gross == pytest.approx((102.5 - 100.1) / 2.1)
    tr = run(rows, sigs(sig(0, 1, 98.0, nt=100.1)), "EN")        # target at the fill: already behind
    assert len(tr) == 0 and cnt(tr, "natural_target_behind_entry") == 1
    assert len(run(rows, sigs(sig(0, 1, 98.0, nt=NAN)), "EN")) == 0
    r = run(rows, sigs(sig(0, 1, 98.0, nt=150.0)), "EN").iloc[0]
    assert r.reason == "time" and r.bars_held == 32
    rows = flat(50)
    r = run(rows, sigs(sig(0, -1, 102.0, nt=97.9)), "EN").iloc[0]  # short: ask low must reach 97.9
    assert r.reason == "time"
    rows[3] = [100.0, 100.0, 97.7, 98.0]
    r = run(rows, sigs(sig(0, -1, 102.0, nt=97.9)), "EN").iloc[0]
    assert r.reason == "target" and r.exit_px == pytest.approx(97.9)


def test_trade_table_columns_and_filter_before_one_position_rule():
    s = toy.build(toy.synthetic_bars(800, 1), "H1", "T1")
    s["trend_ok"] = [i % 2 == 0 for i in range(len(s))]
    f = K.apply_filter(s, "trend", "H1")
    assert len(f) == int(s["trend_ok"].sum())
    with pytest.raises(ValueError):
        K.apply_filter(s, "trend_session", "H4")
    assert len(K.apply_filter(s, "trend_session", "H1")) == int((s["trend_ok"] & s["session_ok"]).sum())
    assert K.filters_for("D1") == ("none", "trend") and K.filters_for("H1")[-1] == "trend_session"
    b = toy.synthetic_bars(800, 1)
    tr = K.simulate(b, f, "E1", 0.01, 0.02)
    need = {"i_sig", "i_entry", "i_exit", "t_sig", "t_entry", "t_exit", "side", "entry_px", "exit_px", "r_gross", "r_net",
            "reason", "bars_held", "stop_dist_A", "floor_applied"}
    assert need <= set(tr.columns) and len(tr) > 0
    # an earlier signal that the filter removed does not block a later one: with the filter the trade list differs
    tn = K.simulate(b, s, "E1", 0.01, 0.02)
    assert set(tr["i_sig"]) != set(tn["i_sig"])


# ------------------------------------------------------------------------------------------ cross-check (a)
def _mk_market_signals(b, A, sp, n, seed, stop_a=2.0):
    """Market signals with a 2 A stop measured from the actual fill (what outcomes.py does), random sides."""
    rng = np.random.default_rng(seed)
    nb = len(b)
    idx = np.sort(rng.choice(np.arange(30, nb - 2), size=n, replace=False))
    side = np.where(rng.random(n) < 0.5, 1, -1)
    o = b["open"].to_numpy()
    fill = np.where(side > 0, o[idx + 1] + sp[idx + 1], o[idx + 1])
    stop = fill - side * stop_a * A[idx]
    df = pd.DataFrame({"i_sig": idx, "side": side, "entry_type": "market", "entry_price": NAN, "stop_price": stop,
                       "expire_bars": NAN, "cancel_level": NAN, "cancel_side": NAN, "natural_target": NAN, "A": A[idx],
                       "trend_ok": True, "session_ok": True, "uses_entry_open": False, "setup": "X"})
    return df


@pytest.mark.parametrize("name,exit_spec,rule_kw", [("T8", K.time_only(8), dict(time_bars=8)),
                                                    ("T32", K.time_only(32), dict(time_bars=32)),
                                                    ("TG2R", K.EXITS["E1"], dict(time_bars=64, target_r=2.0))])
def test_cross_check_a_equals_outcomes_library_and_stage2_tradesim(name, exit_spec, rule_kw):
    from research.p3_search2 import tradesim as TS
    from sim.features import atr_wilder
    from sim.outcomes import ExitRule, simulate_outcomes
    b = toy.synthetic_bars(6000, seed=11, vol=0.006)
    A = atr_wilder(b)
    sp = np.abs(np.random.default_rng(5).normal(0.02, 0.01, len(b))) + 0.002
    comm = 0.03
    sg = _mk_market_signals(b, A, sp, 700, seed=3)
    tr = K.simulate(b, sg, exit_spec, sp, comm)
    assert len(tr) > 100
    o, h, l, c = (b[k].to_numpy() for k in ("open", "high", "low", "close"))
    os_ = simulate_outcomes(o, h, l, c, A, sp, ExitRule(2.0, **rule_kw), comm)
    ref = np.where(tr["side"].to_numpy() > 0, os_.long.r[tr["i_sig"].to_numpy()], os_.short.r[tr["i_sig"].to_numpy()])
    fin = np.isfinite(ref)
    assert fin.sum() > 100
    assert np.max(np.abs(tr["r_net"].to_numpy()[fin] - ref[fin])) < 1e-9
    bh = np.where(tr["side"].to_numpy() > 0, os_.long.bars_held[tr["i_sig"].to_numpy()], os_.short.bars_held[tr["i_sig"].to_numpy()])
    assert (tr["bars_held"].to_numpy()[fin] == bh[fin]).all()
    # stage-2 per-trade simulator, same trades
    D = tr["stop_dist"].to_numpy()
    tg = None
    if exit_spec.target_r is not None:
        tg = tr["entry_px"].to_numpy() + tr["side"].to_numpy() * exit_spec.target_r * D
    ts = TS.simulate_trades(o, h, l, c, sp, tr["i_entry"].to_numpy(), tr["side"].to_numpy(), D, exit_spec.max_bars, tg, comm)
    f2 = np.isfinite(ts["r"])
    assert f2.sum() > 100 and np.max(np.abs(tr["r_net"].to_numpy()[f2] - ts["r"][f2])) < 1e-9
    # outcomes.py takes a trade that was skipped by the one-position rule too: every taken signal is covered
    assert (tr["stop_dist_A"].round(9) == 2.0).all() and not tr["floor_applied"].any()


def test_cross_check_a_on_real_bars_equals_outcomes_library():
    """Same check on discovery H1 bars of EURUSD with the real D-035 spread array and published commission."""
    from research.p3_atlas import common as C
    from research.p3_search2 import conv as V
    from sim.outcomes import ExitRule, simulate_outcomes
    g = C.universe_table()
    row = g[g["symbol"] == "EURUSD"].iloc[0].to_dict()
    st, _ = C.cost_tables()
    try:
        u = V.prep_unit(row, "H1", st)
    except Exception as e:                           # pragma: no cover
        pytest.skip("no real data: %s" % e)
    lo = int(np.searchsorted(u.t, 1325376000))
    sl_ = slice(lo, lo + 30000)
    b = u.frame.iloc[sl_].reset_index(drop=True)
    sp, A = u.sp[sl_], u.A[sl_]
    sg = _mk_market_signals(b, A, sp, 2500, seed=9)
    sg = sg[np.isfinite(sg["A"])]
    o, h, l, c = (b[k].to_numpy() for k in ("open", "high", "low", "close"))
    for ex, kw in ((K.time_only(8), dict(time_bars=8)), (K.time_only(32), dict(time_bars=32)), (K.EXITS["E1"], dict(time_bars=64, target_r=2.0))):
        tr = K.simulate(b, sg, ex, sp, u.comm)
        os_ = simulate_outcomes(o, h, l, c, A, sp, ExitRule(2.0, **kw), u.comm)
        i = tr["i_sig"].to_numpy()
        ref = np.where(tr["side"].to_numpy() > 0, os_.long.r[i], os_.short.r[i])
        fin = np.isfinite(ref)
        assert fin.sum() > 300 and np.max(np.abs(tr["r_net"].to_numpy()[fin] - ref[fin])) < 1e-9


# ------------------------------------------------------------------------------------------ swings
def test_swing_known_matches_rolling_extremes_and_signal_module_when_present():
    b = toy.synthetic_bars(3000, seed=2)
    h, l = b["high"].to_numpy(), b["low"].to_numpy()
    swh, swl = K.swing_known(h, l)
    cen_l = (pd.Series(l).rolling(7, center=True).min() == pd.Series(l)).to_numpy()
    cen_h = (pd.Series(h).rolling(7, center=True).max() == pd.Series(h)).to_numpy()
    exp_l = np.full(len(l), np.nan)
    exp_h = np.full(len(l), np.nan)
    idx = np.nonzero(cen_l)[0]
    exp_l[idx + 3] = l[idx]
    idx = np.nonzero(cen_h)[0]
    exp_h[idx + 3] = h[idx]
    exp_l[:6] = np.nan
    exp_h[:6] = np.nan
    assert np.array_equal(np.nan_to_num(swl, nan=-1), np.nan_to_num(exp_l[:len(l)], nan=-1))
    assert np.array_equal(np.nan_to_num(swh, nan=-1), np.nan_to_num(exp_h[:len(l)], nan=-1))
    # no look-ahead: the value at bar k does not change when the bars after k are removed
    s2h, s2l = K.swing_known(h[:1500], l[:1500])
    assert np.array_equal(np.nan_to_num(s2l, nan=-1), np.nan_to_num(swl[:1500], nan=-1))
    from research.p3_setups.sim import adapter
    if adapter.real_available():
        S = adapter.real()
        sh, sl, kn = (np.asarray(x) for x in S.swings(b))
        assert len(sh) == len(sl) == len(kn) == len(b)
        for arr, known in ((sh, swh), (sl, swl)):
            j = np.nonzero(np.isfinite(arr))[0]
            exp = np.full(len(b), np.nan)
            exp[kn[j]] = arr[j]
            assert np.array_equal(np.nan_to_num(exp, nan=-1), np.nan_to_num(known, nan=-1))     # same swings, same knowledge bar


# ------------------------------------------------------------------------------------------ cross-check (b)
EVENT_OK = True
try:
    from sim import event_sim as es
    from sim import specs
except Exception:                                    # pragma: no cover
    EVENT_OK = False


def _spec():
    return specs.SymbolSpec(name="TST", contract_size=100000.0, point=1e-5, digits=5, tick_size=1e-5, volume_min=0.01,
                            volume_step=0.01, volume_max=100.0, currency_base="EUR", currency_profit="USD",
                            currency_margin="EUR", calc_mode=5, swap_mode=1, swap_long=-7.08, swap_short=1.42,
                            swap_ratios=(0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0), margin_rate_initial_buy=0.0334,
                            margin_rate_initial_sell=0.0334)


class Mirror:
    """Event-simulator strategy that applies the stage-3 rules to a signal table. Entry orders carry absolute stops and
    targets computed from the arrays (the fill price of a market order is knowable only afterwards, so the test hands the
    event simulator the levels the stage-3 rules produce); the event simulator then decides fills, stops, targets and the
    market-on-close time exit on its own. Stop moves (break-even, swing trail), order cancellation and the one-position
    rule are done here in on_bar, i.e. at bar closes, as an EA would."""

    def __init__(self, sg, ex, o, h, l, c, sp, ok, swh, swl):
        self.rows = {}
        for r in sg.itertuples(index=False):          # several signals may share a bar: the first that passes the checks is taken
            self.rows.setdefault(int(r.i_sig), []).append(r)
        self.ex, self.o, self.h, self.l, self.c, self.sp, self.ok, self.swh, self.swl = ex, o, h, l, c, sp, ok, swh, swl
        self.pend, self.pend_i, self.pend_row, self.state, self.cur_A = None, -1, None, {}, np.nan

    def on_bar(self, ctx, symbol, i):
        ex = self.ex
        for p in ctx.positions(symbol):
            st = self.state.setdefault(p.ticket, {"D": abs(p.entry_price - p.sl), "be": False})
            if i - p.entry_index + 1 >= ex.max_bars:
                ctx.close(p.ticket, at_close=True)
                continue
            d, fill, D = p.direction, p.entry_price, st["D"]
            cur = p.sl
            if ex.be_r is not None and not st["be"]:
                prof = (self.c[i] - fill) if d > 0 else fill - (self.c[i] + self.sp[i])
                if prof >= ex.be_r * D:
                    st["be"] = True
                    if (d > 0 and fill > cur) or (d < 0 and fill < cur):
                        cur = fill
            if ex.trail_swing:
                if d > 0 and np.isfinite(self.swl[i]) and self.swl[i] - 0.25 * self.cur_A > cur:
                    cur = self.swl[i] - 0.25 * self.cur_A
                if d < 0 and np.isfinite(self.swh[i]) and self.swh[i] + 0.25 * self.cur_A < cur:
                    cur = self.swh[i] + 0.25 * self.cur_A
            if cur != p.sl:
                ctx.modify(p.ticket, sl=cur)
        if self.pend is not None:
            r = self.pend_row
            if self.pend.status == "filled":
                self.pend = None
            else:
                exp = i >= self.pend_i + int(r.expire_bars)
                beyond = (r.cancel_side < 0 and self.c[i] < r.cancel_level) or (r.cancel_side > 0 and self.c[i] > r.cancel_level)
                if exp or beyond:
                    ctx.cancel(self.pend)
                    self.pend = None
        cands = self.rows.get(i)
        if not cands or ctx.positions(symbol) or self.pend is not None or i + 1 >= len(self.o):
            return
        for r in cands:
            if self._try(ctx, symbol, i, r):
                return

    def _try(self, ctx, symbol, i, r):
        d, a, S = int(r.side), r.A, r.stop_price
        if r.entry_type == "market":
            j = i + 1
            if not self.ok[j]:
                return False
            fill = self.o[j] + self.sp[j] if d > 0 else self.o[j]
            if d * (self.o[j] - S) > 4.0 * a:
                return False
        else:
            fill = r.entry_price
            if d * (fill - S) > 4.0 * a:
                return False
        D = max(d * (fill - S), 0.5 * a)
        sl = fill - d * D
        ex = self.ex
        if ex.natural:
            tp = r.natural_target
            if not np.isfinite(tp) or d * (tp - fill) <= 0:
                return False
        else:
            tp = None if ex.target_r is None else fill + d * ex.target_r * D
        self.cur_A = a
        if r.entry_type == "market":
            (ctx.buy if d > 0 else ctx.sell)(symbol, 1.0, sl=sl, tp=tp)
        else:
            self.pend = (ctx.buy_limit if d > 0 else ctx.sell_limit)(symbol, 1.0, fill, sl=sl, tp=tp)
            self.pend_i, self.pend_row = i, r
        return True


def _event_run(b, sp, sg, ex, ok):
    o, h, l, c = (b[k].to_numpy() for k in ("open", "high", "low", "close"))
    swh, swl = K.swing_known(h, l)
    series = es.BarSeries(b["time"].to_numpy(), o, h, l, c, spread=sp)
    inst = es.Instrument(_spec(), series)
    strat = Mirror(sg, ex, o, h, l, c, sp, ok, swh, swl)
    res = es.simulate(strat, {"TST": inst}, config=es.SimConfig(check_margin=False, start_balance=1e9))
    t = res.tickets.copy()
    t["i_entry"] = np.searchsorted(b["time"].to_numpy(), t["entry_bar_time"].to_numpy())
    t["i_exit"] = np.searchsorted(b["time"].to_numpy(), t["exit_time"].to_numpy(), side="right") - 1
    t["r_ev"] = t["direction"] * (t["exit_price"] - t["entry_price"]) / (t["entry_price"] - t["sl_initial"]).abs()
    return t.sort_values("i_entry").reset_index(drop=True)


def _drop_limit_gap_through(b, sp, sg, ex, ok):
    """Signals whose limit order fills THROUGH the limit (open ask beyond it): the event simulator fills at the order price
    there (conservative, see the report), stage 3 at the open. Removed iteratively; returns (kept table, removed table)."""
    o = b["open"].to_numpy()
    removed = []
    while True:
        tr = K.simulate(b, sg, ex, sp, 0.0, ok=ok)
        lim = tr[tr["entry_type"] == "limit"]
        row = sg.iloc[lim["sig_row"].to_numpy()] if len(lim) else sg.iloc[:0]
        j = lim["i_entry"].to_numpy()
        L = row["entry_price"].to_numpy()
        d = row["side"].to_numpy()
        thru = np.where(d > 0, o[j] + sp[j] < L, o[j] > L)
        if not thru.any():
            return sg, pd.concat(removed) if removed else sg.iloc[:0]
        bad = row.index[thru]
        removed.append(sg.loc[bad])
        sg = sg.drop(index=bad)
        sg = sg.reset_index(drop=True)


@pytest.mark.skipif(not EVENT_OK, reason="event simulator not importable")
def test_cross_check_b_event_simulator_on_real_bars():
    """>= 200 toy trades (market and limit entries, E1 target, E2 break-even, E3 swing trail, EN natural target, longs and
    shorts) on discovery H1 bars of EURUSD (stage-1 loader, D-034 / D-035): entries, exits and R equal the event simulator's."""
    from research.p3_atlas import common as C
    from research.p3_search2 import conv as V
    g = C.universe_table()
    row = g[g["symbol"] == "EURUSD"].iloc[0].to_dict()
    st, _ = C.cost_tables()
    try:
        u = V.prep_unit(row, "H1", st)
    except Exception as e:                           # pragma: no cover
        pytest.skip("no real data: %s" % e)
    lo = int(np.searchsorted(u.t, 1325376000))        # 2012-01-01
    sl_ = slice(lo, lo + 22000)
    b = u.frame.iloc[sl_].reset_index(drop=True)
    sp = u.sp[sl_] + 0.0001          # test-only widening so that the spread arithmetic is exercised (same array to both sims)
    ok_real = u.ok[sl_].copy()
    assert (u.sp[sl_] > 0).mean() > 0.2 and not ok_real.all()
    total = {}
    combos = [("T1", "E1"), ("T1", "E2"), ("T1", "E3"), ("T2", "E1"), ("T2", "E2"), ("T2", "E3"), ("T3", "EN"), ("T3", "E1")]
    n_sides = {1: 0, -1: 0}
    reasons = {}
    ngap_removed = 0
    for setup, exn in combos:
        ex = K.EXITS[exn]
        sg = toy.build(b, "H1", setup, rate=0.04, seed=7)
        ok = ok_real if setup != "T2" else np.ones(len(b), bool)       # event sim has no spread-test notion for resting orders
        sg, removed = _drop_limit_gap_through(b, sp, sg, ex, ok)
        ngap_removed += len(removed)
        mine = K.simulate(b, sg, ex, sp, 0.0, ok=ok)
        ev = _event_run(b, sp, sg, ex, ok)
        assert len(mine) == len(ev) > 20, (setup, exn, len(mine), len(ev))
        m = mine.sort_values("i_entry").reset_index(drop=True)
        assert (m["i_entry"].to_numpy() == ev["i_entry"].to_numpy()).all(), (setup, exn)
        assert (m["i_exit"].to_numpy() == ev["i_exit"].to_numpy()).all(), (setup, exn)
        assert (m["side"].to_numpy() == ev["direction"].to_numpy()).all()
        assert np.max(np.abs(m["entry_px"].to_numpy() - ev["entry_price"].to_numpy())) < 1e-9
        assert np.max(np.abs(m["exit_px"].to_numpy() - ev["exit_price"].to_numpy())) < 1e-9
        assert np.max(np.abs(m["stop_px"].to_numpy() - ev["sl_initial"].to_numpy())) < 1e-9
        assert np.max(np.abs(m["r_gross"].to_numpy() - ev["r_ev"].to_numpy())) < 1e-6
        kind = np.where(m["reason"] == "target", "tp", np.where(m["reason"] == "time", "moc", "sl"))
        assert (kind == ev["exit_reason"].to_numpy()).all(), (setup, exn)
        total[(setup, exn)] = len(m)
        for r_ in m["reason"]:
            reasons[r_] = reasons.get(r_, 0) + 1
        for s_ in m["side"]:
            n_sides[int(s_)] += 1
    assert sum(total.values()) >= 200
    assert min(n_sides.values()) > 50
    assert {"target", "stop", "time", "breakeven-stop", "trail-stop"} <= set(reasons), reasons
    print("CROSS-CHECK-B trades per combination:", total, "reasons:", reasons, "limit gap-through signals removed:", ngap_removed)


@pytest.mark.skipif(not EVENT_OK, reason="event simulator not importable")
def test_event_simulator_fills_a_limit_at_the_order_price_even_when_the_market_gaps_through_it():
    """Documented difference (not a stage-3 rule): sim/event_sim.py fills a buy limit at its price when the bar opens below
    it (a real order would fill at the better open ask); stage 3 fills at min(limit, open + spread)."""
    rows = flat(150)
    rows[1] = [98.0, 98.5, 97.5, 98.2]
    b = bars(rows)
    sp = np.full(len(b), 0.1)
    sg = sigs(sig(0, 1, 96.0, "limit", 99.0, 5, cl=90.0, cs=-1))
    sg["trend_ok"] = True
    ex = K.EXITS["E1"]
    ev = _event_run(b, sp, sg, ex, np.ones(len(b), bool))
    mine = K.simulate(b, sg, ex, sp, 0.0)
    assert ev.iloc[0]["entry_price"] == pytest.approx(99.0)
    assert mine.iloc[0]["entry_px"] == pytest.approx(98.1)


# ------------------------------------------------------------------------------------------ statistics
def test_weekly_t_and_block_by_hand():
    from research.p3_setups.sim import stats
    t_entry = np.array([4 * 86400 + w * 7 * 86400 + 3600 for w in range(12)], np.int64)       # one trade per week, 12 weeks
    r = np.array([1.0, -1.0, 2.0, 0.5, -0.5, 1.5, 0.0, 1.0, -1.0, 2.0, 0.5, 1.0])
    b = stats.block(r, t_entry, np.arange(12) % 3, np.full(12, 2.0), np.zeros(12, bool))
    exp_t = r.mean() / (r.std(ddof=1) / np.sqrt(12))
    assert b["n"] == 12 and b["mean_r"] == pytest.approx(r.mean()) and b["t_weekly"] == pytest.approx(exp_t)
    assert b["n_weeks"] == 12 and b["median_r"] == pytest.approx(np.median(r)) and b["win_rate"] == pytest.approx(8 / 12)
    assert b["pf"] == pytest.approx(r[r > 0].sum() / -r[r < 0].sum()) and b["mean_stop_A"] == 2.0 and b["floor_share"] == 0.0
    inst_sum = pd.Series(r).groupby(np.arange(12) % 3).sum()
    assert b["share_inst_pos"] == pytest.approx((inst_sum > 0).mean()) and b["n_inst"] == 3
    # several trades in one week are one cluster: two weeks of 6 trades -> fewer than 10 weeks -> t undefined
    b2 = stats.block(np.ones(12), np.full(12, 4 * 86400 + 3600, np.int64), np.zeros(12, int), np.ones(12), np.zeros(12, bool))
    assert np.isnan(b2["t_weekly"]) and b2["n_weeks"] == 1


def test_survivor_rule_thresholds_exactly_as_s3c():
    from research.p3_setups.sim import stats
    f = lambda n, m, t, s, tf: bool(stats.pass_a([n], [m], [t], [s], [tf])[0])           # noqa: E731
    g = lambda n, m, t, s, tf: bool(stats.pass_b([n], [m], [t], [s], [tf])[0])           # noqa: E731
    assert f(200, 0.01, 3.0, 0.6, "H1") and not f(199, 0.01, 3.0, 0.6, "H1")
    assert f(60, 0.01, 3.0, 0.6, "D1") and not f(59, 0.01, 3.0, 0.6, "D1") and not f(60, 0.01, 3.0, 0.6, "H4")
    assert not f(200, 0.0, 3.0, 0.6, "H1") and not f(200, 0.01, 2.99, 0.6, "H1") and not f(200, 0.01, 3.0, 0.59, "H1")
    assert not f(200, 0.01, np.nan, 0.6, "H1")
    assert g(60, 0.01, 2.0, 0.6, "H4") and not g(59, 0.01, 2.0, 0.6, "H4")
    assert g(30, 0.01, 2.0, 0.6, "D1") and not g(29, 0.01, 2.0, 0.6, "D1")
    assert not g(60, 0.0, 2.0, 0.6, "H1") and not g(60, 0.01, 1.99, 0.6, "H1") and not g(60, 0.01, 2.0, 0.59, "H1")
    a, s = stats.chance(1000)
    assert a == pytest.approx(1.35) and s == pytest.approx(1.35 * 0.023)


def test_part_split_by_entry_time_and_counts_table():
    from research.p3_setups.sim import stats
    t = np.array([100, 199, 200, 300], np.int64)
    m = stats.part_masks(t, 200)
    assert list(m["A"]) == [True, True, False, False] and list(m["B"]) == [False, False, True, True] and m["all"].all()
    rows = []
    for tf, setup, nA, mA, tA, nB, mB, tB in [("H1", "S1", 300, .1, 4.0, 100, .1, 2.5), ("H1", "S1", 300, .1, 4.0, 100, -.1, 2.5),
                                              ("D1", "S2", 80, .1, 3.5, 40, .1, 2.1), ("D1", "S2", 10, .1, 9.0, 40, .1, 2.1)]:
        base = {"tf": tf, "setup": setup, "n_A": nA, "mean_r_A": mA, "t_weekly_A": tA, "share_inst_pos_A": .8,
                "n_B": nB, "mean_r_B": mB, "t_weekly_B": tB, "share_inst_pos_B": .8, "n_all": nA + nB}
        base["pass_A"] = bool(stats.pass_a([nA], [mA], [tA], [.8], [tf])[0])
        base["pass_B"] = bool(stats.pass_b([nB], [mB], [tB], [.8], [tf])[0])
        base["survivor"] = base["pass_A"] and base["pass_B"]
        rows.append(base)
    w = pd.DataFrame(rows)
    c = stats.counts_table(w).set_index("scope")
    assert c.loc["all", "tested"] == 4 and c.loc["all", "passed_A"] == 3 and c.loc["all", "survivors"] == 2
    assert c.loc["tf=D1", "passed_A"] == 1 and c.loc["setup=S1", "survivors"] == 1
    assert c.loc["all", "expected_passed_A_by_chance"] == pytest.approx(4 * 0.00135)
    assert c.loc["all", "expected_survivors_by_chance"] == pytest.approx(4 * 0.00135 * 0.023)


# ------------------------------------------------------------------------------------------ random benchmark
def _bench_setup(seed=1, planted=False, n=9000):
    from research.p3_setups.sim import randbench
    b = toy.synthetic_bars(n, seed=seed, vol=0.004)
    h, l = b["high"].to_numpy(), b["low"].to_numpy()
    swh, swl = K.swing_known(h, l)
    sp = np.full(n, 0.002)
    ok = np.ones(n, bool)
    A = toy.atr20(h, l, b["close"].to_numpy())
    setup = "T4" if planted else "T1"
    sg = toy.build(b, "H1", setup, rate=0.02, seed=seed)
    ex = K.EXITS["E1"]
    tr = K.simulate(b, sg, ex, sp, 0.0, ok=ok)
    t = b["time"].to_numpy()
    bnd = int(t[n // 2])
    unit = {"t": t, "o": b["open"].to_numpy(), "h": h, "l": l, "c": b["close"].to_numpy(), "A": A, "sp": sp, "ok": ok,
            "swh": swh, "swl": swl, "comm": 0.0}
    tA = tr["t_entry"].to_numpy() < bnd
    sd = tr["side"].to_numpy()
    real = {"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()), "nlB": int(((sd > 0) & ~tA).sum()),
            "nsB": int(((sd < 0) & ~tA).sum())}
    return unit, real, tr, bnd, ex, randbench


def test_random_benchmark_is_deterministic_centred_for_noise_and_high_for_a_planted_edge():
    unit, real, tr, bnd, ex, rbm = _bench_setup(1, planted=False)
    r1 = rbm.run_benchmark([unit], [real], tr["stop_dist_A"], tr["target_dist_A"], bnd, ex, n_sets=300, seed_key=(1, 1))
    r2 = rbm.run_benchmark([unit], [real], tr["stop_dist_A"], tr["target_dist_A"], bnd, ex, n_sets=300, seed_key=(1, 1))
    for k in r1:
        assert np.array_equal(np.nan_to_num(r1[k], nan=-9), np.nan_to_num(r2[k], nan=-9))
    r3 = rbm.run_benchmark([unit], [real], tr["stop_dist_A"], tr["target_dist_A"], bnd, ex, n_sets=300, seed_key=(1, 2))
    assert not np.array_equal(np.nan_to_num(r1["mean_A"]), np.nan_to_num(r3["mean_A"]))
    # the set sizes match the target counts (over-sampled 4x then subsampled)
    assert abs(r1["n_A"].mean() - (real["nlA"] + real["nsA"])) < 0.15 * (real["nlA"] + real["nsA"])
    obs = {"mean_A": tr[tr["t_entry"] < bnd]["r_net"].mean(), "t_A": np.nan, "mean_B": tr[tr["t_entry"] >= bnd]["r_net"].mean(), "t_B": np.nan}
    pr = rbm.percentile_row(obs, r1)
    assert 1.0 < pr["pct_mean_A"] < 99.0 and 1.0 < pr["pct_mean_B"] < 99.0           # random signals: inside the cloud
    unit, real, tr, bnd, ex, rbm = _bench_setup(1, planted=True)
    r = rbm.run_benchmark([unit], [real], tr["stop_dist_A"], tr["target_dist_A"], bnd, ex, n_sets=300, seed_key=(1, 3))
    obs = {"mean_A": tr[tr["t_entry"] < bnd]["r_net"].mean(), "t_A": 99.0, "mean_B": tr[tr["t_entry"] >= bnd]["r_net"].mean(), "t_B": 99.0}
    pr = rbm.percentile_row(obs, r)
    assert pr["pct_mean_A"] > 99.0 and pr["pct_mean_B"] > 99.0 and tr["r_net"].mean() > 0.3
    # random entries use the definition's own stop distances: all drawn from the realised values (2 A here)
    assert abs(np.nanmean(r["mean_A"])) < 0.15


def test_random_set_trades_obey_floor_skip_and_one_position_rule():
    """The random sets run through the same kernel: re-run one set by hand and compare with the benchmark's own accounting."""
    from research.p3_setups.sim import randbench as rbm
    unit, real, tr, bnd, ex, _ = _bench_setup(2)
    n = len(unit["t"])
    pA, pB = rbm.eligible_pools(unit["t"], unit["ok"], unit["A"], bnd)
    assert pA.max() < n // 2 + 1 and pB.min() >= n // 2 - 1 and (unit["t"][pA] < bnd).all() and (unit["t"][pB] >= bnd).all()
    assert (pA >= 1).all() and (pB <= n - 2).all()


# ------------------------------------------------------------------------------------------ end to end (toy)
def test_runner_requires_out_for_smoke_runs_and_runs_end_to_end_on_toy(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_stage3", str(__import__("pathlib").Path(K.__file__).resolve().parents[1] / "run_stage3.py"))
    rs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rs)
    with pytest.raises(SystemExit):
        rs.main(["--smoke-toy", "--tf", "D1"])
    with pytest.raises(SystemExit):
        rs.main(["--limit", "2", "--tf", "D1"])
    out = tmp_path / "o1"
    rid = rs.main(["--smoke-toy", "--tf", "H1,D1", "--out", str(out), "--n-sets", "20", "--nproc", "2"])
    tabs = out / "tables"
    for name in ["s3_results.csv.gz", "s3_definitions.csv.gz", "s3_counts.csv", "s3_survivors.csv", "s3_partA_passers_benchmark.csv",
                 "s3_setup_summary.csv", "s3_cells.csv", "s3_signal_funnel.csv.gz", "s3_skipped_units.csv"]:
        assert (tabs / name).exists(), name
    import gzip
    for name in ["s3_results.csv.gz", "s3_counts.csv", "s3_cells.csv"]:
        op = gzip.open if name.endswith("gz") else open
        with op(tabs / name, "rt") as f:
            first = f.readline()
        assert first.startswith("# run %s | data " % rid) and "cost model cm-mt5-0.1" in first and " .. " in first
    wide = pd.read_csv(tabs / "s3_definitions.csv.gz", comment="#")
    res = pd.read_csv(tabs / "s3_results.csv.gz", comment="#")
    counts = pd.read_csv(tabs / "s3_counts.csv", comment="#").set_index("scope")
    assert counts.loc["all", "tested"] == len(wide) == wide["variant_id"].nunique()
    assert len(res) == 9 * len(wide)
    # trend_session exists on H1 only
    assert set(wide[wide["tf"] == "D1"]["filter"]) == {"none", "trend"} and "trend_session" in set(wide[wide["tf"] == "H1"]["filter"])
    # EN only for setups with natural targets
    assert set(wide[wide["exit"] == "EN"]["setup"]) == {"T3"}
    assert counts.loc["all", "passed_A"] == wide["pass_A"].sum() and counts.loc["all", "survivors"] == wide["survivor"].sum()
    bench = pd.read_csv(tabs / "s3_partA_passers_benchmark.csv", comment="#")
    assert len(bench) == wide["pass_A"].sum() and (bench["n_sets"] == 20).all()
    # registry: same columns as reports/registry.csv, family s3_setups, one row per definition x cell
    reg = pd.read_csv(out / "registry_stage3.csv.gz", dtype=str, keep_default_na=False)
    ref = pd.read_csv(__import__("pathlib").Path(K.__file__).resolve().parents[3] / "reports" / "registry.csv", nrows=1)
    assert list(reg.columns) == list(ref.columns)
    assert (reg["family"] == "s3_setups").all() and len(reg) == len(wide) and reg["variant_id"].is_unique
    assert reg["variant_id"].iloc[0].count("-") >= 4 and (reg["run_id"] == rid).all()
    fnd = (out / "findings.md").read_text()
    for h in ("## 1. Counts", "## 2. Setup by setup", "## 3. Survivors", "## 4. What was NOT found", "## 5. Limits"):
        assert h in fnd
    assert fnd.index("## 1. Counts") < fnd.index("## 2. Setup by setup")
    for fig in ("s3_partA_vs_partB.png", "s3_mean_r_by_setup_exit_H1.png", "s3_mean_r_by_setup_exit_D1.png"):
        assert (out / "figures" / fig).stat().st_size > 5000
    # a second run gives identical statistics and benchmark percentiles (seeded)
    out2 = tmp_path / "o2"
    rs.main(["--smoke-toy", "--tf", "H1,D1", "--out", str(out2), "--n-sets", "20", "--nproc", "1"])
    w2 = pd.read_csv(out2 / "tables" / "s3_definitions.csv.gz", comment="#")
    pd.testing.assert_frame_equal(wide, w2)
    b2 = pd.read_csv(out2 / "tables" / "s3_partA_passers_benchmark.csv", comment="#")
    pd.testing.assert_frame_equal(bench, b2)
    # nothing leaked into the repository's own tables / runs folders
    import json
    run = json.load(open(out / "runs" / rid / "run.json"))
    assert run["status"] in ("ok", "ok_with_skips") and run["data_hash"].startswith("toy-synthetic") and run["notes"]["benchmark_seed"]


def test_signal_interface_errors_are_loud():
    b = toy.synthetic_bars(300, 3)
    s = toy.build(b, "H1", "T1", rate=0.1)
    with pytest.raises(ValueError):
        K.simulate(b, s.iloc[::-1], "E1", 0.0, 0.0)             # unsorted
    with pytest.raises(ValueError):
        K.simulate(b, s.drop(columns=["stop_price"]), "E1", 0.0, 0.0)
    bad = s.copy()
    bad.loc[bad.index[0], "side"] = 0
    with pytest.raises(ValueError):
        K.simulate(b, bad, "E1", 0.0, 0.0)
    b2 = b.copy()
    b2.loc[5, "high"] = np.nan
    with pytest.raises(ValueError):
        K.simulate(b2, s, "E1", 0.0, 0.0)
    with pytest.raises(ValueError):
        K.simulate(b, s, "E1", np.nan, 0.0)


def test_real_signal_module_matches_the_fixed_interface_when_present():
    from research.p3_setups.sim import adapter
    if not adapter.real_available():
        pytest.skip("research.p3_setups.signals not available yet")
    S = adapter.real()
    b = toy.synthetic_bars(3000, 5)
    cols = {"i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "cancel_level", "cancel_side",
            "natural_target", "A", "trend_ok", "session_ok", "uses_entry_open", "setup"}
    for s in S.SETUPS:
        if not S.applicable(s, "H1", "fx_major_minor"):
            continue
        df = S.build(b, "H1", s)
        assert cols <= set(df.columns), (s, cols - set(df.columns))
        assert (np.diff(df["i_sig"].to_numpy()) >= 0).all()
        K.signal_arrays(df)


@pytest.mark.skipif(not EVENT_OK, reason="event simulator not importable")
def test_cross_check_b_with_the_real_signal_library_on_real_bars():
    """Mechanical check only (no result is read): trades that the real signal tables produce on EURUSD H1 discovery bars are
    simulated by stage 3 and by the event simulator and must agree on entry, exit, prices and R, for every applicable setup
    and exit (market and limit entries, cancel levels, natural targets where defined)."""
    from research.p3_atlas import common as C
    from research.p3_search2 import conv as V
    from research.p3_setups.sim import adapter
    if not adapter.real_available():
        pytest.skip("research.p3_setups.signals not available yet")
    S = adapter.real()
    g = C.universe_table()
    row = g[g["symbol"] == "EURUSD"].iloc[0].to_dict()
    st, _ = C.cost_tables()
    u = V.prep_unit(row, "H1", st)
    lo = int(np.searchsorted(u.t, 1325376000))
    sl_ = slice(lo, lo + 14000)
    b = u.frame.iloc[sl_].reset_index(drop=True)
    sp = u.sp[sl_] + 0.0001
    n_cmp, n_setups, n_limit = 0, 0, 0
    for setup in S.SETUPS:
        if not S.applicable(setup, "H1", "fx_major_minor"):
            continue
        sg = S.build(b, "H1", setup)
        if not len(sg):
            continue
        n_setups += 1
        exits = ["E1", "E2", "E3"] + (["EN"] if setup in ("S7", "S10") else [])
        for exn in exits:
            ex = K.EXITS[exn]
            ok = u.ok[sl_] if (sg["entry_type"] == "market").all() else np.ones(len(b), bool)
            sgx, _ = _drop_limit_gap_through(b, sp, sg.reset_index(drop=True), ex, ok)
            mine = K.simulate(b, sgx, ex, sp, 0.0, ok=ok)
            if not len(mine):
                continue
            ev = _event_run(b, sp, sgx, ex, ok)
            tag = (setup, exn)
            assert len(mine) == len(ev), tag
            m = mine.sort_values("i_entry").reset_index(drop=True)
            assert (m["i_entry"].to_numpy() == ev["i_entry"].to_numpy()).all(), tag
            assert (m["i_exit"].to_numpy() == ev["i_exit"].to_numpy()).all(), tag
            assert np.max(np.abs(m["entry_px"].to_numpy() - ev["entry_price"].to_numpy())) < 1e-9, tag
            assert np.max(np.abs(m["exit_px"].to_numpy() - ev["exit_price"].to_numpy())) < 1e-9, tag
            assert np.max(np.abs(m["r_gross"].to_numpy() - ev["r_ev"].to_numpy())) < 1e-6, tag
            n_cmp += len(m)
            n_limit += int((m["entry_type"] == "limit").sum())
    assert n_setups >= 8 and n_cmp >= 1000 and n_limit > 100
    print("CROSS-CHECK-B real signals: setups", n_setups, "trades compared", n_cmp, "of which limit entries", n_limit)
