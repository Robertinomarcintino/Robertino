# Phase 2 bench: tester EA and Python replay (v1)

Files: `ea/bench_v1/Mt5BotBench.mq5` (Expert Advisor, Strategy Tester only), `tester/bench_replay.py` (replay and
comparison), `tester/tests/test_bench_replay.py` (tests on synthetic fixtures; the numbers there are not market data).

## What the bench proves, and what it does not

It trades a fixed, state-free rule on one symbol in the Strategy Tester and logs every fill, so that we can (1) measure
what the account really charges (commission per side, swap incl. the triple-swap night) and which price a market order
gets (ask for buys, bid for sells), and (2) show that Python, given only the exported H1 bars, produces the same
actions (P7 "the simulator reproduces those trades"). It cannot show: behaviour of a strategy with stops, pending
orders, partial fills, slippage or latency; real-tick spreads before 2023 (see limits); live-account costs (the account
is a demo).

## The rule (exact)

H1 chart only. On the first tick of each new bar (change of `iTime(_Symbol,_Period,0)`), with `h = bar_open_time / 3600`
(integer hours, raw server-time epoch):

1. If a bench position is open and `bar_open_time >= entry_bar_time + InpHoldHours*3600`: close it at market.
2. Then, if no bench position is open and `h % InpEntryEveryHours == 0`: open at market, BUY if
   `(h / InpEntryEveryHours) % 2 == 0`, else SELL. No stop loss, no take profit.

Inputs: `InpEntryEveryHours=40`, `InpHoldHours=30`, `InpLots=0` (0 = symbol minimum volume), `InpMagic=20260303`,
`InpDeviation=20` points. Deviation: 20 points is a safety margin; in the tester with zero latency the price cannot move
between request and fill, and market-execution symbols ignore it. Filling mode: FOK if the symbol allows it, else IOC,
else RETURN. Closing sends the opposite deal with `position = ticket` (hedging account). A bar that does not exist (weekend,
holiday) skips its entry; an exit waits for the first existing bar at or after the hold time. Safety: `OnInit` fails unless
`MQLInfoInteger(MQL_TESTER)` is set (also refuses optimisation and non-H1), and `BenchSend`, the only function that calls
`OrderSend`, checks the flag again.

## Running it (owner)

Compile in MetaEditor. Strategy Tester: Expert `Mt5BotBench`, symbol e.g. EURUSD, H1, model "Every tick" (generated ticks;
"Every tick based on real ticks" only exists from about 2023), deposit USD 10000, leverage 1:30, no optimisation,
no visual mode needed, dates inside 2017-01-02 .. 2018-12-28. **The test must end before 2019-01-01**; the replay refuses
a run with deals on or after that date. Recommended: set `InpLots` to 1.0 (about 3,700 USD margin at 1:30 on EURUSD):
deal commission and swap are rounded to cents, so at 0.01 lot the per-lot values would be coarse (about +-0.5 USD per lot
on commission). Then copy the folder `Common\Files\mt5bot_bench\<symbol>_H1\` (same Common folder the exporter used) to
the project.

## Output files (Common\Files\mt5bot_bench\<symbol>_H1\, UTF-8, tab separated, LF, header line first)

- `bars.tsv`: bar_open_time, first_tick_time_msc, bid, ask, spread_points (= round((ask-bid)/point)), action
  (`none`, `open_buy`, `open_sell`, `close`, `open_failed`, `close_failed`), position_ticket, symbol_spread_prop
  (`SYMBOL_SPREAD` at that moment). One row per new bar on which the EA acted or held a position (a bar with a close and
  an open gives two rows).
- `deals.tsv` (written in `OnTester` and `OnDeinit`): ticket, order, position_id, time, time_msc, symbol, type
  (0 buy, 1 sell, 2 balance), entry (0 in, 1 out, 3 out_by), volume, price, commission, fee, swap, profit, magic, reason,
  comment. Includes the initial balance deal (empty symbol).
- `run_info.tsv` (`key`, `value`): symbol, period, MQL_TESTER/OPTIMIZATION/VISUAL, account currency and leverage, margin
  mode, digits, point, tick size and values (tick_value, _profit, _loss), contract size, volume min/step/max, swap mode,
  long, short, rollover3days and the seven weekday ratios, calc mode, execution and filling modes, currencies, tick count
  and flags, first/last tick, spread min/mean/median/max over all ticks, first/last bar time, order counts, inputs, lots
  used, start/end balance and equity (tester account values).

## Replay and comparison

    cd /home/user/Robertino/mt5_bot/tester
    python bench_replay.py --bench-folder DIR --repo /home/user/robertino-mt5-data --export mt5bot_export --symbol EURUSD

Reads H1 bars with `load_bars(..., period="discovery")` only, replays the rule on the bars between the EA's first and last
bar, and writes a new run `P2-NNNN` (`bench_report.md`, `bench_report.json`, `commission_measured.csv`). Exit 0 if (a) and
(b) match fully, 1 otherwise, 2 if refused (deal at or after raw time 1546300800, or unreadable input).

- (a) every action bar time and direction equal, from `bars.tsv` and independently from the deals.
- (b) deal price equals logged ask for buy deals (opening a buy, closing a sell) and logged bid for sell deals, within
  half a point; logged bid equals the exported bar open within half a point. Shares and every mismatch are listed.
- (c) deal profit vs price difference x contract size x volume (and the tick-value convention), only when the profit
  currency equals the account currency (USD). For other profit currencies the report states the conversion needed
  (gross profit in the quote currency times the quote-to-USD rate at the close time, which needs bars of that pair).
- (d) commission per deal and per lot per side, charged at entry, exit or both; round trip in account currency per lot
  and in points (via tick value). Costs are reported positive. `commission_measured.csv` has the columns
  `symbol, round_trip_commission_account_ccy_per_lot, round_trip_commission_points`; `build_cost_map.py --commission`
  reads `symbol` and `round_trip_commission_points`.
- (e) swap per closed position vs rollovers crossed at server midnight (ratio of the weekday that ends, so the Wednesday
  night is the triple one on this symbol), recomputed for swap mode 1 (points) as ratio x swap points x value per point
  per lot x volume; other modes are reported raw with the per-weighted-night value. Deals within 2 s of midnight are
  flagged.
- (f) spread the tester applied, by year, from `bars.tsv`, next to the median spread stored in the exported bars.

## Known limits

- Before about 2023 the tester generates ticks from M1 bars; the spread it applies is then not the historical one (the
  `spread` field of old bars is a placeholder). Measured spread and slippage there say nothing about real history; commission
  and swap conventions are unaffected. Real-tick behaviour needs a test in 2023 or later, which cannot be replayed from
  discovery bars and is refused by this script on purpose; do that later as a separate, labelled measurement.
- `bars.tsv` holds only bars with an action or a held position (about three quarters of all bars), so the spread-by-year
  table is a sample, not every bar; `run_info.tsv` has the all-tick spread summary.
- The bench cannot show slippage or latency (tester default is zero delay), partial fills, swap on non-hedging
  accounts, commission tiers by monthly volume, or whether a live account differs from this demo.
- A test ended with an open position leaves it open (no closing deal); the replay treats it the same way.
- Tick-value based checks for non-USD symbols use end-of-run snapshots and are not exact.
