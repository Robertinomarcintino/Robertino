# -*- coding: utf-8 -*-
"""Independent re-computation (plain python, scalar, written differently from settle_at.py: explicit bid / ask prices per bar) of random 3at trades and of bid-path statistics on real Cocoa and LDSugar sessions,
compared with the numba engine. Sessions, D, entry index and exit index come from the s3as session table (verified earlier by verify_independent.py).
usage: python research/p3_settle/verify_independent_at.py [n]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from research.p3_settle import common_st as CS
from research.p3_settle import settle_at as AT


def trade(sd, e, x, side, fill, stop, tgt, be):
    o, h, l, c, sp = sd.o, sd.h, sd.l, sd.c, sd.sp
    cur, be_on, be_pending = stop, False, be > 0
    for j in range(e, x):
        bid_lo, bid_hi = l[j], h[j]
        ask_lo, ask_hi = l[j] + sp[j], h[j] + sp[j]
        if side > 0:
            hit_stop = bid_lo <= cur
            hit_tgt = tgt is not None and bid_hi >= tgt
            if hit_stop:
                px = min(cur, o[j])
                return j, px, ("be" if be_on else "stop") if o[j] >= cur else ("begap" if be_on else "gap"), int(hit_tgt)
            if hit_tgt:
                return j, max(tgt, o[j]), "target", 0
        else:
            hit_stop = ask_hi >= cur
            hit_tgt = tgt is not None and ask_lo <= tgt
            if hit_stop:
                px = max(cur, o[j] + sp[j])
                return j, px, ("be" if be_on else "stop") if o[j] + sp[j] <= cur else ("begap" if be_on else "gap"), int(hit_tgt)
            if hit_tgt:
                return j, min(tgt, o[j] + sp[j]), "target", 0
        if be_pending and (c[j] - fill) * side >= be:
            be_pending = False
            if (cur < fill) if side > 0 else (cur > fill):
                cur, be_on = fill, True
    return x, (o[x] if side > 0 else o[x] + sp[x]), "time", 0


def path(sd, e, x, nS, E, side, ref):
    pts = []                                              # (kind, favourable, adverse)
    for j in range(e, x + 1):
        if j == nS:
            pts.append(("gap", side * (sd.o[j] - ref), -side * (sd.o[j] - ref), j))
        hi, lo = (sd.h[j], sd.l[j]) if j < x else (sd.o[x], sd.o[x])
        fav = hi - ref if side > 0 else ref - lo
        adv = ref - lo if side > 0 else hi - ref
        cls = "before_close" if j <= E else ("first_hour" if sd.t[j] < sd.t[nS] + 3600 else "later")
        pts.append((cls, fav, adv, j))
    best_f = max(pts, key=lambda p: (p[1], -pts.index(p)))
    best_a = max(pts, key=lambda p: (p[2], -pts.index(p)))
    return best_f, best_a, pts


def main(n=300):
    bad = 0
    rng = np.random.default_rng(11)
    for sym in ("Cocoa", "LDSugar"):
        sd = CS.Sym(sym)
        ok = sd.ok().reset_index(drop=True)
        names = {0: "time", 1: "stop", 2: "gap", 3: "target", 4: "be", 5: "begap"}
        for it in range(n):
            r = ok.iloc[int(rng.integers(len(ok)))]
            e, x, D = int(r.e), int(r.xC), float(r.D)
            if x <= e:
                continue
            side = int(rng.choice([-1, 1]))
            stop_kind = str(rng.choice(AT.STOPS))
            tk = float(rng.choice([0, 0.5, 1.0, 2.0]))
            bk = float(rng.choice([0, 0.25, 0.5]))
            cost = rng.random() < 0.5
            sp = sd.sp if cost else sd.zero
            sd2 = type("S", (), {})()
            sd2.o, sd2.h, sd2.l, sd2.c, sd2.sp, sd2.t = sd.o, sd.h, sd.l, sd.c, sp, sd.t
            fill = sd.o[e] + sp[e] if side > 0 else sd.o[e]
            if stop_kind in AT.FIXED_K:
                stop = fill - side * AT.FIXED_K[stop_kind] * D
            elif stop_kind == "SS":
                stop = (r.ses_hi + 0.05 * D) if side < 0 else (r.ses_lo - 0.05 * D)
            else:
                b = (r.sw_hi if np.isfinite(r.sw_hi) else r.ses_hi) if side < 0 else (r.sw_lo if np.isfinite(r.sw_lo) else r.ses_lo)
                stop = b + 0.05 * D if side < 0 else b - 0.05 * D
            if side * (fill - stop) <= 0:
                continue
            tgt = fill + side * tk * D if tk > 0 else None
            j, px, why, amb = trade(sd2, e, x, side, fill, stop, tgt, bk * D)
            one = r.to_frame().T.assign(status="ok")
            for k in ("e", "xC", "D", "ses_hi", "ses_lo", "sw_hi", "sw_lo"):
                one[k] = float(r[k])
            g = AT.simulate_at(sd.o, sd.h, sd.l, sd.c, sp, 0.0, one, stop_kind, tk, bk, side)
            if not (g["ix"][0] == j and abs(g["xpx"][0] - px) < 1e-9 and names[int(g["reason"][0])] == why and int(g["amb"][0]) == (amb if why == "stop" or why == "gap" else 0)):
                bad += 1
                print("MISMATCH engine", sym, it, (j, px, why, amb), (g["ix"][0], g["xpx"][0], names[int(g["reason"][0])], g["amb"][0]))
            # path statistics from the fill, bid path
            bf, ba, pts = path(sd2, e, x, int(r.nS), int(r.E), side, fill)
            m = AT.path_stats(sd.h, sd.l, sd.o, sd.t, e, x, int(r.nS), int(r.E), side, fill, np.array([0.3 * D, 0.75 * D]), np.array([0.2 * D, 1.0 * D]))
            cls = {"before_close": 0, "gap": 1, "first_hour": 2, "later": 3}
            fu = [next((p[3] for p in pts if p[1] >= th), AT.INF) for th in (0.3 * D, 0.75 * D)]
            fd = [next((p[3] for p in pts if p[2] >= th), AT.INF) for th in (0.2 * D, 1.0 * D)]
            if not (abs(m[0] - bf[1]) < 1e-9 and abs(m[1] - ba[2]) < 1e-9 and m[2] == cls[bf[0]] and m[3] == cls[ba[0]] and list(m[4]) == fu and list(m[5]) == fd):
                bad += 1
                print("MISMATCH path", sym, it, m, bf, ba, fu, fd)
        print(sym, "checked", n)
    print("RESULT mismatches", bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(int(sys.argv[1]) if len(sys.argv) > 1 else 300) else 0)
