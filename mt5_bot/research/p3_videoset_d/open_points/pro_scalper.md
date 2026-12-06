# Open points: 10. pro_scalper (Pine v6)

Format as in OPEN_POINTS.md. Ports: `ind_pro_scalper.py` (fast), `ref_pro_scalper.py` (second port). Verified: the two ports agree (default settings and the other reachable modes on the three real pairs). Equality with the platform: NOT verified.

- **Point:** higher-timeframe trend filter (`use_htf`). With the default settings the filter is off and the script never reaches the request for another bar size.
  - **Reading used:** default path ported; `use_htf=True` raises NotImplementedError (both ports). `htf_trend` is constant 0 and `htf_trend` never enters a condition.
  - **Other reading(s):** when switched on the script asks for the Hull average of the close at the input bar size (default 15 minutes, which must be larger than the chart's), taking the value one higher-timeframe bar back, gaps off, lookahead ON. Applies only to strong signals. Not ported; would need the lead's merge rule for security.
  - **How the platform comparison settles it:** not needed for the default; compare with use_htf off.
  - **Status:** open (not reachable by default).
- **Point:** "confirmed bar" wrapper. Every price, volume and indicator value passes a helper that returns the value on a confirmed bar and the previous value on an unconfirmed one. All state updates (activation flags, latching) are also gated on a confirmed bar.
  - **Reading used:** history = every bar confirmed, so the helper is the identity and the state updates run on every bar. Matches what the chart shows for closed bars.
  - **Other reading(s):** on the live (open) bar the original shows the previous bar's values and does not change state; our port has no live bar. Nothing is look-ahead.
  - **How the platform comparison settles it:** compare closed bars only (not the last, open one).
  - **Status:** open (by design).
- **Point:** symbol minimum tick enters the ATR ratio (divisor is the larger of the absolute close and the minimum tick).
  - **Reading used (ASSUMED):** keyword `mintick`, default 0.0, so the divisor is |close|. Only differs if |close| < mintick, which does not happen on the instruments used.
  - **Other reading(s):** pass the platform's real minimum tick.
  - **Status:** open, practically irrelevant.
- **Point:** math.max / math.min with a missing value (used for the trend clip, Fisher clip, regression range). pine_ta/pine_ref return na if either argument is na (base ASSUMED rule). It decides the value of the trend component before ADX exists (na, so the component is "unavailable") and of the AI range. If the platform returned the other argument instead, early bars (first 27 bars) would differ.
  - **How the platform comparison settles it:** `norm_trend`, `momentum`, `osc` on bars 13..27.
  - **Status:** open (depends on the base probe keys m_max_na / m_min_na).
- **Point:** hull length rounding. The script's own helper rounds length/2 to the nearest integer (21 gives 11, ties up) and rounds the square root. Implemented with floor(x+0.5) on positives, NOT with pine_ta.hma (which floors by default). Documented-by-source, so no switch.
- **Point:** start-up values that follow from the source's own guards (not assumptions): the oscillator is 0 from bar 0 (only the volume part exists, with value 0 because the OBV window is incomplete); ADX and the momentum exist from bar 27; the dynamic thresholds from bar 49; the hysteresis gap uses 0 for the std dev until bar 50; trend_hma is 0 until the Hull average exists (bar 24). Strong flags cannot turn on before bar 49 (threshold missing). Depends on the platform's first bar (calc start); the compare window must start at the same bar or use enough history.
- **Point:** regression / linear-regression based AI bias (use_ai off by default) computes a difference of two regression values; the two ports' linreg differ by about 1e-12 absolute. Only the AI keys, only with use_ai on. Tests use 1e-8 there.
- **Point:** start-up of ta.ema / ta.rma / ta.rsi / ta.stdev etc. follow the base file (seed rules ASSUMED/DOCUMENTED as stated in pine_ta). The DI smoothing of plus/minus movement starts one bar later than the smoothed true range (change is na on bar 0), so DI and ADX start at bar 14 / bar 27.
- **Point:** no exit marks exist in the source. The marks are: four immediate shapes (plotted only when latching is off), four latched-state shapes (plotted on EVERY bar while the latched state holds, so they are lasting marks, kind event but state-like). Own derived onset events (`*_start`) mark the first bar of each active signal; they are not source marks. Transition early buy -> neutral is the only way back to neutral; strong states only move to the opposite or an early state.
- **Volume dependence:** the OBV component (weight 0.2, normalised over 50 bars) enters the oscillator, hence thresholds' std dev, hysteresis and every signal. Our tick volume differs from the platform's feed volume: expect divergence of `vol_norm`, `osc` and signals unless the volumes match. Test with a copy where volume weight is 0 (`w_volume=0`) to separate.
- **Information not available at the bar:** none found (no negative offsets, no last-bar redraw affecting values; the dashboard table is drawn on the last bar only and shows existing values). The `fill` background colour follows the active signal, no extra values.
- **Platform limit note:** the script's own plots are 13; the output-only copy adds 7 + 43 plots = 63.
