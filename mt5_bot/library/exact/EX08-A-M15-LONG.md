# Exact-indicator track, frozen list EX08-A-M15-LONG

Each indicator alone, main markets (group A), 15-minute candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge. don.t stop till
you find edge" (D-159: the lists go on one after the other; no rule is loosened; an edge is not promised), and O-229: "dont run
just daily candles but also on 15m,1h and 4h and find the edge on one of those" (D-163).

## 1. What is run

| | |
|---|---|
| Units (one setup on ONE instrument and ONE bar size) | **2,574** |
| Charts | 39 fifteen-minute charts of group A, long-history track (28 forex pairs, 2 gold pairs, 7 indices, crude oil, BTCUSD) |
| Setups per chart | 66 on every chart |
| Unit list | `research/p3_exact/lists/units_EX08-A-M15-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `745d464145801089a3de5dbe8afaaedf025498c92fcb868a1d295e7d08f597e7` |
| Made by | `python -m research.p3_exact.make_level --level alone --group A --tf M15 --track long --addendum-id EX08-A-M15-LONG --out <dir>`, at commit `6833817` |
| Indicator copies | 20, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random entries per unit |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 2,574 units |

Units by role: signal 1,755 (of them 390 with the indicator's own levels), direction 663, zone 156.
Not listed, no first-period history on 15-minute candles (run log D-034): AUS200, GER40, US500. Not listed because
the plan's cost test of the candle size is not met (PLAN section 5; on 15-minute candles the test of 1-hour candles
applies, together with a 15-minute bars file): BTCAUD, BTCEUR, Copper, ETHEUR, ETHGBP, EUSTX50, Soybeans, Wheat, XAUEUR. The companion text `library/exact/EX08-A-M15-LONG_list.md` (written by the list maker) names every listed
and every not-listed entry of every indicator with the reason, the warm-up bars and the charts.

| indicator (copy) | units | signal, standard exit | signal, own levels | direction | zone |
|---|---|---|---|---|---|
| AI Neural Trend (`ai_neural_trend`) | 78 | 39 | 0 | 39 | 0 |
| AI-SuperTrend KNN (`ai_st_knn`) | 78 | 78 | 0 | 0 | 0 |
| AlphaTrend (`alphatrend`) | 195 | 117 | 0 | 39 | 39 |
| Chandelier Exit (`chandelier`) | 78 | 39 | 39 | 0 | 0 |
| CM Sling Shot System (`cm_slingshot`) | 117 | 78 | 0 | 39 | 0 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 117 | 78 | 0 | 39 | 0 |
| Hull Suite (`hull_suite`) | 39 | 39 | 0 | 0 | 0 |
| ICT Turtle Soup (`ict_turtle`) | 156 | 39 | 39 | 78 | 0 |
| ICT Unicorn (`ict_unicorn`) | 234 | 78 | 78 | 78 | 0 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 39 | 39 | 0 | 0 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 117 | 78 | 0 | 39 | 0 |
| Optimized Trend Tracker, OTT (`ott`) | 234 | 117 | 0 | 117 | 0 |
| Pattern Scanner AI (`pattern_scan`) | 390 | 195 | 195 | 0 | 0 |
| Pivot Point SuperTrend (`pivot_st`) | 39 | 39 | 0 | 0 | 0 |
| Pro Scalper AI (`pro_scalper`) | 195 | 78 | 0 | 117 | 0 |
| S&R Logistic Regression (`sr_logreg`) | 117 | 0 | 0 | 0 | 117 |
| SuperTrend (`supertrend`) | 39 | 39 | 0 | 0 | 0 |
| TMA Overlay (`tma_overlay`) | 117 | 78 | 0 | 39 | 0 |
| UT Bot (`ut_bot`) | 78 | 39 | 39 | 0 | 0 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 117 | 78 | 0 | 39 | 0 |
| **total** | **2,574** | 1,365 | 390 | 663 | 156 |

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
7. ML Neural Network Engine is for daily candles only and is not in this list. ICT Turtle Soup on 15-minute candles with
   its published range (60 minutes) only. ICT indicators start their window at the first candle on which
   they are ready.
8. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time. On 15-minute candles the spread
   of the close time follows the hour-of-week rule of 1-hour candles (I-058, fixed and reviewed before this list).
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
13. This list holds the long-history instruments only. The recent-history instruments form their own 15-minute list
    EX09-A-M15-RECENT (D-153 point 2). Minimum trades per zone on 15-minute candles: 60 (PLAN section 11).
14. Of the exit frames of D-145 only the standard frame and the indicators' own levels are in this list, as in the
    earlier lists; the other frames need the next round of the engine.

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 323 passed (lead's run, 2026-12-08, commit `aa07b59`). The engine code
  changed after the 1-hour lists were frozen: round six (more exit frames, pullback entry, structure exit, pairs with a
  filter on larger candles; none of them is used by this list) was taken into the main copy at commit `80a6677` after
  the lead's review and an A/B check on zone-1 candles: five earlier lists gave the same trades as with the old code
  (EX01, EX02, EX06, EX04, EX05), and EX04 and EX05 also the same zone rows and the same random comparison.
  Commit `295d56c` corrects two lines of the run's summary text only (run log I-065). The
  code changed again: round seven (merge commit `aa07b59`, I-066) changes how arrays are held in memory, not what is
  computed (window sums in blocks, a bounded cache of event arrays, trades kept compressed); the lead's checks: EX09 on
  zone-1 candles gave the same trades, zone rows, unit rows and random comparison as the old code, and the rehearsal
  of the 1-hour pairs list (58,630 units) the same file. The rehearsal below ran on the code of round seven in three
  parts of 13 charts each (one process for the whole list was stopped by the out-of-memory killer; the seconds are
  the sum of the three parts), the "same as" check also on the code of round seven.
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result):
  2,574 units, 0 with an error, 18,288.9 s; zone-1 candles per chart: fewest 21,509, median 286,434, most 494,852;
  39 units had an own level missing at one or more marks (no entry there, as value 5 says).
- "Same as" pairs (a direction entry not listed because it equals a listed signal entry): 13 pairs, checked by the lead
  on every chart of this list, zone-1 candles: 39 charts x 13 pairs = 507 comparisons, 0 not the same.
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- The lists run so far classified none. Each indicator alone: daily 0 of 3,816 (P3-0201), 4-hour 0 of 3,010
  (P3-0208), 1-hour 0 of 2,870 (P3-0214), 4-hour recent history 0 of 700 (P3-0212), 1-hour recent history 0 of 210
  (P3-0213), 15-minute recent history 0 of 198 (P3-0232); one side only on daily candles: buys 0 of 3,816 (P3-0219),
  sells 0 of 3,710 (P3-0220); the daily pairs list (each signal entry with another indicator's direction as filter)
  0 of 79,977 (P3-0229). Described against their own random comparisons, no list stood clearly above its random
  entries in all three periods (the daily pairs list: P3-0233; the recent 15-minute list: P3-0236). On the recent
  15-minute list the pooled mean result after costs was between -0.12 and -0.25 R per trade for buys and for sells in
  every period (P3-0236). The 4-hour pairs list is running (P3-0237, D-169); its result is not known when this text
  is frozen. This list asks the same question on 15-minute candles of the long-history instruments (O-229).
  Nothing in its rules was changed because of those results.
- On 15-minute candles the stop (1.5 x ATR(14)) is small against the spread and the commission, so the costs take a
  larger share of a trade, counted in R, than on larger candles. Stated, not corrected.
- Seen in P3-0208 and stated here so that it is not a surprise: a trade that is open across a hole in the history, or
  through a price jump, can show a result of hundreds of R (BTCUSD 2016 to 2017, EURCHF January 2015). Such trades are
  counted as the rules say; they move a unit's average, hardly its strength score. The description after the run
  shows the averages with and without results of 20 R and more.
- Label of every result table: "copy not compared with the chart platform". Platform functions compared and
  identical, compared and different, and not compared: run log I-057 (highest / lowest, linear regression, pivot
  high / low, crossings, bars-since, SuperTrend line values, MACD and Heikin-Ashi are NOT compared; the Hull average of
  length 14, used by AI Neural Trend, differs and is not settled).
- In the rehearsal every unit had at least one entry mark after the warm-up on zone-1 candles.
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
