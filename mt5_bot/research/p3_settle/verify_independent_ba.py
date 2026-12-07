# -*- coding: utf-8 -*-
"""s3ba: a SECOND, independent build of the trade engine (addendum 20, readings_3ba.txt).
Written differently from ba_lib.py on purpose: plain Python loops over the bars, session split by a loop, swings found by looking back bar by bar, 15-minute bars
by a dictionary, one trade at a time, no numpy tricks, no numba. The only things shared with ba_lib.py are the DATA the loader and the cost model give
(the BaData container: bars, spread per bar, commission, the financing inputs and D per session) and the cost-model function trend.financing_price.
Used to compare trade lists row by row (compare_trades) for all 48 definitions and their 48 mirrors, net and zero cost."""
from __future__ import annotations

import datetime as _dt
import statistics

import numpy as np

BOUNDARY = 1577836800
FIELDS_STR = ("session_date", "part", "exit_reason")
FIELDS_NUM = ("q", "year", "t_p", "rv", "colour", "side", "entry_time", "fill", "one_R", "exit_bar_time", "exit_price", "nights", "gross", "net", "R", "pct", "Dres", "spread_cost",
              "comm_cost", "fin_cost", "mae_pct", "mfe_pct", "D", "stop_level", "zone_level", "gap_R", "gap_gt_1min")


def split_sessions(t):
    """list of (first index, last index): a new session starts where the gap to the previous bar is 45 minutes or more."""
    out = []
    start = 0
    for i in range(1, len(t)):
        if t[i] - t[i - 1] >= 45 * 60:
            out.append((start, i - 1))
            start = i
    out.append((start, len(t) - 1))
    return out


def is_swing(x, i, w, low):
    """strict swing at i: x[i] beyond all w neighbours on each side (array neighbours)."""
    if i - w < 0 or i + w >= len(x):
        return False
    for k in range(1, w + 1):
        for j in (i - k, i + k):
            if low and not x[i] < x[j]:
                return False
            if (not low) and not x[i] > x[j]:
                return False
    return True


class Plain:
    """the data as plain Python lists plus small caches (nothing here is shared with ba_lib.py)."""

    def __init__(self, d):
        self.t = [int(x) for x in d.t]
        self.o, self.h, self.l, self.c, self.v = ([float(x) for x in a] for a in (d.o, d.h, d.l, d.c, d.v))
        self.sp = [float(x) for x in d.sp]
        self.sess = split_sessions(self.t)
        self.cache = {True: {}, False: {}}        # (low) -> {j: index of the last confirmed 1-minute swing or -1}
        self.buckets = None

    def swing_index_1m(self, j, low):
        """index of the last 1-minute swing (5 each side) whose 5th following bar is complete before bar j opens (i + 5 <= j - 1); -1 if none. Looks back bar by bar."""
        x = self.l if low else self.h
        memo = self.cache[low]
        path = []
        k = j
        ans = -1
        while True:
            if k in memo:
                ans = memo[k]
                break
            i = k - 6
            if i < 5:
                ans = -1
                path.append(k)
                break
            if is_swing(x, i, 5, low):
                ans = i
                path.append(k)
                break
            path.append(k)
            k -= 1
        for k2 in path:
            memo[k2] = ans if (k2 >= 0) else -1
        return ans


class Buckets:
    """15-minute bars by a dictionary: key = time // 900."""

    def __init__(self, t, h, l, c):
        d = {}
        order = []
        for j in range(len(t)):
            k = int(t[j]) // 900
            if k not in d:
                d[k] = {"h": h[j], "l": l[j], "last": j}
                order.append(k)
            else:
                b = d[k]
                b["h"] = max(b["h"], h[j])
                b["l"] = min(b["l"], l[j])
                b["last"] = j
        self.order = order
        self.pos = {k: n for n, k in enumerate(order)}
        self.H = [d[k]["h"] for k in order]
        self.L = [d[k]["l"] for k in order]
        self.last = [d[k]["last"] for k in order]

    def last_swing(self, k, low):
        """last 15-minute swing (2 each side) confirmed before bar number k started: swing bar i with i + 2 <= k - 1."""
        x = self.L if low else self.H
        i = k - 3
        while i >= 2:
            if is_swing(x, i, 2, low):
                return x[i]
            i -= 1
        return None


def date_of(ts):
    return _dt.datetime.fromtimestamp(int(ts), _dt.timezone.utc)


def trades(d, df, side_mult=1, sides=None, cost="net", plain=None):
    """list of dicts, one per trade, for the definition df = (g, stop, x, z, h) (g = 2 / 4, stop SN / SF, x X0 / X1 / X15, z Z0 / Z1, h H1 / H2).
    sides = dict {session number: +1 / -1} replaces the colour; the sessions stay those of the colour rule."""
    from research.p3_trend import trend as T
    g, stopkind, xkind, zkind, hkind = df
    pl = plain if plain is not None else Plain(d)
    t, o, h, l, c, v, sess = pl.t, pl.o, pl.h, pl.l, pl.c, pl.v, pl.sess
    n = len(t)
    spread = pl.sp if cost == "net" else [0.0] * n
    comm = float(d.comm) if cost == "net" else 0.0
    if xkind == "X15" and pl.buckets is None:
        pl.buckets = Buckets(t, h, l, c)
    buckets = pl.buckets
    out = []
    for q, (S, E) in enumerate(sess):
        if E - S + 1 < 300:
            continue
        first_min = (t[S] % 86400) // 60
        lo_min, hi_min = (19 * 60 + 44, 19 * 60 + 54) if 12 * 60 + 30 <= first_min <= 13 * 60 + 29 else (18 * 60 + 44, 18 * 60 + 54)
        p = -1
        for j in range(S, E + 1):
            mnt = (t[j] % 86400) // 60
            if lo_min <= mnt <= hi_min:
                if p < 0 or v[j] > v[p]:
                    p = j
        if p < 0:
            continue
        if p - S < 60:
            continue
        med = statistics.median(v[p - 60:p])
        if not med > 0:
            continue
        rv = v[p] / med
        if c[p] > o[p]:
            colour = 1
        elif c[p] < o[p]:
            colour = -1
        else:
            continue
        if rv < g:
            continue
        # horizon bar
        if hkind == "H1":
            x = E
        else:
            if q + 1 >= len(sess):
                continue
            x = sess[q + 1][1]
        if x <= p:
            continue
        side = colour * side_mult if sides is None else sides[q]
        if side == 0:
            continue
        fill = c[p] + spread[p] if side > 0 else c[p]
        one_R = 0.022 * fill
        stop = None
        if stopkind == "SF":
            stop = fill * (1 - 0.022) if side > 0 else fill * (1 + 0.022)
        zone = None
        if zkind == "Z1":
            levels = []
            if q > 0:
                Sp, Ep = sess[q - 1]
                levels.append(max(h[Sp:Ep + 1]))
                levels.append(min(l[Sp:Ep + 1]))
            if p > S:
                levels.append(max(h[S:p]))
                levels.append(min(l[S:p]))
            if side > 0:
                cand = [z for z in levels if z > fill]
                zone = min(cand) if cand else None
            else:
                cand = [z for z in levels if z < fill]
                zone = max(cand) if cand else None
        # walk the bars
        mae = mfe = 0.0
        res = None
        for j in range(p + 1, x + 1):
            sj = spread[j]
            if side > 0:
                mae = max(mae, fill - l[j])
                mfe = max(mfe, h[j] - fill)
            else:
                mae = max(mae, h[j] + sj - fill)
                mfe = max(mfe, fill - (l[j] + sj))
            if side > 0:
                if stop is not None and l[j] <= stop:
                    res = (j, o[j], "stop_gap") if o[j] <= stop else (j, stop, "stop")
                    break
                if zone is not None and h[j] >= zone:
                    res = (j, o[j], "zone_gap") if o[j] >= zone else (j, zone, "zone")
                    break
            else:
                ask_open = o[j] + sj
                if stop is not None and h[j] + sj >= stop:
                    res = (j, ask_open, "stop_gap") if ask_open >= stop else (j, stop, "stop")
                    break
                if zone is not None and l[j] + sj <= zone:
                    res = (j, ask_open, "zone_gap") if ask_open <= zone else (j, zone, "zone")
                    break
            swing = None
            if xkind == "X1":
                si = pl.swing_index_1m(j, side > 0)
                swing = None if si < 0 else (l[si] if side > 0 else h[si])
            elif xkind == "X15":
                k = buckets.pos[t[j] // 900]
                if buckets.last[k] == j:                         # bar j closes the 15-minute bar k
                    swing = buckets.last_swing(k, side > 0)
            if swing is not None:
                if side > 0 and c[j] < swing:
                    res = (j, c[j], "structure")
                    break
                if side < 0 and c[j] > swing:
                    res = (j, c[j] + sj, "structure")
                    break
            if j == x:
                res = (j, c[j] if side > 0 else c[j] + sj, "horizon")
                break
        ix, px, why = res
        bid_exit = px if side > 0 else px - spread[ix]
        gross = side * (bid_exit - c[p])
        sp_cost = spread[p] if side > 0 else spread[ix]
        nights = int(d.M[ix] - d.M[p])
        fin = 0.0
        if cost == "net" and d.fs is not None:
            fin = float(T.financing_price(np.array([side]), np.array([p]), np.array([ix]), np.array([fill]), d.M, d.W, d.CP, d.fs)["tab"][0])
        net = gross - sp_cost - comm - fin
        Dq = float(d.D_q[q]) if q < len(d.D_q) else float("nan")
        dt = date_of(t[p])
        out.append({"q": q, "session_date": dt.strftime("%Y-%m-%d"), "part": "A" if t[p] < BOUNDARY else "B", "year": dt.year, "t_p": t[p], "rv": rv, "colour": colour, "side": side,
                    "entry_time": t[p] + 60, "fill": fill, "one_R": one_R, "exit_bar_time": t[ix], "exit_price": px, "exit_reason": why, "nights": nights, "gross": gross, "net": net,
                    "R": net / one_R, "pct": net / fill * 100.0, "Dres": (net / Dq) if (Dq == Dq and Dq > 0) else float("nan"), "spread_cost": sp_cost, "comm_cost": comm, "fin_cost": fin,
                    "mae_pct": mae / fill * 100.0, "mfe_pct": mfe / fill * 100.0, "D": Dq, "stop_level": stop if stop is not None else float("nan"),
                    "zone_level": zone if zone is not None else float("nan"), "gap_R": abs(o[p + 1] - c[p]) / one_R, "gap_gt_1min": bool(t[p + 1] - t[p] > 60)})
    return out


def compare_trades(frame, plain, tol=1e-9) -> dict:
    """compare the ba_lib frame with the list from trades(): number of trades compared, rows that differ in any field beyond tol (relative to 1 + |value|), missing / extra sessions."""
    a = {int(r["q"]): r for r in frame.to_dict("records")}
    b = {int(r["q"]): r for r in plain}
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    differ = 0
    first_diff = None
    for q in sorted(set(a) & set(b)):
        bad = []
        for k in FIELDS_STR:
            if a[q][k] != b[q][k]:
                bad.append(k)
        for k in FIELDS_NUM:
            x, y = float(a[q][k]), float(b[q][k])
            if x != x and y != y:
                continue
            if not (abs(x - y) <= tol * (1.0 + abs(y))):
                bad.append(k)
        if bad:
            differ += 1
            if first_diff is None:
                first_diff = (q, bad)
    return {"compared": len(set(a) & set(b)), "differ": differ, "only_in_ba_lib": len(only_a), "only_in_independent": len(only_b), "first_difference": first_diff}
