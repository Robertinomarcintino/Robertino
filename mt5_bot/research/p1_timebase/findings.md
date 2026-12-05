# P1-TB01: which clock do the H1 bar stamps follow? (tick volume and bar times only)

Run **P1-TB01** (not counted; no rule, no return, no price used). Data hash `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`, loader rules v5 (D-034, D-035, M15, D-046, D-056, D-057, D-061), cost model tag cm-mt5-0.1 (not used). Bars 1999-01-04 .. 2018-12-31 through the main loader, forex H1 cell long:fx_major_minor: EURUSD 124,024, GBPUSD 123,939, USDJPY 123,928 bars; no bar with zero tick volume. Nothing after the discovery cut-off was read. Code: `research/p1_timebase/timebase.py`, `run_timebase.py`; test `research/tests/test_p1_timebase.py`; tables in `tables/` (all `tb_P1-TB01_*.csv`, each with the run footer).

How it is measured. A bar belongs to the server week of its Monday; the kind of week comes from real time-zone rules (zoneinfo) at the Wednesday of that week: (a) US+UK winter, (b) US+UK summer, (c) spring mismatch (from 2007: US summer, UK winter, March; up to 2006: UK summer, US winter, late March/early April), (d) autumn mismatch (US summer, UK winter; exists from 2007 only, the old rules changed both on the same Sunday). Year = year of the Monday. Tick volume of each bar is divided by the mean of its instrument-year (volume grew 20-fold), then averaged by server hour; "ALL3" pools the three instruments. "Step" = largest rise of the hour's share of the day over the hour before, in server hours 7..12 ("London-type") and 13..18 ("US-type"). Per-instrument and per-year versions: `steps_by_year_kind`, `steps_by_block_kind`, `profile_by_*`.

What the steps are anchored to (reading, not proven from volume alone): under New York + 7 = London + 2 the 08:30 New York data time falls in server hour 15 all year, 09:30 in 16, 08:00 London in 10, and 08:00 Frankfurt (= 07:00 London) in 9. In 1999-2014 the London-type step sits at 9 and the US-type step at 15 in both seasons, which fits that clock exactly (`expected_server_hours.csv` has the predictions per kind of week).

## (1) Normal weeks: is the stamp New York + 7 = London + 2 in every year?

Largest-rise hour, ALL3 (weeks / bars behind each cell in `steps_by_block_kind.csv`):

| block | winter weeks: London-type / US-type step | summer weeks: London-type / US-type step |
|---|---|---|
| 1999-2006 | 9 / 15 (171 wk, 60,645 bars) | 9 / 15 (238 wk, 84,828 bars) |
| 2007-2012 | 9 / 15 (110 wk, 38,335) | 9 / 15 (184 wk, 65,611) |
| 2013-2018 | 10 / 16 (109 wk, 37,812) | 10 / 15 (183 wk, 65,392; EURUSD and USDJPY alone: 9) |

The 2013-2018 row mixes two regimes, so a week-by-week test was added: each normal week's Tue-Thu volume profile (3 instruments) is compared with the 2008-2012 profile of the same season, shifted by -2..+2 hours (best correlation wins; `week_shift.csv`, `shift_segments_normal_weeks.csv`). Weeks at shift 0 / +1 hour (stamps one hour later than 2008-2012):

| block | winter weeks at shift -1 / 0 / +1 | summer weeks at shift -1 / 0 / +1 |
|---|---|---|
| 1999-2006 (unreliable, see below) | 49 / 115 / 2 | 56 / 177 / 3 |
| 2007-2012 | 4 / 105 / 1 | 6 / 177 / 0 |
| 2013-2018 | 0 / 41 / 66 | 0 / 108 / 74 |

(Weeks at -2 or +2: 8 in 1999-2006, 2 in 2007-2012, 2 in 2013-2018; all in `shift_own_season_by_block.csv`.)

Exact periods of the shift (normal weeks, Monday dates):
- shift 0 from 2002-01 to 2014-11-17: 609 of 639 normal weeks, the 30 others are isolated single weeks (mostly holiday weeks);
- **+1 hour from 2014-11-24 to 2017-06-12**, in winter and in summer;
- 0 from 2017-06-19 to 2017-10-23; **+1 again 2017-11-06 to 2018-02-19**; 0 from 2018-02-26 to 2018-12-17. (The week of 2017-10-30 is a mismatch week, so the change is placed between 2017-10-23 and 2017-11-06.) The changes fall on no daylight-saving date.
- Season check: a summer week compared with the WINTER reference is at shift 0 in 175 of 184 weeks (2007-2012) and 107 of 183 (2013-2018, the rest +1); a stamp tied to a clock without daylight saving would show a constant 1-hour winter/summer difference. None is seen, so winter and summer stamps are the same relation to New York and London (the two move together) in each regime.
- 1999-2001: volume is thin (median about 250 ticks per hour) and the daily profile differs in shape, so the shift test is unreliable there (it says -1 in many weeks); the London-type step is at 9 as later. Weak evidence either way.

Answer: from 2002 to 2014-11 and in 2017-06..10 and 2018-02..12 the stamps agree with each other in both seasons and place the 08:30 New York time in server hour 15, i.e. New York + 7 = London + 2. In 2014-11-24..2017-06-12 and 2017-11-06..2018-02-19 everything appears one hour later (US step at 16 in both seasons: server = New York + 8 = London + 3 if the events are the same). That is a shifted period, not a DST effect.

## (2) Mismatch weeks: US clock or European clock?

Predictions from 2007: New York + 7 keeps New York events fixed and moves London events one hour LATER (shift +1); London + 2 keeps London events fixed and moves New York events one hour EARLIER (shift -1). Up to 2006 (UK summer, US winter) the signs are reversed. Test: shift of the London window (hours 6..13) and of the US window (12..20) against the normal weeks within +-8 weeks (`mismatch_week_window_shifts.csv`; counts -1/0/+1):

| block, kind | weeks | London window | US window | step hours London-type / US-type (ALL3; normal weeks of the block for comparison) |
|---|---|---|---|---|
| 1999-2006 spring | 8 | 2/6/0 | 1/4/3 | 9 / 16 (normal 9 / 15) |
| 2007-2012 spring | 14 | 2/12/0 | 7/6/1 | 9 / 14 (normal 9 / 15) |
| 2007-2012 autumn | 6 | 1/4/1 | 3/3/0 | 9 / 14 |
| 2007-2016 both (35 weeks) | 35 | 3/31/1 | 21/11/3 | per year in `steps_by_year_kind.csv` |
| 2017-2018 (6 weeks) | 6 | -1/0/+1: 1/2/3 | 1/5/0 | 2018: spring 10 / 15, autumn 10 / 15; 2018 summer 9 / 15 |

Answer: up to 2016 the stamps follow the EUROPEAN clock (London + 2): London-type events do not move (31 of 35 weeks at 0 against 1 at +1, where New York + 7 predicts +1), New York events appear one hour earlier (21 of 35 at -1, 3 at +1). The steps agree (US-type step 14 instead of 15, 2007-2012). Before 2007 the 8 spring weeks lean the same way (London window 6 of 8 at 0; US window 3 at +1, 1 at -1, which is what London + 2 predicts for the old rules), but 8 weeks is little. In 2018 the three mismatch weeks (2018-03-12, 03-19, 10-29) show London +1 and US 0, i.e. the US clock (New York + 7); only 2018-10-29 has clean neighbours, the two March weeks have neighbours from the shifted winter. 2017 is not decidable (its weeks sit next to the shift changes).

## (3) Week edges (EURUSD, weeks with a Wednesday bar; first and last week of the data dropped; GBPUSD and USDJPY and ALL3 in `week_edges_by_*`)

| block, kind | weeks | Mon 00:00 | Mon 01:00 | Fri 23:00 | Sat 00:00 |
|---|---|---|---|---|---|
| 1999-2006 winter | 170 | 0 | 166 | 169 | 158 |
| 1999-2006 summer | 238 | 0 | 235 | 237 | 226 |
| 1999-2006 spring mismatch | 8 | 0 | 8 | 7 | 7 |
| 2007-2012 winter | 110 | 0 | 108 | 107 | 35 |
| 2007-2012 summer | 184 | 0 | 183 | 179 | 61 |
| 2007-2012 spring / autumn mismatch | 14 / 6 | 0 / 0 | 14 / 6 | 11 / 4 | 0 / 1 |
| 2013-2018 winter | 106 | 24 | 103 | 103 | 54 |
| 2013-2018 summer | 183 | 50 | 183 | 182 | 86 |
| 2013-2018 spring / autumn mismatch | 15 / 6 | 2 / 2 | 15 / 6 | 10 / 5 | 0 / 0 |

Reading (counts of the first and last bar of the week are in `first_bar_of_week.csv`, `last_bar_of_week.csv`; no Sunday bar exists):
- Until 2016 the week starts Monday 01:00, never 00:00 (0 of about 1,100 weeks), and ends Friday 23:00, usually with an extra Saturday 00:00 bar (about 95% of weeks 1999-2006, 0% in 2007-2009, about 55% from 2010). Monday 00:00 appears only from 2017: all 60 normal weeks in the shift-0 period 2017-06-19 on have Mon 00:00 .. Fri 23:00 and no Saturday bar; the shifted weeks (133) almost all start Mon 01:00 (14 start 00:00) and 115 end with a Saturday 00:00 bar.
- With stamps = New York + 7 the market week (Sunday 17:00 to Friday 17:00 New York) is Monday 00:00 .. Friday 23:00. That is exactly what the 2017-06+ shift-0 weeks show; the shifted weeks (Mon 01:00 .. Sat 00:00) fit New York + 8, as the volume says. The 1999-2014 weeks, whose volume clock equals the shift-0 clock, start an hour late (no Mon 00:00 bar) for a reason not visible in the data (vendor/broker weekly open) and are no evidence for New York + 8 since their volume steps say otherwise.
- Mismatch weeks 2007-2018 (EURUSD, 41 weeks) end with a Friday 22:00 bar instead of 23:00 in 11 weeks (27%), against 5 of 294 (2%) normal weeks 2007-2012 and 0 of 289 in 2013-2018. A London + 2 clock with the US already on summer time closes at 21:00 UTC = 23:00 server, so the last bar is 22:00; a minority of weeks only, so weak support for the European clock. The three 2018 mismatch weeks have Mon 00:00 and Fri 23:00, as the US clock gives.

## (4) Conclusion

London wall-clock hour to server hour of these bars, per block (normal weeks: server = London + 2 = New York + 7, hence London 08:00 = server 10):
- **1999-2006:** London + 2 all year in normal weeks (steps 9 / 15, both seasons); mismatch weeks follow London + 2, so New York + 7 would be wrong by one hour in those 2 to 4 weeks. Confidence: **moderate** for 2002-2006, **weak** for 1999-2001 (thin volume, odd profile) and weak for the mismatch rule (8 weeks).
- **2007-2012:** London + 2 all year, including mismatch weeks (31 of 35 weeks 2007-2016 show London fixed); New York + 7 is wrong in the March and late-October/early-November weeks. Confidence: **strong** (110 + 184 normal weeks at shift 0 and 20 mismatch weeks, steps unanimous across instruments).
- **2013-2018:** the rule is NOT constant. 2013-01 to 2014-11-17 as 2007-2012 (strong). **2014-11-24 to 2017-06-12 and 2017-11-06 to 2018-02-19 the stamps are one hour later than that: London 08:00 = server 11 (London + 3 = New York + 8)**, in both seasons, with the EU-type mismatch behaviour still visible up to 2016 (London fixed, US earlier). 2017-06-19 to 2017-10-23 and 2018-02-26 to 2018-12-17 back at London + 2. Confidence that the shifted periods exist: strong (66 + 74 normal weeks, week edges agree); about the mismatch rule in 2017-2018: weak (6 weeks, the 3 clean-ish ones point to New York + 7).

Does not fit: (i) the shifts of 2014-11, 2017-06, 2017-11 and 2018-02 are not daylight-saving dates and one of them lasts only the winter; cause unknown, not explained by tick volume; (ii) the 2013-2018 summer London-type step is 10 for ALL3 but 9 for EURUSD and USDJPY because two regimes are pooled; (iii) the week opens at 01:00 until 2016 although stamps say New York + 7; (iv) the shift test is relative to the 2008-2012 profile, so it proves "same as 2008-2012", and the absolute anchor (New York + 7 = London + 2) rests on the steps at 9 / 15 and on the 2017-06+ week edges; (v) 1-3 week cells are noisy and the mismatch counts are small (weeks per cell in the csv); no test of significance was made.
