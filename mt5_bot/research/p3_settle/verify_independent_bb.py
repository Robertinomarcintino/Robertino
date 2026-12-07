# -*- coding: utf-8 -*-
"""s3bb: second, independent build (readings_3bb.txt item 17). Written again from the readings file: plain Python, one bar at a time, no numpy tricks, no numba, and no import of bb_lib or
ba_lib. The only thing shared is the data container the loader and the cost model fill (arrays, spread per bar, commission, financing inputs M / W / CP / fs, D per session) and the
cost-model function trend.financing_price.
trades() gives the trade list of one definition (g, exit); compare_trades() compares it row by row with the frame of bb_lib."""
from __future__ import annotations

import datetime as _dt
import statistics

import numpy as np

LATE_FIRST = (12 * 60 + 30, 13 * 60 + 29)
SEALED_PERIODS = (1640995200, 1669852800)          # 2022-01-01, 2022-12-01
TARGET_K = {"TG10": 1.0, "TG15": 1.5, "TG20": 2.0}
TRAIL_K = {"TR05": 0.5, "TR10": 1.0}
STRUCT_L = {"X5": 5, "X50": 50}
FIELDS_STR = ("session_date", "exit_reason")
FIELDS_NUM = ("q", "period", "year", "t_p", "rv", "colour", "side", "entry_time", "fill", "one_R", "exit_bar_time", "exit_price", "nights", "hold_h", "gross", "net", "R", "pct", "Dres",
              "spread_cost", "comm_cost", "fin_cost", "D", "stop_level", "target_level")


def split_sessions(t):
    """(first, last) index of every session: a new session starts where the gap to the previous bar is at least 45 minutes."""
    out, start = [], 0
    for i in range(1, len(t)):
        if t[i] - t[i - 1] >= 45 * 60:
            out.append((start, i - 1))
            start = i
    out.append((start, len(t) - 1))
    return out


def is_swing(x, i, w, low):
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
    """bars as lists, sessions, memo of the last confirmed swing."""

    def __init__(self, d):
        self.t = [int(x) for x in d.t]
        self.o, self.h, self.l, self.c, self.v = ([float(x) for x in a] for a in (d.o, d.h, d.l, d.c, d.v))
        self.sp = [float(x) for x in d.sp]
        self.sess = split_sessions(self.t)
        self.memo = {}

    def swing_index(self, j, L, low):
        """index i of the last swing with i + L <= j - 1 (strictly confirmed before bar j opens), -1 if none; walks back bar by bar, remembers answers."""
        memo = self.memo.setdefault((L, low), {})
        x = self.l if low else self.h
        path, k, ans = [], j, -1
        while True:
            if k in memo:
                ans = memo[k]
                break
            path.append(k)
            i = k - L - 1
            if i < L:
                ans = -1
                break
            if is_swing(x, i, L, low):
                ans = i
                break
            k -= 1
        for k2 in path:
            memo[k2] = ans
        return ans


def date_of(ts):
    return _dt.datetime.fromtimestamp(int(ts), _dt.timezone.utc)


def period_of(ts):
    if ts < SEALED_PERIODS[0]:
        return 1
    return 2 if ts < SEALED_PERIODS[1] else 3


def window_minutes(first_bar_time):
    """(first minute, last minute) of the window of a session, by the minute of the day at which its first bar opens."""
    fm = (first_bar_time % 86400) // 60
    return (19 * 60 + 44, 19 * 60 + 54) if LATE_FIRST[0] <= fm <= LATE_FIRST[1] else (18 * 60 + 44, 18 * 60 + 54)


def trades(d, df, side_mult=1, sides=None, cost="net", plain=None):
    """list of dicts for the definition df = (g, exit). sides = {session number: +1 / -1} replaces the colour (the sessions stay those of the colour rule)."""
    from research.p3_trend import trend as T
    g, ex = df
    pl = plain if plain is not None else Plain(d)
    t, o, h, l, c, v, sess = pl.t, pl.o, pl.h, pl.l, pl.c, pl.v, pl.sess
    n = len(t)
    spread = pl.sp if cost == "net" else [0.0] * n
    comm = float(d.comm) if cost == "net" else 0.0
    out = []
    for q, (S, E) in enumerate(sess):
        if E - S + 1 < 300:
            continue
        lo_min, hi_min = window_minutes(t[S])
        p = -1
        rvp = float("nan")
        for j in range(S, E + 1):                                  # time order: the first window bar whose RV reaches g
            mnt = (t[j] % 86400) // 60
            if mnt < lo_min or mnt > hi_min:
                continue
            if j - S < 60:
                continue
            med = statistics.median(v[j - 60:j])
            if not med > 0:
                continue
            if v[j] / med >= g:
                p, rvp = j, v[j] / med
                break
        if p < 0:
            continue
        if c[p] > o[p]:
            colour = 1
        elif c[p] < o[p]:
            colour = -1
        else:
            continue
        if q + 1 >= len(sess):
            continue
        nS, nE = sess[q + 1]
        nlo, _nhi = window_minutes(t[nS])
        cutoff = (t[nS] // 86400) * 86400 + nlo * 60
        Tx = -1
        for j in range(nS, nE + 1):
            if t[j] < cutoff:
                Tx = j
        if Tx < 0:
            continue
        side = colour * side_mult if sides is None else sides[q]
        if side == 0:
            continue
        fill = c[p] + spread[p] if side > 0 else c[p]
        one_R = 0.022 * fill
        stop = fill * (1 - 0.022) if side > 0 else fill * (1 + 0.022)
        tgt = fill + side * TARGET_K[ex] * 0.022 * fill if ex in TARGET_K else None
        dist = TRAIL_K[ex] * 0.022 * fill if ex in TRAIL_K else None
        L = STRUCT_L.get(ex)
        best = None
        active = False
        res = None
        for j in range(p + 1, Tx + 1):
            sj = spread[j]
            if dist is not None and not active:
                ref = fill if best is None else best
                if (side > 0 and ref - dist >= fill) or (side < 0 and ref + dist <= fill):
                    active = True
            if side > 0:
                level = (best if best is not None else fill) - dist if active else stop
                if l[j] <= level:
                    res = (j, o[j], "trail_gap" if active else "stop_gap") if o[j] <= level else (j, level, "trail" if active else "stop")
                    break
                if tgt is not None and h[j] >= tgt:
                    res = (j, o[j], "target_gap") if o[j] >= tgt else (j, tgt, "target")
                    break
            else:
                level = (best if best is not None else fill) + dist if active else stop
                aopen = o[j] + sj
                if h[j] + sj >= level:
                    res = (j, aopen, "trail_gap" if active else "stop_gap") if aopen >= level else (j, level, "trail" if active else "stop")
                    break
                if tgt is not None and l[j] + sj <= tgt:
                    res = (j, aopen, "target_gap") if aopen <= tgt else (j, tgt, "target")
                    break
            if L is not None:
                si = pl.swing_index(j, L, side > 0)
                if si >= 0:
                    sw = l[si] if side > 0 else h[si]
                    if side > 0 and c[j] < sw:
                        res = (j, c[j], "structure")
                        break
                    if side < 0 and c[j] > sw:
                        res = (j, c[j] + sj, "structure")
                        break
            if j == Tx:
                res = (j, c[j] if side > 0 else c[j] + sj, "time")
                break
            if side > 0:
                best = h[j] if best is None else max(best, h[j])
            else:
                a = l[j] + sj
                best = a if best is None else min(best, a)
        ix, px, why = res
        bid_exit = px if side > 0 else px - spread[ix]
        gross = side * (bid_exit - c[p])
        sp_cost = spread[p] if side > 0 else spread[ix]
        fin = 0.0
        if cost == "net" and d.fs is not None:
            fin = float(T.financing_price(np.array([side]), np.array([p]), np.array([ix]), np.array([fill]), d.M, d.W, d.CP, d.fs)["tab"][0])
        net = gross - sp_cost - comm - fin
        Dq = float(d.D_q[q]) if q < len(d.D_q) else float("nan")
        out.append({"q": q, "session_date": date_of(t[p]).strftime("%Y-%m-%d"), "period": period_of(t[p]), "year": date_of(t[p]).year, "t_p": t[p], "rv": rvp, "colour": colour, "side": side,
                    "entry_time": t[p] + 60, "fill": fill, "one_R": one_R, "exit_bar_time": t[ix], "exit_price": px, "exit_reason": why, "nights": int(d.M[ix] - d.M[p]),
                    "hold_h": (t[ix] - t[p] - 60) / 3600.0, "gross": gross, "net": net, "R": net / one_R, "pct": net / fill * 100.0,
                    "Dres": (net / Dq) if (Dq == Dq and Dq > 0) else float("nan"), "spread_cost": sp_cost, "comm_cost": comm, "fin_cost": fin, "D": Dq, "stop_level": stop,
                    "target_level": tgt if tgt is not None else float("nan")})
    return out


def compare_trades(frame, plain_list, tol=1e-9) -> dict:
    """number compared, rows that differ in any field (beyond tol relative to 1 + |value|), sessions present in one build only."""
    a = {int(r["q"]): r for r in frame.to_dict("records")}
    b = {int(r["q"]): r for r in plain_list}
    differ, first = 0, None
    for q in sorted(set(a) & set(b)):
        bad = [k for k in FIELDS_STR if a[q][k] != b[q][k]]
        for k in FIELDS_NUM:
            x, y = float(a[q][k]), float(b[q][k])
            if x != x and y != y:
                continue
            if not (abs(x - y) <= tol * (1.0 + abs(y))):
                bad.append(k)
        if bad:
            differ += 1
            first = first or (q, bad)
    return {"compared": len(set(a) & set(b)), "differ": differ, "only_in_engine": len(set(a) - set(b)), "only_in_independent": len(set(b) - set(a)), "first_difference": first}
