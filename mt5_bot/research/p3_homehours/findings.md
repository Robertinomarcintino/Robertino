# s3aw: the euro in European and in US business hours (card 3, addendum 14)

Runs: **P3-0189** (description, not counted) and **P3-0190** (W1, W2, W3, counted; N + 3). Written from the logged tables in `tables/`; every number carries its run ID. Nothing here is a result on unseen data.

**Verdict against the written falsifier: NOT falsified.** W1 (sell 05:00, buy back 13:00 London) is positive after costs in part A (+1.54 bp per trade, 3,627 trades) and in part B (+1.83 bp, 1,550 trades), and positive after costs in 18 of 20 calendar years (90%; part A 86%, part B 100%), above the 60% line in every reading (all years, A alone, B alone).

**Survivor rule of section 3c (thresholds as written, see Open points 2 and 3): met by W3.** W1: part A fail (mean +1.54 bp, t 2.44, n 3627), part B pass (mean +1.83 bp, t 2.52, n 1550); W2: part A pass (mean +2.31 bp, t 3.03, n 3604), part B fail (mean +0.74 bp, t 0.71, n 1525); W3: part A pass (mean +1.92 bp, t 4.04, n 7231), part B pass (mean +1.29 bp, t 2.09, n 3075).

## What was run

- Instrument and bars: EURUSD H1, discovery data through the main loader (loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061); the same for USDJPY and GBPUSD in the description only (P3-0189).
- Data hash (manifest sha256, P3-0189 and P3-0190): `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`; cost model `cm-mt5-0.1`; addendum 14 sha256 `6efdc545c91dcf164ba11ef159eadebe1b908eaaae9b0ae7dfff21f1a9712098` (asserted by the run script).
- Date range of the bars: 1999-01-04 .. 2018-12-31 (first EURUSD bar 1999-01-04 11:00:00, last 2018-12-31 23:00:00). Part A (entry before 2013-01-01): 1999-01-04 .. 2012-12-31. Part B (entry from 2013-01-01): 2013-01-01 .. 2018-12-31. The boundary is the one of the forex H1 cell long:fx_major_minor (harness rule, rule `fixed`; P3-0190).
- Bars loaded (P3-0189): EURUSD 124,024 (A 86,917, B 37,107); USDJPY 123,928; GBPUSD 123,939. Distinct EURUSD bars used as entry or exit (P3-0190): W1 10,354, W2 10,258, W3 15,499.
- Rules as frozen: every Monday-to-Friday London date; W1 sell 05:00 / buy back 13:00 London, W2 buy 13:00 / sell 21:00 London, W3 = both legs; entry and exit at the open of the H1 bar starting at that London hour; no stop, no target; London to server time with `zoneinfo` (server = New York + 7 h), so the bar hour shifts by one in the weeks when US and UK clocks differ. Bars are bid prices, bar time = bar open on the server clock.
- Cost as `cm-mt5-0.1` applies it to H1 forex: a long pays the ask (open + spread of the entry hour) at entry and sells at the bid open; a short sells at the bid open and buys back at the ask (open + spread of the exit hour); round-trip commission (EURUSD 0.00007 in price); the entry hour must pass the D-035 spread test (else the leg is skipped and counted); no financing. Basis points are of the entry price.

## Main table (P3-0190)

| definition | part | trades | legs skipped | days with a skipped leg | gross bp/trade | cost of one round trip bp | net bp/trade | weekly t gross | weekly t net | % years positive (net) | years |
|---|---|---|---|---|---|---|---|---|---|---|---|
| W1 | A | 3627 | 24 | 24 | 2.13 | 0.59 | 1.54 | 3.38 | 2.44 | 86 | 14 |
| W1 | B | 1550 | 15 | 15 | 2.42 | 0.59 | 1.83 | 3.33 | 2.52 | 100 | 6 |
| W1 | all | 5177 | 39 | 39 | 2.22 | 0.59 | 1.63 | 4.50 | 3.30 | 90 | 20 |
| W2 | A | 3604 | 47 | 47 | 2.91 | 0.60 | 2.31 | 3.80 | 3.03 | 64 | 14 |
| W2 | B | 1525 | 40 | 40 | 1.33 | 0.59 | 0.74 | 1.27 | 0.71 | 50 | 6 |
| W2 | all | 5129 | 87 | 87 | 2.44 | 0.59 | 1.84 | 3.93 | 2.97 | 60 | 20 |
| W3 | A | 7231 | 71 | 60 | 2.52 | 0.59 | 1.92 | 5.29 | 4.04 | 71 | 14 |
| W3 | B | 3075 | 55 | 43 | 1.88 | 0.59 | 1.29 | 3.05 | 2.09 | 83 | 6 |
| W3 | all | 10306 | 126 | 103 | 2.33 | 0.59 | 1.73 | 6.10 | 4.55 | 75 | 20 |

The cost of one round trip is commission only: the spread charged was at most 0.00 bp in any trade (P3-0190), because the hourly median spread of EURUSD at the hours the legs use is 0 points (a short pays the spread of its exit hour, a long that of its entry hour). The round trip costs about 0.59 bp, and the gross mean is 2.3 to 4.9 times that cost. W3 trades are the W1 trades and the W2 trades pooled (two a day). Weekly t is the project's one-sample t of weekly sums, ISO week of the entry, here on bp per trade.

Skipped legs (P3-0190, whole sample): W1 39, W2 87, W3 126. By reason:

| definition | reason | legs |
|---|---|---|
| W1 | no entry and no exit bar | 21 |
| W1 | no entry bar | 17 |
| W1 | no exit bar | 1 |
| W2 | no exit bar | 65 |
| W2 | no entry and no exit bar | 21 |
| W2 | no entry bar | 1 |
| W3 | no exit bar | 66 |
| W3 | no entry and no exit bar | 42 |
| W3 | no entry bar | 18 |

None was skipped for the D-035 entry test. The skipped W1 days are mostly 1 January (11), 25 December (10) and 26 December (6), plus the first day of the data (1999-01-04, first bar 11:00 server) and a few isolated days (see table, `hh_P3-0190_skipped_legs.csv`).

## Result by weekday (P3-0190, London weekday of the entry, bp per trade)

| definition | weekday | n A | n B | gross bp A | gross bp B | net bp A | net bp B |
|---|---|---|---|---|---|---|---|
| W1 | Mon | 725 | 311 | 4.31 | 1.26 | 3.72 | 0.67 |
| W1 | Tue | 725 | 311 | 0.04 | 1.74 | -0.55 | 1.15 |
| W1 | Wed | 725 | 311 | 1.38 | 4.93 | 0.79 | 4.34 |
| W1 | Thu | 725 | 310 | 2.10 | 1.06 | 1.50 | 0.47 |
| W1 | Fri | 727 | 307 | 2.82 | 3.10 | 2.23 | 2.52 |
| W2 | Mon | 724 | 310 | 1.80 | 3.48 | 1.21 | 2.89 |
| W2 | Tue | 727 | 309 | 4.12 | 0.03 | 3.53 | -0.56 |
| W2 | Wed | 728 | 309 | 1.33 | 4.21 | 0.73 | 3.62 |
| W2 | Thu | 724 | 309 | 4.65 | -0.16 | 4.06 | -0.74 |
| W2 | Fri | 701 | 288 | 2.63 | -1.09 | 2.04 | -1.68 |
| W3 | Mon | 1449 | 621 | 3.06 | 2.37 | 2.46 | 1.78 |
| W3 | Tue | 1452 | 620 | 2.09 | 0.89 | 1.49 | 0.30 |
| W3 | Wed | 1453 | 620 | 1.36 | 4.57 | 0.76 | 3.98 |
| W3 | Thu | 1449 | 619 | 3.37 | 0.45 | 2.78 | -0.14 |
| W3 | Fri | 1428 | 595 | 2.73 | 1.07 | 2.13 | 0.49 |

## Result by calendar year (P3-0190, bp per trade; year of the London entry date)

| year | part | W1 n | W1 gross | W1 net | W2 n | W2 gross | W2 net | W3 n | W3 gross | W3 net |
|---|---|---|---|---|---|---|---|---|---|---|
| 1999 | A | 253 | 4.62 | 3.96 | 257 | 0.42 | -0.24 | 510 | 2.50 | 1.84 |
| 2000 | A | 260 | 4.03 | 3.27 | 260 | 2.05 | 1.29 | 520 | 3.04 | 2.28 |
| 2001 | A | 260 | 5.79 | 5.01 | 260 | 4.66 | 3.87 | 520 | 5.22 | 4.44 |
| 2002 | A | 260 | 2.32 | 1.58 | 261 | 7.53 | 6.79 | 521 | 4.93 | 4.19 |
| 2003 | A | 261 | 1.70 | 1.08 | 261 | 9.46 | 8.84 | 522 | 5.58 | 4.96 |
| 2004 | A | 262 | -1.59 | -2.15 | 262 | 1.96 | 1.40 | 524 | 0.19 | -0.38 |
| 2005 | A | 260 | 1.94 | 1.37 | 260 | -0.97 | -1.53 | 520 | 0.49 | -0.08 |
| 2006 | A | 258 | 2.17 | 1.61 | 259 | 5.46 | 4.90 | 517 | 3.82 | 3.26 |
| 2007 | A | 258 | 2.01 | 1.50 | 253 | 3.55 | 3.04 | 511 | 2.77 | 2.26 |
| 2008 | A | 258 | 2.99 | 2.52 | 254 | 0.36 | -0.11 | 512 | 1.69 | 1.21 |
| 2009 | A | 259 | 1.24 | 0.74 | 253 | 3.46 | 2.96 | 512 | 2.34 | 1.84 |
| 2010 | A | 260 | 1.14 | 0.61 | 255 | -0.44 | -0.97 | 515 | 0.36 | -0.17 |
| 2011 | A | 259 | -0.09 | -0.60 | 255 | 0.29 | -0.22 | 514 | 0.10 | -0.41 |
| 2012 | A | 259 | 1.68 | 1.13 | 254 | 2.71 | 2.17 | 513 | 2.19 | 1.65 |
| 2013 | B | 258 | 1.27 | 0.75 | 253 | 2.89 | 2.36 | 511 | 2.07 | 1.55 |
| 2014 | B | 258 | 2.43 | 1.90 | 252 | -2.24 | -2.76 | 510 | 0.12 | -0.40 |
| 2015 | B | 258 | 3.96 | 3.33 | 253 | 2.98 | 2.35 | 511 | 3.47 | 2.84 |
| 2016 | B | 259 | 1.48 | 0.85 | 256 | 0.20 | -0.44 | 515 | 0.84 | 0.21 |
| 2017 | B | 258 | 2.00 | 1.38 | 255 | 5.28 | 4.66 | 513 | 3.63 | 3.01 |
| 2018 | B | 259 | 3.36 | 2.77 | 256 | -1.14 | -1.73 | 515 | 1.12 | 0.53 |

## Break hour and the summer-time weeks (P3-0190)

| definition | part | trades | exit_at_server_hour_0 | trades_in_mismatch_weeks | mean_gross_mismatch_bp | mean_net_mismatch_bp | mean_gross_other_bp | mean_net_other_bp | entry_hours_server | exit_hours_server |
|---|---|---|---|---|---|---|---|---|---|---|
| W1 | A | 3627 | 0 | 140 | 3.43 | 2.88 | 2.08 | 1.48 | 6,7,8 | 14,15,16 |
| W1 | B | 1550 | 0 | 105 | 0.31 | -0.27 | 2.57 | 1.98 | 7,8 | 15,16 |
| W2 | A | 3604 | 80 | 120 | 5.48 | 4.92 | 2.82 | 2.22 | 14,15,16 | 0,22,23 |
| W2 | B | 1525 | 83 | 83 | -0.01 | -0.60 | 1.40 | 0.82 | 15,16 | 0,23 |
| W3 | A | 7231 | 80 | 260 | 4.37 | 3.82 | 2.45 | 1.85 | 6,7,8,14,15,16 | 0,14,15,16,22,23 |
| W3 | B | 3075 | 83 | 188 | 0.17 | -0.42 | 1.99 | 1.40 | 7,8,15,16 | 0,15,16,23 |

US and UK summer time differ in two kinds of weeks. From 2007 (US summer time from the second Sunday of March to the first Sunday of November, UK from the last Sunday of March to the last Sunday of October) London is 4 hours ahead of New York in mid-March and late October to early November: the legs then fall one hour later on the server clock (entry 08:00 / 16:00, and the 21:00 London bar is server 00:00 of the NEXT calendar day, the first bar after the daily break; its spread on the two example dates is 34 and 39 points, P3-0189). Before 2007 (US summer time from April), the last days of March to early April put London 6 hours ahead and the legs one hour earlier (entry 06:00 / 14:00, exit 22:00). Of the W2 trades 163 exit at server 00:00 (W3 shares them). A long sells at the bid so it does not pay that spread, but the bid open of that bar is the one the project knows to be distorted (issue I-029, first hour after the break); on the Friday of such weeks the bar does not exist (Saturday 00:00) and the leg is skipped. W1 (exit hours in the table) and the W2 entry never touch the break hour; the W2 exit touches it only in these weeks. Mean results inside and outside the mismatch weeks are in the table; I did not re-run anything without them.

## Description (not counted, P3-0189)

Mean return of the H1 bar (close minus open, bp of the open, bid) by London hour of the bar open, EURUSD, London Monday to Friday, before costs; weekly t of the weekly sums:

| london_hour | n_A | mean_bp_A | t_weekly_A | n_B | mean_bp_B | t_weekly_B | n_all | mean_bp_all | t_weekly_all |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 3623 | -0.83 | -4.94 | 1549 | 0.31 | 1.87 | 5172 | -0.49 | -3.79 |
| 1 | 3628 | -0.41 | -2.17 | 1549 | -0.09 | -0.59 | 5177 | -0.31 | -2.24 |
| 2 | 3629 | 0.74 | 5.06 | 1549 | 0.15 | 0.78 | 5178 | 0.56 | 4.79 |
| 3 | 3627 | 0.80 | 5.69 | 1548 | 0.47 | 2.86 | 5175 | 0.70 | 6.37 |
| 4 | 3626 | 0.41 | 3.28 | 1548 | 0.17 | 0.88 | 5174 | 0.33 | 3.22 |
| 5 | 3628 | 0.11 | 0.84 | 1550 | 0.08 | 0.60 | 5178 | 0.10 | 1.00 |
| 6 | 3633 | 0.49 | 2.73 | 1550 | 0.24 | 1.44 | 5183 | 0.41 | 3.07 |
| 7 | 3637 | 0.03 | 0.12 | 1551 | -0.60 | -2.50 | 5188 | -0.16 | -0.86 |
| 8 | 3638 | -0.42 | -1.45 | 1553 | 0.01 | 0.03 | 5191 | -0.29 | -1.31 |
| 9 | 3636 | 0.51 | 2.16 | 1553 | -0.34 | -0.98 | 5189 | 0.26 | 1.31 |
| 10 | 3638 | -0.26 | -1.11 | 1553 | -0.48 | -1.58 | 5191 | -0.32 | -1.74 |
| 11 | 3639 | -2.34 | -10.44 | 1553 | -0.40 | -1.65 | 5192 | -1.76 | -10.03 |
| 12 | 3637 | -0.21 | -0.88 | 1553 | -0.89 | -3.18 | 5190 | -0.41 | -2.23 |
| 13 | 3641 | -0.03 | -0.09 | 1553 | -0.43 | -1.11 | 5194 | -0.15 | -0.55 |
| 14 | 3639 | 0.79 | 2.81 | 1552 | -0.14 | -0.30 | 5191 | 0.52 | 2.14 |
| 15 | 3635 | -0.69 | -1.94 | 1552 | 0.30 | 0.71 | 5187 | -0.40 | -1.41 |
| 16 | 3638 | 0.57 | 2.00 | 1552 | 0.04 | 0.11 | 5190 | 0.41 | 1.75 |
| 17 | 3639 | 0.61 | 2.44 | 1552 | 0.39 | 1.36 | 5191 | 0.54 | 2.79 |
| 18 | 3636 | 0.77 | 3.70 | 1549 | 0.45 | 1.53 | 5185 | 0.67 | 3.96 |
| 19 | 3632 | 0.52 | 2.50 | 1548 | 0.41 | 1.35 | 5180 | 0.49 | 2.84 |
| 20 | 3626 | 0.39 | 2.53 | 1541 | 0.15 | 0.60 | 5167 | 0.32 | 2.43 |
| 21 | 3605 | 0.23 | 1.61 | 1525 | -0.15 | -0.78 | 5130 | 0.11 | 1.00 |
| 22 | 3364 | -0.65 | -5.03 | 1375 | -0.24 | -1.66 | 4739 | -0.53 | -5.26 |
| 23 | 2911 | -0.38 | -2.54 | 1239 | 0.49 | 2.83 | 4150 | -0.12 | -1.05 |

The two windows are sums of these hours: hours 5 to 12 (W1 window) and hours 13 to 20 (W2 window). Largest single hour: London 11 in part A (-2.34 bp, t -10.4), which is not explained here.

By calendar year (mean bp per bar; columns = London hour):

| year | h00 | h01 | h02 | h03 | h04 | h05 | h06 | h07 | h08 | h09 | h10 | h11 | h12 | h13 | h14 | h15 | h16 | h17 | h18 | h19 | h20 | h21 | h22 | h23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1999 | -1.8 | 0.5 | 0.2 | 0.4 | 0.6 | 0.0 | 0.8 | -0.3 | -0.6 | 0.0 | -1.0 | -1.9 | -1.1 | -2.5 | 1.2 | -1.4 | 0.5 | 0.2 | 0.3 | 1.2 | 1.0 | -0.3 | -0.1 | -0.3 |
| 2000 | 0.1 | -0.9 | 0.2 | 0.3 | 1.3 | 1.4 | -0.3 | 2.2 | 0.5 | -0.7 | 0.5 | -6.4 | -1.4 | 1.2 | -0.0 | -1.7 | -3.5 | 1.8 | 3.8 | 0.8 | 0.0 | -1.4 | -0.4 | 0.5 |
| 2001 | -1.0 | -0.7 | 1.2 | 1.3 | 0.5 | -0.5 | 1.6 | -0.6 | -2.3 | 0.3 | -0.2 | -3.6 | -0.6 | -1.4 | 0.6 | -2.3 | 0.9 | 2.4 | 1.6 | 1.8 | 1.1 | 0.2 | -0.5 | -1.7 |
| 2002 | -0.3 | -0.4 | 0.7 | 2.0 | 0.8 | 0.2 | -0.8 | -0.7 | 0.6 | -0.2 | 1.1 | -3.3 | 0.6 | -0.2 | 2.1 | 2.4 | 0.8 | -0.8 | 0.7 | 1.1 | 1.4 | 1.1 | -1.2 | -0.5 |
| 2003 | -1.8 | -1.0 | 1.2 | 1.3 | 0.2 | -0.4 | 1.5 | -1.4 | 1.0 | -0.1 | -0.0 | -2.8 | 0.3 | 0.5 | 4.9 | 2.1 | 0.8 | 0.6 | 0.5 | 0.3 | -0.1 | -0.2 | 0.6 | -0.6 |
| 2004 | -1.6 | -1.2 | -0.3 | 1.3 | 0.9 | 0.4 | 1.5 | -0.2 | 0.1 | 0.1 | 1.2 | -2.7 | 1.3 | 2.9 | 1.4 | -3.2 | 1.8 | -0.2 | -0.3 | -0.6 | 0.6 | 1.3 | -0.3 | -0.1 |
| 2005 | -0.2 | 0.1 | 0.8 | -0.2 | 0.9 | 0.4 | -0.5 | 1.4 | 0.1 | 0.6 | -1.4 | -1.9 | -0.0 | -2.1 | -1.3 | 0.0 | 0.8 | -0.4 | 1.4 | 0.7 | 0.5 | -0.2 | -0.5 | -0.9 |
| 2006 | -0.2 | -0.5 | 0.8 | 0.9 | 0.4 | 0.4 | 0.3 | -0.3 | 0.1 | 0.5 | -1.2 | -1.9 | -0.4 | 0.8 | 1.0 | -0.7 | 0.5 | 1.5 | 0.6 | 2.9 | -1.0 | -0.5 | -0.3 | -0.1 |
| 2007 | -0.2 | -0.7 | 1.0 | 0.7 | -0.1 | 0.0 | 0.3 | 0.9 | -4.2 | 0.8 | -0.6 | -0.8 | 1.3 | 2.1 | 0.9 | -0.7 | 0.3 | 1.0 | -0.3 | 0.3 | -0.9 | 0.8 | -0.0 | -0.2 |
| 2008 | -1.0 | 1.0 | 1.0 | 0.5 | 0.5 | -1.1 | 0.2 | -1.0 | -0.0 | 2.0 | -0.9 | -1.7 | 0.1 | -1.5 | 0.9 | -1.1 | 0.2 | -0.6 | 0.4 | 1.8 | 0.3 | -0.3 | -1.8 | -1.2 |
| 2009 | -2.3 | 0.0 | 1.4 | 0.5 | 0.4 | -0.8 | 1.1 | -0.4 | -0.8 | 0.6 | 0.5 | -0.1 | -1.3 | 0.2 | -1.2 | -0.3 | 0.3 | 2.9 | 0.5 | -0.1 | 0.4 | 1.2 | -1.8 | 0.4 |
| 2010 | -1.0 | -1.1 | 0.5 | 1.4 | -0.1 | 0.7 | 0.3 | 1.4 | -0.8 | 0.8 | -0.4 | -2.8 | -0.3 | 1.1 | -1.7 | -0.4 | 1.5 | -0.5 | 0.5 | -0.6 | 0.0 | 0.0 | -1.2 | -0.7 |
| 2011 | 0.6 | -0.3 | 0.6 | -0.1 | -0.1 | 0.2 | 0.5 | -0.2 | 1.2 | 1.8 | -0.7 | -2.0 | -0.6 | -0.3 | 0.3 | -1.6 | 1.9 | -0.4 | 1.2 | -2.1 | 1.2 | 0.9 | -1.4 | -0.1 |
| 2012 | -0.8 | -0.6 | 1.0 | 1.0 | -0.4 | 0.7 | 0.4 | -0.5 | -0.7 | 0.5 | -0.6 | -0.9 | -0.6 | -1.0 | 2.0 | -0.9 | 1.1 | 1.0 | -0.0 | -0.3 | 0.8 | 0.5 | -0.6 | 0.3 |
| 2013 | -0.3 | -0.3 | 0.1 | 0.6 | -0.2 | 0.3 | 0.2 | -1.0 | 1.0 | -0.0 | -0.9 | -0.2 | -0.6 | -0.1 | 0.4 | -0.2 | 0.9 | 1.1 | 0.4 | 0.0 | 0.4 | -0.2 | 0.0 | 0.7 |
| 2014 | 0.1 | 0.3 | 0.2 | -0.1 | -0.3 | 0.1 | -0.1 | -0.2 | -0.0 | -0.8 | -0.7 | -1.3 | 0.5 | -0.2 | -1.1 | 0.2 | -0.1 | -0.6 | -0.5 | 0.0 | -0.0 | 0.5 | -0.5 | -0.1 |
| 2015 | 0.5 | -0.6 | 0.2 | -0.1 | 1.2 | 0.1 | 0.5 | 0.3 | 0.4 | -1.8 | -1.0 | -0.7 | -1.7 | -0.2 | -0.9 | 0.7 | -0.0 | 0.4 | 0.0 | 1.5 | 1.2 | -0.7 | -0.2 | -0.8 |
| 2016 | 0.5 | -0.1 | -0.2 | 0.8 | -0.1 | 0.7 | -0.1 | -0.8 | -0.7 | 0.7 | 0.3 | 0.2 | -1.8 | -2.2 | 0.3 | 0.5 | -2.3 | 1.6 | 2.3 | 0.3 | -0.5 | -0.1 | -0.7 | 1.1 |
| 2017 | 0.1 | -0.4 | 0.5 | 0.9 | 0.2 | -0.2 | 0.5 | -0.4 | -1.2 | 1.2 | -1.0 | -0.3 | -0.6 | -0.5 | 1.2 | 1.8 | 1.7 | -0.9 | 0.5 | 0.5 | 0.6 | 0.2 | -0.9 | 1.1 |
| 2018 | 0.9 | 0.7 | 0.1 | 0.7 | 0.1 | -0.6 | 0.4 | -1.5 | 0.5 | -1.2 | 0.4 | -0.2 | -1.1 | 0.6 | -0.7 | -1.2 | 0.0 | 0.7 | -0.1 | 0.2 | -0.8 | -0.7 | 1.1 | 1.0 |

The two windows before costs, price change of the pair (up = positive; the W1 sell leg earns minus this number), open to open, on the days with both bars (P3-0189):

| instrument | window | part | n | mean price change bp | weekly t | % years up | n_years |
|---|---|---|---|---|---|---|---|
| EURUSD | 05:00-13:00 London | A | 3627 | -2.13 | -3.38 | 14 | 14 |
| EURUSD | 05:00-13:00 London | B | 1550 | -2.42 | -3.33 | 0 | 6 |
| EURUSD | 05:00-13:00 London | all | 5177 | -2.22 | -4.50 | 10 | 20 |
| EURUSD | 13:00-21:00 London | A | 3604 | 2.91 | 3.80 | 86 | 14 |
| EURUSD | 13:00-21:00 London | B | 1525 | 1.33 | 1.27 | 67 | 6 |
| EURUSD | 13:00-21:00 London | all | 5129 | 2.44 | 3.93 | 80 | 20 |
| USDJPY | 05:00-13:00 London | A | 3621 | -0.12 | -0.19 | 50 | 14 |
| USDJPY | 05:00-13:00 London | B | 1550 | 1.67 | 1.97 | 100 | 6 |
| USDJPY | 05:00-13:00 London | all | 5171 | 0.42 | 0.83 | 65 | 20 |
| USDJPY | 13:00-21:00 London | A | 3599 | -0.32 | -0.44 | 36 | 14 |
| USDJPY | 13:00-21:00 London | B | 1525 | 0.39 | 0.42 | 67 | 6 |
| USDJPY | 13:00-21:00 London | all | 5124 | -0.11 | -0.18 | 45 | 20 |
| GBPUSD | 05:00-13:00 London | A | 3620 | -2.11 | -3.12 | 14 | 14 |
| GBPUSD | 05:00-13:00 London | B | 1550 | -1.95 | -2.41 | 0 | 6 |
| GBPUSD | 05:00-13:00 London | all | 5170 | -2.06 | -3.88 | 10 | 20 |
| GBPUSD | 13:00-21:00 London | A | 3596 | 2.89 | 4.14 | 79 | 14 |
| GBPUSD | 13:00-21:00 London | B | 1525 | 0.59 | 0.65 | 50 | 6 |
| GBPUSD | 13:00-21:00 London | all | 5121 | 2.21 | 3.94 | 70 | 20 |

By calendar year (mean price change, bp):

| instrument | window | 1999 | 2000 | 2001 | 2002 | 2003 | 2004 | 2005 | 2006 | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 05:00-13:00 London | -4.6 | -4.0 | -5.8 | -2.3 | -1.7 | 1.6 | -1.9 | -2.2 | -2.0 | -3.0 | -1.2 | -1.1 | 0.1 | -1.7 | -1.3 | -2.4 | -4.0 | -1.5 | -2.0 | -3.4 |
| EURUSD | 13:00-21:00 London | 0.4 | 2.1 | 4.7 | 7.5 | 9.5 | 2.0 | -1.0 | 5.5 | 3.6 | 0.4 | 3.5 | -0.4 | 0.3 | 2.7 | 2.9 | -2.2 | 3.0 | 0.2 | 5.3 | -1.1 |
| GBPUSD | 05:00-13:00 London | -1.1 | -5.0 | -4.1 | -3.4 | -2.4 | -0.1 | -2.1 | -1.1 | -2.8 | -7.7 | -0.2 | -1.7 | 2.0 | 0.5 | -1.3 | -2.8 | -2.0 | -1.1 | -2.0 | -2.6 |
| GBPUSD | 13:00-21:00 London | -0.0 | 3.2 | 4.1 | 7.0 | 5.7 | 3.1 | 0.2 | 4.9 | 3.1 | -2.1 | 9.0 | 1.7 | -0.9 | 1.4 | 2.2 | -0.0 | 0.2 | -2.4 | 5.4 | -1.8 |
| USDJPY | 05:00-13:00 London | -3.9 | 0.5 | 0.8 | -2.4 | -0.8 | -0.8 | 1.0 | 2.2 | 1.7 | -2.6 | 6.4 | -0.8 | -3.5 | 0.7 | 4.2 | 0.1 | 0.9 | 1.8 | 2.7 | 0.2 |
| USDJPY | 13:00-21:00 London | -3.8 | 4.0 | -1.1 | -0.9 | -2.7 | -1.0 | 0.3 | -0.3 | -0.1 | 3.5 | 1.2 | -4.1 | -2.1 | 3.0 | 1.9 | 3.2 | -1.5 | 2.2 | -3.9 | 0.4 |

## Checks and oddities

- Time labels (P3-0189): server time for known London dates (winter 2015-01-14, summer 2015-07-15, mismatch 2015-03-16 and 2015-10-28), with the bar found in the data:

| case | london_date | london_hour | server_time | bar_exists | open | spread_points | passes_D035 |
|---|---|---|---|---|---|---|---|
| winter | 2015-01-14 | 5 | 2015-01-14 07:00:00 | True | 1.17732 | 1 | True |
| winter | 2015-01-14 | 13 | 2015-01-14 15:00:00 | True | 1.17534 | 0 | True |
| winter | 2015-01-14 | 21 | 2015-01-14 23:00:00 | True | 1.17759 | 1 | True |
| summer | 2015-07-15 | 5 | 2015-07-15 07:00:00 | True | 1.09963 | 1 | True |
| summer | 2015-07-15 | 13 | 2015-07-15 15:00:00 | True | 1.10191 | 0 | True |
| summer | 2015-07-15 | 21 | 2015-07-15 23:00:00 | True | 1.09463 | 1 | True |
| mismatch March | 2015-03-16 | 5 | 2015-03-16 08:00:00 | True | 1.05080 | 1 | True |
| mismatch March | 2015-03-16 | 13 | 2015-03-16 16:00:00 | True | 1.05455 | 0 | True |
| mismatch March | 2015-03-16 | 21 | 2015-03-17 00:00:00 | True | 1.05679 | 34 | False |
| mismatch late Oct | 2015-10-28 | 5 | 2015-10-28 08:00:00 | True | 1.10341 | 1 | True |
| mismatch late Oct | 2015-10-28 | 13 | 2015-10-28 16:00:00 | True | 1.10877 | 0 | True |
| mismatch late Oct | 2015-10-28 | 21 | 2015-10-29 00:00:00 | True | 1.09214 | 39 | False |

- Test `research/tests/test_p3_homehours.py` checks the same conversions plus 2016-03-14 and 2016-10-31 (mismatch), 2005-03-30 (the pre-2007 kind of mismatch, one hour earlier) and 2015-11-02 (back to normal) against hand-computed values.
- Data check of the labelling (P3-0189, part B, tick volume): the volume ratio London 08:00 bar over 07:00 bar is 1.12 in the mismatch weeks and 1.49 in the other weeks (next hour ratio 0.88 and 1.10). This is only a weak consistency check of the hour mapping; the tick-volume jump at the European open is blurred.

- Bars per year (P3-0189): 6139 to 6284 for every year 1999 to 2018, no missing year. Weekly structure (table `hh_P3-0189_eurusd_bars_weekday_by_server_hour.csv`): Monday 00:00 has 79 bars against about 1039 for the other hours, Saturday 00:00 has 629 bars, the Friday 23:00 bar 1017 against about 1035; none of these is a window hour.

- Daily-break effect near the windows: W1 enters at server 06:00 to 08:00 and exits at server 14:00 to 16:00, W2 enters at server 14:00 to 16:00 and exits at server 22:00 to 23:00 (or 00:00 in mismatch weeks). The break hour is server 00:00 (large spread, see the table of known dates). Neither entry touches it; only the W2 exit does, in the mismatch weeks.
- Cost model oddity: the charged spread is the hourly median, 0 points for EURUSD at the hours of both legs, so the cost of one round trip is only the commission (0.59 bp); the spread at the 07:00 server hour is 1 point (about 0.1 bp) but a short does not pay it at entry.

## Open points

1. **W3 and a skipped leg (mine, not the addendum's).** The addendum says a day without both bars is skipped; for W3 it does not say whether a missing leg removes the other leg of the same day. I took each leg as its own trade, so a W3 day can have one leg. Whole sample (P3-0190): 5113 W3 days with both legs, 80 days with one leg only (their trades are in W3), 126 legs skipped in all. No second version was run.

2. **Survivor rule on one instrument and in bp (mine, not the addendum's).** Section 3c is written in R with a share of instruments positive; there is no stop here, so R does not exist, and there is one instrument, so the share is 100% when the mean is positive and 0% otherwise. I applied the thresholds (mean > 0, weekly t >= 3 and n >= 200 in part A; t >= 2 and n >= 60 in part B) to bp per trade after costs. The random benchmark of 3c is not part of addendum 14 and was not run.
3. **Years positive.** The addendum does not say whether the 60% is over all years or per part; the verdict is the same in all three readings (all years, A alone, B alone).
4. **Part boundary.** The addendum says parts as the programme defines them for forex H1; I used the boundary of the cell long:fx_major_minor (2013-01-01), asserted equal to the fixed value of the earlier forex H1 sections.
5. **Description return definition.** 'Mean H1 return' was taken as close minus open of the bar in bp of its open; the windows use open to open, so the hour sums differ from the window means only by the bar-to-bar gaps.
6. Not done, because not asked: no random benchmark, no figure, no run without the mismatch weeks, no test on confirmation, validation or sealed data (none loaded; the latest bar is 2018-12-31 23:00:00).

Files: `run_homehours.py` (both runs), `homehours.py` (time conversion and trades), `make_findings.py` (this file), `tables/hh_P3-0189_*`, `tables/hh_P3-0190_*`, `runs/P3-0189/run.json`, `runs/P3-0190/run.json`, `reports/registry_stage3aw.csv.gz` (3 definitions), one summary row `HOMEHRS-S3AW:P3-0190` (n_trades = 3 definitions, the convention of the other sections) in `reports/registry.csv`.


---

# s3ay (measured clock), run P3-0192

Addendum 16 (sha256 asserted in the run script), counted definitions W1c, W2c, W3c (N + 3); same cell, parts A / B (boundary 2013-01-01), cost code and statistics as s3aw (P3-0190); only the mapping London hour to server bar differs: server hour = London hour + K by week of the Monday (K = 2 up to Monday 2014-11-17, 3 from 2014-11-24 to 2017-06-12, 2 from 2017-06-19 to 2017-10-23, 3 from 2017-11-06 to 2018-02-19, New York + 7 h by the zone database from 2018-02-26; weeks of 2017-03-13, 2017-03-20 and 2017-10-30 skipped). Data hash `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`, date range 1999-01-04 .. 2018-12-31 (part A 1999-01-04 .. 2012-12-31, part B 2013-01-01 .. 2018-12-31). Every number below is read from `tables/hh_P3-0192_*` (run P3-0192).

**Falsifier (W1c not positive after costs in both parts, or positive in fewer than 60% of the calendar years): NOT met, W1c is not falsified.** W1c is positive after costs in part A (+1.48 bp, 3627 trades) and part B (+2.61 bp, 1535 trades) and in 18 of 20 calendar years (90%; part A 86%, part B 100%) (P3-0192).

**Survivor rule of section 3c as applied in s3aw (bp per trade after costs, thresholds mean > 0 and t >= 3, n >= 200 in A; t >= 2, n >= 60 in B): met by W3c.** W1c: part A fail (mean +1.48 bp, t 2.38, n 3627), part B pass (mean +2.61 bp, t 3.49, n 1535); W2c: part A fail (mean +2.14 bp, t 2.79, n 3618), part B fail (mean +1.28 bp, t 1.21, n 1497); W3c: part A pass (mean +1.81 bp, t 3.82, n 7245), part B pass (mean +1.95 bp, t 3.11, n 3032).

## Main table (P3-0192)

| definition | part | trades | legs skipped | days with a skipped leg | gross bp/trade | cost of one round trip bp | net bp/trade | weekly t gross | weekly t net | % years positive (net) | years |
|---|---|---|---|---|---|---|---|---|---|---|---|
| W1c | A | 3627 | 24 | 24 | 2.08 | 0.59 | 1.48 | 3.33 | 2.38 | 86 | 14 |
| W1c | B | 1535 | 30 | 30 | 3.20 | 0.59 | 2.61 | 4.28 | 3.49 | 100 | 6 |
| W1c | all | 5162 | 54 | 54 | 2.41 | 0.59 | 1.82 | 4.90 | 3.70 | 90 | 20 |
| W2c | A | 3618 | 33 | 33 | 2.73 | 0.59 | 2.14 | 3.56 | 2.79 | 64 | 14 |
| W2c | B | 1497 | 68 | 68 | 1.86 | 0.59 | 1.28 | 1.76 | 1.21 | 67 | 6 |
| W2c | all | 5115 | 101 | 101 | 2.48 | 0.59 | 1.88 | 3.97 | 3.02 | 65 | 20 |
| W3c | A | 7245 | 57 | 46 | 2.40 | 0.59 | 1.81 | 5.07 | 3.82 | 79 | 14 |
| W3c | B | 3032 | 98 | 71 | 2.54 | 0.59 | 1.95 | 4.05 | 3.11 | 100 | 6 |
| W3c | all | 10277 | 155 | 117 | 2.44 | 0.59 | 1.85 | 6.40 | 4.85 | 85 | 20 |

The charged spread was at most 0.00 bp in any trade; the cost of one round trip is the commission (about 0.59 bp). Weekly t as in s3aw (bp per trade, ISO week of the entry).

## Skipped legs, whole sample (P3-0192)

| definition | reason | legs |
|---|---|---|
| W1c | no entry and no exit bar | 21 |
| W1c | no entry bar | 17 |
| W1c | clock of the week not decidable (addendum 16) | 15 |
| W1c | no exit bar | 1 |
| W2c | no exit bar | 64 |
| W2c | no entry and no exit bar | 20 |
| W2c | clock of the week not decidable (addendum 16) | 15 |
| W2c | no entry bar | 2 |
| W3c | no exit bar | 65 |
| W3c | no entry and no exit bar | 41 |
| W3c | clock of the week not decidable (addendum 16) | 30 |
| W3c | no entry bar | 19 |

The three undecidable weeks account for 15 weekdays each leg (W1c 15, W2c 15, W3c 30 legs); the rest are days without a bar at the hour, as in s3aw. Weekdays by clock (P3-0192; the blank row is the skipped weeks):

| K (None = skipped week, NY = New York + 7 h) | weekdays |
|---|---|
| 2 | 4240 |
| 3 | 740 |
| NY | 221 |
|  | 15 |

## Weeks whose clock differs from the s3aw mapping against weeks where it is the same (description, not counted; P3-0192)

A trade is 'changed' when its entry or exit bar is not the bar the New-York-plus-7 mapping of s3aw used for the same London hour and day.

| definition | part | weeks | trades | mean_gross_bp | mean_net_bp | t_weekly_net |
|---|---|---|---|---|---|---|
| W1c | A | clock changed against s3aw | 140 | 2.03 | 1.47 | 0.39 |
| W1c | A | clock the same as s3aw | 3487 | 2.08 | 1.48 | 2.35 |
| W1c | B | clock changed against s3aw | 735 | 4.24 | 3.62 | 2.86 |
| W1c | B | clock the same as s3aw | 800 | 2.25 | 1.69 | 2.02 |
| W1c | all | clock changed against s3aw | 875 | 3.89 | 3.28 | 2.69 |
| W1c | all | clock the same as s3aw | 4287 | 2.11 | 1.52 | 2.83 |
| W2c | A | clock changed against s3aw | 134 | 0.41 | -0.15 | -0.03 |
| W2c | A | clock the same as s3aw | 3484 | 2.82 | 2.22 | 2.87 |
| W2c | B | clock changed against s3aw | 708 | 2.60 | 1.98 | 1.08 |
| W2c | B | clock the same as s3aw | 789 | 1.20 | 0.65 | 0.56 |
| W2c | all | clock changed against s3aw | 842 | 2.25 | 1.64 | 0.96 |
| W2c | all | clock the same as s3aw | 4273 | 2.52 | 1.93 | 2.89 |
| W3c | A | clock changed against s3aw | 274 | 1.23 | 0.68 | 0.29 |
| W3c | A | clock the same as s3aw | 6971 | 2.45 | 1.85 | 3.83 |
| W3c | B | clock changed against s3aw | 1443 | 3.44 | 2.82 | 2.72 |
| W3c | B | clock the same as s3aw | 1589 | 1.73 | 1.17 | 1.59 |
| W3c | all | clock changed against s3aw | 1717 | 3.09 | 2.47 | 2.61 |
| W3c | all | clock the same as s3aw | 8560 | 2.32 | 1.73 | 4.14 |

## Side by side: s3aw (read from the logged table of P3-0190, not recomputed) and s3ay (P3-0192)

| definition | part | trades_s3aw | gross_bp_s3aw | net_bp_s3aw | t_net_s3aw | years_pos_s3aw | trades_s3ay | gross_bp_s3ay | net_bp_s3ay | t_net_s3ay | years_pos_s3ay |
|---|---|---|---|---|---|---|---|---|---|---|---|
| W1c | A | 3627 | 2.13 | 1.54 | 2.44 | 86 | 3627 | 2.08 | 1.48 | 2.38 | 86 |
| W1c | B | 1550 | 2.42 | 1.83 | 2.52 | 100 | 1535 | 3.20 | 2.61 | 3.49 | 100 |
| W1c | all | 5177 | 2.22 | 1.63 | 3.30 | 90 | 5162 | 2.41 | 1.82 | 3.70 | 90 |
| W2c | A | 3604 | 2.91 | 2.31 | 3.03 | 64 | 3618 | 2.73 | 2.14 | 2.79 | 64 |
| W2c | B | 1525 | 1.33 | 0.74 | 0.71 | 50 | 1497 | 1.86 | 1.28 | 1.21 | 67 |
| W2c | all | 5129 | 2.44 | 1.84 | 2.97 | 60 | 5115 | 2.48 | 1.88 | 3.02 | 65 |
| W3c | A | 7231 | 2.52 | 1.92 | 4.04 | 71 | 7245 | 2.40 | 1.81 | 3.82 | 79 |
| W3c | B | 3075 | 1.88 | 1.29 | 2.09 | 83 | 3032 | 2.54 | 1.95 | 3.11 | 100 |
| W3c | all | 10306 | 2.33 | 1.73 | 4.55 | 75 | 10277 | 2.44 | 1.85 | 4.85 | 85 |

## Result by weekday (P3-0192, bp per trade)

| definition | weekday | n A | n B | gross bp A | gross bp B | net bp A | net bp B |
|---|---|---|---|---|---|---|---|
| W1c | Mon | 725 | 308 | 4.38 | 1.79 | 3.79 | 1.20 |
| W1c | Tue | 725 | 308 | -0.09 | 2.79 | -0.68 | 2.20 |
| W1c | Wed | 725 | 308 | 1.46 | 5.29 | 0.87 | 4.71 |
| W1c | Thu | 725 | 307 | 1.84 | 2.30 | 1.24 | 1.71 |
| W1c | Fri | 727 | 304 | 2.80 | 3.84 | 2.21 | 3.25 |
| W2c | Mon | 724 | 308 | 1.77 | 3.85 | 1.18 | 3.26 |
| W2c | Tue | 727 | 306 | 3.90 | 1.37 | 3.31 | 0.78 |
| W2c | Wed | 728 | 304 | 1.20 | 3.75 | 0.60 | 3.16 |
| W2c | Thu | 725 | 304 | 4.32 | 0.52 | 3.73 | -0.07 |
| W2c | Fri | 714 | 275 | 2.45 | -0.41 | 1.86 | -1.00 |
| W3c | Mon | 1449 | 616 | 3.08 | 2.82 | 2.49 | 2.23 |
| W3c | Tue | 1452 | 614 | 1.91 | 2.08 | 1.31 | 1.49 |
| W3c | Wed | 1453 | 612 | 1.33 | 4.53 | 0.73 | 3.94 |
| W3c | Thu | 1450 | 611 | 3.08 | 1.41 | 2.49 | 0.83 |
| W3c | Fri | 1441 | 579 | 2.63 | 1.82 | 2.03 | 1.24 |

## Result by calendar year (P3-0192, bp per trade)

| year | part | W1c n | W1c gross | W1c net | W2c n | W2c gross | W2c net | W3c n | W3c gross | W3c net |
|---|---|---|---|---|---|---|---|---|---|---|
| 1999 | A | 253 | 4.82 | 4.17 | 256 | 0.48 | -0.18 | 509 | 2.64 | 1.98 |
| 2000 | A | 260 | 4.17 | 3.41 | 260 | 2.15 | 1.39 | 520 | 3.16 | 2.40 |
| 2001 | A | 260 | 5.65 | 4.87 | 260 | 4.51 | 3.73 | 520 | 5.08 | 4.30 |
| 2002 | A | 260 | 2.17 | 1.43 | 261 | 7.45 | 6.70 | 521 | 4.81 | 4.07 |
| 2003 | A | 261 | 1.55 | 0.93 | 261 | 9.31 | 8.69 | 522 | 5.43 | 4.81 |
| 2004 | A | 262 | -1.55 | -2.11 | 262 | 1.91 | 1.35 | 524 | 0.18 | -0.38 |
| 2005 | A | 260 | 1.96 | 1.39 | 260 | -1.05 | -1.61 | 520 | 0.45 | -0.11 |
| 2006 | A | 258 | 2.02 | 1.46 | 259 | 5.09 | 4.53 | 517 | 3.56 | 3.00 |
| 2007 | A | 258 | 1.96 | 1.45 | 255 | 3.44 | 2.93 | 513 | 2.70 | 2.18 |
| 2008 | A | 258 | 2.58 | 2.11 | 257 | 0.35 | -0.13 | 515 | 1.47 | 0.99 |
| 2009 | A | 259 | 0.56 | 0.06 | 256 | 2.62 | 2.12 | 515 | 1.58 | 1.08 |
| 2010 | A | 260 | 1.66 | 1.13 | 256 | -0.56 | -1.09 | 516 | 0.56 | 0.03 |
| 2011 | A | 259 | -0.45 | -0.95 | 257 | -0.39 | -0.89 | 516 | -0.42 | -0.92 |
| 2012 | A | 259 | 2.08 | 1.54 | 258 | 2.73 | 2.19 | 517 | 2.41 | 1.86 |
| 2013 | B | 258 | 1.29 | 0.77 | 255 | 2.80 | 2.27 | 513 | 2.04 | 1.51 |
| 2014 | B | 258 | 2.91 | 2.38 | 253 | -1.81 | -2.34 | 511 | 0.57 | 0.04 |
| 2015 | B | 258 | 4.39 | 3.76 | 251 | 2.81 | 2.18 | 509 | 3.61 | 2.98 |
| 2016 | B | 259 | 4.44 | 3.80 | 255 | 2.43 | 1.80 | 514 | 3.44 | 2.81 |
| 2017 | B | 243 | 2.96 | 2.34 | 235 | 6.25 | 5.63 | 478 | 4.58 | 3.96 |
| 2018 | B | 259 | 3.20 | 2.61 | 248 | -1.04 | -1.64 | 507 | 1.13 | 0.53 |

## Mean H1 return by London hour on the measured clock, per part (description, not counted; P3-0192; s3aw columns from P3-0189)

| london_hour | n_A | mean_bp_A | t_weekly_A | n_B | mean_bp_B | t_weekly_B | mean_bp_A_s3aw | mean_bp_B_s3aw |
|---|---|---|---|---|---|---|---|---|
| 0 | 3623 | -0.96 | -5.57 | 1534 | -0.05 | -0.31 | -0.83 | 0.31 |
| 1 | 3628 | -0.42 | -2.28 | 1534 | 0.03 | 0.18 | -0.41 | -0.09 |
| 2 | 3629 | 0.74 | 5.02 | 1534 | 0.42 | 2.31 | 0.74 | 0.15 |
| 3 | 3627 | 0.92 | 6.58 | 1533 | 0.45 | 2.19 | 0.80 | 0.47 |
| 4 | 3626 | 0.36 | 3.12 | 1534 | 0.01 | 0.10 | 0.41 | 0.17 |
| 5 | 3628 | 0.17 | 1.22 | 1535 | 0.08 | 0.69 | 0.11 | 0.08 |
| 6 | 3633 | 0.46 | 2.62 | 1535 | -0.15 | -0.75 | 0.49 | 0.24 |
| 7 | 3637 | -0.03 | -0.12 | 1538 | -0.34 | -1.18 | 0.03 | -0.60 |
| 8 | 3638 | -0.40 | -1.39 | 1538 | 0.02 | 0.05 | -0.42 | 0.01 |
| 9 | 3636 | 0.40 | 1.72 | 1538 | -0.63 | -2.01 | 0.51 | -0.34 |
| 10 | 3638 | -0.11 | -0.48 | 1538 | -0.34 | -1.29 | -0.26 | -0.48 |
| 11 | 3639 | -2.43 | -10.88 | 1538 | -0.87 | -3.33 | -2.34 | -0.40 |
| 12 | 3637 | -0.09 | -0.38 | 1538 | -0.97 | -3.29 | -0.21 | -0.89 |
| 13 | 3641 | -0.06 | -0.16 | 1538 | 0.56 | 1.10 | -0.03 | -0.43 |
| 14 | 3639 | 0.80 | 2.83 | 1536 | -0.16 | -0.40 | 0.79 | -0.14 |
| 15 | 3635 | -0.84 | -2.36 | 1538 | -0.10 | -0.21 | -0.69 | 0.30 |
| 16 | 3638 | 0.60 | 2.09 | 1537 | 0.37 | 1.26 | 0.57 | 0.04 |
| 17 | 3639 | 0.56 | 2.38 | 1536 | 0.64 | 2.37 | 0.61 | 0.39 |
| 18 | 3636 | 0.81 | 3.78 | 1532 | 0.22 | 0.72 | 0.77 | 0.45 |
| 19 | 3631 | 0.59 | 2.78 | 1532 | 0.16 | 0.54 | 0.52 | 0.41 |
| 20 | 3632 | 0.32 | 2.04 | 1532 | 0.07 | 0.37 | 0.39 | 0.15 |
| 21 | 3619 | 0.34 | 2.42 | 1498 | -0.48 | -3.08 | 0.23 | -0.15 |
| 22 | 3364 | -0.72 | -5.80 | 1243 | 0.34 | 2.38 | -0.65 | -0.24 |
| 23 | 2904 | -0.29 | -1.98 | 1227 | 0.64 | 3.54 | -0.38 | 0.49 |

Bars in the three undecidable weeks are left out of this table. Part A is mostly K = 2 (before 2013 it equals the s3aw clock except in the weeks when US and UK summer time differ), part B is mostly K = 3.

Files: `run_homehours_c.py`, `homehours.py` (new `clock_k`, `london_to_server_epoch_c`, `server_epoch_to_london_hour_c`, optional `mapper` of `build_trades`; the s3aw path is unchanged), `make_findings_c.py`, `tables/hh_P3-0192_*` (per-trade file `hh_P3-0192_trades.csv.gz` is git-ignored), `runs/P3-0192/run.json`, `reports/registry_stage3ay.csv.gz`, row `HOMEHRS-S3AY:P3-0192` in `reports/registry.csv`.
