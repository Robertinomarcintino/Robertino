# Notes: "Four AIs compete to build the best Trading Strategy" (video id uJOXkz3qgw8)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Companion file with the picture reading: `pictures_uJOXkz3qgw8.md`.

---

## 1. Source and limits

- Source: YouTube, channel Revelio Trading, published 2026-12-04, 19 min 26 s.
- What was read: the info file (title, description, chapters), the full auto-caption text (563 lines, 0:00 to 19:13) and all 14 picture sheets next to the words of the same seconds.
- Not read, not fetched: the code repository the video links. The video says the code of all four strategies is there (18:46-18:51). Several rules below are therefore NOT GIVEN in the words because the maker says "you can find them in the code" (8:42, 10:26).
- Auto-captions. Garbled or doubtful words are listed in section 9.
- All claims are the video's own. The maker ran the tests himself with his own Python code. None of the numbers was checked here and none is a result of this project.
- Promotion: a hosting company is the sponsor (6:31-8:04, with an affiliate link and a discount code in the description). Noted, not followed. The description also says the video is not financial advice.
- Time stamps are m:ss from the caption file; captions can run a few seconds off the pictures.

## 2. What the video says, in time order

| Time | Content |
|---|---|
| 0:00-0:41 | Intro: four AI models compete to build the best strategy. Code for all four will be given. The winner will be analysed so viewers can run it. Joke: the maker "threatened" them with cancelling subscriptions. |
| 0:43-0:56 | The four: ChatGPT, Claude, Gemini, Grok. Each used its strongest model available in November 2026, at maximum effort. |
| 0:58-1:31 | Rules, part 1: same price data 2012 to 2020 for all. Nine training years. They may build, test and adjust freely. These years do not count in the ranking. Overfitting explained. |
| 1:31-1:47 | The ranking uses only 2021 to November 2026. |
| 1:47-2:04 | Score: Calmar ratio (return divided by biggest drop on the way). Higher is better. |
| 2:06-2:28 | Anti-cheat: data from 2021 on was deleted from the maker's computer, internet blocked for the AIs. They still know roughly what happened in the world, but never had the exact prices. |
| 2:28-2:52 | Each AI starts with $10,000, pays "realistic trading costs", has free choice among 42 markets and any style. One extra opponent: the S&P 500 held. |
| 2:55-4:56 | Grok: three-average trend rule on the Nasdaq, daily. Training results. Maker doubts it beats the Nasdaq itself. |
| 4:56-6:29 | Gemini: buy-the-dip on daily candles (S&P 500, Nikkei), reversed on gold. Training results. Explains why three drawdowns are exactly 34%. |
| 6:31-8:04 | Sponsor segment. Skipped. |
| 8:05-9:27 | ChatGPT: opening-range breakout, 5-minute candles, S&P 500 and DAX. Training results. |
| 9:29-11:12 | Claude: time-of-day and day-of-month rules on USD/JPY and EUR/USD. Maker says he secretly supports it. Training results. |
| 11:13-12:12 | Joke banter by the AIs, then "place your bets". Unseen years start from a fresh $10,000 on 1 Jan 2021 (12:21). |
| 12:12-15:34 | Results revealed from 5th place to 1st. |
| 15:34-17:11 | The winner's exact rules (Claude). |
| 17:11-18:39 | Two risks of the winner: costs, and change of the reason behind the edge. |
| 18:39-19:13 | Final thoughts: ideas worth building on in all four; code on GitHub; sponsor thanks. |

## 3. The contest rules as spoken

| Item | What the video says | Time |
|---|---|---|
| Training data | Same price data for all four, 2012 to 2020 (nine years). | 0:58-1:03 |
| What they could do with it | Build, test, adjust as much as they wanted. | 1:05-1:09 |
| Unseen years | 2021 through November 2026 (picture: 1 January 2021 to 27 November 2026). | 1:45-1:49; 12:21 |
| Unseen data protection | 2021+ prices deleted from the maker's computer; internet blocked for the AIs. Models may still know the world events of those years. | 2:06-2:26 |
| Score | Calmar ratio = return divided by the biggest drop during the period. Picture example: 15% / 30% = 0.5. Ranking uses unseen years only. | 1:56-2:04 |
| Return measure | "Return a year" (annualised, on the tables). Whether annualised from compounded growth: NOT GIVEN. | tables |
| Starting money | $10,000 each, and again $10,000 on 1 Jan 2021 for the unseen run. | 2:28; 12:19-12:24 |
| Position size / leverage | The maker scaled each strategy's size so its worst training drop equals the S&P 500's (34.0%). Grok is the exception: no leverage, cannot exceed 100% of the account. The size factors themselves: NOT GIVEN (except Claude's lots, section 5). | 5:58-6:12 |
| Costs | Each AI "paid realistic trading costs on each trade". The numbers: given only for Claude's unseen run (spread 0.1 pips, commission $3.50 per lot), see section 5. For the other three: NOT GIVEN. For Claude's training run: NOT GIVEN. | 2:28-2:32; 17:30-17:39 |
| Slippage | Not included (said for Claude's test). For the others: NOT GIVEN. | 18:03 |
| Markets | Free choice among 42 markets; any style from speculative to long-term. | 2:34-2:40 |
| Benchmark | S&P 500 held. Beating it is the minimum bar. For Grok the maker also computes Nasdaq held. | 2:42-2:50; 4:39 |
| Bar data used / data source / time zone of data | NOT GIVEN. | |

## 4. Results as spoken and as shown

Spoken figures are marked "said"; the rest is read off the tables (see pictures file for digit-misreading caveats).

### Training years 2012 to 2020

| | End balance | Return a year | Max drawdown | Calmar | Trades | Time stamp (spoken) |
|---|---|---|---|---|---|---|
| Grok | $26,220 (said) | 11.4% (said) | 18.6% (table; said "almost half" of S&P's) | 0.61 (said) | 187 (table) | 3:59-4:35 |
| Gemini | $229,104 (table) | 41.8% (said) | 34.0% (said) | 1.23 (said) | 921 (table) | 5:43-5:55 |
| ChatGPT | $34,170 (said) | 14.7% (said) | 34.0% (table; "same reduction" said) | 0.43 (said) | 747 (table) | 8:48-9:02 |
| Claude | $633,789 (said) | 58.8% (said) | 34.0% (table) | 1.73 (said) | 3,493 (table) | 9:49-11:01 |
| S&P 500 held | $29,007 (table) | 12.6% (said) | 34.0% | 0.37 (said) | none | 4:05-4:35 |
| Nasdaq held | NOT GIVEN | NOT GIVEN | NOT GIVEN | 0.71 (said) | | 4:39-4:46 |

Other training statements: Grok had two losing years of nine (4:53). Gemini had one losing year, 2017, and more than doubled in 2020 (6:14-6:21). ChatGPT's best three years were the last three of training (9:14-9:20). Claude positive in all nine years (11:02).

### Unseen years 2021 to Nov 2026

| Place | Strategy | End balance | Return a year | Max drawdown | Calmar | Trades (table) | Spoken at |
|---|---|---|---|---|---|---|---|
| 1 | Claude | $57,981 | 34.7% | 22.7% | 1.53 | 2,039 | 15:11-15:25 |
| 2 | Grok | $20,811 | 13.2% | 14.3% | 0.92 | 130 | 14:15-14:26 |
| 3 | Gemini | $85,956 | 44% | 56% (table 55.9%) | 0.79 | 713 | 13:16-13:42 |
| 4 | S&P 500 held | NOT SPOKEN (table $19,437) | 11.9% | 25% (table 25.3%) | 0.47 | none | 12:56-13:07 |
| 5 | ChatGPT | $20,619 | 13% | almost 39% (table 38.8%) | 0.34 | 619 | 12:28-12:40 |

Other unseen statements:
- ChatGPT worked until mid-2025, then "fell apart" (12:42-12:46).
- Gemini: 44% a year is even more than in training, so the maker says there was no overfitting. At half the size: about 22% a year with a 31% drop (13:48-13:53). That half-size run is a remark, not a table row.
- Nasdaq held over the same years: 13.2% a year, drop almost 36% (table 35.6%). Grok matched the return with less than half the drop (14:29-14:44).
- Claude made money in all nine training years and all six unseen years (15:27-15:33).
- Per-year unseen table: only shown, not spoken (in the pictures file).

## 5. The four strategies, rule by rule

"NOT GIVEN" means the words and pictures do not say it. Where the maker says more rules exist in the code, that is marked.

### 5.1 Grok (trend following)

| Element | Value | Time |
|---|---|---|
| Market | Nasdaq (which index or product: NOT GIVEN) | 2:59 |
| Timeframe | Daily chart | 3:01 |
| Time of day / time zone | NOT GIVEN (daily closes) | |
| Days | NOT GIVEN | |
| Entry | Account split in three equal-looking parts (equal split: picture only). Part 1 is invested while the Nasdaq is above its 50-day average, part 2 above its 150-day, part 3 above its 200-day. Type of average (simple or other): NOT GIVEN. | 3:07-3:20 |
| Exit | When the price closes below an average, that part is sold and held in cash until a close above it again. | 3:21-3:27 |
| Stop | None. | 3:28 |
| Target | None (NOT GIVEN as a concept). | |
| Short selling | None. | 3:28 |
| Position size | Fully invested up to 100%, no leverage. | 6:06-6:12 |
| Filters | None mentioned. | |
| Costs | NOT GIVEN. | |
| Trades | About 20 a year (3:30); table 187 in 9 years, 130 in 5.9 years. | |
| Execution price (close, next open): | NOT GIVEN | |
| Interest on cash: | NOT GIVEN | |

### 5.2 Gemini (buy the dip, with a reversed rule for gold)

| Element | Value | Time |
|---|---|---|
| Market | S&P 500 (daily); same rule on the Nikkei (Japanese index); gold with the rule reversed. Which products: NOT GIVEN. | 5:01; 5:30-5:38 |
| Timeframe | Daily | 5:01 |
| Time of day / time zone | NOT GIVEN | |
| Days | NOT GIVEN | |
| Entry (S&P, Nikkei) | Take a daily candle, divide its high-to-low range into five equal parts. If the day closes in the bottom part, buy. Exact entry price and time (that close? next open?): NOT GIVEN. | 5:03-5:10 |
| Exit | Take the next day's candle, divide it in two halves. If it closes in the upper half, close the trade. Otherwise close "the next day". Trade lasts at most about two days. (Reading of "otherwise" is not fully clear: mine, the picture shows a two-day span.) | 5:12-5:24 |
| Stop | An "emergency stop loss"; size NOT GIVEN. | 5:26-5:28 |
| Target | None other than the exit rule. | |
| Gold | Reversed: instead of buying a dip, buy after a strong day to capture momentum. What counts as strong, and the gold exit and stop: NOT GIVEN. | 5:37-5:41 |
| Position size | Scaled so training max drop = 34.0% (S&P's). Factor NOT GIVEN. Half size also shown as a remark. | 5:58-6:04 |
| Filters | None mentioned. | |
| Costs | NOT GIVEN. | |
| Trades | Table: 921 in training, 713 unseen. | |

### 5.3 ChatGPT (opening range breakout)

| Element | Value | Time |
|---|---|---|
| Market | S&P 500 and DAX (German index). Product (cash, futures, CFD): NOT GIVEN. | 8:13-8:18 |
| Timeframe | 5-minute candles (picture: "1 candle = 5 minutes") | |
| Time of day / time zone | Market open, then the first 30 minutes form the range. Open times and time zone for each index: NOT GIVEN. | 8:18-8:25 |
| Days | NOT GIVEN | |
| Entry | Mark the high and low of the first 30 minutes (the "opening range"). If price rose in those 30 minutes, wait for the first 5-minute candle to close above the range, then buy. Short: reverse everything. Exact meaning of "price rose" (open to 30-minute close?): NOT GIVEN. | 8:24-8:41 |
| Stop | On the opposite side of the range. | 8:32 |
| Target | None ("no profit taking"). | 8:34 |
| Exit | Closed 2 h 30 min after the market opens. | 8:35-8:37 |
| Position size | Scaled to match 34.0% training drop. Factor NOT GIVEN. | |
| Filters | "A few more filters", said to be in the code. NOT GIVEN. | 8:42-8:47 |
| Costs | NOT GIVEN. | |
| Trades | Table: 747 training, 619 unseen. | |

### 5.4 Claude (clock and calendar, three trades)

| Element | Value | Time |
|---|---|---|
| Market | Trade 1 and 2: USD/JPY. Trade 3: EUR/USD. No indicators, no patterns. | 9:31-9:36; 10:15 |
| Timeframe | Clock times only (bar size used in the test: NOT GIVEN). | 10:41 |
| Time zone | Trades 1-2: Tokyo time. Trade 3: London time. Daylight-saving handling: NOT GIVEN. | 15:43-16:23 |
| Days, trades 1-2 | The 5th, 10th, 15th, 20th, 25th and 30th of each month. If the date falls on a weekend, the preceding Friday. In February the 30th is omitted. | 15:43-15:59 |
| Days, trade 3 | Every weekday (words: "every day of the week"; pictures: Monday to Friday highlighted). | 10:15; 16:16 |
| Trade 1 | Buy USD/JPY at 9:30 Tokyo; close at 9:55. Stop 0.5% of entry price. | 16:00-16:14 |
| Trade 2 | At 9:55 sell (go short) USD/JPY; close at 10:30. Stop 0.5% of entry price. | 16:05-16:14 |
| Trade 3 | Sell EUR/USD at 9:00 London time (see section 9: another caption says 1:00 a.m.); close at 1 p.m. London. Stop 1% of entry price. | 16:16-16:29 |
| Target | None other than the clock exit. | |
| Position size | Per $10,000 in the account: 1.7 lots for trade 1, 0.7 lots for trade 2, about 0.6 lots for trade 3. Whether this scales with the growing account, and rounding: NOT GIVEN (the phrase "per $10,000" suggests scaling: mine). | 16:29-16:39 |
| Filter | For each of the three trades the strategy keeps a paper record of what the trade would have made on all days, including skipped days. If the last two years add up to a loss, that trade stops. It starts again when the record turns positive. Update frequency and how the sum is built (pips or money, sliding window): NOT GIVEN. | 16:41-17:10 |
| Other rules | "A few more rules" said to be in the code. NOT GIVEN. | 10:26-10:31 |
| Costs | Unseen run: spread 0.1 pips, commission $3.50 per lot (the maker's own broker). Double commission $7.00: 24% a year, 30% drop (table 29.7%), Calmar 0.81. Slippage not included. For training: NOT GIVEN. | 17:30-18:09 |
| Trades | About 390 a year (10:21; table 3,493 / 9 years) and about 350 a year in the unseen years (17:16; table 2,039). Commissions paid in the unseen years: more than $16,000 (table $16,325). | |

## 6. Why each strategy should work, as the video says

| Strategy | Reason given by the video | Time |
|---|---|---|
| Grok | The old saying "time in the market beats timing the market": Grok tries to prove it wrong. In training the averages gave up about 1 point of yearly return and cut the drop by almost half (also: leaves room for leverage, at the price of a bigger drop and financing costs). Maker's own doubt: the Nasdaq held scores a better Calmar (0.71) in training. | 3:37-4:49 |
| Gemini | No reason is given for why dips should rebound, beyond "buying during the crash continued to work" (13:30). Gold reversed rule: capture momentum (5:41). | |
| ChatGPT | No reason given. The maker guesses ChatGPT picked something it expects to keep working rather than a good-looking training curve. | 9:08-9:14 |
| Claude | Japanese banks set the dollar rate for their customers at 9:55 Tokyo. On the 5th, 10th, 15th, 20th, 25th, 30th Japanese companies pay bills and need dollars, so the dollar tends to rise against the yen before 9:55 and fall after. EUR/USD short: no reason given. Paper-record filter: markets change, an edge can fade, the danger is trading a configuration long after it stopped working. | 9:39-10:03; 16:46-16:54 |

## 7. What the maker concludes

- Claude wins (Calmar 1.53). Maker says it impresses him because it starts from what banks and companies do, with no indicators or timeframes, like his own method (10:26-10:47).
- Gemini: no overfitting, but the 56% drop costs it the ranking; remedy given is smaller size (13:39-13:53).
- Grok: second; "at least in these six years" it showed the old saying wrong (14:44-14:50). Earlier he was not convinced it beat the Nasdaq (4:46).
- ChatGPT: last; worked until mid-2025 then broke (12:42).
- Two risks for Claude: costs (large size, many trades) and a change in the reason behind the edge (banks and companies changing habits). He praises the paper-record switch as protection against "alpha decay" (18:11-18:24) but still wants the reason understood (18:24-18:44).
- Closing: many interesting ideas even in the losing strategies; use them to build and test your own (18:51-18:58).
- Training figures are the maker's own re-runs of each AI's code (3:53 "I tested the strategy").

## 8. Single run, no repeat: what the video does not do

- One run per model. No test of other years, other costs for the other three, or other parameters (except Claude's double commission and Gemini's half size).
- No statement of how many variants each AI tried in training (N). The models "could adjust as much as they wanted" (1:05).
- Position sizes were set by the maker looking at the training result (5:58-6:04), so the training Calmar of three strategies is set partly by that scaling.

## 9. Garbled caption words not resolved

| Caption time | Caption | Reading |
|---|---|---|
| 0:44; many | "Grock" | Grok. |
| 1:58; many | "Calm ratio" | Calmar ratio. |
| 3:07-3:11 | "Divide the bill... first part is reversed" | Probably "divide the account... first part is invested". Resolved by the picture ("invested"). |
| 3:13 | "average price of the last 50 days" | A moving average of closes; type not stated. |
| 4:07 etc. | "maximum drop", "reduction" | Drawdown. |
| 8:24 | "aperture range" | Opening range (picture says "Opening range"). |
| 10:17-10:19 | "1:00 a.m. London time" (EUR/USD sell) | Conflicts with "9:00 a.m." at 16:21 and with the picture. NOT RESOLVED by the words; picture and the later words favour 9 a.m. (see pictures file). |
| 10:21 vs 17:16 | "390" vs "350" trades a year | Not a garble: 3,493 / 9 is about 388 (training), 2,039 / 5.9 is about 346 (unseen) (mine). |
| 12:21; 13:55 | "over-adjustment", "overadjustment" | Overfitting. |
| 11:49-12:08 | Joke banter, several lines | Not rules. Skipped. |
| 15:26 | "clockwise" | Probably "clock-wise", i.e. at clock times. |
| 16:16 | "At 9:00 a.m. At London time" | 9:00 a.m. London time. |
| 7:42 | "Black Friday offer up to 85%" | Promotion; the picture shows a different percentage. Skipped. |
| 19:06 | "Rivalio", "Revellio" | The channel name; promotion code. Skipped. |
| 14:22 | "Calm ratio of 0.92", etc. | Consistent with the table. |

## 10. Corrections to the earlier picture-only notes

Earlier file: `mt5_bot/reports/notes_video_four_ais_contest.md` (not edited).

| Earlier line (brief) | What the words say |
|---|---|
| "NOT available: the spoken narration" | Now read. All 563 lines. |
| "Any asset and any time frame, from scalping to long-term investing." | Complete: free choice of 42 markets (2:34-2:40). Incomplete before: markets count not stated. |
| Grok: "One part of the account is invested for each average the price is above." | Confirmed (3:07-3:27). Added: a part is sold when the price closes below its average and bought back on a close above; no leverage (6:06-6:12). |
| Gemini: "After a large down candle: buy near its low, sell on the bounce, exit after 2 days at the latest, stop loss below." | Not exact. The rule is: the day's range split in five; the day must close in the bottom fifth; exit when the next day closes in the upper half of its own range, otherwise after the next day (5:03-5:24). "Large down candle" is not the rule. |
| Gemini: "S&P 500, Nikkei, Gold, daily" (one rule) | The dip rule is for S&P 500 and the Nikkei. Gold uses the reversed rule: buy after a strong day (5:30-5:41). |
| ChatGPT: "Buy when price breaks above it" | Narrower: only if price rose in the first 30 minutes, entry at the close of the first 5-minute candle above the range; no profit target; shorts are the mirror; more filters exist in the code (8:24-8:47). |
| ChatGPT: "sell 2 h 30 min after the open" | Confirmed (8:35). |
| Claude: "USD/JPY... on marked days of the month (5, 10, 15, 20, 25, 30)... buy 9:30, close 9:55; then sell 9:55, close 10:30" | Confirmed (15:43-16:12). Added: weekend dates move to the preceding Friday; February has no 30th (15:53-15:59). |
| Claude: "EUR/USD, London time, on marked days: sell 5 a.m., close 1 p.m." | Wrong on two points. EUR/USD is traded on every weekday, not on marked days (10:15, 16:16; pictures show Monday to Friday). Sell time is 9:00 a.m. London by the later words (16:21), not 5 a.m.; one early caption says 1:00 a.m. (unresolved). Close 1 p.m. confirmed. |
| Claude: "Stop losses shown as 0.5%, 0.5% and 1%." | Confirmed (16:12-16:25). Each is a percentage of the entry price. |
| Claude: "Lots per $10,000: 1.7, 0.7 and 0.6." | Confirmed: buying yen 1.7, selling yen 0.7, euro "about 0.6" (16:29-16:39). |
| Claude: "the USD/JPY buy is switched on only while 'buying the dollar at 9:30' made money over its last two years on paper" | Incomplete. The switch applies to each of the three trades (16:55-17:08), not only the USD/JPY buy. The picture shows only the first one as an example. |
| "Reason given for Claude's edge: Banks fix the rate / Companies pay their bills" | Confirmed and extended: dollar tends to rise before 9:55 and fall after on those days (9:56-10:03). No reason is given for the EUR/USD short. |
| "In the training table three of the four strategies show a max drawdown of exactly 34.0%... (my reading: position size was scaled...)" | Confirmed by the words: the maker scaled sizes to match the S&P 500's training drop; Grok is the exception (5:58-6:12). |
| Training table (Claude, Gemini, Grok, ChatGPT, S&P) | Spoken figures match: Grok $26,220 / 11.4% / 0.61; Gemini 41.8% / 1.23; ChatGPT $34,170 / 14.7% / 0.43; Claude $633,789 / 58.8% / 1.73; S&P 12.6% / 0.37; Nasdaq Calmar 0.71. |
| Unseen table | Spoken figures match for all five (12:28-15:25). The S&P end balance and some drawdowns are not spoken. |
| "Slippage: not included." | Confirmed (18:03). Maker's reason: two very liquid pairs, slippage small and can go both ways (18:05-18:09). |
| "About 350 trades a year" | Both figures appear: about 390 a year (10:21, training) and about 350 (17:16, unseen). |
| "$16,325 paid in commissions" | Spoken as "more than $16,000" for the unseen years (17:25-17:29). |
| "As tested: spread 0.1 pips, commission $3.50 per lot." | The words add: $3.50 is what the maker pays his broker; some brokers charge up to $7 (17:39-17:44). |
| "The reason behind the edge can change" | Confirmed (18:11, 18:32-18:44). |
| "What stands out... time-of-day and day-of-month effect" (lead's reading) | Only partly right: the EUR/USD leg has no day-of-month condition (every weekday). |
| Not in earlier notes | Models used were each firm's strongest in Nov 2026 at maximum effort (0:48-0:54); internet blocked and 2021+ data deleted (2:06-2:26); sponsor segment (6:31-8:04); half-size Gemini remark (13:48); ChatGPT broke mid-2025 (12:42); Claude positive in all 15 years (15:27). |

## 11. Possible edge cards

Not a recommendation, ranking or schedule. Each card lists what the video gives, what it does not, and what data a test would need. Every NOT GIVEN value would have to be asked of the project owner, never invented. All claims are the video's.

### Card A: Claude, USD/JPY fix-window pair (trades 1 and 2)
- Reason given: Japanese banks set the day's dollar rate at 9:55 Tokyo; Japanese companies pay bills on the 5th, 10th, 15th, 20th, 25th, 30th and buy dollars; so the dollar rises against the yen before 9:55 and falls after.
- Rules given: on those dates (weekend dates move to the preceding Friday; February has no 30th), buy USD/JPY at 9:30 Tokyo, close at 9:55; sell at 9:55, close at 10:30; stop 0.5% of entry each; 1.7 lots (buy) and 0.7 lots (sell) per $10,000.
- NOT GIVEN: bar size and execution price; time-zone and daylight-saving handling; whether "Friday before" also applies to the 30th or to holidays (Japanese holidays: NOT GIVEN); the "few more rules" in the code; lot-size scaling and rounding; what the stop does when hit inside the window; costs in training.
- Data a test would need: USD/JPY bars fine enough to hit 9:30, 9:55 and 10:30 Tokyo (about 1-minute or 5-minute bars: mine), with a known time zone, spread data, and a calendar of Japanese bank holidays (mine).

### Card B: Claude, EUR/USD daily short
- Reason given: none.
- Rules given: every weekday, sell EUR/USD at 9:00 London time, close at 1 p.m. London; stop 1% of entry; about 0.6 lots per $10,000.
- NOT GIVEN: the sell time is in doubt (one caption says 1:00 a.m.; owner must confirm 9:00); whether holidays are skipped; costs in training; the extra rules in the code.
- Data: EUR/USD intraday bars with London time and daylight-saving info, spread.

### Card C: Claude, two-year paper-record switch (applies to cards A and B)
- Reason given: edges fade; stop trading a configuration after it stopped working.
- Rules given: per trade, keep a paper record on all days; if the last two years sum to a loss, stop; restart when the sum turns positive.
- NOT GIVEN: units of the sum (pips, money, percent); how often it is re-checked; whether the window slides daily or by trade; start-up behaviour in the first two years; whether skipped days count as trades.
- Data: the same bars as cards A and B, from two years before the first test day.

### Card D: Grok, three-average trend on the Nasdaq
- Reason given: avoids deep drops while giving up a little return; "time in the market" saying challenged. Maker doubts it beats Nasdaq held on Calmar in training (0.61 vs 0.71).
- Rules given: daily; thirds of the account on at 50, 150 and 200-day averages; sell a third on a close below its average, buy back on a close above; no stop, no short, no leverage; about 20 trades a year.
- NOT GIVEN: average type; Nasdaq product; execution price; interest on cash; costs; equal thirds (picture only).
- Data: daily closes of the chosen Nasdaq series from 200 days before the start.

### Card E: Gemini, daily dip buying (S&P 500, Nikkei)
- Reason given: none beyond "buying during the crash continued to work".
- Rules given: split the day's range in five; if the close is in the bottom fifth, buy; the next day, exit if it closes in the upper half of its range, otherwise exit after the next day; emergency stop.
- NOT GIVEN: entry price and time; stop size; whether trades overlap; position-size factor; costs; the maker's scaling to a 34% drop.
- Data: daily open, high, low, close for both indexes.

### Card F: Gemini, gold momentum variant
- Reason given: capture momentum after a strong day.
- NOT GIVEN: what a "strong day" is, entry, exit, stop, size, costs.
- Data: daily gold bars. Cannot be tested until the owner defines it.

### Card G: ChatGPT, opening range breakout (S&P 500 and DAX)
- Reason given: none. Maker guesses it was chosen for durability.
- Rules given: 5-minute bars; range = high and low of the first 30 minutes; if price rose in them, buy at the close of the first 5-minute candle above the range; stop at the opposite side of the range; no target; close 2 h 30 min after the open; shorts mirrored.
- NOT GIVEN: instruments; session times and time zones; test of "price rose"; the extra filters; size; costs; handling of days with no breakout.
- Data: 5-minute bars for both indexes covering their cash-session open, with time zones.

### Card H: Method idea, size scaled to match a benchmark's training drawdown
- Reason given: lets a fair Calmar comparison; the maker did it by hand.
- NOT GIVEN: the exact scaling procedure and leverage costs. It is a design choice of the contest, not an edge claim.
