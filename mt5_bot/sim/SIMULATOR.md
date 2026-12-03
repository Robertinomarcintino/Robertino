# Event-driven portfolio simulator (`sim/event_sim.py`, `sim/specs.py`)

The accurate, trade-by-trade backtester. The screening engine (`outcomes.py`, `screen.py`) is the fast filter; this is the
authority for portfolio results (PLAN v1.3 s2, s5, s6, P7). Deterministic: no randomness, same inputs give the same outputs.
Verified against the Strategy Tester bench of run P2-0004 (tests below). Cost model `cm-mt5-0.1`.

## Conventions (identical to `outcomes.py` unless noted)
- Bars are BID, times raw server time. The strategy decides at the CLOSE of a clock bar; orders act from the NEXT bar.
- Buy fills at ask = bid + spread, sell at bid. Long stop-loss triggers when bid low <= stop, short when bid high + spread >= stop;
  fill at the stop, or at the bar's open if it opens beyond it. Targets fill at the target price (no favourable gap credit).
  Stop and target in one bar: the stop. Stop/target/trail changes requested in `on_bar` apply from the next bar.
- Pending orders: buy stop fills when ask high >= price (at max(price, ask open)), buy limit when ask low <= price (at price),
  sell stop when bid low <= price (at min(price, open)), sell limit when bid high >= price. After a pending fill the stop is tested in
  the same bar (conservative), the target only from the next path bar.
- Market-on-close (`ctx.close(t, at_close=True)`): fills at the close of the bar just ended; exists to reproduce the `outcomes.py`
  time exit, optimistic by up to one bar of slippage. Off by default.
- Commission per deal, entry and exit, from `specs.Commission` (forex 3.50 USD/lot/side measured; US 0.02 USD/share/side; UK, Germany
  0.10 % and Australia 0.07 % of trade value per side; unknown = 0 and `meta["commission_established"] = False`).
- Swap per server midnight crossed (open time < midnight <= close time): ratio of the weekday that ends x swap points x point x contract x lots
  (mode 1); modes 5/6 annual % of value / 360 per weighted night (5 = price at the charge, 6 = open price); other modes raise
  `NotImplementedError`. Swap is booked into the balance when the ticket (or a part of it) closes, and is included in daily equity while open.
- Profit = price difference x contract x lots x (account currency per profit currency at the exit time). `ConversionSeries` (from bars of a USD
  pair, rate at the open of the latest bar <= t) is required for non-USD profit currencies, else `MissingConversionError` names the currency.
- Session: a market order whose first tick (`first_tick_time` per bar, default bar open) is outside the trade session either waits (default; it
  fills at the first path/clock bar open inside the session) or is rejected (`session="reject"`, as the EA experienced). Counted.
- Stress (`SimConfig(stress=True)`, needs a `SpreadTable`): every fill (incl. stops, targets, closes) worsened by max(50 % of that hour's median
  spread, 1 point); swap x 1.5 on the paying side.
- Margin: calc modes 0, 2, 5; both legs of a hedge charged fully; order rejected if equity < used margin after it; stop-out when equity / used
  maintenance margin < 50 %: the worst floating position is closed at the next bar's open.
- Sizing: `ctx.lots_for_risk(symbol, stop_distance, risk_fraction, group_id)` -> lots rounded DOWN to the step, 0.0 if below the minimum
  (`skipped_min_volume`) or if the episode (0.5 %) or total (4 %) open-risk cap would be exceeded (`rejected_risk_cap`). Open risk counts queued
  orders and open tickets (stop distance from the entry price, 0 once the stop is at/over the entry, infinite without a stop).

## Exact against the tester / approximations
Exact (bench P2-0004, EURUSD 2017-2018, tester spreads and first-tick times supplied): entry and exit bar/time, direction, fill prices (half a
point), commission, swap incl. the triple Wednesday night, profit, final balance, number of orders rejected by the session.
Approximations: (1) without `path` bars the order of stop / target / entry inside a clock bar is unknown (stop first); (2) a waiting order on
clock bars alone fills at the next clock bar, not the first minute of the session; (3) judged spreads are today's 7x24 median table applied to
the past; (4) financing rates are today's; (5) no latency, partial fills or requotes; (6) margin and stop-out use bar closes, not ticks;
(7) swap amounts are not rounded to cents as the tester does; (8) the end-of-test close of the tester (last tick) is modelled as the last bar's close.

## Writing a strategy
```python
class MyStrategy:
    def on_bar(self, ctx, symbol, i):            # called at the close of clock bar i of `symbol`
        v = ctx.bars()                           # read-only views up to and including bar i (v.close[-1] is bar i)
        pos = ctx.positions(symbol)              # PositionView: ticket, group_id, direction, lots, entry_price, sl, tp, entry_index ...
        if not pos and v.close[-1] > v.close[-20:].mean():
            D = 0.005
            lots = ctx.lots_for_risk(symbol, D, 0.005)
            if lots:
                ctx.buy(symbol, lots, sl_dist=D)                  # also sell, buy_stop/limit, sell_stop/limit; sl=, tp=, sl_dist=, tp_dist=
        for p in pos:
            ctx.modify(p.ticket, sl=...)                          # from the next bar
            ctx.close(p.ticket, lots=None)                        # next open; lots= for a partial close
```
Pyramiding: `g = ctx.new_group()`, then every order with `group_id=g`; the episode lasts until the group is flat. `ctx.next_bar_time()` gives
the open time (time only) of the next bar, as an EA sees on its first tick. `simulate(strategy, {symbol: Instrument(spec, BarSeries, path=None,
spread_table=None)}, conversions={ccy: ConversionSeries}, config=SimConfig(...))`. Look-ahead: views are slices ending at i (indexing beyond raises
`IndexError`, `at(k)` raises `LookAheadError`); it protects against honest mistakes, not against code that reaches `ndarray.base`.

## Output (`SimResult`)
- `tickets`: ticket, leg, group_id, episode_id, symbol, direction (+1/-1), lots, entry_time, entry_bar_time, entry_price, exit_time, exit_price,
  exit_reason (sl, tp, market, moc, stopout, end), sl_initial, tp_initial, gross_pnl, commission, swap, spread_cost, slippage_cost, net_pnl
  (= gross_pnl + swap - commission; one row per closing leg, partial closes give several rows).
- `episodes` (`metrics.py` schema): episode_id, symbol, entry_time, exit_time, net_pnl, direction, risk_amount + n_tickets, max_lots, commission, swap.
  Only closed episodes; positions open at the end are in `open_positions` (or closed with `close_open_at_end=True`).
- `equity`: Series `equity`, DatetimeIndex `date` (server days with bars), end-of-day balance + marked-to-market open positions (long at the bid,
  short at the ask, plus accrued swap), clipped at 0 (`negative_equity_days` counts clips).
- `costs`: spread, commission, swap_cost (positive = paid), slippage, total, in account currency. `counters`: orders_placed, orders_filled,
  rejected_session, waited_session, rejected_margin, rejected_risk_cap, skipped_min_volume, stop_outs, cancelled, negative_equity_days.
- `meta`: cost_model, stress, commission_established (+ per symbol, notice), spread_model per symbol (explicit / table / none), path_series.

## Tests
`tests/test_event_sim.py` (hand-computed micro scenarios, no-look-ahead, equality with `outcomes.py` r for the five `STANDARD_EXITS`, both
directions, with and without stress, 124,000-bar speed, bench replication on real data under marker `realdata`), `tests/test_specs.py`.
