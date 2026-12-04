# -*- coding: utf-8 -*-
"""Independent re-computation (plain pandas / python loops, no numba, no shared code with trend.py except the naive trade loop of the tests) of the TA state, the
E0 entries and the X5 / XT / X2 trades of one real instrument and timeframe, compared with the production kernel. Discovery data only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.tests.test_p3_trend import naive  # noqa: E402


def check(symbol, tf):
    st, _ = C.cost_tables()
    g = C.universe_table().set_index("symbol")
    row = {"symbol": symbol, "file_name": g.loc[symbol, "file_name"]}
    u = V.prep_unit(row, tf, st)
    d1 = H.load_unit(row["file_name"], "D1")
    # independent TA state, daily
    c = d1["close"]
    e = c.ewm(span=50, adjust=False, min_periods=50).mean()
    up = (c > e) & (e > e.shift(10))
    dn = (c < e) & (e < e.shift(10))
    state = pd.Series(np.where(up, 1, np.where(dn, -1, 0)), index=d1["time"].to_numpy() + 86400)      # known from the end of the daily bar
    tr = pd.concat([d1["high"] - d1["low"], (d1["high"] - c.shift()).abs(), (d1["low"] - c.shift()).abs()], axis=1).max(axis=1)
    tr.iloc[0] = d1["high"].iloc[0] - d1["low"].iloc[0]
    D = pd.Series(tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy(), index=d1["time"].to_numpy() + 86400)
    t = u.t
    day = t // 86400
    first = np.nonzero(np.r_[True, day[1:] != day[:-1]])[0]
    exp_start, exp_side, exp_D = [], [], []
    for j in first:
        k = state.index.searchsorted(t[j], side="right") - 1          # last daily bar with end <= bar open
        if j >= 1 and k >= 0 and state.iloc[k] != 0 and np.isfinite(D.iloc[k]) and D.iloc[k] > 0:
            exp_start.append(j)
            exp_side.append(int(state.iloc[k]))
            exp_D.append(float(D.iloc[k]))
    dr = T.daily_arrays(d1)
    kd = T.completed_index(t, dr["time"])
    dayidx, last, fb = T.day_structure(t)
    sg = T.build_signals("TA", "E0", t, u.o, u.h, u.l, u.c, u.ok, dr, kd, dayidx, fb, np.full(len(t), np.nan))
    keep = sg["start"] >= 1
    ok1 = list(sg["start"][keep]) == exp_start and list(sg["side"][keep]) == exp_side and np.allclose(sg["D"][keep], exp_D)
    # trades: compare production kernel with the naive loop
    n_ok = n_bad = 0
    for ex in T.EXITS:
        for sd in T.STOPS:
            kend = T.exit_bars(sg["start"], dayidx, last, T.EXIT_DAYS[ex])
            stt, ie, ix, fill, dist, xpx, rs = T.run_z(u.o, u.h, u.l, u.c, u.sp, u.ok, sg, sd, T.EXIT_MODE[ex], kend)
            free = -1
            for s, j in enumerate(sg["start"]):
                if j <= free or j < 1 or kend[s] < j or not u.ok[j]:
                    if stt[s] == 0:
                        n_bad += 1
                    continue
                res = naive(u.o, u.h, u.l, u.c, u.sp, j, int(sg["side"][s]), float(sg["D"][s]), sd, ex, kend[s])
                good = stt[s] == 0 and ix[s] == res[0] and abs(xpx[s] - res[1]) < 1e-9
                n_ok += good
                n_bad += not good
                free = res[0]
    return symbol, tf, ok1, len(exp_start), n_ok, n_bad


if __name__ == "__main__":
    for sym, tf in (("XAUUSD", "H1"), ("SpotCrude", "H4"), ("GER40", "H1"), ("NAS100", "H4")):
        print(check(sym, tf))
