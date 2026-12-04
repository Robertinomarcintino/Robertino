# -*- coding: utf-8 -*-
"""s3aa part 1 (programme v1.33, section 3aa; DESCRIPTIVE, part A only, NOT counted). One logged run.

    python research/p3_backward/run_part1.py [--out DIR] [--limit N]

Index cells of the harness and the commodity-and-metal cell, D1 and H1. Base rates, feature fifths with weekly-clustered t, counts beyond t 2 / t 3 against chance,
pairs of the ten strongest features, the 20 bars before UP / DOWN / NONE. Nothing of part B is used (the arrays of part B are cut off before any statistic)."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_bwd_numba")
os.environ.setdefault("OMP_NUM_THREADS", "2")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_backward import cell as Ce  # noqa: E402
from research.p3_backward import part1 as P1  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_backward/run_part1.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    prog_sha = Ce.assert_programme()
    loader = Ce.assert_loader()
    out = Path(a.out or HERE)
    tabs = out / "tables" / "part1"
    tabs.mkdir(parents=True, exist_ok=True)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3aa-backward-part1"
    run["source"] = "real"
    run["loader_rules"] = loader
    run["programme_sha256"] = prog_sha
    run["instrument_lists_sha256"] = {tf: Ce.list_sha(tf) for tf in Ce.TFS}
    t0 = time.time()
    outputs, errors, cells_info, date_range = [], [], [], "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + loader   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    results, per_inst = {}, []
    tmin, tmax = None, None
    for tf in Ce.TFS:
        for cd in Ce.cell_defs(tf):
            cell = Ce.prep_cell(cd, a.limit)
            errors += cell["errors"]
            if not cell["units"]:
                continue
            arrs = Ce.build_arrays(cell)
            bnd = cell["boundary"]
            names = arrs["names"]
            tt = arrs["t"]
            tmin = int(tt.min()) if tmin is None else min(tmin, int(tt.min()))
            tmax = int(tt.max()) if tmax is None else max(tmax, int(tt.max()))
            inA = tt < bnd
            cname = "%s:%s" % (cd["track"], cd["group"])
            info = {"tf": tf, "cell": cname, "n_instruments": len(cell["units"]), "boundary_epoch": bnd, "boundary_date": str(pd.Timestamp(bnd, unit="s").date()), "boundary_rule": cell["boundary_rule"],
                    "share_bars_before_fixed_date": cell["share_fixed"], "bars_all": int(len(tt)), "bars_partA": int(inA.sum()), "valid_partA": int((inA & arrs["valid"]).sum()),
                    "years_partA": float((tt[inA].max() - tt[inA].min()) / 31557600.0) if inA.any() else 0.0}
            cells_info.append(info)
            # part A only from here on: the part-B rows are not passed on
            offs = arrs["feat_by_inst_offsets"]
            X_by, lab_by, val_by = [], [], []
            for k in range(len(cell["units"])):
                sl = slice(offs[k], offs[k + 1])
                mA = inA[sl]
                X_by.append(arrs["X"][sl][mA])
                lab_by.append(arrs["lab"][sl][mA])
                val_by.append(arrs["valid"][sl][mA])
            syms = [u.symbol for u in cell["units"]]
            XA, LA, TA, IA, VA = arrs["X"][inA], arrs["lab"][inA], tt[inA], arrs["inst"][inA], arrs["valid"][inA]
            r = P1.run_part1(names, XA, LA, TA, IA, VA, M.week_index(TA), X_by, lab_by, val_by)
            key = (tf, cname)
            results[key] = r
            r["base"]["scope"] = ["pooled"] + [syms[int(x[4:])] for x in r["base"]["scope"][1:]]
            per_inst.append(P1.per_instrument_counts(names, XA, LA, TA, IA, VA, syms).assign(tf=tf, cell=cname))
            if cd["group"] == "index":                     # information only: the same without USDX and VIX (not a counted variant)
                keep = np.array([s_ not in ("USDX", "VIX") for s_ in syms])
                m_ = keep[IA]
                kk = [k for k in range(len(syms)) if keep[k]]
                r2 = P1.run_part1(names, XA[m_], LA[m_], TA[m_], IA[m_], VA[m_], M.week_index(TA[m_]), [X_by[k] for k in kk], [lab_by[k] for k in kk], [val_by[k] for k in kk])
                r2["base"]["scope"] = ["pooled"] + [syms[int(x[4:])] for x in r2["base"]["scope"][1:]]
                results[(tf, cname + " ex USDX+VIX (information only)")] = r2
                print(tf, cname, "ex USDX+VIX", r2["single_counts"], flush=True)
            print(tf, cname, info["valid_partA"], r["single_counts"], r["pair_counts"], flush=True)
            del arrs, X_by, lab_by, val_by
    date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046; part A only for every statistic)" % (dl.epoch_text(tmin, True), dl.epoch_text(tmax, True))
    base, single, pairs, before, counts, strongest = [], [], [], [], [], []
    for (tf, cname), r in results.items():
        head = {"tf": tf, "cell": cname}
        base.append(r["base"].assign(**head))
        single.append(r["single"].assign(**head))
        pairs.append(r["pairs"].assign(**head))
        before.append(r["before"].assign(**head))
        strongest.append(r["strongest"].assign(**head))
        counts.append(pd.DataFrame([{**head, "kind": "single_fifths", **r["single_counts"]}, {**head, "kind": "pairs_of_top10", **r["pair_counts"], "top10": ",".join(r["top10"])}]))
    table(pd.concat(base, ignore_index=True), "p1_base_rates.csv")
    table(pd.concat(single, ignore_index=True), "p1_fifths.csv.gz")
    table(pd.concat(counts, ignore_index=True), "p1_counts_vs_chance.csv")
    table(pd.concat(strongest, ignore_index=True), "p1_strongest5.csv")
    table(pd.concat(pairs, ignore_index=True), "p1_pairs.csv.gz")
    table(pd.concat(before, ignore_index=True), "p1_before_moves.csv")
    table(pd.concat(per_inst, ignore_index=True), "p1_per_instrument_counts.csv")
    table(pd.DataFrame(cells_info), "p1_cells.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "p1_skipped_units.csv")
    notes = {"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "loader_rules": loader, "programme_sha256": prog_sha,
             "instrument_lists_sha256": {tf: Ce.list_sha(tf) for tf in Ce.TFS}, "counted": False, "n_unit_errors": len(errors)}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    print("RESULT", run.run_id)
    return run.run_id


if __name__ == "__main__":
    main()
