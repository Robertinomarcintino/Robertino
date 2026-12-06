## 14. ai_st_knn (Pine v5; ind_ai_st_knn.py / ref_ai_st_knn.py)

Defaults (as published): atr_len 10, factor 2.0, k 10, learn_window 1000, stride 10, threshold 0.9, ma_type "SMA", rsi_len 20, ma_len 20, signal_len 10, chop_len 14, norm_window 1000, p 2.0, w 2.0, use_pca true
(use_bar_color true = colour only; no number depends on it). Script option for the other MA types: EMA, DEMA, TEMA, LSMA, WMA, HMA, ZLSMA, SMMA, THMA (all implemented, both ports agree on all ten).

- **Point:** built-in SuperTrend start-up (`pine_ta.supertrend` has a `warmup` switch, reading still assumed).
- **Reading used:** `warmup="literal"` passed through as a keyword of compute: direction is 1 from bar 0, line 0.0 on bar 0, na until the ATR exists. The script itself sets the line to na on the first bar.
- **Other reading(s):** `warmup="na"`: direction and line na while the ATR is na (bars 0..atr_len-2); the training labels of those bars are then na.
- **How settled:** keys `trend`, `st_line`, `target` bars 0..12; effect on the vote is small (labels of the first bars enter the vote of bars 1011..1014 only).
- **Status:** open (base probe keys st21 / d21).

- **Point:** "not equal" with na (label test, five-bar direction test, direction-change test). The five-bar test compares `direction[i]` for i = 1..5 with the current one; on bars 0..4 some of them do not exist (na).
- **Reading used:** `na_not_equal="false"` (comparison with na is false): labels of bars 0..4 are not zeroed by the missing history; a na label is skipped by the vote.
- **Other reading(s):** `"ieee"`: na != x true: labels of bars 0..4 become 0, na labels would enter the vote (their weight enters the total).
- **How settled:** `target` bars 0..4; `prob_up` / `prob_down` on bars 1011..1014 of a chart (bars 1..4 enter the sample at those bars, relative to the first bar the platform calculates).
- **Status:** open.

- **Point:** features need long history. Normalisation uses 1000 bars twice (z-score of each feature, then again of the combined components), so a component exists only after about 2030 bars (bar 2030 on all three real series here), and the 101 stored samples (every stride-th bar back, up to learn_window+stride) all hold a component only after about 3040 bars. In between the distance list holds na distances. The vote itself starts at bar index > norm_window+stride (1010) counted from the first bar the platform calculates, and the number of stored samples counts na distances too (condition size >= k).
- **Reading used:** all of that literally, relative to the first bar given to compute. The platform's first bar (loaded history) decides which bars are in the na region; compare on a window that starts after bar ~3100 of the platform's own history or give compute the same history (`--history`).
- **Status:** note; settled by the history start used in the comparison.

- **Point:** treatment of na distances by array.sort_indices / array.sort (ascending), and the sigma / weights that follow. If fewer than k valid distances exist, the k nearest then contain na; one na weight makes the sums na, and the probabilities become 0.0 (the guard "total > 0" is false for na). If sigma (the sorted element at index int(k/2)) is na, the same.
- **Reading used:** `sort_na="last"`: na sorts after every number; ties keep original order (stable, ASSUMED: sort_indices of equal values returns the lower index first); math.max(na, 0.0001) is na.
- **Other reading(s):** `sort_na="first"` (na first: a vote only on bars where all 101 samples are valid, i.e. from about bar 3040); unstable tie order is not offered (exact ties of Minkowski distances are rare on real prices); descending/ascending is as published (ascending).
- **How settled:** `prob_up`, `prob_down`, `knn_count` on bars 2030..3040 of a platform history that starts at the same bar as ours (or the platform's own na region).
- **Status:** open.

- **Point:** array.min / sort of values with ties and the integer index `int(k/2)`: `k/2` is a float division in v5, `int()` truncates (k = 10 -> 5; k = 7 -> 3). The sigma is the sorted distance at that 0-based index, not the median.
- **Reading used:** as stated.
- **Status:** settled by reading (no platform dependence), listed for completeness.

- **Point:** float division by zero (z-score divisor is protected by a floor of 0.00001; the MA deviation, the RSI-signal distance and the choppiness ratio are not protected; the ratio of a zero range gives log of 0 or infinity).
- **Reading used:** `div0="na"` (x / 0 gives na, as the base's `div`; log10 of 0 is -inf, of a negative na).
- **Other reading(s):** `"ieee"` (x / 0 = +-inf, 0/0 = nan).
- **How settled:** only if a flat series occurs (zero range with chop; RSI-signal mean 0). Both ports agree under both readings on the small-window real-bar tests; whether the readings differ there was not measured.
- **Status:** open (base probe m_div0).

- **Point:** `math.round(l/3)` and `math.round(l/2)` in the THMA type (default type is SMA, so not in the default path): ties away from zero as in the base; `ta.hma` half-length integerisation as in the base (floor). `math.sum(ta.tr, len)` read as a sliding sum of the true range with `ta.tr` (na on bar 0, so the choppiness value starts at bar chop_len).
- **Reading used:** base functions unchanged.
- **Status:** open for HMA / THMA only (base probe keys hma_*, m_round).

- **Point:** the last distance step: p-th power of each coordinate distance, sum in the order 1, 2, 3, 4, then power 1/p (a float); the weight is exp(-(d^w) / (2 * sigma^2)) with the power function, not a multiplication. The port uses libm pow (numba and Python's `**`); a last-bit difference to the platform is possible.
- **Status:** note (affects the last digits only; compared with a tolerance).

- **Point:** the gating state: `last_signal_dir` (script variable `last_dir`) is kept across bars and updated first by the long gate, then by the short gate in the same bar (both may fire in one bar only when the threshold is low). The "major side" state is changed only inside the test (direction differs from the previous bar's direction, na counted as 0, or a raw signal this bar). It starts at 0 and is never reset. A flip of the SuperTrend with no agreeing signal direction does not change it. `major_long` / `major_short` are the crossovers of that state around 0 (so a jump from -1 to +1 is only `major_long`, 0 to -1 only `major_short`).
- **Reading used:** literal.
- **Status:** settled by reading.

- **Point:** information not available at the bar: none found (no negative offsets, no security, no last-bar loops). The labels at SuperTrend flips (text with the probability), the bar colour and the fills are display only. The label for a flip is on the flip bar itself.
- **Reading used:** all events on the bar where the script computes them.
- **Status:** note.

- **Not exposed (local scope):** sigma, total weight, the single weights, the sorted index array (all inside the vote block). The probabilities and the neighbour count carry what matters.
- **Volume:** not used by any output.
- **max_bars_back = 2000** in the declaration: the lookbacks used here are at most 1010 + 1000-bar windows, within it; no truncation effect expected.
- **Alerts:** 'Long' = major_long, 'Short' = major_short, 'Signal' = either (event keys give both; the combined one is their OR). Plot of the up / down lines uses the major side, not the SuperTrend direction: the line shows only after the first confirmation.
