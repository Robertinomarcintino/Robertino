# -*- coding: utf-8 -*-
"""Tick-volume profile by minute of the server day, discovery 1-minute bars. Structure only:
tick volumes and counts, no prices, no returns. Not counted toward N (description).

Per symbol: median and mean tick volume of each minute of the day over the sessions that have that
minute; for every session the minute with the highest tick volume inside the last 180 minutes
before the session's last bar; the ratio of the 1-minute volume to the median of the 60 minutes
before it, for each minute of the day (median over sessions)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.common import m1loader, runlog  # noqa: E402

SYMBOLS = ["Cocoa", "Coffee", "Sugar", "Cotton", "LDSugar"]
OUT = Path(__file__).resolve().parent / "tables"


def main():
    dh = m1loader.m1_data_hash()
    run = runlog.new_run("P3", script="research/p1_m1/volume_profile.py", data_hash=dh,
                         export_name="mt5bot_export_m1")
    rid = run.run_id
    prof_rows, peak_rows = [], []
    for sym in SYMBOLS:
        df = m1loader.load_m1_bars(sym, period="discovery")
        cols = {c.lower(): c for c in df.columns}
        t = df[cols.get("time", "time")].to_numpy().astype(np.int64)
        v = df[[c for c in df.columns if "tick" in c.lower() or c.lower() in ("volume", "tickvol")][0]].to_numpy().astype(np.float64)
        sid, first, last = m1loader.sessions(t)
        mod = ((t % 86400) // 60).astype(np.int64)
        year = pd.to_datetime(t, unit="s").year.to_numpy()
        d = pd.DataFrame({"t": t, "v": v, "sid": sid, "mod": mod, "year": year})
        # ratio of each bar's volume to the median of the 60 bars before it in the same session
        d["base"] = d.groupby("sid")["v"].transform(lambda s: s.shift(1).rolling(60, min_periods=30).median())
        d["ratio"] = d["v"] / d["base"]
        for half, sub in (("all", d), ("2017-2019", d[d.year <= 2019]), ("2020-2021", d[d.year >= 2020])):
            g = sub.groupby("mod")
            p = pd.DataFrame({"sessions": g["v"].size(), "median_tickvol": g["v"].median(), "mean_tickvol": g["v"].mean(),
                              "median_ratio_to_prev60": g["ratio"].median(),
                              "share_ratio_ge2": g["ratio"].apply(lambda s: float((s >= 2).mean())),
                              "share_ratio_ge3": g["ratio"].apply(lambda s: float((s >= 3).mean()))}).reset_index()
            p.insert(0, "years", half); p.insert(0, "symbol", sym)
            p["time_of_day"] = ["%02d:%02d" % (m // 60, m % 60) for m in p["mod"]]
            prof_rows.append(p)
        # per session: minute of the highest volume within the last 180 minutes
        for s, sub in d.groupby("sid"):
            if len(sub) < 200:
                continue
            tl = sub["t"].iloc[-1]
            w = sub[sub["t"] > tl - 180 * 60]
            i = w["v"].idxmax()
            peak_rows.append({"symbol": sym, "year": int(sub["year"].iloc[-1]), "last_bar_mod": int(sub["mod"].iloc[-1]),
                              "peak_mod": int(w.loc[i, "mod"]), "minutes_before_last_bar": int((tl - w.loc[i, "t"]) // 60)})
    prof = pd.concat(prof_rows, ignore_index=True)
    peak = pd.DataFrame(peak_rows)
    OUT.mkdir(exist_ok=True)
    f1 = OUT / ("volprofile_%s_by_minute.csv" % rid); prof.to_csv(f1, index=False)
    pk = peak.groupby(["symbol", "peak_mod"]).size().rename("sessions").reset_index()
    pk["share"] = pk["sessions"] / pk.groupby("symbol")["sessions"].transform("sum")
    pk["time_of_day"] = ["%02d:%02d" % (m // 60, m % 60) for m in pk["peak_mod"]]
    f2 = OUT / ("volprofile_%s_peak_minute.csv" % rid); pk.to_csv(f2, index=False)
    runlog.finish_run(run, outputs=[str(f1), str(f2)], notes="m1 rules: %s" % (m1loader.M1_RULES,))
    print("RUN", rid, "m1 data hash", dh[:16])
    for sym in SYMBOLS:
        a = prof[(prof.symbol == sym) & (prof.years == "all")].sort_values("median_tickvol", ascending=False).head(6)
        print(sym, "minutes with the highest median tick volume:")
        print(a[["time_of_day", "sessions", "median_tickvol", "median_ratio_to_prev60", "share_ratio_ge2", "share_ratio_ge3"]].to_string(index=False))
        b = pk[pk.symbol == sym].sort_values("share", ascending=False).head(6)
        print(" peak minute of the last 180 min:", "; ".join("%s %.1f%%" % (r.time_of_day, 100 * r.share) for r in b.itertuples()),
              "| sessions", int(pk[pk.symbol == sym].sessions.sum()))


if __name__ == "__main__":
    main()
