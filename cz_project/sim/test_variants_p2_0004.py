"""P2-0004: toggle sanity + independent gate checks for the appended default-OFF gates of fastsim
(G1 sig_mom_thr/sig_mom_n, G2 ema200_slope_thr, G3 pyr_gate*) on the 32 equivalence series.  Trade COUNTS only.
-> runs/P2-0004/variants.json     (python -I sim/test_variants_p2_0004.py)"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim import fastsim as fs
from sim import indicators as ind
from sim import stooq_loader as sl
from test_variants import base_invariants

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0004")
VARIANTS = {
    "sig_mom_thr=5.2,n=50": dict(sig_mom_thr=5.2, sig_mom_n=50),
    "sig_mom_thr=2.0,n=30": dict(sig_mom_thr=2.0, sig_mom_n=30),
    "ema200_slope_thr=0.98": dict(ema200_slope_thr=0.98),
    "pyr_gate=1(0.98,0.88)": dict(pyr_gate=1),
    "G1+G2+H3+G3+H2": dict(sig_mom_thr=5.2, ema200_slope_thr=0.98, min_init_stop_atr=1.0, pyr_gate=1, pyr_min_stop_atr=1.2),
}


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
                 invariant_violations=0, gate_violations=0)
        for k, (lab, S) in enumerate(series):
            tr = S.run(cfg)
            b = base[k]
            r["series_changed"] += int(not (tr.shape == b.shape and np.array_equal(tr, b, equal_nan=True)))
            r["trades_base"] += len(b)
            r["trades_alt"] += len(tr)
            r["units_gt1_base"] += int((b[:, 5] > 1).sum()) if len(b) else 0
            r["units_gt1_alt"] += int((tr[:, 5] > 1).sum()) if len(tr) else 0
            r["invariant_violations"] += int(not base_invariants(tr))
            if len(tr) == 0:
                continue
            q = fs.to_vector(cfg)
            f = S._features(q)
            emaS, atr = f["emaS"], f["atr"]
            sig = tr[:, 0].astype(int)
            d = tr[:, 3]
            u1 = tr[:, 5] == 1
            slope = np.full(S.n, np.nan)
            slope[20:] = (emaS[20:] - emaS[:-20]) / atr[20:]
            if cfg.sig_mom_thr > 0:     # independent recomputation from the raw HTF bars
                N = int(cfg.sig_mom_n)
                j = S.htf_index(cfg)
                _, _, hh, hl, hc = S.htf
                ha = ind.atr(hh, hl, hc, 14)
                jj = j[sig[u1]]
                ok = (jj >= N)
                mom = np.where(ok, (hc[np.maximum(jj, 0)] - hc[np.maximum(jj - N, 0)]) / ha[np.maximum(jj, 0)], np.nan)
                r["gate_violations"] += int((~(d[u1] * mom >= cfg.sig_mom_thr * (1 - 1e-12))).sum())
            if cfg.ema200_slope_thr > 0:
                r["gate_violations"] += int((~(d[u1] * slope[sig[u1]] >= cfg.ema200_slope_thr * (1 - 1e-12))).sum())
            if cfg.pyr_gate > 0.5:
                u2 = tr[:, 5] > 1
                a14, a100 = ind.atr(S.h, S.l, S.c, 14), ind.atr(S.h, S.l, S.c, 100)
                s2 = sig[u2]
                good = (d[u2] * slope[s2] >= cfg.pyr_gate_slope_thr * (1 - 1e-12)) & (a14[s2] / a100[s2] <= cfg.pyr_gate_atr_ratio * (1 + 1e-12))
                r["gate_violations"] += int((~good).sum())
        rows[name] = r
        print(name, r, flush=True)
    viol = sum(r["invariant_violations"] + r["gate_violations"] for r in rows.values())
    res = dict(n_series=len(series), violations_total=int(viol),
               all_variants_change_some_series=all(r["series_changed"] > 0 for r in rows.values()),
               seconds=round(time.time() - t0, 1), rows=rows)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "variants.json"), "w"), indent=1)
    print("violations", viol, "all change some series:", res["all_variants_change_some_series"])
    return 0 if viol == 0 and res["all_variants_change_some_series"] else 1


if __name__ == "__main__":
    sys.exit(main())
