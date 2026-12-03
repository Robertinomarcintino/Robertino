# Phase 3 programme — strategies derived from market behaviour

**Status: v1.1 — FROZEN 2026-12-03.** v1.1 adds the descriptive study A8 (gaps); nothing else changed from v1.0, which was frozen before the first phase-3 run. Replaces the earlier draft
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

Each study produces tables, figures and a short `findings.md` with run IDs and the data hash.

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

## 4. Reporting

Leaderboards show N, the discovery result, the confirmation result and the shrinkage between them.
Ideas that fail are listed with their numbers, not dropped silently.

## 5. Execution rules that every candidate inherits

Fixed 2026-12-03 from the phase-2 bench and owner question O-012, before any candidate exists.

1. No order is sent while the instrument's trade session is closed; it waits for the open.
2. At the reopen the bot re-checks the setup: if price has moved from the signal price by more than
   a set fraction of the planned stop distance, the entry is cancelled. The fraction is a declared
   parameter of the candidate, informed by study A8.
3. No entry while the spread is above a declared multiple of its normal level for that hour; the
   order waits up to a declared time limit, then is cancelled.
4. Position size is computed from the actual entry price and stop, so risk per trade stays as planned.
5. Pending entry orders are cancelled before a session break and re-evaluated after it.
6. The simulator applies the same rules and fills stops jumped by a gap at the first available
   price, so gap losses are part of every result.
