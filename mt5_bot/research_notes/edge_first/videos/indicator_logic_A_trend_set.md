Written 2026-12-06 by the Market analysis module from the publications' open source through the owner's TradingView connection; logic paraphrased, code not copied; nothing tested.
Third-party source is kept outside this repository. Scope: the indicators of video 7gx3OPJYazQ (NQ setups).

# A. Trend set

## 1. Supertrend
- Publication: Supertrend. Author handle: KivancOzbilgic. Script id: PUB;VfOPXWDHDPhORvJYRTcuHOyeqpOcRR45. Version: 3.0. Access: open (fetched by the lead).
- Licence line in header: none in the saved file. Pine version: 4. Source lines: 37 (plus the one fetch comment line in the private copy).
- Inputs (defaults): ATR Period 10; Source hl2; ATR Multiplier 3.0; "Change ATR Calculation Method" true; Show Buy/Sell signals true; Highlighter true.
- Calculation:
  1. Range: if the method switch is true, ATR is Wilder's RMA of true range over the period (the built-in atr); if false, a simple moving average of true range over the same period.
  2. Lower band = source minus multiplier times ATR. Upper band = source plus multiplier times ATR.
  3. Lower band is ratcheted: if the previous close was above the previous lower band, the new lower band is the larger of itself and the previous lower band; otherwise it is taken as computed. First bar: previous band is taken as the band itself.
  4. Upper band is ratcheted the mirror way: if the previous close was below the previous upper band, the new upper band is the smaller of itself and the previous upper band; otherwise as computed.
  5. Trend state starts at +1 (up) and carries over. It flips to up if it was down and the current close is above the previous (already ratcheted) upper band; it flips to down if it was up and the current close is below the previous lower band. Otherwise it keeps its value. Strict inequalities, so equality keeps the state.
  6. The plotted line is the lower band while up, the upper band while down.
- Signal: Buy on the bar where the state changes from down to up; Sell where it changes from up to down. The state uses the close of the current bar, so the signal is known only at the close of that bar (on a live bar it can appear and disappear until the close).
- Look-ahead and repainting: no higher-timeframe request (the study header has an empty resolution setting, so the chart timeframe is used; the owner may type another resolution there, which is the standard Pine mechanism with Pine's default merge behaviour). No negative offsets, no pivots, no re-fitting. Uses values of the still-open bar (close) until it closes. Changes after the bar has closed: no. (On the open bar: yes, until the close.)
- Used in: video 7gx3OPJYazQ (setup 1; also as 15-minute filter).

## 2. AlphaTrend
- Publication: AlphaTrend (short title AT). Author handle: KivancOzbilgic. Script id: PUB;a6b9fdb570244e3db61b0e74ddbba94f. Version: 3.0. Access: open.
- Licence line: Mozilla Public License 2.0. Pine version: 5. Source lines: 51.
- Inputs (defaults): Multiplier 1; Common Period 14; Source close (used only when the no-volume switch is on); Show Signals true; "Change calculation (no volume data)?" false.
- Calculation:
  1. Range = simple moving average (not Wilder) of true range over the period.
  2. Lower candidate = low minus multiplier times range. Upper candidate = high plus multiplier times range.
  3. Momentum test: with volume, Money Flow Index of hlc3 over the period is at or above 50; with the switch on, RSI of the source over the period is at or above 50.
  4. If the test is true: the line becomes the lower candidate, but is not allowed to fall below its previous value (so it can only rise or stay). If the test is false: the line becomes the upper candidate, but is not allowed to rise above its previous value (it can only fall or stay). Previous value on the first bar is 0 (nz), so the first bars are driven by that.
  5. A second line is the AlphaTrend value two bars back.
- Signal: Buy = the AlphaTrend line crosses above its two-bars-back value; Sell = crosses below. The label is shown only when the previous opposite-direction cross event ordering holds (a buy label is shown only if no sell cross occurred since the previous buy cross, i.e. alternation filter via bars-since counts). The cross is computed on the close of the bar; known at the bar close. Separate alerts exist labelled "confirmed" that fire one bar later.
- Look-ahead and repainting: no higher-timeframe request (header timeframe empty), no offsets, no pivots, no re-fitting. Uses the open bar's low, high and MFI until it closes. Changes after the bar has closed: no.
- Note for no-volume data: with volume missing, MFI is meaningless; the switch replaces it with RSI.
- Used in: video 7gx3OPJYazQ (setup 3, 2-minute and 1-hour use); video tSTd_kvNFGw (rank 2).

## 3. Chandelier Exit (everget)
- Publication: Chandelier Exit (short title CE). Author: everget (the source's own copyright line names him). Source pasted by the owner from the platform's source view on 2026-12-06 (O-155), not fetched through the connection, so the script id and the publication's version number are not known. Access: open.
- Licence line: GPL-3.0. Pine version: 6. Source lines: 58. Stored outside this repository.
- Inputs (defaults): ATR Period 22; ATR Multiplier 3.0; Use Close Price for Extremums true; Show Buy/Sell Labels true; Highlight State true; Await Bar Confirmation true (alerts only).
- Logic in words:
  1. Band width = multiplier x ATR over the period (the platform's ATR: Wilder smoothing of the true range).
  2. Long stop candidate = highest close of the last 22 bars (highest high when the close switch is off) minus the band width. If the previous bar's close was above the previous bar's long stop, the long stop is the larger of the candidate and the previous long stop (it can only rise); otherwise the candidate stands as it is.
  3. Short stop candidate = lowest close of the last 22 bars (lowest low when the switch is off) plus the band width. If the previous close was below the previous short stop, the short stop is the smaller of the candidate and the previous one (it can only fall); otherwise the candidate.
  4. Direction starts as up. It turns up when the close is above the previous bar's short stop, down when the close is below the previous bar's long stop, otherwise it stays. The up test is evaluated first.
  5. Buy signal = direction up now and down on the previous bar. Sell signal = the mirror. The drawn line is the long stop while up and the short stop while down.
  6. First bars: where no previous stop exists the current candidate stands in for it. Before 22 bars exist the highest / lowest and the ATR are not available.
- Look-ahead and repainting: no request to another bar size, no negative offset, no pivots, no re-fitting. Uses the close of the still-open bar, so on the open bar a flip can appear and vanish until the close. Changes after the bar has closed: no. The bar-confirmation switch concerns alerts only.
- Against the videos: tSTd_kvNFGw (rank 7) states 22 candles, 3 ATR, highest close (lowest close for shorts): equal to the published defaults. 7gx3OPJYazQ gives no settings ("the 4-minute Chandelier Exit turns down"): the published defaults apply (D-123), and "turns down" is the publication's own Sell signal (direction flips from up to down).
- Used in: video 7gx3OPJYazQ (helper exit, 4-minute chart); video tSTd_kvNFGw (rank 7).

## 4. CM_Ultimate_MA_MTF_V2 ("Ultimate MA")
- Publication: CM_Ultimate_MA_MTF_V2. Author handle: ChrisMoody. Script id: PUB;255. Version: not numbered (the tool reports "-1.0"; the script dates from 2014). Access: open.
- Licence line: none. Pine version: no version line, so Pine v1 (old syntax, study()). Source lines: 97 (excluding the fetch comment line; some are blank).
- Inputs (defaults): Use current chart resolution true; custom resolution "D" (used only if the first is off); MA length 20; Tilson T3 factor 7 (times 0.1 = 0.7); MA type 1 (1 SMA, 2 EMA, 3 WMA, 4 Hull, 5 VWMA, 6 RMA, 7 TEMA, 8 Tilson T3); highlight price crossing MA1 false; colour by direction true; colour smoothing 2; optional 2nd MA false; highlight crossing MA2 false; 2nd MA length 50; 2nd T3 factor 7; 2nd MA type 1; colour 2nd MA by direction true; show dots on cross of the two MAs false. Two "warning" boolean inputs have no effect.
- Calculation:
  1. Source is always the close (no source input).
  2. MA1 of the chosen type over the length. Hull = WMA of (2 x WMA(len/2) minus WMA(len)) with length rounded square root of len. TEMA = 3 x (EMA1 minus EMA2) plus EMA3, each EMA applied on the previous one. Tilson T3 = a generalised-DEMA step "EMA x (1+f) minus EMA-of-EMA x f" applied three times in a row, f = factor x 0.1. RMA is Wilder smoothing. VWMA uses volume.
  3. MA2 is the same menu with its own length/type. Quirk: if the 2nd MA type is TEMA (7), the code uses the first MA's EMA chain (length 1st MA), not the 2nd length. Other types use the 2nd length.
  4. Each MA is passed through a security() request on the chart's own timeframe by default (resolution = current period), or on the custom resolution if the checkbox is off.
  5. Colour of the MA1 line: green when MA1 is at or above its own value `smoothing` bars ago, red when lower. The 2nd MA's colour uses MA1's up/down flags too (not its own).
- Signal: no buy/sell labels. The video uses the MA colour (green = up, red = down) as a state; optional yellow bar highlight when a bar opens on one side of MA1 and closes on the other (open below and close above, or the reverse); optional cross dots between MA1 and MA2 using the built-in cross function. State is known at the bar close for the same timeframe.
- Look-ahead and repainting: uses security() on the chosen resolution with no look-ahead argument written. In Pine v1 the omitted argument has a different default than in current Pine (my recollection of the Pine documentation is that old versions defaulted to look-ahead on; NOT verified here, to be checked by running the script). With the default setting (current chart resolution) the request is on the same timeframe and there is no effect. With a higher timeframe chosen, the value for the still-forming higher-timeframe bar is used and can change until that bar closes; with look-ahead on it can show higher-timeframe values early in historical bars (leak). No negative offsets, no pivots, no re-fitting. Changes after the bar has closed: no on the current resolution; only via the "Use different timeframe" input on higher timeframes.
- Used in: video 7gx3OPJYazQ (setup 2, colour state as a filter/entry; also in the "ten as it comes" test).

## 5. CM Sling Shot System
- Publication: CM_SlingShotSystem (searched as "CM Sling Shot System"). Author handle: ChrisMoody. Script id: PUB;595. Version: not numbered (tool reports "-1.0"; created 2014-10-05). Access: open.
- Licence line: none. Pine version: v1 (no version line, study()). Source lines: 45 (excluding the fetch comment line).
- Inputs (defaults): show aggressive entry true; show conservative entry true; show trend triangles true; "only choose 1" flag false (has no effect in the code); show conservative entry arrows true; show B/S letters false. No length inputs: the two EMA lengths are fixed in the code.
- Calculation (all on the chart timeframe, source close):
  1. Fast EMA of close, length 38. Slow EMA of close, length 62 (standard EMA, recursive).
  2. Trend state: up when fast >= slow, down when fast < slow (triangles at bottom/top of the chart). The MA colour uses strict greater/less (yellow only when exactly equal).
  3. Aggressive entry (a pullback alert, yellow bar): up-trend (fast > slow) and the close is below the fast EMA; or down-trend (fast < slow) and the close is above the fast EMA.
  4. Conservative entry (aqua bar, arrow, optional letter B or S): long when fast > slow, the previous close was below the fast EMA and the current close is above it; short is the mirror (fast < slow, previous close above fast EMA, current close below). Comparison of the previous close uses the current bar's fast EMA value, not the previous bar's.
- Signal: conservative long / short entry as defined in step 4, known at the close of that bar (the close on a live bar can flip it until the bar closes). The system is a trend-side pullback re-entry, with the 38/62 EMA order as the trend filter.
- Look-ahead and repainting: no security() or higher-timeframe request, no negative offsets (the shape offsets are 0), no pivots, no re-fitting. Uses the open bar's close until it closes. Changes after the bar has closed: no.
- Used in: video 7gx3OPJYazQ (named on screen as a "Sling Shot" indicator, listed in the owner's screenshot table).

## 6. UT Bot Alerts (author per the video: QuantNomad)
- Publication: "UT Bot Alerts". The pasted source carries no copyright or author line; the video 7gx3OPJYazQ names QuantNomad as the author (its picture of the ten indicators). Source pasted by the owner from the platform's source view on 2026-12-06 (O-174), not fetched through the connection: script id, author and version number are not confirmed by the lead. Access: open. Self-contained.
- Licence line: none. Pine version: 4. Source lines: 42. Stored outside this repository.
- Inputs (defaults): Key Value 1 ("changes the sensitivity"); ATR Period 10; Signals from Heikin Ashi Candles false.
- Logic in words (defaults):
  1. Distance = Key Value x ATR over 10 bars (the platform's ATR) = 1 ATR.
  2. Trailing line, bar by bar, source = close: if this close and the previous close are both above the previous line, line = the higher of the previous line and (close minus distance), so it only rises; if both are below, line = the lower of the previous line and (close plus distance), so it only falls; otherwise (the close has gone through the line) the line jumps to close minus distance when the close is above the previous line, else to close plus distance. Start: 0.
  3. Buy = the close crosses above the line (close above the line now, at or below it on the previous bar). Sell = the close crosses below the line. (The code compares the line with a 1-bar average of the close, which is the close itself.) Bars are coloured green above the line, red below.
  4. Heikin Ashi switch (off by default): the close of Heikin Ashi candles of the same bar size replaces the close, requested without look-ahead. Not used at the defaults.
- Look-ahead and repainting: none at the defaults; no pivots, no negative offset, no other bar size. Uses the still-open bar's close until it closes. Changes after the bar has closed: no.
- Against the videos: 7gx3OPJYazQ lists it among the ten indicators run "as they come" at default settings on the Nasdaq future (its picture: the largest loss of the ten, the video's figure); it is not used in any of that video's four setups. tSTd_kvNFGw lists it among "the other 26" (its picture: edge over a coin flip 1.03, the video's figure), tested there in that video's common frame. Neither video states a setting for it; the published defaults are Key Value 1 and ATR 10 (D-123).
- Used in: 7gx3OPJYazQ (tested alone); tSTd_kvNFGw (one of the other 26). No strategy card of its own in the register.

## 7. TMA Overlay (author per the video: read from a blurred picture as ArtyFXC)
- Publication: "TMA Overlay". The pasted source carries no copyright or author line; the video 7gx3OPJYazQ shows the author blurred (read as ArtyFXC, doubtful). Source pasted by the owner from the platform's source view on 2026-12-06 (O-175), not fetched through the connection: script id, author and version number are not confirmed by the lead. Access: open. Self-contained.
- Licence line: none. Pine version: 4. Source lines: 173. Stored outside this repository.
- Inputs (defaults): only switches and the session shading. Show 100 Line true; Show Trend Fill true; Show Bearish / Bullish 3 Line Strike true; Show Bearish / Bullish engulfing candles true; Show Trade Session true; Timezone America/Chicago; label "CME Open"; analysis start 7:00; session 8:30 to 12:00; Monday to Friday. Fixed in the code (their inputs are switched off): the four average lengths 21, 50, 100, 200, source close.
- Logic in words:
  1. Four smoothed moving averages of the close, lengths 21, 50, 100, 200. Each starts as the simple average of its first full window and then moves by (previous x (length - 1) + close) / length. This is the same recursion as the platform's ATR smoothing.
  2. Trend fill: green when the 2-bar EMA of the close is above the 200 smoothed average, red when below.
  3. "3 Line Strike", bullish: the three bars before were all down bars (close under open) and this bar closes above the OPEN OF THE PREVIOUS BAR. Bearish: three up bars, then a close below the open of the previous bar. (The textbook pattern asks the fourth bar to pass the first bar's open; this code asks only for the previous bar's open.)
  4. Engulfing candle, bullish: this bar opens at or below the previous close AND below the previous open, and closes above the previous open. Bearish: opens at or above the previous close AND above the previous open, and closes below the previous open. The previous bar's colour is not checked.
  5. Session shading: background colour from 7:00 and from 8:30 to 12:00 Chicago time on weekdays. It colours the chart only; no signal depends on it.
  6. Alerts exist only for the two engulfing patterns. The script has no Buy or Sell signal of its own and no rule that joins the averages with the patterns.
- Look-ahead and repainting: none; no other bar size, no negative offset, no pivots. The patterns use the still-open bar's close until it closes. Changes after the bar has closed: no.
- Against the video: 7gx3OPJYazQ lists it among the ten indicators run "as they come" at default settings, long and short, on the Nasdaq future (its picture: a loss, the video's figure), and among the nine candidates not kept for its fourth setup. The video does not say which of the script's marks was traded (3 Line Strike, engulfing, or the trend colour), so what the video tested with this script is NOT GIVEN. From the code, three parts can be taken as they are written: the 3 Line Strike mark, the engulfing mark, and the side given by the trend fill.
- Used in: 7gx3OPJYazQ (tested alone). No strategy card of its own in the register.

## 8. Machine Learning Adaptive SuperTrend (AlgoAlpha)
- Publication: "Machine Learning Adaptive SuperTrend [AlgoAlpha]" (short title "AlgoAlpha - Adaptive SuperTrend" with a robot sign). Author: AlgoAlpha (the source's copyright line; the video 7gx3OPJYazQ gives the same). Source pasted by the owner from the platform's source view on 2026-12-06 (O-176), not fetched through the connection: script id and version number not known. Access: open.
- Licence line: Mozilla Public License 2.0. Pine version: 5. Source lines: 166. Stored outside this repository.
- Imports: the platform's own public library "ta" (TradingView/ta, version 7). The script calls only ATR, highest, lowest and the two cross tests, which are the platform's built-in functions; as far as I can tell no function of the imported library is used (its functions carry other names). Not verified on the platform; the comparison with the original (D-128 step 2) settles it.
- Inputs (defaults): ATR Length 10; SuperTrend Factor 3; Training Data Length 100; first guesses for the high / medium / low volatility centre 0.75 / 0.5 / 0.25 of the range of the ATR over the training window; colours.
- Logic in words (defaults):
  1. Volatility = ATR over 10 bars.
  2. On every bar (once 100 bars exist): the last 100 ATR values, this bar's included, are sorted into three groups (high, medium, low) by the usual "nearest centre" method (k-means in one dimension): start from three centres at 75 %, 50 % and 25 % of the way between the lowest and highest ATR of the window; give each value to the nearest centre; move each centre to the mean of its values; repeat until the centres stop moving. A value exactly as near to two centres goes to none.
  3. This bar's ATR is given to the nearest of the three final centres. The number printed on the chart is 3 for high, 2 for medium, 1 for low.
  4. SuperTrend with factor 3 is then computed in the ordinary way (mid price plus and minus factor x width, bands that only tighten until the close passes them), but the width is the CENTRE of this bar's group, not this bar's ATR. So the band uses one of three widths that are re-estimated every bar.
  5. Shown and alerted: an up arrow when the side turns up, a down arrow when it turns down (the alerts wait for the bar to close); alerts when the volatility group changes.
- What the "machine learning" is: the grouping of the last 100 ATR values in point 2. It only chooses the band width. The trend rule itself is the plain SuperTrend.
- Look-ahead and repainting: none; no other bar size, no negative offset. Every value depends only on about the last 100 bars plus the ATR's start-up, not on where the chart's history begins. Uses the still-open bar until it closes. Changes after the bar has closed: no.
- Small faults in the code that do not touch the signals: the table on the chart shows the sizes of the high and the low group swapped; one alert is defined twice. If a group ends up empty its centre has no value; how the platform's loop then behaves is to be seen in the comparison with the original.
- Against the video: 7gx3OPJYazQ lists it among the ten indicators run "as they come" at default settings, long and short, on the Nasdaq future (its picture: a loss, the video's figure) and among the nine candidates not kept for its fourth setup. The video states no setting; the published defaults are ATR 10, factor 3, training 100 (D-123).
- Used in: 7gx3OPJYazQ (tested alone). No strategy card of its own in the register.

## 9. Pivot Point SuperTrend (LonesomeTheBlue)
- Publication: "Pivot Point SuperTrend". Author: LonesomeTheBlue (the source's copyright line; the video 7gx3OPJYazQ gives the same). Source pasted by the owner from the platform's source view on 2026-12-06 (O-177), not fetched through the connection: script id and version number not known. Access: open. Self-contained.
- Licence line: Mozilla Public License 2.0. Pine version: 4. Source lines: 70. Stored outside this repository.
- Inputs (defaults): Pivot Point Period 2; ATR Factor 3; ATR Period 10; Show Pivot Points false; Show Buy/Sell Labels true; Show PP Center Line false; Show Support/Resistance false.
- Logic in words (defaults):
  1. Pivots: a pivot high is a bar whose high is the highest of the 2 bars before and the 2 bars after it; pivot low likewise. Each is known 2 bars after it happened and is used only from then on.
  2. Centre line: starts at the first pivot; at every new pivot (high or low; a high is taken first if both fall on one bar) centre = (2 x centre + new pivot price) / 3. Between pivots it stays flat.
  3. Bands: lower = centre minus 3 x ATR(10); upper = centre plus 3 x ATR(10).
  4. Trailing bands as in SuperTrend: the lower one only rises while the previous close is above it; the upper one only falls while the previous close is below it.
  5. Side: up when the close is above the previous upper trailing band; down when the close is below the previous lower trailing band; otherwise unchanged (starts as up). The line shown is the lower band in an up side, the upper band in a down side.
  6. Buy = the side turns up; Sell = the side turns down. Alerts for both and for any change.
  7. Support / resistance (off by default): the last pivot low and the last pivot high, drawn 2 bars back in time. Display only.
- Difference from the ordinary SuperTrend: the bands hang on the centre of recent pivots instead of on the bar's mid price; everything else is the same rule.
- Look-ahead and repainting: none in the signals. Pivots enter the centre only after their 2 confirming bars. The pivot and level marks are drawn 2 bars back (drawing only, off by default). Uses the still-open bar's close until it closes. Changes after the bar has closed: no. The centre is a running mean since the first pivot, but each new pivot takes a third of the weight, so the first bars of the chart stop mattering after a few dozen pivots.
- Against the videos: 7gx3OPJYazQ lists it among the ten indicators run "as they come" at default settings, long and short, on the Nasdaq future (its picture: the second largest loss of the ten, the video's figure) and among the nine candidates not kept for its fourth setup. tSTd_kvNFGw shows it in its Buy/Sell group of scripts tested in that video's common frame. Neither states a setting; the published defaults are pivot period 2, factor 3, ATR 10 (D-123).
- Used in: 7gx3OPJYazQ (tested alone); tSTd_kvNFGw (one of the tested group). No strategy card of its own in the register.
