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

