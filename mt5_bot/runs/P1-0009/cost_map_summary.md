**SPREAD ONLY: commission is not yet measured (open issue I-002), so `commission_points` is empty and every cost ratio is `spread_only`. The affordable counts below are an upper bound.** Rebuild with `--commission commission.csv` (symbol, round_trip_commission_points) once measured.

# Cost map summary - mt5bot_export

- run ID: P1-0009
- data hash: 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0
- date range: bars 1971-01-04 .. 2022-11-30 (development only); spreads: all exported ticks (spread statistics carry no prices)
- cost model: cm-mt5-0.1; not_affordable when cost ratio > 0.15 (PLAN s.5)

Definitions: spread = tick spread in points (ask - bid) / point; per-symbol median = weighted median of the 168 weekday-hour bucket medians weighted by observed days (time proxy; the exporter keeps quantiles per bucket, not overall); bar range = median (high - low) / point over development bars; M30 from M15 and H4 from H1 by resampling real bars aligned on the raw time axis.

## Symbols by top_group and timeframe

| top_group | tf | affordable | not_affordable | no_data |
|---|---|---|---|---|
| Retail | H1 | 434 | 934 | 352 |
| Retail | H4 | 747 | 621 | 352 |
| Retail | D1 | 997 | 369 | 354 |


## All symbols

| tf | affordable | no_data | not_affordable |
|---|---|---|---|
| D1 | 997 | 354 | 369 |
| H1 | 434 | 352 | 934 |
| H4 | 747 | 352 | 621 |


## Spread change, M1-bar spread (median, points): up to 2022 vs 2023 onward

| symbol | m1_spread_median_to_2022 | m1_spread_median_2023_on | ratio |
|---|---|---|---|
| ADAUSD | 40 | 40 | 1 |
| ATMUSD | 0 | 0 |  |
| AUDCAD | 18 | 6 | 0.33 |
| AUDCHF | 32 | 6 | 0.19 |
| AUDJPY | 27 | 5 | 0.19 |
| AUDNZD | 23 | 11 | 0.48 |
| AUDSGD | 23 | 18 | 0.78 |
| AUDUSD | 30 | 0 | 0 |
| AUS200 | 38 | 18 | 0.47 |
| AVAXUSD | 39 | 53 | 1.36 |
| BCHUSD | 348 | 114 | 0.33 |
| BNBUSD | 54 | 112 | 2.07 |
| BRENTOIL-PERP | 40 | 25 | 0.62 |
| BTCAUD | 0 | 5000 | inf |
| BTCEUR | 0 | 5000 | inf |
| BTCGBP | 0 | 5000 | inf |
| BTCUSD | 1500 | 2290 | 1.53 |
| CA60 | 64 | 80 | 1.25 |
| CADCHF | 42 | 9 | 0.21 |
| CADJPY | 24 | 7 | 0.29 |
| CHFJPY | 30 | 9 | 0.30 |
| CHFSGD | 16 | 16 | 1 |
| CHINAH | 1560 | 1200 | 0.77 |
| CN50 | 120 | 100 | 0.83 |
| COMPUSD | 0 | 231 | inf |
| Cattle | 120 | 80 | 0.67 |
| Cocoa | 50 | 90 | 1.80 |
| Coffee | 30 | 30 | 1 |
| Copper | 26 | 22 | 0.85 |
| Corn | 132 | 132 | 1 |
| Cotton | 160 | 150 | 0.94 |
| DOGEUSD | 106 | 113 | 1.07 |
| DOTUSD | 30 | 30 | 1 |
| ETCUSD | 0 | 126 | inf |
| ETHAUD | 0 | 910 | inf |
| ETHEUR | 0 | 530 | inf |
| ETHGBP | 0 | 530 | inf |
| ETHUSD | 402 | 300 | 0.75 |
| EURAUD | 35 | 5 | 0.14 |
| EURCAD | 25 | 11 | 0.44 |
| EURCHF | 30 | 5 | 0.17 |
| EURCZK | 990 | 756 | 0.76 |
| EURGBP | 20 | 2 | 0.10 |
| EURHUF | 193 | 310 | 1.61 |
| EURJPY | 26 | 7 | 0.27 |
| EURMXN | 671 | 576 | 0.86 |
| EURNOK | 378 | 416 | 1.10 |
| EURNZD | 81 | 13 | 0.16 |
| EURPLN | 216 | 210 | 0.97 |
| EURSEK | 356 | 477 | 1.34 |
| EURSGD | 16 | 18 | 1.12 |
| EURTRY | 211 | 4293 | 20.35 |
| EURUSD | 20 | 0 | 0 |
| EURX | 20 | 10 | 0.50 |
| EURZAR | 740 | 828 | 1.12 |
| EUSTX50 | 20 | 16 | 0.80 |
| EUSTX50-F | 20 | 40 | 2 |
| FRA40 | 10 | 10 | 1 |
| FRA40-F | 10 | 30 | 3 |
| GBPAUD | 41 | 11 | 0.27 |
| GBPCAD | 50 | 9 | 0.18 |
| GBPCHF | 70 | 10 | 0.14 |
| GBPJPY | 70 | 7 | 0.10 |
| GBPMXN | 739 | 903 | 1.22 |
| GBPNOK | 420 | 603 | 1.44 |
| GBPNZD | 49 | 17 | 0.35 |
| GBPSEK | 560 | 564 | 1.01 |
| GBPSGD | 103 | 23 | 0.22 |
| GBPTRY | 516 | 5000 | 9.69 |
| GBPUSD | 20 | 0 | 0 |
| GER40 | 20 | 15 | 0.75 |
| GER40-F | 20 | 30 | 1.50 |
| GLMRUSD | 0 | 599 | inf |
| GOLD-PERP | 8 | 11 | 1.38 |
| Gasoline | 135 | 30 | 0.22 |
| HK50 | 50 | 50 | 1 |
| HK50-F | 80 | 100 | 1.25 |
| JPN225 | 70 | 70 | 1 |
| JPN225-F | 80 | 160 | 2 |
| JPYX | 10 | 10 | 1 |
| KSMUSD | 0 | 274 | inf |
| LDSugar | 12 | 8 | 0.67 |
| LINKUSD | 24 | 35 | 1.46 |
| LTCUSD | 304 | 31 | 0.10 |
| Lead | 0 | 3450 | inf |
| MANUSD | 0 | 0 |  |
| NAS100 | 10 | 15 | 1.50 |
| NAS100-F | 1 | 30 | 30 |
| NAS100-PERP | 0 | 0 |  |
| NERUSD | 0 | 0 |  |
| NETH25 | 20 | 30 | 1.50 |
| NOKJPY | 17 | 25 | 1.47 |
| NOKSEK | 89 | 119 | 1.34 |
| NZDCAD | 18 | 15 | 0.83 |
| NZDCHF | 13 | 9 | 0.69 |
| NZDJPY | 21 | 8 | 0.38 |
| NZDUSD | 28 | 2 | 0.07 |
| NatGas | 70 | 5 | 0.07 |
| SANUSD | 0 | 0 |  |
| SCI25 | 11 | 3 | 0.27 |
| SEKJPY | 62 | 69 | 1.11 |
| SGDJPY | 24 | 12 | 0.50 |
| SHBUSD | 0 | 0 |  |
| SOLUSD | 24 | 37 | 1.54 |
| SPA35 | 50 | 50 | 1 |
| SWI20 | 360 | 380 | 1.06 |
| SWI20-F | 360 | 80 | 0.22 |
| Soybeans | 14 | 14 | 1 |
| SpotBrent | 40 | 30 | 0.75 |
| SpotCrude | 50 | 25 | 0.50 |
| Sugar | 42 | 40 | 0.95 |
| TRXUSD | 0 | 0 |  |
| UK100 | 13 | 18 | 1.38 |
| UK100-F | 20 | 30 | 1.50 |
| UNIUSD | 70 | 76 | 1.09 |
| US2000 | 3 | 3 | 1 |
| US30 | 30 | 26 | 0.87 |
| US30-F | 30 | 50 | 1.67 |
| US500 | 6 | 4 | 0.67 |
| US500-F | 1 | 10 | 10 |
| US500-PERP | 0 | 0 |  |
| USDCAD | 25 | 2 | 0.08 |
| USDCHF | 24 | 1 | 0.04 |
| USDCLP | 5000 | 65 | 0.01 |
| USDCNH | 60 | 67 | 1.12 |
| USDCOP | 5000 | 575 | 0.12 |
| USDCZK | 690 | 950 | 1.38 |
| USDHUF | 159 | 293 | 1.84 |
| USDJPY | 20 | 0 | 0 |
| USDMXN | 232 | 313 | 1.35 |
| USDNOK | 160 | 381 | 2.38 |
| USDPLN | 216 | 333 | 1.54 |
| USDSEK | 272 | 362 | 1.33 |
| USDSGD | 10 | 15 | 1.50 |
| USDTHB | 540 | 976 | 1.81 |
| USDTRY | 134 | 2324 | 17.34 |
| USDTWD | 26 | 27 | 1.04 |
| USDX | 40 | 50 | 1.25 |
| USDX-F | 40 | 30 | 0.75 |
| USDZAR | 380 | 407 | 1.07 |
| VIX | 16 | 16 | 1 |
| WTOIL-PERP | 50 | 25 | 0.50 |
| Wheat | 8 | 8 | 1 |
| XAGAUD | 22 | 24 | 1.09 |
| XAGEUR | 15 | 17 | 1.13 |
| XAGUSD | 10 | 18 | 1.80 |
| XAGUSD-F | 10 | 30 | 3 |
| XAUAUD | 30 | 46 | 1.53 |
| XAUCHF | 34 | 26 | 0.76 |
| XAUEUR | 13 | 20 | 1.54 |
| XAUGBP | 36 | 28 | 0.78 |
| XAUJPY | 39 | 70 | 1.79 |
| XAUUSD | 8 | 12 | 1.50 |
| XAUUSD-F | 7 | 50 | 7.14 |
| XLMUSD | 12 | 16 | 1.33 |
| XPDUSD | 1266 | 457 | 0.36 |
| XPTUSD | 170 | 250 | 1.47 |
| XRPUSD | 23 | 26 | 1.13 |
| XTZUSD | 41 | 44 | 1.07 |
| ZARJPY | 10 | 15 | 1.50 |


---
run P1-0009 | data 8c1cdac9326c644a | bars: 1971-01-04 .. 2022-11-30 (development); spreads: all ticks exported | cost model cm-mt5-0.1 | 2026-12-03
