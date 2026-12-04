# -*- coding: utf-8 -*-
"""Addendum 5 (s3an): volume spikes inside the session and the direction of the next session.
Sessions: the clock rule of s3am (research/p3_openclose/oc.session_times), unchanged. Kernel, signal containers and workers: research/p3_sessions.

Decisions VS-1 .. VS-14 are in the Strategy-lab report (the .md file was refused); the code notes the ones it depends on."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_openclose import oc
from research.p3_sessions import sessions as SS

STEP = oc.STEP
NPREV = 20                      # previous used sessions for the relative volume (all needed)
MINM = 11                       # session needs M >= 11 (offset of the last bar) so that LATE (M-7 .. M-1) lies inside BODY (4 .. M-1)
CTRL_RV = 1.5
AFTER_MIN_A = 0.1
THRS = (2, 3, 5)
WINDOWS = ("LATE", "BODY")
RULES = ("BAR", "AFTER")
TRADES = ("OVN", "NXT")
STOP_D = {"OVN": 1.0, "NXT": 0.5}
STOP_NAME = {"OVN": "SD1", "NXT": "SD05"}
V_FULL, V_CLEAN = 0, 1          # window version: full (as written) / entry-clean (bars that closed before the OVN entry bar open: up to the bar before the last bar but one)


def _pos(t, x):
    x = np.asarray(x, np.int64)
    p = np.minimum(np.searchsorted(t, x), len(t) - 1)
    return p, t[p] == x


def window_offsets(M: int, w: str, v: int) -> np.ndarray:
    """Offsets (bar number in the session, first bar = 0, last bar = M) of the window. BODY: 4 .. M-1 (fifth bar to the bar before the last one); LATE: M-7 .. M-1. Entry-clean version: without the
    bar M-1 (it closes when the last bar opens, after the OVN entry at the open of bar M-1)."""
    hi = M - 1 - (1 if v == V_CLEAN else 0)
    lo = 4 if w == "BODY" else M - 7
    return np.arange(lo, hi + 1)


def relative_volume(t, vol, sess: dict) -> dict:
    """RV of every BODY bar (offsets 4 .. M-1) of every used session: tick volume / median tick volume of the bars at the same clock time in the previous 20 USED sessions (all 20 bars needed; later
    sessions are never read). Returns {q: (offsets, bar index per offset or -1, rv per offset or nan)} for used sessions with M >= MINM and 20 used sessions before them."""
    S, L, used = sess["s"], sess["L"], sess["used"]
    ui = np.nonzero(used)[0]
    out = {}
    for r in range(NPREV, len(ui)):
        q = int(ui[r])
        M = int((t[L[q]] - t[S[q]]) // STEP)
        if M < MINM:
            continue
        pv = ui[r - NPREV:r]
        offs = np.arange(4, M)                                      # BODY offsets 4 .. M-1
        tq = t[S[q]] + offs * STEP
        pq, eq = _pos(t, tq)
        tod = (t[S[q]] % 86400 + offs * STEP)
        rel = (tod[None, :] - (t[S[pv]] % 86400)[:, None]) % 86400    # seconds after the start of each previous session
        valid = rel <= (t[L[pv]] - t[S[pv]])[:, None]
        tp = t[S[pv]][:, None] + rel
        pp, ep = _pos(t, tp.ravel())
        ep = ep.reshape(tp.shape) & valid
        pp = pp.reshape(tp.shape)
        have = ep.all(axis=0) & eq
        v = np.where(ep, vol[pp], np.nan)
        med = np.full(len(offs), np.nan)
        if have.any():
            med[have] = np.median(v[:, have], axis=0)
        with np.errstate(all="ignore"):
            rv = np.where(have & (med > 0), vol[pq] / med, np.nan)
        out[q] = (offs, np.where(eq, pq, -1), rv)
    return out


def _dir_bar(o, c, hi, lo):
    return int(oc._dir(np.asarray([o]), np.asarray([c]), np.asarray([hi]), np.asarray([lo]))[0])


def session_table(t, o, h, l, c, A, D, vol, sess: dict) -> dict:
    """Per session q (index in the session list) everything the signals and part 1 need. Fields (n sessions; w index 0 LATE / 1 BODY; v 0 full / 1 clean):
    ok2 (q and q+1 used), M, rv[q,w,v] (highest RV of the window, nan if none), bar[q,w,v] (spike bar index, -1), dirB[q,w,v] / dirA[q,w,v] (direction by BAR / AFTER rule, 0 = no signal),
    eO / sO (OVN entry bar = offset M-1, signal bar = offset M-2; -1 when missing or not consecutive), e2 / s2 (NXT entry bar = second bar of the next session, signal bar = its first bar), x2 (last bar of the next session).
    AFTER: full version measures the move from the spike bar's open to the open of the session's last bar (A of the bar before it); clean version to the open of the OVN entry bar (A of the OVN signal bar)."""
    S, L, used = sess["s"], sess["L"], sess["used"]
    n = len(S)
    rvd = relative_volume(t, vol, sess)
    tab = {"n": n, "ok2": np.zeros(n, bool), "M": np.zeros(n, np.int64), "rv": np.full((n, 2, 2), np.nan), "bar": np.full((n, 2, 2), -1, np.int64),
           "dirB": np.zeros((n, 2, 2), np.int64), "dirA": np.zeros((n, 2, 2), np.int64), "eO": np.full(n, -1, np.int64), "sO": np.full(n, -1, np.int64),
           "e2": np.full(n, -1, np.int64), "s2": np.full(n, -1, np.int64), "x2": np.full(n, -1, np.int64), "S": S, "L": L}
    for q in range(n):
        if used[q] and q + 1 < n and used[q + 1]:
            tab["ok2"][q] = True
        if L[q] >= 0:
            tab["M"][q] = int((t[L[q]] - t[S[q]]) // STEP)
    for q in np.nonzero(tab["ok2"])[0]:
        q = int(q)
        q2 = q + 1
        M = int(tab["M"][q])
        # NXT bars: second bar of the next session, first bar before it, last bar
        e2 = int(S[q2]) + 1
        if e2 < len(t) and t[e2] - t[S[q2]] == STEP:
            tab["e2"][q], tab["s2"][q] = e2, int(S[q2])
        tab["x2"][q] = int(L[q2])
        # OVN bars
        if M >= MINM:
            ti = t[S[q]] + (M - 1) * STEP
            e, ex = _pos(t, np.asarray([ti]))
            e = int(e[0])
            if ex[0] and e >= 1 and t[e - 1] == ti - STEP:
                tab["eO"][q], tab["sO"][q] = e, e - 1
    for q, (offs, bars, rv) in rvd.items():
        M = int(tab["M"][q])
        for wi, w in enumerate(WINDOWS):
            for v in (V_FULL, V_CLEAN):
                sel = np.isin(offs, window_offsets(M, w, v))
                x = np.where(sel & np.isfinite(rv), rv, -np.inf)
                if not np.isfinite(x).any():
                    continue
                k = int(np.argmax(x))                                   # ties: the earliest bar
                b = int(bars[k])
                tab["rv"][q, wi, v] = rv[k]
                tab["bar"][q, wi, v] = b
                if not tab["ok2"][q]:
                    continue
                hi_, lo_ = h[b], l[b]
                tab["dirB"][q, wi, v] = _dir_bar(o[b], c[b], hi_, lo_)
                if v == V_FULL:
                    end, ai = int(L[q]), int(L[q]) - 1
                else:
                    end, ai = int(tab["eO"][q]), int(tab["sO"][q])
                if end < 0 or ai < 0 or b >= end or not np.isfinite(A[ai]):
                    continue
                mv = o[end] - o[b]
                if abs(mv) >= AFTER_MIN_A * A[ai]:
                    tab["dirA"][q, wi, v] = 1 if mv > 0 else -1
    return tab


def vs_signals(t, o, h, l, c, A, D, tab: dict, d: tuple) -> dict:
    """Signal arrays of one definition d = (setup, filter, exit): setup 'OVN-LATE' / 'NXT-BODY' (+ '-X1' = the exit one bar earlier, D-074), filter 'RV3-AFTER' or 'CTRL-BAR', exit 'SD1' / 'SD05'.
    OVN: entry at the open of the session's last bar but one (market), stop 1 D, exit at the open of the last bar of the next session; the spike window and the AFTER measure end before that entry (entry-clean
    version). NXT: entry at the open of the second bar of the next session, stop 0.5 D, exit at the open of its last bar; full window. Direction = the spike's; no target."""
    setup, filt, ex_ = d
    parts = setup.split("-")
    moved = parts[-1] == "X1"
    trade, win = parts[0], parts[1]
    wi = WINDOWS.index(win)
    v = V_CLEAN if trade == "OVN" else V_FULL
    grp, rule = filt.split("-")
    ctrl = grp == "CTRL"
    thr = None if ctrl else float(grp[2:])
    mult = STOP_D[trade]
    rows = []
    n = tab["n"]
    for q in range(n):
        if not tab["ok2"][q]:
            continue
        rv = tab["rv"][q, wi, v]
        if not np.isfinite(rv):
            continue
        if ctrl:
            if not rv < CTRL_RV:
                continue
        elif rv < thr:
            continue
        side = int((tab["dirB"] if rule == "BAR" else tab["dirA"])[q, wi, v])
        if side == 0:
            continue
        if trade == "OVN":
            e_i, s_i = int(tab["eO"][q]), int(tab["sO"][q])
        else:
            e_i, s_i = int(tab["e2"][q]), int(tab["s2"][q])
        if e_i < 0 or s_i < 0 or e_i != s_i + 1:
            continue
        b = int(tab["bar"][q, wi, v])
        if b >= s_i + 1 and trade == "OVN":                         # the spike bar must have closed before the entry bar opens
            continue
        xb = int(tab["x2"][q]) - (1 if moved else 0)
        if xb <= e_i:
            continue
        a = A[s_i]
        Dq = D[s_i]
        if not (np.isfinite(a) and a > 0 and np.isfinite(Dq) and Dq > 0):
            continue
        far = o[e_i] - side * mult * Dq
        rows.append((s_i, side, 0, np.nan, far, 0, 0, np.nan, a, xb, 0))
    return SS.make_sig(rows)


def defs_vs(moved: bool = False, only: list | None = None) -> list:
    out = []
    for tr in TRADES:
        for w in WINDOWS:
            for thr in THRS:
                for rule in RULES:
                    out.append(("%s-%s" % (tr, w), "RV%d-%s" % (thr, rule), STOP_NAME[tr]))
    for tr in TRADES:
        for w in WINDOWS:
            for rule in RULES:
                out.append(("%s-%s" % (tr, w), "CTRL-%s" % rule, STOP_NAME[tr]))
    if moved:
        out = [(a + "-X1", b, c_) for a, b, c_ in out]
    if only is not None:
        out = [d for d in out if d in set(only)]
    return out


# ------------------------------------------------------------------------------------------ part 1 (descriptive, part A)
GROUPS = ("RV2", "RV3", "RV5", "CTRL")


def part1_counts(t, o, h, l, c, D, tab: dict, symbol: str, bnd: int) -> tuple:
    """Counts per (year, basis, window, group, rule) of part-A sessions (session start before the boundary). basis 'spec': window and AFTER as written, overnight move from the open of the last bar to the open
    of the second bar of the next session; basis 'clean': the OVN-trade version (window and AFTER end before the entry at the open of the last bar but one, overnight move from that entry bar). Next-session
    move: open of its second bar to the open of its last bar. Moves in D of the daily ATR at the last bar of the spike session, taken in the direction of the spike. rule 'ANY' rows carry the session counts
    (base sessions N, sessions in the group n_grp); rows 'BAR' / 'AFTER' carry n_dir (a direction exists) and the follow / sum figures. Also the spike histogram (clock time, bars before the last bar)."""
    S, L = tab["S"], tab["L"]
    rows, hist = [], []
    if not tab["n"]:
        return rows, hist
    yrs = oc.year_of(t[S])
    q_all = np.arange(tab["n"])
    Lq = np.where(L >= 0, L, 0)
    Dl = D[Lq]
    e2, x2 = tab["e2"], tab["x2"]
    pa = (t[S] < bnd) & tab["ok2"] & (e2 >= 0) & np.isfinite(Dl) & (Dl > 0)
    with np.errstate(all="ignore"):
        nxt = (o[np.maximum(x2, 0)] - o[np.maximum(e2, 0)]) / Dl
        ovn = {"spec": (o[np.maximum(e2, 0)] - o[Lq]) / Dl, "clean": (o[np.maximum(e2, 0)] - o[np.maximum(tab["eO"], 0)]) / Dl}
    for bi, basis in enumerate(("spec", "clean")):
        v = V_FULL if basis == "spec" else V_CLEAN
        okb = pa & (tab["eO"] >= 0 if basis == "clean" else True)
        for wi, w in enumerate(WINDOWS):
            rv = tab["rv"][:, wi, v]
            base = okb & np.isfinite(rv)
            for g in GROUPS:
                gm = base & ((rv < CTRL_RV) if g == "CTRL" else (rv >= float(g[2:])))
                for y in np.unique(yrs[base]):
                    m = base & (yrs == y)
                    mg = gm & (yrs == y)
                    rows.append({"symbol": symbol, "year": int(y), "basis": basis, "window": w, "group": g, "rule": "ANY", "N": int(m.sum()), "n_grp": int(mg.sum()),
                                 "n_dir": 0, "ovn_follow": 0, "ovn_sumD": 0.0, "nxt_follow": 0, "nxt_sumD": 0.0})
                    for rule in RULES:
                        dr = (tab["dirB"] if rule == "BAR" else tab["dirA"])[:, wi, v]
                        md = mg & (dr != 0)
                        xo, xn = ovn[basis][md] * dr[md], nxt[md] * dr[md]
                        rows.append({"symbol": symbol, "year": int(y), "basis": basis, "window": w, "group": g, "rule": rule, "N": 0, "n_grp": 0, "n_dir": int(md.sum()),
                                     "ovn_follow": int((xo > 0).sum()), "ovn_sumD": float(xo.sum()), "nxt_follow": int((xn > 0).sum()), "nxt_sumD": float(xn.sum())})
            for thr in THRS:
                gm = base & (rv >= thr)
                b = tab["bar"][:, wi, v]
                idx = np.nonzero(gm)[0]
                if not len(idx):
                    continue
                tod = (t[b[idx]] % 86400) // 60
                bbl = tab["M"][idx] - (t[b[idx]] - t[S[idx]]) // STEP
                df = pd.DataFrame({"tod_min": tod, "bars_before_last": bbl}).value_counts().reset_index(name="n")
                for r in df.itertuples(index=False):
                    hist.append({"symbol": symbol, "basis": basis, "window": w, "thr": thr, "tod_min": int(r.tod_min), "bars_before_last": int(r.bars_before_last), "n": int(r.n)})
    return rows, hist
