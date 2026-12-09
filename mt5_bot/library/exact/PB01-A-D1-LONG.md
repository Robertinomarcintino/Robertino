# Exact-indicator track, frozen list PB01-A-D1-LONG

Each indicator alone with the PULLBACK ENTRY (wait for a pullback and a retest after the signal candle), main markets (group A), daily candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge. don.t stop till
you find edge" (D-159: the lists go on one after the other; no rule is loosened; an edge is not promised) and O-230: "there
is an edge. just find it".
The pullback entry is the owner's idea (O-228); the values he has not given are the lead's (D-162); the list is placed
in the order of the lists by D-163 point 4.

## 1. What is run

| | |
|---|---|
| Units (one setup on ONE instrument and ONE bar size) | **3,816** |
| Entry | the owner's idea of a pullback and retest after the signal candle (O-228), with the lead's values of section 3 (not confirmed by the owner) |
| Exits | the same as in the first daily list EX01: the standard frame for every setup and the indicator's own levels where it has them |
| Charts | 53 daily charts of group A (28 forex pairs, 14 indices, 10 commodities and metals, 1 crypto), long-history track: the charts of the first daily list |
| Setups per chart | 72 on every chart |
| Unit list | `research/p3_exact/lists/units_PB01-A-D1-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `daa6d4003d839438986a075afbde5535b807d833ae51f52da833422d84482f37` |
| Made by | `python -m research.p3_exact.make_level --level alone --group A --tf D1 --track long --entry pullback --addendum-id PB01-A-D1-LONG --out <dir>`, twice, at commit `f8594e1` (the engine's code is that of round seven, merge commit `aa07b59`), same SHA-256 both times |
| Indicator copies | 21 with entries, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random entries per unit |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 3,816 units |

Units by role: signal 2,544 (of them 583 with the indicator's own levels), direction 1,060, zone 212.
Every unit of this list has the rules of a unit of the first daily list EX01 (run P3-0201) with the pullback entry in place
of the entry at the close of the signal candle (checked by the lead on the two list files: 3,816 of 3,816; 0 unit ids in common).
The companion text `library/exact/PB01-A-D1-LONG_list.md` (written by the list maker) names every listed and every not-listed entry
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
- Pullback: "we should try to test after this big candle wait for pullback, retest and then entry and compare how it'll
  be improve aspects." (O-228). His entry rule of O-201 (fill at the close) is kept: the pullback entry fills at a
  candle's close too.

## 3. Values that are MINE, not the owner's (he has not confirmed them; a result of this list is a result of these values)

1. Stop: 1.5 x ATR(14), measured from the fill; it can first be hit on the next candle. No target, no time limit (as in
   EX01).
2. THE PULLBACK ENTRY (owner's idea, O-228; values (a) to (f) are the lead's proposal of D-162, put to the owner once
   and not confirmed; nothing is reported as a result of his rule until he confirms them):
   (a) level: the middle of the signal candle: a buy waits for L = high - 0.5 x (high - low), a sell for L = low + 0.5 x
       (high - low);
   (b) retest: a later candle trades back to that level (a buy: bid low <= L; a sell: ask high, high plus spread, >= L);
   (c) entry: at the CLOSE of the first candle that has touched the level (on it or on an earlier candle of the wait)
       and closes back in the direction of the signal (a buy: bid close above L; a sell: below L), so the entry stays at
       a candle's close as in O-201;
   (d) wait: at most 5 candles after the signal candle; no entry by then: no trade (counted);
   (e) a mark of the other side while waiting cancels the wait and starts its own wait; so do the indicator's own exit
       mark and a direction state that leaves the side; a new mark of the same side starts a new wait from its candle
       (new level, new window); a mark on the same candle as a trigger is handled first (no entry from the old wait on
       that candle);
   (f) stop 1.5 x ATR(14) of the ENTRY candle from the fill; the rest of the exit as in the first daily list (opposite
       signal, the indicator's own levels where it has them, read at the entry candle).
   In a trade, marks act as before (the same side is ignored, the opposite mark closes at its close); the opposite side
   does NOT open at that close: it starts a wait for a pullback from that signal candle. A failed spread, ATR or level
   test at a candle does not end the wait.
3. Direction setups: a flip of the state opens (+1 buy, -1 sell); the trade also closes at a close when the state is no
   longer +1 (buy) / -1 (sell); the flip candle is the signal candle of item 2 (the trade opens only through the wait).
4. Zone setups (S&R Logistic Regression: all four events, the two retests, the two breaks; AlphaTrend: candle above /
   below the line): the reading of the events as buy / sell is mine (D-134 d, D-150 i).
5. Own levels (frame OWN, D-150 a, b): Chandelier Exit and UT Bot with their own trailing line as the stop (moved only
   in the trade's favour); Pattern Scanner, ICT Turtle Soup, ICT Unicorn with their own fixed stop and target (Pattern
   Scanner: the adjusted stop and the first target), read at the entry candle. A missing or wrong-side own level means
   no entry.
6. Lasting (latched) signal entries are not listed; entries paired by name and derived first-bar entries are listed
   (D-150 c, d). A direction entry that gives bar for bar the same marks as a listed signal entry is not listed twice
   (section 6).
7. ML Neural Network Engine: daily candles only; its two setups buy only, and its signal setup also ends at the
   indicator's own exit mark. ICT Turtle Soup on daily candles with the weekly and the monthly range, each its own
   setup. ICT indicators start their window at the first candle on which they are ready.
8. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the entry time (a failure is counted and the wait
   goes on).
9. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
   the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
10. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
11. Luck estimate (D-153 point 1): per unit 1,000 sets of random entries after the warm-up with the unit's own number of
    buys and sells per zone, on random candles at their close. No pullback is rebuilt for them. Each random entry runs
    through the unit's own exit by the same kernel (frame-exact benchmark of round six, run log D-167): the stop 1.5 x
    ATR(14) of the random candle, or the indicator's own levels at that candle where the unit uses them; an exit by a
    signal is replaced by a candle limit drawn from the unit's own holding times of such exits (all its holding times if
    it has none). Per zone the COUNTED share of sets that pass the zone, (sets that pass + 1) / (sets + 2), 0 where the
    unit itself has too few trades in the zone; the product over the three zones; the sum over the list = "expected by
    luck", shown first. The bell-shape number (D-146) and the two older measures are printed beside it. Assumes
    independent zones.
12. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
13. This list holds the long-history instruments only (D-153 point 2). Minimum trades per zone on daily candles: 30
    (PLAN section 11).
14. The unit ids are their own: the setup id is made from the rules including the entry mode, so no unit of this list
    has the id of a unit of the first daily list (checked: 0 ids in common).

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 336 passed (lead's run, 2026-12-09, commit `f8594e1`), among them the
  tests of the round-six parts used here (`research/tests/test_p3_exact_pullback.py`,
  `test_p3_exact_pullback_round6.py`, `test_p3_exact_luck_frame.py`). Round six was taken into the main copy at commit
  `80a6677` after the lead's review of its parts (exit frames, frame-exact random comparison, pullback entry, structure
  exit) and an A/B check on zone-1 candles: five earlier lists gave the same trades as with the old code (EX01, EX02,
  EX06, EX04, EX05), and EX04 and EX05 also the same zone rows and the same random comparison (run log D-167, D-168).
  Round seven (merge commit `aa07b59`, I-066) changes how arrays are held in memory, not what is computed. No unit of
  round six's new parts has run in a frozen list before; this is the first list with the pullback entry.
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result; the
  rehearsal does not build exits, so it does not show how often a wait ends in an entry): 3,816 units, 0 with an error,
  36.3 s; zone-1 candles per chart: fewest 773, median 3,145, most 8,906; 52 units had an own level missing at one or
  more marks (no entry there); 64 units had no entry mark after the warm-up.
- "Same as" pairs (a direction entry not listed because it equals a listed signal entry): 13 pairs in the list header,
  checked by the rehearsal on every chart, zone-1 candles: 0 rows that differ.
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- WHAT IS ALREADY KNOWN. The same setups ran with the entry at the close of the signal candle in the first daily list
  (EX01, P3-0201: 0 of 3,816 classified). Described after that run: of the stopped trades, 6% to 8% with the standard
  stop and 18% to 23% with own levels were stopped on the first candle after the entry (P3-0205); on the 4-hour and
  1-hour pairs lists 8.5% to 12.8% with the standard stop (P3-0239, P3-0244); the owner's idea came from these
  first-candle stops (O-228). No trade with the pullback entry was simulated or looked at before this text was frozen.
  The result is shown beside the result of each setup with the entry at the close (the owner: "compare how it'll be
  improve aspects").
- The lists run so far classified none: each indicator alone on daily, 4-hour, 1-hour and 15-minute candles of the
  recent-history instruments (P3-0201, P3-0208, P3-0214, P3-0212, P3-0213, P3-0232), one side only on daily candles
  (P3-0219, P3-0220), and the pairs lists on daily, 4-hour and 1-hour candles (0 of 79,977, P3-0229; 0 of 61,490,
  P3-0237; 0 of 58,630, P3-0240). The 15-minute lists of the long-history instruments (EX08, P3-0238; PX04, P3-0243) are
  running; their results are not known when this text is frozen. Nothing in the rules of this list was changed because
  of a result.
- With the wait, some marks give no trade (no retest within 5 candles, or a cancel), so a unit has fewer trades than
  with the entry at the close; units with fewer than 30 trades in a zone cannot pass that zone.
- A trade that is open across a hole in the history, or through a price jump, can show a result of tens or hundreds of
  R. Such trades are counted as the rules say (I-062); the description after the run shows the averages with and without
  results of 20 R and more.
- Label of every result table: "copy not compared with the chart platform". Platform functions compared and identical,
  compared and different, and not compared: run log I-057 (highest / lowest, linear regression, pivot high / low,
  crossings, bars-since, SuperTrend line values, MACD and Heikin-Ashi are NOT compared; the Hull average of length 14,
  used by AI Neural Trend, differs and is not settled).
- A fill at the candle's close is the owner's rule; beside every result stand the mean distance of the next candle's
  open from that close (in R) and the share of entries whose next candle does not open at the close time (weekends).
- Financing uses today's swap table on old prices (I-027), reported beside the result for classified units.
- The per-trade file of this list is kept outside the public repository with its SHA-256 in the log (D-145 n).
- All of this is in-sample for zones 1 to 3 together. A classified unit is not a candidate: it goes on to the next
  levels and, at the end, to the sealed period on the owner's computer.
- A result of this list is a result of the lead's values (a) to (f), not of the owner's rule, until he confirms them
  (D-089, D-162).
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
