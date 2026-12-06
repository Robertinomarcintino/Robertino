# Open points: supertrend (Pine v4)

- **Point:** direction-change alert on bar 0, where the previous trend is na. The source text does not say whether `na != x` is true or false.
- **Reading used in `ind_supertrend.py`:** ASSUMED false (a comparison with na is false). Switch `bar0_change=True` gives the IEEE reading (true on bar 0).
- **Other reading(s):** true on bar 0.
- **How the platform comparison settles it:** output key `change`, bar 0 of the compared window, only if the calculation starts there (otherwise irrelevant).
- **Status:** open.

- **Point:** second branch of the ATR input (plain SMA of the true range instead of the built-in ATR) is ported. v4 `tr` is na on bar 0, so the SMA branch has its first value one bar later (bar `periods`) than the built-in ATR branch (bar `periods-1`).
- **Reading used:** `pine_ta.tr` (handle_na false) then `pine_ta.sma`; the built-in branch (default) uses `pine_ta.atr`.
- **Other reading(s):** none known; relies on the base start-up rules (see `pine_ta.STARTUP`).
- **How the platform comparison settles it:** keys `up_band`, `dn_band` in the first `periods+1` bars of a window that starts at the script's first bar.
- **Status:** open (default is the built-in branch; the SMA branch is tested fast == reference only).

- **Point:** band behaviour while the ATR is na. The bands are na, the script's "previous band or itself" replacement returns na, comparisons are false, so no ratchet happens and the trend stays +1 (the script's own initial value) until the ATR exists.
- **Reading used:** literal port of that behaviour, no extra rule.
- **Other reading(s):** none.
- **How the platform comparison settles it:** `trend`, `up_band` over the first bars of a window that starts at the script's first bar.
- **Status:** open (follows from the source text; not yet seen on the platform).

- **Point:** the source input is a price source with default hl2. Provided as `src` (names hl2, close, open, high, low, hlc3, ohlc4, or an array).
- **Status:** settled by the source default.

- **Point:** display-only inputs change no number except two label outputs: `buy_label` / `sell_label` = buy / sell AND the show-signals input (default on). The circles ("begins") and the alerts do not depend on that input. The highlighter fill is colour only, not ported.
- **Status:** settled by the source.

- **Information not available at the bar:** none found (no offsets, no last-bar drawings, no security).
- **Volume:** not used.
- **Base remark (for the lead):** `pine_ta.tr(handle_na=True)` and `pine_ref.tr(handle_na=True)` disagree when the previous close is na on a bar other than bar 0 (fast gives na, reference gives high - low). Only matters for bar series that begin with na bars; real bars are not affected. Because of this the supertrend test has no leading-NaN-bars case.
