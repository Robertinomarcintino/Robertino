# EDGE BOOK (draft 1): edge first, test second

Written 2026-12-05 by the Market analysis module. Desk research only. No price data was loaded, no test was run.

**How to read this file**
- Every number has its source next to it: a paper, or a project run ID (P3-xxxx), or a project file. "NOT GIVEN BY SOURCE" or "NOT RETRIEVED" means I found no number, so I wrote none.
- "Read" levels: FULL = I opened the text; ABSTRACT = abstract or record page only; NOTE = taken from earlier project notes (`research_notes/Trading setups context and arbitrage/documented_context_effects.md`) that say they read the text; I did not re-open it.
- Broker server time = New York time + 7 hours, all year (the brief; `server_time.tsv` shows server minus GMT = 7200 s in December). Events fixed in New York time never move in server time. Events in Tokyo, London or Frankfurt move by one hour in server time when their summer time differs from the US one (my own derivation, shown in each card).
- Costs: "round trip in+out" is the percent-of-position figure from `reports/holding_costs.md` (run P1-0014; 0.010% = 1 basis point = 1 bp). Hour spreads come from `/home/user/robertino-mt5-data/mt5bot_export/small/spread_by_year_hour_m1.tsv` (2024 rows) and `spread_by_hour_ticks.tsv` (units: broker points; point size from `symbols_static.tsv`). Commission from `research/p1_data_inventory/commission_published.csv`.
- Project test numbers are discovery data only (to 2021-12-31 or earlier), cost model cm-mt5-0.1, data hash 8c1cdac9326c644a.

---

## Part 1. Already measured in this project

"R" = result per trade in units of the initial risk, after costs, part A / part B (older / newer half of discovery). "ATR" = average true range. Verdicts are three words.

| Idea | Run ID(s) | Markets | What came out (logged number) | Verdict |
|---|---|---|---|---|
| Direction by hour of week / weekday (descriptive) | P3-0004 | H1 FX, indices; D1 FX, indices, shares | Size of moves by hour is stable (half-to-half correlation 0.80 to 0.92). Direction by hour is not stable (correlation 0.15 to 0.22 on H1). Only flagged hours: server hour 00 Tue to Fri and the Friday close bar, mean -0.02 to -0.05 ATR (P3-0004 A4, `research/p3_atlas/findings.md`); possible bid-price spread effect | Direction not stable |
| Every hour/weekday/trend state as a single rule | P3-0020 | 732 instruments | 28,318 definitions; H1 3,744 and H4 10,364: 0 survivors; the 56 survivors are all D1 long drift (crypto, US shares) | Drift only |
| Day of week, open/close rules per weekday | P3-0158 | commodities+metals, softs, indices (M15) | 435 tested, 0 passed part A, best weekly t 1.98 (index, buy every Tuesday: +0.561 R on 31 trades A, +0.230 R on 39 B) | No weekday edge |
| Setup library split by weekday | P3-0163 to P3-0165 | H1 indices, FX | 1,725 tested, 0 passed; pooled R by weekday -0.079 to -0.101 (A), -0.103 to -0.141 (B) | Negative, all weekdays |
| Time windows 13-18, 07-10, 00-06 UTC for 13 setups + 16 indicator families | P3-0071 | H1 and M15 FX, indices | 3,180 tested, 0 survivors; H1 all hours -0.096 / -0.114; 07-10 UTC -0.067 / -0.090; zero cost about -0.01 | Negative after costs |
| Session segments (Asia / Europe / US / late), long segment drift, H1 | P3-0131 (description), P3-0132 (rules) | 7 indices, 14 commodities and metals | Means 0.01 to 0.03 ATR per segment, at or below round-trip cost (index 0.018 to 0.027 ATR; commodities 0.075 to 0.090); 0 carried forward; rules: 32 tested, 0 passed, index net -0.051 to +0.006 R | Real, too small |
| Gold in Asian vs London/NY hours | P3-0131 | XAUUSD | ASIA +0.012 ATR (t 1.1), EUROPE +0.008 (0.6), US -0.024 (-1.5), LATE +0.015 (1.8), cost about 0.01 ATR | Small, unproven |
| Gold overnight 18:00 to 03:00 New York, long | P3-0140..142 (section 3ag) | XAUUSD H1 2016-2018 only | +5.75 bp net, t 3.85, 591 trades, but the first hour after the daily break gives +4.64 bp (t 10.2): bid-price artefact (I-029); part B empty | Artefact, not candidate |
| London sweep of the Asian range | P3-0140..142 (section 3af) | FX, indices, commodities (M15) | 80 tested, 0 passed; best weekly t 0.99; fx majors -0.02 to -0.08 R | Negative |
| Index cash open, first hour (opening-range style) | P3-0140..142 (section 3ah) | US30, NAS100, US2000, FRA40 (M15) | 8 tested, 0 passed; all negative both parts (-0.10 to -0.57 / -0.05 to -0.21) | Negative |
| Opening-range breakout and failed breakout | P3-0051 | M15 FX, indices (10:00 and 16:30 server) | 96 tested, 0 passed; every row negative in part A (best -0.069) | Negative |
| Opening candle / closing candle / session direction | P3-0143, P3-0144 | commodities, softs, indices (M15) | 81 tested, 0 passed; all 54 commodity and soft definitions negative in both parts | Negative |
| Volume spike before close, next session | P3-0148/0149, P3-0152/0153, P3-0177..0186 | softs, commodities, indices (M1 for softs) | 96, 64, 36, 672, 112 tested, 0 passed anywhere; cocoa owner version -0.698 R A, +0.25 R at zero cost | Cost decides |
| Weekend: hold vs close over the weekend | P3-0016..0019 | FX, indices, shares | Closing and reopening worse than holding in 11 of 12 cells; extra exit+entry costs median 0.045 R on FX majors | Holding not worse |
| Weekend gap fade, FX | P3-0022, P3-0023 | FX majors/minors | Best: +0.148 R A (t 2.7), +0.030 R B (t 0.5); gap-up fade earns in A, gap-down in B | Not stable |
| D1 gap fade / buying gaps down | P3-0109/0110, P3-0112 | D1 indices, funds, shares | 1,728 tested, 0 survivors; buying gaps down is positive only at the first price (+0.046 / +0.240 R), entry at second H4 bar -0.154 / -0.055 R: opening-spread artefact | Artefact, not edge |
| Gaps after a trading break, M15 | P3-0113, P3-0114 | FX, indices, commodities | 192 tested, 0 survivors; FX-cross fade +0.122 R A (t 3.23) but +0.096 R B (t 1.58) | Fails part B |
| Turn of the month | P3-0024 (and P3-0004) | long-track indices, US funds, shares; FX placebo | -0.095 to +0.021 R; FX placebo +0.001 / +0.002; recent-track positive in 5 to 24 months of part B only; A4 flags it only in 2016-2021 share samples | Not outside bull |
| Diversified time-series momentum (21/63/252-day looks) | P3-0078, P3-0079 | FX, indices, commodities, crypto, D1 | 12 definitions, 0 passed; part A weekly mean -0.006% of equity (zero cost +0.007%); at zero cost part A t 2.2 to 2.8, part B about 0; financing takes 62% to 114% of gross | Financing eats it |
| FX cross-sectional momentum | P3-0080 | FX D1 | 6 definitions, 0 positive in part A (mean -0.004%) | Negative |
| Short-term reversal in shares | P3-0081, P3-0091 | recent US shares | 8 + 8 definitions, 0 passed (mean -0.017%); long-track version had only 7 shares | Negative |
| Intraday index momentum (portfolio form) | P3-0093 | M15 indices (2017-2018) | 4 definitions, mean -0.683% of equity per week, -0.215% at zero cost; whether its rule equals the Gao / Baltussen rule is not verified | Negative, unverified match |
| Pairs | P3-0092, P3-0095, P3-0101..0106, P3-0126/0127 | named pairs, groups | 8, 6 tested, 0 passed (more runs in log; I did not read them all) | Negative |
| Daily-trend entries on indices and commodities | P3-0124, P3-0125 | indices, commodities, H1/H4, held up to 5 days | 144 tested, 0 passed; large index days go with trend 46.8% of the time; trend state adds nothing to being long | Negative |
| Moving-average crosses | P3-0173..0176 | 33 cells, all timeframes | 7,128 tested, 0 passed both parts; daily pooled +0.035 / -0.129 | Negative |
| Dip buying: RSI(2) pullback, exhaustion, mean reversion | P3-0037, P3-0090, P3-0047 | H1/H4/D1/M15 all groups | RSI(2) -0.031 / -0.061 (zero cost +0.023 / +0.012); confirmed exhaustion best -0.010 / -0.065; mirror trades lose too | Negative after costs |
| Pre-FOMC drift | none (section 3al not run: calendar host unreachable, I-030) | | not run | Not found in log |
| Gotobi / Tokyo fix; London 4 pm fix; month-end flows; currency home-hours | none | | not found in the log (searched: fix, gotobi, month-end) | Not found in log |
| Overnight drift in the 02:00-03:00 New York window; overnight vs cash-hours | none for the exact window; P3-0130..0132 use coarse segments | indices | not found in the log as a rule; the Europe segment is the nearest (see segments row) | Not found in log |
| Halloween / calendar-month seasonality | none | | not found in the log | Not found in log |
| Energy inventory report days | none | | not found in the log | Not found in log |
| Weekend effects in crypto | none by weekday | crypto | not found in the log (P3-0004 A4 flagged only turn-of-month cells for crypto) | Not found in log |
| Option expiration week | none | | not found in the log | Not found in log |

Overall pattern (`project_own_test_results.md`, `reports/phase3_report.md`): N = 28,649 at the Phase 3 report; short-horizon rules lose after costs, many are near zero before costs.

---

## Part 2. Edge cards

Spread note: tick-table sample is short (a handful of days per weekday-hour); the 2024 M1 table is a median over the year. Where they differ I give both.

### Card 1. Tokyo fixing on gotobi days (USD/JPY)

1. **Statement.** USD/JPY tends to rise into the 09:55 Tokyo fixing, most on the 5th, 10th, 15th, 20th, 25th, 30th and the last trading day, and to fall back afterwards.
2. **Reason.** Japanese importers (energy and others) need dollars to pay on those days. They buy through banks at the bank's own fixing rate, so banks buy ahead of 09:55 and price the fix in their favour (Ito and Yamada, NBER WP 22820, 2016, FULL: order flow before the fix is biased toward buying foreign currency and is predictable; banks set a fix above the median transaction price even after 2008). Importers have to pay on due dates, so it recurs. Reason strength: STRONG for existence before 2015. After the 2015 reforms (Ito and Yamada mention reforms of February 2015) I found no figure.
3. **Evidence.** Ito and Yamada (NBER WP 22820, FULL): 5 minutes long then 5 minutes short, switching at the fix (00:55 GMT), "for 15 years" of data (sample start not stated in the sentence I read): **average 1.8 bp** per trade, "slightly above" the bid-ask cost; larger on the 5th and 10th days and month-end (the paper gives no number for them in the text I read). Tick sample for spikes 2006-01-05 to 2013-12-31; regression on the fix gap uses 1999-2013 bank data. After publication: **unknown**. I found no test of the strategy after 2015. Trading commentary says the move does not occur on every gotobi day (practitioner pages, not used for numbers).
4. **Written rules (to be fixed before any test).**
   - Market: USDJPY (exists in `symbols_static.tsv`, forex, digits 3).
   - Days: 5th, 10th, 15th, 20th, 25th, 30th of each month (when it falls on a weekend or holiday, source: rule NOT GIVEN BY SOURCE in the text I read; Ito and Yamada treat "5th and 10th days" and the last trading day as separate dummies).
   - Fix time: 09:55 JST = 00:55 UTC (Japan has no summer time) = **02:55 server in US winter time, 03:55 server in US summer time.**
   - Entry: NOT GIVEN BY SOURCE (the paper tests a symmetric 5 minutes before and after the fix; its regression looks at 09:00 to 09:54 JST). Exit: at the fix, or after it (the paper's strategy flips to short for 5 minutes). Stop and size: NOT GIVEN BY SOURCE.
5. **Cost check.** USDJPY round trip in+out 0.008% = 0.8 bp (P1-0014 sheet). Commission published 9.67 points round trip (`commission_published.csv`, 3.50 USD per lot per side). Spread at server hour 02: tick table median 2 to 3 points Mon-Thu, 2024 M1 table median 2 points; hour 03: median 2 points (ticks), 1 point (2024 M1). Point = 0.001 yen. No financing (held minutes). **Ratio:** effect 1.8 bp against one round trip 0.8 bp = 2.3 to 1; the paper's strategy has an extra flip, so about two round trips (my arithmetic, 1.6 bp) = about 1.1 to 1. Too thin to judge: spread plus slippage at that minute is not known from the project.
6. **Would prove it wrong.** On gotobi days in 2018-2025, the average USD/JPY return from 5 minutes before to the fix is not above the same measure on non-gotobi weekdays by more than the round-trip cost, or the sign flips in more than 40% of years.
7. **Data needed.** USDJPY M1 or M5 bars. Here: only H1 and D1 (H1 bar containing 02:55 / 03:55 server is too coarse). The owner would have to export USDJPY M1 (or M5) from his Mac, 2015 to 2025-11-30.
8. **Status.** NEW (not found in the log).

### Card 2. London 4 pm fix, month-end (USD around the WM/Reuters fix)

1. **Statement.** The dollar rises into the 4 pm London fix and falls afterwards; the pre-fix move is larger at month-end after equity gains abroad.
2. **Reason.** Index-linked managers rebalance currency hedges at the fix rate; dealers take the other side and hedge before the fix (Krohn, Mueller, Whelan, Journal of Finance 79(1), 2024, 541-578, ABSTRACT: dealer inventory risk from "unconditional demand for U.S. dollars" at fixes; futures order flow does not explain it). Melvin and Prins (J. Financial Markets 22, 2015, 50-72): equity hedging at the 4 pm fix; I could not retrieve the abstract. Reason strength: STRONG (forced, timed, repeated).
3. **Evidence.** Krohn et al. (ABSTRACT): nine currencies, 21-year sample (years not stated), "W-shaped" day, reversals imply more than one billion US dollars of swings a day; **no bp figure in the abstract**. NOTE (secondary summary, not checked): month-end pre-fix moves reach the 95th percentile six times as often as normal. No cost test seen. After publication: the London fix was reformed in 2015 (a 2018 paper, J. International Money and Finance 80, "Did the reform fix the London fix problem?", exists; I did not read it); effect in recent years **unknown**.
4. **Written rules.** Market: EURUSD, GBPUSD, USDJPY (all in `symbols_static.tsv`). Fix: 16:00 London; the measured window is a one-minute sample (NOTE). Server time: **18:00 server** when London and New York have the same summer-time status; **19:00 server** in the weeks when US summer time is on and the UK is not (March, and from late October to early November) (my derivation). Days: last trading day of the month (Melvin-Prins condition); direction rule (when to be long USD): NOT RETRIEVED. Entry, exit, stop, size: NOT GIVEN BY SOURCE.
5. **Cost check.** EURUSD in+out 0.007% = 0.7 bp; commission 7.0 points round trip; spread at server hour 18: tick median 0 points, 2024 M1 median 0 (EURUSD, point 0.00001). GBPUSD 0.7 bp. Effect size in bp: missing, so ratio cannot be computed. Need: the paper's pre-fix move in bp.
6. **Would prove it wrong.** Average move from 15:30 to 16:00 London on month-end days in 2018-2025 has no consistent sign by year (fewer than 60% of years the same sign) or is smaller than the round-trip cost.
7. **Data needed.** M1 or M5 for EURUSD, GBPUSD, USDJPY, 2016-2025. Not here (FX has H1/D1 here). Owner's Mac export.
8. **Status.** NEW.

### Card 3. Currencies weaken in their own business hours, strengthen outside

1. **Statement.** A currency tends to lose value during its home market's hours and gain during other regions' hours (EUR/USD: euro up in the US session, down in the European session).
2. **Reason.** Order flow in a currency's home hours is said to push it down (mechanism as the source describes it; I did not read the paper, so the exact reason is NOT VERIFIED). Strength: MEDIUM at best.
3. **Evidence.** Breedon and Ranaldo, J. Money, Credit and Banking 45(5), 2013, 953-965: six pairs, Jan 1997 to May 2007 (NOTE, via CXO Advisory page); **bid-ask spreads consume the gross pattern for most pairs; only EUR/USD stays profitable after spreads** (NOTE); no size given. Later: a Finance Research Letters 2018 paper (27, 99-104; ideas.repec record, ABSTRACT) reports 16 currencies against the dollar, 2010-2015, home currencies depreciate in domestic sessions. Newer than 2015: unknown.
4. **Written rules.** Market: EURUSD. Window: sell EUR in European hours, buy EUR in US hours. Exact hours NOT RETRIEVED (paper not read). Server mapping when the owner fixes the hours: European core hours move by one hour in the weeks when US and EU summer times differ. Exit, stop, size: NOT GIVEN BY SOURCE.
5. **Cost check.** EURUSD in+out 0.7 bp, spread median 0 points in most hours (2024 M1 table, hours 1 to 23 server), commission 7.0 points. Effect size: NOT GIVEN. Ratio impossible. Both directions in one day = two round trips.
6. **Would prove it wrong.** EURUSD H1 bars 2016-2025: mean return in the paper's European window minus mean in the US window is not negative in at least 7 of 10 years.
7. **Data needed.** H1 EURUSD is on disk here (inventory lists H1 and D1; project says forex hourly from 1999). Enough for an hourly version.
8. **Status.** PARTLY MEASURED only in a pooled way: P3-0004 (direction by hour is unstable, correlation 0.15 to 0.22 on H1). Per-currency home-hours not tested.

### Card 4. US index overnight drift, 02:00-03:00 New York (European open)

1. **Statement.** The S&P 500 rose on average in the hour 02:00 to 03:00 ET, when European markets open.
2. **Reason.** Market makers who took inventory at the close sell it back as Europe opens; the compensation is largest after sell-offs (Boyarchenko, Larsen, Whelan, "The Overnight Drift", NY Fed Staff Report 917; FULL via the 2026 post and NOTE). Strength: MEDIUM, and the reason itself has weakened.
3. **Evidence.** Staff Report 917 (NOTE, full text read by the project): sample 1998-2020, S&P E-mini, **3.7% a year = 1.48 bp a day**, hourly 02-03 t = 7.1; Sharpe 1.1 before costs, **-0.5 after bid-ask** (source's own cost remark: not profitable in practice). Liberty Street Economics, 1 July 2026, Boyarchenko-Larsen-Whelan (FULL, fetched today): the window averaged "close to zero" from 2021 to 2025, same in NQ and YM; closing-imbalance dispersion fell from 6.5% to 2.9%; two overnight ETFs launched in 2022 closed after about 14 months. **After publication: vanished.**
4. **Written rules.** Market: US500 (also NAS100, US30). Days: every trading day. Entry 02:00 ET = **09:00 server** (all year; NY time maps fixed). Exit 03:00 ET = **10:00 server**. Stop and size: NOT GIVEN BY SOURCE. Conditional version (only after a negative closing imbalance) needs signed volume: not available from bars.
5. **Cost check.** US500 in+out 0.010% = 1.0 bp (P1-0014); spread median 4 points (0.4 index points) at server hours 9 and 10 (2024 M1 and tick tables); no commission (spread-only market). No overnight financing (1 hour, same day). Effect 1.48 bp (1998-2020) vs about 1.0 bp = 1.5 to 1 gross; 2021-2025 effect about 0 = ratio about 0. Project: the Europe segment of indices gives +0.025 ATR (t 1.97) against cost 0.018 to 0.027 ATR (P3-0131).
6. **Would prove it wrong.** US500 H1 bars 09:00-10:00 server in 2021 to 2025 average return not above 1 bp, as the NY Fed already shows.
7. **Data needed.** H1 US500 here (H1 inventory starts 1999-04 but project says usable hourly history from about 2016-2018, I-015). On disk, testable today, but the answer is already known to be about zero.
8. **Status.** PARTLY MEASURED (segment version P3-0131/0132, nothing for the exact hour). Practical verdict from the source itself: NEGATIVE.

### Card 5. Overnight vs daytime returns on indices (incl. Japan)

1. **Statement.** Most of the long-run index return is earned outside cash hours (close to open), and cash hours add little or are negative.
2. **Reason.** Different clienteles (day-time retail and attention-driven demand vs overnight liquidity premium); Lou, Polk, Skouras, "A tug of war", J. Financial Economics 2019 (ABSTRACT): anomaly profits are earned either wholly overnight or wholly intraday. Strength: WEAK to MEDIUM (a description, not a forced flow). Japan-specific evidence: none retrieved.
3. **Evidence.** A 2025 preprint (arXiv 2507.04481, via ideas.repec record, summary only) says that over 30 years nearly all US stock gains came overnight. Overnight vs day in gold: positive overnight, negative day (J. Economics and Finance 42(3), 2018; ABSTRACT; sample not retrieved). Size per night in bp: NOT RETRIEVED. After publication: unknown.
4. **Written rules.** Market: US500, NAS100, JPN225, GER40. Entry: cash close (US: 16:00 ET = **23:00 server**, all year). Exit: next cash open (09:30 ET = **16:30 server**). For JPN225 and GER40 cash hours I did not verify the CFD tables (`sessions.tsv` shows near 24-hour trading); cash times to be written by the owner. Stop, size: NOT GIVEN BY SOURCE.
5. **Cost check.** US500 in+out 1.0 bp; **financing per night is the issue**: sheet says long +0.13% per week, so about 0.13/7 = roughly 1.9 bp per calendar night (my arithmetic from P1-0014; triple on one night per week not modelled). JPN225 in+out 2.5 bp, spread 70 to 80 points at all hours (point 0.1), long financing +0.07% a week (about 1 bp a night). Project: late-segment long on indices -0.016 R without financing, -0.036 R with (P3-0132).
6. **Would prove it wrong.** US500 average close-to-open return after financing is not above 0 in at least 2 of 3 equal sub-periods of 2016-2025.
7. **Data needed.** H1 for US500, NAS100, JPN225, GER40 here.
8. **Status.** PARTLY MEASURED (P3-0130..0132 late segment, negative after costs).

### Card 6. Gold by session (Asia up, London/New York down; fix hours)

1. **Statement.** Gold rises in Asian hours and falls in London/New York hours.
2. **Reason.** Weak. The London PM fix once drew elevated volume and volatility around it (Caminschi and Heaney, J. Futures Markets 34(11), 2014, 1003-1039, ABSTRACT: elevated volume and volatility after the PM fixing starts, no significant returns after publication of the fix price). The fix was replaced in 2015 (NOTE). Otherwise "it showed up in data". **WEAK.**
3. **Evidence.** Gold overnight positive / day negative: J. Economics and Finance 42(3), 2018 (ABSTRACT, no numbers). A 2026 SSRN preprint attributes 77.2% of gold's log return since July 2024 to Asia hours (summary; short sample in a strong rally, not peer reviewed). Project: see Part 1 (P3-0131).
4. **Written rules.** Market XAUUSD. Hours: Asia / Europe / US segments in UTC as in P3-0131 (ASIA 00:00-07:00, EUROPE 07:00-13:00, US 13:00-20:00 UTC; server = UTC+2 winter, UTC+3 US summer). Stop and size: 1 daily ATR stop was the project's choice, not a source's.
5. **Cost check.** XAUUSD in+out 0.6 bp; spread 2024 median 12 to 16 points at server hours 1 to 8 and 10 to 11 points at 9 to 18 (point 0.01 USD); commission "not set" in the file. Effect per segment 0.01 to 0.03 ATR vs cost about 0.01 ATR (P3-0131), and net negative in the rule test (P3-0132: commodities and metals -0.118 to -0.062 R).
6. **Would prove it wrong.** Already close: P3-0131 gold t = 1.1 to 1.8 in each segment.
7. **Data needed.** On disk: XAUUSD M1 and H1.
8. **Status.** ALREADY NEGATIVE HERE (P3-0131, P3-0132, P3-0140..142 section 3ag).

### Card 7. Intraday momentum: first part of the day predicts the last half hour

1. **Statement.** The return from the previous close to the first half hour (Gao et al.) or the rest of the day (Baltussen et al.) has the same sign as the return of the last 30 minutes of the US session.
2. **Reason.** Option dealers and leveraged-ETF managers hedge by trading with the day's move into the close (Baltussen, Da, Lammers, Martens, J. Financial Economics 142(1), 2021, 377-403, ABSTRACT); Gao et al. (JFE 129(2)) point to late-informed trading and infrequent rebalancing (ABSTRACT, note 3 in the project notes). Strength: MEDIUM to STRONG for the hedging story.
3. **Evidence.** Baltussen et al.: more than 60 futures, 1974-2020, the last 30 minutes predicted by the rest of the day, reverses over the following days (ABSTRACT). Gao et al.: S&P 500 ETF 1993-2013, out-of-sample R-squared 1.2% (NOTE, summary level). Bp per day: NOT RETRIEVED. After publication: no direct test found; a Journal of Futures Markets 2022 paper says an overnight-return variant fails out of sample (NOTE, summary).
4. **Written rules.** Market US500, NAS100, US30. Signal window: previous close to 30 minutes after the open (16:30 to 17:00 server, all year), or per Baltussen "rest of the day" (exact cut-off NOT RETRIEVED). Trade: last 30 minutes of the cash session = 15:30 to 16:00 ET = **22:30 to 23:00 server**. Direction: with the signal. Stop, size: NOT GIVEN BY SOURCE.
5. **Cost check.** US500 1.0 bp round trip; spread 4 points at hour 22 (2024 M1). No financing. Effect size missing: ratio cannot be computed.
6. **Would prove it wrong.** Correlation between first-block and last-block returns on US500 M15/M30 bars is not positive in at least 7 of 10 years, or the bp gain per trade is below 1 bp.
7. **Data needed.** US500, NAS100, US30 M1 are on disk (M1 files for the 15 listed symbols).
8. **Status.** PARTLY MEASURED, negative (P3-0093, 4 definitions, index M15 2017-2018 only; match to the paper's rule unverified).

### Card 8. Pre-FOMC drift

1. **Statement.** US stocks rise in the 24 hours before scheduled FOMC announcements.
2. **Reason.** Unknown. The authors call it a puzzle; premium for uncertainty is proposed (Lucca and Moench, J. Finance 2015; Kurov et al. link it to uncertainty). Strength: WEAK to MEDIUM.
3. **Evidence.** Lucca and Moench, NY Fed Staff Report 512 (NOTE, full text read by the project): **49 bp** in the 24 hours before announcements, sample 1994 to March 2011 (131 meetings), t above 4.5. J. Finance record: September 1994 to March 2011 (ABSTRACT). After publication: Kurov, Wolfe, Gilbert (Finance Research Letters 40, 2021; ABSTRACT, data to December 2019): **essentially disappeared after 2015**. Boguth et al. (2019, as summarised): only with press conferences since April 2011 (summary).
4. **Written rules.** Market US500. Days: scheduled FOMC announcement days (calendar not on disk). Entry: 14:00 ET the day before = **21:00 server** (NOTE); exit just before the announcement (announcement time: 14:15 in the 1994-2011 sample per NOTE; current time from memory, unverified, check Fed calendar). Stop, size: NOT GIVEN BY SOURCE.
5. **Cost check.** US500 1.0 bp round trip plus one night of financing about 1.9 bp (my arithmetic from the 0.13% weekly figure). 49 bp vs about 3 bp = about 16 to 1 in the 1994-2011 sample; after 2015 the effect is reported as about zero, ratio about 0.
6. **Would prove it wrong.** Average US500 return over the 24 hours before the meetings of 2016-2025 is below the cost of 3 bp, or not significant at t 2.
7. **Data needed.** FOMC dates from federalreserve.gov (host not reachable here, I-030; owner or another module must supply). H1 US500 here, though only 2016 and later is usable: at 8 meetings a year that is under 80 events.
8. **Status.** NEW (section 3al not run because the calendar was missing).

### Card 9. Turn of the month

1. **Statement.** Stock indices earn most of their return in the last trading day plus the first three trading days of the month.
2. **Reason.** No explanation fits (payday, risk, behaviour tested and fail, per McConnell and Xu via CXO, NOTE). Newer: month-end liquidity needs of funds (Etula, Rinne, Suominen, Vaittinen, "Dash for Cash", Review of Financial Studies 33(1), 2020, 75-111; ABSTRACT: keywords turn-of-month, short-term reversals, limits of arbitrage; findings not retrieved). Strength: WEAK to MEDIUM.
3. **Evidence.** McConnell and Xu (draft 2006, NOTE): 1987-2005, **0.14% a day** vs -0.01% on other days (value-weighted); 30 of 34 other countries. After publication: Han, Han, Tian (Finance Research Letters 2025, summary only): vanished after 2001 (not verified).
4. **Written rules.** Market US500 etc. D1. Window: close of the last trading day of the month to close of the third trading day of the next month (the paper's four-day interval; exact entry bar NOT GIVEN BY SOURCE). Server time: US close 16:00 ET = 23:00 server. Stop, size: NOT GIVEN BY SOURCE.
5. **Cost check.** US500 in+out 1.0 bp; held 4 days: financing about 0.13% a week x 4/7 = about 7 bp (my arithmetic from P1-0014). Effect per window about 0.14% x 4 = 56 bp (McConnell-Xu, 1987-2005); recent years: unknown. Ratio about 7 to 1 in the old sample, unknown now.
6. **Would prove it wrong.** US500, NAS100, GER40 D1 2009-2025: average return of the four-day window not above that of 4 random days by more than 8 bp.
7. **Data needed.** D1 on disk.
8. **Status.** ALREADY NEGATIVE HERE (P3-0024; P3-0004).

### Card 10. Time-series trend following, diversified, daily bars

1. **Statement.** Markets that rose over the last 1 to 12 months tend to keep rising; those that fell keep falling.
2. **Reason.** Hedgers pay speculators; slow reaction by investors (Moskowitz, Ooi, Pedersen, J. Financial Economics 104(2), 2012, 228-250, ABSTRACT: 58 liquid futures, 1 to 12 month persistence, "speculators profit at the expense of hedgers"). Strength: STRONG in theory, long history.
3. **Evidence.** Same paper: abnormal returns, little factor exposure, best in extreme markets (sample years and Sharpe NOT RETRIEVED). After publication: Kurth, Eisler, Rej, Bouchaud, arXiv 2607.01550 (FULL abstract): about 100 futures 1995-2025, short-term trends "ceased to deliver reliable returns" since about 2009, collapsed on small-tick contracts. A 2026 SSRN paper (summary only) says the ETF-era long-short premium decayed (net Sharpe 0.25).
4. **Written rules.** Markets: a diversified set of CFDs (FX majors, US500, GER40, JPN225, XAUUSD, SpotCrude, BTCUSD...). Signal: sign of return over the look-back (1 to 12 months; exact choice NOT GIVEN in what I read). Rebalance: monthly, volatility-scaled. Server time irrelevant (D1). Stop: NOT GIVEN BY SOURCE.
5. **Cost check.** Entry/exit is cheap (EURUSD 0.7 bp, US500 1.0 bp, XAUUSD 0.6 bp) but financing is large: long US500 +0.13% a week, long XAUUSD +0.28% a week, NatGas long +1.42% a week (P1-0014). Project: financing took 62% to 114% of the gross result (P3-0078). The sheet shows some sides are paid (SpotCrude long -0.31% a week, USDJPY long -0.02%).
6. **Would prove it wrong.** Already logged: part B about zero at zero cost (P3-0078/0079).
7. **Data needed.** D1 on disk.
8. **Status.** ALREADY NEGATIVE HERE (P3-0078, P3-0079, P3-0124, P3-0125).

### Card 11. Buying sharp dips in equity indices (short-term reversal)

1. **Statement.** After a big fall, indices bounce, mostly in stress.
2. **Reason.** Liquidity providers earn a premium when others must sell; most when VIX is high (Nagel, "Evaporating Liquidity", Review of Financial Studies 25(7), 2012, 2005-2039, ABSTRACT). Strength: MEDIUM to STRONG; but it pays when liquidity is worst, so fills are poor.
3. **Evidence.** Nagel: expected returns and conditional Sharpe ratios of liquidity provision rise with VIX (no sample or figures retrieved). Jegadeesh (1990): 2.49% a month, 1934-1987 decile spread in single shares (survey, summary). Index-level CFD evidence: none found. Vendor test of RSI(2) on the S&P 500, Oct 2016 to Oct 2026: +18.1% vs +255.4% buy-and-hold, win rate 71.2%, 73 trades (Backtrex, vendor; NOTE, not independent).
4. **Written rules.** Not given by the sources (no mechanical rule in Nagel). Candidate definitions already tested: RSI(2) pullback and exhaustion. NOT GIVEN BY SOURCE for entry, exit, stop and size.
5. **Cost check.** US500 1.0 bp round trip; dips happen when spreads widen (spread by hour in stress not in the tables). Project: RSI(2) pullback -0.031 / -0.061 R, +0.023 / +0.012 R at zero cost (P3-0037).
6. **Would prove it wrong.** Already: negative after costs in both parts (P3-0037, P3-0090).
7. **Data needed.** H1/D1 on disk; VIX CFD exists in the broker list (VIX, core) but history not checked here.
8. **Status.** ALREADY NEGATIVE HERE (P3-0037, P3-0047, P3-0090, P3-0109, P3-0112).

### Card 12. Opening range breakout on indices

1. **Statement.** A break of the first 5 to 60 minutes' range continues in its direction.
2. **Reason.** Stop orders and momentum chasers at the open; weak as a forced flow. Strength: WEAK to MEDIUM.
3. **Evidence.** Zarattini, Barbon, Aziz (SSRN 4729284, 2024, NOTE full text read): 5-minute ORB on all US stocks 2016-2023, unfiltered, **3.2% a year, Sharpe 0.48**; filtered version 41.6% a year (stocks in play, no slippage in the text). Index CFD replication on mql5 (NOTE, practitioner): gross +0.05 to +0.13 R, net -0.08 to +0.002 R. SPY "noise area": base 178% over 2007-2024 vs buy and hold 227% (NOTE).
4. **Written rules.** US500 cash open 09:30 ET = **16:30 server**; range 5 to 60 min; stop-entry beyond range; exit at close 23:00 server; stop at the opposite side. Size NOT GIVEN.
5. **Cost check.** Index in+out 0.6 to 1.0 bp; spread at the open widens in the project's M15 test (P3-0051 cost on M15 clearly larger).
6. **Would prove it wrong.** Already: 0 of 96 positive (P3-0051).
7. **Data needed.** On disk (M1 US500, NAS100, US30).
8. **Status.** ALREADY NEGATIVE HERE (P3-0051, P3-0052, section 3ah in P3-0140..142).

### Card 13. Halloween effect (November to April vs May to October)

1. **Statement.** Stock indices earn more from November to April than May to October.
2. **Reason.** None convincing: the authors tested several and none fit (Bouman and Jacobsen, American Economic Review 92(5), 2002, 1618-1635, ABSTRACT). **WEAK.**
3. **Evidence.** Same paper: Nov-Apr beat May-Oct in 36 of 37 markets, UK data back to 1694; size in % NOT RETRIEVED. Disputed for the US (Maberly and Pierce 2004, Halloween or January? 2008; summary only). After publication: unknown here.
4. **Written rules.** Market US500, GER40, UK100. Long from the end of October to the end of April; the exact day NOT GIVEN BY SOURCE in the abstract. Server time: US close 23:00 server. Stop: NOT GIVEN.
5. **Cost check.** One round trip is negligible (1.0 bp), but holding six months long costs about 26 x 0.13% = 3.4% in financing at the sheet's weekly figure (my arithmetic from P1-0014, today's rates), unless the other half-year is traded short (short paid about -0.03% a week). Effect size missing: ratio impossible.
6. **Would prove it wrong.** US500, GER40, UK100 D1 since 2009: Nov-Apr minus May-Oct excess return is not positive in at least 12 of 16 years.
7. **Data needed.** D1 on disk (history length of real data to be checked; I-015).
8. **Status.** NEW.

### Card 14. Oil and natural gas inventory report days

1. **Statement.** Crude and natural gas jump around the weekly inventory releases, and the jump follows the surprise.
2. **Reason.** A scheduled public number that forces repricing; traders without the number cannot know direction (Halova, Kurov, Kucher, J. Futures Markets 34(10), 2014, 911-933; Linn and Zhu, J. Futures Markets 24(3), 2004, 283-313; both records only, abstracts not retrieved). Strength: STRONG for the volatility, WEAK for a direction without the consensus forecast.
3. **Evidence.** Energy Economics 48 (2015, 336-349, ABSTRACT): large jump components are often on inventory announcement dates. Size of mean drift: NOT RETRIEVED. After publication: unknown.
4. **Written rules.** Markets SpotCrude, NatGas. Release times (from memory, unverified): petroleum Wednesday 10:30 ET = 17:30 server; gas storage Thursday 10:30 ET = 17:30 server (all year). Direction: needs surprise vs consensus: not on disk. Everything else NOT GIVEN BY SOURCE.
5. **Cost check.** SpotCrude in+out 3.0 bp; spread median 25 points at server hour 17 (2024 M1, point 0.001). NatGas in+out 6.1 bp, spread 5 points at hour 17. Effect size missing.
6. **Would prove it wrong.** The 30-minute absolute move after release is not larger than on normal days, or the post-release 2-hour drift has no relation to the surprise.
7. **Data needed.** SpotCrude M1 (2010+) and NatGas M1 (2017+) on disk; the weekly consensus and actual numbers must be supplied.
8. **Status.** NEW.

### Considered and dropped

- **Treasury month-end** (Hartley and Schwarz, SSRN 3440417, ABSTRACT: long Treasuries the last days of the month, Sharpe about 1; window dressing and index rebalancing by life insurers). Bond forwards exist (USTN10YR-F etc.) but history, spread and financing are not in my tables; no figure retrieved. Candidate for a later round.
- **Option-expiration week.** Needs strikes and open interest; none on disk (survey C17). Pinning evidence (Golez and Jackwerth 2012) is in stock-index futures only.
- **Crypto weekend.** Baur et al. (Finance Research Letters 31, 2019, 78-92, ABSTRACT, project note): time-of-day effects not persistent, lower weekend volume. Cost: BTCUSD in+out 8.8 bp, spread 1,800 to 2,700 points at all hours (point 0.01) (P1-0014; 2024 M1). No reason strong enough.
- **Currency carry and cross-sectional momentum**: not time-of-day edges; FX momentum -0.004% (P3-0080).

---

## Part 3. Ranking

H = high, M = medium, L = low. (a) strength of the reason, (b) evidence after publication, (c) effect size against retail cost, (d) testable today with data on disk.

| Card | (a) Reason | (b) After publication | (c) Effect vs cost | (d) Testable today | Status |
|---|---|---|---|---|---|
| 1 Gotobi Tokyo fix | H | unknown | M (1.8 bp vs 0.8 to 1.6 bp) | L (needs M1/M5 USDJPY from Mac) | NEW |
| 2 London 4 pm fix | H | unknown | unknown (no bp) | L (needs M1/M5 from Mac) | NEW |
| 3 Home-hours FX | M | holds in one 2010-2015 sample | L (spread removed it except EURUSD, old) | M (H1 on disk) | PARTLY |
| 4 Overnight drift 02-03 ET | M | vanished 2021-2025 | L (negative after spread in source) | H | PARTLY / NEGATIVE |
| 5 Overnight vs day | L-M | unknown | L (financing) | H | PARTLY |
| 6 Gold sessions | L | unknown | L (about 1 cost) | H | NEGATIVE |
| 7 Intraday momentum | M-H | not tested | unknown | H (M1 on disk) | PARTLY, negative |
| 8 Pre-FOMC | L-M | vanished after 2015 | H pre-2015, 0 after | M (calendar missing) | NEW |
| 9 Turn of month | L-M | faded | M | H | NEGATIVE |
| 10 Trend following | H | decayed since 2009 | L (financing) | H | NEGATIVE |
| 11 Dip buying | M-H | unknown for indices | L | H | NEGATIVE |
| 12 ORB | L-M | net zero | L | H | NEGATIVE |
| 13 Halloween | L | disputed in US | unknown (financing 3.4%) | H | NEW |
| 14 Energy inventory | H (volatility) | unknown | unknown | M (M1 yes, consensus no) | NEW |

**Three to test first**
1. Gotobi, card 1: strongest forced-flow reason in the list, and 1.8 bp gross is near cost, so it needs a USDJPY M1 export before anything else.
2. London 4 pm fix, card 2: same export, same forced hedging reason, cost of the pair is smallest in the book (0.7 bp); the missing piece is the paper's bp size.
3. Energy inventory days, card 14: only card with a strong reason that is fully on disk (M1); test the size of the move, then ask for the surprise numbers.
Card 8 is worth one cheap check only after someone brings the FOMC dates.

**Honest summary.** Most cards fail or sit at the edge of the cost check. Probably not usable by a retail trader: 4 (negative after spread in its own paper and gone since 2021), 6, 9, 10 (financing), 11, 12 (all already negative here), and 3 (EUR/USD only, 1997-2007 sample). The fix cards (1, 2) are the only ones where the effect is of the same order as the cost and the reason is a forced flow, but spread and slippage inside the fixing minute are unknown, so they may also fail.

---

## Part 4. Gaps

- Papers not read in full: Krohn et al. (abstract only), Melvin-Prins, Breedon-Ranaldo (note only), Baltussen, Gao, Moskowitz, Nagel, Bouman-Jacobsen, Halova et al., Linn-Zhu, Hartley-Schwarz, Etula et al. (abstract or record level). Read in full today: Ito and Yamada NBER WP 22820 (text), Liberty Street 1 July 2026, arXiv 2607.01550 (abstract only).
- Numbers missing: size in bp for cards 2, 3, 7, 13, 14; Halloween and TSMOM sample years; window of the London fix pre-move; Gotobi 5th/10th-day separate means; weekend/holiday rule for gotobi.
- Blocked: publisher and bank sites (Federal Reserve calendar, Bank of Canada PDF, SNB PDF, ScienceDirect, JSTOR). The FOMC calendar is therefore missing (I-030).
- Not verified: the 49 bp pre-FOMC figure and 3.7% overnight figure were read from the project notes, not re-opened. EIA and FOMC release times above are from memory.
- Data on disk: forex H1 and D1 only; M1 for 15 symbols. Inventory "first date" for many symbols (e.g. 1971) is earlier than real hourly history; the project's own loader found about 2016-2018 for indices (I-015).
- My arithmetic (labelled where used): financing per night from weekly percent / 7, round-trip doubling for flip trades, UTC to server conversions.
