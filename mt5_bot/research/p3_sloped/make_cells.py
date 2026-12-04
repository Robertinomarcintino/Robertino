# -*- coding: utf-8 -*-
"""Instrument lists of s3ae, written before any run (SHA-256 in the run record). Universe (addendum 2, 3ae): every cell of the harness on H1, H4 and D1 (research/p3_search2/conv.cell_rows, D-034 copies
dropped there) and the commodity+metal cells of H1 and H4 (the s3z lists cm_group_H1.txt / cm_group_H4.txt, track 'mixed'). Nothing is read from prices here."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402

lines, dropped = [], []
for tf in ("H1", "H4", "D1"):
    for c in V.cell_rows(tf):
        dropped += ["%s\t%s\t%s\t%s\t%s" % (tf, c["track"], c["group"], d["symbol"], d["error"]) for d in c.get("dropped", [])]
        for r in c["rows"]:
            lines.append("\t".join([tf, c["track"], c["group"], r["symbol"], r["file_name"], str(r["sub_class"]), str(r["asset_class"])]))
g = C.universe_table().set_index("symbol")
for tf in ("H1", "H4"):
    for line in (HERE.parent / "p3_trend" / ("cm_group_%s.txt" % tf)).read_text().splitlines():
        sym, fn, track, sub = line.split("\t")
        lines.append("\t".join([tf, "mixed", "commodity_metal", sym, fn, sub, str(g.loc[sym, "asset_class"])]))
(HERE / "cells_list.txt").write_text("\n".join(lines) + "\n")
(HERE / "dropped_list.txt").write_text("\n".join(dropped) + "\n")
cells = {}
for ln in lines:
    f = ln.split("\t")
    cells.setdefault((f[0], f[1], f[2]), 0)
    cells[(f[0], f[1], f[2])] += 1
print(len(lines), "rows,", len(cells), "cells")
for k, v in cells.items():
    print(k, v)
