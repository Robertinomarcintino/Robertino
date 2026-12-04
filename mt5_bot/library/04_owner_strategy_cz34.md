# The owner's strategy "CZ-EMA-%R 5-Stage Structural Trail [v3.4]": what the code does

Date: 2026-12-03. Written by the lead from the source the owner pasted (owner instruction O-033).
Status: reading note. It describes source code; no market data was used; nothing here is a test
result. The source is kept outside this repository; the rules below are written in the
project's own words so that the test of programme §3u can be built from this note.

Chart timeframe = the timeframe traded. ATR = ATR(14) of the chart. "Scale" = a multiplier set
per market type (see 1).

## 1. Market profile (three multipliers per market type)

| Profile (chosen from the symbol name) | Zone half-width × ATR of the higher timeframe | EMA band half-width × ATR | Stop buffer × ATR |
|---|---|---|---|
| Gold / silver | 0.25 | 0.28 | 0.60 |
| Soft commodities (cocoa, coffee) | 0.28 | 0.32 | 0.72 |
| Energy | 0.26 | 0.30 | 0.65 |
| Indices | 0.28 | 0.30 | 0.62 |
| Crypto | 0.30 | 0.35 | 0.78 |
| Forex | 0.22 | 0.25 | 0.48 |
| Anything else | 0.25 | 0.28 | 0.58 |

## 2. Layer 1: higher-timeframe support / resistance zones

- Higher timeframe: M15 → H4, H1 and H4 → D1, D1 → W1 (chart up to 5 min → H1).
- A swing high (low) of the higher timeframe needs 3 bars to its left and 2 to its right. The
  script reads it from the previous completed higher-timeframe bar, so a swing at bar p is
  used from the open of bar p+3 at the earliest. **No look-ahead.**
- Each new swing price becomes a zone: price ± half-width, half-width = min(0.25 × ATR of the
  higher timeframe (previous completed bar), 1.45 × chart ATR) × profile scale. A new level
  that overlaps an existing zone (within 0.65 half-widths) is merged into it: the zone's middle
  becomes the strength-weighted mean, its half-width 1.15 × the new half-width, strength + 2.
- At most 16 zones. When full, the zone with the lowest score (strength × 20 − 0.15 × distance
  from the close in ATR) is dropped. A zone is never removed because price traded through it.
- Each touch of a zone by a new bar adds 1 to its strength.
- "In support": the bar overlaps a zone and closes above the zone's bottom. "In resistance":
  the bar overlaps a zone and closes below its top. A bar that closes inside a zone is in
  support and in resistance at once; the script does not ask from which side price arrived.
- "Broke resistance up": close above a zone's top with the previous close at or below it
  (mirror for support). The chart draws each zone 250 bars back into the past; the logic uses
  it only from its registration.

## 3. Layer 2: EMA 50 / 200 bands, regime, chop lock

- Bands: EMA50 ± band half-width; EMA200 ± 1.15 × band half-width.
- Bull regime: EMA50 > EMA200, EMA200 has not fallen more than 0.05 ATR over 5 bars, close at
  or above the lower EMA200 band. Bear regime: mirror.
- Chop lock: the 20-bar range is below 2.5 ATR, or (choppiness index(14) ≥ 61.5 and ADX(14) < 20).
- EMA condition (long): no chop, bull regime, and the bar touches the EMA50 band and closes
  above EMA50, or touches the EMA200 band and closes above EMA200.

## 4. Layer 3: %R exhaustion

- Position of the close in the 21-bar range (smoothed, EMA 7) and in the 112-bar range (EMA 3),
  on the %R scale 0 … −100.
- Oversold = at or below −80, overbought = at or above −20.
- Long exhaustion: (both oversold now or within the last 3 bars) and the fast line rising; or
  in a bull regime (fast line oversold now or within the last 2 bars) and rising. Mirror for
  shorts.

## 5. Layer 4: the candle and the grade

- Rejection candle (long): range ≥ 0.38 ATR; close in the top 44% of the bar; a bullish body of
  at least 28% of the range or a lower wick of at least 45%; close above the previous close.
- Rising volume: volume above the previous bar's and at least 0.85 × its 20-bar average (true
  when the symbol has no volume).
- A long signal needs all of: no chop, bull regime, rejection candle, EMA condition. Its grade:

| Grade | Condition (EMA condition always present) | Risk in the script |
|---|---|---|
| A+ | in support and %R exhaustion, close above EMA50, rising volume | 1.25% |
| A | the same without rising volume | 1.00% |
| B | exactly one of: in support, %R exhaustion | 0.75% |
| C | neither, and ADX ≥ 20 | 0.40% |

- At least 10 bars between two long signals. The count restarts at every signal that has
  passed the 10-bar wait, also when that grade is switched off or a position is open; a raw
  signal inside the wait does not restart it. (Corrected 2026-12-04 from the source, lines
  checked by the lead after the port found the difference.)
- With all three layers present but the close not above EMA50, the source gives no grade at
  all: the trade is not taken, not downgraded to B.

## 6. Entry, first stop

- Order at the close of the signal bar when flat; TradingView fills it at the next bar's open.
  The script books the signal bar's close as the entry price and measures R from it.
- Stop (long): the lower of the 6-bar low and the bottom of the support zone in play, minus the
  stop buffer (× 1.05 for grades B and C).
- Size: risk % of equity ÷ stop distance, rounded down to the lot step, but never below the
  minimum lot. On a small account the minimum lot can therefore carry more risk than planned.

## 7. The five stop stages, adds, exits (long; shorts mirror)

1. Initial stop as above. There is no profit target anywhere.
2. Break-even spring: after price has reached +0.70 R (bar high), pulled back (0.35 ATR off the
   peak, or to the upper EMA50 band) without touching the stop, and a bullish bar closes above
   the previous high or in its top 35% and more than 0.15 ATR above the entry: stop to at least
   the average entry + 2 ticks (the lower of the two-bar low − 0.25 ATR and close − 0.35 ATR,
   if that is higher). The source sets this value without comparing it with the stop in
   force, so in rare cases stage 2 lowers the stop (1 to 3 trades per timeframe in the test).
3. Break of structure: close above the highest high of the previous 10 bars, or a zone broken
   upward, with +0.80 R reached: anchor = the broken zone's bottom, else the 10-bar low; stop =
   the higher of anchor − 0.65 ATR and lower EMA50 band − 0.49 ATR, if above the current stop.
4. Higher low: after stage 2, a confirmed swing low (2 bars each side, so known 2 bars later)
   above the average entry with the close above EMA50: stop = the lower of that low and the
   lower EMA50 band, − 0.65 ATR, if higher.
5. Climax: after stage 2, +2.5 R reached, both %R lines overbought and the high more than
   3.2 ATR above EMA50: stop = the higher of the lower EMA50 band and the two-bar low − 0.30 ATR.
- Adds: up to 3 units in total. After stage 2 and a break of structure, a bar that touches the
  EMA50 band or is in support, is a rejection candle, no chop, at least 6 bars after the last
  add: add with risk 0.5625% (0.75 × the B risk); the stop for everything becomes the higher of
  the current stop and (the lower of the 6-bar low and the anchor) − 0.65 ATR.
- Exit: the stop, or an opposite signal of grade A or A+ (close everything).

## 8. Is anything known too early? (look-ahead check)

| Part | Verdict |
|---|---|
| Higher-timeframe zones | Clean: previous completed higher-timeframe bar only. The drawing reaches 250 bars back; the logic does not. |
| EMA regime, chop lock, %R, candle, volume, grade | Clean: closed bars of the chart only. |
| Stage-4 swing low | Clean: used 2 bars after the low, when it is confirmed. |
| Orders | Sent at the close, filled at the next open. Clean. |

The signals do not repaint. What follows is about the backtest around them.

## 9. Where the TradingView backtest and a live account differ

1. **No stop on the fill bar.** The stop order is first sent at the close of the bar on which
   the entry was filled. During that whole bar the backtest position has no stop: a dip through
   the stop that recovers by the close is survived in the backtest and stopped out live.
   Programme §3u measures this by running both versions.
2. **R is measured from the signal close, the fill is at the next open.** Gaps change the real
   risk and the real stop distance.
3. **Costs.** 0.02% commission per side, no spread, no slippage, no overnight financing. The
   trail has no target and holds runners for many bars, so financing matters most where it is
   charged daily (index, metal and share CFDs).
4. **Minimum lot.** The size is never below the minimum lot, so on 1,000 of capital the risk of
   a trade can be well above the stated percentage.
5. **Risk in total.** A+ 1.25% plus two adds of 0.5625% on one market; nothing limits the sum
   over several markets. The project's plan allows 0.5% per trade idea.
6. **Volume.** On CFD and forex feeds volume is tick count; "rising volume" then means "more
   price changes than the bar before".

## 10. Number of chosen constants

Counting only numbers that change which trades are taken or how they are managed: about 45
(3 profile multipliers × 7 profiles; zone merge and score constants; regime slopes; chop
thresholds; %R lengths, smoothing and thresholds; four candle ratios; volume ratio; ADX level;
cooldown; six stage thresholds; ATR offsets of each stage; add spacing and size). The script
calls its grading "data-calibrated". Constants fitted on the same history that the backtest
then shows are the usual reason a backtest looks better than what follows; the only fair test
is on data the constants never saw, with full costs. That is what §3u does: the constants are
taken exactly as they are and nothing is re-tuned.

## 11. Overlap with what the project tested

- EMA50/200 cluster rejection with grades C, B, A, A+ (run P3-0073) was built from the owner's
  verbal description, with different grade conditions (higher-timeframe trend, tick volume,
  sweep first, session, room, ATR): 1,953 tested, 0 passed; A+ −0.201 R in the older half and
  +0.152 R in the newer half (311 trades).
- Structure pyramid with safe adds and break-even (P3-0075): 0 passed; adds work as management
  (the 9.5% of trades that get an add average +2.22 R) and do not rescue the entry.
- Not tested before: this script as written (zones from higher-timeframe swings with merging
  and strength, the %R layer, the chop lock, the five-stage trail, exit on an opposite A
  signal).
