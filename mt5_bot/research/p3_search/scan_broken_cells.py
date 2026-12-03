#!/usr/bin/env python3
"""D-046 effect on the stage-1 cells (tf x track x group as run_stage1.cell_tasks builds them, '-24' copies of a share
already in the cell left out, instruments with fewer than 50 bars or NoHistory dropped). Cells that contain at least
one shortened instrument: instruments before/after the rule, boundary of part A / part B before/after.
Output reports/broken_bars_cells.csv. One process, discovery data only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.p3_search import harness as H  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402

R = MT5 / "reports"


def main():
    bb = pd.read_csv(R / "broken_bars.csv")
    hit = {(r.file_name, r.timeframe) for r in bb[bb["broken_bars"] > 0].itertuples()}
    g = C.universe_table()
    rows = []
    for tf in ("H1", "H4", "D1"):
        for tr, grp, d in C.active_groups(g, tf):
            syms = set(d["symbol"])
            d = d[~d["symbol"].apply(lambda s: s.endswith("-24") and s[:-3] in syms)]
            if not any((fn, tf) in hit for fn in d["file_name"]):
                continue
            toff, ton, short = [], [], []
            for fn in d["file_name"]:
                try:
                    u0 = H.load_unit(fn, tf, broken_bar_rule=False)
                except H.NoHistory:
                    continue
                if len(u0) < 50:
                    continue
                toff.append(u0["time"].to_numpy(np.int64))
                try:
                    u1 = H.load_unit(fn, tf)
                except H.NoHistory:
                    continue
                if len(u1) >= 50:
                    ton.append(u1["time"].to_numpy(np.int64))
                if len(u1) < len(u0):
                    short.append("%s(-%d)" % (fn, len(u0) - len(u1)))
            b0 = H.cell_boundary(tr, toff)
            b1 = H.cell_boundary(tr, ton) if len(ton) else (None, None, None)
            rows.append(dict(tf=tf, track=tr, group=grp, instruments_before=len(toff), instruments_after=len(ton),
                             below_5_after=int(len(ton) < C.MIN_GROUP), shortened=";".join(short),
                             bars_before=int(sum(map(len, toff))), bars_after=int(sum(map(len, ton))),
                             boundary_before=pd.Timestamp(b0[0], unit="s").date(), rule_before=b0[2],
                             share_before=round(b0[1], 5),
                             boundary_after=pd.Timestamp(b1[0], unit="s").date() if b1[0] else "", rule_after=b1[2],
                             share_after=round(b1[1], 5) if b1[1] is not None else "",
                             boundary_changed=int(b1[0] != b0[0])))
    out = pd.DataFrame(rows)
    out.to_csv(R / "broken_bars_cells.csv", index=False)
    print(out.to_string())


if __name__ == "__main__":
    main()
