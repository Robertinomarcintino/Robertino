# -*- coding: utf-8 -*-
"""s3as part 1 (description, not counted): legs of the session after the spike in D, by direction rule; agreement of the rules; cost of a round trip. RD-14."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_settle import settle as ST
from research.p3_settle import common_st as CS

LEGS = ["L1_closeP1_to_lastclose", "L2_lastclose_to_nextopen", "L3_15min", "L3_60min", "L3_spike", "L3_lastbar", "L3b_15min", "L3b_60min", "L3b_spike", "L3b_lastbar", "L4_entry_to_nextclose"]
RULES4 = ("DC", "DP", "DH", "DD")
RV_CLASSES = ("<3", "3-6", ">=6", "undefined")
CL_CLASSES = ("<0.05D", "0.05-0.15D", ">=0.15D")
PAIRS = (("DC", "DP"), ("DC", "DH"), ("DC", "DD"), ("DP", "DH"), ("DP", "DD"), ("DH", "DD"))


def legs_frame(sd: CS.Sym) -> pd.DataFrame:
    """one row per tradable session: session facts and the raw price moves of every leg (not yet signed, not yet in D)."""
    ok = sd.ok().copy()
    t, o, c = sd.t, sd.o, sd.c
    p, E, nS, nE, e, p2 = (ok[k].to_numpy() for k in ("p", "E", "nS", "nE", "e", "p2"))
    nxt_valid = (nE - nS + 1) >= ST.MIN_BARS
    L = {k: np.full(len(ok), np.nan) for k in LEGS}
    for i in range(len(ok)):
        L["L1_closeP1_to_lastclose"][i] = c[E[i]] - c[p[i] + 1]
        L["L2_lastclose_to_nextopen"][i] = o[nS[i]] - c[E[i]]
        L["L4_entry_to_nextclose"][i] = c[nE[i]] - o[e[i]]
        if not nxt_valid[i]:
            continue
        ts = t[nS[i]:nE[i] + 1]
        ends = {}
        for nm, sec in (("15min", 900), ("60min", 3600)):
            k = int(np.searchsorted(ts, ts[0] + sec, side="left"))
            ends[nm] = o[nS[i] + k] if k < len(ts) else np.nan
        ends["spike"] = o[p2[i]] if p2[i] >= 0 else np.nan
        ends["lastbar"] = c[nE[i]]
        for pre, start in (("L3_", o[nS[i]]), ("L3b_", o[nS[i] + 1] if nE[i] > nS[i] else np.nan)):
            for nm in ("15min", "60min", "spike", "lastbar"):
                L[pre + nm][i] = ends[nm] - start
    out = ok[["symbol", "q", "Lt", "year", "part", "D", "rv", "cluster", "DC", "DP", "DH", "DD", "t_entry", "e", "status"]].copy()
    for k in LEGS:
        out[k] = L[k]
    rv = out["rv"].to_numpy()
    out["rv_class"] = np.select([np.isnan(rv), rv < 3, rv < 6], ["undefined", "<3", "3-6"], default=">=6")
    cl = out["cluster"].abs() / out["D"]
    out["cl_class"] = np.where(cl.isna(), "undefined", np.where(cl < 0.05, "<0.05D", np.where(cl < 0.15, "0.05-0.15D", ">=0.15D")))
    return out


def moments(x) -> dict:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return {"n": 0, "share_follow": np.nan, "mean_D": np.nan, "std_D": np.nan, "t": np.nan}
    sd = float(x.std(ddof=1)) if n > 1 else np.nan
    t = float(x.mean() / (sd / np.sqrt(n))) if (n > 1 and sd and sd > 0) else np.nan
    return {"n": n, "share_follow": float((x > 0).mean()), "mean_D": float(x.mean()), "std_D": sd, "t": t}


def group_defs(sub: pd.DataFrame, rule: str) -> list:
    d = sub[rule]
    out = [("all", "all", sub)]
    out += [("year", str(y), g) for y, g in sub.groupby("year")]
    out += [("side", "long", sub[d > 0]), ("side", "short", sub[d < 0])]
    out += [("rv_class", k, sub[sub["rv_class"] == k]) for k in RV_CLASSES]
    out += [("cluster_class", k, sub[sub["cl_class"] == k]) for k in CL_CLASSES]
    return out


def legs_table(lf: pd.DataFrame, part: str, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        base = lf[(lf["symbol"].isin(syms)) & (lf["part"] == part)]
        for rule in RULES4:
            sub = base[base[rule] != 0]
            for by, val, g in group_defs(sub, rule):
                for leg in LEGS:
                    x = g[leg] * g[rule] / g["D"]
                    rows.append({"unit": unit, "part": part, "rule": rule, "by": by, "value": val, "leg": leg, "sessions": len(g), **moments(x)})
        # the disagreement sets: DC against the day (DD)
        sub = base[(base["DC"] != 0) & (base["DD"] != 0) & (base["DC"] != base["DD"])]
        for lab, rule in (("DC|DC!=DD", "DC"), ("DD|DC!=DD", "DD")):
            for leg in LEGS:
                x = sub[leg] * sub[rule] / sub["D"]
                rows.append({"unit": unit, "part": part, "rule": lab, "by": "all", "value": "all", "leg": leg, "sessions": len(sub), **moments(x)})
        sub = base[(base["DC"] != 0) & (base["DD"] != 0) & (base["DC"] == base["DD"])]
        for leg in LEGS:
            x = sub[leg] * sub["DC"] / sub["D"]
            rows.append({"unit": unit, "part": part, "rule": "DC|DC==DD", "by": "all", "value": "all", "leg": leg, "sessions": len(sub), **moments(x)})
    return pd.DataFrame(rows)


def agreement_table(lf: pd.DataFrame, part: str, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        b = lf[(lf["symbol"].isin(syms)) & (lf["part"] == part)]
        rows.append({"unit": unit, "part": part, "pair": "sessions", "n_both_defined": len(b), "share_agree": np.nan})
        for a_, b_ in PAIRS:
            m = (b[a_] != 0) & (b[b_] != 0)
            rows.append({"unit": unit, "part": part, "pair": "%s=%s" % (a_, b_), "n_both_defined": int(m.sum()), "share_agree": float((b.loc[m, a_] == b.loc[m, b_]).mean()) if m.any() else np.nan})
        m = (b[list(RULES4)] != 0).all(axis=1)
        agree = (b.loc[m, "DC"] == b.loc[m, "DP"]) & (b.loc[m, "DC"] == b.loc[m, "DH"]) & (b.loc[m, "DC"] == b.loc[m, "DD"])
        rows.append({"unit": unit, "part": part, "pair": "all four", "n_both_defined": int(m.sum()), "share_agree": float(agree.mean()) if m.any() else np.nan})
    return pd.DataFrame(rows)


def cost_frame(sd: CS.Sym, ph: dict) -> pd.DataFrame:
    """per tradable session, per direction rule with a direction, per stop: cost of one round trip (cost-model spread at the entry bar + commission) in D and in R,
    and the same from the bars' own `spread` field at the entry bar in symbol-years where the field is not a placeholder (RD-14)."""
    ok = sd.ok()
    rows = []
    for r in ok.itertuples(index=False):
        e = r.e
        lv = {k: getattr(r, k) for k in ("ses_hi", "ses_lo", "sw_hi", "sw_lo")}
        f_ok = not ph.get((sd.sym, int(r.year)), True)
        fld = float(sd.field[e]) * sd.point if f_ok else np.nan
        for rule in RULES4:
            side = int(getattr(r, rule))
            if side == 0:
                continue
            fill = sd.o[e] + sd.sp[e] if side > 0 else sd.o[e]
            for kind in ST.STOPS:
                stop = ST.stop_level(kind, side, fill, r.D, lv)
                dist = side * (fill - stop)
                valid = dist > 0
                c_m = sd.sp[e] + sd.comm
                c_f = fld + sd.comm
                rows.append({"symbol": sd.sym, "part": r.part, "year": r.year, "rule": rule, "stop": kind, "valid": valid, "dist_D": dist / r.D if valid else np.nan,
                             "cost_D": c_m / r.D, "cost_R": c_m / dist if valid else np.nan, "cost_D_field": c_f / r.D if f_ok else np.nan, "cost_R_field": c_f / dist if (valid and f_ok) else np.nan})
    return pd.DataFrame(rows)


def cost_table(cf: pd.DataFrame, part: str, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        b = cf[(cf["symbol"].isin(syms)) & (cf["part"] == part)]
        for (rule, stop), g in b.groupby(["rule", "stop"]):
            rows.append({"unit": unit, "part": part, "rule": rule, "stop": stop, "sessions": len(g), "stop_not_beyond_entry": int((~g["valid"]).sum()), "mean_stop_distance_D": float(g["dist_D"].mean()),
                         "cost_model_cost_D_mean": float(g["cost_D"].mean()), "cost_model_cost_R_mean": float(g["cost_R"].mean()), "cost_model_cost_R_median": float(g["cost_R"].median()),
                         "n_with_real_field": int(g["cost_D_field"].notna().sum()), "field_cost_D_mean": float(g["cost_D_field"].mean()) if g["cost_D_field"].notna().any() else np.nan,
                         "field_cost_R_mean": float(g["cost_R_field"].mean()) if g["cost_R_field"].notna().any() else np.nan})
    return pd.DataFrame(rows)
