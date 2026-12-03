# -*- coding: utf-8 -*-
"""Comparison of the broken-bar reruns (section 3l, I-022) with the published runs, per module. Reads the published tables (research/<module>/tables/)
and the rerun tables (research/<module>/bb_run/tables/); writes research/<module>/tables/bb_compare.csv, bb_changes.csv, bb_crosscheck.csv and findings_bb.md.

    python research/p3_bb/bb_compare.py --module p3_indicators|p3_combos|p3_mirror
Every number is read from logged tables of the two runs (run IDs in the footers)."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent
sys.path.insert(0, str(RES.parent))

from research.p3_setups import run_stage3 as R3  # noqa: E402

CELLS = {("D1", "long:fx_major_minor"), ("D1", "recent:share_us"), ("H4", "recent:share_us")}
P50 = RES / "p3_stopaudit" / "tables"
STAT = ["n_{a}", "mean_r_{a}", "t_weekly_{a}", "share_inst_pos_{a}", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "pass_{a}", "pass_B", "survivor"]


def rd(p):
    return pd.read_csv(p, comment="#")


def run_of(p):
    with open(p) as f:
        return f.readline().split()[2]


def three(df, cell="cell"):
    return df[[(t, c) in CELLS for t, c in zip(df["tf"], df[cell])]].copy()


def wmean(n, m):
    n, m = n.fillna(0).to_numpy(float), m.fillna(0).to_numpy(float)
    return float((n * m).sum() / n.sum()) if n.sum() else np.nan


def pair(pub, rer, label, a, out, zero_pub=None, zero_rer=None):
    """Summary rows per cell + status changes of one definition table pair. ``a`` = 'A' (or 'L' for the H2 rules)."""
    cols = [c.format(a=a) for c in STAT]
    pub, rer = three(pub), three(rer)
    rows, ch = [], []
    m = pub[["variant_id", "cell", "tf"] + cols].merge(rer[["variant_id"] + cols], on="variant_id", how="outer", suffixes=("_pub", "_rer"), indicator=True)
    for (tf, cell) in sorted(CELLS):
        p, r = pub[(pub["tf"] == tf) & (pub["cell"] == cell)], rer[(rer["tf"] == tf) & (rer["cell"] == cell)]
        mm = m[(m["tf"] == tf) & (m["cell"] == cell) & (m["_merge"] == "both")]
        chg = pd.Series(False, index=mm.index)
        for c in ("pass_%s" % a, "pass_B", "survivor"):
            chg |= mm[c + "_pub"].astype(bool) != mm[c + "_rer"].astype(bool)
        num = pd.Series(False, index=mm.index)
        for c in ("n_%s" % a, "n_B"):
            num |= mm[c + "_pub"].fillna(-1) != mm[c + "_rer"].fillna(-1)
        for c in ("mean_r_%s" % a, "mean_r_B"):
            num |= ~np.isclose(mm[c + "_pub"].fillna(0), mm[c + "_rer"].fillna(0), rtol=0, atol=1e-9)
        row = {"set": label, "tf": tf, "cell": cell, "tested_pub": len(p), "tested_rerun": len(r), "passed_A_pub": int(p["pass_%s" % a].sum()), "passed_A_rerun": int(r["pass_%s" % a].sum()),
               "survivors_pub": int(p["survivor"].sum()), "survivors_rerun": int(r["survivor"].sum()),
               "meanR_net_A_pub": wmean(p["n_%s" % a], p["mean_r_%s" % a]), "meanR_net_A_rerun": wmean(r["n_%s" % a], r["mean_r_%s" % a]),
               "meanR_net_B_pub": wmean(p["n_B"], p["mean_r_B"]), "meanR_net_B_rerun": wmean(r["n_B"], r["mean_r_B"]),
               "n_defs_unmatched": int((m[(m["tf"] == tf) & (m["cell"] == cell)]["_merge"] != "both").sum()), "n_defs_numbers_changed": int(num.sum()), "n_status_changed": int(chg.sum())}
        for part, c in (("A", a), ("B", "B")):
            for tag, zp, zr in (("zero", zero_pub, zero_rer),):
                if zp is not None:
                    pz, rz = three(zp), three(zr)
                    pz, rz = pz[(pz["tf"] == tf) & (pz["cell"] == cell)], rz[(rz["tf"] == tf) & (rz["cell"] == cell)]
                    row["meanR_zero_%s_pub" % part] = wmean(pz["n_%s" % c], pz["mean_r_%s" % c])
                    row["meanR_zero_%s_rerun" % part] = wmean(rz["n_%s" % c], rz["mean_r_%s" % c])
                else:
                    row["meanR_zero_%s_pub" % part] = np.nan
                    row["meanR_zero_%s_rerun" % part] = np.nan
        rows.append(row)
        for x in mm[chg].to_dict("records"):
            ch.append({"set": label, "tf": tf, "cell": cell, "variant_id": x["variant_id"], **{k: x[k] for k in x if k.endswith(("_pub", "_rer")) and not k.startswith("_")}})
    return rows, ch


def mirror_rows(pubc, rerc):
    """The mirror module: pooled means from the comparison tables (original / mirror, net / zero)."""
    out = []
    for kind in ("original_net", "original_zero", "mirror_net", "mirror_zero"):
        for (tf, cell) in sorted(CELLS):
            row = {"set": kind, "tf": tf, "cell": cell}
            for tag, df in (("pub", pubc), ("rerun", rerc)):
                d = df[(df["tf"] == tf) & ((df["track"] + ":" + df["group"]) == cell) & (df["kind"] == kind)]
                for part in ("A", "B"):
                    x = d[d["part"] == part]
                    row["meanR_%s_%s_%s" % ("zero" if "zero" in kind else "net", part, tag)] = float(x["sum_r"].sum() / x["n"].sum()) if x["n"].sum() else np.nan
                    row["n_%s_%s" % (part, tag)] = int(x["n"].sum())
            out.append(row)
    return out


def md(df, fmt="%.4g"):
    if not len(df):
        return "(none)\n"
    cols = list(df.columns)
    o = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join((fmt % v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if isinstance(v, (float, np.floating)) else str(v)) for v in r) + " |")
    return "\n".join(o) + "\n"


def crosscheck(rows_rer, zero_rer, label, rerun_run, p50d, p50c):
    """Base E1 rows of a rerun against the base rows of P3-0050 (same loader state): n and mean R of parts A and B, net, and zero cost where available."""
    out = []
    p = three(p50d)
    p = p[p["exit"] == "E1"].set_index(["setup", "filter", "cell"])
    r = three(rows_rer)
    r = r[r["exit"] == "E1"]
    for x in r.itertuples(index=False):
        key = (x.setup, x.filter, x.cell)
        if key not in p.index:
            out.append({"set": label, "variant_id": x.variant_id, "status": "no P3-0050 base row"})
            continue
        q = p.loc[key]
        ok = (x.n_A == q["n_A"]) and (x.n_B == q["n_B"]) and np.isclose(np.nan_to_num(x.mean_r_A), np.nan_to_num(q["mean_r_A"]), rtol=0, atol=1e-9) and np.isclose(np.nan_to_num(x.mean_r_B), np.nan_to_num(q["mean_r_B"]), rtol=0, atol=1e-9)
        out.append({"set": label, "variant_id": x.variant_id, "status": "identical" if ok else "DIFFERENT", "n_A_rerun": x.n_A, "n_A_P3-0050": q["n_A"], "mean_r_A_rerun": x.mean_r_A, "mean_r_A_P3-0050": q["mean_r_A"],
                    "n_B_rerun": x.n_B, "n_B_P3-0050": q["n_B"], "mean_r_B_rerun": x.mean_r_B, "mean_r_B_P3-0050": q["mean_r_B"]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", required=True, choices=["p3_indicators", "p3_combos", "p3_mirror"])
    a = ap.parse_args()
    mod = RES / a.module
    tp, tr = mod / "tables", mod / "bb_run" / "tables"
    p50d = rd(P50 / "definitions.csv.gz")
    p50run = run_of(P50 / "definitions.csv.gz")
    rows, ch, xc, notes = [], [], [], []
    if a.module == "p3_indicators":
        pub, rer = rd(tp / "i_definitions.csv.gz"), rd(tr / "i_definitions.csv.gz")
        zpub, zrer = rd(tp / "z_definitions.csv.gz"), rd(tr / "z_definitions.csv.gz")
        r_, c_ = pair(pub, rer, "I1-I16 (all filters and exits)", "A", None, zpub, zrer)
        rows += r_
        ch += c_
        xc += crosscheck(rer, None, "I1-I16 E1 net", run_of(tr / "i_definitions.csv.gz"), p50d, None)
        # zero cost cross-check against P3-0050 compare_variants (zero, E1)
        cz = rd(P50 / "compare_variants.csv.gz")
        cz = cz[(cz["kind"] == "zero") & (cz["exit"] == "E1") & (cz["part"].isin(["A", "B"]))]
        zz = three(zrer)
        zz = zz[zz["exit"] == "E1"]
        for x in zz.itertuples(index=False):
            q = cz[(cz["tf"] == x.tf) & ((cz["track"] + ":" + cz["group"]) == x.cell) & (cz["setup"] == x.setup) & (cz["filter"] == x.filter)]
            qa, qb = q[q["part"] == "A"], q[q["part"] == "B"]
            if not len(qa):
                xc.append({"set": "I1-I16 E1 zero cost", "variant_id": x.variant_id, "status": "no P3-0050 base row"})
                continue
            ok = int(qa["n"].iloc[0]) == x.n_A and int(qb["n"].iloc[0]) == x.n_B and np.isclose(qa["sum_r"].iloc[0], (x.n_A * x.mean_r_A) if x.n_A else 0, rtol=0, atol=1e-6) and \
                np.isclose(qb["sum_r"].iloc[0], (x.n_B * x.mean_r_B) if x.n_B else 0, rtol=0, atol=1e-6)
            xc.append({"set": "I1-I16 E1 zero cost", "variant_id": x.variant_id, "status": "identical" if ok else "DIFFERENT"})
    elif a.module == "p3_combos":
        for pre, tag in (("", "a"), ("b_", "b")):
            if not (tr / (pre + "h1_definitions.csv.gz")).exists():
                continue
            for part, A in (("h1", "A"), ("h2", "L")):
                pub, rer = rd(tp / (pre + part + "_definitions.csv.gz")), rd(tr / (pre + part + "_definitions.csv.gz"))
                r_, c_ = pair(pub, rer, "%s %s (variant %s)" % ("H1 rules C1-C4" if part == "h1" else "H2 context model", "part " + A, tag), A, None)
                rows += r_
                ch += c_
            # other cells of the rerun (all H4 / D1 cells ran): H2 model is per timeframe, so other cells may move through the model
            for part, A in (("h1", "A"), ("h2", "L")):
                pub, rer = rd(tp / (pre + part + "_definitions.csv.gz")), rd(tr / (pre + part + "_definitions.csv.gz"))
                oth_p = pub[(pub["tf"].isin(["H4", "D1"])) & ~pd.Series([(t, c) in CELLS for t, c in zip(pub["tf"], pub["cell"])], index=pub.index)]
                oth_r = rer[~pd.Series([(t, c) in CELLS for t, c in zip(rer["tf"], rer["cell"])], index=rer.index)]
                mm = oth_p.merge(oth_r, on="variant_id", suffixes=("_p", "_r"))
                chg = (mm["n_%s_p" % A] != mm["n_%s_r" % A]) | (mm["n_B_p"] != mm["n_B_r"]) | ~np.isclose(mm["mean_r_%s_p" % A].fillna(0), mm["mean_r_%s_r" % A].fillna(0), rtol=0, atol=1e-9) | \
                    ~np.isclose(mm["mean_r_B_p"].fillna(0), mm["mean_r_B_r"].fillna(0), rtol=0, atol=1e-9)
                notes.append("variant %s %s: cells outside the three (H4 / D1, %d definitions x cells matched): %d differ in n or mean R from the published run" % (tag, part, len(mm), int(chg.sum())))
    else:
        pub, rer = rd(tp / "definitions.csv.gz"), rd(tr / "definitions.csv.gz")
        r_, c_ = pair(pub, rer, "mirror trades", "A", None)
        rows += r_
        ch += c_
        pubc, rerc = rd(tp / "compare_original_mirror.csv.gz"), rd(tr / "compare_original_mirror.csv.gz")
        mr = pd.DataFrame(mirror_rows(pubc, rerc))
        # zero-cost means for the mirror rows
        zrows = []
        for rrow in rows:
            for part in ("A", "B"):
                for tag, df in (("pub", pubc), ("rerun", rerc)):
                    d = df[(df["tf"] == rrow["tf"]) & ((df["track"] + ":" + df["group"]) == rrow["cell"]) & (df["kind"] == "mirror_zero") & (df["part"] == part)]
                    rrow["meanR_zero_%s_%s" % (part, tag)] = float(d["sum_r"].sum() / d["n"].sum()) if d["n"].sum() else np.nan
        # base E1 (original) rows against P3-0050
        cz = rd(P50 / "compare_variants.csv.gz")
        for kind, kz in (("original_net", "net"), ("original_zero", "zero")):
            d = rerc[rerc["kind"] == kind]
            d = d[[(t, g_) in {(c[0], c[1]) for c in CELLS} for t, g_ in zip(d["tf"], d["track"] + ":" + d["group"])]]
            for x in d[d["part"].isin(["A", "B"])].itertuples(index=False):
                q = cz[(cz["tf"] == x.tf) & ((cz["track"] + ":" + cz["group"]) == x.track + ":" + x.group) & (cz["setup"] == x.setup) & (cz["filter"] == x.filter) &
                       (cz["kind"] == kz) & (cz["exit"] == "E1") & (cz["part"] == x.part)]
                ok = len(q) == 1 and int(q["n"].iloc[0]) == x.n and np.isclose(q["sum_r"].iloc[0], x.sum_r, rtol=0, atol=1e-6)
                if len(q) == 0 and x.n == 0:
                    ok = True
                xc.append({"set": "original E1 " + kz, "variant_id": "%s-%s-%s %s %s" % (x.setup, x.filter, x.part, x.tf, x.track + ":" + x.group), "status": "identical" if ok else "DIFFERENT"})
        mr.to_csv(tp / "bb_compare_baserows.csv", index=False)
    cmp_ = pd.DataFrame(rows)
    chd = pd.DataFrame(ch)
    xcd = pd.DataFrame(xc)
    for df_, name in ((cmp_, "bb_compare.csv"), (chd, "bb_changes.csv"), (xcd, "bb_crosscheck.csv")):
        R3.write_table(df_, tp / name, "broken-bar rerun comparison (section 3l) | published tables %s against rerun tables %s | %s" % (tp, tr, a.module))
    # findings
    L = []
    w = L.append
    w("# Broken-bar rerun (programme v1.16 section 3l, I-022): %s\n" % a.module)
    runs = sorted({run_of(f) for f in tr.glob("*definitions.csv.gz")} | {run_of(f) for f in tr.glob("*counts.csv")})
    w("Rerun run(s): %s (loader rule D-046, only the loader differs). Published tables: `tables/`, rerun tables: `bb_run/tables/`, comparison tables `tables/bb_compare.csv`, `bb_changes.csv`, `bb_crosscheck.csv`. "
      "The three cells are D1 long:fx_major_minor, D1 recent:share_us, H4 recent:share_us. Pooled mean R is trade-weighted over the definitions of the cell (part A, or the last third of A for the H2 rules, and part B), net unless stated. "
      "Every number is read from the logged tables of the published run and of the rerun.\n" % ", ".join(runs))
    w("## Published against rerun, per cell\n")
    w(md(cmp_))
    w("## Definitions whose pass / fail status changed (both sets of statistics)\n")
    w(md(chd) if len(chd) else "No definition changed its part-A pass, part-B pass or survivor status.\n")
    w("## Cross-check of the base E1 rows against P3-0050 (which ran under D-046)\n")
    if len(xcd):
        s = xcd["status"].value_counts().to_dict()
        w("P3-0050 base rows: %s. %s\n" % (s, "All agree exactly (n and mean R, parts A and B)." if set(s) <= {"identical"} else "NOT all identical, see `bb_crosscheck.csv`."))
        w(md(xcd.groupby(["set", "status"], as_index=False).size()))
    else:
        w("Not applicable for this module (no base E1 rows).\n")
    for n_ in notes:
        w("* " + n_)
    (mod / "findings_bb.md").write_text("\n".join(L))
    print("written", mod / "findings_bb.md")


if __name__ == "__main__":
    main()
