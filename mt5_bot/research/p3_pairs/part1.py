# -*- coding: utf-8 -*-
"""s3r part 1 (descriptive, part A only, not counted): outcome of every first close of |z| beyond 2, with the two-leg gross result and cost of that holding.
Entry and exit at the next open of each leg after the decision close (as part 2). Gross result in % of the two-leg notional (2 N): sum over legs of direction x (exit open / entry open - 1) x N / (2 N).
Cost in the same unit: spread of the long leg at its entry fill and of the short leg at its exit fill (the engine buys at ask and sells at bid, a position pays the spread once), commission of
both legs from the cost table (round trip, price units, as in the s3 stages; metals have no established commission and are charged 0), financing of both legs for every night between entry fill and
exit fill at today's specification rates (the engine's swap function, triple nights included) on a reference notional of 10,000 USD per leg."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_pairs import pairs_def as P
from sim import specs as SP

REF = 10_000.0


def conv_rate(conv, spec, t):
    c = spec.currency_profit
    return 1.0 if c == "USD" else float(conv[c].rate_at(int(t)))


def swap_usd(spec, d, lots, conv, t0, t1, mark, ep):
    """Financing (positive = paid) of one leg for the nights after day(t0) up to and including day(t1)."""
    tot = 0.0
    nm = (int(t0) // 86400 + 1) * 86400
    cv = conv_rate(conv, spec, nm)
    while nm <= int(t1) + 86400 - 1 and nm // 86400 <= int(t1) // 86400:
        ratio = spec.swap_ratios[((nm // 86400 - 1) + 4) % 7]
        if ratio:
            tot -= SP.swap_amount(spec, d, lots, ratio, mark, ep, cv)
        nm += 86400
    return tot


def leg_cost_gross(u, spec, conv, d, bo, bx):
    """gross fraction and cost fractions of one leg entering at the open of bar bo and leaving at the open of bar bx."""
    pe, px = float(u.o[bo]), float(u.o[bx])
    gross = d * (px / pe - 1.0)
    spread = float(u.sp[bo]) / pe if d > 0 else float(u.sp[bx]) / px
    comm = float(u.comm) / pe
    lots = REF / (pe * spec.contract_size * conv_rate(conv, spec, u.t[bo]))
    fin = swap_usd(spec, d, lots, conv, u.t[bo], u.t[bx], pe, pe) / REF
    return gross, spread, comm, fin


def events_frame(units, specs, conv, pair, n, boundary):
    g, a, b = pair
    u1, u2 = units[a], units[b]
    ps = P.pair_series(u1, u2, n)
    lastk = int(np.searchsorted(ps["days"] * 86400, boundary))          # decisions on common days before part B
    rows = []
    for e in P.part1_events(ps, lastk):
        k, kx, side = e["k"], e["k_exit"], e["side"]
        b1, b2 = int(ps["i1"][k]) + 1, int(ps["i2"][k]) + 1
        x1, x2 = int(ps["i1"][kx]) + 1, int(ps["i2"][kx]) + 1
        if max(b1, x1) >= len(u1.t) or max(b2, x2) >= len(u2.t):
            continue                                                    # no next bar: not resolvable
        r1 = leg_cost_gross(u1, specs[a], conv, -side, b1, x1)
        r2 = leg_cost_gross(u2, specs[b], conv, side, b2, x2)
        rows.append({"group": g, "pair": "%s-%s" % (a, b), "n": n, "day": int(ps["days"][k]), "outcome": e["outcome"], "bars": kx - k, "side": side,
                     "gross_pct": 100.0 * (r1[0] + r2[0]) / 2.0,
                     "spread_pct": 100.0 * (r1[1] + r2[1]) / 2.0, "commission_pct": 100.0 * (r1[2] + r2[2]) / 2.0, "financing_pct": 100.0 * (r1[3] + r2[3]) / 2.0})
    f = pd.DataFrame(rows)
    if len(f):
        f["cost_pct"] = f["spread_pct"] + f["commission_pct"] + f["financing_pct"]
        f["net_pct"] = f["gross_pct"] - f["cost_pct"]
    return f


def summarise(f, by):
    def agg(d):
        r = d["outcome"] == "returned"
        return pd.Series({"events": len(d), "returned_before_4": float(r.mean()), "stopped_at_4": float((d["outcome"] == "stop").mean()),
                          "timeout": float((d["outcome"] == "timeout").mean()), "median_bars_all": float(d["bars"].median()),
                          "median_bars_returned": float(d.loc[r, "bars"].median()) if r.any() else np.nan,
                          "gross_pct_mean": float(d["gross_pct"].mean()), "cost_pct_mean": float(d["cost_pct"].mean()), "net_pct_mean": float(d["net_pct"].mean()),
                          "spread_pct_mean": float(d["spread_pct"].mean()), "commission_pct_mean": float(d["commission_pct"].mean()),
                          "financing_pct_mean": float(d["financing_pct"].mean())})
    return f.groupby(by).apply(agg, include_groups=False).reset_index()
