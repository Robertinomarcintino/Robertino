# -*- coding: utf-8 -*-
"""Writes probe_builtins_1.pine, _2.pine, _3.pine and probe_builtins_ha.pine from probe_spec.py (our own Pine v5 code, no third-party text).

    python -m research.p3_videoset_d.gen_probes            # rewrites the files next to this module
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import probe_spec as S

HERE = Path(__file__).resolve().parent
MAX_PLOTS = 64
FILES = {1: "probe_builtins_1.pine", 2: "probe_builtins_2.pine", 3: "probe_builtins_3.pine", 4: "probe_builtins_ha.pine"}


def render(file_no: int) -> str:
    probes = [p for p in S.PROBES if p["file"] == file_no]
    keys = [k for k, _ in S.BASE] + [p["key"] for p in probes]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate plot key in file %d" % file_no)
    if len(keys) > MAX_PLOTS:
        raise ValueError("file %d has %d plots (limit %d)" % (file_no, len(keys), MAX_PLOTS))
    for k in keys:
        if len(k) > 12:
            raise ValueError("plot key too long: " + k)
    L = ["//@version=5",
         "// Probe %d of the built-in check (own code, repository file). Plots the bar data and built-ins with the parameter values the 22 held scripts use." % file_no,
         "// Run on any symbol / bar size; ask the platform for at least 900 bars so that the window starts at the first calculated bar.",
         'indicator("probe builtins %s", overlay = false, calc_bars_count = 900)' % ("ha" if file_no == 4 else str(file_no)),
         ""]
    if file_no != 4:
        L += S.PREAMBLE.split("\n")
        used = {S.NEEDS[v] for p in probes for v in S.NEEDS if v in p["pine"]}
        for u in sorted(used):
            L += S.PINE_EXTRA[u].split("\n")
        L.append("")
    for k, expr in S.BASE:
        L.append('plot(%s, title = "%s")' % (expr, k))
    for p in probes:
        L.append('plot(%s, title = "%s")' % (p["pine"], p["key"]))
    return "\n".join(L) + "\n"


def main(outdir: Path = HERE) -> dict:
    counts = {}
    for no, name in FILES.items():
        txt = render(no)
        (Path(outdir) / name).write_text(txt, encoding="utf-8")
        counts[name] = txt.count("\nplot(")
    return counts


if __name__ == "__main__":
    print(main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE))
