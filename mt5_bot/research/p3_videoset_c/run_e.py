# -*- coding: utf-8 -*-
"""Block E of addendum 19 (run P3-0197): V7 on the video's markets and bar sizes, rows E1 (D1), E2 (H4), E3 (H1). Executed once.

    python research/p3_videoset_c/run_e.py [--smoke-out DIR]
"""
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
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_videoset import data as DT  # noqa: E402
from research.p3_videoset import pipeline as PL0  # noqa: E402
from research.p3_videoset_c import alphatrend as AT  # noqa: E402
from research.p3_videoset_c import defs as D  # noqa: E402
from research.p3_videoset_c import pipeline as P  # noqa: E402
from research.p3_videoset_c import runcommon as RC  # noqa: E402

SCRIPT = "research/p3_videoset_c/run_e.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke-out", default=None)
    a = ap.parse_args(argv)
    smoke = a.smoke_out is not None
    t0 = time.time()
    hashes = P.assert_frozen()
    dh = hashes["data_hash_full"]
    reg_path = (Path(a.smoke_out) / "registry_stage3az_c.csv.gz") if smoke else D.REG_GZ
    if not smoke:
        assert not D.REG_GZ.exists(), "%s exists already: block E runs first and once" % D.REG_GZ
    run, tabs = RC.start_run(D.RUN_E, SCRIPT, sys.argv[1:] if argv is None else argv, hashes, "S3az-videos-part2a-block-E", Path(a.smoke_out) if smoke else None, ["research/p3_videoset_c/run_e.py"])
    log = PL0.Log(run.dir / "progress.log")
    log("run %s started (smoke=%s); rows E1..E3" % (run.run_id, smoke))
    cells = DT.parse_cell_list()
    date = time.strftime("%Y-%m-%d", time.gmtime())
    left_out, bound_rows, used_rows, tick_rows, lab_rows, trade_all, reg, wide_all = [], [], [], [], [], [], [], []
    tables = {k: [] for k in ("results", "instrument", "year", "exit", "fin", "extreme", "funnel")}
    ranges = {}
    for rid, tf in D.ROWS_E.items():
        members, used = [], []
        for sym in D.E_INSTRUMENTS:
            fl = P.affordable(sym, tf)
            if fl is False:
                left_out.append({"row": rid, "definition": "V7", "tf": tf, "symbol": sym, "rule": "plan rule (not affordable, programme flag affordable_%s = 0)" % tf, "reason": "excluded by the plan's rule on this bar size"})
                continue
            try:
                u = P.prep_checked(sym, tf)
            except H.NoHistory as e:
                left_out.append({"row": rid, "definition": "V7", "tf": tf, "symbol": sym, "rule": "loader rule", "reason": "NoHistory (D-034): %s" % e})
                continue
            except Exception as e:                                  # noqa: BLE001
                left_out.append({"row": rid, "definition": "V7", "tf": tf, "symbol": sym, "rule": "loader or data", "reason": "%s: %s" % (type(e).__name__, e)})
                continue
            bnd, src = DT.instrument_boundary(sym, tf, u, cells)
            members.append({"symbol": sym, "unit": u, "bnd": bnd})
            used.append(sym)
            tr = P.tick_report(u)
            tick_rows.append({"row": rid, **tr})
            lab = AT.label_difference(u.h, u.l, u.c, u.frame["tick_volume"].to_numpy(float))
            lab_rows.append({"row": rid, "tf": tf, "symbol": sym, **lab})
            bound_rows.append({"row": rid, "tf": tf, "symbol": sym, "boundary_epoch": int(bnd), "boundary_date": dl.epoch_text(bnd, True), "boundary_source": src,
                               "track": dl.track_of(DT.universe_row(sym)["file_name"]), "first_bar": dl.epoch_text(int(u.t[0]), True), "last_bar": dl.epoch_text(int(u.t[-1]), True), "n_bars": int(len(u.t)),
                               "affordable_flag_of_programme": int(DT.universe_row(sym)["affordable_" + tf])})
            r0 = ranges.setdefault(tf, [int(u.t[0]), int(u.t[-1])])
            ranges[tf] = [min(r0[0], int(u.t[0])), max(r0[1], int(u.t[-1]))]
        vid = "VID-V7-%s-%s-video" % (rid, tf)
        if not members:
            left_out.append({"row": rid, "definition": "V7", "tf": tf, "symbol": "(row)", "rule": "", "reason": "no instrument of the row has usable bars"})
            continue
        meta = {"variant_id": vid, "tf": tf, "track": "video", "group": rid, "cell": "video:" + rid}
        t1 = time.time()
        r = P.process_row(meta, members)
        used_rows.append({"row": rid, "variant_id": vid, "definition": "V7", "tf": tf, "instruments_listed": ",".join(D.E_INSTRUMENTS), "instruments_used": ",".join(used),
                          "instruments_left_out": ",".join(s for s in D.E_INSTRUMENTS if s not in used)})
        for k in tables:
            tables[k] += r[k]
        wide_all.append(r["wide"])
        tf_ = P.trade_frame(r["a"], used, r["head"])
        if len(tf_):
            tdir = D.SCRATCH / "smoke" if smoke else D.SCRATCH
            tdir.mkdir(parents=True, exist_ok=True)
            tf_.to_csv(tdir / ("trades_%s_%s.csv.gz" % (D.RUN_E, vid)), index=False, compression="gzip")
        reg.append(P.registry_row(r["head"], r["a"], run.run_id, dh, date, "video:" + ",".join(used), tf))
        w = r["wide"].iloc[0]
        log("%s %s: %d instruments, %d trades, A %s / mean %.4f / t %.2f, B %s / mean %.4f / t %.2f, survivor=%s (%.0fs)" % (
            rid, tf, len(members), len(r["a"]["r"]), w["n_A"], w["mean_r_A"], w["t_weekly_A"], w["n_B"], w["mean_r_B"], w["t_weekly_B"], bool(w["survivor"]), time.time() - t1))
    wide = pd.concat(wide_all, ignore_index=True)
    wide["row"] = [x["row"] for x in used_rows]
    date_range = "; ".join("%s %s .. %s" % (tf, dl.epoch_text(b[0], True), dl.epoch_text(b[1], True)) for tf, b in sorted(ranges.items())) + " (discovery; long track to 2018-12-31, recent track to 2021-12-31)"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + D.LOADER_RULES + " | addendum 19 sha256 " + D.ADDENDUM_SHA
    outputs = []

    def table(df, name):
        outputs.append(PL0.write_table(df, tabs / name, footer))

    table(pd.DataFrame(tables["results"]), "results_rows.csv.gz")
    table(wide, "definitions_rows.csv")
    table(stats.counts_table(wide), "counts.csv")
    table(pd.DataFrame(used_rows), "rows_instruments.csv")
    table(pd.DataFrame(bound_rows), "boundaries_by_instrument.csv")
    table(pd.DataFrame(left_out, columns=["row", "definition", "tf", "symbol", "rule", "reason"]), "left_out_instruments.csv")
    table(pd.DataFrame(tables["instrument"]), "by_instrument.csv")
    table(pd.DataFrame(tables["year"]), "by_year.csv")
    table(pd.DataFrame(tables["exit"]), "exits.csv")
    table(pd.DataFrame(tables["fin"]), "nights_and_financing.csv")
    table(pd.DataFrame(tables["extreme"]), "stop_distance_and_r_extremes.csv")
    table(pd.DataFrame(tables["funnel"]), "signal_funnel.csv")
    table(pd.DataFrame(tick_rows), "tick_volume_check.csv")
    table(pd.DataFrame(lab_rows), "label_reading_difference.csv")
    reg_df = pd.DataFrame(reg, columns=RC.REG_COLS)
    assert reg_df["variant_id"].is_unique and len(reg_df) == len(used_rows)
    reg_df.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
    outputs.append(str(reg_path))
    notes = {"smoke_before_logged_run": "scratch smoke runs of this script (E: all rows; F: 2 cells, 20 benchmark sets) and of the control function on one cell, on the same code, before this run; no rule, parameter or list was changed because of their figures", "wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "rows_run": len(used_rows), "n_counted": len(used_rows), "n_pass_A": int(wide["pass_A"].sum()),
             "n_survivors": int(wide["survivor"].sum()), "left_out": [x["row"] + ":" + x["symbol"] for x in left_out], "trades_dir": str(D.SCRATCH), "registry": str(reg_path),
             "labels_in_one_reading_only_total": int(pd.DataFrame(lab_rows)["labels_in_one_reading_only"].sum()), "readings": AT.__doc__, **hashes}
    runlog.finish_run(run, outputs, "ok" if not left_out else "ok_with_left_out_instruments", notes=notes)
    print("RESULT %s rows=%d pass_A=%d survivors=%d wall=%.0fs" % (run.run_id, len(used_rows), int(wide["pass_A"].sum()), int(wide["survivor"].sum()), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
