# Trade management (pyramiding, stops, exits, hedging, sizing) and signal combination: evidence notes

Coverage warning: this is a partial pass. About 19 tool calls were used. Most sources were read only as web-search summaries (S), not full text. Fetches failed for studylib.net, dspace.mit.edu and www.cxoadvisory.com (hosts not in the session's allowed network domains). They would need to be allowed to read the Turtle rules document, the Kaminski-Lo PDF and the CXO summaries in full. Source reading status is given per bullet: F = full page text fetched (processed by a summariser model), S = search-result summary only. Nothing here is from my own testing, and no code or market data was run.

## Pyramiding: exact Turtle rules, other traders' adds, and evidence with/without pyramiding

### Takeaway
The Turtle rule set is recoverable in programmable form from one secondary source (an MQL5 article). That article itself contains an internal conflict on the add-on step (N/2 vs N). I found no tested figures comparing pyramiding on/off and no sourced rules for Livermore, Darvas, Minervini or Raschke in this pass.

### Cited Findings
- Turtle N: "20-day exponential average of True Range, computed using Wilder's smoothing"; recursion Current N = (Previous N x 19 + Current TR)/20; seeded with the simple average of the first 20 TRs. (F, secondary reconstruction, not the original document) — [MQL5 article "Original Turtle Trading Rules"](https://www.mql5.com/en/articles/23448)
- Unit size: risk 1% of equity per unit with the stop at 2N. The article's text formula is (Equity x 0.01)/N_dollars, but its code divides by (N_dollars x 2.0), consistent with a 2N stop. The article's own text and code therefore disagree by a factor of 2. (F) — [MQL5 article](https://www.mql5.com/en/articles/23448)
- System 1 entry: break of the highest high (lowest low) of the previous 20 bars. System 1 exit: close beyond the 10-bar opposite extreme. System 2 entry: 55-bar breakout; exit: 20-bar opposite extreme. System 2 has no skip rule. (F) — [MQL5 article](https://www.mql5.com/en/articles/23448)
- System 1 skip rule: skip the breakout if the previous System 1 breakout in the same direction was profitable; only losing breakouts reset permission. (F) — [MQL5 article](https://www.mql5.com/en/articles/23448)
- Pyramiding: the article's rule and code add one unit each time price moves N/2 from the previous entry (0.5 x N). A different section of the same article says "one additional N". Search summaries of other sites also disagree (one says 1/2 N, another says one additional N from the previous entry). The step is therefore unresolved from these sources. (F for MQL5; S for the others) — [MQL5 article](https://www.mql5.com/en/articles/23448); [TradingView script page](https://www.tradingview.com/script/jbyeMkat/)
- Stop movement on adds: all units share one stop; after each add the stop moves to 2N below the new entry (longs) or 2N above (shorts), and only advances. Earlier units end up with a tighter effective stop. The article adds an emergency hard stop at 2N against the latest entry. (F) — [MQL5 article](https://www.mql5.com/en/articles/23448)
- Unit limits: max 4 units per market and direction; max 12 units in one direction across correlated instruments; the total cap across directions or markets is not stated in the article. (F) — [MQL5 article](https://www.mql5.com/en/articles/23448)
- Attribution: the rules are tied to Richard Dennis and Curtis Faith's "Way of the Turtle" by secondary sources. Nothing here confirms exact wording from the original rules document. (S) — [MQL5 forum thread](https://www.mql5.com/en/forum/513829)
- This is a claim-level description of a documented system (a rule specification). It is not a test.

### Inferences
- Because all units share a stop that moves to 2N below the newest entry, the average entry price rises and the risk to the first units shrinks. Under the N/2 step, after 3 adds the first unit's entry is 1.5N below the last entry, so its stop (2N below the last entry) sits only 0.5N below its own entry. This is my own arithmetic from the N/2 reconstruction, not a sourced figure.
- For an MT5 hedging account, "units" would map to separate positions sharing one stop level. Fixed fractional 0.5% per idea needs a decision on whether the 0.5% covers the whole stack or each unit (the Turtle rule is 1% per unit with up to 4 units, so up to 4% at risk before stops tighten).

### Gaps
- Exact rules for Livermore pivotal points, Darvas boxes, Minervini adds, Raschke adds: not searched. No sourced rules.
- Published tests of pyramiding on/off (win rate, average win, drawdown, expectancy): not found. Do not assume any exists.
- Evidence on average entry price moving against the trader when adding (averaging up vs averaging down): not found.
- Whether "new swing high after a pullback + stop under last swing" adds help or hurt: no sourced test found.
- Original Turtle rules document and Faith book not read. Step size discrepancy N/2 vs N unresolved.

## Stop placement and movement; being stopped out then market moving the intended way

### Takeaway
Theory (Kaminski-Lo) says simple stops reduce expected return under a random walk and can help only if returns have momentum or regime structure. Han/Zhou/Zhu report large improvements for stock momentum, gross of costs and with overfitting concerns. I found no sourced tests of break-even stops, time stops, chandelier stops or stop-out-then-reversal frequency.

### Cited Findings
- Kaminski and Lo, "When do stop-loss rules stop losses?", Journal of Financial Markets 2014: under a random walk, simple 0/1 stop-loss rules always decrease expected return. When returns have momentum or regime-switching, stops can add value. The expected-return framing ignores risk. (S) — [IDEAS/RePEc](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html); [MIT DSpace record](https://dspace.mit.edu/handle/1721.1/114876)
- A commentary says Kaminski-Lo results suggest momentum models can be improved with stops, but that no practical evidence confirms this. (S, opinion, source quality unclear) — [Advisor Perspectives](https://www.advisorperspectives.com/commentaries/2025/10/23/stop-losses)
- Han, Zhou, Zhu, "Taming momentum crashes: a simple stop-loss strategy": 10% stop on US stock momentum, Jan 1926 to Dec 2011. Worst monthly loss for equal-weighted momentum fell from about -49.79% to -11.34%; value-weighted from about -65.34% to -23.69%. An early draft gives Sharpe 0.369 with stops vs 0.165 without. A secondary summary gives average monthly return 1.01% to 1.73% and monthly standard deviation 6.07% to 4.67%. A later version (CXO summary): 1.93% vs 0.99% monthly, 1926-2013, 15% threshold. (S, figures differ by draft) — [Alpha Architect](https://alphaarchitect.com/2016/08/taming-the-momentum-roller-coaster-fact-or-fiction/); [CXO Advisory](https://www.cxoadvisory.com/technical-trading/stop-losses-to-avoid-stock-momentum-crashes/)
- Caveats stated by reviewers: results are gross of trading costs; stop-loss execution in illiquid stocks is expensive; Alpha Architect suggests taking 300-600 bps off; possible data snooping in thresholds and lookback; dependence on a few crash episodes (e.g. 1932). (S) — [Alpha Architect](https://alphaarchitect.com/2016/08/taming-the-momentum-roller-coaster-fact-or-fiction/); [CXO Advisory](https://www.cxoadvisory.com/?p=25071)

### Inferences
- The positive stop evidence is for a monthly stock momentum portfolio, a different setting from M15-D1 CFD trading. It does not transfer directly.
- Stops on a trend system are consistent with the Kaminski-Lo condition only if the instrument shows serial correlation; this should be tested per market, not assumed.

### Gaps
- Break-even stop, ATR chandelier, swing and moving-average trailing, time stops, wide-vs-tight stops: no sourced tests found in this pass.
- Frequency of "stopped out then price moves the intended way": not found.
- The Kaminski-Lo empirical section (data, figures) was not read.

## Exits: fixed R targets vs trailing vs time vs scaling out; let winners run

### Takeaway
Not covered with evidence in this pass. The only sourced information is the Turtle exit rules (channel exits), which are a rule specification only.

### Cited Findings
- Turtle exits: System 1 closes beyond the 10-bar opposite extreme, System 2 beyond the 20-bar; plus 2N hard stop. (F, secondary) — [MQL5 article](https://www.mql5.com/en/articles/23448)

### Inferences
- None supported by sources.

### Gaps
- Comparisons of R targets, trailing, time exits and partial profit taking: not searched or not found.
- Distribution of trade outcomes and share of profit from top few percent of trades: not found.

## Hedging: opposite positions, correlated hedges, zone recovery, grid/martingale

### Takeaway
Zone recovery and grid systems have bounded profit and unbounded worst case; the failure evidence found is structural, simulation-based or anecdotal, mostly from vendors and blogs. I found no independent study of real-money failure rates and no evidence that any hedging technique improves risk-adjusted return.

### Cited Findings
- Zone recovery construction: when a trade reaches a predetermined loss level, opposite-direction trades are opened so the cluster can close profitably if price breaks out of the zone. (S) — [MQL5 article: Zone Recovery Martingale](https://www.mql5.com/en/articles/15067); [The Forex Geek](https://theforexgeek.com/zone-recovery-forex-strategy/)
- Failure mode: a sustained trend or news-driven move breaks through multiple zones. Martingale EAs can profit for months or years until a loss sequence exceeds grid capacity. (S, blogs) — [MQL5 blog](https://www.mql5.com/en/blogs/post/768549); [MQL5 blog](https://www.mql5.com/en/blogs/post/774070)
- A 12-year USDJPY study of 14 martingale/averaging/grid variants (blog-level source) reports that the growing deficit appears in equity, not in balance, so balance curves hide the worst periods. (S, not verified) — [MQL5 blog](https://www.mql5.com/en/blogs/post/770519)
- A vendor-affiliated simulation claims gold's contract multiplier and daily range shrink survival margin. (S, vendor, claim) — [FXNX](https://fxnx.com/ar/blog/اختبار-صمود-مارتينجال-جولات-مقاسة-حتى-فشل-الحساب)
- A vendor post claims a bounded recovery zone is safe; it states results are backtest and demo only. (S, marketing, claim) — [MQL5 blog](https://www.mql5.com/en/blogs/post/768904)

### Inferences
- Economically, an opposite position of equal size on the same instrument in a hedging account locks the open P&L, and you pay the spread (and swap on both legs) without a benefit over closing. This is my own reasoning, not found in a source.

### Gaps
- No independent, peer-reviewed or real-account evidence on zone recovery/grid. No evidence found for correlated-instrument hedges improving risk-adjusted return.
- Costs of locked hedges (swap, spread) not documented from a source.

## Position sizing and portfolio heat; volatility targeting

### Takeaway
Volatility-managed portfolios look strong in-sample (Moreira-Muir) but later replications find weak out-of-sample benefit once transaction costs are counted. Kelly, fixed fractional and heat limits were not researched.

### Cited Findings
- Moreira and Muir (Journal of Finance 2017; NBER 22208): scaling by inverse prior-month realized variance produces large alphas and higher factor Sharpe ratios; claimed utility gain about 65% of lifetime utility. Rationale: volatility is forecastable, its link to future returns is weak. (S) — [NBER](https://www.nber.org/papers/22208)
- Cederburg et al. (2019) argue the alphas do not translate into out-of-sample gains; a thesis (Erasmus, 2019) concurs. (S) — [Barto thesis](https://thesis.eur.nl/pub/50162/Barto_460513.pdf)
- DeMiguel, Martin-Utrera, Uppal (Journal of Finance 2024): transaction costs of volatility-managed factors are much larger than for conditional multifactor portfolios. (S) — [LBS repository](https://lbsresearch.london.edu/id/eprint/3716/1/The%20Journal%20of%20Finance%20-%202024%20-%20DeMIGUEL%20-%20A%20Multifactor%20Perspective%20on%20Volatility%E2%80%90Managed%20Portfolios.pdf)

### Inferences
- Equity-factor results (monthly, long-short) may not transfer to a CFD portfolio at M15-D1. Treat volatility scaling as an untested option for the user's system.

### Gaps
- Kelly/fractional Kelly, correlated-exposure caps, open-risk caps: not searched.

## Combining signals: confluence, regime switching, multi-timeframe, ensembles, meta-labelling, data snooping

### Takeaway
Only the multiple-testing and meta-labelling items were searched. The multiple-testing literature supports strict control of the number of variants tested. Meta-labelling descriptions agree on mechanics, but the evidence found is practitioner-level and some of it is skeptical.

### Cited Findings
- Harvey, Liu, Zhu (Review of Financial Studies 2016): a newly discovered factor should clear t > 3.0, not 2.0; most claimed research findings in financial economics are likely false. (S) — [NBER 20592](https://nber.org/papers/w20592)
- Bailey and Lopez de Prado, Deflated Sharpe Ratio (Journal of Portfolio Management 2014, 40(5)): corrects Sharpe for selection bias under multiple testing and non-normality; builds on the probabilistic Sharpe ratio. Exact formula not retrieved. (S) — [SSRN abstract](https://papers.ssrn.com/abstract=2460551)
- Meta-labelling: a primary model gives direction; a secondary binary classifier decides take/skip, and its probability can size the bet. Design guidance: primary model with high recall, secondary raises precision at the cost of recall. (S, secondary sources) — [Hudson & Thames](https://hudsonthames.org/?p=3043); [Wikipedia](https://en.wikipedia.org/wiki/Meta-Labeling)
- A QuantConnect forum post argues meta-labelling is no silver bullet: sizing trades correctly is as hard as generating signals, and it works best with a simple primary model. (S, forum opinion) — [QuantConnect](https://www.quantconnect.com/forum/discussion/14706/why-meta-labeling-is-not-a-silver-bullet/)
- A practitioner note warns that uncalibrated probabilities produce inappropriate position sizes. (S) — [MQL5 article](https://www.mql5.com/en/articles/22755)

### Inferences
- Each added filter or variant counts as a trial. Under DSR logic the trial count should be recorded and used to deflate the final Sharpe, consistent with the project rule that every variant counts toward N.

### Gaps
- Evidence on confluence checklists vs statistical combination; trend filter plus pullback; regime indicators (ADX, Hurst, efficiency ratio, breadth, volatility); multi-timeframe alignment; ensembles across markets vs one refined rule; White's reality check: not searched. No claim made.
- Which combinations reduce only trade count: not found.

## Profitable long-run systems; retail CFD loss statistics; what distinguishes profitable traders

### Takeaway
Regulator statistics show most retail CFD accounts lose money. The academic day-trader studies found very few profitable persistent traders. Trend following has long-horizon evidence at the diversified-portfolio level. Win-rate/payoff and number-of-markets figures for CTAs were not found.

### Cited Findings
- ESMA (2018 product intervention): analyses by national authorities in different EU jurisdictions show 74-89% of retail CFD accounts lose money; average loss per client EUR 1,600 to EUR 29,000. (S) — [ESMA notice](https://www.esma.europa.eu/sites/default/files/library/esma35-43-1135_notice_of_pi_decisions_on_cfds_and_binary_options.pdf); [ESMA press](https://www.esma.europa.eu/node/84933)
- Providers must publish their own loss percentage in the risk warning. A 2019 Babypips survey of 28 providers found 54% to 83% losing, average 76%. (S, non-regulatory) — [Babypips](https://www.babypips.com/news/almost-80-percent-of-retail-traders-are-unprofitable)
- The percentage does not show amounts lost or won (broker-side commentary). (S) — [Finance Magnates](https://www.financemagnates.com/forex/brokers/analysis-esmas-loss-making-numbers-are-misleading/)
- Chague, De-Losso, Giovannetti, "Day trading for a living?": 19,646 individuals who first day-traded Brazilian mini-Ibovespa futures in 2013-2015; conclusion that earning a living from day trading is very unlikely; no evidence of learning. A press paraphrase that persistence makes results worse is unverified. Sample may not generalize. (S) — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101); [Investing.com](https://investing.com/news/stock-market-news/day-traders-in-brazil-study-wouldve-done-better-with-9to5-job-2267260)
- Barber, Lee, Liu, Odean, Taiwan 1992-2006 (Journal of Financial Markets 2014): on average individuals lose money from trading; only the 4,000 most profitable day traders from the prior year (under 1% of day traders) go on to earn reliably positive returns net of costs. A related paper finds unprofitable day traders quit more often, yet experienced losers continue at nearly the same rate as winners. (S) — [Berkeley PDF](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf); [IDEAS](https://ideas.repec.org/a/eee/finmar/v18y2014icp1-24.html)
- Hurst, Ooi, Pedersen, "A century of evidence on trend-following investing" (JPM 2017): 67 markets, strategy tested back to 1880. Secondary summaries: average per-market Sharpe about 0.4; diversified net-of-costs Sharpe 0.76 (unverified, from summaries); positive returns in 80% of the ten worst 60/40 drawdown periods (Cambridge Associates summary). (S) — [AQR](https://www.aqr.com/library/journal-articles/a-century-of-evidence-on-trend-following-investing); [Alpha Architect](https://alphaarchitect.com/time-series-momentum-aka-trend-following-the-historical-evidence/); [Cambridge Associates](https://publishedresearch.cambridgeassociates.com/wp-content/uploads/2018/02/Investment-Publications-Highlights-1Q18.pdf)

### Inferences
- The strongest positive evidence is for a diversified, many-market trend portfolio at monthly horizon. Evidence on single-market or intraday retail trading is overwhelmingly negative. A system running a few CFDs at M15-H1 sits closer to the second case; this is my judgement.

### Gaps
- Typical win rates, payoff ratios, drawdowns, number of markets of successful CTAs/retail traders: not found (Market Wizards claims not searched).
- FCA and ASIC statistics: not searched.
- Characteristics of the profitable minority beyond the Taiwan persistence result: not found.

## Disposition effect and mechanical remedies

### Takeaway
Not researched in this pass.

### Cited Findings
- None.

### Inferences
- None.

### Gaps
- Evidence for disposition effect (Odean 1998 and others), and effectiveness of hard stops, max holding time for losers, daily/weekly loss limits, max positions per market: not searched. Only link: the Taiwan study notes losers keep trading at similar rates as winners (cited above), which is about persistence, not disposition.

# SECOND PASS (gap-closing)

Access report: the coordinator said dspace.mit.edu, www.cxoadvisory.com, papers.ssrn.com, ideas.repec.org, arxiv.org were fetchable. In this session they still failed with getaddrinfo ENOTFOUND (also www.fmg.ac.uk). Only www.mql5.com fetched. So Kaminski-Lo, Han/Zhou/Zhu, White/Sullivan et al., Potters-Bouchaud and Bailey/Lopez de Prado remain search-summary only (S). Marking: F = page text fetched (summarised by a model), S = search summary. Tested = figures from a described run; claim = no figures. Many tests below are single-author MQL5 blog posts (not peer reviewed, some with commercial interest); treat as tests-with-caveats, not literature.

Corrections to first pass: none of the first-pass figures was contradicted by new full text. Confirmed by a second fetch: the MQL5 Turtle article gives N/2 as the add step in text and code, and its unit-size text formula omits the 2N factor that its code includes. It reports no performance figures (only images; EURUSD D1, 2018-2024, 4 max units, costs not stated, no pyramiding on/off comparison).

## SP1. Pyramiding

### Takeaway
No peer-reviewed or large-sample pyramiding on/off test found. The one systematic test found (a blog, entries with little or no edge) shows pyramiding lowering win rate and raising drawdown. Livermore/Darvas/Minervini/Raschke rules exist only in secondary form, and Raschke's differ between sources.

### Cited Findings
- TESTED (blog, F): 172 MT5 backtests, Dukascopy M1 bid 2013 to July 2026 resampled; gold, USDJPY, S&P 500, Nasdaq 100, DAX on daily bars; stochastic-crossover entries; costs: gold 0.62 bp round trip, USDJPY 1.5 pips, indices 0.65 to 2.05 points, swap charged, no slippage; 20-day time stop. Pyramiding = add one unit per 1 ATR(20) in favour, up to 4 units. Median win rate fell from 37% to 30% and drawdown rose (no figure given). Averaging down (add per 1 ATR against) raised median worst trade from 1,089 bp to 1,234 bp. Martingale (double after loss, cap 16x) raised max drawdown about 4.1x (8,880 bp to about 36,700 bp) and worst trade 5.2x. Profit factor/expectancy per scheme not reported. Caveats: single author, one look-ahead bug found and fixed, daily bars cut at midnight UTC not broker close, no slippage, entries had little or no edge so sizing only reshapes distribution; averaging/martingale not run in Strategy Tester. — [MQL5 blog 779359](https://www.mql5.com/en/blogs/post/779359)
- CLAIM (S): pyramiding works only in trend-following and loses in ranges where adds fill near swing tops; add cap and spacing should be fixed before entry; shrinking-size adds (e.g. 1R/0.5R/0.25R) keep the risk profile, equal-size adds amount to leverage. — [LuxAlgo](https://www.luxalgo.com/library/concept/pyramiding.md); [Traders Second Brain](https://traderssecondbrain.com/guides/pyramiding-strategy); [TitanFX](https://research.titanfx.com/column/pyramid-trading)
- Turtle add step: N/2 per add confirmed by the MQL5 article text and code (F) and by TradingView script descriptions (S: "adds units every 0.5N, up to 4"). The "one additional N" wording appears in one other section of the MQL5 article and in some search summaries. Best available reading: N/2. Still a secondary source; the original rules document was not read. — [MQL5](https://www.mql5.com/en/articles/23448); [TradingView](https://www.tradingview.com/script/Zwdj5FDq-Turtle-Trading-System-Not-Financial-Advise)
- Turtle unit size: (equity x 1%) / N_dollars in text; the code divides by N_dollars x 2.0, so that 2N stop risks 1% per unit; N_dollars = (N / tick_size) x tick_value x 1 lot. (F) — [MQL5](https://www.mql5.com/en/articles/23448). Note: Faith's original defines a unit by 1% of equity per N (dollar volatility), with the stop at 2N meaning 2% risk per unit. That is from my background knowledge, NOT verified here; the two formulas differ by a factor of 2 and must be resolved from the original document before coding.
- Minervini (S, claims): sources say he size-up when winning and looks for add-ons, adds smaller than prior, stop moved up on the whole position, blended break-even stop. Exact add triggers not found; "sell half at 20-25%" rules are not confirmed as his. — [TraderFeed](https://traderfeed.blogspot.com/2025/06/best-trading-practice-rule-based-sizing.html); [ChartMill](https://www.chartmill.com/documentation/trading-and-investing/methodologies/524-Sell-Rules-for-Growth-Stocks-When-to-Get-Out)
- Livermore (S, claims): from "How to Trade in Stocks" (1940), continuation pivotal point = add/initiate; no position until the pivot is penetrated; no published win rate or sample. — [Right Trader](https://therighttrader.com/learn/trading-strategies/livermore-pivotal-points); [LuxAlgo](https://www.luxalgo.com/library/concept/livermore-pivotal-point.md)
- Darvas (S, claims): stop just below the box bottom (one source: a quarter point below the lowest price of the box; a TradingView script: bottom minus 0.5%); on a breakout he buys/adds and moves the stop to the ceiling of the breached box. — [Fool forum summary](https://discussion.fool.com/t/trading-darvas-boxes/119667); [TradingView](https://cn.tradingview.com/script/SeHcB4CF-Nicolas-Darvas-Box-Breakout-Jayadev-Rana/)
- Raschke "Holy Grail" (S, sources disagree): ADX(14) above 30 and pullback to 20 EMA; entry stop beyond the prior bar's extreme; stop at the pullback extreme (anchors vary: pullback bar extreme, new swing, prior 20-day low); trail below 20 EMA or at swing, or fixed R multiple. One source calls the ADX 30 threshold a research choice, not Raschke's. No single authoritative ruleset. — [Right Trader](https://therighttrader.com/learn/trading-strategies/holy-grail-setup); [MQL5 article 24280](https://www.mql5.com/en/articles/24280)

### Inferences
- With add-step N/2 and a shared stop at 2N below the latest entry, the stack's stop tightens relative to early units; any test must pin the step, the stop and the risk per unit.
- The only quantitative test indicates a cost (lower hit rate, deeper drawdown) when adds are applied to weak-edge entries. Whether adds help on an entry with a proven trend edge is untested in my sources.

### Gaps
- No test of adding after a new swing high with the stop under the last swing. No research on average entry price drift. Turtle original rules, Faith book, Livermore/Darvas/Minervini primary texts not read.

## SP2. Stops

### Takeaway
Theory gives the exact condition for stops to help (serial dependence). Empirical support is for stock momentum (gross of costs). No measurement of how often stopped-out trades then move the intended way was found. Break-even and trailing-stop evidence is vendor- or blog-level and mixed.

### Cited Findings
- Kaminski-Lo (S only, full text not fetched): under a random walk, a simple stop-loss always lowers expected return; stops can add value when returns show momentum or regime switching. Exact propositions and empirical tables not retrieved. — [IDEAS](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html)
- Han/Zhou/Zhu: first-pass figures stand (S only, versions differ: Sharpe 0.369 vs 0.165 in an early draft; 1.93% vs 0.99% monthly in the later version via CXO); costs not included. — [CXO](https://www.cxoadvisory.com/technical-trading/stop-losses-to-avoid-stock-momentum-crashes/)
- TESTED (blog, F): XAUUSD M15 128-bar Donchian breakout, 2010-01 to 2026-07, 36,409 simulated trades, session UTC 10:00-13:45, initial stop 0.50 ATR, trailing arms at 0.50 ATR profit and gives back 0.25 ATR; costs $0.247 + 0.0653 x ATR per round turn. Baseline: win rate 58.9%, profit factor 1.563, +0.3181 R/trade. In-sample half +0.4519 R, out-of-sample half +0.1935 R; four of the last nine years flat or negative. Caveats: 278 cells run vs 173 pre-declared, deflated Sharpe/PBO/walk-forward not run, backtest cost 18.6% of stop vs live spread 5.71%, live sample only 15 trades. — [MQL5 blog 774899](https://www.mql5.com/en/blogs/post/774899)
- CLAIM/vendor (S): a break-even stop armed at 1R improved a 490-trade E-mini sample by 11.78R and cut drawdown 38.05% (paired-entry design); the same source says break-even stops convert some winners to scratches. Unverified. — [Tradeify](https://tradeify.co/education/break-even-stops)
- Trailing vs fixed (S): no head-to-head chandelier test with figures found. A Research Square paper reports a fixed 100-point stop/trail can end positions before the trend develops (one parameter set only, author cautions against generalising). Vendor claims that adaptive chandelier reduces stop-outs are unverified. — [Research Square](https://www.researchsquare.com/article/rs-11251524); [Setup4alpha](https://setup4alpha.substack.com/p/trailing-stop-vs-fixed-stop-tested)
- Stop-out then continuation: no study of frequency found; only broker education and one anecdote. — [DEV post](https://dev.to/marketmastersai/stop-losses-kill-algo-winners-evidence-from-live-trades-4eh)

### Inferences
- The gold test's decay between halves and the multiple-testing count illustrate the risk of tuning stop/trail parameters; it is a negative example for any parameter set chosen on the full history.

### Gaps
- Kaminski-Lo propositions and tables, time stops, wide vs tight stop studies, whipsaw frequency: not obtained.

## SP3. Exits and the concentration of profit

### Takeaway
In the one detailed test found, a take-profit target reduced expectancy at every level tried, and profit was entirely from a small share of trades. This is one instrument, one author.

### Cited Findings
- TESTED (blog, F; same gold test as above): adding a take-profit (no trailing): 2R target win rate 45.1%, PF 0.906, -0.0735 R/trade; 4R win rate 30.5%, PF 1.100, +0.0989 R; 12R win rate 16.2%, PF 1.304, +0.3629 R; none win rate 14.7%, PF 1.447, +0.5433 R. With the trailing stop kept, 4 to 8 ATR targets never fired. Top 5% of trades (1,821) produced +12,025 R = 103.8% of total profit (+11,580 R); the other 95% averaged -0.0129 R; top 1% = 36.4%, top 10% = 150.3%. — [MQL5 blog 774899](https://www.mql5.com/en/blogs/post/774899)
- CLAIM (S, blog): about 80% of trend-system profit from 20% of trades. Not sourced to data. — [search summary only; see TradingView/other pages returned](https://www.tradingview.com/chart/BTCUSD/rULsHm7z-One-Winning-Trade-Can-Distort-a-Strategy/)
- THEORY (S): Potters-Bouchaud model: average gain per trade is exactly zero and win fraction falls as volatility rises, so win rate alone says little. — [arXiv physics/0508104](https://arxiv.org/abs/physics/0508104)
- Fixed R vs partial profit-taking: no figures found. Win-rate/payoff statements for trend following (20% to 40% wins, payoff 2 to 10) are educational-site claims; a program table (monthly data 2006-2011) gives average win/loss 1.14 to 1.61 and monthly breakeven win percentages 38% to 47%. — [QuantifiedStrategies](https://www.quantifiedstrategies.com/?p=1175294)

### Inferences
- The result matches the arithmetic that targets cap the right tail of a skewed distribution; it does not show that targets are bad on a different (e.g. mean-reverting) entry.

### Gaps
- No trade-distribution data from published CTA programs; no study of scaling out.

## SP4. Combination and testing discipline

### Takeaway
Filters added to a thin-edge system mostly cut trades without adding edge; the one filter that helped (session) came after viewing results, which is the overfitting risk. No evidence found for Hurst or efficiency-ratio regime switching.

### Cited Findings
- TESTED (blog, F): MACD histogram entries on Nasdaq-100 CFD H1, AvaTrade broker data, Apr 2021 to Apr 2026 (29,646 bars), SL 2.5 ATR, TP 3.0 ATR, 48-bar time exit, no costs in baseline (author estimates about 0.05R per trade, which would make the raw strategy marginally losing). Raw: 2,213 trades, win 46.5%, +0.017R, PF 1.03, MaxDD -28.8R. +regime (ADX and ATR percentiles): 1,634 trades, +0.013R, MaxDD -33.4R (worse). +HTF EMA200 alignment: 794 trades, +0.007R. +session (14:00-20:00): 195 trades, win 50.3%, +0.100R, PF 1.20, DD -9.7R. The regime filter removed the best regime (VOLATILE, +0.042R). No out-of-sample or robustness test; author sells a related indicator. — [MQL5 article 22290](https://www.mql5.com/en/articles/22290)
- Multi-timeframe: a stated pitfall is look-ahead via using a developing higher-timeframe bar; recommended practice: use only the last closed bar, log vetoed signals. The article gives no performance figures. — [MQL5 blog 781797](https://www.mql5.com/en/blogs/post/781797). A QuantifiedStrategies post reports a higher-timeframe filter helped one XLP strategy (S, figures not retrieved). — [Substack](https://quantifiedstrategies.substack.com/p/multi-timeframe-analysis-and-strategy)
- Regime indicators: only TradingView indicator descriptions (thresholds such as Hurst above 0.60 / below 0.45, ADX below 25 weak / above 40 strong); no performance results. Claims only. — [TradingView](https://www.tradingview.com/script/6NtratED/)
- Ensembles (S, preprints): Valeyre argues a single EMA suffices and baskets of indicators risk cherry-picking; a 2025 preprint finds many lookback horizons are redundant, 2013-2025 Sharpe 0.86 (persistence-based allocation) vs 0.79 (equal weight) vs 0.72 (optimized). Not peer reviewed. — [arXiv 2504.10914](https://arxiv.org/html/2504.10914v7); [arXiv 2510.23150](https://arxiv.org/pdf/2510.23150)
- White's reality check / Sullivan-Timmermann-White (J. Finance 1999): applies White's bootstrap to Brock-Lakonishok-LeBaron's 26 rules extended to a larger universe on about 100 years of DJIA, plus a 1987-1996 out-of-sample replication. The search did not return the findings on whether rules beat the data-snooping-adjusted benchmark; stated only that unadjusted tests are invalid under snooping. — [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:5:p:1647-1691)
- Deflated Sharpe ratio (S, secondary): expected maximum Sharpe from N unskilled trials is approx. sd of trial Sharpes x [(1-g) Z^-1(1-1/N) + g Z^-1(1-1/(N e))], g = Euler-Mascheroni 0.5772; DSR = probabilistic Sharpe ratio evaluated at that hurdle, with skewness/kurtosis and T-1 scaling. Under pure noise with 252 daily returns: expected best Sharpe about 0.8 at 100 trials, about 1.0 at 1,000 (practitioner page). Sources disagree on the variance term; check the original. — [Wikipedia](https://en.wikipedia.org/wiki/Deflated_Sharpe_ratio); [Marti](https://gmarti.gitlab.io/qfin/2018/05/30/deflated-sharpe-ratio.html)

### Inferences
- A filter that cuts 26% to 80% of trades without raising expectancy only shrinks N; a filter chosen after seeing which one worked (session) counts as a new variant toward N.

### Gaps
- No independent multi-market study of regime switching; no breadth or efficiency-ratio evidence; White's reality check results not obtained.

## SP5. Profitable traders, regulators, disposition, Kelly

### Cited Findings
- ASIC REP 828 (Jan 2026, FY24): 68% of retail CFD clients lost money (media release), 133,674 clients lost, net losses above AUD 458m including AUD 73m fees; 85% lost on options CFDs. (S) — [ASIC REP 828](https://download.asic.gov.au/media/tq0he35c/rep828-published-20-january-2026.pdf); [ASIC release](https://asic.gov.au/about-asic/news-centre/find-a-media-release/2026-releases/26-004mr-asic-secures-nearly-40-million-in-refunds-to-investors-and-drives-change-after-cfd-sector-falls-short/)
- FCA (S): 82% of clients in a sample of accounts lost money (consultation); 76% lost over July 2015 to June 2016; broker-disclosure compilation (not official) mean 69.9%, median 71.0%, range 51% to 82%. — [FCA](https://www.fca.org.uk/news/press-releases/fca-proposes-stricter-rules-contract-difference-products); [Pound Sterling Live](https://www.poundsterlinglive.com/news/23132-even-at-major-uk-brokers-most-cfd-accounts-lost-money-report-finds)
- Disposition effect: Odean (1998), 10,000 brokerage accounts, investors realised gains at a higher rate than losses except in December; not explained by rebalancing or transaction costs; winners sold later outperformed losers held (NBER follow-up). Taiwan 2006 study: about twice as likely to sell winners as losers. (S) — [Odean](https://faculty.haas.berkeley.edu/odean/papers/disposition/disposition.html); [NBER w12397](https://www.nber.org/papers/w12397.pdf)
- Mechanical remedies (hard stops, max holding time for losers, loss limits): no evidence found; claims only in practitioner material.
- Kelly (S): per a secondary summary of Thorp, full Kelly gives about 50% chance of a 50% drawdown, half Kelly about 12.5%, with growth reduced about 25%; assumes GBM and known parameters; Boyd et al. propose explicit drawdown-probability constraints. — [MacLean/Thorp/Ziemba chapter](https://www.maths.ed.ac.uk/mckinnon/blackouts/StochOptFinanceAndEnergySpringer/Chap1_KellyZiemba.pdf); [Stanford Boyd](https://web.stanford.edu/~boyd/papers/pdf/kelly.pdf)

### Gaps (updated, remaining after second pass)
- Primary texts (Turtle rules, Faith, Livermore, Darvas, Minervini, Raschke) not read; Faith's unit-size definition unverified.
- Kaminski-Lo propositions, Han/Zhou/Zhu full text, White/SPA results, Bailey/Lopez de Prado paper: full text not obtained (hosts unreachable).
- No test of swing-structure adds, time stops, scaling out, stop-then-reversal frequency, correlated-exposure caps, Hurst/ER/breadth regimes, CTA trade-level distributions or market counts, mechanical loss-limit evidence.

# THIRD PASS (full text)

Access report: WebFetch now resolved www.cxoadvisory.com, ideas.repec.org, www.nber.org, arxiv.org, dspace.mit.edu record pages and www.mql5.com. The two MIT DSpace PDFs (Kaminski-Lo 2014 PDF and the Kaminski 2007 thesis PDF) returned HTTP 429 with Retry-After 900 seconds, so the exact propositions of Kaminski-Lo were NOT read. The arXiv Potters-Bouchaud PDF was read in full via pdftotext. papers.ssrn.com not tried (coordinator: 403). One TradingView Turtle script URL returned 404. Marking: F = page/PDF text read; S = search summary. CXO pages are secondary summaries of papers (read in full where marked F, but they are not the papers).

## TP1. Kaminski-Lo and stop-loss studies

### Takeaway
Still no exact propositions. Available full-text summaries agree: under a random walk stops cut expected return; benefits require momentum/regime structure; the empirical gain was found for a stocks-to-bonds switch, not for single-instrument trading. Two further stop studies find stops do not raise returns (they may lower risk).

### Cited Findings
- Kaminski-Lo 2014 abstract (F, IDEAS page): analytical framework for how stop-loss rules (cut exposure after cumulative loss reaches a threshold) change expected return and volatility; empirical test uses DAILY INDEX FUTURES data on a buy-and-hold strategy; at longer sampling frequencies some stops can raise expected return while substantially lowering volatility. — [IDEAS](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html)
- Kaminski thesis record (F, MIT DSpace page, advisor Lo, 2007): under the Random Walk Hypothesis simple 0/1 stops always reduce expected return; with momentum they can add value; empirical test applies the stop to US equity buy-and-hold with long-term government bonds as the stop-out asset, monthly data 1950-2004; certain rules added about 50 to 100 bp per month during stop-out periods; linked to regime switching with "flights-to-quality"; defines a "stopping utility premium". — [DSpace](https://dspace.mit.edu/handle/1721.1/40384)
- CXO summary of the May 2008 draft (F): same 1950-2004 monthly stock/bond result, 0.5% to 1.0% per month beating buy-and-hold during stopped-out periods; figures exclude trading frictions. — [CXO](https://www.cxoadvisory.com/technical-trading/do-stop-losses-work/)
- Note on versions: the 2008 draft (monthly stocks/bonds, 1950-2004) and the 2014 paper (daily index futures) differ in data. Do not mix their figures. The earlier first-pass note that Kaminski-Lo's empirical section was unread is still true for the 2014 tables.
- Han/Zhou/Zhu, CXO summary of the September 2016 version (F): US stocks, deciles of 6-month past return, long top/short bottom decile skipping a month, one-month holding, Jan 1926 to Dec 2013. Stop is measured from portfolio-formation price at 10%, 15% or 20%; a breach triggers a next-day limit order at 1.5 x the threshold, else a close sale; proceeds earn T-bills. Equal-weighted, 15% stop vs conventional: monthly return 1.93% vs 0.99%; monthly SD 4.61% vs 6.01%; gross Sharpe 0.40 vs 0.17; three-factor alpha 2.01% vs 1.27%; worst month -17.4% vs -49.8%. 10% stop: Sharpe 0.50, worst month -15.4%; 20% stop: Sharpe 0.32, worst -16.79%. About 10% of longs and 11% of shorts liquidated per month; turnover 39% to 49% (winners) and 45% to 59% (losers). All gross of trading and shorting costs; authors acknowledge snooping risk (lookback, thresholds, 1.5x multiplier). — [CXO](https://www.cxoadvisory.com/technical-trading/stop-losses-to-avoid-stock-momentum-crashes/)
- Correction to first pass: first-pass cited "10% stop: worst monthly loss -49.79% to -11.34%, Sharpe 0.369 vs 0.165" from an early draft via search summaries. The September 2016 full summary gives different numbers (10% stop: worst -15.4%, Sharpe 0.50). Use the later version; versions are not comparable. Neither version is net of costs.
- Lei and Li (2008), "The Value of Stop Loss Strategies" (F via CXO): NYSE/AMEX stocks 1970-2005, random buy dates, holding 3/6/12 months, stops at 5/10/20 daily return SD, proceeds into S&P 500 or T-bills, fixed vs trailing stops. Full sample: fixed and trailing stops give returns statistically indistinguishable from buy-and-hold; fixed stops helped in some subperiods and for high-volatility stocks but power declined over time; trailing stops reduced return SD over the full sample; fixed stops reduced risk only in the 1970s and 1990s. Simulations (independent, autocorrelated, trend-following returns): neither stop changed returns; trailing sometimes cut risk. Authors: stops do not enhance the level of returns, certain trailing stops reduce risk. No cost discussion. This is a negative finding for stops as return enhancers. — [CXO](https://www.cxoadvisory.com/technical-trading/using-trailing-stop-losses-to-reduce-risk/)
- Detko, Ma, Morita (2008) (F via CXO): stops reduce volatility in all drifts; effect on expected return depends on drift (lower in an up drift, higher in a down drift); excluding frictions. — [CXO](https://www.cxoadvisory.com/technical-trading/do-stop-losses-work/)
- Industry trend following (Zarattini-Antonacci, 2024), CXO summary, partly paywalled (F): long-only; entry on close above the upper band of a 20-day Keltner or Donchian channel; exit on close below the lower band of the 40-day Keltner/Donchian, stop never lowered; volatility sized from 14-day returns, leverage cap 200%; 48 industry portfolios July 1926 to March 2024: 18.5% gross annual vs 9.7% for the market; costs not in the visible text; hypothetical portfolios. — [CXO](https://www.cxoadvisory.com/technical-trading/industry-trend-following-over-the-long-run/)
- Trailing stops in crypto (S, unreviewed arXiv): an ablation removing a dynamic trailing stop lowered Sharpe from 2.41 to 1.68 and deepened maximum drawdown from -12.7% to -22.4%; a custom adaptive stop; does not transfer directly. A 2026 trend-following working paper says trailing stops and entry buffers pull a system away from its underlying signal at faster spans. — [arXiv 2602.11708](https://arxiv.org/pdf/2602.11708); [arXiv 2607.19497](https://arxiv.org/pdf/2607.19497)
- Whipsaw frequency, break-even stops, time stops: no study found again (S).

### Inferences
- Taken together, the stop literature does not support the claim that stops raise expected return on a random-walk-like series. The supportable use is tail-risk control, and the strongest effects are for momentum portfolios with crash risk.

### Gaps
- Exact Kaminski-Lo propositions (HTTP 429; retry after the 900 s wait or use a library copy).

## TP2. Trade-outcome distributions

### Takeaway
Win rate is a measure of holding-period asymmetry, not reliability (Potters-Bouchaud). For a share of profit in the top few percent of trades, only the single-author gold test exists (103.8% of profit in the top 5%).

### Cited Findings
- Potters and Bouchaud, "Trend followers lose more often than they gain" (F, arXiv physics/0508104, full text via pdftotext): condition for profit f x G > (1-f) x L; with G ~ sigma sqrt(TG) and L ~ sigma sqrt(TL) for a driftless random walk, TG/TL is about ((1-f)/f)^2, so a 40% win rate implies winners are held about 2x as long as losers, a trend-following signature. Toy model: price moves +1/-1, trade closed on first adverse step: win probability 1/4, average gain per winner 2, average loss 1, average gain exactly 0. Brownian model with an EMA trend indicator: average gain per trade is exactly zero (driftless, no costs), the profit-per-trade distribution is asymmetric and option-like, and win fraction f falls from 1/2 at small volatility (relative to the channel width Phi / (sigma sqrt(tau))) toward 0 at high volatility. Theoretical, assumes no jumps, no volatility changes, no costs. — [arXiv](https://arxiv.org/pdf/physics/0508104)
- Top-trade concentration: no academic trade-level data found. Single-author gold test only (see SP3). The "80/20" claim is an unsourced blog claim.

### Inferences
- A system that shows a low win rate by construction should not be judged by win rate; require the payoff distribution and tail dependence (profit with the best 1%/5% removed) in every backtest report.

### Gaps
- Published CTA trade-level distributions; typical market counts.

## TP3. Deflated Sharpe ratio: formula and inputs

### Takeaway
Formula from secondary sources only; the Bailey/Lopez de Prado paper (SSRN) was not retrievable.

### Cited Findings
- DSR is a probabilistic Sharpe ratio evaluated at the expected maximum Sharpe over N unskilled trials; inputs: observed Sharpe, sample length T, skewness, kurtosis, variance of the trial Sharpe ratios, and the number of INDEPENDENT trials N. The expected maximum is approximately sqrt(V[SR]) x [(1-g) Phi^-1(1-1/N) + g Phi^-1(1-1/(N e))], g = 0.5772, Phi^-1 the inverse normal CDF (S, reproduced by the search assistant from the standard derivation, flagged as not verified in the paper). Determining the number of independent trials is hard; one paper uses the effective number of independent trials. A pairs-trading preprint reports DSR 0.423 after 901 candidate policies (not distinguishable from chance). — [arXiv search results](https://arxiv.org/html/2608.23808); [Bailey/Lopez de Prado SSRN abstract](https://papers.ssrn.com/abstract=2460551)
- A 2026 arXiv paper "Post Selection Estimation of Sharpe Ratios" (Pav) addresses bias from selecting the best of many Sharpe ratios; PDF unreadable (compressed), abstract not read. — [arXiv 2606.01650](https://arxiv.org/pdf/2606.01650)

### Gaps
- Original paper's formulas not verified; White's reality check results not read.

## TP4. Turtle unit size and add step (best reachable source)

### Cited Findings
- Add step: sources (S) consistently give 0.5N per add, each add one unit; the MQL5 article text and code also say N/2. The "one additional N" wording is an outlier. — [Right Trader](https://therighttrader.com/learn/trading-strategies/turtle-trading); [MQL5](https://www.mql5.com/en/articles/23448)
- Unit size (S): one unit = 1% of equity divided by (N x dollar value per point), i.e. a 1N move against equals 1% of equity, and the 2N stop therefore risks about 2% per unit (stated explicitly: "a full 2N stop loss = 2% portfolio risk per trade"). Example: $1,000 / $2.50 = 400 shares on $100,000. — [One Trade Journal](https://onetradejournal.com/strategies/turtle-trading-strategy); [Alchemy Markets](https://alchemymarkets.com/education/strategies/turtle-trading-guide/)
- Resolution: this CONTRADICTS the MQL5 EA code, which divides by N_dollars x 2 (risking 1% across the 2N stop). Two sources (the same S family) support the Faith-style definition 1% per N (2% per unit at the 2N stop); the MQL5 EA is an adaptation. Also, caps are 4 units per market (most sources) but one source cites 5. Original rules document and Faith's book still not read, so treat as probable, not verified.
- Stops: whole-position stop at 2N below the latest add (S, consistent with MQL5). 

### Inferences
- For this project's 0.5% risk per idea, the Turtle 2%-per-unit convention is 4x too large; unit risk must be redefined, and the choice (risk per unit vs per stack) is a design parameter, not a Turtle fact.

### Gaps (updated, remaining after third pass)
- Kaminski-Lo propositions and Bailey/Lopez de Prado formula derivation (rate-limited / SSRN not retrievable).
- Primary Turtle, Faith, Livermore, Darvas, Minervini, Raschke texts.
- No tests on break-even stops (only a vendor claim), time stops, scaling out, stop-then-reversal frequency, swing-structure adds, Hurst/ER/breadth regimes, correlated-exposure caps, CTA trade distributions.
