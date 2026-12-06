# -*- coding: utf-8 -*-
"""Rows of addendum 19: frozen check, plan rule (affordability), unit preparation, V7 trades of an instrument, row tables, controls, benchmark, registry."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from research.common import dataloader as dl
from research.p3_atlas import common as C
from research.p3_search import harness as H
from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_setups.sim import randbench as RB
from research.p3_setups.sim import stats
from research.p3_trend import libz as Z
from research.p3_videoset import analysis as AN
from research.p3_videoset import control as CT
from research.p3_videoset import data as DT
from research.p3_videoset import defs as D0
from research.p3_videoset import signals as S
from research.p3_videoset import sim as SM

from . import alphatrend as AT
from . import defs as D
from . import wrapper as W

STEP = {"M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}


def assert_frozen() -> dict:
    """Addendum 19's sha256, the loader rules, the data hash and the cost model of research/p3_videoset/defs.py, and the cell list of s3ar."""
    a = DT.sha256_file(D.ADDENDUM)
    assert a == D.ADDENDUM_SHA, "addendum 19 hash %s differs from the frozen one" % a
    assert H.loader_rules_version() == D.LOADER_RULES == D0.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    assert dh == D.DATA_HASH == D0.DATA_HASH, "data hash %s" % dh
    assert dl.COST_MODEL == D.COST_MODEL == D0.COST_MODEL, "cost model %s" % dl.COST_MODEL
    cl = DT.sha256_file(D.CELL_LIST)
    assert cl == D.CELL_LIST_SHA, "cell list differs from the one of s3ar"
    return {"addendum19_sha256": a, "data_hash_full": dh, "cell_list_file_sha256": cl}


def affordable(symbol: str, tf: str):
    """The programme's own flag (universe_groups, column affordable_<tf>): True / False; None where the programme has no flag for the bar size (M15)."""
    col = "affordable_" + tf
    row = DT.universe_row(symbol)
    if col not in row:
        return None
    return int(row[col]) == 1


def prep_checked(symbol: str, tf: str):
    """Unit by the programme's preparation, plus the tick-volume checks: the frame is aligned bar for bar and every bar has a finite positive tick volume. Raises ValueError otherwise."""
    u = DT.prep(symbol, tf)
    f = u.frame
    if "tick_volume" not in f.columns:
        raise ValueError("no tick volume column")
    if len(f) != len(u.t) or not (f["time"].to_numpy(np.int64) == u.t).all():
        raise ValueError("tick volume not aligned with the unit")
    tv = f["tick_volume"].to_numpy(np.float64)
    if not np.isfinite(tv).any() or not (tv[np.isfinite(tv)] > 0).any():
        raise ValueError("no usable tick volume")
    return u


def tick_report(u) -> dict:
    tv = u.frame["tick_volume"].to_numpy(np.float64)
    return {"tf": u.tf, "symbol": u.symbol, "n_bars": int(len(tv)), "n_missing": int((~np.isfinite(tv)).sum()), "n_zero_or_negative": int((np.nan_to_num(tv, nan=0.0) <= 0).sum()),
            "min": float(np.nanmin(tv)), "median": float(np.nanmedian(tv)), "max": float(np.nanmax(tv)), "aligned_with_unit": True}


def instrument_trades(u, spec) -> dict:
    """V7 trades of one prepared unit with entry / exit times, nights and the financing estimate; status counts; label counts."""
    g = W.v7_signals(u)
    sig, res = W.simulate(u, g["sig"])
    atr20 = u.A
    tr = W.trades(sig, res, u.comm, unit_alt=atr20)
    fin = SM.financing(tr, u.t, u.c, STEP[u.tf], spec)
    out = dict(tr)
    out["t_entry"], out["t_exit"] = u.t[tr["ie"]], u.t[tr["ix"]]
    out["nights"], out["fin_r"] = fin["nights"], fin["fin_r"]
    out["n_signals"] = int(len(sig["sig_i"]))
    out["status_counts"] = np.bincount(res["status"], minlength=10)
    out["n_buy"], out["n_sell"] = int(g["at"]["buy"][D.WARMUP:].sum()), int(g["at"]["sell"][D.WARMUP:].sum())
    return out


def assemble(insts: list) -> dict:
    a = AN.assemble(insts)
    a["stop_in_alt"] = np.concatenate([np.asarray(tr["stop_in_alt"], float) for _, _, tr in insts]) if insts else np.zeros(0)
    return a


def exit_rows(a, head) -> list:
    pm = AN.part_masks(a)
    rows = []
    for p in AN.PARTS:
        m = pm[p]
        row = {**head, "part": p, "n": int(m.sum())}
        for code, nm in D0.REASONS.items():
            row["n_" + nm] = int((a["reason"][m] == code).sum())
        row["ended_by_bar_limit"] = int((a["reason"][m] == D0.R_TIME).sum())
        row["bar_limit"] = D.MAX_BARS
        row["mean_held_bars"] = float(a["held"][m].mean()) if m.any() else np.nan
        row["median_held_bars"] = float(np.median(a["held"][m])) if m.any() else np.nan
        rows.append(row)
    return rows


def extreme_rows(a, head) -> list:
    """Stop distance in the indicator's range (1.5 by construction) and in ATR(20) of the signal bar, and the extremes of R after costs."""
    if not len(a["r"]):
        return []
    sa = a["stop_in_alt"].astype(float)
    return [{**head, "n": int(len(sa)), "stop_in_range": D.STOP_K, "min_stop_ATR20": float(sa.min()), "p01_stop_ATR20": float(np.percentile(sa, 1)), "median_stop_ATR20": float(np.median(sa)),
             "max_stop_ATR20": float(sa.max()), "min_r": float(a["r"].min()), "max_r": float(a["r"].max()), "n_r_below_minus_3": int((a["r"] < -3).sum()), "n_r_above_plus_10": int((a["r"] > 10).sum())}]


def process_row(meta: dict, members: list) -> dict:
    """members: [{symbol, unit, bnd}]. Returns the tables' rows and the row arrays."""
    head = {"tf": meta["tf"], "track": meta["track"], "group": meta["group"], "cell": meta["cell"], "setup": "V7", "filter": "ema200", "exit": "XS_AT", "variant_id": meta["variant_id"]}
    insts, funnel, labels = [], [], []
    for m in members:
        tr = instrument_trades(m["unit"], Z.finance_spec(m["symbol"]))
        insts.append((m["symbol"], m["bnd"], tr))
        fr = AN.funnel_row(head, tr["status_counts"], tr["n_signals"], m["symbol"])
        fr.update({"labels_buy_after_warmup": tr["n_buy"], "labels_sell_after_warmup": tr["n_sell"]})
        funnel.append(fr)
    a = assemble(insts)
    symbols = [m["symbol"] for m in members]
    bounds = [m["bnd"] for m in members]
    res = AN.results_rows(a, head)
    wide = stats.wide_table(pd.DataFrame(res))
    out = {"head": head, "a": a, "results": res, "wide": wide, "instrument": AN.instrument_rows(a, symbols, bounds, head), "year": AN.year_rows(a, head), "exit": exit_rows(a, head),
           "fin": AN.fin_rows(a, head), "extreme": extreme_rows(a, head), "funnel": funnel, "bench": None}
    return out


def trade_frame(a: dict, symbols: list, head: dict) -> pd.DataFrame:
    n = len(a["r"])
    return pd.DataFrame({"variant_id": head["variant_id"], "symbol": [symbols[i] for i in a["inst"]], "side": a["side"], "t_entry": a["t_entry"], "t_exit": a["t_exit"], "fill": a["fill"],
                         "dist": a["dist"], "stop_in_atr20": a["stop_in_alt"], "r": a["r"], "reason": a["reason"], "held_bars": a["held"], "nights": a["nights"], "fin_r": a["fin_r"],
                         "part": np.where(a["t_entry"] < a["bnd"], "A", "B")}) if n else pd.DataFrame()


# ------------------------------------------------------------------------------------------ random controls and benchmark (stop unit = the indicator's range)
def unit_dict_v7(u) -> dict:
    """Unit arrays with A = the indicator's range, undefined for the first 250 bars (a random entry has no signal bar before bar 250, as the definition)."""
    a = W.v7_signals(u)["at"]["rng"].copy()
    a[:D.WARMUP] = np.nan
    d = AN.unit_dict(u)
    d["A"] = a
    return d


def control_rows(a: dict, units: list, bounds: list, symbols: list, head: dict, key1: int, n_sets: int) -> list:
    """Block C control (as analysis.control_rows) for V7: random entries with the EMA200 filter, same numbers of long / short trades per instrument and part, hold times drawn from the
    definition's trades (0 taken as 1), stop 1.5 x the indicator's range, same exit timing."""
    ud = [unit_dict_v7(u) for u in units]
    filt = []
    for u in units:
        e = S.ema(u.c, D.EMA_SPAN)
        with np.errstate(invalid="ignore"):
            filt.append((u.c > e, u.c < e))
    real = []
    for ii in range(len(units)):
        m = a["inst"] == ii
        real.append(CT.counts_of(a["side"][m], a["t_entry"][m], bounds[ii]))
    hold = np.maximum(a["held"].astype(np.int64), 1)
    acc = CT.run_controls(ud, filt, bounds, real, hold, D.STOP_K, n_sets, key1, D.CTRL_SEED_BASE)
    cs = CT.control_stats(acc)
    pm = AN.part_masks(a)
    rows = []
    for p in AN.PARTS:
        r = a["r"][pm[p]]
        d_mean = float(r.mean()) if len(r) else np.nan
        d_pf = AN.pf(r) if len(r) else np.nan
        mm, pp = cs[p]["mean"], cs[p]["pf"]
        fm, fp = mm[np.isfinite(mm)], pp[np.isfinite(pp)]
        row = {**head, "part": p, "n_sets": int(n_sets), "seed_base": D.CTRL_SEED_BASE, "row_key": int(key1), "n_definition": int(len(r)), "n_per_set_mean": float(cs[p]["n"].mean()),
               "def_mean_r": d_mean, "def_pf": d_pf}
        for nm, arr in (("mean_r", fm), ("pf", fp)):
            row.update({"ctrl_%s_p05" % nm: float(np.percentile(arr, 5)) if len(arr) else np.nan, "ctrl_%s_median" % nm: float(np.median(arr)) if len(arr) else np.nan,
                        "ctrl_%s_p95" % nm: float(np.percentile(arr, 95)) if len(arr) else np.nan, "ctrl_%s_mean" % nm: float(arr.mean()) if len(arr) else np.nan})
        row["pctile_def_mean_r"] = V.pctile(mm, d_mean)
        row["pctile_def_pf"] = V.pctile(pp, d_pf)
        row["above_p95_mean_r"] = bool(np.isfinite(d_mean) and len(fm) > 0 and d_mean > np.percentile(fm, 95))
        rows.append(row)
    return rows


def benchmark_row(a: dict, units: list, bounds: list, obs: dict, head: dict, key1: int, key2: int, n_sets: int = D0.BENCH_SETS) -> dict:
    """s3c benchmark of a part-A passer. The kernel path is that of V3 / V2 rows (no exit signal path in the random set, hold times drawn from the definition's trades, bar limit 1,024); the
    stop distance is 1.5 x the indicator's range (a['stop_a'] = 1.5 in range units)."""
    ud = [unit_dict_v7(u) for u in units]
    real = []
    for ii in range(len(units)):
        m = a["inst"] == ii
        real.append(CT.counts_of(a["side"][m], a["t_entry"][m], bounds[ii]))
    rb = CT.run_benchmark(ud, real, bounds, a["stop_a"].astype(np.float64), np.maximum(a["held"].astype(np.int64), 1), "V3", n_sets, key1, key2)
    row = RB.percentile_row(obs, rb)
    row.update({**head, "seed_base": D0.BENCH_SEED, "row_key": int(key1), "obs_mean_A": obs["mean_A"], "obs_t_A": obs["t_A"], "obs_mean_B": obs["mean_B"], "obs_t_B": obs["t_B"]})
    return row


def registry_row(head: dict, a: dict, run_id: str, dh: str, date: str, group: str, tf: str) -> dict:
    r = a["r"]
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    return {"variant_id": head["variant_id"], "run_id": run_id, "date": date, "phase": "3", "family": D.FAMILY, "rules_hash": hashlib.sha256(D.RULES_TEXT.encode()).hexdigest(),
            "instrument_group": group, "timeframe": tf, "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": D.COST_MODEL, "n_trades": int(len(r)),
            "win_rate": f(float((r > 0).mean()) if len(r) else np.nan), "profit_factor": f(AN.pf(r) if len(r) else np.nan), "reward_risk": f(stats.reward_risk(r)),
            "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""}
