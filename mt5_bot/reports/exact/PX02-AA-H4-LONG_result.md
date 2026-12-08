# Result of list PX02-AA-H4-LONG: pairs of indicators (the entries of one, taken only when a second one agrees), 4-hour candles

Every number on this page is read from the stored tables of run P3-0237. Label of every table: **copy not compared with the chart platform** (run log I-057).

## 1. The count

| | |
|---|---|
| Setups tested (one entry of one indicator with a filter of another on ONE instrument, 4-hour candles) | **61490** |
| Technical errors | 0 |
| Trades simulated | 27796209 |
| **Passed all three periods** | **0** |
| Expected to pass by luck alone | 0.018 (bell-shape estimate 0.084) |
| Enough trades in all three periods | 26156 |
| of those: profit after costs in all three periods | 1776 |
| of those: strength score 2 or more in all three periods | 0 |

Pass rule (frozen before the run): in EACH of the three periods profit after costs, at least 60 trades, strength score at least 2. Periods: 1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025.

| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |
|---|---|---|---|---|
| 1 | 37894 | 16152 | 286 | 3.08 |
| 2 | 34354 | 13326 | 142 | 3.26 |
| 3 | 29372 | 7970 | 127 | 2.76 |

(Highest strength score: among the setups with enough trades in all three periods.)

## 2. The ten setups closest to passing

Sorted by the weakest of their three strength scores. None reaches 2 in every period.

| Entries of | Only when (filter) | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |
|---|---|---|---|---|---|---|
| UT Bot Alerts (ATR trailing stop) (`buy`) | Supertrend (ATR bands, trend flips on the previous band) (`trend`, direction) | own levels | USDJPY | 1397 / 286 / 224 | +0.105 / +0.157 / +0.171 | 2.52 / 1.53 / 1.62 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | Pro Scalper AI (composite oscillator with latched signal states) (`strong_side`, direction) | own levels | USDJPY | 836 / 170 / 133 | +0.090 / +0.227 / +0.360 | 1.80 / 1.52 / 2.44 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_change`) | UT Bot Alerts (ATR trailing stop) (`bar_state`, direction) | standard | HK50 | 304 / 435 / 295 | +0.182 / +0.125 / +0.179 | 1.56 / 1.56 / 1.50 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_change`) | UT Bot Alerts (ATR trailing stop) (`pos`, direction) | standard | HK50 | 304 / 435 / 295 | +0.182 / +0.125 / +0.179 | 1.56 / 1.56 / 1.50 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | AI Neural Trend Predictor (Hull + ATR trailing line) (`trend_dir`, direction) | standard | XAUUSD | 208 / 255 / 215 | +0.143 / +0.165 / +0.206 | 1.46 / 1.81 / 1.92 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | Pro Scalper AI (composite oscillator with latched signal states) (`signal_side`, direction) | own levels | USDJPY | 934 / 193 / 150 | +0.080 / +0.198 / +0.272 | 1.72 / 1.46 / 1.98 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | ICT Unicorn (breaker block overlapping a fair value gap) (`plan_side`, direction) | standard | BTCUSD | 75 / 173 / 192 | +0.381 / +0.261 / +0.279 | 1.46 / 1.67 / 1.60 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | ICT Unicorn (breaker block overlapping a fair value gap) (`pos_side`, direction) | standard | BTCUSD | 75 / 173 / 192 | +0.381 / +0.261 / +0.279 | 1.46 / 1.67 / 1.60 |
| Nadaraya-Watson Rational Quadratic Kernel (`bullish_cross`) | Pro Scalper AI (composite oscillator with latched signal states) (`signal_side`, direction) | standard | GBPJPY | 574 / 108 / 84 | +0.133 / +0.375 / +0.292 | 1.57 / 1.78 / 1.45 |
| UT Bot Alerts (ATR trailing stop) (`buy`) | Nadaraya-Watson Rational Quadratic Kernel (`cross_state`, direction) | standard | XAUUSD | 183 / 213 / 172 | +0.150 / +0.199 / +0.282 | 1.44 / 1.93 / 2.16 |

1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.

## 3. By indicator

| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 1290 | 1053 | 59 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 2580 | 1242 | 57 | 0 |
| AlphaTrend | 3999 | 2807 | 226 | 0 |
| Chandelier Exit | 2666 | 1888 | 82 | 0 |
| CM Sling Shot System | 2666 | 409 | 7 | 0 |
| CM Ultimate MA MTF V2 | 2666 | 2505 | 172 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 1333 | 1167 | 85 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 4816 | 0 | 0 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 5160 | 0 | 0 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 1333 | 754 | 78 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 2580 | 2379 | 228 | 0 |
| Optimized Trend Tracker (OTT) | 3741 | 2852 | 197 | 0 |
| Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges) | 13760 | 563 | 5 | 0 |
| Pivot Point SuperTrend | 1333 | 633 | 57 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 2494 | 1106 | 46 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 1333 | 750 | 84 | 0 |
| TMA Overlay | 2666 | 2384 | 125 | 0 |
| UT Bot Alerts (ATR trailing stop) | 2580 | 2488 | 165 | 0 |
| Zero-Lag MA Trend Levels | 2494 | 1176 | 103 | 0 |

(Above: by the indicator whose entries are taken. Below: by the indicator used as the filter.)

| Filter indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |
|---|---|---|---|---|
| AI Neural Trend Predictor (Hull + ATR trailing line) | 3956 | 2033 | 141 | 0 |
| AI-SuperTrend KNN (nearest-neighbour vote on SuperTrend direction labels) | 3870 | 1332 | 48 | 0 |
| AlphaTrend | 1892 | 846 | 27 | 0 |
| Chandelier Exit | 1935 | 954 | 81 | 0 |
| CM Sling Shot System | 1935 | 623 | 55 | 0 |
| CM Ultimate MA MTF V2 | 1935 | 979 | 71 | 0 |
| Hull Suite (HMA / THMA / EHMA band) | 1978 | 995 | 58 | 0 |
| ICT Turtle Soup (range break and market-structure-shift entry tracker) | 7396 | 3055 | 196 | 0 |
| ICT Unicorn (breaker block overlapping a fair value gap) | 3698 | 906 | 48 | 0 |
| Machine Learning Adaptive SuperTrend (k-means ATR clusters) | 1978 | 956 | 76 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel | 3870 | 2012 | 133 | 0 |
| Optimized Trend Tracker (OTT) | 5676 | 2085 | 162 | 0 |
| Pivot Point SuperTrend | 1978 | 708 | 56 | 0 |
| Pro Scalper AI (composite oscillator with latched signal states) | 5805 | 2018 | 136 | 0 |
| Supertrend (ATR bands, trend flips on the previous band) | 1978 | 959 | 68 | 0 |
| TMA Overlay | 1935 | 724 | 72 | 0 |
| UT Bot Alerts (ATR trailing stop) | 3870 | 2014 | 147 | 0 |
| Zero-Lag MA Trend Levels | 5805 | 2957 | 201 | 0 |

An indicator with 0 in the third column gave fewer than 60 trades in at least one period on 4-hour candles; it cannot pass on these candles whatever its quality.

## 4. Buys and sells, all setups together

Average result per trade in R after costs.

| Period | Buys | Sells |
|---|---|---|
| 1 | -0.000 | -0.030 |
| 2 | +0.009 | -0.061 |
| 3 | +0.008 | -0.169 |

Instruments where the BUY trades of all setups together earned in all three periods:

| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |
|---|---|---|
| XAUUSD | +0.09 / +0.22 / +0.77 | +0.02 / -0.12 / -0.26 |
| XAUEUR | +0.01 / +0.23 / +0.69 | -0.13 / -0.22 / -0.35 |
| XAUAUD | +0.11 / +0.16 / +0.63 | -0.01 / -0.26 / -0.39 |
| BTCUSD | +1.42 / +0.84 / +0.51 | -0.04 / -0.04 / -0.12 |
| NAS100 | +0.32 / +0.19 / +0.30 | -0.23 / -0.14 / -0.24 |
| JPN225 | +0.22 / +0.02 / +0.25 | -0.10 / -0.18 / -0.09 |
| US30 | +0.49 / +0.12 / +0.19 | -0.25 / -0.14 / -0.08 |
| CHFJPY | +0.02 / +0.19 / +0.15 | -0.09 / -0.31 / -0.32 |
| USDJPY | +0.04 / +0.26 / +0.14 | +0.01 / -0.18 / -0.16 |
| EURJPY | +0.06 / +0.10 / +0.04 | -0.02 / -0.09 / -0.26 |
| GBPJPY | +0.08 / +0.22 / +0.03 | +0.07 / +0.04 / -0.30 |

Instruments where the SELL trades earned in all three periods: none.

This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.

## 5. The logic audit (run P3-0241)

| Check | Trades | Not as expected |
|---|---|---|
| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | 16687036 | 20 |
| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | 16687036 | 20 |
| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | 20 / 0 |
| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | 184470 setup-periods | count differs 0, pass flag differs 0 |

Not covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).

## 5a. Notes of the lead to this page

- The 20 trades the audit could not find are 20 setups' copies of one and the same AUS200 buy: signal candle 2018-12-28 00:00 UTC, entry 04:00, closed by the trailing stop in the 4-hour candle that opens 2018-12-31 04:00. AUS200 closed early that day: the last 1-hour bars of period 1 are 04:00 and 05:00. A 4-hour candle is built from its 1-hour bars, and the LAST candle of a stretch of data is kept only if it holds its last hour (`resample_h4` in `research/p3_atlas/common.py`); so in the period-1 data the audit reads, the 04:00 candle is left out as unfinished, while in the run's data (all periods) later candles follow and it is kept. The audit therefore cannot see the exit candle and its own simulation leaves the trade open at the end of its data. The period-1 1-hour bars agree with the stored exit: the candle's open (5,689.5) is above the stored exit price (5,647.16) and its low (5,616.6) below it, as a stop exit at the stop price needs. Not an engine error; nothing changed. The other 16,687,016 trades agree in every field. 695 strength scores differ after the fourth decimal, all of them scores of 10 or more in size; trade counts and pass flags 0 differ.
- Against random entries (run P3-0239, stored tables only): of the setups with enough trades, 58.9% / 54.7% / 41.3% (periods 1 / 2 / 3) scored above the average of their own random entries; 2.1% / 0.5% / 0.3% scored two spreads above it and 2.6% / 2.8% / 5.4% two spreads below. Periods passed by a setup: 286 / 142 / 127; expected for random entries (counted): 261.4 / 236.3 / 220.7. About as many as random entries in period 1, fewer in periods 2 and 3.
- Sells lose in every period (-0.030 / -0.061 / -0.169 R per trade); buys are near zero (-0.000 / +0.009 / +0.008). The median trade loses 0.67 to 0.78 R. Results of 20 R and more in size: 17,956 of 27,796,209 trades; without them buys -0.022 / -0.031 / -0.022 and sells -0.048 / -0.091 / -0.173 R per trade, so the small plus of the buys comes from a few very large trades, most of them BTCUSD. The largest single result, +887 R, is a BTCUSD trade of period 1; the lowest, -464 R, a EURCHF trade of period 1.
- Stopped on the first candle after the entry: 8.5% / 9.2% / 9.9% of the trades stopped by the standard stop, 23% to 25% with the indicators' own levels (tighter stops).
- The buys of all setups together earned in all three periods on 11 instruments (section 4): gold against three currencies, BTCUSD, NAS100, US30, JPN225 and four yen crosses; these instruments rose over the years tested. A description, not a tested setup; random buys earn the same.
- This list ran twice: the first run (P3-0234) was stopped by the machine's memory limit while joining its tables and is not counted; the full second run (P3-0237, D-169) on the leaner engine is the one reported, and its tables matched the first run's finished chart groups exactly. The audit and this page were made with the chunked readers (run log I-068), whose output was shown identical to the earlier code on two earlier lists.

## 6. Files

- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/P3-0237_trades_of_25_closest_units.csv.gz`
- All setups, one row each: `runs/P3-0237/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`
- Frozen list and its text: `library/exact/PX02-AA-H4-LONG.md`

run P3-0237 | data 8c1cdac9326c644a | 1999-01-04 .. 2025-11-30 (exact) | cost model cm-mt5-0.1 | 2026-12-08 | copy not compared with the chart platform
