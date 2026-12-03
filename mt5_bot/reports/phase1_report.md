# Phase 1 report — data and cost map

Date 2026-12-03. Export `mt5bot_export` (script 1.1.1), data repository commit `976be29`,
data hash `8c1cdac9326c644a` (SHA-256 of the manifest). Runs: acceptance P1-0007 (PASS),
inventory P1-0008, cost map P1-0009, summary by class P1-0010. Cost model `cm-mt5-0.1`.
Price-based figures use development bars only (to 2022-11-30). **Commission is from published
rates, not yet measured on the account.**

## 1. What was received

| Item | Value |
|---|---|
| Export run time on the owner's Mac | about 10 hours (2026-12-02 19:39 → 2026-12-03 05:48) |
| Symbols on the server | 1,724 |
| Bar units exported | 4,137 of 4,141 (4 failed, see §5) |
| Files in the repository | 3,357 (249 MB): H1 and D1 for every symbol |
| Kept on the owner's Mac | M15 and M5 for 233 core symbols; the sealed period from 2025-12-01 |
| Account | demo, server PepperstoneUK-Demo (Pepperstone Limited), USD, leverage 1:30, hedging, stop-out 50% |
| Server clock | GMT+2 at export time |

## 2. History depth (H1)

| Asset class | Symbols | Typical first year | Earliest | With ≥ 36 months before 2019 (usable for discovery) |
|---|---|---|---|---|
| Stocks | 1,379 | 2020 | 1990 | 93 |
| ETFs | 95 | 2020 | 1996 | 11 |
| Forex | 94 | 2013 | 1971 | 59 |
| Cryptocurrencies | 53 | 2021–2022 | 2010 | 6 |
| Commodities | 33 | 2017 | 1998 | 10 |
| Indices | 25 | 2010 | 1999 | 14 |
| Perp CFDs | 23 | 2008 | 1998 | 4 |
| Forwards | 22 | 2017 | 1998 | 5 |

Major currency pairs have intraday bars from 1999 (about 10 million one-minute bars each) and
one bar per day before that. Most share CFDs only start in 2020.

Short-history rule of `PLAN.md` §4: 112 of 233 core instruments have fewer than 36 months of
development data (48.1%), below the 50% trigger, so the validation period stays 36 months on every
timeframe.

## 3. Costs (spread plus published commission)

Rule (`PLAN.md` §5): not affordable when the round-trip cost exceeds 15% of the median bar range.
Runs P1-0011 (commission table), P1-0012 (cost map), P1-0013 (summary).

Commission is taken from Pepperstone's **published** Razor rates (owner instruction O-009), not yet
measured on the account: forex 3.50 USD per lot per side; US shares and ETFs 0.02 USD per share per
side; UK and German shares 0.10% per side; Australian shares 0.07% per side; indices, energies,
softs and forwards spread-only. Not established and therefore still spread-only here: metals,
crypto, shares of other countries (201 symbols).

| Asset class | Affordable H1 | Affordable H4 | Affordable D1 | Median cost ratio H1 |
|---|---|---|---|---|
| Stocks | 113 of 1114 | 325 of 1114 | 646 of 1112 | 0.41 |
| ETFs | 12 of 95 | 28 of 95 | 41 of 95 | 0.56 |
| Forex | 28 of 62 | 32 of 62 | 53 of 62 | 0.29 |
| Cryptocurrencies | 11 of 31 | 22 of 31 | 25 of 31 | 0.18 |
| Commodities | 6 of 26 | 13 of 26 | 26 of 26 | 0.29 |
| Indices | 11 of 22 | 14 of 22 | 20 of 22 | 0.14 |
| Perp CFDs | 5 of 5 | 5 of 5 | 5 of 5 | 0.06 |
| Forwards | 5 of 13 | 10 of 13 | 13 of 13 | 0.18 |

Examples on H1, cost in points (spread + commission) against the median bar range: EURUSD 0 + 7.0
against 167 (4.2%), GBPUSD 2 + 7.0 against 210 (4.3%), USDJPY 2 + 9.7 against 160 (7.3%), US500
4 + 0 against 104 (3.8%), XAUUSD 11 + not set against 307, AAPL.US 8 + 4 against 21 (57%, not
affordable).

On the major pairs the commission is larger than the spread, as expected on a commission account.
Spread-only counts (run P1-0009) were H1 434, H4 747, D1 997 symbols in total.

## 4. Universe by track (`PLAN.md` v1.2 §4), affordable symbols

Long track (history from 2016 or earlier; discovery to 2018, confirmation 2019–2022):

| Asset class | H1 | H4 | D1 |
|---|---|---|---|
| Commodities | 3 | 7 | 10 |
| Cryptocurrencies | 1 | 5 | 1 |
| ETFs | 3 | 6 | 7 |
| Forex | 28 | 30 | 51 |
| Forwards | 4 | 5 | 5 |
| Indices | 10 | 11 | 14 |
| Perp CFDs | 4 | 4 | 4 |
| Stocks | 3 | 8 | 13 |

Recent track (history starting 2016-01 to 2020-07; discovery to 2021, confirmation 2022):

| Asset class | H1 | H4 | D1 |
|---|---|---|---|
| Commodities | 3 | 6 | 12 |
| Cryptocurrencies | 1 | 5 | 5 |
| ETFs | 5 | 10 | 18 |
| Forex | 0 | 1 | 1 |
| Forwards | 1 | 4 | 7 |
| Indices | 0 | 1 | 3 |
| Perp CFDs | 1 | 1 | 1 |
| Stocks | 40 | 170 | 354 |

The deep, cheap ground is the long track: 28 currency pairs, 10 stock indices, gold and crude oil
on H1. Share CFDs come in through the recent track and mainly on the daily timeframe, where
commission and spread are small against the bar range.

## 5. Data quality and limits found

| # | Finding | Effect |
|---|---|---|
| 1 | The spread stored in bars is a placeholder before about 2019 (constant 50, 40, 30, 20 points) | Historical spreads cannot be read from bars. Backtests apply today's measured spread by hour to the whole history, plus the stress case. |
| 2 | Tick-depth probe returned 2023-04 for the one symbol where it was reliable | Real ticks probably do not exist for the discovery and confirmation periods; the Strategy Tester would use generated ticks there. To be measured in phase 2. |
| 3 | The account is a demo | Costs measured here are demo costs. To be re-measured on a live account before any real-money decision. |
| 4 | No deals in the account history | Commission cannot be read from history; phase 2 measures it in the Strategy Tester. |
| 5 | NOKJPY and NOKSEK have no bars for 2013–2016 on any timeframe | A gap at the broker. Both are not affordable anyway. |
| 6 | D1 files of three shares (KDP.US, LHX.US, TNE.AU) miss early years that their H1 files have | Export defect (a year was skipped while the terminal was still building the daily series). D1 for these three is rebuilt from H1 when needed; script fix pending. |
| 7 | 4 units failed: PRN.AU (its name is a reserved Windows device name, the file could not be created) and BIRK.US-24 (no history on the server) | Two shares missing. Script fix pending for the first. |
| 8 | 51 symbols have hours where the spread exceeds 5,000 points, the limit of the export's statistics | Their medians are understated in those hours. All are wide-spread exotics or crypto crosses that are not affordable. |

## 6. Decision at the checkpoint

Phase 1 is complete except for measuring commission on the account (published rates are used meanwhile). The data is good enough to proceed. Next is phase 2:
a small test Expert Advisor run in the Strategy Tester to measure commission, swap and fills, and
to check that the simulator reproduces the tester's trades.

Tables and figures: `research/p1_data_inventory/tables/`, `research/p1_data_inventory/figures/`.
