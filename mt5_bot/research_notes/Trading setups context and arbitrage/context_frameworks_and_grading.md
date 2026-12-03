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

---

# Second pass (coordinator-requested gap closing)

Access note: of the hosts announced as open, www.tradingview.com, www.alexandria.unisg.ch/alexandria.unisg.ch and econpapers.repec.org still failed to resolve in this session (luxalgo.com also blocked), so the Zarattini paper, TradingView day-type/ORB-statistics scripts and the Gao et al. JFE abstract are search-summary only. www.mql5.com fetched fine; all MQL5 items below marked FULL were read as page text (the fetch tool summarises). Most MQL5 authors sell EAs/tools; flagged [VENDOR] where the page says so. Source-read status: FULL = page fetched; SNIPPET = search summary only.

## Corrections to first-pass notes
- Section 4, Zarattini et al. ORB: first pass said "after transaction costs (as summarised)". A full-text replication (below) states that the earlier Zarattini-Aziz paper (SSRN 4416622) includes commission but no spread or slippage and has no out-of-sample period. I could not read the 2024 paper (SSRN 4729284) in full, so whether its 2.81 Sharpe includes realistic spread on non-US-stock instruments is unverified. Treat first-pass "net of costs" as applying to US equity commissions only.
- Section 5 / 7: the first-pass line "London false-break reversal holds on 1 of 12 markets (AUD/JPY)" now has a companion snippet: Trader's Second Brain says the plain London breakout of the Asian range on GBP/USD loses money "everywhere we tried (11 markets)". Still SNIPPET, no sample/years. Another snippet attributes "London fakeouts in 40-50% of GBP/USD sessions" to a site naming no dataset: unusable. [CLAIM] — [Trader's Second Brain](https://traderssecondbrain.com/strategies/london-breakout-gbpusd-asian-range), [relicusroad](https://relicusroad-md-website.pages.dev/blog/london-breakout-strategy)
- No first-pass figure was contradicted by a full text. The first-pass gold London-range breakout (PF 1.38, 715 trades) and Judas-swing (50%) figures stand; the new "49,000 variants" and "288 gold breakout variants" posts (below) give more context but do not overlap those tests.

## P1. Early-session day type and opening types

### Takeaway
Opening types and day types have consistent verbal definitions but no source found gives tested predictive frequencies or exact bar thresholds; vendor tools scale thresholds to average daily range. The best measured evidence is indirect: first-candle direction and first-30-minute direction carry a small, real but cost-sized signal on indices.

### Cited Findings
- Open types (education/vendor summaries, no standard source; SNIPPET): open-drive = price leaves the open at once in one direction (called highest conviction); open-test-drive = probes one side, finds no business, then moves the other way (the failed probe gives a stop reference); open-rejection-reverse = initial move meets opposing activity and returns through the open (lower conviction); open-auction = rotation around the open with no early commitment. Sources disagree on separating test-drive from rejection-reverse; some vendor tools classify by time windows and thresholds scaled to average daily range. [DEFN, SNIPPET] — [LuxAlgo open types (search summary)](https://www.luxalgo.com/library/concept/open-types/), [NexusFi](https://nexusfi.com/a/concepts/open-type-classification), [ATAS](https://atas.net/blog/open-drive/), [Marketcalls](https://www.marketcalls.in/market-profile/market-profile-open-type-and-confidence.html)
- Initial-balance break base rates (ES, Linnsoft forum, 1,441 days ending Oct 2017): IB high broken on 65.6% of days (break at any point in session); 35.4% for the narrower case "only IB high broken and close above midpoint", denominator all days. NQ: a TradingView script ships fixed offline statistics from 1,814 sessions of 1-min Nasdaq-100 data (Jun 2019 - Oct 2026) of which side breaks first and extension size (not independently verified). Another script classifies days as no break / single-sided / double break from your own history. No source gave "percentage of days whose range exceeds IB by k times". [TESTED, descriptive, forum/script, SNIPPET] — [Linnsoft 552](https://www.linnsoft.com/comment/552), [Linnsoft 542](https://www.linnsoft.com/comment/542), [NQ IB Odds](https://in.tradingview.com/script/SCdiy4ty-NQ-IB-Odds/), [IB Break Statistics](https://cn.tradingview.com/script/LEEIYKzk-IB-Break-Statistics/)
- ORB Analyzer user guide (MQL5, vendor tool): "successful trend day" = price breaks the opening range on one side only, never breaks the opposite side, and at/after a TrendEndHour the last close is still outside the range in the breakout direction. Range-size buckets Small/Medium/Large with no numeric cutoffs; tendencies claimed: small ranges higher breakout probability, medium revert more, large trend-driven. Reports no hit rates or sample sizes. [DEFN + CLAIM, VENDOR, FULL] — [MQL5 blog 766746](https://www.mql5.com/en/blogs/post/766746)
- Replication of the 5-minute-candle ORB (rule: trade the direction of the first 5-min candle, enter at open of the second, stop at the other side of the first candle, target 10R or session close) on NQ, SPX, Dow, DAX, FTSE CFDs, cash session only, Jan 2015 - Jun 2026, ~2,900 sessions each. Gross: NQ +0.131R (t 2.9), SPX +0.119R (t 2.4), DAX +0.116R (t 2.4), Dow +0.048R (t 1.1), FTSE +0.050R (t 1.1); hit rates 20-23%, 10R target hit 2.2-3.7%. With spread and slippage (NQ 2.5, SPX 0.8, Dow 4.0, DAX 2.5, FTSE 1.5 points; ~6-12% of risk) and a filter that risk >= 2x round-trip cost: net NQ +0.002R, SPX -0.081R, Dow -0.081R, DAX -0.038R, FTSE -0.079R; none distinguishable from zero net, four of five negative. Versus a random-direction bracket benchmark the rule adds +0.10 to +0.13R in NQ/DAX/FTSE (|t| >= 2): the first candle's direction carries a small signal worth about 0.1R, about the size of the cost. In 2015-2017 the rule is negative in every market; out-of-sample 2021-2026 best case +0.06R (NQ). The paper's own claim (24% hit rate, +0.13R, ~33%/yr on QQQ with 4x leverage) uses commission but no spread/slippage and no out-of-sample period. [TESTED, FULL] — [MQL5 blog 776235](https://www.mql5.com/en/blogs/post/776235)
- Gao, Han, Li, Zhou (JFE 2018, vol 129, pp 394-414): S&P 500 ETF high-frequency data 1993-2013; return from previous close to the first half hour predicts the last half-hour return, predictive R-squared 1.6% (2.6% when combined with the 12th half-hour return); stronger with higher volatility and volume; same pattern in ten other ETFs. An earlier summary quotes a 1999-2012 sample (working-paper version). [TESTED, abstract-level via search summary, SNIPPET] — [WUSTL profile](https://profiles.wustl.edu/en/publications/market-intraday-momentum/), [Alpha Architect](https://alphaarchitect.com/2014/08/attention-prop-traders-the-first-half-hour-of-trading-predicts-the-last-half-hour/)
- Another MQL5 summary (first 5-min candle colour has a small edge in 4 of 5 indices, still out of sample, "the edge is the size of the spread") is the same finding as the replication above; and a separate MQL5 post warns that a bar's recorded spread field is the low spread in the bar, not the spread paid when trending. [TESTED/CLAIM, SNIPPET] — [MQL5 search results](https://www.mql5.com/en/blogs/post/776235)
- Practitioner claims only: first 30 minutes "sets the tone", re-entry to the opening range tends to go to its middle; a TradingView opening-range script says on many markets a large share of days break both sides of the range. No published figures. [CLAIM, SNIPPET]
- MQL5 49,000-variant tournament (see P2): "intraday momentum negative out-of-sample on 8 of 9 markets; best opening-range breakout reached t 1.35" on M1/M5 across nine FTMO markets (432 rule versions, 2020-Oct 2026). [TESTED, VENDOR-adjacent, FULL] — [MQL5 blog 779464](https://www.mql5.com/en/blogs/post/779464)

### Inferences
- A mechanical early-day-type classifier would be built from IB width vs trailing average, extension beyond IB and first-candle/first-30-min direction; the only measured content found is that the first-candle/half-hour direction has a ~0.1R / ~1.6% R-squared effect, i.e. small relative to CFD costs. Open-type classes (drive vs test-drive vs rejection-reverse) have no tested value found and cannot be defined without arbitrary thresholds.
- For forex 24h CFDs there is no true open; for index and US-share CFDs the relevant open is the cash open (MQL5 post: use exchange cash open, not the broker chart start) [CLAIM, SNIPPET] — [MQL5 blog 781439](https://www.mql5.com/en/blogs/post/781439).

### Gaps
- No measured probability of trend day conditional on IB width or on open type. No test of open-type classes.
- Zarattini-Barbon-Aziz 2024 full text and the Gao et al. full text not read.

## P2. Regime classification with evidence

### Takeaway
Everything found is weak: regime filters (ADX, ATR percentile, EMA200, momentum) added nothing or little in the full-text tests on index/gold; the strongest "context" effect found was time of day (session). Efficiency ratio and Hurst appear only as indicator descriptions or a null predictive test. Trend following on 27 CFD markets lost after swap.

### Cited Findings
- US_TECH100 H1, Apr 2021 - Apr 2026 (29,646 bars), AvaTrade feed. Regime classifier: VOLATILE if ATR% > 80th percentile of 500 bars; else TREND if ADX(14) > 25; else RANGE if ADX < 20 and ATR% < 20th percentile; else NORMAL. Entry MACD(12,26,9) histogram zero cross; stop 2.5 ATR, TP 3.0 ATR, 48-bar timeout. Raw expectancy by regime: TREND 1,199 trades 45.6% +0.005R; NORMAL 435, 47.4%, +0.036R; RANGE 78, 42.3%, -0.069R; VOLATILE 501, 48.5%, +0.042R. Incremental filters: raw 2,213 trades +0.017R PF 1.03; + regime 1,634 trades +0.013R PF 1.02 (drawdown worse); + regime + HTF EMA200 794 trades +0.007R; + session 14:00-20:00 195 trades +0.100R PF 1.20. Costs: baseline none; author estimates 2-3 points spread ~0.05R/trade, roughly 110R total, enough to erase the edge. Author: regime and HTF filters gave no measurable gain; session filter did the work; session window chosen a priori; no walk-forward. [TESTED, FULL] — [MQL5 article 22290](https://www.mql5.com/en/articles/22290)
- Hurst on NQ M1, 133 sessions, Nov 2025 - May 2026: pooled post-open estimates R/S 0.582, aggregated variance 0.479, absolute moments 0.493, blend 0.511; rolling mean ~0.47-0.49; band 0.40-0.60 treated as no directional bias (thresholds 0.60/0.40 are one author's practical choice). Predictive grid (7 measurement bars x 4 forward windows): no significant relationship, best Mann-Whitney p = 0.094. Author recommends H as a filter not a classifier; R/S biased upward with short-memory (Lo 1991). No forex tests. [TESTED, null, FULL] — [MQL5 article 22553](https://www.mql5.com/en/articles/22553)
- EuroStoxx 50 futures, 2002-2018 (~720 million trade records), R/S Hurst: monthly data highly persistent, daily random-walk-like, intraday anti-persistent; persistence varies over time; authors conclude intraday reversal strategies could earn abnormal profits (no cost-adjusted trading test described). [TESTED, SNIPPET] — [Brunel working paper](https://www.brunel.ac.uk/economics-finance-and-accounting/research/pdf/2215-Oct-GMC-High-Frequency-persistence.pdf)
- Practitioner (E. Chan blog, SPY): intraday Hurst near 0.5, slightly mean-reverting; regime can switch. [CLAIM/descriptive, SNIPPET] — [epchan blog](https://epchan.blogspot.com/2016/04/mean-reversion-momentum-and-volatility.html?m=1)
- Kaufman efficiency ratio = net change over N bars / sum of absolute bar-to-bar changes (Kaufman 1995). Indicator vendors use thresholds such as 0.15 (script default) or <0.20 "choppy"; no out-of-sample test found; one vendor combines 0.40 x ADX + 0.35 x ER in a context score (no backtest). [DEFN, VENDOR, SNIPPET] — [TradingView KER gate](https://www.tradingview.com/script/2Ghnhfqg-Kaufman-Efficiency-Ratio-Gate-NovaLens/), [MQL5 product](https://www.mql5.com/en/market/product/180764)
- Gold H1 EA regime gate: mom250 = close/close[250 daily bars] - 1; on at |mom250| >= 0.20, off below 0.15. Control 2024-Nov 2026: net $4,724.76, PF 3.54, DD 9.31%, 331 trades; both gates off: $4,653.40, PF 2.97, DD 10.91%, 378 trades. Control in 2020-2023: $503.75, PF 1.48, DD 38.21%, 177 trades. Differences in profit are tiny (about 1.5%); the gate mainly lowers trade count and drawdown. Vendor EA, tick-based, $600 deposit, settings chosen on the same windows. [TESTED, VENDOR, FULL] — [MQL5 blog 780470](https://www.mql5.com/en/blogs/post/780470)
- Trend following on 27 CFD markets (10 indices, 12 FX pairs, gold, silver, copper, two oils; daily Dukascopy 2012-2026; channel breakouts 20/50/100/200, MA crosses 100/200/300, momentum 60/120/250): all 20 versions lost after costs (spread/slippage 0.008-0.05% per side; swap 1.5%/yr FX, 4%/yr indices/metals/oil on both long and short). Long-short -11.9% to -26.4%/yr; long-only -1.4% to -8.0%/yr; examples before costs: 50-day breakout L/S +1.7%, swap -14.4%; 200-day MA cross L/S +3.8%, swap -20.0%; 250-day momentum long-only +16.1%, swap -12.4%. No regime filter tested. Important for context: swap on long-held CFD positions can exceed gross edge. [TESTED, FULL] — [MQL5 blog 781543](https://www.mql5.com/en/blogs/post/781543)
- Large-scale scan: ~49,000 MT5 backtests (Deriv server, 208 symbols, 543 series on M15/H1/D1, 13 families x 96 settings), plus 432 scalping rule versions on M1/M5 (nine FTMO markets), 50 Smart Money Concept tests (XAUUSD, EURUSD, GBPUSD and synthetic indices), breakout-fade tests (12 symbols, May 2025 - Oct 2026). Costs: larger of 1.5x live spread or bar spread, plus commission and broker swap; 60/40 in/out-of-sample split; pass = OOS t >= 2 and positive IS mean. Almost everything failed: every family lost on median OOS after costs; Smart Money Concepts: 21 of 50 beat random entry (25 expected by coin flip), highest t 1.04, none significant; martingale grids positive OOS in 39%; 598 settings significant in-sample, ~14 expected OOS by chance, 36 observed (26 were Deriv Drift Switch indices that failed on tick spreads); dip-buying t 3.44 OOS but negative in-sample; London fix fades, pairs trading, overnight index holds, crypto rules, trend portfolios failed. Sole survivor: XAUUSD buy 18:00 NY, sell 03:00 NY, Mon-Thu, Jan 2011 - Oct 2026, 2,489 trades +2.74 bp after swap (t 2.86), but in-sample 2011-mid 2020 +0.07 bp (t 0.06) and OOS +5.49 bp (t 3.57); flat 2012-2018; chosen from a scan of hours and weekdays with no formal multiple-testing correction. Spread also depends on regime (DSI30 average 0.038% when last 15 min moved < 0.5 sd vs 0.120% when > 2 sd). [TESTED, VENDOR-adjacent (author sells nothing in this post per summary; unconfirmed), FULL] — [MQL5 blog 779464](https://www.mql5.com/en/blogs/post/779464)
- Time-series momentum in VIX futures: slopes on lagged returns indistinguishable from zero at daily/weekly/monthly horizons (NBER w24575); a 2026 preprint on equity index futures says TSMOM performance depends jointly on signal responsiveness and the volatility regime (details not read). [TESTED, SNIPPET] — [NBER w24575](https://www.nber.org/papers/w24575.pdf), [Preprints.org](https://www.preprints.org/manuscript/202603.1400)
- ADX-25 filter negative/weak evidence from first pass remains the only direct ADX-threshold test (Korean blog, SNIPPET).

### Inferences
- Across the full-text tests, volatility-level regimes (ATR percentile), ADX and EMA200 filters did not lift expectancy beyond noise on indices, while hour-of-day did. The one consistent finding about "where mean reversion works" is intraday anti-persistence at short horizons (EuroStoxx Hurst paper, SNIPPET) versus near-random-walk on NQ M1.
- Autocorrelation, efficiency ratio and range-compression as regime separators for FX/CFDs: untested in any source found.

### Gaps
- No source separates mean-reversion vs trend-continuation performance by ER/Hurst/autocorrelation/ATR-change regime with out-of-sample figures. Distance-from-long-MA as a mean-reversion state: not found (E.g. Connors RSI(2) with 200-day MA literature was not retrieved).
- Efficiency ratio thresholds have no test.

## P3. Multi-timeframe alignment

### Takeaway
Only one source with numbers tests a higher-timeframe (HTF) filter: EMA200 on a US_TECH100 H1 MACD system, where it cut trades by half and left expectancy at about break-even. Methodology pages stress using only closed HTF bars and comparing filtered vs unfiltered; none gives positive tested evidence on forex.

### Cited Findings
- US_TECH100: HTF filter (EMA200) added after regime filter: 1,634 to 794 trades, expectancy +0.013R to +0.007R, PF 1.02 to 1.01, drawdown -33.4R to -29.6R; after-cost figures not applied. [TESTED, FULL] — [MQL5 article 22290](https://www.mql5.com/en/articles/22290)
- HTF veto design (MQL5, TrendLogic vendor, no data): example gate = last closed H4 Heikin-Ashi candle bullish and Parabolic SAR below price for longs, or close of last closed H4 bar vs EMA50; H1 entry; a closed-bar gate lags 0-3 hours (average 1.5 h) and can block the start of new moves; lookahead from joining on wrong timestamp can make filtered results "look excellent"; recommends logging vetoed signals. No instrument, period, costs or results given. [DEFN, VENDOR, FULL] — [MQL5 blog 781797](https://www.mql5.com/en/blogs/post/781797)
- "Does Your FX Filter Earn Its Place?": no data; points out a filter can raise average R per executed trade while lowering the total, so report both, plus counterfactual R of rejected trades. Numeric example is hypothetical. [CLAIM, VENDOR, FULL] — [MQL5 blog 781644](https://www.mql5.com/en/blogs/post/781644)
- Backtrex and LuxAlgo describe HTF filters as permission rules; the benefit is claimed mainly in trending markets and the trade is fewer signals; one tested example (XLP ETF long-term trend filter, Quantified Strategies) is not forex and not read. [CLAIM, SNIPPET] — [LuxAlgo](https://www.luxalgo.com/library/concept/higher-timeframe-trend-filter/), [Backtrex](https://backtrex.com/en/blog/multi-timeframe-backtesting-guide), [Quantified Strategies](https://quantifiedstrategies.substack.com/p/multi-timeframe-analysis-and-strategy)
- Forum summary of the MACD article: session timing contributed far more than indicator refinements; regime and HTF add little alone. [SNIPPET] — [MQL5 forum 509454](https://www.mql5.com/en/forum/509454)

### Inferences
- If used, an HTF filter definition must specify the closed-bar rule and server-time D1/H4 boundaries; none of the tested definitions beyond EMA200/EMA50 comparisons exist in the sources.

### Gaps
- No after-cost test on forex or gold of "lower-timeframe setup only with HTF trend" with a no-filter baseline; the D1-H1-M15 chain is unevidenced.

## P4. Volatility contraction/expansion (squeeze, NR4/NR7, inside bars)

### Takeaway
Still no credible forex/gold/index evidence for squeeze or NR7. One inside-bar blog test (no costs stated, charts only) and one control-based pattern test (inside-bar break neutral to slightly negative) exist.

### Cited Findings
- Candle-pattern test vs same-trade controls (EURUSD H1/M15/D1, GBPUSD M15, GOLD H1, US_30 H4, USDJPY D1, BTCUSD M30; last 5,000 bars each from tester history; spread included; stop beyond pattern extreme; 1R or 2R target; control = same direction/stop entered 3, 7, 13 bars later): inside-bar break 1R: 1,629 trades, -0.070R vs control -0.047R (diff -0.023R); 2R: 1,625 trades, -0.097R vs -0.046R (diff -0.052R). Engulfing 4,691 trades diff +0.003R (1R), -0.023R (2R); pin bar diff -0.026R/-0.000R; morning/evening star (about 410 trades) +0.031R/+0.070R, within chance; three-in-a-row negative; all z between -1.2 and +0.8. Support/resistance zones (5-bar swing pivots, 500-bar lookback, merged within 0.5 ATR, >= 2 swings): held 58.9% of 18,232 touches vs random lines shifted +/-3 ATR 57.9% of 8,635 (z = 1.5). Conclusion: neither beat chance as plain mechanical rules. [TESTED, FULL] — [MQL5 blog 782997](https://www.mql5.com/en/blogs/post/782997)
- Inside-bar EA test (EURUSD, XAUUSD, SP500; H1 then M15; 2020-2026; costs not stated): main bar body about 80% of range (shadows <= 20% combined), signal bar about 50% of main-bar range, ATR filter about 0.6; entry on break of main bar in its direction; XAUUSD H1 baseline PF 1.43; EURUSD H1 "no reliable edge"; SP500 baseline negative; EURUSD M15 "stable" in backtest and forward test (no numbers). [TESTED, weak/vendor (EA code published), FULL] — [MQL5 blog 771362](https://www.mql5.com/en/blogs/post/771362)
- 288 gold breakout variants on 18 years: only the teaser was visible; author advises testing pre-2017 because recent-start gold backtests mostly reflect gold's rise. [CLAIM, SNIPPET] — [MQL5 blog 777728](https://www.mql5.com/en/blogs/post/777728)
- Squeeze (Bollinger inside Keltner; typical 20,2.0 BB and 20,1.5 ATR KC): only product listings found; one with an implausible equity curve; no independent out-of-sample result. [CLAIM, VENDOR, SNIPPET] — [MQL5 market](https://www.mql5.com/en/market/product/182901)
- NR7 + ORB EA page: mechanics only, no results. Previous: Oxford Strat 42-futures NR7 test negative after costs (first pass). [SNIPPET]

### Gaps
- No test of NR4/NR7/squeeze on forex, indices or gold with costs and a control. Crabel book figures unavailable.

## P5. Session structure with measured frequencies

### Takeaway
Measured: gold 18-year Asian-range tests ~50% reversal vs 54% continuation (first pass). New: spread rather than direction dominates intraday timing; a gold overnight (18:00-03:00 NY) long and an index cash-Monday long are the only timing results that survived one scan, both modest and mined. No index or forex-pair Asian-range sweep frequency with sample was found.

### Cited Findings
- London-range breakout and session claims: breakouts suit high-volume sessions (London, early NY), mean reversion suits Asia; no numbers, example EURUSD, spreads widen "several-fold" at rollover; broker offset GMT+2/+3. [CLAIM, FULL] — [MQL5 blog 774527](https://www.mql5.com/en/blogs/post/774527)
- Gold timing rule from the 49,000-variant scan (above): buy 18:00 NY, sell 03:00 NY, Mon-Thu; by weekday Mon +3.02, Tue +5.58, Wed -1.07, Thu +3.46 bp; other 23 entry hours never matched; adding Sunday cut to +1.56 bp (t 1.68). Monday cash-session index long +7.7 bp (t 2.37, 389 Mondays) labelled "small edge, watch". [TESTED, FULL] — [MQL5 blog 779464](https://www.mql5.com/en/blogs/post/779464)
- US_TECH100 MACD system: restricting to 14:00-20:00 (server time, set a priori) raised expectancy from about +0.007R to +0.100R but left 195 trades over five years. [TESTED, FULL] — [MQL5 article 22290](https://www.mql5.com/en/articles/22290)
- First-pass academic seasonality results (RBA, NBER 12413, Krohn et al., arXiv 2411.16244) remain SNIPPET; none was opened in full this pass.

### Gaps
- No full-text study with sample of Asian-range sweep vs break frequencies on EURUSD/GBPUSD/indices; the "73%" study remains unlocated.

## P6. Grading: outcomes by grade / confluence count

### Takeaway
No audited data. All outcome-by-grade figures are illustrative examples from journaling vendors. Treat as [CLAIM] and as a design pattern (log by grade, check A > B > C over >= 30-50 trades), not as evidence.

### Cited Findings
- Journal example table (education site, "illustrative"): A-grade 16 trades 63% win +1.4R; B-grade 21 trades 43% +0.4R; C-grade 13 trades 23% -0.5R. Confluence examples: 71% win with 3+ confluences vs 34% with one (52% overall); another 68% vs 41%. Definitions: A = every checklist criterion met; B = one or two minor conditions missing; C = marginal, entered anyway. Advice: at least 30 tagged trades per setup, ~50 trades to compare grades. [CLAIM, SNIPPET] — [Tradezella](https://www.tradezella.com/blog/what-to-write-in-trading-journal), [Complete Traders Edge](https://completetradersedge.com/trading-journal-the-complete-system-for-building-your-edge/), [Curved Trading](https://curvedtrading.com/articles/en/how/how-to-create-trading-journal)
- Related test evidence on "more factors = better": the Smart Money Concepts tests (50 combos) did not beat random entry (21 of 50, none significant), and stacked filters on US_TECH100 raised expectancy only when the session filter was added while trades fell from 2,213 to 195. [TESTED, FULL] — [MQL5 blog 779464](https://www.mql5.com/en/blogs/post/779464), [MQL5 article 22290](https://www.mql5.com/en/articles/22290)
- Proprietary-firm "playbook" criteria: not found (searches returned retail journaling/checklist material only).

### Inferences
- Stacking confluence filters shrinks sample size quickly (2,213 to 195 trades); a grade system must be evaluated per grade with trade counts and a no-grade baseline.

### Gaps
- No real outcome-by-grade dataset; no proprietary-firm playbook source.

## P7. Wyckoff and market-profile tests; time-at-price / tick-volume profile

### Takeaway
No additional rigorous Wyckoff or profile tests found. One critical page says Wyckoff labels are flexible enough to rationalise any action (opinion). Profile construction on MT5 is documented but untested.

### Cited Findings
- Critical assessment: Wyckoff framework hard to falsify (failed Spring relabelled as Sign of Weakness); no documented systematic-fund use; page is anonymous, opinion only. A Scribd proposal to forward-test Wyckoff predictions: introduction only, no results. [CLAIM, SNIPPET] — [Evidence Finance page](https://evidencefinance.neocities.org/wyckoff)
- Tick-volume profile construction on MT5 (MQL5 explainer): each bar's volume spread evenly across all price rows between its high and low; about 50-80 rows for one forex session as a starting point; value area = start at POC and add the larger neighbouring row until 70% (68% on some platforms) of volume; session boundaries depend on server time, avoid arbitrary windows like "last 500 bars"; tick volume = count of price changes, broker-specific so POCs differ across brokers; treat POC as a zone; on CFDs "real volume" may be the broker's own dealt volume. No backtest, win rate or sample size. [DEFN, FULL] — [MQL5 blog 774932](https://www.mql5.com/en/blogs/post/774932)
- Self-reported: one TradingView script reports PF 1.59 on 144 Nasdaq-100 futures trades and 1.47 on CFD tick volume; unverified. [CLAIM, SNIPPET] — [TradingView](https://in.tradingview.com/script/jItacVTJ-BTM-Volume-Profile-Volatility/)
- Mechanical spring/upthrust and 80%-rule results from the first pass still the only tests.

### Inferences
- A bar-range-spread profile (volume allocated across the bar's range) is [BARS]+[TICKVOL]; a time-at-price (TPO) count is [BARS] only. No test compares them to exchange profiles.

### Gaps
- No test of value-area/POC rules with tick volume or TPO on forex, gold or indices; no Wyckoff test other than the gold spring/UT result.

## Updated overall Gaps list (replaces first-pass gap priorities)
1. Unfilled: tested open-type and early day-type prediction; 80% rule on CFDs; IB-multiple extension frequencies.
2. Unfilled: ER / Hurst / autocorrelation / ATR-change regimes separating trend vs mean-reversion payoffs with OOS and costs; distance-from-MA mean reversion.
3. Unfilled: after-cost test of HTF alignment on FX/gold/indices vs unfiltered baseline (only the US_TECH100 EMA200 result, null).
4. Unfilled: squeeze/NR4/NR7 tests with controls on FX/indices/gold.
5. Unfilled: Asian-range sweep vs continuation frequencies on EURUSD/GBPUSD/indices with sample; "73%" study.
6. Unfilled: outcomes by grade/confluence with real data; prop-firm playbook criteria.
7. Unread (blocked): Zarattini et al. 2024 full text, Gao et al. full text, Oxford Strat pages, TradingView scripts, Grimes/Dalton/Brooks/Raschke primary texts.
8. Cross-cutting lessons from the full texts: swap can exceed gross edge on multi-day CFD holds (27-market trend test); spread varies with volatility and time (49,000-variant scan); random-entry / random-direction / shifted-control baselines are the right comparator (several posts); time-of-day produced the only consistent filter effect in the tests read.

---

## Second pass, part 2 (after hosts resolved; FULL = fetched page/PDF text, SNIPPET = search summary)

### Corrections to earlier notes (full text contradicts or sharpens)
- Zarattini, Barbon, Aziz, SSRN 4729284 (FULL, PDF read via pdftotext): first pass reported only the headline (top-20 Stocks-in-Play, Sharpe 2.81, 1,637% total 2016-2023, 41.6% IRR). The full text adds the negative baseline: the plain 5-minute ORB on ALL US stocks (same rules) returned only 29% total, 3.2% IRR, vol 6.6%, Sharpe 0.48, hit ratio 41.4%, MDD 13% (S&P 500: 198%, Sharpe 0.78). Rules: stop order at the high/low of the first 5-min candle in the candle's direction (no order on a doji); stop loss 10% of ATR from entry; exit at 16:00 ET; position sized to lose 1% at stop, max leverage 4x; commission $0.0035/share only (no spread or slippage modelled). Relative-volume split: average PnL -0.02R when RelVol < 100%, +0.08R when > 100%, +0.38R when > 3,000%. Stocks-in-play filter = RelVol >= 100% in the opening range, top 20 by RelVol. Other opening-range lengths with the same filter: 15-min Sharpe 1.43 (272% total), 30-min 0.21 (21%), 60-min 0.40 (39%); COMBO 1.99 (234%). So the edge is a 5-minute, high-relative-volume, US-stock result; the unfiltered rule is weak. Relative volume is not available on the user's CFD feed. [TESTED, FULL]  — [SFI paper PDF](https://alexandria.unisg.ch/server/api/core/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/content) (abstract also at [IDEAS](https://ideas.repec.org/p/chf/rpseri/rp2498.html))
- First pass quoted the 2024 paper as "after transaction costs"; correct: commission only, as above. The earlier 2023 paper's "no spread/slippage" statement came from the MQL5 replication (second-pass part 1).

### P1 additions: initial balance on NQ, opening range tools
- NQ IB statistics (TradingView script, 1,814 NQ 1-min sessions Jun 2019 - Oct 2026, 1,748 breaks; IB = 09:30-10:30 NY; small IB < 0.58x and medium < 0.81x of the 20-day average range): conditional on where price sits in the IB at 10:30, the nearer edge breaks first: upper half: IBH first 77%, IBL first 20%, no break 3%; lower half: IBL first 74%, IBH first 21%, no break 5%. No break is ~1% for small IBs vs 5-9% for large; both sides broken 31-33% for small IBs vs 12-13% for large. 1x IB extension above IBH reached by 27% of small-IB sessions and 9% of large-IB sessions; return to the IB mid after an IBH break: small 56%, medium 48%, large 36%. 80% of breaks never pulled back past a P80 "heat" level before their extreme; breaks that never touched the heat level closed beyond the broken edge 87% of the time, after a touch 18-33%. Author revised one fade statistic from 27-31% to 14-16% after changing the denominator, and notes extensions since Feb 2025 are 10-15% smaller than full-history. Descriptive, author-run, fixed offline numbers, no costs, no trading rule tested. [TESTED (descriptive), FULL] — [NQ IB Odds](https://www.tradingview.com/script/SCdiy4ty-NQ-IB-Odds/)
- IB Break Statistics (TradingView): IB window default 09:30-10:30 NY; classes no break / single / double break; IB-size buckets narrow < 0.3%, normal 0.3-0.7%, wide 0.7-1.0%, very wide > 1.0% of mid price; retrace buckets <= 10%, 11-25%, 26-50%, > 50% of IB. Tool only, no results published. [DEFN, FULL] — [IB Break Statistics](https://www.tradingview.com/script/LEEIYKzk-IB-Break-Statistics/)
- Opening Range Breakout Stats (TradingView): first break = first bar closing outside the range after the window; failed break = closes back inside within a horizon (30 min default); held break = still outside at the last close before the next window; Wilson 95% intervals; no numbers on the page. [DEFN, FULL] — [ORB Stats](https://www.tradingview.com/script/3ZBIT3su/)
- Day-type/opening-type frequencies and early prediction: still not found in any source (gap unchanged). Open-type definitions remain education/vendor-level [DEFN, SNIPPET].

### P2 additions: pre-registered tests of common technical premises (arXiv 2612.02302, FULL abstract + HTML, Dec 2026, single author)
- Data: 12 US names/ETFs (SPY, QQQ, IWM, NVDA, AAPL, MSFT, AMZN, GOOGL, META, TSLA, AVGO, IBIT), daily, Apr 2019 - Aug 2026, split discovery/validation/holdout; rule grid on 8 ETFs; HMM on SPY daily and BTC/USD hourly. Costs assumed 5 bps per trade daily rules; HMM 3 bps/side SPY, 15 bps/side BTC. Nine gates (min trades, breadth, concentration, positive net mean, positive in both halves, positive after removing best session, positive at doubled cost, >= 40% symbols profitable, etc.). One frozen rule per premise, no parameter search. Validation/holdout left unread for some tests.
- Squeeze (low Bollinger bandwidth precedes expansion): tested as a magnitude claim; lowest bandwidth decile mean absolute next-session move 67.15 bps (n = 1,225) vs 138.20 bps for other sessions: refuted, opposite direction. [TESTED, daily US equities/ETFs]
- Oscillators (discovery net bps): RSI-2 < 10 long +29.48 per trade but +14.34 per session; RSI-14 < 30 long +37.77 per trade but -6.91 per session; RSI-14 > 70 short -16.41 per session; RSI-2 > 90 short -7.67 per session; always-long baseline +0.69 bps/session; none of eight oscillator claims passed discovery.
- Channel breakouts: upside breakout long -12.59 bps/session; downside breakout short -42.49; with ADX >= 20: -13.59 and -52.34; band-reversion control +2.22 per trade but -7.36 per session; both breakout sides lost (read as reversion). So "ADX >= 20 makes breakout work" was not supported.
- HMM regime trading system: rejected on both assets (SPY 2023-2026: full system never traded; regime with fixed cap +24.3% Sharpe 1.01 vs buy and hold +100.6% Sharpe 1.34; BTC hourly: -1.2%, Sharpe -1.92 vs buy and hold +33.4%).
- Overall conclusion in the abstract: "Nothing is supported"; drawn-construct premises underperformed simply being long in validation. — [arXiv 2612.02302](https://arxiv.org/html/2612.02302)
- Squeeze, long history (CXO Advisory summary of a 14-index study, daily data from each index start (1885-1971) to Mar 2014): rule = buy above upper Bollinger (20, 2 sd) / sell below lower, squeeze variant only when bandwidth is at a six-month minimum. Average daily buy-minus-sell spread 0.29% vs market 0.03%; pre-1983 0.45%; 1983-2001 0.30% (not for US indexes); after 2001 0.00% (only two indexes significant); squeeze variant after 2001 -0.07% spread. Authors attribute the decay to market adaptation, with data snooping also possible; 1% one-way friction assumed. [TESTED, FULL (summary page)] — [CXO Advisory](https://www.cxoadvisory.com/big-ideas/when-bollinger-bands-snapped/). A second CXO summary (SPY 1993-2010, Bollinger-within-Keltner breakouts) says breakout direction explains about 1% of subsequent trend variation [TESTED, SNIPPET] — [CXO](https://www.cxoadvisory.com/volatility-effects/testing-a-complex-breakout-indicator/)
- FX technical rules (SNIPPET, secondary summaries): simple MA/filter rules profitable until early 1990s and mostly unprofitable since (Neely-Weller 2011 review as summarised); Hsu, Taylor, Wang (2016): 21,195 rules, 30 currencies, developed-market predictability gone by 1996, emerging currencies modest OOS. Chinese index futures high-frequency rules: significant before costs, eliminated after costs. [TESTED, SNIPPET] — [CXO FX adaptation](https://www.cxoadvisory.com/technical-trading/foreign-exchange-market-adaptation-to-technical-trading/), [arXiv 1710.07470](https://arxiv.org/html/1710.07470), [NBER w3818](https://www.nber.org/system/files/working_papers/w3818/w3818.pdf)
- Intraday momentum vs reversal conditional on volatility (SNIPPET): momentum (first session predicts last) stronger on high-volume/high-volatility days in Chinese index and commodity futures; China crude oil futures show intraday reversal instead, concentrated in high volume, high volatility and low liquidity periods. [TESTED, SNIPPET] — [IDEAS finlet v35](https://ideas.repec.org/a/eee/finlet/v35y2020ics1544612319304337.html), [IDEAS ecmode v96](https://ideas.repec.org/a/eee/ecmode/v96y2021icp209-219.html)
- NY Fed staff report 917 ("The Overnight Drift"), not read: on S&P futures, overnight reversals with VIX-futures returns as a volatility control. [SNIPPET] — [NY Fed SR917](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf)

### P4 additions
Evidence found this pass is negative on daily equities/ETFs (squeeze precedes smaller, not larger, moves) and shows decay on long index history; nothing on FX/gold/indices CFDs beyond the MQL5 candle-pattern controls in part 1.

### P5 additions: Asia range then London/New York, measured
- Gold, TradingView "Gold Asia Range Break Stats": Asia window 00:00-08:00 London time (01:00-09:00 Paris), break detection window 09:00-14:30 Paris on 5-minute closes; XAUUSD spot Jan 2023 - Aug 2026, 571 morning breaks. Closed back inside within 30 min: 63%; back inside before the US window: 81%; back inside at day close: 48%; control "phantom" level (range edge shifted out by half the range width): 49%; a first break during the US window closed back inside by day close: 43%. Author's reading: quick re-entry also happens at nearby phantom levels, so Asia range is not special. The "73%" study is referenced but its method/figure is not on the page; the page's own day-close figure is 48%, so the 73% claim remains unverified. Wilson 95% intervals exist in the indicator but values not listed. [TESTED, vendor-free community script, FULL] — [Gold Asia Range Break Stats](https://www.tradingview.com/script/zwpT3ERq-Gold-Asia-Range-Break-Stats/)
- "Session Odds" script (UTC: Asia 00:00-06:00, London 07:00-10:00, NY 13:00-16:00, day end 21:00; "taken" = price trades through the level): EURUSD 30m, 483 days: Asian high taken by day end 72%, low 73%, both 48%; when London took only one side, the day closed back inside the Asian range 22% and the other side was also taken 40%. Pooled over about three years of hourly data on seven FX majors plus NQ, ES and gold futures: Asian high or low taken on 70-74% of days; a London break of one side ended back inside the Asian range 21-26%. Author-run, unverified, per-market counts not given. [TESTED, FULL] — [Nambou Session Odds](https://www.tradingview.com/script/OcdVYhb5/)
- Conflict to flag: the first-pass 18-year gold test (MQL5 post 778873) found the day closed back inside the Asian range on 46% of days with a London break (NY time, close at 16:00), versus 21-26% here and 48% (day close, 5-min closes, morning breaks) on the TradingView gold page; definitions (session times, close time, bar size, instrument, period) differ, so the numbers are not comparable. Resolving these needs a fixed definition and our own data.
- "Asian Range Breakout, London Reversal & Fill Rate [DNA]" (TradingView): definitions only (first close beyond Asian high/low in London = breakout; continuation = target one range-width beyond breakout close hit before the opposite invalidation; bar touching both counts as reversal; expired cases excluded from rate); no results shown. [DEFN, FULL] — [DNA indicator](https://www.tradingview.com/script/1l9Qkqae/)
- AMD / ICT model on NQ futures (arXiv 2610.35887, FULL abstract; Databento 15-min OHLCV, Jan 2022 - Jul 2026; 484 manipulation-signal days; chi-square with Benjamini-Hochberg correction): "manipulation" signal (false break of the Asian range in London) fires on about 44% of days; about 57% of valid signals reach full target before the 09:40 NY entry window; signal correct 62-71% when it agrees with the daily trend and 25-30% when it opposes it; stable across breach threshold 5-20 NQ points, Asia range filter percentile and stop buffer; conclusion: no directional information beyond the daily trend regime; no transaction costs reported, so net profitability not addressed. [TESTED, abstract only, FULL abstract] — [arXiv 2610.35887](https://arxiv.org/abs/2610.35887)

### P6 additions
- No additional outcome-by-grade data with audit trail found; only the journaling-vendor illustrative tables recorded earlier. The AMD paper is relevant indirectly: a signal's "accuracy" depended on agreement with the daily trend regime (62-71% vs 25-30%), the closest published example of a context filter changing outcomes (index futures, no costs). [TESTED, abstract]

### P3 additions
- No new full-text HTF-alignment test found beyond the US_TECH100 EMA200 null result and the AMD "agrees with daily trend" result above. Note the ambiguity: the daily trend definition in the AMD paper is not stated in the abstract.

## Final updated Gaps list (supersedes earlier second-pass gaps)
1. Day-type / open-type prediction: no tested frequencies conditional on open type or early IB state for forex, gold or CFD indices. Only NQ IB descriptive statistics (above) and cash-session-only ORB replications exist.
2. Regime separators (efficiency ratio, Hurst, autocorrelation, ATR change, distance from long MA) that predict whether continuation or mean reversion pays: no positive out-of-sample result found; documented nulls: ADX 25 (weak), ATR-percentile/ADX regime and EMA200 filter on US_TECH100, Hurst on NQ M1, ADX>=20 breakout filter on US equities.
3. Multi-timeframe alignment: no after-cost test on FX/gold/indices with a baseline showing improvement; definition of HTF trend untested beyond EMA50/EMA200 comparisons.
4. Squeeze/NR4/NR7/inside day: negative or decayed on daily equities/indices; nothing positive on FX/gold CFDs; NR7 futures result still SNIPPET.
5. Asia range behaviour: figures exist but definitions conflict (46% vs 48% vs 21-26% back inside); the "73% fail" study not located; no GBPUSD/EURUSD sweep-then-reverse study with a control found beyond a 483-day EURUSD script.
6. Grading: no audited outcomes by grade/confluence; no prop-firm playbook criteria.
7. Still unread: Grimes, Dalton, Brooks, Raschke, Minervini, Wyckoff primary texts; Gao et al. full text; Oxford Strat; NY Fed SR917; FX technical-rule papers in full; papers.ssrn.com returns 403.
8. Cross-cutting from full texts: costs dominate (swap on multi-day holds; spread varies with volatility; commission-only ORB results); control/baseline designs (random direction, shifted levels, phantom levels, random entries) repeatedly erase apparent edges; time-of-day and relative volume are the only context variables with positive evidence, and relative volume is unavailable on the user's feed.
