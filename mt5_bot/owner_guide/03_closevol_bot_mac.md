# Your bot in the Strategy Tester (Mac) — Mt5BotCloseVolume 1.1.0

What the bot does: it watches the 1-minute candles in the last 15 minutes of the session. When a
volume spike appears, the candle shows which side stepped in. The bot enters on that side before the
session closes, keeps the trade over the break, and exits the next day.
It works in the Strategy Tester and on demo accounts only.

Some parts of the rule are not defined yet. They are **choices** in the settings, and none of them is
"your rule" until you decide: what counts as a spike, where the stop goes, and when the exit happens.

## Install and compile (once)
1. **GitHub Desktop** → repository **Robertino** → **Fetch origin** → **Pull origin**
   (branch `claude/gallant-thompson-np72e0`).
2. Finder → Documents → GitHub → Robertino → mt5_bot → export → mac →
   double-click `6_install_closevol_ea.command`. It ends with `DONE`.
3. MetaTrader 5 → press **F4** (MetaEditor) → left list **Experts** → double-click
   `Mt5BotCloseVolume.mq5` → press **F7** (Compile).
   The bottom line must say `0 errors`. If not: copy the error lines as text, send them, stop.
4. Back in MetaTrader: Navigator → right-click **Expert Advisors** → **Refresh**.

## Run 1 (the years I can check for you)
5. MetaTrader → **View → Strategy Tester** (Ctrl+R).
6. Expert: `Mt5BotCloseVolume`. Symbol: `Cocoa`. Timeframe: `M1`.
7. Date: Custom period, from `2017.09.01` to `2025.11.30`.
8. Modelling: `Every tick based on real ticks`. Deposit `10000` USD. Leverage `1:30`.
   Optimization: Disabled.
9. Tab **Inputs**: leave everything as it is. Click **Start**.
10. When it has finished, look at the tabs **Backtest** and **Graph**.
11. Finder, same folder as in step 2: double-click `7_collect_closevol_results.command`.
    Then GitHub Desktop → `robertino-mt5-data` → Summary `closevol cocoa` →
    **Commit to main** → **Push origin**.
12. Send me the numbers from the Backtest tab (a screenshot is fine for this run).

## Run 2 (the last two years, as you wanted)
13. Same as steps 6 to 9, with dates from `2024.12.01` to today.
14. This result stays on your Mac: the collect command does not copy a run that has dates from
    2025-12-01 on. Look at it in the tester. Please do not send me its screenshot. The months from
    December 2025 on are the part kept unseen for the final proof of any bot.

## The settings (tab Inputs)
The four choices are at the top. Change one at a time and write down what you changed.

| Setting | Choices | What it means |
|---|---|---|
| InpSpikeRule | `SPIKE_MULT_OF_NORMAL` / `SPIKE_HIGHEST_OF_LOOKBACK` / `SPIKE_HIGHEST_OF_SESSION` | A spike candle is: much more volume than normal (a multiple you set) / more volume than each of the last 60 candles / more volume than every earlier candle of the session |
| InpEntryTiming | `ENTRY_AFTER_FIRST_SPIKE` / `ENTRY_AT_WINDOW_END` / `ENTRY_NEXT_OPEN` | Enter right after the first spike candle / one minute before the close, direction from all spikes / (old version) at the next session's open |
| InpStopRule | `STOP_BEHIND_SPIKE_CANDLE` / `STOP_BEHIND_WINDOW` / `STOP_BEHIND_SESSION` / `STOP_ATR` / `STOP_POINTS` | Stop behind the spike candle / behind the last 15 minutes / behind the whole session / a part of a normal day's range / a fixed number of points |
| InpExitRule | `EXIT_AFTER_NEXT_OPEN` / `EXIT_BEFORE_NEXT_CLOSE` / `EXIT_FIXED_TIME` | Exit some minutes after the next open / some minutes before the next close / at a clock time you type |
| InpCloseSource | `CLOSE_FROM_SYMBOL_SESSIONS` / `CLOSE_LEARNED` / `CLOSE_FIXED_HHMM` | How the bot knows when the session closes: from the symbol's trading hours / from the day before / a clock time you type |
| InpWindowMinutes | 15 | How many last minutes are watched |
| InpLastEntryMinutes | 1 | Last minute in which the bot may enter (before the close) |
| InpFollow | true | true = trade with the spike; false = against it |
| InpTradeOnFridays | true | false = no entry before a weekend |
| InpRiskPercent | 0.5 | Risk per trade in percent of the balance |

If the bot does not know the close of a day, it does not trade that day and writes the reason in its
result file. Times are server times of the broker.

Each new run overwrites the bot's result files, so run the collect command after a run you want me to
see.

## Known limits
- The tester builds its ticks from the 1-minute bars before 2026, and the spread stored in old bars is
  partly a fixed value. Real spreads can be wider.
- "Volume" is the number of price changes, not traded contracts.
- The close comes from the trading hours of the symbol. A holiday or an early close is not in them: on
  such a day the bot finds no candles in the window and does not trade.
- A trade held over the break can open with a gap past the stop; the loss can then be larger than
  planned.
