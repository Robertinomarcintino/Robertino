# Result of list EX02-A-H4-LONG: each indicator alone, 4-hour candles

Every number on this page is read from the stored tables of run P3-0208. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, 4-hour candles) | **3010** |
| Technical errors | 0 |
| Trades simulated | 2800317 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.001 (bell-shape estimate 0.004) |
| Enough trades in all three periods | 1711 |
| of those: profit after costs in all three periods | 107 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 60 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 2224 | 887 | 7 | 2.39 |
| 2 | 1947 | 726 | 11 | 2.23 |
| 3 | 1820 | 442 | 6 | 2.61 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`) | direction | standard | USDJPY | 6041 / 1177 / 900 | +0.023 / +0.044 / +0.047 | 1.85 / 1.41 / 1.42 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_change`) | signal | standard | HK50 | 378 / 564 / 353 | +0.116 / +0.119 / +0.134 | 1.19 / 1.77 / 1.31 |
| Nadaraya-Watson Rational Quadratic Kernel (`rate_state`) | direction | standard | HK50 | 379 / 564 / 353 | +0.113 / +0.119 / +0.134 | 1.16 / 1.77 / 1.31 |
| Optimized Trend Tracker (OTT) (`dir`) | direction | standard | XAUUSD | 60 / 109 / 80 | +0.504 / +0.444 / +0.875 | 1.16 / 1.37 / 1.63 |
| AlphaTrend (`buy_cross`) | signal | standard | HK50 | 146 / 204 / 152 | +0.273 / +0.253 / +0.211 | 1.20 / 1.39 / 0.95 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_cross`) | signal | standard | XAUUSD | 214 / 304 / 225 | +0.169 / +0.119 / +0.133 | 1.28 / 0.93 / 0.94 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | signal | standard | XAUUSD | 425 / 658 / 450 | +0.081 / +0.057 / +0.074 | 1.23 / 1.03 / 0.89 |
| Nadaraya-Watson Rational Quadratic Kernel (`rate_state`) | direction | standard | BTCUSD | 275 / 708 / 707 | +2.773 / +0.135 / +0.098 | 0.86 / 1.68 / 1.15 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_change`) | signal | standard | BTCUSD | 275 / 708 / 707 | +2.773 / +0.135 / +0.098 | 0.86 / 1.68 / 1.15 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | signal | standard | BTCUSD | 265 / 659 / 686 | +2.696 / +0.115 / +0.087 | 0.83 / 1.60 / 1.03 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 86 | 84 | 5 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 86 | 62 | 2 | 0 |
| AlphaTrend | 215 | 210 | 12 | 0 |
| Chandelier Exit | 86 | 82 | 5 | 0 |
| CM Sling Shot System | 129 | 85 | 2 | 0 |
| CM Ultimate MA MTF V2 | 129 | 129 | 8 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 43 | 42 | 2 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 344 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 258 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 43 | 41 | 6 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 129 | 128 | 11 | 0 |
| Optimized Trend Tracker (OTT) | 258 | 217 | 17 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 430 | 59 | 0 | 0 |
| Pivot Point SuperTrend | 43 | 38 | 4 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 215 | 180 | 8 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 129 | 0 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 43 | 41 | 7 | 0 |
| TMA Overlay | 129 | 117 | 4 | 0 |
| UT Bot Alerts (ATR trailing stop) | 86 | 86 | 5 | 0 |
| Zero-Lag MA Trend Levels | 129 | 110 | 9 | 0 |

An indicator with 0 in the third column gave fewer than 60 trades in at least one period on 4-hour candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | -0.013 | -0.030 |
| 2 | -0.003 | -0.055 |
| 3 | +0.005 | -0.144 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|
| XAUUSD | +0.05 / +0.19 / +0.56 | +0.03 / -0.10 / -0.22 |
| XAUAUD | +0.01 / +0.15 / +0.49 | -0.09 / -0.20 / -0.35 |
| BTCUSD | +0.87 / +0.55 / +0.39 | -0.23 / -0.02 / -0.10 |
| NAS100 | +0.25 / +0.16 / +0.23 | -0.21 / -0.14 / -0.20 |
| JPN225 | +0.15 / +0.04 / +0.19 | -0.13 / -0.14 / -0.09 |
| US30 | +0.37 / +0.08 / +0.16 | -0.19 / -0.12 / -0.09 |
| CHFJPY | +0.01 / +0.12 / +0.12 | -0.09 / -0.26 / -0.26 |
| USDJPY | +0.02 / +0.23 / +0.11 | +0.00 / -0.11 / -0.14 |
| GBPJPY | +0.05 / +0.14 / +0.07 | +0.04 / +0.02 / -0.25 |
| EURJPY | +0.05 / +0.09 / +0.07 | -0.01 / -0.06 / -0.23 |
| US2000 | +0.04 / +0.04 / +0.01 | -0.18 / -0.04 / -0.11 |

Instruments where the SELL trades earned in all three periods: USDCHF.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0209)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 1704486 | 1 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 1704486 | 1 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 1 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 9030 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The one trade "not as expected" in the audit is the same trade in all three rows: a buy on AUS200 (UT Bot with its own trailing line) entered on 2018-12-28 and stopped in the first candle of period 2's candles (2018-12-31 04:00). The audit may read the candles of period 1 only, so it could not see that candle. No other stored trade differs.
- Against random entries (run P3-0211, stored tables only): of the setups with enough trades, 57.7% / 55.7% / 39.5% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random entries; 2.2% / 0.7% / 0.2% scored two spreads above it and 2.6% / 1.9% / 4.8% two spreads below. Periods passed by a setup: 7 / 11 / 6; expected for random entries (counted): 14.3 / 13.3 / 12.1. The setups are not told apart from random entries with the same number of buys and sells, the same stop sizes and holding times.
- Half of all trades lose about half a risk unit or more (median result per trade -0.49 to -0.60 R in every period and side); the averages near zero come from the smaller number of long winning trades.
- Very large single results (20 R and more in size): 1,354 of 2,800,317 trades. Without them the averages of section 4 are: buys -0.028 / -0.027 / -0.018, sells -0.045 / -0.079 / -0.148. The largest: BTCUSD buys entered on 2016-10-05 and held across a hole of eleven months in the 4-hour history (to September 2017), up to +887 R in one trade, in five setups; this is why BTCUSD shows averages near +2.7 R in period 1 with a low strength score. EURCHF around the Swiss franc move of January 2015: single results from -464 R to +239 R. These trades are counted as the frozen rules say; the strength score, not the average, decides a pass.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0208_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0208/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX02-A-H4-LONG.md`

run P3-0208 | data 8c1cdac9326c644a | 1999-01-04 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-07 | copy not compared with the chart platform
