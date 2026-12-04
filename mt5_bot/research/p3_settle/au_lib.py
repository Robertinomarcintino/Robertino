# -*- coding: utf-8 -*-
"""s3au: simulation of every counted definition per symbol, trade frames, statistics, tables. Readings RU-1 .. RU-24 (readings_3au.txt).
112 counted definitions = 2 units x 2 kinds x 2 stops x 7 exits x 2 horizons. Reference (not counted): exit "none" (time exit only) per unit x kind x stop x horizon (16)."""
from __future__ import annotations

import itertools
import re

import numpy as np
import pandas as pd

from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_settle import at_part1lib as P1
from research.p3_settle import au_engine as AUE
from research.p3_settle import common_au as CU
from research.p3_settle import common_st as CS
from research.p3_setups.sim import stats
from research.p3_trend import trend as T

TF, TRACK = "M1", "m1"
UNITS = CS.UNITS
EXITS_ALL = (CU.BASE,) + CU.EXITS
RCOLS = {"net": "R_net", "fin": "R_fin", "zero": "R_zero"}
KIND_COLS = ("stop", "target", "channel", "trail", "time")
VID_RE = re.compile(r"^(SAU|SAUREF)-(with|against)-(SS|F100)-(X\d|none)-(H1|H3)-M1-(\w+)$")


def vid(kind, stop, ex, hz, unit):
    return "%s-%s-%s-%s-%s-M1-%s" % ("SAUREF" if ex == CU.BASE else "SAU", kind, stop, ex, hz, unit)


def counted_definitions(with_x7=True):
    ex = CU.EXITS if with_x7 else tuple(x for x in CU.EXITS if x != "X7")
    return [(k, st, e, hz, u) for u in UNITS for k in CU.KINDS for st in CU.STOPS for e in ex for hz in CU.HORIZONS]


def reference_definitions():
    return [(k, st, CU.BASE, hz, u) for u in UNITS for k in CU.KINDS for st in CU.STOPS for hz in CU.HORIZONS]


def all_definitions(with_x7=True):
    return counted_definitions(with_x7) + reference_definitions()


# ------------------------------------------------------------------------------------------ simulation
def prepare_symbol(sym: str):
    """(Sym with the H3 columns, M15Data, population, swing candidates)."""
    sd = CS.Sym(sym)
    sd.tab = AUE.add_horizon3(sd.tab, sd.t)
    assert sd.comm == 0.0, "commission of %s is not 0" % sym                      # the D result equals the s3at one only with commission 0 (RU-3)
    pop = P1.population(sd)
    m15 = AUE.M15Data(sd)
    cand = AUE.swing_candidates(sd, m15, pop)
    return sd, m15, pop, cand


def simulate_symbol(sd, m15, pop, cand, exits=EXITS_ALL, stops=CU.STOPS, horizons=CU.HORIZONS) -> pd.DataFrame:
    """one frame: a row per (stop, exit, horizon, kind) x session with a trade valid in the net and the zero-cost pass (and an H3 exit bar for H3)."""
    dc = pop["DC"].to_numpy().astype(np.int64)
    n = len(pop)
    D = pop["D"].to_numpy(float)
    e = pop["e"].to_numpy().astype(np.int64)
    t_entry = sd.t[e]
    wd = (t_entry // 86400 + 3) % 7
    frames = []
    for st, ex, hz in itertools.product(stops, exits, horizons):
        g = {}
        for cost in ("net", "zero"):
            for side in (1, -1):
                g[(cost, side)] = AUE.simulate_au(sd, m15, pop, cand, st, ex, hz, side, cost)
        for side in (1, -1):                                             # financing (net pass): RU-14
            r = g[("net", side)]
            idx = np.flatnonzero(r["valid"])
            fin_tab, fin_pct, nights = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
            if len(idx):
                fp = T.financing_price(np.full(len(idx), side), r["e"][idx], r["ix"][idx], r["fill"][idx], sd.M, sd.W, sd.CP, sd.fs)
                fin_tab[idx], fin_pct[idx], nights[idx] = fp["tab"], fp["pct"], fp["nights"]
                assert np.isfinite(fin_tab[idx]).all(), "no financing by the swap table for %s" % sd.sym
            r["fin_tab"], r["fin_pct"], r["nights"] = fin_tab, fin_pct, nights
            r["R_fin"] = r["R"] - fin_tab / r["dist"]
            r["R_finpct"] = r["R"] - fin_pct / r["dist"]
        for kind in CU.KINDS:
            side = dc if kind == "with" else -dc

            def pk(cost, key, side=side):
                return np.where(side > 0, g[(cost, 1)][key], g[(cost, -1)][key])
            valid = pk("net", "valid").astype(bool) & pk("zero", "valid").astype(bool)
            idx = np.flatnonzero(valid)
            if not len(idx):
                continue
            ix = pk("net", "ix")[idx].astype(np.int64)
            reason = pk("net", "reason")[idx].astype(int)
            dist = pk("net", "dist")[idx]
            pnl_net = pk("net", "pnl")[idx]
            ft, fpc = pk("net", "fin_tab")[idx], pk("net", "fin_pct")[idx]
            Di = D[idx]
            f = pd.DataFrame({"symbol": sd.sym, "kind": kind, "stop": st, "exit": ex, "horizon": hz, "q": pop["q"].to_numpy()[idx], "part": pop["part"].to_numpy()[idx], "year": pop["year"].to_numpy()[idx],
                              "side": side[idx], "t_entry": t_entry[idx], "t_exit": sd.t[ix], "D": Di, "dist_D": dist / Di, "reason": reason,
                              "R_net": pk("net", "R")[idx], "R_fin": pk("net", "R_fin")[idx], "R_finpct": pk("net", "R_finpct")[idx], "R_zero": pk("zero", "R")[idx],
                              "D_net": pnl_net / Di, "D_fin": (pnl_net - ft) / Di, "D_finpct": (pnl_net - fpc) / Di, "D_zero": pk("zero", "pnl")[idx] / Di,
                              "hold_h": (sd.t[ix] - t_entry[idx]) / 3600.0, "nights": pk("net", "nights")[idx], "weekday": wd[idx],
                              "R_altL_fin": np.where(g[("net", 1)]["valid"], g[("net", 1)]["R_fin"], np.nan)[idx], "R_altS_fin": np.where(g[("net", -1)]["valid"], g[("net", -1)]["R_fin"], np.nan)[idx],
                              "R_altL_net": np.where(g[("net", 1)]["valid"], g[("net", 1)]["R"], np.nan)[idx], "R_altS_net": np.where(g[("net", -1)]["valid"], g[("net", -1)]["R"], np.nan)[idx],
                              "spring_lowered": pk("net", "lowered")[idx],
                              "tgt_dist_D": (side * (pk("net", "target") - pk("net", "fill")))[idx] / Di})
            frames.append(f)
    out = pd.concat(frames, ignore_index=True)
    return out


def split_frames(trades: pd.DataFrame) -> dict:
    """{(kind, stop, exit, horizon): frame}"""
    return {k: g for k, g in trades.groupby(["kind", "stop", "exit", "horizon"], sort=False)}


def cell_trades(fr: dict, kind, stop, ex, hz, unit) -> pd.DataFrame:
    g = fr[(kind, stop, ex, hz)]
    return g[g["symbol"].isin(UNITS[unit]).to_numpy()]


# ------------------------------------------------------------------------------------------ statistics
def results_table(fr: dict, rcol: str, defs) -> pd.DataFrame:
    rows = []
    for (kind, st, ex, hz, unit) in defs:
        g = cell_trades(fr, kind, st, ex, hz, unit)
        a = {"t_entry": g["t_entry"].to_numpy(), "t_exit": g["t_exit"].to_numpy(), "r": g[rcol].to_numpy(float), "side": g["side"].to_numpy(),
             "inst": pd.factorize(g["symbol"])[0], "stop_a": g["dist_D"].to_numpy(float), "floor": np.zeros(len(g))}
        for rr in stats.definition_rows(a, CS.BOUNDARY):
            rows.append({"tf": TF, "track": TRACK, "group": unit, "cell": "%s:%s" % (TRACK, unit), "setup": kind, "filter": st, "exit": "%s-%s" % (ex, hz), "variant_id": vid(kind, st, ex, hz, unit), **rr})
    return pd.DataFrame(rows)


def wide_all(res: dict) -> pd.DataFrame:
    """wide table of the primary (R_fin) with the zero-cost and the no-financing (R_net, s3at basis) numbers beside it."""
    w = stats.wide_table(res["fin"])
    w0, wn = stats.wide_table(res["zero"]), stats.wide_table(res["net"])
    keep = ["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "n_all", "mean_r_all", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B"]
    z = w0[keep].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    nn = wn[keep + ["pass_A", "pass_B", "survivor"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_net")
    w = w.merge(z, on="variant_id", how="left").merge(nn, on="variant_id", how="left")
    p = w["variant_id"].str.extract(VID_RE.pattern)
    w["counted"] = p[0] == "SAU"
    w["kind"], w["stop"], w["exit"], w["horizon"], w["unit"] = p[1], p[2], p[3], p[4], p[5]
    return w


def exit_shares(r: np.ndarray) -> dict:
    return {"share_stop": float(np.isin(r, (1, 2)).mean()), "share_target": float((r == 3).mean()), "share_channel": float((r == 6).mean()), "share_trail": float(np.isin(r, (7, 8)).mean()),
            "share_time": float((r == 0).mean()), "share_gap_exit": float(np.isin(r, (2, 8)).mean())}


def pooled_table(fr: dict, part: str, defs) -> pd.DataFrame:
    rows = []
    for (kind, st, ex, hz, unit) in defs:
        g0 = cell_trades(fr, kind, st, ex, hz, unit)
        g0 = g0[g0["part"] == part]
        for side, g in (("both", g0), ("long", g0[g0["side"] > 0]), ("short", g0[g0["side"] < 0])):
            n = len(g)
            row = {"variant_id": vid(kind, st, ex, hz, unit), "unit": unit, "kind": kind, "stop": st, "exit": ex, "horizon": hz, "part": part, "side": side, "n": n}
            if n:
                row.update({"mean_R_net": g["R_net"].mean(), "mean_R_fin": g["R_fin"].mean(), "mean_R_finpct": g["R_finpct"].mean(), "mean_R_zero": g["R_zero"].mean(),
                            "mean_D_net": g["D_net"].mean(), "mean_D_fin": g["D_fin"].mean(), "mean_D_finpct": g["D_finpct"].mean(), "mean_D_zero": g["D_zero"].mean(),
                            "median_R_fin": g["R_fin"].median(), "win_rate_fin": (g["R_fin"] > 0).mean(), "win_rate_net": (g["R_net"] > 0).mean(), "mean_dist_D": g["dist_D"].mean(),
                            **exit_shares(g["reason"].to_numpy()), "mean_hold_h": g["hold_h"].mean(), "mean_nights": g["nights"].mean()})
            rows.append(row)
    return pd.DataFrame(rows)


def definitions_table(wide: pd.DataFrame, pooled: dict) -> pd.DataFrame:
    """one row per definition: parts A and B side by side (n, mean R and D after costs and at zero cost, win rate, weekly t, exit shares, holding time)."""
    cols = ["n", "mean_R_net", "mean_R_fin", "mean_R_finpct", "mean_R_zero", "mean_D_net", "mean_D_fin", "mean_D_finpct", "mean_D_zero", "win_rate_fin", "win_rate_net", "share_stop", "share_target", "share_channel", "share_trail", "share_time", "mean_hold_h"]
    out = wide[["variant_id", "counted", "unit", "kind", "stop", "exit", "horizon"]].copy()
    for part in ("A", "B"):
        p = pooled[part]
        p = p[p["side"] == "both"].set_index("variant_id")
        for c_ in cols:
            out["%s_%s" % (c_, part)] = out["variant_id"].map(p[c_])
        w = wide.set_index("variant_id")
        out["t_weekly_fin_%s" % part] = out["variant_id"].map(w["t_weekly_%s" % part])
        out["t_weekly_net_%s" % part] = out["variant_id"].map(w["t_weekly_%s_net" % part])
        out["t_weekly_zero_%s" % part] = out["variant_id"].map(w["t_weekly_%s_zero" % part])
    w = wide.set_index("variant_id")
    for c_ in ("pass_A", "pass_B", "survivor", "pass_A_net", "pass_B_net", "survivor_net"):
        out[c_] = out["variant_id"].map(w[c_])
    return out


def by_year_table(fr: dict, part: str, defs) -> pd.DataFrame:
    rows = []
    for (kind, st, ex, hz, unit) in defs:
        g0 = cell_trades(fr, kind, st, ex, hz, unit)
        g0 = g0[g0["part"] == part]
        for year, gy in g0.groupby("year"):
            for side, g in (("both", gy), ("long", gy[gy["side"] > 0]), ("short", gy[gy["side"] < 0])):
                if len(g):
                    rows.append({"variant_id": vid(kind, st, ex, hz, unit), "part": part, "year": int(year), "side": side, "n": len(g), "mean_R_net": g["R_net"].mean(), "mean_R_fin": g["R_fin"].mean(),
                                 "mean_R_zero": g["R_zero"].mean(), "mean_D_net": g["D_net"].mean(), "mean_D_fin": g["D_fin"].mean(), "mean_D_zero": g["D_zero"].mean()})
    return pd.DataFrame(rows)


def diag_table(fr: dict, part: str, defs) -> pd.DataFrame:
    """break-it diagnostics per definition and part (R_fin and D_fin): median, without the 5 largest wins, by year, long / short, without Friday entries, always long / always short on the same sessions."""
    rows = []
    for (kind, st, ex, hz, unit) in defs:
        g = cell_trades(fr, kind, st, ex, hz, unit)
        g = g[g["part"] == part]
        if not len(g):
            continue
        r = g["R_fin"].to_numpy()
        d = g["D_fin"].to_numpy()
        ro, do = np.sort(r), np.sort(d)
        ym = g.groupby("year")["R_fin"].mean()
        yd = g.groupby("year")["D_fin"].mean()
        fri = g["weekday"].to_numpy() == 4
        rows.append({"variant_id": vid(kind, st, ex, hz, unit), "part": part, "n": len(g), "mean_R_fin": float(r.mean()), "median_R_fin": float(np.median(r)), "mean_D_fin": float(d.mean()),
                     "mean_R_fin_without_top5_wins": float(ro[:-5].mean()) if len(ro) > 5 else np.nan, "mean_D_fin_without_top5_wins": float(np.sort(d)[:-5].mean()) if len(d) > 5 else np.nan,
                     "mean_D_fin_without_top5_D_wins": float(do[:-5].mean()) if len(do) > 5 else np.nan, "top5_sum_R": float(ro[-5:].sum()), "total_sum_R": float(ro.sum()),
                     "n_years": int(len(ym)), "n_years_positive_R": int((ym > 0).sum()), "n_years_positive_D": int((yd > 0).sum()), "min_year_mean_R": float(ym.min()), "max_year_mean_R": float(ym.max()),
                     "mean_R_long": float(g.loc[g["side"] > 0, "R_fin"].mean()) if (g["side"] > 0).any() else np.nan, "n_long": int((g["side"] > 0).sum()),
                     "mean_R_short": float(g.loc[g["side"] < 0, "R_fin"].mean()) if (g["side"] < 0).any() else np.nan, "n_short": int((g["side"] < 0).sum()),
                     "mean_D_long": float(g.loc[g["side"] > 0, "D_fin"].mean()) if (g["side"] > 0).any() else np.nan, "mean_D_short": float(g.loc[g["side"] < 0, "D_fin"].mean()) if (g["side"] < 0).any() else np.nan,
                     "mean_R_always_long_same_sessions": float(g["R_altL_fin"].mean()), "mean_R_always_short_same_sessions": float(g["R_altS_fin"].mean()),
                     "mean_R_without_friday": float(r[~fri].mean()) if (~fri).any() else np.nan, "n_friday": int(fri.sum()), "n_instruments": int(g["symbol"].nunique()),
                     "spring_lowered_total": int(g["spring_lowered"].sum())})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ family summaries
def family_detail(wide: pd.DataFrame) -> pd.DataFrame:
    """per unit x kind x stop x horizon x exit: parts A / B means in R and D (after costs with financing, without financing, zero cost) and the difference to the baseline (exit none, same unit / kind / stop / horizon)."""
    pooled_cols = ["mean_D_fin", "mean_D_net", "mean_D_zero", "mean_R_fin", "mean_R_net", "mean_R_zero", "n"]
    rows = []
    base = wide[wide["exit"] == CU.BASE].set_index(["unit", "kind", "stop", "horizon"])
    for r in wide.itertuples(index=False):
        b = base.loc[(r.unit, r.kind, r.stop, r.horizon)]
        row = {"unit": r.unit, "kind": r.kind, "stop": r.stop, "horizon": r.horizon, "exit": r.exit, "counted": r.counted, "variant_id": r.variant_id}
        for p in ("A", "B"):
            for c_ in ("n_%s" % p, "mean_r_%s" % p, "mean_r_%s_net" % p, "mean_r_%s_zero" % p, "mean_D_fin_%s" % p, "mean_D_net_%s" % p, "mean_D_zero_%s" % p):
                row[c_] = getattr(r, c_)
                row["base_" + c_] = b[c_]
                if not c_.startswith("n_"):
                    row["diff_" + c_] = getattr(r, c_) - b[c_]
        rows.append(row)
    return pd.DataFrame(rows)


def family_summary(detail: pd.DataFrame) -> pd.DataFrame:
    """per unit x kind x horizon x exit: the mean over the two stops (unweighted) of mean D and mean R after costs (with financing), parts A and B, beside the baseline and the difference; and how many of the 2 stops are positive."""
    rows = []
    for (unit, kind, hz, ex), g in detail.groupby(["unit", "kind", "horizon", "exit"], sort=False):
        row = {"unit": unit, "kind": kind, "horizon": hz, "exit": ex, "definitions": len(g)}
        for p in ("A", "B"):
            for c_ in ("mean_D_fin", "mean_D_net", "mean_D_zero"):
                row["%s_%s" % (c_, p)] = g["%s_%s" % (c_, p)].mean()
                row["base_%s_%s" % (c_, p)] = g["base_%s_%s" % (c_, p)].mean()
            for c_, nm in (("mean_r_%s" % p, "mean_R_fin_%s" % p), ("mean_r_%s_net" % p, "mean_R_net_%s" % p), ("mean_r_%s_zero" % p, "mean_R_zero_%s" % p)):
                row[nm] = g[c_].mean()
                row["base_" + nm] = g["base_" + c_].mean()
            row["diff_mean_D_fin_%s" % p] = row["mean_D_fin_%s" % p] - row["base_mean_D_fin_%s" % p]
            row["diff_mean_R_fin_%s" % p] = row["mean_R_fin_%s" % p] - row["base_mean_R_fin_%s" % p]
            row["n_%s" % p] = g["n_%s" % p].mean()
            row["stops_positive_R_fin_%s" % p] = int((g["mean_r_%s" % p] > 0).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def per_trade_change(fr: dict, defs) -> pd.DataFrame:
    """paired by session against the baseline (same unit, kind, stop, horizon; same sessions): per exit family and part, the mean change in D per trade (after costs with financing; zero cost beside it), and the
    change split by the kind of the exit rule's own exit (stop / target / channel / trail / time): share of trades, mean change of those trades, contribution = share x mean change."""
    rows = []
    for (kind, st, ex, hz, unit) in defs:
        if ex == CU.BASE:
            continue
        g = cell_trades(fr, kind, st, ex, hz, unit)
        b = cell_trades(fr, kind, st, CU.BASE, hz, unit)
        m = g.merge(b[["symbol", "q", "D_fin", "D_zero", "D_net", "reason"]], on=["symbol", "q"], suffixes=("", "_base"), validate="one_to_one")
        assert len(m) == len(g) == len(b), (kind, st, ex, hz, unit, len(m), len(g), len(b))
        m["dD_fin"], m["dD_zero"], m["dD_net"] = m["D_fin"] - m["D_fin_base"], m["D_zero"] - m["D_zero_base"], m["D_net"] - m["D_net_base"]
        m["ekind"] = m["reason"].map(AUE.KIND_OF)
        for part in ("A", "B"):
            mp = m[m["part"] == part]
            if not len(mp):
                continue
            tot = {"variant_id": vid(kind, st, ex, hz, unit), "unit": unit, "kind": kind, "stop": st, "exit": ex, "horizon": hz, "part": part}
            rows.append({**tot, "exit_kind": "ALL", "n": len(mp), "share": 1.0, "mean_dD_fin": mp["dD_fin"].mean(), "mean_dD_net": mp["dD_net"].mean(), "mean_dD_zero": mp["dD_zero"].mean(), "contribution_dD_fin": mp["dD_fin"].mean(),
                         "mean_D_fin_exit_rule": mp["D_fin"].mean(), "mean_D_fin_baseline": mp["D_fin_base"].mean(), "share_base_time_exit": float((mp["reason_base"] == 0).mean())})
            for k in KIND_COLS:
                mk = mp[mp["ekind"] == k]
                if len(mk):
                    rows.append({**tot, "exit_kind": k, "n": len(mk), "share": len(mk) / len(mp), "mean_dD_fin": mk["dD_fin"].mean(), "mean_dD_net": mk["dD_net"].mean(), "mean_dD_zero": mk["dD_zero"].mean(),
                                 "contribution_dD_fin": len(mk) / len(mp) * mk["dD_fin"].mean(), "mean_D_fin_exit_rule": mk["D_fin"].mean(), "mean_D_fin_baseline": mk["D_fin_base"].mean(),
                                 "share_base_time_exit": float((mk["reason_base"] == 0).mean())})
    return pd.DataFrame(rows)


def per_trade_change_family(ptc: pd.DataFrame) -> pd.DataFrame:
    """per exit family x exit kind x part: the mean over all definitions of the exit family (units, kinds, stops, horizons; unweighted) of share and contribution."""
    g = ptc.groupby(["exit", "part", "exit_kind"])[["share", "mean_dD_fin", "mean_dD_zero", "contribution_dD_fin"]].mean().reset_index()
    return g


# ------------------------------------------------------------------------------------------ counts
def counts_table(wide: pd.DataFrame) -> pd.DataFrame:
    w = wide[wide["counted"]]
    n_def = len(w)
    ea, es = stats.chance(n_def)

    def line(scope, g, basis):
        sfx = "" if basis == "R_fin" else "_net"
        pa, sv = ("pass_A", "survivor") if basis == "R_fin" else ("pass_A_net", "survivor_net")
        mr_a = g["mean_r_A"] if basis == "R_fin" else g["mean_r_A_net"]
        mr_b = g["mean_r_B"] if basis == "R_fin" else g["mean_r_B_net"]
        return {"scope": scope, "basis": basis, "tested": len(g), "passed_A": int(g[pa].sum()), "survivors": int(g[sv].sum()), "positive_after_costs_A": int((mr_a > 0).sum()), "positive_after_costs_B": int((mr_b > 0).sum()),
                "positive_after_costs_A_and_B": int(((mr_a > 0) & (mr_b > 0)).sum()), "positive_zero_cost_A": int((g["mean_r_A_zero"] > 0).sum()), "positive_zero_cost_B": int((g["mean_r_B_zero"] > 0).sum()),
                "positive_zero_cost_A_and_B": int(((g["mean_r_A_zero"] > 0) & (g["mean_r_B_zero"] > 0)).sum()), "n_ge_200_A": int((g["n_A"] >= 200).sum()), "t_ge_3_A": int((g["t_weekly_A" + sfx] >= 3).sum())}
    rows = []
    for basis in ("R_fin", "R_net"):
        r = line("all %d counted definitions" % n_def, w, basis)
        r["expected_passed_A_by_chance"], r["expected_survivors_by_chance"] = ea, es
        rows.append(r)
        for key in ("unit", "kind", "stop", "exit", "horizon"):
            for v, g in w.groupby(key):
                rows.append(line("%s=%s" % (key, v), g, basis))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ random benchmark (RT-10 with the exit rules)
def benchmark_one(fr: dict, kind, stop, ex, hz, unit, n_sets, seed, basis="fin") -> dict:
    """the same sessions (per symbol and part; sessions with a valid trade on both sides), each with a random side; version 'share' = P(long) the definition's long share in that symbol and part; 'half' = 0.5."""
    rng = np.random.default_rng(seed)
    g = cell_trades(fr, kind, stop, ex, hz, unit)
    cl, cs = ("R_altL_fin", "R_altS_fin") if basis == "fin" else ("R_altL_net", "R_altS_net")
    plan = []
    for sym in UNITS[unit]:
        for part in ("A", "B"):
            h = g[(g["symbol"] == sym) & (g["part"] == part)]
            hv = h[np.isfinite(h[cl]) & np.isfinite(h[cs])]
            if not len(hv):
                continue
            plan.append((part, float((h["side"] > 0).mean()), M.week_index(hv["t_entry"].to_numpy()), hv[cl].to_numpy(), hv[cs].to_numpy()))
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


# ------------------------------------------------------------------------------------------ reuse check against the logged 3at cells
def _d6(a, b) -> float:
    """difference after rounding the new value to the 6 significant digits in which the s3at tables were written (write_table float_format %.6g)."""
    if not (np.isfinite(a) and np.isfinite(b)):
        return 0.0 if (not np.isfinite(a) and not np.isfinite(b)) else float("inf")
    return float(abs(float("%.6g" % a) - b))


def reuse_check(res_net: pd.DataFrame, res_zero: pd.DataFrame, pooled: dict, at_dir, run_at="P3-0185") -> pd.DataFrame:
    """exit none, H1 of this engine against the s3at cells SAT-<kind>-all-<stop>-T0-B0-M1-<unit> (run P3-0185): n, mean R, weekly t, win rate, share of instruments positive (net and zero cost, part A, B, all, side both / long / short) and the mean D
    (part A / B, net and zero cost, from the pooled tables). Every column is compared; the table lists each comparison."""
    from pathlib import Path
    at = Path(at_dir)
    a_net = pd.read_csv(at / ("at2_%s_results_net.csv.gz" % run_at), comment="#")
    a_zero = pd.read_csv(at / ("at2_%s_results_zero_cost.csv.gz" % run_at), comment="#")
    a_pool = {p: pd.read_csv(at / ("at2_%s_part%s_cells_pooled.csv.gz" % (run_at, p)), comment="#") for p in ("A", "B")}
    rows = []
    for (kind, st, ex, hz, unit) in reference_definitions():
        if hz != "H1":
            continue
        v_new, v_old = vid(kind, st, ex, hz, unit), "SAT-%s-all-%s-T0-B0-M1-%s" % (kind, st, unit)
        for basis, new, old in (("net", res_net, a_net), ("zero", res_zero, a_zero)):
            n_ = new[new["variant_id"] == v_new].set_index(["part", "side"])
            o_ = old[old["variant_id"] == v_old].set_index(["part", "side"])
            assert len(o_) > 0, v_old
            for (part, side) in o_.index:
                for col in ("n", "mean_r", "median_r", "win_rate", "t_weekly", "share_inst_pos", "n_inst"):
                    a, b = n_.loc[(part, side), col], o_.loc[(part, side), col]
                    rows.append({"variant_new": v_new, "variant_3at": v_old, "basis": basis, "part": part, "side": side, "column": col, "new": a, "3at": b, "abs_diff": _d6(a, b)})
        for part in ("A", "B"):
            n_ = pooled[part][(pooled[part]["variant_id"] == v_new)].set_index("side")
            o_ = a_pool[part][(a_pool[part]["variant_id"] == v_old)].set_index("side")
            for side in ("both", "long", "short"):
                if side not in o_.index:
                    continue
                for new_col, old_col, basis in (("mean_D_net", "mean_D_net", "net"), ("mean_D_zero", "mean_D_zero", "zero"), ("mean_R_net", "mean_R_net", "net"), ("mean_R_zero", "mean_R_zero", "zero"), ("n", "n", "net")):
                    a, b = n_.loc[side, new_col], o_.loc[side, old_col]
                    rows.append({"variant_new": v_new, "variant_3at": v_old, "basis": basis, "part": part, "side": side, "column": "pooled_" + new_col, "new": a, "3at": b, "abs_diff": _d6(a, b)})
    return pd.DataFrame(rows)


def add_D_means(wide: pd.DataFrame, pooled: dict) -> pd.DataFrame:
    """mean D (with financing / without / zero cost) of part A and B from the pooled tables (side both)."""
    out = wide.copy()
    for part in ("A", "B"):
        p = pooled[part]
        p = p[p["side"] == "both"].set_index("variant_id")
        for c_ in ("mean_D_fin", "mean_D_net", "mean_D_zero", "mean_D_finpct", "mean_R_finpct"):
            out["%s_%s" % (c_, part)] = out["variant_id"].map(p[c_])
    return out
