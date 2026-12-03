#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Task 4: M15 aggregated to H1 on the server clock against the uploaded H1 bars (data check, no trading).

    python -I research/p1_data_inventory/m15_vs_h1.py

Sample: every fx_major_minor, every index (universe_groups.csv), XAUUSD, XAGUSD, SpotBrent, SpotCrude, BTCUSD,
ETHUSD, plus 10 symbols drawn with numpy default_rng(20261213).choice from the remaining M15 symbols sorted by
name. Period: from the first M15 hour to 2022-11-30 (development period only; later bars are not read for
price comparisons). Nothing is corrected. Output: reports/m15_vs_h1.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402

REPO = dl.DEFAULT_REPO
EXPORT = "mt5bot_export"
DEV_END = 1669852800
SEED = 20261213


def sample():
    g = pd.read_csv(MT5 / "reports" / "universe_groups.csv")
    r = pd.read_csv(MT5 / "reports" / "inventory_m15_raw.csv")
    m = r[["file_name"]].merge(g, on="file_name")
    fixed = set(m[m["group"].isin(["fx_major_minor", "index"])]["symbol"]) | {
        "XAUUSD", "XAGUSD", "SpotBrent", "SpotCrude", "BTCUSD", "ETHUSD"}
    rest = sorted(set(m["symbol"]) - fixed)
    idx = np.random.default_rng(SEED).choice(len(rest), 10, replace=False)
    drawn = [rest[i] for i in sorted(idx)]
    return m, sorted(fixed), drawn


def compare(fn):
    a = dl.load_bars(REPO, EXPORT, "M15", fn, period="development")      # bars before 2022-12-01 only
    if len(a) == 0:
        return None
    b = dl.load_bars(REPO, EXPORT, "H1", fn, period="development")
    pt = a.attrs["point"]
    t = a["time"].to_numpy()
    bucket = t - t % 3600
    df = pd.DataFrame({"b": bucket, "o": a["open"].to_numpy(), "h": a["high"].to_numpy(), "l": a["low"].to_numpy(),
                       "c": a["close"].to_numpy(), "v": a["tick_volume"].to_numpy()})
    g = df.groupby("b", sort=True)
    agg = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(),
                        "v": g["v"].sum(), "n": g["o"].size()})
    first_b, last_b = int(agg.index[0]), int(agg.index[-1])
    bt = b["time"].to_numpy()
    kb = (bt >= first_b) & (bt <= last_b)
    hb = pd.DataFrame({"o": b["open"].to_numpy()[kb], "h": b["high"].to_numpy()[kb], "l": b["low"].to_numpy()[kb],
                       "c": b["close"].to_numpy()[kb], "v": b["tick_volume"].to_numpy()[kb]}, index=bt[kb])
    dt_h1 = np.diff(bt[kb])
    out = dict(file_name=fn, point=pt, period=pd.Timestamp(first_b, unit="s").strftime("%Y-%m-%d") + ".." +
               pd.Timestamp(min(last_b, DEV_END - 1), unit="s").strftime("%Y-%m-%d"),
               h1_bars_in_overlap=len(hb), m15_hours=len(agg),
               h1_hourly_share=round(float((dt_h1 == 3600).mean()), 4) if len(dt_h1) else "",
               m15_hours_without_h1=int((~agg.index.isin(hb.index)).sum()),
               h1_without_m15=int((~hb.index.isin(agg.index)).sum()),
               m15_partial_hours=int((agg["n"] < 4).sum()))
    both = agg.join(hb, how="inner", lsuffix="_m", rsuffix="_h")
    pc = both[both["n"] < 4]
    out["partial_hours_compared"] = len(pc)
    out["partial_hours_all4_equal"] = int(((np.abs(pc[[k + "_m" for k in "ohlc"]].to_numpy() -
                                                    pc[[k + "_h" for k in "ohlc"]].to_numpy()) / pt) < 0.5).all(axis=1).sum())
    com = both[both["n"] == 4]
    out["compared_hours"] = len(com)
    if len(com) == 0:
        return out
    dif = {k: (com[k + "_m"] - com[k + "_h"]).abs() / pt for k in "ohlc"}
    exact = {k: dif[k] < 0.5 for k in "ohlc"}
    all4 = exact["o"] & exact["h"] & exact["l"] & exact["c"]
    for k in "ohlc":
        out["share_%s" % k] = round(float(exact[k].mean()), 5)
    out["share_all4"] = round(float(all4.mean()), 5)
    within1 = (dif["o"] < 1.5) & (dif["h"] < 1.5) & (dif["l"] < 1.5) & (dif["c"] < 1.5)
    out["share_all4_within_1pt"] = round(float(within1.mean()), 5)
    mx = pd.concat(dif, axis=1).max(axis=1)[~all4]
    out["n_disagree"] = int((~all4).sum())
    if len(mx):
        out["dis_median_pts"] = round(float(mx.median()), 1)
        out["dis_p95_pts"] = round(float(mx.quantile(0.95)), 1)
        out["dis_max_pts"] = round(float(mx.max()), 1)
        out["dis_median_pct_of_price"] = round(float((mx * pt / com["c_h"][~all4]).median() * 100), 5)
    yr = pd.to_datetime(com.index, unit="s").year
    out["share_all4_pre2019"] = round(float(all4[yr < 2019].mean()), 5) if (yr < 2019).any() else ""
    out["share_all4_2019_2022"] = round(float(all4[yr >= 2019].mean()), 5) if (yr >= 2019).any() else ""
    out["share_tickvol_equal"] = round(float((com["v_m"] == com["v_h"]).mean()), 5)
    return out


def main():
    m, fixed, drawn = sample()
    print("fixed", len(fixed), "drawn", drawn)
    rows = []
    for sym in fixed + drawn:
        fn = m.loc[m["symbol"] == sym, "file_name"].iloc[0]
        r = compare(fn)
        if r is None:
            r = dict(file_name=fn, note="no M15 bars before 2022-12-01")
        r.update(symbol=sym, group=m.loc[m["symbol"] == sym, "group"].iloc[0], drawn=int(sym in drawn))
        rows.append(r)
    df = pd.DataFrame(rows)
    cols = ["symbol", "file_name", "group", "drawn"] + [c for c in df.columns if c not in ("symbol", "file_name", "group", "drawn")]
    df[cols].to_csv(MT5 / "reports" / "m15_vs_h1.csv", index=False)
    print(df[cols].to_string())


if __name__ == "__main__":
    main()
