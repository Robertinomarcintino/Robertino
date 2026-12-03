#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds reports/inventory_m15.csv, reports/history_start_m15.csv and reports/inventory_m15.md from the raw
outputs of m15_inventory.py (tasks 3 and 5).  python -I research/p1_data_inventory/m15_inventory_build.py

M15 history-start rule (PROPOSAL, by analogy with D-034; not applied anywhere): an instrument's M15 history
starts at the first calendar year with at least 4,000 M15 bars of which at least half follow the previous bar by
exactly 900 s.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.p1_data_inventory.check_export import md_table  # noqa: E402

R = MT5 / "reports"
MIN_BARS, MIN_SHARE = 4000, 0.5
DISC_END_YEAR = {"long": 2019, "recent": 2022}      # discovery = years before this


def start_year(yb):
    ok = yb[(yb["bars"] >= MIN_BARS) & (yb["steps_900_in_year"] >= MIN_SHARE * (yb["bars"] - 1))]
    return int(ok["year"].min()) if len(ok) else None


def main():
    raw = pd.read_csv(R / "inventory_m15_raw.csv")
    yr = pd.read_csv(R / "inventory_m15_by_year.csv")
    g = pd.read_csv(R / "universe_groups.csv")[["symbol", "file_name", "group", "track", "asset_class", "sub_class"]]
    inv = pd.read_csv("/home/user/robertino-mt5-data/mt5bot_export/small/inventory_bars.tsv", sep="\t", dtype=str,
                      keep_default_na=False)
    inv = inv[inv["tf"] == "M15"].copy()
    inv["export_n_presealed"] = inv["n_presealed"].astype(int)
    d = raw.merge(g, on="file_name", how="left").merge(inv[["file_name", "export_n_presealed"]], on="file_name", how="left")
    d["count_matches_export_inventory"] = (d["bars"] == d["export_n_presealed"]).astype(int)
    hs, rows = {}, []
    for fn, yb in yr.groupby("file_name"):
        y0 = start_year(yb)
        hs[fn] = y0
        later = yb[(yb["year"] >= y0)] if y0 else yb.iloc[0:0]
        bad_later = int(((later["bars"] < MIN_BARS) | (later["steps_900_in_year"] < MIN_SHARE * (later["bars"] - 1))).sum()) if y0 else ""
        rows.append((fn, y0, bad_later))
    h = pd.DataFrame(rows, columns=["file_name", "m15_start_year", "later_years_failing_rule"])
    d = d.merge(h, on="file_name")
    cols = ["symbol", "file_name", "group", "track", "asset_class", "sub_class"] + [c for c in raw.columns if c != "file_name"] + \
           ["export_n_presealed", "count_matches_export_inventory", "m15_start_year", "later_years_failing_rule"]
    d = d[cols].sort_values(["group", "symbol"])
    d.to_csv(R / "inventory_m15.csv", index=False)

    # history start and discovery coverage
    out = []
    for r in d.itertuples():
        yb = yr[yr["file_name"] == r.file_name]
        y0 = r.m15_start_year
        e = DISC_END_YEAR.get(r.track)
        nd = 0
        if e and pd.notna(y0):
            nd = int(yb[(yb["year"] >= y0) & (yb["year"] < e)]["bars"].sum())
        out.append(dict(symbol=r.symbol, file_name=r.file_name, group=r.group, track=r.track,
                        first_bar_year=int(r.first_time[:4]), m15_start_year=y0,
                        discovery_end_year_exclusive=e if e else "", bars_in_discovery_from_start=nd,
                        years_in_discovery=(e - y0) if (e and pd.notna(y0) and y0 < e) else 0))
    hs_df = pd.DataFrame(out).sort_values(["group", "track", "symbol"])
    hs_df.to_csv(R / "history_start_m15.csv", index=False)

    # group summary
    srows = []
    for (grp, tr), x in hs_df.groupby(["group", "track"]):
        has = x[x["years_in_discovery"] > 0]
        srows.append(dict(group=grp, track=tr, symbols_with_M15=len(x), with_start_year=int(x["m15_start_year"].notna().sum()),
                          with_discovery_history=len(has),
                          start_year_min=int(has["m15_start_year"].min()) if len(has) else "",
                          start_year_median=float(has["m15_start_year"].median()) if len(has) else "",
                          start_year_max=int(has["m15_start_year"].max()) if len(has) else "",
                          median_discovery_years=float(has["years_in_discovery"].median()) if len(has) else "",
                          median_discovery_bars=float(has["bars_in_discovery_from_start"].median()) if len(has) else ""))
    summ = pd.DataFrame(srows)
    summ.to_csv(R / "history_start_m15_by_group.csv", index=False)

    # missing symbols
    inv_all = inv.merge(g[["file_name", "group", "track"]], on="file_name", how="left")
    missing = inv_all[~inv_all["file_name"].isin(d["file_name"])][["symbol", "group", "track", "n_total", "n_presealed", "n_sealed", "dest_folder"]]
    missing.to_csv(R / "inventory_m15_missing.csv", index=False)

    lines = ["# M15 inventory (short)", "",
             "Source: `mt5bot_export/local/bars/M15` (data repository commit d790f89), %d files; full per-symbol table in "
             "`reports/inventory_m15.csv`, per year in `reports/inventory_m15_by_year.csv`. Times are server time. "
             "Counts, gaps and the 900 s share use every pre-sealed bar; zero-range, volume and spread columns use bars "
             "before 2022-12-01 only (the %d symbols whose M15 history starts later have no values there)." % (len(d), int((d["bars_dev"] == 0).sum())), "",
             "## Totals", "",
             "- bars: %s; first bar %s; last bar %s" % (format(int(d["bars"].sum()), ","), d["first_time"].min(), d["last_time"].max()),
             "- duplicate or out-of-order times: %d symbols (the reader refuses such files; none refused)" % int((d["dup_or_out_of_order"] > 0).sum()),
             "- pre-sealed bar counts equal the export's own inventory (`inventory_bars.tsv`, n_presealed) for %d of %d files" % (int(d["count_matches_export_inventory"].sum()), len(d)),
             "- share of bars exactly 900 s after the previous bar (whole file; weekends and session breaks count against it): median %.4f, minimum %.4f (%s)" % (d["share_900"].median(), d["share_900"].min(), d.loc[d["share_900"].idxmin(), "symbol"]),
             "- %d symbols with share_900 below 0.90: %s" % (int((d["share_900"] < 0.90).sum()), ", ".join("%s %.3f" % (s, v) for s, v in d[d["share_900"] < 0.90][["symbol", "share_900"]].itertuples(index=False))) if (d["share_900"] < 0.9).any() else "- every symbol has share_900 of at least 0.90",
             "- zero-range bars: median share %.4f, maximum %.4f (%s)" % (d["zero_range_share"].median(), d["zero_range_share"].max(), d.loc[d["zero_range_share"].idxmax(), "symbol"]),
             "- tick volume: negative values %d; symbols with all-zero tick volume in the development period: %d" % (int(d["tv_negative"].sum()), int((d["tv_zero_share"] == 1).sum())),
             "- spread field: negative values %d; symbols with spread always 0: %d; median of the symbol medians %.1f points" % (int(d["spread_negative"].sum()), int((d["spread_zero_share"] == 1).sum()), d["spread_median"].median()),
             "", "## By group and track", "",
             md_table(d.groupby(["group", "track"]).agg(symbols=("symbol", "size"), bars=("bars", "sum"), median_share_900=("share_900", "median"),
                                                        first_bar_min=("first_time", "min")).reset_index(), floatfmt="%.4f"),
             "", "## Missing core symbols (233 expected, %d arrived)" % len(d), "",
             md_table(missing),
             "All %d have M15 bars only from 2025-12-01 on (n_presealed = 0): the exporter wrote no pre-sealed file, so "
             "nothing was staged for upload (the collect script copies pre-sealed files only). They are in the manifest's "
             "sealed section, not in `3_keep_local`. Not an upload failure." % len(missing), ""]
    (R / "inventory_m15.md").write_text("\n".join(lines))
    print(summ.to_string())
    print(missing)
    print(d["count_matches_export_inventory"].sum())
    print(d[d["share_900"] < 0.9][["symbol", "share_900", "bars"]])


if __name__ == "__main__":
    main()
