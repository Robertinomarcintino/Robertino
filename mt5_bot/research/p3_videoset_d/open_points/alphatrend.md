# Open points: alphatrend (Pine version 5)

- **Point:** volume dependence. The default branch decides the side of the line with the money flow index of hlc3, which needs volume. Our data has tick volume; the platform's feed has its own volume. A different volume can flip the >= 50 test on some bars and therefore the whole stepping line from that bar on (the line has memory). The script's own switch for charts without volume replaces the index by the RSI of the source (close by default); both branches are ported (`no_volume=False` default / `True`). Test: `fast == reference` is run for both branches.
- **Reading used:** default `no_volume=False` (the script's default). Source input is the close (the script's source input defaults to close; not a parameter here).
- **How the platform comparison settles it:** keys `flow_index`, `flow_up`, `alphatrend`; a difference in `flow_index` that is not a difference in the bars points to volume.
- **Status:** open (feed-dependent).

- **Point:** start of the line. The range is the SMA of the true range variable, which is `na` on bar 0, so the range and the line exist from bar `period` (index 14), not 13. On the first valid bar the previous line value is `na`, replaced by 0. In the "down" branch the rule "keep the previous value if the new level is above it" then picks 0.0, and the line stays at 0.0 until the first bar where the flow test is >= 50 (then the lower level replaces it). On a chart where the money-flow is below 50 on bar 14 the line is 0.0 for a stretch. Ported literally; exposed as is.
- **Reading used:** true-range variable with `na` on bar 0 (DOCUMENTED in the base for `ta.tr`), money flow window never includes bar 0 at that point, so the base's open point about the bar-0 reading of `ta.mfi` does not reach the line (tested: both readings of the base function agree from bar 14).
- **Status:** open until the first returned bars of the platform are compared (keys `alphatrend`, `range_sma` on the first 20 bars of the calculation window).

- **Point:** division by zero in the money flow index (no down-moving bar in the window, or no up-moving bar). The base function gives 100 when the lower sum is 0 and the upper is positive (inf in a formula), NaN when both are 0. If the platform makes the ratio `na` instead, the test (>= 50) is false there. ASSUMED as in the base, no switch (inside the base function).
- **Status:** open (rare; needs a bar window with 14 one-directional bars).

- **Point:** the colour state of the fill (`trend`). Green when the line is above its 2-bar-old copy, maroon when below, and when equal the colour is decided by whether the 1-bar-old line is above the 3-bar-old one (maroon otherwise, which includes `na`). The fill is not drawn while the line or its copy is `na`; `trend` is 0 there (a choice for a never-NaN side; the source colour is maroon there but invisible).
- **Reading used:** as stated. Output-only copy plots the same expression.

- **Point:** the label filter. The marks use "bars since" counters of the cross series and of the same series one bar back. The BUY label needs: a cross up now, an earlier cross up (the counter of the shifted series exists), an earlier cross down (counter exists), and (previous cross down) later than (previous cross up + 1). So a cross down exactly one bar after the previous cross up does not count (equal counters). Ported literally; there is NO switch for the other reading. The counters are `na` until the first event, and any comparison with `na` is false, so the first buy label needs one earlier buy and one earlier sell.
- **The "Confirmed" alerts** compare the shifted counter with the unshifted other counter (as written in the source): `alert_buy_conf` = previous bar had a cross up and its counter is greater than the CURRENT sell counter. Exposed literally; it fires one bar after the cross and its second condition is evaluated with the current bar's sell counter.
- **The "after bar close" alerts** are the same crossing tests on the one-bar-old close / low / high and line; exposed as such.
- **Show switch:** `show_signals` (default true) applies to `buy_label` / `sell_label` and their levels only; the alerts do not look at it (as in the source).

- **Information not available at the bar:** none found. No offset plots, no last-bar logic. Labels appear on the cross bar itself, positioned at the lag-2 line (the label price uses the 2-bar-old line). The live bar can repaint (line, mfi change within the bar); closed-bar values reported.
- **Not ported:** nothing (drawing details excluded).
- **Version note:** the version-5 `input(close)` for the source defaults to close; `nz`, `ta.*` calls are version-5 built-ins.
