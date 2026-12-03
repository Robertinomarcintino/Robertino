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
