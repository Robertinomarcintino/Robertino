# Owner indicators: what each script computes and when each output is known

Date: 2026-12-03

Status: reading note. Describes source code supplied by the owner; no market data was used; nothing here is a test result.

## Reading conventions and caveats

- Source: eight Pine Script files in one text file (line numbers below refer to that file). The supplied text has lost all indentation, so block nesting was inferred from the logic. Where nesting changes the meaning I say so (Money Flow Profile line 872 to 876; Market Sessions line 1047).
- Each script's licence header sits directly above its `//@version` line, so the owner's line ranges are off by a few lines.
- "Known on bar t" means computable from closed bars up to and including t. "Drawn at" is where the chart puts the object.
- No script uses lower-timeframe data. Vendor backtest claims in comments (script 8, lines 2646 to 2650) were not verified and are not used.
- Two imported libraries in the %R script (lines 1291, 1569) are not supplied; `ta.ma` for uncommon smoothing types is undetermined. Default EMA is assumed ordinary.

## Authors and licence lines (as stated in headers)

| # | Script | Author | Licence line |
|---|---|---|---|
| 1 | Smart Money Concepts | LuxAlgo (line 2) | CC BY-NC-SA 4.0 (line 1) |
| 2 | Money Flow Profile | LuxAlgo (line 710) | CC BY-NC-SA 4.0 (line 709) |
| 3 | Market Sessions | LeviathanCapital (line 939) | Mozilla Public License 2.0 (line 938) |
| 4 | %R Trend Exhaustion | upslidedown (line 1283) | none stated in the supplied text |
| 5 | ATR Fibonacci Trend Envelopes | BigBeluga (line 1590) | CC BY-NC-SA 4.0 (lines 1588 to 1589) |
| 6 | Chandelier Exit | Alex Orekhov (everget) (line 1730) | GPL-3.0 (line 1731) |
| 7 | Adaptive Trend Matrix | Uptrick (line 1774) | CC BY-SA 4.0 (lines 1772 to 1773) |
| 8 | All-in-One Toolkit | TradeIQ (line 2645; signal engine credited to QuantNomad's UT Bot) | Mozilla Public License 2.0 (line 2643) |

Several licences are non-commercial or share-alike. The feature definitions below are re-statements in plain words, not code, and any implementation should be written from these definitions.

---

## 1. Smart Money Concepts (LuxAlgo), lines 1 to 708

### A. What it computes

**Pivot rule ("leg", lines 305 to 325, 364 to 403).** For a size `n`, a bar `n` bars back is a new pivot high when its high exceeds the highest high of the most recent `n` bars (line 307, window excludes the candidate itself), and a pivot low when its low is below the lowest low of the most recent `n` bars (line 308). A leg state flips between bearish (0) and bullish (1); a pivot is recorded only on the flip. There is no left-side requirement, unlike `ta.pivothigh`. Consequence: the pivot high is the first bar after a low pivot that beats the following `n` bars. A later, higher high does not replace it; it simply breaks it. Sizes: swing 50 (line 80), internal 5 (line 661), equal highs/lows 3 (line 93).

**BOS / CHoCH (lines 481 to 525).** Break up when `close` crosses above the latest unbroken pivot high (`ta.crossover`), break down when `close` crosses below the latest unbroken pivot low. Each pivot can be broken once. Tag = CHoCH if the previous break was in the opposite direction, else BOS. The state `swingTrend.bias` / `internalTrend.bias` = direction of the last break. Internal breaks additionally require the internal level to differ from the swing level (line 491). The confluence filter (candle-shape test, line 485) is off by default.

**Trailing extremes (lines 603 to 607, 397 to 401).** `trailing.top` = highest high since the last confirmed swing-high pivot, reset to the pivot's price at each new swing-high confirmation (so it can fall). `trailing.bottom` is the mirror. Labelled "Strong High" if swing bias is bearish, else "Weak High"; "Strong Low" if bias is bullish (lines 619, 623).

**Premium / discount (lines 641 to 645, off by default).** Premium = top 5% of [bottom, top]; discount = bottom 5%; equilibrium = 47.5% to 52.5%, mid = average of top and bottom.

**Order blocks (lines 446 to 460, 423 to 440).** At a break, take the bars from the broken pivot's bar to the bar before the break. Bullish break: the bar with the lowest "parsed low"; bearish break: the bar with the highest "parsed high". Parsing swaps high and low on any bar whose range is at least twice ATR(200) (lines 289 to 293; the alternative filter is cumulative mean true range). The block is the parsed high/low of that bar. Deleted when high (bearish block) or low (bullish block) trades through it (default High/Low mitigation, line 87). Internal blocks on, five shown; swing blocks off.

**Equal highs / lows (lines 372, 389).** When a 3-bar pivot high lies within 0.1 x ATR(200) of the previous 3-bar pivot high, EQH is drawn between them. Same for EQL.

**FVG (lines 544 to 556, off).** Bullish: current low above the high two bars ago, previous close above it, previous body above twice the running mean body.

**Previous D/W/M high/low (lines 571 to 596, off).** Previous completed higher-timeframe bar's high and low, drawn to the right edge.

### B. When each output is known

| Output | Known on | Drawn at | Notes |
|---|---|---|---|
| Swing pivot | pivot bar + 50 | pivot bar (labels line 386, 403, off by default) | internal +5, equal +3 |
| BOS / CHoCH | close of the breaking bar, after the pivot is confirmed | line starts at the pivot bar, label at mid-point (lines 418 to 419) | no `isconfirmed`; on a live bar a cross on a forming close can appear and vanish |
| Order block | breaking bar | the extreme bar (earlier) | removed later when mitigated; boxes drawn only at last bar (lines 674 to 678) |
| EQH/EQL | second pivot + 3 | between the two pivots | threshold uses ATR(200) of the current bar |
| Trailing top/bottom | each bar close | last bar only | reset at confirmation, 50 bars after the pivot |
| FVG, chart timeframe (default `''`) | close of the third bar | box starts at the middle bar | the `low[0]` test is only final at close |
| FVG, higher timeframe chosen | see below | | |
| Previous D/W/M levels | see below | last bar only | |

`request.security` calls:
- Line 545 (FVG): timeframe = input (default chart), expression `[close[1], open[1], time[1], high[0], low[0], time[0], high[2], low[2]]`, `lookahead_on`. `[1]` and `[2]` terms are safe. `high[0]`, `low[0]` are not offset: with a higher timeframe chosen this is true look-ahead on history (the finished higher-timeframe bar's low is used on its first chart bar) and the unfinished bar in real time. With the default it is the chart timeframe and harmless.
- Line 572 (levels): timeframe `D`/`W`/`M`, expression `[high[1], low[1], time[1], time]`, `lookahead_on`. Offset by `[1]`: safe (previous closed bar). It is only evaluated at the last confirmed historical bar and on each new real-time bar (line 682), so there is no historical series. On a daily chart with D selected, line 573 uses the current bar's high/low, not the previous one (differs from the label "P D H").

Volume: not used. Lower-timeframe data: none.

### C. Verdicts

| Output | Verdict |
|---|---|
| Swing pivots, BOS/CHoCH, trend bias | CAUSAL WITH DELAY (pivot delay = size, 50 / 5 / 3 bars; break known at close) |
| Trailing top/bottom, premium/discount, strong/weak | CAUSAL WITH DELAY (anchors confirmed 50 bars late); drawn at last bar only |
| Order blocks | CAUSAL WITH DELAY from the break; display REPAINTS (mitigated blocks vanish, only survivors are shown at the end) |
| EQH / EQL | CAUSAL WITH DELAY (3 bars) |
| FVG on chart timeframe | CAUSAL AS IS (close of third bar) |
| FVG on a higher timeframe | REPAINTS (history uses the finished higher-timeframe bar; real time uses the unfinished one) |
| Previous D/W/M high/low | CAUSAL AS IS as a definition; no history drawn. Day boundary follows the TradingView symbol session, not the MT5 server day |

### D. Candidate features (closed bars only)

1. **Swing-structure state (trend/reversal-swing).** +1/-1 = direction of the last close-through of the latest unbroken swing pivot, pivot size 50, known 50 bars after the pivot; flag CHoCH if the direction changed. Same with size 5 (internal), delay 5.
2. **Swing-anchored range location (location).** `(close - B) / (T - B)` where T = highest high since the last confirmed swing-high pivot (reset to the pivot price at confirmation), B the mirror, size 50. Bands: above 0.95, 0.525 to 0.95, 0.475 to 0.525, 0.05 to 0.475, below 0.05.
3. **Equal-level clusters (location/direction-target).** Level = the later of two consecutive 3-bar pivot highs (lows) within 0.1 x ATR(200) of each other; known 3 bars after the second; feature = signed distance from close in ATR while the level is not exceeded.
4. **Previous day / week high and low (day-week-session level).** From completed D1 / W1 bars computed from our own bars with an explicit session boundary; distance in ATR.

### E. Overlap with the project

Swing state: variant of the 5-bar-swing higher-timeframe structure (different pivot rule, close-break, longer sizes). Range location: variant of the 60-bar range bands. Order blocks, FVG, sweeps: same as already tested. Equal-level clusters: new. Previous day/week levels: variant of the previous higher-timeframe low touch.

---

## 2. Money Flow Profile (LuxAlgo), lines 711 to 937

### A. What it computes

A volume profile over the last `N` bars (default 200, rows 25; `rpLN` is reduced by one at line 719 so 200 bars are used including the live bar). Window high `H` and low `L` come from those bars; row height = (H - L) / 25. Each bar's volume is spread uniformly across its high-low range into the rows it overlaps (lines 852 to 865). Source "Volume" uses `volume`; "Money Flow" multiplies by the row mid-price. Sentiment: a bar is bullish if close > open (default) or if (close - low) > (high - close); the profile of bullish volume gives `bull`, net = bull - (total - bull) = `2*bull - total` per row (line 884).

Outputs: row bars; high-traded rows (row volume above 53% of the maximum), low-traded rows (below 37%) (lines 908, 729, 732); Point of Control = first row with the maximum total (line 880), drawn as a zone from window start to last bar ("Last(Zone)" default) or as a developing line (lines 872 to 878); consolidation zones (rows above 25% of max, off); highest-sentiment row = row with maximum absolute net (lines 883 to 885, 918 to 920).

### B. When each output is known

Everything is computed under `if barstate.islast` (line 840). There is no historical series at all; only the last bar carries a profile. On the live bar the window includes the forming bar, so values change with every tick. The "Developing" POC (lines 872 to 876; I read these as inside the bar loop from line 850) steps through the window oldest to newest, but uses the row grid fixed by the whole window's final high and low, so even that is not what was known at each bar. Tick volume works in principle (any non-zero volume, line 840) but spreading tick counts uniformly over the bar's range is an assumption of the script. The row loop steps a float (line 852); whether float rounding can lose or add a row was not determined.

Recomputing causally requires, for every closed bar `t`, taking bars `t-199..t`, computing H and L, building the grid, spreading each bar's volume and taking the maximum row. Cost is trivial.

### C. Verdicts

| Output | Verdict |
|---|---|
| Profile rows, POC, nodes, sentiment | REPAINTS as drawn (last bar only, includes the unfinished bar). Definition is CAUSAL AS IS if recomputed per closed bar with the grid from that bar's own window |
| Developing POC | REPAINTS (grid from the final window) |

### D. Candidate features

1. **POC distance (location).** `(close - POC) / ATR(14)`, POC = mid of the row with maximum tick volume over the last 200 closed bars, 25 rows, uniform spread.
2. **Volume above vs below (location).** Share of window volume in rows above the close.
3. **Nearest low-volume node (direction-target).** Distance in ATR from close to the nearest row with volume below 37% of the maximum, above and below.
4. **Net sentiment at close row (location).** `(2*bull - total) / total` for the row containing the close.

### E. Overlap

Volume profile / POC is listed as not tested: all new (tick volume as input).

---

## 3. Market Sessions (LeviathanCapital), lines 940 to 1282

### A. What it computes

Session boxes from fixed UTC windows (inputs, defaults; line 946 and following): Tokyo 00:00 to 09:00, London 07:00 to 16:00, New York 13:00 to 22:00, Sydney 21:00 to 06:00 (off). Membership is `time(timeframe.period, session, "UTC")` non-na (lines 1007 to 1014); intraday charts only (line 1021). The session string appends days `:123456` when weekends are hidden (lines 984 to 987), which by TradingView's numbering (1 = Sunday) drops Saturday only. I did not verify the numbering here.

Per session: on its first bar, high, low and open are initialised from that bar; on later bars high = running max, low = running min (lines 1030 to 1058, 1083 and following); the open/close line goes from the session open price to the current close; optional half level = (high + low) / 2; optional range in pips or percent. The variables keep the last completed session's values until the next session starts. The `else if` chain at line 1047 attaches to the `if SydneyStart` block as written, which still works because the later block updates each session again.

### B. When each output is known

- Session open: known at the open of its first bar.
- Session high/low: running, final only at the last bar of the session. The box and label show the finished range on the chart, but in real time they develop.
- Session membership uses the bar's open time. On H4 a bar starting at 08:00 counts as Tokyo although it runs to 12:00; D1 is excluded.
- Windows are fixed in UTC and do not move with daylight saving, so they drift against real London opening hours across the year. Broker server time must be converted explicitly.
- Tokyo (to 09:00) overlaps London (from 07:00). A "range before London" must be cut at 07:00, not at the end of the Tokyo box.
- `request.security`: none. Volume: none. Alert labels at lines 1275 to 1282 are inconsistent with their code (the "New Low" conditions test `low > session low`, and the "New High" conditions compare against a value already updated with the current high); nothing here depends on them. Candle colouring for Sydney uses the New York flag (line 1247); display only.

### C. Verdicts

| Output | Verdict |
|---|---|
| Session open, completed session high/low/mid | CAUSAL AS IS (final at session end) |
| Running session high/low while in session | CAUSAL AS IS as a running value |
| Box/labels | display only |

### D. Candidate features

1. **Asian range (day-week-session level).** High, low, width in ATR of bars 00:00 to 07:00 UTC; known at 07:00.
2. **Location versus Asian range (location).** `(close - low) / (high - low)` from 07:00 on; also distance to each edge in ATR.
3. **Prior-session range (day-week-session level).** High/low/mid of the previous completed session window (Tokyo, London, New York), distance in ATR.
4. **Session-open distance (location).** `(close - open of current session) / ATR`.
5. **London sweep of the Asian range (reversal-swing).** First close back inside the Asian range after a bar broke above or below it, with the break-bar extreme as reference.

### E. Overlap

Time windows and opening-range breakout were tested; session-range models (Asian range then London) were not. Features 1, 2, 3, 5 are new; feature 4 is a variant of the opening-range idea.

---

## 4. %R Trend Exhaustion (upslidedown), lines 1283 to 1587

### A. What it computes

`%R(n) = 100 * (close - highest high(n)) / (highest high(n) - lowest low(n))`, range -100 to 0 (lines 1336 to 1339; the one-argument `ta.highest`/`ta.lowest` use high and low). Fast n = 21 smoothed with EMA 7; slow n = 112 smoothed with EMA 3 (lines 1331 to 1346). Average mode (off): mean of the two raw values, smoothed with EMA 3.

- Overbought = both smoothed values at or above -20; oversold = both at or below -80 (threshold 20, lines 1352 to 1353).
- `trend_start` = first bar of a run; `reversal` = first bar after the run ends (lines 1354 to 1357). Plotted as down/up triangles ("trend break"). The default strategy mode takes `ob_reversal` as short and `os_reversal` as long (lines 1544 to 1549).
- Boxes (lines 1420 to 1466): from the bar before the run start, extended while the state holds, tracking the run's highest high and lowest low; frozen when it ends. A marker at the run's extreme is placed on the reversal bar (lines 1416 to 1417).
- Zero-line events at -50 (off), crossover dots of slow versus fast (off).

### B. When each output is known

All inputs are the current bar; nothing needs later bars. No `request.security`, no volume, no lower timeframe. A reversal is known at the close of the first bar on which either smoothed line leaves the zone; it is not a high or low marker, and by then price has typically already left the extreme. Without `isconfirmed` a forming bar can set and remove a marker; the `alert()` calls use once-per-bar-close (lines 1489 to 1499). There is no minimum run length, so a one-bar run followed by an exit is possible. The run box is final only when the run ends.

### C. Verdicts

| Output | Verdict |
|---|---|
| %R values, OB/OS state, run start | CAUSAL AS IS |
| Reversal (run end) | CAUSAL AS IS (it lags the extreme by construction) |
| Run box | CAUSAL AS IS while developing; complete range known only at the run's end |

### D. Candidate features

1. **Range position (location).** `p21 = 1 + %R21/100`, `p112 = 1 + %R112/100` (position of close in the 21- and 112-bar high-low range), after the stated smoothing.
2. **OB/OS run state (trend).** +1 while both smoothed values are at or above -20, -1 while both at or below -80, else 0; bars since run start.
3. **Run exit event (reversal-swing).** First bar after a +1 run (-1 run); with the run's extreme high/low and its size in ATR.
4. **Fast-slow gap (other).** `p21 - p112` smoothed.

### E. Overlap

Williams %R is listed as not tested: all four new (the range position is a variant of the 60-bar range bands).

---

## 5. ATR Fibonacci Trend Envelopes (BigBeluga), lines 1588 to 1728

### A. What it computes

`basis` = RMA(close, 100); `ATR` = ATR(100); upper = basis + 3 x ATR, lower = basis - 3 x ATR (lines 1595 to 1598, 1634 to 1637). Trend `t`: set to +1 when close crosses above the upper envelope, to -1 when it crosses below the lower; otherwise held; 0 until the first cross (lines 1638 to 1642). A "Trend MA" line is the lower envelope in an uptrend and the upper in a downtrend.

The "Fibonacci" levels are fixed fractions of the envelope width W = upper - lower, measured from the trend-side band: in an uptrend, `0.5` = lower + 0.5 W, `0.618` = lower + 0.382 W, `0.786` = lower + 0.214 W; mirrored downward from the upper band in a downtrend (lines 1643 to 1655). "In pocket" = close between the 0.618 and 0.786 levels. They are not retracements of a price swing. Colour transparency depends on the distance to the pocket (cosmetic). Last bar only: lines extrapolating each level 50 bars forward with the slope of its last 4 bars (lines 1716 to 1727), and a table of `[trend, inPocket]` for 5, 15, 60, 240 minutes (line 1703).

### B. When each output is known

The chart-timeframe trend, bands and pocket flag are known at the close of each bar (crossing tests use the current close; no `isconfirmed`, so a forming bar can flip). The dashboard `request.security` (line 1703): four timeframes, expression `[trend, inPocket]`, default `lookahead_off`, no `[1]`. Classification: repaints in real time (current unfinished higher-timeframe bar; the expression is recomputed on the higher-timeframe series). Last bar only. A timeframe lower than the chart's returns the last lower-timeframe bar of the chart bar. The function `get_status` (lines 1631 to 1632) is defined but never called. Projections are linear extrapolation drawn on the last bar only; they predict nothing about price. No volume, no lower-timeframe data.

### C. Verdicts

| Output | Verdict |
|---|---|
| Trend state, bands, fib levels, in-pocket flag (chart timeframe) | CAUSAL AS IS |
| Multi-timeframe dashboard | REPAINTS (unfinished higher-timeframe bar) |
| Projection lines | NOT a forecast; last-bar-only drawing |

### D. Candidate features

1. **Envelope regime (trend).** +1 after close crosses above basis + 3 ATR(100), -1 after it crosses below basis - 3 ATR(100); basis RMA(100). Very slow, large hysteresis.
2. **Envelope position (location).** `(close - basis) / (3 x ATR(100))`.
3. **Pocket flag (location).** In the regime direction, close within 0.214 W to 0.382 W of the trend-side band.
4. **Higher-timeframe regime (trend).** Feature 1 on the previous closed H4 / D1 bar only.

### E. Overlap

Features 1, 2, 4: variants of the EMA50/EMA200 and EMA20-stretch work (slower, volatility-scaled). Feature 3: Fibonacci pockets are listed as not tested, but this pocket is a fixed fraction of a volatility envelope, effectively a band position.

---

## 6. Chandelier Exit (everget), lines 1729 to 1771

### A. What it computes

ATR(22) x 3 (lines 1734 to 1735, 1743). `longStop` = highest close of 22 bars minus the ATR amount (highest high if "use close" is off; default on); `shortStop` = lowest close of 22 bars plus the amount. Ratchet: the long stop is `max(new, previous)` only if the previous close was above the previous stop, else it resets to the new value; the short stop mirrors (lines 1744 to 1749). Direction: +1 if close > previous short stop, -1 if close < previous long stop, else unchanged; starts at +1 (line 1751). Buy marker where direction turns +1, sell where it turns -1 (lines 1757, 1761). Plotted: long stop while direction is +1, short stop while -1.

### B. When each output is known

Direction uses the current close against the previous bar's stops: known at the bar close. The stop value shown on bar `t` includes bar `t`'s close, so it applies from bar `t+1`. No `request.security`, volume or lower timeframe. Plotted markers have no `isconfirmed` guard; only the alerts do (line 1768). Starting direction +1 can mislabel the first bars.

### C. Verdicts

CAUSAL AS IS for direction, stops and flip signals. A flip is by construction late (after a 3 ATR move against the stop).

### D. Candidate features

1. **Direction (trend).** The state as above (ATR period 22, multiplier 3, close-based).
2. **Stop distance (location).** `(close - active stop) / ATR(22)`.
3. **Bars since flip (other).**

### E. Overlap

Stops: variant of the project's ATR-multiple and structure trailing stops. Direction as a trend regime: variant of Turtle breakouts and ATR stops; not a separately tested state.

---

## 7. Adaptive Trend Matrix (Uptrick), lines 1772 to 2642

### A. What it computes

**Trails (lines 1967 to 2020).** `basis` = EMA(EMA(hlc3, 16), 3); `ATR` = EMA(ATR(10), 3); candidates = basis -/+ 1.8 x ATR. Bull trail ratchets up (max of candidate and previous), reset to the candidate when close falls below the previous bull trail; bear trail ratchets down and resets when close rises above it.

**Ten votes (lines 2024 to 2218).** Bull score counts: EMA12 above EMA34; RSI(14) above 52; MACD(12,26,9) line above signal and histogram above 0; Stochastic(14) %K above %D (SMA 3) and %K above 45; CCI(hlc3, 20) above 0; DMI(14) +DI above -DI with ADX at least 15; ROC(10) above 0; MFI(hlc3, 14) above 52; OBV above its EMA(14); close above `ta.vwap(hlc3)`. Bear mirrors (RSI below 48, K below 55, MFI below 48). MFI, OBV and VWAP use volume.

**State and signals (lines 2222 to 2263).** `trend` starts from the first bar's close versus basis and then changes only on a signal. Buy = bar closed, trend is -1, close above the bear trail and above basis, bull score at least 6 (default, range 4 to 10), and the last signal was not already a buy. Sell mirrors. A buy sets entry = close, entry ATR, and TP1/2/3 = entry + 1.0 / 2.0 / 3.25 x that ATR; sells subtract (lines 2301 to 2343). A TP is flagged on a later confirmed bar when its high (low) reaches the level (lines 2347 to 2381); the X marker is drawn at high + 2 ATR (low - 2 ATR) of the hit bar, not at the TP level. No stop is defined; a trade lasts until the opposite signal.

### B. When each output is known

Signals require `barstate.isconfirmed` (lines 2239, 2244): known at the close of the signal bar, drawn on that bar. The label sits at trail -/+ 0.5 ATR (line 2552 to 2559), not at the entry price. The `trend` variable and the no-pyramiding memory are path-dependent, so values depend on where the data starts (warm-up of EMAs, OBV from the first bar, daily-anchored VWAP). On D1 the VWAP anchor (a new session per bar) should reduce the vote to close versus hlc3 of the same bar; I believe this but did not verify it. No `request.security`. Volume: needed by three of the ten votes; tick volume feeds them without error. No lower timeframe.

### C. Verdicts

| Output | Verdict |
|---|---|
| Trails, votes, scores | CAUSAL AS IS (current bar only) |
| Buy/sell/trend flips | CAUSAL AS IS at close; rare and late (needs six votes plus a trail break) |
| TP markers | CAUSAL AS IS but not tradable levels; display offset from the real level |

### D. Candidate features

1. **Vote difference (trend).** `bullScore - bearScore`, 0 to 10 each, with the vote definitions above.
2. **Trend state with hysteresis (trend).** The signal-driven `trend` variable, threshold 6.
3. **Trail distance (location).** `(close - active trail) / ATR` using the ratcheting trails above.
4. **ADX gate (other).** ADX(14) at least 15 with DI order.

### E. Overlap

The graded multi-condition score from a vendor is listed as not tested, so feature 1 and 2 are new; its components (RSI, MACD, EMA cross) are variants of what was tested, and the ten votes are strongly correlated. The ATR-multiple TP levels are a variant of the tested ATR-multiple stops.

---

## 8. All-in-One Toolkit: Graded Signals & Money Flow (TradeIQ), lines 2643 to 3072

### A. What it computes

**Signal engine (lines 2721 to 2727).** An ATR trailing stop in UT Bot style: `nLoss` = 3.0 x ATR(10); the stop follows close with ratchet logic and flips to the other side when close crosses it. Buy = close crosses above the previous bar's stop (`close > prevStop` and `close[1] <= prevStop`); sell mirrors. Source is close (no Heikin Ashi).

**Grade (lines 2756 to 2767).** Volume test: volume at least 1.2 x SMA(volume, 20) of the previous bar (line 2756); if no volume exists on the symbol the test is skipped (`hasVol`, line 2738). Trend test (default ribbon): EMA13 above EMA34 for buys. Higher-timeframe test: the daily trend (below) agrees. Grade 0 = volume or trend test fails (weak); 1 = both pass (normal); 2 = also higher-timeframe agrees (strong). Default shows grades 1 and 2.

**Higher-timeframe trend (lines 2714 to 2719).** `request.security(tf, close[1] > EMA(close, 50)[1] ? 1 : -1, lookahead_on)`; default timeframe D, EMA 50; dashboard rows at 60, 240, D.

**Ribbon (lines 2729 to 2744).** Six EMAs of lengths 13, 17, 21, 26, 30, 34 (step 4.2 rounded). Range flag = |EMA13 - EMA34| below 0.3 x ATR(14). Low-volume flag = SMA(volume, 5) below 0.8 x SMA(volume, 50). Candles grey on either.

**Trade box (lines 2799 to 2851).** Entry = signal close; fixed stop 2 x ATR(14) away (1R); default exit when the trailing line flips on a confirmed bar; alternatives Supertrend(3, 10) flip or 1/2/3 R targets. Stop and target checks use high/low with no order when both are touched.

**Structure (lines 2853 to 2893).** `ta.pivothigh/pivotlow(…, 10, 10)`; the latest unbroken pivot is broken when a confirmed bar closes beyond it; BOS if the direction continues, CHoCH if it reverses. A new pivot replaces an unbroken older one. (Tie handling inside `ta.pivothigh` not checked.)

**Trendlines (lines 2895 to 2964).** Pivots of length 20. When a new pivot high is lower than the previous one and close is below the line through the two, a descending line from the first pivot is created and extrapolated bar by bar (mirror for higher pivot lows with close above). A close beyond it gives "Pattern Break" and drops the line; lines also expire 300 bars after their start.

**Money flow profile (lines 2966 to 3030).** Last bar only. Window 200 bars, 15 rows between highest high and lowest low; each bar's whole volume goes into the row of its hlc3 (not spread); per-row delta = sum of volume signed by candle colour (doji zero); money = volume x hlc3; POC = row with the largest total. Bull % = share of volume on up candles (dojis half).

### B. When each output is known

| Output | Known on | Drawn at |
|---|---|---|
| Signals, grades | close of the signal bar (`conf`, lines 2764 to 2765) | that bar |
| Higher-timeframe trend | open of the first chart bar after the previous higher-timeframe bar closes | safe |
| Structure break | pivot + 10, then close of breaking bar | line from the pivot bar (lines 2876 to 2879) |
| Trendline | second pivot + 20, and only if price is on the correct side then | line from the first pivot (about 40 bars or more earlier) |
| Pattern break | close of breaking bar | that bar |
| Profile, bull % | last bar only | right of the chart |

`request.security` (line 2715): timeframe input, expression `close[1] > ta.ema(close, len)[1]`, `lookahead_on`. Both terms are offset by `[1]`: safe (previous closed higher-timeframe bar). A dashboard timeframe at or below the chart timeframe is not meaningful. The header claims "non-repainting" (line 2651); the code is consistent with that for signals, structure, trendlines (all `conf`-gated), and not for the last-bar profile. Volume: needed by the grade, the low-volume flag and the profile; tick volume makes `hasVol` true and activates them. Header statements about backtests are the vendor's; the code contains no test.

### C. Verdicts

| Output | Verdict |
|---|---|
| UT-style stop, direction, signals, grades | CAUSAL AS IS |
| Higher-timeframe trend | CAUSAL AS IS (previous closed bar) |
| Ribbon, range flag, low-volume flag | CAUSAL AS IS |
| Structure break | CAUSAL WITH DELAY (10 bars for the pivot) |
| Auto trendlines and pattern break | CAUSAL WITH DELAY (20 bars) with selection (lines created only on one side of price) |
| Money flow profile and bull % | REPAINTS as drawn (last bar, forming bar included); causal if recomputed per closed bar |
| Trade stop/targets | CAUSAL AS IS per bar, intrabar order unresolved |

### D. Candidate features

1. **Trailing-stop direction (trend).** Sign of close minus the UT trailing stop with key 3, ATR period 10; bars since flip; distance to the stop in ATR.
2. **Signal grade (trend).** 0/1/2 as defined, volume test using tick volume.
3. **Ribbon flatness (other).** `|EMA13 - EMA34| / ATR(14)` and the flag below 0.3.
4. **Trendline distance and break (direction-target/reversal-swing).** Value of the line through the last two 20-bar pivot highs (lows), distance from close in ATR, break flag on close; usable from pivot + 20 only.
5. **Higher-timeframe trend with tf shift (trend).** Sign of previous closed D1 (H4, H1) close versus EMA50 on that timeframe.

### E. Overlap

Features 1 and 2: new (UT flip not listed; grade is a graded vendor score, volume test 1.2x versus tested 1.5x). Feature 3: new as a regime. Feature 4: new (sloped lines listed as not tested). Feature 5: variant of higher-timeframe structure. Structure break: variant of script 1; profile: same as script 2.

---

## Across the eight

### (1) Script by owner need

Legend: usable = definition is causal on closed bars (R = the script draws it on the last bar only, so we must recompute per bar); delayed = causal with a stated lag; repaints = the script's own display or timeframe use repaints; none = nothing useful.

| Script | Trend | Location | Direction / target | Reversal / swing | Day-week-session levels |
|---|---|---|---|---|---|
| 1 SMC | delayed | delayed | none | delayed | usable (R) |
| 2 Money Flow Profile | none | usable (R) | usable (R) | none | none |
| 3 Market Sessions | none | usable | none | none | usable |
| 4 %R Trend Exhaustion | usable | usable | none | usable | none |
| 5 ATR Fib Envelopes | usable | usable | none | none | none |
| 6 Chandelier Exit | usable | none | none | delayed | none |
| 7 Adaptive Trend Matrix | usable | none | none | delayed | none |
| 8 All-in-One Toolkit | usable | usable (R) | delayed | delayed | none |

Repainting parts inside these cells: SMC higher-timeframe FVG, ATR Fib MTF dashboard, order-block display.

### (2) Features both causal and new, ranked (at most twelve)

1. Asian-range location: close within the 00:00 to 07:00 UTC range, edge distances in ATR (script 3).
2. Previous-session range edges (Tokyo, London, New York) in ATR (script 3).
3. POC distance in ATR on a rolling 200-bar tick-volume profile (scripts 2, 8).
4. Nearest low-volume node above and below, in ATR (script 2).
5. Auto trendline through the last two 20-bar pivots: value, distance, break (script 8).
6. Equal-high / equal-low clusters: level and distance (script 1).
7. Williams %R range position, 21 and 112 bars, smoothed (script 4).
8. %R run exit event with run extreme and size (script 4).
9. ATR(100) envelope regime and position (script 5).
10. Ribbon flatness regime `|EMA13 - EMA34| / ATR(14)` (script 8).
11. UT trailing-stop direction, key 3, ATR 10 (script 8) and Chandelier direction (script 6).
12. Vote difference of ten indicators and the TradeIQ grade (scripts 7, 8); lowest priority because they repackage tested components.

### (3) Looks better in hindsight than in real time

1. SMC structure lines and swing labels start at the pivot bar, but the pivot was knowable only 50 (or 5, or 3) bars later.
2. SMC order blocks: only never-mitigated blocks survive on the chart, each sitting on an earlier bar chosen after the break.
3. SMC higher-timeframe FVG (`lookahead_on`, unshifted `high[0]`/`low[0]`) uses the finished higher-timeframe bar on history.
4. Money Flow Profile (scripts 2, 8): exists only for the last window, grid from the final high and low; the developing POC inherits that grid.
5. SMC strong/weak highs and premium/discount zones are drawn from the final state of extremes that were reset 50 bars late.
6. Market Sessions boxes show completed ranges; during the session the range was still growing.
7. %R boxes span the whole run and the exit marker sits at the run's extreme price, but the exit was known only after price had left that extreme.
8. ATR Fib projections are a 4-bar slope extrapolation that looks like a forecast; its dashboard uses the unfinished higher-timeframe bar.
9. TradeIQ trendlines run from a pivot about 40 bars back and exist only if price was on the right side at creation; failed lines are deleted.
10. Uptrick labels sit at trail minus 0.5 ATR, so entries look like lows, while the entry is the close; TP crosses sit above bars, not at the TP level.
11. TradeIQ header results are in-sample vendor claims on crypto with real volume; tick volume on CFDs is a different series.
