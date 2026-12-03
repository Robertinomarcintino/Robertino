# -*- coding: utf-8 -*-
"""s3r named pairs (programme v1.22): fixed list, universe through the p3_portfolio builder (D-046, D-051), common-day alignment, spread z-score and the two rules.

Numbered decisions (written before the full run; also in findings.md):
 1. Spread s = ln(close 1) - ln(close 2) on COMMON days only (days on which both instruments have a D1 bar). z_k = (s_k - mean(s_{k-n..k-1})) / sd(s_{k-n..k-1}); sample standard deviation (ddof 1); the
    current value is not in the window; z is undefined (no signal) until n previous values exist or when the window sd is zero (below 1e-12: floating-point noise of an exactly constant spread).
 2. Events are decided at the close of common day k and filled at the NEXT open of each leg (engine convention, as s3o); 'open at the close' is read as 'decide at the close'.
 3. Open (part 2): flat, armed, |z_{k-1}| <= 2 < |z_k| (a crossing from inside), and |z_k| < 4 (a jump straight beyond 4 is not opened: the relation is already broken). z > 0: sell leg 1 and buy
    leg 2; z < 0 the reverse. Armed: True at the start, False after an opening, True again at the first common day with |z| < 1 (strictly).
 4. Close at the first common day after the opening with |z| >= 4 (stop), else z at zero or across zero (sign differs from the opening side or z = 0), else when 60 common days have passed since the opening day.
    The checks are in this order. A position still open on the last common day is closed by the engine at the last bar of the data.
 5. Sizing: notional per leg N = 0.5% x equity / (2 x sd of the window): a move of z from 2 to 4 is a move of 2 sd of the log spread, which loses N x 2 sd on equal-notional legs. The equity is that at the decision
    close, lots = floor(N / (close x value per price unit)) per leg, each leg rounded down on its own; if either leg rounds to zero the pair is not opened (declined for minimum volume, counted).
 6. Part 1 uses the same z, the same fills and the same exit rules as part 2 but every crossing counts (no armed rule, no overlap rule), and a time exit after 60 bars is reported as 'timeout'.
 7. Track and boundary: a pair is on the 'recent' track when one of its instruments exists only on the recent track (SpotBrent, XPDUSD), else on the 'long' track. A definition (n x group) is on the 'recent' track
    when any of its pairs is; its boundary is the s3a boundary of that track from the bar times of the instruments of the definition (harness cell_boundary). Part 1 uses the boundary of each pair's own track
    and the pair's own instruments.
 8. A pair whose instrument has no usable D1 discovery history or conversion series is left out with the reason; no other symbol is substituted."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_portfolio import universe as UV  # noqa: E402
from research.p3_search import harness as H  # noqa: E402

PAIRS = [("metals", "XAUUSD", "XAGUSD"), ("metals", "XPTUSD", "XPDUSD"), ("metals", "XAUUSD", "XPTUSD"),
         ("energy", "SpotBrent", "SpotCrude"),
         ("indices", "US500", "NAS100"), ("indices", "US500", "US30"), ("indices", "US500", "US2000"), ("indices", "GER40", "EUSTX50"),
         ("indices", "GER40", "FRA40"), ("indices", "UK100", "EUSTX50")]
SHARE_PAIRS = [("KO.US", "PEP.US"), ("V.US", "MA.US"), ("XOM.US", "CVX.US"), ("HD.US", "LOW.US"), ("JPM.US", "BAC.US"), ("GOOG.US", "GOOGL.US")]
GROUPS = ("metals", "energy", "indices", "all")
NS = (60, 120)
OPEN_Z, STOP_Z, ARM_Z, MAX_BARS = 2.0, 4.0, 1.0, 60
RISK = 0.005


def pname(p):
    return "%s-%s" % (p[1], p[2])


def build_units():
    """(units {symbol: Unit}, Universe pieces, left_out [dict], track_of {symbol: track}). Rows come from the s3o builder (stage-1 D1 cells) so D-046 / D-051 apply."""
    need = {s for p in PAIRS for s in p[1:]}
    units, left, track_of, conv, specs, d051 = {}, [], {}, {}, {}, []
    for track in ("long", "recent"):
        rows, lo = UV.candidate_rows(["commodity", "index"], track=track)
        rows = [r for r in rows if r["symbol"] in need and r["symbol"] not in units]
        if not rows:
            continue
        Un = UV.build("pairs_" + track, rows, [], track=track, tf="D1")
        for u in Un.units:
            units[u.symbol] = u
            track_of[u.symbol] = track
            specs[u.symbol] = Un.specs[u.symbol]
        conv.update(Un.conversions)
        left += Un.skipped
        d051 += Un.d051
    # a 'long' instrument also present in the recent cell is taken from the long track only (loop order)
    return units, specs, conv, left, track_of, d051


def usable_pairs(units):
    ok, out = [], []
    for g, a, b in PAIRS:
        miss = [s for s in (a, b) if s not in units]
        if miss:
            out.append({"group": g, "pair": "%s-%s" % (a, b), "reason": "no usable D1 discovery history or conversion series for " + ",".join(miss)})
        else:
            ok.append((g, a, b))
    return ok, out


def common_days(u1, u2):
    """(bar index in u1, bar index in u2, day numbers) of the days on which both have a bar."""
    d1, d2 = u1.t // 86400, u2.t // 86400
    days, i1, i2 = np.intersect1d(d1, d2, return_indices=True)
    return i1, i2, days


def zscore(s, n):
    """z_k from the previous n values (current excluded); NaN where undefined."""
    ser = pd.Series(np.asarray(s, float))
    mu = ser.rolling(n).mean().shift(1)
    sd = ser.rolling(n).std(ddof=1).shift(1)
    z = (ser - mu) / sd
    z[~(sd > 1e-12)] = np.nan
    return z.to_numpy(), sd.to_numpy()


def pair_series(u1, u2, n):
    i1, i2, days = common_days(u1, u2)
    s = np.log(u1.c[i1]) - np.log(u2.c[i2])
    z, sd = zscore(s, n)
    return {"i1": i1, "i2": i2, "days": days, "s": s, "z": z, "sd": sd}


def part2_events(ps, stop=STOP_Z):
    """Rule events on the common-day series: list of dicts {k_open, k_close, side, reason}. Decisions at the close of common day k."""
    z = ps["z"]
    n = len(z)
    out = []
    armed, pos = True, None
    for k in range(n):
        zk = z[k]
        if not np.isfinite(zk):
            continue
        if pos is not None:
            reason = None
            if abs(zk) >= stop:
                reason = "stop"
            elif zk == 0 or np.sign(zk) != pos["side"]:
                reason = "cross"
            elif k - pos["k_open"] >= MAX_BARS:
                reason = "time"
            if reason is None and k == n - 1:
                reason = "end"
            if reason:
                out.append({**pos, "k_close": k, "reason": reason})
                pos = None
        elif armed and k >= 1 and np.isfinite(z[k - 1]) and abs(z[k - 1]) <= OPEN_Z < abs(zk) < stop and k < n - 1:
            pos = {"k_open": k, "side": 1 if zk > 0 else -1, "sd": float(ps["sd"][k])}
            armed = False
        if abs(zk) < ARM_Z:
            armed = True
    return out


def part1_events(ps, last_k, stop=STOP_Z):
    """Every first close with |z| beyond 2 after |z| <= 2, decided before common day index ``last_k`` (part A only). Outcome within 60 common days."""
    z = ps["z"]
    n = len(z)
    out = []
    for k in range(1, min(n, last_k)):
        if not (np.isfinite(z[k]) and np.isfinite(z[k - 1])):
            continue
        if not (abs(z[k - 1]) <= OPEN_Z < abs(z[k])):
            continue
        side = 1 if z[k] > 0 else -1
        res, kx = "timeout", min(k + MAX_BARS, n - 1)
        for j in range(k + 1, min(k + MAX_BARS, n - 1) + 1):
            if not np.isfinite(z[j]):
                res, kx = "undefined", j
                break
            if abs(z[j]) >= stop:
                res, kx = "stop", j
                break
            if z[j] == 0 or np.sign(z[j]) != side:
                res, kx = "returned", j
                break
        out.append({"k": k, "side": side, "k_exit": kx, "outcome": res})
    return out
