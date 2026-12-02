# Interpretations (sim/ and tester/gate.py), PLAN v1.1, state 2026-12-02

Comparison column: S = stricter than the alternative reading, E = equal / no looser option, L = looser.

| # | Topic | Rule as implemented | PLAN | vs alternative |
|---|---|---|---|---|
| 1 | Starting equity | Equity series excludes it; start_equity (10,000) passed separately as the value before the first date; first month measured from it | s2 | E |
| 2 | Annual return (decided by lead 2026-12-02) | (last / start_equity)^(365.25 / days) - 1, days = (last date - first date).days + 1; NaN only if no equity point; -1.0 if last equity is 0 | s2 | S vs first-point base when day one gains, E otherwise |
| 3 | Max drawdown | Start equity is the first peak, so a day-one fall counts | s2 | S |
| 4 | Months | Month-end = last point of month; gap months flat (change 0, not profitable); profitable = change > 0; partial first/last months included | s2, T6 | S |
| 5 | Total net profit, best month | Equity-based (last - start); total <= 0 gives best_month_share = +inf so T7 fails; episode sum reported separately | T7 | S |
| 6 | Break-even episodes | Neither win nor loss; counted in episode total | s2 | E |
| 7 | Undefined PF / RR | No winners + losers: 0; winners + no losers: +inf; none or only break-even: NaN | s2 | E |
| 8 | NaN | Fails every gate; score() raises on NaN; +inf passes gates, clipped to excellent in score | 3.1, 3.2 | S |
| 9 | Return / drawdown, zero drawdown | +inf if return > 0, 0 if return = 0 | T5 | E |
| 10 | T9 for confirmation / development | Validation figure (200) used when T9 is reported (period 'confirmation' or 'development'); at confirmation T9 is reported but NOT required (see 31) | 3.1 T9, 3.3 step 2 | S vs 60 as figure; E (literal) for not required |
| 11 | T8 | Stress total_net_profit > 0 and stress PF >= 1.15; missing stress metrics = not evaluated = not a pass | T8 | S |
| 12 | Slot selection T9 (decided by lead 2026-12-02) | include_t9 default False: T1-T8 on the confirmation metrics; option include_t9=True kept; candidate without stress metrics ineligible; ranked by confirmation score | 3.3 steps 2, 4 | E (literal) |
| 13 | Slot differs rule | Candidate must differ in family or group from EVERY filled slot; group lists compared order-insensitively; score ties by id | 3.3 step 4 | S |
| 14 | Pareto | Raw (unclipped) metric values, direction-aware; NaN raises | 3.3 step 3 | E |
| 15 | P2 folds | Calendar folds via DateOffset (validation 6x6 months from 2022-12-01; sealed 4x3 months from 2025-12-01); net = last equity on/before fold end minus last equity before fold start (10,000 if none); fold with no equity point counts as not profitable; net 0 not profitable | P2 | S |
| 16 | P3 | Group = registered instruments; declared instrument with no episodes counts as not profitable; total net <= 0 fails concentration; group >= 5 | P3, s2 | S |
| 17 | P4 numeric parameters | Neighbours enumerated one parameter at a time for numeric parameters only (bool/non-numeric skipped); steps {"rel"} or {"abs"}, integers move max(1, round); no clamping; judge requires at least as many neighbours as enumerated; empty list or candidate with no numeric parameters cannot pass | P4 | S |
| 18 | P5 estimator (decided by lead 2026-12-02) | p = (1 + count(resampled means >= observed)) / (1 + n_resamples); circular blocks of 10, 10,000 resamples, seeded Generator (default seed 20261202, recorded); pass p <= 0.05/3 | P5 | S vs no correction |
| 19 | P5 input (decided by lead 2026-12-02) | weekday_equity(): Monday-Friday rows, last value on or before each weekday, missing weekday carries previous (return 0); first return relative to start equity; other metrics use equity as supplied | P5 | S |
| 20 | Deflated Sharpe | Non-annualised SR (ddof=1), biased skew, non-excess kurtosis, SR0 = 0 for N <= 1, NaN if denominator <= 0; trial variance in same units; information only | s6 | E |
| 21 | Judge period cut | Episodes cut by first-entry date, equity by date (validation 2022-12-01..2025-11-30; sealed from 2025-12-01, optional end date); dropped count recorded; each period's equity assumed to start from 10,000; no cross-check episodes vs equity | s4, s6 | E |
| 22 | Sealed overall | PASS needs P1-P4 and P7; P6 not required; P5 not applied (recorded) | s6 | E |
| 23 | Validation overall | PASS needs P1-P7; P6 = --redteam-clear yes | s6 | E |
| 24 | open-validation gate (decided by lead 2026-12-02; v1.1: on confirmation) | Refused unless a confirmation result exists and its stored metrics + stress metrics pass T1-T8 as recomputed by gate.py with score.gates (not a stored flag); missing stress metrics = T8 not evaluated = refused | 3.3 steps 2, 4 | S |
| 25 | Champion tie | Equal confirmation score: earlier registration wins; champion = highest CONFIRMATION score among validation passers (PLAN v1.1) | 3.3 step 5 | E |
| 26 | Register (PLAN v1.1) | No metrics at registration; optional --discovery-metrics stored only for shrinkage; rules, group and params files hashed and re-checked at every open and judge; duplicate check on rules hash; group duplicates or < 5 symbols refused; direction in long/short/both | s2, s4 | S |
| 27 | Spent marker as second file | Markers never edited; "spent" = new file markers/<kind>_spent_<id>.json beside <kind>_open_<id>.json; results and markers written by exclusive create only; registry.json is the only rewritten file (atomic, by register) | s4, s6 | E |
| 28 | Burn-safe judging | All computation in memory first; input/schema errors exit 1 and write nothing; then spent marker, then result | s6 | E (marker not burned by bad input) |
| 29 | --reproduction-ok | P7 passes only with --source tester AND --reproduction-ok yes (default no) | P7 | S |
| 30 | CLI exits | Refusal exit 2 ("REFUSED: ..."), bad input exit 1; JSON files may contain Infinity/NaN | - | E |
| 31 | Confirmation judge, T9 (PLAN v1.1) | Gates T1-T8 required; T9 reported with the validation figure 200 but not required; overall PASS = T1-T8 passed; no P2-P7 at confirmation; source simulator or tester both accepted (default simulator) | 3.3 step 2 | E (literal) |
| 32 | Confirmation budget (PLAN v1.1) | At most 30 confirmation markers for the project; spent markers count; one per candidate; files must match hashes; the 31st is refused | 3.3 step 2, s8 | E |
| 33 | Confirmation window and cut (PLAN v1.1) | 2019-01-01 .. 2022-11-30; episodes by first-entry date, equity by date; equity file assumed to start from 10,000; dropped count recorded | s4 | E |
| 34 | Confirmation score (PLAN v1.1) | score() of the confirmation metrics, stored in the result; None if a scored metric is undefined (candidate then fails T1-T7 anyway); the sealed champion uses this score | 3.2, 3.3 | E |
| 35 | Shrinkage (PLAN v1.1) | Per metric = confirmation value minus discovery value (win_rate, profit_factor, reward_to_risk, max_drawdown, annual_return, return_over_dd, profitable_month_share, best_month_share, n_episodes, and score); NaN where either side undefined or inf - inf; sign not flipped (positive max_drawdown shrinkage = worse); None if no discovery metrics were registered | 3.3 step 3 | E |
| 36 | Leaderboard (PLAN v1.1) | Lists every candidate with a confirmation result; Pareto flag computed among T1-T8 passers only; suggested slots = choose_validation_slots on the passers (max 3, ignores slots already used); N = data rows of reports/registry.csv (None if missing); sorted by score; writes leaderboard.json (a report, overwritten) | 3.3 steps 3, 4 | E |
| 37 | Loader periods (PLAN v1.1) | discovery < 2019-01-01 (default of load_bars); confirmation needs an open, unspent confirmation marker; development kept as the union for structural code only; marker check shared with validation | s4 | E |
