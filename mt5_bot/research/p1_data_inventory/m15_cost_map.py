#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Task 6: cost of a round trip against the median M15 bar range (PLAN section 5, rule: > 15% = not affordable).

    python -I research/p1_data_inventory/m15_cost_map.py

round-trip cost = median spread (points) + published round-trip commission (points; unknown commission is
treated as 0 and flagged 'spread_only', as in the universe table). Spread: tick statistics of the export
(small/spread_by_hour_ticks.tsv), weighted median over the observed weekday-hour buckets (weights n_days), as in
build_cost_map.py; by hour of day: weighted median over the weekdays of that hour. Range: median (high-low)/point
of M15 bars of the development period (before 2022-12-01) only, overall and per hour of day (server time) of the
bar's open. Symbols without M15 development bars get no ratio ('no_data'). Output reports/cost_map_m15.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.p1_data_inventory.build_cost_map import weighted_median  # noqa: E402

REPO = Path(dl.DEFAULT_REPO) / "mt5bot_export"
DEV_END = 1669852800
THRESHOLD = 0.15


def main():
    g = pd.read_csv(MT5 / "reports" / "universe_groups.csv")
    inv = pd.read_csv(MT5 / "reports" / "inventory_m15_raw.csv")
    u = inv[["file_name"]].merge(g, on="file_name")
    comm = pd.read_csv(MT5 / "research/p1_data_inventory/commission_published.csv")
    cm = dict(zip(comm["symbol"], pd.to_numeric(comm["round_trip_commission_points"], errors="coerce")))
    tick = pd.read_csv(REPO / "small" / "spread_by_hour_ticks.tsv", sep="\t")
    tick = tick.drop_duplicates(["symbol", "weekday", "hour"], keep="last")
    rows = []
    for r in u.itertuples():
        sym = r.symbol
        raw = dl.load_bars(dl.DEFAULT_REPO, "mt5bot_export", "M15", r.file_name, period="development")
        pt = raw.attrs["point"]
        k = np.ones(len(raw), bool)
        t = raw["time"].to_numpy()
        rng = np.round((raw["high"].to_numpy() - raw["low"].to_numpy()) / pt, 6)
        hod = (t % 86400) // 3600
        tk = tick[tick["symbol"] == sym]
        c = cm.get(sym, np.nan)
        csp = c if np.isfinite(c) else 0.0
        row = dict(symbol=sym, file_name=r.file_name, group=r.group, track=r.track, point=pt,
                   n_bars_dev=int(k.sum()), commission_points=c, commission_basis="published" if np.isfinite(c) else "spread_only",
                   affordable_H1_universe=r.affordable_H1)
        sp_all = weighted_median(tk["median"], tk["n_days"]) if len(tk) else np.nan
        row["median_spread_points"] = sp_all
        row["median_range_points_m15"] = float(np.median(rng)) if k.any() else np.nan
        row["cost_points"] = sp_all + csp if np.isfinite(sp_all) else np.nan
        ratio = row["cost_points"] / row["median_range_points_m15"] if (k.any() and row["median_range_points_m15"] > 0) else np.nan
        row["cost_ratio_m15"] = ratio
        row["affordable_M15"] = "no_data" if not np.isfinite(ratio) else ("yes" if ratio <= THRESHOLD else "no")
        n_ok = 0
        n_def = 0
        for h in range(24):
            th = tk[tk["hour"] == h]
            sph = weighted_median(th["median"], th["n_days"]) if len(th) else np.nan
            kk = hod == h
            rh = float(np.median(rng[kk])) if kk.sum() >= 30 else np.nan
            rr = (sph + csp) / rh if (np.isfinite(sph) and np.isfinite(rh) and rh > 0) else np.nan
            row["ratio_h%02d" % h] = rr
            if np.isfinite(rr):
                n_def += 1
                n_ok += int(rr <= THRESHOLD)
        row["hours_defined"] = n_def
        row["hours_affordable"] = n_ok
        rows.append(row)
        del raw
    df = pd.DataFrame(rows)
    df.to_csv(MT5 / "reports" / "cost_map_m15.csv", index=False, float_format="%.5g")
    print(df["affordable_M15"].value_counts())
    print(df.groupby(["group", "track", "affordable_M15"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main()
