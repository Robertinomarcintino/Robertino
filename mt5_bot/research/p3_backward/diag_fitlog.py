# -*- coding: utf-8 -*-
"""s3aa part 2, UNCOUNTED diagnostic (no trades, part B never opened): the fit log of the walk-forward (date, training rows, positives, predictions per fit) of every cell,
model and side, from the same ``part2.walk_forward`` that part 2 used. Checks that it reproduces the number of walk-forward predictions of the part-2 run."""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_bwd_numba")
os.environ.setdefault("OMP_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_backward import cell as Ce  # noqa: E402
from research.p3_backward import part2 as P2  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402


def main():
    prog = Ce.assert_programme()
    loader = Ce.assert_loader()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_backward/diag_fitlog.py", args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT)
    run["study"] = "S3aa-backward-part2-fitlog-uncounted"
    run["source"] = "real"
    run["loader_rules"] = loader
    run["programme_sha256"] = prog
    rows = []
    for tf in Ce.TFS:
        for cd in Ce.cell_defs(tf):
            cell = Ce.prep_cell(cd, 0)
            if not cell["units"]:
                continue
            arrs = Ce.build_arrays(cell)
            bnd, offs, n_inst = cell["boundary"], arrs["feat_by_inst_offsets"], len(cell["units"])
            loc = np.concatenate([np.arange(offs[k + 1] - offs[k]) for k in range(n_inst)])
            pay = {"X": arrs["X"], "lab": arrs["lab"], "reach_t": arrs["reach_t"], "t": arrs["t"], "inst": arrs["inst"], "valid": arrs["valid"], "featok": np.isfinite(arrs["X"]).all(axis=1), "loc": loc}
            A, _guard = Ce.split_guard(pay, arrs["t"], bnd)              # the guard is never frozen or taken here
            fd, rule = P2.fit_dates(int(A["t"].min()), bnd)
            for kind in P2.MODELS:
                for sname, _, code in P2.SIDES:
                    w = P2.walk_forward(A, fd, bnd, kind, code, n_inst)
                    for x in w["log"]:
                        rows.append({"tf": tf, "cell": "%s:%s" % (cd["track"], cd["group"]), "model": kind, "side": sname, "fit_date": str(pd.Timestamp(x["fit_date"], unit="s").date()),
                                     "n_train": x["n_train"], "n_pos": x["n_pos"], "n_pred": x["n_pred"], "converged": x["converged"], "n_pred_total": int(len(w["preds"]))})
            print(tf, cd["group"], "done", flush=True)
    df = pd.DataFrame(rows)
    p = HERE / "tables" / "part2" / "p2_fit_log.csv"
    R3.write_table(df, p, runlog.figure_footer(run.run_id, dh, "part A only") + " | " + loader)
    runlog.finish_run(run, [str(p)], "ok", notes={"counted": False, "diagnostic": True, "wall": time.time()})
    print("RESULT", run.run_id)


if __name__ == "__main__":
    main()
