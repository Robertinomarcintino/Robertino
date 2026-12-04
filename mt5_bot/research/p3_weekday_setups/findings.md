# §3aq the setup library per weekday — decisions and results (runs P3-0163, P3-0164, P3-0165)

Written by the lead from the Strategy lab's report. Definitions: addendum 6 (§3ao part 3,
SHA-256 `227cc47b…`) and addendum 8 (§3aq, `4a086d6b…`), reading D-081. Owner instruction
O-043. Data `8c1cdac9326c644a`, cost model cm-mt5-0.1, loader rules v5, discovery data only
(H1 cells index, fx_major_minor, fx_cross of P3-0028; 37 instruments). Decisions fixed
before any real run.

## Decisions
- **WS-1** Weekday = server date of the signal bar's open, Monday to Friday; Saturday and
  Sunday signals belong to no weekday definition.
- **WS-2** The weekday mask comes after the definition's own trend/session filter and before
  the one-position rule: each weekday definition has its own book.
- **WS-3** Current loader rules asserted per unit.
- **WS-4** Weekend-signal trades: D-081 (accounted for under condition (a)).
- **WS-5** Trade identity = the signal row; the blocker chain is measured for every
  union-only trade.
- **WS-6/7** Best weekday of part A against the unweighted mean of the other four in part B,
  over base definitions with trades on all five weekdays in both parts; Spearman over the
  five weekday means. Strongest and weakest lists among definitions with ≥ 200 trades in A.
- **WS-8** Random benchmark = unchanged stage-3 code (not weekday-matched); not needed.
- **WS-9** Zero cost = same definitions with spread and commission zero.

## The order of addendum 8
1. **P3-0163 (not counted):** the unfiltered definitions through the new code path:
   4,215 kernel calls identical in every input and output field and bitwise in the saved
   files to the unchanged code (condition (b)). Trade counts equal the registry of P3-0028
   for all 345 definitions: the later loader rules changed nothing in these cells.
   Unfiltered: 0 passed part A; pooled mean R −0.094 (A) and −0.120 (B).
2. **P3-0164 (not counted), union test:** the trades are not identical (794 of 4,215
   definition × instrument pairs are), so §3ao part 3 is not run.
   - (a) holds: the five weekday signal sets are disjoint and with the Saturday signals
     equal the unfiltered signals (5,715 Saturday signals in forex, none on Sunday, none in
     the index cell).
   - (b) holds (P3-0163).
   - (c) holds under D-081: 888,843 union-only trades, each with an open position (804,537)
     or a pending order (84,306) of the same definition and instrument in the unfiltered
     run, none without; 109,231 unfiltered-only trades blocked in their weekday version;
     7,833 unfiltered-only trades from Saturday signals (0.25% and 0.18% of forex trades);
     0 other differences; 0 field mismatches in the 3,810,145 common trades. Word for word
     (c) fails on exactly the 7,833 Saturday trades.
   - Blocking differences are 22–27% of the unfiltered trades per cell.
3. **P3-0165 (counted, §3aq):** 1,725 definitions (index 615, each forex cell 555).

## Results
**1,725 tested, 0 passed part A, 0 survivors** (2.3 passes expected by luck). Highest weekly
t in part A among definitions with at least 200 trades: 2.12. Positive after costs: 305 in
part A, 358 in part B, 100 in both (18 of them with the trade counts of the rule).

Pooled mean R by weekday, part A / part B, after costs:

| Cell | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|
| Forex crosses | −0.130 / −0.157 | −0.134 / −0.115 | −0.124 / −0.125 | −0.139 / −0.146 | −0.102 / −0.150 |
| Forex majors and minors | −0.077 / −0.116 | −0.070 / −0.097 | −0.070 / −0.101 | −0.073 / −0.108 | −0.064 / −0.140 |
| Indices | −0.112 / −0.058 | −0.119 / −0.086 | −0.091 / −0.005 | −0.127 / −0.044 | −0.088 / −0.076 |

Before costs, all cells: part A −0.022, −0.023, −0.019, −0.028, −0.020; part B −0.016,
−0.005, −0.008, −0.020, −0.052.

Carry-over: the best weekday of part A is above the other four in part B in 153 of 336
base definitions (45.5%; 50% expected); rank correlation of the five weekdays between the
parts +0.01 (forex crosses +0.09, majors +0.07, indices −0.11). The five strongest weekday
definitions of part A (+0.18 to +0.31 R) give −0.34 to +0.05 R in part B.

## Lead's check
Three run records read (hashes of programme, addenda 6 and 8, loader rules, data hash,
section and reason); 1,725 registry rows of 21 fields and the summary row confirmed; pass
counts recomputed from `ws_P3-0165_definitions.csv.gz` (0); union and condition-(b) tables
read; persistence summary read; 24 unit tests rerun and pass. Not verified: the zero-cost
path against a separate reference; the 84,306 pending-order cases against the kernel's own
free-slot variable (all carry the status "blocked" in the unfiltered run).
