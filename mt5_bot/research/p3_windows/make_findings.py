# -*- coding: utf-8 -*-
"""findings.md of the Q6 time-window run. Reads ONLY the run's tables (tables/w_*.csv*) and the published tables of the unfiltered bases
(P3-0028 + P3-0033 zero cost: S1-S13 on H1; P3-0037 + P3-0038: I1-I16 on H1; P3-0052: M15 library), writes tables/w_pooled.csv, w_by_family.csv,
w_base_unit_check.csv, w_survivor_by_year.csv, w_survivor_by_instrument.csv and findings.md.

    python research/p3_windows/make_findings.py --run P3-0071
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent
MT5 = RES.parent
sys.path.insert(0, str(MT5))

from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim.pipeline import CellRaw, def_arrays  # noqa: E402
from research.p3_windows import lib, windows as W  # noqa: E402

T = HERE / "tables"
CELLS_H1 = None


def rd(p):
    return pd.read_csv(p, comment="#")


def run_of(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt") as f:
        return f.readline().split()[2]


def wmean(n, m):
    n, m = np.asarray(n, float), np.asarray(m, float)
    ok = np.isfinite(n) & np.isfinite(m) & (n > 0)
    return float((n[ok] * m[ok]).sum() / n[ok].sum()) if ok.any() else np.nan


def pooled(d, zero=True):
    """Trade-weighted pooling of a definitions frame (columns n_A, mean_r_A, n_B, mean_r_B, n_all, win_rate_all, optional *_zero)."""
    row = {"definitions": len(d), "trades": int(d["n_all"].fillna(0).sum()),
           "win_rate": wmean(d["n_all"], d["win_rate_all"]),
           "meanR_net_A": wmean(d["n_A"], d["mean_r_A"]), "meanR_net_B": wmean(d["n_B"], d["mean_r_B"]),
           "n_A": int(d["n_A"].fillna(0).sum()), "n_B": int(d["n_B"].fillna(0).sum())}
    if zero and "mean_r_A_zero" in d:
        row["meanR_zero_A"] = wmean(d["n_A_zero"], d["mean_r_A_zero"])
        row["meanR_zero_B"] = wmean(d["n_B_zero"], d["mean_r_B_zero"])
    return row


def base_frames():
    """The unfiltered bases on the same cells, filters none and trend, with zero-cost columns where a logged zero-cost run exists."""
    out, runs = [], {}
    s = rd(RES / "p3_setups" / "tables" / "s3_definitions.csv.gz")
    runs["S1-S13 H1"] = run_of(RES / "p3_setups" / "tables" / "s3_definitions.csv.gz")
    zs = rd(RES / "p3_setups" / "tables" / "d1_costs_by_definition.csv.gz")
    runs["S1-S13 H1 zero cost"] = run_of(RES / "p3_setups" / "tables" / "d1_costs_by_definition.csv.gz")
    i = rd(RES / "p3_indicators" / "tables" / "i_definitions.csv.gz")
    runs["I1-I16 H1"] = run_of(RES / "p3_indicators" / "tables" / "i_definitions.csv.gz")
    zi = rd(RES / "p3_indicators" / "tables" / "z_definitions.csv.gz")
    runs["I1-I16 H1 zero cost"] = run_of(RES / "p3_indicators" / "tables" / "z_definitions.csv.gz")
    m = rd(RES / "p3_m15" / "tables" / "lib_definitions.csv.gz")
    runs["M15 library"] = run_of(RES / "p3_m15" / "tables" / "lib_definitions.csv.gz")
    for d, z, fam in ((s, zs, "S"), (i, zi, "I")):
        d = d[(d["tf"] == "H1") & d["filter"].isin(["none", "trend"])].copy()
        if fam == "S":
            for part in ("A", "B"):
                zz = z[z["part"] == part].set_index("variant_id")
                d["n_%s_zero" % part] = d["variant_id"].map(zz["n_gross"])
                d["mean_r_%s_zero" % part] = d["variant_id"].map(zz["mean_r_zero_cost"])
        else:
            zz = z.set_index("variant_id")
            for part in ("A", "B"):
                d["n_%s_zero" % part] = d["variant_id"].map(zz["n_%s" % part])
                d["mean_r_%s_zero" % part] = d["variant_id"].map(zz["mean_r_%s" % part])
        out.append(d)
    m = m[m["filter"].isin(["none", "trend"])].copy()
    out.append(m)
    return pd.concat(out, ignore_index=True), runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    wd = rd(T / "w_definitions.csv.gz")
    assert run_of(T / "w_definitions.csv.gz") == a.run
    rj = json.load(open(MT5 / "runs" / a.run / "run.json"))
    footer = "Run %s | data %s | %s | cost model %s | Q6 time windows (programme v1.17 s3m)" % (a.run, rj["data_hash"][:16], rj["notes"]["date_range"], rj["cost_model"])
    base, base_runs = base_frames()
    wd["family"] = np.where(wd["setup"].str.startswith("S"), "S1-S13", "I1-I16")
    base["family"] = np.where(base["setup"].str.startswith("S"), "S1-S13", "I1-I16")
    # ---- pooled: window x timeframe x filter, next to the unfiltered base of the same cells / filters
    rows = []
    for tf in ("H1", "M15"):
        for filt in ("none", "trend"):
            b = base[(base["tf"] == tf) & (base["filter"] == filt)]
            rows.append({"window": "base (all hours)", "tf": tf, "filter": filt, **pooled(b)})
            for win in W.WINDOWS:
                d = wd[(wd["tf"] == tf) & (wd["filter"] == filt) & (wd["window"] == win)]
                rows.append({"window": win, "tf": tf, "filter": filt, **pooled(d)})
    pool = pd.DataFrame(rows)
    # ---- per family (setup): window x timeframe x filter, with the base
    rows = []
    for (tf, setup), _ in wd.groupby(["tf", "setup"]):
        for filt in ("none", "trend"):
            b = base[(base["tf"] == tf) & (base["filter"] == filt) & (base["setup"] == setup)]
            rows.append({"setup": setup, "tf": tf, "filter": filt, "window": "base (all hours)", **pooled(b)})
            for win in W.WINDOWS:
                d = wd[(wd["tf"] == tf) & (wd["filter"] == filt) & (wd["window"] == win) & (wd["setup"] == setup)]
                rows.append({"setup": setup, "tf": tf, "filter": filt, "window": win, **pooled(d)})
    fam = pd.DataFrame(rows)
    # ---- unit check against the base runs (same bars)
    inst = rd(T / "w_instruments.csv")
    ub = []
    for tf, p in (("H1", RES / "p3_setups" / "tables" / "s3_instruments.csv"), ("H1", RES / "p3_indicators" / "tables" / "i_instruments.csv"), ("M15", RES / "p3_m15" / "tables" / "lib_instruments.csv")):
        o = rd(p)
        o = o[o["tf"] == tf] if "tf" in o else o
        x = inst[inst["tf"] == tf].merge(o[["track", "group", "symbol", "n_bars", "t_first", "t_last"]], on=["track", "group", "symbol"], how="outer", suffixes=("", "_base"), indicator=True)
        ub.append({"base_table": str(p.relative_to(RES)), "base_run": run_of(p), "tf": tf, "units_run": int((x["_merge"] != "right_only").sum()), "units_base": int((x["_merge"] != "left_only").sum()),
                   "units_in_both": int((x["_merge"] == "both").sum()), "units_with_different_bars": int(((x["_merge"] == "both") & ((x["n_bars"] != x["n_bars_base"]) | (x["t_first"] != x["t_first_base"]) | (x["t_last"] != x["t_last_base"]))).sum())})
    ub = pd.DataFrame(ub)
    # ---- counts, passers, survivors
    cw = rd(T / "w_counts_by_window.csv")
    pb = rd(T / "w_partA_passers_benchmark.csv")
    sv = rd(T / "w_survivors.csv")
    cells = rd(T / "w_cells.csv")
    # ---- survivors: per year and per instrument sums of R (from the run's raw trade files)
    by_year, by_inst = [], []
    for r in sv.itertuples(index=False):
        c = cells[(cells["tf"] == r.tf) & (cells["cell"] == r.cell)].iloc[0]
        setups = str(c["setups"]).split(",")
        defs = lib.definitions(setups)
        k = [i for i, (s, f, w, e) in enumerate(defs) if lib.variant_id(s, f, w, e, r.tf, c["track"], c["group"]) == r.variant_id][0]
        ins = inst[(inst["tf"] == r.tf) & (inst["track"] == c["track"]) & (inst["group"] == c["group"])].sort_values("inst_idx")
        names = ["%03d_%s" % (q.inst_idx, lib.safe(q.symbol)) for q in ins.itertuples()]
        cr = CellRaw(MT5 / "runs" / a.run / "raw", r.tf, c["track"], c["group"], names)
        arr = def_arrays(cr.trades_all(), k)
        yr = pd.to_datetime(arr["t_entry"], unit="s").year
        for y, g in pd.Series(arr["r"]).groupby(yr):
            by_year.append({"variant_id": r.variant_id, "year": int(y), "n": int(len(g)), "sum_r": float(g.sum())})
        sy = list(ins["symbol"])
        for ii, g in pd.Series(arr["r"]).groupby(arr["inst"]):
            by_inst.append({"variant_id": r.variant_id, "symbol": sy[int(ii)], "n": int(len(g)), "sum_r": float(g.sum())})
    by_year, by_inst = pd.DataFrame(by_year), pd.DataFrame(by_inst)
    for df_, name in ((pool, "w_pooled.csv"), (fam, "w_by_family.csv"), (ub, "w_base_unit_check.csv"), (by_year, "w_survivor_by_year.csv"), (by_inst, "w_survivor_by_instrument.csv")):
        R3.write_table(df_, T / name, footer)
    # ---- text
    L = []
    w = L.append

    def md(df, fmt="%.4g"):
        if not len(df):
            return "(none)\n"
        cols = list(df.columns)
        o = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
        for r in df.itertuples(index=False):
            o.append("| " + " | ".join((fmt % v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if isinstance(v, (float, np.floating)) else str(v)) for v in r) + " |")
        return "\n".join(o) + "\n"

    tot = cw.groupby([], as_index=False).sum(numeric_only=True) if False else None
    n_tested, n_pA, n_sv = len(wd), int(wd["pass_A"].sum()), int(wd["survivor"].sum())
    ea, es = n_tested * 0.00135, n_tested * 0.00135 * 0.023
    w("# Q6 time windows (programme v1.17 s3m): S1-S13 and I1-I16 inside UTC windows\n")
    w(footer + "\n")
    w("## Result in one paragraph\n")
    w("Run %s tested %d definition x cell rows (counted toward N; the zero-cost pass is not counted). %d passed part A (expected by chance alone: %.1f), %d are survivors (expected by chance: %.2f). "
      "Pooled over all definitions, the means after costs are in the table below next to the unfiltered base of the same cells, filters and exits (published runs %s)." % (
          a.run, n_tested, n_pA, ea, n_sv, es, ", ".join("%s %s" % (k, v) for k, v in base_runs.items())) + "\n")
    w("## What was run\n")
    w("S1-S13 (programme 3c) and I1-I16 (3f) with all their exits, filters none and trend, signals allowed only when the signal bar opens inside a window (UTC): "
      "W1 13:00-17:59, W2 07:00-09:59, W3 00:00-05:59. Cells: the H1 cells of 3c (long:fx_cross, long:fx_major_minor, long:index) and the M15 cells of 3k "
      "(long:fx_major_minor, long:fx_cross, long:index). Loader: D-046 on (asserted on every unit), M15 start rule on. Costs cm-mt5-0.1, no financing (screening). "
      "The kernels, signal modules, cost handling, part A / B boundaries and survivor rule are the published ones; the window is one more signal filter, applied to the signal list after the trend filter, "
      "where the session filter acts, before the one-position rule. Random benchmark of part-A passers: 500 sets, entries drawn at random eligible bars whose signal bar opens inside the same window.\n")
    w("## Decisions (written before reading results)\n")
    w("1. **Reference bar (W-1).** The programme says entries are allowed only when the signal bar opens inside a window. The session filter of 3c tests the open of the bar after the signal bar (the entry bar). "
      "The programme text is followed literally: the window tests the open of the SIGNAL bar (`i_sig`); for a market entry at the next open the entry therefore happens one bar later, which at the window's last bar is outside it by up to one bar (15 minutes on M15, 1 hour on H1). "
      "For resting orders (S2, S3, S6 limit orders, I9, I10, I13 stop orders) only the signal bar is tested, not the fill bar. The random benchmark applies the same rule: the bar before a random entry bar must open inside the window.")
    w("2. **UTC conversion (W-2).** Server time = UTC+3 while the United States is on summer time, UTC+2 otherwise. US rule: second Sunday of March to first Sunday of November from 2007; first Sunday of April to last Sunday of October before 2007; the switch at 02:00 New York time. "
      "The server clock is taken to change at the same instant (09:00 server clock on the switch day: 07:00 UTC in spring, 06:00 UTC in autumn). Approximation stated: the repeated server hour 08:00-08:59 after the autumn switch counts as summer time; no instrument of these cells has bars at the switch moment (it falls in the weekend closure). "
      "The conversion depends only on the bar's time stamp (tested for dates on both sides of every switch, for the old and the new rule).")
    w("3. **Filters (W-3).** Only none and trend; trend + session is not part of Q6 (the windows replace the session filter). The M15 trend is the H1 trend of 3k (EMA20 of completed H1 bars).")
    w("4. **Definitions (W-4).** Per cell: applicable setups (S7, S8 and S10 as in 3c on H1; on M15 as written, as in 3k) x filters (2) x windows (3) x exits (as written for each setup). Each is one count toward N. No window combination, no tuning.")
    w("5. **Base (W-5).** The unfiltered base next to the windows is not rerun: it is the published runs listed above, pooled over the same cells, filters and exits (trade-weighted). A 24-hour window reproduces the published pipeline exactly on synthetic data (test). "
      "The unit check below compares the bars of every instrument with the base runs.")
    w("6. **Pooling (W-6).** Pooled mean R is the trade-weighted mean over the definitions of the row (definitions of different exits overlap in time; this summarises the table, it is not a trade-level statistic). Win rate: trade-weighted. Zero cost: the zero-cost pass of the same run (spread 0, commission 0, same signals); for the bases the logged zero-cost runs of the base stages.")
    w("7. **Part B / minimum trades.** Survivor rule of 3c: part A mean R > 0, t >= 3, at least 200 trades, 60% of instruments positive; part B mean R > 0, t >= 2, at least 60 trades, 60% of instruments. Windows cut the number of trades, so many definitions cannot reach the minimum; they are tested all the same and counted.\n")
    w("## Counts by window, timeframe and filter (tested, passed part A, survivors; expected by chance)\n")
    w(md(cw))
    w("Chance expectation over everything: %.2f definitions passing part A, %.3f survivors (tested x 0.00135; x 0.023 of those for part B).\n" % (ea, es))
    w("## Pooled means: window x timeframe x filter, next to the unfiltered base\n")
    w(md(pool))
    w("## Per family (setup): window x timeframe x filter\n")
    w("Full table: `tables/w_by_family.csv` (base row first in each group). Here the pooled mean R net in part A / part B of each setup, filters pooled by trades:\n")
    f2 = fam.copy()
    f2["w_n"] = f2["n_A"] + f2["n_B"]
    g = []
    for (tf, setup, win), d in f2.groupby(["tf", "setup", "window"], sort=False):
        g.append({"tf": tf, "setup": setup, "window": win, "trades_A": int(d["n_A"].sum()), "trades_B": int(d["n_B"].sum()),
                  "meanR_net_A": wmean(d["n_A"], d["meanR_net_A"]), "meanR_net_B": wmean(d["n_B"], d["meanR_net_B"]),
                  "meanR_zero_A": wmean(d["n_A"], d["meanR_zero_A"]) if "meanR_zero_A" in d else np.nan,
                  "meanR_zero_B": wmean(d["n_B"], d["meanR_zero_B"]) if "meanR_zero_B" in d else np.nan})
    gdf = pd.DataFrame(g)
    for tf in ("H1", "M15"):
        w("### %s\n" % tf)
        piv = gdf[gdf["tf"] == tf].pivot(index="setup", columns="window", values=["meanR_net_A", "meanR_net_B"])
        piv.columns = ["%s %s" % (a_.replace("meanR_net_", "R net "), b_.replace("base (all hours)", "base")) for a_, b_ in piv.columns]
        piv = piv.reset_index()
        piv = piv.sort_values("setup", key=lambda s: s.map(lambda x: (x[0], int(x[1:]))))
        w(md(piv))
    w("## Part-A passers with random-benchmark percentiles\n")
    if len(pb):
        cols = [c for c in ("variant_id", "tf", "cell", "setup", "filter", "window", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B",
                            "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor", "pct_mean_A", "pct_t_A", "pct_mean_B", "pct_t_B", "rand_mean_p95_A", "rand_mean_p50_A") if c in pb.columns]
        w(md(pb[cols]))
    else:
        w("No definition passed part A.\n")
    w("## Survivors\n")
    if len(sv):
        cols = [c for c in ("variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "pct_mean_A", "pct_t_A", "pct_mean_B", "pct_t_B") if c in sv.columns]
        w(md(sv[cols]))
        w("Sum of R per year of entry:\n")
        w(md(by_year.pivot(index="year", columns="variant_id", values="sum_r").reset_index()))
        w("Sum of R per instrument:\n")
        w(md(by_inst.pivot(index="symbol", columns="variant_id", values="sum_r").reset_index()))
    else:
        w("None. (A survivor is not a candidate: it would still need a stated reason, the comparison with yardsticks and the event simulator with financing.)\n")
    w("## Unit check against the base runs\n")
    w(md(ub))
    w("(units_with_different_bars = 0 means every instrument of this run has exactly the bars of the base run.)\n")
    w("## Not verified / limits\n")
    w("* The windows are tested on discovery data with today's costs (I-023: early-year spreads were wider); a window result that depends on years before about 2010 is not evidence.")
    w("* The UTC conversion rests on the stated rule; it was not checked against an external time source (no such source in the data). A one-hour error in the conversion would move the windows by one hour in the affected weeks.")
    w("* Pooled means mix definitions that overlap in time; they describe the table, not an account.")
    (HERE / "findings.md").write_text("\n".join(L))
    print("written", HERE / "findings.md")


if __name__ == "__main__":
    main()
