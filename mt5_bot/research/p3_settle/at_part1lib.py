# -*- coding: utf-8 -*-
"""s3at part 1 (description, NOT counted): decomposition of the s3as loss, MFE / MAE, first passage, gap past the stop, swing stop in spreads. Readings RT-1 .. RT-7 (readings_3at.txt)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_settle import common_st as CS
from research.p3_settle import settle as ST
from research.p3_settle import settle_at as AT

KINDS = ("with", "against", "long", "short")
REFS = ("net", "zero")
UNITS1 = {"cocoa": ("Cocoa",), "soft": CS.SOFTS, **{s: (s,) for s in CS.SOFTS if s != "Cocoa"}}
SETS = ("all", "large")
LV = np.array(AT.LEVELS)
GAP_Y = AT.LEVELS


def side_of(kind, dc):
    return {"with": dc, "against": -dc, "long": np.ones_like(dc), "short": -np.ones_like(dc)}[kind]


def pick(g_long, g_short, side, key):
    return np.where(side > 0, g_long[key], g_short[key])


def population(sd: CS.Sym) -> pd.DataFrame:
    """tradable sessions with a DC direction; `large` = |cluster| / D >= 0.15 (RT-1)."""
    tb = sd.tab
    m = (tb["status"] == "ok") & (tb["DC"] != 0)
    p = tb[m].copy().reset_index(drop=True)
    p["large"] = (p["cluster"].abs() / p["D"]) >= AT.LARGE
    p["large"] = p["large"].fillna(False).astype(bool)
    return p


def symbol_arrays(sd: CS.Sym, ph: dict) -> tuple:
    """(meta frame, dict of per-(kind, ref) path arrays, dict of per-stop arrays) for one symbol. All arrays aligned with the rows of the population."""
    pop = population(sd)
    n = len(pop)
    e, x, nS, E = (pop[k].to_numpy().astype(np.int64) for k in ("e", "xC", "nS", "E"))
    D = pop["D"].to_numpy(float)
    dc = pop["DC"].to_numpy().astype(np.int64)
    valid = x > e
    meta = pop[["symbol", "q", "part", "year", "large", "DC", "D", "e", "xC", "nS", "E", "t_entry"]].copy()
    meta["spread_model"] = sd.sp[e]
    fld = np.array([(sd.field[ei] * sd.point if not ph.get((sd.sym, int(y)), True) else np.nan) for ei, y in zip(e, pop["year"])])
    meta["spread_field"] = fld
    paths = {}
    for kind in KINDS:
        side = side_of(kind, dc)
        for ref_name in REFS:
            if ref_name == "net":
                ref = np.where(side > 0, sd.o[e] + sd.sp[e], sd.o[e])
            else:
                ref = sd.o[e].copy()
            mfe, mae, lm, la, FU, FD = AT.path_many(sd.h, sd.l, sd.o, sd.t, e, x, nS, E, side, ref, D, LV, LV, valid)
            out, amb = AT.passage_outcome(FU, FD)
            paths[(kind, ref_name)] = {"valid": valid, "mfe": mfe, "mae": mae, "lm": lm, "la": la, "out": out, "amb": amb}
    tab = pop
    stops = {}
    # fixed stops Y (gap past the stop) and the three s3as stops, net and zero cost, long and short
    for cost in REFS:
        sp = sd.sp if cost == "net" else sd.zero
        comm = sd.comm if cost == "net" else 0.0
        for side in (1, -1):
            for y in GAP_Y:
                g = AT.simulate_at(sd.o, sd.h, sd.l, sd.c, sp, comm, tab, "FX%g" % y, 0.0, 0.0, side)
                stops[("FX%g" % y, cost, side)] = g
            for st in ("SW", "SS", "SA"):
                stops[(st, cost, side)] = ST.simulate(sd.o, sd.h, sd.l, sp, comm, tab.assign(status="ok"), st, "XC", side)
    # no-stop results, long and short, XC exit (RT-7)
    nos = {}
    for cost in REFS:
        sp = sd.sp if cost == "net" else sd.zero
        comm = sd.comm if cost == "net" else 0.0
        for side in (1, -1):
            fill = sd.o[e] + sp[e] if side > 0 else sd.o[e]
            ex = sd.o[x] if side > 0 else sd.o[x] + sp[x]
            nos[(cost, side)] = np.where(valid, (side * (ex - fill) - comm) / D, np.nan)
    nos["gross"] = {side: np.where(valid, side * (sd.o[x] - sd.o[e]) / D, np.nan) for side in (1, -1)}
    return meta, paths, stops, nos, pop


def concat_symbols(items: list) -> dict:
    meta = pd.concat([m for m, *_ in items], ignore_index=True)
    paths = {k: {kk: np.concatenate([it[1][k][kk] for it in items]) for kk in items[0][1][k]} for k in items[0][1]}
    return meta, paths


# ------------------------------------------------------------------------------------------ masks
def unit_mask(meta, syms):
    return meta["symbol"].isin(syms).to_numpy()


def set_mask(meta, s):
    return np.ones(len(meta), bool) if s == "all" else meta["large"].to_numpy()


def q(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return [np.nan] * 3
    return [float(v) for v in np.percentile(x, [25, 50, 75])]


# ------------------------------------------------------------------------------------------ tables
def mfe_mae_table(meta, paths, part):
    rows = []
    for unit, syms in UNITS1.items():
        for s in SETS:
            base = unit_mask(meta, syms) & set_mask(meta, s) & (meta["part"].to_numpy() == part)
            for kind in KINDS:
                for ref in REFS:
                    pa = paths[(kind, ref)]
                    m = base & pa["valid"]
                    r = {"unit": unit, "part": part, "sessions": s, "kind": kind, "ref": ref, "n": int(m.sum())}
                    for nm in ("mfe", "mae"):
                        x = pa[nm][m]
                        q1, q2, q3 = q(x)
                        r.update({nm + "_q25_D": q1, nm + "_median_D": q2, nm + "_q75_D": q3, nm + "_mean_D": float(np.mean(x)) if len(x) else np.nan, nm + "_share_le0": float((x <= 0).mean()) if len(x) else np.nan})
                    for nm, key in (("mfe", "lm"), ("mae", "la")):
                        loc = pa[key][m]
                        for k, name in enumerate(AT.LOC):
                            r["%s_at_%s" % (nm, name)] = float((loc == k).mean()) if len(loc) else np.nan
                    rows.append(r)
    return pd.DataFrame(rows)


def first_passage_table(meta, paths, part):
    rows = []
    for unit, syms in UNITS1.items():
        for s in SETS:
            base = unit_mask(meta, syms) & set_mask(meta, s) & (meta["part"].to_numpy() == part)
            for kind in KINDS:
                for ref in REFS:
                    pa = paths[(kind, ref)]
                    m = base & pa["valid"]
                    n = int(m.sum())
                    out, amb = pa["out"][m], pa["amb"][m]
                    for a, X in enumerate(AT.LEVELS):
                        for b, Y in enumerate(AT.LEVELS):
                            o = out[:, a, b]
                            rows.append({"unit": unit, "part": part, "sessions": s, "kind": kind, "ref": ref, "X_D": X, "Y_D": Y, "n": n,
                                         "share_up_first": float((o == 1).mean()) if n else np.nan, "share_down_first": float((o == 2).mean()) if n else np.nan,
                                         "share_neither": float((o == 0).mean()) if n else np.nan, "n_ambiguous_same_bar": int(amb[:, a, b].sum())})
    return pd.DataFrame(rows)


def with_vs_against_table(meta, paths, part):
    rows = []
    for unit, syms in UNITS1.items():
        for s in SETS:
            base = unit_mask(meta, syms) & set_mask(meta, s) & (meta["part"].to_numpy() == part)
            for ref in REFS:
                pw, pg = paths[("with", ref)], paths[("against", ref)]
                m = base & pw["valid"] & pg["valid"]
                n = int(m.sum())
                for a, X in enumerate(AT.LEVELS):
                    for b, Y in enumerate(AT.LEVELS):
                        w = pw["out"][m][:, a, b] == 1
                        g = pg["out"][m][:, a, b] == 1
                        bb, cc = int((w & ~g).sum()), int((~w & g).sum())
                        z = (bb - cc) / np.sqrt(bb + cc) if bb + cc > 0 else np.nan
                        rows.append({"unit": unit, "part": part, "sessions": s, "ref": ref, "X_D": X, "Y_D": Y, "n": n, "with_up_first": float(w.mean()) if n else np.nan, "against_up_first": float(g.mean()) if n else np.nan,
                                     "diff": float(w.mean() - g.mean()) if n else np.nan, "b_with_only": bb, "c_against_only": cc, "z_mcnemar": float(z)})
    return pd.DataFrame(rows)


def gap_table(meta, stops, part, nS_all):
    """per Y: share of stops passed by the gap at the reopening and the mean fill beyond the stop in D (RT-5)."""
    rows = []
    dc = meta["DC"].to_numpy().astype(np.int64)
    D = meta["D"].to_numpy(float)
    for unit, syms in UNITS1.items():
        for s in SETS:
            base = unit_mask(meta, syms) & set_mask(meta, s) & (meta["part"].to_numpy() == part)
            for kind in KINDS:
                side = side_of(kind, dc)
                for cost in REFS:
                    for y in GAP_Y:
                        key = "FX%g" % y
                        gl, gs = stops[(key, cost, 1)], stops[(key, cost, -1)]
                        valid = pick(gl, gs, side, "valid").astype(bool)
                        reason = pick(gl, gs, side, "reason")
                        ix = pick(gl, gs, side, "ix")
                        stop = pick(gl, gs, side, "stop")
                        px = pick(gl, gs, side, "xpx")
                        m = base & valid
                        n = int(m.sum())
                        stopped = m & ((reason == 1) | (reason == 2))
                        gap_re = stopped & (reason == 2) & (ix == nS_all)
                        gap_ot = stopped & (reason == 2) & (ix != nS_all)
                        beyond = np.where(side > 0, stop - px, px - stop) / D
                        rows.append({"unit": unit, "part": part, "sessions": s, "kind": kind, "cost": cost, "Y_D": y, "n": n, "n_stopped": int(stopped.sum()), "share_stopped": float(stopped.sum() / n) if n else np.nan,
                                     "n_gap_at_reopening": int(gap_re.sum()), "share_of_stops_gap_at_reopening": float(gap_re.sum() / stopped.sum()) if stopped.sum() else np.nan,
                                     "share_of_all_trades_gap_at_reopening": float(gap_re.sum() / n) if n else np.nan, "mean_fill_beyond_stop_D_reopening": float(beyond[gap_re].mean()) if gap_re.any() else np.nan,
                                     "n_gap_other_bars": int(gap_ot.sum()), "mean_fill_beyond_stop_D_other": float(beyond[gap_ot].mean()) if gap_ot.any() else np.nan})
    return pd.DataFrame(rows)


def spreads_table(meta, stops, part):
    rows = []
    dc = meta["DC"].to_numpy().astype(np.int64)
    D = meta["D"].to_numpy(float)
    for unit, syms in UNITS1.items():
        for s in SETS:
            base = unit_mask(meta, syms) & set_mask(meta, s) & (meta["part"].to_numpy() == part)
            for kind in KINDS:
                side = side_of(kind, dc)
                for st in ("SW", "SS"):
                    gl, gs = stops[(st, "net", 1)], stops[(st, "net", -1)]
                    valid = pick(gl, gs, side, "valid").astype(bool)
                    dist = pick(gl, gs, side, "dist")
                    for src, spr in (("cost_model", meta["spread_model"].to_numpy(float)), ("bar_field", meta["spread_field"].to_numpy(float))):
                        m = base & valid & np.isfinite(spr) & (spr > 0)
                        n_all = int((base & np.isfinite(spr) & (spr > 0)).sum())
                        k = dist[m] / spr[m]
                        rows.append({"unit": unit, "part": part, "sessions": s, "kind": kind, "stop": st, "spread_source": src, "n_sessions": n_all, "n_stop_not_beyond_entry": n_all - int(m.sum()), "n_valid": int(m.sum()),
                                     "share_lt2": float((k < 2).mean()) if m.any() else np.nan, "share_lt3": float((k < 3).mean()) if m.any() else np.nan, "share_lt5": float((k < 5).mean()) if m.any() else np.nan,
                                     "median_dist_in_spreads": float(np.median(k)) if m.any() else np.nan, "mean_dist_D": float(np.mean(dist[m] / D[m])) if m.any() else np.nan,
                                     "median_dist_D": float(np.median(dist[m] / D[m])) if m.any() else np.nan, "mean_spread_D": float(np.mean(spr[m] / D[m])) if m.any() else np.nan})
    return pd.DataFrame(rows)


def decomposition_table(meta, stops, nos, part):
    """per trade in D: A (no stop, no cost) - C (cost) + stop effect = net result with the stop (RT-7). Trades with a valid stop for that stop; identity checked per trade."""
    rows = []
    dc = meta["DC"].to_numpy().astype(np.int64)
    for unit, syms in UNITS1.items():
        for s in SETS:
            base = unit_mask(meta, syms) & set_mask(meta, s) & (meta["part"].to_numpy() == part)
            for kind in KINDS:
                side = side_of(kind, dc)
                A = np.where(side > 0, nos["gross"][1], nos["gross"][-1])
                net_no = np.where(side > 0, nos[("net", 1)], nos[("net", -1)])
                for st in ("SW", "SS", "SA"):
                    D = meta["D"].to_numpy(float)
                    gl, gs = stops[(st, "net", 1)], stops[(st, "net", -1)]
                    zl, zs = stops[(st, "zero", 1)], stops[(st, "zero", -1)]
                    valid = pick(gl, gs, side, "valid").astype(bool) & pick(zl, zs, side, "valid").astype(bool)
                    m = base & valid & np.isfinite(A)
                    n = int(m.sum())
                    comm = np.zeros(len(meta))                      # commission is 0 for the soft commodities (published)
                    net_st = pick(gl, gs, side, "pnl") / D
                    zero_st = pick(zl, zs, side, "pnl") / D
                    reason = pick(gl, gs, side, "reason")
                    C = A - net_no
                    eff_net = net_st - net_no
                    eff_zero = zero_st - A
                    if n:
                        assert np.allclose(A[m] - C[m] + eff_net[m], net_st[m], atol=1e-9)
                    rows.append({"unit": unit, "part": part, "sessions": s, "kind": kind, "stop": st, "n": n,
                                 "A_no_stop_no_cost_D": float(A[m].mean()) if n else np.nan, "C_cost_D": float(C[m].mean()) if n else np.nan, "net_no_stop_D": float(net_no[m].mean()) if n else np.nan,
                                 "stop_effect_D_net": float(eff_net[m].mean()) if n else np.nan, "net_with_stop_D": float(net_st[m].mean()) if n else np.nan,
                                 "zero_cost_no_stop_D": float(A[m].mean()) if n else np.nan, "stop_effect_D_zero_cost": float(eff_zero[m].mean()) if n else np.nan, "zero_cost_with_stop_D": float(zero_st[m].mean()) if n else np.nan,
                                 "share_stopped": float(((reason == 1) | (reason == 2))[m].mean()) if n else np.nan, "mean_R_net_with_stop": float((pick(gl, gs, side, "R"))[m].mean()) if n else np.nan,
                                 "mean_stop_dist_D": float((pick(gl, gs, side, "dist") / D)[m].mean()) if n else np.nan})
    return pd.DataFrame(rows)
