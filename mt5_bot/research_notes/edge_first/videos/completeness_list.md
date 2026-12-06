# Completeness list: what each video gives and what it leaves out, per strategy

Written by the Market analysis module as a desk task. No market data, no test, no web. Sources: `card_register.md`, the notes and pictures files of the 18 videos, the owner screenshot table, and the three `indicator_logic_*.md` files. Nothing here is a result. No value was guessed or proposed. Where the video leaves a value out, it is listed as MISSING and stays missing.

## How to read this file

- Each entry has three lines: GIVEN IN VIDEO (words, with m:ss time stamps; or pictures, with the pictures file named), GIVEN BY OPEN CODE, MISSING. Every value a computer needs sits in exactly one of the three.
- GIVEN BY OPEN CODE is used only for indicators whose published code was read (Supertrend, AlphaTrend, Ultimate MA, Sling Shot). Each use says which basis applies: the video says default settings, or the video names no setting.
- Indicators not read: Chandelier Exit (everget, not found), OTT, Hull Suite, Nadaraya-Watson, Ultimate RSI, Zero-Lag MA, Quantifica Voss, all AI/ML scripts (quota exhausted, NOT FETCHED). Nothing is taken from them.
- Update 2026-12-06 (O-155): Chandelier Exit by everget has since been read (source pasted by the owner). The entries V13-E and V12-B carry an update line; their cells are left as first written.
- "Examples only" in the register is an evidence label. An entry with a stated rule is listed here even when its evidence is examples only. Entries with no tradable rule (claims, statistics, comparisons) are skipped; they are listed by id in the last section.
- Bars held (YES/NO): daily, 1-hour (4-hour built from them) and 15-minute bars of the broker's instruments up to 2018 (some to 2021); no 1- to 5-minute bars, no futures contracts, no order-book or volume-profile data. Whether the broker offers a given instrument was not checked here. Where the video names no bar size, YES means held bars are not excluded. The video's own test periods often run past 2018-2021; the held bars cannot cover them.
- Time stamps are m:ss from the notes (V02: h:mm:ss). Time zone readings of "New York" for V12 windows other than 9:30 are the notes' reading, not the speaker's words.

## Summary

| Verdict | Count | Entry ids |
|---|---|---|
| COMPLETE | 0 | none |
| COMPLETE ONLY IF DEFAULTS ARE WHAT THE VIDEO USED | 0 | none |
| INCOMPLETE | 75 | V01-A, V01-B, V01-C, V01-D, V01-E, V01-F, V01-G, V02-A, V02-B, V02-C, V02-D, V02-E, V03-A, V03-B, V03-C, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V05-C, V06-A, V06-B, V06-C, V07-A, V07-B, V08-A, V08-B, V09-A, V09-B, V09-C, V09-D, V10-A, V10-B, V10-C, V10-D, V10-E, V11-A, V11-B, V11-C, V12-A, V12-B, V12-C, V12-D, V12-E, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V14-C, V15-A, V15-B, V15-C, V16-C, V16-E, V17-A, V17-D, V17-E, V17-F, V17-G, V18-A, V18-B, V18-C |

No entry is COMPLETE and none is complete on defaults alone. Every entry lacks at least a stop or exit value, an entry price, a market, a bar size, or a cost figure.

Can the rule be run on the bars held? YES: 49 entries. NO: 26 entries.

- NO: V01-A, V01-C, V01-G, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V05-C, V07-A, V07-B, V08-B, V09-B, V12-A, V12-B, V12-C, V12-D, V12-E, V15-A, V15-B, V15-C, V17-E
- YES: V01-B, V01-D, V01-E, V01-F, V02-A, V02-B, V02-C, V02-D, V02-E, V03-A, V03-B, V03-C, V06-A, V06-B, V06-C, V08-A, V09-A, V09-C, V09-D, V10-A, V10-B, V10-C, V10-D, V10-E, V11-A, V11-B, V11-C, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V14-C, V16-C, V16-E, V17-A, V17-D, V17-F, V17-G, V18-A, V18-B, V18-C
- Of the COMPLETE entries that can run on held bars: 0 of 0.

### Missing value that occurs most often

Counted as the number of listed entries that have at least one missing value of that kind.

| Rank | Kind of missing value | Entries | Entry ids |
|---|---|---|---|
| 1 | market/instrument | 69 | V01-C, V01-D, V01-E, V01-G, V02-A, V02-B, V02-C, V02-D, V02-E, V03-A, V03-B, V03-C, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V05-C, V06-A, V06-B, V06-C, V07-A, V07-B, V08-A, V08-B, V09-A, V09-B, V09-C, V09-D, V10-A, V10-B, V10-C, V10-D, V10-E, V11-A, V11-B, V11-C, V12-A, V12-B, V12-C, V12-D, V12-E, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V14-C, V16-C, V16-E, V17-A, V17-D, V17-E, V17-F, V17-G, V18-A, V18-B, V18-C |
| 2 | signal definition | 66 | V01-A, V01-B, V01-C, V01-E, V01-F, V01-G, V02-A, V02-B, V02-C, V02-D, V02-E, V03-A, V03-B, V03-C, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V05-C, V06-A, V06-B, V06-C, V07-A, V07-B, V08-A, V08-B, V09-A, V09-B, V09-C, V09-D, V10-A, V10-B, V11-A, V11-B, V11-C, V12-B, V12-E, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V14-C, V15-A, V15-B, V15-C, V16-C, V17-A, V17-D, V17-E, V17-G, V18-A, V18-B, V18-C |
| 3 | costs | 60 | V01-D, V01-E, V01-F, V01-G, V02-A, V02-B, V02-C, V02-D, V02-E, V03-A, V03-B, V03-C, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V05-C, V06-A, V06-B, V07-A, V07-B, V08-A, V09-A, V09-B, V09-C, V09-D, V10-A, V10-B, V10-C, V10-D, V10-E, V11-A, V11-B, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V14-C, V15-A, V15-B, V15-C, V16-C, V17-A, V17-D, V18-A, V18-B, V18-C |
| 4 | entry price | 55 | V01-A, V01-B, V01-D, V01-E, V01-F, V02-A, V02-B, V02-C, V02-E, V03-A, V03-B, V03-C, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V06-A, V07-A, V07-B, V08-A, V08-B, V09-A, V09-B, V09-C, V09-D, V10-B, V10-C, V11-A, V12-A, V12-B, V12-C, V12-D, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V15-C, V16-E, V17-D, V18-A, V18-B, V18-C |
| 5 | position size | 49 | V01-A, V01-B, V01-D, V01-E, V01-F, V01-G, V02-A, V02-B, V02-C, V02-D, V02-E, V03-A, V03-B, V03-C, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-A, V05-B, V05-C, V06-A, V06-C, V07-A, V07-B, V08-A, V09-A, V09-B, V09-C, V09-D, V10-A, V10-C, V10-D, V10-E, V11-A, V11-B, V14-A, V14-B, V14-C, V15-A, V15-B, V15-C, V16-E, V18-A, V18-B, V18-C |
| 6 | stop | 38 | V01-E, V01-F, V02-A, V02-B, V02-C, V02-E, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V05-B, V05-C, V06-B, V07-A, V07-B, V09-A, V09-B, V09-C, V09-D, V10-D, V10-E, V11-A, V12-A, V12-B, V12-C, V12-D, V14-B, V15-A, V15-B, V16-C, V17-A, V17-E, V18-A, V18-B, V18-C |
| 7 | bar size/timeframe | 31 | V01-A, V01-B, V02-A, V02-B, V02-C, V02-D, V02-E, V03-C, V04-A, V04-B, V04-C, V04-E, V04-F, V09-A, V09-C, V09-D, V10-A, V10-B, V10-C, V10-D, V10-E, V11-A, V11-B, V12-D, V14-A, V14-B, V16-C, V17-E, V18-A, V18-B, V18-C |
| 8 | target | 30 | V02-A, V02-B, V02-C, V02-D, V02-E, V04-A, V04-B, V04-C, V04-D, V04-E, V04-F, V04-J, V07-A, V07-B, V08-A, V09-A, V09-B, V09-C, V09-D, V10-E, V11-A, V11-B, V12-A, V12-C, V14-A, V16-C, V16-E, V18-A, V18-B, V18-C |
| 9 | indicator settings | 23 | V01-D, V10-A, V10-C, V10-E, V12-B, V12-C, V12-D, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V15-B, V18-A, V18-B, V18-C |
| 10 | time zone/session | 21 | V01-A, V01-B, V01-G, V04-E, V05-A, V05-C, V06-A, V06-B, V07-A, V08-A, V08-B, V09-B, V12-A, V12-B, V12-C, V12-D, V12-E, V15-B, V17-A, V17-F, V17-G |
| 11 | level/swing/zone definition | 21 | V02-B, V02-D, V02-E, V03-A, V03-B, V03-C, V04-B, V05-A, V05-B, V05-C, V07-A, V07-B, V08-A, V08-B, V09-A, V09-B, V09-C, V10-D, V11-B, V15-A, V16-C |
| 12 | test period | 18 | V09-A, V09-B, V09-C, V10-A, V10-B, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K, V14-A, V14-B, V15-A |
| 13 | ATR length | 17 | V06-A, V10-A, V10-B, V10-C, V10-D, V12-A, V12-D, V13-A, V13-B, V13-D, V13-E, V13-F, V13-G, V13-H, V13-I, V13-J, V13-K |
| 14 | exit | 14 | V01-F, V03-A, V03-C, V04-A, V04-E, V05-A, V08-A, V10-A, V10-D, V10-E, V15-A, V18-A, V18-B, V18-C |
| 15 | higher-timeframe reading | 4 | V12-A, V12-B, V12-C, V12-D |

'Signal definition' and 'level/swing/zone definition' are bundles of different undefined terms (for example how wide is a wide range, what a touch is), not one single value. Single values that recur most: the market or instrument itself, cost figures, the entry fill price, position size, the stop distance, and the ATR length behind a stop (V06-A, V10-A to V10-D, V12-A, V12-D, V13-A, V13-B, V13-D to V13-K).

## Entries

### V01-A | video uJOXkz3qgw8 | Claude pair: USD/JPY buy 9:30 / close 9:55, sell 9:55 / close 10:30 Tokyo, set dates

| Part | Content |
|---|---|
| GIVEN IN VIDEO | USD/JPY (9:31-9:36). Dates 5/10/15/20/25/30; weekend date moves to the Friday before; no 30th in February (15:43-15:59). Tokyo time (15:43-16:23). Buy 9:30, close 9:55; sell 9:55, close 10:30 (16:00-16:14). Stop 0.5% of entry price each (16:12-16:14). No target other than the clock exit. Lots per $10,000: 1.7 buy, 0.7 sell (16:29-16:39). Costs of the unseen run: spread 0.1 pip, $3.50 per lot, no slippage (17:30-18:09). Period of the video's test: unseen 2021 to Nov 2026 (1:45-1:49; 12:21), whole strategy only. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | bar size/timeframe: bar size used; entry price: execution price (open, close of bar); time zone/session: daylight-saving handling of Tokyo time; time zone/session: rule for the 30th falling on a weekend or Japanese holiday; signal definition: 'a few more rules' said to be in the code (10:26-10:31); position size: lot scaling with account growth and rounding |

Verdict: **INCOMPLETE**. Run on bars held: **NO - 9:55 is not a bar edge on 15-minute or 1-hour bars; needs 1- to 5-minute bars**.

### V01-B | video uJOXkz3qgw8 | Claude: EUR/USD short every weekday, 9:00 to 13:00 London

| Part | Content |
|---|---|
| GIVEN IN VIDEO | EUR/USD (10:15). Every weekday (10:15; 16:16). London time. Sell 9:00 (16:16-16:21), close 13:00 (16:16-16:29). Stop 1% of entry price (16:16-16:29). About 0.6 lots per $10,000 (16:29-16:39). Costs of the unseen run as in V01-A (17:30-18:09). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | entry price: sell time is in doubt: caption at 10:17-10:19 says 1:00 a.m., later words say 9:00 (the owner must confirm; not resolved by the words); bar size/timeframe: bar size used; entry price: execution price; time zone/session: daylight-saving handling; holiday handling; signal definition: 'a few more rules' in the code (10:26-10:31); position size: scaling and rounding |

Verdict: **INCOMPLETE**. Run on bars held: **YES - 9:00 and 13:00 London fall on 15-minute and 1-hour bar edges (broker clock to London mapping needed)**.

### V01-C | video uJOXkz3qgw8 | Claude switch: stop a trade when its paper record of the last two years is a loss

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Per trade, keep a paper record on all days; if the last two years add up to a loss the trade stops; it restarts when the sum turns positive (16:41-17:10). Applies to each of the three Claude trades (16:55-17:08). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: units of the sum (pips, money, percent); signal definition: how often it is re-checked; whether the window slides daily or by trade; signal definition: behaviour in the first two years; signal definition: whether skipped days count as trades; market/instrument: needs the base trades V01-A / V01-B, which are themselves incomplete |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs the V01-A leg, which needs 1- to 5-minute bars**.

### V01-D | video uJOXkz3qgw8 | Grok: Nasdaq in three thirds on 50, 150, 200-day averages

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Nasdaq, daily (2:59-3:01). A third invested while the index is above each of the 50, 150 and 200-day averages (3:07-3:20). Sell that third on a close below its average, buy back on a close above (3:21-3:27). No stop, no short, no leverage (3:28; 6:06-6:12). About 20 trades a year (3:30). Equal thirds: picture only (pictures_uJOXkz3qgw8). Period of the video's test: unseen 2021 to Nov 2026 (1:45-1:49). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | indicator settings: type of average (simple or other); market/instrument: Nasdaq product; entry price: execution price (close or next open); costs: costs (said included, amounts not given); position size: interest on idle cash |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars, if the broker holds a Nasdaq index series**.

### V01-E | video uJOXkz3qgw8 | Gemini: buy the day that closes in the bottom fifth of its range (S&P 500, Nikkei)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | S&P 500 and Nikkei, daily (5:01; 5:30-5:38). Split the day's range in five; close in the bottom fifth: buy (5:03-5:10). Next day: exit if it closes in the upper half of its range, otherwise exit after the next day (5:12-5:24). An 'emergency stop' exists (5:26-5:28). Size scaled so training max drop is 34.0% (5:58-6:12). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | entry price: entry price and time; stop: size of the emergency stop; market/instrument: products; position size: size factor; costs: costs; signal definition: whether trades may overlap; exact meaning of the exit sentence (notes call the reading not fully clear) |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars, if the broker holds both indexes**.

### V01-F | video uJOXkz3qgw8 | Gemini gold variant: buy after a strong day (reversed dip rule)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Gold, daily; the dip rule reversed: buy after a strong day to capture momentum (5:37-5:41). Nothing else. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: what a 'strong day' is; entry price: entry price; exit: exit; stop: stop; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars, if the broker holds gold**.

### V01-G | video uJOXkz3qgw8 | ChatGPT: opening-range breakout, first 30 minutes, 5-minute bars (S&P 500, DAX)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | S&P 500 and DAX (8:13-8:18). 5-minute candles (picture '1 candle = 5 minutes'). Range = high and low of the first 30 minutes (8:18-8:25). If price rose in those 30 minutes, buy at the close of the first 5-minute candle above the range (8:24-8:41); shorts mirrored. Stop on the opposite side of the range (8:32). No profit target (8:34). Close 2 h 30 min after the open (8:35-8:37). Period of the video's test: unseen 2021 to Nov 2026. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: product (cash, futures, CFD); time zone/session: session open times and time zones per index; signal definition: how 'price rose' is tested; signal definition: 'a few more filters' in the code (8:42-8:47); position size: size scaling factor; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 5-minute bars**.

### V02-A | video 3T0IUQRdNdo | Fair value gap return, plain

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Gap = three candles whose outer wicks do not overlap; enter when price returns to the near edge of the gap (FVG section 01:08:28-01:19:50). Stop 'just below the area' is said for the flipped-zone model (01:49:34); target 'at least three times' the risk, placed at the next logical high (02:01:51-02:02:05), said for the order-block model. Neither is tied to the plain gap rule. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: market (examples only: any forex pair, gold, one share); bar size/timeframe: timeframe; signal definition: minimum gap size; maximum age of the gap; entry price: entry at edge or after rejection; stop: stop distance; target: target; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no bar size; held bars not excluded**.

### V02-B | video 3T0IUQRdNdo | Fair value gap inside premium/discount (50% line of a swing)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | As V02-A; long only below 50% of the swing, short only above (01:08:28-01:19:50). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | level/swing/zone definition: which swing sets the 50% line; market/instrument: market; bar size/timeframe: timeframe; signal definition: minimum gap size; maximum age; entry price: entry at edge or after rejection; stop: stop distance; target: target; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no bar size**.

### V02-C | video 3T0IUQRdNdo | Order block return (last opposite candle before a strong move)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Bullish block = last down candle before a strong up move (mirror for bearish); 50% level of the candle used; confirmed when a later candle trades through the candle's high (low) (order block model 01:57:46-02:03:00). Direction with the higher-timeframe trend (00:05:15-00:05:42). Stop 'just below a recent swing low', room to breathe (02:01:39-02:01:50). Target at least three times the risk, at the next logical high (02:01:51-02:02:05); half off at the first target (02:02:05-02:02:15). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: what a 'strong move' is; look-back; bar size/timeframe: timeframe pair (hourly shown as example only); entry price: entry at touch, midpoint or after confirmation; stop: stop distance and swing definition; target: which level wins when three-times-risk and the next high differ; signal definition: expiry of the block; market/instrument: market; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no fixed bar size**.

### V02-D | video 3T0IUQRdNdo | Structure flip entry: break, change of character, pullback into last opposite zone

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Sequence: structure break one way, change of character the other way, mark the last opposite area before it, wait for the pullback, enter on a candle with higher volume than previous candles (01:47:29), stop just below the area (01:49:34) (Model A 01:45:30-01:57:46). Short mirrors. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | level/swing/zone definition: swing definition; close or wick; bar size/timeframe: timeframe(s); level/swing/zone definition: width of the 'last area'; signal definition: 'higher volume' threshold and which volume (FX volume is a tick count); target: target; signal definition: time limit for the pullback; market/instrument: market; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no bar size; volume would be tick volume**.

### V02-E | video 3T0IUQRdNdo | Sweep of a named level, close back inside, traded as reversal

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Levels named: previous day or week high/low, Asian range, equal highs/lows (examples at 01:26:32 and 01:33:01, London open). Price pierces the level and closes back inside; trade the reversal. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; level/swing/zone definition: which level(s); how far beyond counts as a sweep; signal definition: how long to wait for the close back; entry price: entry; stop: stop; target: target; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no bar size**.

### V03-A | video crjn6IanPcc | Stopping volume: wide down day on extreme volume closing in upper half, buy after green confirming day

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Wide-range down candle, extreme volume, close in the upper half (6:31; 6:39). Next candle closes green on lower volume: enter, long (6:52-6:55). Daily chart in the walk-through (21:18). Stop below the climax low: stated only in the stacked walk-through (23:41). Target previous swing high: stated in the absorption example (3:58). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: how wide is 'wide range'; 'extreme' volume (percentile and look-back); signal definition: which volume (the video does not say; FX/CFD volume is a tick count); entry price: exact entry price; level/swing/zone definition: swing high definition; exit: maximum holding time; market/instrument: market (shares in examples); position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars; volume would be tick volume**.

### V03-B | video crjn6IanPcc | Quiet pullback in an uptrend: three quiet down days, then green day with decent volume

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Uptrend; three down days with falling volume, third day tiny with near-zero volume; then a green day with 'decent volume'; long, 'by the open of the next day' (wording ambiguous) (10:37-10:45). Stop below the day-three low; target previous high (10:45-10:52). Daily chart (21:18 is the walk-through only). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: what makes an uptrend; signal definition: 'below average', 'essentially zero', 'decent' volume; 'tiny' range; entry price: open of the green day or of the day after; level/swing/zone definition: previous high definition; signal definition: which volume; market/instrument: market; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars; volume would be tick volume**.

### V03-C | video crjn6IanPcc | Absorption: high volume, small candle with long lower wick at support, buy

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Candle with high volume, tiny range, long lower wick at support; 'I go long there' (3:56-3:58). Stop below the wick; target previous swing high (3:56-3:58). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | level/swing/zone definition: the 'key level / support' (by eye in the video); signal definition: volume look-back and level; range threshold; wick length; entry price: exact entry bar and price; level/swing/zone definition: swing high definition; exit: holding limit; short side; market/instrument: market; bar size/timeframe: timeframe; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no bar size; volume would be tick volume**.

### V04-A | video RSwPo0iS-uo | Day bias from the open against yesterday's value area

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Compare the open with yesterday's value area: above with no seller response = expansion up; below = expansion down; inside = rotation, trade the edges (16:35-19:05; 17:41-18:01; 18:25-19:04). futures, New York cash session 9:30-16:00 (11:22-11:40; 30:26); value area = 70% of volume of yesterday's cash session. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: instrument (futures product); bar size/timeframe: chart bar size; signal definition: what 'no response' means; how the value area is computed; entry price: entry (bias only, no trade rule); stop: stop; target: target; exit: holding time; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V04-B | video RSwPo0iS-uo | Failed auction at the value edge: out of value, back in, trade to the other side

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Price outside value area high or low, then back inside; trade across to the other side; may hold through the point of control (36:35-36:47; 29:50-30:05). futures, New York cash session 9:30-16:00 (11:22-11:40; 30:26); value area = 70% of volume of yesterday's cash session. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: how far outside; how many bars; what counts as 'back in'; entry price: entry price or trigger; target: exact target; stop: stop distance; level/swing/zone definition: which value area (yesterday, range, weekly); market/instrument: instrument; bar size/timeframe: bar size; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V04-C | video RSwPo0iS-uo | Acceptance outside value: stays outside with volume building, trade with it

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Price outside the value area and staying, volume building there; trade in that direction (36:47-36:57; 30:21-30:30). futures, New York cash session 9:30-16:00 (11:22-11:40; 30:26); value area = 70% of volume of yesterday's cash session. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: time or volume threshold for 'accepted'; entry price: entry; stop: stop; target: target; signal definition: whether a first retest is required; market/instrument: instrument; bar size/timeframe: bar size; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V04-D | video RSwPo0iS-uo | Value migration over days as a trend filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Compare each day's value area with the day before: higher = buyers, lower = sellers, overlapping = balance; direction decides which edge to trade (16:35-19:05; 32:36-33:00). Daily profiles, futures. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: how many days; how to measure higher; amount of overlap; entry price: entry (filter only); stop: stop; target: target; market/instrument: instrument; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V04-E | video RSwPo0iS-uo | Trade the edge of yesterday's value in the bias direction

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Buyers in control: buy at value area low or a dip into a low volume node; sellers: sell at or above value; 'trade the first test' (32:36-33:00; 34:44-34:50). Partial profit and trailing at the first untouched point of control, then the other edge (33:25-34:15). Stop beyond the value edge (32:17-32:30). futures, New York cash session 9:30-16:00 (11:22-11:40; 30:26); value area = 70% of volume of yesterday's cash session. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | entry price: entry order type and trigger (only watch for a reaction, 39:56); stop: stop distance in points or ticks; target: target when no point of control is ahead; exit: share of partial; trail rule is not fixed; time zone/session: time window; signal definition: second or third test; market/instrument: instrument; bar size/timeframe: bar size; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V04-F | video RSwPo0iS-uo | Low volume node as a sell or buy zone

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Bearish bias with a low volume node above: expect rejection of a rise into it; bullish mirror. Wait for a jab into the node and reversal (24:52-25:38; 26:51-27:20). Stop at the jab extreme (27:10-27:40). Target next high volume node (28:25-28:35). Futures. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: definition of a low volume node (volume threshold, price width); entry price: entry trigger; stop: stop distance; target: target definition; signal definition: what to do if price is accepted inside the node; market/instrument: instrument; bar size/timeframe: bar size; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V04-J | video RSwPo0iS-uo | Overnight position and the cash open: expect an early pullback

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Overnight session 18:00 to 9:30, cash open 9:30 New York; if nearly all overnight trading was above yesterday's close, expect an early cash-session pullback; with a low volume node and bearish bias, sell the bounce into the node at the open (card V04-J in the notes; time stamp not copied into the register). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: the 'almost all' threshold; signal definition: how long the early pullback lasts; entry price: entry; stop: stop; target: target; market/instrument: instrument; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs volume-by-price or tick data; the project holds none**.

### V05-A | video kJyooWDFXyk | Range after a push: fake break out, back inside, enter long

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Strong push (P or B), box high to low of the sideways area, valid with three touches (3:58-4:57). Price breaks out, fails, returns inside; enter long at once; stop just below the low of the fake break; hold past the top of the range; prefers long side (6:38-7:18). First target edge of the next fair-value area (7:51-8:22). Maker's demo: limit at the zone edge after a candle closed inside (10:27-11:07). Trailing: stop below each new P (7:41-7:49). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: market (futures implied); signal definition: size of a 'strong push'; level/swing/zone definition: minimum range length; touch tolerance; wick or body; exact range drawing rules (withheld by the trader, 8:57); entry price: entry price differs: 'right there' (6:47) versus limit at the edge (10:46); which is the rule is not given; position size: risk per trade (3:37-3:54); exit: break-even rule of the trader; partial shares; time zone/session: session or clock window; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - execution on 3- or 5-minute bars (decision chart 15-minute, picture 4-hour)**.

### V05-B | video kJyooWDFXyk | Range breakout with confirmation: close outside, return to test edge, next candle closes beyond

| Part | Content |
|---|---|
| GIVEN IN VIDEO | A candle closes outside the range; price returns to test the edge; the next candle closes beyond the breakout candle; enter, usually with a limit order (6:09-6:37). Stop on structure (7:21-7:39); target next fair value (7:51-8:22). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | level/swing/zone definition: range values as in V05-A; signal definition: how close the return must be; entry price: limit price; stop: stop distance (structure only); position size: risk per trade; market/instrument: market; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - execution on 3- or 5-minute bars (decision chart 15-minute, picture 4-hour)**.

### V05-C | video kJyooWDFXyk | Range trade: limit order at bottom of a valid range, target the top

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Valid range (three touches); limit order at the bottom, target the top (or mirror); no partials; stop on a structure level (5:41-5:55). Skip if the range completed in the evening because eight hours unwatched is too long (6:00-6:06). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | stop: stop level (structure, no number); time zone/session: clock time of 'evening'; level/swing/zone definition: which range sizes; signal definition: what happens if the range breaks; position size: size; market/instrument: markets; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - execution on 3- or 5-minute bars (decision chart 15-minute, picture 4-hour)**.

### V06-A | video H_w4c63UF2c | 20-day-high breakout, long only, 2 ATR fixed stop + 10-day-low trailing (overnight)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Buy above the highest price of the last 20 days (3:53-4:01; screen: 'highest high'). Fixed stop 2 ATR(20 days) below entry, never moves (4:12-4:21). Trailing stop at the lowest price of the last 10 days, recalculated daily (4:22-4:32). Exit at first hit; no take profit (4:06-4:36). No pyramiding (5:30-5:41). Risk 2% of high-water-mark equity per trade (5:40-5:50). five markets: S&P 500, Nasdaq, gold, silver, Bitcoin (5:11-5:16); long only (5:19-5:28); levels update once a day at 5:00 p.m. New York (9:21-9:25). Costs: spread and financing included, commission not given (6:50-7:40). Period: 2016 to 2026 on screen, 'nearly 11 years' in words (5:11; 6:50). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: contract or feed per market; signal definition: which price (high or close) sets the extremes; whether today is included; entry price: order type and fill price; gap handling; ATR length: ATR type (simple or smoothed); signal definition: re-entry rule after an exit; position size: how risk is measured, rounding, total open risk cap, margin; time zone/session: daylight-saving; weekend and holiday handling; costs: commission and spread/financing values per market |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily levels with a 17:00 New York boundary can be rebuilt from 1-hour bars; Bitcoin and silver availability not checked; held bars end 2018-2021, video period is 2016-2026**.

### V06-B | video H_w4c63UF2c | As V06-A, day-trading version: flat 16:30 to 18:00 New York, reopen if above stop

| Part | Content |
|---|---|
| GIVEN IN VIDEO | All of V06-A, plus close any open trade at 4:30 p.m. New York; at 6:00 p.m. reopen if price is still above the stop (7:11-7:27). Time zone New York (7:14; 7:27). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | stop: which stop is meant at the reopen (fixed, trailing or closer); signal definition: whether the reopen is a new trade; whether the stop is re-based; costs: how the spread is charged at close and reopen; time zone/session: early-close days, weekends, Bitcoin; daylight saving; signal definition: gap below the stop during the break; market/instrument: all values missing in V06-A |

Verdict: **INCOMPLETE**. Run on bars held: **YES - 16:30 and 18:00 New York are 15-minute bar edges; held 15-minute bars end 2018-2021**.

### V06-C | video H_w4c63UF2c | The five markets as one portfolio with the same risk setting

| Part | Content |
|---|---|
| GIVEN IN VIDEO | V06-A or V06-B on all five markets with the same risk setting; about 32 trades a year in total (screen) (11:51-12:28). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: how overlapping signals are handled; position size: cap on total risk or margin; signal definition: correlation rules; order of filling simultaneous signals; market/instrument: all values missing in V06-A |

Verdict: **INCOMPLETE**. Run on bars held: **YES - as V06-A**.

### V07-A | video RxAi1LsRIfE | Reversal bar at a level that reacted several times before, aggressive entry

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Teaching chart: S&P futures, 5-minute (6:05; 'asset and time frame do not matter' 6:09-6:12). Level = box around wicks of two or three candles, dragged left to count earlier reactions: examples four and five (11:42-12:24; 12:19; 14:22). Reversal candle at the level (16:30-16:35); aggressive entry when the candle breaks the previous candle (17:29; 19:09-19:14). Stop under the low of the day (17:37) or under the wick (21:35). Target back to the origin of the fall (17:40-17:44). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | level/swing/zone definition: minimum reaction count (examples 3 to 5), look-back length, box width; signal definition: step 1: failed textbook pattern is judged by eye (5:04-7:30); entry price: exact entry price (open, close, break of previous high); stop: distance: 'low of the day so far' can be far from entry; target: start point of the pattern as a rule; market/instrument: market for the rule; time zone/session: time of day; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - the video's chart is 5-minute; held bars are 15-minute or longer**.

### V07-B | video RxAi1LsRIfE | Same as V07-A, conservative entry: one more candle

| Part | Content |
|---|---|
| GIVEN IN VIDEO | As V07-A, but wait for the complete failure of the breakout candle, i.e. one more candle (17:56-18:01; 19:44-19:57). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: what the extra candle must do; level/swing/zone definition: everything missing in V07-A (count, look-back, zone width); entry price: entry price; stop: stop distance; target: target rule; market/instrument: market; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - as V07-A**.

### V08-A | video ouP1g21Tz-Y | Four-line method, three-candle entry on 15-minute bars

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Four lines: previous day high and low, plus the first higher high / lower low beyond them. 15-minute chart only (2:04-2:08). Do nothing between the lines (3:20; 4:22). Candle 1 (opening candle) drives into a line (4:12-4:19); candle 2 closes back inside (4:30-5:01); enter when a later candle trades above candle 2's high (5:04-5:10); stop below candle 2's low (5:19); target the opposite side of the range, the swing line if it keeps going (5:36-5:44); hold while the level holds (6:05-6:15); short is the flipped mirror (6:17-6:30). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: markets ('almost every instrument', 3:31); time zone/session: which session defines 'the open' and 'previous day'; time zone; end-of-day exit; level/swing/zone definition: how the swing line is found by a rule; signal definition: what counts as 'runs into' the line; whether candle 3 or 4 may confirm; entry price: order type, entry price; target: partial profit or hold to the swing; position size: size; costs: costs; exit: time stop, break-even, trailing |

Verdict: **INCOMPLETE**. Run on bars held: **YES - 15-minute bars are the video's own bar size; session clock must be fixed first**.

### V08-B | video ouP1g21Tz-Y | Gap-day variant: pre-market high and low replace yesterday range

| Part | Content |
|---|---|
| GIVEN IN VIDEO | If the open is beyond yesterday's high or low, use the pre-market high and low as range lines, find swings beyond them, then the V08-A entry (9:47-9:51). Stocks mentioned (9:47). |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | signal definition: size of gap that triggers it; time zone/session: pre-market hours and time zone; level/swing/zone definition: how swings are found; wide pre-market range; market/instrument: whether stocks only; entry price: all missing items of V08-A |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs pre-market bars; not held for most of the broker's forex/futures sets**.

### V09-A | video 6K2lZiXUEto | ICT Turtle Soup: break of higher-timeframe key high/low, snap back, structure break entry

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Mark key highs and lows on the higher timeframe ('always one above your current chart') (1:41-1:55; 1:44-1:59). Price breaks beyond one and snaps back; on the entry timeframe price breaks a recent swing the other way; enter (1:55-2:26). Stop beyond the sweep (2:23; 2:46). Short target 'same one to two', read in the notes as 1:2 (2:50); long target 'above'. No time of day (5:05-5:13). Example Apple, 30 minutes: 62 entries, 44 wins (4:43-4:57); period and costs not given. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: market; bar size/timeframe: entry and higher timeframe pair (a panel shows 1 hour, not said in words); level/swing/zone definition: definition of a 'key' level; signal definition: size of the break; time limit to snap back; structure shift definition; entry price: entry price; stop: stop distance beyond the sweep; target: long target value; position size: size; costs: costs; test period: test period |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no fixed pair; 15-minute and 1-hour bars held**.

Update 2026-12-06 (O-172, D-129): "no indicator code read" above was wrong. The script was read on 2026-12-05 (`../ICT_three_setups_rules.md` Setup 1) and its source is now held (owner's paste). GIVEN BY OPEN CODE: the range = highest high and lowest low of the last (higher-timeframe minutes / chart minutes) bars, frozen when the previous trade has closed; a break = any wick beyond it; entry = break of the 10-bar extreme the other way, at that level; stop = the 10-bar extreme plus or minus 3.5 x ATR(5) (Risk "Low", the default); target = 0.9 of the risk; one trade at a time; no expiry; no hours. GIVEN BY THE VIDEO'S PANEL: Entry Method Adaptive (not the default Classic), swing length 10, higher timeframe 1 hour, Wick, Dynamic. New points: in Adaptive the side is not decided by which side was broken but by which side has won more so far in the script's own window; the script's target (0.9 of the risk) is not the "one to two" of the hand rule. Still missing: the Risk value in the video's panel (not readable); market; costs; size. History: I-050.

### V09-B | video 6K2lZiXUEto | ICT Silver Bullet: sweep, structure shift, enter inside fair value gap in three windows

| Part | Content |
|---|---|
| GIVEN IN VIDEO | 5-minute chart or lower only (5:37-5:44). Windows: New York 10:00-11:00, New York 14:00-15:00, London 3:00-4:00 (5:51-5:58). Mark recent swing highs and lows; one side swept (6:10-6:19); structure shift, then a fair value gap; entry triggers inside the gap (6:20-6:43). Stop beyond the sweep (6:43; 6:59). Force-close at the window end (7:54-8:05). Example crude oil 5 minutes: 14 entries, 11 wins (8:38-8:53); period, costs not given. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | time zone/session: time zone in words (labels NY and LDN on screen only); market/instrument: market; level/swing/zone definition: how swings are marked; structure shift definition; signal definition: gap definition and minimum size; one trade or more per window; entry price: entry level inside the gap; target: reward-to-risk ('defined', value not given); stop: stop distance; position size: size; costs: costs; test period: test period |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 5-minute or finer bars**.

Update 2026-12-06 (D-129): "no indicator code read" above was wrong. The script (ICT Silver Bullet, Flux Charts, version 1.0) was read on 2026-12-05; its rules as coded are in `../ICT_three_setups_rules.md` Setup 2. The text itself was not kept and is to be read again by its known id. The verdict on bars (5-minute or finer needed) stands.

### V09-C | video 6K2lZiXUEto | ICT Unicorn: fair value gap inside a same-direction breaker block

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Breaker block = old order block broken and flipped; a fair value gap inside it in the same direction; entry the moment both overlap (9:38-10:32), or after one more retest ('require retracement', 11:24-11:37). Stop beyond the zone (10:34; 10:50) or at the latest major swing (11:42-11:46). Example Tesla 1 hour: 8 entries, 6 wins (12:20-12:33); period, costs not given. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe as a rule; level/swing/zone definition: order block definition; when a block counts as broken; signal definition: gap size; entry price: entry price; target: reward-to-risk ('defined'); stop: stop distance; position size: size; costs: costs; test period: test period |

Verdict: **INCOMPLETE**. Run on bars held: **YES - 1-hour bars held (video's example is 1 hour)**.

Update 2026-12-06 (D-129): "no indicator code read" above was wrong. The script (ICT Unicorn, Flux Charts, version 3.0) was read on 2026-12-05; its rules as coded are in `../ICT_three_setups_rules.md` Setup 3, its source is held (manifest row 18), and it was run once as coded, all defaults, on one-minute bars of two markets in P3-0191. That run was not on the video's example (Tesla, 1 hour) and its rebuild has not been compared with the platform.

### V09-D | video 6K2lZiXUEto | Three-confirmation rule: order block tapped, gap filled, break of structure

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Price taps an order block, a gap forms and is filled, then a break of structure; enter when all three line up; stop below the gap (long) or above the order block (short); target 'a level above/below' (13:49-14:42). One example from the maker's paid product. |
| GIVEN BY OPEN CODE | none (no indicator code read for this rule) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; signal definition: time limits between events; definitions of the terms; stop: stop distance; target: target; entry price: entry price; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no bar size**.

### V10-A | video jK1LxA9kJ_U | SuperTrend AI colour as side, AI Trend Detector triangle as trigger, 1.5 ATR stop, 3 ATR target

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Side from SuperTrend AI colour: teal longs only, red shorts only (11:44-11:54). Trigger: a triangle in that direction, cyan when the oscillator turns up inside the zone below 18, purple when it turns down inside the zone above 65 (10:41-11:02; 11:54-12:01). Enter on the close (12:02-12:05). Stop 1.5 ATR (12:05-12:08); target 3 ATR (12:08-12:11). Video tests only on 180 simulated BTC-style charts of 900 candles (description; on-screen caption). |
| GIVEN BY OPEN CODE | none (indicator code of the maker named here was not fetched: indicator_logic_C_ai_set.md says NOT FETCHED) |
| MISSING | market/instrument: market; bar size/timeframe: bar size; ATR length: ATR length; which bar its ATR is taken on; indicator settings: settings of both indicators; the oscillator's network internals are not published (description); signal definition: what 'turns up' means in numbers; SuperTrend AI score threshold; exit: exit if neither stop nor target is hit; time stop; position size: size (advice only: 0.5% to 1%); costs: costs; test period: real-data period |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any real OHLC bars; the network cannot be reproduced without unpublished internals**.

Update 2026-12-06 (O-160): the source of AI Trend Detector by Alien_Algorithms is now held (indicator_logic_C section 4); its defaults equal the numbers the video states. Two things stand in the way of a test (I-048): the network itself is in two imported libraries whose source is not held, and the script trains only inside the last 1,000 bars before the chart's last bar, so its past triangles depend on the loading day and no history over years exists. SuperTrend AI (the side of this setup) is still not read.

### V10-B | video jK1LxA9kJ_U | SuperTrend with clustered factor: nine factors scored, best group averaged, skip low scores

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Nine SuperTrends with factors 1 to 5 step 0.5; scored on recent candles; k-means into three groups; average of the best group is the line; each flip prints a 0 to 10 score; skip low scores; line used as trailing stop; memory 10 (7:44-9:36). Skip below 4 (8:48-8:58). Video tests only on 180 simulated BTC-style charts of 900 candles (description; on-screen caption). |
| GIVEN BY OPEN CODE | none (indicator code of the maker named here was not fetched: indicator_logic_C_ai_set.md says NOT FETCHED) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; entry price: entry and exit rule behind the 41% / 36% figures; ATR length: ATR length; signal definition: score formula and scaling to 0-10; signal definition: cut for 'low' other than 4 and above; costs: costs; test period: real-data period |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any real OHLC bars**.

### V10-C | video jK1LxA9kJ_U | Hull MA length 14 with 2 ATR shield as trailing line and trend flip

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Hull moving average length 14, shield 2 times ATR; in an uptrend the line only moves up; trend flips when price closes through the shield; longs only while green, shorts only while red, line is the stop, exit on a close beyond it (3:47-4:54). Noise multiplier 3 as alternative (5:20-5:32). Video tests only on 180 simulated BTC-style charts of 900 candles (description; on-screen caption). |
| GIVEN BY OPEN CODE | none (indicator code of the maker named here was not fetched: indicator_logic_C_ai_set.md says NOT FETCHED) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; ATR length: ATR length; indicator settings: which price the Hull uses; shield placement relative to the Hull line; entry price: entry timing after a flip; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any real OHLC bars**.

Update 2026-12-06 (O-164): the source of AI Neural Trend Predictor by identityKa is now held (indicator_logic_C section 6). GIVEN BY OPEN CODE: Hull average of the close over 14, shield 2.0 x ATR(14), the trailing and flip rule, BUY / SELL = the flip. Indicator settings and the signal definition are no longer missing. Market, bar size, stop, exit and costs of the video stay missing where the entry lists them.

### V10-D | video jK1LxA9kJ_U | Chart-pattern breakout (double top/bottom, head and shoulders, wedges) with minimum reward-to-risk

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Swing = 5 candles each side; double top within 1 ATR; head and shoulders; wedges (5:46-6:17). Signal: candle body closes beyond the neckline (6:17-6:26). Entry at the neckline; stop beyond the pattern; target 1 = pattern height; target 2 = 1.6 times (6:27-6:41). Minimum reward-to-risk 0.8 default, 1.2 alternative (7:01-7:17). Video tests only on 180 simulated BTC-style charts of 900 candles (description; on-screen caption). |
| GIVEN BY OPEN CODE | none (indicator code of the maker named here was not fetched: indicator_logic_C_ai_set.md says NOT FETCHED) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; stop: exact stop placement beyond the pattern; ATR length: ATR length; level/swing/zone definition: head-and-shoulders and wedge measures (slope, contraction); exit: which target closes the trade; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any real OHLC bars**.

Update 2026-12-06 (O-161): the source of Pattern Scanner AI by AlgoCode (v2.3 per its comment line) is now held (indicator_logic_C section 5). GIVEN BY OPEN CODE: every pattern rule, the break rule, the validity checks, entry, stop (extreme plus 0.25 ATR), target 1 (one height), target 2 (1.618 heights), minimum R:R 0.8, pause 10 bars, ATR 14. Indicator settings and the pattern definitions are no longer missing. Market, bar size and costs of the video stay missing (the video's data are simulated).

### V10-E | video jK1LxA9kJ_U | Pro Scalper AI: composite oscillator with latched signal, early buy at cross of 25

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Early buy: oscillator crosses 25. Strong buy: also breaks the upper threshold, price above the Hull MA, ADX above 20; sells mirror; signal latched until a clear opposite signal (2:26-2:47). Optional higher-timeframe filter on the 15-minute trend (3:26-3:33). Video tests only on 180 simulated BTC-style charts of 900 candles (description; on-screen caption). |
| GIVEN BY OPEN CODE | none (indicator code of the maker named here was not fetched: indicator_logic_C_ai_set.md says NOT FETCHED) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; indicator settings: oscillator formula and weights; threshold-width rule; ADX and Hull lengths; stop: stop; target: target; exit: exit; costs: costs; position size: size |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any real OHLC bars with volume (on-balance volume is an input)**.

Update 2026-12-06 (O-165): the source of Pro Scalper AI by BullByte, version 1.0.1, is now held (indicator_logic_C section 3). GIVEN BY OPEN CODE: every part of the oscillator, the weights, the levels, the hysteresis, the Strong / Early conditions and the latching. Indicator settings and the signal definition are no longer missing. New open point (I-049): the change log of 1.0.1 says the balance of buy and sell signals changed against earlier versions, and which version the video ran is not known.

### V11-A | video Cj2-u2XplpA | RSI crosses its own 50-EMA, filtered by both above/below 50

| Part | Content |
|---|---|
| GIVEN IN VIDEO | RSI length 14 (2:08-2:13); moving average of the RSI: EMA, length 50 (2:13-2:21); band moved to 50 (2:24-2:32). Buy when RSI crosses above its EMA while both are above 50; sell mirror (4:04-4:16; 4:47-4:53). Act after the candle closes (7:14-7:31). RSI source: screen shows close (pictures_Cj2-u2XplpA). |
| GIVEN BY OPEN CODE | none (RSI and EMA are built-in; no third-party script) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; signal definition: whether 'above 50' is tested at the crossover candle or over the last N candles; signal definition: whether an exact touch counts; entry price: entry price for the version without confirmation; stop: stop; target: target; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any bar size**.

### V11-B | video Cj2-u2XplpA | RSI/EMA cross plus price-action confirmation (engulfing or star at a level), enter next open

| Part | Content |
|---|---|
| GIVEN IN VIDEO | As V11-A plus: bullish reaction at support, bullish engulfing or morning star (buy), bearish engulfing or evening star (sell) (4:56-5:12; 6:07-6:24). Enter at the open of the candle after the confirming candle (5:15; 6:26). Stop just beyond the most recent swing (5:17-5:21; 6:29-6:31). Target next resistance/support or 1:2 (5:21-5:27; 6:33-6:38). |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: definitions of engulfing and star patterns; level/swing/zone definition: how support and resistance are found; how swings are detected; stop buffer; target: which target option when next level and 1:2 differ; signal definition: how long after the crossover the pattern may appear; market/instrument: market; bar size/timeframe: timeframe; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any bar size**.

### V11-C | video Cj2-u2XplpA | Sideways filter: stay out when RSI and its EMA keep crossing near 50

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Stay out when RSI and its EMA keep crossing around 50 (7:34-7:51). |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: how many crossings, in how many candles, how near 50; signal definition: when trading resumes; market/instrument: base rule V11-A: market, timeframe, entry, stop, target |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any bar size**.

### V12-A | video 7gx3OPJYazQ | Supertrend 5-minute flip, 15-minute filter, long only, 9:30 to 3:30 New York

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Buy when the 5-minute Supertrend flips up (2:14; 2:29) and the 15-minute Supertrend is green (2:18-2:23), 9:30 to 3:30 New York (2:23; label 'Trade window 9:30 to 3:30 New York Time' in pictures). Stop 2 times the 5-minute average range below entry (2:53-2:58; bracket drawn from entry, pictures 2:58-3:08). Exit when the 5-minute Supertrend flips to sell (2:58-3:03); out by 4:00 p.m. (zone not repeated in words; owner screenshot table). Long only (2:53). NQ, one contract, trades taken on the 1-minute chart, signals and filters read from higher-timeframe charts (1:19; 2:08-2:12; 3:49; 5:44; 4:24). One contract at a time. Costs: fee $4.28 per round trip, slippage not included in headline (pictures 1:19-1:24; 10:14). Period 2011 to Nov 5, 2026 (pictures 1:19-1:24; words 1:22). |
| GIVEN BY OPEN CODE | Supertrend (KivancOzbilgic, v3.0, open): ATR period 10, source hl2, factor 3.0, Wilder ATR; flip to up when close is above the previous ratcheted upper band, to down when close is below the previous lower band; known at bar close (indicator_logic_A_trend_set.md, section 1). Basis: the video names no Supertrend setting (notes section 8). |
| MISSING | ATR length: length of the average range used for the 2x stop; stop: whether the stop trails; entry price: entry price (next open, close, intrabar); higher-timeframe reading: how a higher-timeframe value is read on the 1-minute chart without using an unfinished bar; time zone/session: whether 3:30 stops new entries only; market/instrument: contract roll method; data source; target: target (none stated; exit is the flip) |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute NQ bars (also no futures contracts held)**.

### V12-B | video 7gx3OPJYazQ | Ultimate MA 4-minute turns green, Sling Shot 15-minute filter, Chandelier Exit 4-minute exit, long only, any hour

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Buy when the 4-minute Ultimate MA turns green (3:52-3:57) and the 15-minute fast EMA is above the slow EMA (3:57-4:04; helper Sling Shot). EMA 38 above EMA 62 on a blurred card (pictures 4:17-4:32 and 7:25-7:35, moderate confidence). Any hour, day or night (4:13). Sell when the 4-minute Chandelier Exit turns down (4:06-4:11). Long only (4:16). NQ, one contract, trades taken on the 1-minute chart, signals and filters read from higher-timeframe charts (1:19; 2:08-2:12; 3:49; 5:44; 4:24). One contract at a time. Costs: fee $4.28 per round trip, slippage not included in headline (pictures 1:19-1:24; 10:14). Period 2011 to Nov 5, 2026 (pictures 1:19-1:24; words 1:22). |
| GIVEN BY OPEN CODE | Ultimate MA (ChrisMoody, open, Pine v1): source close, MA type 1 = SMA, length 20, colour smoothing 2, green when MA is at or above its value 2 bars ago; its higher-timeframe request has an unverified look-ahead default (indicator_logic_A, section 4). Sling Shot (ChrisMoody, open): fast EMA 38, slow EMA 62, up when fast >= slow (section 5). Basis: the video names no Ultimate MA setting; for Sling Shot the words name none and a blurred picture shows 38/62. Chandelier Exit (everget): code NOT read (section 3, not found). |
| MISSING | indicator settings: Chandelier Exit period and multiplier, and what counts as turning down (code not read); signal definition: what 'turns green' means in bars (code gives a colour rule; video does not say it used it); stop: any stop (none stated); entry price: entry price; higher-timeframe reading: higher-timeframe reading without look-ahead; time zone/session: handling of daily close and weekend while holding; 4 p.m. does not apply to this setup as spoken; market/instrument: contract roll method; data source |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute NQ bars including the 24-hour session**.

Update 2026-12-06 (O-155): the source of Chandelier Exit by everget is now held (indicator_logic_A section 3). Its period and multiplier are available as published defaults (22, 3.0, close), and 'turns down' is the publication's Sell signal. The other missing items stand (among them 4-minute and 1-minute bars, I-047).

### V12-C | video 7gx3OPJYazQ | AlphaTrend 2-minute signal, ADX 2-minute at least 20, 9:30 to 11:30 New York, long and short

| Part | Content |
|---|---|
| GIVEN IN VIDEO | AlphaTrend from the 2-minute chart turns up or down as signal (5:47; 6:38); ADX on the same chart 20 or more (5:49-5:54; ADX pane in pictures); entries 9:30 to 11:30 New York (5:54-5:58); exit on the opposite signal, out by 4 p.m. (6:20-6:25); long and short (6:18-6:20). No stop stated (owner screenshot table lists none). NQ, one contract, trades taken on the 1-minute chart, signals and filters read from higher-timeframe charts (1:19; 2:08-2:12; 3:49; 5:44; 4:24). One contract at a time. Costs: fee $4.28 per round trip, slippage not included in headline (pictures 1:19-1:24; 10:14). Period 2011 to Nov 5, 2026 (pictures 1:19-1:24; words 1:22). |
| GIVEN BY OPEN CODE | AlphaTrend (KivancOzbilgic, v3.0, open): multiplier 1, period 14, range = simple average of true range, momentum test = MFI of hlc3 at or above 50 (RSI if the no-volume switch is on); buy = line crosses above its value two bars back, sell = crosses below, known at bar close (indicator_logic_A, section 2). Basis: the video names no AlphaTrend setting. |
| MISSING | indicator settings: ADX length and smoothing (built-in indicator, not read); indicator settings: which volume NQ feeds the MFI (code needs volume); entry price: entry price; stop: stop (none stated); target: target (none stated); higher-timeframe reading: 2-minute values read on a 1-minute chart; time zone/session: zone of the 4 p.m. exit; market/instrument: contract roll; data source |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute NQ bars with volume**.

### V12-D | video 7gx3OPJYazQ | AlphaTrend 1-hour with 1-hour 200 EMA side filter, 10:00 to 3:00, 2x ATR stop, long and short

| Part | Content |
|---|---|
| GIVEN IN VIDEO | AlphaTrend from the 1-hour chart (5:58-6:05); long only above the 1-hour 200 EMA, short only below (6:05-6:11; '200' at 6:08); entries 10:00 a.m. to 3:00 p.m. (6:11; zone not repeated, New York reading is the notes'); stop 2 times the 1-hour average range (6:13-6:16; rule bar in pictures 6:16-6:26); exit on the opposite signal, out by 4 p.m. (6:20-6:25); long and short. NQ, one contract, trades taken on the 1-minute chart, signals and filters read from higher-timeframe charts (1:19; 2:08-2:12; 3:49; 5:44; 4:24). One contract at a time. Costs: fee $4.28 per round trip, slippage not included in headline (pictures 1:19-1:24; 10:14). Period 2011 to Nov 5, 2026 (pictures 1:19-1:24; words 1:22). |
| GIVEN BY OPEN CODE | AlphaTrend defaults as in V12-C (indicator_logic_A, section 2). Basis: the video names no setting. |
| MISSING | ATR length: length of the average range for the 2x stop; stop: whether the stop is from entry or trailing; bar size/timeframe: whether 1-hour bars start on the hour or half hour; higher-timeframe reading: how the 1-hour value is read inside the hour; indicator settings: price source of the 200 EMA; entry price: entry price; time zone/session: zone of the 10:00-3:00 window and 4 p.m. exit; market/instrument: contract roll; data source |

Verdict: **INCOMPLETE**. Run on bars held: **NO - signals are built from 1-minute NQ bars with a stated session clock; NQ contracts not held**.

### V12-E | video 7gx3OPJYazQ | Combination: one contract, first signal wins and sets the exit

| Part | Content |
|---|---|
| GIVEN IN VIDEO | One contract at a time; whichever setup signals first takes the trade and decides the exit; the others wait until flat; each setup keeps its own signal, filter and exit (4:19-4:34). Fee $4.28 per round trip (pictures 1:19-1:24). |
| GIVEN BY OPEN CODE | Parts of A to D as listed there. |
| MISSING | signal definition: tie rule on the same bar; priority when two signals appear at once; signal definition: whether a waiting setup is re-checked after the trade closes; time zone/session: what happens at 4 p.m. to setup 2 positions; market/instrument: every missing value of V12-A to V12-D |

Verdict: **INCOMPLETE**. Run on bars held: **NO - as V12-A to V12-D**.

### V13-A | video tSTd_kvNFGw | 20-bar close breakout (Donchian) with 200 EMA filter, long and short

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Donchian 20 bars (21:00): long on a close above the top of the channel, short on a close below the bottom, on the trend side of the 200 EMA. Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (Donchian is built in; no third-party code read) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; signal definition: whether the channel includes the signal bar |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars; crypto and instrument availability not checked; held bars end 2018-2021, video starts 2005 / 2021**.

### V13-B | video tSTd_kvNFGw | 9/21 EMA cross with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Buy when the 9 EMA crosses above the 21 EMA with price above the 200 EMA; sell on the opposite cross (16:52-18:38). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (built in) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: EMA input price; signal definition: behaviour of a cross against the filter |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily, 4-hour and 1-hour bars; instruments not checked**.

### V13-D | video tSTd_kvNFGw | AlphaTrend flip with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Line trails price by 1 ATR, may rise only while the money flow index is above 50 and fall only while below 50; signal when the line crosses its value two candles back (18:47-18:59); real volume on crypto and stocks, tick volume on gold and forex. Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | AlphaTrend (KivancOzbilgic, open): multiplier 1, period 14, SMA of true range (not Wilder), MFI of hlc3 at or above 50 lets the line rise, MFI exactly 50 counts as 'above', cross against value two bars back (indicator_logic_A, section 2). Basis: the video says default settings (1:54-1:58). The stop's ATR length is a separate value and is not in the code. |
| MISSING | ATR length: ATR length of the 1.5 ATR stop (the AlphaTrend range length is given by the code, the stop ATR is not); market/instrument: instrument per market; data source; which tick volume; signal definition: what the opposite signal is while the filter blocks it; shorts rule details; entry price: same-bar stop and exit handling; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars with tick volume for forex; instruments not checked**.

### V13-E | video tSTd_kvNFGw | Chandelier Exit flip with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Stop 3 ATR below the highest close of the last 22 candles (above the lowest close for shorts); signal when price closes through it (9:56-10:04; 22 and 3 on screen). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (Chandelier Exit by everget: code not found, indicator_logic_A section 3) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; ATR length: ATR length of the 3 ATR trail (default not read); signal definition: whether the 3 ATR trail and the 1.5 ATR initial stop coexist |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars; instruments not checked**.

Update 2026-12-06 (O-155): the source of Chandelier Exit by everget is now held (indicator_logic_A section 3). GIVEN BY OPEN CODE: ATR period 22, multiplier 3.0, extremes taken on the close, platform ATR (Wilder); signal = the publication's Buy / Sell (direction flip). The item 'ATR length of the 3 ATR trail (default not read)' is no longer missing. The other missing items stand.

### V13-F | video tSTd_kvNFGw | Hull Suite colour flip with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Hull line changes from falling to rising (or the reverse); colour flip is the signal (11:40-13:19). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (Hull Suite by InSilico: NOT FETCHED, indicator_logic_B item 2) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: Hull length; which Hull Suite variant; signal definition: what counts as a colour change on a flat line |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

Update 2026-12-06 (O-157): the source of Hull Suite by InSilico is now held (indicator_logic_B section 2). GIVEN BY OPEN CODE: source close, variation Hma, length 55, colour = line against its value two bars earlier. The Hull length is no longer missing. The other missing items stand.

### V13-G | video tSTd_kvNFGw | Optimized Trend Tracker cross with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | OTT line 1.4% away from a fast adaptive average; signal when the support line crosses the OTT line (4:28-6:17; 1.4% at 4:51). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (OTT by KivancOzbilgic: source NOT read, quota exhausted, indicator_logic_B item 1) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: the adaptive average's formula and length; smoothing; every other parameter |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

Update 2026-12-06 (O-156): the source of Optimized Trend Tracker by KivancOzbilgic is now held (indicator_logic_B section 1). GIVEN BY OPEN CODE: source close, period 2, percent 1.4, average type VAR with its fixed 9-bar momentum window, the line used is OTT of two bars earlier, default signal = support line crossing that line. Indicator settings are no longer missing. The other missing items stand.

### V13-H | video tSTd_kvNFGw | Alligator lips cross jaw with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Signal: lips line crosses the jaw line (6:20-7:59). Lengths: a blurred picture caption reads like jaw 13, teeth 8, lips 5, shifted ahead (pictures_tSTd_kvNFGw 6:20-7:59, low confidence; not in the words). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (built in) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: forward shifts of the three lines; smoothing type; the lengths are only on a blurred picture |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

### V13-I | video tSTd_kvNFGw | Nadaraya-Watson kernel line colour turn with 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Kernel regression on about the last 25 closes, newest weighted most; the line turning green or red is the signal (8:02-9:46; 8:15). Without the filter profit factor 1.11 (9:00-9:04). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (jdehorty script: NOT FETCHED, indicator_logic_B item 3) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: kernel parameters (weight shape, lag, relative weight); signal definition: the rule for 'turns' (slope sign?) |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

Update 2026-12-06 (O-158): the source of the Nadaraya-Watson rational quadratic kernel script by jdehorty is now held (indicator_logic_B section 3). GIVEN BY OPEN CODE: source close, window 8, weighting 8, start bar 25 (27 values used), colour by rate of change, turn = rise after a fall (and the mirror). Indicator settings are no longer missing. The other missing items stand.

### V13-J | video tSTd_kvNFGw | Range-based RSI (Ultimate RSI) crossing its signal line, trend direction only

| Part | Content |
|---|---|
| GIVEN IN VIDEO | A new 14-bar high counts the whole range as buying pressure, a new low as selling; signal is a cross of its signal line (13:22-15:07; 14 at 13:36). Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (LuxAlgo script: NOT FETCHED, indicator_logic_B item 4) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: exact formula, smoothing, signal line length; signal definition: what a 'new 14-bar high' compares to |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

### V13-K | video tSTd_kvNFGw | Zero-lag MA cross with a 15-period EMA and trend-level box, 200 EMA filter

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Zero-lag line crosses a 15-period EMA (15:09-16:49; 15 at 15:16); a box is drawn at that price. The pullback-into-box second entry was not tested. Eight markets: Bitcoin, Ethereum, Solana, gold, two forex pairs (EURUSD, USDJPY), S&P 500, Nasdaq (0:12); daily, 4-hour, 1-hour (2:31); signal at candle close, entry at next open (2:05-2:11); stop 1.5 ATR (2:11-2:15); exit on the opposite signal (2:17-2:21); 200 EMA direction filter (2:26); costs on every trade, crypto 0.07% per side on screen (2:34-2:42; pictures_tSTd_kvNFGw 2:35-2:50); data: crypto from 2021, daily gold, forex, indexes from 2005 (2:44-2:52); settings: defaults, rebuilt from source code (1:54-1:58); results in R (stop units), so no size is needed for R. |
| GIVEN BY OPEN CODE | none (ChartPrime script: NOT FETCHED, indicator_logic_B item 5) |
| MISSING | ATR length: ATR length of the 1.5 ATR stop; market/instrument: which instrument stands for each market; data source; signal definition: what the opposite signal is while the filter blocks it; whether to reverse; entry price: same-bar stop and exit handling; whether stop is tested on high/low; indicator settings: 200 EMA price source; costs: cost numbers for gold, forex, stocks; test period: start of the 1-hour and 4-hour data for non-crypto; indicator settings: zero-lag length; box height and width |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

Update 2026-12-06 (O-159): the source of Zero-Lag MA Trend Levels by ChartPrime is now held (indicator_logic_B section 5). GIVEN BY OPEN CODE: one length input (15) for the EMA and for the zero-lag line, signal = the zero-lag line crossing the EMA, level box of one 200-bar ATR. The zero-lag length is no longer missing. The other missing items stand.

### V14-A | video 7BTHM000us4 | SuperTrend flip taken only when a printed similar-setups probability is above 70%

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Entry on a SuperTrend flip when the printed probability is above 70% (4:12; 4:19-4:24). Stop at the SuperTrend line (4:24-4:26). Exit when SuperTrend flips against the trade (4:26-4:30). |
| GIVEN BY OPEN CODE | none (indicator code of the maker named here was not fetched: indicator_logic_C_ai_set (item 2: AI SuperTrend KNN, NOT FETCHED).md says NOT FETCHED) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; indicator settings: SuperTrend length and factor; number of neighbours; look-back window; signal definition: how the probability is computed (black box); entry price: fill price; target: target (none stated); position size: size; costs: costs; test period: period |

Verdict: **INCOMPLETE**. Run on bars held: **YES - bars are fine; the probability model itself is not reproducible from the video**.

Update 2026-12-06 (O-170): the source of AI-SuperTrend (KNN Machine Learning) by SatohK is now held (indicator_logic_C section 2). GIVEN BY OPEN CODE: SuperTrend ATR 10 and factor 2.0, the twelve measurements, the neighbour rule (10 nearest of at most 101 past bars), the printed probability at each flip, the script's own threshold 0.9. SuperTrend parameters and the settings are no longer missing. The video's 70% is the video's own number and can be applied to the printed probability. Finding: the printed number is a vote on which trend similar past bars were in, not on what followed them.

### V14-B | video 7BTHM000us4 | Support/resistance retest at a level with probability above 70%, 2R target

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Enter on the retest label at a level scoring above 70%, long at support, short at resistance (6:46-6:53; 7:20-7:29). Stop just beyond the level (6:53; 7:09; 7:26). Target 2 times the stop distance (6:56-6:58). Any chart, any time frame (8:14; 5:24). |
| GIVEN BY OPEN CODE | none (item 8 Support and Resistance Logistic Regression, Flux Charts: NOT FETCHED, indicator_logic_C_ai_set.md) |
| MISSING | market/instrument: market; bar size/timeframe: timeframe; indicator settings: pivot length; what the retest label requires; stop: stop buffer; entry price: fill price; signal definition: how the probability is computed; position size: size; costs: costs; test period: period |

Verdict: **INCOMPLETE**. Run on bars held: **YES - bars are fine; the probability model is not reproducible from the video**.

Update 2026-12-06 (O-169): the source of Support and Resistance Logistic Regression by Flux Charts is now held (indicator_logic_C section 8). GIVEN BY OPEN CODE: swing length 14, the two marks, the respect and break rule, target respects 3, the score rule, threshold 0.7, the retest event with its 3-bar pause. Pivot and retest definitions and the settings are no longer missing. Still missing: the stop distance ('just beyond' the level), market, bar size, costs. New point: the score depends on where the chart's history begins.

### V14-C | video 7BTHM000us4 | Long-only state follower on the daily chart

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Daily only (2:12). Enter when the state turns long (1:51); exit when it turns watch or cash (1:53); no stop, no target (1:43); no shorts. |
| GIVEN BY OPEN CODE | none (item 7 Machine Learning Neural Network Engine: NOT FETCHED, indicator_logic_C_ai_set.md) |
| MISSING | signal definition: how the states are computed; thresholds between long, watch and cash; market/instrument: market; costs: costs; position size: size |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars; the model definition is the blocker**.

Update 2026-12-06 (O-171): the source of Machine Learning Neural Network Engine by Julien_Exe is now held (indicator_logic_C section 7). GIVEN BY OPEN CODE: the six measurements, the 6-5-1 network and its learning step, the fixed formula beside it, the share given to the network, the crisis alarm, entry threshold 0.55, exit threshold 0.39, 3 and 2 confirming bars, the LONG / WATCH / CASH states. How the states are computed and the thresholds are no longer missing. New points: in the code WATCH is a warning while still long, not an exit; the video exits at WATCH or CASH, which is the video's rule and can be built from the code. Still missing: when to enter again after an exit at WATCH; market; costs; size. The script refuses any chart that is not daily (default), as the video says. Its values depend on where the chart's history begins and on the feed's volume.

### V15-A | video PpysVy2NNQ4 | Quad-oversold reversal: four stochastics below 20 plus divergence on the fast one, buy the turn up

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Four stochastics (9,3), (14,3), (4,4), (60,10), smoothing 1 on the last parameter (10:38; 13:00-14:10; 16:12-16:30). Mainly US stock-index futures, 1-minute chart, 5- and 3-minute as context (3:56; 6:31-6:50; 17:02-17:30). All four below 20 (17:00-18:15). Divergence on the fast (9,3): price lower or equal low (bodies, not wicks), stochastic higher low (18:29-18:47; 28:12-28:56). Buy on the turn back up (18:47). Stop under the candle lows (18:51; 28:53). Exit when the (9,3) rotates above 80 whatever price does (21:22-21:42). No trailing stop (56:05-56:20). No trade on the 8:30 news candle (35:22-35:30). Mirror for shorts. |
| GIVEN BY OPEN CODE | none (stochastics are built in; values are given by the video) |
| MISSING | signal definition: price series and spacing of the two lows; the 'turn up' trigger; whether below 20 must hold on every bar; stop: stop distance in ticks; exit: what to do if the (9,3) never reaches 80; maximum holding time; level/swing/zone definition: the channel (hand-drawn, pivots by eye); position size: size; signal definition: news list; costs: costs; test period: test period (none exists) |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute index-future bars**.

### V15-B | video PpysVy2NNQ4 | Trend-continuation 20/20 flag: slow stochastic pinned high, buy the pullback of the fast one to 20

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Four stochastics (9,3), (14,3), (4,4), (60,10), smoothing 1 on the last parameter (10:38; 13:00-14:10; 16:12-16:30). Mainly US stock-index futures, 1-minute chart, 5- and 3-minute as context (3:56; 6:31-6:50; 17:02-17:30). Long: (60,10) above about 85 (above 90 most bullish), price above the 200-period average and VWAP, buy as the (9,3) goes into 20, never the breakout (41:40-43:50; 45:36-45:50; 1:00:50-1:01:50). Stop a couple of points below (45:44; 46:00). Exit when the (9,3) is back at 80 (59:36-59:50). Short: price under the 20-period average, (60,10) under 20, (9,3) rotates up to 80 (54:40-55:35). |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: 'embedded' definition; exact buy price and whether on touch of 20; stop: stop size in points; indicator settings: type of the 200-period average; VWAP anchor; signal definition: 'two flags then caution' rule; position size: size; costs: costs; time zone/session: session timing |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute index-future bars**.

### V15-C | video PpysVy2NNQ4 | Channel-width projection after a divergence: trade the next touch of either parallel line

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Width = distance from the first low to the high of the bounce; parallel lines at 25 to 35 degrees; trade the next touch of either line (30:17-33:50). The guest says he would not pay attention to the angle (33:41). 1-minute chart. |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: angle measure (depends on screen scaling); entry price: which touch; entry, stop and target at the line; signal definition: how long the channel stays valid; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute bars**.

### V16-C | video n6iGHe39udE | Order block + fair value gap + break, enter on return and rejection (short version, long mirrored)

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Level (a high) taken, then engulfing candle plus gap, then bearish gap and a break below the order block (8:57-9:27). Enter at once on rejection in the entry zone (11:23-11:30; 10:08-11:00). Stop above the rejected high with some room (11:27-11:35). Target the liquidity on the other side (11:36-11:41). Risk at most 2% of the account (11:49-11:54). Reward-to-risk at least 1 to 3 (register; see V16-E). Order block = last up candle before the rally (6:45-7:39); swing = three-candle fractal (6:20-6:44). |
| GIVEN BY OPEN CODE | none |
| MISSING | market/instrument: market; bar size/timeframe: which higher and lower timeframes (daily to 1-hour in one example); signal definition: engulfing definition; gap edges and minimum size; how the break is judged; time limit; what rejected means in bars; stop: stop room in numbers; target: which level when several exist; level/swing/zone definition: touch tolerance for levels; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - video names no fixed bar size**.

### V16-E | video n6iGHe39udE | Gate: skip trades with reward-to-risk under 1:3; risk 2% of the account

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Skip trades where entry-to-target is under three times entry-to-stop; risk 2% of the account per trade (11:49-11:54). |
| GIVEN BY OPEN CODE | none |
| MISSING | target: whether the target is set first and the gate only filters, or the target is set at 3R; entry price: whether the gate uses the planned entry or the actual fill; position size: account base (balance or equity); market/instrument: base rule: market, timeframe, entry, stop, target |

Verdict: **INCOMPLETE**. Run on bars held: **YES - a filter on any bars**.

### V17-A | video z97PnFIPoFg | 4-hour change of character (reversal), no sweep, 1:1 target

| Part | Content |
|---|---|
| GIVEN IN VIDEO | 4-hour chart (12:30-13:14). Trend exists; first close past the last higher low (up-trend) or last lower high (down-trend); enter at that candle's close, against the old trend (12:42); stop past the last swing (12:44); target equal to the risk (12:46); no sweep, no trend filter (10:20-10:32). NQ and ES futures, one contract, almost 5 years of 1-minute data (about 3.6 million bars) (0:28; 6:20; 15:42); real cost and slippage on top, amounts not given (6:31); same-minute stop and target both touched counts as a loss (6:36-6:41); last two years locked (6:44-7:00; 11:56-12:02). |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: how a 'trend' is defined; which swing is 'last' and how it is found; stop: stop buffer; which swing the stop uses; costs: cost per contract; slippage amount; market/instrument: dates and source of data; contract roll method; time zone/session: session hours for the base version; signal definition: which of the 48 usual-settings versions is meant |

Verdict: **INCOMPLETE**. Run on bars held: **YES for 4-hour bars (built from 1-hour); NO for the 1-minute same-bar stop/target rule and for NQ/ES futures**.

### V17-D | video z97PnFIPoFg | Confirmation candle before entry

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Same trades entered at the level (limit) or after a candle closes beyond it; waiting gives a slightly worse price; edge about $719 better, price given up 4.3 points on screen (10:34-10:58). Stated for NQ. |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: which candle counts; for which setups; entry price: entry price after the close; market/instrument: base setup definition (V17-A is not stated to be the base); costs: unit of the $719 (per year on a small label) |

Verdict: **INCOMPLETE**. Run on bars held: **YES - on 4-hour or finer bars held; the 1-minute detail is not**.

### V17-E | video z97PnFIPoFg | Hard stop (on touch) versus close-based stop

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Stop on touch against stop only on a candle close past the level; close-based wins 40% versus 29% but net $132 a year worse on screen (10:59-11:17). |
| GIVEN BY OPEN CODE | none |
| MISSING | bar size/timeframe: timeframe on which the close is judged; signal definition: which setups; stop: stop distance; market/instrument: base setup |

Verdict: **INCOMPLETE**. Run on bars held: **NO - needs 1-minute bars to see a touch inside a bar**.

### V17-F | video z97PnFIPoFg | New York session only: trade 8:00 to 16:00 Eastern

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Trade only 8:00 to 16:00 Eastern; edge per trade 'significantly' better (11:18-11:30). |
| GIVEN BY OPEN CODE | none |
| MISSING | time zone/session: whether signal time or fill time is used; daylight saving; time zone/session: how a 4-hour bar crossing the boundary is treated; market/instrument: base setup |

Verdict: **INCOMPLETE**. Run on bars held: **YES - a time filter on hourly or finer bars**.

### V17-G | video z97PnFIPoFg | Skip trades that go the same way as a run of three or more days

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Skip trades in the direction of a run of 3 or more days (14:00-14:06). |
| GIVEN BY OPEN CODE | none |
| MISSING | signal definition: what a 'day run' is (consecutive closes or net move); time zone/session: measured from which time; market/instrument: base setup |

Verdict: **INCOMPLETE**. Run on bars held: **YES - daily bars**.

### V18-A | video qgFzxaffb04 | Voss line crossing the band-pass line: down = sell, up = buy

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Voss line crosses down through the filter line = sell (red fill); crosses up = buy (green fill) (5:02-5:46). Settings stated: period 10 as an example only (2:36-3:30; 3:41-3:55); predict 3 or less recommended (3:57-4:13); bandwidth 0.1 spoken, screen labels 0.1/0.3/0.5 (4:15-4:40). Defaults of all settings: not given. |
| GIVEN BY OPEN CODE | none (Quantifica Voss source NOT FETCHED, indicator_logic_B item 6; defaults therefore not available) |
| MISSING | market/instrument: market; bar size/timeframe: bar size; indicator settings: settings used for the signal; defaults; entry price: entry price; exit: exit; stop: stop; target: target; signal definition: whether the cross is read on the closed bar; whether the lines change after the bar closes; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any bar size**.

### V18-B | video qgFzxaffb04 | Voss line beyond the threshold bands (overbought / oversold), no cross awaited

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Act when the Voss line moves above or below the purple threshold lines, like RSI overbought and oversold; the video warns it can enter too early (5:47-6:12). Direction is implied (notes, mine), not spoken. Settings stated: period 10 as an example only (2:36-3:30; 3:41-3:55); predict 3 or less recommended (3:57-4:13); bandwidth 0.1 spoken, screen labels 0.1/0.3/0.5 (4:15-4:40). Defaults of all settings: not given. |
| GIVEN BY OPEN CODE | none (Quantifica Voss source NOT FETCHED, indicator_logic_B item 6; defaults therefore not available) |
| MISSING | indicator settings: channel threshold value; how the bands are calculated; signal definition: direction is implied, not stated; market/instrument: market; bar size/timeframe: bar size; entry price: entry price; exit: exit; stop: stop; target: target; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any bar size**.

### V18-C | video qgFzxaffb04 | Band excursion first, then cross through the filter line as confirmation

| Part | Content |
|---|---|
| GIVEN IN VIDEO | Wait until the Voss line has gone beyond the bands, then wait for it to cross the filter line; trade that cross (6:12-6:30). Settings stated: period 10 as an example only (2:36-3:30; 3:41-3:55); predict 3 or less recommended (3:57-4:13); bandwidth 0.1 spoken, screen labels 0.1/0.3/0.5 (4:15-4:40). Defaults of all settings: not given. |
| GIVEN BY OPEN CODE | none (Quantifica Voss source NOT FETCHED, indicator_logic_B item 6; defaults therefore not available) |
| MISSING | signal definition: maximum time between excursion and cross; indicator settings: threshold value; settings; exit: exit; stop: stop; target: target; market/instrument: market; bar size/timeframe: bar size; entry price: entry price; position size: size; costs: costs |

Verdict: **INCOMPLETE**. Run on bars held: **YES - any bar size**.

## Skipped register entries (no tradable rule)

V01-H, V04-G, V04-H, V04-I, V04-K, V04-L, V06-D, V07-C, V08-C, V08-D, V10-F, V12-F, V13-C, V13-L, V13-M, V15-D, V16-A, V16-B, V16-D, V17-B, V17-C, V17-H, V18-D, V18-E.

Reasons, one by one: V01-H design choice of the contest, no rule; V04-G stop/target placement only, needs an entry from another idea; V04-H profile shape read by eye, no trade rule; V04-I prediction about revisits, trade not given; V04-K reading of volume inside a candle, no trade given; V04-L weekly lean, no trade given; V06-D parameter claim only, values already in V06-A; V07-C pure statistic, no entry; V08-C pure statistic, no entry; V08-D signal definition of an indicator, no trade rule; V10-F claim, not a rule; V12-F general claim; V13-C random-entry baseline; V13-L comparison across timeframes; V13-M measure of signal accuracy, no trade; V15-D adds nothing beyond V15-A; V16-A concept without entry, stop or target; V16-B bias claim without a trade; V16-D comparison of two entry styles, one undefined; V17-B hold-rate statistic, no trade; V17-C hold-rate statistic, notes say not clear it was a trade; V17-H comparison across timeframes, no rule; V18-D measurable claim, no trading rule; V18-E limitation remark, no runnable rule.

## Where the register and the notes disagree or are out of date

| Point | Register says | Notes, pictures or code say |
|---|---|---|
| V12-B, Sling Shot EMA lengths | Not given (values missing: "EMA lengths") | Words: not given. Pictures 4:17-4:32 and 7:25-7:35: EMA 38 over EMA 62, blurred. Open code: the script fixes 38 and 62 (indicator_logic_A, section 5). |
| V12-A to V12-D, indicator settings | Supertrend, AlphaTrend and Ultimate MA settings missing | The three scripts were read after the register was written; published defaults exist (Supertrend 10 / hl2 / 3.0; AlphaTrend 1 / 14; Ultimate MA SMA 20). The video names no setting, so this list marks them GIVEN BY OPEN CODE, not given by the video. The register has not been updated. |
| V12-B, Chandelier Exit | Settings missing | indicator_logic_A, section 3: the everget script was not found, so even defaults are not available. |
| V03-A, stop and target | Stop below the climax low; target previous swing high | Notes entry table says stop and target NOT GIVEN "in this part". The stop comes from the stacked walk-through (23:41) and the target from the absorption example (3:58). Taken from other signals. |
| V02 pictures | "notes did not look at the pictures" | Two pictures files exist for V02 (part 1 and part 2). The register line may be out of date. |
| V13-H, Alligator lengths | Lengths and shifts not given | Notes: a picture caption shows numbers; pictures_tSTd_kvNFGw 6:20-7:59 reads like jaw 13, teeth 8, lips 5 (blurred). Shifts still not given. |
| V13 pass counts | not in register | Notes: words say 14 passed, a picture says 19; "three out of four markets" does not fit eight markets. Already noted in the register's "What I could not place". |
| V12 setup counts | not in register | Pictures show three different counts of setups tested (32,041; 10,122; spoken 230,000) and a stage result ($539,608) the words skip. Not a rule value; noted only. |

