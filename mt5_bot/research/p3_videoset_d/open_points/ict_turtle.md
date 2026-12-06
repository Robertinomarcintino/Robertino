# Open points: ict_turtle (range break + structure-shift entry tracker, Pine 5)

Form as in OPEN_POINTS.md. Port: `ind_ict_turtle.py`, `ref_ict_turtle.py`. Defaults as published: mss_len 10, higher_tf_minutes 60 (the "60" timeframe input), breakout "Wick", entry_method "Classic", tpsl_method "Dynamic", risk "Low" (stop multiple 3.5), tp_percent 0.3, sl_percent 0.4; constants: atr_len 5, rr 0.9, max_tp_last_hour False, window 4900 bars. Extra keywords: `tf_minutes` (required), `from_bar0`, `bar_len_cast`.

- **Point:** how the "higher timeframe" range is made. NOT `request.security`: the script computes the bar count N = (higher size in minutes) / (chart size in minutes) and takes highest high / lowest low over that many CHART bars (including the current bar). So the base's missing `security` is not needed. The chart bar size is needed: `compute(bars, tf_minutes=...)` (float minutes; required, not inferred; the module raises if it is missing).
- **Reading used:** N = trunc(higher / chart) (ASSUMED `bar_len_cast="trunc"`; the source declares the result as an integer while the division gives a decimal; the other reading is rounding, `bar_len_cast="round"`). Only matters when the sizes do not divide evenly.
- **Other reading(s):** rounding; or the platform refusing a non-integer ratio.
- **How the platform comparison settles it:** `range_high` / `range_low` on a chart whose size does not divide 60 (for example a 45-minute chart).
- **Status:** open (equal for dividing sizes).

- **Point:** with the default higher size (60) the original stops with a runtime error on any chart of 60 minutes or more (H1, H4, D1 ...): it needs a chart size below the higher size. The port raises ValueError in that case. The real test pairs are therefore run with larger `higher_tf_minutes` (tests only; not a default).
- **Status:** documented property.

- **Point (window, look-ahead of the original):** all logic runs only for bars with bar_index > last_bar_index - 4900, i.e. the last 4900 bars of the chart as loaded; counters (the win / loss counters) start at 0 at the window start; the setup list starts empty there. So the original's past setups, entries and the adaptive side depend on how many bars the chart holds (what the chart shows afterwards is a function of the day the chart was loaded). The port: default window = last `window_bars` (4900) bars of the bars given (`from_bar0=False`); `from_bar0=True` processes from bar 0. With at most 4900 bars given both are the same.
- **Status:** documented property. Platform comparison is valid only if the bars given have the same last bar and the same length-vs-4900 relation as the chart.

- **Point (important, original behaviour):** a setup freezes the range of the bar on which it is created and is replaced only when it has an exit price. If the first window bar has no range yet (range needs N bars of history before the window start), the first setup keeps a na range and never leaves the waiting state: no signals at all. This happens in the port when the window covers bar 0 (any input of at most 4900 bars, or from_bar0=True) and the range is na on bar 0. The original behaves the same on a chart with fewer than 4900 + N bars. For useful output give more than 4900 + N bars (the window then starts after the history), or set `window_bars` smaller than the length given. Tests use window_bars = length - 400.
- **Status:** documented; decision for the lead how many bars to feed.

- **Point:** a setup that has not yet entered is never dropped: if the break or the structure-shift entry never comes, it waits forever and blocks creation of new setups (the check is only "has an exit price"). Reproduced.

- **Point:** order inside a bar (reproduced): create / replace setup (time must be later than the setup's start to test the range break, later than the break bar to test entry), range break (low side tested first), entry, then take profit and stop loss tests on the SAME bar as the entry, then the mark block. Take profit and stop loss are two independent tests: if both are true on one bar both alert ticks are true, the stop overwrites the exit (state stop-loss) and the counters net to zero (+1 then -1); only the stop mark is drawn.
- **Status:** none open; test `tp_tick & sl_tick` appears on bars where both hit.

- **Point:** adaptive entry: the side after a break is chosen by comparing the counters (long wins - losses vs short). After a range-low break: long if classic or high counter > low counter, else short; after a range-high break: short if classic or high counter <= low counter, else long. The sweep record is "sellside" for a low break and "buyside" for a high break whatever the traded side. Counters are updated only in the exit tests above and start at 0 at the window start. Ported; exposed as `high_breaks`, `low_breaks`.

- **Point:** the wick method uses the previous bar's `mss_len`-bar extreme (value of bar i-1, which includes bar i-1) both as trigger and as entry price; the stop of the dynamic method uses the CURRENT bar's extreme over `mss_len` bars and the current ATR(5). If the current bar is the trigger bar its own high / low is inside that extreme. Ported as written. Entry price with "Close" is the close.

- **Point:** `liq_top` / `liq_bottom`: the script draws the target-liquidity box (option off by default) with half height atr/3 taken at the moment of drawing, which is the LAST bar for every setup. The port uses the ATR of each bar. Box start / end times (range bar time and break bar time) are not exposed.

- **Point:** alerts. The script's alert conditions are gated by "not the initial run" (false on all history bars except the last confirmed history bar and live bars). The port's `buy`, `sell`, `tp_tick`, `sl_tick` are the ticks themselves (the marks the chart shows), not the gated alert values. The plotted marks (`mark_*`) come from the state block and equal the ticks except that the take-profit mark is lost when the stop is also hit on that bar.

- **Point:** unused / cosmetic: the "exit" label based on a day-end field is never set (no output); the "take profit at range edge" option is a constant false (kept as a switch `max_tp_last_hour`, default False); the backtest table is not ported (statistics, not per-bar). Setups kept in the list for drawing: only the newest 126 are drawn; no effect on outputs.

- **Point:** volume: none used. The ATR(5) start-up (first value on bar 4) and highest / lowest start-up (first value on bar n-1) come from `pine_ta`.
- **Point:** `time` comparisons use bar times (bars are strictly increasing, so "time > start" is "a later bar").

- **Output-only copy:** built, 24 outputs + 7 bar plots + 4 own plotshapes = 35 plots. All keys come from the script's globals; the fields of the newest setup are read through `newest setup object` behind na guards (global `var` object): not yet tried on the platform (if the platform rejects object field access inside `plot`, the lead should tell me which keys to drop).
