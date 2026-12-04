# -*- coding: utf-8 -*-
"""s3am part 1 (descriptive, part A only, NOT counted). One logged run.   python research/p3_openclose/run_part1.py [--nproc 2] [--out DIR] [--limit N]"""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_openclose_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_openclose import common_am as CA  # noqa: E402
from research.p3_openclose import libam  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

LIMIT_MB = 5.0
BASE = ["N", "opU", "opD", "opN", "clU", "clD", "clN", "pairs", "pair_opU", "pair_opD", "pair_clU", "pair_clD", "pair_same"]
GRP = ["all", "agree", "disagree", "all3"]


def derive(g: pd.DataFrame, keys: list) -> pd.DataFrame:
    cols = BASE + sum([["n_" + x, "follow_" + x, "sumD_" + x] for x in GRP], [])
    s = g.groupby(keys, as_index=False)[cols].sum()
    s["share_op_up"], s["share_op_down"] = s["opU"] / s["N"], s["opD"] / s["N"]
    s["share_cl_up"], s["share_cl_down"] = s["clU"] / s["N"], s["clD"] / s["N"]
    p = s["pairs"]
    s["op_eq_cl_observed"] = s["pair_same"] / p
    s["op_eq_cl_expected_independent"] = (s["pair_opU"] * s["pair_clU"] + s["pair_opD"] * s["pair_clD"]) / (p * p)
    for x in GRP:
        s["rest_follows_op_" + x] = s["follow_" + x] / s["n_" + x]
        s["mean_rest_D_in_op_dir_" + x] = s["sumD_" + x] / s["n_" + x]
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
    run = runlog.new_run("P3", script="research/p3_openclose/run_part1.py", args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3am-part1"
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
    res = C.pool_map(libam.part1_worker, tasks, nproc=a.nproc)
    rows, tabs_s, errs, t_first, t_last = [], [], [], [], []
    for (grp, sym), r in zip(meta, res):
        if "error" in r:
            errs.append({"cell": grp, "symbol": sym, "error": r["error"]})
            continue
        for x in r["rows"]:
            rows.append({"cell": grp, **x})
        tabs_s.append(r["table"].assign(cell=grp))
        t_first.append(int(r["t"][0]))
        t_last.append(int(r["t"][-1]))
    date_range = "%s .. %s (discovery; part A only: sessions starting before each cell's boundary)" % (dl.epoch_text(min(t_first), True), dl.epoch_text(max(t_last), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1 (not used: descriptive)"
    outputs = []

    def table(df, name):
        p = tabs / ("am1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    R = pd.DataFrame(rows)
    keys = ["cell", "k", "mode"]
    table(derive(R, keys), "by_cell_k.csv")
    table(derive(R, keys + ["symbol"]), "by_instrument_k.csv")
    table(derive(R, keys + ["year"]), "by_cell_year_k.csv")
    table(derive(R, keys + ["symbol", "year"]), "by_instrument_year_k.csv")
    ST = pd.concat(tabs_s, ignore_index=True)
    ST = ST.rename(columns={"E": "session_open_server_seconds", "C": "session_close_last_bar_server_seconds"})
    ST["session_open_hhmm"] = [("%02d:%02d" % (int(x // 3600), int(x % 3600 // 60))) if np.isfinite(x) else "" for x in ST["session_open_server_seconds"]]
    ST["session_last_bar_hhmm"] = [("%02d:%02d" % (int(x // 3600), int(x % 3600 // 60))) if np.isfinite(x) else "" for x in ST["session_close_last_bar_server_seconds"]]
    table(ST, "session_times_by_instrument_year.csv")
    # share of days used, part A: sessions used / weekdays with bars, from the counts (N of k=1 normal)
    k1 = R[(R["k"] == 1) & (R["mode"] == "normal")].groupby(["cell", "symbol", "year"], as_index=False)["N"].sum().rename(columns={"N": "part_A_sessions_used_in_k1_table"})
    sw = ST[["cell", "symbol", "year", "weekdays_with_bars", "has_break"]]
    k1 = sw.merge(k1, on=["cell", "symbol", "year"], how="left").fillna({"part_A_sessions_used_in_k1_table": 0})
    k1["share_of_weekdays_used"] = k1["part_A_sessions_used_in_k1_table"] / k1["weekdays_with_bars"]
    table(k1, "share_of_days_used.csv")
    table(pd.DataFrame([{"cell": g, "boundary_epoch": int(b[0]), "boundary_date": str(pd.Timestamp(int(b[0]), unit="s").date()), "rule": b[2]} for g, b in bnd.items()]), "boundaries.csv")
    table(pd.DataFrame(errs, columns=["cell", "symbol", "error"]), "skipped_units.csv")
    runlog.finish_run(run, outputs, "ok" if not errs else "ok_with_skips", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "counted": False, **hashes})
    print("RESULT %s part 1 sessions-rows=%d errors=%d" % (run.run_id, len(R), len(errs)))


if __name__ == "__main__":
    main()
