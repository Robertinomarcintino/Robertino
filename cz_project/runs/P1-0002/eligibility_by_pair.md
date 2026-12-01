# Eligibility by pair x asset class

Counts of series (series x pair). Each excluded series is counted under its FIRST failing rule (order: span, entry bars, signal bars, data quality, empty window). Source: splits.parquet.

## 1W-1D (track D) -- eligible 7817 / 15669

| asset class | eligible | excluded | entry_bars<1000 | span<15mo |
|---|---|---|---|---|
| us/nasdaq etfs | 314 | 694 | 560 | 134 |
| us/nasdaq stocks | 1838 | 2801 | 1631 | 1170 |
| us/nyse etfs | 1433 | 1489 | 1024 | 465 |
| us/nyse stocks | 1987 | 2500 | 1203 | 1297 |
| us/nysemkt etfs | 0 | 2 | 0 | 2 |
| us/nysemkt stocks | 169 | 150 | 101 | 49 |
| world/cryptocurrencies | 180 | 216 | 1 | 215 |
| world/currencies | 1822 | 0 | 0 | 0 |
| world/indices | 59 | 0 | 0 | 0 |
| world/indices cfds | 15 | 0 | 0 | 0 |

## 1D-1H (track H) -- eligible 10719 / 15422

| asset class | eligible | excluded | entry_bars<1000 | span<15mo |
|---|---|---|---|---|
| us/nasdaq etfs | 678 | 330 | 196 | 134 |
| us/nasdaq stocks | 3117 | 1518 | 351 | 1167 |
| us/nyse etfs | 2118 | 816 | 351 | 465 |
| us/nyse stocks | 2843 | 1642 | 336 | 1306 |
| us/nysemkt etfs | 0 | 2 | 0 | 2 |
| us/nysemkt stocks | 243 | 78 | 30 | 48 |
| world/cryptocurrencies | 181 | 215 | 0 | 215 |
| world/currencies | 1480 | 90 | 26 | 64 |
| world/indices | 56 | 0 | 0 | 0 |
| world/indices cfds | 3 | 12 | 0 | 12 |

## 4H-1H (track H) -- eligible 10719 / 15422

| asset class | eligible | excluded | entry_bars<1000 | span<15mo |
|---|---|---|---|---|
| us/nasdaq etfs | 678 | 330 | 196 | 134 |
| us/nasdaq stocks | 3117 | 1518 | 351 | 1167 |
| us/nyse etfs | 2118 | 816 | 351 | 465 |
| us/nyse stocks | 2843 | 1642 | 336 | 1306 |
| us/nysemkt etfs | 0 | 2 | 0 | 2 |
| us/nysemkt stocks | 243 | 78 | 30 | 48 |
| world/cryptocurrencies | 181 | 215 | 0 | 215 |
| world/currencies | 1480 | 90 | 26 | 64 |
| world/indices | 56 | 0 | 0 | 0 |
| world/indices cfds | 3 | 12 | 0 | 12 |

## 1D-4H (track H) -- eligible 1188 / 15422

| asset class | eligible | excluded | entry_bars<1000 | span<15mo |
|---|---|---|---|---|
| us/nasdaq etfs | 0 | 1008 | 874 | 134 |
| us/nasdaq stocks | 0 | 4635 | 3467 | 1168 |
| us/nyse etfs | 0 | 2934 | 2469 | 465 |
| us/nyse stocks | 0 | 4485 | 3179 | 1306 |
| us/nysemkt etfs | 0 | 2 | 0 | 2 |
| us/nysemkt stocks | 0 | 321 | 273 | 48 |
| world/cryptocurrencies | 181 | 215 | 0 | 215 |
| world/currencies | 990 | 580 | 516 | 64 |
| world/indices | 16 | 40 | 40 | 0 |
| world/indices cfds | 1 | 14 | 2 | 12 |

## 1D-15m (track M) -- eligible 178 / 15419

| asset class | eligible | excluded | entry_bars<3000 | signal_bars<120 |
|---|---|---|---|---|
| us/nasdaq etfs | 0 | 1008 | 1008 | 0 |
| us/nasdaq stocks | 0 | 4637 | 4637 | 0 |
| us/nyse etfs | 0 | 2934 | 2934 | 0 |
| us/nyse stocks | 0 | 4482 | 4482 | 0 |
| us/nysemkt etfs | 0 | 2 | 2 | 0 |
| us/nysemkt stocks | 0 | 321 | 321 | 0 |
| world/cryptocurrencies | 178 | 218 | 218 | 0 |
| world/currencies | 0 | 1568 | 588 | 980 |
| world/indices | 0 | 56 | 38 | 18 |
| world/indices cfds | 0 | 15 | 1 | 14 |

## 4H-15m (track M) -- eligible 1190 / 15419

| asset class | eligible | excluded | entry_bars<3000 |
|---|---|---|---|
| us/nasdaq etfs | 0 | 1008 | 1008 |
| us/nasdaq stocks | 0 | 4637 | 4637 |
| us/nyse etfs | 0 | 2934 | 2934 |
| us/nyse stocks | 0 | 4482 | 4482 |
| us/nysemkt etfs | 0 | 2 | 2 |
| us/nysemkt stocks | 0 | 321 | 321 |
| world/cryptocurrencies | 178 | 218 | 218 |
| world/currencies | 980 | 588 | 588 |
| world/indices | 18 | 38 | 38 |
| world/indices cfds | 14 | 1 | 1 |

## 1H-15m (track M) -- eligible 1190 / 15419

| asset class | eligible | excluded | entry_bars<3000 |
|---|---|---|---|
| us/nasdaq etfs | 0 | 1008 | 1008 |
| us/nasdaq stocks | 0 | 4637 | 4637 |
| us/nyse etfs | 0 | 2934 | 2934 |
| us/nyse stocks | 0 | 4482 | 4482 |
| us/nysemkt etfs | 0 | 2 | 2 |
| us/nysemkt stocks | 0 | 321 | 321 |
| world/cryptocurrencies | 178 | 218 | 218 |
| world/currencies | 980 | 588 | 588 |
| world/indices | 18 | 38 | 38 |
| world/indices cfds | 14 | 1 | 1 |

## 1H-5m (track M) -- eligible 8633 / 15419

| asset class | eligible | excluded | entry_bars<3000 |
|---|---|---|---|
| us/nasdaq etfs | 388 | 620 | 620 |
| us/nasdaq stocks | 2536 | 2101 | 2101 |
| us/nyse etfs | 1155 | 1779 | 1779 |
| us/nyse stocks | 2452 | 2030 | 2030 |
| us/nysemkt etfs | 0 | 2 | 2 |
| us/nysemkt stocks | 178 | 143 | 143 |
| world/cryptocurrencies | 372 | 24 | 24 |
| world/currencies | 1482 | 86 | 86 |
| world/indices | 55 | 1 | 1 |
| world/indices cfds | 15 | 0 | 0 |

## 15m-5m (track M) -- eligible 8633 / 15419

| asset class | eligible | excluded | entry_bars<3000 |
|---|---|---|---|
| us/nasdaq etfs | 388 | 620 | 620 |
| us/nasdaq stocks | 2536 | 2101 | 2101 |
| us/nyse etfs | 1155 | 1779 | 1779 |
| us/nyse stocks | 2452 | 2030 | 2030 |
| us/nysemkt etfs | 0 | 2 | 2 |
| us/nysemkt stocks | 178 | 143 | 143 |
| world/cryptocurrencies | 372 | 24 | 24 |
| world/currencies | 1482 | 86 | 86 |
| world/indices | 55 | 1 | 1 |
| world/indices cfds | 15 | 0 | 0 |
