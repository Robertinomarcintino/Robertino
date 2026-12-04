"""Descriptive diagnostic for run P3-0142 (gold overnight), not counted, no trading rule.
XAUUSD H1, discovery data through the common loader. Per server hour: bars, mean spread of
the bar (points), mean open-to-next-open return in basis points with its t, 2016-2018 and by year."""
import sys
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from research.p3_sessions import libses as L

row = {"symbol": "XAUUSD", "file_name": "XAUUSD"}
p = L.prep_ag(row)
u = p["u"]
f = u.frame.copy()
print("columns", list(f.columns)[:12], "rows", len(f), "first", f.iloc[0, 0] if "time" in f.columns else f.index[0])
t = pd.Series(pd.to_datetime(f["time"].to_numpy(), unit="s"))
print("unit fields", [a for a in dir(u) if not a.startswith("_")])
o = f["open"].to_numpy(float)
nxt = np.r_[o[1:], np.nan]
dt_next = np.r_[(t.values[1:] - t.values[:-1]) / np.timedelta64(1, "h"), np.nan]
ret = (nxt - o) / o * 1e4
df = pd.DataFrame({"hour": t.dt.hour.values, "year": t.dt.year.values, "ret": ret, "gap_h": dt_next,
                   "spread": np.asarray(u.sp, float) if hasattr(u, "sp") else np.nan})
df = df[np.isfinite(df.ret)]
def tt(x):
    x = x[np.isfinite(x)]
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
g = df.groupby("hour").agg(n=("ret", "size"), spread=("spread", "mean"), next_gap_h=("gap_h", "mean"),
                           bp=("ret", "mean"), t=("ret", tt))
for y in sorted(df.year.unique()):
    g["bp_%d" % y] = df[df.year == y].groupby("hour").ret.mean()
pd.set_option("display.width", 200)
print(g.round(2).to_string())
w = df[(df.hour >= 1) & (df.hour <= 9)]
print("hours 1-9 sum of means bp", round(g.loc[1:9, "bp"].sum(), 2), "| hours 2-9", round(g.loc[2:9, "bp"].sum(), 2),
      "| hour 1 alone", round(g.loc[1, "bp"], 2), "| all 24h", round(g.bp.sum(), 2))
g.round(4).to_csv("research/p3_sessions/tables/diag_gold_hours_P3-0142.csv")
