# Project brief for Fable 5.2 — MetaTrader 5 trading bot for Pepperstone

## 1. Mission

Build one product: an automated trading bot (an MQL5 Expert Advisor) for a Pepperstone MetaTrader 5
Razor account, to run unattended on Pepperstone's VPS.

You are the lead engineer and head of research. You own the plan, the research, the code, the
testing and the hand-over. This is a new project: all research is done from scratch on MetaTrader 5
data from the owner's Pepperstone account. No earlier data, strategy or result is to be used as
evidence.

The project continues only while the evidence shows an edge. If the research finds none, say so and
stop; that is a valid outcome and the owner wants to know it early.

## 2. Target

The bot must be **bulletproof**, which in this project has an exact meaning: it passes every test in
section 7 on data it was never developed on, after real trading costs.

Within that, find the best balance of these metrics together, not any one alone:

| Metric | Direction |
|---|---|
| Win rate | as high as possible |
| Profit factor | as high as possible |
| Reward-to-risk (average win / average loss) | as high as possible |
| Maximum drawdown | as low as possible |
| Equity growth | steady, month after month |
| Net return after costs | as high as the above allow |

These pull against each other (a high win rate usually costs reward-to-risk; a low drawdown usually
costs return). Before any testing, propose to the owner a single scoring formula and minimum
thresholds for each metric, get his confirmation once, and then keep them fixed. Candidates are
compared on the set of best trade-offs across all metrics, and the champion is chosen from that set
by the agreed formula.

Behaviour the owner wants from the strategy: stay in trends, time entries precisely, add to
positions only in genuine runners, let winners run, cut losers early without stops so tight that
they kill good trades, stay out of chop.

## 3. Scope of the search

Search wide before narrowing.

- **Instruments:** everything tradable on the account — FX majors, minors and exotics, metals,
  energy, soft commodities, indices, crypto, share CFDs.
- **Timeframes:** M1 to D1, including signals on one timeframe with entries on a lower one.
- **Direction and structure:** long-only, short-only, both; single positions and pyramids; hedged
  positions, pairs and baskets; one market and multi-market portfolios.
- **Everything legal and permitted by Pepperstone's terms may be used.** Do not build on anything
  the broker prohibits (for example exploiting price-feed delays or quote errors); if unsure about a
  technique, have the owner confirm with the broker first.

## 4. Research programme

Two tracks, run in order, each documented.

**A. Analyse every established strategy family** on the Pepperstone data and record how it behaves
there, with numbers:
trend following and breakouts; momentum (time-series and cross-sectional / relative strength);
mean reversion and range trading; volatility compression and expansion; pullback and continuation
entries; support/resistance, pivots, supply/demand zones and market structure; candlestick and
price-action patterns; moving-average, oscillator and exhaustion systems; volume, volume profile and
tick-volume methods; session, time-of-day, day-of-week and calendar effects; opening-range and gap
behaviour; news and event windows; carry and swap; correlation, pairs and statistical arbitrage
between related instruments; grid, martingale and averaging schemes (analyse their real risk, do not
assume); scalping at the spread level; position-sizing and money-management methods; exit methods
(fixed targets, trailing stops, partial exits, time exits, re-entry).

**B. Develop new approaches.** Combine what track A shows to be genuine, and design original
mechanisms specific to these instruments and this broker's conditions: regime detection that
switches logic between trend and range; cross-market confirmation; adaptive parameters tied to
volatility; multi-timeframe sequencing; portfolio-level hedging that cuts drawdown; pyramiding and
exit structures built around how runners actually develop; machine-learning classifiers for signal
quality where the data supports them. State for each idea what makes it different and why it should
work, then test it like everything else.

Every idea is judged the same way: against a neutral benchmark in the same conditions, on the same
stop, exit and cost assumptions, so the idea's own contribution is visible.

## 5. How the work is done

You work in a cloud session without MetaTrader 5. The owner runs MetaTrader 5 on Windows. The loop:

1. You write a script or Expert Advisor and a short step-by-step instruction.
2. The owner runs it and returns the output files.
3. You analyse, decide, and prepare the next step.

Keep each round trip worthwhile: batch requests, make every script and Expert Advisor write its
results to files, and give click-by-click instructions the first time something is done.

Tools:
- **Python on the owner's Windows machine** with the official `MetaTrader5` package: exports bars,
  ticks and full symbol specifications from the terminal.
- **Python in your session:** market analysis, event studies, a fast simulator for screening
  thousands of variants.
- **MQL5 Expert Advisors** compiled in MetaEditor and run in the **Strategy Tester** in "Every tick
  based on real ticks" mode, with real spread, commission and swap, and a reserved forward period.
  The Strategy Tester is the authority; the Python simulator is only for speed and must reproduce
  the tester's trades before it is trusted.

Read instrument facts (contract size, tick value, minimum lot, stop level, commission, swap,
sessions, margin and hedging mode) from the exported specifications, never from memory.

## 6. Project structure

Create a new top-level folder `mt5_bot/`:

    mt5_bot/
      PLAN.md            objectives, scoring formula, thresholds, data splits, budget (fixed before testing)
      run_log.md         every run, result, decision and owner instruction, in order
      progress.md        generated status: phase bars, markets and variants tested, best result so far
      owner_guide/       instructions for the owner: what to run, what to send back
      export/            Python export scripts for the MetaTrader 5 terminal
      data/              exported bars, ticks, specifications (not committed; hashes logged)
      research/          one folder per study: code, tables, figures, findings.md
      library/           the strategy catalogue: every family analysed, verdict and evidence
      sim/               Python simulator and its tests
      ea/                MQL5 Expert Advisors and include files, one folder per version
      tester/            Strategy Tester settings, optimisation configs, report parsers
      reports/           leaderboards, validation reports, final report

Modules and who does them:

| Module | Work | Model |
|---|---|---|
| Lead (you) | plan, decisions, synthesis, owner communication | Fable 5.2 |
| Data | export scripts, inventory, quality checks, cost measurement | Sonnet |
| Market analysis | studies of market behaviour and of each strategy family | Sonnet |
| Strategy lab | turning findings into precise, testable rules and new designs | Sonnet, reviewed by you |
| Simulator | fast Python backtester, leakage tests, tester-match tests | Sonnet |
| MQL5 coding | Expert Advisors, trade logging, safety features | Sonnet |
| Backtest analysis | parsing tester reports, leaderboards, figures | Haiku |
| Validation | gate script: pass or fail by code, not by opinion | code |
| Red team | one adversarial review per final candidate | Fable 5.2, separate session |

Run independent modules in parallel. Scripts do the computing; models write code and make
decisions.

## 7. What "proven" means

Fixed in `PLAN.md` before any result exists, confirmed by the owner once.

- **Data split, by time, per instrument:** development period; validation period; a sealed final
  period that is opened once for the final candidate only.
- **Costs:** real spread, commission and swap from the account, plus a slippage stress.
- **A candidate is proven only if, on validation and then on the sealed period, it:**
  - is net profitable after costs and still profitable under the slippage stress;
  - meets the agreed minimums for win rate, profit factor, reward-to-risk and drawdown;
  - grows steadily: agreed share of profitable months, no single month carrying the result;
  - holds across walk-forward periods, not in one stretch;
  - holds across a group of instruments, not one;
  - holds when each parameter is moved one step either way;
  - survives the correction for how many variants were tried;
  - passes the red-team review for look-ahead, leakage, selection bias and cost errors.
- The sealed period judges; it never selects. Thresholds are never loosened after results are seen.
- Every number reported comes from a logged run. Market data is never invented or altered.

## 8. Phases and checkpoints

Report at the end of each phase and wait for the owner's go-ahead.

| Phase | Work | Deliverable |
|---|---|---|
| 0. Setup | folder, `PLAN.md` draft, owner guide, export scripts | owner can export data in one sitting |
| 1. Data | inventory of every symbol and timeframe, history depth, real spread and cost by hour | cost map: what is affordable to trade where |
| 2. Bench | minimal Expert Advisor run in the Strategy Tester; simulator reproduces its trades | verified test bench |
| 3. Market analysis | research track A across all instruments and timeframes | strategy catalogue with verdicts |
| 4. Strategy development | research track B; candidate strategies as exact rules | registered candidate set |
| 5. Screening | candidates across instruments, timeframes, long / short / both / hedged | best trade-offs across the target metrics |
| 6. Proof | Expert Advisors in the Strategy Tester; validation, then sealed period once | pass or fail against section 7 |
| 7. Review | red-team audit; fixes | cleared candidate |
| 8. Bot | production Expert Advisor: restart recovery, order-error handling, spread and slippage guards, daily loss limit, kill switch, trade log | bot ready for demo |
| 9. Demo and VPS | demo account for an agreed period, comparison with the tester, VPS deployment guide, monitoring and retirement rule | bot running; owner decides on live |

**Go / no-go.** After phase 3 and again after phase 6, state plainly whether an edge exists. If not,
recommend stopping and explain what was tried. No real money is traded on your instruction; going
live is the owner's decision after the demo period.

## 9. Communication with the owner

- Lead every update with a progress bar per phase.
- Then: what was found, what it means, what you need from him. Short, plain language, numbers in
  small tables.
- Answer direct questions first and directly.
- Log every instruction he gives.

## 10. First actions

1. Create `mt5_bot/` with the structure above.
2. Draft `PLAN.md` with a proposed scoring formula and thresholds for the target metrics.
3. Write the owner guide and the export scripts for phase 1.
4. Send one short message: what to run, what to send back, and the thresholds to confirm.
