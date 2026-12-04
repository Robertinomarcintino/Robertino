# -*- coding: utf-8 -*-
"""s3ab: financing treatments for the pair tests (programme v1.33, issue I-027). Nothing of the old pair code is changed; the treatment is an option that is OFF by default.

Treatments of the financing charge (spread and commission are the same in all three):
  table  today's swap table as it is (the old behaviour; mode 1 = points x point per weighted night, mode 5 = percent per year / 360 of the price of the day).
  none   no financing.
  pct    today's swap taken as a night fraction of the reference price (the holding-cost sheet of run P1-0012: reference price = last development close), applied to the price
         of the day, weekday multipliers as they are. Built as swap mode 5 with rate = -fraction x 36,000 per cent per year (paid = negative), so the event simulator's own swap function
         (``swap_amount``) does the arithmetic; the price of the day is the simulator's mark (close of the last bar before the midnight). It is the §3z treatment (p3_trend.libz.finance_spec).
         For indices and shares (swap mode 5 in the table) the two treatments are numerically the same.

Use: ``with treatment("pct"): ACC.run_definition(...)`` (or ``S.run_definition2``). Outside the ``with`` the old behaviour holds. The event-level functions (``events_frame_fp``) give the descriptive
part-1 events with the three treatments side by side."""
from __future__ import annotations

import contextlib
import dataclasses

import numpy as np
import pandas as pd

from research.p3_pairs import part1 as P1
from research.p3_pairs import pairs_def as P
from research.p3_pairs import stretch as S
from research.p3_portfolio import universe as UV
from research.p3_trend import libz as LZ
from sim import specs as SP

TREATMENTS = ("pct", "table", "none")
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"      # programme v1.33


def fp_spec(spec, treatment: str):
    """The symbol specification under a treatment (a copy; the input is not changed)."""
    if treatment == "table":
        return spec
    if treatment == "none":
        return dataclasses.replace(spec, swap_long=0.0, swap_short=0.0)
    if treatment == "pct":
        f = LZ.finance_spec(spec.name)
        if f is None or not (np.isfinite(f["f_long"]) and np.isfinite(f["f_short"])):
            raise KeyError("no holding-cost row for %s: the percentage treatment cannot be built" % spec.name)
        return dataclasses.replace(spec, swap_mode=5, swap_long=-f["f_long"] * 36000.0, swap_short=-f["f_short"] * 36000.0)
    raise ValueError(treatment)


@contextlib.contextmanager
def treatment(name: str):
    """Within the block the universe's instruments carry the specification of the treatment (the account simulations of p3_pairs read them through UV.instruments)."""
    orig = UV.instruments

    def wrapped(U, zero_cost=False):
        d = orig(U, zero_cost)
        if zero_cost or name == "table":
            return d
        for inst in d.values():
            inst.spec = fp_spec(inst.spec, name)
        return d
    UV.instruments = wrapped
    try:
        yield
    finally:
        UV.instruments = orig


# ------------------------------------------------------------------------------------------------ event level
def fin_leg(u, spec, conv, d, bo, bx):
    """Financing of one leg as a fraction of its notional (positive = paid), with the SIMULATOR's convention: nights = server midnights in (open of bar bo, open of bar bx]; the price of
    the night is the close of the last bar before the first bar at or after the midnight (``mark`` of the simulator); the lot is 10,000 USD at the entry open. ``spec`` carries the treatment."""
    pe = float(u.o[bo])
    lots = P1.REF / (pe * spec.contract_size * P1.conv_rate(conv, spec, u.t[bo]))
    t0, t1 = int(u.t[bo]), int(u.t[bx])
    tot = 0.0
    nm = (t0 // 86400 + 1) * 86400
    cv = P1.conv_rate(conv, spec, nm)
    while nm // 86400 <= t1 // 86400:
        ratio = spec.swap_ratios[((nm // 86400 - 1) + 4) % 7]
        if ratio:
            j = int(np.searchsorted(u.t, nm, side="left"))             # first bar at or after the midnight
            mark = float(u.c[max(j - 1, 0)])
            tot -= SP.swap_amount(spec, d, lots, ratio, mark, pe, cv)
        nm += 86400
    return tot / P1.REF


def events_frame_fp(units, specs, conv, pair, n, k, X, T, boundary):
    """Part-1 events of s3s (every signal before the boundary; reference row = k 2.0, X0, T0) with gross, spread, commission and financing under the three treatments, in % of the two-leg
    notional. ``fin_table_old`` is the earlier function's figure (P3-0103), ``fin_table`` the same treatment with the simulator's price of the day."""
    g, a, b = pair
    u1, u2 = units[a], units[b]
    ps = P.pair_series(u1, u2, n)
    lastk = int(np.searchsorted(ps["days"] * 86400, boundary))
    sp = {s: {t: fp_spec(specs[s], t) for t in TREATMENTS} for s in (a, b)}
    rows = []
    for e in S.part1_events(ps, k, X, T, lastk):
        kd, kx, side = e["k"], e["k_exit"], e["side"]
        b1, b2 = int(ps["i1"][kd]) + 1, int(ps["i2"][kd]) + 1
        x1, x2 = int(ps["i1"][kx]) + 1, int(ps["i2"][kx]) + 1
        if e["outcome"] == "end" or max(b1, x1) >= len(u1.t) or max(b2, x2) >= len(u2.t):
            continue
        r1 = P1.leg_cost_gross(u1, specs[a], conv, -side, b1, x1)
        r2 = P1.leg_cost_gross(u2, specs[b], conv, side, b2, x2)
        row = {"group": g, "pair": "%s-%s" % (a, b), "n": n, "k": k, "X": X, "T": T, "day": int(ps["days"][kd]), "outcome": e["outcome"], "bars": kx - kd, "side": side,
               "entry_absz": e["z_dec"], "gross_pct": 100.0 * (r1[0] + r2[0]) / 2.0, "spread_pct": 100.0 * (r1[1] + r2[1]) / 2.0,
               "commission_pct": 100.0 * (r1[2] + r2[2]) / 2.0, "fin_table_old": 100.0 * (r1[3] + r2[3]) / 2.0, "fin_none": 0.0}
        for t in ("table", "pct"):
            f1 = fin_leg(u1, sp[a][t], conv, -side, b1, x1)
            f2 = fin_leg(u2, sp[b][t], conv, side, b2, x2)
            row["fin_" + t] = 100.0 * (f1 + f2) / 2.0
        rows.append(row)
    f = pd.DataFrame(rows)
    if len(f):
        base = f["gross_pct"] - f["spread_pct"] - f["commission_pct"]
        for t in ("none", "table", "pct", "table_old"):
            f["net_" + t] = base - f["fin_" + t]
    return f


def summarise_events(f, by):
    def agg(d):
        r = d["outcome"] == "returned"
        o = {"events": len(d), "returned_before_stop": float(r.mean()), "stopped": float((d["outcome"] == "stop").mean()), "timeout": float((d["outcome"] == "timeout").mean()),
             "median_bars": float(d["bars"].median()), "mean_entry_absz": float(d["entry_absz"].mean()), "gross_pct": float(d["gross_pct"].mean()),
             "spread_pct": float(d["spread_pct"].mean()), "commission_pct": float(d["commission_pct"].mean())}
        for t in ("none", "table", "pct", "table_old"):
            o["financing_" + t] = float(d["fin_" + t].mean())
            o["net_" + t] = float(d["net_" + t].mean())
        return pd.Series(o)
    return f.groupby(by).apply(agg, include_groups=False).reset_index()
