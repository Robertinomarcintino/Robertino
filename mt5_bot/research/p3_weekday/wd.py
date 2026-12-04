# -*- coding: utf-8 -*-
"""Addendum 6 (s3ao) parts 1 and 2: the 27 definitions of s3am per weekday (sessions restricted by the weekday of the SERVER date of the session's first bar) and the plain direction of the session per weekday.
The s3am code (research/p3_openclose/oc.py) is reused unchanged; a weekday restriction masks the 'used' flag of the sessions (the previous-session information is untouched)."""
from __future__ import annotations

import numpy as np

from research.p3_openclose import oc
from research.p3_sessions import sessions as SS

STEP = oc.STEP
WD = ("MON", "TUE", "WED", "THU", "FRI")
SIDES = ("LONG", "SHORT")
PLAIN_STOP = 0.5


def weekday_of_sessions(t, sess: dict) -> np.ndarray:
    """0 = Monday .. 6 = Sunday, of the server date (the epoch of the bars is server time) of each session's FIRST bar."""
    return (((np.asarray(t, np.int64)[sess["s"]]) // 86400) + 3) % 7


def split_setup(setup: str):
    base, wd = setup.split("@")
    moved = base.endswith("-X1")
    return (base[:-3] if moved else base), wd, moved


def to_x1(setup: str) -> str:
    base, wd = setup.split("@")
    return base + "-X1@" + wd


def from_x1(setup: str) -> str:
    base, wd = setup.split("@")
    assert base.endswith("-X1")
    return base[:-3] + "@" + wd


def defs_wd(moved: bool = False, only: list | None = None) -> list:
    """Part 1: 27 definitions of s3am x 5 weekdays (grouped by base definition); part 2: 5 weekdays x 2 sides, per cell. 135 + 10 = 145 per cell."""
    out = [("%s@%s" % (d[0], w), d[1], d[2]) for d in oc.defs_am() for w in WD]
    out += [("SESS@%s" % w, s, "SD05") for w in WD for s in SIDES]
    if moved:
        out = [(to_x1(a), b, c_) for a, b, c_ in out]
    if only is not None:
        out = [d for d in out if d in set(only)]
    return out


def base_of(d: tuple) -> tuple:
    """Base definition key (without the weekday) of a definition."""
    base, wd, moved = split_setup(d[0])
    return (base + ("-X1" if moved else ""), d[1], d[2])


def wd_signals(t, o, h, l, c, A, D, sess: dict, wk: np.ndarray, d: tuple, all_days: bool = False) -> dict:
    """Signals of one definition. all_days=True: the unrestricted base definition (every weekday incl. Saturday / Sunday sessions) for the union proof only."""
    setup, filt, ex_ = d
    base, wdn, moved = split_setup(setup) if "@" in setup else (setup, "ALL", setup.endswith("-X1"))
    mask = np.ones(len(sess["s"]), bool) if (all_days or wdn == "ALL") else (wk == WD.index(wdn))
    s2 = dict(sess)
    s2["used"] = sess["used"] & mask
    if base == "SESS":
        return plain_signals(t, o, A, D, s2, filt, moved)
    return oc.am_signals(t, o, h, l, c, A, D, s2, (base + ("-X1" if moved else ""), filt, ex_))


def plain_signals(t, o, A, D, sess: dict, side_name: str, moved: bool) -> dict:
    """Part 2: market entry in the given direction at the open of the second bar of every used session, exit at the open of the last bar (moved: one bar earlier), stop 0.5 D from the entry open."""
    S, L, used = sess["s"], sess["L"], sess["used"]
    side = 1 if side_name == "LONG" else -1
    rows = []
    for q in np.nonzero(used)[0]:
        s = int(S[q])
        e = s + 1
        if e >= len(t) or t[e] - t[s] != STEP:
            continue
        xb = int(L[q]) - (1 if moved else 0)
        if xb <= e:
            continue
        a, Dq = A[s], D[s]
        if not (np.isfinite(a) and a > 0 and np.isfinite(Dq) and Dq > 0):
            continue
        rows.append((s, side, 0, np.nan, o[e] - side * PLAIN_STOP * Dq, 0, 0, np.nan, a, xb, 0))
    return SS.make_sig(rows)


def session_moves(t, o, D, sess: dict, wk: np.ndarray, bnd: int) -> list:
    """Part 2 descriptive: for every used session with a second bar, the plain move (open of the last bar - open of the second bar) / D, by weekday (0..6) and part (A: first bar before the boundary)."""
    S, L, used = sess["s"], sess["L"], sess["used"]
    out = {}
    for q in np.nonzero(used)[0]:
        s = int(S[q])
        e = s + 1
        if e >= len(t) or t[e] - t[s] != STEP or L[q] <= e:
            continue
        Dq = D[s]
        if not (np.isfinite(Dq) and Dq > 0):
            continue
        mv = (o[L[q]] - o[e]) / Dq
        key = (int(wk[q]), "A" if t[s] < bnd else "B")
        n, sm, pos = out.get(key, (0, 0.0, 0))
        out[key] = (n + 1, sm + mv, pos + (1 if mv > 0 else 0))
    return [{"weekday": k[0], "part": k[1], "n": v[0], "sum_D": v[1], "n_up": v[2]} for k, v in out.items()]
