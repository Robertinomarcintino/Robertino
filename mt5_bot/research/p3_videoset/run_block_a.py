# -*- coding: utf-8 -*-
"""Section 3az (programme addendum 17), block A rows A1..A8: the videos' own markets and bar sizes. One logged run (P3-0193), executed once.

    python research/p3_videoset/run_block_a.py [--smoke-out DIR] [--n-sets N] [--smoke-note TEXT]

The specification is the frozen addendum 17 (sha256 asserted). Discovery data only, through the main loader (rules v5), cost model cm-mt5-0.1. A smoke run (--smoke-out) writes everything under
the given scratch folder and nothing in the repository. Controls: 100 random sets for every V2 / V3 row (inside this run)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_videoset_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_videoset import analysis as AN  # noqa: E402
from research.p3_videoset import data as DT  # noqa: E402
from research.p3_videoset import defs as D  # noqa: E402
from research.p3_videoset import pipeline as PL  # noqa: E402

SCRIPT = "research/p3_videoset/run_block_a.py"
REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe", "direction", "period", "data_hash", "cost_model", "n_trades", "win_rate",
            "profit_factor", "reward_risk", "max_dd_pct", "ann_return_pct", "profitable_months_pct", "score", "passes_gates"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke-out", default=None, help="scratch folder: smoke run, nothing is written to the repository")
    ap.add_argument("--n-sets", type=int, default=D.CTRL_SETS)
    ap.add_argument("--smoke-note", default="", help="text recorded in the run notes about a smoke run made before this one")
    a = ap.parse_args(argv)
    smoke = a.smoke_out is not None
    assert smoke or a.n_sets == D.CTRL_SETS, "the number of control sets is the addendum's 100; --n-sets is for smoke runs"
    t0 = time.time()
    hashes = DT.assert_frozen()
    dh = hashes["data_hash_full"]
    out_root = Path(a.smoke_out) if smoke else None
    reg_path = (out_root / "registry_stage3az.csv.gz") if smoke else D.REG_GZ
    if not smoke:
        assert not D.REG_GZ.exists(), "%s exists already: block A runs once" % D.REG_GZ
    run = PL.new_fixed_run(D.RUN_A, SCRIPT, sys.argv[1:] if argv is None else argv, dh, runs_root=(out_root / "runs") if smoke else None, smoke=smoke)
    run["study"] = "S3az-videos-part1-block-A"
    run["source"] = "real"
    run["counted"] = True
    run["loader_rules"] = D.LOADER_RULES
    run["cost_model"] = D.COST_MODEL
    run["cell_list_sha256"] = D.CELL_LIST_SHA
    run.update(hashes)
    runlog._write(run)
    tabs = run.dir / "tables"
    tabs.mkdir(exist_ok=True)
    log = PL.Log(run.dir / "progress.log")
    log("run %s started (smoke=%s); %d rows" % (run.run_id, smoke, len(D.ROWS_A)))
    cells = DT.parse_cell_list()
    assert DT.sha256_file(D.CELL_LIST) == D.CELL_LIST_SHA, "cell_list.txt is not the cell list of s3ar"
    date = time.strftime("%Y-%m-%d", time.gmtime())
    unit_cache, left_out, bound_rows = {}, [], []
    res_all, wide_all, inst_all, year_all, exit_all, fin_all, ext_all, fun_all, ctl_all, reg, trade_all, used_rows = [], [], [], [], [], [], [], [], [], [], [], []
    ranges = {}
    for key1, (rid, (v, tf, listed)) in enumerate(D.ROWS_A.items(), start=1):
        members, used = [], []
        for sym in listed:
            ck = (tf, sym)
            if ck not in unit_cache:
                try:
                    unit_cache[ck] = DT.prep(sym, tf)
                except H.NoHistory as e:
                    unit_cache[ck] = "NoHistory (D-034): %s" % e
                except Exception as e:                       # noqa: BLE001 - recorded, instrument left out of the row (rule 7)
                    unit_cache[ck] = "%s: %s" % (type(e).__name__, e)
            u = unit_cache[ck]
            if isinstance(u, str):
                left_out.append({"row": rid, "definition": v, "tf": tf, "symbol": sym, "reason": u})
                continue
            bnd, src = DT.instrument_boundary(sym, tf, u, cells)
            members.append({"symbol": sym, "unit": u, "bnd": bnd, "bsource": src})
            used.append(sym)
            bound_rows.append({"row": rid, "tf": tf, "symbol": sym, "boundary_epoch": int(bnd), "boundary_date": dl.epoch_text(bnd, True), "boundary_source": src,
                               "cells_of_this_bar_size_holding_it": "; ".join(DT.cells_holding(sym, tf, cells)) or "none", "track": dl.track_of(DT.universe_row(sym)["file_name"]),
                               "first_bar": dl.epoch_text(int(u.t[0]), True), "last_bar": dl.epoch_text(int(u.t[-1]), True), "n_bars": int(len(u.t)),
                               "affordable_flag_of_programme": int(DT.universe_row(sym)["affordable_" + tf]) if tf in ("H1", "H4", "D1") else np.nan})
            r0 = ranges.setdefault(tf, [int(u.t[0]), int(u.t[-1])])
            ranges[tf] = [min(r0[0], int(u.t[0])), max(r0[1], int(u.t[-1]))]
        vid = "VID-%s-%s-%s-video%d" % (v, rid, tf, len(listed))
        meta = {"variant_id": vid, "v": v, "tf": tf, "track": "video", "group": rid, "cell": "video:" + rid}
        if not members:
            left_out.append({"row": rid, "definition": v, "tf": tf, "symbol": "(row)", "reason": "no instrument of the row has usable bars"})
            continue
        t1 = time.time()
        r = PL.process_row(meta, members, key1, do_controls=True, n_ctrl=a.n_sets)
        used_rows.append({"row": rid, "variant_id": vid, "definition": v, "tf": tf, "instruments_listed": ",".join(listed), "instruments_used": ",".join(used),
                          "instruments_left_out": ",".join(s for s in listed if s not in used)})
        res_all += r["results"]
        wide_all.append(r["wide"])
        inst_all += r["instrument"]
        year_all += r["year"]
        exit_all += r["exit"]
        fin_all += r["fin"]
        ext_all += r["extreme"]
        fun_all += r["funnel"]
        ctl_all += r["control"]
        trade_all.append(PL.trade_frame(r["a"], used, r["head"]))
        reg.append(AN.registry_row(r["head"], r["a"], run.run_id, dh, date, "video:" + ",".join(used), tf, "long" if v in D.LONG_ONLY else "both", v))
        w = r["wide"].iloc[0]
        log("%s %s %s: %d instruments, %d trades, A %d / mean %.4f / t %.2f, B %d / mean %.4f / t %.2f, survivor=%s (%.0fs)" % (
            rid, v, tf, len(members), len(r["a"]["r"]), w["n_A"], w["mean_r_A"], w["t_weekly_A"], w["n_B"], w["mean_r_B"], w["t_weekly_B"], bool(w["survivor"]), time.time() - t1))
    wide = pd.concat(wide_all, ignore_index=True)
    wide["row"] = [x["row"] for x in used_rows]
    date_range = "; ".join("%s %s .. %s" % (tf, dl.epoch_text(b[0], True), dl.epoch_text(b[1], True)) for tf, b in sorted(ranges.items())) + " (discovery; long track to 2018-12-31, recent track to 2021-12-31)"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + D.LOADER_RULES + " | addendum 17 sha256 " + D.ADDENDUM_SHA
    outputs = []

    def table(df, name):
        outputs.append(PL.write_table(df, tabs / name, footer))

    table(pd.DataFrame(res_all), "results_rows.csv.gz")
    table(wide, "definitions_rows.csv")
    table(pd.DataFrame(used_rows), "rows_instruments.csv")
    table(pd.DataFrame(bound_rows), "boundaries_by_instrument.csv")
    table(pd.DataFrame(left_out, columns=["row", "definition", "tf", "symbol", "reason"]), "left_out_instruments.csv")
    table(pd.DataFrame(inst_all), "by_instrument.csv")
    table(pd.DataFrame(year_all), "by_year.csv")
    table(pd.DataFrame(exit_all), "exits.csv")
    table(pd.DataFrame(fin_all), "nights_and_financing.csv")
    table(pd.DataFrame(ext_all), "stop_distance_and_r_extremes.csv")
    table(pd.DataFrame(fun_all), "signal_funnel.csv")
    table(pd.DataFrame(ctl_all), "controls_v2_v3.csv")
    table(pd.concat([x for x in trade_all if len(x)], ignore_index=True), "trades.csv.gz")
    reg_df = pd.DataFrame(reg, columns=REG_COLS)
    assert reg_df["variant_id"].is_unique and len(reg_df) == len(used_rows)
    reg_df.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
    outputs.append(str(reg_path))
    notes = {"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "rows_run": len(used_rows), "rows_in_addendum": len(D.ROWS_A), "n_counted": len(used_rows),
             "n_sets_controls": a.n_sets, "control_seed_base": D.CTRL_SEED, "n_survivors": int(wide["survivor"].sum()), "n_pass_A": int(wide["pass_A"].sum()), "registry": str(reg_path),
             "smoke_before_logged_run": a.smoke_note or "none", "left_out": [x["row"] + ":" + x["symbol"] for x in left_out], "readings": D.READINGS, **hashes}
    runlog.finish_run(run, outputs, "ok" if not left_out else "ok_with_left_out_instruments", notes=notes)
    log("done: %d rows, %d survivors, wall %.0fs" % (len(used_rows), int(wide["survivor"].sum()), time.time() - t0))
    print("RESULT %s rows=%d pass_A=%d survivors=%d wall=%.0fs" % (run.run_id, len(used_rows), int(wide["pass_A"].sum()), int(wide["survivor"].sum()), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
