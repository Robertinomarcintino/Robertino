# Notes: "He turned $400 into $200M, so I stole his Strategy" (video id H_w4c63UF2c)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Companion file for the pictures: `pictures_H_w4c63UF2c.md`.

---

## 1. Source and limits

- Channel "Revelio Trading", published 2026-10-21, length 13:19. What was read: the full caption file (345 lines, 0:00 to 13:08) and the info file (title, description, chapter list, sources, hashtags). The pictures were read separately (see the companion file); a few figures below are taken from on-screen result tables and are marked "(screen)".
- All claims are the video's own. None was checked here. This includes the title story: neither "$400" nor "$200M" is said anywhere in the spoken words. The words say the group of apprentices is credited with "more than $100 million" in profits (2:04), and the maker says there is no audited information on that (2:00). A Wikipedia page shown at about 2:05-2:15 (screen) highlights "over $150 million in four years". The title figure is therefore not supported by the video itself.
- Auto-captions. Possibly garbled: "sharp ratio" means Sharpe ratio (6:16, 8:05). "Swap fees" means overnight financing charged on a leveraged position held overnight (the maker's own term, 6:54). Times of day (4:30 p.m., 6:00 p.m., 5:00 p.m. New York) and the result numbers in the words agree with the on-screen text wherever I could read it, so I trust them. Where words and screen differ (profit factor "1.8" at 6:13 against 1.88 on screen: a rounding or cut-off; the $100 million against $150 million above) the screen is the more exact one for results, because it is typed text, while the words are a machine transcript.
- The video ends with a free indicator (open code, on a public charting site) and a plain disclaimer. Promotion: the indicator link, a plug for the comments. No course or paid product is offered in the words. Noted, not followed.
- Names: the well-known trader whose rules the video is about is Richard Dennis (named once here). Other people are named in the video only by role; they are left out here.
- Time stamps are m:ss from the caption file.

## 2. What the video says, in time order

| Time | Content |
|---|---|
| 0:00-0:44 | Story: in 1983 a successful trader answers an argument with his partner (born or made?) by advertising for apprentices in a newspaper. About 1,000 reply. He picks a small, varied group, teaches them for 2 weeks, then lends them his money (small accounts at first, later up to $2 million for some). |
| 0:44-1:26 | The two men named. Aside: the advertisement came a few months after a 1983 film, so some guess the bet was inspired by it. About 20 people trained. First group starts trading in January 1984. Nickname "the turtles" from a turtle farm visit (story, not checked). |
| 1:26-2:15 | Experiment ran about 4.5 years. A newspaper report of 5 Sept 1989 gave 80% average annual compound return for 14 of them. Maker admits: drawdowns were high and costs were lower than average. Numbers came from a performance-data firm, which he says makes the evidence stronger. Later accounts credit over $100 million of profit; not audited. |
| 2:16-3:12 | The rules became public in 2003: one of the original apprentices published them free after a former colleague sold seminars (up to $2,500 a ticket) and a website sold the rules ($999). A book followed in 2007. A different author wrote the best-selling turtle book and was not one of the group. |
| 3:13-3:32 | Aim of the video: adapt the public rules to today's markets and ask "does it still work?" |
| 3:33-4:51 | The strategy: buy a 20-day high breakout. No take profit. Two stops: fixed (2 ATR below entry, ATR over 20 days) and trailing (lowest price of last 10 days). Exit at the first one hit. |
| 4:52-5:48 | Three changes against the original: (1) markets: S&P 500, Nasdaq, gold, silver, Bitcoin; (2) long only; (3) no pyramiding, risk 2% per trade of high-water-mark equity. |
| 5:49-6:45 | Result, overnight version (details in section 5). |
| 6:46-7:44 | Swap fees of almost half a million dollars over the test. Idea: day-trading version. Close at 4:30 p.m. New York, reopen at 6:00 p.m. if price is still above the stop. |
| 7:44-8:30 | Result, day-trading version: better on every headline number except max drawdown (about equal). |
| 8:31-10:43 | The free indicator: draws entry line, trailing-stop line, active-stop line; works on 1 to 30 minute charts; lines move once a day at 5:00 p.m. New York. Settings walk-through. |
| 10:44-11:35 | Three Nasdaq trade examples on the indicator: last trade small profit; a recent loss; an older trade with more than 17% in under 2 months. |
| 11:36-11:50 | Tried on stocks "very quickly": "incredibly good" first impression, "do your own research". No figures. |
| 11:51-12:28 | Why no strategy-tester script: one asset alone gives few trades a year and slow growth; a portfolio of five gives many more trades, so compounding works. The charting site tests one asset at a time. |
| 12:29-13:08 | Conclusion "yes, it still works" with adaptation. Closing quote from the 1989 book: rules could be published in a newspaper and no one would follow them. Remarks on the trading-education industry. |

## 3. Whose strategy it is said to be, and how the maker reconstructed it

- Said to be the rule set taught by Richard Dennis to his apprentices (the "turtles"), which was published free in 2003 by one of them and described in a 2007 book (1:44-2:50, description sources).
- How the maker says he reconstructed it: he took the public rules, "tested them and adapted them to today's markets" (3:19-3:29). He does not say which of the original rules he kept besides the ones in section 4, and he does not say he checked his version against the published rules line by line. The original has two entry systems, a skip rule after a winning trade, a volatility-based position size and pyramiding up to a limit (mine, from general knowledge, not said in the video). The video mentions none of these except pyramiding and the 20/10 pair. So the version tested is the maker's reduced version, not "the Turtle system".
- Source list in the description: a 1989 newspaper article, a free PDF of the original rules (2003), a 2007 book by an original apprentice, and a 1989 interview book. Not opened here.

## 4. The trading procedure as a table of rule elements

| Element | Value given | Time |
|---|---|---|
| Markets | S&P 500, Nasdaq, gold, silver, Bitcoin (five). Which contract or feed (futures, spot, cash index, CFD): NOT GIVEN in the words. The chart in the indicator demo is a cash-index chart (screen, 8:40 onward; the label is small) | 5:11-5:16 |
| Direction | Long only (the original traded both ways) | 5:19-5:28 |
| Timeframe of the rule | Daily levels: 20-day high, 10-day low, ATR over 20 days. "Days" = a trading day ending at 5:00 p.m. New York (9:21-9:25). Bars used for the backtest (daily, intraday, tick): NOT GIVEN | 3:56, 4:14, 4:24, 9:21 |
| Time of day (overnight version) | Always in market; levels update once a day at 5:00 p.m. New York | 9:21 |
| Time of day (day-trading version) | Close any open trade at 4:30 p.m. New York; reopen at 6:00 p.m. New York if price is above the stop | 7:11-7:27 |
| Time zone | New York time (words); the screen also shows EST in a prop-firm rule page. Whether daylight saving is followed: NOT GIVEN | 7:14, 7:27 |
| Setup | None other than the breakout. "No confirmation, no indicator, no opinion" | 3:56-4:05 |
| Entry | Buy when price goes above the highest price of the last 20 days. Whether "highest price" is high or close, whether today is included, whether the order is a stop order at the level or a close above it, what happens on a gap: NOT GIVEN. The screen card says "highest high of the last 20 days" (screen) | 3:53-4:01 |
| Fixed stop | Entry minus 2 ATR, ATR over the last 20 days; never moves. ATR type (simple, smoothed): NOT GIVEN | 4:12-4:21 |
| Trailing stop | Lowest price of the last 10 days, recalculated each day. Whether lowest low or lowest close, and whether the current day is included: NOT GIVEN | 4:22-4:32 |
| Exit | First of the two stops hit. No take profit | 4:06-4:36 |
| Re-entry after a stop | NOT GIVEN. (After a stop, a new buy needs price above the 20-day high again; the video does not say so.) | |
| Position size | 2% risk per trade, "calculated on the high water mark" = 2% of the highest equity ever reached. How "risk" is measured (distance to the fixed stop is the natural reading, mine, not said), lot rounding, leverage and margin limits, and a cap on total open risk across the five markets: NOT GIVEN | 5:40-5:50 |
| Pyramiding | None (the original added to winners) | 5:30-5:41 |
| Filters | None stated. (No trend filter, no skip rule.) | 3:56-4:05 |
| Indicator names and settings | Four editable values: days for the highest high (original 20), days for the lowest low (original 10), ATR length, ATR multiple (the words give no default for the last two; the values in the dialog are too small to read; the rule cards give 20 and 2). Day-trading switch with close time (default 4:30 p.m.) and reopen time (default 6:00 p.m.) | 9:35-10:28 |
| Swap and spread | Spread "paid again" in the day version; swap saved. The values per market: NOT GIVEN in the words (partly on screen, section 5) | 7:30-7:36 |
| Weekend, holiday handling | NOT GIVEN | |
| Trades per day, daily loss limit | NOT GIVEN | |

## 5. Every number or result claim in the video

Story and background claims (all the video's own, none checked):

| Claim | Time |
|---|---|
| About 1,000 answered the advertisement | 0:25 |
| Trained just over 20 people | 1:09 |
| Some accounts raised "as much as $2 million" | 0:40 |
| 80% average annual compound return for 14 of them, reported 5 Sept 1989 | 1:28-1:37 |
| Experiment about 4.5 years | 1:26 |
| Credited with more than $100 million of profits; no audited figure | 2:00-2:09 |
| Seminars up to $2,500 a ticket; rules website $999 | 2:24-2:32 |

The maker's own backtest (all from the words; the screen is in the companion file):

| Claim | Time |
|---|---|
| Five markets, "nearly 11 years" (screen: 2016 to 2026, 10.7 years in a cost panel) | 5:11, 6:50 |
| $100,000 became $1,332,967; annualised 27.3% (overnight version) | 5:56-6:07 |
| Maximum drawdown 37.6% | 6:07 |
| Profit factor "1.8" (screen 1.88); Sharpe 1.04 | 6:11-6:16 |
| Two losing years out of 11: 2018 and 2022; in every other year except 2026 drawdown never above 20% | 6:18-6:33 |
| All five markets profitable; Bitcoin profit factor 3.01 on 66 trades | 6:35-6:45 |
| Swap fees almost half a million dollars over the test | 6:50-6:56 |
| Day version: 31.2% a year against 27.3%; max drawdown 37.9% against 37.6% | 7:45-7:58 |
| Day version: profit factor 1.88 to 2.11; Sharpe 1.04 to 1.31 | 7:58-8:08 |
| Day version: same two losing years; Bitcoin profit factor 3.01 to 2.72; all others improve | 8:09-8:27 |
| Nasdaq example: last trade small profit; a loss; an older trade gained more than 17% in under 2 months | 10:46-11:35 |
| Stocks: "incredibly good" first impression (no numbers) | 11:36-11:42 |
| Each single asset gives only a few trades a year | 11:59-12:03 |
| 1989 quote about publishing rules | 12:41-12:48 |

## 6. Conditions of the test the video reports

| Condition | What the video gives |
|---|---|
| Market | Five: S&P 500, Nasdaq, gold, silver, Bitcoin. Instrument type: NOT GIVEN |
| Period | "Nearly 11 years" (words); 2016 to 2026 and 10.7 years (screen). Exact start and end dates: NOT GIVEN. 2026 is a part year |
| Data source, bar size, time zone of data | NOT GIVEN. (The day-trading chart on screen says 5-minute prices, Nasdaq.) |
| Number of trades | 346 overnight (screen, sum of per-market 66, 70, 79, 64, 67); 45% winners (screen, small print). Day-trading version trade count: NOT GIVEN |
| Costs | Spread and overnight financing are included: the per-market screen says "net of spread and financing" and the words discuss both (6:50-7:40). Commission: NOT GIVEN. Cost size per market: only partly readable on screen. Whether the figures are net for the headline numbers: the words do not say; the screen header for the per-market table does |
| Slippage, execution delay | NOT GIVEN |
| Account | $100,000 start, 2% risk per trade on the high-water mark (so the 27.3% depends on that sizing) |
| Number of variants tried | NOT GIVEN. At least two reported (overnight, day). The video says the indicator settings can be changed and "test different configurations" (9:42-10:04) but never says whether the maker tried other values (such as other day counts, other ATR multiples) before choosing 20/10/2 |
| How the maker chose the changes | The three changes (markets, long only, no pyramiding) are given with reasons that are the maker's opinion (5:01-5:42). He does not say they were chosen before looking at results |
| Data kept unseen (out of sample) | NOT GIVEN. No separate test period is shown |
| Statistical test, confidence interval | NOT GIVEN |
| Sample size caveat | Said once: Bitcoin "just 66 trades" (6:42) |
| Cost of the day-version change | The day version removes swap but pays the spread again and loses 90 minutes of price action (7:30-7:40). The screen says the Nasdaq moves only a small amount in that gap on a typical day (digits unreadable) |

## 7. What is left to the eye (judgment) rather than a rule

- The strategy itself is mechanical as described. No eyeballing in the rule.
- The choice of markets ("trending", "long-term upward drift", 5:01-5:28) is the maker's judgment, made with hindsight about what worked in the 2016 to 2026 period (mine: this is a reading of the video, not a statement of fact).
- Choosing day or overnight version is left to the trader (prop-firm rules, convenience).
- The three trade examples are chosen by the maker; no selection rule.

## 8. Garbled or unclear caption words

- "sharp ratio" = Sharpe ratio. Clear.
- "swap fees" = overnight financing. The maker uses the word as the broker term.
- "profit factor of 1.8" (6:13): the screen shows 1.88; the caption cut the last digit or the maker rounded.
- "Nasdaq 5-minute prices... moves 0.06%" is a screen caption, not in the words; the digits are blurry.
- The captions are machine text; "2026" in "except 2026" (6:30) is right against the screen table.

## 9. Possible edge cards

Only ideas that can in principle be written as exact rules and tested on old price data. No recommendation, ranking or scheduling.

**Card A. 20-day-high breakout, long only, 2 ATR fixed stop plus 10-day-low trailing stop (overnight version).**
- Reason the video gives: markets sometimes trend for weeks; unpredictable, so buy every breakout, take many small losses and let a few big winners pay for them (3:35-3:52).
- Exact rules given: buy above the highest price of the last 20 days; fixed stop 2 ATR(20 days) below entry, never moved; trailing stop at the lowest price of the last 10 days, updated daily; exit at the first hit; no take profit; long only; levels update once a day at 5:00 p.m. New York; risk 2% of high-water-mark equity per trade; no pyramiding.
- Values NOT GIVEN (to ask the project owner, never invent): which price (high, close) defines the 20-day and 10-day extremes; whether today is included; order type and fill price on the breakout (stop order at the level, or next open); gap handling; ATR type; whether the fixed stop is measured from the fill; re-entry rule after an exit; the exact risk formula and size rounding; limit on total open risk across markets; contract or feed per market; weekend and holiday handling; costs per market.
- Data a test would need: daily open, high, low, close for each market with a defined 5:00 p.m. New York day boundary (so intraday bars, at least hourly, resampled to that day); spread and overnight financing per market per period; a long history, not only 2016 to 2026.

**Card B. Same as Card A, day-trading version (flat 4:30 p.m. to 6:00 p.m. New York, reopen if above stop).**
- Reason given: avoids overnight financing and spread widening, useful for prop-firm accounts; the lost 90 minutes holds little price movement (6:46-7:40).
- Exact rules given: all of Card A, plus close any open trade at 4:30 p.m. New York whatever the price; at 6:00 p.m. reopen if price is still above the stop loss.
- Values NOT GIVEN: which stop is meant by "the stop loss" at the reopen (fixed, trailing or the closer one); whether the reopen counts as a new trade for sizing and trade count; whether the stop is re-based on the reopen price; how the spread is charged at close and at reopen; behaviour on days with an early close, weekends and Bitcoin (which trades all week); what happens if price gaps below the stop during the gap; same list as Card A.
- Data a test would need: intraday bars (5-minute or finer) with the 4:30 and 6:00 p.m. New York times and bid/ask or spread data at those times; financing rates for the overnight comparison. Must be logged as a separate variant from A.

**Card C. Portfolio of the five markets taken together.**
- Reason given: each market gives only a few trades a year, so compounding has little to work with; five markets together give about 32 trades a year (screen) and faster growth (11:51-12:28).
- Exact rules given: Card A or B on five markets with the same risk setting.
- Values NOT GIVEN: how overlapping signals are handled, any cap on total risk or margin, correlation rules, order in which simultaneous signals are filled.
- Data a test would need: aligned daily or intraday series for all five markets over the same dates.

**Card D. Parameter choices (20, 10, 20 and 2) as a fixed set.**
- Reason given: 20 and 10 are called the original values (9:44-9:54); 20 and 2 for the ATR are from the rules (4:14-4:19); the maker lets the user change them but gives no reason to prefer other values.
- Exact rules given: the four values only.
- Values NOT GIVEN: whether other values were tried and how they performed. Any test of other values counts as extra variants (counts toward N).
- Data a test would need: as Card A.

Not usable as a card: the stocks remark (11:36, no rule, no figures) and the story of the original apprentices (no rules beyond the ones above).
