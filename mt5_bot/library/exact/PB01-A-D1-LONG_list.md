# Unit list 'alone', group A, addendum PB01-A-D1-LONG

Written by research/p3_exact/make_level.py. Nothing here is frozen: the lead reads this text and freezes the list. Units: 3816, charts: 53 (instruments: 53). roles.py read at run time (SHA-256 94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a).

## The rules in plain words

- A unit is one setup on one instrument and one chart bar size. Level 'alone': each indicator alone in every role it has (owner's design, run log D-130 step 4).
- Entry (the owner's definition): an entry event known at the close of a bar is filled AT THAT CLOSE (fill_at signal_close); a long pays the ask, a short sells at the bid. Stop distance 1.5 x ATR(14) of the signal bar from the fill.
- Signal role: one unit per signal entry of roles.py; buy mark = long, sell mark = short. An entry flagged EMPTY_AT_DEFAULTS is not listed. An entry with one side only is a one-sided unit; the indicator's own exit mark, where roles.py has one, is its exit.
- Direction role: one unit per direction entry; a flip of the state opens (+1 long, -1 short) and the trade also closes when the state is not +1 (long) / not -1 (short) at a close, a NaN state included.
- Zone role: only through events the indicator itself marks at the zone. Listed: sr_logreg (three units) and alphatrend (one unit); the reading of these events is the lead's (run log D-134 (d)).
- Exit frame (the lead's values, run log D-139): the opposite event closes and reverses, stop 1.5 x ATR(14), no target, no bar limit. Every signal entry is listed with this standard frame; a signal entry of an indicator that lists own levels is listed ONCE MORE with them (frame OWN, run log D-150 a): an own trailing stop for a trailing line, own fixed stop and target for setup levels, the first listed key for each side. Lasting (latched) signal entries are not listed (D-150 d). Direction and zone units always use the standard frame.
- Bar sizes (roles.py bar_sizes): ml_nn_engine daily only; ict_turtle its published range (60 minutes) on M15 and two ranges on each larger bar size (H1: 240 and 1440 minutes; H4: 1440 and 10080; D1: 10080 and 43200), each its own unit with higher_tf_minutes in the component. ict_turtle and ict_unicorn carry window_from = first_ready in their component settings (the test setting of roles.py).
- Warm-up bars per component come from roles.test_warmup(indicator, parameters, bar size in minutes) at the time the list was made; events on bars up to and including that index are discarded.
- Charts: universe rows of the long and recent tracks that are not duplicate_contract; group A = fx_major_minor, fx_cross, index, commodity, crypto; a chart is listed when the programme's affordability flag of the bar size is True (M15: the H1 flag and an M15 bars file).

## Pullback entry (owner's idea O-228; ALL values below are the lead's until the owner confirms them)

- Entry mode: pullback, level f = 0.5, wait W = 5 candles, trigger close_back. Header field: entry_mode. The unit ids are their own (the setup id is derived from the rules including the entry mode).
- A mark (as in the list without this option, pair filter included: A's state is read at the signal candle s) does not fill at once. It starts a wait. Level of a long: L = high - 0.5 x (high - low) of the signal candle s; short: L = low + 0.5 x (high - low). The wait covers candles s + 1 .. s + 5.
- Touched at candle k: long when the bid low[k] <= L; short when the ask high (high + spread) >= L.
- Trigger close_back: the entry is at the CLOSE of the first candle j in the window that has a touch at some k, s + 1 <= k <= j, and a bid close on the right side of L (long: close[j] > L; short: close[j] < L); j may equal k. Fill as today's fill at a close (a long pays the spread of the close time).
- Trigger touch: a limit order at L, filled in the first candle k with a touch; if the bid open is already beyond L (long: open <= L; short: ask open >= L) the fill is at the open. Long fills pay the candle's spread; the fill time used for the zone is the open time of candle k (the time of the touch inside the candle is not known). The stop IS tested on candle k itself (a long when the bid low of k reaches it, a short when the ask high does; exit at the stop price, a gap fill included); targets, break-even and trailing lines are not tested on k.
- No entry by the end of the window: no trade, counted (pullback_missed). The wait is cancelled (counted, pullback_cancelled) by every event that would close a trade of the waiting side at that close if it were open: a mark of the other side (which also starts its own wait), the indicator's own exit mark (in a pair the opposite mark of B, a state leaving the side) and the structure exit; a new mark of the same side starts a new wait from that candle (new level, new window; counted pullback_restarted). The entry-hour spread test is applied at the entry time; a failure is counted as today and the wait goes on.
- In a position marks act as today (same side ignored, the opposite mark closes at its close); the opposite side's entry does NOT happen at that close: it becomes a wait for a pullback from that signal candle.
- Stop: 1.5 x ATR(14) from the fill, of the ENTRY candle for close_back (j), of the candle k - 1 (the last candle closed before the fill) for touch, with any own stop / target level read at k - 1 as well; if k - 1 has no ATR or level there is no entry (counted as today). The zone of a trade is the zone of its fill time. The random comparison is unchanged: random candles, entry at their close.
- The lead's rule (confirmed): a mark on the same candle as a close_back trigger is handled first (a same-side mark restarts, an opposite mark cancels); no entry from the old wait on that candle. Readings of the builder: the short level touch and close tests use the bar's own spread for the ask high and the bid close; a failed spread / ATR / level test does not end the wait.

## Counts

| role | units |
|---|---|
| signal | 2544 |
| direction | 1060 |
| zone | 212 |
| total | 3816 |

| indicator | D1 | total |
|---|---|---|
| ai_neural_trend | 106 | 106 |
| ai_st_knn | 106 | 106 |
| alphatrend | 265 | 265 |
| chandelier | 106 | 106 |
| cm_slingshot | 159 | 159 |
| cm_ultima | 159 | 159 |
| hull_suite | 53 | 53 |
| ict_turtle | 424 | 424 |
| ict_unicorn | 318 | 318 |
| ml_adaptive_st | 53 | 53 |
| ml_nn_engine | 106 | 106 |
| nw_rqk | 159 | 159 |
| ott | 318 | 318 |
| pattern_scan | 530 | 530 |
| pivot_st | 53 | 53 |
| pro_scalper | 265 | 265 |
| sr_logreg | 159 | 159 |
| supertrend | 53 | 53 |
| tma_overlay | 159 | 159 |
| ut_bot | 106 | 106 |
| zlma_levels | 159 | 159 |
| total | 3816 | 3816 |

| indicator | signal | direction | zone |
|---|---|---|---|
| ai_neural_trend | 53 | 53 | 0 |
| ai_st_knn | 106 | 0 | 0 |
| alphatrend | 159 | 53 | 53 |
| chandelier | 106 | 0 | 0 |
| cm_slingshot | 106 | 53 | 0 |
| cm_ultima | 106 | 53 | 0 |
| hull_suite | 53 | 0 | 0 |
| ict_turtle | 212 | 212 | 0 |
| ict_unicorn | 212 | 106 | 0 |
| ml_adaptive_st | 53 | 0 | 0 |
| ml_nn_engine | 53 | 53 | 0 |
| nw_rqk | 106 | 53 | 0 |
| ott | 159 | 159 | 0 |
| pattern_scan | 530 | 0 | 0 |
| pivot_st | 53 | 0 | 0 |
| pro_scalper | 106 | 159 | 0 |
| sr_logreg | 0 | 0 | 159 |
| supertrend | 53 | 0 | 0 |
| tma_overlay | 106 | 53 | 0 |
| ut_bot | 106 | 0 | 0 |
| zlma_levels | 106 | 53 | 0 |

Exact units per chart by bar size: D1 72 (a range of values = charts differ, e.g. an indicator that cannot run on a bar size or a chart that lacks a variant); total 3816 units.

Charts per bar size: D1 53 (total 53); units per chart (mean) 72.0

## Per indicator: listed and not listed

### ai_neural_trend

- LISTED signal 'state flip (mark and alert)': 53 units on D1. standard exit
- LISTED direction 'ai_suggestion': 53 units on D1. state key ai_suggestion: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'ratcheting line' event flip_down (sell): the same mark as the listed signal entry 'state flip (mark and alert)' (same unit)
- NOT LISTED zone 'ratcheting line' event flip_up (buy): the same mark as the listed signal entry 'state flip (mark and alert)' (same unit)
- NOT LISTED direction 'trend_dir' (flip on trend_dir): same as signal unit 'state flip (mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 187 long / 186 short marks equal; XAUUSD H4: 92 long / 92 short marks equal; NAS100 H1: 366 long / 366 short marks equal) and its exit block acts identically

### ai_st_knn

- LISTED signal 'major (AI-confirmed) mark and alerts': 53 units on D1. standard exit
- LISTED signal 'SuperTrend flip circle': 53 units on D1. standard exit
- NOT LISTED zone 'SuperTrend line (plotted by major side)' event st_flip_down (st_short_mark): the same mark as the listed signal entry 'SuperTrend flip circle' (same unit)
- NOT LISTED zone 'SuperTrend line (plotted by major side)' event st_flip_up (st_long_mark): the same mark as the listed signal entry 'SuperTrend flip circle' (same unit)
- NOT LISTED direction 'major_side' (flip on major_side): same as signal unit 'major (AI-confirmed) mark and alerts': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 58 long / 59 short marks equal; XAUUSD H4: 18 long / 17 short marks equal; NAS100 H1: 134 long / 133 short marks equal) and its exit block acts identically
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'SuperTrend flip circle': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 134 long / 133 short marks equal; XAUUSD H4: 28 long / 27 short marks equal; NAS100 H1: 334 long / 334 short marks equal) and its exit block acts identically

### alphatrend

- LISTED signal 'raw cross of the line and its two-bar-old copy': 53 units on D1. standard exit
- LISTED signal 'filtered label mark': 53 units on D1. standard exit
- LISTED signal ''confirmed' alert': 53 units on D1. standard exit
- LISTED direction 'trend': 53 units on D1. state key trend: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED zone 'candle-above / candle-below line alerts': 53 units on D1. events: candle_above_line = long (alert_candle_over); candle_below_line = short (alert_candle_under); the lead's reading of the zone events (run log D-134 (d))
- NOT LISTED zone 'AlphaTrend line' event price_crosses_line (alert_price_cross): either-direction event (no side)

### chandelier

- LISTED signal 'state flip (circle mark and alert)': 53 units on D1. standard exit
- LISTED signal 'state flip (circle mark and alert) [own levels]': 53 units on D1. own trailing stop: long long_stop_line, short short_stop_line; frame OWN
- NOT LISTED zone 'trailing stop' event flip_down (sell): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED zone 'trailing stop' event flip_up (buy): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED direction 'dir' (flip on dir): same as signal unit 'state flip (circle mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 138 long / 137 short marks equal; XAUUSD H4: 65 long / 65 short marks equal; NAS100 H1: 331 long / 331 short marks equal) and its exit block acts identically

### cm_slingshot

- LISTED signal 'aggressive pullback': 53 units on D1. standard exit
- LISTED signal 'conservative entry': 53 units on D1. standard exit
- LISTED direction 'trend': 53 units on D1. state key trend: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'fast EMA' event entry_dn (entry_dn): the same mark as the listed signal entry 'conservative entry' (same unit)
- NOT LISTED zone 'fast EMA' event entry_up (entry_up): the same mark as the listed signal entry 'conservative entry' (same unit)
- NOT LISTED zone 'fast EMA' event pullback_dn (pullback_dn): the same mark as the listed signal entry 'aggressive pullback' (same unit)
- NOT LISTED zone 'fast EMA' event pullback_up (pullback_up): the same mark as the listed signal entry 'aggressive pullback' (same unit)
- NOT LISTED zone 'slow EMA' (keys ema_slow): the indicator marks no event at this zone

### cm_ultima

- LISTED signal 'candle crosses the first average': 53 units on D1. standard exit
- LISTED signal 'candle crosses the second average': 53 units on D1. standard exit
- LISTED direction 'ma_dir': 53 units on D1. state key ma_dir: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'first moving average' event candle_down_through (price_cross_dn_1): the same mark as the listed signal entry 'candle crosses the first average' (same unit)
- NOT LISTED zone 'first moving average' event candle_up_through (price_cross_up_1): the same mark as the listed signal entry 'candle crosses the first average' (same unit)
- NOT LISTED zone 'second moving average' event candle_down_through (price_cross_dn_2): the same mark as the listed signal entry 'candle crosses the second average' (same unit)
- NOT LISTED zone 'second moving average' event candle_up_through (price_cross_up_2): the same mark as the listed signal entry 'candle crosses the second average' (same unit)

### hull_suite

- LISTED signal 'Hull lines cross (alerts only, no label mark)': 53 units on D1. standard exit
- NOT LISTED zone 'Hull band' event cross_down (down): the same mark as the listed signal entry 'Hull lines cross (alerts only, no label mark)' (same unit)
- NOT LISTED zone 'Hull band' event cross_up (up): the same mark as the listed signal entry 'Hull lines cross (alerts only, no label mark)' (same unit)
- NOT LISTED direction 'hull_color' (flip on hull_color): same as signal unit 'Hull lines cross (alerts only, no label mark)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 199 long / 198 short marks equal; XAUUSD H4: 104 long / 103 short marks equal; NAS100 H1: 397 long / 398 short marks equal) and its exit block acts identically

### ict_turtle

- LISTED signal 'entry (mark and alert tick)': 106 units on D1. standard exit
- LISTED signal 'entry (mark and alert tick) [own levels]': 106 units on D1. own fixed stop: long sl_level, short sl_level; own fixed target: long tp_level, short tp_level; own entry level(s) entry_price not used (the entry is at the close of the signal bar); frame OWN
- LISTED direction 'pos_side': 106 units on D1. state key pos_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'plan_side': 106 units on D1. state key plan_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'frozen range' event high_break (grab_buyside): range break: the indicator's direction plan_side covers it
- NOT LISTED zone 'frozen range' event low_break (grab_sellside): range break: the indicator's direction plan_side covers it
- NOT LISTED zone 'swept level and liquidity box' (keys liq_level, liq_top, liq_bottom): the indicator marks no event at this zone
- NOT LISTED own exit 'take profit / stop loss ticks' (tp_tick, sl_tick): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'outcome marks on the chart' (mark_tp_top, mark_tp_bottom, mark_sl_top, mark_sl_bottom): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'exit price' (exit_price): outcome of the indicator's own trade; stop / target levels carry it

### ict_unicorn

- LISTED signal 'entry (mark and alert tick)': 53 units on D1. standard exit
- LISTED signal 'entry (mark and alert tick) [own levels]': 53 units on D1. own fixed stop: long sl_level, short sl_level; own fixed target: long tp_level, short tp_level; own entry level(s) entry_price not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'overlap found (setup formed, earlier than the entry)': 53 units on D1. standard exit
- LISTED signal 'overlap found (setup formed, earlier than the entry) [own levels]': 53 units on D1. own fixed stop: long sl_level, short sl_level; own fixed target: long tp_level, short tp_level; own entry level(s) entry_price not used (the entry is at the close of the signal bar); frame OWN
- LISTED direction 'pos_side': 53 units on D1. state key pos_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'plan_side': 53 units on D1. state key plan_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'breaker block of the setup' event block_became_breaker_bear (bb_bear_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'breaker block of the setup' event block_became_breaker_bull (bb_bull_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'fair value gap of the setup' event gap_born_bear (fvg_bear_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'fair value gap of the setup' event gap_born_bull (fvg_bull_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED own exit 'take profit / stop loss ticks' (tp_tick, sl_tick): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'outcome marks on the chart' (mark_tp_top, mark_tp_bottom, mark_sl_top, mark_sl_bottom): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'exit price' (exit_price): outcome of the indicator's own trade; stop / target levels carry it

### ml_adaptive_st

- LISTED signal 'trend shift (mark and alert)': 53 units on D1. standard exit
- NOT LISTED zone 'supertrend line' event flip_down (sell): the same mark as the listed signal entry 'trend shift (mark and alert)' (same unit)
- NOT LISTED zone 'supertrend line' event flip_up (buy): the same mark as the listed signal entry 'trend shift (mark and alert)' (same unit)
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'trend shift (mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 105 long / 105 short marks equal; XAUUSD H4: 58 long / 57 short marks equal; NAS100 H1: 234 long / 233 short marks equal) and its exit block acts identically

### ml_nn_engine

- LISTED signal 'long entry pulse': 53 units on D1. long-only unit; own exit mark(s) cash_exit closes the long; standard exit
- LISTED direction 'model_long': 53 units on D1. state key model_long: long 1, short None, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included; long-only state
- NOT LISTED zone 'halo band' event cash_pulse (cash_exit): an exit mark of the indicator (cash_exit), used as the own exit of its long-only signal unit, not an entry
- NOT LISTED zone 'halo band' event long_pulse (long_entry): the same mark as the listed signal entry 'long entry pulse' (same unit)
- NOT LISTED zone 'neural axis (EMA 34)' (keys axis): the indicator marks no event at this zone
- NOT LISTED zone 'structure line EMA 120' (keys ema120): the indicator marks no event at this zone
- NOT LISTED zone 'structure line EMA 250' (keys ema250): the indicator marks no event at this zone
- NOT LISTED on M15, H1, H4: roles.py bar_sizes: daily only

### nw_rqk

- LISTED signal 'slope turns (colour change)': 53 units on D1. standard exit
- LISTED signal 'estimate crossing (smooth-colour mode)': 53 units on D1. standard exit
- LISTED direction 'rate_state': 53 units on D1. state key rate_state: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'kernel estimate' (keys yhat1): the indicator marks no event at this zone
- NOT LISTED direction 'cross_state' (flip on cross_state): same as signal unit 'estimate crossing (smooth-colour mode)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 212 long / 211 short marks equal; XAUUSD H4: 107 long / 107 short marks equal; NAS100 H1: 423 long / 423 short marks equal) and its exit block acts identically

### ott

- LISTED signal 'moving average crosses the OTT line (the marks drawn by default)': 53 units on D1. standard exit
- LISTED signal 'price crosses the OTT line': 53 units on D1. standard exit
- LISTED signal 'OTT line changes colour': 53 units on D1. standard exit
- LISTED direction 'dir': 53 units on D1. state key dir: long 1, short -1, flat None; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'ott_color': 53 units on D1. state key ott_color: long 1, short -1, flat None; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'fill_state': 53 units on D1. state key fill_state: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'OTT line' event ma_cross_down (line_sell): the same mark as the listed signal entry 'moving average crosses the OTT line (the marks drawn by default)' (same unit)
- NOT LISTED zone 'OTT line' event ma_cross_up (line_buy): the same mark as the listed signal entry 'moving average crosses the OTT line (the marks drawn by default)' (same unit)
- NOT LISTED zone 'OTT line' event price_cross_down (price_sell): the same mark as the listed signal entry 'price crosses the OTT line' (same unit)
- NOT LISTED zone 'OTT line' event price_cross_up (price_buy): the same mark as the listed signal entry 'price crosses the OTT line' (same unit)
- NOT LISTED zone 'support line (moving average)' (keys mavg): the indicator marks no event at this zone

### pattern_scan

- LISTED signal 'any bullish / any bearish pattern (plotted triangles and alerts)': 53 units on D1. standard exit
- LISTED signal 'any bullish / any bearish pattern (plotted triangles and alerts) [own levels]': 53 units on D1. own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'double bottom / double top': 53 units on D1. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'double bottom / double top [own levels]': 53 units on D1. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'triple bottom / triple top': 53 units on D1. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'triple bottom / triple top [own levels]': 53 units on D1. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'inverse head and shoulders / head and shoulders': 53 units on D1. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'inverse head and shoulders / head and shoulders [own levels]': 53 units on D1. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'falling wedge / rising wedge': 53 units on D1. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'falling wedge / rising wedge [own levels]': 53 units on D1. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- NOT LISTED zone 'bearish neckline and retest level' event breakout (bear_signal): the same mark as the listed signal entry 'any bullish / any bearish pattern (plotted triangles and alerts)' (same unit)
- NOT LISTED zone 'bullish neckline and retest level' event breakout (bull_signal): the same mark as the listed signal entry 'any bullish / any bearish pattern (plotted triangles and alerts)' (same unit)

### pivot_st

- LISTED signal 'state flip (alert; label shown by default)': 53 units on D1. standard exit
- NOT LISTED zone 'pivot support / resistance' event resistance_born (ph_mark): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'pivot support / resistance' event support_born (pl_mark): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'trailing band' event flip_down (sell): the same mark as the listed signal entry 'state flip (alert; label shown by default)' (same unit)
- NOT LISTED zone 'trailing band' event flip_up (buy): the same mark as the listed signal entry 'state flip (alert; label shown by default)' (same unit)
- NOT LISTED zone 'pivot centre line' (keys center): the indicator marks no event at this zone
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'state flip (alert; label shown by default)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 74 long / 75 short marks equal; XAUUSD H4: 33 long / 33 short marks equal; NAS100 H1: 155 long / 155 short marks equal) and its exit block acts identically

### pro_scalper

- LISTED signal 'strong signal, first bar (onset of the latched state)': 53 units on D1. flag DERIVED in roles.py; standard exit
- LISTED signal 'early signal, first bar (onset of the latched state)': 53 units on D1. flag DERIVED in roles.py; standard exit
- LISTED direction 'trend_hma': 53 units on D1. state key trend_hma: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'signal_side': 53 units on D1. state key signal_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'strong_side': 53 units on D1. state key strong_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED signal 'strong signal (latched; default mode)' (lat_strong_buy / lat_strong_sell): mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as signal and direction units where roles.py has them (the lead's reading, run log D-150 d)
- NOT LISTED signal 'early signal (latched; default mode)' (lat_early_buy / lat_early_sell): mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as signal and direction units where roles.py has them (the lead's reading, run log D-150 d)
- NOT LISTED signal 'strong signal, immediate (only when latching is off)' (imm_strong_buy / imm_strong_sell): empty at the published settings (flag EMPTY_AT_DEFAULTS)
- NOT LISTED signal 'early signal, immediate (only when latching is off)' (imm_early_buy / imm_early_sell): empty at the published settings (flag EMPTY_AT_DEFAULTS)

### sr_logreg

- LISTED zone 'all four events': 53 units on D1. events: support_retest = long (sup_retest); support_break = short (sup_break); resistance_retest = short (res_retest); resistance_break = long (res_break); the lead's reading of the zone events (run log D-134 (d))
- LISTED zone 'the two retests': 53 units on D1. events: support_retest = long (sup_retest); resistance_retest = short (res_retest); the lead's reading of the zone events (run log D-134 (d))
- LISTED zone 'the two breaks': 53 units on D1. events: resistance_break = long (res_break); support_break = short (sup_break); the lead's reading of the zone events (run log D-134 (d))
- NOT LISTED zone 'regression resistance levels (summary of the open list)' event resistance_born (res_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'regression support levels (summary of the open list)' event support_born (sup_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning

### supertrend

- LISTED signal 'state flip (circle mark and alert)': 53 units on D1. standard exit
- NOT LISTED zone 'trailing band' event flip_down (sell): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED zone 'trailing band' event flip_up (buy): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'state flip (circle mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 109 long / 110 short marks equal; XAUUSD H4: 56 long / 56 short marks equal; NAS100 H1: 233 long / 233 short marks equal) and its exit block acts identically

### tma_overlay

- LISTED signal 'three-bar strike': 53 units on D1. standard exit
- LISTED signal 'engulfing candle (also alerts)': 53 units on D1. standard exit
- LISTED direction 'trend_fill': 53 units on D1. state key trend_fill: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'smoothed average 21' (keys smma_21): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 50' (keys smma_50): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 100' (keys smma_100): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 200' (keys smma_200): the indicator marks no event at this zone

### ut_bot

- LISTED signal 'buy / sell mark and alert': 53 units on D1. standard exit
- LISTED signal 'buy / sell mark and alert [own levels]': 53 units on D1. own trailing stop: long stop, short stop; frame OWN
- NOT LISTED zone 'ATR trailing stop' event cross_down (sell): the same mark as the listed signal entry 'buy / sell mark and alert' (same unit)
- NOT LISTED zone 'ATR trailing stop' event cross_up (buy): the same mark as the listed signal entry 'buy / sell mark and alert' (same unit)
- NOT LISTED direction 'pos' (flip on pos): same as signal unit 'buy / sell mark and alert': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 526 long / 526 short marks equal; XAUUSD H4: 259 long / 259 short marks equal; NAS100 H1: 984 long / 984 short marks equal) and its exit block acts identically
- NOT LISTED direction 'bar_state' (flip on bar_state): same as signal unit 'buy / sell mark and alert': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 526 long / 526 short marks equal; XAUUSD H4: 259 long / 259 short marks equal; NAS100 H1: 984 long / 984 short marks equal) and its exit block acts identically

### zlma_levels

- LISTED signal 'zero-lag line crosses the EMA': 53 units on D1. standard exit
- LISTED signal 'retest arrow': 53 units on D1. standard exit
- LISTED direction 'zlma_dir': 53 units on D1. state key zlma_dir: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'trend box' event retest_dn (retest_dn): the same mark as the listed signal entry 'retest arrow' (same unit)
- NOT LISTED zone 'trend box' event retest_up (retest_up): the same mark as the listed signal entry 'retest arrow' (same unit)
- NOT LISTED zone 'zero-lag line' (keys zlma): the indicator marks no event at this zone
- NOT LISTED zone 'EMA line' (keys ema): the indicator marks no event at this zone
- NOT LISTED direction 'ema_state' (flip on ema_state): same as signal unit 'zero-lag line crosses the EMA': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 167 long / 167 short marks equal; XAUUSD H4: 80 long / 80 short marks equal; NAS100 H1: 330 long / 329 short marks equal) and its exit block acts identically
- NOT LISTED direction 'box_side' (flip on box_side): same as signal unit 'zero-lag line crosses the EMA': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 167 long / 167 short marks equal; XAUUSD H4: 80 long / 80 short marks equal; NAS100 H1: 330 long / 329 short marks equal) and its exit block acts identically

## Volume (D6)

Units of indicators that use volume are listed as they are; the engine feeds the export's tick volume bar for bar. Indicators using volume at their published settings: alphatrend, ml_nn_engine, pro_scalper.

## Warm-up bars per indicator and bar size (roles.test_warmup, index of the last bar that does not count)

| indicator | bar size | variant | warm-up |
|---|---|---|---|
| ai_neural_trend | D1 | - | 50 |
| ai_st_knn | D1 | - | 3060 |
| alphatrend | D1 | - | 16 |
| chandelier | D1 | - | 21 |
| cm_slingshot | D1 | - | 61 |
| cm_ultima | D1 | - | 49 |
| hull_suite | D1 | - | 62 |
| ict_turtle | D1 | range 10080 min | 9 |
| ict_turtle | D1 | range 43200 min | 28 |
| ict_unicorn | D1 | - | 98 |
| ml_adaptive_st | D1 | - | 108 |
| ml_nn_engine | D1 | - | 318 |
| nw_rqk | D1 | - | 26 |
| ott | D1 | - | 8 |
| pattern_scan | D1 | - | 13 |
| pivot_st | D1 | - | 9 |
| pro_scalper | D1 | - | 49 |
| sr_logreg | D1 | - | 28 |
| supertrend | D1 | - | 9 |
| tma_overlay | D1 | - | 199 |
| ut_bot | D1 | - | 9 |
| zlma_levels | D1 | - | 199 |

## Readings of the lead (mine, not the owner's words)

- alphatrend zone unit: a candle above the line = long, a candle below the line = short.
- sr_logreg, three zone units: support retest = long, support break = short, resistance retest = short, resistance break = long; unit 1 uses all four events, unit 2 the retests only, unit 3 the breaks only (run log D-134 (d), D-141).
- pattern_scan frame OWN: the stop is the stop line as drawn (bull_stop_adj for a long, bear_stop_adj for a short), the target is the first target (bull_target / bear_target). The pattern extreme without buffer (bull_stop / bear_stop) and the second target (bull_target2 / bear_target2) are not used.
- pattern_scan: the four per-pattern pairs (flag PAIRED_BY_NAME) are kept as separate signal units.
- Open point of the per-pattern units under frame OWN: when two patterns of one direction complete on the same bar the numeric levels belong to the first in the alert order (roles.py); the rehearsal counts these bars per chart (file rehearsal_pattern_overlap.csv).
- pro_scalper: the DERIVED entries (first bar of the latched state) are kept. The LASTING entries (a mark drawn on every bar while the latched state holds) are NOT listed as signal units: a mark that stays on is a state, not a new signal; its first bar is the listed signal unit (the *_start keys) and its lasting state is the listed direction unit; read bar by bar it would re-enter on the bar after a stop while no new signal has appeared. The same rule holds for any signal entry flagged LASTING.
- Direction setups found 'same as' a signal unit are listed once (the signal unit); the pairs are written into the list's header (same_as_pairs) and the rehearsal checks every pair on every chart of the list (file rehearsal_same_as.csv, one row per pair and chart where they differ).
- The zone of a trade is the zone of its fill time, the close time of the signal bar.

## Open questions for the lead

none

## Charts

AUDCAD: D1 (72)
AUDCHF: D1 (72)
AUDJPY: D1 (72)
AUDNZD: D1 (72)
AUDUSD: D1 (72)
AUS200: D1 (72)
BTCAUD: D1 (72)
CADCHF: D1 (72)
CADJPY: D1 (72)
CHFJPY: D1 (72)
Copper: D1 (72)
EURAUD: D1 (72)
EURCAD: D1 (72)
EURCHF: D1 (72)
EURGBP: D1 (72)
EURJPY: D1 (72)
EURNZD: D1 (72)
EURUSD: D1 (72)
EUSTX50: D1 (72)
FRA40: D1 (72)
GBPAUD: D1 (72)
GBPCAD: D1 (72)
GBPCHF: D1 (72)
GBPJPY: D1 (72)
GBPNZD: D1 (72)
GBPUSD: D1 (72)
GER40: D1 (72)
HK50: D1 (72)
JPN225: D1 (72)
NAS100: D1 (72)
NZDCAD: D1 (72)
NZDCHF: D1 (72)
NZDJPY: D1 (72)
NZDUSD: D1 (72)
SCI25: D1 (72)
SPA35: D1 (72)
Soybeans: D1 (72)
SpotCrude: D1 (72)
UK100: D1 (72)
US2000: D1 (72)
US30: D1 (72)
US500: D1 (72)
USDCAD: D1 (72)
USDCHF: D1 (72)
USDJPY: D1 (72)
USDX: D1 (72)
Wheat: D1 (72)
XAGEUR: D1 (72)
XAGUSD: D1 (72)
XAUAUD: D1 (72)
XAUEUR: D1 (72)
XAUUSD: D1 (72)
XPTUSD: D1 (72)
