#!/usr/bin/env python3
"""Phase 1 cache: real bars from the zips -> one columnar store per archive.

For each archive writes <cache>/bars/<archive stem>/{ts,o,h,l,c,v}.npy (all
series concatenated, float64 / int64 ns) and index.parquet (symbol, asset
class, start, end offsets). Bars are copied as-is: no filling, no adjustment,
no reordering. Series excluded in the inventory (unparseable, synthetic,
bond / money-market path) and series with non-positive prices are skipped and
counted. Timestamps are Stooq's local clock, kept naive.

Usage: build_cache.py <cache_dir> <inventory.parquet> [--jobs N]
"""
import argparse
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

COLS = ["ticker", "per", "date", "time", "open", "high", "low", "close", "vol", "openint"]


def load_batch(zip_path, members):
    out = []
    with zipfile.ZipFile(zip_path) as z:
        for m in members:
            df = pd.read_csv(io.BytesIO(z.read(m)), header=0, names=COLS,
                             dtype={"date": str, "time": str})
            ts = pd.to_datetime(df["date"] + df["time"].str.zfill(6), format="%Y%m%d%H%M%S")
            out.append((m, ts.to_numpy("datetime64[ns]").astype("int64"),
                        df[["open", "high", "low", "close", "vol"]].to_numpy(float)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cache_dir")
    ap.add_argument("inventory")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    cache = Path(a.cache_dir)
    inv = pd.read_parquet(a.inventory)
    keep = inv[(inv.status == "ok") & (inv.exclude_reason == "") & (inv.nonpos_price == 0)]
    print(f"inventory rows {len(inv)}, cached {len(keep)}, skipped {len(inv) - len(keep)}")
    for archive, g in keep.groupby("archive"):
        members = g.member.tolist()
        batches = [members[i:i + 300] for i in range(0, len(members), 300)]
        res = Parallel(n_jobs=a.jobs)(delayed(load_batch)(str(cache / archive), b) for b in batches)
        flat = [x for r in res for x in r]
        n = np.array([len(x[1]) for x in flat])
        end = np.cumsum(n)
        out = cache / "bars" / Path(archive).stem
        out.mkdir(parents=True, exist_ok=True)
        np.save(out / "ts.npy", np.concatenate([x[1] for x in flat]))
        px = np.concatenate([x[2] for x in flat])
        for i, k in enumerate("ohlcv"):
            np.save(out / f"{k}.npy", np.ascontiguousarray(px[:, i]))
        idx = g.set_index("member").loc[[x[0] for x in flat]].reset_index()[
            ["member", "symbol", "freq", "region", "asset_class", "min_tick_obs", "archive_sha256"]]
        idx["start"], idx["end"] = end - n, end
        idx.to_parquet(out / "index.parquet", index=False)
        assert (n == g.set_index("member").loc[idx.member, "bars"].to_numpy()).all(), "bar count != inventory"
        print(f"{archive}: {len(idx)} series, {int(end[-1]):,} bars")
        del res, flat, px


if __name__ == "__main__":
    main()
