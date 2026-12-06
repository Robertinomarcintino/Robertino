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
