# Owner guide 2 — one Strategy Tester run with the test bot (Mac)

**Goal:** about 15 minutes. A small test bot opens and closes a position every 40 hours inside the
Strategy Tester, so that commission, overnight costs and fill prices can be measured and compared
with my own calculation.

**Safety:** `Mt5BotBench` refuses to start anywhere except the Strategy Tester. It cannot trade your
demo or any real account.

## Step 1 — Get, install and compile (5 min)

1. **GitHub Desktop** → Current Repository **Robertino** → **Fetch origin** → **Pull origin**.
2. Finder → `Documents/GitHub/Robertino/mt5_bot/export/mac` → double-click
   **`1_install_script_into_mt5.command`**. The last line should say the test bot was copied to
   1 place.
3. MetaTrader → **IDE**. In MetaEditor's Navigator open **Experts** (not Scripts) and double-click
   **Mt5BotBench.mq5**. Click **Compile**. The bottom panel must say **0 errors**. If it shows
   errors, send them to me and stop.

## Step 2 — Set up the Strategy Tester (5 min)

1. In MetaTrader: menu **View → Strategy Tester**. A panel opens at the bottom.
2. If it shows a page of large buttons, click **Single**.
3. On the **Settings** tab set:

| Field | Value |
|---|---|
| Expert | `Mt5BotBench` |
| Symbol | `EURUSD` |
| Timeframe (next to the symbol) | `H1` |
| Date | `Custom period`, from `2017.01.01` to `2018.12.31` |
| Forward | `No` |
| Delays | `Zero latency, ideal execution` |
| Modelling | `Every tick based on real ticks` |
| Deposit | `100000` `USD` |
| Leverage | `1:30` |
| Optimization | `Disabled` |

4. Click the **Inputs** tab of the tester. In the row **Lots**, double-click the value and type `1`.
   Leave the other rows.

The dates matter: the test must end in 2018. Later years belong to periods I must not see yet, and
the collect script will refuse to copy a run on later dates.

## Step 3 — Run it (2 to 10 min)

1. Click **Start** (bottom right of the tester panel).
2. A green progress bar runs. When it is finished, tabs such as **Backtest** and **Graph** appear.
3. Click the tester's **Journal** tab and take a screenshot of it for me. Scroll to the top of that
   journal first if you can: the first lines say whether real ticks were available.

## Step 4 — Send the result (2 min)

1. Finder → `mt5_bot/export/mac` → double-click **`3_collect_test_results.command`** (new, quick).
   Wait for **DONE**.
2. **GitHub Desktop** → **robertino-mt5-data** → Summary `bench EURUSD` → **Commit to main** →
   **Push origin**.
3. Send me the Journal screenshot and write "pushed".
