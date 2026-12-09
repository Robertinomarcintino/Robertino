# -*- coding: utf-8 -*-
"""WF02-RULES (frozen text `library/exact/WF02-RULES.md`, D-173): does picking the 5 rules with the highest weekly score over ALL
charts of a bar size in the 36 months before a year keep making money in that year? Discovery data only.

Uses the cached zone-1 sums per (unit, year, week) of WF01 (run P3-0260; built by wf01_select.extract, which reads only zone-1
rows); re-checks each cache's SHA-256 against `wf01_inputs_P3-0260.csv` before use. No candle read, no new unit.

Usage: python -m research.p3_exact_audit.wf02_rules"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common import runlog                        # noqa: E402
from research.p3_exact import data as DATA                 # noqa: E402
from research.p3_exact_audit import wf01_select as W1      # noqa: E402

SCRIPT = "research/p3_exact_audit/wf02_rules.py"
FROZEN = ROOT / "library" / "exact" / "WF02-RULES.md"
FROZEN_SHA = "daf6c4909582a6a426924490c75a3f3aeebb7e582c15636107dc6325628af48d"
INPUTS = HERE / "tables" / "wf01_inputs_P3-0260.csv"
MIN_TRADES = 300
TOPK = 5
BAR_T = 2.64


def check_caches():
    txt = INPUTS.read_text().splitlines()
    head = [i for i, l in enumerate(txt) if l.startswith("bar,list,run")][0]
    rows = []
    for l in txt[head + 1:]:
        if l.startswith("bar,duplicate"):
            break
        rows.append(l.split(","))
    for r in rows:
        run, sha = r[2], r[8]
        got = W1.sha256(W1.CACHE / ("agg_%s.npz" % run))
        if got != sha:
            raise SystemExit("cache of %s changed: %s != %s" % (run, got, sha))
    return len(rows)


def rule_frame(tf):
    df, names, chart, dups, _ = W1.load_tf(tf, W1.SOURCES)
    rule = np.array([u.split("|")[0] for u in names], dtype=object)
    codes, rules = pd.factorize(rule, sort=True)          # sorted, so a lower index = a lower rule code
    df = df.assign(u=codes[df["u"].to_numpy()])
    agg = df.groupby(["u", "y", "w"]).agg(s=("s", "sum"), n=("n", "sum")).reset_index()
    charts_per_rule = pd.Series(chart).groupby(codes).nunique()
    return agg, np.asarray(rules, dtype=object), charts_per_rule, len(names)


def walk_forward_rules(df, rules, min_trades=MIN_TRADES, topk=TOPK):
    picks, pooled_k, pooled_1, years = [], [], [], []
    for Y in W1.TEST_YEARS:
        L = df[(df["y"] >= Y - W1.LEARN_YEARS) & (df["y"] <= Y - 1)]
        if L.empty:
            continue
        wk = L.groupby(["u", "w"], sort=False).agg(S=("s", "sum"), N=("n", "sum")).reset_index()
        wk["S2"] = wk["S"] * wk["S"]
        pu = wk.groupby("u").agg(tot=("S", "sum"), ss=("S2", "sum"), W=("S", "size"), ntr=("N", "sum")).reset_index()
        pu["t"] = W1.tstat(pu["tot"].to_numpy(), pu["ss"].to_numpy(), pu["W"].to_numpy(np.float64))
        el = pu[(pu["ntr"] >= min_trades) & np.isfinite(pu["t"])].copy()
        if el.empty:
            continue
        T = df[df["y"] == Y]
        tu = T.groupby("u").agg(ts=("s", "sum"), tn=("n", "sum"))
        el = el.join(tu, on="u")
        el["ts"] = el["ts"].fillna(0.0)
        el["tn"] = el["tn"].fillna(0).astype(np.int64)
        el["tmean"] = np.where(el["tn"] > 0, el["ts"] / el["tn"].where(el["tn"] > 0, 1), np.nan)
        el = el.sort_values(["t", "u"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
        base = float(el["tmean"].mean())
        top = el.iloc[:topk]
        for k, r in enumerate(top.itertuples(index=False)):
            picks.append({"year": Y, "rank": k + 1, "rule": rules[int(r.u)], "rules_eligible": len(el), "learn_t": r.t,
                          "learn_trades": int(r.ntr), "learn_weeks": int(r.W), "test_trades": int(r.tn), "test_sum_r": r.ts,
                          "test_mean_r": r.tmean, "baseline_mean_r": base,
                          "premium": (r.tmean - base) if (r.tn > 0 and np.isfinite(base)) else np.nan})
        pooled_k.append(T[T["u"].isin(top["u"])].assign(year_test=Y))
        pooled_1.append(T[T["u"] == int(top.iloc[0]["u"])].assign(year_test=Y))
    picks = pd.DataFrame(picks)
    return picks, pd.concat(pooled_k, ignore_index=True), pd.concat(pooled_1, ignore_index=True)


def summarize(tf, picks, pk, p1):
    s = W1.pooled_stats(pk)
    d = W1.pooled_stats(p1)
    with_tr = picks[picks["test_trades"] > 0]
    return {"bar": tf, "rule_years": len(picks), "years": "%d-%d" % (picks["year"].min(), picks["year"].max()),
            "rules_eligible_mean": float(picks.groupby("year")["rules_eligible"].first().mean()),
            "pooled_trades": s["trades"], "pooled_mean_r": s["mean_r"], "pooled_weekly_t": s["weekly_t"], "pooled_weeks": s["weeks"],
            "share_made_money_of_picks": float((picks["test_sum_r"] > 0).mean()),
            "share_made_money_of_picks_with_trades": float((with_tr["test_sum_r"] > 0).mean()) if len(with_tr) else np.nan,
            "mean_premium": float(picks["premium"].mean()), "premium_count": int(picks["premium"].notna().sum()),
            "mean_baseline_mean_r": float(picks.groupby("year")["baseline_mean_r"].first().mean()),
            "bar_weekly_t_at_least": BAR_T,
            "works_on_discovery": bool(s["trades"] > 0 and s["mean_r"] > 0 and np.isfinite(s["weekly_t"]) and s["weekly_t"] >= BAR_T),
            "desc_top1_trades": d["trades"], "desc_top1_mean_r": d["mean_r"], "desc_top1_weekly_t": d["weekly_t"]}


def main():
    if W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tab = HERE / "tables"
    outs = []
    try:
        n_caches = check_caches()
        footer = runlog.figure_footer(run.run_id, dh, "zone 1 (discovery, fills up to 2018-12-31), cached sums of P3-0260; no candle read; WF02-RULES sha %s" % FROZEN_SHA[:16])
        summ, info = [], []
        for tf in ("D1", "H4", "H1"):
            agg, rules, cpr, n_units = rule_frame(tf)
            info.append({"bar": tf, "units": n_units, "rules": len(rules), "charts_per_rule_median": float(cpr.median())})
            picks, pk, p1 = walk_forward_rules(agg, rules)
            summ.append(summarize(tf, picks, pk, p1))
            yr = []
            for Y, g in pk.groupby("year_test"):
                st = W1.pooled_stats(g)
                yr.append({"bar": tf, "year": Y, "trades": st["trades"], "mean_r": st["mean_r"], "sum_r": st["sum_r"],
                           "mean_premium": float(picks.loc[picks["year"] == Y, "premium"].mean())})
            for name, frame in (("picks", picks), ("years", pd.DataFrame(yr))):
                p = tab / ("wf02_%s_%s_%s.csv" % (name, run.run_id, tf))
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write("# " + footer + "\n")
                    frame.to_csv(fh, index=False)
                outs.append(str(p))
            print(tf, summ[-1], flush=True)
        p = tab / ("wf02_summary_%s.csv" % run.run_id)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(summ).to_csv(fh, index=False)
            pd.DataFrame(info).to_csv(fh, index=False)
        outs.append(str(p))
        runlog.finish_run(run, outs, "ok", notes={"counted": False, "candles_read": False, "frozen_sha256": FROZEN_SHA,
                                                   "caches_checked": n_caches, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(pd.DataFrame(summ).T.to_string())
        print(pd.DataFrame(info).to_string(index=False))
    except BaseException:
        runlog.finish_run(run, outs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
