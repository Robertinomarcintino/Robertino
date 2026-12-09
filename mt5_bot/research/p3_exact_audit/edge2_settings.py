# -*- coding: utf-8 -*-
"""EDGE-2 (frozen text `library/exact/EDGE2-SETTINGS.md`, D-176): do other indicator settings, chosen by walk-forward, make
the setups profitable? Three tests per bar size on the discovery runs of the settings lists:
 1 tuning per rule (each rule takes, per fold, its variant with the highest pooled learning-window score, >= 300 trades),
 2 WF01 on the settings menu (best unit per chart), 3 WF02 on the settings menu (5 best variants over all charts).

Reads ONLY zone-1 rows of the runs' per-trade files (WF01 text filter, fills up to 2018-12-31) and the lists' side tables
`settings_<ID>.csv` (unit_id, default_unit_id, indicator, L, M, ...). No candle read, no new unit.

Usage: python -m research.p3_exact_audit.edge2_settings --bar D1 --run P3-xxxx --side <settings_<ID>.csv> [--bar ... --run ... --side ...]"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common import runlog                         # noqa: E402
from research.p3_exact import data as DATA                  # noqa: E402
from research.p3_exact_audit import wf01_select as W1       # noqa: E402
from research.p3_exact_audit import wf02_rules as W2        # noqa: E402

SCRIPT = "research/p3_exact_audit/edge2_settings.py"
FROZEN = ROOT / "library" / "exact" / "EDGE2-SETTINGS.md"
FROZEN_SHA = "495ea9a582b5635f7fdea85f23b12c74845d17f7a70a9e1f5c599298ac740ca5"
BAR_T = 2.92
TUNE_MIN_TRADES = 300


def load_run(run_id, tf):
    """Unit-level sums per (unit, year, week) of the run's zone-1 trades (cached by wf01_select.extract), with names and charts."""
    _, meta = W1.extract(run_id)
    z = np.load(W1.CACHE / ("agg_%s.npz" % run_id))
    names = np.asarray(z["units"], dtype=object)
    bad = [u for u in names if u.split("|")[2] != tf]
    if bad:
        raise SystemExit("run %s holds units of another bar size: %s" % (run_id, bad[:3]))
    df = pd.DataFrame({"u": z["u"], "y": z["y"], "w": z["w"], "s": z["s"], "n": z["n"]})
    chart = np.array(["|".join(u.split("|")[1:3]) for u in names], dtype=object)
    return df, names, chart, meta


def variant_table(names, side_path):
    """Per unit: variant code (unit id without chart), rule (default unit's code), L, M. Every unit must be in the side table."""
    st = pd.read_csv(side_path, comment="#")
    st = st.set_index("unit_id")
    missing = [u for u in names if u not in st.index]
    if missing:
        raise SystemExit("units missing from the side table: %d (e.g. %s)" % (len(missing), missing[:3]))
    sub = st.loc[list(names)]
    return pd.DataFrame({"variant": [u.split("|")[0] for u in names], "rule": [d.split("|")[0] for d in sub["default_unit_id"]],
                         "L": sub["L"].astype(float).to_numpy(), "M": sub["M"].astype(float).to_numpy(), "indicator": sub["indicator"].to_numpy()})


def tune_per_rule(df_v, vinfo, min_trades=TUNE_MIN_TRADES):
    """df_v: sums per (variant index, y, w); vinfo: per variant index rule, L, M, is_default. Test 1 of the frozen text."""
    picks, tuned, default = [], [], []
    for Y in W1.TEST_YEARS:
        L_ = df_v[(df_v["y"] >= Y - W1.LEARN_YEARS) & (df_v["y"] <= Y - 1)]
        if L_.empty:
            continue
        wk = L_.groupby(["u", "w"], sort=False).agg(S=("s", "sum"), N=("n", "sum")).reset_index()
        wk["S2"] = wk["S"] ** 2
        pu = wk.groupby("u").agg(tot=("S", "sum"), ss=("S2", "sum"), W=("S", "size"), ntr=("N", "sum")).reset_index()
        pu["t"] = W1.tstat(pu["tot"].to_numpy(), pu["ss"].to_numpy(), pu["W"].to_numpy(np.float64))
        el = pu[(pu["ntr"] >= min_trades) & np.isfinite(pu["t"])].copy()
        if el.empty:
            continue
        el = el.join(vinfo, on="u")
        el["nd"] = ~el["is_default"]
        el = el.sort_values(["rule", "t", "nd", "L", "M"], ascending=[True, False, True, True, True], kind="mergesort")
        top = el.groupby("rule", sort=False).head(1)
        T = df_v[df_v["y"] == Y]
        tu = T.groupby("u").agg(ts=("s", "sum"), tn=("n", "sum"))
        for r in top.itertuples(index=False):
            ts, tn = (float(tu.loc[r.u, "ts"]), int(tu.loc[r.u, "tn"])) if r.u in tu.index else (0.0, 0)
            picks.append({"year": Y, "rule": r.rule, "L": r.L, "M": r.M, "learn_t": r.t, "learn_trades": int(r.ntr), "test_trades": tn, "test_sum_r": ts})
        tuned.append(T[T["u"].isin(top["u"])])
        dflt = vinfo.index[(vinfo["is_default"]) & (vinfo["rule"].isin(top["rule"]))]
        default.append(T[T["u"].isin(dflt)])
    picks = pd.DataFrame(picks)
    return picks, pd.concat(tuned, ignore_index=True), pd.concat(default, ignore_index=True)


def run_bar(tf, run_id, side_path):
    df, names, chart, meta = load_run(run_id, tf)
    vt = variant_table(names, side_path)
    # variant level (all charts pooled)
    vcode, vnames = pd.factorize(vt["variant"], sort=True)
    df_v = df.assign(u=vcode[df["u"].to_numpy()]).groupby(["u", "y", "w"]).agg(s=("s", "sum"), n=("n", "sum")).reset_index()
    first = pd.DataFrame({"v": vcode, "rule": vt["rule"], "L": vt["L"], "M": vt["M"]}).drop_duplicates("v").set_index("v").sort_index()
    if (pd.DataFrame({"v": vcode, "rule": vt["rule"]}).groupby("v")["rule"].nunique() > 1).any():
        raise SystemExit("a variant code maps to two rules")
    first["is_default"] = (first["L"] == 1.0) & (first["M"] == 1.0)
    p1, tuned, dflt = tune_per_rule(df_v, first)
    s1, d1 = W1.pooled_stats(tuned), W1.pooled_stats(dflt)
    # test 2: WF01 on the settings menu (unit level)
    p2, pooled2, top5_2 = W1.walk_forward(df, names, chart, W1.MIN_TRADES[tf])
    s2 = W1.pooled_stats(pooled2)
    # test 3: WF02 on the settings menu (variant level = unit id without chart)
    p3, pk3, p13 = W2.walk_forward_rules(df_v, np.asarray(vnames, dtype=object))
    s3 = W1.pooled_stats(pk3)
    rows = []
    for name, s, extra in (("1 tuning per rule", s1, {"desc_default_trades": d1["trades"], "desc_default_mean_r": d1["mean_r"], "desc_default_weekly_t": d1["weekly_t"]}),
                           ("2 WF01 on settings menu", s2, {}), ("3 WF02 on settings menu", s3, {})):
        rows.append({"bar": tf, "test": name, "trades": s["trades"], "mean_r": s["mean_r"], "weekly_t": s["weekly_t"], "weeks": s["weeks"],
                     "bar_weekly_t_at_least": BAR_T,
                     "works": bool(s["trades"] > 0 and s["mean_r"] > 0 and np.isfinite(s["weekly_t"]) and s["weekly_t"] >= BAR_T), **extra})
    info = {"bar": tf, "run": run_id, "units": len(names), "variants": len(vnames), "rules": int(first["rule"].nunique()),
            "zone1_rows": meta["zone1_rows"], "agg_npz_sha256": meta["npz_sha256"], "side_table_sha256": W1.sha256(side_path)}
    return rows, info, {"tune": p1, "wf01": p2, "wf02": p3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bar", action="append", required=True)
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--side", action="append", required=True)
    a = ap.parse_args()
    if not (len(a.bar) == len(a.run) == len(a.side)):
        raise SystemExit("give --bar, --run and --side once per bar size")
    if W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tab = HERE / "tables"
    outs = []
    try:
        footer = runlog.figure_footer(run.run_id, dh, "zone-1 trades of the EDGE-2 discovery runs (fills up to 2018-12-31); EDGE2-SETTINGS sha %s" % FROZEN_SHA[:16])
        allrows, infos = [], []
        for tf, rid, side in zip(a.bar, a.run, a.side):
            rows, info, picks = run_bar(tf, rid, Path(side))
            allrows += rows
            infos.append(info)
            for k, fr in picks.items():
                p = tab / ("edge2_%s_%s_%s.csv" % (k, run.run_id, tf))
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write("# " + footer + "\n")
                    fr.to_csv(fh, index=False)
                outs.append(str(p))
            for r in rows:
                print(json.dumps(r, default=float), flush=True)
        p = tab / ("edge2_summary_%s.csv" % run.run_id)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(allrows).to_csv(fh, index=False)
            pd.DataFrame(infos).to_csv(fh, index=False)
        outs.append(str(p))
        runlog.finish_run(run, outs, "ok", notes={"counted": False, "candles_read": False, "frozen_sha256": FROZEN_SHA, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(pd.DataFrame(allrows).to_string())
    except BaseException:
        runlog.finish_run(run, outs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
