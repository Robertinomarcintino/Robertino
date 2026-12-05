# Notes: "5 AI Indicators on TradingView, Tested: Which Ones Actually Learn?" (video id jK1LxA9kJ_U)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Companion file: `pictures_jK1LxA9kJ_U.md` (what the stills show; a few figures below were read from there and are marked "on screen").

---

## 1. Source and limits

- Source: YouTube video, 14:33, channel TradeIQ, published 2026-10-28. Read: the full spoken text (357 lines), the info file (title, description with chapter list and a "how I tested" paragraph), and all 20 sheets of stills.
- Auto-captions. Garbled words are listed in section 8.
- All claims are the video's own. None was checked here. Nothing was re-run.
- Most important limit, from the description (not from the words): the tests ran on **simulated** "BTC-style" charts, not on real market history. The description says so; a caption on screen says "simulated data - not a promise of future results" (about 1:20). The spoken words only say "charts".
- The video says the numbers are for comparing indicators with each other, not a promise of results (1:16-1:24).
- The maker "rebuilt" each indicator from its published code. For one indicator (the neural-network one) the description says the library internals are not published, so the maker's version uses "standard defaults". So the tested versions are the maker's rebuilds, not the original scripts.
- Promotion: a "Master Kit" link at the top of the description; "subscribe" at the end. Noted, not followed. Links to the five scripts are in the description; not followed.
- Time stamps are m:ss from the caption file.

## 2. What the video says, in order

| Time | Content |
|---|---|
| 0:00-0:34 | Five popular "AI" indicators, all free. Maker opened the code, rebuilt them, tested on the same charts. Claims: two really learn (one is a real neural network, the other uses clustering); three have no learning. One of the simple ones is "very useful". |
| 0:35-1:00 | Three meanings of "AI" on a chart: (1) machine learning, a model trained on past candles and updated as candles close; (2) optimisation, many settings tried at once and the recently best ones picked; (3) just a name, fixed formulas with "AI" in the title. |
| 1:01-1:26 | Test set-up: 180 charts (trending, swinging, ranging), the same simple rules with a stop and an exit for every signal. |
| 1:28-3:39 | Number 5, Pro Scalper AI. |
| 3:44-5:34 | Number 4, AI Neural Trend Predictor. |
| 5:37-7:35 | Number 3, Pattern Scanner AI. |
| 7:41-9:38 | Number 2, SuperTrend AI (clustering). |
| 9:40-11:35 | Number 1, AI Trend Detector (neural network). |
| 11:40-12:57 | The combination: SuperTrend AI for side, AI Trend Detector triangles for timing. |
| 12:59-13:40 | Three risk rules (small fixed risk; do not stack tools that measure the same thing; adaptive tools can lag a regime change). |
| 13:42-14:28 | Recap and sign-off. |

## 3. The indicators

Common test conditions are in section 5. "Learns?" is the video's own label. Author names are as written in the video info/description.

### 3.1 #5 Pro Scalper AI (author on screen/description: BullByte)

| Item | Value given | Time |
|---|---|---|
| What it computes | One oscillator in its own pane, a blend of four parts: trend strength (ADX), momentum, volatility (ATR), volume (on-balance volume). Weights change with the market: trend gets more weight when ADX is strong, volatility more when it is high. Two threshold lines widen when the oscillator is jumpy, tighten when calm. A dashboard shows ADX, oscillator value, a Hull trend, volume reading, current signal. On screen (weights panel, small text, may be misread): trend 0.3 times up to 1.5; volatility 0.2 times up to 2; momentum 0.3 and volume 0.2 fixed | 1:32-2:12 |
| Learns? | No. Level 3 ("just a name"). The only "AI" part is an optional forecast: a straight line fitted through recent closes, projected 2 bars ahead, off by default | 2:12-2:26, 3:36-3:42 |
| Signal rule (as described) | Early buy: oscillator crosses 25. Strong buy: oscillator also breaks the upper threshold, price is above the Hull moving average, and ADX is above 20. Sells are the mirror. Signal is latched: it stays until a clear opposite signal | 2:26-2:47 |
| Code finding | Momentum setting is never read (menu names and code names do not match), so momentum always adds zero. Volatility part almost always reads negative, so the line leans bearish | 2:59-3:13 |
| Market / timeframe tested | Simulated BTC-style charts, 900 candles (section 5). The video says "fast charts like it was built for"; the higher-timeframe filter uses the 15-minute trend. Timeframe of the test: NOT GIVEN | 3:20-3:33 |
| Entry | NOT GIVEN as a test rule (see section 5) | |
| Stop / target / exit | NOT GIVEN | |
| Position size | NOT GIVEN | |
| Settings named | Higher-timeframe filter on (allows signals only in the 15-minute trend direction). Momentum mode, length, thresholds other than 25 and ADX 20: NOT GIVEN | 3:26-3:33 |

### 3.2 #4 AI Neural Trend Predictor (author: identityKa)

| Item | Value given | Time |
|---|---|---|
| What it computes | A Hull moving average, length 14, with a "shield" of 2 times ATR around it. In an uptrend the line sits below price and can only move up. When price closes through the shield, the trend flips and a buy or sell label prints. Small dashboard with trend and a "dangerous" warning for choppy markets | 3:47-4:32 |
| Learns? | No. "There's no neural network inside." Level 3 | 3:47-3:53 |
| Use as the video suggests | Trend filter plus trailing stop: longs only while the line is green, shorts only while red, the line is the stop; a close beyond the line is the exit | 4:34-4:54 |
| Weakness | Sideways market: repeated buy/sell flips, each costing a little. The "dangerous" warning fires only when ATR falls well below its average, which happened on less than 1% of candles in the maker's tests. The maker's advice is to look at the chart: if labels are bunched, step aside | 4:54-5:18 |
| Setting | Noise filter multiplier: raising it from 2 to 3 cut the number of flips by about 40% in the tests | 5:20-5:32 |
| Market / timeframe | NOT GIVEN beyond section 5 | |
| Entry / stop / target / exit in the test | NOT GIVEN. (The video only describes the trailing-line use above.) | |
| Position size | NOT GIVEN | |
| Result figures for this indicator | Only the two above (under 1% dangerous; about 40% fewer flips). No win rate or R figure given | |

### 3.3 #3 Pattern Scanner AI (author: AlgoCode)

| Item | Value given | Time |
|---|---|---|
| What it computes | Finds swing highs and lows (5 candles each side), then checks them against: double and triple tops and bottoms, head and shoulders, rising and falling wedges. Double top: two highs within 1 ATR with a low between (the neckline). Head and shoulders: three highs, middle clearly higher, shoulders about level. Wedge: three rising or falling highs and lows squeezing together | 5:46-6:17 |
| Learns? | No. "Pure rules." Level 3 | 5:40-5:46 |
| Signal | Not the pattern itself. A candle must close through the neckline with its body beyond the level (breakout) | 6:17-6:26 |
| Trade plan it draws | Entry at the neckline; stop beyond the pattern; target 1 at the pattern height; target 2 at 1.6 times that height; a retest level for a better price | 6:27-6:41 |
| Result, default settings | About six in ten patterns reach target 1. Average win smaller than average loss (stops wide). Overall "only just broke even". On screen: reached target 1: 61%; average win 0.74R; average loss 1.00R (digits may be misread) | 6:49-7:01 |
| The one setting | Minimum reward-to-risk: default 0.8; raise to 1.2. Far fewer patterns, about one in eight of before; those that remain "paid four times as much" on average. On screen: patterns 2341 to 300; average R per trade +0.06R to +0.25R (digits may be misread) | 7:01-7:17 |
| Failed example | A double top breaks its neckline, the short triggers, price snaps back above into the stop | 7:17-7:27 |
| Market / timeframe | NOT GIVEN beyond section 5 | |
| Position size | NOT GIVEN | |
| Judgment | "Use it as a map... Your job is to be picky." Which patterns to take: left to the trader | 7:27-7:35 |

Note (mine): the spoken "four times as much" and the on-screen +0.06R to +0.25R agree (0.25 / 0.06 is about 4).

### 3.4 #2 SuperTrend AI (Clustering) (author: LuxAlgo)

| Item | Value given | Time |
|---|---|---|
| What it computes | Runs nine SuperTrend lines at once, factors 1 to 5. Keeps a score for each on recent candles (long while price rose raises the score; wrong side lowers it). K-means clustering splits the nine scores into three groups (best, average, worst). It averages the factors in the best group; that average is the SuperTrend drawn. A trailing stop line (teal up, red down) and a softer follower line. Each flip prints a signal with a performance score from 0 to 10 | 7:44-8:48 |
| Learns? | Yes, level 2 type ("really does use a machine learning method"; it retunes itself from whichever settings worked lately). The words use "machine learning" and "optimisation" separately in the opening (0:40-0:55); the video places this one among the two that "learn" | 7:44-8:30 |
| How "learning" was judged | NOT GIVEN. The video explains the mechanism, not a test of whether learning helps | |
| Score result | Signals with score 4 or more won about 41% of the time vs 36% for low scores, and made more per trade. On screen: "score 4 or more: won 41%; score 0 to 3: won 36%" (digits may be misread). "Won" is defined by the common test rule, which is NOT GIVEN | 8:48-8:58 |
| Use | Skip low-score signals; use the line as a trailing stop. In a tight range it flips back and forth; the score is the warning | 9:09-9:22 |
| Settings | Factor range 1 to 5, step 0.5, performance memory 10 (defaults, "good"). Raise minimum factor to 2 for a steadier line: fewer flips, later entries | 9:23-9:36 |
| Worked example on screen | Best group factors 1.5, 2, 2.5, 3 averaging to 2.25 (on screen; "factor 2.25") | pictures file |
| Entry / stop / target in the test | NOT GIVEN | |
| Position size | NOT GIVEN | |

### 3.5 #1 AI Trend Detector (Adaptive Signals) (author on screen/description: Alien_Algorithms / NeuraLib Machine Learning)

| Item | Value given | Time |
|---|---|---|
| What it computes | A small neural network trained on the chart inside TradingView. Each candle it looks at the last 30 bars; three inputs per bar: the return, an adaptive moving average, and the distance of price from that average. Labels the past: eight bars after each candle it checks where price went versus normal volatility: up = bull, down = bear, small = neutral. Network: a convolution layer, a small hidden layer, three outputs (bear, neutral, bull). Trains every 4 bars on the last 60 examples | 9:46-10:25 |
| Output | One oscillator 0 to 100. Low = bullish pressure, high = bearish. Cyan low, purple high. A moving average with a "cloud" on the price chart. Dashboard: state (oversold / overbought / balanced), signal value, confidence; a thin line shows confidence over time | 10:25-11:12 |
| Triangles | Cyan triangle when the oscillator turns up inside the oversold zone below 18. Purple triangle when it turns down inside the overbought zone above 65. Levels are not symmetrical. Purple about five times more common than cyan. On screen: purple about 1560, cyan about 290 (digits unclear) | 10:41-11:02 |
| Learns? | Yes: "the real thing". Judged by: NOT GIVEN (the video describes the training; it does not test whether it improves over time) | 9:43-9:48 |
| Warm-up | First couple of hundred candles on a fresh chart are warm-up; line appears after training | 11:13-11:22 |
| Result on its own | "Only average": about a third of triangles reached a 2:1 target. "No edge." On screen: 35% (or 36%; digits unclear) | 11:24-11:30 |
| With the trend | "Did much better" (see section 4) | 11:30-11:35 |
| Training details NOT GIVEN | Learning rate, number of hidden units, number of epochs, random seed. The description says the network uses "standard defaults" | |
| Looks ahead? | The video says the labels use bars 8 candles later; it says the network trains on past examples. Whether the label step leaks future bars into the current signal: NOT GIVEN. (mine: the label for a candle is only known 8 bars later; the video says nothing about how that is handled.) | 10:00-10:25 |

## 4. The combination ("the one that worked best")

| Element | Value given | Time |
|---|---|---|
| Side filter | SuperTrend AI colour: teal = longs only, red = shorts only | 11:44-11:54 |
| Trigger | A triangle from AI Trend Detector in that direction: cyan triangle in an uptrend, purple in a downtrend | 11:54-12:01 |
| Entry | "Enter on the close" (of the triangle candle, as I read it; the word "close" alone is given) | 12:02-12:05 |
| Stop | 1.5 ATR away | 12:05-12:08 |
| Target | 3 ATR (2:1) | 12:08-12:11 |
| ATR length, which bar's ATR, exit if neither is hit, time stop | NOT GIVEN | |
| Result | Triangles that agreed with SuperTrend AI won about 45% at 2:1; against the trend 31% (on screen 45% and 31%, digits may be misread). Caption on screen: "a real edge vs a losing system (at 2:1)" | 12:11-12:21 |
| Example shown | Red SuperTrend, purple triangle on a bounce, price drops to target. A counter-example: a triangle against the trend, which the filter would skip | 12:23-12:38 |
| Alerts | Create two alerts on the AI Trend Detector, one for each triangle. When one fires, look at the SuperTrend AI colour; if it matches, take the trade, else wait | 12:39-12:57 |
| Market, timeframe, number of trades | NOT GIVEN (the 45% and 31% have no stated count) | |
| Position size | Risk "half a percent to 1% of your account" per trade (advice, 13:01-13:08) | |

Note (mine): at 2:1 reward-to-risk, the break-even win rate is one third before costs. The video itself calls 31% "a losing system" and 45% "a real edge"; it does not do this arithmetic. Costs are not mentioned (section 5).

## 5. Test conditions (as the video and description give them)

| Item | What is given | Time/source |
|---|---|---|
| Market | "180 simulated BTC-style charts" (description); spoken: "180 charts" | 1:06; description |
| Data | Simulated, not real prices (description and on-screen caption) | description; on screen |
| Mix of regimes | Trending, swinging, ranging. Share of each: NOT GIVEN. On screen: a grid of 5 sample paths for each of the three types (pictures file) | 1:08-1:11 |
| Length | 900 candles per chart (description; on-screen "180 charts x 900 candles") | description |
| Timeframe | NOT GIVEN (simulated candles have no stated bar size) | |
| Period | None (simulated) | |
| Entry / stop / exit rule | "The same simple rules with a stop and an exit" for every signal. Values: NOT GIVEN, except for the combination (1.5 ATR / 3 ATR) | 1:13-1:16 |
| Number of trades per indicator | NOT GIVEN in words. On screen only for Pattern Scanner (2341 patterns at default, 300 at minimum 1.2) | |
| Costs, spread, slippage, fees | NOT GIVEN. Not mentioned | |
| Variants tried | At least: default vs changed setting for Pattern Scanner (0.8 vs 1.2), noise filter 2 vs 3, SuperTrend score split, combination vs against-trend. Total number of variants tried: NOT GIVEN | |
| Data kept unseen | NOT GIVEN. No out-of-sample or holdout is mentioned. The "best settings" were reported from the same charts | |
| Repaint / look-ahead | Not discussed for the five scripts. NOT GIVEN | |
| Signal-to-signal overlap | Whether a new signal while a trade is open is taken: NOT GIVEN | |
| Rebuild fidelity | Rebuilt from published code; the neural-network library internals are not published, so "standard defaults" were used (description) | description |
| Statement on meaning | "They compare the indicators fairly. They're not a promise of future results" | 1:16-1:24 |

## 6. Every number or result claim in the video

| Claim | Time |
|---|---|
| 5 indicators; 180 charts; 900 candles each (description) | 0:00, 1:06 |
| Pro Scalper AI: strong buys won 44% of the time; strong sells won 26% | 3:15-3:21 |
| Pro Scalper AI: ADX above 20 and oscillator cross 25 used in signal rule; higher-timeframe filter uses 15-minute trend | 2:26-3:33 |
| Neural Trend Predictor: Hull length 14; shield 2 times ATR; "dangerous" on less than 1% of candles; noise multiplier 2 to 3 cuts flips about 40% | 3:55-5:32 |
| Pattern Scanner: swing = 5 candles each side; double top = highs within 1 ATR; target 1 = pattern height; target 2 = 1.6 times height | 5:50-6:38 |
| Pattern Scanner: about six in ten reach target 1; average win smaller than average loss; default only just broke even (on screen 61%, 0.74R, 1.00R) | 6:49-7:01 |
| Pattern Scanner: min reward-to-risk 0.8 to 1.2; about 1 in 8 patterns left; average "paid four times as much" (on screen 2341 to 300; +0.06R to +0.25R) | 7:04-7:17 |
| SuperTrend AI: nine SuperTrends, factors 1 to 5; three clusters; score 0 to 10; score 4 or more won about 41% vs 36% lower; made more per trade | 7:59-8:58 |
| SuperTrend AI defaults: factor range 1-5, step 0.5, memory 10; min factor 2 gives fewer flips | 9:23-9:36 |
| AI Trend Detector: 30 bars, 3 inputs per bar, label after 8 bars, retrain every 4 bars on last 60 examples, zones below 18 and above 65, purple about 5 times more than cyan, warm-up a couple of hundred candles | 9:51-11:22 |
| AI Trend Detector triangles alone: about a third reached 2:1; no edge | 11:24-11:30 |
| Combination: stop 1.5 ATR, target 3 ATR; with SuperTrend AI about 45%; against 31% | 12:02-12:21 |
| Risk rule: 0.5% to 1% per trade; with a 45% win rate five losses in a row will happen | 13:01-13:13 |

Losing / weak results the video itself reports: Pro Scalper sells 26%; Pattern Scanner default about break-even; AI Trend Detector alone "no edge"; triangles against the trend 31%. Winners: Pro Scalper strong buys 44% (video says to weigh buys more), Pattern Scanner with higher minimum R, SuperTrend high scores, the combination. The Neural Trend Predictor has no win-rate figure.

The video does not say what the win rates mean in money terms for the 44%, 26%, 41%, 36% figures (the target and stop used are NOT GIVEN). Only the "2:1" figures state a ratio.

## 7. What is left to the eye (judgment) rather than a rule

- Neural Trend Predictor: "check the chart yourself; if labels are bunched together, step aside" (5:13-5:20). No numeric rule for choppiness.
- Pattern Scanner: "be picky" among patterns (7:30-7:35). No selection rule beyond the min reward-to-risk number.
- SuperTrend AI: "skip the low scores". The cut between low and high is given as 4 in the figure only (8:48-8:58); the instruction itself is loose (9:12-9:16).
- Combination: "glance at the SuperTrend AI colour" at alert time (12:47-12:52). Which colour counts when the line has just flipped: NOT GIVEN.
- Risk rule 3: "give it time and trade smaller" after a regime change (13:38-13:40). No rule for detecting a change.
- Indicators were "rebuilt" by the maker; any judgment calls in the rebuild are not shown.

## 8. Garbled caption words

- "BullBite" (1:28) means BullByte (description). "Identity Ca" (3:47) means identityKa. "Lux Algo" ok. "Neuralab" (9:40) is NeuraLib or Alien_Algorithms (description and on-screen text). "Supertrend" and "Super Trend" are the same thing.
- "a 45% win rate" at 13:10 is a spoken example about risk, tied to the combination; it is the 45% above.
- No other caption words were found that change the meaning.

## 9. Possible edge cards

Idea list only. No ranking, no advice, no schedule. Every "not given" value would have to be asked of the project owner, never invented. Claims are the video's; none was checked.

### Card A. Trend filter plus oscillator-turn trigger (the "combination")
- Reason the video gives: a timing signal works better when it agrees with the trend; two tools that measure the same thing are not two confirmations (12:11-12:21, 13:16-13:26).
- Exact rules given: side from SuperTrend AI colour (teal = long only, red = short only); entry on a triangle in that direction (cyan in up, purple in down: oscillator turns up inside below-18 zone, or turns down inside above-65 zone); enter on the close; stop 1.5 ATR; target 3 ATR.
- Not given: ATR length; the oscillator's own exact formula and training settings (network details); the SuperTrend AI score threshold (if any) for this use; what "turns up" means numerically (one bar? threshold cross?); bar size; markets; session filter; exit if neither level is hit; whether a second signal is taken while a trade is open; costs; position size (only advice 0.5%-1%).
- Data a test would need: real OHLC bars on a stated market and timeframe with enough history for the network warm-up (a couple of hundred bars) and for a held-out period. (mine) Reproducing the neural network exactly would need the library internals, which the description says are not published.

### Card B. SuperTrend with clustered factor (nine factors, k-means best group)
- Reason given: the best factor changes with the market, so using whichever factors worked recently should follow price better (7:49-8:30).
- Exact rules given: nine SuperTrends with factors from 1 to 5 in steps of 0.5; score each on recent candles (raise if on the right side of the next move, lower if wrong); sort the scores into three groups with k-means; average the factors of the best group; plot that SuperTrend; performance memory 10; flip prints a signal with a 0-10 score; low scores skipped; line used as trailing stop.
- Not given: ATR length of the SuperTrends; how the score is scaled to 0 to 10; the exact score formula (only the idea); the cut for "low" except the 4-and-above figure; entry and exit rule for the 41% / 36% figures; market and timeframe; costs.
- Data: real OHLC bars, any market and timeframe the owner picks.

### Card C. Hull moving average with 2 ATR shield (trailing line, trend flip)
- Reason given: it turns fast with little lag; the shield ignores small pullbacks; the line itself is a stop (3:55-4:54).
- Exact rules given: Hull MA length 14; band 2 times ATR; in an uptrend the line can only move up; trend flips when price closes through the shield; long while green, short while red; exit on the flip. Noise multiplier 3 is the alternative setting (fewer flips by about 40%).
- Not given: ATR length; which price the Hull uses; how the shield is placed relative to the Hull line (the video says the line trails below price in an uptrend); entry timing after a flip; any filter for choppy markets (judgment only); markets; timeframes; costs; position size.
- Data: real OHLC bars.

### Card D. Pattern breakout with minimum reward-to-risk filter
- Reason given: stop and target geometry of classic patterns, plus requiring a better reward-to-risk filters out wide-stop patterns (6:49-7:17).
- Exact rules given: swing = 5 candles each side; double top/bottom = two extremes within 1 ATR with an opposite swing between (neckline); head and shoulders (middle clearly higher, shoulders about level); wedges (three rising or falling highs and lows squeezing); signal = a candle body closing beyond the neckline; entry at the neckline; target 1 = pattern height; target 2 = 1.6 times height; minimum reward-to-risk 0.8 default, 1.2 alternative.
- Not given: ATR length; the exact stop placement ("beyond the pattern"); how "clearly higher" and "about the same level" are measured for head and shoulders; wedge slope and contraction rules; triple top/bottom tolerance; which target the 61% refers to beyond "target 1"; exit if neither is hit; the retest rule; how much of the position is closed at target 1; markets; timeframes; costs.
- Data: real OHLC bars with enough history for swing detection.

### Card E. Composite oscillator with latched signal (Pro Scalper AI)
- Reason given: blends trend, momentum, volatility and volume with adaptive weights; the latched state avoids flipping (2:00-2:47). The video itself says the AI part is almost nothing and the momentum term is dead.
- Exact rules given: early buy when the oscillator crosses 25; strong buy when it also breaks the upper threshold, price is above the Hull MA and ADX is above 20; sells are mirrors; latched until the opposite clear signal; optional higher-timeframe filter (15-minute trend).
- Not given: the oscillator formula (only the four inputs and weights read from a small on-screen panel; digits may be wrong); threshold width rule; ADX and Hull lengths; oscillator scale; stop, target, exit; markets; timeframe; costs.
- Data: real OHLC bars with volume (on-balance volume is one input).

### Card F. Asymmetry of buys and sells (a claim, not a rule)
- The video reports strong buys won 44% vs strong sells 26% and says the line leans bearish because of a code fault. Whether a long-only use is better cannot be written as a rule without the test rules, which are NOT GIVEN. Listed only so it is not lost.
