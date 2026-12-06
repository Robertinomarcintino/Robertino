# Open points: nw_rqk (Pine version 5)

- **Point:** library use. The script imports no library. The only non-numeric calls are the array constructor with one element and its size, which gives 1; everything else is arithmetic and `ta.crossover` / `ta.crossunder`. Nothing unknown is called.
- **Reading used:** size = 1 (so the loop runs over 0 .. 1 + start_bar = 26, i.e. 27 terms). Hard-coded as 1 (not a switch), because the array always holds exactly one element.

- **Point:** direction of the loop and start bar. The loop reads the source at offsets 0 .. 26, which are the current bar and older bars only; no future bar. A term before the first bar is `na`, `na` poisons the sum, so the estimate is `na` on the first 26 bars and defined from bar 26 (0-based). The start bar depends on the input "Start Regression at Bar" (25) plus 1, NOT on the length of the loaded history; a value does not change when more history is loaded in front (tested: cutting 900 bars off the front leaves the values from bar 26 of the cut series equal). So the script does not repaint with history length.
- **Reading used:** as stated (na propagation through the running sum). Alternative (a script that ignores na terms) is not what the text does.
- **How the platform comparison settles it:** key `yhat1` on the first 30 bars of the calculation window (first finite value on bar 26 of the window).
- **Status:** open (na propagation on the platform).

- **Point:** weights and summation order. Weight of the term at distance i is (1 + i^2 / (2 * r * h^2)) to the power -r, with the bandwidth h = 8 and r = 8 (inputs); the second estimate uses h - lag = 6. The sum is accumulated term by term from i = 0 in the script and in both ports (the fast port accumulates whole arrays in the same order); the platform may differ in the last bits (1e-12 relative equality is the test used).
- **Point:** the weighting of the second estimate uses a reduced bandwidth only; the ratio r is unchanged.

- **Point:** names versus meaning of the alerts. The script's first alert variable (named as if bullish) is true on the BEARISH change (bearish cross in smooth mode, bearish slope change otherwise) and carries the alert title "Bearish Color Change"; its second alert variable (named as if bearish) is true on the bullish change ("Bullish Color Change"). The hidden "Alert Stream" plot is -1 where the second variable holds (the bullish change) and +1 where the first holds (the bearish change), i.e. the sign is the reverse of the colour direction. Exposed literally: `alert_turn_bearish` (= the first variable), `alert_turn_bullish` (= the second variable), `alert_stream` (as plotted). A consumer must not read the stream's sign as the new direction.
- **Reading used:** literal.

- **Point:** colour state. Default colouring: bullish colour while yhat1 is above its value one bar back, bearish colour otherwise (including equal and `na`). Smooth mode (input, default false): bullish colour while yhat2 > yhat1. `trend` follows `smooth_colors`; `rate_state` and `cross_state` are always available. They are 0 while the estimate is `na` (the line is not drawn then; the source colour would be the bearish one).
- **Events** (`bullish_change`, `bearish_change`) need yhat1 at three consecutive bars, so the first one can appear on bar 28; they sit on the bar where the colour turns (the confirming bar).

- **Information not available at the bar:** none found. The script is described as non-repainting and is: only closed-bar history is read. On the live bar the estimate uses the current (unfinished) close and moves; closed-bar values reported.
- **Volume:** no dependence.
- **Input source:** the source input defaults to the close; parameter `source` ("c", "o", "h", "l") only maps the key of the bars (hl2 etc. not offered).
- **Not ported:** nothing.
