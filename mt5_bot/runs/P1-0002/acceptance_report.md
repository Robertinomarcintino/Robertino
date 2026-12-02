# Acceptance report - mt5bot_export_quicktest

**Result: PASS** (51 PASS, 4 WARN, 0 FAIL, 11 INFO)

- run ID: P1-0002
- data hash (sha256 of manifest_sha256.tsv): a687b13bb4a80b691120d9759e93721535aef4d8445744157bd53d8014c5987a
- date range of the data described: 1971-01-04 .. 2025-11-28 (raw server time)
- cost model version: cm-mt5-0.1
- structural checks only: no price-derived number appears in this report

| status | section | check | detail |
|---|---|---|---|
| PASS | files | export folder | /home/user/robertino-mt5-data/mt5bot_export_quicktest |
| PASS | files | manifest_sha256.tsv | 48 entries, 0 duplicated paths |
| PASS | files | required small files present | 0 missing |
| PASS | files | small files parse with the exact MQL5 header | 0 problem(s) |
| PASS | files | malformed rows (interrupted appends) | 0 file(s) with dropped rows |
| INFO | files | repeated keys (kept last row) | none |
| PASS | summary | run completed (summary.txt) | not stopped early |
| PASS | summary | script warnings | 0 |
| PASS | summary | units still missing | 0 listed |
| PASS | terminal | terminal maxbars | TERMINAL_MAXBARS=100000000 (needs >= 5000000), build 6230 |
| PASS | terminal | script version | export says 'Mt5BotExport 1.1.0', repository source says 'Mt5BotExport 1.1.0' |
| PASS | terminal | sealed cut | sealed_from_epoch=1764547200 (2025-12-01 00:00:00), required 1764547200 |
| INFO | terminal | mode | InpMode=QUICK_TEST |
| PASS | terminal | server time offset | server minus GMT = +2.00 h at export time (a snapshot; history follows the broker's own DST rules, not this number) |
| PASS | bars | inventory: n_total = n_presealed + n_sealed | 0 unit(s) inconsistent |
| PASS | bars | every done 2_send_bulk unit has its .bars.gz | 0 of 10 missing |
| INFO | bars | 3_keep_local units (not expected in the repository) | 6 done units kept local; 0 local files present |
| PASS | bars | bars files without an inventory row | 0 |
| PASS | bars | every .bars.gz decodes (format validator) | 0 of 10 files failed |
| PASS | bars | n == n_presealed | 0 mismatch |
| PASS | bars | first time matches inventory | 0 mismatch |
| PASS | bars | last pre-sealed time matches inventory | 0 mismatch |
| PASS | bars | bars_per_year sums match | 0 mismatch |
| PASS | bars | largest_gap_s matches | 0 mismatch |
| PASS | bars | all bar times < sealed cut 1764547200 | 0 file(s) hold sealed bars |
| PASS | bars | decompressed size and sha256 equal the manifest entry | 0 mismatch |
| PASS | bars | bars files listed in the manifest | 0 not listed |
| INFO | history | load_code counts (all units) | already_enough=14, loaded=3, stalled=2 |
| WARN | history | done units whose history load did not complete | 2 unit(s): load_code time_budget/stalled/maxbars/no_server_first_date |
| INFO | history | load_seconds distribution | n=19 median=1.9 p90=223.8 max=396.1 sum=1006 s |
| WARN | history | first bar later than server_first_date_m1 by more than one bar (D1: +1 day) | 11 unit(s) |
| PASS | history | first dates consistent across the timeframes of a symbol (spread <= 7 days) | 0 symbol(s) differ by more than 7 days |
| PASS | history | failed units | 0 failed |
| PASS | history | units with n_float_blocks > 0 (prices not on the point grid) | 0 unit(s) |
| PASS | history | units outside the documented tier/timeframe plan | 0 |
| PASS | sealing | no 3_keep_local / 4_SEALED_do_not_send folder in the repository | 0 found |
| PASS | sealing | no specs_snapshot.tsv / calc_checks.tsv in the repository | 0 found |
| PASS | sealing | repository layout (only small, bulk, local, manifest) | as documented |
| PASS | sealing | no local/ folder | absent |
| PASS | sealing | manifest lists sealed files by hash only | 19 sealed entries (path, bytes, sha256 only; no content) |
| PASS | sealing | no repository bars file is byte-identical to a sealed file | 0 identical |
| PASS | sealing | no forbidden column names in small tsv files (bid, ask, last, tick value, balance, equity, login, name) | 0 found |
| PASS | sealing | no privacy keys (ACCOUNT_LOGIN / ACCOUNT_NAME / ACCOUNT_BALANCE ...) | 0 found |
| PASS | sealing | deals at or after the sealed cut carry no price | 0 deal(s) with a price after the cut |
| WARN | sealing | deals_costs.tsv content (needed for commission, open issue I-002) | 0 deal row(s) |
| PASS | files | small files equal their manifest entries (bytes, sha256) | 0 mismatch, 0 listed but absent |
| PASS | files | small files not listed in the manifest | 0 |
| INFO | ticks | symbols with tick statistics | 5 symbol(s), 160 bucket rows |
| PASS | ticks | every core symbol with bars has tick statistics | 0 without |
| PASS | ticks | weekday 0-6, hour 0-23, n_days >= 1, numeric | 0 row(s) invalid |
| PASS | ticks | buckets with n_ticks < 30 (flagged, not removed) | 0 of 160 buckets |
| PASS | ticks | quantile ordering min <= p25 <= median <= p75 <= p90 <= p99 <= max, mean within [min, max] | 0 bucket(s) violate |
| PASS | ticks | values clamped at 5000 points (quantiles use a clamped histogram) | 0 bucket(s) at or above the clamp |
| PASS | ticks | point and digits agree with symbols_static | 0 symbol(s) differ |
| INFO | ticks | tick days covered | 10 symbol-days over 5 symbols |
| PASS | ticks | days with zero ticks | 0 zero-tick day(s) on Monday-Friday (holidays or missing data), 0 on weekends |
| PASS | ticks | n_valid <= n_ticks | 0 |
| PASS | ticks | M1-bar spread quantile ordering | 0 row(s) violate |
| PASS | specs | symbols without any trade session | 0 of 1724 symbols (0 of them with trade mode disabled or custom) |
| PASS | specs | symbols with point <= 0 | 0 symbol(s), 0 of them with exported bars |
| INFO | specs | tier counts by top_group | 234 core, 1490 bulk, 1 groups (table below) |
| INFO | specs | calc modes present | CFD=1612, FOREX_NO_LEVERAGE=111, FOREX=1 |
| WARN | specs | inventory tier agrees with symbols_static | 4 |
| PASS | specs | account currency | USD |
| INFO | specs | margin mode | ACCOUNT_MARGIN_MODE=2 (RETAIL_HEDGING), leverage 30, hedging allowed 1 |
| INFO | projection | history-loading time for the full run (PROJECTION) | 94.2 h from mean load_seconds per tier and timeframe x 233 core / 1488 bulk eligible symbols (median-based 78.2 h, max-based 178.6 h); 0 tier/timeframe cell(s) have no quick-test sample |

## First offending items

**history - done units whose history load did not complete** (WARN, count 2)
- 0001.HK H1 stalled
- 9988.HK H1 stalled

**history - first bar later than server_first_date_m1 by more than one bar (D1: +1 day)** (WARN, count 11)
- AUDUSD M15: first bar 1993-04-27, server first M1 1993-04-27
- AUDUSD M5: first bar 1993-04-27, server first M1 1993-04-27
- AUDUSD M1: first bar 1993-04-27, server first M1 1993-04-27
- EURUSD M15: first bar 1971-01-04, server first M1 1971-01-04
- EURUSD M5: first bar 1971-01-04, server first M1 1971-01-04
- EURUSD M1: first bar 1971-01-04, server first M1 1971-01-04
- GBPUSD M15: first bar 1993-05-12, server first M1 1993-05-12
- GBPUSD M5: first bar 1993-05-12, server first M1 1993-05-12
- GBPUSD M1: first bar 1993-05-12, server first M1 1993-05-12
- 0001.HK H1: first bar 2021-03-18, server first M1 2021-03-18

**specs - inventory tier agrees with symbols_static** (WARN, count 4)
- AUDUSD
- EURUSD

## Tier counts by top_group (symbols_static.tsv)

| top_group | bulk | core | total |
|---|---|---|---|
| Retail | 1490 | 234 | 1724 |


## History-load result by tier, timeframe, status and load_code

| tier | tf | status | load_code | n |
|---|---|---|---|---|
| bulk | D1 | done | already_enough | 4 |
| bulk | H1 | done | loaded | 2 |
| bulk | H1 | done | stalled | 2 |
| core | D1 | done | already_enough | 1 |
| core | H1 | done | loaded | 1 |
| core | M1 | done | already_enough | 3 |
| core | M15 | done | already_enough | 3 |
| core | M5 | done | already_enough | 3 |


## load_seconds distribution by timeframe

| index | n | min | p25 | median | p75 | p90 | max | sum | mean |
|---|---|---|---|---|---|---|---|---|---|
| D1 | 5 | 0.1 | 0.2 | 0.3 | 0.3 | 0.4 | 0.5 | 1.4 | 0.3 |
| H1 | 5 | 66.3 | 66.3 | 219.4 | 241.2 | 334.1 | 396.1 | 989.3 | 197.9 |
| M1 | 3 | 1.3 | 1.8 | 2.2 | 2.5 | 2.8 | 2.9 | 6.4 | 2.1 |
| M15 | 3 | 0.6 | 1.3 | 2 | 2.2 | 2.3 | 2.4 | 5 | 1.7 |
| M5 | 3 | 0.7 | 1.1 | 1.6 | 1.8 | 1.8 | 1.9 | 4.2 | 1.4 |


## Projection of the full run (arithmetic, inputs shown)

| tier | tf | units_in_quick_test | symbols_in_full_run | mean_s | median_s | max_s | projected_s |
|---|---|---|---|---|---|---|---|
| core | M1 | 3 | 233 | 2.1 | 2.2 | 2.9 | 497.1 |
| core | M5 | 3 | 233 | 1.4 | 1.6 | 1.9 | 326.2 |
| core | M15 | 3 | 233 | 1.7 | 2 | 2.4 | 388.3 |
| core | H1 | 1 | 233 | 219.4 | 219.4 | 219.4 | 51120.2 |
| core | D1 | 1 | 233 | 0.3 | 0.3 | 0.3 | 69.9 |
| bulk | H1 | 4 | 1488 | 192.5 | 153.8 | 396.1 | 286402.8 |
| bulk | D1 | 4 | 1488 | 0.3 | 0.2 | 0.5 | 409.2 |


Projection statement: this is an arithmetic projection, not a measurement. Sum over tier and timeframe of (mean load_seconds of the quick-test units) x (number of non-custom, non-disabled symbols of that tier in symbols_static.tsv: 233 core, 1488 bulk) = 94.2 h; with medians 78.2 h; with the maximum observed 178.6 h. It covers only history loading; tick-day copying, file writing and cached history on the owner's terminal are not included.

## summary.txt (as exported)

```
Mt5BotExport summary
version: Mt5BotExport 1.1.0
mode: QUICK TEST
sealed from (server time): 2025-12-01 00:00:00
stages run: specs core bars core costs tick depth bulk bars bulk costs 
symbols on server: 1724
bar units done: 19
bar units failed: 0
elapsed seconds this run: 516
warnings:
- none
still missing (not done, bar stages):
- nothing
```

---
run P1-0002 | data a687b13bb4a80b69 | 1971-01-04 .. 2025-11-28 | cost model cm-mt5-0.1 | 2026-12-02
