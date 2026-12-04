# -*- coding: utf-8 -*-
"""Independent re-computation (plain python, scalar, written differently from au_engine.py: M15 bars by dictionary, channel / ATR / swing / trail by explicit loops, the owner's trail as a LINE-BY-LINE transcription
of his Pine source for the long AND the short branch, not through the mirror view) of random s3au trades on real Cocoa, Sugar and LDSugar sessions, compared with the numba engine.
Inputs shared with the engine and verified elsewhere: the session table, the population, the port's feature arrays (research/p3_cz34/features.py) for X7.
usage: python research/p3_settle/verify_independent_au.py [n]"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd
from research.p3_settle import au_engine as AUE
from research.p3_settle import au_lib as L
from research.p3_settle import common_au as CU
from research.p3_settle import settle_at as AT

NAN = float("nan")


def isn(x):
    return x != x


def pmax(a, b):
    return NAN if (isn(a) or isn(b)) else (a if a > b else b)


def pmin(a, b):
    return NAN if (isn(a) or isn(b)) else (a if a < b else b)


# ------------------------------------------------------------------------------------------ M15 by dictionary
class Bars15:
    def __init__(self, t, o, h, l, c):
        d = {}
        for j in range(len(t)):
            k = int(t[j]) // 900
            if k not in d:
                d[k] = [float(o[j]), float(h[j]), float(l[j]), float(c[j])]
            else:
                b = d[k]
                b[1] = max(b[1], float(h[j]))
                b[2] = min(b[2], float(l[j]))
                b[3] = float(c[j])
        self.keys = sorted(d)
        self.pos = {k: i for i, k in enumerate(self.keys)}
        self.O = [d[k][0] for k in self.keys]
        self.H = [d[k][1] for k in self.keys]
        self.L = [d[k][2] for k in self.keys]
        self.C = [d[k][3] for k in self.keys]
        tr = []
        for i in range(len(self.keys)):
            if i == 0:
                tr.append(self.H[0] - self.L[0])
            else:
                tr.append(max(self.H[i] - self.L[i], abs(self.H[i] - self.C[i - 1]), abs(self.L[i] - self.C[i - 1])))
        self.ATR = [NAN] * len(tr)
        if len(tr) >= 14:
            a = sum(tr[:14]) / 14.0
            self.ATR[13] = a
            for i in range(14, len(tr)):
                a = (a * 13.0 + tr[i]) / 14.0
                self.ATR[i] = a

    def channel_exit(self, i, n, side):
        if i < n:
            return False
        if side > 0:
            return self.C[i] < min(self.L[i - n:i])
        return self.C[i] > max(self.H[i - n:i])

    def is_swing(self, i, high):
        if i < 3 or i + 3 >= len(self.H):
            return False
        v = self.H[i] if high else self.L[i]
        for d in (-3, -2, -1, 1, 2, 3):
            w = self.H[i + d] if high else self.L[i + d]
            if (high and not v > w) or ((not high) and not v < w):
                return False
        return True


def target_plain(B, tab_valid_S, t, S, e, side, fill, D, which, sd_t):
    """X1 / X2 target. window start = first M1 bar of the session `back` valid sessions before the entry session."""
    K0 = B.pos[int(t[e]) // 900]
    pos = list(tab_valid_S).index(S)
    back = 1 if which == "X1" else 4
    start = tab_valid_S[max(pos - back, 0)]
    first_key = int(t[start]) // 900
    cands = []
    for i in range(len(B.keys)):
        if B.keys[i] < first_key:
            continue
        if i > K0 - 4:
            break
        if B.is_swing(i, side > 0):
            cands.append(B.H[i] if side > 0 else B.L[i])
    if which == "X1":
        if side > 0:
            v = [x for x in cands if x >= fill + 0.10 * D]
            return min(v) if v else fill + 0.5 * D
        v = [x for x in cands if x <= fill - 0.10 * D]
        return max(v) if v else fill - 0.5 * D
    if side > 0:
        v = [x for x in cands if x > fill]
        return max(v) if v else fill + 1.0 * D
    v = [x for x in cands if x < fill]
    return min(v) if v else fill - 1.0 * D


# ------------------------------------------------------------------------------------------ the owner's trail: Pine transcription, long and short branches
class Pine:
    def __init__(self, f, side, fill, stop0, tick):
        self.f, self.side, self.tick = f, side, tick
        self.avg = fill
        self.entry = fill
        self.risk = abs(fill - stop0)
        self.stop = stop0
        self.peak = fill
        self.be = self.pushed = self.pulled = False
        self.anchor = NAN
        self.lowered = 0

    def step(self, i):
        f, tick = self.f, self.tick
        hi, lo, cl, op = float(f["h"][i]), float(f["l"][i]), float(f["c"][i]), float(f["o"][i])
        hi1, lo1 = (float(f["h"][i - 1]), float(f["l"][i - 1])) if i > 0 else (NAN, NAN)
        atr, rng = float(f["atr"][i]), float(f["rng"][i])
        eF, eU, eL = float(f["emaF"][i]), float(f["emaFU"][i]), float(f["emaFL"][i])
        if self.side > 0:
            self.peak = pmax(self.peak, hi)
            curR = (hi - self.entry) / self.risk
            if not self.be:
                if curR >= 0.70:
                    self.pushed = True
                if self.pushed and (lo <= self.peak - atr * 0.35 or lo <= eU) and lo > self.stop:
                    self.pulled = True
                spring = self.pulled and cl > op and (cl > hi1 or cl >= lo + rng * 0.65) and cl > self.entry + atr * 0.15
                if spring:
                    floor_ = pmin(lo1, lo) - atr * 0.25
                    new = pmax(self.avg + tick * 2, pmin(floor_, cl - atr * 0.35))
                    if new < self.stop:
                        self.lowered += 1
                    self.stop = new
                    self.be = True
            if bool(f["bullBOS"][i]) and curR >= 0.80:
                fl = float(f["floorV"][i])
                ref = fl if not isn(fl) else float(f["swL10"][i])
                self.anchor = ref if isn(self.anchor) else pmax(self.anchor, ref)
                tr = pmax(self.anchor - atr * 0.65, eL - atr * (0.65 * 0.75))
                if tr > self.stop:
                    self.stop = tr
            cp = float(f["cpl"][i])
            if self.be and not isn(cp) and cp > self.avg and cl > eF:
                hl = pmin(cp, eL) - atr * 0.65
                if hl > self.stop:
                    self.stop = hl
            if self.be and curR >= 2.5 and bool(f["dualOB"][i]) and (hi - eF) > atr * 3.2:
                cx = pmax(eL, pmin(lo1, lo) - atr * 0.30)
                if cx > self.stop:
                    self.stop = cx
        else:
            self.peak = pmin(self.peak, lo)
            curR = (self.entry - lo) / self.risk
            if not self.be:
                if curR >= 0.70:
                    self.pushed = True
                if self.pushed and (hi >= self.peak + atr * 0.35 or hi >= eL) and hi < self.stop:
                    self.pulled = True
                spring = self.pulled and cl < op and (cl < lo1 or cl <= hi - rng * 0.65) and cl < self.entry - atr * 0.15
                if spring:
                    ceil_ = pmax(hi1, hi) + atr * 0.25
                    new = pmin(self.avg - tick * 2, pmax(ceil_, cl + atr * 0.35))
                    if new > self.stop:
                        self.lowered += 1
                    self.stop = new
                    self.be = True
            if bool(f["bearBOS"][i]) and curR >= 0.80:
                cl_ = float(f["ceilV"][i])
                ref = cl_ if not isn(cl_) else float(f["swH10"][i])
                self.anchor = ref if isn(self.anchor) else pmin(self.anchor, ref)
                tr = pmin(self.anchor + atr * 0.65, eU + atr * (0.65 * 0.75))
                if tr < self.stop:
                    self.stop = tr
            cp = float(f["cph"][i])
            if self.be and not isn(cp) and cp < self.avg and cl < eF:
                lh = pmax(cp, eU) + atr * 0.65
                if lh < self.stop:
                    self.stop = lh
            if self.be and curR >= 2.5 and bool(f["dualOS"][i]) and (eF - lo) > atr * 3.2:
                cx = pmin(eU, pmax(hi1, hi) + atr * 0.30)
                if cx < self.stop:
                    self.stop = cx
        return self.stop


# ------------------------------------------------------------------------------------------ the trade
def trade_plain(sd, B, m15f, e, x, side, stop0, fill, target, exit_kind, sp):
    t, o, h, l = sd.t, sd.o, sd.h, sd.l
    cur = stop0
    trailed = False
    peak = NAN
    pine = Pine(m15f, side, fill, stop0, float(sd.point)) if exit_kind == "X7" else None
    for j in range(e, x):
        if side > 0:
            if float(l[j]) <= cur:
                if float(o[j]) < cur:
                    return j, float(o[j]), 8 if trailed else 2
                return j, cur, 7 if trailed else 1
            if exit_kind in ("X1", "X2") and float(h[j]) >= target:
                return j, max(target, float(o[j])), 3
        else:
            if float(h[j]) + sp[j] >= cur:
                ao = float(o[j]) + sp[j]
                if ao > cur:
                    return j, ao, 8 if trailed else 2
                return j, cur, 7 if trailed else 1
            if exit_kind in ("X1", "X2") and float(l[j]) + sp[j] <= target:
                return j, min(target, float(o[j]) + sp[j]), 3
        if int(t[j + 1]) // 900 != int(t[j]) // 900:                     # M15 bar of j completed
            i = B.pos[int(t[j]) // 900]
            if exit_kind in ("X3", "X4") and j + 1 < x:
                if B.channel_exit(i, 20 if exit_kind == "X3" else 40, side):
                    return j + 1, (float(o[j + 1]) if side > 0 else float(o[j + 1]) + sp[j + 1]), 6
            if exit_kind in ("X5", "X6"):
                if isn(peak) or (side > 0 and B.C[i] > peak) or (side < 0 and B.C[i] < peak):
                    peak = B.C[i]
                a = B.ATR[i]
                if not isn(a):
                    m = 2.0 if exit_kind == "X5" else 3.0
                    cand = peak - side * m * a
                    if side * (cand - cur) > 0:
                        cur = cand
                        trailed = cur != stop0
            if exit_kind == "X7":
                # the Pine manager runs on every completed M15 bar from the fill bar; the bar before the first one is needed only for [1] values (taken from the features arrays)
                v = pine.step(i)
                if not isn(v):
                    cur = v
                    trailed = cur != stop0
    return x, (float(o[x]) if side > 0 else float(o[x]) + sp[x]), 0


def run_checks(n=600, seed=11, symbols=("Cocoa", "Sugar", "LDSugar"), prepared=None, verbose=True):
    """returns (DataFrame of every checked trade, number of mismatches)."""
    rng = np.random.default_rng(seed)
    rows, bad = [], 0
    per = max(n // len(symbols), 1)
    for sym in symbols:
        sd, m15, pop, cand = prepared[sym] if prepared and sym in prepared else L.prepare_symbol(sym)
        B = Bars15(sd.t, sd.o, sd.h, sd.l, sd.c)
        assert B.keys == [int(k) * 900 // 900 for k in (m15.t // 900)], "M15 bucket sequence differs from the engine's"
        assert all(abs(a - b) < 1e-12 for a, b in zip(B.C[:2000], m15.c[:2000]))
        tab = sd.tab
        vS = tab.loc[tab["n"] >= 300, "S"].to_numpy()
        cache = {}
        for it in range(per):
            ri = int(rng.integers(len(pop)))
            r = pop.iloc[ri]
            side = int(rng.choice([-1, 1]))
            st = str(rng.choice(CU.STOPS))
            ex = str(rng.choice((CU.BASE,) + CU.EXITS))
            hz = str(rng.choice(CU.HORIZONS))
            cost = "net" if rng.random() < 0.7 else "zero"
            key = (st, ex, hz, side, cost)
            if key not in cache:
                cache[key] = AUE.simulate_au(sd, m15, pop, cand, st, ex, hz, side, cost)
            g = cache[key]
            sp = sd.sp if cost == "net" else sd.zero
            e = int(r.e)
            x = int(r.xC if hz == "H1" else r.x3)
            D = float(r.D)
            fill = float(sd.o[e] + sp[e]) if side > 0 else float(sd.o[e])
            if st == "SS":
                stop0 = (float(r.ses_hi) + 0.05 * D) if side < 0 else (float(r.ses_lo) - 0.05 * D)
            else:
                stop0 = fill - side * 1.0 * D
            valid = side * (fill - stop0) > 0 and x > e
            if bool(g["valid"][ri]) != valid:
                bad += 1
                print("MISMATCH valid", sym, ri, key)
                continue
            if not valid:
                continue
            tgt = target_plain(B, vS, sd.t, int(r.S), e, side, fill, D, ex, sd.t) if ex in ("X1", "X2") else NAN
            j, px, why = trade_plain(sd, B, m15.f, e, x, side, stop0, fill, tgt, ex, sp)
            ok = (int(g["ix"][ri]) == j and abs(float(g["xpx"][ri]) - px) < 1e-7 and int(g["reason"][ri]) == why)
            if ex in ("X1", "X2"):
                ok = ok and abs(float(g["target"][ri]) - tgt) < 1e-9
            rows.append({"symbol": sym, "row": ri, "stop": st, "exit": ex, "horizon": hz, "side": side, "cost": cost, "engine_ix": int(g["ix"][ri]), "plain_ix": j, "engine_px": float(g["xpx"][ri]), "plain_px": px,
                         "engine_reason": int(g["reason"][ri]), "plain_reason": why, "match": bool(ok)})
            if not ok:
                bad += 1
                print("MISMATCH", sym, ri, key, (g["ix"][ri], g["xpx"][ri], g["reason"][ri]), (j, px, why))
        if verbose:
            print(sym, "checked", per, flush=True)
    return pd.DataFrame(rows), bad


if __name__ == "__main__":
    df, bad = run_checks(int(sys.argv[1]) if len(sys.argv) > 1 else 600)
    print(df.groupby("exit")["match"].agg(["size", "sum"]))
    print("RESULT checked", len(df), "mismatches", bad)
    sys.exit(1 if bad else 0)
