"""Position structures (programme v1.9 s3g): hand-built bar series on the event simulator. Every scenario is computed by hand in
its comment. Instrument: contract 100, price about 100, volume step 0.01, USD account and profit, commission zero, spread 0.02
unless stated, A (ATR) set explicitly per bar. 1 lot gains / loses 100 USD per 1.00 of price."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from research.p3_structures import arrays as AR
from research.p3_structures import strategies as ST
from sim import event_sim as es
from sim import specs

MON = 4 * 86400            # a Monday 00:00 (raw server time); bar k opens at hour k % 24
SP = 0.02
NAN = float("nan")


def mkspec(**kw):
    base = dict(name="TST", contract_size=100.0, point=0.01, digits=2, tick_size=0.01, volume_min=0.01, volume_step=0.01,
                volume_max=1000.0, currency_base="TST", currency_profit="USD", currency_margin="USD", calc_mode=0,
                swap_mode=0, commission=specs.Commission("none", 0.0, True, "published"))
    base.update(kw)
    return specs.SymbolSpec(**base)


def mkunit(rows, A=1.0, sp=SP, ok=None, step=3600, t0=MON, name="TST", sp_arr=None):
    a = np.asarray(rows, float)
    n = len(a)
    t = t0 + step * np.arange(n, dtype=np.int64)
    Aa = np.full(n, float(A)) if np.isscalar(A) else np.asarray(A, float)
    spa = np.full(n, float(sp)) if sp_arr is None else np.asarray(sp_arr, float)
    okk = np.ones(n, bool) if ok is None else np.asarray(ok, bool)
    frame = pd.DataFrame({"time": t, "open": a[:, 0], "high": a[:, 1], "low": a[:, 2], "close": a[:, 3], "tick_volume": 100})
    return SimpleNamespace(symbol=name, t=t, o=a[:, 0], h=a[:, 1], l=a[:, 2], c=a[:, 3], sp=spa, ok=okk, A=Aa, frame=frame)


def run(strategy_fn, units, spec_kw=None, cfg=None, tf="H1", close_end=False):
    """strategy_fn(ua) -> strategy; units = list of unit namespaces."""
    ua = {u.symbol: AR.UA(u, tf) for u in units}
    strat = strategy_fn(ua)
    inst = {}
    for u in units:
        inst[u.symbol] = es.Instrument(mkspec(name=u.symbol, **(spec_kw or {})), es.BarSeries(u.t, u.o, u.h, u.l, u.c, spread=u.sp))
    cfg = cfg or es.SimConfig(leverage=30.0, close_open_at_end=close_end)
    res = es.simulate(strat, inst, config=cfg)
    return strat, res, ua


def flat_rows(n, p=100.0):
    return [[p, p, p, p] for _ in range(n)]


def rows_with(n, edits, p=100.0):
    r = flat_rows(n, p)
    for k, v in edits.items():
        r[k] = list(v)
    return r


# =================================================================================================== engine additions
def test_engine_reprice_moves_a_pending_order_and_callback_sizes_at_the_fill():
    """A buy limit placed at 99.0 is re-priced to 99.5 at the close of bar 2; bar 3 trades down to 99.4 (ask 99.42) and fills it
    at 99.5. The callback receives the fill price, the bar open and the spread, and returns lots, stop and target."""
    rows = rows_with(8, {3: (100.0, 100.0, 99.4, 99.6)})
    seen = {}

    class S:
        def __init__(self):
            self.o = None

        def on_bar(self, ctx, sym, i):
            if i == 1:
                def cb(od, px, o, sp, t, j):
                    seen.update(px=px, o=o, sp=sp, j=j, t=t)
                    return 0.05, 98.0, 101.0
                self.o = ctx.buy_limit(sym, 0.01, 99.0, cb=cb)
            if i == 2:
                ctx.reprice(self.o, 99.5)

    u = mkunit(rows)
    res = es.simulate(S(), {"TST": es.Instrument(mkspec(), es.BarSeries(u.t, u.o, u.h, u.l, u.c, spread=u.sp))},
                      config=es.SimConfig(close_open_at_end=True))
    assert seen["px"] == pytest.approx(99.5) and seen["o"] == 100.0 and seen["sp"] == SP and seen["j"] == 3
    tk = res.tickets.iloc[0]
    assert tk["entry_price"] == pytest.approx(99.5) and tk["lots"] == 0.05 and tk["sl_initial"] == 98.0 and tk["tp_initial"] == 101.0


def test_engine_callback_decline_and_unreachable_price():
    rows = rows_with(8, {3: (100.0, 100.0, 99.0, 99.6)})

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 1:
                ctx.buy_limit(sym, 0.01, 99.5, cb=lambda od, px, o, sp, t, j: None)
                self.o2 = ctx.buy_limit(sym, 0.01, 99.5)
            if i == 2:
                ctx.reprice(self.o2, -float("inf"))

    u = mkunit(rows)
    res = es.simulate(S(), {"TST": es.Instrument(mkspec(), es.BarSeries(u.t, u.o, u.h, u.l, u.c, spread=u.sp))})
    assert res.counters["declined_at_fill"] == 1 and res.counters["orders_filled"] == 0 and len(res.tickets) == 0


# =================================================================================================== Q1
def q1(trigger="TA", d=1.0, runner="R1"):
    return lambda ua: ST.Q1(ua, trigger, d, runner)


def q1_rows(n, edits):
    return rows_with(n, edits)


def test_q1_both_legs_open_with_stops_d_from_the_trigger_open_and_equal_sizes():
    """TA at the 09:00 bar (bar 9), A = 1, d = 1 A. Equity 10,000, each leg risks 0.25% = 25. The long pays ask 100.02 and has
    its stop at open - 1 = 99.00, i.e. 1.02 from the fill = 102 per lot -> 25 / 102 = 0.245 -> 0.24 lots; the short sells at the
    bid 100.00 with its stop at 101.00 and gets the same 0.24 lots. Episode risk = 0.24 x (1.02 + 1.00) x 100 = 48.48."""
    rows = q1_rows(14, {9: (100.0, 100.5, 99.6, 100.2)})
    st, res, _ = run(q1(), [mkunit(rows)], close_end=True)
    t = res.tickets.sort_values("direction", ascending=False).reset_index(drop=True)
    assert list(t["lots"]) == [0.24, 0.24]
    assert t.loc[0, "entry_price"] == pytest.approx(100.02) and t.loc[0, "sl_initial"] == pytest.approx(99.0)
    assert t.loc[1, "entry_price"] == pytest.approx(100.0) and t.loc[1, "sl_initial"] == pytest.approx(101.0)
    assert (t["entry_bar_time"] == MON + 9 * 3600).all()
    e = res.episodes.iloc[0]
    assert e["risk_amount"] == pytest.approx(48.48) and e["n_tickets"] == 2


def test_q1_half_a_d_gives_bigger_size():
    """d = 0.5 A: long stop 99.50 (0.52 from the fill) -> 25 / 52 = 0.48 lots on both legs; short stop 100.50."""
    rows = q1_rows(14, {9: (100.0, 100.3, 99.7, 100.2)})
    st, res, _ = run(q1(d=0.5), [mkunit(rows)], close_end=True)
    t = res.tickets.sort_values("direction", ascending=False).reset_index(drop=True)
    assert list(t["lots"]) == [0.48, 0.48]
    assert t.loc[0, "sl_initial"] == pytest.approx(99.5) and t.loc[1, "sl_initial"] == pytest.approx(100.5)


def test_q1_loser_stopped_runner_r1_trails_two_a_behind_the_highest_close():
    """Bar 10 trades up to 101.5: the short is stopped at 101.00 (loss 1.00 x 24 = 24.00). At that close the runner (long) has
    highest close 101.4, so its stop goes to 101.4 - 2 = 99.4 (was 99.0), from bar 11. Bar 11 closes 101.9 -> stop 99.9 from bar
    12. Bar 12 opens 101.9 and trades down to 99.3: the stop fills at 99.9: (99.9 - 100.02) x 24 = -2.88. Net -26.88."""
    rows = q1_rows(16, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 100.1, 101.4), 11: (101.4, 102.0, 100.8, 101.9),
                        12: (101.9, 102.0, 99.3, 99.5)})
    st, res, _ = run(q1(runner="R1"), [mkunit(rows)], close_end=True)
    t = res.tickets.sort_values("exit_time").reset_index(drop=True)
    assert list(t["direction"]) == [-1, 1] and list(t["exit_reason"]) == ["sl", "sl"]
    assert t.loc[0, "exit_price"] == pytest.approx(101.0) and t.loc[0, "net_pnl"] == pytest.approx(-24.0)
    assert t.loc[1, "exit_price"] == pytest.approx(99.9) and t.loc[1, "net_pnl"] == pytest.approx(-2.88)
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(-26.88)


def test_q1_runner_r1_never_moves_the_stop_against_the_position():
    """With d = 1 A the first trail level 101.4 - 2 = 99.4 is above the stop 99.0, but a later lower close must not lower it:
    bar 11 closes 100.5 (level 98.5 < 99.4): the stop stays 99.4, and bar 12 trading to 99.3 stops the runner at 99.4."""
    rows = q1_rows(16, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 100.1, 101.4), 11: (101.4, 101.4, 100.4, 100.5),
                        12: (100.5, 100.6, 99.3, 99.5)})
    st, res, _ = run(q1(runner="R1"), [mkunit(rows)], close_end=True)
    t = res.tickets.sort_values("exit_time").reset_index(drop=True)
    assert t.loc[1, "exit_price"] == pytest.approx(99.4)


def test_q1_runner_r2_stop_to_entry_and_target_four_d():
    """Same first bars, R2: after the short is stopped the long's stop goes to its entry 100.02 and a target 4 d = 4.00 above it
    (104.02) is set. Bar 12 trades up to 104.5: the target fills at 104.02: +4.00 x 24 = +96.00. Net -24 + 96 = +72."""
    rows = q1_rows(16, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 100.1, 101.4), 11: (101.4, 102.0, 100.8, 101.9),
                        12: (101.9, 104.5, 101.0, 104.3)})
    st, res, _ = run(q1(runner="R2"), [mkunit(rows)], close_end=True)
    t = res.tickets.sort_values("exit_time").reset_index(drop=True)
    assert list(t["exit_reason"]) == ["sl", "tp"]
    assert t.loc[1, "exit_price"] == pytest.approx(104.02) and t.loc[1, "net_pnl"] == pytest.approx(96.0)
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(72.0)


def test_q1_runner_r2_stop_at_entry_exits_flat_when_price_comes_back():
    """R2: bar 11 trades back to the entry 100.02: the stop at the entry price is hit (fills at 100.02 bid-side stop level):
    result of the runner: (100.02 - 100.02) = 0.00."""
    rows = q1_rows(16, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 100.1, 101.4), 11: (101.4, 101.5, 99.9, 100.0)})
    st, res, _ = run(q1(runner="R2"), [mkunit(rows)], close_end=True)
    t = res.tickets.sort_values("exit_time").reset_index(drop=True)
    assert t.loc[1, "exit_reason"] == "sl" and t.loc[1, "net_pnl"] == pytest.approx(0.0)


def test_q1_both_legs_stopped_loses_both():
    """Bar 10 trades 98.5 to 101.5: long stopped at 99.00 (-1.02 x 24 = -24.48), short at 101.00 (-24.00); episode -48.48 = -1 R."""
    rows = q1_rows(16, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 98.5, 99.0)})
    st, res, _ = run(q1(), [mkunit(rows)], close_end=True)
    e = res.episodes.iloc[0]
    assert e["net_pnl"] == pytest.approx(-48.48) and e["risk_amount"] == pytest.approx(48.48) and e["n_tickets"] == 2
    assert set(res.tickets["exit_reason"]) == {"sl"}


def test_q1_no_stop_within_24_bars_closes_both_at_the_next_open():
    """The trigger bar is bar 1 of 24: at the close of bar 32 both legs are closed at the open of bar 33 (100.00): long sells at
    the bid 100.00 (-0.02 x 24 = -0.48), short buys at the ask 100.02 (-0.48)."""
    rows = q1_rows(40, {9: (100.0, 100.5, 99.6, 100.2)})
    st, res, _ = run(q1(), [mkunit(rows)], close_end=True)
    assert len(res.tickets) == 2 and set(res.tickets["exit_reason"]) == {"market"}
    assert (res.tickets["exit_time"] == MON + 33 * 3600).all()
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(-0.96)
    assert len(res.episodes) == 1


def test_q1_runner_closes_at_the_close_of_bar_64():
    """The long runner stays within its stop for ever: closed at the close of the 64th bar (bar 9 + 63 = bar 72): bid close."""
    rows = q1_rows(80, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 100.1, 101.4)})
    for k in range(11, 80):
        rows[k] = [101.4, 101.6, 101.2, 101.4]
    rows[72] = [101.4, 101.6, 101.2, 101.5]
    st, res, _ = run(q1(runner="R1"), [mkunit(rows)], close_end=True)
    t = res.tickets[res.tickets["direction"] == 1].iloc[0]
    assert t["exit_reason"] == "moc" and t["exit_price"] == pytest.approx(101.5) and t["exit_time"] == MON + 72 * 3600 + 3599


def test_q1_tc_trigger_needs_a_tight_range_and_waits_12_bars():
    """TC: range of the last 12 bars <= 1.5 A. All bars have range 1.0 (<= 1.5): the first trigger is bar 12 (decision at the close
    of bar 11); no new trigger while the episode is open, and none within 12 bars of the last trigger."""
    rows = [[100.0, 100.5, 99.5, 100.0]] * 60
    st, res, _ = run(q1("TC", d=1.0, runner="R1"), [mkunit(rows)], close_end=True)
    starts = sorted(set(res.tickets["entry_bar_time"]))
    assert starts[0] == MON + 12 * 3600
    # long stop = 99.00 vs low 99.5 and short stop 101.00 vs high 100.5: no stop; both closed at the next open after 24 bars (bar 36)
    assert set(res.tickets["exit_time"]) >= {MON + 36 * 3600}
    # the second trigger: first bar flat is 36; last trigger 12; 36 - 12 >= 13 -> next trigger is bar 37 (decision at close of 36)
    assert starts[1] == MON + 37 * 3600


def test_q1_spread_hour_failing_the_test_skips_the_trigger():
    rows = q1_rows(14, {9: (100.0, 100.5, 99.6, 100.2)})
    ok = np.ones(14, bool)
    ok[9] = False
    st, res, _ = run(q1(), [mkunit(rows, ok=ok)], close_end=True)
    assert len(res.tickets) == 0 and st.skips["spread_hour"] == 1


def test_q1_four_percent_rule_skips_and_counts_a_trigger():
    """Two instruments trigger at the same bar; with the total open risk capped at 4% by a smaller cap the second pair is skipped.
    Each pair carries about 0.5% of risk: with risk_total 0.6% the second pair would reach 1.0% -> skipped and counted."""
    rows = q1_rows(14, {9: (100.0, 100.5, 99.6, 100.2)})
    cfg = es.SimConfig(leverage=30.0, risk_total=0.006, close_open_at_end=True)
    st, res, _ = run(q1(), [mkunit(rows, name="AAA"), mkunit(rows, name="BBB")], cfg=cfg)
    assert res.tickets["symbol"].nunique() == 1 and st.skips["skip_total_cap"] == 1


# =================================================================================================== Q2
def q2(base="B1", step=None, frac=0.00125):
    return lambda ua: ST.Q2(ua, base, step, frac)


def q2_rows(extra, n_flat=20):
    """20 flat bars (high 100.5, low 99.5) followed by the given rows (open, high, low, close)."""
    return [[100.0, 100.5, 99.5, 100.0]] * n_flat + [list(r) for r in extra]


def test_q2_stop_entry_at_the_channel_high_stop_two_a_unit_risk_0125_percent():
    """B1: after 20 bars (high 100.5, low 99.5) a buy stop sits at 100.5 and a sell stop at 99.5. Bar 20 trades up to 100.8: the
    buy stop fills at 100.5 (ask). Stop 2 A = 1.0 (A = 0.5) below: 99.50. Risk 0.125% = 12.50 over 1.00 x 100 = 100 per lot ->
    0.125 -> 0.12 lots. The sell stop is cancelled."""
    rows = q2_rows([(100.0, 100.8, 100.0, 100.7)] + [(100.7, 100.9, 100.6, 100.8)] * 3)
    st, res, _ = run(q2("B1", None), [mkunit(rows, A=0.5)], close_end=True)
    t = res.tickets
    assert len(t) == 1
    r = t.iloc[0]
    assert r["direction"] == 1 and r["entry_price"] == pytest.approx(100.5) and r["lots"] == 0.12
    assert r["sl_initial"] == pytest.approx(99.5) and r["entry_bar_time"] == MON + 20 * 3600
    assert st.eps[("TST", MON + 20 * 3600)]["planned_risk"] == pytest.approx(0.12 * 1.0 * 100.0)


def test_q2_sell_stop_mirror_image():
    rows = q2_rows([(100.0, 100.0, 99.2, 99.3)] + [(99.3, 99.4, 99.1, 99.2)] * 3)
    st, res, _ = run(q2("B1", None), [mkunit(rows, A=0.5)], close_end=True)
    r = res.tickets.iloc[0]
    assert r["direction"] == -1 and r["entry_price"] == pytest.approx(99.5) and r["sl_initial"] == pytest.approx(100.5)


def test_q2_adds_at_g_a_from_the_last_fill_all_stops_move_four_units_at_most():
    """A = 0.5, g = 1 A. Base 100.50 (stop 99.50). Add 1 at 101.00 (bar 21), add 2 at 101.50 (bar 22), add 3 at 102.00 (bar 23); each
    unit 0.12 lots (0.125% / (1.0 x 100)), stop 2 A = 1.0 below its own fill. After the last add all stops are 101.00 (newest
    fill 102.00 - 1.0); there is no fifth unit (a fifth would be at 102.50). Bar 24 trades down to 100.9: all four stopped at
    101.00: (101.0 - 100.5) + 0 + (101.0 - 101.5) + (101.0 - 102.0) = -1.0 x 12 = -12.00 (spread is paid on entries at the ask,
    but the stop-entry prices are the ask prices here, so the fills are exactly at the prices above)."""
    rows = q2_rows([(100.0, 100.8, 100.0, 100.7), (100.7, 101.2, 100.6, 101.1), (101.1, 101.7, 101.0, 101.6),
                    (101.6, 102.2, 101.5, 102.1), (102.1, 102.7, 100.9, 101.1), (101.1, 101.2, 101.0, 101.1)])
    st, res, _ = run(q2("B1", 1.0), [mkunit(rows, A=0.5)], close_end=True)
    t = res.tickets.sort_values("entry_price").reset_index(drop=True)
    assert len(t) == 4
    assert list(t["entry_price"].round(6)) == [100.5, 101.0, 101.5, 102.0]
    assert list(t["lots"]) == [0.12] * 4
    assert list(t["sl_initial"].round(6)) == [99.5, 100.0, 100.5, 101.0]
    assert list(t["exit_price"].round(6)) == [101.0] * 4 and set(t["exit_reason"]) == {"sl"}
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(-12.0)
    assert st.eps[("TST", MON + 20 * 3600)]["adds"] == 3


def test_q2_add_distance_is_half_a_for_g_05():
    """g = 0.5 A: the first add is at 100.50 + 0.25 = 100.75."""
    rows = q2_rows([(100.0, 100.8, 100.0, 100.7), (100.7, 100.9, 100.6, 100.8)] + [(100.8, 100.9, 100.7, 100.8)] * 3)
    st, res, _ = run(q2("B1", 0.5), [mkunit(rows, A=0.5)], close_end=True)
    t = res.tickets.sort_values("entry_price").reset_index(drop=True)
    assert t.loc[1, "entry_price"] == pytest.approx(100.75)


def test_q2_channel_trail_exit_ten_bars_for_b1():
    """No adds, A = 1: base 100.5 (stop 98.5, 0.06 lots). Bars 21..32 rise 0.1 per bar with low = open - 0.1. The stop trails at the
    lowest low of the previous 10 bars: after bar 32 the window is bars 23..32 -> 100.7 (bar 23's low). Bar 33 opens 101.4 and trades
    to 100.6: stopped at 100.70: (100.70 - 100.50) x 0.06 x 100 = +1.20."""
    extra = [(100.0, 100.8, 100.0, 100.7)]
    for k in range(21, 33):
        b = 100.5 + 0.1 * (k - 20)
        extra.append((b, b + 0.3, b - 0.1, b + 0.2))
    extra.append((101.4, 101.4, 100.6, 100.7))
    extra += [(100.7, 100.8, 100.6, 100.7)] * 3
    st, res, _ = run(q2("B1", None), [mkunit(q2_rows(extra), A=1.0)], close_end=True)
    r = res.tickets.iloc[0]
    assert r["lots"] == 0.06 and r["exit_reason"] == "sl"
    assert r["exit_price"] == pytest.approx(100.7) and r["exit_time"] == MON + 33 * 3600
    assert r["net_pnl"] == pytest.approx(1.2)


def test_q2_no_add_comparison_sizes_0125_and_05_percent():
    rows = q2_rows([(100.0, 100.8, 100.0, 100.7)] + [(100.7, 100.9, 100.6, 100.8)] * 3)
    _, r1, _ = run(q2("B1", None, 0.00125), [mkunit(rows, A=1.0)], close_end=True)
    _, r5, _ = run(q2("B1", None, 0.005), [mkunit(rows, A=1.0)], close_end=True)
    assert r1.tickets.iloc[0]["lots"] == 0.06 and r5.tickets.iloc[0]["lots"] == 0.25      # 12.5 / 200 and 50 / 200


def test_q2_b2_uses_the_55_bar_channel():
    """B2: a high of 101.0 at bar 10 stays in the 55-bar window until bar 64: at the close of bar 59 the buy stop is 101.0 (the
    20-bar channel would be 100.5). Bar 60 trades to 101.1: filled at 101.0."""
    rows = [[100.0, 100.5 - 0.0005 * k, 99.5 + 0.0005 * k, 100.0] for k in range(60)]      # no bar touches a channel edge
    rows[10] = [100.0, 101.0, 99.5 + 0.005, 100.0]
    rows += [(100.0, 101.1, 100.0, 101.0)] + [(101.0, 101.2, 100.9, 101.1)] * 3
    st, res, _ = run(q2("B2", None), [mkunit(rows, A=0.5)], close_end=True)
    r = res.tickets.iloc[0]
    assert r["entry_price"] == pytest.approx(101.0) and r["entry_bar_time"] == MON + 60 * 3600


def test_q2_spread_hour_failing_the_test_blocks_the_stop_entry_in_that_bar():
    rows = q2_rows([(100.0, 100.8, 100.0, 100.7)] + [(100.7, 100.9, 100.6, 100.8)] * 3)
    ok = np.ones(len(rows), bool)
    ok[20] = False
    st, res, _ = run(q2("B1", None), [mkunit(rows, A=0.5, ok=ok)], close_end=True)
    assert len(res.tickets) == 0 or res.tickets["entry_bar_time"].min() > MON + 20 * 3600


def test_q2_b3_signal_entry_stop_floor_and_the_4a_cap():
    """S13-style signal at bar 30 (long, structural stop 99.00, A = 1) with the next open at 100.00 (ask 100.02): distance 1.02 -> stop
    99.00, 12.5 / 102 = 0.12 lots. A stop 0.12 from the fill is moved out to 0.5 A: stop 99.52. A stop 5 A away is skipped (cap 4 A
    measured from the bid open)."""
    base = [[100.0, 100.5, 99.5, 100.0]] * 40

    def go(stop):
        ua_hook = {}

        def mk(ua):
            ua["TST"]._m["s13"] = {30: (1, stop, 1.0)}
            return ST.Q2(ua, "B3", None, 0.00125)
        return run(mk, [mkunit(base, A=1.0)], close_end=True)
    st, res, _ = go(99.0)
    r = res.tickets.iloc[0]
    assert r["entry_price"] == pytest.approx(100.02) and r["sl_initial"] == pytest.approx(99.0) and r["lots"] == 0.12
    st, res, _ = go(99.9)
    r = res.tickets.iloc[0]
    assert r["sl_initial"] == pytest.approx(100.02 - 0.5) and r["lots"] == 0.25      # 12.5 / 50 = 0.25
    st, res, _ = go(95.0)
    assert len(res.tickets) == 0 and st.skips["skip_stop_beyond_4A"] == 1


# =================================================================================================== Q3
def q3(origin="O1", ladder="La", exit_="X1"):
    return lambda ua: ST.Q3(ua, origin, ladder, exit_)


def with_q3(strategy_fn, O=100.0, Ad=0.2, n=None):
    """Hand-set origin (O1) and daily ATR (constant) instead of the level code."""
    def mk(ua):
        for u in ua.values():
            u._m["q3"] = {k: np.full(u.n, O) for k in ("O1", "O2", "O3", "O4")} | {"Ad": np.full(u.n, Ad)}
        return strategy_fn(ua)
    return mk


LADDER_BARS = {6: (100.0, 100.0, 99.6, 99.65), 7: (99.65, 99.7, 99.4, 99.45), 8: (99.45, 99.5, 99.2, 99.25),
               9: (99.25, 99.3, 99.0, 99.1)}


def q3_rows(extra=None, n=16, p=100.0):
    r = flat_rows(n, p)
    for k, v in {**LADDER_BARS, **(extra or {})}.items():
        r[k] = list(v)
    return r


def test_q3_ladder_fills_once_per_rung_and_everything_closes_at_the_origin():
    """O = 100, Ad = 0.2, La: rungs 99.7, 99.5, 99.3, 99.1. Bars 6-9 fill them one by one at the limit price (ask low + 0.02 reaches
    it). X1 stop = 99.1 - 2 x 0.2 = 98.7 (fixed at the first fill). Units: 0.5% x 10,000 / (14 Ad x 100) = 50 / 280 = 0.1786 -> 0.17
    lots. Bar 10 trades down to 99.0 through all rungs again: no second fill of a rung. Bar 11 reaches 100.2: all four units close
    at 100.00: (0.3 + 0.5 + 0.7 + 0.9) x 0.17 x 100 = +40.80."""
    rows = q3_rows({10: (99.1, 99.8, 99.0, 99.7), 11: (99.7, 100.2, 99.7, 100.1)})
    st, res, _ = run(with_q3(q3()), [mkunit(rows)])
    t = res.tickets.sort_values("entry_time").reset_index(drop=True)
    assert len(t) == 4
    assert list(t["entry_price"].round(6)) == [99.7, 99.5, 99.3, 99.1] and list(t["lots"]) == [0.17] * 4
    assert list(t["entry_bar_time"]) == [MON + k * 3600 for k in (6, 7, 8, 9)]
    assert (t["exit_price"] == 100.0).all() and set(t["exit_reason"]) == {"tp"} and (t["exit_time"] == MON + 11 * 3600).all()
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(40.8)
    assert (t["sl_initial"].round(6) == 98.7).all()
    e = st.eps[("TST", MON + 6 * 3600)]
    assert e["planned_risk"] == pytest.approx(0.17 * 14 * 0.2 * 100)


def test_q3_x1_stop_fixed_at_the_first_fill_full_ladder_stopped_loses_half_a_percent():
    """Bar 10 trades down to 98.5: the stop at 98.7 (2 Ad beyond the last rung 99.1, fixed at the first fill) takes all four units at
    98.7 (the bar opens above it): (-1.0 - 0.8 - 0.6 - 0.4) x 0.17 x 100 = -47.60 = 0.476% of equity (0.5% rounded down by the volume
    step) = exactly -1 R."""
    rows = q3_rows({10: (99.1, 99.2, 98.5, 98.6)})
    st, res, _ = run(with_q3(q3()), [mkunit(rows)])
    e = res.episodes.iloc[0]
    assert set(res.tickets["exit_reason"]) == {"sl"} and (res.tickets["exit_price"] == 98.7).all()
    assert e["net_pnl"] == pytest.approx(-47.6)
    assert e["net_pnl"] / st.eps[("TST", MON + 6 * 3600)]["planned_risk"] == pytest.approx(-1.0)
    assert -e["net_pnl"] <= 0.005 * 10000 + 1e-9 and -e["net_pnl"] > 0.0045 * 10000


def test_q3_stop_stays_where_it_was_fixed_even_when_the_origin_moves():
    """The origin is raised to 101 after the first fill (rung prices follow it, the stop does not): the stop stays at 98.7."""
    rows = q3_rows({10: (99.1, 99.2, 98.5, 98.6)})

    def mk(ua):
        u = ua["TST"]
        O = np.full(u.n, 100.0)
        O[8:] = 101.0
        u._m["q3"] = {k: O for k in ("O1", "O2", "O3", "O4")} | {"Ad": np.full(u.n, 0.2)}
        return ST.Q3(ua, "O1", "La", "X1")
    st, res, _ = run(mk, [mkunit(rows)])
    assert (res.tickets["sl_initial"].round(6) == 98.7).all()


def test_q3_x0a_has_no_stop_and_x0b_units_are_five_times_larger():
    rows = q3_rows({10: (99.1, 99.2, 98.5, 98.6), **{k: (98.6, 98.7, 98.5, 98.6) for k in range(11, 16)}})
    st, res, _ = run(with_q3(q3(exit_="X0a")), [mkunit(rows)], close_end=True)
    assert res.tickets["sl_initial"].isna().all() and set(res.tickets["exit_reason"]) == {"end"} and (res.tickets["lots"] == 0.17).all()
    st, res, _ = run(with_q3(q3(exit_="X0b")), [mkunit(rows)], close_end=True)
    assert (res.tickets["lots"] == 0.85).all() and res.tickets["sl_initial"].isna().all()


def test_q3_x2_closes_everything_at_the_next_open_when_the_episode_is_240_bars_old():
    """First fill in bar 6 = bar 1; at the close of bar 245 the episode is 240 bars old: everything is closed at the open of bar 246
    (bid = open = 99.30), reason 'market'; nothing fills again while the closing is pending."""
    rows = q3_rows(n=260)
    for k in range(10, 260):
        rows[k] = [99.3, 99.45, 99.2, 99.3]
    st, res, _ = run(with_q3(q3(exit_="X2")), [mkunit(rows)], close_end=True)
    first = res.tickets[res.tickets["entry_bar_time"] < MON + 100 * 3600]
    assert len(first) == 4 and set(first["exit_reason"]) == {"market"}
    assert (first["exit_time"] == MON + 246 * 3600).all() and (first["exit_price"] == 99.3).all()
    assert (res.tickets[res.tickets["entry_bar_time"] > MON + 100 * 3600]["entry_bar_time"] >= MON + 246 * 3600).all()


def test_q3_short_side_mirror_image():
    """Mirror: sell limits at 100.3, 100.5, 100.7, 100.9; stop 101.3; units 0.17; origin touched by the ask low."""
    rows = flat_rows(16)
    rows[6] = [100.0, 100.4, 100.0, 100.35]
    rows[7] = [100.35, 100.6, 100.3, 100.55]
    rows[8] = [100.55, 100.8, 100.5, 100.75]
    rows[9] = [100.75, 101.0, 100.7, 100.95]
    rows[10] = [100.95, 100.97, 99.95, 100.0]         # ask low 99.97 <= 100.0
    st, res, _ = run(with_q3(q3()), [mkunit(rows)])
    t = res.tickets.sort_values("entry_time").reset_index(drop=True)
    assert list(t["entry_price"].round(6)) == [100.3, 100.5, 100.7, 100.9] and (t["direction"] == -1).all()
    assert (t["sl_initial"].round(6) == 101.3).all() and (t["exit_price"] == 100.0).all()
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(40.8)


def test_q3_only_one_side_per_episode_and_one_episode_per_instrument():
    rows = q3_rows({10: (99.1, 100.9, 99.0, 100.8)})            # a huge bar: reaches the origin and the opposite ladder
    st, res, _ = run(with_q3(q3()), [mkunit(rows)], close_end=True)
    first = res.tickets[res.tickets["entry_bar_time"] <= MON + 9 * 3600]
    assert (first["direction"] == 1).all() and (first["exit_time"] == MON + 10 * 3600).all()


def test_q3_cap_of_eight_open_episodes_skips_and_counts_the_ninth():
    stay = {k: (99.1, 99.2, 99.0, 99.1) for k in range(10, 16)}
    units = [mkunit(q3_rows(stay), name="S%d" % k) for k in range(9)]
    st, res, _ = run(with_q3(q3()), units, close_end=True)
    assert res.tickets["symbol"].nunique() == 8
    assert st.skip_runs == 1 and st.skip_events >= 1
    assert st.n_active == 8


def test_q3_financing_is_charged_on_every_night_held():
    """Swap: -10 points per lot per night on longs (ratio 1 Monday and Tuesday nights): one point = 0.01 x 100 per lot -> -10 x 0.01 x
    100 x ... = -10 per lot-night. Units filled on Monday bars 6-9 and closed on Wednesday: nights Mon->Tue and Tue->Wed = 2 nights
    x 4 units x 0.17 lots x 10 = 13.60 paid."""
    rows = q3_rows(n=70)
    for k in range(10, 70):
        rows[k] = [99.4, 99.5, 99.3, 99.4]
    rows[60] = [99.4, 100.2, 99.3, 100.1]                # Wednesday 12:00: the target (100.0) is reached
    kw = dict(swap_mode=1, swap_long=-10.0, swap_short=-10.0, swap_ratios=(0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0))
    st, res, _ = run(with_q3(q3()), [mkunit(rows)], spec_kw=kw)
    e = res.episodes.iloc[0]
    assert e["swap"] == pytest.approx(-13.6) and res.costs["swap_cost"] == pytest.approx(13.6)
    assert e["net_pnl"] == pytest.approx(40.8 - 13.6)


def test_q3_margin_stop_out_closes_positions_and_the_run_survives():
    """EURUSD-like: contract 100000, O = 1.0000, Ad = 0.0005 (La rungs 0.99925 ... 0.99775), X0b: 0.07 x 5 = 0.35 lots per unit, four
    units = 1.4 lots, margin 1.4 x 100000 / 30 = 4,667. The price then falls 0.01 per bar to 0.85: the stop-out level (equity / margin
    < 50%) is crossed and the worst positions are closed by the broker."""
    n = 80
    rows = [[1.0, 1.0, 1.0, 1.0]] * 5
    px = 1.0
    for k in range(5, n):
        o = px
        px = px - (0.0006 if k < 9 else 0.01)
        rows.append([o, o, px, px])
    kw = dict(contract_size=100000.0, point=1e-5)

    def mk(ua):
        for u in ua.values():
            u._m["q3"] = {k: np.full(u.n, 1.0) for k in ("O1", "O2", "O3", "O4")} | {"Ad": np.full(u.n, 0.0005)}
        return ST.Q3(ua, "O1", "La", "X0b")
    st, res, _ = run(mk, [mkunit(rows, sp=0.00005)], spec_kw=kw, close_end=True)
    assert res.counters["stop_outs"] >= 1 and (res.tickets["exit_reason"] == "stopout").any()
    assert (res.tickets["lots"] == 0.35).all()


# =================================================================================================== no look-ahead
def rw_frame(n, seed, p0=100.0, vol=0.004, t0=MON):
    rng = np.random.default_rng(seed)
    vm = vol * np.where((np.arange(n) // 60) % 2 == 0, 1.0, 0.12)            # alternating busy and quiet regimes (TC needs quiet bars)
    r = rng.normal(0.0, 1.0, n) * vm
    c = p0 * np.exp(np.cumsum(r))
    o = np.concatenate(([p0], c[:-1]))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    v = rng.integers(50, 500, n)
    return pd.DataFrame({"time": t0 + 3600 * np.arange(n, dtype=np.int64), "open": o, "high": h, "low": l, "close": c, "tick_volume": v})


def unit_from_frame(f, name="TST"):
    from sim.features import atr_wilder
    return SimpleNamespace(symbol=name, t=f["time"].to_numpy(np.int64), o=f["open"].to_numpy(), h=f["high"].to_numpy(),
                           l=f["low"].to_numpy(), c=f["close"].to_numpy(), sp=np.full(len(f), 0.01), ok=np.ones(len(f), bool),
                           A=atr_wilder(f), frame=f)


def twin_futures(n=3500, k=2400, seed=3):
    """Two series that are identical up to bar k-1 and differ (different random future, also a different price level) afterwards."""
    a = rw_frame(n, seed)
    b = a.copy()
    fut = rw_frame(n - k, seed + 100, p0=float(a["close"].iloc[k - 1]) * 1.03, vol=0.009, t0=int(a["time"].iloc[k]))
    b.iloc[k:] = fut.to_numpy()
    b = b.astype(a.dtypes.to_dict())
    return a, b, int(a["time"].iloc[k])


LOGGED = {"buy", "sell", "buy_stop", "sell_stop", "buy_limit", "sell_limit", "reprice", "cancel", "modify", "close"}


def _strip(x):
    if isinstance(x, float):
        return round(x, 9)
    if callable(x):
        return "callback"
    if hasattr(x, "kind") and hasattr(x, "oid"):
        return ("order", x.kind, x.d, x.sym.name)
    return x


class CtxProxy:
    """Forwards everything to the simulator's context and records the orders and changes a strategy sends at each bar close."""

    def __init__(self, ctx, log, i, owner):
        self._c, self._log, self._i, self._owner = ctx, log, i, owner

    def __getattr__(self, name):
        f = getattr(self._c, name)
        if name in LOGGED:
            def g(*a, **k):
                if self._owner.in_bar:               # calls made from an order callback at a fill are not decisions of a bar close
                    self._log.append((self._i, name, tuple(_strip(x) for x in a), tuple(sorted((kk, _strip(v)) for kk, v in k.items()))))
                return f(*a, **k)
            return g
        return f


class Logged:
    def __init__(self, inner, log):
        self.inner, self.log, self.in_bar = inner, log, False

    def on_bar(self, ctx, sym, i):
        self.in_bar = True
        try:
            self.inner.on_bar(CtxProxy(ctx, self.log, i, self), sym, i)
        finally:
            self.in_bar = False


def logged_run(fn, frame):
    log = []
    res = run(lambda ua: Logged(fn(ua), log), [unit_from_frame(frame)])[1]
    return log, res


CASES = [("Q1-TA-R1", q1("TA", 1.0, "R1")), ("Q1-TB-R2", q1("TB", 0.5, "R2")), ("Q1-TC-R1", q1("TC", 1.0, "R1")),
         ("Q2-B1-add", q2("B1", 0.5)), ("Q2-B2-noadd", q2("B2", None, 0.005)), ("Q2-B3-add", q2("B3", 1.0)),
         ("Q3-O1-X1", q3("O1", "La", "X1")), ("Q3-O2-X2", q3("O2", "Lb", "X2")), ("Q3-O3-X0a", q3("O3", "La", "X0a")),
         ("Q3-O4-X1", q3("O4", "Lb", "X1")),
         ("Q3-O1-X1c", q3("O1", "La", "X1c")), ("Q3-O2-X2c", q3("O2", "Lb", "X2c")),
         ("Q5-B4-be1-safe", lambda ua: ST.Q5(ua, "B4", 1, "safe")), ("Q5-B4-be0-equal", lambda ua: ST.Q5(ua, "B4", 0, "equal")),
         ("Q5-B1-be1-equal", lambda ua: ST.Q5(ua, "B1", 1, "equal")), ("Q5-B4-be0-none", lambda ua: ST.Q5(ua, "B4", 0, "none")),
         ("Q7-B4-z1-L4", lambda ua: ST.Q7(ua, "B4", 1.0, 4)), ("Q7-B4-z2-L3", lambda ua: ST.Q7(ua, "B4", 2.0, 3))]


@pytest.mark.parametrize("name,fn", CASES)
def test_no_look_ahead_the_past_does_not_depend_on_the_future(name, fn):
    """Two bar series equal up to bar k-1 and different afterwards (different noise and price level). (1) Every order, re-pricing,
    stop move and close the strategy sends at the close of any bar <= k-1 is identical in both runs: a decision at the close of
    bar k-1 (for bar k) therefore uses nothing of bar k. (2) Every ticket that opened before bar k has the same entry (time, price,
    lots, stop), and every ticket that closed before bar k the same exit."""
    a, b, tk = twin_futures()
    k = int((a["time"] < tk).sum())
    la, ra = logged_run(fn, a)
    lb, rb = logged_run(fn, b)
    da = [x for x in la if x[0] <= k - 1]
    db = [x for x in lb if x[0] <= k - 1]
    assert len(da) > 20, name
    assert da == db
    ea = ra.tickets[ra.tickets["entry_time"] < tk].sort_values("entry_time", kind="stable").reset_index(drop=True)
    eb = rb.tickets[rb.tickets["entry_time"] < tk].sort_values("entry_time", kind="stable").reset_index(drop=True)
    assert len(ea) > 0, name
    cols = ["direction", "entry_time", "entry_price", "lots", "sl_initial"]
    pd.testing.assert_frame_equal(ea[cols], eb[cols])
    xa = ra.tickets[ra.tickets["exit_time"] < tk].sort_values(["exit_time", "entry_time", "entry_price"]).reset_index(drop=True)
    xb = rb.tickets[rb.tickets["exit_time"] < tk].sort_values(["exit_time", "entry_time", "entry_price"]).reset_index(drop=True)
    cols = ["entry_time", "exit_time", "exit_price", "exit_reason", "net_pnl"]
    pd.testing.assert_frame_equal(xa[cols], xb[cols])


# ---------------------------------------------------------------------------------------------- guarded arrays
class Cursor:
    i = -1


class GuardList(list):
    def __init__(self, data, cur, lead):
        super().__init__(data)
        self.cur, self.lead = cur, lead

    def __getitem__(self, k):
        if isinstance(k, (int, np.integer)) and k > self.cur.i + self.lead:
            raise IndexError("look-ahead: element %d read at the close of bar %d (allowed lead %d)" % (k, self.cur.i, self.lead))
        return super().__getitem__(k)


class GuardArray(np.ndarray):
    """ndarray whose integer indexing refuses elements beyond the decision bar (+ lead for values that are by construction known one
    bar early: levels at the previous close, the next bar's hour and spread-hour flag)."""

    def __new__(cls, a, cur, lead):
        o = np.asarray(a).view(cls)
        o.cur, o.lead = cur, lead
        return o

    def __array_finalize__(self, obj):
        self.cur, self.lead = getattr(obj, "cur", None), getattr(obj, "lead", 0)

    def __getitem__(self, k):
        if isinstance(k, (int, np.integer)) and self.cur is not None and k > self.cur.i + self.lead:
            raise IndexError("look-ahead: element %d read at the close of bar %d (allowed lead %d)" % (k, self.cur.i, self.lead))
        return super().__getitem__(k)

    def tolist(self):
        return GuardList(np.asarray(self).tolist(), self.cur, self.lead)


class GuardDict(dict):
    def __init__(self, d, cur):
        super().__init__(d)
        self.cur = cur

    def get(self, k, default=None):
        if k > self.cur.i:
            raise IndexError("look-ahead: signal of bar %d read at the close of bar %d" % (k, self.cur.i))
        return super().get(k, default)


class GuardedUA(AR.UA):
    def __init__(self, unit, tf, cur):
        super().__init__(unit, tf)
        self.cur = cur
        g = lambda a, lead=0: GuardArray(a, cur, lead)       # noqa: E731
        self.A, self.c, self.h, self.l, self.o = g(self.A), g(self.c), g(self.h), g(self.l), g(self.o)
        self.ok = g(self.ok, 1)
        self.sp = g(self.sp, 1)

    def hour(self):
        return GuardArray(super().hour(), self.cur, 1)

    def tc(self):
        return GuardArray(super().tc(), self.cur, 0)

    def hh(self, n):
        return GuardArray(super().hh(n), self.cur, 0)

    def ll(self, n):
        return GuardArray(super().ll(n), self.cur, 0)

    def s13(self):
        return GuardDict(super().s13(), self.cur)

    def q3(self):
        return {k: GuardArray(v, self.cur, 1) for k, v in super().q3().items()}

    def q5(self):
        return {k: GuardArray(v, self.cur, 0) for k, v in super().q5().items()}


class CursorSetter:
    def __init__(self, inner, cur):
        self.inner, self.cur = inner, cur

    def on_bar(self, ctx, sym, i):
        self.cur.i = i
        self.inner.on_bar(ctx, sym, i)


def guarded_run(fn, frame):
    cur = Cursor()
    unit = unit_from_frame(frame)
    ua = {unit.symbol: GuardedUA(unit, "H1", cur)}
    strat = CursorSetter(fn(ua), cur)
    inst = {unit.symbol: es.Instrument(mkspec(name=unit.symbol), es.BarSeries(unit.t, unit.o, unit.h, unit.l, unit.c, spread=unit.sp))}
    return es.simulate(strat, inst, config=es.SimConfig(leverage=30.0, close_open_at_end=True))


@pytest.mark.parametrize("name,fn", CASES)
def test_no_look_ahead_every_array_read_is_within_the_decision_bar(name, fn):
    """Every array the strategies read (ATR, channels, TC flag, S13 signals, levels, spread-hour flag, hours) refuses an element beyond
    the bar of the decision (levels, the next bar's hour and spread-hour flag may be read one bar ahead: they are known at the
    previous close by construction). Order callbacks at a fill in bar j run with the cursor at bar j-1, so they may read only what
    was known at the close of j-1 (plus the level values and spread of bar j)."""
    res = guarded_run(fn, rw_frame(4000, 11))
    assert len(res.tickets) > 0, name


# =================================================================================================== definitions, account view, registry
def test_definition_counts_and_unique_ids():
    from research.p3_structures import defs
    got = {p: defs.definitions(p) for p in ("Q1", "Q2", "Q3", "Q3c", "Q5", "Q7")}
    assert {p: len(v) for p, v in got.items()} == {"Q1": 12, "Q2": 12, "Q3": 32, "Q3c": 16, "Q5": 18, "Q7": 12}
    ids = [d["id"] for v in got.values() for d in v]
    assert len(set(ids)) == len(ids) == 102
    assert defs.PARTS == {"Q1": ("H1",), "Q2": ("H1", "H4", "D1"), "Q3": ("H1",), "Q3c": ("H1",), "Q5": ("H1", "H4", "D1"), "Q7": ("H1",)}
    assert sorted({d["id"] for d in got["Q2"] if d["key"] == "B1"}) == ["Q2-B1-g0.5", "Q2-B1-g1", "Q2-B1-noadd0.125", "Q2-B1-noadd0.5"]


def _acct(vals, dates):
    r = SimpleNamespace(balance=float(vals[-1]), counters={"stop_outs": 2}, costs={"swap_cost": 3.0, "spread": 4.0, "commission": 5.0},
                        episodes=[], equity=pd.Series(vals, index=pd.to_datetime(dates), dtype=float))
    from research.p3_structures import evaluate as EV
    return EV.account_view(r)


def test_account_view_drawdown_and_longest_time_under_water():
    """Start 10,000. Equity 10100 (peak, 1 Jan), 10050, 9900 (lowest), 10100 (6 Jan: back at the peak), 10200. Max drawdown
    = (10100 - 9900) / 10100 = 1.980%; the longest stretch under water runs from the peak of 1 Jan to its recovery on 6 Jan = 5 days."""
    d = ["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"]
    a = _acct([10100, 10050, 9900, 10100, 10200], d)
    assert a["max_dd_pct"] == pytest.approx(100 * 200 / 10100) and a["longest_underwater_days"] == 5
    assert a["net_usd"] == pytest.approx(200.0) and a["stop_outs"] == 2 and a["financing_paid_usd"] == 3.0
    b = _acct([10100, 10050, 9900, 9950, 9960], d)             # never recovers: counted to the last day, 6 Jan..7 Jan = 6 days
    assert b["longest_underwater_days"] == 6
    c = _acct([10100, 10200, 10300, 10400, 10500], d)
    assert c["max_dd_pct"] == 0.0 and c["longest_underwater_days"] == 0
    e = _acct([9900, 9800, 9700, 9600, 9500], d)               # under water from the start balance (dated the day before the first snapshot, 31 Dec)
    assert e["max_dd_pct"] == pytest.approx(5.0) and e["longest_underwater_days"] == 7


def test_bump_counts_every_declined_bar_and_runs_of_consecutive_bars():
    b = ST.Base({})
    for j in (5, 6, 7, 20, 21, 40):
        b.bump("skip_min_volume", "X", j)
    b.bump("skip_min_volume", "Y", 6)
    assert b.skips["skip_min_volume"] == 7 and b.skips["skip_min_volume_runs"] == 4


def test_summary_row_is_appended_in_one_write_after_a_newline_check(tmp_path):
    from research.p3_structures import run_stage3g as R
    p = tmp_path / "registry.csv"
    p.write_text(",".join(R.REG_COLS) + "\nA,1" , encoding="utf-8")                  # no trailing newline
    row = {c: "" for c in R.REG_COLS} | {"variant_id": "STRUCTURES-S3G:P3-9999", "run_id": "P3-9999", "n_trades": 56}
    R.append_summary_row(p, row)
    lines = p.read_text().splitlines()
    assert lines[1] == "A,1" and lines[2].startswith("STRUCTURES-S3G:P3-9999,P3-9999,") and len(lines) == 3
    assert len(lines[2].split(",")) == len(R.REG_COLS)


def test_episode_table_q1_both_legs_stopped_is_minus_one_r_and_flagged():
    """Same scenario as the both-legs-stopped test: net -48.48, planned risk 0.24 x (2 x 1 + 0.02) x 100 = 48.48 -> R = -1;
    both legs ended by their stops (and at a loss), side 0 (two-sided), part A when the boundary is later than the entry."""
    from research.p3_structures import evaluate as EV
    rows = q1_rows(16, {9: (100.0, 100.5, 99.6, 100.2), 10: (100.2, 101.5, 98.5, 99.0)})
    st, res, _ = run(q1(), [mkunit(rows)], close_end=True)
    ept, missing = EV.episode_table(st, res, boundary=MON + 10 ** 6)
    assert missing == 0 and len(ept) == 1
    e = ept.iloc[0]
    assert e["r"] == pytest.approx(-1.0) and e["planned"] == pytest.approx(48.48) and e["side"] == 0
    assert bool(e["both_stopped"]) and bool(e["both_loss"]) and bool(e["worst_exit"]) and not bool(e["data_end"]) and e["part"] == "A"
    ept2, _ = EV.episode_table(st, res, boundary=MON)
    assert ept2.iloc[0]["part"] == "B"


def test_account_size_rule_selects_definitions_with_at_least_90_percent_first_fills_declined(tmp_path):
    """Share = declined runs / (declined runs + episodes). A: 9 / (9 + 1) = 0.9 -> selected; B: 8 / (8 + 2) = 0.8 -> not; C: no first fill at all -> not."""
    from research.p3_structures import run_stage3g as R
    pd.DataFrame({"variant_id": ["A-H1:c", "B-H1:c", "C-H1:c"], "tf": "H1", "cell": "c", "n_episodes": [1, 2, 0]}).to_csv(tmp_path / "s3g_Q3_account.csv", index=False)
    pd.DataFrame({"variant_id": ["A-H1:c", "B-H1:c", "A-H1:c"], "cell": "c", "tf": "H1", "reason": ["skip_min_volume_runs", "skip_min_volume_runs", "skip_min_volume"],
                  "count": [9, 8, 500]}).to_csv(tmp_path / "s3g_Q3_skips_by_reason.csv", index=False)
    s = R.select_100k("Q3", tmp_path).set_index("variant_id")
    assert list(s["selected"]) == [True, False, False] and s.loc["A-H1:c", "definition"] == "A"


# =================================================================================================== Q3 corrected ladder stop (s3l)
def test_q3_x1c_freezes_the_ladder_at_the_first_fill_and_a_stopped_episode_loses_at_most_one_r():
    """O = 100, Ad = 0.2, La: rungs 99.7, 99.5, 99.3, 99.1; stop 2 Ad beyond the last rung = 98.7 (fixed at the first fill). After the
    first fill (bar 6) the origin and Ad change every bar (O up to 103, Ad doubled): the standing rungs of X1c stay at 99.5 / 99.3 / 99.1
    (X1 would follow them and fill other prices). All four rungs fill at their frozen prices, the price then falls through the stop
    (no gap: the bar opens above 98.7), every ticket exits at 98.7 and the episode loses lots x 14 Ad x 100 = planned risk (1.000 R) plus costs
    (spread of the exit, none here as the exit is a bid stop)."""
    rows = q3_rows({10: (99.1, 99.15, 98.5, 98.6)})

    def mk(ua):
        u = ua["TST"]
        O = np.full(u.n, 100.0)
        O[7:] = 103.0
        Ad = np.full(u.n, 0.2)
        Ad[7:] = 0.4
        u._m["q3"] = {k: O for k in ("O1", "O2", "O3", "O4")} | {"Ad": Ad}
        return ST.Q3(ua, "O1", "La", "X1c")
    st, res, _ = run(mk, [mkunit(rows)], close_end=True)
    first = res.episodes.sort_values("entry_time").iloc[0]
    t = res.tickets[res.tickets["episode_id"] == first["episode_id"]].sort_values("entry_time")
    assert list(t["entry_price"].round(6)) == [99.7, 99.5, 99.3, 99.1]
    assert (t["sl_initial"].round(6) == 98.7).all() and (t["exit_price"].round(6) == 98.7).all() and set(t["exit_reason"]) == {"sl"}
    rec = st.eps[("TST", int(first["entry_time"]))]
    assert rec["planned_risk"] == pytest.approx(0.17 * 14 * 0.2 * 100)                      # 0.17 lot x 14 Ad x 100 = 47.6
    loss = -first["net_pnl"]
    assert loss <= rec["planned_risk"] + 1e-9 and loss >= 0.98 * rec["planned_risk"]       # 1 R: rungs fill at their limit prices, exits at the stop


def test_q3_x1c_no_stopped_episode_loses_more_than_one_r_on_a_gapless_random_series():
    """Synthetic random walk without gaps, origin and Ad moving every bar. Bound: a rung fills AT its limit price (no spread or slippage
    on the entry side of the test instrument: commission 0, swap mode 0), the stop fills AT the stop price when the bar opens above it
    (no gap), so the loss of an episode ended by the stop is at most lots x (sum over filled rungs of (rung - stop)) x 100 <= planned
    risk; on a real instrument the bound is planned risk + commission + financing + gap slippage."""
    n = 0
    for seed in range(21, 41):
        st, res, ua = run(lambda ua: ST.Q3(ua, "O1", "La", "X1c"), [unit_from_frame(rw_frame(4000, seed))], close_end=True)
        tk = res.tickets
        for e in res.episodes.itertuples(index=False):
            rec = st.eps.get(("TST", int(e.entry_time)))
            t = tk[tk["episode_id"] == e.episode_id]
            if rec is None or not (t["exit_reason"] == "sl").any():
                continue
            n += 1
            assert -e.net_pnl <= rec["planned_risk"] * (1 + 1e-9) + 1e-6, (seed, e, rec)
    assert n >= 5, n          # the bound is checked on real stopped episodes, not vacuously


def test_account_size_variant_of_a_rerun_keeps_the_definition_ids_without_the_rerun_suffix(tmp_path):
    """P3-0060 (the 100,000 USD step of the Q2 rerun) stripped the rerun suffix twice and ran 0 of the 10 selected definitions. The
    ids handed to the worker must be the plain definition ids ('Q2-B1-g0.5'): the worker adds '-r1-100k' itself."""
    from research.p3_structures import run_stage3g as R
    pd.DataFrame({"variant_id": ["Q2-B1-g0.5-r1-D1:c", "Q2-B2-g1-r1-D1:c"], "tf": "D1", "cell": "c", "n_episodes": [1, 5]}).to_csv(tmp_path / "s3g_Q2r_account.csv", index=False)
    pd.DataFrame({"variant_id": ["Q2-B1-g0.5-r1-D1:c", "Q2-B2-g1-r1-D1:c"], "cell": "c", "tf": "D1", "reason": "skip_min_volume_runs",
                  "count": [20, 1]}).to_csv(tmp_path / "s3g_Q2r_skips_by_reason.csv", index=False)
    sel = R.select_100k("Q2r", tmp_path, "-r1")
    assert list(sel["definition"]) == ["Q2-B1-g0.5", "Q2-B2-g1"] and list(sel["selected"]) == [True, False]
    assert R.only_from_selection(sel) == {("D1", "c"): {"Q2-B1-g0.5"}}
    from research.p3_structures import defs
    assert "Q2-B1-g0.5" in {d["id"] for d in defs.definitions("Q2")}
