# Open points: sr_logreg (pivot support / resistance scored by a logistic model, Pine 6)

Form as in OPEN_POINTS.md. Own words. Port: `ind_sr_logreg.py` (fast), `ref_sr_logreg.py` (independent objects-per-pivot loop). Defaults: pivot_len 14, target_respects 3, prob_threshold 0.7, retest_cooldown 3 (constant in the script), lr 0.008 (constant), pivot_ties "all".

- **Point:** pivot ties. The script uses the built-in pivot functions; the rule for an equal neighbour is not in the source.
- **Reading used in `ind_sr_logreg.py`:** ASSUMED `pivot_ties="all"` (an equal value does not cancel a pivot), as in `pine_ta`. Switch: `pivot_ties` (left_strict / right_strict / both_strict).
- **Other reading(s):** a strict rule on one or both sides (flat tops are not pivots, or give one pivot only).
- **How the platform comparison settles it:** `pivot_high` / `pivot_low` on a symbol with flat highs / lows (any bar where equal highs occur in the window).
- **Status:** open (settled by the base probe `ph_tie` if the lead runs it).

- **Point:** the training uses ALL pivots since the first bar loaded, in creation order, one pass, weights restart at (1, 1, 1) for every new pivot, the bias weight never changes. The scores (and which pivot becomes a regression level) therefore depend on how much history the chart holds; with a different first bar every score may change.
- **Reading used:** bar 0 of the bars given = first bar of the script; no truncation. No limit on the number of pivots or levels in the logic (the drawing keeps at most 500 lines, drawing only).
- **Other reading(s):** none; this is a property of the original. The platform comparison is only valid if both start at the same bar (platform window = bars handed to the port, or use `--history` with the same first bar).
- **Status:** open (documented property).

- **Point:** a new pivot is put into the list before it is scored, so it takes part in its own training (as the last sample, label -1 because it has not been respected yet). Reproduced exactly. Same for the update of retest / break on the bar of creation: the new pivot is tested against the confirming bar's low / high / close at once (its level is `pivot_len` bars old).
- **Reading used:** as in the source. **Status:** none open; note for the platform comparison.

- **Point:** a retest raises the respected counter of ANY open pivot (also non-regression ones and also inside the cooldown), only the mark is limited to regression pivots outside the cooldown. The counter feeds the training labels of later scores. Reproduced.
- **Reading used:** as in the source. Retest cooldown test is `bar_index > last retest bar + 3`, with the last retest bar starting at 0; bar_index = position in the bars given.
- **Status:** none open. If the platform's bar_index differs from the position in the given bars the cooldown could differ only for pivots with index < 4, which cannot exist (first pivot confirms at bar 28).

- **Point:** an equal close at a touched level (support: low below level and close equal to it) counts as a break (the "close above" test is strict); the break mark exists only for regression pivots, but every pivot (also non-regression) ends. Reproduced.
- **Status:** none open.

- **Point:** conditions with `na` (bars with na prices) are false in Pine; the port uses NaN comparisons that are false. RSI `na` is replaced by 0 (as in the script) so the RSI feature of an early pivot is "below 50". The ATR feature compares with the ATR of the confirming bar; if the ATR is na the comparison is false (feature -1).
- **Reading used:** as in the source, relying on `pine_ta.rsi` (first value bar n) and `pine_ta.atr` (first value bar n-1).
- **Status:** open only through the base start-up rules (probe `rsi`, `atr`).

- **Point:** `math.log(0)` if the model output saturates to exactly 0 or 1 (not reachable with the weight range seen, scores stay between about 0.26 and 0.95 on the real pairs). Port uses -inf for log(0), NaN for a negative argument (as `pine_ref`).
- **Status:** open, theoretical.

- **Point (look-ahead / history, original side):** (1) pivots are known only `pivot_len` bars after the pivot bar; the script draws the line starting at the pivot bar, so the chart looks as if the level was known earlier. In the port the events and levels appear at the confirming bar. (2) The lines are drawn only on the last bar, from the final state; a line that was open earlier and later ended is drawn with its end. The port gives the state after each bar. (3) The chart hides an open line whose distance to the LAST close is more than 7 ATR; that rule uses the last bar and is not applied to the per-bar outputs (`sup_near` etc. can be farther than 7 ATR from the close of that bar). (4) The prediction labels are placed at the last bar (cosmetic). (5) Retest / break flags are evaluated on `barstate.isconfirmed`, i.e. on the closed bar; on a live bar they are false until the close.
- **Status:** documented, no look-ahead inside the port.

- **Point:** volume: none used. Volume dependence: none.

- **Point:** direction role. The script has no lasting trend / side state; no `side` output.

- **Point:** outputs `sup_near`, `sup_far`, `res_near`, `res_far`, `sup_open_n`, `res_open_n` are SUMMARIES made by the port from the script's list of regression pivots (the script keeps an unbounded list, there are no fixed slots; "near" = nearest to price: highest open support, lowest open resistance; the open support is always at or below the close, the open resistance at or above it). `res_score_all`, `sup_score_all` are the model output of every pivot (the script keeps the score only if >= threshold).
- **Output-only copy:** these 8 keys cannot be plotted from a global variable (they need a loop over the list or a local variable of the pivot block); in the copy they are `float(na)` (empty). `res_new`, `sup_new`, `res_prob`, `sup_prob` are built from the list's last items (the pivot list is a global array): correct when at most the pivot-high then pivot-low are added on the same bar (the order in the script); NOT yet tried on the platform. The other 10 keys are the script's own globals. Compare with `compare_tv` and ignore the 8 empty keys; the retest / break events depend on the levels, so they test them indirectly.
- **Status:** open (needs the lead's decision whether to edit the source part, which the brief forbids, to expose the levels).
