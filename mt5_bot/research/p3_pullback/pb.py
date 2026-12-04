# -*- coding: utf-8 -*-
"""Programme addendum 3, sections 3ai (pullback in a daily trend, H1) and 3aj (breakout from the trend template, D1): gates, legs, signals and the kernel.

Everything is long-side code; the short side is the same code on the mirrored series (o, h, l, c -> -o, -l, -h, -c), so the mirror is exact by construction.
The kernel ``core_pb`` follows the stage-3 conventions of ``core._core`` / ``sloped._core_sl`` (bid bars, ask on long entry and short exits, stop before target,
floor 0.5 A, skip 4 A, D-035 entry test) and adds two exits that the others lack: a per-signal flag exit 'at the open after a flagged close' (3aj)."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_backward import features as Fe
from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable

# ---- 3ai constants (addendum 3)
LEG_MIN_A = 2.0                     # H - L at least 2 A (A at the confirmation of H)
ZONES = ((0.382, 0.5), (0.5, 0.618), (0.618, 0.79))      # retracement from H, half-open [lo, hi)
STOP_BEYOND_A = 0.25
MAX_LEG_BARS = 48
VOL_X, VOL_N = 1.5, 20
WIN_MIN = (7 * 60, 18 * 60)         # signal bar opens 07:00 .. 17:59 UTC
GATES, TARGETS, VOLS = ("GM", "GA", "G0"), ("TH", "T2"), ("V0", "V1")
ZNAMES = ("Z1", "Z2", "Z3")


# ------------------------------------------------------------------------------------------ indicators
def sma(x, n):
    return pd.Series(x).rolling(n, min_periods=n).mean().to_numpy()


def adx_di(h, l, c, n=14):
    """(ADX, +DI, -DI), Wilder."""
    up = np.r_[np.nan, h[1:] - h[:-1]]
    dn = np.r_[np.nan, l[:-1] - l[1:]]
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pdm[0] = mdm[0] = np.nan
    atr_ = Fe.wilder(Fe.true_range(h, l, c), n)
    pdi = 100.0 * Fe.wilder(pdm, n) / atr_
    mdi = 100.0 * Fe.wilder(mdm, n) / atr_
    with np.errstate(divide="ignore", invalid="ignore"):
        dx = 100.0 * np.abs(pdi - mdi) / (pdi + mdi)
    adx = pd.Series(dx).ewm(alpha=1.0 / n, adjust=False, min_periods=n, ignore_na=True).mean().to_numpy()
    return adx, pdi, mdi


def daily_gates(h, l, c) -> dict:
    """Gates per daily bar, evaluated at that bar's close (bools; NaN comparisons are False).
    GM (trend template, simple averages of closes): close above SMA150 and SMA200; SMA150 above SMA200; SMA200 above its value 20 bars earlier; SMA50 above SMA150 and SMA200;
    close above SMA50; close at least 25% above the 250-bar low (lowest daily low); close no more than 25% below the 250-bar high (highest daily high); RSI(14) at least 50.
    Shorts: every condition mirrored (close at least 25% below the 250-bar high, no more than 25% above the 250-bar low, RSI at most 50).
    GA: ADX(14) above 30 with +DI above -DI (shorts: -DI above +DI)."""
    h, l, c = (np.asarray(x, np.float64) for x in (h, l, c))
    s50, s150, s200 = sma(c, 50), sma(c, 150), sma(c, 200)
    s200_20 = np.r_[np.full(20, np.nan), s200[:-20]] if len(s200) > 20 else np.full(len(s200), np.nan)
    lo250 = pd.Series(l).rolling(250, min_periods=250).min().to_numpy()
    hi250 = pd.Series(h).rolling(250, min_periods=250).max().to_numpy()
    rsi = Fe.rsi_wilder(c, 14)
    adx, pdi, mdi = adx_di(h, l, c)
    with np.errstate(invalid="ignore"):
        gm_up = (c > s150) & (c > s200) & (s150 > s200) & (s200 > s200_20) & (s50 > s150) & (s50 > s200) & (c > s50) & (c >= 1.25 * lo250) & (c >= 0.75 * hi250) & (rsi >= 50)
        gm_dn = (c < s150) & (c < s200) & (s150 < s200) & (s200 < s200_20) & (s50 < s150) & (s50 < s200) & (c < s50) & (c <= 0.75 * hi250) & (c <= 1.25 * lo250) & (rsi <= 50)
        ga_up = (adx > 30) & (pdi > mdi)
        ga_dn = (adx > 30) & (mdi > pdi)
    return {"GM": (gm_up, gm_dn), "GA": (ga_up, ga_dn)}


def gate_at_bars(daily_flag: np.ndarray, kd: np.ndarray) -> np.ndarray:
    """Gate value at each chart bar = value at the last daily bar that CLOSED before the chart bar opened (kd from trend.completed_index); False when none."""
    return np.where(kd >= 0, daily_flag[np.where(kd >= 0, kd, 0)], False)


def volume_ratio_ok(tv: np.ndarray, x: float = VOL_X, n: int = VOL_N, strict: bool = False) -> np.ndarray:
    """tick volume of the bar >= x times the mean of the n bars BEFORE it (all n needed)."""
    s = pd.Series(np.asarray(tv, np.float64))
    m = s.shift(1).rolling(n, min_periods=n).mean().to_numpy()
    with np.errstate(invalid="ignore"):
        return (tv > x * m) if strict else (tv >= x * m)


# ------------------------------------------------------------------------------------------ 3ai: legs and zone candidates (long-side code)
@nb.njit(cache=True)
def _up_candidates(o, h, l, c, A, swh, swl, winok, vol1, cap):
    """Up-legs and, for every bar of a leg's life that is a candidate signal bar (opens in the window, bullish, body larger than the two tails together, retracement in a zone),
    one row. Returns (leg_id, bar, zone 1..3, lowest low since H, H, A at the bar, vol1 at the bar, leg k, leg H, leg L)."""
    n = len(c)
    cl = np.empty(cap, np.int64)
    cb = np.empty(cap, np.int64)
    cz = np.empty(cap, np.int64)
    cll = np.empty(cap)
    cH = np.empty(cap)
    cA = np.empty(cap)
    cv = np.empty(cap, np.bool_)
    lk = np.empty(n // 2 + 4, np.int64)
    lH = np.empty(n // 2 + 4)
    lL = np.empty(n // 2 + 4)
    nc = 0
    nl = 0
    pl1 = -1
    pl1v = 0.0
    mh1 = -1e300
    pl2 = -1
    pl2v = 0.0
    mh2 = -1e300
    for k in range(n):
        if pl1 >= 0 and h[k] > mh1:
            mh1 = h[k]
        if pl2 >= 0 and h[k] > mh2:
            mh2 = h[k]
        if swl[k] == swl[k]:
            p = k - 3
            pl2 = pl1
            pl2v = pl1v
            mh2 = mh1
            pl1 = p
            pl1v = swl[k]
            m_ = -1e300
            for q in range(p, k + 1):
                if h[q] > m_:
                    m_ = h[q]
            mh1 = m_
        if swh[k] == swh[k]:
            p = k - 3
            H = swh[k]
            if pl1 >= 0 and pl1 < p:
                Lv = pl1v
                mh = mh1
            elif pl2 >= 0 and pl2 < p:
                Lv = pl2v
                mh = mh2
            else:
                continue
            a = A[k]
            if not (a > 0.0) or not np.isfinite(a):
                continue
            if H - Lv < 2.0 * a or mh > H:
                continue
            ll = 1e300
            for q in range(p + 1, k + 1):
                if l[q] < ll:
                    ll = l[q]
            end = min(n - 1, k + 47)
            lid = nl
            lk[nl] = k
            lH[nl] = H
            lL[nl] = Lv
            nl += 1
            for b in range(k, end + 1):
                if c[b] < Lv or h[b] > H:
                    break
                if b > k and l[b] < ll:
                    ll = l[b]
                r = (H - ll) / (H - Lv)
                if r >= 0.79:
                    break
                z = 0
                if r >= 0.382 and r < 0.5:
                    z = 1
                elif r >= 0.5 and r < 0.618:
                    z = 2
                elif r >= 0.618:
                    z = 3
                if z == 0 or not winok[b] or not (c[b] > o[b]):
                    continue
                if not ((c[b] - o[b]) > (h[b] - c[b]) + (o[b] - l[b])):
                    continue
                if not (A[b] > 0.0) or not np.isfinite(A[b]) or nc >= cap:
                    continue
                cl[nc] = lid
                cb[nc] = b
                cz[nc] = z
                cll[nc] = ll
                cH[nc] = H
                cA[nc] = A[b]
                cv[nc] = vol1[b]
                nc += 1
    return cl[:nc], cb[:nc], cz[:nc], cll[:nc], cH[:nc], cA[:nc], cv[:nc], lk[:nl], lH[:nl], lL[:nl]


def candidates(o, h, l, c, A, winok, vol1, mirror: bool) -> dict:
    """Candidate rows in the original price space. mirror=True: the code runs on the mirrored series (short side) and the prices are mapped back."""
    o, h, l, c = (np.ascontiguousarray(x, np.float64) for x in (o, h, l, c))
    if mirror:
        o, h, l, c = -o, -l, -h, -c
    swh, swl = core.swing_known(h, l)
    cap = 12 * len(c) + 100
    lid, b, z, ll, H, a, v, lk, lH, lL = _up_candidates(o, h, l, c, np.ascontiguousarray(A, np.float64), swh, swl, np.ascontiguousarray(winok), np.ascontiguousarray(vol1), cap)
    sgn = -1.0 if mirror else 1.0
    return {"leg": lid, "bar": b, "zone": z, "extreme": sgn * ll, "target": sgn * H, "A": a, "vol1": v, "side": np.full(len(b), -1 if mirror else 1, np.int64),
            "leg_k": lk, "leg_H": sgn * lH, "leg_L": sgn * lL}


def build_signals_ai(cand_up: dict, cand_dn: dict, gate_up, gate_dn, zone: int, vol: str, target: str) -> dict:
    """Signals of one definition. gate_up / gate_dn: bool per chart bar (long needs gate_up, short gate_dn; G0: all True). First qualifying bar per leg."""
    rows = []
    for cd, g, sd in ((cand_up, gate_up, 1), (cand_dn, gate_dn, -1)):
        m = (cd["zone"] == zone) & g[cd["bar"]]
        if vol == "V1":
            m &= cd["vol1"]
        idx = np.nonzero(m)[0]
        if not len(idx):
            continue
        _, first = np.unique(cd["leg"][idx], return_index=True)       # candidates are ordered by leg, then bar: the first index per leg is its first bar
        idx = idx[first]
        stop = cd["extreme"][idx] - sd * STOP_BEYOND_A * cd["A"][idx]
        rows.append((cd["bar"][idx], np.full(len(idx), sd, np.int64), stop, cd["target"][idx], cd["A"][idx]))
    if not rows:
        z0 = np.zeros(0)
        return _sig(z0.astype(np.int64), z0.astype(np.int64), z0, z0, z0, target)
    i, sd, stop, tg, A = (np.concatenate(x) for x in zip(*rows))
    o = np.argsort(i, kind="stable")
    return _sig(i[o], sd[o], stop[o], tg[o], A[o], target)


def _sig(i, side, sprice, ntgt, A, target) -> dict:
    m = len(i)
    return {"i": i.astype(np.int64), "side": side.astype(np.int64), "sprice": sprice.astype(np.float64), "sdist": np.full(m, np.nan), "A": A.astype(np.float64),
            "tmode": np.full(m, 1 if target == "TH" else 2, np.int64), "tval": np.full(m, np.nan if target == "TH" else 2.0), "ntgt": ntgt.astype(np.float64) if target == "TH" else np.full(m, np.nan),
            "maxb": np.full(m, MAX_LEG_BARS, np.int64), "xmode": np.zeros(m, np.int64)}


def definitions_ai() -> list:
    return [(g, z, t, v) for g in GATES for z in ZNAMES for t in TARGETS for v in VOLS]


def variant_id_ai(d, tf, track, group) -> str:
    return "PBK-%s-%s-%s-%s-%s-%s:%s" % (d[0], d[1], d[2], d[3], tf, track, group)


def rules_text_ai(d) -> str:
    g, z, t, v = d
    gt = {"GM": "daily gate GM (trend template with simple averages of closes: close above SMA150 and SMA200, SMA150 above SMA200, SMA200 above its value 20 daily bars earlier, SMA50 above SMA150 and SMA200, "
                "close above SMA50, close at least 25% above the 250-bar low, close no more than 25% below the 250-bar high, RSI(14) at least 50; shorts mirrored)",
          "GA": "daily gate GA (ADX(14) above 30 and +DI above -DI; shorts -DI above +DI)", "G0": "no daily gate, both sides"}[g]
    zt = {"Z1": "38.2% to 50%", "Z2": "50% to 61.8%", "Z3": "61.8% to 79%"}[z]
    tg = {"TH": "target the swing high H (short: the swing low)", "T2": "target 2 R"}[t]
    vv = {"V0": "any tick volume", "V1": "tick volume of the signal bar at least 1.5 times the mean of the 20 bars before it"}[v]
    return ("S3ai | H1 | %s, from the last completed daily bar before the chart bar opened | leg: swing high H confirmed 3 bars after it forms (3 bars each side, as s3ae), latest confirmed swing low L before it, "
            "H - L at least 2 A (A at the confirmation of H), no high above H since L; alive from the confirmation until a close below L, a high above H, or 48 bars | zone: lowest low since H, signal bar included, "
            "retracement from H in [%s) | signal: bar opens 07:00-17:59 UTC, closes above its open, body larger than its two tails together; first such bar per leg; buy at the next open; stop = lowest low since H - 0.25 A | "
            "%s; closed after 48 bars at the latest | %s | longs after up-legs in an up gate, shorts after down-legs in a down gate (mirror) | one position per instrument and definition, kernel floor 0.5 A, skip 4 A, "
            "stop before target, spread of the entry hour (D-035), commission | D-046, D-034, loader rules v5 | cm-mt5-0.1" % (gt, zt, tg, vv))


# ------------------------------------------------------------------------------------------ 3aj
def build_signals_aj(h, c, tv, A, gm_up_own: np.ndarray, gate: str, vol: str) -> dict:
    """Daily close above the highest high of the 20 bars before it; buy at the next open; stop 2 ATR(14) below the entry (distance 2 A of the signal bar from the actual fill); target 3 R;
    closed at the next open after a close below SMA50 (flag exit). gate GM: the bar's own template gate (long) at its close; vol V1: tick volume above 1.5 times the mean of the 20 bars before it."""
    h, c = np.asarray(h, np.float64), np.asarray(c, np.float64)
    hh = pd.Series(h).shift(1).rolling(20, min_periods=20).max().to_numpy()
    with np.errstate(invalid="ignore"):
        m = c > hh
    if gate == "GM":
        m &= gm_up_own
    if vol == "V1":
        m &= volume_ratio_ok(tv, strict=True)
    m &= np.isfinite(A) & (A > 0)
    i = np.nonzero(m)[0].astype(np.int64)
    k = len(i)
    return {"i": i, "side": np.ones(k, np.int64), "sprice": np.full(k, np.nan), "sdist": 2.0 * A[i], "A": A[i].astype(np.float64), "tmode": np.full(k, 2, np.int64), "tval": np.full(k, 3.0),
            "ntgt": np.full(k, np.nan), "maxb": np.full(k, 10 ** 9, np.int64), "xmode": np.full(k, 2, np.int64)}


def exit_flag_aj(c) -> np.ndarray:
    s = sma(c, 50)
    with np.errstate(invalid="ignore"):
        return c < s


def definitions_aj() -> list:
    return [(g, v) for g in ("GM", "NG") for v in ("V1", "V0")]


def variant_id_aj(d, tf, track, group) -> str:
    return "TPL-%s-%s-%s-%s:%s" % (d[0], d[1], tf, track, group)


def rules_text_aj(d) -> str:
    g, v = d
    return ("S3aj | D1 | long only | signal: daily close above the highest high of the 20 bars before it | buy at the next open | stop 2 x ATR(14) of the signal bar below the actual fill | target 3 R | "
            "closed at the next open after a close below SMA50 (the entry bar's close counts) | gate: %s | volume: %s | one position per instrument, kernel floor 0.5 A, skip 4 A, stop before target, "
            "spread (D-035), commission | D-046, D-034, loader rules v5 | cm-mt5-0.1" %
            ("GM of s3ai at the signal bar's close (own daily bars)" if g == "GM" else "none",
             "signal bar tick volume above 1.5 times the mean of the 20 bars before it" if v == "V1" else "any"))


# ------------------------------------------------------------------------------------------ kernel
@nb.njit(cache=True)
def _core_pb(o, h, l, c, sp, ok, flag, sig_i, side, sprice, sdist, tmode, tval, ntgt, A, maxb, xmode, floor_a, skip_a,
             status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, tgt_px):
    n = len(o)
    free_from = 0
    for s in range(len(sig_i)):
        i = sig_i[s]
        d = side[s]
        status[s] = core.ST_OK
        if i < free_from:
            status[s] = core.ST_BLOCKED
            continue
        if i < 0 or i + 1 > n - 1:
            status[s] = core.ST_NOBAR
            continue
        a = A[s]
        if not (a > 0.0) or not np.isfinite(a) or (d != 1 and d != -1):
            status[s] = core.ST_BAD
            continue
        j = i + 1
        if not ok[j]:
            status[s] = core.ST_SPREAD
            continue
        fill = o[j] + sp[j] if d > 0 else o[j]
        if np.isfinite(sdist[s]):
            raw = sdist[s]
            dopen = raw
        else:
            S = sprice[s]
            if not np.isfinite(S):
                status[s] = core.ST_BAD
                continue
            raw = fill - S if d > 0 else S - fill
            dopen = o[j] - S if d > 0 else S - o[j]
        if dopen > skip_a * a:
            status[s] = core.ST_FAR
            continue
        dd = raw
        fl = False
        if raw < floor_a * a:
            dd = floor_a * a
            fl = True
        stop = fill - dd if d > 0 else fill + dd
        if tmode[s] == 1:
            tgt = ntgt[s]
            if not np.isfinite(tgt):
                status[s] = core.ST_NOTGT
                continue
            if (d > 0 and tgt <= fill) or (d < 0 and tgt >= fill):
                status[s] = core.ST_BEHIND
                continue
        else:
            tgt = fill + d * tval[s] * dd
        start = j
        kend = start + maxb[s] - 1
        if kend > n - 1 and xmode[s] == 0:
            kend = kend       # the loop below stops at n - 1; no exit then = incomplete
        k = start
        done = False
        while k <= kend and k <= n - 1:
            xpx = 0.0
            rs = core.RS_NONE
            ex = k
            if d > 0:
                if o[k] <= stop:
                    xpx = o[k]
                    rs = core.RS_GAP
                elif l[k] <= stop:
                    xpx = stop
                    rs = core.RS_STOP
                elif h[k] >= tgt:
                    xpx = tgt
                    rs = core.RS_TARGET
            else:
                ao = o[k] + sp[k]
                if ao >= stop:
                    xpx = ao
                    rs = core.RS_GAP
                elif h[k] + sp[k] >= stop:
                    xpx = stop
                    rs = core.RS_STOP
                elif l[k] + sp[k] <= tgt:
                    xpx = tgt
                    rs = core.RS_TARGET
            if rs == core.RS_NONE:
                if xmode[s] == 2 and flag[k]:
                    if k + 1 <= n - 1:
                        xpx = o[k + 1] if d > 0 else o[k + 1] + sp[k + 1]
                        rs = core.RS_TIME
                        ex = k + 1
                    else:
                        break
                elif k == kend:
                    xpx = c[k] if d > 0 else c[k] + sp[k]
                    rs = core.RS_TIME
            if rs != core.RS_NONE:
                i_ent[s] = start
                i_exit[s] = ex
                fill_px[s] = fill
                stop0[s] = fill - d * dd
                dist[s] = dd
                exit_px[s] = xpx
                reason[s] = rs
                floored[s] = fl
                tgt_px[s] = tgt
                free_from = ex
                done = True
                break
            k += 1
        if not done:
            status[s] = core.ST_INCOMPLETE
            free_from = n


def run_pb(o, h, l, c, sp, ok, flag, sg: dict, floor_a: float = core.FLOOR_A, skip_a: float = core.SKIP_A) -> dict:
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    flag = writable(flag, np.bool_)
    m = len(sg["i"])
    r = {"status": np.zeros(m, np.int8), "i_ent": np.full(m, -1, np.int64), "i_exit": np.full(m, -1, np.int64), "fill": np.full(m, np.nan), "stop0": np.full(m, np.nan),
         "dist": np.full(m, np.nan), "exit_px": np.full(m, np.nan), "reason": np.zeros(m, np.int8), "floored": np.zeros(m, np.bool_), "tgt_px": np.full(m, np.nan)}
    _core_pb(o, h, l, c, sp, ok, flag, writable(sg["i"], np.int64), writable(sg["side"], np.int64), writable(sg["sprice"], np.float64), writable(sg["sdist"], np.float64),
             writable(sg["tmode"], np.int64), writable(sg["tval"], np.float64), writable(sg["ntgt"], np.float64), writable(sg["A"], np.float64), writable(sg["maxb"], np.int64),
             writable(sg["xmode"], np.int64), float(floor_a), float(skip_a), r["status"], r["i_ent"], r["i_exit"], r["fill"], r["stop0"], r["dist"], r["exit_px"], r["reason"], r["floored"], r["tgt_px"])
    return r
