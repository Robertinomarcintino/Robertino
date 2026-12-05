# ITRE-v5, run T-IT-1: in-sample run on XAUUSD (protocol step 3)

Made by the owner in the Strategy Tester of MetaTrader 5 on his Mac, 2026-12-05. Sources: his two screenshots of the
tester (tabs Backtest and Settings, O-110) and the tester journal copied by `export/mac/11_collect_itre_journal.command`
into his data repository (`mt5bot_itre/20261205_200924/tester_journal.txt`, 14,535 lines, commit `f44b7c4`).
Bot file sha256 `22841d50…ba89f2f` (inputs at default, as the journal's input lines show). Counted: N + 1.

This is a run of the bot built from the owner's rulebook with the readings Q1-Q5 still open (I-035). By D-089 it is
not reported as a result of his rule until those readings are confirmed.

## Settings (screenshot of the Settings tab) against the protocol
| Item | Protocol | Run |
|---|---|---|
| Expert | ITRE_v5.ex5 | ITRE_v5.ex5 |
| Symbol, timeframe | XAUUSD, M5 | XAUUSD, M5 |
| Dates | 2022.01.01 - 2025.06.10 | 2022.01.01 - 2025.06.10 |
| Forward | No | No |
| Delays | 50 ms | 50 ms |
| Modelling | Every tick based on real ticks | Every tick based on real ticks |
| Deposit | 100,000 USD | 100000 USD |
| Leverage | as shown (not fixed) | 1:33 |
| Optimization | Disabled | Disabled |
| News file | loaded, covering the test | journal: 2,557 high-importance events loaded, first 2021.12.01 13:15, last 2026.12.04 13:30 |
All match.

## Tester figures (screenshot of the Backtest tab)
| | |
|---|---|
| Bars / ticks | 243,412 / 119,585,277 |
| History quality | 0% (see open point 1) |
| Initial deposit | 100,000.00 |
| Total net profit | 800.32 |
| Gross profit / gross loss | 12,645.70 / -11,845.38 |
| Profit factor | 1.07 |
| Expected payoff | 10.00 |
| Recovery factor | 0.10 |
| Balance drawdown maximal | 7,353.02 (6.82%) |
| Equity drawdown maximal | 7,928.20 (7.32%) |
| Sharpe ratio | 5.81 |
| Total trades / deals | 80 / 131 |
| Profit trades / loss trades | 48 (60.00%) / 32 (40.00%) |
| Short trades (won) / long trades (won) | 47 (65.96%) / 33 (51.52%) |
| Average profit trade / average loss trade | 263.45 / -361.88 |
| Largest profit trade / largest loss trade | 630.63 / -551.03 |
| Longest winning run / losing run | 15 (6,138.57) / 10 (-5,081.07) |
| Margin level | 295.17% |
The tester counts every closing deal as a trade, so a position closed in three parts is three "trades".

## Derived from the journal (lead's script, deals paired into positions; price result only, before commission and swap)
- Positions opened and closed: 51 (131 deals = 51 entries + 80 closing deals). First entry 2022.03.18, last 2025.06.06.
- Per position: 19 winners, 32 losers (37% winners); average winner +670.51, average loser -356.52.
- Sum of price results +1,330.92; the tester's net profit is 800.32, so commission and swap together are about 530.60.
- By year of entry (positions, winners, price result): 2022: 20, 9, +4,505.27; 2023: 5, 2, -1,048.12;
  2024: 13, 4, -1,145.39; 2025 (to 10 June): 13, 4, -980.84. All of the profit is from 2022.
- Exits (bot's own lines): stop-loss 42, take-profit 4, first partial close reached on 19 positions, second on 10,
  stagnation close 4, end-of-day close 1. Daily breaker locked the day twice. The drawdown lock never fired.
- Risk was halved by the throttle in 45 episodes between 2023.06.05 and 2024.08.08.
- Longest stretches without a closed position: 134 days (2023.06.05 to 2023.10.17), 123 days, 68 days.
- Orders sent 91, filled 51, limit orders not filled 8, refused 0.

## Against the rulebook's own numbers
The benchmarks are written for the unseen run; the in-sample run is below each of them already:
| Benchmark (rulebook) | Needed | This run |
|---|---|---|
| Profit factor | at least 1.55 | 1.07 |
| Maximum equity drawdown at 0.50% risk | at most 6.5% | 7.32% |
| Recovery factor | at least 3.5 | 0.10 |
| Win rate | at least 45% | 60.00% of the tester's 80 trades; 37% of the 51 positions |
| Average win / average loss | at least 2.1 | 0.73 by the tester's trades (263.45 / 361.88); 1.88 per position |
The perturbation test of step 4 asks that the profit factor does not fall below 1.30; the unperturbed run is at 1.07.

## Open points
1. History quality shows 0%. The copied journal holds the bot's and the trade lines, not the tester's lines about the
   tick data, so it is not known whether real ticks were available for the whole period or were generated from
   one-minute bars for part of it. Needed: the first lines of the tester's Journal tab for this run.
2. 51 positions in three years and five months is a small sample; nothing here is evidence for or against the method
   in the statistical sense. No unseen run exists.
3. Readings Q1-Q5 (I-035) are open, so the bot may differ from what the owner means in those five places.
