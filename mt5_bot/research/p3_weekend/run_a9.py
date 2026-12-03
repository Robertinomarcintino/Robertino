# -*- coding: utf-8 -*-
"""Run study A9 (four parts, four logged runs) on discovery data. Use at most 2 processes."""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_weekend import a9_part1_gaps, a9_part2_cost, a9_part3_trades, a9_part4_spread  # noqa: E402
from research.p3_weekend import wk_common as W  # noqa: E402

PARTS = {"1": ("P1W", "a9_part1_gaps.py", a9_part1_gaps), "2": ("P2W", "a9_part2_cost.py", a9_part2_cost),
         "3": ("P3W", "a9_part3_trades.py", a9_part3_trades), "4": ("P4W", "a9_part4_spread.py", a9_part4_spread)}


def main(parts="1234"):
    rows = []
    for p in parts:
        study, script, mod = PARTS[p]
        t0 = time.time()
        ctx = W.WCtx(study, "research/p3_weekend/" + script, args=[parts])
        rid = mod.run(ctx)
        rows.append({"part": p, "script": script, "run_id": rid, "data_hash": ctx.dh[:16] if ctx.dh else "",
                     "wall_seconds": round(time.time() - t0, 1), "unit_errors": len(ctx.errors)})
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(W.TABLES / ("run_index_%s.csv" % parts), index=False)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "1234")
