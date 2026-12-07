# Platform candles against the project's own candles: EURUSD daily, discovery period

Lead, 2026-12-07. Data comparison only: no strategy quantity, no run ID, N unchanged.

- Platform: Pepperstone EURUSD daily from the chart platform (owner's connection), file hash `a15d8287b997662ef30fe2881474249e8e153fe7282fc85f16a238eef0ebf6f4`, 6,715 bars 1999-01-03 to 2025-11-27 (cut before the sealed period).
- Own: the project's EURUSD D1 discovery bars as the checked loader returns them, 8418 bars 1989-01-03 to 2018-12-31, SHA-256 of the loaded arrays (t, o, h, l, c, v as float64) `edb85abe2646ee482d20fcd7540198dfd6de6400e38bff6315ea9fcaec21f818`.
- Days matched by trading day (platform bar opening time + 3 h, own bar date as stamped): 4902 common days, 1999 to 2018. Only days up to 2018-12-31 are compared (own side: discovery period only).

One point = 0.00001. "Same" = equal to the point.

| Year | Days | Close same | High same | Low same | Open same | Median close diff (points) | Median high diff | Median low diff | Volume platform / own (median) | Volume equal |
|---|---|---|---|---|---|---|---|---|---|---|
| 1999 | 209 | 1.9% | 1.0% | 0.5% | 0.5% | 390.0 | 310.0 | 290.0 | 0.66 | 0.0% |
| 2000 | 209 | 0.5% | 0.5% | 0.5% | 1.0% | 490.0 | 410.0 | 360.0 | 0.01 | 0.0% |
| 2001 | 210 | 1.4% | 1.0% | 2.4% | 1.0% | 415.0 | 335.0 | 310.0 | 0.36 | 0.0% |
| 2002 | 210 | 0.5% | 2.4% | 2.4% | 2.4% | 365.0 | 285.0 | 215.0 | 0.52 | 0.0% |
| 2003 | 210 | 1.4% | 1.0% | 1.9% | 1.4% | 475.0 | 360.0 | 335.0 | 0.20 | 0.0% |
| 2004 | 224 | 3.1% | 7.6% | 6.2% | 2.7% | 280.0 | 180.0 | 205.0 | 0.24 | 0.0% |
| 2005 | 260 | 5.4% | 11.2% | 23.5% | 2.3% | 90.0 | 30.0 | 10.0 | 0.14 | 0.0% |
| 2006 | 259 | 3.1% | 11.2% | 32.8% | 4.2% | 70.0 | 30.0 | 10.0 | 0.15 | 0.0% |
| 2007 | 259 | 10.0% | 34.4% | 31.3% | 5.0% | 50.0 | 10.0 | 10.0 | 0.19 | 0.0% |
| 2008 | 260 | 0.8% | 0.8% | 5.8% | 0.0% | 114.0 | 9.0 | 9.0 | 0.71 | 0.0% |
| 2009 | 259 | 0.8% | 4.6% | 8.1% | 1.5% | 66.0 | 6.0 | 5.0 | 0.17 | 0.0% |
| 2010 | 260 | 0.8% | 8.1% | 8.5% | 1.2% | 34.0 | 3.0 | 3.0 | 0.26 | 0.0% |
| 2011 | 260 | 1.5% | 4.6% | 6.2% | 1.2% | 28.0 | 5.0 | 6.0 | 0.24 | 0.0% |
| 2012 | 260 | 1.2% | 1.5% | 8.1% | 1.2% | 17.0 | 6.0 | 4.0 | 1.67 | 0.0% |
| 2013 | 259 | 1.9% | 11.2% | 15.4% | 2.3% | 25.0 | 2.0 | 2.0 | 1.81 | 0.0% |
| 2014 | 259 | 2.7% | 11.6% | 11.2% | 2.7% | 9.0 | 2.0 | 2.0 | 1.08 | 0.0% |
| 2015 | 259 | 0.8% | 3.5% | 0.8% | 0.8% | 21.0 | 4.0 | 5.0 | 0.72 | 0.0% |
| 2016 | 259 | 1.9% | 3.9% | 1.2% | 1.2% | 20.0 | 3.0 | 4.0 | 0.88 | 0.0% |
| 2017 | 258 | 27.9% | 33.3% | 34.1% | 8.5% | 2.0 | 1.5 | 2.0 | 0.64 | 0.0% |
| 2018 | 259 | 61.8% | 50.2% | 53.3% | 11.6% | 0.0 | 0.0 | 0.0 | 0.63 | 0.0% |

## What it shows

- The platform's history under the name Pepperstone and the project's own history are NOT the same candles. Until 2004 they differ by hundreds of points; 2005 to 2016 highs and lows are within a few points but open and close differ (a different daily cut-off time or source); from 2017 most prices are within a few points; the volume is never the same number.
- Until 2003 the platform has about 210 daily bars a year (one weekday missing), the own data about 260.
- Consequence for step 2: the proof of an indicator copy is made on the platform's candles (same candles in, same values out). It says nothing about the two histories being equal, and it does not need them to be.
- Consequence for later steps: tests run on the project's own candles (the broker's, the ones a robot would trade on). On old dates a signal there need not be on the same day as on the platform's chart.
- Not measured here: 2019 and later (own side locked), other symbols, other bar sizes.
