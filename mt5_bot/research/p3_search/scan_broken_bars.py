#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-046 scan: broken bars (price <= 0 or non-finite) and reverting spikes, DISCOVERY DATA ONLY, through the loader
(harness.load_unit with the history-start rules, broken-bar rule applied here from the unrepaired frame).
One process. Outputs: reports/broken_bars.csv, reports/spike_bars.csv, reports/broken_bars_cells.csv.

Spike definition (descriptive, nothing is excluded or filtered by it), consecutive bars i-1, i, i+1 of the series
after the D-034 / M15 history start, all prices of the three bars positive and finite:
  close: |close_i / close_(i-1) - 1| > 0.5 and |close_i / close_(i+1) - 1| > 0.5
  high : high_i > 1.5 * max(high_(i-1), high_(i+1))      low: low_i < 0.5 * min(low_(i-1), low_(i+1))
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402

R = MT5 / "reports"
TFS = ("H1", "H4", "D1", "M15")


def iso(t):
    return pd.Timestamp(int(t), unit="s").strftime("%Y-%m-%d %H:%M:%S") if t is not None and t == t else ""


def spikes(b):
    px = b[["open", "high", "low", "close"]].to_numpy(np.float64)
    if len(b) < 3:
        return []
    ok = np.all(np.isfinite(px) & (px > 0), axis=1)
    c, h, l = b["close"].to_numpy(np.float64), b["high"].to_numpy(np.float64), b["low"].to_numpy(np.float64)
    okk = ok[1:-1] & ok[:-2] & ok[2:]
    with np.errstate(all="ignore"):
        cs = (np.abs(c[1:-1] / c[:-2] - 1) > 0.5) & (np.abs(c[1:-1] / c[2:] - 1) > 0.5)
        hs = h[1:-1] > 1.5 * np.maximum(h[:-2], h[2:])
        ls = l[1:-1] < 0.5 * np.minimum(l[:-2], l[2:])
    out = []
    for i in np.flatnonzero(okk & (cs | hs | ls)) + 1:
        kind = "+".join(k for k, f in (("close", cs[i - 1]), ("high", hs[i - 1]), ("low", ls[i - 1])) if f)
        out.append((i, kind))
    return out


def main():
    g = pd.read_csv(R / "universe_groups.csv")
    g = g[g["track"].isin(["long", "recent"])].sort_values(["group", "symbol"])
    rows, spk = [], []
    t0 = time.time()
    for k, r in enumerate(g.itertuples()):
        for tf in TFS:
            base = dict(symbol=r.symbol, file_name=r.file_name, group=r.group, track=r.track, timeframe=tf)
            btf = "D1" if tf == "D1" else ("M15" if tf == "M15" else "H1")
            try:
                raw = dl.load_bars(C.REPO, C.EXPORT, btf, r.file_name, period="discovery")
            except FileNotFoundError:
                continue                                    # no file on this timeframe (M15 exists for 227 core symbols only)
            except Exception as e:                          # noqa: BLE001
                rows.append(dict(base, status="error: %s" % str(e)[:80]))
                continue
            nraw = int(H.broken_bar_mask(raw).sum())
            try:
                off = H.load_unit(r.file_name, tf, broken_bar_rule=False)
            except H.NoHistory:
                rows.append(dict(base, status="no_history_D034_or_M15", discovery_bars_base_series=len(raw),
                                 broken_in_base_discovery_series=nraw))
                continue
            except Exception as e:                          # noqa: BLE001
                rows.append(dict(base, status="error: %s" % str(e)[:80]))
                continue
            m = H.broken_bar_mask(off)
            n = int(m.sum())
            lost = int(np.flatnonzero(m)[-1]) + 1 if n else 0
            tt = off["time"].to_numpy(np.int64)
            rows.append(dict(base, status="ok", discovery_bars_base_series=len(raw), broken_in_base_discovery_series=nraw,
                             bars_in_loaded_frame=len(off), broken_bars=n,
                             first_broken=iso(tt[m][0]) if n else "", last_broken=iso(tt[m][-1]) if n else "",
                             bars_lost_by_cut=lost, share_lost=lost / len(off), emptied=int(lost >= len(off))))
            for i, kind in spikes(off):
                spk.append(dict(base, time=iso(tt[i]), kind=kind, prev_close=off["close"].iloc[i - 1],
                                close=off["close"].iloc[i], next_close=off["close"].iloc[i + 1],
                                high=off["high"].iloc[i], low=off["low"].iloc[i]))
            del off, raw
        if k % 100 == 0:
            print(k, len(g), "%.0fs" % (time.time() - t0), flush=True)
    bb = pd.DataFrame(rows)
    bb.to_csv(R / "broken_bars.csv", index=False, float_format="%.6g")
    sp = pd.DataFrame(spk)
    sp.to_csv(R / "spike_bars.csv", index=False)
    print(bb["status"].value_counts().to_string())
    print("broken series:", int((bb["broken_bars"] > 0).sum()), "spike rows:", len(sp))


if __name__ == "__main__":
    main()
