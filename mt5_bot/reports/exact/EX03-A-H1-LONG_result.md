# Result of list EX03-A-H1-LONG: each indicator alone, hourly candles

Every number on this page is read from the stored tables of run P3-0214. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, hourly candles) | **2870** |
| Technical errors | 0 |
| Trades simulated | 10074263 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.001 (bell-shape estimate 0.005) |
| Enough trades in all three periods | 2326 |
| of those: profit after costs in all three periods | 112 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 60 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 2631 | 612 | 8 | 2.57 |
| 2 | 2444 | 571 | 9 | 2.37 |
| 3 | 2396 | 516 | 9 | 2.78 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| Hull Suite (HMA / THMA / EHMA band) (`up`) | signal | standard | XAUUSD | 771 / 1094 / 784 | +0.075 / +0.071 / +0.116 | 1.16 / 1.12 / 1.76 |
| CM Ultimate MA MTF V2 (`ma_dir`) | direction | standard | XAUUSD | 1215 / 1700 / 1278 | +0.044 / +0.044 / +0.060 | 1.02 / 1.01 / 1.23 |
| Chandelier Exit (`buy`) | signal | own levels | HK50 | 484 / 743 / 472 | +0.207 / +0.567 / +0.137 | 1.72 / 0.99 / 1.20 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) (`pat_tb`) | signal | standard | BTCUSD | 84 / 125 / 114 | +15.765 / +1.026 / +0.802 | 0.93 / 0.98 / 0.94 |
| Hull Suite (HMA / THMA / EHMA band) (`up`) | signal | standard | GER40 | 92 / 759 / 579 | +0.190 / +0.081 / +0.077 | 0.97 / 1.18 / 0.88 |
| Optimized Trend Tracker (OTT) (`ott_up`) | signal | standard | XAUUSD | 165 / 285 / 235 | +0.224 / +0.348 / +0.393 | 0.87 / 1.54 / 1.27 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | signal | standard | XAUUSD | 1834 / 2540 / 2093 | +0.025 / +0.022 / +0.028 | 0.93 / 0.87 / 0.91 |
| Pro Scalper AI (composite oscillator with latched signal states) (`early_buy_start`) | signal | standard | HK50 | 314 / 498 / 284 | +0.204 / +0.193 / +0.156 | 1.18 / 1.47 / 0.85 |
| AI Neural Trend Predictor (Hull + ATR trailing line) (`ai_suggestion`) | direction | standard | US30 | 823 / 1218 / 980 | +0.085 / +0.044 / +0.051 | 1.31 / 0.94 / 0.83 |
| Supertrend (ATR bands, trend flips on the previous band) (`buy`) | signal | standard | HK50 | 406 / 562 / 362 | +0.113 / +0.080 / +0.178 | 1.02 / 0.80 / 1.41 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 82 | 82 | 4 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 82 | 78 | 6 | 0 |
| AlphaTrend | 205 | 203 | 8 | 0 |
| Chandelier Exit | 82 | 82 | 2 | 0 |
| CM Sling Shot System | 123 | 118 | 4 | 0 |
| CM Ultimate MA MTF V2 | 123 | 123 | 10 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 41 | 41 | 3 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 328 | 302 | 7 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 246 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 41 | 40 | 1 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 123 | 123 | 7 | 0 |
| Optimized Trend Tracker (OTT) | 246 | 224 | 17 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 410 | 231 | 10 | 0 |
| Pivot Point SuperTrend | 41 | 39 | 2 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 205 | 200 | 11 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 123 | 76 | 7 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 41 | 40 | 2 | 0 |
| TMA Overlay | 123 | 121 | 4 | 0 |
| UT Bot Alerts (ATR trailing stop) | 82 | 82 | 3 | 0 |
| Zero-Lag MA Trend Levels | 123 | 121 | 4 | 0 |

An indicator with 0 in the third column gave fewer than 60 trades in at least one period on hourly candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | -0.071 | -0.103 |
| 2 | -0.070 | -0.114 |
| 3 | -0.074 | -0.146 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|
| XAUUSD | +0.02 / +0.11 / +0.25 | -0.03 / -0.05 / -0.16 |
| NAS100 | +0.11 / +0.12 / +0.15 | -0.15 / -0.09 / -0.07 |
| US30 | +0.19 / +0.03 / +0.08 | -0.13 / -0.05 / -0.07 |

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0227)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 6202924 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 6202924 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 8610 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The run was stopped by a restart of the cloud machine after 26 of its 41 chart groups and continued with the same run ID (the designed continuation: list, data, settings and code unchanged, checked by their hashes; the 26 finished groups were kept, the other 15 run once). Every unit ran once.
- The audit (run P3-0227) found nothing out of order: 6,202,924 trades of period 1 checked against the candles, 0 not as expected (the other 1,425 trades of period 1 end on candles of period 2, which the audit may not read); the second, separate simulation gave the same 6,202,924 trades in every field; trade counts and pass flags recomputed for all 8,610 setup-periods, 0 differ (7 strength scores differ after the fourth decimal, all of them scores of 10 or more in size).
- Against random entries (run P3-0230, stored tables only): of the setups with enough trades, 53.6% / 55.6% / 47.7% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random entries; 3.3% / 1.4% / 1.3% scored two spreads above it and 8.1% / 3.2% / 4.8% two spreads below. Periods passed by a setup: 8 / 9 / 9; expected for random entries (counted): 9.4 / 9.5 / 11.6. The setups are not told apart from random entries.
- Buys and sells both lose in every period after costs (section 4); the median trade loses 0.52 to 0.68 R. Results of 20 R and more in size: 4,596 of 10,074,263 trades; without them buys -0.086 / -0.087 / -0.091 and sells -0.115 / -0.131 / -0.156 R per trade. The largest single result, +1,640 R, is a BTCUSD trade of period 1 held across a hole in the history.
- Stopped on the first candle after the entry: 12.3% / 13.8% / 14.4% of the trades stopped by the standard stop, 28% to 31% with the indicators' own levels (tighter stops). Random entries with the same stop on the period-1 candles (run P3-0228): 9.3% of their stopped trades (4.4% of all their trades), against 12.3% (4.8%) for these setups in period 1.
- NAS100, US30 and XAUUSD: the buys of all setups together earned in all three periods; these instruments rose. A description, not a tested setup.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0214_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0214/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX03-A-H1-LONG.md`

run P3-0214 | data 8c1cdac9326c644a | 1999-01-04 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-07 | copy not compared with the chart platform
