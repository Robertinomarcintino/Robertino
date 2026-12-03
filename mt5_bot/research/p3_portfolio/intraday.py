# -*- coding: utf-8 -*-
"""L3 intraday momentum in indices (Gao, Han, Li, Zhou 2018; programme v1.19 / v1.20 s3o) on M15 bars.

Numbered decisions: sessions in server time, US 16:30-23:00, FRA40 10:00-18:30 (programme). A bar is identified by its open time of day. First half hour = bars opening at the session start and
15 minutes later; last half hour = the two bars before the session end; half hour before the last = the two bars before those. r1 = close of the first half hour / last close of the previous
session - 1 (the previous session = the last bar of the session on the previous day that has bars). r_pen = close of the half hour before the last / close of the bar before it - 1 (close to close).
Direction = sign(r1) (P1); P2 trades only when sign(r_pen) equals sign(r1). Entry at the open of the last half hour (decision at the close of the bar before it), exit at the close of the session's last
bar (market on close). A day on which any bar that the rule needs is missing, or the bars are not on the 15-minute grid, is not traded. r = 0 is not traded."""
from __future__ import annotations

from collections import Counter

import numpy as np

STEP = 900
SESSIONS = {"US": (16 * 3600 + 1800, 23 * 3600), "FRA40": (10 * 3600, 18 * 3600 + 1800)}


def session_of(symbol: str):
    return SESSIONS["FRA40"] if symbol == "FRA40" else SESSIONS["US"]


def build_l3(u, pred: str):
    """(enter, exit_): enter[i] = direction (+-1) at decision bar i (the bar before the last half hour), exit_[i] = True at the session's last bar of a day with an entry."""
    assert pred in ("P1", "P2")
    s0, s1 = session_of(u.symbol)
    t = np.asarray(u.t, np.int64)
    day = t // 86400
    tod = t % 86400
    n = len(t)
    enter = np.zeros(n, np.int8)
    exit_ = np.zeros(n, bool)
    idx = {int(x): k for k, x in enumerate(t)}
    last_close_prev = None
    prev_last_bar = None
    for d in np.unique(day):
        base = int(d) * 86400
        need_last = base + s1 - STEP                   # last bar of the session (opens 15 min before the end)
        i_last = idx.get(need_last)
        # previous session's last close: the last session bar of the previous day with bars, as known BEFORE this day
        prev_close = last_close_prev
        if i_last is not None:
            last_close_prev = float(u.c[i_last])
        else:
            last_close_prev = None                                          # an incomplete session is not a usable reference
        if i_last is None or prev_close is None:
            continue
        b = lambda off: idx.get(base + s0 + off)       # noqa: E731
        first = [b(0), b(STEP)]
        tail = [idx.get(base + s1 - k * STEP) for k in (4, 3, 2, 1)]          # 4 bars: before-last half hour (2) and last half hour (2)
        pen_ref = idx.get(base + s1 - 5 * STEP)
        if any(x is None for x in first) or any(x is None for x in tail):
            continue
        r1 = u.c[first[1]] / prev_close - 1.0
        if r1 == 0 or not np.isfinite(r1):
            continue
        dr = 1 if r1 > 0 else -1
        if pred == "P2":
            if pen_ref is None:
                continue
            rp = u.c[tail[1]] / u.c[pen_ref] - 1.0
            if rp == 0 or (1 if rp > 0 else -1) != dr:
                continue
        i_dec = tail[1]                               # close of the bar before the last half hour: bar opening at s1 - 3 steps
        if not (tail[2] == i_dec + 1 and tail[3] == i_dec + 2):
            continue
        enter[i_dec] = dr
        exit_[tail[3]] = True
    return enter, exit_


class IntradayBook:
    def __init__(self, units, plans, stop):
        assert stop in ("H2", "H0")
        self.A = {u.symbol: u.A for u in units}
        self.plans, self.stop = plans, stop
        self.cnt = Counter()

    def on_bar(self, ctx, sym, i):
        from research.p3_portfolio.book import lots_for       # noqa: PLC0415
        en, ex = self.plans[sym]
        if ex[i]:
            for pos in ctx.positions(sym):
                ctx.close(pos.ticket, at_close=True)
            return
        d = int(en[i])
        if d == 0:
            return
        a = float(self.A[sym][i])
        if not np.isfinite(a) or a <= 0:
            return
        self.cnt["orders"] += 1

        def cb(od, px, o, sp, t, j, d=d, a=a):
            lots = lots_for(ctx, sym, t, 0.005, a, mult=2.0)
            if lots <= 0:
                self.cnt["declined_min_volume"] += 1
                return None
            sl = None if self.stop == "H0" else (px - 2.0 * a if d > 0 else px + 2.0 * a)
            return lots, sl, None
        (ctx.buy if d > 0 else ctx.sell)(sym, ctx.spec(sym).volume_min, cb=cb)
