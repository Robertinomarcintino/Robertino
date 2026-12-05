# Pictures: "5 AI Indicators on TradingView, Tested: Which Ones Actually Learn?" (jK1LxA9kJ_U)

Written 2026-12-05 by the Market analysis module. Picture pass only. No test, no market data, no number of my own. Companion to `notes_jK1LxA9kJ_U_five_ai_indicators.md` (words). Time stamps are m:ss; each still is about 5 seconds after the one before, 9 per sheet, each sheet about 44.6 seconds. All 20 sheets looked at, each with the spoken text of the same time span. The sheets are only 960 x 540 pixels (each still 320 x 180), so I enlarged result panels (Pro Scalper win bars, Pattern Scanner bars, SuperTrend score bars, triangle counts, weights panel, dashboard). They stay blurry; digits may be misread, and this is flagged below.

Everything on screen is the video's own claim. Promotion on screen: "Subscribe to TradeIQ" at the end, noted, not followed.

## 1. The main finding in one paragraph

The pictures are produced graphics, not a live screen recording of a trader: dark-theme chart snippets with indicators drawn, text cards, bar charts of results, and code snippets. The charts have no price axis, no date, no symbol and no volume, which fits the description's statement that the data are simulated; one caption states "simulated data - not a promise of future results". There are no result tables of the kind with many rows. Results are shown as short bar panels (one to three bars). The figures I could read agree with the spoken numbers: Pro Scalper strong buys 44% and sells 26%; Pattern Scanner 61% to target 1, average win 0.74R, average loss 1.00R, then 2341 to 300 patterns and +0.06R to +0.25R at minimum reward-to-risk 1.2; SuperTrend AI score 4 or more 41% vs 36%; triangles alone 35% (may be 36%) to 2:1; combination 45% with trend vs 31% against. No trade count is shown for any figure except the pattern counts. No costs, no sample size per bar, no confidence band. Chart examples are single chosen cases: roughly as many winners as the words claim and only about three losers or "skip" cases shown (counts in section 5).

## 2. What is on screen, in time order

| Time | What is shown | What it adds to the words |
|---|---|---|
| 0:00-0:15 | Row of five mini chart cards numbered 5 to 1, with small indicator drawings; title "5 AI indicators"; a code snippet panel "rebuilt from the code" (a Hull moving average line and an ATR term). | Shows the maker reading code. The snippet is the Neural Trend Predictor line (Hull and ATR). |
| 0:15-0:33 | Cards 2 and 1 lit up as "learns from the chart"; label "a real neural network" on card 1. Mini chart of a down-trend with a red line and buy/sell tags. Then a chart with a red line (SuperTrend-like) and a caption "the combination that worked best". Last card row: all five ticked, "counted down 5 to 1". | Preview of the whole video. The tick marks are on all five cards (they are a recap graphic, not a test result). |
| 0:35-1:00 | Three cards appear one by one: "1 - machine learning: trains a model on past candles, keeps updating as candles close"; "2 - optimisation: tries many settings at once, keeps the ones that work lately"; "3 - just a name: fixed formulas (MAs, ATR) with AI in the title". | Same as the words. |
| 1:01-1:06 | Caption "all five are open source - check it yourself". | |
| 1:08-1:14 | Grid of mini line charts: three rows labelled "trending", "swinging", "ranges", five small paths in each row; caption "180 charts x 900 candles". | Test set: 15 sample paths drawn, 180 in total. The shape of the paths looks like a random line, not a named market. The count 900 is on screen (words do not say it). |
| 1:15-1:27 | A candle chart with purple triangle markers, then a trade box: red stop zone above, green target zone below, labels ENTRY, STOP, EXIT at the right edge. Caption "the same rules for every signal". Then a grey caption "simulated data - not a promise of future results". | This is the only place the rule is drawn: a short trade with stop above and target below (a short example). Values on the box labels are too small to read. Confirms simulated data. |
| 1:29-3:35 | Pro Scalper AI. Chart with a pane below: coloured oscillator with a green band (strong buy) and a red section at the end (strong sell). Circle on the oscillator crossing. Small labels naming trend, momentum, volatility, volume lines (about 2:00). Weights panel "Weights that adapt": trend 0.3 times up to 1.5 when ADX is strong; volatility 0.2 times up to 2 when ATR is high; momentum 0.3 and volume 0.2 (fixed). Caption "wider when jumpy - tighter when calm". Dashboard table at the right: ADX with a value, Osc about -26, a "mom mode" row, trend/HMA row, HTF trend row "Off", Signal "Early Sell", AI Bias "Bearish" (small text, may be wrong). | Adds the weights panel (not spoken) and the dashboard rows. The weights read as above but the digits may be off. "HTF trend: Off" suggests the higher-timeframe filter was off in this shot. |
| 2:12-2:30 | A flat range then a "+2 bars" forecast label at the right end; caption "the AI: a linear regression - switched off by default". | Matches the words. |
| 2:30-2:52 | Boxes: "early buy: oscillator above 25", "strong buy: above the upper threshold", "+ price above the Hull MA + ADX above 20", "sells: the mirror image". Captions "latched: it holds until a clear signal the other way", "green = strong buy / red = strong sell". | Same rules as the words. |
| 2:52-2:57 | Chart with a strong rise, circled candle, band turning green. | The "strong buy" example is a winner. |
| 2:59-3:12 | Code panel with a line `float momentumVal = 0.0` and an `if` on `modeChoice` (options like Stochastic RSI, Momentum Mode, Fisher RSI, Williams %R); red-struck lines; caption "momentum always adds zero". Then chart with caption "volatility: almost always below zero". | Shows the code evidence for the dead momentum setting. Text is small; exact lines not readable. |
| 3:14-3:21 | Bar panel: "strong buys won 44%" (green bar) and "strong sells won 26%" (red bar). | Figures confirmed (enlarged; 44 and 26 seem clear). No trade counts. |
| 3:22-3:35 | "How to use it" list: fast charts, trust strong buys more than strong sells, fewer signals: higher timeframe filter (15m). Caption "a tidy dashboard - very little AI". | |
| 3:44-3:50 | Chart with green line, red line and BUY/SELL tags (neural trend predictor). Code snippet: Hull/ATR (`smooth_src`, `atr_val`, `if trend_dir == 1`). | |
| 3:50-4:20 | A white smooth line labelled "Hull MA 14"; then a band drawn around it, caption "shield = 2 x ATR". | Matches the words. |
| 4:20-4:50 | Down-trend with a red line and a SELL tag, a green BUY tag at the low; caption "the line only moves with the trend"; a circled candle crossing the line; caption "close through the shield = flip". | |
| 4:30-5:00 | Charts with the green trailing line under a rise; dashboard top right (market state, line trend, noise filter, "AI suggestion"). Captions "the sell label = your exit"; "green line: longs only / red line: shorts only / stop: the line itself". | Dashboard fields readable only roughly. |
| 5:00-5:20 | Choppy chart with many BUY/SELL tags; caption "buy - sell - buy - sell". Another caption "'dangerous' on less than 1% of candles"; "labels bunched together: step aside". | Shows the flipping example (a loser case). |
| 5:20-5:34 | Captions "noise filter multiplier: 2 to 3" and "about 40% fewer flips"; the same chart with fewer tags. | Matches the words. No count of flips is shown. |
| 5:37-5:46 | Title card "Number 3 - Pattern Scanner AI". Chart with a green target zone, red stop zone, blue entry line. Caption "no machine learning - pure rules". | |
| 5:50-6:20 | Chart with swing markers; caption "a swing = 5 candles on each side"; row of four chips "double, triple, head & shoulders, wedges"; caption "two highs within 1 ATR"; "head & shoulders"; "falling wedge"; neckline dashed yellow; caption "the body closes beyond the neckline = breakout". | Matches the words. |
| 6:30-6:48 | Trade box on a double bottom: caption "entry - stop - target 1 - target 2 (1.6x) - retest". | Trade plan drawn on the chart. |
| 6:48-6:58 | A double bottom with a flag "target 1" at the top of the run. | A winner case. |
| 6:55-7:05 | Bar panel: "reached target 1: 61%", "average win (R): 0.74R", "average loss (R): 1.00R", caption "default settings: only just broke even". | Adds the exact R values (not spoken: 0.74R and 1.00R). Enlarged; "0.74R" reads as 0.74R or 0.74; the "1.00R" digits are soft. |
| 7:05-7:17 | Box "min. R:R - default 0.8 - raise it to 1.2". Then bars: "patterns (0.8 to 1.2): 2341 to 300" and "average R per trade (1.2): +0.06R to +0.25R". | Adds counts 2341 and 300 and the R per trade (not spoken). Digit blur: 2341 might be 2347 or 2341; 300 might be 360. The first value of the R pair reads +0.06R (could be +0.08R). Whether +0.06R is at 0.8 and +0.25R at 1.2 is my reading of the arrow. |
| 7:17-7:30 | A double top, a short box; price returns above the neckline into the stop. | A loser case. |
| 7:38-7:50 | Chart; caption "a map, not a signal". Title card "Number 2 - SuperTrend AI". | |
| 7:52-8:05 | Chart with a teal line and red/teal flip markers with small numbers. A second chart with two lines: captions "factor 1 follows closely" and "factor 5 more room". | |
| 8:08-8:25 | Chart with nine parallel lines (teal/purple); caption "9 SuperTrends - factors 1 to 5"; caption "each one is scored on recent candles". | |
| 8:28-8:50 | Bar chart "score of each SuperTrend" with rows for factors 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5. Grey bars (1 and 3.5), green bars (1.5, 2, 2.5, 3), red bars (4, 4.5, 5). Caption "k-means clustering: 3 groups" and "average of the best group: x1.5, x2, x2.5, x3, factor 2.25". | New facts: a worked example of the best group (1.5 to 3) with result 2.25 (my arithmetic: (1.5+2+2.5+3)/4 = 2.25; consistent). Score values on the bars are not readable. Grey bars are the middle group, as I read it. |
| 8:50-9:08 | Chart: captions "it re-tunes itself", "teal = uptrend", "red = downtrend". A signal flip with a circle. | |
| 9:00-9:18 | Bars: "score 4 or more: won 41%" and "score 0 to 3: won 36%". Caption "and made more per trade". | Figures confirmed with some digit doubt (41 or 48, 36 or 38). Spoken: 41 and 36. |
| 9:18-9:35 | Chart with "score 8" label on a flip (a winner) and a chart with a low-score flip that fades (a loser). Captions "skip low scores - trail with the line", "tight range = flip, flip, flip". | Winner and loser example, one each. |
| 9:38-9:55 | Settings box: factor range 1 to 5, step 0.5; performance memory 10; "steadier line: minimum factor 2"; caption "fewer flips - later entries". | Matches the words. |
| 9:40-9:50 | Title card "Number 1 - AI Trend Detector". | |
| 9:50-10:40 | Chart with a cyan/purple cloud and an oscillator pane; caption "a real neural network - trained on your chart". A column of coloured cells "30 bars x 3" with three colour tags "return", "adaptive MA", "distance". A chart with caption "8 bars later" and a line from one candle; candles recoloured cyan/purple/grey with captions "up = bull / down = bear / small = neutral". A network diagram: input matrix, "convolution", "average pool", "hidden layer", "output" with bars for bear, neutral, bull (values like 12 / 18 / 70 percent, small). | The network diagram and the "30 x 3" input are shown but not given as numbers beyond what is said. Output bar numbers cannot be read reliably. |
| 10:40-11:00 | Captions "low = bullish pressure", "the cloud leans to the network's side". Chart with a cyan triangle below price at the low of a fall (circle on a cyan triangle) and several cyan triangles on the way up. | Triangles are drawn at local lows; all shown cases lean towards winners. |
| 11:00-11:15 | Bars: "purple triangles 1563(?)" and "cyan triangles 293(?)"; caption "about 5x more purple - the levels aren't symmetrical". | Counts are blurry; purple reads about 1560, cyan about 290. The ratio matches "about five times". |
| 11:15-11:35 | Dashboard table: "Neuralib / overbought / signal / risk: potential pullback / confidence: falling ...". Caption "thin line = the same: confidence". | The dashboard has a Risk row ("potential pullback") which the words do not mention. |
| 11:35-11:55 | Chart with a yellow shaded area labelled "warm-up - no line yet". | Shows the warm-up region. |
| 11:55-12:10 | Caption "on their own no edge". Bar: "triangles that reached 2:1: 35%" (could be 36% or 33%). | Figure for triangles alone. |
| 12:10-12:20 | Caption "with the trend: much better". | |
| 12:15-12:40 | Chart with a red SuperTrend line above price and a pane below with the oscillator; captions "SuperTrend AI = direction" and "AI Trend Detector = timing". Rules card: "SuperTrend AI sets the side: teal = longs, red = shorts"; "a triangle in that direction"; "enter on the close - stop 1.5 ATR - target 3 ATR (2:1)". | Rule card confirms the numbers. |
| 12:45-12:55 | Bars: "with SuperTrend AI won 45%" (green) and "against it won 31%" (red). Caption "a real edge vs a losing system (at 2:1)". | Figures confirmed. No counts. |
| 12:55-13:20 | Chart with a purple triangle on a bounce under a red line, a short trade box with "stop", "target", "2R" in the green zone; caption "red = shorts only". Then a teal-trend chart with several purple triangles, one circled; caption "teal trend + purple triangle = against it: skip". | One winner, one skipped losing case. The short box label "2R" is readable; stop/target price labels are not. |
| 13:20-13:45 | Alert card: "Create alert - condition: AI Trend Detector [Alien_Algorithms] - Trend detector oversold triangle (and a second alert for the overbought triangle)". Captions "alert fires - check the SuperTrend AI colour", "matches = trade - doesn't = wait". | Author handle for the neural-network indicator as shown: Alien_Algorithms. |
| 13:45-14:05 | Three rule cards: "same small risk every trade: 0.5% - 1%"; "don't stack tools that measure the same thing"; "AI adapts: when the market changes, trade smaller". Captions "45% win rate - 5 losses in a row will happen", "pair a trend tool with a timing tool", "give it time - trade smaller". | |
| 14:05-14:20 | Recap: mini cards 5 to 1 with ticks and captions "very little AI", "no AI - great stop", "rules - trade plans", "real clustering", "real neural net". | |
| 14:20-14:33 | Captions "AI is not seeing the future", "combine tools - manage risk", "all five: free on TradingView", "test on a demo account first", "subscribe to TradeIQ". | Promotion only. |

## 3. Instruments, timeframes, indicators and settings readable on screen

| Item | Value | Notes |
|---|---|---|
| Instrument / symbol | None readable | All charts lack symbol, axis and dates. Consistent with simulated data. |
| Timeframe | None readable | No bar size is shown on any chart. |
| Data set label | "180 charts x 900 candles", rows "trending / swinging / ranges"; caption "simulated data - not a promise of future results" | 1:08-1:27 |
| Pro Scalper AI | Weights panel: trend 0.3 (up to 1.5), volatility 0.2 (up to 2), momentum 0.3, volume 0.2 (fixed); signal levels 25, ADX 20; HTF filter 15m | Small text, may be misread |
| Neural Trend Predictor | Hull length 14 (code snippet and caption "Hull MA 14"); shield 2 x ATR; noise filter multiplier 2 to 3 | |
| Pattern Scanner AI | Swing 5 candles each side; double top within 1 ATR; target 2 = 1.6x; min R:R 0.8 to 1.2 | |
| SuperTrend AI | Factor range 1 to 5, step 0.5; performance memory 10; minimum factor 2 for a steadier line; score 0 to 10 | |
| AI Trend Detector | 30 bars x 3 inputs; label 8 bars later; zones below 18 and above 65 (spoken; I did not see the numbers on screen); alert author handle on screen: Alien_Algorithms | |
| Combination rule card | Stop 1.5 ATR, target 3 ATR (2:1), enter on the close | |

## 4. Result panels readable on screen

All panels are produced bar graphics. No panel shows the number of trades unless stated.

| Time | Panel | Figures |
|---|---|---|
| 3:14 | Pro Scalper | strong buys won 44%; strong sells won 26% |
| 6:55 | Pattern Scanner, default settings | reached target 1: 61%; average win 0.74R; average loss 1.00R; caption "default settings: only just broke even" |
| 7:10 | Pattern Scanner, min R:R 0.8 to 1.2 | patterns 2341 to 300; average R per trade +0.06R to +0.25R (digits may be misread) |
| 9:05 | SuperTrend AI | score 4 or more won 41%; score 0 to 3 won 36% (digits may be misread) |
| 11:05 | Triangle counts | purple about 1560; cyan about 290 (blurry) |
| 11:55 | AI Trend Detector alone | triangles that reached 2:1: 35% (could be 36%) |
| 12:45 | Combination | with SuperTrend AI won 45%; against it won 31% |

No panel shows costs, a profit factor, total R, drawdown, a per-regime split (trending vs swinging vs ranging), or a count of the 180 charts per figure.

## 5. Real charts or drawings; winners or losers

- All chart snippets look like TradingView-style renderings of generated candles: no symbol, no axis, no dates. I cannot confirm they are the same 180 charts; the description says the test data are simulated, so none is a real market chart.
- The paths drawn as test samples (1:08) are simple lines, not candles.
- Examples shown, by my count: winners about 7 (Pro Scalper strong buy rise; Neural Trend Predictor long trail; Pattern Scanner double bottom to target 1; SuperTrend AI high score; AI Trend Detector cyan triangles in a rise; combination short; the "2R" short box). Losers or "skip" cases about 5 (choppy buy-sell-buy-sell chart; double top that fails; low-score SuperTrend flip that fades; tight-range flips; triangle against the trend). So the video shows some losers, but each is picked to make a teaching point.
- Number of charts or trades behind any single example: NOT shown.

## 6. Where the pictures contradict or complete the words

- Completes: the weights panel for Pro Scalper (not spoken); average win 0.74R and loss 1.00R for Pattern Scanner; pattern counts 2341 to 300 and +0.06R to +0.25R; the "900 candles" figure; the factor-2.25 worked example; the dashboard "risk / potential pullback" row for the neural indicator; the alert author handle.
- Completes: the "simulated data" caption (1:20) that the spoken words never state.
- Contradiction: none found with the spoken numbers. Small differences of reading: triangles alone 35% on screen vs "about a third" spoken (compatible); the spoken "a couple of hundred candles warm-up" is shown as a shaded block.
- Not shown anywhere: costs, market name, timeframe, trade counts for win rates, any held-out data, any repaint or look-ahead check.
- Possible misreads: all small numbers in bar panels (blurred stills of 320 x 180 pixels); the weights panel digits; the dashboard row values; the stop and target labels on trade boxes.
