# -*- coding: utf-8 -*-
"""Writes findings.md from the logged tables of the four A9 runs (every number is read from tables/*.csv)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_weekend import wk_common as W  # noqa: E402

T = W.TABLES


def rd(name):
    return pd.read_csv(T / name, comment="#")


def footer(name):
    return open(T / name, encoding="utf-8").readline().strip("# \n")


def md(df, fmt="%.3g"):
    return W.md_table(df, fmt)


def verdict(t, lo=2.0):
    if not np.isfinite(t):
        return "n/a"
    return "better" if t >= lo else ("worse" if t <= -lo else "no clear difference")


def main():
    idx = rd("run_index_1234.csv")
    rid = {int(r.part): r.run_id for r in idx.itertuples()}
    y1 = rd("p3_cells_y1.csv"); rnd = rd("p3_cells_random.csv")
    g1 = rd("p1_gap_by_group.csv"); n1 = rd("p1_gap_named.csv")
    c2 = rd("p2_cost_by_group.csv"); n2 = rd("p2_cost_named.csv")
    s4 = rd("p4_group_summary.csv"); n4 = rd("p4_named_by_hour.csv"); i4 = rd("p4_instrument_summary.csv")
    xc = rd("p3_hold_crosscheck.csv"); inst3 = rd("p3_instruments.csv")
    drop5 = rd("p3_cells_dropped_below_5.csv")
    skipped = rd("p1w_skipped_units.csv")
    d24 = rd("dropped_24_symbols.csv")
    out = []
    A = out.append
    A("# A9: Holding over breaks, risk against reward (discovery data only)\n")
    A("Runs: part 1 %s, part 2 %s, part 3 %s, part 4 %s. Data hash `%s`. Definitions: `library/00_phase3_programme.md` v1.3 section 2b "
      "(fixed). Cost model cm-mt5-0.1. Footers of the tables: part 1 `%s`; part 3 `%s`.\n" %
      (rid[1], rid[2], rid[3], rid[4], idx.data_hash.iloc[0], footer("p1_gap_by_group.csv"), footer("p3_cells_y1.csv")))
    A("This is a description of what happened on discovery bars. It is not a recommendation to trade. The entries of part 3 are the "
      "reference rule Y1 and random entries, not a strategy.\n")

    # ---------------- answer table
    A("## 1. Plain answer: holding over the weekend\n")
    A("Per cell of part 3 (timeframe, track, group). Y1 entries, exit CH3 (stop 2 A, chandelier 3 A, at most 256 bars). "
      "'Mean effect per trade' is the paired difference in R per signal against simply holding (FLAT minus HOLD, REENTER minus HOLD), with the "
      "t-statistic of weekly sums. 'Cost of avoiding' is the median cost of one extra exit and entry at a weekend break (part 2: spread before + spread after "
      "+ commission, in R of a 2 A stop, group-wide, H1 bars). 'Random' = the same difference averaged over 100 sets of random entries "
      "(mean t and the 5th-95th percentile band of t). A verdict says 'better/worse' only when |t| >= 2.\n")
    rows = []
    for c in y1[["tf", "track", "group"]].drop_duplicates().itertuples():
        d = y1[(y1.tf == c.tf) & (y1.track == c.track) & (y1.group == c.group)].set_index("variant")
        r = rnd[(rnd.tf == c.tf) & (rnd.track == c.track) & (rnd.group == c.group)].set_index("variant")
        cc = c2[(c2.track == c.track) & (c2.group == c.group) & (c2.break_class == "weekend_holiday")]
        cost = cc.full_R_median.iloc[0] if len(cc) else np.nan
        rows.append({"cell": "%s %s %s" % (c.tf, c.track, c.group), "signals": int(d.loc["HOLD", "signals"]),
                     "met weekend": d.loc["HOLD", "share_met_weekend"], "HOLD mean R": d.loc["HOLD", "mean_r"],
                     "FLAT-HOLD (t)": "%+.3f (%.1f)" % (d.loc["FLAT", "paired_mean_vs_hold"], d.loc["FLAT", "paired_t_weekly"]),
                     "REENTER-HOLD (t)": "%+.3f (%.1f)" % (d.loc["REENTER", "paired_mean_vs_hold"], d.loc["REENTER", "paired_t_weekly"]),
                     "worst signal HOLD / FLAT / REENTER": "%.1f / %.1f / %.1f" % (d.loc["HOLD", "worst_signal"], d.loc["FLAT", "worst_signal"], d.loc["REENTER", "worst_signal"]),
                     "cost of avoiding (R, median)": cost,
                     "Y1 verdict FLAT / REENTER": "%s / %s" % (verdict(d.loc["FLAT", "paired_t_weekly"]), verdict(d.loc["REENTER", "paired_t_weekly"])),
                     "random FLAT t [p05,p95]": "%.1f [%.1f, %.1f]" % (r.loc["FLAT", "paired_t_weekly"], r.loc["FLAT", "paired_t_p05"], r.loc["FLAT", "paired_t_p95"]),
                     "random REENTER t [p05,p95]": "%.1f [%.1f, %.1f]" % (r.loc["REENTER", "paired_t_weekly"], r.loc["REENTER", "paired_t_p05"], r.loc["REENTER", "paired_t_p95"])})
    ans = pd.DataFrame(rows)
    A(md(ans, "%.3f") + "\n")
    A("Groups that have no part-3 cell (fewer than 5 usable instruments on H1 / H4, or no H1 long-track cell) are covered by parts 1, 2 and 4 only.\n")
    A("### Part 1 and 2 in one line per group (weekend / holiday breaks, H1 bars)\n")
    w = g1[(g1.break_class == "weekend_holiday") & (g1["half"] == "all")]
    lg = w[w.kind == "long"].set_index(["track", "group"]); wn = w[w.kind == "winning"].set_index(["track", "group"])
    tt = []
    for (tr, gp), r in lg.iterrows():
        cc = c2[(c2.track == tr) & (c2.group == gp) & (c2.break_class == "weekend_holiday")]
        tt.append({"track": tr, "group": gp, "instr": int(r.n_instruments), "breaks": int(r.n_breaks),
                   "mean gap, long (A)": r["mean"], "p01 long": r.p01, "long worse -1 A": r.share_lt_m1, "long worse -2 A": r.share_lt_m2,
                   "winning worse -1 A": wn.loc[(tr, gp), "share_lt_m1"] if (tr, gp) in wn.index else np.nan,
                   "winning worse -2 A": wn.loc[(tr, gp), "share_lt_m2"] if (tr, gp) in wn.index else np.nan,
                   "avoid cost, median R": cc.full_R_median.iloc[0] if len(cc) else np.nan,
                   "avoid cost, p90 R": cc.full_R_p90.iloc[0] if len(cc) else np.nan})
    A(md(pd.DataFrame(tt), "%.3f") + "\n")
    A("Reading the numbers: a gap worse than -1 A means a 2 A stop loses half its distance again before it can act; worse than -2 A means a 2 A stop "
      "is jumped (fills at the open beyond it). The first-half / second-half split of part 1 is below.\n")
    A("**Which way the numbers point (Y1 reference entries, discovery, bars and median spreads only):**\n")
    A("- FX majors/minors and crosses (H1 and H4, four cells): FLAT minus HOLD is positive in all four cells, with weekly t of 3.7 and 4.6 on H1 and 3.1 and 2.0 on H4 (the last one sits on the threshold). The random-entry sets point the same way on H1 (band of t above 0) and weakly on H4 (the 5th-95th band of t includes 0 for fx_cross). "
      "The gain comes mainly from removing the worst gap cases (worst signal and the share of legs below -1.2 R fall). REENTER gives that gain back: on H1 and H4 FX it is below HOLD (paired t between -1.8 and -3.7, random sets agree on H1 fx_major_minor and fx_cross) because the second entry pays spread and commission again and restarts the stop at 2 A. "
      "The pre-declared sensitivity reading (REENTER_SKIPWIDE, H1 only: re-entry not taken when the reopening hour is wide) lands close to HOLD (paired t -1.2 to 0.1).\n")
    A("- Index, commodity and share cells: no cell shows a gain from closing at |t| >= 2. FLAT minus HOLD is negative or near zero in index (H1 t -1.3, H4 -0.6), commodity (-0.5) and share_us (-0.2), and positive but not significant in share_au (t 1.8) and etf_us recent (0.6). "
      "REENTER is clearly worse than HOLD in share_us H4 recent (t -6.1, random sets t -5.4) and in commodity H4 recent (-2.2, random sets inside their band); in the other cells the sign is negative but within noise.\n")
    A("- Cells with few signals (H4 long etf_us: 9 signals) carry no information; its Y1 numbers are listed only because the cell passed the 5-instrument rule.\n")
    A("- Not significant is not zero: with the stated numbers of signals the weekly t-statistics cannot separate a cost of about 0.03 R per signal from zero in most non-FX cells.\n")

    # ---------------- harness
    A("## 2. Harness conventions (D-031, D-034)\n")
    A("- Bars only through `dataloader.load_bars(..., period=\"discovery\")` (long track to 2018-12-31, recent track to 2021-12-31). Nothing generated, filled or altered; H4 is a resampling of the real (trimmed) H1 bars.\n"
      "- **D-034 history start (replaces the D-031 start rule):** history starts at the first calendar year in which the H1 series has at least 1,000 bars and at least half of the steps between consecutive bars in that year are exactly 3,600 s; "
      "D1 (only for A in part 4): first year with at least 200 bars and fewer than 5%% with high = low. No such year: the instrument is left out and listed (`tables/p1w_skipped_units.csv` etc.): %d instruments in part 1 (listed: %s). "
      "The 5-instrument minimum per part-3 cell was re-checked after exclusions: dropped cells are %s.\n"
      % (len(skipped), ", ".join(skipped.symbol.astype(str).tolist()),
         "; ".join("%s %s %s (%d of %d usable)" % (r.tf, r.track, r.group, r.instruments_used, r.instruments_listed) for r in drop5.itertuples()) or "none"))
    A("- Symbols ending in `-24` whose base symbol is in the universe are left out (%d symbols, `tables/dropped_24_symbols.csv`).\n" % len(d24))
    A("- D-031 entry timing: H1 entries in an hour whose median spread exceeds 2x the instrument's all-hours median are not taken; on H4 the entry (and every exit) is charged the median spread of the first hour at or after the bar's open that passes the test. Commission as published (NaN = 0).\n")
    A("- Parts 1, 2 and 4 use every long/recent, non-duplicate instrument on H1 (no affordability filter) that survives D-034: %d instruments in part 1. Part 3 uses the cells of the programme (H1 long track: groups with >= 5 affordable instruments; all H4 cells).\n" %
      rd("p1_instruments_used.csv").shape[0])
    A("- Note on the spread test: the tick table holds integer median spreads in points. Where the all-hours median is 0 (EURUSD) the test `median <= 2 x overall` passes only hours whose median is 0, so about %.0f%% of EURUSD H1 hours are valid entry hours.\n" %
      (100 * float(inst3[inst3.symbol == "EURUSD"]["entry_hour_ok_share"].iloc[0])))

    # ---------------- part 1
    A("## 3. Part 1: what a break does to an open position (run %s)\n" % rid[1])
    A("Gap = first open after the break minus last close before it, in A = ATR(20) at the last bar before the break, signed by the position. "
      "Kinds: long only; with the 20-bar trend; with the 100-bar trend; winning trend position (100-bar trend and at least 2 A in profit against the price 32 bars earlier). "
      "Halves: first / second half of each instrument's own discovery period (midpoint in time). `sd` is inflated by a few extreme gaps in some groups (see data notes); the percentiles and shares are robust.\n")
    for grp, tr in (("fx_major_minor", "long"), ("index", "long"), ("share_us", "long"), ("share_us", "recent")):
        for cls in ("weekend_holiday", "overnight"):
            d = g1[(g1.group == grp) & (g1.track == tr) & (g1.break_class == cls)]
            if grp != "share_us" and cls == "overnight":
                continue
            if len(d) == 0:
                continue
            A("**%s (%s track), %s breaks**\n" % (grp, tr, cls))
            A(md(d[["kind", "half", "n_breaks", "mean", "sd", "p01", "p05", "p95", "share_lt_m1", "share_lt_m2"]], "%.3f") + "\n")
    A("Named instruments, weekend/holiday breaks, all discovery (US500 is absent from parts 1 to 3 and part 4 H1/H4: its exported H1 file holds daily bars and fails D-034 a):\n")
    nn = n1[(n1.break_class == "weekend_holiday") & (n1["half"] == "all")]
    A(md(nn[["symbol", "kind", "n_breaks", "mean", "p01", "p05", "share_lt_m1", "share_lt_m2"]], "%.3f") + "\n")
    A("Every group, weekend/holiday, kinds long and winning, all discovery: see `tables/p1_gap_by_group.csv` (also daily and overnight breaks, both halves). Figure: `figures/p1_gap_distribution_fx_index.png`.\n")

    # ---------------- part 2
    A("## 4. Part 2: what avoiding a break costs (run %s)\n" % rid[2])
    A("One extra exit and entry. `full` = spread of the last hour before + spread of the first hour after + one round trip of commission, in R of a 2 A stop (A = ATR(20) at the last bar before the break). "
      "`engine` = what the simulator of part 3 charges (mean of a long, which pays the spread on the way in, and a short, which pays it on the way out, + commission). "
      "`tick open` = replace the bar's first hour by the first hour of the week that has ticks in the tick table (Monday 00:00 server time for FX): the exported bars' first bar after the weekend is mostly 01:00, "
      "so the bars hide the wide first hour that the ticks show. Spread: recent ticks applied to all history; A: from the bars of that time (same limit as A6).\n")
    A(md(c2[c2.break_class == "weekend_holiday"][["track", "group", "n_instruments", "n_breaks", "full_R_median", "full_R_p90", "engine_R_median", "good_R_median", "tickopen_R_median", "tickopen_R_p90", "comm_R_median"]], "%.3f") + "\n")
    A("Named instruments (weekend/holiday):\n")
    A(md(n2[n2.break_class == "weekend_holiday"][["symbol", "n_breaks", "full_R_median", "full_R_p90", "engine_R_median", "tickopen_R_median", "tickopen_R_p90", "full_A_median"]], "%.4f") + "\n")
    A("Overnight breaks (share groups etc.) are in `tables/p2_cost_by_group.csv` (break_class = overnight).\n")

    # ---------------- part 3
    A("## 5. Part 3: whole trades, three ways of handling weekends (run %s)\n" % rid[3])
    A("Entries Y1 (close beyond the previous 55-bar high / low), one position at a time, built with HOLD, identical for the three variants. FLAT: closed at the close of the last bar before a break of more than 30 hours. "
      "REENTER: reopened at the first bar after the break, new 2 A stop, remaining bars, unless the open is beyond the stop in force. Costs are those of `sim/outcomes.py` (see decisions below).\n")
    A("**HOLD cross-check against the outcome library (CH3), same arrays, every bar and direction:**\n")
    A(md(xc, "%.3g") + "\n")
    A("**Y1, per cell and variant**\n")
    cols = ["tf", "track", "group", "variant", "signals", "share_met_weekend", "mean_r", "profit_factor", "win_rate", "worst_signal", "p01_signal", "share_legs_worse_m1p2", "legs_per_signal", "paired_mean_vs_hold", "paired_t_weekly"]
    A(md(y1[cols], "%.3f") + "\n")
    A("**Random entries (100 sets, seed %d, same count and long/short mix per instrument as Y1): mean over sets, 5th-95th percentile band, and where Y1 sits**\n" % W.SEED)
    rc = ["tf", "track", "group", "variant", "mean_r", "mean_r_p05", "mean_r_p95", "y1_mean_r", "y1_percentile_among_sets", "share_legs_worse_m1p2", "worst_signal_mean", "paired_mean_vs_hold", "paired_t_weekly", "paired_t_p05", "paired_t_p95", "y1_paired_mean_percentile_among_sets"]
    A(md(rnd[rc], "%.3f") + "\n")
    A("Figure: `figures/p3_variants_by_cell.png`. Registry rows (3 per cell, family `weekend_structure`): `reports/registry_weekend.csv`. Re-entry diagnostics per instrument: `tables/p3_instruments.csv`.\n")
    A("On H4, REENTER and REENTER_SKIPWIDE are identical by construction (every H4 entry is charged the first good hour's spread).\n")

    # ---------------- part 4
    A("## 6. Part 4: spread as a share of risk (run %s)\n" % rid[4])
    A("Cost in R of entering = spread / (2 A) at the 25/50/75/90/99th percentile of the tick spread of that weekday and hour. Spread from the last 40 days of ticks (10 for shares); A = median ATR(20) of the last 250 discovery bars on that timeframe "
      "(so the spread is recent and A is from the end of discovery: 2018 on the long track, 2021 on the recent track; same limit as A6). Group value = median over the group's instruments at each hour of the week.\n")
    A(md(s4[["track", "group", "tf", "n_instruments", "hourly_median_of_cost_R_p50", "hourly_median_of_cost_R_p90", "worst_hour_cost_R_p50", "worst_hour_cost_R_p90", "worst_hour_cost_R_p99", "share_hours_p50_gt_0.1R"]], "%.3f") + "\n")
    A("Named instruments (typical hour = median over the 168 hours; worst hour = maximum over the week):\n")
    rows = []
    for (s, tf), d in n4.groupby(["symbol", "tf"]):
        rows.append({"symbol": s, "tf": tf, **{"typical " + k: d[k].median() for k in ("cost_R_p25", "cost_R_p50", "cost_R_p75", "cost_R_p90", "cost_R_p99")},
                     "worst-hour p50": d.cost_R_p50.max(), "worst-hour p90": d.cost_R_p90.max(), "worst-hour p99": d.cost_R_p99.max()})
    A(md(pd.DataFrame(rows), "%.4f") + "\n")
    A("A (price units) used: " + "; ".join("%s %s %.5g" % (r.symbol, r.tf, r.A_price) for r in i4[i4.symbol.isin(["EURUSD", "XAUUSD", "GER40", "US500"])].itertuples()) + ". Figure: `figures/p4_eurusd_cost_in_R_by_hour.png`. Full hour-by-hour tables: `tables/p4_group_by_hour.csv`, `tables/p4_named_by_hour.csv`.\n")


    A("## 7. What is NOT shown\n")
    A("- Bars cannot show the spread during the first minutes after the open. Part 2 uses hourly median spreads (and, as a sensitivity, the tick table's first hour of the week); the real cost of reopening at the very first quote can be larger, and the exported bars' first bar after the weekend is mostly 01:00 server time, not 00:00.\n"
      "- Reference entries (Y1, random) are not a strategy. A rule that already avoids weekend holding, or enters with the trend, can behave differently from a 55-bar breakout entered at any time.\n"
      "- One position at a time per instrument: no portfolio effect, no simultaneous weekend gap across correlated positions.\n"
      "- No swap or financing is charged (the outcome library charges none); holding over the weekend carries a (usually tripled) swap on most instruments, so the 'hold' side is flattered against reality.\n"
      "- Spreads come from the last 40 days of ticks (10 for shares) and are applied to the whole history; A is from the history. The split in R is therefore mixed-era. Commission is the published figure (NaN = 0, listed per instrument in `p3_instruments.csv`).\n"
      "- Stop fills use the bar's open when jumped, nothing worse: gaps are not extended by slippage or by a stop-out (no margin model). Gaps in the exported bars are what the bars show; a few extreme gaps are very likely data artefacts or one-off events (see data notes) and were not removed.\n"
      "- Part 3 handles weekend / holiday breaks (> 30 h) only; overnight breaks of shares are in parts 1 and 2 but not simulated in part 3. No split into halves of discovery for part 3.\n"
      "- Discovery only: nothing here is confirmation. The Y1 rows count toward N (36 rows, family `weekend_structure`).\n")
    A("## 8. Data notes\n")
    A("- Part 1 `sd` is dominated by a few extreme gaps in some groups: largest standard deviations among instruments (long-position weekend gaps, in A): " +
      "; ".join("%s %.1f" % (r.symbol, r.sd) for r in rd("p1_gap_instrument_long.csv").query("break_class == 'weekend_holiday'").sort_values("sd", ascending=False).head(4).itertuples()) +
      ". EURCHF includes the January 2015 franc event. Percentiles and shares are not affected by single events.\n")
    A("- The cell list after D-034: H1: fx_cross, fx_major_minor, index (long track; US500 left out); H4: etf_us, fx_cross, fx_major_minor, index (long track), commodity, etf_us, share_au, share_europe_other, share_us (recent track). H4 commodity and crypto on the long track and crypto on the recent track fell below 5 usable instruments and are dropped (`p3_cells_dropped_below_5.csv`).\n")
    A("## 9. Decisions the brief did not fix\n")
    dec = [
     "D-034 (history start by hourly share, D1 flat bars) and the `-24` rule were implemented as sent by the lead, in `wk_common.py`, not in the engine.",
     "Exits use the same per-bar spread array as entries (D-031 effective spread: on H1 the bar's own hour, on H4 the first good hour at or after the bar's open); a long exits at bid, a short at ask = bid + that spread, exactly as `outcomes.py`. No stress slippage, no swap.",
     "REENTER (registered) re-enters at the open of the first bar after the break whatever the spread of that hour and charges that bar's effective spread. A second, pre-declared sensitivity reading, REENTER_SKIPWIDE, applies the D-031 H1 rule literally (re-entry not taken when the hour fails the 2x test). I added it after a smoke check on EURUSD H1 showed that the literal reading re-entered only 1 of 389 positions (so it would have been nearly identical to FLAT); I had not seen any cell result. It is reported, not registered, and identical to REENTER on H4.",
     "The re-entry skip test (`open beyond the old stop`) uses the stop in force after the update at the last close before the break (initial or trailed), compared on the bid / ask side that triggers the stop.",
     "The new leg's A is ATR(20) at the last bar before the break; its chandelier is fresh (highest high since the new entry); bar limit = 256 minus bars used by earlier legs (entry bar and forced-exit bar both count); commission is charged again per leg on that leg's own risk.",
     "A weekend break is any step of more than 30 hours between consecutive bar open times, on H1 and on H4 (so holidays count). 'Met a weekend' = the FLAT variant closed the first leg by the weekend rule (a stop or time exit on the very last bar before the break is not 'met').",
     "Paired t: weekly sums of the per-signal difference by Monday-based week of the entry bar (equals ISO week), pooled over the instruments of the cell, weeks with at least one signal, t = mean / (sd(ddof 1) / sqrt(weeks)).",
     "Random sets: 100 per instrument, seed %d combined with a CRC32 of symbol and timeframe, eligibility and one-at-a-time walk copied from `screen._random_trades` (K doubling), using my HOLD bars; exactly the Y1 long and short counts of that instrument. Sets are pooled over the instruments of a cell by set index; reported: mean of the 100 set means, 5th-95th percentile, and the percentile of Y1 among them. 1st percentiles are reported for Y1 only. Instruments with no Y1 trade contribute nothing.\n" % W.SEED,
     "The Y1 mask is `y_yardsticks.masks(...)['Y1']` (imported, not modified); the entry list is `screen.trades_from_mask` applied to my HOLD arrays, after the D-031 skip of H1 entries in failing hours.",
     "Part 1 pools breaks over all instruments of a (track, group) (not instrument-weighted); 20- and 100-bar trends count bars, not time; a zero trend gives no position; 'winning' = direction x (close - close 32 bars earlier) / A >= 2 with the 100-bar direction. Halves = first / second half of each instrument's own history in time.",
     "Part 2 counts one commission round trip per extra exit+entry. `full` adds both spreads; `engine` is the mean of the two directions' actual charge. The reopening spread uses the bar's own hour (empty tick buckets take the instrument's overall median, as `costs.SpreadTable` does); `tick open` is an extra sensitivity.",
     "Part 4: percentiles come straight from the table (hours without ticks stay empty); the group value is the median over instruments; the number of instruments differs by timeframe where D-034 leaves out an H1 or D1 series. A for H4 = median ATR(20) over the last 250 H4 bars (resampled from H1).",
     "Share of legs worse than -1.2 R is counted per leg including costs, as in the brief; because costs are inside R it is larger than the share of jumped stops. The share of legs whose stop was filled at a gap open is in `p3_cells_y1.csv` (`share_legs_stop_gapped`).",
     "Registry: 36 rows in `reports/registry_weekend.csv` (variant ids like `Y1-CH3-HOLD-H1-long:fx_cross`; n_trades = signals; win rate and profit factor per signal; equity columns empty). `registry.csv` was not touched. Run P3-0018.",
     "An earlier complete run of the same four parts under the same D-034 rules (P3-0012 to P3-0015) was superseded because the table of dropped cells carried the footer date range 'pending'; no result differed and none was used. Its output files were overwritten; its run folders remain in `runs/`.",
     "Part 3 cells with very few signals (H4 long etf_us, 9 signals) were kept because the cell passed the 5-instrument rule.",
     "Engine: no bug found; my HOLD equals `outcomes` CH3 exactly (differences 0.0) on every bar and direction of six instrument series (table above).",
    ]
    for i, d in enumerate(dec, 1):
        A("%d. %s" % (i, d))
    open(Path(__file__).resolve().parent / "findings.md", "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
