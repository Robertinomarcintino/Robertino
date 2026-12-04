# -*- coding: utf-8 -*-
"""Addendum 7 (s3ap): volume in the last 15 minutes of the session and the next session. Sessions: clock rule of s3am (oc.session_times). Kernel and workers: research/p3_sessions.
Decisions LB-1 .. are in the Strategy-lab report (the .md file may not be written); code notes the ones it depends on."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_openclose import oc
from research.p3_sessions import sessions as SS

STEP = oc.STEP
NPREV = 20
CLASSES = (("ANY", 0.0), ("RV15", 1.5), ("RV2", 2.0), ("RV3", 3.0))
ENTRIES = ("OPEN", "OPEN2")
STOPS = (("SD05", 0.5), ("SD1", 1.0))
CNAME = [c for c, _ in CLASSES]


def _dir1(o, c, h, l) -> int:
    return int(oc._dir(np.asarray([o]), np.asarray([c]), np.asarray([h]), np.asarray([l]))[0])


def session_table(t, o, h, l, c, vol, sess: dict) -> dict:
    """Per session q: ok2 (q and q+1 used), rv (volume of the last bar / median volume of the last bars of the previous 20 USED sessions; all 20 needed; nan otherwise), dir (direction of LAST: body >= 10% of range),
    last (index of LAST), e1 / i1 (OPEN entry bar = first bar of the next session and the bar before it = signal bar), e2 / s2 (OPEN2 entry = second bar, signal bar = first bar; -1 when not consecutive), x2 (last bar of the
    next session), ratio (volume of LAST / median volume of the other bars of its session)."""
    S, L, used = sess["s"], sess["L"], sess["used"]
    n = len(S)
    tab = {"n": n, "S": S, "L": L, "ok2": np.zeros(n, bool), "rv": np.full(n, np.nan), "dir": np.zeros(n, np.int64), "e1": np.full(n, -1, np.int64), "i1": np.full(n, -1, np.int64),
           "e2": np.full(n, -1, np.int64), "s2": np.full(n, -1, np.int64), "x2": np.full(n, -1, np.int64), "ratio": np.full(n, np.nan)}
    ui = np.nonzero(used)[0]
    for r in range(NPREV, len(ui)):
        q = int(ui[r])
        med = np.median(vol[L[ui[r - NPREV:r]]])
        if med > 0:
            tab["rv"][q] = vol[L[q]] / med
    for q in ui:
        q = int(q)
        b = int(L[q])
        tab["dir"][q] = _dir1(o[b], c[b], h[b], l[b])
        if L[q] > S[q] + 1:
            m = np.median(vol[S[q]:L[q]])
            if m > 0:
                tab["ratio"][q] = vol[b] / m
        if q + 1 < n and used[q + 1]:
            tab["ok2"][q] = True
            s = int(S[q + 1])
            tab["x2"][q] = int(L[q + 1])
            if s >= 1:
                tab["e1"][q], tab["i1"][q] = s, s - 1
            if s + 1 < len(t) and t[s + 1] - t[s] == STEP:
                tab["e2"][q], tab["s2"][q] = s + 1, s
    return tab


def lb_signals(t, o, h, l, c, A, D, tab: dict, d: tuple) -> dict:
    """d = (setup, filter, exit): setup 'OPEN' / 'OPEN2' (+ '-X1' = exit one bar earlier, D-074), filter 'ANY' / 'RV15' / 'RV2' / 'RV3', exit 'SD05' / 'SD1'. Direction of LAST; market entry at the open of the
    first (OPEN) or second (OPEN2) bar of the next session; stop mult x D from the entry open (D at the signal bar); exit at the open of the last bar of the next session; no target."""
    setup, filt, ex_ = d
    moved = setup.endswith("-X1")
    entry = setup[:-3] if moved else setup
    thr = dict(CLASSES)[filt]
    mult = dict(STOPS)[ex_]
    rows = []
    for q in np.nonzero(tab["ok2"])[0]:
        rv = tab["rv"][q]
        if not np.isfinite(rv) or rv < thr:
            continue
        side = int(tab["dir"][q])
        if side == 0:
            continue
        if entry == "OPEN":
            e_i, s_i = int(tab["e1"][q]), int(tab["i1"][q])
        else:
            e_i, s_i = int(tab["e2"][q]), int(tab["s2"][q])
        if e_i < 0 or s_i < 0 or e_i != s_i + 1:
            continue
        xb = int(tab["x2"][q]) - (1 if moved else 0)
        if xb <= e_i:
            continue
        a, Dq = A[s_i], D[s_i]
        if not (np.isfinite(a) and a > 0 and np.isfinite(Dq) and Dq > 0):
            continue
        rows.append((s_i, side, 0, np.nan, o[e_i] - side * mult * Dq, 0, 0, np.nan, a, xb, 0))
    return SS.make_sig(rows)


def defs_lb(moved: bool = False, only: list | None = None) -> list:
    out = [(e, cl, st) for e in ENTRIES for cl in CNAME for st, _ in STOPS]
    if moved:
        out = [(a + "-X1", b, c_) for a, b, c_ in out]
    if only is not None:
        out = [d for d in out if d in set(only)]
    return out


# ------------------------------------------------------------------------------------------ part 1
def part1_counts(t, o, h, l, c, D, tab: dict, symbol: str, bnd: int) -> tuple:
    """Part-A sessions (start before the boundary; q, q+1 used; RV; D > 0; the second bar of the next session consecutive). Rows per (year, class, side) with side both / long / short (side of LAST):
    N (base sessions), n_grp (in the class), n_dir (direction exists), moves in D in the direction of LAST: gap (close of LAST -> open of the first bar of the next session), open (first bar -> last bar),
    open2 (second bar -> last bar): follow counts (strictly > 0), sums, and the sum of the close-to-open move in raw D. Second list: volume ratio of LAST to the rest of the session per (year)."""
    S, L = tab["S"], tab["L"]
    rows, rat = [], []
    if not tab["n"]:
        return rows, rat
    yrs = oc.year_of(t[S])
    Lq = np.where(L >= 0, L, 0)
    Dl = D[Lq]
    e1, e2, x2 = tab["e1"], tab["e2"], tab["x2"]
    base = (t[S] < bnd) & tab["ok2"] & (e1 >= 0) & (e2 >= 0) & np.isfinite(Dl) & (Dl > 0) & np.isfinite(tab["rv"])
    with np.errstate(all="ignore"):
        gap = (o[np.maximum(e1, 0)] - c[Lq]) / Dl
        op1 = (o[np.maximum(x2, 0)] - o[np.maximum(e1, 0)]) / Dl
        op2 = (o[np.maximum(x2, 0)] - o[np.maximum(e2, 0)]) / Dl
    dr = tab["dir"]
    for y in np.unique(yrs[base]):
        my = base & (yrs == y)
        v = tab["ratio"][my]
        v = v[np.isfinite(v)]
        rat.append({"symbol": symbol, "year": int(y), "n": int(len(v)), "sum_ratio": float(v.sum()), "median_ratio": float(np.median(v)) if len(v) else np.nan,
                    "share_last_above_median_rest": float((v > 1).mean()) if len(v) else np.nan, "sum_rv": float(tab["rv"][my].sum()), "n_rv": int(my.sum())})
        for cl, thr in CLASSES:
            mg = my & (tab["rv"] >= thr)
            for side, sm in (("both", dr != 0), ("long", dr == 1), ("short", dr == -1)):
                md = mg & sm
                g, a1, a2 = gap[md] * dr[md], op1[md] * dr[md], op2[md] * dr[md]
                rows.append({"symbol": symbol, "year": int(y), "class": cl, "side": side, "N": int(my.sum()) if side == "both" else 0, "n_grp": int(mg.sum()) if side == "both" else 0, "n_dir": int(md.sum()),
                             "gap_follow": int((g > 0).sum()), "gap_sumD": float(g.sum()), "open_follow": int((a1 > 0).sum()), "open_sumD": float(a1.sum()),
                             "open2_follow": int((a2 > 0).sum()), "open2_sumD": float(a2.sum())})
    return rows, rat
