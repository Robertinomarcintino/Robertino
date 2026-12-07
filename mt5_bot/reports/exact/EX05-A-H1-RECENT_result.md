# Result of list EX05-A-H1-RECENT: each indicator alone, hourly candles

Every number on this page is read from the stored tables of run P3-0213. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, hourly candles) | **210** |
| Technical errors | 0 |
| Trades simulated | 259284 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.000 (bell-shape estimate 0.000) |
| Enough trades in all three periods | 130 |
| of those: profit after costs in all three periods | 1 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 60 trades, strength score at least 2. Periods: 1 = up to 2021, 2 = Jan to Nov 2022 (eleven months), 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 163 | 32 | 1 | 2.16 |
| 2 | 130 | 29 | 0 | 1.44 |
| 3 | 177 | 61 | 4 | 2.15 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) (`bull_signal`) | signal | own levels | XAUCHF | 126 / 78 / 206 | +0.048 / +0.036 / +0.026 | 0.67 / 0.50 / 0.54 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) (`major_long`) | signal | standard | XAUGBP | 133 / 110 / 305 | +0.186 / -0.021 / +0.102 | 0.80 / -0.10 / 0.59 |
| CM Sling Shot System (`pullback_up`) | signal | standard | SpotBrent | 605 / 109 / 414 | +0.008 / -0.046 / -0.038 | 0.07 / -0.28 / -0.29 |
| Pro Scalper AI (composite oscillator with latched signal states) (`signal_side`) | direction | standard | SpotBrent | 749 / 160 / 556 | +0.011 / -0.044 / +0.049 | 0.15 / -0.35 / 0.59 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) (`bull_signal`) | signal | standard | XAUCHF | 124 / 67 / 188 | -0.072 / -0.098 / +0.882 | -0.29 / -0.38 / 2.13 |
| Supertrend (ATR bands, trend flips on the previous band) (`buy`) | signal | standard | SpotBrent | 637 / 135 / 495 | -0.026 / +0.125 / -0.044 | -0.33 / 0.82 / -0.51 |
| CM Ultimate MA MTF V2 (`ma_dir`) | direction | standard | SpotBrent | 1691 / 327 / 1121 | +0.005 / +0.016 / -0.029 | 0.13 / 0.22 / -0.52 |
| Pro Scalper AI (composite oscillator with latched signal states) (`early_buy_start`) | signal | standard | SpotBrent | 538 / 116 / 413 | +0.134 / -0.103 / -0.011 | 1.03 / -0.52 / -0.09 |
| AlphaTrend (`alert_candle_over`) | zone | standard | SpotBrent | 1405 / 289 / 990 | -0.023 / -0.008 / -0.031 | -0.49 / -0.10 / -0.53 |
| Optimized Trend Tracker (OTT) (`fill_state`) | direction | standard | SpotBrent | 903 / 245 / 575 | -0.036 / -0.032 / -0.028 | -0.53 / -0.34 / -0.32 |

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
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 24 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 18 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 3 | 3 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 9 | 9 | 0 | 0 |
| Optimized Trend Tracker (OTT) | 18 | 16 | 0 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 30 | 5 | 1 | 0 |
| Pivot Point SuperTrend | 3 | 3 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 15 | 13 | 0 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 9 | 0 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 3 | 3 | 0 | 0 |
| TMA Overlay | 9 | 9 | 0 | 0 |
| UT Bot Alerts (ATR trailing stop) | 6 | 6 | 0 | 0 |
| Zero-Lag MA Trend Levels | 9 | 9 | 0 | 0 |

An indicator with 0 in the third column gave fewer than 60 trades in at least one period on hourly candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | -0.053 | -0.099 |
| 2 | -0.043 | -0.140 |
| 3 | +0.085 | -0.156 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0217)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 100894 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 100894 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 630 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The audit found no stored trade that differs (100,894 trades of period 1 checked twice).
- Against random entries (run P3-0218, stored tables only): of the setups with enough trades, 50.3% / 55.4% / 62.7% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random entries. Periods passed by a setup: 1 / 0 / 4; expected for random entries (counted): 0.5 / 0.4 / 0.9. No setup passed.
- Sides (average result per trade after costs, periods 1 / 2 / 3): buys -0.053 / -0.043 / +0.085 R, sells -0.099 / -0.140 / -0.156 R. Half of all trades lose more than half a risk unit (median -0.57 to -0.70 R).
- Very large single results (20 R and more in size): 146 of 259,284 trades, 100 of them in period 3 on the two gold instruments. Without them: buys -0.061 / -0.057 / +0.034, sells -0.111 / -0.140 / -0.158.
- This list has three instruments only (SpotBrent, XAUCHF, XAUGBP). The other recent-history instruments are not listed on 1-hour candles because their trading cost is too large for this candle size by the plan's cost test (decided before any run), or, for ETCUSD, because there is no first-period history.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0213_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0213/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX05-A-H1-RECENT.md`

run P3-0213 | data 8c1cdac9326c644a | 2017-08-28 .. 2025-11-28 (exact) | cost model cm-mt5-0.1 | 2026-12-07 | copy not compared with the chart platform
