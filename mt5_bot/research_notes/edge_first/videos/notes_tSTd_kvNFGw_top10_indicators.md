# Notes: "Top 10 Most Accurate Indicators on TradingView in 2026 (Backtested)" (video id tSTd_kvNFGw)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Companion file for the pictures: `pictures_tSTd_kvNFGw.md`.

---

## 1. Source and limits

- Channel: TradeIQ. Published 2026-11-14 (info file). Length 25:35. The thumbnail says "ranked by 1.1 million trades".
- What was read: the full spoken text (619 lines, 0:00 to 25:29), the info file (title, description, chapter list), and all 18 picture sheets (see the pictures file). The description repeats most of the method and the ten results; where the description and the words differ, this file says so.
- Auto-captions. Garbled words I could resolve (by the description or the screen): "Narayana Watson" is Nadaraya-Watson; "Jay Dhordy" is the handle jdehorty; "S&PY" is the SPY fund; "Everget" is the handle everget. Unresolved ones are in section 8.
- All claims are the video's own. None was checked here. The method text is a spoken summary, not a protocol; many settings are not given.
- Promotion (noted, not followed): a paid membership with two private indicators (0:47-1:44, 25:09-25:20), a paid "backtest sheet" from $7.99 a month (1:29-1:44), and in the description a $97 course. Not part of the test.
- Time stamps are m:ss from the caption file.

## 2. What the video says, in time order

| Time | Content |
|---|---|
| 0:00-0:46 | Claim: 36 popular indicators run on 8 markets, 3 timeframes, "years" of data, with costs. More than 500,000 signals and over a million simulated trades. Raced against a coin flip. Only 14 beat it "by a real margin". |
| 0:47-1:44 | Promotion of two private indicators and a backtest sheet. |
| 1:49-3:03 | Test rules (section 3). |
| 3:06-4:20 | What "accurate" means (section 3), the coin-flip baseline, the entry list conditions, "1 hour almost nothing held up". |
| 4:28-6:17 | Number 10, OTT. |
| 6:20-7:59 | Number 9, Williams Alligator. |
| 8:02-9:46 | Number 8, Nadaraya-Watson kernel. |
| 9:49-11:38 | Number 7, Chandelier Exit. |
| 11:40-13:19 | Number 6, Hull Suite. |
| 13:22-15:07 | Number 5, Ultimate RSI. |
| 15:09-16:49 | Number 4, Zero-Lag MA Trend Levels. |
| 16:52-18:38 | Number 3, EMA 9/21 cross. |
| 18:41-20:50 | Number 2, AlphaTrend. |
| 20:53-22:50 | Number 1, Donchian Channels. |
| 22:54-23:33 | The other 26: which just missed. |
| 23:33-24:28 | Five lessons: timeframe, trend filter, longs, win rate, simple tools. |
| 24:28-25:29 | Do not stack all ten; recap; promotion; "paper trade first". |

## 3. The test method as described

| Element | What the video gives | Time |
|---|---|---|
| Indicators tested | 36: buy/sell signal tools, line crosses, oscillators, chart tools. Names of only the top 14 or so are given in words; the picture at 0:00-0:10 lists all 36 (see pictures file) | 0:05, 22:54 |
| How the 36 were chosen | "Most popular". No count source, no date, no rule | 0:05 |
| Markets | Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD and USDJPY, named in the results), "the S&P 500", "the Nasdaq". Which instrument stands for each: NOT GIVEN. The price levels quoted (SPY near 609, Nasdaq near 727) fit funds, not index levels (mine) | 0:12, 12:35 |
| Timeframes | 1 hour, 4 hour, daily | 2:31 |
| Period | Crypto from 2021 to "today" on every timeframe. Daily gold, forex and the two stock indexes back to 2005. 1-hour and 4-hour for non-crypto: NOT GIVEN. End date: examples go to Sep/Oct 2026, so data runs to about then (mine). Data source (exchange, feed): NOT GIVEN | 2:44-2:52 |
| Halves | Every market split into an older half and a newer half; the split date is NOT GIVEN (the picture timeline suggests the middle of the range) | 2:55-3:02 |
| Indicator settings | Defaults, "rebuilt from its own source code", no tweaking. How the rebuild was checked against TradingView: NOT GIVEN | 1:54-1:58 |
| Repainting | Said that none repaint; signal taken at the close of the candle | 1:58-2:05 |
| Definition of a trade | Signal at candle close, entry at the next candle open, buy or sell by signal | 2:05-2:11 |
| Stop | 1.5 ATR away. ATR length: NOT GIVEN. Whether the stop is checked on the bar's high/low, and what happens when stop and exit occur on one bar: NOT GIVEN. Gaps can go through the stop (loss of 1.76 R at 12:55-13:00) | 2:11-2:15 |
| Exit, main version | Open until the indicator gives the opposite signal | 2:17-2:21 |
| Other versions | Fixed 2R target; 200 EMA trend filter. Four versions in all: own exit, fixed 2R, each with and without the 200 EMA filter | 2:23-2:31 |
| The 200 EMA filter | Trades only "in the direction of the 200 EMA" (3:44, 6:06, 9:36). Exact rule (close above EMA for longs, below for shorts?) and what happens to a signal against the filter: NOT GIVEN. Shorts below the EMA do appear (EURUSD at 10:58) | 2:26, 6:06 |
| Costs | Said included on every trade: exchange fees and slippage on crypto, spread on gold and forex, "a small cost on stocks". Numbers: NOT GIVEN in words (a picture shows 0.07% per side for crypto) | 2:34-2:42 |
| Position size | NOT GIVEN. Results are in R (stop distance units) and profit factor | |
| "Accurate" | Two measures. (1) Signal accuracy: after a buy, does price go 1 ATR up before 1 ATR down; a coin gets about half. (2) Profit after costs, and whether it beats a coin flip trading the same way. Win rate is rejected as the measure | 3:06-3:31 |
| Profit factor basis | Not defined (gross profit over gross loss presumably, in R or in money: NOT GIVEN) | |
| Coin flip | 60 random-entry traders per setup, same markets, same stop, same trend filter, same number of trades; only the entry random. Exit for the random trades, and how the "typical" coin figure is formed from the 60 (median? mean?): NOT GIVEN | 3:33-3:43 |
| Pass rule | Clearly beat the coin; profit in both halves on at least "three out of four markets" (but there are eight markets: unclear); also on the 4-hour chart. The size of "clearly" is given only in the description (15% or more) | 3:56-4:08, description |
| How the ten were ranked | Not said in words. The picture at 22:54-23:30 shows "edge over a coin flip" as the ranking number; the arithmetic of the ten fits that: profit factor divided by coin profit factor (mine) | |
| Number of indicators tested | 36. Passed: 14 (words, description). The picture at about 3:48 says 19 "clearly beat the coin" (see pictures file) | 0:34, 3:48 |
| Number of variants tried | 36 indicators x 4 versions x 3 timeframes x 8 markets = 3,456 combinations (mine, arithmetic). Plus 60 coin traders per setup | |
| Unseen data | NONE kept unseen. Both halves are used to select (pass rule), and the ranking is on the full period. The only held-out idea is "both halves", which is a stability check, not a test of chosen rules on new data | 2:55-4:05 |
| Multiple-testing note | Only in the description: "with this many tests some results are luck". Not in the spoken words | description |

## 4. The ten indicators, in rank order

All figures: daily chart, 200 EMA filter, own-exit version, after costs, unless said. "Coin" is the coin-flip profit factor for the same setup. Author as given in the words or on screen.

| Rank | Name, author | What it computes (video's words) | Settings given | Results given (time) |
|---|---|---|---|---|
| 10 | Optimized Trend Tracker (OTT), Kivanc Ozbilgic | A fast adaptive moving average (the "support line") plus a trailing line 1.4% away; signal when the support line crosses the OTT line | 1.4% (4:51). Other parameters NOT GIVEN | 950 trades, PF 1.57, coin 1.31, all 8 markets profitable, halves 1.6 and 1.52, Solana 2.23, gold 1.87 over 158 trades (5:02-5:23). 4h 1.13, 1h about break-even (5:28-5:33) |
| 9 | Williams Alligator (built into TradingView) | Three smoothed moving averages of the candle midpoint, each shifted ahead; signal tested: lips cross jaw | Lengths NOT GIVEN in words | 711 trades, PF 1.61, coin 1.34, 7 of 8 markets (USDJPY lost), BTC and SOL above 2.3, gold 2.08 over 126 trades (6:48-7:09). 4h 1.24, 1h near break-even (7:13-7:16) |
| 8 | Nadaraya-Watson rational quadratic kernel, jdehorty | Kernel regression on about the last 25 closes, newest weighted most; non-repainting version; the line turning green or red is the signal | about 25 closes (8:15). Other parameters NOT GIVEN | 1,815 trades (most), PF 1.42, coin 1.18, all 8 markets; win rate 30%, average loser about half an R (8:32-8:51). Without the filter 1.11; 1h lost money (9:00-9:04) |
| 7 | Chandelier Exit, everget | Stop 3 ATR below the highest close of the last 22 candles (above the lowest close in a downtrend); signal when price closes through it | 22 bars, 3 ATR (9:56-10:04) | 621 trades, PF 1.66, coin 1.36, all 8 markets (10:12-10:20). Signal accuracy 52% (coin 51%). Crypto daily 2.5 to 4.3, forex 1.2 to 1.4. 4h 1.35 over more than 900 trades (10:24-10:54) |
| 6 | Hull Suite, InSilico | A Hull moving average drawn as a band, green when rising, red when falling; signal on colour flip | Length NOT GIVEN | 778 trades, PF 1.61, coin 1.31, 7 of 8 markets (USDJPY lost), SOL and ETH over 2.2, gold just over 2 (11:58-12:19). 4h 1.29, 1h barely above break-even (12:21-12:27) |
| 5 | Ultimate RSI, LuxAlgo | An RSI that uses the bar range: a new 14-bar high counts the whole range as buying pressure, a new low as selling; signal: cross of its orange signal line | 14 (13:36). Signal line smoothing NOT GIVEN | 1,481 trades, PF 1.50, coin 1.21, "edge of 24%", all 8 markets (13:52-14:04). 4h 1.32 over more than 2,500 trades (14:07-14:11). Gold 2.1 over 240 trades (14:16). Without the filter "barely broke even" (14:19) |
| 4 | Zero-Lag MA Trend Levels, ChartPrime | A 15-period EMA and a zero-lag version; signal when the zero-lag line crosses the EMA; a box is drawn at that price as the "trend level" | EMA 15 (15:16). Zero-lag length NOT GIVEN | 632 trades, PF 1.76, coin 1.37, "almost 30%" edge; halves 1.94 and 1.57; gold 2.51 over 109 trades; three coins above 2.3; EURUSD almost 2 (15:31-15:58). With fixed 2R: 1.19 (15:58-16:04) |
| 3 | EMA 9 / 21 cross | Buy when 9 EMA crosses above 21 EMA, sell when below | 9 and 21 | 715 trades, PF 1.78, coin 1.33, 7 of 8 markets; halves 1.86 and 1.67; BTC 2.79, gold 2.59, SOL about 2.5, EURUSD just over 2; S&P just above break-even, USDJPY lost a little (17:10-17:44). 4h 1.33, 1h 1.1 (17:44-17:50) |
| 2 | AlphaTrend, Kivanc Ozbilgic | A line trailing price by 1 ATR; it may only rise while the money flow index is above 50 and only fall while below 50; signal when the line crosses its value two candles back. Uses volume (real on crypto and stocks, tick volume on gold and forex) | 1 ATR, MFI 50 (18:47-18:59). Lengths NOT GIVEN | 460 trades, win rate 34%, PF 2.03, coin 1.44, "edge of 41%"; halves 2.11 and 1.93; 4h 1.47; BTC 3, ETH 2.74, Nasdaq 2.11, EURUSD 2.06, S&P almost 2; only USDJPY lost (19:21-19:57). Fixed 2R: 1.35 at 41% win rate (19:57-20:04). Said to make real money on shorts (20:36) |
| 1 | Donchian Channels (built in) | Highest high and lowest low of the last 20 candles; a close above the top is a long breakout, below the bottom a short | 20 bars (21:00) | 430 trades, PF 2.11, coin 1.46, "edge of 44%", all 8 markets; signal accuracy 57% (coin 51%); gold 2.29, Nasdaq 2.24, S&P 1.77 (21:16-21:41). No filter 1.82; fixed 2R 1.48 at 43% win rate (21:46-21:54). Older half 2.55, newer half 1.54 (21:57-22:03) |

## 5. Other numbers and claims

| Claim | Time |
|---|---|
| With the 200 EMA filter on daily, even the coin flip made money, PF about 1.3 | 3:45-3:52 |
| On 1 hour almost nothing held up; most were close to break-even after costs | 4:10-4:15 |
| Every top-10 indicator did best on daily or 4h | 4:15-4:20 |
| Other 26: plain RSI, Bollinger Bands, Parabolic SAR, UT Bot made some money with the filter on daily, edge over the coin small | 22:57-23:08 |
| Stochastic RSI: win rate 40% with the filter, but worse than the coin | 23:10-23:16 |
| Supertrend AI, MACD, Squeeze Momentum, Ichimoku passed every check but finished 11th to 14th. Plain Supertrend beat the coin by only 12% | 23:19-23:31 |
| Lesson 1: timeframe matters more than the indicator | 23:35 |
| Lesson 2: the 200 EMA filter turned many losers into small winners "even with random entries" | 23:44-23:52 |
| Lesson 3: longs made PF about 2, shorts about 1.1 in the top 10; video says markets mostly went up over these years | 23:53-24:07 |
| Lesson 4: every top-10 indicator lost more trades than it won | 24:07-24:15 |
| Lesson 5: simplest tools won; Donchian (#1) and EMA cross (#3) beat every machine-learning indicator | 24:15-24:27 |
| Example trades (one winner and one failure per indicator), each with a date, price and R result: OTT winner SOL Oct 2023 near 24 to 58.50, almost 20 R (5:33-5:53); loser S&P July 2026, stop in 9 days. Alligator gold Mar 2024 near 2,044 to 2,298, just over 9 R; loser S&P Dec 2025. NW kernel BTC Nov 2024 near 69,400 to 97,500, 8.5 R; loser Nasdaq Aug 2025. Chandelier EURUSD Sep 2026 short near 1.154, still open near 1.105, over 7 R; loser Nasdaq Jun 2026. Hull S&P Jun 2025 near 609 to 667, 5.5 R; loser Nasdaq Jan 2025, gap through the stop, -1.76 R. Ultimate RSI ETH Feb 2024 near 2,373 to 3,880, almost 12 R; loser Nasdaq Aug 2025. Zero-lag gold Aug 2025 near 3,391 to 3,973, almost 10 R; loser Nasdaq Dec 2025. EMA cross BTC Oct 2024 near 63,200 to 94,900, over 10 R; loser Nasdaq Sep 2026. AlphaTrend ETH Jul 2025 near 2,769 to 4,150, over 7 R; loser Nasdaq Dec 2025. Donchian gold Jan 2025 near 2,714 to 3,186, over 10 R; loser USDJPY Dec 2024 short | 5:33-22:37 |
| The examples are hand-picked by the video (a big winner and a failure each); not a sample | |

## 6. Left to the eye (judgment), not a rule

- "Pair it" advice: with a level (11:31), with the higher timeframe trend, a key level or volume (24:41), "a breakout on strong volume" (22:46). No numbers.
- Alligator: "respect the sleeping phase", wait for lines to "fan out" (7:47-7:55). No rule for tangled or spread.
- Zero-lag box: price "pulls back into the trend level and holds" is a second entry; "closes back through the box" is the exit (16:34-16:45). "Holds" is not defined.
- Hull Suite: treat a colour flip against you as the exit, not a new trade (13:09-13:14). The video does not say whether the tested version also treated the flip as a new entry.
- Ultimate RSI: use only as a cross in the trend direction; "paper trade anything else first" (14:55-15:02).
- Position risk "small" (20:41), no number.

## 7. Weak points in the method, as seen from the words (mine)

- Selection: 36 indicators, four versions, three timeframes, eight markets, then a pass rule on two halves. The ranking and the numbers shown are in the same data used to pick. No fresh data.
- The 200 EMA filter alone gives PF about 1.3 (video's own figure), so most of the top-10 level is the filter plus the stop plus long-only drift; the video's own "edge over the coin" is a ratio of 1.2 to 1.45.
- Crypto daily trade counts per indicator are small (one panel shows 21 to 27 trades per crypto market for Donchian and Chandelier; see pictures file).
- The video itself says the top 10 gained mainly from longs in a rising period (23:53-24:07).

## 8. Garbled or missing caption words

- 4:03: "at least three out of four markets": probably a count of a different kind than the eight markets. Not resolved.
- 11:31: "Parent with a level" probably "pair it with a level".
- 14:11-14:16: the Solana figure for Ultimate RSI is missing in the captions (a picture panel may show it; see pictures file).
- 18:19: "hit the almost four weeks later" has a missing word, probably "stop".
- 20:36: "one of the few that make real money on shorts" is not backed by a figure.

## 9. Possible edge cards

Each card is an idea from the video that could in principle be written as a rule and tested on old price data. All reasons are the video's own claims. Nothing here is recommended, ranked or scheduled. Every "NOT GIVEN" would need the owner's answer, not a guess.

### Card A: 20-bar close breakout with 200 EMA filter (video's #1)
- Reason given: new 20-day highs run far; many breakouts fail but the winners pay (22:37-22:42). Turtle-style rule (21:11).
- Rules given: daily chart. Long when the close is above the top of the 20-bar channel and price is on the trend side of the 200 EMA; short on a close below the 20-bar low (below the EMA). Entry at the next open. Stop 1.5 ATR. Exit on the opposite signal. Costs included.
- NOT GIVEN: whether the channel includes the signal bar; EMA 200 on close or other price; ATR length; what the opposite signal is while the filter blocks it; whether to reverse and enter the other way; same-bar stop and exit handling; cost numbers per market; position size; the markets' exact instruments; data feed.
- Data a test would need: daily bars (high, low, close, open) for several instruments, long history; cost model.

### Card B: 9/21 EMA cross with 200 EMA filter (video's #3)
- Reason given: the cross is the simplest signal; the rules around it (trend filter, real stop, run until the cross flips) made it work (18:22-18:33).
- Rules given: buy when the 9 EMA crosses above the 21 EMA with price above the 200 EMA; sell on the opposite cross; stop 1.5 ATR; exit on the opposite cross; next-open entry.
- NOT GIVEN: EMA input price; ATR length; behaviour of a cross against the filter; costs; position size.
- Data: daily (also 4h and 1h in the video) bars, long history.

### Card C: 200 EMA direction filter with random entries (baseline)
- Reason given: the filter alone made PF about 1.3 on daily, even with coin-flip entries (3:45-3:56, 23:44).
- Rules given: random entry in the direction of the 200 EMA, stop 1.5 ATR, same number of trades as the compared indicator, 60 repeats.
- NOT GIVEN: the exit of the random trades; the randomisation (every bar? probability?); how the "typical" figure of the 60 is taken; ATR length.
- Data: daily bars; the same instruments.

### Card D: AlphaTrend flip with 200 EMA filter (video's #2)
- Reason given: a trailing line that only moves with money flow agreeing, so volume backs the move (18:47-19:01).
- Rules given: line trails price by 1 ATR; may rise only while MFI is above 50, fall only while below 50; signal when the line crosses its value two candles back; filter, stop 1.5 ATR, opposite-signal exit.
- NOT GIVEN: ATR and MFI lengths; the smoothing of ATR; what is the line's value when MFI is exactly 50; volume source for forex and gold (tick volume said); shorts rule details.
- Data: bars with volume (tick volume for forex and gold).

### Card E: Chandelier Exit flip with 200 EMA filter (video's #7)
- Reason given: edge comes from letting winners run and a stop that only moves in your favour; entry accuracy is only 52% (10:24-10:38).
- Rules given: stop 3 ATR below the highest close of the last 22 candles (above the lowest close for shorts); signal when price closes through it; filter; stop 1.5 ATR; opposite-signal exit.
- NOT GIVEN: ATR length; whether the 3 ATR trail and the 1.5 ATR initial stop coexist.
- Data: daily bars.

### Card F: Hull moving average colour flip (video's #6)
- Reason given: a weighted average that cuts lag (11:44-11:51).
- Rules given: signal when the Hull line changes from falling to rising (or the reverse); filter, stop, exit as above.
- NOT GIVEN: Hull length; the Hull Suite variant (plain, exponential or other); what counts as colour change on a flat line.

### Card G: Optimized Trend Tracker cross (video's #10)
- Reason given: a trailing line at a percent distance from an adaptive average; like a Supertrend in percent (4:51-4:56).
- Rules given: OTT line 1.4% from a fast adaptive average; signal when the support line crosses the OTT line.
- NOT GIVEN: the adaptive average's formula and length; smoothing; everything else of the script.

### Card H: Alligator lips-cross-jaw (video's #9)
- Reason given: three shifted smoothed averages; tangled means ranging, spread means trending (6:41-6:46).
- Rules given: signal: lips cross the jaw; filter, stop, exit as above.
- NOT GIVEN in words: the three lengths and the forward shifts (a picture caption shows numbers; see pictures file); smoothing type.

### Card I: Kernel regression line colour turn (video's #8)
- Reason given: a smooth line that still turns quickly, so bad trades end early (8:21-8:58).
- Rules given: kernel line on about the last 25 closes; signal when its colour turns; filter needed (1.11 without it).
- NOT GIVEN: the kernel parameters (weight shape, lag, relative weight); the rule for "turns" (change in slope sign?).

### Card J: Range-based RSI crossing its signal line (video's #5)
- Reason given: using the range instead of close changes makes it react faster to breakouts (13:31-13:45).
- Rules given: a new 14-bar high counts the whole range as buying pressure, a new low as selling; signal is a cross of the signal line, in the trend direction only.
- NOT GIVEN: the exact formula (smoothing, signal line length); what a "new 14-bar high" compares to.

### Card K: Zero-lag MA cross with a trend-level box (video's #4)
- Reason given: price often returns to the box and holds (15:29-15:31).
- Rules given: signal when a zero-lag line crosses a 15-period EMA; a box is drawn at that price. Second-entry idea: pullback into the box that holds; exit when price closes back through the box.
- NOT GIVEN: zero-lag length; box height and width; what "holds" means; whether the second entry was tested (it was not, in the video).

### Card L: Daily beats 1-hour after costs; longs beat shorts
- Reason given: costs eat the signals at 1 hour (4:10-4:20, 23:35-23:44); markets rose over the period (23:53-24:07).
- Rules given: same rule set run on 1h, 4h, daily; results split by long and short.
- NOT GIVEN: the 1h and 4h date ranges for non-crypto markets; how long and short are split when a filter blocks the shorts.
- Data: 1h, 4h and daily bars for each market, with costs per timeframe.

### Card M: Signal accuracy measure (1 ATR up before 1 ATR down)
- Reason given: win rate misleads; a coin gets about half (3:09-3:25).
- Rules given: after a signal, which is touched first, +1 ATR or -1 ATR.
- NOT GIVEN: ATR length; how many bars to wait; whether the touch uses the bar's high/low; what happens on the same bar.
- Data: bars at the signal timeframe.
