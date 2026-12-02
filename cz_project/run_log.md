# run_log.md

Append-only. One entry per run or decision. Result numbers appear only with a run ID and data hash.

## 2026-12-01 — P0-0001 — Phase 0 start (no data hash: archives not yet readable)

- Located Drive folder `stooq_raw` (id `11YZVbg9v1fGAQvM9uctS9zaCHt5AFW_I`). Six zips, sizes as reported by Drive:
  data-3.zip 194,120,773; data-4.zip 281,858,658; data-5.zip 548,266,840; h_us_txt.zip 654,698,041;
  data-6.zip 635,005,377; data.zip 789,169,622 bytes. All visibility PRIVATE.
- Download blocked (OI-01): Drive connector is inline-only; direct download returns the sign-in page.
  Created cloud environment "robertino" allowing `drive.google.com` and `drive.usercontent.google.com`.
- Wrote `scripts/fetch_archives.py` and `scripts/build_inventory.py`. The inventory script was
  smoke-tested on a 4-file format-only fixture (parser paths: ok / synthetic / bond-path / empty);
  that fixture is not market data and is not in the repo or the cache.
- Saved the reference strategy as `reference/cz_v3_4.pine`.
- Wrote DRAFT `PREREG.md`, `cost_model.yaml` (cm-0.1), `open_issues.md`.
- Not done: `inventory.parquet`, quality counts, [INV] fields. No backtest of any kind has been run. N = 0.
- Agents used: none spawned (orchestrator only). Approximate usage: one session, no Opus/Fable sub-calls.

## 2026-12-01 — P0-0002 — owner decisions; parallel streams started

- Owner: access "done"; use all data in the folder; parity/universe = all matching OANDA and Pepperstone instruments; project proposes added indicators; split work across cost-appropriate agents.
- GitHub push now succeeds. Drive: all six zips and the folder still report visibility PRIVATE; download re-tried for all six, all returned the sign-in page (OI-01 still blocking the inventory).
- PREREG.md → DRAFT v0.2 (decisions recorded; no threshold changed). AGENTS.md written. Roster changes with reasons: added Symbol Mapper (Haiku); forensic labelling moved to Haiku with Sonnet spot-check.
- Started in parallel (neither needs the Stooq archive): Simulator Agent (Sonnet) on the replica + TradingView parity, run P2-0001; Mutator (Sonnet) on `indicator_registry.md`.
- N = 0. No backtest on Stooq data.

## 2026-12-01 — P0-0003 — indicator registry drafted (no data, no backtest)

- Mutator (Sonnet) wrote `indicator_registry.md`: 5 modules (M1 ATR-percentile regime, M2 HTF trend alignment, M3 session filter — conditional on timestamp confirmation, M4 ADX slope, M5 anchored VWAP — conditional on real volume), 17 script-weakness hypotheses and 5 module hypotheses each with a falsification condition, 6 first combinations, and the exclusions. Written before any result exists. Not yet reviewed line-by-line by the orchestrator; it is frozen together with PREREG.md.
- N = 0.

## 2026-12-01 — P0-0004 — archives fetched; inventory started

- Owner opened Drive link access. All six archives downloaded; sizes match Drive. Data hash (sha256 prefixes; full values in the cache's archives.json and, once built, in runs/P0-0004/inventory_summary.md):
  data-3 a6c4f09b3be1ad2c, data-4 ea534d622c02a486, data-5 d0328548f6ea4379, h_us_txt 316045eed71dc404, data-6 3e32d182de3feacd, data 681a92b09df3f815.
- Content by folder listing: data-3 world daily, data-4 world hourly, data-5 world 5m, h_us_txt US hourly, data-6 US daily, data US 5m.
- `build_inventory.py` changed to skip macOS zip metadata (`__MACOSX/`, `.DS_Store`). Inventory run P0-0004 started (in progress).
- Simulator Agent work in progress under sim/, tv_bars/, runs/P2-0001/ — committed as work in progress, not yet reviewed, no parity claim.
- N = 0.

## 2026-12-01 — P2-0001 — simulator written; TradingView parity NOT RUN (quota)

- Simulator Agent (Sonnet) wrote sim/indicators.py, replica.py, tvdata.py, tv_parity.py (backtest parser still a stub), leakage_tests.py, indicator_check.pine.
- `validate_pine_script` on the unmodified reference: valid, 0 errors, 0 warnings. Symbols OANDA:EURUSD, PEPPERSTONE:NAS100, OANDA:XAUUSD resolve.
- Parity (leakage test c) and indicator verification (d): NOT RUN — TradingView MCP returned TOOL_QUOTA_EXCEEDED (daily usage limit) on the first backtest call; verbatim in runs/P2-0001/tv_tool_log.md. Neither passed nor failed. Phase 2 gate is NOT passed; no search may run.
- Leakage tests (a), (b): pass on one harness cell only (real EURUSD daily bars from TradingView, weekly HTF aggregated from them; 200 sampled t, 0 failures; a deliberately leaky variant is detected). To be re-run on Stooq series and parity cells.
- Seven replica assumptions are unverified until parity runs (pivot tie rule, %R na case, stop rounding to tick, commission timing in equity, stop coverage of later pyramid units, indicator warm-up before date_from, mincontract/pointvalue). Logged as OI-13.
- Estimated need to finish the gate: about 25 TradingView calls.
- N = 0.

## 2026-12-01 — P0-0005 — owner decision: no TradingView gate before search; lowest-usage design

- Owner instructed: run on Python + Stooq data, adapt for TradingView afterwards, minimise usage. PREREG.md → DRAFT v0.3, section 15: TradingView parity moved to a single final-champion check; simulator split (trade list in R, then post-hoc cost/sizing/portfolio); compute tiers by liquidity; LLM budget per cycle reduced. This deviates from the original brief's "no search until parity passes" by owner decision; results are labelled "not TradingView-verified" until the final check.
- N = 0.

## 2026-12-01 — P0-0006 — owner decision: search the whole market, no liquidity tiers

- Owner: small slippage should not matter to a real edge; do not focus on the most liquid markets; a single smaller stock or other instrument may be the one to trade. PREREG.md → DRAFT v0.4: liquidity tiers removed; all series searched; single-instrument champions allowed with a neighbour check; full-N multiple-testing correction unchanged. cost_model.yaml → cm-0.2: U.S. stock spread assumption scales with dollar volume.
- N = 0.

## 2026-12-01 — P0-0004 (completed) — inventory; P1-0001 started — bar cache

- Inventory P0-0004 complete: 48,014 series files, 47,178 parsed, 836 empty; outputs in runs/P0-0004/ (inventory.parquet, inventory_summary.md, inventory_exclusions.csv, eligibility_native.csv). Data hash in the summary header.
- Coverage: daily goes back decades; hourly 2024-08-24 → 2026-11-28 (~27 months); 5-minute 2026-06-29 → 2026-11-30 (~5 months).
- PREREG.md → v1.0 (frozen): section 16 resolves [INV]: three tracks (D full protocol with new pair 1W→1D; H full protocol on 27 months; M exploratory only); minimum bars revised 3,000 → 1,000 from coverage; Warsaw clock; volume facts; resampling anchors; survivorship and jump counts.
- `scripts/build_cache.py` written; cache build P1-0001 running.
- Compiled-simulator port (Sonnet) still running. N = 0.

## 2026-12-01 — P2-0002 — compiled simulator (fastsim): equivalence, leakage, speed

- Simulator Agent (Sonnet) wrote sim/fastsim.py (numba; trades in R; no costs/sizing inside) + tests. Evidence in runs/P2-0002/.
- Equivalence with the Python replica at default config: 31 of 32 real series trade-for-trade equal; 1 series (^UKLC hourly) differs on 2 of 178 trades. Variant check: 179 of 192 (12 settings × 16 series) equal; all 13 differences start inside multi-unit positions.
- Cause (accepted, logged OI-15): the script's average entry price is quantity-weighted and quantities depend on equity and lot rounding, which fastsim does not simulate; it uses nominal weights, which can flip the stage-4 `confPivot > avgEp` test in pyramided positions.
- Leakage tests (a) future-perturbation and (b) HTF-close: pass in all 24 cells (6 series × default + 3 random configs, 200 sampled t each); leaky negative control detected.
- Speed, single thread, 31,158-bar 5-minute series: 0.82M bars/s cold, 6.1M bars/s warm, 0.47M bars/s random configs cold.
- All 65 parameters exercised without error; each changes the trade list on at least 7 of 32 series.
- Not verified against TradingView (owner decision, PREREG 15). No performance statistic was computed. N = 0.
- Started: pipeline engineer (Sonnet) writing pipe/ (resampling, splits, stage-1 configs, costs, metrics, guarded stage runner), run P1-0002. Agents so far: 4 Sonnet calls, 0 Haiku, 0 Opus sub-calls, 0 Fable.

## 2026-12-01 — P1-0001 (completed) — bar cache built

- All six archives cached as columnar stores under the local cache (not in the repo). Series and bar counts per archive are in runs/P1-0001/build_cache.log; bar counts were asserted equal to the inventory per series.
- N = 0.

## 2026-12-01 — P0-0007 — owner request: long-only / short-only / combinations

- PREREG.md → v1.1, section 17: stage-1 set extended from 16 to 18 configurations (BASE long-only, BASE short-only appended; #0–#15 unchanged); long and short legs reported separately. Registered before any result exists. Pipeline engineer instructed accordingly. N = 0.

## 2026-12-01 — P1-0002 — pipeline built; S1-0001 started — stage 1, train windows

- Pipeline engineer (Sonnet) wrote pipe/ (data, resample, pairs, splits, configs, costs, metrics, run_stage) with 28 passing tests incl. the leakage guard (train run never loads a bar after train end; vault/test/holdout refused).
- Registered artefacts: runs/P1-0002/splits.parquet, stage1_configs.json (18 configurations: #0 REF, #1 BASE, #2–#15 Sobol seed 20261201, #16 BASE long-only, #17 BASE short-only), eligibility_by_pair.md.
- Eligible series per pair: 1W-1D 7,817; 1D-1H 10,719; 4H-1H 10,719; 1D-4H 1,188; 1D-15m 178; 4H-15m 1,190; 1H-15m 1,190; 1H-5m 8,633; 15m-5m 8,633.
- Implementation choices made by the engineer, accepted and registered here: drawn configs force zero_vol_mode=1 and m2_tf=0 and ema_slow>ema_fast; weekend bars join the next week for non-crypto; FX spread tier by G10 membership; trades still open at a window cut are dropped (right-censoring — a known small bias, same for every variant).
- Dry run (train, first 25 series per archive and pair, 18 configs): 6,300 cells, 0 failures, 90,561 trades, 18.9 s. Only counts were inspected. It counts toward N: N = 162 variants (18 configs × 9 pairs), same variants as S1-0001.
- S1-0001 started: stage 1, train windows only, all eligible series × 9 pairs × 18 configurations, cost model cm-0.2.
- Agents so far: 5 Sonnet calls, 0 Haiku, 0 Opus sub-calls, 0 Fable.

## 2026-12-01 — S1-0001 (completed) — stage 1, train windows only, cost model cm-0.2

- 12,011 markets; 50,267 market × pair combinations; 162 variants (18 configs × 9 pairs); 904,806 backtests; 16,171,547 trades; 0 failures; 19.4 min wall on 4 cores. Leakage guard flag max_loaded_ts ≤ window end: true. Files: runs/S1-0001/cells.parquet, variants_train.csv, base_by_class_direction.csv, run_meta.json; progress.md.
- Result on train: 3 of the 129 variants with ≥ 300 trades are net positive after costs (1W-1D #15 pooled PF 1.366; 1W-1D #6 and #12 PF 1.059). REF and BASE are net negative in all nine pairs (pooled PF 0.25–0.77). Configs #4, #9, #14 produced no trades and #3, #11 almost none (degenerate draws).
- REF and BASE trade identically (the zero-volume rule only changes the A/A+ label, not which trades are taken).
- BASE by class (base_by_class_direction.csv): gross expectancy is near zero for FX, crypto and U.S. stocks on every pair; positive on train for indices (1W-1D long +0.44R gross, short +0.27R; 1D-1H long +0.23R) and for the metal pairs long on 1D-4H (+0.36R) and 1D-1H (+0.14R). Costs dominate intraday: median cost per trade 0.92R on FX 1H-5m and 0.32R on U.S. stocks 1H-5m.
- These are train-window observations on a baseline, not findings. Index and metal long results coincide with long upward drift in those markets and with survivorship in the index list.
- Defect found: class tick floors in cm-0.2 can exceed the real price increment → cost_model.yaml cm-0.3 (PREREG 18.5). Stage-1 numbers stay as logged under cm-0.2.
- PREREG.md → v1.2: section 18 (stage-2/3 rules) registered before any stage-2 trial; validation unread.
- N = 162. Pipeline engineer (same Sonnet agent, resumed) building pipe/optimize.py and starting S2-0001.

## 2026-12-01 — S2-0001 started — stage 2 optimisation, train windows only, cost model cm-0.3

- pipe/optimize.py and pipe/forward.py written (33 tests pass: objective, resumability, truncation guard, forward selection); costs.py updated to cm-0.3 tick rule.
- 43 pair × universe studies; 300 trials (tracks D, H) or 100 (track M) each; running detached, resumable with: `python3 -m pipe.optimize --out runs/S2-0001 --jobs 4`.
- Choices where PREREG 18 was silent, accepted: zero_vol_mode and m2_tf fixed as in the Sobol set; a train third with no trades scores −1; TPE re-seeded with 20261201 + trials done on resume; forwarding requires a valid score.
- Every trial counts in N; N is updated from trials.parquet when the run ends. Validation unread.

## 2026-12-01 — R1-0001 started — trade-anatomy study, train windows only (owner request)

- Owner objected to random configurations and asked for research into where to buy/sell, how long to hold runners, pyramiding, and stop placement that does not cut good trades.
- Started a descriptive study on BASE's stage-1 train trades (Sonnet, new Forensic/Research role — reason: the owner asked for evidence-driven rule design; the roster's Forensic agent only labels losses): unmanaged excursion paths (MFE/MAE), stop-width trade-off, time-to-profit, what the 5-stage trail captured, pyramid add outcomes, entry-context tables; each table shown for both halves of train. Output: runs/R1-0001/ and at most 10 rule hypotheses with falsification conditions. No validation data. Rules derived from it are new registered variants and count in N.
- Clarification logged: the 14 random stage-1 configurations were a coverage sample only; stage 2 (running) is a guided optimiser, not random search.

## 2026-12-01 — P3-0001 — stage-3 evaluator and gate built (not run on validation/vault/test)

- pipe/portfolio.py, stats.py, validate.py, plateau.py, gate.py, figures.py, windows.py, evalcore.py; 46 tests pass (train window as stand-in; gate refusals tested: second read, test before vault, test after failed vault, <20 test trades = inconclusive).
- Resolutions of PREREG ambiguities, accepted and registered: DSR trial variance V = max(variance of the study's candidate Sharpes, 1/(T−1)); BH across all instrument cells, candidate-level gate = portfolio Newey–West p-value with BH across candidates plus DSR ≥ 0.95; plateau steps numeric parameters only, 2-D grid 3×3; "single-instrument" = fewer than 5 instruments with ≥ 30 trades; walk-forward folds are fractional positions per series; track M gate uses holdout with vault thresholds; Pareto set = candidates passing every gate except plateau and red team.

## 2026-12-01 — R1-0001 (completed) — trade-anatomy study, BASE, train windows only

- Outputs: runs/R1-0001/ (17 csv tables, 7 figures, trade_level.parquet, findings.md saved by the orchestrator from the analyst's text). 6,737 series-pairs; 243,180 unit-1 trades after excluding 2,116 jump trades. Costs in net figures are cm-0.2.
- Main observations (train): entries show almost no directional edge (median MFE/MAE at 21 bars 0.78R/0.80R on 1D-1H); results come from exit skew (initial stops 44.4% of trades, −71.8k R; climax-lock exits 9.3%, +43.6k R); stop width is a symmetric trade-off, not a lever; time stops are contradicted; pyramid adds are net negative (position-level add contribution −0.40R net on 1D-1H, both halves); entries with a wider initial stop do less badly; long-vs-short difference on 1W-1D is below the passive drift of the same series.
- PREREG.md → v1.3, section 19: hypotheses H1–H7 registered with test arms and falsification conditions before validation is read.
- Simulator Agent (Sonnet) adding three default-off parameters for H2, H3, H7 (run P2-0003: regression, equivalence, leakage).
- Agents so far: 8 Sonnet calls (two were resumes of the pipeline engineer), 0 Haiku, 0 Opus sub-calls, 0 Fable.

## 2026-12-01 — P2-0003 — simulator extended for H2, H3, H7; C2-0001 started — rule arms on BASE, train

- sim/fastsim.py: four default-off parameters appended (pyr_min_stop_atr, min_init_stop_atr, lock_after_r, lock_frac); vector 65 → 69 with a single padding helper so vectors already persisted by the running optimisation stay valid. Evidence in runs/P2-0003/: pre-vs-post trade arrays exactly equal at default and 5 seeded random configs on 32 series; equivalence with the replica 31/32 as before; leakage (a), (b) pass with each new rule on; 46 pipeline tests pass. A signal skipped by H3 still consumes the cooldown (matches the script's cooldown-on-raw-signal behaviour).
- C2-0001 started: PREREG 19 arms on BASE (A0 + H1, H2, H3, H4, H5, H6a, H6b, H7, HC), train windows, pairs 1W-1D, 1D-1H, 4H-1H, 1D-4H, cost model cm-0.3. Arm definitions in runs/C2-0001/arm_configs.json. H4 is implemented with the nearest existing setting (chop_mode OR, CHOP ≥ 61.8, ADX threshold at its minimum 15), i.e. it also blocks ADX < 15 — a slight widening of the registered rule, noted here.
- Counts toward N: 10 arms × 4 pairs = 40 variants (A0 duplicates BASE under cm-0.3).

## 2026-12-01 — C2-0001 (completed) — rule arms on BASE, train windows, cm-0.3

- 304,430 backtests, 0 failures, 12,320,743 trades, 6.5 min. Files: runs/C2-0001/cells.parquet, arms_train_by_universe.csv, arms_train_summary.csv.
- 22 pair × universe cells. BASE (A0) under cm-0.3 is net positive on train in 9 of 22: index on all four pairs, commodity/crypto/fx on 1W-1D, commodity and crypto on 1D-4H; negative on every U.S. stock and ETF cell and on fx/commodity/crypto 1H cells.
- Arms vs A0 (expectancy per trade, cells better/worse of 22): see arms_train_summary.csv. H3 (minimum initial stop) and H2 (add-stop floor) improve most cells by small amounts; H1 (pyramids off) is worse in the cells where BASE is positive (index, commodity, 1W-1D); H6b (break-even stage off — which in this script also disables stages 4, 5 and pyramiding, since all require the break-even lock) is the largest change, better in most cells and much worse on index 1D-4H; H7 (profit lock) is near zero; HC is not better than its parts in the positive cells.
- Train only. No arm is selected here; all go to validation with A0 as registered. N so far: 162 (S1) + 40 (C2) + stage-2 trials (counted at run end).

## 2026-12-01 — S2-0001 interim (27 of 43 studies finished; train only)

- runs/S2-0001/interim_studies_train.csv: per finished study, trials, valid trials, best train score, trials passing the train gates. Index and metal studies on 1W-1D, 1D-4H, 4H-1H, 1D-1H and crypto on 1W-1D: 245–265 of ~265–284 valid trials pass the train gates (near-universal profitability on train, read as market trend rather than configuration skill); crypto 1H/4H: 0–2 pass; track M (5m/15m entry): 0–4 of 100 pass per study. Best train PF 5.32 (1W-1D index, 753 trades) flagged as implausible until validation.
- TradingView connector re-tried once: still TOOL_QUOTA_EXCEEDED (daily limit).
- Owner showed TradingView charts of the script on Pepperstone Cocoa 15m; cocoa is not in the Stooq archive. Requested: Strategy Tester trade-list CSV and chart-data export for a trade-by-trade check of the replica without the connector. Owner asked for 30-minute entries: to be added as exploratory pairs after S2 frees the machine (not yet registered in PREREG).

## 2026-12-01 — R2-0001 started — runner predictors, entry benchmark, pyramiding into runners (train only)

- Owner asked for real redesign: trade only clear trends, enter at swings/pivots/exhaustion near zones, pyramid only into runners, better entries. Before changing the logic, a second descriptive train-only study (same analyst agent, resumed): (1) script entries vs random entries and vs regime-matched random entries; (2) which features known at the signal bar predict a runner (+3R before −1R), incl. long-horizon momentum, breakout proximity, pullback depth, volatility contraction, trend age, efficiency ratio — with one out-of-half logistic check; (3) outcomes of adds taken only after +1R/+2R at a pullback; (4) ranges vs trends via efficiency ratio.
- Design rule fixed now: a redesigned entry/add rule ("v4") is implemented only for rules the study marks as supported in both halves of train; it is then a registered variant family tested on validation like everything else.

## 2026-12-01 — R2-0001 (completed) — entry benchmark, runner predictors, pyramiding (train only)

- Outputs runs/R2-0001/ (14 csv, 5 figures, findings.md saved by the orchestrator in condensed form).
- Script entries vs random bars in the same regime: runner rate 13.5% vs 13.6% (1D-1H), 13.6% vs 13.2% (1D-4H), 15.3% vs 17.7% (1W-1D). Out-of-half AUC of a 22-feature runner model 0.60–0.63; stop distance alone 0.63–0.66. Supported (weak–moderate): HTF 50-bar momentum, EMA200 slope, volatility contraction, minimum stop distance. Not supported: S/R or pivot entries, breakout entries, %R state, ADX, trend age, efficiency ratio, open-profit-timed adds.
- PREREG.md → v1.4, section 20: gates G1, G2, G3 and combination arms incl. "V4" registered before validation is read. Simulator Agent resumed to add the gate parameters (default off).

## 2026-12-01 — P2-0004 — simulator gates G1, G2, G3; C3-0001 started — gate arms on BASE, train

- sim/fastsim.py: six default-off parameters appended (sig_mom_thr, sig_mom_n, ema200_slope_thr, pyr_gate, pyr_gate_slope_thr, pyr_gate_atr_ratio); vector 69 → 75, older vectors padded. Evidence runs/P2-0004/: pre-vs-post trade arrays exactly equal at default and 5 seeded random configs on 32 series; equivalence 31/32; leakage (a), (b) pass with each gate on; 0 gate violations on independent recomputation; 46 pipeline tests pass. Signals blocked by G1/G2 consume the cooldown; a G3-blocked add stays armed.
- C3-0001 started: PREREG 20 arms on BASE (A0, G1, G2, G3, G1+H3, G2+H3, G1+G2+H3, V4), train windows, pairs 1W-1D, 1D-4H, 1D-1H, 4H-1H with the registered pair-specific thresholds; cm-0.3. Counts toward N: 8 arms × 4 pairs = 32 variants (A0 repeats).

## 2026-12-01 — C3-0001 (completed) — gate arms on BASE, train windows, cm-0.3

- First launch failed before any backtest (arm files had parameters in the wrong order; rejected by the config consistency check); files fixed and rerun. 243,544 backtests, 0 failures, 4,138,980 trades. Files: runs/C3-0001/{1D,4H,1H}/cells.parquet, gates_train_by_universe.csv, gates_train_summary.csv.
- Versus A0 across 22 pair × universe cells (expectancy per trade): G1 momentum gate better in 17, worse in 5, median +0.055R; G1+H3 19/3, +0.068R; G1+G2+H3 17/5, +0.072R; V4 17/5, +0.066R; G2 alone 13/9, +0.020R; G3 add gate alone 14/8, +0.006R. Net-positive cells: A0 9, G1 10, G1+H3 10, V4 10, G2 7.
- Largest train improvements: 1W-1D fx PF 1.18 → 2.04 (G1) → 2.46 (G1+G2+H3); 1W-1D commodity 1.32 → 1.94 → 2.37; 1D-1H commodity 0.86 → 1.49 (G1); 1D-1H index 1.23 → 1.61 (G1); 1D-1H fx 0.61 → 1.00 (G1+G2+H3). Worse: 1W-1D crypto 1.31 → 0.77 (G1); 1D-4H index 1.52 → 0.79 with G2 (35–95 trades); U.S. ETFs on 1H entries.
- U.S. stocks and ETFs remain net negative under every arm (best PF 0.69 and 0.86).
- Caveat: gate thresholds were derived from BASE trades on these same train windows, so this run is in-sample confirmation, not evidence. Gates cut trades to roughly 20–25% (G1) and 5–10% (V4) of A0.
- N so far: 162 (S1) + 40 (C2) + 32 (C3) = 234, plus stage-2 trials.

## 2026-12-01 17:04 — S2-0001 interrupted and resumed

- The cloud machine was suspended while the session was idle (uptime reset; last optimiser log line 15:47). The optimisation stopped at 30 of 43 studies, 6,044 trials logged; the data cache and trial log survived. Resumed with the documented command; per the resume rule the sampler of the interrupted study is re-seeded with 20261201 + trials done.
- Earlier runtime projection (4–5 h) was wrong: at the measured rate (1D-1H fx: 300 trials on 1,324 series in 1,121 s) about 7.5 h of compute remained at 15:45, roughly 90% of it U.S. stock and ETF studies.
- Lesson logged: detached runs do not survive session idleness; a harness-tracked watcher is kept alive alongside long runs.

## 2026-12-01 17:20 — S2-0001 PAUSED by owner instruction; replica-vs-TradingView question open

- Owner: results below PF 1 contradict his TradingView experience; "don't continue till we figure this out". Optimisation stopped (resumable) at 35 of 43 studies, 6,813 trials logged. No further search runs until the owner releases the hold.
- TradingView connector tried again (search of own scripts): TOOL_QUOTA_EXCEEDED, daily limit. Direct comparison still not possible today (OI-13).
- New table runs/S1-0001/base_pf_tv_costs_vs_model_costs.csv (BASE, S1-0001 train trades): per-market PF recomputed with TradingView-style costs (0.02% per side, no spread, no slippage) next to the project cost model. Pooled PF under TradingView-style costs: 4H-15m 0.536, 1H-15m 0.528, 1H-5m 0.552, 1D-1H 0.865, 1D-4H 0.863, 1W-1D 1.063. Share of markets (≥ 30 trades) with PF > 1 / > 1.5 under those costs: 4H-15m 15.9% / 4.6%; 1H-15m 15.6% / 4.8%; 1D-1H 38.1% / 16.2%; 1D-4H 39.7% / 16.7%; 1W-1D 52.4% / 21.0%. Best single market PF 3.1–8.1 depending on pair.
- Reading: a single market with PF 1.5 is produced by the replica too, on a minority of markets; this does not prove the replica correct. Proof requires the trade-by-trade comparison (owner's exported trade list + chart data, or the connector after quota reset).

## 2026-12-01 — persistence check on BASE train trades (no new backtests; optimisation still paused)

- Owner asked whether to focus on the single markets with the best PF. Test on S1-0001 BASE trades, TradingView-style costs: each market's train window split at its midpoint; markets with ≥ 20 trades in both halves; file runs/S1-0001/base_market_persistence_train_halves.csv.
- Top 10% of markets by first-half PF → their pooled PF in the first half / in the second half / all markets in the second half: 4H-15m 1.55 / 0.57 / 0.52; 1H-15m 1.70 / 0.61 / 0.51; 1H-5m 2.08 / 0.81 / 0.55; 1D-1H 2.98 / 1.02 / 0.83; 1D-4H 2.71 / 0.76 / 0.82; 1W-1D 2.96 / 1.15 / 1.08. Rank correlation of market PF between halves: 0.18, 0.22, 0.21, 0.11, 0.04 (p 0.44), −0.00 (p 0.96).
- Reading: the best individual markets of one period are close to average in the next; selecting single markets by past PF does not carry forward on this strategy. Group-level differences (asset class) are the persistent part.

## 2026-12-01 — OWN-0001 — owner's TradingView export: CZ-3.4 on PEPPERSTONE:COCOA 15m

- File owner_data/CZ-3.4_PEPPERSTONE_COCOA_15m_2026-12-01.xlsx (TradingView Strategy Tester export; trade list flattened to cocoa_15m_trades_flat.csv). This is TradingView's own backtest, not the Python replica. Settings in the file: default inputs, initial capital 100,000, commission 0.02%, slippage 0, trading range 2025-10-09 → 2026-12-01.
- 305 closed trades (198 initial units, 107 pyramid adds); net +38,945 USD; PF 1.427; 45.2% winners. Long PF 1.58 (128), short PF 1.33 (177). First half of the period PF 1.32 (129 trades), second half PF 1.50 (176). 9 of 14 calendar months positive; best month 24.2% of positive-month profit. The 10 largest trades equal 83% of net profit.
- By unit: initial units PF 1.33; pyramid adds PF 1.62. By grade: C PF 1.08 (77 trades), B 1.43 (109), A 2.62 (5), A+ 1.30 (7).
- By exit: Climax Lock 84 exits, +113,230; initial stop 77 exits, −59,031; BE Spring 87 exits, −12,507; BOS trail 30 exits, +1,567; Higher-Low / Lower-High trail 27 exits, −4,314.
- Sensitivity to an additional round-turn spread (points × quantity subtracted per trade; the backtest has none): 2 pts PF 1.36; 4 pts 1.30; 6 pts 1.24; 8 pts 1.18; 10 pts 1.13; 15 pts 1.02.
- The export contains no price bars, so the replica cannot yet be run on the same bars; trade-by-trade verification still open (OI-13). Cocoa is not in the Stooq archive.

## 2026-12-01 — P3-0002 — owner mandate; focus decision; validation candidate set frozen

- Owner gave the project lead a free hand to develop, test and deliver; asked to keep the indicator's good parts (EMA, exhaustion, climax lock). stooq.com added to the environment's allowed hosts to fetch commodity futures; the site answers automated requests with a browser-verification challenge, which was not circumvented — commodity data still missing (OI-16).
- PREREG.md → v1.5, section 21: stage 2 stopped at 35/43 studies (U.S. groups not optimised — recorded departure from 18.1); focus on 16 group-level studies; 478 validation candidates in runs/S3-0001/focus_forward_configs.json; N = 7,099. Committed before validation is read.
- `pipe.forward` run on S2-0001: 36 studies, 144 forwarded trials (1D-1H fx, 1D-1H crypto, 4H-1H crypto: no trial passed the train gates; only BASE references forwarded there).

## 2026-12-01 — S3-0001 — VALIDATION READ (cycle 1) — 478 candidates, N = 7,099, cm-0.3

- 16 focus studies, 150,482 instrument cells, 11 min. Files: runs/S3-0001/candidates.parquet, cells.parquet, leaderboard.csv, by_study.csv, by_kind.csv, uncapped_pooled_validation.csv, arms_validation_uncapped_summary.csv.
- **Registered result: 0 of 478 candidates pass all gates.** Gate pass counts: trades 361, train 251, validation 169, cost stress 248, cross-instrument 31, stability 53, drawdown 35, monthly 1, multiple testing 0. Highest deflated Sharpe 0.881 (required 0.95). 18 candidates pass Benjamini–Hochberg at portfolio level. 250 of 478 had validation net R > 0.
- Portfolio cap (6 open units, PREREG 9) skipped a median 36%–98% of trades per study (e.g. 1W-1D fx 92%, 1D-1H fx 98%, 1D-4H index 36%). Flaw of the registered rule on large universes; registered result left as is.
- Post-hoc diagnostics without the cap (pooled, base cost), validation PF: BASE above 1 in 6 of 16 studies (median 0.93); BASE+G1 momentum gate above 1 in 11 of 16 (median 1.32), better than BASE in 12; BASE+G1+H3 11 of 16 (1.22); BASE+V4 10 of 16 (1.11); BASE+G2 10 of 16 (1.14). Arms that did not help on validation: H1 pyramids off (worse in 10), H6b break-even off (worse in 10), H7 profit lock (worse in 10). FX on 1H/4H entries below 1 under every arm (0.53–0.80). Index 1D-4H below 1 (10–125 trades).
- Optimised stage-2 configurations, train median PF → validation median PF (uncapped): 1W-1D index 5.08 → 2.16; 1D-1H index 1.92 → 1.68; 4H-1H index 2.14 → 1.69; 4H-1H commodity 1.64 → 1.88; 1W-1D crypto 3.75 → 1.32; 1W-1D fx 3.68 → 1.14; 1W-1D commodity 1.98 → 1.06; 1D-1H commodity 1.82 → 0.90; 1D-4H commodity 2.54 → 0.96; 1D-4H fx 1.44 → 0.65; 4H-1H fx 1.33 → 0.64; 1D-4H index 1.24 → 0.54; 1D-4H crypto 1.26 → 0.67.
- Owner instruction received during the run: keep 5m and 15m in development for scalping.
- PREREG.md → v1.6, section 22: cycle 1 closed with no passing candidate; cycle 2 registered (portfolio rule v2, 12 fixed candidates, vault judges; Track M arms).

## 2026-12-01 — PINE-0001 — cz_v4_research.pine written for the owner's manual testing

- Owner asked for the indicator so he can test commodity futures manually on TradingView. `cz_v4_research.pine` = reference v3.4 patched programmatically (reference untouched) with an input group "5. V4 Trend Gates": G1 momentum gate (default ON, auto threshold 5.2 / 4.75 / 5.5 by chart timeframe), G2 EMA-200 slope gate (off), H3 minimum stop (off), G3 pyramid gate (off), H2 add-stop floor (0.45 = v3.4), zero-volume fix (on). With all gates off it is intended to behave as v3.4.
- NOT compiled or backtested by the project: the TradingView connector is still over quota. Not a champion: no candidate has passed the gates. Gate thresholds are untested on 5m/15m charts and on commodities.

## 2026-12-01 — OWN-0002 — owner's TradingView export: CZ-4.0 research build on PEPPERSTONE:COCOA 15m

- File owner_data/CZ-4.0_PEPPERSTONE_COCOA_15m_2026-12-01.xlsx. The V4 script compiled and ran on TradingView (owner's run). Settings: G1 on (auto threshold), all other gates off, zero-volume fix on, initial capital 1,000 (v3.4 export used 100,000), commission 0.02%, slippage 0.
- V4: 50 closed trades (31 initial, 19 adds), PF 2.517, 52% winners, net +339.05 on 1,000, max drawdown 86.42 intrabar / 75.96 close-to-close; first trade 2026-01-29 (backtest starts 2025-10-01); no trades in 2026-04 and 2026-08. v3.4 same chart: 305 trades, PF 1.427, 45.2% winners.
- Every V4 trade is 0.1 lots: the minimum lot is binding on a 1,000 account, so risk-based sizing is not operating (worst single loss 49.75 = 4.98% of capital). Per-lot comparison computed from both exports is in the chat reply.
- Cocoa 15m was not in the data the gate was derived from, so this is an independent check of G1 on one market with 50 trades; not a validation.

## 2026-12-01 — STOP — owner instruction "stop with everything"

- All computations killed; the pipeline engineer agent (cycle-2 task) stopped mid-task; no scheduled check-ins remain. Nothing is running.
- State at stop: cycle 1 closed (validation read, 0 of 478 candidates passed the registered gates). Cycle 2 (PREREG 22) was registered but NOT completed: its code (portfolio rule v2, cycle2.py, gate/plateau extensions, track_m.py) is partly written and unreviewed; no cycle-2 result exists. Vault and test windows were never read (no spent markers). N = 7,099 (cycle-2's 12 candidates not evaluated).
- Deliverables at stop: PREREG.md v1.6, run_log.md, open_issues.md, inventory (runs/P0-0004), stage-1/2/3 outputs, studies R1/R2, cz_v4_research.pine (research build, compiled and run by the owner on Cocoa 15m; not a validated champion), owner exports in owner_data/. No final_report.md, no champion.pine, no red-team audit.

## 2026-12-01 — R3-0001 started — entry-method research (train only), owner instruction to resume

- Owner released the stop: research entry methods, test, build the indicator. PREREG.md → v1.7, section 23 (modules E1–E9, one outcome definition, build rule) registered before the study runs. Cycle 2 of section 22 suspended; vault/test unread.
- Analyst agent (Sonnet, resumed) running the event study; outputs runs/R3-0001/.
- Still open for the plan: (1) replica verification needs the Cocoa 15m chart-data export or the TradingView connector after its quota resets; (2) commodity data needs the owner's Stooq commodities pack (OI-16).

## 2026-12-01 — R3-0001 (completed) — entry-method event study, train only

- Outputs runs/R3-0001/ (T0–T7 tables, logistic table, 3 figures, findings.md saved by the orchestrator, condensed). ~33M events.
- Supported: squeeze breakout in momentum direction (pooled net +0.406R, PF 1.47, n=85,552; halves +0.650 / +0.125; +0.62R [0.57, 0.66] over a matched random bar; 1W-1D +0.551R, PF 1.61); pullback continuation in G1 (+0.123R, PF 1.14; deep pullbacks +0.175R); NR7 continuation in G1 (+0.098R, PF 1.13).
- Not supported: multi-touch level rejection (−0.076R vs a random rejection bar, CI excludes 0; touch count and level age irrelevant), level breakout + retest, liquidity sweeps, %R exhaustion dips, value-area rejection, plain G1 as an entry, the multi-timeframe stack on top of G1, squeeze breakout without G1 (−0.078R).
- Hourly fx net negative for every entry type; 15m pairs net negative for every entry type (cost ≈ 0.6R per trade).
- Per PREREG 23.3 the three supported types (E3, E4, E8) qualify to be built; decision recorded here. Simulator Agent briefed to add them.

## 2026-12-01 — P2-0005 — simulator: entry types E3/E4/E8, R3 stop, chandelier and hybrid exits; C5-0001 registered

- sim/fastsim.py vector 75 → 90, all new parameters default off. Evidence runs/P2-0005/: pre-vs-post regression exactly equal on 192 cells; equivalence 31/32; leakage passes with each feature on; 54 pipeline tests pass; signal bars match the study's reference implementation 100% (E3, gate off), 99.3% (E3 with G1), 98.3% (E4), 97.4% (E8) on 8 series — the gap is the simulator's one-bar-older signal-timeframe mapping, the more conservative of the two.
- PREREG.md → v1.8, section 24: eight V5 variants, selection rule and judging fixed before running. N = 7,171.

## 2026-12-01 — C5-0001 (completed) and C6-0001 — V5 variants on train and validation; candidates frozen

- C5-0001: 8 V5 variants × 9 pairs, all eligible series, train then validation; 0 failures; files runs/C5-0001/v5_by_pair_universe.csv, selection_table.csv. N = 7,171.
- Validation PF (pooled, no cap) for V5b: 1W-1D fx 1.71, index 1.74, metals 1.43, crypto 1.21; 1D-1H metals 1.72, index 1.79, crypto 1.00, fx 0.83; 4H-1H index 1.97, metals 1.40, crypto 1.04, fx 0.65; 1D-4H metals 2.55, fx 0.86, crypto 0.75, index 0.25 (42 trades). Train PF for the same cells is close (e.g. 1W-1D fx 1.75 train / 1.71 validation). Reference V5a (script entries + G1) is similar on PF but with roughly a quarter to half the trades.
- Negative: hourly fx below 1 under every variant (0.56–0.84); U.S. stocks and ETFs best validation PF 0.37–0.50 on 1H entries and 0.81 / 1.07 on daily; 5m/15m pairs best validation PF: fx 0.29–0.41, U.S. 0.33–0.39, metals 0.58–0.95, crypto 0.88–1.04, index 1.24–1.78 (index only; small samples).
- C6-0001: two candidates frozen under portfolio rule v2 (runs/C6-0001/). METALS-4H: f 0.0471% per unit, validation 823 trades over 187 days, PF 2.55, +30.9%, max DD 7.6%, positive months 3 of 7. TREND-D: f 0.0144% per unit (95th percentile of concurrent open units 416), validation 49,536 trades, PF 1.69, CAGR 8.3%, max DD 23.8%, positive months 46.3%, R² 0.61, long +13,783R / short +9,021R.
- Both fail section 11 validation gates (PREREG 25). Vault read once each as an edge check only.

## 2026-12-01 — PINE-0002 — cz_v5_research.pine written for the owner's TradingView testing; vault NOT read

- The vault read for the two frozen candidates was not executed (blocked pending owner review, as the brief requires when a candidate reaches vault). No spent markers exist; vault and test are unread.
- Owner asked for the Pine script to test himself. `cz_v5_research.pine` = cz_v4_research.pine patched programmatically: input group 6 with entry types E3 / E4 / E8 (default on), v3.4 graded entries (default off), V5 stop (bar extreme ∓ 0.5 ATR or 1.5 ATR, default) or v3.4 structure stop, exit mode chandelier (default) / hybrid / v3.4 5-stage. Defaults reproduce research variant V5b with G1 on.
- Known differences from the research simulator: TradingView's ta.percentrank is used for the squeeze rank; an invalid stop on the chosen entry type does not fall through to the next type; sizing uses the script's equity-based lot calculation (the simulator works in R).
- NOT compiled by the project (TradingView connector over quota). Not a champion: both V5 candidates fail the section 11 gates on validation (PREREG 25).

## 2026-12-02 — owner decision: move development to MetaTrader 5 / MQL5 on Pepperstone

- Owner will develop a new strategy as an MQL5 Expert Advisor (Pepperstone MT5, later Pepperstone VPS) instead of TradingView Pine. The Pine research builds stay as they are; vault and test remain unread.
- Wrote `mt5_project/FABLE_PROMPT.md`: a brief for a Fable 5.2 session to run the new project (goal, phase-one evidence, environment constraint, rules, setup, phases 0–6, working style).
