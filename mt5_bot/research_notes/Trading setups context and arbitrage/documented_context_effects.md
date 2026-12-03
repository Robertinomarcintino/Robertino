# Documented context effects for retail CFD trading (catalogue, partial)

Date: 2026-12-03. Reading and note-taking only; no code or data run.

**Evidence labels (read first).** Fetching worked for only one host (mql5.com). Every other host failed DNS resolution (alexandria.unisg.ch, libertystreeteconomics.newyorkfed.org, skidmore.edu). Full text read: ONE page, a blog replication on mql5.com (a practitioner source, not independent). Everything else is from WebSearch result summaries (search-engine paraphrase of abstracts or pages), which are not the papers. All figures below must be checked against the original before use. About 16 tool calls were used, so large parts of the brief were NOT searched; they are listed under Gaps in each section and in the final section. Entries already in /home/user/Robertino/mt5_bot/library/01_literature_survey.md are not repeated except where this pass added new evidence (decay, replications).

Tags: [T] tested result with figures in the source (as summarised), [C] claim without figures, [P] practitioner or vendor.

---

## 1. Time-of-day and session effects (overnight drift, intraday momentum, FX fixes)

### Takeaway
The overnight drift (Boyarchenko-Larsen-Whelan) is small (about 3.6 percent a year), concentrated at the European open, and a July 2026 NY Fed follow-up says it was flat in 2021 to 2025. Intraday momentum (first half hour predicts last) has several supportive studies, but nothing found measures its decay, and one overnight-return variant fails out of sample. Month-end FX fix effects are documented, mostly 2013 to 2020 papers, with no tradable net figures found.

### Cited Findings
- Overnight drift [T]: average about 3.6 percent annualised over 1998 to 2019, with the largest positive returns between 2 a.m. and 3 a.m. US Eastern (European open); explained by market-maker inventory management, strongest after sell-offs and after larger end-of-day order imbalances; positive in 20 of 23 years and significant in 17 (2020 working paper) — [NY Fed Staff Report 917](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf), [Liberty Street 2021](https://libertystreeteconomics.newyorkfed.org/2021/05/the-overnight-drift-in-us-equity-returns). Read: search summary only.
- Overnight drift decay [T]: a July 2026 NY Fed follow-up is reported to say returns were flat at the European open in 2021 to 2025, because the link between closing imbalances and overnight returns weakened; same pattern in NQ and YM futures — [Liberty Street Economics tag page](https://libertystreeteconomics.newyorkfed.org/tag/overnight-traders). Read: search summary only; I did not see the follow-up itself.
- Commercial products (NightShares ETFs, 2022) hold index futures from the US close to the US open — same search results [C: existence of product only, no performance seen].
- Intraday momentum, Gao-Han-Li-Zhou [T]: first half-hour return predicts last half-hour return on the S&P 500 ETF 1993 to 2013; out-of-sample R-squared 1.2 percent using the first half-hour return alone — [Gao et al. working paper (nd.edu)](https://www3.nd.edu/~zda/intramom.pdf). Summary only.
- Baltussen et al. [T]: intraday momentum across asset classes over about 45 years (1974 to 2020), described as robust over time in the sample — same search; this paper is already in the earlier survey (R5). It reports the effect "robust" but no post-publication decay test was seen.
- Replication across 16 developed markets [T]: significant first-to-last half-hour predictability in 12 of 16 markets, in- and out-of-sample in most — [search result, Nottingham repository file](https://nottingham-repository.worktribe.com/OutputFile/5273196); I did not confirm this is the file with that result; treat attribution as uncertain.
- Counter-evidence [T]: a Journal of Futures Markets 2022 paper on an overnight-return variant of intraday momentum reports predictability disappears out of sample — [RePEc record](https://econpapers.repec.org/RePEc:wly:jfutmk:v:42:y:2022:i:12:p:2218-2234). Summary only; the exact claim (variant tested) not verified.
- Noise-area intraday momentum on SPY, Zarattini-Barbon-Aziz (SFI 24-97) [T, vendor-hosted summary]: 2007 to early 2024, total return 1,985 percent net of assumed costs, 19.6 percent annualised, Sharpe 1.33, max drawdown about -25 percent. Noise area = open times (1 +/- average move up to that minute over 14 prior days). In-sample, ETF with leverage assumptions not seen; no independent replication found — [Concretum summary](https://concretumgroup.com/beat-the-market-an-effective-intraday-momentum-strategy-for-sp500-etf-spy/), [SFI page](https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy). Summary only.
- Month-end FX fix [T]: the WM/Reuters 4 p.m. London fix uses a window of about one minute (sampled each second); pre-fix USD/GBP moves at month-end reach the 95th percentile six times more often than normal; rates partly reverse after the fix, more so at month-end; hedging by international equity managers is the proposed cause, and equity appreciation over the month predicts currency depreciation before the fix — [MPRA 60171](https://mpra.ub.uni-muenchen.de/60171/1/MPRA_paper_60171.pdf), [BIS Mueller slides](https://www.bis.org/events/221213_bis_bdi_ecb_exchange_rates/mueller.pdf), [Norges Bank Panagiotou](https://www.norges-bank.no/contentassets/619c8b75e1ed4ba691e8ad6a006855e6/39-panagiotou---the-wmr-fix-and-its-impact-on-currency-markets-.pdf). Summaries; which paper gave which number is not separable from the summary.
- CME commentary on month-end FX flows (2026) — [CME](https://www.cmegroup.com/news/2026/month-end-fx-flows-how-to-prepare.html) [P, trading suggestions, no figures seen].

### Inferences
- The overnight drift is a futures-hours effect at about 02:00 to 03:00 ET. Even before its fade, about 3.6 percent a year is below typical CFD cost plus financing for a daily trade; combined with the 2021 to 2025 flat result, it looks not worth testing except as a decay check.
- Gao et al. predictors are testable from M15/H1 bars (first-block return, last-block return), but exact block definitions need the paper. Result is plausible but the only decay-relevant evidence found is negative (the overnight variant).
- The month-end fix move is a window of minutes; a retail CFD spread plus execution lag may swamp it. No net-of-cost figure was found.

### Gaps
- Not searched or not found: Breedon-Ranaldo size and cost; gold intraday around the London fixes (only the survey's Caminschi-Heaney); day-of-week and turn-of-month figures (survey R13 only); European/pre-open effects in index futures; any retail CFD cost discussion for these effects.
- Could not read the NY Fed 2026 follow-up, so its exact figures and sample are unknown.

---

## 2. Event context (pre-FOMC drift, post-announcement, macro days, earnings, rebalancing)

### Takeaway
The pre-FOMC drift (about 20 bp in 24 hours in the original sample) has weakened: Kurov-Wolfe-Gilbert report it essentially disappeared after 2015, while the NY Fed 2018 update found it persists post-2011 only on meetings with a press conference. No 2024 to 2026 test of revival was found.

### Cited Findings
- Original [T]: average pre-FOMC S&P 500 excess return about 20 bp in the 24-hour window; no comparable effect in fixed income — via [Liberty Street 2018](https://libertystreeteconomics.newyorkfed.org/2018/11/the-pre-fomc-announcement-drift-more-recent-evidence.html) (search summary).
- NY Fed update (Lucca-Moench, 2018) [T]: large excess returns continue post-2011 only for meetings with a press conference by the Chair; none on days without; authors call it a puzzle — same link.
- Kurov-Wolfe-Gilbert (Finance Research Letters, 2020, "The disappearing pre-FOMC announcement drift") [T]: drift essentially disappeared after 2015 with and without press conferences; attributed to lower uncertainty — [Skidmore PDF](https://www.skidmore.edu/economics/documents/KurovWolfeGilbert-TheDisappearingPre-FOMC-Announce-Drift-200914.pdf) (could not open; from search summary). The two results conflict in what happens after 2011; I could not reconcile their sample ends.
- Long Treasuries show a drift tied to macro/policy uncertainty the day before announcements — [SJTU paper](https://en.saif.sjtu.edu.cn/junpan/FOMC_new.pdf) [working paper, summary only].
- A 2026 Fed FEDS paper on the FOMC cycle in stock returns exists — [FEDS 2026-023](https://www.federalreserve.gov/econres/feds/files/2026023pap.pdf); only the introduction surfaced, findings unknown.
- Earnings/PEAD: no new search done this pass; see survey R16, R17, R81 (disputed: "dead since 2006" vs "alive" claims).

### Inferences
- With about eight events a year and a decay claim after 2015, any retail test has under about 80 post-2015 events; statistical power is poor, so only a very large effect could be detected.

### Gaps
- Not searched: NFP/CPI day behaviour, post-announcement drift in FX/indices, index rebalancing/inclusion effects, earnings-gap behaviour in single shares. No sources read.

---

## 3. Opening-range and breakout methods

### Takeaway
The stocks-in-play opening range breakout (Zarattini-Barbon-Aziz) reports large net results on US shares, but an independent-looking blog replication on five index CFDs finds the gross edge reproduces and net of spread and slippage is about zero. This is directly relevant to a retail CFD account.

### Cited Findings
- Stocks-in-play ORB [T, working paper, via secondary summaries]: 5-minute opening range breakout on more than 7,000 US stocks; restricted to "stocks in play" by relative volume (first-5-minute volume divided by the average of the same window over the prior 14 days, at least 100 percent, top 20 by relative volume), plus price above 5 dollars, average daily volume at least 1,000,000 shares, ATR above 0.50; top-20 portfolio total net performance over 1,600 percent, Sharpe 2.81, annualised alpha 36 percent — [SFI RP 24-98 via ideas.repec](https://ideas.repec.org/p/chf/rpseri/rp2498.html), [QuantConnect research reimplementation](https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/). Figures from a search summary; sample period not seen.
- QuantConnect smaller-universe reimplementation: Sharpe 2.237, probabilistic Sharpe 97 percent [P, community]; a forum user who paper-traded it reports slippage at the open (stop orders, small caps) makes results much less appealing [P, anecdote] — same link.
- Original ORB on QQQ [per the earlier survey R73]: 33.2 percent versus 14.9 percent annual growth, zero slippage; the replication below states this includes 4x leverage and no spread.
- Replication on five index CFDs [T, read in full, author-run, not independent]: rule = direction of first 5-minute candle, enter at open of second, stop at far side of first candle, target 10x risk or session close; NQ, SPX, Dow, DAX, FTSE; January 2015 to June 2026, about 2,899 to 2,937 sessions each. Gross R per trade / net R: NQ +0.131 / +0.002 (t 0.0); SPX +0.119 / -0.081 (t -1.6); Dow +0.048 / -0.081 (t -1.9); DAX +0.116 / -0.038 (t -0.8); FTSE +0.050 / -0.079 (t -1.8). Round-trip costs assumed in index points: NQ 2.5, SPX 0.8, Dow 4.0, DAX 2.5, FTSE 1.5, estimated at 6 to 12 percent of risk per trade. Rule minus random direction net: NQ +0.124 (t 2.1), DAX +0.128 (t 2.5), FTSE +0.106 (t 2.0), SPX +0.092 (t 1.2), Dow +0.021 (t 0.4). Negative in all markets 2015 to 2017; out-of-sample 2021 to 2026 NQ at best +0.06 R. Futures with commission only not tested — [mql5 blog](https://www.mql5.com/en/blogs/post/776235).
- Donchian/Turtle, volatility-contraction breakouts, Crabel: not searched. See the survey's Brock-Lakonishok-LeBaron and Park-Irwin entries for generic technical-rule evidence.

### Inferences
- For a CFD account the stocks-in-play filter is the part that could differ from the index result, but it needs per-share relative volume at the open; tick volume on CFD share bars is a proxy of unknown quality (see survey R49).
- The replication's costs (6 to 12 percent of risk) match the survey's conclusion that spread-sized edges disappear.

### Gaps
- Could not open any SFI paper PDF (host blocked); exact period, commission and slippage assumptions of the stocks-in-play paper are unknown. No independent replication of the stocks-in-play result on non-US shares found.

---

## 4. Volatility state as context

### Takeaway
Not searched in this pass beyond the Maurer dealer-gamma paper below; Moreira-Muir, Cederburg and Harvey et al. are already in the survey (C12).

### Cited Findings
- Dealer gamma and low-VIX regimes [T, working paper, summary]: a 2026 out-of-sample test (M. Maurer, hosted by OptionMetrics) finds dealer gamma carries information about the size of overnight gaps only in low-VIX regimes — [OptionMetrics](https://optionmetrics.com/?p=3289). Summary only; page content not read.

### Inferences
- None beyond Section 5.

### Gaps
- No search on VIX level or term-structure conditioning, trend versus mean reversion by volatility regime, or effects after extreme range days.

---

## 5. Positioning and flow data (COT, retail sentiment, gamma, 0DTE, dark pools)

### Takeaway
No credible tested evidence was found for broker retail sentiment as a contrarian signal; the only statement is from the broker side and cuts against it. COT positioning shows mostly weak return prediction (positions follow returns). Dealer gamma has practitioner support and one narrow out-of-sample test; all need data a plain MT5 bar feed lacks.

### Cited Findings
- Retail FX sentiment [C/P]: FXCM publishes its retail positioning and promotes it as contrarian, but is reported to concede most contrarian trades would have closed at a loss because the retail crowd is right more often than wrong; FOREX.com says the data covers one broker's clients only — [Yahoo/FXCM article](https://ca.finance.yahoo.com/news/retail-crowd-flips-positioning-gbp-141000680.html), [FOREX.com](https://www.forex.com/en/news-and-analysis/how-to-use-market-sentiment-in-forex-trading/?amp=true). No backtest with figures found. Wording of the FXCM concession is from the search summary; verify.
- COT: a study of ten agricultural futures finds very little evidence that trader positions lead returns, and substantial evidence that traders respond to price changes — [JARE 2009](https://ageconsearch.umn.edu/record/54547/files/JARE_Aug09__04R_pp276-296.pdf); S&P 500 futures study reports some out-of-sample short-term predictability by speculators and small traders (source not identified in summary) — [Penn pdf](https://www.cis.upenn.edu/~mkearns/finread/how_to_time_commodity_market.pdf) [uncertain attribution]; 2022 paper on 23 commodities shows non-commercial positions are predictable from past returns out of sample (positions follow returns) — [ZHAW](https://digitalcollection.zhaw.ch/bitstream/11475/26934/3/2022_Boos-Grob_Tracking-speculative-trading.pdf). Summaries only.
- Dealer gamma (GEX) [P]: SqueezeMetrics deck says absolute SPX moves are stifled at positive gamma extremes and largest at negative gamma — [Scribd copy](https://www.scribd.com/document/440993965/Gamma-Hunting) (non-peer-reviewed, method unseen). Risk.net: volatility highest near zero gamma, but volatility stayed low in a year with gamma lower than 2018 to 2019; half of S&P 500 options volume is now 0DTE — [Risk.net](https://www.risk.net/investing/7954930/gamma-zero-an-overlooked-signal-of-volatility-is-flashing-red), [Risk.net 0DTE](https://www.risk.net/markets/7960641/traders-dredge-0dte-data-for-intraday-gamma-insights). Summaries only.
- Data required (from my own knowledge, not searched): gamma needs options open interest by strike (OPRA via vendors such as SqueezeMetrics, SpotGamma, OptionMetrics) — unverified here, prices and vendors not checked.
- Dark pools: not searched.

### Inferences
- Retail-sentiment and gamma levels cannot be computed from bars; COT is weekly and public (CFTC) so only a lag-based test fits.

### Gaps
- No academic test of broker retail positioning found (a better search would target papers using broker or order-book data); no dark-pool, 0DTE return-impact, or cost-of-data information.

---

## 6. Mean reversion with context (no-news reversal, RSI(2), gap fades)

### Takeaway
Reversals after no-news moves and continuation after news is supported by several papers (summaries); vendor RSI(2) tests show a high win rate but underperformance of buy-and-hold in 2016 to 2026; gap fades not searched.

### Cited Findings
- Chan (2003, Journal of Financial Economics 70) [T, summary]: no-news stocks tend to reverse the next month, linked to excess volume and volatility; drift after bad news — [RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:70:y:2003:i:2:p:223-260).
- Boudoukh-Feldman-Kogan-Richardson [T, summary]: reversals of about 80 bp on no-news and unidentified-news days; continuation on identified-news days — [AQR copy](https://www.aqr.com/-/media/AQR/Documents/AQR-Insight-Award/2013/WhichNewsMovesStockPrices_Boudoukh_Feldman_Kogan_Richardson.pdf).
- Tetlock draft [T, working paper]: for small and illiquid shares volume-induced reversal on non-news days, volume-induced momentum on news days — [NBER conf PDF](https://projects.nber.org/confer/2009/MMf09/Tetlock.pdf). Volume-reversal literature is mixed (Conrad et al. 1994 vs Cooper 1999, via the same results).
- Lu-Wang-Wang (as summarised): continuation after extreme negative shocks, reversal after extreme positive shocks when no news — attribution as given in search summary; paper not identified.
- RSI(2) [P/vendor]: Backtrex test October 2016 to October 2026: win rate 71.2 percent over 73 trades, total return +18.1 percent versus +255.4 percent buy and hold, average win 1.22 percent versus average loss 2.10 percent — [Backtrex](https://backtrex.com/en/backtests/connors-rsi-2-sp-500). A Substack post claims it held 17 years out of sample, better with a VIX filter [P] — [algotr](https://algotr.substack.com/p/this-simple-mean-reversion-strategy). No peer-reviewed test found (consistent with survey section 5).
- Quantpedia pages: the search did not return any Quantpedia page for RSI(2).

### Inferences
- "News versus no news" cannot be built from bars; a gap-and-volume proxy would not separate them (agrees with survey C15). Since shares of single-name CFD require a news feed, this is a data gap, not a bar-test.

### Gaps
- Gap fades (no search); no costs discussed in any of these summaries.

---

## 7. Crypto (weekend, time of day, momentum)

### Takeaway
Bitcoin calendar effects are not persistent across time; only weekend volume/volatility dampening is consistent. No test of crypto intraday momentum found this pass; survey C16 holds time-series momentum entries.

### Cited Findings
- Baur et al. 2019, Finance Research Letters 31: over 15 million observations from seven exchanges; time-specific anomalies in returns but none persistent over time; lower weekend volume, higher Monday returns — [RePEc](https://econpapers.repec.org/RePEc:eee:finlet:v:31:y:2019:i:c:p:78-92), [UWA record](https://research-repository.uwa.edu.au/en/publications/bitcoin-time-of-day-day-of-week-and-month-of-year-effects-in-retu/) (abstract-level).
- Jahanshahloo-Corbet-Oxley 2022: NYSE trading hours lead Bitcoin activity; effect diminishes at weekends — [Cardiff repository](https://orca.cardiff.ac.uk/151082/1/1-s2.0-S1544612322003269-main.pdf) (summary).
- A GARCH dummy study finds no classical day-of-week effect in returns but lower risk at weekends; another finds Monday (10 percent), Tuesday and Sunday (1 percent) effects — [AUT Applied Finance Letters](https://ojs.aut.ac.nz/applied-finance-letters/article/download/266/85), [Quantpedia calendar page](https://quantpedia.com/are-there-any-simple-calendar-effects-in-bitcoin-market/?a=6080). Results conflict; sample periods not seen.

### Inferences
- Time-of-day and weekday effects in crypto are unstable; any CFD test needs the survey's high crypto holding fees.

### Gaps
- No size, no cost figures, no crypto intraday momentum test found.

---

## 8. Retail CFD costs: which effects can survive

### Takeaway
Only one source in this pass discussed costs against a CFD-type rule (the ORB index replication): gross edge about +0.05 to +0.13 R became -0.08 to +0.002 R net. For all others the source costs were not seen.

### Cited Findings
- See Section 3 (mql5 replication) for the one costed result.
- Overnight drift 3.6 percent a year and pre-FOMC 20 bp per event (Sections 1, 2): no cost discussion seen in summaries.

### Inferences
- A 20 bp event move and a 3.6 percent annual drift are small next to a typical index CFD round trip, so these are low priority for testing.

### Gaps
- No source's own cost discussion was read for any effect other than the ORB blog.

---

## 9. Not covered in this pass (for the lead)
Not searched at all: Donchian/Turtle modern performance, volatility-contraction breakouts, Crabel, VIX conditioning, volatility-regime trend versus mean reversion, extreme-range-day effects, gap fades, index rebalancing, earnings-announcement gaps in shares, NFP/CPI day behaviour, dark pools, 0DTE flow tests, day-of-week/turn-of-month figures, gold fix patterns, McLean-Pontiff specifics, data-vendor prices. Hosts that failed to resolve and would have to be allowed for full-text reading: alexandria.unisg.ch, libertystreeteconomics.newyorkfed.org, skidmore.edu (and likely other university/SSRN hosts, since the earlier survey found the same).

---

# Second pass

Date: 2026-12-03. **Full-text verification failed.** The coordinator said arxiv.org, nber.org, ideas.repec.org, papers.ssrn.com, newyorkfed.org, libertystreeteconomics.newyorkfed.org, alexandria.unisg.ch and cxoadvisory.com were open. In this session every one of them (and www3.nd.edu) failed DNS resolution ("getaddrinfo ENOTFOUND", 10 attempts, one per host). Those hosts have to be allowed in the session network settings; I did not retry. Only mql5.com worked (first pass). Consequences:
- **No first-pass figure could be verified against full text, and none was found contradicted.** Every first-pass figure keeps its label "search summary" (or "full text" for the mql5 blog only). Nothing was corrected.
- New entries below are all **search summary** unless stated; search-result pages were not opened. Source quality is flagged per entry.

## A. Items from the first-pass priority list (still unverified)

| Item | Status after second pass |
|---|---|
| Overnight drift, NY Fed SR 917 and 2026 follow-up (2021-25 flat) | Not verified. Search summary only. A new search result (gap-fade query) also lists SR 917 and says it finds US equity returns "large and positive during European opening hours" (consistent with first pass). Follow-up still unseen. |
| Pre-FOMC drift and updates | Not verified. Kurov et al. and NY Fed 2018 conflict on the post-2011 sample (unresolved). |
| Gao-Han-Li-Zhou; multi-market replication | Not verified. www3.nd.edu blocked. Attribution of the 16-market result still uncertain. |
| SPY noise-area strategy; stocks-in-play ORB (costs) | Not verified. Cost assumptions of both papers still unknown. Only the mql5 blog states costs (first pass). New in a gap-fade search result: a QuantConnect forum post titled as an opening range breakout on Nasdaq-100 futures, pre-registered and replicated with real orders, that "failed out of sample" (title only; content not read) [P]: https://www.quantconnect.com/forum/discussion/21814/opening-range-breakout-on-nasdaq-100-futures-pre-registered-replicated-with-real-orders-failed-out-of-sample/. The same results mention Sharpe -0.31 out of sample and a vendor data issue in the opening-bar volume in 2025 (summary only). |
| Breedon-Ranaldo | Search summary (SNB WP 2011-04, QMUL 2012 version): currencies tend to weaken in home trading hours; participants net buy foreign currency in own hours; single market maker data Jan 2005 to May 2007 corroborates; for EUR/USD a simple profitable strategy is reported, and a separate summary says only EUR/USD was net profitable after bid-ask spreads. Follow-up Krohn-Mueller-Whelan (2018 draft) summary: positive average returns from being long foreign currencies arise almost entirely in US main trading hours; a thesis finds USD appreciated in US hours against most G10 currencies, yen the exception. Sources: https://www.snb.ch/en/mmr/papers/id/working_paper_2011_04, https://www.qmul.ac.uk/sef/research/workingpapers/2012/items/694.html, https://acfr.aut.ac.nz/__data/assets/pdf_file/0007/190753/Krohn_Mueller_Whelan_Jun2018_FXPremiaAroundTheClock.pdf, https://cxoadvisory.com/currency-trading/daily-currency-exchange-pattern (summaries). Size in pips and costs not seen. Note: the only cost remark (only EUR/USD net positive after spread) suggests most pairs fail the spread test; this is a second-hand summary. |
| Month-end fixing | Not verified; same summaries as first pass. |

## B. Effects not searched in the first pass (all search summary)

### B1. Donchian / Turtle channel breakouts
- No quantified post-2000 performance found. Results were TradingView scripts, blogs and educational pages; one Substack backtest of the original 20-day breakout, 10-day exit, ATR stop on 40+ futures shows rules but the numbers were not visible; an educational page claims trend following degraded after 2000, attributes it to noise, cites no data [C/P]. A 2005 Cruset study on Donchian systems on futures portfolios exists (pre-dates the period) — https://roguequant.substack.com/p/i-backtested-the-legendary-turtle, https://c.mql5.com/forextsd/forum/63/trend_following_-_jose_cruset.pdf.
- Costs: none seen. The survey (R50-R56) remains the credible record for technical rules: decay and cost sensitivity.

### B2. Narrow-range (NR4/NR7, Crabel) and volatility-contraction breakouts
- Rule: NR7 = day with the narrowest range of the last 7; trade a break of its high/low next day (term from Crabel's book, per a TradingView page). No independent systematic test found. A Quantified Strategies page shows a GLD price-compression equity curve 2006 to 2026 without figures visible [P]; one user chart note says breakouts against the SMA fade faster [anecdote]; a source warns that illiquid securities produce unrealistic backtests because of spread differences — https://quantifiedstrategies.substack.com/p/price-compression-trading-strategy, https://www.luxalgo.com/library/indicator/nr4-nr7-with-breakouts.md.
- Verdict: claim only, no tested figures. Computable from D1/H1 range bars.

### B3. VIX level, term structure, volatility regime
- NBER w24575 (summary) [T]: volatility is mean-reverting, but regressions of VIX-futures returns on the VIX level show no excess returns; lagged-return slopes at daily, weekly, monthly horizons are indistinguishable from zero; time-series momentum looks suggestive at lookbacks under six months before risk adjustment and costs — https://www.nber.org/papers/w24575.pdf.
- Johnson (working paper) [T, summary]: VIX alone has little power for S&P 500 returns; the VIX term structure predicts next-quarter S&P 500 returns, incrementally, for holding periods of one month to one year — https://www.bauer.uh.edu/departments/finance/documents/seminars/Johnson_020712.pdf. Predictive size not seen.
- Risk.net (summary): VIX futures curve mean-reverts to contango (spot about 12%, long futures about 20%, 2006-2017); static short-volatility ETP strategies profitable long-term but Sharpe below 0.5; University of Minnesota thesis: roll-down is the largest source of negative VIX-futures returns — https://www.risk.net/journal-of-investment-strategies/5460971/statistics-of-vix-futures-and-their-applications-to-trading-volatility-exchange-traded-products.
- Alpha Architect (practitioner, ETF proxy): momentum lookback changes with the VIX regime (slower in low volatility, faster when high); not a futures test — https://alphaarchitect.com/vix-trend-following-out-of-sample/.
- Data: VIX and VIX futures are not in a bar feed except as a CFD (survey: from 2020 only); the term structure needs futures prices (CBOE data).
- Costs: not discussed in these summaries beyond the NBER remark that momentum results are before costs.

### B4. Gap fades and gap continuation
- Grant-Wolf-Yu (2005) [T, as cited secondhand]: US stock index futures over 15 years show intraday reversals, stronger after large positive opens; authors could not conclude exploitable profits. Yuan (2015) reports reversals after large opening moves (secondhand via a Brunel paper). A 2023 MDPI study uses 5-minute data on DJIA, NASDAQ and DAX 2013-2023 on weekend gaps — https://bura.brunel.ac.uk/bitstream/2438/25828/5/FullText.pdf, https://mdpi.com/1911-8074/18/3/132. Search summary; results of the MDPI paper not seen.
- Practitioner: ES fill rates by gap size (about 43% for 15 to 20 point gaps) from a NexusFi article, unverified; a dev.to claim that the gap-fade t-statistic has decayed has no data and is disregarded; "Fading the Gap" ES 2002-2004 gives points with no test [P] — https://nexusfi.com/a/strategies/gap-trading-futures, https://mypivots.com/gapfill.
- Verdict: academic evidence points to reversal after large opening moves but profitability unresolved; the programme's own S10 session gap fill test already exists. Gap size and open time are computable from bars.

### B5. Earnings gaps and post-earnings drift
- Search summary: a recent event study of S&P 500 stocks finds fast announcement-day price discovery and drift faded since 2010 for large caps; earlier work finds smaller drift for large firms and longest persistence in the smallest NYSE stocks; UCLA brief: a 2022 paper argued drift vanished from non-microcap stocks by 2006, a later replication with data to 2024 finds drift exists but did not filter microcaps (so the dispute persists) — https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again, https://repositorio.ucp.pt/bitstreams/c9033501-675d-4fda-a389-c1b18a4ffc6a/download. 2024 AEA paper on 357 S&P 500 firms 2010-2021: earnings-announcement risk premia — https://aeaweb.org/conference/2024/program/paper/5GGEki7i. No gap-continuation test with figures found.
- Data: earnings dates and surprises are not in bars.

### B6. Macro release days (NFP, CPI)
- CXO Advisory summary [T, 2007 study]: 164 announcements, Feb 1994 to Sep 2007; change in non-farm employment explains about 2% of S&P 500 variation over the two days after; two-day average return 0.08%; conclusion: not enough to justify trading — https://cxoadvisory.com/economic-indicators/are-monthly-non-farm-employment-announcements-tradable-events. Cenesizoglu (2010): reaction differs by portfolio and cycle (summary). LSEG (practitioner): E-mini index reactions measured in a 5-minute window differ by index — https://lseg.com/en/insights/data-analytics/economic-surprises-how-they-impact-different-equity-indices. ETFdb (2015, practitioner): no consistent SPY pattern on release days.
- No post-2015 peer-reviewed drift test found. CPI: nothing found. Needs a release calendar and consensus data (public calendars exist; consensus from data vendors).

### B7. Day-of-week and turn-of-month
- Han-Han-Tian, Finance Research Letters 2025 (abstract only, via search summary): the turn-of-month effect disappears in data after 2001 — https://ideas.repec.org/a/eee/finlet/v71y2025ics1544612324014909.html. Day-of-week effect described as diminishing in later periods (thesis-level sources) and a 2000-2019 thesis finds turn-of-month negative in that sample. Persistence reported for some BRICS markets (2018-era) — https://core.ac.uk/download/234039115.pdf. This agrees with the programme's own M2 result.
- Costs: none discussed; for index CFDs a one-day effect of a few basis points is below typical round-trip cost (inference).

### B8. Gold and the London fix
- Copenhagen Business School master's thesis [P/thesis, search summary]: "hat-shaped" intraday pattern, gold drops around fix times in years of alleged manipulation; Sharpe ratios strong only before transaction costs — https://research.cbs.dk/en/studentProjects/gold-price-dynamics-around-the-clock/.
- NYU working paper on silver: 10 to 12 bp downward bias around the fixing — https://www.stern.nyu.edu/sites/default/files/assets/documents/Any%20Silver%20Linings%20-%20WORKING%20PAPER%20-%2020140707%20-%20Merged.pdf (summary; attribution of the number to this paper uncertain).
- Hauptfleisch-Putnins-Lucey (JFM 2016): price discovery shares between London and New York vary through the day and year (1997 to 2014). Awartani et al. 2024: gold takes more than five minutes to adjust to FOMC announcements.
- Verdict: no peer-reviewed study confirms a tradable fix pattern. The old London fix (replaced 2015, per survey) means historical patterns may not apply.

### B9. Dealer gamma, 0DTE, options walls
- 0DTE volume vs volatility (summary): Utah paper, five-minute S&P data, one standard deviation more 0DTE volume goes with about 14% higher daily S&P volatility; NYU study (2012-2024) links short-dated options volume to higher 30-day volatility expectations, weaker at 7 days; Cboe (an interested party) finds no rise in intraday gap moves; a 2026 Princeton senior thesis finds the canonical gamma-hedging feedback adds no meaningful predictive power for intraday variance — https://www.stern.nyu.edu/sites/default/files/2026-06/Glucksman_SiddheshDalvi_HenryLaFond.pdf, https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options, https://theses-dissertations.princeton.edu/entities/publication/61115cd1-cb09-4a8b-9230-ff488fc2a386. Results are mixed; mostly working papers and one thesis.
- Data and vendors: unchanged from first pass. I did not find prices; any vendor name given earlier is from my own knowledge and unverified.

### B10. Dark pools
- Mixed (search summary): short-sale predictability weaker in dark pools than on exchanges (20-day underperformance 0.89% exchange vs 0.53% dark, one paper); large dark-pool volume share linked to lower subsequent returns in one study; a crossing-network study reports 8.6 bp over 30 minutes for a strategy long buyer-driven and short seller-driven trades; block trades in the dark show no harm to price discovery (Melbourne). Mostly working papers — https://www.sec.gov:443/divisions/riskfin/seminar/nimalendran090612.pdf, https://www.mit.edu/~zhuh/Zhu_darkpool_RFS.pdf.
- Data: dark-pool prints come from FINRA ATS/TRF data (US only, delayed) or vendors; not usable for a CFD bar feed. Prices not checked.

## C. Cost survival (item 3)
Only two entries carry source cost figures: the ORB index replication (first pass: net about zero or negative; costs 6 to 12% of risk), and the gold-fix thesis (Sharpe positive only before costs). Breedon-Ranaldo: only EUR/USD net positive after bid-ask (secondhand). For every other effect, the summaries gave no cost discussion; I did not compute any. By the sources' own magnitudes, effects of a few basis points per event or 3 to 20 bp per window (turn-of-month, NFP two-day 0.08%, pre-FOMC 20 bp, silver fix 10 to 12 bp, 8.6 bp per 30 minutes in crossing network) are comparable to a retail index/FX CFD round-trip cost (inference; no cost figure was seen in the sources).

## D. Updated "not covered" list
Still not covered: any full-text verification (hosts blocked); NY Fed 2026 follow-up details; exact test definitions and cost assumptions in Gao et al., Baltussen et al., Zarattini et al. (both); Breedon-Ranaldo sizes in pips; Krohn-Mueller-Whelan fix windows and sizes; vendor prices for options and dark-pool data; CPI-day behaviour; index rebalancing; post-publication decay figures by effect (McLean-Pontiff specifics); crypto intraday momentum.
