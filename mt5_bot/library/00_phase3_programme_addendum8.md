# Phase 3 programme — addendum 8

**Status: FROZEN 2026-12-04, written before part 3 of §3ao is built or run and before any
result of it exists.** Adds a section to `00_phase3_programme.md` (v1.33, SHA-256
`38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) without changing that
file or addendum 6 (SHA-256 `227cc47b7d1af4833bf00d6f1439f3aad28064f6fdb316d600d55a73178df9a2`).
Everything in the programme applies: discovery data only, the common loader with its rules,
the cost model, the survivor rule of §3c with the random benchmark for anything that passes
part A, counting toward N.

## 3aq. The setup library per weekday when one position per instrument blocks trades (owner instruction O-043)

**Why this section exists.** §3ao part 3 is run only if the five weekday versions of a
definition together reproduce the trades of the unfiltered definition. The setups of
P3-0028 hold positions over several H1 bars and days, and the simulation holds one position
per definition and instrument. A signal that the unfiltered definition cannot take because
a position from another weekday is still open is taken by the weekday version. The trades
can therefore differ for that reason alone, and by the text of addendum 6 part 3 would then
not be run. This section says, before the test is made, what is done in that case.

**Order.**
1. The weekday filter is built on signal bars (the weekday of the server date on which the
   signal bar opens, Monday to Friday) and the test of addendum 6 is made on the real
   discovery data: the union of the five weekday versions against the unfiltered definition,
   for every base definition and instrument, in the H1 cells index, fx_major_minor and
   fx_cross of P3-0028, with the current loader rules.
2. If the trades are identical everywhere, §3ao part 3 is run as written in addendum 6 and
   this section is not used.
3. If they differ, part 3 of §3ao is not run (as addendum 6 says) and §3aq is run instead,
   but only if all three of the following hold; otherwise nothing is run and that is reported:
   - (a) the five weekday signal sets are disjoint and together equal the unfiltered signals
     exactly (signals on a Saturday or Sunday server date are counted and listed; they belong
     to no weekday definition);
   - (b) with the filter switched off the changed code gives exactly the trades of the
     unchanged code (same entry bars, sides, fills, stops, exits);
   - (c) every difference between the union and the unfiltered trades is a signal that the
     unfiltered definition did not take because a position of the same definition and
     instrument was open (or a later trade moved by such a case). Their number is reported
     per cell and as a share of the trades.

**§3aq, counted.** Every base definition of P3-0028 in those three H1 cells, restricted to
signal bars of one weekday: five definitions per base definition (345 base definitions in
the registry of P3-0028 give 1,725; the number is whatever the code gives and is reported).
One position per definition and instrument within each weekday definition, as a trader of
that weekday rule alone would have. Code, parameters, exits and part boundaries of P3-0028
unchanged; the current loader rules. Either §3ao part 3 or §3aq is run and counted, never both.

**Reported with it**: as in addendum 6 (mean R per weekday of each base definition, parts A
and B side by side, after costs and at zero cost where the code gives it; whether the best
weekday of part A is above the others in part B; the rank correlation over the five
weekdays between the parts, averaged over base definitions, per cell; the number expected
to pass by luck beside every count), and the unfiltered definitions rerun with the current
loader rules as the comparison (not counted again).
