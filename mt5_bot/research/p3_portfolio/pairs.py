# -*- coding: utf-8 -*-
"""L5 pairs (Gatev, Goetzmann, Rouwenhorst 2006; programme v1.19 / v1.20 s3o). Everything is computed from closes up to the decision date; events are handed
to ``PairsBook`` as {symbol: {decision bar: [action, ...]}}.

Numbered decisions (also in findings.md):
 1. Calendar = union of the universe's bar days. Period p trades union days [250 + 125 p, 250 + 125 (p + 1)) and is preceded by the 250 union days before it.
 2. Eligible at the start of a period: the instrument has a bar on at least 95% of the formation days (its history may start later only by 5%).
 3. Normalisation: each price divided by its close on the first COMMON day of the pair inside the formation window. Pair distance = sum of squared differences over the common formation days;
    the 20 smallest (5 if the universe has fewer than 30 eligible instruments); ties by (distance, symbol a, symbol b). Pairs share no state; an instrument may be in several pairs.
 4. Spread x = na - nb with the formation normalisation; sigma = standard deviation of x over the formation window. The pair opens on a common day when |x| > 2 sigma (a > b: sell a, buy b) and
    closes when x reaches zero or crosses it (sign change or 0) or at the pair's last common day of the period. Several round trips in one period are allowed.
 5. Decisions are taken at the close of the common day; orders fill at the next open of each leg. No new opening on the last common day of the period.
 6. Stop variant S4: when |x| >= 4 sigma the pair is closed (if open) and may not open again in that period. Variant S0: no such rule.
 7. The legs do not carry a hard stop; each leg is sized so that 5 Ad (ATR(20) of the decision bar) loses min(0.5%, 4% / (2 x number of pairs formed in the period)) of equity at the fill."""
from __future__ import annotations

from collections import Counter

import numpy as np

FORMATION, PERIOD = 250, 125
OPEN_SD, STOP_SD = 2.0, 4.0
N_PAIRS, N_PAIRS_SMALL, SMALL_UNIVERSE = 20, 5, 30
COVERAGE = 0.95


def build_pairs(units, stop: str, formation=FORMATION, period=PERIOD, open_sd=OPEN_SD, stop_sd=STOP_SD):
    """(events, table). events: {symbol: {bar index: [("open", pair_id, direction, npairs) | ("close", pair_id)]}}; table: list of dicts (one per pair and period)."""
    assert stop in ("S4", "S0")
    days = np.unique(np.concatenate([u.t // 86400 for u in units]))
    nd = len(days)
    syms = [u.symbol for u in units]
    panel = np.full((nd, len(units)), np.nan)
    bar = np.full((nd, len(units)), -1, np.int64)
    for k, u in enumerate(units):
        pos = np.searchsorted(days, u.t // 86400)
        panel[pos, k] = u.c
        bar[pos, k] = np.arange(len(u.t))
    events = {s: {} for s in syms}
    table = []
    start = formation
    pid = 0
    while start + period <= nd:
        F = slice(start - formation, start)
        T = np.arange(start, start + period)
        elig = [k for k in range(len(units)) if np.isfinite(panel[F, k]).mean() >= COVERAGE]
        npair = N_PAIRS_SMALL if len(elig) < SMALL_UNIVERSE else N_PAIRS
        cand = []
        for a_i in range(len(elig)):
            ka = elig[a_i]
            for b_i in range(a_i + 1, len(elig)):
                kb = elig[b_i]
                both = np.isfinite(panel[F, ka]) & np.isfinite(panel[F, kb])
                if both.sum() < 0.9 * formation:
                    continue
                idx = np.flatnonzero(both)
                na = panel[F, ka][idx] / panel[F, ka][idx[0]]
                nb = panel[F, kb][idx] / panel[F, kb][idx[0]]
                x = na - nb
                cand.append((float((x ** 2).sum()), syms[ka], syms[kb], ka, kb, float(x.std(ddof=1)), float(panel[F, ka][idx[0]]), float(panel[F, kb][idx[0]])))
        cand.sort(key=lambda c: (c[0], c[1], c[2]))
        chosen = [c for c in cand if c[5] > 0][:npair]
        n_formed = len(chosen)
        for dist, sa, sb, ka, kb, sd, ba, bb in chosen:
            pid += 1
            both = np.isfinite(panel[T, ka]) & np.isfinite(panel[T, kb])
            td = T[both]
            table.append({"pair_id": pid, "period_start_day": int(days[start]), "a": sa, "b": sb, "distance": dist, "sigma": sd, "n_pairs": n_formed, "common_days": int(len(td))})
            if len(td) < 2:
                continue
            x = panel[td, ka] / ba - panel[td, kb] / bb
            z = x / sd
            is_open, dead, side = False, False, 0
            for m in range(len(td)):
                d, zm = td[m], z[m]
                last = (m == len(td) - 1)
                act = None
                if is_open:
                    cross = (side > 0 and zm <= 0) or (side < 0 and zm >= 0)
                    hit = stop == "S4" and abs(zm) >= stop_sd
                    if cross or hit or last:
                        act = "close"
                        if hit:
                            dead = True
                else:
                    if stop == "S4" and abs(zm) >= stop_sd:
                        dead = True
                    if not dead and not last and abs(zm) > open_sd:
                        act = "open"
                if act == "close":
                    for k_ in (ka, kb):
                        events[syms[k_]].setdefault(int(bar[d, k_]), []).append(("close", pid))
                    is_open = False
                elif act == "open":
                    side = 1 if zm > 0 else -1                 # a above b: sell a, buy b
                    for k_, dr in ((ka, -side), (kb, side)):
                        events[syms[k_]].setdefault(int(bar[d, k_]), []).append(("open", pid, int(dr), n_formed))
                    is_open = True
        start += period
    return events, table


class PairsBook:
    """Executes the events: per (pair, symbol) its own group; positions are opened and closed at the next open."""

    def __init__(self, units, events):
        self.A = {u.symbol: u.A for u in units}
        self.ev = events
        self.g = {}
        self.cnt = Counter()

    def on_bar(self, ctx, sym, i):
        acts = self.ev.get(sym, {}).get(i)
        if not acts:
            return
        from research.p3_portfolio.book import frac_for, lots_for, STOP_MULT   # noqa: PLC0415
        for a in acts:
            if a[0] == "close":
                g = self.g.get((a[1], sym))
                if g is not None:
                    for pos in ctx.positions(sym, g):
                        ctx.close(pos.ticket)
                continue
            _, pid, d, npairs = a
            ad = float(self.A[sym][i])
            frac = min(0.005, 0.04 / (2 * max(npairs, 1)))
            g = self.g.get((pid, sym))
            if g is None:
                g = self.g[(pid, sym)] = ctx.new_group()
            self.cnt["orders"] += 1

            def cb(od, px, o, sp, t, j, ad=ad, frac=frac, sym=sym):
                lots = lots_for(ctx, sym, t, frac, ad)
                if lots <= 0:
                    self.cnt["declined_min_volume"] += 1
                    return None
                return lots, None, None
            (ctx.buy if d > 0 else ctx.sell)(sym, ctx.spec(sym).volume_min, group_id=g, cb=cb)
