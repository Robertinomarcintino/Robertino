"""Phase-1 summary by asset class (second level of the symbol path), from the tables of the
inventory and cost-map runs. Nothing is recomputed from bars; this only groups logged tables.

Usage: python summarise_by_class.py --repo /home/user/robertino-mt5-data --export mt5bot_export
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402

DISCOVERY_END = pd.Timestamp("2019-01-01")
MONTH_DAYS = 365.2425 / 12


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/home/user/robertino-mt5-data")
    ap.add_argument("--export", default="mt5bot_export")
    a = ap.parse_args()
    tables = HERE / "tables"
    inv = pd.read_csv(tables / "inventory_symbols.csv")
    cm = pd.read_csv(tables / "cost_map.csv")
    h = dl.data_hash(a.repo, a.export)
    run = runlog.new_run("P1", script="research/p1_data_inventory/summarise_by_class.py",
                         args=sys.argv[1:], data_hash=h, export_name=a.export)
    inv["asset_class"] = inv["path"].str.split("\\").str[1]
    first_h1 = pd.to_datetime(inv["first_H1"], errors="coerce")
    inv["discovery_months_H1"] = ((DISCOVERY_END - first_h1).dt.days / MONTH_DAYS).clip(lower=0)
    inv["discovery_ok_H1"] = inv["discovery_months_H1"] >= 36
    inv["first_year_H1"] = first_h1.dt.year
    cls = inv[["symbol", "asset_class"]]
    rows = []
    for c, g in inv.groupby("asset_class"):
        r = {"asset_class": c, "symbols": len(g),
             "with_H1_bars": int(g["n_H1"].notna().sum()),
             "median_first_year_H1": g["first_year_H1"].median(),
             "earliest_first_year_H1": g["first_year_H1"].min(),
             "discovery_eligible_H1": int(g["discovery_ok_H1"].sum()),
             "dev_ge36m_H1": int((g["devmonths_H1"] >= 36).sum())}
        m = cm.merge(cls, on="symbol")
        m = m[m["asset_class"] == c]
        for tf in ("H1", "H4", "D1"):
            t = m[m["tf"] == tf]
            ok = t[t["not_affordable"] == "no"]
            bad = t[t["not_affordable"] == "yes"]
            r["affordable_" + tf] = len(ok)
            r["not_affordable_" + tf] = len(bad)
            r["median_cost_ratio_" + tf] = t["cost_ratio"].median()
        rows.append(r)
    out = pd.DataFrame(rows).sort_values("symbols", ascending=False)
    p1 = tables / "summary_by_class.csv"
    out.to_csv(p1, index=False)
    # discovery-eligible AND affordable, per class and timeframe
    m = cm.merge(inv[["symbol", "asset_class", "discovery_ok_H1"]], on="symbol")
    m["usable"] = (m["not_affordable"] == "no") & m["discovery_ok_H1"]
    use = m[m["usable"]].groupby(["asset_class", "tf"])["symbol"].count().unstack(fill_value=0)
    p2 = tables / "usable_for_discovery_by_class.csv"
    use.to_csv(p2)
    lst = m[m["usable"] & (m["tf"] == "H1")][["asset_class", "symbol", "cost_ratio", "median_spread_points"]]
    p3 = tables / "usable_for_discovery_H1_symbols.csv"
    lst.sort_values(["asset_class", "cost_ratio"]).to_csv(p3, index=False)
    runlog.finish_run(run, outputs=[p1, p2, p3])
    print("run", run["run_id"], "data hash", h[:16])
    print(out.to_string(index=False))
    print(use.to_string())


if __name__ == "__main__":
    main()
