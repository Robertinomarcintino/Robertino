# Phase 3 programme — strategies derived from market behaviour

**Status: v1.5 — FROZEN 2026-12-03.** v1.1 added the descriptive study A8 (gaps). v1.2 added §3a (search stage 1) and §2a (atlas batch 2), written when both were started and before any of their results was read. v1.3 (owner instruction O-013) adds study A9 (§2b: holding over breaks, risk against reward; spread as a share of risk) and rewrites execution rules 3 and 7 in §5; no candidate exists and no A8 or stage-1 result had been read. v1.4 (run log D-034) corrects the history-start rule and the inner split of §3a after the gaps study found daily and 4-hour bars inside some hourly files; search stage 1 and study A9 had made only scratch smoke runs and no result of either had been read. v1.5 adds §3b (search stage 2), written after stage 1 (run P3-0020) and the follow-up description P3-0022 were read and before any stage-2 run. Nothing else changed from v1.0, which was frozen before the first phase-3 run. Replaces the earlier draft
that planned to test 21 known strategy families (owner instruction O-008). Instrument groups are
fixed in `reports/universe_groups.csv` from the phase-1 inventory and cost map: a group is the
track plus the market class (`fx_major_minor`, `fx_cross`, `fx_exotic`, `index`, `commodity`,
`crypto`, `etf_us`, `share_us`, `share_uk`, `share_de`, `share_au`, `share_hk`,
`share_europe_other`). A group is tested on a timeframe only with at least 5 affordable
instruments there. Forwards and perpetual CFDs repeat a cash market and are not counted as
separate instruments.

All work in this programme uses **discovery data only**: up to 2018-12-31 on the long track and
up to 2021-12-31 on the recent track (`PLAN.md` §4). The data loader enforces it per instrument.

## 1. Yardsticks (kept small on purpose)

Five simple, well-known rules with fixed parameters, run once per instrument group and timeframe.
They are not researched and cannot become candidates. Their only job is to be the reference line:
a new idea that cannot beat them, or beat random entries, has shown nothing.

| Yardstick | Rule |
|---|---|
| Y0 | random entries, same count and direction mix as the idea being judged |
| Y1 | break of the 55-bar high / low |
| Y2 | EMA 20 crossing EMA 60 |
| Y3 | close more than 2.5 standard deviations from SMA 20, traded back toward it |
| Y4 | sign of the 250-bar return, re-checked every 60 bars |

Common harness for yardsticks and for every entry idea: entry at the next bar's open with the real
spread for that hour and the measured commission; protective stop 2 × ATR(20); neutral exit after a
fixed number of bars; 0.5% risk per trade. Exits and position building are studied separately.

## 2. Market behaviour atlas (description first, no trading rules, does not count toward N)

| # | Study | Question it answers |
|---|---|---|
| A1 | Anatomy of runners | A runner = a move of at least 6 ATR from a swing point without a 2 ATR setback. How often, where, when, how long? How do they begin, and how deep are the pullbacks inside them? This sets where to enter, where to add, and how wide a trailing stop must be to survive. |
| A2 | What comes before | The state of the market just before a runner starts versus matched moments when nothing followed: volatility compression, position in the recent range, agreement across timeframes, time of day and week, tick-volume surprise, spread, what related markets were doing. |
| A3 | Regimes | How persistent are trending and ranging states, how often do they switch, and can chop be recognised early enough to stay out? |
| A4 | Time structure | Return, range and spread by hour of week, session open, day of week, turn of month. |
| A5 | Cross-market | Lead and lag between related instruments (indices, FX, metals, energy, crypto) from M5 to H1; persistence of relative strength inside a group. |
| A6 | Cost geometry | Cost as a share of typical movement by instrument and hour: the smallest move that is worth trading. |
| A7 | Anatomy of losses | How far good trades go against you before working, versus trades that fail (adverse and favourable excursion maps). This sets a stop that cuts losers without killing winners. |
| A8 | Gaps over breaks | How often and how far does each market jump over the daily break, the weekend and holidays, measured against a normal stop distance (in ATR)? How often would a stop have been jumped, and by how much? This sets the price check the bot applies before entering after a break, and whether positions should be held over weekends. Added 2026-12-03 (owner question O-012), before any phase-3 result was read. |
| A9 | Holding over breaks: risk against reward | Is it worth keeping a position over the weekend (and overnight for shares), or does closing before the break and reopening after it pay for itself? How much of a trade's risk does a wide spread really cost on each timeframe, so that a strong setup is not skipped for a spread that is small against its stop? Added 2026-12-03 (owner instruction O-013), before any A8 result was read. |

Each study produces tables, figures and a short `findings.md` with run IDs and the data hash.

### 2a. Atlas batch 2: fixed definitions (A8 and A5)

- **A8.** H1 bars. A break is any step between consecutive H1 bars longer than one hour: daily break
  (over 1 h, up to 6 h), overnight (over 6 h, up to 30 h), weekend or holiday (over 30 h). Gap =
  first open after the break minus last close before it, in A = ATR(20) at the last bar before the
  break. Reported per group: breaks per year, |gap| percentiles, share above 0.25 / 0.5 / 1 / 2 A,
  share of breaks that jump a stop 1 / 1.5 / 2 / 3 A away and the excess beyond it, spread in the
  first hour after the break against the all-hours median, and the next 8 and 32 bars after gaps
  above 0.5 A and 1 A, signed by the gap, in both halves of discovery.
- **A5.** Lead-lag on H1 for fixed pairs (each index against each other index; XAUUSD against
  EURUSD, USDJPY, US500; each major or minor pair against EURUSD; AUDUSD and NZDUSD against XAUUSD
  and US500): correlation of the return of one over the last k bars with the return of the other
  over the next k bars, k = 1, 4, 24, both directions, first and second half separately; a pair-lag
  "holds" with the same sign and |correlation| ≥ 0.03 in both halves; the count holding is reported
  against the count tested. Relative strength inside a group (D1: 5, 20, 60 bars; H4: 6, 30, 120
  bars; groups with at least 8 instruments): next-period return of the top third minus the bottom
  third by past return ÷ A, without costs. Median pairwise correlation inside each group by year.
  M5 and M15 lead-lag waits for those bars (not yet uploaded).

### 2b. Study A9: fixed definitions

Discovery data only, D-031 conventions, costs as the outcome library charges them. A weekend break
is a step of more than 30 hours between consecutive bars; an overnight break is over 6 and up to
30 hours (reported for share groups).

1. **What a break does to an open position.** For every break, the gap in A (ATR(20) of the last
   bar before it) signed by the position, for three kinds of position: long only (drift); with the
   trend (direction = sign of the return over the previous 20 bars, and separately 100 bars); a
   winning trend position (with the 100-bar trend and at least 2 A in profit against the price 32
   bars earlier). Mean, spread of outcomes, 1st and 5th percentile, share worse than −1 A and −2 A,
   by group, in both halves of discovery.
2. **What avoiding the break costs.** One extra exit and entry: spread of the last hour before
   the break, spread of the first hour after it, commission both ways, in A and in R for a 2 A stop.
3. **Whole trades, three ways of handling weekends.** Entries: yardstick Y1 (break of the 55-bar
   high or low) and random entries of the same count and direction mix (100 sets, seed logged);
   exit CH3 (2 A stop, 3 A chandelier, at most 256 bars); H1 cells of the long track and all H4
   cells. The entry list is the one produced by HOLD and is the same for all three:
   **HOLD** (nothing special); **FLAT** (still open at the last bar before a weekend break: closed
   at its close); **REENTER** (as FLAT, then reopened at the first bar after the break in the same
   direction with a new 2 A stop and the remaining bars, unless that open is beyond the old stop;
   R of the legs is added per signal). Reported per cell and variant: signals, share that met a
   weekend, mean R per signal, profit factor, win rate, worst signal, 1st percentile, share of legs
   worse than −1.2 R (stop jumped), and the paired difference to HOLD with a weekly t-statistic.
   The Y1 rows count toward N (3 per cell, family `weekend_structure`); they are reference rules
   and cannot become candidates.
4. **Spread as a share of risk.** From the tick spread table (last 40 days of ticks; 10 for
   shares): for each hour of the week the 25th, 50th, 75th, 90th and 99th percentile of the spread
   as a share of a 2 A stop on H1, H4 and D1 (cost in R of entering at that moment), by group and
   for EURUSD, XAUUSD, US500 and GER40 individually.

## 3. Discovery engine (counts toward N: every evaluated definition × instrument group)

1. **Feature library.** About 60 measurements of market state, each computed only from bars that
   are already closed (tested for look-ahead by recomputing on truncated data).
2. **Outcome library.** For every bar and direction, what would have happened under a small fixed
   set of exits (time exit, trailing stop, target), after costs, in units of risk.
3. **Search**, four ways, widest first:
   - *From the atlas:* mechanisms suggested by A1–A7, each written down with its reason before it is run.
   - *Condition mining:* systematic combinations of up to three state conditions, evaluated against
     the outcome library across all instrument groups. This is where the large numbers are.
   - *Machine learning:* tree-based classifiers for "is this a good moment", trained with
     walk-forward and purged cross-validation, used as a filter on signal quality.
   - *Structure search:* exits, pyramiding and position sizing on entries that already hold up.
4. **Guard rails before anything is called a candidate:** it must hold in both halves of discovery,
   in at least 60% of the instruments of its group, beat the yardsticks and random entries, and
   have a stated reason why it should work. Then it is frozen and sent once to confirmation
   (`PLAN.md` §3.3), where at most 30 candidates are ever run.

### 3a. Search stage 1: fixed definitions (written before the run; nothing here is tuned afterwards)

**Harness conventions (run log D-031, corrected by D-034).** H1 and H4: the history of an
instrument starts at the first calendar year in which its H1 series has at least 1,000 bars and
at least half of the steps between bars are exactly one hour. D1: it starts at the first calendar
year with at least 200 daily bars of which fewer than 5% have high = low. An instrument without
such a year inside discovery is left out and listed. "-24" copies of a share are left out when
the share itself is in the cell. H4 and D1 entries are charged the median spread of the first
hour, at or after the bar's open, whose median spread is at most twice the instrument's all-hours
median; H1 entries in an hour that fails this test are not taken. Commission as published
(`commission_published.csv`). Cells: track × group × timeframe with at least 5 affordable
instruments after these rules; H1 on the long track only, H4 and D1 on both.

**Inner split of discovery.** Part A ends on 2012-12-31 (long track) or 2019-12-31 (recent track)
when between 40% and 80% of the cell's bars lie before that date; otherwise at the end of the
month below which 60% of the cell's bars lie (hourly history of indices, commodities and shares
starts around 2016, so the fixed date would leave part A empty). Part B is the rest of discovery.
Definitions are ranked on A and checked once on B. Both parts are discovery data; passing B is
not confirmation.

**1a. Single-condition scan.** States: every feature of the feature library. Continuous features
are cut into three bins (low, middle, high) by their rank within the previous 2,000 bars of the
same instrument (no value before 500 bars exist); discrete features use their own values (hour of
day, weekday, flags, agreement counts, run lengths capped at 5). Each state × direction (long,
short) × exit (T8: 8 bars; T32: 32 bars; CH3: 3 A chandelier, at most 256 bars; all with a 2 A
initial stop) × cell is one definition and one count toward N. Statistic: mean R after costs over
all bars in the state, pooled over the cell; t-statistic of the weekly sum of R (robust to
overlapping events inside a week); share of instruments with a positive mean. The unconditional
mean R of the cell (all bars) is reported next to every condition.

**Survivor rule.** Part A: mean R > 0, weekly t ≥ 3.0, at least 300 events (100 on D1), positive
in at least 60% of instruments. And part B: mean R > 0, weekly t ≥ 2.0, positive in at least 60%
of instruments. The number of definitions expected to pass by chance alone (tested × 0.00135 for
A, × 0.023 of those for B) is reported beside the number that did.

**1b. Trade-level check.** Everything that passed part A (at most the 200 highest t per cell) is
re-run as real trades, one position at a time per instrument, against 500 sets of random entries,
on A and on B. Same definitions, not new variants.

**1c. Machine learning.** Per cell with at least 20,000 part-A events: gradient-boosted trees
(scikit-learn `HistGradientBoostingRegressor`, depth 3, learning rate 0.05, 300 rounds, at least
200 samples per leaf) trained on part A to predict the T32 outcome of a long and, separately, of a
short entry from all features (as causal ranks); the last 64 bars before the A/B boundary are
dropped from training. Judged once on part B: mean R of the top 10% and top 2% of predictions
(thresholds from part A). Two definitions per cell.

**Counting.** Every definition is one row in `reports/registry_mining_stage1.csv.gz`; one summary
row per run in `reports/registry.csv` carries the count. A survivor is not a candidate: it still
needs a stated reason, the comparison with yardsticks and random entries, stage 2 (combinations,
exits, position building) and the freeze before confirmation.

### 3b. Search stage 2: fixed definitions (written before the run)

**Why not more blind combinations.** Stage 1 (run P3-0020) tested 28,318 single conditions: none
survived on H1 or H4, and the 56 survivors on D1 are long positions in markets that rose anyway.
The boosted-tree models, which combine up to three conditions by themselves, found nothing on the
newer part in any of the 8 large cells. Mining pairs and triples blindly would multiply the same
noise. Stage 2 therefore tests a few mechanisms that the atlas points to, each with its reason,
plus two cheap checks.

**Conventions.** As §3a (D-034), with one correction (run log D-035): an hour passes the spread
test when its median spread is at most the larger of twice the instrument's all-hours median and
that median plus 2 points (the old test failed every non-zero hour of instruments whose median
is 0). Inner split A/B per cell as in §3a. No financing in the screening engine: anything that
holds up is re-run in the event simulator with financing.

**M1. Weekend-gap fade in forex.** Reason: one hour after the weekend reopen, price moved back
toward Friday's close over the next 32 hours, for gaps up and gaps down (P3-0022: −0.23 A and
−0.20 A for gaps above 0.5 A in majors and minors; the much larger move back measured from the
very first quote is a bid-price effect of the wide reopening spread and is not used); markets
here revert at this horizon (A3). Cells: H1 long-track `fx_major_minor` and `fx_cross`. Signal:
after a break of more than 30 hours, at the close of the first bar, gap = open of the second bar
− last close before the break, in A (ATR(20) at the last bar before the break). If |gap| > g,
enter against the gap at the open of the second bar (if that hour fails the spread test: the
next hour that passes within 3 bars, else no trade). Stop 2 A. Six definitions per cell:
g = 0.5 and 1.0, each with time exit after 8 bars, time exit after 32 bars, and target at
Friday's close with time exit after 32 bars. Reported by gap direction, by part A and B, with the
t-statistic of weekend sums, the share of instruments positive, and against the same entries
with random direction (1,000 sets). 12 definitions.

**M2. Turn of the month in shares, funds and indices.** Reason: A4 measured positive returns on
the first three trading days of a month and negative on the last three in recent-track shares,
in both halves of 2016–2021, which is usually put down to monthly investment flows; it has not
been checked on other instruments and years. D1 cells: long-track index, etf_us, share_us;
recent-track share_us, etf_us, share_au, share_uk, share_de, share_europe_other; and long-track
`fx_major_minor` as a placebo, where no such flow exists. Two definitions per cell: **long** at
the open of the first trading day of the month, exit at the close of the third; **short** at the
open of the third-last weekday of the month, exit at the close of the last (weekdays counted
from the calendar, so no look-ahead). Stop 2 A. Reported by part, with the t-statistic of monthly
sums and against random entry days with the same holding time (1,000 sets). 20 definitions.

**M3. One model across markets.** Stage 1c could only fit cells with 20,000 events. Here one
boosted-tree model per track, timeframe (H4, D1) and direction is trained on part A of all cells
of that track and timeframe together (features as ranks, the group as an extra input), same
settings as 1c, judged once on part B (top 10% and top 2%), overall and per group. 8 definitions.

**M4. Yardsticks under the corrected data rules.** Y1–Y4 rerun exactly as in batch 1 but with the
D-034 and D-035 conventions, as the reference line for stage 2. 4 definitions per cell.

**Counting.** Every definition is one row in `reports/registry_stage2.csv` (merged into
`reports/registry.csv` by the lead). Nothing here is a candidate; what holds in both parts, beats
the random benchmark and the yardsticks goes on to the event simulator with financing, then to
exits and position building, then to the freeze.

## 4. Reporting

Leaderboards show N, the discovery result, the confirmation result and the shrinkage between them.
Ideas that fail are listed with their numbers, not dropped silently.

## 5. Execution rules that every candidate inherits

Fixed 2026-12-03 from the phase-2 bench and owner question O-012, before any candidate exists.

1. No order is sent while the instrument's trade session is closed; it waits for the open.
2. At the reopen the bot re-checks the setup: if price has moved from the signal price by more than
   a set fraction of the planned stop distance, the entry is cancelled. The fraction is a declared
   parameter of the candidate, informed by study A8.
3. A wide spread and a gap are different things and are judged separately. A gap is a move of
   the price itself away from the signal price (rule 2). A wide spread is a temporary cost. The
   bot measures the spread at that moment as a share of the planned risk (spread ÷ stop distance)
   and against its own running record of the spread for that hour of the week, so a spread that is
   usual for the hour and small against the stop does not block a strong setup. Above a declared
   limit the order waits up to a declared time, then is cancelled. The limit and the waiting time
   are parameters of each candidate, chosen from simulations of the three choices (enter now at
   the wide spread, wait, skip) and informed by study A9; they are not fixed in advance.
4. Position size is computed from the actual entry price and stop, so risk per trade stays as planned.
5. Pending entry orders are cancelled before a session break and re-evaluated after it.
6. The simulator applies the same rules and fills stops jumped by a gap at the first available
   price, so gap losses are part of every result.
7. Holding over the weekend (keep, reduce or close before the break) is a declared choice of each
   candidate, made from study A9 and tested in simulation on discovery data; gap losses and the
   cost of closing and reopening are both part of the result.
