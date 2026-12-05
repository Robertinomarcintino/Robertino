# -*- coding: utf-8 -*-
"""Rows of section 3az: from the trades of every instrument of a row to the tables of the addendum's "Judging" (parts A / B, long / short, per instrument, by year, exits, nights and financing,
controls, benchmark). The statistics are those of research/p3_setups/sim/stats.py (block, wide_table, survivor rule of s3c); only the part mask differs: part A / B is decided per trade by the
A / B boundary of the trade's own instrument (addendum 17, under the block A table), so a row can mix tracks."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_setups.sim import randbench as RB
from research.p3_setups.sim import stats

from . import control as CT
from . import defs as D
from . import signals as S
from . import sim as SM

SIDES = stats.SIDES
PARTS = stats.PARTS


# ------------------------------------------------------------------------------------------ one instrument
def instrument_trades(v: str, u, spec, max_bars=None) -> dict:
    """Trades of definition ``v`` on one prepared unit u (arrays t, o, h, l, c, A, sp, ok, comm), with entry / exit times, nights and the financing estimate. Also the status counts."""
    sig, res = SM.simulate(v, u.o, u.h, u.l, u.c, u.sp, u.ok, u.A, max_bars)
    tr = SM.trades(sig, res, u.comm)
    step = {"M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}[u.tf]
    fin = SM.financing(tr, u.t, u.c, step, spec)
    out = dict(tr)
    out["t_entry"] = u.t[tr["ie"]]
    out["t_exit"] = u.t[tr["ix"]]
    out["nights"] = fin["nights"]
    out["fin_r"] = fin["fin_r"]
    out["n_signals"] = int(len(sig["sig_i"]))
    out["status_counts"] = np.bincount(res["status"], minlength=10)
    return out


def assemble(insts: list) -> dict:
    """insts: [(symbol, boundary, trade dict)] -> arrays over all trades of the row: the trade columns plus inst (index into insts) and bnd (the instrument's boundary)."""
    keys = ["side", "ie", "ix", "t_entry", "t_exit", "r", "reason", "held", "stop_a", "nights", "fin_r", "fill", "dist"]
    a = {k: [] for k in keys}
    a["inst"], a["bnd"] = [], []
    for ii, (sym, bnd, tr) in enumerate(insts):
        n = len(tr["r"])
        for k in keys:
            a[k].append(np.asarray(tr[k]))
        a["inst"].append(np.full(n, ii, np.int32))
        a["bnd"].append(np.full(n, bnd, np.int64))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in a.items()}
    out["floor"] = np.zeros(len(out["r"]), bool)
    return out


def part_masks(a: dict) -> dict:
    m = a["t_entry"] < a["bnd"]
    return {"A": m, "B": ~m, "all": np.ones(len(m), bool)}


def pf(r) -> float:
    return V.profit_factor(r)


# ------------------------------------------------------------------------------------------ tables
def results_rows(a: dict, head: dict) -> list:
    """Part x side rows exactly as stats.definition_rows, with the parts decided per instrument."""
    pm, sm = part_masks(a), stats.side_masks(a["side"])
    out = []
    for p in PARTS:
        for s in SIDES:
            m = pm[p] & sm[s]
            row = {**head, "part": p, "side": s, **stats.block(a["r"][m], a["t_entry"][m], a["inst"][m], a["stop_a"][m], a["floor"][m])}
            if p == "A" and s == "both":
                row["share_exit_after_boundary"] = float((a["t_exit"][m] >= a["bnd"][m]).mean()) if m.any() else np.nan
            out.append(row)
    return out


def instrument_rows(a: dict, symbols: list, bounds: list, head: dict) -> list:
    """Per instrument and part: trades, mean R, PF, win rate, weekly t (of that instrument alone), sum R, long and short means."""
    pm = part_masks(a)
    rows = []
    for ii, sym in enumerate(symbols):
        for p in PARTS:
            m = pm[p] & (a["inst"] == ii)
            r = a["r"][m]
            row = {**head, "symbol": sym, "boundary": int(bounds[ii]), "part": p, "n": int(m.sum())}
            if m.any():
                t, w, mean = M.weekly_t_events(M.week_index(a["t_entry"][m]), r)
                sd = a["side"][m]
                row.update({"mean_r": float(mean), "pf": pf(r), "win_rate": float((r > 0).mean()), "t_weekly": float(t), "n_weeks": int(w), "sum_r": float(r.sum()),
                            "n_long": int((sd > 0).sum()), "mean_r_long": float(r[sd > 0].mean()) if (sd > 0).any() else np.nan,
                            "n_short": int((sd < 0).sum()), "mean_r_short": float(r[sd < 0].mean()) if (sd < 0).any() else np.nan})
            rows.append(row)
    return rows


def year_rows(a: dict, head: dict) -> list:
    """By entry year and side (the year of the entry bar's open, server time): trades, sum of R after costs, mean R, part."""
    if not len(a["r"]):
        return []
    yr = pd.to_datetime(a["t_entry"], unit="s").year
    pa = np.where(part_masks(a)["A"], "A", "B")
    df = pd.DataFrame({"year": yr, "side": np.where(a["side"] > 0, "long", "short"), "part": pa, "r": a["r"]})
    rows = []
    for side_key, d in (("both", df), ("long", df[df["side"] == "long"]), ("short", df[df["side"] == "short"])):
        if not len(d):
            continue
        g = d.groupby("year")["r"].agg(["size", "sum", "mean"]).reset_index()
        for r in g.itertuples(index=False):
            rows.append({**head, "year": int(r.year), "side": side_key, "n": int(r[1]), "sum_r": float(r[2]), "mean_r": float(r[3])})
    return rows


def exit_rows(a: dict, head: dict, v: str) -> list:
    """Trades by exit reason and part; ended_by_bar_limit counts the reason R_TIME for V1 to V3 (V4: the close of the second bar is the rule itself, shown as its own reason)."""
    pm = part_masks(a)
    rows = []
    for p in PARTS:
        m = pm[p]
        row = {**head, "part": p, "n": int(m.sum())}
        for code, nm in D.REASONS.items():
            row["n_" + nm] = int((a["reason"][m] == code).sum())
        row["ended_by_bar_limit"] = int((a["reason"][m] == D.R_TIME).sum()) if v != "V4" else 0
        row["bar_limit"] = D.DEFS[v]["max_bars"] if v != "V4" else 2
        row["mean_held_bars"] = float(a["held"][m].mean()) if m.any() else np.nan
        row["median_held_bars"] = float(np.median(a["held"][m])) if m.any() else np.nan
        rows.append(row)
    return rows


def _mean(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if len(x) else np.nan


def fin_rows(a: dict, head: dict) -> list:
    """Nights held per trade and the financing estimate (today's swap table as it is, nights x table) with the mean R after it; per part and side."""
    pm, sm = part_masks(a), stats.side_masks(a["side"])
    rows = []
    for p in PARTS:
        for s in SIDES:
            m = pm[p] & sm[s]
            r, ft, nt = a["r"][m].astype(float), a["fin_r"][m].astype(float), a["nights"][m].astype(float)
            ok = np.isfinite(ft)
            rows.append({**head, "part": p, "side": s, "n": int(m.sum()), "n_fin_available": int(ok.sum()), "mean_nights": _mean(nt), "median_nights": float(np.median(nt)) if len(nt) else np.nan,
                         "share_held_overnight": float((nt >= 1).mean()) if len(nt) else np.nan, "mean_r_no_financing": _mean(r), "mean_financing_R": _mean(ft),
                         "mean_r_no_financing_same_trades": _mean(r[ok]), "mean_r_after_financing": _mean(r[ok] - ft[ok]),
                         "pf_after_financing": pf(r[ok] - ft[ok]) if ok.any() else np.nan})
    return rows


def extreme_rows(a: dict, head: dict) -> list:
    """The largest and smallest R and stop distances of a row (the addendum has no floor and no cap on the distance: this shows what that does)."""
    if not len(a["r"]):
        return []
    sa = a["stop_a"].astype(float)
    return [{**head, "n": int(len(sa)), "min_stop_A": float(sa.min()), "p01_stop_A": float(np.percentile(sa, 1)), "median_stop_A": float(np.median(sa)), "max_stop_A": float(sa.max()),
             "n_stop_below_quarter_A": int((sa < 0.25).sum()), "min_r": float(a["r"].min()), "max_r": float(a["r"].max()), "n_r_below_minus_3": int((a["r"] < -3).sum()),
             "n_r_above_plus_10": int((a["r"] > 10).sum())}]


def funnel_row(head: dict, statuses: np.ndarray, n_signals: int, inst: str) -> dict:
    row = {**head, "symbol": inst, "signals": int(n_signals)}
    for code, nm in D.STATUS_NAMES.items():
        row["n_" + nm] = int(statuses[code])
    return row


# ------------------------------------------------------------------------------------------ controls and benchmark of a row
def unit_dict(u) -> dict:
    return {"t": u.t, "o": u.o, "h": u.h, "l": u.l, "c": u.c, "A": u.A, "sp": u.sp, "ok": u.ok, "comm": u.comm}


def control_rows(v: str, a: dict, units: list, bounds: list, symbols: list, head: dict, key1: int, n_sets: int = D.CTRL_SETS) -> list:
    """Block C: random entries with the definition's filter (close above / below EMA200 of the signal bar), the same numbers of long and short trades per instrument and part, hold times drawn with
    replacement from the definition's trades, the same stop. Reported next to the definition: mean R and profit factor of the definition, median and 5% to 95% range of the sets."""
    ud = [unit_dict(u) for u in units]
    filt = []
    for u in units:
        e = S.ema(u.c, D.DEFS[v]["ema"])
        with np.errstate(invalid="ignore"):
            filt.append((u.c > e, u.c < e))
    real = []
    for ii in range(len(units)):
        m = a["inst"] == ii
        real.append(CT.counts_of(a["side"][m], a["t_entry"][m], bounds[ii]))
    acc = CT.run_controls(ud, filt, bounds, real, a["held"].astype(np.int64), D.DEFS[v]["stop_a"], n_sets, key1)
    cs = CT.control_stats(acc)
    pm = part_masks(a)
    rows = []
    for p in PARTS:
        r = a["r"][pm[p]]
        d_mean = float(r.mean()) if len(r) else np.nan
        d_pf = pf(r) if len(r) else np.nan
        mm, pp = cs[p]["mean"], cs[p]["pf"]
        fm, fp = mm[np.isfinite(mm)], pp[np.isfinite(pp)]
        row = {**head, "part": p, "n_sets": int(n_sets), "seed_base": D.CTRL_SEED, "row_key": int(key1), "n_definition": int(len(r)), "n_per_set_mean": float(cs[p]["n"].mean()),
               "def_mean_r": d_mean, "def_pf": d_pf}
        for nm, arr in (("mean_r", fm), ("pf", fp)):
            row.update({"ctrl_%s_p05" % nm: float(np.percentile(arr, 5)) if len(arr) else np.nan, "ctrl_%s_median" % nm: float(np.median(arr)) if len(arr) else np.nan,
                        "ctrl_%s_p95" % nm: float(np.percentile(arr, 95)) if len(arr) else np.nan, "ctrl_%s_mean" % nm: float(arr.mean()) if len(arr) else np.nan})
        row["pctile_def_mean_r"] = V.pctile(mm, d_mean)
        row["pctile_def_pf"] = V.pctile(pp, d_pf)
        rows.append(row)
    return rows


def benchmark_row(v: str, a: dict, units: list, bounds: list, obs: dict, head: dict, key1: int, key2: int, n_sets: int = D.BENCH_SETS) -> dict:
    ud = [unit_dict(u) for u in units]
    real = []
    for ii in range(len(units)):
        m = a["inst"] == ii
        real.append(CT.counts_of(a["side"][m], a["t_entry"][m], bounds[ii]))
    rb = CT.run_benchmark(ud, real, bounds, a["stop_a"].astype(np.float64), a["held"].astype(np.int64), v, n_sets, key1, key2)
    row = RB.percentile_row(obs, rb)
    row.update({**head, "seed_base": D.BENCH_SEED, "row_key": int(key1), "obs_mean_A": obs["mean_A"], "obs_t_A": obs["t_A"], "obs_mean_B": obs["mean_B"], "obs_t_B": obs["t_B"]})
    return row


# ------------------------------------------------------------------------------------------ registry
def registry_row(head: dict, a: dict, run_id: str, dh: str, date: str, group: str, tf: str, direction: str, v: str) -> dict:
    r = a["r"]
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    return {"variant_id": head["variant_id"], "run_id": run_id, "date": date, "phase": "3", "family": D.FAMILY, "rules_hash": hashlib.sha256(D.RULES_TEXT[v].encode()).hexdigest(),
            "instrument_group": group, "timeframe": tf, "direction": direction, "period": "discovery", "data_hash": dh[:16], "cost_model": D.COST_MODEL, "n_trades": int(len(r)),
            "win_rate": f(float((r > 0).mean()) if len(r) else np.nan), "profit_factor": f(pf(r) if len(r) else np.nan), "reward_risk": f(stats.reward_risk(r)),
            "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""}
