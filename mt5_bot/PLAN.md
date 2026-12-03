# PLAN — MetaTrader 5 bot for Pepperstone Razor

**Status: v1.3 — FROZEN 2026-12-03, before any strategy result existed.**

Change from v1.2: proof test P7 and the cost model are adapted to two facts measured by the phase-2
bench (run P2-0001): on this server real ticks exist only from 2026-01-02, and before that the
Strategy Tester applies the placeholder spread stored in old bars (median 50 points on EURUSD in
2017–2018, against 0–1 points measured today). The tester therefore cannot be the authority on
costs before 2026. Thresholds, score, budgets, periods and the other proof tests are unchanged.

History of v1.2:

Change from v1.1 (owner instruction O-009: instruments with about five years of history, mostly
share CFDs, should be tested too): §4 adds a second track with later discovery and confirmation
dates for instruments whose history is too short for the main track. Budgets, thresholds, score,
costs, validation, sealed period and proof tests are unchanged. No strategy had been run.

History of v1.1:

Changes from v1.0 (owner instruction O-008: derive new strategies from market behaviour instead of
re-testing known families, and search widely): (1) §3.3 and §4: the development period is split
into *discovery* and *confirmation*; (2) §8: the search budget is raised and a confirmation budget
added; (3) §9: content of phase 3. **Thresholds T1–T9, the score, the cost model and the proof
tests P1–P7 are unchanged.** At the time of this change the only data seen were two quick-test
exports used to check the export itself (run log DT-001 to DT-003); no strategy had been run.

History of v1.0, kept for the record:
Proposed to the owner on 2026-12-02 as draft v0.1. The owner did not change it and then delegated
all project decisions to the lead ("full independency", run log O-003); the lead froze it under that
delegation, unchanged in substance from the draft he was shown. The SHA-256 of this file is in
`run_log.md`. Any later change is a new version, written and logged *before* the results it affects
exist, and reported to the owner in the next update.

This project is independent of `cz_project/`. No data, rule or result from there is evidence here.

---

## 1. Objective

One MQL5 Expert Advisor for a Pepperstone MT5 Razor account, unattended on VPS, that is **proven**
in the sense of section 6 on data it was not developed on, after real costs. If no candidate can be
proven, the deliverable is a clear "no edge found" report and the project stops.

Wanted behaviour: stay in trends, precise entries, add only to genuine runners, let winners run,
cut losers early without choking good trades, stay out of chop.

## 2. How results are measured (fixed conventions)

| Item | Convention |
|---|---|
| Trade | one **episode**: from first entry until the position is flat. Pyramid adds and partial exits belong to the episode. |
| Win | episode net result > 0 after spread, commission, swap and slippage |
| Win rate (WR) | wins / episodes |
| Profit factor (PF) | sum of winning episodes / abs(sum of losing episodes), net |
| Reward-to-risk (RR) | average winning episode / abs(average losing episode), net |
| Standard sizing | 0.5% of current equity risked per episode at entry (distance to the hard stop). Adds are allowed only while total open risk of the episode stays ≤ 0.5%. Portfolio open risk ≤ 4%. Start equity 10,000 in account currency. |
| Max drawdown (MDD) | largest peak-to-trough fall of **daily marked-to-market equity** (open positions included) at standard sizing, in % |
| Annual return | compound annual growth of equity at standard sizing, net |
| Monthly result | change of marked-to-market equity per calendar month (server time) |
| Hard stop | every candidate must have a defined worst-case exit, so risk per episode exists. Schemes without one (grid, martingale, averaging) are analysed in the catalogue but cannot become candidates. |
| Unit of comparison | a candidate = exact rules + parameters + instrument group (≥ 5 instruments) + timeframe(s) + direction mode, declared before it is tested |

Identity to keep in mind: `PF = WR / (1 − WR) × RR`. The three cannot all sit at their minimum.

## 3. Minimum thresholds (gates) and scoring formula — fixed

### 3.1 Thresholds

A candidate must meet **every** line, at standard sizing, net of costs, on the whole instrument group.

| # | Metric | Minimum to pass | "Excellent" (full marks in the score) |
|---|---|---|---|
| T1 | Win rate | ≥ 40% | 65% |
| T2 | Profit factor | ≥ 1.30 | 2.20 |
| T3 | Reward-to-risk | ≥ 1.20 | 3.00 |
| T4 | Max drawdown | ≤ 15% | 5% |
| T5 | Annual return ÷ max drawdown | ≥ 1.0 | 3.0 |
| T6 | Profitable months | ≥ 60% of months | 85% |
| T7 | No single month carries it | best month ≤ 25% of total net profit | — |
| T8 | Slippage stress (section 5) | still net profitable and PF ≥ 1.15 | — |
| T9 | Number of trades | ≥ 200 on validation, ≥ 60 on the sealed period | — |

### 3.2 Score (one number, used only to rank candidates that pass the gates)

For each scored metric, `u = clip((value − minimum) / (excellent − minimum), 0, 1)` (for drawdown the
direction is reversed), and `s = 0.2 + 0.8·u`. Then

    Score = 100 × s_PF^0.20 × s_MDD^0.20 × s_months^0.20 × s_WR^0.15 × s_RR^0.15 × s_ret/DD^0.10

- Range: 20 (every metric exactly at its minimum) to 100 (every metric excellent).
- It is a weighted geometric mean, so a candidate cannot buy a high score with one outstanding
  metric while another is poor. Values beyond "excellent" earn nothing extra, which removes the
  incentive to chase one extreme number.
- Weights: profit factor, drawdown and monthly steadiness 20% each; win rate and reward-to-risk
  15% each; return per unit of drawdown 10%.

### 3.3 How the champion is chosen

1. **Discovery** (development data up to 2018-12-31): ideas are generated, searched and tuned here,
   limited only by the budget in section 8. Results on discovery data are never evidence by
   themselves, because the best of many trials always looks good.
2. **Confirmation** (development data 2019-01-01 → 2022-11-30): at most 30 fully specified
   candidates over the whole project are run here, once each, with nothing fitted. All metrics of a
   candidate are those of this period. Candidates that fail any gate T1–T8 here are dropped.
3. Report the set of best trade-offs among confirmed candidates (no other candidate is at least as
   good on all six metrics and better on one) with the score of each, and how much each result
   shrank from discovery to confirmation. N (all variants tried so far) is on every leaderboard.
4. Validation slots (maximum 3 for the whole project, section 6): slot 1 = highest confirmation
   score; slots 2 and 3 = next highest scores that differ from the slots already filled in
   strategy family or instrument group.
5. **Champion = the candidate with the highest confirmation score among those that pass
   validation.** Validation and the sealed period only say pass or fail. They never rank.

## 4. Data and splits

Source: only bars, ticks and symbol specifications exported from the owner's Pepperstone MT5
terminal. Times stay in broker server time as exported. Real bars may be resampled; nothing is
generated, filled or altered. Every data file is identified by SHA-256 in the export manifest.

One calendar split for **all** instruments (markets move together, so different dates per instrument
would leak the sealed period of one into the development of another):

| Period | Dates (server time) | Use |
|---|---|---|
| Development: discovery | start of history → 2018-12-31 | market study, idea search, tuning (walk-forward) |
| Development: confirmation | 2019-01-01 → 2022-11-30 (47 months) | up to 30 frozen candidates, once each; ranks them |
| Validation | 2022-12-01 → 2025-11-30 (36 months) | judges up to 3 registered candidates, once each |
| Sealed | 2025-12-01 → export date (≈ 12 months) | judges the champion, once |
| Forward | after the export date | demo trading in phase 9 |

- **The sealed period is physically withheld.** The export script writes every bar from 2025-12-01
  onward, and all current-price snapshot fields, to a separate folder that stays on the owner's PC.
  It is only ever used inside the Strategy Tester for the one sealed run. Exception, stated here in
  advance: spread statistics (no prices) from recent ticks are used for the cost map.
- **Validation is locked by code.** The simulator's data loader stops at 2022-11-30 unless
  `gate.py` has written a validation marker for a registered candidate; each marker can be spent once.
- Short-history rule (decided by data depth only, before any strategy result): an instrument and
  timeframe is used for discovery only if it has ≥ 36 months of development data. If, for a
  timeframe, more than half of the core instruments fail that, the validation period for that
  timeframe is 2023-12-01 → 2025-11-30 (24 months) and development ends 2023-11-30. The inventory
  in phase 1 settles this and the result is logged before phase 3.
- Inside discovery, any fitted parameter is chosen by walk-forward: rolling 36 months in-sample,
  next 12 months out-of-sample, step 12 months (18 / 6 / 6 where the short-history rule applies).
  The metrics that count for selection (section 3.3) are those of the confirmation period.
- **Confirmation is locked by code** like validation: the data loader returns it only for a
  registered candidate with an unspent confirmation marker from `gate.py`.
- **Two tracks**, fixed per instrument by the date of its first H1 bar in the phase-1 inventory
  (`reports/universe_tracks.csv`):

  | Track | Instruments | Discovery | Confirmation |
  |---|---|---|---|
  | long | first H1 bar on or before 2016-01-01 (≥ 36 months before 2019) | start → 2018-12-31 | 2019-01-01 → 2022-11-30 |
  | recent | first H1 bar after 2016-01-01 and on or before 2020-07-01 (≥ 18 months before 2022) | start → 2021-12-31 | 2022-01-01 → 2022-11-30 |

  Instruments that start after 2020-07-01 are not used. The 2020-07-01 limit was set from the
  inventory alone: 536 share and ETF CFDs begin in the first half of 2020. Validation, the sealed period and every
  budget in section 8 are shared by both tracks: there are still 30 confirmations, 3 validations
  and 1 sealed run in total.
- A candidate belongs to one track and its group contains only instruments of that track, so that
  research on the recent track never reads long-track instruments after 2018. The data loader
  enforces the dates per instrument.
- The recent track's confirmation period is only 11 months. A pass there is weaker evidence than a
  pass on the long track, and reports say so.
- A trade belongs to the period of its first entry. Indicators may warm up on earlier data.

## 5. Costs (cost model `cm-mt5-0.1`, filled from measured values in phase 1–2)

| Component | Base case | Stress case |
|---|---|---|
| Spread | the measured spread for that instrument, weekday and hour (from the tick statistics of the export), applied to every period; real ticks in the Strategy Tester where they exist (from 2026-01-02) | as base |
| Commission | exactly as charged on the account (measured from tester deals and account history, never from memory) | as base |
| Swap | from the exported specification, incl. triple-swap day | swap cost × 1.5 on the paying side |
| Slippage | none beyond real ticks | simulator: every fill worsened by 50% of that instrument's median spread for that hour (at least 1 point); tester: "random delay" execution mode |

An instrument is marked "not affordable" on a timeframe, and excluded there, when its round-trip
cost (median spread plus commission) exceeds 15% of the median bar range (high − low) of that
timeframe over the development period. The phase-1 cost map lists this for every instrument.

Every idea is compared with a neutral benchmark under identical conditions: random entries with the
same direction mix, trade frequency, stop, exit and cost rules (1,000 real-data resamples, seed
logged). An idea counts only for what it adds over that benchmark.

## 6. What "proven" means

A candidate is proven only if it passes all of the following **on validation, and then the champion
again on the sealed period**. Checked by `gate.py`, not by opinion.

| # | Test | Validation (36 months) | Sealed (≈ 12 months) |
|---|---|---|---|
| P1 | Thresholds T1–T9 | all | all |
| P2 | Walk-forward folds | ≥ 4 of 6 half-years net profitable | ≥ 3 of 4 quarters net profitable |
| P3 | Across instruments | ≥ 60% of the group's instruments net profitable; no instrument > 35% of net profit | same |
| P4 | Parameter neighbours | every parameter moved one declared step up and down (default ±15%): each neighbour net profitable with PF ≥ 1.15 | same |
| P5 | Luck, corrected for trials | one-sided test that mean daily net return > 0 (block bootstrap of the real daily returns, 10,000 resamples, 10-day blocks, seed logged): p ≤ 0.05 / 3 = 0.0167 | not applied (12 months is too short to carry it); P1–P4 must hold |
| P6 | Red team | no open finding on look-ahead, leakage, selection bias or cost errors | — |
| P7 | Authority | The Strategy Tester is the authority on **what trades happen**: the candidate's Expert Advisor is run there and the simulator must reproduce its trades (same bars, direction and volume) when given the spreads the tester used. The judged **costs** are those of the cost model (section 5), because the tester has no real ticks for this period. | From 2026-01-02 real ticks exist: there the tester's own numbers ("Every tick based on real ticks") are judged as they are. December 2025 is judged as in validation. |

Correction for the number of variants tried:
- Every variant ever run is counted in `reports/registry.csv`; N appears on every leaderboard.
- Selection among N happens on development data only. The validation test P5 is out-of-sample for
  that selection, so its only multiplicity is the number of candidates sent to validation: at most
  **3 for the whole project**, corrected by Bonferroni (0.05 / 3). The deflated Sharpe ratio for N
  is reported for information on every development leaderboard.
- More validation attempts require a new PLAN version approved before any new result, with the
  correction widened to the new total.
- The sealed period is opened once, for the champion. If it fails, the project reports failure.
  Thresholds are never loosened after results are seen.

## 7. Known limits (stated before any result)

1. **These gates are strict.** P5 on 36 months needs a net Sharpe ratio of roughly 1.2 or more. A
   real but modest edge can fail. That is the price of "bulletproof"; the owner confirms it knowingly.
2. **A 12-month sealed period has limited power.** A genuinely good strategy can fail it through an
   ordinary bad year (false negative). It will not be re-run.
3. **The model's own knowledge.** The lead model's training covers general market history up to
   about mid-2026, which overlaps validation and part of the sealed period. To keep that out:
   rules are derived from development data only and written down with their evidence; direction
   and instrument choices need a development-period justification; the red team checks specifically
   for hindsight design. The demo period in phase 9 is the only data nobody has seen.
4. **Swap history is not available.** Today's swap rates are applied to the past; the stress case
   widens them.
5. **Real ticks exist only from 2026-01-02** (measured in phase 2). Everything before is judged
   with today's measured spreads applied to the past. Spreads were probably wider years ago, so
   old results are somewhat flattering on cost; the stress case is the guard against that.
6. **A wide search inflates its own best result.** With up to 200,000 variants tried on discovery
   data, the best discovery numbers will be too good to be true by construction. Expect them to
   shrink on confirmation; candidates are ranked only by what survives there, and judged only by
   validation and the sealed period.

## 8. Budget

| Item | Limit |
|---|---|
| Variants evaluated on discovery data, whole project (N) | 200,000, counted as definition × instrument group (raised from 5,000 on owner instruction O-008, before any run). Raising it again is logged before the extra runs. |
| Candidates run on confirmation data | 30 |
| Candidates sent to validation | 3 |
| Sealed runs | 1 |
| Owner round trips | target ≤ 2 per phase; every request batched |
| Models | as in the brief: lead Fable 5.2; modules Sonnet; report parsing Haiku; red team Fable 5.2 in a separate session, once per final candidate. Scripts do the computing. |
| Session usage | stop at 80% of a usage allowance and resume in the next window |

## 9. Phases and checkpoints

0 setup → 1 data and cost map → 2 test bench (tester ↔ simulator) → 3 market behaviour study,
with a few known rules kept only as yardsticks (**go / no-go**) → 4 strategy development from
what the study shows → 5 screening → 6 proof (**go / no-go**) →
7 red team → 8 production bot → 9 demo and VPS.

Authority (owner instruction O-003, 2026-12-02): the lead works independently. At each checkpoint
the lead writes the phase report, logs the decision to continue or stop, and goes on without
waiting; the owner can overrule at any time. Three things stay with the owner whatever happens:
(1) anything that must be done on his own computer or account (running MetaTrader, the Strategy
Tester, uploads); (2) the decision to trade real money, which the project never takes; (3) any
loosening of this plan, which is not available to the lead at all once results exist.

## 10. Rules of conduct

1. Every reported number comes from a logged run (run ID + data hash).
2. Market data is never generated, interpolated or modified.
3. No rule, exclusion, gate or parameter is changed after seeing results in order to pass. A change
   is a new logged variant.
4. Validation and the sealed period judge, never choose.
5. Every variant counts toward N.
6. Negative results are reported in full.
7. Missing or uncertain: logged in `run_log.md` under "Open issues", that step skipped, work continues.
8. Instrument facts come from the exported specifications, never from memory.
9. Nothing the broker prohibits is built on. Doubtful techniques go to the owner to confirm with
   Pepperstone first.
