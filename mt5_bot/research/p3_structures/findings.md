# Stage 3g: position structures (programme v1.9 s3g) - findings

Runs: Q1 = P3-0041, Q2 = P3-0045, Q3 = P3-0044, Q2_100k = P3-0048, Q3_100k = P3-0046. Every number below is copied from the tables of those runs (folder `tables/`). Plain reading: a structure is a way of holding positions (two-sided entry, adding to winners, scaling into stretched prices). Each definition runs on one account of 10,000 USD per cell with all the cell's instruments, hedging, leverage 1:30, financing, margin check and stop-out on.

A definition 'passes A' when it meets the stage-3 rule on the first part of the data and 'survives' when it also meets the weaker rule on the second part. Expected-by-chance figures say how many would pass if there were no edge at all.

## Numbered decisions

1. Stop levels, targets and trails are changed at the close of a bar and act from the next bar (engine convention); a stop moved after an add is therefore active from the bar after the add's fill bar.

2. A = ATR(20) Wilder of the timeframe, value at the close of the bar before the fill bar (= the decision bar for orders placed at its close). Ad = ATR(20) Wilder of server days (daily bars grouped from the unit's own bars, as s3d) at the previous completed server day; constant within a server day.

3. Time exits at 'at most N bars' use the stage-3 convention: the bar of the first fill is bar 1; the position is closed at the CLOSE of bar N (market-on-close). 'Closed at the next open' (Q1 24 bars, Q3 X2) is a market close at the open of the next bar.

4. D-035 (H1 spread-hour test): an entry that would fill in a bar whose hour fails the test is not taken. Orders for that bar are not placed (stop entries and ladders are made unreachable for that bar, market entries are skipped). Exits and stops are never blocked.

5. Fill conventions are the event simulator's: buy at ask = bid + spread, sell at bid; a stop entry fills at max(price, open + spread); a limit fills AT its price even when the bar opens through it (conservative, no price improvement); a target fills at its price; a stop fills at the stop or at the open when the bar opens beyond it.

6. Sizing uses the account equity at the moment of the fill (current equity at the fill bar's open, marks at the previous closes) and the distance from the actual fill price to the stop, in price units (spread and commission are costs, not part of the stop distance, except Q1 where the long leg's distance includes its spread).

7. Episode id: one group per instrument that is reused; an episode runs from the first fill until the instrument is flat. One episode per instrument at a time for every structure.

8. R of an episode = net result (after spread, commission, swap) / planned risk at the first fill: Q1 sum of both legs' stop risks (0.5% of equity); Q2 the first unit's stop risk (0.125% or 0.5%); Q3 the loss of the full ladder at the X1 stop sized at the first fill (0.5% of equity; X0b five times that). Q2 also reports net result as % of the equity at the first fill.

9. Q1 (both sides): trigger price = open of the trigger bar (bid). Long stop = open - d, short stop = open + d, d in A. Equal lots for both legs, sized on the long leg whose fill-to-stop distance is d + spread, so each leg risks at most 0.25%. If either leg would fail the risk or margin check, neither is opened (trigger skipped and counted). TC counts as fired when its condition holds while flat and 12 bars have passed since the last fired TC (a fired trigger skipped by a cap or by the spread test still counts as the last trigger; 'within 12 bars' = fewer than 13 bars apart).

10. Q1 R1: the trailing stop applies to the runner only (once the other leg is stopped); stop = max(current stop, highest close since the trigger bar - 2 A) for a long (mirror for a short), A at the latest close. Q1 R2: the stop goes to the runner's fill price and the target is entry + 4 d. 'At most 64 bars' runs from the trigger bar. 24 bars without a stop: both legs closed at the open of the next bar.

11. Q1: 'both legs stopped' is counted from the ticket exit reasons (both 'sl'); a runner stopped by its trailing stop in profit also counts as stopped; the share of episodes where both legs ended at a loss is reported next to it.

12. Q2 stop entries (I9 / I10): a buy stop at the highest high of the previous N bars and a sell stop at the lowest low of the previous N bars while flat, recomputed each bar; the first to fill cancels the other. Stop 2 A from the actual fill. Channel trail EC: stop = max(stop, lowest low of the previous 10 bars (20 for B2)) for a long, mirror for a short, each bar close, never loosened; max 256 bars from the first fill (s3f EC).

13. Q2 B3 = S13 signals of research/p3_setups/signals with no filter: market entry at the next open, structural stop (signal bar low - 0.5 A) measured from the actual fill, floor 0.5 A, skipped when the stop is more than 4 A from the bid open (stage-3 rule); the same EC trail (10 bars) and 256-bar limit.

14. Q2 adds: one stop order at last fill price +/- g A (A at the latest close), re-priced every bar; one add can fill per bar; at most 4 units. At each add every unit's stop is set to newest fill -/+ 2 A (A of the bar before the fill) but never loosened; the channel trail keeps working on all units (the stops of all units are the better of the two).

15. Q2 units are sized at 0.125% (adds: 0.125% each at 2 A from their fill) or, for the comparison without adds, 0.125% and 0.5% at the base entry; the engine's episode cap (0.5%) and portfolio cap (4%) apply at every fill; a fill that would break a cap is declined and counted (an add that is declined can be tried again on later bars).

16. Q3 ladder: all four rungs of both sides are standing limit orders recomputed every bar (O and Ad at the previous close); a first fill on one side makes the other side unreachable until the episode ends; each rung fills at most once per episode; a rung declined for margin is placed again. Origin NaN (new week for O2, warm-up): no new orders; open positions keep their last target.

17. Q3 sizing: equal units, lots = equity at the first fill x 0.5% / (14 Ad x value per price unit) rounded down (the full ladder La or Lb stopped 2 Ad beyond the last rung loses 14 Ad per unit-set); X0a same lots, X0b five times those lots. X1 stop fixed at the first fill: O - (k_last + 2) Ad for a long. X2 closes everything at the next open when the episode is 240 bars old (first fill bar = bar 1).

18. Q3 limit of 8 open episodes on the account: a first fill that would be the ninth is declined and counted; consecutive bars of declined fills on one instrument count as one skipped episode (events are also reported).

19. Q3 target: every open unit carries a target at O, re-set each bar close to the origin value of the next bar; when several units fill in one bar the ladder prices of that bar's O and Ad are used for sizing; fills of a bar do not test the target in that bar (engine rule).

20. Data end: positions still open at the last bar of an instrument are closed at its close (reason 'end') and kept in the episode statistics, flagged; the number is reported.

21. Parts A and B: the stage-1 boundary of each cell (s1_cells.csv); an episode belongs to the part of its FIRST FILL. The account runs once over the whole discovery period, so the part A and part B figures are two views of the same run (an episode that opens in part A may close after the boundary; the account, drawdown and financing figures cover the whole period).

22. Statistics per definition x cell and part: n, mean R, win rate, profit factor, weekly t of the weekly sums of R (ISO week of the first fill, at least 10 weeks) and the share of instruments with a positive sum of R, exactly as stage 3 (`research/p3_setups/sim/stats.py`). Survivor rule of s3c on episodes: part A mean R > 0, t >= 3, n >= 200 (D1: 60), share of instruments positive >= 0.60; part B mean R > 0, t >= 2, n >= 60 (D1: 30), share >= 0.60. Expected by chance: tested x 0.00135 for part A, then x 0.023 for survivors.

23. 'Tested' counts every definition x cell, also those with no episode. Definitions that failed to run (none expected) are listed in the failed table, never quoted.

24. A skipped instrument (no specification, no conversion series, no history, 24-hour copy of a share in the same cell, cell below 5 instruments) is left out and listed in the skipped-units table; nothing is repaired. An instrument is run on an account only together with the other instruments of its cell.

25. 'Skipped by the 4% rule' = fills declined because the total open risk would exceed 4% of equity (or the 0.5% episode cap); 'skipped by margin' = fills declined because the margin check failed. Both are counted per declined bar (events) and per run of consecutive declined bars on one instrument (runs, the better proxy for episodes). A fill below the minimum volume (0.01 lot) is declined and counted separately; it is NOT rounded up to the minimum.

26. Worst-case exit of an episode: at least one ticket was closed by its stop ('sl') or by the margin stop-out. For X0a and X0b (no stop) only the margin stop-out and the end of the data can end an episode at a loss on their own.

27. Largest floating loss (Q3) = the lowest value of (equity - balance) seen at a bar close while at least one Q3 episode was open, in USD and as a share of the balance.

28. Net result, maximum drawdown and time under water come from the daily marked-to-market equity of the account (start 10,000 USD, dated the day before the first snapshot); time under water = calendar days from a peak to the day equity is back at or above it (or to the last day).

29. The numba cache of the shared research folder was seen returning wrong values of `levels._node` when several processes wrote to it (twin-series test failing only in the full suite, fixed by a private cache directory); all runs of this stage use a private cache directory (NUMBA_CACHE_DIR=/tmp/p3_structures_numba). Level arrays of other agents' runs made with the shared cache are not checked here.

30. At most 2 worker processes; one worker handles one cell (all definitions of the part, one account each). Cells are processed biggest first; the fixed fallback order if a cell could not finish (forex majors/minors, indices, crosses, then the rest) was not needed unless the failed table says otherwise.

31. Origin O3 (5-day volume node) is computed with the plain-python body of `levels._nodes_by_day` (`.py_func`), which gives identical values to the compiled one on real bars. Reason: the compiled `levels._node` returned wrong, run-dependent values in a process that had earlier run the stage-3 random-benchmark tests (`test_p3_setups_sim.py`: the random-benchmark and runner-end-to-end tests), which made the twin-series no-look-ahead test of Q3-O3-X0a fail in the full suite. It was not a look-ahead of the origin (the test passes alone, with a fresh cache and, after this change, in the full suite); the cause of the compiled function's state (suspected memory corruption by a numba kernel of the benchmark) was not found and should be looked at by whoever owns `p3_setups/sim/randbench.py` and `levels.py`.

32. Memory: definitions of a cell run one after the other, everything of a definition is released before the next, each worker's address space is capped (4 GB) so that a runaway definition would be listed as failed instead of being killed. Peak resident memory per definition is in the account table (`peak_rss_gb`). The out-of-memory kill of run P3-0042 could not be reproduced (all 32 Q3 definitions on each H1 cell, alone, peaked at about 1.2 GB); P3-0042 is marked failed and never quoted.

33. Account-size variant (programme v1.11, Q2 and Q3): the share of first fills declined for minimum volume of a definition x cell in the 10,000 USD run = declined runs of consecutive bars (`skip_min_volume_runs`) / (declined runs + episodes started). Definitions x cells with a share of at least 0.9 are run again on 100,000 USD, all else equal, named with the suffix `-100k`, counted toward N, with their own registry rows. R per episode does not depend on the account size. A `-100k` survivor is not a candidate for a 10,000 USD account. The share for every definition x cell is in the `selection` table.

34. No random-order benchmark and no vault or test data are used in this stage; part A passers are reported with their statistics only.

## Q1: run P3-0041

Run footer: `run P3-0041 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

36 definitions x cells tested (12 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.05 passing A and 0.0011 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 36 | 0 | 0 | 0.05 | 0.0011 | 0 |


By trigger and timeframe:

| tf | trigger | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | TA | 12 | 0 | 0 | 0 |
| H1 | TB | 12 | 0 | 0 | 0 |
| H1 | TC | 12 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q1-TA-d0.5-R1 | 6698 | 0.185 | 2.526 | -1.001 | -0.350 | 0.571 | 1392 | 0.207 | 2.412 | -0.973 | -0.273 | 0.647 |
| Q1-TA-d0.5-R2 | 7309 | 0.166 | 1.342 | -0.708 | -0.368 | 0.377 | 1134 | 0.211 | 1.282 | -0.643 | -0.237 | 0.533 |
| Q1-TA-d1-R1 | 11279 | 0.295 | 1.300 | -0.780 | -0.167 | 0.696 | 2362 | 0.303 | 1.416 | -0.759 | -0.100 | 0.811 |
| Q1-TA-d1-R2 | 11196 | 0.196 | 1.404 | -0.567 | -0.180 | 0.605 | 1755 | 0.222 | 1.394 | -0.566 | -0.130 | 0.704 |
| Q1-TB-d0.5-R1 | 8527 | 0.223 | 2.165 | -0.994 | -0.290 | 0.625 | 1252 | 0.222 | 2.688 | -0.981 | -0.166 | 0.782 |
| Q1-TB-d0.5-R2 | 9742 | 0.215 | 1.359 | -0.726 | -0.278 | 0.512 | 822 | 0.218 | 1.287 | -0.838 | -0.376 | 0.427 |
| Q1-TB-d1-R1 | 11239 | 0.304 | 1.121 | -0.743 | -0.177 | 0.657 | 2145 | 0.328 | 1.409 | -0.780 | -0.062 | 0.883 |
| Q1-TB-d1-R2 | 12885 | 0.213 | 1.395 | -0.579 | -0.158 | 0.653 | 1928 | 0.247 | 1.391 | -0.604 | -0.112 | 0.755 |
| Q1-TC-d0.5-R1 | 4675 | 0.182 | 2.660 | -1.015 | -0.346 | 0.583 | 1043 | 0.238 | 3.178 | -1.035 | -0.033 | 0.958 |
| Q1-TC-d0.5-R2 | 4760 | 0.153 | 1.381 | -0.676 | -0.362 | 0.368 | 871 | 0.263 | 1.324 | -0.715 | -0.179 | 0.661 |
| Q1-TC-d1-R1 | 5924 | 0.300 | 1.273 | -0.766 | -0.154 | 0.712 | 1994 | 0.308 | 1.461 | -0.782 | -0.090 | 0.833 |
| Q1-TC-d1-R2 | 6318 | 0.203 | 1.402 | -0.562 | -0.164 | 0.634 | 1959 | 0.246 | 1.401 | -0.585 | -0.097 | 0.780 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q1-TA-d0.5-R1 | H1 | 3 | 8090 | -29098.27 | 99.22 | 7292 | -4.73 | 0 | 702.54 | 0 | 0 | 0 | 2 |
| Q1-TA-d0.5-R2 | H1 | 3 | 8443 | -29335.47 | 99.16 | 7300 | -1.33 | 0 | 9.22 | 0 | 0 | 0 | 0 |
| Q1-TA-d1-R1 | H1 | 3 | 13641 | -27057.25 | 98.43 | 7292 | -2.58 | 0 | 1405.88 | 0 | 0 | 0 | 3 |
| Q1-TA-d1-R2 | H1 | 3 | 12951 | -27735.45 | 98.34 | 7292 | -1.60 | 0 | 385.74 | 0 | 0 | 0 | 1 |
| Q1-TB-d0.5-R1 | H1 | 3 | 9779 | -29133.73 | 99.19 | 7301 | -4.77 | 0 | 1692.09 | 0 | 0 | 0 | 0 |
| Q1-TB-d0.5-R2 | H1 | 3 | 10564 | -29508.68 | 99.12 | 7301 | -1.70 | 0 | 120.91 | 0 | 0 | 0 | 0 |
| Q1-TB-d1-R1 | H1 | 3 | 13384 | -26592.50 | 98.62 | 7301 | -4.00 | 0 | 2839.74 | 0 | 0 | 0 | 1 |
| Q1-TB-d1-R2 | H1 | 3 | 14813 | -27486.83 | 98.48 | 7301 | -4.24 | 0 | 1471.00 | 0 | 0 | 0 | 0 |
| Q1-TC-d0.5-R1 | H1 | 3 | 5718 | -19582.98 | 98.27 | 7300 | -2.19 | 0 | 411.85 | 0 | 0 | 0 | 1 |
| Q1-TC-d0.5-R2 | H1 | 3 | 5631 | -21998.64 | 98.30 | 7298 | -1.19 | 0 | 49.83 | 0 | 0 | 0 | 0 |
| Q1-TC-d1-R1 | H1 | 3 | 7918 | -17719.71 | 95.70 | 7298 | -2.00 | 0 | 862.74 | 0 | 0 | 0 | 3 |
| Q1-TC-d1-R2 | H1 | 3 | 8277 | -19626.53 | 95.58 | 7298 | -2.08 | 0 | 316.35 | 0 | 0 | 0 | 1 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


**Reading note.** In the forex cells equity fell so far in part A that most later first fills were declined for minimum volume, so part B rests on few episodes. From the tables: over the 24 forex definitions x cells the median number of episodes is 2962 in part A and 162 in part B; the median final equity of those accounts is 172 USD (start 10,000, lowest 81) and the median number of fills declined for minimum volume is 39324 (runs of consecutive bars: 0). Read part B of the forex cells with that in mind.


### Q1: share of episodes in which both legs were stopped

| definition | episodes | share_both_stopped | share_both_ended_at_a_loss |
|---|---|---|---|
| Q1-TA-d0.5-R1 | 8090 | 0.996 | 0.759 |
| Q1-TA-d0.5-R2 | 8443 | 0.828 | 0.591 |
| Q1-TA-d1-R1 | 13641 | 0.989 | 0.542 |
| Q1-TA-d1-R2 | 12951 | 0.798 | 0.603 |
| Q1-TB-d0.5-R1 | 9779 | 0.995 | 0.720 |
| Q1-TB-d0.5-R2 | 10564 | 0.785 | 0.679 |
| Q1-TB-d1-R1 | 13384 | 0.984 | 0.506 |
| Q1-TB-d1-R2 | 14813 | 0.780 | 0.638 |
| Q1-TC-d0.5-R1 | 5718 | 0.993 | 0.756 |
| Q1-TC-d0.5-R2 | 5631 | 0.830 | 0.795 |
| Q1-TC-d1-R1 | 7918 | 0.977 | 0.537 |
| Q1-TC-d1-R2 | 8277 | 0.784 | 0.757 |


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (2):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| no_atr | 216 |
| skip_margin | 1536 |
| skip_min_volume | 855539 |
| spread_hour | 388 |


## Q2: run P3-0045

Run footer: `run P3-0045 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

324 definitions x cells tested (12 definitions on 28 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.44 passing A and 0.0101 surviving. Definitions x cells with no episode at all: 60.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=D1 | 180 | 0 | 0 | 0.24 | 0.0056 | 60 |
| tf=H1 | 36 | 0 | 0 | 0.05 | 0.0011 | 0 |
| tf=H4 | 108 | 0 | 0 | 0.15 | 0.0034 | 0 |


By base and timeframe:

| tf | base | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| D1 | B1 | 60 | 0 | 0 | 0 |
| D1 | B2 | 60 | 0 | 0 | 0 |
| D1 | B3 | 60 | 0 | 0 | 60 |
| H1 | B1 | 12 | 0 | 0 | 0 |
| H1 | B2 | 12 | 0 | 0 | 0 |
| H1 | B3 | 12 | 0 | 0 | 0 |
| H4 | B1 | 36 | 0 | 0 | 0 |
| H4 | B2 | 36 | 0 | 0 | 0 |
| H4 | B3 | 36 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5 | 29057 | 0.178 | 4.940 | -1.422 | -0.289 | 0.752 | 10785 | 0.188 | 5.007 | -1.457 | -0.241 | 0.796 |
| Q2-B1-g1 | 30979 | 0.150 | 4.344 | -1.087 | -0.270 | 0.707 | 11944 | 0.157 | 4.610 | -1.138 | -0.233 | 0.757 |
| Q2-B1-noadd0.125 | 40161 | 0.290 | 1.373 | -0.784 | -0.158 | 0.715 | 16275 | 0.299 | 1.446 | -0.807 | -0.132 | 0.766 |
| Q2-B1-noadd0.5 | 30735 | 0.297 | 1.343 | -0.779 | -0.149 | 0.729 | 9295 | 0.303 | 1.406 | -0.798 | -0.130 | 0.766 |
| Q2-B2-g0.5 | 19384 | 0.153 | 6.699 | -1.618 | -0.347 | 0.747 | 7791 | 0.155 | 7.432 | -1.640 | -0.237 | 0.829 |
| Q2-B2-g1 | 20238 | 0.120 | 6.242 | -1.245 | -0.347 | 0.683 | 8100 | 0.127 | 6.940 | -1.270 | -0.227 | 0.795 |
| Q2-B2-noadd0.125 | 25909 | 0.260 | 1.851 | -0.932 | -0.208 | 0.698 | 10095 | 0.249 | 2.102 | -0.976 | -0.208 | 0.716 |
| Q2-B2-noadd0.5 | 19638 | 0.263 | 1.856 | -0.932 | -0.199 | 0.710 | 5899 | 0.261 | 2.012 | -0.968 | -0.191 | 0.734 |
| Q2-B3-g0.5 | 8161 | 0.161 | 5.200 | -1.272 | -0.233 | 0.782 | 5159 | 0.152 | 5.491 | -1.311 | -0.276 | 0.752 |
| Q2-B3-g1 | 8303 | 0.131 | 4.832 | -0.958 | -0.198 | 0.761 | 5270 | 0.126 | 4.836 | -1.012 | -0.273 | 0.691 |
| Q2-B3-noadd0.125 | 8380 | 0.233 | 1.813 | -0.695 | -0.109 | 0.795 | 5409 | 0.236 | 1.742 | -0.712 | -0.132 | 0.758 |
| Q2-B3-noadd0.5 | 8592 | 0.237 | 1.793 | -0.692 | -0.104 | 0.804 | 5218 | 0.238 | 1.738 | -0.713 | -0.129 | 0.762 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5 | D1 | 15 | 9043 | -10121.35 | 55.57 | 10163 | -2.35 | 0 | 14218.98 | 10470 | 0 | 23859 | 132 |
| Q2-B1-g1 | D1 | 15 | 9327 | -14797.19 | 51.36 | 10163 | -1.39 | 0 | 11986.16 | 9688 | 0 | 23701 | 130 |
| Q2-B1-noadd0.125 | D1 | 15 | 9093 | -5540.14 | 37.96 | 10163 | -0.61 | 0 | 6109.21 | 6882 | 0 | 24059 | 159 |
| Q2-B1-noadd0.5 | D1 | 15 | 14499 | -29513.50 | 79.05 | 10163 | -2.56 | 0 | 30658.56 | 12093 | 0 | 4375 | 116 |
| Q2-B2-g0.5 | D1 | 15 | 5018 | -11737.90 | 40.46 | 10163 | -2.39 | 0 | 14115.44 | 4976 | 0 | 12945 | 89 |
| Q2-B2-g1 | D1 | 15 | 5224 | -12370.14 | 43.09 | 10163 | -1.39 | 0 | 11369.48 | 4705 | 0 | 12932 | 94 |
| Q2-B2-noadd0.125 | D1 | 15 | 4429 | -2746.54 | 41.32 | 9225 | -2.03 | 0 | 5888.61 | 2959 | 0 | 13256 | 120 |
| Q2-B2-noadd0.5 | D1 | 15 | 7344 | -23704.92 | 66.26 | 9225 | -3.77 | 0 | 28846.34 | 5855 | 0 | 1284 | 101 |
| Q2-B3-g0.5 | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B3-g1 | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B3-noadd0.125 | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B3-noadd0.5 | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B1-g0.5 | H1 | 3 | 15177 | -25800.64 | 94.09 | 7301 | -2.36 | 0 | 1588.87 | 0 | 0 | 279863 | 1 |
| Q2-B1-g1 | H1 | 3 | 16289 | -25521.57 | 93.18 | 7292 | -2.30 | 0 | 1403.76 | 0 | 0 | 277768 | 1 |
| Q2-B1-noadd0.125 | H1 | 3 | 21974 | -23711.21 | 90.32 | 7301 | -1.06 | 0 | 1041.24 | 0 | 0 | 262121 | 2 |
| Q2-B1-noadd0.5 | H1 | 3 | 10633 | -29335.72 | 99.02 | 7301 | -3.76 | 0 | 1098.01 | 0 | 0 | 285796 | 0 |
| Q2-B2-g0.5 | H1 | 3 | 11096 | -23687.13 | 90.84 | 7291 | -2.69 | 0 | 2004.74 | 0 | 0 | 157381 | 0 |
| Q2-B2-g1 | H1 | 3 | 11754 | -23652.77 | 90.29 | 7292 | -2.11 | 0 | 1716.88 | 0 | 0 | 156203 | 0 |
| Q2-B2-noadd0.125 | H1 | 3 | 16945 | -22411.24 | 87.22 | 7299 | -1.03 | 0 | 1171.60 | 0 | 0 | 137026 | 2 |
| Q2-B2-noadd0.5 | H1 | 3 | 7846 | -29104.79 | 98.49 | 7294 | -2.46 | 0 | 1096.36 | 0 | 6 | 160923 | 0 |
| Q2-B3-g0.5 | H1 | 3 | 9728 | -12820.96 | 73.53 | 7268 | -0.92 | 0 | 980.22 | 0 | 0 | 1407 | 0 |
| Q2-B3-g1 | H1 | 3 | 9936 | -12477.07 | 70.89 | 7268 | -0.85 | 0 | 861.55 | 0 | 0 | 1016 | 0 |
| Q2-B3-noadd0.125 | H1 | 3 | 10159 | -8566.01 | 52.13 | 7242 | -0.31 | 0 | 581.16 | 0 | 0 | 259 | 0 |
| Q2-B3-noadd0.5 | H1 | 3 | 9998 | -17757.16 | 95.35 | 7242 | -1.50 | 0 | 1343.34 | 0 | 1 | 443 | 0 |
| Q2-B1-g0.5 | H4 | 9 | 15622 | -27853.06 | 69.84 | 7294 | -1.83 | 0 | 7424.49 | 15717 | 0 | 64309 | 63 |
| Q2-B1-g1 | H4 | 9 | 17307 | -28417.23 | 69.74 | 7298 | -2.01 | 0 | 6470.77 | 14672 | 0 | 61306 | 63 |
| Q2-B1-noadd0.125 | H4 | 9 | 25369 | -21948.47 | 65.14 | 7294 | -0.81 | 0 | 4518.04 | 8548 | 0 | 41222 | 94 |
| Q2-B1-noadd0.5 | H4 | 9 | 14898 | -45564.19 | 94.10 | 7294 | -3.24 | 0 | 8206.90 | 16055 | 0 | 58527 | 41 |
| Q2-B2-g0.5 | H4 | 9 | 11061 | -20902.61 | 67.25 | 7276 | -1.47 | 0 | 8723.58 | 8339 | 0 | 32513 | 52 |
| Q2-B2-g1 | H4 | 9 | 11360 | -22277.67 | 66.41 | 7273 | -1.13 | 0 | 7370.85 | 7727 | 0 | 33004 | 52 |
| Q2-B2-noadd0.125 | H4 | 9 | 14630 | -21113.36 | 65.16 | 7285 | -1.13 | 0 | 4316.27 | 3650 | 0 | 19716 | 87 |
| Q2-B2-noadd0.5 | H4 | 9 | 10347 | -41882.23 | 93.10 | 7289 | -4.54 | 0 | 8895.96 | 8806 | 0 | 26453 | 38 |
| Q2-B3-g0.5 | H4 | 9 | 3592 | -11445.77 | 51.39 | 7195 | -0.93 | 0 | 1861.77 | 23 | 0 | 645 | 18 |
| Q2-B3-g1 | H4 | 9 | 3637 | -10186.70 | 49.92 | 7195 | -0.87 | 0 | 1560.69 | 0 | 0 | 567 | 20 |
| Q2-B3-noadd0.125 | H4 | 9 | 3630 | -5615.87 | 25.34 | 7123 | -0.66 | 0 | 948.17 | 0 | 0 | 327 | 20 |
| Q2-B3-noadd0.5 | H4 | 9 | 3812 | -17967.72 | 64.17 | 7196 | -2.67 | 0 | 3319.52 | 128 | 0 | 4 | 20 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q2: with and without adds (pooled over cells, per base and timeframe)

`g0.5` and `g1` add every 0.5 A or 1 A at 0.125% per unit (up to 4 units); `noadd0.125` and `noadd0.5` are the same base entry without adds at 0.125% and 0.5% risk.


| base | tf | variant | n_A | mean_r_A_weighted | n_B | mean_r_B_weighted | net_usd_sum | max_dd_pct_worst | worst_episode_pct | financing_paid_usd |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | D1 | g0.5 | 5392 | -0.057 | 3651 | -0.283 | -10121.35 | 55.57 | -2.35 | 14218.98 |
| B1 | D1 | g1 | 5546 | -0.101 | 3781 | -0.243 | -14797.19 | 51.36 | -1.39 | 11986.16 |
| B1 | D1 | noadd0.125 | 5455 | -0.006 | 3638 | -0.129 | -5540.14 | 37.96 | -0.61 | 6109.21 |
| B1 | D1 | noadd0.5 | 9354 | -0.040 | 5145 | -0.138 | -29513.50 | 79.05 | -2.56 | 30658.56 |
| B2 | D1 | g0.5 | 2897 | -0.095 | 2121 | -0.311 | -11737.90 | 40.46 | -2.39 | 14115.44 |
| B2 | D1 | g1 | 3021 | -0.161 | 2203 | -0.253 | -12370.14 | 43.09 | -1.39 | 11369.48 |
| B2 | D1 | noadd0.125 | 2575 | 0.049 | 1854 | -0.179 | -2746.54 | 41.32 | -2.03 | 5888.61 |
| B2 | D1 | noadd0.5 | 4521 | -0.035 | 2823 | -0.216 | -23704.92 | 66.26 | -3.77 | 28846.34 |
| B3 | D1 | g0.5 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B3 | D1 | g1 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B3 | D1 | noadd0.125 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B3 | D1 | noadd0.5 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B1 | H1 | g0.5 | 12680 | -0.427 | 2497 | -0.281 | -25800.64 | 94.09 | -2.36 | 1588.87 |
| B1 | H1 | g1 | 13550 | -0.379 | 2739 | -0.301 | -25521.57 | 93.18 | -2.30 | 1403.76 |
| B1 | H1 | noadd0.125 | 18626 | -0.250 | 3348 | -0.190 | -23711.21 | 90.32 | -1.06 | 1041.24 |
| B1 | H1 | noadd0.5 | 9558 | -0.268 | 1075 | -0.118 | -29335.72 | 99.02 | -3.76 | 1098.01 |
| B2 | H1 | g0.5 | 9140 | -0.496 | 1956 | -0.312 | -23687.13 | 90.84 | -2.69 | 2004.74 |
| B2 | H1 | g1 | 9566 | -0.472 | 2188 | -0.283 | -23652.77 | 90.29 | -2.11 | 1716.88 |
| B2 | H1 | noadd0.125 | 13992 | -0.280 | 2953 | -0.250 | -22411.24 | 87.22 | -1.03 | 1171.60 |
| B2 | H1 | noadd0.5 | 6831 | -0.340 | 1015 | -0.167 | -29104.79 | 98.49 | -2.46 | 1096.36 |
| B3 | H1 | g0.5 | 5991 | -0.212 | 3737 | -0.227 | -12820.96 | 73.53 | -0.92 | 980.22 |
| B3 | H1 | g1 | 6103 | -0.188 | 3833 | -0.223 | -12477.07 | 70.89 | -0.85 | 861.55 |
| B3 | H1 | noadd0.125 | 6182 | -0.101 | 3977 | -0.114 | -8566.01 | 52.13 | -0.31 | 581.16 |
| B3 | H1 | noadd0.5 | 6275 | -0.100 | 3723 | -0.114 | -17757.16 | 95.35 | -1.50 | 1343.34 |
| B1 | H4 | g0.5 | 10985 | -0.245 | 4637 | -0.187 | -27853.06 | 69.84 | -1.83 | 7424.49 |
| B1 | H4 | g1 | 11883 | -0.226 | 5424 | -0.192 | -28417.23 | 69.74 | -2.01 | 6470.77 |
| B1 | H4 | noadd0.125 | 16080 | -0.104 | 9289 | -0.113 | -21948.47 | 65.14 | -0.81 | 4518.04 |
| B1 | H4 | noadd0.5 | 11823 | -0.138 | 3075 | -0.122 | -45564.19 | 94.10 | -3.24 | 8206.90 |
| B2 | H4 | g0.5 | 7347 | -0.261 | 3714 | -0.156 | -20902.61 | 67.25 | -1.47 | 8723.58 |
| B2 | H4 | g1 | 7651 | -0.264 | 3709 | -0.179 | -22277.67 | 66.41 | -1.13 | 7370.85 |
| B2 | H4 | noadd0.125 | 9342 | -0.172 | 5288 | -0.195 | -21113.36 | 65.16 | -1.13 | 4316.27 |
| B2 | H4 | noadd0.5 | 8286 | -0.172 | 2061 | -0.167 | -41882.23 | 93.10 | -4.54 | 8895.96 |
| B3 | H4 | g0.5 | 2170 | -0.290 | 1422 | -0.406 | -11445.77 | 51.39 | -0.93 | 1861.77 |
| B3 | H4 | g1 | 2200 | -0.228 | 1437 | -0.408 | -10186.70 | 49.92 | -0.87 | 1560.69 |
| B3 | H4 | noadd0.125 | 2198 | -0.131 | 1432 | -0.181 | -5615.87 | 25.34 | -0.66 | 948.17 |
| B3 | H4 | noadd0.5 | 2317 | -0.113 | 1495 | -0.168 | -17967.72 | 64.17 | -2.67 | 3319.52 |


Mean R is episode-weighted over the cells. Mean R is measured in units of each variant's own first-unit risk, so the 0.5% no-add variant and the 0.125% variants are not directly comparable per R; compare net result and drawdown, which are in USD and percent of the account.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (32):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| D1 | long | fx_major_minor | AUDNZD | not run on the event simulator: conversion: ValueError: conversion series for NZD starts 1994-02-01, after the first bar of AUDNZD (1994-01-03) |
| D1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |
| H4 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H4 |
| H4 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |
| D1 | long | commodity | XAGEUR | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAG' |
| D1 | long | commodity | XAUAUD | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | long | commodity | XAUEUR | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | long | share_us | PYPL.US-24 | excluded (D-034): 24-hour copy of PYPL.US in the same cell |
| D1 | recent | commodity | XAGAUD | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAG' |
| D1 | recent | commodity | XAUCHF | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | recent | commodity | XAUGBP | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | recent | commodity | XAUJPY | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | recent | share_us | ADBE.US-24 | excluded (D-034): 24-hour copy of ADBE.US in the same cell |
| D1 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| D1 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| D1 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |
| D1 | recent | share_us | GOOG.US-24 | excluded (D-034): 24-hour copy of GOOG.US in the same cell |
| D1 | recent | share_us | INTC.US-24 | excluded (D-034): 24-hour copy of INTC.US in the same cell |
| D1 | recent | share_us | JNJ.US-24 | excluded (D-034): 24-hour copy of JNJ.US in the same cell |
| D1 | recent | share_us | KO.US-24 | excluded (D-034): 24-hour copy of KO.US in the same cell |
| D1 | recent | share_us | MSFT.US-24 | excluded (D-034): 24-hour copy of MSFT.US in the same cell |
| D1 | recent | share_us | UBER.US-24 | excluded (D-034): 24-hour copy of UBER.US in the same cell |
| D1 | recent | share_us | UNH.US-24 | excluded (D-034): 24-hour copy of UNH.US in the same cell |
| H4 | recent | commodity | XAUCHF | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| H4 | recent | commodity | XAUGBP | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| H4 | recent | commodity | XAUJPY | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| H4 | recent | commodity | (cell) | fewer than 5 instruments left after the event-simulator checks; cell not run |
| H4 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| H4 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| H4 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| add_skip_min_volume | 101439 |
| add_skip_min_volume_runs | 14156 |
| add_skip_total_cap | 58923 |
| add_skip_total_cap_runs | 15028 |
| skip_margin | 7 |
| skip_margin_runs | 7 |
| skip_min_volume | 4433474 |
| skip_min_volume_runs | 2161054 |
| skip_stop_beyond_4A | 691 |
| skip_total_cap | 245357 |
| skip_total_cap_runs | 126265 |
| spread_hour | 889 |


## Q3: run P3-0044

Run footer: `run P3-0044 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

96 definitions x cells tested (32 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.13 passing A and 0.0030 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 96 | 0 | 0 | 0.13 | 0.0030 | 0 |


By origin and timeframe:

| tf | origin | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | O1 | 24 | 0 | 0 | 0 |
| H1 | O2 | 24 | 0 | 0 | 0 |
| H1 | O3 | 24 | 0 | 0 | 0 |
| H1 | O4 | 24 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X0a | 91 | 0.714 | 0.116 | -0.351 | -0.017 | 0.831 | 33 | 0.697 | 0.087 | -3.056 | -0.865 | 0.066 |
| Q3-O1-La-X0b | 83 | 0.759 | 0.116 | -0.386 | -0.005 | 0.948 | 33 | 0.697 | 0.087 | -3.056 | -0.865 | 0.066 |
| Q3-O1-La-X1 | 122 | 0.549 | 0.105 | -0.873 | -0.336 | 0.147 | 48 | 0.500 | 0.086 | -6.468 | -3.191 | 0.013 |
| Q3-O1-La-X2 | 123 | 0.545 | 0.105 | -0.851 | -0.330 | 0.148 | 49 | 0.490 | 0.086 | -6.200 | -3.122 | 0.013 |
| Q3-O1-Lb-X0a | 45 | 0.733 | 0.180 | -0.433 | 0.017 | 1.145 | 16 | 0.625 | 0.149 | -4.897 | -1.743 | 0.051 |
| Q3-O1-Lb-X0b | 46 | 0.739 | 0.177 | -0.433 | 0.018 | 1.158 | 17 | 0.647 | 0.146 | -4.897 | -1.634 | 0.055 |
| Q3-O1-Lb-X1 | 67 | 0.522 | 0.174 | -1.063 | -0.417 | 0.179 | 30 | 0.400 | 0.149 | -8.469 | -5.022 | 0.012 |
| Q3-O1-Lb-X2 | 67 | 0.522 | 0.172 | -1.055 | -0.414 | 0.178 | 31 | 0.419 | 0.140 | -8.463 | -4.856 | 0.012 |
| Q3-O2-La-X0a | 81 | 0.654 | 0.115 | -0.247 | -0.010 | 0.885 | 32 | 0.500 | 0.176 | -0.183 | -0.004 | 0.961 |
| Q3-O2-La-X0b | 82 | 0.659 | 0.116 | -0.247 | -0.008 | 0.901 | 31 | 0.516 | 0.176 | -0.195 | -0.004 | 0.963 |
| Q3-O2-La-X1 | 94 | 0.564 | 0.106 | -0.544 | -0.177 | 0.253 | 40 | 0.400 | 0.176 | -0.688 | -0.342 | 0.171 |
| Q3-O2-La-X2 | 94 | 0.564 | 0.106 | -0.544 | -0.177 | 0.253 | 40 | 0.400 | 0.176 | -0.688 | -0.342 | 0.171 |
| Q3-O2-Lb-X0a | 36 | 0.639 | 0.197 | -0.413 | -0.023 | 0.843 | 19 | 0.684 | 0.219 | -0.275 | 0.063 | 1.726 |
| Q3-O2-Lb-X0b | 36 | 0.639 | 0.197 | -0.413 | -0.023 | 0.843 | 19 | 0.684 | 0.219 | -0.275 | 0.063 | 1.726 |
| Q3-O2-Lb-X1 | 47 | 0.489 | 0.173 | -0.739 | -0.293 | 0.224 | 28 | 0.464 | 0.219 | -0.950 | -0.407 | 0.200 |
| Q3-O2-Lb-X2 | 47 | 0.489 | 0.173 | -0.739 | -0.293 | 0.224 | 28 | 0.464 | 0.219 | -0.950 | -0.407 | 0.200 |
| Q3-O3-La-X0a | 137 | 0.555 | 0.081 | -0.191 | -0.040 | 0.526 | 49 | 0.510 | 0.063 | -1.645 | -0.774 | 0.040 |
| Q3-O3-La-X0b | 130 | 0.554 | 0.081 | -0.195 | -0.042 | 0.517 | 47 | 0.511 | 0.062 | -1.716 | -0.808 | 0.038 |
| Q3-O3-La-X1 | 180 | 0.411 | 0.068 | -0.735 | -0.405 | 0.065 | 60 | 0.400 | 0.064 | -3.433 | -2.034 | 0.012 |
| Q3-O3-La-X2 | 180 | 0.411 | 0.068 | -0.735 | -0.405 | 0.065 | 60 | 0.400 | 0.064 | -3.433 | -2.034 | 0.012 |
| Q3-O3-Lb-X0a | 79 | 0.633 | 0.104 | -0.257 | -0.029 | 0.696 | 31 | 0.452 | 0.083 | -2.236 | -1.189 | 0.030 |
| Q3-O3-Lb-X0b | 77 | 0.623 | 0.106 | -0.257 | -0.031 | 0.684 | 30 | 0.433 | 0.087 | -2.236 | -1.230 | 0.030 |
| Q3-O3-Lb-X1 | 114 | 0.439 | 0.074 | -0.937 | -0.494 | 0.062 | 49 | 0.286 | 0.090 | -3.651 | -2.582 | 0.010 |
| Q3-O3-Lb-X2 | 114 | 0.439 | 0.074 | -0.937 | -0.494 | 0.062 | 49 | 0.286 | 0.090 | -3.651 | -2.582 | 0.010 |
| Q3-O4-La-X0a | 98 | 0.816 | 0.145 | -0.778 | -0.025 | 0.828 | 33 | 0.697 | 0.129 | -3.115 | -0.854 | 0.095 |
| Q3-O4-La-X0b | 94 | 0.819 | 0.150 | -0.757 | -0.014 | 0.897 | 35 | 0.714 | 0.125 | -3.115 | -0.800 | 0.101 |
| Q3-O4-La-X1 | 155 | 0.516 | 0.129 | -1.139 | -0.484 | 0.121 | 48 | 0.458 | 0.147 | -4.858 | -2.564 | 0.026 |
| Q3-O4-La-X2 | 168 | 0.494 | 0.125 | -1.022 | -0.456 | 0.119 | 56 | 0.446 | 0.143 | -4.084 | -2.197 | 0.028 |
| Q3-O4-Lb-X0a | 64 | 0.766 | 0.195 | -0.735 | -0.023 | 0.868 | 20 | 0.650 | 0.171 | -4.269 | -1.383 | 0.074 |
| Q3-O4-Lb-X0b | 63 | 0.778 | 0.197 | -0.718 | -0.007 | 0.958 | 23 | 0.652 | 0.160 | -3.750 | -1.200 | 0.080 |
| Q3-O4-Lb-X1 | 98 | 0.520 | 0.165 | -1.222 | -0.500 | 0.147 | 37 | 0.378 | 0.179 | -5.510 | -3.357 | 0.020 |
| Q3-O4-Lb-X2 | 105 | 0.495 | 0.161 | -1.106 | -0.479 | 0.142 | 40 | 0.325 | 0.201 | -4.713 | -3.116 | 0.021 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X0a | H1 | 3 | 124 | -850.49 | 11.16 | 6858 | -7.18 | 0 | 38.64 | 0 | 0 | 48214 | 0 |
| Q3-O1-La-X0b | H1 | 3 | 116 | -3974.76 | 54.08 | 6207 | -36.93 | 0 | 183.39 | 0 | 0 | 48271 | 0 |
| Q3-O1-La-X1 | H1 | 3 | 170 | -5701.71 | 55.12 | 6858 | -16.84 | 0 | 30.25 | 0 | 0 | 48270 | 0 |
| Q3-O1-La-X2 | H1 | 3 | 172 | -5677.14 | 55.02 | 6858 | -16.81 | 0 | 29.51 | 0 | 0 | 48273 | 0 |
| Q3-O1-Lb-X0a | H1 | 3 | 61 | -712.10 | 10.69 | 4531 | -7.07 | 0 | 31.76 | 0 | 0 | 20214 | 0 |
| Q3-O1-Lb-X0b | H1 | 3 | 63 | -3510.95 | 51.90 | 4488 | -35.74 | 0 | 174.28 | 0 | 0 | 20208 | 0 |
| Q3-O1-Lb-X1 | H1 | 3 | 97 | -5167.42 | 50.05 | 6858 | -15.34 | 0 | 25.42 | 0 | 0 | 20249 | 0 |
| Q3-O1-Lb-X2 | H1 | 3 | 98 | -5155.07 | 49.97 | 6858 | -15.32 | 0 | 24.72 | 0 | 0 | 20249 | 0 |
| Q3-O2-La-X0a | H1 | 3 | 113 | -50.33 | 2.31 | 6127 | -1.75 | 0 | 25.41 | 0 | 0 | 18399 | 0 |
| Q3-O2-La-X0b | H1 | 3 | 113 | -224.00 | 11.02 | 6127 | -8.34 | 0 | 126.22 | 0 | 0 | 18402 | 0 |
| Q3-O2-La-X1 | H1 | 3 | 134 | -1100.32 | 11.42 | 6127 | -1.40 | 0 | 20.64 | 0 | 0 | 18407 | 0 |
| Q3-O2-La-X2 | H1 | 3 | 134 | -1100.32 | 11.42 | 6127 | -1.40 | 0 | 20.64 | 0 | 0 | 18407 | 0 |
| Q3-O2-Lb-X0a | H1 | 3 | 55 | -8.52 | 2.12 | 2338 | -1.67 | 0 | 20.23 | 0 | 0 | 5683 | 0 |
| Q3-O2-Lb-X0b | H1 | 3 | 55 | -48.40 | 10.14 | 2338 | -8.00 | 0 | 101.25 | 0 | 0 | 5682 | 0 |
| Q3-O2-Lb-X1 | H1 | 3 | 75 | -920.38 | 9.84 | 2338 | -1.32 | 0 | 16.78 | 0 | 0 | 5685 | 0 |
| Q3-O2-Lb-X2 | H1 | 3 | 75 | -920.38 | 9.84 | 2338 | -1.32 | 0 | 16.78 | 0 | 0 | 5685 | 0 |
| Q3-O3-La-X0a | H1 | 3 | 186 | -1299.25 | 12.56 | 6858 | -9.27 | 0 | 44.77 | 0 | 0 | 47531 | 0 |
| Q3-O3-La-X0b | H1 | 3 | 177 | -6476.55 | 63.33 | 6858 | -52.65 | 0 | 206.47 | 0 | 0 | 47564 | 0 |
| Q3-O3-La-X1 | H1 | 3 | 240 | -5953.90 | 54.53 | 6858 | -17.41 | 0 | 34.19 | 0 | 0 | 47560 | 0 |
| Q3-O3-La-X2 | H1 | 3 | 240 | -5953.90 | 54.53 | 6858 | -17.41 | 0 | 34.19 | 0 | 0 | 47560 | 0 |
| Q3-O3-Lb-X0a | H1 | 3 | 110 | -1091.86 | 12.09 | 3907 | -9.10 | 0 | 37.74 | 0 | 0 | 24730 | 0 |
| Q3-O3-Lb-X0b | H1 | 3 | 107 | -5496.77 | 58.09 | 4446 | -48.33 | 0 | 187.26 | 0 | 0 | 24736 | 0 |
| Q3-O3-Lb-X1 | H1 | 3 | 163 | -5637.65 | 53.54 | 6319 | -17.04 | 0 | 27.56 | 0 | 0 | 24739 | 0 |
| Q3-O3-Lb-X2 | H1 | 3 | 163 | -5637.65 | 53.54 | 6319 | -17.04 | 0 | 27.56 | 0 | 0 | 24739 | 0 |
| Q3-O4-La-X0a | H1 | 3 | 131 | -901.33 | 12.49 | 4529 | -6.75 | 0 | 105.63 | 0 | 0 | 74715 | 1 |
| Q3-O4-La-X0b | H1 | 3 | 129 | -4368.92 | 60.26 | 4529 | -36.82 | 0 | 568.07 | 0 | 0 | 74780 | 1 |
| Q3-O4-La-X1 | H1 | 3 | 203 | -5950.92 | 55.33 | 6137 | -17.59 | 0 | 55.12 | 0 | 0 | 74828 | 0 |
| Q3-O4-La-X2 | H1 | 3 | 224 | -6015.58 | 55.82 | 6858 | -17.80 | 0 | 52.79 | 0 | 0 | 74856 | 0 |
| Q3-O4-Lb-X0a | H1 | 3 | 84 | -864.24 | 12.16 | 4529 | -6.70 | 0 | 92.96 | 0 | 0 | 51708 | 1 |
| Q3-O4-Lb-X0b | H1 | 3 | 86 | -3941.47 | 58.84 | 4529 | -35.86 | 0 | 501.26 | 0 | 0 | 51714 | 1 |
| Q3-O4-Lb-X1 | H1 | 3 | 135 | -5252.60 | 50.72 | 6851 | -16.20 | 0 | 48.85 | 0 | 0 | 51806 | 0 |
| Q3-O4-Lb-X2 | H1 | 3 | 145 | -5283.52 | 50.91 | 6851 | -16.25 | 0 | 44.21 | 0 | 0 | 51817 | 0 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q3: worst-case exits, largest floating loss, skipped first fills

| definition | episodes | share_worst_case_exit | stopout_episodes | largest_floating_loss_usd | largest_floating_loss_pct_of_balance | cap8_runs | rungs_declined_margin |
|---|---|---|---|---|---|---|---|
| Q3-O1-La-X0a | 124 | 0.000 | 0 | -1003.02 | -10.17 | 0 | 0 |
| Q3-O1-La-X0b | 116 | 0.000 | 0 | -5015.10 | -52.31 | 0 | 0 |
| Q3-O1-La-X1 | 170 | 0.324 | 0 | -42.42 | -0.43 | 0 | 0 |
| Q3-O1-La-X2 | 172 | 0.297 | 0 | -42.42 | -0.43 | 0 | 0 |
| Q3-O1-Lb-X0a | 61 | 0.000 | 0 | -999.30 | -10.03 | 0 | 0 |
| Q3-O1-Lb-X0b | 63 | 0.000 | 0 | -4996.49 | -50.70 | 0 | 0 |
| Q3-O1-Lb-X1 | 97 | 0.443 | 0 | -38.16 | -0.38 | 0 | 0 |
| Q3-O1-Lb-X2 | 98 | 0.408 | 0 | -38.16 | -0.38 | 0 | 0 |
| Q3-O2-La-X0a | 113 | 0.000 | 0 | -324.59 | -3.21 | 0 | 0 |
| Q3-O2-La-X0b | 113 | 0.000 | 0 | -1622.95 | -15.33 | 0 | 0 |
| Q3-O2-La-X1 | 134 | 0.194 | 0 | -34.27 | -0.34 | 0 | 0 |
| Q3-O2-La-X2 | 134 | 0.194 | 0 | -34.27 | -0.34 | 0 | 0 |
| Q3-O2-Lb-X0a | 55 | 0.000 | 0 | -317.17 | -3.14 | 0 | 0 |
| Q3-O2-Lb-X0b | 55 | 0.000 | 0 | -1585.83 | -15.01 | 0 | 0 |
| Q3-O2-Lb-X1 | 75 | 0.293 | 0 | -35.54 | -0.35 | 0 | 0 |
| Q3-O2-Lb-X2 | 75 | 0.293 | 0 | -35.54 | -0.35 | 0 | 0 |
| Q3-O3-La-X0a | 186 | 0.000 | 0 | -1002.70 | -10.31 | 0 | 0 |
| Q3-O3-La-X0b | 177 | 0.000 | 0 | -5013.52 | -58.61 | 0 | 0 |
| Q3-O3-La-X1 | 240 | 0.271 | 0 | -46.24 | -0.47 | 0 | 0 |
| Q3-O3-La-X2 | 240 | 0.271 | 0 | -46.24 | -0.47 | 0 | 0 |
| Q3-O3-Lb-X0a | 110 | 0.000 | 0 | -998.99 | -10.13 | 0 | 0 |
| Q3-O3-Lb-X0b | 107 | 0.000 | 0 | -4994.92 | -53.82 | 0 | 0 |
| Q3-O3-Lb-X1 | 163 | 0.350 | 0 | -40.16 | -0.40 | 0 | 0 |
| Q3-O3-Lb-X2 | 163 | 0.350 | 0 | -40.16 | -0.40 | 0 | 0 |
| Q3-O4-La-X0a | 131 | 0.000 | 0 | -1001.17 | -10.28 | 0 | 0 |
| Q3-O4-La-X0b | 129 | 0.000 | 0 | -5005.83 | -56.06 | 0 | 0 |
| Q3-O4-La-X1 | 203 | 0.419 | 0 | -46.00 | -0.47 | 0 | 0 |
| Q3-O4-La-X2 | 224 | 0.362 | 0 | -46.00 | -0.47 | 0 | 0 |
| Q3-O4-Lb-X0a | 84 | 0.000 | 0 | -997.45 | -10.21 | 0 | 0 |
| Q3-O4-Lb-X0b | 86 | 0.000 | 0 | -4987.22 | -54.69 | 0 | 0 |
| Q3-O4-Lb-X1 | 135 | 0.452 | 0 | -43.35 | -0.53 | 0 | 0 |
| Q3-O4-Lb-X2 | 145 | 0.407 | 0 | -43.35 | -0.53 | 0 | 0 |


By exit rule (all origins and ladders pooled):

| exit | episodes | share_worst_case_exit | largest_floating_loss_usd | largest_floating_loss_pct_of_balance |
|---|---|---|---|---|
| X0a | 864 | 0.000 | -1003.02 | -10.31 |
| X0b | 846 | 0.000 | -5015.10 | -58.61 |
| X1 | 1217 | 0.340 | -46.24 | -0.53 |
| X2 | 1251 | 0.321 | -46.24 | -0.53 |


The largest floating loss is the worst over the cells (each cell has its own account).


**X0a and X0b cannot become candidates under PLAN.md section 2** (no stop: the loss of an episode is not bounded at entry). They are reported for information only.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (2):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| skip_min_volume | 15811635 |
| skip_min_volume_runs | 1165681 |


## Q2_100k: run P3-0048

Run footer: `run P3-0048 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

**ACCOUNT OF 100,000 USD.** These are the definitions of Q2 that were run again in the cells where at least 90% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.

### Tested, passed A, survivors, expected by chance

28 definitions x cells tested (8 definitions on 5 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.04 passing A and 0.0009 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=D1 | 13 | 0 | 0 | 0.02 | 0.0004 | 0 |
| tf=H1 | 15 | 0 | 0 | 0.02 | 0.0005 | 0 |


By base and timeframe:

| tf | base | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| D1 | B1 | 7 | 0 | 0 | 0 |
| D1 | B2 | 6 | 0 | 0 | 0 |
| H1 | B1 | 8 | 0 | 0 | 0 |
| H1 | B2 | 7 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5-100k | 20022 | 0.166 | 4.315 | -1.393 | -0.444 | 0.618 | 2779 | 0.184 | 5.351 | -1.528 | -0.266 | 0.787 |
| Q2-B1-g1-100k | 21731 | 0.134 | 3.785 | -1.042 | -0.396 | 0.561 | 2924 | 0.149 | 4.831 | -1.176 | -0.280 | 0.720 |
| Q2-B1-noadd0.125-100k | 36746 | 0.280 | 1.173 | -0.747 | -0.209 | 0.611 | 4943 | 0.285 | 1.484 | -0.814 | -0.159 | 0.726 |
| Q2-B1-noadd0.5-100k | 10144 | 0.256 | 1.216 | -0.783 | -0.272 | 0.534 | 720 | 0.271 | 2.082 | -0.863 | -0.066 | 0.896 |
| Q2-B2-g0.5-100k | 16038 | 0.153 | 5.692 | -1.595 | -0.478 | 0.646 | 2250 | 0.145 | 7.210 | -1.708 | -0.416 | 0.715 |
| Q2-B2-g1-100k | 16927 | 0.113 | 5.434 | -1.211 | -0.459 | 0.573 | 2221 | 0.118 | 6.646 | -1.343 | -0.404 | 0.659 |
| Q2-B2-noadd0.125-100k | 15000 | 0.261 | 1.695 | -0.929 | -0.244 | 0.645 | 2013 | 0.251 | 2.184 | -1.018 | -0.213 | 0.721 |
| Q2-B2-noadd0.5-100k | 8643 | 0.254 | 1.513 | -0.917 | -0.299 | 0.562 | 776 | 0.256 | 2.631 | -1.063 | -0.115 | 0.854 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5-100k | D1 | 2 | 3233 | -58439.41 | 69.67 | 7504 | -2.44 | 0 | 30233.05 | 0 | 0 | 191 | 10 |
| Q2-B1-g1-100k | D1 | 2 | 3258 | -53716.84 | 63.40 | 7830 | -1.44 | 0 | 25857.59 | 0 | 0 | 188 | 10 |
| Q2-B1-noadd0.125-100k | D1 | 3 | 7352 | -35486.87 | 31.68 | 7504 | -0.62 | 0 | 32056.81 | 0 | 0 | 187 | 24 |
| Q2-B2-g0.5-100k | D1 | 2 | 1680 | -50721.54 | 58.09 | 7818 | -2.70 | 0 | 32056.50 | 0 | 0 | 118 | 10 |
| Q2-B2-g1-100k | D1 | 2 | 1751 | -52318.87 | 53.93 | 7818 | -1.11 | 0 | 23655.77 | 0 | 0 | 115 | 10 |
| Q2-B2-noadd0.125-100k | D1 | 2 | 1452 | -25488.96 | 26.86 | 8015 | -0.77 | 0 | 12915.65 | 0 | 0 | 111 | 11 |
| Q2-B1-g0.5-100k | H1 | 2 | 19568 | -198230.90 | 99.41 | 7292 | -1.36 | 0 | 6373.53 | 0 | 0 | 258406 | 0 |
| Q2-B1-g1-100k | H1 | 2 | 21397 | -198121.90 | 99.30 | 7292 | -1.06 | 0 | 6024.60 | 0 | 0 | 254701 | 0 |
| Q2-B1-noadd0.125-100k | H1 | 2 | 34337 | -197703.40 | 98.96 | 7301 | -1.02 | 0 | 5373.64 | 0 | 0 | 222427 | 1 |
| Q2-B1-noadd0.5-100k | H1 | 2 | 10864 | -199625.30 | 99.90 | 7301 | -3.06 | 0 | 5332.33 | 0 | 0 | 273219 | 0 |
| Q2-B2-g0.5-100k | H1 | 2 | 16608 | -197798.10 | 99.08 | 7291 | -2.04 | 0 | 9260.68 | 0 | 0 | 136728 | 0 |
| Q2-B2-g1-100k | H1 | 2 | 17397 | -197673.30 | 98.99 | 7291 | -1.09 | 0 | 7628.23 | 0 | 0 | 134977 | 0 |
| Q2-B2-noadd0.125-100k | H1 | 1 | 15561 | -98605.60 | 98.63 | 7294 | -1.05 | 0 | 3238.35 | 0 | 0 | 69029 | 0 |
| Q2-B2-noadd0.5-100k | H1 | 2 | 9419 | -199540.80 | 99.85 | 7294 | -4.31 | 0 | 5671.14 | 0 | 7 | 148907 | 0 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q2: with and without adds (pooled over cells, per base and timeframe)

`g0.5` and `g1` add every 0.5 A or 1 A at 0.125% per unit (up to 4 units); `noadd0.125` and `noadd0.5` are the same base entry without adds at 0.125% and 0.5% risk.


| base | tf | variant | n_A | mean_r_A_weighted | n_B | mean_r_B_weighted | net_usd_sum | max_dd_pct_worst | worst_episode_pct | financing_paid_usd |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | D1 | g0.5 | 2248 | -0.285 | 985 | -0.237 | -58439.41 | 69.67 | -2.44 | 30233.05 |
| B1 | D1 | g1 | 2262 | -0.240 | 996 | -0.217 | -53716.84 | 63.40 | -1.44 | 25857.59 |
| B1 | D1 | noadd0.125 | 5075 | -0.029 | 2277 | -0.088 | -35486.87 | 31.68 | -0.62 | 32056.81 |
| B2 | D1 | g0.5 | 1159 | -0.248 | 521 | -0.538 | -50721.54 | 58.09 | -2.70 | 32056.50 |
| B2 | D1 | g1 | 1203 | -0.240 | 548 | -0.533 | -52318.87 | 53.93 | -1.11 | 23655.77 |
| B2 | D1 | noadd0.125 | 1001 | -0.144 | 451 | -0.233 | -25488.96 | 26.86 | -0.77 | 12915.65 |
| B1 | H1 | g0.5 | 17774 | -0.464 | 1794 | -0.281 | -198230.90 | 99.41 | -1.36 | 6373.53 |
| B1 | H1 | g1 | 19469 | -0.414 | 1928 | -0.313 | -198121.90 | 99.30 | -1.06 | 6024.60 |
| B1 | H1 | noadd0.125 | 31671 | -0.238 | 2666 | -0.220 | -197703.40 | 98.96 | -1.02 | 5373.64 |
| B1 | H1 | noadd0.5 | 10144 | -0.272 | 720 | -0.066 | -199625.30 | 99.90 | -3.06 | 5332.33 |
| B2 | H1 | g0.5 | 14879 | -0.496 | 1729 | -0.379 | -197798.10 | 99.08 | -2.04 | 9260.68 |
| B2 | H1 | g1 | 15724 | -0.475 | 1673 | -0.362 | -197673.30 | 98.99 | -1.09 | 7628.23 |
| B2 | H1 | noadd0.125 | 13999 | -0.251 | 1562 | -0.207 | -98605.60 | 98.63 | -1.05 | 3238.35 |
| B2 | H1 | noadd0.5 | 8643 | -0.299 | 776 | -0.115 | -199540.80 | 99.85 | -4.31 | 5671.14 |


Mean R is episode-weighted over the cells. Mean R is measured in units of each variant's own first-unit risk, so the 0.5% no-add variant and the 0.125% variants are not directly comparable per R; compare net result and drawdown, which are in USD and percent of the account.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (5):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| D1 | long | fx_major_minor | AUDNZD | not run on the event simulator: conversion: ValueError: conversion series for NZD starts 1994-02-01, after the first bar of AUDNZD (1994-01-03) |
| D1 | recent | commodity | XAGAUD | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAG' |
| D1 | recent | commodity | XAUCHF | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | recent | commodity | XAUGBP | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |
| D1 | recent | commodity | XAUJPY | not run on the event simulator: conversion: KeyError: 'no USD pair is defined for currency XAU' |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| add_skip_min_volume | 51610 |
| add_skip_min_volume_runs | 7651 |
| skip_margin | 7 |
| skip_margin_runs | 7 |
| skip_min_volume | 3060595 |
| skip_min_volume_runs | 1491653 |


## Q3_100k: run P3-0046

Run footer: `run P3-0046 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

**ACCOUNT OF 100,000 USD.** These are the definitions of Q3 that were run again in the cells where at least 90% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.

### Tested, passed A, survivors, expected by chance

96 definitions x cells tested (32 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.13 passing A and 0.0030 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 96 | 0 | 0 | 0.13 | 0.0030 | 0 |


By origin and timeframe:

| tf | origin | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | O1 | 24 | 0 | 0 | 0 |
| H1 | O2 | 24 | 0 | 0 | 0 |
| H1 | O3 | 24 | 0 | 0 | 0 |
| H1 | O4 | 24 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X0a-100k | 5328 | 0.705 | 0.072 | -0.169 | 0.001 | 1.014 | 3132 | 0.698 | 0.071 | -0.219 | -0.017 | 0.747 |
| Q3-O1-La-X0b-100k | 5320 | 0.705 | 0.072 | -0.169 | 0.000 | 1.009 | 3126 | 0.700 | 0.071 | -0.221 | -0.016 | 0.752 |
| Q3-O1-La-X1-100k | 5742 | 0.689 | 0.075 | -0.245 | -0.024 | 0.682 | 2663 | 0.656 | 0.074 | -0.940 | -0.274 | 0.150 |
| Q3-O1-La-X2-100k | 5919 | 0.690 | 0.074 | -0.239 | -0.023 | 0.694 | 2727 | 0.653 | 0.073 | -0.909 | -0.268 | 0.151 |
| Q3-O1-Lb-X0a-100k | 2701 | 0.679 | 0.091 | -0.168 | 0.008 | 1.144 | 1759 | 0.678 | 0.090 | -0.247 | -0.018 | 0.770 |
| Q3-O1-Lb-X0b-100k | 2699 | 0.678 | 0.091 | -0.168 | 0.008 | 1.144 | 1759 | 0.678 | 0.090 | -0.247 | -0.018 | 0.770 |
| Q3-O1-Lb-X1-100k | 2973 | 0.659 | 0.096 | -0.279 | -0.032 | 0.667 | 1597 | 0.617 | 0.094 | -1.455 | -0.499 | 0.104 |
| Q3-O1-Lb-X2-100k | 3031 | 0.660 | 0.096 | -0.273 | -0.030 | 0.681 | 1624 | 0.618 | 0.094 | -1.387 | -0.473 | 0.109 |
| Q3-O2-La-X0a-100k | 4870 | 0.546 | 0.057 | -0.068 | 0.000 | 1.000 | 3178 | 0.535 | 0.063 | -0.103 | -0.014 | 0.701 |
| Q3-O2-La-X0b-100k | 4871 | 0.546 | 0.057 | -0.068 | 0.000 | 1.001 | 3171 | 0.536 | 0.063 | -0.102 | -0.014 | 0.707 |
| Q3-O2-La-X1-100k | 4919 | 0.541 | 0.056 | -0.084 | -0.008 | 0.795 | 3275 | 0.515 | 0.062 | -0.253 | -0.091 | 0.262 |
| Q3-O2-La-X2-100k | 4919 | 0.541 | 0.056 | -0.084 | -0.008 | 0.795 | 3275 | 0.515 | 0.062 | -0.253 | -0.091 | 0.262 |
| Q3-O2-Lb-X0a-100k | 1718 | 0.541 | 0.078 | -0.073 | 0.009 | 1.267 | 1213 | 0.503 | 0.083 | -0.139 | -0.027 | 0.605 |
| Q3-O2-Lb-X0b-100k | 1719 | 0.541 | 0.078 | -0.073 | 0.009 | 1.269 | 1213 | 0.503 | 0.083 | -0.139 | -0.027 | 0.605 |
| Q3-O2-Lb-X1-100k | 1744 | 0.534 | 0.075 | -0.097 | -0.005 | 0.887 | 1325 | 0.457 | 0.081 | -0.443 | -0.203 | 0.155 |
| Q3-O2-Lb-X2-100k | 1744 | 0.534 | 0.075 | -0.097 | -0.005 | 0.887 | 1325 | 0.457 | 0.081 | -0.443 | -0.203 | 0.155 |
| Q3-O3-La-X0a-100k | 8790 | 0.554 | 0.054 | -0.102 | -0.016 | 0.659 | 5433 | 0.543 | 0.056 | -0.135 | -0.031 | 0.497 |
| Q3-O3-La-X0b-100k | 8166 | 0.558 | 0.055 | -0.100 | -0.013 | 0.702 | 1765 | 0.543 | 0.057 | -0.225 | -0.072 | 0.302 |
| Q3-O3-La-X1-100k | 8956 | 0.542 | 0.055 | -0.149 | -0.038 | 0.437 | 4128 | 0.520 | 0.056 | -0.411 | -0.168 | 0.147 |
| Q3-O3-La-X2-100k | 8964 | 0.542 | 0.055 | -0.149 | -0.038 | 0.438 | 4129 | 0.520 | 0.056 | -0.411 | -0.168 | 0.147 |
| Q3-O3-Lb-X0a-100k | 5109 | 0.559 | 0.055 | -0.098 | -0.012 | 0.712 | 3252 | 0.536 | 0.057 | -0.152 | -0.040 | 0.432 |
| Q3-O3-Lb-X0b-100k | 5026 | 0.560 | 0.055 | -0.096 | -0.012 | 0.726 | 1930 | 0.539 | 0.055 | -0.179 | -0.053 | 0.356 |
| Q3-O3-Lb-X1-100k | 5265 | 0.547 | 0.055 | -0.156 | -0.041 | 0.426 | 2619 | 0.499 | 0.056 | -0.680 | -0.313 | 0.082 |
| Q3-O3-Lb-X2-100k | 5268 | 0.547 | 0.055 | -0.156 | -0.041 | 0.426 | 2619 | 0.499 | 0.056 | -0.679 | -0.313 | 0.082 |
| Q3-O4-La-X0a-100k | 4330 | 0.770 | 0.115 | -0.430 | -0.010 | 0.897 | 2289 | 0.743 | 0.126 | -0.477 | -0.029 | 0.760 |
| Q3-O4-La-X0b-100k | 4061 | 0.778 | 0.116 | -0.440 | -0.008 | 0.922 | 1424 | 0.756 | 0.128 | -0.510 | -0.028 | 0.773 |
| Q3-O4-La-X1-100k | 5052 | 0.693 | 0.122 | -0.622 | -0.106 | 0.444 | 1480 | 0.599 | 0.132 | -1.373 | -0.471 | 0.143 |
| Q3-O4-La-X2-100k | 6107 | 0.633 | 0.119 | -0.453 | -0.091 | 0.454 | 1691 | 0.558 | 0.123 | -1.099 | -0.417 | 0.141 |
| Q3-O4-Lb-X0a-100k | 3054 | 0.733 | 0.130 | -0.385 | -0.008 | 0.923 | 1799 | 0.727 | 0.139 | -0.440 | -0.019 | 0.842 |
| Q3-O4-Lb-X0b-100k | 3014 | 0.733 | 0.131 | -0.384 | -0.006 | 0.938 | 1723 | 0.732 | 0.138 | -0.444 | -0.018 | 0.851 |
| Q3-O4-Lb-X1-100k | 3704 | 0.653 | 0.140 | -0.569 | -0.106 | 0.464 | 1683 | 0.621 | 0.142 | -1.306 | -0.407 | 0.178 |
| Q3-O4-Lb-X2-100k | 4554 | 0.590 | 0.137 | -0.410 | -0.087 | 0.480 | 2001 | 0.562 | 0.141 | -0.956 | -0.340 | 0.189 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X0a-100k | H1 | 3 | 8460 | -21320.18 | 17.76 | 6103 | -2.05 | 0 | 10326.47 | 0 | 0 | 141 | 16 |
| Q3-O1-La-X0b-100k | H1 | 3 | 8446 | -92480.89 | 63.39 | 6103 | -11.10 | 0 | 50898.00 | 0 | 0 | 290 | 16 |
| Q3-O1-La-X1-100k | H1 | 3 | 8405 | -147061.70 | 95.52 | 6319 | -17.57 | 0 | 7251.89 | 0 | 0 | 4404 | 10 |
| Q3-O1-La-X2-100k | H1 | 3 | 8646 | -146216.90 | 95.64 | 6319 | -17.33 | 0 | 7203.87 | 0 | 0 | 4401 | 10 |
| Q3-O1-Lb-X0a-100k | H1 | 3 | 4460 | -6630.89 | 12.73 | 6074 | -2.57 | 0 | 6254.49 | 0 | 0 | 64 | 12 |
| Q3-O1-Lb-X0b-100k | H1 | 3 | 4458 | -32814.60 | 51.57 | 6074 | -12.75 | 0 | 33870.59 | 0 | 0 | 74 | 12 |
| Q3-O1-Lb-X1-100k | H1 | 3 | 4570 | -155492.60 | 95.34 | 6074 | -17.27 | 0 | 4425.94 | 0 | 0 | 1937 | 9 |
| Q3-O1-Lb-X2-100k | H1 | 3 | 4655 | -154081.10 | 95.16 | 6074 | -17.13 | 0 | 4398.44 | 0 | 0 | 1939 | 9 |
| Q3-O2-La-X0a-100k | H1 | 3 | 8048 | -19006.63 | 15.04 | 5136 | -3.13 | 0 | 2752.53 | 0 | 0 | 104 | 0 |
| Q3-O2-La-X0b-100k | H1 | 3 | 8042 | -86271.02 | 59.78 | 5136 | -18.91 | 0 | 13062.87 | 0 | 0 | 120 | 0 |
| Q3-O2-La-X1-100k | H1 | 3 | 8194 | -100431.84 | 59.87 | 5136 | -2.62 | 0 | 2372.43 | 0 | 0 | 188 | 0 |
| Q3-O2-La-X2-100k | H1 | 3 | 8194 | -100431.84 | 59.87 | 5136 | -2.62 | 0 | 2372.43 | 0 | 0 | 188 | 0 |
| Q3-O2-Lb-X0a-100k | H1 | 3 | 2931 | -8821.04 | 11.00 | 2699 | -3.14 | 0 | 1051.08 | 0 | 0 | 36 | 0 |
| Q3-O2-Lb-X0b-100k | H1 | 3 | 2932 | -41990.43 | 45.54 | 2699 | -15.19 | 0 | 5529.55 | 0 | 0 | 34 | 0 |
| Q3-O2-Lb-X1-100k | H1 | 3 | 3069 | -88117.28 | 53.66 | 5630 | -3.14 | 0 | 918.92 | 0 | 0 | 46 | 0 |
| Q3-O2-Lb-X2-100k | H1 | 3 | 3069 | -88117.28 | 53.66 | 5630 | -3.14 | 0 | 918.92 | 0 | 0 | 46 | 0 |
| Q3-O3-La-X0a-100k | H1 | 3 | 14223 | -98966.10 | 49.26 | 7107 | -16.77 | 0 | 7533.11 | 0 | 0 | 363 | 12 |
| Q3-O3-La-X0b-100k | H1 | 3 | 9931 | -214285.30 | 99.76 | 7107 | -86.47 | 6 | 21325.28 | 0 | 0 | 15687 | 1 |
| Q3-O3-La-X1-100k | H1 | 3 | 13084 | -185332.60 | 94.87 | 7107 | -17.64 | 0 | 5522.98 | 0 | 0 | 5677 | 6 |
| Q3-O3-La-X2-100k | H1 | 3 | 13093 | -185249.90 | 94.86 | 7107 | -17.62 | 0 | 5525.82 | 0 | 0 | 5668 | 6 |
| Q3-O3-Lb-X0a-100k | H1 | 3 | 8361 | -70912.44 | 33.71 | 7109 | -16.74 | 0 | 4773.11 | 0 | 0 | 198 | 4 |
| Q3-O3-Lb-X0b-100k | H1 | 3 | 6956 | -188182.10 | 90.51 | 7109 | -74.85 | 0 | 16094.16 | 0 | 0 | 4393 | 1 |
| Q3-O3-Lb-X1-100k | H1 | 3 | 7884 | -175393.60 | 95.46 | 7109 | -17.48 | 0 | 3482.10 | 0 | 0 | 2621 | 2 |
| Q3-O3-Lb-X2-100k | H1 | 3 | 7887 | -175389.10 | 95.44 | 7109 | -17.47 | 0 | 3481.26 | 0 | 0 | 2621 | 2 |
| Q3-O4-La-X0a-100k | H1 | 3 | 6619 | -40068.38 | 42.55 | 6824 | -2.18 | 0 | 22362.42 | 0 | 0 | 213 | 20 |
| Q3-O4-La-X0b-100k | H1 | 3 | 5485 | -101725.66 | 87.31 | 6824 | -10.98 | 0 | 109835.14 | 0 | 0 | 20827 | 12 |
| Q3-O4-La-X1-100k | H1 | 3 | 6532 | -204038.20 | 95.58 | 7124 | -17.64 | 0 | 10113.45 | 0 | 0 | 22259 | 10 |
| Q3-O4-La-X2-100k | H1 | 3 | 7798 | -204030.50 | 95.60 | 7201 | -16.99 | 0 | 9217.66 | 0 | 0 | 23713 | 10 |
| Q3-O4-Lb-X0a-100k | H1 | 3 | 4853 | -23760.57 | 30.60 | 6824 | -2.12 | 0 | 17382.97 | 0 | 0 | 111 | 20 |
| Q3-O4-Lb-X0b-100k | H1 | 3 | 4737 | -64619.06 | 78.94 | 6824 | -10.60 | 0 | 86231.01 | 0 | 0 | 2485 | 20 |
| Q3-O4-Lb-X1-100k | H1 | 3 | 5387 | -183193.20 | 95.20 | 6954 | -16.77 | 0 | 8688.89 | 0 | 0 | 7602 | 13 |
| Q3-O4-Lb-X2-100k | H1 | 3 | 6555 | -183588.00 | 95.29 | 7130 | -16.94 | 0 | 7971.36 | 0 | 0 | 7560 | 13 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q3: worst-case exits, largest floating loss, skipped first fills

| definition | episodes | share_worst_case_exit | stopout_episodes | largest_floating_loss_usd | largest_floating_loss_pct_of_balance | cap8_runs | rungs_declined_margin |
|---|---|---|---|---|---|---|---|
| Q3-O1-La-X0a-100k | 8460 | 0.000 | 0 | -10876.50 | -10.09 | 4362 | 0 |
| Q3-O1-La-X0b-100k | 8446 | 0.000 | 0 | -61824.50 | -42.77 | 4323 | 0 |
| Q3-O1-La-X1-100k | 8405 | 0.085 | 0 | -1452.03 | -1.66 | 4428 | 0 |
| Q3-O1-La-X2-100k | 8646 | 0.066 | 0 | -1452.03 | -1.65 | 4352 | 0 |
| Q3-O1-Lb-X0a-100k | 4460 | 0.000 | 0 | -11278.40 | -10.35 | 1058 | 0 |
| Q3-O1-Lb-X0b-100k | 4458 | 0.000 | 0 | -68853.40 | -45.09 | 1055 | 0 |
| Q3-O1-Lb-X1-100k | 4570 | 0.120 | 0 | -1512.04 | -1.53 | 1088 | 0 |
| Q3-O1-Lb-X2-100k | 4655 | 0.096 | 0 | -1512.04 | -1.53 | 1053 | 0 |
| Q3-O2-La-X0a-100k | 8048 | 0.000 | 0 | -8090.87 | -8.28 | 767 | 0 |
| Q3-O2-La-X0b-100k | 8042 | 0.000 | 0 | -34449.90 | -39.12 | 765 | 0 |
| Q3-O2-La-X1-100k | 8194 | 0.023 | 0 | -1366.59 | -1.36 | 764 | 0 |
| Q3-O2-La-X2-100k | 8194 | 0.023 | 0 | -1366.59 | -1.36 | 764 | 0 |
| Q3-O2-Lb-X0a-100k | 2931 | 0.000 | 0 | -8490.83 | -8.34 | 119 | 0 |
| Q3-O2-Lb-X0b-100k | 2932 | 0.000 | 0 | -39153.90 | -36.62 | 119 | 0 |
| Q3-O2-Lb-X1-100k | 3069 | 0.049 | 0 | -2014.78 | -2.02 | 124 | 0 |
| Q3-O2-Lb-X2-100k | 3069 | 0.049 | 0 | -2014.78 | -2.02 | 124 | 0 |
| Q3-O3-La-X0a-100k | 14223 | 0.000 | 0 | -19381.10 | -23.92 | 3332 | 0 |
| Q3-O3-La-X0b-100k | 9931 | 0.000 | 2 | -34193.70 | -90.74 | 1262 | 54 |
| Q3-O3-La-X1-100k | 13084 | 0.034 | 0 | -1786.90 | -2.16 | 3213 | 0 |
| Q3-O3-La-X2-100k | 13093 | 0.033 | 0 | -1786.90 | -2.16 | 3217 | 0 |
| Q3-O3-Lb-X0a-100k | 8361 | 0.000 | 0 | -21964.20 | -23.79 | 857 | 0 |
| Q3-O3-Lb-X0b-100k | 6956 | 0.000 | 0 | -56597.30 | -87.39 | 650 | 0 |
| Q3-O3-Lb-X1-100k | 7884 | 0.048 | 0 | -1714.61 | -1.78 | 866 | 0 |
| Q3-O3-Lb-X2-100k | 7887 | 0.048 | 0 | -1714.61 | -1.78 | 866 | 0 |
| Q3-O4-La-X0a-100k | 6619 | 0.000 | 0 | -12319.10 | -11.06 | 13354 | 0 |
| Q3-O4-La-X0b-100k | 5485 | 0.000 | 0 | -82519.40 | -51.75 | 4105 | 0 |
| Q3-O4-La-X1-100k | 6532 | 0.205 | 0 | -1749.83 | -2.03 | 7416 | 0 |
| Q3-O4-La-X2-100k | 7798 | 0.123 | 0 | -1591.89 | -2.03 | 7293 | 0 |
| Q3-O4-Lb-X0a-100k | 4853 | 0.000 | 0 | -12335.30 | -11.10 | 6665 | 0 |
| Q3-O4-Lb-X0b-100k | 4737 | 0.000 | 0 | -78524.80 | -49.07 | 5905 | 0 |
| Q3-O4-Lb-X1-100k | 5387 | 0.211 | 0 | -1919.02 | -2.28 | 6232 | 0 |
| Q3-O4-Lb-X2-100k | 6555 | 0.119 | 0 | -1751.53 | -2.08 | 5914 | 0 |


By exit rule (all origins and ladders pooled):

| exit | episodes | share_worst_case_exit | largest_floating_loss_usd | largest_floating_loss_pct_of_balance |
|---|---|---|---|---|
| X0a | 57955 | 0.000 | -21964.20 | -23.92 |
| X0b | 50987 | 0.000 | -82519.40 | -90.74 |
| X1 | 57125 | 0.086 | -2014.78 | -2.28 |
| X2 | 59897 | 0.065 | -2014.78 | -2.16 |


The largest floating loss is the worst over the cells (each cell has its own account).


**X0a and X0b cannot become candidates under PLAN.md section 2** (no stop: the loss of an episode is not bounded at entry). They are reported for information only.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (2):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| skip_min_volume | 2097131 |
| skip_min_volume_runs | 136010 |

# Follow-ups of programme section 3l (v1.16) and structure pyramid / recovery hedge (section 3m, v1.17)

Runs of the follow-up sections: Q2r = P3-0059, Q2r_100k = P3-0068, Q3c = P3-0056, Q3c_100k = P3-0061, Q5 = P3-0075, Q5_100k = P3-0076, Q7 = P3-0074, Q7_100k = P3-0077.

## Numbered decisions, continued

35. Programme v1.16 s3l, rerun of Q2 (P3-0059, 10,000 USD, suffix -r1) and its 100,000 USD step. The first 100,000 USD step (P3-0060) ran 0 of the 10 definitions the rule selected, because the rerun suffix was stripped from the ids twice; it is marked superseded (run.json), its summary row was removed from registry.csv (it had 0 definitions, no detail rows), the bug is fixed and tested and the step was run again as P3-0068 (10 definitions, rule v1.11 applied to the table of P3-0059). P3-0059 and P3-0068 are different runs (different accounts), neither duplicates the other.

36. Metals (I-021): instruments with a metal base (XAU, XAG, XPT, XPD) get their margin from the instrument's own price (`event_sim.METAL_BASES`); for USD-quoted ones no conversion series is needed. The metal crosses (XAUEUR, XAUAUD, XAUCHF, XAUGBP, XAUJPY, XAGEUR, XAGAUD) are included too (programme: 'the Q2 units skipped for no USD pair is defined are run as written'): their profit currency still needs its own series, and the margin in ounces is valued at the cross price converted with that series. This goes one step beyond the wording 'quoted in USD' and is recorded as such. HK50 still cannot run (no HKD series in discovery).

37. Q5 first full run P3-0072 is superseded (run.json, registry rows removed): 46 of its 458 definition x cell failed (all H4, all with adds, 'engine episodes without a strategy record'). Cause: an add order sent at a Friday close waited for the session and filled after the first unit had been stopped at the Monday open gap, which opened an episode the strategy did not record. Fix: an add is declined when no position is open (counter add_skip_stopped_out, counted in the declined adds), test test_q5_an_add_queued_while_the_position_is_stopped_at_the_next_open_gap_is_declined_not_filled_as_an_unrecorded_episode. The run was repeated unchanged as P3-0075 (504 definition x cell, 0 failed). The metal crosses are included in the metal rule.

38. The rerun D-046 is on for every unit (asserted in `data.prepare_cell`: `df.attrs['broken_bar_rule'] == 'D-046'`, run aborts otherwise).

39. Reruns are compared with the published figures on the same definitions and cells; the definition ids of a rerun carry the suffix -r1 (a changed data rule is a new variant) and each rerun definition counts toward N again.

40. Q3 corrected ladder (X1c / X2c, P3-0056 at 10,000 USD, P3-0061 at 100,000 USD for the definitions with at least 90% of first fills declined for minimum volume): the whole ladder is frozen at the first fill, including the rungs that have not filled yet; the target still follows the origin each bar; planned risk unchanged (14 Ad per unit set).

41. Q5 swings and break of structure (BOS): swing high / low of 7 bars, known 3 bars later (s3c, `signals.swings`); the arrays used by the strategies are built so that element i is read only from bar i + 3 on. BOS = a close above the latest KNOWN swing high that has not been broken before; each swing can be broken once, a newer swing replaces the older one as 'latest' (also when it is lower). Short side = mirror image (a close below the latest known unbroken swing low).

42. Q5 trend filter for B4 is the s3c one (`trend_ok` of the signal module: close above the EMA20 of bars 24 times longer and that EMA rising; last completed higher bar only).

43. Q5 initial stop: B3 = S13 structural stop as Q2 (signal bar low - 0.5 A); B4 = latest known swing low - 0.25 A at the BOS bar; B1 = latest known swing low - 0.25 A at the close before the fill bar; all with floor 0.5 A measured from the actual fill, skipped when the stop is more than 4 A away (B3 and B4 measured from the bid open as stage 3, B1 stop entry from the fill price). A signal with no known swing is skipped and counted. First unit sized at 0.5% of equity at its stop (R = this risk); the engine's 0.5% / 4% caps apply.

44. Q5 break-even step: once a bar CLOSES at least 1 R in profit (R measured in price as the first unit's stop distance from the first fill, not in dollars of the whole position), the stop of all units moves to the first fill price if that is higher than the stop; it acts from the next bar and is tested once per episode.

45. Q5 trail: when a swing low becomes known (bar i-3 at the close of bar i) the stop of all units goes to that swing low - 0.25 A (A at the close of bar i) if that is higher than the stop; never loosened; no target; at most 256 bars from the first fill (bar of first fill = bar 1, closed at the close of bar 256). A BOS after the last fill (bar of the BOS >= bar of the last fill) adds one unit at the next open, at most 3 adds; at that bar close the stop of all units is FIRST moved to the latest known swing low - 0.25 A (if higher; queued before the add order, so the engine applies it before the add fills). An add is an entry: the spread-hour test applies, one declined add is not retried (the BOS is used up).

46. Q5 safe add: largest volume, not above the first unit's, such that the whole position closed at the new stop S gives at least zero before commission and financing, computed from the ACTUAL fill prices (asks) of all units and the actual fill price of the add (so the entry spreads are inside; stricter than 'before costs'): lots <= sum(lots_k (S - fill_k)) / (add fill - S), rounded down to the volume step; no add when that is below the minimum volume or when the add fills at or below S. Safe adds are not tested against the engine's 0.5% / 4% caps (the position cannot lose at S); they are tested against margin. Equal add: the first unit's volume, tested by the engine's caps with the risk of the add measured to the new stop, and by margin. Reasons for declined adds are counted per declined bar and per run (add_skip_*).

47. Q5 classification of episodes with adds that ended at a loss (net < 0), in this order: gap (a stop filled below its level, at the open), time (closed by the 256-bar limit), data end, costs (result before commission and financing >= 0, spread included in the fills), unsafe size (result before costs < 0 without a gap: only possible with equal adds or an add filled when the stop was already breached). The number of lost episodes in which at least one add was declined (by the caps, minimum volume, margin, or because it could not be made safe) is reported next to it as 'cap'.

48. Q7 recovery hedge: unit sized so that the hard-stop loss of the basket (price units: 4 z for L = 2, 11 z for L = 3, 20 z for L = 4 per unit, from the legs 1, 2, 4, 8 units with the target distance T = 2 z) is 0.5% of equity at the fill of leg 1, rounded down; E = actual fill price of leg 1 (the ask for a long); leg 1 has target E + T and stop E - z - T, leg 2 (2 units, stop order at E - z) has target E - z - T and stop E + T, leg 3 (4 units, stop order at E) target E + T and stop E - z - T, leg 4 (8 units, stop order at E - z) target E - z - T and stop E + T (the stop of a leg is the opposite target level, which is the hard stop of the basket once the last allowed leg is open). Short side = mirror image.

49. Q7 legs 2 to 4 are stop orders that are placed at the close of the bar in which the previous leg filled (a buy stop at E cannot be placed in advance while price sits at E) and fill by the engine's rules (a stop fills at the worse of its price and the open); the spread-hour test applies to leg 1 only; a leg declined by the margin check is counted, is not retried, and the basket keeps its levels (its worst case then stays below the planned one). All legs are closed when any of them reaches a target or stop: the legs have their levels as engine targets / stops, and when at a bar close fewer tickets are open than legs were filled the rest is closed at that bar's close (counted as 'split_close'; it happens when the ask touches a short leg's level before the bid touches a long leg's).

50. Q7 limit of 8 open baskets at once on the account (0.5% each = the 4% rule), one basket per instrument; a first leg that would be the ninth basket is declined and counted. Time: at most 256 bars from the first fill, then every leg is closed at the next open and pending legs are cancelled. R of an episode = net result / planned worst case (0.5% of equity at the fill of leg 1). The largest margin used is the largest of used margin (plus the margin of a leg at its fill) over bar closes and leg fills, in USD and as a share of equity at that moment.

51. Q7 end classification of a basket: by time (closed by the 256-bar limit), at the data end, otherwise by the sign of its result before commission and financing: target (> 0) or hard stop (<= 0). The number of legs filled is the number of tickets.

## Q2r: run P3-0059

Run footer: `run P3-0059 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

72 definitions x cells tested (12 definitions on 6 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.10 passing A and 0.0022 surviving. Definitions x cells with no episode at all: 16.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=D1 | 48 | 0 | 0 | 0.06 | 0.0015 | 16 |
| tf=H4 | 24 | 0 | 0 | 0.03 | 0.0007 | 0 |


By base and timeframe:

| tf | base | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| D1 | B1 | 16 | 0 | 0 | 0 |
| D1 | B2 | 16 | 0 | 0 | 0 |
| D1 | B3 | 16 | 0 | 0 | 16 |
| H4 | B1 | 8 | 0 | 0 | 0 |
| H4 | B2 | 8 | 0 | 0 | 0 |
| H4 | B3 | 8 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5-r1 | 4761 | 0.194 | 5.456 | -1.390 | -0.058 | 0.948 | 2140 | 0.202 | 3.767 | -1.255 | -0.238 | 0.762 |
| Q2-B1-g1-r1 | 5073 | 0.177 | 4.552 | -1.093 | -0.091 | 0.898 | 2292 | 0.176 | 3.610 | -1.011 | -0.197 | 0.764 |
| Q2-B1-noadd0.125-r1 | 5865 | 0.303 | 1.638 | -0.824 | -0.076 | 0.867 | 2752 | 0.295 | 1.308 | -0.817 | -0.190 | 0.670 |
| Q2-B1-noadd0.5-r1 | 5531 | 0.328 | 1.559 | -0.787 | -0.017 | 0.968 | 2625 | 0.315 | 1.309 | -0.776 | -0.119 | 0.776 |
| Q2-B2-g0.5-r1 | 2777 | 0.175 | 8.141 | -1.572 | 0.128 | 1.098 | 1384 | 0.158 | 5.286 | -1.421 | -0.359 | 0.699 |
| Q2-B2-g1-r1 | 3019 | 0.159 | 7.060 | -1.261 | 0.060 | 1.056 | 1513 | 0.148 | 4.251 | -1.180 | -0.376 | 0.626 |
| Q2-B2-noadd0.125-r1 | 3086 | 0.272 | 2.540 | -0.995 | -0.034 | 0.953 | 1571 | 0.263 | 1.736 | -0.941 | -0.237 | 0.658 |
| Q2-B2-noadd0.5-r1 | 2787 | 0.290 | 2.224 | -0.969 | -0.044 | 0.936 | 1381 | 0.274 | 1.654 | -0.943 | -0.230 | 0.664 |
| Q2-B3-g0.5-r1 | 563 | 0.144 | 5.134 | -1.486 | -0.533 | 0.581 | 365 | 0.148 | 4.968 | -1.596 | -0.625 | 0.540 |
| Q2-B3-g1-r1 | 574 | 0.131 | 4.214 | -1.148 | -0.447 | 0.552 | 367 | 0.117 | 3.322 | -1.197 | -0.668 | 0.368 |
| Q2-B3-noadd0.125-r1 | 562 | 0.235 | 1.614 | -0.783 | -0.220 | 0.632 | 348 | 0.230 | 1.492 | -0.795 | -0.269 | 0.560 |
| Q2-B3-noadd0.5-r1 | 499 | 0.248 | 1.685 | -0.792 | -0.176 | 0.704 | 320 | 0.228 | 1.428 | -0.792 | -0.286 | 0.533 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5-r1 | D1 | 4 | 2929 | 210.32 | 34.22 | 7027 | -2.35 | 0 | 4506.04 | 9852 | 0 | 10939 | 47 |
| Q2-B1-g1-r1 | D1 | 4 | 3034 | -52.77 | 37.34 | 7027 | -1.39 | 0 | 3793.65 | 9518 | 0 | 10969 | 49 |
| Q2-B1-noadd0.125-r1 | D1 | 4 | 3196 | -1641.51 | 42.07 | 7027 | -0.61 | 0 | 1955.34 | 6828 | 0 | 11778 | 68 |
| Q2-B1-noadd0.5-r1 | D1 | 4 | 5558 | -7009.80 | 62.31 | 7027 | -2.52 | 0 | 14288.26 | 10257 | 0 | 1395 | 41 |
| Q2-B2-g0.5-r1 | D1 | 4 | 1728 | 1640.33 | 26.42 | 7027 | -2.39 | 0 | 4289.66 | 4872 | 0 | 5969 | 38 |
| Q2-B2-g1-r1 | D1 | 4 | 1844 | -1084.48 | 33.98 | 7027 | -1.39 | 0 | 3214.52 | 4756 | 0 | 5944 | 39 |
| Q2-B2-noadd0.125-r1 | D1 | 4 | 1651 | 677.67 | 39.52 | 7027 | -0.69 | 0 | 1998.34 | 2892 | 0 | 6455 | 52 |
| Q2-B2-noadd0.5-r1 | D1 | 4 | 2808 | -9930.60 | 66.21 | 7664 | -2.54 | 0 | 10515.06 | 5164 | 0 | 620 | 29 |
| Q2-B3-g0.5-r1 | D1 | 4 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B3-g1-r1 | D1 | 4 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B3-noadd0.125-r1 | D1 | 4 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B3-noadd0.5-r1 | D1 | 4 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q2-B1-g0.5-r1 | H4 | 2 | 3972 | -7720.71 | 75.71 | 1418 | -2.09 | 0 | 1592.70 | 15593 | 0 | 1078 | 34 |
| Q2-B1-g1-r1 | H4 | 2 | 4331 | -7838.31 | 74.75 | 1456 | -2.01 | 0 | 1245.06 | 14670 | 0 | 1081 | 42 |
| Q2-B1-noadd0.125-r1 | H4 | 2 | 5421 | -7178.00 | 70.51 | 1558 | -0.66 | 0 | 1225.66 | 8605 | 0 | 1065 | 65 |
| Q2-B1-noadd0.5-r1 | H4 | 2 | 2598 | -10981.35 | 63.59 | 2111 | -2.96 | 0 | 2126.54 | 15942 | 0 | 54 | 18 |
| Q2-B2-g0.5-r1 | H4 | 2 | 2433 | -4819.47 | 69.52 | 955 | -1.23 | 0 | 2769.43 | 8251 | 0 | 532 | 27 |
| Q2-B2-g1-r1 | H4 | 2 | 2688 | -4588.80 | 72.49 | 955 | -1.30 | 0 | 2359.21 | 7667 | 0 | 511 | 31 |
| Q2-B2-noadd0.125-r1 | H4 | 2 | 3006 | -5367.40 | 63.23 | 1043 | -0.56 | 0 | 1475.01 | 3629 | 0 | 548 | 50 |
| Q2-B2-noadd0.5-r1 | H4 | 2 | 1360 | -7571.92 | 52.10 | 916 | -3.16 | 0 | 3116.46 | 8736 | 0 | 4 | 11 |
| Q2-B3-g0.5-r1 | H4 | 2 | 928 | -4797.36 | 51.32 | 1187 | -0.92 | 0 | 409.75 | 23 | 0 | 28 | 12 |
| Q2-B3-g1-r1 | H4 | 2 | 941 | -4563.14 | 49.83 | 1503 | -0.87 | 0 | 294.01 | 0 | 0 | 31 | 13 |
| Q2-B3-noadd0.125-r1 | H4 | 2 | 910 | -2367.21 | 25.25 | 1187 | -0.66 | 0 | 258.30 | 0 | 0 | 19 | 13 |
| Q2-B3-noadd0.5-r1 | H4 | 2 | 819 | -6086.50 | 64.25 | 781 | -2.69 | 0 | 506.94 | 127 | 0 | 0 | 12 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q2: with and without adds (pooled over cells, per base and timeframe)

`g0.5` and `g1` add every 0.5 A or 1 A at 0.125% per unit (up to 4 units); `noadd0.125` and `noadd0.5` are the same base entry without adds at 0.125% and 0.5% risk.


| base | tf | variant | n_A | mean_r_A_weighted | n_B | mean_r_B_weighted | net_usd_sum | max_dd_pct_worst | worst_episode_pct | financing_paid_usd |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | D1 | g0.5 | 1948 | 0.086 | 981 | -0.069 | 210.32 | 34.22 | -2.35 | 4506.04 |
| B1 | D1 | g1 | 2025 | 0.049 | 1009 | -0.048 | -52.77 | 37.34 | -1.39 | 3793.65 |
| B1 | D1 | noadd0.125 | 2205 | -0.016 | 991 | -0.089 | -1641.51 | 42.07 | -0.61 | 1955.34 |
| B1 | D1 | noadd0.5 | 3736 | 0.011 | 1822 | -0.099 | -7009.80 | 62.31 | -2.52 | 14288.26 |
| B2 | D1 | g0.5 | 1118 | 0.327 | 610 | -0.194 | 1640.33 | 26.42 | -2.39 | 4289.66 |
| B2 | D1 | g1 | 1183 | 0.131 | 661 | -0.258 | -1084.48 | 33.98 | -1.39 | 3214.52 |
| B2 | D1 | noadd0.125 | 1095 | 0.152 | 556 | -0.136 | 677.67 | 39.52 | -0.69 | 1998.34 |
| B2 | D1 | noadd0.5 | 1861 | -0.035 | 947 | -0.215 | -9930.60 | 66.21 | -2.54 | 10515.06 |
| B3 | D1 | g0.5 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B3 | D1 | g1 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B3 | D1 | noadd0.125 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B3 | D1 | noadd0.5 | 0 | 0.000 | 0 | 0.000 | 0.00 | 0.00 |  | 0.00 |
| B1 | H4 | g0.5 | 2813 | -0.158 | 1159 | -0.382 | -7720.71 | 75.71 | -2.09 | 1592.70 |
| B1 | H4 | g1 | 3048 | -0.184 | 1283 | -0.313 | -7838.31 | 74.75 | -2.01 | 1245.06 |
| B1 | H4 | noadd0.125 | 3660 | -0.113 | 1761 | -0.247 | -7178.00 | 70.51 | -0.66 | 1225.66 |
| B1 | H4 | noadd0.5 | 1795 | -0.074 | 803 | -0.165 | -10981.35 | 63.59 | -2.96 | 2126.54 |
| B2 | H4 | g0.5 | 1659 | -0.007 | 774 | -0.490 | -4819.47 | 69.52 | -1.23 | 2769.43 |
| B2 | H4 | g1 | 1836 | 0.013 | 852 | -0.467 | -4588.80 | 72.49 | -1.30 | 2359.21 |
| B2 | H4 | noadd0.125 | 1991 | -0.136 | 1015 | -0.293 | -5367.40 | 63.23 | -0.56 | 1475.01 |
| B2 | H4 | noadd0.5 | 926 | -0.063 | 434 | -0.263 | -7571.92 | 52.10 | -3.16 | 3116.46 |
| B3 | H4 | g0.5 | 563 | -0.533 | 365 | -0.625 | -4797.36 | 51.32 | -0.92 | 409.75 |
| B3 | H4 | g1 | 574 | -0.447 | 367 | -0.668 | -4563.14 | 49.83 | -0.87 | 294.01 |
| B3 | H4 | noadd0.125 | 562 | -0.220 | 348 | -0.269 | -2367.21 | 25.25 | -0.66 | 258.30 |
| B3 | H4 | noadd0.5 | 499 | -0.176 | 320 | -0.286 | -6086.50 | 64.25 | -2.69 | 506.94 |


Mean R is episode-weighted over the cells. Mean R is measured in units of each variant's own first-unit risk, so the 0.5% no-add variant and the 0.125% variants are not directly comparable per R; compare net result and drawdown, which are in USD and percent of the account.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (15):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| D1 | long | fx_major_minor | AUDNZD | not run on the event simulator: conversion: ValueError: conversion series for NZD starts 1994-02-01, after the first bar of AUDNZD (1994-01-03) |
| D1 | recent | share_us | ADBE.US-24 | excluded (D-034): 24-hour copy of ADBE.US in the same cell |
| D1 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| D1 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| D1 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |
| D1 | recent | share_us | GOOG.US-24 | excluded (D-034): 24-hour copy of GOOG.US in the same cell |
| D1 | recent | share_us | INTC.US-24 | excluded (D-034): 24-hour copy of INTC.US in the same cell |
| D1 | recent | share_us | JNJ.US-24 | excluded (D-034): 24-hour copy of JNJ.US in the same cell |
| D1 | recent | share_us | KO.US-24 | excluded (D-034): 24-hour copy of KO.US in the same cell |
| D1 | recent | share_us | MSFT.US-24 | excluded (D-034): 24-hour copy of MSFT.US in the same cell |
| D1 | recent | share_us | UBER.US-24 | excluded (D-034): 24-hour copy of UBER.US in the same cell |
| D1 | recent | share_us | UNH.US-24 | excluded (D-034): 24-hour copy of UNH.US in the same cell |
| H4 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| H4 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| H4 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| add_skip_min_volume | 6252 |
| add_skip_min_volume_runs | 745 |
| add_skip_total_cap | 56226 |
| add_skip_total_cap_runs | 14573 |
| skip_min_volume | 124161 |
| skip_min_volume_runs | 58275 |
| skip_stop_beyond_4A | 40 |
| skip_total_cap | 239690 |
| skip_total_cap_runs | 122809 |


## Q2r_100k: run P3-0068

Run footer: `run P3-0068 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

**ACCOUNT OF 100,000 USD.** These are the definitions of Q2 that were run again in the cells where at least 90% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.

### Tested, passed A, survivors, expected by chance

10 definitions x cells tested (6 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.01 passing A and 0.0003 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=D1 | 10 | 0 | 0 | 0.01 | 0.0003 | 0 |


By base and timeframe:

| tf | base | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| D1 | B1 | 4 | 0 | 0 | 0 |
| D1 | B2 | 6 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5-r1-100k | 182 | 0.225 | 6.627 | -1.898 | 0.023 | 1.015 | 204 | 0.230 | 5.531 | -1.705 | -0.038 | 0.971 |
| Q2-B1-g1-r1-100k | 185 | 0.211 | 5.250 | -1.449 | -0.037 | 0.968 | 204 | 0.201 | 4.906 | -1.235 | -0.001 | 0.999 |
| Q2-B1-noadd0.125-r1-100k | 3128 | 0.350 | 1.404 | -0.727 | 0.020 | 1.042 | 1535 | 0.326 | 1.313 | -0.755 | -0.080 | 0.842 |
| Q2-B2-g0.5-r1-100k | 397 | 0.184 | 7.695 | -2.134 | -0.327 | 0.812 | 328 | 0.165 | 6.443 | -2.026 | -0.632 | 0.627 |
| Q2-B2-g1-r1-100k | 406 | 0.158 | 6.765 | -1.587 | -0.270 | 0.798 | 336 | 0.125 | 5.967 | -1.497 | -0.564 | 0.569 |
| Q2-B2-noadd0.125-r1-100k | 354 | 0.291 | 2.004 | -1.101 | -0.197 | 0.747 | 288 | 0.250 | 1.689 | -0.973 | -0.308 | 0.578 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5-r1-100k | D1 | 1 | 386 | 18.02 | 10.39 | 665 | -2.43 | 0 | 11664.00 | 0 | 0 | 179 | 4 |
| Q2-B1-g1-r1-100k | D1 | 1 | 389 | -744.45 | 8.79 | 707 | -1.44 | 0 | 10288.00 | 0 | 0 | 185 | 4 |
| Q2-B1-noadd0.125-r1-100k | D1 | 2 | 4663 | -7987.06 | 25.25 | 3927 | -0.62 | 0 | 21993.84 | 0 | 0 | 188 | 18 |
| Q2-B2-g0.5-r1-100k | D1 | 2 | 725 | -33612.47 | 36.61 | 7027 | -2.70 | 0 | 47025.90 | 0 | 0 | 126 | 10 |
| Q2-B2-g1-r1-100k | D1 | 2 | 742 | -30954.77 | 29.70 | 7027 | -2.25 | 0 | 39187.00 | 0 | 0 | 126 | 9 |
| Q2-B2-noadd0.125-r1-100k | D1 | 2 | 642 | -17241.12 | 17.14 | 7027 | -0.77 | 0 | 16940.87 | 0 | 0 | 118 | 10 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q2: with and without adds (pooled over cells, per base and timeframe)

`g0.5` and `g1` add every 0.5 A or 1 A at 0.125% per unit (up to 4 units); `noadd0.125` and `noadd0.5` are the same base entry without adds at 0.125% and 0.5% risk.


| base | tf | variant | n_A | mean_r_A_weighted | n_B | mean_r_B_weighted | net_usd_sum | max_dd_pct_worst | worst_episode_pct | financing_paid_usd |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | D1 | g0.5 | 182 | 0.023 | 204 | -0.038 | 18.02 | 10.39 | -2.43 | 11664.00 |
| B1 | D1 | g1 | 185 | -0.037 | 204 | -0.001 | -744.45 | 8.79 | -1.44 | 10288.00 |
| B1 | D1 | noadd0.125 | 3128 | 0.020 | 1535 | -0.080 | -7987.06 | 25.25 | -0.62 | 21993.84 |
| B2 | D1 | g0.5 | 397 | -0.327 | 328 | -0.632 | -33612.47 | 36.61 | -2.70 | 47025.90 |
| B2 | D1 | g1 | 406 | -0.270 | 336 | -0.564 | -30954.77 | 29.70 | -2.25 | 39187.00 |
| B2 | D1 | noadd0.125 | 354 | -0.197 | 288 | -0.308 | -17241.12 | 17.14 | -0.77 | 16940.87 |


Mean R is episode-weighted over the cells. Mean R is measured in units of each variant's own first-unit risk, so the 0.5% no-add variant and the 0.125% variants are not directly comparable per R; compare net result and drawdown, which are in USD and percent of the account.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (1):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| D1 | long | fx_major_minor | AUDNZD | not run on the event simulator: conversion: ValueError: conversion series for NZD starts 1994-02-01, after the first bar of AUDNZD (1994-01-03) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| add_skip_min_volume | 175 |
| add_skip_min_volume_runs | 17 |
| skip_min_volume | 2088 |
| skip_min_volume_runs | 905 |


## Q3c: run P3-0056

Run footer: `run P3-0056 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

48 definitions x cells tested (16 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.06 passing A and 0.0015 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 48 | 0 | 0 | 0.06 | 0.0015 | 0 |


By origin and timeframe:

| tf | origin | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | O1 | 12 | 0 | 0 | 0 |
| H1 | O2 | 12 | 0 | 0 | 0 |
| H1 | O3 | 12 | 0 | 0 | 0 |
| H1 | O4 | 12 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X1c | 121 | 0.636 | 0.109 | -1.154 | -0.350 | 0.165 | 48 | 0.583 | 0.086 | -7.833 | -3.214 | 0.015 |
| Q3-O1-La-X2c | 123 | 0.634 | 0.110 | -1.108 | -0.336 | 0.172 | 49 | 0.592 | 0.088 | -7.813 | -3.137 | 0.016 |
| Q3-O1-Lb-X1c | 67 | 0.552 | 0.209 | -1.232 | -0.436 | 0.210 | 30 | 0.400 | 0.175 | -8.558 | -5.065 | 0.014 |
| Q3-O1-Lb-X2c | 67 | 0.552 | 0.208 | -1.194 | -0.420 | 0.215 | 31 | 0.419 | 0.170 | -8.541 | -4.888 | 0.014 |
| Q3-O2-La-X1c | 94 | 0.596 | 0.108 | -0.604 | -0.180 | 0.263 | 40 | 0.425 | 0.151 | -0.739 | -0.361 | 0.151 |
| Q3-O2-La-X2c | 94 | 0.596 | 0.108 | -0.604 | -0.180 | 0.263 | 40 | 0.425 | 0.151 | -0.739 | -0.361 | 0.151 |
| Q3-O2-Lb-X1c | 47 | 0.511 | 0.186 | -0.796 | -0.294 | 0.244 | 27 | 0.481 | 0.222 | -1.013 | -0.418 | 0.204 |
| Q3-O2-Lb-X2c | 47 | 0.511 | 0.186 | -0.796 | -0.294 | 0.244 | 27 | 0.481 | 0.222 | -1.013 | -0.418 | 0.204 |
| Q3-O3-La-X1c | 180 | 0.456 | 0.066 | -0.801 | -0.406 | 0.069 | 60 | 0.417 | 0.065 | -3.535 | -2.035 | 0.013 |
| Q3-O3-La-X2c | 180 | 0.456 | 0.066 | -0.801 | -0.406 | 0.069 | 60 | 0.417 | 0.065 | -3.535 | -2.035 | 0.013 |
| Q3-O3-Lb-X1c | 114 | 0.482 | 0.078 | -1.024 | -0.493 | 0.071 | 50 | 0.380 | 0.076 | -4.189 | -2.568 | 0.011 |
| Q3-O3-Lb-X2c | 114 | 0.482 | 0.078 | -1.024 | -0.493 | 0.071 | 50 | 0.380 | 0.076 | -4.189 | -2.568 | 0.011 |
| Q3-O4-La-X1c | 155 | 0.535 | 0.144 | -1.213 | -0.486 | 0.137 | 48 | 0.500 | 0.145 | -5.291 | -2.573 | 0.027 |
| Q3-O4-La-X2c | 168 | 0.494 | 0.137 | -1.044 | -0.461 | 0.128 | 56 | 0.464 | 0.148 | -4.255 | -2.211 | 0.030 |
| Q3-O4-Lb-X1c | 98 | 0.551 | 0.177 | -1.355 | -0.511 | 0.161 | 37 | 0.405 | 0.179 | -5.796 | -3.373 | 0.021 |
| Q3-O4-Lb-X2c | 105 | 0.495 | 0.176 | -1.139 | -0.488 | 0.152 | 40 | 0.350 | 0.196 | -4.938 | -3.141 | 0.021 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X1c | H1 | 3 | 169 | -5800.53 | 55.85 | 6858 | -17.07 | 0 | 35.31 | 0 | 0 | 48276 | 0 |
| Q3-O1-La-X2c | H1 | 3 | 172 | -5731.63 | 55.62 | 6858 | -17.00 | 0 | 32.91 | 0 | 0 | 48278 | 0 |
| Q3-O1-Lb-X1c | H1 | 3 | 97 | -5242.41 | 50.35 | 6858 | -15.41 | 0 | 28.18 | 0 | 0 | 20249 | 0 |
| Q3-O1-Lb-X2c | H1 | 3 | 98 | -5211.52 | 50.39 | 6858 | -15.43 | 0 | 26.56 | 0 | 0 | 20249 | 0 |
| Q3-O2-La-X1c | H1 | 3 | 134 | -1138.59 | 11.59 | 6127 | -1.41 | 0 | 21.42 | 0 | 0 | 18407 | 0 |
| Q3-O2-La-X2c | H1 | 3 | 134 | -1138.59 | 11.59 | 6127 | -1.41 | 0 | 21.42 | 0 | 0 | 18407 | 0 |
| Q3-O2-Lb-X1c | H1 | 3 | 74 | -921.29 | 9.68 | 2338 | -1.32 | 0 | 17.73 | 0 | 0 | 5687 | 0 |
| Q3-O2-Lb-X2c | H1 | 3 | 74 | -921.29 | 9.68 | 2338 | -1.32 | 0 | 17.73 | 0 | 0 | 5687 | 0 |
| Q3-O3-La-X1c | H1 | 3 | 240 | -5967.80 | 54.65 | 6858 | -17.44 | 0 | 35.68 | 0 | 0 | 47560 | 0 |
| Q3-O3-La-X2c | H1 | 3 | 240 | -5967.80 | 54.65 | 6858 | -17.44 | 0 | 35.68 | 0 | 0 | 47560 | 0 |
| Q3-O3-Lb-X1c | H1 | 3 | 164 | -5691.95 | 54.17 | 3302 | -17.23 | 0 | 28.57 | 0 | 0 | 24738 | 0 |
| Q3-O3-Lb-X2c | H1 | 3 | 164 | -5691.95 | 54.17 | 3302 | -17.23 | 0 | 28.57 | 0 | 0 | 24738 | 0 |
| Q3-O4-La-X1c | H1 | 3 | 203 | -5979.78 | 55.60 | 6145 | -17.69 | 0 | 61.80 | 0 | 0 | 74829 | 0 |
| Q3-O4-La-X2c | H1 | 3 | 224 | -6078.81 | 56.28 | 6858 | -17.96 | 0 | 57.47 | 0 | 0 | 74857 | 0 |
| Q3-O4-Lb-X1c | H1 | 3 | 135 | -5327.49 | 51.32 | 6851 | -16.37 | 0 | 53.23 | 0 | 0 | 51806 | 0 |
| Q3-O4-Lb-X2c | H1 | 3 | 145 | -5352.02 | 51.42 | 6851 | -16.40 | 0 | 47.65 | 0 | 0 | 51817 | 0 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q3: worst-case exits, largest floating loss, skipped first fills

| definition | episodes | share_worst_case_exit | stopout_episodes | largest_floating_loss_usd | largest_floating_loss_pct_of_balance | cap8_runs | rungs_declined_margin |
|---|---|---|---|---|---|---|---|
| Q3-O1-La-X1c | 169 | 0.325 | 0 | -45.37 | -0.45 |  |  |
| Q3-O1-La-X2c | 172 | 0.297 | 0 | -45.37 | -0.45 |  |  |
| Q3-O1-Lb-X1c | 97 | 0.443 | 0 | -46.16 | -0.47 |  |  |
| Q3-O1-Lb-X2c | 98 | 0.408 | 0 | -44.33 | -0.45 |  |  |
| Q3-O2-La-X1c | 134 | 0.194 | 0 | -46.31 | -0.46 |  |  |
| Q3-O2-La-X2c | 134 | 0.194 | 0 | -46.31 | -0.46 |  |  |
| Q3-O2-Lb-X1c | 74 | 0.284 | 0 | -37.85 | -0.38 |  |  |
| Q3-O2-Lb-X2c | 74 | 0.284 | 0 | -37.85 | -0.38 |  |  |
| Q3-O3-La-X1c | 240 | 0.271 | 0 | -46.24 | -0.47 |  |  |
| Q3-O3-La-X2c | 240 | 0.271 | 0 | -46.24 | -0.47 |  |  |
| Q3-O3-Lb-X1c | 164 | 0.354 | 0 | -46.47 | -0.46 |  |  |
| Q3-O3-Lb-X2c | 164 | 0.354 | 0 | -46.47 | -0.46 |  |  |
| Q3-O4-La-X1c | 203 | 0.419 | 0 | -54.09 | -0.54 |  |  |
| Q3-O4-La-X2c | 224 | 0.362 | 0 | -47.72 | -0.48 |  |  |
| Q3-O4-Lb-X1c | 135 | 0.452 | 0 | -49.16 | -0.49 |  |  |
| Q3-O4-Lb-X2c | 145 | 0.407 | 0 | -44.98 | -0.45 |  |  |


By exit rule (all origins and ladders pooled):

| exit | episodes | share_worst_case_exit | largest_floating_loss_usd | largest_floating_loss_pct_of_balance |
|---|---|---|---|---|
| X1c | 1216 | 0.340 | -54.09 | -0.54 |
| X2c | 1251 | 0.321 | -47.72 | -0.48 |


The largest floating loss is the worst over the cells (each cell has its own account).


**X0a and X0b cannot become candidates under PLAN.md section 2** (no stop: the loss of an episode is not bounded at entry). They are reported for information only.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (2):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| skip_min_volume | 7919853 |
| skip_min_volume_runs | 583145 |


## Q3c_100k: run P3-0061

Run footer: `run P3-0061 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

**ACCOUNT OF 100,000 USD.** These are the definitions of Q3c that were run again in the cells where at least 90% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.

### Tested, passed A, survivors, expected by chance

48 definitions x cells tested (16 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.06 passing A and 0.0015 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 48 | 0 | 0 | 0.06 | 0.0015 | 0 |


By origin and timeframe:

| tf | origin | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | O1 | 12 | 0 | 0 | 0 |
| H1 | O2 | 12 | 0 | 0 | 0 |
| H1 | O3 | 12 | 0 | 0 | 0 |
| H1 | O4 | 12 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X1c-100k | 5744 | 0.793 | 0.088 | -0.470 | -0.028 | 0.716 | 2661 | 0.765 | 0.089 | -1.466 | -0.276 | 0.197 |
| Q3-O1-La-X2c-100k | 5920 | 0.791 | 0.088 | -0.453 | -0.025 | 0.732 | 2725 | 0.763 | 0.088 | -1.416 | -0.269 | 0.200 |
| Q3-O1-Lb-X1c-100k | 2973 | 0.775 | 0.114 | -0.560 | -0.038 | 0.701 | 1593 | 0.726 | 0.113 | -2.136 | -0.504 | 0.140 |
| Q3-O1-Lb-X2c-100k | 3029 | 0.771 | 0.114 | -0.537 | -0.035 | 0.714 | 1623 | 0.718 | 0.114 | -2.042 | -0.495 | 0.142 |
| Q3-O2-La-X1c-100k | 4916 | 0.568 | 0.063 | -0.103 | -0.009 | 0.799 | 3271 | 0.537 | 0.066 | -0.278 | -0.093 | 0.276 |
| Q3-O2-La-X2c-100k | 4916 | 0.568 | 0.063 | -0.103 | -0.009 | 0.799 | 3271 | 0.537 | 0.066 | -0.278 | -0.093 | 0.276 |
| Q3-O2-Lb-X1c-100k | 1744 | 0.561 | 0.081 | -0.120 | -0.007 | 0.859 | 1325 | 0.476 | 0.087 | -0.472 | -0.206 | 0.167 |
| Q3-O2-Lb-X2c-100k | 1744 | 0.561 | 0.081 | -0.120 | -0.007 | 0.859 | 1325 | 0.476 | 0.087 | -0.472 | -0.206 | 0.167 |
| Q3-O3-La-X1c-100k | 8946 | 0.569 | 0.056 | -0.166 | -0.040 | 0.446 | 4089 | 0.543 | 0.059 | -0.440 | -0.169 | 0.158 |
| Q3-O3-La-X2c-100k | 8954 | 0.569 | 0.056 | -0.166 | -0.040 | 0.447 | 4093 | 0.543 | 0.059 | -0.439 | -0.169 | 0.158 |
| Q3-O3-Lb-X1c-100k | 5262 | 0.579 | 0.057 | -0.180 | -0.043 | 0.434 | 2609 | 0.532 | 0.059 | -0.733 | -0.312 | 0.092 |
| Q3-O3-Lb-X2c-100k | 5265 | 0.579 | 0.057 | -0.180 | -0.043 | 0.435 | 2610 | 0.532 | 0.059 | -0.732 | -0.311 | 0.092 |
| Q3-O4-La-X1c-100k | 5036 | 0.733 | 0.141 | -0.786 | -0.107 | 0.492 | 1484 | 0.642 | 0.147 | -1.574 | -0.469 | 0.167 |
| Q3-O4-La-X2c-100k | 6061 | 0.652 | 0.136 | -0.521 | -0.093 | 0.488 | 1656 | 0.579 | 0.139 | -1.193 | -0.422 | 0.160 |
| Q3-O4-Lb-X1c-100k | 3694 | 0.720 | 0.166 | -0.810 | -0.107 | 0.527 | 1655 | 0.677 | 0.169 | -1.637 | -0.414 | 0.217 |
| Q3-O4-Lb-X2c-100k | 4530 | 0.615 | 0.160 | -0.490 | -0.090 | 0.521 | 1966 | 0.590 | 0.164 | -1.081 | -0.347 | 0.218 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q3-O1-La-X1c-100k | H1 | 3 | 8405 | -153248.10 | 95.79 | 6146 | -17.40 | 0 | 10544.63 | 0 | 0 | 4414 | 10 |
| Q3-O1-La-X2c-100k | H1 | 3 | 8645 | -151622.50 | 95.79 | 6319 | -17.38 | 0 | 10186.36 | 0 | 0 | 4407 | 10 |
| Q3-O1-Lb-X1c-100k | H1 | 3 | 4566 | -160256.30 | 95.72 | 6137 | -17.34 | 0 | 6411.27 | 0 | 0 | 1943 | 9 |
| Q3-O1-Lb-X2c-100k | H1 | 3 | 4652 | -158257.00 | 95.68 | 4674 | -17.31 | 0 | 6183.25 | 0 | 0 | 1950 | 9 |
| Q3-O2-La-X1c-100k | H1 | 3 | 8187 | -103358.76 | 61.05 | 5142 | -2.70 | 0 | 2779.24 | 0 | 0 | 191 | 0 |
| Q3-O2-La-X2c-100k | H1 | 3 | 8187 | -103358.76 | 61.05 | 5142 | -2.70 | 0 | 2779.24 | 0 | 0 | 191 | 0 |
| Q3-O2-Lb-X1c-100k | H1 | 3 | 3069 | -89776.47 | 54.58 | 5630 | -3.19 | 0 | 1056.66 | 0 | 0 | 46 | 0 |
| Q3-O2-Lb-X2c-100k | H1 | 3 | 3069 | -89776.47 | 54.58 | 5630 | -3.19 | 0 | 1056.66 | 0 | 0 | 46 | 0 |
| Q3-O3-La-X1c-100k | H1 | 3 | 13035 | -185969.50 | 95.19 | 7107 | -17.97 | 0 | 6059.82 | 0 | 0 | 5824 | 6 |
| Q3-O3-La-X2c-100k | H1 | 3 | 13047 | -185932.40 | 95.18 | 7107 | -17.97 | 0 | 6061.14 | 0 | 0 | 5817 | 6 |
| Q3-O3-Lb-X1c-100k | H1 | 3 | 7871 | -175701.90 | 95.23 | 6319 | -16.73 | 0 | 3938.14 | 0 | 0 | 2665 | 2 |
| Q3-O3-Lb-X2c-100k | H1 | 3 | 7875 | -175677.50 | 95.21 | 6319 | -16.71 | 0 | 3935.57 | 0 | 0 | 2660 | 2 |
| Q3-O4-La-X1c-100k | H1 | 3 | 6520 | -204176.30 | 95.66 | 7124 | -17.65 | 0 | 12291.41 | 0 | 0 | 22325 | 10 |
| Q3-O4-La-X2c-100k | H1 | 3 | 7717 | -204478.40 | 95.73 | 7109 | -17.09 | 0 | 10649.99 | 0 | 0 | 24246 | 10 |
| Q3-O4-Lb-X1c-100k | H1 | 3 | 5349 | -184045.50 | 95.28 | 6954 | -16.77 | 0 | 11215.28 | 0 | 0 | 8015 | 13 |
| Q3-O4-Lb-X2c-100k | H1 | 3 | 6496 | -184936.90 | 95.28 | 7121 | -16.90 | 0 | 9539.19 | 0 | 0 | 8247 | 13 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q3: worst-case exits, largest floating loss, skipped first fills

| definition | episodes | share_worst_case_exit | stopout_episodes | largest_floating_loss_usd | largest_floating_loss_pct_of_balance | cap8_runs | rungs_declined_margin |
|---|---|---|---|---|---|---|---|
| Q3-O1-La-X1c-100k | 8405 | 0.085 | 0 | -2090.67 | -2.14 |  |  |
| Q3-O1-La-X2c-100k | 8645 | 0.065 | 0 | -2090.67 | -2.28 |  |  |
| Q3-O1-Lb-X1c-100k | 4566 | 0.120 | 0 | -2095.96 | -2.19 |  |  |
| Q3-O1-Lb-X2c-100k | 4652 | 0.095 | 0 | -2095.96 | -2.17 |  |  |
| Q3-O2-La-X1c-100k | 8187 | 0.023 | 0 | -1678.47 | -1.65 |  |  |
| Q3-O2-La-X2c-100k | 8187 | 0.023 | 0 | -1678.47 | -1.65 |  |  |
| Q3-O2-Lb-X1c-100k | 3069 | 0.049 | 0 | -2421.79 | -2.42 |  |  |
| Q3-O2-Lb-X2c-100k | 3069 | 0.049 | 0 | -2421.79 | -2.42 |  |  |
| Q3-O3-La-X1c-100k | 13035 | 0.034 | 0 | -1863.91 | -2.28 |  |  |
| Q3-O3-La-X2c-100k | 13047 | 0.033 | 0 | -1863.91 | -2.28 |  |  |
| Q3-O3-Lb-X1c-100k | 7871 | 0.048 | 0 | -1802.77 | -1.84 |  |  |
| Q3-O3-Lb-X2c-100k | 7875 | 0.048 | 0 | -1802.77 | -1.84 |  |  |
| Q3-O4-La-X1c-100k | 6520 | 0.204 | 0 | -2116.70 | -2.29 |  |  |
| Q3-O4-La-X2c-100k | 7717 | 0.122 | 0 | -1716.09 | -2.07 |  |  |
| Q3-O4-Lb-X1c-100k | 5349 | 0.210 | 0 | -2316.79 | -2.49 |  |  |
| Q3-O4-Lb-X2c-100k | 6496 | 0.119 | 0 | -1895.39 | -2.25 |  |  |


By exit rule (all origins and ladders pooled):

| exit | episodes | share_worst_case_exit | largest_floating_loss_usd | largest_floating_loss_pct_of_balance |
|---|---|---|---|---|
| X1c | 57002 | 0.085 | -2421.79 | -2.49 |
| X2c | 59688 | 0.065 | -2421.79 | -2.42 |


The largest floating loss is the worst over the cells (each cell has its own account).


**X0a and X0b cannot become candidates under PLAN.md section 2** (no stop: the loss of an episode is not bounded at entry). They are reported for information only.


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (2):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| skip_min_volume | 1461069 |
| skip_min_volume_runs | 92987 |


## Q5: run P3-0075

Run footer: `run P3-0075 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

504 definitions x cells tested (18 definitions on 28 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.68 passing A and 0.0156 surviving. Definitions x cells with no episode at all: 180.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=D1 | 270 | 0 | 0 | 0.36 | 0.0084 | 180 |
| tf=H1 | 54 | 0 | 0 | 0.07 | 0.0017 | 0 |
| tf=H4 | 180 | 0 | 0 | 0.24 | 0.0056 | 0 |


By base and timeframe:

| tf | base | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| D1 | B1 | 90 | 0 | 0 | 0 |
| D1 | B3 | 90 | 0 | 0 | 90 |
| D1 | B4 | 90 | 0 | 0 | 90 |
| H1 | B1 | 18 | 0 | 0 | 0 |
| H1 | B3 | 18 | 0 | 0 | 0 |
| H1 | B4 | 18 | 0 | 0 | 0 |
| H4 | B1 | 60 | 0 | 0 | 0 |
| H4 | B3 | 60 | 0 | 0 | 0 |
| H4 | B4 | 60 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q5-B3-be1-safe | 8238 | 0.218 | 1.997 | -0.729 | -0.133 | 0.767 | 4440 | 0.215 | 1.968 | -0.747 | -0.161 | 0.724 |
| Q5-B3-be1-equal | 8387 | 0.209 | 2.288 | -0.752 | -0.115 | 0.807 | 4930 | 0.207 | 2.227 | -0.784 | -0.158 | 0.745 |
| Q5-B3-be1-none | 8417 | 0.224 | 2.045 | -0.732 | -0.107 | 0.810 | 5109 | 0.225 | 1.956 | -0.747 | -0.136 | 0.763 |
| Q5-B3-be0-safe | 8090 | 0.239 | 2.091 | -0.840 | -0.140 | 0.782 | 4242 | 0.233 | 2.022 | -0.876 | -0.201 | 0.700 |
| Q5-B3-be0-equal | 8259 | 0.236 | 2.259 | -0.843 | -0.113 | 0.825 | 4864 | 0.236 | 2.120 | -0.875 | -0.169 | 0.748 |
| Q5-B3-be0-none | 8273 | 0.247 | 2.133 | -0.846 | -0.111 | 0.826 | 4922 | 0.245 | 2.044 | -0.873 | -0.157 | 0.761 |
| Q5-B4-be1-safe | 21573 | 0.316 | 1.173 | -0.657 | -0.078 | 0.826 | 7558 | 0.305 | 1.475 | -0.689 | -0.027 | 0.943 |
| Q5-B4-be1-equal | 20681 | 0.277 | 1.458 | -0.692 | -0.097 | 0.806 | 7111 | 0.267 | 1.811 | -0.723 | -0.044 | 0.917 |
| Q5-B4-be1-none | 25515 | 0.323 | 1.180 | -0.657 | -0.063 | 0.858 | 8388 | 0.308 | 1.453 | -0.688 | -0.027 | 0.943 |
| Q5-B4-be0-safe | 22067 | 0.324 | 1.211 | -0.694 | -0.076 | 0.838 | 7433 | 0.314 | 1.527 | -0.741 | -0.029 | 0.944 |
| Q5-B4-be0-equal | 21395 | 0.291 | 1.444 | -0.721 | -0.091 | 0.823 | 7229 | 0.285 | 1.795 | -0.768 | -0.037 | 0.932 |
| Q5-B4-be0-none | 25812 | 0.332 | 1.209 | -0.693 | -0.061 | 0.867 | 8178 | 0.318 | 1.501 | -0.744 | -0.030 | 0.941 |
| Q5-B1-be1-safe | 22881 | 0.307 | 1.145 | -0.700 | -0.131 | 0.729 | 6805 | 0.317 | 1.321 | -0.709 | -0.063 | 0.869 |
| Q5-B1-be1-equal | 21156 | 0.263 | 1.468 | -0.739 | -0.156 | 0.712 | 5437 | 0.284 | 1.645 | -0.753 | -0.069 | 0.872 |
| Q5-B1-be1-none | 30290 | 0.318 | 1.154 | -0.683 | -0.097 | 0.791 | 12569 | 0.330 | 1.187 | -0.686 | -0.067 | 0.854 |
| Q5-B1-be0-safe | 22179 | 0.308 | 1.172 | -0.726 | -0.141 | 0.720 | 5753 | 0.316 | 1.425 | -0.761 | -0.071 | 0.864 |
| Q5-B1-be0-equal | 20962 | 0.273 | 1.427 | -0.759 | -0.161 | 0.707 | 5897 | 0.296 | 1.643 | -0.772 | -0.057 | 0.894 |
| Q5-B1-be0-none | 29880 | 0.322 | 1.184 | -0.707 | -0.097 | 0.797 | 12993 | 0.332 | 1.226 | -0.706 | -0.064 | 0.864 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q5-B3-be1-safe | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B3-be1-equal | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B3-be1-none | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B3-be0-safe | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B3-be0-equal | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B3-be0-none | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B4-be1-safe | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B4-be1-equal | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B4-be1-none | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B4-be0-safe | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B4-be0-equal | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B4-be0-none | D1 | 15 | 0 | 0.00 | 0.00 | 0 |  | 0 | 0.00 | 0 | 0 | 0 | 0 |
| Q5-B1-be1-safe | D1 | 15 | 310 | -5458.07 | 20.35 | 11323 | -7.43 | 0 | 8311.14 | 7019 | 0 | 556 | 40 |
| Q5-B1-be1-equal | D1 | 15 | 310 | -5458.07 | 20.35 | 11323 | -7.43 | 0 | 8311.14 | 7019 | 0 | 556 | 40 |
| Q5-B1-be1-none | D1 | 15 | 9597 | -19252.15 | 66.91 | 8014 | -3.10 | 0 | 22659.10 | 7568 | 0 | 4133 | 126 |
| Q5-B1-be0-safe | D1 | 15 | 315 | -5279.03 | 23.57 | 11323 | -7.43 | 0 | 8443.33 | 6928 | 0 | 554 | 42 |
| Q5-B1-be0-equal | D1 | 15 | 315 | -5279.03 | 23.57 | 11323 | -7.43 | 0 | 8443.33 | 6928 | 0 | 554 | 42 |
| Q5-B1-be0-none | D1 | 15 | 9323 | -18092.54 | 65.54 | 8014 | -3.10 | 0 | 23401.86 | 7708 | 0 | 4263 | 122 |
| Q5-B3-be1-safe | H1 | 3 | 9040 | -18790.22 | 97.00 | 7256 | -3.10 | 0 | 1751.77 | 3 | 2 | 1262 | 0 |
| Q5-B3-be1-equal | H1 | 3 | 9581 | -19128.90 | 96.07 | 7256 | -2.10 | 0 | 1718.60 | 0 | 1 | 648 | 0 |
| Q5-B3-be1-none | H1 | 3 | 9778 | -18624.39 | 95.40 | 7256 | -2.16 | 0 | 1697.20 | 0 | 1 | 421 | 0 |
| Q5-B3-be0-safe | H1 | 3 | 8798 | -18770.58 | 97.45 | 7256 | -3.32 | 0 | 2049.66 | 3 | 3 | 1427 | 0 |
| Q5-B3-be0-equal | H1 | 3 | 9515 | -19275.78 | 96.04 | 7256 | -2.15 | 0 | 2027.30 | 0 | 2 | 610 | 0 |
| Q5-B3-be0-none | H1 | 3 | 9578 | -19103.58 | 95.87 | 7256 | -2.17 | 0 | 1984.94 | 0 | 2 | 535 | 0 |
| Q5-B4-be1-safe | H1 | 3 | 16726 | -24671.95 | 97.30 | 7271 | -2.63 | 0 | 2834.27 | 2 | 3 | 41904 | 3 |
| Q5-B4-be1-equal | H1 | 3 | 15839 | -24888.19 | 97.74 | 7271 | -2.59 | 0 | 2955.49 | 0 | 3 | 43211 | 4 |
| Q5-B4-be1-none | H1 | 3 | 21138 | -24468.97 | 97.36 | 7271 | -2.56 | 0 | 3213.27 | 5 | 4 | 35054 | 4 |
| Q5-B4-be0-safe | H1 | 3 | 17275 | -24664.76 | 97.37 | 7270 | -2.44 | 0 | 3013.42 | 2 | 3 | 40574 | 5 |
| Q5-B4-be0-equal | H1 | 3 | 16560 | -24865.92 | 97.66 | 7270 | -2.66 | 0 | 3143.69 | 2 | 4 | 41655 | 5 |
| Q5-B4-be0-none | H1 | 3 | 21456 | -24795.56 | 97.38 | 7270 | -2.70 | 0 | 3374.24 | 10 | 4 | 33986 | 5 |
| Q5-B1-be1-safe | H1 | 3 | 10717 | -27835.48 | 98.70 | 7292 | -7.72 | 0 | 1904.22 | 0 | 0 | 201815 | 3 |
| Q5-B1-be1-equal | H1 | 3 | 10724 | -27897.01 | 98.78 | 7292 | -7.90 | 0 | 1959.03 | 0 | 0 | 201913 | 3 |
| Q5-B1-be1-none | H1 | 3 | 11592 | -27524.18 | 98.74 | 7292 | -7.35 | 0 | 1868.86 | 0 | 0 | 199760 | 3 |
| Q5-B1-be0-safe | H1 | 3 | 10482 | -27960.37 | 98.69 | 7292 | -7.70 | 0 | 1896.64 | 0 | 1 | 201992 | 3 |
| Q5-B1-be0-equal | H1 | 3 | 10422 | -27928.57 | 98.78 | 7292 | -8.30 | 0 | 1911.96 | 0 | 0 | 202291 | 3 |
| Q5-B1-be0-none | H1 | 3 | 11327 | -27828.49 | 98.72 | 7292 | -7.01 | 0 | 1799.47 | 0 | 0 | 199982 | 3 |
| Q5-B3-be1-safe | H4 | 10 | 3638 | -19821.73 | 72.08 | 7178 | -2.68 | 0 | 4283.33 | 287 | 0 | 7 | 22 |
| Q5-B3-be1-equal | H4 | 10 | 3736 | -20230.54 | 69.23 | 7182 | -2.69 | 0 | 3733.60 | 182 | 0 | 5 | 22 |
| Q5-B3-be1-none | H4 | 10 | 3748 | -19290.37 | 67.74 | 7182 | -2.67 | 0 | 3710.08 | 168 | 0 | 5 | 22 |
| Q5-B3-be0-safe | H4 | 10 | 3534 | -21360.16 | 77.87 | 7178 | -2.67 | 0 | 4397.61 | 373 | 0 | 9 | 25 |
| Q5-B3-be0-equal | H4 | 10 | 3608 | -19684.48 | 72.68 | 7182 | -1.51 | 0 | 3944.65 | 295 | 0 | 6 | 25 |
| Q5-B3-be0-none | H4 | 10 | 3617 | -19291.53 | 70.97 | 7182 | -1.54 | 0 | 3949.64 | 280 | 0 | 6 | 25 |
| Q5-B4-be1-safe | H4 | 10 | 12405 | -11464.60 | 82.38 | 5621 | -2.38 | 0 | 10911.13 | 2475 | 1 | 590 | 42 |
| Q5-B4-be1-equal | H4 | 10 | 11953 | -19227.48 | 87.42 | 7194 | -4.79 | 0 | 9082.75 | 2429 | 1 | 1438 | 40 |
| Q5-B4-be1-none | H4 | 10 | 12765 | -11198.74 | 75.89 | 5470 | -2.38 | 0 | 10119.77 | 2317 | 1 | 219 | 44 |
| Q5-B4-be0-safe | H4 | 10 | 12225 | -12039.93 | 81.65 | 5557 | -2.37 | 0 | 11038.35 | 2603 | 2 | 541 | 42 |
| Q5-B4-be0-equal | H4 | 10 | 12064 | -17535.11 | 84.74 | 7159 | -4.78 | 0 | 9869.18 | 2612 | 1 | 874 | 43 |
| Q5-B4-be0-none | H4 | 10 | 12534 | -11286.68 | 74.87 | 5470 | -2.37 | 0 | 10419.95 | 2496 | 1 | 204 | 42 |
| Q5-B1-be1-safe | H4 | 10 | 18659 | -29296.70 | 90.00 | 7294 | -2.27 | 0 | 11447.93 | 10014 | 0 | 18314 | 48 |
| Q5-B1-be1-equal | H4 | 10 | 15559 | -32098.82 | 90.37 | 7294 | -4.58 | 0 | 10262.71 | 9757 | 0 | 26696 | 46 |
| Q5-B1-be1-none | H4 | 10 | 21670 | -27370.62 | 86.72 | 7294 | -2.28 | 0 | 11228.49 | 9770 | 0 | 10821 | 52 |
| Q5-B1-be0-safe | H4 | 10 | 17135 | -29510.09 | 90.19 | 7294 | -2.27 | 0 | 11284.99 | 10111 | 0 | 21462 | 46 |
| Q5-B1-be0-equal | H4 | 10 | 16122 | -33690.41 | 89.56 | 7294 | -4.58 | 0 | 10019.04 | 10032 | 0 | 24257 | 49 |
| Q5-B1-be0-none | H4 | 10 | 22223 | -26958.94 | 82.25 | 7294 | -2.28 | 0 | 11694.38 | 10319 | 0 | 8130 | 55 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q5: episodes, win rate, average win and loss, mean R in parts A and B (pooled over all cells and timeframes of a definition)

| base | break_even | adds | episodes | win_rate | avg_win_r | avg_loss_r | mean_r | episodes_A | mean_r_A | episodes_B | mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B3 | on | safe | 12678 | 0.217 | 1.987 | -0.736 | -0.143 | 8238 | -0.133 | 4440 | -0.161 |
| B3 | on | equal | 13317 | 0.208 | 2.265 | -0.764 | -0.131 | 8387 | -0.115 | 4930 | -0.158 |
| B3 | on | none | 13526 | 0.224 | 2.011 | -0.737 | -0.118 | 8417 | -0.107 | 5109 | -0.136 |
| B3 | off | safe | 12332 | 0.237 | 2.067 | -0.852 | -0.161 | 8090 | -0.140 | 4242 | -0.201 |
| B3 | off | equal | 13123 | 0.236 | 2.207 | -0.855 | -0.133 | 8259 | -0.113 | 4864 | -0.169 |
| B3 | off | none | 13195 | 0.246 | 2.100 | -0.856 | -0.128 | 8273 | -0.111 | 4922 | -0.157 |
| B4 | on | safe | 29131 | 0.313 | 1.250 | -0.665 | -0.065 | 21573 | -0.078 | 7558 | -0.027 |
| B4 | on | equal | 27792 | 0.274 | 1.546 | -0.700 | -0.083 | 20681 | -0.097 | 7111 | -0.044 |
| B4 | on | none | 33903 | 0.320 | 1.245 | -0.665 | -0.054 | 25515 | -0.063 | 8388 | -0.027 |
| B4 | off | safe | 29500 | 0.322 | 1.289 | -0.706 | -0.064 | 22067 | -0.076 | 7433 | -0.029 |
| B4 | off | equal | 28624 | 0.290 | 1.531 | -0.733 | -0.077 | 21395 | -0.091 | 7229 | -0.037 |
| B4 | off | none | 33990 | 0.329 | 1.277 | -0.706 | -0.054 | 25812 | -0.061 | 8178 | -0.030 |
| B1 | on | safe | 29686 | 0.310 | 1.187 | -0.702 | -0.115 | 22881 | -0.131 | 6805 | -0.063 |
| B1 | on | equal | 26593 | 0.267 | 1.507 | -0.742 | -0.138 | 21156 | -0.156 | 5437 | -0.069 |
| B1 | on | none | 42859 | 0.322 | 1.164 | -0.684 | -0.088 | 30290 | -0.097 | 12569 | -0.067 |
| B1 | off | safe | 27932 | 0.310 | 1.225 | -0.733 | -0.126 | 22179 | -0.141 | 5753 | -0.071 |
| B1 | off | equal | 26859 | 0.278 | 1.477 | -0.762 | -0.139 | 20962 | -0.161 | 5897 | -0.057 |
| B1 | off | none | 42873 | 0.325 | 1.197 | -0.706 | -0.087 | 29880 | -0.097 | 12993 | -0.064 |


### Q5: episodes with adds (pooled over all cells and timeframes)

| base | break_even | adds | episodes_with_adds | share_with_adds | adds_total | mean_r_with_adds | mean_r_without_adds | with_adds_lost | share_with_adds_lost | lost_gap | lost_time_limit | lost_data_end | lost_costs | lost_unsafe_size | lost_with_declined_add | adds_declined_total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B3 | on | safe | 942 | 0.074 | 1400 | 3.205 | -0.411 | 76 | 0.081 | 11 | 0 | 0 | 65 | 0 | 67 | 7167 |
| B3 | on | equal | 976 | 0.073 | 1084 | 0.970 | -0.218 | 520 | 0.533 | 10 | 0 | 0 | 17 | 493 | 181 | 8046 |
| B3 | off | safe | 1025 | 0.083 | 1502 | 3.259 | -0.471 | 82 | 0.080 | 11 | 0 | 0 | 71 | 0 | 73 | 7477 |
| B3 | off | equal | 522 | 0.040 | 601 | 1.313 | -0.193 | 215 | 0.412 | 3 | 0 | 0 | 13 | 199 | 119 | 9107 |
| B4 | on | safe | 2761 | 0.095 | 3923 | 2.217 | -0.304 | 182 | 0.066 | 29 | 0 | 0 | 153 | 0 | 128 | 16518 |
| B4 | on | equal | 5070 | 0.182 | 6342 | 0.742 | -0.267 | 2470 | 0.487 | 64 | 0 | 0 | 87 | 2319 | 893 | 13264 |
| B4 | off | safe | 2890 | 0.098 | 4095 | 2.258 | -0.316 | 183 | 0.063 | 28 | 0 | 0 | 155 | 0 | 135 | 17479 |
| B4 | off | equal | 4832 | 0.169 | 6062 | 0.800 | -0.255 | 2282 | 0.472 | 65 | 0 | 0 | 85 | 2132 | 857 | 15019 |
| B1 | on | safe | 2620 | 0.088 | 3779 | 2.109 | -0.331 | 174 | 0.066 | 22 | 0 | 0 | 152 | 0 | 152 | 30030 |
| B1 | on | equal | 4831 | 0.182 | 6061 | 0.759 | -0.338 | 2333 | 0.483 | 74 | 0 | 1 | 98 | 2160 | 1445 | 23790 |
| B1 | off | safe | 2559 | 0.092 | 3673 | 2.097 | -0.351 | 173 | 0.068 | 26 | 0 | 0 | 147 | 0 | 151 | 28508 |
| B1 | off | equal | 4488 | 0.167 | 5629 | 0.810 | -0.329 | 2084 | 0.464 | 63 | 0 | 1 | 86 | 1934 | 1290 | 25101 |


Reasons of the lost episodes with adds (net result below zero), in this order: gap = a stop filled beyond its level; time limit = closed by the 256-bar limit; data end; costs = result before commission and financing at or above zero (spread is inside the fills); unsafe size = result before costs below zero without a gap (only with equal adds). `lost_with_declined_add` = lost episodes in which at least one add was declined (caps, minimum volume, margin, or no safe volume exists).


### Q5: no adds against equal adds against safe adds (mean R per episode, parts A and B)

| base | break_even | mean_r_A_none | mean_r_A_equal | mean_r_A_safe | mean_r_B_none | mean_r_B_equal | mean_r_B_safe |
|---|---|---|---|---|---|---|---|
| B1 | off | -0.097 | -0.161 | -0.141 | -0.064 | -0.057 | -0.071 |
| B1 | on | -0.097 | -0.156 | -0.131 | -0.067 | -0.069 | -0.063 |
| B3 | off | -0.111 | -0.113 | -0.140 | -0.157 | -0.169 | -0.201 |
| B3 | on | -0.107 | -0.115 | -0.133 | -0.136 | -0.158 | -0.161 |
| B4 | off | -0.061 | -0.091 | -0.076 | -0.030 | -0.037 | -0.029 |
| B4 | on | -0.063 | -0.097 | -0.078 | -0.027 | -0.044 | -0.027 |


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (21):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| D1 | long | fx_major_minor | AUDNZD | not run on the event simulator: conversion: ValueError: conversion series for NZD starts 1994-02-01, after the first bar of AUDNZD (1994-01-03) |
| D1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |
| H4 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H4 |
| H4 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |
| D1 | long | share_us | PYPL.US-24 | excluded (D-034): 24-hour copy of PYPL.US in the same cell |
| D1 | recent | share_us | ADBE.US-24 | excluded (D-034): 24-hour copy of ADBE.US in the same cell |
| D1 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| D1 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| D1 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |
| D1 | recent | share_us | GOOG.US-24 | excluded (D-034): 24-hour copy of GOOG.US in the same cell |
| D1 | recent | share_us | INTC.US-24 | excluded (D-034): 24-hour copy of INTC.US in the same cell |
| D1 | recent | share_us | JNJ.US-24 | excluded (D-034): 24-hour copy of JNJ.US in the same cell |
| D1 | recent | share_us | KO.US-24 | excluded (D-034): 24-hour copy of KO.US in the same cell |
| D1 | recent | share_us | MSFT.US-24 | excluded (D-034): 24-hour copy of MSFT.US in the same cell |
| D1 | recent | share_us | UBER.US-24 | excluded (D-034): 24-hour copy of UBER.US in the same cell |
| D1 | recent | share_us | UNH.US-24 | excluded (D-034): 24-hour copy of UNH.US in the same cell |
| H4 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| H4 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| H4 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| add_skip_episode_cap | 93830 |
| add_skip_episode_cap_runs | 93822 |
| add_skip_gap | 22 |
| add_skip_gap_runs | 22 |
| add_skip_margin | 2 |
| add_skip_margin_runs | 2 |
| add_skip_safe_none | 107000 |
| add_skip_safe_none_runs | 106989 |
| add_skip_spread_hour | 2287 |
| add_skip_stopped_out | 334 |
| add_skip_stopped_out_runs | 334 |
| add_skip_total_cap | 318 |
| add_skip_total_cap_runs | 318 |
| skip_margin | 38 |
| skip_margin_runs | 38 |
| skip_min_volume | 2570463 |
| skip_min_volume_runs | 1573240 |
| skip_no_swing_or_atr | 612 |
| skip_stop_beyond_4A | 1881802 |
| skip_total_cap | 191696 |
| skip_total_cap_runs | 119399 |
| spread_hour | 8873 |


## Q5_100k: run P3-0076

Run footer: `run P3-0076 | data 8c1cdac9326c644a | 1999-01-04 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

**ACCOUNT OF 100,000 USD.** These are the definitions of Q5 that were run again in the cells where at least 90% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.

### Tested, passed A, survivors, expected by chance

16 definitions x cells tested (6 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.02 passing A and 0.0005 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=D1 | 4 | 0 | 0 | 0.01 | 0.0001 | 0 |
| tf=H1 | 12 | 0 | 0 | 0.02 | 0.0004 | 0 |


By base and timeframe:

| tf | base | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| D1 | B1 | 4 | 0 | 0 | 0 |
| H1 | B1 | 12 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q5-B1-be1-safe-100k | 13040 | 0.280 | 1.064 | -0.699 | -0.206 | 0.591 | 736 | 0.230 | 2.425 | -0.857 | -0.104 | 0.843 |
| Q5-B1-be1-equal-100k | 13054 | 0.251 | 1.337 | -0.728 | -0.209 | 0.617 | 510 | 0.212 | 2.515 | -0.917 | -0.190 | 0.737 |
| Q5-B1-be1-none-100k | 14896 | 0.290 | 1.107 | -0.702 | -0.178 | 0.644 | 567 | 0.219 | 2.326 | -0.894 | -0.190 | 0.728 |
| Q5-B1-be0-safe-100k | 13159 | 0.289 | 1.096 | -0.732 | -0.203 | 0.610 | 750 | 0.256 | 2.450 | -0.996 | -0.114 | 0.847 |
| Q5-B1-be0-equal-100k | 13339 | 0.263 | 1.344 | -0.756 | -0.202 | 0.636 | 591 | 0.245 | 2.408 | -1.018 | -0.177 | 0.769 |
| Q5-B1-be0-none-100k | 15165 | 0.301 | 1.134 | -0.736 | -0.174 | 0.662 | 677 | 0.257 | 2.323 | -1.018 | -0.159 | 0.789 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q5-B1-be1-safe-100k | D1 | 1 | 14 | -14000.10 | 16.86 | 1387 | -5.40 | 0 | 11025.50 | 0 | 0 | 0 | 1 |
| Q5-B1-be1-equal-100k | D1 | 1 | 14 | -14000.10 | 16.86 | 1387 | -5.40 | 0 | 11025.50 | 0 | 0 | 0 | 1 |
| Q5-B1-be0-safe-100k | D1 | 1 | 14 | -14000.10 | 16.86 | 1387 | -5.40 | 0 | 11025.50 | 0 | 0 | 0 | 1 |
| Q5-B1-be0-equal-100k | D1 | 1 | 14 | -14000.10 | 16.86 | 1387 | -5.40 | 0 | 11025.50 | 0 | 0 | 0 | 1 |
| Q5-B1-be1-safe-100k | H1 | 2 | 13762 | -199552.10 | 99.86 | 7292 | -2.35 | 0 | 8207.19 | 1 | 4 | 184764 | 0 |
| Q5-B1-be1-equal-100k | H1 | 2 | 13550 | -199605.20 | 99.87 | 7292 | -2.66 | 0 | 8108.19 | 0 | 5 | 185288 | 0 |
| Q5-B1-be1-none-100k | H1 | 2 | 15463 | -199593.70 | 99.87 | 7292 | -2.36 | 0 | 8175.38 | 0 | 4 | 180463 | 0 |
| Q5-B1-be0-safe-100k | H1 | 2 | 13895 | -199567.50 | 99.86 | 7292 | -2.35 | 0 | 8259.45 | 2 | 4 | 183990 | 0 |
| Q5-B1-be0-equal-100k | H1 | 2 | 13916 | -199599.10 | 99.87 | 7292 | -2.52 | 0 | 8098.18 | 1 | 4 | 183925 | 0 |
| Q5-B1-be0-none-100k | H1 | 2 | 15842 | -199592.10 | 99.87 | 7292 | -2.34 | 0 | 8265.30 | 2 | 4 | 179094 | 0 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q5: episodes, win rate, average win and loss, mean R in parts A and B (pooled over all cells and timeframes of a definition)

| base | break_even | adds | episodes | win_rate | avg_win_r | avg_loss_r | mean_r | episodes_A | mean_r_A | episodes_B | mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | on | safe | 13776 | 0.277 | 1.125 | -0.708 | -0.200 | 13040 | -0.206 | 736 | -0.104 |
| B1 | on | equal | 13564 | 0.250 | 1.375 | -0.735 | -0.208 | 13054 | -0.209 | 510 | -0.190 |
| B1 | on | none | 15463 | 0.287 | 1.141 | -0.709 | -0.178 | 14896 | -0.178 | 567 | -0.190 |
| B1 | off | safe | 13909 | 0.288 | 1.161 | -0.747 | -0.198 | 13159 | -0.203 | 750 | -0.114 |
| B1 | off | equal | 13930 | 0.263 | 1.386 | -0.767 | -0.201 | 13339 | -0.202 | 591 | -0.177 |
| B1 | off | none | 15842 | 0.299 | 1.177 | -0.749 | -0.173 | 15165 | -0.174 | 677 | -0.159 |


### Q5: episodes with adds (pooled over all cells and timeframes)

| base | break_even | adds | episodes_with_adds | share_with_adds | adds_total | mean_r_with_adds | mean_r_without_adds | with_adds_lost | share_with_adds_lost | lost_gap | lost_time_limit | lost_data_end | lost_costs | lost_unsafe_size | lost_with_declined_add | adds_declined_total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | on | safe | 1322 | 0.096 | 1827 | 1.669 | -0.399 | 135 | 0.102 | 4 | 0 | 0 | 131 | 0 | 108 | 12022 |
| B1 | on | equal | 2308 | 0.170 | 2790 | 0.617 | -0.378 | 1150 | 0.498 | 35 | 0 | 0 | 31 | 1084 | 672 | 10795 |
| B1 | off | safe | 1362 | 0.098 | 1884 | 1.729 | -0.407 | 139 | 0.102 | 6 | 0 | 0 | 133 | 0 | 112 | 12377 |
| B1 | off | equal | 2185 | 0.157 | 2655 | 0.638 | -0.358 | 1085 | 0.497 | 33 | 0 | 0 | 28 | 1024 | 637 | 11593 |


Reasons of the lost episodes with adds (net result below zero), in this order: gap = a stop filled beyond its level; time limit = closed by the 256-bar limit; data end; costs = result before commission and financing at or above zero (spread is inside the fills); unsafe size = result before costs below zero without a gap (only with equal adds). `lost_with_declined_add` = lost episodes in which at least one add was declined (caps, minimum volume, margin, or no safe volume exists).


### Q5: no adds against equal adds against safe adds (mean R per episode, parts A and B)

| base | break_even | mean_r_A_none | mean_r_A_equal | mean_r_A_safe | mean_r_B_none | mean_r_B_equal | mean_r_B_safe |
|---|---|---|---|---|---|---|---|
| B1 | off | -0.174 | -0.202 | -0.203 | -0.159 | -0.177 | -0.114 |
| B1 | on | -0.178 | -0.209 | -0.206 | -0.190 | -0.190 | -0.104 |


### Skipped and failed (every unit)

No definition x cell failed.


No instrument was left out.


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| add_skip_episode_cap | 22386 |
| add_skip_episode_cap_runs | 22384 |
| add_skip_gap | 2 |
| add_skip_gap_runs | 2 |
| add_skip_margin | 2 |
| add_skip_margin_runs | 2 |
| add_skip_safe_none | 24397 |
| add_skip_safe_none_runs | 24395 |
| add_skip_spread_hour | 1200 |
| skip_margin | 29 |
| skip_margin_runs | 23 |
| skip_min_volume | 1929019 |
| skip_min_volume_runs | 1097524 |
| skip_stop_beyond_4A | 1229667 |
| skip_total_cap | 9 |
| skip_total_cap_runs | 6 |


## Q7: run P3-0074

Run footer: `run P3-0074 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

### Tested, passed A, survivors, expected by chance

36 definitions x cells tested (12 definitions on 3 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.05 passing A and 0.0011 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 36 | 0 | 0 | 0.05 | 0.0011 | 0 |


By trigger and timeframe:

| tf | trigger | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | B3 | 18 | 0 | 0 | 0 |
| H1 | B4 | 18 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q7-B3-z1-L2 | 6338 | 0.671 | 0.344 | -0.980 | -0.091 | 0.717 | 3722 | 0.665 | 0.348 | -0.961 | -0.091 | 0.718 |
| Q7-B3-z1-L3 | 4981 | 0.747 | 0.203 | -0.907 | -0.077 | 0.663 | 3104 | 0.760 | 0.196 | -0.818 | -0.048 | 0.757 |
| Q7-B3-z1-L4 | 2634 | 0.779 | 0.119 | -0.809 | -0.086 | 0.517 | 1614 | 0.766 | 0.114 | -0.688 | -0.074 | 0.543 |
| Q7-B3-z2-L2 | 5152 | 0.694 | 0.338 | -0.952 | -0.057 | 0.806 | 2810 | 0.692 | 0.335 | -1.100 | -0.107 | 0.684 |
| Q7-B3-z2-L3 | 2640 | 0.787 | 0.194 | -0.893 | -0.037 | 0.803 | 2001 | 0.807 | 0.194 | -1.441 | -0.121 | 0.564 |
| Q7-B3-z2-L4 | 406 | 0.793 | 0.113 | -0.831 | -0.082 | 0.521 | 499 | 0.794 | 0.111 | -1.889 | -0.302 | 0.227 |
| Q7-B4-z1-L2 | 15458 | 0.678 | 0.341 | -0.983 | -0.085 | 0.730 | 1828 | 0.650 | 0.354 | -0.984 | -0.113 | 0.670 |
| Q7-B4-z1-L3 | 8838 | 0.728 | 0.199 | -0.906 | -0.102 | 0.588 | 1713 | 0.737 | 0.187 | -0.814 | -0.076 | 0.646 |
| Q7-B4-z1-L4 | 5960 | 0.771 | 0.117 | -0.770 | -0.086 | 0.511 | 1471 | 0.737 | 0.114 | -0.675 | -0.094 | 0.471 |
| Q7-B4-z2-L2 | 12528 | 0.700 | 0.340 | -0.950 | -0.047 | 0.835 | 4168 | 0.700 | 0.340 | -1.041 | -0.074 | 0.762 |
| Q7-B4-z2-L3 | 5478 | 0.777 | 0.194 | -0.902 | -0.051 | 0.747 | 3243 | 0.795 | 0.193 | -1.142 | -0.080 | 0.658 |
| Q7-B4-z2-L4 | 1225 | 0.816 | 0.116 | -0.901 | -0.070 | 0.575 | 1598 | 0.823 | 0.114 | -1.043 | -0.091 | 0.510 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q7-B3-z1-L2 | H1 | 3 | 10060 | -17570.16 | 88.33 | 7233 | -1.39 | 0 | 1979.75 | 2 | 0 | 685 | 0 |
| Q7-B3-z1-L3 | H1 | 3 | 8085 | -13207.44 | 62.81 | 7270 | -1.59 | 0 | 1336.09 | 0 | 0 | 2784 | 0 |
| Q7-B3-z1-L4 | H1 | 3 | 4248 | -10056.01 | 50.75 | 7243 | -1.89 | 0 | 949.56 | 0 | 0 | 6850 | 0 |
| Q7-B3-z2-L2 | H1 | 3 | 7962 | -14917.69 | 75.88 | 7257 | -54.19 | 0 | 3862.95 | 58 | 0 | 1380 | 6 |
| Q7-B3-z2-L3 | H1 | 3 | 4641 | -12236.82 | 97.13 | 7255 | -96.85 | 0 | 2162.69 | 17 | 0 | 5592 | 5 |
| Q7-B3-z2-L4 | H1 | 3 | 905 | -7804.14 | 59.80 | 6774 | -54.03 | 0 | 518.51 | 0 | 0 | 10256 | 1 |
| Q7-B4-z1-L2 | H1 | 3 | 17286 | -23329.87 | 94.71 | 7269 | -2.82 | 0 | 3279.23 | 21 | 1 | 57976 | 1 |
| Q7-B4-z1-L3 | H1 | 3 | 10551 | -20391.97 | 86.57 | 7271 | -2.02 | 0 | 2001.57 | 1 | 0 | 68189 | 0 |
| Q7-B4-z1-L4 | H1 | 3 | 7431 | -16235.13 | 73.41 | 7258 | -3.58 | 0 | 1616.42 | 8 | 0 | 72768 | 0 |
| Q7-B4-z2-L2 | H1 | 3 | 16696 | -17846.77 | 84.89 | 7272 | -31.89 | 0 | 7145.51 | 4298 | 0 | 31282 | 8 |
| Q7-B4-z2-L3 | H1 | 3 | 8721 | -14851.85 | 78.98 | 7268 | -53.58 | 0 | 4091.42 | 1512 | 0 | 58200 | 6 |
| Q7-B4-z2-L4 | H1 | 3 | 2823 | -8367.14 | 55.43 | 7174 | -35.33 | 0 | 1555.59 | 221 | 0 | 76008 | 4 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q7: episodes, win rate, average win and loss, mean R in parts A and B (pooled over the three H1 cells)

| trigger | zone_A | max_legs | episodes | win_rate | avg_win_r | avg_loss_r | mean_r | episodes_A | mean_r_A | episodes_B | mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B3 | 1 | 2 | 10060 | 0.669 | 0.346 | -0.973 | -0.091 | 6338 | -0.091 | 3722 | -0.091 |
| B3 | 1 | 3 | 8085 | 0.752 | 0.200 | -0.874 | -0.066 | 4981 | -0.077 | 3104 | -0.048 |
| B3 | 1 | 4 | 4248 | 0.774 | 0.117 | -0.761 | -0.081 | 2634 | -0.086 | 1614 | -0.074 |
| B3 | 2 | 2 | 7962 | 0.693 | 0.337 | -1.004 | -0.074 | 5152 | -0.057 | 2810 | -0.107 |
| B3 | 2 | 3 | 4641 | 0.796 | 0.194 | -1.116 | -0.074 | 2640 | -0.037 | 2001 | -0.121 |
| B3 | 2 | 4 | 905 | 0.793 | 0.112 | -1.414 | -0.203 | 406 | -0.082 | 499 | -0.302 |
| B4 | 1 | 2 | 17286 | 0.675 | 0.342 | -0.983 | -0.088 | 15458 | -0.085 | 1828 | -0.113 |
| B4 | 1 | 3 | 10551 | 0.730 | 0.197 | -0.891 | -0.097 | 8838 | -0.102 | 1713 | -0.076 |
| B4 | 1 | 4 | 7431 | 0.764 | 0.116 | -0.749 | -0.088 | 5960 | -0.086 | 1471 | -0.094 |
| B4 | 2 | 2 | 16696 | 0.700 | 0.340 | -0.972 | -0.054 | 12528 | -0.047 | 4168 | -0.074 |
| B4 | 2 | 3 | 8721 | 0.784 | 0.194 | -0.986 | -0.062 | 5478 | -0.051 | 3243 | -0.080 |
| B4 | 2 | 4 | 2823 | 0.820 | 0.115 | -0.980 | -0.082 | 1225 | -0.070 | 1598 | -0.091 |


### Q7: how baskets ended (share of baskets) and costs against the result before costs

| trigger | zone_A | max_legs | share_1_legs | share_2_legs | share_3_legs | share_4_legs | share_target | share_hard_stop | share_time | share_data_end | share_legs_declined | gross_before_spread_usd | spread_usd | financing_usd | commission_usd | spread_share_of_gross | financing_share_of_gross |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B3 | 1 | 2 | 0.328 | 0.672 | 0.000 | 0.000 | 0.674 | 0.326 | 0.000 | 0.000 | 0.000 | -5525.00 | 6085.71 | 1979.75 | 3979.71 |  |  |
| B3 | 1 | 3 | 0.331 | 0.212 | 0.457 | 0.000 | 0.757 | 0.242 | 0.000 | 0.000 | 0.000 | -4497.31 | 4538.97 | 1336.09 | 2835.07 |  |  |
| B3 | 1 | 4 | 0.335 | 0.205 | 0.143 | 0.318 | 0.781 | 0.218 | 0.000 | 0.000 | 0.000 | -3700.50 | 3360.27 | 949.56 | 2045.68 |  |  |
| B3 | 2 | 2 | 0.317 | 0.683 | 0.000 | 0.000 | 0.695 | 0.278 | 0.025 | 0.001 | 0.000 | -5434.84 | 3505.41 | 3862.95 | 2114.49 |  |  |
| B3 | 2 | 3 | 0.321 | 0.229 | 0.449 | 0.000 | 0.795 | 0.181 | 0.023 | 0.001 | 0.000 | -6368.82 | 2288.16 | 2162.69 | 1417.15 |  |  |
| B3 | 2 | 4 | 0.312 | 0.225 | 0.138 | 0.325 | 0.807 | 0.185 | 0.008 | 0.001 | 0.000 | -5989.74 | 882.12 | 518.51 | 413.77 |  |  |
| B4 | 1 | 2 | 0.328 | 0.672 | 0.000 | 0.000 | 0.682 | 0.317 | 0.001 | 0.000 | 0.000 | -5310.53 | 9584.96 | 3279.23 | 5155.15 |  |  |
| B4 | 1 | 3 | 0.332 | 0.210 | 0.458 | 0.000 | 0.737 | 0.263 | 0.001 | 0.000 | 0.000 | -8911.64 | 6408.69 | 2001.57 | 3070.06 |  |  |
| B4 | 1 | 4 | 0.334 | 0.217 | 0.132 | 0.316 | 0.775 | 0.225 | 0.001 | 0.000 | 0.000 | -5052.30 | 6519.25 | 1616.42 | 3047.17 |  |  |
| B4 | 2 | 2 | 0.329 | 0.671 | 0.000 | 0.000 | 0.702 | 0.270 | 0.028 | 0.000 | 0.000 | -1085.76 | 6192.37 | 7145.51 | 3423.14 |  |  |
| B4 | 2 | 3 | 0.328 | 0.220 | 0.452 | 0.000 | 0.786 | 0.191 | 0.022 | 0.001 | 0.000 | -3983.72 | 4362.91 | 4091.41 | 2413.81 |  |  |
| B4 | 2 | 4 | 0.327 | 0.203 | 0.148 | 0.321 | 0.830 | 0.160 | 0.009 | 0.001 | 0.000 | -2504.06 | 3082.77 | 1555.59 | 1224.72 |  |  |


`share_k_legs` = baskets with k legs filled (share of all baskets). `share_target` / `share_hard_stop` = baskets closed by a level with a result before commission and financing above zero / at or below zero; `share_time` = closed by the 256-bar limit. `gross_before_spread_usd` = sum over baskets of the result before commission, financing and spread; `spread_share_of_gross` and `financing_share_of_gross` are the paid amounts divided by it (empty when that sum is not positive; the USD amounts are always given).


### Q7: largest margin used (worst over the cells), split closes and legs declined by margin

| definition | episodes | margin_max_usd | margin_max_pct_of_equity | split_closes | legs_declined_margin |
|---|---|---|---|---|---|
| Q7-B3-z1-L2 | 10060 | 5235.37 | 94.01 | 811 | 1 |
| Q7-B3-z1-L3 | 8085 | 4128.88 | 72.23 | 766 | 0 |
| Q7-B3-z1-L4 | 4248 | 5292.71 | 76.00 | 496 | 0 |
| Q7-B3-z2-L2 | 7962 | 3229.82 | 47.24 | 494 | 0 |
| Q7-B3-z2-L3 | 4641 | 2922.92 | 35.90 | 346 | 0 |
| Q7-B3-z2-L4 | 905 | 3481.36 | 39.08 | 83 | 0 |
| Q7-B4-z1-L2 | 17286 | 7509.48 | 76.69 | 1326 | 5 |
| Q7-B4-z1-L3 | 10551 | 4616.83 | 87.39 | 1082 | 1 |
| Q7-B4-z1-L4 | 7431 | 4945.14 | 97.01 | 890 | 3 |
| Q7-B4-z2-L2 | 16696 | 5319.22 | 85.34 | 966 | 0 |
| Q7-B4-z2-L3 | 8721 | 3951.51 | 50.80 | 602 | 0 |
| Q7-B4-z2-L4 | 2823 | 4372.42 | 51.94 | 288 | 0 |


### Skipped and failed (every unit)

No definition x cell failed.


Instruments and cells left out (2):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H1 | long | index | HK50 | not run on the event simulator: conversion: ValueError: USDHKD has track none: it has no discovery data (PLAN v1.2 section 4) |


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| leg_declined_margin | 10 |
| leg_declined_margin_runs | 10 |
| skip_margin | 1 |
| skip_margin_runs | 1 |
| skip_min_volume | 391975 |
| skip_min_volume_runs | 391970 |
| skip_total_cap | 6139 |
| skip_total_cap_runs | 6138 |
| split_close | 8150 |
| spread_hour | 9276 |


## Q7_100k: run P3-0077

Run footer: `run P3-0077 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`

**ACCOUNT OF 100,000 USD.** These are the definitions of Q7 that were run again in the cells where at least 90% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.

### Tested, passed A, survivors, expected by chance

8 definitions x cells tested (5 definitions on 2 cells); passed part A: 0; survivors (A and B): 0. By chance alone we would expect 0.01 passing A and 0.0002 surviving. Definitions x cells with no episode at all: 0.

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| tf=H1 | 8 | 0 | 0 | 0.01 | 0.0002 | 0 |


By trigger and timeframe:

| tf | trigger | tested | passed_A | survivors | no_episode |
|---|---|---|---|---|---|
| H1 | B3 | 2 | 0 | 0 | 0 |
| H1 | B4 | 6 | 0 | 0 | 0 |


No definition x cell passed part A.


No survivors. This is a negative result and is reported as such.


### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)

Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).


| definition | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | profit_factor_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B | profit_factor_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q7-B3-z2-L4-100k | 5207 | 0.838 | 0.121 | -0.830 | -0.033 | 0.752 | 3433 | 0.838 | 0.116 | -1.023 | -0.068 | 0.589 |
| Q7-B4-z1-L3-100k | 6780 | 0.704 | 0.204 | -0.911 | -0.126 | 0.533 | 400 | 0.635 | 0.176 | -0.889 | -0.213 | 0.344 |
| Q7-B4-z1-L4-100k | 20381 | 0.796 | 0.122 | -0.810 | -0.069 | 0.586 | 1967 | 0.726 | 0.114 | -0.678 | -0.103 | 0.446 |
| Q7-B4-z2-L3-100k | 5730 | 0.761 | 0.195 | -0.872 | -0.060 | 0.711 | 1757 | 0.754 | 0.197 | -1.242 | -0.158 | 0.485 |
| Q7-B4-z2-L4-100k | 13519 | 0.842 | 0.120 | -0.815 | -0.027 | 0.787 | 8275 | 0.831 | 0.123 | -0.870 | -0.045 | 0.694 |


### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)

| definition | tf | cells | episodes | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | skipped_4pct_rule_runs | skipped_margin_runs | skipped_min_volume_runs | data_end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q7-B3-z2-L4-100k | H1 | 2 | 8640 | -129264.40 | 73.09 | 7271 | -54.45 | 0 | 26118.20 | 98 | 0 | 45 | 9 |
| Q7-B4-z1-L3-100k | H1 | 1 | 7180 | -98315.70 | 98.32 | 7271 | -2.42 | 0 | 7198.33 | 0 | 0 | 18588 | 0 |
| Q7-B4-z1-L4-100k | H1 | 2 | 22348 | -193413.30 | 96.84 | 7264 | -3.19 | 0 | 18469.13 | 349 | 0 | 46978 | 0 |
| Q7-B4-z2-L3-100k | H1 | 1 | 7487 | -95457.00 | 95.49 | 7270 | -61.98 | 0 | 18306.70 | 692 | 0 | 6774 | 0 |
| Q7-B4-z2-L4-100k | H1 | 2 | 21794 | -159505.90 | 84.65 | 7220 | -33.77 | 0 | 50835.80 | 14226 | 0 | 1279 | 11 |


`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.


### Q7: episodes, win rate, average win and loss, mean R in parts A and B (pooled over the three H1 cells)

| trigger | zone_A | max_legs | episodes | win_rate | avg_win_r | avg_loss_r | mean_r | episodes_A | mean_r_A | episodes_B | mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B3 | 2 | 4 | 8640 | 0.838 | 0.119 | -0.907 | -0.047 | 5207 | -0.033 | 3433 | -0.068 |
| B4 | 1 | 3 | 7180 | 0.700 | 0.203 | -0.909 | -0.131 | 6780 | -0.126 | 400 | -0.213 |
| B4 | 1 | 4 | 22348 | 0.790 | 0.121 | -0.795 | -0.072 | 20381 | -0.069 | 1967 | -0.103 |
| B4 | 2 | 3 | 7487 | 0.759 | 0.195 | -0.961 | -0.083 | 5730 | -0.060 | 1757 | -0.158 |
| B4 | 2 | 4 | 21794 | 0.838 | 0.121 | -0.837 | -0.034 | 13519 | -0.027 | 8275 | -0.045 |


### Q7: how baskets ended (share of baskets) and costs against the result before costs

| trigger | zone_A | max_legs | share_1_legs | share_2_legs | share_3_legs | share_4_legs | share_target | share_hard_stop | share_time | share_data_end | share_legs_declined | gross_before_spread_usd | spread_usd | financing_usd | commission_usd | spread_share_of_gross | financing_share_of_gross |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B3 | 2 | 4 | 0.317 | 0.223 | 0.152 | 0.308 | 0.840 | 0.132 | 0.027 | 0.001 | 0.000 | -59064.40 | 27848.50 | 26118.20 | 16233.40 |  |  |
| B4 | 1 | 3 | 0.308 | 0.182 | 0.510 | 0.000 | 0.708 | 0.290 | 0.002 | 0.000 | 0.000 | -55590.00 | 25708.20 | 7198.33 | 9819.11 |  |  |
| B4 | 1 | 4 | 0.327 | 0.202 | 0.136 | 0.335 | 0.798 | 0.201 | 0.000 | 0.000 | 0.000 | -96977.50 | 42012.90 | 18469.20 | 35953.80 |  |  |
| B4 | 2 | 3 | 0.322 | 0.213 | 0.465 | 0.000 | 0.760 | 0.202 | 0.038 | 0.000 | 0.000 | -47044.50 | 22876.20 | 18306.70 | 7229.60 |  |  |
| B4 | 2 | 4 | 0.327 | 0.219 | 0.147 | 0.307 | 0.839 | 0.130 | 0.030 | 0.001 | 0.000 | -26067.10 | 53970.70 | 50835.80 | 28632.30 |  |  |


`share_k_legs` = baskets with k legs filled (share of all baskets). `share_target` / `share_hard_stop` = baskets closed by a level with a result before commission and financing above zero / at or below zero; `share_time` = closed by the 256-bar limit. `gross_before_spread_usd` = sum over baskets of the result before commission, financing and spread; `spread_share_of_gross` and `financing_share_of_gross` are the paid amounts divided by it (empty when that sum is not positive; the USD amounts are always given).


### Q7: largest margin used (worst over the cells), split closes and legs declined by margin

| definition | episodes | margin_max_usd | margin_max_pct_of_equity | split_closes | legs_declined_margin |
|---|---|---|---|---|---|
| Q7-B3-z2-L4-100k | 8640 | 33086.40 | 47.57 | 576 | 0 |
| Q7-B4-z1-L4-100k | 22348 | 48703.50 | 52.37 | 2011 | 3 |
| Q7-B4-z2-L4-100k | 21794 | 33268.00 | 62.54 | 1336 | 0 |
| Q7-B4-z1-L3-100k | 7180 | 22206.00 | 24.29 | 825 | 1 |
| Q7-B4-z2-L3-100k | 7487 | 12741.20 | 55.07 | 583 | 0 |


### Skipped and failed (every unit)

No definition x cell failed.


No instrument was left out.


Declined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):

| reason | count |
|---|---|
| leg_declined_margin | 4 |
| leg_declined_margin_runs | 4 |
| skip_min_volume | 73665 |
| skip_min_volume_runs | 73664 |
| skip_total_cap | 15365 |
| skip_total_cap_runs | 15365 |
| split_close | 5331 |
| spread_hour | 2633 |


## Q2 rerun (D-046 cells) against P3-0045

Published: run P3-0045. Rerun: run P3-0059. Compared: the cells touched by the broken-bar rule D-046 (D1 long:fx_major_minor; D1 recent:share_us; H4 recent:share_us). The commodity cells, whose instrument lists changed because of the metals, are in their own section.

### Tested, passed A, survivors per cell (published against rerun)

| tf | cell | tested_pub | tested_new | passed_A_pub | passed_A_new | survivors_pub | survivors_new | episodes_pub | episodes_new |
|---|---|---|---|---|---|---|---|---|---|
| D1 | long:fx_major_minor | 12 | 12 | 0 | 0 | 0 | 0 | 12441 | 12432 |
| D1 | recent:share_us | 12 | 12 | 0 | 0 | 0 | 0 | 7617 | 7648 |
| H4 | recent:share_us | 12 | 12 | 0 | 0 | 0 | 0 | 23611 | 23779 |


Total over the compared cells (published / rerun): tested 36 / 36; passed A 0 / 0; survivors 0 / 0.


### Mean R (episode-weighted, parts A and B) and account results per definition over the compared cells

| definition | mean_r_A_pub | mean_r_A_new | mean_r_B_pub | mean_r_B_new | episodes_pub | episodes_new | net_usd_pub | net_usd_new | max_dd_pct_worst_pub | max_dd_pct_worst_new |
|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5 | -0.014 | -0.032 | -0.213 | -0.269 | 5749 | 5796 | -5470.29 | -5880.21 | 69.84 | 75.71 |
| Q2-B1-g1 | -0.056 | -0.080 | -0.215 | -0.222 | 6228 | 6249 | -6409.52 | -6761.48 | 69.74 | 74.75 |
| Q2-B1-noadd0.125 | -0.036 | -0.068 | -0.191 | -0.205 | 7576 | 7576 | -6451.92 | -7640.72 | 65.14 | 70.51 |
| Q2-B1-noadd0.5 | -0.001 | 0.013 | -0.124 | -0.101 | 6121 | 6117 | -9822.53 | -8550.21 | 75.36 | 63.59 |
| Q2-B2-g0.5 | 0.092 | 0.118 | -0.295 | -0.393 | 3482 | 3555 | -3696.36 | -3554.04 | 60.73 | 69.52 |
| Q2-B2-g1 | 0.056 | 0.028 | -0.292 | -0.412 | 3817 | 3899 | -4423.81 | -6487.56 | 64.17 | 72.49 |
| Q2-B2-noadd0.125 | -0.049 | -0.028 | -0.254 | -0.257 | 4155 | 4151 | -4813.36 | -4316.30 | 65.16 | 63.23 |
| Q2-B2-noadd0.5 | -0.010 | -0.023 | -0.223 | -0.189 | 3169 | 3147 | -9643.37 | -9916.35 | 66.26 | 66.21 |
| Q2-B3-g0.5 | -0.578 | -0.576 | -0.679 | -0.677 | 875 | 874 | -4899.25 | -4892.75 | 51.39 | 51.32 |
| Q2-B3-g1 | -0.490 | -0.488 | -0.724 | -0.724 | 886 | 885 | -4699.73 | -4689.43 | 49.92 | 49.83 |
| Q2-B3-noadd0.125 | -0.237 | -0.236 | -0.299 | -0.299 | 857 | 856 | -2412.32 | -2403.75 | 25.34 | 25.25 |
| Q2-B3-noadd0.5 | -0.188 | -0.187 | -0.310 | -0.313 | 754 | 754 | -6045.52 | -6054.56 | 64.17 | 64.25 |


### Definitions whose pass / fail status changed

None: of the 36 definitions x cells compared, no pass A, pass B or survivor flag differs between the published run and the rerun.


## Q2 rerun, 100,000 USD variant, against P3-0048

Published: run P3-0048. Rerun: run P3-0068. Compared: the cells touched by the broken-bar rule D-046 (D1 long:fx_major_minor; D1 recent:share_us; H4 recent:share_us). The commodity cells, whose instrument lists changed because of the metals, are in their own section.

### Tested, passed A, survivors per cell (published against rerun)

| tf | cell | tested_pub | tested_new | passed_A_pub | passed_A_new | survivors_pub | survivors_new | episodes_pub | episodes_new |
|---|---|---|---|---|---|---|---|---|---|
| D1 | long:fx_major_minor | 1 | 1 | 0 | 0 | 0 | 0 | 4308 | 4300 |


Total over the compared cells (published / rerun): tested 1 / 1; passed A 0 / 0; survivors 0 / 0.


### Mean R (episode-weighted, parts A and B) and account results per definition over the compared cells

| definition | mean_r_A_pub | mean_r_A_new | mean_r_B_pub | mean_r_B_new | episodes_pub | episodes_new | net_usd_pub | net_usd_new | max_dd_pct_worst_pub | max_dd_pct_worst_new |
|---|---|---|---|---|---|---|---|---|---|---|
| Q2-B1-noadd0.125 | 0.023 | 0.024 | -0.093 | -0.093 | 4308 | 4300 | -7290.41 | -6888.14 | 25.28 | 25.25 |


### Definitions whose pass / fail status changed

None: of the 1 definitions x cells compared, no pass A, pass B or survivor flag differs between the published run and the rerun.


## Q2 with the metals in the event simulator (new commodity cells), run P3-0059 against P3-0045

Instruments quoted in USD with a metal base (XAUUSD, XAGUSD, XPTUSD, XPDUSD) need no conversion series, and the metal crosses (XAUEUR, XAUAUD, XAUCHF, XAUGBP, XAUJPY, XAGEUR, XAGAUD) need only the series of their quote currency; margin is taken from the instrument's own price (programme s3l; test `test_metal_quoted_in_usd_has_the_same_margin_and_result_as_a_currency_converted_at_its_own_price`). H4 `recent:commodity` did not run in P3-0045 (fewer than 5 instruments) and runs now.

Instruments now run in the commodity cells:

| tf | cell | n_instruments_run | instruments |
|---|---|---|---|
| D1 | long:commodity | 10 | Copper;Soybeans;SpotCrude;Wheat;XAGEUR;XAGUSD;XAUAUD;XAUEUR;XAUUSD;XPTUSD |
| D1 | recent:commodity | 12 | Cocoa;Coffee;Cotton;LDSugar;NatGas;SpotBrent;Sugar;XAGAUD;XAUCHF;XAUGBP;XAUJPY;XPDUSD |
| H4 | recent:commodity | 6 | LDSugar;NatGas;SpotBrent;XAUCHF;XAUGBP;XAUJPY |


### Tested, passed A, survivors per commodity cell (published run against rerun)

| tf | cell | tested_pub | tested_new | passed_A_pub | passed_A_new | survivors_pub | survivors_new | episodes_pub | episodes_new |
|---|---|---|---|---|---|---|---|---|---|
| D1 | long:commodity | 12 | 12 | 0 | 0 | 0 | 0 | 1845 | 2062 |
| D1 | recent:commodity | 12 | 12 | 0 | 0 | 0 | 0 | 519 | 606 |
| H4 | recent:commodity | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 5628 |


### Results of the rerun in the commodity cells, per definition (episode-weighted mean R, accounts summed over the three cells)

| definition | episodes | mean_r_A | episodes_A | mean_r_B | episodes_B | net_usd_sum | max_dd_pct_worst |
|---|---|---|---|---|---|---|---|
| Q2-B1-g0.5 | 1105 | -0.188 | 797 | -0.056 | 308 | -1630.18 | 18.02 |
| Q2-B1-g1 | 1116 | -0.151 | 806 | -0.036 | 310 | -1129.60 | 15.98 |
| Q2-B1-noadd0.125 | 1041 | -0.134 | 757 | -0.058 | 284 | -1178.79 | 8.67 |
| Q2-B1-noadd0.5 | 2039 | -0.131 | 1167 | -0.156 | 872 | -9440.94 | 48.33 |
| Q2-B2-g0.5 | 606 | 0.180 | 427 | -0.136 | 179 | 374.91 | 19.85 |
| Q2-B2-g1 | 633 | 0.244 | 438 | -0.130 | 195 | 814.27 | 14.35 |
| Q2-B2-noadd0.125 | 506 | -0.074 | 370 | -0.032 | 136 | -373.42 | 6.47 |
| Q2-B2-noadd0.5 | 1021 | -0.126 | 582 | -0.317 | 439 | -7586.17 | 47.14 |
| Q2-B3-g0.5 | 54 | 0.128 | 34 | 0.276 | 20 | 95.39 | 2.27 |
| Q2-B3-g1 | 56 | 0.166 | 36 | 0.310 | 20 | 126.29 | 1.57 |
| Q2-B3-noadd0.125 | 54 | 0.028 | 34 | 0.215 | 20 | 36.54 | 0.96 |
| Q2-B3-noadd0.5 | 65 | -0.043 | 38 | 0.008 | 27 | -31.93 | 3.92 |


### Instruments still left out of the rerun (excluding 24-hour share copies, D-034)

| tf | track | group | symbol | error |
|---|---|---|---|---|
| D1 | long | fx_major_minor | AUDNZD | not run on the event simulator: conversion: ValueError: conversion series for NZD starts 1994-02-01, after the first bar of AUDNZD (1994-01-03) |


## Q3 corrected ladder stop: X1c / X2c next to X0a, X1, X2

### 10,000 USD account (pooled over origins, ladders and cells; the figures of X0a, X1, X2 are those of the published run in column `run`)

| run | exit | definitions_x_cells | passed_A | survivors | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3-0044 | X0a | 24 | 0 | 0 | 631 | 0.680 | 0.132 | -0.350 | -0.022 | 233 | 0.588 | 0.124 | -2.115 | -0.798 |
| P3-0044 | X1 | 24 | 0 | 0 | 877 | 0.494 | 0.116 | -0.907 | -0.402 | 340 | 0.409 | 0.130 | -4.193 | -2.426 |
| P3-0044 | X2 | 24 | 0 | 0 | 898 | 0.487 | 0.115 | -0.878 | -0.395 | 353 | 0.402 | 0.130 | -3.997 | -2.337 |
| P3-0056 | X1c | 24 | 0 | 0 | 876 | 0.534 | 0.124 | -1.017 | -0.408 | 340 | 0.450 | 0.125 | -4.545 | -2.443 |
| P3-0056 | X2c | 24 | 0 | 0 | 898 | 0.520 | 0.122 | -0.963 | -0.399 | 353 | 0.442 | 0.127 | -4.319 | -2.354 |

| run | exit | share_ending_at_stop | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | largest_floating_loss_usd | largest_floating_loss_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| P3-0044 | X0a | 0.000 | -5778.13 | 12.56 | 6858 | -9.27 | 0 | 397.14 | -1003.02 | -10.31 |
| P3-0044 | X1 | 0.340 | -35684.92 | 55.33 | 6858 | -17.59 | 0 | 258.82 | -46.24 | -0.53 |
| P3-0044 | X2 | 0.321 | -35743.57 | 55.82 | 6858 | -17.80 | 0 | 250.41 | -46.24 | -0.53 |
| P3-0056 | X1c | 0.340 | -36069.85 | 55.85 | 6858 | -17.69 | 0 | 281.93 | -54.09 | -0.54 |
| P3-0056 | X2c | 0.321 | -36093.61 | 56.28 | 6858 | -17.96 | 0 | 268.00 | -47.72 | -0.48 |

### 100,000 USD account (pooled over origins, ladders and cells; the figures of X0a, X1, X2 are those of the published run in column `run`)

| run | exit | definitions_x_cells | passed_A | survivors | episodes_A | win_rate_A | avg_win_r_A | avg_loss_r_A | mean_r_A | episodes_B | win_rate_B | avg_win_r_B | avg_loss_r_B | mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3-0046 | X0a | 24 | 0 | 0 | 35900 | 0.626 | 0.078 | -0.148 | -0.006 | 22055 | 0.607 | 0.081 | -0.190 | -0.026 |
| P3-0046 | X1 | 24 | 0 | 0 | 38355 | 0.604 | 0.082 | -0.241 | -0.046 | 18770 | 0.555 | 0.080 | -0.697 | -0.266 |
| P3-0046 | X2 | 24 | 0 | 0 | 40506 | 0.592 | 0.082 | -0.227 | -0.044 | 19391 | 0.547 | 0.080 | -0.661 | -0.256 |
| P3-0061 | X1c | 24 | 0 | 0 | 38315 | 0.656 | 0.093 | -0.317 | -0.048 | 18687 | 0.603 | 0.091 | -0.811 | -0.268 |
| P3-0061 | X2c | 24 | 0 | 0 | 40419 | 0.635 | 0.092 | -0.287 | -0.046 | 19269 | 0.589 | 0.090 | -0.761 | -0.259 |

| run | exit | share_ending_at_stop | net_usd_sum | max_dd_pct_worst | longest_underwater_days | worst_episode_pct | stop_outs | financing_paid_usd | largest_floating_loss_usd | largest_floating_loss_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| P3-0046 | X0a | 0.000 | -289486.23 | 49.26 | 7109 | -16.77 | 0 | 72436.19 | -21964.20 | -23.92 |
| P3-0046 | X1 | 0.086 | -1239061.02 | 95.58 | 7124 | -17.64 | 0 | 42776.60 | -2014.78 | -2.28 |
| P3-0046 | X2 | 0.065 | -1237104.62 | 95.64 | 7201 | -17.62 | 0 | 41089.75 | -2014.78 | -2.16 |
| P3-0061 | X1c | 0.085 | -1256532.83 | 95.79 | 7124 | -17.97 | 0 | 54296.45 | -2421.79 | -2.49 |
| P3-0061 | X2c | 0.065 | -1254039.93 | 95.79 | 7121 | -17.97 | 0 | 50391.40 | -2421.79 | -2.42 |


In X1 and X2 the rungs follow the moving origin while the stop is fixed at the first fill, so a stopped episode can lose more than the planned 1 R (published: `Q3` section, P3-0046 lead note). In X1c and X2c the ladder is frozen at the first fill; the unit tests show the bound (loss of a stopped episode at most planned risk plus costs and gap slippage on a series without gaps). `share_ending_at_stop` = episodes with at least one ticket closed by its stop or by the margin stop-out.

