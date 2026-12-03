# Classical chart patterns: breakout and inside-pattern trading (research notes)

SOURCE READING STATUS (per source; "full text" = I read the document itself in this session; "abstract" = abstract/landing page; "search summary" = only a WebSearch result summary, treat as unverified).
- Lo, Mamaysky, Wang (NBER w7613 PDF): FULL TEXT (text layer, parts OCR-garbled).
- Chang & Osler, "Head and Shoulders: Not Just a Flaky Pattern" (NY Fed SR4, 1995): FULL TEXT read as page images, pages 1-3, 7-34 (results tables and appendices not read).
- Osler, "Support for Resistance" (NY Fed Economic Policy Review, July 2000): FULL TEXT (pdftotext; tables 8-9 read).
- Osler, "Currency Orders and Exchange-Rate Dynamics" (SR125): downloaded, only grep-checked for the Chang-Osler citation.
- Savin/Weller/Zvingelis 2007: ABSTRACT only (IDEAS). Chang/Osler 1999 Economic Journal: abstract via search summary. Tsinaslanidis/Guijarro 2021: abstract via search summary. Leigh et al. bull flag: search summary of abstracts.
- Bulkowski (thepatternsite.com, Encyclopedia): NOT readable (host does not resolve here). Every Bulkowski number below is a SEARCH SUMMARY relaying broker/blog pages that cite him. Treat as claims, not verified.
- MQL5 pages (blog 782997, blog 776235, articles 5358, 23825, 22503, 20347, code 79680): FULL TEXT.
- False-breakout statistics (section 4) and regression-channel items: SEARCH SUMMARY only (vendor/blog pages).
- Blocked/unreadable in this session: thepatternsite.com, orbsetups.com, c.mql5.com, mpra.ub.uni-muenchen.de, uiowa.edu, cxoadvisory.com content (earlier). SSRN not tried. No code was run, no market data touched.

## 1. Automatic detection: published algorithms and exact conditions

### Takeaway
Two academic algorithms are now fully specified: Lo-Mamaysky-Wang (LMW) kernel-regression extrema with fixed tolerances, and Chang-Osler zigzag-percent H&S with explicit geometry and entry/exit rules. Both are hindsight-free only after a confirmation delay. Other rule sets (swing/ATR) come from MQL5 practitioner code with untested parameters.

### Cited Findings
LMW (full text)
- Smoothing: Nadaraya-Watson kernel regression with bandwidth 0.3 x h*, where h* minimises leave-one-out cross-validation; the 0.3 factor was set "by trial and error and polling professional technical analysts" because h* was judged too smooth; authors call it ad hoc. — [NBER w7613](https://www.nber.org/system/files/working_papers/w7613/w7613.pdf)
- Extrema: local max/min of the fitted curve where the sign of its derivative flips between r and r+1; then the matching max/min is located in the raw price series in the range [r-1, r+1]; extrema alternate max/min. — same
- Window: rolling window of l + d = 35 + 3 = 38 trading days; a pattern must complete on day t+l-1 (the last extremum), and it is treated as detected only d = 3 days later; post-pattern return is measured from the close of day t+l+d. So detection delay = 3 bars after the final extremum, plus the kernel smoothing's two-sided nature (the fit uses data through t+l+d-1). — same
- Definitions (extrema E1..E5, tops/bottoms; tolerances relative to their average):
  - H&S: E1 a maximum; E3 > E1, E5 (highest); E1 and E5 within 1.5% of their average; E2 and E4 within 1.5% of their average. Inverse H&S mirrors with E1 a minimum. (The "E3 above shoulders" inequality is implied by "three peaks, middle highest"; the PDF text layer garbled the explicit inequality line.)
  - Rectangle top/bottom: five extrema; tops within 0.75% of their average; bottoms within 0.75% of their average; lowest top > highest bottom.
  - Double top/bottom: starting at a local max E1, take the highest local max Ea after E1 among all extrema in the sample; E1 and Ea within 1.5% of their average; at least 22 trading days between them. Bottom mirrors.
  - Triangle top (TTOP): E1 a max with E2 < E4 legible in the PDF text (converging: falling highs, rising lows); triangle bottom (TBOT): E1 a min with E2 > E4. The E1/E3/E5 inequality was garbled by OCR. Broadening top (BTOP): E1 a max with rising highs (E1<E3<E5) and falling lows; BBOT mirrors (details garbled by OCR; verify). Triangles and broadening patterns carry NO percentage tolerance, only inequalities, so they are very loose.
  — same
- Frequencies (NYSE/AMEX, 1962-96, 50 random stocks x 7 five-year periods): H&S 1,611, inverse H&S 1,654, double tops/bottoms >2,000 each; simulated GBM gave only 577 and 578 H&S, but MORE broadening patterns (1,227 and 1,028 vs 725 and 748 real). So real data contain far more H&S/rectangles/doubles than a random walk. — same
- Chang/Osler H&S algorithm (full text): build a zigzag where a peak is a local max at least chi% above the preceding trough (and vice versa); scan ten times with chi = 1.25, 1.50, 1.75, 2.00, 2.50, 3.00, 3.50, 4.00, 4.50 x (one standard deviation of daily changes) plus the 1.0 x lower bound; duplicates within two days removed; results in about 1-2 positions per year per currency. A top needs four consecutive peaks (the last three = left shoulder, head, right shoulder) with: (1) head higher than both shoulders; (2) preceded by an uptrend: left shoulder above previous peak P and first trough TL above previous trough TLL; (3) vertical symmetry: right shoulder above, and right trough not above, the midpoint of left shoulder and left trough, and symmetrically for the left side; (4) horizontal symmetry: time left-shoulder-to-head and head-to-right-shoulder each at most 2.5x the other; (5) neckline break must occur within a time no longer than the interval between the shoulders. — [NY Fed SR4](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr4.pdf)
- Chang/Osler entry/exit: enter at the CLOSE of the day the neckline is crossed, and only once the zigzag cutoff has been reached after the right shoulder (so no future information; pivot confirmation delay = the retrace of chi%). Only 25-40% of identified patterns are ever confirmed by a neckline break. Endogenous exit: close the short when a new trough is confirmed (price rises chi% off the local minimum); stop at 1% adverse from entry (checked at the close); "bounce" rule: if the post-break fall turns up before reaching 25% of the head-to-neckline height, hold until price crosses the neckline by 1% or a new trough forms (invoked about 15% of the time). Exogenous exits after 1, 3, 5, 10, 20, 30, 60 days also tested. — same
- MQL5 article 5358 (2018): H&S needs six consecutive ZigZag extrema; rejection tests on ratios (threshold values not given); neckline through the two troughs; entry = close beyond neckline, wait for pullback, then close back beyond neckline within 2 bars; stop = pullback extreme + backstep; TP1 = neckline +/- 0.9 x head-to-neckline height; TP2 = 0.9 x neckline-to-trend-start. — [MQL5 5358](https://www.mql5.com/en/articles/5358)
- MQL5 article 23825: swings = 3 bars each side, 300-bar lookback, default H4; width <= 120 swing-TF bars; head labeled HH and exceeding both shoulders by >= 1.0 ATR(14); shoulders within 2.0 ATR; head-to-neckline >= 1.0 ATR; breakout = last completed bar closes beyond neckline; lock expires after 40 chart bars; skip if price > 0.5 ATR past the neckline; stop = head + 0.5 ATR; target = pattern height. No results given. — [MQL5 23825](https://www.mql5.com/en/articles/23825)
- MQL5 code 79680: channels, wedges, broadening wedges, triangles from the last 5-6 zigzag swings: line through odd swings, line through even swings; a line is rejected if a whole candle body lies on the wrong side or it cuts through more than one candle in five; slope judged against a flat band of 20%; breakout = a bar closes beyond a line; target = broken line +/- pattern height; failed = close back past half the pattern height; quality Q = 40% touch closeness + 30% even leg lengths + 30% closes inside lines. No statistics. — [MQL5 code 79680](https://www.mql5.com/en/code/79680)
- MQL5 article 22503 (flags): pole = cumulative move over three bars >= 1.0 x ATR(20) (scanned only in last 5 bars); flag retracement <= 61.8% of pole; flag length >= 4 bars (no max); flag channel from highest highs/lowest lows; breakout condition and SL/TP not specified; only qualitative EURUSD M5 and Step Index tests. — [MQL5 22503](https://www.mql5.com/en/articles/22503)
- MQL5 article 20347 (regression channel): 100-bar least-squares fit on closes, +/-2.0 standard deviations of residuals; channel only if |slope| >= 0.00001; recalculated if the close deviates beyond 30% of channel width; buy when the close crosses back up through the lower band (close two bars back at or above, previous close below, as written), exit when the close passes the middle line; fixed 100 SL/TP in points; no results stated. — [MQL5 20347](https://www.mql5.com/en/articles/20347)
- PIPs (Fu, Chung, Luk, Ng 2007): template vs rule-based matching on Perceptually Important Points with Euclidean/perpendicular/vertical distance; rule definitions not retrieved. (search summary) — [PolyU](https://research.polyu.edu.hk/en/publications/stock-time-series-pattern-matching-template-based-vs-rule-based-a/)
- Pivot confirmation delay in the MQL5 rule sets: swing with N bars each side is confirmed N bars late (N = 3 in article 23825, N = 5 in blog 782997). — [MQL5 blog 782997](https://www.mql5.com/en/blogs/post/782997)

### Inferences
- Detection lag per pattern = pivot-confirmation lag of the LAST pivot (LMW: 3 bars after the final extremum at daily bars; Chang-Osler: until price retraces chi% = 1.25 to 4.5 daily sigma; MQL5: 3-5 bars) plus the wait for the breakout close. For H&S the Chang-Osler rule is the cleanest hindsight-free recipe.
- LMW triangle/broadening definitions have no tolerance, so they will fire on almost any noise; the H&S/double-top/rectangle ones are tolerance-based.
- All ATR multiples and the 20% slope band in the MQL5 code are one author's untested choices.

### Gaps
- LMW triangle/broadening inequalities exactly (text layer garbled). No source retrieved for ATR/percent-zigzag defaults tested for statistical value, minimum/maximum length for flags/wedges/channels beyond the MQL5 settings, or PIP template rules.

## 2. Evidence on breakouts: Bulkowski, criticisms, academic tests

### Takeaway
Academic evidence is mixed and old, mostly daily data: LMW show returns after several patterns differ from unconditional (strongest on Nasdaq), but they test one-day returns, not trading rules, and say it does not imply profit. Chang-Osler find H&S profitable in 2 of 6 currencies (1973-94) with no support for the price objective. Savin et al. find the stand-alone strategy unprofitable. Bulkowski's numbers are unverified here and have known selection and definition problems.

### Cited Findings
LMW (full text) — [NBER w7613](https://www.nber.org/system/files/working_papers/w7613/w7613.pdf)
- Data: CRSP daily, 1962-1996, 50 randomly drawn stocks per five-year subperiod (10 per market-cap quintile), NYSE/AMEX and Nasdaq separately; a second random sample gave qualitatively similar results (not shown).
- Test: standardised one-day return starting after the 3-day detection lag, conditional on the pattern, vs unconditional (chi-square goodness-of-fit and Kolmogorov-Smirnov). NYSE/AMEX: goodness-of-fit significant for 7 of 10 patterns (not for BBOT p=5.1%, TTOP p=21.2%, DBOT p=16.6%); K-S significant for 5 of 10 (H&S, BBOT, RTOP, RBOT, DTOP; p from 0.000 for RBOT to 0.021 for DTOP; the others p=0.104 inverse H&S to 0.393 DBOT). Nasdaq: all 10 significant (Q from 34.12 to 92.09, p ~ 0; K-S all significant at 5%) despite fewer patterns.
- Volume (turnover trend over the subperiod halves, 1.2x threshold): little incremental information, except increasing volume with broadening tops and (decreasing volume) with triangle bottoms.
- Authors: results do not necessarily imply excess trading profits; no costs were considered; effect measured on one-day returns.
- Caveat: note kurtosis/skewness in conditional returns changes (e.g. post-BTOP returns kurtosis 16.7 vs 8.1) so some "significance" can arise from the distribution shape, not the mean.

Chang & Osler SR4 (full text, results narrative pages) — [NY Fed SR4](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr4.pdf)
- Data: daily closes (BIS) for yen, mark, Canadian dollar (from 1976), Swiss franc, French franc, pound vs USD, 19 Mar 1973 - 13 Jun 1994 (>5,500 observations). Null = 10,000 bootstrap series (random-walk resampling of actual daily changes); also GARCH(1,1) null: same conclusions.
- Result: significant profits for mark and yen, not for CAD, CHF, FRF, GBP. Mark: 32 positions, average 17 business days, average profit 0.78% per position, max 9%. Yen: 20 positions, average 22 days, average 1.52% per position, max 12.8%. French franc average >0.5% but insignificant; the other three average negative. All six traded together: 69.9% total profit (p = 0.0155); 74.5% over 1976-94 with five currencies of identical coverage (p = 0.0117). Positions open about 10% of the time.
- Quality: Sharpe ratios 1.47 (yen), 1.00 (mark) vs 0.32 for the S&P 500 (March 1973-March 1994); but Sweeney-style risk-adjusted excess-return t-statistics were only 1.357 (mark) and 1.762 (yen), not significant. Interest-rate adjustment raised mark profit from 0.78% to 0.85%. Abstract says mark/yen profits remain "substantial" after transaction costs, interest differentials and risk (cost figure not read).
- Negative findings: the head-to-neckline "price objective" fails: 73% of measured "mirror" ratios were below the claimed minimum of 1; for all six currencies a speculator would earn zero or negative profits more than 40% of the time (the manuals' "reliability" claim). Exogenous-exit profits for the mark/yen were mostly insignificant (exceptions: yen within 3 days; mark between 20 and 30 days). 25-40% of patterns reach confirmation.
- Robustness: relaxing symmetry ratios (2.0/3.0), stop-loss halved, bounce 0.25 to 0.5: no noticeable change; first-half (1973-83) vs second-half (1984-94) did not show consistent decay; no systematic correlation between profit and cutoff size.
- Chang/Osler 1999 (Economic Journal): abstract says the H&S rule is profitable but not efficient because simpler rules dominate; the published version should be checked. (search summary) — [IDEAS EJ 1999](https://ideas.repec.org/a/ecj/econjl/v109y1999i458p636-61.html)
- Levy (1971) cited inside SR4: 32 five-point patterns incl. four H&S variants on stocks, none profitable after costs, but with no neckline confirmation or symmetry rules. — SR4 page 22

Savin, Weller, Zvingelis 2007 (abstract) — [IDEAS](https://ideas.repec.org/a/oup/jfinec/v5yi2p243-265.html)
- LMW algorithm plus extra filters from a technical analyst; S&P 500 and Russell 2000, 1990-1999; little or no evidence that a stand-alone H&S trading strategy is profitable; evidence that patterns predict excess returns, with risk-adjusted excess return 5-7% per year; combining the strategy with the market portfolio significantly raises excess return at fixed risk. Sample sizes, costs not available (paywall).

Other tests
- Tsinaslanidis & Guijarro (2021): generic DTW-found patterns (not named classical patterns), 560 NYSE stocks, data-snooping and cost controls; outperforms index mean-variance; costs reduce profit; 92.5% of experiments profitable when parameters restricted to TA-aligned values. (abstract via search summary) — [UPV](https://riunet.upv.es/handle/10251/185285)
- Leigh/Paz/Purvis bull-flag template (60 days, NYSE Composite, 20-day horizon): beats random selection; later 35-year test reports significance; volume variant tied to 1981-99 bull market. Abstract-level; costs and out-of-sample unverified. (search summary) — [UCF](https://stars.library.ucf.edu/facultybib2000/3311)
- Opening-range breakout replication (not a chart pattern but a breakout test with CFD costs): five index CFDs, Jan 2015-Jun 2026, ~2,900 sessions each; paper rule gross +0.04 to +0.147 R, net of spread/slippage net R of +0.002 (NQ) and -0.038 to -0.081 (others), none significant; rule beat random direction by +0.02 to +0.13 R net, about the size of the cost; negative in every market 2015-2017. — [MQL5 blog 776235](https://www.mql5.com/en/blogs/post/776235)
- MQL5 H&S EA (2018): 10 months, H&S alone 14 trades PF 2.17; with double top/bottom 128 trades PF 1.94; per-symbol PFs EURUSD 1.94, EURJPY 1.47, GBPJPY 1.04, EURGBP 0.82, GBPUSD 0.60, USDJPY 0.31 (unoptimised); costs unspecified; 3 of 6 symbols PF <= 1.04. — [MQL5 5358](https://www.mql5.com/en/articles/5358)
- Mechanical blog scan (search summary, unverified): 45,851 US daily long breakouts 2007-2026, six patterns; ~25% reached target cleanly, ~42% failed outright; in-sample best system 2.25 fell to 0.70 in 2021-24 without five best trades. — [Substack via search](https://phorosoxbeta.substack.com/p/the-uncomfortable-truth-about-classical)

Bulkowski (ALL secondary, search summaries; verify on thepatternsite.com)
- Definitions: "average rise" = breakout to ultimate high before a 20% decline; "break-even failure" = no 5% move past breakout; samples are hand-picked daily US stock patterns; pages updated Aug 2020. — [O'Reilly excerpt](https://www.oreilly.com/library/view/getting-started-in/9781118859209/18_chapter11.html)
- Failure-rate study ~13,932 patterns 1991-2008: failures (10% threshold) rose from 11% (1991) to 32%; 1990s average ~14%; overall ~20%. — [Sacred Traders](https://sacredtraders.com/do-chart-patterns-still-work-by-thomas-bulkowski/); [Traders.com](http://traders.com/documentation/feedbk_docs/2009/05/Bulkowski.html)
- Volume: above-average breakout volume roughly triples failures (5% to 14% at the 10% threshold). — [VolumeStudy via search](https://thepatternsite.com/VolumeStudy.html)
- H&S top: failure 19%, average decline 16%, pullback 68%, target met 51%, >2,800 trades (older edition: 4%, 22%, 50%, 55%). Inverse H&S: failure 11%, throwback 65%, rise 45%, target met 71%, 3,197 patterns. Double top: failure 65%, or 17% if one waits for a close below the confirmation line (S&C excerpt). — [InvestorVillage](https://investorvillage.com/smbd.asp?mb=58&mid=17822065&mn=13013&pt=msg); [trademomentum](https://www.trademomentum.org/blog/head-and-shoulders-pattern)
- Triangles: ascending up-break ~63%, rise 43%, failure 17%, return ~64%; descending up-breaks ~53%, failure ~22%; symmetrical up-breaks ~60%, break at ~74% of the way to the apex, rise 34%, failure 25%, ranked ~36 of 39; conflicting sites claim 73-75% up-breaks for ascending. — [EBC](https://www.ebc.com/forex/ascending-triangle-pattern-how-to-trade-successfully); [Admiral](https://admiralmarkets.com/education/articles/general-trading/triangle-chart-patterns); [ChartScout](https://chartscout.io/symmetrical-triangle-pattern-crypto)
- Flags: failure 44%, rise 9%, target met 46%; pennants failure 54%, rise 7%/decline 6%, target met 35%/32% (>1,600 pennants). — [ChartScout](https://chartscout.io/bull-pennant-pattern-crypto)
- Wedges: rising wedge breaks down ~60%; down-break failure 51%, decline 9%, ranked last of 36; up-break failure 19%, rise 38%; falling wedge failure 26% (older 10%), rise 38% (older 43%), throwback 62%. — [Liberated Stock Trader](https://www.liberatedstocktrader.com/rising-wedge-pattern/); [cheat sheet](https://learn-crypto-trading.github.io/chart-patterns/)
- Critiques found: a site claims the 51% H&S target-hit is unlimited-horizon on hand-selected patterns while a mechanical scan with a 20-session clock gets 3% (unverified); third-party remark that survivorship-biased stock samples flatter bullish patterns. — [onestopprop](https://onestopprop.com/head-and-shoulders-pattern/)
- Rectangles, channels: no Bulkowski figures found.

### Inferences
- Pattern-end definition changes results by large factors (double top 65% vs 17% failure; Bulkowski unlimited horizon vs 20-session clock).
- Chang-Osler's strongest result (mark, yen) is at about 1-2 trades a year per currency, which implies sample sizes of 20-32 positions: statistically thin, though the multi-currency p-values are about 0.012-0.016.
- Gross-vs-net gap in the ORB replication (costs 6-12% of risk) shows that M15/H1 breakout edges around 0.1R vanish with CFD spreads; H&S/flag patterns need to be tested net.

### Gaps
- Bulkowski primary pages unreadable here. No results for Zapranis book, Wang & Chan, intraday forex/futures pattern studies after costs, or out-of-sample replication of Chang-Osler beyond 1994 were found. Chang-Osler tables (profit by cutoff, transaction cost line) not read.

## 3. Trading inside channels and ranges from pivot to pivot

### Takeaway
The only measured frequencies: zone/boundary touches hold about 58-59% at a 1 ATR in / 1 ATR out test, barely above random lines (+1 point); published FX support/resistance levels bounced 60.8% vs 56.2% for arbitrary levels over 15 minutes (1996-98). No test of buying/selling the boundaries of a detected channel, wedge or regression channel with net results was found; touch-count dependence is untested except for one search-summarised study showing none.

### Cited Findings
- Osler 2000 (full text): six firms' published support/resistance levels for USD/DEM, USD/JPY, USD/GBP, Jan 1996-Mar 1998 (28 months), one-minute quotes 9am-4pm New York. A "hit" = bid (ask) comes within 0.01% of the level; a "bounce" = 15 minutes later the rate is still on the right side of the level (30-minute variant tried). Bounce frequency averaged 60.8% for published levels vs 56.2% for artificial levels (by currency: mark 54.9 artificial vs 56.6-62.0 by firm; yen 57.3 vs 60.7-66.5; pound 56.3 vs 58.8-63.0); published levels beat artificial by 4.2 (mark), 5.6 (yen), 4.0 (pound) percentage points; all 16 firm-currency pairs had higher average bounce rates, 13 of 16 significant at 5% by monthly bootstrap against 10,000 artificial sets. Best case Firm 1 yen 66.5%, 9.2 points above. Persistence: five business days after publication bounce rates still exceeded artificial levels but were insignificant in half the cases; text links range trading to low-volatility periods. More than 70% of levels are round numbers (page 258 hint, not verified in detail). No transaction costs: this is a 15-minute reversal frequency, not a profit. — [NY Fed EPR 2000](https://resources.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf)
- Osler 2003 / SR125: links the clustering of stop-loss and take-profit orders at such levels to the effect (abstract). — [IDEAS JF 2003](https://ideas.repec.org/a/bla/jfinan/v58y2003i5p1791-1819.html)
- MQL5 blog (Dec 2026, full text): 8 markets/timeframes (EURUSD M15/H1/D1, GBPUSD M15, Gold H1, US30 H4, USDJPY D1, BTCUSD M30), last 5,000 bars each; zones from swings (5 bars each side, 500-bar lookback, >= 2 swings, merged within 0.5 ATR). "Held" = 1 ATR away before 1 ATR through. Zones held 58.9% of 18,232 touches vs 57.9% of 8,635 random twin-line touches (z = 1.5); per market zones lost to random lines on EURUSD D1 (57.5 vs 61.1) and GBPUSD M15 (58.7 vs 60.1); parameter variations kept the gap within about 1 point. Five candle patterns with 1R/2R and spread: none beat same-trade controls (z -1.2 to +0.8; most average R negative). Author has commercial interest. — [MQL5 blog 782997](https://www.mql5.com/en/blogs/post/782997)
- Touch count: a 5,184-backtest study reports 15-minute bounce rates of ~50% for 3 touches, 49% for 4, 50% for 5+ (no effect of touch count). (search summary only) — [formiq](https://formiq.jp/blog/support-resistance-settings)
- Claims without data: "4th retest holds ~25%"; "touches 3-5 are good" — no method, discard. (search summary)
- Regression channels: rules exist (TTM_LRC and MQL5 article 20347: 100 bars, +/-2 sd, buy lower band, exit middle line) but no published win rate/profit factor was found; sources say reversion works when slope is near zero and fading is risky in steep trends (opinion). (search summary) — [MQL5 20347](https://www.mql5.com/en/articles/20347); [Pineify via search](https://pineify.app/resources/blog/linear-regression-strategy-guide-trading-and-predictive-analytics-techniques)

### Inferences
- A symmetric 1 ATR/1 ATR boundary event holds ~58%, but random lines hold ~58% too; any inside-pattern edge must come from stop/target asymmetry, not boundary identity, and must pay spread. The Osler bounce rate (60.8% vs 56.2%) is an upper-bound-style figure from 1996-98 FX quotes, not directly transferable to CFDs.
- With >=57% hold at 1:1, expectancy before costs is about +0.15R only if hold means hit target before stop; the MQL5 candle controls show spread alone turns similar setups negative.

### Gaps
- No measured frequency of 3rd/4th/5th touch holding for channels/triangles/wedges, no test of range vs breakout for the same detected range, no regression-channel profit statistics.

## 4. Breakout quality (real vs false)

### Takeaway
All figures below are search summaries from vendor/blog pages (definitions differ, not peer reviewed). Direction of evidence: close beyond the level beats intrabar touch; larger close distance beyond the level lowers fakeout rates; volume filter helps modestly in one test but Bulkowski's pattern data show the opposite for high volume.

### Cited Findings
- 20-day-high breaks, S&P 500 and gold 2000-2025: ~56% (S&P) and ~52% (gold) closed back below the level within 5 sessions; closes less than 0.25 of a normal daily range beyond the level slipped back ~68%, those 0.5 range or more beyond ~39%. (search summary) — [orbsetups via search](https://orbsetups.com/research/how-to-identify-and-avoid-false-breakouts-a-data-driven-approach/)
- Bitcoin: 1,596 breaks, entering on touch failed 78.5%, on close beyond the level 55.8%, on close beyond by 0.5 ATR 38.5% (only 377 signals). (search summary, same vendor family)
- Nifty 50, 16 years, 20-day breakouts: 56% fell back within five sessions; volume > 1.5x average cut it to 47%. (search summary)
- NQ 15-minute range breaks: 52.7% closed back inside (7,458 breaks, 20-bar lookback, 5-bar window); another NQ sample 39.2%. Opening range: 65.9% of 240,102 ORB trades hit the stop. Timeframe: one vendor claims 68-72% errors on 1-minute vs 40-45% on daily (unverified). (search summary) — [fractiz via search](https://www.fractiz.com/patterns/range-break-failure/)
- Bulkowski (secondary): above-average breakout volume ~triples failures; throwback/pullback rates 62-72% across patterns (H&S top 68%, H&S bottom 65%, ascending triangle ~64%, falling wedge 62%, rising-wedge down-break 72%). — see section 2
- Rule choices without tests: MQL5 code 79680 requires a close (wick not enough), failure = close back past half the pattern height; article 23825 skips entries > 0.5 ATR past the line. — [MQL5 79680](https://www.mql5.com/en/code/79680)
- Chang-Osler: entry at the close of the neckline-break day, and only after the zigzag cutoff is reached; only 25-40% of H&S candidates ever confirm. — [NY Fed SR4](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr4.pdf)

### Inferences
- A mechanical rule should use close-beyond with a minimum ATR distance as a variable; the evidence for it is consistent across vendors but unreplicated and not from patterns specifically.
- Tick volume on MT5 CFDs is not real volume; no test of tick-volume breakout filters was found.

### Gaps
- No peer-reviewed false-breakout frequency study; no time-of-day, trend-alignment, volatility-contraction or retest-vs-immediate entry test with costs found.

## 5. Flags and pullback continuation

### Takeaway
Only Bulkowski relays (stock daily, 2020 pages) and one-index template studies; proportions for pole and flag come from a practitioner MQL5 detector, not from tests.

### Cited Findings
- Bulkowski relayed: flags failure 44%, rise 9%, target met 46%; pennants failure 54%, rise 7%/decline 6%, target met 35%/32%; the adjusted target multiplies pole height by 35% (up) or 32% (down). Older high-tight-flag figures (69% rise, ~0% failure) are described as stale. (search summary) — [ChartScout](https://chartscout.io/bull-pennant-pattern-crypto); [TradingView idea](https://www.tradingview.com/chart/BTCUSDT/Ebm8i8Zc-Bull-Pennant-The-Flag-s-Twin-and-Why-the-Difference-Matters/)
- Practitioner proportions (untested): pole >= 1.0 ATR(20) over 3 bars, flag retracement <= 61.8% of the pole, >= 4 flag bars. — [MQL5 22503](https://www.mql5.com/en/articles/22503)
- Leigh et al. (abstract): 60-day bull-flag template on NYSE Composite beat random; unverified costs. — [UCF](https://stars.library.ucf.edu/facultybib2000/3311)
- Post-pattern trend dependence: only the blog claim that short breakouts paid only in falling markets. (search summary)

### Gaps
- No tested pole/flag proportion thresholds, no trend-strength split, no intraday or CFD results; Wang & Chan not found.

## 6. Wedges and three-push patterns

### Takeaway
Only Bulkowski relays exist; no tested rules for three-push.

### Cited Findings
- Rising wedge: ~60% break down; down-breaks rank last of 36 (failure 51%, decline 9%); the popular "81% success" is 100 minus the 19% failure of UP-breaks. Falling wedge: failure 26% (older 10%), rise 38%, throwback 62%; wedge minimum duration 3 weeks (shorter = pennant). (search summary) — [Liberated Stock Trader](https://www.liberatedstocktrader.com/rising-wedge-pattern/)
- Slope rules: MQL5 code 79680 labels wedges by converging lines plus slope with a 20% flat band. — [MQL5 79680](https://www.mql5.com/en/code/79680)
- LMW broadening tops/bottoms (broadening = the reverse of a triangle): significant on both exchanges for Nasdaq; NYSE BBOT p=5.1% in goodness-of-fit, BBOT significant in K-S; increasing volume raised BTOP significance. — [NBER w7613](https://www.nber.org/system/files/working_papers/w7613/w7613.pdf)

### Gaps
- Three-push/exhaustion, wedge reversal vs continuation by prior trend: nothing found.

## 7. Which patterns have no reliable evidence or look like noise

### Takeaway
No pattern has a verified, cost-adjusted, out-of-sample result on CFD-type data at M15-D1. Closest to evidence: H&S in two currencies (1973-94 daily, 20-32 positions each) and LMW conditional one-day return differences (stocks). Clear negatives: H&S in four currencies, H&S price objective, boundary identity vs random lines, candle patterns vs controls, ORB net of costs.

### Cited Findings
- Negative or null: Chang-Osler CAD/CHF/FRF/GBP (no significant profit), 73% of price objectives below the claimed minimum; Savin et al. no stand-alone profit (S&P 500, Russell 2000, 1990-99); MQL5 8-market test (zones 58.9% vs 57.9% random; candle patterns not better than controls); ORB net of costs ~0; MQL5 H&S EA PF < 1 on EURGBP, GBPUSD, USDJPY; mechanical scan blog reports no standalone edge (unverified). — sources in sections 2-3
- Weak evidence only: LMW (information in returns, not profit), Leigh bull flag (abstract), Tsinaslanidis & Guijarro (generic patterns). — section 2
- No evidence found: rectangles/ranges and channels as tradable (beyond the generic bounce stats), symmetrical triangles (Bulkowski rank ~36/39, relayed), pennants (54% failure, relayed), triple tops/bottoms, three-push, regression-channel reversion. (absence of retrieved evidence, not proof of absence)

### Gaps
- Retry sources once readable: Bulkowski pages (thepatternsite.com), SSRN items, Chang-Osler tables and cost appendix, Savin et al. full text, any intraday H&S/triangle studies on forex/futures.
