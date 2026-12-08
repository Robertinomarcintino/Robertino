# Exact-indicator track, frozen list EX06-A-D1-LONG-BUYS

Each indicator alone, BUY SIDE ONLY, main markets (group A), daily candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge. don.t stop till
you find edge" (D-159: the lists go on one after the other; no rule is loosened; an edge is not promised). The one-sided
level was decided in run log D-153 point 4 and placed in the order of the lists by D-160 point 2.

## 1. What is run

| | |
|---|---|
| Units (one setup on ONE instrument and ONE bar size, one side) | **3,816** |
| Side | buys only: only a buy mark (or a flip of the state to +1) opens a trade; a sell mark (or a flip away from +1) closes an open buy at its candle's close and opens nothing |
| Charts | 53 daily charts of group A (28 forex pairs, 14 indices, 10 commodities and metals, 1 crypto), long-history track: the charts of the first daily list |
| Setups per chart | 72 on every chart |
| Unit list | `research/p3_exact/lists/units_EX06-A-D1-LONG-BUYS.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `b8189ff05191cd0cede40f460e76fdbc84be93c9cada1e6fa594967307698fb0` |
| Made by | `python -m research.p3_exact.make_level --level alone --group A --tf D1 --track long --sides long --addendum-id EX06-A-D1-LONG-BUYS --out <dir>`, three times, the last at commit `9efbe8e` (the engine's code is that of commit `2111a2c`), same SHA-256 every time |
| Indicator copies | 21, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random buys per unit (no random sells) |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 3,816 units |

Units by role: signal 2,544 (of them 583 with the indicator's own levels), direction 1,060, zone 212.
Not listed: none. Every setup of the first daily list has a buy event; the two setups of ML Neural Network Engine (106 units) buy only
in the first list too: their rules and trades are the same as there, and they are listed and counted again here.
The companion text `library/exact/EX06-A-D1-LONG-BUYS_list.md` (written by the list maker) names every listed and every not-listed entry
of every indicator with the reason, the warm-up bars and the charts.

| indicator (copy) | units | signal, standard exit | signal, own levels | direction | zone |
|---|---|---|---|---|---|
| AI Neural Trend (`ai_neural_trend`) | 106 | 53 | 0 | 53 | 0 |
| AI-SuperTrend KNN (`ai_st_knn`) | 106 | 106 | 0 | 0 | 0 |
| AlphaTrend (`alphatrend`) | 265 | 159 | 0 | 53 | 53 |
| Chandelier Exit (`chandelier`) | 106 | 53 | 53 | 0 | 0 |
| CM Sling Shot System (`cm_slingshot`) | 159 | 106 | 0 | 53 | 0 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 159 | 106 | 0 | 53 | 0 |
| Hull Suite (`hull_suite`) | 53 | 53 | 0 | 0 | 0 |
| ICT Turtle Soup (`ict_turtle`) | 424 | 106 | 106 | 212 | 0 |
| ICT Unicorn (`ict_unicorn`) | 318 | 106 | 106 | 106 | 0 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 53 | 53 | 0 | 0 | 0 |
| ML Neural Network Engine (`ml_nn_engine`) | 106 | 53 | 0 | 53 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 159 | 106 | 0 | 53 | 0 |
| Optimized Trend Tracker, OTT (`ott`) | 318 | 159 | 0 | 159 | 0 |
| Pattern Scanner AI (`pattern_scan`) | 530 | 265 | 265 | 0 | 0 |
| Pivot Point SuperTrend (`pivot_st`) | 53 | 53 | 0 | 0 | 0 |
| Pro Scalper AI (`pro_scalper`) | 265 | 106 | 0 | 159 | 0 |
| S&R Logistic Regression (`sr_logreg`) | 159 | 0 | 0 | 0 | 159 |
| SuperTrend (`supertrend`) | 53 | 53 | 0 | 0 | 0 |
| TMA Overlay (`tma_overlay`) | 159 | 106 | 0 | 53 | 0 |
| UT Bot (`ut_bot`) | 106 | 53 | 53 | 0 | 0 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 159 | 106 | 0 | 53 | 0 |
| **total** | **3,816** | 1,961 | 583 | 1,060 | 212 |

## 2. The owner's definitions, in his words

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
  functions(direction, buy\sell signals etc) for different indicators." (O-202). Exits are a tested dimension: "fixed
  stop, trailing stops, all different methods for exit, indicators as chandelier exit for stops with combinations etc."
  (O-203). "start with testing" (O-212).
- The owner has not said whether a setup may trade one side only; testing the buys alone as their own setups is the
  lead's reading of "buy\sell signals" in O-202 (D-153 point 4).

## 3. Values that are MINE, not the owner's (he has not confirmed them; a result of this list is a result of these values)

1. Stop of the standard exit: 1.5 x ATR(14) of the signal candle, measured from the fill; it can first be hit on the
   next candle. No target, no time limit.
2. One side only (D-153 point 4, D-160 point 2): only buy marks open trades. The sell mark closes an open buy
   at its candle's close and opens nothing. A buy mark while a buy is open is ignored. A buy and a sell mark on
   the same candle are both ignored. After a stop the setup waits for the next new buy mark.
3. Direction setups: a flip of the state to +1 opens a buy; the trade closes at a close when the state is no
   longer +1; a flip to -1 opens nothing.
4. Zone setups (S&R Logistic Regression: all four events, the two retests, the two breaks; AlphaTrend: candle above /
   below the line): the reading of the events as buy / sell is mine (D-134 d, D-150 i); only the buy events open.
5. Own levels (frame OWN, D-150 a, b): Chandelier Exit and UT Bot with their own trailing line as the stop (moved only
   in the trade's favour); Pattern Scanner, ICT Turtle Soup, ICT Unicorn with their own fixed stop and target (Pattern
   Scanner: the adjusted stop and the first target). A missing or wrong-side own level at a signal means no entry.
6. Lasting (latched) signal entries are not listed; entries paired by name and derived first-bar entries are listed
   (D-150 c, d). A direction entry that gives bar for bar the same marks as a listed signal entry is not listed twice
   (section 6).
7. ML Neural Network Engine: daily candles only; its two setups buy only (in the first list as well), and its signal
   setup also ends at the indicator's own exit mark. ICT Turtle Soup on daily candles with the weekly and the monthly
   range, each its own setup. ICT indicators start their window at the first candle on which they are ready.
8. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time.
9. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
   the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
10. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
11. Luck estimate (D-153 point 1): per unit 1,000 sets of random entries after the warm-up with the unit's own number of
    buys per zone and no sells, stop distances drawn from the unit's own distances in ATR, holding times drawn from
    the unit's trades that ended by a signal (from all its trades when none did). Per zone the COUNTED share of sets that
    pass the zone, (sets that pass + 1) / (sets + 2), 0 where the unit itself has too few trades in the zone; the product
    over the three zones; the sum over the list = "expected by luck", shown first. The bell-shape number (D-146) and the
    two older measures are printed beside it. Assumes independent zones. For setups with own levels the random trades
    use the realised stop distances and holding times, not a rebuilt target or trailing line. On an instrument that
    rose, random buys earn too, and a buys-only unit is judged against that (the same for sells on one that fell).
12. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
13. This list holds the long-history instruments only. The recent-history instruments are not tested on daily candles
    (D-153 point 2). Minimum trades per zone on daily candles: 30 (PLAN section 11).
14. Of the exit frames of D-145 only the standard frame and the indicators' own levels are in this list, as in the
    earlier lists; the other frames need the next round of the engine.
15. The unit ids are their own: the setup id is made from the rules and the side of the list, so no unit of this list
    has the id of a unit of the first daily list (checked: 0 ids in common).

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 194 passed (lead's run, 2026-12-07, commit `2111a2c`), among them the
  tests of the one-sided lists (`research/tests/test_p3_exact_sides.py`). The one-sided rule in the kernel was read by
  the lead line by line: the side that is switched off opens nothing (counted as "side not traded"); its mark still
  closes an open trade as in the lists of both sides.
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result):
  3,816 units, 0 with an error, 47.8 s; zone-1 candles per chart: fewest 773, median 3,145, most 8,906; 52 units had
  an own level missing at one or more marks (no entry there, as value 5 says).
- "Same as" pairs (a direction entry not listed because it equals a listed signal entry): 13 pairs, checked by the lead
  on every chart of this list, zone-1 candles: 53 charts x 13 pairs = 689 comparisons, 0 not the same.
- Every unit of this list has the rules of a unit of the first daily list with the other side switched off (checked by
  the lead on the two list files: 3,816 of 3,816).
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- WHAT IS ALREADY KNOWN. The first daily list (EX01, run P3-0201) ran the same rules with both sides. By the kernel's
  rule a buy-only unit takes the same buy trades as its setup with both sides (the sell mark closes the
  buy in both; only the sell trades are missing), so the trades of this list are expected to be the buy
  trades of P3-0201. What was seen of them before this text: pooled over all setups by zone and side (P3-0205: buys
  +0.009 / +0.060 / +0.055 R, sells -0.060 / -0.092 / -0.267 R per trade after costs) and the sign of the pooled buys and
  sells by instrument (run log D-153 point 4: it followed the market's direction). NO per-unit result of the buys
  alone (trades, mean, strength score, pass per zone) was computed or looked at.
- The one-sided level was chosen after that pooled description (D-153). Zones 1 to 3 are therefore in-sample for the
  choice of side as well as for everything else. A classified unit is not a candidate: it goes on to the next levels
  and, at the end, to the sealed period on the owner's computer.
- The 106 units of ML Neural Network Engine have the same rules as their units in the first list (they buy only
  there too), so their trades are already known as units of P3-0201 (none classified there). They are listed and
  counted again because the list maker lists every setup that has a buy event; counting them again makes N larger,
  not smaller.
- Extra audit after the run (besides the audit of P3-0204, which is run as after every list): the stored trades of this
  list are compared with the stored buy trades of P3-0201, unit for unit, in all three zones (both files are
  stored; no candle is read). Any difference is reported.
- On daily candles a buy-only unit has about half the trades of its setup with both sides; units with fewer than
  30 trades in a zone cannot pass that zone.
- A trade that is open across a hole in the history, or through a price jump, can show a result of tens or hundreds of
  R (seen in P3-0208 and P3-0212). Such trades are counted as the rules say (I-062); the description after the run shows
  the averages with and without results of 20 R and more.
- Label of every result table: "copy not compared with the chart platform". Platform functions compared and
  identical, compared and different, and not compared: run log I-057 (highest / lowest, linear regression, pivot
  high / low, crossings, bars-since, SuperTrend line values, MACD and Heikin-Ashi are NOT compared; the Hull average of
  length 14, used by AI Neural Trend, differs and is not settled).
- In the rehearsal 111 units had no buy mark after the warm-up on zone-1 candles (AI-SuperTrend KNN 50, ICT Unicorn 30, Pattern Scanner AI 24, ICT Turtle Soup 4, S&R Logistic Regression 2, TMA Overlay 1); they are listed and
  counted and cannot pass.
- A fill at the candle's close is the owner's rule; beside every result stand the mean distance of the next candle's
  open from that close (in R) and the share of entries whose next candle does not open at the close time (weekends).
- Financing uses today's swap table on old prices (I-027), reported beside the result for classified units.
- Nothing in sections 1 to 3 is changed after the results are seen. If nothing classifies, that is reported as it is,
  followed by a logged audit of the logic (O-204, O-205).

## 6. Entries not listed twice
- direction `ai_neural_trend: trend_dir` = signal `state flip (mark and alert)`
- direction `ai_st_knn: major_side` = signal `major (AI-confirmed) mark and alerts`
- direction `ai_st_knn: trend` = signal `SuperTrend flip circle`
- direction `chandelier: dir` = signal `state flip (circle mark and alert)`
- direction `hull_suite: hull_color` = signal `Hull lines cross (alerts only, no label mark)`
- direction `ml_adaptive_st: trend` = signal `trend shift (mark and alert)`
- direction `nw_rqk: cross_state` = signal `estimate crossing (smooth-colour mode)`
- direction `pivot_st: trend` = signal `state flip (alert; label shown by default)`
- direction `supertrend: trend` = signal `state flip (circle mark and alert)`
- direction `ut_bot: bar_state` = signal `buy / sell mark and alert`
- direction `ut_bot: pos` = signal `buy / sell mark and alert`
- direction `zlma_levels: box_side` = signal `zero-lag line crosses the EMA`
- direction `zlma_levels: ema_state` = signal `zero-lag line crosses the EMA`
