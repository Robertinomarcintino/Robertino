# -*- coding: utf-8 -*-
"""Signals and stop inputs of the owner's strategy CZ-3.4, ported rule by rule into own Python (programme v1.27 s3u).

Every series is computed from CLOSED bars only; the higher-timeframe values of a chart bar come from the PREVIOUS completed higher-timeframe bar
(HTF bar k - 1 for a chart bar inside HTF bar k). Conventions of the source's platform that the port keeps (numbered decisions in findings.md):
 - EMA starts at the first value (no seed average); RMA (ATR, DMI, ADX) starts with the mean of its first n values; windows (highest, lowest, sum,
   mean) are undefined before n bars; an undefined value makes every comparison with it false.
 - ATR(14) = RMA of the true range, the true range of the first bar is high - low.
 - A swing (pivot) accepts ties (the bar equals the extreme of its window), as the screening kernel (``core.swing_known``).
Nothing here reads the simulator state: signals, grades, cooldown and zone list do not depend on whether a position is open."""
from __future__ import annotations

import math

import numba as nb
import numpy as np

# constants of the source, unchanged
ATR_LEN = 14
EMA_FAST, EMA_SLOW = 50, 200
CHOP_THRESH, ADX_CHOP = 61.5, 20.0
PR_SHORT, PR_SHORT_SM, PR_LONG, PR_LONG_SM, EXH = 21, 7, 112, 3, 20
COOLDOWN = 10
MAX_ZONES = 16
HTF_LEFT, HTF_RIGHT = 3, 2
STEP = {"M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}
HTF_OF = {"M15": "H4", "H1": "D1", "H4": "D1", "D1": "W1"}
HTF_SECONDS = {"H4": 14400, "D1": 86400, "W1": 7 * 86400}


# ------------------------------------------------------------------------------------------ primitives
@nb.njit(cache=True)
def ema_nan(x, n):
    a = 2.0 / (n + 1.0)
    out = np.full(len(x), np.nan)
    prev = np.nan
    for i in range(len(x)):
        v = x[i]
        if v != v:
            continue
        if prev != prev:
            prev = v
        else:
            prev = a * v + (1.0 - a) * prev
        out[i] = prev
    return out


@nb.njit(cache=True)
def rma_nan(x, n):
    """RMA with the mean of the first n consecutive valid values as seed."""
    m = len(x)
    out = np.full(m, np.nan)
    run = 0
    s = 0.0
    prev = np.nan
    for i in range(m):
        v = x[i]
        if v != v:
            run = 0
            s = 0.0
            prev = np.nan
            continue
        if prev == prev:
            prev = (v + (n - 1.0) * prev) / n
            out[i] = prev
        else:
            run += 1
            s += v
            if run == n:
                prev = s / n
                out[i] = prev
    return out


@nb.njit(cache=True)
def roll_max(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        b = x[i]
        ok = b == b
        for k in range(i - n + 1, i):
            v = x[k]
            if v != v:
                ok = False
                break
            if v > b:
                b = v
        if ok:
            out[i] = b
    return out


@nb.njit(cache=True)
def roll_min(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        b = x[i]
        ok = b == b
        for k in range(i - n + 1, i):
            v = x[k]
            if v != v:
                ok = False
                break
            if v < b:
                b = v
        if ok:
            out[i] = b
    return out


@nb.njit(cache=True)
def roll_sum(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        s = 0.0
        ok = True
        for k in range(i - n + 1, i + 1):
            v = x[k]
            if v != v:
                ok = False
                break
            s += v
        if ok:
            out[i] = s
    return out


@nb.njit(cache=True)
def bars_since(cond):
    m = len(cond)
    out = np.full(m, -1, np.int64)
    last = -1
    for i in range(m):
        if cond[i]:
            last = i
        if last >= 0:
            out[i] = i - last
    return out


def shift(x, k=1):
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def true_range(h, l, c, handle_na=True):
    pc = shift(c)
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    tr[0] = (h[0] - l[0]) if handle_na else np.nan
    return tr


def atr14(h, l, c):
    return rma_nan(true_range(h, l, c), ATR_LEN)


def dmi_adx(h, l, c, n=14):
    up = h - shift(h)
    dn = shift(l) - l
    with np.errstate(invalid="ignore"):
        pdm = np.where(np.isnan(up), np.nan, np.where((up > dn) & (up > 0), up, 0.0))
        mdm = np.where(np.isnan(dn), np.nan, np.where((dn > up) & (dn > 0), dn, 0.0))
    trur = rma_nan(true_range(h, l, c, handle_na=False), n)
    with np.errstate(invalid="ignore", divide="ignore"):
        plus = 100.0 * rma_nan(pdm, n) / trur
        minus = 100.0 * rma_nan(mdm, n) / trur
    plus, minus = _fixnan(plus), _fixnan(minus)
    s = plus + minus
    with np.errstate(invalid="ignore", divide="ignore"):
        dx = np.abs(plus - minus) / np.where(s == 0, 1.0, s)
    return plus, minus, 100.0 * rma_nan(dx, n)


def _fixnan(x):
    x = x.copy()
    last = np.nan
    for i in range(len(x)):
        if x[i] == x[i]:
            last = x[i]
        else:
            x[i] = last
    return x


def pivot_high(h, left, right):
    """value at bar j = h[j - right] when that bar equals the maximum of h[j-right-left .. j] (ties count), else NaN."""
    return _pivot(h, left, right, True)


def pivot_low(l, left, right):
    return _pivot(l, left, right, False)


@nb.njit(cache=True)
def _pivot_nb(x, left, right, is_high):
    m = len(x)
    out = np.full(m, np.nan)
    for j in range(left + right, m):
        c = j - right
        v = x[c]
        ok = v == v
        if ok:
            for k in range(c - left, j + 1):
                w = x[k]
                if w != w or (is_high and w > v) or ((not is_high) and w < v):
                    ok = False
                    break
        if ok:
            out[j] = v
    return out


def _pivot(x, left, right, is_high):
    return _pivot_nb(np.ascontiguousarray(x, np.float64), left, right, is_high)


# ------------------------------------------------------------------------------------------ higher timeframe
def htf_key(t, htf: str):
    t = np.asarray(t, np.int64)
    if htf == "W1":
        return (t // 86400 + 3) // 7          # weeks start on Monday (day 0 of the epoch is a Thursday)
    return t // HTF_SECONDS[htf]


def weekly_from_daily(t, o, h, l, c):
    """W1 bars from real D1 bars (Monday-based weeks of the server calendar): open of the first day, extremes, close of the last day. Bar time = key * 7 d."""
    k = htf_key(t, "W1")
    first = np.concatenate(([0], np.nonzero(np.diff(k) != 0)[0] + 1))
    last = np.concatenate((first[1:] - 1, [len(k) - 1]))
    return (k[first] * 7 * 86400 - 3 * 86400, o[first], np.maximum.reduceat(h, first), np.minimum.reduceat(l, first), c[last])


def htf_series(chart_t, htf_name, ht, ho, hh, hl, hc):
    """Per chart bar: the higher-timeframe values of the previous completed HTF bar (all arrays of length n_chart, NaN where none):
    pivot high / low price and the time of the pivot bar (the pivot of bar p is visible from HTF bar p + 3), and the ATR(14) of that previous bar.
    The HTF bar of a chart bar is the last HTF bar whose period key is <= the chart bar's key."""
    n = len(chart_t)
    ph = pivot_high(hh, HTF_LEFT, HTF_RIGHT)
    pl = pivot_low(hl, HTF_LEFT, HTF_RIGHT)
    at = atr14(hh, hl, hc)
    # value seen on HTF bar k = the series at bar k - 1 (the [1] of the source)
    ph1, pl1, at1 = shift(ph), shift(pl), shift(at)
    tpiv = np.asarray(ht, np.float64)
    ph_t = np.where(np.isnan(ph1), np.nan, shift(tpiv, 1 + HTF_RIGHT))          # time of bar k - 1 - right
    pl_t = np.where(np.isnan(pl1), np.nan, shift(tpiv, 1 + HTF_RIGHT))
    kh = htf_key(ht, htf_name)
    kc = htf_key(chart_t, htf_name)
    idx = np.searchsorted(kh, kc, side="right") - 1
    ok = idx >= 0
    ii = np.where(ok, idx, 0)

    def pick(a):
        return np.where(ok, a[ii], np.nan)
    own = ok & (kh[ii] == kc)
    return {"ph": pick(ph1), "pl": pick(pl1), "ph_t": pick(ph_t), "pl_t": pick(pl_t), "atr": pick(at1), "has_own_bar": own}


# ------------------------------------------------------------------------------------------ zone list (SRZone array of the source)
@nb.njit(cache=True)
def zone_kernel(h, l, c, atr, mintick, ph, pl, ph_t, pl_t, hatr, srm, max_zones):
    n = len(c)
    inSup = np.zeros(n, np.bool_)
    inRes = np.zeros(n, np.bool_)
    supBot = np.full(n, np.nan)
    resTop = np.full(n, np.nan)
    brokeUp = np.zeros(n, np.bool_)
    brokeDn = np.zeros(n, np.bool_)
    floorV = np.full(n, np.nan)
    ceilV = np.full(n, np.nan)
    nz = np.zeros(n, np.int64)
    nreg = np.zeros(n, np.int64)
    nmerge = np.zeros(n, np.int64)
    zmid = np.zeros(max_zones)
    ztop = np.zeros(max_zones)
    zbot = np.zeros(max_zones)
    zstr = np.zeros(max_zones, np.int64)
    zin = np.zeros(max_zones, np.bool_)
    cnt = 0
    lastPh = -1.0
    lastPl = -1.0
    for i in range(n):
        a = atr[i]
        eff = hatr[i] if hatr[i] == hatr[i] else a * 2.5
        halfw = np.nan
        if a == a and eff == eff:
            halfw = min(eff * srm, a * 1.45)
        for side in range(2):
            lev = ph[i] if side == 0 else pl[i]
            tm = ph_t[i] if side == 0 else pl_t[i]
            last = lastPh if side == 0 else lastPl
            if lev == lev and tm == tm and tm != last and halfw == halfw:
                if side == 0:
                    lastPh = tm
                else:
                    lastPl = tm
                nTop = lev + halfw
                nBot = lev - halfw
                merged = False
                for k in range(cnt):
                    if nBot <= ztop[k] + halfw * 0.65 and nTop >= zbot[k] - halfw * 0.65:
                        newMid = (zmid[k] * zstr[k] + lev) / (zstr[k] + 1)
                        zmid[k] = newMid
                        ztop[k] = newMid + halfw * 1.15
                        zbot[k] = newMid - halfw * 1.15
                        zstr[k] += 2
                        merged = True
                        nmerge[i] += 1
                        break
                if not merged:
                    if cnt >= max_zones:
                        rem = 0
                        worst = 1e12
                        for k in range(cnt):
                            dp = abs(c[i] - zmid[k]) / max(a, mintick)
                            ks = zstr[k] * 20.0 - dp * 0.15
                            if ks < worst:
                                worst = ks
                                rem = k
                        for k in range(rem, cnt - 1):
                            zmid[k] = zmid[k + 1]
                            ztop[k] = ztop[k + 1]
                            zbot[k] = zbot[k + 1]
                            zstr[k] = zstr[k + 1]
                            zin[k] = zin[k + 1]
                        cnt -= 1
                    zmid[cnt] = lev
                    ztop[cnt] = nTop
                    zbot[cnt] = nBot
                    zstr[cnt] = 2
                    zin[cnt] = False
                    cnt += 1
                    nreg[i] += 1
        pc = c[i - 1] if i > 0 else np.nan
        for k in range(cnt):
            touched = h[i] >= zbot[k] and l[i] <= ztop[k]
            if touched and not zin[k]:
                zstr[k] += 1
                zin[k] = True
            elif not touched:
                zin[k] = False
            if touched and c[i] > zbot[k] and l[i] <= ztop[k]:
                inSup[i] = True
                supBot[i] = zbot[k] if supBot[i] != supBot[i] else min(supBot[i], zbot[k])
            if touched and c[i] < ztop[k] and h[i] >= zbot[k]:
                inRes[i] = True
                resTop[i] = ztop[k] if resTop[i] != resTop[i] else max(resTop[i], ztop[k])
            if c[i] > ztop[k] and pc <= ztop[k]:
                brokeUp[i] = True
                floorV[i] = zbot[k]
            if c[i] < zbot[k] and pc >= zbot[k]:
                brokeDn[i] = True
                ceilV[i] = ztop[k]
        nz[i] = cnt
    return inSup, inRes, supBot, resTop, brokeUp, brokeDn, floorV, ceilV, nz, nreg, nmerge


def grade(base, score, beyond_ema50, rising, adx):
    """Grade 4 (A+), 3 (A), 2 (B), 1 (C), 0 (none), as the source: the three-layer score 3 needs the close beyond the EMA50 (A, or A+ with rising volume; a score of
    3 with the close on the wrong side of the EMA50 gives NO grade: neither the B nor the C branch is reached), score 2 = B, score 1 = C when ADX >= 20."""
    g = np.zeros(len(base), np.int8)
    with np.errstate(invalid="ignore"):
        g[base & (score == 3) & beyond_ema50] = 3
        g[base & (score == 3) & beyond_ema50 & rising] = 4
        g[base & (score == 2)] = 2
        g[base & (score == 1) & (adx >= ADX_CHOP)] = 1
    return g


# ------------------------------------------------------------------------------------------ cooldown
@nb.njit(cache=True)
def cooldown(raw, cd):
    n = len(raw)
    out = np.zeros(n, np.int8)
    last = -999
    for i in range(n):
        if raw[i] > 0 and i - last >= cd:
            out[i] = raw[i]
            last = i
    return out


# ------------------------------------------------------------------------------------------ all features of one chart series
def compute(t, o, h, l, c, v, htf: dict, prof: tuple, mintick: float) -> dict:
    """Features of one instrument on its chart timeframe. ``htf`` from ``htf_series``; ``prof`` = (zone, EMA band, stop buffer) multipliers."""
    srm, emam, slm = prof
    n = len(c)
    f = {"t": t, "o": o, "h": h, "l": l, "c": c, "v": v, "mintick": mintick}
    atr = atr14(h, l, c)
    f["atr"] = atr
    emaF, emaS = ema_nan(c, EMA_FAST), ema_nan(c, EMA_SLOW)
    eh = atr * emam
    f.update(emaF=emaF, emaS=emaS, emaFU=emaF + eh, emaFL=emaF - eh, emaSU=emaS + eh * 1.15, emaSL=emaS - eh * 1.15)
    tr = true_range(h, l, c)
    sumtr = roll_sum(tr, 14)
    rng14 = np.maximum(roll_max(h, 14) - roll_min(l, 14), mintick)
    with np.errstate(invalid="ignore", divide="ignore"):
        chop_idx = 100.0 * np.log10(sumtr / rng14) / math.log10(14.0)
    box = roll_max(h, 20) - roll_min(l, 20)
    plus, minus, adx = dmi_adx(h, l, c)
    with np.errstate(invalid="ignore"):
        tight = box < atr * 2.5
        chop = tight | ((chop_idx >= CHOP_THRESH) & (adx < ADX_CHOP))
        slope = emaS - shift(emaS, 5)
        bullReg = (emaF > emaS) & (slope >= -atr * 0.05) & (c >= f["emaSL"])
        bearReg = (emaF < emaS) & (slope <= atr * 0.05) & (c <= f["emaSU"])
        touchF = (h >= f["emaFL"]) & (l <= f["emaFU"])
        touchS = (h >= f["emaSL"]) & (l <= f["emaSU"])
        bullEMA = ~chop & bullReg & ((touchF & (c > emaF)) | (touchS & (c > emaS)))
        bearEMA = ~chop & bearReg & ((touchF & (c < emaF)) | (touchS & (c < emaS)))
    f.update(adx=adx, chop_idx=chop_idx, chop=chop, bullReg=bullReg, bearReg=bearReg, touchF=touchF, touchS=touchS, bullEMA=bullEMA, bearEMA=bearEMA)

    def pct_r(ln):
        hh, ll = roll_max(h, ln), roll_min(l, ln)
        den = hh - ll
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(np.isnan(hh), np.nan, np.where(den != 0.0, 100.0 * (c - hh) / np.where(den == 0.0, 1.0, den), -50.0))
    sR = ema_nan(pct_r(PR_SHORT), PR_SHORT_SM)
    lR = ema_nan(pct_r(PR_LONG), PR_LONG_SM)
    with np.errstate(invalid="ignore"):
        dualOB = (sR >= -EXH) & (lR >= -EXH)
        dualOS = (sR <= -100 + EXH) & (lR <= -100 + EXH)
        bsDOB, bsDOS = bars_since(dualOB), bars_since(dualOS)
        bsFOB, bsFOS = bars_since(sR >= -EXH), bars_since(sR <= -100 + EXH)
        up, dn = sR > shift(sR), sR < shift(sR)
        bullExh = ((dualOS | ((bsDOS >= 0) & (bsDOS <= 3))) & up) | (bullReg & ((sR <= -100 + EXH) | ((bsFOS >= 0) & (bsFOS <= 2))) & up)
        bearExh = ((dualOB | ((bsDOB >= 0) & (bsDOB <= 3))) & dn) | (bearReg & ((sR >= -EXH) | ((bsFOB >= 0) & (bsFOB <= 2))) & dn)
    f.update(sR=sR, lR=lR, dualOB=dualOB, dualOS=dualOS, bullExh=bullExh, bearExh=bearExh)
    # candle and volume
    rng = np.maximum(h - l, mintick)
    body = np.abs(c - o)
    lowW = np.minimum(o, c) - l
    upW = h - np.maximum(o, c)
    pc = shift(c)
    with np.errstate(invalid="ignore"):
        meaningful = rng >= atr * 0.38
        bullRej = meaningful & (c >= l + rng * 0.56) & (((c > o) & (body >= rng * 0.28)) | (lowW >= rng * 0.45)) & (c > pc)
        bearRej = meaningful & (c <= h - rng * 0.56) & (((c < o) & (body >= rng * 0.28)) | (upW >= rng * 0.45)) & (c < pc)
        vv = np.asarray(v, np.float64)
        vsma = roll_sum(vv, 20) / 20.0
        hasVol = vv > 0
        rising = ~hasVol | ((vv > shift(vv)) & (vv >= vsma * 0.85))
    f.update(rng=rng, bullRej=bullRej, bearRej=bearRej, rising=rising)
    # zones
    zs = zone_kernel(h, l, c, atr, mintick, htf["ph"], htf["pl"], htf["ph_t"], htf["pl_t"], htf["atr"], srm, MAX_ZONES)
    inSup, inRes, supBot, resTop, brokeUp, brokeDn, floorV, ceilV, nz_, nreg, nmerge = zs
    f.update(inSup=inSup, inRes=inRes, supBot=supBot, resTop=resTop, brokeUp=brokeUp, brokeDn=brokeDn, floorV=floorV, ceilV=ceilV, n_zones=nz_, n_reg=nreg, n_merge=nmerge)
    # grades
    bullScore = inSup.astype(np.int8) + bullEMA.astype(np.int8) + bullExh.astype(np.int8)
    bearScore = inRes.astype(np.int8) + bearEMA.astype(np.int8) + bearExh.astype(np.int8)
    with np.errstate(invalid="ignore"):
        base_b = ~chop & bullReg & bullRej & bullEMA
        base_s = ~chop & bearReg & bearRej & bearEMA
        rawB = grade(base_b, bullScore, c > emaF, rising, adx)
        rawS = grade(base_s, bearScore, c < emaF, rising, adx)
    gB, gS = cooldown(rawB, COOLDOWN), cooldown(rawS, COOLDOWN)
    f.update(rawB=rawB, rawS=rawS, gradeB=gB, gradeS=gS)
    # stop inputs
    swH10 = roll_max(shift(h), 10)
    swL10 = roll_min(shift(l), 10)
    recL, recH = roll_min(l, 6), roll_max(h, 6)
    f.update(swH10=swH10, swL10=swL10, recL=recL, recH=recH, cpl=pivot_low(l, 2, 2), cph=pivot_high(h, 2, 2))
    buf = atr * slm
    with np.errstate(invalid="ignore"):
        slB = np.minimum(recL, np.where(np.isnan(supBot), recL, supBot)) - buf * np.where(gB <= 2, 1.05, 1.0)
        slS = np.maximum(recH, np.where(np.isnan(resTop), recH, resTop)) + buf * np.where(gS <= 2, 1.05, 1.0)
        bullBOS = (c > swH10) | brokeUp
        bearBOS = (c < swL10) | brokeDn
    f.update(slB=slB, slS=slS, bullBOS=bullBOS, bearBOS=bearBOS)
    return f


def mirror_view(f: dict, side: int) -> dict:
    """Arrays of the management code in the frame where the position is a long: side +1 identity; side -1 prices negated (p -> -p) with every
    upper / lower and high / low pair swapped. The source's short branch is the exact mirror image of its long branch."""
    if side > 0:
        return {"high": f["h"], "low": f["l"], "close": f["c"], "open": f["o"], "emaF": f["emaF"], "emaFU": f["emaFU"], "emaFL": f["emaFL"],
                "swH": f["swH10"], "swL": f["swL10"], "rec": f["recL"], "floor": f["floorV"], "inSR": f["inSup"], "rej": f["bullRej"],
                "dualOB": f["dualOB"], "cp": f["cpl"], "bos": f["bullBOS"], "opp": f["gradeS"], "rng": f["rng"]}
    return {"high": -f["l"], "low": -f["h"], "close": -f["c"], "open": -f["o"], "emaF": -f["emaF"], "emaFU": -f["emaFL"], "emaFL": -f["emaFU"],
            "swH": -f["swL10"], "swL": -f["swH10"], "rec": -f["recH"], "floor": -f["ceilV"], "inSR": f["inRes"], "rej": f["bearRej"],
            "dualOB": f["dualOS"], "cp": -f["cph"], "bos": f["bearBOS"], "opp": f["gradeB"], "rng": f["rng"]}
