# Your bot in the Strategy Tester (Mac) — Mt5BotCloseVolume 1.0.0

The bot trades your rule on 1-minute bars: volume spikes in the last 15 minutes of the
session → trade at the next session's open → stop buffer → exit before the next close.
It works in the Strategy Tester and on demo accounts only. Every number is a setting.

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
14. This result is for you: look at it in the tester. The collect command leaves it on
    your Mac, and please do not send me its screenshot. The months from December 2025 on
    are the part kept unseen for the final proof of any bot.

## Changing the rule
Tab **Inputs** in the tester. The main ones:

| Setting | Default | Meaning |
|---|---|---|
| InpWindowMinutes | 15 | How many last minutes of the session are checked |
| InpSpikeMult | 3.0 | A spike = a 1-minute candle with this many times the normal volume |
| InpMinSpikes | 1 | How many spike candles are needed |
| InpDirectionRule | DIR_SPIKE_NET | Direction from the spike candles (or biggest spike, or the move of the 15 minutes) |
| InpFollow | true | true = trade with the spikes; false = against them |
| InpConfirmMinutes | 0 | k > 0: wait k minutes after the open and trade only if price agrees |
| InpStopAtrMult | 0.5 | Stop buffer as a part of a normal day's range |
| InpTakeProfitR | 0 | Target in multiples of the stop (0 = none) |
| InpExitMinutesBeforeClose | 5 | Exit this many minutes before the close |
| InpRiskPercent | 0.5 | Risk per trade in percent of the balance |

Each new run overwrites the bot's result files, so run the collect command after a run
you want me to see.

## Known limits
- The tester builds its ticks from the 1-minute bars before 2026, and the spread stored in
  old bars is partly a fixed value. Real spreads at the open can be wider.
- "Volume" is the number of price changes, not traded contracts.
- The close time is learned from the day before; on a day with an early close the trade is
  closed at the next open instead.
