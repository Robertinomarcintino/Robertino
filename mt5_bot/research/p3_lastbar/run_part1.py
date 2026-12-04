# -*- coding: utf-8 -*-
"""s3ap part 1 (descriptive, part A only, NOT counted). One logged run.   python research/p3_lastbar/run_part1.py [--nproc 2] [--out DIR] [--limit N]"""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_lastbar_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_lastbar import common_lb as CA  # noqa: E402
from research.p3_lastbar import libl, lb  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

LIMIT_MB = 5.0
CNT = ["n_dir", "gap_follow", "gap_sumD", "open_follow", "open_sumD", "open2_follow", "open2_sumD"]


def derive(R: pd.DataFrame, keys: list) -> pd.DataFrame:
    """keys without class and side. N and n_grp from side 'both'; direction figures per side."""
    k = keys + ["class"]
    a = R[R["side"] == "both"].groupby(k, as_index=False)[["N", "n_grp"]].sum()
    d = R.groupby(k + ["side"], as_index=False)[CNT].sum()
    s = d.merge(a, on=k, how="left")
    s["share_of_sessions_in_class"] = s["n_grp"] / s["N"]
    for p in ("gap", "open", "open2"):
        s[p + "_follows_LAST_direction"] = s[p + "_follow"] / s["n_dir"]
        s[p + "_mean_D_in_LAST_direction"] = s[p + "_sumD"] / s["n_dir"]
    s["open_minus_open2_mean_D"] = s["open_sumD"] / s["n_dir"] - s["open2_sumD"] / s["n_dir"]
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
    run = runlog.new_run("P3", script="research/p3_lastbar/run_part1.py", args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3ap-part1"
    run["source"] = "real"
    run["counted"] = False
    run["loader_rules"] = H.loader_rules_version()
    run["loader_rules_v5"] = CA.LOADER_RULES
    run.update(hashes)
    cells = [c for c in CA.build_cells() if c["group"] != "cocoa"]
    bnd = CA.boundaries(cells, a.nproc, a.limit)
    tasks, meta = [], []
    for c in cells:
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"row": r, "boundary": int(bnd[c["group"]][0])})
            meta.append((c["group"], r["symbol"]))
    res = C.pool_map(libl.part1_worker, tasks, nproc=a.nproc)
    rows, rat, tabs_s, errs, t_first, t_last = [], [], [], [], [], []
    for (grp, sym), r in zip(meta, res):
        if "error" in r:
            errs.append({"cell": grp, "symbol": sym, "error": r["error"]})
            continue
        rows += [{"cell": grp, **x} for x in r["rows"]]
        rat += [{"cell": grp, **x} for x in r["rat"]]
        tabs_s.append(r["table"].assign(cell=grp))
        t_first.append(int(r["t"][0]))
        t_last.append(int(r["t"][-1]))
    date_range = "%s .. %s (discovery; part A only: sessions starting before each cell's boundary)" % (dl.epoch_text(min(t_first), True), dl.epoch_text(max(t_last), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1 (not used: descriptive)"
    outputs = []

    def table(df, name):
        p = tabs / ("lb1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    R = pd.DataFrame(rows)
    keys = ["cell"]
    table(derive(R, keys), "by_cell.csv")
    table(derive(R, keys + ["symbol"]), "by_instrument.csv")
    table(derive(R, keys + ["year"]), "by_cell_year.csv")
    table(derive(R, keys + ["symbol", "year"]), "by_instrument_year.csv")
    RT = pd.DataFrame(rat)
    for kk, nm in ((["cell"], "volume_of_last_bar_vs_rest_by_cell.csv"), (["cell", "symbol"], "volume_of_last_bar_vs_rest_by_instrument.csv"), (["cell", "year"], "volume_of_last_bar_vs_rest_by_cell_year.csv")):
        g = RT.groupby(kk, as_index=False)[["n", "sum_ratio", "sum_rv", "n_rv"]].sum()
        g["mean_ratio_last_bar_to_median_of_rest"] = g["sum_ratio"] / g["n"]
        g["mean_rv"] = g["sum_rv"] / g["n_rv"]
        table(g, nm)
    table(RT, "volume_of_last_bar_vs_rest_by_instrument_year_with_median.csv")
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
