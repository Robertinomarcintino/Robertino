# Open points: chandelier (Pine v6)

- **Point:** direction-change alert on bar 0, where the previous direction is na. The source text does not say whether `na != x` is true or false.
- **Reading used in `ind_chandelier.py`:** ASSUMED false (comparison with na is false). Switch `bar0_change=True` gives the other reading.
- **Other reading(s):** true on bar 0.
- **How the platform comparison settles it:** key `change`, bar 0 of a window that starts at the script's first bar.
- **Status:** open.

- **Point:** the alert conditions are combined with a "bar is confirmed" flag when the confirmation input is on (default). On closed historical bars the flag is true; on the live unfinished bar it is false.
- **Reading used:** all bars given are closed, so the flag is true everywhere; the input is accepted as `await_bar_confirmation` and has no effect on the output.
- **Other reading(s):** on the live bar the three alert keys (`buy`, `sell`, `change`) would be false until the bar closes; the drawn circles and lines (our `buy` / `sell` as plot marks) do not depend on the flag. The keys `buy` and `sell` serve both roles here; they equal the circle marks.
- **How the platform comparison settles it:** not at all on historical bars; matters only live.
- **Status:** settled for closed bars.

- **Point:** one-argument highest / lowest. With the "use close" input switched off the script calls highest / lowest without a source; this is taken as high / low (documented v5/v6 behaviour, via `pine_ta.highest(h, n)`).
- **Reading used:** high and low. Default (use close = true) does not use this path.
- **Status:** settled by the manual; not exercised by default.

- **Point:** start-up. ATR (and highest / lowest) are na until bar `length-1`. Both stops are na then; the direction stays +1 (its own initial value) because every comparison with na is false. The first valid bar takes "previous stop" = the stop itself (replacement of na by the current value).
- **Reading used:** literal port.
- **How the platform comparison settles it:** keys `dir`, `long_stop`, `short_stop` in the first `length+1` bars of a window that starts at the script's first bar.
- **Status:** open.

- **Point:** the direction rule uses the PREVIOUS bar's stops (not the current ones), as the source writes it. Ported exactly; note the ratcheted values of the previous bar are the ones used.
- **Status:** settled by the source.

- **Information not available at the bar:** none found (no offsets, no last-bar drawings, no security).
- **Volume:** not used.
- **Base remark:** `pine_ta.tr(handle_na=True)` and `pine_ref.tr(handle_na=True)` differ when the previous close is na on a bar other than bar 0 (see supertrend.md); the test therefore has no leading-NaN-bars case.
