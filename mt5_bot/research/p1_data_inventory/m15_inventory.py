#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M15 upload check (tasks 1-3, 5): integrity against the manifest, sealed check, inventory, history start.

    python research/p1_data_inventory/m15_inventory.py [--repo /home/user/robertino-mt5-data]

One process, one file at a time. Sealed check comes first for every file; if any bar is at or after
2025-12-01 00:00 the script writes only the file names and counts and stops without computing anything else.
Price-derived and volume/spread statistics use bars before 2022-12-01 only (development period); time-only
statistics (counts, gaps, 900 s share, history start) use every pre-sealed bar.
Outputs: reports/inventory_m15.csv, reports/inventory_m15_by_year.csv, reports/integrity_m15.csv (+ stdout summary).
"""
import argparse
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402

SEALED_FROM = 1764547200
DEV_END = 1669852800      # 2022-12-01
REPORTS = MT5 / "reports"


def ts(t):
    return pd.Timestamp(int(t), unit="s").strftime("%Y-%m-%d %H:%M:%S")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/home/user/robertino-mt5-data")
    a = ap.parse_args()
    base = Path(a.repo) / "mt5bot_export"
    man = pd.read_csv(base / "manifest_sha256.tsv", sep="\t", dtype=str)
    man_sha = hashlib.sha256((base / "manifest_sha256.tsv").read_bytes()).hexdigest()
    old = subprocess.run(["git", "-C", a.repo, "show", "6b2db4b:mt5bot_export/manifest_sha256.tsv"],
                         capture_output=True, check=True).stdout
    print("manifest new sha256", man_sha, "entries", len(man))
    print("manifest old (6b2db4b) sha256", hashlib.sha256(old).hexdigest(), "identical bytes:", old == (base / "manifest_sha256.tsv").read_bytes())
    mm = man[man["path"].str.startswith("3_keep_local/bars/M15/")].copy()
    mm["name"] = mm["path"].str.slice(len("3_keep_local/bars/M15/"), -len(".bars"))
    mrow = {r.name: (int(r.bytes), r.sha256) for r in mm.itertuples()}
    files = sorted((base / "local" / "bars" / "M15").glob("*.bars.gz"))
    print("M15 files", len(files), "manifest M15 entries", len(mrow))

    inv_rows, year_rows, integ = [], [], []
    sealed_hits = []
    parsed = {}
    # pass 1: integrity + sealed check (times kept only for the hit report)
    for p in files:
        name = p.name[:-len(".bars.gz")]
        size, sha = dl.file_digest(p)
        exp = mrow.get(name)
        ok = exp is not None and exp == (size, sha)
        err = ""
        try:
            st = dl.read_structure(p, enforce_seal=False)         # times and meta only, no prices
            n_sealed = int(np.count_nonzero(st["time"] >= SEALED_FROM))
            last = int(st["time"][-1])
        except ValueError as e:
            st, n_sealed, last, err = None, 0, -1, str(e)[:120]
        integ.append(dict(file_name=name, bytes=size, sha256=sha, manifest_bytes=exp[0] if exp else "",
                          manifest_sha256=exp[1] if exp else "", match=int(ok), decode_error=err,
                          n_bars_at_or_after_seal=n_sealed, last_time=ts(last) if last >= 0 else ""))
        if n_sealed:
            sealed_hits.append((name, n_sealed))
        del st
    pd.DataFrame(integ).to_csv(REPORTS / "integrity_m15.csv", index=False)
    print("integrity: match %d / %d; not in manifest: %s" % (sum(r["match"] for r in integ), len(integ),
          [r["file_name"] for r in integ if r["manifest_sha256"] == ""]))
    print("manifest M15 names without file:", sorted(set(mrow) - {r["file_name"] for r in integ}))
    print("decode errors:", [(r["file_name"], r["decode_error"]) for r in integ if r["decode_error"]])
    if sealed_hits:
        print("SEALED DATA PRESENT. STOP. files and counts only:")
        for n, c in sealed_hits:
            print(" ", n, c)
        sys.exit(2)
    print("sealed check: no bar at or after 2025-12-01 in any of %d files" % len(files))

    # pass 2: inventory
    for p in files:
        name = p.name[:-len(".bars.gz")]
        st = dl.read_structure(p)                                 # refuses sealed bars (none present, checked above)
        t = st["time"]
        dv = dl.load_bars(a.repo, "mt5bot_export", "M15", name, period="development")
        d = np.diff(t)
        n = len(t)
        # largest gaps
        o = np.argsort(-d, kind="stable")[:3]
        gaps = [(int(d[i]), ts(t[i])) for i in o] + [("", "")] * (3 - len(o))
        dev = t < DEV_END
        h, l, o_, c = (dv[k].to_numpy() for k in ("high", "low", "open", "close"))
        tv, sp = dv["tick_volume"].to_numpy(), dv["spread"].to_numpy()
        nd = int(dev.sum())
        assert nd == len(dv)
        yrs = pd.to_datetime(t, unit="s").year.to_numpy()
        yb = pd.Series(1, index=yrs).groupby(level=0).sum()
        same = np.r_[False, yrs[1:] == yrs[:-1]]          # steps inside one calendar year (as the loader rule counts them)
        y900 = pd.Series(((np.r_[0, d] == 900) & same).astype(int), index=yrs).groupby(level=0).sum()
        for y in yb.index:
            year_rows.append(dict(file_name=name, year=int(y), bars=int(yb[y]), steps_900_in_year=int(y900[y])))
        meta = st["meta"]
        row = dict(file_name=name, bars=n, first_time=ts(t[0]), last_time=ts(t[-1]),
                   share_900=round(float((d == 900).mean()), 5) if n > 1 else "",
                   gap1_s=gaps[0][0], gap1_start=gaps[0][1], gap2_s=gaps[1][0], gap2_start=gaps[1][1],
                   gap3_s=gaps[2][0], gap3_start=gaps[2][1],
                   n_gt_1day=int((d > 86400).sum()),
                   dup_or_out_of_order=int((d <= 0).sum()),
                   point=meta["point"], digits=meta["digits"], n_blocks=meta["blocks"],
                   n_float_blocks=int(sum(1 for e in meta["encodings"] if e == 2)),
                   bars_dev=nd)
        if nd:
            rng = h - l
            row.update(zero_range_share=round(float((rng == 0).mean()), 5),
                       flat_ohlc_share=round(float(((o_ == h) & (h == l) & (l == c)).mean()), 5),
                       median_range_points=float(np.median(rng) / meta["point"]),
                       tv_zero_share=round(float((tv == 0).mean()), 5), tv_median=float(np.median(tv)),
                       tv_max=int(tv.max()), tv_negative=int((tv < 0).sum()),
                       spread_min=int(sp.min()), spread_median=float(np.median(sp)), spread_max=int(sp.max()),
                       spread_median_pre2019=float(np.median(sp[t[dev] < 1546300800])) if (t[dev] < 1546300800).any() else "",
                       spread_median_2019_2022=float(np.median(sp[t[dev] >= 1546300800])) if (t[dev] >= 1546300800).any() else "",
                       spread_zero_share=round(float((sp == 0).mean()), 5),
                       spread_negative=int((sp < 0).sum()),
                       spread_nonzero_first_time=ts(t[dev][sp > 0][0]) if (sp > 0).any() else "",
                       real_volume_nonzero_share=round(float((dv["real_volume"].to_numpy() != 0).mean()), 5))
        inv_rows.append(row)
        del st, dv
    inv = pd.DataFrame(inv_rows)
    inv.to_csv(REPORTS / "inventory_m15_raw.csv", index=False)
    pd.DataFrame(year_rows).to_csv(REPORTS / "inventory_m15_by_year.csv", index=False)
    print("wrote raw inventory", len(inv))


if __name__ == "__main__":
    main()
