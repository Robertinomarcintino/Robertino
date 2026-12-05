# Notes: "Claude Tested 100,000 Price Action Strategies (Here's What Works)" (video id z97PnFIPoFg)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Picture details are in the companion file `pictures_z97PnFIPoFg.md`; this file is from the words, with a few figures that appear only on screen marked "(screen)".

---

## 1. Source and limits

- What was read: the full spoken text (528 caption lines, 0:00 to 17:00) and the info file. Channel: AI Pathways (video dated 2026-10-28, 17:11). The thumbnail text "Mathematically proven" is the video's own wording; nothing here checks it.
- Auto-captions. The speaker is a one-person channel that tests ideas with an AI coding assistant. All claims are the video's own. None was checked here.
- The test itself is not shown as code or data. What is shown is a results dashboard (slides). The words describe the system only in outline.
- Promotion (one line): a paid trading community, one-to-one custom-system work, and a set of AI prompts shown on screen at the end. Not followed.
- Time stamps are m:ss from the caption file.

## 2. What the video says, in order

| Time | Content |
|---|---|
| 0:00-0:57 | Claim: over 100,000 price action concepts tested "the way they're taught", the way people use them, plus a 40,000 sample. Almost 5 years of 1-minute data on NQ and ES (Nasdaq and S&P futures), "over 300 million trades". Promises: setups that work, the right timeframes, concepts that do not work. |
| 1:05-3:03 | Defines the concepts: level (support / resistance), trend (higher highs and lows), break of structure (a close beyond the last high), change of character (first close the other way, e.g. below the last higher low), sweep (price pokes past a high or low and comes back), confirmation (wait for a candle close beyond the level), timeframe. Spoiler: change of character "held up the best" (2:03-2:08). Sweep reversed "about half the time" (2:27-2:30). |
| 3:03-3:35 | "Almost all price action concepts at a quick glance do work"; levels are real. Ten setups combine the concepts. |
| 3:37-3:58 | Promotion. |
| 3:59-5:01 | Method: price action is "drawn by eye" so two traders see different levels. The test turns each judgment into a setting ("dial"): touches needed, line or zone, confirmation candle, stop place, target place, chart, filters. |
| 5:11-6:03 | The dials multiplied out give 20.3 trillion versions. Sample: 40,000 spread over the dials (about 4,000 per setup, 10 setups). Plus 61,000 "common" versions, bucketed, because real traders cluster on the same settings (e.g. a clean level with two or more touches, stop just past the level or swing). Total over 100,000. |
| 6:05-7:02 | Not asking the AI for an opinion; the AI built a testing system. Almost 5 years of 1-minute futures data, about 3.6 million bars on NQ and ES. Real cost and slippage. Same-minute stop and target both touched is counted a loss. Luck is "factored in" by comparing with random trades. The last two years are locked away. |
| 7:00-7:19 | Funnel (NQ discovery, screen): 100,000 tried, 88,000 had enough trades to grade, 24,000 made money after costs, 8,310 had Sharpe above 0.5. "About 8%" are viable. |
| 7:25-7:52 | Claim to test: high win rate (some say 80%). Win rate rarely clears 80% and barely tracks profit (correlation 0.27 on screen; spoken "27"). |
| 7:52-8:28 | Timeframes: costs take about 40% of gross profit on 1 minute (screen: 46.0%). Slower charts are easier to make profitable. |
| 8:29-9:34 | Levels beat random lines: held 51.1% of touches vs random lines (screen: 42.4%). Touch count: a level touched once beat its random line by about 9 points; touched four times by 6.1. More touches did not make it stronger. |
| 9:42-10:10 | Flip zones (old resistance becomes support after a break): on the first retest held 11.5 points more often than random lines; 10.9 points on ES. Called the most important concept after plain levels. |
| 10:10-10:33 | Trend rules (break of structure, change of character) do not predict direction by themselves. As a trade, change of character was the best of the 10 setups. Usual practice is to wait for a sweep first; on the locked two years that lost money. Best without a sweep. |
| 10:34-10:59 | Confirmation: same trades entered at the level or after a confirming candle. Waiting gives a slightly worse price but edge about $719 better. Recommended, "especially on NASDAQ futures". |
| 10:59-11:18 | Stops: stopping only on a candle close past the stop wins more often (40% vs 29%) but losses are bigger, so net worse. Plain hard stop better. |
| 11:18-11:30 | Context: New York session only (8:00 to 16:00 Eastern) improved edge per trade "significantly". |
| 11:30-11:56 | Consistency check on the first period: only the 4-hour change of character passed on both NQ and ES, in both sets of versions. |
| 11:56-12:30 | Final test on the two locked years. Share of common versions that made money: about 10% on 1 minute (spoken "9%" at 12:28), about 45% on 4 hour. |
| 12:30-13:14 | Best version: change of character on 4 hour, no sweep, entry at the candle close, stop past the last swing, target equal to the risk. On the locked years about $62,000 on one NQ contract and about $39,000 on ES. 39 of 48 versions on its usual settings made money; two thirds of the common versions as well. |
| 13:15-14:22 | Seven "what survived" points (see section 5). |
| 14:25-14:48 | Example trade on a 4-hour chart: trend, first close the other way, enter at that close, stop, target. No sweep or trend filter. |
| 14:50-15:35 | Links to the maker's earlier videos (9,000-strategy test: mean reversion; ICT test: fading the sweep). Says all three findings are mean reversion: when price stretches too far it reverts. |
| 15:37-15:55 | "Floor, not the ceiling." Averaged over versions at one contract per trade; not a finished strategy; risk management and sizing are for the viewer. |
| 15:56-17:00 | Five prompts, layer by layer: data and dials; engine with real costs; funnel; final test on locked data; dashboard. Promotion. |

## 3. The test method, as described

| Item | What the video says | Time |
|---|---|---|
| Markets | NQ (Nasdaq futures) and ES (S&P futures). Contract size: one contract per trade. Which contract month / roll / back-adjustment: NOT GIVEN in words (the prompt on screen mentions back-adjusted data and a roll file; see pictures file) | 0:30, 15:42 |
| Data | "Almost 5 years of 1-minute data", about 3.6 million bars on NQ and ES. Exact start and end dates: NOT GIVEN. Data source: NOT GIVEN | 0:28, 6:20 |
| Higher timeframes | Charts from 1 minute to daily. How they were built from 1-minute bars (resampling, session boundaries): NOT GIVEN | 2:48-2:53 |
| How the versions were generated | Dials: touches needed, line or zone, confirmation candle, stop place, target place, chart, filters. 40,000 spread over all dials (about 4,000 per setup, 10 setups); 61,000 "common" versions bucketed (sampling rule for the 40,000: NOT GIVEN; list of values per dial: NOT GIVEN in words) | 4:27-6:03 |
| Total tested | "Over 100,000" (screen: 101,345 = 40,000 + 61,345). Possible space 20.3 trillion | 5:16, 5:56 |
| Trades | "Over 300 million" simulated trades | 6:31 |
| Entry | Depends on the setup. For the best version: at the close of the change-of-character candle. Confirmation variants: wait for a confirming candle | 12:42 |
| Stop | Best version: "past the last swing". Which swing and any buffer: NOT GIVEN. Variants: hard stop vs close-based stop | 12:44, 11:00 |
| Target | Best version: same size as the risk (1 to 1). Other values tested: NOT GIVEN | 12:46 |
| Exit by time or session | NOT GIVEN | |
| Costs | "Real cost and slippage on top"; slippage on every stop (screen). Dollar amounts per contract: NOT GIVEN | 6:31 |
| Fill assumption | If a 1-minute candle touched both stop and target, it counts as a loss | 6:36-6:41 |
| Luck control | "Factored in luck by comparing against random trades"; levels compared with random lines. How the comparison enters the pass rule: NOT GIVEN | 6:41, 8:35 |
| What "works" means | Funnel: enough trades to be graded (screen: 30 or more), then made money after costs, then Sharpe above 0.5 (all in the first period, NQ). For the final test: share of versions that made money, and dollars on one contract. Sharpe of the best version in the locked years: NOT GIVEN | 7:00-7:15 |
| Unseen data | Last two years locked away, "never seen by the testing engine"; "nothing was tuned on it" (11:56-12:02). One split only. No walk-forward is described | 6:44-7:00, 11:35 |
| Second market | A consistency check: a setup had to pass the first period on both NQ and ES before the final test (11:40-11:56). The spoken line at 6:46 ("out of sample on ES") is garbled; see section 8 | |
| Many-tests problem | See next section | |

### How the many-tests problem is handled

- The video does not use that term and does not name any correction. It gives no count of how many versions would be expected to pass by chance, no adjustment of the Sharpe bar for 100,000 tries, and no test of the final pick against the full set of tries.
- What it does offer: (a) comparison with random lines and random trades, said to account for luck (6:41, 8:35); (b) a two-market consistency filter, with 4 of 4 sets passing (11:40-11:56, screen); (c) one locked two-year window used for the final result (11:56); (d) the remark that a strategy fitted to old data "usually stops working on new data", and this one did not (12:59-13:05).
- Gaps (mine): the funnel's 8,310 survivors are about 8% of those tried; the video does not say how many survivors a no-edge system would give at that bar. How many versions were looked at on the locked window is NOT GIVEN. Only one setup passed the consistency check, which the video presents as a strength; it was then judged on the same locked window that also produced the summary shares in the next paragraph. Whether the locked window was opened once (as the on-screen prompt says it should be) is the video's claim only.
- Also stated by the video: costs and a conservative fill rule are included; positions are one contract; the result is the average over versions, "the floor, not the ceiling" (15:37).

## 4. Rules named as working, and as NOT working

All "works" labels are the video's own.

| Item | Exact rules given | Market / timeframe | Figures given (words unless marked screen) | Time |
|---|---|---|---|---|
| Change of character (CHoCH), reversal, no sweep | Trend; first close beyond the last higher low (for an up-trend; mirror for down). Enter at that candle close. Stop past the last swing. Target = risk (1R). No sweep, no trend filter. Which bars define "last higher low": NOT GIVEN | 4-hour; NQ and ES | Locked two years, one contract: about $62,000 NQ, about $39,000 ES (screen: $62,179 and $39,284). 39 of 48 versions at usual settings made money (NQ); two thirds of common versions (screen: 66% NQ, 54.5% ES). Passed first period on both markets | 12:30-13:14 |
| Real levels vs random lines | Support / resistance level; random line drawn next to each | All charts from 5m to daily | Held 51.1% of touches vs 42.4% random (screen); +8.7 points NQ, +8.5 ES (screen) | 8:35-8:50 |
| Flip zone, first retest | Old resistance turns support after a break (mirror for support); first retest | NQ, ES | +11.5 points vs random lines; +10.9 ES. Final-test pass: one "flip zone, daily" appears in a table (screen) | 9:44-10:08 |
| Confirmation candle | Wait for a candle to close beyond the level before entering | NASDAQ especially | Edge about $719 better; price given up 4.3 points (screen) | 10:34-10:58 |
| Hard stop | Stop when price touches, not on a close past it | | Close-based: wins 40% vs 29%, but net $132 per year worse (screen) | 10:59-11:17 |
| New York session only | Trade 8:00 to 16:00 Eastern | Futures | Edge per trade "significantly" better; screen: +$270 per year (digits uncertain) | 11:18-11:30 |
| Skip trades with a 3-day run | "Skip trades that go the same way as a 3-day run". Definition of a run: NOT GIVEN | | Said to add money everywhere checked; screen about +$2xx per year (digits uncertain) | 14:00-14:06 |
| Higher chart | Use 1h, 4h, daily instead of 1 minute | | Locked years: share of common versions that made money: about 10% (1m) up to about 45% (4h) | 12:04-12:28 |

| Named as NOT working | Figures | Time |
|---|---|---|
| Win rate as a guide | 80%+ is rare; correlation with profit 0.27 | 7:27-7:52 |
| Sweep as a core signal | Reversed only about half the time | 2:25-2:33 |
| Sweep before CHoCH | Lost money on the locked years (screen: -$834 with sweep vs +$903 without) | 10:20-10:32 |
| More touches on a level | Touch 4 beat random by 6.1 vs 9 for touch 1; 3+ touches bounced less, broke more | 8:52-9:25 |
| Close-based stop | Costs $132 per year more (screen) | 11:00-11:17 |
| 1-minute chart | Costs about 40% of gross profit (screen 46.0%); about 10% of versions made money in the locked years | 7:58-8:10, 12:08 |
| Other trend setups (break-of-structure continuation, trend line, sweep-and-reclaim) | "Only the change of character had a positive median" (screen); no figures in words | 10:10-10:20 |
| Daily trend filter | Hurt (screen, about -$587; digits uncertain). Not in the words | |

## 5. The seven "what survived" points (13:30-14:22)

1. CHoCH on 4 hour. 2. Higher charts. 3. New York session only. 4. Skip trades into a 3+ day run. 5. Confirmation candle (at least NQ). 6. Plain hard stop. 7. No sweep before the change.

The video says the close-based stop and the sweep "cost money every single time we checked" (14:16-14:22).

## 6. Other numbers and claims

| Claim | Time |
|---|---|
| Presenter: studied math and economics, three years in investment banking, two years building trading systems for clients (self-description) | 0:45-0:55 |
| 20.3 trillion possible versions | 5:16 |
| 40,000 + 61,000 = over 100,000 versions | 5:31-6:00 |
| 88,000 graded; 24,000 profitable after costs; 8,310 with Sharpe above 0.5; "about 8%" viable | 7:00-7:15 |
| 138 of 40,000 versions won 80%+ of trades (screen only) | |
| Costs: about 40% of gross profit on 1 minute (screen 46.0%; 3.9% on daily, screen) | 8:06 |
| Levels: 51.1% vs 42.4% (screen) | 8:43 |
| Touch 1: +9 points; touch 4: +6.1 | 8:58-9:09 |
| Flip zones: +11.5 and +10.9 points | 9:55-10:01 |
| Confirmation: +$719 edge; stop type: 40% vs 29% win rate | 10:51, 11:09 |
| 1m about 10% (spoken 9% at 12:28) vs 4h 45% of common versions profitable in the locked years | 12:10-12:28 |
| 4h CHoCH: about $62,000 NQ and about $39,000 ES, one contract, two locked years | 12:50-12:57 |
| 39 of 48 usual-setting versions; two thirds of common versions | 13:07-13:14 |
| Locked window held a 22.5% drop and a 74.5% rally (screen only) | |
| "Most of the gain came from a few big days" (screen caption on the 4h slide, small, may be misread) | |
| The result is an average across versions, one contract, a floor | 15:37-15:48 |

## 7. What is left to the eye (judgment) rather than a rule

- The video says by-eye drawing is what it replaces, and then gives the replacement only partly in words. On screen: level = 2 or more swings within 0.25 ATR; touch within 0.25 ATR; confirmation = a close back across (see pictures file). In words, NOT GIVEN: swing definition (how many bars either side), ATR length, what counts as "holds", how a "sweep" is measured, how a "run of 3 days" is counted.
- The final "best version" is described as one setup "on the right chart" (14:27); which of the 48 usual-settings versions or which of the common versions is meant: NOT GIVEN.
- The example trade at 14:30-14:48 is shown on one chart. It is an illustration, not a count.

## 8. Garbled or unresolved caption words

- 6:46 "out of sample on ES so that the data was never really seen": the screen and 11:56-12:02 say the last two years were locked on both markets. I read it as that, but cannot tell.
- 7:12 "a sharp of over.5": Sharpe above 0.5 (screen confirms).
- 7:50 "It's only 27": correlation 0.27 (screen confirms).
- 10:44-10:48 "increased edge of around $719": per what (per year, per trade, per contract) is NOT GIVEN in words; the screen label reads "per year" but is small.
- 11:11 "does win more often, 40% against 29%": which is which; read as close-based 40%, hard 29%.
- 12:28 "9%" vs "10%" for 1-minute: the video says both; screen bar reads 9.2% (digits may be misread).
- "Clawude" at 0:00 is the AI assistant's name.

## 9. Possible edge cards

Ideas that could in principle be written as exact rules. Reason is the video's own. Nothing here is a recommendation, ranking or schedule.

### Card A: 4-hour change of character (reversal), no sweep
- Reason given: price that stretches too far reverts; the same mean-reversion idea found in the maker's two earlier videos (14:50-15:35). Not argued further.
- Rules given: trend exists; first close past the last higher low (up-trend) or last lower high (down-trend); enter at that candle's close, against the old trend; stop past the last swing; target = same size as the risk; no sweep, no trend filter; 4-hour chart; one contract.
- NOT given: how a "trend" is defined (number of swings, length); which swing is "last" and how it is found; stop buffer; whether the stop is the swing beyond the CHoCH candle or the old trend's extreme; session hours used for the base version; costs per contract; cancel rules; what happens at weekends and gaps; whether long and short are both traded; roll method.
- Data needed: 4-hour bars (or 1-minute bars to build them and to check same-bar stop and target), NQ and ES continuous contracts, a cost model, and a window the rule has not been tuned on.

### Card B: Level versus random line (hold rate)
- Reason given: price reacts to levels more than to arbitrary lines (8:29-8:50).
- Rules given (screen): level = 2 or more swings within 0.25 ATR; touch = within 0.25 ATR of the level; confirmation = a close back across it. A hold is a touch after which price bounces.
- NOT given: swing definition; ATR length; how long after a touch "hold" is judged; how far price must move; how the random line is placed; line vs zone width (a dial in the test).
- Data needed: 1-minute and resampled futures bars; a random-line control.

### Card C: Flip zone on the first retest
- Reason given: old resistance turns into support after a break (9:44-10:08).
- Rules given: price breaks a level; first retest; compared with a random line. Hold rate better by 11.5 points (NQ) and 10.9 (ES), video's figures.
- NOT given: what counts as "breaking through" (close? how far?); how long the retest may take; hold definition; level definition (as Card B); whether it was a trade or a hold-rate statistic only.
- Data needed: as Card B.

### Card D: Confirmation candle before entry
- Reason given: avoids "catching a falling knife" (10:34-10:42).
- Rules given: same trades entered at the level (limit) or after a candle closes beyond it.
- NOT given: which candle counts; entry price after the close; for which setups; why it is stated for NQ only.
- Data needed: 1-minute bars, setup definitions of Card A or B.

### Card E: Hard stop versus close-based stop
- Reason given: close-based stops win more often (40% vs 29%) but lose more per loss (10:59-11:17).
- Rules given: stop on touch vs stop only on a candle close past the level.
- NOT given: on which timeframe the close is judged; which setups; stop distance.
- Data needed: 1-minute bars (so a touch inside a bar is visible).

### Card F: New York session only
- Reason given: none beyond the result (11:18).
- Rules given: trade only 8:00 to 16:00 Eastern.
- NOT given: whether signal time or fill time is used; daylight-saving handling; how a 4-hour bar crossing the boundary is treated.
- Data needed: time-stamped bars with a known time zone.

### Card G: Skip trades into a 3+ day run
- Reason given: none beyond the result (14:00-14:06).
- Rules given: skip trades that go the same way as a run of three or more days.
- NOT given: what a "day run" is (consecutive closes? net move?); measured from which time; direction test.
- Data needed: daily bars aligned to the trade time.

### Card H: Timeframe observation
- Reason given: fewer trades, so costs weigh less (8:12-8:28).
- Rules given: none; it is a comparison across 1m, 5m, 15m, 1h, 4h, daily.
- Data needed: the same rule run on several resamples.
