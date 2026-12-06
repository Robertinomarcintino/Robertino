# Open points: zlma_levels (Pine version 5)

- **Point:** the box object. The script keeps one box in a persistent variable. At a signal it creates a new box (up signal: top = zlma, bottom = zlma - ATR(200); down signal: top = zlma + ATR, bottom = zlma). The box is never reset: the "reset" branch of the second switch cannot run (its first condition, "not up or not down", is always true because the two signals are exclusive), so the box stays the reference until the next signal and its right edge is pushed four bars past the current bar on every bar (drawing only). The numbers are exposed as held series `box_top`, `box_bottom`, `box_side` (NaN / 0 before the first signal).
- **Reading used:** as stated. Before the first signal the box variable is `na`; the script calls a setter and two getters on it every bar and works on the platform, so the port assumes setter = no-op and getter = `na` (ASSUMED, nothing in the source text settles it).
- **Status:** open (only visible on the first signal of a calculation window).

- **Point:** signals before the ATR exists. ATR(200) needs 200 bars. A signal on an earlier bar creates a box whose second edge is `na` (up box: bottom, down box: top). The port keeps the numbers as `na` (a box with an `na` price is assumed to be created and to return `na` from its getter; the platform could instead refuse or not create it, in which case the box would stay the previous one).
- **Reading used:** box created, edge `na`. No switch.
- **How the platform comparison settles it:** keys `box_top`, `box_bottom` on a window that starts less than 200 bars before a signal; on any long history this does not occur.
- **Status:** open.

- **Point:** retest arrows. Down arrow: high crosses under the box bottom (the previous bar's value of the bottom is used for the cross test), no signal on this or the previous bar, EMA above the zero-lag MA. Up arrow: mirror with the top and low. The label is CREATED on bar i but positioned at bar i-1 (x = bar_index - 1, y = high[1] or low[1]); the event is kept on bar i (the bar where it is known), levels exposed as `retest_dn_level` / `retest_up_level`. This is not look-ahead (the label only uses bars up to i).
- **Point (evaluation order):** the two label tests sit in one switch; the second test is not evaluated on a bar where the first is true. A cross function evaluated on only some bars could see a different "previous value" of its second argument on the bar after a skipped bar. The only case where this could matter is an up arrow on the bar right after a down arrow, which would need the EMA to switch side in one bar without a signal (the signal blocks the arrow), so the port evaluates both on every bar (ASSUMED harmless). No switch.
- **Point (output-only copy):** the retest conditions exist only in a local scope, so they are not readable as a global variable. The appended plots RECOMPUTE them from global values (the two signal variables, the box getters, high, low, the EMA and the zero-lag MA; names in the private mapping file); this is a re-statement of the script's condition, not the script's own variable, so a mismatch on these 4 keys is first a question of the copy. `box_side` is also recomputed (from bars-since of the two signals).
- **Switch `show_levels`** (the script's "Trend Levels" input, default true): false gives no box, no arrows (as in the source); signals, lines and colours stay.

- **Point:** colours. `zlma_dir`: line colour by comparison with the value 3 bars back (+1 / -1; 0 equal or `na`). `ema_state`: EMA colour and the fill: +1 when EMA < zlma, otherwise -1 (so also when equal or `na`; the script has no third state).
- **Point:** the first bar of the ATR, EMA seeds and cross tests follow the base (`ta.atr` first value on bar 199; EMA seeded with the first close).

- **Information not available at the bar:** none found. Drawings use the current bar and the previous one only; the box is extended into the future by drawing, no value from the future is used.
- **Volume:** no dependence.
- **Not ported:** label text, box text (the box text holds the close at the signal bar, trivially derived), colours.
