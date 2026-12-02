# Acceptance report - mt5bot_export_quicktest

**Result: FAIL** (52 PASS, 1 WARN, 1 FAIL, 11 INFO)

- run ID: P1-0001
- data hash (sha256 of manifest_sha256.tsv): a9c549c18cf3858b8a776b0ac8c305282ade4590147a64ed6b4a8422a0d9ae3a
- date range of the data described: 1971-01-04 .. 2025-11-28 (raw server time)
- cost model version: cm-mt5-0.1
- structural checks only: no price-derived number appears in this report

| status | section | check | detail |
|---|---|---|---|
| PASS | files | export folder | /home/user/robertino-mt5-data/mt5bot_export_quicktest |
| PASS | files | manifest_sha256.tsv | 23 entries, 0 duplicated paths |
| FAIL | files | required small files present | 1 missing |
| PASS | files | small files parse with the exact MQL5 header | 0 problem(s) |
| PASS | files | malformed rows (interrupted appends) | 0 file(s) with dropped rows |
| INFO | files | repeated keys (kept last row) | none |
| PASS | summary | run completed (summary.txt) | not stopped early |
| PASS | summary | script warnings | 0 |
| PASS | summary | units still missing | 0 listed |
| PASS | terminal | terminal maxbars | TERMINAL_MAXBARS=100000000 (needs >= 5000000), build 6230 |
| PASS | terminal | script version | export says 'Mt5BotExport 1.0.1', repository source says 'Mt5BotExport 1.0.1' |
| PASS | terminal | sealed cut | sealed_from_epoch=1764547200 (2025-12-01 00:00:00), required 1764547200 |
| INFO | terminal | mode | InpMode=QUICK_TEST |
| PASS | terminal | server time offset | server minus GMT = +2.00 h at export time (a snapshot; history follows the broker's own DST rules, not this number) |
| PASS | bars | inventory: n_total = n_presealed + n_sealed | 0 unit(s) inconsistent |
| PASS | bars | every done 2_send_bulk unit has its .bars.gz | 0 of 4 missing |
| INFO | bars | 3_keep_local units (not expected in the repository) | 0 done units kept local; 0 local files present |
| PASS | bars | bars files without an inventory row | 0 |
| PASS | bars | every .bars.gz decodes (format validator) | 0 of 4 files failed |
| PASS | bars | n == n_presealed | 0 mismatch |
| PASS | bars | first time matches inventory | 0 mismatch |
| PASS | bars | last pre-sealed time matches inventory | 0 mismatch |
| PASS | bars | bars_per_year sums match | 0 mismatch |
| PASS | bars | largest_gap_s matches | 0 mismatch |
| PASS | bars | all bar times < sealed cut 1764547200 | 0 file(s) hold sealed bars |
| PASS | bars | decompressed size and sha256 equal the manifest entry | 0 mismatch |
| PASS | bars | bars files listed in the manifest | 0 not listed |
| INFO | history | load_code counts (all units) | already_enough=2, loaded=2 |
| PASS | history | done units whose history load did not complete | 0 unit(s): load_code time_budget/stalled/maxbars/no_server_first_date |
| INFO | history | load_seconds distribution | n=4 median=120.8 p90=349.6 max=396.1 sum=638 s |
| PASS | history | first bar later than server_first_date_m1 by more than one bar (D1: +1 day) | 0 unit(s) |
| PASS | history | first dates consistent across the timeframes of a symbol (spread <= 7 days) | 0 symbol(s) differ by more than 7 days |
| PASS | history | failed units | 0 failed |
| PASS | history | units with n_float_blocks > 0 (prices not on the point grid) | 0 unit(s) |
| PASS | history | units outside the documented tier/timeframe plan | 0 |
| PASS | sealing | no 3_keep_local / 4_SEALED_do_not_send folder in the repository | 0 found |
| PASS | sealing | no specs_snapshot.tsv / calc_checks.tsv in the repository | 0 found |
| PASS | sealing | repository layout (only small, bulk, local, manifest) | as documented |
| PASS | sealing | no local/ folder | absent |
| PASS | sealing | manifest lists sealed files by hash only | 7 sealed entries (path, bytes, sha256 only; no content) |
| PASS | sealing | no repository bars file is byte-identical to a sealed file | 0 identical |
| PASS | sealing | no forbidden column names in small tsv files (bid, ask, last, tick value, balance, equity, login, name) | 0 found |
| PASS | sealing | no privacy keys (ACCOUNT_LOGIN / ACCOUNT_NAME / ACCOUNT_BALANCE ...) | 0 found |
| PASS | sealing | deals at or after the sealed cut carry no price | 0 deal(s) with a price after the cut |
| WARN | sealing | deals_costs.tsv content (needed for commission, open issue I-002) | 0 deal row(s) |
| PASS | files | small files equal their manifest entries (bytes, sha256) | 0 mismatch, 0 listed but absent |
| PASS | files | small files not listed in the manifest | 0 |
| INFO | ticks | symbols with tick statistics | 2 symbol(s), 90 bucket rows |
| PASS | ticks | every core symbol with bars has tick statistics | 0 without |
| PASS | ticks | weekday 0-6, hour 0-23, n_days >= 1, numeric | 0 row(s) invalid |
| PASS | ticks | buckets with n_ticks < 30 (flagged, not removed) | 0 of 90 buckets |
| PASS | ticks | quantile ordering min <= p25 <= median <= p75 <= p90 <= p99 <= max, mean within [min, max] | 0 bucket(s) violate |
| PASS | ticks | values clamped at 5000 points (quantiles use a clamped histogram) | 0 bucket(s) at or above the clamp |
| PASS | ticks | point and digits agree with symbols_static | 0 symbol(s) differ |
| INFO | ticks | tick days covered | 4 symbol-days over 2 symbols |
| PASS | ticks | days with zero ticks | 0 zero-tick day(s) on Monday-Friday (holidays or missing data), 0 on weekends |
| PASS | ticks | n_valid <= n_ticks | 0 |
| PASS | specs | symbols without any trade session | 0 of 1724 symbols (0 of them with trade mode disabled or custom) |
| PASS | specs | symbols with point <= 0 | 0 symbol(s), 0 of them with exported bars |
| INFO | specs | tier counts by top_group | 0 core, 1724 bulk, 1 groups (table below) |
| INFO | specs | calc modes present | CFD=1612, FOREX_NO_LEVERAGE=111, FOREX=1 |
| PASS | specs | inventory tier agrees with symbols_static | 0 |
| PASS | specs | account currency | USD |
| INFO | specs | margin mode | ACCOUNT_MARGIN_MODE=2 (RETAIL_HEDGING), leverage 30, hedging allowed 1 |
| INFO | projection | history-loading time for the full run (PROJECTION) | 152.5 h from mean load_seconds per tier and timeframe x 0 core / 1721 bulk eligible symbols (median-based 152.5 h, max-based 189.6 h); 5 tier/timeframe cell(s) have no quick-test sample |

## First offending items

**files - required small files present** (FAIL, count 1)
- spread_by_year_hour_m1.tsv

## Tier counts by top_group (symbols_static.tsv)

| top_group | bulk | core | total |
|---|---|---|---|
| Retail | 1724 | 0 | 1724 |


## History-load result by tier, timeframe, status and load_code

| tier | tf | status | load_code | n |
|---|---|---|---|---|
| bulk | D1 | done | already_enough | 2 |
| bulk | H1 | done | loaded | 2 |


## load_seconds distribution by timeframe

| index | n | min | p25 | median | p75 | p90 | max | sum | mean |
|---|---|---|---|---|---|---|---|---|---|
| D1 | 2 | 0.3 | 0.3 | 0.4 | 0.5 | 0.5 | 0.5 | 0.8 | 0.4 |
| H1 | 2 | 241.2 | 279.9 | 318.6 | 357.4 | 380.6 | 396.1 | 637.3 | 318.6 |


## Projection of the full run (arithmetic, inputs shown)

| tier | tf | units_in_quick_test | symbols_in_full_run | mean_s | median_s | max_s | projected_s |
|---|---|---|---|---|---|---|---|
| core | M1 | 0 | 0 |  |  |  |  |
| core | M5 | 0 | 0 |  |  |  |  |
| core | M15 | 0 | 0 |  |  |  |  |
| core | H1 | 0 | 0 |  |  |  |  |
| core | D1 | 0 | 0 |  |  |  |  |
| bulk | H1 | 2 | 1721 | 318.6 | 318.6 | 396.1 | 548396.6 |
| bulk | D1 | 2 | 1721 | 0.4 | 0.4 | 0.5 | 688.4 |


Projection statement: this is an arithmetic projection, not a measurement. Sum over tier and timeframe of (mean load_seconds of the quick-test units) x (number of non-custom, non-disabled symbols of that tier in symbols_static.tsv: 0 core, 1721 bulk) = 152.5 h; with medians 152.5 h; with the maximum observed 189.6 h. It covers only history loading; tick-day copying, file writing and cached history on the owner's terminal are not included.

## summary.txt (as exported)

```
Mt5BotExport summary
version: Mt5BotExport 1.0.1
mode: QUICK TEST
sealed from (server time): 2025-12-01 00:00:00
stages run: specs core bars core costs bulk bars bulk costs tick depth 
symbols on server: 1724
bar units done: 4
bar units failed: 0
elapsed seconds this run: 641
warnings:
- none
still missing (not done, bar stages):
- nothing
```

---
run P1-0001 | data a9c549c18cf3858b | 1971-01-04 .. 2025-11-28 | cost model cm-mt5-0.1 | 2026-12-02
