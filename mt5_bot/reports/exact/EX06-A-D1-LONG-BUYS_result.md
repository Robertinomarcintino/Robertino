# Result of list EX06-A-D1-LONG-BUYS: each indicator alone, buys only, daily candles

Every number on this page is read from the stored tables of run P3-0219. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, daily candles) | **3816** |
| Technical errors | 0 |
| Trades simulated | 388396 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.112 (bell-shape estimate 0.134) |
| Enough trades in all three periods | 533 |
| of those: profit after costs in all three periods | 119 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 30 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 1957 | 955 | 24 | 2.86 |
| 2 | 728 | 374 | 6 | 2.29 |
| 3 | 540 | 300 | 20 | 2.80 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| Optimized Trend Tracker (OTT) (`ott_color`) | direction | standard | XAUEUR | 68 / 52 / 43 | +0.258 / +0.224 / +0.460 | 2.45 / 1.58 / 1.93 |
| Optimized Trend Tracker (OTT) (`ott_color`) | direction | standard | XAUUSD | 283 / 54 / 45 | +0.134 / +0.220 / +0.391 | 1.88 / 1.54 / 1.97 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | signal | standard | NAS100 | 139 / 47 / 41 | +0.165 / +0.280 / +0.383 | 1.45 / 1.50 / 1.82 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_change`) | signal | standard | NAS100 | 148 / 44 / 41 | +0.158 / +0.433 / +0.359 | 1.45 / 2.08 / 1.72 |
| Optimized Trend Tracker (OTT) (`price_buy`) | signal | standard | XAUUSD | 373 / 67 / 58 | +0.159 / +0.271 / +0.500 | 2.01 / 1.43 / 2.22 |
| Nadaraya-Watson Rational Quadratic Kernel (`rate_state`) | direction | standard | NAS100 | 149 / 44 / 41 | +0.152 / +0.433 / +0.359 | 1.41 / 2.08 / 1.72 |
| Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`) | direction | standard | US500 | 148 / 101 / 77 | +0.108 / +0.111 / +0.219 | 1.33 / 1.39 / 2.05 |
| AlphaTrend (`trend`) | direction | standard | XAUUSD | 198 / 34 / 41 | +0.183 / +0.309 / +0.388 | 1.73 / 1.30 / 1.72 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | signal | standard | XAUUSD | 286 / 60 / 48 | +0.227 / +0.276 / +0.638 | 2.33 / 1.30 / 2.76 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | signal | standard | XAUUSD | 252 / 61 / 38 | +0.269 / +0.263 / +0.781 | 2.43 / 1.19 / 1.82 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 106 | 0 | 0 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 106 | 0 | 0 | 0 |
| AlphaTrend | 265 | 24 | 7 | 0 |
| Chandelier Exit | 106 | 0 | 0 | 0 |
| CM Sling Shot System | 159 | 0 | 0 | 0 |
| CM Ultimate MA MTF V2 | 159 | 81 | 18 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 53 | 0 | 0 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 424 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 318 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 53 | 0 | 0 | 0 |
| Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) | 106 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 159 | 106 | 28 | 0 |
| Optimized Trend Tracker (OTT) | 318 | 104 | 16 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 530 | 0 | 0 | 0 |
| Pivot Point SuperTrend | 53 | 0 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 265 | 53 | 15 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 159 | 0 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 53 | 0 | 0 | 0 |
| TMA Overlay | 159 | 6 | 0 | 0 |
| UT Bot Alerts (ATR trailing stop) | 106 | 106 | 20 | 0 |
| Zero-Lag MA Trend Levels | 159 | 53 | 15 | 0 |

An indicator with 0 in the third column gave fewer than 30 trades in at least one period on daily candles; it cannot pass on these candles whatever its quality.

## 4. All setups together (this list trades the buys only)

Average result per trade in R after costs.

| Period | Buys |
|---|---|
| 1 | +0.009 |
| 2 | +0.059 |
| 3 | +0.055 |

Instruments where the buys of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 |
|---|---|
| XAUAUD | +0.06 / +0.45 / +1.34 |
| XAUUSD | +0.36 / +0.43 / +1.04 |
| XAUEUR | +0.03 / +0.35 / +0.68 |
| NAS100 | +0.41 / +0.35 / +0.64 |
| GER40 | +0.04 / +0.02 / +0.55 |
| BTCAUD | +0.15 / +1.51 / +0.49 |
| US500 | +0.23 / +0.23 / +0.45 |
| JPN225 | +0.13 / +0.09 / +0.42 |
| CHFJPY | +0.06 / +0.32 / +0.29 |
| XAGUSD | +0.14 / +0.27 / +0.23 |
| US30 | +0.33 / +0.13 / +0.22 |
| USDJPY | +0.12 / +0.53 / +0.20 |
| Copper | +0.06 / +0.15 / +0.13 |
| GBPJPY | +0.13 / +0.10 / +0.11 |

This table is a description of what the run shows, not a tested setup. Each setup of this list was judged against random buys on the same instrument (section 1).

## 5. The logic audit (run P3-0222)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 269205 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 269205 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 11448 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The trades of this list are the buy trades of the first daily list (EX01, run P3-0201): all 388,396 trades of periods 1 to 3 were found there, equal in every field (run P3-0221, stored files only). What is new is the judgement: each setup now stands alone with its buys and is compared with random BUYS on the same instrument.
- Against random buys (run P3-0223): of the setups with enough trades, 55.3% / 49.3% / 39.6% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random buys; 0.4% / 0.3% / 0.0% two spreads above it and 3.4% / 3.2% / 6.1% two spreads below. Periods passed: 24 / 6 / 20; expected for random buys (counted): 29.2 / 9.6 / 29.2. The buy signals did not do better than random buys; in period 3 somewhat worse.
- The buys of all setups together earned on instruments that rose (gold, US indices, the yen crosses): random buys earn there too, which is why the comparison is with random buys.
- Very large single results (20 R and more in size): 274 trades; without them the average per trade is -0.011 / +0.022 / +0.049 R. The largest sums: BTCAUD buys in periods 1 and 2 (up to +453 R in one trade) and EURCHF in January 2015 (-994 R in sum, 14 setups).

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0219_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0219/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX06-A-D1-LONG-BUYS.md`

run P3-0219 | data 8c1cdac9326c644a | 1987-01-01 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-08 | copy not compared with the chart platform
