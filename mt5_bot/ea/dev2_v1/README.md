# Mt5BotDev2 (DEV-2 V2: USDJPY H1, buys only)

Expert Advisor `Mt5BotDev2.mq5` plus a pure-Python reference of its decision logic (`ea_ref.py`) and tests.
Strategy Tester or demo account only, unless `InpAllowRealAccount` is set to true by hand.

The rule (one position at a time, decisions once per new H1 bar on the bar that has just closed, BID prices, server time):

1. `nw_rqk` (Nadaraya-Watson rational quadratic kernel) on closes, 27 weights `w_i = (1 + i*i/(h*h*2*r))^-r`;
   yhat1 with h = 16, yhat2 with h = 14, r = 8. Bullish cross: yhat2 > yhat1 and previous yhat2 <= yhat1.
   Bearish cross: the mirror.
2. Wilder ATR(14), computed in the EA (never the built-in) over the last `InpAtrHistoryBars` closed bars.
3. Entry: no position, bullish cross, entry hour allowed -> buy at market; stop = fill - 1.5 x ATR; no target.
   No entry when the signal bar closes at 00:00 Monday..Friday or 23:00 Friday.
4. Open position: bearish cross -> close at market. Else, once a closed bar's high reached fill + 1.0 x dist,
   move the stop to fill + 0.5 x dist (once). If bid is already at or below the new stop, or the new stop is
   inside the broker's stops/freeze level, close at market instead.
5. Size: 0.5 % of the balance at the stop distance, rounded down to the volume step.

## Inputs

| Input | Default | Meaning |
|---|---|---|
| InpBandwidth | 16.0 | kernel bandwidth h of yhat1 |
| InpRelWeight | 8.0 | kernel relative weighting r |
| InpStartBar | 25 | window i = 0 .. 1 + InpStartBar (27 terms) |
| InpLag | 2 | yhat2 uses InpBandwidth - InpLag |
| InpAtrLen | 14 | Wilder ATR length |
| InpAtrHistoryBars | 2000 | closed bars used for the ATR (seeded with the SMA at the window start) |
| InpStopMult | 1.5 | stop distance = this x ATR at the signal bar |
| InpTriggerR | 1.0 | stop-move trigger: bar high >= fill + this x dist |
| InpLockR | 0.5 | new stop = fill + this x dist (must satisfy 0 <= LockR < TriggerR) |
| InpRiskPercent | 0.5 | risk per trade, percent of balance |
| InpFixedLots | 0.0 | above 0: fixed volume instead of risk percent |
| InpBlockMidnight | true | no entry when the signal bar closes at 00:00 Mon..Fri |
| InpBlockFriday23 | true | no entry when the signal bar closes at 23:00 Friday |
| InpMagic | 20261210 | magic number |
| InpAllowRealAccount | false | must be set by hand to run on a real account |
| InpAllowOtherSymbol | false | must be set by hand for a symbol not starting with USDJPY |
| InpJournalName | Mt5BotDev2_trades.csv | trade journal file name (Common\Files) |

## Compile and run on the Mac

1. Copy `Mt5BotDev2.mq5` into the MetaTrader 5 `MQL5/Experts` folder (MetaEditor: File > Open Data Folder).
2. Open it in MetaEditor and press F7 (Compile). Send the compiler messages back if there is any error or warning:
   the file was written without a compiler.
3. Strategy Tester (Ctrl+R): Expert `Mt5BotDev2`, symbol `USDJPY`, period `H1`, model "Every tick based on real
   ticks", a date range, deposit e.g. 10,000 USD, leverage as the broker's. Do not optimise.
4. Journal: `Mt5BotDev2_trades.csv` and `Mt5BotDev2_trades.csv.runinfo.txt` appear in the common folder
   (MetaEditor: File > Open Common Data Folder, then `Files`; on macOS under Wine:
   `.../Terminal/Common/Files`). In the tester the journal is rewritten at the start of each run; live it is appended.

Journal columns: signal_bar_open_time, entry_time, entry_price, dist, atr, yhat1_k, yhat2_k, stop_moved,
stop_moved_bar_open_time, exit_time, exit_price, exit_reason (stop | moved_stop | cross_under |
gap_close_on_move | other), volume, profit, swap, commission, balance_after. Times "YYYY.MM.DD HH:MI" server time.
`commission` is DEAL_COMMISSION plus DEAL_FEE summed over the position's deals.

## Python reference and tests

`python -m pytest -q ea/dev2_v1/tests` (run from `mt5_bot/`). `ea_ref.py` re-implements nw_rqk, crosses, Wilder
ATR, the entry-hour block and a bar-by-bar `simulate` of the rule for comparison with the research engine.
`tests/test_mq5_dev2.py` is a static text scan of the `.mq5`; it does not prove that it compiles.

## Known differences from the research engine

- Entry and exit happen at the first tick of the next bar, not exactly at the signal bar's close (for Friday's last
  bar that is Monday's open).
- Real spread instead of the hour table; the fill is the actual deal price (stop re-set to deal price - dist).
- Broker swap instead of the swap table; real commission if the account has one.
- The stop move needs the broker's stops level: if the new stop would be too close to the bid the EA closes at
  market (exit_reason gap_close_on_move; logged, and counted in the run-info file).
- The stop move takes effect at the first tick of the bar after the trigger bar (same as the engine, where the
  trigger bar keeps the old stop), but it is a server-side modification, not an intrabar event.
- ATR is seeded with the SMA at the start of the last `InpAtrHistoryBars` closed bars, not at the start of all
  history; the difference decays as (13/14)^bars (negligible after a few hundred bars).
- Kernel and cross comparisons use plain double arithmetic, as the Python reference; a cross at exact equality
  can in principle differ in the last bit from another implementation.
