# The DEV-2 robot in the Strategy Tester (Mac) — Mt5BotDev2

## What the robot does
USDJPY, 1-hour candles, buys only, one trade at a time.
- **Buy** at the close of the candle (in practice: the first price of the next candle) where a fast smoothed price line crosses above a slower one
  (Nadaraya-Watson kernel lines, bandwidth 14 and 16).
- **Stop** 1.5 x the average candle range (ATR 14) below the entry.
- When the price has gone **1 R** in favour (R = the stop distance), the stop moves to **entry + 0.5 R**,
  so a trade that turns back closes with a small profit (unless the price jumps below the stop, e.g. after a weekend).
- **Exit** at the close of the candle where the fast line crosses back below the slow one.
- Risk 0.5 % of the balance per trade. No new trades when the candle closes at midnight (Monday to Friday)
  or at 23:00 on Friday (wide spreads at those hours).

Every value is mine (under your "free hands"), not yours. It works in the Strategy Tester and on demo accounts only.

## Install and compile (once)
1. **GitHub Desktop** → repository **Robertino** → **Fetch origin** → **Pull origin**
   (branch `claude/gallant-thompson-np72e0`).
2. Finder → Documents → GitHub → Robertino → mt5_bot → export → mac →
   double-click `13_install_dev2_bot.command`. It ends with `DONE`.
3. MetaTrader 5 → press **F4** (MetaEditor) → left list **Experts** → double-click
   `Mt5BotDev2.mq5` → press **F7** (Compile).
   The bottom line must say `0 errors`. If not: copy the error lines as text, send them, stop.
4. Back in MetaTrader: Navigator → right-click **Expert Advisors** → **Refresh**.

## Run 1: the years I can check trade by trade
5. MetaTrader → **View → Strategy Tester** (Ctrl+R).
6. Expert: `Mt5BotDev2`. Symbol: `USDJPY`. Timeframe: `H1`.
7. Date: Custom period, from `2019.12.01` to `2025.11.30`.
8. Modelling: `Every tick based on real ticks`. Deposit `10000` USD. Leverage `1:30`.
   Optimization: Disabled.
9. Tab **Inputs**: leave everything as it is. Click **Start**.
10. When it has finished, look at the tabs **Backtest** and **Graph**.
11. Finder, same folder as in step 2: double-click `14_collect_dev2_journal.command`.
    Then GitHub Desktop → `robertino-mt5-data` → Summary `dev2 test usdjpy` →
    **Commit to main** → **Push origin**.
12. Send me a screenshot of the Backtest tab.

I then compare every trade of the robot with my research engine's trades for the same years.

## Please do NOT run dates from 1 December 2025 on yet
Those months are the one-time final test for the whole project. I will ask you separately, with exact steps,
when everything else is checked. The collect command refuses to copy any run that includes them.

## The settings (tab Inputs)
| Setting | Now | What it means |
|---|---|---|
| InpBandwidth / InpLag | 16 / 2 | Slow line bandwidth 16, fast line 16 - 2 = 14 |
| InpRelWeight / InpStartBar | 8 / 25 | Shape and length (27 candles) of the smoothing |
| InpAtrLen / InpStopMult | 14 / 1.5 | Stop distance = 1.5 x ATR(14) |
| InpTriggerR / InpLockR | 1.0 / 0.5 | After +1 R the stop goes to entry + 0.5 R |
| InpRiskPercent | 0.5 | Risk per trade in % of the balance |
| InpBlockMidnight / InpBlockFriday23 | true / true | No entries at those candle closes |
| InpAllowRealAccount | false | The robot refuses a real-money account unless you set this to true yourself |

Change nothing for Run 1: the comparison needs the settings exactly as they are.
