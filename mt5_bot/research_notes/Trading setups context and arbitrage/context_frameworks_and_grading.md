# Trading context frameworks and setup grading: what is checkable on price bars, and what is tested

Scope note: reading and note-taking only; no code run against market data. Research budget was about 15 tool calls, so coverage is thin on primary texts (books are not freely readable). Several hosts were blocked by the network policy (topstep.com, oxfordstrat.com, tradingview.com, tradeify.co); for those I only have search-result summaries.

Source-reading status key: FULL = fetched and read the page text (via the fetch tool, which summarises); SNIPPET = search-result summary only; none of the sources below was a primary book text.

Evidence labels: [TESTED] = figures with sample/period given; [CLAIM] = assertion without figures; [VENDOR] = commercial author selling a product; [DEFN] = definition/rule description.

Data-availability labels for the user's MT5 feed (bars + tick volume only): [BARS] computable from OHLC; [TICKVOL] needs tick volume as a proxy (weak substitute for real volume); [NO] needs data the user lacks.

---

## 1. Higher-timeframe bias and market structure (trend / range / transition; MA, ADX; timeframe pairs)

### Takeaway
Trend/range/transition definitions in the sources are mostly qualitative (swing structure, BOS/CHoCH, overlap of bars). The only precise numeric trend definitions found are the Minervini trend template (MA stacking) and Raschke's ADX>30 rule. No source found gives a tested edge for BOS/CHoCH; the ADX 25 threshold is a convention with one weak negative test. All of this is [BARS]-computable.

### Cited Findings
- Minervini trend template as coded for forex D1 (an MQL5 author's adaptation, not Minervini's text): all 8 must pass, simple MAs on close: price > MA150 and MA200; MA150 > MA200; MA200 higher than its value 20 bars earlier; MA50 > MA150 and MA200; price > MA50; price at least 25% above the 250-bar low; price no more than 25% below the 250-bar high; RSI(14) >= 50 (substitute for the IBD relative-strength rank, which forex lacks). [DEFN, adaptation] — [MQL5 article, FULL](https://www.mql5.com/en/articles/22790)
- Same article: entry after the template passes = D1 close above the highest high of prior 20 bars AND tick volume > 1.5x its 20-bar average; stop = entry minus 2.0 x ATR(14); TP = 3R; exit if close < MA50; longs only by default (the author says inverse conditions are "not validated by Minervini himself"). Test setup stated (EURUSD D1, real ticks, Jan 2015 - Dec 2024) but no performance figures are given in the text; expected "5 to 15 qualifying setups" in ten years is an expectation, not a result. [no tested figures] — [MQL5 article, FULL](https://www.mql5.com/en/articles/22790)
- Search summaries describe the template generally as price above 50/150/200-day MAs in that order with a rising 200-day, positive relative strength, and note it is mainly a bull-market filter. [CLAIM, SNIPPET] — [TradingView scripts](https://www.tradingview.com/scripts/trend-template/), [MQL5 article](https://www.mql5.com/en/articles/22790)
- Raschke/Connors "Holy Grail" (Street Smarts, 1995): long = 14-period ADX initially above 30 and rising; price retraces to the 20-period moving average; buy order at the high of the bar that touches the 20 MA; shorts mirror. Sources disagree on SMA vs EMA and on stop-entry above prior bar high. No reliable published win rate found; one lesser source says Raschke has said many Street Smarts strategies have limited edge now. [DEFN + CLAIM, SNIPPET] — [TradingView Holy Grail](https://www.tradingview.com/script/1HQtlUIa/), [TheRightTrader](https://therighttrader.com/learn/trading-strategies/holy-grail-setup), [EBC](https://www.ebc.com/forex/holy-grail-trading-setup)
- Grimes (via secondary summary): pullback quality is judged qualitatively, e.g. the counter-trend leg should be less aggressive than the prior trend leg; the summary itself says quantifying a pullback is difficult. [CLAIM, SNIPPET] — [Topstep summary](https://topstep.com/blog/going-deep-on-adam-grimes-approach)
- Al Brooks (via uploaded notes and course pages, provenance unverified): when two or more bars largely overlap they form a trading range; in a trading range only small-bar entries that fade extremes are advised, "do not buy highs / sell lows" in a range; in a trend a small bar can set up an entry either way; trend bars = no/small tails, body larger than tails (an indicator author's definition); "always-in" direction = side with higher probability at the moment. Brooks himself says probability estimates are "much more subjective". [CLAIM/DEFN, SNIPPET] — [Brooks course site](https://www.brookstradingcourse.com/?p=51932), [O'Reilly excerpt](https://www.oreilly.com/library/view/trading-price-action/9781118066515/OEBPS/9781118166253_epub_c_02.htm), [NexusFi summary](https://nexusfi.com/a/strategies/always-in-trading-concept)
- BOS (break in trend direction) and CHoCH (first close breaking structure against the current move) are the defining criterion; sources differ on whether CHoCH needs a prior liquidity sweep or a close beyond the swing. No source reports sample sizes, p-values, out-of-sample tests or costs for BOS/CHoCH. [DEFN, vendor/education, SNIPPET] — [Backtrex CHoCH](https://backtrex.com/en/blog/choch-change-of-character-smc-trading), [Backtrex BOS vs CHoCH](https://backtrex.com/en/blog/bos-choch-ict-difference)
- ADX filter test (one Korean practitioner blog, breakout system, details of market/sample not seen): only ADX 25 improved expectancy (2.00% to 2.72%); ADX 20 and 30 performed about like no filter; ADX-25 selection beat random trade selection in only about 18.4% of random draws (not significant at 5%); ADX 30 worse than random (87.3%); filter mostly delays entries. [TESTED, weak, SNIPPET] — [algolab.co.kr](https://algolab.co.kr/blog/adx-filter-trend-breakout-backtest-2026)
- Wilder-style convention: ADXR above 25 for trend following, below 20 to avoid; an MQL5 article argues for a data-driven gate instead. A trading-systems author reports (anecdotally) ADX more useful as a non-trending filter for mean-reversion systems. [CLAIM, SNIPPET] — [MQL5 article 22754](https://www.mql5.com/en/articles/22754), [O'Reilly Mechanical Trading Systems](https://www.oreilly.com/library/view/mechanical-trading-systems/9780471730972/chapter04-sec007.html)

### Inferences
- Trend/range states that can be made mechanical on bars: MA stack + slope (Minervini), ADX threshold (Raschke), swing-pivot sequence (HH/HL vs LH/LL with a fixed pivot lookback), overlap ratio of recent bars (Brooks-like). Thresholds beyond Minervini's 25%/20-bar-slope and Raschke's 30 are not given by sources; any others would be our own parameters and count toward N.
- ADX 25 evidence suggests the threshold must be treated as a tunable parameter with a no-filter and random baseline, not as a given.
- Brooks "always-in", "signal-bar quality" and Grimes "less aggressive pullback" are only partly reducible to rules (bar-body/tail ratios and leg-size ratios can be coded; the discretionary reading of "strength" cannot).

### Gaps
- Timeframe-pair conventions (D1 bias / H1 setup / M15 entry): no citable source found that states and tests them; only asserted in community material (not fetched). Not recorded.
- Grimes's own statistical tests (book) not accessible; no figures obtained. Secondary sources only describe them.
- No tested BOS/CHoCH/swing-structure evidence found.
- Full original Minervini 8-point list from his books not read; only the MQL5 adaptation.

---

## 2. Wyckoff

### Takeaway
Wyckoff events are described only in community/broker material with inconsistent phase placement, and are intrinsically discretionary and volume-dependent. The one mechanical test found (spring/upthrust coded on gold CFD, 324 variants) was negative out of sample.

### Cited Findings
- Spring: dip below range support that quickly reverses back into the range; not required (some schematics have none). Sign of Strength (SOS): strong rally with wider spread and higher volume toward/through resistance; placed in Phase B by some and Phase D by others. Last Point of Support (LPS): shallow low-volume pullback forming a higher low after breakout, often treated as the final entry, sometimes described as a retest of former resistance; phase assignment (C or D) varies by source. [DEFN, inconsistent, SNIPPET] — [TradingView Wyckoff education](https://www.tradingview.com/education/wyckoffmethod), [TMGM academy](https://www.tmgm.com/en/academy/trading-academy/wyckoff-accumulation), [TradingView Wyckoff Events](https://tradingview.com/chart/EURUSD/xBjKhniw-Accumulation-Wyckoff-Events)
- Mechanical spring/upthrust test, XAUUSD CFD, 2010-2026, settings chosen on 2010-2017, tested 2018-2026; H1/H4/D1. Range = high/low of last 20/40/80 bars, width <= 4/6/10 ATR, close drift <= half range width; spring = low pokes below range by at most 0.5 or 1 ATR and closes back inside; entry next bar open; stop just beyond poke (>= 0.3 ATR); target opposite side of range or 2R; time exit after range length; volume filters none / below-average tick volume / >1.5x average. Real spread paid; stop first if both touched; no commission/slippage figures. 324 variants. Result: H1 and H4 median out-of-sample -0.07R per trade; 50 of 161 variants (with enough trades) positive OOS; best H4 setting +0.23R in sample, -0.27R OOS; volume filters slightly worse than none; D1 only 30-55 trades total, sign flipped with target choice (noise). Author: no edge for mechanical spring alone on gold, gold tends to trend, a prior Turtle Soup test also lost. Limits: discretionary Wyckoff not tested; tick volume only. [TESTED, MQL5 blog by an EA vendor-type author, FULL] — [MQL5 blog 782618](https://www.mql5.com/en/blogs/post/782618)
- Unverified 30-50% spring/upthrust "failure rate" appears only in an unsourced scraped note; Bulkowski figures found do not cover Wyckoff events (only a 56% pullback rate across 10,878 chart patterns, pullback = return to breakout price/boundary within 30 days). [CLAIM / unrelated metric, SNIPPET] — [Scribd note](https://www.scribd.com/document/872508773/Spring-and-Upthrust), [Bulkowski/TradingMarkets](https://tradingmarkets.com/?p=676785)

### Inferences
- Wyckoff phases A-E, climax/automatic-rally events, and "effort vs result" volume reading cannot be reduced faithfully to rules on tick volume; a spring/UT rule (break of N-bar range by < k ATR, close back inside) is codable but is the exact variant that tested negative on gold.
- The UTAD/SOW/LPSY distribution counterparts are mirror images; no tested evidence for them found.

### Gaps
- Wyckoff's primary course text not read; exact event definitions (PS, SC, AR, ST, UTAD) not captured with thresholds.
- No test on forex, indices, crypto, or on equity data found.
- Whether results hold with real exchange volume: untested here; user lacks real volume.

---

## 3. Auction market theory / Market/Volume Profile

### Takeaway
Day-type taxonomy and the 80% rule are well described but essentially untested in credible sources; the two numbers found for the 80% rule (about 62% and 25-28%) are anecdotal/vendor. Profile objects (POC, value area, IB) need volume or TPO; on MT5 feed only a TPO (price-time) version or tick-volume profile is possible.

### Cited Findings
- 80% rule: attributed to Dalton Capital Management's "Profile Reports" (1987-1991): if price opens outside the prior value area and re-enters and holds (commonly two consecutive 30-min periods inside), there is an 80% chance it traverses the value area. [CLAIM, SNIPPET] — [NexusFi 80% rule](https://nexusfi.com/a/concepts/80-percent-rule), [LuxAlgo](https://www.luxalgo.com/library/concept/80-percent-rule.md)
- Tests of the 80% rule: a forum post says one trader's TradeStation backtest found completion closer to 62% (no sample details); a vendor page reports a 589-session test on ES and NQ with hit rates of 25.00% and 28.13% (methodology not checkable; page could not be fetched). One open-source TradingView script requires price to hold inside value >= 45 minutes, showing acceptance definitions vary. A critic suggests the "80%" figure may derive from the framework (value area about 68% of volume) rather than tested win rates. [TESTED but weak/unverifiable, SNIPPET] — [NexusFi thread](https://nexusfi.com/showthread.php?p=910061), [Tradeify](https://tradeify.co/education/market-profile), [TradingView 80 Rule Backtest](https://it.tradingview.com/script/rsTzArCv-80-Rule-Backtest)
- Day types (Dalton): Normal/"primary" day: wide IB contains the day's extremes, two-sided rotation, said to be the exception; Normal variation: narrower IB with one-sided extension about one IB width; Trend day: narrow IB, persistent one-way extension, claimed at least 2x IB; double-distribution trend day; neutral day (extension both sides); non-trend day (small range, low participation). One tool defaults: minimum extension 15% of IB width, trend threshold 1x IB width (tool defaults, not Dalton's). Day type is usually only confirmed at the close, early classifications are often revised. No historical frequencies found; the only frequency claim is "a few trend days per month" from a TradingView idea (anecdote). [DEFN/CLAIM, SNIPPET] — [LuxAlgo day-type taxonomy](https://www.luxalgo.com/library/concept/day-type-taxonomy/), [TradingView day types](https://de.tradingview.com/chart/NIFTY/SsRKNgFv-The-Types-of-Market-Days-Handbook-for-a-layman)

### Inferences
- Computability: IB (first 60 min high/low), prior-day high/low, gap/open-outside-prior-range are [BARS] on M15 (session boundaries must be defined for 24h CFDs; indices and US shares have a real open, forex does not). Value area/POC from a tick-volume profile is [TICKVOL] and a rough proxy; a TPO-count profile from M15 bars (time-at-price) is [BARS] and closer to Dalton's original construction. Open types (open-drive, open-test-drive, open-rejection-reverse, open-auction) were not captured with thresholds: [GAP].
- "Confirmed at close" means day types cannot be known in advance; any live rule must use early proxies (IB width relative to recent average, extension beyond IB), which is untested here.

### Gaps
- Dalton books not read; open types, value area percentage convention (about 70%) and TPO rules not sourced with thresholds in this session.
- No peer-reviewed or well-documented test of day-type predictiveness found; no credible tested 80%-rule result on forex/CFD.

---

## 4. Regime and volatility context (squeeze, NR7, inside days, trend vs range day, opening range)

### Takeaway
Best evidence: Crabel-style opening-range breakout after contraction is claimed by practitioners; NR7 breakouts were found untradeable after costs in a 42-futures test; a rigorous academic ORB result exists only for US stocks "in play". Nothing found tests squeeze/inside-day context on forex or CFDs.

### Cited Findings
- Crabel's Stocks & Commodities articles claim inside days and NR4 days precede trend-day activity and successful opening range breakouts (short magazine pieces, no figures seen). [CLAIM, SNIPPET] — [S&C Crabel Part 4](https://store.traders.com/-v07-c02-orb-pdf.html), [Part 5](https://store.traders.com/-v07-c04-orb-pdf.html)
- Oxford Strat (commercial quant blog): NR7 with breakout entries on 42 futures markets, 1980-01-01 to 2016-01-31; concluded that once trading costs are applied the NR7 price-breakout pattern is not tradeable without additional rules. Only the search summary was seen (site blocked). [TESTED, SNIPPET] — [Oxford Strat narrow range](https://oxfordstrat.com/trading-strategies/narrow-range/)
- Zarattini, Barbon, Aziz, "A Profitable Day Trading Strategy For The U.S. Equity Market" (SSRN 4729284; SFI 24-98): 5-minute ORB on "Stocks in Play" (unusual volume/news), more than 7,000 US stocks, 2016-2023; top-20 portfolio total net performance >1,600%, Sharpe 2.81, annualised alpha 36%, after transaction costs (as summarised). Filters: open > $5, 14-day average volume >= 1,000,000 shares. Profits concentrated in 5-minute opening ranges; stocks-in-play restriction gave the benefit. A QuantConnect replication reported Sharpe 2.396 vs 0.836 for SPY. Backtests, not live. Relies on relative volume, which the user's CFD feed lacks. [TESTED, SNIPPET/abstract-level] — [SFI repository](https://alexandria.unisg.ch/handle/20.500.14171/122125), [CXO Advisory](https://www.cxoadvisory.com/?p=45379), [QuantConnect](https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/)
- A QuantInsti ORB article notes that removing a single Monday turns its classic ORB backtest into a loser (result driven by a few trades). [TESTED, anecdotal, SNIPPET] — [QuantInsti](https://www.quantinsti.com/articles/opening-range-breakout-strategy/)
- Gold London-range breakout (Asian range 03:00-08:00 server time, stop orders at 08:00, stop on opposite side capped 0.6% of price, TP 2.5R, BE at 1.5R, time exit 21:00, max one trade per day, skip days where range < 0.30% or > 1.60% of price): XAUUSD real ticks Jan 2023 - Sep 2026; 715 trades, PF 1.38, win rate about 49%, max equity DD 17.3% (broker A); 2026 unseen 157 trades PF 1.61; no commission/spread/swap numbers given. What did not work: stops at range midpoint, no range filter, holding overnight, 5R target (PF 1.30). Vendor EA author; settings tuned on 2023-2025. [TESTED, VENDOR, FULL] — [MQL5 blog 777540](https://www.mql5.com/en/blogs/post/777540)

### Inferences
- Range-width filters relative to price (a contraction/expansion proxy) are [BARS]; the gold example shows filter bands are used but are the author's own tuned values.
- Squeeze (Bollinger inside Keltner), NR7, inside-bar are all [BARS]; the only cost-aware test found (NR7 on futures) was negative, so these should be treated as hypotheses.
- Early-session day-type identification: the sources give no tested method.

### Gaps
- No tested evidence on Bollinger/Keltner squeeze found.
- No test of volatility contraction on FX/CFD found.
- Crabel's book figures not obtained.

---

## 5. Session context (Asia, London, New York, overlap)

### Takeaway
Volatility clustering by session is academically documented (London/NY overlap highest). The popular behaviour claim "Asia range is swept at London then reverses" was not supported in the one gold test (coin flip); a 73% failure claim for Asia-range breakouts could not be verified.

### Cited Findings
- RBA Bulletin (Dec 2007): FX volatility higher in offshore session, particularly during London-New York overlap; spikes at the London fix and at US data releases. [TESTED, academic/central bank, SNIPPET] — [RBA](https://www.rba.gov.au/publications/bulletin/2007/dec/1.html)
- Ito and Hashimoto (NBER WP 12413): activity and volatility tied to Tokyo and London hours, not to New York participants; overlap hours have large effects on price changes and volumes (electronic broking data, one market). [TESTED, SNIPPET] — [NBER](https://www.nber.org/papers/w12413.pdf)
- Krohn, Mueller, Whelan: W-shaped intraday pattern in a portfolio of currencies, and intraday USD reversal linked to dealer hedging around the London fix. [TESTED, SNIPPET] — [paper](https://www.wu.ac.at/fileadmin/wu/d/ri/isk/VSFX_2022/Paper/Session_III_1a_Krohn__foreign_Exchange_Fixings_Returns_Around_The_Clock_0712.pdf)
- arXiv 2411.16244: W-shaped seasonality tied to market opening hours, effects decay within about 90 minutes after each opening. [TESTED, SNIPPET] — [arXiv](https://arxiv.org/pdf/2411.16244)
- Quant blog (60+ currencies, not peer-reviewed): US session most volatile for many pairs; London/Frankfurt overlap also high; varies by pair. [TESTED, blog, SNIPPET] — [Substack](https://quanthedge.substack.com/p/seasonality-of-intraday-volatility)
- Gold and BTC "Judas swing" test (Dukascopy hourly, XAUUSD 2008-2026, 4,844 days, NY time; Asian 20:00-00:00, London 02:00-05:00): London broke above Asian range then NY fell on 48.9% of 2,026 days; broke below then NY rose 50.0% of 1,761 days; "rest of day against first move after midnight" 50.0% of 4,841 days vs baseline 50.3%; day closed back inside Asian range on 46% of 4,268 days (London breakout continued on 54%); BTC 48.2/52.3/50.1%. Average move in predicted direction +0.02%, -0.03%, -0.03%. No costs. Author sells an EA and says any edge depends on untested filters (killzone, HTF direction, key levels). [TESTED, VENDOR, FULL] — [MQL5 blog 778873](https://www.mql5.com/en/blogs/post/778873)
- Multi-market claim: London false-break reversal of the Asian range "holds up on 1 of 12 markets; best AUD/JPY" (source and sample not verified). "Asia range breakout fails 73% of the time" study referenced by a TradingView gold script, not accessed. [CLAIM / unverified, SNIPPET] — [Trader's Second Brain](https://traderssecondbrain.com/strategies/london-breakout-false-break-reversal), [TradingView Gold Asia Range Break Stats](https://de.tradingview.com/script/zwpT3ERq-Gold-Asia-Range-Break-Stats/)
- ICT Judas-swing backtests: vendors report forex results from 2024-2025 only; not strong statistical evidence. [CLAIM, vendor, SNIPPET] — [Backtrex](https://backtrex.com/en/blog/ict-judas-swing-strategy-backtest-results)

### Inferences
- Session boxes are [BARS], but must be defined in broker server time (DST shifts), a risk flagged by the MQL5 author.
- Unconditional reversal at London is not supported on gold; the filtered London-range breakout (continuation) has a positive but vendor-tested backtest. Keep these as separate variants.

### Gaps
- Original 73% study not accessed; no peer-reviewed measurement of Asian-range sweep frequency in FX.
- Session behaviour on indices, oil, US share CFDs not found.

---

## 6. Setup grading (A+/A/B/C): playbook builders

### Takeaway
Generic grading material (checklist counts to grade, grade to size) is widely published but entirely [CLAIM]. I could not read primary grading criteria from Brooks, Raschke, Minervini or Grimes; only fragments. No proprietary-firm "playbook" source was reached.

### Cited Findings
- Generic scheme: all criteria met = A, all but one = B, fewer = C; mark one or two criteria as mandatory; grade sets size (full risk on A, reduced on B, none on C); track results by grade, and if A setups do not outperform the criteria need work. Another lesson: four passes = B at reduced size, three or fewer = C not taken. [CLAIM, SNIPPET] — [Curved Trading](https://curvedtrading.com/articles/en/trading/how-to-grade-your-trading-setups/), [Metatrading Club](https://www.metatradingclub.com/?p=24166), [TradeFundrr](https://tradefundrr.com/blog/grading-your-setups-a-b-and-c)
- Example scoring items (momentum day-trading, community): fresh catalyst, risk/reward >= 3:1, pre-market relative volume >= 1; A+ momentum setups typically RVOL above 2x. Claimed expectancy figures in one grading article are uncited and should not be relied on. [CLAIM, SNIPPET] — [Bear Bull Traders PDF](https://members.bearbulltraders.com/wp-content/uploads/2025/09/BBT-Webinar_ASetupsOnly.pdf), [Curved Trading](https://curvedtrading.com/articles/en/trading/how-to-grade-your-trading-setups/)
- Brooks signal-bar quality fragments: small dojis almost never good counter-trend entry bars; bars with no/small tails are strong trend bars; in-trend: second entries after two-legged pullbacks (via uploaded notes). [CLAIM, SNIPPET] — [Brooks notes (Scribd)](https://www.scribd.com/document/306940653/BrooksProbabilities-doc)
- Minervini: VCP requires the Trend Template first; two to four progressively tighter contractions; volume contracting in the base; breakout on expanding volume; 7-8% maximum loss guideline (secondary descriptions). [CLAIM/DEFN, SNIPPET] — [TrendSpider](https://trendspider.com/learning-center/volatility-contraction-pattern-vcp/), [TradingView idea](https://il.tradingview.com/chart/ELECON/LgYVEPxo-ELECON), [skills.sh summary](https://skills.sh/copyleftdev/sk1llz/minervini-swing-trading)

### Checklist synthesis (assembled from the above; our own composition, not a source's)
Candidate mechanical A/B/C inputs that map to cited items: (1) trend gate pass (Minervini 8 conditions or ADX>30); (2) pullback depth/aggressiveness smaller than impulse leg (Grimes); (3) signal-bar body/tail ratio (Brooks); (4) contraction: successive ranges shrinking (VCP, 2-4 contractions); (5) range-width within band (gold London filter 0.30%-1.60%); (6) risk:reward >= a fixed minimum (3:1 in one example); (7) breakout bar tick volume vs 20-bar average (1.5x in the MQL5 adaptation). Grade-by-count is a published convention but no source shows it improves outcomes.

### Inferences
- Because grading rules are untested everywhere found, a grade must be treated as a hypothesis whose value is measured by logged out-of-sample results per grade, as the sources themselves suggest.

### Gaps
- Proprietary-firm "playbook" method: no source found.
- Grimes, Raschke, Minervini grading criteria from primary texts: not read.
- No evidence that graded setups outperform ungraded ones.

---

## 7. Where mean reversion works vs where trend continuation works (claims and tests)

### Takeaway
Claims are consistent but mostly untested: trend/continuation in trending states (ADX high, MA stack), fades only at range extremes in ranges. Test evidence found is thin and partly contradicts fade ideas on gold.

### Cited Findings
- Claim (Brooks): in a trading range fade extremes and do not buy highs/sell lows; in a trend, enter with the trend on small bars. [CLAIM] — [Brooks course site](https://www.brookstradingcourse.com/?p=51932)
- Claim: ADX used as non-trending condition for mean-reversion, as trend-strength condition for pullbacks (Holy Grail ADX>30). [CLAIM] — [O'Reilly](https://www.oreilly.com/library/view/mechanical-trading-systems/9780471730972/chapter04-sec007.html), [TradingView](https://www.tradingview.com/script/1HQtlUIa/)
- Claim: 80% rule and range-day fades in profile (price returning through value). Tested figures weak/negative (see section 3). [see section 3]
- Test: on gold CFD, spring/upthrust fades were negative OOS and the author notes gold tends to trend and trend-following has worked better than fading. [TESTED] — [MQL5 blog 782618](https://www.mql5.com/en/blogs/post/782618)
- Test: Asian-range reversal at London about 50% on gold; continuation 54% of days. [TESTED] — [MQL5 blog 778873](https://www.mql5.com/en/blogs/post/778873)
- A DailyForex backtest comparing breakouts and pullbacks in forex found breakouts performed significantly better (details not read). [TESTED, SNIPPET] — [DailyForex](https://www.dailyforex.com/forex-trading-mind/2019/03/pullbacks-or-breakouts-part-2/111479)

### Inferences
- Evidence in hand favours treating fades as the hypothesis needing proof, especially on trending instruments (gold); the consensus claim that fades work in ranges has not been tested by any source found.

### Gaps
- No rigorous cross-asset test of mean-reversion-in-range vs trend-in-trend by regime found.

---

## 8. Independent quantitative tests: consolidated list (positive and negative)

### Takeaway
Few serious tests exist; most are vendor/blog level. Negative or null: Judas swing (~50%), spring/UT on gold (OOS negative), NR7 on futures after costs, 80% rule (62% anecdotal, 25-28% vendor), ADX 25 filter (not significant). Positive: ORB stocks-in-play (US equities, volume-dependent), gold London-range breakout (vendor, PF 1.37-1.38, tuned), session volatility seasonality (academic).

### Cited Findings
- See sections 2-5 for each with sample, period and costs. Summary of cost reporting: academic ORB paper reports net of costs (as summarised); gold London breakout, Judas test and Minervini adaptation give no cost figures; spring test used real spread only.
- Grimes: a TradingView post claims traditional chart patterns have no statistical edge per Grimes's tests, but includes no data. [CLAIM, SNIPPET] — [TradingView post](https://in.tradingview.com/chart/SONATSOFTW/I6aGdxw8-KELTNER-CHANNEL-I)

### Inferences
- With a single tester per framework and vendor conflict of interest in most, none should be used as evidence of an edge; they define variants to be tested under the project's own preregistered protocol and counted toward N.

### Gaps
- Not found: academic tests of market-profile/value-area strategies, BOS/CHoCH, Wyckoff on FX, Minervini template on indices/FX with figures, squeeze on FX. Not accessible: Grimes book tests, Dalton, Brooks primary text, Bulkowski tables, Oxford Strat full pages.
