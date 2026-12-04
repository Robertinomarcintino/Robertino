# Phase 3 programme — addendum 6

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`)
without changing that file. Everything in the programme applies: discovery data only, the
common loader with its rules, the cost model, the survivor rule of §3c with the random
benchmark for anything that passes part A, counting toward N, rule D-074.

## 3ao. Day of the week: the open/close rules, the plain direction of the session, and the setup library, each for single weekdays (owner instruction O-043)

**The owner's question:** were the opening and closing candle patterns tested on specific
days, and other strategies picked for specific days of the week?

**What exists.** The weekday alone was one of the conditions of search stage 1 (P3-0020: every
weekday, long and short, three exits, on H1, H4 and D1 bars of every cell; no survivor), a
feature of the context model and of the models of §3aa, and a split of the gold overnight
test. Not tested: the rules of §3am per weekday; the direction of the session per weekday
on the M15 session data; the setup library per weekday.

**Weekday** = the day of the week of the server date on which the session opens (parts 1 and
2) or on which the signal bar opens (part 3). Monday to Friday; a weekday with a different
name in server time than in the exchange's time is still taken by server date.

**Part 1, counted: the open/close rules per weekday.** The 27 definitions of §3am part 2, on
its three cells, each restricted to the sessions of one weekday: 27 × 5 × 3 = 405.
Sessions, candles, entries, stops and exits exactly as in §3am.

**Part 2, counted: the plain direction of the session per weekday.** On the same three
cells: buy, or sell, at the open of the second M15 bar of every session of one weekday; exit
at the open of the session's last M15 bar; stop 0.5 D. 5 weekdays × 2 sides × 3 cells = 30.

**Part 3, counted: the setup library per weekday.** Every definition of run P3-0028 (the
price-action setups of §3b) in the H1 cells of the harness of the classes index,
fx_major_minor and fx_cross, each restricted to signal bars of one weekday: five
definitions per base definition; the number is whatever that gives and is reported. Code,
parameters, exits and part boundaries of P3-0028 unchanged; the current loader rules. If the
P3-0028 code cannot take a weekday filter without changing its results for the unfiltered
case (to be shown by a test that the five weekdays together reproduce the unfiltered trades),
part 3 is not run and that is reported.

**Reported with all parts** (descriptive, part A and part B side by side): per base
definition the mean R of each weekday; whether the weekday that was best in part A is above
the others in part B; the rank correlation over the five weekdays between part A and part B,
averaged over base definitions, per cell. With five times as many definitions the number
expected to pass by luck is five times as large; it is shown beside every count.
