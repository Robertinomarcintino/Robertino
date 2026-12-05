# -*- coding: utf-8 -*-
"""Section 3az (programme addendum 17), block B: V1 to V4 on the 20 cells of the addendum. One logged run (P3-0194), executed once.

    python research/p3_videoset/run_block_b.py [--smoke-out DIR] [--cells tf:track:group,...] [--nproc N] [--n-sets N] [--smoke-note TEXT]

The specification is the frozen addendum 17 (sha256 asserted). Discovery data only, through the main loader (rules v5), cost model cm-mt5-0.1, cells and A / B boundaries as the programme defines them
(cell list of s3ar; a cell with fewer than 5 instruments left after the loader rules is dropped, D-034, as in every earlier run). Controls: 100 random sets for every V2 / V3 row; the s3c
benchmark (500 sets) for every part-A passer. A smoke run (--smoke-out) writes under the scratch folder only. Trade-level files go to the scratch folder (--trades-dir), never into the repository."""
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
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_videoset import analysis as AN  # noqa: E402
from research.p3_videoset import data as DT  # noqa: E402
from research.p3_videoset import defs as D  # noqa: E402
from research.p3_videoset import pipeline as PL  # noqa: E402
from research.p3_videoset.run_block_a import REG_COLS  # noqa: E402

SCRIPT = "research/p3_videoset/run_block_b.py"
DEFAULT_TRADES = Path("/tmp/claude-0/-home-user/d20c07a9-a7b0-516a-8c59-730b82d3dd32/scratchpad/videoset/trades_B")


def cell_worker(task: dict) -> dict:
    """All four definitions on one cell. Returns table rows (lists of dicts) and registry rows; trade-level files are written to task['trades_dir']."""
    tf, track, group = task["cell"]
    cells = DT.parse_cell_list()
    c = [x for x in cells if (x["tf"], x["track"], x["group"]) == (tf, track, group)]
    assert len(c) == 1, "cell %s not in the cell list" % (task["cell"],)
    c = c[0]
    syms = c["symbols"][:task["limit"]] if task.get("limit") else c["symbols"]
    st = DT.cell_state(tf, track, group, syms)
    info = {"tf": tf, "track": track, "group": group, "cell": "%s:%s" % (track, group), "n_listed": len(c["symbols"]), "n_instruments": st["n_ok"], "dropped": bool(st["dropped"]),
            "boundary_epoch": st["boundary"], "boundary_date": dl.epoch_text(st["boundary"], True) if st["boundary"] else "", "boundary_rule": st["how"],
            "share_bars_before_fixed_date": st["share"], "boundary_matches_P3_0174": st["boundary_matches_P3_0174"],
            "t_first": min(int(u.t[0]) for u in st["units"].values()) if st["units"] else None, "t_last": max(int(u.t[-1]) for u in st["units"].values()) if st["units"] else None}
    out = {"info": info, "errors": st["errors"], "rows": [], "instruments": [{"tf": tf, "cell": info["cell"], "symbol": s, "n_bars": int(len(u.t)), "first_bar": dl.epoch_text(int(u.t[0]), True),
                                                                             "last_bar": dl.epoch_text(int(u.t[-1]), True), "comm_known": bool(u.known_comm)} for s, u in st["units"].items()]}
    if st["dropped"]:
        return out
    members = [{"symbol": s, "unit": u, "bnd": st["boundary"], "bsource": "cell"} for s, u in st["units"].items()]
    for k, v in enumerate(D.DEF_ORDER):
        vid = "VID-%s-B-%s-%s:%s" % (v, tf, track, group)
        meta = {"variant_id": vid, "v": v, "tf": tf, "track": track, "group": group, "cell": info["cell"]}
        key1 = 100 + task["cell_index"] * 4 + k
        t1 = time.time()
        r = PL.process_row(meta, members, key1, do_controls=True, do_bench=True, n_ctrl=task["n_ctrl"], n_bench=task["n_bench"])
        symbols = [m["symbol"] for m in members]
        tf_ = PL.trade_frame(r["a"], symbols, r["head"])
        if len(tf_):
            Path(task["trades_dir"]).mkdir(parents=True, exist_ok=True)
            tf_.to_csv(Path(task["trades_dir"]) / ("trades_%s.csv.gz" % vid.replace(":", "_")), index=False, compression="gzip")
        out["rows"].append({"variant_id": vid, "wide": r["wide"], "results": r["results"], "instrument": r["instrument"], "year": r["year"], "exit": r["exit"], "fin": r["fin"], "extreme": r["extreme"],
                            "funnel": r["funnel"], "control": r["control"], "bench": r["bench"], "seconds": time.time() - t1, "n_trades": int(len(r["a"]["r"])),
                            "registry": AN.registry_row(r["head"], r["a"], "RUNID", task["dh"], task["date"], info["cell"], tf, "long" if v in D.LONG_ONLY else "both", v)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke-out", default=None, help="scratch folder: smoke run, nothing is written to the repository")
    ap.add_argument("--cells", default="", help="smoke only: comma list tf:track:group")
    ap.add_argument("--limit", type=int, default=0, help="smoke only: first N instruments per cell")
    ap.add_argument("--nproc", type=int, default=3)
    ap.add_argument("--n-sets", type=int, default=D.CTRL_SETS, help="control sets (smoke only; the addendum says 100)")
    ap.add_argument("--n-bench", type=int, default=D.BENCH_SETS, help="benchmark sets (smoke only; the programme says 500)")
    ap.add_argument("--trades-dir", default=str(DEFAULT_TRADES))
    ap.add_argument("--smoke-note", default="")
    a = ap.parse_args(argv)
    smoke = a.smoke_out is not None
    assert smoke or (a.n_sets == D.CTRL_SETS and a.n_bench == D.BENCH_SETS and not a.cells and not a.limit), "--n-sets, --n-bench, --cells and --limit are for smoke runs"
    t0 = time.time()
    hashes = DT.assert_frozen()
    dh = hashes["data_hash_full"]
    assert DT.sha256_file(D.CELL_LIST) == D.CELL_LIST_SHA, "cell_list.txt is not the cell list of s3ar"
    out_root = Path(a.smoke_out) if smoke else None
    reg_path = (out_root / "registry_stage3az.csv.gz") if smoke else D.REG_GZ
    if not smoke:
        assert D.REG_GZ.exists(), "run block A first: %s holds its 8 rows" % D.REG_GZ
        prev = pd.read_csv(D.REG_GZ)
        assert len(prev) <= 8 and (prev["run_id"] == D.RUN_A).all(), "registry file is not the one block A wrote"
    run = PL.new_fixed_run(D.RUN_B, SCRIPT, sys.argv[1:] if argv is None else argv, dh, runs_root=(out_root / "runs") if smoke else None, smoke=smoke)
    run["study"] = "S3az-videos-part1-block-B"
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
    only = set(x for x in a.cells.split(",") if x)
    cell_specs = [c for c in D.CELLS_B if not only or ("%s:%s:%s" % c) in only]
    log("run %s started (smoke=%s); %d cells of the addendum" % (run.run_id, smoke, len(cell_specs)))
    date = time.strftime("%Y-%m-%d", time.gmtime())
    tasks = [{"cell": c, "cell_index": D.CELLS_B.index(c), "limit": a.limit, "n_ctrl": a.n_sets, "n_bench": a.n_bench, "trades_dir": str(Path(a.trades_dir) / ("smoke" if smoke else run.run_id)), "dh": dh,
              "date": date} for c in cell_specs]
    res = C.pool_map(cell_worker, tasks, nproc=a.nproc)
    errors, cinfo, inst_info, rows = [], [], [], []
    for tk, r in zip(tasks, res):
        if "error" in r:
            errors.append({"tf": tk["cell"][0], "track": tk["cell"][1], "group": tk["cell"][2], "symbol": "(cell)", "error": "worker: " + r["error"]})
            log("cell %s FAILED: %s" % (tk["cell"], r["error"][:300]))
            continue
        errors += r["errors"]
        cinfo.append(r["info"])
        inst_info += r["instruments"]
        rows += r["rows"]
        log("cell %s:%s:%s %s: %d instruments%s" % (r["info"]["tf"], r["info"]["track"], r["info"]["group"], "DROPPED" if r["info"]["dropped"] else "ok", r["info"]["n_instruments"],
                                                    "" if r["info"]["dropped"] else ", 4 rows, %.0fs" % sum(x["seconds"] for x in r["rows"])))
    assert not [e for e in errors if e["symbol"] == "(cell)" and e["error"].startswith("worker")], "a cell worker failed"
    mism = [c for c in cinfo if c["boundary_matches_P3_0174"] is False]
    assert not mism or a.limit, "boundary differs from the programme's logged cells: %s" % mism
    wide = pd.concat([x["wide"] for x in rows], ignore_index=True)
    ranges = [(c["t_first"], c["t_last"]) for c in cinfo if c["t_first"] is not None]
    date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; M15 history rule; D-046)" % (dl.epoch_text(min(r[0] for r in ranges), True), dl.epoch_text(max(r[1] for r in ranges), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + D.LOADER_RULES + " | addendum 17 sha256 " + D.ADDENDUM_SHA + " | cell list sha256 " + D.CELL_LIST_SHA
    outputs = []

    def table(df, name):
        outputs.append(PL.write_table(df, tabs / name, footer))

    cat = lambda key: pd.DataFrame([y for x in rows for y in x[key]])           # noqa: E731
    counts = stats.counts_table(wide)
    passers = wide[wide["pass_A"]]
    bench = pd.DataFrame([x["bench"] for x in rows if x["bench"] is not None])
    keep = ["variant_id", "tf", "cell", "setup", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A",
            "mean_r_long_B", "mean_r_short_B", "pass_B", "survivor"]
    pb = passers[keep].merge(bench.drop(columns=[c_ for c_ in ("tf", "track", "group", "cell", "setup", "filter", "exit") if c_ in bench.columns]), on="variant_id", how="left") if len(bench) and len(passers) else passers[keep].copy()
    cells_df = pd.DataFrame(cinfo)
    table(cat("results"), "results_rows.csv.gz")
    table(wide, "definitions_rows.csv.gz")
    table(counts, "counts.csv")
    table(wide[wide["survivor"]], "survivors.csv")
    table(pb, "partA_passers_benchmark.csv")
    table(cat("control"), "controls_v2_v3.csv")
    table(cat("instrument"), "by_instrument.csv.gz")
    table(cat("year"), "by_year.csv.gz")
    table(cat("exit"), "exits.csv")
    table(cat("fin"), "nights_and_financing.csv")
    table(cat("extreme"), "stop_distance_and_r_extremes.csv")
    table(cat("funnel"), "signal_funnel.csv.gz")
    table(cells_df, "cells.csv")
    table(pd.DataFrame(inst_info), "instruments.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    reg = pd.DataFrame([x["registry"] | {"run_id": run.run_id} for x in rows], columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide)
    if smoke:
        full = reg
    else:
        full = pd.concat([prev, reg], ignore_index=True)
        assert full["variant_id"].is_unique
    full.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
    outputs.append(str(reg_path))
    dropped = [c for c in cinfo if c["dropped"]]
    notes = {"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "n_cells_in_addendum": len(D.CELLS_B), "n_cells_run": len(cinfo) - len(dropped),
             "cells_dropped_d034": ["%s:%s:%s (%d of %d instruments)" % (c["tf"], c["track"], c["group"], c["n_instruments"], c["n_listed"]) for c in dropped], "rows_in_addendum": 4 * len(D.CELLS_B),
             "rows_run_counted": int(len(wide)), "n_pass_A": int(wide["pass_A"].sum()), "n_survivors": int(wide["survivor"].sum()), "n_sets_controls": a.n_sets, "n_sets_benchmark": a.n_bench,
             "control_seed_base": D.CTRL_SEED, "benchmark_seed_base": D.BENCH_SEED, "registry": str(reg_path), "trades_dir": str(a.trades_dir), "smoke_before_logged_run": a.smoke_note or "none",
             "readings": D.READINGS, **hashes}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    log("done: %d rows, %d part-A passers, %d survivors, wall %.0fs" % (len(wide), int(wide["pass_A"].sum()), int(wide["survivor"].sum()), time.time() - t0))
    print("RESULT %s rows=%d pass_A=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), int(wide["pass_A"].sum()), int(wide["survivor"].sum()), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
