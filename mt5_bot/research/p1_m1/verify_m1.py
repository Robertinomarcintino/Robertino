# -*- coding: utf-8 -*-
"""Task 1: verify the M1 upload. Writes tables/verify_*.tsv"""
import csv
import numpy as np
import pandas as pd
from common_m1 import *  # noqa

SEALED = dl.SEALED_FROM
problems = m1files.verify_manifest(str(M1_ROOT), check_small=True)
pd.DataFrame({"problem": problems or ["none"]}).to_csv(TABLES / "verify_manifest_problems.tsv", sep="\t", index=False)
print("manifest problems:", problems)

with open(M1_ROOT / "manifest_sha256.tsv", newline="") as f:
    man = list(csv.DictReader(f, delimiter="\t"))
n_man_m1 = sum(1 for r in man if r["path"].startswith("3_keep_local/bars/M1/"))
inv = pd.read_csv(M1_ROOT / "small" / "inventory_bars.tsv", sep="\t")
inv = inv.set_index("symbol")
rows, yrows = [], []
total = 0
for sym in SYMBOLS:
    raw = raw_m1(sym)
    t = raw["time"]
    n = len(t)
    n_sealed = int((t >= SEALED).sum())
    if n_sealed:
        print("SEALED BARS in", sym, n_sealed)
        rows.append({"symbol": sym, "n_sealed": n_sealed})
        continue
    o, h, l, c = raw["open"], raw["high"], raw["low"], raw["close"]
    d = np.diff(t)
    tr = dl.track_of(sym)
    lo, hi = dl.period_bounds(tr, "discovery")
    disc = int(((t < hi) if lo is None else ((t >= lo) & (t < hi))).sum())
    yr = year_of(t)
    ys = pd.Series(yr).value_counts().sort_index()
    for y, k in ys.items():
        yrows.append({"symbol": sym, "year": int(y), "bars": int(k)})
    bpy = ";".join("%d:%d" % (y, k) for y, k in ys.items())
    r = {"symbol": sym, "track": tr, "first_bar": dl.epoch_text(t[0]), "last_bar": dl.epoch_text(t[-1]),
         "bars": n, "inventory_n_presealed": int(inv.loc[sym, "n_presealed"]),
         "inventory_first": inv.loc[sym, "first_time_text"], "inventory_last": inv.loc[sym, "last_presealed_time_text"],
         "bars_eq_inventory": n == int(inv.loc[sym, "n_presealed"]),
         "bars_per_year_eq_inventory": bpy == inv.loc[sym, "bars_per_year"] or None,
         "discovery_bars": disc, "n_sealed": n_sealed, "not_increasing": int((d <= 0).sum()),
         "duplicates": int((d == 0).sum()), "not_60s_aligned": int((t % 60 != 0).sum()),
         "low_gt_open": int((l > o).sum()), "low_gt_close": int((l > c).sum()),
         "high_lt_open": int((h < o).sum()), "high_lt_close": int((h < c).sum()), "low_gt_high": int((l > h).sum()),
         "nonpos_price": int(((o <= 0) | (h <= 0) | (l <= 0) | (c <= 0)).sum()),
         "nonfinite_price": int((~np.isfinite(o + h + l + c)).sum()),
         "zero_tickvol": int((raw["tick_volume"] == 0).sum()), "neg_tickvol": int((raw["tick_volume"] < 0).sum()),
         "neg_spread": int((raw["spread"] < 0).sum()), "nonzero_real_volume": int((raw["real_volume"] != 0).sum()),
         "parts": raw["meta"]["parts"], "blocks": raw["meta"]["blocks"], "point": raw["meta"]["point"],
         "digits": raw["meta"]["digits"]}
    # bars_per_year string equality against inventory
    r["bars_per_year_eq_inventory"] = bool(bpy == inv.loc[sym, "bars_per_year"])
    rows.append(r)
    total += n
    print(sym, n, flush=True)
df = pd.DataFrame(rows)
df.to_csv(TABLES / "verify_symbols.tsv", sep="\t", index=False)
pd.DataFrame(yrows).pivot(index="symbol", columns="year", values="bars").reindex(SYMBOLS).to_csv(TABLES / "bars_per_year.tsv", sep="\t")
print("total bars", total, "expected presealed total", 31956424, "manifest M1 rows", n_man_m1)
print("sum inventory n_presealed", int(inv["n_presealed"].sum()), "sum n_sealed(inventory, NOT in files)", int(inv["n_sealed"].sum()))
pd.DataFrame([{"total_bars": total, "terminal_reported_presealed": 31956424, "inventory_sum_presealed": int(inv["n_presealed"].sum()),
               "manifest_m1_rows": n_man_m1, "manifest_problems": len(problems)}]).to_csv(TABLES / "verify_totals.tsv", sep="\t", index=False)
write_meta("verify_m1", {"total_bars": total})
