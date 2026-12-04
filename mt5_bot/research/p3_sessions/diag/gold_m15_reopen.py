"""Descriptive diagnostic for run P3-0142, not counted: XAUUSD and XAGUSD M15, discovery data
through the common loader. Mean open-to-next-open return in basis points of the M15 bars by
server time of day around the daily break (23:00-23:45, then 01:00-02:45). A bar counts only
when the next bar opens 15 minutes later, except 23:45, whose next bar is the 01:00 reopening."""
import sys
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from research.p3_sessions import libses as L
out = []
for sym in ["XAUUSD", "XAGUSD"]:
    u, st = L.prep_m15({"symbol": sym, "file_name": sym})
    t = np.asarray(u.frame["time"], "int64"); o = np.asarray(u.frame["open"], float)
    tod = (t % 86400) // 60
    dt = np.r_[(t[1:] - t[:-1]) / 60.0, np.nan]
    ret = np.r_[(o[1:] - o[:-1]) / o[:-1] * 1e4, np.nan]
    yr = pd.to_datetime(t, unit="s").year.to_numpy()
    for m in [1380, 1395, 1410, 1425, 60, 75, 90, 105, 120, 135, 150, 165]:
        want = 75.0 if m == 1425 else 15.0
        k = (tod == m) & (dt == want) & np.isfinite(ret)
        x = ret[k]
        r = {"symbol": sym, "server_time": "%02d:%02d" % (m // 60, m % 60), "n": int(k.sum()), "mean_bp": x.mean(),
             "t": x.mean() / (x.std(ddof=1) / np.sqrt(len(x))), "years": "%d-%d" % (yr[k].min(), yr[k].max())}
        out.append(r)
d = pd.DataFrame(out)
pd.set_option("display.width", 200)
print(d.round(3).to_string(index=False))
d.round(4).to_csv("research/p3_sessions/tables/diag_m15_reopen_P3-0142.csv", index=False)
