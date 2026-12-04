# -*- coding: utf-8 -*-
"""Comparison of the reruns on cleaned data (loader rules v5) with the published runs, per stage x open cell.
Reads the published tables (research/<module>/tables/) and the rerun tables (research/p3_rerun/out/<stage>/tables/); writes
research/p3_rerun/tables/rr_compare.csv (one row per stage x table x cell), rr_changes.csv (every definition whose pass / survivor status differs or that is
in one run only) and rr_control.csv (cells that are not open: definitions whose numbers differ, expected 0 except where a model is fitted across cells).
    python research/p3_rerun/rr_compare.py [stage ...]"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent
sys.path.insert(0, str(RES.parent))
from research.p3_search2 import bbrerun as BB  # noqa: E402

OPEN = [("D1", "long", "index"), ("D1", "recent", "share_us"), ("H4", "recent", "share_us")]
KNOWN = ("D1", "long", "fx_major_minor")      # D-046 cell (EURNZD), v5 data equal to the D-046 data; covered by the D-046 reruns, not a control
S1KEY = ["tf", "track", "group", "feature", "bin", "direction", "exit"]
# stage -> list of (label, module, published table, rerun table, key, part-A suffix)
TABS = {
    "s1": [("S1 1a conditions", "p3_search", "s1a_results.csv.gz", "s1a_results.csv.gz", S1KEY, "A")],
    "s3": [("S1-S13 setups", "p3_setups", "s3_definitions.csv.gz", "s3_definitions.csv.gz", ["variant_id"], "A")],
    "3f": [("I1-I16 families", "p3_indicators", "i_definitions.csv.gz", "i_definitions.csv.gz", ["variant_id"], "A")],
    "3f0": [("I1-I16 zero cost (descriptive)", "p3_indicators", "z_definitions.csv.gz", "z_definitions.csv.gz", ["variant_id"], "A")],
    "3h": [("H1 agreement rules", "p3_combos", "h1_definitions.csv.gz", "h1_definitions.csv.gz", ["variant_id"], "A"),
           ("H2 context model", "p3_combos", "h2_definitions.csv.gz", "h2_definitions.csv.gz", ["variant_id"], "L")],
    "3hb": [("H1b agreement rules", "p3_combos", "b_h1_definitions.csv.gz", "b_h1_definitions.csv.gz", ["variant_id"], "A"),
            ("H2b context model", "p3_combos", "b_h2_definitions.csv.gz", "b_h2_definitions.csv.gz", ["variant_id"], "L")],
    "3i": [("mirror trades", "p3_mirror", "definitions.csv.gz", "definitions.csv.gz", ["variant_id"], "A")],
    "3j": [("stop audit", "p3_stopaudit", "definitions.csv.gz", "definitions.csv.gz", ["variant_id"], "A")],
    "3n": [("context setups and grades 3n", "p3_context", "ctx_definitions.csv.gz", "ctx_definitions.csv.gz", ["variant_id"], "A")],
    "3p": [("exhaustion S15 3p", "p3_exhaustion", "x15_definitions.csv.gz", "x15_definitions.csv.gz", ["variant_id"], "A")],
    "3gq5": [("structure pyramid Q5", "p3_structures", "s3g_Q5_definitions.csv.gz", "s3g_Q5_definitions.csv.gz", ["variant_id"], "A")],
    "3gq2": [("adding to winners Q2", "p3_structures", "s3g_Q2_definitions.csv.gz", "s3g_Q2_definitions.csv.gz", ["variant_id"], "A")],
}
OUTDIR = {"3f0": "3f"}


def rd(p):
    return pd.read_csv(p, comment="#")


def cell_mask(df, c):
    if {"track", "group"} <= set(df.columns):
        return (df["tf"] == c[0]) & (df["track"] == c[1]) & (df["group"] == c[2])
    return (df["tf"] == c[0]) & (df["cell"] == "%s:%s" % (c[1], c[2]))


def pm(n, m):
    n, m = n.fillna(0).to_numpy(float), m.fillna(0).to_numpy(float)
    return float((n * m).sum() / n.sum()) if n.sum() else np.nan


def neq(a, b):
    a, b = a.to_numpy(float), b.to_numpy(float)
    return ~((a == b) | (np.isnan(a) & np.isnan(b)) | np.isclose(a, b, rtol=0, atol=1e-9))


def one(stage, label, pub, new, key, a, pubrun, newrun):
    for df in (pub, new):
        if "pass_B" not in df.columns:       # stage 1 tables carry pass_A and survivor only (survivor = A and B rules)
            df["pass_B"] = df["survivor"]
    rows, chg, ctl = [], [], []
    pc, nc = ["n_%s" % a, "mean_r_%s" % a, "pass_%s" % a, "n_B", "mean_r_B", "pass_B", "survivor"], None
    cells_here = OPEN + ([KNOWN] if cell_mask(new, KNOWN).any() else [])
    for c in cells_here:
        p, n = pub[cell_mask(pub, c)], new[cell_mask(new, c)]
        m = p[key + pc].merge(
            n[key + pc], on=key, how="outer", suffixes=("_pub", "_new"), indicator="side")
        both = m[m["side"] == "both"]
        dA = (both["mean_r_%s_new" % a].fillna(0) - both["mean_r_%s_pub" % a].fillna(0)).abs()
        dB = (both["mean_r_B_new"].fillna(0) - both["mean_r_B_pub"].fillna(0)).abs()
        dA, dB = dA.replace([np.inf, -np.inf], np.nan), dB.replace([np.inf, -np.inf], np.nan)
        iA = dA.idxmax() if dA.notna().any() else None
        iB = dB.idxmax() if dB.notna().any() else None
        stat = pd.Series(False, index=both.index)
        for col in ("pass_%s" % a, "pass_B", "survivor"):
            stat |= both[col + "_pub"].astype(bool) != both[col + "_new"].astype(bool)
        numch = neq(both["n_%s_pub" % a], both["n_%s_new" % a]) | neq(both["n_B_pub"], both["n_B_new"]) | neq(both["mean_r_%s_pub" % a], both["mean_r_%s_new" % a]) | neq(both["mean_r_B_pub"], both["mean_r_B_new"])
        row = {"stage": stage, "table": label, "tf": c[0], "track": c[1], "group": c[2], "published_run": pubrun, "rerun": newrun,
               "tested_pub": len(p), "tested_rerun": len(n),
               "passed_A_pub": int(p["pass_%s" % a].sum()), "passed_A_rerun": int(n["pass_%s" % a].sum()),
               "survivors_pub": int(p["survivor"].sum()), "survivors_rerun": int(n["survivor"].sum()),
               "pooled_meanR_A_pub": pm(p["n_%s" % a], p["mean_r_%s" % a]), "pooled_meanR_A_rerun": pm(n["n_%s" % a], n["mean_r_%s" % a]),
               "pooled_meanR_B_pub": pm(p["n_B"], p["mean_r_B"]), "pooled_meanR_B_rerun": pm(n["n_B"], n["mean_r_B"]),
               "defs_numbers_changed": int(numch.sum()), "defs_status_changed": int(stat.sum()), "defs_in_one_run_only": int((m["side"] != "both").sum()),
               "max_abs_dmeanR_A": float(dA.max()) if dA.notna().any() else np.nan,
               "max_abs_dmeanR_A_def": str(both.loc[iA, key].tolist()) if iA is not None else "",
               "max_abs_dmeanR_B": float(dB.max()) if dB.notna().any() else np.nan,
               "max_abs_dmeanR_B_def": str(both.loc[iB, key].tolist()) if iB is not None else ""}
        rows.append(row)
        for r in m[(m["side"] != "both")].to_dict("records"):
            chg.append({"stage": stage, "table": label, "tf": c[0], "track": c[1], "group": c[2], "what": "in %s only" % ("published run" if r["side"] == "left_only" else "rerun"),
                        **{k: r[k] for k in key}})
        for r in both[stat].to_dict("records"):
            chg.append({"stage": stage, "table": label, "tf": c[0], "track": c[1], "group": c[2], "what": "status", **{k: r[k] for k in r if k != "side"}})
    # control: the cells that are not open
    allc = {(t, tr, g) for t, tr, g in zip(pub.get("tf"), pub.get("track", pub.get("cell")), pub.get("group", pub.get("cell")))} if "track" in pub else None
    op = np.zeros(len(pub), bool)
    for c in OPEN + [KNOWN]:
        op |= cell_mask(pub, c).to_numpy()
    po, no = pub[~op], new[~np.isin(np.arange(len(new)), [])]
    opn = np.zeros(len(new), bool)
    for c in OPEN + [KNOWN]:
        opn |= cell_mask(new, c).to_numpy()
    no = new[~opn]
    mm = po[key + pc].merge(no[key + pc], on=key, how="outer", suffixes=("_pub", "_new"), indicator="side")
    bt = mm[mm["side"] == "both"]
    ch = neq(bt["n_%s_pub" % a], bt["n_%s_new" % a]) | neq(bt["n_B_pub"], bt["n_B_new"]) | neq(bt["mean_r_%s_pub" % a], bt["mean_r_%s_new" % a]) | neq(bt["mean_r_B_pub"], bt["mean_r_B_new"])
    st = pd.Series(False, index=bt.index)
    for col in ("pass_%s" % a, "pass_B", "survivor"):
        st |= bt[col + "_pub"].astype(bool) != bt[col + "_new"].astype(bool)
    ctl.append({"stage": stage, "table": label, "control_defs": len(bt), "in_one_run_only": int((mm["side"] != "both").sum()), "numbers_differ": int(ch.sum()),
                "status_differs": int(st.sum()), "max_abs_dmeanR_A": float((bt["mean_r_%s_new" % a].fillna(0) - bt["mean_r_%s_pub" % a].fillna(0)).abs().max()) if len(bt) else np.nan})
    return rows, chg, ctl


def main():
    stages = sys.argv[1:] or list(TABS)
    rows, chg, ctl = [], [], []
    for st in stages:
        for label, mod, pn, nn, key, a in TABS[st]:
            pf = RES / mod / "tables" / pn
            nf = HERE / "out" / OUTDIR.get(st, st) / "tables" / nn
            if not nf.exists():
                print("missing", nf)
                continue
            r, c, k = one(st, label, rd(pf), rd(nf), key, a, BB.run_of(pf), BB.run_of(nf))
            rows += r
            chg += c
            ctl += k
    (HERE / "tables").mkdir(exist_ok=True)
    for name, data in (("rr_compare", rows), ("rr_changes", chg), ("rr_control", ctl)):
        p = HERE / "tables" / ("%s_%s.csv" % (name, "_".join(stages) if len(stages) < 4 else "all"))
        pd.DataFrame(data).to_csv(p, index=False, lineterminator="\n", float_format="%.6g")
        print(p.name, len(data))
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(pd.DataFrame(rows).drop(columns=["published_run", "rerun"]).to_string())
    print(pd.DataFrame(ctl).to_string())
    print("changes:", len(chg))


if __name__ == "__main__":
    main()
