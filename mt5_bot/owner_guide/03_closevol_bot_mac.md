# Your bot in the Strategy Tester (Mac) — Mt5BotCloseVolume 1.3.0

## Your rule, as the bot follows it
In your words: "around 16:50 you can see spike all the time. then there is volume fade till end of the
session and then next trading session mostly the trade goes as was big buys or sells session before (not
always and therefore we can have stop loss above previous session last swing high + some buffer". The entry
"is on close the session, after spike so we know which direction big buyers or sellers stepped in".

Your 16:50 is UTC on your chart. On the broker's clock the cocoa spike is at 18:48 to 18:49, and one hour
later in a few weeks of the year. So the bot does not use a clock time: it looks for the minute with the
biggest volume in the last 2.5 hours before the close.

The bot works in the Strategy Tester and on demo accounts only.

## What is NOT in your words (you can change it)
These numbers are my choices. Change one at a time and write down what you changed.

| What | Value now | Setting |
|---|---|---|
| Where the bot looks for the spike | from 150 to 20 minutes before the close | InpSpikeSearchFromMin, InpSpikeSearchToMin |
| Minutes around the spike used for the direction | 1 minute each side | InpClusterMinutes |
| When the bot enters | 2 minutes before the close | InpLastEntryMinutes |
| Swing for the stop | 5 candles each side | InpSwingBars |
| Buffer behind the swing | 0.05 of a normal day's range | InpStopBufferAtrFrac |
| When the bot exits next day | 5 minutes before the next close | InpExitMinutesBeforeClose |
| Risk per trade | 0.5 % of the balance | InpRiskPercent |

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

## Runs from 1 December 2025 on
Any run that includes dates from `2025.12.01` on stays on your Mac: the collect command does not copy it.
Look at it in the tester. Please do not send me its screenshot. These months are kept unseen for the
final proof of any bot.

## The settings (tab Inputs, grouped by headings)
Spike, Direction, Entry, Stop, Exit next day, Size, Session times, Other. The main choice of each group
is its first line. The full list is in `ea/close_volume_v1/README.md`.

| Group | Setting | Now | What it means |
|---|---|---|---|
| Spike | InpSpikeRule | SPIKE_PEAK_BEFORE_CLOSE | The spike is the minute with the highest volume in the search window |
| Direction | InpDirectionRule | DIR_SPIKE_CLUSTER | Direction = price at the minute after the spike minus price at the minute before it (other choices: only the spike candle; or until 3 minutes before the close) |
| Direction | InpFollow | true | true = trade with the spike; false = against it |
| Entry | InpEntryTiming | ENTRY_AT_SESSION_END | One entry, 2 minutes before the close |
| Stop | InpStopRule | STOP_BEHIND_LAST_SWING | Stop behind the last swing high (sell) or low (buy) of the session, plus the buffer |
| Exit next day | InpExitRule | EXIT_BEFORE_NEXT_CLOSE | Exit some minutes before the next close |
| Session times | InpCloseSource | CLOSE_FROM_SYMBOL_SESSIONS | The close comes from the symbol's trading hours. If they are wrong for a symbol: `CLOSE_LEARNED` (the close of the day before) |

If the bot does not know the close of a day, it does not trade that day and writes the reason in its
result file. Times are server times of the broker. The older choices of version 1.1.0 are still in the
lists; if you pick an old entry timing, also pick an old direction rule (the bot tells you at start).

Each new run overwrites the bot's result files, so run the collect command after a run you want me to
see.

## New in 1.3.0
Version 1.3.0 adds some settings for the stop, a break-even stop, a target and two safety checks. The values
below are my proposals for a study, **not your rule**. All of them are off, or work as before, with one
exception: the risk check (last line) is on.
- **Stop in fractions of the day's range** (`InpStopRule` = STOP_ATR, `InpStopAtrMult`): now also works with the
  entry before the close. `InpAtrStopUsesBuffer` = false makes the stop exactly that fraction, with no buffer.
- **Minimum stop distance** (`InpMinStopSpreads`, off at 0): a stop that is closer than this many spreads is
  either not traded (`InpTightStopAction` = TIGHT_SKIP) or moved out to that distance (TIGHT_WIDEN).
- **Break-even stop** (`InpBreakEvenAtrFrac`, `InpBreakEvenR`, off at 0; `InpBreakEvenLockPoints`): when a
  finished 1-minute candle closes far enough in profit, the stop moves to the entry price (plus the lock). Once per trade.
- **Target** (`InpTakeProfitAtrFrac`, off at 0): a profit target as a fraction of the day's range. If
  `InpTakeProfitR` is also set, the nearer target counts.
- **Risk check** (`InpMaxRiskOverrun`, now 2.0; 0 = off): no trade if the smallest possible volume would risk
  more than 2 times your 0.5 %. This changes the trades compared with 1.2.0 on purpose.
- The bot now also writes `positions.tsv` (one row per finished trade). The collect command in step 11 copies it
  together with the other files.
- To test all years with a small account, set **Deposit** to `100000` in the tester (the first run ran out of
  money in 2022).

## Known limits
- The tester builds its ticks from 1-minute bars before 2026, and old bars carry a partly fixed spread.
- The real spread near the close and at the reopening can be wider than the tester's.
- "Volume" is the number of price changes in the minute, not traded contracts.
