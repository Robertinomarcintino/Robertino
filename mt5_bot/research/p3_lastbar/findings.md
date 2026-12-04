# §3ap volume in the last 15 minutes and the next session — decisions and results (runs P3-0152, P3-0153)

Written by the lead from the Strategy lab's report (the module cannot write this file).
Definition: `library/00_phase3_programme_addendum7.md` (SHA-256 `52363174…`), the owner's
version of the volume idea (O-044). Data `8c1cdac9326c644a`, cost model cm-mt5-0.1, loader
rules v5, discovery data only. All decisions were fixed before the first real run.

## Decisions
- **LB-1** Sessions by the clock rule of §3am; cells and boundaries unchanged (index
  2018-05-01; commodity+metal, softs and cocoa 2020-01-01). Cocoa alone is a fourth unit of
  one instrument (the minimum of five instruments is waived for it only).
- **LB-2** Session q and the next session must both be used.
- **LB-3** RV = tick volume of the last M15 bar ÷ median of the last-bar tick volumes of the
  20 used sessions before q (all 20 needed).
- **LB-4** The class ANY (control) holds only sessions that have an RV value, so the classes
  1.5, 2 and 3 are subsets of it. A choice: the text says "no volume condition".
- **LB-5** Direction = the last bar's own body, at least 10% of its range.
- **LB-6** OPEN = market entry at the open of the first bar of the next session; OPEN2 = at
  the open of its second bar. Long pays the spread, bars are bid prices.
- **LB-7** Stop 0.5 D or 1 D from the entry (D = daily ATR(14) of completed days); exit at
  the open of the last bar of that session; no target.
- **LB-8** No stop floor, no skip of wide stops (as VS-9).
- **LB-9** One position per definition and instrument; nothing is blocked here.
- **LB-10** D-074: a part-A pass with OPEN counts only if OPEN2 (same class and stop) passes
  too; a part-A passer is also run with the exit one bar earlier (counted). No passer.
- **LB-11** Part 1 base: part A, RV exists, D > 0, both entries exist; moves in D in the
  direction of the last bar; "follows" = strictly above zero.
- **LB-12** "An effect of the volume" = above ANY in mean R after costs in both parts.

## Results
Part 2 (P3-0153): **64 tested, 0 passed part A, 0 survivors** (0.09 passes expected by luck).
Highest weekly t in part A: 1.26.

| Unit | Definitions | Positive after costs, A / B | Cost per trade, R (0.5 D / 1 D stop) |
|---|---|---|---|
| Commodity+metal | 16 | 0 / 4 | 0.13–0.17 / 0.07–0.09 |
| Soft commodities | 16 | 0 / 4 | 0.20–0.23 / 0.11–0.12 |
| Indices | 16 | 15 / 3 | 0.03 / 0.01 |
| Cocoa alone | 16 | 4 / 7 | 0.22–0.23 / 0.11–0.13 |

Cocoa's four positive part-A cells are one trade each (volume three times normal happened
once in part A and once in part B). Cocoa with every session (ANY, 327 and 391 trades):
−0.326 / −0.239 R at the open with the 0.5 D stop, −0.197 / −0.131 R with the 1 D stop;
before costs −0.116 / −0.007 and −0.097 / −0.015. With volume at least 1.5 times normal
(33 and 47 trades): −0.378 / −0.340 and −0.226 / −0.115.

Part 1 (P3-0152, part A, not counted), share of sessions in which the move goes in the
direction of the last 15-minute candle:

| Unit | Sessions with a direction | Gap to the next open | Next session from its open | From its second bar |
|---|---|---|---|---|
| Commodity+metal, all | 4,111 | 41.5% | 48.6% | 50.2% |
| Commodity+metal, volume ≥ 2 | 304 | 37.5% | 48.0% | 46.7% |
| Soft commodities, all | 1,398 | 41.2% | 46.9% | 47.2% |
| Soft commodities, volume ≥ 2 | 73 | 38.4% | 46.6% | 41.1% |
| Indices, all | 544 | 47.4% | 50.6% | 48.9% |
| Cocoa, all | 328 | 39.6% | 42.1% | 42.7% |
| Cocoa, volume ≥ 1.5 | 33 | 48.5% | 45.5% | 45.5% |
| Cocoa, volume ≥ 2 | 12 | 41.7% | 41.7% | 41.7% |

Cocoa's last 15-minute bar carries on average 0.67 of the volume of a normal bar of its
session (coffee 1.28, sugar 2.59, cotton 4.55). Volume at least twice normal in cocoa's last
bar: 3.3% of sessions; three times: 0.3%.

## Lead's check
Run records read (addendum 7 and programme hashes, loader rules, data hash); 64 registry
rows of 21 fields in four units and the summary row confirmed; pass counts recomputed from
`lb_P3-0153_results.csv.gz` (0 part-A passes; all 32 definitions on commodity+metal and softs
negative after costs in part A); 8 unit tests rerun and pass. Not verified: session times
against exchange calendars and early closes; the random-benchmark and exit-moved paths did
not run (no passer); the effect of LB-4.
