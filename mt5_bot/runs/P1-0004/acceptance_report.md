# Acceptance report - mt5bot_export

**Result: PASS** (46 PASS, 10 WARN, 0 FAIL, 10 INFO)

- run ID: P1-0004
- data hash (sha256 of manifest_sha256.tsv): 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0
- date range of the data described: 1971-01-04 .. 2025-11-30 (raw server time)
- cost model version: cm-mt5-0.1
- structural checks only: no price-derived number appears in this report

| status | section | check | detail |
|---|---|---|---|
| PASS | files | export folder | /home/user/robertino-mt5-data/mt5bot_export |
| PASS | files | manifest_sha256.tsv | 7717 entries, 0 duplicated paths |
| PASS | files | required small files present | 0 missing |
| PASS | files | small files parse with the exact MQL5 header | 0 problem(s) |
| PASS | files | malformed rows (interrupted appends) | 0 file(s) with dropped rows |
| INFO | files | repeated keys (kept last row) | inventory_bars.tsv: 7 |
| PASS | summary | run completed (summary.txt) | not stopped early |
| PASS | summary | script warnings | 0 |
| WARN | summary | units still missing | 4 listed |
| PASS | terminal | terminal maxbars | TERMINAL_MAXBARS=100000000 (needs >= 5000000), build 6230 |
| PASS | terminal | script version | export says 'Mt5BotExport 1.1.1', repository source says 'Mt5BotExport 1.1.1' |
| PASS | terminal | sealed cut | sealed_from_epoch=1764547200 (2025-12-01 00:00:00), required 1764547200 |
| INFO | terminal | mode | InpMode=FULL_EXPORT |
| PASS | terminal | server time offset | server minus GMT = +2.00 h at export time (a snapshot; history follows the broker's own DST rules, not this number) |
| PASS | bars | inventory: n_total = n_presealed + n_sealed | 0 unit(s) inconsistent |
| PASS | bars | every done 2_send_bulk unit has its .bars.gz | 0 of 3344 missing |
| INFO | bars | 3_keep_local units (not expected in the repository) | 454 done units kept local; 0 local files present |
| PASS | bars | bars files without an inventory row | 0 |
| PASS | bars | every .bars.gz decodes (format validator) | 0 of 3344 files failed |
| PASS | bars | n == n_presealed | 0 mismatch |
| PASS | bars | first time matches inventory | 0 mismatch |
| PASS | bars | last pre-sealed time matches inventory | 0 mismatch |
| PASS | bars | bars_per_year sums match | 0 mismatch |
| PASS | bars | largest_gap_s matches | 0 mismatch |
| PASS | bars | all bar times < sealed cut 1764547200 | 0 file(s) hold sealed bars |
| PASS | bars | decompressed size and sha256 equal the manifest entry | 0 mismatch |
| PASS | bars | bars files listed in the manifest | 0 not listed |
| INFO | history | load_code counts (all units) | already_enough=2413, loaded=1726, no_server_first_date=2 |
| PASS | history | done units whose history load did not complete | 0 unit(s): load_code time_budget/stalled/maxbars/no_server_first_date |
| INFO | history | load_seconds distribution | n=4141 median=0.3 p90=12.2 max=589.9 sum=32599 s |
| WARN | history | first bar later than server_first_date_m1 by more than one bar (D1: +1 day) | 1853 unit(s) |
| WARN | history | first dates consistent across the timeframes of a symbol (spread <= 7 days) | 3 symbol(s) differ by more than 7 days |
| WARN | history | failed units | 4 failed |
| WARN | history | units with n_float_blocks > 0 (prices not on the point grid) | 14 unit(s) |
| PASS | history | units outside the documented tier/timeframe plan | 0 |
| PASS | sealing | no 3_keep_local / 4_SEALED_do_not_send folder in the repository | 0 found |
| PASS | sealing | no specs_snapshot.tsv / calc_checks.tsv in the repository | 0 found |
| PASS | sealing | repository layout (only small, bulk, local, manifest) | as documented |
| PASS | sealing | no local/ folder | absent |
| PASS | sealing | manifest lists sealed files by hash only | 3907 sealed entries (path, bytes, sha256 only; no content) |
| PASS | sealing | no repository bars file is byte-identical to a sealed file | 0 identical |
| PASS | sealing | no forbidden column names in small tsv files (bid, ask, last, tick value, balance, equity, login, name) | 0 found |
| PASS | sealing | no privacy keys (ACCOUNT_LOGIN / ACCOUNT_NAME / ACCOUNT_BALANCE ...) | 0 found |
| PASS | sealing | deals at or after the sealed cut carry no price | 0 deal(s) with a price after the cut |
| WARN | sealing | deals_costs.tsv content (needed for commission, open issue I-002) | 0 deal row(s) |
| PASS | files | small files equal their manifest entries (bytes, sha256) | 0 mismatch, 0 listed but absent |
| PASS | files | small files not listed in the manifest | 0 |
| INFO | ticks | symbols with tick statistics | 1718 symbol(s), 84656 bucket rows |
| PASS | ticks | every core symbol with bars has tick statistics | 0 without |
| PASS | ticks | weekday 0-6, hour 0-23, n_days >= 1, numeric | 0 row(s) invalid |
| WARN | ticks | buckets with n_ticks < 30 (flagged, not removed) | 4773 of 84656 buckets |
| PASS | ticks | quantile ordering min <= p25 <= median <= p75 <= p90 <= p99 <= max, mean within [min, max] | 0 bucket(s) violate |
| WARN | ticks | values clamped at 5000 points (quantiles use a clamped histogram) | 2954 bucket(s) at or above the clamp |
| PASS | ticks | point and digits agree with symbols_static | 0 symbol(s) differ |
| INFO | ticks | tick days covered | 24200 symbol-days over 1721 symbols |
| WARN | ticks | days with zero ticks | 1967 zero-tick day(s) on Monday-Friday (holidays or missing data), 4896 on weekends |
| PASS | ticks | n_valid <= n_ticks | 0 |
| WARN | ticks | M1-bar spread rows above the 5000-point clamp (median and p90 understated) | 356 row(s) in 11 symbol(s) |
| PASS | ticks | M1-bar spread quantile ordering | 0 row(s) violate |
| PASS | specs | symbols without any trade session | 0 of 1724 symbols (0 of them with trade mode disabled or custom) |
| PASS | specs | symbols with point <= 0 | 0 symbol(s), 0 of them with exported bars |
| INFO | specs | tier counts by top_group | 234 core, 1490 bulk, 1 groups (table below) |
| INFO | specs | calc modes present | CFD=1612, FOREX_NO_LEVERAGE=111, FOREX=1 |
| PASS | specs | inventory tier agrees with symbols_static | 0 |
| PASS | specs | account currency | USD |
| INFO | specs | margin mode | ACCOUNT_MARGIN_MODE=2 (RETAIL_HEDGING), leverage 30, hedging allowed 1 |

## First offending items

**summary - units still missing** (WARN, count 4)
- - PRN.AU H1
- - PRN.AU D1
- - BIRK.US-24 H1
- - BIRK.US-24 D1

**history - first bar later than server_first_date_m1 by more than one bar (D1: +1 day)** (WARN, count 1853)
- AUDUSD M15: first bar 1993-04-27, server first M1 1993-04-27
- AUDUSD M5: first bar 1993-04-27, server first M1 1993-04-27
- AUDUSD M1: first bar 1993-04-27, server first M1 1993-04-27
- EURUSD M15: first bar 1971-01-04, server first M1 1971-01-04
- EURUSD M5: first bar 1971-01-04, server first M1 1971-01-04
- EURUSD M1: first bar 1971-01-04, server first M1 1971-01-04
- GBPUSD M15: first bar 1993-05-12, server first M1 1993-05-12
- GBPUSD M5: first bar 1993-05-12, server first M1 1993-05-12
- GBPUSD M1: first bar 1993-05-12, server first M1 1993-05-12
- USDCHF M15: first bar 1971-01-04, server first M1 1971-01-04

**history - first dates consistent across the timeframes of a symbol (spread <= 7 days)** (WARN, count 3)
- KDP.US: D1 2021-01-04, H1 2020-11-06
- LHX.US: D1 2024-01-02, H1 2020-05-08
- TNE.AU: D1 2024-01-02, H1 2021-06-02

**history - failed units** (WARN, count 4)
- PRN.AU H1: cannot create pre-sealed file, error 5004
- PRN.AU D1: cannot create pre-sealed file, error 5004
- BIRK.US-24 H1: no bars available (load: no_server_first_date)
- BIRK.US-24 D1: no bars available (load: no_server_first_date)

**history - units with n_float_blocks > 0 (prices not on the point grid)** (WARN, count 14)
- HSTECH H1: 1
- HSTECH D1: 1
- HSTECH M15: 1
- HSTECH M5: 1
- US400 H1: 1
- US400 D1: 1
- US400 M15: 1
- US400 M5: 1
- TWN H1: 1
- TWN D1: 1

**ticks - buckets with n_ticks < 30 (flagged, not removed)** (WARN, count 4773)
- USDHUF wd0 h0 n=28
- EUBobl-F wd1 h23 n=27
- 0001.HK wd0 h9 n=28
- 9618.HK wd0 h9 n=17
- 9618.HK wd3 h8 n=23
- 9618.HK wd3 h9 n=24
- 0939.HK wd0 h9 n=18
- 1109.HK wd0 h9 n=26
- 0669.HK wd0 h9 n=28
- 0066.HK wd0 h9 n=19

**ticks - values clamped at 5000 points (quantiles use a clamped histogram)** (WARN, count 2954)
- EURMXN wd0 h0 max=7997
- EURMXN wd0 h1 max=7999
- EURMXN wd1 h0 max=7852
- EURMXN wd1 h1 max=7999
- EURMXN wd2 h0 max=7971
- EURMXN wd3 h0 max=7667
- EURMXN wd3 h1 max=5265
- EURMXN wd4 h0 max=7901
- EURMXN wd4 h1 max=6275
- EURNOK wd0 h0 max=6499

**ticks - days with zero ticks** (WARN, count 1967)
- EURCZK 2026-12-03
- USDCZK 2026-12-03
- USDBRL 2026-12-03
- USDBRL 2026-11-26
- USDBRL 2026-11-20
- USDBRL 2026-11-11
- USDBRL 2026-11-02
- USDIDR 2026-12-03
- USDIDR 2026-11-26
- USDIDR 2026-11-11

**ticks - M1-bar spread rows above the 5000-point clamp (median and p90 understated)** (WARN, count 356)
- Aluminium
- BTCAUD
- BTCEUR
- BTCGBP
- EURCZK
- GBPTRY
- Lead
- Nickel
- USDCOP
- XAUTHB

## Tier counts by top_group (symbols_static.tsv)

| top_group | bulk | core | total |
|---|---|---|---|
| Retail | 1490 | 234 | 1724 |


## History-load result by tier, timeframe, status and load_code

| tier | tf | status | load_code | n |
|---|---|---|---|---|
| bulk | D1 | done | already_enough | 1486 |
| bulk | D1 | failed | already_enough | 1 |
| bulk | D1 | failed | no_server_first_date | 1 |
| bulk | H1 | done | loaded | 1486 |
| bulk | H1 | failed | loaded | 1 |
| bulk | H1 | failed | no_server_first_date | 1 |
| core | D1 | done | already_enough | 233 |
| core | H1 | done | already_enough | 3 |
| core | H1 | done | loaded | 230 |
| core | M1 | done | already_enough | 230 |
| core | M1 | done | loaded | 3 |
| core | M15 | done | already_enough | 230 |
| core | M15 | done | loaded | 3 |
| core | M5 | done | already_enough | 230 |
| core | M5 | done | loaded | 3 |


## load_seconds distribution by timeframe

| index | n | min | p25 | median | p75 | p90 | max | sum | mean |
|---|---|---|---|---|---|---|---|---|---|
| D1 | 1721 | 0 | 0.1 | 0.1 | 0.1 | 0.1 | 0.5 | 164.3 | 0.1 |
| H1 | 1721 | 0 | 8.7 | 10.7 | 11.9 | 32.3 | 589.9 | 31639 | 18.4 |
| M1 | 233 | 0 | 0.1 | 0.3 | 0.7 | 1.5 | 222.7 | 543.8 | 2.3 |
| M15 | 233 | 0 | 0.1 | 0.2 | 0.3 | 0.7 | 21.6 | 104.9 | 0.5 |
| M5 | 233 | 0 | 0.1 | 0.2 | 0.5 | 0.8 | 36.4 | 147.3 | 0.6 |


## summary.txt (as exported)

```
Mt5BotExport summary
version: Mt5BotExport 1.1.1
mode: FULL EXPORT
sealed from (server time): 2025-12-01 00:00:00
stages run: specs core bars core costs bulk bars bulk costs 
symbols on server: 1724
bar units done: 4137
bar units failed: 4
elapsed seconds this run: 57
warnings:
- none
still missing (not done, bar stages):
- PRN.AU H1
- PRN.AU D1
- BIRK.US-24 H1
- BIRK.US-24 D1
```

---
run P1-0004 | data 8c1cdac9326c644a | 1971-01-04 .. 2025-11-30 | cost model cm-mt5-0.1 | 2026-12-03
