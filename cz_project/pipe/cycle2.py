"""Cycle 2 (PREREG 22): 3 rule sets x 4 market groups = 12 candidates under portfolio v2, evaluated on train and
validation.  Usage:
  python -m pipe.cycle2 --forward runs/S3-0001/focus_forward_configs.json --out runs/C4-0001 --n-total 7111 --jobs 4
Writes candidates.csv, per_instrument.csv, per_month.csv, equity.parquet, frozen.json, run_meta.json, champion.json."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import configs as cfgmod
from . import costs, data, evalcore, optimize, portfolio as pf, run_stage, stats, validate, windows

RULES = {"R1": "BASE+G1_mom", "R2": "BASE+G1_H3", "R3": "BASE+V4"}
GROUPS = {
    "D-TREND": ["1W-1D__index", "1W-1D__commodity", "1W-1D__fx"],
    "H-TREND": ["1D-1H__index", "1D-1H__commodity"],
    "H4-TREND": ["4H-1H__index", "4H-1H__commodity"],
}
GROUPS["ALL-TREND"] = [s for g in ("D-TREND", "H-TREND", "H4-TREND") for s in GROUPS[g]]
KEEP = ["sid", "symbol", "entry_ts", "exit_ts", "unit", "direction", "grade", "r0", "r1", "r2", "ratr", "rsp2",
        "rsp3", "in_win", "in_train", "pos"]
GATES = ["g_trades", "g_train", "g_val", "g_cost", "g_monthly", "g_dd", "g_stab", "g_multiple", "g_cross"]
WF = validate.WF_FOLDS


def cid_of(rule, group):
    return f"C4:{rule}:{group}"


def study_vec(doc, study, name):
    c = [c for c in doc["studies"][study]["configs"] if c["name"] == name]
    if not c:
        raise KeyError(f"{study} has no config {name}")
    return c[0]["params"]


def collect(doc, splits_path, window, jobs, groups, rules, log=print, uni_factory=None):
    """-> {(study, rule): (trades df with inst/study/pair columns, study dict)}"""
    studies = {s["key"]: s for s in optimize.list_studies(splits_path)}
    need = sorted({s for g in groups.values() for s in g})
    out = {}
    for key in need:
        st = studies[key]
        t0 = time.time()
        uni = uni_factory(st, window) if uni_factory else evalcore.Universe(st["rows"], window, jobs=jobs)
        try:
            for rule, name in rules.items():
                df = uni.trades(cfgmod.dict_to_vec(study_vec(doc, key, name)))
                df = df[[c for c in KEEP if c in df.columns]].copy() if len(df) else df
                if len(df):
                    df["inst"] = st["pair"] + ":" + df.symbol
                    df["study"] = key
                    df["pair"] = st["pair"]
                    df["universe"] = st["universe"]
                out[(key, rule)] = (df, st)
        finally:
            uni.close()
        log(f"{key}: loaded + 3 rule sets in {time.time() - t0:.0f}s")
    return out


def monthly_table(exit_ts, r, f, d0, d1):
    dr, eq = pf.equity_v2(exit_ts, r, f, d0, d1)
    days = np.arange(d0, d1 + 1) * pf.DAY
    md = days.astype("datetime64[ns]").astype("datetime64[M]")
    exit_ts = np.asarray(exit_ts, np.int64)
    tm = exit_ts.astype("datetime64[ns]").astype("datetime64[M]") if len(exit_ts) else np.array([], "datetime64[M]")
    prev = np.r_[1.0, eq]
    rows = []
    for m in np.unique(md):
        idx = np.flatnonzero(md == m)
        sel = tm == m
        rr = np.asarray(r, float)[sel] if len(exit_ts) else np.array([])
        rows.append(dict(month=str(m), trades=int(sel.sum()), net_r=float(rr.sum()),
                         ret_pct=float((eq[idx[-1]] / prev[idx[0]] - 1) * 100)))
    return pd.DataFrame(rows)


def instrument_table(a, f, window_label):
    rows = []
    for inst, g in a.groupby("inst"):
        r = g.r0.to_numpy()
        gw, gl = r[r > 0].sum(), -r[r < 0].sum()
        rows.append(dict(window=window_label, inst=inst, pair=g.pair.iloc[0], universe=g.universe.iloc[0],
                         symbol=g.symbol.iloc[0], trades=len(r), net_r=float(r.sum()),
                         pf=float(gw / gl) if gl > 0 else (np.inf if gw > 0 else np.nan),
                         win_rate=float((r > 0).mean()), contrib_ret_pct_linear=float(r.sum() * f * 100)))
    return pd.DataFrame(rows)


def evaluate(cid, rule, group, parts, window):
    """parts: [(df, study dict)] -> (row, per_instrument df, per_month df, equity df, frozen dict)"""
    sts = [st for _, st in parts]
    rows_all = [r for st in sts for r in st["rows"]]
    df = pd.concat([d for d, _ in parts if len(d)], ignore_index=True)
    tw0 = int(min(r["t_warm"] for r in rows_all))
    tw1 = int(max(r["t_train_end"] for r in rows_all))
    vw0 = int(min(r["t_train_end"] for r in rows_all))
    vw1 = int(max(r["t_val_end"] for r in rows_all)) if window != "train" else tw1
    t_d0, t_d1 = pf.day_range(tw0, tw1)
    v_d0, v_d1 = pf.day_range(vw0, vw1)
    mask = pf.admit_v2(df.inst.to_numpy(), df.entry_ts.to_numpy(), df.exit_ts.to_numpy(), df.unit.to_numpy())
    df["adm"] = mask
    both = df[mask & (df.in_train | df.in_win)]
    fe = pf.estimate_f(both.entry_ts.to_numpy(), both.exit_ts.to_numpy(), t_d0, v_d1)
    f = fe["f"]
    T = df[mask & df.in_train]
    V = df[mask & df.in_win]
    row = dict(cand_id=cid, rule=rule, group=group, studies="|".join(st["key"] for st in sts), window=window,
               f=f, f_pct=f * 100, conc_p50=fe["p50"], conc_p95=fe["p95"], conc_max=fe["max"],
               n_raw_val_trades=int(df.in_win.sum()), n_instruments_val=int(V.inst.nunique()))
    t = pf.run_v2(T, t_d0, t_d1, f)
    v = pf.run_v2(V, v_d0, v_d1, f)
    for k, x in t.items():
        row["t_" + k] = x
    for k, x in v.items():
        row["v_" + k] = x
    row["v_long_trades"] = int((V.direction > 0).sum())
    row["v_short_trades"] = int((V.direction < 0).sum())
    row["v_net_r_long"] = float(V.loc[V.direction > 0, "r0"].sum())
    row["v_net_r_short"] = float(V.loc[V.direction < 0, "r0"].sum())
    # walk-forward (5 rolling folds over train+validation, config fixed): out-of-sample net R per fold
    nets = validate.walk_forward(both)
    row["wf_folds_positive"] = int(sum(x > 0 for x in nets))
    row["wf_fold_nets"] = json.dumps([round(x, 3) for x in nets])
    # cross-instrument (validation, admitted trades)
    inst = V.groupby("inst").agg(n=("r0", "size"), net_r=("r0", "sum"))
    n30 = inst[inst.n >= 30]
    row["n_inst_trading"], row["n_inst_ge30"] = len(inst), len(n30)
    row["inst_share_positive"] = float((n30.net_r > 0).mean()) if len(n30) else float("nan")
    if len(inst):
        best = inst.net_r.idxmax()
        rest = V[V.inst != best]
        vr = pf._v2_core(rest.exit_ts.to_numpy(), rest.r0.to_numpy(), f, v_d0, v_d1) if len(rest) else dict(net_ret_pct=0.0)
        row["best_instrument"], row["v_net_ret_pct_best_removed"] = best, vr["net_ret_pct"]
    else:
        row["best_instrument"], row["v_net_ret_pct_best_removed"] = "", 0.0
    row["g_cross"] = bool(len(n30) >= 5 and row["inst_share_positive"] >= 0.60 and row["v_net_ret_pct_best_removed"] > 0)
    # gates that depend only on this candidate
    row["g_trades"] = bool(row["t_trades"] >= 300 and row["v_trades"] >= 100)
    row["g_train"] = bool(row["t_net_r"] > 0 and row["t_pf"] >= 1.15)
    row["g_val"] = bool(row["v_net_r"] > 0 and row["v_pf"] >= 1.20)
    row["g_cost"] = bool(row["v_p1_net_r"] > 0)
    row["g_monthly"] = bool(row["v_pos_month_share"] >= 0.55 and row["v_best_month_share"] <= 0.30)
    row["g_dd"] = bool(row["v_max_dd_pct"] <= 20.0 and row["v_ret_over_dd"] >= 2.0)
    row["g_stab"] = bool(row["v_r2_logeq"] >= 0.80 and row["wf_folds_positive"] >= 4)
    # tables
    pi = pd.concat([instrument_table(T, f, "train"), instrument_table(V, f, "validation")], ignore_index=True)
    pi.insert(0, "cand_id", cid)
    pm = pd.concat([monthly_table(T.exit_ts, T.r0, f, t_d0, t_d1).assign(window="train"),
                    monthly_table(V.exit_ts, V.r0, f, v_d0, v_d1).assign(window="validation")], ignore_index=True)
    pm.insert(0, "cand_id", cid)
    allw = df[mask & (df.in_train | df.in_win)]
    dr, eq = pf.equity_v2(allw.exit_ts.to_numpy(), allw.r0.to_numpy(), f, t_d0, v_d1)
    peak = np.maximum.accumulate(eq)
    eqdf = pd.DataFrame(dict(cand_id=cid, date=pd.to_datetime(np.arange(t_d0, v_d1 + 1) * pf.DAY, unit="ns"),
                             equity=eq, drawdown_pct=(1 - eq / peak) * 100,
                             window=np.where(np.arange(t_d0, v_d1 + 1) <= t_d1, "train", "validation")))
    frozen = dict(cand_id=cid, rule=rule, group=group, f=f, conc=fe, studies=[st["key"] for st in sts],
                  window_days=dict(train=[t_d0, t_d1], validation=[v_d0, v_d1]))
    return row, pi, pm, eqdf, frozen


def finalize(rows, n_total):
    c = pd.DataFrame(rows)
    T = c.v_n_days.max()
    V = stats.sharpe_variance(c.v_sharpe_daily.to_numpy(), T)
    c["sharpe_var_used"] = V
    c["dsr"] = [stats.deflated_sharpe(r.v_sharpe_daily, r.v_n_days, r.v_skew_daily, r.v_kurt_daily, n_total, V)
                for r in c.itertuples()]
    rej, adj = stats.benjamini_hochberg(c.v_nw_p.to_numpy(), validate.BH_Q)
    c["bh_adj_p"], c["bh_pass"] = adj, rej
    c["g_multiple"] = (c.dsr >= 0.95) & c.bh_pass
    c["gates_failed"] = [",".join(g for g in GATES if not bool(getattr(r, g))) for r in c.itertuples()]
    c["pass_all"] = c[GATES].all(axis=1)
    c["score_s10"] = np.nan
    c["pareto_front"] = False
    ok = c[c.pass_all]
    if len(ok):
        m = ok.rename(columns=dict(v_net_ret_pct="w_net_r", v_pf="w_pf", v_win_rate="w_win_rate", v_payoff="w_payoff",
                                    v_max_dd_pct="w_max_dd_r", v_r2_logeq="w_r2"))
        fr = m[validate.pareto_mask(m)]
        c.loc[fr.index, "pareto_front"] = True
        c.loc[fr.index, "score_s10"] = validate.section10_score(fr)
    return c


def run(doc, splits_path, window, n_total, jobs=1, groups=None, rules=None, log=print, uni_factory=None):
    groups, rules = groups or GROUPS, rules or RULES
    data_ = collect(doc, splits_path, window, jobs, groups, rules, log, uni_factory)
    rows, pis, pms, eqs, frozen = [], [], [], [], {}
    for rule in rules:
        for group, studies in groups.items():
            cid = cid_of(rule, group)
            parts = [data_[(s, rule)] for s in studies]
            parts = [p for p in parts if len(p[0])]
            if not parts:
                continue
            row, pi, pm, eqd, fz = evaluate(cid, rule, group, parts, window)
            fz["configs"] = {s: rules[rule] for s in studies}
            fz["params"] = {s: study_vec(doc, s, rules[rule]) for s in studies}
            rows.append(row); pis.append(pi); pms.append(pm); eqs.append(eqd); frozen[cid] = fz
    return finalize(rows, n_total), pd.concat(pis, ignore_index=True), pd.concat(pms, ignore_index=True), \
        pd.concat(eqs, ignore_index=True), frozen


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--forward", default="runs/S3-0001/focus_forward_configs.json")
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--out", default="runs/C4-0001")
    ap.add_argument("--n-total", type=int, required=True)
    ap.add_argument("--window", default="validation")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    if a.window in windows.SEALED:
        raise SystemExit(f"REFUSED: '{a.window}' is read only by gate.py")
    t0 = time.time()
    doc = json.loads(Path(a.forward).read_text())
    cand, pi, pm, eq, frozen = run(doc, a.splits, a.window, a.n_total, a.jobs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cand.to_csv(out / "candidates.csv", index=False)
    pi.to_csv(out / "per_instrument.csv", index=False)
    pm.to_csv(out / "per_month.csv", index=False)
    eq.to_parquet(out / "equity_curves.parquet", index=False)
    (out / "frozen.json").write_text(json.dumps(dict(
        rule="PREREG 22.1: portfolio v2, f frozen from train+validation", param_names=list(cfgmod.fs.PARAM_NAMES),
        candidates=frozen), indent=1))
    ok = cand[cand.pass_all]
    champ = ok.sort_values("score_s10", ascending=False).iloc[0].cand_id if len(ok) else None
    (out / "champion.json").write_text(json.dumps(dict(champion=champ, n_pass_all=int(len(ok)),
                                                       rule="highest section-10 score among candidates passing all gates"), indent=1))
    meta = dict(run_id=out.name, window=a.window, n_total=a.n_total, n_candidates=len(cand), forward=a.forward,
                forward_sha256=cfgmod.file_sha256(a.forward), splits_sha256=cfgmod.file_sha256(a.splits),
                data_hashes={s: data.archive_hashes(s) for s in data.STEMS},
                cost_model_version=costs.COST_MODEL_VERSION, git_commit=run_stage.git_info(), jobs=a.jobs,
                wall_seconds=round(time.time() - t0, 1), champion=champ,
                notes="instrument key = pair:symbol in merged portfolios; f = 0.06 / p95 daily concurrent units (train+validation)")
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(dict(n_candidates=len(cand), n_pass_all=int(len(ok)), champion=champ, wall=meta["wall_seconds"])))


if __name__ == "__main__":
    main()
