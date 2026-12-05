# Notes: "See Into the Future with this Indicator" (video id qgFzxaffb04)

Written 2026-12-05 by the Market analysis module. Desk reading only. No market data was loaded, no test was run, no number below is mine except where marked "(mine)". Picture details are in the companion file `pictures_qgFzxaffb04.md`; this file is from the words, with a few on-screen labels marked "(screen)".

---

## 1. Source and limits

- What was read: the full spoken text (235 caption lines, 0:00 to 7:42) and the info file. Channel: Quantifica. Video dated 2024-04-08, length 7:43. Description lists chapters: Intro 0:00, Does it predict the future 0:34, Use it effectively 1:45, Important setting 2:35, Prediction 3:31, Trading signals 5:00, Limitation 6:31.
- Auto-captions, so some words may be mis-heard. All claims are the video's own. None was checked here.
- It is a short explainer of one indicator: what it does, three of its settings, one added setting, and three ways to read it. There is no strategy with stop, target or size, and no test.
- Promotion (noted, not followed): a paid Patreon library of "premium" indicators (7:26-7:35 and description); a TradingView sign-up link in the description (affiliate-style link); "like and subscribe".
- Time stamps are m:ss from the caption file.

## 2. What the video is about

The video says most indicators lag, so signals come after the move. It shows one indicator that it says "anticipates" tops and bottoms of a market cycle (0:00-0:35). It says plainly that the indicator "doesn't literally predict the future perfectly" and that no indicator can (1:11-1:21). It explains the idea (a filter with negative delay, shown on a sine wave), the settings, three ways to take signals, and one limitation (strong trends).

## 3. Indicators named

| Name as said or shown | Author | Free or paid | Where available |
|---|---|---|---|
| Voss indicator (the video's own build is "Quantifica Voss" per the description link; the spoken name is "the indicator" / "Voss line") | Channel Quantifica (TradingView handle appears in the link as Quantifica; spoken: the presenter "added" the channel threshold to the original, 4:41) | Free ("available to everyone with a TradingView account", 6:51) | TradingView public script, link in the description; use the star to add it to favourites (7:00). Screen shows an "Indicator will appear in favorites" caption |
| Band pass filter (a part of the indicator, white line) | Part of the same script | Part of it | Part of it |
| Original method: Voss's paper "predictive filter" (description: arXiv 1706.07326), implemented for trading by Ehlers (description: Mesa Software paper "A Peek Into the Future") | Henning Voss; John Ehlers (named at 7:08-7:14; these are the paper authors) | Papers linked | Description |
| RSIH ("an improved version of the regular RSI", Ehlers) | Ehlers; the channel's own earlier video | Not said | Another video; not described |
| Quantifica premium indicators | Quantifica | Paid (Patreon) | Promotion only |
| Stochastic RSI | Only mentioned as an example of line-cross use (5:20) | n/a | n/a |

Also in description: the Voss script link is `tradingview.com/script/toTH4npY-Quantifica-Voss/` (as printed in the info file). The lead can look up its public source.

## 4. The idea as the video explains it (claims, not checked)

| Time | Claim |
|---|---|
| 0:07-0:34 | Normal indicators lag. This one reverses before or with price. Filters noise too. |
| 1:11-1:35 | "If I take some of the extra plotting away", the tops of the indicator line up closely with the actual market tops. It can "anticipate the tops and bottoms of a market cycle". |
| 1:45-2:30 | It is "a filter with a negative group delay". Group delay = lag. On a sine wave a normal moving average lags; this one is offset backwards in time. |
| 2:36-3:30 | The input must be band limited, so price first goes through a band pass filter ("tuning in to a specific rhythm"). The prediction (Voss line) is calculated from that. |
| 3:41-3:55 | On screen at period 10: the white line is the band pass filter, the blue line is the Voss line; Voss peaks come before band pass peaks. |

My reading: the "future" claim is about the Voss line leading the band-pass line, not about leading raw price. The video does not show a measurement of this on market data, only chart screenshots and sine-wave drawings.

## 5. Settings stated

| Setting | What the video says | Value stated | Time |
|---|---|---|---|
| Period | Period of the band pass filter, "most important setting". Larger = longer cycles. | 10 used as the example ("higher frequency oscillations"). Default value: NOT GIVEN. | 2:36-3:30 |
| Predict | How many time points ahead. "Recommended not to go over three." Higher moves peaks earlier but less stable. | 3 recommended maximum; screen shows 3 and 10. Default: NOT GIVEN. | 3:57-4:13 |
| Bandwidth | Acts as smoothing. Higher lets more frequencies pass, more noise. Lower is smoother but may lag. | Spoken: 0.1 still smooth with little lag; do not raise too much. Screen labels read 0.3, 0.5 and 0.1 (one label could be 0.7, see pictures file). Default: NOT GIVEN. | 4:15-4:40 |
| Channel threshold | Added by the presenter. Controls the purple bands (relative highs and lows, like RSI overbought and oversold). Lowering moves the bands inward. | Value: NOT GIVEN. | 4:41-4:57 |
| Colour fill | Fill between lines (green / red); can be turned off. | On/off | 3:07, 5:54 |

NOT GIVEN: the default for each setting; how the bands are calculated (a fixed level, a percentile, a multiple of anything); the formula of the filter (only referred to the papers); which price is the input (close assumed, mine, not said).

## 6. Rules stated

The video gives three ways to read the indicator. No exit, stop, target, size, market or bar size is given for any of them.

| Id | Rule as said | Time |
|---|---|---|
| R1 | Cross signal. When the Voss line crosses down through the filter line, a red fill appears = sell. When it crosses up through the filter line = buy (green). Claim: since the Voss line is built in advance, waiting for the cross adds less lag than a moving average of the filter line. | 5:02-5:46 |
| R2 | Band signal. Use it as an overbought / oversold oscillator: do not wait for a cross; act when the Voss line moves above (or below) the threshold lines. Warning: "you could end up entering too early". | 5:47-6:12 |
| R3 | Combined. Wait until the Voss line has gone beyond the bands, then wait for it to cross the filter line to confirm. Claim: you enter after much momentum is spent and a direction change is confirmed. | 6:12-6:30 |
| Limitation | The indicator fails when the market trends heavily (only one direction, no cycle to capture). If it is not trending but captures too small a move, increase the period. | 6:31-6:51 |

The direction of R2 is implied (above upper band = sell side, below lower = buy side) from "like overbought and oversold" (mine). The word "sell" is spoken only for the cross down (5:08). The screen shows "Overbought" and "Oversold" labels (see pictures file).

## 7. Things the video leaves out (NOT GIVEN)

- Market, instrument, bar size: NOT GIVEN in words. The pictures show candle charts with no readable symbol or time scale.
- Entry price and time (next open, close of cross bar, intrabar): NOT GIVEN.
- Exit: NOT GIVEN (opposite signal is implied for R1, mine; not said).
- Stop, target, position size, filters other than the trend warning: NOT GIVEN.
- A way to tell "trending heavily" from cyclical: NOT GIVEN (judgement by eye).
- How to choose the period for a given market or timeframe beyond "increase it for bigger cycles": NOT GIVEN.
- Default values of all settings and the threshold value: NOT GIVEN.
- Whether the cross uses the closed bar or the live bar (repainting): NOT GIVEN. The Voss line is a forecast, so whether it changes on later bars is not discussed.
- Any count of signals, win rate, profit, drawdown, period tested: NOT GIVEN (none exists in the video).
- Costs, slippage, spread: not mentioned.

## 8. Claims of results and evidence

| Claim | Evidence shown | Costs mentioned |
|---|---|---|
| The indicator anticipates tops and bottoms; reversals "match very closely" with price (0:20-0:48, 1:21-1:35) | Chart screenshots with arrows at tops and bottoms (hand-picked, one chart in several cuts; see pictures file) | No |
| Negative delay | Sine waves drawn on screen; the green "market" and white "indicator" waves are drawings, not market data | No |
| Voss peaks come before band pass peaks | A plot of the two lines on one stretch (screen) | No |
| Cross signals are less delayed than a moving-average cross | Argument only, no figure | No |
| Fails in trending market | One chart of a rising market with circled sell signals labelled "Bad sell signals" (screen) | No |
| Any win rate or profit | None | No |

Evidence label for the whole video: single chart examples (no test, no count of signals, no losing and winning tally, no unseen data).

## 9. Garbled or unresolved caption words

- 3:03-3:05 and 3:21 "market pass filter": means band pass filter.
- "Vossline" (5:06 and similar): Voss line.
- 4:30 "0.1": confirmed by the spoken text only; screen labels are small (see pictures file).
- 7:08 "Henning Voss", 7:13 "John Ehlers": spelling follows the captions and the description links.

## 10. Possible edge cards

Ideas that could in principle be written as exact rules. Reason is the video's own. Nothing here is a recommendation, ranking or schedule. The video gives no result for any of them.

### Card A: Voss-line cross through the band-pass line
- Reason given: the Voss line is built ahead of the filter line, so the cross comes with less lag than a normal moving-average cross (5:23-5:46).
- Rules given: Voss line crosses down through the band-pass (filter) line = sell; crosses up = buy.
- NOT given: market; bar size; period (example 10 only), predict (3 or less), bandwidth (0.1 spoken) as used for the signal; entry price; exit; stop; target; same-bar rules; whether the cross is read on the closed bar.
- Data needed: price bars of any market and bar size with enough history for the filter to settle; the indicator's source code (public, by the lead).

### Card B: Voss line beyond the threshold bands (overbought / oversold)
- Reason given: the band positions show relative highs and lows of the indicator "to give you an idea where reversals might occur" (4:47-4:57).
- Rules given: act when the Voss line moves beyond the upper or lower band without waiting for the cross. Direction implied as reversal (mine).
- NOT given: channel threshold value; band formula; entry price; exit; stop; target; what to do if price keeps going (the video itself warns of entering too early).
- Data needed: as Card A.

### Card C: Band excursion, then cross back through the filter line
- Reason given: enters after much momentum has been used up and with a confirmed turn (6:20-6:30).
- Rules given: Voss line goes beyond a band, then crosses the filter line; trade that cross.
- NOT given: maximum time between the excursion and the cross; exit; stop; target; threshold value; settings as in Card A.
- Data needed: as Card A.

### Card D: Lead of the Voss line over the band-pass line (a property, not a trade)
- Reason given: negative group delay; peaks of the Voss line occur before peaks of the band-pass line by about "predict" bars (3:41-4:13).
- Rules given: none; it is a measurable claim (turning points of the Voss line against the band-pass line, and against price).
- NOT given: which turning points count; how far the lead is on real markets; whether it holds on raw price tops and bottoms (only the band-pass line is compared on screen, and a few charts show price tops lining up).
- Data needed: price bars; the indicator code; a definition of turning point.

### Card E: Trending-market failure
- Reason given: the indicator tracks cycles; in a one-way market it gives good entries one way and bad entries the other way (6:31-6:51; screen: "Bad sell signals").
- Rules given: none beyond "do not rely on it when the market only moves in one direction". It is not a rule that can be run without a trend definition.
- NOT given: a trend test; what to do instead; period choice in trends.
- Data needed: price bars and an owner definition of "trending".
