Written 2026-12-06 by the Market analysis module from the publications' open source through the owner's TradingView connection; logic paraphrased, code not copied; nothing tested.
Third-party source is kept outside this repository. STATUS: the TradingView daily quota was exhausted before any of these was looked up. Every entry is NOT FETCHED (no search made). Authors are as given in the video notes.

Update 2026-12-06 (O-160): entry 4 (AI Trend Detector) has since been read from the source the owner pasted; it needs two libraries that are not held (I-048). The other entries are still NOT FETCHED.

# C. AI / machine-learning set

## 1. SuperTrend AI (Clustering), LuxAlgo - NOT FETCHED. Used in: jK1LxA9kJ_U (#2).
## 2. AI SuperTrend (KNN Machine Learning), author not given in the video words - NOT FETCHED. Used in: 7BTHM000us4 (rank 2).
## 3. Pro Scalper AI, BullByte - NOT FETCHED. Used in: jK1LxA9kJ_U (#5).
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

## 5. Pattern Scanner AI, AlgoCode - NOT FETCHED. Used in: jK1LxA9kJ_U (#3).
## 6. AI Neural Trend Predictor, identityKa (per the video info; the lead's list had no author) - NOT FETCHED. Used in: jK1LxA9kJ_U (#4).
## 7. Machine Learning Neural Network Engine, author not given - NOT FETCHED. Used in: 7BTHM000us4 (rank 3).
## 8. Support and Resistance Logistic Regression, Flux Charts (handle possibly fluxchart) - NOT FETCHED. Used in: 7BTHM000us4 (rank 1).
## 9. Price Action Toolkit, Flux Charts - NOT FETCHED. The notes I searched did not mention it; not verified where it is named.
