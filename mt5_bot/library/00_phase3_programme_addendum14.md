# Phase 3 programme, addendum 14: §3aw first "edge first" test — the euro in European and in US business hours (O-093, D-100)

Frozen before anything in it is built or run. Programme and addenda 1-13 unchanged. Discovery data only (main loader,
rules v5), cost model cm-mt5-0.1, parts A / B as the programme defines them for forex H1. Survivor rule §3c unchanged.

## Why
Owner, O-093: "find the edge ... written edge". Method D-100: an edge card first (reason, rules, cost, what proves it
wrong), then one test. Edge book: `research_notes/edge_first/EDGE_BOOK_draft.md`. Of its 14 cards, the two with a
forced-flow reason and an effect near the cost (Tokyo fixing, London fixing) need one-minute forex bars that are only
on the owner's Mac. This section tests the one card of the same family that the data on disk can test: card 3.

## The edge as written (card 3)
- Tendency: a currency loses value during its home market's business hours and gains outside them. For EUR/USD: the
  euro falls in European hours and rises in US hours.
- Reason given by the source (Breedon and Ranaldo 2013, read only through earlier project notes): order flow in the
  home hours. Strength: medium. The same source says the spread removed the pattern for most pairs and only EUR/USD
  stayed profitable in 1997-2007. The video the owner sent (O-092) shows the same leg: sell EUR/USD at 5 a.m., close
  at 1 p.m. London time.
- What would prove it wrong (written before the run): the sell leg is not positive after costs in both parts of the
  discovery data, or it is positive in fewer than 60% of the calendar years.

## Definitions (3 counted)
Market: EURUSD, H1 bars. Days: every trading day Monday to Friday (the video marks days on a calendar that could not
be read; "every weekday" is the LEAD'S). One trade per day and definition, fixed size, no stop, no target (the paper
gives none; the video shows a stop of 1% that an 8-hour EUR/USD trade would almost never reach; "no stop" is the LEAD'S).
- W1 sell at 05:00 London time, buy back at 13:00 London time (the video's leg).
- W2 buy at 13:00 London time, sell at 21:00 London time (= 16:00 New York when the clocks agree; the US-hours leg;
  hours the LEAD'S, the paper's own hours were not retrieved).
- W3 W1 and W2 on the same day, as one definition (two round trips a day).
London time is turned into server time for every date with the time-zone database (server = New York + 7 hours), so
the entry hour shifts by one hour in the weeks in which US and UK summer time differ. Entry and exit at the open of
the H1 bar that starts at that hour; a day without both bars is skipped and counted.
Cost: cm-mt5-0.1 exactly as in the other H1 forex sections (spread of that hour and commission); no financing (flat
before the daily break).

## Description (not counted), run first
For EURUSD: mean H1 return by London hour, per part and per calendar year; the same for the two windows before costs;
and, as a control, the same two windows on USDJPY and GBPUSD (description only, no rule, not counted).

## Reported
Per definition and part: trades, mean per trade in basis points before and after costs, weekly t, share of calendar
years positive after costs, result by weekday, result by year, and the cost of one round trip in basis points next to
the gross mean. The verdict against "what would prove it wrong" in one line.

## Counting
3 definitions, N + 3. Run IDs: P3-0189 (description), P3-0190 (definitions). Nothing here opens confirmation,
validation or sealed data. A pass makes a candidate for one confirmation run; it is not a result on unseen data.
