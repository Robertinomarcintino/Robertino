# Exact-indicator track, frozen list EX01-A-D1-LONG

Each indicator alone, main markets (group A), daily candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.

## 1. What is run

| | |
|---|---|
| Units (one setup on ONE instrument and ONE bar size) | **3,816** |
| Charts | 53 daily charts of group A (28 forex pairs, 14 indices, 10 commodities and metals, 1 crypto), long-history track |
| Setups per chart | 72 on every chart |
| Unit list | `research/p3_exact/lists/units_EX01-A-D1-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `4b941eabd92ee36d029e4270c64fd95ab6897f4a46ffd15bd71499aa401aac8b` |
| Made by | `python -m research.p3_exact.make_level --level alone --group A --tf D1 --track long --addendum-id EX01-A-D1-LONG --out <dir>` at commit `f9ee449ceb6a784bc20f9ee0109fae8055b9cfb3` (made twice, same SHA-256) |
| Indicator copies | 21, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random entries per unit |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 3,816 units |

Units by role: signal 2,544 (of them 583 with the indicator's own levels), direction 1,060, zone 212.
The companion text `library/exact/EX01-A-D1-LONG_list.md` (written by the list maker) names every listed and every
not-listed entry of every indicator with the reason, the warm-up bars and the charts.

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
7. ML Neural Network Engine: daily candles only; its two setups buy only, and its signal setup also ends at the
   indicator's own exit mark. ICT Turtle Soup on daily
   candles with the weekly and the monthly range, each its own setup. ICT indicators start their window at the first
   candle on which they are ready.
8. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time.
9. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
   the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
10. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
11. Luck estimate (D-146, D-139 k): per unit 1,000 sets of random entries after the warm-up with the unit's own number
    of buys and sells per zone, stop distances drawn from the unit's own distances in ATR, holding times drawn from the
    unit's trades that ended by a signal (from all its trades when none did); per zone the chance that such a set reaches a strength score of 2 (from the
    mean and spread of the sets' scores, spread not below 0.5; 0 where the unit itself has too few trades in the zone);
    the product over the three zones; the sum over the list = "expected by luck". Assumes bell-shaped scores and
    independent zones. For setups with own levels the random trades use the realised stop distances and holding times,
    not a rebuilt target or trailing line. The two older measures are printed beside it.
12. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
13. This list holds the long-history instruments only. The 20 daily charts of the recent-history track
    (BCHUSD, CA60, CN50, Cocoa, Coffee, Cotton, ETCUSD, ETHAUD, ETHUSD, LDSugar, LTCUSD, NatGas, SpotBrent, Sugar, VIX,
    XAGAUD, XAUCHF, XAUGBP, XAUJPY, XPDUSD) are NOT in it: their zone 2 is 2022-01-01 to 2022-11-30, about 235 daily
    candles, and the pass rule asks for 30 trades in it. They form their own list after the owner has seen this (D-151).

## 4. Checks done before freezing

- Engine tests `-k p3_exact`: 175 passed (lead's run, 2026-12-07); loader, lock and tester tests: 67 passed.
- Fill at the close of the signal candle: read line by line by the lead and checked against hand-worked trades
  (`research/tests/test_p3_exact_fill_at.py`).
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result):
  3,816 units, 0 with an error, 40.9 s; zone-1 candles per chart: fewest 773, median 3,145, most 8,906; 52 units had
  an own level missing at one or more marks (no entry there, as value 5 says).
- "Same as" pairs (a direction entry not listed because it equals a listed signal entry): 13 pairs, checked by
  the lead on every chart of this list, zone-1 candles: 53 charts x 13 pairs = 689 comparisons, 0 not the same.
- Luck benchmark timed with calendar test entries only (no strategy): 0.41 s per unit at 1,000 sets.
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- Label of every result table: "copy not compared with the chart platform". Platform functions compared and
  identical, compared and different, and not compared: run log I-057 (highest / lowest, linear regression, pivot
  high / low, crossings, bars-since, SuperTrend line values, MACD and Heikin-Ashi are NOT compared; the Hull average of
  length 14, used by AI Neural Trend, differs and is not settled).
- Units that cannot have trades in zone 1: an indicator whose learning window is longer than the chart's zone-1 history
  (AI-SuperTrend KNN needs 3,060 daily candles) has no counted trade there and cannot pass; it is listed and counted.
  In the rehearsal 64 units (AI-SuperTrend KNN 50, Pattern Scanner AI 8, ICT Unicorn 6) had no entry mark after the
  warm-up on zone-1 candles.
- A fill at the candle's close is the owner's rule; beside every result stand the mean distance of the next candle's
  open from that close (in R) and the share of entries whose next candle does not open at the close time (weekends).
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
