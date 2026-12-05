# -*- coding: utf-8 -*-
"""Appends the section "s3ay (measured clock), run P3-0192" to findings.md from the logged tables of P3-0192 (and the P3-0190 table, read, not recomputed)."""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
import numpy as np

R = "P3-0192"
T = HERE / "tables"
rd = lambda n: pd.read_csv(T / ("hh_%s_%s.csv" % (R, n)), comment="#")      # noqa: E731
run = json.loads((MT5 / "runs" / R / "run.json").read_text())
nt = run["notes"]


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


S = rd("summary")
g = lambda d, p, c: S[(S["definition"] == d) & (S["part"] == p)][c].iloc[0]      # noqa: E731
w1a, w1b, w1y = g("W1c", "A", "mean_net_bp"), g("W1c", "B", "mean_net_bp"), g("W1c", "all", "share_years_pos_net")
fail = []
if not (w1a > 0 and w1b > 0):
    fail.append("W1c is not positive after costs in both parts (A %+.2f, B %+.2f bp)" % (w1a, w1b))
if w1y < 0.6:
    fail.append("W1c is positive after costs in only %.0f%% of the calendar years" % (100 * w1y))
verdict = ("**Falsifier (W1c not positive after costs in both parts, or positive in fewer than 60% of the calendar years): " +
           ("MET, W1c is falsified: " + "; ".join(fail) + ".**" if fail else
            "NOT met, W1c is not falsified.** W1c is positive after costs in part A (%+.2f bp, %d trades) and part B (%+.2f bp, %d trades) and in %d of %d calendar years (%.0f%%; part A %.0f%%, part B %.0f%%) (%s)." % (
                w1a, g("W1c", "A", "trades"), w1b, g("W1c", "B", "trades"), g("W1c", "all", "years_pos_net"), g("W1c", "all", "n_years"), 100 * w1y,
                100 * g("W1c", "A", "share_years_pos_net"), 100 * g("W1c", "B", "share_years_pos_net"), R)))
surv = []
lines = []
for d in ("W1c", "W2c", "W3c"):
    pa, pb = bool(g(d, "A", "pass_A")), bool(g(d, "B", "pass_B"))
    if pa and pb:
        surv.append(d)
    lines.append("%s: part A %s (mean %+.2f bp, t %.2f, n %d), part B %s (mean %+.2f bp, t %.2f, n %d)" % (d, "pass" if pa else "fail", g(d, "A", "mean_net_bp"), g(d, "A", "t_weekly_net"), g(d, "A", "trades"),
                                                                                                          "pass" if pb else "fail", g(d, "B", "mean_net_bp"), g(d, "B", "t_weekly_net"), g(d, "B", "trades")))
surv_line = "**Survivor rule of section 3c as applied in s3aw (bp per trade after costs, thresholds mean > 0 and t >= 3, n >= 200 in A; t >= 2, n >= 60 in B): " + ("met by " + ", ".join(surv) if surv else "met by no definition") + ".** " + "; ".join(lines) + "."

main = S[["definition", "part", "trades", "legs_skipped", "days_with_a_skipped_leg", "mean_gross_bp", "cost_roundtrip_bp", "mean_net_bp", "t_weekly_gross", "t_weekly_net", "share_years_pos_net", "n_years"]].copy()
main["share_years_pos_net"] = (100 * main["share_years_pos_net"]).round(0)
main.columns = ["definition", "part", "trades", "legs skipped", "days with a skipped leg", "gross bp/trade", "cost of one round trip bp", "net bp/trade", "weekly t gross", "weekly t net", "% years positive (net)", "years"]
sb = rd("side_by_side_s3aw_vs_s3ay")
sb["years_pos_s3aw"] = (100 * sb["years_pos_s3aw"]).round(0)
sb["years_pos_s3ay"] = (100 * sb["years_pos_s3ay"]).round(0)
sb = sb.drop(columns=["pass_s3aw", "pass_s3ay"])
ch = rd("changed_vs_unchanged_weeks")
wd_ = rd("by_weekday")
wd_ = wd_[wd_["part"].isin(["A", "B"])]
wdp = wd_.pivot_table(index=["definition", "weekday"], columns="part", values=["n", "mean_gross_bp", "mean_net_bp"], sort=False)
wdp.columns = ["%s %s" % (a_.replace("mean_", "").replace("_bp", " bp"), b_) for a_, b_ in wdp.columns]
wdp = wdp.reset_index()
yr = rd("by_year")
yp = yr.pivot(index="year", columns="definition", values=["n", "mean_gross_bp", "mean_net_bp"])
yt = pd.DataFrame({"year": yp.index, "part": ["A" if y_ < 2013 else "B" for y_ in yp.index]})
for d in ("W1c", "W2c", "W3c"):
    yt[d + " n"] = yp[("n", d)].to_numpy()
    yt[d + " gross"] = yp[("mean_gross_bp", d)].to_numpy()
    yt[d + " net"] = yp[("mean_net_bp", d)].to_numpy()
sk = rd("skipped_by_reason")
sk = sk[sk["part"] == "all"][["definition", "reason", "legs"]]
kc = rd("clock_weekdays_by_K")
hp = rd("eurusd_return_by_london_hour_part_measured_clock")
old_hp = pd.read_csv(T / "hh_P3-0189_eurusd_return_by_london_hour_part.csv", comment="#")
hp2 = hp.merge(old_hp[["london_hour", "mean_bp_A", "mean_bp_B"]].rename(columns={"mean_bp_A": "mean_bp_A_s3aw", "mean_bp_B": "mean_bp_B_s3aw"}), on="london_hour")
tr = pd.read_csv(T / ("hh_%s_trades.csv.gz" % R), comment="#")
sp_max = tr["spread_bp"].max()

L = []
a = L.append
a("\n\n---\n")
a("# s3ay (measured clock), run %s\n" % R)
a("Addendum 16 (sha256 asserted in the run script), counted definitions W1c, W2c, W3c (N + 3); same cell, parts A / B (boundary %s), cost code and statistics as s3aw (%s); only the mapping London hour to server bar differs: "
  "server hour = London hour + K by week of the Monday (K = 2 up to Monday 2014-11-17, 3 from 2014-11-24 to 2017-06-12, 2 from 2017-06-19 to 2017-10-23, 3 from 2017-11-06 to 2018-02-19, New York + 7 h by the zone database from 2018-02-26; "
  "weeks of 2017-03-13, 2017-03-20 and 2017-10-30 skipped). Data hash `%s`, date range %s (part A %s, part B %s). Every number below is read from `tables/hh_%s_*` (run %s).\n" % (
      pd.Timestamp(nt["boundary_epoch"], unit="s").strftime("%Y-%m-%d"), "P3-0190", run["data_hash"], nt["date_range"], nt["range_A"], nt["range_B"], R, R))
a(verdict + "\n")
a(surv_line + "\n")
a("## Main table (%s)\n" % R)
a(md(main, "%.2f", ints=("trades", "legs skipped", "days with a skipped leg", "years", "% years positive (net)")))
a("The charged spread was at most %.2f bp in any trade; the cost of one round trip is the commission (about %.2f bp). Weekly t as in s3aw (bp per trade, ISO week of the entry).\n" % (sp_max, g("W1c", "all", "cost_roundtrip_bp")))
a("## Skipped legs, whole sample (%s)\n" % R)
a(md(sk, ints=("legs",)))
a("The three undecidable weeks account for 15 weekdays each leg (W1c 15, W2c 15, W3c 30 legs); the rest are days without a bar at the hour, as in s3aw. Weekdays by clock (%s; the blank row is the skipped weeks):\n" % R)
a(md(kc, ints=("weekdays",)))
a("## Weeks whose clock differs from the s3aw mapping against weeks where it is the same (description, not counted; %s)\n" % R)
a("A trade is 'changed' when its entry or exit bar is not the bar the New-York-plus-7 mapping of s3aw used for the same London hour and day.\n")
a(md(ch, "%.2f", ints=("trades",)))
a("## Side by side: s3aw (read from the logged table of P3-0190, not recomputed) and s3ay (%s)\n" % R)
a(md(sb, "%.2f", ints=("trades_s3aw", "trades_s3ay", "years_pos_s3aw", "years_pos_s3ay")))
a("## Result by weekday (%s, bp per trade)\n" % R)
a(md(wdp, ints=("n A", "n B")))
a("## Result by calendar year (%s, bp per trade)\n" % R)
a(md(yt, ints=("W1c n", "W2c n", "W3c n")))
a("## Mean H1 return by London hour on the measured clock, per part (description, not counted; %s; s3aw columns from P3-0189)\n" % R)
a(md(hp2[["london_hour", "n_A", "mean_bp_A", "t_weekly_A", "n_B", "mean_bp_B", "t_weekly_B", "mean_bp_A_s3aw", "mean_bp_B_s3aw"]], "%.2f", ints=("london_hour", "n_A", "n_B")))
a("Bars in the three undecidable weeks are left out of this table. Part A is mostly K = 2 (before 2013 it equals the s3aw clock except in the weeks when US and UK summer time differ), part B is mostly K = 3.\n")
a("Files: `run_homehours_c.py`, `homehours.py` (new `clock_k`, `london_to_server_epoch_c`, `server_epoch_to_london_hour_c`, optional `mapper` of `build_trades`; the s3aw path is unchanged), `make_findings_c.py`, `tables/hh_%s_*` "
  "(per-trade file `hh_%s_trades.csv.gz` is git-ignored), `runs/%s/run.json`, `reports/registry_stage3ay.csv.gz`, row `HOMEHRS-S3AY:%s` in `reports/registry.csv`." % (R, R, R, R))
f = HERE / "findings.md"
txt = f.read_text(encoding="utf-8")
assert "# s3ay (measured clock), run" not in txt, "section exists already"
f.write_text(txt.rstrip("\n") + "\n" + "\n".join(L) + "\n", encoding="utf-8")
print("appended")
