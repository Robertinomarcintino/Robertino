Written 2026-12-06 by the Market analysis module from the publications' open source through the owner's TradingView connection; logic paraphrased, code not copied; nothing tested.
Third-party source is kept outside this repository. STATUS: the TradingView daily quota was exhausted at the first get-source call for Optimized Trend Tracker; no further look-ups were made. Every entry below is therefore NOT FETCHED, not 'closed' and not 'not found', except where a search result is quoted.

Update 2026-12-06 (O-156): entry 1 (Optimized Trend Tracker) has since been read from the source the owner pasted. Chandelier Exit (rank 7 of the same video) is in file A, section 3. Entry 2 (Hull Suite) likewise (O-157), entry 3 (Nadaraya-Watson kernel) likewise (O-158). Entry 5 (Zero-Lag MA Trend Levels) likewise (O-159). Entries 4 (Ultimate RSI) and 6 (Quantifica Voss) are still NOT FETCHED.

# B. Top-10 set (non-AI)

## 1. Optimized Trend Tracker (OTT)
- Publication: Optimized Trend Tracker (short title OTT). Author handle: KivancOzbilgic (the source's copyright line; its header credits another person as creator and developer of the method). Found earlier by search as script id PUB;NBOLc1UjIKuxR1GvpdezORPeqIhY7FpU, version 3.0. Source pasted by the owner from the platform's source view on 2026-12-06 (O-156); the paste carries no version number, so "this is version 3.0" is not verified. Access: open.
- Licence line: Mozilla Public License 2.0. Pine version: 4. Source lines: 114. Stored outside this repository.
- Inputs (defaults): Source close; OTT Period 2; OTT Percent 1.4; Show Support Line true; Show Support Line Crossing Signals true; Show Price/OTT Crossing Signals false; Show OTT Color Changes false; Show OTT Color Change Signals false; Highlighter true; Moving Average Type VAR (menu: SMA, EMA, WMA, TMA, VAR, WWMA, ZLEMA, TSF).
- Logic in words (defaults):
  1. Support line = the VAR average of the source: a smoothing whose speed follows momentum. Base factor = 2 / (period + 1) (2/3 at period 2). Over a fixed 9 bars the up-moves and the down-moves of the source are summed; momentum ratio = (ups - downs) / (ups + downs), taken as 0 where it cannot be computed. New value = factor x |ratio| x source + (1 - factor x |ratio|) x previous value; the previous value is 0 before the first bar, so the line starts from 0 and needs history to settle. The 9 is fixed in the code, not an input.
  2. Offset = support line x percent / 100 (1.4%).
  3. Long stop = support line minus offset; while the support line is above the previous long stop it may only rise (larger of new and previous), otherwise the new value. Short stop = support line plus offset; while the support line is below the previous short stop it may only fall, otherwise the new value.
  4. Direction starts up. From down it turns up when the support line is above the previous short stop; from up it turns down when the support line is below the previous long stop.
  5. Trail = long stop while up, short stop while down. OTT = trail x (200 + percent) / 200 when the support line is above the trail, else trail x (200 - percent) / 200 (0.7% above or below the trail at the default).
  6. The line drawn and used in every signal is OTT of two bars earlier.
  7. Signals shown by default: Buy = the support line crosses above the two-bars-earlier OTT; Sell = crosses below. Off by default: source price crossing that line; colour change of the line (OTT two bars earlier against three bars earlier).
  8. Other average types of the menu (not default): SMA, EMA, WMA, a triangular average, a Wilder-type average (factor 1 / period), a zero-lag EMA, a time-series forecast from a linear regression.
- Look-ahead and repainting: no request to another bar size, no negative offset, no pivots, no re-fitting. The two-bar shift is a delay (older values), not a look ahead. Uses the close of the still-open bar until it closes. Changes after the bar has closed: no.
- Against the video (tSTd_kvNFGw, rank 10): "a fast adaptive moving average (support line) plus a trailing line 1.4% away; signal when the support line crosses the OTT line; percent 1.4": equal to the published defaults (VAR, period 2, percent 1.4, support-line crossing shown by default). The video gives no other parameter; the defaults give them (D-123).
- Used in: tSTd_kvNFGw (rank 10).

## 2. Hull Suite (InSilico)
- Publication: "Hull Suite by InSilico" (the study's own title; a comment line says the pack was "tinkered by InSilico"). Source pasted by the owner from the platform's source view on 2026-12-06 (O-157), not fetched through the connection: script id and version number not known. Access: open.
- Licence line: none in the source. Pine version: 4. Source lines: 51. Stored outside this repository.
- Inputs (defaults): Source close; Hull Variation Hma (menu: Hma, Thma, Ehma); Length 55 (the input's own label: 180-200 for floating support/resistance, 55 for swing entry); Length multiplier 1.0; "Show Hull MA from X timeframe?" false; Higher timeframe 240 minutes (used only when that switch is on); Color Hull according to trend true; Color candles false; Show as a Band true; Line Thickness 1; Band Transparency 40.
- Logic in words (defaults):
  1. Hull average of the source over the length: a weighted average, over the rounded square root of the length (7 at length 55), of [2 x weighted average over half the length minus weighted average over the full length].
  2. Half of 55 is 27.5. Whether the platform takes that as 27 or as 28 bars is NOT verified here; it is settled when the rebuild is compared with the original on the platform.
  3. The band is the line now and the line two bars earlier. Colour: green when the line is above its value two bars earlier, red otherwise (equal counts as red).
  4. The script draws no Buy / Sell label. Its two alerts: "trending up" when the line crosses above its value two bars earlier, "trending down" for the opposite cross. The colour flip and these alerts are the same event except where the two values are equal.
  5. Other variations of the menu (not default): the same construction with exponential averages (Ehma); a three-average variant (Thma) run on half the length.
- Look-ahead and repainting: at the defaults no request to another bar size, no negative offset, no pivots. Uses the close of the still-open bar until it closes. Changes after the bar has closed: no. With the higher-timeframe switch ON (not default) the line comes from a request to another bar size with no look-ahead argument written; how that behaves on old and on live bars is NOT verified here and is not needed for the default.
- Against the video (tSTd_kvNFGw, rank 6): "a Hull moving average drawn as a band, green when rising, red when falling; signal on colour flip", length not given: the published defaults give it (Hma, close, length 55; D-123).
- Used in: tSTd_kvNFGw (rank 6).

## 3. Nadaraya-Watson: Rational Quadratic Kernel (Non-Repainting) (jdehorty)
- Publication: "Nadaraya-Watson: Rational Quadratic Kernel (Non-Repainting)". Author: jdehorty (the source's copyright line). Source pasted by the owner from the platform's source view on 2026-12-06 (O-158), not fetched through the connection: script id and version number not known. Access: open.
- Licence line: Mozilla Public License 2.0. Pine version: 5. Source lines: 63. Stored outside this repository.
- Inputs (defaults): Source close; Lookback Window 8.0; Relative Weighting 8.0; Start Regression at Bar 25; Smooth Colors false; Lag 2 (used only for the smooth-colour mode); two colours. The study header carries the platform's standard bar-size setting, empty by default (= the chart's bar size).
- Logic in words (defaults):
  1. Estimate = weighted average of the source over the current bar and the 26 bars before it (27 values: the loop runs from 0 to 1 + the start-bar input, and the "size" it adds is always 1). Weight of the value i bars back = (1 + i x i / (window x window x 2 x weighting)) to the power minus weighting; at the defaults (1 + i x i / 1024) to the power -8. The newest bar has weight 1, older bars less.
  2. No estimate until 27 bars exist.
  3. Colour (default mode, by rate of change): the bullish colour when the estimate is above the estimate of the previous bar, the bearish colour otherwise (equal counts as bearish).
  4. Colour-change events of the default mode: turned bullish = the estimate rises now and fell on the previous bar; turned bearish = it falls now and rose on the previous bar. (A flat step in between gives a colour flip without this event; with real prices that is a rarity.)
  5. Smooth-colour mode (not default): a second estimate with window 8 minus the lag (6); colour and events from the second estimate crossing the first.
  6. Quirk: the hidden output "Alert Stream" gives -1 on the turn to bullish and +1 on the turn to bearish (the two variable names are swapped in the code). The alert titles and messages themselves are right. A rebuild must take the events from the rule in point 4, not from the sign of that stream.
- Look-ahead and repainting: only the current bar and bars before it are used; no negative offset, no re-fitting of old bars (the "non-repainting" of the title). At the default no request to another bar size. Uses the close of the still-open bar until it closes. Changes after the bar has closed: no.
- Against the video (tSTd_kvNFGw, rank 8): "kernel regression on about the last 25 closes, newest weighted most; non-repainting version; the line turning green or red is the signal": fits the published defaults (close, window 8, weighting 8, start bar 25 = 27 values, colour by rate of change). The video gives no other value; the defaults give them (D-123).
- Used in: tSTd_kvNFGw (rank 8).

## 4. Ultimate RSI, LuxAlgo - NOT FETCHED (quota). Used in: tSTd_kvNFGw (rank 5).
## 5. Zero-Lag MA Trend Levels (ChartPrime)
- Publication: "Zero-Lag MA Trend Levels [ChartPrime]". Author: ChartPrime (the source's copyright line). Source pasted by the owner from the platform's source view on 2026-12-06 (O-159), not fetched through the connection: script id and version number not known. Access: open.
- Licence line: Mozilla Public License 2.0. Pine version: 5. Source lines: 77. Stored outside this repository.
- Inputs (defaults): Length 15; Trend Levels true; two colours. Fixed in the code, not an input: ATR over 200 bars for the height of the level box.
- Logic in words (defaults):
  1. EMA of the close over 15 bars.
  2. Zero-lag line = EMA over the same 15 bars of [close plus (close minus that EMA)].
  3. Up signal = the zero-lag line crosses above the EMA; down signal = it crosses below. A small diamond is drawn on the zero-lag line at each signal.
  4. Colours only: the zero-lag line by its value against three bars earlier; the EMA by which side of the zero-lag line it is on.
  5. Trend level: at an up signal a box from the zero-lag line down to that line minus one 200-bar ATR; at a down signal a box from the line plus one ATR down to the line. The box carries the close of the signal bar as text and is extended to the right bar by bar until the next signal draws a new one.
  6. Triangle labels: a down triangle when the high crosses below the bottom of the current box, no signal on this bar or the previous one, and the EMA is above the zero-lag line; an up triangle when the low crosses above the top of the box, no signal on this or the previous bar, and the EMA is below the zero-lag line.
- Look-ahead and repainting: no request to another bar size, no negative offset in any calculation. One display point: each triangle label is placed on the bar BEFORE the bar on which its condition is met (at that earlier bar's high or low), so on the chart it stands one bar earlier than it could be known. A rebuild must date it to the bar on which the condition is met. The cross signals (diamonds) are not shifted. Uses the close, high and low of the still-open bar until it closes. Changes after the bar has closed: no.
- Against the video (tSTd_kvNFGw, rank 4): "a 15-period EMA and a zero-lag version; signal when the zero-lag line crosses the EMA; a box is drawn at that price as the trend level"; EMA 15 stated, zero-lag length not given: the code uses the one length input (15) for both (D-123).
- Used in: tSTd_kvNFGw (rank 4).

## 6. Quantifica Voss, Quantifica - NOT FETCHED (quota). The video description link is tradingview.com/script/toTH4npY-Quantifica-Voss/ (the short code toTH4npY is the public URL id, not the script id). Used in: qgFzxaffb04.
## Not looked up, built-in or not an indicator named by author: Williams Alligator, EMA 9/21 cross, Donchian Channels (built-in, tSTd_kvNFGw ranks 9, 3, 1); EMA on RSI (video Cj2-u2XplpA, built-in RSI and EMA, no third-party script named). UT Bot and TMA Overlay (named in 7gx3OPJYazQ as tested alone and not kept; added at the end of the list per instruction, NOT FETCHED, authors not given).

Update 2026-12-06 (O-174): UT Bot Alerts has since been read from the source the owner pasted; its logic is in `indicator_logic_A_trend_set.md` section 6. TMA Overlay likewise (O-175): `indicator_logic_A_trend_set.md` section 7.
