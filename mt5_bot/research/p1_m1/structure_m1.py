# -*- coding: utf-8 -*-
"""Task 3: structure of the M1 history (counts and tick volumes only, all pre-sealed bars)."""
import numpy as np
import pandas as pd
from common_m1 import *  # noqa
from research.common import m1loader

def hhmm(m):
    return "%02d:%02d" % (m // 60, m % 60)

sess_rows, tod_rows, spr_rows, tv_rows, wd_rows = [], [], [], [], []
for sym in SYMBOLS:
    df = m1loader.load_m1_bars(sym, "structure")           # time only: sealed refused, structure period
    raw = raw_m1(sym)
    t = raw["time"]; tv = raw["tick_volume"]; sp = raw["spread"]
    assert int(t.max()) < dl.SEALED_FROM and len(df) == len(t)
    sid, first, last = m1loader.sessions(t, 45)
    ns = len(first)
    ft, lt = t[first], t[last]
    syear = year_of(ft)
    nbars = last - first + 1
    span = (lt - ft) // 60 + 1
    d = np.diff(t)
    inside = np.zeros(len(t), bool)
    # gap inside session = gap between consecutive bars of the same session
    same = sid[1:] == sid[:-1]
    hole = same & (d > 60)
    hole_sess = sid[1:][hole]
    holes_per_sess = np.bincount(hole_sess, minlength=ns)
    missing_per_sess = np.bincount(hole_sess, weights=(d[hole] // 60 - 1), minlength=ns)
    day_first = ft // 86400
    S = pd.DataFrame({"year": syear, "day": day_first, "nbars": nbars, "span": span, "holes": holes_per_sess,
                      "missing": missing_per_sess, "ft": (ft % 86400) // 60, "lt": (lt % 86400) // 60,
                      "wd_first": ((ft // 86400) + 4) % 7, "single": nbars == 1})
    # weekday of epoch day 0 (1970-01-01) is Thursday = 3 when Monday = 0
    S["wd_first"] = ((ft // 86400) + 3) % 7
    bar_year = syear[sid]
    bar_wd = ((t // 86400) + 3) % 7
    bar_day = t // 86400
    B = pd.DataFrame({"year": bar_year, "wd": bar_wd, "day": bar_day, "sp": sp})
    gaps_year = S.groupby("year").size()          # a session start after a >=45 min gap (first session of the file included)
    for y, g in S.groupby("year"):
        b = B[B.year == y]
        per_day = g.groupby("day").size()
        r = {"symbol": sym, "year": int(y), "bars": len(b), "days_with_bars": int(b.day.nunique()),
             "sessions": len(g), "gaps_ge45": len(g) - (1 if y == S.year.iloc[0] else 0),
             "sessions_per_day_with_bars": len(g) / max(1, b.day.nunique()),
             "days_with_session_start": int(len(per_day)),
             "share_days_1_start": float((per_day == 1).mean()), "share_days_2_starts": float((per_day == 2).mean()),
             "share_days_3plus_starts": float((per_day >= 3).mean()), "max_starts_one_day": int(per_day.max()),
             "single_bar_sessions": int(g.single.sum()), "median_session_bars": float(g.nbars.median()),
             "median_session_minutes_span": float(g.span.median()),
             "bars_share_of_minutes_in_sessions": float(g.nbars.sum() / g.span.sum()),
             "holes_inside_sessions": int(g.holes.sum()), "missing_minutes_inside_sessions": int(g.missing.sum()),
             "sessions_with_a_hole_share": float((g.holes > 0).mean())}
        for w in range(7):
            r["wd%d_bar_share" % w] = float((b.wd == w).mean())
        r["wd_session_start_shares"] = ";".join("%d:%.3f" % (w, (g.wd_first == w).mean()) for w in range(7) if (g.wd_first == w).any())
        sess_rows.append(r)
        for kind, col in (("first_bar", "ft"), ("last_bar", "lt")):
            vc = g[col].value_counts()
            for rank, (v, c) in enumerate(vc.head(3).items(), 1):
                tod_rows.append({"symbol": sym, "year": int(y), "kind": kind, "rank": rank, "time_of_day": hhmm(int(v)),
                                 "sessions": int(c), "share": c / len(g), "distinct_times": int(len(vc))})
        vc = b.sp.value_counts()
        r2 = {"symbol": sym, "year": int(y), "bars": len(b), "distinct_values": int(len(vc)), "zero_share": float((b.sp == 0).mean())}
        for rank, (v, c) in enumerate(vc.head(3).items(), 1):
            r2["top%d_value" % rank] = int(v); r2["top%d_share" % rank] = c / len(b)
        r2["min"] = int(b.sp.min()); r2["max"] = int(b.sp.max()); r2["median"] = float(b.sp.median())
        spr_rows.append(r2)
    # tick volume around open and close, per session start year
    off_o = (t - ft[sid]) // 60
    off_c = (lt[sid] - t) // 60
    for side, off in (("open", off_o), ("close", off_c)):
        m = off < 30
        X = pd.DataFrame({"year": bar_year[m], "k": off[m], "tv": tv[m]})
        g = X.groupby(["year", "k"])["tv"].agg(["size", "median"]).reset_index()
        g.insert(0, "side", side); g.insert(0, "symbol", sym)
        g.columns = ["symbol", "side", "year", "minute_in_session", "n_sessions_with_bar", "median_tick_volume"]
        tv_rows.append(g)
    print(sym, ns, flush=True)
pd.DataFrame(sess_rows).to_csv(TABLES / "sessions_by_year.tsv", sep="\t", index=False)
pd.DataFrame(tod_rows).to_csv(TABLES / "session_open_close_times.tsv", sep="\t", index=False)
pd.DataFrame(spr_rows).to_csv(TABLES / "spread_field_by_year.tsv", sep="\t", index=False)
pd.concat(tv_rows).to_csv(TABLES / "tickvol_open_close_30min.tsv", sep="\t", index=False)
write_meta("structure_m1")
