# -*- coding: utf-8 -*-
"""Instrument lists of s3z (commodity and metal cells of H1 and H4), written before any run. Rule (programme s3z): every instrument of asset class
Commodities (energies, gold, silver, other metals, softs) of the harness universe (track long or recent) that has a history on the timeframe under the
loader's rules (``H.load_unit``, also on D1, which the trend state needs) and spread statistics (cost tables). Only the loader and the cost tables are
asked; no price statistic is computed."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import numpy as np  # noqa: E402

from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402


def build(tf: str):
    g = C.universe_table()
    c = g[(g["asset_class"] == "Commodities") & g["track"].isin(["long", "recent"]) & (g["group"] != "duplicate_contract")]
    st, _ = C.cost_tables()
    keep, left = [], []
    for r in c.itertuples(index=False):
        if r.symbol not in st.tables or not np.isfinite(st.overall.get(r.symbol, np.nan)):
            left.append((r.symbol, "no spread statistics"))
            continue
        try:
            for t_ in (tf, "D1"):
                b = H.load_unit(r.file_name, t_)
                assert len(b) >= 50
        except Exception as e:                                     # noqa: BLE001
            left.append((r.symbol, "%s: %s" % (type(e).__name__, e)))
            continue
        keep.append((r.symbol, r.file_name, r.track, r.sub_class))
    return keep, left


if __name__ == "__main__":
    for tf in ("H1", "H4"):
        keep, left = build(tf)
        (HERE / ("cm_group_%s.txt" % tf)).write_text("".join("%s\t%s\t%s\t%s\n" % k for k in keep))
        print(tf, len(keep), [k[0] for k in keep])
        print("  left out:", left)
