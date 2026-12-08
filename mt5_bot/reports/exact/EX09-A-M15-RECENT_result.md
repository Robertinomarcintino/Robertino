# Result of list EX09-A-M15-RECENT: each indicator alone, 15-minute candles

Every number on this page is read from the stored tables of run P3-0232. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, 15-minute candles) | **198** |
| Technical errors | 0 |
| Trades simulated | 1027204 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.000 (bell-shape estimate 0.000) |
| Enough trades in all three periods | 164 |
| of those: profit after costs in all three periods | 1 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 60 trades, strength score at least 2. Periods: 1 = up to 2021, 2 = Jan to Nov 2022 (eleven months), 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 182 | 8 | 0 | 1.29 |
| 2 | 164 | 19 | 1 | 2.46 |
| 3 | 193 | 22 | 0 | 1.38 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| ICT Turtle Soup (range break and market-structure-shift entry tracker) (`plan_side`) | direction | standard | XAUGBP | 263 / 139 / 546 | +0.010 / +0.100 / +0.007 | 0.06 / 0.57 / 0.07 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) (`buy`) | signal | own levels | XAUGBP | 262 / 131 / 535 | -0.082 / -0.026 / -0.016 | -1.37 / -0.26 / -0.38 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) (`pat_db`) | signal | standard | XAUCHF | 363 / 210 / 615 | -0.153 / -0.275 / -0.042 | -0.93 / -1.43 / -0.27 |
| CM Sling Shot System (`trend`) | direction | standard | SpotBrent | 1168 / 243 / 839 | -0.138 / -0.019 / +0.004 | -1.57 / -0.10 / 0.04 |
| TMA Overlay (`trend_fill`) | direction | standard | SpotBrent | 1794 / 413 / 1307 | -0.096 / -0.104 / -0.147 | -1.10 / -0.94 / -1.62 |
| CM Sling Shot System (`entry_up`) | signal | standard | SpotBrent | 1462 / 265 / 1035 | -0.022 / +0.121 / -0.171 | -0.19 / 0.76 / -1.65 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) (`res_break`) | zone | standard | XAUGBP | 157 / 88 / 217 | -0.337 / -0.153 / +0.212 | -1.66 / -0.37 / 0.49 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) (`any`) | zone | standard | XAUGBP | 295 / 141 / 371 | -0.267 / -0.041 / +0.034 | -1.73 / -0.13 / 0.16 |
| Pro Scalper AI (composite oscillator with latched signal states) (`strong_buy_start`) | signal | standard | SpotBrent | 1375 / 253 / 1027 | -0.099 / +0.127 / -0.167 | -1.39 / 0.71 / -1.74 |
| Optimized Trend Tracker (OTT) (`ott_up`) | signal | standard | XAUGBP | 262 / 156 / 409 | -0.178 / -0.384 / +0.443 | -1.00 / -1.87 / 1.38 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 6 | 6 | 0 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 6 | 6 | 0 | 0 |
| AlphaTrend | 15 | 15 | 0 | 0 |
| Chandelier Exit | 6 | 6 | 0 | 0 |
| CM Sling Shot System | 9 | 9 | 0 | 0 |
| CM Ultimate MA MTF V2 | 9 | 9 | 0 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 3 | 3 | 0 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 12 | 12 | 1 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 18 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 3 | 3 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 9 | 9 | 0 | 0 |
| Optimized Trend Tracker (OTT) | 18 | 17 | 0 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 30 | 18 | 0 | 0 |
| Pivot Point SuperTrend | 3 | 3 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 15 | 15 | 0 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 9 | 6 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 3 | 3 | 0 | 0 |
| TMA Overlay | 9 | 9 | 0 | 0 |
| UT Bot Alerts (ATR trailing stop) | 6 | 6 | 0 | 0 |
| Zero-Lag MA Trend Levels | 9 | 9 | 0 | 0 |

An indicator with 0 in the third column gave fewer than 60 trades in at least one period on 15-minute candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | -0.196 | -0.222 |
| 2 | -0.181 | -0.235 |
| 3 | -0.118 | -0.245 |

Instruments where the BUY trades of all setups together earned in all three periods: none.

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0235)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 398198 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 398198 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 594 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- `runs/P3-0232/summary.txt` was written by the merged code before its summary lines were corrected: its luck lines describe the random comparison of the new exit frames and it calls the registry rows "compact". All 198 units used the earlier random comparison and the registry rows are full rows (run log I-065); the numbers are not affected.
- The audit (run P3-0235) found nothing out of order: 398,198 trades of period 1 checked against the candles, 0 not as expected (the other 107 trades of period 1 end on candles of period 2, which the audit may not read); the second, separate simulation gave the same 398,198 trades in every field; trade counts and pass flags recomputed for all 594 setup-periods, 0 differ. 2,850 signals opened no trade because the spread at the close time was above the entry-hour limit.
- Against random entries (run P3-0236, stored tables only): of the setups with enough trades, 54.9% / 50.0% / 58.5% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random entries; 3.8% / 1.2% / 6.7% scored two spreads above it and 5.5% / 7.9% / 5.2% two spreads below. Periods passed by a setup: 0 / 1 / 0; expected for random entries (counted): 0.22 / 0.35 / 0.31. The setups are not told apart from random entries.
- On 15-minute candles the costs decide: buys and sells lose in every period (-0.12 to -0.25 R per trade), the median trade loses 0.73 to 0.88 R, and a fifth of the trades stopped by the standard stop are stopped on the first candle after the entry (19.5% / 19.0% / 20.5%; about 40% with the indicators' own, tighter levels). Results of 20 R and more in size: 680 of 1,027,204 trades; without them buys -0.207 / -0.196 / -0.147 and sells -0.246 / -0.238 / -0.256 R per trade.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0232_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0232/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX09-A-M15-RECENT.md`

run P3-0232 | data 8c1cdac9326c644a | 2017-08-28 .. 2025-11-28 (exact) | cost model cm-mt5-0.1 | 2026-12-08 | copy not compared with the chart platform
