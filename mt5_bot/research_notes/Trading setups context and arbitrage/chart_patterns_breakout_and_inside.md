# Classical chart patterns: breakout and inside-pattern trading (research notes)

READING STATUS (important). In this session every allowed host except www.mql5.com failed DNS resolution (nber.org, newyorkfed.org, dspace.mit.edu, arxiv.org, ideas.repec.org, cxoadvisory.com, plus thepatternsite.com, mit.edu, uiowa.edu, substack). No primary academic paper was read in full. Everything about academic papers below comes from WebSearch result summaries (abstract-level or secondary), flagged "search summary". Only the three mql5.com pages (blog 782997, article 5358, article 23825, code 79680) were read in full text. Bulkowski numbers are all secondary (blogs/brokers relaying thepatternsite.com), flagged. The coordinator should allow-list the blocked hosts and re-run if exact LMW/Osler-Chang definitions are needed. Nothing here was run against market data.

## 1. Automatic detection: published algorithms and exact conditions

### Takeaway
Only partial exact rules were obtainable. Lo-Mamaysky-Wang (LMW) is built on kernel-regression extrema and a five-consecutive-extrema template (numeric tolerances not retrieved). The only fully specified, programmable rule sets I could read are from MQL5 pages (swing/ZigZag-based), which are practitioner code, not tested science. Every pivot-based method has an unavoidable confirmation delay equal to the pivot right-hand window.

### Cited Findings
- LMW (2000) smooth prices with nonparametric kernel regression, detect patterns from local extrema, and describe each pattern as a sequence of consecutive local extrema E1..En; a head-and-shoulders needs five consecutive extrema. Ten patterns tested (head-and-shoulders, inverse H&S, double tops/bottoms and others) on US stocks 1962-1996. (search summary of paper, not full text) — [search result on NBER w7613](https://www.nber.org/system/files/working_papers/w7613/w7613.pdf); [CFA Institute digest](https://rpc.cfainstitute.org/-/media/documents/article/cfa-digest/2001/dig-v31-n1-811-pdf.pdf)
- The exact inequality tolerances of LMW Definition 1 were NOT retrievable (snippets were cut off). The search tool itself said so. — same sources
- Fu/Chung/Luk/Ng (2007) compare template-based vs rule-based matching on Perceptually Important Points (PIPs), with Euclidean, perpendicular and vertical distance variants for choosing PIPs; PIPs compress a series to key turning points and work in the time domain so different-length series can be compared. Rule definitions and H&S template not retrievable. (search summary) — [PolyU record](https://research.polyu.edu.hk/en/publications/stock-time-series-pattern-matching-template-based-vs-rule-based-a/)
- Chang/Osler H&S: "objective, computer-implemented algorithm based on criteria in published technical analysis manuals"; exact thresholds not retrieved. (search summary) — [NY Fed SR4 via search](https://www.newyorkfed.org/research/staff_reports/sr4.html)
- MQL5 article 5358 (2018, practitioner): H&S needs six consecutive ZigZag-based extrema (StartTrend, StartCorrection, EndCorrection, Head, StartRShoulder, EndTrend); rejects on ratio tests (correction/trend too small, shoulder asymmetry, etc.); numeric thresholds not given. Neckline through the two troughs; entry = close beyond neckline, then pullback, then close back past neckline within last two bars; stop = pullback extreme + backstep; TP1 = neckline +/- 0.9 x head-to-neckline height; TP2 = 0.9 x neckline-to-trend-start distance; pattern discarded if head exceeded or TP1 reached before entry. — [MQL5 article 5358](https://www.mql5.com/en/articles/5358) (full text)
- MQL5 article 23825 (2026, practitioner) gives a fully numeric H&S rule set (defaults): swings = 3 bars each side, lookback 300 bars, default H4, need at least 5 alternating swings; width <= 120 swing-TF bars; head labeled HH and clears both shoulders by >= 1.0 ATR(14); shoulders differ by <= 2.0 ATR; head-to-neckline height >= 1.0 ATR; neckline = lower of the two troughs (H&S top); breakout = last completed bar closes beyond neckline; lock dropped after 40 chart bars or if right shoulder changes; skip entry if price already re-crossed neckline or is > 0.5 ATR past it; stop = head + 0.5 ATR; target = neckline -/+ pattern height (else 2R). No backtest figures reported. — [MQL5 article 23825](https://www.mql5.com/en/articles/23825) (full text)
- MQL5 code base 79680 (2026, practitioner) classifies channels, wedges, broadening wedges, triangles from last 5-6 zigzag swings: one line through odd swings, one through even swings; line rejected if a whole candle body lies on the wrong side or it cuts through more than one candle in five; line slope judged against a flat band of 20%; converge/diverge/parallel plus slope names the pattern; four nested zigzags (swings kept 55/34/21/13); breakout = a bar CLOSES beyond a line after the last swing (wick alone does not count); target = broken line +/- pattern height (widest distance between lines); failed break = close back past half the pattern height before target; patterns wait as many bars as it took to form (or until lines meet) for a breakout; quality score 0-100 (40% touch closeness, 30% even leg lengths, 30% closes inside lines); no statistics given. — [MQL5 code 79680](https://www.mql5.com/en/code/79680) (full text)
- Delay: in these rule sets a swing with N bars each side is only confirmed N bars after it forms (article 23825 default N=3; blog 782997 uses 5 bars each side). ZigZag-type pivots repaint until confirmed. — [MQL5 article 23825](https://www.mql5.com/en/articles/23825); [MQL5 blog 782997](https://www.mql5.com/en/blogs/post/782997)

### Inferences
- Bar delay for detection = pivot right window (3-5 bars in the sources above) per pivot; a pattern needing 5 pivots is only complete ~N bars after the last pivot, and a breakout entry is later still. For LMW the kernel smoothing is two-sided, so the last extremum can only be confirmed after additional bars (I recall a few-day lag, not verified here).
- The 20% slope band, 1 ATR head height, 2 ATR symmetry etc. are one author's untested parameter choices, not evidence-based thresholds.

### Gaps
- Exact LMW bandwidth (I recall h = 0.3 x cross-validated), 0.75%/1.5% tolerances, 35+3-day window: from memory only, NOT verified this session. Must be checked in the paper.
- No source read for linear-regression channel or ATR/percent zigzag definitions beyond MQL5 pages; no source for minimum/maximum lengths from academic work.

## 2. Evidence on breakouts: Bulkowski, criticisms, academic tests

### Takeaway
Bulkowski's numbers are hand-selected-pattern, stock-only, no-cost, unlimited-horizon statistics with rising failure rates over time; academic tests are mixed (LMW: some informational value, no profit claim; Osler/Chang: H&S profitable in 2 of 6 currencies in a daily 1973-94 sample; Savin et al.: weak). A recent mechanical-scan blog reports no edge. I found no after-cost, out-of-sample, intraday CFD replication.

### Cited Findings
Bulkowski definitions and caveats
- "Average rise" = from breakout price to ultimate high before a 20% decline; "break-even failure" = pattern fails to move at least 5% past the breakout. (secondary) — [search summary relaying Bulkowski](https://www.oreilly.com/library/view/getting-started-in/9781118859209/18_chapter11.html)
- Failure-rate study: ~13,932 patterns 1991-2008; failures (10% threshold) rose from 11% in 1991 to 32% (dip in 2003); 1990s average ~14%, overall ~20%. (secondary) — [Sacred Traders summary](https://sacredtraders.com/do-chart-patterns-still-work-by-thomas-bulkowski/); [Traders.com](http://traders.com/documentation/feedbk_docs/2009/05/Bulkowski.html)
- Volume study: above-average breakout volume roughly triples failures, 5% to 14% at the 10% threshold. (secondary; note: opposite of the usual "volume confirms" claim) — [thepatternsite VolumeStudy via search](https://thepatternsite.com/VolumeStudy.html)
- Survivorship-biased stock samples flatter bullish patterns, and published rates depend on detection rules (third-party remark, secondary). — search summary above
- Critique figure: one site says Bulkowski's 51% target-hit for H&S is over an unlimited horizon on hand-selected patterns, while a mechanical scan with a 20-session clock gets 3%. Single unverified secondary claim. — [onestopprop via search](https://onestopprop.com/head-and-shoulders-pattern/)

Pattern statistics (all secondary relays of Bulkowski, mostly bull-market upward breakouts, daily stock data; vendor/blog sources, treat as claims-of-a-claim)
- H&S top (current page, updated 2020-08-26): break-even failure 19%, average decline 16%, pullback 68%, target met 51%, >2,800 trades. Older edition table: failure 4%, decline 22%, pullback 50%, target 55% (conflict, shows edition drift). — [thepatternsite hst via search](https://thepatternsite.com/hst.html); [InvestorVillage](https://investorvillage.com/smbd.asp?mb=58&mid=17822065&mn=13013&pt=msg)
- H&S bottom: failure 11%, throwback 65%, average rise 45%, target met 71%, 3,197 patterns (one summary). — [search result](https://www.trademomentum.org/blog/head-and-shoulders-pattern)
- Double top: one S&C excerpt says failure rate 65%, dropping to 17% if one waits for a close below the confirmation point (an example of how the "end of pattern" definition changes results). Thin and old. — search summary
- Ascending triangle: upward breakout ~63%, average rise 43%, failure 17%, pullback/return ~64%; conflicting sites claim 73-75% up-breaks. Descending triangle: up-breaks ~53%, failure ~22%. Symmetrical triangle: up-breaks ~60%, break comes ~74% of way to apex, rise 34%, failure 25%, ranked ~36/39. — [EBC](https://www.ebc.com/forex/ascending-triangle-pattern-how-to-trade-successfully); [Admiral](https://admiralmarkets.com/education/articles/general-trading/triangle-chart-patterns); [ChartScout](https://chartscout.io/symmetrical-triangle-pattern-crypto)
- Flags: failure 44%, average rise 9%, target met 46%; pennants: failure 54%, rise 7% / decline 6%, target met 35% (up) / 32% (down); >1,600 pennants; pages dated Aug 2020. Older edition figures (69% rise, 0% failure for high-tight flags) are described as >10 years out of date. — [ChartScout pennant](https://chartscout.io/bull-pennant-pattern-crypto); [TradingView idea](https://www.tradingview.com/chart/BTCUSDT/Ebm8i8Zc-Bull-Pennant-The-Flag-s-Twin-and-Why-the-Difference-Matters/); [ChartScout flag](https://chartscout.io/bull-flag-pattern-crypto)
- Rising wedge: ~60% break DOWN; down-break failure 51%, average decline 9%, ranked last of 36; up-break failure 19%, rise 38%; target met 32% (down). Falling wedge: failure 26% (older cheat sheet: 10%), rise 38% (older 43%), throwback 62%, target met 62%. Minimum duration 3 weeks (shorter = pennant). >1,400 trades, updated 2020-08-27. — [Liberated Stock Trader](https://www.liberatedstocktrader.com/rising-wedge-pattern/); [RoboForex](https://roboforex.com/blog/education/rising-wedge-pattern/); [cheat sheet](https://learn-crypto-trading.github.io/chart-patterns/)
- Rectangles, channels: no usable Bulkowski figures found.

Academic and other tests
- LMW 2000: conditional return distributions differ from unconditional after several patterns; patterns more informative for Nasdaq than NYSE/Amex (one secondary: all 10 significant at 5% for Nasdaq vs 5 of 10 NYSE/AMEX); 1962-1996; authors state findings do not imply profitable trading rules. (abstract/digest level) — [NBER abstract](https://www.nber.org/papers/w7613); [CFA digest](https://rpc.cfainstitute.org/-/media/documents/article/cfa-digest/2001/dig-v31-n1-811-pdf.pdf)
- Chang/Osler (NY Fed SR4, 1995; Economic Journal 1999): H&S rule tested on daily dollar exchange rates, March 1973-June 1994; profits vs 10,000 bootstrapped random-walk series. 1999 abstract: rule profitable but not efficient (simpler rules dominate). Later NY Fed text: profitable for dollar/mark and dollar/yen, not for four other dollar rates. Profit sizes and cost treatment NOT retrieved. A Louvain paper summarises the paper as showing lack of profitability (conflict). — [EconPapers](https://econpapers.repec.org/RePEc:fip:fednsr:4); [IDEAS EJ 1999](https://ideas.repec.org/a/ecj/econjl/v109y1999i458p636-61.html); [NY Fed EPR 2000](https://resources.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf)
- Savin/Weller/Zvingelis (J. Financial Econometrics 2007): LMW-type recognition with modifications; S&P 500 shorting on H&S alone not profitable 1990-1999; weak evidence for Russell 2000; stocks underperform risk-adjusted by annualised 5-7% in the three months after H&S in Russell 2000; abstract says combining with market portfolio raises excess return. (CXO summary/abstract) — [IDEAS](https://ideas.repec.org/a/oup/jfinec/v5yi2p243-265.html); [CXO](https://www.cxoadvisory.com/technical-trading/testing-the-head-and-shoulders-pattern/)
- Tsinaslanidis & Guijarro (Expert Systems 2021): generic DTW-found patterns, 560 NYSE stocks, controlled for data snooping and costs; system dominates index mean-variance; costs reduce profit; 92.5% of experiments profitable when restricted to TA-aligned parameters. Not named classical patterns. (abstract) — [UPV repository](https://riunet.upv.es/handle/10251/185285)
- Leigh/Paz/Purvis bull-flag template (60-day, NYSE Composite, 20-day horizon): beats random selection; later 35-year test reports significant results; Economics Letters 77(1) 2002. Single index, abstract only, costs/OOS unverified; volume variant depended on 1981-1999 bull market. — [UCF record](https://stars.library.ucf.edu/facultybib2000/3311)
- Blog scanner test (secondary, unverified): 45,851 US daily long breakouts 2007-2026, six patterns; ~25% reached target cleanly, ~42% failed outright; best in-sample system dropped to 0.70 in 2021-24 without its five best trades; short breakouts from H&S and triangles paid only in falling markets. — [Phoros substack via search](https://phorosoxbeta.substack.com/p/the-uncomfortable-truth-about-classical)
- MQL5 H&S EA (article 5358, 2018): 10 months only, H&S alone 14 trades PF 2.17; with double top/bottom 128 trades PF 1.94; six-symbol basket without optimisation: EURUSD PF 1.94, EURJPY 1.47, GBPJPY 1.04, EURGBP 0.82, GBPUSD 0.60, USDJPY 0.31; costs not specified; optimised backstep. Tiny sample, in-sample, no costs stated. — [MQL5 5358](https://www.mql5.com/en/articles/5358)
- Osler 2000 (published support/resistance levels, one-minute FX quotes): levels predicted intraday trend interruptions better than 10,000 random level sets, varying by currency and firm, lasting at least five business days; later linked to stop-loss/take-profit order clustering (Osler 2003). Relevant to boundary touches. (abstract) — [NY Fed EPR](https://resources.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf); [IDEAS JF 2003](https://ideas.repec.org/a/bla/jfinan/v58y2003i5p1791-1819.html)

### Inferences
- Failure rising from ~11% to ~32% (1991-2008) plus 2020 pages showing much higher failure for flags/pennants suggests historic edge decayed; the "0% failure" high-tight-flag figures are stale.
- "Pattern end" definition drives results (double top 65% vs 17% failure depending on confirmation), so any mechanical rule must fix breakout definition before measuring.

### Gaps
- Zapranis/Tsinaslanidis book results, Wang & Chan flag study, Chang & Osler profit magnitudes, Zhu et al., forex/futures intraday pattern studies, any after-cost CFD result: not found.
- Bulkowski rectangle/channel/double-bottom stats, and decade-by-decade figures per pattern: not retrieved.

## 3. Trading inside channels, ranges and wedges (pivot to pivot)

### Takeaway
The only quantified evidence found says boundary touches hold barely more often than random lines, and touch count does not help. No published test of buying the lower/selling the upper boundary of a detected channel/wedge/regression channel was found.

### Cited Findings
- MQL5 blog (Dec 2026): 8 markets/timeframes (EURUSD M15/H1/D1, GBPUSD M15, Gold H1, US30 H4, USDJPY D1, BTCUSD M30; last 5,000 bars each). Zones from confirmed swings (5 bars each side, last 500 bars, >= 2 swing points, merged within 0.5 ATR). "Held" = price moves 1 ATR away before 1 ATR through. Zones held 58.9% of 18,232 touches vs random twin lines (shifted 3 ATR) 57.9% of 8,635; z = 1.5, below threshold; correlated touches make it weaker; variations in parameters kept difference within ~1 point. Per market, EURUSD D1 and GBPUSD M15 random lines did better than zones. Candle patterns (engulfing, pin bar, stars, three-in-row, inside-bar break) with 1R/2R targets and spread did not beat same-trade controls (z between -1.2 and +0.8; most average R negative due to spread). Author sells indicators (commercial interest). — [MQL5 blog 782997](https://www.mql5.com/en/blogs/post/782997) (full text)
- formiq 5,184-backtest study (search summary only): 15-minute long side bounce ~50% at 3 touches, 49% at 4, 50% at 5+; touch count did not matter. — [formiq](https://formiq.jp/blog/support-resistance-settings)
- Claim without data: a 4th retest holds only ~25% (Studocu note) and "touches 3-5 are good working levels" (TradingView indicator text): no method or data, do not use. — search summary
- Osler (2000) supports a modest effect of published levels on intraday FX (see section 2). Hold-rate in the MQL5 blog (about 58% of 1-ATR-before-1-ATR events) is a symmetric test: a 1:1 ATR hold rate of ~58% with spreads gave negative-R results in the candle controls, so nothing there shows net profit.

### Inferences
- A 1 ATR-in / 1 ATR-out hold rate near 58% is only modest, and since random lines gave 57.9% the structure of a "boundary" adds ~1 point, which does not survive spread plus stop placement.
- Mean reversion inside the pattern vs breakout is untested in what I found; the data say the base rate for any level is ~58% hold at that reward/risk geometry, which breakout vs reversion rules must beat after costs.

### Gaps
- Frequencies of 3rd/4th/5th touch holding in channels/triangles/wedges specifically, regression-channel reversion tests, range vs breakout comparison: none found.

## 4. Breakout quality (real vs false)

### Takeaway
Evidence is thin and partly contradictory; the only quantified items are Bulkowski's volume result (high volume = more failures), the confirmation-close effect on double tops, and rule choices in MQL5 code. All other quality claims are untested opinion.

### Cited Findings
- Close beyond vs wick: MQL5 code 79680 requires a close beyond the line, a wick alone does not count; "failed break" = close back past half the pattern height. No effectiveness statistics. — [MQL5 79680](https://www.mql5.com/en/code/79680)
- Double top failure 65% vs 17% when waiting for a close below the confirmation point (S&C excerpt, secondary). — search summary above
- Throwback/pullback rates (Bulkowski via secondary): H&S top pullback 68%, H&S bottom throwback 65%, ascending triangle ~64% return, falling wedge 62%; rising-wedge down-breaks pullback 72%. These say a retest entry is available most of the time, but the cost of waiting (missing the non-retesting moves) is not measured in any source I found. — [EBC](https://www.ebc.com/forex/ascending-triangle-pattern-how-to-trade-successfully); [search summary](https://thepatternsite.com/frequency.html)
- Volume: Bulkowski study says above-average breakout volume ~triples failures (5% to 14%, 10% threshold). LMW volume results not retrieved. Tick volume on CFDs is not real volume. — [VolumeStudy via search](https://thepatternsite.com/VolumeStudy.html)
- Education-site claims that symmetrical triangles are most prone to false breaks are unquantified opinion. — [search summary](https://admiralmarkets.com/education/articles/general-trading/triangle-chart-patterns)
- Blog scan: shorts paid only in falling markets (trend/regime dependence), unverified. — Phoros substack via search

### Inferences
- Rules about time of day, breakout bar size, trend alignment and volatility contraction have no tested figures in this material; they would have to be derived from the user's own data.

### Gaps
- Fakeout frequencies by close-vs-intrabar, bar size, time of day: not found.

## 5. Flags and pullback continuation

### Takeaway
Bulkowski's current stats give flags a 44% break-even failure and 9% average rise (pennants worse); academic flag tests (Leigh et al.) use a template on one index with abstract-level results only.

### Cited Findings
- Flag: failure 44%, rise 9%, target met 46%; pennant: failure 54%, rise 7%, target met 35% (up). Adjusted target = pole height x 35% (up) / 32% (down) for pennants, measured from the pennant low/high. (secondary) — [ChartScout](https://chartscout.io/bull-pennant-pattern-crypto)
- Pole/flag proportions with numbers (pole length, flag retracement limits): none retrieved from any source.
- Leigh et al. bull-flag template detection (60-day window, NYSE Composite, 20-day horizon) beat random picks; abstract-level. — [UCF](https://stars.library.ucf.edu/facultybib2000/3311)
- Results by trend strength: only the blog remark that H&S/triangle shorts paid in falling markets (unverified).

### Gaps
- Pole-to-flag ratios, trend-strength splits, intraday flag tests, costs: not found.

## 6. Wedges and three-push patterns

### Takeaway
Bulkowski-relayed data: rising wedges break down ~60% but down-breaks are among the worst performers (51% failure, 9% decline); falling wedges better (26% failure, 38% rise). "Three-push" has no source found.

### Cited Findings
- See section 2 for numbers. The popular "81% success" for rising wedge is 100 minus the 19% failure of UP-breaks, not the down-break reversal many traders assume. — [Liberated Stock Trader](https://www.liberatedstocktrader.com/rising-wedge-pattern/)
- MQL5 code 79680 names rising/falling wedge, broadening wedge by convergence and slope; no stats. — [MQL5 79680](https://www.mql5.com/en/code/79680)

### Gaps
- Three-push/exhaustion rules and statistics: none found. Wedge reversal vs continuation by prior trend: none found.

## 7. No-evidence / noise verdicts

### Takeaway
No pattern has a verified, cost-adjusted, out-of-sample result on MT5-type instruments in my material. The most credible negative tests are the MQL5 8-market test (levels and candle patterns not better than chance) and the blog scan (no standalone edge); the most credible weakly positive items are LMW (information, not profit), Osler/Chang H&S in two currencies (daily, 1973-94), and Osler's order-clustering effect.

### Cited Findings
- No evidence found in any source for: rectangles/ranges as tradable, channels (incl. regression channels), symmetrical triangles (ranked ~36 of 39 by Bulkowski), pennants (54% failure), rising-wedge down-breaks (ranked last), double/triple tops-bottoms beyond the thin S&C excerpt. (absence of retrieved evidence, not proof of absence)
- Savin et al. found no profitable S&P 500 H&S shorting in 1990-1999. — [IDEAS](https://ideas.repec.org/a/oup/jfinec/v5yi2p243-265.html)
- Chang/Osler H&S not profitable in four of six currencies. — [NY Fed EPR 2000](https://resources.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf)

### Gaps
- Hindsight-free vs hindsight comparisons per pattern: only the mechanical-vs-hand-selected claim (51% vs 3%, unverified) was found.
- Sources to retry once hosts are allowed: NBER w7613 PDF, NY Fed sr4/sr125/EPR 2000, Savin et al. PDF, thepatternsite.com pages, arXiv pattern-recognition papers.
