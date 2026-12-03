# -*- coding: utf-8 -*-
"""Strategy of s3r part 2 on the event simulator: both legs of a pair are opened and closed at the next open of each leg."""
from __future__ import annotations

from collections import Counter

import numpy as np

from research.p3_pairs.pairs_def import RISK


def build_events(units, pairs, n):
    """({symbol: {bar index: [action]}}, pair event table). Actions: ('open', key, dir_leg, sd, other_symbol, other_close, own_close) / ('close', key)."""
    from research.p3_pairs import pairs_def as P      # noqa: PLC0415
    ev = {s: {} for s in units}
    rows = []
    for g, a, b in pairs:
        u1, u2 = units[a], units[b]
        ps = P.pair_series(u1, u2, n)
        for m, e in enumerate(P.part2_events(ps)):
            key = (a, b, m)
            ko, kc = e["k_open"], e["k_close"]
            d1 = -e["side"]                       # z > 0: sell leg 1, buy leg 2
            bo1, bo2 = int(ps["i1"][ko]), int(ps["i2"][ko])
            ev[a].setdefault(bo1, []).append(("open", key, d1, e["sd"], b, float(u2.c[bo2]), float(u1.c[bo1])))
            ev[b].setdefault(bo2, []).append(("open", key, -d1, e["sd"], a, float(u1.c[bo1]), float(u2.c[bo2])))
            if e["reason"] != "end":
                ev[a].setdefault(int(ps["i1"][kc]), []).append(("close", key))
                ev[b].setdefault(int(ps["i2"][kc]), []).append(("close", key))
            rows.append({"group": g, "pair": "%s-%s" % (a, b), "key": "%s|%s|%d" % (a, b, m), "k_open": ko, "k_close": kc, "day_open": int(ps["days"][ko]),
                         "day_close": int(ps["days"][kc]), "side": e["side"], "reason": e["reason"], "sd": e["sd"]})
    return ev, rows


class PairBook:
    def __init__(self, events):
        self.ev = events
        self.g = {}
        self.cnt = Counter()
        self.gid_pair = {}

    def on_bar(self, ctx, sym, i):
        acts = self.ev.get(sym, {}).get(i)
        if not acts:
            return
        for a in acts:
            if a[0] == "close":
                g = self.g.get(a[1])
                if g is not None:
                    for pos in ctx.positions(sym, g):
                        ctx.close(pos.ticket)
                continue
            _, key, d, sd, other, c_other, c_own = a
            t = ctx.now
            eq = ctx.equity_at(t)
            notional = RISK * eq / (2.0 * sd)
            l_own = ctx.floor_lots(sym, notional / (c_own * ctx.value_per_price_unit(sym, t)))
            l_oth = ctx.floor_lots(other, notional / (c_other * ctx.value_per_price_unit(other, t)))
            first = key[0] == sym
            if first:
                self.cnt["pair_signals"] += 1
            if l_own <= 0 or l_oth <= 0:
                if first:
                    self.cnt["declined_min_volume"] += 1
                continue
            g = self.g.get(key)
            if g is None:
                g = self.g[key] = ctx.new_group()
                self.gid_pair[g] = "%s-%s" % (key[0], key[1])
            (ctx.buy if d > 0 else ctx.sell)(sym, l_own, group_id=g)
            self.cnt["legs_placed"] += 1
