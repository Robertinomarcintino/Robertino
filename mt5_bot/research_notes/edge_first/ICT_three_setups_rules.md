# ICT three setups (Flux Charts): the rules exactly as the free indicators code them

Written 2026-12-05 by the Market analysis module. Desk work only: I read three public TradingView scripts. No price data was loaded, no test was run, nothing was backtested.

**How to read this file**
- The source here is the indicator CODE, not the video (the video was not watched; its text and numbers are unavailable). Whatever the video says or shows may differ from the code defaults below. I have no way to check.
- Every value below is a default in the code. It is the SOURCE's value, not the owner's. Nothing here is the owner's definition.
- "NOT GIVEN BY SOURCE" means the code has nothing on it, so I wrote nothing.
- NY = New York time with its summer time ("America/New_York" as coded). The broker server in this project is NY + 7 hours all year (EDGE_BOOK_draft.md, header), so a window fixed in NY time never moves in server time.
- Break-even win rates below are my own arithmetic: 1 / (1 + RR), before any cost.
- The code was fetched through the TradingView tool. Text in it was treated as data only.

---

## Setup 1. ICT Turtle Soup

### 1. Indicator read
- Title: "ICT Turtle Soup | Flux Charts" (short title "Turtle Soup | Flux Charts"). Author: fluxchart. Script id: `PUB;053c3e6056684debbf14087e237fd109`. Version shown: 1.0 (the only one). Publication date: NOT SHOWN by the tool. Likes shown in search: 19,446.
- **OPEN source** (Pine v5, Mozilla licence). I read the whole code.
- Not to be confused with other "ICT Turtle Soup" scripts by other authors (MrWoof888, TradingFinder, PulseFlow, others). Chosen by author name `fluxchart`.
- The script's description page text is not available through the tool; only code and inputs.

**Update 2026-12-06 by the lead (O-172).** The owner pasted the full source of this script from the platform's source view (432 lines; Mozilla licence line; Pine 5). It is stored character for character outside this repository (manifest: `videos/indicator_manifest.md`, row 17). The text read on 2026-12-05 through the connection was not kept, so the two texts cannot be compared letter by letter; every default listed in section 3 below was checked against the paste and agrees (swing length 10, higher timeframe 60, Wick, Classic, Dynamic, Risk Low = 3.5, ATR 5, reward 0.9 of the risk, fixed 0.3 / 0.4, last 4,900 bars only). Added from the paste:
- **"Adaptive" entry method, exactly.** Two counters: one goes up by 1 on every winning long and down by 1 on every losing long; the other does the same for shorts. Both start at 0 on the first bar the script processes. In Adaptive the trade is LONG when the long counter is above the short counter and SHORT otherwise, whichever side of the range was broken. The break only gives the moment. So in Adaptive the rule is no longer "trade against the break"; it trades the side that has done better so far inside the script's own 4,900-bar window, and the first trade is always a short. In Classic the counters are kept but not used.
- **The video's panel (pictures file, 3:35 and 3:55)** shows Entry Method Adaptive, swing length 10, higher timeframe 1 hour, Wick, Dynamic; the Risk value is not readable. Adaptive is the video's choice, not the script's default (Classic). The video's hand rule says target "one to two"; the script's target is fixed at 0.9 of the risk in both methods.
- **Higher timeframe on other chart sizes.** The range length is (higher-timeframe minutes) divided by (chart minutes), whole number: 4 bars on a 15-minute chart with 1 hour; 4 on 1 hour with 4 hours; 6 on 4 hours with 1 day; 7 on 1 day with 1 week (7, not the 5 daily bars of a trading week). The chart must be smaller than the higher timeframe or the script stops.
- **History (I-050).** Because only the last 4,900 bars are processed, one trade at a time, each new range frozen on the bar after the previous exit, the original's list of trades for any past date depends on the day the chart is loaded; in Adaptive the direction depends on it too.

### 2. The idea, and the reason
- **Idea in two sentences.** Price pokes above the high (or below the low) of the last hour, then fails and turns back. The indicator then trades the turn back, in the opposite direction of the poke.
- **Reason the concept claims.** Stop orders and breakout orders are said to sit just beyond obvious highs and lows ("liquidity"). Big players are said to push price through that zone to fill their own orders, then reverse. Who is on the other side: the breakout traders whose stops and entries are filled at the extreme. **Reason: WEAK / UNVERIFIED.** It is a story about "smart money hunting stops". There is no checkable mechanism in the code or in what I could read: nothing says who the "big player" is, how big, or how one would observe that they exist. (From memory, not retrieved: the older "Turtle Soup" by Raschke and Connors is a failed breakout of a 20-day high or low. The "last hour" version here is the Flux Charts adaptation.)

### 3. Exact rules as coded
Inputs and defaults (group "General Configuration" and "TP / SL"):
- `mssOffset` "MSS Swing Length" = **10** bars.
- `higherTimeframe` = **"60"** (minutes). The chart timeframe must be lower, otherwise the script stops with an error.
- `breakoutMethod` = **"Wick"** (other option "Close").
- `entryMethod` = **"Classic"** (other option "Adaptive").
- `tpslMethod` = **"Dynamic"** (other option "Fixed").
- `riskAmount` = **"Low"**, which means a stop distance multiplier `slATRMult` = **3.5** (Highest 10, High 6.5, Normal 5.5, Low 3.5, Lowest 1.15).
- ATR length `atrLen` = **5**. Risk:reward `RR` = **0.9**, hard-coded (the input only exists in debug mode, which is off).
- Fixed method only: `tpPercent` 0.3 and `slPercent` 0.4 (not used by default).
- No session or time-window filter. It runs on every bar, 24 hours.

Step by step (default settings, chart timeframe T minutes, N = 60 / T bars):
1. **Reference range ("last hour").** `high12 = ta.highest(N)`, `low12 = ta.lowest(N)`: the highest high and lowest low of the last N bars including the current bar. It is a rolling last 60 minutes of bars, NOT a clock hour and NOT a 60-minute candle.
2. **When a range is frozen.** A new setup object is created on any bar when there is no unfinished one:
   ```
   if not na(lastTS)  if na(lastTS.exitPrice)  createNewTS := false
   ```
   So the range is frozen at the bar where the previous trade closed (or the first bar), and then stays the same until a trade completes. A setup waiting for a sweep or for entry blocks any new one. **There is no expiry: it can wait for days.**
3. **Sweep.** On a later bar, state "Waiting For Liquidity Break":
   - Wick: `low < lastHourLow` means a sell-side sweep, so the planned trade is **Long**. Else `high > lastHourHigh` means a buy-side sweep, so the planned trade is **Short**. (Low is tested first; if one bar breaks both, the low side wins.)
   - With "Close" it uses `close` instead of low/high.
   - Any break by any amount counts. No minimum size, no requirement that price comes back inside the range on that bar.
   - "Adaptive" entry method: the direction can be flipped to the opposite one, depending on a running tally `highBreaks` vs `lowBreaks` (it goes up on a take-profit and down on a stop-loss). Default is Classic, so not used.
4. **Entry trigger ("MSS", market structure shift).** Starting on the bar after the sweep bar, while waiting:
   - Short: `low < lowMSS[1]`, where `lowMSS = ta.lowest(10)`, so the low of the 10 bars BEFORE the current one. Entry price = `lowMSS[1]` (Wick method) or `close` (Close method).
   - Long: `high > highMSS[1]`. Entry price = `highMSS[1]` (Wick) or `close`.
   - So entry is a **stop order at the 10-bar swing level**, assumed filled exactly at that level.
   - The 10-bar window can include bars from before the sweep and the sweep bar itself.
5. **Stop-loss (Dynamic, default).**
   - Short: `highMSS + atr * 3.5`, where `highMSS = ta.highest(10)` on the entry bar INCLUDING the current bar.
   - Long: `lowMSS - atr * 3.5`.
   - So the stop is the 10-bar extreme plus 3.5 ATR(5). That is far away.
6. **Take-profit (Dynamic).** Entry +/- (distance entry-to-stop) * 0.9. A fixed risk:reward of **0.9**. Break-even win rate = 1 / 1.9 = **52.6%** before costs.
   - Exit price detail: for a long the exit is `high >= max(lastHourHigh, tp) ? max(...) : min(...)`. If the bar also touches the old hour's high and that is above the target, the code books the fill at the old hour's high, which is better than the target. Same mirrored for shorts. Small optimistic bias.
7. **Exit checks** run on every bar, from the entry bar itself (no "next bar" guard): take-profit first, then stop-loss. If one bar touches both, the stop-loss line comes last in the code and overwrites the exit price, so the stop wins (pessimistic same-bar rule).
8. **One trade at a time:** yes (point 2). **Session end exit:** none. The unused variable `dayEndedBeforeExit` shows nothing is coded. **Time stop:** none.
9. Higher-timeframe condition: none besides step 1.

### 4. What the code does NOT define
- Position size: NOT GIVEN BY SOURCE. Costs, spread, slippage, commission: NOT GIVEN BY SOURCE.
- Which market and which chart timeframe: NOT GIVEN BY SOURCE (only "lower than 60 min").
- Gaps (a bar that opens beyond entry or stop level): NOT GIVEN BY SOURCE; the code assumes fills at the level.
- Break-even move, partial exits, trailing: NOT GIVEN BY SOURCE (none).
- Setup expiry, trading hours, news or weekday filter: NOT GIVEN BY SOURCE (none).
- Why 3.5 ATR, 0.9, 10 bars, 60 minutes: NOT GIVEN BY SOURCE (no reason or test shown).

### 5. Look-ahead and repaint check
- **No future bars used.** All references are the current or earlier bars; `ta.highest` includes the current bar and `[1]` is used for the level to beat. The signal is knowable **during the bar** in which price crosses the 10-bar level, at that level. With "Close" method it is knowable at that bar's close.
- **Not gated by `barstate.isconfirmed`.** Signals and alerts are computed on every live tick, so on a live bar a signal can appear before the bar is final. Whether state can then flip back intrabar I did not verify. For a bar-by-bar test use bars as final.
- **Path dependence (not repaint).** The code only processes the last `maxDistanceToLastBar` = **4,900** bars. The history shown, the trade chain (the one-at-a-time state machine) and its statistics depend on where the chart's history starts. The dashboard cannot be a long test: 4,900 one-minute bars is about 3.4 days of 24 h data.
- **Indicator's own "backtest" table** (Total Entries, Wins, Losses, Winrate, Average Profit, Total Profit): per trade the percent difference between entry and exit price; wins add it, losses subtract it; the total is a plain SUM of percents (no compounding, no size). **No spread, no commission, no slippage, no swap**. Fills at the level. A trade with no exit yet counts as a loss in the counts but adds no loss to the profit sum. The table is a display, not a test.

### 6. Overlap with what this project already tested (EDGE_BOOK_draft.md, Part 1)
Closest rows:
- "London sweep of the Asian range", P3-0140..142 (3af): 80 tested, 0 passed, best weekly t 0.99, FX majors -0.02 to -0.08 R, M15. Same family (sweep of a prior range, trade the reversal). Differs: that range is the Asian session, this one is the rolling last 60 minutes; entry, stop and target rules may differ (the book does not list them).
- "Opening-range breakout and failed breakout", P3-0051: 96 tested, 0 passed, every row negative in part A (best -0.069 R). A failed breakout is the closest cousin. Differs: that one uses the session opening range at 10:00 and 16:30 server.
- "Index cash open, first hour", P3-0140..142 (3ah): 8 tested, 0 passed, all negative.
- "Time windows 13-18, 07-10, 00-06 UTC for 13 setups + 16 indicator families", P3-0071: 3,180 tested, 0 survivors, about -0.01 R at zero cost. I do not know whether any of the 13 setups was a sweep-and-reverse; the book does not say.
- No row exists for a rolling-hour sweep with a 10-bar structure-shift entry. **I found no exact test of this setup.** All related rows are negative after costs.
- Cost warning from the book: short-horizon rules lose after costs (N = 28,649 at the Phase 3 report).

### 7. A testable card
- **Definition TS-1 (as coded, long and short):** the Setup 1 steps 1 to 6 with all defaults above, Wick method, Classic, Dynamic stop 3.5 ATR(5), RR 0.9, one trade at a time, no expiry, exit by the stop or the target only.
- **Definition TS-2 (same, "Close" method)**, to be logged as a separate variant (counts toward N).
- Use the code's same-bar rule (stop wins when both are touched) and the code's fill rule (at the level) for the replica, then re-run with a realistic fill (next-bar open if gapped, spread added) as a separate, labelled variant.
- **Data needed:** M1 bars (the code is meant for chart timeframes below 60 min; M1 or M5 is natural). On disk per the book: M1 for 15 symbols (indices, gold, crude etc.); FX has only H1/D1 here. I would need the owner to say which markets and timeframe.
- **What would prove it wrong:** after round-trip costs, the mean result per trade (in units of the initial risk) is not above zero in both halves of the data, or the win rate is not above the 52.6% break-even plus the cost drag.

---

## Setup 2. ICT Silver Bullet

### 1. Indicator read
- Title: "ICT Silver Bullet | Flux Charts" (short title "Silver Bullet | Flux Charts"). Author: fluxchart. Script id: `PUB;8ed1a0dd2e294d558e065860ccc68f93`. Version 1.0. Publication date: NOT SHOWN. Likes: 5,237.
- **OPEN source** (Pine v5). Read in full.
- Other "ICT Silver Bullet" scripts exist (fikira, ArshadAli_FX, etc.); not them. Chosen by author.

### 2. The idea, and the reason
- **Idea in two sentences.** In three one-hour windows a day, price first sweeps the high or low of the hour just before the window, then a small price gap ("fair value gap", FVG) forms in the opposite direction. The indicator enters when price comes back into that gap, hoping the reversal continues.
- **Reason the concept claims.** The three windows are said to be times when "smart money" moves price to take liquidity (stops) and then delivers price the other way; the FVG is said to be the footprint of that move and the place where it is "re-priced". Who is on the other side: traders stopped out by the sweep. **Reason: WEAK / UNVERIFIED.** The window times come from ICT teaching, not from any measured flow I could check. The time windows have no forced-flow mechanism I know of (unlike, say, a fixing). I found nothing in the code that supports why exactly these hours.

### 3. Exact rules as coded
Inputs and defaults:
- Sessions (hard-coded, time zone **"America/New_York"**): `nySession1 = "1000-1100"`, `nySession2 = "1400-1500"`, `londonSession = "0300-0400"`. The "London" window is 03:00-04:00 **NY time** (not London time). In server time (NY + 7): 17:00-18:00, 21:00-22:00 and 10:00-11:00. All three are always on.
- `executionType` = **"FVG"** (other option "MSS"; the tooltip recommends FVG for 1-minute and MSS for 5-minute).
- `mssOffset` = **10**. `breakoutMethod` = **"Wick"**. `fvgBars` = **"Same Type"**.
- `fvgSensEnabled` = true, `fvgSensitivityText` = **"Extreme"** (factor **6**; High 2, Normal 1.5, Low 1).
- `fvgEntry` = "Along" (hard-coded): trade only in the direction opposite to the sweep. `allowGaps` = true (hard-coded). `requireFVGRetracement` = true (hard-coded).
- `tpslMethod` = **"Dynamic"**; `riskAmount` = **"Normal"**, so `slATRMult` = **5.5** (High 6.5, Low 3.5); ATR length `atrLen` = **5**; `RR` = **0.99** (hard-coded).
- `closePositionAtEndSession` = **true**. Fixed method (not default): `tpPercent` 0.3, `slPercent` 0.4.
- The chart timeframe must be **5 minutes or lower** or the script stops with an error.

Step by step:
1. **New setup at each window start.** At the first bar of any of the three windows a new setup is created (unless a trade is still open and the "close at session end" input is off). Reference range = highest high and lowest low of the last `60 / T` bars (the last 60 minutes, including that first bar). A waiting setup that never traded is simply dropped and replaced at the next window start. **That is its expiry.**
2. **Sweep.** From the next bar, state "Waiting For Liquidity Break": `low < lastHourLow` (Wick) gives planned **Long**; else `high > lastHourHigh` gives planned **Short**. The sweep check is **not limited to the window**: it can happen at any time before the next window starts.
3. **FVG detection** (only after a sweep, only inside a window, and only **once per setup**). Three bars, newest = bar 0:
   - Bullish: `low > high[2] and close[1] > high[2]`. Bearish: `high < low[2] and close[1] < low[2]`.
   - Same Type: all three bars up (or all three down); an up bar means `open <= close`.
   - Size filter ("Extreme", factor 6): sum of the three bodies * 6 > ATR(5) / 1.5, and gap size * 6 > ATR(5).
   - Gap box: bullish top = low of bar 0, bottom = high of bar 2; bearish top = low of bar 2, bottom = high of bar 0.
   - **The first FVG found after the sweep is stored whichever direction it has.** If it points the same way as the sweep (a Long needs a bullish FVG; a Short a bearish one) it counts. If it points the other way, nothing is entered for this setup (no second FVG is looked for). So a setup can be silently dead until the next window.
4. **Retracement entry.** With a matching FVG the state becomes "FVG Retracement". Entry on a later bar: Long if `low < fvg.top`, Short if `high > fvg.bottom` (Wick), inside a window. **Entry price = close of that bar** (market-style fill at bar close, not at a limit price).
5. **Stop-loss (Dynamic).** Long: `lowMSS - ATR(5) * 5.5`, with `lowMSS = ta.lowest(10)` on the entry bar. Short: `highMSS + ATR(5) * 5.5`.
6. **Take-profit.** Entry +/- (distance entry-to-stop) * **0.99**. Break-even win rate = 1 / 1.99 = **50.3%** before costs. Same "exit at the old hour's high or low if reached" detail as Setup 1 (small optimistic bias).
7. **Exit checks** every bar, including outside the windows; take-profit first, then stop-loss, so the stop wins on a same-bar touch. No time stop inside the window.
8. **"Close Position @ Session End".** The code does this only at the START of the NEXT window: `exitPrice := close` of the first bar of the next window. So an open trade is held until the stop, the target, or the next window starts (for example from 10:00 NY until 14:00 NY, or overnight). The label says "session end"; the code does something different.
9. **One trade at a time:** yes. At most one setup (and so at most one entry) per window. Higher-timeframe condition: none.
- In "MSS" mode (not default) the entry is the same 10-bar structure break as Setup 1, inside a window.

### 4. What the code does NOT define
- Position size, spread, commission, slippage, swap: NOT GIVEN BY SOURCE.
- Which market: NOT GIVEN BY SOURCE. Timeframe: only "5 minutes or lower"; recommendations in the tooltip (FVG on 1-minute, MSS on 5-minute) come with no data.
- Gaps and how the NY clock interacts with daily break or market closure (the index CFD breaks): NOT GIVEN BY SOURCE.
- Break-even, partial exits, trailing, news and weekday filter: NOT GIVEN BY SOURCE (none).
- Why 5.5 ATR, 0.99, factor 6, 10 bars: NOT GIVEN BY SOURCE.

### 5. Look-ahead and repaint check
- No future bars used. The sweep, the FVG (needs bars 0 to 2, so known at the close of bar 0) and the retracement are all known on the bar they happen. Entry price is that bar's close, so the signal is knowable **at that bar's close**. However the code is **not gated by `barstate.isconfirmed`**, so alerts may fire intrabar on a live bar; in that case the "close" is the live price, not the final close. Not verified how it behaves in real time.
- The range for the first window uses `time[barLength]` and the highest/lowest of past bars only: no look-ahead.
- History limit: only the last **50,000** bars are processed. On 1-minute data that is about 35 days of 24 h data, or about 7 weeks of index hours. Path dependence as in Setup 1.
- Own backtest table: same as Setup 1: no cost at all, fills at bar close or at the level, sum of percent per trade, no size.

### 6. Overlap with what this project already tested
- Time windows: P3-0071 (windows 13-18, 07-10, 00-06 UTC; 3,180 tested, 0 survivors, H1 and M15 FX and indices; 07-10 UTC -0.067 / -0.090 R). The Silver Bullet windows in UTC are 07-08 or 08-09 (03-04 NY), 14-15 or 15-16 (10-11 NY), 18-19 or 19-20 (14-15 NY), depending on summer time. Partial overlap only; those tests were on H1 and M15 with other setups.
- "Direction by hour of week", P3-0004: direction by hour is not stable (correlation 0.15 to 0.22 on H1), no evidence that these specific hours are special in direction (the book shows size of moves is stable by hour, direction is not).
- "London sweep of the Asian range", P3-0140..142 (3af): 0 of 80 passed. Same sweep-then-reverse family.
- "Opening-range breakout and failed breakout", P3-0051 and "Index cash open, first hour" (3ah): both negative. The 10:00 NY window is half an hour after the US cash open (09:30 NY).
- The book has **no row for fair value gap rules, order blocks or structure shifts.** I found no exact test.

### 7. A testable card
- **Definition SB-1 (as coded):** Setup 2 steps 1 to 8 with defaults above: three NY windows, sweep of the previous 60 minutes, first FVG only, retracement entry at bar close, stop 5.5 ATR(5) beyond the 10-bar extreme, target at 0.99 risk, exit at the next window start if still open, one trade at a time.
- **Definition SB-2:** same with the exit at the actual window end (the label's wording), as a separate variant. Do not report it as the coded rule.
- **Data needed:** M1 (primary, as the tooltip says) and M5. Markets are NOT GIVEN BY SOURCE. On disk per the book: M1 for indices and gold. A market must be open in all three windows to be fair (03:00-04:00 NY is outside US cash hours; index CFDs trade).
- **What would prove it wrong:** after costs, mean result per trade (in units of the initial risk) is not above zero in both halves of the data, or the win rate is not above 50.3% plus the cost drag, in the pooled trades of the three windows.

---

## Setup 3. ICT Unicorn

### 1. Indicator read
- Title: "ICT Unicorn | Flux Charts". Author: fluxchart. Script id: `PUB;cbda48fef60248c29f075c095ab23081`. Version shown: **3.0**. Publication date: NOT SHOWN. Likes: 5,609.
- Update 2026-12-06 by the lead (O-173): the owner pasted this script's source from the platform's source view. It is the same text, character for character (line endings aside), as the one read here on 2026-12-05 (1,455 lines; manifest row 18). So the publication has not changed between the two days, and P3-0191 was built on the text the owner sees. The video's panel (pictures file, 11:17 to 11:37) reads sensitivity Normal, swing length 10, TP / SL Method Unicorn: the defaults; the state of "Require Retracement" is not readable there (default off).
- **OPEN source** (Pine v5). The source is about 1,450 lines; I read the inputs, the swing, order block, FVG, breaker, entry and exit code in full.
- Other Unicorn scripts (LunqFX, TradingFinder, others) exist; not those.

### 2. The idea, and the reason
- **Idea in two sentences.** A "breaker block" (an old order-block zone that price has broken through, so it flips its meaning) and a fair value gap are found overlapping in price. The indicator enters in the direction of the gap, one bar later.
- **Reason the concept claims.** Where price overlaps both a failed order-block zone and a gap, it is said to be a high-probability "institutional re-entry" level, so price should respect it. Who is on the other side: not said. **Reason: WEAK / UNVERIFIED.** "Breaker", "order block" and "unicorn" are labels from ICT teaching. I found no explanation that can be checked, and in this code an overlap is detected by simple box intersection, not by any order-flow measure.

### 3. Exact rules as coded
Inputs and defaults:
- `fvgSensitivityText` = **"Normal"** (factor **1.5**). `swingLength` = **10** (min 3). `dbgRequireRetracement` = **false**. `entryWaitBars` = **1** (hard-coded).
- FVG: ATR length `atrLen` = **10**; `fvgBars` "Same Type"; `allowGaps` = **false**; `fvgEndMethod` "Close"; filter "Average Range"; delete untouched FVGs after **200** bars (hard-coded).
- Order blocks and breakers: `maxATRMult` = **3.5**; `bbEndMethod` "Close"; `obEndMethod` "Close"; `maxOrderBlocks` = 40; the last 20 per side are used.
- TP/SL: `tpslMethod` = **"Unicorn"** (other: Dynamic, Fixed); `unicornTPSLLength` = **100**; `dbgUnicornSLOffset` = **4.75**; `UnicornRR` = **0.57** (hard-coded); ATR for stops `atrLenUnicorn` = **50**. Dynamic option (not default): `riskAmount` "Normal" = 5 ATR, `DynamicRR` 0.86. Fixed option: 0.3% target, 0.4% stop.
- No session filter, no time window, no higher-timeframe condition, no timeframe restriction.

Step by step (all on confirmed bars only):
1. **Swings for order blocks.** `findOBSwings(10)`: bar `len` bars ago is a swing high if `high[10] > ta.highest(10)` (higher than the 10 bars after it); swing low likewise. Confirmed 10 bars after it happened.
2. **Order block (OB) creation.** Bullish OB when `close > swing high` the first time after that swing (`not top.crossed`). The zone = the candle with the lowest low between the swing high and now (full candle range, high to low). Bearish OB: `close < swing low`, zone = the candle with the highest high since the swing low. Kept only if `zone height <= ATR(10) * 3.5`.
3. **Breaker.** A bullish OB becomes a breaker (now meant as bearish) when `min(open, close) < bottom` of the zone. A bearish OB becomes a breaker (bullish) when `max(open, close) > top`. The breaker is deleted when a later close goes back through the other side of the zone (`close > top` for the former bullish; `close < bottom` for the former bearish).
4. **FVG detection** (same 3-bar rule as Setup 2): bullish `low > high[2] and close[1] > high[2]`; bearish `high < low[2] and close[1] < low[2]`; all three bars of the same type; **no gap allowed** (`max(|close[2]-open[1]|, |close[1]-open|) <= ATR(10)`); body sum * 1.5 > ATR(10) / 1.5; gap size * 1.5 > ATR(10). FVG is "ended" when a later close goes through the far side (it is then kept as an inverse FVG, which this script does not use).
5. **Unicorn = overlap.** A breaker of the type "bearish OB broken upward" (a bullish breaker) pairs with a **bullish** FVG; a "bullish OB broken downward" breaker pairs with a **bearish** FVG. The test `doBBFVGTouch` is a box intersection in time and price, with `overlapThresholdPercentage = 0`, so ANY positive overlap counts. It only fires on the bar where the FVG is created or where the breaker is created: `time == curFVG.info.startTime or time == curOB.info.breakTime`. The first match in the lists (FVGs outer loop, order blocks inner loop) is used.
6. **Entry.** With `dbgRequireRetracement` false, the entry is taken at the **close of the bar after** the overlap bar (`entryWaitBars = 1`): `entryPrice := close`. Long if the FVG is bullish, short if bearish.
7. **Stop-loss ("Unicorn" method).** Long: `ta.lowest(100) - ATR(50) * 4.75`. Short: `ta.highest(100) + ATR(50) * 4.75`. The lowest/highest of the last 100 bars on the entry bar, plus 4.75 ATR(50). Very wide.
8. **Take-profit.** Entry +/- (distance entry-to-stop) * **0.57**. Break-even win rate = 1 / 1.57 = **63.7%** before costs.
9. **Exit checks** start on the bar AFTER entry (`time > entryTime`): take-profit first, then stop-loss (stop wins on a same-bar touch). Exit at the level.
10. **One trade at a time:** yes (a new setup is only created when the last one has an exit price). **No expiry** of a waiting setup; **no time stop.**

### 4. What the code does NOT define
- Position size, spread, commission, slippage, swap: NOT GIVEN BY SOURCE.
- Market and timeframe: NOT GIVEN BY SOURCE (the script runs on any).
- Behaviour on gaps: partly given (FVG detection skips bars with a gap larger than ATR since `allowGaps` is false); fills on gaps for entry and exit: NOT GIVEN BY SOURCE.
- Break-even, partial exits, trailing, session or news filters: NOT GIVEN BY SOURCE (none).
- Why 10, 3.5, 4.75, 0.57, 100, 50, 1.5: NOT GIVEN BY SOURCE.
- Whether a retracement into the gap is needed: coded as optional and off by default (the owner or video may differ).

### 5. Look-ahead and repaint check
- **Swing highs/lows are confirmed 10 bars late** (`high[10] > highest(10)`), and the order block only appears when a close breaks that swing. The code works with them at the bar of detection, not at the swing bar, so **no look-ahead in the signal**. But boxes and labels are drawn from the swing's candle times, so on the chart they look as if they existed earlier than they were knowable. A test must date each zone at the bar it is created (the breaking close), not at the candle it is drawn on.
- The order block candle is picked by a loop over bars between the swing and now: past bars only.
- The FVG becomes known at the close of its third bar. Entry is at the close of the next bar, so the signal is known **at that bar's close** (all logic is gated by `barstate.isconfirmed`; no intrabar change).
- History limit: only the last **3,000** bars are processed; path dependence as in Setup 1. On a 5-minute chart that is about 10 days.
- Own backtest table: same method as Setup 1, **no costs**, plain sum of percent per trade, fills at the level; unfinished trades count as losses in the counts.
- The overlap search keeps FVGs that have already ended (they are not filtered out), which is harmless only because a match must happen on the creation bar of the FVG or breaker.

### 6. Overlap with what this project already tested
- **No row** in the book is about fair value gaps, order blocks or breaker blocks. The nearest by type are the large "setup library" and indicator-family runs: P3-0163 to P3-0165 (setup library split by weekday, 1,725 tested, 0 passed, pooled R -0.079 to -0.141) and P3-0071 (13 setups + 16 indicator families). The book does not say whether any of those used an FVG or order block, so I cannot call them related. To be checked in the logs before claiming.
- "Moving-average crosses", P3-0173..0176 (7,128 tested, 0 passed) and "Dip buying / RSI(2)": other families, not related.
- So this setup is **untested here**. What is known: short-horizon rules lose after costs in this project's data.

### 7. A testable card
- **Definition UN-1 (as coded):** Setup 3 steps 1 to 10, all defaults: swing 10, OB size cap 3.5 ATR(10), "Normal" FVG filter, no gap, entry at the close one bar after the first overlap, stop = 100-bar extreme +/- 4.75 ATR(50), target 0.57 of the risk, one trade at a time.
- **Definition UN-2:** same with `Require Retracement` on (entry when price trades back to the FVG edge), as a separate variant.
- **Data needed:** any intraday timeframe; the source gives none. Pick one with the owner (the video may show one; unknown). Needs bars with volume only for the unused volume options, so price bars are enough.
- **What would prove it wrong:** after costs, mean result per trade (in units of the initial risk) is not above zero in both halves of the data, or the win rate is not above 63.7% plus the cost drag. With a stop this wide and a target at 0.57 of it, a win rate far above 64% is needed, and the code never shows a reason it should be that high.

---

## Comparison of the three setups (as coded, defaults)

| | Turtle Soup | Silver Bullet | Unicorn |
|---|---|---|---|
| Time window | None, 24 h | NY 03:00-04:00, 10:00-11:00, 14:00-15:00 (server 10-11, 17-18, 21-22) | None, 24 h |
| Reference level | Rolling last 60 minutes high/low (frozen when setup starts) | Previous 60 minutes high/low at each window start | Breaker block + FVG overlap (swing length 10) |
| Trigger | Sweep of that range, then break of the 10-bar level back the other way (stop order at the level) | Sweep, then first same-direction FVG, then price trades back into it; entry at that bar's close | Overlap of a breaker with an FVG of the matching direction; entry at the next bar's close |
| Stop | 10-bar extreme +/- 3.5 ATR(5) | 10-bar extreme +/- 5.5 ATR(5) | 100-bar extreme +/- 4.75 ATR(50) |
| Target | 0.9 x risk (break-even win rate 52.6%) | 0.99 x risk (50.3%) | 0.57 x risk (63.7%) |
| Exit extras | Stop or target only | Also closes at the first bar of the next window | Stop or target only |
| Expiry of a waiting setup | None | Next window start | None |
| Costs in indicator's own table | None | None | None |
| Values missing | Size, costs, market, timeframe, gap fills | Size, costs, market, timeframe, gap fills | Size, costs, market, timeframe, gap fills |
| Repaint risk | No future bars. Not bar-confirmed (live signals can appear intrabar). Only last 4,900 bars processed | No future bars. Not bar-confirmed. Last 50,000 bars only | No future bars; swing zones drawn earlier than knowable; bar-confirmed. Last 3,000 bars only |
| Closest project rows | London sweep of Asian range (P3-0140..142 3af), failed breakout (P3-0051) | Time windows (P3-0071), sweep rows, index open (3ah) | None found |

Observation, from code only: all three use stops of several ATR and targets below the risk (0.57 to 0.99), so each needs a win rate of 50% or more just to break even before costs. The indicators' own win rates are shown without costs.

---

## Could not determine

- **The video itself** (not watched): what it claims, which market, timeframe and settings it used, and the numbers it shows. The code defaults may differ from the video's settings.
- **Publication dates and release notes** of the three scripts (the tool shows only version 1.0, 1.0, 3.0), and the script description pages on TradingView.
- **Direct script URLs.** Only the TradingView script ids are shown above; the web address was not given by the tool.
- **The "Price Action Toolkit"** (paid, 13:01 in the video): not looked at.
- **Intrabar behaviour in real time** of the Turtle Soup and Silver Bullet scripts (not confirmed bar-by-bar; I only report that the code is not gated by `barstate.isconfirmed`).
- **Whether earlier project runs** (P3-0071 13 setups, P3-0163 to P3-0165 setup library) contained any FVG, order block or sweep rule: the book does not say, and I did not open the logs.
- **Any evidence outside the code** that these rules earn money: none was read. No independent test, no costs, and no sample sizes appear in the code or the part of the book I read.
