# Arbitrage and market-neutral methods on a single retail MT5 CFD account (2026)

Read-status of sources (applies to the whole file): every source below was read as a WEB SEARCH SUMMARY ONLY. All WebFetch attempts failed (arxiv.org, www.nber.org, ideas.repec.org, fusionmarkets.freshdesk.com did not resolve: hosts are outside the session's allowed network domains). No full text or abstract was opened. Figures are therefore as relayed by the search summary; verify against the primary paper before use. About 15 tool calls were used; several key questions are thinly covered (see Gaps). Text in "Inferences" is my reasoning, not sourced. Nothing here is a tested result of this project; all "tested figures" are third-party published figures.

## 1. Pure arbitrage (triangular FX, latency, cross-broker, CFD vs future/ETF) and broker terms

### Takeaway
Triangular FX arbitrage exists only at millisecond scale on executable interbank quotes and has shrunk over time; it is not capturable at retail latency. Latency arbitrage is explicitly prohibited by broker terms and brokers void profits and close accounts for it, with ombudsman decisions upholding this in at least one case. Verdict: NOT FEASIBLE for this account type; bars cannot test it.

### Cited Findings
- Fenn/Howison-type study of executable spot prices: opportunities exist but most are brief and small; more opportunities with shorter durations in liquid hours; earlier studies on indicative quotes overstated them (search summary of "The Mirage of Triangular Arbitrage") — [arXiv 0812.0913](https://arxiv.org/pdf/0812.0913)
- Ito, Yamada, Takayasu, Takayasu (NBER, EBS firm quotes): profitable triangular opportunities became less frequent and shorter-lived in later years, attributed to algorithmic trading — [NBER w18541](https://www.nber.org/papers/w18541.pdf)
- Gradojevic, Erdemlioglu, Gencay (ultra-high-frequency data): roughly 80-100 opportunities per day, durations about 100-500 ms — [search summary listing](https://www.nber.org/system/files/working_papers/w26706/w26706.pdf) (attribution of this figure to that exact URL is uncertain; the search summary did not tie it to a URL)
- Crypto (Binance) triangular study: 4,879 candidate opportunities in one week, but after execution latency most were unprofitable — [search summary](https://arxiv.org/pdf/0812.0913) (source URL not confirmed; treat as unverified)
- Broker clauses: one clause called latency arbitrage "strictly forbidden" and a "material breach"; FXDD reserves the right to revoke transactions relying on price latency arbitrage — [Law Insider clause samples](https://www.lawinsider.com/clause/prohibited-trading-techniques)
- A prop-firm policy defines latency arbitrage as exploiting delays between data feeds or between a broker's feed and execution servers, and bans HFT/tick scalping — [OnlyFunds FX](https://intercom.help/onlyfundsfx/en/articles/11117308-latency-arbitrage-prohibition)
- Brokers say detection is a major part of risk management; some prohibit, others allow with restrictions — [daytrading.com](https://www.daytrading.com/safety/price-feed-latency-arbitrage), [LiquidityFinder](https://liquidityfinder.com/insight/other/latency-arbitragein-forex-trading-easy-profits-not-really)
- UK Financial Ombudsman decisions: in one case LCG cited an abusive-conduct/latency clause, voided a profitable trade and closed the account; in another IG had discretion to void trades and its latency-abuse criteria were found reasonably applied, the presence of some losing trades not proving absence of abuse — [DRN-4175490](https://www.financial-ombudsman.org.uk/decision/DRN-4175490.pdf), [DRN-4497374](https://financial-ombudsman.org.uk/decision/DRN-4497374.pdf) (summary-level; which decision is which case not confirmed)
- Anecdotal (one-sided forum posts, unverified): IC Markets voiding a roughly USD 69k CPI-release profit via "Voided Trades Adj" and closing accounts — [Forex Peace Army](https://www.forexpeacearmy.com/community/threads/ic-markets-voided-my-69-425-cpi-profit-looking-for-opinions-and-similar-experiences.89792/)
- Fusion Markets help page "do you allow arbitrage" exists but could not be read — [link](https://fusionmarkets.freshdesk.com/support/solutions/articles/51000308112-do-you-allow-arbitrage-)

### Inferences
- Within one broker's own quotes, triangular arbitrage (EURUSD x GBPUSD vs EURGBP) is closed by the broker's own cross construction and by spreads; each leg costs spread plus commission, which exceeds sub-pip mispricings that last under 500 ms. Not sourced; plausible from the cited durations.
- Latency/slow-feed arbitrage, broker-to-broker arbitrage and CFD-vs-future/ETF arbitrage all require either a second feed or second broker, speed beyond a VPS retail connection, and are exactly what the clauses target. Excluded; described only to explain exclusion.
- Bars (M15+) cannot test any of this: the effect lives at ms scale and in bid/ask quotes.
- Verdict: triangular = not feasible; latency = not feasible and prohibited; cross-broker = not feasible (needs second broker, treated as prohibited abuse by many terms); CFD vs future/ETF = not feasible (no access to the underlying at the same time; broker's CFD price is derived from that future).

### Gaps
- No primary full text of Fenn et al., Ito et al., Foucault/Kozhan/Tham, Akram/Rime/Sarno was read; their exact figures and periods are unconfirmed.
- No verbatim wording from a specific large MT5 ECN broker's client agreement was obtained (only prop-firm and generic clauses).
- No evidence found on CFD-vs-future/ETF arbitrage by retail.

## 2. Swap / carry structures, dividends, financing asymmetries

### Takeaway
Plain positive-swap carry is legal but carries crash risk and the swap you see is net of broker markup; hedged two-broker or swap-free "swap arbitrage" is explicitly treated as abuse. Dividend adjustments are passed through economically neutrally, so exploiting them is not documented as viable. Verdict: plain carry = feasible with limits (testable on D1 with swaps); hedged swap arbitrage = not feasible/prohibited; dividend exploitation = not feasible.

### Cited Findings
- Carry crash risk: high-interest-rate currencies show negative skewness; carry unwinds when funding liquidity tightens and VIX rises (Brunnermeier, Nagel, Pedersen, 2008/09) — [NBER w14473](https://www.nber.org/papers/w14473)
- OANDA swap-free terms: may act where the account is abused by taking advantage of not paying swaps, "fraud, manipulation, cash-back arbitrage, carry trades" — [OANDA T&C](https://www.oanda.com/assets/documents/1182/OGM_-_Swap_Free_Accounts_-_Terms_and_Conditions_neACSEC.pdf) (via search summary)
- Brokers may revoke swap-free status on detecting non-hedging carry and retroactively bill swap (commentary, not primary terms) — [Hedged and Hidden, Finance Magnates](https://www.financemagnates.com/thought-leadership/hedged-and-hidden-the-coordinated-strategies-draining-retail-broker-pl/); also [IC Markets swap-free T&C](https://cdn.icmarkets.com/uploads/swap-free-terms-and-conditions-fsa.pdf) (unread)
- Cross-account hedging violations can lead to flagged/closed accounts and forfeited profits (one prop broker's help page) — [TradeX Mastery](https://intercom.help/tradexmastery-help-center/en/articles/12305957-what-happens-if-i-accidentally-hedge-across-two-accounts)
- Dividends: CFD holders get the economic effect of the underlying; index CFDs cash credit/debit based on index points dropped times units (OANDA example: 5 points x 20 units = 100 credited to long, debited to short) — [OANDA](https://help.oanda.com/au/en/faqs/dividend-adjustments-open-positions-index-cfds.htm)
- Pepperstone: cash adjustment reflects market conditions and withholding tax, so it may differ from the exact dividend — [Pepperstone](https://pepperstone.com/en-eu/support/how-does-pepperstone-handle-dividends-and-corporate-actions-1)
- Malta arbiter case OAFS 037/2020: client disputed a large dividend adjustment charged on short positions as retroactive; broker said it was current — [OAFS](https://financialarbiter.org.mt/sites/default/files/oafs/oafs-decisions/ASF%20037-2020%20-%20SV%20vs%20FXDD%20Malta%20Ltd%20as%20substituted%20by%20Triton%20Capital%20Markets%20Limited.pdf)
- Interactive Brokers may close positions before a corporate action if no fair adjustment is determinable — [IBKR](https://interactivebrokers.co.uk/en/trading/cfd-corp-actions.php)

### Inferences
- Triple-swap Wednesday: not documented in my sources; it is a charge for weekend days, not an edge. Test only as a cost term.
- Withholding-tax haircut on dividend adjustments for longs/shorts means a "dividend capture" via CFD is expected to lose a few percent of the dividend; unverified.
- Swap on a raw-spread account is nearly always net-negative in both directions after markup for most pairs; check today's swap table. A D1 carry basket can be tested on bars with swap data, but history of swap rates is not available (only today's), so the historic carry component cannot be backtested faithfully.

### Gaps
- No quoted wording from a large MT5 ECN broker on swap-rate asymmetry or on abuse of rollover.
- No evidence found for an actual documented dividend-adjustment exploit.
- Actual size of carry-strategy returns after costs not obtained.

## 3. Statistical arbitrage (pairs, baskets, cross-index, commodity spreads, FX triangles as spreads, crypto pairs)

### Takeaway
Classic pairs profits declined strongly between 1962-1988 and 2003-2009 in US equities; later replications are mixed. Gold-silver ratio mean reversion is claimed with cointegration support but backtests found are uncosted blog results. Verdict: feasible with limits and testable on H1/D1 bars, but with a low prior; spread cost on both legs and swaps on both legs are the key tests.

### Cited Findings
- Gatev, Goetzmann, Rouwenhorst (daily data 1962-2002): about 11% annualized excess return for top pairs portfolios — [NBER w7032](https://nber.org/papers/w7032), [RFS 2006](https://econpapers.repec.org/RePEc:oup:rfinst:v:19:y:2006:i:3:p:797-827)
- Do and Faff (2010): mean monthly excess return of top-20 pairs fell from 0.86% (1962-88) to 0.37% (1989-2002) to 0.24% (2003-09); worsening arbitrage risk explains up to 70% of the decline; performs well in turbulent periods — [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v66y2010i4p83-95.html), [EconPapers](https://econpapers.repec.org/RePEc:taf:ufajxx:v:66:y:2010:i:4:p:83-95)
- Yale senior essay (Zhu, 2024) reports a distance-based replication with 6.2% average annual excess return and robust last-20-years returns (student essay; snippet truncated) — [Yale](https://economics.yale.edu/sites/default/files/2024-05/Zhu_Pairs_Trading.pdf)
- Master's thesis: Gatev algorithm did not deliver consistent positive excess returns across time or other markets — [EUR thesis](https://thesis.eur.nl/pub/8530/Cummins,%20R.L.%20%28299180%29.pdf)
- Gold-silver ratio: Silver Institute paper (industry publication, 2026) argues mean reversion with Johansen cointegration on 1970-2026 data — [Silver Institute](https://silverinstitute.org/wp-content/uploads/2026/07/Is-the-Gold-Silver-Ratio-Relevant-Today.pdf); correlation since 2000 about 0.96, regime shifts a warning — [Mining.com](https://mining.com/?p=10050)
- Claim only, no costs, hypothetical: "80-50 rule" 2000-2025 gold/silver swap beat holding gold by 2.58x with max drawdown -50.25% — [Substack](https://goldstandardorg.substack.com/p/the-gold-silver-ratio-your-hidden)
- Claim only, promotional: "1,058% returns" gold-silver ratio post — [DEV](https://dev.to/retail_vest_1fd4e7c362443/gold-silver-ratio-strategy-how-1058-returns-tell-the-real-story-484c)

### Inferences
- Cross-index (US500/US100/US30, DAX/Euro Stoxx), Brent-WTI, platinum-gold, EURUSD/GBPUSD/EURGBP spread and crypto pairs: I found no sourced after-cost results for any. Not covered by search.
- On a CFD account both legs pay spread plus commission plus swap, and financing is charged on notional per leg; for slow-reverting spreads held for days this can consume the edge. A CFD pair also has no true "market-neutral" ratio unless hedge ratio is re-estimated.
- Equity pairs studies are on stocks with short-sale mechanics; applying them to index/commodity CFDs is an extrapolation.
- Bars H1/H4/D1 are adequate for spread tests; M15 for entry timing. Must use bid/ask-aware costs and swap per leg.

### Gaps
- No source on after-cost stat-arb on CFDs, FX triangles as mean-reverting spreads, cross-index spreads, Brent-WTI or platinum-gold. Not found in the searches done.
- Pairs-trading literature post-2010 (Krauss survey, Rad/Low/Faff, etc.) not searched.

## 4. Roll and calendar effects in futures-based CFDs

### Takeaway
Roll yield is a large component of commodity futures returns, negative in contango; CFD brokers' handling (price adjustment at roll vs financing charge) was not found in sources. Verdict: unresolved from sources; feasible with limits as a carry factor only if the broker's roll mechanics are checked empirically; bars can show roll gaps but not who is paid.

### Cited Findings
- Roll yield definition; contango typically yields negative roll return, backwardation positive; most commodity curves tend towards contango because of storage costs — [Fidelity](https://fidelity.com/learning-center/investment-products/etf/commodity-etfs-sources-return), [WisdomTree](https://www.wisdomtree.com/gb/insights/blog/roll-yield-commodities), [Bloomberg](https://www.bloomberg.com/professional/insights/commodities/third-times-a-charm-increased-roll-yield-seen-through-the-third-futures-contracts)
- Levine et al. (2018), as cited on Wikipedia: after adjusting for interest rates, roll yield made up most of the average return of a long-run commodity futures index over 140 years — [Wikipedia](https://Www.wikipedia.org/wiki/Roll_yield)

### Inferences
- Commonly, CFD brokers on futures-based contracts either adjust the position balance by the roll price difference or widen swap; whether the holder bears the contango is broker-specific. I did not find a source.
- Natural gas and VIX-based CFDs have strong contango bleed for long holders; long-only holding is a known loss pattern, shorts earn it but with spike risk. This is general knowledge, not sourced here.
- Continuous series from the broker's data may include or exclude roll adjustment; this decides testability.

### Gaps
- No broker documentation on CFD rollover handling (IC Markets, Pepperstone, etc.) was retrieved.
- No data on VIX/UKOIL/natgas CFD roll costs.

## 5. Crypto: funding-rate arbitrage, basis, weekend effects

### Takeaway
Funding/basis arbitrage is documented with large gross figures but needs spot plus perpetual on an exchange; a CFD account can't replicate the hedged structure. Verdict: NOT FEASIBLE for this account (no spot leg, no funding); weekend effects testable on H1/D1 bars but no sourced evidence found.

### Cited Findings
- He, Manela et al. "Fundamentals of Perpetual Futures": deviations from no-arbitrage bounds much larger than in FX; mean absolute futures-spot spread roughly 60-100% per year in early version; deviations diminish as markets mature — [arXiv 2212.06888](https://arxiv.org/pdf/2212.06888)
- Christin, Routledge, Soska, Zetlin-Jones (CMU, 2022): Binance perpetual carry trade in-sample annual Sharpe about 7-10 — [CMU](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf)
- BIS WP 1087: futures basis sometimes above 40% a year, attributed to retail demand and limited arbitrage capital — [BIS](https://www.bis.org/publ/work1087.pdf)
- MDPI Mathematics 14/2/346: only 17% of observations had economically significant spreads (>=20 bp); only 40% of top opportunities earn positive returns after costs and reversals — [MDPI](https://www.mdpi.com/2227-7390/14/2/346)
- Kraken guide (practitioner): risks are funding turning negative, basis widening, fees exceeding funding — [Kraken](https://www.kraken.com/learn/futures-trading-funding-rate-arbitrage)

### Inferences
- A crypto CFD charges its own financing/swap and has no spot leg; a long-CFD plus short-CFD pair nets to zero. No replication possible.
- Weekend effects in crypto CFDs: the broker may widen spreads and price off a thin feed on weekends; no source found.

### Gaps
- No study on weekend effects; no data on broker crypto CFD financing.

## 6. Volatility and options-related neutral methods

### Takeaway
No search was run on this topic. From general reasoning only: delta-neutral, vega or dispersion structures need options; MT5 CFD accounts do not offer them, so verdict is NOT FEASIBLE except pseudo-structures (VIX CFD, which has roll bleed, see section 4).

### Cited Findings
- None retrieved.

### Inferences
- Unsourced.

### Gaps
- Entire topic unresearched in this session (call budget).

## 7. News / economic-release trading and straddles

### Takeaway
Spreads widen sharply and fills slip around releases, and some brokers void profits earned around news. Verdict: NOT FEASIBLE / not reliably feasible for straddle methods; bars cannot test it (spread and slippage at second level needed).

### Cited Findings
- Aggregated spreads of 90+ brokers peaked at about 5x pre-release level around NFP, recovering after a few minutes — [FXStreet](https://www.fxstreet.com/education/heres-how-spread-widening-affects-your-trades-201910031242) (community monitoring, older data; exact page for this figure not confirmed)
- Slippage frequent due to low liquidity and latency; liquidity providers withdraw quotes for seconds around the release — [FXStreet NFP](https://www.fxstreet.com/analysis/february-nfp-shock-resilience-201902011539)
- Unverified vendor claims of FCA/Fed studies (spreads +30% in the minute before; volume about 20x after payrolls) — [B2Broker](https://b2broker.com/news/how-nfp-affects-trading/); originals not located
- Forum anecdote of a voided CPI profit (see section 1)

### Inferences
- Pending stop orders can be filled far beyond the stop price; in a retail account news straddles pay spread twice, which is a negative edge unless the move exceeds it.

### Gaps
- No peer-reviewed study on retail execution quality at releases found. No broker terms quoted on news trading restrictions.

## 8. Gap risk, weekend gaps, negative balance protection

### Takeaway
Gaps are a risk to the trader and, historically, to brokers (SNB 2015); brokers prohibit attempts to exploit negative balance protection. Weekend-gap strategies are testable on D1/H1 bars as a directional risk, not a neutral edge. Verdict: gap trading feasible with limits as a directional strategy; NBP exploitation not feasible/prohibited.

### Cited Findings
- SNB 15 Jan 2015: FXCM reported about USD 225 million negative equity owed by clients; Alpari UK insolvent; Excel Markets and Global Brokers closed; many brokers forgave negative balances — [InvestmentNews](https://www.investmentnews.com/emerging-markets/us-retail-foreign-exchange-brokers-cracking-under-swiss-shock/60555), [Fortune](https://fortune.com/2015/01/16/swiss-bombshell-leaves-blood-on-floor-from-new-york-to-new-zealand/), [Swissinfo](https://www.swissinfo.ch/eng/fxcm-faces-losses-as-swiss-shock-leaves-alpari-uk-insolvent/41219974), [Finance Magnates](https://www.financemagnates.com/forex/brokers/banks-bucketshop-retail-forex-brokers-winners-losers-swiss-franc-volatility/)
- ESMA 2018 measures relied on analysis finding 74-89% of retail CFD accounts lose money — [CMS summary](https://cms.law/en/gbr/regulatory-news/esma-fca-measures-on-the-provision-of-contracts-for-differences-and-binary-options-to-retail-investors-in-the-eu); ASIC reports most retail clients lose money on CFDs, 2024-25 review — [ASIC rep828](https://download.asic.gov.au/media/tq0he35c/rep828-published-20-january-2026.pdf) (summary only)

### Inferences
- Brokers' prohibition of NBP exploitation (deliberately holding gap-exposed leveraged positions, or hedging across accounts so that the loss falls on the broker) is stated here from general knowledge; no clause was quoted.
- Note ESMA 2025-26 loss percentages not found; ESMA noted CFD client count of about 1.3 million in 2025 ([Finance Magnates](https://www.financemagnates.com/forex/cfd-market-share-slumps-to-67-in-europe-overtaken-by-crypto-and-equities-esma/)).

### Gaps
- No quoted NBP-abuse clause.

## 9. Other methods marketed as "arbitrage" or "risk-free" (prop-firm hedging, grid/martingale hedge robots)

### Takeaway
Hedging between a prop account and a broker account, or between prop firms, is banned by essentially all prop firms checked; it transfers risk to the firm and results in closure and denied payouts. Verdict: NOT FEASIBLE / prohibited. Grid/martingale evidence was not found in this session.

### Cited Findings
- Topstep: cross-account hedging prohibited, can lead to permanent violation, closure, denied payouts — [Topstep](https://help.topstep.com/en/articles/13747047-understanding-hedging)
- Breakout bans opposing positions on correlated assets across accounts — [Breakout](https://intercom.help/breakoutprop/en/articles/11647201-what-trading-practices-are-prohibited-in-my-funded-account)
- YRM Prop bans mirroring between its account and another prop firm — [YRM](https://intercom.help/yrmprop/en/articles/11100376-prohibited-trading-practices-at-yrm-prop)
- Souq Prop bans hedging between prop firms or brokers — [Souq](https://sites.google.com/view/souqpropfirm/funded-elite/trading-rules)
- Copying between your own accounts is often allowed — [FundedSquad](https://intercom.help/fundedsquad/en/articles/12303489-copy-trading)

### Inferences
- Such a structure is not a retail-broker CFD method at all; excluded.

### Gaps
- Grid/martingale hedge robots: no search done; no documented outcome data obtained.

## Verdict matrix (for deciding what to test on bars)

| Method | Verdict | Bar-testable? |
|---|---|---|
| Triangular FX arbitrage | Not feasible | No |
| Latency / slow-feed arbitrage | Not feasible, prohibited | No |
| Cross-broker price arbitrage | Not feasible, needs second broker, prohibited by many terms | No |
| CFD vs future/ETF | Not feasible | No |
| Hedged swap arbitrage / swap-free abuse | Not feasible, prohibited | Partly (swap table today only) |
| Plain positive-swap carry | Feasible with limits (crash risk, markup) | D1, but no historic swap data |
| Dividend exploitation | Not feasible (economically neutral pass-through) | No |
| Pairs/stat-arb (indices, metals, energy, FX triangle spread, crypto) | Feasible with limits, low prior, no sourced after-cost CFD results | Yes: H1/H4/D1 |
| Futures-CFD roll/contango carry | Unresolved (broker mechanics unknown) | Partly |
| Crypto funding/basis | Not feasible | No |
| Options/vol neutral | Not feasible (not researched) | No |
| News straddle | Not feasible | No |
| Weekend/gap trading | Feasible with limits (directional) | Yes |
| Prop/broker hedging; grid-martingale "hedge" | Prohibited / unresearched | No |

## Overall gaps for the report writer
- Network policy blocked arXiv, NBER, IDEAS, and Freshdesk hosts: they would need to be allowed to read primary papers and broker pages.
- Not researched: volatility/options methods, cross-index and commodity-spread results after costs, broker-specific rollover and weekend crypto handling, grid/martingale outcomes, verbatim large-MT5-broker prohibited-practices clauses.

---

# Second pass

## Access status (important)
The coordinator stated that arxiv.org, www.nber.org, ideas.repec.org, papers.ssrn.com, www.cxoadvisory.com and others were now open. In this session they are NOT: every WebFetch (arxiv.org, www.nber.org x3, ideas.repec.org, papers.ssrn.com, www.cxoadvisory.com) failed with getaddrinfo ENOTFOUND, the same as in the first pass. I stopped fetching after that. Consequently NO primary paper was read as full text or abstract in the second pass; every entry below is a SEARCH SUMMARY. The request to verify triangular-arbitrage figures from primary papers could not be met; those verdicts still rest on search summaries. If the hosts are allowed in the session's network settings, a third pass should fetch: arXiv 0812.0913, NBER w18541, Do and Faff (IDEAS), NBER w7032, NBER w14473, Foucault/Kozhan/Tham (Warwick WRAP 83159), arXiv 2212.06888, arXiv 2309.00875, Springer s41260-025-00416-0, and the Pandini 2026 preprint. About 14 tool calls were used in this pass (7 failed fetches, 9 searches grouped).

## Corrections to first pass
- No first-pass figure was contradicted by a full text (none read). Two first-pass attributions were weak and remain so: the Gradojevic/Erdemlioglu/Gencay "80-100 per day, 100-500 ms" figure was linked to NBER w26706 without confirmation, and the "Binance triangular, 4,879 opportunities per week" item was linked to arXiv 0812.0913 without confirmation. Treat both as unattributed claims relayed by a search tool. The Binance item in particular is probably not from the Fenn paper.
- First pass section 6 (volatility/options) said "unresearched"; now partly covered below.

## A. Latency-arbitrage literature (search summary only)
- Foucault, Kozhan, Tham, "Toxic Arbitrage", Review of Financial Studies 30(4), 1053-1094 (2017): arbitrage opportunities arising from stale prices are "toxic" to liquidity providers; theory predicts more frequent toxic opportunities and faster arbitrageur reaction reduce liquidity; tested on high-frequency FX triangular arbitrage; in the CEPR working paper, a 1% rise in the probability that a toxic opportunity ends with an arbitrageur trade rather than a quote update is associated with roughly 4% wider bid-ask spreads — [EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:30:y:2017:i:4:p:1053-1094.), [Warwick WRAP](https://wrap.warwick.ac.uk/83159), [CEPR DP9925](https://repec.cepr.org/repec/cpr/ceprdp/DP9925.pdf). Status: search summary; the 4% figure is from the working-paper version and was not checked in the published paper.
- Implication (inference): the mechanism works because arbitrageurs beat dealers' quote updates; a retail account on a VPS competes against the same dealers and also hits the broker's risk systems, so the "not feasible" verdict for triangular and latency arbitrage stands, now with a supporting mechanism but still unread primary text.
- Legal: FXCM v. a client, English High Court 2017, FXCM argued trades were opened at a manifest-error price or were abusive under its terms, including "price latency abuse" — [National Archives caselaw](https://caselaw.nationalarchives.gov.uk/ewhc/qb/2017/2133) (search summary; outcome not seen).

## B. Statistical arbitrage on a single CFD account (priority 1)
Takeaway: after-cost evidence for CFD-tradable spreads is thin and mixed. No source gave exact entry/exit thresholds, holding periods and sub-period results that I could read. Nothing here is a tested result for a CFD account. All entries are search summaries.

Cited findings
- Equity pairs after costs: one study on stock portfolios reports that after transaction costs most portfolios earn near-zero excess returns — [Pandini 2026, "Stationary but not profitable"](https://mma.prnewswire.com/media/2965868/2026_00G__StationaryButNotProfitable_ACriticalLookatPairsTrading_DavidePandini.pdf?p=pdf) (summary; it is unclear whether that sentence is the paper's own result or a cited one).
- The same 2026 preprint: trains 2007-2017, freezes models, tests 2018-2025 across ETFs, commodities and index spreads with explicit transaction costs; flags drift risk in commodity-linked pairs (e.g. OIH-USO) because storage and roll yield prevent stable equilibria; headline numbers not seen. Same URL.
- ETF pairs: Springer article, 30 ETF pairs across asset classes, 2000-2024: cointegration holds only in short windows, limiting long-term profitability; needs adaptive selection and risk management — [Springer](https://link.springer.com/article/10.1057/s41260-025-00416-0).
- Crude oil futures (Brent, WTI, Shanghai), hidden Markov model, out-of-sample: reported profitable after conservative transaction costs; three-contract trading can work when no single pair is cointegrated — [arXiv 2309.00875](https://arxiv.org/pdf/2309.00875). Claim from authors; numbers not read; futures not CFDs.
- FX: little published research on FX pairs trading; an Erasmus bachelor thesis tests a cointegration strategy for currencies over 2010-2019 (results not seen) — [thesis](https://thesis.eur.nl/pub/53210/Final-A-Cointegration-Trading-Strategy-for-Currency-Exchange-Rates-Bachelor-paper-by-Jeroen-Goudvis.pdf). No published results found for EURGBP, AUDNZD or EURCHF as mean-reverting spreads; "cross pairs are range-bound" is a blog assertion — [FXNX blog](https://fxnx.com/en/blog/mean-reversion-forex-strategy-step-step-trading-guide).
- ADR-pair study: some apparent profits came from home-currency moves rather than the spread (check P&L attribution) — via the same search summary, source not individually identified.
- Gold-silver: see first pass (blog claims, uncosted).
- Not found at all: US-index vs US-index spreads, DAX vs Euro Stoxx, platinum-gold, crack/crush-type spreads, crypto pairs after costs, and any CFD-specific stat-arb results.

Financing on two CFD legs (inference, unsourced): both legs pay spread/commission on entry and exit and overnight swap on notional; a long/short pair earns the swap difference only if the broker credits the short side, which it usually does not at full rate. For a holding period of days, per-leg swap markup is a first-order cost. Exact figures must come from today's swap tables; history of swaps is unavailable.

Verdict (unchanged, now explicit): pairs/spread trading = feasible with limits; testable on H1/H4/D1 bars with both legs' spreads, commission and swap; low prior. Equity-pair decline (Do and Faff, first pass) is the only multi-decade trend evidence found.

Gaps: exact rules (formation window, z-score entry/exit thresholds) of GGR and Do/Faff not obtained in this pass; recall from memory is not logged here.

## C. Carry and term-structure premia (priority 2)
FX carry (search summaries):
- Jurek: carry trade has crash exposure, a 20% loss in 2008 lowered the full-sample Sharpe ratio to 0.57; his crash-hedged portfolio earned 4.42% annualized excess return with 5.05% volatility — [Jurek, J. Financial Economics via Cochrane site](https://www.johnhcochrane.com/s/jurek_currency.pdf), [JFE 10.1086/658309](https://www.journals.uchicago.edu/doi/10.1086/658309) (the summary does not say which is which; hedge costs not seen).
- Pre-2008 study: 1983 to early 2008, long high-yield/short low-yield portfolio earned 4.8% annualized log excess return, Sharpe 0.54 — source not individually identified in the summary; samples differ so figures are not comparable.
- Menkhoff, Sarno, Schmeling, Schrimpf: improved construction raised Sharpe from 0.57 to 0.86 out-of-sample after transaction costs — [NBER w15523 / related](https://www.nber.org/system/files/working_papers/w15523/w15523.pdf) (URL attribution uncertain).
- Daniel, Hodrick, Lu: dollar-neutral carry shows insignificant abnormal returns; the dollar-exposure component earns significant abnormal returns — via same summary.
- No clean post-2008 Sharpe figure obtained.
- Inference: a retail account receives swap = rate differential minus broker markup, so net carry is lower than the academic figures, which use forward rates at interbank costs.

Futures-based CFD rollover (broker help pages, search summaries; broker sites unreadable):
- Index/commodity CFDs track futures expiring monthly or quarterly; at roll the broker switches the price and posts a compensating adjustment: XTB describes it as a one-time swap credit or charge and says rollovers are free; Plus500: if the new contract is higher, buys get a negative adjustment and sells a positive one, and vice versa; Vantage labels it "Cash Adjustment - Rollover" and says clients who want no rollover must close first; Axi gives a worked SPI March-to-June example — [XTB](https://www.xtb.com/int/help-center/instruments/what-are-rollovers), [Plus500](https://www.plus500.com/FAQ/FinancialInstruments/WhatIsARolloverAdjustment), [Vantage](https://helpcenter.vantagemarkets.co.uk/hc/en-gb/articles/11933242735887-What-is-a-rollover-adjustment), [Axi](https://www.axi.com/uk/zendesk-faqs/cfds/how-do-cfd-rollovers-work).
- So the roll basis (contango/backwardation) is passed through to the holder: a long CFD in contango pays it at the roll, a short receives it. This resolves the first-pass gap in direction, not in size; whether the broker adds a markup in the adjustment is not documented in what I found. Some brokers instead embed it in the swap; check the symbol's specification.
- VIX: contango roll-down is the largest contributor to negative long VIX-futures returns (Univ. of Minnesota thesis) — [UMN conservancy](https://conservancy.umn.edu/items/f1a5d767-6138-4d38-8ec2-f052a12c8417); XIV rose roughly 1,950% 2012-2017 and fell from $115.55 to $4.22 on 5 Feb 2018 (secondary LinkedIn post, unverified). Short VIX CFD earns roll-down but carries uncapped spike risk and gap risk; long suffers bleed. Verdict: feasible with limits only as a directional risk-premium bet, not neutral; bars can show price but not the broker's roll adjustments.
- Dividends: see first pass; no new information.

## D. Volatility and options-neutral methods (priority 3)
Search summary only (VIX section above). From reasoning (inference, unsourced): delta-hedged option selling, straddles, dispersion, variance swaps and volatility arbitrage need option or variance-swap contracts, which a retail MT5 CFD account does not offer. What a CFD can express: a directional position in a VIX futures-based CFD (with the roll adjustment above), and long/short index spreads, which are not volatility-neutral. Verdict: not feasible for true vol-neutral structures; vol-index CFD feasible with limits as directional only.

## E. Grid / martingale / zone-recovery robots and prop-firm hedging (priority 5)
- Aldo Taranto (MQL5 article): grids need far less capital growth than martingales, 55 versus 1,024 units after 10 adverse moves, and survival depends on finite, restartable cycles — [MQL5 21833](https://www.mql5.com/en/articles/21833) (search summary; author's theory, not an outcome dataset).
- GridSurvivor article: many grid EAs look strong for 3-6 months before one bad stretch wipes the account — [MQL5 22677](https://www.mql5.com/en/articles/22677) (claim without figures).
- Balance drawdown understates risk for grid/martingale EAs; examine equity drawdown — [MQL5 blog 772672](https://www.mql5.com/en/blogs/post/772672).
- One blog: martingale grid EA with 13,208 orders in 23 months, lots rising from 0.01 above 0.4; result not confirmed — [MQL5 blog 781141](https://www.mql5.com/zh/blogs/post/781141).
- No rigorous independent long-term outcome dataset (e.g. signal-service statistics) was found. Statement: documented outcome data of the quality needed does not exist in what I found. Several results are vendor posts.
- Prop-firm hedging: see first pass; no new data. Verdict: not feasible/prohibited; grid/martingale: excluded as a "market-neutral" method (it is a directional, convex-risk structure).

## F. Typical broker wording (priority 6; search summaries, broker sites not readable)
- Fusion Markets Client Agreement (July 2026) and Fortrade Mauritius client agreement: "Abusive Trading" defined to include pip-hunting, scalping, arbitrage, manipulation and exploiting minor inaccuracies in any rate or price on the platform; Fusion also lists mismatched price feeds and robots — [Fusion client agreement PDF](https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf), [Fortrade](https://fortrade.com/fortrade-mauritius-client-agreement). Document type: client agreement. Quoted wording is from the search summary, not the PDF; confirm exact text.
- Negative balance: Revolut, Pepperstone and Trading 212 documents reference negative balance protection; OANDA's agreement says it does not provide it — [Revolut CFD terms](https://www.revolut.com/en-IT/legal/cfd-terms/), [Pepperstone EU/Cyprus LRA T&C March 2026](https://eu-assets.contentstack.com/v3/assets/bltaec35894448c7261/blt5429c5bb7f37b472/Pepperstone%20EU%20Limited%20-%20Cyprus%20LRA%20Terms%20and%20Conditions%20-%20LRA%20-%20March%202026.pdf), [OANDA agreement](https://legal.oanda.com/oap/fxtrade_customer_agreement_oap/en). No clause tying abuse to negative-balance remedies was found.
- Swap-free abuse: first pass (OANDA terms, IC Markets swap-free T&C unread).
- Important implication: some CFD agreements classify even "scalping" and "arbitrage" as abusive; a method that is not itself prohibited could still breach a particular broker's definition. The user must read the actual client agreement before running any high-turnover or spread-exploiting method.
- Still missing: verbatim text from IC Markets, Pepperstone, Exness, etc. on latency arbitrage.

## Updated verdict matrix
| Method | Verdict | Evidence level | Bar-testable? |
|---|---|---|---|
| Triangular FX arbitrage | Not feasible | Search summaries of Fenn, Ito et al., Foucault et al.; primary not read | No |
| Latency / slow-feed | Not feasible, prohibited | Clauses plus ombudsman and FXCM court case; summaries | No |
| Cross-broker / CFD vs future-ETF | Not feasible | Reasoning plus clauses | No |
| Hedged swap arbitrage, swap-free abuse | Not feasible, prohibited | OANDA terms via summary | No |
| Plain FX carry | Feasible with limits; swap net of markup, crash risk (2008 loss ~20% in Jurek) | Summaries | D1; no historical swaps |
| Dividend exploitation | Not feasible | Broker pages | No |
| Pairs/stat-arb on equities | Declined over time (Do and Faff) | Summaries | n/a (not CFD set) |
| Spread trading of indices, metals, energy, FX crosses, crypto pairs | Feasible with limits, low prior; no CFD after-cost evidence found | Thin, summaries | Yes: H1/H4/D1 with both legs' costs |
| Futures-CFD roll carry | Roll basis passed to holder via cash adjustment (broker help pages); size unknown | Summaries | Partly |
| VIX-CFD short/long | Directional, feasible with limits; spike risk | Thesis summary | Partly |
| Vol/options-neutral | Not feasible with CFDs | Reasoning | No |
| Crypto funding/basis | Not feasible | Summaries | No |
| News straddle | Not feasible | Summaries | No |
| Weekend/gap trading | Feasible with limits (directional) | Summaries | Yes |
| Prop/broker hedging | Prohibited | Help pages | No |
| Grid/martingale "hedge" | Excluded; no independent outcome data | MQL5 articles/blogs | Yes but not neutral |

## Updated gaps list
- Primary papers still unread: all hosts blocked in this session despite the coordinator's note.
- No exact rules/thresholds/sub-period results for GGR, Do and Faff, or any CFD-tradable spread.
- No after-cost evidence for: US index pairs, DAX vs Euro Stoxx, Brent-WTI on CFDs, platinum-gold, crack/crush analogues, EURGBP/AUDNZD/EURCHF spreads, crypto pairs.
- Roll-adjustment size and any broker markup unknown; no VIX-CFD-specific cost data.
- No independent grid/martingale outcome statistics.
- No verbatim large-MT5-broker clauses on latency arbitrage (only Fusion/Fortrade definitions via summary).
- No post-2008 FX carry Sharpe figure; ESMA 2024-26 loss percentages not found.

---

# Second pass, part 2 (full-text re-read; supersedes the access statement and any conflicting entries above)

## Access and read status
WebFetch now resolves arxiv.org, www.nber.org, ideas.repec.org, www.cxoadvisory.com and www.mql5.com. NBER PDFs came back as raw binary; I converted them with pdftotext and read the text. Read status per source is marked FULL TEXT, ABSTRACT or SEARCH SUMMARY. Still blocked: wrap.warwick.ac.uk (Foucault/Kozhan/Tham stays a SEARCH SUMMARY), papers.ssrn.com not tried, broker and regulator sites not tried (search summaries only). About 20 tool calls used in this part.

## Corrections to earlier entries
1. GGR figures were mislabelled. NBER w7032 (FULL TEXT) is the 1999 working-paper version: data 1962-1997 (408 monthly observations, 2/1963-12/1997), "average annualized excess return of about 12 percent for top-pairs portfolios". The "about 11% for 1962-2002" figure I attached to w7032 belongs to the 2006 Review of Financial Studies version, which I did not read (search summary only). Both are gross of the costs discussed below.
2. First pass said the crude-oil HMM paper (arXiv 2309.00875) reported profits "after conservative costs" in "Brent, WTI, Shanghai". ABSTRACT and FULL TEXT show this is misleading: the abstract says strategies involving Shanghai crude futures stay profitable under conservative costs and that strategies involving only Brent, WTI and Dubai do not yield profitable opportunities; in the full text the Brent-WTI pair did not show cointegration in the training sample and was not tested as a standalone strategy. For CFD purposes the Brent-WTI spread is therefore a negative result in that paper. The positive results need the Shanghai contract, which a retail MT5 CFD account cannot trade.
3. The Fenn et al. data source: my summary-level notes did not name it. FULL TEXT: second-by-second executable prices supplied by HSBC, for EUR/USD, USD/CHF, EUR/CHF, EUR/JPY, USD/JPY.
4. The Ito et al. paper (NBER w18541) is FULL TEXT; first pass attribution held.
5. Gradojevic et al. "80-100 per day, 100-500 ms" and the Binance triangular figure remain unverified (not re-read); keep as unattributed.

## 1. Pairs trading, exact rules and results (priority 1)

### Gatev, Goetzmann, Rouwenhorst, NBER w7032 (FULL TEXT, 1999 version)
- Pair formation: 12-month formation period, then 6-month trading period (the authors say both were "chosen arbitrarily"). Stocks with any no-trade day in the formation period are screened out. Pairs matched by minimizing the sum of squared deviations between normalized (cumulative total-return) price series; also sector-restricted variants.
- Trading: top 5 and top 20 pairs, plus pairs 101-120 and all pairs. Open a long-short position when prices diverge by more than two historical standard deviations (estimated in the formation period); unwind at the next crossing of the prices; if no crossing before the end of the trading period, close at the last day. Trading starts the day after formation ends. Each pair uses one dollar long and one dollar short.
- Results, 1963-1997, mean 6-month excess return on committed capital, no waiting: top 5 5.98%, top 20 6.01%, pairs 101-120 4.51%, all 4.10% (t-statistics 9-12). Waiting one day after the signal before trading: top 5 3.68%, top 20 3.96%, 101-120 3.54%, all 2.88%. Wait-one-day annualized geometric mean excess return: top 20 8.02%, top 5 7.43%, with annual Sharpe ratio 2.13 (top 20) and 1.52 (top 5), against an equity premium Sharpe of 0.41.
- Costs: authors infer a lower bound for transaction costs from the one-day wait drop: 5.98% to 3.99% per month-equivalent, about 200 basis points, over 2.4 round trips per pair, which they translate to about 83 bp per pair per round trip (about 42 bp effective spread). After bid-ask bounce and costs they describe returns as "reduced -- but still positive and significant". Note this is a crude cost proxy, not explicit commissions, and is for US stocks 1962-1997.
- Loss frequency: 6-month periods with negative excess return in 9% of cases for the top 20 (16% for top 5).
- Nothing in this paper covers CFDs, indices, commodities or FX.

### Do and Faff 2010, Financial Analysts Journal (ABSTRACT-level via IDEAS page)
- Sample July 1962 to June 2009. Top-20 pairs: about 0.86% per month (1962-88), 0.37% (1989-2002), 0.24% (2003-09). Worsening arbitrage risks (fundamental, noise-trader, synchronization) explain up to 70% of the decline; hedge-fund competition explains less than the literature suggests. Strong performance in the 2000-02 bear market and 2007-09 crisis. Adding industry homogeneity and reversal-frequency criteria raises profits by about 22 bp a month for bank stocks. Confirms the first-pass figures; exact thresholds not in the abstract.

### Fil, "Gold Standard Pairs Trading Rules: Are They Valid?" arXiv 2010.01157 (ABSTRACT)
- US equities 1990-2020: common distance and cointegration methods fail to outperform the market benchmark even with hyperparameter tuning; they perform very strongly in bear markets; profitability has dropped significantly in recent periods. No thresholds or cost figures in the abstract.

### CXO Advisory (FULL TEXT of one post, a summary of an academic paper by LeCompte, 22 Aug 2016)
- Jan 2001 to Jun 2016: best-5 and best-20 ETF-pair portfolios averaged 0.11% and 0.08% gross monthly returns versus 0.26% and 0.19% for stock pairs; the author concludes ETF pairs trading is likely unprofitable. Gross figures; secondary summary.

### Non-equity tests found
- Crude oil, arXiv 2309.00875 (FULL TEXT of HTML up to results): full sample 26 Mar 2018-30 Jun 2023; training to 30 Jun 2022; out-of-sample test 1 Jul 2022-30 Jun 2023 (261 daily observations, a single year, so statistically thin). Rules: several variants open when the spread leaves a band (baseline bandwidth alpha 0.20) or a model forecast interval; exit when the spread first crosses zero. Assumed half bid-ask costs in bps: Brent 5.80, WTI 20.24, Shanghai 53.71, Dubai 1.52. Three-contract Brent-Shanghai-WTI, annualized return and Sharpe by variant: PV -0.91% (Sharpe -0.0025); ProbI 10.43% (0.83); PredI 15.18% (1.18, 12 trades); RI -2.44%; PI 2.30%. Brent-Shanghai pair, PredI 36.21%, Sharpe 1.77. Brent-WTI alone did not cointegrate in training. Authors' results, one year out of sample, futures not CFDs.
- Crypto, arXiv 2405.15461 (FULL TEXT of HTML): pairs are the same coin (ETH) priced in different fiat currencies (USD:CAD, USD:GBP, CAD:GBP), screened by correlation and Engle-Granger on rolling weekly windows; Kraken data at 1, 5 and 60 minutes; windows bull Jan 2021-Jan 2022, bear Jan 2022-Jan 2023, full cycle 15 Jan 2021-1 Oct 2022. Z-scored log-spread, open and close thresholds grid-searched (1-min 11/9, 5-min 9/7, 60-min 7/6 standard deviations). Fee 0.1% flat. Full-cycle annualized: 14.87% (1-min), 15.49% (5-min), 5.00% (60-min) with cost versus 40.03%, 44.98%, 18.96% without; buy-and-hold 12.91% with cost; bear-market 5-min 4.99% with cost vs 18.20% without. Average holding 4.5 to 16.1 hours; about 12,000-14,000 trades for the 1-5 min variants. Costs remove more than half of gross return; the strategy is exchange-quoted ETH in several fiat currencies, which is not a CFD structure. Authors' optimized result, in-sample optimization of thresholds.
- Crypto copula pairs, arXiv 2305.06961 (ABSTRACT): claims to beat buy-and-hold; no figures seen.
- Search summaries only: arXiv 1811.09312 intraday OU pairs on stocks uses 0.0015 round-trip cost and loses heavily without a minimum expected-profit threshold; arXiv 2010.01157 and 2505.05332 summaries as above/for cost assumptions; Springer 30 ETF pairs 2000-2024 and Pandini 2026 preprint remain search summaries (hosts not fetched in this pass).
- Not found with figures despite targeted searches: cross-index spreads (US indices against each other, DAX vs Euro Stoxx), gold-silver and platinum-gold on futures/CFD with costs, FX crosses (EURGBP, AUDNZD, EURCHF) as spreads. For these no tested result exists in what I could read; blog claims stay claims.

### Financing on two CFD legs (inference, unsourced)
Both legs pay spread plus commission at entry and exit and swap on notional per night; the GGR cost proxy of about 83 bp per round trip is in the same order as a round-trip spread-plus-commission on many CFDs, so an edge of a few tens of bp per trade is erased. The crypto paper shows costs of 0.1% per order removing over half of gross return at high turnover. The ratio of holding period to swap depends on today's swap table, unavailable historically.

## 2. Triangular arbitrage and latency, now from read sources (priority 4)

### Fenn, Howison, McDonald, Williams, Johnson, arXiv 0812.0913 (FULL TEXT)
- Data: HSBC second-by-second executable prices, EUR/USD, USD/CHF, EUR/CHF, EUR/JPY, USD/JPY; main period 2-27 Oct 2005 (all weekdays), compared with 27-31 Oct 2003 and 1-5 Oct 2004 (the text also lists comparison weeks 1-5 Nov 2004 and 17-21 Oct 2005 in its Table 4 section; I did not resolve the discrepancy).
- Frequency (Table 2, 2005 period): opportunities with any positive rate product above 0 bp: JPY 17,314 and CHF 10,018 over the period; above 1 bp: 1,930 and 649; above 2 bp: 220 and 119; above 5 bp: 7 and 15.
- Size: 94% of opportunities are less than 1 bp for both JPY and CHF; 1 bp equals 100 USD on a 1 million USD trade; available volume at the arbitrage price can be limited (the paper's example is 10 million EUR on the first leg).
- Duration: 95% last 5 seconds or less and 60% 1 second or less; mean duration about 2-3 seconds overall (Table 2: JPY 3.3 s, CHF 2.1 s at 0 bp threshold).
- Trend: opportunities decreased from 2003 to 2004 to 2005 (Table 4); more opportunities during liquid hours but with shorter durations.
- Simulation conclusion (verbatim in substance): given competition, trading costs and the cost of maintaining a technological advantage, a trader would need to beat others to an "unfeasibly large proportion" of opportunities. Earlier studies reporting opportunities lasting minutes (Aiba et al., Kollias and Metaxas) used indicative data, which the authors say is invalid for this purpose.
- This confirms the first-pass summary-based claims, and gives figures.

### Ito, Yamada, Takayasu, Takayasu, NBER w18541 (FULL TEXT of abstract and intro)
- EBS firm tick quotes, 12-year samples (1999-2010). Triangular opportunities are far more frequent than negative-spread opportunities; occur when markets are active and volatile; number "dramatically declined"; probability of disappearing within one second was below 50% in 1999 and about 90% by 2009; expected profits exceeded transaction costs in the sample; attributed to the Primary Customer system (weaker banks using stronger banks' credit lines) and direct connection of algorithms to EBS.
- Implication: even on the best interbank venue, by 2009 about 90% of opportunities disappear within one second; a retail VPS to a CFD broker is orders of magnitude slower and sees only a derived quote.

### Foucault, Kozhan, Tham (SEARCH SUMMARY only; WRAP host blocked)
As in section A of the earlier second pass. Not read.

Verdict update: triangular, latency, cross-broker arbitrage: NOT FEASIBLE, now supported by two read primary sources for the triangular case; the latency verdict also rests on broker-clause evidence from summaries.

## 3. Carry (priority 3)
- Brunnermeier, Nagel, Pedersen, NBER w14473 (FULL TEXT of abstract): carry traders face crash risk; exchange-rate movements between high- and low-interest-rate currencies are negatively skewed because of sudden unwinding when risk appetite and funding liquidity fall; funding-liquidity measures predict exchange-rate moves; carry-trade losses reduce future crash risk but raise the price of crash risk. The text I searched did not state Sharpe ratios; it shows the Oct 1998 USD/JPY crash as an example. Sample period details not extracted.
- Post-2008 (ABSTRACT, IDEAS page of a 2022 J. Int. Financial Markets, Institutions and Money paper): carry performance declined after the global financial crisis, mainly because downside risk disappeared from the post-crisis carry portfolio, not because of under-diversification, factor-exposure changes or lower crash risk; no figures on the page.
- Search summaries (not read): Jurek's 20% loss in 2008 and Sharpe 0.57 full sample, hedged 4.42% excess return at 5.05% volatility; G10 carry returns fell after 2008 with compressed short-rate differentials while emerging-market carry stayed high (cited from NBER w32900 via a search summary).
- CXO Advisory: a post "Currency Carry Trade Over the Long Run" exists at https://www.cxoadvisory.com/currency-trading/currency-carry-trade-over-the-long-run/ but I did not open it; no carry-decay figures read.
- Verdict unchanged: plain carry is feasible with limits; net of broker swap markup it is lower than academic figures (inference).

## 4. Grid / martingale robots (priority 5)
- MQL5 article 22677 "GridSurvivor" (FULL TEXT; author's backtests, EURUSD H1, 2020-2025, 1,000 USD deposit, 1:100, "1 minute OHLC" modelling, one run per configuration, no out-of-sample, no spread/commission/slippage stated): classic grid up to 10 levels, no filter: wiped out after 8 months (profit factor 1.15, 142 trades); with RSI-divergence filter: wiped out after 14 months (PF 1.28); grid capped at 4 levels without risk manager: survived 22 months, 67% drawdown, PF 0.98, Sharpe -0.15; GridSurvivor (RSI filter, 4 levels, risk manager): 60 months, 8.2% max drawdown, PF 1.42, Sharpe 1.18, 67 trades. The article is a product-style design article with an internal inconsistency on risk-manager triggers; the 3-6-month-then-wipe-out statistic is cited without data. Tested but weak (single run, optimization risk, modelling quality).
- MQL5 article 21833 (FULL TEXT): theory (loss after 10 adverse moves 1,024 units for martingale vs 55 for a grid, "arithmetic, not a backtest"); the only numeric test is a depth sweep posted in the comments on XAUUSD M1 real ticks, 3 Feb-19 Mar 2026 (about six weeks), 10,000 USD: depth 5 hit the 25% kill switch (net -1,223 pips, equity drawdown 32.4%) while neighbours with depth 4 or 6 earned +2,521 and +2,504 pips; published depth 8: +3,041 pips, PF 2.20, DD 4.13%. Author says the published figure is "one draw from a distribution I never characterised". Six weeks, one instrument: not evidence of long-run outcome.
- No independent long-run outcome dataset (e.g. verified signal statistics) found. Statement: none exists in what I read.
- Verdict: grids/martingale/zone-recovery are not market-neutral; they sell convexity (small frequent gains, rare large losses), with no read evidence of a positive expectation; excluded as a method for this notes set; bars can test them but survivorship of EA-vendor results is a serious concern.

## 5. Volatility/options-neutral (priority 3 of coordinator list; unchanged)
No new primary source read. Still reasoning: needs options/variance contracts; CFD account can only take directional index/VIX CFD positions with roll adjustments. VIX roll-down result is a University of Minnesota thesis via search summary.

## 6. Broker wording (priority 6)
No new reads (broker sites not attempted). Earlier search-summary entries stand: Fusion Markets and Fortrade agreements define "Abusive Trading" to include pip-hunting, scalping, arbitrage and exploiting minor price inaccuracies; OANDA says no negative balance protection; OANDA swap-free terms list "carry trades" as abuse.

## Updated verdict matrix (evidence level: F = full text read, A = abstract read, S = search summary only)
| Method | Verdict | Evidence level | Bar-testable? |
|---|---|---|---|
| Triangular FX arbitrage | Not feasible: 95% of opportunities last 5 s or less, 94% under 1 bp (2005 HSBC data); by 2009 about 90% vanish within 1 s on EBS | F (Fenn; Ito abstract/intro) | No |
| Latency / slow-feed | Not feasible, prohibited by clauses; Foucault et al. mechanism | S (clauses, Foucault), ombudsman S | No |
| Cross-broker, CFD vs future/ETF | Not feasible; reasoning plus clauses | S | No |
| Hedged swap / swap-free abuse | Not feasible, prohibited | S | No |
| Plain FX carry | Feasible with limits; crash risk; post-2008 decline in performance | A (BNP abstract; 2022 paper abstract), S (Jurek) | D1, no historic swaps |
| Dividend exploitation | Not feasible | S | No |
| Equity pairs (GGR rule) | 1962-97 gross about 12% a year, about 8% annualized with one-day wait; costs about 83 bp per round trip; decline in later periods | F (GGR 1999), A (Do and Faff; Fil) | n/a (not CFD set) |
| Spread trading of indices, metals, energy, FX crosses on CFDs | Feasible with limits, low prior; no CFD after-cost result found; Brent-WTI pair not cointegrated in the one tested sample; ETF pairs unprofitable 2001-2016 (gross) | F (arXiv 2309.00875 partly), F (CXO post) | Yes: H1/H4/D1, both legs' costs |
| Crypto pairs | Costs removed more than half of gross return at 0.1% per order; structure not CFD | F (arXiv 2405.15461) | Partly |
| Futures-CFD roll carry | Roll basis passed to holder via cash adjustment; size unknown | S | Partly |
| VIX CFD | Directional only; spike risk | S | Partly |
| Vol/options-neutral | Not feasible with CFDs | reasoning | No |
| Crypto funding/basis | Not feasible | S | No |
| News straddle | Not feasible | S | No |
| Weekend/gap | Feasible with limits (directional) | S | Yes |
| Prop/broker hedging | Prohibited | S | No |
| Grid/martingale | Excluded: not neutral; single-run author backtests show wipe-outs for unprotected grids | F (MQL5 22677, 21833) | Yes but not neutral |

## Updated gaps list
- Not read in full: Foucault/Kozhan/Tham (WRAP host blocked; CEPR URL not tried); the 2006 RFS GGR version; Do and Faff full text (only abstract-level); Gradojevic et al.; Jurek, Menkhoff et al. and the 2022 JIMF carry paper numbers; Springer ETF-pairs paper; Pandini 2026 preprint; arXiv 2309.00875 holding periods and the remaining result tables.
- Brunnermeier et al.: Sharpe ratios and sample period not extracted.
- Still no after-cost, CFD-relevant evidence for: US-index vs US-index, DAX vs Euro Stoxx, gold-silver, platinum-gold, FX crosses (EURGBP, AUDNZD, EURCHF), crack/crush analogues. Targeted arXiv/CXO searches did not find them.
- No broker-specific roll-adjustment sizes or markups; no historic swap data.
- No verbatim IC Markets/Pepperstone latency clause.
- CXO carry-decay post not opened; no CXO summary of pairs trading beyond one ETF-pairs post.
- No independent long-run grid/martingale outcome statistics.
- Fenn et al. internal inconsistency on comparison weeks (2004 dates) unresolved.
