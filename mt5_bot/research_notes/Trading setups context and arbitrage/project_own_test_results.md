# This project's own logged test results (written by the lead, from `run_log.md`)

Status: these are results of logged runs on the project's own data (MT5 broker export, discovery
period up to 2021-12-31, costs = today's spread by hour + commission, cost model cm-mt5-0.1, data
hash `8c1cdac9326c644a`). "Mean R" = average result per trade in units of the initial risk, after
costs. Part A = older period, part B = newer period of the discovery data. A definition "passes"
only if part A has mean R > 0 with weekly t ≥ 3 and enough trades, and part B confirms. Total
definitions × instrument groups tested so far: N = 60,823. Rule survivors: 2 (both long US shares
2020–2021, not better than random entries; not candidates). No candidate exists.

| What was tested (run) | Size | Passed | Key figures (mean R net, part A / part B) |
|---|---|---|---|
| Market states, hour/day/trend/volatility cells (P3-0020) | 28,334 | 0 survivors | — |
| 13 price-action setups: EMA retest, fair value gap, order block, liquidity sweeps, VWAP, exhaustion bar, gap fill, support bounce, break and retest, trend pullback (P3-0028) | 1,845 | 0 | all negative after costs |
| 16 indicator / pattern families (P3-0037) | 2,950 | 0 | RSI(2) pullback −0.031/−0.061; MACD zero cross −0.015/−0.040; Bollinger squeeze −0.037/−0.067; Turtle 20 −0.120/−0.154; Turtle 55 −0.147/−0.205; engulfing −0.048/−0.104; pin bar −0.100/−0.124; inside-bar break −0.159/−0.150; double bottom −0.017/−0.042; head and shoulders −0.024/−0.045; flag −0.060/−0.090. At zero cost several are about zero or slightly positive (RSI(2) +0.023/+0.012; squeeze +0.020/+0.004; double bottom +0.009/−0.009); stop-entry breakouts lose even at zero cost on H1 forex |
| Combinations: agreement of several setups, level confluence, statistical context model (P3-0040, P3-0043) | 1,064 | 0 | — |
| Mirror trades: the opposite side of every setup (P3-0047) | 1,555 | 0 | fading the setups loses as well (costs on both sides) |
| Stop audit (P3-0050) | 9,330 | 2 rule survivors, no candidate | 66.2% of base trades stopped; 38.0% of those later reach the original target vs 38.1% for random entries. Pooled mean R: stop 1 R −0.090; stop 1.5× −0.053; 2× −0.037; 3× −0.024; no stop −0.062 (worst trades −270 R to −628 R). Wider stops lose less per R but never turn positive |
| M15: library, opening-range breakout at 10:00 and 16:30 server time (P3-0051, P3-0052) | 891 | 0 | ORB: 0 of 96 passed |
| Time windows 13–18, 07–10, 00–06 UTC on H1 and M15 (P3-0071) | 3,180 | 0 | H1 base −0.096/−0.114; 07–10 UTC −0.067/−0.090; M15 base −0.156/−0.152; 07–10 UTC −0.123/−0.113 |
| Context grades C/B/A/A+ from six conditions (HTF trend, tick volume ≥1.5×, sweep first, 07–18 UTC, room ≥2 R, ATR above median) on five setups incl. EMA50/200 cluster rejection (P3-0073) | 1,953 | 0 | EMA cluster: C −0.364/−0.228 … A+ −0.201/+0.152 (311 B trades). Support bounce: C −0.161/−0.156 … A+ −0.099/−0.126. High tick volume and the 07–18 UTC window improve every setup in both parts; "room to next level" makes results worse. Daily bars are near break-even for the EMA setup (−0.030/+0.143), M15 is worst (−0.383/−0.294) |
| Structure pyramid: add after each break of structure with the stop trailed under the last swing, safe / equal / no adds, break-even on/off (P3-0075, P3-0076) | 520 | 0 | Best base: safe adds −0.078/−0.027; no adds −0.063/−0.027. 9.5% of trades get an add; those average +2.22 R and only 6.6% of them still lose; the other 90.5% average −0.30 R. Break-even changes ≤ 0.02 R |
| Recovery hedge (zone recovery), 2–4 legs (P3-0074, P3-0077) | 44 | 0 | win rate 65–82%, average win 0.11–0.35 R, average loss −0.7 to −1.9 R; negative before spread in all 12 rules; worst basket −96.85% of the account |
| No-stop scaling into stretched prices; adding to winners on Turtle entries; two-sided entry (P3-0041…P3-0048, P3-0056…P3-0068) | 758 | 0 | high win rates with rare very large losses; adding to winners on breakout entries worse than no adds |
| Confirmed exhaustion: stretch from EMA20 + exhaustion candle; entries none / break / confirmed close / confirmed close + retest; target at the mean and three other exits (P3-0090) | 3,968 | 0 | none −0.085/−0.089; break −0.070/−0.072; confirmed close −0.039/−0.057; confirmed + retest −0.010/−0.065 (zero cost +0.039/−0.003). With high tick volume −0.040/−0.057 vs −0.074/−0.084. Descriptive: the candle's extreme holds 3 bars in 73% of cases vs 34% for equally stretched ordinary bars; mean reached before the extreme breaks 51% vs 18% |
| Portfolio effects (time-series momentum, currency momentum, short-term reversal in shares, pairs, intraday index momentum; P3-0078…P3-0093) | 64 | being verified | not yet logged |
| Owner's own discretionary trades (file-only analysis) | 975 positions | — | win rate 56.7%, profit factor 1.04; 20 largest losers = 59.7% of all losses; positions without a stop = 62.8% of losses; capping losses at 10 median wins would have given profit factor 2.33 (hindsight) |

Patterns observed across all tests:
1. Costs are a large share of every short-horizon result: per trade 0.03–0.09 R on H1+, far more on M15 with tight stops. Many setups are near zero before costs and negative after.
2. Conditions that helped consistently, though never enough: higher timeframe bars (D1 > H4 > H1 > M15), high tick volume on the signal bar, the 07:00–18:00 UTC window, confirmation before entry (exhaustion), wider stops.
3. Conditions that did not help or hurt: "room to the next level", liquidity sweep as a context condition, counting more agreeing signals, break-even stops, adds on weak entries, hedging/recovery structures.
4. Never tested yet: wedges, triangles, sloped channels, trading inside a channel or range from pivot to pivot; session-range models (Asia range → London); calendar/event effects (overnight drift, pre-FOMC, month-end); options-derived levels (no data).
