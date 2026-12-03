# Inventory digest - mt5bot_export

- run ID: P1-0008
- data hash: 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0
- date range of data described: 1971-01-04 .. 2025-11-30
- cost model: cm-mt5-0.1
- structural data only (counts and times); no prices were read

## Units

| tier | tf | status | units |
|---|---|---|---|
| bulk | D1 | done | 1486 |
| bulk | D1 | failed | 2 |
| bulk | H1 | done | 1486 |
| bulk | H1 | failed | 2 |
| core | D1 | done | 233 |
| core | H1 | done | 233 |
| core | M1 | done | 233 |
| core | M15 | done | 233 |
| core | M5 | done | 233 |


## Development depth (months from first bar to 2022-11-30; failed or empty units count as 0)

| tier | tf | n_attempted | n_with_data | median_dev_months | q1_dev_months | q3_dev_months | n_ge36 | share_ge36 |
|---|---|---|---|---|---|---|---|---|
| core | M1 | 233 | 227 | 59.66 | 0 | 150.71 | 121 | 0.52 |
| core | M5 | 233 | 227 | 59.66 | 0 | 150.71 | 121 | 0.52 |
| core | M15 | 233 | 227 | 59.66 | 0 | 150.71 | 121 | 0.52 |
| core | H1 | 233 | 227 | 59.66 | 0 | 150.71 | 121 | 0.52 |
| core | D1 | 233 | 227 | 59.66 | 0 | 150.74 | 121 | 0.52 |
| bulk | H1 | 1488 | 1445 | 29.57 | 16.13 | 34.94 | 231 | 0.16 |
| bulk | D1 | 1488 | 1445 | 29.54 | 16.13 | 34.96 | 231 | 0.16 |


## PLAN section 4 short-history decision (core instruments only)

Rule as written: if, for a timeframe, more than half of the core instruments have less than 36 months of development data, validation for that timeframe is 2023-12-01 .. 2025-11-30 and development ends 2023-11-30. Denominator: core instruments with an inventory row for that timeframe (attempted); a failed or empty unit counts as failing.

| tf | n_core_attempted | n_core_ge36m | n_core_fail | fail_share | short_history_rule | validation_period |
|---|---|---|---|---|---|---|
| M1 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| M5 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| M15 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| H1 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| D1 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |


M30 and H4 are resampled from M15 and H1: the decision for M15 and H1 applies to them.

## Units with a year of fewer than half the median bars of their full years: 310

| symbol | tf | median_bars_full_year | years_below_half_median |
|---|---|---|---|
| AUDUSD | H1 | 6206 | 1994;1995;1996;1997;1998 |
| AUDUSD | M15 | 24707 | 1994;1995;1996;1997;1998 |
| AUDUSD | M5 | 74017 | 1994;1995;1996;1997;1998 |
| AUDUSD | M1 | 366235 | 1994;1995;1996;1997;1998 |
| GBPUSD | H1 | 6206 | 1994;1995;1996;1997;1998 |
| GBPUSD | M15 | 24754 | 1994;1995;1996;1997;1998 |
| GBPUSD | M5 | 74024 | 1994;1995;1996;1997;1998 |
| GBPUSD | M1 | 367928 | 1994;1995;1996;1997;1998 |
| USDCAD | H1 | 6206 | 1994;1995;1996;1997;1998 |
| USDCAD | M15 | 24703 | 1994;1995;1996;1997;1998 |
| USDCAD | M5 | 73712 | 1994;1995;1996;1997;1998 |
| USDCAD | M1 | 365174 | 1994;1995;1996;1997;1998;1999 |
| AUDNZD | H1 | 6130 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDNZD | M15 | 24493 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDNZD | M5 | 73461 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDNZD | M1 | 354965 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCAD | H1 | 6152 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCAD | M15 | 24584 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCAD | M5 | 73719 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCAD | M1 | 352938 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCHF | H1 | 6152 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCHF | M15 | 24579 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCHF | M5 | 73714 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDCHF | M1 | 359788 | 1994;1995;1996;1997;1998;1999;2000;2001;2002;2003;2004;2005;2006 |
| AUDJPY | H1 | 6206 | 1994;1995;1996;1997;1998 |
| AUDJPY | M15 | 24706 | 1994;1995;1996;1997;1998 |
| AUDJPY | M5 | 73990 | 1994;1995;1996;1997;1998 |
| AUDJPY | M1 | 367827 | 1994;1995;1996;1997;1998;1999;2000 |
| CHFJPY | H1 | 6200.5 | 1993;1994;1995;1996;1997;1998 |
| CHFJPY | M15 | 24693.5 | 1993;1994;1995;1996;1997;1998 |


## Largest gaps (top 15 by days)

| symbol | tf | largest_gap_days |
|---|---|---|
| NOKJPY | D1 | 1774 |
| NOKJPY | H1 | 1774 |
| NOKJPY | M1 | 1774 |
| NOKSEK | M15 | 1774 |
| NOKSEK | M5 | 1774 |
| NOKSEK | M1 | 1774 |
| NOKJPY | M5 | 1774 |
| NOKJPY | M15 | 1774 |
| NOKSEK | D1 | 1774 |
| NOKSEK | H1 | 1774 |
| Copper | D1 | 542 |
| Copper | M5 | 541.6 |
| Copper | M1 | 541.6 |
| Copper | M15 | 541.6 |
| Copper | H1 | 541.6 |


---
run P1-0008 | data 8c1cdac9326c644a | 1971-01-04 .. 2025-11-30 | cost model cm-mt5-0.1 | 2026-12-03
