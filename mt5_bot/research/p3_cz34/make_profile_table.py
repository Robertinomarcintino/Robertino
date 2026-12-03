# -*- coding: utf-8 -*-
"""Writes tables/profile_table.csv: the market profile of every instrument of every harness cell of M15, H1, H4 and D1, BEFORE the first run (decision c1).
Run scripts assert that the table exists and that each unit's profile equals its row. Not a counted run; no market data is read beyond the instrument lists."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_cz34 import profiles as PF  # noqa: E402
from research.p3_m15 import common as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402


def all_cells():
    out = [("M15", c) for c in M.universe()[0]]
    for tf in ("H1", "H4", "D1"):
        out += [(tf, c) for c in V.cell_rows(tf)]
    return out


def main():
    rows, seen = [], {}
    for tf, c in all_cells():
        for r in c["rows"]:
            name, how = PF.profile_of(r["symbol"], c["group"])
            rows.append({"symbol": r["symbol"], "group": c["group"], "profile": name, "how": how, "zone_mult": PF.PROFILES[name][0], "ema_mult": PF.PROFILES[name][1],
                         "stop_mult": PF.PROFILES[name][2], "tf": tf, "track": c["track"]})
            seen.setdefault(r["symbol"], name)
    df = pd.DataFrame(rows)
    assert df.groupby("symbol")["profile"].nunique().max() == 1
    u = df.drop_duplicates("symbol").sort_values("symbol")
    out = HERE / "tables" / "profile_table.csv"
    out.parent.mkdir(exist_ok=True)
    u[["symbol", "group", "profile", "how", "zone_mult", "ema_mult", "stop_mult"]].to_csv(out, index=False, lineterminator="\n")
    print(len(u), "instruments;", u["profile"].value_counts().to_dict(), "by how:", u["how"].value_counts().to_dict())


if __name__ == "__main__":
    main()
