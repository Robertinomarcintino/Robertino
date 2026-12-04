# -*- coding: utf-8 -*-
"""Independent check of s3ac on real data (not part of any run): UTC from zoneinfo (not p3_windows), instances by a plain loop, a naive position loop with stop, compared with the stored trades of the
counted run. python research/p3_segments/verify_real.py RUN_ID"""
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_segments import common_seg as CS, libseg as LS, segments as SG  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

run_id = sys.argv[1]
NY = ZoneInfo("America/New_York")


def utc_minute(t):
    out = np.zeros(len(t), np.int64)
    for i, x in enumerate(t):
        for off in (2, 3):
            u = int(x) - off * 3600
            d = pd.Timestamp(u, unit="s", tz="UTC").tz_convert(NY)
            if (d.dst().total_seconds() > 0) == (off == 3):
                break
        else:
            u = int(x) - 2 * 3600
        out[i] = (u % 86400) // 60
    return out


def naive_instances(t, mins):
    lab = [0 if m < 420 else 1 if m < 780 else 2 if m < 1200 else 3 for m in mins]
    starts = []
    for i in range(len(t)):
        if i == 0 or lab[i] != lab[i - 1]:
            starts.append(i)
        elif lab[i] != 3 and t[i] // 86400 != t[i - 1] // 86400:
            starts.append(i)
        elif lab[i] == 3 and (t[i] - mins[i] * 60) // 86400 - (t[i - 1] - mins[i - 1] * 60) // 86400 == 1:
            starts.append(i)
    return starts, lab


ok_all = True
cells = CS.build_cells()
for sym in ("XAUUSD", "NAS100", "SpotCrude"):
    row = [r for c in cells for r in c["rows"] if r["symbol"] == sym][0]
    u, d1 = LS.prep(row)
    dr, D, ta = LS.day_state(u.t, d1)
    sub = slice(0, 6000)                                               # a stretch with enough days
    t = u.t[sub]
    mins = utc_minute(t)
    starts, lab = naive_instances(t, mins)
    ins = SG.instances(t)
    same_starts = list(ins["start"]) == starts
    same_label = list(ins["label"]) == [lab[s] for s in starts]
    print(sym, "instances equal:", same_starts, same_label, len(starts))
    ok_all &= same_starts and same_label
    # raw hold and a naive stop loop for the first 300 eligible LATE and ASIA instances, long and short, vs the kernel
    for seg in ("LATE", "ASIA"):
        k = SG.ORDER[seg]
        idx = [q for q in range(len(starts) - 1) if lab[starts[q]] == k][:300]
        for side in (1, -1):
            worst = 0.0
            for q in idx:
                j, x = starts[q], starts[q + 1]
                if not (np.isfinite(D[j]) and D[j] > 0) or not u.ok[j]:
                    continue
                fill = u.o[j] + u.sp[j] if side > 0 else u.o[j]
                dist = D[j]
                stop = fill - side * dist
                px, kx = None, None
                for m in range(j, x):
                    if side > 0:
                        if u.o[m] <= stop:
                            px = u.o[m]; break
                        if u.l[m] <= stop:
                            px = stop; break
                    else:
                        if u.o[m] + u.sp[m] >= stop:
                            px = u.o[m] + u.sp[m]; break
                        if u.h[m] + u.sp[m] >= stop:
                            px = stop; break
                if px is None:
                    px = u.o[x] if side > 0 else u.o[x] + u.sp[x]
                r_naive = side * (px - fill) / dist
                st, ie, ix, fl, di, xp, rs = SG.run_seg(u.o, u.h, u.l, u.c, u.sp, u.ok, [j], [x], [side], [D[j]], 1.0)
                r_k = side * (xp[0] - fl[0]) / di[0]
                worst = max(worst, abs(r_naive - r_k))
            print("  ", sym, seg, "long" if side > 0 else "short", "max |R naive - kernel| =", worst, "over", len(idx), "instances")
            ok_all &= worst < 1e-12
# stored trades of the counted run vs a recomputation for XAUUSD LATE long none
raw = HERE.parents[1] / "runs" / run_id / "raw" / "H1" / "mixed__commodity_metal"
f = [p for p in raw.glob("*_XAUUSD.trades_net.npz")][0]
z = np.load(f)
row = [r for c in cells for r in c["rows"] if r["symbol"] == "XAUUSD"][0]
u, d1 = LS.prep(row)
dr, D, ta = LS.day_state(u.t, d1)
ins = SG.instances(u.t)
defs = SG.definitions()
bad = 0
tot = 0
for k, (seg, side, filt) in enumerate(defs):
    m = z["d"] == k
    el = SG.eligible(ins, seg)
    s, x = ins["start"][el], ins["xbar"][el]
    if filt == "TA":
        keep = ta[s] * side > 0
        s, x = s[keep], x[keep]
    st, ie, ix, fl, di, xp, rs = SG.run_seg(u.o, u.h, u.l, u.c, u.sp, u.ok, s, x, np.full(len(s), side), D[s], 1.0)
    tk = st == 0
    r = side * (xp[tk] - fl[tk]) / di[tk] - u.comm / di[tk]
    tot += int(tk.sum())
    if int(tk.sum()) != int(m.sum()) or (len(r) and np.abs(np.sort(r) - np.sort(z["r"][m].astype(float))).max() > 1e-4):
        bad += 1
print("stored XAUUSD trades re-derived:", tot, "trades; definitions differing:", bad)
ok_all &= bad == 0
print("ALL OK" if ok_all else "MISMATCH")
