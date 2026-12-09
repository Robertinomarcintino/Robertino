# Exact-indicator track, frozen list PX04-AA-M15-LONG

PAIRS of indicators (one indicator's direction as the filter of another indicator's signal), main markets (group A), 15-minute
candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge. don.t stop till
you find edge" (D-159), and O-229: "dont run just daily candles but also on 15m,1h and 4h and find the edge on one of
those" (D-163). The pairs level is step 5 of the owner's design (D-130); its place in the order is D-163 point 3. The rules
are those of the daily pairs list PX01-AA-D1-LONG; only the candle size differs.

## 1. What is run

| | |
|---|---|
| Units (one pair setup on ONE instrument and ONE bar size) | **50,232** |
| Pair setups | 997 pairs of (signal entry of indicator B, direction entry of a different indicator A) on every chart; 1,288 setups, because the 291 pairs whose B has own levels are listed once with the standard exit and once with its own levels |
| Charts | 39 fifteen-minute charts of group A, long-history track: the charts of the 15-minute list of each indicator alone (EX08) |
| Setups per chart | 1,288 on every chart |
| Unit list | `research/p3_exact/lists/units_PX04-AA-M15-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `01fc985117f4de30751f6d240cf048ad1c4b956b726ce0ae9d444be1c6164a54` |
| Made by | `python -m research.p3_exact.make_level --level pairs --group A --tf M15 --track long --addendum-id PX04-AA-M15-LONG --out <dir>`, at commit `6833817` (the engine's code is that of commit `2111a2c`) |
| Indicator copies | 20 (ML Neural Network Engine is for daily candles only), `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 200 sets of random entries per unit (D-165, fixed before this list was frozen and before any pairs result: the sets take most of the compute; they do not enter the pass rule; the counted share per zone is (passing sets + 1) / 202) |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 50,232 units |

Sides: all 50,232 units trade both sides.
ICT Turtle Soup on 15-minute candles with its published range (60 minutes) only, each range its own entry (as signal B or as filter A).
Not used as the signal B (no signal entry): S&R Logistic Regression. Not used as the filter A (no direction entry): Pattern Scanner AI, S&R Logistic Regression.
Zone events are not used in this level (D-161). The companion text `library/exact/PX04-AA-M15-LONG_list.md` (written by the
list maker) names every listed and every not-listed entry of every indicator with the reason.

Units by the signal indicator B:

| signal indicator B (copy) | units | standard exit | own levels |
|---|---|---|---|
| AI Neural Trend (`ai_neural_trend`) | 1,092 | 1,092 | 0 |
| AI-SuperTrend KNN (`ai_st_knn`) | 2,184 | 2,184 | 0 |
| AlphaTrend (`alphatrend`) | 3,393 | 3,393 | 0 |
| Chandelier Exit (`chandelier`) | 2,262 | 1,131 | 1,131 |
| CM Sling Shot System (`cm_slingshot`) | 2,262 | 2,262 | 0 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 2,262 | 2,262 | 0 |
| Hull Suite (`hull_suite`) | 1,131 | 1,131 | 0 |
| ICT Turtle Soup (`ict_turtle`) | 2,184 | 1,092 | 1,092 |
| ICT Unicorn (`ict_unicorn`) | 4,368 | 2,184 | 2,184 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 1,131 | 1,131 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 2,184 | 2,184 | 0 |
| Optimized Trend Tracker, OTT (`ott`) | 3,159 | 3,159 | 0 |
| Pattern Scanner AI (`pattern_scan`) | 11,700 | 5,850 | 5,850 |
| Pivot Point SuperTrend (`pivot_st`) | 1,131 | 1,131 | 0 |
| Pro Scalper AI (`pro_scalper`) | 2,106 | 2,106 | 0 |
| SuperTrend (`supertrend`) | 1,131 | 1,131 | 0 |
| TMA Overlay (`tma_overlay`) | 2,262 | 2,262 | 0 |
| UT Bot (`ut_bot`) | 2,184 | 1,092 | 1,092 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 2,106 | 2,106 | 0 |
| **total** | **50,232** | 38,883 | 11,349 |

Units by the filter indicator A:

| filter indicator A (copy) | units |
|---|---|
| AI Neural Trend (`ai_neural_trend`) | 3,432 |
| AI-SuperTrend KNN (`ai_st_knn`) | 3,354 |
| AlphaTrend (`alphatrend`) | 1,638 |
| Chandelier Exit (`chandelier`) | 1,677 |
| CM Sling Shot System (`cm_slingshot`) | 1,677 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 1,677 |
| Hull Suite (`hull_suite`) | 1,716 |
| ICT Turtle Soup (`ict_turtle`) | 3,354 |
| ICT Unicorn (`ict_unicorn`) | 3,198 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 1,716 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 3,354 |
| Optimized Trend Tracker, OTT (`ott`) | 4,914 |
| Pivot Point SuperTrend (`pivot_st`) | 1,716 |
| Pro Scalper AI (`pro_scalper`) | 5,031 |
| SuperTrend (`supertrend`) | 1,716 |
| TMA Overlay (`tma_overlay`) | 1,677 |
| UT Bot (`ut_bot`) | 3,354 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 5,031 |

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
   that candle; the stop still acts.
6. Direction entries of A that are "the same as" a signal entry of A (and were therefore not listed twice in the level
   of each indicator alone) are valid filters here; every direction entry of the roles inventory is used. A and B are
   always different indicators.
7. Warm-up of a unit = the later of the two indicators' warm-ups; events up to and including that candle are discarded.
8. Own levels of B (frame OWN, D-150 a, b), as in the level of each indicator alone. A missing or wrong-side own level at
   a signal means no entry.
9. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time. On 15-minute candles the spread
   of the close time follows the hour-of-week rule of 1-hour candles (I-058).
10. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
    the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
11. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
12. Luck estimate (D-153 point 1): per unit 200 sets of random entries after the warm-up with the unit's own number of
    buys and sells per zone, stop distances drawn from the unit's own distances in ATR, holding times drawn from the
    unit's trades that ended by a signal (from all its trades when none did). Per zone the COUNTED share of sets that
    pass the zone, (sets that pass + 1) / (sets + 2), 0 where the unit itself has too few trades in the zone; the product
    over the three zones; the sum over the list = "expected by luck", shown first. The bell-shape number (D-146) and the
    two older measures are printed beside it. Assumes independent zones.
13. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
14. This list holds the long-history instruments only (D-153 point 2). Minimum trades per zone on 15-minute candles: 60.
15. Of the exit frames of D-145 only the standard frame and B's own levels are in this list; the other frames need the
    next round of the engine.

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 328 passed (lead's run, 2026-12-09, commit `c8a93ac`), among them the
  tests of the pairs level (`research/tests/test_p3_exact_pairs.py`). The pairs rules of the engine (filter, opposite
  mark, candle with both marks) were read by the lead line by line before they were taken into the main copy. The engine
  code changed after the daily pairs list PX01 was frozen: round six (more exit frames, pullback entry, structure exit,
  pairs with a filter on larger candles; none of them is used by this list) was taken into the main copy at commit
  `80a6677` after the lead's review and an A/B check on zone-1 candles: five earlier lists gave the same trades as with
  the old code (EX01, EX02, EX06, EX04, EX05), and EX04 and EX05 also the same zone rows and the same random comparison.
  Commit `295d56c` corrects two lines of the run's summary text only (run log I-065). Round seven (merge commit
  `aa07b59`, I-066) changes how arrays are held in memory, not what is computed: window sums in blocks, a bounded cache
  of event arrays, trades kept compressed; the lead's checks: EX09 on zone-1 candles gave the same trades, zone rows,
  unit rows and random comparison as the old code, the rehearsal of PX03 (58,630 units) the same file, and the 4-hour
  pairs list (61,490 units) the same part files and tables in its full run on round seven (P3-0237) as in its stopped
  run on the old code (P3-0234, D-169). The rehearsal below ran on the code of round seven (the earlier attempts on the
  old code were stopped by the out-of-memory killer).
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result):
  50,232 units, 0 with an error, 2148.9 s; zone-1 candles per chart: fewest 21,509, median 286,434, most 494,852;
  1,092 units had an own level missing at one or more marks (no entry there, as value 8 says); 0 units have one or
  more candles with both marks of B after the warm-up (0 such candles in all; value 5).
- No direction entry is dropped as "the same as" a signal entry in this level (rehearsal file of such rows: 0 rows).
- Pattern Scanner AI, zone-1 candles of the 39 charts: candles with a bull pattern 109,352, of them with more than one
  bull pattern 21,142; candles with a bear pattern 108,649, of them with more than one 21,220 (counts only; one candle
  gives one entry).
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- The level of each indicator alone classified 0 units on daily candles (3,816, P3-0201), 4-hour candles (3,010 and 700,
  P3-0208, P3-0212), 1-hour candles (2,870 and 210, P3-0214, P3-0213) and 15-minute candles of the recent-history
  instruments (198, P3-0232); the one-sided level on daily candles 0 of 3,816 buys-only and 0 of 3,710 sells-only units
  (P3-0219, P3-0220). The daily pairs list classified 0 of 79,977 units (P3-0229; expected by luck 0.064); described
  against its own random entries, fewer of its setups passed each period than random entries would (P3-0233). The 4-hour
  pairs list classified 0 of 61,490 units (P3-0237; expected by luck 0.018); described against its own random entries,
  its setups passed the first period a little more often than random entries would (286 zone passes against 261.4 by
  luck) and the second and third periods less often (142 against 236.3, 127 against 220.7) (P3-0239). The 1-hour pairs
  list classified 0 of 58,630 units (P3-0240; expected by luck 0.044); its description against its own random entries
  and its logic audit are not finished when this text is frozen. The 15-minute list of each indicator alone on the
  long-history instruments (EX08) is running (P3-0238); its result is not known when this text is frozen. This level is
  part of the owner's design from the start (D-130); no pair was chosen or left out because of a result: every ordered
  pair of a signal entry and a direction entry of two different indicators is listed.
- What is already known of these rules: every signal entry of B is being run alone on 15-minute candles with the same
  exit (list EX08, run P3-0238, not finished when this text is frozen; no result of it is used here); a pair unit takes
  a filtered version of those trades (not exactly a subset: after a mark that A blocked the unit is flat, and a later
  mark of B can open a trade that B alone would have ignored). No result of any pair was computed or looked at.
- 0 units had no entry mark after the warm-up on zone-1 candles in the rehearsal; they are listed and counted and
  cannot pass.
- With a filter a unit trades less than B alone; on 15-minute candles units with fewer than 60 trades in a zone cannot pass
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
