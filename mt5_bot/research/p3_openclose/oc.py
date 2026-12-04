# -*- coding: utf-8 -*-
"""Addendum 4 (s3am): sessions from the clock rule, k-bar candles, signals of the five rules, part-1 counts, walk-forward choice of units (part 3). Kernel, signal containers and workers are those of
research/p3_sessions (sessions._core_ses, make_sig, run_ses; libses workers)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_sessions import sessions as SS

STEP = 900
BREAK_MIN = 2700                  # a trading break of at least 45 minutes: next bar opens >= 900 + 2700 s after the previous one
FILL_MIN = 0.8
BODY_MIN = 0.10
MIN_DAY_SHARE = 0.40              # an instrument-year has a daily break when the modal break end occurs on >= 40% of its weekdays with bars (and >= 20 times)
PREV_MAX_S = 4 * 86400
KS = (1, 2, 3)
RULES = ("OPEN-F", "AGREE-F", "DISAGREE-F", "AGREE3-F")
STOPS = ("SO", "SD")


def year_of(t):
    return pd.to_datetime(np.asarray(t, np.int64), unit="s").year.to_numpy()


def _pos(t, x):
    """(index, exists) of bar time(s) x in the sorted times t."""
    x = np.asarray(x, np.int64)
    p = np.minimum(np.searchsorted(t, x), len(t) - 1)
    return p, t[p] == x


def session_times(t) -> dict:
    """Per calendar year: E = server time of day (seconds) at which a break of >= 45 min most often ends (ties: earliest time of day), C = time of day of the last bar before those breaks (mode),
    n_E, number of weekdays with bars, flag has_break. Then the sessions: arrays s (index of the first bar), L (index of the last bar), year, ok (own conditions), prev (index of the previous session in the
    list or -1), used (own and previous session ok, previous within four days). Sessions are starts at E that follow a break; L = the bar at start + ((C - E) mod 86400)."""
    t = np.asarray(t, np.int64)
    n = len(t)
    yr = year_of(t)
    gap = np.diff(t)
    j = np.nonzero(gap >= STEP + BREAK_MIN)[0] + 1           # bar index after a break
    tod = t % 86400
    wk = ((t // 86400) + 3) % 7
    table = []
    S, Lx, Y = [], [], []
    for y in np.unique(yr):
        m = yr[j] == y
        jj = j[m]
        days = len(np.unique((t[(yr == y) & (wk < 5)]) // 86400))
        if not len(jj):
            table.append({"year": int(y), "E": np.nan, "C": np.nan, "n_E": 0, "n_breaks": 0, "weekdays_with_bars": days, "has_break": False})
            continue
        vals, cnt = np.unique(tod[jj], return_counts=True)
        E = int(vals[np.argmax(cnt)])
        nE = int(cnt.max())
        jE = jj[tod[jj] == E]
        cv, cc = np.unique(tod[jE - 1], return_counts=True)
        C = int(cv[np.argmax(cc)])
        has = nE >= max(20, MIN_DAY_SHARE * days)
        table.append({"year": int(y), "E": E, "C": C, "n_E": nE, "n_breaks": int(len(jj)), "weekdays_with_bars": days, "has_break": bool(has)})
        if not has:
            continue
        d = (C - E) % 86400
        yi = np.nonzero(yr == y)[0]
        rel = (t[yi] - E) % 86400
        iw = yi[rel <= d]                                          # bars inside a session window (E .. E + d) of the year
        if not len(iw):
            continue
        slot = (t[iw] - E) // 86400
        us, first = np.unique(slot, return_index=True)
        for f in iw[first]:
            proper = (t[f] % 86400 == E) and (f == 0 or t[f] - t[f - 1] >= STEP + BREAK_MIN)
            if proper:
                p_, e_ = _pos(t, np.asarray([t[f] + d]))
                S.append(int(f))
                Lx.append(int(p_[0]) if e_[0] else -1)
            else:                                                   # a session slot whose first bar is missing: kept as a failing session (its successor is then not used)
                S.append(int(f))
                Lx.append(-2)
            Y.append(int(y))
    S, Lx, Y = np.asarray(S, np.int64), np.asarray(Lx, np.int64), np.asarray(Y, np.int64)
    o = np.argsort(S, kind="stable")
    S, Lx, Y = S[o], Lx[o], Y[o]
    ok = np.zeros(len(S), bool)
    for q in range(len(S)):
        if Lx[q] < S[q]:                                           # -1: last bar missing, -2: first bar missing
            continue
        exp = (t[Lx[q]] - t[S[q]]) // STEP + 1
        have = Lx[q] - S[q] + 1                                # bars of the series between first and last (the series is sorted, no duplicates)
        ok[q] = have >= FILL_MIN * exp
    prev = np.arange(len(S)) - 1
    used = np.zeros(len(S), bool)
    for q in range(1, len(S)):
        used[q] = ok[q] and ok[q - 1] and (t[S[q]] - t[S[q - 1]] <= PREV_MAX_S)
    return {"table": pd.DataFrame(table), "s": S, "L": Lx, "year": Y, "ok": ok, "prev": prev, "used": used}


def _dir(o, c, hi, lo):
    body = np.abs(c - o)
    rng = hi - lo
    up = (c > o) & (body >= BODY_MIN * rng) & (rng > 0)
    dn = (c < o) & (body >= BODY_MIN * rng) & (rng > 0)
    return np.where(up, 1, np.where(dn, -1, 0)).astype(np.int64)


def candle_open(t, o, h, l, c, S, k: int, shift: int) -> dict:
    """OP(k): the k M15 bars starting `shift` bars after the first bar of each session (shift 0 = as defined; 1 = one bar away from the break). All k bars must exist."""
    n = len(S)
    ok = np.ones(n, bool)
    idx = []
    for m in range(k):
        p, e = _pos(t, t[S] + (shift + m) * STEP)
        ok &= e
        idx.append(p)
    idx = np.stack(idx, 1)
    op = o[idx[:, 0]]
    cl = c[idx[:, -1]]
    hi = h[idx].max(axis=1)
    lo = l[idx].min(axis=1)
    return {"dir": np.where(ok, _dir(op, cl, hi, lo), 0), "ok": ok, "hi": hi, "lo": lo, "last": idx[:, -1], "first": idx[:, 0]}


def candle_close(t, o, h, l, c, S, L, prev, k: int, shift: int) -> dict:
    """CL(k): the last k bars of the previous session (shift 1: the k bars before the last one). Needs the previous session in the list."""
    n = len(S)
    ok = prev >= 0
    Lp = np.where(ok, L[np.maximum(prev, 0)], 0)
    idx = []
    for m in range(k):
        p, e = _pos(t, t[Lp] - (shift + k - 1 - m) * STEP)
        ok = ok & e
        idx.append(p)
    idx = np.stack(idx, 1)
    op = o[idx[:, 0]]
    cl = c[idx[:, -1]]
    hi = h[idx].max(axis=1)
    lo = l[idx].min(axis=1)
    return {"dir": np.where(ok, _dir(op, cl, hi, lo), 0), "ok": ok}


def prev_session_dir(o, c, S, L, prev) -> np.ndarray:
    p = np.maximum(prev, 0)
    d = np.sign(c[L[p]] - o[S[p]]).astype(np.int64)
    return np.where(prev >= 0, d, 0)


def defs_am(moved: bool = False, only: list | None = None) -> list:
    out = []
    for r in RULES:
        for k in KS:
            for s in STOPS:
                out.append((r, "k%d" % k, s))
    for k in KS:
        out.append(("CL-F", "k%d" % k, "SD"))
    if moved:
        out = [(a + "-X1", b, c_) for a, b, c_ in out]
    if only is not None:
        out = [d for d in out if d in set(only)]
    return out


def am_signals(t, o, h, l, c, A, D, sess: dict, d: tuple) -> dict:
    """Signal arrays (sessions.make_sig) of one definition. Entry at the open of bar k+1 of the session (CL-F: the second bar), no target, exit at the open of the last M15 bar of the session (moved
    variant X1: one bar earlier). Signal bar = the bar before the entry bar."""
    rule, kk, stop = d
    moved = rule.endswith("-X1")
    rule = rule[:-3] if moved else rule
    k = int(kk[1:])
    S, L, prev, used = sess["s"], sess["L"], sess["prev"], sess["used"]
    if not len(S):
        return SS.empty_sig()
    op = candle_open(t, o, h, l, c, S, k, 0)
    cl = candle_close(t, o, h, l, c, S, L, prev, k, 0)
    ps = prev_session_dir(o, c, S, L, prev)
    if rule == "CL-F":
        dirn = cl["dir"]
        need = used & cl["ok"] & (dirn != 0)
        ent_off = 1
        sig_off = 0
        near = np.ones(len(S), bool)
    else:
        od, cd = op["dir"], cl["dir"]
        if rule == "OPEN-F":
            dirn, need = od, used & op["ok"] & (od != 0)
        elif rule == "AGREE-F":
            dirn, need = od, used & op["ok"] & cl["ok"] & (od != 0) & (od == cd)
        elif rule == "DISAGREE-F":
            dirn, need = od, used & op["ok"] & cl["ok"] & (od != 0) & (cd != 0) & (od == -cd)
        else:
            dirn, need = od, used & op["ok"] & cl["ok"] & (od != 0) & (od == cd) & (od == ps)
        ent_off = k
        sig_off = k - 1
    rows = []
    for q in np.nonzero(need)[0]:
        s = int(S[q])
        e_idx, ex = _pos(t, np.asarray([t[s] + ent_off * STEP]))
        s_idx, sx = _pos(t, np.asarray([t[s] + sig_off * STEP]))
        e_i, s_i = int(e_idx[0]), int(s_idx[0])
        if not (ex[0] and sx[0]) or e_i != s_i + 1:
            continue
        # contiguous bars from the first bar of the session to the entry bar
        if e_i - s != ent_off:
            continue
        xb = int(L[q]) - (1 if moved else 0)
        if xb <= e_i:
            continue
        side = int(dirn[q])
        a = A[s_i]
        if not (np.isfinite(a) and a > 0):
            continue
        if stop == "SO":
            far = op["lo"][q] - 0.1 * a if side > 0 else op["hi"][q] + 0.1 * a
        else:
            Dq = D[s]
            if not (np.isfinite(Dq) and Dq > 0):
                continue
            far = o[e_i] - side * 0.5 * Dq
        rows.append((s_i, side, 0, np.nan, far, 0, 0, np.nan, a, xb, 0))
    return SS.make_sig(rows)


# ------------------------------------------------------------------------------------------ part 1 (counts)
def part1_counts(t, o, h, l, c, D, sess: dict, symbol: str, bnd: int) -> list:
    """Counts per (year, k, mode, group) of part-A sessions (session start before the boundary), mode normal / shift (one bar away from the break). Rows are sums; shares are derived later."""
    S, L, prev, used = sess["s"], sess["L"], sess["prev"], sess["used"]
    rows = []
    if not len(S):
        return rows
    ps = prev_session_dir(o, c, S, L, prev)
    yrs = year_of(t[S])
    A_ = (t[S] < bnd) & used
    for k in KS:
        for mode, sh in (("normal", 0), ("shift", 1)):
            op = candle_open(t, o, h, l, c, S, k, sh)
            cl = candle_close(t, o, h, l, c, S, L, prev, k, sh)
            # REST from the open of the bar after the candle to the open of the last bar (shift: the bar after the shifted candle; the last bar of the session stays the exit)
            pr, ex = _pos(t, t[S] + (k + sh) * STEP)
            Lq = L
            okr = ex & (pr < Lq)
            base = A_ & op["ok"] & cl["ok"] & okr & np.isfinite(D[S]) & (D[S] > 0)
            od, cd = op["dir"], cl["dir"]
            rest = (o[Lq] - o[pr]) / np.where(D[S] > 0, D[S], np.nan)
            for y in np.unique(yrs[base]):
                m = base & (yrs == y)
                r = {"symbol": symbol, "year": int(y), "k": k, "mode": mode, "N": int(m.sum()), "opU": int((m & (od == 1)).sum()), "opD": int((m & (od == -1)).sum()), "opN": int((m & (od == 0)).sum()),
                     "clU": int((m & (cd == 1)).sum()), "clD": int((m & (cd == -1)).sum()), "clN": int((m & (cd == 0)).sum())}
                pm = m & (od != 0) & (cd != 0)
                r.update({"pairs": int(pm.sum()), "pair_opU": int((pm & (od == 1)).sum()), "pair_opD": int((pm & (od == -1)).sum()), "pair_clU": int((pm & (cd == 1)).sum()), "pair_clD": int((pm & (cd == -1)).sum()),
                          "pair_same": int((pm & (od == cd)).sum())})
                groups = {"all": m & (od != 0), "agree": pm & (od == cd), "disagree": pm & (od == -cd), "all3": pm & (od == cd) & (od == ps) & (ps != 0)}
                for g, gm in groups.items():
                    x = rest[gm] * od[gm]
                    r["n_" + g] = int(gm.sum())
                    r["follow_" + g] = int((x > 0).sum())
                    r["sumD_" + g] = float(x.sum())
                rows.append(r)
    return rows


# ------------------------------------------------------------------------------------------ part 3: walk-forward choice of units
def half_year_starts(t_lo: int, t_hi: int) -> list:
    out = []
    for y in range(pd.Timestamp(t_lo, unit="s").year, pd.Timestamp(t_hi, unit="s").year + 2):
        for mth in (1, 7):
            out.append(int(pd.Timestamp(year=y, month=mth, day=1).timestamp()))
    return [x for x in out if t_lo <= x <= t_hi + 366 * 86400]


def add_months(ts: int, m: int) -> int:
    return int((pd.Timestamp(ts, unit="s") + pd.DateOffset(months=m)).timestamp())


def unit_stat(t_entry, t_exit, r, lo: int, hi: int) -> tuple:
    """(n, mean, t) of the trades whose entry is at or after lo and whose EXIT lies before hi (hi = the choice date): only trades finished before the date."""
    m = (t_entry >= lo) & (t_exit < hi)
    x = r[m]
    n = len(x)
    if n < 2:
        return n, (float(x.mean()) if n else np.nan), np.nan
    sd = x.std(ddof=1)
    return n, float(x.mean()), (float(x.mean() / (sd / np.sqrt(n))) if sd > 0 else np.nan)


W_SPEC = {"W12": (12, 30), "W6": (6, 20)}
T_MIN = 2.0


def choose(units: dict, T: int, win: str) -> dict:
    """units: {unit key: dict(t_entry, t_exit, r, t_first)}. Returns {unit: (chosen, eligible, n, mean, t)} for the units with at least 12 months of history before T. Uses only trades with exit < T."""
    months, nmin = W_SPEC[win]
    lo = add_months(T, -months)
    need = add_months(T, -12)
    out = {}
    for key, u in units.items():
        if u["t_first"] > need:
            continue
        n, mean, tt = unit_stat(u["t_entry"], u["t_exit"], u["r"], lo, T)
        elig = n >= nmin
        out[key] = (bool(elig and mean > 0 and np.isfinite(tt) and tt >= T_MIN), bool(elig), n, mean, tt)
    return out
