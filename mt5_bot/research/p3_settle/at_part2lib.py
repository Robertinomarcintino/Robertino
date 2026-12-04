# -*- coding: utf-8 -*-
"""s3at part 2 (counted): 672 definitions = 7 stops x 4 targets x 3 break-even x 2 sides (with / against) x 2 session sets (all / large) x 2 units. Readings RT-8 .. RT-14."""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_settle import at_part1lib as P1
from research.p3_settle import common_st as CS
from research.p3_settle import settle_at as AT
from research.p3_setups.sim import stats

TF, TRACK = "M1", "m1"
KEYS3 = list(itertools.product(AT.STOPS, AT.TARGETS, AT.BES))          # 84 rule combinations
KINDS2 = ("with", "against")
SESS = ("all", "large")
UNITS = CS.UNITS                                                        # cocoa, soft


def vid(kind, sess, stop, tgt, be, unit):
    return "SAT-%s-%s-%s-%s-%s-M1-%s" % (kind, sess, stop, tgt, be, unit)


def all_definitions():
    return [(k, s, st, tg, be, u) for u in UNITS for k in KINDS2 for s in SESS for (st, tg, be) in KEYS3]


# ------------------------------------------------------------------------------------------ simulation
def simulate_symbol(sd: CS.Sym, pop: pd.DataFrame) -> pd.DataFrame:
    """one frame for the symbol: a row per (stop, target, break-even, kind) x session with a trade valid in the net and the zero-cost pass. Columns include the net R of the same session on both sides (R_altL, R_altS)."""
    n = len(pop)
    dc = pop["DC"].to_numpy().astype(np.int64)
    large = pop["large"].to_numpy(bool)
    D = pop["D"].to_numpy(float)
    e, nS, E = (pop[k].to_numpy().astype(np.int64) for k in ("e", "nS", "E"))
    t_entry = sd.t[e]
    t_first = sd.t[nS]
    wd = (t_entry // 86400 + 3) % 7
    frames = []
    for (st, tg, be) in KEYS3:
        g = {}
        for cost in ("net", "zero"):
            sp = sd.sp if cost == "net" else sd.zero
            comm = sd.comm if cost == "net" else 0.0
            for side in (1, -1):
                g[(cost, side)] = AT.simulate_at(sd.o, sd.h, sd.l, sd.c, sp, comm, pop, st, AT.TARGETS[tg], AT.BES[be], side)
        for kind in KINDS2:
            side = dc if kind == "with" else -dc
            pk = lambda cost, key: np.where(side > 0, g[(cost, 1)][key], g[(cost, -1)][key])      # noqa: E731
            valid = pk("net", "valid").astype(bool) & pk("zero", "valid").astype(bool)
            idx = np.flatnonzero(valid)
            if not len(idx):
                continue
            ix = pk("net", "ix")[idx].astype(np.int64)
            reason = pk("net", "reason")[idx].astype(int)
            t_exit = sd.t[ix]
            first5 = (t_exit >= t_first[idx]) & (t_exit - t_first[idx] < 300)
            f = pd.DataFrame({"symbol": sd.sym, "kind": kind, "stop": st, "target": tg, "be": be, "q": pop["q"].to_numpy()[idx], "part": pop["part"].to_numpy()[idx], "year": pop["year"].to_numpy()[idx],
                              "large": large[idx], "side": side[idx], "t_entry": t_entry[idx], "t_exit": t_exit, "D": D[idx], "dist_D": pk("net", "dist")[idx] / D[idx], "reason": reason, "amb": pk("net", "amb")[idx].astype(int),
                              "R_net": pk("net", "R")[idx], "R_zero": pk("zero", "R")[idx], "D_net": pk("net", "pnl")[idx] / D[idx], "D_zero": pk("zero", "pnl")[idx] / D[idx],
                              "R_altL": np.where(g[("net", 1)]["valid"], g[("net", 1)]["R"], np.nan)[idx], "R_altS": np.where(g[("net", -1)]["valid"], g[("net", -1)]["R"], np.nan)[idx],
                              "weekday": wd[idx], "first5_after_reopen": first5, "exit_after_entry_session": t_exit > sd.t[E[idx]]})
            frames.append(f)
    return pd.concat(frames, ignore_index=True)


def split_frames(trades: pd.DataFrame) -> dict:
    """{(stop, target, be, kind): frame}"""
    return {k: g for k, g in trades.groupby(["stop", "target", "be", "kind"], sort=False)}


def cell_trades(fr: dict, kind, sess, st, tg, be, unit) -> pd.DataFrame:
    g = fr[(st, tg, be, kind)]
    m = g["symbol"].isin(UNITS[unit]).to_numpy().copy()
    if sess == "large":
        m &= g["large"].to_numpy()
    return g[m]


# ------------------------------------------------------------------------------------------ statistics
def results_table(fr: dict, rcol: str) -> pd.DataFrame:
    rows = []
    for (kind, sess, st, tg, be, unit) in all_definitions():
        g = cell_trades(fr, kind, sess, st, tg, be, unit)
        a = {"t_entry": g["t_entry"].to_numpy(), "t_exit": g["t_exit"].to_numpy(), "r": g[rcol].to_numpy(float), "side": g["side"].to_numpy(),
             "inst": pd.factorize(g["symbol"])[0], "stop_a": g["dist_D"].to_numpy(float), "floor": np.zeros(len(g))}
        for rr in stats.definition_rows(a, CS.BOUNDARY):
            rows.append({"tf": TF, "track": TRACK, "group": unit, "cell": "%s:%s" % (TRACK, unit), "setup": "%s-%s" % (kind, sess), "filter": st, "exit": "%s-%s" % (tg, be),
                         "variant_id": vid(kind, sess, st, tg, be, unit), **rr})
    return pd.DataFrame(rows)


def wide_with_zero(res_net, res_zero):
    wide, wide0 = stats.wide_table(res_net), stats.wide_table(res_zero)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "n_all", "mean_r_all", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B"]]
    zc = zc.rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    w = wide.merge(zc, on="variant_id", how="left")
    parts = w["variant_id"].str.extract(r"^SAT-(with|against)-(all|large)-(\w+)-(T\d+)-(B\d+)-M1-(\w+)$")
    w["kind"], w["sessions"], w["stop"], w["target"], w["be"], w["unit"] = (parts[i] for i in range(6))
    return w


def pooled_table(fr: dict, part: str) -> pd.DataFrame:
    """per definition, part (A or B) and side: n, means in R and D net and zero, shares by exit reason, ambiguous bars, I-029 windows."""
    rows = []
    for (kind, sess, st, tg, be, unit) in all_definitions():
        g0 = cell_trades(fr, kind, sess, st, tg, be, unit)
        g0 = g0[g0["part"] == part]
        for side, g in (("both", g0), ("long", g0[g0["side"] > 0]), ("short", g0[g0["side"] < 0])):
            n = len(g)
            r = g["reason"].to_numpy()
            row = {"variant_id": vid(kind, sess, st, tg, be, unit), "unit": unit, "kind": kind, "sessions": sess, "stop": st, "target": tg, "be": be, "part": part, "side": side, "n": n}
            if n:
                row.update({"mean_R_net": g["R_net"].mean(), "mean_R_zero": g["R_zero"].mean(), "mean_D_net": g["D_net"].mean(), "mean_D_zero": g["D_zero"].mean(), "median_R_net": g["R_net"].median(),
                            "win_rate_net": (g["R_net"] > 0).mean(), "mean_dist_D": g["dist_D"].mean(),
                            "share_stop": ((r == 1) | (r == 2)).mean(), "share_target": (r == 3).mean(), "share_be_stop": ((r == 4) | (r == 5)).mean(), "share_time": (r == 0).mean(),
                            "share_gap_exit": ((r == 2) | (r == 5)).mean(), "share_ambiguous_stop_target_bar": g["amb"].mean(),
                            "share_stop_or_be_first5min_after_reopen": (g["first5_after_reopen"] & np.isin(r, (1, 2, 4, 5))).mean(), "share_target_first5min_after_reopen": (g["first5_after_reopen"] & (r == 3)).mean(),
                            "mean_R_always_long_same_sessions": g["R_altL"].mean(), "mean_R_always_short_same_sessions": g["R_altS"].mean()})
            rows.append(row)
    return pd.DataFrame(rows)


def by_year_table(fr: dict, part: str) -> pd.DataFrame:
    rows = []
    for (kind, sess, st, tg, be, unit) in all_definitions():
        g0 = cell_trades(fr, kind, sess, st, tg, be, unit)
        g0 = g0[g0["part"] == part]
        for year, gy in g0.groupby("year"):
            for side, g in (("both", gy), ("long", gy[gy["side"] > 0]), ("short", gy[gy["side"] < 0])):
                if len(g):
                    rows.append({"variant_id": vid(kind, sess, st, tg, be, unit), "part": part, "year": int(year), "side": side, "n": len(g), "mean_R_net": g["R_net"].mean(), "mean_R_zero": g["R_zero"].mean(),
                                 "mean_D_net": g["D_net"].mean(), "mean_D_zero": g["D_zero"].mean()})
    return pd.DataFrame(rows)


def diag_table(fr: dict, part: str) -> pd.DataFrame:
    """break-it diagnostics per definition and part (RT-13)."""
    rows = []
    for (kind, sess, st, tg, be, unit) in all_definitions():
        g = cell_trades(fr, kind, sess, st, tg, be, unit)
        g = g[g["part"] == part]
        if not len(g):
            continue
        r = np.sort(g["R_net"].to_numpy())
        ym = g.groupby("year")["R_net"].mean()
        fri = g["weekday"].to_numpy() == 4
        f5 = g["first5_after_reopen"].to_numpy() & np.isin(g["reason"].to_numpy(), (1, 2, 4, 5))
        t5 = g["first5_after_reopen"].to_numpy() & (g["reason"].to_numpy() == 3)
        rows.append({"variant_id": vid(kind, sess, st, tg, be, unit), "part": part, "n": len(g), "mean_R_net": float(r.mean()), "median_R_net": float(np.median(r)),
                     "mean_R_without_top5_wins": float(r[:-5].mean()) if len(r) > 5 else np.nan, "top5_sum_R": float(r[-5:].sum()), "total_sum_R": float(r.sum()),
                     "n_years": int(len(ym)), "n_years_positive": int((ym > 0).sum()), "min_year_mean_R": float(ym.min()), "max_year_mean_R": float(ym.max()),
                     "mean_R_long": float(g.loc[g["side"] > 0, "R_net"].mean()) if (g["side"] > 0).any() else np.nan, "n_long": int((g["side"] > 0).sum()),
                     "mean_R_short": float(g.loc[g["side"] < 0, "R_net"].mean()) if (g["side"] < 0).any() else np.nan, "n_short": int((g["side"] < 0).sum()),
                     "mean_R_always_long_same_sessions": float(g["R_altL"].mean()), "mean_R_always_short_same_sessions": float(g["R_altS"].mean()),
                     "mean_R_without_friday": float(g.loc[~fri, "R_net"].mean()) if (~fri).any() else np.nan, "n_friday": int(fri.sum()),
                     "n_stop_first5min_after_reopen": int(f5.sum()), "sum_R_stop_first5min_after_reopen": float(g.loc[f5, "R_net"].sum()),
                     "mean_R_without_first5min_stops": float(g.loc[~f5, "R_net"].mean()) if (~f5).any() else np.nan,
                     "n_target_first5min_after_reopen": int(t5.sum()), "sum_R_target_first5min_after_reopen": float(g.loc[t5, "R_net"].sum()), "mean_R_without_first5min_targets": float(g.loc[~t5, "R_net"].mean()) if (~t5).any() else np.nan,
                     "mean_R_without_first5min_stops_and_targets": float(g.loc[~(f5 | t5), "R_net"].mean()) if (~(f5 | t5)).any() else np.nan,
                     "n_instruments": int(g["symbol"].nunique())})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ best / worst, effects
def best_worst(w: pd.DataFrame, nmin=60) -> pd.DataFrame:
    """per block (unit x kind x sessions) and part: best and worst cell by mean R net among cells with n >= nmin in that part (RT-11); in R and in D."""
    rows = []
    for (unit, kind, sess), b in w.groupby(["unit", "kind", "sessions"]):
        for part in ("A", "B"):
            sub = b[b["n_%s" % part] >= nmin]
            for crit in ("R", "D"):
                col = "mean_r_%s" % part if crit == "R" else "mean_D_net_%s" % part
                if col not in sub or not len(sub):
                    continue
                s = sub.sort_values(col, ascending=False)
                for which, r in (("best", s.iloc[0]), ("worst", s.iloc[-1])):
                    rows.append({"unit": unit, "kind": kind, "sessions": sess, "part": part, "criterion": crit, "which": which, "variant_id": r["variant_id"], "stop": r["stop"], "target": r["target"], "be": r["be"],
                                 "n_this_part": int(r["n_%s" % part]), "mean_R_net": r["mean_r_%s" % part], "t_weekly": r["t_weekly_%s" % part], "mean_R_zero": r["mean_r_%s_zero" % part], "mean_D_net": r["mean_D_net_%s" % part],
                                 "mean_D_zero": r["mean_D_zero_%s" % part], "cells_with_n_ge_nmin": int(len(sub)), "cells_total": int(len(b)),
                                 "other_part_n": int(r["n_%s" % ("B" if part == "A" else "A")]), "other_part_mean_R_net": r["mean_r_%s" % ("B" if part == "A" else "A")], "other_part_mean_D_net": r["mean_D_net_%s" % ("B" if part == "A" else "A")]})
    return pd.DataFrame(rows)


def best_followed(w: pd.DataFrame, nmin=60) -> pd.DataFrame:
    rows = []
    for (unit, kind, sess), b in w.groupby(["unit", "kind", "sessions"]):
        sub = b[b["n_A"] >= nmin]
        if not len(sub):
            continue
        r = sub.sort_values("mean_r_A", ascending=False).iloc[0]
        rows.append({"unit": unit, "kind": kind, "sessions": sess, "best_cell_A": r["variant_id"], "n_A": int(r["n_A"]), "mean_R_A": r["mean_r_A"], "t_A": r["t_weekly_A"], "n_B": int(r["n_B"]), "mean_R_B": r["mean_r_B"], "t_B": r["t_weekly_B"],
                     "mean_D_net_A": r["mean_D_net_A"], "mean_D_net_B": r["mean_D_net_B"], "avg_all_cells_mean_R_A": b["mean_r_A"].mean(), "avg_all_cells_mean_R_B": b["mean_r_B"].mean(), "avg_all_cells_mean_D_net_A": b["mean_D_net_A"].mean(),
                     "avg_all_cells_mean_D_net_B": b["mean_D_net_B"].mean(), "cells": len(b), "cells_with_n_ge_nmin_A": int(len(sub)), "rank_of_this_cell_in_B_among_cells": int((b["mean_r_B"] > r["mean_r_B"]).sum() + 1)})
    return pd.DataFrame(rows)


def effects_table(w: pd.DataFrame) -> pd.DataFrame:
    """average over cell pairs differing in one factor (RT-12): break-even, target, stop width; per block (unit x kind x sessions) and part; net and zero; in R and D."""
    rows = []
    keycols = ["unit", "kind", "sessions", "stop", "target", "be"]
    cell = w.set_index(keycols)
    stops_fixed = ["F025", "F050", "F075", "F100", "F150"]
    for (unit, kind, sess), b in w.groupby(["unit", "kind", "sessions"]):
        bb = b.set_index(["stop", "target", "be"])
        for part in ("A", "B"):
            cols = {("R", "net"): "mean_r_%s" % part, ("R", "zero"): "mean_r_%s_zero" % part, ("D", "net"): "mean_D_net_%s" % part, ("D", "zero"): "mean_D_zero_%s" % part}

            def add(factor, level, base, pairs):
                for (u, c), col in cols.items():
                    d = [bb.loc[a_, col] - bb.loc[b_, col] for a_, b_ in pairs]
                    rows.append({"unit": unit, "kind": kind, "sessions": sess, "part": part, "factor": factor, "level": level, "versus": base, "unit_of_result": u, "cost": c, "n_pairs": len(d), "mean_difference": float(np.nanmean(d)) if d else np.nan,
                                 "share_pairs_positive": float(np.nanmean(np.array(d) > 0)) if d else np.nan})
            for lev in ("B025", "B050"):
                add("break-even", lev, "B0", [((st, tg, lev), (st, tg, "B0")) for st in AT.STOPS for tg in AT.TARGETS])
            for tg in ("T050", "T100", "T200"):
                add("target", tg, "T0", [((st, tg, be), (st, "T0", be)) for st in AT.STOPS for be in AT.BES])
            for a_, b_ in zip(stops_fixed[1:], stops_fixed[:-1]):
                add("stop width (fixed)", a_, b_, [((a_, tg, be), (b_, tg, be)) for tg in AT.TARGETS for be in AT.BES])
            add("stop width (fixed)", "F150", "F025", [(("F150", tg, be), ("F025", tg, be)) for tg in AT.TARGETS for be in AT.BES])
            add("stop type", "SW", "SS", [(("SW", tg, be), ("SS", tg, be)) for tg in AT.TARGETS for be in AT.BES])
    return pd.DataFrame(rows)


def marginals_table(w: pd.DataFrame) -> pd.DataFrame:
    """mean over the cells of each level of one factor (unweighted), per block and part: R and D, net and zero."""
    rows = []
    for (unit, kind, sess), b in w.groupby(["unit", "kind", "sessions"]):
        for part in ("A", "B"):
            for fac in ("stop", "target", "be"):
                for lev, g in b.groupby(fac):
                    rows.append({"unit": unit, "kind": kind, "sessions": sess, "part": part, "factor": fac, "level": lev, "cells": len(g), "mean_n": g["n_%s" % part].mean(), "mean_R_net": g["mean_r_%s" % part].mean(),
                                 "mean_R_zero": g["mean_r_%s_zero" % part].mean(), "mean_D_net": g["mean_D_net_%s" % part].mean(), "mean_D_zero": g["mean_D_zero_%s" % part].mean()})
    return pd.DataFrame(rows)


def with_vs_against_cells(w: pd.DataFrame) -> pd.DataFrame:
    a = w[w["kind"] == "with"].set_index(["unit", "sessions", "stop", "target", "be"])
    b = w[w["kind"] == "against"].set_index(["unit", "sessions", "stop", "target", "be"])
    cols = ["n_A", "mean_r_A", "t_weekly_A", "mean_r_A_zero", "mean_D_net_A", "mean_D_zero_A", "n_B", "mean_r_B", "t_weekly_B", "mean_r_B_zero", "mean_D_net_B", "mean_D_zero_B"]
    out = a[cols].join(b[cols], lsuffix="_with", rsuffix="_against").reset_index()
    for p in ("A", "B"):
        out["diff_R_%s" % p] = out["mean_r_%s_with" % p] - out["mean_r_%s_against" % p]
        out["diff_D_net_%s" % p] = out["mean_D_net_%s_with" % p] - out["mean_D_net_%s_against" % p]
    return out


# ------------------------------------------------------------------------------------------ random benchmark
def benchmark_one(fr: dict, kind, sess, st, tg, be, unit, n_sets, seed) -> dict:
    """RT-10: the same sessions (per symbol and part; sessions with a valid stop on both sides), each with a random side; version 'share' = P(long) the definition's long share in that symbol and part, version 'half' = 0.5."""
    rng = np.random.default_rng(seed)
    g = cell_trades(fr, kind, sess, st, tg, be, unit)
    plan = []
    for sym in UNITS[unit]:
        for part in ("A", "B"):
            h = g[(g["symbol"] == sym) & (g["part"] == part)]
            hv = h[np.isfinite(h["R_altL"]) & np.isfinite(h["R_altS"])]
            if not len(hv):
                continue
            plan.append((part, float((h["side"] > 0).mean()), M.week_index(hv["t_entry"].to_numpy()), hv["R_altL"].to_numpy(), hv["R_altS"].to_numpy()))
    res = {v: {p: {"mean": np.full(n_sets, np.nan), "t": np.full(n_sets, np.nan)} for p in ("A", "B")} for v in ("share", "half")}
    for s in range(n_sets):
        for v in ("share", "half"):
            acc = {"A": ([], []), "B": ([], [])}
            for part, pl, wk, rl, rs in plan:
                u = rng.random(len(wk)) < (pl if v == "share" else 0.5)
                acc[part][0].append(wk)
                acc[part][1].append(np.where(u, rl, rs))
            for p in ("A", "B"):
                if acc[p][0]:
                    t_, w_, m_ = M.weekly_t_events(np.concatenate(acc[p][0]), np.concatenate(acc[p][1]))
                    res[v][p]["mean"][s], res[v][p]["t"][s] = m_, t_
    return res


def percentile_row(obs: dict, rb: dict) -> dict:
    row = {"n_sets": int(len(rb["share"]["A"]["mean"]))}
    for v in ("share", "half"):
        for p in ("A", "B"):
            m, t = rb[v][p]["mean"], rb[v][p]["t"]
            row["pct_mean_%s_%s" % (p, v)] = V.pctile(m, obs["mean_" + p])
            row["pct_t_%s_%s" % (p, v)] = V.pctile(t, obs["t_" + p])
            fm = m[np.isfinite(m)]
            row["rand_mean_mean_%s_%s" % (p, v)] = float(fm.mean()) if len(fm) else np.nan
            row["rand_mean_p95_%s_%s" % (p, v)] = float(np.percentile(fm, 95)) if len(fm) else np.nan
    row["beats_random_partA_share"] = bool(row["pct_mean_A_share"] >= 95 and row["pct_t_A_share"] >= 95)
    row["beats_random_partA_half"] = bool(row["pct_mean_A_half"] >= 95 and row["pct_t_A_half"] >= 95)
    row["beats_random_partA"] = bool(row["beats_random_partA_share"] and row["beats_random_partA_half"])
    return row


def add_D_means(wide: pd.DataFrame, pooled: dict) -> pd.DataFrame:
    """mean D (net / zero) of part A and B from the pooled tables (side both)."""
    out = wide.copy()
    for part in ("A", "B"):
        p = pooled[part]
        p = p[p["side"] == "both"].set_index("variant_id")
        out["mean_D_net_%s" % part] = out["variant_id"].map(p["mean_D_net"])
        out["mean_D_zero_%s" % part] = out["variant_id"].map(p["mean_D_zero"])
    return out


def block_summary(w: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (unit, kind, sess), b in w.groupby(["unit", "kind", "sessions"]):
        for part in ("A", "B"):
            n = b["n_%s" % part]
            rows.append({"unit": unit, "kind": kind, "sessions": sess, "part": part, "cells": len(b), "mean_n_per_cell": n.mean(), "cells_n_ge_60": int((n >= 60).sum()), "mean_R_net_avg_cells": b["mean_r_%s" % part].mean(),
                         "mean_R_zero_avg_cells": b["mean_r_%s_zero" % part].mean(), "mean_D_net_avg_cells": b["mean_D_net_%s" % part].mean(), "mean_D_zero_avg_cells": b["mean_D_zero_%s" % part].mean(),
                         "cells_mean_R_net_positive": int((b["mean_r_%s" % part] > 0).sum()), "cells_mean_R_net_positive_n_ge_60": int(((b["mean_r_%s" % part] > 0) & (n >= 60)).sum()),
                         "cells_mean_R_zero_positive": int((b["mean_r_%s_zero" % part] > 0).sum()), "cells_mean_D_net_positive": int((b["mean_D_net_%s" % part] > 0).sum())})
        rows.append({"unit": unit, "kind": kind, "sessions": sess, "part": "A&B", "cells": len(b), "cells_mean_R_net_positive": int(((b["mean_r_A"] > 0) & (b["mean_r_B"] > 0)).sum()),
                     "cells_mean_R_net_positive_n_ge_60": int(((b["mean_r_A"] > 0) & (b["mean_r_B"] > 0) & (b["n_A"] >= 60) & (b["n_B"] >= 60)).sum()), "cells_mean_R_zero_positive": int(((b["mean_r_A_zero"] > 0) & (b["mean_r_B_zero"] > 0)).sum()),
                     "cells_mean_D_net_positive": int(((b["mean_D_net_A"] > 0) & (b["mean_D_net_B"] > 0)).sum())})
    return pd.DataFrame(rows)
