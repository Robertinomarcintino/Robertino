# Notes: "ICT Trading Strategy: 3 FREE Setups That ACTUALLY Work! (Tested With Real Data)" (video id 6K2lZiXUEto)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)".

---

## 1. Source and limits

- Channel: Flux Charts, posted 2026-10-24, length 15:43. What was read: the full spoken text (430 lines, 0:00 to 15:39) and the info file (title, description, chapter list). Pictures are in the companion file `pictures_6K2lZiXUEto.md`.
- Auto-captions. Garbled words:
  - "Lux Algo Charts" (2:58): the description and all later words say Flux Charts, so this is Flux Charts.
  - "getting rated one tick before" (0:16): probably "raided". I do not rely on it.
  - "same one to two" (2:50): read as "the same 1:2 (one to two) take profit". It is the only risk/reward number in the video. See section 3.
  - "Inner Circle [music] Trader" (0:41): ICT means Inner Circle Trader (the video's own expansion).
- All claims are the video's own. None was checked here.
- The video is an advertisement for the maker's TradingView indicators. Three are free (links in the description, not followed), one is premium ("Price Action Toolkit"), plus a website and a Discord. Promotion, noted, not followed.
- Time stamps are m:ss from the caption file.

## 2. What the video says, in order

| Time | Content |
|---|---|
| 0:00-0:33 | Claim: ICT is usually taught on charts drawn after the fact. Live there are late entries, fake sweeps, stops hit just before the move. Promise: three strategies "with real backtest results". |
| 0:34-2:53 | Strategy 1, Turtle Soup, explained by hand: fade a break of a key high or low. Short on-screen walk-through of a long and a short. |
| 2:54-5:14 | Automating Turtle Soup with the maker's free indicator: settings, signals, backtest dashboard shown on Apple, 30 minutes. |
| 5:07-5:14 | Remark: Turtle Soup "never mentions time". |
| 5:15-7:02 | Strategy 2, Silver Bullet: three daily time windows, 5-minute chart or lower. Sweep, structure shift, fair value gap, entry in the gap. |
| 7:03-9:05 | Silver Bullet indicator: settings, signals, backtest dashboard on crude oil, 5 minutes. |
| 9:06-10:58 | Strategy 3, Unicorn: a fair value gap inside a breaker block of the same direction. Long and short. |
| 10:58-12:43 | Unicorn indicator: settings, signals, backtest dashboard on Tesla, 1 hour. |
| 12:44-13:13 | Recap. The same pieces recur: liquidity, fair value gaps, breaker blocks, market structure. |
| 13:14-15:10 | Premium "Price Action Toolkit": combine pieces yourself. Example of three-confirmation rule (order block, fair value gap, break of structure). Automation (tests "hundreds of trades" in seconds) and a screener. |
| 15:11-15:39 | Close: "ICT concepts aren't broken", question to viewers which to trade first, plug for a longer video. |

## 3. The three strategies

### 3.1 Strategy 1: ICT Turtle Soup (liquidity grab, then structure shift)

| Element | Value given | Time |
|---|---|---|
| Market | NOT GIVEN as a rule. Backtest example: Apple | 4:43 |
| Timeframe | "Your current time frame" for the entry. Higher timeframe for liquidity: "always one above your current chart". Actual pair: NOT GIVEN in words (a settings panel shows 1 hour as the setting, see pictures file) | 1:44-1:59, 3:31-3:36 |
| Time of day, time zone | None. "Never once mentioned time" | 5:05-5:13 |
| Setup | Mark key highs and lows on the higher timeframe (where stops are said to sit). Price briefly breaks beyond one and snaps back: the liquidity grab. What is a "key" level, how far beyond, how fast the snap back: NOT GIVEN | 1:41-1:55 |
| Entry | After the grab, on the current timeframe price breaks a recent swing in the new direction (market structure shift). Long example: breaks a recent swing high. Entry at that point. Which swing, which price (close or touch): NOT GIVEN | 1:55-2:26 |
| Stop | Long: below the sweep. Short: above the sweep. Exact distance NOT GIVEN | 2:23, 2:46 |
| Target | "Above" for a long, "same one to two" for the short (likely 1:2). Hand version for long: NOT GIVEN as number | 2:23, 2:50 |
| Exit | Stop or target. Time exit: NOT GIVEN | |
| Position size | NOT GIVEN | |
| Filters | None named | |
| Indicator and settings | ICT Turtle Soup by Flux Charts. Higher timeframe: "pick one above the chart". Entry method: choose "adaptive": the indicator "tracks its own past performance" and "reverses its own bias" if its logic keeps being wrong (3:39-3:49). TP/SL: "dynamic" (volatility-based, you choose a risk level) or "fixed" (you type percentages) (3:52-4:06). Values typed in the panel: see pictures file | 2:58-4:06 |

Short side: mirror, said at 2:32-2:53.

### 3.2 Strategy 2: ICT Silver Bullet (sweep, structure shift, fair value gap, in a time window)

| Element | Value given | Time |
|---|---|---|
| Market | NOT GIVEN as a rule. Backtest example: crude oil | 8:38 |
| Timeframe | "Only works on the 5-minute time frame or below. Anything higher and the concept falls apart" | 5:37-5:44 |
| Time of day | Three windows each day: New York 10:00 to 11:00 a.m.; New York 2:00 to 3:00 p.m.; London 3:00 to 4:00 a.m. Time zone: NOT GIVEN in words (labels NY and LDN on screen; presumably those cities' local time (mine)) | 5:51-5:58 |
| Setup | Mark recent swing highs and lows going into the session. Price takes one side (sweep) | 6:10-6:19 |
| Entry | After the sweep, a market structure shift confirms reversal, then wait for a fair value gap (FVG) in the new direction. "The entry triggers inside the gap" (6:41). The indicator can instead enter at the structure shift ("MSS": faster, less confirmation) (7:28-7:38). Where inside the gap: NOT GIVEN | 6:20-6:43, 7:28 |
| Stop | Long: below the sweep. Short: above the sweep | 6:43, 6:59 |
| Target | "A defined risk reward", value NOT GIVEN. Short uses "the same" | 6:45, 7:01 |
| Exit | Force-close any open trade at session end ("the edge is gone") | 7:54-8:05 |
| Position size | NOT GIVEN | |
| Filters | FVG detection: "same type" needs all three candles to match direction; "all" allows more variation; a sensitivity setting filters by gap size (7:39-7:50) | |
| Indicator | ICT Silver Bullet by Flux Charts. TP/SL "works exactly the same way as Turtle Soup" (8:06-8:10) | 7:03-8:10 |

Short side: sweep of session high, bearish shift, bearish gap, entry, stop above the sweep, same target (6:52-7:01).

### 3.3 Strategy 3: ICT Unicorn (fair value gap overlapping a breaker block)

| Element | Value given | Time |
|---|---|---|
| Market | NOT GIVEN as a rule. Backtest example: Tesla | 12:20 |
| Timeframe | NOT GIVEN as a rule. Backtest example: 1 hour | 12:20 |
| Time of day | None | |
| Setup | A breaker block: an old order block breaks and flips (resistance to support or reverse). Bullish example: price breaks a bearish order block, it becomes a bullish breaker. Then price leaves a fair value gap that sits inside that breaker zone. Same direction for both | 9:38-10:32 |
| Definitions as given | Fair value gap: a gap left by a strong one-direction move, an imbalance "the market wants to fill". Which candles, minimum size: NOT GIVEN | 9:48-9:58 |
| Entry | "The moment both overlap" (10:14-10:17, 10:32). Indicator option "require retracement": off, signal fires at once on the overlap; on, it waits for one more retest (11:24-11:37). Price level of entry: NOT GIVEN | |
| Stop | Long: below the zone. Short: above the zone. Indicator mode "unicorn": at the most recent major swing high or low (11:42-11:46) | 10:34, 10:50 |
| Target | "A defined risk reward", value NOT GIVEN | 10:36 |
| Exit | Stop or target | |
| Position size | NOT GIVEN | |
| Filters | None named | |
| Indicator and settings | ICT Unicorn by Flux Charts. FVG detection sensitivity (gap size), swing length (how order blocks are found), require retracement, TP/SL modes unicorn, dynamic (volatility), fixed (your own ratios) | 10:56-11:53 |

### 3.4 The "Price Action Toolkit" example (premium product)

A three-confirmation long: price taps a bullish order block, leaves a fair value gap and comes back to fill it, then a break of structure. Entry when all three line up; stop below the fair value gap; target "at a level above" (13:49-14:16). Short: stop above the order block, target "at the level below" (14:17-14:42). Market, timeframe, time of day, values: NOT GIVEN. The video says nothing more precise.

## 4. Number and result claims

| Claim | Time |
|---|---|
| Turtle Soup, Apple, 30 minutes: 62 entries, 44 wins, 18 losses, win rate "above 70%", average profit 1.61%, total profit "nearly 100%" | 4:43-4:57 |
| Silver Bullet, crude oil, 5 minutes: 14 entries, 11 wins, 3 losses, win rate "nearly 79%", average profit 0.38%, total profit 5.3% | 8:38-8:53 |
| Unicorn, Tesla, 1 hour: 8 entries, 6 wins, 2 losses, win rate 75%, average profit 2.36%, total profit "nearly 19%" | 12:20-12:33 |
| "Fewer trades" for Silver Bullet because it fires in few windows; "the win rate holds up just the same" | 8:53-9:03 |
| Unicorn "smallest sample", but "average win is the biggest we've seen today". (Mine: the table label is "Average Profit", per trade, not "average win".) | 12:34-12:43 |
| The PAT automation tests "hundreds of trades on any asset and time frame in seconds" | 14:46-14:51 |
| Title and intro: "real backtest results", "real backtested data, not cherry-picked charts" (title, description, and words at 0:26-0:33) | |
| Only risk/reward figure: 1:2, for Turtle Soup short, and implied for the others by "the same" (2:50) | |

## 5. Conditions of the reported tests

| Item | Said |
|---|---|
| Market and timeframe | One ticker each: Apple 30 min, crude oil 5 min, Tesla 1 hour. Contract or data source: NOT GIVEN |
| Period tested | NOT GIVEN |
| Number of trades | 62, 14, 8 (the dashboard totals) |
| Costs, spread, slippage, commission | NOT GIVEN |
| Position size and how "profit %" is added up (compounded or not) | NOT GIVEN |
| Variants tried / settings searched | NOT GIVEN. The video says "switch to a different ticker and the results update" (4:59), and shows three tickers, each different strategy. Which tickers or settings were tried before these three were chosen: NOT GIVEN |
| Data kept unseen (out of sample) | NOT GIVEN. No sign of any |
| Whether the settings in the tests were the ones the video recommends | NOT GIVEN |
| Adaptive entry method | Per the video it changes its own bias from past performance. Whether the backtest figure uses it, and how it avoids using later data: NOT GIVEN (mine: a question for any real test) |

## 6. What is left to the eye (judgment) rather than a rule

- Turtle Soup: which highs and lows are "key"; how far a break counts as a grab; how fast it must snap back; which swing counts as the structure shift. (The indicator has its own coded version; the video does not state its rule, only a "swing length" setting.)
- Silver Bullet: which swing highs and lows to mark; which side was "taken"; the target RR value.
- Unicorn: what makes an order block, when it counts as broken; gap size.
- Price Action Toolkit: "tapped" an order block; "level above/below".
- Whether the hand examples are typical: all examples shown are winners (see pictures file).

## 7. Garbled caption words not resolved

"Lux Algo" (Flux, resolved by context); "rated" (raided?); "same one to two" (read as 1:2); "[snorts]" and "[music]" tags are noise. "Time to the window" (8:11) may be "tied to". No number was unclear in the words.

## 8. Possible edge cards

Each card lists what the video gives and what it does not. The video's reason for each is a claim, not tested here. No test is recommended or ranked.

### Card A: Liquidity grab then structure shift (Turtle Soup)

- Reason given: stops sit beyond key highs and lows; a brief push through them traps breakout traders, then price reverses hard (1:14-1:36).
- Rules given: higher-timeframe key high/low; price breaks beyond it and returns; on the entry timeframe price breaks a recent opposite swing; enter; stop beyond the sweep; target RR 1:2 (short stated; long "above").
- Values NOT given: which markets; entry timeframe and higher timeframe pair; definition of "key" level (lookback, swing length for the higher timeframe); size of break and time limit to snap back; definition of structure shift (swing length, close or touch); the entry price; stop distance beyond the sweep (tick, percent, ATR); time exit; session; costs; whether one entry per level.
- Indicator numbers on screen (pictures file) cannot be taken as the video's rule, since the words do not give them.
- Data needed: intraday bars (at least two timeframes of the same market), session times, cost model.

### Card B: Silver Bullet (sweep, shift, fair value gap in fixed windows)

- Reason given: those hours are "historically some of the most manipulated", liquidity is taken and price often reverses (5:59-6:07).
- Rules given: 5-minute or lower; windows NY 10-11, NY 14-15, London 3-4; mark swing highs and lows going in; sweep of one side; structure shift; fair value gap forms; enter in the gap; stop beyond the sweep; target a "defined" RR; force-close at session end.
- Values NOT given: time zone in words; which markets; how swings are marked (lookback); structure shift definition; gap definition (three-candle rule, minimum size; the indicator has settings but the words give only "same type" and "all"); entry level inside the gap; stop distance; the RR; number of trades per window; whether a window may give more than one trade; costs.
- Data needed: 1- to 5-minute bars with exchange-time stamps, daylight-saving handling, cost model.

### Card C: Unicorn (fair value gap inside a same-direction breaker block)

- Reason given: each element is "decent" alone; the overlap is rare and stronger (10:01-10:05).
- Rules given: a breaker block (old order block broken and flipped); a fair value gap forming inside the same zone, same direction; entry on overlap (or after one more retest, optional); stop beyond the zone, or at the latest major swing; target "defined" RR.
- Values NOT given: order block definition (the video gives only "swing length" as the setting that finds them); when a block counts as broken; gap size; timeframe; market; RR; entry price; stop distance; costs.
- Data needed: intraday or hourly bars; cost model.

### Card D: Three-confirmation rule (order block, fair value gap fill, break of structure)

- Reason given: confluence, "every piece of confluence at once" (13:33).
- Rules given: price taps an order block of the direction; a gap forms and is filled; a break of structure; enter when all three line up; stop below the gap (long) or above the order block (short); target "a level above/below".
- Values NOT given: nearly everything (market, timeframe, order of events in time limits, definitions, stop distance, target).
- Data needed: as for Card C.
