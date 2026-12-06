# V7, AlphaTrend with the 200-EMA filter (addendum 19): findings

Specification: addendum 19 (sha256 912a533e57d11fbea94fd50bc8e7f6e84a2ad5c658b2f3e3ec781ad0078c2bd8). Discovery data only, loader rules v5, cost model cm-mt5-0.1. Runs: P3-0197 (block E), P3-0198 (block F), P3-0199 (controls, not counted). The tables are under runs/<run>/tables; the data hash is in each run.json. Part A is the earlier part of each instrument's discovery history, part B the later part (boundaries as the programme defines them).

## What was tested
The AlphaTrend indicator at its published defaults (period 14, multiplier 1, money flow index on tick volume), its own BUY / SELL labels, the 200-EMA filter, entry at the next open, stop 1.5 x the indicator's own range (not ATR(20)), exit at the open after the opposite label, at most 1,024 bars. R is measured in that stop distance, after costs.

## Result per counted row (20 rows)
Part A = earlier half, B = later half. t = weekly t. share = share of instruments with a positive mean.

| row | run | trades A/B | mean R A | mean R B | t A | t B | share A | share B | passes A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|
| E1-D1-video | P3-0197 | 263 / 105 | 0.211 | 0.558 | 1.23 | 1.34 | 0.60 | 0.83 | False | False |
| E2-H4-video | P3-0197 | 745 / 349 | 0.137 | 0.274 | 1.46 | 1.37 | 0.67 | 0.80 | False | False |
| E3-H1-video | P3-0197 | 2507 / 1084 | 0.051 | 0.015 | 0.93 | 0.19 | 0.40 | 0.50 | False | False |
| F-D1-long:commodity | P3-0198 | 144 / 129 | 0.239 | -0.293 | 0.85 | -2.10 | 0.44 | 0.20 | False | False |
| F-D1-recent:commodity | P3-0198 | 34 / 49 | 0.664 | 0.584 | 1.03 | 1.15 | 0.56 | 0.56 | False | False |
| F-D1-recent:crypto | P3-0198 | 23 / 18 | 1.469 | 1.773 | 1.02 | 0.91 | 0.50 | 0.60 | False | False |
| F-D1-long:fx_cross | P3-0198 | 611 / 265 | -0.045 | 0.043 | -0.41 | 0.20 | 0.30 | 0.30 | False | False |
| F-D1-long:fx_major_minor | P3-0198 | 986 / 420 | 0.138 | 0.075 | 1.58 | 0.50 | 0.72 | 0.56 | False | False |
| F-D1-long:index | P3-0198 | 181 / 323 | -0.075 | 0.106 | -0.46 | 0.51 | 0.10 | 0.36 | False | False |
| F-H4-recent:commodity | P3-0198 | 196 / 134 | 0.150 | -0.137 | 0.87 | -0.88 | 0.50 | 0.33 | False | False |
| F-H4-long:fx_cross | P3-0198 | 2083 / 1261 | -0.015 | -0.068 | -0.25 | -0.98 | 0.50 | 0.50 | False | False |
| F-H4-long:fx_major_minor | P3-0198 | 3286 / 2298 | 0.042 | -0.032 | 0.75 | -0.53 | 0.61 | 0.39 | False | False |
| F-H4-long:index | P3-0198 | 313 / 174 | 0.112 | 0.271 | 0.51 | 1.38 | 0.62 | 0.50 | False | False |
| F-H1-long:fx_cross | P3-0198 | 6640 / 4646 | -0.025 | -0.075 | -0.67 | -1.66 | 0.60 | 0.30 | False | False |
| F-H1-long:fx_major_minor | P3-0198 | 11298 / 8474 | 0.049 | -0.069 | 1.52 | -1.92 | 0.61 | 0.33 | False | False |
| F-H1-long:index | P3-0198 | 1021 / 567 | -0.093 | 0.056 | -1.06 | 0.38 | 0.29 | 0.33 | False | False |
| F-H1-mixed:commodity_metal | P3-0198 | 852 / 417 | -0.074 | -0.074 | -0.86 | -0.56 | 0.25 | 0.33 | False | False |
| F-M15-long:fx_cross | P3-0198 | 15763 / 8848 | -0.172 | -0.181 | -7.38 | -6.05 | 0.00 | 0.00 | False | False |
| F-M15-long:fx_major_minor | P3-0198 | 29946 / 16941 | -0.111 | -0.125 | -6.46 | -5.23 | 0.11 | 0.11 | False | False |
| F-M15-long:index | P3-0198 | 1261 / 912 | 0.138 | 0.006 | 1.29 | 0.06 | 0.60 | 0.60 | False | False |

Part-A passers: 0. Survivors under section 3c: 0. Expected by chance over 20 rows: 0.0270 part-A passers and 0.00062 survivors. No part-A passer exists in block F, so no random benchmark was run.

## What would have proved V7 wrong
Written beforehand: the daily row E1 is not positive after costs in both parts. E1 mean R after costs: part A 0.211, part B 0.558. The wrong-test is not met (both parts are positive), but neither part reaches the survivor rule's t >= 3 / t >= 2.

## The video's claim (the video's, not a result of this project)
video claim (not a result of this project): daily, 460 trades, win rate 34%, profit factor 2.03 against 1.44 for random entries, halves 2.11 and 1.93; 4-hour 1.47; only USDJPY lost. The project's periods end in 2018 (2021 for recent-track instruments), so a difference is not by itself a contradiction.

## Negative results in full
12 of 20 rows have a mean R at or below zero in part A or part B: F-D1-long:commodity, F-D1-long:fx_cross, F-D1-long:index, F-H4-recent:commodity, F-H4-long:fx_cross, F-H4-long:fx_major_minor, F-H1-long:fx_cross, F-H1-long:fx_major_minor, F-H1-long:index, F-H1-mixed:commodity_metal, F-M15-long:fx_cross, F-M15-long:fx_major_minor. The 15-minute forex rows are clearly negative in both parts.

## Random-entry controls (P3-0199, 100 sets per row, not a pass criterion)
Same stop, filter and exit timing, random entries (a drawn holding time of 0 bars taken as 1 bar). The definition's mean R lies above the 95% point of the random sets in 10 of 20 rows in part A and 6 of 20 in part B.

| variant_id | ctrl_mean_r_p95 A | ctrl_mean_r_p95 B | def_mean_r A | def_mean_r B | pctile_def_mean_r A | pctile_def_mean_r B |
|---|---|---|---|---|---|---|
| E1-D1-video | 0.413 | 0.376 | 0.211 | 0.558 | 65 | 100 |
| E2-H4-video | 0.081 | 0.198 | 0.137 | 0.274 | 100 | 100 |
| E3-H1-video | -0.015 | 0.084 | 0.051 | 0.015 | 100 | 62 |
| F-D1-long:commodity | 0.329 | 0.030 | 0.239 | -0.293 | 86 | 8 |
| F-D1-long:fx_cross | 0.075 | 0.200 | -0.045 | 0.043 | 32 | 76 |
| F-D1-long:fx_major_minor | 0.119 | 0.070 | 0.138 | 0.075 | 100 | 95 |
| F-D1-long:index | 0.095 | 0.097 | -0.075 | 0.106 | 56 | 96 |
| F-D1-recent:commodity | 0.523 | 0.509 | 0.664 | 0.584 | 97 | 97 |
| F-D1-recent:crypto | 1.125 | 2.345 | 1.469 | 1.773 | 98 | 91 |
| F-H1-long:fx_cross | -0.048 | -0.051 | -0.025 | -0.075 | 100 | 70 |
| F-H1-long:fx_major_minor | -0.015 | -0.046 | 0.049 | -0.069 | 100 | 56 |
| F-H1-long:index | -0.016 | 0.119 | -0.093 | 0.056 | 34 | 74 |
| F-H1-mixed:commodity_metal | 0.060 | 0.030 | -0.074 | -0.074 | 15 | 54 |
| F-H4-long:fx_cross | 0.001 | 0.136 | -0.015 | -0.068 | 82 | 36 |
| F-H4-long:fx_major_minor | 0.031 | 0.017 | 0.042 | -0.032 | 98 | 46 |
| F-H4-long:index | 0.089 | 0.229 | 0.112 | 0.271 | 95 | 99 |
| F-H4-recent:commodity | 0.200 | 0.106 | 0.150 | -0.137 | 87 | 38 |
| F-M15-long:fx_cross | -0.118 | -0.146 | -0.172 | -0.181 | 0 | 43 |
| F-M15-long:fx_major_minor | -0.086 | -0.097 | -0.111 | -0.125 | 12 | 20 |
| F-M15-long:index | -0.005 | 0.040 | 0.138 | 0.006 | 100 | 86 |

## What was left out and why
| run | row | symbol | rule | reason |
|---|---|---|---|---|
| P3-0197 | E1 | BTCUSD | plan rule (not affordable, programme flag affordable_D1 = 0) | excluded by the plan's rule on this bar size |
| P3-0197 | E2 | US500 | loader rule | NoHistory (D-034): no qualifying year for US500 on H4 |
| P3-0197 | E3 | ETHUSD | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0197 | E3 | US500 | loader rule | NoHistory (D-034): no qualifying year for US500 on H1 |
| P3-0198 | F-H4-long:index | US500 | loader rule | NoHistory (D-034): no qualifying year for US500 on H4 |
| P3-0198 | F-H1-long:index | US500 | loader rule | NoHistory (D-034): no qualifying year for US500 on H1 |
| P3-0198 | F-H1-mixed:commodity_metal | XAUEUR | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | Cocoa | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | Coffee | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | Cotton | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | Sugar | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | LDSugar | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | XAUJPY | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | XPDUSD | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | XPTUSD | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | XAGAUD | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | XAGEUR | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | XAGUSD | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |
| P3-0198 | F-H1-mixed:commodity_metal | NatGas | plan rule (not affordable, programme flag affordable_H1 = 0) | excluded by the plan's rule on this bar size |

Plan rule: an instrument the programme flags not affordable on a bar size is left out of every row on that bar size (the flag column affordable_<bar size> of the programme's universe). The 15-minute bar size has no such flag in the programme. The cell H1 mixed:commodity_metal keeps 6 of its 19 instruments.

## Tick volume
Every bar of every instrument used has a finite, positive tick volume, aligned bar for bar with the prepared unit (192 instrument / bar-size units checked, zero missing, zero non-positive: yes).

## Reading of the labelling rule
The addendum says a BUY is a cross up for which a cross down has occurred since the previous cross up. The publication's own code compares bars-since counters, which excludes a cross down exactly one bar after the previous cross up. The run uses the publication's evaluation. Labels that exist in only one of the two readings, over all instruments of the runs and all bars: 10 (of 112197 buy and 112137 sell labels in the publication's reading).
