# -*- coding: utf-8 -*-
"""Block F of addendum 19 (run P3-0198): V7 on the 17 cells. Executed once. Stops before any result if the cell list does not match the cells of P3-0194 one for one.

    python research/p3_videoset_c/run_f.py [--smoke-out DIR] [--nproc N] [--cells tf:track:group,...] [--n-bench N]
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
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_videoset import data as DT  # noqa: E402
from research.p3_videoset import defs as D0  # noqa: E402
from research.p3_videoset import pipeline as PL0  # noqa: E402
from research.p3_videoset_c import alphatrend as AT  # noqa: E402
from research.p3_videoset_c import defs as D  # noqa: E402
from research.p3_videoset_c import pipeline as P  # noqa: E402
from research.p3_videoset_c import runcommon as RC  # noqa: E402

SCRIPT = "research/p3_videoset_c/run_f.py"


def check_against_p3_0194() -> dict:
    """The 17 cells of the addendum against the cells of P3-0194 (cells.csv: not dropped). Returns the P3-0194 cell rows and instrument lists; raises AssertionError on any difference."""
    cells = pd.read_csv(D.RUN_B_DIR / "tables" / "cells.csv", comment="#")
    inst = pd.read_csv(D.RUN_B_DIR / "tables" / "instruments.csv", comment="#")
    live = cells[~cells["dropped"].astype(bool)]
    theirs = set(zip(live["tf"], live["track"], live["group"]))
    mine = set(D.CELLS_F)
    assert len(D.CELLS_F) == 17 and len(mine) == 17, "the addendum's list is not 17 distinct cells"
    assert theirs == mine, "cells of the addendum differ from those of P3-0194: only in addendum %s; only in P3-0194 %s" % (sorted(mine - theirs), sorted(theirs - mine))
    return {"cells": live, "inst": inst}


def cell_worker(task: dict) -> dict:
    tf, track, group = task["cell"]
    c = [x for x in DT.parse_cell_list() if (x["tf"], x["track"], x["group"]) == (tf, track, group)]
    assert len(c) == 1
    c = c[0]
    cellname = "%s:%s" % (track, group)
    label = "VID-V7-F-%s-%s:%s" % (tf, track, group)
    left, units, tick, labs = [], {}, [], []
    for s in c["symbols"]:
        fl = P.affordable(s, tf)
        if fl is False:
            left.append({"row": label, "definition": "V7", "tf": tf, "symbol": s, "rule": "plan rule (not affordable, programme flag affordable_%s = 0)" % tf, "reason": "excluded by the plan's rule on this bar size"})
            continue
        try:
            units[s] = P.prep_checked(s, tf)
        except H.NoHistory as e:
            left.append({"row": label, "definition": "V7", "tf": tf, "symbol": s, "rule": "loader rule", "reason": "NoHistory (D-034): %s" % e})
        except Exception as e:                                           # noqa: BLE001
            left.append({"row": label, "definition": "V7", "tf": tf, "symbol": s, "rule": "loader or data", "reason": "%s: %s" % (type(e).__name__, e)})
    info = {"tf": tf, "track": track, "group": group, "cell": cellname, "n_listed": len(c["symbols"]), "n_instruments": len(units), "dropped": len(units) < C.MIN_GROUP}
    out = {"info": info, "left": left, "rows": [], "tick": [], "labels": [], "instruments": []}
    if not units:
        info["dropped"] = True
        return out
    bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, [u.t for u in units.values()])
    info.update(boundary_epoch=int(bnd), boundary_date=dl.epoch_text(int(bnd), True), boundary_rule=how, share_bars_before_fixed_date=share,
                t_first=min(int(u.t[0]) for u in units.values()), t_last=max(int(u.t[-1]) for u in units.values()))
    out["instruments"] = [{"tf": tf, "cell": cellname, "symbol": s, "n_bars": int(len(u.t)), "first_bar": dl.epoch_text(int(u.t[0]), True), "last_bar": dl.epoch_text(int(u.t[-1]), True),
                           "comm_known": bool(u.known_comm), "affordable_flag_of_programme": (int(P.affordable(s, tf)) if P.affordable(s, tf) is not None else "no flag for M15")} for s, u in units.items()]
    for s, u in units.items():
        out["tick"].append({"row": label, **P.tick_report(u)})
        out["labels"].append({"row": label, "tf": tf, "symbol": s, **AT.label_difference(u.h, u.l, u.c, u.frame["tick_volume"].to_numpy(float))})
    if info["dropped"]:
        left.append({"row": label, "definition": "V7", "tf": tf, "symbol": "(cell)", "rule": "loader rule D-034", "reason": "cell dropped: %d instruments left, minimum %d" % (len(units), C.MIN_GROUP)})
        return out
    members = [{"symbol": s, "unit": u, "bnd": int(bnd)} for s, u in units.items()]
    meta = {"variant_id": label, "tf": tf, "track": track, "group": group, "cell": cellname}
    t1 = time.time()
    r = P.process_row(meta, members)
    symbols = [m["symbol"] for m in members]
    tf_ = P.trade_frame(r["a"], symbols, r["head"])
    if len(tf_):
        Path(task["trades_dir"]).mkdir(parents=True, exist_ok=True)
        tf_.to_csv(Path(task["trades_dir"]) / ("trades_%s.csv.gz" % label.replace(":", "_")), index=False, compression="gzip")
    w = r["wide"].iloc[0]
    bench = None
    if bool(w["pass_A"]):
        obs = {"mean_A": float(w["mean_r_A"]), "t_A": float(w["t_weekly_A"]), "mean_B": float(w["mean_r_B"]), "t_B": float(w["t_weekly_B"])}
        bench = P.benchmark_row(r["a"], [m["unit"] for m in members], [m["bnd"] for m in members], obs, r["head"], D.key_f(task["cell_index"]), 7, task["n_bench"])
    out["rows"].append({"wide": r["wide"], "results": r["results"], "instrument": r["instrument"], "year": r["year"], "exit": r["exit"], "fin": r["fin"], "extreme": r["extreme"], "funnel": r["funnel"],
                        "bench": bench, "seconds": time.time() - t1, "n_trades": int(len(r["a"]["r"])), "registry": P.registry_row(r["head"], r["a"], "RUNID", task["dh"], task["date"], cellname, tf)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke-out", default=None)
    ap.add_argument("--cells", default="", help="smoke only: comma list tf:track:group")
    ap.add_argument("--nproc", type=int, default=3)
    ap.add_argument("--n-bench", type=int, default=D0.BENCH_SETS)
    a = ap.parse_args(argv)
    smoke = a.smoke_out is not None
    assert smoke or (not a.cells and a.n_bench == D0.BENCH_SETS), "--cells and --n-bench are for smoke runs"
    t0 = time.time()
    hashes = P.assert_frozen()
    dh = hashes["data_hash_full"]
    chk = check_against_p3_0194()                                       # stops before any result
    reg_path = (Path(a.smoke_out) / "registry_stage3az_c.csv.gz") if smoke else D.REG_GZ
    if not smoke:
        prev = pd.read_csv(D.REG_GZ)
        assert len(prev) == 3 and (prev["run_id"] == D.RUN_E).all(), "registry file is not the one block E wrote"
    run, tabs = RC.start_run(D.RUN_F, SCRIPT, sys.argv[1:] if argv is None else argv, hashes, "S3az-videos-part2a-block-F", Path(a.smoke_out) if smoke else None, ["research/p3_videoset_c/run_f.py"])
    log = PL0.Log(run.dir / "progress.log")
    only = set(x for x in a.cells.split(",") if x)
    specs = [c for c in D.CELLS_F if not only or ("%s:%s:%s" % c) in only]
    log("run %s started (smoke=%s); %d cells; cell list matches the 17 live cells of P3-0194" % (run.run_id, smoke, len(specs)))
    date = time.strftime("%Y-%m-%d", time.gmtime())
    tasks = [{"cell": c, "cell_index": D.CELLS_F.index(c), "n_bench": a.n_bench, "trades_dir": str(D.SCRATCH / ("smoke" if smoke else run.run_id)), "dh": dh, "date": date} for c in specs]
    res = C.pool_map(cell_worker, tasks, nproc=a.nproc)
    cinfo, rows, left, inst_info, tick, labs = [], [], [], [], [], []
    for tk, r in zip(tasks, res):
        assert "error" not in r, "cell %s failed: %s" % (tk["cell"], str(r.get("error"))[:400])
        cinfo.append(r["info"]); rows += r["rows"]; left += r["left"]; inst_info += r["instruments"]; tick += r["tick"]; labs += r["labels"]
        log("cell %s: %d of %d instruments%s" % (":".join(tk["cell"]), r["info"]["n_instruments"], r["info"]["n_listed"], "" if not r["rows"] else ", %d trades, %.0fs" % (r["rows"][0]["n_trades"], r["rows"][0]["seconds"])))
    assert len(rows) == len(specs), "a cell gave no row: %s" % [c for c in cinfo if c["dropped"]]
    # boundary and instrument check against P3-0194 (reported, not a reason to change anything: the cells are the programme's)
    lg = chk["cells"].set_index(["tf", "track", "group"])
    for c in cinfo:
        k = (c["tf"], c["track"], c["group"])
        c["boundary_matches_P3_0194"] = bool(int(lg.loc[k, "boundary_epoch"]) == c["boundary_epoch"])
        c["n_instruments_P3_0194"] = int(lg.loc[k, "n_instruments"])
    wide = pd.concat([x["wide"] for x in rows], ignore_index=True)
    date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; M15 history rule; D-046)" % (
        dl.epoch_text(min(c["t_first"] for c in cinfo), True), dl.epoch_text(max(c["t_last"] for c in cinfo), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + D.LOADER_RULES + " | addendum 19 sha256 " + D.ADDENDUM_SHA + " | cell list sha256 " + D.CELL_LIST_SHA
    outputs = []

    def table(df, name):
        outputs.append(PL0.write_table(df, tabs / name, footer))

    cat = lambda key: pd.DataFrame([y for x in rows for y in x[key]])           # noqa: E731
    passers = wide[wide["pass_A"]]
    bench = pd.DataFrame([x["bench"] for x in rows if x["bench"] is not None])
    keep = ["variant_id", "tf", "cell", "setup", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A",
            "mean_r_long_B", "mean_r_short_B", "pass_B", "survivor"]
    pb = passers[keep].merge(bench.drop(columns=[c_ for c_ in ("tf", "track", "group", "cell", "setup", "filter", "exit") if c_ in bench.columns]), on="variant_id", how="left") if len(bench) and len(passers) else passers[keep].copy()
    table(cat("results"), "results_rows.csv.gz")
    table(wide, "definitions_rows.csv.gz")
    table(stats.counts_table(wide), "counts.csv")
    table(wide[wide["survivor"]], "survivors.csv")
    table(pb, "partA_passers_benchmark.csv")
    table(cat("instrument"), "by_instrument.csv.gz")
    table(cat("year"), "by_year.csv.gz")
    table(cat("exit"), "exits.csv")
    table(cat("fin"), "nights_and_financing.csv")
    table(cat("extreme"), "stop_distance_and_r_extremes.csv")
    table(cat("funnel"), "signal_funnel.csv.gz")
    table(pd.DataFrame(cinfo), "cells.csv")
    table(pd.DataFrame(inst_info), "instruments.csv")
    table(pd.DataFrame(left, columns=["row", "definition", "tf", "symbol", "rule", "reason"]), "left_out_instruments.csv")
    table(pd.DataFrame(tick), "tick_volume_check.csv")
    table(pd.DataFrame(labs), "label_reading_difference.csv")
    reg = pd.DataFrame([x["registry"] | {"run_id": run.run_id} for x in rows], columns=RC.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide) == len(specs)
    full = reg if smoke else pd.concat([prev, reg], ignore_index=True)
    assert full["variant_id"].is_unique
    full.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
    outputs.append(str(reg_path))
    notes = {"smoke_before_logged_run": "scratch smoke runs of this script (E: all rows; F: 2 cells, 20 benchmark sets) and of the control function on one cell, on the same code, before this run; no rule, parameter or list was changed because of their figures", "wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "cells_in_addendum": len(D.CELLS_F), "rows_run_counted": int(len(wide)), "n_pass_A": int(wide["pass_A"].sum()),
             "n_survivors": int(wide["survivor"].sum()), "n_sets_benchmark": a.n_bench, "benchmark_seed_base": D0.BENCH_SEED, "left_out": [x["row"] + ":" + x["symbol"] for x in left],
             "labels_in_one_reading_only_total": int(pd.DataFrame(labs)["labels_in_one_reading_only"].sum()), "trades_dir": str(D.SCRATCH), "registry": str(reg_path), "readings": AT.__doc__, **hashes}
    runlog.finish_run(run, outputs, "ok" if not left else "ok_with_left_out_instruments", notes=notes)
    print("RESULT %s rows=%d pass_A=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), int(wide["pass_A"].sum()), int(wide["survivor"].sum()), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
