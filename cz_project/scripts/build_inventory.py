#!/usr/bin/env python3
"""Phase 0 inventory: one row per series file inside the Stooq zip archives.

Reads members directly from the zips (no extraction). Computes identity,
coverage and quality statistics only -- no returns-based or strategy-based
statistic is computed here, so nothing in the inventory can leak performance
into PREREG.md.

Usage: build_inventory.py <cache_dir> <out_dir> [--jobs N]
Outputs: inventory.parquet, inventory_summary.md, inventory_exclusions.csv
"""
import argparse
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

COLS = ["ticker", "per", "date", "time", "open", "high", "low", "close", "vol", "openint"]
# Path-based technical exclusions (PREREG section 3). Matched on lower-case path parts.
BOND_MM_PATH_TOKENS = ("bond", "money market", "treasury")
JUMP_LOG = 0.40          # |log close/close| above this = split/adjustment candidate
GAP_DAYS = {"5": 5, "60": 5, "D": 10}   # calendar-day gap counted as a data gap


def classify(path: str):
    parts = [p.lower() for p in path.split("/")]
    freq = next((p for p in parts if p in ("5 min", "hourly", "daily")), "unknown")
    idx = parts.index(freq) if freq in parts else 0
    region = parts[idx + 1] if len(parts) > idx + 2 else ""
    asset_class = parts[idx + 2] if len(parts) > idx + 3 else region
    return freq, region, asset_class


def inspect(zip_path: str, member: str) -> dict:
    freq, region, asset_class = classify(member)
    symbol = Path(member).stem.lower()
    row = dict(archive=Path(zip_path).name, member=member, symbol=symbol, freq=freq,
               region=region, asset_class=asset_class, status="ok", exclude_reason="")
    try:
        with zipfile.ZipFile(zip_path) as z:
            raw = z.read(member)
        if not raw.strip():
            raise ValueError("empty file")
        df = pd.read_csv(io.BytesIO(raw), header=0, names=COLS,
                         dtype={"ticker": str, "per": str, "date": str, "time": str})
        ts = pd.to_datetime(df["date"] + df["time"].str.zfill(6), format="%Y%m%d%H%M%S")
        px = df[["open", "high", "low", "close"]].to_numpy(dtype=float)
        if len(df) == 0 or np.isnan(px).any():
            raise ValueError("no rows or non-numeric prices")
    except Exception as e:  # unparseable -> logged technical exclusion
        row.update(status="unparseable", exclude_reason=f"unparseable: {type(e).__name__}: {e}"[:200])
        return row

    o, h, l, c = px.T
    v = df["vol"].to_numpy(dtype=float)
    dt = ts.diff().dt.total_seconds().to_numpy()[1:]
    per = str(df["per"].iloc[0])
    logret = np.abs(np.diff(np.log(np.where(c > 0, c, np.nan))))
    hours = ts.dt.hour.to_numpy()
    diffs = np.diff(np.unique(np.round(px.ravel(), 10)))
    row.update(
        per=per, first_ts=ts.iloc[0], last_ts=ts.iloc[-1], bars=len(df),
        span_days=(ts.iloc[-1] - ts.iloc[0]).days,
        dup_ts=int(ts.duplicated().sum()),
        non_monotonic=int((dt <= 0).sum()),
        nonpos_price=int((px <= 0).any(axis=1).sum()),
        ohlc_inconsistent=int(((h < np.maximum(o, c)) | (l > np.minimum(o, c)) | (h < l)).sum()),
        zero_vol=int((v == 0).sum()), zero_vol_share=float((v == 0).mean()),
        flat_bars=int((h == l).sum()),
        jump_candidates=int(np.nansum(logret > JUMP_LOG)),
        gaps=int((dt > GAP_DAYS.get(per, 10) * 86400).sum()),
        max_gap_days=float(np.max(dt) / 86400) if len(dt) else 0.0,
        median_step_s=float(np.median(dt)) if len(dt) else np.nan,
        hour_min=int(hours.min()), hour_max=int(hours.max()),
        minute_set=",".join(map(str, sorted(set(ts.dt.minute.unique()))[:12])),
        min_tick_obs=float(diffs.min()) if len(diffs) else np.nan,
        last_close=float(c[-1]),
    )
    if symbol.startswith("^_"):
        row["exclude_reason"] = "synthetic index (^_)"
    elif any(t in member.lower() for t in BOND_MM_PATH_TOKENS):
        row["exclude_reason"] = "bond / money-market (path)"
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cache_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    cache, out = Path(a.cache_dir), Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    hashes = json.loads((cache / "archives.json").read_text())

    tasks, skipped = [], []
    for zp in sorted(cache.glob("*.zip")):
        with zipfile.ZipFile(zp) as z:
            for info in z.infolist():
                if info.is_dir() or info.filename.startswith("__MACOSX/") or info.filename.endswith(".DS_Store"):
                    continue  # macOS zip metadata, not series files
                (tasks if info.filename.lower().endswith(".txt") else skipped).append((str(zp), info.filename))
    rows = Parallel(n_jobs=a.jobs, batch_size=200, verbose=1)(delayed(inspect)(z, m) for z, m in tasks)
    inv = pd.DataFrame(rows)
    inv["archive_sha256"] = inv["archive"].map(lambda n: hashes[n]["sha256"])
    inv.to_parquet(out / "inventory.parquet", index=False)
    inv[inv["exclude_reason"] != ""][["archive", "member", "symbol", "exclude_reason"]].to_csv(
        out / "inventory_exclusions.csv", index=False)

    ok = inv[inv["status"] == "ok"]
    md = ["# Inventory summary", "",
          "Data hash (sha256 per archive):", ""]
    md += [f"- `{n}`: `{h['sha256']}` ({h['bytes']:,} bytes)" for n, h in sorted(hashes.items())]
    md += ["", f"Series files: {len(inv):,}; parsed: {len(ok):,}; unparseable: {(inv.status != 'ok').sum():,}; "
               f"non-.txt members skipped: {len(skipped):,}", "",
           "## Counts by archive / frequency / region / asset class", "",
           ok.groupby(["archive", "freq", "region", "asset_class"]).agg(
               series=("symbol", "size"), bars=("bars", "sum"), first=("first_ts", "min"),
               last=("last_ts", "max"), median_span_days=("span_days", "median")).to_markdown(), "",
           "## Exclusions (technical only)", "",
           inv[inv["exclude_reason"] != ""].assign(
               reason=lambda d: d.exclude_reason.str.split(":").str[0]).groupby(
               ["archive", "reason"]).size().rename("series").to_markdown(), "",
           "## Quality totals by archive / frequency", "",
           ok.groupby(["archive", "freq"])[["dup_ts", "non_monotonic", "nonpos_price", "ohlc_inconsistent",
                                            "zero_vol", "flat_bars", "jump_candidates", "gaps"]].sum().to_markdown(), "",
           "## Series with any zero-volume bars / entirely zero volume", "",
           ok.groupby(["archive", "freq"]).agg(any_zero=("zero_vol", lambda s: int((s > 0).sum())),
                                              all_zero=("zero_vol_share", lambda s: int((s == 1).sum()))).to_markdown(), "",
           "## Session clock (timezone evidence): hour range by archive / asset class", "",
           ok.groupby(["archive", "asset_class"]).agg(hour_min=("hour_min", "min"), hour_max=("hour_max", "max"),
                                                     median_step_s=("median_step_s", "median")).to_markdown(), "",
           "## History span distribution (days) by archive / frequency", "",
           ok.groupby(["archive", "freq"])["span_days"].describe(percentiles=[.1, .25, .5, .75, .9]).round(0).to_markdown()]
    (out / "inventory_summary.md").write_text("\n".join(md) + "\n")
    print(f"rows={len(inv)} ok={len(ok)} -> {out}")


if __name__ == "__main__":
    main()
