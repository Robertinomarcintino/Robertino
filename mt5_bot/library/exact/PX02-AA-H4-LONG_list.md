# Unit list 'pairs', group A, addendum PX02-AA-H4-LONG

Written by research/p3_exact/make_level.py. Nothing here is frozen: the lead reads this text and freezes the list. Units: 61490, charts: 43 (instruments: 43). roles.py read at run time (SHA-256 94c59b8373f92f6fc3adc3cd9e762f1a5cf7e98e3cbe759c67a9d00e98dab27a).

## The rules in plain words

- A unit is one setup on one instrument and one chart bar size. Level 'pairs' (owner's design, run log D-130 step 5, his words as logged: every ordered pair, A direction + B signal AND B direction + A signal; no pair is skipped because of a result in step 4).
- One unit = one SIGNAL entry of indicator B (every signal entry as listed in level 'alone', standard exit frame, and the OWN frame once more where B has own levels) filtered by one DIRECTION entry of another indicator A (A and B are different indicators). A buy mark of B opens a trade only if A's state is +1 at that close, a sell mark only if A's state is -1; a NaN or flat state lets nothing through.
- The opposite mark of B closes an open trade at its close whether or not A agrees; it opens the opposite trade only if A agrees (reading of the lead).
- A candle that carries BOTH a buy and a sell mark of B is a candle with no mark of B (reading of the lead): no entry and no exit by mark on that candle; the stop still acts. The rehearsal counts these candles per unit (column both_marks_candles_after_warmup).
- A's state changing during a trade does NOT close the trade (reading of the lead). Only B's opposite mark, the stop (and the target / own exit mark of the frame) end it.
- Direction entries that are 'same as' a listed signal entry of the same indicator (level 'alone') are still valid filters here; every direction entry of the roles inventory is used.
- Warm-up of a unit = the later of the two components' warm-ups (roles.test_warmup of each, with its own parameters); events up to and including that bar are discarded.
- Entry (the owner's definition): fill at the close of the signal bar (fill_at signal_close); stop 1.5 x ATR(14) of the signal bar from the fill, no target, no bar limit, in the standard frame.
- Bar sizes: ml_nn_engine daily only; ict_turtle its published range on M15 and two ranges on each larger bar size, each range its own unit (as filter or as signal indicator); ict_turtle and ict_unicorn carry window_from = first_ready.
- Charts: as in level 'alone' (group A).

## Counts

Pair setups (one signal entry of B x one direction entry of A, A and B different indicators): 1363. Units: 61490 on 43 charts.

| role | units |
|---|---|
| pair | 61490 |
| total | 61490 |

| indicator (B, the signal) | H4 | total |
|---|---|---|
| ai_neural_trend | 1290 | 1290 |
| ai_st_knn | 2580 | 2580 |
| alphatrend | 3999 | 3999 |
| chandelier | 2666 | 2666 |
| cm_slingshot | 2666 | 2666 |
| cm_ultima | 2666 | 2666 |
| hull_suite | 1333 | 1333 |
| ict_turtle | 4816 | 4816 |
| ict_unicorn | 5160 | 5160 |
| ml_adaptive_st | 1333 | 1333 |
| nw_rqk | 2580 | 2580 |
| ott | 3741 | 3741 |
| pattern_scan | 13760 | 13760 |
| pivot_st | 1333 | 1333 |
| pro_scalper | 2494 | 2494 |
| supertrend | 1333 | 1333 |
| tma_overlay | 2666 | 2666 |
| ut_bot | 2580 | 2580 |
| zlma_levels | 2494 | 2494 |
| total | 61490 | 61490 |

| indicator (A, the filter) | H4 |
|---|---|
| ai_neural_trend | 3956 |
| ai_st_knn | 3870 |
| alphatrend | 1892 |
| chandelier | 1935 |
| cm_slingshot | 1935 |
| cm_ultima | 1935 |
| hull_suite | 1978 |
| ict_turtle | 7396 |
| ict_unicorn | 3698 |
| ml_adaptive_st | 1978 |
| nw_rqk | 3870 |
| ott | 5676 |
| pattern_scan | 0 |
| pivot_st | 1978 |
| pro_scalper | 5805 |
| supertrend | 1978 |
| tma_overlay | 1935 |
| ut_bot | 3870 |
| zlma_levels | 5805 |

Exact units per chart by bar size: H4 1430 (a range of values = charts differ, e.g. an indicator that cannot run on a bar size or a chart that lacks a variant); total 61490 units.

Charts per bar size: H4 43 (total 43); units per chart (mean) 1430.0

## Per indicator: listed and not listed

### ai_neural_trend

- NOT LISTED zone 'ratcheting line' event flip_down (sell): the same mark as the listed signal entry 'state flip (mark and alert)' (same unit)
- NOT LISTED zone 'ratcheting line' event flip_up (buy): the same mark as the listed signal entry 'state flip (mark and alert)' (same unit)

### ai_st_knn

- NOT LISTED zone 'SuperTrend line (plotted by major side)' event st_flip_down (st_short_mark): the same mark as the listed signal entry 'SuperTrend flip circle' (same unit)
- NOT LISTED zone 'SuperTrend line (plotted by major side)' event st_flip_up (st_long_mark): the same mark as the listed signal entry 'SuperTrend flip circle' (same unit)

### alphatrend

- NOT LISTED zone 'AlphaTrend line' event price_crosses_line (alert_price_cross): either-direction event (no side)

### chandelier

- NOT LISTED zone 'trailing stop' event flip_down (sell): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED zone 'trailing stop' event flip_up (buy): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)

### cm_slingshot

- NOT LISTED zone 'fast EMA' event entry_dn (entry_dn): the same mark as the listed signal entry 'conservative entry' (same unit)
- NOT LISTED zone 'fast EMA' event entry_up (entry_up): the same mark as the listed signal entry 'conservative entry' (same unit)
- NOT LISTED zone 'fast EMA' event pullback_dn (pullback_dn): the same mark as the listed signal entry 'aggressive pullback' (same unit)
- NOT LISTED zone 'fast EMA' event pullback_up (pullback_up): the same mark as the listed signal entry 'aggressive pullback' (same unit)
- NOT LISTED zone 'slow EMA' (keys ema_slow): the indicator marks no event at this zone

### cm_ultima

- NOT LISTED zone 'first moving average' event candle_down_through (price_cross_dn_1): the same mark as the listed signal entry 'candle crosses the first average' (same unit)
- NOT LISTED zone 'first moving average' event candle_up_through (price_cross_up_1): the same mark as the listed signal entry 'candle crosses the first average' (same unit)
- NOT LISTED zone 'second moving average' event candle_down_through (price_cross_dn_2): the same mark as the listed signal entry 'candle crosses the second average' (same unit)
- NOT LISTED zone 'second moving average' event candle_up_through (price_cross_up_2): the same mark as the listed signal entry 'candle crosses the second average' (same unit)

### hull_suite

- NOT LISTED zone 'Hull band' event cross_down (down): the same mark as the listed signal entry 'Hull lines cross (alerts only, no label mark)' (same unit)
- NOT LISTED zone 'Hull band' event cross_up (up): the same mark as the listed signal entry 'Hull lines cross (alerts only, no label mark)' (same unit)

### ict_turtle

- NOT LISTED zone 'frozen range' event high_break (grab_buyside): range break: the indicator's direction plan_side covers it
- NOT LISTED zone 'frozen range' event low_break (grab_sellside): range break: the indicator's direction plan_side covers it
- NOT LISTED zone 'swept level and liquidity box' (keys liq_level, liq_top, liq_bottom): the indicator marks no event at this zone
- NOT LISTED own exit 'take profit / stop loss ticks' (tp_tick, sl_tick): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'outcome marks on the chart' (mark_tp_top, mark_tp_bottom, mark_sl_top, mark_sl_bottom): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'exit price' (exit_price): outcome of the indicator's own trade; stop / target levels carry it

### ict_unicorn

- NOT LISTED zone 'breaker block of the setup' event block_became_breaker_bear (bb_bear_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'breaker block of the setup' event block_became_breaker_bull (bb_bull_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'fair value gap of the setup' event gap_born_bear (fvg_bear_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'fair value gap of the setup' event gap_born_bull (fvg_bull_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED own exit 'take profit / stop loss ticks' (tp_tick, sl_tick): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'outcome marks on the chart' (mark_tp_top, mark_tp_bottom, mark_sl_top, mark_sl_bottom): outcome of the indicator's own trade; stop / target levels carry it
- NOT LISTED own exit 'exit price' (exit_price): outcome of the indicator's own trade; stop / target levels carry it

### ml_adaptive_st

- NOT LISTED zone 'supertrend line' event flip_down (sell): the same mark as the listed signal entry 'trend shift (mark and alert)' (same unit)
- NOT LISTED zone 'supertrend line' event flip_up (buy): the same mark as the listed signal entry 'trend shift (mark and alert)' (same unit)

### ml_nn_engine

- NOT LISTED zone 'halo band' event cash_pulse (cash_exit): an exit mark of the indicator (cash_exit), used as the own exit of its long-only signal unit, not an entry
- NOT LISTED zone 'halo band' event long_pulse (long_entry): the same mark as the listed signal entry 'long entry pulse' (same unit)
- NOT LISTED zone 'neural axis (EMA 34)' (keys axis): the indicator marks no event at this zone
- NOT LISTED zone 'structure line EMA 120' (keys ema120): the indicator marks no event at this zone
- NOT LISTED zone 'structure line EMA 250' (keys ema250): the indicator marks no event at this zone
- NOT LISTED on M15, H1, H4: roles.py bar_sizes: daily only

### nw_rqk

- NOT LISTED zone 'kernel estimate' (keys yhat1): the indicator marks no event at this zone

### ott

- NOT LISTED zone 'OTT line' event ma_cross_down (line_sell): the same mark as the listed signal entry 'moving average crosses the OTT line (the marks drawn by default)' (same unit)
- NOT LISTED zone 'OTT line' event ma_cross_up (line_buy): the same mark as the listed signal entry 'moving average crosses the OTT line (the marks drawn by default)' (same unit)
- NOT LISTED zone 'OTT line' event price_cross_down (price_sell): the same mark as the listed signal entry 'price crosses the OTT line' (same unit)
- NOT LISTED zone 'OTT line' event price_cross_up (price_buy): the same mark as the listed signal entry 'price crosses the OTT line' (same unit)
- NOT LISTED zone 'support line (moving average)' (keys mavg): the indicator marks no event at this zone

### pattern_scan

- NOT LISTED zone 'bearish neckline and retest level' event breakout (bear_signal): the same mark as the listed signal entry 'any bullish / any bearish pattern (plotted triangles and alerts)' (same unit)
- NOT LISTED zone 'bullish neckline and retest level' event breakout (bull_signal): the same mark as the listed signal entry 'any bullish / any bearish pattern (plotted triangles and alerts)' (same unit)

### pivot_st

- NOT LISTED zone 'pivot support / resistance' event resistance_born (ph_mark): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'pivot support / resistance' event support_born (pl_mark): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'trailing band' event flip_down (sell): the same mark as the listed signal entry 'state flip (alert; label shown by default)' (same unit)
- NOT LISTED zone 'trailing band' event flip_up (buy): the same mark as the listed signal entry 'state flip (alert; label shown by default)' (same unit)
- NOT LISTED zone 'pivot centre line' (keys center): the indicator marks no event at this zone

### pro_scalper

- NOT LISTED signal 'strong signal (latched; default mode)' (lat_strong_buy / lat_strong_sell): mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as signal and direction units where roles.py has them (the lead's reading, run log D-150 d)
- NOT LISTED signal 'early signal (latched; default mode)' (lat_early_buy / lat_early_sell): mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as signal and direction units where roles.py has them (the lead's reading, run log D-150 d)
- NOT LISTED signal 'strong signal, immediate (only when latching is off)' (imm_strong_buy / imm_strong_sell): empty at the published settings (flag EMPTY_AT_DEFAULTS)
- NOT LISTED signal 'early signal, immediate (only when latching is off)' (imm_early_buy / imm_early_sell): empty at the published settings (flag EMPTY_AT_DEFAULTS)

### sr_logreg

- NOT LISTED zone 'regression resistance levels (summary of the open list)' event resistance_born (res_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning
- NOT LISTED zone 'regression support levels (summary of the open list)' event support_born (sup_new): a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning

### supertrend

- NOT LISTED zone 'trailing band' event flip_down (sell): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)
- NOT LISTED zone 'trailing band' event flip_up (buy): the same mark as the listed signal entry 'state flip (circle mark and alert)' (same unit)

### tma_overlay

- NOT LISTED zone 'smoothed average 21' (keys smma_21): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 50' (keys smma_50): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 100' (keys smma_100): the indicator marks no event at this zone
- NOT LISTED zone 'smoothed average 200' (keys smma_200): the indicator marks no event at this zone

### ut_bot

- NOT LISTED zone 'ATR trailing stop' event cross_down (sell): the same mark as the listed signal entry 'buy / sell mark and alert' (same unit)
- NOT LISTED zone 'ATR trailing stop' event cross_up (buy): the same mark as the listed signal entry 'buy / sell mark and alert' (same unit)

### zlma_levels

- NOT LISTED zone 'trend box' event retest_dn (retest_dn): the same mark as the listed signal entry 'retest arrow' (same unit)
- NOT LISTED zone 'trend box' event retest_up (retest_up): the same mark as the listed signal entry 'retest arrow' (same unit)
- NOT LISTED zone 'zero-lag line' (keys zlma): the indicator marks no event at this zone
- NOT LISTED zone 'EMA line' (keys ema): the indicator marks no event at this zone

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
| supertrend | H4 | - | 9 |
| tma_overlay | H4 | - | 199 |
| ut_bot | H4 | - | 9 |
| zlma_levels | H4 | - | 199 |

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

AUDCAD: H4 (1430)
AUDCHF: H4 (1430)
AUDJPY: H4 (1430)
AUDNZD: H4 (1430)
AUDUSD: H4 (1430)
AUS200: H4 (1430)
BTCUSD: H4 (1430)
CADCHF: H4 (1430)
CADJPY: H4 (1430)
CHFJPY: H4 (1430)
EURAUD: H4 (1430)
EURCAD: H4 (1430)
EURCHF: H4 (1430)
EURGBP: H4 (1430)
EURJPY: H4 (1430)
EURNZD: H4 (1430)
EURUSD: H4 (1430)
EUSTX50: H4 (1430)
FRA40: H4 (1430)
GBPAUD: H4 (1430)
GBPCAD: H4 (1430)
GBPCHF: H4 (1430)
GBPJPY: H4 (1430)
GBPNZD: H4 (1430)
GBPUSD: H4 (1430)
GER40: H4 (1430)
HK50: H4 (1430)
JPN225: H4 (1430)
NAS100: H4 (1430)
NZDCAD: H4 (1430)
NZDCHF: H4 (1430)
NZDJPY: H4 (1430)
NZDUSD: H4 (1430)
SpotCrude: H4 (1430)
UK100: H4 (1430)
US2000: H4 (1430)
US30: H4 (1430)
USDCAD: H4 (1430)
USDCHF: H4 (1430)
USDJPY: H4 (1430)
XAUAUD: H4 (1430)
XAUEUR: H4 (1430)
XAUUSD: H4 (1430)

Not listed, no qualifying year in the zone-1 history of the bar size (run log D-034; such a chart could only give error rows): BTCAUD H4, BTCEUR H4, Copper H4, ETHEUR H4, ETHGBP H4, Soybeans H4, US500 H4, Wheat H4
