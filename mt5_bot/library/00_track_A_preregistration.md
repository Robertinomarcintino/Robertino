# Track A pre-registration — what will be tested for every strategy family

**Status: DRAFT v0.1, written 2026-12-02 before any market data was received.**
It is frozen (version + SHA-256 in `run_log.md`) after the phase-1 inventory fixes the instrument
groups and affordable timeframes, and before the first phase-3 run. After that, any different rule
or parameter is a new variant, logged and counted.

Purpose: phase 3 records how each established strategy family behaves on the Pepperstone data,
with numbers, under identical conditions, so that each idea's own contribution is visible. Writing
the rules and grids down first keeps the search small and honest.

## 1. Common test harness (the same for every entry idea)

| Item | Rule |
|---|---|
| Data | development period only (`PLAN.md` §4), through `research/common/dataloader.py` |
| Volatility unit | `A` = ATR(20), Wilder, on the signal timeframe, using bars up to and including the signal bar |
| Entry | at the open of the bar after the signal bar; real spread for that instrument and hour; commission as measured |
| Protective stop | 2.0 A from entry. 1R = that distance plus costs. If stop and another exit fall in the same bar, the stop is assumed first |
| Exit (neutral) | time exit after `h` bars, or the stop. No target, no trailing. `h` is tied to the idea's lookback and given per family |
| Positions | one per instrument per variant; signals while in a position are ignored |
| Direction | long and short by mirrored rules; results also shown per leg |
| Sizing | 0.5% risk per trade (`PLAN.md` §2) |
| Benchmark | random entries on the same instruments and bars eligible for the idea (same session filter), same number of trades and direction mix, same stop, exit and costs; 1,000 resamples of real bars, seed logged. Reported: idea minus benchmark in mean R per trade, with the benchmark percentile |
| Verdict per family | **genuine** (beats the benchmark above its 95th percentile in at least half of the instrument groups tested and in both halves of the development period), **not genuine**, or **inconclusive** (fewer than 300 trades, or mixed) |

Exit methods and sizing are families of their own (F20, F21); they are tested on fixed entry sets so
that entry and exit effects are not mixed.

Timeframes: standard set M15, H1, H4, D1 (M30 and H4 resampled from real bars). M5 for intraday
families. M1 only for F19. A timeframe is used for an instrument only if the cost map marks it
affordable (`PLAN.md` §5).

Instrument groups (final membership from the inventory, by the symbol path on the server): FX
majors, FX minors, FX exotics, metals, energy, soft commodities, indices, crypto, share CFDs (split
by region if large). A group is tested on a timeframe only with at least 5 affordable instruments.

## 2. Counting (strict reading of `PLAN.md` §8)

- A **definition** = rule + parameters + timeframe + exit horizon.
- **N counts definition × instrument group**, because a candidate includes its group. Every
  definition runs on every eligible group and all results are reported.
- Descriptive studies with no trading rule (distributions, autocorrelation, hour-of-week profiles)
  do not count.
- Long-only and short-only legs are reported for every definition. A direction-restricted candidate
  defined later is a new variant, counted then. Because the legs were seen, the N on leaderboards is
  a lower bound of the real search; the binding protection is the validation limit of 3 candidates.
- Budget: track A about 310 definitions, at most 9 groups → at most about 2,800 of the 5,000.

## 3. Families

`L` lookback in bars, `h` exit horizon in bars. "Std" = M15, H1, H4, D1.

| # | Family | Canonical rule (long side; short mirrored) | Grid | Timeframes | Definitions |
|---|---|---|---|---|---|
| F01 | Breakout trend following | close above the highest high of the previous L bars | L ∈ {20, 55, 100}; h = L/2 | Std | 12 |
| F02 | Moving-average trend | EMA(f) crosses above EMA(s) | (f,s) ∈ {(10,30), (20,60), (50,200)}; h = s/2 | Std | 12 |
| F03 | Time-series momentum | at every L/4 bars: return over L bars > 0 → long | L ∈ {20, 60, 250}; h = L/4 | Std | 12 |
| F04 | Cross-sectional momentum | within the group, rank by L-bar return divided by A; long top third, short bottom third; rebalance every L/4 bars | L ∈ {20, 60, 120}; h = L/4 | H4, D1 | 6 |
| F05 | Mean reversion | close more than k standard deviations below SMA(20) → long | k ∈ {2.0, 2.5, 3.0}; h = 10 | Std | 12 |
| F06 | Range trading | ADX(14) below x and low touches the lowest low of L bars → long | x ∈ {20, 25}; L ∈ {20, 50}; h = L/2 | Std | 16 |
| F07 | Volatility compression → expansion | (a) Bollinger(20,2) width in the lowest p% of the last 120 bars, then close outside the band → follow; (b) narrowest range of 7 bars, then break of that bar's high | p ∈ {10, 20}; (b) fixed; h = 20 | Std | 12 |
| F08 | Pullback and continuation | uptrend (EMA50 > EMA200); pullback (a) close below EMA20, (b) RSI(3) < 20, (c) 3 consecutive lower closes; entry when close exceeds the previous bar's high | 3 pullback types; h = 20 | Std | 12 |
| F09 | Support/resistance and structure | (a) fade first touch of floor-pivot S1; (b) follow close through previous day's high; (c) reject previous day's high (high above it, close back below → short); (d) break of last confirmed swing high (fractal k) with higher-high/higher-low structure; (e) first return to a demand zone (base of ≤ 3 bars with range < 0.5 A before an advance ≥ 2 A within 3 bars) | (d) k ∈ {3, 5}; others fixed; h = 16 | M15, H1, H4 for a–c; Std for d–e | 21 |
| F10 | Candlestick and price action | bullish engulfing; pin bar (lower wick ≥ 2 × body, close in top third); inside-bar break upward; three-bar reversal. Each (i) with the EMA200 trend, (ii) against it | 4 patterns × 2 contexts; h = 8 | H1, H4, D1 | 24 |
| F11 | Oscillators and exhaustion | RSI(14) crosses up through 30; RSI(2) < 10; stochastic(14,3,3) %K crosses %D below 20; MACD(12,26,9) line crosses signal upward; 9 consecutive closes below the close 4 bars earlier | 5 rules; h = 10 | Std | 20 |
| F12 | Volume and tick volume | (a) tick volume > 2 × its 20-bar mean on an up bar → follow; (b) same → fade; (c) previous-day volume profile from M5 bars: fade a move back to the point of control; (d) follow acceptance outside the value area (2 closes) | 4 rules; h = 16 | (a,b) Std; (c,d) M15, H1 | 12 |
| F13 | Session, time of day, day of week, calendar | descriptive: return, range and spread by hour of week, day of week, turn of month. Rule test: effects found on the first half of development, traded on the second half only: buy/sell at fixed hour, exit after 1, 4 or 8 hours, top 5 effects per group by first-half t-statistic | 3 holding times × up to 5 effects | M15, H1 | 30 |
| F14 | Opening range and gaps | opening range of the first m minutes of the instrument's main session: follow the break, exit at session end; gap > 0.5 A at session open: (a) fade, (b) follow | m ∈ {30, 60}; 2 gap rules | M5, M15 | 8 |
| F15 | News and event windows | descriptive: range and spread from 30 minutes before to 120 minutes after high-impact releases. Rules: (a) follow the first 5-minute bar after release, (b) fade it, (c) stay-out filter: effect of removing F01 trades opened within ± 30 minutes | 3 rules; h = 12 | M5 | 3 |
| F16 | Carry and swap | hold the positive-swap side only when (a) always, (b) price above EMA200; rank version: long top third by swap/A within group | 3 rules; h = 60 | D1 | 3 |
| F17 | Correlation, pairs, statistical arbitrage | pairs within a group with 250-bar correlation > 0.8 and cointegration (ADF p < 0.05) on the formation window; trade spread z-score beyond ±e toward 0; hard stop at z = 4; re-form every 60 bars | e ∈ {2.0, 2.5}; h = until z = 0 or 60 bars | H1, H4, D1 | 6 |
| F18 | Grid, martingale, averaging | risk study, not candidates: (a) grid of step 1 A without stop, (b) doubling after each loss, (c) averaging down 3 times with a hard basket stop at 4 A. Reported: drawdown distribution, worst case, time to loss of 50% of equity | 3 schemes | H1, D1 | 6 |
| F19 | Scalping at the spread level | after a 1-minute move > k × A(M1): (a) fade, (b) follow; exit after 5 bars, stop 1.5 A | k ∈ {2, 3} | M1 | 4 |
| F20 | Position sizing and money management | on the fixed F01 (L = 55, D1 and H4) trade list: fixed fractional; volatility target; half-Kelly from the first half applied to the second; pyramiding: add 0.5 unit at each +1R while total open risk ≤ 1R, up to 3 adds | 4 methods × 2 lists | — | 8 |
| F21 | Exit methods | on three fixed entry sets (random; F01 L = 55; F05 k = 2.5), H1 and D1: target at 1R, 2R, 3R; chandelier trail 2 A, 3 A, 4 A; EMA20 trail; half off at 1R then trail 3 A; breakeven at +1R; time exit 10, 40; re-entry after a stop while the signal persists | 12 exits × 3 sets × 2 | H1, D1 | 72 |

Total: about 311 definitions.

Notes
- F04, F16 rank version and F17 are portfolio rules; their benchmark is random ranking / random
  pairs within the same group.
- F13 uses a split inside the development period because picking the best hour and testing it on
  the same data proves nothing.
- F15 needs the economic calendar. MetaTrader 5 holds one (function `CalendarValueHistory`); it will
  be exported from the owner's terminal in the phase-3 batch. Until then F15 is "not yet tested".
- F16 has weak evidence by construction: only today's swap rates exist (`run_log.md` I-003).
- F17 excludes triangular and other quote-level arbitrage: it relies on price-feed timing, which the
  brief rules out.
- F18 schemes (a) and (b) have no hard stop and cannot become candidates (`PLAN.md` §2).
- F19 is screened on M1 bars with measured spreads and is believed only after a real-tick run in the
  Strategy Tester.

## 4. What each family report contains (`library/Fxx_<name>.md`)

Rule as tested; run IDs and data hash; trades, win rate, profit factor, reward-to-risk, mean R, by
group and timeframe, long and short legs; the same for the benchmark; cost share (costs ÷ gross
result); first half vs second half of development; verdict; what it suggests for track B.
Negative results are reported in full.
