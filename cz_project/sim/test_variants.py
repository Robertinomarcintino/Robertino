"""P2-0003: toggle sanity + invariants for the appended default-OFF variant parameters of fastsim
(pyr_min_stop_atr H2, min_init_stop_atr H3, lock_after_r / lock_frac H7) on the 32 equivalence series.
Records trade COUNTS and equality only.   -> runs/P2-0003/variants.json   (python -I -m sim.test_variants)"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import fastsim as fs
from sim import stooq_loader as sl

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0003")
VARIANTS = {
    "pyr_min_stop_atr=1.2": dict(pyr_min_stop_atr=1.2),
    "pyr_min_stop_atr=2.0": dict(pyr_min_stop_atr=2.0),
    "min_init_stop_atr=1.0": dict(min_init_stop_atr=1.0),
    "min_init_stop_atr=1.5": dict(min_init_stop_atr=1.5),
    "lock_after_r=2.0,frac=0.5": dict(lock_after_r=2.0, lock_frac=0.5),
    "lock_after_r=1.5,frac=0.7": dict(lock_after_r=1.5, lock_frac=0.7),
}


def base_invariants(tr):
    if len(tr) == 0:
        return True
    ok = np.all(tr[:, 1] > tr[:, 0]) and np.all(tr[:, 2] >= tr[:, 1]) and np.all(np.isin(tr[:, 3], (-1, 1)))
    ok = ok and np.all((tr[:, 4] >= 1) & (tr[:, 4] <= 4)) and np.all(tr[:, 8] > 0) and np.all(np.isin(tr[:, 9], (1, 2, 3, 4, 5, 6, 7)))
    return bool(ok and np.all(np.isfinite(tr[:, 6:9])))


def main():
    series = []
    for freq in ("hourly", "5min"):
        for p in sl.pick(freq):
            case = sl.build_case(p)
            series.append((f"{freq}:{p['cls']}:{case['ticker']}", sl.fast_series(case, fs)))
    base = [S.run(fs.Config()) for _, S in series]
    rows, t0 = {}, time.time()
    for name, kw in VARIANTS.items():
        cfg = fs.Config(**kw)
        r = dict(series_changed=0, trades_base=0, trades_alt=0, units_gt1_base=0, units_gt1_alt=0,
                 invariant_violations=0, stop_dist_violations=0, lock_exits_reason7=0,
                 lock_level_nonmonotone=0, stop_below_lock=0, total_stop_nonmonotone_bars_when_lock_active=0)
        for k, (lab, S) in enumerate(series):
            tr, lg = S.run(cfg, want_log=True)
            b = base[k]
            r["series_changed"] += int(not (tr.shape == b.shape and np.array_equal(tr, b, equal_nan=True)))
            r["trades_base"] += len(b)
            r["trades_alt"] += len(tr)
            r["units_gt1_base"] += int((b[:, 5] > 1).sum()) if len(b) else 0
            r["units_gt1_alt"] += int((tr[:, 5] > 1).sum()) if len(tr) else 0
            r["invariant_violations"] += int(not base_invariants(tr))
            if len(tr) == 0:
                continue
            atr = S._features(fs.to_vector(cfg))["atr"]
            sig = tr[:, 0].astype(int)
            if "min_init_stop_atr" in kw:      # H3: every initial unit has initial stop distance >= x ATR14
                u1 = tr[:, 5] == 1
                r["stop_dist_violations"] += int((tr[u1, 8] < kw["min_init_stop_atr"] * atr[sig[u1]] * (1 - 1e-12)).sum())
            if "pyr_min_stop_atr" in kw:       # H2: every add has (close - safe stop) >= x ATR (risk >= that distance)
                u2 = tr[:, 5] > 1
                r["stop_dist_violations"] += int((tr[u2, 8] < kw["pyr_min_stop_atr"] * atr[sig[u2]] * (1 - 1e-12)).sum())
            if "lock_after_r" in kw:           # H7: lock level monotone, stop never below the lock, exits at 7 on the lock
                r["lock_exits_reason7"] += int((tr[:, 9] == 7).sum())
                for t in tr[tr[:, 5] == 1]:
                    d, e0, x0 = int(t[3]), int(t[1]), int(t[2])
                    lk = lg[e0:x0, 8]
                    st = lg[e0:x0, 4]
                    m = ~np.isnan(lk)
                    if m.sum() > 1:
                        r["lock_level_nonmonotone"] += int((d * np.diff(lk[m]) < -1e-12 * np.abs(lk[m][:-1])).sum())
                        r["total_stop_nonmonotone_bars_when_lock_active"] += int((d * np.diff(st[m]) < -1e-12 * np.abs(st[m][:-1])).sum())
                    r["stop_below_lock"] += int((d * (st[m] - lk[m]) < -1e-12 * np.abs(lk[m])).sum())
        rows[name] = r
        print(name, {k: v for k, v in r.items()}, flush=True)
    viol = sum(r["invariant_violations"] + r["stop_dist_violations"] + r["lock_level_nonmonotone"] + r["stop_below_lock"]
               + r["total_stop_nonmonotone_bars_when_lock_active"] for r in rows.values())
    res = dict(n_series=len(series), series=[s for s, _ in series], violations_total=int(viol),
               all_variants_change_some_series=all(r["series_changed"] > 0 for r in rows.values()),
               seconds=round(time.time() - t0, 1), rows=rows)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "variants.json"), "w"), indent=1)
    print("violations", viol, "all change some series:", res["all_variants_change_some_series"])
    return 0 if viol == 0 and res["all_variants_change_some_series"] else 1


if __name__ == "__main__":
    sys.exit(main())
