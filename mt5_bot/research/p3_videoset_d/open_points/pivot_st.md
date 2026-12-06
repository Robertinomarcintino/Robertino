# Open points: pivot_st (Pine v4)

- **Point:** confirmation delay of the pivots. A pivot high / low with `pivot_period` bars on each side is known only `pivot_period` bars after the pivot bar. The built-in returns the pivot price on the confirming bar.
- **Reading used in `ind_pivot_st.py`:** every pivot-derived output (`ph`, `pl`, `ph_mark`, `pl_mark`, `center`, `support`, `resistance`, the bands and the trend) is placed on the confirming bar, never on the pivot bar. No look-ahead.
- **Other reading(s):** the original draws the "H" / "L" marks and the support / resistance circles with a plot offset of minus `pivot_period`, i.e. the chart SHOWS them on the pivot bar, `pivot_period` bars before they were known (display only; the plotted values in the data window of the confirming bar are the same numbers). Not reproduced.
- **How the platform comparison settles it:** keys `ph`, `pl`, `support`, `resistance` of the output-only copy (plotted without offset) must match bar for bar.
- **Status:** open (settled by comparison).

- **Point:** equal values next to a pivot (ties). The source text does not define them.
- **Reading used:** base default `pivot_ties="all"` (an equal neighbour does not cancel a pivot); other values of the keyword are the base's strict variants. ASSUMED in the base (probe keys ph_tie, pl_tie).
- **How the platform comparison settles it:** `ph` / `pl` on a symbol with flat tops (low-resolution data).
- **Status:** open.

- **Point:** the centre line. First confirmed pivot becomes the centre; afterwards centre = (2 * centre + new pivot) / 3. When a pivot high and a pivot low are confirmed on the same bar only the high enters the centre (the source's choice), while the support and resistance series take each of their own.
- **Reading used:** literal port. The "is this value true" test on a price is taken as non-na and non-zero.
- **Status:** settled by the source.

- **Point:** start-up. The bands are na until both a pivot exists and the ATR exists (ATR from bar `atr_period - 1`); comparisons with na are false, so the trend stays at its initial +1 and the trailing line is na. `Trailingsl` (`trail`) is na until then.
- **Reading used:** literal port.
- **How the platform comparison settles it:** `trend`, `trail`, `center` in the first bars of a window starting at the script's first bar (needs the platform's calculation to start there or a long warm-up; the centre line is a long-memory recursion with weight 2/3, so after about 30 pivots a different start no longer matters at 1e-12? No: the weight decays by 2/3 per pivot, 1e-12 needs about 70 pivots).
- **Status:** open.

- **Point:** `change` alert is the "change of the trend" as a number used as a condition: false on bar 0 (na), true when the trend value differs from the previous bar's. No ambiguity.
- **Status:** settled.

- **Point:** the ATR factor input has a default of the integer 3 (v4 input type from the default); any number is accepted.
- **Status:** settled by the source.

- **Information not available at the bar:** (1) plot offsets of minus `pivot_period` on the pivot marks and the support / resistance circles (display shows the pivot on the pivot bar, known only later). (2) The pivot built-in itself looks `pivot_period` bars ahead of the pivot bar; handled as the confirmation delay above. Nothing else (no last-bar drawings, no security).
- **Volume:** not used.
- **Base remark:** leading-NaN-bars case not tested (see supertrend.md, the true-range remark).
- **Output-only copy:** `ph_mark`, `pl_mark` are the pivot-confirmed flags (independent of the show-pivot input); the plain values `ph`, `pl` are exposed as numbers.
