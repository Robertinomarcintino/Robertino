# -*- coding: utf-8 -*-
"""Task 2: M1 aggregated to M15 versus the existing M15 bars of the main export, DISCOVERY dates only."""
import numpy as np
import pandas as pd
from common_m1 import *  # noqa
from research.common import m1loader

def agg15(df):
    t = df["time"].values
    b = (t // 900) * 900
    starts = np.flatnonzero(np.concatenate([[True], np.diff(b) != 0]))
    ends = np.concatenate([starts[1:], [len(t)]])
    out = pd.DataFrame({"time": b[starts],
                        "open": df["open"].values[starts], "close": df["close"].values[ends - 1],
                        "high": np.maximum.reduceat(df["high"].values, starts),
                        "low": np.minimum.reduceat(df["low"].values, starts),
                        "tv": np.add.reduceat(df["tick_volume"].values, starts), "n1": ends - starts})
    return out

yr_rows, sym_rows = [], []
for sym in SYMBOLS:
    m1 = m1loader.load_m1_bars(sym, "discovery")
    pt = m1.attrs["point"]
    a = agg15(m1)
    m15 = dl.load_bars(REPO, "mt5bot_export", "M15", sym, period="discovery")
    b = m15[["time", "open", "high", "low", "close", "tick_volume"]].rename(columns={
        "open": "o2", "high": "h2", "low": "l2", "close": "c2", "tick_volume": "tv2"})
    assert abs(m15.attrs["point"] - pt) < 1e-12, (sym, m15.attrs["point"], pt)
    j = a.merge(b, on="time", how="outer", indicator=True)
    j["year"] = year_of(j["time"].values)
    both = j[j["_merge"] == "both"].copy()
    for c1, c2, nm in (("open", "o2", "o"), ("high", "h2", "h"), ("low", "l2", "l"), ("close", "close_" if False else "c2", "c")):
        both["d_" + nm] = np.rint((both[c1] - both[c2]) / pt).astype(np.int64)
    both["eq_o"] = both.d_o == 0; both["eq_h"] = both.d_h == 0; both["eq_l"] = both.d_l == 0; both["eq_c"] = both.d_c == 0
    both["ident"] = both.eq_o & both.eq_h & both.eq_l & both.eq_c
    both["maxabs"] = both[["d_o", "d_h", "d_l", "d_c"]].abs().max(axis=1)
    both["full"] = both.n1 == 15
    both["tvd"] = both.tv - both.tv2
    for y in sorted(set(j["year"])):
        jy = j[j.year == y]; by = both[both.year == y]
        nd = by[~by.ident]
        r = {"symbol": sym, "year": int(y), "m15_bars": int((jy._merge != "left_only").sum()),
             "m1agg_bars": int((jy._merge != "right_only").sum()), "both": len(by),
             "only_m15": int((jy._merge == "right_only").sum()), "only_m1agg": int((jy._merge == "left_only").sum()),
             "identical_ohlc": int(by.ident.sum()),
             "share_identical_of_both": by.ident.mean() if len(by) else np.nan,
             "share_identical_of_m15": by.ident.sum() / max(1, int((jy._merge != "left_only").sum())),
             "eq_open": int(by.eq_o.sum()), "eq_high": int(by.eq_h.sum()), "eq_low": int(by.eq_l.sum()), "eq_close": int(by.eq_c.sum()),
             "both_full15": int(by.full.sum()), "identical_full15": int((by.ident & by.full).sum()),
             "tv_equal": int((by.tvd == 0).sum()), "tv_sum_m15_both": int(by.tv2.sum()), "tv_sum_m1_both": int(by.tv.sum()),
             "tv_m1_gt_m15": int((by.tvd > 0).sum()), "tv_m1_lt_m15": int((by.tvd < 0).sum()),
             "nonident": len(nd)}
        if len(nd):
            q = nd.maxabs.quantile([.5, .9, .99])
            r.update(maxabs_pts_med=q.iloc[0], maxabs_pts_p90=q.iloc[1], maxabs_pts_p99=q.iloc[2], maxabs_pts_max=int(nd.maxabs.max()),
                     nonident_share_n1_lt15=float((nd.n1 < 15).mean()))
        yr_rows.append(r)
    nd = both[~both.ident]
    s = {"symbol": sym, "point": pt, "m15_bars": int((j._merge != "left_only").sum()), "m1agg_bars": int((j._merge != "right_only").sum()),
         "both": len(both), "only_m15": int((j._merge == "right_only").sum()), "only_m1agg": int((j._merge == "left_only").sum()),
         "identical_ohlc": int(both.ident.sum()), "share_identical_of_both": float(both.ident.mean()),
         "share_identical_of_m15": float(both.ident.sum() / (j._merge != "left_only").sum()),
         "both_full15": int(both.full.sum()), "share_identical_full15": float((both.ident & both.full).sum() / max(1, both.full.sum())),
         "tv_equal_share": float((both.tvd == 0).mean()), "tv_sum_ratio_m1_over_m15": float(both.tv.sum() / max(1, both.tv2.sum()))}
    for f in ("o", "h", "l", "c"):
        s["eq_" + f + "_share"] = float(both["eq_" + f].mean())
    if len(nd):
        for qn, qv in (("med", .5), ("p90", .9), ("p99", .99)):
            s["maxabs_pts_" + qn] = float(nd.maxabs.quantile(qv))
        s["maxabs_pts_max"] = int(nd.maxabs.max())
        # which side is more extreme where high/low differ (counts only)
        s["nonident_high_m1_gt"] = int((nd.d_h > 0).sum()); s["nonident_high_m1_lt"] = int((nd.d_h < 0).sum())
        s["nonident_low_m1_gt"] = int((nd.d_l > 0).sum()); s["nonident_low_m1_lt"] = int((nd.d_l < 0).sum())
    sym_rows.append(s)
    print(sym, s["share_identical_of_both"], s["only_m15"], s["only_m1agg"], flush=True)
pd.DataFrame(yr_rows).to_csv(TABLES / "m15_vs_m1_by_year.tsv", sep="\t", index=False)
pd.DataFrame(sym_rows).to_csv(TABLES / "m15_vs_m1_by_symbol.tsv", sep="\t", index=False)
write_meta("compare_m15")
