# Pictures: "Four AIs compete to build the best Trading Strategy" (uJOXkz3qgw8)

Written 2026-12-05 by the Market analysis module. Picture pass only, re-read next to the words. No test, no market data, no number of my own. Companion to `notes_uJOXkz3qgw8_four_ais_contest.md` (words). The speaker's name is left out. Time stamps are m:ss; one still about every 9.9 seconds, 9 per sheet. All 14 sheets looked at (13 full sheets of 9 stills, 960x540 each; the 14th sheet holds one still, 320x180), each with the spoken text of the same seconds. I enlarged the result tables and the Claude strategy slides to read the digits. Time stamps for a still are the sheet start plus its position, so they can be up to about 10 seconds off.

Everything on screen is the video's own claim. Nothing here is checked.

## 1. Main finding in one paragraph

The video is almost all slides, no live charts: a cartoon office with four robots (one per AI), then tidy result tables and small rule diagrams on a cream background. The slides agree with the words on every figure I could compare. They add: the exact result tables (training and unseen, including per-year tables for Claude, Gemini and ChatGPT in training and for all five in the unseen years), the bar-chart style diagrams of each rule (Gemini's five-part candle, ChatGPT's opening range with "Buy", "Stop loss", "Sell" and "2 h 30 min"), calendars for Claude's trades (the USD/JPY days 5, 10, 15, 20, 25, 30 marked; every weekday marked for EUR/USD), the 0.5%, 0.5%, 1% stops, lots per $10,000 (1.7, 0.7, 0.6), the two-year on/off chart for the switch rule, and the cost table (0.1 pips, $3.50 and $7.00 per lot; slippage "not included"). Charts shown are schematic or averages ("average of those days, 2012 to 2020"), not real example trades. There is no price axis on any chart. One EUR/USD time label is hard to read; see section 5.

## 2. What is on screen, in time order

| Time | What is shown | What it adds to the words |
|---|---|---|
| 0:00-0:19 | Blank cream slide, then a code editor with a file open, then a cartoon office: four robots at desks, a fifth robot watching. | Mood only. |
| 0:20-0:50 | Office; title card "Four AIs compete to build the best trading strategy"; a screen above each desk shows a model label. Read, low resolution: ChatGPT "6.2 Astra", Claude "Fable 5.2", Gemini "4 Neon", Grok "4.7". | Model names not in the words. Digits and names may be misread. |
| 0:59-1:19 | "The rules": a row of years 2012 to 2026; 2012 to 2020 turn teal ("9 years of price data") with the words Build, Test, Fine-tune. A small line chart with three sliders: moving average, stop loss, take profit. | Shows the idea of fitting settings to the past. |
| 1:28-1:38 | "Overfitting": a rising line that stops, a shaded block, labelled Backtest, with the same three sliders. | Illustration. |
| 1:38-1:58 | "The rules" again; 2021 to 2026 turn orange "Unseen years", date line "1 January 2021 to 27 November 2026". Then "Calmar ratio = return a year / biggest drawdown" with a drawdown diagram and example 15% / 30% = 0.5. | End date 27 Nov 2026 not in the words. Example not in the words. |
| 2:08-2:28 | Office: screens "2012 to 2020 / 2021 to 2026"; then the 2021 to 2026 years crossed out and a "no" sign on each robot; then each screen "Account $10,000". | Matches "data deleted, internet blocked", "$10,000". |
| 2:38-2:48 | "Assets and time frames": a blurred list (not readable), arrow from "Scalping, trades of minutes" to "Long-term investing, trades of months or years". The S&P 500 appears as a sleeping character. | The list of 42 markets is blurred, not readable. |
| 2:57-3:37 | "Grok's strategy": Nasdaq daily chart; three account boxes fill one by one: "50 days invested", "150 days invested", "200 days invested", with the three average lines on the chart. Chips: "No stop loss", "No short selling", "About 20 trades a year". | Boxes show three parts. Equal sizes are not drawn as numbers. |
| 3:47 | Quote card "Time in the market beats timing the market." | Matches words. |
| 3:57-4:46 | Training table Grok vs S&P 500 (rows highlighted one by one: return, drawdown, Calmar). A Nasdaq column is added with Calmar 0.71. | Table figures in section 3. |
| 4:56-5:36 | "Gemini's strategy": S&P 500 daily. A big red candle is marked with a small box at its bottom; the next candle is a smaller one with a "Buy" tag at the bottom of the first candle and a "Sell" tag at a higher next candle; labels "2 days" and a dashed "Stop loss" line below. Tabs S&P 500, Nikkei, Gold (Gold highlighted): a big green candle with "Buy" at its top. | Pictures show the gold rule as "buy at the top of a strong green candle". Entry and exit are drawn at candle edges, not stated as prices. Stop loss distance not drawn to scale. |
| 5:46-6:25 | Gemini training table, then year table 2012 to 2020, with 2017 (-3.2%) and 2020 (+150.6%) outlined. | Figures in section 3. |
| 6:35-7:34 | Code window and sponsor product screens (an agent chat, "Pick your AI", settings). | Sponsor. Skipped. |
| 7:34-8:04 | Sponsor sale banner "Up to 77% ... this Cyber Week", order page. | Words (7:42) say up to 85% Black Friday; pictures say 77% Cyber Week. Promotion only. |
| 8:04-8:44 | "ChatGPT's strategy": "1 candle = 5 minutes", tags S&P 500, DAX. First candles after "Open", an orange "Opening range" band; "30 min"; green "Buy" tag when price leaves above; red "Stop loss" line at the band bottom; "Sell" tag at the far right; arrow "2 h 30 min". | Confirms entry above the range, stop at the other side, exit at 2 h 30 min. No target line drawn. The upward arrow beside the first candles seems to mark "price rose in the first 30 min". |
| 8:44-9:23 | ChatGPT training table, Calmar row with Grok 0.61 and Gemini 1.23 added; year table, 2018, 2019, 2020 outlined. | Figures in section 3. |
| 9:33-10:22 | "Claude's strategy": USD/JPY, a calendar with days marked, "Tokyo time", a time axis 9:00 to 11:00. A vertical line at 9:55 first; then a blue block 9:30-9:55 with "Buy" at 9:30 and "Close" at 9:55; then a red block 9:55-10:30 with "Sell" at 9:55 and "Close" at 10:30. A second chart EUR/USD, London time, with every weekday highlighted on the calendar, a red block from a morning time to "1 p.m." with "Sell" and "Close". | Shows that the USD/JPY trades use marked days and the EUR/USD trade uses all weekdays. The chart line is "average of those days, 2012 to 2020" (small text, read at 3x). |
| 10:22-10:32 | Code window. | |
| 10:32 | Both charts with "Stop loss" dashed lines. | |
| 10:42-11:02 | Claude training table; Calmar row highlighted; year table 2012 to 2020. | Figures in section 3. |
| 11:12-11:51 | Office: "Where they stand after the training years": 4th ChatGPT, 1st Claude, 2nd Gemini, 3rd Grok, each with a small score on its screen. Speech bubbles with the banter. | Order by Calmar in training: Claude 1.73, Gemini 1.23, Grok 0.61, ChatGPT 0.43. |
| 11:51-13:10 | "The unseen years: 2021 to 2026": table with five empty rows, filled from place 5 up. ChatGPT first, then the S&P 500, then Gemini. Robot speech bubbles. | Table figures in section 4. |
| 13:30-13:40 | Gemini third; a caption "Gemini at half the size" with no numbers visible. | Words give the half-size numbers (22% a year, 31% drop); the picture does not show them. |
| 14:00-14:40 | Grok second; a caption line "Nasdaq, buy and hold +13.2%", then a second red box 35.6%. | Matches words. |
| 14:49-15:09 | Claude first; speech bubble. | |
| 15:19 | Unseen year-by-year table, five columns. | Table in section 4. |
| 15:29-16:09 | Claude's strategy slides with numbers 1, 2, 3 on the three trades; a calendar for "October 2026" with a note "February: no 30th"; red tags "0.5%" (stop of trade 1 under the entry, trade 2 above the entry) and "1%" (EUR/USD, above the entry). | Confirms the percent stops. The calendar month October 2026 is just an example. |
| 16:28 | Label "Lots per $10,000 in the account", tags "1.7 lots" (trade 1), "0.7 lots" (trade 2), "0.6 lots" (trade 3). | Confirms the sizes; the "0.6" has no "about" on screen. |
| 16:38-16:58 | "One more rule": a long chart 2014 to 2026 of a line labelled "Buying the dollar at 9:30: what its last two years made, on paper", with a zero line (profit above, loss below). Then grey "Off" bands where the line sits below zero, and "On" near 2017-2018. | Shows the switch for trade 1 as an example; "Off" bands cluster after 2021. The "On/Off" bands start only after the line has two years of history. No numbers. |
| 17:08-17:38 | "Two risks / 1 Costs": "about 350 trades a year", "$16,325 paid in commissions, 2021 to 2026", table "As tested": spread 0.1 pips, commission $3.50, +34.7%, 22.7%, 1.53. | Exact commission total, not in the words. |
| 17:47-17:57 | Same table with a second column "Double commission": 0.1 pips, $7.00, +24.0%, 29.7%, 0.81; then a row "Slippage: not included". | Drawdown 29.7% (the words say "30%"). |
| 18:07-18:27 | "2 The reason behind the edge can change": the on/off chart again, then the USD/JPY calendar and a chart with a spike at 9:55 labelled "Banks fix the rate", "If the habits change", "Companies pay their bills". | Matches words. |
| 18:37 | Code repository page. | Link not followed. |
| 18:47 | "Four ideas to build on": four boxes - Grok "Trend following", Gemini "Buy the dip", ChatGPT "Opening range breakout", Claude "The Forex strategy". | Names the ideas. |
| 18:57-19:16 | Sponsor page, then "Thanks for watching!". | |

## 3. Tables of results readable on screen: training years 2012 to 2020

Headline table (end balance / annualised return / max drawdown / Calmar / trades):

| | Account at end | Annualized return | Max drawdown | Calmar | Trades |
|---|---|---|---|---|---|
| Grok | $26,220 | +11.4% | 18.6% | 0.61 | 187 |
| Gemini | $229,104 | +41.8% | 34.0% | 1.23 | 921 |
| ChatGPT | $34,170 | +14.7% | 34.0% | 0.43 | 747 |
| Claude | $633,789 | +58.8% | 34.0% | 1.73 | 3,493 |
| S&P 500 held | $29,007 | +12.6% | 34.0% | 0.37 | none |
| Nasdaq held | not shown | not shown | not shown | 0.71 | |

Year by year (read at 4x; a digit may be misread):

| Year | Claude | Gemini | ChatGPT | S&P 500 |
|---|---|---|---|---|
| 2012 | +14.7 | +21.0 | +9.4 | +10.2 |
| 2013 | +33.3 | +94.5 | -9.8 | +29.6 |
| 2014 | +30.6 | +9.5 | +13.5 | +12.2 |
| 2015 | +60.0 | +14.3 | +11.7 | -0.8 |
| 2016 | +153.0 | +55.3 | +1.9 | +8.9 |
| 2017 | +131.6 | -3.2 | +7.5 | +19.4 |
| 2018 | +74.8 | +22.6 | +36.4 | -6.3 |
| 2019 | +62.1 | +68.2 | +46.4 | +28.9 |
| 2020 | +19.5 | +150.6 | +24.8 | +16.1 |

A year-by-year table for Grok in training was not seen (the words only say two losing years of nine).

## 4. Tables of results readable on screen: unseen years 2021 to 2026

| Place | Strategy | End balance | Return a year | Max drawdown | Calmar | Trades | Calmar in training |
|---|---|---|---|---|---|---|---|
| 1 | Claude | $57,981 | +34.7% | 22.7% | 1.53 | 2,039 | 1.73 |
| 2 | Grok | $20,811 | +13.2% | 14.3% | 0.92 | 130 | 0.61 |
| 3 | Gemini | $85,956 | +44.0% | 55.9% | 0.79 | 713 | 1.23 |
| 4 | S&P 500 held | $19,437 | +11.9% | 25.3% | 0.47 | none | 0.37 |
| 5 | ChatGPT | $20,619 | +13.0% | 38.8% | 0.34 | 619 | 0.43 |

Nasdaq held, unseen: +13.2% a year, max drawdown 35.6%.

By year, unseen (%; the last year is a partial year to 27 Nov 2026):

| Year | Claude | Grok | Gemini | S&P 500 | ChatGPT |
|---|---|---|---|---|---|
| 2021 | +43.0 | +21.4 | +5.5 | +27.1 | +28.4 |
| 2022 | +143.3 | -11.8 | -30.0 | -19.4 | +9.2 |
| 2023 | +13.5 | +35.6 | +35.6 | +24.0 | +10.5 |
| 2024 | +13.9 | +20.4 | +62.5 | +23.5 | +32.2 |
| 2025 | +16.2 | +14.6 | +198.0 | +16.3 | -1.1 |
| 2026 | +10.9 | +3.9 | +77.3 | +6.5 | +1.9 |

Possible misread: 2023 shows +35.6 for both Grok and Gemini. I read the same digits twice at 4x. It may be real or a slide error; not resolved.

Cost table (Claude, unseen years):

| | As tested | Double commission |
|---|---|---|
| Spread | 0.1 pips | 0.1 pips |
| Commission per lot | $3.50 | $7.00 |
| Annualized return | +34.7% | +24.0% |
| Max drawdown | 22.7% | 29.7% |
| Calmar | 1.53 | 0.81 |
| Slippage | not included | not included |

Also on screen: about 350 trades a year; $16,325 paid in commissions, 2021 to 2026.

## 5. Instruments, timeframes, rules readable on screen

| Strategy | On screen |
|---|---|
| Grok | Nasdaq, daily chart; 50, 150, 200 days; chips "No stop loss", "No short selling", "About 20 trades a year". |
| Gemini | S&P 500, daily chart; tabs S&P 500, Nikkei, Gold; "Buy", "Sell", "2 days", "Stop loss" (dashed line, no number). Gold drawing: big green candle, "Buy" at its top. The five-part split of the candle is not drawn as lines; I saw only a small box at the candle's bottom. The words give the five parts. |
| ChatGPT | "1 candle = 5 minutes"; tags S&P 500, DAX; "Open", "Opening range", "30 min", "Buy", "Stop loss", "Sell", "2 h 30 min". |
| Claude | USD/JPY, Tokyo time: Buy 9:30, Close 9:55, Sell 9:55, Close 10:30; stop tags 0.5% and 0.5%. EUR/USD, London time: Sell (label read as 9 a.m.), Close 1 p.m.; stop tag 1%. Calendars: USD/JPY highlights 5, 10, 15, 20, 25, 30; EUR/USD highlights all Monday to Friday dates. "February: no 30th". Lots per $10,000: 1.7, 0.7, 0.6. |

Readability caution: the EUR/USD "Sell" time label at 9:33-10:22 looked like "5 a.m." at 3x; in larger stills at 15:49-16:09 it reads "9 a.m." The axis label left of it may be "6 a.m." or "8 a.m." (not resolved). The words say 9:00 a.m. London at 16:21 and "1:00 a.m." at 10:17.

## 6. Places where pictures and words disagree or differ

| Place | Words | Pictures |
|---|---|---|
| EUR/USD sell time | 10:17 "1:00 a.m."; 16:21 "9:00 a.m." | Label reads 9 a.m. in the larger stills; 5 a.m. at the smallest. |
| Max drawdown, double commission | "30%" (17:55) | 29.7% (rounded in the words). |
| Max drawdown, Gemini and S&P unseen | "56%", "25%" | 55.9%, 25.3% (same, rounded). |
| Trades per year | "about 390" (10:21), "about 350" (17:16) | "about 350" for the unseen years; table totals give both. |
| Euro lot size | "about 0.6 lots" | "0.6 lots" (no "about"). |
| Gemini half-size | 22% a year, 31% drop | Caption only; numbers not shown. |
| Sponsor offer | "up to 85%" Black Friday | "Up to 77%" Cyber Week (7:34). Promotion, skipped. |
| Gold rule | "reversed: buy after a strong day" | Picture: a big green candle with "Buy" at its top. Strong-day threshold not drawn. |
| Model names | "ChatGPT, Claude, Gemini, Grok" with "most advanced model" | Screens show other labels (6.2 Astra, Fable 5.2, 4 Neon, 4.7). Low resolution; not checked. |
| Everything else compared | | Agrees: years, balances, returns, Calmar, stops, lots, times. |
