# Exact-indicator track, frozen list EX02-A-H4-LONG

Each indicator alone, main markets (group A), 4-hour candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge."

## 1. What is run

| | |
|---|---|
| Units (one setup on ONE instrument and ONE bar size) | **3,010** |
| Charts | 43 four-hour charts of group A, long-history track (28 forex pairs, 3 gold pairs, 10 indices, crude oil, BTCUSD) |
| Setups per chart | 70 on every chart |
| Unit list | `research/p3_exact/lists/units_EX02-A-H4-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `3d02e3a03c12f91f4d9580a6a3db8192dfb125994c76d1dd09479e048fe454c1` |
| Made by | `python -m research.p3_exact.make_level --level alone --group A --tf H4 --track long --addendum-id EX02-A-H4-LONG --out <dir>` at commit `3e182a0` and again twice at commit `d5bb200f0ddc98ed820489e719c047c2759467e5` (same SHA-256 every time) |
| Indicator copies | 20, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random entries per unit |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 3,010 units |

Units by role: signal 2,021 (of them 473 with the indicator's own levels), direction 817, zone 172.
Not listed, no first-period history on 4-hour candles (run log D-034): BTCAUD, BTCEUR, Copper, ETHEUR, ETHGBP, Soybeans,
US500, Wheat. The companion text `library/exact/EX02-A-H4-LONG_list.md` (written by the list maker) names every listed
and every not-listed entry of every indicator with the reason, the warm-up bars and the charts.

| indicator (copy) | units | signal, standard exit | signal, own levels | direction | zone |
|---|---|---|---|---|---|
| AI Neural Trend (`ai_neural_trend`) | 86 | 43 | 0 | 43 | 0 |
| AI-SuperTrend KNN (`ai_st_knn`) | 86 | 86 | 0 | 0 | 0 |
| AlphaTrend (`alphatrend`) | 215 | 129 | 0 | 43 | 43 |
| Chandelier Exit (`chandelier`) | 86 | 43 | 43 | 0 | 0 |
| CM Sling Shot System (`cm_slingshot`) | 129 | 86 | 0 | 43 | 0 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 129 | 86 | 0 | 43 | 0 |
| Hull Suite (`hull_suite`) | 43 | 43 | 0 | 0 | 0 |
| ICT Turtle Soup (`ict_turtle`) | 344 | 86 | 86 | 172 | 0 |
| ICT Unicorn (`ict_unicorn`) | 258 | 86 | 86 | 86 | 0 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 43 | 43 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 129 | 86 | 0 | 43 | 0 |
| Optimized Trend Tracker, OTT (`ott`) | 258 | 129 | 0 | 129 | 0 |
| Pattern Scanner AI (`pattern_scan`) | 430 | 215 | 215 | 0 | 0 |
| Pivot Point SuperTrend (`pivot_st`) | 43 | 43 | 0 | 0 | 0 |
| Pro Scalper AI (`pro_scalper`) | 215 | 86 | 0 | 129 | 0 |
| S&R Logistic Regression (`sr_logreg`) | 129 | 0 | 0 | 0 | 129 |
| SuperTrend (`supertrend`) | 43 | 43 | 0 | 0 | 0 |
| TMA Overlay (`tma_overlay`) | 129 | 86 | 0 | 43 | 0 |
| UT Bot (`ut_bot`) | 86 | 43 | 43 | 0 | 0 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 129 | 86 | 0 | 43 | 0 |
| **total** | **3,010** | 1,548 | 473 | 817 | 172 |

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

## 3. Values that are MINE, not the owner's (he has not confirmed them; a result of this list is a result of these values)

1. Stop of the standard exit: 1.5 x ATR(14) of the signal candle, measured from the fill; it can first be hit on the
   next candle. No target, no time limit.
2. The opposite signal closes the trade at its candle's close and opens the opposite trade at the same close. A signal
   in the direction of the open trade is ignored. A buy and a sell mark on the same candle are both ignored. After a
   stop the setup waits for the next new signal.
3. Direction setups: a flip of the state opens (+1 buy, -1 sell); the trade also closes at a close when the state is no
   longer +1 (buy) / -1 (sell).
4. Zone setups (S&R Logistic Regression: all four events, the two retests, the two breaks; AlphaTrend: candle above /
   below the line): the reading of the events as buy / sell is mine (D-134 d, D-150 i).
5. Own levels (frame OWN, D-150 a, b): Chandelier Exit and UT Bot with their own trailing line as the stop (moved only
   in the trade's favour); Pattern Scanner, ICT Turtle Soup, ICT Unicorn with their own fixed stop and target (Pattern
   Scanner: the adjusted stop and the first target). A missing or wrong-side own level at a signal means no entry.
6. Lasting (latched) signal entries are not listed; entries paired by name and derived first-bar entries are listed
   (D-150 c, d). A direction entry that gives bar for bar the same marks as a listed signal entry is not listed twice
   (section 6).
7. ML Neural Network Engine is for daily candles only and is not in this list. ICT Turtle Soup on 4-hour candles with
   the daily and the weekly range, each its own setup. ICT indicators start their window at the first candle on which
   they are ready.
8. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time.
9. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
   the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
10. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
11. Luck estimate (D-153 point 1, decided after the first list and before this one): per unit 1,000 sets of random entries
    after the warm-up with the unit's own number of buys and sells per zone, stop distances drawn from the unit's own
    distances in ATR, holding times drawn from the unit's trades that ended by a signal (from all its trades when none
    did). Per zone the COUNTED share of sets that pass the zone, (sets that pass + 1) / (sets + 2), 0 where the unit
    itself has too few trades in the zone; the product over the three zones; the sum over the list = "expected by
    luck", shown first. The bell-shape number of the first list (D-146) and the two older measures are printed beside
    it. Assumes independent zones. For setups with own levels the random trades use the realised stop distances and
    holding times, not a rebuilt target or trailing line.
12. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
13. This list holds the long-history instruments only. The recent-history instruments form their own 4-hour list
    (D-153 point 2). Minimum trades per zone on 4-hour candles: 60 (PLAN section 11).
14. Of the exit frames of D-145 only the standard frame and the indicators' own levels are in this list, as in the
    first list; the other frames need the next round of the engine.

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 174 passed (lead's run, 2026-12-07, after today's changes).
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result):
  3,010 units, 0 with an error, 250.9 s; zone-1 candles per chart: fewest 1003, median 17883, most 31768; 43 units had an own
  level missing at one or more marks (no entry there, as value 5 says).
- "Same as" pairs (a direction entry not listed because it equals a listed signal entry): 13 pairs, checked by the lead
  on every chart of this list, zone-1 candles: 43 charts x 13 pairs = 559 comparisons, 0 not the same.
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- The first list (the same setups on daily candles, P3-0201) classified 0 of 3,816; described against its own random
  comparison (P3-0205) the setups were not told apart from random entries in zones 1 and 2 and were somewhat below
  them in zone 3. This list asks the same question on 4-hour candles; nothing in its rules was changed because of
  that result, except the luck number shown first (value 11), which was decided before this list was made.
- Label of every result table: "copy not compared with the chart platform". Platform functions compared and
  identical, compared and different, and not compared: run log I-057 (highest / lowest, linear regression, pivot
  high / low, crossings, bars-since, SuperTrend line values, MACD and Heikin-Ashi are NOT compared; the Hull average of
  length 14, used by AI Neural Trend, differs and is not settled).
- In the rehearsal 6 units had no entry mark after the warm-up on zone-1 candles (AI-SuperTrend KNN 6); they are listed and counted
  and cannot pass.
- A fill at the candle's close is the owner's rule; beside every result stand the mean distance of the next candle's
  open from that close (in R) and the share of entries whose next candle does not open at the close time.
- Financing uses today's swap table on old prices (I-027), reported beside the result for classified units.
- All of this is in-sample for zones 1 to 3 together. A classified unit is not a candidate: it goes on to the next
  levels and, at the end, to the sealed period on the owner's computer.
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
