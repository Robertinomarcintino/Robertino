# -*- coding: utf-8 -*-
"""Writes cells_am.txt BEFORE any run: commodity+metal list (of p3_gaps), the harness M15 index cell (as in the s3af list), the soft commodities of the list as their own cell."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
SES = HERE.parent / "p3_sessions" / "cells_af.txt"
SOFTS = ("Cocoa", "Coffee", "Cotton", "LDSugar", "Sugar")
out = []
for line in SES.read_text().splitlines():
    tf, track, group, sym, fn = line.split("\t")
    if group in ("commodity_metal", "index"):
        out.append(line)
    if group == "commodity_metal" and sym in SOFTS:
        out.append("\t".join([tf, "mixed", "soft", sym, fn]))
(HERE / "cells_am.txt").write_text("\n".join(out) + "\n")
print(len(out))
