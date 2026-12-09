# Exact-indicator track, frozen list XF01-A-D1-LONG

Each indicator alone with the OTHER EXIT VERSIONS (44 exit frames), main markets (group A), daily candles, instruments with long history. Frozen before the run.
PLAN v1.5 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), section 11, unchanged.
Run after the owner's instruction O-222: "continue run our main tests with indicators and searching for edge. don.t stop till
you find edge" (D-159: the lists go on one after the other; no rule is loosened; an edge is not promised) and O-230: "there
is an edge. just find it".
The exit versions were decided in run log D-145 and D-161 point 2 (the owner: exits are a tested dimension, O-203) and placed
in the order of the lists by D-163 point 4.

## 1. What is run

| | |
|---|---|
| Units (one setup on ONE instrument and ONE bar size) | **142,252** |
| Exit frames | 44 frames, each on every setup of the standard frame of the first daily list (3,233 setups per frame); the frames are listed below |
| Entry | at the close of the signal candle, as in every earlier list (the owner's, O-201) |
| Charts | 53 daily charts of group A (28 forex pairs, 14 indices, 10 commodities and metals, 1 crypto), long-history track: the charts of the first daily list |
| Setups per chart | 2684 on every chart |
| Unit list | `research/p3_exact/lists/units_XF01-A-D1-LONG.json.gz` (the JSON inside is the frozen file) |
| SHA-256 of the list (JSON) | `a78dfcba1fae012214b6061ea7a0f6209820a8ee2316a8c288d59000d1fe3760` |
| Made by | `python -m research.p3_exact.make_level --level alone --group A --tf D1 --track long --frames rest --addendum-id XF01-A-D1-LONG --out <dir>`, twice, at commit `f8594e1` (the engine's code is that of round seven, merge commit `aa07b59`), same SHA-256 both times |
| Indicator copies | 21 with entries, `research/p3_videoset_d/`, roles file SHA-256 `94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a` |
| Period | every candle of the owner's Pepperstone export before 2025-12-01; nothing from 2025-12-01 on is loaded |
| Luck benchmark | 1,000 sets of random entries per unit |
| Financing | reported beside the result, not inside the pass rule (run log D-139 j) |
| Counted toward N | all 142,252 units |

Units by role: signal 86,284, direction 46,640, zone 9,328 (the indicator's own-level frame is not repeated here).
Every unit of this list has the entry rules of a unit of the standard frame of the first daily list EX01 (run P3-0201)
with another exit block and, under the trailing frames (116,388 units), a second component that draws the trailing line (checked by the lead on the two list files: 142,252 of 142,252; 0 unit ids in common).
The companion text `library/exact/XF01-A-D1-LONG_list.md` (written by the list maker) names every listed and every not-listed entry
of every indicator with the reason, the warm-up bars and the charts.

| indicator (copy) | units | signal | (own levels) | direction | zone |
|---|---|---|---|---|---|
| AI Neural Trend (`ai_neural_trend`) | 4,664 | 2,332 | 0 | 2,332 | 0 |
| AI-SuperTrend KNN (`ai_st_knn`) | 4,664 | 4,664 | 0 | 0 | 0 |
| AlphaTrend (`alphatrend`) | 11,660 | 6,996 | 0 | 2,332 | 2,332 |
| Chandelier Exit (`chandelier`) | 2,332 | 2,332 | 0 | 0 | 0 |
| CM Sling Shot System (`cm_slingshot`) | 6,996 | 4,664 | 0 | 2,332 | 0 |
| CM Ultimate MA MTF V2 (`cm_ultima`) | 6,996 | 4,664 | 0 | 2,332 | 0 |
| Hull Suite (`hull_suite`) | 2,332 | 2,332 | 0 | 0 | 0 |
| ICT Turtle Soup (`ict_turtle`) | 13,992 | 4,664 | 0 | 9,328 | 0 |
| ICT Unicorn (`ict_unicorn`) | 9,328 | 4,664 | 0 | 4,664 | 0 |
| ML Adaptive SuperTrend (`ml_adaptive_st`) | 2,332 | 2,332 | 0 | 0 | 0 |
| ML Neural Network Engine (`ml_nn_engine`) | 4,664 | 2,332 | 0 | 2,332 | 0 |
| Nadaraya-Watson Rational Quadratic Kernel (`nw_rqk`) | 6,996 | 4,664 | 0 | 2,332 | 0 |
| Optimized Trend Tracker, OTT (`ott`) | 13,992 | 6,996 | 0 | 6,996 | 0 |
| Pattern Scanner AI (`pattern_scan`) | 11,660 | 11,660 | 0 | 0 | 0 |
| Pivot Point SuperTrend (`pivot_st`) | 2,332 | 2,332 | 0 | 0 | 0 |
| Pro Scalper AI (`pro_scalper`) | 11,660 | 4,664 | 0 | 6,996 | 0 |
| S&R Logistic Regression (`sr_logreg`) | 6,996 | 0 | 0 | 0 | 6,996 |
| SuperTrend (`supertrend`) | 2,332 | 2,332 | 0 | 0 | 0 |
| TMA Overlay (`tma_overlay`) | 6,996 | 4,664 | 0 | 2,332 | 0 |
| UT Bot (`ut_bot`) | 2,332 | 2,332 | 0 | 0 | 0 |
| Zero-Lag MA Trend Levels (`zlma_levels`) | 6,996 | 4,664 | 0 | 2,332 | 0 |
| **total** | **142,252** | 86,284 | 0 | 46,640 | 9,328 |

| frame | units |
|---|---|
| BE_OPP | 3,233 |
| BE_T2 | 3,233 |
| BE_T3 | 3,233 |
| F15_T2 | 3,233 |
| F15_T3 | 3,233 |
| F30_OPP | 3,233 |
| F30_T2 | 3,233 |
| F30_T3 | 3,233 |
| TR_ai_neural_trend_ONLY | 3,233 |
| TR_ai_neural_trend_OPP | 3,233 |
| TR_ai_neural_trend_T2 | 3,233 |
| TR_ai_neural_trend_T3 | 3,233 |
| TR_ai_st_knn_ONLY | 3,233 |
| TR_ai_st_knn_OPP | 3,233 |
| TR_ai_st_knn_T2 | 3,233 |
| TR_ai_st_knn_T3 | 3,233 |
| TR_alphatrend_ONLY | 3,233 |
| TR_alphatrend_OPP | 3,233 |
| TR_alphatrend_T2 | 3,233 |
| TR_alphatrend_T3 | 3,233 |
| TR_chandelier_ONLY | 3,233 |
| TR_chandelier_OPP | 3,233 |
| TR_chandelier_T2 | 3,233 |
| TR_chandelier_T3 | 3,233 |
| TR_ml_adaptive_st_ONLY | 3,233 |
| TR_ml_adaptive_st_OPP | 3,233 |
| TR_ml_adaptive_st_T2 | 3,233 |
| TR_ml_adaptive_st_T3 | 3,233 |
| TR_ott_ONLY | 3,233 |
| TR_ott_OPP | 3,233 |
| TR_ott_T2 | 3,233 |
| TR_ott_T3 | 3,233 |
| TR_pivot_st_ONLY | 3,233 |
| TR_pivot_st_OPP | 3,233 |
| TR_pivot_st_T2 | 3,233 |
| TR_pivot_st_T3 | 3,233 |
| TR_supertrend_ONLY | 3,233 |
| TR_supertrend_OPP | 3,233 |
| TR_supertrend_T2 | 3,233 |
| TR_supertrend_T3 | 3,233 |
| TR_ut_bot_ONLY | 3,233 |
| TR_ut_bot_OPP | 3,233 |
| TR_ut_bot_T2 | 3,233 |
| TR_ut_bot_T3 | 3,233 |

The frames (run log D-145; written into each unit's exit block by the list maker; values all MINE):
- Stops: F15 fixed 1.5 x ATR(14) of the signal candle; F30 fixed 3.0 x ATR(14); BE break-even: first stop 1.5 x ATR(14),
  R = that distance; from the candle after a candle has reached 1.0 R in profit the stop is the entry price.
- Ways out: OPP the opposite signal closes (and reverses) as in the earlier lists; T2 / T3 the opposite signal or a target
  of 2 R / 3 R; ONLY (trailing frames) the trade ends by the trailing stop alone, opposite signals ignored.
- Trailing frames TR_<indicator>_<way>: first stop 1.5 x ATR(14), then the line of that indicator trails the stop: at each
  close the line value becomes the stop for later candles when it is defined, on the protective side of that close and
  better than the current stop; never moved back. Lines used (buy, sell): AI Neural Trend ai_line / ai_line, AI-SuperTrend
  KNN st_line / st_line, AlphaTrend alphatrend / alphatrend, Chandelier Exit long_stop_line / short_stop_line, ML Adaptive
  SuperTrend up_line / dn_line, OTT ott_line / ott_line, Pivot Point SuperTrend trail / trail, SuperTrend up_line /
  dn_line, UT Bot stop / stop. The trailing indicator is computed with its default settings on the same chart, whatever
  indicator gives the entry (the owner's "indicators as chandelier exit for stops with combinations", O-203).
- Under the frames: a direction setup keeps its state exit under OPP / T2 / T3 and has none under ONLY; a signal setup
  with an own exit mark keeps it under OPP / T2 / T3 and drops it under ONLY.
- The 45th frame, F15_OPP (1.5 x ATR(14), out by the opposite signal), is the standard frame of the earlier lists and is
  not repeated here (run as EX01, P3-0201).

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

1. Exit frames: as listed in section 1 (D-145, D-161); a stop can first be hit on the candle after the entry.
2. The opposite signal (under OPP, T2, T3) closes the trade at its candle's close and opens the opposite trade at the
   same close. A signal in the direction of the open trade is ignored. A buy and a sell mark on the same candle are both
   ignored. After a stop, a target or a structure / trailing exit the setup waits for the next new signal.
3. Direction setups: a flip of the state opens (+1 buy, -1 sell); the trade also closes at a close when the state is no
   longer +1 (buy) / -1 (sell) (not under the ONLY frames).
4. Zone setups (S&R Logistic Regression: all four events, the two retests, the two breaks; AlphaTrend: candle above /
   below the line): the reading of the events as buy / sell is mine (D-134 d, D-150 i).
5. The indicators' own levels (frame OWN) are not in this list: they ran in EX01 and are not combined with the frames
   here.
6. Lasting (latched) signal entries are not listed; entries paired by name and derived first-bar entries are listed
   (D-150 c, d). A direction entry that gives bar for bar the same marks as a listed signal entry is not listed twice
   (section 6).
7. ML Neural Network Engine: daily candles only; its two setups buy only, and its signal setup also ends at the
   indicator's own exit mark. ICT Turtle Soup on daily candles with the weekly and the monthly range, each its own
   setup. ICT indicators start their window at the first candle on which they are ready.
8. Spread, commission and slippage of cost model cm-mt5-0.1; a buy is filled at the close plus the spread of the close
   time, a sell at the close (bid). The entry-hour test is applied at the close time.
9. Zones: zone 1 up to 2018-12-31, zone 2 2019-01-01 to 2022-11-30, zone 3 2022-12-01 to 2025-11-30; a trade belongs to
   the zone of its fill time (D-150 g). A trade still open at the end of the data is not counted.
10. Strength score = t of the weekly sums of the trades' results in R, as the earlier tracks compute it.
11. Luck estimate (D-153 point 1): per unit 1,000 sets of random entries after the warm-up with the unit's own number of
    buys and sells per zone, on random candles at their close. Each random entry runs through the unit's OWN exit frame
    by the same kernel (frame-exact benchmark of round six, run log D-167): the frame's first stop from the ATR(14) of
    the random candle, then the same break-even, target or trailing line; an exit by a signal (opposite signal, state
    exit, own exit mark) is replaced by a candle limit drawn from the unit's own holding times of such exits (all its
    holding times if it has none; no limit where the frame has no such exit, as under ONLY). Per zone the COUNTED share
    of sets that pass the zone, (sets that pass + 1) / (sets + 2), 0 where the unit itself has too few trades in the
    zone; the product over the three zones; the sum over the list = "expected by luck", shown first. The bell-shape
    number (D-146) and the two older measures are printed beside it. Assumes independent zones.
12. A setup with a technical error inside the run stays an error row; its one run is spent (D-150 h).
13. This list holds the long-history instruments only (D-153 point 2). Minimum trades per zone on daily candles: 30
    (PLAN section 11).
14. The unit ids are their own: the setup id is made from the rules including the exit frame, so no unit of this list
    has the id of a unit of the first daily list (checked: 0 ids in common).

## 4. Checks done before freezing

- Engine tests without the long rehearsal tests: 351 passed (lead's run, 2026-12-09, commit `d02966f`), among them the
  tests of the round-six parts used here (`research/tests/test_p3_exact_frames.py`, `test_p3_exact_exits.py`,
  `test_p3_exact_luck_frame.py`). Round six was taken into the main copy at commit `80a6677` after the lead's review of
  its parts (exit frames, frame-exact random comparison, pullback entry, structure exit) and an A/B check on zone-1
  candles: five earlier lists gave the same trades as with the old code (EX01, EX02, EX06, EX04, EX05), and EX04 and
  EX05 also the same zone rows and the same random comparison (run log D-167, D-168). Round seven (merge commit
  `aa07b59`, I-066) changes how arrays are held in memory, not what is computed. Of round six's new parts, the pullback
  entry, the structure exit and the frame-exact random comparison have run in frozen lists before (PB01, P3-0245; XS01,
  P3-0249): their logic audits re-simulated all 275,485 and 1,362,383 zone-1 trades independently and found them the
  same (P3-0250, P3-0253), and part 1 of the audit now checks the frames' own stop multiplier, break-even, target,
  structure and ONLY rules against the candles (merge commit `d8e6b39`); this is the first list with the 44 other exit
  frames.
- Technical rehearsal of this exact list on zone-1 candles (indicators and entry marks only, no trade, no result; the
  rehearsal does not build exits, targets or break-even stops; it computes the trailing lines only to count the entry
  marks where they are not defined): 142,252 units, 0 with an error, 59.5 s; zone-1 candles per chart: fewest 773,
  median 3,145, most 8,906; 33,584 units had the trailing line not defined at one or more entry marks (the entry is
  still taken: the first stop is the ATR stop, and the line trails only from a close where it is defined); 8,732 units
  had no entry mark after the warm-up.
- "Same as" pairs (a direction entry not listed because it equals a listed signal entry): 13 pairs in the list header,
  checked by the rehearsal on every chart, zone-1 candles: 0 rows that differ.
- No unit of this list has been simulated before this text was frozen.

## 5. Stated before the run

- WHAT IS ALREADY KNOWN. The same entries ran with the standard frame in the first daily list (EX01, P3-0201: 0 of 3,816
  classified; with own levels included). Described after that run: about a third of the trades ended by the stop and
  almost six in ten by the opposite signal, which earned +0.38 to +0.53 R per trade on average (P3-0205); on the 1-hour
  pairs list close to half ended by the stop (P3-0244). The structure exit added to the standard frame raised the mean R
  of 54% to 64% of the setups, by about +0.01 to +0.02 R, and classified none (P3-0249, P3-0254). The other exit frames
  were fixed in D-145 before any of those results; no trade with them was simulated or looked at before this text was
  frozen.
- The lists run so far classified none: each indicator alone on daily, 4-hour and 1-hour candles of the long-history
  instruments and on 4-hour, 1-hour and 15-minute candles of the recent-history instruments (P3-0201, P3-0208, P3-0214,
  P3-0212, P3-0213, P3-0232), one side only on daily candles (P3-0219, P3-0220), and the pairs lists on daily, 4-hour
  and 1-hour candles (0 of 79,977, P3-0229; 0 of 61,490, P3-0237; 0 of 58,630, P3-0240), the pullback entry with the
  lead's values on daily candles (0 of 3,816, P3-0245), and the structure exit on daily candles (0 of 12,932, P3-0249).
  The 15-minute lists of the long-history instruments (EX08, P3-0238; PX04, P3-0243) are running; their results are not
  known when this text is frozen. Nothing in the rules of this list was changed because of a result.
- This list is large (142,252 units: 44 frames x 3,233 setups) because every exit version runs on every setup; it raises
  N by that much, and the number expected by luck grows with it.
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
