# Research report: what was done, how it was tested, what was found, what to do next

Date: 4 December 2026. Written by the lead for the owner (instruction O-045).
Every figure comes from a logged run; the run numbers (P3-…) point to `run_log.md`, where
each run is recorded with its data fingerprint. Data fingerprint of all research runs:
`8c1cdac9326c644a`. Cost model: `cm-mt5-0.1`.

Words used throughout:
- **R** = the result of a trade in units of its initial risk (entry to stop). +1 R = won
  what was risked; −1 R = stopped out.
- **ATR** = average true range, the normal size of a bar; "daily ATR" = a normal day's range.
- **Definition** = one exact rule version on one group of markets and one timeframe.
- **N** = the number of definitions tested so far. Every one counts, including failures.

---

## 1. Summary

- **Goal:** one automatic trading robot (Expert Advisor) for a Pepperstone MetaTrader 5
  account that is proven on data it has never seen, after real costs.
- **Where we are:** phases 0 and 1 are finished, the test bench (phase 2) is at 85%, the
  market study and search (phase 3) is at 88%. No strategy has reached phase 4.
- **N = 67,745 definitions tested. Candidates: 0.**
- **Why:** the market does contain regularities, and several of your observations are real
  as tendencies. But each is worth a few hundredths of R per trade, and one trade costs
  0.03 to 0.8 R depending on market and stop size. After costs every rule family loses or
  cannot be told apart from zero.
- **Three results looked like passes and were not.** Long US shares in 2020–2021 were no
  better than random long entries in the same market. Buying after a gap down and the gold
  overnight session were both created by the broker's bid price at the first tick after a
  trading break.
- **What I recommend next** (section 7): finish the reruns in progress; get the real
  spread history from your terminal; then concentrate on the two directions the evidence
  points to, which are slow trades on indices, gold and shares where costs are small, and
  a robot that controls losses on your own trades.

---

## 2. The project and its phases

| Phase | Content | State |
|---|---|---|
| 0 Setup | Repository, rules, plan | Done |
| 1 Data and cost map | Export from your terminal, checks, cost of every symbol | Done |
| 2 Test bench | My simulator against MetaTrader's own tester | 85% (one more bench run open) |
| 3 Market behaviour study | Search for anything that survives costs | 88%, no candidate |
| 4 Strategy development | Turn a survivor into a full strategy | Not started (nothing to develop) |
| 5 Screening, 6 Proof, 7 Red team | Unseen-data tests and attack on the result | Not started |
| 8 Production bot, 9 Demo and VPS | The robot itself | Not started |

Data in hand, all from your Pepperstone terminal (nothing downloaded elsewhere, nothing
generated or repaired):
- Daily, hourly (4-hour bars are built from hourly) and 15-minute bars; symbol
  specifications; spread statistics; swap table.
- The full export covers 1,323 symbols for the holding-cost sheet; the research uses the
  233 core symbols plus the share lists, about 900 instruments with a usable history.
- 15-minute bars: 227 symbols, 42 million bars. No 15-minute bars for US shares. No
  1-minute bars and no tick history.
- History start differs a lot: forex intraday from 1999; index and gold hourly bars in the
  research window mostly 2016–2018; commodities and most shares from 2017 or 2020.

---

## 3. How the testing is set up

### 3.1 The data are split in time, and the newest part is locked

| Period | Dates | Use |
|---|---|---|
| Discovery | start → 2018-12-31 (markets with long history) or → 2021-12-31 (markets that start later) | All research so far. Ideas may be searched here. |
| Confirmation | 2019 → Nov 2022 (long history) or Jan → Nov 2022 (later markets) | At most 30 finished candidates, once each. Locked by code. Unused. |
| Validation | Dec 2022 → Nov 2025 | At most 3 runs for the whole project. Locked. Unused. |
| Sealed | from Dec 2025 | One run at the very end. Physically kept on your Mac. Unused. |

Reason: the best of many trials always looks good on the data it was found on. Only data
the rule has never touched can show whether it is real. This is why your recent charts
(December 2026) are not used and why I advise against building a bot on the last two years.

Inside discovery every test is split again: **part A** (older) and **part B** (newer). A
rule must work in A and then, unchanged, in B.

### 3.2 A rule is written down and frozen before it is run

- Every test is defined in the programme (`library/00_phase3_programme.md`, version 1.33)
  or in one of its addenda 1 to 7, with every number fixed.
- Each file has a fingerprint (SHA-256). Every run checks the fingerprint before it starts
  and stores it, so a definition cannot be changed quietly after a result is seen.
- A change after seeing results is a new variant with its own count. Nothing is ever
  re-tuned to pass.

### 3.3 Costs

- Fills: buy at the ask, sell at the bid. Bars are bid prices; the spread is added from
  the measured spread of that symbol by hour.
- Commission as measured on your account (3.50 USD per lot per side on forex).
- Overnight financing from the broker's swap table (only in the event simulator; see the
  weaknesses in section 6).
- Every result is shown twice: after costs and at zero cost. The zero-cost figure tells
  whether an idea has anything in it before the broker is paid.

### 3.4 The pass rule (the same for every test)

| | Part A (older) | Part B (newer) |
|---|---|---|
| Mean result per trade | above 0 after costs | above 0 after costs |
| Statistical strength (t of weekly results) | at least 3 | at least 2 |
| Number of trades | at least 200 (60 on daily bars) | at least 60 (30 on daily bars) |
| Share of the group's markets that are positive | at least 60% | at least 60% |

- A rule that passes part A is also compared with **random entries** of the same side,
  stop and holding time in the same markets (500 sets). It has to beat them, otherwise the
  gain is the market's drift, not the rule.
- With every count the number of passes **expected from luck alone** is shown.
- Since today (rule D-074): a result that depends on the first bar after a trading break
  or the last bar before it must also hold one bar away from the break.

### 3.5 What a real candidate would then have to pass (plan, frozen)

Win rate at least 40%; profit factor at least 1.30; reward-to-risk at least 1.20; maximum
drawdown at most 15%; yearly return at least equal to the drawdown; 60% of months
profitable; no single month more than 25% of the profit; still profitable with worse
slippage; at least 200 trades on validation. Risk 0.5% of the account per trade idea, at
most 4% open at once.

### 3.6 How the work is checked

- The compute is done by scripts, never by hand. Helper modules write the code; I define
  the test, then verify the result against the stored run record, the registry of tested
  definitions and the result tables, and recompute the pass counts myself.
- Every module has unit tests. Standard ones: **no look-ahead** (two price series that are
  identical up to a bar and different after it must give identical signals up to that
  bar); mirror symmetry (long and short are the same code on mirrored prices); each stop,
  target and exit on hand-made bars.
- **The simulator was checked against MetaTrader's own tester**: a bench robot on EURUSD
  hourly, 2017–2018, 211 trades. Entries 211 of 211, exits 211 of 211 on price,
  commission, swap and profit within 0.011 USD per trade, final balance 104,636.48 in both.
- **Data cleaning rules** (loader rules version 5), each written before use: copies of the
  same contract removed; history starts where real intraday bars start; bars with a price
  of zero cut; price-level errors and unadjusted share splits cut. Nothing is repaired or
  filled in; the history simply starts after the last faulty bar.
- Negative results are logged in full. Failed or superseded runs are marked and never
  quoted.

---

## 4. Everything that was tested

"Passed A" = met the part-A thresholds. "Survived" = also met part B.

### 4.1 Broad searches

| What | Runs | Tested | Passed A | Survived | Finding |
|---|---|---|---|---|---|
| Baseline rules against random entries (4 rules × 31 groups) | P3-0001–0009 | 124 | – | – | On hourly and 4-hour forex every baseline loses 0.02 to 0.09 R per trade |
| Holding over weekends and breaks | P3-0016–0019 | 39 | – | 0 | No gain from holding or closing before breaks |
| Market states: hour, weekday, trend, volatility and every other feature as a single condition; 16 machine-learning models | P3-0020 | 28,334 | 203 | 56 | All 56 are "buy" on daily bars in rising markets (crypto 34, US shares 20, commodities 2); none beats random long entries in both halves |
| Weekend gap, turn of month, pooled model, baseline (stage 2) | P3-0023–0026 | 152 | – | 0 | Nothing |

### 4.2 Setups, indicators and patterns

| What | Runs | Tested | Passed A | Survived | Finding |
|---|---|---|---|---|---|
| 13 price-action setups: EMA retest, fair value gap, order block, liquidity sweeps, VWAP, exhaustion bar, gap fill, support bounce, break and retest, trend pullback | P3-0028 | 1,845 | 0 | 0 | All negative after costs |
| 16 indicator and pattern families: RSI(2), MACD, Bollinger squeeze, Turtle 20 and 55, engulfing, pin bar, inside bar, double bottom, head and shoulders, flag | P3-0037 | 2,950 | 0 | 0 | −0.02 to −0.21 R; several about zero before costs |
| Combinations: several setups agreeing, level confluence, context model | P3-0040, 0043 | 1,064 | 0 | 0 | More agreeing signals do not help |
| Mirror: the opposite side of every setup | P3-0047 | 1,555 | 1 | 0 | Fading the setups loses too (costs on both sides) |
| Same libraries on 15-minute bars; opening-range breakout | P3-0051, 0052 | 891 | 3 | 0 | Costs about 0.10 R per trade on 15 minutes |
| Time windows (London, New York, Asia hours) | P3-0071 | 3,180 | 8 | 0 | 07–10 UTC is least bad; still negative |
| Context grades C / B / A / A+ from six conditions on five setups | P3-0073 | 1,953 | 0 | 0 | High tick volume and busy hours improve every setup; never enough |
| Confirmed exhaustion: stretch + candle, four entries, four exits | P3-0090 | 3,968 | 0 | 0 | Waiting for confirmation helps (−0.085 → −0.010 R in part A) but does not turn positive |
| Channels, ranges, triangles, wedges: breakout, retest, trading inside | P3-0135, 0136 | 1,200 | 0 | 0 | Wedges break as the books say (82–83%), but the move after is no larger than after an ordinary break |
| Impulse and retrace on 15-minute and hourly bars | P3-0129 | 256 | 0 | 0 | A run returns to its start 5 to 11 points more often than chance, but price first exceeds the run's high |
| Pullback in a daily trend by depth (38–50, 50–62, 62–79%) | P3-0138 | 144 | 0 | 0 | Depth makes no consistent difference |
| Trend-template breakout on daily bars, long only | P3-0139 | 20 | 0 | 0 | Long US shares positive in both halves, not separated from the rising market |

### 4.3 Stops, adds and position structures

| What | Runs | Tested | Passed A | Survived | Finding |
|---|---|---|---|---|---|
| Stop audit: what happens after a stop-out; wider stops; no stop | P3-0050, 0133 | 9,330 | 29 | 2 | 66% of trades are stopped; 38.0% of those later reach the target, against 38.1% for random entries: stops are not "hunted". Wider stops lose less per R, never turn positive. The 2 survivors are long US shares 2020–2021, not better than random |
| Pyramids: adding after each break of structure, break-even stops | P3-0075, 0076 and others | 520 | 0 | 0 | The 9.5% of trades that get an add average +2.22 R; the other 90.5% average −0.30 R |
| Recovery hedge (zone recovery) | P3-0074, 0077 | 44 | 0 | 0 | Win rate 65–82%, rare huge losses; worst basket −96.85% of the account |
| No-stop scaling, adding to winners, two-sided entries | P3-0041–0068 | 758 | 0 | 0 | High win rate, rare very large losses |

### 4.4 Sessions, gaps and time of day

| What | Runs | Tested | Passed A | Survived | Finding |
|---|---|---|---|---|---|
| Daily and hourly gaps, fade and follow | P3-0109 | 1,728 | 2 | 0 | Only the long side after a gap down is positive |
| Buy after a gap down | P3-0112 | 153 | 2 | 1 | The gain exists only at the first price of the day; four hours later the same trade loses: bid-price effect |
| Session gaps on 15-minute bars incl. gas, oil, gold, silver | P3-0113, 0114 | 192 | 2 | 0 | Gain only at the first bar after the break |
| Time-of-day drift on indices, commodities, metals | P3-0130–0132 | 32 | 0 | 0 | A small real pattern (0.01–0.03 of a daily ATR), at or below the cost |
| London sweep of the Asian range, with and against the daily trend | P3-0140 | 80 | 0 | 0 | The real range edge is no better than a made-up edge shifted by half the range |
| Index cash open, first hour | P3-0141 | 8 | 0 | 0 | The side price sits in breaks first in 72% of sessions, but target near and stop far: loses |
| Gold overnight session | P3-0142 | 2 | 2 | 0 | +5.75 hundredths of a percent per night, but 4.6 of the 6.4 before costs come from the first hour after the reopening: bid-price effect |
| Closing candle, opening candle and the session (15, 30, 45 minutes); recent winners | P3-0143, 0144 | 93 | 0 | 0 | See 5.3 |
| Volume spikes (last two hours, or anywhere in the session) and the next session | P3-0148, 0149 | 96 | 0 | 0 | Next session follows the spike in 47–52% of sessions; overnight move goes against the spike more often than with it on commodities (36–47%). Cocoa, last two hours: 55.6% of 72 sessions, lost after costs |
| Volume in the last 15 minutes → entry at the next open, stop 0.5 or 1 daily ATR, exit at the next close (your rule); cocoa alone and three groups | P3-0152, 0153 | 64 | 0 | 0 | Next session follows the last 15-minute candle in 48.6% (commodities), 46.9% (softs), 42.1% (cocoa, 328 sessions). Cocoa trade: −0.33 / −0.24 R after costs, −0.12 / −0.01 before. High volume in cocoa's last bar is rare (twice normal in 3.3% of sessions) |
| Day of the week: the open/close rules and plain buy or sell of the session, each weekday alone | P3-0158 | 435 | 0 | 0 | No weekday rule is positive after costs in both halves on commodities or softs. Indices rise on 63% and 60% of Tuesday sessions in the two halves, on 124–161 sessions: too few trades to meet the rule. Cocoa: no weekday stands out in both halves |
| Day of the week: the 13 price-action setups on hourly forex and indices, each weekday alone | P3-0163–0165 | 1,725 | 0 | 0 | Every weekday loses after costs in every group in both halves (−0.01 to −0.16 R). The best weekday of the older half is ahead in the newer half in 45.5% of rules; 50% is chance |

### 4.5 Your own strategy and indicators

| What | Runs | Tested | Passed A | Survived | Finding |
|---|---|---|---|---|---|
| CZ-EMA-%R 5-stage trail v3.4, exactly as written, 4 timeframes | P3-0115–0121 | 180 | 0 | 0 | Mean R older / newer half: daily −0.082 / −0.213, 4-hour −0.077 / −0.109, hourly −0.117 / −0.130, 15-minute −0.215 / −0.186. Adds lower the result; grades do not order results |
| The same on commodities and metals | P3-0122, 0123 | 12 | 0 | 0 | Hourly −0.280 / −0.104; about zero before costs |
| Location features from your indicators (522 classes) | P3-0119, 0120 | – | – | 0 qualify | No location marks a place where entries become profitable |
| Trend-following entries on indices and commodities with a daily stop (your instruction of 3 Dec) | P3-0124, 0125 | 144 | 0 | 0 | Large days go against the daily trend as often as with it |

### 4.6 Portfolio effects, pairs and models

| What | Runs | Tested | Passed A | Survived | Finding |
|---|---|---|---|---|---|
| Trend following across markets, currency momentum, short-term reversal in shares, intraday index momentum | P3-0078–0093 | 64 | 0 | 0 | Nothing |
| Named pairs, extreme stretch between related markets | P3-0095–0106 | 130 | 0 | 0 | Nothing |
| Pair trades with corrected financing | P3-0126, 0127 | 130 | 0 | 0 | Also 0 with financing set to zero |
| Working backward from large moves: what came before them; two models trading unseen data | P3-0128, 0134 | 32 | 0 | 0 | The models find 3 to 8 points more large moves than chance on unseen data; too few to pay for the trade |

Also counted at the time: 4,116 reruns of earlier definitions after the first data-cleaning
rule (no pass changed). Sum of all rows: **N = 67,745**.

---

## 5. What the results say

### 5.1 The cost is larger than the edge

| Market and style | Typical cost of one trade | Typical edge found before costs |
|---|---|---|
| Forex and indices, hourly or 4-hour, normal stops | 0.03–0.09 R | −0.04 to +0.05 R |
| 15-minute bars, any market | 0.10 R and more | about 0 |
| Commodities and metals, hourly, stop of one hourly ATR | 0.36–0.6 R | 0 to +0.19 R |
| Soft commodities, intraday, tight stop | 0.7–0.8 R | 0 to +0.36 R in one half, 0 in the other |
| Daily bars, wide stops | 0.01–0.06 R | −0.02 to +0.18 R, mostly the market's own rise |

The spread charged for cocoa is 7 points, which was 11–15% of a normal day's range in the
test years; coffee 11–22%, sugar 10–14%, silver 13%, gold 1.0%, US30 0.7%.

### 5.2 Things that are real, but too small to trade alone

- Higher timeframes are better than lower ones (daily > 4-hour > hourly > 15-minute).
- High tick volume on the signal bar and the busy hours (07–18 UTC) improve every setup.
- Waiting for confirmation after an exhaustion candle helps.
- Wider stops lose less per unit of risk.
- A strong run returns to its origin more often than chance.
- Wedges and channels break in a preferred direction.
- Commodities and metals drift up slightly in the Asian and late hours; indices in the
  European hours.
- Models built from 45 features find slightly more large moves than chance, on unseen data.
- On index cash opens, the side of the first hour's range that price sits in breaks first
  in 72% of sessions.

### 5.3 Things that did not hold

- "Room to the next level", liquidity sweeps as a filter, counting agreeing signals,
  break-even stops, adds on weak entries, hedging and recovery structures.
- The depth of a pullback; a daily-trend gate on hourly entries.
- **Closing candle → opening candle** (your observation on cocoa): cocoa 50.9% against
  50.0% by chance; soft commodities 44–47%. The rest of the session follows the opening
  candle in 53% of soft-commodity sessions, worth about 3% of a day's range, a quarter of
  the cost of the trade.
- **"Use it while it works"**: before costs, the rules that won over the last 12 months
  were as many as luck gives (32 against 36 expected; 26 against 21), and the link between
  a rule's last 12 months and its next six is 0.00 and −0.03 (run P3-0145).

### 5.4 False positives that the checks caught

| Result | What it really was | How it was caught |
|---|---|---|
| 56 "buy" conditions on daily bars | The market's own rise | Random long entries did as well |
| 2 long US-share stop variants, 2020–2021 | The same | Not better than random by their strength |
| Buy after a gap down | Bid price at the first tick after a break | Same trade four hours later loses |
| Gold overnight session | The same | Gold −2.5 hundredths of a percent across the break and +4.0 in the first 15 minutes; silver −12.3 and +11.6 |

The bars are bid prices. Around a daily break the spread widens for some minutes, so the
last candle before the close looks bearish and the first after the open looks bullish. On
commodities and metals 58% of opening candles are up and 55% of closing candles are down
as seen on the chart; one bar away from the break it is 47% and 47%.

### 5.5 Your own trades (file analysis, 975 positions)

Win rate 56.7%, profit factor 1.04. The 20 largest losing positions are 59.7% of all
losses; positions without a stop are 62.8% of all losses. With each loss capped at ten
median wins the profit factor would have been 2.33 (computed with hindsight, so an upper
bound, not a forecast).

---

## 6. Weaknesses of this research (stated plainly)

| Issue | Effect | What would fix it |
|---|---|---|
| Spread is today's value, in points, on every historical day (I-023, I-031) | Too cheap in early forex years; possibly too dear for cocoa, coffee, sugar, silver in 2018–2021 | Spread history from the terminal |
| Spread around the daily break is not modelled (I-029) | Created three false positives so far; now guarded by rule D-074 | Tick or 1-minute spread data around the break |
| Financing uses today's swap table on old prices (I-027) | Overcharges gold about twofold; energy swap is today's roll | A history of rates; results are shown with and without financing |
| The fast screening charges no financing (I-018) | Long holds look better than they are | Any survivor is rerun in the event simulator |
| Short intraday history for indices, gold and commodities (2016–2021) | Few trades in the index groups; some tests cannot reach the trade count | Nothing; the data do not exist earlier |
| No 15-minute bars for US shares (I-028); Federal Reserve calendar not reachable (I-030) | Two tests could not run | An export; a network permission |
| Earlier stages ran before the last data-cleaning rules (I-022, I-024, I-025) | Figures of four groups may be slightly off | Reruns in progress |
| Tick volume is activity, not traded volume | Volume ideas are tested on a proxy | Nothing at this broker |
| I have seen nine of your charts from the sealed period (I-026) | Nothing was designed from them; recorded for the final review | No more charts dated December 2025 or later |
| Groups share markets; tests are not independent | The "expected by luck" counts are too low | Stated with every result |

---

## 7. What should be done next, and how

### 7.1 In progress now (no step from you)

| Test | State |
|---|---|
| Volume spikes in the last two hours and anywhere in the session → next session (96 versions) | Finished today: 0 passed (table 4.4) |
| Your version: volume in the last 15 minutes → entry at the next open, stop buffer, exit next day; cocoa alone and three groups (64 versions) | Finished today: 0 passed (table 4.4) |
| Day of the week: open/close rules and plain session direction per weekday (435 versions) | Finished today: 0 passed (table 4.4) |
| Day of the week: the 13 price-action setups per weekday on hourly forex and indices (1,725 versions) | Finished today: 0 passed (table 4.4) |
| Reruns of earlier stages on the cleaned data | Running |

### 7.2 Fix the measurement (one step from you, when you are ready)

An export of **1-minute bars with their spread, and tick data where the terminal has it**,
for a short list of markets (cocoa, coffee, sugar, cotton, gold, silver, oil, gas, the main
indices) over 2017–2021. It settles the spread around the break and the old-years spread,
and it lets me build the 1-minute versions you asked for. I will prepare it as a single
step with a ready script.

### 7.3 Where an edge is most plausible, given everything above

1. **Slow trades where costs are a small part of the move.** Daily and 4-hour bars on
   indices, gold and large shares: cost 0.01–0.06 R. This is where results were closest to
   positive. The work: (a) a history-based financing model, because these trades are held
   over many nights; (b) rules that must beat random entries in the same market, not just
   be positive; (c) a small number of definitions, frozen first.
2. **A robot that controls losses on your own trading.** Your trade file shows the edge is
   lost in a few large losers and in positions without a stop. A robot that puts a stop on
   every position, caps the loss per position and per day, and blocks adding to losers
   needs no forecast. It can be specified from your own data, tested on your past trades
   as they were, and run on demo. This is the one direction where the evidence is already
   in favour.
3. **Information that is not in the price bars.** Options positioning levels for indices
   and gold (needs a data key from you, entered through a secure form), futures
   positioning reports, the shape of the futures curve for commodities. Each is a new
   frozen test.
4. **Intraday rules on commodities only if the 1-minute export shows the real cost is far
   below what I charge.** With the present cost figures cocoa needs more than a tenth of a
   day's range per trade to break even.

### 7.4 How any result would be proven (unchanged)

1. Passes both halves of discovery, beats random entries, holds one bar away from the
   break, rerun in the event simulator with financing.
2. Written up as a complete strategy and frozen (phase 4).
3. One run on confirmation data (2019–2022). Must pass the thresholds of 3.5.
4. One run on validation data (Dec 2022 – Nov 2025), then one on the sealed period.
5. Red-team review, then the robot in MetaTrader's tester, then demo on a VPS. No real
   money on my instruction.

### 7.5 What I advise against

- Building or adjusting a bot on the last two years. It would look good there and leave
  nothing to check it with.
- Judging a rule by a recent winning stretch (5.3).
- Tight stops on commodities and metals at this broker (5.1).
- Recovery, hedging and no-stop scaling structures (4.3).

---

## 8. Where everything is

| What | Where |
|---|---|
| Log of every instruction, decision, run and open issue | `run_log.md` |
| The frozen plan (thresholds, splits, budgets) | `PLAN.md` |
| Definitions of every test | `library/00_phase3_programme.md` and addenda 1–7 |
| Registry of every definition tested (basis of N) | `reports/registry.csv` and `reports/registry_stage*.csv.gz` |
| Code, decisions and tables of each test | `research/p3_*/` (each with `findings.md`) |
| Run records with fingerprints | `runs/<run id>/run.json` |
| Simulator and its check against MetaTrader | `sim/`, `tester/` |
| Holding-cost sheet for all symbols | `reports/holding_costs.md` |
| Reading report on setups, context and arbitrage | `reports/Trading setups context and arbitrage.md` |
| Progress bars | `progress.md` |
