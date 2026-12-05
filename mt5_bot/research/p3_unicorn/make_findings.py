# -*- coding: utf-8 -*-
"""Writes findings.md of s3ax from the tables of run P3-0191 (numbers are read from the tables, text is fixed here)."""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RID = "P3-0191"
T = HERE / "tables"


def rd(name):
    return pd.read_csv(T / ("un_%s_%s.csv" % (RID, name)), comment="#")


def f(x, k=3):
    return "n/a" if pd.isna(x) else ("%+.*f" % (k, x))


def p(x):
    return "%.1f%%" % (100 * x)


summ, byy, cs, comp, kc, bars, odd, chk, bpy = (rd(x) for x in ("summary", "by_year", "control_summary", "vs_control", "state_counts", "bars_used", "oddities", "independent_check", "bars_per_year"))
_all = summ[(summ["part"] == "A+B")]
N_N = int(_all[(_all.symbol == "NAS100") & (_all.scope == "all bars as loaded")]["trades"].iloc[0])
X_N = int(_all[(_all.symbol == "XAUUSD") & (_all.scope == "all bars as loaded")]["trades"].iloc[0])
NC = N_N - int(_all[(_all.symbol == "NAS100") & (_all.scope != "all bars as loaded")]["trades"].iloc[0])
XC = X_N - int(_all[(_all.symbol == "XAUUSD") & (_all.scope != "all bars as loaded")]["trades"].iloc[0])
hdr = open(T / ("un_%s_summary.csv" % RID)).readline().lstrip("# ").strip()
out = []
w = out.append
w("# s3ax: the ICT Unicorn setup as the free indicator codes it (UN-1, all defaults), NAS100 and XAUUSD, one-minute bars\n")
w("Run %s (2 counted definitions: UN-1/NAS100, UN-1/XAUUSD; the random control is not counted). Addendum 15 (sha256 asserted in the run script). Discovery data only, through the M1 loader. Footer of every table: `%s`.\n" % (RID, hdr))
w("Everything below is read from `research/p3_unicorn/tables/un_%s_*.csv` and `runs/%s/` (run %s).\n" % (RID, RID, RID))
w("## How to read it")
w("- R = the indicator's own initial risk (entry close minus stop). The target is 0.57 R, so a trade needs more than 63.7% winners to break even before costs.")
w("- Gross = the indicator's trades on the bid bars with exits at the level (or at the open after a gap), no cost. Net = after the cost model cm-mt5-0.1: spread (long: entry bar, short: exit bar), commission, financing for the server midnights held (today's swap table, as the M1 sections charge it).")
w("- Parts A / B: the harness boundary rule applied to each market's own bar times (it picks the 60%% quantile because only 0.2%% / 0.7%% of the bars are before 2013): part B starts %s for both markets. Part A = entries before it." % bars["first_bar"].iloc[1][:10])
w("- IMPORTANT, data: the one-minute files hold coarser bars in the early years (daily bars to 2015, hourly bars in 2016 and the first months of 2017). True one-minute spacing starts %s (first month with 10,000+ bars). The addendum says the state runs from the first bar and no bar is dropped, so the main table is on all bars as loaded; the second table keeps only trades entered in one-minute months (same trades, same run; the control is matched per part and bar spacing). See Open points.\n" % bars["one_minute_months_start"].iloc[0][:10])
for scope, title in (("all bars as loaded", "Main table: all bars as loaded (as the addendum says)"), ("one-minute months only", "Same, trades entered in one-minute months only")):
    w("## %s (run %s)" % (title, RID))
    w("| market | part | trades | long share | win rate gross (line 63.7%) | win rate net | mean R gross | mean R net | mean % gross | mean % net | weekly t (net R) | median hold h | 90th pct hold h | held over daily break | cost of one round trip in R (spread+commission) | financing R |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in summ[(summ["scope"] == scope) & (summ["part"].isin(["A", "B"]))].itertuples():
        w("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %.2f | %.1f | %.1f | %s | %.3f | %.3f |" % (r.symbol, r.part, r.trades, p(r.long_share), p(r.win_rate_gross), p(r.win_rate_net), f(r.mean_gross_r), f(r.mean_net_r), f(r.mean_gross_pct), f(r.mean_net_pct),
                                                                                       r.t_weekly_net, r.median_hold_h, r.p90_hold_h, p(r.share_over_break), r.cost_roundtrip_r, r.financing_r))
    w("")
w("Mean R net is after spread, commission and financing. Before financing (spread + commission only) it is: " + "; ".join("%s %s %s" % (r.symbol, r.part, f(r.mean_net_nofin_r)) for r in summ[(summ["scope"] == "all bars as loaded") & (summ["part"].isin(["A", "B"]))].itertuples()) + " (run %s)." % RID)
w("The weekly t of the gross R is in the summary table (gross t: " + "; ".join("%s %s %.2f" % (r.symbol, r.part, r.t_weekly_gross) for r in summ[(summ["scope"] == "all bars as loaded") & (summ["part"].isin(["A", "B"]))].itertuples()) + ").\n")
w("## Result by year (entry year, run %s)" % RID)
w("Years before 2017 hold a handful of trades each on daily or hourly bars (n in the table); read them as such.\n")
w("| market | part | year | trades | mean R gross | mean R net | win rate gross |")
w("|---|---|---|---|---|---|---|")
for r in byy.itertuples():
    w("| %s | %s | %d | %d | %s | %s | %s |" % (r.symbol, r.part, r.year, r.trades, f(r.mean_gross_r), f(r.mean_net_r), p(r.win_rate_gross)))
w("")
w("## Random-entry control (run %s; 20 draws, fixed seed 20261221; same number of entries and same long share as UN-1 per part and bar spacing; same stop rule, target rule, one trade at a time; real costs)" % RID)
w("| market | scope | part | UN-1 trades | UN-1 mean R net | control mean R net (mean of 20 draws) | sd over draws | lowest draw | highest draw | draws at or above UN-1 | UN-1 mean R gross | control mean R gross | UN-1 win rate gross | control win rate gross |")
w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in comp[comp["part"].isin(["A", "B"])].itertuples():
    c = cs[(cs["symbol"] == r.symbol) & (cs["part"] == r.part) & (cs["scope"] == r.scope)].iloc[0]
    w("| %s | %s | %s | %d | %s | %s | %.3f | %s | %s | %d of 20 | %s | %s | %s | %s |" % (r.symbol, r.scope, r.part, r.un1_trades, f(r.un1_mean_net_r), f(r.control_mean_net_r), c["mean_net_r_sd"], f(r.control_min_net_r), f(r.control_max_net_r), r.draws_at_or_above_un1,
                                                                                              f(r.un1_mean_gross_r), f(r.control_mean_gross_r), p(r.un1_win_rate_gross), p(r.control_win_rate_gross)))
w("")
w("Control: all %d draws placed the full number of entries (table control_placement; skipped bars are drawn bars that sat inside an open trade, overlapped one, or had no defined stop).\n" % 20)
# verdicts
w("## Verdict against the written falsifier")
w("Falsifier: \"wrong if after costs the mean per trade in R is not above zero in both parts on a market, or it is not better than random entries with the same stop and target rule\".")
for s in ("NAS100", "XAUUSD"):
    a = summ[(summ["symbol"] == s) & (summ["part"] == "A") & (summ["scope"] == "all bars as loaded")].iloc[0]
    b = summ[(summ["symbol"] == s) & (summ["part"] == "B") & (summ["scope"] == "all bars as loaded")].iloc[0]
    ca = comp[(comp["symbol"] == s) & (comp["part"] == "A") & (comp["scope"] == "all bars as loaded")].iloc[0]
    cb = comp[(comp["symbol"] == s) & (comp["part"] == "B") & (comp["scope"] == "all bars as loaded")].iloc[0]
    pos = (a.mean_net_r > 0) and (b.mean_net_r > 0)
    better = (a.mean_net_r > ca.control_mean_net_r) and (b.mean_net_r > cb.control_mean_net_r)
    w("- **%s: %s.** Mean R net: part A %s, part B %s (not above zero in %s). Against the control mean (A %s, B %s) UN-1 is %s; %d and %d of 20 random draws are at or above UN-1 in A and B, so it is %s (run %s)." % (
        s, "WRONG" if (not pos or not better) else "NOT REFUTED", f(a.mean_net_r), f(b.mean_net_r), "either part" if (a.mean_net_r <= 0 and b.mean_net_r <= 0) else ("part A" if a.mean_net_r <= 0 else "part B"),
        f(ca.control_mean_net_r), f(cb.control_mean_net_r), "better in both parts" if better else "not better in both parts", ca.draws_at_or_above_un1, cb.draws_at_or_above_un1,
        "inside the range of random entries" if (ca.draws_at_or_above_un1 > 0 and cb.draws_at_or_above_un1 > 0) else "outside the range of random entries", RID))
w("- The same holds on the one-minute-months-only scope (second table; run %s).\n" % RID)
w("## Oddities (run %s)" % RID)
for r in odd.itertuples():
    k = kc[kc["symbol"] == r.symbol].iloc[0]
    w("- %s: stop distance (1 R) median %.1f ATR(50) (10th to 90th percentile %.1f to %.1f), in percent of price median %.2f%%, 90th percentile %.2f%%. In one-minute months %d trades on %d trading days = %.1f setups per trading day. Exits: %d target (of which %d at a gap open), %d stop, %d gap past the stop. %d entries were not on the minute after the overlap bar (session break) and %d trades were held over 24 hours." % (
        r.symbol, r.median_risk_atr50, r.p10_risk_atr50, r.p90_risk_atr50, r.median_risk_pct, r.p90_risk_pct, r.trades_in_one_minute_months, r.trading_days_in_one_minute_months, r.trades_in_one_minute_months / r.trading_days_in_one_minute_months,
        r.target_exits, r.gap_target_exits, r.stop_exits, r.gap_stop_exits, r.entry_bar_not_next_minute, r.exit_bar_gap_over_1min_after_entry))
    w("  State counts: %d bars; swing highs made %d, swing lows %d; order blocks made %d (%d refused by the 3.5 ATR cap); breakers %d; fair value gaps made %d (closed through %d, dropped as untouched for 200 bars %d, dropped by the cap of 20: %d); overlap pairs while waiting %d; setups %d; entries skipped for an undefined stop %d; trades still open at the data end %d (not counted)." % (
        k.bars, k.swing_highs_made, k.swing_lows_made, k.order_blocks_made, k["order_blocks_over_3.5ATR"], k.breakers_made, k.fvg_made, k.fvg_closed_through, k.fvg_untouched_200, k.fvg_dropped_by_cap_20,
        k.match_pairs_while_waiting_all_bars, k.setups_with_overlap, k.entries_skipped_stop_undefined, k.trade_open_at_data_end))
w("- Random entries with this stop and target win about 65% before costs (table above), above the 63.7% line, so the geometry itself leaves a small gross edge that the costs remove; UN-1's gross win rate is below it in three of the four market/part cells and above it only in NAS100 part B.")
w("- XAUUSD commission is \"not established\" in the cost inputs and is taken as 0 (spread only), as the shared helper does; the XAUUSD net numbers are therefore, if anything, too kind.")
w("- Financing uses today's swap table for every year (as the M1 sections do). In the coarse early years it gives large costs in R for the few trades held for days (XAUUSD 2001: net R -4.2 on a gross +0.57); those are single trades.")
w("- Independent check: a second, plain-python port of the indicator logic gave identical trades on 40,000 one-minute bars of each market: " + "; ".join("%s %d trades, identical %s" % (r.symbol, r.trades_numba, r.identical) for r in chk.itertuples()) + " (run %s). Unit tests: `research/tests/test_p3_unicorn.py`.\n" % RID)
w("## Differences between the rules file and the source (the source was implemented)")
for x in (
    "Swing objects. The rules file says a swing high is any bar with `high[10] > highest(10)`. In the source the swing TYPE is a state (0 after such a bar, else 1 after a swing-low bar, else unchanged) and a new swing object is created only when the type FLIPS. In a falling stretch every bar passes the raw test, but only the first one makes a swing. Order blocks are therefore made only from alternating swings.",
    "The first swing high (or low) of the data is not made if the type never left its start value 0 (type starts at 0, so a first swing high is no flip). The source has the same start on any chart; the state here runs from the first bar of the data, as the addendum says.",
    "Overlap loops. The rules file says the first match is used. The source has no `break`: every matching pair overwrites the setup, so the LAST match of the loops (fair value gaps newest first, outer; bullish-order-block entries then bearish ones, inner) gives the direction. Both the numba code and the plain-python port use the last match. Of the %d matching pairs on NAS100, %d became setups (several pairs on one bar count once)." % (int(kc[kc['symbol'] == 'NAS100']['match_pairs_while_waiting_all_bars'].iloc[0]), int(kc[kc['symbol'] == 'NAS100']['setups_with_overlap'].iloc[0])),
    "Fair value gaps that close are deleted at once (inverse gaps are switched off in the source, so the \"kept as an inverse gap\" of the rules file has no effect on setups). A gap that is not closed is deleted when more than 200 bars have passed since it was last TOUCHED (price low at or below its top for a bullish gap, high at or above its bottom for a bearish one), not since it was made. The list holds the newest 20 gaps (cap never reached in this run).",
    "Order blocks: the zone candle search runs over the bars after the swing bar up to the bar before the breaking bar; on equal lows (highs) the OLDER candle is taken. Both lists hold 40 entries (order blocks and breakers together); only the newest 20 of each list (by position, breakers or not) are looked at for the overlap.",
    "Order within a bar: breakers are checked before a new order block is made, so a block cannot break on its own bar; a gap is checked for touch and closing on its own bar; the setup search comes last.",
    "A new waiting setup exists only from the bar AFTER the exit bar, so an overlap on the exit bar itself is not used. Entry is on the next bar of the data (array index), which after a session break is not the next minute (counts in Oddities).",
    "An overlap needs a strictly positive price overlap of the breaker box and the gap box (overlap threshold 0) and the creation-bar condition (gap made on this bar OR breaker made on this bar). Its time part is always positive for listed zones.",
    "\"Same type\": a bar with open equal to close counts as bullish (the source tests open > close for bearish and open <= close otherwise).",
    "If ATR(50) or the 100-bar extreme is undefined at the entry bar (first 99 bars of the data) the source would keep an entry with undefined levels open for ever; here that entry is skipped and counted (0 times in this run).",
    "Exits: the source fills at the level; the addendum's gap rule (a level that the bar opens beyond fills at the open) was added, as written there. The stop wins a double touch, as in the source."):
    w("- " + x)
w("")
w("## Open points")
for x in (
    "DATA MIX. The \"one-minute\" files hold daily bars (to 2015), hourly bars (2016 to May 2017) and one-minute bars (June 2017 to December 2018) for both markets (table bars_per_year). The addendum says to run from the first bar and not to drop bars, so the main table includes entries made on daily and hourly bars (%d NAS100 and %d XAUUSD trades, %.1f%% and %.1f%% of the trades). The indicator on daily bars is not the one-minute setup the owner showed. The second table removes those trades after the fact (no second run); owner or lead may decide which is the test of record. The verdict does not change." % (NC, XC, 100 * NC / N_N, 100 * XC / X_N),
    "PARTS A / B. The rule that the harness uses for long-track cells (fixed 2013-01-01) fails its 40%%-80%% test on these files (0.2%% and 0.7%% of the bars before 2013), so the quantile rule gave 2018-06-01 for both. Part B is 7 months (NAS100 %d trades, XAUUSD %d). If the owner meant the 2013 boundary, part A would hold almost no one-minute bars. Not decided here." % (int(summ[(summ['symbol'] == 'NAS100') & (summ['part'] == 'B') & (summ['scope'] == 'all bars as loaded')]['trades'].iloc[0]), int(summ[(summ['symbol'] == 'XAUUSD') & (summ['part'] == 'B') & (summ['scope'] == 'all bars as loaded')]['trades'].iloc[0])),
    "COST CONVENTION (mine, not the owner's). The trade sequence is the indicator's on the bid bars; costs are charged afterwards on each trade (long pays the entry bar's spread, short the exit bar's spread, one spread per round trip, commission, financing). The M1 settlement sections instead trigger short stops and targets on the ask side; that would change a few exits and could shift the sequence of trades. Not run (no second variant).",
    "R is measured on the indicator's own risk (entry close to stop), not fill to stop.",
    "The 3,000-bar limit of the indicator and the chart's first loaded bar cannot be reproduced; the state runs from the first bar (addendum). Zones older than the lists' caps are gone as in the source.",
    "Control: entries are drawn per part and bar spacing with the counts and long share of UN-1; the sides are assigned at random among the drawn bars; a drawn bar inside an open trade is skipped and another is drawn, so the control also runs one trade at a time. Seed 20261221 is mine."):
    w("- " + x)
w("")
w("## Files")
w("`research/p3_unicorn/unicorn.py` (state machine), `verify_independent.py` (plain-python port), `costs.py`, `control.py`, `run_unicorn.py`, `make_findings.py`; tests `research/tests/test_p3_unicorn.py`; tables `research/p3_unicorn/tables/un_%s_*.csv` (the per-trade file `un_%s_trades.csv.gz` is ignored by git; a copy is in `runs/%s/`); registry row `UNICORN-S3AX:%s` in `reports/registry.csv`, detail rows in `reports/registry_stage3ax.csv.gz`." % (RID, RID, RID, RID))
(HERE / "findings.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("written")
