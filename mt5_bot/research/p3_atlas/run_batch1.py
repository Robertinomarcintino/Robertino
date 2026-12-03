# -*- coding: utf-8 -*-
"""Batch 1 of the phase-3 atlas and the yardsticks: A1, A2, A3, A4, A6, A7, Y on DISCOVERY data.

    python research/p3_atlas/run_batch1.py [--no-registry]

One run ID per study (P3-NNNN). Yardstick rows are appended to reports/registry.csv (counts toward N)
unless --no-registry (smoke runs). Wall time and run IDs are written to tables/run_index.csv."""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import (a1_runners, a2_before, a3_regimes, a4_time, a6_cost, a7_losses,  # noqa: E402
                               common as C, registry_rows, y_yardsticks)

STUDIES = [("A1", a1_runners, "a1_runners.py"), ("A2", a2_before, "a2_before.py"),
           ("A3", a3_regimes, "a3_regimes.py"), ("A4", a4_time, "a4_time.py"),
           ("A6", a6_cost, "a6_cost.py"), ("A7", a7_losses, "a7_losses.py"),
           ("Y", y_yardsticks, "y_yardsticks.py")]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    t_all = time.time()
    index = []
    y_ctx = None
    for name, mod, script in STUDIES:
        t0 = time.time()
        ctx = C.Ctx(name, "research/p3_atlas/" + script, args=sys.argv[1:])
        rid = mod.run(ctx)
        wall = time.time() - t0
        index.append({"study": name, "run_id": rid, "wall_seconds": round(wall, 1), "n_unit_errors": len(ctx.errors),
                      "date_range": ctx.date_range})
        print("%s %s %.1fs errors=%d" % (name, rid, wall, len(ctx.errors)), flush=True)
        if name == "Y":
            y_ctx = ctx
    total = time.time() - t_all
    index.append({"study": "TOTAL", "run_id": "", "wall_seconds": round(total, 1), "n_unit_errors": "", "date_range": ""})
    idx = pd.DataFrame(index)
    C.write_table(idx, C.TABLES / "run_index.csv", y_ctx.footer)
    n_reg = 0
    if not a.no_registry:
        ydf = C.read_table(C.TABLES / "y_yardsticks.csv")
        date = time.strftime("%Y-%m-%d", time.gmtime())
        rows = registry_rows.build_rows(ydf, {y: y_yardsticks.definition_text(y) for y in y_yardsticks.DEFS},
                                        y_ctx.run_id, y_ctx.dh, date)
        n_reg = registry_rows.append(rows)
    print("registry rows added: %d; total wall %.1fs" % (n_reg, total))


if __name__ == "__main__":
    main()
