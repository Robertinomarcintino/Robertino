# -*- coding: utf-8 -*-
"""s3as part 2 (counted): simulation grid per symbol, trade frames (real, mirror, financing), stage-3 statistics, random benchmark, diagnostics."""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_settle import common_st as CS
from research.p3_settle import settle as ST
from research.p3_setups.sim import stats
from research.p3_trend import trend as T

TF, TRACK = "M1", "m1"
DEFS = [(r, s, x) for r in ST.RULES for s in ST.STOPS for x in ST.EXITS]
KEYS = ["tf", "track", "group", "cell", "setup", "filter", "exit", "variant_id"]


def vid(rule, stop, ex, unit):
    return "SET-%s-%s-%s-M1-%s" % (rule, stop, ex, unit)


# ------------------------------------------------------------------------------------------ simulation
def simulate_grid(sd: CS.Sym, tab: pd.DataFrame) -> dict:
    g = {}
    for stop, ex, side, cost in itertools.product(ST.STOPS, ST.EXITS, (1, -1), ("net", "zero")):
        sp = sd.sp if cost == "net" else sd.zero
        comm = sd.comm if cost == "net" else 0.0
        g[(stop, ex, side, cost)] = ST.simulate(sd.o, sd.h, sd.l, sp, comm, tab, stop, ex, side)
    return g


def trade_frame(sd: CS.Sym, tab: pd.DataFrame, grid: dict, fin: bool = True) -> pd.DataFrame:
    """One row per counted trade (valid in the net and in the zero-cost pass) of every definition (rule x stop x exit) of the symbol; R_net, R_zero, financing and the mirror."""
    ok = (tab["status"] == "ok").to_numpy()
    E_ = tab["E"].to_numpy()
    nS = tab["nS"].to_numpy()
    frames = []
    for rule in ST.RULES:
        dirs = tab[rule].to_numpy().astype(int)
        has = ok & (dirs != 0)
        for stop, ex in itertools.product(ST.STOPS, ST.EXITS):
            def gv(side_arr, cost, key):
                a, b = grid[(stop, ex, 1, cost)][key], grid[(stop, ex, -1, cost)][key]
                return np.where(side_arr > 0, a, b)
            valid = has & gv(dirs, "net", "valid").astype(bool) & gv(dirs, "zero", "valid").astype(bool)
            idx = np.flatnonzero(valid)
            if len(idx) == 0:
                continue
            d = dirs[idx]
            e = tab["e"].to_numpy()[idx]
            ix = gv(dirs, "net", "ix")[idx].astype(np.int64)
            D = tab["D"].to_numpy()[idx]
            fill = gv(dirs, "net", "fill")[idx]
            dist = gv(dirs, "net", "dist")[idx]
            f = pd.DataFrame({"symbol": sd.sym, "rule": rule, "stop": stop, "exit": ex, "q": tab["q"].to_numpy()[idx], "part": tab["part"].to_numpy()[idx], "year": tab["year"].to_numpy()[idx],
                              "side": d, "e": e, "ix": ix, "t_entry": sd.t[e], "t_exit": sd.t[ix], "D": D, "fill": fill, "stop_px": gv(dirs, "net", "stop")[idx], "dist": dist, "dist_D": dist / D,
                              "xpx": gv(dirs, "net", "xpx")[idx], "reason": gv(dirs, "net", "reason")[idx].astype(int), "R_net": gv(dirs, "net", "R")[idx], "R_zero": gv(dirs, "zero", "R")[idx],
                              "D_net": gv(dirs, "net", "pnl")[idx] / D, "D_zero": gv(dirs, "zero", "pnl")[idx] / D})
            f["t_nextfirst"] = sd.t[nS[idx]]
            # mirror: side reversed, zero cost, stop rule mirrored
            md = -dirs
            mv = has & gv(md, "zero", "valid").astype(bool)
            f["R_mirror"] = np.where(mv, gv(md, "zero", "R"), np.nan)[idx]
            f["D_mirror"] = np.where(mv, gv(md, "zero", "pnl") / tab["D"].to_numpy(), np.nan)[idx]
            if fin:
                if sd.fs is not None:
                    fp = T.financing_price(d, e, ix, fill, sd.M, sd.W, sd.CP, sd.fs)
                    f["nights"], f["wn"] = fp["nights"], fp["wn"]
                    f["R_fin_tab"] = f["R_net"] - fp["tab"] / dist
                    f["R_fin_pct"] = f["R_net"] - fp["pct"] / dist
                else:
                    f["nights"] = (sd.M[ix] - sd.M[e]).astype(np.int64)
                    f["wn"], f["R_fin_tab"], f["R_fin_pct"] = np.nan, np.nan, np.nan
            d0 = sd.t[e] // 86400
            d1 = sd.t[ix] // 86400
            wd0 = (d0 + 3) % 7
            f["weekday"] = wd0
            f["friday"] = wd0 == 4
            f["weekend_held"] = (wd0 < 5) & ((d1 - d0) > (5 - wd0))
            f["first5_after_reopen"] = (f["reason"] > 0) & (f["t_exit"] >= f["t_nextfirst"]) & ((f["t_exit"] - f["t_nextfirst"]) < 300)
            f["stop_in_entry_session"] = (f["reason"] > 0) & (f["t_exit"] <= sd.t[E_[idx]])
            frames.append(f)
    return pd.concat(frames, ignore_index=True)


# ------------------------------------------------------------------------------------------ statistics
def results_table(trades: pd.DataFrame, unit: str, syms: tuple, rcol: str) -> pd.DataFrame:
    rows = []
    tr = trades[trades["symbol"].isin(syms)]
    for rule, stop, ex in DEFS:
        g = tr[(tr["rule"] == rule) & (tr["stop"] == stop) & (tr["exit"] == ex)]
        a = {"t_entry": g["t_entry"].to_numpy(), "t_exit": g["t_exit"].to_numpy(), "r": g[rcol].to_numpy(float), "side": g["side"].to_numpy(),
             "inst": pd.factorize(g["symbol"])[0], "stop_a": g["dist_D"].to_numpy(float), "floor": np.zeros(len(g))}
        for rr in stats.definition_rows(a, CS.BOUNDARY):
            rows.append({"tf": TF, "track": TRACK, "group": unit, "cell": "%s:%s" % (TRACK, unit), "setup": rule, "filter": stop, "exit": ex, "variant_id": vid(rule, stop, ex, unit), **rr})
    return pd.DataFrame(rows)


def wide_with_zero(res_net: pd.DataFrame, res_zero: pd.DataFrame) -> pd.DataFrame:
    wide, wide0 = stats.wide_table(res_net), stats.wide_table(res_zero)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "n_all", "mean_r_all", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B"]]
    zc = zc.rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    return wide.merge(zc, on="variant_id", how="left")


def pooled_table(trades: pd.DataFrame, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        tr = trades[trades["symbol"].isin(syms)]
        for (rule, stop, ex, part), g0 in tr.groupby(["rule", "stop", "exit", "part"]):
            for side, g in (("both", g0), ("long", g0[g0["side"] > 0]), ("short", g0[g0["side"] < 0])):
                if not len(g):
                    continue
                rows.append({"unit": unit, "rule": rule, "stop": stop, "exit": ex, "part": part, "side": side, "n": len(g),
                             "mean_R_net": g["R_net"].mean(), "mean_R_zero": g["R_zero"].mean(), "mean_R_fin_tab": g["R_fin_tab"].mean(), "mean_R_fin_pct": g["R_fin_pct"].mean(),
                             "mean_D_net": g["D_net"].mean(), "mean_D_zero": g["D_zero"].mean(), "cost_R_mean": (g["R_zero"] - g["R_net"]).mean(), "cost_D_mean": (g["D_zero"] - g["D_net"]).mean(),
                             "mean_R_mirror_zero": g["R_mirror"].mean(), "mean_D_mirror_zero": g["D_mirror"].mean(), "win_rate_net": (g["R_net"] > 0).mean(), "median_R_net": g["R_net"].median(),
                             "mean_nights": g["nights"].mean(), "share_weekend_held": g["weekend_held"].mean(), "share_friday_entries": g["friday"].mean(),
                             "share_stop_exits": (g["reason"] > 0).mean(), "share_gap_exits": (g["reason"] == 2).mean(), "share_stop_first5min_after_reopen": g["first5_after_reopen"].mean(),
                             "share_stop_in_entry_session": g["stop_in_entry_session"].mean(), "mean_dist_D": g["dist_D"].mean()})
    return pd.DataFrame(rows)


def by_year_table(trades: pd.DataFrame, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        tr = trades[trades["symbol"].isin(syms)]
        for (rule, stop, ex, year), g0 in tr.groupby(["rule", "stop", "exit", "year"]):
            for side, g in (("both", g0), ("long", g0[g0["side"] > 0]), ("short", g0[g0["side"] < 0])):
                if len(g):
                    rows.append({"unit": unit, "rule": rule, "stop": stop, "exit": ex, "year": year, "side": side, "n": len(g), "mean_R_net": g["R_net"].mean(), "mean_R_zero": g["R_zero"].mean(),
                                 "mean_R_mirror_zero": g["R_mirror"].mean()})
    return pd.DataFrame(rows)


def friday_table(trades: pd.DataFrame, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        tr = trades[trades["symbol"].isin(syms)]
        for (rule, stop, ex, part, fri), g in tr.groupby(["rule", "stop", "exit", "part", "friday"]):
            rows.append({"unit": unit, "rule": rule, "stop": stop, "exit": ex, "part": part, "entry_weekday": "Friday" if fri else "Mon-Thu", "n": len(g), "mean_R_net": g["R_net"].mean(),
                         "mean_R_zero": g["R_zero"].mean(), "mean_R_fin_tab": g["R_fin_tab"].mean(), "mean_R_fin_pct": g["R_fin_pct"].mean(), "mean_nights": g["nights"].mean()})
    return pd.DataFrame(rows)


def by_symbol_table(trades: pd.DataFrame) -> pd.DataFrame:
    g = trades.groupby(["symbol", "rule", "stop", "exit", "part"]).agg(n=("R_net", "size"), mean_R_net=("R_net", "mean"), mean_R_zero=("R_zero", "mean"), mean_R_mirror_zero=("R_mirror", "mean")).reset_index()
    return g


def mirror_table(trades: pd.DataFrame, units: dict) -> pd.DataFrame:
    rows = []
    for unit, syms in units.items():
        tr = trades[trades["symbol"].isin(syms)]
        for rule, stop, ex in DEFS:
            g = tr[(tr["rule"] == rule) & (tr["stop"] == stop) & (tr["exit"] == ex) & tr["R_mirror"].notna()]
            a = {"t_entry": g["t_entry"].to_numpy(), "t_exit": g["t_exit"].to_numpy(), "r": g["R_mirror"].to_numpy(float), "side": -g["side"].to_numpy(), "inst": pd.factorize(g["symbol"])[0],
                 "stop_a": g["dist_D"].to_numpy(float), "floor": np.zeros(len(g))}
            rr = {(r["part"], r["side"]): r for r in stats.definition_rows(a, CS.BOUNDARY)}
            row = {"unit": unit, "variant_id_real": vid(rule, stop, ex, unit), "setup": rule, "filter": stop, "exit": ex, "counted": False, "cost": "zero"}
            for p in ("A", "B"):
                b = rr[(p, "both")]
                row.update({"n_" + p: b["n"], "mean_r_" + p: b["mean_r"], "t_weekly_" + p: b["t_weekly"]})
            rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ random benchmark
def build_pools(sd: CS.Sym, tab: pd.DataFrame, grid: dict) -> dict:
    """{(stop, exit): DataFrame of the eligible sessions (entry bar, D, next session; valid long and valid short, net cost): t_entry, part, R_long, R_short}."""
    ok = (tab["status"] == "ok").to_numpy()
    out = {}
    for stop, ex in itertools.product(ST.STOPS, ST.EXITS):
        gl, gs = grid[(stop, ex, 1, "net")], grid[(stop, ex, -1, "net")]
        m = ok & gl["valid"] & gs["valid"]
        out[(stop, ex)] = pd.DataFrame({"t_entry": tab["t_entry"].to_numpy()[m], "part": tab["part"].to_numpy()[m], "R_long": gl["R"][m], "R_short": gs["R"][m]})
    return out


def benchmark_one(pools: dict, trades: pd.DataFrame, rule, stop, ex, syms, n_sets, seed) -> dict:
    """the real trades of the definition give, per symbol and part, the number of trades and the share of longs; the sets draw the same numbers from the pool of eligible sessions of that symbol and part
    (without replacement), side random with P(long) = that share, same stop rule and exit, net cost (RD-16)."""
    rng = np.random.default_rng(seed)
    g = trades[(trades["rule"] == rule) & (trades["stop"] == stop) & (trades["exit"] == ex) & trades["symbol"].isin(syms)]
    plan = []
    for sym in syms:
        for part in ("A", "B"):
            h = g[(g["symbol"] == sym) & (g["part"] == part)]
            if not len(h):
                continue
            pool = pools[sym][(stop, ex)]
            pool = pool[pool["part"] == part]
            plan.append((part, len(h), float((h["side"] > 0).mean()), pool["t_entry"].to_numpy(), pool["R_long"].to_numpy(), pool["R_short"].to_numpy()))
    res = {p: {"mean": np.full(n_sets, np.nan), "t": np.full(n_sets, np.nan)} for p in ("A", "B")}
    for s in range(n_sets):
        acc = {"A": ([], []), "B": ([], [])}
        for part, n, pl, te, rl, rs in plan:
            k = min(n, len(te))
            ii = rng.choice(len(te), size=k, replace=False)
            side_long = rng.random(k) < pl
            acc[part][0].append(M.week_index(te[ii]))
            acc[part][1].append(np.where(side_long, rl[ii], rs[ii]))
        for p in ("A", "B"):
            if acc[p][0]:
                t_, w_, m_ = M.weekly_t_events(np.concatenate(acc[p][0]), np.concatenate(acc[p][1]))
                res[p]["mean"][s], res[p]["t"][s] = m_, t_
    return res


def percentile_row(obs: dict, rb: dict) -> dict:
    row = {"n_sets": int(len(rb["A"]["mean"]))}
    for p in ("A", "B"):
        m, t = rb[p]["mean"], rb[p]["t"]
        row["pct_mean_" + p] = V.pctile(m, obs["mean_" + p])
        row["pct_t_" + p] = V.pctile(t, obs["t_" + p])
        fm, ft = m[np.isfinite(m)], t[np.isfinite(t)]
        row["rand_mean_mean_" + p] = float(fm.mean()) if len(fm) else np.nan
        row["rand_mean_p95_" + p] = float(np.percentile(fm, 95)) if len(fm) else np.nan
        row["rand_t_p95_" + p] = float(np.percentile(ft, 95)) if len(ft) else np.nan
    row["beats_random_partA"] = bool(row["pct_mean_A"] >= 95 and row["pct_t_A"] >= 95)
    return row


# ------------------------------------------------------------------------------------------ diagnostics (RD-17)
def diag_table(trades: pd.DataFrame, units: dict, alt: dict | None = None) -> pd.DataFrame:
    """per unit x definition x part: n, mean R net, median, mean without the 5 largest wins, mean without Friday entries, mean R of trades stopped out in the first 5 minutes after the reopening and their
    share, mean R without them, and (alt) the mean net R of the same definition with the entry one minute earlier (open of the L-3 bar) or later (open of the L-1 bar)."""
    rows = []
    for unit, syms in units.items():
        tr = trades[trades["symbol"].isin(syms)]
        for rule, stop, ex in DEFS:
            for part in ("A", "B"):
                g = tr[(tr["rule"] == rule) & (tr["stop"] == stop) & (tr["exit"] == ex) & (tr["part"] == part)]
                if not len(g):
                    continue
                r = np.sort(g["R_net"].to_numpy())
                row = {"unit": unit, "rule": rule, "stop": stop, "exit": ex, "part": part, "n": len(g), "mean_R_net": float(r.mean()), "median_R_net": float(np.median(r)),
                       "mean_R_without_top5": float(r[:-5].mean()) if len(r) > 5 else np.nan, "top5_sum_R": float(r[-5:].sum()), "total_sum_R": float(r.sum()),
                       "mean_R_without_friday": float(g.loc[~g["friday"], "R_net"].mean()) if (~g["friday"]).any() else np.nan, "n_friday": int(g["friday"].sum()),
                       "n_stop_first5min": int(g["first5_after_reopen"].sum()), "sum_R_stop_first5min": float(g.loc[g["first5_after_reopen"], "R_net"].sum()),
                       "mean_R_without_first5min_stops": float(g.loc[~g["first5_after_reopen"], "R_net"].mean()) if (~g["first5_after_reopen"]).any() else np.nan,
                       "n_years_positive": int((g.groupby("year")["R_net"].mean() > 0).sum()), "n_years": int(g["year"].nunique())}
                for nm, atr in (alt or {}).items():
                    h = atr[atr["symbol"].isin(syms) & (atr["rule"] == rule) & (atr["stop"] == stop) & (atr["exit"] == ex) & (atr["part"] == part)]
                    row["n_" + nm] = len(h)
                    row["mean_R_net_" + nm] = float(h["R_net"].mean()) if len(h) else np.nan
                rows.append(row)
    return pd.DataFrame(rows)


def shifted_tab(sd: CS.Sym, tab: pd.DataFrame, which: str) -> pd.DataFrame:
    """entry one minute earlier (bar opening at L-3; not for DH: its direction is known only at the close of that bar) or later (the last bar, opening at L-1). Same stops and exits."""
    t2 = tab.copy()
    if which == "m1":
        e = t2["b3"].to_numpy()
    else:
        e = t2["E"].to_numpy()
    bad = (t2["status"] != "ok") | (e < 0)
    t2["e"] = np.where(bad, -1, e)
    t2["status"] = np.where(bad & (t2["status"] == "ok"), "no_shift", t2["status"])
    t2["t_entry"] = np.where(t2["e"] >= 0, sd.t[np.maximum(t2["e"].to_numpy(), 0)], -1)
    t2["part"] = np.where(t2["t_entry"] < CS.BOUNDARY, "A", "B")
    if which == "m1":
        t2["DH"] = 0
    t2 = t2.drop(columns=["ses_hi", "ses_lo", "sw_hi", "sw_lo", "sw_hi_k", "sw_lo_k"])
    return ST.add_levels(t2, sd.h, sd.l, sd.o)
