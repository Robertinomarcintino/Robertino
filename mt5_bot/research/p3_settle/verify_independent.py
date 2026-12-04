# -*- coding: utf-8 -*-
"""Independent re-computation (plain python loops, no use of settle.py) of DC x SW x XC trades of Cocoa for a sample of sessions, compared with the trade table of a part 2 run.
usage: python research/p3_settle/verify_independent.py <path to st2_<run>_trades_all.csv.gz> [n]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd
from research.common import m1loader
from research.p3_atlas import common as C
from research.p3_search import harness as H
from research.p3_search2 import conv as V


def main(path, n=40):
    tr = pd.read_csv(path, comment="#")
    tr = tr[(tr.symbol == "Cocoa") & (tr.rule == "DC") & (tr.stop == "SW") & (tr.exit == "XC")]
    df = m1loader.load_m1_bars("Cocoa")
    t = df.time.tolist(); o = df.open.tolist(); h = df.high.tolist(); l = df.low.tolist(); c = df.close.tolist(); v = df.tick_volume.tolist()
    st, _ = C.cost_tables()
    hourly, ov = H.hourly_table(st, "Cocoa")
    pts, _ = V.effective_spread_d035(hourly, ov, np.array(t), "M1")
    sp = (pts * st.points["Cocoa"]).tolist()
    sid, first, last = m1loader.sessions(np.array(t))
    sess = [(int(a), int(b)) for a, b in zip(first, last)]
    valid = [k for k, (a, b) in enumerate(sess) if b - a + 1 >= 300]
    # daily ATR14 (Wilder) of valid sessions, plain loop
    dh = [max(h[a:b + 1]) for k, (a, b) in enumerate(sess) if k in set(valid)]
    dl_ = [min(l[a:b + 1]) for k, (a, b) in enumerate(sess) if k in set(valid)]
    dc = [c[b] for k, (a, b) in enumerate(sess) if k in set(valid)]
    tr_ = [dh[0] - dl_[0]] + [max(dh[i] - dl_[i], abs(dh[i] - dc[i - 1]), abs(dl_[i] - dc[i - 1])) for i in range(1, len(dh))]
    atr = [None] * len(tr_)
    a_ = sum(tr_[:14]) / 14.0   # Wilder with ewm(alpha=1/14, adjust=False, min_periods=14) differs at the start: replicate pandas
    ew = pd.Series(tr_).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().tolist()
    D_of = {valid[i]: ew[i - 1] for i in range(1, len(valid))}
    bad = 0
    rng = np.random.default_rng(3)
    pick = rng.choice(len(tr), size=min(n, len(tr)), replace=False)
    for ii in pick:
        r = tr.iloc[ii]
        k = [kk for kk in valid if t[sess[kk][1]] // 86400 * 0 + t[sess[kk][0]] <= r.t_entry <= t[sess[kk][1]]][0]
        S, E = sess[k]
        L = t[E] + 60
        win = [i for i in range(S, E + 1) if L - 150 * 60 <= t[i] <= L - 20 * 60]
        p = max(win, key=lambda i: (v[i], -i))
        d = np.sign(c[p + 1] - o[p - 1])
        e = [i for i in range(S, E + 1) if t[i] == L - 120] or [E]
        e = e[0]
        D = D_of[k]
        side = int(d)
        ref = o[e]
        sw = None
        for kk in range(S + 5, e - 5):
            if side < 0 and h[kk] > max(h[kk - 5:kk]) and h[kk] > max(h[kk + 1:kk + 6]) and h[kk] > ref:
                sw = h[kk]
            if side > 0 and l[kk] < min(l[kk - 5:kk]) and l[kk] < min(l[kk + 1:kk + 6]) and l[kk] < ref:
                sw = l[kk]
        if sw is None:
            sw = max(h[S:e]) if side < 0 else min(l[S:e])
        stop = sw + 0.05 * D if side < 0 else sw - 0.05 * D
        fill = o[e] + sp[e] if side > 0 else o[e]
        dist = side * (fill - stop)
        nS, nE = sess[k + 1]
        Ln = t[nE] + 60
        if nE - nS + 1 < 300:
            x = nE
        else:
            x = max(i for i in range(nS, nE + 1) if t[i] <= Ln - 300)
        px, jx = None, None
        for j in range(e, x):
            if side > 0 and l[j] <= stop:
                px, jx = min(stop, o[j]), j; break
            if side < 0 and h[j] + sp[j] >= stop:
                px, jx = max(stop, o[j] + sp[j]), j; break
        if px is None:
            px, jx = (o[x] if side > 0 else o[x] + sp[x]), x
        R = side * (px - fill) / dist
        ok = abs(R - r.R_net) < 1e-4 and jx == r.ix and abs(stop - r.stop_px) < 0.01 and side == r.side
        bad += (not ok)
        if not ok:
            print("MISMATCH", r.t_entry, R, r.R_net, jx, r.ix, stop, r.stop_px)
    print("checked", len(pick), "mismatches", bad)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40)
