# -*- coding: utf-8 -*-
"""True order inside D1 bars (descriptive, nothing counted, no registry rows). One logged run.

On D1 gap days where the FADE target (close[t-1]) and the 1 A stop were both inside the D1 bar, the H1 bars of the server day say which came first. Uses the
instruments of the H1 long:index cell, the D1 gaps of eligible years, and only bars before that H1 cell's A/B boundary (D1 index part A ends before H1 data starts,
so the order cannot be read there; these days lie in the D1 index part B in time, but no result of a rule is read: only target-first / stop-first). No spread."""
import argparse
import hashlib
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_gaps_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_gaps import gapmap as GM  # noqa: E402
from research.p3_gaps.run_gapmap import ELIG, LOADER_RULES  # noqa: E402
from research.p3_gaps.run_gaprules import true_order_worker  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_gaps/run_trueorder.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args(argv)
    assert a.out or H.loader_rules_version() == LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    elig_sha = hashlib.sha256(ELIG.read_bytes()).hexdigest()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT,
                         runs_root=str(out / "runs") if a.out else None)
    run["study"] = "S3t-true-order"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["d1_open_equals_prev_close_sha256"] = elig_sha
    cell = [c for c in V.cell_rows("H1") if c["group"] == "index" and c["track"] == "long"][0]
    times = C.pool_map(GM.times_worker, [{"tf": "H1", "row": r} for r in cell["rows"]], nproc=a.nproc)
    bnd = int(H.cell_boundary("long", [t["t"] for t in times if "t" in t])[0])
    res = C.pool_map(true_order_worker, [{"row": r, "boundary": bnd, "elig_path": str(ELIG)} for r in cell["rows"]], nproc=a.nproc)
    errs = [r["error"] for r in res if "error" in r]
    df = pd.concat([r["df"] for r in res if "df" in r and len(r["df"])], ignore_index=True) if any("df" in r and len(r["df"]) for r in res) else pd.DataFrame(columns=["symbol", "t", "band", "first"])
    footer = runlog.figure_footer(run.run_id, dh, "H1 long:index part A, before %s" % pd.Timestamp(bnd, unit="s").date()) + " | " + H.loader_rules_version()
    outputs = []
    for name, d in (("to_by_band.csv", df.groupby(["band", "first"]).size().rename("n").reset_index() if len(df) else df),
                    ("to_all.csv", df.groupby("first").size().rename("n").reset_index() if len(df) else df),
                    ("to_by_symbol.csv", df.groupby(["symbol", "first"]).size().rename("n").reset_index() if len(df) else df),
                    ("to_errors.csv", pd.DataFrame({"error": errs}))):
        R3.write_table(d, tabs / ("gr_" + name), footer)
        outputs.append(str(tabs / ("gr_" + name)))
    runlog.finish_run(run, outputs, "ok" if not errs else "ok_with_skips", notes={"boundary_epoch": bnd, "n_ambiguous_days": int(len(df)), "registry": None,
                                                                              "loader_rules": H.loader_rules_version(), "eligibility_sha256": elig_sha})
    print("RESULT %s days=%d boundary=%d" % (run.run_id, len(df), bnd))


if __name__ == "__main__":
    main()
