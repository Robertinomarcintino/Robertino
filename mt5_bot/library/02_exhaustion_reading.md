# Exhaustion and return to the mean: reading note (owner instruction O-023)

**Status: web reading of 2026-12-03. Search-result summaries and abstracts only; no full paper
was opened and no figure below was checked against a source text. Nothing here is a result of
this project. It is used only to decide what to test (programme §3p).**

## The idea as traders describe it
1. Price runs far from its mean (a moving average, VWAP, a band) in a fast move.
2. An exhaustion (climax) candle prints: much wider than normal, often on very heavy volume,
   at a new extreme, closing back off the extreme.
3. The candle alone is not a signal. Sources ask for a confirmation: a following bar that
   closes beyond the candle's midpoint or opposite end, or a break of the candle's high (for a
   long), or a later low-volume retest of the extreme that holds (Wyckoff: selling climax,
   automatic rally, secondary test).
4. The stop goes beyond the exhaustion extreme; the target is the mean.

## What the sources say, by kind
| Kind | Source | What it says | Tested figures given? |
|---|---|---|---|
| Journal paper | Grant, Wolf, Yu (2005), J. Banking & Finance 29(5): US stock index futures, Nov 1987 to Sep 2002 | Significant intraday reversals after large moves at the open, stronger after large up moves; significance "sharply reduced" after a bid-ask cost proxy | Abstract only |
| Journal paper | J. Futures Markets 26(11), 2006: seven CME currency futures, 1988 to 2003 | Significant intraday reversal patterns after large price changes in five of seven contracts | Abstract only |
| Working paper | City St George's (Bayes) WP-EMG-01-2021, FX spot volume | Reversal in currencies is stronger after abnormally *low* volume, the opposite of "high volume means reversal" | Abstract only |
| Practitioner | CMT Association, "Buying and Selling Climaxes" | Climax = extremely heavy volume, much wider spreads, usually a reversal bar; "without the completed test, a trend reversal is only conjecture" | No |
| Vendor documentation | LuxAlgo "Exhaustion Bar" | Enter at the close of the exhaustion bar or on the next bar's confirmation; stop beyond the extreme; waiting for a bar that closes beyond the midpoint or opposite end "cleans up the signal" | No |
| Community scripts | TradingView reversal scripts | Trigger at the reversal candle's own high/low (earlier) or the previous candle's (later, more confirmation) | No |
| Practitioner tests | Connors RSI(2) family on US index funds, daily bars | Buying short-term weakness in an up-trending index won often with small gains; a recent vendor test shows a small return against holding the index | Vendor pages, unverified |

## What this means for the test
- The published evidence is about reversal after large moves in general, and it says costs eat
  most of it. Nobody found here publishes a tested result for the full sequence stretch →
  candle → confirmation → break → mean.
- One paper points the other way on volume. So volume is tested as a variant, not assumed.
- Confirmation costs distance: the entry is further from the extreme, the stop is wider and the
  mean is nearer. Whether what it saves in false signals is worth more than that is the
  question the test answers, by running the same candle with no confirmation, with a break,
  with a confirmed close, and with a retest.

## Sources (as found by search; not opened in full)
- https://econpapers.repec.org/RePEc:eee:jbfina:v:29:y:2005:i:5:p:1311-1327
- https://researchwith.montclair.edu/en/publications/intraday-price-reversals-in-the-us-stock-index-futures-market-a-1/
- https://ideas.repec.org/a/wly/jfutmk/v26y2006i11p1089-1130.html
- https://www.bayes.citystgeorges.ac.uk/__data/assets/pdf_file/0006/660435/WP-EMG-01-2021.pdf
- https://ibkrcampus.com/?p=193900
- https://www.luxalgo.com/library/concept/exhaustion-bar/
- https://br.tradingview.com/script/gOyEl26p-Reversal-Hammer-Star-Breakout-v1/
- https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2
- https://backtrex.com/en/backtests/connors-rsi-2-nasdaq-100
