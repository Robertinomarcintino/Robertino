# Open points: hull_suite (Pine v4)

All three variants of the "Hull Variation" input (Hma, Thma, Ehma) are ported and compared fast == reference; default is Hma.

- **Point:** fractional lengths. The source divides the length by 2 (and in the triple variant by 2 and 3 after halving) with ordinary float division, so for the default 55 the half length is 27.5 (Hma / Ehma) and the triple variant is called with 27.5 and uses 9.1666, 13.75, 27.5. How the platform turns such a float length into the whole length of the moving-average built-ins is not settled by the source text.
- **Reading used in `ind_hull_suite.py`:** ASSUMED cut (floor): 27.5 -> 27, 9.17 -> 9, 13.75 -> 13, 27.5 -> 27. Switch `frac_len="round"` gives half-up rounding (28, 9, 14, 28). Same switch name as the base's `pine_ta.hma(half=...)`; the base probe keys hma_c21 and hma_c55 (odd lengths) decide it for the Hma half length. The outer Hull length is round(sqrt(length)) (a whole number, math.round); for the triple variant the outer length is the float 27.5 handled by the same switch.
- **Other reading(s):** `frac_len="round"`; also possible: the platform could refuse or use the float in a different way for the EMA variant (alpha computed from the fractional length, e.g. 2 / (27.5 + 1)). Not implemented: the EMA variant uses the whole length of the same switch.
- **How the platform comparison settles it:** key `mhull` with mode Hma at default length 55 (differs between 27 and 28 immediately); then Thma and Ehma at 55 separately (three runs of the output-only copy, or one run per mode input).
- **Status:** open.

- **Point:** the input "show the Hull average from X bar size" (default OFF) goes through a request for another bar size: symbol = the chart's own ticker, bar size = the input (default "240"), expression = the Hull value `_hull` computed on the chart bar size (NOT recomputed on the requested bar size: the value is computed here and requested from there), no explicit lookahead or gaps argument (v4 default: lookahead off, gaps off). When the chart bar size is already the requested size the value is the same series; for another size the script plots a step-like series of the Hull value as seen on that bar size.
- **Reading used:** `use_htf=True` raises `NotImplementedError`; the default path is the chart's own bar size.
- **Other reading(s):** none implemented.
- **How the platform comparison settles it:** not at all by default settings; would need `security` in the base and the lead's decision.
- **Status:** open, not ported.

- **Point:** the two plotted lines are the current value and the value two bars earlier; the colour compares them (green if the current is higher, red otherwise including na); the up / down alerts are `crossover(first, second)` and `crossover(second, first)` (the base's crossover: now above and previously at or below).
- **Reading used:** literal; keys `mhull`, `shull`, `hull_color`, `up`, `down`.
- **Status:** settled by the source.

- **Point:** start-up. The Hull average is na for the first `length - 1 + outer_length - 1` bars (nested weighted averages; the base's wma starts on bar n - 1); the EMA variant is defined from its first bar (EMA seeds with the first value) but the outer EMA of the difference also starts at bar 0. Values from the first bars of the EMA variant are therefore history-length dependent in the usual EMA way.
- **Reading used:** base start-up rules.
- **How the platform comparison settles it:** `mhull` at the start of a window beginning at the script's first bar, mode Ehma.
- **Status:** open.

- **Point:** the colour-the-candles and band-fill options are colour only. The length multiplier is applied with a cut to a whole number (`int(length * length_mult)`, towards zero), as the source writes it.
- **Status:** settled.

- **Information not available at the bar:** none found on the default path (no offsets, no last-bar drawings). With the higher-bar-size input on, a request with lookahead off shows on the live bar a value that can change until the higher bar closes.
- **Volume:** not used.
- **Not ported:** the higher-bar-size input (see above).
