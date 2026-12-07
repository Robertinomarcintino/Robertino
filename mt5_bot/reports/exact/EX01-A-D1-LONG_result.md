# Result of the first list: each indicator alone, daily candles (EX01-A-D1-LONG)

Every number on this page is read from the stored tables of run P3-0201. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, daily candles) | **3816** |
| Technical errors | 0 |
| Trades simulated | 774194 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.005 (by counting 0.0005) |
| Enough trades in all three periods | 1150 |
| of those: profit after costs in all three periods | 74 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 30 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 2471 | 955 | 16 | 2.84 |
| 2 | 1500 | 651 | 5 | 2.25 |
| 3 | 1199 | 331 | 0 | 1.85 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| TMA Overlay (`engulf_bull`) | signal | standard | XAUUSD | 366 / 67 / 51 | +0.108 / +0.255 / +0.296 | 1.27 / 1.25 / 1.04 |
| Optimized Trend Tracker (OTT) (`price_buy`) | signal | standard | XAUUSD | 746 / 135 / 116 | +0.044 / +0.135 / +0.129 | 0.94 / 1.26 / 1.04 |
| CM Ultimate MA MTF V2 (`price_cross_up_2`) | signal | standard | XAUUSD | 341 / 61 / 38 | +0.098 / +0.259 / +0.433 | 0.95 / 0.93 / 0.93 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | signal | standard | XAUUSD | 572 / 121 / 96 | +0.065 / +0.106 / +0.195 | 1.10 / 0.87 / 1.47 |
| Zero-Lag MA Trend Levels (`zlma_dir`) | direction | standard | XAUEUR | 129 / 111 / 86 | +0.100 / +0.141 / +0.181 | 0.87 / 0.76 / 0.72 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | signal | standard | XAUEUR | 162 / 115 / 96 | +0.075 / +0.082 / +0.132 | 0.72 / 0.82 / 0.91 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_cross`) | signal | standard | XAUUSD | 272 / 50 / 40 | +0.079 / +0.215 / +0.345 | 0.71 / 0.70 / 0.82 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | signal | own levels | HK50 | 381 / 135 / 99 | +0.065 / +0.131 / +0.106 | 0.83 / 0.91 / 0.70 |
| Optimized Trend Tracker (OTT) (`ott_color`) | direction | standard | AUDNZD | 473 / 64 / 51 | +0.089 / +0.101 / +0.093 | 1.40 / 0.65 / 0.66 |
| Optimized Trend Tracker (OTT) (`price_buy`) | signal | standard | XAUEUR | 188 / 133 / 122 | +0.076 / +0.097 / +0.117 | 0.92 / 1.03 / 0.63 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 106 | 91 | 2 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 106 | 19 | 0 | 0 |
| AlphaTrend | 265 | 111 | 6 | 0 |
| Chandelier Exit | 106 | 12 | 0 | 0 |
| CM Sling Shot System | 159 | 1 | 0 | 0 |
| CM Ultimate MA MTF V2 | 159 | 159 | 15 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 53 | 47 | 5 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 424 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 318 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 53 | 0 | 0 | 0 |
| Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) | 106 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 159 | 156 | 6 | 0 |
| Optimized Trend Tracker (OTT) | 318 | 226 | 15 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 530 | 0 | 0 | 0 |
| Pivot Point SuperTrend | 53 | 0 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 265 | 58 | 7 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 159 | 0 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 53 | 0 | 0 | 0 |
| TMA Overlay | 159 | 77 | 5 | 0 |
| UT Bot Alerts (ATR trailing stop) | 106 | 106 | 7 | 0 |
| Zero-Lag MA Trend Levels | 159 | 87 | 6 | 0 |

An indicator with 0 in the third column gave fewer than 30 trades in at least one period on daily candles; it cannot pass on daily candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | +0.009 | -0.060 |
| 2 | +0.059 | -0.092 |
| 3 | +0.055 | -0.267 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|
| XAUAUD | +0.06 / +0.45 / +1.34 | -0.13 / -0.33 / -0.53 |
| XAUUSD | +0.36 / +0.43 / +1.04 | -0.16 / -0.28 / -0.53 |
| XAUEUR | +0.03 / +0.35 / +0.68 | -0.04 / -0.35 / -0.53 |
| NAS100 | +0.41 / +0.35 / +0.64 | -0.42 / -0.16 / -0.42 |
| GER40 | +0.04 / +0.02 / +0.55 | -0.21 / -0.15 / -0.44 |
| BTCAUD | +0.15 / +1.51 / +0.49 | -0.99 / -0.04 / -0.38 |
| US500 | +0.23 / +0.23 / +0.45 | -0.40 / -0.20 / -0.41 |
| JPN225 | +0.13 / +0.09 / +0.42 | -0.16 / -0.26 / -0.31 |
| CHFJPY | +0.06 / +0.32 / +0.29 | -0.10 / -0.48 / -0.35 |
| XAGUSD | +0.14 / +0.27 / +0.23 | -0.03 / -0.16 / -0.43 |
| US30 | +0.33 / +0.13 / +0.22 | -0.35 / -0.14 / -0.34 |
| USDJPY | +0.12 / +0.53 / +0.20 | +0.09 / -0.22 / +0.08 |
| Copper | +0.06 / +0.15 / +0.13 | -0.15 / -0.14 / -0.26 |
| GBPJPY | +0.13 / +0.10 / +0.11 | +0.01 / -0.16 / -0.26 |

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0204)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 536266 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 536266 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 11448 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 6. Files

- Trades of the 25 setups closest to passing: `research/p3_exact_audit/tables/P3-0201_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0201/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX01-A-D1-LONG.md`

run P3-0201 | data 8c1cdac9326c644a | 1987-01-01 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-07 | copy not compared with the chart platform
