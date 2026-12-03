# M15 inventory (short)

Source: `mt5bot_export/local/bars/M15` (data repository commit d790f89), 227 files; full per-symbol table in `reports/inventory_m15.csv`, per year in `reports/inventory_m15_by_year.csv`. Times are server time. Counts, gaps and the 900 s share use every pre-sealed bar; zero-range, volume and spread columns use bars before 2022-12-01 only (the 68 symbols whose M15 history starts later have no values there).

## Totals

- bars: 42,254,065; first bar 1971-01-04 01:00:00; last bar 2025-11-30 23:45:00
- duplicate or out-of-order times: 0 symbols (the reader refuses such files; none refused)
- pre-sealed bar counts equal the export's own inventory (`inventory_bars.tsv`, n_presealed) for 227 of 227 files
- share of bars exactly 900 s after the previous bar (whole file; weekends and session breaks count against it): median 0.9890, minimum 0.0000 (PAXGUSD)
- 10 symbols with share_900 below 0.90: BTCAUD 0.885, BTCEUR 0.770, COMPUSD 0.870, ETHEUR 0.772, ETHGBP 0.774, PAXGUSD 0.000, XAUTUSD 0.000, GER40-F 0.877, AUS200 0.861, GER40 0.877
- zero-range bars: median share 0.0011, maximum 0.2455 (SANUSD)
- tick volume: negative values 0; symbols with all-zero tick volume in the development period: 8
- spread field: negative values 0; symbols with spread always 0: 19; median of the symbol medians 30.0 points

## By group and track

| group | track | symbols | bars | median_share_900 | first_bar_min |
|---|---|---|---|---|---|
| commodity | long | 10 | 1800999 | 0.9460 | 1998-04-22 00:00:00 |
| commodity | none | 11 | 596981 | 0.9860 | 2021-06-03 15:45:00 |
| commodity | recent | 12 | 1489004 | 0.9833 | 2017-07-14 01:30:00 |
| crypto | long | 6 | 753251 | 0.8293 | 2010-07-17 10:00:00 |
| crypto | none | 40 | 3063736 | 0.9985 | 2020-07-15 00:00:00 |
| crypto | recent | 6 | 1058427 | 0.9942 | 2016-07-24 00:00:00 |
| duplicate_contract | long | 9 | 1689730 | 0.9391 | 1998-04-22 00:00:00 |
| duplicate_contract | none | 10 | 461638 | 0.9837 | 2020-10-30 20:15:00 |
| duplicate_contract | recent | 8 | 1395229 | 0.9877 | 2017-08-25 00:45:00 |
| fx_cross | long | 10 | 5809074 | 0.9949 | 1992-02-19 01:00:00 |
| fx_cross | none | 1 | 14823 | 0.9897 | 2025-04-22 00:30:00 |
| fx_exotic | long | 31 | 9080481 | 0.9914 | 1998-04-15 01:00:00 |
| fx_exotic | none | 31 | 1676181 | 0.9978 | 2022-11-07 16:30:00 |
| fx_exotic | recent | 1 | 183176 | 0.9931 | 2018-05-25 03:30:00 |
| fx_major_minor | long | 18 | 9875533 | 0.9940 | 1971-01-04 01:00:00 |
| fx_major_minor | none | 1 | 15262 | 0.9980 | 2025-04-22 00:30:00 |
| index | long | 14 | 2446324 | 0.9418 | 1999-04-30 17:00:00 |
| index | none | 3 | 211112 | 0.9817 | 2020-10-30 20:15:00 |
| index | recent | 5 | 633104 | 0.9626 | 2016-02-25 00:00:00 |


## Missing core symbols (233 expected, 227 arrived)

| symbol | group | track | n_total | n_presealed | n_sealed | dest_folder |
|---|---|---|---|---|---|---|
| HSTECH | index | none | 16742 | 0 | 16742 | 3_keep_local |
| US400 | index | none | 17548 | 0 | 17548 | 3_keep_local |
| TWN | index | none | 17693 | 0 | 17693 | 3_keep_local |
| USCUSD | crypto | none | 15750 | 0 | 15750 | 3_keep_local |
| SILVER-PERP | duplicate_contract | none | 15763 | 0 | 15763 | 3_keep_local |
| KR200-PERP | duplicate_contract | none | 12999 | 0 | 12999 | 3_keep_local |

All 6 have M15 bars only from 2025-12-01 on (n_presealed = 0): the exporter wrote no pre-sealed file, so nothing was staged for upload (the collect script copies pre-sealed files only). They are in the manifest's sealed section, not in `3_keep_local`. Not an upload failure.
