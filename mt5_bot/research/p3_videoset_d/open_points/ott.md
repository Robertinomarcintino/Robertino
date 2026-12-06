# Open points: ott (Pine v4)

All eight moving-average types of the input are ported (SMA, EMA, WMA, TMA, VAR, WWMA, ZLEMA, TSF); the default type is VAR. All eight are compared fast == reference in the tests.

- **Point:** the VAR type and the WWMA type start from the value 0 (the script's own initial value for their recursion, the previous value being replaced by 0 when na). The VAR type additionally keeps its result at exactly 0 until its nine-bar rolling sums exist (bars 0 to 7), because the oscillator it uses is na there and the script replaces na by 0. Hence the moving average, the stops, the OTT line and all signals are built on a series that begins at 0, and it takes a number of bars to converge to the price.
- **Reading used in `ind_ott.py`:** literal. The rolling sum is the base's `msum` (first value on bar 8, ASSUMED in the base: probe keys sum_c9 and similar).
- **Other reading(s):** if the platform's rolling sum first appears one bar later, VAR starts one bar later.
- **How the platform comparison settles it:** keys `mavg`, `ott` on the first 15 bars of a window that starts at the script's first bar. Convergence: because of the recursion from 0 a comparison window must start at the script's first bar or be long enough that the recursion forgot its start; with the default length 2 the memory is short (a few bars), with long lengths it is long.
- **Status:** open.

- **Point:** the 0/0 division in the VAR oscillator (all-flat window). The result is na or an infinity depending on how the platform treats 0/0; the script then replaces na by 0. 0/0 is na in every reading, so the result is 0. No ambiguity for the numerator-zero case, which is the only one that occurs (a zero denominator implies a zero numerator).
- **Status:** settled.

- **Point:** TSF is the regression line value at the current bar plus the difference between the current and the one-bar-earlier regression value (built-in linreg with offsets 0 and 1). The base's linreg is DOCUMENTED (offset moves the evaluation point back along the same line). With length 1 the regression is undefined and the base returns na.
- **Reading used:** `pine_ta.linreg`.
- **Status:** settled by the base's documentation; confirm by comparison with mav = TSF.

- **Point:** ZLEMA lag. For an even length the lag is length / 2, for an odd length (length - 1) / 2 (float division in v4, the result is always a whole number). The source value `lag` bars back is na for the first `lag` bars, so the EMA of the lag-corrected data is na there and seeds on its first value.
- **Reading used:** literal; the EMA seed rule is the base's (first valid value of the input).
- **Status:** open (base seed rule is ASSUMED/DOCUMENTED per pine_ta.ema).

- **Point:** TMA uses ceil(length / 2) and floor(length / 2) + 1 as the two SMA lengths (float division). Ported literally.
- **Status:** settled.

- **Point:** the plotted OTT line and all signals use the OTT value of TWO bars earlier (and three bars earlier for the colour). The plotted line is `nz(OTT[2])`, so before bar 2 (or while OTT is na) the line plots 0.
- **Reading used:** keys `ott_line` (na replaced by 0), `ott2` / `ott3` (na kept, used by the signals), `ott` (current bar, used for the labels' height and the fill).
- **Status:** settled by the source.

- **Point:** cross semantics. The "cross either way" alerts use the base's `cross` = crossover or crossunder (crossover = now above and previously not above). In v4 the built-in `cross` is documented as the same thing. A tie on the previous bar counts as "not above".
- **Reading used:** base `crossover` / `crossunder` / `cross`.
- **Status:** open (ASSUMED in the base for NaN handling, DOCUMENTED definition).

- **Point:** display inputs (show support line, show signal marks per group, colour highlight, highlighter) change no number; the label marks of the three groups are exposed as the signal events themselves (`line_buy`, `line_sell`, `price_buy`, `price_sell`, `ott_up`, `ott_down`), without the show-signals gating. By default the script shows only the support-line marks (`line_buy` / `line_sell`); the price marks and the colour-change marks are off by default.
- **Status:** settled by the source.

- **Point:** the source selector input defaults to close; provided as `src` (names or an array).
- **Status:** settled.

- **Information not available at the bar:** none found (the lag is by 2 and 3 bars back, not forward; no offsets, no last-bar drawings, no security).
- **Volume:** not used.
- **Not ported:** nothing.
