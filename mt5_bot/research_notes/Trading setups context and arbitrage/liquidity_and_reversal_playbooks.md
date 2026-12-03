# Liquidity / SMC / ICT playbooks, stop-hunt and reversal models, and independent evidence

READ THIS FIRST (provenance and limits of this note)
- Access: WebFetch was blocked for every host tried (newyorkfed.org, tradingview.com, blog.roboforex.com: DNS/network policy; these hosts would need allowing in the session network settings). Every cited finding below therefore comes from WEB SEARCH RESULT SUMMARIES ONLY. No full text and no abstract was read directly by me. Per source: Osler papers = search summary of abstracts; TradingView placebo script = search summary; StatOasis/FXNX/Backtrex = search summary of vendor/blog pages; Brooks, Sperandeo, Raschke/Connors = search summary of secondary pages. None was read in full.
- Items marked [BG] are from my background knowledge, NOT verified in this session; treat as unverified descriptions of what is commonly taught and re-check before coding.
- Tagging: (a) = tested result with figures; (b) = claim without figures / description of a teaching. Never treat (b) as evidence.
- Not done: no ICT primary material (YouTube mentorship transcripts) was read. Exact "as taught" numbers below are from third-party vendor/education pages and vary between them.
- Hard finding for the rule-writer: no peer-reviewed test of SMC/ICT concepts (order block, FVG, MSS, kill zones, silver bullet) was found. The only quantitative tests found are self-published (TradingView placebo scripts, blogs), unreplicated, and I could not verify their methods.

## 1. Core concepts and precise definitions as taught (liquidity pools, sweep, displacement, MSS/CHoCH/BOS, FVG, OB, breaker, mitigation, premium/discount, OTE, PO3, kill zones, silver bullet, Judas swing, bias, draw on liquidity)

### Takeaway
Definitions are not standardised: sources agree on the broad shape (OTE 62-79%, 50% equilibrium, 3 kill-zone windows in New York time) but differ on edges and many terms (OB, displacement, MSS) are described qualitatively. A programmer must pick and freeze one operational definition per term and log it as a variant.

### Cited Findings
- (b) Premium/discount: dealing range drawn swing low to swing high; 50% = equilibrium/midpoint; above = premium (sell zone), below = discount (buy zone). Sources describe this as a coarse filter. — [LuxAlgo premium/discount](https://www.luxalgo.com/library/concept/premium-and-discount.md), [LuxAlgo OTE](https://www.luxalgo.com/library/concept/optimal-trade-entry/) (vendor; search summary only)
- (b) OTE: retracement of an impulse leg between 61.8% (some say 62%) and 79%; 70.5% midpoint often marked as "sweet spot" (one source: 70.5% derived as midpoint of 62% and 79%). Several sources say OTE is a confluence tool, not a standalone entry. Bullish OTE sits in discount, bearish in premium. — [Audacity Capital](https://audacity.capital/trading-guides/optimal-trade-entry/), [FXNX OTE](https://fxnx.com/en/blog/ict-optimal-trade-entry-mastering-time-price-matrix), [TradingStrategyGuides](https://tradingstrategyguides.com/understanding-ict-optimal-trade-entry-ote/) (education/vendor pages; none is ICT's own material)
- (b) Kill zones (New York time, DST-adjusted): Asian about 20:00-00:00 (some sources 20:00-22:00), London 02:00-05:00, New York 07:00-10:00 (index-futures variants 08:30-11:00). Asian range is used to define the range to be swept. Advice to set charts to New York time so windows follow DST. One source states that many sessions run one direction with no false move. — [LuxAlgo killzones](https://www.luxalgo.com/library/concept/killzones.md), [El Trader Financiado](https://www.eltraderfinanciado.com/en/blog/ict-killzones), [TradingView killzone guide](https://my.tradingview.com/chart/US100/b1vcISfb-Ultimate-Guide-to-Master-ICT-Killzones)
- (b) Silver Bullet windows (New York time): usually 03:00-04:00, 10:00-11:00 and 14:00-15:00; one guide adds London 04:00-05:00. NY AM = 14:00-15:00 UTC in EDT, 15:00-16:00 UTC in EST. Model as described by indicators: sweep of the pre-window range, then a fair value gap in the opposite direction. One aggregator says explicitly that no authoritative document fixes the schedule and lists vary. The 10:00 hour coincides with US data releases. — [TradingView ICT Kill Zones/Silver Bullet](https://www.tradingview.com/script/znrCwqhe/), [TradingFinder Silver Bullet](https://br.tradingview.com/script/yjZlKGfb-Silver-Bullet-ICT-Strategy-TradingFinder-10-11-AM-NY-Time-FVG), [El Trader Financiado](https://www.eltraderfinanciado.com/en/blog/ict-killzones)
- (b) Power of Three: Accumulate (Asian) -> Manipulate (Judas swing = false move early in London that sweeps Asia range liquidity) -> Distribute (true move). — [El Trader Financiado](https://www.eltraderfinanciado.com/en/blog/ict-killzones), [TradingView killzone guides](https://my.tradingview.com/chart/US100/b1vcISfb-Ultimate-Guide-to-Master-ICT-Killzones)
- (b) Liquidity pools used by ICT-style scripts: previous day high/low, previous week high/low, swing points, 20-bar extremes; signals tied to higher-timeframe trend. — [ICT HTF Liquidity Reversal script](https://www.tradingview.com/script/8PUtKf8P/)
- (b) Order block commonly defined as the last opposite-colour candle before a move that breaks structure; thus knowable only after the break (look-ahead hazard in backtests). Some rule sets require sweep before OB, FVG after it (displacement), plus kill-zone timing; others require the FVG to overlap the OB. — [Order Block statistics script](https://www.tradingview.com/script/yFmy3VBi-Order-Block-OB-Statistics-Real-Win-Rate-vs-Random-Levels/), [Backtrex OB+FVG](https://backtrex.com/en/blog/order-block-fair-value-gap-smc-confluence)
- [BG] FVG: three-candle pattern; bullish FVG exists when high of candle 1 < low of candle 3 (gap zone = [high1, low3]), bearish mirror. Displacement = strong impulsive candle(s) leaving an FVG, with body size vs recent bars (no fixed number in my memory). MSS/CHoCH = close beyond the most recent opposite swing point after a sweep; BOS = break of swing in trend direction. Breaker = failed OB (price trades through it then retests from the other side). Mitigation = price returning to an OB/FVG. Draw on liquidity = the next pool price is "seeking". Daily bias rules (e.g., previous day high/low taken, closing relative to previous candle range) vary by teacher. None verified here.

### Inferences
- Computable from OHLC bars: PDH/PDL/PWH/PWL, session highs/lows (needs broker server-time to NY-time mapping incl. DST), swing points, sweep (wick beyond level, close back inside), 3-bar FVG, 50% and 62-79% levels, OB (last opposite candle) once a rule for "break" is fixed. Tick volume is not needed by any of these as taught.
- Not reducible without arbitrary choices: "displacement" (needs a threshold, e.g. body in ATR multiples), swing-point definition (fractal length), which dealing range to use, "daily bias", "draw on liquidity", "high-quality OB". Flag all as vague; every threshold chosen = a logged variant counting toward N.
- Indices/CFD session times: kill-zone logic assumes the underlying trades in NY hours; for forex CFDs the MT5 server time offset must be converted to NY time per bar with DST rules (US and EU DST dates differ for a few weeks).

### Gaps
- No ICT primary text read; exact ICT wording and numbers (e.g., his OB definition, "displacement", daily-bias checklists, whether kill zones use NY or "NY local" times) unverified.
- Which of the many OTE/kill-zone variants ICT himself uses was not resolved.

## 2. Complete named entry models (context, trigger, confirmation, stop, target, invalidation)

### Takeaway
Publicly described models share one skeleton: HTF bias/context -> sweep of a liquidity pool -> displacement + MSS -> retrace into FVG/OB/OTE -> entry. Stops and targets are described loosely; I found no primary specification with exact numbers, so each model below is a sketch to be frozen by the rule-writer.

### Cited Findings
- (b) Silver Bullet (as implemented in indicators): in a fixed window (e.g., 10:00-11:00 NY), wait for sweep of the pre-window range (liquidity), then an FVG in the opposite direction; enter on the FVG. — [TradingFinder script](https://br.tradingview.com/script/yjZlKGfb-Silver-Bullet-ICT-Strategy-TradingFinder-10-11-AM-NY-Time-FVG), [TradingView guide](https://pl.tradingview.com/chart/EURUSD/jOkVQBxm-What-Is-the-ICT-Silver-Bullet-Strategy-and-How-Does-It-Work). Stop/target not stated in the summaries I saw.
- (b) "Sweep & Reverse" liquidity-sweep script (a community implementation, not ICT): long when a bar pierces a swing low and closes back inside; short mirrored; stop just beyond the sweep wick; target by fixed reward:risk; optional rejection-wick and next-bar confirmation filters. Author warns that high win rate on few trades is not meaningful, that sweeps often continue in strong trends, and that results are sensitive to pivot length, stop distance and filters. — [Sweep & Reverse](https://in.tradingview.com/script/GoeqO1ev-Sweep-Reverse-Liquidity-Sweep-Reversal-Strategy/)
- (b) Independent education piece: a sweep alone does not imply reversal; need rejection vs acceptance afterward. — [TradingView idea](https://www.tradingview.com/chart/ETHUSDT.P/b318aIWW-A-Liquidity-Sweep-Doesn-t-Mean-Reversal-Here-s-Why/)
- (b) Judas-swing/PO3 model: Asia range defines liquidity; false move at London open sweeps one side; trade the opposite direction toward the other side / HTF draw. — [El Trader Financiado](https://www.eltraderfinanciado.com/en/blog/ict-killzones)
- (b) OB+FVG confluence entry: OB preceded by sweep and followed by displacement leaving an FVG; vendor claims "above 60% win rate on specific assets" for filtered FVG strategies (Edgeful, cited via Backtrex; no sample, costs or method seen). — [Backtrex](https://backtrex.com/en/blog/order-block-fair-value-gap-smc-confluence)
- [BG] Typical model sequences (unverified): HTF bias (D1/H4) -> kill-zone -> sweep of PDH/PDL or Asia/London extreme -> M15-level MSS with displacement -> limit entry at FVG/OB/OTE 62-79% -> stop beyond sweep extreme or beyond the OB/FVG -> target opposite-side liquidity (previous high/low, session extreme) or fixed RR (commonly 2R+) -> invalid if price closes beyond the sweep extreme or MSS fails. Management (move to breakeven at 1R, partials) varies by teacher.

### Inferences
- Because M5/M1 are unavailable, ICT models designed for 1-5 minute execution must be re-specified at M15 (FVGs and sweeps are far larger relative to spread but also fewer); they are effectively different strategies from those taught and cannot inherit any teacher claim.
- All of the above can be coded from OHLC bars; the judgement parts are bias and "quality" of displacement/OB. Without them, the model reduces to: sweep-and-close-back + MSS + FVG retrace + fixed stop/target — which is testable but untested publicly.

### Gaps
- No primary-source exact stop/target/management numbers; no model with published trade-level stats and costs.
- The "2022 mentorship" model, Unicorn, and other named models not researched in this pass (time/tool budget).

## 3. What distinguishes high- from low-probability occurrences (time of day, HTF alignment, liquidity taken, news)

### Takeaway
Teachers' filters (kill-zone timing, HTF alignment, sweep before OB, avoiding news) are claims; the only supporting numerical material found is generic FX time-of-day volatility literature (volatility, not directional edge) and one blog claim that OBs matter mainly when displacement leaves an FVG.

### Cited Findings
- (b) Claimed filters: session timing (kill zones), HTF trend alignment, sweep precedes OB with FVG after; the 10:00 NY hour coincides with US releases and adds volatility "that does not make direction predictable". — [El Trader Financiado](https://www.eltraderfinanciado.com/en/blog/ict-killzones), [ICT HTF Liquidity Reversal](https://www.tradingview.com/script/8PUtKf8P/)
- (a, single unverified blog test) Blind limit orders at the candle before a BOS (no adjacent FVG required) had a 56.9% failure rate; author infers an OB gains value mainly when displacement leaves a sizable FVG. Sample, period, costs not seen. — [FXNX](https://fxnx.com/en/blog/smart-money-concepts-work-backtest-evidence) (search summary only)
- (a, academic) Intraday FX volatility is U-shaped/time-of-day dependent (Ito & Hashimoto, USDJPY and EURUSD, U-shape from 08:00 to 15:00 GMT); intraday seasonality exists in returns and volatility (Cotter & Dowd, DEM/USD inter-dealer); W-shaped return pattern around currency fixes, 1999-2018 (Krohn, Mueller, Whelan; preliminary); intraday reversals linked to dealer hedging before fixings (Bank of Canada SWP 2021-48); announcements plus time-of-day terms are needed to forecast FX volatility (Martins & Lopes 2024, AUD 5-minute). — [NBER w12413](https://www.nber.org/papers/w12413.pdf), [arXiv 1103.5664](https://arxiv.org/pdf/1103.5664), [AEA prelim](https://benny.aeaweb.org/conference/2020/preliminary/paper/2dedYfDH), [BoC SWP 2021-48](https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf), [arXiv 2411.16244](https://arxiv.org/html/2411.16244v1), [Neely & Weller review](https://files.stlouisfed.org/files/htdocs/wp/2012/2012-008.pdf). Effect sizes not captured in summaries.

### Inferences
- Kill zones are, at best, volatility windows (documented); directional reversal edge inside them is undocumented. Test with session-time as a filter vs random-time placebo.
- Fix-related reversal patterns (London 4pm fix, etc.) are the only academically supported time-specific directional effect, and are not part of ICT teaching.

### Gaps
- No quantitative test of kill zones or silver-bullet windows found. No study of news-day exclusion for SMC.

## 4. Exhaustion and reversal models outside SMC (climax bar, 2B, turtle soup, three-push/wedge, divergence)

### Takeaway
Rules exist for Turtle Soup and 2B in secondary descriptions; I found no published performance statistics for any of them in this pass, and sources disagree on details (age filter of prior extreme).

### Cited Findings
- (b) Turtle Soup / Turtle Soup Plus One, Connors & Raschke, Street Smarts (1996): fade a failed 20-day breakout. Daily version: a new 20-day high/low qualifies only if the previous 20-day extreme is at least 4 trading days old (another source says 3 days for Plus One). Retracement of at least 4 bars. Entry: stop order beyond the prior extreme (one source: buy stop 5-10 ticks above the prior 20-day low [sic as given in the summary; verify direction against the book]). Plus One = enter the next session. — [The Right Trader](https://therighttrader.com/learn/trading-strategies/turtle-soup), [StockCharts](https://articles.stockcharts.com/article/articles-rrg-2018-06-combining-relative-rotation-graphs-and-the-turtle-soup-setup/), [Technical Analysis of Stocks & Commodities](https://technical.traders.com/tradersonline/display.asp?art=2414)
- (b) Sperandeo 2B: "2" = second top, "B" = new high/low that fails; looks like a double top/bottom and trades like Turtle Soup; sources distinguish: Turtle Soup requires a one-day reversal and enters just below the prior high. I found no primary-text exact rules (stop/target/confirmation) for 2B. — [RoboForex](https://roboforex.com/blog/education/trading-like-sperandeo-1-2-3-reversal-and-2b-pattern/) (broker blog, search summary)
- (b) Al Brooks: three-push wedge, double top/bottom, head-and-shoulders and failed breakout beyond them are variants of the same behaviour; wedge at a trend extreme = reversal, mid-trend = flag; wedge-top first target = test of wedge bottom, then measured move equal to wedge height; failed breakout above a wedge top makes the short better than the wedge alone; after a failed second entry avoid a third unless it is a wedge. Course-forum posts are member discussions; stop/target text from NexusFi is not Brooks' wording. — [Brooks Trading Course forum](https://www.brookstradingcourse.com/support-forum/24-wedges/wedge-failure/), [Trading Price Action ch.5](https://www.oreilly.com/library/view/trading-price-action/9781118172308/OEBPS/9781118172308_epub_ch_05.htm), [NexusFi](https://nexusfi.com/a/strategies/wedge-reversals-price-action)
- (b) Raschke/Connors Turtle Soup in ICT dress: a GitHub study-notes page describes an optimised ICT Turtle Soup backtest on EURUSD daily with in/out-of-sample split; result figures not visible in summary. — [study notes](https://tamaraabu4-cell.github.io/quant-study-notes/projects/turtle-soup.html)
- Pineify states its daily-close Turtle Soup spec is custom and untested. — [Pineify](https://pineify.app/tradingview/strategies/turtle-soup)

### Inferences
- Turtle Soup (20-bar extreme, close back inside, N-bar age filter) is the cleanest fully mechanical relative of the "sweep" and is calculable from OHLC. SMC "sweep of equal highs/PDH" is the same idea with different reference levels; evidence for one is not evidence for the other.
- Climax-bar and divergence rules were not found as exact published rules in this pass.

### Gaps
- Climax bar then break; divergence plus structure break: no source consulted. Sperandeo exact 2B rules (book "Trader Vic") not read. No performance statistics for Turtle Soup, 2B, Brooks wedges.

## 5. Independent quantitative tests and academic work

### Takeaway
Strongest evidence is academic and supports only the existence of order clustering at round numbers and the usefulness of levels in FX (1996-2000 data, dealer-bank data). Independent tests of SMC concepts, where found, are null or weak; vendor tests claim edge without disclosed methods.

### Cited Findings
- (a) Osler (2003, J. Finance 58(5):1791-1819): about 9,700 stop-loss and take-profit orders at a large dealing bank, 1 Sep 1999 - 11 Apr 2000. Take-profit orders cluster especially strongly at round numbers; stop-loss orders cluster just beyond round numbers. Offered as explanation for (i) reversals at support/resistance, (ii) trend acceleration after levels break. — [RePEc/IDEAS](https://ideas.repec.org/a/bla/jfinan/v58y2003i5p1791-1819.html), [NY Fed SR125](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf) (search summary)
- (a) Osler, Stop-loss orders and price cascades (NY Fed SR150): trends are unusually rapid when rates reach levels where stop-loss orders are documented to cluster; stop-loss responses larger and longer-lasting than take-profit responses; executed stop-loss sells cluster just below round numbers, stop-loss buys just above. Author says stops are not the only or primary cause. Same dealing-bank data 1999-2000. — [NY Fed SR150](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf), [Osler draft](https://icmaif.soc.uoc.gr/Year/8conf/docs/Osler-Price%20Cascades-03-03.doc)
- (a) Osler (2000, NY Fed Economic Policy Review 6(2)): support/resistance levels published by six FX firms in 1996-98 "help predict intraday trend interruptions"; predictive power varies by pair and firm; better for USDJPY and GBPUSD than USDDEM; persists at least five business days after publication. No hit rates or costs captured; it tests trend interruption, not profitability. — [NY Fed EPR](https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html), [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=888805)
- (a, self-published) TradingView "Order Block (OB) Statistics: Real Win Rate vs Random Levels": control zones matched on height, direction, distance, at bars with no OB event. Combined "real minus placebo" estimates slightly below zero with interval including zero; author notes this does not prove all OB concepts fail. Instruments/period/N not captured. — [script](https://www.tradingview.com/script/yFmy3VBi-Order-Block-OB-Statistics-Real-Win-Rate-vs-Random-Levels/). A companion FVG placebo-control script also exists (results not seen). — [FVG placebo](https://de.tradingview.com/script/Kbq3WncE-Fair-Value-Gap-FVG-Statistics-with-Placebo-Control/)
- (a, unverified blog) 40 ES sessions: gaps revisited same session 82% of the time, same as random zones of same size/distance (82%); revisited OBs held 82% vs 78% for control zones. N=40 sessions is tiny. — [Algostorm](https://algostorm.com/ict-smc-key-concepts/) (search summary; attribution of this figure to that page is from a search synthesis, treat as unverified)
- (a, unverified blog) StatOasis daily-bar test of four core ICT entries: order block best, +0.12% over 5 days, 736 events, t-stat 1.22 (not significant); author concluded FVG managed a majority on two of four criteria and every other family fell short on at least two. A follow-up search could not locate this page, so I cannot confirm the figures. — [StatOasis](https://statoasis.com/overfit/research/ict-backtest-what-survives)
- (b) Vendor claims: BTC SMC script 90 trades over 5 years (promotional); broker page claiming 60.4% on EURUSD M5 silver bullet (unverified; costs unknown); "forward test trails backtest 15-25%" anecdote; "500 trades minimum" is a vendor opinion. — [TradingView SMC Pro BTC](https://cn.tradingview.com/scripts/bitcoinprice/), [Backtrex liquidity sweep](https://backtrex.com/en/blog/liquidity-sweep-strategy-backtest-results)
- Method warnings: OB defined after the break is look-ahead if used at the OB bar; raw hit rates need matched placebo controls, sample size, out-of-sample data and multiple-testing correction. — [OB statistics script](https://www.tradingview.com/script/yFmy3VBi-Order-Block-OB-Statistics-Real-Win-Rate-vs-Random-Levels/)

### Inferences
- Osler's data are dealer-bank orders from 1996-2000, pre-dating retail CFD structure and modern algorithmic market-making; transfer to MT5 CFD feeds (broker-specific prices) is unproven. Round-number clustering suggests round numbers (00/50 levels) as a testable level class, with stops just beyond them; the stop-cascade finding suggests continuation after a clean break may be as plausible as reversal, which contradicts naive "sweep = reversal".
- The placebo design (matched random zones) should be adopted in the project's tests; that fits the project rules (N counted, test/vault judge only).

### Gaps
- No peer-reviewed test of SMC, kill zones, FVG, OB or liquidity sweep found. No test of "equal highs/lows" or PDH/PDL sweeps with costs and N. Osler numerical results (hit rates, effect sizes) not captured. Not searched: Neely/Weller/Dittmar technical-trading FX papers, Kavajecz/Odders-White support-resistance in equities, Bulkowski-type statistics for failed breakouts, round-number papers in equities/crypto (Mitchell, Bhattacharya, Donaldson & Kim).

## 6. Criticisms and what remains real

### Takeaway
Skeptic evidence found is thin but consistent: displayed OB/FVG zones perform like random zones in controlled tests, and the "smart money" narrative is untested. Documented and real: order clustering at round numbers, stop orders just beyond them, and time-of-day volatility.

### Cited Findings
- (a) Placebo and revisit tests above show no clear advantage over random zones (self-published; see section 5). — [OB statistics script](https://www.tradingview.com/script/yFmy3VBi-Order-Block-OB-Statistics-Real-Win-Rate-vs-Random-Levels/), [Algostorm](https://algostorm.com/ict-smc-key-concepts/)
- (b) Look-ahead criticism: OB and swing-based structure labels repaint or are known only in hindsight, inflating screenshots and some backtests. — [OB statistics script](https://www.tradingview.com/script/yFmy3VBi-Order-Block-OB-Statistics-Real-Win-Rate-vs-Random-Levels/)
- (b) Vendor pages themselves concede no FVG fills with certainty, sweeps often continue in strong trends, and concepts are a vocabulary until rules are written down. — [Backtrex FVG](https://backtrex.com/en/blog/fair-value-gap-trading-strategy), [ForexTester](https://forextester.com/blog/ict-smc-backtesting-one-repeatable-setup/), [Sweep & Reverse](https://in.tradingview.com/script/GoeqO1ev-Sweep-Reverse-Liquidity-Sweep-Reversal-Strategy/)
- (a, academic) What is documented as real: stop-loss/take-profit clustering around round numbers; stop cascades; time-of-day volatility. — Osler sources above.

### Inferences
- Reasonable null for the project: SMC zones = ordinary support/resistance levels; the testable residual is (i) level types with documented clustering (round numbers, prior extremes), (ii) time windows, (iii) sweep-and-close-back as a Turtle-Soup-like event. Each should be tested against matched random levels and random times.
- No skeptical quant-trader essays by named authors were found in this pass; criticisms above are mostly from blog authors of placebo tests.

### Gaps
- Named sceptical essays (e.g., from quant bloggers/forums such as Elite Trader, Quantocracy) not located; academic work on "stop hunting" by brokers (a retail-CFD-specific risk) not searched.

## Second pass

STATUS: NOT COMPLETED. The coordinator said arxiv.org, www.nber.org, ideas.repec.org, papers.ssrn.com, www.newyorkfed.org, www.tradingview.com and others were open. In this session they still fail DNS resolution (getaddrinfo ENOTFOUND). Fetches tried and failed: www.newyorkfed.org (sr150.pdf, sr125.pdf, the 2000 Economic Policy Review page), www.tradingview.com (OB and FVG placebo scripts), ideas.repec.org, arxiv.org, faculty.georgetown.edu. I stopped after these, as the tool error instructs. No primary source was read in the second pass; every entry below is a search summary only. The first-pass gaps remain open, and no first-pass figure could be checked against full text.

### New search-summary findings (not full text)
- (a, search summary) Osler, price cascades (NY Fed SR150; later J. Int. Money and Finance 24(2), 2005, pp. 219-241): trends are unusually rapid when rates reach levels where stop-loss orders are documented to cluster. Responses to stop-loss orders are larger and last longer than responses to take-profit orders. Most results are significant over hours, not over days. High-frequency (minute-by-minute) rate data. I could NOT find pip magnitudes, durations in minutes, or whether a reversal follows. Those are the figures the coordinator asked for and they remain unknown. Sources: [SSRN 920687](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=920687), [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0261560604001147), [NY Fed SR150](https://www.newyorkfed.org/research/staff_reports/sr150.html).
- (a, search summary) Neely and Weller (St. Louis Fed WP 2011-021 and earlier): simple technical rules on dollar exchange rates gave 15 years of positive risk-adjusted returns in the 1970s-80s, then the returns were extinguished. Profits of particular rules decline as more traders learn them. Levich and Thomas found rule profits declined in 1986-1990. Hsu and Taylor tested over 21,000 rules; conclusions not seen. More complex, less-studied rules have produced results (details cut off). Sources: [StL Fed 2011-021](https://files.stlouisfed.org/files/htdocs/wp/2011/2011-021.pdf), [StL Fed 2006-046](https://files.stlouisfed.org/files/htdocs/wp/2006/2006-046.pdf). Relevance: classic simple FX rules decayed, so published rules (Turtle Soup, 2B) should not be assumed to still work.
- (a, search summary) The TradingView OB placebo script reports real-minus-placebo slightly below zero with an interval including zero (as in section 5). The FVG placebo script's results were not seen.

### Memory items [BG] not replaced by sourced ones
The FVG, displacement, MSS/CHoCH/BOS and breaker definitions and the typical model sequence in sections 1-2 are still unsourced.

### Updated Gaps list (all still open)
1. Osler SR150: size in pips, duration and any later reversal after a stop cluster is hit. Also order counts and clustering percentages in SR125 and the 2000 EPR hit rates.
2. Any later replication of Osler on newer data.
3. Method, sample and results of the TradingView/MQL5 placebo and statistics scripts (OB and FVG), and kill-zone or silver-bullet tests.
4. Entry models with stop, target and management from sources, and where versions disagree.
5. Exact rules and statistics for Turtle Soup, Plus One, 2B, wedges, climax bar and divergence.
6. Hsu-Taylor and other Neely/Weller conclusions, and the sceptical quantitative analyses.

To finish: allow the hosts above in the session's network settings (they currently do not resolve) and re-run the fetches, starting with the NY Fed SR150 and SR125 PDFs.
