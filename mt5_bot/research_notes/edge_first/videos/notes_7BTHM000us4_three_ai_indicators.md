# Notes: "The 3 BEST AI Indicators on TradingView - Ranked Worst to Best (With Proof!)" (video id 7BTHM000us4)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Companion file for the pictures: `pictures_7BTHM000us4.md`.

---

## 1. Source and limits

- Source: channel "Flux Charts", video dated 2026-10-10, length 12:35. Read: the full spoken text (332 lines, 0:00 to 12:33) and the info file (title, description, chapter list).
- The channel sells its own indicators. The video is partly an advertisement for a paid indicator (see section 7).
- Auto-captions. Garbled or doubtful words:
  - "KN&N" (5:08) means KNN (k-nearest neighbours).
  - "flexcharts.com" (11:41) is the channel's own site, spelled "fluxcharts" in the description.
  - "[music]" and "snorts" are caption noise.
  - No other garbled words that change the meaning.
- All claims are the video's own. None was checked here.
- The video gives no market, period, cost or variant count for the first two rankings (see section 5). "Across hundreds of trades" (0:28) is said of all three tools together; later each tool gets only "a run of" or "a series of" trades.
- Time stamps are m:ss from the caption file.

## 2. What the video says, in order

| Time | Content |
|---|---|
| 0:00-0:34 | Claims most "AI" indicators on TradingView are old indicators with an AI label. Says three were picked that run real machine learning, "tested across hundreds of trades" and ranked weakest to best. |
| 0:34-2:41 | Rank 3: a free indicator, "Machine Learning Neural Network Engine". A small neural net trained live on the chart, plus a trend model it is compared with, plus a "crisis" layer. Gives a state (long, watch, cash). Daily chart only. |
| 2:41-5:18 | Rank 2: a free indicator, "AI SuperTrend (KNN Machine Learning)". Prints a probability label when SuperTrend flips. Test rule and win rate given. |
| 5:18-8:06 | Rank 1: a free indicator, "Support and Resistance Logistic Regression" by Flux Charts. Prints a probability next to each support or resistance level. Test rule and win rate given. |
| 8:06-8:48 | "Two problems all three share": each works only one way; testing by hand is slow. |
| 8:48-11:44 | Bonus: the channel's own paid indicator "SFX Algo" and its backtest tool. Two backtest results shown (gold 15-minute, dollar-yen 30-minute). |
| 11:44-12:33 | Closing: "AI" on a label means nothing by itself; start with the free level indicator; promotion of the paid one. |

## 3. Rule elements, indicator by indicator

### 3.1 Rank 3: "Machine Learning Neural Network Engine" (0:34-2:41)

| Element | Value given | Time |
|---|---|---|
| Name, author | Name as given. Author: NOT GIVEN in words | 2:34 |
| What it computes | Small neural network trained live on the chart; reads trend structure, momentum, volatility; checked live against an independent trend model; its weight falls when it does worse than that model; a "crisis" layer watches market stress and can switch the whole thing to a defensive state | 0:34-1:13 |
| Market | NOT GIVEN | |
| Timeframe | Daily only ("built exclusively for the daily") | 2:12 |
| Time of day | NOT GIVEN | |
| Entry | When the state turns to long | 1:51 |
| Stop | None. "No fixed stop-loss or take-profit" | 1:43 |
| Target | None | 1:43 |
| Exit | When the state turns to "watch" or "cash" | 1:53 |
| Position size | NOT GIVEN | |
| Filters | NOT GIVEN | |
| Settings | NOT GIVEN in words | |
| Shorts | None; only three states: long, watch, cash | 2:21 |

### 3.2 Rank 2: "AI SuperTrend using KNN machine learning" (2:41-5:18)

| Element | Value given | Time |
|---|---|---|
| Name, author | Name as given; author NOT GIVEN in words | 5:08 |
| What it computes | Takes the ordinary SuperTrend. At each flip it measures momentum, volatility and stretch of price from its average, compares that mix with "thousands" of past similar moments, and prints the share of those that led to a real trend as a probability | 2:41-3:30 |
| Market | NOT GIVEN | |
| Timeframe | NOT GIVEN | |
| Time of day | NOT GIVEN | |
| Entry | At a SuperTrend flip when the printed probability is above 70% ("confidence threshold") | 4:19-4:24 |
| Stop | At the SuperTrend line itself | 4:24-4:26 |
| Target | None stated; exit instead (next row) | |
| Exit | The moment SuperTrend flips against the trade | 4:26-4:30 |
| Position size | NOT GIVEN | |
| Filters | The probability threshold is the filter | 4:12 |
| Settings named | Number of neighbours (K), how far back it searches, confidence threshold. Values: NOT GIVEN in words. Long or short side: not stated; flips in both directions are implied (a "bullish" flip is shown) | 4:03-4:14 |
| SuperTrend parameters (length, factor) | NOT GIVEN | |

### 3.3 Rank 1: "Support and Resistance Logistic Regression" by Flux Charts (5:18-8:06)

| Element | Value given | Time |
|---|---|---|
| Name, author | As given in title; "Flux Charts" (8:00) | 8:00 |
| What it computes | Scans every pivot point on the chart. Uses logistic regression to give the probability that price will respect each level, from how similar levels behaved in the past. The percentage is printed next to the level. A "retest" label prints when a level holds, a "break" label when it fails | 5:36-6:25 |
| Market | NOT GIVEN ("any chart and any market", 8:14) | |
| Timeframe | NOT GIVEN ("any time frame", 5:24) | |
| Time of day | NOT GIVEN | |
| Entry | On a retest label at a level with probability above 70%. Long at support, short at resistance | 6:46-6:53, 7:20-7:29 |
| Stop | "Just beyond" the level (just below support, just above resistance). Distance: NOT GIVEN | 6:53, 7:09, 7:26 |
| Target | Fixed at 2 times the risk | 6:56-6:58 |
| Exit | By stop or target only; time exit NOT GIVEN | |
| Position size | NOT GIVEN | |
| Filters | Probability threshold (settings); the video notes it can be raised so only strong levels show; alerts for retests and breakouts exist | 6:31-6:44 |
| Settings | Values NOT GIVEN in words (see pictures file for values read on screen) | |
| Pivot definition, retest definition | NOT GIVEN (the maker's own logic; not explained) | |

### 3.4 Bonus, paid: "SFX Algo" and "SFX Backtester" (8:48-11:44)

This is the channel's product. Rules are described only in general terms. It is not given as a rule.

| Element | Value given | Time |
|---|---|---|
| What it computes | A weighted score of momentum, volatility and trend alignment, turned into one decision; colored band (blue bullish, red bearish); candles recolored; some signals carry a "plus" rating | 9:04-9:34 |
| Market, timeframe examples | Euro-dollar (chart example, 9:48); gold on 15-minute (10:52); dollar-yen on 30-minute (11:19) | |
| Entry | At the signal; exact condition NOT GIVEN | |
| Stop | One stop plotted at the signal ("structured stop-loss"); how it is placed: NOT GIVEN | 9:40-9:46 |
| Target | Three take-profit levels plotted; how placed: NOT GIVEN | 9:52 |
| Modes | Scalper, day trader, swing; entries, targets and stops adjust "automatically" | 10:13-10:20 |
| Sensitivity | An "AI sensitivity optimizer" adjusts to market conditions: more signals in strong trends, fewer in chop. How: NOT GIVEN | 10:22-10:34 |
| Position size, filters | NOT GIVEN | |

## 4. The reason offered

- The video's reason, paraphrased: ordinary indicators fire the same way whether the move is strong or noise; a probability computed from similar past cases lets you skip the weak ones (2:48-3:42, 5:30-5:52). It says the 90% label means resemblance, not a guarantee, and that when the market shifts, history stops helping (4:46-4:58).
- For the neural-net tool, the reason is that a stress layer reacts before price shows it (1:24-1:41).

## 5. Every number or result claim, with the conditions

| Claim (as the video says it) | Time | Test conditions given |
|---|---|---|
| Over 1,000 results for "AI" in the indicator search | 0:00 | n/a |
| Tool 3 stayed in long through "roughly 70%" of the major uptrends it checked | 2:03 | Market, period, number of uptrends, costs, definition of "major": all NOT GIVEN |
| Tool 3: no stop, no target; entry at state long, exit at state watch or cash | 1:48-1:58 | Result in money or return: NOT GIVEN |
| Tool 2 probability examples: above 90% (strong run followed), a little above 30% (price chopped) | 3:35, 3:51 | Two hand-picked chart examples; market and date NOT GIVEN |
| Tool 2 entry threshold 70%; average win rate "around 60%"; average return "roughly 1.5 times the risk" | 4:19-4:41 | Market, timeframe, period, number of trades ("a series of trades"), costs, SuperTrend settings: all NOT GIVEN. Whether "1.5 times the risk" is an average win or a net figure: NOT GIVEN |
| Tool 1 examples: level scored above 80% (bounce); one below 50% (break); 87% long example (target hit); 92% short example (target hit) | 5:57, 6:12, 7:03, 7:21 | Hand-picked chart examples; market and date NOT GIVEN |
| Tool 1 average win rate "70%", average return "two times the risk"; "best of the three by a clear margin" | 7:35-7:47 | "A run of setups"; number of trades, market, timeframe, period, costs, variants tried: all NOT GIVEN. Retests below the 70% threshold excluded (7:35-7:38) |
| Tool 1 is an "editor's pick" on TradingView; the platform's team "confirmed something real" | 7:50-7:56 | Claim about the platform's review; not checked |
| SFX Algo on gold, 15-minute: 358 trades, win rate around 70%, total profit nearly 89%, max drawdown "just above 20%", profit factor 1.37 | 10:52-11:06 | Market and timeframe given. Period: NOT GIVEN in words (on screen, see pictures file). Costs, slippage, position size, number of variants, unseen data: NOT GIVEN. Repainting: NOT GIVEN |
| SFX Algo on dollar-yen, 30-minute: "over 450" trades, win rate close to 70%, total return nearly 95%, "similar" drawdown and profit factor | 11:19-11:31 | As above |
| "On its own it already gives you a real statistical edge on any chart you trade" (about tool 1) | 12:00-12:05 | No evidence beyond the 70% claim above |

Test conditions common to all: whether data was kept unseen: NOT GIVEN. Whether the indicators repaint or look ahead: NOT GIVEN in the words. (The description of tool 3 on screen says "fully causal", see pictures file.) Number of variants tried before showing the figures: NOT GIVEN. The words say hand testing is slow (8:37-8:45) but do not say how the three shown figures were counted.

## 6. What is left to the eye

- Whether a chart example is a typical case or a chosen one: the video picks single examples (both good and bad) to illustrate the label; how the examples were chosen: NOT GIVEN.
- Tool 3: "major uptrends" is a judgment term. "Watch" state has no rule given.
- Tool 2 and tool 1: how the maker's models decide the probability is not given; the user is told to trust the printed number.
- Tool 1: what a "retest" is; where "just beyond the level" lies; which pivots count.
- Tool 4: nothing in the words is a rule; the signals and levels come from the product.

## 7. Promotion (one line)

The paid indicator SFX Algo and its backtest tool, the channel's website, a community server and social links (description and 11:36-11:44, 12:14-12:23). Not followed.

## 8. Possible edge cards

Only ideas that could in principle be written as exact rules. Not recommended, not ranked, no test scheduled. Everything below is the video's claim, not a result.

### Card A: SuperTrend flip taken only when a "similar past setups" probability is above 70%

- Reason the video gives: most SuperTrend flips fail; a probability from comparing the flip with thousands of past similar moments separates strong trends from chop (2:55-3:42).
- Exact rules given: entry on a flip when the printed probability is above 70%; stop at the SuperTrend line; exit when SuperTrend flips against the trade (4:19-4:30).
- Values NOT given: market; timeframe; SuperTrend length and factor; which features go into the probability (video says momentum, volatility, stretch from the average, no formulas); number of neighbours; look-back window; whether long and short flips are both traded; fill price (flip bar close or next open); costs; position size; whether the price chart used for the "win rate" is the same one the model learned from.
- Data a test would need: bar data of the owner's chosen markets, with enough history for the model to learn without using later bars (and a separate unseen part). Note (mine): the probability model itself is a black box, so a test would need either the exact formula of the original or the owner's own written version of "similar past moments".

### Card B: Support or resistance level retest at a level with probability above 70%, 2R target

- Reason the video gives: a statistical estimate of how likely a level holds replaces a guess drawn from one or two touches (5:28-5:50).
- Exact rules given: enter on the retest label at a level scoring above 70%; long at support, short at resistance; stop just beyond the level; target 2 times the stop distance (6:46-6:58).
- Values NOT given: market; timeframe; pivot length used for finding levels (a value is visible on screen, see pictures file, but the words do not give it); the "target respects" and other settings; what the retest label requires (a wick? a close back across?); the stop buffer; how many bars to wait for the target; fill price; one trade per level or several; costs; position size.
- Data a test would need: bar data with enough history, plus either the original script's exact logic or an owner definition of "level", "retest", "probability".

### Card C: Long-only state follower on the daily chart (stay long while the model state is long)

- Reason the video gives: a model with a stress layer exits before sharp sell-offs (1:24-1:41).
- Exact rules given: enter when the state turns long; exit when it turns watch or cash; no stop, no target; daily timeframe (1:48-1:58, 2:12).
- Values NOT given: market; how the states are computed (the neural net's structure, inputs, training window); thresholds between long, watch and cash; costs; sizing. A result (stays long through "roughly 70% of major uptrends") is the only evidence and says nothing about returns.
- Data a test would need: daily bars; the exact model definition is the blocker.

### Not a card

- SFX Algo (paid): no rule is given in the words; its figures cannot be reproduced from the video.
