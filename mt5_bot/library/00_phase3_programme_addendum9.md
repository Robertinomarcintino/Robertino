# Phase 3 programme — addendum 9

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256
`38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) without changing that
file or an earlier addendum. Everything in the programme applies: discovery data only, the
common loader with its rules, the cost model, the survivor rule of §3c with a random
benchmark for anything that passes part A, counting toward N, rule D-074.

## 3ar. Moving-average crosses: lengths and variations (owner instruction O-049)

**The owner's instruction, in his words:** "ema cross different variations and different
lenghts try this too". What exists: one cross (EMA 20 / EMA 60) as yardstick Y2 on every cell,
negative after costs on forex and indices; MACD crosses I4, I5 in §3f; no grid of lengths.

**Length sets (18).** A = ATR(20) of the chart bars.
- Two averages, EMA fast / slow: 5/20, 8/21, 10/30, 10/50, 12/26, 20/50, 20/100, 20/200,
  50/100, 50/200.
- Price and one average (close against EMA L; "fast" = the close, "slow" = EMA L): L = 20, 50,
  100, 200.
- Three averages, fast / middle / slow: 5/13/34, 8/21/55, 10/20/50, 20/50/200. "Up" = fast
  above middle and middle above slow; "fast" and "slow" in the rules below are the fast and the
  middle average, and an up cross counts only on the first bar on which all three are in order.

**Variations (4), long side; the short side is the mirror.** One position per instrument per
definition; a new entry only when flat. Entry at the open of the bar after the signal bar.
- V1 plain: fast at or below slow on the previous bar, fast above slow on this bar.
- V2 with the higher-timeframe trend: V1, only when the higher-timeframe trend of §3c is up
  (close above the EMA20 of bars 24 times longer, and that EMA rising).
- V3 pullback after the cross: within 20 bars after a V1 cross, while fast stays above slow,
  the first bar whose low touches or passes the slow average and which closes above it and
  above its open. One entry per cross.
- V4 cross with a rising slow average: V1, only when the slow average is above its value five
  bars earlier and the close is above both averages.

**Stop:** 2 A from the entry (A of the signal bar). 1 R = that distance.

**Exits (3).** XC: the opposite cross (fast below slow at a close; exit at the next open), at
most 512 bars. E1 of §3c (target 2 R, at most 64 bars). XT: the highest close since entry
minus 3 A (never lowered), at most 512 bars.

18 × 4 × 3 = 216 definitions per cell, both sides traded by one definition, long and short
reported apart. **Cells:** the H1, H4 and D1 cells of §3f; the commodity and metal cells of
§3z on H1 and H4 (frozen lists `research/p3_trend/cm_group_H1.txt`, `cm_group_H4.txt`); the M15
cells of §3k. The cell list is written to a file before the run and its SHA-256 goes into the
run record. Every definition × cell counts toward N.

**Part 0, description (part A, not counted), before part 1 is looked at.** Per cell and length
set: the mean return of the next bar in A while fast is above slow, while it is below, and
the difference, at zero cost; the number of crosses per 1,000 bars; the cost of one round
trip in R (2 A). This is the raw effect against the cost, in the same unit.

**Judging.** Survivor rule of §3c. Every part-A passer is compared with 500 sets of random
entries: same instruments, same side mix, same stop; for E1 and XT the same exit; for XC the
holding times drawn from the definition's own trades. For index cells the same table with
every definition's long side against "always long" entries, so that a rising market is not
mistaken for a rule.

**Reported with the result.** A table fast × slow of mean R (parts A and B, after costs and at
zero cost) per cell group and timeframe; long and short apart; by variation and by exit; by
year; holding time and nights held; for trades held overnight the result without financing
and with the two treatments of §3z (issue I-027); the count expected to pass by chance. The
best length set of part A is followed into part B and shown beside the average of all sets
(how much of a "best length" survives).
