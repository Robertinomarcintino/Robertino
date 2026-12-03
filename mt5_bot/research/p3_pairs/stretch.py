# -*- coding: utf-8 -*-
"""s3s pairs only at extreme stretch (programme v1.27) and the loader-rule universe builder for the p3_pairs runs after v1.27.

Numbered decisions (written before any s3s run; also in findings.md; the s3r decisions 1, 2, 7, 8 of pairs_def.py stay):
 s1. Armed at the start and again at the first common day with |z| < 1 (strictly), whether or not a trade was made; armed is not changed by an open position. A threshold bar is the first
     finite z with |z| >= k while armed and z of the previous common day is finite; at the threshold bar armed becomes False.
 s2. T0: the decision bar is the threshold bar. T1: the decision bar is the first of the next 10 common days whose z has the sign of the threshold bar, |z| < k + 2, |z| <= (highest |z| from the threshold bar to
     the previous day) - 0.25 and |z| >= 1.5; if a day of the wait has the other sign or |z| >= k + 2 the wait ends without a trade, and so it does after 10 days. Days with |z| < 1.5 or a smaller fall do not
     end the wait. A second threshold bar cannot start while a wait runs. Re-arming (|z| < 1) may happen during a wait and is not undone.
 s3. X1 is checked at the decision bar: selling the spread (z > 0) needs s above the 95th percentile of the previous 500 values of s (linear interpolation, current excluded), buying (z < 0) needs s below the 5th;
     fewer than 500 previous values: no trade. X0: nothing.
 s4. No trade when |z| >= k + 2 at the decision bar. Exit: first later common day with |z| >= k + 2 (stop), else z at zero or across zero (cross), else 60 common days after the decision day (time). Fill at the next
     open of each leg. Part 2 takes a signal only when flat at its decision day (a signal during an open pair position is skipped and counts as not taken); no decision on the last common day.
 s5. Sizing: N = 0.5% x equity / (sd x (k + 2 - |z at the decision bar|)); lots rounded down per leg; either leg rounding to zero: the pair is declined (counted). Equity at the decision close.
 s6. Part 1 events are every signal of s1-s4 decided before the boundary (no flat condition); the reference row is k = 2.0, X0, T0 under these rules (armed rule applies; this differs from the every-crossing events of P3-0094).
 s7. D-051 is not applied by this module any more: the loader rules (D-056, D-057, D-061) apply through harness.load_unit; the run scripts assert the loader version string."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_pairs import pairs_def as P

REQUIRED_LOADER = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
WAIT, MIN_Z, FALL, PCT_N = 10, 1.5, 0.25, 500


def signals(ps, k, X, T):
    """Decision events [{k_dec, side, z_dec, sd}] of the s1-s4 rules from the common-day series ``ps`` (keys z, sd, s)."""
    z, sdv, s = ps["z"], ps["sd"], ps["s"]
    n = len(z)
    if X == "X1":
        ser = pd.Series(np.asarray(s, float))
        hi = ser.rolling(PCT_N).quantile(0.95).shift(1).to_numpy()
        lo = ser.rolling(PCT_N).quantile(0.05).shift(1).to_numpy()
    out = []
    armed = True
    wait = None                                   # (thr index, side, running max |z| up to the previous day, days waited)
    for i in range(n):
        zi = z[i]
        if not np.isfinite(zi):
            continue
        dec = None
        if wait is not None:
            thr, side, mx, _ = wait
            a = abs(zi)
            if i - thr > WAIT or np.sign(zi) != side or a >= k + 2:
                wait = None
            elif a <= mx - FALL and a >= MIN_Z:
                dec, wait = i, None
            else:
                wait = (thr, side, max(mx, a), 0)
        elif armed and abs(zi) >= k and i >= 1 and np.isfinite(z[i - 1]):
            armed = False
            if T == "T0":
                dec = i
            else:
                wait = (i, 1 if zi > 0 else -1, abs(zi), 0)
        if abs(zi) < 1.0:
            armed = True
        if dec is not None:
            zd = z[dec]
            side = 1 if zd > 0 else -1
            if abs(zd) >= k + 2 or dec >= n - 1:
                continue
            if X == "X1":
                if not (np.isfinite(hi[dec]) and np.isfinite(lo[dec])):
                    continue
                if not ((side > 0 and s[dec] > hi[dec]) or (side < 0 and s[dec] < lo[dec])):
                    continue
            out.append({"k_dec": dec, "side": side, "z_dec": float(abs(zd)), "sd": float(sdv[dec])})
    return out


def trade_path(ps, e, k):
    """(exit index, outcome): outcome stop / returned / timeout / end (data ended)."""
    z, n = ps["z"], len(ps["z"])
    for j in range(e["k_dec"] + 1, n):
        zj = z[j]
        if np.isfinite(zj):
            if abs(zj) >= k + 2:
                return j, "stop"
            if zj == 0 or np.sign(zj) != e["side"]:
                return j, "returned"
        if j - e["k_dec"] >= P.MAX_BARS:
            return j, "timeout"
    return n - 1, "end"


def part2_trades(ps, k, X, T):
    """Signals taken while flat, with exit: [{k_open (decision), k_close, side, reason, sd, width}]."""
    out, free = [], -1
    for e in signals(ps, k, X, T):
        if e["k_dec"] <= free:
            continue
        kx, oc = trade_path(ps, e, k)
        out.append({"k_open": e["k_dec"], "k_close": kx, "side": e["side"], "reason": {"returned": "cross", "timeout": "time"}.get(oc, oc), "sd": e["sd"], "width": k + 2 - e["z_dec"], "z_dec": e["z_dec"]})
        free = kx
    return out


def part1_events(ps, k, X, T, last_k):
    out = []
    for e in signals(ps, k, X, T):
        if e["k_dec"] >= last_k:
            break
        kx, oc = trade_path(ps, e, k)
        out.append({"k": e["k_dec"], "side": e["side"], "k_exit": kx, "outcome": {"timeout": "timeout"}.get(oc, oc), "z_dec": e["z_dec"]})
    return out


# ---------------------------------------------------------------------------------------------------------- universe without D-051
def build_units_v5(extra_symbols=()):
    """Like pairs_def.build_units but WITHOUT the module's own D-051 (the loader rules apply); also the energy and share symbols. Returns the same tuple (d051 list is empty)."""
    import contextlib  # noqa: F401, PLC0415
    from research.p3_atlas import common as C   # noqa: PLC0415
    from research.p3_portfolio import universe as UV   # noqa: PLC0415
    from research.p3_search2 import conv as V   # noqa: PLC0415
    from research.p3_structures import data as D   # noqa: PLC0415
    need = {s for p in P.PAIRS for s in p[1:]} | {s for p in P.SHARE_PAIRS for s in p} | set(extra_symbols)
    units, specs, conv, left, track_of = {}, {}, {}, [], {}
    st, _ = C.cost_tables()
    sp = D.specs_all()
    outside = []
    for track in ("long", "recent"):
        rows, lo = UV.candidate_rows(["commodity", "index", "share_us"], track=track)
        for r in rows:
            if r["symbol"] not in need or r["symbol"] in units:
                continue
            try:
                u = V.prep_unit(r, "D1", st)
                spec = sp.get(u.symbol)
                if spec is None:
                    raise KeyError("no symbol specification")
                UV._engine_ready(u, spec, "D1", conv)
            except Exception as e:      # noqa: BLE001 - left out and listed
                left.append({"symbol": r["symbol"], "reason": "%s: %s" % (type(e).__name__, str(e)[:160])})
                continue
            units[u.symbol], specs[u.symbol], track_of[u.symbol] = u, spec, track
    # DECISION s8: instruments of the fixed pair list that are on the discovery list but outside the stage-1 active cells (cost / history screens of the cells) are loaded directly from
    # the instrument table with their own track; the loader rules apply the same way. They are listed in the run record as 'outside the stage-1 cells'.
    g = C.universe_table()
    for sym in sorted(need - set(units)):
        m = g[g["symbol"] == sym]
        if not len(m):
            left.append({"symbol": sym, "reason": "not in the instrument table"})
            continue
        r = {"symbol": sym, "file_name": str(m["file_name"].iloc[0]), "group": str(m["group"].iloc[0])}
        try:
            u = V.prep_unit(r, "D1", st)
            spec = sp.get(u.symbol)
            if spec is None:
                raise KeyError("no symbol specification")
            UV._engine_ready(u, spec, "D1", conv)
        except Exception as e:      # noqa: BLE001
            left.append({"symbol": sym, "reason": "%s: %s" % (type(e).__name__, str(e)[:160])})
            continue
        units[sym], specs[sym], track_of[sym] = u, spec, str(m["track"].iloc[0])
        outside.append(sym)
    build_units_v5.outside = outside
    return units, specs, conv, left, track_of, []


# ---------------------------------------------------------------------------------------------------------- engine side
def build_events2(units, pairs, n, k, X, T):
    """({symbol: {bar: [action]}}, rows) for PairBook: the notional uses an effective sd = sd x width / 2 because PairBook divides by 2 sd (s3r form)."""
    ev = {s: {} for s in units}
    rows = []
    for g, a, b in pairs:
        u1, u2 = units[a], units[b]
        ps = P.pair_series(u1, u2, n)
        for m, e in enumerate(part2_trades(ps, k, X, T)):
            key = (a, b, m)
            ko, kc = e["k_open"], e["k_close"]
            d1 = -e["side"]
            sd_eff = e["sd"] * e["width"] / 2.0
            bo1, bo2 = int(ps["i1"][ko]), int(ps["i2"][ko])
            ev[a].setdefault(bo1, []).append(("open", key, d1, sd_eff, b, float(u2.c[bo2]), float(u1.c[bo1])))
            ev[b].setdefault(bo2, []).append(("open", key, -d1, sd_eff, a, float(u1.c[bo1]), float(u2.c[bo2])))
            if e["reason"] != "end":
                ev[a].setdefault(int(ps["i1"][kc]), []).append(("close", key))
                ev[b].setdefault(int(ps["i2"][kc]), []).append(("close", key))
            rows.append({"group": g, "pair": "%s-%s" % (a, b), "key": "%s|%s|%d" % (a, b, m), "k_open": ko, "k_close": kc, "day_open": int(ps["days"][ko]),
                         "day_close": int(ps["days"][kc]), "side": e["side"], "reason": e["reason"], "sd": e["sd"], "z_dec": e["z_dec"]})
    return ev, rows


def run_definition2(Un, pairs, n, k, X, T, start=10_000.0):
    """As accounts.run_definition with the s3s events."""
    from research.p3_pairs import accounts as ACC   # noqa: PLC0415
    from research.p3_portfolio import account as AC   # noqa: PLC0415
    ev, rows = build_events2({u.symbol: u for u in Un.units}, pairs, n, k, X, T)
    res, bk = ACC.simulate(Un, ev, False, start)
    yrs = ACC.years_of(Un)
    cnt = dict(bk.cnt)
    sig = max(cnt.get("pair_signals", 0), 1)
    ex = {"pair_signals": cnt.get("pair_signals", 0), "declined_min_volume": cnt.get("declined_min_volume", 0), "declined_share": cnt.get("declined_min_volume", 0) / sig,
          "legs_placed": cnt.get("legs_placed", 0), "rejected_margin": int(res.counters.get("rejected_margin", 0)), "boundary": Un.boundary,
          "commission_established": bool(res.meta["commission_established"])}
    fig = AC.account(res, Un.boundary, yrs, start, ex)
    rz, _ = ACC.simulate(Un, ev, True, start)
    fz = AC.account(rz, Un.boundary, yrs, start)
    for kk in ("mean_w", "t_w", "A_mean", "A_t", "B_mean", "B_t", "ret_per_year", "max_dd", "net_usd", "passed_A"):
        fig["zero_" + kk] = fz[kk]
    return fig, res, bk, pd.DataFrame(rows)


def events_frame2(units, specs, conv, pair, n, k, X, T, boundary):
    from research.p3_pairs import part1 as P1   # noqa: PLC0415
    g, a, b = pair
    u1, u2 = units[a], units[b]
    ps = P.pair_series(u1, u2, n)
    lastk = int(np.searchsorted(ps["days"] * 86400, boundary))
    rows = []
    for e in part1_events(ps, k, X, T, lastk):
        kd, kx, side = e["k"], e["k_exit"], e["side"]
        b1, b2 = int(ps["i1"][kd]) + 1, int(ps["i2"][kd]) + 1
        x1, x2 = int(ps["i1"][kx]) + 1, int(ps["i2"][kx]) + 1
        if e["outcome"] == "end" or max(b1, x1) >= len(u1.t) or max(b2, x2) >= len(u2.t):
            continue
        r1 = P1.leg_cost_gross(u1, specs[a], conv, -side, b1, x1)
        r2 = P1.leg_cost_gross(u2, specs[b], conv, side, b2, x2)
        rows.append({"group": g, "pair": "%s-%s" % (a, b), "n": n, "k": k, "X": X, "T": T, "day": int(ps["days"][kd]), "outcome": e["outcome"], "bars": kx - kd, "side": side,
                     "entry_absz": e["z_dec"], "gross_pct": 100.0 * (r1[0] + r2[0]) / 2.0, "spread_pct": 100.0 * (r1[1] + r2[1]) / 2.0,
                     "commission_pct": 100.0 * (r1[2] + r2[2]) / 2.0, "financing_pct": 100.0 * (r1[3] + r2[3]) / 2.0})
    f = pd.DataFrame(rows)
    if len(f):
        f["cost_pct"] = f["spread_pct"] + f["commission_pct"] + f["financing_pct"]
        f["net_pct"] = f["gross_pct"] - f["cost_pct"]
    return f
