# Phase 3 report — market behaviour study and discovery search

Date 2026-12-03. Data hash `8c1cdac9326c644a`, cost model `cm-mt5-0.1`. Development ("discovery")
data only: long track to 2018-12-31, recent track to 2021-12-31. Confirmation, validation and the
sealed period were not opened. Programme: `library/00_phase3_programme.md` v1.5. Every number
below comes from the run named beside it; details are in the findings file of each run.

## Verdict

**No-go on what was tested.** After 28,649 counted definitions, nothing holds up in both parts of
the development data, beats random entries and the reference rules, and has a reason behind it.
No candidate exists, so nothing was sent to confirmation (0 of 30 used). The targets of `PLAN.md`
were not loosened.

## What was done

| Step | Runs | Counted definitions | Result |
|---|---|---|---|
| Atlas batch 1 (runners, what comes before, regimes, time, cost, losses) | P3-0001 to P3-0006 | 0 | description |
| Reference rules Y1–Y4 (first data rules) | P3-0007 | 124 | 32 positive, 10 clearly above random entries, 23 clearly below |
| Atlas batch 2 (gaps, cross-market) | P3-0010, P3-0011, P3-0022 | 0 | description |
| Holding over weekends (A9) | P3-0016 to P3-0019 | 39 | closing and reopening is worse than holding in 11 of 12 cells |
| Search stage 1: every single condition, tree models per cell | P3-0020 | 28,334 | 56 survivors, all market drift |
| Search stage 2: gap fade, turn of month, pooled model, reference rules rerun | P3-0023 to P3-0026 | 152 | nothing holds in both parts with t ≥ 2 |
| **Total N** | | **28,649** | |

## Main findings

1. **Known simple rules lose after costs.** Reference rules under the corrected data rules
   (P3-0026): trade-weighted mean −0.040 R per trade over 322,043 trades; 7 of 112 at or above the
   95th percentile of random entries, 19 at or below the 5th.
2. **No single market condition carries over.** Stage 1 (P3-0020): 28,318 definitions, 203 passed
   the older part, 56 also passed the newer part (0.9 expected by chance). All 56 are long on D1
   in recent crypto (34), long-track US shares (20) and commodities (2); buying on every bar was
   already positive there, only 19 beat that base in both parts and none beats random entries in
   both. H1 and H4: 0 survivors of 14,108.
3. **Combinations found by tree models do not carry over.** 16 models per cell (P3-0020) and 8
   pooled models (P3-0025): in sample +0.4 to +3.6 R per selected trade, out of sample about zero;
   no selection meets the part-B rule.
4. **Weekend gaps in forex move back, but not reliably enough.** Measured one hour after the
   reopen, price moved back 0.20–0.23 A over 32 hours (P3-0022). As trades with costs (P3-0023):
   majors and minors, gap above 1 A, 32-bar exit: +0.148 R in part A (t 2.7), +0.030 R in part B
   (t 0.5); the side that earns is the gap-up fade in A and the gap-down fade in B. Five of 12
   definitions are positive in both parts, none with t ≥ 2 in both. No financing charged.
5. **Turn of the month is not there outside the 2020–2021 rise.** Long-track indices, US funds and
   US shares: −0.057 to +0.021 R; forex placebo flat; recent-track cells positive on 5 to 24
   months of part B (P3-0024).
6. **Useful facts for any later design.** Volatility by hour is stable, direction is not
   (P3-0004). A round trip costs 0.03–0.04 R on H1 forex and indices, 0.19–0.28 R in the midnight
   hour (P3-0005). 22% of eventual 32-bar winners first went 2 A against the entry (P3-0006). A
   2 A stop is jumped on 3.1% of forex weekends and 5.4% of index weekends (P3-0010). The Monday
   midnight spread costs 0.22 R against an H1-sized stop and 0.04 R against a D1-sized stop
   (P3-0019). Relative strength inside a group and lead-lag between markets show nothing stable
   (P3-0011).

## Limits

- Hourly history of indices, commodities, funds and shares starts around 2016–2018 (I-015), so
  their H1 and H4 development data is short; forex has hourly bars from 1999.
- The screening engine charges no overnight financing (I-018); it flatters long holds, so the
  negative verdict would not improve with it.
- Spread history is today's spread by hour applied to the past; commission for metals, crypto and
  some share markets is not established (I-002).
- Not tested: bars below H1 (M15, M5 not uploaded), order-book or news information, portfolios
  built on financing income, and anything outside price bars.
- Instruments inside a group move together; t-values treat weeks or months as independent and
  are therefore generous. A negative result under a generous test is a firm negative.

## Open decision for the owner

Phase 3 is a go / no-go point of the brief. The result is no-go for the tested space. Options are
listed in the chat report of 2026-12-03; nothing further is run until the owner chooses.
