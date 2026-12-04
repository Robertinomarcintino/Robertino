# -*- coding: utf-8 -*-
"""Instrument list of s3ac, written before any run (SHA-256 in the run record). Universe (programme addendum 1, 3ac): the index cell of the harness on H1 and the commodity+metal cell on H1 with the
boundary as in s3z. The index rows are the harness's own cell rows (research/p3_search2/conv.cell_rows); the commodity+metal rows are the s3z list cm_group_H1.txt (rule written in
research/p3_trend/make_lists.py). Nothing is read from prices here."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402

lines = []
for c in V.cell_rows("H1"):
    if c["group"] == "index":
        for r in c["rows"]:
            lines.append("index\t%s\t%s\t%s\t%s\t%s" % (r["symbol"], r["file_name"], r["track"], r["sub_class"], r["asset_class"]))
g = C.universe_table().set_index("symbol")
for line in (HERE.parent / "p3_trend" / "cm_group_H1.txt").read_text().splitlines():
    sym, fn, track, sub = line.split("\t")
    lines.append("commodity_metal\t%s\t%s\t%s\t%s\t%s" % (sym, fn, "mixed", sub, g.loc[sym, "asset_class"]))
(HERE / "universe_H1.txt").write_text("\n".join(lines) + "\n")
print(len(lines), "instruments")
