"""Tests for sim/event_sim.py. Every scenario is hand-computed in the comments (EURUSD-like instrument:
contract 100000, point 1e-5, 1 lot = 100000 EUR, profit in USD, commission 3.50 USD per lot per side).
Fixtures are synthetic; the real-data tests (marker ``realdata``) replicate the Strategy Tester bench."""
import time as _time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sim import costs, event_sim as es, features, metrics, outcomes, specs

T0 = 1483315200            # Monday 2017-01-02 00:00 (raw server time)
H = 3600
SP = 0.0002                # explicit spread used in most scenarios (20 points)
COMM = specs.Commission("per_lot_side", 3.5, True, "published")
EXPORT_SMALL = Path("/home/user/robertino-mt5-data/mt5bot_export/small")
BENCH = Path("/home/user/robertino-mt5-data/mt5bot_bench/EURUSD_H1")


def mkspec(name="TST", sessions=False, **kw):
    base = dict(name=name, contract_size=100000.0, point=1e-5, digits=5, tick_size=1e-5, volume_min=0.01,
                volume_step=0.01, volume_max=100.0, currency_base="EUR", currency_profit="USD",
                currency_margin="EUR", calc_mode=5, swap_mode=1, swap_long=-7.08, swap_short=1.42,
                swap_ratios=(0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0), margin_rate_initial_buy=0.0334,
                margin_rate_initial_sell=0.0334, commission=COMM)
    if sessions:
        base["trade_sessions"] = ((),) + ((((60, 86340),),) * 4) + (((60, 86100),), ())
        base["sessions_known"] = True
        base["trade_sessions"] = ((), ((60, 86340),), ((60, 86340),), ((60, 86340),), ((60, 86340),),
                                  ((60, 86100),), ())
    base.update(kw)
    return specs.SymbolSpec(**base)


def flat_rows(n, p=1.1):
    return [[p, p, p, p] for _ in range(n)]


def mkbars(rows, spread=SP, start=T0, step=H, **kw):
    a = np.asarray(rows, dtype=float)
    n = len(a)
    sp = None if spread is None else np.full(n, spread)
    return es.BarSeries(start + step * np.arange(n), a[:, 0], a[:, 1], a[:, 2], a[:, 3], spread=sp, **kw)


class Script:
    """Strategy: {bar index: fn(ctx)} called at the close of that clock bar."""

    def __init__(self, actions):
        self.actions = actions

    def on_bar(self, ctx, symbol, i):
        f = self.actions.get(i)
        if f is not None:
            f(ctx)


def run(actions, rows, spread=SP, spec=None, cfg=None, conversions=None, **inst_kw):
    spec = spec or mkspec()
    inst = es.Instrument(spec, mkbars(rows, spread), **inst_kw)
    return es.simulate(Script(actions), {spec.name: inst}, conversions=conversions, config=cfg)


def buy(lots=1.0, **kw):
    return lambda ctx: ctx.buy("TST", lots, **kw)


def sell(lots=1.0, **kw):
    return lambda ctx: ctx.sell("TST", lots, **kw)


def close_all(ctx):
    for p in ctx.positions("TST"):
        ctx.close(p.ticket)


def two_bar_rows(open1, open2):
    rows = flat_rows(4)
    rows[1] = [open1] * 4
    rows[2] = [open2] * 4
    return rows


# ------------------------------------------------------------------------------------------- fills
def test_market_buy_fills_at_ask_next_open_both_sides_commission():
    # buy at close of bar 0 -> bar 1 open 1.1000 + spread 0.0002 = 1.1002; close at close of bar 1 ->
    # bar 2 open bid 1.1050.  Profit (1.1050 - 1.1002) x 100000 = 480; commission 3.5 + 3.5 = 7 -> 473.
    res = run({0: buy(), 1: close_all}, two_bar_rows(1.1000, 1.1050))
    t = res.tickets.iloc[0]
    assert t.entry_price == pytest.approx(1.1002) and t.exit_price == pytest.approx(1.1050)
    assert t.entry_time == T0 + H and t.exit_time == T0 + 2 * H
    assert t.gross_pnl == pytest.approx(480.0)
    assert t.commission == pytest.approx(7.0)
    assert t.net_pnl == pytest.approx(473.0) and t.exit_reason == "market"
    assert res.balance == pytest.approx(10000 + 473.0)
    # costs: spread paid on the buy = 0.0002 x 100000 = 20; commission 7; no swap, no slippage
    assert res.costs["spread"] == pytest.approx(20.0) and res.costs["commission"] == pytest.approx(7.0)
    assert res.costs["swap_cost"] == 0.0 and res.costs["slippage"] == 0.0
    assert res.meta["commission_established"] is True


def test_market_sell_fills_at_bid_and_closes_at_ask():
    # sell at bar 1 open bid 1.1000; close at bar 2 open: ask = 1.0950 + 0.0002 = 1.0952.
    # Profit (1.1000 - 1.0952) x 100000 = 480; net 473.
    res = run({0: sell(), 1: close_all}, two_bar_rows(1.1000, 1.0950))
    t = res.tickets.iloc[0]
    assert t.direction == -1 and t.entry_price == pytest.approx(1.1000) and t.exit_price == pytest.approx(1.0952)
    assert t.gross_pnl == pytest.approx(480.0) and t.net_pnl == pytest.approx(473.0)
    assert res.costs["spread"] == pytest.approx(20.0)           # the spread is paid on the exit (buy to cover)


def test_unknown_commission_flag_travels_with_the_result():
    sp = mkspec(commission=specs.Commission("unknown", 0.0, False))
    res = run({0: buy(), 1: close_all}, two_bar_rows(1.1000, 1.1050), spec=sp)
    assert res.tickets.iloc[0].commission == 0.0
    assert res.meta["commission_established"] is False
    assert "TST" in res.meta["commission_notice"]


def test_percent_and_share_commission_in_account_currency():
    # share CFD: contract 1, 100 shares at 50 -> 0.10% of 5000 = 5.00 per side; per-share rule 0.02 x 100 = 2.00
    for comm, per_side in ((specs.Commission("pct_value_side", 0.10, True), 5.0),
                           (specs.Commission("per_share_side", 0.02, True), 2.0)):
        sp = mkspec(contract_size=1.0, point=0.01, volume_min=1.0, volume_step=1.0, volume_max=10000.0,
                    commission=comm, swap_mode=0, calc_mode=2, margin_rate_initial_buy=0.2,
                    margin_rate_initial_sell=0.2, currency_base="", currency_margin="USD")
        res = run({0: buy(100.0), 1: close_all}, [[50.0] * 4 for _ in range(4)], spread=0.0, spec=sp)
        assert res.tickets.iloc[0].commission == pytest.approx(2 * per_side)


def test_session_closed_order_waits_then_fills_at_next_open_or_is_rejected():
    sp = mkspec(sessions=True)
    rows = flat_rows(30)
    for i in range(25, 30):
        rows[i] = [1.2000] * 4
    # order at the close of bar 23 (Mon 23:00) -> would fill at bar 24 = Tue 00:00 whose first tick is
    # 00:00:00, before the session opens at 00:01 -> it waits and fills at bar 25 (01:00) open 1.2000 + 0.0002.
    res = run({23: buy()}, rows, spec=sp)
    assert res.tickets.empty and len(res.open_positions) == 1
    assert res.open_positions.iloc[0].entry_price == pytest.approx(1.2002)
    assert res.open_positions.iloc[0].entry_time == T0 + 25 * H
    assert res.counters["waited_session"] == 1 and res.counters["rejected_session"] == 0
    # policy reject: no position, counted
    res = run({23: buy(session="reject")}, rows, spec=sp)
    assert len(res.open_positions) == 0 and res.counters["rejected_session"] == 1
    # first tick at 00:02 (inside the session): fills at bar 24's open at that tick time
    ftt = (T0 + np.arange(30) * H).astype(float)
    ftt[24] = T0 + 24 * H + 120
    rows2 = flat_rows(30)
    rows2[24] = [1.15] * 4
    inst = es.Instrument(sp, mkbars(rows2, first_tick_time=ftt))
    res = es.simulate(Script({23: buy()}), {"TST": inst})
    assert res.open_positions.iloc[0].entry_time == T0 + 24 * H + 120
    assert res.open_positions.iloc[0].entry_price == pytest.approx(1.1502)


def test_session_wait_resolves_on_path_bars():
    # clock H1 + path M5: the order waits for the first M5 bar inside the session (Tue 00:05).
    sp = mkspec(sessions=True)
    rows = flat_rows(30)
    clock = mkbars(rows)
    pt = T0 + 300 * np.arange(30 * 12)
    po = np.full(len(pt), 1.1)
    po[24 * 12 + 1] = 1.13         # M5 bar 00:05 on Tuesday
    path = es.BarSeries(pt, po, po, po, po, spread=np.full(len(pt), SP))
    res = es.simulate(Script({23: buy()}), {"TST": es.Instrument(sp, clock, path)})
    assert res.open_positions.iloc[0].entry_time == T0 + 24 * H + 300
    assert res.open_positions.iloc[0].entry_price == pytest.approx(1.1302)


# ------------------------------------------------------------------------------------------- stops, targets
def ohlc_rows(**bars):
    rows = flat_rows(6)
    rows[1] = [1.1000] * 4
    for k, v in bars.items():
        rows[int(k[1:])] = list(v)
    return rows


def test_long_stop_fills_at_stop_not_at_low():
    # entry bar 1 at 1.1002, stop 1.0950; bar 2 opens 1.0990 (above the stop), low 1.0940 -> fill at 1.0950.
    # loss (1.0950 - 1.1002) x 100000 = -520; net -527
    res = run({0: buy(sl=1.0950)}, ohlc_rows(b2=(1.0990, 1.1010, 1.0940, 1.0960)))
    t = res.tickets.iloc[0]
    assert t.exit_reason == "sl" and t.exit_price == pytest.approx(1.0950) and t.exit_time == T0 + 2 * H
    assert t.gross_pnl == pytest.approx(-520.0) and t.net_pnl == pytest.approx(-527.0)


def test_long_stop_gap_fills_at_open():
    # bar 2 opens at 1.0930, already below the stop 1.0950 -> fill at the open 1.0930: (1.0930-1.1002) x 1e5 = -720
    res = run({0: buy(sl=1.0950)}, ohlc_rows(b2=(1.0930, 1.0940, 1.0900, 1.0910)))
    assert res.tickets.iloc[0].exit_price == pytest.approx(1.0930)
    assert res.tickets.iloc[0].gross_pnl == pytest.approx(-720.0)


def test_short_stop_uses_ask_high_plus_spread():
    # short at bid 1.1000, stop 1.1050. Bar 2 high 1.1049 + spread 0.0002 = 1.1051 >= 1.1050 -> stopped at 1.1050:
    # (1.1000 - 1.1050) x 1e5 = -500
    res = run({0: sell(sl=1.1050)}, ohlc_rows(b2=(1.1020, 1.1049, 1.1010, 1.1030)))
    t = res.tickets.iloc[0]
    assert t.exit_reason == "sl" and t.exit_price == pytest.approx(1.1050) and t.gross_pnl == pytest.approx(-500.0)
    # high 1.1047 + 0.0002 = 1.1049 < 1.1050: not stopped
    res = run({0: sell(sl=1.1050)}, ohlc_rows(b2=(1.1020, 1.1047, 1.1010, 1.1030)))
    assert res.tickets.empty and len(res.open_positions) == 1
    # gap: opens 1.1060 -> ask 1.1062 beyond the stop -> fill at 1.1062: (1.1000 - 1.1062) x 1e5 = -620
    res = run({0: sell(sl=1.1050)}, ohlc_rows(b2=(1.1060, 1.1065, 1.1055, 1.1060)))
    assert res.tickets.iloc[0].exit_price == pytest.approx(1.1062) and res.tickets.iloc[0].gross_pnl == pytest.approx(-620.0)


def test_targets_fill_at_target_without_positive_slippage():
    # long tp 1.1100: bar 2 high 1.1120 -> fill at 1.1100 (not 1.1120): (1.1100-1.1002) x 1e5 = 980
    res = run({0: buy(tp=1.1100)}, ohlc_rows(b2=(1.1010, 1.1120, 1.1000, 1.1100)))
    t = res.tickets.iloc[0]
    assert t.exit_reason == "tp" and t.exit_price == pytest.approx(1.1100) and t.gross_pnl == pytest.approx(980.0)
    # gap above the target: opens 1.1150 -> still filled at the target price (favourable gaps not credited)
    res = run({0: buy(tp=1.1100)}, ohlc_rows(b2=(1.1150, 1.1160, 1.1140, 1.1150)))
    assert res.tickets.iloc[0].exit_price == pytest.approx(1.1100)
    # short tp 1.0900: low 1.0897 + 0.0002 = 1.0899 <= 1.0900 -> fill at 1.0900: (1.1000-1.0900) x 1e5 = 1000
    res = run({0: sell(tp=1.0900)}, ohlc_rows(b2=(1.0950, 1.0960, 1.0897, 1.0920)))
    assert res.tickets.iloc[0].exit_price == pytest.approx(1.0900) and res.tickets.iloc[0].gross_pnl == pytest.approx(1000.0)
    # low 1.0899 + 0.0002 = 1.0901 > 1.0900: not reached
    res = run({0: sell(tp=1.0900)}, ohlc_rows(b2=(1.0950, 1.0960, 1.0899, 1.0920)))
    assert res.tickets.empty


def test_stop_and_target_in_same_bar_stop_wins():
    res = run({0: buy(sl=1.0950, tp=1.1100)}, ohlc_rows(b2=(1.1010, 1.1120, 1.0940, 1.1000)))
    t = res.tickets.iloc[0]
    assert t.exit_reason == "sl" and t.exit_price == pytest.approx(1.0950)


def test_stop_checked_on_entry_bar_and_distance_stops():
    # sl_dist = 0.0050 from the actual fill 1.1002 -> stop 1.0952. Entry bar (bar 1) low 1.0940 -> stopped on the
    # entry bar at 1.0952: loss exactly 0.0050 x 100000 = -500 (= 1 R)
    res = run({0: buy(sl_dist=0.0050)}, ohlc_rows(b1=(1.1000, 1.1005, 1.0940, 1.0960)))
    t = res.tickets.iloc[0]
    assert t.exit_reason == "sl" and t.exit_time == T0 + H
    assert t.exit_price == pytest.approx(1.0952) and t.gross_pnl == pytest.approx(-500.0)
    # short: fill bid 1.1000, stop at fill + 0.0050 = 1.1050; tp_dist 0.01 -> 1.0900
    res = run({0: sell(sl_dist=0.0050, tp_dist=0.0100)}, ohlc_rows(b2=(1.1000, 1.1000, 1.0890, 1.0900)))
    t = res.tickets.iloc[0]
    assert t.sl_initial == pytest.approx(1.1050) and t.tp_initial == pytest.approx(1.0900)
    assert t.exit_reason == "tp"


def test_trailing_stop_change_applies_from_next_bar():
    # long at 1.1002 with stop 1.0900. After bar 1 the strategy raises the stop to 1.1000. Bar 1's low is 1.0995,
    # below 1.1000: it must NOT trigger in bar 1 (the change applies from bar 2). Bar 2 low 1.0990 <= 1.1000 and
    # it opens at 1.1020 -> fill at 1.1000: (1.1000-1.1002) x 1e5 = -20
    rows = ohlc_rows(b1=(1.1000, 1.1030, 1.0995, 1.1025), b2=(1.1020, 1.1030, 1.0990, 1.1000))
    res = run({0: buy(sl=1.0900), 1: lambda ctx: ctx.modify(ctx.positions("TST")[0].ticket, sl=1.1000)}, rows)
    t = res.tickets.iloc[0]
    assert t.exit_time == T0 + 2 * H and t.exit_price == pytest.approx(1.1000)
    assert t.gross_pnl == pytest.approx(-20.0) and t.sl_initial == pytest.approx(1.0900)


def test_partial_close_and_commission_split():
    # 2 lots at 1.1002 (entry commission 7.0). Close 1 lot at bar 2 open 1.1020 and the rest at bar 3 open 1.1040.
    # leg 1: (1.1020-1.1002) x 1e5 = 180, commission 3.5 (entry share) + 3.5 = 7 -> 173
    # leg 2: (1.1040-1.1002) x 1e5 = 380, commission 3.5 + 3.5 -> 373 ; episode 546
    rows = flat_rows(6)
    rows[1], rows[2], rows[3] = [1.1000] * 4, [1.1020] * 4, [1.1040] * 4
    res = run({0: buy(2.0), 1: lambda ctx: ctx.close(ctx.positions("TST")[0].ticket, lots=1.0), 2: close_all}, rows)
    t = res.tickets
    assert len(t) == 2 and list(t.leg) == [1, 2] and t.ticket.nunique() == 1
    assert t.lots.tolist() == [1.0, 1.0]
    assert t.gross_pnl.tolist() == pytest.approx([180.0, 380.0])
    assert t.net_pnl.tolist() == pytest.approx([173.0, 373.0])
    assert len(res.episodes) == 1 and res.episodes.iloc[0].net_pnl == pytest.approx(546.0)
    assert res.episodes.iloc[0].n_tickets == 1


def test_pyramid_add_groups_into_one_episode():
    # first lot at bar 1 ask 1.1002; add one lot (same group) at bar 3 ask 1.1030 + 0.0002 = 1.1032; close both at
    # bar 5 open 1.1060. pnl 580 + 280 = 860, commission 4 x 3.5 = 14 -> episode 846
    rows = flat_rows(8)
    rows[1], rows[3], rows[5] = [1.1000] * 4, [1.1030] * 4, [1.1060] * 4
    grp = {}

    def first(ctx):
        grp["g"] = ctx.new_group()
        ctx.buy("TST", 1.0, group_id=grp["g"])
    res = run({0: first, 2: lambda ctx: ctx.buy("TST", 1.0, group_id=grp["g"]), 4: lambda ctx: ctx.close_group(grp["g"])},
              rows)
    assert len(res.tickets) == 2 and len(res.episodes) == 1
    e = res.episodes.iloc[0]
    assert e.n_tickets == 2 and e.max_lots == 2.0
    assert e.entry_time == T0 + H and e.exit_time == T0 + 5 * H
    assert e.net_pnl == pytest.approx(846.0)
    assert res.tickets.group_id.nunique() == 1
    assert res.tickets.entry_price.tolist() == pytest.approx([1.1002, 1.1032])
    # two separate groups -> two episodes
    res = run({0: buy(), 2: buy(), 4: close_all}, rows)
    assert len(res.episodes) == 2


def test_group_reused_after_flat_starts_a_new_episode():
    rows = flat_rows(8)
    res = run({0: lambda c: c.buy("TST", 1.0, group_id=7), 1: close_all,
               3: lambda c: c.buy("TST", 1.0, group_id=7), 4: close_all}, rows)
    assert res.episodes.episode_id.tolist() == ["G7", "G7.1"]


# ------------------------------------------------------------------------------------------- pending orders
@pytest.mark.parametrize("kind,direction,price,bar,expect", [
    # buy stop 1.1050: ask high 1.1060+0.0002 >= 1.1050 -> fill at the stop price 1.1050
    ("buy_stop", 1, 1.1050, (1.1000, 1.1060, 1.0990, 1.1040), 1.1050),
    # gap: opens at 1.1070 -> ask 1.1072 is worse than the stop -> fill at 1.1072
    ("buy_stop", 1, 1.1050, (1.1070, 1.1080, 1.1060, 1.1070), 1.1072),
    # buy limit 1.0950: ask low 1.0940+0.0002 = 1.0942 <= 1.0950 -> fill at the limit price
    ("buy_limit", 1, 1.0950, (1.1000, 1.1010, 1.0940, 1.0990), 1.0950),
    # sell stop 1.0950: bid low 1.0940 <= 1.0950 -> fill at 1.0950 ; gap open 1.0930 -> fill at the open
    ("sell_stop", -1, 1.0950, (1.1000, 1.1010, 1.0940, 1.0990), 1.0950),
    ("sell_stop", -1, 1.0950, (1.0930, 1.0940, 1.0920, 1.0930), 1.0930),
    # sell limit 1.1050: bid high 1.1060 >= 1.1050 -> fill at 1.1050
    ("sell_limit", -1, 1.1050, (1.1000, 1.1060, 1.0990, 1.1040), 1.1050)])
def test_pending_entry_fills(kind, direction, price, bar, expect):
    rows = flat_rows(6)
    rows[2] = list(bar)
    res = run({0: lambda ctx: getattr(ctx, kind)("TST", 1.0, price)}, rows)
    p = res.open_positions.iloc[0]
    assert p.entry_price == pytest.approx(expect) and p.direction == direction
    assert p.entry_time == T0 + 2 * H


def test_pending_entry_not_triggered_and_cancel():
    rows = flat_rows(6)
    res = run({0: lambda ctx: ctx.buy_stop("TST", 1.0, 1.2000)}, rows)
    assert res.open_positions.empty and res.counters["orders_filled"] == 0
    holder = {}

    def place(ctx):
        holder["o"] = ctx.buy_stop("TST", 1.0, 1.1050)
    rows[3] = [1.1000, 1.1060, 1.0990, 1.1040]
    res = run({0: place, 1: lambda ctx: ctx.cancel(holder["o"])}, rows)      # cancelled before bar 3
    assert res.open_positions.empty and res.counters["cancelled"] == 1


def test_pending_fill_then_stop_same_bar_is_conservative():
    # buy stop 1.1050 with stop-loss 1.1000; bar 2 range 1.0990..1.1060: after the fill at 1.1050 the stop is
    # assumed hit in the same bar (stop first): exit 1.1000 -> -0.0050 x 1e5 = -500. A take-profit would not be
    # credited in the fill bar.
    rows = flat_rows(6)
    rows[2] = [1.1000, 1.1060, 1.0990, 1.1040]
    res = run({0: lambda ctx: ctx.buy_stop("TST", 1.0, 1.1050, sl=1.1000, tp=1.1055)}, rows)
    t = res.tickets.iloc[0]
    assert t.exit_reason == "sl" and t.gross_pnl == pytest.approx(-500.0)
    res = run({0: lambda ctx: ctx.buy_stop("TST", 1.0, 1.1050, sl=1.0900, tp=1.1055)}, rows)
    assert res.tickets.empty and len(res.open_positions) == 1           # target not credited in the fill bar


# ------------------------------------------------------------------------------------------- intrabar path
def _path_for(rows_clock, pattern):
    """12 M5 bars per H1 bar: flat at the clock open unless pattern[(bar, k)] = (o, h, l, c)."""
    n = len(rows_clock)
    pt = T0 + 300 * np.arange(n * 12)
    arr = np.zeros((n * 12, 4))
    for i, r in enumerate(rows_clock):
        arr[i * 12:(i + 1) * 12] = r[0]
    for (b, k), v in pattern.items():
        arr[b * 12 + k] = v
    return es.BarSeries(pt, arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 3], spread=np.full(n * 12, SP))


def test_path_bars_resolve_target_before_stop_inside_one_clock_bar():
    # clock bar 2 touches both the target 1.1100 and the stop 1.0950. Without path bars the stop wins (PLAN
    # convention). With M5 path bars the target is reached in M5 bar 3, the stop later in M5 bar 8 -> target.
    rows = flat_rows(6)
    rows[2] = [1.1000, 1.1120, 1.0940, 1.1000]
    spec = mkspec()
    clock = mkbars(rows)
    pat_tp_first = {(2, 3): (1.1000, 1.1120, 1.1000, 1.1100), (2, 8): (1.1100, 1.1100, 1.0940, 1.0960)}
    pat_sl_first = {(2, 3): (1.1000, 1.1000, 1.0940, 1.0960), (2, 8): (1.0960, 1.1120, 1.0960, 1.1100)}
    act = {0: buy(sl=1.0950, tp=1.1100)}
    r0 = es.simulate(Script(act), {"TST": es.Instrument(spec, clock)})
    r1 = es.simulate(Script(act), {"TST": es.Instrument(spec, clock, _path_for(rows, pat_tp_first))})
    r2 = es.simulate(Script(act), {"TST": es.Instrument(spec, clock, _path_for(rows, pat_sl_first))})
    assert r0.tickets.iloc[0].exit_reason == "sl"
    assert r1.tickets.iloc[0].exit_reason == "tp" and r1.tickets.iloc[0].exit_time == T0 + 2 * H + 3 * 300
    assert r2.tickets.iloc[0].exit_reason == "sl" and r2.tickets.iloc[0].exit_time == T0 + 2 * H + 3 * 300


# ------------------------------------------------------------------------------------------- swap
def _hourly_flat(n_days=5):
    return flat_rows(24 * n_days)


def test_swap_per_midnight_with_weekday_ratio_and_triple_night():
    rows = _hourly_flat()
    # SHORT opened Mon 08:00 (bar 8), closed Tue 07:00 (bar 31): one midnight (Mon->Tue, Monday ratio 1):
    # +1.42 x 1 lot.
    res = run({7: sell(), 30: close_all}, rows, spread=0.0)
    assert res.tickets.iloc[0].swap == pytest.approx(1.42)
    assert res.tickets.iloc[0].net_pnl == pytest.approx(1.42 - 7.0)
    # LONG opened Tue 10:00 (bar 34), closed Thu 10:00 (bar 82): midnights Tue->Wed (ratio 1) and Wed->Thu
    # (ratio 3, triple) = 4 weighted nights x -7.08 = -28.32 ; the short pays/receives the other sign: 4 x 1.42
    res = run({33: buy(), 81: close_all}, rows, spread=0.0)
    assert res.tickets.iloc[0].swap == pytest.approx(-28.32)
    assert res.costs["swap_cost"] == pytest.approx(28.32)
    res = run({33: sell(), 81: close_all}, rows, spread=0.0)
    assert res.tickets.iloc[0].swap == pytest.approx(5.68)
    assert res.costs["swap_cost"] == pytest.approx(-5.68)          # a credit is a negative cost
    # 2 lots: swap scales with volume
    res = run({33: buy(2.0), 81: close_all}, rows, spread=0.0)
    assert res.tickets.iloc[0].swap == pytest.approx(-56.64)


def test_stress_swap_is_1_5_on_paying_side_only():
    rows = _hourly_flat()
    tab = costs.SpreadTable({"TST": np.full((7, 24), 0.0)}, {"TST": 0.0}, {"TST": 1e-5})
    cfg = es.SimConfig(stress=True)
    res = run({33: buy(), 81: close_all}, rows, spread=None, cfg=cfg, spread_table=tab)
    # 4 nights x -7.08 x 1.5 = -42.48 (plus 1 point slippage each way: min 1 point)
    assert res.tickets.iloc[0].swap == pytest.approx(-42.48)
    res = run({33: sell(), 81: close_all}, rows, spread=None, cfg=cfg, spread_table=tab)
    assert res.tickets.iloc[0].swap == pytest.approx(5.68)           # receiving side not scaled


# ------------------------------------------------------------------------------------------- conversion
def _usdjpy_spec():
    return mkspec(name="USDJPY", point=0.001, digits=3, tick_size=0.001, currency_base="USD",
                  currency_profit="JPY", currency_margin="USD", swap_mode=0)


def test_non_usd_quote_converted_with_rate_at_exit_time():
    rows = [[110.0] * 4 for _ in range(4)]
    rows[2] = [111.0] * 4
    sp = _usdjpy_spec()
    bars = mkbars(rows, spread=0.002)
    conv = {"JPY": es.ConversionSeries.from_bars(bars, "JPY", "USD", "JPY")}
    inst = es.Instrument(sp, bars)
    res = es.simulate(Script({0: lambda c: c.buy("USDJPY", 1.0), 1: lambda c: [c.close(p.ticket) for p in c.positions()]}),
                      {"USDJPY": inst}, conversions=conv)
    # buy at 110.000 + 0.002 = 110.002 ; close at bid 111.000 ; JPY profit (111.000 - 110.002) x 100000 = 99,800
    # rate at the exit bar (open 111.000): 1/111 USD per JPY -> 99800/111 = 899.0991 USD ; commission 7 USD
    t = res.tickets.iloc[0]
    assert t.gross_pnl == pytest.approx(99800 / 111.0)
    assert t.net_pnl == pytest.approx(99800 / 111.0 - 7.0)
    assert res.balance == pytest.approx(10000 + 99800 / 111.0 - 7.0)


def test_missing_conversion_raises_naming_the_currency():
    inst = es.Instrument(_usdjpy_spec(), mkbars([[110.0] * 4] * 4, spread=0.002))
    with pytest.raises(es.MissingConversionError, match="JPY"):
        es.simulate(Script({}), {"USDJPY": inst})
    # a series that starts after the first needed time
    late = es.ConversionSeries("JPY", [T0 + 10 * H], [1 / 110.0])
    with pytest.raises(es.MissingConversionError, match="JPY"):
        es.simulate(Script({0: lambda c: c.buy("USDJPY", 1.0), 1: lambda c: [c.close(p.ticket) for p in c.positions()]}),
                    {"USDJPY": inst}, conversions={"JPY": late})


# ------------------------------------------------------------------------------------------- sizing and risk
def test_risk_sizing_rounds_down_and_counts_skips():
    got = {}

    def probe(ctx):
        for d in (0.0050, 0.0070, 0.0065, 0.0500, 0.0600):
            got[d] = ctx.lots_for_risk("TST", d, 0.005)
    res = run({0: probe}, flat_rows(3))
    # equity 10000 x 0.5% = 50 USD. per lot: stop x 100000
    assert got[0.0050] == pytest.approx(0.10)        # 50/500 = 0.1
    assert got[0.0070] == pytest.approx(0.07)        # 50/700 = 0.0714 -> 0.07
    assert got[0.0065] == pytest.approx(0.07)        # 50/650 = 0.0769 -> rounded DOWN to 0.07 (not 0.08)
    assert got[0.0500] == pytest.approx(0.01)        # 50/5000 = 0.01 = the minimum
    assert got[0.0600] == 0.0                        # 50/6000 = 0.0083 < 0.01 -> no trade
    assert res.counters["skipped_min_volume"] == 1


def test_sizing_uses_current_equity():
    # after a +473 trade equity is 10473: 0.5% = 52.365 -> stop 0.005 -> 0.1047 -> 0.10 ; after 4000 more, 0.5% of
    # 14473 = 72.365 -> 0.1447 -> 0.14
    rows = two_bar_rows(1.1000, 1.1050)
    got = []
    res = run({0: buy(), 1: close_all, 3: lambda c: got.append(c.lots_for_risk("TST", 0.005, 0.005))}, rows)
    assert got == [pytest.approx(0.10)]
    assert res.balance == pytest.approx(10473.0)


def test_episode_risk_cap_and_adds_after_stop_moved_to_breakeven():
    out = {}
    rows = flat_rows(10)

    def first(ctx):
        g = ctx.new_group()
        out["g"] = g
        out["l1"] = ctx.lots_for_risk("TST", 0.005, 0.005, group_id=g)       # 0.10 lots = 0.5%
        ctx.buy("TST", out["l1"], sl_dist=0.005, group_id=g)
        out["l2_same_bar"] = ctx.lots_for_risk("TST", 0.005, 0.005, group_id=g)   # queued order counts

    def add_blocked(ctx):
        out["l3"] = ctx.lots_for_risk("TST", 0.005, 0.005, group_id=out["g"])

    def breakeven(ctx):
        p = ctx.positions("TST")[0]
        ctx.modify(p.ticket, sl=p.entry_price)

    def add_ok(ctx):
        out["l4"] = ctx.lots_for_risk("TST", 0.005, 0.005, group_id=out["g"])
    res = run({0: first, 2: add_blocked, 3: breakeven, 5: add_ok}, rows, spread=0.0)
    # first call: equity 10000 -> 0.10 lots. At bar 5 the stop sits at the entry price (open risk 0) so an add is
    # allowed; equity is then 10000 - 0.1 x 3.5 = 9999.65 -> 0.5% = 49.998 -> 0.0999 -> rounded DOWN to 0.09
    assert out["l1"] == pytest.approx(0.10)
    assert out["l2_same_bar"] == 0.0 and out["l3"] == 0.0
    assert out["l4"] == pytest.approx(0.09)
    assert res.counters["rejected_risk_cap"] == 2


def test_total_open_risk_cap_4_percent():
    res_lots = []

    def many(ctx):
        for _ in range(9):
            lots = ctx.lots_for_risk("TST", 0.005, 0.005)
            res_lots.append(lots)
            if lots:
                ctx.buy("TST", lots, sl_dist=0.005)
    res = run({0: many}, flat_rows(4), spread=0.0)
    # each trade risks 50 USD = 0.5%: eight fit in 4% (400 USD), the ninth is rejected
    assert res_lots[:8] == [pytest.approx(0.10)] * 8 and res_lots[8] == 0.0
    assert res.counters["rejected_risk_cap"] == 1 and res.counters["orders_filled"] == 8


# ------------------------------------------------------------------------------------------- margin
def test_margin_rejection():
    # margin = lots x 100000 x 0.0334 x price(EURUSD): 3 lots at 1.1002 = 3 x 3340 x 1.1002 = 11,023.7 > equity 10,000
    res = run({0: buy(3.0)}, flat_rows(4))
    assert res.counters["rejected_margin"] == 1 and res.open_positions.empty
    # 2 lots: 7,349 fits; adding 1 lot to the open 2 lots would need 11,024 > ~10,000 -> second order rejected
    res = run({0: buy(2.0), 2: buy(1.0)}, flat_rows(5))
    assert res.counters["rejected_margin"] == 1 and len(res.open_positions) == 1
    assert res.open_positions.iloc[0].lots == 2.0


def test_stop_out_closes_worst_position_at_next_bar_open():
    # 2 lots long at 1.1002 (margin 2 x 3340 x price). Bar 3 closes at 1.0600: equity = 10000 - 7 - 8040 = 1953,
    # margin used = 2 x 3340 x 1.0600 = 7080.8 -> level 27.6% < 50% -> stop-out; the position is closed at the
    # open of bar 4 (bid 1.0580): (1.0580-1.1002) x 200000 = -8440 ; balance 10000 - 7 - 7 - 8440 = 1546
    rows = flat_rows(8)
    rows[1] = [1.1000] * 4
    rows[2] = [1.1000] * 4
    rows[3] = [1.0900, 1.0900, 1.0590, 1.0600]
    rows[4] = [1.0580] * 4
    rows[5] = [1.0580] * 4
    res = run({0: buy(2.0)}, rows)
    assert res.counters["stop_outs"] == 1
    t = res.tickets.iloc[0]
    assert t.exit_reason == "stopout" and t.exit_time == T0 + 4 * H and t.exit_price == pytest.approx(1.0580)
    assert res.balance == pytest.approx(1546.0)


def test_stop_out_picks_the_worst_of_two_positions():
    # long #1 at 1.1002 (bar 1) and long #2 at 1.0900 + 0.0002 = 1.0902 (bar 2). Bar 3 closes at 1.0300:
    # floating -7020 (#1) and -6020 (#2) -> margin level far below 50% -> the worst (#1) is closed first, at the
    # open of bar 4 (bid 1.0290): reason "stopout"
    rows = flat_rows(9)
    rows[1] = [1.1000] * 4
    rows[2] = [1.0900] * 4
    rows[3] = [1.0600, 1.0900, 1.0300, 1.0300]
    rows[4:] = [[1.0290] * 4] * 5
    res = run({0: buy(1.0), 1: buy(1.0)}, rows)
    assert res.counters["rejected_margin"] == 0 and res.counters["stop_outs"] >= 1
    first = res.tickets.iloc[0]
    assert first.ticket == 1 and first.exit_reason == "stopout" and first.exit_time == T0 + 4 * H
    assert first.exit_price == pytest.approx(1.0290)


# ------------------------------------------------------------------------------------------- equity
def test_daily_equity_marks_open_position_and_charges_swap_at_midnight():
    rows = flat_rows(72)
    rows[23] = [1.1000, 1.1030, 1.1000, 1.1030]           # Monday's last bar closes at 1.1030
    rows[47] = [1.1030, 1.1030, 1.0990, 1.0990]
    rows[71] = [1.0990, 1.1000, 1.0990, 1.1000]
    res = run({5: buy()}, rows)       # filled bar 6 (Mon 06:00) at 1.1000 + 0.0002 = 1.1002, commission 3.5
    eq = res.equity
    assert list(eq.index) == list(pd.to_datetime(["2017-01-02", "2017-01-03", "2017-01-04"]))
    # Mon: 10000 - 3.5 + (1.1030 - 1.1002) x 1e5 = 10000 - 3.5 + 280 = 10276.5 (long marked at the bid)
    assert eq.iloc[0] == pytest.approx(10276.5)
    # Tue: swap of the Mon->Tue midnight (ratio 1 x -7.08) charged; the Tue->Wed midnight is not yet:
    # 10000 - 3.5 - 7.08 + (1.0990 - 1.1002) x 1e5 = 9869.42
    assert eq.iloc[1] == pytest.approx(9869.42)
    # Wed: two midnights (-14.16): 10000 - 3.5 - 14.16 + (1.1000 - 1.1002) x 1e5 = 9962.34
    assert eq.iloc[2] == pytest.approx(9962.34)
    assert res.balance == pytest.approx(10000 - 3.5)       # open position: only its entry commission is booked
    assert len(res.open_positions) == 1
    metrics.validate_equity(eq)


def test_daily_equity_short_is_marked_at_the_ask():
    rows = flat_rows(30)
    rows[23] = [1.1000, 1.1030, 1.1000, 1.1030]
    res = run({5: sell()}, rows)
    # short at bid 1.1000; Mon close 1.1030 -> ask 1.1032: 10000 - 3.5 + (1.1000 - 1.1032) x 1e5 = 9676.5
    assert res.equity.iloc[0] == pytest.approx(9676.5)


def test_close_open_at_end_option_and_schema_validation():
    rows = two_bar_rows(1.1000, 1.1050)
    res = run({0: buy()}, rows, cfg=es.SimConfig(close_open_at_end=True))
    assert res.open_positions.empty and len(res.tickets) == 1 and res.tickets.iloc[0].exit_reason == "end"
    metrics.validate_episodes(res.episodes)
    metrics.validate_equity(res.equity)
    assert list(res.tickets.columns)[:4] == ["ticket", "leg", "group_id", "episode_id"]
    assert {"episode_id", "symbol", "entry_time", "exit_time", "net_pnl", "direction", "risk_amount"} <= set(res.episodes.columns)


# ------------------------------------------------------------------------------------------- stress
def test_stress_mode_worsens_every_fill_by_half_the_median_spread():
    # table: median spread 10 points = 0.0001 at every hour; stress slip = max(0.5 x 10, 1) = 5 points = 0.00005
    tab = costs.SpreadTable({"TST": np.full((7, 24), 10.0)}, {"TST": 10.0}, {"TST": 1e-5})
    rows = two_bar_rows(1.1000, 1.1050)
    base = run({0: buy(), 1: close_all}, rows, spread=None, spread_table=tab)
    st = run({0: buy(), 1: close_all}, rows, spread=None, spread_table=tab, cfg=es.SimConfig(stress=True))
    # base: buy 1.1000 + 0.0001 = 1.1001, sell 1.1050 -> 490
    assert base.tickets.iloc[0].entry_price == pytest.approx(1.1001) and base.tickets.iloc[0].gross_pnl == pytest.approx(490.0)
    # stress: buy 1.1001 + 0.00005, sell 1.1050 - 0.00005 -> 480 ; slippage cost 2 x 5e-5 x 1e5 = 10
    t = st.tickets.iloc[0]
    assert t.entry_price == pytest.approx(1.10015) and t.exit_price == pytest.approx(1.10495)
    assert t.gross_pnl == pytest.approx(480.0) and st.costs["slippage"] == pytest.approx(10.0)
    # short side: sell at bid 1.1000 - 0.00005 ; cover at ask 1.0950 + 0.0001 + 0.00005
    st = run({0: sell(), 1: close_all}, two_bar_rows(1.1000, 1.0950), spread=None, spread_table=tab,
             cfg=es.SimConfig(stress=True))
    assert st.tickets.iloc[0].entry_price == pytest.approx(1.09995) and st.tickets.iloc[0].exit_price == pytest.approx(1.09515)
    # minimum 1 point: median 1 point -> 0.5 -> slip 1 point = 1e-5
    tab1 = costs.SpreadTable({"TST": np.full((7, 24), 1.0)}, {"TST": 1.0}, {"TST": 1e-5})
    st = run({0: buy(), 1: close_all}, rows, spread=None, spread_table=tab1, cfg=es.SimConfig(stress=True))
    assert st.tickets.iloc[0].entry_price == pytest.approx(1.1000 + 1e-5 + 1e-5)
    with pytest.raises(es.SimulationError, match="stress"):
        run({}, rows, cfg=es.SimConfig(stress=True))      # explicit spreads alone cannot give the slippage


# ------------------------------------------------------------------------------------------- look-ahead
class Probe:
    def __init__(self):
        self.log = []

    def on_bar(self, ctx, symbol, i):
        v = ctx.bars()
        assert len(v) == i + 1 and len(v.close) == i + 1 and v.close[-1] == v.at(-1)[4]
        errs = []
        for fn in (lambda: v.close[i + 1], lambda: v.high[i + 5], lambda: v.time[len(v.time)],
                   lambda: v.at(i + 1)):
            try:
                fn()
                errs.append(None)
            except IndexError as e:
                errs.append(type(e).__name__)
        with pytest.raises(ValueError):
            v.close[0] = 0.0                     # the view is read-only
        self.log.append(errs)


def test_strategy_cannot_read_the_future():
    p = Probe()
    es.simulate(p, {"TST": es.Instrument(mkspec(), mkbars(flat_rows(10)))})
    assert len(p.log) == 10
    assert all(e == ["IndexError", "IndexError", "IndexError", "LookAheadError"] for e in p.log)
    assert issubclass(es.LookAheadError, IndexError)


class MomentumRule:
    """Buys when the close is above the mean of the last 10 closes, closes when below. Records every decision."""

    def __init__(self):
        self.decisions = []

    def on_bar(self, ctx, symbol, i):
        if i < 10:
            return
        c = ctx.bars().close
        sig = c[-1] > c[-10:].mean()
        self.decisions.append((i, bool(sig), float(c[-1])))
        pos = ctx.positions(symbol)
        if sig and not pos:
            ctx.buy(symbol, 0.1, sl_dist=0.005)
        elif not sig and pos:
            ctx.close(pos[0].ticket)


def _walk(n=300, seed=3):
    rng = np.random.default_rng(seed)
    c = 1.1 + np.cumsum(rng.normal(0, 0.0012, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.0005, n))
    lo = np.minimum(o, c) - np.abs(rng.normal(0, 0.0005, n))
    return np.column_stack([o, h, lo, c])


def test_changing_future_bars_does_not_change_past_decisions_or_fills():
    rows = _walk()
    K = 150
    rows2 = rows.copy()
    rows2[K + 1:] = rows2[K + 1:] * 1.07 + 0.01        # rewrite the future
    s1, s2 = MomentumRule(), MomentumRule()
    r1 = es.simulate(s1, {"TST": es.Instrument(mkspec(), mkbars(rows))})
    r2 = es.simulate(s2, {"TST": es.Instrument(mkspec(), mkbars(rows2))})
    assert s1.decisions[:K - 10 + 1] == s2.decisions[:K - 10 + 1]
    tk = T0 + K * H
    a = r1.tickets[r1.tickets.exit_time <= tk].reset_index(drop=True)
    b = r2.tickets[r2.tickets.exit_time <= tk].reset_index(drop=True)
    assert len(a) > 3
    pd.testing.assert_frame_equal(a, b)
    a = r1.equity[r1.equity.index < pd.Timestamp(T0 + (K // 24) * 86400, unit="s")]
    b = r2.equity[r2.equity.index < pd.Timestamp(T0 + (K // 24) * 86400, unit="s")]
    pd.testing.assert_series_equal(a, b)


def test_next_bar_time_is_time_only_and_none_at_the_end():
    seen = []

    class S:
        def on_bar(self, ctx, symbol, i):
            seen.append(ctx.next_bar_time(symbol))
    es.simulate(S(), {"TST": es.Instrument(mkspec(), mkbars(flat_rows(4)))})
    assert seen == [T0 + H, T0 + 2 * H, T0 + 3 * H, None]


# ------------------------------------------------------------------------------------------- multi instrument
def test_two_instruments_merged_in_time_order_and_share_the_account():
    a = mkspec(name="AAA")
    b = mkspec(name="BBB")
    ba = mkbars(flat_rows(6), start=T0, step=H)
    bb = mkbars(flat_rows(6, 1.2), start=T0 + H // 2, step=H)       # half an hour later
    order = []

    class S:
        def on_bar(self, ctx, symbol, i):
            order.append((symbol, i, ctx.bars().time[-1]))
            if i == 0:
                ctx.buy(symbol, 1.0)
            if i == 2 and symbol == "AAA":
                assert len(ctx.positions()) == 2          # both symbols' positions live in one account
                assert ctx.bars("BBB").n == 2             # BBB's bar opening at T0+2.5h has not been processed yet
    res = es.simulate(S(), {"AAA": es.Instrument(a, ba), "BBB": es.Instrument(b, bb)})
    times = [t for _, _, t in order]
    assert times == sorted(times)
    assert res.counters["orders_filled"] == 2
    # BBB at T0+H/2 is processed after AAA at T0 and before AAA at T0+H
    assert [o[:2] for o in order[:4]] == [("AAA", 0), ("BBB", 0), ("AAA", 1), ("BBB", 1)]


# ------------------------------------------------------------------------------------------- cross-check outcomes.py
def _fixture(n=3200, seed=11):
    rng = np.random.default_rng(seed)
    c = 1.1 + np.cumsum(rng.normal(0, 0.0010, n))
    gap = np.where(rng.random(n) < 0.05, rng.normal(0, 0.0030, n), rng.normal(0, 0.0002, n))   # some real gaps
    o = np.r_[c[0], c[:-1]] + gap
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.0006, n))
    lo = np.minimum(o, c) - np.abs(rng.normal(0, 0.0006, n))
    return pd.DataFrame({"time": T0 + H * np.arange(n), "open": o, "high": h, "low": lo, "close": c})


class OneShotRule:
    """The outcome library's exit rule written as a strategy: enter at the open after each signal bar when flat,
    stop = stop_atr x A(signal bar) from the actual fill, optional target, chandelier trail, time exit at the
    CLOSE of the time_bars-th bar (market-on-close, as outcomes.py)."""

    def __init__(self, rule, direction, atr, spread, signals):
        self.rule, self.d, self.atr, self.sp, self.signals = rule, direction, atr, spread, set(signals)
        self.sig_i = None
        self.A = None
        self.extreme = None
        self.entries = {}                    # ticket -> signal bar

    def on_bar(self, ctx, symbol, i):
        r = self.rule
        pos = ctx.positions(symbol)
        if pos:
            p = pos[0]
            bars = ctx.bars()
            if self.d > 0:
                self.extreme = max(self.extreme, bars.high[-1])
            else:
                self.extreme = min(self.extreme, bars.low[-1] + self.sp[i])
            if i == p.entry_index + r.time_bars - 1:
                ctx.close(p.ticket, at_close=True)
                return
            if r.trail_atr is not None:
                cand = self.extreme - self.d * r.trail_atr * self.A
                if (self.d > 0 and cand > p.sl) or (self.d < 0 and cand < p.sl):
                    ctx.modify(p.ticket, sl=cand)
            return
        if i in self.signals and np.isfinite(self.atr[i]):
            D = r.stop_atr * self.atr[i]
            kw = dict(sl_dist=D)
            if r.target_r is not None:
                kw["tp_dist"] = r.target_r * D
            (ctx.buy if self.d > 0 else ctx.sell)(symbol, 1.0, **kw)
            self.sig_i, self.A, self.D = i, self.atr[i], D
            self.extreme = -np.inf if self.d > 0 else np.inf
            self.entries[ctx._sim.next_ticket] = i


@pytest.mark.parametrize("stress", [False, True])
@pytest.mark.parametrize("direction", [1, -1])
@pytest.mark.parametrize("rule_name", list(outcomes.STANDARD_EXITS))
def test_event_sim_r_equals_outcome_library_r(rule_name, direction, stress):
    rule = outcomes.STANDARD_EXITS[rule_name]
    df = _fixture()
    n = len(df)
    atr = features.atr_wilder(df)
    t = df["time"].to_numpy()
    if stress:
        rng = np.random.default_rng(5)
        tab = costs.SpreadTable({"TST": rng.integers(3, 30, (7, 24)).astype(float)}, {"TST": 10.0}, {"TST": 1e-5})
        sp = tab.spread_price("TST", t, 1e-5)
        slip = tab.stress_slip_price("TST", t, 1e-5)
        series = es.BarSeries.from_frame(df)
        inst = es.Instrument(mkspec(commission=specs.Commission("none", 0.0, True), swap_mode=0), series, spread_table=tab)
        cfg = es.SimConfig(stress=True)
    else:
        rng = np.random.default_rng(6)
        sp = rng.integers(2, 25, n) * 1e-5
        slip = None
        series = es.BarSeries.from_frame(df, spread=sp)
        inst = es.Instrument(mkspec(commission=specs.Commission("none", 0.0, True), swap_mode=0), series)
        cfg = None
    ref = outcomes.simulate_outcomes(df.open.to_numpy(), df.high.to_numpy(), df.low.to_numpy(), df.close.to_numpy(),
                                     atr, sp, rule, 0.0, slip, t)
    ref_r = (ref.long if direction > 0 else ref.short).r
    signals = list(range(40, n - 300, 9))
    strat = OneShotRule(rule, direction, atr, sp, signals)
    res = es.simulate(strat, {"TST": inst}, config=cfg)
    assert len(res.tickets) >= 40
    checked = 0
    for ticket, i in strat.entries.items():
        rows = res.tickets[res.tickets.ticket == ticket]
        if rows.empty:
            continue                                       # still open at the end of the data
        D = rule.stop_atr * atr[i]
        r_sim = rows.iloc[0].net_pnl / (D * 100000.0)
        assert np.isfinite(ref_r[i])
        assert r_sim == pytest.approx(ref_r[i], abs=1e-8), (rule_name, direction, i)
        checked += 1
    assert checked >= 40


# ------------------------------------------------------------------------------------------- determinism, speed
class SmaCross:
    def on_bar(self, ctx, symbol, i):
        if i < 50:
            return
        c = ctx.bars().close
        fast, slow = c[-20:].mean(), c[-50:].mean()
        pos = ctx.positions(symbol)
        if fast > slow and not pos:
            ctx.buy(symbol, 0.1, sl_dist=0.01)
        elif fast < slow and pos:
            ctx.close(pos[0].ticket)


def _long_walk(n, seed=1):
    rng = np.random.default_rng(seed)
    c = 1.1 + np.cumsum(rng.normal(0, 0.0008, n))
    c = np.abs(c) + 0.5
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.0004, n))
    lo = np.minimum(o, c) - np.abs(rng.normal(0, 0.0004, n))
    return np.column_stack([o, h, lo, c])


def test_deterministic_and_fast_124k_bars():
    rows = _long_walk(124_000)
    inst = lambda: es.Instrument(mkspec(), mkbars(rows, spread=0.00012))      # noqa: E731
    t0 = _time.time()
    r1 = es.simulate(SmaCross(), {"TST": inst()}, config=es.SimConfig(start_balance=100000.0))
    dt = _time.time() - t0
    r2 = es.simulate(SmaCross(), {"TST": inst()}, config=es.SimConfig(start_balance=100000.0))
    pd.testing.assert_frame_equal(r1.tickets, r2.tickets)
    pd.testing.assert_series_equal(r1.equity, r2.equity)
    assert r1.balance == r2.balance and len(r1.tickets) > 1000
    print("124,000 H1 bars, %d tickets: %.2f s" % (len(r1.tickets), dt))
    assert dt < 20.0


# ------------------------------------------------------------------------------------------- real data: bench replication
def _bench_files_present():
    return all((BENCH / f).exists() for f in ("bars.tsv", "deals.tsv", "run_info.tsv")) and EXPORT_SMALL.exists()


class BenchRule:
    """The Mt5BotBench rule: at the first tick of a bar with h = bar_time/3600: close the position when
    bar_time >= entry_bar_time + 30 h; open when flat and h % 40 == 0: BUY if (h // 40) % 2 == 0 else SELL."""

    def __init__(self, every=40, hold=30, lots=1.0):
        self.every, self.hold, self.lots = every, hold, lots
        self.coincide = 0

    def on_bar(self, ctx, symbol, i):
        tn = ctx.next_bar_time(symbol)
        if tn is None:
            return
        pos = ctx.positions(symbol)
        closing = False
        if pos and tn >= pos[0].entry_bar_time + self.hold * 3600:
            ctx.close(pos[0].ticket, session="reject")
            closing = True
        h = tn // 3600
        if h % self.every == 0:
            if closing:
                self.coincide += 1              # the EA would open after a SUCCESSFUL close in the same tick
            elif not pos:
                (ctx.buy if (h // self.every) % 2 == 0 else ctx.sell)(symbol, self.lots, session="reject")


def bench_replication():
    from research.common import dataloader as dl
    repo = "/home/user/robertino-mt5-data"
    bars = dl.load_bars(repo, "mt5bot_export", "H1", "EURUSD", period="discovery")
    info = dict(pd.read_csv(BENCH / "run_info.tsv", sep="\t").values)
    ft, lt = int(info["first_bar_time"]), int(info["last_bar_time"])
    bars = bars[(bars.time >= ft) & (bars.time <= lt)].reset_index(drop=True)
    lg = pd.read_csv(BENCH / "bars.tsv", sep="\t").drop_duplicates("bar_open_time", keep="first").set_index("bar_open_time")
    tt = bars.time.to_numpy()
    have = np.isin(tt, lg.index.to_numpy())
    sp = np.full(len(bars), np.nan)
    ftt = tt.astype(float).copy()
    sp[have] = lg.loc[tt[have], "spread_points"].to_numpy() * 1e-5          # the tester's own logged spread
    ftt[have] = lg.loc[tt[have], "first_tick_time_msc"].to_numpy() // 1000    # logged first-tick time
    spec = specs.load_spec(EXPORT_SMALL, "EURUSD")
    inst = es.Instrument(spec, es.BarSeries.from_frame(bars, spread=sp, first_tick_time=ftt))
    rule = BenchRule()
    t0 = _time.time()
    res = es.simulate(rule, {"EURUSD": inst}, config=es.SimConfig(start_balance=float(info["start_balance"]),
                                                                  close_open_at_end=True))
    dt = _time.time() - t0
    d = pd.read_csv(BENCH / "deals.tsv", sep="\t")
    d = d[d.type.isin([0, 1]) & (d.symbol == "EURUSD")]
    ent = d[d.entry == 0].reset_index(drop=True)
    ex = d[d.entry == 1].set_index("position_id").loc[ent.position_id].reset_index(drop=True)
    return res, ent, ex, info, rule, dt


@pytest.mark.realdata
@pytest.mark.skipif(not _bench_files_present(), reason="bench / export files not present")
def test_bench_replication_matches_tester_deals():
    res, ent, ex, info, rule, dt = bench_replication()
    tk = res.tickets.reset_index(drop=True)
    n = len(ent)
    assert len(tk) == n == 211 and rule.coincide == 0
    half_point = 5e-6
    cnt = lambda a, b, tol: int((np.abs(np.asarray(a, float) - np.asarray(b, float)) <= tol + 1e-12).sum())    # noqa: E731
    assert cnt(ent.time, tk.entry_time, 0) == n                                         # entry times
    assert int((np.where(ent.type == 0, 1, -1) == tk.direction.to_numpy()).sum()) == n  # directions
    assert cnt(ent.price, tk.entry_price, half_point) == n                              # entry prices
    # exit: the last position is closed by the tester at its end ("end of test", last tick 23:54:59), here at the
    # close of the last bar; every other exit time is identical
    assert cnt(ex.time, tk.exit_time, 0) == n - 1
    assert ex.comment.iloc[-1] == "end of test" and tk.exit_reason.iloc[-1] == "end"
    assert cnt(ex.price, tk.exit_price, half_point) == n
    assert cnt(-(ent.commission + ex.commission), tk.commission, 0.011) == n
    assert cnt(ex.swap, tk.swap, 0.011) == n
    assert cnt(ex.profit, tk.gross_pnl, 0.011) == n
    assert res.counters["rejected_session"] == int(info["orders_failed"])
    assert res.balance == pytest.approx(float(info["end_balance"]), abs=0.005)
