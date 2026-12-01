# indicator_registry.md — added-indicator registry and script-weakness hypotheses

**Status: DRAFT, pre-registration companion to `PREREG.md` (sections 6-8, 11). No backtest has been run
and none was used to write this file.** Line references are to `reference/cz_v3_4.pine` (REF), written
`L###`. "BASE" is REF plus the zero-volume change of PREREG section 6. Nothing here claims an edge;
each item is a hypothesis that is expected to fail more often than not.

Conventions used below
- **Test T** (the falsification test used unless stated otherwise): candidate vs BASE on the same pooled
  universe and the same timeframe pairs, same split, same costs. The hypothesis is **rejected** unless on
  *validation* all of: net R > BASE net R, PF > BASE PF, max DD (R) <= BASE max DD, validation trades >= 100
  (PREREG s.11), and the candidate is not worse than BASE on net R in more than half of the asset-class
  sub-universes. Candidate parameters are chosen on train only. Passing T is necessary, not sufficient:
  promotion still needs every s.11 gate (vault, test, DSR, BH, plateau, red team).
- **Non-vacuity**: a change that alters fewer than 5% or more than 70% of BASE entry signals (train, counted
  as a structural diagnostic) is recorded "untestable as specified" rather than "rejected".
- **Family**: the mechanism, not the parameterisation. A rejected family is closed for the rest of the
  project; a different threshold, length or role of the same mechanism is not a new hypothesis.
  Families: F-GRADE, F-EXH, F-SR, F-REGIME, F-VOLUME, F-STOP, F-TRAIL, F-PYR, F-SIZE, F-VOL (volatility
  state), F-TIME, F-MOM (trend strength/maturity), F-COST (volume-weighted location).
- Every variant evaluated counts in N (PREREG s.7), including those in this file.

---------------------------------------------------------------------------------------------------

## A. Critical read of REF (13 items)

1. **EMA condition is mandatory in every grade, so the "core score" is not a 3-layer vote.** L357/L366 require
   `bullEMACond`; L353 then adds it again. Scores 1/2/3 therefore mean EMA alone / EMA+one of {SR, %R} /
   EMA+SR+%R. "C" is EMA-pullback + rejection bar + `adxVal >= 20` (L362) and nothing else.
2. **Chop Index is inert for grade C.** `isSidewaysChop = tightBox or (chop >= thr and adx < 20)` (L294);
   C needs `adx >= 20` (L362), so the CHOP clause can never fire for C. Only `tightBox` (L291) matters there.
   The ADX 20 in L362 is also hard-coded, whereas PREREG s.7 searches an ADX floor 15-30.
3. **Slow %R (112) is nearly redundant.** Any graded signal already requires `strictBullRegime` (L357), so the
   second branch of `bullExhaustionActive` (L332) is always live: fast %R oversold now or within 2 bars, plus hook.
   The first branch (dual OS within 3 bars) only adds the case "fast OS exactly 3 bars ago", because dual-OS
   implies fast-OS on the same bar. Testable as a signal-set identity: dropping the slow %R should change
   very few signals. Mirror for shorts (L333).
4. **S/R layer is direction-agnostic.** `inSupportSR` (L251) and `inResistSR` (L254) are both true for any bar
   that closes inside a zone; zones from pivot highs (L221) and pivot lows (L225) are stored identically.
   A long can be credited "support" by a zone that sits above price and was only wicked into. Zone `strength`
   (L176, L196, L246) is used only for eviction (L209), never for grading or signal quality.
5. **Zone geometry scales badly across pairs, and zones never expire.** `srHalfWidth =
   min(HTF ATR*0.25, chart ATR*1.45)` (L167): for 1D->15m the cap binds (~2.9 chart-ATR full width), for 1H->5m
   it does not (~1.7). Merging widens by 1.15x with 0.65 slack and adds strength (L191-196), so zones
   snowball. Eviction (L209) is dominated by `strength*20`; the distance term is 0.15 per ATR, so stale,
   far zones survive. No age limit.
6. **A 3-score signal below the fast EMA is silently discarded, not downgraded.** L358: `bullCoreScore == 3 and
   close > emaFast`; if false, control goes to `else if bullCoreScore == 2`, which is false, so grade = 0.
   The strongest-confluence sub-case (slow-EMA touch via L306 second clause, close below fast EMA) fires nothing.
7. **Cooldown is consumed by signals that are not traded** (L378-386): `lastBullBar` updates on any raw grade,
   including grades disabled in L387, signals while a position is open, and signals rejected by the
   `bullSLPrice < close` check (L622). A C signal also blocks a stronger A+ for 10 bars, so grade is
   suppressed by recency. Cooldown is in bars, i.e. 50 min on 5m but 40 h on 4H.
8. **A+ differs from A by a near coin-flip.** `risingVol` (L349) is `volume > volume[1] and volume >=
   0.85*SMA20`; volume > previous bar is ~50% by construction, not normalised by time of day, and the
   `not hasVol` pass (L349) is what BASE removes. A+ risk is 1.25% vs 1.00% (L17-18) on this basis.
9. **Initial stop distance is unbounded and R is not what is filled.** Stop = min(6-bar swing low, lowest
   touched zone bottom) - 0.48..0.78 ATR (L401, L409), so risk in ATR varies widely and sizing hides it.
   B/C get a 1.05x wider buffer and smaller risk (L409, L19-20). R is measured from the signal *close*
   (L629) but the fill is next open; the stop is first placed one bar after the fill (L542), so the entry bar
   is unprotected. Expect a left tail of losses worse than -1R; this is a parity fact (PREREG s.12) and also
   a hypothesis about trade selection (wide-stop trades).
10. **Stage 2 "break-even" is nearly automatic and cost-blind.** `curR` uses `high` (L475), 0.7R is a wick
   touch; `pulledBack` needs only a 0.35 ATR dip (L487), small against an initial risk typically >= 1 ATR;
   the lock is `max(entry + 2 ticks, ...)` (L492), i.e. entry, with no allowance for 0.02% commission or
   slippage. This may convert many eventual winners into scratches slightly below 0R.
11. **Stage 3 trigger is almost always true in a trend, and Stages 4-5 are loose or rare.** `bullBOS = close >
   10-bar high or broke zone` (L406) fires on most trending bars; Stage 3 is not gated on `beLocked`
   (L499). The anchor `swingLow10` is the lowest low of the prior 10 bars (L399), then minus 0.65 ATR (L503).
   Stage 4 subtracts 0.65 ATR from min(pivot low, lower EMA band) (L512): the stop sits below both. Stage 5
   needs `curR >= 2.5`, dual overbought and >3.2 ATR extension from EMA50 (L518): likely never fires on
   low-volatility classes at low timeframes. Testable as "stage contributes ~0 or negative".
12. **Pyramiding shares one stop across units and is gated loosely.** `strategy.exit` (L542) has no
   `from_entry`, so each add tightens the stop for the *whole* stack (L533), which can cut the first unit's
   runner; a unit's own R (L529-530) is not the R at which it is stopped. `bosReadyForPyr` (L500) latches
   until used, so a retest many bars after the BOS qualifies. `exitOnFlip` fires on an opposite grade >= 3
   (L539), itself subject to the cooldown of item 7.
13. **Regime is weak and measured in bars, not time.** `strictBullRegime` (L300) is `fast > slow`, slow-EMA
   slope >= -0.05 ATR over 5 bars (L298: a falling EMA200 passes), `close >= slow lower band`. EMA 50/200 and
   %R 21/112 span ~48x more wall-clock on 4H than on 5m, yet parameters are identical across the eight pairs.
   The signal timeframe feeds only the S/R layer (L164); no trend information from it reaches the regime.

(Also noted, not given a hypothesis: asset-profile detection by substring on ticker, L82-96, e.g. "NQ", "OIL",
"ETH", "SOL" can match unrelated tickers; BASE uses the folder path per PREREG s.6, REF parity uses the name.)

---------------------------------------------------------------------------------------------------

## B. Registry of added modules (5 + 1 conditional; cap is 8)

Selection logic: each module must measure something REF does not, from OHLCV only, with a built-in-only Pine
implementation. Dropped candidates are in section D. All Pine below is v6; every `request.security` call uses
the non-repainting idiom `expr[1]` with `lookahead_on`, as in L156-164 of REF, and the leakage test of PREREG
s.12b applies to each module. Module outputs must match TradingView to 1e-6 relative after warm-up
(PREREG s.12d) before any run uses them.

Role vocabulary (used identically for all modules)
- **Standalone** = the module event replaces the %R/SR/rejection layers; direction comes from the REF EMA
  regime (`strictBullRegime`/`strictBearRegime`) and exits/stop/trail from REF. Low prior, one fixed setting each,
  run as a control only.
- **Filter** = veto on BASE entries (no entry created). **Confirmation** = promotes/demotes grade by one step
  (module true: +1 grade, capped at A+; module false on an A/A+: -1) instead of vetoing. **Sizing** = risk
  multiplier, clipped to 0.5x-1.5x, applied on top of the sizing scheme in force.
- Only the **primary role** (stated per module) is eligible for promotion on its own; the other roles are
  exploratory, counted in N, and eligible only if they pass Test T on the pooled universe and the direction of
  effect is the same in at least 60% of asset-class sub-universes.

### M1. ATR percentile volatility regime (family F-VOL) — primary role: filter
- Definition: `atrp = ta.percentrank(ta.atr(14), L)`, i.e. share of the previous L values <= current ATR(14),
  in 0-100. Pine built-ins: `ta.percentrank`, `ta.atr`. Must match exactly (percentrank convention is
  "previous L values <= current"; verify the tie convention on TradingView).
- Parameters (coarse): L in {250, 1000} bars (note: bars, not time; reported per pair); low cut in {20, 35};
  high cut in {70, 85}; two cut pairs only: (20,85) and (35,70).
- Standalone: enter in `emaRegime` direction when atrp crosses up through 50 after being below the low cut
  within the last 10 bars (vol expansion from compression), REF stop/trail.
- Filter: block BASE entries when atrp < low cut or atrp > high cut.
- Confirmation: grade +1 when atrp is inside [low cut, high cut]; -1 when above the high cut.
- Sizing: risk multiplier = clip(50/atrp, 0.5, 1.5). This is the same scheme as the "volatility-scaled" option
  of PREREG s.7; it is one shared variant, not two.
- Skeptic note: partly overlaps `tightBox`/CHOP (L291, L289) on the low side; the high side (extreme volatility)
  is not measured by REF.

### M2. Higher-timeframe trend alignment (family F-REGIME) — primary role: filter
- Definition, for reference timeframe R: `e = request.security(syminfo.tickerid, R, ta.ema(close, N)[1],
  lookahead=barmerge.lookahead_on)`, `e3` the same expression at `[4]` (value 3 HTF bars earlier), `c = ...
  close[1]`. Bull alignment = `c > e and e > e3`; bear = `c < e and e < e3`. Pine built-ins: `ta.ema`,
  `request.security`. The HTF bar is complete at the entry bar (PREREG s.12b).
- Parameters: N in {20, 50}; R in {signal timeframe of the pair, 1W}. 1W only where a 1W resample exists
  (PREREG s.5 allows 1W as a context module). Four settings in total.
- Standalone: enter in the direction of alignment on the first entry-timeframe bar where the REF EMA regime
  and HTF alignment agree after having disagreed, REF stop/trail.
- Filter: longs only with bull alignment, shorts only with bear alignment.
- Confirmation: aligned +1 grade; opposed -1 grade (opposed C is dropped).
- Sizing: aligned 1.25x, neutral 1.0x, opposed 0.5x.
- Skeptic note: on pairs where signal TF is 1D the "slow" regime is already ~daily; expect small incremental
  information on 1D->4H and a more distinct one on 15m->5m.

### M3. Session / time-of-day filter (family F-TIME) — primary role: filter, intraday entry TFs only
- Definition: block A = first 60 minutes after the instrument's regular-session open; block B (24h markets
  only: forex, crypto, metals, energy) = 22:00-07:00 UTC. Pine: `time(timeframe.period, "0930-1030",
  syminfo.timezone)` style session test, or `hour(time, "UTC")`. Not defined for 1D/1W; on 4H only block A
  where a bar starts at the open.
- Parameters: two binary toggles (drop block A; drop block B) -> three non-null settings (A, B, A+B).
- Hard precondition (registered): Stooq intraday timestamps must be confirmed to equal the TradingView bar
  times (timezone and DST) on the parity symbols of PREREG s.12c. If not confirmed, M3 is dropped untested.
- Standalone: none defined (no direction information); recorded as "not applicable", saving a variant.
- Filter: skip BASE entries whose signal bar falls in a dropped block.
- Confirmation: entries in a dropped block are demoted one grade instead of skipped.
- Sizing: 0.5x risk in a dropped block, 1.0x otherwise.

### M4. ADX slope / trend maturity (family F-MOM) — primary role: filter
- Definition: `[di+, di-, adx] = ta.dmi(14, 14)` (already used at L292); `adxSlope = adx - adx[k]`. State
  RISING = `adxSlope > 0`; FADING = `adx > 30 and adxSlope < 0`. Pine built-ins: `ta.dmi`. No new inputs beyond k.
- Parameters: k in {3, 6} bars. 30 fixed (above the REF's 20 floor), not searched.
- Standalone: enter in EMA-regime direction when `di+ > di-` (long) after `adx` crosses up through its own
  `ta.sma(adx, 10)` while `adx < 25` (a trend emerging), REF stop/trail.
- Filter: block entries when FADING.
- Confirmation: RISING +1 grade; FADING -1 grade.
- Sizing: RISING 1.25x; FADING 0.5x; otherwise 1.0x.
- Skeptic note: highest redundancy risk among the modules with CHOP/ADX (L289-294); the non-vacuity rule and the
  correlation check (reported, not used for selection) between M4 state and `isSidewaysChop` apply.

### M5. Anchored VWAP from the last signal-timeframe swing (family F-COST) — conditional, primary role: confirmation
- Conditional inclusion (registered rule): run only if the inventory shows at least 30% of instruments with
  `volume > 0` on at least 95% of entry-timeframe bars. Otherwise the module is dropped untested. On
  instruments without volume the module is neutral (passes), and reported only on the volume subset.
- Definition: `ta.vwap(hlc3, anchor)` with anchor = `true` on the entry-timeframe bar at which a new
  signal-timeframe pivot low (for the long series) or pivot high (short series) is *confirmed* (the same
  event as `lastPlTime != htfPlTime`, L225). Anchor is the confirmation bar, not the pivot bar, to avoid look-ahead.
- Parameters: tolerance t in {0.25, 0.5} ATR(14) around the AVWAP.
- Standalone: long when close crosses back above AVWAP-from-last-pivot-low within t after a pullback below
  it, in bull EMA regime, REF stop/trail.
- Filter: longs need `close >= avwapLong - t*ATR`; shorts `close <= avwapShort + t*ATR`.
- Confirmation: bar low touches `avwapLong +- t*ATR` and closes above it: +1 grade.
- Sizing: 1.25x when within t of the AVWAP on the entry side, 0.75x when more than 3 ATR extended from it.

Registered grid size of this section: M1 4 settings, M2 4, M3 3, M4 2, M5 2 -> 15 settings; non-standalone
roles 3 each = 45; standalone 4 modules (M1, M2, M4, M5) 1 each at the first setting = 4; ~49 variants per
timeframe pair before any pyramiding/grade subset interaction, ~390 over eight pairs. This inflates N and so the
deflated-Sharpe bar (s.11); that is why only a primary role per module may promote.

---------------------------------------------------------------------------------------------------

## C. Hypotheses, falsification conditions, families

Each row: one hypothesis, rejection condition under Test T (above) unless otherwise stated, family.

### C1. One per weakness in A

| ID | Hypothesis | Rejected if | Family |
|---|---|---|---|
| H-A1 | Grades C (EMA only) and B add trades with negative expectancy; trading only {A, A+} improves quality (PF) | Test T fails for "grades traded = {A, A+}" vs BASE (all four grades) | F-GRADE |
| H-A2 | CHOP is irrelevant for C; replacing the C gate `adx>=20` + tightBox with `adx>=floor` alone matches BASE | structural: signal sets differ by < 5% (vacuous) or, if testable, Test T fails | F-REGIME |
| H-A3 | Slow %R (112) is redundant: removing it leaves >= 95% of BASE entry signals unchanged and does not change validation PF | Not rejected only if signal set differs <5%: then recorded "confirmed redundant"; if it differs more, it is rejected as a redundancy claim and evaluated with Test T | F-EXH |
| H-A4 | Direction-aware S/R (long credit only when zone mid <= close, short only when mid >= close) beats the direction-agnostic version | Test T fails for the directional rule | F-SR |
| H-A5 | Zone quality matters: requiring zone strength >= 4 (two merges or touches) for credit beats unconditional credit | Test T fails for strength >= 4 vs BASE | F-SR |
| H-A6 | Zones beyond a recency limit of 250 signal-TF bars are noise; expiring them improves PF | Test T fails (pooled) for the expiry variant | F-SR |
| H-A7 | Downgrading a score-3-below-fast-EMA signal to B (instead of dropping, L358) adds positive-expectancy trades | Test T fails, or the added trade count < 20 validation (untestable) | F-GRADE |
| H-A8 | Cooldown consumed only by *taken* entries (and grade-priority within the window) beats BASE cooldown | Test T fails | F-GRADE |
| H-A9 | A+ is not better than A: its expectancy (R per trade) on validation is not higher than A's; tiered sizing 1.25/1.00 is unjustified | Rejected if validation mean R of A+ > mean R of A with a one-sided Newey-West p < 0.10 (then the tier is supported); flat risk across A and A+ is the alternative hypothesis | F-VOLUME |
| H-A10 | Capping initial risk (skip when stop distance > 3 ATR) removes a negative-expectancy tail | Test T fails for the cap (cap value 3.0 ATR, fixed, one-step plateau 2.5/3.5 in s.11) | F-STOP |
| H-A11 | Stage 2 (BE lock) lowers expectancy through cost-blind scratches; BE trigger 1.2R or stage 2 off improves net R | Test T fails for BE trigger 1.2R and for stage 2 off (two variants, both counted) | F-TRAIL |
| H-A12 | Stages 4 and 5 contribute ~0: toggling them off changes validation net R by less than 2% either way; Stage 5 fires on < 1% of trades in at least one asset class | Not rejected if the 2% and 1% conditions hold (recorded "stages inert"); rejected if toggling changes net R by >= 2% and Test T fails for the simpler version | F-TRAIL |
| H-A13 | Pyramiding adds variance, not net R: 1 unit beats 3 units on net R / max DD | Test T fails for maxUnits = 1 vs BASE (3), judged on net R / max DD rather than net R alone | F-PYR |
| H-A14 | Exit-on-flip loses more by cutting runners than it saves | Test T fails for exitOnFlip off | F-TRAIL |
| H-A15 | Bar-count parameters mis-scale across timeframe pairs: scaling EMA fast/slow and %R lengths to constant wall-clock vs 1H reference (EMA 50/200 at 1H) beats fixed bar counts | Test T fails on the pairs with entry TF <= 15m (the only place the scaling differs by > 4x) | F-REGIME |
| H-A16 | Profile multipliers (SR/EMA/SL by class, L97-124) add nothing: a single global set (0.25/0.28/0.60) is non-inferior | Rejected (multipliers matter) if the global set fails non-inferiority: validation net R drops by > 10% at equal or greater DD vs BASE | F-SIZE |
| H-A17 | Grade-tiered risk (L17-20) beats flat 1% | Test T fails for tiered vs fixed 1%, judged on net R / max DD | F-SIZE |

(H-A9, H-A12, H-A16 are phrased so that "no difference" is the pre-registered default. Tests of H-A3/H-A12 on
signal sets are structural diagnostics on train only and need no validation read.)

### C2. One per module (primary role; secondary roles exploratory, see B)

| ID | Hypothesis | Rejected if | Family |
|---|---|---|---|
| H-M1 | Entries in the extremes of the ATR(14) percentile (<20% or >85%) have worse risk-adjusted outcomes than the middle; filtering them improves PF | Test T fails for M1 filter at both cut pairs, or only the unfiltered extreme fails the sub-universe 60% rule | F-VOL |
| H-M2 | Trades aligned with signal-timeframe (or 1W) trend have higher expectancy than opposed ones | Test T fails for M2 filter at all four settings | F-REGIME (shares family with H-A2, H-A15: one rejection closes the family for M2-type alignment) |
| H-M3 | The first hour after open and (24h markets) the 22-07 UTC window produce lower-quality rejection-bar signals | Test T fails for M3 filter at all three settings, or the timestamp precondition is not met (dropped, not rejected) | F-TIME |
| H-M4 | Entries during a fading ADX (trend maturing) have lower expectancy than those during a rising ADX | Test T fails for the M4 filter at both k | F-MOM |
| H-M5 | Entries with price on the correct side of volume-weighted cost basis since the last HTF swing are better | Test T fails (on the volume subset) for the M5 confirmation role at both t; if the inclusion rule excludes the module it is dropped untested | F-COST |

Role-level rejection: after the primary role of a module is rejected, its exploratory roles are still run once
(they are already counted in N) but cannot be promoted unless they pass T and the 60% sub-universe rule, and the
family closes once both primary and exploratory roles fail T.

---------------------------------------------------------------------------------------------------

## D. Combinations to test first, and what is deliberately excluded

Combinations are formed only from components whose single-component hypothesis was *not* rejected, plus the
two structural cleanups (C-CLEAN, C-TRAIL), which are tested regardless because they remove parameters rather
than add them. Maximum six; each tested once at the settings chosen on train.

1. **C-CLEAN** = BASE minus slow %R (H-A3) + directional S/R (H-A4) + score-3 downgrade (H-A7) + cooldown on
   taken entries (H-A8). Reasoning: fewer degrees of freedom, fixes four structural weaknesses at once; a
   simpler variant that is no worse is preferable on parsimony alone (PREREG s.10 tie-break).
2. **C-TRAIL** = stage 2 BE trigger 1.2R (or off), stages 4-5 off, exitOnFlip as BASE (H-A11, H-A12). Reasoning:
   exits dominate R-multiple behaviour in trend strategies; the stage set is the largest block of untested
   hand-set constants.
3. **M2 filter + M1 filter.** Distinct information (HTF direction vs volatility state); roughly independent in
   mechanism, so the combined gain should be additive if either is real. If the combination does not beat both
   components, the components overlap and the simpler one is kept.
4. **M2 confirmation + M4 filter.** "Trend present at higher timeframe and strengthening on entry timeframe."
   Tests whether M4 survives once HTF alignment already removes counter-trend trades (guards against M4
   being only a proxy for the CHOP/ADX filter of L294).
5. **C-CLEAN + M1 filter + stop-risk cap (H-A10).** Reasoning: both the volatility extreme and the wide-stop tail
   shape the left tail of R; tests whether the two address the same trades (high overlap) or different ones.
6. **M3 filter + M1 sizing** (intraday entry timeframes only: every pair except none of the 1D-entry ones, i.e.
   all eight, since all entry TFs are <= 4H; M3 block B/A apply only where defined). Reasoning: time-of-day and
   ATR percentile are correlated; sizing instead of filtering retains trade count, which matters for the >= 100
   validation-trade gate.

### Deliberately NOT included (to limit multiple-testing burden)

- **Donchian/breakout structure**: %R over N bars is exactly the Donchian position (`(close - lowest) /
  (highest - lowest)`); REF already measures it at 21 and 112 bars. Pure redundancy; the only new content (breakout
  event) is already in `bullBOS` (L406).
- **RSI divergence**: pivot-based and lagging (divergence is known only after the right-side bars), many
  free choices (lookback, pivot, tolerance), partial redundancy with the %R exhaustion layer. High
  data-snooping risk, low distinctness.
- **Bollinger/Keltner squeeze**: compression detection overlaps `tightBox` and CHOP (L289-291) and M1's low side;
  adding it would add a fourth range detector.
- **Session VWAP**: resets daily, intraday only, volume-dependent (same zero-volume problem as BASE's proxy),
  largely superseded by M5; M5 is itself conditional.
- **Relative volume (RVOL)**: REF already compares volume to a 20-bar SMA (L347-349); the only new element is
  time-of-day normalisation, which cannot be built from Pine built-ins without arrays and is not testable on
  most FX/CFD series where volume is zero or tick-count. A+ definition is covered by H-A9 instead.
- **ADX level/DI crossovers, Supertrend, MACD, stochastic, Ichimoku, moving-average ribbons**: redundant with the
  EMA regime and ADX/CHOP already in REF.
- **OBV/MFI/CMF and other volume-flow indicators**: volume is absent or tick-based for much of the universe (PREREG s.6).
- **Non-OHLCV information** (economic calendar, news, correlations to other instruments): outside the "OHLCV only"
  condition and unverifiable in a TradingView backtest.
- **Parameter re-optimisation of REF's existing indicators beyond PREREG s.7 ranges**, **machine-learning
  filters**, and **more than the 6 combinations above**: each multiplies N without a mechanism; anything not in this
  file requires a new registered version with a reason in `run_log.md`.

Known limits of this registry: the hypotheses are priors from reading code, not from data; Test T on
net R penalises any filter that reduces trade count and is deliberately strict; sub-universe splits cut trade
counts below useful sizes in small asset classes (those are then reported "inconclusive", not "rejected").
