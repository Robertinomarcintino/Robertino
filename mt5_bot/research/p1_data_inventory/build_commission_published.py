"""Provisional commission table from Pepperstone's PUBLISHED rates (owner instruction O-009).

These are published figures, not measurements on the account (open issue I-002 stays open until the
Strategy Tester bench confirms them). Source: search-engine summaries of pepperstone.com pages
retrieved 2026-12-03 (trading-accounts, costs-and-fees, share-cfds pages). Regional pages are not
fully consistent; whether the demo account is a Razor account is inferred from its raw spreads.

Rates used (round trip = two sides):
  Forex            3.50 USD per standard lot per side  -> 7.00 USD per lot round trip
  US shares, ETFs  0.02 USD per share per side         -> 0.04 USD per share round trip
  UK shares        0.10 % of trade value per side      -> 0.20 % round trip
  German shares    0.10 % per side                     -> 0.20 % round trip
  Australian shares 0.07 % per side                    -> 0.14 % round trip
  Indices, commodities other than metals, forwards, perp CFDs on indices/energies: 0 (published as
  spread-only markets)
  Metals (gold, silver, others), crypto, shares of other countries: NOT SET (not established)

Conversions use the last development-period daily close (on or before 2022-11-30), never later data.

Usage: python build_commission_published.py [--repo ...] [--export mt5bot_export]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402

FX_RT_USD_PER_LOT = 7.00
US_SHARE_RT_USD = 0.04
PCT_RT = {"UK": 0.0020, "Germany": 0.0020, "Australia": 0.0014}


def last_dev_close(repo, export, file_name):
    try:
        df = dl.load_bars(repo, export, "D1", file_name, period="development")
    except Exception:
        return np.nan
    if df is None or len(df) == 0:
        return np.nan
    return float(df["close"].iloc[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/home/user/robertino-mt5-data")
    ap.add_argument("--export", default="mt5bot_export")
    a = ap.parse_args()
    st = pd.read_csv(Path(a.repo) / a.export / "small" / "symbols_static.tsv", sep="\t")
    h = dl.data_hash(a.repo, a.export)
    run = runlog.new_run("P1", script="research/p1_data_inventory/build_commission_published.py",
                         args=sys.argv[1:], data_hash=h, export_name=a.export)
    parts = st["SYMBOL_PATH"].str.split("\\")
    st["l2"], st["l3"] = parts.str[1], parts.str[2]
    files = dict(zip(st["name"], st["file_name"]))
    names = set(st["name"])
    cache = {}

    def close(sym):
        if sym not in cache:
            cache[sym] = last_dev_close(a.repo, a.export, files[sym]) if sym in files else np.nan
        return cache[sym]

    def usd_per(ccy):
        if ccy == "USD":
            return 1.0
        if "USD" + ccy in names:
            r = close("USD" + ccy)
            return 1.0 / r if r and r > 0 else np.nan
        if ccy + "USD" in names:
            return close(ccy + "USD")
        return np.nan

    rows = []
    for r in st.itertuples(index=False):
        sym, l2, l3 = r.name, r.l2, r.l3
        point, contract = float(r.SYMBOL_POINT), float(r.SYMBOL_TRADE_CONTRACT_SIZE)
        pts, basis = np.nan, "not set"
        if l2 == "Forex":
            conv = usd_per(r.SYMBOL_CURRENCY_PROFIT)
            if point > 0 and contract > 0 and conv and conv > 0:
                pts = FX_RT_USD_PER_LOT / (contract * point * conv)
                basis = "published: 3.50 USD per lot per side"
            else:
                basis = "not set: no conversion rate in development data"
        elif l2 in ("Stocks", "ETFs") or (l2 == "Perp CFDs" and l3 == "Stocks"):
            country = "USA" if (l2 != "Stocks" or sym.split("-")[0].endswith(".US")) else l3
            if l2 == "Stocks":
                country = l3
            if country == "USA" or l2 == "ETFs" or (l2 == "Perp CFDs" and sym.split("-")[0].endswith(".US")):
                if point > 0:
                    pts = US_SHARE_RT_USD / point
                    basis = "published: 0.02 USD per share per side"
            elif country in PCT_RT:
                px = close(sym)
                if point > 0 and px and px > 0:
                    pts = PCT_RT[country] * px / point
                    basis = "published: %.2f%% per side, at last development close" % (PCT_RT[country] * 50)
                else:
                    basis = "not set: no development price"
            else:
                basis = "not set: rate for this market not established"
        elif l2 in ("Indices", "Forwards") or (l2 == "Commodities" and l3 in ("Energies", "Softs")) or (
                l2 == "Perp CFDs" and l3 in ("Indices", "Energies")):
            pts, basis = 0.0, "published: spread-only market"
        rows.append({"symbol": sym, "round_trip_commission_points": pts, "asset_class": l2,
                     "sub_class": l3, "basis": basis})
    out = pd.DataFrame(rows)
    p = HERE / "commission_published.csv"
    out.to_csv(p, index=False)
    runlog.finish_run(run, outputs=[p], notes="published rates, not measured (I-002 open)")
    print("run", run["run_id"], "data hash", h[:16])
    print(out.groupby(["asset_class", "basis"]).size().to_string())
    print(out[out.symbol.isin(["EURUSD", "USDJPY", "GBPJPY", "EURGBP", "AAPL.US", "BARC.GB", "SAPd.DE", "BHP.AU",
                               "GER40", "XAUUSD", "BTCUSD"])].to_string(index=False))


if __name__ == "__main__":
    main()
