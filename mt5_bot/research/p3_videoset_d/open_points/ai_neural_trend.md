# Open points: ai_neural_trend (Pine v5)

- **Point:** persistent state and history dependence. The script keeps two persistent variables: the trailing line (initial value 0) and the state (initial +1). The ratchet means the line's value depends on the whole path since the last flip, and before the first flip on the start of the calculation. At a flip the line is reset to a fresh band built from the Hull average and the ATR, so after the first flip the line no longer depends on earlier history (only the ATR's recursive average keeps a very long, fading memory: weight (13/14)^k after k bars with the default length). The state itself depends on the start only until the first flip.
- **Reading used in `ind_ai_neural_trend.py`:** the calculation starts at bar 0 of the given bars (initial line 0, state +1; "previous line" na replaced by 0). While the Hull average and the ATR are na, the line is na (max / min with na is na, base rule ASSUMED) and the state cannot flip.
- **Other reading(s):** if the platform starts its calculation earlier than the compared window (it usually loads more history), the first stretch of the window up to the first flip can differ (state and line), and the ATR memory differs below 1e-12 only after roughly 400 bars.
- **How the platform comparison settles it:** run `compare_tv` with a deep history (`--history`) and without; compare `ai_line` and `trend_dir` before and after the first flip of the window. The test file shows that on three real series a start 400 bars later gives the same line within 1e-12 for the last 500 bars.
- **Status:** open.

- **Point:** the Hull average's half length for an odd `ai_speed` (not the default 14, which is even: half 7, outer length round(sqrt(14)) = 4). Base switch.
- **Reading used:** `hma_half="floor"` (ASSUMED in the base; probe keys hma_c21, hma_c55). Other reading: 'round'.
- **Status:** open for odd values only; the default is not affected.

- **Point:** the dashboard is drawn only on the last bar (`barstate.islast`); it shows the state, the choppiness class and an "AI suggestion". The underlying values (`volatility_ratio`, `is_choppy`, the suggestion) are evaluated on every bar in the script, so they are exposed per bar (`volatility_ratio`, `is_choppy`, `ai_suggestion`). On the chart only the last bar's values are visible; on the live bar they can change until it closes.
- **Reading used:** per-bar series, no dependence on the last bar. The dashboard input (show / hide) changes no number.
- **Status:** settled by the source.

- **Point:** the choppiness ratio is ATR(14) (fixed 14, independent of the volatility-length input) over the 50-bar SMA of the true range (the true range is na on bar 0, so the SMA first exists on bar 50 and the ratio is na before it; `is_choppy` is then 0 because a comparison with na is false; the division by a zero average gives na in the port, ASSUMED base rule `div`).
- **Status:** open (start-up bars only).

- **Point:** the sell / buy marks use the previous bar's state; on bar 0 it is na, so no mark on bar 0.
- **Status:** settled.

- **Point:** colour inputs, theme inputs and table formatting change no number.
- **Status:** settled.

- **Information not available at the bar:** none found (no plot offsets, the only last-bar construct is the dashboard table, which uses the series values of that bar). Despite the name there is no model fitted on history.
- **Volume:** not used.
- **Not ported:** the table drawing itself.
