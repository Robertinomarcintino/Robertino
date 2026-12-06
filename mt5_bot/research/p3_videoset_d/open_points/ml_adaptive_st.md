## 21. ml_adaptive_st (Pine v5; ind_ml_adaptive_st.py / ref_ml_adaptive_st.py)

Defaults (as published): atr_len 10, factor 3, train_len 100, high_pct 0.75, mid_pct 0.5, low_pct 0.25 (the other inputs are colours / transparency only).

- **Point:** the script imports a platform library (name `ta`, version 7) WITHOUT an alias. Reading shows the library namespace is therefore also called `ta`. Calls with that prefix in the code: atr(atr_len) once for the ATR series and atr(7) once for the label height only; highest(series, train_len); lowest(series, train_len); crossunder(dir, 0) and crossover(dir, 0) (marks and alerts, 2 times each). All five names are also built-ins. The text does not say which one the platform runs. No other library function is called. The library source is not held.
- **Reading used:** all five treated as the built-ins (pine_ta). Nothing of the library is guessed.
- **Other reading(s):** library versions of these names, if the library exports them; result may differ in start-up (na handling) of highest/lowest/atr.
- **How the platform comparison settles it:** keys `atr`, `atr_max`, `atr_min`, `buy`, `sell` from bar 0.
- **Status:** open.

- **Point:** stop test of the clustering loop compares the newest centre with the one before using "not equal". When a centre is na (empty cluster, or na range at the start) the result of "na != x" is not given by the text. On real bars empty clusters happen (EURUSD D1: 9 of 2401 clustered bars, XAUUSD H4: 43, NAS100 H1: 9 in the first 2500 bars), and equal start centres (flat ATR window) give all three clusters empty.
- **Reading used:** `na_not_equal="false"` (every comparison with na is false, base convention): an na centre counts as "settled", the loop ends when the other centres are settled. A centre that became na stays na for the rest of that bar's passes (its distances are na, it is never nearest).
- **Other reading(s):** `na_not_equal="ieee"` (na != x is true): the loop would never end on a bar with an empty cluster (platform would stop the script with a loop-time error); compute then raises after max_iter passes. Since the script runs on charts with empty clusters this reading is judged unlikely.
- **How settled:** keys `iterations`, `size_*`, `centroid_*` on bars where a size is 0.
- **Status:** open.

- **Point:** loop details taken literally: start centres = range-low + range * fraction (computed as low + (high-low)*fraction) from the highest / lowest ATR of the train window; each pass walks the window from oldest to newest; a value goes to a cluster only if strictly nearer to its centre than to both others (a tie goes nowhere); new centre = mean of the cluster; the clusters are stored newest first (insertion at the front) so the mean is summed newest value first, plain running sum divided by the count; an empty cluster has mean na; the stop test starts true on the first pass (array of size 1). The new first element is pushed in front each pass, the test compares element 0 with element 1.
- **Reading used:** as above. The mean is a plain sequential sum from index 0 (ASSUMED that the platform's array average is a plain sum / size, not a compensated sum).
- **Other reading(s):** compensated or different summation order changes the last bits; the stop test is exact-equality so a changed order could change the number of passes in rare cases.
- **How settled:** `centroid_*`, `iterations` (the last digits of the centres, the pass count).
- **Status:** open.

- **Point:** highest / lowest of the ATR over train_len bars while the window still holds na (ATR starts on bar 9, so bars 99..107 and earlier). The clustering runs from bar 99 on (bar_index >= train_len-1) but the range is na until bar 108 with the base reading, so start centres and everything downstream are na on bars 99..107 and the cluster is -1 (no centre).
- **Reading used:** `window_na="propagate"` (base highest/lowest give na when the window holds na).
- **Other reading(s):** `window_na="skip"`: range available from bar 9 (window of the bars that exist), start centres exist on bars 9..98 (the clustering itself still starts at bar 99; before that the start centres are used as centres) and the SuperTrend starts about 99 bars earlier.
- **How settled:** keys `atr_max`, `atr_min`, `cluster`, `assigned_centroid` on bars 9..110.
- **Status:** open (also a probe key of the base: hi_gap10).

- **Point:** minimum of the three distances when one distance is na (a centre is na) and the index lookup of that minimum.
- **Reading used:** `min_skips_na=True`: the array minimum ignores na entries; the first index whose distance equals the minimum is the cluster (ties go to the lower index: high before medium before low); if every distance is na the minimum is na and the lookup is taken as "not found" = -1, then the centre used is na.
- **Other reading(s):** `min_skips_na=False`: one na distance gives na minimum and cluster -1. Also: the index lookup of an na value could return 0 instead of -1 (not offered as a switch; the source itself tests for -1, which suggests -1).
- **How settled:** key `cluster` on bars with an empty cluster (-1 vs 0..2) and bars 99..107.
- **Status:** open.

- **Point:** the SuperTrend is a user function called once per bar with the chosen centre in place of the ATR. Its history reads (previous band, previous line, previous input) see the final values of the previous bar. Start: direction 1 while the previous input is na; previous bands na become 0 (nz). This is the same procedure as the built-in SuperTrend of the base, but written with a user function; the ratchet comparisons with na are false.
- **Reading used:** line by line; `dir_raw` 1 = down, -1 = up (never na); `trend` = -dir_raw.
- **Other reading(s):** none beyond the na rules above.
- **How settled:** keys `st_line`, `dir_raw` from bar 0 (on bar 0 both bands fall back to the nz value 0, so the line is 0.0 on bar 0, then na from bar 1 while the centre is na (the previous close is above the nz value 0, so the raw na band is taken); same as the base supertrend literal warm-up).
- **Status:** open.

- **Point:** cluster change alerts use the previous bar's cluster, which is na on bar 0 (comparison false).
- **Reading used:** event false on bar 0 (cluster is -1 there anyway, so both readings give the same value).
- **Status:** settled by construction.

- **Point:** alerts include `barstate.isconfirmed`; on historical bars it is always true. On the live bar the alert fires only at the close, but the plotted mark can appear and vanish before it.
- **Reading used:** events computed on closed bars.
- **Status:** note.

- **Point:** Not ported: the label with the cluster digit sits at ST plus or minus ta.atr(7) with the call placed inside a conditional expression, so each branch's ATR state only advances on bars where its branch is taken. Not needed for any signal; the height is not an output. The digit itself is `3 - cluster` (cluster 0 -> 3, 1 -> 2, 2 -> 1) and is exposed through `cluster`. The table (last bar only), colours, fills, the invisible body-middle plot are display only.
- **Status:** not ported.

- **Information not available at the bar:** none found (no negative offsets, no loops over the visible chart, no security). The table and the barstate.islast part show only last-bar values. The platform's start of history matters: the script uses bars before the first bar of the chart only if the chart has them; the clustering window of 100 bars and the ATR make values change with the amount of loaded history only during the first ~110 bars and in the SuperTrend through the ratchet memory (a state that never forgets, so a different first loaded bar can shift the line for a long time).
- **Volume:** not used.
- **Base note (not this script):** pine_ta.atr and pine_ref.atr disagree when the series starts with na bars (ta.tr handle_na applied only on array bar 0 in the fast version, on the first valid bar in the reference version). Real bars are not affected.
