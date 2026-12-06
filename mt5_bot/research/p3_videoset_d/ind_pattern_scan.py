# -*- coding: utf-8 -*-
"""Fast port (pine_ta series + one Python loop for the pivot lists) of the "Pattern Scanner AI" chart-pattern indicator (Pine v6, source file named in META). Engineering only.

Chain of the script, in the order ported here:
  ATR(14) and confirmed pivots (high / low, left and right length) -> two bounded lists of the last 20 pivots (value and bar of the pivot itself) -> per bar, eight pattern tests that read the newest
  one to three pivots of each list -> breakout test on the current bar (close beyond a level shifted by a fraction of ATR, previous close not beyond, optional body and volume tests) -> validity test
  (cooldown since the last signal, width in bars, height against ATR, reward/risk) -> pattern flag of the bar -> bear / bull signal -> signal-bar memory used by the cooldown.
The script processes every bar (no last-N restriction). Its drawings (lines, labels, boxes) are created on the signal bar only and never change values; they are not outputs. The numbers behind them (entry,
stops, targets, retest) are outputs. When more than one pattern of one direction fires on the same bar, the level outputs show the first of the order: bear double top, triple top, head and shoulders,
rising wedge; bull double bottom, triple bottom, inverse head and shoulders, falling wedge (the order in which the script itself names the alert).
Volume (tick volume in our data) only enters through the optional volume filter, which is off by default.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as ta

META = {
    "name": "Pattern Scanner AI (double/triple top-bottom, head and shoulders, wedges)",
    "author": "AlgoCode",
    "source_file": "/home/user/owner_private/indicators/videos/pattern_scanner_ai__AlgoCode__v2.3_owner_paste.pine",
    "source_sha256": "463861006713ae75cdbf47a8adb582ef858f9d35314d576ece891e28cab5777e",
    "pine_version": 6,
    "defaults": {
        "pivot_left": 5, "pivot_right": 5, "tol_mode": "ATR", "tol_atr": 1.0, "tol_pct": 1.0, "min_height": 0.5, "max_bars": 200, "min_bars": 10, "min_rr": 0.8, "cooldown": 10,
        "conf_atr": 0.05, "use_body": True, "use_vol": False, "vol_mult": 1.2, "retest_atr": 0.25, "stop_atr": 0.25, "tp2_mult": 1.618,
        "show_dt": True, "show_tt": True, "show_hs": True, "show_wedge": True, "show_piv": False,
        "pivot_ties": "all", "mintick": 0.0,
    },
    "outputs": {
        "atr": {"kind": "line", "desc": "ATR(14) used for every tolerance, buffer and height test"},
        "piv_high": {"kind": "value", "desc": "price of a pivot high on its confirming bar (pivot_right bars after it), NaN otherwise"},
        "piv_low": {"kind": "value", "desc": "price of a pivot low on its confirming bar, NaN otherwise"},
        "pattern_code": {"kind": "value", "desc": "pattern of the bar in the script's alert order: 1 double top, 2 triple top, 3 head and shoulders, 4 rising wedge, 5 double bottom, 6 triple bottom, 7 inverse head and shoulders, 8 falling wedge, 0 none"},
        "pat_dt": {"kind": "event", "desc": "double top completed on this (breakout) bar: bearish"},
        "pat_tt": {"kind": "event", "desc": "triple top completed on this bar: bearish"},
        "pat_hs": {"kind": "event", "desc": "head and shoulders completed on this bar: bearish"},
        "pat_wr": {"kind": "event", "desc": "rising wedge completed on this bar: bearish"},
        "pat_db": {"kind": "event", "desc": "double bottom completed on this bar: bullish"},
        "pat_tb": {"kind": "event", "desc": "triple bottom completed on this bar: bullish"},
        "pat_ihs": {"kind": "event", "desc": "inverse head and shoulders completed on this bar: bullish"},
        "pat_wf": {"kind": "event", "desc": "falling wedge completed on this bar: bullish"},
        "bear_signal": {"kind": "event", "desc": "plotted down-triangle and bearish alert: any bearish pattern on this bar"},
        "bull_signal": {"kind": "event", "desc": "plotted up-triangle and bullish alert: any bullish pattern on this bar"},
        "pivot_high_mark": {"kind": "event", "desc": "optional pivot-high dot (only with show_piv); the original plots it pivot_right bars to the left, here it stays on the confirming bar"},
        "pivot_low_mark": {"kind": "event", "desc": "optional pivot-low dot (only with show_piv); original plots it pivot_right bars to the left, here on the confirming bar"},
        "bear_entry": {"kind": "zone", "desc": "bearish setup: breakout (neck) level, on the signal bar only, else NaN"},
        "bear_stop": {"kind": "zone", "desc": "bearish setup: pattern extreme used as stop reference, before the ATR buffer"},
        "bear_stop_adj": {"kind": "zone", "desc": "bearish setup: stop line as drawn (extreme + stop buffer * ATR)"},
        "bear_target": {"kind": "zone", "desc": "bearish setup: first target (measured move)"},
        "bear_target2": {"kind": "zone", "desc": "bearish setup: second target (entry - height * target-2 multiple)"},
        "bear_retest": {"kind": "zone", "desc": "bearish setup: retest level (entry + retest offset * ATR); drawn only if the retest option is on, value computed always"},
        "bull_entry": {"kind": "zone", "desc": "bullish setup: breakout (neck) level, on the signal bar only, else NaN"},
        "bull_stop": {"kind": "zone", "desc": "bullish setup: pattern extreme used as stop reference, before the ATR buffer"},
        "bull_stop_adj": {"kind": "zone", "desc": "bullish setup: stop line as drawn (extreme - stop buffer * ATR)"},
        "bull_target": {"kind": "zone", "desc": "bullish setup: first target (measured move)"},
        "bull_target2": {"kind": "zone", "desc": "bullish setup: second target (entry + height * target-2 multiple)"},
        "bull_retest": {"kind": "zone", "desc": "bullish setup: retest level (entry - retest offset * ATR)"},
    },
}

_NAN = float("nan")
_ORDER = ("dt", "tt", "hs", "wr", "db", "tb", "ihs", "wf")
_BEAR = ("dt", "tt", "hs", "wr")


def compute(bars: dict, **params) -> dict:
    p = dict(META["defaults"])
    unknown = set(params) - set(p)
    if unknown:
        raise TypeError("unknown parameters %s" % sorted(unknown))
    p.update(params)
    if p["tol_mode"] not in ("ATR", "Percent"):
        raise ValueError("tol_mode must be 'ATR' or 'Percent'")
    o = np.asarray(bars["o"], dtype=np.float64)
    h = np.asarray(bars["h"], dtype=np.float64)
    l = np.asarray(bars["l"], dtype=np.float64)
    c = np.asarray(bars["c"], dtype=np.float64)
    v = np.asarray(bars["v"], dtype=np.float64)
    n = len(c)

    atr = ta.atr(h, l, c, 14)
    ph = ta.pivothigh(h, p["pivot_left"], p["pivot_right"], p["pivot_ties"])
    pl = ta.pivotlow(l, p["pivot_left"], p["pivot_right"], p["pivot_ties"])
    vsma = ta.sma(v, 20) if p["use_vol"] else np.full(n, _NAN)
    c1 = ta.shift(c, 1)
    tol_pct = p["tol_pct"] / 100.0
    mintick = p["mintick"]

    flags = {k: np.zeros(n, dtype=bool) for k in _ORDER}
    lv = {k: np.full(n, _NAN) for k in ("bear_entry", "bear_stop", "bear_stop_adj", "bear_target", "bear_target2", "bear_retest",
                                         "bull_entry", "bull_stop", "bull_stop_adj", "bull_target", "bull_target2", "bull_retest")}
    code = np.zeros(n)

    hv, hb, lvv, lb = [], [], [], []          # newest pivot last; at most 20 kept
    last_sig = -10000
    for i in range(n):
        if ph[i] == ph[i]:
            hv.append(ph[i]); hb.append(i - p["pivot_right"])
            if len(hv) > 20:
                hv.pop(0); hb.pop(0)
        if pl[i] == pl[i]:
            lvv.append(pl[i]); lb.append(i - p["pivot_right"])
            if len(lvv) > 20:
                lvv.pop(0); lb.pop(0)
        a = atr[i]
        cl = c[i]

        def GH(k): return hv[-1 - k] if len(hv) > k else _NAN
        def GHB(k): return hb[-1 - k] if len(hb) > k else _NAN
        def GL(k): return lvv[-1 - k] if len(lvv) > k else _NAN
        def GLB(k): return lb[-1 - k] if len(lb) > k else _NAN

        tol = a * p["tol_atr"] if p["tol_mode"] == "ATR" else cl * tol_pct

        def near(x, y):
            return x == x and y == y and abs(x - y) <= tol

        buf = a * p["conf_atr"]
        vol_ok = (not p["use_vol"]) or (v[i] != v[i]) or (v[i] > vsma[i] * p["vol_mult"])
        body_lo = min(o[i], cl)
        body_hi = max(o[i], cl)

        def br_dn(x):
            return (x == x) and cl < x - buf and c1[i] >= x - buf and ((not p["use_body"]) or body_lo < x) and vol_ok

        def br_up(x):
            return (x == x) and cl > x + buf and c1[i] <= x + buf and ((not p["use_body"]) or body_hi > x) and vol_ok

        def valid(entry, stop, target, xs):
            ok_gap = i - last_sig >= p["cooldown"]
            width = i - xs
            ok_w = width >= p["min_bars"] and width <= p["max_bars"]
            ok_h = abs(entry - stop) >= a * p["min_height"] * 0.5 and abs(target - entry) >= a * p["min_height"]
            risk = abs(entry - stop)
            rr = abs(target - entry) / max(risk, mintick) if max(risk, mintick) != 0.0 else _NAN
            return bool(ok_gap and ok_w and ok_h and rr + 0.15 >= p["min_rr"])

        fired = {}          # name -> (bear, entry, stop, target)
        h0, h1, h2 = GH(0), GH(1), GH(2)
        l0, l1, l2 = GL(0), GL(1), GL(2)

        if p["show_dt"] and near(h0, h1) and l0 == l0 and l0 < min(h0, h1) and GLB(0) > GHB(1) and GLB(0) < GHB(0):
            neck, top = l0, max(h0, h1)
            hh = (h0 + h1) / 2.0 - neck
            if br_dn(neck) and valid(neck, top, neck - hh, GHB(1)):
                fired["dt"] = (True, neck, top, neck - hh)
        if p["show_dt"] and near(l0, l1) and h0 == h0 and h0 > max(l0, l1) and GHB(0) > GLB(1) and GHB(0) < GLB(0):
            neck, bot = h0, min(l0, l1)
            hh = neck - (l0 + l1) / 2.0
            if br_up(neck) and valid(neck, bot, neck + hh, GLB(1)):
                fired["db"] = (False, neck, bot, neck + hh)
        if p["show_tt"] and near(h0, h1) and near(h1, h2) and l0 == l0 and l1 == l1:
            neck, top = min(l0, l1), max(h0, max(h1, h2))
            hh = (h0 + h1) / 2.0 - neck
            if br_dn(neck) and valid(neck, top, neck - hh, GHB(2)):
                fired["tt"] = (True, neck, top, neck - hh)
        if p["show_tt"] and near(l0, l1) and near(l1, l2) and h0 == h0 and h1 == h1:
            neck, bot = max(h0, h1), min(l0, min(l1, l2))
            hh = neck - (l0 + l1) / 2.0
            if br_up(neck) and valid(neck, bot, neck + hh, GLB(2)):
                fired["tb"] = (False, neck, bot, neck + hh)
        if p["show_hs"] and h2 == h2 and l1 == l1 and h1 > h0 + tol and h1 > h2 + tol and near(h0, h2):
            neck = (l0 + l1) / 2.0
            hh = h1 - neck
            if br_dn(neck) and valid(neck, h1, neck - hh, GHB(2)):
                fired["hs"] = (True, neck, h1, neck - hh)
        if p["show_hs"] and l2 == l2 and h1 == h1 and l1 < l0 - tol and l1 < l2 - tol and near(l0, l2):
            neck = (h0 + h1) / 2.0
            hh = neck - l1
            if br_up(neck) and valid(neck, l1, neck + hh, GLB(2)):
                fired["ihs"] = (False, neck, l1, neck + hh)
        if p["show_wedge"] and h2 == h2 and l2 == l2:
            r2 = h2 - l2
            r0 = h0 - l0
            conv = r0 < r2 * 0.7 and r2 > a * p["min_height"]
            rising = h0 > h1 and h1 > h2 and l0 > l1 and l1 > l2
            falling = h0 < h1 and h1 < h2 and l0 < l1 and l1 < l2
            xs = min(GHB(2), GLB(2))
            if conv and rising and br_dn(l0):
                if valid(l0, h0, l0 - r2, xs):
                    fired["wr"] = (True, l0, h0, l0 - r2)
            if conv and falling and br_up(h0):
                if valid(h0, l0, h0 + r2, xs):
                    fired["wf"] = (False, h0, l0, h0 + r2)

        first = {True: None, False: None}
        for k in _ORDER:               # alert order: dt, tt, hs, wr, db, tb, ihs, wf
            if k in fired:
                flags[k][i] = True
                if first[fired[k][0]] is None:
                    first[fired[k][0]] = k
        if first[True] is not None or first[False] is not None:
            last_sig = i
        for bear, pre in ((True, "bear_"), (False, "bull_")):
            k = first[bear]
            if k is None:
                continue
            _, entry, stop, target = fired[k]
            stop_adj = stop + a * p["stop_atr"] if bear else stop - a * p["stop_atr"]
            retest = entry + a * p["retest_atr"] if bear else entry - a * p["retest_atr"]
            height = abs(target - entry)
            target2 = entry - height * p["tp2_mult"] if bear else entry + height * p["tp2_mult"]
            lv[pre + "entry"][i] = entry
            lv[pre + "stop"][i] = stop
            lv[pre + "stop_adj"][i] = stop_adj
            lv[pre + "target"][i] = target
            lv[pre + "target2"][i] = target2
            lv[pre + "retest"][i] = retest
        for ci, k in enumerate(_ORDER, 1):
            if k in fired:
                code[i] = ci
                break

    bear_sig = flags["dt"] | flags["tt"] | flags["hs"] | flags["wr"]
    bull_sig = flags["db"] | flags["tb"] | flags["ihs"] | flags["wf"]
    out = {"atr": atr, "piv_high": ph, "piv_low": pl, "pattern_code": code,
           "pat_dt": flags["dt"], "pat_tt": flags["tt"], "pat_hs": flags["hs"], "pat_wr": flags["wr"],
           "pat_db": flags["db"], "pat_tb": flags["tb"], "pat_ihs": flags["ihs"], "pat_wf": flags["wf"],
           "bear_signal": bear_sig, "bull_signal": bull_sig,
           "pivot_high_mark": (np.isfinite(ph) if p["show_piv"] else np.zeros(n, dtype=bool)),
           "pivot_low_mark": (np.isfinite(pl) if p["show_piv"] else np.zeros(n, dtype=bool))}
    out.update(lv)
    return out
