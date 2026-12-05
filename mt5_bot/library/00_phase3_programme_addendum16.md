# Phase 3 programme, addendum 16: §3ay the euro in European and US hours with the measured clock (correction of §3aw)

Frozen before anything in it is built or run. Programme and addenda 1-15 unchanged. Cost model cm-mt5-0.1, parts A / B
and survivor rule §3c exactly as in addendum 14. PLAN.md and gate.py unchanged.

## Why
Addendum 14 turned London time into server time with "server = New York + 7 hours" for every date. Measurement
P1-TB01 (tick volume and bar times only, discovery data `8c1cdac9326c644a`, `research/p1_timebase/findings.md`)
shows that this is not the clock of the EURUSD H1 bars in two kinds of weeks:
1. up to 2016, in the weeks in which US and UK summer time differ, the bars follow the European clock (London + 2);
2. in the weeks of Monday 2014-11-24 to 2017-06-12 and 2017-11-06 to 2018-02-19 all bars are stamped one hour later
   (London + 3), in winter and in summer; the cause is unknown.
So W1-W3 of §3aw traded one hour away from the written London hours in those weeks (most of them in part B). The
card says London time. This section runs the same three definitions on the measured clock. It is a new logged
variant and counts; the §3aw numbers stay in the log as they are.

## Clock of the bars, discovery data (from P1-TB01, fixed here before the run)
The week of a trading day is the week of its Monday. Server hour = London wall-clock hour + K:
- Mondays up to 2014-11-17: K = 2 in every week (1999-2001 on weak evidence, see P1-TB01);
- Mondays 2014-11-24 to 2017-06-12: K = 3;
- Mondays 2017-06-19 to 2017-10-23: K = 2;
- Mondays 2017-11-06 to 2018-02-19: K = 3;
- Mondays from 2018-02-26: server = New York + 7 hours by the time-zone database (K = 2, and 3 in the weeks of
  2018-03-12, 2018-03-19 and 2018-10-29);
- weeks of Monday 2017-03-13, 2017-03-20 and 2017-10-30: clock not decidable in P1-TB01. No trade in these weeks;
  they are counted as skipped. (Skipping is the LEAD'S.)

## Definitions (3 counted)
W1c, W2c, W3c = W1, W2, W3 of addendum 14 word for word (EURUSD H1, every weekday, sell 05:00 buy back 13:00 London;
buy 13:00 sell 21:00 London; both), with the clock above in place of "New York + 7". Nothing else differs.
What would prove the card wrong is unchanged: W1c not positive after costs in both parts, or positive in fewer than
60% of the calendar years.

## Reported
Everything addendum 14 lists, for W1c-W3c, next to the §3aw figures. In addition (description, not counted): the
result of the weeks whose clock changed against the result of the weeks whose clock did not, and the mean H1 return
by London hour on the measured clock per part.

## Which definition may go to confirmation
Only a definition that meets the §3c thresholds in THIS run (measured clock). The §3aw versions are not sent: their
clock was off in the weeks above. If none of W1c-W3c meets the thresholds, this card has no candidate; that is
reported in full and nothing is changed to make one.

## Clock of the confirmation period, fixed before any confirmation bar is read (run P1-TB02)
Only bar times are read, through the loader's period "structure" (it returns the time column and nothing else; no
price and no volume of 2019-01-01 to 2022-11-30 is opened). For EURUSD H1, per week: first and last bar.
- first bar Monday 00:00 and last bar Friday 23:00: server = New York + 7 hours by the time-zone database (in the
  discovery data all 60 normal weeks at the unshifted clock from 2017-06-19 look like this);
- first bar Monday 01:00 and last bar Saturday 00:00: server = New York + 8 hours (the shifted weeks look like this);
- any other week: the clock of the nearest earlier week that has one of the two patterns; these weeks are listed.
If more than 10% of the weeks have neither pattern, no confirmation run is made until the clock is settled another
way. Limit, stated now: for the weeks in which US and UK summer time differ this rule rests on three weeks of 2018.

## Counting
3 definitions, N + 3. Run IDs: P1-TB02 (bar times of the confirmation period, not counted), P3-0192 (W1c-W3c on
discovery data). Nothing here opens confirmation, validation or sealed prices. A confirmation run, if a definition
qualifies, goes through gate.py once, with its definition file frozen first; it is logged separately.
