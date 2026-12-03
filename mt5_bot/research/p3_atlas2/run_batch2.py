# -*- coding: utf-8 -*-
"""Batch 2 of the phase-3 atlas: A8 (gaps over breaks) and A5 (cross-market) on DISCOVERY data.

    python research/p3_atlas2/run_batch2.py

One run ID per study (P3-NNNN). Descriptive only: nothing is registered, nothing counts toward N.
Wall time and run IDs are written to tables/run_index.csv."""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas2 import a5_crossmarket, a8_gaps, common2 as C2  # noqa: E402

STUDIES = [("A8", a8_gaps, "a8_gaps.py"), ("A5", a5_crossmarket, "a5_crossmarket.py")]


def main():
    t_all = time.time()
    index, last = [], None
    for name, mod, script in STUDIES:
        t0 = time.time()
        ctx = C2.Ctx2(name, "research/p3_atlas2/" + script, args=sys.argv[1:])
        rid = mod.run(ctx)
        wall = time.time() - t0
        index.append({"study": name, "run_id": rid, "wall_seconds": round(wall, 1), "n_unit_errors": len(ctx.errors),
                      "date_range": ctx.date_range})
        print("%s %s %.1fs errors=%d" % (name, rid, wall, len(ctx.errors)), flush=True)
        last = ctx
    index.append({"study": "TOTAL", "run_id": "", "wall_seconds": round(time.time() - t_all, 1), "n_unit_errors": "",
                  "date_range": ""})
    C.write_table(pd.DataFrame(index), C2.TABLES2 / "run_index.csv", last.footer)
    print("total wall %.1fs" % (time.time() - t_all))


if __name__ == "__main__":
    main()
