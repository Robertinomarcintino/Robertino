"""R3-0001: entry-method event study on TRAIN windows only.  Stages: build | tables | figs | all.
Every rule is causal: it uses bars up to and including the signal bar i; pivots only after confirmation; signal-
timeframe values only from CLOSED signal bars; entry = open of bar i+1.  Bars are cut at t_train_end (asserted).
Common outcome measurement for every event and every benchmark (see sim_paths): stop = further of (signal-bar extreme
-/+ 0.5 ATR) and 1.5 ATR from the fill; unmanaged close R at 13/21/55 bars with the stop active; runner = +3R before the
stop within 55 bars (stop first inside a bar); managed = 1R stop, chandelier 3 ATR from the highest close once +1R
has been touched, max hold 120 bars (close of bar 120).  Net R subtracts pipe/costs.py base cost / risk."""
from __future__ import annotations

import os
import re
import sys
import json
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from numba import njit

from sim import fastsim as fs
from sim import indicators as ind
from pipe import data, pairs as pr, costs
from pipe.run_stage import profile_for

RUN = "R3-0001"
OUT = ROOT / "runs" / RUN
TMP = OUT / "tmp"
FIG = OUT / "figures"
SPLITS = ROOT / "runs" / "P1-0002" / "splits.parquet"
S1 = ROOT / "runs" / "S1-0001"
PAIRS = ["1W-1D", "1D-4H", "1D-1H", "4H-15m", "1H-15m"]
G1T = {"1W-1D": 5.5, "1D-1H": 5.2, "1D-4H": 4.75, "4H-15m": 5.2, "1H-15m": 5.2}
GRPS = ["fx", "commodity", "crypto", "index"]
DAY = 86400 * 10**9
HOUR = 3600 * 10**9
NB = 30          # random benchmark events per direction per series
GAP = 5          # min bars between same-direction events of one module variant


# ------------------------------------------------------------------------------------------ kernels
@njit(cache=True)
def level_kernel(h, l, c, atr, pconf, ppos, pprice, W, cap):
    n = len(c)
    P = len(pconf)
    o1 = np.empty((cap, 4))
    o2 = np.empty((cap, 4))
    o3 = np.empty((cap, 4))
    n1 = 0
    n2 = 0
    n3 = 0
    pL = np.zeros(64)
    pD = np.zeros(64, dtype=np.int64)
    pDead = np.zeros(64, dtype=np.int64)
    pNt = np.zeros(64)
    pAge = np.zeros(64)
    npd = 0
    pend = 0
    pstart = 0
    for i in range(30, n):
        a = atr[i]
        if not (a == a) or a <= 0:
            continue
        while pend < P and pconf[pend] <= i:
            pend += 1
        while pstart < pend and ppos[pstart] < i - W:
            pstart += 1
        # pending retests of earlier breakouts
        k = 0
        while k < npd:
            rm = False
            if i > pDead[k]:
                rm = True
            elif pD[k] > 0:
                if l[i] <= pL[k] + 0.25 * a and l[i] >= pL[k] - 0.25 * a and c[i] > pL[k]:
                    if n2 < cap:
                        o2[n2, 0] = i
                        o2[n2, 1] = 1
                        o2[n2, 2] = pNt[k]
                        o2[n2, 3] = pAge[k]
                        n2 += 1
                    rm = True
                elif c[i] < pL[k] - 0.5 * a:
                    rm = True
            else:
                if h[i] >= pL[k] - 0.25 * a and h[i] <= pL[k] + 0.25 * a and c[i] < pL[k]:
                    if n2 < cap:
                        o2[n2, 0] = i
                        o2[n2, 1] = -1
                        o2[n2, 2] = pNt[k]
                        o2[n2, 3] = pAge[k]
                        n2 += 1
                    rm = True
                elif c[i] > pL[k] + 0.5 * a:
                    rm = True
            if rm:
                npd -= 1
                pL[k] = pL[npd]
                pD[k] = pD[npd]
                pDead[k] = pDead[npd]
                pNt[k] = pNt[npd]
                pAge[k] = pAge[npd]
            else:
                k += 1
        rng = h[i] - l[i]
        bS = -1.0
        bSa = 0.0
        bR = -1.0
        bRa = 0.0
        bU = -1.0
        bUa = 0.0
        bUL = 0.0
        bD = -1.0
        bDa = 0.0
        bDL = 0.0
        for k in range(pstart, pend):
            p = pprice[k]
            c_sup = l[i] <= p + 0.2 * a and c[i] > p - 0.25 * a
            c_res = h[i] >= p - 0.2 * a and c[i] < p + 0.25 * a
            c_bu = c[i] >= p - 0.2 * a and c[i - 1] < p + 0.55 * a
            c_bd = c[i] <= p + 0.2 * a and c[i - 1] > p - 0.55 * a
            if not (c_sup or c_res or c_bu or c_bd):
                continue
            s = 0.0
            m = 0
            for q in range(pstart, pend):
                if abs(pprice[q] - p) <= 0.25 * a:
                    s += pprice[q]
                    m += 1
            M = s / m
            nt = 0
            last = -100
            first = -1
            j0 = max(i - W, 0)
            for j in range(j0, i):
                if h[j] >= M - 0.15 * a and l[j] <= M + 0.15 * a and j - last >= 5:
                    nt += 1
                    last = j
                    if first < 0:
                        first = j
            age = float(i - first) if first >= 0 else 0.0
            if rng > 0 and nt >= 2:
                if l[i] <= M + 0.15 * a and c[i] > M and c[i - 1] > M and c[i] >= l[i] + 0.5 * rng and nt > bS:
                    bS = nt
                    bSa = age
                if h[i] >= M - 0.15 * a and c[i] < M and c[i - 1] < M and c[i] <= l[i] + 0.5 * rng and nt > bR:
                    bR = nt
                    bRa = age
            if nt >= 3:
                if c[i] >= M + 0.3 * a and c[i - 1] < M + 0.3 * a and nt > bU:
                    bU = nt
                    bUa = age
                    bUL = M
                if c[i] <= M - 0.3 * a and c[i - 1] > M - 0.3 * a and nt > bD:
                    bD = nt
                    bDa = age
                    bDL = M
        if bS >= 0 and n1 < cap:
            o1[n1, 0] = i
            o1[n1, 1] = 1
            o1[n1, 2] = bS
            o1[n1, 3] = bSa
            n1 += 1
        if bR >= 0 and n1 < cap:
            o1[n1, 0] = i
            o1[n1, 1] = -1
            o1[n1, 2] = bR
            o1[n1, 3] = bRa
            n1 += 1
        if bU >= 0:
            if n3 < cap:
                o3[n3, 0] = i
                o3[n3, 1] = 1
                o3[n3, 2] = bU
                o3[n3, 3] = bUa
                n3 += 1
            if npd < 64:
                pL[npd] = bUL
                pD[npd] = 1
                pDead[npd] = i + 10
                pNt[npd] = bU
                pAge[npd] = bUa
                npd += 1
        if bD >= 0:
            if n3 < cap:
                o3[n3, 0] = i
                o3[n3, 1] = -1
                o3[n3, 2] = bD
                o3[n3, 3] = bDa
                n3 += 1
            if npd < 64:
                pL[npd] = bDL
                pD[npd] = -1
                pDead[npd] = i + 10
                pNt[npd] = bD
                pAge[npd] = bDa
                npd += 1
    return o1[:n1], o2[:n2], o3[:n3]


@njit(cache=True)
def retest_kernel(h, l, c, atr, bu, Lu, bd, Ld, cap):
    """breakout flags with the level at breakout time -> retest events (as in level_kernel)."""
    n = len(c)
    out = np.empty((cap, 2))
    no = 0
    pL = np.zeros(64)
    pD = np.zeros(64, dtype=np.int64)
    pDead = np.zeros(64, dtype=np.int64)
    npd = 0
    for i in range(1, n):
        a = atr[i]
        if not (a == a):
            continue
        k = 0
        while k < npd:
            rm = False
            if i > pDead[k]:
                rm = True
            elif pD[k] > 0:
                if l[i] <= pL[k] + 0.25 * a and l[i] >= pL[k] - 0.25 * a and c[i] > pL[k]:
                    if no < cap:
                        out[no, 0] = i
                        out[no, 1] = 1
                        no += 1
                    rm = True
                elif c[i] < pL[k] - 0.5 * a:
                    rm = True
            else:
                if h[i] >= pL[k] - 0.25 * a and h[i] <= pL[k] + 0.25 * a and c[i] < pL[k]:
                    if no < cap:
                        out[no, 0] = i
                        out[no, 1] = -1
                        no += 1
                    rm = True
                elif c[i] > pL[k] + 0.5 * a:
                    rm = True
            if rm:
                npd -= 1
                pL[k] = pL[npd]
                pD[k] = pD[npd]
                pDead[k] = pDead[npd]
            else:
                k += 1
        if npd < 64:
            if bu[i]:
                pL[npd] = Lu[i]
                pD[npd] = 1
                pDead[npd] = i + 10
                npd += 1
            if bd[i] and npd < 64:
                pL[npd] = Ld[i]
                pD[npd] = -1
                pDead[npd] = i + 10
                npd += 1
    return out[:no]


@njit(cache=True)
def profile_levels(h, l, v, use_vol, win, step, nb):
    n = len(h)
    VAL = np.full(n, np.nan)
    VAH = np.full(n, np.nan)
    POC = np.full(n, np.nan)
    for t in range(win, n, step):
        lo = h[t - 1]
        hi = l[t - 1]
        for j in range(t - win, t):
            if l[j] < lo:
                lo = l[j]
            if h[j] > hi:
                hi = h[j]
        if hi <= lo:
            continue
        bw = (hi - lo) / nb
        hist = np.zeros(nb)
        for j in range(t - win, t):
            b0 = int((l[j] - lo) / bw)
            b1 = int((h[j] - lo) / bw)
            if b0 > nb - 1:
                b0 = nb - 1
            if b1 > nb - 1:
                b1 = nb - 1
            w = v[j] if use_vol else 1.0
            sh = w / (b1 - b0 + 1)
            for b in range(b0, b1 + 1):
                hist[b] += sh
        poc = 0
        tot = 0.0
        for b in range(nb):
            tot += hist[b]
            if hist[b] > hist[poc]:
                poc = b
        if tot <= 0:
            continue
        inc = hist[poc]
        lb = poc
        hb = poc
        while inc < 0.7 * tot:
            up = hist[hb + 1] if hb + 1 < nb else -1.0
            dn = hist[lb - 1] if lb - 1 >= 0 else -1.0
            if up < 0 and dn < 0:
                break
            if up >= dn:
                hb += 1
                inc += up
            else:
                lb -= 1
                inc += dn
        e = min(t + step, n)
        for k in range(t, e):
            VAL[k] = lo + lb * bw
            VAH[k] = lo + (hb + 1) * bw
            POC[k] = lo + (poc + 0.5) * bw
    return VAL, VAH, POC


@njit(cache=True)
def sim_paths(h, l, c, o, atr, e, d, px, risk, hzs):
    n = len(c)
    N = len(e)
    nh = len(hzs)
    unm = np.full((N, nh), np.nan)
    runner = np.full(N, np.nan)
    mg = np.full(N, np.nan)
    hold = np.full(N, np.nan)
    for t in range(N):
        e0 = e[t]
        dd = d[t]
        p = px[t]
        rk = risk[t]
        stop0 = p - dd * rk
        # --- unmanaged with a 1R stop, and runner
        stopped = False
        sR = 0.0
        run_done = False
        cens = False
        for b in range(120):
            i = e0 + b
            if i >= n:
                cens = True
                break
            if not stopped:
                hit = False
                fill = 0.0
                if dd > 0:
                    if b > 0 and o[i] <= stop0:
                        hit = True
                        fill = o[i]
                    elif l[i] <= stop0:
                        hit = True
                        fill = stop0
                else:
                    if b > 0 and o[i] >= stop0:
                        hit = True
                        fill = o[i]
                    elif h[i] >= stop0:
                        hit = True
                        fill = stop0
                if hit:
                    stopped = True
                    sR = dd * (fill - p) / rk
                    if b < 55 and not run_done:
                        runner[t] = 0.0
                        run_done = True
                elif (not run_done) and b < 55:
                    tg = (h[i] - p) if dd > 0 else (p - l[i])
                    if tg >= 3.0 * rk:
                        runner[t] = 1.0
                        run_done = True
            for q in range(nh):
                if b + 1 == hzs[q]:
                    unm[t, q] = sR if stopped else dd * (c[i] - p) / rk
            if b == 54 and not run_done:
                runner[t] = 0.0
                run_done = True
        # --- managed: 1R stop, chandelier 3 ATR from highest close after +1R touched, 120 bars
        cur = stop0
        active = False
        hh = p
        done = False
        for b in range(120):
            i = e0 + b
            if i >= n:
                break
            hit = False
            fill = 0.0
            if dd > 0:
                if b > 0 and o[i] <= cur:
                    hit = True
                    fill = o[i]
                elif l[i] <= cur:
                    hit = True
                    fill = cur
            else:
                if b > 0 and o[i] >= cur:
                    hit = True
                    fill = o[i]
                elif h[i] >= cur:
                    hit = True
                    fill = cur
            if hit:
                mg[t] = dd * (fill - p) / rk
                hold[t] = b + 1
                done = True
                break
            if dd > 0:
                if c[i] > hh:
                    hh = c[i]
                if h[i] >= p + rk:
                    active = True
                if active and atr[i] == atr[i]:
                    tr = hh - 3.0 * atr[i]
                    if tr > cur:
                        cur = tr
            else:
                if c[i] < hh:
                    hh = c[i]
                if l[i] <= p - rk:
                    active = True
                if active and atr[i] == atr[i]:
                    tr = hh + 3.0 * atr[i]
                    if tr < cur:
                        cur = tr
            if b == 119:
                mg[t] = dd * (c[i] - p) / rk
                hold[t] = 120
                done = True
    return unm, runner, mg, hold


# ------------------------------------------------------------------------------------------ helpers
def spaced(i, d, gap=GAP):
    """keep events with >= gap bars since the last kept event of the same direction."""
    keep = np.zeros(len(i), bool)
    last = {1: -10**9, -1: -10**9}
    order = np.argsort(i, kind="stable")
    for k in order:
        if i[k] - last[int(d[k])] >= gap:
            keep[k] = True
            last[int(d[k])] = i[k]
    return keep


def jump_flags(c, h, l, e):
    n = len(c)
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.abs(np.log(c[1:] / c[:-1]))
        rg = np.log(h / l)
    bad = np.r_[False, np.nan_to_num(lr, nan=9.0, posinf=9.0) > 0.40] | (np.nan_to_num(rg, nan=9.0, posinf=9.0) > 0.69) \
        | ~(np.isfinite(c) & (c > 0))
    cs = np.r_[0, np.cumsum(bad)]
    hi_i = np.minimum(e + 120, n - 1)
    return (cs[hi_i + 1] - cs[e]) > 0


def pivot_lists_entry(h, l, k=5):
    ph = ind.pivot_high(h, k, k, 0)
    pl = ind.pivot_low(l, k, k, 0)
    conf, pos, pr_ = [], [], []
    for arr in (ph, pl):
        idx = np.flatnonzero(~np.isnan(arr))
        conf.append(idx)
        pos.append(idx - k)
        pr_.append(arr[idx])
    conf, pos, pr_ = np.concatenate(conf), np.concatenate(pos), np.concatenate(pr_)
    o = np.argsort(conf, kind="stable")
    return conf[o].astype(np.int64), pos[o].astype(np.int64), pr_[o].astype(np.float64)


def pivot_lists_signal(S, E):
    ph = ind.pivot_high(S.h, 3, 2, 0)
    pl = ind.pivot_low(S.l, 3, 2, 0)
    conf, pos, pr_ = [], [], []
    for arr in (ph, pl):
        q = np.flatnonzero(~np.isnan(arr))
        ci = np.searchsorted(E.close_ts, S.close_ts[q], side="left")          # first entry bar closed at/after the confirm bar close
        pp = np.searchsorted(E.ts, S.ts[q - 2], side="left")
        conf.append(ci)
        pos.append(pp)
        pr_.append(arr[q])
    conf, pos, pr_ = np.concatenate(conf), np.concatenate(pos), np.concatenate(pr_)
    o = np.argsort(conf, kind="stable")
    return conf[o].astype(np.int64), pos[o].astype(np.int64), pr_[o].astype(np.float64)


def read_script_signals(pair, keys):
    d = S1 / "trades" / f"pair={pair}" / "config=01"
    out = []
    for f in sorted(d.glob("*.parquet")):
        stem = re.match(r"part-(.+)-\d{5}\.parquet", f.name).group(1)
        t = pd.read_parquet(f, columns=["series_row", "sig_idx", "direction", "unit"])
        t = t[t.unit == 1]
        t["stem"] = stem
        mi = pd.MultiIndex.from_arrays([t.stem, t.series_row])
        t = t[mi.isin(keys)]
        if len(t):
            out.append(t[["stem", "series_row", "sig_idx", "direction"]])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["stem", "series_row", "sig_idx", "direction"])


# ------------------------------------------------------------------------------------------ per series
def series_events(ixrow, sp, grp, thr, rng, sc):
    pair = pr.PAIRS[sp["pair"]]
    end_ts = int(sp["t_train_end"])
    arrs = data.row_arrays(sp["stem"], ixrow, end_ts)
    assert int(arrs[0][-1]) < end_ts, "leakage: source bar at/after train end"
    E, S = pr.build_pair(arrs, sp["stem"], ixrow["region"], ixrow["asset_class"], pair)
    n = len(E)
    assert n == int(sp["i_train_end"]) and int(E.ts[-1]) < end_ts
    o, h, l, c, v = E.o, E.h, E.l, E.c, E.v
    lo = int(sp["i_warm"])
    hi = n
    mid = (int(sp["t_warm"]) + end_ts) // 2
    atr = ind.atr(h, l, c, 14)
    atr100 = ind.atr(h, l, c, 100)
    ema20, emaF, emaS = ind.ema(c, 20), ind.ema(c, 50), ind.ema(c, 200)
    cls = grp
    base_sr, base_ema, base_sl = (float(x) for x in profile_for(cls, ixrow["symbol"]))
    # signal timeframe (closed bars only)
    Sc = S.c
    atrS = ind.atr(S.h, S.l, S.c, 14)
    emaS50 = ind.ema(Sc, 50)
    jv = np.searchsorted(S.close_ts, E.close_ts, side="right") - 1
    jj = np.maximum(jv, 0)
    okm = jv >= 53
    mom = np.where(okm, (Sc[jj] - Sc[np.maximum(jv - 50, 0)]) / atrS[jj], np.nan)
    g1 = {1: mom >= thr, -1: -mom >= thr}
    gv = {1: mom, -1: -mom}
    sig_up = okm & (Sc[jj] > emaS50[jj]) & (emaS50[jj] > emaS50[np.maximum(jv - 3, 0)])
    sig_dn = okm & (Sc[jj] < emaS50[jj]) & (emaS50[jj] < emaS50[np.maximum(jv - 3, 0)])
    htf = {1: sig_up, -1: sig_dn}
    stack = {1: g1[1] & (emaF > emaS) & sig_up, -1: g1[-1] & (emaF < emaS) & sig_dn}
    # strict regime (as R2)
    adx = ind.dmi(h, l, c, 14, 14)[2]
    sumtr = ind.rsum(ind.tr(h, l, c, True), 14)
    tick = costs.tick_for(grp, ixrow["symbol"], ixrow["min_tick_obs"])
    rng14 = np.maximum(ind.highest(h, 14) - ind.lowest(l, 14), float(tick))
    with np.errstate(divide="ignore", invalid="ignore"):
        chop = 100.0 * np.log10(sumtr / rng14) / np.log10(14.0)
    box = ind.highest(h, 20) - ind.lowest(l, 20)
    isChop = (box < atr * 2.5) | ((chop >= 61.5) & (adx < 20))
    slope = np.r_[np.full(5, np.nan), emaS[5:] - emaS[:-5]]
    emaHalf = atr * base_ema
    sBull = (emaF > emaS) & (slope >= -atr * 0.05) & (c >= emaS - emaHalf * 1.15) & ~isChop
    sBear = (emaF < emaS) & (slope <= atr * 0.05) & (c <= emaS + emaHalf * 1.15) & ~isChop
    regime = {1: sBull, -1: sBear}
    valid = np.zeros(n, bool)
    valid[lo:n - 1] = np.isfinite(atr[lo:n - 1]) & (atr[lo:n - 1] > 0) & np.isfinite(emaS[lo:n - 1])
    rng_ = h - l
    ev = []          # (mod, var, i, d, nt, age, depth, emat)

    def add(mod, var, i, d, nt=None, age=None, depth=None, emat=None, space=True):
        i = np.asarray(i, np.int64)
        d = np.asarray(d, np.int64)
        m = (i >= lo) & (i <= n - 2) & valid[np.clip(i, 0, n - 1)]
        i, d = i[m], d[m]
        ex = [None if x is None else np.asarray(x)[m] for x in (nt, age, depth, emat)]
        if space and len(i):
            k = spaced(i, d)
            i, d = i[k], d[k]
            ex = [None if x is None else x[k] for x in ex]
        if len(i) == 0:
            return
        z = np.full(len(i), np.nan)
        ev.append(pd.DataFrame(dict(mod=mod, var=var, i=i, d=d, nt=z if ex[0] is None else ex[0], age=z if ex[1] is None else ex[1],
                                    depth=z if ex[2] is None else ex[2], emat=z if ex[3] is None else ex[3])))
    # ---------------- E1 / E2 / E2b
    for var, pl in (("a", pivot_lists_entry(h, l, 5)), ("b", pivot_lists_signal(S, E))):
        o1, o2, o3 = level_kernel(h, l, c, atr, pl[0], pl[1], pl[2], 300, 100000)
        if len(o1):
            add("E1", var, o1[:, 0], o1[:, 1], o1[:, 2], o1[:, 3])
        if len(o2):
            add("E2", var, o2[:, 0], o2[:, 1], o2[:, 2], o2[:, 3])
        if len(o3):
            add("E2b", var, o3[:, 0], o3[:, 1], o3[:, 2], o3[:, 3])
    # ---------------- E3 squeeze breakout
    hh20, ll20 = ind.highest(h, 20), ind.lowest(l, 20)
    r20 = hh20 - ll20
    r100 = ind.highest(h, 100) - ind.lowest(l, 100)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = r20 / r100
    rk = fs.percentrank(np.nan_to_num(ratio, nan=1e9), 250)
    sq = np.r_[False, rk[:-1] <= 20]            # squeeze state of the PREVIOUS bar
    hp = np.r_[np.nan, hh20[:-1]]
    lp = np.r_[np.nan, ll20[:-1]]
    ii = np.arange(n)
    up = sq & (c > hp)
    dn = sq & (c < lp)
    add("E3", "", np.r_[ii[up], ii[dn]], np.r_[np.ones(up.sum()), -np.ones(dn.sum())])
    # ---------------- E4 momentum pullback
    hh20p = np.r_[np.nan, ind.highest(h, 20)[:-1]]
    ll20p = np.r_[np.nan, ind.lowest(l, 20)[:-1]]
    pbl = np.r_[np.full(3, np.nan), ind.lowest(l, 3)[2:-1]]          # min low of bars i-3..i-1
    pbh = np.r_[np.full(3, np.nan), ind.highest(h, 3)[2:-1]]
    band_hi, band_lo = np.maximum(ema20, emaF), np.minimum(ema20, emaF)
    bhp, blp = np.r_[np.nan, band_hi[:-1]], np.r_[np.nan, band_lo[:-1]]
    e50p = np.r_[np.nan, emaF[:-1]]
    h1, l1, c1 = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]], np.r_[np.nan, c[:-1]]
    h2, l2 = np.r_[np.full(2, np.nan), h[:-2]], np.r_[np.full(2, np.nan), l[:-2]]
    with np.errstate(invalid="ignore"):
        depL = (hh20p - pbl) / np.r_[np.nan, atr[:-1]]
        depS = (pbh - ll20p) / np.r_[np.nan, atr[:-1]]
        e4L = g1[1] & (depL >= 1.0) & (pbl <= bhp) & (pbl >= blp - 0.25 * atr) & (c > h1) & (c1 <= h2)
        e4S = g1[-1] & (depS >= 1.0) & (pbh >= blp) & (pbh <= bhp + 0.25 * atr) & (c < l1) & (c1 >= l2)
        emL = np.where(pbl <= e50p, 50, 20)
        emS = np.where(pbh >= e50p, 50, 20)
    add("E4", "", np.r_[ii[e4L], ii[e4S]], np.r_[np.ones(e4L.sum()), -np.ones(e4S.sum())],
        depth=np.r_[depL[e4L], depS[e4S]], emat=np.r_[emL[e4L], emS[e4S]])
    # ---------------- E5 volume / time-at-price profile
    hasvol = bool(np.mean(v[lo:] > 0) >= 0.5) if n > lo else False
    VAL, VAH, POC = profile_levels(h, l, v.astype(np.float64), hasvol, 100, 5, 30)
    c1p = c1
    with np.errstate(invalid="ignore"):
        upr = (l <= VAL + 0.15 * atr) & (c > VAL) & (c1p > VAL) & (c >= l + 0.5 * rng_) & sBull
        dnr = (h >= VAH - 0.15 * atr) & (c < VAH) & (c1p < VAH) & (c <= l + 0.5 * rng_) & sBear
        bu = (c >= VAH + 0.3 * atr) & (c1p < VAH + 0.3 * atr)
        bd = (c <= VAL - 0.3 * atr) & (c1p > VAL - 0.3 * atr)
    add("E5", "rej" + ("V" if hasvol else "T"), np.r_[ii[upr], ii[dnr]], np.r_[np.ones(upr.sum()), -np.ones(dnr.sum())])
    rt = retest_kernel(h, l, c, atr, np.nan_to_num(bu), VAH, np.nan_to_num(bd), VAL, 100000)
    if len(rt):
        add("E5", "rt" + ("V" if hasvol else "T"), rt[:, 0], rt[:, 1])
    # ---------------- E6 exhaustion dip
    sR = ind.percent_r(h, l, c, 21, 7, False)
    lR = ind.percent_r(h, l, c, 112, 3, False)
    dOS = (sR <= -80) & (lR <= -80)
    dOB = (sR >= -20) & (lR >= -20)
    bsOS, bsOB = ind.barssince(dOS), ind.barssince(dOB)
    sR1 = np.r_[np.nan, sR[:-1]]
    with np.errstate(invalid="ignore"):
        e6L = sBull & (bsOS <= 3) & (sR > sR1) & (c > h1)
        e6S = sBear & (bsOB <= 3) & (sR < sR1) & (c < l1)
    add("E6", "", np.r_[ii[e6L], ii[e6S]], np.r_[np.ones(e6L.sum()), -np.ones(e6S.sum())])
    # ---------------- E7 liquidity sweep
    if sp["pair"] == "1W-1D":
        key = (E.ts // DAY + 3) // 7
    else:
        key = E.ts // DAY
    dfk = pd.DataFrame({"k": key, "h": h, "l": l})
    g = dfk.groupby("k", sort=True).agg(hh=("h", "max"), ll=("l", "min"))
    g["phh"], g["pll"] = g.hh.shift(1), g.ll.shift(1)
    pdl = g.pll.reindex(key).values
    pdh = g.phh.reindex(key).values
    pl_ = ind.pivot_low(l, 5, 5, 0)
    ph_ = ind.pivot_high(h, 5, 5, 0)
    swl = pd.Series(pl_).ffill().values
    swh = pd.Series(ph_).ffill().values
    with np.errstate(invalid="ignore"):
        for var, lvlL, lvlH in (("period", pdl, pdh), ("swing", swl, swh)):
            sL = (l <= lvlL - 0.1 * atr) & (c > lvlL) & sig_up
            sS = (h >= lvlH + 0.1 * atr) & (c < lvlH) & sig_dn
            add("E7", var, np.r_[ii[sL], ii[sS]], np.r_[np.ones(sL.sum()), -np.ones(sS.sum())])
    # ---------------- E8 NR7 / inside bar inside G1
    rmin7 = ind.lowest(rng_, 7)
    nr7 = np.r_[False, ((rng_ <= rmin7) & (rng_ > 0.1 * atr))[:-1]]
    inside_at = np.r_[False, (h[1:] < h[:-1]) & (l[1:] > l[:-1]) & (rng_[1:] > 0.1 * atr[1:])]
    inside = np.r_[False, inside_at[:-1]]
    for var, pat in (("nr7", nr7), ("inside", inside)):
        with np.errstate(invalid="ignore"):
            eL = pat & g1[1] & (c > h1)
            eS = pat & g1[-1] & (c < l1)
        add("E8", var, np.r_[ii[eL], ii[eS]], np.r_[np.ones(eL.sum()), -np.ones(eS.sum())])
    mods = pd.concat(ev, ignore_index=True) if ev else pd.DataFrame(columns=["mod", "var", "i", "d", "nt", "age", "depth", "emat"])
    # ---------------- confirmation counts (E1, E2, E3, E4, E5, E6, E7, E8; E2b excluded)
    cm = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]
    fire = {d_: np.zeros((len(cm), n), bool) for d_ in (1, -1)}
    for k, m in enumerate(cm):
        s_ = mods[mods["mod"] == m]
        for d_ in (1, -1):
            fire[d_][k, s_.i.values[s_.d.values == d_]] = True
    combo = []
    for d_ in (1, -1):
        f = fire[d_]
        w = f.copy()
        w[:, 1:] |= f[:, :-1]
        w[:, 2:] |= f[:, :-2]
        last3 = w
        cnt = last3.sum(0)
        at_bar = f.any(0)
        idx = np.flatnonzero(at_bar & (cnt >= 1))
        idx = idx[(idx >= lo) & (idx <= n - 2) & valid[idx]]
        if len(idx):
            df = pd.DataFrame(dict(mod="COMBO", var=np.minimum(cnt[idx], 3).astype(int).astype(str), i=idx, d=d_,
                                   nt=np.nan, age=np.nan, depth=np.nan, emat=np.nan))
            for k, m in enumerate(cm):
                df["f_" + m] = last3[k, idx].astype(float)
            combo.append(df)
    # ---------------- benchmarks
    with np.errstate(invalid="ignore", divide="ignore"):
        extn = {1: (c - emaF) / atr, -1: (emaF - c) / atr}      # signed extension from EMA50 in ATR (>0 = stretched with the trade)
    bench = []
    for d_ in (1, -1):
        with np.errstate(invalid="ignore"):
            trg = (c > h1) if d_ > 0 else (c < l1)                              # one-bar continuation trigger
            brk = (c > hp) if d_ > 0 else (c < lp)                              # close beyond the prior 20-bar extreme
            pin = ((c >= l + 0.5 * rng_) & (c > c1)) if d_ > 0 else ((c <= l + 0.5 * rng_) & (c < c1))   # bar-shape of a rejection
        trg, brk, pin = np.nan_to_num(trg).astype(bool), np.nan_to_num(brk).astype(bool), np.nan_to_num(pin).astype(bool)
        pools = {"B": np.flatnonzero(valid & regime[d_]), "C": np.flatnonzero(valid & g1[d_]),
                 "D": np.flatnonzero(valid & stack[d_]), "E": np.flatnonzero(valid & g1[d_] & trg),
                 "F": np.flatnonzero(valid & regime[d_] & trg), "H": np.flatnonzero(valid & brk),
                 "H1": np.flatnonzero(valid & brk & g1[d_]), "P": np.flatnonzero(valid & pin),
                 "P1": np.flatnonzero(valid & pin & g1[d_]),
                 "X": np.flatnonzero(valid & g1[d_] & (extn[d_] <= 2.0)), "XT": np.flatnonzero(valid & g1[d_] & (extn[d_] <= 2.0) & trg)}
        for nme, pool in pools.items():
            if len(pool):
                ii_ = rng.choice(pool, size=NB)
                bench.append(pd.DataFrame(dict(mod="BENCH", var=nme, i=ii_, d=d_, nt=np.nan, age=np.nan, depth=np.nan, emat=np.nan)))
    if sc is not None and len(sc):
        bench.append(pd.DataFrame(dict(mod="BENCH", var="A", i=sc.sig_idx.values.astype(np.int64), d=sc.direction.values.astype(np.int64),
                                       nt=np.nan, age=np.nan, depth=np.nan, emat=np.nan)))
    allev = pd.concat([x for x in [mods] + combo + bench if len(x)], ignore_index=True)
    allev = allev[(allev.i >= lo) & (allev.i <= n - 2)].reset_index(drop=True)
    meta = dict(nbars=hi - lo, has_vol=hasvol)
    if len(allev) == 0:
        return allev, meta
    i = allev.i.values.astype(np.int64)
    d = allev.d.values.astype(np.float64)
    e = i + 1
    px = o[e]
    a = atr[i]
    stopL = np.minimum(l[i] - 0.5 * a, px - 1.5 * a)
    stopS = np.maximum(h[i] + 0.5 * a, px + 1.5 * a)
    risk = np.where(d > 0, px - stopL, stopS - px)
    rloS = ind.lowest(l, 6)
    rhiS = ind.highest(h, 6)
    slBuf = atr * base_sl * 1.05
    rs = np.where(d > 0, px - (rloS[i] - slBuf[i]), (rhiS[i] + slBuf[i]) - px)
    rs = np.where(np.isfinite(rs) & (rs > 0), rs, np.nan)
    ok = np.isfinite(risk) & (risk > 0) & np.isfinite(px)
    hz = np.array([13, 21, 55], np.int64)
    unm, runner, mg, hold = sim_paths(h, l, c, o, atr, e, d, px, np.where(ok, risk, 1.0), hz)
    rs2 = np.where(np.isnan(rs), 1.0, rs)
    _, _, mg_s, _ = sim_paths(h, l, c, o, atr, e, d, px, rs2, hz)
    mg_s = np.where(np.isnan(rs), np.nan, mg_s)
    spec = costs.make_spec(ixrow["region"], ixrow["asset_class"], ixrow["symbol"], ixrow["min_tick_obs"], sp["t_warm"], end_ts)
    cost = spec.round_turn(px, atr=a)
    allev["clr13"], allev["clr21"], allev["clr55"] = unm[:, 0], unm[:, 1], unm[:, 2]
    allev["runner3"] = runner
    allev["mg"] = mg
    allev["hold"] = hold
    allev["cost_r"] = cost / risk
    allev["mg_s"] = mg_s
    allev["cost_r_s"] = cost / rs
    allev["risk_atr"] = risk / a
    allev["srisk_atr"] = rs / a
    allev["g1"] = np.where(d > 0, g1[1][i], g1[-1][i])
    allev["g1val"] = np.where(d > 0, gv[1][i], gv[-1][i])
    allev["stack"] = np.where(d > 0, stack[1][i], stack[-1][i])
    allev["regime"] = np.where(d > 0, regime[1][i], regime[-1][i])
    allev["ext"] = np.where(d > 0, extn[1][i], extn[-1][i])
    with np.errstate(invalid="ignore", divide="ignore"):
        allev["atr_ratio"] = atr[i] / atr100[i]
        allev["ema200_slope"] = d * (emaS[i] - emaS[np.maximum(i - 20, 0)]) / a
    allev["half"] = np.where(E.ts[e] < mid, 1, 2).astype(np.int8)
    allev["jump"] = jump_flags(c, h, l, e)
    allev["valid"] = ok
    allev["stem"], allev["series_row"], allev["pair"], allev["grp"] = sp["stem"], sp["series_row"], sp["pair"], grp
    allev["hasvol"] = hasvol
    return allev, meta


def build(limit=0, pairs=None):
    TMP.mkdir(parents=True, exist_ok=True)
    sp = pd.read_parquet(SPLITS)
    sp = sp[sp.eligible & (sp.region == "world") & sp.pair.isin(pairs or PAIRS)].copy()
    sp["grp"] = [costs.cost_class(r, a, s) for r, a, s in zip(sp.region, sp.asset_class, sp.symbol)]
    sp = sp[sp.grp.isin(GRPS)]
    rng = np.random.default_rng(20261201)
    t0 = time.time()
    meta = json.loads((S1 / "run_meta.json").read_text())
    ser_rows = []
    for pair in (pairs or PAIRS):
        s = sp[sp.pair == pair].sort_values(["stem", "row"])
        if limit:
            s = s.groupby("grp").head(limit)
        keys = set(zip(s.stem, s.row))
        script = read_script_signals(pair, keys)
        sg = {k_: g_ for k_, g_ in script.groupby(["stem", "series_row"], sort=False)}
        parts, k = [], 0
        for r in s.itertuples():
            ixrow = data.load_index(r.stem).iloc[int(r.row)]
            spd = r._asdict()
            spd["series_row"] = int(r.row)
            ev, m = series_events(ixrow, spd, r.grp, G1T[pair], rng, sg.get((r.stem, int(r.row))))
            ser_rows.append(dict(stem=r.stem, series_row=int(r.row), pair=pair, grp=r.grp, nbars=m["nbars"], hasvol=m["has_vol"]))
            if len(ev):
                parts.append(ev)
            k += 1
            if k % 300 == 0:
                print(pair, k, len(s), f"{time.time()-t0:.0f}s", flush=True)
        if parts:
            pd.concat(parts, ignore_index=True).to_parquet(TMP / f"events_{pair}.parquet", index=False)
    pd.DataFrame(ser_rows).to_parquet(TMP / "series.parquet", index=False)
    (OUT / "build_meta.json").write_text(json.dumps(dict(run_id=RUN, wall=round(time.time() - t0, 1), g1=G1T, nb=NB,
                                                         data_hashes={k_: v[0][:8] for k_, v in meta["data_hashes"].items()}), indent=1))
    print("build done", time.time() - t0)


if __name__ == "__main__":
    st = sys.argv[1] if len(sys.argv) > 1 else "all"
    if st in ("build", "all"):
        pr_ = os.environ.get("PAIRS")
        build(int(os.environ.get("LIMIT", "0")), pr_.split(",") if pr_ else None)
    if st in ("tables", "all"):
        import research.entries_r3_tables as T
        T.main()
    if st in ("figs", "all"):
        import research.entries_r3_tables as T
        T.figs()
