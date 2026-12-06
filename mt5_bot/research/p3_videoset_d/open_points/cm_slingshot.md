# Open points: cm_slingshot (Pine version 1, no version line)

- **Point:** version-1 language. The script has no version line, so the platform runs it as version 1. Where version 1 could differ from later versions for this text: (a) comparisons that involve `na` (the previous close on bar 0, an `na` EMA): version 1 is assumed to give false, as later versions do; (b) `ema` seeding (first value = first source value, as in `pine_ta.ema`); (c) `tr` in the letter positions is the version-1 variable `tr` (true range, `na` on bar 0); (d) a variable called `def` is used as an input name (legal in version 1).
- **Reading used in `ind_cm_slingshot.py`:** later-version behaviour for all four (ASSUMED; no switch, the effect is limited to bar 0 where fast == slow anyway, and an entry needs close[1]).
- **Other reading(s):** version 1 might treat an `na` operand differently in a comparison; this can only matter on bar 0 and bars right after an `na` close.
- **How the platform comparison settles it:** keys `entry_up`, `entry_dn`, `pullback_up`, `pullback_dn`, `trend` on the first 3 bars of the returned window.
- **Status:** open.

- **Point:** display switches (six inputs: aggressive entry, conservative entry, trend arrows, "only choose one", entry arrows, B/S letters). They only hide or show marks; none changes a number. The input named "only choose one" is not read anywhere in the source.
- **Reading used:** every output is the raw condition, never gated by a switch. Published defaults: aggressive on, conservative on, trend arrows on, only-one off, arrows on, letters OFF. So on the chart with defaults the letters B / S are not drawn, while `letter_b_level` / `letter_s_level` here exist on every entry bar.
- **Other reading(s):** a gated output (not offered, would be all-empty for letters).
- **How the platform comparison settles it:** nothing to settle; the output-only copy plots the raw conditions.
- **Status:** settled by design.

- **Point:** start of the trend state. On bar 0 both EMAs equal the first close, so `trend` = +1 (fast >= slow) on bar 0 and the "up triangle" is drawn there, while the line colour state `ma_state` is 0 (equal, yellow).
- **Reading used:** literal (`trend`: +1 when fast >= slow, -1 when fast < slow, 0 when either is `na`).
- **Status:** open (depends on the EMA seeding probe `ema21`).

- **Point:** the two EMA lengths 62 and 38 are literal constants in the source, not inputs; the parameters `slow_len`, `fast_len` only exist to make the port testable.

- **Information not available at the bar:** none found. Everything uses the close of the bar and one bar back. Note the script is evaluated at every tick on the live bar (marks on the unfinished bar can appear and vanish); the port, like any closed-bar value, reports the closed-bar state.
- **Volume:** no dependence.
- **Output-only copy:** appended plots use `bar_index`, `time`, named argument `title =`. These are accepted from version 2 on as far as the author knows; whether a version-1 script accepts the appended lines (and `bar_index`) must be seen when the copy is loaded. If it is refused, the copy needs a version line, which changes how the source part is read: lead's decision.
