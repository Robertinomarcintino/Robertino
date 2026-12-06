## 16. ml_nn_engine (Pine v6; ind_ml_nn_engine.py / ref_ml_nn_engine.py)

Defaults (as published): response "Balanced" (normalisation length 100, horizon 8, learning rate 0.0030, warm-up samples 150, confirmations 3 to enter / 2 to exit), selectivity "Balanced" (entry 0.55, exit 0.39),
enforce_daily true, audit start 1420070400000 ms (1 Jan 2015), cost per entry or exit 0.07 %. The other inputs (candle tint, pulses, structure lines, dashboard, colours) change display only, not a number.
"Fast" = (60, 5, 0.0045, 100, 2, 1) and "Smooth" = (160, 13, 0.0018, 220, 5, 3) in the same order; "Responsive" = (0.51, 0.43), "Selective" = (0.59, 0.35).

- **Point:** daily-only refusal. The script stops with a runtime error on the first bar when the chart is not a one-day chart (the flag is the platform's own: daily and multiplier 1).
- **Reading used:** keyword `enforce_daily=True` (published default) raises RuntimeError on bars that are not daily. The flag is decided from the data: median spacing of `bars["t"]` between 23 h and 25 h counts as daily (less than 2 bars: not daily). `is_daily=True/False` overrides the inference. `enforce_daily=False` runs the calculation on any bar size; all lengths are then bar counts, not days, and the audit uses the bar's open time.
- **Other reading(s):** a daily chart whose session spacing is not near 24 h (e.g. monthly or a custom session) would be classified by spacing only.
- **How settled:** only a daily platform chart for the comparison; for H1 / H4 charts the platform refuses to run the original (use the daily chart; the non-daily run of our port has nothing to be compared with).
- **Status:** open (the inference rule is ours).

- **Point:** `syminfo.mintick` enters as a floor (4 times the tick) under the ATR that scales the learning target. It is a symbol property, not in the bars.
- **Reading used:** keyword `mintick`, ASSUMED 0.0 (no floor). With a real tick the floor matters only when the ATR of the bar 8 / 5 / 13 bars back is smaller than 4 ticks (flat markets).
- **Other reading(s):** pass the instrument's real tick size; the lead should do so for the platform comparison.
- **How settled:** keys `neural_out`, `bull_prob` (the target feeds the weights).
- **Status:** open.

- **Point:** the learned state depends on the first bar of history. Weights start from fixed sine values (30 input weights from index 1..30 times 12.9898, 5 output weights from index 1..5 times 7.233; biases and all moment arrays 0), one training step per bar from bar index norm_len + horizon + 60 + 1 on (168 + 1 = bar 169 for "Balanced") while all six features exist, and there is no reset. Any difference in the first bar the platform loaded gives different weights for the whole chart (small but permanent, with decaying influence).
- **Reading used:** bar 0 of the bars given is the script's first bar.
- **How settled:** run `compare_tv` with `--history` that starts at the same bar as the platform's loaded history, or compare on a platform chart with a known first bar; keys `neural_out`, `bull_prob`, `resolved_samples` from bar ~169.
- **Status:** open (history length).

- **Point:** floating-point order. Every sum (hidden activations: bias then the six weights times features in feature order; output: bias then five terms), the moment update `decay * old + ((1 - decay) * g) * g`, the weight update `(w + (rate * g) / sqrt(moment + eps)) - (rate * penalty) * w`, and the order of the updates (output weights first, then output bias, then for each hidden unit its six input weights and then its bias; the hidden gradients are taken from the output weights BEFORE their update) are reproduced literally. Prediction of a bar happens after that bar's training step. exp / sin / sqrt come from the C library in both ports; a platform with a different exp can differ in the last bits and the online recursion carries such differences forward (expected size around 1e-15 relative, not measured).
- **Status:** note; compare with a tolerance (1e-9 suggested for `neural_out` and `bull_prob`), not bitwise.

- **Point:** na handling of math.max / math.min inside the clamp helper and of comparisons. The RSI slope feature is na until bar 14 (the RSI's first value), so the "all features ready" flag, the training, the network output (0.0 when not ready), the structural score, the combined score and the probability are na / 0 on the first 14 bars, and the state machine does not move while not ready. All other features have fallbacks (0, or 1 for the ratio features) and are never na.
- **Reading used:** clamp of na gives na (base convention for math.max/min); comparisons with na are false.
- **How settled:** keys `bull_prob`, `combined`, `neural_out` bars 0..20.
- **Status:** open (base probe m_max_na / m_min_na).

- **Point:** the safe-ratio helper returns its fallback for na inputs and for an absolute divisor of 1e-10 or less; `ta.change`, `math.sum` (read as a sliding sum of the absolute one-bar changes over 10 bars, na until bar 10) and `ta.linreg(close, 20, 0)` follow the base.
- **Reading used:** as the base; fallbacks make the features 0 (or 0 after `- 1`) during the start-up bars.
- **Status:** note.

- **Point:** VOLUME DEPENDENCE. Feature 6 (candle pressure) is the body share of the range times the relative volume (volume over its 50-bar average, clamped to 0..3) halved. It is fed to the network (not to the structural score), so the network output, the blend, the bull probability, the risk, the state machine and the audit all depend on volume. Our `bars["v"]` is tick volume; the platform's `volume` differs, so the comparison will not be exact on any key except those not downstream of the network (`axis`, `ema120`, `ema250`, `return10`, `drawdown63`, `vol_ratio`, `fast_drop_thr`, `structural`, `crisis_*` legs without the probability). A na volume is replaced by 1.0 (then the relative volume is 1); zero volume gives a zero average and the fallback 1.0.
- **Reading used:** `bars["v"]`.
- **How settled:** run `compare_tv` with the history file that carries the platform's own volume, if the tool can feed it, or compare first only the volume-free keys.
- **Status:** open.

- **Point:** position state, warning state and counters. The state starts LONG (not cash) on bar 0. It changes only on bars where all features exist. In long: the exit counter counts consecutive raw-exit bars (reset to 0 otherwise); the position leaves on a crisis alarm at once or when the counter reaches the confirmation count; entry counter reset to 0. In cash: the entry counter counts consecutive raw-entry bars without a crisis alarm; at the confirmation count the position returns. Counters are reset at each transition. The warning state is "long and (raw exit or risk >= 0.55)" with the final state of the bar. Values `entry_count` / `exit_count` are the counters at the end of the bar.
- **Reading used:** literal. `model_long` is +1 / 0 (cash is flat, not short).
- **Status:** settled by reading (depends on the probability, so see volume and history points).

- **Point:** crisis alarm thresholds are fixed numbers in the code (not inputs): fast leg = 10-bar return at or below minus max(0.06, 6 * ATR14 / close) and ATR ratio (ATR14 over its 100-bar average) at or above 1.45; slow leg = drawdown from the 63-bar highest close at or below -0.14, close below EMA120 and ATR ratio at or above 1.25. Exposed through `crisis_fast_leg`, `crisis_slow_leg`, `crisis_alarm`, `crisis_alert` and the values `return10`, `drawdown63`, `vol_ratio`, `fast_drop_thr`. The alert 'crisis stress' is the alarm and not the alarm one bar before (on bar 0 the previous value is na, taken as false, so it fires if the alarm holds on bar 0; practically never).
- **Status:** settled by reading.

- **Point:** the script's own audit (lagged long/cash equity, buy-and-hold equity, max drawdowns; data-window plots and dashboard). It is reproduced as value outputs only so that the platform comparison has more keys; it is the script's display, not a result of ours, and no performance statement is made from it. It uses the bar's open time in milliseconds (`t * 1000` here) against the audit start input, resets on the first bar at or after the start, then compounds `(1 + overnight) * (1 + intraday) - 1` with the position of one and two bars ago, minus the one-way cost on a position change (floored at -0.999).
- **Reading used:** literal; before the audit start the equities stay 1.0.
- **Status:** note.

- **Information not available at the bar:** none found (no offsets, no security, no loops over the visible chart). Realtime caveats: training and state changes run only on the confirmed close, so intrabar values on the live bar are computed with the weights of the last confirmed bar and can differ from the closed bar's values; our events are for closed bars. Table and dashboard exist only on the last bar (display). `max_bars_back` 1500: all look-backs used are far below.
- **Pine v6 notes:** logical operators short-circuit in v6 (no side effects here, so no effect); bool values are never na (the previous crisis flag on bar 0 is false); `int / int` is not used (every ratio has a float side). `na(volume)` branch kept.
- **Not ported (display only):** dashboard texts, colour gradients, halo transparency, candle tint, background colour (crisis alarm is exposed), the educational-notice table.
- **Plot count of the output-only copy:** 61 of 64 platform plot calls (the source's own plots, the 7 base plots and one plot per output key); close to the limit, do not add plots.
