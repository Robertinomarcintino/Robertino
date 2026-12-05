# ITRE-v5 — test protocol (frozen before the first run)

Source: owner's rulebook §4 (O-067) and his answers O-068. Bot file `ITRE_v5.mq5`, 2255 lines, sha256 `22841d5001f1d3f34ec21c8cc0a55c04ba3f1bf2ed4f8965e76303bcaba89f2f`
(inputs at default). A change to the bot after a run is a new variant, counted in N.

| Item | Value | Whose |
|---|---|---|
| Symbol | XAUUSD first (the rulebook's primary engine); JPN225 afterwards as its own run | rulebook / order mine |
| Chart timeframe | M5 | rulebook ("recommended M5 or M1") |
| Model | Every tick based on real ticks | rulebook |
| Delay | 50 ms | rulebook gives 25 or 50; choice mine |
| Deposit | 100,000 USD | mine (not given; as in his last run) |
| Window | 2022.01.01 – 2026.12.01 | rulebook, confirmed O-068 |
| In-sample (70% of 1,795 days) | 2022.01.01 – 2025.06.10 | rulebook's split, date computed |
| Unseen (30%) | 2025.06.11 – 2026.12.01 | rulebook's split; O-068: the project's unseen date follows it |
| News file | `itre_calendar.csv` from his terminal's calendar | reading M5 |

Order of runs
1. Compile both files (0 errors).
2. Calendar export script, once.
3. In-sample run, XAUUSD, defaults. Counted (N + 1).
4. Rulebook §4.3 perturbation on the in-sample period: one run with the M5 penetration bounds and the EMA periods all
   10% lower (0.108 / 0.765; EMA 45 / 45 / 180) and one with all 10% higher (0.132 / 0.935; EMA 55 / 55 / 220).
   Counted (N + 2). The rulebook's test: profit factor must not fall below 1.30.
5. Unseen run, once, only on the owner's word, with nothing changed after step 3 for the purpose of passing.

Benchmarks on the unseen run, exactly as the rulebook gives them: profit factor >= 1.55; maximum equity drawdown
<= 6.5% at 0.50% risk; recovery factor >= 3.5; win rate >= 45% with average win / average loss >= 2.1.
A success is called only if all of them hold on the unseen run (D-039). Every result is reported in full, negative ones too.

Data handling: the in-sample journal comes through command 11. The unseen run includes dates from 2025-12-01 on, which
this project does not load here; its result is read from the owner's screenshot of the Backtest tab (summary figures only).

## Amendment 1 (2026-12-05, before any run) — owner's shorter window

Owner, O-082: "we can do shorter there is no point to do it on 6 years. even 2 years provide enough data".
He gave the length (2 years), not the dates. Dates below are the lead's, "mine, not yours" until he types them into the tester.

| Item | Value | Whose |
|---|---|---|
| In-sample | 2023.06.11 – 2025.06.10 (the two years directly before the unseen part) | length his, dates mine |
| Unseen | 2025.06.11 – 2026.12.01, unchanged, run once, only on his word | rulebook's split / D-096 |
| Perturbation runs (step 4) | same in-sample dates as above | follows |
| Too few trades | fewer than 100 closed trades in the in-sample run: reported as "too few trades to judge", and the in-sample run is repeated once from 2022.01.01 to 2025.06.10 (counted, N + 1) | mine (the rulebook gives no minimum) |

Everything else in this protocol stays as frozen above. The rulebook's own window (2022.01.01 – 2026.12.01, 70/30) is
therefore not what the first run uses: the first run is a two-year in-sample run on the owner's word.

## Amendment 2 (2026-12-05, before any run) — owner's dates

Owner, O-083, with the dates typed into his tester: "i will use this dates". This replaces the dates of Amendment 1.

| Item | Value | Whose |
|---|---|---|
| In-sample (first run) | 2019.01.01 – 2021.07.28 | his, exactly as typed |
| Unseen | 2025.06.11 – 2026.12.01, unchanged, run once, only on his word | rulebook's split / D-096 |
| Perturbation runs (step 4) | same dates as the first run | follows |
| News file | must be made again with `InpStartDate = 2018.12.01`: the file written on 2026-12-05 starts 2021.12.01, and the bot only warns when the file ENDS before the test, not when it STARTS after it. A run on these dates with the old file would have no news shield and would not be a run of the rulebook. Checked afterwards on the journal line "[NEWS] tester: N high-importance events loaded ... first ..., last ...". | lead |
| Too few trades | as Amendment 1 (fewer than 100 closed trades: "too few trades to judge"; one repeat on 2022.01.01 – 2025.06.10, counted) | mine |

2021.07.29 – 2025.06.10 is not touched by the first run.

## Amendment 3 (2026-12-05, before any run) — back to the dates the calendar file covers

Owner, O-085: "okay lets do it as on calendar". Read by the lead as: test dates that the news file of today
(2021.12.01 – 2026.12.04) already covers, so that the calendar script need not run again. The reading and the dates
are the lead's ("mine, not yours") until he types them into the tester.

Amendments 1 and 2 are withdrawn; no run was made under them. The first run uses the dates frozen at the top of this
file: in-sample 2022.01.01 – 2025.06.10, unseen 2025.06.11 – 2026.12.01 (once, on his word). The 100-trade repeat rule
of Amendment 1 is withdrawn with it (the repeat it named is this same window).
