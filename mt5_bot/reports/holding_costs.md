# Holding-cost sheet

Run P1-0014, data hash `8c1cdac9326c644a`, cost model `cm-mt5-0.1`. Full table for 1,323 symbols:
`research/p1_data_inventory/tables/holding_costs.csv`.

How to read it. All figures are in percent of the position value. A positive number is a cost;
a negative number under "short" or "long" means that side is *paid* to hold. "Break-even move" is
how far the price must go in your favour to cover entry, exit and financing. On your margin the
same number is multiplied by the leverage: 0.05% at 1:30 is 1.5% of the money you put up.

Limits of these numbers: financing rates are today's rates on the demo account; commission is the
published rate (none established for metals and crypto, so those are spread only); prices are
from 2022-11-30, the last date the research may read. Where financing is quoted in points (currencies,
metals, softs) and the price has risen a lot since 2022, the percentage here is overstated.
"Typical move" is the median absolute price change over that time in the development data.

## Currencies

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| EURUSD | 1:30 | 0.007 | +0.05 / -0.01 | +0.01 / +0.05 / +0.21 | 0.30 / 0.78 / 1.74 | +12% / -2% | ok both sides |
| GBPUSD | 1:30 | 0.007 | +0.01 / +0.01 | +0.01 / +0.02 / +0.07 | 0.28 / 0.72 / 1.44 | +5% / +5% | ok both sides |
| USDJPY | 1:30 | 0.008 | -0.02 / +0.08 | +0.01 / -0.01 / -0.06 | 0.28 / 0.73 / 1.66 | -4% / +22% | ok one side only |
| AUDUSD | 1:20 | 0.012 | -0.00 / +0.03 | +0.01 / +0.01 / +0.01 | 0.36 / 0.89 / 1.90 | +0% / +7% | ok both sides |
| USDCAD | 1:30 | 0.008 | -0.02 / +0.05 | +0.01 / -0.01 / -0.06 | 0.24 / 0.60 / 1.23 | -5% / +18% | ok one side only |
| USDCHF | 1:30 | 0.009 | -0.04 / +0.08 | +0.00 / -0.03 / -0.16 | 0.33 / 0.86 / 1.85 | -8% / +20% | ok one side only |
| NZDUSD | 1:20 | 0.014 | +0.03 / -0.01 | +0.02 / +0.05 / +0.16 | 0.39 / 0.92 / 1.99 | +8% / -1% | ok both sides |
| EURGBP | 1:30 | 0.008 | +0.04 / -0.01 | +0.01 / +0.05 / +0.19 | 0.26 / 0.63 / 1.25 | +15% / -3% | ok one side only |
| EURJPY | 1:30 | 0.012 | +0.02 / +0.05 | +0.01 / +0.03 / +0.09 | 0.33 / 0.87 / 1.75 | +5% / +13% | ok both sides |
| GBPJPY | 1:30 | 0.011 | -0.00 / +0.09 | +0.01 / +0.01 / -0.00 | 0.36 / 0.92 / 1.97 | -0% / +20% | ok one side only |
| AUDNZD | 1:20 | 0.018 | -0.02 / +0.07 | +0.01 / -0.01 / -0.08 | 0.25 / 0.61 / 1.34 | -6% / +23% | ok one side only |

## Indices

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| US500 | 1:20 | 0.010 | +0.13 / -0.03 | +0.03 / +0.13 / +0.55 | 0.55 / 1.31 / 2.79 | +20% / -4% | ok one side only |
| NAS100 | 1:20 | 0.008 | +0.13 / -0.03 | +0.03 / +0.13 / +0.54 | 0.60 / 1.55 / 3.62 | +15% / -3% | ok one side only |
| US30 | 1:20 | 0.006 | +0.13 / -0.03 | +0.02 / +0.13 / +0.54 | 0.46 / 1.16 / 2.67 | +20% / -4% | ok one side only |
| GER40 | 1:20 | 0.006 | +0.10 / +0.00 | +0.02 / +0.10 / +0.42 | 0.72 / 1.74 / 3.78 | +11% / +0% | ok both sides |
| UK100 | 1:20 | 0.024 | +0.13 / -0.03 | +0.04 / +0.15 / +0.56 | 0.54 / 1.20 / 2.57 | +22% / -4% | ok one side only |
| JPN225 | 1:20 | 0.025 | +0.07 / +0.02 | +0.03 / +0.10 / +0.34 | 0.74 / 1.72 / 3.69 | +9% / +4% | ok both sides |
| AUS200 | 1:20 | 0.015 | +0.14 / -0.04 | +0.04 / +0.16 / +0.62 | 0.55 / 1.30 / 2.72 | +23% / -6% | ok one side only |

## Metals

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| XAUUSD | 1:20 | 0.006 | +0.28 / -0.10 | +0.05 / +0.28 / +1.19 | 0.51 / 1.32 / 2.79 | +43% / -15% | ok one side only |
| XAGUSD | 1:10 | 0.135 | +0.34 / -0.06 | +0.18 / +0.47 / +1.58 | 0.88 / 2.27 / 5.25 | +30% / -2% | ok one side only |
| Copper | 1:10 | 0.079 | +0.19 / -0.04 | +0.11 / +0.27 / +0.91 | 0.85 / 1.95 / 4.04 | +22% / -2% | ok one side only |
| XPTUSD | 1:10 | 0.280 | +0.09 / +0.15 | +0.29 / +0.37 / +0.67 | 0.78 / 1.81 / 4.21 | +16% / +22% | too costly |

## Energy

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| SpotCrude | 1:10 | 0.030 | -0.31 / +0.38 | -0.02 / -0.28 / -1.32 | 1.11 / 2.54 / 5.92 | -22% / +28% | ok one side only |
| SpotBrent | 1:10 | 0.037 | -0.64 / +0.72 | -0.05 / -0.60 / -2.71 | 1.17 / 2.68 / 6.69 | -40% / +47% | ok one side only |
| NatGas | 1:10 | 0.061 | +1.42 / -1.22 | +0.26 / +1.49 / +6.17 | 1.67 / 3.74 / 9.12 | +68% / -57% | ok one side only |

## Soft commodities

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| Cocoa | 1:10 | 0.281 | +0.27 / -0.06 | +0.32 / +0.55 / +1.45 | 1.07 / 2.36 / 4.50 | +32% / +0% | ok one side only |
| Coffee | 1:10 | 0.283 | -0.19 / +0.36 | +0.26 / +0.09 / -0.55 | 1.18 / 2.60 / 5.48 | -10% / +33% | ok one side only |
| Sugar | 1:10 | 0.205 | +0.24 / -0.19 | +0.24 / +0.44 / +1.23 | 1.03 / 2.26 / 4.58 | +27% / -14% | ok one side only |
| Cotton | 1:10 | 0.178 | +0.18 / -0.08 | +0.20 / +0.36 / +0.96 | 0.84 / 1.97 / 5.06 | +19% / -3% | ok one side only |
| Wheat | 1:10 | 0.101 | +0.14 / -0.06 | +0.12 / +0.24 / +0.68 | 1.08 / 2.46 / 4.67 | +15% / -3% | ok both sides |
| Soybeans | 1:10 | 0.082 | +0.04 / +0.04 | +0.09 / +0.13 / +0.27 | 0.72 / 1.77 / 3.68 | +7% / +7% | ok both sides |

## Crypto

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| BTCUSD | 1:2 | 0.088 | +0.27 / -0.04 | +0.13 / +0.36 / +1.25 | 1.65 / 4.93 / 13.07 | +10% / -1% | ok both sides |
| ETHUSD | 1:2 | 0.154 | +0.16 / +0.02 | +0.18 / +0.31 / +0.82 | 2.50 / 6.95 / 18.01 | +5% / +1% | ok both sides |

## Shares

| Instrument | Leverage | In + out | Financing per week, long / short | Break-even move, long: 1 day / 1 week / 1 month | Typical move: 1 day / 1 week / 1 month | Month: cost as share of typical move, long / short | Verdict for a month |
|---|---|---|---|---|---|---|---|
| AAPL.US | 1:5 | 0.081 | +0.13 / -0.03 | +0.10 / +0.21 / +0.62 | 0.99 / 2.57 / 6.08 | +10% / -0% | ok both sides |
| NFLX.US | 1:5 | 0.196 | +0.13 / -0.03 | +0.21 / +0.32 / +0.73 | 1.40 / 3.51 / 8.64 | +8% / +1% | ok both sides |
| NKE.US | 1:5 | 0.057 | +0.13 / -0.03 | +0.08 / +0.18 / +0.59 | 0.98 / 2.28 / 5.25 | +11% / -1% | ok both sides |
| PYPL.US | 1:5 | 0.127 | +0.13 / -0.03 | +0.15 / +0.25 / +0.66 | 1.18 / 2.79 / 6.04 | +11% / +0% | ok both sides |
| SAPd.DE | 1:5 | 0.257 | +0.10 / +0.00 | +0.27 / +0.35 / +0.67 | 0.90 / 2.10 / 4.63 | +14% / +6% | ok both sides |
| BARC.GB | 1:5 | 0.386 | +0.13 / -0.03 | +0.40 / +0.51 / +0.93 | 1.22 / 2.91 / 6.19 | +15% / +4% | ok both sides |
| BHP.AU | 1:5 | 0.162 | +0.14 / -0.04 | +0.18 / +0.30 / +0.77 | 1.20 / 2.76 / 6.49 | +12% / +0% | ok both sides |

## What the sheet says

- Entry and exit are cheap almost everywhere compared with a week's move. For anything held longer
  than a few days, **financing is the main cost**, and it depends on the side.
- Verdict rule (same 15% limit as the cost map): a side is "ok" when its total cost for the month
  is at most 15% of the typical monthly move.
- Soft commodities cost 0.2–0.3% to get in and out, which is large against one hour and small
  against a multi-week trend. They are instruments for long holds, entered with care.
- Natural gas has by far the highest financing: about 1.4% per week on the long side.
