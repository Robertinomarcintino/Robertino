# -*- coding: utf-8 -*-
"""Writes the instrument / cell lists of addendum 3 (s3af, s3ah, s3ag) BEFORE any run. Lists: cells_af.txt (tf, track, group, symbol, file_name), ib_instruments.txt (all index CFDs with the cash-session
time zone, flags and the decision), gold_unit.txt. Their SHA-256 are recorded in the run records. Not rerun after a result."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_sess_numba")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import pandas as pd  # noqa: E402

from research.p3_m15 import common as M15  # noqa: E402
from research.p3_search import harness as H  # noqa: E402

AF_GROUPS = ("fx_major_minor", "fx_cross", "index")
TZ_US = "America/New_York"
TZ_EU = "Europe/Berlin"
CASH_TZ = {"US30": TZ_US, "US500": TZ_US, "NAS100": TZ_US, "US2000": TZ_US,
           "GER40": TZ_EU, "FRA40": TZ_EU, "EUSTX50": TZ_EU, "SPA35": TZ_EU, "NETH25": TZ_EU, "SWI20": TZ_EU}


def main():
    cells, left = M15.universe()
    lines = []
    for c in cells:
        if c["group"] in AF_GROUPS:
            for r in c["rows"]:
                lines.append("\t".join(["M15", c["track"], c["group"], r["symbol"], r["file_name"]]))
    cm = pd.read_csv(M15.COST_MAP).set_index("symbol")
    syms = [x.strip() for x in (HERE.parent / "p3_gaps" / "m15_commodity_metal_group.txt").read_text().split() if x.strip()]
    cm_lines, cm_left = [], []
    for s in syms:
        try:
            H.load_unit(cm.loc[s, "file_name"], "M15")
            cm_lines.append("\t".join(["M15", "mixed", "commodity_metal", s, cm.loc[s, "file_name"]]))
        except Exception as e:                                      # noqa: BLE001
            cm_left.append("%s: %s" % (s, e))
    lines += cm_lines
    (HERE / "cells_af.txt").write_text("\n".join(lines) + "\n")
    (HERE / "cells_af_left_out.txt").write_text("\n".join(cm_left + ["%s %s %s: %s" % (l["track"], l["group"], l["symbol"], l["reason"]) for l in left if l["group"] in AF_GROUPS]) + "\n")
    # s3ah: all index CFDs of the cost map with their cash session
    keep_idx = {r["symbol"] for c in cells if c["group"] == "index" for r in c["rows"]}
    idx = pd.read_csv(M15.COST_MAP)
    idx = idx[idx["group"] == "index"]
    out = ["symbol\tfile_name\tcash_tz\tcash_session_local\taffordable_M15\tin_harness_M15_index_cell\tincluded\treason"]
    for r in idx.itertuples():
        tz = CASH_TZ.get(r.symbol, "")
        sess = {"": "", TZ_US: "09:30-16:00 New York", TZ_EU: "09:00-17:30 Frankfurt"}[tz]
        if not tz:
            inc, why = 0, "cash session not one of the two named (US 09:30-16:00 NY / European 09:00-17:30 Frankfurt)"
        elif r.symbol in keep_idx:
            inc, why = 1, "M15 history and within the 15% M15 cost rule (member of the harness M15 index cell)"
        else:
            inc, why = 0, "affordable_M15=%s; no M15 history in discovery or outside the cost rule" % r.affordable_M15
        out.append("\t".join([r.symbol, r.file_name, tz, sess, str(r.affordable_M15), str(int(r.symbol in keep_idx)), str(inc), why]))
    (HERE / "ib_instruments.txt").write_text("\n".join(out) + "\n")
    (HERE / "gold_unit.txt").write_text("H1\trecent\tgold\tXAUUSD\t%s\n" % cm.loc["XAUUSD", "file_name"])
    print("cells_af lines:", len(lines))


if __name__ == "__main__":
    main()
