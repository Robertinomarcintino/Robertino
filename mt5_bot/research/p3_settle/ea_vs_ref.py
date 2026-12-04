# -*- coding: utf-8 -*-
"""Compare the EA's tester run (sessions.tsv) with the research reference trades of §3as
(ref_trades_cocoa.csv.gz, definition DC x SW x XC, discovery dates only). Session by session."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
r = pd.read_csv("research/p3_settle/ref_trades_cocoa.csv.gz", comment="#")
s = pd.read_csv(folder / "sessions.tsv", sep="\t")
s["session_date"] = pd.to_datetime(s.close_time, unit="s").dt.strftime("%Y-%m-%d")
s = s[(s.close_time > 0)].drop_duplicates("session_date", keep="last")
m = r.merge(s, on="session_date", how="inner", suffixes=("_ref", "_ea"))
m = m[m.session_date <= "2021-12-31"]
m["spike_epoch_ref"] = (pd.to_datetime(m.spike_time) - pd.Timestamp("1970-01-01")).dt.total_seconds()
m["same_close"] = m.L_epoch == m.close_time
m["same_spike"] = m.spike_epoch_ref == m.spike_bar_time
ea_dir = np.where(m.action == "enter_long", 1, np.where(m.action == "enter_short", -1, 0))
m["ea_dir"] = np.where(m.direction != 0, m.direction, ea_dir)
m["same_dir"] = m.direction_DC == m.ea_dir
both = m[(m.traded) & (m.action.isin(["enter_long", "enter_short"]))].copy()
both["same_entry_bar"] = both.entry_epoch == (both.entry_time_ea // 60) * 60
both["entry_price_diff"] = both.entry_price - both.entry_fill
both["same_swing_bar"] = (pd.to_datetime(both.swing_bar_time_ref) - pd.Timestamp("1970-01-01")).dt.total_seconds() == both.swing_bar_time_ea
both["stop_diff"] = both.stop_price_ea - both.stop_price_ref
res = {
    "sessions in both (to 2021-12-31)": len(m),
    "same close time": int(m.same_close.sum()),
    "close differs by (minutes, most frequent)": ((m.L_epoch - m.close_time) / 60).value_counts().head(4).to_dict(),
    "same spike bar": int(m.same_spike.sum()),
    "same direction (all sessions with a spike in both)": int(m.same_dir.sum()),
    "same direction among sessions with the same spike bar": int(m[m.same_spike].same_dir.sum()),
    "sessions with the same spike bar": int(m.same_spike.sum()),
    "ref traded": int(m.traded.sum()),
    "EA entered": int(m.action.isin(["enter_long", "enter_short"]).sum()),
    "EA actions where ref traded": m[m.traded].action.value_counts().to_dict(),
    "both traded": len(both),
    "both: same direction": int((both.direction_DC == both.ea_dir).sum()),
    "both: same entry bar": int(both.same_entry_bar.sum()),
    "both: same swing bar": int(both.same_swing_bar.sum()),
    "both: entry price EA minus ref, median / abs median": (float(both.entry_price_diff.median()), float(both.entry_price_diff.abs().median())),
    "both: stop price EA minus ref, share within 0.5": float((both.stop_diff.abs() <= 0.5).mean()),
    "ref spread entry bar (price units) median": float(both.spread_entry_bar.median()),
    "EA spread at entry (price units) median": float(both.spread_points_at_entry.median() * 0.1),
}
out.mkdir(parents=True, exist_ok=True)
pd.Series({k: str(v) for k, v in res.items()}).to_csv(out / ("ea_%s_vs_ref.csv" % folder.name), header=["value"])
for k, v in res.items():
    print(k, ":", v)
