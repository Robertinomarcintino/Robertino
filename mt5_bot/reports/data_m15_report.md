# M15 data: upload check, inventory and loader (Data module)

Data repository `robertino-mt5-data`, commit `d790f89` (previous accepted `6b2db4b`). Scripts: `research/p1_data_inventory/m15_*.py`. All price-based statistics use bars before 2022-12-01 only (development period); no trading result appears anywhere in this report.

## 1. Integrity

- Manifest SHA-256 **new** `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`, **old** (commit 6b2db4b and DT-004) `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`: **identical, byte for byte** (7,717 entries, 3,617 files in the repository tree).
  The M15 upload did not touch the manifest. It already listed the 227 pre-sealed M15 files under `3_keep_local/bars/M15/` (and 227 M5, 233 sealed M15). The data hash is therefore unchanged: `8c1cdac9326c644a…`.
- M15 files: 227 of 227 match the manifest in size and SHA-256 of the uncompressed `.bars`; none missing, none extra, no decode error (`reports/integrity_m15.csv`).
- Earlier research files: all 3,356 small, H1 and D1 entries of the old manifest that are in the repository re-hashed against it, 0 differences, 0 missing. `git diff --name-status 6b2db4b d790f89`: 230 added files, 0 modified or deleted. 227 are the M15 files; the other 3 are `mt5bot_export_quicktest/local/bars/M15/{AUDUSD,EURUSD,GBPUSD}.bars.gz` (quick-test export, not used by research; no bar at or after 2025-12-01 in them either). Earlier runs stay valid.

## 2. Sealed check

First and last bar time of every file were read (structure only). Latest bar of any file: 2025-11-30 23:45:00. **No bar at or after 2025-12-01 00:00 in any of the 227 files** (nor in the 3 quick-test files). Per-file last time is in `integrity_m15.csv`.

## 3. Inventory

`reports/inventory_m15.csv` (one row per symbol), `reports/inventory_m15_by_year.csv`, short text `reports/inventory_m15.md`. Highlights:

- 227 files, 42,254,065 bars, 0 duplicate or out-of-order times, 0 files with raw-double blocks, and the bar count of every file equals the export's own inventory (`n_presealed`).
- Share of bars exactly 900 s after the previous one: median 0.989. Below 0.90: BTCAUD 0.88, BTCEUR 0.77, COMPUSD 0.87, ETHEUR 0.77, ETHGBP 0.77, PAXGUSD 0.00, XAUTUSD 0.00, GER40-F 0.88, AUS200 0.86, GER40 0.88. This is normal for sessions with breaks (indices, metals, `GER40*`, `AUS200`) and, for the crypto crosses and COMPUSD, daily bars in the first years and hourly bars in 2021 and 2022 before real M15 begins in 2023.
- **Files that are not M15:** `PAXGUSD` and `XAUTUSD` hold only hourly bars (every step 3,600 s, 25,557 bars from 2023-01-01). Their start-year rule result is none. Track `none`, so research never loads them, but they must not be taken as M15.
- **Early daily or weekly placeholders** inside M15 files (as in I-015 for H1): for most indices, metals, commodities and BTCUSD the file begins with one bar per day or per week for years; real M15 starts only later (index and commodity files mostly 2017 or 2020, see section 5). Longest gaps are mostly the 2006 to 2012 placeholder years, e.g. NOKJPY and NOKSEK 2012-10-19 (4.9 years), Copper 2010-07-05, BTCUSD 2016-10-05.
- Zero-range bars (high = low): median share 0.0011; highest `SANUSD` 0.245, `ETHAUD` 0.080, `COMPUSD` 0.061 (thin crypto crosses), `EURHUF` 0.048.
- Tick volume present, never negative; all zero in the development period for 8 symbols (`ATMUSD`, `MANUSD`, `NERUSD`, `SANUSD`, `SHBUSD`, `TRXUSD`, `NAS100-PERP`, `US500-PERP`). Real volume non-zero for 101 symbols.
- `spread` column: never negative, but **not a usable cost series**: 19 symbols have spread 0 throughout; for 102 of the 121 symbols with bars before 2019 its median there is non-zero and it differs from the 2019 to 2022 median, which looks like the placeholder DT-003 found for M1 (not checked bar by bar); the median over the symbol medians is 30 points. Costs must come from the tick statistics, as in the cost map.
- 68 symbols (fx_exotic 29, crypto 21, duplicate_contract 9, commodity 7, fx_cross 1, fx_major_minor 1) have no M15 bar before 2022-12-01: only counts and times are inventoried, no price statistics.

### Missing symbols: 233 expected, 227 arrived

| symbol | group | track | n_total | n_presealed | n_sealed | dest_folder |
|---|---|---|---|---|---|---|
| HSTECH | index | none | 16742 | 0 | 16742 | 3_keep_local |
| US400 | index | none | 17548 | 0 | 17548 | 3_keep_local |
| TWN | index | none | 17693 | 0 | 17693 | 3_keep_local |
| USCUSD | crypto | none | 15750 | 0 | 15750 | 3_keep_local |
| SILVER-PERP | duplicate_contract | none | 15763 | 0 | 15763 | 3_keep_local |
| KR200-PERP | duplicate_contract | none | 12999 | 0 | 12999 | 3_keep_local |

All six have **no pre-sealed M15 bar at all** (`n_presealed` = 0, all bars from 2025-12-01). The exporter correctly wrote only a sealed file, and the collect script stages pre-sealed files only. Not an upload fault, and nothing to re-send. All six are track `none` in any case.

## 4. Consistency with H1

M15 aggregated to H1 on the server clock (bucket = time minus time mod 3,600; open of the first bar, highest high, lowest low, close of the last bar, summed tick volume) against the uploaded H1 bar of the same hour, from the first M15 hour to 2022-11-30. Sample: 19 `fx_major_minor`, 22 `index`, XAUUSD, XAGUSD, SpotBrent, SpotCrude, BTCUSD, ETHUSD, plus 10 drawn with `numpy.random.default_rng(20261213).choice` over the remaining 180 M15 symbols sorted by name: ADAUSD, AVAXUSD, EURGBP, EURILS, EURPLN, GBPNOK, NZDHUF, UKGILT-F, USDHUF, USTN10YR-F. "Agree" = difference below half the point size (identical price). Complete hours = 4 M15 bars in the hour; hours with fewer bars (session edges) were compared as well.
**Result: no disagreement anywhere.** 52 symbols compared: 3,070,553 complete hours, open, high, low and close identical in 3,070,553 of them (share 1.00000 for every symbol and every column); 254,123 partial hours, also all identical; tick volume (sum of the four M15 bars) equals the H1 tick volume in every compared hour. No H1 hour without M15 data and no M15 hour without an H1 bar in the overlap. Nothing was corrected. Sizes of disagreement: none to report.
Five drawn or fixed symbols have no M15 bar before 2022-12-01 and could not be compared in the development period (validation and later bars were deliberately not read): AUDCNH, EURILS, NZDHUF, UKGILT-F, USTN10YR-F. Caveat: perfect agreement means H1 and M15 come from the same terminal history and says nothing about their accuracy against another source.

Per symbol (`reports/m15_vs_h1.csv` has all columns):

| symbol | group | period | compared_hours | partial_hours_compared | share_o | share_h | share_l | share_c | share_all4 | share_all4_within_1pt | share_tickvol_equal | h1_without_m15 | m15_hours_without_h1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AUDCAD | fx_major_minor | 1993-04-27..2022-11-30 | 93957 | 6022 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| AUDCHF | fx_major_minor | 1993-05-14..2022-11-30 | 95976 | 3758 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| AUDJPY | fx_major_minor | 1993-05-17..2022-11-30 | 145580 | 2712 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| AUDNZD | fx_major_minor | 1993-04-05..2022-11-30 | 95944 | 3730 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| AUDUSD | fx_major_minor | 1993-04-27..2022-11-30 | 147143 | 2649 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| AUS200 | index | 1999-06-30..2022-11-30 | 14650 | 15712 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| BTCUSD | crypto | 2010-07-17..2022-11-30 | 36840 | 5418 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| CA60 | index | 2020-04-29..2022-11-30 | 3872 | 1307 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| CHINAH | index | 2020-11-20..2022-11-30 | 5708 | 1843 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| CN50 | index | 2016-02-25..2022-11-30 | 29274 | 6256 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| ETHUSD | crypto | 2018-06-29..2022-11-30 | 31469 | 209 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EURAUD | fx_major_minor | 2004-06-17..2022-11-30 | 113756 | 254 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EURNZD | fx_major_minor | 1999-01-05..2022-11-30 | 94035 | 2301 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EURUSD | fx_major_minor | 1971-01-04..2022-11-30 | 147770 | 7817 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EURX | index | 2020-02-19..2022-11-30 | 16976 | 188 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EUSTX50 | index | 2012-08-30..2022-11-30 | 28300 | 8559 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| FRA40 | index | 2008-04-01..2022-11-30 | 19786 | 9657 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| GBPAUD | fx_major_minor | 2007-08-21..2022-11-30 | 94353 | 71 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| GBPNZD | fx_major_minor | 2010-05-10..2022-11-30 | 74996 | 162 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| GBPUSD | fx_major_minor | 1993-05-12..2022-11-30 | 147339 | 2471 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| GER40 | index | 1999-06-30..2022-11-30 | 16442 | 14171 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| HK50 | index | 2008-01-07..2022-11-30 | 25316 | 12382 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| JPN225 | index | 2007-03-15..2022-11-30 | 32416 | 10764 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| JPYX | index | 2020-02-19..2022-11-30 | 16989 | 173 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| NAS100 | index | 2008-08-06..2022-11-30 | 31515 | 10561 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| NETH25 | index | 2020-11-04..2022-11-30 | 7032 | 429 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| NZDCAD | fx_major_minor | 2007-08-20..2022-11-30 | 93311 | 139 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| NZDCHF | fx_major_minor | 2007-08-21..2022-11-30 | 93776 | 148 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| NZDJPY | fx_major_minor | 2007-02-12..2022-11-30 | 97201 | 89 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| NZDUSD | fx_major_minor | 1994-02-01..2022-11-30 | 140767 | 2797 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| SCI25 | index | 2015-07-17..2022-11-30 | 14479 | 3932 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| SPA35 | index | 2008-03-11..2022-11-30 | 27010 | 9339 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| SWI20 | index | 2020-10-30..2022-11-30 | 6977 | 428 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| SpotBrent | commodity | 2017-08-28..2022-11-30 | 28301 | 106 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| SpotCrude | commodity | 2010-05-02..2022-11-30 | 32327 | 9363 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| UK100 | index | 2008-03-06..2022-11-30 | 32610 | 9917 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| US2000 | index | 2012-08-06..2022-11-30 | 31771 | 8929 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| US30 | index | 2008-08-07..2022-11-30 | 32799 | 10081 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| US500 | index | 1999-04-30..2022-11-30 | 15024 | 5450 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| USDCAD | fx_major_minor | 1993-04-28..2022-11-30 | 145662 | 4084 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| USDCHF | fx_major_minor | 1971-01-04..2022-11-30 | 147170 | 8205 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| USDJPY | fx_major_minor | 1971-01-04..2022-11-30 | 147594 | 7900 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| USDX | index | 2000-01-03..2022-11-30 | 29462 | 11803 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| VIX | index | 2020-03-03..2022-11-30 | 13356 | 2762 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| XAGUSD | commodity | 2007-01-01..2022-11-30 | 32260 | 10177 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| XAUUSD | commodity | 1998-04-22..2022-11-30 | 32242 | 12406 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| ADAUSD | crypto | 2021-06-12..2022-11-30 | 12252 | 35 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| AVAXUSD | crypto | 2022-02-05..2022-11-30 | 6983 | 23 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EURGBP | fx_cross | 1993-05-03..2022-11-30 | 145141 | 4605 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| EURPLN | fx_exotic | 2015-01-01..2022-11-30 | 47529 | 1284 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| GBPNOK | fx_exotic | 2015-01-01..2022-11-30 | 48384 | 344 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| USDHUF | fx_exotic | 2015-01-01..2022-11-30 | 48731 | 201 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |


## 5. History start for M15 (PROPOSAL for the lead, by analogy with D-034)

Rule: an instrument's M15 history starts at the first calendar year with **at least 4,000 M15 bars of which at least half of the steps between consecutive bars of that year are exactly 900 s**. Same construction as the H1 rule (steps counted inside the year). Implemented as `harness.first_good_year_m15` and applied by `load_unit(..., "M15")` unless `m15_history_rule=False`; it is a proposal, nothing else uses it. After the start year no later year fails the rule for any symbol. Start year per symbol: `reports/history_start_m15.csv`.

Discovery periods: long track before 2019-01-01, recent track before 2022-01-01; track `none` has no discovery data. Per group and track (`with discovery history` = start year before the discovery end):

| group | track | symbols_with_M15 | with_start_year | with_discovery_history | start_year_min | start_year_median | start_year_max | median_discovery_years | median_discovery_bars |
|---|---|---|---|---|---|---|---|---|---|
| commodity | long | 10 | 10 | 7 | 2017 | 2017 | 2017 | 2 | 39053 |
| commodity | none | 11 | 11 | 0 |  |  |  |  |  |
| commodity | recent | 12 | 12 | 12 | 2017 | 2017.5 | 2020 | 4.5 | 40123.5 |
| crypto | long | 6 | 6 | 1 | 2017 | 2017 | 2017 | 2 | 33360 |
| crypto | none | 40 | 37 | 0 |  |  |  |  |  |
| crypto | recent | 6 | 6 | 4 | 2018 | 2018 | 2020 | 4 | 91885.5 |
| duplicate_contract | long | 9 | 9 | 6 | 2017 | 2017 | 2017 | 2 | 39096.5 |
| duplicate_contract | none | 10 | 10 | 0 |  |  |  |  |  |
| duplicate_contract | recent | 8 | 8 | 8 | 2017 | 2017 | 2017 | 5 | 93153 |
| fx_cross | long | 10 | 10 | 10 | 1999 | 1999 | 2007 | 20 | 484481.5 |
| fx_cross | none | 1 | 1 | 0 |  |  |  |  |  |
| fx_exotic | long | 31 | 31 | 31 | 2006 | 2015 | 2017 | 4 | 98238 |
| fx_exotic | none | 31 | 30 | 0 |  |  |  |  |  |
| fx_exotic | recent | 1 | 1 | 1 | 2018 | 2018 | 2018 | 4 | 88870 |
| fx_major_minor | long | 18 | 18 | 18 | 1999 | 2005.5 | 2010 | 13.5 | 324588 |
| fx_major_minor | none | 1 | 1 | 0 |  |  |  |  |  |
| index | long | 14 | 14 | 10 | 2017 | 2017 | 2017 | 2 | 36059 |
| index | none | 3 | 3 | 0 |  |  |  |  |  |
| index | recent | 5 | 5 | 5 | 2017 | 2020 | 2020 | 2 | 46346 |


Reading: M15 depth is the broker's, not the export's. FX majors, minors and crosses (long track) have 9 to 20 discovery years (start 1999 to 2010; `fx_cross` 10 of 10, `fx_major_minor` 18 of 18 long-track). Indices, commodities, metals and crypto have real M15 only from 2017 (or 2020 for several indices such as US500, GER40, AUS200) or later: two years of discovery in the long track. Long-track index: 10 of 14 have M15 in discovery (2017 start). Crypto long track: 1 of 6. Exotic FX: all 31 long-track from 2006 to 2017.

## 6. Costs on M15 (PLAN section 5)

Round-trip cost = median tick spread of the symbol (weighted median over the weekday-hour buckets, identical to the phase-1 cost map; checked: equal for all 227) + published round-trip commission (points; unknown = 0, spread only, as in the universe table), divided by the median M15 bar range of the development period; affordable if at most 15%. By hour of day: median spread of that server hour over the weekdays, divided by the median range of M15 bars opening in that hour (hours with fewer than 30 bars give no value). Table: `reports/cost_map_m15.csv` (ratio per hour in `ratio_h00` to `ratio_h23`).

| group | yes | no | no_data |
|---|---|---|---|
| commodity | 1 | 25 | 7 |
| crypto | 5 | 26 | 21 |
| duplicate_contract | 4 | 14 | 9 |
| fx_cross | 5 | 5 | 1 |
| fx_exotic | 0 | 34 | 29 |
| fx_major_minor | 9 | 9 | 1 |
| index | 8 | 14 | 0 |
| all | 32 | 127 | 68 |


`no_data` = no M15 bar before 2022-12-01 (not evaluated; judging them would need validation-period bars). Affordable on M15 and with M15 history in discovery:

| track | group | symbols | start_year_min | start_year_max |
|---|---|---|---|---|
| long | commodity | 1 | 2017 | 2017 |
| long | duplicate_contract | 1 | 2017 | 2017 |
| long | fx_cross | 5 | 1999 | 1999 |
| long | fx_major_minor | 9 | 1999 | 2007 |
| long | index | 5 | 2017 | 2017 |
| recent | duplicate_contract | 1 | 2017 | 2017 |


Affordable M15 symbols by group:
- commodity: XAUUSD
- crypto: ATMUSD, ETCUSD, GLMRUSD, KSMUSD, SANUSD
- duplicate_contract: BRENTOIL-PERP, GER40-F, US500-PERP, WTOIL-PERP
- fx_cross: EURCHF, EURGBP, EURJPY, GBPCHF, GBPJPY
- fx_major_minor: AUDUSD, EURAUD, EURUSD, GBPAUD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY
- index: AUS200, FRA40, GER40, HK50, NAS100, US2000, US30, US500

All 32 are also affordable on H1. `fx_exotic` has none; every `fx_major_minor` or `fx_cross` affordable symbol is in the long track. Several affordable index symbols (US500, GER40, AUS200 and their copies) have M15 only from 2020, so their discovery data on M15 is empty (long track, discovery ends 2018). Number of the 24 server hours in which a symbol passes (median over the evaluated symbols of the group):

| group | median_affordable_hours_of_24 |
|---|---|
| commodity | 0 |
| crypto | 0 |
| duplicate_contract | 3 |
| fx_cross | 11.5 |
| fx_exotic | 0 |
| fx_major_minor | 9.5 |
| index | 0.5 |


A symbol that passes over all hours can still fail in rollover hours; the table gives the hours.

## 7. Loader changes

- `research/p3_search/harness.py`: `load_unit(file_name_or_symbol, "M15", repo=None, export=None, m15_history_rule=True)` reads `local/bars/M15` through `dataloader.load_bars(..., period="discovery")` (the unit's track cut, 2019-01-01 long, 2022-01-01 recent, track `none` raises, locked periods unchanged), takes a symbol or a file name, applies `first_good_year_m15` (constants `M15_MIN_BARS`, `M15_MIN_STEP_SHARE`, rule name in `df.attrs["history_rule"]`) and returns the same columns as H1. New helpers `first_good_year_m15`, `resolve_file_name`. The H1, H4 and D1 branches are untouched.
- `research/common/dataloader.py`: new `verify_against_manifest(repo, export, tf, file_name)` (size and SHA-256 against the manifest, `3_keep_local` for local files). `find_bars_file` already looked in `local/`, and `data_hash` already returns the SHA-256 of the manifest, which is `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0` (unchanged, see section 1); nothing else changed.
- Caution for the data hash: because the manifest is unchanged the hash does not show whether a run used M15 bars. The run record should name the timeframe. The 227 M15 files are covered by the manifest entries.
- Tests: `research/tests/test_data_m15.py` (11 tests: discovery cut for long and recent track, locked periods, sealed refusal, track `none`, history rule, symbol resolution, data hash and manifest verification, H1 unchanged, real-upload smoke test).

## 8. Proposed run-log entry

```
| 2026-12-03 | DATA | DT-006 | M15 bars from the owner, data repository commit `d790f89` (previous accepted `6b2db4b`): `mt5bot_export/local/bars/M15`, 227 files, 308 MB, 42,254,065 bars (the 233 core symbols less 6 whose M15 bars all lie in the sealed period), 3 more M15 files in `mt5bot_export_quicktest`. Manifest `manifest_sha256.tsv` unchanged (it already listed the M15 files under `3_keep_local`): SHA-256 `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`, so the data hash of D-034 and later runs is the same. | Integrity: 227 of 227 M15 files equal the manifest (size, SHA-256); 3,356 earlier small, H1 and D1 files re-hashed, 0 differences; git shows 230 added files and no change to any earlier file. Sealed check: latest bar 2025-11-30 23:45 server time, no bar at or after 2025-12-01 in any file. Inventory `reports/inventory_m15.csv`: 0 duplicate or out-of-order times; PAXGUSD and XAUTUSD hold hourly bars, not M15; early years of most non-FX files are daily or weekly placeholders (cf. I-015), real M15 from 2017 or 2020; spread column of the bars is not a cost series. Consistency: 52 symbols, 3,070,553 complete hours, M15 aggregated to H1 equals the H1 file in all four prices and in tick volume for every hour. History-start rule for M15 (4,000 bars, half at 900 s) proposed, not yet adopted. Costs: 32 of 227 symbols are within 15% of the median M15 range, 127 are not, 68 cannot be judged on development data; `reports/cost_map_m15.csv`. Loader: `load_unit(.., "M15")` in `research/p3_search/harness.py`, `verify_against_manifest` in the dataloader; tests `research/tests/test_data_m15.py`. Report `reports/data_m15_report.md`. |
```
