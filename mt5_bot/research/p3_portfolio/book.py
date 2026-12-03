# -*- coding: utf-8 -*-
"""Strategy of the calendar-rebalanced effects (L1, L2, L4) on the event simulator. Decision at the close of the decision bar of a plan; at the next open the old
position of that instrument is closed and the new one opened (market orders). Sizing is done here at the fill: lots = floor(frac x equity / (5 Ad x value per price
unit)), frac = min(0.5%, 4% / N); H5 stop = fill -+ 5 Ad (Ad = ATR(20) of the decision bar), H0 none. The engine caps are not used (H0 has no stop)."""
from __future__ import annotations

from collections import Counter

STOP_MULT = 5.0
RISK_EACH = 0.005
RISK_TOTAL = 0.04


def frac_for(n: int) -> float:
    return min(RISK_EACH, RISK_TOTAL / max(int(n), 1))


def lots_for(ctx, sym, t, frac, ad, mult=STOP_MULT):
    """Lots so that a move of ``mult`` Ad loses ``frac`` of the equity at ``t`` (rounded down; 0.0 = below the minimum volume)."""
    vpu = ctx.value_per_price_unit(sym, t)
    raw = frac * ctx.equity_at(t) / (mult * ad * vpu)
    return ctx.floor_lots(sym, raw)


class Book:
    def __init__(self, units, plans, stop):
        assert stop in ("H5", "H0")
        self.A = {u.symbol: u.A for u in units}
        self.plans, self.stop = plans, stop
        self.cnt = Counter()

    def on_bar(self, ctx, sym, i):
        p = self.plans.get(sym)
        if p is None or i >= len(p.reb) or not p.reb[i]:
            return
        for pos in ctx.positions(sym):
            ctx.close(pos.ticket)
        d = int(p.tgt[i])
        if d == 0:
            return
        ad = float(self.A[sym][i])
        frac = frac_for(int(p.nval[i]))
        self.cnt["orders"] += 1

        def cb(od, px, o, sp, t, j, d=d, ad=ad, frac=frac, sym=sym):
            lots = lots_for(ctx, sym, t, frac, ad)
            if lots <= 0:
                self.cnt["declined_min_volume"] += 1
                return None
            sl = None if self.stop == "H0" else (px - STOP_MULT * ad if d > 0 else px + STOP_MULT * ad)
            return lots, sl, None
        (ctx.buy if d > 0 else ctx.sell)(sym, ctx.spec(sym).volume_min, cb=cb)     # placeholder volume; the callback sets the lots at the fill
