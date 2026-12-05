# Notes: "Best TradingView Strategy? 3 Free Trend Indicators Combined" (video id 7gx3OPJYazQ)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Companion file: `pictures_7gx3OPJYazQ.md` (what the stills show). Context file: `owner_screenshot_7gx3OPJYazQ_setup_table.md` (not edited).

---

## 1. Source and limits

- What was read: the info file (title, description, chapter list), the full caption text (275 lines, 0:00 to 11:10), and all 16 sheets of stills next to the words. Numbers that come only from the stills are in the pictures file and are marked "(pictures)" here when used.
- Channel: Technical Trading. Video date 2026-11-07, length 11:23. Every claim below is the video's own. None was checked here.
- Auto-captions. The words give times as clock times ("7:45", "1:30") without am/pm; the New York share-session reading is mine where marked.
- Promotion (noted, not followed): a paid Patreon ($9 a month) with source code and a "full test report" (8:44-9:12); an affiliate link in the description; a request to like and subscribe (11:04). The video says nothing in it is behind a paywall (9:10).
- The video shows no code and no indicator settings panels in a readable way. Rules come from the speaker's sentences plus a few on-screen cards.
- Instruction-like text inside the video (an invitation to ask an AI to "put it together", 8:35) is part of the video, not a task.

## 2. What the video says, in order

| Time | Content |
|---|---|
| 0:00-0:41 | Claim: 8 of the 10 most popular TradingView trend indicators lost money over 5 years. 27,000+ scripts scanned, top 500 reviewed, almost 100 follow the trend, 230,000+ setups tested. Three free ones combined made money "in every single one of the last 16 years" and more than $100,000 in the last 12 months on one NQ contract. |
| 0:45-1:33 | How tested: the 10 most popular (by "boosts"), each used as it comes (buy on buy signal, sell on sell signal): 8 lost on NQ over 5 years. So he added time windows, higher-timeframe trend filters, stops and exits. One NQ contract, "real trading fees", data back to 2011. A setup was kept only if it also worked on years it was never tuned on. |
| 1:35-1:47 | Names the system "trend trio": three trend indicators give all signals; two more free scripts help (one filter, one exit). |
| 1:47-3:31 | Setup 1: Supertrend. Details in section 3. Replay of one day (June 11). Result of setup 1 alone. |
| 3:33-5:22 | Setup 2: Ultimate MA, with a Sling Shot filter and a Chandelier Exit exit. "First signal wins" rule. Replay of August 4. Result of setups 1+2. |
| 5:24-7:00 | Setups 3 and 4: AlphaTrend used twice (2-minute and 1-hour). First setups that also go short. Replays (November 2, October 16). |
| 7:02-7:10 | Nine candidates for the last setup were tested on older data first; only AlphaTrend 1h helped in both halves. |
| 7:11-7:34 | Result of all four setups together. |
| 7:37-8:19 | "Does TradingView agree?": the system rebuilt as a TradingView strategy, compared trade by trade over 3 years. |
| 8:20-9:12 | How to get it: indicators are free; rules are given; Patreon sells the source code and test report. |
| 9:15-10:11 | Versus buy and hold on one NQ contract, 16 years and shorter windows. |
| 10:12-10:54 | "The catch": slippage not included, more losers than winners, size of the worst drop, rules built on past data. |
| 10:55-11:10 | Request for comments, subscribe. |

## 3. The setups, rule element by rule element

Common to all setups (words): trades are taken on the 1-minute chart; signals and filters are read from higher-timeframe charts (2:08-2:12, 3:49, 5:44). Position size: one contract at a time (4:24). Whichever setup signals first takes the trade and also decides the exit; the others wait until flat (4:27-4:34).

### Setup 1: Supertrend (author shown on screen: KivancOzbilgic)

| Element | Value given | Time |
|---|---|---|
| Indicator | Supertrend, "most popular trend indicator on TradingView" | 1:47 |
| Market | NOT GIVEN in this section; the test as a whole is one NQ contract (see section 5) | 1:19 |
| Timeframe of trades | 1 minute | 2:08 |
| Signal | Supertrend from the 5-minute chart; buy when it flips to up (5-minute "says buy") | 2:14, 2:29 |
| Filter | Supertrend from the 15-minute chart must be green | 2:18-2:23 |
| Time of day | Only trade between 9:30 and 3:30 "New York time" | 2:23 |
| Entry | Buy when both are green inside the window (replay: at 1:30). Entry price rule (open of next bar, close, intrabar): NOT GIVEN | 2:50 |
| Stop | Two times the 5-minute "average range" below entry. Length of the average range: NOT GIVEN. Whether it trails: NOT GIVEN | 2:53-2:58 |
| Target | NOT GIVEN | |
| Exit | When the 5-minute Supertrend flips to sell; "always out by 4:00 p.m." (clock zone not repeated; New York is the reading in the table on the owner's screenshot) | 2:58-3:03 |
| Direction | Long only | 2:53 |
| Position size | One contract | 4:24 |
| Settings (ATR length, factor) | NOT GIVEN | |

### Setup 2: Ultimate MA (author shown on screen: ChrisMoody), with two helpers

| Element | Value given | Time |
|---|---|---|
| Indicator | Ultimate Moving Average, a moving average that turns green when rising and red when falling | 3:34-3:48 |
| Timeframe of trades | 1 minute | 3:49 |
| Signal | Ultimate MA from the 4-minute chart; buy when it turns green | 3:52-3:57 |
| Filter | 15-minute chart: the fast EMA above the slow EMA. The helper is Sling Shot (also ChrisMoody). EMA lengths: NOT GIVEN in words (a card on screen shows two numbers, see pictures file) | 3:57-4:04 |
| Time of day | "Any hour, day, or night". Whether positions are held through the daily close or the weekend: NOT GIVEN | 4:13 |
| Exit | Sell when the Chandelier Exit from the 4-minute chart turns down (second helper, author everget). The 4 pm exit does not apply to this setup as spoken ("any hour"); in the replay the exit came at "4:16" (am/pm not said) | 4:06-4:11, 4:55 |
| Stop | NOT GIVEN | |
| Target | NOT GIVEN | |
| Direction | Long only | 4:16 |
| Settings of Ultimate MA, Chandelier Exit | NOT GIVEN | |

### Setup 3: AlphaTrend 2 minutes (author shown: KivancOzbilgic)

| Element | Value given | Time |
|---|---|---|
| Indicator | AlphaTrend: "a trend line that only moves when price and money flow agree", goes flat in choppy markets (claim) | 5:24-5:40 |
| Signal | AlphaTrend from the 2-minute chart; the replay shows it "turning down" and a short entered. What exactly counts as the signal (line colour, cross): NOT GIVEN | 5:47, 6:38 |
| Filter | ADX from the same 2-minute chart must be 20 or more. ADX length and smoothing: NOT GIVEN | 5:49-5:54 |
| Time of day | Entries only from 9:30 to 11:30 New York time | 5:54-5:58 |
| Exit | Opposite signal; out by 4 p.m. | 6:20-6:25 |
| Stop | NOT GIVEN (no stop mentioned for this setup; the owner's screenshot table lists none either) | |
| Target | NOT GIVEN | |
| Direction | Long and short ("first setups that sell short") | 6:18-6:20 |

### Setup 4: AlphaTrend 1 hour

| Element | Value given | Time |
|---|---|---|
| Signal | AlphaTrend from the 1-hour chart ("catches the bigger moves of the day") | 5:58-6:05 |
| Filter | 1-hour 200 EMA: long only above it, short only below it | 6:05-6:11 |
| Time of day | Entries from 10:00 a.m. to 3:00 p.m. (zone not repeated; New York is the reading) | 6:11 |
| Stop | Two times the 1-hour average range. Length: NOT GIVEN. Measured from entry or trailing: NOT GIVEN | 6:13-6:16 |
| Exit | Opposite signal; out by 4 p.m. | 6:20-6:25 |
| Direction | Long and short | 6:18 |
| Target | NOT GIVEN | |

### How the setups combine

| Element | Value | Time |
|---|---|---|
| Rule | One contract at a time. Whichever indicator signals first takes the trade and also decides the exit; the others wait until flat | 4:19-4:34 |
| Same-bar ties | NOT GIVEN | |
| Whether a setup that is waiting can reverse the position | NOT GIVEN (words say the others wait) | |
| Each setup | Has its own signal, filter and exit (4:19-4:21) | |

### Indicators tested alone and not kept, or kept only as helpers

The ten "as it comes" test is shown only as a picture (names, results, see pictures file). Words give only: 8 of 10 lost money over 5 years on NQ (0:02, 1:05). Words name Supertrend, UT Bot, TMA Overlay, Ultimate MA "and six more" (0:50-0:55). The video does not give the settings used for the "as it comes" test (the picture says default settings; pictures file).

## 4. Numbers and results the video states (words)

All in US dollars on one NQ contract, "after fees" (fees: see section 5). No result is given for any setup run alone other than setup 1.

| Claim | Time |
|---|---|
| 8 of the 10 most popular lost money over the last 5 years | 0:02-0:05, 1:05 |
| 27,000+ scripts scanned; 500 reviewed; "almost 100" follow the trend; 230,000+ setups | 0:11-0:23 |
| Whole system: made money in each of the last 16 years; more than $100,000 in the last 12 months | 0:28-0:37 |
| Supertrend flips 23 times in one 1-minute session; 5 times on the 5-minute chart | 2:00-2:16 |
| June 11 replay: a 7:45 buy (before the window) would have lost about $1,150; a 9:50 buy (15-minute red) about $1,100; another skipped trade about $3,300 (which one is unclear in the captions); the 1:30 trade: +370 points, about $7,400 | 2:29-3:09 |
| Setup 1 alone: about $35,000 in the last 12 months; about $200,000 in 16 years; lost money in 3 of the 16 years; worst drop about $25,000 | 3:12-3:28 |
| August 4 replay: Ultimate MA buy at 6:00 a.m.; Supertrend buy at 3:05 skipped, "would have lost about $860"; chandelier sell at 4:16, about +$15,000 on that trade | 4:36-5:00 |
| Setups 1+2: last 12 months $35,000 to $62,000; 16 years $200,000 to about $440,000; worst drop about $21,000; two red years remain | 5:01-5:21 |
| November 2 replay: Ultimate MA lost about $870, Supertrend about $240; 11:00 short from the 2-minute AlphaTrend, out at 4 p.m., about +$11,800. October 16: 1-hour setup shorted at 11, held to 4 p.m., about +$9,600 | 6:28-7:00 |
| All four setups: last 12 months about $123,000; 16 years about $690,000; every one of the 16 years positive; worst drop about $29,000 | 7:11-7:26 |
| TradingView rebuild, 3 years of 1-minute data: 2,164 of 2,178 trades identical; the 14 differences fall on contract-roll days; tester shows about $350,000 and profit factor about 1.3 | 7:52-8:19 |
| Buy and hold, 1 contract, 16 years: about $455,000; system about $690,000. Worst drop: holding about $127,000, system about $29,000 ("less than a quarter") | 9:15-9:39 |
| Last 3 months (Nasdaq futures fell): holding about -$64,000; system about +$15,000 | 9:41-9:48 |
| System "ahead in every" period checked: last 100 trades, 3, 6, 12 months, 3 years, 16 years. Holding wins some years (example 2023) | 9:51-10:08 |
| With one tick of slippage on every entry and exit: 16 years falls from about $690,000 to about $570,000 | 10:17-10:28 |
| About 6 of 10 trades lose; winners are bigger | 10:29-10:36 |
| $29,000 drop on a full contract is a lot; micro contract is a tenth of the size | 10:36-10:44 |

Results of the indicators that lost money: the words give no figure for any of them. The pictures show a 5-year bar list (see pictures file); I do not repeat the figures here because several digits are blurred.

## 5. Conditions of the tests (as the video states them)

| Item | What the video says | Time |
|---|---|---|
| Market | Nasdaq futures, "NQ", one contract (also hashtag, description) | 1:19 |
| Period | "Data going back as far as 2011"; "16 years". Last 12 months, last 3 months and others are also given. Exact start and end dates: not in the words (the pictures give 2011 to Nov 5, 2026) | 1:22, 0:30 |
| Number of trades | Words: only the TradingView comparison (2,178 trades over 3 years). Others NOT GIVEN in words (pictures show some, see pictures file) | 7:57 |
| Costs | "Real trading fees" in every number; amount per trade NOT GIVEN in words (pictures: $4.28 per round trip for the system). Slippage not included in the headline results; one tick of slippage cost is given (10:17) | 1:18, 10:14 |
| How many indicators tried | 10 most popular tested alone; about 100 trend scripts found; 230,000+ setups (words). Nine candidates tried for setup 4. How many variants were tried for setups 1 to 3 before the kept values: NOT GIVEN | 0:14-0:23, 7:02 |
| Unseen data | "A setup only made the cut if it also worked on years it was never tuned on" (1:24-1:29). Which years: not in the words (pictures show a card, see pictures file). Setup 4: nine candidates "tested on older data first"; kept the only one that improved the system "in both halves of the history" (7:02-7:10). No final untouched test period is stated in the words. (mine: the headline numbers for 16 years include the years used for tuning and for choosing among nine candidates.) | |
| Order of events | Setups were chosen, then "put together" into the system (1:32). Whether the combined system was tuned again: NOT GIVEN | |
| TradingView check | Strategy rebuilt in Pine, 1-minute chart, "history goes back three years", all trades compared | 7:40-8:08 |

## 6. Left to the eye or not defined in words

- What "turns green" (Ultimate MA), "flips" (Supertrend), "turns down" (AlphaTrend, Chandelier Exit) means in bar terms: not defined. Bar close or intrabar, and the entry price: NOT GIVEN.
- How a higher-timeframe value is read on the 1-minute chart without using a bar that is not finished yet: NOT GIVEN. (mine: this matters for any test; it must be asked.)
- The pictures of AlphaTrend (5:31-5:40) show a hand-drawn box and a remark that price crossed the line several times with no signal; this is explanation, not a rule.
- "Average range", "fast EMA above the slow one", "ADX 20 or more": the indicator lengths are not given.
- The replay days (June 11, August 4, November 2, October 16) are chosen examples; the words say nothing about how they were chosen. All four shown full trades are winners; losers shown are trades that were skipped or small.

## 7. Garbled caption words

- "an and overprice in a downtrend" (2:00): reads as "in an uptrend and over price in a downtrend".
- "and this one $3,300" (2:47): which trade is not clear from the words.
- "Trading use tester" (8:11): TradingView strategy tester.
- "slingshot", "Alpha Trend / Alphatrend", "Kivanc Ozbilgic", "Chris Moody", "Everget": names as on screen are KivancOzbilgic, ChrisMoody, everget.
- Times "7:45", "9:50", "1:30", "3:05", "4:16": am/pm not said; "6:00 a.m." and "4:00 p.m." are said.
- "Boosts" is TradingView's like count (the picture column is headed "Boosts").

## 8. Answers to the open points of the owner's screenshot

| Open point | Answer |
|---|---|
| Market and contract | NQ, Nasdaq 100 futures, one full contract ($20 per point on the picture); the micro contract is mentioned only as a tenth of the size. Which contract month, roll method, data source: NOT GIVEN. |
| Time zone of the hours | Words: "9:30 and 3:30 New York time" (2:23) and "9:30 to 11:30 New York time" (5:57). The 10:00-3:00 window and the 4 p.m. exit are not tied to a zone in the words; New York is the natural reading (mine). A picture label reads "Trade window 9:30 to 3:30 New York Time" (pictures). |
| Settings of each indicator | NOT GIVEN for Supertrend, Ultimate MA, Chandelier Exit, AlphaTrend, ADX. Sling Shot: "fast EMA above slow EMA" only in words; a small on-screen card shows two EMA numbers (pictures file, may be misread). 1-hour EMA: 200 (6:08). |
| ATR length of the 2x ATR stop | NOT GIVEN. It is "two times the 5-minute average range" (setup 1) and "two times the 1-hour average range" (setup 4). |
| What "5m sell" is | The 5-minute Supertrend flipping to sell, the same line as the entry signal (3:00-3:03). Bar-level definition: NOT GIVEN. |
| Is the stop from entry; does it trail | Words say "below my entry" (2:56): measured from entry. Trailing or not: NOT GIVEN. A picture of the June 11 trade shows a stop line at a fixed distance below entry labelled with the points (pictures file); one still, not proof of no trailing. |
| Costs | Fees in all numbers, amount not in the words; one tick of slippage costs about $120,000 over 16 years (words: $690,000 to $570,000), not included in headline numbers. Picture: $4.28 per round trip. |
| Test period | 2011 to now (16 years), words; pictures: to Nov 5, 2026. |
| Unseen data | Words claim setups had to work on years never tuned on; no final untouched test of the finished system is described. Pictures show which years were "tuned on" (see pictures file). Nine candidates for setup 4 were judged on both halves of older data. |

## 9. Possible edge cards

Reasons below are the video's own. Nothing here is checked, ranked or scheduled. Values the video does not give would have to be asked of the project owner, never invented.

**Card A: Supertrend 5-minute signal with 15-minute filter, long only, NQ, 9:30-3:30**
- Reason given: Supertrend flips too often on the 1-minute chart, so use the 5-minute for signals and the 15-minute for a trend filter (2:00-2:23). No economic reason beyond that.
- Exact rules given: buy when the 5-minute Supertrend turns up and the 15-minute Supertrend is green, 9:30-3:30 New York; stop 2 x 5-minute average range below entry; exit when the 5-minute Supertrend turns down; flat by 4 p.m.; long only; one contract.
- Not given: Supertrend ATR length and factor (5m and 15m); average-range length for the stop; entry price; whether the stop trails; whether the 3:30 end of the window stops new entries only (the exit is at 4 p.m.); contract roll; higher-timeframe look-ahead handling; the data source.
- Data needed: 1-minute NQ bars, back to 2011 or earlier, with sessions, resampled to 5 and 15 minutes; cost per round trip.

**Card B: Ultimate MA 4-minute signal with Sling Shot 15-minute filter and Chandelier Exit 4-minute exit, long only, any hour**
- Reason given: second setup added to improve the first (it raised the 16-year total and lowered the worst drop, claim); no mechanism given.
- Exact rules given: buy when the 4-minute Ultimate MA turns green and the 15-minute fast EMA is above the slow EMA; sell when the 4-minute Chandelier Exit turns down; any hour; long only.
- Not given: Ultimate MA settings (type, length); EMA lengths (words); Chandelier Exit period and multiplier; any stop; overnight and weekend handling; entry price; "turns green" definition.
- Data needed: 1-minute NQ bars including the full 24-hour session, resampled to 4 and 15 minutes.

**Card C: AlphaTrend 2-minute with ADX 2-minute at least 20, 9:30-11:30, long and short**
- Reason given: AlphaTrend moves only when price and money flow agree and goes flat in chop (claim, 5:30-5:40). ADX filter is there to require a trending market (mine: the words just state the filter).
- Exact rules given: AlphaTrend 2-minute turns up or down as the signal; ADX (2-minute) 20 or more; entries 9:30-11:30 New York; exit on the opposite signal; flat by 4 p.m.
- Not given: AlphaTrend coefficient and period; ADX length; any stop; what the "signal" is bar by bar; money-flow input needs volume: which volume (NQ futures volume) is used.
- Data needed: 1-minute NQ bars with volume, resampled to 2 minutes.

**Card D: AlphaTrend 1-hour with 1-hour 200 EMA side filter, 10:00-3:00, long and short, 2x ATR stop**
- Reason given: the 1-hour setup "catches the bigger moves of the day" (6:02). It was the only one of nine candidates that improved the system in both halves of older data (claim).
- Exact rules given: signal from the 1-hour AlphaTrend; long only above the 1-hour 200 EMA, short only below; entries 10:00-3:00; stop 2 x 1-hour average range; exit on the opposite signal; flat by 4 p.m.
- Not given: AlphaTrend settings; ATR length; whether the stop is from entry or trailing; whether the 1-hour bars start on the hour or the half hour (session alignment); how the 1-hour value is read inside the hour (look-ahead).
- Data needed: 1-minute NQ bars resampled to 1 hour with a stated session clock.

**Card E: Combination rule, one contract, first signal wins and decides the exit**
- Reason given: reduces the drawdown and fills red years (claim, 5:15-5:22, 7:22-7:27).
- Exact rules given: see section 3, "How the setups combine".
- Not given: tie rule on the same bar; priority when two signals appear at once; whether a waiting setup is re-checked (stale signal) after the trade is closed; what happens at 4 p.m. for setup 2 positions.
- Data needed: as cards A to D together.

**Card F: General claim that time windows, higher-timeframe filters, stops and exits fix losing trend indicators**
- Reason given: the 10 indicators as they come lost in 8 of 10 cases over 5 years (claim); adding these building blocks was the step that produced the kept setups (1:07-1:16).
- Exact rules given: only the four setups above. The search space and selection rule are not given.
- Not given: the list of the 230,000+ setups, the selection and ranking rule, the cut-off between "worked" and "did not work", the years used for tuning (words).
- Data needed: as above; a test of this general claim needs the owner's definition of the search space.
