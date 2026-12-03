# Phase 1 findings (generated digest)

Generated 2026-12-03 10:55 UTC by `run_phase1.py`. Every number below comes from the runs listed; nothing is estimated.

| item | value |
|---|---|
| export | mt5bot_export |
| data hash (sha256 of manifest_sha256.tsv) | 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0 |
| date range of the data | 1971-01-04 .. 2025-11-30 |
| cost model | cm-mt5-0.1 |
| acceptance run | P1-0007 (PASS) |
| inventory run | P1-0008 |
| cost map run | P1-0009 |

## 1. Acceptance

46 PASS, 10 WARN, 0 FAIL, 10 INFO. Full report: `acceptance_report.md`.

| status | section | check | detail |
|---|---|---|---|
| WARN | summary | units still missing | 4 listed |
| WARN | history | first bar later than server_first_date_m1 by more than one bar (D1: +1 day) | 1853 unit(s) |
| WARN | history | first dates consistent across the timeframes of a symbol (spread <= 7 days) | 3 symbol(s) differ by more than 7 days |
| WARN | history | failed units | 4 failed |
| WARN | history | units with n_float_blocks > 0 (prices not on the point grid) | 14 unit(s) |
| WARN | sealing | deals_costs.tsv content (needed for commission, open issue I-002) | 0 deal row(s) |
| WARN | ticks | buckets with n_ticks < 30 (flagged, not removed) | 4773 of 84656 buckets |
| WARN | ticks | values clamped at 5000 points (quantiles use a clamped histogram) | 2954 bucket(s) at or above the clamp |
| WARN | ticks | days with zero ticks | 1967 zero-tick day(s) on Monday-Friday (holidays or missing data), 4896 on weekends |
| WARN | ticks | M1-bar spread rows above the 5000-point clamp (median and p90 understated) | 356 row(s) in 11 symbol(s) |


## 2. Key counts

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


Symbols in symbols_static.tsv: 1724.

## 3. Short-history decision (PLAN section 4, core instruments only)

| tf | n_core_attempted | n_core_ge36m | n_core_fail | fail_share | short_history_rule | validation_period |
|---|---|---|---|---|---|---|
| M1 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| M5 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| M15 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| H1 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |
| D1 | 233 | 121 | 112 | 0.481 | False | 2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30 |


The decision for M15 and H1 applies to the resampled M30 and H4. It is settled by this inventory and must be logged in run_log.md before phase 3.

## 4. Affordability (cost ratio > 0.15 => not affordable)

**Spread only: commission not yet measured (open issue I-002). Affordable counts are an upper bound.**

| top_group | tf | affordable | no_data | not_affordable |
|---|---|---|---|---|
| Retail | H1 | 434 | 352 | 934 |
| Retail | H4 | 747 | 352 | 621 |
| Retail | D1 | 997 | 354 | 369 |


## 5. Open issues

- I-002 commission not measured: cost ratios are spread only (commission.csv optional input)

---
run P1-0007 / P1-0008 / P1-0009 | data 8c1cdac9326c644a | 1971-01-04 .. 2025-11-30 | cost model cm-mt5-0.1
