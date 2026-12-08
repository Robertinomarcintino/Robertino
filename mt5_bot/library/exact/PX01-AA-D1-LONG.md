# Exact-indicator track, frozen list PX01-AA-D1-LONG

PAIRS of indicators (one indicator's direction as the filter of another indicator's signal), main markets (group A), daily
candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge. don.t stop till
you find edge" (D-159). The pairs level is step 5 of the owner's design (D-130); its place in the order is D-160 point 3; the
size of this list and the number of random sets are fixed in D-161.

## 1. What is run

| | |
|---|---|
| Units (one pair setup on ONE instrument and ONE bar size) | **79,977** |
| Pair setups | 1,363 pairs of (signal entry of indicator B, direction entry of a different indicator A); 1,509 setups, because a signal entry of B with own levels is listed once with the standard exit and once with its own levels |
| Charts | 53 daily charts of group A (28 forex pairs, 14 indices, 10 commodities and metals, 1 crypto), long-history track: the charts of the first daily list |
| Setups per chart | 1,509 on every chart |
| Unit list | `research/p3_exact/lists/units_PX01-AA-D1-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `75a0372cf48a89085146f883e230dc392d912d81ace5b2187b60ba1932bb0c45` |
| Made by | `python -m research.p3_exact.make_level --level pairs --group A --tf D1 --track long --addendum-id PX01-AA-D1-LONG --out <dir>`, twice, at commit `c45e323` (the engine's code is that of commit `2111a2c`), same SHA-256 both times |
| Indicator copies | 21, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random entries per unit (D-161: the same number as every earlier list) |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 79,977 units |

Sides: 75,790 units trade both sides; 4,187 units buy only (ML Neural Network Engine as the signal or as the filter has
a buy side only).
Not used as the signal B (no signal entry): S&R Logistic Regression. Not used as the filter A (no direction entry): Pattern Scanner AI, S&R Logistic Regression.
Zone events are not used in this level (D-161). The companion text `library/exact/PX01-AA-D1-LONG_list.md` (written by the
list maker) names every listed and every not-listed entry of every indicator with the reason.

Units by the signal indicator B:

| signal indicator B (copy) | units | standard exit | own levels |
|---|---|---|---|
| AI Neural Trend (`ai_neural_trend`) | 1,643 | 1,643 | 0 |
| AI-SuperTrend KNN (`ai_st_knn`) | 3,286 | 3,286 | 0 |
| AlphaTrend (`alphatrend`) | 5,088 | 5,088 | 0 |
| Chandelier Exit (`chandelier`) | 3,392 | 1,696 | 1,696 |
| CM Sling Shot System (`cm_slingshot`) | 3,392 | 3,392 | 0 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 3,392 | 3,392 | 0 |
| Hull Suite (`hull_suite`) | 1,696 | 1,696 | 0 |
| ICT Turtle Soup (`ict_turtle`) | 6,148 | 3,074 | 3,074 |
| ICT Unicorn (`ict_unicorn`) | 6,572 | 3,286 | 3,286 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 1,696 | 1,696 | 0 |
| ML Neural Network Engine (`ml_nn_engine`) | 1,696 | 1,696 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 3,286 | 3,286 | 0 |
| Optimized Trend Tracker, OTT (`ott`) | 4,770 | 4,770 | 0 |
| Pattern Scanner AI (`pattern_scan`) | 17,490 | 8,745 | 8,745 |
| Pivot Point SuperTrend (`pivot_st`) | 1,696 | 1,696 | 0 |
| Pro Scalper AI (`pro_scalper`) | 3,180 | 3,180 | 0 |
| SuperTrend (`supertrend`) | 1,696 | 1,696 | 0 |
| TMA Overlay (`tma_overlay`) | 3,392 | 3,392 | 0 |
| UT Bot (`ut_bot`) | 3,286 | 1,643 | 1,643 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 3,180 | 3,180 | 0 |
| **total** | **79,977** | 61,533 | 18,444 |

Units by the filter indicator A:

| filter indicator A (copy) | units |
|---|---|
| AI Neural Trend (`ai_neural_trend`) | 4,982 |
| AI-SuperTrend KNN (`ai_st_knn`) | 4,876 |
| AlphaTrend (`alphatrend`) | 2,385 |
| Chandelier Exit (`chandelier`) | 2,438 |
| CM Sling Shot System (`cm_slingshot`) | 2,438 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 2,438 |
| Hull Suite (`hull_suite`) | 2,491 |
| ICT Turtle Soup (`ict_turtle`) | 9,328 |
| ICT Unicorn (`ict_unicorn`) | 4,664 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 2,491 |
| ML Neural Network Engine (`ml_nn_engine`) | 2,491 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 4,876 |
| Optimized Trend Tracker, OTT (`ott`) | 7,155 |
| Pivot Point SuperTrend (`pivot_st`) | 2,491 |
| Pro Scalper AI (`pro_scalper`) | 7,314 |
| SuperTrend (`supertrend`) | 2,491 |
| TMA Overlay (`tma_overlay`) | 2,438 |
| UT Bot (`ut_bot`) | 4,876 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 7,314 |

## 2. The owner's definitions, in his words

- Design (D-130, his steps as logged): step 4 each indicator alone; step 5 every ordered pair, "A direction + B signal AND
  B direction + A signal"; no pair is skipped because of a result in step 4.
- Entry: "Entry open of the next candle after the signal-no! open on same candle close after the signal painted." (O-201)
- Unit: "that strategy can work just on one specific ticker and thats perfectly fine because we need to make it work
  perfectly on one time frame and one ticker" (O-182).
- Pass rule: each period alone shows profit after costs, at least 60 trades (30 on daily candles) and a strength score
  of at least 2 (the lead's sentence; his words on the three conditions, O-183: "every statistics. more precise, the
  better."; his question on it, O-207: "this is applied for all those milions of combinations tight?", answered yes).
- Luck: "With this many tests, some will look good by luck. Every result is shown next to the number expected by
  luck.-if it'll be approved accross multiple times or years then its not luck" (O-201).
- Learning candles: "those learniing bars are not counted to statistics."; "those warm up bars cant be counted to
  statistics."; volume: "you need to do 1:1 with pepperstone volume" (O-183).
- Copies: "focus on indicator logic and how they apply it on candles, same logic will be used on candles in pepperstone"
  (O-199); "always verify logic" (O-200). The copies are NOT compared with the chart platform (O-196 to O-199).
- What to run: "singles, doubles, multiple indicators, combinations, different timeframes, different tickers, different
  functions(direction, buy\sell signals etc) for different indicators." (O-202).

## 3. Values that are MINE, not the owner's (he has not confirmed them; a result of this list is a result of these values)

1. Stop of the standard exit: 1.5 x ATR(14) of the signal candle, measured from the fill; it can first be hit on the
   next candle. No target, no time limit.
2. The filter: a buy mark of B opens a trade only if A's state is +1 at that candle's close; a sell mark only if it is
   -1. A's state is read at the same close (no later candle).
3. The opposite mark of B closes an open trade at its close whether or not A agrees; it opens the opposite trade only if
   A agrees. A mark of B in the direction of the open trade is ignored.
4. A change of A's state during a trade does NOT close the trade. Only B's opposite mark, the stop (and B's own target,
   trailing line or exit mark in the frame with own levels) end it.
5. A candle that carries BOTH a buy and a sell mark of B is a candle with no mark of B: no entry and no exit by mark on
   that candle; the stop still acts. (ML Neural Network Engine as B has a buy mark only; the rule does not arise.)
6. Direction entries of A that are "the same as" a signal entry of A (and were therefore not listed twice in the level
   of each indicator alone) are valid filters here; every direction entry of the roles inventory is used. A and B are
   always different indicators.
7. Warm-up of a unit = the later of the two indicators' warm-ups; events up to and including that candle are discarded.
8. Own levels of B (frame OWN, D-150 a, b), as in the level of each indicator alone. A missing or wrong-side own level at
   a signal means no entry.
9. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time.
10. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
    the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
11. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
12. Luck estimate (D-153 point 1): per unit 1,000 sets of random entries after the warm-up with the unit's own number of
    buys and sells per zone, stop distances drawn from the unit's own distances in ATR, holding times drawn from the
    unit's trades that ended by a signal (from all its trades when none did). Per zone the COUNTED share of sets that
    pass the zone, (sets that pass + 1) / (sets + 2), 0 where the unit itself has too few trades in the zone; the product
    over the three zones; the sum over the list = "expected by luck", shown first. The bell-shape number (D-146) and the
    two older measures are printed beside it. Assumes independent zones.
13. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
14. This list holds the long-history instruments only (D-153 point 2). Minimum trades per zone on daily candles: 30.
15. Of the exit frames of D-145 only the standard frame and B's own levels are in this list; the other frames need the
    next round of the engine.

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 194 passed (lead's run, 2026-12-07, commit `2111a2c`), among them the
  tests of the pairs level (`research/tests/test_p3_exact_pairs.py`). The pairs rules of the engine (filter, opposite
  mark, candle with both marks) were read by the lead line by line before they were taken into the main copy.
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result):
  79,977 units, 0 with an error, 65.4 s; zone-1 candles per chart: fewest 773, median 3,145, most 8,906;
  1,493 units had an own level missing at one or more marks (no entry there, as value 8 says); 0 units have one or
  more candles with both marks of B after the warm-up (0 such candles in all; value 5).
- No direction entry is dropped as "the same as" a signal entry in this level (rehearsal file of such rows: 0 rows).
- Pattern Scanner AI, zone-1 candles of the 53 charts: candles with a bull pattern 1,896, of them with more than one bull pattern 314; candles with a bear pattern 1,955, of them with more than one 319 (counts only; one candle gives one entry).
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- The level of each indicator alone classified 0 units on daily candles (3,816, P3-0201), 4-hour candles (3,010 and 700,
  P3-0208, P3-0212) and 1-hour candles (2,870 and 210, P3-0214, P3-0213); the one-sided level on daily candles 0 of 3,816
  buys-only and 0 of 3,710 sells-only units (P3-0219, P3-0220). This level is part of the owner's design from the start (D-130); no pair was chosen or left
  out because of a result: every ordered pair of a signal entry and a direction entry of two different indicators is
  listed.
- What is already known of these rules: every signal entry of B was run alone in the first daily list (P3-0201) with
  the same exit; a pair unit takes a filtered version of those trades (not exactly a subset: after a mark that A
  blocked the unit is flat, and a later mark of B can open a trade that B alone would have ignored). No result of any
  pair was computed or looked at.
- 6,359 units had no entry mark after the warm-up on zone-1 candles in the rehearsal; they are listed and counted and
  cannot pass.
- With a filter a unit trades less than B alone; on daily candles units with fewer than 30 trades in a zone cannot pass
  that zone.
- A trade that is open across a hole in the history, or through a price jump, can show a result of tens or hundreds of
  R. Such trades are counted as the rules say (I-062); the description after the run shows the averages with and without
  results of 20 R and more.
- Label of every result table: "copy not compared with the chart platform". Platform functions compared and
  identical, compared and different, and not compared: run log I-057 (highest / lowest, linear regression, pivot
  high / low, crossings, bars-since, SuperTrend line values, MACD and Heikin-Ashi are NOT compared; the Hull average of
  length 14, used by AI Neural Trend, differs and is not settled).
- A fill at the candle's close is the owner's rule; beside every result stand the mean distance of the next candle's
  open from that close (in R) and the share of entries whose next candle does not open at the close time (weekends).
- The per-trade file of this list is large; it is kept outside the public repository with its SHA-256 in the log
  (D-145 n), as for the earlier lists.
- All of this is in-sample for zones 1 to 3 together. A classified unit is not a candidate: it goes on to the next
  levels and, at the end, to the sealed period on the owner's computer.
- Nothing in sections 1 to 3 is changed after the results are seen. If nothing classifies, that is reported as it is,
  followed by a logged audit of the logic (O-204, O-205).
