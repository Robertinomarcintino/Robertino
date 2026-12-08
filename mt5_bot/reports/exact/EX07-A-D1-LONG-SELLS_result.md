# Result of list EX07-A-D1-LONG-SELLS: each indicator alone, sells only, daily candles

Every number on this page is read from the stored tables of run P3-0220. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, daily candles) | **3710** |
| Technical errors | 0 |
| Trades simulated | 385798 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.000 (bell-shape estimate 0.000) |
| Enough trades in all three periods | 529 |
| of those: profit after costs in all three periods | 7 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 30 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 1919 | 623 | 0 | 1.67 |
| 2 | 705 | 230 | 0 | 1.28 |
| 3 | 538 | 72 | 0 | 1.50 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`) | direction | standard | GBPCHF | 642 / 102 / 83 | +0.013 / +0.095 / +0.065 | 0.37 / 0.69 / 0.59 |
| Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`) | direction | standard | USDCHF | 896 / 96 / 88 | +0.051 / +0.055 / +0.045 | 1.37 / 0.53 / 0.36 |
| Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`) | direction | standard | EURCHF | 727 / 109 / 84 | +0.094 / +0.058 / +0.035 | 0.85 / 0.91 / 0.35 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | signal | standard | USDCHF | 467 / 59 / 32 | +0.021 / +0.050 / +0.311 | 0.31 / 0.33 / 1.09 |
| Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`) | direction | standard | NZDCHF | 309 / 108 / 82 | +0.016 / +0.059 / +0.113 | 0.24 / 0.48 / 1.03 |
| CM Ultimate MA MTF V2 (`ma_dir`) | direction | standard | AUDCHF | 239 / 38 / 32 | +0.014 / +0.068 / +0.172 | 0.14 / 0.23 / 0.71 |
| Zero-Lag MA Trend Levels (`zlma_dir`) | direction | standard | GBPCHF | 353 / 58 / 47 | +0.005 / +0.064 / +0.060 | 0.09 / 0.35 / 0.38 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_change`) | signal | standard | USDCHF | 477 / 65 / 35 | +0.017 / -0.007 / +0.266 | 0.27 / -0.05 / 0.89 |
| Nadaraya-Watson Rational Quadratic Kernel (`rate_state`) | direction | standard | USDCHF | 477 / 65 / 35 | +0.017 / -0.007 / +0.266 | 0.27 / -0.05 / 0.89 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | signal | standard | USDCHF | 516 / 69 / 49 | +0.026 / -0.013 / +0.016 | 0.46 / -0.09 / 0.10 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 106 | 0 | 0 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 106 | 0 | 0 | 0 |
| AlphaTrend | 265 | 25 | 0 | 0 |
| Chandelier Exit | 106 | 0 | 0 | 0 |
| CM Sling Shot System | 159 | 0 | 0 | 0 |
| CM Ultimate MA MTF V2 | 159 | 76 | 2 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 53 | 0 | 0 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 424 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 318 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 53 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 159 | 106 | 0 | 0 |
| Optimized Trend Tracker (OTT) | 318 | 102 | 0 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 530 | 0 | 0 | 0 |
| Pivot Point SuperTrend | 53 | 0 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 265 | 53 | 4 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 159 | 0 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 53 | 0 | 0 | 0 |
| TMA Overlay | 159 | 8 | 0 | 0 |
| UT Bot Alerts (ATR trailing stop) | 106 | 106 | 0 | 0 |
| Zero-Lag MA Trend Levels | 159 | 53 | 1 | 0 |

An indicator with 0 in the third column gave fewer than 30 trades in at least one period on daily candles; it cannot pass on these candles whatever its quality.

## 4. All setups together (this list trades the sells only)

Average result per trade in R after costs.

| Period | Sells |
|---|---|
| 1 | -0.060 |
| 2 | -0.092 |
| 3 | -0.267 |

Instruments where the sells of all setups together earned in all three periods:

| Instrument | Sells, periods 1 / 2 / 3 |
|---|---|
| none | |

This table is a description of what the run shows, not a tested setup. Each setup of this list was judged against random sells on the same instrument (section 1).

## 5. The logic audit (run P3-0225)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 267061 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 267061 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 11130 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The trades of this list are the sell trades of the first daily list (EX01, run P3-0201): all 385,798 trades of periods 1 to 3 were found there, equal in every field (run P3-0224, stored files only). Each setup is compared with random SELLS on the same instrument.
- No setup passed even one period (0 / 0 / 0; expected for random sells, counted: 5.8 / 2.2 / 1.8). Of the setups with enough trades, 49.3% / 57.0% / 28.8% scored above the average of their random sells; in period 3, 12.5% scored two spreads below it.
- The sells of all setups together lost in every period (-0.060 / -0.092 / -0.267 R per trade after costs); no instrument where the sells earned in all three periods.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0220_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0220/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX07-A-D1-LONG-SELLS.md`

run P3-0220 | data 8c1cdac9326c644a | 1987-01-01 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-08 | copy not compared with the chart platform
