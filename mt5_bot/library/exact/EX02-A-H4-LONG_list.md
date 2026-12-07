# Unit list 'alone', group A, addendum EX02-A-H4-LONG

Written by research/p3_exact/make_level.py. Nothing here is frozen: the lead reads this text and freezes the list. Units: 3010, charts: 43 (instruments: 43). roles.py read at run time (SHA-256 94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a).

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

## Counts

| role | units |
|---|---|
| signal | 2021 |
| direction | 817 |
| zone | 172 |
| total | 3010 |

| indicator | H4 | total |
|---|---|---|
| ai_neural_trend | 86 | 86 |
| ai_st_knn | 86 | 86 |
| alphatrend | 215 | 215 |
| chandelier | 86 | 86 |
| cm_slingshot | 129 | 129 |
| cm_ultima | 129 | 129 |
| hull_suite | 43 | 43 |
| ict_turtle | 344 | 344 |
| ict_unicorn | 258 | 258 |
| ml_adaptive_st | 43 | 43 |
| nw_rqk | 129 | 129 |
| ott | 258 | 258 |
| pattern_scan | 430 | 430 |
| pivot_st | 43 | 43 |
| pro_scalper | 215 | 215 |
| sr_logreg | 129 | 129 |
| supertrend | 43 | 43 |
| tma_overlay | 129 | 129 |
| ut_bot | 86 | 86 |
| zlma_levels | 129 | 129 |
| total | 3010 | 3010 |

| indicator | signal | direction | zone |
|---|---|---|---|
| ai_neural_trend | 43 | 43 | 0 |
| ai_st_knn | 86 | 0 | 0 |
| alphatrend | 129 | 43 | 43 |
| chandelier | 86 | 0 | 0 |
| cm_slingshot | 86 | 43 | 0 |
| cm_ultima | 86 | 43 | 0 |
| hull_suite | 43 | 0 | 0 |
| ict_turtle | 172 | 172 | 0 |
| ict_unicorn | 172 | 86 | 0 |
| ml_adaptive_st | 43 | 0 | 0 |
| nw_rqk | 86 | 43 | 0 |
| ott | 129 | 129 | 0 |
| pattern_scan | 430 | 0 | 0 |
| pivot_st | 43 | 0 | 0 |
| pro_scalper | 86 | 129 | 0 |
| sr_logreg | 0 | 0 | 129 |
| supertrend | 43 | 0 | 0 |
| tma_overlay | 86 | 43 | 0 |
| ut_bot | 86 | 0 | 0 |
| zlma_levels | 86 | 43 | 0 |

Charts per bar size: H4 43 (total 43); units per chart (mean) 70.0

## Per indicator: listed and not listed

### ai_neural_trend

- LISTED signal 'state flip (mark and alert)': 43 units on H4. standard exit
- LISTED direction 'ai_suggestion': 43 units on H4. state key ai_suggestion: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'ratcheting line' event flip_down (sell): the same mark as the listed signal entry 'state flip (mark and alert)' (same unit)
- NOT LISTED zone 'ratcheting line' event flip_up (buy): the same mark as the listed signal entry 'state flip (mark and alert)' (same unit)
- NOT LISTED direction 'trend_dir' (flip on trend_dir): same as signal unit 'state flip (mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 187 long / 186 short marks equal; XAUUSD H4: 92 long / 92 short marks equal; NAS100 H1: 366 long / 366 short marks equal) and its exit block acts identically

### ai_st_knn

- LISTED signal 'major (AI-confirmed) mark and alerts': 43 units on H4. standard exit
- LISTED signal 'SuperTrend flip circle': 43 units on H4. standard exit
- NOT LISTED zone 'SuperTrend line (plotted by major side)' event st_flip_down (st_short_mark): the same mark as the listed signal entry 'SuperTrend flip circle' (same unit)
- NOT LISTED zone 'SuperTrend line (plotted by major side)' event st_flip_up (st_long_mark): the same mark as the listed signal entry 'SuperTrend flip circle' (same unit)
- NOT LISTED direction 'major_side' (flip on major_side): same as signal unit 'major (AI-confirmed) mark and alerts': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 58 long / 59 short marks equal; XAUUSD H4: 18 long / 17 short marks equal; NAS100 H1: 134 long / 133 short marks equal) and its exit block acts identically
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'SuperTrend flip circle': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 134 long / 133 short marks equal; XAUUSD H4: 28 long / 27 short marks equal; NAS100 H1: 334 long / 334 short marks equal) and its exit block acts identically

### alphatrend

- LISTED signal 'raw cross of the line and its two-bar-old copy': 43 units on H4. standard exit
- LISTED signal 'filtered label mark': 43 units on H4. standard exit
- LISTED signal ''confirmed' alert': 43 units on H4. standard exit
- LISTED direction 'trend': 43 units on H4. state key trend: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED zone 'candle-above / candle-below line alerts': 43 units on H4. events: candle_above_line = long (alert_candle_over); candle_below_line = short (alert_candle_under); the lead's reading of the zone events (run log D-134 (d))
- NOT LISTED zone 'AlphaTrend line' event price_crosses_line (alert_price_cross): either-direction event (no side)

### chandelier

- LISTED signal 'state flip (circle mark and alert)': 43 units on H4. standard exit
- LISTED signal 'state flip (circle mark and alert) [own levels]': 43 units on H4. own trailing stop: long long_stop_line, short short_stop_line; frame OWN
- NOT LISTED zone 'trailing stop' event flip_down (sell): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED zone 'trailing stop' event flip_up (buy): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED direction 'dir' (flip on dir): same as signal unit 'state flip (circle mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 138 long / 137 short marks equal; XAUUSD H4: 65 long / 65 short marks equal; NAS100 H1: 331 long / 331 short marks equal) and its exit block acts identically

### cm_slingshot

- LISTED signal 'aggressive pullback': 43 units on H4. standard exit
- LISTED signal 'conservative entry': 43 units on H4. standard exit
- LISTED direction 'trend': 43 units on H4. state key trend: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'fast EMA' event entry_dn (entry_dn): the same mark as the listed signal entry 'conservative entry' (same unit)
- NOT LISTED zone 'fast EMA' event entry_up (entry_up): the same mark as the listed signal entry 'conservative entry' (same unit)
- NOT LISTED zone 'fast EMA' event pullback_dn (pullback_dn): the same mark as the listed signal entry 'aggressive pullback' (same unit)
- NOT LISTED zone 'fast EMA' event pullback_up (pullback_up): the same mark as the listed signal entry 'aggressive pullback' (same unit)
- NOT LISTED zone 'slow EMA' (keys ema_slow): the indicator marks no event at this zone

### cm_ultima

- LISTED signal 'candle crosses the first average': 43 units on H4. standard exit
- LISTED signal 'candle crosses the second average': 43 units on H4. standard exit
- LISTED direction 'ma_dir': 43 units on H4. state key ma_dir: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'first moving average' event candle_down_through (price_cross_dn_1): the same mark as the listed signal entry 'candle crosses the first average' (same unit)
- NOT LISTED zone 'first moving average' event candle_up_through (price_cross_up_1): the same mark as the listed signal entry 'candle crosses the first average' (same unit)
- NOT LISTED zone 'second moving average' event candle_down_through (price_cross_dn_2): the same mark as the listed signal entry 'candle crosses the second average' (same unit)
- NOT LISTED zone 'second moving average' event candle_up_through (price_cross_up_2): the same mark as the listed signal entry 'candle crosses the second average' (same unit)

### hull_suite

- LISTED signal 'Hull lines cross (alerts only, no label mark)': 43 units on H4. standard exit
- NOT LISTED zone 'Hull band' event cross_down (down): the same mark as the listed signal entry 'Hull lines cross (alerts only, no label mark)' (same unit)
- NOT LISTED zone 'Hull band' event cross_up (up): the same mark as the listed signal entry 'Hull lines cross (alerts only, no label mark)' (same unit)
- NOT LISTED direction 'hull_color' (flip on hull_color): same as signal unit 'Hull lines cross (alerts only, no label mark)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 199 long / 198 short marks equal; XAUUSD H4: 104 long / 103 short marks equal; NAS100 H1: 397 long / 398 short marks equal) and its exit block acts identically

### ict_turtle

- LISTED signal 'entry (mark and alert tick)': 86 units on H4. standard exit
- LISTED signal 'entry (mark and alert tick) [own levels]': 86 units on H4. own fixed stop: long sl_level, short sl_level; own fixed target: long tp_level, short tp_level; own entry level(s) entry_price not used (the entry is at the close of the signal bar); frame OWN
- LISTED direction 'pos_side': 86 units on H4. state key pos_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'plan_side': 86 units on H4. state key plan_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'frozen range' event high_break (grab_buyside): range break: the indicator's direction plan_side covers it
- NOT LISTED zone 'frozen range' event low_break (grab_sellside): range break: the indicator's direction plan_side covers it
- NOT LISTED zone 'swept level and liquidity box' (keys liq_level, liq_top, liq_bottom): the indicator marks no event at this zone
- NOT LISTED own exit 'take profit / stop loss ticks' (tp_tick, sl_tick): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'outcome marks on the chart' (mark_tp_top, mark_tp_bottom, mark_sl_top, mark_sl_bottom): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'exit price' (exit_price): outcome of the indicator's own trade; stop / target levels carry it

### ict_unicorn

- LISTED signal 'entry (mark and alert tick)': 43 units on H4. standard exit
- LISTED signal 'entry (mark and alert tick) [own levels]': 43 units on H4. own fixed stop: long sl_level, short sl_level; own fixed target: long tp_level, short tp_level; own entry level(s) entry_price not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'overlap found (setup formed, earlier than the entry)': 43 units on H4. standard exit
- LISTED signal 'overlap found (setup formed, earlier than the entry) [own levels]': 43 units on H4. own fixed stop: long sl_level, short sl_level; own fixed target: long tp_level, short tp_level; own entry level(s) entry_price not used (the entry is at the close of the signal bar); frame OWN
- LISTED direction 'pos_side': 43 units on H4. state key pos_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'plan_side': 43 units on H4. state key plan_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'breaker block of the setup' event block_became_breaker_bear (bb_bear_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'breaker block of the setup' event block_became_breaker_bull (bb_bull_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'fair value gap of the setup' event gap_born_bear (fvg_bear_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'fair value gap of the setup' event gap_born_bull (fvg_bull_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED own exit 'take profit / stop loss ticks' (tp_tick, sl_tick): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'outcome marks on the chart' (mark_tp_top, mark_tp_bottom, mark_sl_top, mark_sl_bottom): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'exit price' (exit_price): outcome of the indicator's own trade; stop / target levels carry it

### ml_adaptive_st

- LISTED signal 'trend shift (mark and alert)': 43 units on H4. standard exit
- NOT LISTED zone 'supertrend line' event flip_down (sell): the same mark as the listed signal entry 'trend shift (mark and alert)' (same unit)
- NOT LISTED zone 'supertrend line' event flip_up (buy): the same mark as the listed signal entry 'trend shift (mark and alert)' (same unit)
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'trend shift (mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 105 long / 105 short marks equal; XAUUSD H4: 58 long / 57 short marks equal; NAS100 H1: 234 long / 233 short marks equal) and its exit block acts identically

### ml_nn_engine

- LISTED signal 'long entry pulse': 0 units on no bar size of this group. long-only unit; own exit mark(s) cash_exit closes the long; standard exit
- LISTED direction 'model_long': 0 units on no bar size of this group. state key model_long: long 1, short None, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included; long-only state
- NOT LISTED zone 'halo band' event cash_pulse (cash_exit): an exit mark of the indicator (cash_exit), used as the own exit of its long-only signal unit, not an entry
- NOT LISTED zone 'halo band' event long_pulse (long_entry): the same mark as the listed signal entry 'long entry pulse' (same unit)
- NOT LISTED zone 'neural axis (EMA 34)' (keys axis): the indicator marks no event at this zone
- NOT LISTED zone 'structure line EMA 120' (keys ema120): the indicator marks no event at this zone
- NOT LISTED zone 'structure line EMA 250' (keys ema250): the indicator marks no event at this zone
- NOT LISTED on M15, H1, H4: roles.py bar_sizes: daily only

### nw_rqk

- LISTED signal 'slope turns (colour change)': 43 units on H4. standard exit
- LISTED signal 'estimate crossing (smooth-colour mode)': 43 units on H4. standard exit
- LISTED direction 'rate_state': 43 units on H4. state key rate_state: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'kernel estimate' (keys yhat1): the indicator marks no event at this zone
- NOT LISTED direction 'cross_state' (flip on cross_state): same as signal unit 'estimate crossing (smooth-colour mode)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 212 long / 211 short marks equal; XAUUSD H4: 107 long / 107 short marks equal; NAS100 H1: 423 long / 423 short marks equal) and its exit block acts identically

### ott

- LISTED signal 'moving average crosses the OTT line (the marks drawn by default)': 43 units on H4. standard exit
- LISTED signal 'price crosses the OTT line': 43 units on H4. standard exit
- LISTED signal 'OTT line changes colour': 43 units on H4. standard exit
- LISTED direction 'dir': 43 units on H4. state key dir: long 1, short -1, flat None; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'ott_color': 43 units on H4. state key ott_color: long 1, short -1, flat None; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'fill_state': 43 units on H4. state key fill_state: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'OTT line' event ma_cross_down (line_sell): the same mark as the listed signal entry 'moving average crosses the OTT line (the marks drawn by default)' (same unit)
- NOT LISTED zone 'OTT line' event ma_cross_up (line_buy): the same mark as the listed signal entry 'moving average crosses the OTT line (the marks drawn by default)' (same unit)
- NOT LISTED zone 'OTT line' event price_cross_down (price_sell): the same mark as the listed signal entry 'price crosses the OTT line' (same unit)
- NOT LISTED zone 'OTT line' event price_cross_up (price_buy): the same mark as the listed signal entry 'price crosses the OTT line' (same unit)
- NOT LISTED zone 'support line (moving average)' (keys mavg): the indicator marks no event at this zone

### pattern_scan

- LISTED signal 'any bullish / any bearish pattern (plotted triangles and alerts)': 43 units on H4. standard exit
- LISTED signal 'any bullish / any bearish pattern (plotted triangles and alerts) [own levels]': 43 units on H4. own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'double bottom / double top': 43 units on H4. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'double bottom / double top [own levels]': 43 units on H4. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'triple bottom / triple top': 43 units on H4. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'triple bottom / triple top [own levels]': 43 units on H4. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'inverse head and shoulders / head and shoulders': 43 units on H4. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'inverse head and shoulders / head and shoulders [own levels]': 43 units on H4. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- LISTED signal 'falling wedge / rising wedge': 43 units on H4. flag PAIRED_BY_NAME in roles.py; standard exit
- LISTED signal 'falling wedge / rising wedge [own levels]': 43 units on H4. flag PAIRED_BY_NAME in roles.py; own fixed stop: long bull_stop_adj, short bear_stop_adj; stop keys not used: bear_stop, bull_stop; own fixed target: long bull_target, short bear_target; target keys not used: bear_target2, bull_target2; own entry level(s) bear_entry, bull_entry not used (the entry is at the close of the signal bar); frame OWN
- NOT LISTED zone 'bearish neckline and retest level' event breakout (bear_signal): the same mark as the listed signal entry 'any bullish / any bearish pattern (plotted triangles and alerts)' (same unit)
- NOT LISTED zone 'bullish neckline and retest level' event breakout (bull_signal): the same mark as the listed signal entry 'any bullish / any bearish pattern (plotted triangles and alerts)' (same unit)

### pivot_st

- LISTED signal 'state flip (alert; label shown by default)': 43 units on H4. standard exit
- NOT LISTED zone 'pivot support / resistance' event resistance_born (ph_mark): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'pivot support / resistance' event support_born (pl_mark): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'trailing band' event flip_down (sell): the same mark as the listed signal entry 'state flip (alert; label shown by default)' (same unit)
- NOT LISTED zone 'trailing band' event flip_up (buy): the same mark as the listed signal entry 'state flip (alert; label shown by default)' (same unit)
- NOT LISTED zone 'pivot centre line' (keys center): the indicator marks no event at this zone
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'state flip (alert; label shown by default)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 74 long / 75 short marks equal; XAUUSD H4: 33 long / 33 short marks equal; NAS100 H1: 155 long / 155 short marks equal) and its exit block acts identically

### pro_scalper

- LISTED signal 'strong signal, first bar (onset of the latched state)': 43 units on H4. flag DERIVED in roles.py; standard exit
- LISTED signal 'early signal, first bar (onset of the latched state)': 43 units on H4. flag DERIVED in roles.py; standard exit
- LISTED direction 'trend_hma': 43 units on H4. state key trend_hma: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'signal_side': 43 units on H4. state key signal_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- LISTED direction 'strong_side': 43 units on H4. state key strong_side: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED signal 'strong signal (latched; default mode)' (lat_strong_buy / lat_strong_sell): mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as signal and direction units where roles.py has them (the lead's reading, run log D-150 d)
- NOT LISTED signal 'early signal (latched; default mode)' (lat_early_buy / lat_early_sell): mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as signal and direction units where roles.py has them (the lead's reading, run log D-150 d)
- NOT LISTED signal 'strong signal, immediate (only when latching is off)' (imm_strong_buy / imm_strong_sell): empty at the published settings (flag EMPTY_AT_DEFAULTS)
- NOT LISTED signal 'early signal, immediate (only when latching is off)' (imm_early_buy / imm_early_sell): empty at the published settings (flag EMPTY_AT_DEFAULTS)

### sr_logreg

- LISTED zone 'all four events': 43 units on H4. events: support_retest = long (sup_retest); support_break = short (sup_break); resistance_retest = short (res_retest); resistance_break = long (res_break); the lead's reading of the zone events (run log D-134 (d))
- LISTED zone 'the two retests': 43 units on H4. events: support_retest = long (sup_retest); resistance_retest = short (res_retest); the lead's reading of the zone events (run log D-134 (d))
- LISTED zone 'the two breaks': 43 units on H4. events: resistance_break = long (res_break); support_break = short (sup_break); the lead's reading of the zone events (run log D-134 (d))
- NOT LISTED zone 'regression resistance levels (summary of the open list)' event resistance_born (res_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'regression support levels (summary of the open list)' event support_born (sup_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning

### supertrend

- LISTED signal 'state flip (circle mark and alert)': 43 units on H4. standard exit
- NOT LISTED zone 'trailing band' event flip_down (sell): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED zone 'trailing band' event flip_up (buy): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED direction 'trend' (flip on trend): same as signal unit 'state flip (circle mark and alert)': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 109 long / 110 short marks equal; XAUUSD H4: 56 long / 56 short marks equal; NAS100 H1: 233 long / 233 short marks equal) and its exit block acts identically

### tma_overlay

- LISTED signal 'three-bar strike': 43 units on H4. standard exit
- LISTED signal 'engulfing candle (also alerts)': 43 units on H4. standard exit
- LISTED direction 'trend_fill': 43 units on H4. state key trend_fill: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
- NOT LISTED zone 'smoothed average 21' (keys smma_21): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 50' (keys smma_50): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 100' (keys smma_100): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 200' (keys smma_200): the indicator marks no event at this zone

### ut_bot

- LISTED signal 'buy / sell mark and alert': 43 units on H4. standard exit
- LISTED signal 'buy / sell mark and alert [own levels]': 43 units on H4. own trailing stop: long stop, short stop; frame OWN
- NOT LISTED zone 'ATR trailing stop' event cross_down (sell): the same mark as the listed signal entry 'buy / sell mark and alert' (same unit)
- NOT LISTED zone 'ATR trailing stop' event cross_up (buy): the same mark as the listed signal entry 'buy / sell mark and alert' (same unit)
- NOT LISTED direction 'pos' (flip on pos): same as signal unit 'buy / sell mark and alert': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 526 long / 526 short marks equal; XAUUSD H4: 259 long / 259 short marks equal; NAS100 H1: 984 long / 984 short marks equal) and its exit block acts identically
- NOT LISTED direction 'bar_state' (flip on bar_state): same as signal unit 'buy / sell mark and alert': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (EURUSD D1: 526 long / 526 short marks equal; XAUUSD H4: 259 long / 259 short marks equal; NAS100 H1: 984 long / 984 short marks equal) and its exit block acts identically

### zlma_levels

- LISTED signal 'zero-lag line crosses the EMA': 43 units on H4. standard exit
- LISTED signal 'retest arrow': 43 units on H4. standard exit
- LISTED direction 'zlma_dir': 43 units on H4. state key zlma_dir: long 1, short -1, flat 0; closes when the state is not +1 (long) / not -1 (short), NaN included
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
| ai_neural_trend | H4 | - | 50 |
| ai_st_knn | H4 | - | 3060 |
| alphatrend | H4 | - | 16 |
| chandelier | H4 | - | 21 |
| cm_slingshot | H4 | - | 61 |
| cm_ultima | H4 | - | 49 |
| hull_suite | H4 | - | 62 |
| ict_turtle | H4 | range 10080 min | 40 |
| ict_turtle | H4 | range 1440 min | 9 |
| ict_unicorn | H4 | - | 98 |
| ml_adaptive_st | H4 | - | 108 |
| nw_rqk | H4 | - | 26 |
| ott | H4 | - | 8 |
| pattern_scan | H4 | - | 13 |
| pivot_st | H4 | - | 9 |
| pro_scalper | H4 | - | 49 |
| sr_logreg | H4 | - | 28 |
| supertrend | H4 | - | 9 |
| tma_overlay | H4 | - | 199 |
| ut_bot | H4 | - | 9 |
| zlma_levels | H4 | - | 199 |

## Questions for the lead

1. QUESTION: alphatrend zone unit 'candle-above / candle-below line alerts': the reading of the events (candle_above_line = long; candle_below_line = short) is the lead's, not the owner's words; confirm it.
2. QUESTION: pattern_scan: roles.py lists several stop keys ['bear_stop_adj', 'bull_stop_adj', 'bear_stop', 'bull_stop']; the list uses the first for each side (long bull_stop_adj, short bear_stop_adj) and does not use ['bear_stop', 'bull_stop']. Which should it be?
3. QUESTION: pattern_scan: roles.py lists several target keys ['bear_target', 'bear_target2', 'bull_target', 'bull_target2']; the list uses the first for each side (long bull_target, short bear_target) and does not use ['bear_target2', 'bull_target2']. Which should it be?
4. QUESTION: pattern_scan: the signal entries 'double bottom / double top', 'triple bottom / triple top', 'inverse head and shoulders / head and shoulders', 'falling wedge / rising wedge' carry the flag PAIRED_BY_NAME in roles.py and are listed as they are (a mark that stays true on consecutive bars is read bar by bar; a same-direction mark in a position is ignored). Keep them?
5. QUESTION: pro_scalper: the signal entries 'strong signal, first bar (onset of the latched state)', 'early signal, first bar (onset of the latched state)' carry the flag DERIVED in roles.py and are listed as they are (a mark that stays true on consecutive bars is read bar by bar; a same-direction mark in a position is ignored). Keep them?
6. QUESTION: sr_logreg zone unit 'all four events': the reading of the events (support_retest = long; support_break = short; resistance_retest = short; resistance_break = long) is the lead's, not the owner's words; confirm it.
7. QUESTION: sr_logreg zone unit 'the two retests': the reading of the events (support_retest = long; resistance_retest = short) is the lead's, not the owner's words; confirm it.
8. QUESTION: sr_logreg zone unit 'the two breaks': the reading of the events (resistance_break = long; support_break = short) is the lead's, not the owner's words; confirm it.

## Charts

AUDCAD: H4
AUDCHF: H4
AUDJPY: H4
AUDNZD: H4
AUDUSD: H4
AUS200: H4
BTCUSD: H4
CADCHF: H4
CADJPY: H4
CHFJPY: H4
EURAUD: H4
EURCAD: H4
EURCHF: H4
EURGBP: H4
EURJPY: H4
EURNZD: H4
EURUSD: H4
EUSTX50: H4
FRA40: H4
GBPAUD: H4
GBPCAD: H4
GBPCHF: H4
GBPJPY: H4
GBPNZD: H4
GBPUSD: H4
GER40: H4
HK50: H4
JPN225: H4
NAS100: H4
NZDCAD: H4
NZDCHF: H4
NZDJPY: H4
NZDUSD: H4
SpotCrude: H4
UK100: H4
US2000: H4
US30: H4
USDCAD: H4
USDCHF: H4
USDJPY: H4
XAUAUD: H4
XAUEUR: H4
XAUUSD: H4

Not listed, no qualifying year in the zone-1 history of the bar size (run log D-034; such a chart could only give error rows): BTCAUD H4, BTCEUR H4, Copper H4, ETHEUR H4, ETHGBP H4, Soybeans H4, US500 H4, Wheat H4
