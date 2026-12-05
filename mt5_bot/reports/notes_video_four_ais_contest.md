# Notes: "Four AIs compete to build the best Trading Strategy" (video)

Source: YouTube, channel Revelio Trading, published 2026-12-04, 19 min 26 s. Link given by the owner (O-092).
Linked by the video: code of the four strategies at github.com/Revelio-Trading/ai-trading-contest (not read, see limits).

## Limits of these notes
- Read from: the video's description and its still frames (one small frame every 10 seconds, 118 frames).
- NOT available here: the spoken narration (YouTube refused the captions) and the code repository (the request was refused in this session).
- All figures below are the video's own claims, read off small frames; a digit may be misread. None of them is a result of this project and none was checked here.
- Where a line says "(my reading)" it is inferred from the pictures, not stated on screen.

## The contest rules (as shown)
- Four models: ChatGPT, Claude, Gemini, Grok. Each starts with $10,000.
- 9 years of price data, 2012 to 2020, to build, test and fine-tune.
- Unseen years: 1 January 2021 to 27 November 2026. The models were not shown these years.
- Named danger: overfitting (a backtest that looks perfect because the settings were tuned to it).
- Score: Calmar ratio = return a year / biggest drawdown of the whole period. Example on screen: 15% / 30% = 0.5.
- Any asset and any time frame, from scalping to long-term investing.
- In the training table three of the four strategies show a max drawdown of exactly 34.0%, the same as the S&P 500. (my reading: position size was scaled so that the training drawdown equals the S&P 500's.)

## The four strategies
| Model | Idea | Market / time frame | Rules visible on screen |
|---|---|---|---|
| Grok | Trend following | Nasdaq, daily | Three moving averages: 50, 150, 200 days. One part of the account is invested for each average the price is above. No stop loss, no short selling, about 20 trades a year. |
| Gemini | Buy the dip | S&P 500, Nikkei, Gold, daily | After a large down candle: buy near its low, sell on the bounce, exit after 2 days at the latest, stop loss below. |
| ChatGPT | Opening range breakout | S&P 500 and DAX, 5-minute candles | First 30 minutes after the open = opening range. Buy when price breaks above it, stop loss at the other side of the range, sell 2 h 30 min after the open. |
| Claude | "The Forex strategy" (time of day and day of month) | USD/JPY and EUR/USD | USD/JPY, Tokyo time, on marked days of the month (5, 10, 15, 20, 25, 30 on the calendar shown): buy 9:30, close 9:55; then sell 9:55, close 10:30. EUR/USD, London time, on marked days: sell 5 a.m., close 1 p.m. Stop losses shown as 0.5%, 0.5% and 1%. Lots per $10,000: 1.7, 0.7 and 0.6. One more rule: the USD/JPY buy is switched on only while "buying the dollar at 9:30" made money over its last two years on paper; otherwise off. |

Reason given for Claude's edge (on screen): "Banks fix the rate" at 9:55 Tokyo time and "Companies pay their bills" on those days.

## Results on the training years 2012 to 2020 (video's figures)
| | Account at end | Return a year | Max drawdown | Calmar | Trades |
|---|---|---|---|---|---|
| Claude | $633,789 | +58.8% | 34.0% | 1.73 | 3,493 |
| Gemini | $229,104 | +41.8% | 34.0% | 1.23 | 921 |
| Grok | $26,220 | +11.4% | 18.6% | 0.61 | 187 |
| ChatGPT | $34,170 | +14.7% | 34.0% | 0.43 | 747 |
| S&P 500, held | $29,007 | +12.6% | 34.0% | 0.37 | – |

Nasdaq held: Calmar 0.71 (shown next to Grok).

## Results on the unseen years 2021 to 2026 (video's figures)
| Place | | End balance | Return a year | Max drawdown | Calmar | Trades | Calmar in training |
|---|---|---|---|---|---|---|---|
| 1 | Claude | $57,981 | +34.7% | 22.7% | 1.53 | 2,039 | 1.73 |
| 2 | Grok | $20,811 | +13.2% | 14.3% | 0.92 | 130 | 0.61 |
| 3 | Gemini | $85,956 | +44.0% | 55.9% | 0.79 | 713 | 1.23 |
| 4 | S&P 500, held | $19,437 | +11.9% | 25.3% | 0.47 | – | 0.37 |
| 5 | ChatGPT | $20,619 | +13.0% | 38.8% | 0.34 | 619 | 0.43 |

Nasdaq held, unseen years: +13.2% a year, max drawdown 35.6% (shown against Grok: same return, less than half the drawdown).

By year, unseen (%):
| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Claude | +43.0 | +143.3 | +13.5 | +13.9 | +16.2 | +10.9 |
| Grok | +21.4 | −11.8 | +35.6 | +20.4 | +14.6 | +3.9 |
| Gemini | +5.5 | −30.0 | +35.6 | +62.5 | +198.0 | +77.3 |
| S&P 500 | +27.1 | −19.4 | +24.0 | +23.5 | +16.3 | +6.5 |
| ChatGPT | +28.4 | +9.2 | +10.5 | +32.2 | −1.1 | +1.9 |

## The two risks the video names for the winner
1. Costs. About 350 trades a year; $16,325 paid in commissions 2021 to 2026. As tested: spread 0.1 pips, commission $3.50 per lot: +34.7% a year, drawdown 22.7%, Calmar 1.53. With double commission ($7.00): +24.0%, 29.7%, 0.81. Slippage: not included.
2. "The reason behind the edge can change": if banks and companies change their habits, the effect goes.

## What stands out (lead's reading, not the video's words)
- The method is the one this project already uses: build on old years, judge once on years never shown, score return against drawdown.
- The strategy with the most return (Gemini) did not win; its drawdown grew from 34% to 55.9% on unseen years. The simplest one (Grok, three averages) improved on unseen years.
- The winner is not a chart pattern. It is a time-of-day and day-of-month effect with a stated economic reason, a small gain per trade, and a result that falls by about half when the commission doubles.
- One video, one run per model, the author's own backtests. Nothing here is evidence for this project until it is run here as a logged variant.
