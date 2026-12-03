# -*- coding: utf-8 -*-
"""Writes tables/universes.csv (instrument list of every universe, BEFORE the first run, never changed afterwards) and tables/d051_moves.csv
(every instrument whose start date D-051 moves). Descriptive: no result is read. Not a counted run."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_portfolio import universe as U  # noqa: E402
from research.p3_m15 import common as M  # noqa: E402


def l2_rows():
    rows, left = U.candidate_rows(["fx_major_minor", "fx_cross", "fx_exotic"])
    keep = []
    for r in rows:
        s = r["symbol"]
        if len(s) == 6 and ("USD" in (s[:3], s[3:])):
            keep.append(r)
        else:
            left.append({"symbol": s, "group": r["group"], "reason": "no USD leg (L2 universe: pairs with USD as one leg)"})
    return keep, left


def universes():
    out = []
    for nm, grp in U.L1_UNIVERSES.items():
        rows, left = U.candidate_rows(grp, extra_exclude=U.ROLL_LEFT_OUT)
        out.append(("L1", nm, "long", "D1", rows, left, None))
    rows, left = l2_rows()
    out.append(("L2", "fx_usd_pairs", "long", "D1", rows, left, None))
    for nm, track in (("share_us_long", "long"), ("share_us_recent", "recent")):
        rows, left = U.candidate_rows(["share_us"], track=track)
        out.append(("L4", nm, track, "D1", rows, left, None))
    for nm, grp in (("fx_major_minor", ["fx_major_minor"]), ("fx_cross", ["fx_cross"]), ("index", ["index"]), ("commodity", ["commodity"]), ("share_us_long", ["share_us"])):
        rows, left = U.candidate_rows(grp, extra_exclude=U.ROLL_LEFT_OUT)
        out.append(("L5", nm, "long", "D1", rows, left, None))
    rows, left = U.candidate_rows(["share_us"], track="recent")
    out.append(("L5", "share_us_recent", "recent", "D1", rows, left, None))
    cells, lo = M.universe()
    for c in cells:
        if c["track"] == "long" and c["group"] == "index":
            rows = [{"symbol": r["symbol"], "file_name": r["file_name"], "group": "index"} for r in c["rows"] if r["symbol"] != "HK50"]
            left = [{"symbol": "HK50", "group": "index", "reason": "left out of L3 (cash open moves against server time; v1.15 s3k / s3o)"}]
            out.append(("L3", "index_m15", "long", "M15", rows, left, M.prep_unit_m15))
    return out


def main():
    allrows, d051 = [], []
    for eff, nm, track, tf, rows, left, prep in universes():
        Un = U.build(nm, rows, left, track=track, tf=tf, prep=prep)
        for u in Un.units:
            allrows.append({"effect": eff, "universe": nm, "tf": tf, "track": track, "symbol": u.symbol, "status": "in",
                            "first_bar": str(pd.Timestamp(int(u.t[0]), unit="s").date()), "n_bars": len(u.t), "reason": ""})
        for s in Un.skipped:
            allrows.append({"effect": eff, "universe": nm, "tf": tf, "track": track, "symbol": s["symbol"], "status": "out", "first_bar": "", "n_bars": 0, "reason": s["reason"]})
        d051 += [{"effect": eff, **x} for x in Un.d051]
        print(eff, nm, "in", len(Un.units), "out", len(Un.skipped), "boundary", Un.boundary_rule, flush=True)
    pd.DataFrame(allrows).to_csv(HERE / "tables" / "universes.csv", index=False)
    pd.DataFrame(d051).to_csv(HERE / "tables" / "d051_moves.csv", index=False)


if __name__ == "__main__":
    main()
