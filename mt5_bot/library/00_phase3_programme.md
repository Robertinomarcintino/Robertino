# Phase 3 programme — strategies derived from market behaviour

**Status: v1.33 — FROZEN 2026-12-04.** v1.1 added the descriptive study A8 (gaps). v1.2 added §3a (search stage 1) and §2a (atlas batch 2), written when both were started and before any of their results was read. v1.3 (owner instruction O-013) adds study A9 (§2b: holding over breaks, risk against reward; spread as a share of risk) and rewrites execution rules 3 and 7 in §5; no candidate exists and no A8 or stage-1 result had been read. v1.4 (run log D-034) corrects the history-start rule and the inner split of §3a after the gaps study found daily and 4-hour bars inside some hourly files; search stage 1 and study A9 had made only scratch smoke runs and no result of either had been read. v1.5 adds §3b (search stage 2), written after stage 1 (run P3-0020) and the follow-up description P3-0022 were read and before any stage-2 run. v1.6 (owner instruction O-014) adds §3c, the price-action setup library (stage 3), written before any stage-3 run. v1.7 (owner instruction O-015) adds §3d (level census, fixed) and §3e (work list of the further parts of stage 3, whose exact definitions are added here before each part runs). v1.8 (owner instruction O-016) adds the zone and volume part to §3d, written before any census result was read, and the data source for options levels in §3e. v1.9 adds §3f (indicator and pattern families) and §3g (position structures), the exact definitions of items 2 and 3 of the §3e work list, written after the stage-3 run P3-0028 and its diagnostics P3-0033 were read and before any run of either part. v1.10 adds §3h (combinations: agreement of setups and levels, and a context model), item 4 of the §3e work list, written after P3-0037 to P3-0039 and the level census were read and before any §3h run; no §3g result had been read. v1.11 adds two logged variants: the account-size variant of Q2 and Q3 in §3g (the module reported from scratch runs, without performance figures, that the minimum lot may block every first fill on forex at 10,000 USD; written before any Q2 or Q3 result was read) and H1b and H2b in §3h (agreement and context model without the standing-order families, written after run P3-0040 showed that the H1 count as specified is almost constant and that standing orders dominate the sample). v1.12 (owner instruction O-017: "you can just do the opposite") adds §3i, the mirror image of every setup, written after the runs up to P3-0043 were read and before any §3i run. Nothing else changed from v1.0, which was frozen before the first phase-3 run. Replaces the earlier draft
that planned to test 21 known strategy families (owner instruction O-008). Instrument groups are
fixed in `reports/universe_groups.csv` from the phase-1 inventory and cost map: a group is the
track plus the market class (`fx_major_minor`, `fx_cross`, `fx_exotic`, `index`, `commodity`,
`crypto`, `etf_us`, `share_us`, `share_uk`, `share_de`, `share_au`, `share_hk`,
`share_europe_other`). A group is tested on a timeframe only with at least 5 affordable
instruments there. Forwards and perpetual CFDs repeat a cash market and are not counted as
separate instruments. v1.13 (owner instruction O-018) adds §3j, the stop audit: what price did after a stop-out, and the same entries with wider stops or no stop; written before any of its results existed. v1.14 adds §3k, the M15 work (setup and indicator library on M15, opening-range breakout, fill-bar check), written after the M15 data was accepted (DT-006) and before any M15 result existed. v1.15 adds the broken-bar rule (run log D-046) to the harness conventions of §3a; it applies to every run started after it, and the cells it touches in earlier runs are rerun as new logged runs. v1.16 adds §3l: the reruns of the three cells touched by the broken-bar rule, the event-simulator units skipped for a missing metal conversion, and the corrected ladder stop X1c / X2c of Q3; written before any of their results existed. v1.17 (owner instruction O-020) adds §3m: the structure pyramid (adds after each break of structure with the stop of the whole position moved up first), time-window filters, and the zone-recovery hedge; written before any of their results existed. v1.18 (owner instruction O-022) adds §3n: the EMA cluster rejection setup S14 as the owner describes it and the context grades (A+, A, B, C) for five setups; written before any of their results existed. v1.19 adds §3o: five portfolio-level effects from the published literature (`library/01_literature_survey.md`), none of which the single-instrument tests above could see; written before any of their results existed. v1.20 adds clarifications to §3o (universes, pair positions, reverting jumps and roll gaps), decided before anything of §3o was built or run. v1.21 adds §3p (confirmed exhaustion with entry after the break and a target at the mean, owner instruction O-023), written before anything of it was built or run. v1.22 adds §3q (location map: where price sits, where it came from, where it is heading; owner instruction O-027) and §3r (named pairs; owner instruction O-028), both written before anything of them was built or run. v1.23 adds §3s (pairs only at extreme stretch) and §3t (gap map and gap rules), both from owner instruction O-032 and written before anything of them was built or run, and the two loader rules D-056 (unadjusted share price steps) and D-057 (reverting jumps, narrowed) in §3t's data note; the rules apply to every run started after the loader carries them, and cells of earlier runs that they touch are rerun as new logged runs. v1.24 adds §3u (the owner's strategy CZ-3.4 exactly as written, owner instruction O-033) and §3v (location map 2 with features taken from the owner's indicators, O-029 and O-031), both written before anything of them was built or run. v1.25 narrows the ratio set of loader rule D-056 to whole-number splits (run log D-060), before any run used the rule. v1.26 adds loader rule D-061 (an index move of 10% that no other index shares is a price-level error) and the gap-eligibility rule of §3t (D1 series whose open repeats the previous close show no gaps), both before any run of §3s or §3t. v1.27 clarifies D-061 (a corroborating move must lie between consecutive trading days; USDX is left out), before any run used it. v1.28 adds §3w (buying large gaps down: entry-time, spread and drift controls), a follow-up defined after the §3t results and before any run of it. v1.29 adds §3x (session gaps on 15-minute bars for commodities, metals, indices and forex; owner instruction O-036), written before anything of it was built or run. v1.30 adds §3y (impulsive run and the retrace to its origin, fade and retest on M15 and H1; owner instruction O-037), written before anything of it was built or run. v1.31 adds §3z (indices and commodities with the daily trend, entry on H1 or H4, held for hours to five days; the owner's strategy on the commodity and metal intraday cells; owner instruction O-038), written before anything of it was built or run and after the D1, H4 and H1 results of §3u (runs P3-0115 to P3-0117) had been read. v1.32 adds §3aa (working backward from large moves: what the chart showed before them, against a control, and a model fitted on the older data only; owner instruction O-039), written before anything of it was built or run. v1.33 adds §3ab (the pair tests of §3r and §3s rerun with financing as a percentage of price, after issue I-027), written before any such rerun.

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
(`commission_published.csv`). **Broken bars (D-046):** a bar with any price at or below zero is a broken bar (bad broker
ticks); on a timeframe the history of an instrument starts after its last broken bar inside the
loaded period; nothing is repaired or replaced. Cells: track × group × timeframe with at least 5 affordable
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

### 3c. Search stage 3: price-action setups (owner instruction O-014; written before the run)

**Why.** Stages 1 and 2 tested market *states* ("when the market looks like X, enter at the next
bar, stop 2 A, three fixed exits"). They did not test *setups*: sequences of events with an entry
at a level, a stop behind the structure and a target. The owner asked for exactly those: EMA
break and retest, fair value gaps, order blocks, liquidity sweeps, VWAP, exhaustion, gap fills,
support and resistance, trend following, and combinations. Each is given one mechanical reading
below (discretionary versions cannot be tested); every reading × filter × exit × cell counts
toward N.

**Common parts.** Discovery data, D-034 and D-035 rules, stage-1 cells and A/B boundaries.
A = ATR(20) at the signal bar. A *swing* high/low is the highest high / lowest low of 7 bars
(3 each side), known 3 bars later. Long side described; short is the mirror image. One position
or pending order per instrument and definition at a time. Structural stop with a floor of 0.5 A
(a closer stop is moved out to 0.5 A); a signal whose stop is more than 4 A away is skipped.
Limit orders fill when the ask (long) or bid (short) reaches the price; in the bar that fills a
limit order the stop counts if touched and the target does not; later, stop before target when
both are touched in one bar. Costs: spread by hour and published commission; no financing in
screening.

| # | Setup | Mechanical reading (long) |
|---|---|---|
| S1 | EMA break and retest | Close crosses above EMA50 by at least 0.25 A after at least 8 of the previous 10 closes were below it. Within the next 12 bars a bar dips to the EMA (low ≤ EMA + 0.1 A) and closes above it, with no close more than 0.25 A below the EMA in between. Enter at the next open. Stop: lowest low since the break − 0.25 A. |
| S2 | Fair value gap | Bar i: low[i] > high[i−2] by at least 0.3 A and bar i−1 has an up body of at least 1 A. Limit buy at low[i] (top of the gap) for 24 bars; cancelled by a close below high[i−2]. Stop: high[i−2] − 0.25 A. |
| S3 | Order block | First close above the latest swing high, with a rise of at least 2 A from the lowest low of the last 5 bars. The block is the last down-close bar among the 5 bars before. Limit buy at the block's high for 48 bars; cancelled by a close below its low. Stop: block low − 0.25 A. |
| S4 | Liquidity sweep (swing) | A bar trades below the latest swing low that is at least 10 bars old and unbroken, and closes back above it. Enter at the next open. Stop: that bar's low − 0.25 A. |
| S5 | Liquidity sweep (previous day) | As S4 with the previous server day's low (previous week's low on D1). |
| S6 | Sweep then fair value gap | After an S4 or S5 sweep, a bullish gap as in S2 (body at least 0.75 A) forms within 8 bars. Limit buy at the top of the gap for 24 bars. Stop: the sweep's low − 0.25 A. |
| S7 | VWAP reversion (H1) | VWAP from the first bar of the server day, weighted by tick volume (real volume does not exist for these markets). From the 6th bar of the day: close below VWAP − 2 standard deviations, with that distance at least 0.5 A. Enter at the next open. Stop: bar low − 1 A. Extra exit: target at the VWAP. |
| S8 | VWAP trend pullback (H1) | Every close of the day so far (at least 6 bars) above VWAP; first bar that touches VWAP and closes above it. Enter at the next open. Stop: bar low − 0.5 A. |
| S9 | Exhaustion | A bar with range ≥ 2 A and tick volume ≥ twice its 20-bar mean makes a 20-bar low after a fall of at least 3 A in 10 bars, and closes in its upper half. Enter at the next open. Stop: bar low − 0.25 A. |
| S10 | Session gap fill (H1; indices, funds, shares, commodities) | After a break of more than 6 hours, the open of the second bar is at least 1 A below the last close before the break. Enter there. Stop 1.5 A. Extra exit: target at that last close (the fill). The forex version was stage 2's M1. |
| S11 | Support bounce | A level = at least 3 swing points of the last 250 bars within 0.25 A of their mean, nearest below price. A bar dips to it (low between level − 0.5 A and level + 0.1 A) and closes above it in its upper half. Enter at the next open. Stop: the lower of level − 0.75 A and bar low − 0.25 A. |
| S12 | Resistance break and retest | First close more than 0.5 A above such a level after at least 10 closes below it; within 12 bars a bar dips to the level (low ≤ level + 0.1 A) and closes above it. Enter at the next open. Stop: retest low − 0.25 A. |
| S13 | Trend pullback | EMA20 above EMA50 and the higher-timeframe trend up (below); after at least 5 bars with lows above EMA20, a bar touches EMA20 and closes above it and above its open. Enter at the next open. Stop: bar low − 0.5 A. |

**Filters (the combinations).** None; **trend**: only in the direction of the higher-timeframe
trend (close above the EMA20 of bars 24 times longer, and that EMA rising); on H1 also
**trend + session**: entry between 09:00 and 18:59 server time. S6 is itself a combination.

**Exits.** E1: target 2 R, at most 64 bars. E2: target 3 R, stop to the entry price once a bar
closes 1 R in profit, at most 64 bars. E3: no target; the stop trails 0.25 A behind each new
swing low; at most 256 bars. S7 and S10 also get their natural target (at most 32 bars).

**Judging.** Per definition and cell, on trades: parts A and B, mean R, profit factor, win rate,
t of weekly sums, share of instruments positive, long and short separately. Survivor rule:
part A mean R > 0, t ≥ 3, at least 200 trades (60 on D1), positive in at least 60% of
instruments; part B mean R > 0, t ≥ 2, at least 60 trades (30 on D1), 60% of instruments. Every
part-A passer is compared with 500 sets of random entries that use the definition's own stop
distances and exit. The count expected by chance is reported. A survivor is re-run in the event
simulator with financing before anything else.

**Lower timeframes.** The same library is run on M15 (and M5 if useful) for forex, indices and
metals once the owner uploads those bars, with H1 as the trend timeframe; that run is logged as
its own part of stage 3 before it starts.

### 3d. Level census: how price behaves at levels (owner instruction O-015; descriptive, not counted)

**Question.** When price comes to a level that traders watch, does it bounce or break more often
than at an arbitrary line? A level type that does no better than an arbitrary line cannot carry a
trading rule, whatever the entry and exit.

**Levels** (each known from closed bars only; moving values taken at the previous bar's close):
1. EMA and SMA 9, 20, 50, 100, 200 of the timeframe; EMA and SMA 20, 50, 200 of bars 4 and 24
   times longer.
2. VWAP anchored at the day, the week and the month (tick volume); day VWAP ± 2 standard deviations.
3. Previous day's high, low, close; today's open; previous week's high, low, close; previous
   month's high and low; high and low of the Asian hours (00:00–08:59 server time, known from 09:00).
4. Round numbers: multiples of the largest of 1, 2, 5 × a power of ten that is at most twice the
   median daily ATR of the instrument.
5. Highest high and lowest low of the previous 20 and 55 bars.
6. Multi-touch levels: at least 3 swing points of the last 250 bars within 0.25 A of their mean;
   and the same where the swing points come from at least two timeframes (the timeframe, 4 times
   and 24 times longer).
7. Volume nodes: the price with the most tick volume in the previous day and in the previous
   5 days (bins of 0.25 daily ATR).
8. The midpoint of the current range between the last swing high and swing low of bars 24 times
   longer (the line between "premium" and "discount").
9. **Arbitrary lines for comparison:** every level above shifted by +1.37 A and by −1.37 A.

**Event.** A test from above: the previous close is more than 0.25 A above the level, the bar's
low comes within 0.1 A of it, and no test of that level in the 5 bars before (mirror image from
below). **Measured** over the next 12 and 48 bars: whether price first moves 1 A away from the
level (bounce) or 1 A through it (break; a bar that does both counts as a break); the share of
test bars that close back on the side they came from; the mean move away from the level in A.
Reported against the arbitrary lines, by level type, cell and timeframe (H1, H4, D1), with the
higher-timeframe trend and against it, and for the first and second half of each instrument's
history; the difference to the arbitrary lines with a block-bootstrap interval by week (labelled).

**Zones and volume (census part 2, owner instruction O-016; a separate logged run).** Price
rarely turns exactly on a line, so each level is also treated as a zone.
- *Zone width.* The test event with a zone half-width w of 0.1, 0.25 and 0.5 A: previous close
  more than w + 0.15 A above the level, low within the zone (≤ level + w). Bounce = price reaches
  the upper zone edge + 1 A before the lower zone edge − 1 A; otherwise as above, against the
  same arbitrary lines.
- *Overshoot.* For tests that end as a bounce within 48 bars (main definition): how far price
  went through the level before turning, in A: share with no penetration, median, 75th, 90th and
  95th percentile, per level type and for the arbitrary lines. This says how wide a zone must be
  to contain most turns.
- *Volume and rejection at the test.* Tests split by the tick volume of the test bar against the
  mean of the 20 bars before (below 1, 1 to 2, 2 or more) and by whether the test bar closes in
  the third of its range away from the level. Both are known only at the close of the test bar,
  so outcomes for these splits run from the open of the next bar; tests already decided inside
  the test bar are reported separately. Compared with arbitrary lines under the same split.

### 3e. Further parts of stage 3 (work list; exact definitions are written here before each runs)

1. **Level trades.** For level types that beat the arbitrary lines: rebound, break, and
   break-and-retest entries with structural stops and the stage-3 exits. Counted.
2. **Indicator and pattern families.** RSI (overbought / oversold turn, divergence), MACD (signal
   cross, zero cross, divergence), Bollinger bands, the Turtle rules (20- and 55-bar breakouts
   with their exits and adds), opening-range breakout (needs M15), candle patterns (engulfing,
   pin bar, inside-bar break), chart patterns from swings (double top / bottom, head and
   shoulders, flags). Counted.
3. **Position structures**, run in the event simulator on account equity with leverage 1:30,
   financing and margin stop-out: (a) two-sided entry with a stop on each side, the loser cut
   small and the winner left to run; (b) adding to winners (pyramiding) with a trailed stop;
   (c) scaling into "discount" and "premium" zones without a stop, exit on the return to the
   origin (EMA, VWAP, volume node, round number), with and without an account-level emergency
   exit. (c) is judged on floating drawdown, time under water, worst episode and stop-outs as
   well as profit, because it has no risk per trade. Counted.
4. **Combinations.** Agreement of several setups and levels at the same place and time; a model
   that scores each setup signal from its context. Counted.
5. **Options levels** (put wall, call wall, gamma flip; behaviour in positive and negative
   gamma): from the Unusual Whales API with the owner's key (stored through the secure credential
   form, never in chat or in the repository). First the census of §3d on those levels as zones,
   on whatever dated history the API provides; then trades. The production bot would reload the
   levels before each session.
6. **Lower timeframes.** Parts 1–4 on M15 (and M5) for forex, indices and metals after upload.

### 3f. Indicator and pattern families: fixed definitions (item 2 of §3e; written before the run)

**Common parts.** Everything of §3c applies unchanged: discovery data, cells and A/B boundaries of
stage 1, A = ATR(20) at the signal bar, swings (7 bars, known 3 bars later), long side described and
short the mirror image, one position or pending order per instrument and definition, structural stop
with the 0.5 A floor and the 4 A cap, fill rules, costs, the filters (none; trend; on H1 also
trend + session), the survivor rule and the random benchmark. Indicators: RSI with Wilder smoothing;
MACD = EMA12 − EMA26 of closes, signal = EMA9 of it, histogram = MACD − signal; Bollinger bands =
SMA20 ± 2 standard deviations of the last 20 closes. All values at the close of the signal bar.

**New order type.** A *stop entry* (buy stop at price P) fills when the ask reaches P; if a bar
opens beyond P it fills at that open. In the bar that fills it the protective stop counts if
touched and the target does not.

| # | Family | Mechanical reading (long) |
|---|---|---|
| I1 | RSI oversold turn | RSI(14) closes above 30 after at least one close below 30 in the previous 10 bars. Enter at the next open. Stop: lowest low of the last 10 bars − 0.25 A. |
| I2 | RSI divergence | Two consecutive swing lows 5 to 40 bars apart; the second is lower in price by at least 0.1 A; RSI(14) at the second is at least 3 points higher than at the first; RSI at the first is below 35. Signal when the second swing is known. Enter at the next open. Stop: second swing low − 0.25 A. |
| I3 | RSI(2) pullback in an up-trend | Close above SMA200 and RSI(2) below 10. Enter at the next open. Stop: bar low − 1 A. Extra exit: target at the SMA5 of the signal bar. |
| I4 | MACD signal cross | MACD crosses above its signal line while both are below zero. Enter at the next open. Stop: lowest low of the last 10 bars − 0.25 A. |
| I5 | MACD zero cross | MACD closes above zero after at least 10 closes below it. Enter at the next open. Stop: lowest low of the last 10 bars − 0.25 A. |
| I6 | MACD divergence | As I2 with the MACD histogram in place of RSI: histogram negative at both swing lows and higher at the second (no 35 condition, no 3-point condition). |
| I7 | Bollinger re-entry | A close below the lower band, then within 5 bars the first close back above the lower band. Enter at the next open. Stop: lowest low since the first close outside − 0.25 A. Extra exit: target at the SMA20 of the signal bar. |
| I8 | Bollinger squeeze breakout | Band width ÷ SMA20 was the lowest of the last 120 bars at some bar among the previous 5, and the bar closes above the upper band. Enter at the next open. Stop: SMA20 − 0.25 A. |
| I9 | Turtle 20 | While flat, a buy stop each bar at the highest high of the previous 20 bars. Stop: 2 A below the entry (A of the bar before the fill). Exit EC: the stop trails at the lowest low of the previous 10 bars whenever that is higher. No skip rule; adds belong to §3g. |
| I10 | Turtle 55 | As I9 with the previous 55 bars; exit EC with the previous 20 bars. |
| I11 | Engulfing | An up bar whose body covers the body of the previous down bar, body at least 0.75 A, and the lower of the two lows is the lowest low of 10 bars. Enter at the next open. Stop: that low − 0.25 A. |
| I12 | Pin bar | Range at least 1 A, lower wick at least two thirds of the range, low is the lowest low of 10 bars. Enter at the next open. Stop: bar low − 0.25 A. |
| I13 | Inside-bar break | A bar wholly inside the previous bar (the mother bar, range at least 1 A). For the next 3 bars: buy stop at the mother high and sell stop at the mother low; the first to fill cancels the other. Stop: the opposite end of the mother bar. |
| I14 | Double bottom | Two consecutive swing lows 10 to 60 bars apart and within 0.25 A of each other; the highest high between them (the neckline) is at least 2 A above the lower one. First close above the neckline within 20 bars of the second swing low becoming known. Enter at the next open. Stop: lower of the two lows − 0.25 A. Extra exit: target at neckline + (neckline − lower low). |
| I15 | Inverse head and shoulders | Three consecutive swing lows; the middle one is at least 0.5 A below both others; the outer two are within 1 A of each other; first to third at most 120 bars. Neckline = the higher of the two highest highs between them. First close above it within 20 bars of the third swing low becoming known. Enter at the next open. Stop: third swing low − 0.25 A. Extra exit: target at neckline + (neckline − middle low). |
| I16 | Flag | A rise of at least 4 A from the lowest low to the highest high within 8 bars (the pole), then 4 to 15 bars whose range is at most 40% of the pole and whose lows stay above the pole's midpoint; first close above the high of those bars. Enter at the next open. Stop: lowest low of those bars − 0.25 A. |

Opening-range breakout needs M15 bars and is defined when they arrive.

**Exits.** E1, E2, E3 of §3c for I1–I8 and I11–I16. I3 and I7 also EN (their target, at most 32
bars). I14 and I15 also EM (their measured-move target, at most 64 bars). I9 and I10: EC (their
channel trail, at most 256 bars) and E3.

**Judging.** As §3c, including the random benchmark with the definition's own stop distances and
the re-run of any survivor in the event simulator with financing. Every definition × cell counts
toward N.

### 3g. Position structures: fixed definitions (item 3 of §3e; written before the run)

**Why.** The owner trades with structures rather than single entries: a position on both sides
where the loser is cut small and the winner runs, adding to winners, and scaling into stretched
prices without a stop until price returns to its origin. A structure cannot create an edge from
entries that have none before costs, but it changes win rate, average win and loss, drawdown and
what the financing and the margin do, so it is tested as a whole.

**Common parts.** Event simulator (`sim/event_sim.py`), the authority: one account of 10,000 USD
per cell, hedging mode, leverage 1:30, real spread by hour, published commission, financing on
every night held, margin check and stop-out at a 50% margin level. Discovery data, D-034 and D-035
rules, stage-1 cells and A/B boundaries. A = ATR(20) of the timeframe at the previous bar's close;
Ad = ATR(20) of server days at the previous completed day. An **episode** runs from the first
fill until the instrument is flat (`PLAN.md` §2). R of an episode = its net result ÷ its planned
risk at the first fill. Portfolio open risk at most 4% (`PLAN.md` §2): a new episode that would
exceed it is skipped and counted.

**Q1. Two-sided entry (H1 cells).** At a trigger a long and a short of equal size are opened at
the open of the bar, each with a stop d from the trigger price and each risking 0.25% of equity
there (episode 0.5%). When one leg is stopped the other is the runner. If the second leg is also
stopped the episode ends with both losses.
- Triggers: TA the open of the 09:00 server bar; TB the open of the 16:00 server bar; TC the open
  of the bar after the high-low range of the last 12 bars is at most 1.5 A (not again while an
  episode is open or within 12 bars of the last TC trigger).
- d: 0.5 A and 1 A.
- Runner: R1 the stop trails 2 A behind the highest close since the trigger (lowest for a short),
  never moved against the position, at most 64 bars; R2 once the other leg is stopped the runner's
  stop goes to its entry price and a target is set 4 d from the entry, at most 64 bars.
- If neither leg is stopped within 24 bars both are closed at the next open.
- 12 definitions per cell.

**Q2. Adding to winners (H1, H4 and D1 cells).**
- Base entries: B1 = I9 (Turtle 20), B2 = I10 (Turtle 55), B3 = S13 (trend pullback, no filter).
- Adds: one more unit each time price has advanced g from the last fill (stop entry), g = 0.5 A
  and 1 A, up to 4 units. At each add the stops of all units move to 2 A below the newest fill.
- Exit: the channel trail of the base entry (previous 10 bars for B1 and B3, 20 for B2).
- Size: every unit risks 0.125% of equity at its own stop when it is opened.
- Compared with the same entry and exit without adds at 0.125% and at 0.5% risk.
- 12 definitions per cell (3 bases × 2 steps, and 3 bases × 2 sizes without adds).

**Q3. Scaling into stretched prices without a stop on each position (H1 cells).**
- Origin O (value at the previous bar's close): O1 EMA200 of H1; O2 the week's VWAP (tick
  volume); O3 the 5-day volume node of §3d; O4 SMA20 of server days.
- Ladder below the origin for longs (above for shorts, mirror image): buy limits at O − k × Ad,
  recomputed every bar, each rung filled at most once per episode. La: k = 1.5, 2.5, 3.5, 4.5.
  Lb: k = 2, 3, 4, 5. Equal units.
- Exit: everything is closed when price touches the origin (limit at O, recomputed every bar).
- Worst-case exit: X1 a stop for the whole ladder 2 Ad beyond the last rung, fixed at the first
  fill from that bar's origin and Ad; units sized so that the full ladder stopped there loses
  0.5% of equity. X2 = X1 plus closing everything at the next open once the episode is 240 bars
  old. X0a no worst-case exit at all (only the broker's margin stop-out), same unit size as X1.
  X0b as X0a with units five times larger.
- At most 8 episodes open at once on the account (the 4% rule); further first fills are skipped
  and counted. One episode per instrument at a time.
- 32 definitions per cell (4 origins × 2 ladders × 4 exits).
- X0a and X0b have no defined worst case, so under `PLAN.md` §2 ("Hard stop") they are analysed
  and reported but cannot become candidates; X1 and X2 can.

**Account-size variant of Q2 and Q3 (v1.11, written before any Q2 or Q3 result was read).**
With 0.5% of 10,000 USD spread over a wide ladder, or 0.125% per unit, the position can fall below
the broker's minimum of 0.01 lot, and the fill is then declined, not rounded up. Rule: in every
cell where, in the 10,000 USD run, at least 90% of the first fills of a definition are declined
for minimum volume, that definition is run again in that cell on an account of 100,000 USD, all
else equal, as its own logged definition (suffix `-100k`), counted toward N. R per episode does
not depend on the account size; the variant shows what the structure does where it can be
traded. A `-100k` survivor is not a candidate for a 10,000 USD account (`PLAN.md` §2, start
equity 10,000) and is reported as such.

**Judging.** Per definition and cell, on episodes: parts A and B, mean R, profit factor, win
rate, reward-to-risk, t of weekly sums, share of instruments positive; on the account: net
result, maximum drawdown of daily marked-to-market equity, longest time under water, worst
episode in % of equity, stop-outs, financing paid, episodes skipped by the 4% rule and by margin.
For Q3 also the share of episodes that end at the worst-case exit and the largest floating loss.
Survivor rule as §3c on episodes (part A: mean R > 0, t ≥ 3, at least 200 episodes, 60 on D1,
positive in at least 60% of instruments; part B: mean R > 0, t ≥ 2, at least 60 episodes, 30 on
D1, 60%). Every definition × cell counts toward N.

### 3h. Combinations: fixed definitions (item 4 of §3e; written before the run)

**Base signals.** Every signal of S1–S13 (§3c) and I1–I16 (§3f) with filter none, with its own
entry type, entry price and structural stop. Cells, A/B boundaries, costs, stop floor and cap,
fill rules and the one-position rule as §3c; the one-position rule applies per instrument and
definition across all base setups together (first signal wins; at the same bar the lower setup
number).

**H1. Agreement (confluence).** For each base signal, known at its signal bar:
- *agree* = the number of other setup families (S and I numbers) with a signal in the same
  direction on that instrument at the signal bar or in the 3 bars before it;
- *levels* = the number of level classes of §3d with a level within 0.25 A of the entry price on
  the protective side or at it (support for a long, resistance for a short). Classes: moving
  averages (family 1), VWAP (2), previous day / week / month and Asian range (3), round numbers
  (4), 20- and 55-bar extremes (5), multi-touch (6), volume nodes (7). At most 7.

| Rule | A base signal is traded when |
|---|---|
| C1 | agree ≥ 2 |
| C2 | agree ≥ 3 |
| C3 | levels ≥ 2 |
| C4 | agree ≥ 2 and levels ≥ 2 |

Each with filter none and trend, exits E1 and E3: 16 definitions per cell and timeframe. Judged by
the survivor rule and the random benchmark of §3c. For reading the result, the mean R of all base
signals by value of *agree* (0, 1, 2, 3+) and of *levels* (0, 1, 2, 3+) is reported at zero cost
and net.

**H1b. Agreement without the standing orders (v1.11, a new logged variant; written after run
P3-0040).** In H1 as specified, I9, I10 and I13 place orders at almost every bar, so *agree* is
almost never below 2, and the standing I9 pair holds the position slot so that I10–I16 never
trade. H1b repeats C1, C2 and C4 with I9, I10 and I13 removed from the base signals and from the
count (base = S1–S13, I1–I8, I11, I12, I14–I16); all else as H1. C3 does not use *agree* and is
not repeated, but its H1b counterpart with the reduced base is run as C3b so that the one-position
slot is comparable. 16 definitions per cell and timeframe, counted toward N.

**H2b (v1.11, same reason).** The H2 sample is likewise dominated by the standing orders of I9,
I10 and I13 (most of its rows). H2b repeats H2 exactly on the reduced base of H1b: same features
(*agree* counted on the reduced base), settings, seed, cuts, rules K1–K3 and judging. 3
definitions per cell and timeframe, counted toward N.

**H2. Context model.** Does anything known at the signal bar tell good signals from bad ones?
- Sample: every base signal, simulated alone (no one-position rule) with exit E1, net of costs;
  target = its R.
- Features, all known at the signal bar: setup number; side; with or against the
  higher-timeframe trend; hour and day of week (server); A as a percentile of the last 250 bars;
  stop distance in A; hourly median spread ÷ stop distance; (close − EMA200) ÷ A signed by side;
  position of the close in the range of the last 480 bars signed by side; return of the last 24
  bars ÷ A signed by side; RSI(14) signed by side (RSI − 50 for a long, 50 − RSI for a short);
  tick volume of the signal bar ÷ its 20-bar mean; bar range ÷ A; *agree*; *levels*; distance to
  the nearest round number ÷ A; asset class.
- Model: gradient-boosted trees (scikit-learn `HistGradientBoostingRegressor`, 200 trees,
  learning rate 0.05, depth 4, at least 200 samples per leaf, L2 1.0, seed 20261212). One model
  per timeframe on all cells together. Fitted on the first two thirds of part A by time (cut at
  the signal dates' two-thirds quantile); thresholds taken on the last third of part A; part B is
  touched once, with the fitted model and the fixed thresholds.
- Rules: trade base signals whose predicted R is K1 above the 90th percentile, K2 above the 75th
  percentile, K3 above zero (percentiles of the predictions on the last third of part A), with
  the one-position rule, exit E1. 3 definitions per cell and timeframe.
- Judging: last third of part A mean R > 0 with t ≥ 2, at least 100 trades (40 on D1); part B
  mean R > 0, t ≥ 2, at least 60 trades (30 on D1), positive in at least 60% of instruments.
  Reported: rank correlation between prediction and R in the last third of A and in B, mean R
  by prediction decile in B, the features' importance by permutation on the last third of A.

Every definition × cell counts toward N.

### 3i. Mirror trades: the opposite of every setup (owner instruction O-017; written before the run)

**Question.** The setups win 22–31% of the time with a target of two or three times the stop. If
their entries were systematically wrong, the opposite trade would win. The mirror trade tests
that directly.

**Definition.** For every signal of S1–S13 (§3c) and I1–I16 (§3f): the original trade with exit
E1 has an entry, a stop 1 R away and a target 2 R away. The mirror enters at the same moment on
the opposite side, with its stop where the original's target is and its target where the
original's stop is; at most 64 bars. So the mirror risks two units to win one, and its R is
measured on its own risk. An original market entry is mirrored by a market entry at the same
open; an original limit entry by a stop entry at the same price on the opposite side; an
original stop entry by a limit entry at the same price. The original's stop floor (0.5 A) and
cap (4 A) decide which signals exist, exactly as for the original. Spread and commission are
charged on the mirror like on any trade. One position per instrument and definition.

**Definitions.** Each setup with filter none and with the original's trend filter (so the mirror
then trades against the higher-timeframe trend); on H1 also the original's trend + session
filter. One exit (the mirror of E1). Cells, A/B boundaries, survivor rule and random benchmark
as §3c. Reported next to the original E1 definition, net and at zero cost, with win rate and
average win and loss. Every definition × cell counts toward N.

### 3j. Stop audit: stopped out and then right? (owner instruction O-018; written before the run)

**Question.** The owner asks whether the trades were right about direction and lost only because
the stops were set wrongly. That is testable: look at what price did after each stop-out, and
run the same entries with wider stops and with no stop.

**Base trades.** Every definition of §3i's list: S1–S13 (§3c) and I1–I16 (§3f) with exit E1
(stop 1 R, target 2 R, at most 64 bars), filters none and trend, on H1 also trend + session.
Same cells, A/B boundaries, costs and signal rules; the original stop floor (0.5 A) and cap
(4 A) decide which signals exist, so every variant trades exactly the same entries.

**Part 1: after the stop (descriptive, not counted).** For every base trade that ended at its
stop, price is followed from the stop-out to the end of the trade's own 64-bar window:
(a) share that then reached the original target ("stopped, then right");
(b) for those, the deepest point against the trade before the target was reached, in units of
the original stop distance (1.0 = the stop): shares within 1.25, 1.5, 2 and 3;
(c) for all base trades: the largest move in favour and the largest move against within the 64
bars, in R (medians and the 25th and 75th percentiles).
The same three statistics are computed for random entries: same instrument, same direction,
same stop distances in A, at moments drawn at random (20 sets, seed 20261218). A stopped random
trade also reaches "its target" later some of the time; only the difference from random says the
setups were right about direction. Reported per setup, timeframe and class, parts A and B, with
95% intervals from the 20 sets.

**Part 2: wider stops and no stop (counted).** Same entries; R is always measured on the
variant's own risk, so a wider stop means a smaller position.

| Variant | Stop distance | Target | Limit |
|---|---|---|---|
| P1.5, P2, P3 | 1.5, 2, 3 times the original | at the original target price (so 1.33 R, 1 R, 0.67 R) | 64 bars |
| R2, R3 | 2, 3 times the original | 2 R of the wider stop (4, 6 times the original stop distance) | 64 bars |
| N0 | none | at the original target price, else the close of bar 64 | 64 bars; R on the original stop distance |

N0 has no hard stop: it is analysed and counted, but cannot become a candidate (`PLAN.md` §2).
Fill rules as §3c (in the fill bar of a limit order the stop counts if touched; stop before
target inside one bar). Reported next to the base E1 definition: win rate, average win and
loss, mean R net and at zero cost, worst single trade in R (N0). Survivor rule and random
benchmark for part-A passers as §3c. Every variant × definition × cell counts toward N.

### 3k. M15: library, opening range, fill-bar check (written before the run)

**Data rule.** The M15 history of an instrument starts at the first calendar year with at least
4,000 M15 bars of which at least half of the steps are exactly 900 seconds (DT-006). Discovery
data only. Universe: instruments within the 15% cost rule on M15 (`reports/cost_map_m15.csv`)
that have M15 history in discovery. Cells need at least 5 such instruments: expected
`long:fx_major_minor` (9), `long:fx_cross` (5), `long:index` (5); others are listed, not run.
An entry in an hour that fails the D-035 spread test is not taken. A = ATR(20) of M15 bars.
Part A / part B: the rule of §3a applied to the cell's M15 bars. Costs as §3c; no financing in
screening (I-018).

**Part 1: the library on M15 (counted).** S1–S13 (§3c) and I1–I16 (§3f) exactly as written, on
M15 bars. Higher-timeframe trend: close above the EMA20 of H1 bars and that EMA rising (H1 bars
completed before the signal bar). Filters none, trend, trend + session (09:00–18:59 server
time). Exits as written (E1–E3 for S, the family exits for I; bar counts unchanged, so 64 bars
are 16 hours). "Previous day" and daily levels use server days.

**Part 2: opening-range breakout (counted).** Session start T: 10:00 server time (London and
European cash open) and 16:30 (New York cash open). Forex cells: both; index cell: 16:30 for
NAS100, US30, US2000, 10:00 for FRA40; an index whose cash open moves against server time
(HK50) is left out of part 2 and listed. Opening range = high and low of the first N bars from
T, N = 2 (30 minutes) or 4 (60 minutes). No range-size filter. Two readings:
- *Breakout*: buy stop at range high + 0.1 A, sell stop at range low − 0.1 A, placed at the
  close of the range, valid for 16 bars, the first to fill cancels the other. Stop: the other
  side of the range (floor 0.5 A; skipped when more than 4 A away).
- *Failed breakout* (fakeout): within 16 bars after the range, a bar closes above the range
  high and one of the next 4 bars closes back inside the range: sell at the next open. Stop:
  highest high since the range ended + 0.25 A (floor 0.5 A, cap 4 A). Long side mirrored.
Exits: E1 (target 2 R, at most 64 bars) and ED (no target; closed at the open of the 22:45
server-time bar of the same day). Filters none and trend (as part 1). Long and short separately.
One trade per instrument, session and day. In the bar that fills a stop entry the protective
stop counts if touched (conservative, as §3f).

**Part 3: fill-bar check (descriptive, not counted).** Run P3-0039 found that the loss of the
breakout families on H1 comes mostly from the rule that the stop counts in the bar that fills a
stop entry. M15 bars can show what happened inside that hour. For I9, I10 and I13 on H1, on the
M15 universe: the fill hour is stepped through its four M15 bars (the conservative rule applied
only inside the M15 bar that fills). Reported: share of fill-hour stop-outs that remain, and
mean R at zero cost and net under the H1 rule and under the M15-resolved rule, parts A and B.
If the M15-resolved result is positive, the M15-resolved definition is a new logged variant
with its own count before anything else is done with it.

**Judging.** Survivor rule, chance expectation and random benchmark as §3c (D1 thresholds do
not apply). Every definition × cell of parts 1 and 2 counts toward N.

### 3l. Reruns and one corrected variant (written before the runs)

**Broken-bar reruns (I-022).** The cells D1 `long:fx_major_minor`, D1 `recent:share_us` and H4
`recent:share_us` are run again under rule D-046 for every counted stage that used them: search
stages 1 and 2 (§3a, §3b), setups (§3c), indicator families (§3f), combinations (§3h, variants a
and b), mirror trades (§3i) and adding to winners (§3g Q2). Definitions, boundaries, costs and
rules unchanged; only the loader rule differs. Each rerun is a new logged run, its definitions
are counted toward N again (a changed data rule is a new variant), and it is reported next to
the published figures of the same cells: tested, passed part A, survivors, and pooled mean R.
The published runs stay in the log; for these three cells the rerun figures replace them.

**Metals in the event simulator (I-021).** Instruments quoted in USD whose base is a metal
(XAU, XAG, XPT, XPD) need no conversion series: profit and loss are in USD and margin is taken
from the instrument's own price. With that added (nothing else changed, earlier results
reproduced by test), the Q2 units skipped for "no USD pair is defined" are run as written in
§3g, as a new logged run with its own count.

**Corrected ladder stop for Q3 (X1c, X2c).** In X1 / X2 the rungs follow the moving origin while
the stop is fixed at the first fill, so a stopped episode can lose more than the planned 1 R
(P3-0046, lead note). X1c: at the first fill the whole ladder is frozen: the remaining rungs
stay at the prices computed from the origin and Ad of the first-fill bar, the stop stays 2 Ad
beyond the last rung, sizing as X1 (the full ladder stopped loses 0.5% of equity). The target
still follows the origin each bar, as in X1. X2c = X1c with the 240-bar limit of X2. Run for all
origins and ladders on the three H1 cells at 10,000 USD and, by the account-size rule of v1.11,
at 100,000 USD where at least 90% of first fills are declined for minimum volume. Counted.

### 3m. Structure pyramid, time windows, recovery hedge (owner instruction O-020; written before the run)

**Why.** Q2 (§3g) added units every 0.5 or 1 A with the stop 2 A behind the newest fill and no
break-even step, so a pyramid could still end at a loss. The owner describes a different
structure: add only after a break of structure, with the stop of the whole position first moved
behind the new swing so that the enlarged position cannot end negative. That is tested here as
written, together with entries limited to time windows and a recovery hedge.

**Q5. Structure pyramid (event simulator as §3g: 10,000 USD, 1:30, financing, hedging account;
cells and A/B boundaries of Q2; counted).** Long side described; short is the mirror.
- *Swings*: §3c (7 bars, known 3 bars later). A *break of structure* (BOS) is a close above the
  latest known swing high that has not been broken before.
- *Bases*: B3 (trend pullback S13, as Q2); B4: a BOS in the direction of the higher-timeframe
  trend (§3c trend filter), entry at the next open; B1 (20-bar breakout I9, stop entry as Q2).
  Initial stop: B3 as S13; B4 and B1: latest known swing low − 0.25 A; floor 0.5 A, signal
  skipped when the stop is more than 4 A away. First unit sized at 0.5% of equity (R = this
  risk).
- *Break-even step* (BE on / off): once a bar closes at least 1 R in profit, the stop moves to
  the first fill price.
- *Trail*: after every newly known swing low above the current stop, the stop of all units
  moves to that swing low − 0.25 A; never loosened. No target. At most 256 bars from the first
  fill.
- *Adds*: at each BOS that occurs after the last fill, one unit is added at the next open, at
  most 3 adds. First the stop of all units is moved to the latest known swing low − 0.25 A (if
  higher than the current stop). Sizing of the add: **safe**: the largest volume, not above the
  first unit's, such that the whole position closed at the new stop gives at least zero before
  costs; no add if that is below the minimum volume. **equal**: the first unit's volume; the
  engine's 0.5% episode cap and 4% portfolio cap decide whether it fills.
- *Reference*: the same entry, break-even step and trail without adds.
Definitions: 3 bases × BE on / off × (safe, equal, no adds) = 18 per cell and timeframe.
Reported per definition: episodes, win rate, average win and loss, mean R (parts A and B),
share of episodes that received at least one add, mean R of those episodes and of the others,
share of episodes with adds that still ended at a loss (and why: gap, costs, cap), account
result, maximum drawdown. Survivor rule as §3c on episodes. Account-size variant as v1.11.

**Q6. Time windows (screening kernels; counted).** S1–S13 and I1–I16 with all their exits, filter
none and trend, on the H1 cells (§3c) and the M15 cells (§3k), entries allowed only when the
signal bar opens inside a window. Windows in UTC, converted from server time (UTC+3 while the
United States is on summer time, UTC+2 otherwise): W1 13:00–17:59 (the hours in which the owner
enters most of his trades, OT-001; New York morning), W2 07:00–09:59 (London morning),
W3 00:00–05:59 (Asia). Judging as §3c. The stage-1 scan already tested each single hour of the
day as a state with fixed exits; this tests the setups inside windows.

**Q7. Recovery hedge (event simulator as Q5; H1 cells; counted).** Trigger: B3 or B4 (long
described). Zone z = 1 A or 2 A (A at the trigger), target distance T = 2 z. Leg 1: buy 1 unit
at the entry E, target E + T. If price falls to E − z: leg 2, sell 2 units, target E − z − T.
If price then returns to E: leg 3, buy 4 units, target E + T; leg 4 (where allowed): sell 8
units at E − z, target E − z − T. Legs are stop orders placed in advance. When either target is
reached, every leg is closed. Maximum legs L = 2, 3 or 4; after the last allowed leg, the
opposite target level is the hard stop of the whole basket. The unit is sized so that this
worst case loses 0.5% of equity at the trigger (R). At most 256 bars, then everything is closed
at the next open. One basket per instrument. Definitions: 2 triggers × 2 zones × 3 leg limits
= 12 per H1 cell. Reported as Q5 plus: share of baskets ending at each leg count, at the hard
stop, by time; spread and financing paid as a share of gross result; largest margin used.
A basket has a hard, bounded loss, so it is not excluded by `PLAN.md` §2.

### 3n. Context setups and grades (owner instruction O-022; written before the run)

**Why.** The owner's point: a setup is not a line touch but a line touch in a context, and the
context decides whether there is a trade (his example: EMA50 and EMA200 flat and together with
price, higher timeframe bearish, price slightly below the lines, retest, rejection, short).
§3h tested agreement between signals and a statistical context model; it did not test a
checklist of context conditions around one setup, graded the way a trader grades A+ and B
setups. That is tested here.

**S14. EMA cluster rejection** (short side described; long is the mirror). A = ATR(20).
- *Flat cluster*: |EMA50 − EMA200| ≤ 0.5 A; |EMA50 − EMA50 of 20 bars ago| ≤ 0.5 A;
  |EMA200 − EMA200 of 20 bars ago| ≤ 0.25 A.
- *Price with the lines, now just below*: at least 10 of the previous 20 closes within 1.5 A of
  EMA50; the previous 3 closes below both EMAs.
- *Retest and rejection*: the bar's high reaches the cluster (high ≥ the lower EMA − 0.1 A),
  does not exceed the upper EMA by more than 0.5 A, and the bar closes below both EMAs and in
  its lower half.
- Entry at the next open. Stop: that bar's high + 0.25 A (floor 0.5 A; skipped above 4 A).
  Exits E1, E2, E3 (§3c).

**Context conditions** (for a long; mirrored for a short), each true or false at the signal bar:
K1 higher-timeframe trend in the trade direction (§3c; on M15 the H1 trend of §3k);
K2 tick volume of the signal bar at least 1.5 times its 20-bar mean;
K3 liquidity taken first: within the previous 10 bars a bar traded below a swing low at least
10 bars old and closed back above it;
K4 the signal bar opens between 07:00 and 17:59 UTC (server-time conversion of §3m Q6);
K5 room: the nearest opposing level (previous server day's high or the latest known swing high,
whichever is nearer above the entry reference, the signal bar's close) is at least 2 R away;
K6 the market is moving: A is at or above its 100-bar median.

**Grades.** g = number of true conditions. C: g ≤ 2; B: g = 3; A: g = 4; A+: g ≥ 5. Bases: S14,
S1 (EMA break and retest), S4 (liquidity sweep), S11 (support bounce), S13 (trend pullback),
each without its own filter. Definitions: base × grade (C, B, A, A+) × exit (E1, E2, E3) × cell;
cells of §3c on H1, H4, D1 and of §3k on M15 (S14 itself is also run ungraded: 3 more
definitions per cell). Judging, chance expectation and random benchmark as §3c. Reported: for
each base the trade count and mean R net and at zero cost by grade and by each single
condition (true against false), parts A and B, so that it is visible whether more context means
a better trade. Every definition × cell counts toward N.

### 3o. Portfolio-level effects from the literature (written before the run)

**Why.** Everything above trades one instrument at a time from its own chart. The published
effects with the best evidence are of another kind: positions in many instruments at once,
ranked against each other or all following their own slow trend, rebalanced on a calendar.
The survey (`library/01_literature_survey.md`) could not open its sources from this
environment; the parameters below are the standard ones of the named papers as the lead knows
them, fixed here before any run and not tuned. They are tests of this project, not
replications.

**Common rules.** Event simulator (10,000 USD, 1:30, spread, commission, financing every
night, margin check, stop-out; account-size variant of v1.11 where at least 90% of orders are
declined for minimum volume). D1 bars unless stated; discovery data; loader rules on. Ad =
ATR(20) of daily bars. *Sizing*: a position is sized so that a move of 5 Ad against it loses
min(0.5%, 4% / number of instruments in the universe) of equity at the time of the order.
*Stop variants*: H5: a hard stop 5 Ad from the fill, no re-entry before the next rebalance;
H0: no stop (analysed and counted, cannot become a candidate, `PLAN.md` §2). One instrument per
underlying ("-24" copies, forwards and perpetuals left out). Rebalance orders are market
orders at the open of the first bar of the period.
*Judging* on the account's weekly returns in percent of equity: part A (weeks before the
universe's §3a boundary) mean > 0, weekly t ≥ 3, at least 100 weeks, and at least 60% of
instruments with a positive total result; part B mean > 0, t ≥ 2, 60% of instruments. Reported
too: return per year, maximum drawdown, share of the gross result paid in spread, commission
and financing, turnover, and the same account at zero cost (not counted).

**L1. Time-series momentum** (Moskowitz, Ooi, Pedersen 2012). Universes: D1 `long:fx_major_minor`,
`long:fx_cross`, `long:index`, `long:commodity`, and all long-track D1 instruments together.
On the first trading day of each month every instrument gets a position in the direction of
its own return over the past k = 21, 63 or 252 daily bars (long if positive, short if
negative), held for the month. 3 look-backs × 2 stop variants × 5 universes.

**L2. Currency cross-sectional momentum** (Menkhoff, Sarno, Schmeling, Schrimpf 2012). Universe:
every long-track forex pair with USD as one leg, expressed as the foreign currency against the
dollar. Each month the currencies are ranked by their return over the past k = 21, 63 or 252
bars; the top third is bought and the bottom third sold against the dollar, held for the
month. 3 look-backs × 2 stop variants.

**L3. Intraday momentum in indices** (Gao, Han, Li, Zhou 2018). M15 bars; index M15 cell of §3k
without HK50. US indices: session 16:30–23:00 server time; FRA40: 10:00–18:30. P1: the sign of
the return from the previous session's last close to the end of the first half hour gives the
direction of a position opened at the start of the last half hour and closed at the session's
end. P2: taken only when the return of the half hour before the last agrees in sign. Stop
variants here: a hard stop 2 A (M15 ATR) from the fill, or none. Sized at 0.5% for the 2 A
distance. 2 predictors × 2 stop variants.

**L4. Short-term reversal in shares** (Jegadeesh 1990; Lehmann 1990; Nagel 2012). Universes: D1
`long:share_us` and `recent:share_us`. Each period the shares are ranked by their return over
the formation window; the bottom tenth is bought and the top tenth sold, equal risk, held for
the holding window: (5 bars, 5 bars) from the first trading day of each week, or (1 bar, 1
bar) every day. Conditioning: always, or only when the 20-day standard deviation of the
universe's equal-weighted daily return is above its 250-day median. 2 windows × 2 conditions
× 2 stop variants × 2 universes.

**L5. Pairs** (Gatev, Goetzmann, Rouwenhorst 2006). Universes: D1 `long:fx_major_minor`,
`long:fx_cross`, `long:index`, `long:commodity`, `long:share_us`, `recent:share_us`. Periods
of 125 bars, each preceded by a formation window of 250 bars: prices are normalised to 1 at
the start of the formation window; the pairs with the smallest sum of squared differences are
chosen (20 pairs; 5 where the universe has fewer than 30 instruments). In the trading period
a pair is opened when its normalised difference exceeds 2 formation standard deviations
(the higher is sold, the lower bought, equal risk) and closed when the difference crosses
zero or the period ends. Stop variants: the pair is closed for good in that period when the
difference reaches 4 standard deviations, or no stop. 2 stop variants × 6 universes.

**Clarifications (v1.20, decided before any build or run of §3o).**
- *Universes*: one instrument per underlying means, for metals, the USD-quoted one only
  (XAUUSD, XAGUSD, XPTUSD); the dollar index USDX is not an equity index and is left out of
  `index`. The instrument list of every universe is written to a table before the first run
  and not changed afterwards. N in the sizing rule is the number of instruments of the
  universe that have a valid signal at that rebalance.
- *Reverting jumps (D-051)*: on D1, for forex, index and commodity instruments, a close-to-close
  move of at least 10% that is reversed by at least half on the next bar is a price-level error
  (seen in JPN225 in 2007 and FRA40 in March 2009); the instrument's history starts after its
  last such bar. Nothing is repaired.
- *Roll gaps*: an instrument whose daily series shows contract-roll gaps that a CFD holder does
  not earn (Soybeans: first trading day of July 2013 and 2014) is left out of L1 and L5 and
  listed.
- *L5*: a universe with fewer than 10 instruments is not run. Each pair holds its own two
  positions (hedging account); an instrument may be in several pairs. Each leg is sized so that
  5 Ad against it loses min(0.5%, 4% / (2 × number of pairs)) of equity.
- *Order of work*: L1 and L2 first, then L4, L5, L3; each effect is its own logged run.

Every definition × universe counts toward N.

### 3p. Confirmed exhaustion, entry after the break, target at the mean (owner instruction O-023; written before the run)

**Why.** The owner asked for the exhaustion idea in its full form: price is stretched far from
its mean, an exhaustion candle prints, the candle is *confirmed*, the entry comes only *after
the break* in the new direction, and the trade aims back at the mean. S9 (§3c) tested only the
first half: it entered at the next open after a climax bar, with no confirmation, no break and
no target at the mean. Reading (`library/02_exhaustion_reading.md`): published studies report
reversals after large moves in index and currency futures that shrink or vanish after the
spread; trader sources agree that the candle alone is weak and that a test or a break is
needed, but none publishes tested figures. So it is tested here, with and without each part,
so that it is visible which part (stretch, candle, confirmation, break, retest) carries
anything.

**S15** (long side described; short is the mirror). A = ATR(20) at bar X. Mean = EMA20 of closes.
- *Stretch*: EMA20 at X minus the low of X is at least k A; **D2**: k = 2, **D3**: k = 3.
- *Exhaustion candle X*: range at least 1.5 A; its low is the lowest low of the last 20 bars
  (X included); it closes in the upper half of its range. Volume variant **V0**: no volume
  condition; **V1**: tick volume of X at least 2 times the mean of the previous 20 bars.
- *Entry variants*:
  **N0** no confirmation (for comparison): next open after X.
  **N1** break: buy stop at the high of X + 0.1 A, valid on the 3 bars after X; it is cancelled
  once a bar has traded below the low of X (a bar that reaches the entry price fills the order
  unless an *earlier* bar traded below the low of X).
  **N2** confirmed break: one of the 3 bars after X closes above the high of X + 0.1 A, and no
  bar since X (that bar included) has traded below the low of X; enter at the next open.
  **N3** confirmed break and retest: after the N2 confirmation bar, limit buy at the high of X
  for 6 bars; cancelled by a trade below the low of X.
- *Stop*: low of X − 0.25 A; floor 0.5 A; a signal whose stop is more than 4 A from the entry
  reference is skipped (entry reference: the order price for N1 and N3, the close of the signal
  bar for N0 and N2).
- *Exits*: **TM** target at the mean: the EMA20 value of the last closed bar before the entry
  (a fixed price), at most 32 bars; the signal is skipped when that target is less than 0.5 R
  above the entry reference. **E1, E2, E3** of §3c.
- *Filters*: none; **trend** (higher-timeframe trend in the trade direction, §3c; on M15 the H1
  trend of §3k).
- *Fills*: stop-entry orders fill at the order price, or at the bar's open when the bar opens
  beyond it, plus the spread of the cost model. Limit orders as §3c. In the bar that fills an
  entry order the protective stop counts if touched and the target does not; later, stop
  before target when both are touched in one bar.

Definitions: stretch (2) × volume (2) × entry (4) × exit (4) × filter (2) = 128 per cell; cells
of §3c on H1, H4, D1 and of §3k on M15. Every definition × cell counts toward N. Judging,
chance expectation and random benchmark as §3c.

**Descriptive part (not counted, no trading rule).** For every candle X (D2, V0, both sides) and,
as the comparison, for every bar that has the same stretch and 20-bar extreme but is *not* an
exhaustion candle (range below 1.5 A or close in the wrong half): the share whose extreme holds
for 3 and for 32 bars, the share that reaches the mean within 32 bars before the extreme
breaks, and the share of X candles that get the N2 confirmation; parts A and B, by cell.

**Reported.** Per entry variant: trade count, win rate, average win and loss, mean R net and at
zero cost, parts A and B, so that N0 against N1 against N2 against N3 shows what confirmation,
break and retest add; the same for D2 against D3, V0 against V1, and with against without the
trend filter; the descriptive tables above.

### 3q. Location map: where price sits, where it came from, where it is heading (owner instruction O-027; written before the run)

**Why.** The owner's point: a setup is only a trade in the right place on the chart. §3n graded
setups by six yes/no conditions and §3d counted bounces at levels; neither described *where on
the higher-timeframe chart* a signal sits, what move led to it and what lies ahead. S15 (§3p)
showed that an exhaustion candle carries information before costs but not which candles are
worth trading. This section builds the map and looks, on the older period only, at whether
location separates good signals from bad ones. It defines no trading rule and is not counted.

**Common parts.** Signal timeframes H1, H4, D1; the higher timeframe (HTF) is D1 for H1 and H4,
and W1 (D1 bars resampled to server weeks) for D1. Every HTF value is taken from HTF bars
completed before the signal bar opens; every signal-timeframe value from bars up to and
including the signal bar. A = ATR(20) of the signal timeframe at the signal bar. Described for
a long signal; a short signal uses the mirror image. Cells, data rules and A/B boundaries as §3c.

**Map features (each a class, known at the signal bar).**
- **P, position in the HTF range.** Range = lowest low to highest high of the last 60 completed
  HTF bars; p = (signal close − low) / (high − low). Classes P1 p < 0.2, P2 0.2–0.4, P3 0.4–0.6,
  P4 0.6–0.8, P5 ≥ 0.8. For a long, P1 is "at the bottom", P5 "at the top".
- **T, HTF structure.** HTF swings = highest high / lowest low of 5 HTF bars (2 each side),
  known 2 HTF bars later. From the last two known swing highs and the last two known swing
  lows: UP (both higher), DOWN (both lower), RANGE (anything else). For a long signal the
  classes are WITH (UP), AGAINST (DOWN), RANGE.
- **L, level at the signal.** Support levels: previous HTF bar's low; the low of the HTF bar
  before it; the last two known HTF swing lows; the low of the 60-bar HTF range. Classes: SWEEP
  (the signal bar or one of the 3 bars before it traded below at least one of them and the
  signal bar closes above it); TOUCH (not SWEEP, and the lowest low of those 4 bars is within
  0.5 A above one of them); NONE.
- **C, where it came from.** Fall = (highest high of the last 20 signal bars − lowest low of
  the last 4) / A: C1 < 3, C2 3–6, C3 ≥ 6. Pushes = number of consecutive lower swing lows
  (signal-timeframe swings of §3c) ending at the latest known swing low: U1 one, U2 two,
  U3 three or more.
- **H, where it is heading.** Opposing levels: previous HTF bar's high; the last two known HTF
  swing highs; the high of the 60-bar HTF range; only those above the signal close count. Room
  = distance from the signal close to the nearest of them, in A: H1 < 2, H2 2–5, H3 ≥ 5 or none.

**Signals placed on the map** (their trades are recomputed with the logged code of §3p and §3n,
part A only): S15 with D2, V0, no filter, entries N0, N2 and N3, exits E1 and TM; S14 ungraded,
S4 and S11, exit E1. For S15 the signal bar is the candle X for all entries.

**Reported, part A only (part B is not computed in this section).** Per base and timeframe,
for each class of each feature and for the pairs P×T, P×L and T×L: number of trades, win rate,
mean R at zero cost and net, t of weekly sums, share of cells with a positive mean; for S15
also the descriptive rates of §3p (extreme holds 3 and 32 bars, mean reached first). As a
control, for every bar of the cell (no signal) in each class: the mean signed move over the
next 32 bars in A, so that it is visible whether a location is directional by itself.

**Selection rule for the test that follows (fixed now).** A class (or pair of classes) of a base
qualifies only if, in part A at zero cost, its mean R is positive with weekly t ≥ 2 in at least
two of the three timeframes, with at least 300 trades in each of those, and positive in at least
60% of the cells that have 50 or more trades. At most the five qualifying classes with the
highest t per base are taken. The counted test (written into this programme before it runs)
then trades the base only in those classes, is judged on parts A and B by the §3c survivor
rule with costs, and counts toward N together with the number of classes looked at here, which
is reported next to it.

### 3r. Named pairs: two related markets on one account (owner instruction O-028; written before the run)

**Why.** §3o L5 chose pairs mechanically by how closely prices tracked each other. The owner
means the classical form: two markets with an economic link (Coca-Cola and PepsiCo, gold and
silver, Brent and WTI), sell the one that has run ahead, buy the one that lags, close when the
gap closes. The reading (`reports/Trading setups context and arbitrage.md`) says the published
profit of pairs trading has shrunk for decades and that a stable statistical relation does not
guarantee profit after costs; whether it holds on these instruments with two legs of CFD costs
is tested here.

**Pairs (fixed list).** Metals: XAUUSD–XAGUSD, XPTUSD–XPDUSD, XAUUSD–XPTUSD. Energy:
SpotBrent–SpotCrude. Indices: US500–NAS100, US500–US30, US500–US2000, GER40–EUSTX50,
GER40–FRA40, UK100–EUSTX50. Shares (run only after the share price-jump rule of I-025 exists;
listed now): KO.US–PEP.US, V.US–MA.US, XOM.US–CVX.US, HD.US–LOW.US, JPM.US–BAC.US,
GOOG.US–GOOGL.US. D1 bars, common days only; D-046 and D-051 apply.

**Spread and signal.** s = ln(price 1) − ln(price 2). z = (s − mean of the previous n values) /
(their standard deviation), n = 60 and n = 120; the current bar is not in the window.

**Part 1, descriptive (part A only, not counted).** Each time |z| closes beyond 2 after having
been inside 2: does z return to 0 before it reaches 4, within 60 bars; how many bars it takes;
the gross result in % of the two-leg notional; and the two-leg cost of that holding (spread and
commission on both legs, financing on both legs for the days held, today's rates: I-023).

**Part 2, counted.** Open at the close when |z| crosses beyond 2 (sell the higher leg, buy the
lower, equal notional); close when z crosses 0, or at |z| ≥ 4 (stop: the relation has broken),
or after 60 bars. No new opening for that pair until z has been inside 1. Sizing: a move of z
from 2 to 4 loses 0.5% of equity (the spread's standard deviation of the window sets the
notional). Account simulation at 10,000 USD with spread, commission and financing on both
legs. Definitions: n (60, 120) × group (metals, energy, indices; shares later) and × all groups
together = 8 now, counted toward N. Judged on weekly account returns, parts A and B, by the
§3o rule. Reported per pair as well. Not modelled, stated with the result: dividends charged
on short share CFDs, and changes of financing rates over time.

### 3s. Pairs only at extreme stretch (owner instruction O-032; written before the run)

**Why.** §3r opened a pair at 2 standard deviations: the gap closed in 77% of 347 cases (n 60,
part A) and the average result was still about zero before costs. The owner's proposal: wait
for a wider gap in an extreme zone, so the entry price is better and closing more likely. Two
things can go against it and are measured, not assumed: the cases that reach 3 or 3.5 are the
ones that kept widening, and there are fewer of them.

**Pairs, spread, z.** As §3r (same fixed list, same s and z, n = 60 and 120, D1, common days).

**Conditions.**
- Threshold k: 2.5, 3.0, 3.5.
- Extreme zone X: X0 not required; X1: at the decision bar, s is above the 95th percentile of
  its previous 500 values when the spread is to be sold, or below the 5th percentile when it is
  to be bought (the current bar is not in the window; no trade before 500 common days exist).
- Turn T: T0 the decision bar is the first close with |z| ≥ k after the pair was armed; T1 the
  decision bar is the first later bar, within 10 bars of that one, whose |z| is at least 0.25
  below the highest |z| reached since, provided |z| is still at least 1.5 there; if no such bar
  comes within 10 bars, no trade.
- Fill at the next open of each leg. Close when z crosses 0, or at |z| ≥ k + 2 (stop), or after
  60 bars from the entry. If |z| is already ≥ k + 2 at the decision bar, no trade. The pair is
  armed again when |z| has been inside 1.
- Sizing: the move of z from its value at the decision bar to k + 2 loses 0.5% of equity (the
  window's standard deviation of s sets the notional, equal notional on both legs). Account
  simulation as §3r: 10,000 USD, spread, commission and financing on both legs.

**Part 1, descriptive (part A only, not counted).** For every k × X × T × n, and for k = 2.0, X0,
T0 as the reference: number of events, share that returned to 0, share stopped, share timed
out, median bars held, mean gross, cost and net in % of the two-leg notional, and the mean
entry |z|.

**Part 2, counted.** k (3) × X (2) × T (2) × n (2) × group (metals, indices, all together) = 72
definitions, judged on weekly account returns, parts A and B, by the §3o rule; reported per
pair as well. The energy pair and the six share pairs of §3r are run under §3r and under this
section as separate logged runs once the loader rules D-056 and D-057 are in place; their
definitions count when they run.

### 3t. Gaps: how often they fill, and rules built on that (owner instruction O-032; written before the run)

**Why.** Two gap rules were tested before (weekend-gap fade in forex, §3b M1; session gap fill
after a gap down of 1 A or more, §3c S10), neither passed, and the fill rate itself was never
measured. This section measures it and then tests fading and following a gap, by size, location
and trend.

**Gap.** D1 bars. A = ATR(14) of D1 at bar t−1. g = open[t] − close[t−1]. Gap up when
g ≥ 0.1 A, gap down when g ≤ −0.1 A. Size bands of |g|: B0 0.1–0.25 A, B1 0.25–0.5 A,
B2 0.5–1 A, B3 1–2 A, B4 2 A or more. Fill: price trades back to close[t−1] (gap up: a low at
or below it). Half fill: back to the middle of the gap.
- Location: INSIDE when open[t] lies within the range of bar t−1 (low to high), OUTSIDE when it
  lies beyond it.
- Trend at t−1: UP when close > EMA200 and EMA50 > EMA200, DOWN when both are below, else
  NONE. A gap is WITH the trend when a gap up meets UP or a gap down meets DOWN, AGAINST in the
  two opposite cases, NEUTRAL otherwise.
- Run-in: R5 = close[t−1] − close[t−6]. A gap is a continuation gap when its sign equals the
  sign of R5 and |R5| ≥ 1 A, a reversal gap when the signs differ and |R5| ≥ 1 A, else plain.

**Markets.** The D1 cells of the classes with a daily break: index, commodity, etf_us and the
share groups (15 cells of the harness minus forex and crypto). Share and fund cells run only
after loader rule D-056 exists, because an unadjusted split is itself a gap. For the path
inside the gap day: H1 `long:index` (gap = the open of the first H1 bar after a break of more
than 6 hours against the last close before it, A from the instrument's D1 file). Stated with
every result: bars are bid prices; dividends make real gaps down in shares and funds on
ex-dividend days and are not modelled.

**Part 1, the gap map (descriptive, part A only, not counted).** Per class, direction, size
band, location, trend relation and run-in type: number of gaps and gaps per instrument-year;
share filled on the gap day, within 2, 3, 5, 10 and 20 bars, and not within 20; the same for
the half fill; mean and median of (close[t] − open[t]) signed by the gap, in A (does the gap
day go on or come back); on H1: bars until the fill, and the largest move beyond the open
against a fade before the fill, in units of the gap and of A. Control: for the same days, the
share of ordinary bars (|g| < 0.1 A) whose low or high reaches a level the same distance from
the open, so that "a gap fills" can be told from "price moves that far on most days anyway".

**Part 2, counted.** Entry at open[t] (D1) or at the open of the second H1 bar after the break
(H1, as S10), with the cost model's spread of that hour.
- Side: FADE (toward close[t−1]) or FOLLOW (in the direction of the gap).
- Size band: B1, B2, B3, B4.
- Location: any, INSIDE, OUTSIDE. Trend relation: any, WITH, AGAINST.
- Exits. FADE: target at close[t−1], stop 1 A beyond the entry; G1 remaining position closed
  at the close of the gap day; G5 held for at most 5 bars (H1: 32 bars). FOLLOW: stop at
  close[t−1] with a floor of 0.5 A and a cap of 4 A from the entry, no target; G1 closed at
  the close of the gap day; G5 closed after 5 bars (H1: 32 bars).
- On D1, when the stop and the target both lie inside one bar, the stop is taken first (the
  kernel's convention); the share of such bars is reported, and the H1 run on indices shows
  the true order.
2 × 4 × 3 × 3 × 2 = 144 definitions per cell and timeframe, every definition × cell counted
toward N, judged by the survivor rule of §3c with the random benchmark using the same days'
stop distances. Results per run-in type and day of the week are reported, not counted.

**Data note (loader rules from v1.23 on).**
- *D-056, share price steps.* On D1, for share and fund instruments, a close-to-close change
  that (a) is a pure gap (the bar's own open-to-close move is at most 3 times the median
  absolute open-to-close move of the 20 bars before), (b) has a ratio within 3% of n or 1/n for a
  whole number n from 2 to 10 (v1.25: the ratios 2/3 and 3/4 were removed before any run used
  the rule, because the loader listing DT-009 showed that they catch ordinary one-day falls
  such as earnings and crash days), and (c) is not reversed
  by half within 5 bars, is an unadjusted price step; the instrument's history starts after
  its last such bar on every timeframe. Nothing is adjusted.
- *D-057, reverting jumps (replaces D-051 from the loader on).* On D1, for forex, index and
  commodity instruments except VIX: a bar t is a price-level error when the close-to-close
  move into it is at least 10%, at least 70% of that move is the gap from close[t−1] to
  open[t], the move is reversed by at least half by close[t+1], and at least 70% of the move
  out is the gap from close[t] to open[t+1]. A move made inside the bars (a real crash or
  spike and its rebound) is no longer caught. The instrument's history starts after its last
  such bar on every timeframe. Nothing is repaired.
  Known limit (DT-009): it catches the ten JPN225 bars of 2007–2008 and not the single FRA40
  bar of 2009-03-17, whose move lies inside the bar (see D-061).
- *D-061, uncorroborated index moves (v1.26).* For index instruments except VIX: a D1 bar
  whose close-to-close move is at least 10% and is reversed by at least half by the next close
  is a price-level error when no other index instrument in the data moved by 5% or more, close
  to close, on that calendar day, the trading day before or the trading day after. (FRA40
  2009-03-17: −14.55% while GER40 moved −0.49% and UK100 −1.38%; HK50 2008-10-27: −12.70%
  with JPN225 −6.35% the same day, so it stays.) The instrument's history starts after its last
  such bar on every timeframe. Nothing is repaired.
  Clarification v1.27 (DT-011): another index's move counts only when it is a move between
  consecutive trading days, i.e. its previous bar is at most 4 calendar days earlier (JPN225
  shows +10.73% on 2009-03-18 only because its file has no bars for the week before); the
  dollar index USDX is not an equity index and is neither judged nor used as corroboration.
- *Gap eligibility (v1.26).* In part of the D1 history the open of a bar equals the previous
  close (the series carries no opening price of its own, so it shows no gaps). For §3t an
  instrument-year is used on D1 only when fewer than 20% of its bars open within one tick of
  the previous close; the excluded instrument-years are listed with the result.

### 3u. The owner's strategy CZ-3.4, exactly as written (owner instruction O-033; written before the run)

**Why.** The owner supplied the source of his own strategy. Its rules are written out in
`library/04_owner_strategy_cz34.md` (§1–§7 of that note are the specification). Its signals
are free of look-ahead; what is unknown is whether it earns after real costs on data its about
45 constants never saw, and how much of a TradingView backtest comes from the missing stop on
the fill bar. Nothing is re-tuned: every constant is taken as it stands.

**Build.** Event simulator (orders, adds, one common trailing stop, financing). Chart
timeframes M15, H1, H4, D1 with the higher timeframe of the script (M15 → H4, H1 and H4 → D1,
D1 → W1 from real D1 bars), higher-timeframe values from the previous completed bar only.
Profile per instrument by the script's own name test, else by asset class (forex → forex,
index → indices, crypto → crypto, XAU / XAG → gold and silver, crude, Brent, natural gas →
energy, cocoa and coffee → softs, everything else the default row). Volume = tick volume.
Long and short as written.

**Stated differences from the script.**
- Fill at the next bar's open with the cost model's spread, commission and financing. R is
  measured as the script does (from the signal close to the first stop); the result in R is
  the money result of the whole episode (unit 1 and its adds) divided by the planned risk of
  unit 1.
- Size: the script's risk percentages keep their ratios and are scaled so that A+ = 0.5% of
  equity (plan limit): A 0.40%, B 0.30%, C 0.16%, each add 0.225%. A trade below the minimum
  lot is declined and counted, not rounded up. Account 10,000 USD.
- The cooldown, the chop lock, the zone list and every threshold are as written.

**Definitions (counted, per cell and timeframe).**
1. TV: as the TradingView backtest behaves, the stop becoming active only at the close of the
   fill bar.
2. LIVE: the stop active from the fill. All further definitions use LIVE.
3. LIVE, no adds.
4. LIVE, only A and A+ signals open a position (the other grades still restart the cooldown, as
   in the script).
5. LIVE, only A+.
6. ENTRY: unit 1 only, the script's first stop, target 2 R, at most 64 bars, no trail (the
   entry separated from the management).
All harness cells of M15, H1, H4 and D1; share and fund cells only with loader rule D-056.
Judged by the survivor rule of §3c on episodes, with the random benchmark using the same stop
distances. Reported, not counted: results by grade, by trail stage at exit, by side, by
profile; the share of TV episodes that LIVE stops on the fill bar and the difference in mean R
between TV and LIVE; declined trades; cost split (spread, commission, financing).

**Check of the build.** Before the run, the port's signals and stops are compared by hand-made
bar series against the note's rules (one test per rule and stage). A comparison against
TradingView's own run of the script on TradingView's data is a separate later check (different
data feed; logged as an open issue, not a condition of this run).

### 3v. Location map 2: features taken from the owner's indicators (owner instructions O-029, O-031; written before the run)

**Why.** §3q's five features did not separate good entries from bad. The owner supplied eight
indicators; `library/03_owner_indicators.md` records what each computes and when each output
is known. This map uses only the parts that are known on closed bars, each recomputed bar by
bar, and asks the same two questions as §3q: does the class change the result of a setup, and
does price by itself move differently after it.

**Method.** As §3q: descriptive, part A only, nothing counted; the same nine bases, cells,
costs and tables; the same control (every bar, move over the next 32 bars in ATR, long and
short reading); the same selection rule, fixed now (zero-cost mean R positive with weekly
t ≥ 2 in at least 2 of the timeframes on which the feature exists, ≥ 300 trades each, positive
in ≥ 60% of cells with ≥ 50 trades; at most five classes per base go to a counted test, which
is written into the programme before it runs). Single classes only, no pairs. Features are
stated for a long signal and mirrored for a short. A = ATR(14) of the signal timeframe.

**Features.**
- D, previous day (H1, H4; M15 where the base exists): close against the previous completed
  day's range: BELOW its low, LOWER half, UPPER half, ABOVE its high. W, previous week (H1, H4,
  D1): the same against the previous completed week.
- AS, Asian range (H1 only; signals from 07:00 UTC to the end of that UTC day): range of the
  bars 00:00–07:00 UTC: close BELOW, LOWER half, UPPER half, ABOVE; and AS-SWEEP: one of the
  last 4 bars traded below the range low and the signal bar closes back inside.
- VP, volume profile (all timeframes): tick volume of the previous 200 closed bars spread
  evenly over each bar's range into 25 equal price rows between the window's high and low; POC
  = middle of the row with the most volume. Class by (close − POC) / A: ≤ −2, −2 to −0.5,
  −0.5 to 0.5, 0.5 to 2, > 2. LVN: the close lies in a row with less than 37% of the top row's
  volume, or not.
- WR, range position (all timeframes; the owner's settings): %R(21) smoothed EMA 7 and
  %R(112) smoothed EMA 3: BOTH-LOW (both ≤ −80), FAST-LOW (only the fast), MID, FAST-HIGH (only
  the fast ≥ −20), BOTH-HIGH.
- EN, envelope (all timeframes): basis = RMA(100) of the close, band = 3 × ATR(100); regime up
  after a close above basis + band, down after a close below basis − band; class WITH,
  AGAINST, or NONE before the first regime; and position (close − basis) / band in five bands:
  ≤ −1, −1 to −0.33, −0.33 to 0.33, 0.33 to 1, > 1.
- CH, chandelier direction (all timeframes): ATR 22, multiplier 3, close-based: WITH or
  AGAINST; and FRESH (flipped within the last 5 bars) or OLD.
- ST, swing structure (all timeframes): swings of size 50 known 50 bars later and of size 5
  known 5 bars later; state = direction of the last close through the latest unbroken swing:
  WITH or AGAINST, for each size. PD, swing-anchored range (size 50): position of the close
  between the running low and high since the last confirmed swings: ≤ 0.05, 0.05–0.475,
  0.475–0.525, 0.525–0.95, > 0.95.
- EQ, equal lows (all timeframes): two consecutive 3-bar swing lows within 0.1 × ATR(200) of
  each other, known 3 bars after the second, not yet traded through: NEAR (the level lies
  within 1 A below the close), SWEPT (traded through within the last 4 bars and the signal bar
  closes back above it), or NONE.
- TL, trendline (all timeframes): the line through the last two 20-bar swing lows, usable from
  20 bars after the second: close ABOVE within 1 A, ABOVE further, BELOW (broken), or NONE.
- FL, chop: ribbon flat (|EMA13 − EMA34| / A < 0.3) or not; and the owner's chop lock (20-bar
  range below 2.5 A, or choppiness index(14) ≥ 61.5 with ADX(14) < 20) or not.

Left out and why: order blocks and fair value gaps (tested in §3c; the indicator's
higher-timeframe gap option reads the finished higher-timeframe bar on history), vote counts
and vendor grades (repackaged tested components), anything drawn only on the last bar without
a per-bar definition. Every feature gets twin-series tests that a change after the signal bar
cannot change its class.

### 3w. Buying large gaps down: real, or the opening spread? (follow-up to §3t; written before the run)

**Why.** §3t found no survivor, and one pattern: fading gaps of 1 A or more is positive after
costs in both parts on the long side only (buying at the open after a gap down), negative on
the short side. Two causes that are not an edge fit that picture: the bars are bid prices and
the first bid after a break is low while the spread is wide (so the test buys cheaper than
anyone could), and the share data of 2019–2021 rose. This section separates them. It was
defined after seeing §3t; its definitions are new, counted, and judged on both parts.

**Definitions.** Long only. Gap down of band B3 (1–2 A), B4 (2 A or more), or both together,
as defined in §3t, any location and trend; stop 1 A (D1 ATR) below the entry; target at the
previous close; rest closed at the close of the gap day.
- E0: entry at the D1 open with the cost model's spread of that hour (the §3t entry).
- E0x3, E0x5: the same with 3 and 5 times that spread at the entry.
- E1: entry at the open of the second H4 bar of the gap day, with the spread of that hour, if
  price is still below the previous close; stop 1 A below that entry.
- E2: entry at the close of the gap day (D1), held for one bar, same stop distance: the part of
  the effect that survives the first day.
3 bands × 5 entries = 15 definitions per cell: the D1 cells of §3t; E1 only on cells whose
instruments have H4 bars (reported which). Counted toward N. Judged by the survivor rule of
§3c per cell; in addition, fixed now, the pooled reading over all share cells and over all
cells: mean R positive with weekly t ≥ 3 in part A and positive with t ≥ 2 in part B.
**Controls (reported, not counted).** (1) The same entries and exits on days without a gap
(|g| < 0.1 A) in the same instruments and years: the plain long drift from that entry time,
in R. (2) For E0, the mean of (first H4 bar's close − D1 open) in A on gap-down days against
ordinary days, as a measure of the opening effect. (3) Results by calendar year.

### 3x. Session gaps on 15-minute bars: commodities, metals, indices, forex (owner instruction O-036; written before the run)

**Why.** §3t measured gaps on daily bars (and hourly bars for indices only). The owner asks
for lower timeframes and for natural gas and the other commodities. A session gap exists once
per break whatever the timeframe, so 15-minute bars do not create more gaps; they give three
things the daily bars cannot: real opening prices where the daily series has none (natural
gas 2018–2019 was left out of §3t for that reason), the path after the open, and entries a
few bars after the open, when the spread is normal again.

**Gap.** M15 bars. A break is a pause of more than 45 minutes between two consecutive bars
(daily break, weekend, holiday). g = open of the first bar after the break − close of the
last bar before it. A = ATR(14) of the instrument's daily bars built from its own M15 bars
(completed days only). Bands B0–B4, fill and half fill as §3t. Weekend breaks (more than 40
hours) and daily breaks are reported separately.

**Part 1, map (descriptive, part A only, not counted).** Every instrument with M15 history, per
instrument and per class: gaps per year by band and direction; share filled within 1, 4, 16
bars, by the next break, within 5 sessions, and not within 5 sessions, with the control for
ordinary session starts; bars until the fill; largest move against a fade before the fill, in
gap units and in A; and the opening effect: mean of (close of the first bar − its open) in A
after gaps down, gaps up and no gap (a rebound after gaps down that gaps up do not mirror is
the bid-price effect, not a market move). Natural gas, crude, Brent, gold, silver and each
other commodity are listed one by one.

**Part 2, counted.** FADE and FOLLOW × band B1, B2, B3, B4 × entry N1 (open of the first bar
after the break), N2 (open of the second bar), N5 (open of the fifth bar; N2 and N5 only if
the gap is not yet filled) × stop 0.5 A or 1 A from the entry. FADE: target at the close
before the break. FOLLOW: no target, stop as stated. Both closed at the last bar before the
next break. 2 × 4 × 3 × 2 = 48 definitions per cell, on every M15 cell of the harness and on
one commodity-and-metal M15 group if at least five such instruments have M15 history (the
list is written to a file before the run). Counted toward N; survivor rule of §3c with the
random benchmark; results by side reported with every table.

### 3y. Impulsive run, then the retrace to its origin: fade and retest, intraday (owner instruction O-037; written before the run)

**Why.** The owner's observation: after a run of large candles price mostly comes back to
retest the zone the run started from; that could be shorted, on small timeframes, held for
hours. Related entries were tested (order block, fair value gap, break and retest, exhaustion
with confirmation) and none passed, but two things were never measured: how often and how far
price really retraces after an impulsive run, against how far it falls anyway; and a fade
that targets the origin of the run with no other condition.

**Impulse.** Timeframes M15 and H1. A = ATR(14) at the bar before the run. A run up is 1 to 3
consecutive bars that each close above their open; the event is the close of the first bar at
which (that close − open of the run's first bar) ≥ K × A, K = 2 or 3. Run high = highest high
of the run up to the event bar; origin = the open of the run's first bar; origin zone = from
the low of the run's first bar to its open. No new event for that side until a bar has closed
below its open. Runs down are the mirror.

**Part 1, descriptive (part A only, not counted).** After each event, within 8, 16, 32 and 64
bars: share of runs that retrace 38.2%, 50%, 61.8% and 100% (to the origin) of the distance
from the run high to the origin, measured before price exceeds the run high by 0.5 A, and at
all; bars taken; how far price went beyond the run high first. Control: on bars that are not
events, the share of cases in which price falls by the same number of A within the same
number of bars. Split by K, by hour window (00–06, 07–12, 13–18, 19–23 UTC), by whether the
run goes with or against the daily trend (close above or below EMA50 of completed daily
bars), by where it starts (from a 20-bar low, or already more than 3 A above EMA20: a late
run), and by class of instrument.

**Part 2, counted.** Stated for a run up; runs down are mirrored. Each trade is closed after at
most 32 bars.
- FADE-0: sell at the next open after the event. FADE-1: sell at the next open after the first
  bar, within 4 bars of the event, that closes below the previous bar's low. Stop 0.25 A above
  the run high (floor 0.5 A, skipped above 4 A). Target T50 (half-way back to the origin) or
  T100 (the origin).
- RETEST-50: buy limit at the half-way level; RETEST-100: buy limit at the top of the origin
  zone; valid 32 bars from the event, cancelled if price first exceeds the run high by 1 A.
  Stop 0.25 A below the low of the run's first bar. Target TH (the run high) or 2 R.
K (2) × filter (none; 07:00–17:59 UTC) × [FADE (2 entries × 2 targets) + RETEST (2 levels × 2
targets)] = 32 definitions per cell, on the M15 and H1 cells of the harness. Counted toward N;
survivor rule of §3c with the random benchmark. Reported with the result: the share of trades
still open at the daily rollover (financing is not charged by the screening kernel, I-018),
the holding time, and cost per trade in R.

## 3z. Indices and commodities with the daily trend, entry intraday, held for hours to five days (owner instruction O-038; written before the run)

**Why.** The owner: leave forex, look at indices and commodities; they move 2–5% in a day and
10–15% in five days; the task is to enter in the direction of the trend and to close with a
profit. What exists: the screening cells for H1 and M15 hold forex and indices only, so most
of the tests so far never traded a commodity or a metal intraday. Time-series momentum on a
diversified set (§3o, L1) was positive before costs in the older half (t 2.2 to 2.8) and about
zero in the newer half. The owner's strategy (§3u) ran on H1 for forex and indices only.

**Universe.** Two classes: indices, and commodities with metals. Chart timeframes H1 and H4.
Index cells: those of the harness. Commodity and metal cells: every commodity and metal
instrument that has a history on the timeframe under the loader's rules and spread
statistics; the list is written to a file before the run and its SHA-256 goes into the run
record; one boundary per cell by the calendar rule on pooled trade times. Forex is not part of
this section.

**Part 0, the premise (part A only, not counted).** Per instrument and per class: the share of
days with a close-to-close move of 1%, 2% and 5% or more; the share of five-day windows with
a move of 5%, 10% and 15% or more; the median daily range in %; spread plus commission as a
share of the median daily range. Then the same shares split by trend state (below): how often
the large move goes with the trend and how often against it; and the mean return of the next
day and of the next five days in the direction of the trend, against all days.

**Trend state**, from completed daily bars only (the last daily bar that closed before the
chart bar opened). TA: close above EMA50 and EMA50 above its value ten daily bars earlier
(down: mirror). TB: within the last five daily bars a close above the highest close of the 20
daily bars before it, and no close below the lowest close of those 20 since (down: mirror).

**Part 1, counted.** Longs in an up state, shorts in a down state. D = ATR(14) of completed
daily bars. One position per instrument; a new entry only when flat.
- Entry E0: the open of the first chart bar of the trading day (the entry that needs no
  timing; the other two must beat it to show that timing adds anything). E1 pullback: a chart
  bar's low touches or passes EMA20 of the chart and a later bar, within 6 bars, closes above
  the previous bar's high; buy at the next open. E2 break: the first chart bar of the day that
  closes above the previous day's high; buy at the next open; once per day.
- Stop S1: 1 D from the entry. S2: 2 D.
- Exit X5: the close of the fifth trading day after the entry day. XT: trail, the highest
  close since entry minus 3 D (never lowered), at most 20 trading days. X2: target 2 R, else
  the close of the fifth trading day.
2 trend states × 3 entries × 2 stops × 3 exits = 36 definitions per cell, on the index and the
commodity and metal cells of H1 and H4. Counted toward N; survivor rule of §3c with the random
benchmark (random entries of the same side, same stop and exit, in the same instruments).

**Part 2, counted: the owner's strategy on the cells it has not seen.** CZ-3.4 exactly as in
§3u (the same six definitions, the same code) on the commodity and metal cells of H1 and M15
built as above. 6 definitions per cell. I-026 applies to anything found on gold.

**Financing.** These trades are held overnight. The screening kernel charges none (I-018), and
the event simulator charges today's swap table on old prices, which misstates it (I-027).
Reported with every result: nights held per trade; the result without financing; with
today's swap table as it is; and with today's swap taken as a percentage of today's price and
applied to the price of the day. A survivor is rerun in the event simulator before it can
become a candidate, as always.

**Reported with the result.** Long and short separately; by instrument; by year; holding time;
cost per trade in R; for indices the same definitions without the trend state (always long,
always short), so that a rising market is not mistaken for a rule.

## 3aa. Working backward from large moves: what the chart showed before them (owner instruction O-039; written before the run)

**Why.** The owner: the history is known, so start from the moves that happened, look at what
price and indicators showed before them, and turn what repeats into rules. What exists: the
market-state stage (§3a) asked the forward question for single states; the context model
(§3h, H2) predicted the result of signals of existing setups and sorted them a little
(rank correlation 0.06 to 0.11 in part B) without making any group profitable. Not done:
starting from the moves themselves, on every bar, with no setup in between.

**The trap this section is built around.** Whatever is found before large moves must also be
counted before the bars that were followed by nothing; a feature present before 80% of the
large moves is worthless if it is also present before 80% of all bars. And what is found in
one half of the history must repeat in the other half, which the search never saw.

**Universe.** Indices, and commodities with metals (O-038); cells as in §3z. Timeframes D1 and
H1. No forex.

**Label, per bar and side, from later bars only.** A = ATR(14) of the timeframe at the
decision bar; entry = the next bar's open. UP: price reaches entry + 3 A before entry − 1 A,
within h bars (D1: h = 5; H1: h = 24); a bar that contains both counts as not UP. DOWN: the
mirror. Everything else: NONE. The label is a trade with a stop of 1 A and a target of 3 A.

**Features, from the decision bar and earlier only** (fixed list; every one a number):
trend — close minus EMA20, EMA50, EMA200 in A; change of EMA50 over 10 bars in A; return over
20 and 60 bars in A; ADX(14). Location — position of the close in the 20-, 60- and 250-bar
range; distance to the 20-bar high and low in A; on H1 distance to the previous day's high,
low and close in A; on D1 the same for the previous week. Volatility — ATR(14) ÷ ATR(100);
range of the last 5 bars ÷ (5 A); Bollinger band width (20, 2) as a percentile of its last 250
values; number of inside bars in the last 5; narrowest range of 7 (yes/no). Oscillators —
RSI(14), RSI(2), %R(21), %R(112), MACD(12, 26, 9) histogram in A, stochastic(14, 3). Candle —
body ÷ range, position of the close in the bar, upper and lower wick ÷ range of the last bar;
number of consecutive closes in one direction; the opening gap in A. Volume — tick volume ÷ its
20-bar mean. Time — day of week; on H1 the hour (UTC); last three trading days of the month
(yes/no). Other markets — mean 5-bar return in A of the other instruments of the same class;
on D1 the 20-day return of USDX.

**Part 1, descriptive (part A only, not counted).** Base rates of UP and DOWN per class and
timeframe. For each feature, in fifths whose limits are taken per instrument from part A: the
rate of UP and of DOWN in each fifth against the base rate, with a weekly-clustered t value;
the number of feature fifths beyond t 2 and t 3 against the number expected by chance; the
same for all pairs of the ten features with the largest single effect (25 cells per pair).
The picture before the moves: the mean of every feature over the 20 bars before UP, before
DOWN and before NONE.

**Part 2, counted.** A model is fitted to predict UP, and one to predict DOWN, from the
features, per class and timeframe, pooled over the class's instruments. Two models with
settings fixed here: L, logistic regression on the feature fifths; G, gradient-boosted trees
(depth 3, 200 trees, learning rate 0.05, at least 200 bars per leaf). Inside part A the model
walks forward: fitted on all bars up to the end of a calendar year (first fit after at least
three years or 30% of part A, whichever is later; labels that reach past the fit date are left
out), it predicts the following year. The trade rule: enter at the next open when the
prediction is above the 95th (T5) or the 99th (T1) percentile of all earlier walk-forward
predictions; stop 1 A, target 3 A, time exit after h bars; one position per instrument and
side. For part B the model is fitted once on all of part A and frozen, with the thresholds
from part A's walk-forward predictions; part B is read once, after that.
2 models × 2 thresholds × 2 sides = 8 definitions per cell, on the index and commodity+metal
cells of D1 and H1: 32. Counted toward N; survivor rule of §3c on the walk-forward trades of
part A and the trades of part B, with the random benchmark. Reported with the result: which
features the models use most; the hit rate of the label in the traded group against the base
rate; long and short and each instrument separately; financing three ways as in §3z (I-027).
If a definition survives, its rule is written out in words before anything else is done with
it.

## 3ab. Pair tests rerun with financing as a percentage of price (issue I-027; written before the run)

**Why.** The pair tests (§3r named pairs, §3s pairs only at extreme stretch) were judged in the
event simulator with today's swap table applied to old prices. Financing was their largest
cost and I-027 shows that charge to be misstated, so their verdict is open.

**What.** The same definitions, universes, boundaries, sizing and code as §3r (the 10 counted
definitions of P3-0095 and P3-0101/0102) and §3s (the 120 of P3-0103 to P3-0106); nothing
else changes. Financing per night = today's swap of the instrument expressed as a percentage
of today's reference price, applied to the price of that day, with the weekday multipliers as
they are (the same treatment as in §3z). Each definition is run once and judged by the rule
its section already states, on this financing. Reported beside it and not judged: the result
with no financing and the earlier result with today's table. 130 definitions, counted toward
N as new variants (suffix `-FP`). The remaining weakness is stated with the result: today's
percentage reflects today's interest rates and today's futures curves, not those of the year
traded.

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
