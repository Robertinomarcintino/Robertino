# PREREG.md — CZ confluence strategy search

**Status: v1.9 — V5 candidates frozen and their status fixed before the vault read (section 25); v1.8 V5 variant family registered (section 24); v1.7 entry-method research registered (section 23); v1.6 cycle 1 closed with no passing candidate; cycle 2 registered (section 22); v1.5 focus decision and validation candidate set (section 21), fixed before the validation read; v1.4 entry/add gates from study R2-0001 (section 20); v1.3 cycle-2 rule variants from the train-only trade study (section 19); v1.2 stage-2 rules (section 18) registered after stage 1 train results and before any stage-2 trial or any validation read; v1.1 direction configs added to stage 1 (section 17), before any result; [INV] fields resolved from inventory run P0-0004 (coverage only); frozen at this commit. Sections 15 and 16 override earlier sections where they differ. No backtest has been run.**
Written 2026-12-01, before any strategy result exists and before the archive
has been opened (the archives were not yet downloadable; see `open_issues.md` OI-01).
Fields marked **[INV]** are finalised from the inventory (coverage facts only,
never performance) and frozen before the first backtest. After approval this
file is frozen by git commit hash; any later change is a new registered version
with a reason in `run_log.md`, and applies only to cycles started after it.

## 1. Questions

a) Which instrument × timeframe-pair cells show an out-of-sample edge?
b) Which configurations are most robust within those?
c) Can the strongest be written as Pine v6 whose TradingView backtest matches the Python replica?

"No configuration survives" is a complete answer.

## 2. Data and hash

Source: Drive `/stooq_raw`, read from the zips into a local cache; never extracted to Drive.
Data hash = the SHA-256 of each archive (`archives.json`); every run log, figure footer and
leaderboard row carries it. A hash mismatch halts the run.

| Archive | Native | Resampled |
|---|---|---|
| data-5.zip | 5m | 15m |
| data-4.zip | 1H | 4H |
| data-3.zip | 1D | 1W |
| h_us_txt.zip | 1H | 4H, 1D |

`data.zip` and `data-6.zip` are also in the folder. Owner decision 2026-12-01: **use all data in
the folder.** Their frequency and content are determined by the inventory; a series that appears
in more than one archive is de-duplicated by (symbol, frequency), keeping the longest history and
logging the overlap and any disagreement between copies. **[INV]**

Resampling: aggregate real bars only (O first, H max, L min, C last, V sum), bins anchored to
the instrument's own session; a higher-timeframe bar is formed only from bars that exist.
4H bins are anchored to the session open, matching TradingView (confirmed in Phase 2).
No bar is generated, filled or interpolated.

## 3. Exclusions (technical only; each logged with a count)

1. Unparseable files.
2. Synthetic indices (`^_…`).
3. Bond and money-market instruments: by folder path. U.S. bond/money-market ETFs cannot be
   identified from Stooq paths; they are excluded only via an explicit ticker list you approve (OI-05).
4. Insufficient history, per instrument × entry timeframe, after a 600-bar indicator warm-up:
   fewer than **15 calendar months** of span, or fewer than **3,000** entry-timeframe bars,
   or fewer than **120** signal-timeframe bars. **[INV]** — thresholds are confirmed or
   revised once, from coverage counts only, before any backtest.
5. Data-quality: series with non-positive prices, or with more than 1% of bars duplicated /
   out of order / OHLC-inconsistent. Split/adjustment jump candidates (|log return| > 0.40) are
   counted and reported; a series is excluded only if a jump is confirmed as an artifact
   (documented per series), never because of its backtest.

No exclusion is based on backtest results or on how likely an instrument seems to work.
Stage-1 screening (section 8) prioritises compute; it does not remove anything from the report.

## 4. Splits (chronological, per instrument and entry timeframe)

- Test: the final 3 calendar months ending at that series' last bar. Exact dates logged per series.
- Of the history before the test window (after warm-up), by bar count: Train = first 55%,
  Validation = next 25%, Vault = the rest.
- Positions open at a boundary are attributed to the window of their entry bar; a 1-signal-bar
  embargo follows each boundary (no new entries).
- Walk-forward: 5 rolling folds over train+validation (each fold: 60% in-sample, 20% out),
  used only for the stability check.
- Vault and test are each read once per champion candidate, by `gate.py`, which writes a
  `spent` marker; a second read for the same candidate ID is refused by code.
- Test is judged only with ≥ 20 trades (portfolio level). Fewer = "inconclusive" whatever its
  sign: reported, and the candidate cannot be promoted to `champion.pine`.

Known tension (OI-03): if the 5m archive spans less than 15 months, every pair with a 5m or
15m entry timeframe fails rule 3.4 and is reported as "not testable on this archive".
That is decided by coverage, before results, and will be stated in the inventory report.

## 5. Timeframe pairs

Signal (HTF zone/pivot source) → entry (chart) timeframe:
1D→4H, 1D→1H, 1D→15m, 4H→1H, 4H→15m, 1H→15m, 1H→5m, 15m→5m. All eight are searched.
Interpretation registered here: the *signal* timeframe feeds the script's HTF S/R layer
(`resolvedHTF`); all other layers and all orders run on the *entry* timeframe. This matches
the reference script's structure. The 1W resample is available as an added HTF context
module only; it is not a ninth pair.

## 6. Baselines and the zero-volume rule

- **REF** = `reference/cz_v3_4.pine` exactly as supplied. Used for simulator parity only.
- **BASE** = REF with one registered change: the zero-volume rule. In REF,
  `risingVol = not hasVol or (…)`, so a bar with volume 0 *passes* volume confirmation and
  upgrades A to A+. That contradicts the project rule. In BASE, when volume is 0/NA, volume
  confirmation is replaced by the range-expansion proxy:
  `range > range[1] and range >= 0.85 * sma(range, 20)` (same shape as the volume test).
  BASE is variant #1 and counts toward N. REF-on-Stooq is also run and logged as variant #0.
- Instrument profile multipliers (SR/EMA/SL) are chosen by asset class from the folder path,
  mirroring the script's auto-detect table; "Manual Custom" for classes it does not name.

## 7. Search space (dimensions; all toggles/params logged per variant)

| Group | Dimensions |
|---|---|
| S/R zones | on/off; pivot left 2–8, right 1–5; SR width mult 0.15–0.45; max zones 8–32 |
| EMA | on/off as regime; fast 20–100; slow 100–300; band mult 0.15–0.45 |
| %R | on/off; fast len 10–34; slow len 60–160; threshold 10–30; smoothing 1–9 |
| Volume / proxy | on/off for A+; vol-vs-SMA factor 0.7–1.3 |
| Swing structure | BOS lookback 5–20; pivot 2/2–4/4 |
| Prev day/week H-L | on/off as an extra core condition; tolerance 0.1–0.5 ATR |
| Price reaction levels | on/off; round-number / prior-pivot cluster, tolerance 0.1–0.5 ATR |
| Grades traded | any subset of {C, B, A, A+}; ADX floor for C 15–30 |
| Entry | next-bar market (REF); cooldown 3–30 bars; rejection-bar thresholds ±25% of REF |
| Stop | structure + buffer (REF) with SL mult 0.3–1.2; or ATR multiple 1.0–3.5 |
| Trail | each of stages 2–5 on/off; wick tolerance 0.3–1.2 ATR; BE trigger 0.5–1.2R; climax 2.5–4.0 ATR |
| Exit on flip | on/off |
| Chop filter | tight-box; CHOP≥thr AND ADX<thr (REF); CHOP≥thr OR ADX<thr; off. CHOP 55–68, ADX 15–25, box 2.0–3.5 ATR |
| Pyramiding | 1–3 units; size ratio 0.5–1.0; min bars between adds 3–12; each unit carries its own R |
| Sizing | fixed 0.5% / 1% / 2%; grade-tiered (REF tiers); volatility-scaled (risk ∝ 1/ATR-percentile, clipped 0.5×–1.5×) |
| Direction | long+short, long-only, short-only |
| Added indicators | Owner decision 2026-12-01: the project proposes them. Modules, ranges, roles and hypotheses are fixed in `indicator_registry.md` before any backtest; each is verified against TradingView before use and tested in all four roles. Later additions are new registered versions. |

A **variant** = one fully specified configuration × timeframe pair × universe definition.
Every variant evaluated on any data counts in **N**, including failures, stage-1 samples,
plateau-grid neighbours and sizing variants.

## 8. Search method

- Stage 1 (train only): every included instrument × pair runs REF, BASE and 14 further
  configurations drawn once by a seeded Sobol sequence (seed 20261201) over section 7.
- Stage 2 (train only): Optuna TPE, multi-objective, per pair, on the *pooled* universe and
  on asset-class sub-universes. Compute is prioritised to the cells in the top 30% by stage-1
  median train score; all cells stay in the report.
- Stage 3: survivors of the train gates are evaluated on validation. Validation builds the
  Pareto front; it is never used by the optimiser.
- Convergence: stop when the validation Pareto front's hypervolume changes < 2% for
  2 consecutive cycles, or at the budget.
- Budget: **300 CPU-hours** total and **10 cycles** maximum, ≤ 40 CPU-hours per cycle
  (4 cores here ⇒ ≈ 10 h wall per cycle). Human review every 3 cycles and whenever a
  candidate reaches vault.

## 9. Metrics

All in R (1R = initial risk of that unit; pyramid units each carry their own R), net of
`cost_model.yaml` at base slippage. Net R, profit factor, win rate, average win/average loss
(R:R), expectancy, max drawdown in R on the portfolio curve, R² of cumulative R against time
(daily sampling), share of positive months, share of positive R from the best month.
Sharpe for the deflated Sharpe ratio is computed on daily portfolio R.
Portfolio: one equity curve, max concurrent open risk **6R-equivalent (6% at 1% base risk)**,
max 3 units per instrument, signals beyond the cap skipped and counted.

## 10. Champion selection (weighting fixed here)

Pareto front on validation over: net R, PF, win rate, R:R, max DD (R), R².
Each front member gets its percentile rank within the front per metric (higher = better;
DD inverted). Score =
0.25·netR + 0.20·PF + 0.20·maxDD + 0.15·R² + 0.10·winRate + 0.10·R:R.
Highest score that satisfies every hard constraint is the champion candidate. Ties: fewer
free parameters changed from BASE wins. The weights are not changed after results exist.

## 11. Promotion gates (evaluated by `gate.py`; thresholds fixed here)

| Gate | Threshold |
|---|---|
| Trades | portfolio: ≥ 300 train, ≥ 100 validation, ≥ 50 vault; per instrument × pair: ≥ 100 over full history to be reported as a cell-level result; test ≥ 20 to be judged |
| Train | net R > 0, PF ≥ 1.15 |
| Validation | net R > 0, PF ≥ 1.20 |
| Vault | net R > 0, PF ≥ 1.10 |
| Test | net R > 0, PF ≥ 1.00 (only if ≥ 20 trades) |
| Cost stress | net R > 0 at +1 tick on validation and on vault (+2 ticks, 0.1·ATR and 2×/3× spread reported) |
| Monthly | ≥ 55% of months positive on validation and on vault; best month ≤ 30% of total positive R |
| Drawdown | portfolio max DD ≤ 20R and net R / max DD ≥ 2.0 on validation; max DD ≤ 20R on vault |
| Stability | R² of cumulative R ≥ 0.80 on validation; ≥ 4 of 5 walk-forward folds net positive |
| Multiple testing | deflated Sharpe ratio ≥ 0.95 at the recorded N; Benjamini–Hochberg at q = 0.10 across instrument × pair cells on validation p-values (one-sided t-test of mean trade R > 0, Newey–West adjusted) |
| Cross-instrument | among instruments with ≥ 30 validation trades (at least 5 such required): ≥ 60% net positive, and the champion stays net positive on validation with its best instrument removed |
| Plateau | one-step neighbourhood of every numeric parameter (one-at-a-time, plus the full 2-D grid of the two most sensitive): ≥ 80% of neighbours net positive on validation and the median neighbour keeps ≥ 50% of the champion's validation net R |
| Red team | no unresolved finding |

A configuration positive on one instrument only is recorded as "candidate for further study".

## 12. Leakage and simulator validation (halt on any failure)

- a) Future-perturbation: randomise all bars after t for 200 sampled t per series sample; signals ≤ t unchanged.
- b) HTF close: every HTF value used at entry-bar t comes from an HTF bar whose close time ≤ close of t (REF uses `lookahead_on` with a `[1]` offset — the non-repainting form; the replica asserts it).
- c) Python vs Pine on REF, on bars pulled from TradingView (`get_ohlcv`) and backtested there (`run_pine_backtest`): identical trade count, ≥ 98% of entry and exit timestamps identical, net PnL within 2%. Owner decision 2026-12-01: parity symbols are the OANDA and Pepperstone instruments on TradingView that match Stooq symbols. Gate: OANDA:EURUSD, PEPPERSTONE:NAS100, OANDA:XAUUSD on 1H and 15m must all pass before any search; the remaining matched instruments are run in batches and every result is logged (a failing instrument is excluded from champion eligibility until diagnosed, and reported).
- d) Each indicator module (ATR, EMA, DMI/ADX, pivots, %R, CHOP) matches TradingView on the same bars to 1e-6 relative after warm-up.

Execution model replicated from REF as written, including: market entries fill at next-bar
open; `strategy.exit` stops are first placed on the bar after the fill, so the entry bar
itself carries no stop; gap-through stops fill at the open; R is measured from the *signal
close* (`trEntryPrice := close`), not the fill; intrabar order follows TradingView's
open→nearer-extreme assumption. These are parity facts, flagged in OI-07 as things a real
account would not reproduce exactly.

## 13. Re-evaluation and retirement

Monthly: append data, run the frozen champion on that month only, log it. Retire when two
consecutive months fall below (mean − 2 sd) of its historical monthly R, or live drawdown
exceeds 1.5 × its historical max DD. Replacements come only from a new registered cycle.

## 14. Owner decisions (2026-12-01)

1. Thresholds, weighting and budget: accepted as proposed (no change requested).
2. All archives in `/stooq_raw` are used.
3. "Razor-matched" universe = Stooq symbols with a matching `PEPPERSTONE:` symbol on TradingView; "OANDA-matched" likewise. The mapping table is built after the inventory and published. Leaderboards mark each instrument Razor-matched / OANDA-matched / unmatched. Matching by symbol is weaker than the owner confirming an instrument on his account and is labelled as such.
4. Indicator registry is proposed by the project (`indicator_registry.md`).
5. Agent structure: `AGENTS.md`.

Still open: bond-ETF ticker list (OI-05), [INV] fields.

## 15. Owner decision 2026-12-01 (b): TradingView parity moved to the end; lowest-usage design

Owner: "we don't need to run it on TradingView … run it on our Python data and then just do the
changes for usage on TradingView … least usage possible and best results." This replaces the
"no search until TradingView parity passes" gate of section 12c. Registered consequences:

1. **Search runs on the Python simulator and Stooq bars.** Leakage tests (a) and (b) still run
   before every cycle and still halt the run. 12c and 12d are run **once, for the final champion
   only**: its Pine v6 is backtested on TradingView and compared with the replica on the same bars
   (same pass criteria). Until then every result is labelled "Python simulator, not
   TradingView-verified". A champion that fails that final comparison is not delivered as `champion.pine`.
2. **Risk accepted and stated in every leaderboard:** seven TradingView behaviours are assumptions
   in the simulator (OI-13). They affect fills at the margin, not the direction of signals; the
   final comparison is what tests them.
3. **Simulator split for cost:** signals and trade management produce a trade list in R
   (entry, exit, initial risk, grade, unit). Costs, slippage stress, sizing rules, the portfolio
   risk cap and all metrics are applied afterwards by cheap scripts. Sizing and cost variants
   therefore need no re-simulation (they still count in N).
4. **No liquidity tiers (owner decision 2026-12-01 c, replacing the v0.3 tiers).** Every series that
   passes section 3 is searched, including small U.S. stocks and ETFs. The owner's hypothesis: the
   edge may live in a less-followed instrument, which would then be traded on its own.
   Registered safeguards, because picking the best of ~30,000 series is the strongest form of
   selection bias this project can commit:
   - A cell (instrument × pair × configuration) that looks good is a *candidate*. It becomes a
     finding only if it passes Benjamini–Hochberg across **all** cells tested, the deflated Sharpe
     at the full N, and then vault and test, each read once. Expect most top-ranked cells to be
     chance; the correction is what says which are not.
   - Single-instrument champions are allowed (owner decision) but must additionally pass a
     **neighbour check**: the same configuration must be net positive on validation for at least
     60% of that instrument's peers (same asset-class folder, nearest 20 by median dollar volume or,
     for FX/crypto, sharing a currency). An edge with no relatives is recorded as unexplained and
     not promoted.
   - Costs scale with liquidity (cost_model.yaml cm-0.2): spread assumption per U.S. series is set
     from its median dollar volume on the train window. The +1 tick gate stays; "robust to small
     slippage" is tested, not assumed.
   - Short-sale availability and borrow cost on small stocks are not modelled; long-only and
     short-only results are reported separately for stocks.
   Compute: Stage 1 runs every series × pair with the 16 registered configurations. If the
   measured simulator speed makes that exceed 40% of the budget, the 5-minute U.S. stage-1 pass
   uses the first 8 of the 16 configurations (decided from the speed measurement alone, before
   results). **[INV]**
5. **LLM usage:** one Sonnet call to port the simulator to numba; pipeline, search, gates,
   figures are scripts written once. Per cycle: at most one Sonnet (search/mutation combined),
   one Haiku (labels + captions), and Opus only for the gatekeeper rationale when a candidate
   reaches vault. Fable once, for the final candidate.

## 16. [INV] resolution from inventory run P0-0004 (coverage facts only; no backtest existed)

Inventory: 48,014 series files; 47,178 parsed; 836 empty files (unparseable). Excluded by path:
619 bond / money-market series files, 31 synthetic-index files. No duplicate or out-of-order
timestamps in any archive. Archives do not overlap (each is one frequency × region), so no
de-duplication is needed.

**History depth decides the design:**

| Archive | Frequency | First bar | Last bar | Typical span |
|---|---|---|---|---|
| data-3 (world), data-6 (U.S.) | daily | decades back | 2026-11-27 | world median 11,358 days; U.S. median 1,940 days |
| data-4 (world), h_us_txt (U.S.) | hourly | 2024-08-24/26 | 2026-11-27/28 | 823 days (~27 months) |
| data-5 (world), data (U.S.) | 5-minute | 2026-06-29 | 2026-11-27/30 | 151–154 days (~5 months) |

1. **Three tracks, by coverage.**
   - **Track D (daily entry) — full protocol.** New pair **1W→1D** (weekly bars resampled from
     daily). The brief's eight pairs have no daily-entry pair, but daily is the only frequency with
     enough history for the full train/validation/vault/test design, so it is added here, before
     any result. This is the only track where the splits are long enough to be convincing.
   - **Track H (hourly and 4H entry: 1D→1H, 4H→1H, 1D→4H) — full protocol, short history.**
     About 27 months: roughly 13 months train, 6 validation, 5 vault, 3 test. Every Track H result
     is labelled "27-month history".
   - **Track M (5m and 15m entry: 1D→15m, 4H→15m, 1H→15m, 1H→5m, 15m→5m) — exploratory only.**
     Five months cannot hold a 3-month test plus train/validation/vault; section 3.4 excludes these
     pairs from the full protocol. They are run with a 50/25/25 chronological split
     (train / validation / holdout, by bars), labelled exploratory, counted in N, and reported.
     A Track M result cannot produce a champion or `champion.pine`. It becomes testable properly
     as monthly data accumulates (section 13).
2. **Minimum history (section 3.4), revised once as that section allows:** span ≥ 15 calendar
   months (unchanged); ≥ **1,000** entry-timeframe bars after the 600-bar warm-up (was 3,000 —
   3,000 would remove U.S. stocks from the hourly track, where a 27-month series has about 3,500
   bars in total); ≥ 120 signal-timeframe bars (unchanged). Track M uses ≥ 3,000 bars, no span rule.
   Native-timeframe eligibility before resampling (span and bar rule, positive prices):
   daily — currencies 1,822; indices 59; index CFDs 15; crypto 180; U.S. stocks 3,994; U.S. ETFs 1,747.
   hourly — currencies 1,480; indices 56; index CFDs 3; crypto 181; U.S. stocks 6,207; U.S. ETFs 2,796.
   (`runs/P0-0004/eligibility_native.csv`; counts for resampled 4H/1W/15m are fixed by the Phase 1 cache.)
3. **Time zone.** U.S. hourly bars run 15:00–22:00/23:00 and U.S. 5-minute bars start 15:30,
   i.e. Stooq's clock is Warsaw local time, not exchange time or UTC. Kept as-is; sessions are
   derived from each series' own bars. Module M3 (session filter) is defined in Warsaw clock hours.
4. **Volume.** 2,157 of the world daily series, 1,784 world hourly and 1,783 world 5-minute series
   have zero volume on every bar (FX, most indices): on these the A+ grade exists only through the
   range-expansion proxy (BASE). Module M5 (anchored VWAP) is restricted to U.S. series and crypto with volume.
5. **Resampling anchors.** 4H and 15m bars: for exchange-session instruments, bins start at each
   day's first bar; for 24-hour instruments, fixed clock bins (00, 04, 08 … Warsaw time). Weekly:
   Monday–Friday (Monday–Sunday for crypto). Daily HTF for intraday entries is resampled from the
   intraday bars themselves. A higher-timeframe bar is visible only after its last constituent bar closes.
6. **Survivorship.** Series whose last bar is more than 30 days before the archive end: 189 daily,
   193 hourly U.S. series (211 on 5-minute). The archive is essentially a list of instruments alive in
   late 2026; names delisted earlier are absent. Track D stock results over long histories are
   therefore biased upward by an unknown amount (OI-09), most of all for long-only variants.
7. **Split/adjustment jumps.** Series with at least one |log return| > 0.40: 3,927 daily, 1,983
   hourly, 888 5-minute. Not excluded (small stocks and crypto do move that much). Any candidate
   cell's trades that span such a bar are flagged in forensics, and a candidate whose net R depends
   on flagged trades fails the robustness check.

## 17. Direction (owner request 2026-12-01, registered before any result)

Direction is already a search dimension (section 7: long+short, long-only, short-only). To make
the answer explicit from the first pass, stage 1 has 18 configurations instead of 16: #16 = BASE
long-only and #17 = BASE short-only are appended; #0–#15 are unchanged. For every both-directions
configuration the long and short legs are also reported separately. Note: a long-only run is not
the same as the long leg of a both-directions run (an open short blocks or flips a long signal),
which is why both are run. In stage 2 direction stays a free parameter. For stocks, short-only and
short-leg results carry the caveat that borrow availability and cost are not modelled (OI-08).

## 18. Stage 2 and stage 3 rules (registered 2026-12-01 after S1-0001 train results; validation unread)

What stage 1 showed on train (run S1-0001, cost model cm-0.2): 3 of 129 variants with ≥ 300 trades
were net positive; BASE was net negative in every pair; gross expectancy was near zero for most
asset classes and costs dominated on intraday pairs. This section fixes how the search continues.

1. **Universes.** Per pair, one optimisation per cost class: fx, commodity (XAU/XAG/XPT/XPD pairs),
   crypto, index, U.S. stocks, U.S. ETFs. No pooled-all universe (it would be dominated by U.S.
   stocks). Every class is optimised regardless of its stage-1 result.
2. **Optimiser.** Optuna TPE, seed 20261201, 40 random start-up trials. Trials per pair × universe:
   300 on tracks D and H, 100 on track M (exploratory). Search space = section 7 + registry
   modules M1, M2, M4. Each trial is one variant and counts in N.
3. **Train objective (scalar, fixed):** split each series' train window into three equal calendar
   thirds; compute pooled expectancy (R per trade) at +1 tick cost in each third;
   score = min(third expectancies) × min(1, sqrt(trades / 3000)). Trials with < 300 trades or
   < 10 series trading (or < 3 for universes with fewer than 30 series) score −1.
   Reason: rewards an edge that exists in every part of train and survives +1 tick, not a peak.
4. **To validation (stage 3):** per pair × universe, the 10 best distinct trials that pass the
   train gates (net R > 0, PF ≥ 1.15 at base cost) — plus BASE, BASE long-only and BASE short-only
   for reference. Fewer than 10 passing means fewer go forward; none passing is a reported result.
   The Pareto front, weighting and gates of sections 10–11 then apply on validation, at universe
   (portfolio) level. Per-instrument cells of those forwarded configurations are tested with
   Benjamini–Hochberg across all cells; single-instrument candidates also need the neighbour check (15.4).
   No per-instrument optimisation is run: with ~12,000 markets it would manufacture winners.
5. **Cost model correction → cm-0.3 (defect fix, logged):** the class tick floors in cm-0.2 could
   exceed an instrument's real price increment (e.g. floor 0.1 on an index priced near 20), inflating
   cost and the +1 tick stress for low-priced instruments. From cm-0.3 the tick is the observed
   minimum price increment of the series; the class floor is used only when no increment can be
   observed. Stage-1 numbers remain as logged under cm-0.2; stage 2 onward uses cm-0.3.

## 19. Cycle 2: rule variants from the trade-anatomy study R1-0001 (registered 2026-12-01; validation unread)

Source: runs/R1-0001/findings.md (BASE trades, train windows only, 243,180 unit-1 trades).
Seven hypotheses H1–H7 are registered exactly as written there, each with its falsification
condition. Three need new simulator parameters (default off): H2 `pyr_min_stop_atr`,
H3 `min_init_stop_atr`, H7 `lock_after_r` / `lock_frac`.

How they are tested (fixed now):
1. Arms: A0 = the configuration unchanged; then each rule alone — H1 pyramids off; H2 add-stop floor
   1.2 ATR; H3 minimum initial stop 1.5 ATR; H4 chop block at CHOP ≥ 61.8 regardless of ADX;
   H5 signal-timeframe EMA50 slope aligned; H6a break-even trigger 1.2R; H6b break-even stage off;
   H7 profit lock after +2R at 0.5 × MFE — and one combined arm HC = H1 + H3 + H7 (the three with
   the clearest mechanism; chosen before any result).
2. Applied to: BASE, and to each configuration forwarded from stage 2 (section 18.4), on every
   pair × universe of tracks D and H. Train first; the arms then go to validation together with
   their A0, so each rule is judged as a paired difference on the same trades universe.
3. A rule is kept only if it meets its falsification condition on validation (net R and PF both
   better than A0 at equal or lower max drawdown, universe level; filters must also raise expectancy
   per retained trade). Rules are not tuned further after validation is read.
4. Every arm × configuration × pair × universe is a variant and counts in N.
5. Explicitly not pursued, because the study found no stable evidence: stop-width changes, time
   stops, grade / ADX / ATR-percentile / hour-of-day filters, and long-only justified by drift.

## 20. Entry and add gates from study R2-0001 (registered 2026-12-01; validation unread)

Source: runs/R2-0001/findings.md. The study found that the script's entry trigger is no better
than a random bar inside the same EMA regime, and that the only entry-time information with a
stable (weak to moderate) relation to outcome is higher-timeframe momentum, EMA200 slope,
volatility contraction and stop distance. Registered arms, thresholds fixed at the study's values:

- G1 momentum gate: d × (close_sig − close_sig[50]) / ATR14_sig ≥ 5.2 (1D-1H and 4H-1H), 4.75 (1D-4H), 5.5 (1W-1D).
- G2 trend-quality gate: d × (EMA200 − EMA200[20]) / ATR14 ≥ 0.98 (1H entries), 0.88 (4H), 1.06 (1D).
- G3 add gate: a pyramid unit is added only if G2 holds and ATR14/ATR100 ≤ 0.88 at the add bar.
- Combination arms: G1+H3, G2+H3, G1+G2+H3, G1+G2+H3+G3+H2 ("V4": both gates, minimum stop, gated adds with the add-stop floor).
- 4H-1H uses the 1D-1H thresholds (not separately studied; stated here).

Tested exactly like section 19: on BASE and on the forwarded stage-2 configurations, train first,
then validation paired with the unchanged configuration; same falsification condition. Every arm
counts in N. Not built, because the study did not support them: S/R-zone or pivot entries,
breakout entries, %R-state entries, ADX / trend-age / efficiency-ratio filters, open-profit-timed adds.

## 21. Focus and validation candidate set (2026-12-01; decided before validation is read)

Owner instruction: find the trending markets where the strategy works, keep what is good in the
indicator (EMA regime, exhaustion, climax-lock exit), develop and hand over the product; the
project lead has a free hand. Decisions taken under that mandate, on train evidence only:

1. **Stage 2 stopped at 35 of 43 studies (6,813 trials).** Not optimised: the eight U.S. stock and
   ETF studies. Reason: every configuration, arm and gate tested was net negative on those groups
   on train (best pooled PF 0.69 stocks, 0.86 ETFs), and they were ~90% of remaining compute.
   This departs from 18.1 ("every class is optimised") and is recorded as such. U.S. groups and all
   5m/15m-entry groups are reported as negative train results and are not developed further.
2. **Focus set:** universes fx, commodity (metal pairs), crypto, index × pairs 1W-1D, 1D-4H, 1D-1H,
   4H-1H = 16 studies. Selection is by asset-class group, never by individual market: on train,
   the top 10% of markets by first-half PF fell back to the average in the second half
   (runs/S1-0001/base_market_persistence_train_halves.csv).
3. **Candidates read on validation, per study** (file runs/S3-0001/focus_forward_configs.json, 478
   candidates): the forwarded stage-2 configurations (18.4) with BASE, BASE long-only, BASE
   short-only; BASE with each arm of sections 19 and 20 (16 arms); and the study's best forwarded
   configuration with G1, H3, G1+H3 and V4 (52 new variants). Gates, Pareto front, weighting and
   multiple-testing correction exactly as sections 10, 11, 15.4, with N = 7,099
   (162 stage 1 + 40 + 32 arm runs + 6,813 stage-2 trials + 52).
4. **After the read nothing is tuned.** The champion is the highest section-10 score among
   candidates passing the gates; it goes to plateau, then vault once, then test once. If no
   candidate passes, that is the result.
5. **Known limits carried into the result:** simulator not verified against TradingView (OI-13);
   no commodities other than metal pairs in the archive, while the owner's own positive TradingView
   backtest is on Pepperstone Cocoa 15m (run_log OWN-0001), a market and timeframe this archive
   cannot test; Track H has 27 months of history.

## 22. Cycle 1 result and cycle 2 registration (2026-12-01, after the validation read S3-0001)

**Cycle 1 result, as registered: no candidate passes.** 478 candidates, 0 pass all gates
(runs/S3-0001/leaderboard.csv). Gate pass counts: trades 361, train 251, validation 169, cost 248,
cross-instrument 31, stability 53, drawdown 35, monthly 1, multiple testing 0 (highest deflated
Sharpe 0.881 against the 0.95 requirement at N = 7,099). This stands and is not revised.

**A flaw in the registered portfolio rule was exposed, and is stated rather than repaired in place:**
section 9's cap of 6 open units, applied to universes of 17 to 1,822 instruments, skipped a median
of 36% to 98% of trades per study. The capped curve is therefore not what any trader of these
groups would hold, and the monthly and drawdown gates were computed on it. Diagnostics without the
cap (runs/S3-0001/uncapped_pooled_validation.csv, arms_validation_uncapped_summary.csv) are
post-hoc and labelled as such: BASE validation PF above 1 in 6 of 16 studies; BASE + momentum gate
(G1) in 11 of 16 and better than BASE in 12 of 16; optimised stage-2 configurations lost most of
their train PF outside indices.

**Cycle 2 (new registered cycle; validation is now selection data, vault and test are untouched):**

1. Portfolio rule v2: every admitted unit risks the same fraction f of equity; no unit cap; max 3
   units per instrument. f is set once per candidate so that the 95th percentile of concurrent open
   units × f = 6% of equity, measured on train + validation. Curves, drawdown and monthly statistics
   are in % of equity. Months with no closed trade are excluded from the positive-month share.
   Drawdown gate: max drawdown ≤ 20% of equity. All other gate thresholds unchanged, including
   deflated Sharpe ≥ 0.95 at the running N and Benjamini–Hochberg.
2. Candidates (fixed here, 3 rule sets × 4 market groups = 12, each a variant in N):
   rule sets R1 = BASE + G1; R2 = BASE + G1 + H3; R3 = BASE + V4. Market groups:
   D-TREND = index + metal pairs + fx on 1W-1D; H-TREND = index + metal pairs on 1D-1H;
   H4-TREND = index + metal pairs on 4H-1H; ALL-TREND = the three together as one portfolio.
   Groups and rule sets were chosen with knowledge of validation; that is why validation cannot
   judge them and vault must.
3. Champion = highest section-10 score on validation under portfolio v2 among the 12 that pass the
   train and validation gates. It goes to plateau, then vault once, then test once. Failure retires it.
4. Track M stays in development by owner instruction (5m and 15m for scalping): the section 19 and
   20 arms are run on the 5m/15m pairs with the 1H thresholds, train then validation; exploratory,
   50/25/25 split, holdout read once for the best arm per pair. Cannot produce `champion.pine` (16.1).

## 23. Entry-method research R3-0001 (registered 2026-12-01 before it runs; train windows only)

Owner instruction: research better entries (multi-touch pivot levels, breakouts with confirmation,
volume profile, multi-timeframe confirmation, exhaustion, sweeps), test them, combine what is
genuine, build it into the indicator. Cycle 2 of section 22 is suspended, not cancelled: its 12
candidates were never evaluated and vault and test remain unread.

1. Event study on train windows, trending groups (index, metal pairs, fx, crypto) on 1W-1D, 1D-4H,
   1D-1H; 4H-15m and 1H-15m exploratory. Entry modules E1–E9 exactly as briefed to the analyst
   (run_log R3-0001): multi-touch level rejection; level breakout + retest; squeeze breakout;
   momentum pullback; price/volume-profile reaction; exhaustion dip; liquidity sweep; narrow-range
   continuation; each with and without the multi-timeframe stack and the momentum gate G1.
2. One outcome definition for all modules and for the benchmarks (script entries; random bar in
   regime; random bar with G1): fixed stop ≥ 1.5 ATR, fixed chandelier exit, base costs.
3. A module is built into the indicator only if it beats the random-bar-with-G1 benchmark on managed
   net R per trade with a bootstrap interval excluding zero, in both halves of train, on at least
   two of the three main pairs. At most three entry types are built. Combination is limited to a
   confirmation count and one out-of-half logistic check.
4. The resulting indicator version is a new variant family: selected on validation, judged on
   vault then test once each, counted in N.

## 24. V5 variant family (registered 2026-12-01 before it is run; from study R3-0001)

Simulator extended (run P2-0005): entry types E3 squeeze breakout, E4 pullback continuation, E8 NR7
continuation; "R3 stop" (further of bar extreme ∓ 0.5 ATR and 1.5 ATR); exits: chandelier (3 ATR
after +1R, 120-bar cap) and hybrid (script 5-stage trail with climax lock plus the chandelier floor).
All use the momentum gate G1 with the section 20 thresholds (1H thresholds on 5m/15m pairs).

Eight fixed variants, run on all nine pairs and every eligible series (train, then validation):
V5a script entries + G1 (reference); V5b new entries only, R3 stop, chandelier; V5c new entries only,
R3 stop, hybrid exit; V5d new entries only, R3 stop, script 5-stage exit; V5e squeeze breakout only,
R3 stop, chandelier; V5f script + new entries, R3 stop, hybrid; V5g script + new entries with the
v3.4 stop and exit; V5h as V5b with pullback depth ≥ 3 ATR. Pyramiding as in v3.4 in every variant.
72 variants (8 × 9 pairs); N = 7,171.

Selection and judging: per pair × asset-class group, pooled results without a unit cap (the section 9
cap is not used; section 22's portfolio rule v2 applies to the final candidate). The product
candidate is ONE variant applied to ONE declared market set, chosen on validation by: highest
validation net R per trade at +1 tick among variants with validation PF ≥ 1.2, train PF ≥ 1.15 and
≥ 300 validation trades, on the market set = every asset-class group where that variant has validation
PF ≥ 1.2 on the chosen pair. That candidate is then judged on vault once and test once (gates of
section 11 with portfolio rule v2; deflated Sharpe at N). Validation has been read before, so it
only selects; vault and test judge.

## 25. V5 selection outcome and vault read (2026-12-01; written before any vault read)

Run C5-0001 (8 variants × 9 pairs, train then validation, 72 variants, N = 7,171) and the selection
rule of section 24 (runs/C5-0001/selection_table.csv) give:

- **Rule's choice: V5b (new entry types only, R3 stop, chandelier exit, G1) on 1D-4H metal pairs**
  — candidate `C4:V5b:METALS-4H`. Validation net R per trade at +1 tick 0.750, 823 trades, PF 2.55.
- **Second candidate, declared here before the vault is read: `C4:V5b:TREND-D`** — the same variant on
  1W-1D across metal pairs, crypto, fx and indices (49,536 validation trades, PF 1.69, 0.459R per
  trade at +1 tick). Reason: the rule's choice rests on 187 days of validation and one correlated
  group (gold and silver quoted in many currencies; validation longs +721R, shorts −104R); the daily
  set is the broad result. Two candidates means two looks at the vault; evidence from either is to
  be read with that in mind.

**Status under the section 11 gates on validation, portfolio rule v2 (runs/C6-0001/candidates_validation.csv):
both candidates FAIL and neither can become `champion.pine`.**
METALS-4H: positive months 42.9% (needs ≥ 55%), best month 58.7% of positive-month profit (needs ≤ 30%),
R² 0.38 (needs ≥ 0.80); max drawdown 7.6%. TREND-D: max drawdown 23.8% (needs ≤ 20%), positive months
46.3%, R² 0.61. These are properties of a low-win-rate trend system (35–46% winners, payoff ≈ 3) and
are not relaxed.

**Vault read, once per candidate, as an out-of-sample edge check only** (not a promotion): the
question it answers is whether the positive expectancy survives on unseen data. The gate script
reports all vault gates; a candidate failing any of them stays failed and test is not read for it.
The risk fraction f is frozen from train + validation (runs/C6-0001/frozen.json).
