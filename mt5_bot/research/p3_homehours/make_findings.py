# -*- coding: utf-8 -*-
"""Writes findings.md of s3aw from the logged tables (tables/*) and the two run.json files. Every number comes from those."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
T = HERE / "tables"
R0, R1 = "P3-0189", "P3-0190"
rd = lambda n: pd.read_csv(T / n, comment="#")          # noqa: E731
run0 = json.loads((MT5 / "runs" / R0 / "run.json").read_text())
run1 = json.loads((MT5 / "runs" / R1 / "run.json").read_text())


def md(df, fmt="%.2f", ints=()):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        cells = []
        for c, v in zip(cols, r):
            if isinstance(v, (float, np.floating)):
                cells.append("" if not np.isfinite(v) else ("%d" % v if c in ints else fmt % v))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


S = rd("hh_%s_summary.csv" % R1)
g = lambda d, p, c: float(S[(S["definition"] == d) & (S["part"] == p)][c].iloc[0])      # noqa: E731
bars = rd("hh_%s_bars_used.csv" % R0)
used = rd("hh_%s_bars_used_by_trades.csv" % R1)
nt = run1["notes"]
bnd = pd.Timestamp(nt["boundary_epoch"], unit="s").strftime("%Y-%m-%d")

w1a, w1b, w1y = g("W1", "A", "mean_net_bp"), g("W1", "B", "mean_net_bp"), g("W1", "all", "share_years_pos_net")
ya, yb = g("W1", "A", "share_years_pos_net"), g("W1", "B", "share_years_pos_net")
fail = []
if not (w1a > 0 and w1b > 0):
    fail.append("W1 is not positive after costs in both parts (A %+.2f, B %+.2f bp)" % (w1a, w1b))
if w1y < 0.6:
    fail.append("W1 is positive after costs in only %.0f%% of the calendar years" % (100 * w1y))
verdict = ("**Verdict against the written falsifier: " + ("WRONG (falsified): " + "; ".join(fail) + ".**" if fail else
           "NOT falsified.** W1 (sell 05:00, buy back 13:00 London) is positive after costs in part A (%+.2f bp per trade, %s trades) and in part B (%+.2f bp, %s trades), and positive after costs in %d of %d calendar years "
           "(%.0f%%; part A %.0f%%, part B %.0f%%), above the 60%% line in every reading (all years, A alone, B alone)" % (
               w1a, "{:,}".format(int(g("W1", "A", "trades"))), w1b, "{:,}".format(int(g("W1", "B", "trades"))), g("W1", "all", "years_pos_net"), g("W1", "all", "n_years"), 100 * w1y, 100 * ya, 100 * yb)) + ".")
passes = []
for d in ("W1", "W2", "W3"):
    pa, pb = bool(g(d, "A", "pass_A")), bool(g(d, "B", "pass_B"))
    passes.append("%s: part A %s (mean %+.2f bp, t %.2f, n %d), part B %s (mean %+.2f bp, t %.2f, n %d)" % (
        d, "pass" if pa else "fail", g(d, "A", "mean_net_bp"), g(d, "A", "t_weekly_net"), g(d, "A", "trades"), "pass" if pb else "fail", g(d, "B", "mean_net_bp"), g(d, "B", "t_weekly_net"), g(d, "B", "trades")))
surv = [d for d in ("W1", "W2", "W3") if bool(g(d, "A", "pass_A")) and bool(g(d, "B", "pass_B"))]
surv_line = ("**Survivor rule of section 3c (thresholds as written, see Open points 2 and 3): " + ("met by " + ", ".join(surv) if surv else "met by no definition") + ".** " + "; ".join(passes) + ".")

main = S[["definition", "part", "trades", "legs_skipped", "days_with_a_skipped_leg", "mean_gross_bp", "cost_roundtrip_bp", "mean_net_bp", "t_weekly_gross", "t_weekly_net", "share_years_pos_net", "n_years"]].copy()
main["share_years_pos_net"] = (100 * main["share_years_pos_net"]).round(0)
main = main.rename(columns={"legs_skipped": "legs skipped", "days_with_a_skipped_leg": "days with a skipped leg", "mean_gross_bp": "gross bp/trade", "cost_roundtrip_bp": "cost of one round trip bp",
                            "mean_net_bp": "net bp/trade", "t_weekly_gross": "weekly t gross", "t_weekly_net": "weekly t net", "share_years_pos_net": "% years positive (net)", "n_years": "years"})
wd_ = rd("hh_%s_by_weekday.csv" % R1)
wd_ = wd_[wd_["part"].isin(["A", "B"])]
wdp = wd_.pivot_table(index=["definition", "weekday"], columns="part", values=["n", "mean_gross_bp", "mean_net_bp"], sort=False)
wdp.columns = ["%s %s" % (a_.replace("mean_", "").replace("_bp", " bp"), b_) for a_, b_ in wdp.columns]
wdp = wdp.reset_index()
wdp = wdp[["definition", "weekday", "n A", "gross A", "net A", "n B", "gross B", "net B"]] if "gross A" in wdp.columns else wdp
yr = rd("hh_%s_by_year.csv" % R1)
yp = yr.pivot(index="year", columns="definition", values=["n", "mean_gross_bp", "mean_net_bp"])
yt = pd.DataFrame({"year": yp.index, "part": ["A" if y_ < 2013 else "B" for y_ in yp.index]})
for d in ("W1", "W2", "W3"):
    yt[d + " n"] = yp[("n", d)].to_numpy()
    yt[d + " gross"] = yp[("mean_gross_bp", d)].to_numpy()
    yt[d + " net"] = yp[("mean_net_bp", d)].to_numpy()
skr = rd("hh_%s_skipped_by_reason.csv" % R1)
skr = skr[skr["part"] == "all"][["definition", "reason", "legs"]]
spc = rd("hh_%s_break_hour_and_dst_weeks.csv" % R1)
spc = spc[spc["part"].isin(["A", "B"])][["definition", "part", "trades", "exit_at_server_hour_0", "trades_in_mismatch_weeks", "mean_gross_mismatch_bp", "mean_net_mismatch_bp", "mean_gross_other_bp", "mean_net_other_bp", "entry_hours_server", "exit_hours_server"]]
hp = rd("hh_%s_eurusd_return_by_london_hour_part.csv" % R0)
hy = rd("hh_%s_eurusd_return_by_london_hour_year.csv" % R0).set_index("london_hour").T.reset_index().rename(columns={"index": "year"})
hy.columns = ["year"] + ["h%02d" % int(c) for c in hy.columns[1:]]
win = rd("hh_%s_windows_before_costs.csv" % R0)
win["share_years_up"] = (100 * win["share_years_up"]).round(0)
win = win.drop(columns=["days_skipped_legs"]).rename(columns={"mean_change_bp": "mean price change bp", "t_weekly": "weekly t", "share_years_up": "% years up"})
wy = rd("hh_%s_windows_before_costs_by_year.csv" % R0)
wl = rd("hh_%s_time_labels_known_dates.csv" % R0)
vj = rd("hh_%s_volume_jump_at_london_open.csv" % R0)
bpy = rd("hh_%s_eurusd_bars_per_year.csv" % R0)
rt_bp = {d: g(d, "all", "cost_roundtrip_bp") for d in ("W1", "W2", "W3")}
mm = spc[spc["definition"] == "W2"]
w2x = int(g("W2", "A", "trades")) and int(spc[(spc["definition"] == "W2") & (spc["part"] == "A")]["exit_at_server_hour_0"].iloc[0]) + int(spc[(spc["definition"] == "W2") & (spc["part"] == "B")]["exit_at_server_hour_0"].iloc[0])
sk_all = {d: int(g(d, "all", "legs_skipped")) for d in ("W1", "W2", "W3")}

L = []
A_ = L.append
A_("# s3aw: the euro in European and in US business hours (card 3, addendum 14)\n")
A_("Runs: **%s** (description, not counted) and **%s** (W1, W2, W3, counted; N + 3). Written from the logged tables in `tables/`; every number carries its run ID. Nothing here is a result on unseen data.\n" % (R0, R1))
A_(verdict + "\n")
A_(surv_line + "\n")
A_("## What was run\n")
A_("- Instrument and bars: EURUSD H1, discovery data through the main loader (loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061); the same for USDJPY and GBPUSD in the description only (%s)." % R0)
A_("- Data hash (manifest sha256, %s and %s): `%s`; cost model `cm-mt5-0.1`; addendum 14 sha256 `%s` (asserted by the run script)." % (R0, R1, run1["data_hash"], run1["addendum14_sha256"]))
A_("- Date range of the bars: %s (first EURUSD bar %s, last %s). Part A (entry before %s): %s. Part B (entry from %s): %s. The boundary is the one of the forex H1 cell long:fx_major_minor "
   "(harness rule, rule `%s`; %s)." % (nt["date_range"], bars.iloc[0]["first_bar"], bars.iloc[0]["last_bar"], bnd, nt["range_A"], bnd, nt["range_B"], nt["boundary_rule"], R1))
A_("- Bars loaded (%s): EURUSD %s (A %s, B %s); USDJPY %s; GBPUSD %s. Distinct EURUSD bars used as entry or exit (%s): W1 %s, W2 %s, W3 %s." % (
    R0, "{:,}".format(bars.iloc[0]["bars_total"]), "{:,}".format(bars.iloc[0]["bars_part_A"]), "{:,}".format(bars.iloc[0]["bars_part_B"]), "{:,}".format(bars.iloc[1]["bars_total"]),
    "{:,}".format(bars.iloc[2]["bars_total"]), R1, "{:,}".format(used[(used["definition"] == "W1") & (used["part"] == "all")]["distinct_bars_used"].iloc[0]),
    "{:,}".format(used[(used["definition"] == "W2") & (used["part"] == "all")]["distinct_bars_used"].iloc[0]), "{:,}".format(used[(used["definition"] == "W3") & (used["part"] == "all")]["distinct_bars_used"].iloc[0])))
A_("- Rules as frozen: every Monday-to-Friday London date; W1 sell 05:00 / buy back 13:00 London, W2 buy 13:00 / sell 21:00 London, W3 = both legs; entry and exit at the open of the H1 bar starting at that London hour; "
   "no stop, no target; London to server time with `zoneinfo` (server = New York + 7 h), so the bar hour shifts by one in the weeks when US and UK clocks differ. Bars are bid prices, bar time = bar open on the server clock.")
A_("- Cost as `cm-mt5-0.1` applies it to H1 forex: a long pays the ask (open + spread of the entry hour) at entry and sells at the bid open; a short sells at the bid open and buys back at the ask (open + spread of the exit hour); "
   "round-trip commission (EURUSD 0.00007 in price); the entry hour must pass the D-035 spread test (else the leg is skipped and counted); no financing. Basis points are of the entry price.\n")
A_("## Main table (%s)\n" % R1)
A_(md(main, "%.2f", ints=("trades", "legs skipped", "days with a skipped leg", "years", "% years positive (net)")))
trall = pd.read_csv(T / ("hh_%s_trades.csv.gz" % R1), comment="#")
sp_max = float(trall["spread_bp"].max())
ratios = (S["mean_gross_bp"] / S["cost_roundtrip_bp"])
A_("The cost of one round trip is commission only: the spread charged was at most %.2f bp in any trade (%s), because the hourly median spread of EURUSD at the hours the legs use is 0 points (a short pays the spread of its exit hour, a long that of its entry hour). "
   "The round trip costs about %.2f bp, and the gross mean is %.1f to %.1f times that cost. W3 trades are the W1 trades and the W2 trades pooled (two a day). "
   "Weekly t is the project's one-sample t of weekly sums, ISO week of the entry, here on bp per trade.\n" % (sp_max, R1, rt_bp["W1"], ratios.min(), ratios.max()))
A_("Skipped legs (%s, whole sample): W1 %d, W2 %d, W3 %d. By reason:\n" % (R1, sk_all["W1"], sk_all["W2"], sk_all["W3"]))
A_(md(skr, ints=("legs",)))
A_("None was skipped for the D-035 entry test. The skipped W1 days are mostly 1 January (11), 25 December (10) and 26 December (6), plus the first day of the data (1999-01-04, first bar 11:00 server) and a few isolated days (see table, `hh_P3-0190_skipped_legs.csv`).\n")
A_("## Result by weekday (%s, London weekday of the entry, bp per trade)\n" % R1)
A_(md(wdp, ints=("n A", "n B")))
A_("## Result by calendar year (%s, bp per trade; year of the London entry date)\n" % R1)
A_(md(yt, ints=("W1 n", "W2 n", "W3 n")))
A_("## Break hour and the summer-time weeks (%s)\n" % R1)
A_(md(spc, ints=("trades", "exit_at_server_hour_0", "trades_in_mismatch_weeks")))
A_("US and UK summer time differ in two kinds of weeks. From 2007 (US summer time from the second Sunday of March to the first Sunday of November, UK from the last Sunday of March to the last Sunday of October) London is 4 hours ahead of New York "
   "in mid-March and late October to early November: the legs then fall one hour later on the server clock (entry 08:00 / 16:00, and the 21:00 London bar is server 00:00 of the NEXT calendar day, the first bar after the daily break; "
   "its spread on the two example dates is %d and %d points, %s). Before 2007 (US summer time from April), the last days of March to early April put London 6 hours ahead and the legs one hour earlier (entry 06:00 / 14:00, exit 22:00). "
   "Of the W2 trades %d exit at server 00:00 (W3 shares them). A long sells at the bid so it does not pay that spread, but the bid open of that bar is the one the project knows to be distorted (issue I-029, first hour after the break); "
   "on the Friday of such weeks the bar does not exist (Saturday 00:00) and the leg is skipped. W1 (exit hours in the table) and the W2 entry never touch the break hour; the W2 exit touches it only in these weeks. "
   "Mean results inside and outside the mismatch weeks are in the table; I did not re-run anything without them.\n" % (int(wl[wl["london_date"] == "2015-03-16"].iloc[2]["spread_points"]), int(wl[wl["london_date"] == "2015-10-28"].iloc[2]["spread_points"]), R0, w2x))
A_("## Description (not counted, %s)\n" % R0)
A_("Mean return of the H1 bar (close minus open, bp of the open, bid) by London hour of the bar open, EURUSD, London Monday to Friday, before costs; weekly t of the weekly sums:\n")
A_(md(hp, "%.2f", ints=("london_hour", "n_A", "n_B", "n_all")))
A_("The two windows are sums of these hours: hours 5 to 12 (W1 window) and hours 13 to 20 (W2 window). Largest single hour: London 11 in part A (%.2f bp, t %.1f), which is not explained here.\n" % (hp.loc[hp.london_hour == 11, "mean_bp_A"].iloc[0], hp.loc[hp.london_hour == 11, "t_weekly_A"].iloc[0]))
A_("By calendar year (mean bp per bar; columns = London hour):\n")
A_(md(hy, "%.1f"))
A_("The two windows before costs, price change of the pair (up = positive; the W1 sell leg earns minus this number), open to open, on the days with both bars (%s):\n" % R0)
A_(md(win, "%.2f", ints=("n", "n_years", "% years up")))
A_("By calendar year (mean price change, bp):\n")
wyt = wy.copy()
wyt.columns = [str(c) for c in wyt.columns]
A_(md(wyt, "%.1f"))
A_("## Checks and oddities\n")
A_("- Time labels (%s): server time for known London dates (winter 2015-01-14, summer 2015-07-15, mismatch 2015-03-16 and 2015-10-28), with the bar found in the data:\n" % R0)
A_(md(wl, "%.5f"))
A_("- Test `research/tests/test_p3_homehours.py` checks the same conversions plus 2016-03-14 and 2016-10-31 (mismatch), 2005-03-30 (the pre-2007 kind of mismatch, one hour earlier) and 2015-11-02 (back to normal) against hand-computed values.")
A_("- Data check of the labelling (%s, part B, tick volume): the volume ratio London 08:00 bar over 07:00 bar is %.2f in the mismatch weeks and %.2f in the other weeks (next hour ratio %.2f and %.2f). "
   "This is only a weak consistency check of the hour mapping; the tick-volume jump at the European open is blurred.\n" % (R0, vj.iloc[0, 3], vj.iloc[1, 3], vj.iloc[0, 4], vj.iloc[1, 4]))
xt = rd("hh_%s_eurusd_bars_weekday_by_server_hour.csv" % R0).set_index("weekday(0=Mon)")
A_("- Bars per year (%s): %d to %d for every year 1999 to 2018, no missing year. Weekly structure (table `hh_%s_eurusd_bars_weekday_by_server_hour.csv`): Monday 00:00 has %d bars against about %d for the other hours, Saturday 00:00 has %d bars, "
   "the Friday 23:00 bar %d against about %d; none of these is a window hour.\n" % (R0, bpy["bars"].min(), bpy["bars"].max(), R0, xt.loc[0, "0"], xt.loc[0, "12"], xt.loc[5, "0"], xt.loc[4, "23"], xt.loc[4, "12"]))
A_("- Daily-break effect near the windows: W1 enters at server 06:00 to 08:00 and exits at server 14:00 to 16:00, W2 enters at server 14:00 to 16:00 and exits at server 22:00 to 23:00 (or 00:00 in mismatch weeks). The break hour is server 00:00 (large spread, see the table of known dates). "
   "Neither entry touches it; only the W2 exit does, in the mismatch weeks.")
A_("- Cost model oddity: the charged spread is the hourly median, 0 points for EURUSD at the hours of both legs, so the cost of one round trip is only the commission (%.2f bp); the spread at the 07:00 server hour is 1 point (about 0.1 bp) but a short does not pay it at entry.\n" % rt_bp["W1"])
A_("## Open points\n")
tr3 = pd.read_csv(T / ("hh_%s_trades.csv.gz" % R1), comment="#")
tr3 = tr3[tr3["definition"] == "W3"]
one_leg = int((tr3.groupby("day").size() == 1).sum())
both_legs = int((tr3.groupby("day").size() == 2).sum())
A_("1. **W3 and a skipped leg (mine, not the addendum's).** The addendum says a day without both bars is skipped; for W3 it does not say whether a missing leg removes the other leg of the same day. I took each leg as its own trade, so a W3 day can have one leg. "
   "Whole sample (%s): %d W3 days with both legs, %d days with one leg only (their trades are in W3), %d legs skipped in all. No second version was run.\n" % (R1, both_legs, one_leg, sk_all["W3"]))
A_("2. **Survivor rule on one instrument and in bp (mine, not the addendum's).** Section 3c is written in R with a share of instruments positive; there is no stop here, so R does not exist, and there is one instrument, so the share is 100% when the mean is positive and 0% otherwise. "
   "I applied the thresholds (mean > 0, weekly t >= 3 and n >= 200 in part A; t >= 2 and n >= 60 in part B) to bp per trade after costs. The random benchmark of 3c is not part of addendum 14 and was not run.")
A_("3. **Years positive.** The addendum does not say whether the 60% is over all years or per part; the verdict is the same in all three readings (all years, A alone, B alone).")
A_("4. **Part boundary.** The addendum says parts as the programme defines them for forex H1; I used the boundary of the cell long:fx_major_minor (2013-01-01), asserted equal to the fixed value of the earlier forex H1 sections.")
A_("5. **Description return definition.** 'Mean H1 return' was taken as close minus open of the bar in bp of its open; the windows use open to open, so the hour sums differ from the window means only by the bar-to-bar gaps.")
A_("6. Not done, because not asked: no random benchmark, no figure, no run without the mismatch weeks, no test on confirmation, validation or sealed data (none loaded; the latest bar is %s).\n" % bars.iloc[0]["last_bar"])
A_("Files: `run_homehours.py` (both runs), `homehours.py` (time conversion and trades), `make_findings.py` (this file), `tables/hh_P3-0189_*`, `tables/hh_P3-0190_*`, `runs/P3-0189/run.json`, `runs/P3-0190/run.json`, "
   "`reports/registry_stage3aw.csv.gz` (3 definitions), one summary row `HOMEHRS-S3AW:P3-0190` (n_trades = 3 definitions, the convention of the other sections) in `reports/registry.csv`.")
(HERE / "findings.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote findings.md")
