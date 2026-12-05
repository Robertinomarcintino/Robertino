# -*- coding: utf-8 -*-
"""Plain-Python reference of V1..V4 (addendum 17): a bar-by-bar event loop with explicit position and pending-order state, written from the addendum text and NOT from kernel.py / signals.py (no numba,
no numpy rolling windows, no pandas). Used by the tests: its trades must equal the fast implementation's on real bars. Slow (pure Python): meant for a few thousand bars."""
from __future__ import annotations

import math

from . import defs as D

NAN = float("nan")


def isfin(x):
    return x == x and x not in (math.inf, -math.inf)


def ref_ema(c, span):
    """pandas ewm(span, adjust=False, min_periods=span) written out (including its normalisation by old + new weight, so that the values are bit-identical)."""
    a = 2.0 / (span + 1.0)
    out = [NAN] * len(c)
    avg = NAN
    for i, x in enumerate(c):
        if i == 0:
            avg = x
        else:
            old = 1.0 - a
            avg = (old * avg + a * x) / (old + a)
        if i >= span - 1:
            out[i] = avg
    return out


def window(x, lo, hi, fn):
    """fn over x[lo..hi] (inclusive) or NaN when lo < 0."""
    if lo < 0:
        return NAN
    return fn(x[lo:hi + 1])


def ref_trades(v, o, h, l, c, sp, ok, A, max_bars=None):
    """List of trades (dicts sig_i, side, ie, ix, fill, dist, exit_px, reason) of definition v on one instrument."""
    n = len(c)
    P = D.DEFS[v]
    mb = int(max_bars if max_bars is not None else P["max_bars"])
    o, h, l, c, sp, A = ([float(x) for x in a] for a in (o, h, l, c, sp, A))
    ok = [bool(x) for x in ok]
    if v == "V2":
        e200 = ref_ema(c, P["ema"])
    if v == "V3":
        e9, e21, e200 = ref_ema(c, P["fast"]), ref_ema(c, P["slow"]), ref_ema(c, P["ema"])
    out = []
    pos = None            # dict(side, ie, fill, stop, dist, kend, stop_ent, kind, xe, sig_i)
    pend = None           # (bar, side, sig_i, stop_px or None, order price or None)
    for k in range(n):
        # ---- the open of bar k
        if pos is not None and pos["xe"] == k:
            px = o[k] if pos["side"] > 0 else o[k] + sp[k]
            out.append(_done(pos, k, px, D.R_XC))
            pos = None
        if pend is not None and pend[0] == k and pos is None:
            _, side, si, spx, order = pend
            a = A[si]
            if isfin(a) and a > 0 and ok[k]:
                fill = None
                stop_ent = False
                if order is not None:
                    if h[k] + sp[k] >= order:
                        fill = max(order, o[k] + sp[k])
                        stop_ent = True
                else:
                    fill = o[k] + sp[k] if side > 0 else o[k]
                if fill is not None:
                    if spx is None:
                        dist = P["stop_a"] * a
                        stop = fill - side * dist
                    else:
                        stop = spx
                        dist = side * (fill - stop)
                    if dist > 0:
                        pos = {"side": side, "ie": k, "fill": fill, "stop": stop, "dist": dist, "kend": k + mb - 1, "stop_ent": stop_ent, "kind": D.R_STOP, "xe": -1, "sig_i": si}
        pend = None
        # ---- inside bar k
        if pos is not None:
            s = pos["side"]
            hit = None
            if s > 0:
                if o[k] <= pos["stop"] and not (pos["stop_ent"] and k == pos["ie"]):
                    hit = (o[k], D.R_GAP)
                elif l[k] <= pos["stop"]:
                    hit = (pos["stop"], pos["kind"])
            else:
                ao = o[k] + sp[k]
                if ao >= pos["stop"] and not (pos["stop_ent"] and k == pos["ie"]):
                    hit = (ao, D.R_GAP)
                elif h[k] + sp[k] >= pos["stop"]:
                    hit = (pos["stop"], pos["kind"])
            if hit is None and k == pos["kend"]:
                hit = (c[k] if s > 0 else c[k] + sp[k], D.R_TIME)
            if hit is None and v == "V4" and k == pos["ie"]:
                if h[k] - l[k] > 0.0 and (c[k] - l[k]) / (h[k] - l[k]) >= P["up_frac"]:
                    hit = (c[k] if s > 0 else c[k] + sp[k], D.R_UPPER)
            if hit is not None:
                out.append(_done(pos, k, hit[0], hit[1]))
                pos = None
            else:
                if v == "V2":
                    lo20 = window(l, k - 20, k - 1, min)
                    hi20 = window(h, k - 20, k - 1, max)
                    if pos["xe"] < 0 and ((s > 0 and c[k] < lo20) or (s < 0 and c[k] > hi20)):
                        pos["xe"] = k + 1
                if v == "V3":
                    up, dn = _cross(e9, e21, k)
                    if pos["xe"] < 0 and ((s > 0 and dn) or (s < 0 and up)):
                        pos["xe"] = k + 1
                if v == "V1":
                    lo10 = window(l, k - P["n_trail"] + 1, k, min)
                    if isfin(lo10) and lo10 > pos["stop"]:
                        pos["stop"] = lo10
                        pos["kind"] = D.R_TRAIL
        # ---- the close of bar k: signals for bar k + 1 (only when flat, or when the position leaves at the next open)
        flat = pos is None or pos["xe"] == k + 1
        if not flat or k + 1 > n - 1:
            continue
        a = A[k]
        if not (isfin(a) and a > 0):
            continue
        if v == "V1":
            hh = window(h, k - P["n_entry"] + 1, k, max)
            if isfin(hh):
                pend = (k + 1, 1, k, None, hh)
        elif v == "V2":
            hi20 = window(h, k - 20, k - 1, max)
            lo20 = window(l, k - 20, k - 1, min)
            if isfin(e200[k]):
                if isfin(hi20) and c[k] > hi20 and c[k] > e200[k]:
                    pend = (k + 1, 1, k, None, None)
                elif isfin(lo20) and c[k] < lo20 and c[k] < e200[k]:
                    pend = (k + 1, -1, k, None, None)
        elif v == "V3":
            up, dn = _cross(e9, e21, k)
            if isfin(e200[k]):
                if up and c[k] > e200[k]:
                    pend = (k + 1, 1, k, None, None)
                elif dn and c[k] < e200[k]:
                    pend = (k + 1, -1, k, None, None)
        elif v == "V4":
            if h[k] - l[k] > 0.0 and (c[k] - l[k]) / (h[k] - l[k]) <= P["low_frac"]:
                pend = (k + 1, 1, k, l[k] - P["stop_a"] * a, None)
    return out


def _cross(f, s, k):
    """(up, down) cross at close k: fast above slow now and not above at the previous close (up); mirror (down). Needs the four values."""
    if k < 1 or not (isfin(f[k]) and isfin(s[k]) and isfin(f[k - 1]) and isfin(s[k - 1])):
        return False, False
    return (f[k] > s[k] and f[k - 1] <= s[k - 1]), (f[k] < s[k] and f[k - 1] >= s[k - 1])


def _done(pos, k, px, reason):
    return {"sig_i": pos["sig_i"], "side": pos["side"], "ie": pos["ie"], "ix": k, "fill": pos["fill"], "dist": pos["dist"], "exit_px": px, "reason": reason}
