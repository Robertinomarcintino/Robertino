"""Largest losing positions of a Trading 212 CFD export (owner instruction O-020).

Same privacy and data rules as t212_summary.py (run-log I-020): the export stays outside the
repository, no market data is loaded, no money amounts are printed, the side (long / short) of
a position is not shown. Losses are expressed in median wins and as a share of all losses.

Usage: python -I t212_losses.py <export.csv>
"""
import sys

import numpy as np
import pandas as pd


def load(path):
    d = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    c = d[d["Record Type"] == "Closed position"].copy()
    c["res"] = c["Total result (account currency)"].astype(float)
    c["o"] = pd.to_datetime(c["Date opened (UTC)"], utc=True)
    c["cl"] = pd.to_datetime(c["Date closed (UTC)"], utc=True)
    c["hold_d"] = (c.cl - c.o).dt.total_seconds() / 86400
    avg = c["Average price (instrument currency)"].astype(float)
    cp = c["Close price (instrument currency)"].astype(float)
    c["move_pct"] = np.where(c.Direction == "Buy", 1, -1) * (cp - avg) / avg * 100
    c["mkt"] = c.Instrument.str.replace(r"-\d\d[A-Za-z]{3}\d\d$", "", regex=True)
    o = d[d["Record Type"] == "Order"]
    st = set(o[o["Order type"].isin(["STOP LOSS", "TRAILING STOP"])]["Position ID"].dropna())
    c["had_stop"] = c["Position ID"].isin(st)
    return c


def main(path):
    pd.set_option("display.width", 240)
    c = load(path)
    w, l = c[c.res > 0], c[c.res < 0]
    gl, mw = -l.res.sum(), w.res.median()
    print("move in %% of price, winners median / p75 / p90: %.2f %.2f %.2f; losers median / p25 / p10: %.2f %.2f %.2f" % (
        w.move_pct.median(), w.move_pct.quantile(.75), w.move_pct.quantile(.9),
        l.move_pct.median(), l.move_pct.quantile(.25), l.move_pct.quantile(.1)))
    top = l.sort_values("res").head(20).copy()
    top["loss_in_median_wins"] = (-top.res / mw).round(0)
    top["share_of_all_losses_pct"] = (-top.res / gl * 100).round(1)
    top["same_side_positions_overlapping"] = top.apply(
        lambda r: len(c[(c.mkt == r.mkt) & (c.Direction == r.Direction) & (c.o < r.cl) & (c.cl > r.o)]), axis=1)
    print(top[["mkt", "hold_d", "had_stop", "move_pct", "loss_in_median_wins", "share_of_all_losses_pct",
               "same_side_positions_overlapping"]].round(1).to_string(index=False))
    print("share of all losses by market (%):")
    print((-l.groupby("mkt").res.sum().sort_values().head(6) / gl * 100).round(1).to_string())
    print("largest 20 losers by month closed:", top.cl.dt.strftime("%Y-%m").value_counts().sort_index().to_dict())
    for k in (5, 10, 20):
        capped = np.maximum(c.res, -k * mw)
        print("hindsight upper bound, every loss capped at %d median wins: profit factor %.2f" % (
            k, capped[capped > 0].sum() / -capped[capped < 0].sum()))


if __name__ == "__main__":
    main(sys.argv[1])
