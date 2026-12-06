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
- Access: not found. Two searches (public scope): "Chandelier Exit" and "Chandelier" returned 20 publications, none by handle everget. Seen instead (not fetched, not the requested author): Chandelier Exit by KivancOzbilgic (open, two versions), Willybob (open), SwiftEdge, QuantAlgo, MarkitTick, others; two protected/invite-only ones. Nothing was read for this entry.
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
