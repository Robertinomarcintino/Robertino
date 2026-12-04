# -*- coding: utf-8 -*-
"""s3ar part 0 (description, part A only, NOT counted). One logged run.   python research/p3_macross/run_part0.py [--nproc 3] [--out DIR] [--limit N]
Per cell and length set: the mean return of the next bar in A while fast is above slow, while below, and the difference, at zero cost; crosses per 1,000 bars; the cost of one round trip in R (2 A).
Run BEFORE part 1; part 1 results are not looked at here."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_macross_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_macross import common_ma as CM  # noqa: E402
from research.p3_macross import libma, ma  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=3)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs need --out")
    hashes = CM.assert_frozen()
    dh = CM.assert_loader()
    cells = CM.build_cells()
    list_sha = CM.assert_cell_list(cells)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run = runlog.new_run("P3", script=CM.SCRIPT0, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3ar-part0"
    run["source"] = "real"
    run["counted"] = False
    run["loader_rules"] = H.loader_rules_version()
    run["cost_model"] = CM.COST_MODEL
    run["cell_list_sha256"] = list_sha
    run.update(hashes)
    tasks, meta = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": c["tf"], "row": r})
            meta.append(ci)
    res = C.pool_map(libma.part0_worker, tasks, nproc=a.nproc)
    errs, per, times = [], {}, {}
    for ci, tk, r in zip(meta, tasks, res):
        c = cells[ci]
        if "error" in r:
            errs.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        per.setdefault(ci, []).append(pd.DataFrame(r["rows"]).assign(n_bars=r["n_bars"]))
        times.setdefault(ci, []).append(r["t"])
    rows, cinfo = [], []
    for ci, c in enumerate(cells):
        n_ok = len(per.get(ci, []))
        if n_ok < (1 if smoke else C.MIN_GROUP):
            errs.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped (D-034): %d instruments left, minimum %d" % (n_ok, C.MIN_GROUP)})
            continue
        bnd, share, how = H.cell_boundary("recent" if c["track"] == "mixed" else c["track"], times[ci])
        assert CM.month_start(bnd), "boundary %d is not a month start" % bnd
        d = pd.concat(per[ci], ignore_index=True)
        bym = (pd.Timestamp(int(bnd), unit="s").year - 1970) * 12 + pd.Timestamp(int(bnd), unit="s").month - 1
        d = d[d["ym"] < bym]
        cinfo.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "n_instruments": n_ok, "boundary_epoch": int(bnd), "boundary_date": str(pd.Timestamp(int(bnd), unit="s").date()), "boundary_rule": how})
        g = d.groupby("set", sort=False)[["n_valid", "n_up_cross", "n_down_cross", "n_above", "n_below", "sum_cc_above", "sum_cc_below", "sum_oc_above", "sum_oc_below", "n_cost", "sum_cost_R"]].sum()
        for sname in ma.SET_NAMES:
            if sname not in g.index:
                continue
            x = g.loc[sname]
            na, nb_ = x["n_above"], x["n_below"]
            ca, cb = x["sum_cc_above"] / na if na else np.nan, x["sum_cc_below"] / nb_ if nb_ else np.nan
            oa, ob = x["sum_oc_above"] / na if na else np.nan, x["sum_oc_below"] / nb_ if nb_ else np.nan
            crosses = x["n_up_cross"] + x["n_down_cross"]
            per1000 = 1000.0 * crosses / x["n_valid"] if x["n_valid"] else np.nan
            bars_per_cross = x["n_valid"] / crosses if crosses else np.nan
            sr = (x["sum_cc_above"] - x["sum_cc_below"]) / (na + nb_) if (na + nb_) else np.nan      # per bar, long above / short below, A
            cost_r = x["sum_cost_R"] / x["n_cost"] if x["n_cost"] else np.nan
            rows.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "cell": "%s:%s" % (c["track"], c["group"]), "set": sname, "n_instruments": n_ok, "n_bars_valid_A": int(x["n_valid"]),
                         "n_bars_above": int(na), "n_bars_below": int(nb_),
                         "mean_next_close_move_above_A": ca, "mean_next_close_move_below_A": cb, "diff_next_close_move_A": ca - cb,
                         "mean_next_bar_open_to_close_above_A": oa, "mean_next_bar_open_to_close_below_A": ob, "diff_next_bar_open_to_close_A": oa - ob,
                         "crosses_up": int(x["n_up_cross"]), "crosses_down": int(x["n_down_cross"]), "crosses_per_1000_bars": per1000, "bars_per_cross": bars_per_cross,
                         "stop_and_reverse_per_bar_A": sr, "realised_sar_per_cross_R": sr * bars_per_cross / ma.STOP_A if np.isfinite(bars_per_cross) else np.nan,
                         "raw_effect_per_cross_R": (ca - cb) * bars_per_cross / ma.STOP_A if np.isfinite(bars_per_cross) else np.nan,
                         "cost_round_trip_R": cost_r})
    P = pd.DataFrame(rows)
    date_range = "part A of each cell (discovery; long track to 2018-12-31, recent track to 2021-12-31)"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | zero cost, descriptive, not counted | cell list sha256 " + list_sha
    outputs = []

    def table(df, name):
        p = tabs / ("p0_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    table(P, "by_cell_set.csv")
    w = P.assign(w=P["n_bars_above"] + P["n_bars_below"])
    agg = w.groupby(["tf", "track", "group", "cell"], sort=False).apply(lambda x: pd.Series({
        "n_sets": len(x), "mean_diff_next_close_move_A": np.average(x["diff_next_close_move_A"], weights=x["w"]) if x["w"].sum() else np.nan,
        "mean_diff_open_to_close_A": np.average(x["diff_next_bar_open_to_close_A"], weights=x["w"]) if x["w"].sum() else np.nan,
        "mean_crosses_per_1000_bars": x["crosses_per_1000_bars"].mean(), "mean_raw_effect_per_cross_R": x["raw_effect_per_cross_R"].mean(), "mean_realised_sar_per_cross_R": x["realised_sar_per_cross_R"].mean(),
        "mean_cost_round_trip_R": x["cost_round_trip_R"].mean(), "sets_with_positive_diff": int((x["diff_next_close_move_A"] > 0).sum()),
        "sets_with_raw_effect_above_cost": int((x["raw_effect_per_cross_R"] > x["cost_round_trip_R"]).sum()),
        "sets_with_realised_sar_above_cost": int((x["realised_sar_per_cross_R"] > x["cost_round_trip_R"]).sum())}), include_groups=False).reset_index()
    table(agg, "by_cell.csv")
    # roll-up per timeframe and cell group (tracks pooled: mean over cells and length sets, each cell-set once)
    tg = P.groupby(["tf", "group"], sort=False).agg(n_cells=("cell", "nunique"), n_cell_sets=("set", "size"), mean_crosses_per_1000_bars=("crosses_per_1000_bars", "mean"),
                                                   mean_diff_next_close_move_A=("diff_next_close_move_A", "mean"), mean_raw_effect_per_cross_R=("raw_effect_per_cross_R", "mean"),
                                                   mean_realised_sar_per_cross_R=("realised_sar_per_cross_R", "mean"), mean_cost_round_trip_R=("cost_round_trip_R", "mean"),
                                                   cell_sets_raw_above_cost=("raw_effect_per_cross_R", lambda v: 0)).reset_index()
    P["_above"] = (P["raw_effect_per_cross_R"] > P["cost_round_trip_R"]).astype(int)
    P["_above_sar"] = (P["realised_sar_per_cross_R"] > P["cost_round_trip_R"]).astype(int)
    tg["cell_sets_raw_above_cost"] = P.groupby(["tf", "group"], sort=False)["_above"].sum().to_numpy()
    tg["cell_sets_realised_sar_above_cost"] = P.groupby(["tf", "group"], sort=False)["_above_sar"].sum().to_numpy()
    table(tg, "by_tf_group.csv")
    tt = P.groupby("tf", sort=False).agg(n_cell_sets=("set", "size"), mean_crosses_per_1000_bars=("crosses_per_1000_bars", "mean"), mean_raw_effect_per_cross_R=("raw_effect_per_cross_R", "mean"),
                                         mean_realised_sar_per_cross_R=("realised_sar_per_cross_R", "mean"), mean_cost_round_trip_R=("cost_round_trip_R", "mean"), cell_sets_raw_above_cost=("_above", "sum"),
                                         cell_sets_realised_sar_above_cost=("_above_sar", "sum")).reset_index()
    table(tt, "by_tf.csv")
    table(pd.DataFrame(cinfo), "cells.csv")
    table(pd.DataFrame(errs, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    runlog.finish_run(run, outputs, "ok" if not errs else "ok_with_skips", notes={"wall_seconds": round(time.time() - t0, 1), "smoke": smoke, "counted": False, "cell_list_sha256": list_sha, **hashes})
    print("RESULT %s part 0 rows=%d cells=%d errors=%d" % (run.run_id, len(P), len(cinfo), len(errs)))


if __name__ == "__main__":
    main()
