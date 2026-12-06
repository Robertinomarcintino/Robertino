Written 2026-12-06 by the Market analysis module from the publications' open source through the owner's TradingView connection; logic paraphrased, code not copied; nothing tested.
Third-party source is kept outside this repository. STATUS: the TradingView daily quota was exhausted before any of these was looked up. Every entry is NOT FETCHED (no search made). Authors are as given in the video notes.

Update 2026-12-06 (O-160): entry 4 (AI Trend Detector) has since been read from the source the owner pasted; it needs two libraries that are not held (I-048). Entry 5 (Pattern Scanner AI) likewise (O-161); it is self-contained. Entry 6 (AI Neural Trend Predictor) likewise (O-164); self-contained. Entry 3 (Pro Scalper AI, version 1.0.1) likewise (O-165); self-contained; version of the video not confirmed (I-049). The other entries are still NOT FETCHED.

# C. AI / machine-learning set

## 1. SuperTrend AI (Clustering), LuxAlgo - NOT FETCHED. Used in: jK1LxA9kJ_U (#2).
## 2. AI SuperTrend (KNN Machine Learning), author not given in the video words - NOT FETCHED. Used in: 7BTHM000us4 (rank 2).
## 3. Pro Scalper AI (BullByte)
- Publication: "Pro Scalper AI [BullByte]". Author: BullByte (the source's copyright line). The source ends with a change log headed VERSION 1.0.1. Source pasted by the owner from the platform's source view on 2026-12-06 (O-165), not fetched through the connection: script id not known. Access: open. Self-contained (no imports).
- Licence line: Mozilla Public License 2.0. Pine version: 6. Source lines: 470. Stored outside this repository.
- VERSION POINT (I-049): the change log of 1.0.1 says the volatility part of the oscillator was corrected, a "constant bearish bias" removed, and that "bullish and bearish signal balance changes as a result" against earlier versions. The video (published 2026-10-28) reports strong buys winning 44% and strong sells 26%. Which version the video ran is not known, so "the exact version of the video" is NOT confirmed for this script.
- The source says of itself that its "AI Bias" is a linear-regression projection, "not an AI model or a trained machine-learning system"; that part is switched off by default.
- Inputs (defaults): higher-timeframe trend filter off (15 minutes when on); MACD filter off; Pinbar filter off; ADX Length 14; DI Length 14; ATR Length 14; HMA Length 21; Momentum Mode Stochastic RSI (menu: Stochastic RSI, Fisher RSI, Williams %R); Stoch RSI Length 12, %K 3, %D 3; Fisher RSI Length 14; Williams %R Length 14; TDI RSI 13 and signal 7 (dashboard only); Trend Weight 0.3; Momentum Weight 0.3; Volatility Weight 0.2; Volume Weight 0.2; Base Upper Threshold 25; Base Lower Threshold -25; Dynamic Threshold Multiplier 0.5; Oscillator Std Dev Lookback 50; Adaptive Hysteresis on; Base Hysteresis Gap 1.0; Hysteresis Volatility Multiplier 1.0; Dynamic Weighting on; Max Volatility Factor 2.0; Max Trend Factor 1.5; Volume Lookback 50; AI Forecast off (length 20, 2 bars ahead, shift 1.5, smoothing on); Latching on.
- Logic in words (defaults):
  1. Every calculation uses closed bars only: on a still-open bar each price is replaced by the previous bar's value.
  2. Trend part: +DI and -DI over 14 and ADX over 14 (Wilder smoothing); side = which DI is larger; strength = (ADX - 20) / 20 limited to 0..1; trend part = side x strength.
  3. Momentum part (Stochastic RSI): RSI over 12, its position inside its own 12-bar high-low range, smoothed 3 then 3; scaled to -1..+1.
  4. Volume part: on-balance volume built in the code, placed inside its own 50-bar range and scaled to -1..+1 (flat range = 0; no volume = left out).
  5. Volatility: ATR over 14 divided by the close. It has no side; it only enters the divisor.
  6. Dynamic weights: trend weight 0.3 x (ADX / 25, limited to 0..1.5); volatility weight 0.2 x ((ATR / close) / 0.005, limited to 0..2.0); momentum 0.3 and volume 0.2 fixed.
  7. Oscillator = 100 x (trend weight x trend + momentum weight x momentum + volume weight x volume) / (sum of all weights in use, the volatility weight included).
  8. Dynamic levels: upper = 25 + 0.5 x standard deviation of the oscillator over 50 bars; lower = the mirror.
  9. Hysteresis gap = 1.0 + 1.0 x standard deviation of the one-bar changes of the oscillator over 50 bars. A zone switches on beyond its level plus the gap and off only inside its level minus the gap. Base zones use 25 / -25, strong zones use the dynamic levels.
  10. Local trend: close above or below a Hull average over 21 (the script's own Hull function, half length and root length rounded).
  11. Strong Buy = strong buy zone on, close above the Hull average, ADX above 20 (plus the optional filters when on). Strong Sell = the mirror. Early Buy = base buy zone on and strong buy zone not on. Early Sell = the mirror.
  12. Latching (on): the shown state stays until a defined change: Early Buy becomes Long on a Strong Buy or falls back to neutral when its condition ends; Long stays until a Strong Sell (then Short) or an Early Sell; the mirror for the sell side. Markers are drawn on every bar of a state, so the first bar of a state is the signal.
  13. The script defines no alert.
  14. Off by default: the higher-timeframe filter (previous completed higher-timeframe Hull average, requested the standard non-repainting way), the MACD (12, 26, 9) and Pinbar filters, the regression "AI Bias" that shifts the levels by 1.5.
- Look-ahead and repainting: closed-bar data throughout; states change on closed bars only; no negative offset, no pivots. The optional higher-timeframe request takes the previous completed bar. Changes after the bar has closed: no.
- Against the video (jK1LxA9kJ_U, its number 5; register V10-E): weights 0.3 (up to x1.5), 0.2 (up to x2), 0.3, 0.2; levels 25; ADX 20; higher-timeframe filter 15 minutes: equal to the defaults of this version. See the version point above.
- Used in: jK1LxA9kJ_U (#5; register V10-E).

## 4. AI Trend Detector (Adaptive Signals) (Alien_Algorithms)
- Publication: "AI Trend Detector | Adaptive Signals [NeuraLib Machine Learning]" (short title "AI Trend Detector [Alien_Algorithms]"). Author: Alien_Algorithms (the source's copyright line). Source pasted by the owner from the platform's source view on 2026-12-06 (O-160), not fetched through the connection: script id and version number not known. Access: open.
- Licence line: Creative Commons BY-NC-SA 4.0 (non-commercial, share-alike; the header names the author for commercial licensing). Pine version: 6. Source lines: 424. Stored outside this repository.
- NOT SELF-CONTAINED: the script imports two libraries of the same author, NeuraLib (version 1) and NeuraLib_Models (version 1). The whole neural network (layers, starting weights from the seed, the optimizer, the training step, the rolling dataset and its scaler) lives in those libraries, whose source is NOT held. Until it is, the indicator cannot be rebuilt.
- Header settings that matter: calculation limited to the last 2,500 bars of the chart.
- Inputs (defaults): Price source close; Adaptive MA length 34; Fast response 4; Slow response 60; Decision volatility 30; Trend horizon 8; Neutral threshold 0.6; Probability temperature 1.0; Temporal state window 30; Temporal filters 6; Temporal kernel 3; Temporal conv layers 1; Classifier neurons 12; Classifier layers 1; Dropout 0.0; Learning rate 0.003; Random seed 13; Training windows 60; Training passes 1; Train every N bars 4; Historical train window 1000; Zero-lag smoothing 6; AI MA cloud strength 1.6; Chart triangles true; Triangle trigger "Rotation inside zone"; Rotation confirmation 1; Overbought level 65.0; Oversold level 18.2; display switches and colours.
- Logic in words (defaults):
  1. Adaptive average (Kaufman style) of the source: efficiency = net move over 34 bars divided by the summed bar-to-bar moves over 34 bars; smoothing factor = (efficiency x (fast - slow) + slow) squared, with fast = 2/5 and slow = 2/61; starts at the source.
  2. Three inputs per bar: the one-bar percent change of the source; the value of the adaptive average; the percent distance of the source from it.
  3. Training label for the bar 8 bars back, made only once those 8 bars have passed: the percent move from that bar to now, divided by that bar's volatility scaled to 8 bars (standard deviation of one-bar changes over 30 bars x square root of 8, in percent of price). Above +0.6 = Bull, below -0.6 = Bear, between = Neutral.
  4. Model (in the libraries): the last 30 bars x 3 inputs, standardised by the dataset's own scaler; one temporal convolution layer (6 filters, 3 bars wide), an average over time, one layer of 12 units, 3 outputs; cross-entropy loss, AdamW with step 0.003, gradient clipping, seed 13.
  5. Training: on closed bars only, on every bar whose index is a multiple of 4, one pass over the last 60 windows, and only inside the last 1,000 bars before the last bar of the chart as loaded (or on live bars).
  6. Output once the model has trained: three probabilities; gauge = 50 + half of (Bear minus Bull), so high = bearish / "overbought" and low = bullish / "oversold"; confidence = the larger of Bull and Bear.
  7. Smoothing of the gauge: twice an EMA over 12 bars minus the EMA of that EMA (input 6 x 2), limited to 0..100.
  8. Triangles, default mode "Rotation inside zone": an up triangle when the gauge made a low (one bar either side) at or below 18.2; a down triangle when it made a high at or above 65. The triangle is drawn on the bar that confirms the turn (one bar after the turn), on closed bars only. Other modes of the menu: crossing into the zone, going out of the zone.
- Look-ahead and repainting: no request to another bar size; training labels use only moves that have already happened; the triangles are not drawn back in time. BUT the history is not fixed: training runs only inside the last 1,000 bars before the chart's last bar at loading time, so the model that produces the value of a past bar depends on the day the chart is loaded. Loaded on a later day, the same past bar can show a different value and a different triangle (how large the difference is has not been measured here). Outside roughly the last 1,000 bars the script shows no model output at all.
- Consequence for testing (the lead's reading of the code): a back-test over years is not possible with this script as published, and the triangles a chart shows for past bars are not what was shown on those days. A test of them can only be (a) forward, from signals recorded live, or (b) a rebuild that re-trains as of each day, which needs the two libraries and is then a declared different version of what the chart shows. Logged as I-048.
- Against the video (jK1LxA9kJ_U, its number 1): "30 bars, 3 inputs per bar, label after 8 bars, retrain every 4 bars on last 60 examples, zones below 18 and above 65": equal to the published defaults (30, 3, 8, 4, 60, 18.2, 65). The video itself reports the triangles alone as "no edge" and uses them as timing under the SuperTrend AI colour (register V10-A).
- Used in: jK1LxA9kJ_U (#1; trigger of the combination V10-A).

## 5. Pattern Scanner AI (AlgoCode)
- Publication: "Pattern Scanner AI AlgoCode" (short title "PS AI AlgoCode"); a comment line in the source says v2.3. No copyright or licence line; the author's name is part of the title. Source pasted by the owner from the platform's source view on 2026-12-06 (O-161), not fetched through the connection: script id not known. Access: open. Self-contained (no imports).
- Pine version: 6. Source lines: 314. Stored outside this repository.
- Nothing in the code learns: it is fixed rules on swing points (the video's own caption says the same: "no machine learning - pure rules").
- Inputs (defaults): Pivot left 5; Pivot right 5; Level equality tolerance mode ATR; Tolerance 1.0 ATR (percent mode 1.0%, not default); Min. pattern height 0.5 ATR; Max. pattern width 200 bars; Min. pattern width 10 bars; Min. R:R 0.8; Pause between signals 10 bars; Breakout buffer 0.05 ATR; Require candle body close beyond level true; Require volume above average false (factor 1.2 of the 20-bar average); Add retest entry level true; Retest offset 0.25 ATR; Stop buffer beyond extreme 0.25 ATR; Target 2 = 1.618 x pattern height; all four pattern families on; display switches. Fixed in the code: ATR over 14 bars.
- Logic in words (defaults):
  1. Swing highs and lows with 5 bars either side (each known 5 bars after it happened). The last 20 of each are kept with their bar.
  2. Two levels are "equal" when they differ by at most 1.0 ATR (the ATR of the current bar).
  3. Break below a level: the close is under the level minus 0.05 ATR, the previous close was not, and the lower end of the candle body is under the level. Break above: the mirror.
  4. A setup counts only if: at least 10 bars since the last signal; width from the pattern's first point to now between 10 and 200 bars; entry-to-stop distance at least 0.25 ATR and entry-to-target distance at least 0.5 ATR; target distance / stop distance plus 0.15 at least 0.8 (measured WITHOUT the stop buffer).
  5. Double top: the last two swing highs equal, the last swing low lies between them in time and below both; neckline = that low; height = average of the two highs minus the neckline; signal = break below the neckline; entry = neckline, stop = the higher top, target = neckline minus height. Double bottom: the mirror.
  6. Triple top: the last three swing highs equal (first with second, second with third); neckline = the lower of the last two swing lows; height = average of the last two highs minus the neckline; break below. Triple bottom: the mirror.
  7. Head and shoulders: the middle of the last three swing highs is above both others by more than the tolerance and the outer two are equal; neckline = average of the last two swing lows; height = head minus neckline; break below; stop = the head. Inverse: the mirror.
  8. Wedges: with the last three swing highs and lows, the newest high-low range is under 0.7 of the range three swings back and that older range is above 0.5 ATR. Rising wedge (highs and lows each rising) plus a break below the last swing low = short, stop the last swing high, target the last low minus the older range. Falling wedge: the mirror, long.
  9. Only the double top / bottom checks that the low (high) lies between the two tops (bottoms) in time; the triple, head-and-shoulders and wedge rules take the last swings without that order check.
  10. Levels shown with a signal: entry = the broken level; stop = the pattern's extreme plus or minus 0.25 ATR; target 1 = one pattern height from the entry; target 2 = 1.618 heights; retest level = entry moved back 0.25 ATR; the label's R:R uses the stop WITH the buffer.
  11. Several patterns can signal on one bar; each is drawn; the alert names the first in a fixed order. One triangle per side marks the signal bar.
- Look-ahead and repainting: no request to another bar size. The swings are used only after their 5 confirming bars, so a signal uses known points. The pattern outline and (when switched on) the swing dots are drawn back at the swing bars: drawing only. Uses the close and open of the still-open bar until it closes; the alert can fire inside the open bar. Changes after the bar has closed: no.
- Against the video (jK1LxA9kJ_U, its number 3): "swing = 5 candles each side; double top = highs within 1 ATR; target 1 = pattern height; target 2 = 1.6 times height; minimum reward-to-risk 0.8 (changed to 1.2 in its second run)": equal to the published defaults (5 / 5, 1.0 ATR, one height, 1.618, 0.8). The video's own numbers are from simulated data (its description and a caption say so).
- Used in: jK1LxA9kJ_U (#3; register V10-D).

## 6. AI Neural Trend Predictor (identityKa)
- Publication: "AI Neural Trend Predictor [identityKa]" (short title "AI Trend [identityKa]"). No copyright or licence line; the author's name is part of the title and of the dashboard text. Source pasted by the owner from the platform's source view on 2026-12-06 (O-164), not fetched through the connection: script id and version number not known. Access: open. Self-contained (no imports). Comments in the source are partly in Turkish.
- Pine version: 5. Source lines: 104. Stored outside this repository.
- Nothing in the code learns and there is no network: it is a Hull average with an ATR trailing line.
- Inputs (defaults): AI Reaction Speed 14; Volatility Length 14; Noise Filter Multiplier 2.0; three colours; Show AI Dashboard true.
- Logic in words (defaults):
  1. Smoothed price = Hull average of the close over 14 bars.
  2. Shield = 2.0 x ATR over 14 bars.
  3. Trailing line. While the direction is up: line = the larger of the previous line and (smoothed price minus shield), so it only rises; when the close is below the line, the direction turns down and the line jumps to smoothed price plus shield. While down: line = the smaller of the previous line and (smoothed price plus shield); when the close is above the line, the direction turns up and the line jumps to smoothed price minus shield. Start: direction up, line 0.
  4. BUY = the direction is up now and was down on the previous bar; SELL = the mirror. Labels are placed on the line.
  5. Dashboard only (last bar, not part of the signals): "choppy" when the 14-bar ATR is under 0.8 of the 50-bar simple average of the true range; then the suggestion reads "Dangerous", otherwise LONG or SHORT by direction.
- Look-ahead and repainting: no request to another bar size, no negative offset, no pivots. Uses the close of the still-open bar until it closes. Changes after the bar has closed: no.
- Against the video (jK1LxA9kJ_U, its number 4; register V10-C "Hull MA length 14 with 2 ATR shield as trailing line and trend flip"): equal to the published defaults (14, 14, 2.0). The video gives no win-rate figure for it.
- Used in: jK1LxA9kJ_U (#4; register V10-C).

## 7. Machine Learning Neural Network Engine, author not given - NOT FETCHED. Used in: 7BTHM000us4 (rank 3).
## 8. Support and Resistance Logistic Regression, Flux Charts (handle possibly fluxchart) - NOT FETCHED. Used in: 7BTHM000us4 (rank 1).
## 9. Price Action Toolkit, Flux Charts - NOT FETCHED. The notes I searched did not mention it; not verified where it is named.
