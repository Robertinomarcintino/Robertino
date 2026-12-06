# Step 4: role inventory of the 21 indicator rebuilds

What this file is: one exact list of what each of the 21 rebuilt indicators offers, so the project can count the tests it will plan. It is an inventory of the code (the outputs, the marks, the levels), written in our own words. It is not a test: **no strategy was run, no trades were simulated, and no profit, win-rate or any other performance number appears here.** The only measured numbers are the bar numbers at which an indicator's values first exist (the start-up length), taken on the real bars of the three standard pairs; they say where values begin, nothing about prices after a signal.

The machine-readable twin is `mt5_bot/research/p3_videoset_d/roles.py` (dictionary `ROLES`, checked by `roles.check()`).

How to read it. An indicator can be used in three roles: **direction** (a lasting up / down state), **signal** (a buy mark paired with its sell mark) and **zone** (a level, band or box where price may be retested, bounce or break). A signal pair is listed only once per distinct kind of mark; marks that are identical to another one at the published settings are not counted twice (they are in the 'not used' list of the indicator, with the reason). Bar numbers start at 0 on the first bar of the data.

Short glossary: **ATR** = average true range, the typical size of a bar's movement; **EMA / SMA** = exponential / simple moving average; **pivot** = a local high or low that is only recognised some bars after it happened (the confirming bar); **trailing band / stop** = a line that follows price and only moves in one direction until price breaks it; **mark** = a buy / sell symbol or alert that the script itself shows; **undefined** = the value does not exist yet (not enough bars).

## 1. Summary table

| indicator | direction states | signal pairs | zones | own stop / target | bar sizes | warm-up bars (default) | uses volume |
|---|---|---|---|---|---|---|---|
| supertrend | 1 | 1 | 1 | no | any | 9 | no |
| chandelier | 1 | 1 | 1 | yes (stop) | any | 21 | no |
| ut_bot | 2 | 1 | 1 | yes (stop) | any | 9 | no |
| pivot_st | 1 | 1 | 3 | no | any | 9 | no |
| ott | 3 | 3 | 2 | no | any | 8 | no |
| hull_suite | 1 | 1 | 1 | no | any | 62 | no |
| ai_neural_trend | 2 | 1 | 1 | no | any | 50 | no |
| alphatrend | 1 | 3 | 1 | no | any | 16 | yes |
| cm_ultima | 1 | 2 | 2 | no | any | 49 | no (only if a volume-weighted average type is chosen) |
| cm_slingshot | 1 | 2 | 2 | no | any | 0 | no |
| nw_rqk | 2 | 2 | 1 | no | any | 26 | no |
| zlma_levels | 3 | 2 | 3 | no | any | 199 | no |
| tma_overlay | 1 | 2 | 4 | no | any | 199 | no |
| ml_adaptive_st | 1 | 1 | 1 | no | any | 108 | no |
| ai_st_knn | 2 | 2 | 1 | no | any | 2050 | no |
| ml_nn_engine | 1 | 1 | 4 | no (own exit mark) | daily only | 169 | yes |
| pro_scalper | 3 | 6 (2 lasting marks, 2 derived by us, 2 empty at defaults) | 0 | no | any | 49 | yes |
| pattern_scan | 0 | 5 (4 paired by name) | 2 | yes (entry, stop, target) | any | 13 | no (only with an optional filter) |
| sr_logreg | 0 | 0 | 2 | no | any | 28 | no |
| ict_turtle | 2 | 1 | 2 | yes (entry, stop, target) | only below 60 minutes (default) | 4900 (history length, see section 4) | no |
| ict_unicorn | 2 | 2 | 2 | yes (entry, stop, target) | any | 3100 (history length, see section 4) | no |
| **total (21)** | **31** | **40** | **37** | | | | |

Zones by kind: moving average line 17, trailing band 9, box 5, pivot level 3, setup level 2, price band 1. Plain moving-average-type lines are counted as zones because the code plots them as levels; the lead may count them separately.

Own stop / target means: the script itself computes an entry, stop or target level (for the trailing-stop indicators only a trailing stop). Two scripts (`ict_turtle`, `ict_unicorn`) also have their own exit marks and keep their own trade state; `ml_nn_engine` has a move-to-cash mark.

## 2. Questions for the lead (nothing was decided for these)

1. **ai_neural_trend**: ai_suggestion is trend_dir switched to 0 by the choppiness rule; is it a separate direction test or a filter on trend_dir? Listed as a direction entry (kind side).
2. **alphatrend**: alert_candle_over / alert_candle_under (a candle's low crosses over the line / its high crosses under it) are an over / under pair in the script but are listed as zone events (price against the line); should they also count as a signal pair?
3. **cm_ultima**: ma_cross (the two averages cross, either direction, drawn as a cross symbol if its switch is on) has no up / down split in the code; listed in unused. Its direction could be read from ma1 versus ma2 by the lead.
4. **tma_overlay**: the rebuild's own output description tags session_analysis / session_main 'zone role (time filter)'; the lead decides whether a time filter belongs in the zone count (not counted here). Also: should the four averages count as four zones or as one ribbon?
5. **ai_st_knn**: last_signal_dir (direction of the last gated probability signal, internal gate state) and bar_bias (+1 when prob_up > prob_down, else -1: the bar-colour side) are lasting up / down states of kind side; left in unused until the lead says whether they are direction tests.
6. **ai_st_knn**: raw_long / raw_short (probability crosses the threshold, before the gate) and long_signal / short_signal (after the gate) are internal flags that the script does not plot; left in unused. major_long / major_short are the script's alerts and marks.
7. **ml_nn_engine**: watch (1 while long and (raw exit or risk >= 0.55)) is a lasting state of kind side but a warning, not a direction; left in unused.
8. **ml_nn_engine**: crisis_alarm / crisis_alert / crisis_fast_leg / crisis_slow_leg (stress marks that force cash) and raw_entry / raw_exit (unconfirmed conditions) are not buy / sell marks; left in unused.
9. **pattern_scan**: the script pairs only 'any bearish' with 'any bullish'. The four per-pattern pairs use the mirror names (flag PAIRED_BY_NAME); the lead decides whether they count as separate signal tests or as parts of the first pair.
10. **sr_logreg**: may support retest / resistance retest be read as buy / sell? No mapping is made here (signal is empty).
11. **ict_turtle**: pos_side / plan_side are the script's own trade tracking (they follow its own entry and exit rules); listed as direction because the rebuild's own output description tags them 'Direction'. The lead decides whether they are direction tests.
12. **ict_turtle**: grab_buyside / grab_sellside (the range high / low is broken) are tagged 'Signal' in the rebuild's output description, but the script marks them as range breaks and the traded side after a break depends on the entry method (adaptive method: win / loss counters); listed as zone events, not as a buy / sell pair.
13. **ict_unicorn**: pos_side / plan_side are the script's own trade tracking; listed as direction because the rebuild's own output description tags pos_side 'Direction'. The lead decides whether they are direction tests.
14. **ict_unicorn**: overlap_bull / overlap_bear (setup found, earlier than the entry) are tagged 'Signal' in the rebuild's output description and are listed as a second signal pair; the lead decides whether they count as marks besides buy / sell.

## 3. Where the start-up length comes from, and what was measured

`formula default` is the number the code's own rules give (the index of the first bar on which all start-up-dependent series exist). `measured` is the first bar on which the continuous series were actually defined on the real bars (EURUSD D1 / XAUUSD H4 / NAS100 H1, whole available length, published settings). The first appearance of a mark depends on the market and is not part of the start-up; it is in the per-indicator tables and in `roles.py` (`measured_by_key`).

| indicator | rule in short | formula | formula default | measured (D1 / H4 / H1) | agree |
|---|---|---|---|---|---|
| supertrend | both bands need the ATR, whose first value is on bar periods-1 (the built-in ATR; the plain-average variant of the ATR input starts one bar later); until then the state stays up | periods - 1 | 9 | 9 / 9 / 9 | yes |
| chandelier | ATR and highest / lowest of the look-back both start on bar length-1; both stops are undefined until then and the state stays long | length - 1 | 21 | 21 / 21 / 21 | yes |
| ut_bot | the stop needs the ATR, first value on bar atr_period-1; the previous stop is replaced by 0 before that, so the first valid stop is price minus the distance and pos stays 0 until the first real cross | atr_period - 1 | 9 | 9 / 9 / 9 | yes |
| pivot_st | the bands need the ATR (first value on bar atr_period-1) AND the first confirmed pivot (earliest bar 2*pivot_period, one pivot after the other kind may follow later); until both exist the trail is undefined and the state stays up | max(atr_period - 1, 2 * pivot_period + wait for the first pivot) | 9 | 9 / 9 / 9 | yes |
| ott | the default adaptive average (type VAR) starts at 0 and stays 0 until its nine-bar rolling sums exist (first moving value on bar 8); after that it climbs from 0 to the price, so the first bars are an artefact of the start. OTT value is read 2 and 3 bars back by the marks | 9 - 1 (nine-bar sums of the VAR average); signals read OTT 2 / 3 bars old, so add 2 / 3 for the first clean values | 8 | 8 / 8 / 8 | yes |
| hull_suite | nested weighted averages: length-1 bars for the first, round(sqrt(length))-1 more for the outer one; the second line is the same series shifted two bars | length - 1 + round(sqrt(length)) - 1 + 2 | 62 | 62 / 62 / 62 | yes |
| ai_neural_trend | line needs the Hull average (length ai_speed: ai_speed-1 bars plus round(sqrt(ai_speed))-1) and the ATR (bar atr_len-1); the choppiness ratio needs a 50-bar average of the true range (first value on bar 50), before that is_choppy is 0 | max(ai_speed - 1 + round(sqrt(ai_speed)) - 1 [16 for the line], 50 [choppiness ratio]) | 50 | 50 / 50 / 50 | yes |
| alphatrend | the range is a plain average of the true range, which is undefined on bar 0, so the line first exists on bar `period`; the lagged copy and the fill state need two bars more | period + 2 | 16 | 16 / 16 / 16 | yes |
| cm_ultima | simple averages start on bar length-1 (20 and 50 bars); the slope state needs `smoothing` more bars; other average types start differently (Hull later, EMA on bar 0) | max(length - 1 + smoothing, length2 - 1) | 49 | 49 / 49 / 49 | yes |
| cm_slingshot | both EMAs are seeded with the first close and defined from bar 0; their values depend on the history length in the usual EMA way (the code states no minimum) | 0 (EMA seeded on bar 0; the slow length 62 sets only how fast the seed is forgotten) | 0 | 0 / 0 / 0 | yes |
| nw_rqk | the estimate sums the current and the previous start_bar+1 bars; any missing bar makes it undefined, so it exists from bar start_bar+1 (index 26), independent of the loaded history length; the slope events need three consecutive values | start_bar + 1 | 26 | 26 / 26 / 26 | yes |
| zlma_levels | the box height is ATR(200), first value on bar 199; a cross before that gives a box with one undefined edge; the average and EMA start on bar 0 | atr_len - 1 | 199 | 199 / 199 / 199 | yes |
| tma_overlay | each smoothed average starts with a simple-average seed on bar len-1, then recurses; the slowest (200) starts on bar 199 and also defines the trend fill | len4 - 1 | 199 | 199 / 199 / 199 | yes |
| ml_adaptive_st | the clustering window needs train_len ATR values and the ATR starts on bar atr_len-1; the highest / lowest ATR over the window is undefined until bar atr_len-1+train_len-1, so the centre, the bands and everything after are undefined before that | atr_len - 1 + train_len - 1 | 108 | 108 / 108 / 108 | yes |
| ai_st_knn | features are normalised over norm_window bars twice in a row (z-score of each feature, then of the combined components), plus the lengths of the features themselves; the vote itself starts after norm_window+stride bars, but a component first exists only at 2*norm_window + 2*stride + max(rsi_len + signal_len, chop_len) (pc3 is the last one). The 101 stored samples all hold a component only about 1000 bars later (open points) | 2 * norm_window + 2 * stride + max(rsi_len + signal_len, chop_len) | 2050 | 2050 / 2050 / 2050 | yes |
| ml_nn_engine | the features are ready from bar 14 (the RSI slope); the network is trained from bar norm_len + horizon + 60 + 1 on (one step per bar, weights from fixed start values, never reset); its weight in the blend ramps with the number of resolved samples until `warm` samples (150) are resolved, so the model changes for a few hundred bars; before 169 the probability comes from the structural score only | norm_len + horizon + 60 + 1 (first training bar); full network weight after `warm` resolved samples more | 169 | 169 / 169 / 169 | yes |
| pro_scalper | the dynamic thresholds use the standard deviation of the oscillator over osc_lookback bars, so they (and therefore every strong signal) start on bar osc_lookback-1; ADX and momentum start on bar 27, the Hull trend on bar 24; early signals can come from bar 27 | osc_lookback - 1 | 49 | 49 / 49 / 49 | yes |
| pattern_scan | every test compares with the ATR(14), first value on bar 13; pivots (pivot_left bars each side) are confirmed pivot_right bars late and the pattern needs several of them, so the first pattern comes much later; the cooldown does not delay the first signal | max(14 - 1, pivot_left + pivot_right) | 13 | 13 / 13 / 13 | yes |
| sr_logreg | the first pivot is confirmed pivot_len bars after its bar (earliest bar 2*pivot_len); every pivot is scored by a model trained one pass in creation order on ALL pivots since the first loaded bar (weights restart for every new pivot), so scores and levels depend on how much history is loaded | 2 * pivot_len | 28 | 38 / 42 / 42 | NO |
| ict_turtle | (1) the range needs N = higher_tf / chart_tf bars before it exists; (2) all logic runs only on the last `window_bars` (4900) bars of the chart; the first setup freezes the range of the first window bar, so if the window starts where the range is still undefined (window covers bar 0) the setup never leaves the waiting state and NO signal ever appears; counters restart at the window start | window_bars + N - 1, where N = higher_tf_minutes / chart_tf_minutes | 4900 | 3518 / 0 / 11939 | n/a (window based) |
| ict_unicorn | all lists and the setup run only on the last `window_bars` (3000) bars of the chart; stop and target use the lowest low / highest high of tpsl_len (100) bars and a 50-bar ATR, so an entry before those exist leaves stop and target undefined and the setup never ends (stuck): the chart needs more than window_bars + tpsl_len bars | window_bars + tpsl_len | 3100 | 5418 / 1453 / 13839 | n/a (window based) |

Disagreements between formula and measurement: only `sr_logreg` (the formula 28 is the earliest bar a pivot can be confirmed; the first confirmed pivot in the real bars came at 38 / 42 / 42, which is a market fact, not a rule). For `ict_turtle` and `ict_unicorn` the two numbers are not the same kind of thing (a history length against the bar where the script's working window starts).

Settings used for the measurement that are not the published defaults: `ml_nn_engine` on XAUUSD H4 and NAS100 H1 was run with its daily-only refusal switched off; `ict_turtle` was run with a higher bar size that is larger than the chart (one week for D1, one day for H4, four hours for H1) because the published 60 minutes is not larger than any of the three chart sizes. Details are in the two indicator sections.

Largest first-defined bar over **all** bars the roles use (marks included, so it includes the first time each mark happened):

| indicator | D1 / H4 / H1 |
|---|---|
| supertrend | 31 / 138 / 104 |
| chandelier | 31 / 138 / 41 |
| ut_bot | 13 / 33 / 30 |
| pivot_st | 37 / 141 / 41 |
| ott | 65 / 34 / 30 |
| hull_suite | 85 / 105 / 98 |
| ai_neural_trend | 28 / 113 / 32 |
| alphatrend | 43 / 127 / 120 |
| cm_ultima | 157 / 120 / 99 |
| cm_slingshot | 154 / 191 / 80 |
| nw_rqk | 47 / 67 / 76 |
| zlma_levels | 313 / 125 / 178 |
| tma_overlay | 199 / 199 / 199 |
| ml_adaptive_st | 153 / 164 / 196 |
| ai_st_knn | 2418 / 2297 / 2861 |
| ml_nn_engine | 130 / 474 / 45 |
| pro_scalper | 206 / 170 / 224 |
| pattern_scan | 1787 / 2275 / 1111 |
| sr_logreg | 6531 / 806 / 119 |
| ict_turtle | 5538 / none / 13434 |
| ict_unicorn | 5791 / 3753 / 14986 |

## 4. The 21 indicators

### supertrend

Supertrend: two ATR bands around the mid price; the state flips when the close ends beyond the previous opposite band.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend` | +1 | -1 | - | up-trend / down-trend state; the script starts it as up-trend on the first bar (before the ATR exists) |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| state flip (circle mark and alert) | `buy` | `sell` | buy = state turns from down to up; sell = state turns from up to down |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| trailing band | trailing band | `up_line`, `dn_line` | flip_up = `buy`, flip_down = `sell` | lower band while the state is up, upper band while it is down; the flip rule is: close beyond the previous opposite band |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** both bands need the ATR, whose first value is on bar periods-1 (the built-in ATR; the plain-average variant of the ATR input starts one bar later); until then the state stays up. Formula: periods - 1 = 9 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 9 / 9 / 9; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- up_band / dn_band are the same two bands on every bar; up_line / dn_line show a band only while its state holds (NaN otherwise), so their first defined bar depends on when the first down-state occurs.
- The direction-change alert on bar 0 is set to false by an assumption of the port (switch bar0_change).

**Outputs of kind state or mark that no role uses (with the reason)**

- `buy_label`: identical to buy at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `sell_label`: identical to sell at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `change`: either-direction event: equals buy or sell (one flag for both); not a buy / sell pair

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `trend` | 0 / 0 / 0 |
| `up_line` | 9 / 9 / 9 |
| `dn_line` | 23 / 125 / 100 |
| `up_band` | 9 / 9 / 9 |
| `dn_band` | 9 / 9 / 9 |
| `buy` | 31 / 138 / 104 |
| `sell` | 23 / 125 / 100 |
| `buy_label` | 31 / 138 / 104 |
| `sell_label` | 23 / 125 / 100 |
| `change` | 23 / 125 / 100 |

### chandelier

Chandelier Exit: stops hung from the highest close / lowest close of the look-back by a multiple of the ATR.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `dir` | +1 | -1 | - | long state / short state; starts as long on the first bar (script's own start value) |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| state flip (circle mark and alert) | `buy` | `sell` | buy = state turns from short to long; sell = state turns from long to short |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| trailing stop | trailing band | `long_stop_line`, `short_stop_line` | flip_up = `buy`, flip_down = `sell` | long stop (below price) drawn while the state is long, short stop (above price) while it is short; the state is decided by the close against the PREVIOUS bar's stops |

**Own entry / stop / target levels:** stop: `long_stop_line`, `short_stop_line`

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** ATR and highest / lowest of the look-back both start on bar length-1; both stops are undefined until then and the state stays long. Formula: length - 1 = 21 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 21 / 21 / 21; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- long_stop / short_stop are the stops on every bar; the *_line keys show a stop only while its state holds.
- The alerts carry a bar-confirmation condition that is always true on closed bars (no effect in the rebuild).
- The script calls the lines 'stops', so they are listed under own_levels as trailing stops; no entry or target exists.

**Outputs of kind state or mark that no role uses (with the reason)**

- `buy_label`: identical to buy at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `sell_label`: identical to sell at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `change`: either-direction event: equals buy or sell (one flag for both); not a buy / sell pair

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `dir` | 0 / 0 / 0 |
| `long_stop_line` | 31 / 21 / 21 |
| `short_stop_line` | 21 / 125 / 24 |
| `long_stop` | 21 / 21 / 21 |
| `short_stop` | 21 / 21 / 21 |
| `buy` | 31 / 138 / 41 |
| `sell` | 21 / 125 / 24 |
| `buy_label` | 31 / 138 / 41 |
| `sell_label` | 21 / 125 / 24 |
| `change` | 21 / 125 / 24 |

### ut_bot

UT Bot: ATR trailing stop that ratchets while price stays on one side and jumps to the other side when price crosses it.

**Direction states (2)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `pos` | +1 | -1 | 0 | position state: set to up when the source crosses above the previous stop, to down when it crosses below, otherwise kept; stays 0 until the first real cross |
| `bar_state` | +1 | -1 | 0 | colour state of the bar: +1 while the source is above the stop, -1 while below, 0 when equal or undefined (not latched) |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| buy / sell mark and alert | `buy` | `sell` | buy = source above the stop and crossing it upward on this bar; sell = source below the stop and the stop crossing above the source |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| ATR trailing stop | trailing band | `stop` | cross_up = `buy`, cross_down = `sell` | the trailing stop line on every bar once the ATR exists |

**Own entry / stop / target levels:** stop: `stop`

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code on the default path.

**Start-up:** the stop needs the ATR, first value on bar atr_period-1; the previous stop is replaced by 0 before that, so the first valid stop is price minus the distance and pos stays 0 until the first real cross. Formula: atr_period - 1 = 9 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 9 / 9 / 9; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** heikin_ashi=True (source taken from Heikin-Ashi candles through a request for another candle type): raises NotImplementedError

**Notes**

- The length-one EMA used for the cross test equals the source, so the cross is simply source versus stop.

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `stop` | 9 / 9 / 9 |
| `pos` | 11 / 30 / 23 |
| `bar_state` | 9 / 9 / 9 |
| `buy` | 13 / 33 / 30 |
| `sell` | 11 / 30 / 23 |

### pivot_st

Pivot Point SuperTrend: ATR bands around a centre line built from confirmed pivots; supertrend-style flips.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend` | +1 | -1 | - | up-trend / down-trend state; starts as up-trend; stays so until the bands exist |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| state flip (alert; label shown by default) | `buy` | `sell` | buy = state turns from down to up; sell = state turns from up to down |

**Zones (3)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| trailing band | trailing band | `trail` | flip_up = `buy`, flip_down = `sell` | lower band while the state is up, upper band while it is down (tup / tdown hold the two bands on every bar) |
| pivot support / resistance | pivot level | `support`, `resistance` | resistance_born = `ph_mark`, support_born = `pl_mark` | price of the last confirmed pivot low / pivot high, carried forward from the confirming bar; the script only draws them when its support / resistance switch is on (default off) |
| pivot centre line | moving average line | `center` | none | running weighted centre of the confirmed pivots (old value weight 2, new pivot weight 1); drawn only when its switch is on (default off) |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the bands need the ATR (first value on bar atr_period-1) AND the first confirmed pivot (earliest bar 2*pivot_period, one pivot after the other kind may follow later); until both exist the trail is undefined and the state stays up. Formula: max(atr_period - 1, 2 * pivot_period + wait for the first pivot) = 9 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 9 / 9 / 9; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- Every pivot output is placed on the CONFIRMING bar (pivot_period bars after the pivot bar). The script draws the pivot marks and the support / resistance circles pivot_period bars earlier (display only); the rebuild does not.
- When a pivot high and a pivot low are confirmed on the same bar only the high enters the centre line (the script's own choice).
- ph / pl (pivot prices on the confirming bar) are value outputs, not events; ph_mark / pl_mark are the matching flags.

**Outputs of kind state or mark that no role uses (with the reason)**

- `buy_label`: identical to buy at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `sell_label`: identical to sell at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `change`: either-direction event: equals buy or sell (one flag for both); not a buy / sell pair
- `line_state`: colour of the trailing line: equals the state except that it is 0 on a flip bar and on the first bar (150 bars differ from trend on EURUSD D1); colour only

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `trend` | 0 / 0 / 0 |
| `trail` | 9 / 9 / 9 |
| `line_state` | 1 / 1 / 1 |
| `tup` | 9 / 9 / 9 |
| `tdown` | 9 / 9 / 9 |
| `center` | 7 / 6 / 9 |
| `ph` | 9 / 6 / 9 |
| `pl` | 7 / 10 / 11 |
| `ph_mark` | 9 / 6 / 9 |
| `pl_mark` | 7 / 10 / 11 |
| `resistance` | 9 / 6 / 9 |
| `support` | 7 / 10 / 11 |
| `buy` | 37 / 141 / 41 |
| `sell` | 20 / 126 / 25 |
| `buy_label` | 37 / 141 / 41 |
| `sell_label` | 20 / 126 / 25 |
| `change` | 20 / 126 / 25 |

### ott

Optimized Trend Tracker: a trailing line of an adaptive moving average, pushed away by a percentage; three groups of marks.

**Direction states (3)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `dir` | +1 | -1 | - | internal direction of the trailing band (decides which stop is used); starts as up |
| `ott_color` | +1 | -1 | - | colour of the OTT line: up (green) when the line is above its value one bar earlier, down (red) otherwise, also while undefined |
| `fill_state` | +1 | -1 | 0 | highlight fill: up while the moving average is above the current OTT value, down while below, 0 otherwise |

**Signal pairs (3)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| moving average crosses the OTT line (the marks drawn by default) | `line_buy` | `line_sell` | buy = moving average crosses over the OTT line; sell = crosses under. The only mark group switched on by default |
| price crosses the OTT line | `price_buy` | `price_sell` | buy = source crosses over the OTT line; sell = crosses under. Mark group switched off by default |
| OTT line changes colour | `ott_up` | `ott_down` | buy = OTT line turns up (its value two bars old crosses over the one three bars old); sell = turns down. Mark group switched off by default |

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| OTT line | trailing band | `ott_line` | ma_cross_up = `line_buy`, ma_cross_down = `line_sell`, price_cross_up = `price_buy`, price_cross_down = `price_sell` | the plotted OTT line = OTT value of two bars earlier (0 where undefined); ott2 is the same series with NaN instead of 0 and is the one all marks use |
| support line (moving average) | moving average line | `mavg` | none | the selected moving average (default type VAR, length 2); drawn only when its switch is on |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the default adaptive average (type VAR) starts at 0 and stays 0 until its nine-bar rolling sums exist (first moving value on bar 8); after that it climbs from 0 to the price, so the first bars are an artefact of the start. OTT value is read 2 and 3 bars back by the marks. Formula: 9 - 1 (nine-bar sums of the VAR average); signals read OTT 2 / 3 bars old, so add 2 / 3 for the first clean values = 8 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 8 / 8 / 8; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- Marks that appear in the first bars (first colour-change mark at bar 10 on all three pairs) are produced while the average still climbs from 0; the code gives no figure for when the climb ends.
- The marks are exposed without their display switches; by default only the moving-average group would be visible on a chart.
- mt = trailing stop before the percentage push; ott = OTT of the current bar (used for label height); ott3 = OTT three bars old. Lines not listed as zones.

**Outputs of kind state or mark that no role uses (with the reason)**

- `ott_flip`: either-direction event: equals buy or sell (one flag for both); not a buy / sell pair
- `line_cross`: either-direction event: equals buy or sell (one flag for both); not a buy / sell pair (moving average crossing the OTT line)
- `price_cross`: either-direction event: equals buy or sell (one flag for both); not a buy / sell pair (price crossing the OTT line)

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `mavg` | 0 / 0 / 0 |
| `ott` | 0 / 0 / 0 |
| `ott_line` | 0 / 0 / 0 |
| `ott2` | 2 / 2 / 2 |
| `ott3` | 3 / 3 / 3 |
| `mt` | 0 / 0 / 0 |
| `dir` | 0 / 0 / 0 |
| `ott_color` | 0 / 0 / 0 |
| `fill_state` | 8 / 8 / 8 |
| `ott_up` | 10 / 10 / 10 |
| `ott_down` | 50 / 34 / 28 |
| `ott_flip` | 10 / 10 / 10 |
| `line_buy` | 8 / 8 / 8 |
| `line_sell` | 46 / 31 / 25 |
| `line_cross` | 8 / 8 / 8 |
| `price_buy` | 65 / 33 / 30 |
| `price_sell` | 42 / 30 / 24 |
| `price_cross` | 42 / 30 / 24 |

### hull_suite

Hull Suite: Hull moving average of the close drawn as two lines (now and two bars earlier) with colour by slope.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `hull_color` | +1 | -1 | - | line colour: up (green) while the Hull value is above its value two bars earlier, down (red) otherwise; also red while undefined |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| Hull lines cross (alerts only, no label mark) | `up` | `down` | up = the first line crosses over the second; down = the second crosses over the first |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| Hull band | moving average line | `mhull`, `shull` | cross_up = `up`, cross_down = `down` | the Hull average (mhull) and the same series two bars earlier (shull); the script fills the area between them |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no condition on the default path (the optional higher-bar-size input is not available).

**Start-up:** nested weighted averages: length-1 bars for the first, round(sqrt(length))-1 more for the outer one; the second line is the same series shifted two bars. Formula: length - 1 + round(sqrt(length)) - 1 + 2 = 62 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 62 / 62 / 62; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** use_htf=True (show the Hull value from a higher bar size): raises NotImplementedError

**Notes**

- Half-length for an odd length is taken as a cut (floor) by assumption (frac_len switch); the default length 55 is odd, so this assumption is active at the defaults (mhull differs between 27 and 28 as half length).
- The script has no label marks; the cross events are its alerts.

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `mhull` | 60 / 60 / 60 |
| `shull` | 62 / 62 / 62 |
| `hull_color` | 0 / 0 / 0 |
| `up` | 74 / 81 / 98 |
| `down` | 85 / 105 / 65 |

### ai_neural_trend

AI Neural Trend Predictor: Hull average plus / minus ATR as a ratcheting line (no learning despite the name), with a dashboard rule.

**Direction states (2)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend_dir` | +1 | -1 | - | up / down state; flips when the close ends beyond the line; starts up |
| `ai_suggestion` | +1 | -1 | 0 | dashboard suggestion: 0 (a no-trade warning) while the choppiness ratio is below 0.8, otherwise the same as trend_dir |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| state flip (mark and alert) | `buy` | `sell` | buy = state turns from down to up; sell = state turns from up to down |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| ratcheting line | trailing band | `ai_line` | flip_up = `buy`, flip_down = `sell` | up state: line rises only, below price; down state: line falls only, above price; the flip happens when the close crosses the line |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** line needs the Hull average (length ai_speed: ai_speed-1 bars plus round(sqrt(ai_speed))-1) and the ATR (bar atr_len-1); the choppiness ratio needs a 50-bar average of the true range (first value on bar 50), before that is_choppy is 0. Formula: max(ai_speed - 1 + round(sqrt(ai_speed)) - 1 [16 for the line], 50 [choppiness ratio]) = 50 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 50 / 50 / 50; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- QUESTION: ai_suggestion is trend_dir switched to 0 by the choppiness rule; is it a separate direction test or a filter on trend_dir? Listed as a direction entry (kind side).
- volatility_ratio / is_choppy / ai_suggestion are shown by the script only on the last bar (dashboard) but are computed on every bar and are exposed per bar.
- The line depends on the first bar of history only until the first flip (ratchet), then on the ATR memory only.

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `ai_line` | 16 / 16 / 16 |
| `trend_dir` | 0 / 0 / 0 |
| `buy` | 28 / 113 / 32 |
| `sell` | 23 / 109 / 25 |
| `volatility_ratio` | 50 / 50 / 50 |
| `is_choppy` | 0 / 0 / 0 |
| `ai_suggestion` | 0 / 0 / 0 |

### alphatrend

AlphaTrend: stepping line placed under / over price by a multiple of the average range, side chosen by money flow (or RSI without volume).

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend` | +1 | -1 | 0 | fill colour: up while the line is above its value two bars earlier (if equal, decided by the older pair), down otherwise; 0 where the fill is not drawn (line or its copy undefined) |

**Signal pairs (3)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| raw cross of the line and its two-bar-old copy | `buy_cross` | `sell_cross` | buy = line crosses over its two-bar-old copy; sell = crosses under (before the script's label filter) |
| filtered label mark | `buy_label` | `sell_label` | same crosses but only if the other kind of cross happened after the previous cross of the same kind (bars-since test) and the show-signals switch is on (default on); identical to the 'potential' alerts at the defaults |
| 'confirmed' alert | `alert_buy_conf` | `alert_sell_conf` | fires one bar after the potential alert, comparing the previous bar's counter with the CURRENT other counter (as the script writes it) |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| AlphaTrend line | trailing band | `alphatrend`, `alphatrend_lag2` | price_crosses_line = `alert_price_cross`, candle_above_line = `alert_candle_over`, candle_below_line = `alert_candle_under` | the stepping line (blue) and its copy two bars later (red); the script's marks of price against the line are three alerts: close crosses it either way, a candle's low crosses over it, a candle's high crosses under it |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the range is a plain average of the true range, which is undefined on bar 0, so the line first exists on bar `period`; the lagged copy and the fill state need two bars more. Formula: period + 2 = 16 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 16 / 16 / 16; check: equal on all three pairs.

**Uses volume at the defaults:** yes. the money flow index of the typical price decides the side of the line; the script's own switch for charts without volume replaces it by an RSI (no_volume=True). Tick volume differs from the platform's volume, which can flip the side on some bars and, because the line has memory, change it from there on Affected: `flow_index`, `flow_up`, `alphatrend`, `alphatrend_lag2`, `trend`, `buy_cross`, `sell_cross`, `buy_label`, `sell_label`, `buy_label_level`, `sell_label_level`, `alert_buy`, `alert_sell`, `alert_buy_conf`, `alert_sell_conf`, `alert_price_cross`, `alert_candle_over`, `alert_candle_under`, `alert_price_cross_c`, `alert_candle_over_c`, `alert_candle_under_c`.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- QUESTION: alert_candle_over / alert_candle_under (a candle's low crosses over the line / its high crosses under it) are an over / under pair in the script but are listed as zone events (price against the line); should they also count as a signal pair?
- The first buy label needs an earlier buy cross AND an earlier sell cross (counters undefined until the first event), so labels start later than the raw crosses.
- The line can sit at exactly 0.0 for a stretch at the start (previous value replaced by 0 and the 'keep lower' rule), see open points.
- At the defaults alert_buy / alert_sell equal buy_label / sell_label; alert_buy_conf equals alert_buy shifted one bar on the three standard pairs; the three '_c' alerts equal their plain versions shifted one bar (checked).

**Outputs of kind state or mark that no role uses (with the reason)**

- `alert_buy`: identical to buy_label at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `alert_sell`: identical to sell_label at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs
- `alert_price_cross_c`: same test as alert_price_cross on the previous bar's values = the same event one bar later (checked equal to the shifted series)
- `alert_candle_over_c`: same as alert_candle_over one bar later (checked)
- `alert_candle_under_c`: same as alert_candle_under one bar later (checked)

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `alphatrend` | 14 / 14 / 14 |
| `alphatrend_lag2` | 16 / 16 / 16 |
| `range_sma` | 14 / 14 / 14 |
| `flow_index` | 13 / 13 / 13 |
| `flow_up` | 0 / 0 / 0 |
| `trend` | 16 / 16 / 16 |
| `buy_cross` | 17 / 21 / 32 |
| `sell_cross` | 23 / 111 / 79 |
| `buy_label` | 32 / 115 / 98 |
| `sell_label` | 42 / 126 / 119 |
| `buy_label_level` | 32 / 115 / 98 |
| `sell_label_level` | 42 / 126 / 119 |
| `alert_buy` | 32 / 115 / 98 |
| `alert_sell` | 42 / 126 / 119 |
| `alert_buy_conf` | 33 / 116 / 99 |
| `alert_sell_conf` | 43 / 127 / 120 |
| `alert_price_cross` | 18 / 30 / 70 |
| `alert_candle_over` | 27 / 34 / 72 |
| `alert_candle_under` | 19 / 36 / 77 |
| `alert_price_cross_c` | 19 / 31 / 71 |
| `alert_candle_over_c` | 28 / 35 / 73 |
| `alert_candle_under_c` | 20 / 37 / 78 |

### cm_ultima

Ultimate MA (multi-time-frame moving average, two averages, eight types).

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `ma_dir` | +1 | -1 | 0 | slope of the first average: up if it is at or above its value `smoothing` bars back, down if below, 0 while undefined |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| candle crosses the first average | `price_cross_up_1` | `price_cross_dn_1` | up = open below and close above the average; down = open above and close below. The script only highlights the bar, and only if its switch is on (default off) |
| candle crosses the second average | `price_cross_up_2` | `price_cross_dn_2` | same for the second average; switch default off |

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| first moving average | moving average line | `ma1` | candle_up_through = `price_cross_up_1`, candle_down_through = `price_cross_dn_1` | default type 1 (simple average), length 20; the thick line |
| second moving average | moving average line | `ma2` | candle_up_through = `price_cross_up_2`, candle_down_through = `price_cross_dn_2` | default type 1, length 50; drawn as circles only when its switch is on, always computed |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: default path uses the chart's own bar size (the different-time-frame setting is not available).

**Start-up:** simple averages start on bar length-1 (20 and 50 bars); the slope state needs `smoothing` more bars; other average types start differently (Hull later, EMA on bar 0). Formula: max(length - 1 + smoothing, length2 - 1) = 49 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 49 / 49 / 49; check: equal on all three pairs.

**Uses volume at the defaults:** no. only if an average is set to the volume-weighted type (type 5): ma1 / ma2 and everything built on them.

**Switches of the original that the rebuild does not support:** use_current_res=False (use a different time frame for the averages): raises NotImplementedError

**Notes**

- Quirk of the original kept literally: with the second average set to type 7 it equals the FIRST average's TEMA with the first length.
- Quirk: the colour of the second average follows the slope of the FIRST average.
- The script has no version line (platform version 1); na comparisons are assumed false.
- QUESTION: ma_cross (the two averages cross, either direction, drawn as a cross symbol if its switch is on) has no up / down split in the code; listed in unused. Its direction could be read from ma1 versus ma2 by the lead.

**Outputs of kind state or mark that no role uses (with the reason)**

- `ma_cross`: the two averages cross in either direction (one flag, drawn as a cross symbol if its switch is on); no buy / sell split in the code
- `ma1_color`: colour state of ma1: equals ma_dir at the default (colouring switch on), 0 when the switch is off
- `ma2_color`: colour of the second average, which the script takes from the FIRST average's slope: equals ma_dir at the default

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `ma1` | 19 / 19 / 19 |
| `ma2` | 49 / 49 / 49 |
| `ma_dir` | 21 / 21 / 21 |
| `ma1_color` | 21 / 21 / 21 |
| `ma2_color` | 21 / 21 / 21 |
| `price_cross_up_1` | 141 / 63 / 19 |
| `price_cross_dn_1` | 27 / 58 / 21 |
| `price_cross_up_2` | 76 / 75 / 85 |
| `price_cross_dn_2` | 157 / 120 / 99 |
| `ma_cross` | 57 / 126 / 88 |
| `ma_cross_level` | 57 / 126 / 88 |

### cm_slingshot

Sling Shot: two EMAs (62 / 38, fixed), trend by their order, pullback and conservative entry marks.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend` | +1 | -1 | 0 | up while the fast EMA is at or above the slow EMA, down while below, 0 if undefined |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| aggressive pullback | `pullback_up` | `pullback_dn` | up = fast above slow and close below the fast EMA (bar highlight, alert to a possible long); down = mirror |
| conservative entry | `entry_up` | `entry_dn` | up = fast above slow, previous close below the fast EMA and this close above it (arrow, optional letter B); down = mirror (optional letter S) |

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| fast EMA | moving average line | `ema_fast` | pullback_up = `pullback_up`, pullback_dn = `pullback_dn`, entry_up = `entry_up`, entry_dn = `entry_dn` | all marks of the script are tests of price against this line |
| slow EMA | moving average line | `ema_slow` | none | the thick line; no mark of its own |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** both EMAs are seeded with the first close and defined from bar 0; their values depend on the history length in the usual EMA way (the code states no minimum). Formula: 0 (EMA seeded on bar 0; the slow length 62 sets only how fast the seed is forgotten) = 0 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 0 / 0 / 0; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- The two EMA lengths are fixed in the script (not inputs).
- The letters B / S are off by default; letter_b_level / letter_s_level exist on every entry bar regardless.
- The 'only choose one' input of the script is never read.

**Outputs of kind state or mark that no role uses (with the reason)**

- `ma_state`: line colour state: equals trend except on exact equality (bar 0) where it is 0; colour only

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `ema_slow` | 0 / 0 / 0 |
| `ema_fast` | 0 / 0 / 0 |
| `trend` | 0 / 0 / 0 |
| `ma_state` | 1 / 1 / 1 |
| `pullback_up` | 152 / 8 / 78 |
| `pullback_dn` | 33 / 185 / 32 |
| `entry_up` | 154 / 1 / 80 |
| `entry_dn` | 1 / 191 / 1 |
| `letter_b_level` | 154 / 1 / 80 |
| `letter_s_level` | 1 / 191 / 1 |

### nw_rqk

Nadaraya-Watson rational-quadratic kernel estimate of the close, coloured by slope or by a crossing with a second, narrower estimate.

**Direction states (2)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `rate_state` | +1 | -1 | 0 | colour by slope (the script's default colouring): up while the estimate is above its value one bar back, down otherwise; 0 while undefined |
| `cross_state` | +1 | -1 | 0 | colour by crossing (script option 'smooth colours', default off): up while the narrow estimate is above the main one, down otherwise; 0 while undefined |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| slope turns (colour change) | `bullish_change` | `bearish_change` | bullish = slope turns up (rising now, falling one bar ago); bearish = turns down. These are the script's colour-change alerts at the default colouring |
| estimate crossing (smooth-colour mode) | `bullish_cross` | `bearish_cross` | bullish = narrow estimate crosses over the main one; bearish = crosses under. These are the script's colour-change alerts when 'smooth colours' is on |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| kernel estimate | moving average line | `yhat1` | none | the plotted line, a smoothed price curve; the script marks nothing at it |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the estimate sums the current and the previous start_bar+1 bars; any missing bar makes it undefined, so it exists from bar start_bar+1 (index 26), independent of the loaded history length; the slope events need three consecutive values. Formula: start_bar + 1 = 26 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 26 / 26 / 26; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- The script's two alert variables are named opposite to what they hold; the keys alert_turn_bearish / alert_turn_bullish follow the alert's meaning. alert_stream (a value, not an event) has the sign reversed (-1 on the bullish alert, +1 on the bearish): do not read it as the new direction.
- At the default colouring alert_turn_bullish equals bullish_change and alert_turn_bearish equals bearish_change; in smooth mode they equal the cross events (checked for the default only).

**Outputs of kind state or mark that no role uses (with the reason)**

- `trend`: colour state of the chosen mode: equals rate_state at the default (smooth_colors False) and cross_state if smooth_colors is True
- `alert_turn_bearish`: identical to bearish_change at the default colouring (equals bearish_cross in smooth mode)
- `alert_turn_bullish`: identical to bullish_change at the default colouring (equals bullish_cross in smooth mode)

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `yhat1` | 26 / 26 / 26 |
| `yhat2` | 26 / 26 / 26 |
| `trend` | 26 / 26 / 26 |
| `rate_state` | 26 / 26 / 26 |
| `cross_state` | 26 / 26 / 26 |
| `bullish_change` | 28 / 63 / 32 |
| `bearish_change` | 29 / 58 / 70 |
| `bullish_cross` | 32 / 67 / 35 |
| `bearish_cross` | 47 / 60 / 76 |
| `alert_turn_bearish` | 29 / 58 / 70 |
| `alert_turn_bullish` | 28 / 63 / 32 |
| `alert_stream` | 0 / 0 / 0 |

### zlma_levels

Zero-Lag MA Trend Levels: zero-lag average against an EMA, a box at every cross, retest arrows.

**Direction states (3)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `zlma_dir` | +1 | -1 | 0 | colour of the zero-lag line: up if above its value 3 bars back, down if below, 0 if equal or undefined |
| `ema_state` | +1 | -1 | - | colour of the EMA line and fill: up while the EMA is below the zero-lag line, down otherwise (no third state) |
| `box_side` | +1 | -1 | 0 | side of the latest box: up box after an up cross, down box after a down cross, 0 before the first one |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| zero-lag line crosses the EMA | `signal_up` | `signal_dn` | up = zero-lag line crosses over the EMA (diamond, new box); down = crosses under |
| retest arrow | `retest_up` | `retest_dn` | up = low crosses over the box top, no cross on this or the previous bar, EMA below the zero-lag line; down = high crosses under the box bottom, EMA above. Drawn on the previous bar, event kept on the creating bar |

**Zones (3)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| zero-lag line | moving average line | `zlma` | none | the plotted line |
| EMA line | moving average line | `ema` | none | the plotted line |
| trend box | box | `box_top`, `box_bottom` | retest_up = `retest_up`, retest_dn = `retest_dn` | up box: from zero-lag value down by ATR(200); down box: from zero-lag value up by ATR(200); held until the next cross; the script's own retest arrows are tests against these edges |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the box height is ATR(200), first value on bar 199; a cross before that gives a box with one undefined edge; the average and EMA start on bar 0. Formula: atr_len - 1 = 199 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 199 / 199 / 199; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- Switch show_levels (default on) gates the box and the retest arrows; off gives neither.
- In the original the retest conditions live in a local scope; the output-only copy recomputes them (a mismatch there is first a question of the copy).
- Before the ATR exists a box has one undefined edge (up box: bottom; down box: top).

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `zlma` | 0 / 0 / 0 |
| `ema` | 0 / 0 / 0 |
| `zlma_dir` | 3 / 3 / 3 |
| `ema_state` | 0 / 0 / 0 |
| `signal_up` | 36 / 1 / 38 |
| `signal_dn` | 1 / 108 / 1 |
| `atr_level` | 199 / 199 / 199 |
| `box_top` | 36 / 1 / 38 |
| `box_bottom` | 1 / 108 / 1 |
| `box_side` | 1 / 1 / 1 |
| `retest_dn` | 313 / 125 / 86 |
| `retest_up` | 126 / 3 / 178 |
| `retest_dn_level` | 313 / 125 / 86 |
| `retest_up_level` | 126 / 3 / 178 |

### tma_overlay

TMA overlay: four smoothed averages (21 / 50 / 100 / 200), trend fill by EMA(2) vs the 200, three-bar strike and engulfing marks, session shading.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend_fill` | +1 | -1 | 0 | fill colour: up while EMA(2) is above the 200 average, down while below, 0 if equal or undefined |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| three-bar strike | `strike_bull` | `strike_bear` | bullish = three closes below their opens (3, 2, 1 bars back) and this close above the open one bar back; bearish = mirror |
| engulfing candle (also alerts) | `engulf_bull` | `engulf_bear` | bullish = open at or below the previous close and below the previous open, close above the previous open; bearish = mirror |

**Zones (4)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| smoothed average 21 | moving average line | `smma_21` | none | white line |
| smoothed average 50 | moving average line | `smma_50` | none | green line |
| smoothed average 100 | moving average line | `smma_100` | none | yellow line (the script has a switch to hide it, default on) |
| smoothed average 200 | moving average line | `smma_200` | none | red line |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no restriction in the code; the two session flags are only meaningful on intraday bars (on daily bars they are 0 almost everywhere).

**Start-up:** each smoothed average starts with a simple-average seed on bar len-1, then recurses; the slowest (200) starts on bar 199 and also defines the trend fill. Formula: len4 - 1 = 199 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 199 / 199 / 199; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- session_analysis / session_main are TIME windows (kind value, 1 inside the shaded session in the local time of the chosen zone, default America/Chicago), not price levels; they are not counted as zones.
- QUESTION: the rebuild's own output description tags session_analysis / session_main 'zone role (time filter)'; the lead decides whether a time filter belongs in the zone count (not counted here). Also: should the four averages count as four zones or as one ribbon?
- The session flags need bar open times as true UTC seconds and the platform's time-zone rules; if the project's time stamps are broker time, the flags must not be used until the offset is known.
- ema_2 is an invisible line used only for the fill; not listed as a zone.
- The averages and the 21 / 50 / 100 / 200 lengths are fixed in the script.

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `smma_21` | 20 / 20 / 20 |
| `smma_50` | 49 / 49 / 49 |
| `smma_100` | 99 / 99 / 99 |
| `smma_200` | 199 / 199 / 199 |
| `ema_2` | 0 / 0 / 0 |
| `trend_fill` | 199 / 199 / 199 |
| `strike_bull` | 14 / 32 / 27 |
| `strike_bear` | 47 / 18 / 68 |
| `engulf_bull` | 63 / 15 / 14 |
| `engulf_bear` | 161 / 8 / 12 |
| `session_analysis` | 0 / 0 / 0 |
| `session_main` | 0 / 0 / 0 |

### ml_adaptive_st

ML Adaptive SuperTrend: supertrend whose ATR is replaced by the nearest of three volatility centres found by clustering the last train_len ATR values.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend` | +1 | -1 | - | up-trend / down-trend (the script's own value is the reverse sign: -1 up, +1 down); never undefined |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| trend shift (mark and alert) | `buy` | `sell` | buy = up-trend begins (green mark); sell = down-trend begins (red mark) |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| supertrend line | trailing band | `up_line`, `dn_line` | flip_up = `buy`, flip_down = `sell` | lower band in an up-trend (plotted where the close is above the line), upper band in a down-trend; st_line holds the line on every bar |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the clustering window needs train_len ATR values and the ATR starts on bar atr_len-1; the highest / lowest ATR over the window is undefined until bar atr_len-1+train_len-1, so the centre, the bands and everything after are undefined before that. Formula: atr_len - 1 + train_len - 1 = 108 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 108 / 108 / 108; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- The script imports a platform library under the name of the built-in namespace and calls five functions with that prefix; the rebuild treats them as the built-ins (open point; the library source is not held).
- The line has a ratchet memory that never forgets, so a different first loaded bar can shift the line for a long time.
- Volatility-regime alerts (cluster changes to high / medium / low) are listed in unused: they are regime marks, not buy / sell marks. The low-volatility alert is declared twice in the source.

**Outputs of kind state or mark that no role uses (with the reason)**

- `dir_raw`: the script's own direction value: exactly the reverse sign of trend (checked)
- `vol_high_alert`: volatility-regime change (cluster became the high one); not directional
- `vol_mid_alert`: volatility-regime change (medium); not directional
- `vol_low_alert`: volatility-regime change (low); not directional

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `trend` | 0 / 0 / 0 |
| `dir_raw` | 0 / 0 / 0 |
| `st_line` | 0 / 0 / 0 |
| `up_line` | 0 / 0 / 0 |
| `dn_line` | 108 / 108 / 108 |
| `buy` | 118 / 138 / 151 |
| `sell` | 153 / 164 / 196 |
| `vol_high_alert` | 108 / 255 / 172 |
| `vol_mid_alert` | 168 / 139 / 151 |
| `vol_low_alert` | 216 / 108 / 108 |
| `cluster` | 0 / 0 / 0 |
| `atr` | 9 / 9 / 9 |
| `assigned_centroid` | 108 / 108 / 108 |
| `centroid_high` | 108 / 108 / 108 |
| `centroid_mid` | 108 / 108 / 108 |
| `centroid_low` | 108 / 108 / 108 |
| `size_high` | 0 / 0 / 0 |
| `size_mid` | 0 / 0 / 0 |
| `size_low` | 0 / 0 / 0 |
| `iterations` | 0 / 0 / 0 |
| `atr_max` | 108 / 108 / 108 |
| `atr_min` | 108 / 108 / 108 |

### ai_st_knn

AI SuperTrend (k-nearest-neighbour vote on four normalised features decides which SuperTrend flips are confirmed).

**Direction states (2)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `major_side` | +1 | -1 | 0 | lasting AI-confirmed state (the plotted up / down lines): changes only on a confirmed flip or a raw probability signal; 0 until the first confirmation |
| `trend` | +1 | -1 | - | state of the built-in SuperTrend (up = its direction value -1) |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| major (AI-confirmed) mark and alerts | `major_long` | `major_short` | long = major_side turns above 0; short = turns below 0 (a jump from short to long gives only the long mark) |
| SuperTrend flip circle | `st_long_mark` | `st_short_mark` | long = built-in SuperTrend turns up; short = turns down (circle at the line, drawn whether or not the vote confirms it) |

**Zones (1)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| SuperTrend line (plotted by major side) | trailing band | `up_line`, `dn_line` | st_flip_up = `st_long_mark`, st_flip_down = `st_short_mark` | the built-in SuperTrend line (st_line, every bar) shown only where major_side is up (up_line) or down (dn_line) |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** features are normalised over norm_window bars twice in a row (z-score of each feature, then of the combined components), plus the lengths of the features themselves; the vote itself starts after norm_window+stride bars, but a component first exists only at 2*norm_window + 2*stride + max(rsi_len + signal_len, chop_len) (pc3 is the last one). The 101 stored samples all hold a component only about 1000 bars later (open points). Formula: 2 * norm_window + 2 * stride + max(rsi_len + signal_len, chop_len) = 2050 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 2050 / 2050 / 2050; check: equal on all three pairs.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- measured_first_probability = first bar with prob_up + prob_down > 0 (the vote produced a probability), measured in the same run.
- QUESTION: last_signal_dir (direction of the last gated probability signal, internal gate state) and bar_bias (+1 when prob_up > prob_down, else -1: the bar-colour side) are lasting up / down states of kind side; left in unused until the lead says whether they are direction tests.
- QUESTION: raw_long / raw_short (probability crosses the threshold, before the gate) and long_signal / short_signal (after the gate) are internal flags that the script does not plot; left in unused. major_long / major_short are the script's alerts and marks.
- The up / down lines follow major_side, not the built-in SuperTrend direction, so they appear only after the first confirmation.

**Outputs of kind state or mark that no role uses (with the reason)**

- `last_signal_dir`: internal gate state (direction of the last accepted probability signal): question for the lead
- `target`: training label of the bar (reverse of the SuperTrend direction, 0 if the direction was not constant over six bars): not a direction of the market
- `bar_bias`: bar-colour side from the vote (+1 if prob_up > prob_down, else -1): question for the lead
- `raw_long`: internal flag, not plotted: probability crossed the threshold before the last-direction gate
- `raw_short`: internal flag, not plotted: mirror
- `long_signal`: internal flag after the gate, not plotted by the script
- `short_signal`: internal flag after the gate, not plotted by the script

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `major_side` | 2210 / 2255 / 2183 |
| `trend` | 0 / 0 / 0 |
| `last_signal_dir` | 2155 / 2255 / 2183 |
| `target` | 0 / 0 / 0 |
| `bar_bias` | 0 / 0 / 0 |
| `major_long` | 2418 / 2255 / 2183 |
| `major_short` | 2210 / 2297 / 2861 |
| `st_long_mark` | 14 / 17 / 32 |
| `st_short_mark` | 19 / 103 / 78 |
| `raw_long` | 2418 / 2255 / 2183 |
| `raw_short` | 2155 / 2297 / 2861 |
| `long_signal` | 2418 / 2255 / 2183 |
| `short_signal` | 2155 / 2297 / 2861 |
| `st_line` | 9 / 9 / 9 |
| `up_line` | 2418 / 2255 / 2183 |
| `dn_line` | 2210 / 2297 / 2861 |
| `st_long_level` | 14 / 17 / 32 |
| `st_short_level` | 19 / 103 / 78 |
| `prob_up` | 0 / 0 / 0 |
| `prob_down` | 0 / 0 / 0 |
| `bar_conf` | 0 / 0 / 0 |
| `knn_count` | 0 / 0 / 0 |
| `pc1` | 2030 / 2030 / 2030 |
| `pc2` | 2040 / 2040 / 2040 |
| `pc3` | 2050 / 2050 / 2050 |
| `pc4` | 2034 / 2034 / 2034 |

### ml_nn_engine

ML Neural Network Engine: online-trained small network blended with a fixed structural score gives a bull probability; a long / cash state machine.

**Direction states (1)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `model_long` | +1 | - | 0 | confirmed position state: 1 = long, 0 = cash (flat, not short); the script's variable starts long |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| long entry pulse | `long_entry` | none | cash to long transition (long pulse mark and alert). The script has no sell mark: the opposite transition is the move to cash, listed in own_exit |

**Zones (4)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| halo band | price band | `halo_upper`, `halo_lower` | long_pulse = `long_entry`, cash_pulse = `cash_exit` | EMA34 plus / minus a width that grows with confidence and risk; the long pulse circle is drawn at the lower edge, the cash pulse at the upper edge |
| neural axis (EMA 34) | moving average line | `axis` | none | plotted line, coloured by state |
| structure line EMA 120 | moving average line | `ema120` | none | optional structure line; also part of the exit / entry / crisis conditions |
| structure line EMA 250 | moving average line | `ema250` | none | optional structure line; part of the exit condition |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** move to cash (`cash_exit`): long to cash transition (cash pulse mark and alert); also forced at once by a crisis alarm

**Bar sizes allowed with the published settings:** daily only. Reason: the script stops with a runtime error on any chart that is not a one-day chart; the rebuild raises RuntimeError unless enforce_daily=False (then it runs on any bar size and all lengths become bar counts, not days).

**Start-up:** the features are ready from bar 14 (the RSI slope); the network is trained from bar norm_len + horizon + 60 + 1 on (one step per bar, weights from fixed start values, never reset); its weight in the blend ramps with the number of resolved samples until `warm` samples (150) are resolved, so the model changes for a few hundred bars; before 169 the probability comes from the structural score only. Formula: norm_len + horizon + 60 + 1 (first training bar); full network weight after `warm` resolved samples more = 169 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 169 / 169 / 169; check: equal on all three pairs.

Measured under: EURUSD D1 with the published defaults; XAUUSD H4 and NAS100 H1 with enforce_daily=False (the daily-only refusal switched off); all other values default.

**Uses volume at the defaults:** yes. one of the six network features (candle pressure) is the body share times the relative volume, so everything downstream of the network depends on volume (tick volume here, the platform's volume on the chart). Not downstream: axis, ema120, ema250, return10, drawdown63, vol_ratio, fast_drop_thr, structural, the crisis legs / alarm / alert Affected: `f_pressure`, `neural_out`, `combined`, `bull_prob`, `neural_risk`, `live_skill`, `neural_influence`, `confidence`, `raw_entry`, `raw_exit`, `model_long`, `watch`, `display_state`, `long_entry`, `cash_exit`, `entry_count`, `exit_count`, `halo_upper`, `halo_lower`, `long_pulse_level`, `cash_pulse_level`, `model_equity`, `model_max_dd`.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- Measured with enforce_daily=False on XAUUSD H4 and NAS100 H1 (daily-only refusal switched off); EURUSD D1 with the default.
- model_equity / hold_equity / model_max_dd / hold_max_dd are the script's own audit display (data-window plots), not a result of ours; no performance statement is made from them.
- QUESTION: watch (1 while long and (raw exit or risk >= 0.55)) is a lasting state of kind side but a warning, not a direction; left in unused.
- QUESTION: crisis_alarm / crisis_alert / crisis_fast_leg / crisis_slow_leg (stress marks that force cash) and raw_entry / raw_exit (unconfirmed conditions) are not buy / sell marks; left in unused.
- The learned state depends on the first bar of history (no reset), so values depend on where the data start.

**Outputs of kind state or mark that no role uses (with the reason)**

- `watch`: warning flag while long (not a direction): question for the lead
- `crisis_alarm`: risk filter state (background colour; forces cash): not a buy / sell mark
- `crisis_alert`: start of a crisis stress (alert): not a buy / sell mark
- `crisis_fast_leg`: first leg of the crisis condition (fast drop with high ATR ratio): part of the filter
- `crisis_slow_leg`: second leg of the crisis condition (deep drawdown below EMA120 with high ATR ratio): part of the filter
- `raw_entry`: unconfirmed entry condition (needs several confirmations before long_entry): not a mark
- `raw_exit`: unconfirmed exit condition: not a mark

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `model_long` | 0 / 0 / 0 |
| `watch` | 14 / 421 / 15 |
| `display_state` | 0 / 0 / 0 |
| `long_entry` | 130 / 474 / 45 |
| `cash_exit` | 15 / 422 / 16 |
| `crisis_alarm` | 572 / none / 11549 |
| `crisis_alert` | 572 / none / 11549 |
| `crisis_fast_leg` | none / none / 11549 |
| `crisis_slow_leg` | 572 / none / none |
| `raw_entry` | 39 / 15 / 35 |
| `raw_exit` | 14 / 421 / 15 |
| `axis` | 0 / 0 / 0 |
| `halo_upper` | 14 / 14 / 14 |
| `halo_lower` | 14 / 14 / 14 |
| `long_pulse_level` | 130 / 474 / 45 |
| `cash_pulse_level` | 15 / 422 / 16 |
| `ema120` | 0 / 0 / 0 |
| `ema250` | 0 / 0 / 0 |
| `bull_prob` | 14 / 14 / 14 |
| `neural_risk` | 14 / 14 / 14 |
| `neural_out` | 0 / 0 / 0 |
| `combined` | 14 / 14 / 14 |
| `structural` | 14 / 14 / 14 |
| `live_skill` | 169 / 169 / 169 |
| `neural_influence` | 0 / 0 / 0 |
| `resolved_samples` | 0 / 0 / 0 |
| `confidence` | 14 / 14 / 14 |
| `entry_count` | 0 / 0 / 0 |
| `exit_count` | 0 / 0 / 0 |
| `entry_threshold` | 0 / 0 / 0 |
| `exit_threshold` | 0 / 0 / 0 |
| `entry_confirm_n` | 0 / 0 / 0 |
| `exit_confirm_n` | 0 / 0 / 0 |
| `return10` | 0 / 0 / 0 |
| `drawdown63` | 0 / 0 / 0 |
| `vol_ratio` | 0 / 0 / 0 |
| `fast_drop_thr` | 0 / 0 / 0 |
| `f_pressure` | 0 / 0 / 0 |
| `model_equity` | 0 / 0 / 0 |
| `hold_equity` | 0 / 0 / 0 |
| `model_max_dd` | 0 / 0 / 0 |
| `hold_max_dd` | 0 / 0 / 0 |

### pro_scalper

Pro Scalper: composite oscillator (trend, momentum, volatility, volume) against dynamic thresholds; early and strong buy / sell states.

**Direction states (3)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `trend_hma` | +1 | -1 | 0 | local Hull trend: up while the close is above the Hull average, down while below, 0 if equal or not yet defined |
| `signal_side` | +1 | -1 | 0 | side of the active signal (any buy = up, any sell = down, none = 0); a lasting state |
| `strong_side` | +1 | -1 | 0 | side of the active STRONG signal only (strong buy = up, strong sell = down, otherwise 0); a lasting state |

**Signal pairs (6)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| strong signal (latched; default mode) [LASTING] | `lat_strong_buy` | `lat_strong_sell` | triangle drawn on EVERY bar while the latched strong state holds (a lasting mark, not a one-bar mark) |
| early signal (latched; default mode) [LASTING] | `lat_early_buy` | `lat_early_sell` | diamond drawn on EVERY bar while the latched early state holds (lasting mark) |
| strong signal, first bar (onset of the latched state) [DERIVED] | `strong_buy_start` | `strong_sell_start` | first bar on which the active signal becomes strong buy / strong sell; made by the rebuild author, not a source mark |
| early signal, first bar (onset of the latched state) [DERIVED] | `early_buy_start` | `early_sell_start` | first bar on which the active signal becomes early buy / early sell; made by the rebuild author |
| strong signal, immediate (only when latching is off) [EMPTY_AT_DEFAULTS] | `imm_strong_buy` | `imm_strong_sell` | circle on the bar where the strong condition holds; never plotted with the published defaults (latching on), so empty at the defaults |
| early signal, immediate (only when latching is off) [EMPTY_AT_DEFAULTS] | `imm_early_buy` | `imm_early_sell` | cross on the bar where the early condition holds; empty at the defaults |

**Zones (0)**

None.

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no condition with the default settings (the optional higher-time-frame filter, which needs a chart size below its own, is off).

**Start-up:** the dynamic thresholds use the standard deviation of the oscillator over osc_lookback bars, so they (and therefore every strong signal) start on bar osc_lookback-1; ADX and momentum start on bar 27, the Hull trend on bar 24; early signals can come from bar 27. Formula: osc_lookback - 1 = 49 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 49 / 49 / 49; check: equal on all three pairs.

**Uses volume at the defaults:** yes. the volume component (weight 0.2, on-balance volume normalised over 50 bars) enters the oscillator; thresholds, hysteresis and every signal follow. Tick volume differs from the platform's volume Affected: `vol_norm`, `osc`, `dyn_upper`, `dyn_lower`, `adj_upper`, `adj_lower`, `hyst_gap`, `state_code`, `signal_code`, `active_mask`, `signal_side`, `strong_side`, `lat_strong_buy`, `lat_strong_sell`, `lat_early_buy`, `lat_early_sell`, `cond_strong_buy`, `cond_strong_sell`, `cond_early_buy`, `cond_early_sell`, `strong_buy_start`, `strong_sell_start`, `early_buy_start`, `early_sell_start`, `imm_strong_buy`, `imm_strong_sell`, `imm_early_buy`, `imm_early_sell`.

**Switches of the original that the rebuild does not support:** use_htf=True (higher-time-frame trend filter for strong signals): raises NotImplementedError

**Notes**

- No exit or outcome mark exists in the source.
- The latched marks are drawn on every bar of the state; the one-bar events are the rebuild author's *_start keys (DERIVED).
- dyn_upper / dyn_lower / adj_* are levels on the OSCILLATOR scale (about -100..100), not price levels: no price zone exists, zone is empty.
- The strong / early states move between neutral, early and strong in the way described in the open points (a strong state only goes to the opposite or an early state).
- Buy and sell states of the same strength are paired by the script's own plot pairs (same shape, opposite colour).

**Outputs of kind state or mark that no role uses (with the reason)**

- `htf_trend`: always 0 with the defaults (higher-time-frame filter off)
- `cond_strong_buy`: strong-buy condition before latching; not plotted (the plotted marks are imm_* and lat_*)
- `cond_strong_sell`: strong-sell condition before latching; not plotted
- `cond_early_buy`: early-buy condition before latching; not plotted
- `cond_early_sell`: early-sell condition before latching; not plotted

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `osc` | 0 / 0 / 0 |
| `dyn_upper` | 49 / 49 / 49 |
| `dyn_lower` | 49 / 49 / 49 |
| `ai_bias` | none / none / none |
| `adx` | 27 / 27 / 27 |
| `di_plus` | 14 / 14 / 14 |
| `di_minus` | 14 / 14 / 14 |
| `momentum` | 27 / 27 / 27 |
| `tdi_rsi` | 13 / 13 / 13 |
| `tdi_signal` | 13 / 13 / 13 |
| `vol_norm` | 0 / 0 / 0 |
| `macd_line` | 0 / 0 / 0 |
| `macd_signal` | 0 / 0 / 0 |
| `hyst_gap` | 0 / 0 / 0 |
| `adj_upper` | 49 / 49 / 49 |
| `adj_lower` | 49 / 49 / 49 |
| `norm_trend` | 27 / 27 / 27 |
| `norm_atr` | 13 / 13 / 13 |
| `vol_factor` | 0 / 0 / 0 |
| `trend_factor` | 0 / 0 / 0 |
| `state_code` | 0 / 0 / 0 |
| `signal_code` | 0 / 0 / 0 |
| `active_mask` | 0 / 0 / 0 |
| `trend_hma` | 24 / 24 / 24 |
| `htf_trend` | none / none / none |
| `signal_side` | 31 / 27 / 27 |
| `strong_side` | 52 / 49 / 143 |
| `imm_strong_buy` | none / none / none |
| `imm_strong_sell` | none / none / none |
| `imm_early_buy` | none / none / none |
| `imm_early_sell` | none / none / none |
| `lat_strong_buy` | 206 / 49 / 224 |
| `lat_strong_sell` | 52 / 170 / 143 |
| `lat_early_buy` | 31 / 27 / 39 |
| `lat_early_sell` | 45 / 75 / 27 |
| `cond_strong_buy` | 206 / 49 / 224 |
| `cond_strong_sell` | 52 / 170 / 143 |
| `cond_early_buy` | 31 / 27 / 39 |
| `cond_early_sell` | 45 / 75 / 27 |
| `strong_buy_start` | 206 / 49 / 224 |
| `strong_sell_start` | 52 / 170 / 143 |
| `early_buy_start` | 31 / 27 / 39 |
| `early_sell_start` | 45 / 75 / 27 |

### pattern_scan

Pattern Scanner: double / triple tops and bottoms, head and shoulders, wedges found from confirmed pivots, with entry, stop and target lines.

**Direction states (0)**

None.

**Signal pairs (5)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| any bullish / any bearish pattern (plotted triangles and alerts) | `bull_signal` | `bear_signal` | bullish = any of the four bullish patterns completes on this bar; bearish = any of the four bearish patterns |
| double bottom / double top [PAIRED_BY_NAME] | `pat_db` | `pat_dt` | pairing by mirror name (the script treats them as the matching bullish and bearish pattern); see question |
| triple bottom / triple top [PAIRED_BY_NAME] | `pat_tb` | `pat_tt` | pairing by mirror name |
| inverse head and shoulders / head and shoulders [PAIRED_BY_NAME] | `pat_ihs` | `pat_hs` | pairing by mirror name |
| falling wedge / rising wedge [PAIRED_BY_NAME] | `pat_wf` | `pat_wr` | pairing by mirror name |

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| bearish neckline and retest level | setup level | `bear_entry`, `bear_retest` | breakout = `bear_signal` | neckline = breakout level on the signal bar only; retest level = neckline plus an ATR offset (drawn only if its option is on, always computed) |
| bullish neckline and retest level | setup level | `bull_entry`, `bull_retest` | breakout = `bull_signal` | neckline on the signal bar only; retest level = neckline minus an ATR offset |

**Own entry / stop / target levels:** entry: `bear_entry`, `bull_entry`, stop: `bear_stop_adj`, `bull_stop_adj`, `bear_stop`, `bull_stop`, target: `bear_target`, `bear_target2`, `bull_target`, `bull_target2`

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** every test compares with the ATR(14), first value on bar 13; pivots (pivot_left bars each side) are confirmed pivot_right bars late and the pattern needs several of them, so the first pattern comes much later; the cooldown does not delay the first signal. Formula: max(14 - 1, pivot_left + pivot_right) = 13 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 13 / 13 / 13; check: equal on all three pairs.

**Uses volume at the defaults:** no. only with the optional volume filter (use_vol, default off).

**Switches of the original that the rebuild does not support:** none.

**Notes**

- Levels exist only on the signal bar (the original keeps the drawn lines for 25 bars afterwards); hold them downstream if needed.
- If two patterns of the same direction complete on one bar the numeric levels belong to the first in the script's alert order (an assumption of the port); all eight pattern events stay exact.
- QUESTION: the script pairs only 'any bearish' with 'any bullish'. The four per-pattern pairs use the mirror names (flag PAIRED_BY_NAME); the lead decides whether they count as separate signal tests or as parts of the first pair.
- pivot_high_mark / pivot_low_mark exist only with the show-pivots option (default off) and are empty by default; piv_high / piv_low are the pivot prices on the confirming bar.

**Outputs of kind state or mark that no role uses (with the reason)**

- `pivot_high_mark`: optional pivot dots (show_piv, default off): empty at the defaults; not buy / sell marks
- `pivot_low_mark`: optional pivot dots (show_piv, default off)

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `atr` | 13 / 13 / 13 |
| `piv_high` | 20 / 33 / 25 |
| `piv_low` | 17 / 13 / 17 |
| `pattern_code` | 0 / 0 / 0 |
| `pat_dt` | 157 / 59 / 409 |
| `pat_tt` | 637 / 402 / 702 |
| `pat_hs` | 1787 / 917 / 122 |
| `pat_wr` | 508 / 2275 / 409 |
| `pat_db` | 37 / 70 / 182 |
| `pat_tb` | 281 / 286 / 366 |
| `pat_ihs` | 1694 / 83 / 483 |
| `pat_wf` | 832 / 2103 / 1111 |
| `bear_signal` | 157 / 59 / 122 |
| `bull_signal` | 37 / 70 / 182 |
| `pivot_high_mark` | none / none / none |
| `pivot_low_mark` | none / none / none |
| `bear_entry` | 157 / 59 / 122 |
| `bear_stop` | 157 / 59 / 122 |
| `bear_stop_adj` | 157 / 59 / 122 |
| `bear_target` | 157 / 59 / 122 |
| `bear_target2` | 157 / 59 / 122 |
| `bear_retest` | 157 / 59 / 122 |
| `bull_entry` | 37 / 70 / 182 |
| `bull_stop` | 37 / 70 / 182 |
| `bull_stop_adj` | 37 / 70 / 182 |
| `bull_target` | 37 / 70 / 182 |
| `bull_target2` | 37 / 70 / 182 |
| `bull_retest` | 37 / 70 / 182 |

### sr_logreg

Support / Resistance by logistic regression: every confirmed pivot is scored; levels above a score threshold are tracked until broken; retest and break alerts.

**Direction states (0)**

None.

**Signal pairs (0)**

None.

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| regression support levels (summary of the open list) [DERIVED] | pivot level | `sup_near`, `sup_far` | support_born = `sup_new`, support_retest = `sup_retest`, support_break = `sup_break` | sup_near = highest still-open support (nearest below price), sup_far = lowest; the script keeps an unbounded list of lines, the two keys are summaries |
| regression resistance levels (summary of the open list) [DERIVED] | pivot level | `res_near`, `res_far` | resistance_born = `res_new`, resistance_retest = `res_retest`, resistance_break = `res_break` | res_near = lowest still-open resistance (nearest above price), res_far = highest |

**Own entry / stop / target levels:** none.

**Own exit / outcome marks:** none.

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** the first pivot is confirmed pivot_len bars after its bar (earliest bar 2*pivot_len); every pivot is scored by a model trained one pass in creation order on ALL pivots since the first loaded bar (weights restart for every new pivot), so scores and levels depend on how much history is loaded. Formula: 2 * pivot_len = 28 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 38 / 42 / 42; check: DISAGREE with bars_default 28: {'EURUSD D1': 38, 'XAUUSD H4': 42, 'NAS100 H1': 42}.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** none.

**Notes**

- The script has no lasting trend state and no buy / sell marks: direction and signal are empty. Its marks are retests and breaks of levels (zone role); they are listed as zone events.
- QUESTION: may support retest / resistance retest be read as buy / sell? No mapping is made here (signal is empty).
- sup_near / sup_far / res_near / res_far / sup_open_n / res_open_n are DERIVED summaries of the script's line list (the script has no fixed slots); res_score_all / sup_score_all (score of every pivot) are not available in the output-only copy.
- pivot_high / pivot_low carry the price of EVERY confirmed pivot on its confirming bar (the level of each potential line); the script's own retest / break marks exist only for regression pivots.
- A retest or break flag is true on a closed bar only; an equal close at a touched support counts as a break (strict 'close above' test).
- The chart hides levels more than 7 ATR from the LAST close; that rule uses the last bar and is not applied to the per-bar outputs.
- START-UP DISAGREEMENT (formula vs measured): bars_default 28 (= 2 * pivot_len) is the earliest bar on which a pivot can be confirmed; the first confirmed pivot of either kind was measured at bar 38 (EURUSD D1), 42 (XAUUSD H4) and 42 (NAS100 H1): first occurrence in the market, not a start-up rule. First open support / resistance level (score above threshold): see sup_open_n / res_open_n (support 378 / 573 / 71, resistance 53 / 42 / 56).

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `sup_retest` | 6531 / 806 / 78 |
| `sup_break` | 574 / 670 / 119 |
| `res_retest` | 150 / 115 / 99 |
| `res_break` | 149 / 83 / 104 |
| `res_new` | 53 / 42 / 56 |
| `sup_new` | 378 / 573 / 71 |
| `pivot_high` | 53 / 42 / 56 |
| `pivot_low` | 38 / 73 / 42 |
| `res_prob` | 53 / 42 / 56 |
| `sup_prob` | 378 / 573 / 71 |
| `res_score_all` | 53 / 42 / 56 |
| `sup_score_all` | 38 / 73 / 42 |
| `sup_near` | 378 / 573 / 71 |
| `sup_far` | 378 / 573 / 71 |
| `res_near` | 53 / 42 / 56 |
| `res_far` | 53 / 42 / 56 |
| `sup_open_n` | 0 / 0 / 0 |
| `res_open_n` | 0 / 0 / 0 |

### ict_turtle

ICT Turtle Soup: range of the higher bar size frozen at a setup, break of the range (liquidity grab), structure-shift entry with stop and target, own trade tracking.

**Direction states (2)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `pos_side` | +1 | -1 | 0 | own trade open: long or short from the entry bar until its exit; 0 otherwise (the script's own trade state, not an independent view) |
| `plan_side` | +1 | -1 | 0 | side of the setup after its range break, from the break until the setup ends; 0 while waiting for the break or if none |

**Signal pairs (1)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| entry (mark and alert tick) | `buy` | `sell` | long entry / short entry taken on this bar |

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| frozen range | box | `range_high`, `range_low` | high_break = `grab_buyside`, low_break = `grab_sellside` | highest high / lowest low over the number of chart bars that make up the higher bar size, frozen when the setup is created; the script's break marks are the liquidity-grab circles |
| swept level and liquidity box | box | `liq_level`, `liq_top`, `liq_bottom` | none | the range edge that was broken, with a box of half height ATR/3 (the script's box is an option, off by default) |

**Own entry / stop / target levels:** entry: `entry_price`, stop: `sl_level`, target: `tp_level`

**Own exit / outcome marks:** take profit / stop loss ticks (`tp_tick`, `sl_tick`): outcome of the own trade (can both be true on one bar; the stop then overrides); outcome marks on the chart (`mark_tp_top`, `mark_tp_bottom`, `mark_sl_top`, `mark_sl_bottom`): mark_tp_top / mark_sl_bottom = a long trade ended on target / stop; mark_tp_bottom / mark_sl_top = a short trade ended on target / stop; the target mark is not drawn if the stop also hit; exit price (`exit_price`): the script's exit price on the exit bar (line)

**Bar sizes allowed with the published settings:** only bar sizes below the higher bar size (60 minutes by default), i.e. below 60 minutes. Reason: the range is built from N = higher size / chart size chart bars and the original stops with a runtime error unless the chart size is below the higher size; the rebuild raises ValueError. With the default 60 minutes none of H1, H4, D1 works.

**Start-up:** (1) the range needs N = higher_tf / chart_tf bars before it exists; (2) all logic runs only on the last `window_bars` (4900) bars of the chart; the first setup freezes the range of the first window bar, so if the window starts where the range is still undefined (window covers bar 0) the setup never leaves the waiting state and NO signal ever appears; counters restart at the window start. Formula: window_bars + N - 1, where N = higher_tf_minutes / chart_tf_minutes = 4900 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 3518 / 0 / 11939; check: not comparable: bars_default is a history length (window + range / stop history), measured_first_startup is the index where the window starts.

Measured under: higher_tf_minutes = 10080 (EURUSD D1, one week), 1440 (XAUUSD H4, one day), 240 (NAS100 H1, four hours) because the published 60 is not larger than the chart bar size; tf_minutes = 1440 / 240 / 60; window_bars at the published 4900 (XAUUSD H4 has only 4453 bars: the window covers bar 0, nothing is ever defined).

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** higher_tf_minutes not larger than the chart bar size: raises ValueError (as the original stops)

**Notes**

- MEASURED WITH NON-DEFAULT HIGHER BAR SIZE (the default 60 minutes is not larger than any of H1, H4, D1): D1 with 10080 minutes (one week, N = 7), H4 with 1440 (one day, N = 6), H1 with 240 (4 hours, N = 4); chart size passed as tf_minutes 1440 / 240 / 60.
- XAUUSD H4 has only 4453 bars, fewer than the 4900-bar window: the window covers bar 0, the range is undefined there, and with the published window NO signal and no range ever appears (measured: all event keys never true, range keys never defined). A measurement with window_bars = length - 400 (NOT the default) gave first events at bar 455 (buy) and 528 (sell) on that pair; this is only to show the start-up and is not the default behaviour.
- EURUSD D1 and NAS100 H1 have more than 4900 bars, so their window starts at len - 4900 (3518 and 11939) and the first state appears there. bars_default (4900) is a history length (window + N - 1), the measured value is the index where the window starts.
- The script's alert conditions are gated by 'not the initial run'; buy / sell / tp_tick / sl_tick here are the ticks themselves (what the chart marks show).
- QUESTION: pos_side / plan_side are the script's own trade tracking (they follow its own entry and exit rules); listed as direction because the rebuild's own output description tags them 'Direction'. The lead decides whether they are direction tests.
- QUESTION: grab_buyside / grab_sellside (the range high / low is broken) are tagged 'Signal' in the rebuild's output description, but the script marks them as range breaks and the traded side after a break depends on the entry method (adaptive method: win / loss counters); listed as zone events, not as a buy / sell pair.
- The entry side after a range break depends on win / loss counters (high_breaks, low_breaks) in the adaptive entry method; the default method is 'Classic'.

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `buy` | 4043 / none / 11964 |
| `sell` | 3530 / none / 12101 |
| `tp_tick` | 4030 / none / 12079 |
| `sl_tick` | 3639 / none / 12213 |
| `grab_buyside` | 3519 / none / 12081 |
| `grab_sellside` | 4034 / none / 11941 |
| `mark_sl_top` | 3639 / none / 13434 |
| `mark_sl_bottom` | 5538 / none / 12213 |
| `mark_tp_top` | 4064 / none / 12079 |
| `mark_tp_bottom` | 4030 / none / 12129 |
| `pos_side` | 3530 / none / 11964 |
| `plan_side` | 3519 / none / 11941 |
| `state_code` | 0 / 0 / 0 |
| `high_breaks` | 0 / 0 / 0 |
| `low_breaks` | 0 / 0 / 0 |
| `range_high` | 3518 / none / 11939 |
| `range_low` | 3518 / none / 11939 |
| `liq_level` | 3519 / none / 11941 |
| `liq_top` | 3519 / none / 11941 |
| `liq_bottom` | 3519 / none / 11941 |
| `entry_price` | 3530 / none / 11964 |
| `sl_level` | 3530 / none / 11964 |
| `tp_level` | 3530 / none / 11964 |
| `exit_price` | 3639 / none / 12079 |

### ict_unicorn

ICT Unicorn: breaker block overlapping a fair value gap gives a setup; optional retracement wait; entry with stop and target; own trade tracking.

**Direction states (2)**

| name in the code | means up | means down | means neither | what it is |
|---|---|---|---|---|
| `pos_side` | +1 | -1 | 0 | own trade open: long or short from the entry bar until its exit; 0 otherwise (the script's own trade state) |
| `plan_side` | +1 | -1 | 0 | direction of the setup from the overlap bar until it ends (retracement wait, enter, entry taken); 0 otherwise |

**Signal pairs (2)**

| kind of mark | buy side | sell side | what it is |
|---|---|---|---|
| entry (mark and alert tick) | `buy` | `sell` | long entry / short entry taken on this bar |
| overlap found (setup formed, earlier than the entry) | `overlap_bull` | `overlap_bear` | bullish / bearish overlap of a breaker block and a fair value gap on this bar; valid for require_retracement False only |

**Zones (2)**

| zone | kind | level keys | marks the script itself makes at it | what it is |
|---|---|---|---|---|
| fair value gap of the setup | box | `fvg_top`, `fvg_bottom` | gap_born_bull = `fvg_bull_new`, gap_born_bear = `fvg_bear_new` | edges of the gap matched by the current setup, from the overlap bar on; the script draws it only for setups that entered |
| breaker block of the setup | box | `bb_top`, `bb_bottom` | block_became_breaker_bull = `bb_bull_new`, block_became_breaker_bear = `bb_bear_new` | edges of the matched breaker block, from the overlap bar on |

**Own entry / stop / target levels:** entry: `entry_price`, stop: `sl_level`, target: `tp_level`

**Own exit / outcome marks:** take profit / stop loss ticks (`tp_tick`, `sl_tick`): outcome of the own trade (can both be true on one bar; the stop then overrides); outcome marks on the chart (`mark_tp_top`, `mark_tp_bottom`, `mark_sl_top`, `mark_sl_bottom`): mark_tp_top / mark_sl_bottom = a long trade ended on target / stop; mark_tp_bottom / mark_sl_top = a short trade ended; the target mark is not drawn if the stop also hit; exit price (`exit_price`): the script's exit price on the exit bar (line)

**Bar sizes allowed with the published settings:** any. Reason: no time or bar-size condition in the code.

**Start-up:** all lists and the setup run only on the last `window_bars` (3000) bars of the chart; stop and target use the lowest low / highest high of tpsl_len (100) bars and a 50-bar ATR, so an entry before those exist leaves stop and target undefined and the setup never ends (stuck): the chart needs more than window_bars + tpsl_len bars. Formula: window_bars + tpsl_len = 3100 bars (first bar index). Measured on the continuous series (D1 / H4 / H1): 5418 / 1453 / 13839; check: not comparable: bars_default is a history length (window + range / stop history), measured_first_startup is the index where the window starts.

**Uses volume at the defaults:** no.

**Switches of the original that the rebuild does not support:** the script's debug-only options (inverse fair value gaps, zone-combining and other filters that its normal dialog does not offer) are fixed at their defaults and not available as switches

**Notes**

- Everything runs only on the last 3000 bars of the chart, so what is marked depends on the day the data end; with at most 3000 bars given the window is the whole series.
- The three standard pairs all have more than 3100 bars, so the stuck case does not arise there. bars_default (3100) is a history length, the measured value is the index where the window starts (len - 3000): 5418 / 1453 / 13839; first events follow later (first overlap 5486 / 2344 / 14166).
- On EURUSD D1 and NAS100 H1 no stop-loss tick / mark occurred in the window (sl_tick, mark_sl_top never true); on XAUUSD H4 mark_sl_bottom first appears at 3753.
- bb_bull_new / bb_bear_new are list-wide events that the output-only copy cannot read (constant false there).
- QUESTION: pos_side / plan_side are the script's own trade tracking; listed as direction because the rebuild's own output description tags pos_side 'Direction'. The lead decides whether they are direction tests.
- QUESTION: overlap_bull / overlap_bear (setup found, earlier than the entry) are tagged 'Signal' in the rebuild's output description and are listed as a second signal pair; the lead decides whether they count as marks besides buy / sell.

**First bar on which each output is defined (D1 / H4 / H1; none = never on that pair). Marks: first bar on which the mark happened. A number or state that exists on every bar from the start (a counter, a state code) shows 0.**

| output | first bar |
|---|---|
| `buy` | 5643 / 2345 / 14167 |
| `sell` | 5487 / 2555 / 14964 |
| `tp_tick` | 5509 / 2383 / 14830 |
| `sl_tick` | none / 3012 / none |
| `mark_sl_top` | none / 3012 / none |
| `mark_sl_bottom` | none / 3753 / none |
| `mark_tp_top` | 5791 / 2383 / 14830 |
| `mark_tp_bottom` | 5509 / 3474 / 14986 |
| `overlap_bull` | 5642 / 2344 / 14166 |
| `overlap_bear` | 5486 / 2554 / 14963 |
| `fvg_bull_new` | 5575 / 1595 / 13921 |
| `fvg_bear_new` | 5486 / 1769 / 13842 |
| `bb_bull_new` | 5641 / 1504 / 13875 |
| `bb_bear_new` | 5485 / 1637 / 13853 |
| `pos_side` | 5487 / 2345 / 14167 |
| `plan_side` | 5486 / 2344 / 14166 |
| `state_code` | 0 / 0 / 0 |
| `fvg_active_n` | 0 / 0 / 0 |
| `fvg_top` | 5486 / 2344 / 14166 |
| `fvg_bottom` | 5486 / 2344 / 14166 |
| `bb_top` | 5486 / 2344 / 14166 |
| `bb_bottom` | 5486 / 2344 / 14166 |
| `retrace_level` | 5486 / 2344 / 14166 |
| `entry_price` | 5487 / 2345 / 14167 |
| `sl_level` | 5487 / 2345 / 14167 |
| `tp_level` | 5487 / 2345 / 14167 |
| `exit_price` | 5509 / 2383 / 14830 |
