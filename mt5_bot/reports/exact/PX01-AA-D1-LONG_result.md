# Result of list PX01-AA-D1-LONG: pairs of indicators (the entries of one, taken only when a second one agrees), daily candles

Every number on this page is read from the stored tables of run P3-0229. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one entry of one indicator with a filter of another on ONE instrument, daily candles) | **79977** |
| Technical errors | 0 |
| Trades simulated | 7394288 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.064 (bell-shape estimate 0.130) |
| Enough trades in all three periods | 8785 |
| of those: profit after costs in all three periods | 606 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 30 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 40525 | 16289 | 258 | 3.15 |
| 2 | 14855 | 5997 | 48 | 2.55 |
| 3 | 9534 | 3012 | 43 | 2.66 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Entries of | Only when (filter) | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) (`model_long`, direction) | standard | NAS100 | 115 / 34 / 37 | +0.184 / +0.398 / +0.301 | 1.40 / 1.69 / 1.39 |
| Optimized Trend Tracker (OTT) (`price_buy`) | TMA Overlay (`trend_fill`, direction) | standard | XAUUSD | 352 / 67 / 56 | +0.116 / +0.255 / +0.440 | 1.60 / 1.35 / 1.97 |
| CM Ultimate MA MTF V2 (`price_cross_up_1`) | TMA Overlay (`trend_fill`, direction) | standard | NAS100 | 131 / 45 / 40 | +0.157 / +0.282 / +0.261 | 1.31 / 1.50 / 1.33 |
| TMA Overlay (`engulf_bull`) | Pro Scalper AI (composite oscillator with latched signal states) (`trend_hma`, direction) | standard | XAUUSD | 288 / 47 / 45 | +0.185 / +0.463 / +0.406 | 1.80 / 1.68 / 1.28 |
| TMA Overlay (`engulf_bull`) | UT Bot Alerts (ATR trailing stop) (`bar_state`, direction) | standard | XAUUSD | 244 / 46 / 39 | +0.175 / +0.399 / +0.452 | 1.48 / 1.41 / 1.24 |
| TMA Overlay (`engulf_bull`) | UT Bot Alerts (ATR trailing stop) (`pos`, direction) | standard | XAUUSD | 244 / 46 / 39 | +0.175 / +0.399 / +0.452 | 1.48 / 1.41 / 1.24 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) (`model_long`, direction) | own levels | BTCAUD | 37 / 37 / 42 | +0.370 / +1.351 / +0.604 | 1.23 / 2.24 / 1.65 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | TMA Overlay (`trend_fill`, direction) | standard | XAUUSD | 269 / 59 / 46 | +0.194 / +0.265 / +0.577 | 2.12 / 1.23 / 2.53 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) (`model_long`, direction) | standard | XAUEUR | 36 / 51 / 47 | +0.270 / +0.355 / +0.510 | 1.15 / 1.69 / 1.90 |
| TMA Overlay (`engulf_bull`) | Nadaraya-Watson Rational Quadratic Kernel (`rate_state`, direction) | standard | XAUUSD | 237 / 42 / 34 | +0.207 / +0.321 / +0.457 | 1.73 / 1.17 / 1.13 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 1643 | 218 | 4 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 3286 | 92 | 0 | 0 |
| AlphaTrend | 5088 | 73 | 0 | 0 |
| Chandelier Exit | 3392 | 47 | 0 | 0 |
| CM Sling Shot System | 3392 | 0 | 0 | 0 |
| CM Ultimate MA MTF V2 | 3392 | 1613 | 131 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 1696 | 293 | 20 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 6148 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 6572 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 1696 | 0 | 0 | 0 |
| Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) | 1696 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 3286 | 1530 | 116 | 0 |
| Optimized Trend Tracker (OTT) | 4770 | 1871 | 124 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 17490 | 0 | 0 | 0 |
| Pivot Point SuperTrend | 1696 | 0 | 0 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 3180 | 4 | 0 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 1696 | 0 | 0 | 0 |
| TMA Overlay | 3392 | 350 | 19 | 0 |
| UT Bot Alerts (ATR trailing stop) | 3286 | 2556 | 184 | 0 |
| Zero-Lag MA Trend Levels | 3180 | 138 | 8 | 0 |

(Above: by the indicator whose entries are taken. Below: by the indicator used as the filter.)

| Filter indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 4982 | 718 | 53 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 4876 | 254 | 24 | 0 |
| AlphaTrend | 2385 | 276 | 1 | 0 |
| Chandelier Exit | 2438 | 294 | 25 | 0 |
| CM Sling Shot System | 2438 | 269 | 26 | 0 |
| CM Ultimate MA MTF V2 | 2438 | 242 | 17 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 2491 | 223 | 13 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 9328 | 1058 | 79 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 4664 | 183 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 2491 | 283 | 18 | 0 |
| Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state) | 2491 | 141 | 38 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 4876 | 702 | 41 | 0 |
| Optimized Trend Tracker (OTT) | 7155 | 634 | 31 | 0 |
| Pivot Point SuperTrend | 2491 | 266 | 17 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 7314 | 634 | 46 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 2491 | 288 | 16 | 0 |
| TMA Overlay | 2438 | 273 | 36 | 0 |
| UT Bot Alerts (ATR trailing stop) | 4876 | 962 | 58 | 0 |
| Zero-Lag MA Trend Levels | 7314 | 1085 | 67 | 0 |

An indicator with 0 in the third column gave fewer than 30 trades in at least one period on daily candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | +0.018 | -0.068 |
| 2 | +0.074 | -0.107 |
| 3 | +0.042 | -0.325 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|
| XAUAUD | +0.01 / +0.65 / +1.61 | -0.19 / -0.36 / -0.65 |
| XAUUSD | +0.48 / +0.65 / +1.25 | -0.19 / -0.32 / -0.63 |
| NAS100 | +0.59 / +0.45 / +0.82 | -0.47 / -0.17 / -0.46 |
| BTCAUD | +0.82 / +2.25 / +0.60 | -0.83 / -0.01 / -0.44 |
| JPN225 | +0.13 / +0.08 / +0.59 | -0.18 / -0.31 / -0.32 |
| US500 | +0.25 / +0.31 / +0.56 | -0.48 / -0.19 / -0.49 |
| CHFJPY | +0.04 / +0.35 / +0.25 | -0.12 / -0.59 / -0.36 |
| USDJPY | +0.19 / +0.70 / +0.24 | +0.06 / -0.30 / +0.17 |
| US30 | +0.37 / +0.13 / +0.23 | -0.44 / -0.22 / -0.42 |
| XAGUSD | +0.23 / +0.29 / +0.21 | -0.03 / -0.21 / -0.55 |
| EURAUD | +0.14 / +0.04 / +0.07 | -0.01 / -0.16 / -0.56 |
| GBPJPY | +0.15 / +0.05 / +0.05 | +0.04 / -0.25 / -0.34 |
| USDX | +0.19 / +0.24 / +0.02 | +0.07 / -0.17 / -0.07 |

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0231)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 5069969 | 0 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 5069969 | 0 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 0 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 239931 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- Count in the frozen text: section 1 of `library/exact/PX01-AA-D1-LONG.md` says 1,363 pairs per chart. That number was taken from the list maker's text, which counts the pairs of all candle sizes together; on daily candles there are 1,161 pairs per chart (1,509 setups per chart, because the pairs whose signal indicator has its own levels are listed twice). The unit list, its SHA-256 and the 79,977 units are what ran; only the sentence was wrong (run log I-063).
- The audit (run P3-0231) found nothing out of order: 5,069,969 trades of period 1 checked against the candles, 0 not as expected; the second, separate simulation (with the pair filter written again from the frozen text) gave the same 5,069,969 trades in every field; trade counts and pass flags recomputed for all 239,931 setup-periods, 0 differ (738 strength scores differ after the fourth decimal, all of them scores of 10 or more in size).
- Against random entries (run P3-0233, stored tables only): of the setups with enough trades, 51.1% / 50.8% / 40.1% (periods 1 / 2 / 3) scored above the average of their own 1,000 sets of random entries; 0.6% / 0.2% / 0.1% scored two spreads above it and 4.0% / 4.7% / 8.2% two spreads below. Periods passed by a setup: 258 / 48 / 43; expected for random entries (counted): 347 / 108 / 117. Fewer setups passed each period than random entries would; the filter did not lift the setups above random entries.
- Sells lose in every period (-0.068 / -0.107 / -0.325 R per trade); buys earn a little (+0.018 / +0.074 / +0.042). The median trade loses 0.62 to 0.69 R. Results of 20 R and more in size: 5,536 of 7,394,288 trades; without them buys -0.015 / +0.014 / +0.034 and sells -0.084 / -0.107 / -0.325 R per trade. The largest single result, +453 R, is a BTCAUD trade of period 1.
- Stopped on the first candle after the entry: 6.4% / 4.7% / 5.1% of the trades stopped by the standard stop, 16% to 20% with the indicators' own levels (tighter stops).
- The buys of all setups together earned in all three periods on 13 instruments (section 4), among them gold, NAS100, US500, US30 and BTCAUD; these instruments rose. A description, not a tested setup; random buys earn the same.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0229_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0229/tables/lead_overview_by_unit.csv.gz`, `unit_zone_rows.csv.gz`, `luck_by_unit.csv.gz`, `unit_summary.csv.gz` (compressed copies in the repository; the uncompressed files and the per-trade file stay on the cloud machine, SHA-256 in the run log)
- Frozen list and its text: `library/exact/PX01-AA-D1-LONG.md`

run P3-0229 | data 8c1cdac9326c644a | 1987-01-01 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-08 | copy not compared with the chart platform
