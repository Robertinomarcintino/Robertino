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
