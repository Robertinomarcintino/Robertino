# Result of list EX04-A-H4-RECENT: each indicator alone, 4-hour candles

Every number on this page is read from the stored tables of run P3-0212. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one indicator entry on ONE instrument, 4-hour candles) | **700** |
| Technical errors | 0 |
| Trades simulated | 250236 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.000 (bell-shape estimate 0.001) |
| Enough trades in all three periods | 198 |
| of those: profit after costs in all three periods | 22 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 60 trades, strength score at least 2. Periods: 1 = up to 2021, 2 = Jan to Nov 2022 (eleven months), 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 360 | 176 | 5 | 2.29 |
| 2 | 198 | 71 | 3 | 2.31 |
| 3 | 393 | 222 | 2 | 2.53 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| AlphaTrend (`buy_cross`) | signal | standard | ETHUSD | 190 / 66 / 210 | +0.580 / +0.303 / +0.249 | 2.00 / 1.02 / 1.08 |
| AlphaTrend (`alert_candle_over`) | zone | standard | ETHUSD | 356 / 117 / 368 | +0.191 / +0.181 / +0.160 | 1.22 / 0.93 / 1.28 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | signal | standard | ETHUSD | 514 / 197 / 704 | +0.079 / +0.204 / +0.086 | 0.76 / 1.88 / 1.35 |
| TMA Overlay (`strike_bull`) | signal | standard | ETHUSD | 230 / 91 / 262 | +0.116 / +0.277 / +0.173 | 0.72 / 1.32 / 1.38 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) (`st_long_mark`) | signal | standard | NatGas | 184 / 62 / 230 | +0.179 / +0.492 / +0.071 | 1.27 / 1.67 / 0.66 |
| CM Ultimate MA MTF V2 (`price_cross_up_2`) | signal | standard | ETHUSD | 316 / 109 / 446 | +0.310 / +0.369 / +0.078 | 1.89 / 1.76 / 0.63 |
| Hull Suite (HMA / THMA / EHMA band) (`up`) | signal | standard | ETHUSD | 272 / 93 / 310 | +0.087 / +0.285 / +0.125 | 0.57 / 1.16 / 1.02 |
| Optimized Trend Tracker (OTT) (`dir`) | direction | standard | ETHUSD | 306 / 98 / 251 | +0.204 / +0.119 / +0.320 | 1.36 / 0.56 / 1.59 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_cross`) | signal | standard | ETHUSD | 295 / 105 / 324 | +0.111 / +0.112 / +0.114 | 0.77 / 0.54 / 0.99 |
| Zero-Lag MA Trend Levels (`signal_up`) | signal | standard | ETHUSD | 228 / 89 / 293 | +0.118 / +0.133 / +0.094 | 0.68 / 0.61 / 0.52 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 20 | 14 | 2 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 20 | 5 | 1 | 0 |
| AlphaTrend | 50 | 18 | 2 | 0 |
| Chandelier Exit | 20 | 5 | 0 | 0 |
| CM Sling Shot System | 30 | 0 | 0 | 0 |
| CM Ultimate MA MTF V2 | 30 | 24 | 5 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 10 | 7 | 2 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 80 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 60 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 10 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 30 | 26 | 3 | 0 |
| Optimized Trend Tracker (OTT) | 60 | 38 | 3 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 100 | 0 | 0 | 0 |
| Pivot Point SuperTrend | 10 | 0 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 50 | 11 | 0 | 0 |
| Support and Resistance Logistic Regression (pivot levels scored by a logistic model) | 30 | 0 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 10 | 0 | 0 | 0 |
| TMA Overlay | 30 | 16 | 1 | 0 |
| UT Bot Alerts (ATR trailing stop) | 20 | 20 | 2 | 0 |
| Zero-Lag MA Trend Levels | 30 | 14 | 1 | 0 |

An indicator with 0 in the third column gave fewer than 60 trades in at least one period on 4-hour candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | +0.138 | -0.087 |
| 2 | -0.016 | -0.060 |
| 3 | +0.175 | -0.134 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|
| XAUJPY | +0.12 / +0.19 / +0.64 | -0.15 / -0.27 / -0.35 |
| NatGas | +0.06 / +0.39 / +0.03 | -0.10 / -0.05 / -0.01 |

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0215)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 99173 | 1 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 99173 | 1 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 1 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 2100 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The one trade "not as expected" in the audit is the same trade in all three rows: a sell on LTCUSD (UT Bot with its own trailing line) entered on 2021-12-31 20:00 and stopped in the first candle after period 1 (2022-01-01 00:00). The audit may read the candles of period 1 only, so it could not see that candle. No other stored trade differs.
- Against random entries (run P3-0216, stored tables only): of the setups with enough trades, 68.9% / 51.5% / 68.7% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random entries; 4.7% / 0.5% / 0.8% scored two spreads above it and 1.9% / 2.5% / 1.3% two spreads below. Periods passed by a setup: 5 / 3 / 2; expected for random entries (counted): 2.6 / 2.1 / 4.4. In periods 1 and 3 the setups of this list did somewhat better than random entries; in the eleven months of period 2 they did not. No setup passed, and this is not a candidate.
- Sides (average result per trade after costs, periods 1 / 2 / 3): buys +0.138 / -0.016 / +0.175 R, sells -0.087 / -0.060 / -0.134 R. Half of all trades lose about half a risk unit or more (median -0.51 to -0.63 R).
- Very large single results (20 R and more in size): 278 of 250,236 trades, 261 of them buys. Without them: buys +0.065 / -0.030 / +0.074, sells -0.093 / -0.066 / -0.134. The largest is one ETHUSD buy entered on 2020-07-22 and closed by the opposite mark on 2021-09-20 (+667 R). These trades are counted as the frozen rules say.
- Setups with profit in all three periods (22) sit on ETHUSD (15), NatGas (5) and BCHUSD (2). Period 2 is short (eleven months): 198 of 700 setups reach the 60 trades the rule asks for in it.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0212_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0212/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/EX04-A-H4-RECENT.md`

run P3-0212 | data 8c1cdac9326c644a | 2017-08-28 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-07 | copy not compared with the chart platform
