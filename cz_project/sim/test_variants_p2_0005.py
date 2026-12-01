"""P2-0005: toggle sanity + invariants for the appended default-OFF entry sources (E3/E4/E8), stop_mode 2 and
exit_mode 1/2 on the 32 equivalence series.  Trade COUNTS only.   -> runs/P2-0005/variants.json
(python -I sim/test_variants_p2_0005.py)"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import fastsim as fs
from sim import stooq_loader as sl

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0005")
NEW = dict(script_entry_on=0, cooldown=5)
VARIANTS = {
    "script_entry_on=0 only": (dict(script_entry_on=0), {}),
    "E3 only (G1 2.0)": (dict(NEW, e3_on=1, sig_mom_thr=2.0), {1}),
    "E4 only (G1 2.0)": (dict(NEW, e4_on=1, sig_mom_thr=2.0), {2}),
    "E8 only (G1 2.0)": (dict(NEW, e8_on=1, sig_mom_thr=2.0), {3}),
    "E3+E4+E8+script (G1 2.0)": (dict(e3_on=1, e4_on=1, e8_on=1, sig_mom_thr=2.0), {0, 1, 2, 3}),
    "stop_mode=2": (dict(stop_mode=2), {0}),
    "E3 only + stop_mode=2": (dict(NEW, e3_on=1, sig_mom_thr=2.0, stop_mode=2), {1}),
    "exit_mode=1": (dict(exit_mode=1), {0}),
    "exit_mode=2": (dict(exit_mode=2), {0}),
    "E3 + stop2 + exit1 (R3 spec)": (dict(NEW, e3_on=1, sig_mom_thr=2.0, stop_mode=2, exit_mode=1), {1}),
}


def main():
    series = []
    for freq in ("hourly", "5min"):
        for p in sl.pick(freq):
            case = sl.build_case(p)
            series.append((f"{freq}:{p['cls']}:{case['ticker']}", sl.fast_series(case, fs)))
    base = [S.run(fs.Config()) for _, S in series]
    rows, t0 = {}, time.time()
    for name, (kw, types) in VARIANTS.items():
        cfg = fs.Config(**kw)
        r = dict(series_changed=0, trades_base=0, trades_alt=0, positions_alt=0, invariant_violations=0, type_violations=0,
                 stop_dist_violations=0, hold_violations=0, reason_violations=0, chand_stop_loosened_bars=0,
                 by_entry_type={})
        for k, (lab, S) in enumerate(series):
            tr, lg = S.run(cfg, want_log=True)
            b = base[k]
            r["series_changed"] += int(not (tr.shape[0] == b.shape[0] and np.array_equal(tr[:, :11], b[:, :11], equal_nan=True) and (tr[:, 11] == 0).all()))
            r["trades_base"] += len(b)
            r["trades_alt"] += len(tr)
            if len(tr) == 0:
                continue
            u1 = tr[:, 5] == 1
            r["positions_alt"] += int(u1.sum())
            ok = np.all(tr[:, 1] > tr[:, 0]) and np.all(tr[:, 2] >= tr[:, 1]) and np.all(np.isin(tr[:, 3], (-1, 1))) and np.all(tr[:, 8] > 0) \
                and np.all(np.isfinite(tr[:, 6:9])) and np.all(np.isin(tr[:, 9], (1, 2, 3, 4, 5, 6, 7, 8, 9)))
            r["invariant_violations"] += int(not ok)
            for t in np.unique(tr[:, 11]).astype(int):
                r["by_entry_type"][str(t)] = r["by_entry_type"].get(str(t), 0) + int((tr[:, 11] == t).sum())
            if types:
                r["type_violations"] += int((~np.isin(tr[:, 11], list(types))).sum())
            else:
                r["type_violations"] += int(len(tr) > 0)           # script_entry_on=0 and nothing else: no trades at all
            # entry type: pyramids inherit; new types carry grade 0, script trades grade 1..4
            r["type_violations"] += int(((tr[:, 11] > 0) != (tr[:, 4] == 0)).sum())
            atr14 = S._features(fs.to_vector(cfg))["atr14"]
            sig = tr[:, 0].astype(int)
            if cfg.stop_mode == 2:        # initial stop at least r3_stop_min_atr x ATR14 from the signal close
                r["stop_dist_violations"] += int((tr[u1, 8] < cfg.r3_stop_min_atr * atr14[sig[u1]] * (1 - 1e-9)).sum())
            if cfg.exit_mode == 1:
                r["hold_violations"] += int(((tr[u1, 2] - tr[u1, 1]) > cfg.chand_max_bars).sum())
                r["reason_violations"] += int((~np.isin(tr[:, 9], (1, 6, 8, 9))).sum())
                for t in tr[u1]:          # stop never loosens while the position is open in chandelier mode
                    d, e0, x0 = int(t[3]), int(t[1]), int(t[2])
                    st = lg[e0:x0, 4]
                    st = st[~np.isnan(st)]
                    if len(st) > 1:
                        r["chand_stop_loosened_bars"] += int((d * np.diff(st) < -1e-12 * np.abs(st[:-1])).sum())
        rows[name] = r
        print(name, r, flush=True)
    viol = sum(r["invariant_violations"] + r["type_violations"] + r["stop_dist_violations"] + r["hold_violations"]
               + r["reason_violations"] + r["chand_stop_loosened_bars"] for r in rows.values())
    changes = {k: v["series_changed"] > 0 for k, v in rows.items()}
    res = dict(n_series=len(series), violations_total=int(viol), all_variants_change_some_series=all(changes.values()),
               seconds=round(time.time() - t0, 1), rows=rows)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "variants.json"), "w"), indent=1)
    print("violations", viol, "all change some series:", res["all_variants_change_some_series"], [k for k, v in changes.items() if not v])
    return 0 if viol == 0 and res["all_variants_change_some_series"] else 1


if __name__ == "__main__":
    sys.exit(main())
