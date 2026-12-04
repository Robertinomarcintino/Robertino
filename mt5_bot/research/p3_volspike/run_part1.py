# -*- coding: utf-8 -*-
"""s3an part 1 (descriptive, part A only, NOT counted). One logged run.   python research/p3_volspike/run_part1.py [--nproc 2] [--out DIR] [--limit N]"""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_volspike_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_volspike import common_vs as CA  # noqa: E402
from research.p3_volspike import libvs, vs  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

LIMIT_MB = 5.0
CNT = ["n_dir", "ovn_follow", "ovn_sumD", "nxt_follow", "nxt_sumD"]


def derive(R: pd.DataFrame, keys: list) -> pd.DataFrame:
    """keys without the rule. Session counts come from the 'ANY' rows (N = sessions with a value of the window, n_grp = sessions in the group), direction figures from the BAR / AFTER rows."""
    a = R[R["rule"] == "ANY"].groupby(keys, as_index=False)[["N", "n_grp"]].sum()
    d = R[R["rule"] != "ANY"].groupby(keys + ["rule"], as_index=False)[CNT].sum()
    s = d.merge(a, on=keys, how="left")
    s["share_of_sessions_in_group"] = s["n_grp"] / s["N"]
    s["share_direction_known"] = s["n_dir"] / s["n_grp"]
    s["overnight_follows_spike_direction"] = s["ovn_follow"] / s["n_dir"]
    s["overnight_mean_D_in_spike_direction"] = s["ovn_sumD"] / s["n_dir"]
    s["next_session_follows_spike_direction"] = s["nxt_follow"] / s["n_dir"]
    s["next_session_mean_D_in_spike_direction"] = s["nxt_sumD"] / s["n_dir"]
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs need --out")
    assert H.loader_rules_version() == CA.LOADER_RULES, H.loader_rules_version()
    hashes = CA.assert_frozen()
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_volspike/run_part1.py", args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3an-part1"
    run["source"] = "real"
    run["counted"] = False
    run["loader_rules"] = H.loader_rules_version()
    run["loader_rules_v5"] = CA.LOADER_RULES
    run.update(hashes)
    cells = CA.build_cells()
    bnd = CA.boundaries(cells, a.nproc, a.limit)
    tasks, meta = [], []
    for c in cells:
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"row": r, "boundary": int(bnd[c["group"]][0])})
            meta.append((c["group"], r["symbol"]))
    res = C.pool_map(libvs.part1_worker, tasks, nproc=a.nproc)
    rows, hist, tabs_s, errs, t_first, t_last = [], [], [], [], [], []
    for (grp, sym), r in zip(meta, res):
        if "error" in r:
            errs.append({"cell": grp, "symbol": sym, "error": r["error"]})
            continue
        rows += [{"cell": grp, **x} for x in r["rows"]]
        hist += [{"cell": grp, **x} for x in r["hist"]]
        tabs_s.append(r["table"].assign(cell=grp))
        t_first.append(int(r["t"][0]))
        t_last.append(int(r["t"][-1]))
    date_range = "%s .. %s (discovery; part A only: sessions starting before each cell's boundary)" % (dl.epoch_text(min(t_first), True), dl.epoch_text(max(t_last), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1 (not used: descriptive)"
    outputs = []

    def table(df, name):
        p = tabs / ("vs1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    R = pd.DataFrame(rows)
    keys = ["cell", "basis", "window", "group"]
    table(derive(R, keys), "by_cell.csv")
    table(derive(R, keys + ["symbol"]), "by_instrument.csv")
    table(derive(R, keys + ["year"]), "by_cell_year.csv")
    table(derive(R, keys + ["symbol", "year"]), "by_instrument_year.csv")
    Hh = pd.DataFrame(hist)
    table(Hh.groupby(["cell", "basis", "window", "thr", "bars_before_last"], as_index=False)["n"].sum(), "spike_timing_by_bars_before_last_bar_by_cell.csv")
    Hh["hhmm"] = ["%02d:%02d" % (x // 60, x % 60) for x in Hh["tod_min"]]
    table(Hh.groupby(["cell", "symbol", "basis", "window", "thr", "hhmm"], as_index=False)["n"].sum(), "spike_timing_by_clock_time_by_instrument.csv")
    ST = pd.concat(tabs_s, ignore_index=True)
    ST["session_open_hhmm"] = [("%02d:%02d" % (int(x // 3600), int(x % 3600 // 60))) if np.isfinite(x) else "" for x in ST["E"]]
    ST["session_last_bar_hhmm"] = [("%02d:%02d" % (int(x // 3600), int(x % 3600 // 60))) if np.isfinite(x) else "" for x in ST["C"]]
    table(ST, "session_times_by_instrument_year.csv")
    table(pd.DataFrame([{"cell": g, "boundary_epoch": int(b[0]), "boundary_date": str(pd.Timestamp(int(b[0]), unit="s").date()), "rule": b[2]} for g, b in bnd.items()]), "boundaries.csv")
    table(pd.DataFrame(errs, columns=["cell", "symbol", "error"]), "skipped_units.csv")
    runlog.finish_run(run, outputs, "ok" if not errs else "ok_with_skips", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "counted": False, **hashes})
    print("RESULT %s part 1 rows=%d errors=%d" % (run.run_id, len(R), len(errs)))


if __name__ == "__main__":
    main()
