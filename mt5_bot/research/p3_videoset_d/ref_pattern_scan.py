# -*- coding: utf-8 -*-
"""Second port of the "Pattern Scanner AI" indicator, written from the Pine source text, bar by bar, with the script's own helper functions rebuilt one for one (pivot lists with push / shift, newest-first
getters, near / valid / breakout tests, the eight pattern blocks in the source order, signal memory). Built-ins (ATR, pivots, SMA) from pine_ref. Not derived from ind_pattern_scan.py (only META is shared)."""
from __future__ import annotations

import numpy as np

from . import pine_ref as R
from .ind_pattern_scan import META

NAN = float("nan")


def isna(x):
    return x != x


def compute(bars: dict, **params) -> dict:
    P = dict(META["defaults"])
    bad = set(params) - set(P)
    if bad:
        raise TypeError("unknown parameters %s" % sorted(bad))
    P.update(params)
    if P["tol_mode"] not in ("ATR", "Percent"):
        raise ValueError("tol_mode")
    OPEN = [float(x) for x in bars["o"]]
    HIGH = [float(x) for x in bars["h"]]
    LOW = [float(x) for x in bars["l"]]
    CLOSE = [float(x) for x in bars["c"]]
    VOL = [float(x) for x in bars["v"]]
    N = len(CLOSE)
    ATR = R.atr(HIGH, LOW, CLOSE, 14)
    PH = R.pivothigh(HIGH, P["pivot_left"], P["pivot_right"], P["pivot_ties"])
    PL = R.pivotlow(LOW, P["pivot_left"], P["pivot_right"], P["pivot_ties"])
    VSMA = R.sma(VOL, 20)
    tol_percent = P["tol_pct"] / 100.0

    keys = list(META["outputs"])
    res = {k: [] for k in keys}
    high_values, high_bars, low_values, low_bars = [], [], [], []
    prev_signal_index = -10000

    for bar_index in range(N):
        atr = ATR[bar_index]
        close = CLOSE[bar_index]
        opn = OPEN[bar_index]
        prev_close = CLOSE[bar_index - 1] if bar_index > 0 else NAN
        volume = VOL[bar_index]
        ph, pl = PH[bar_index], PL[bar_index]

        if not isna(ph):
            high_values.append(ph)
            high_bars.append(bar_index - P["pivot_right"])
            if len(high_values) > 20:
                high_values.pop(0)
                high_bars.pop(0)
        if not isna(pl):
            low_values.append(pl)
            low_bars.append(bar_index - P["pivot_right"])
            if len(low_values) > 20:
                low_values.pop(0)
                low_bars.pop(0)

        def hi_px(i):
            return high_values[len(high_values) - 1 - i] if len(high_values) > i else NAN

        def hi_bar(i):
            return high_bars[len(high_bars) - 1 - i] if len(high_bars) > i else NAN

        def lo_px(i):
            return low_values[len(low_values) - 1 - i] if len(low_values) > i else NAN

        def lo_bar(i):
            return low_bars[len(low_bars) - 1 - i] if len(low_bars) > i else NAN

        def tol_abs():
            return atr * P["tol_atr"] if P["tol_mode"] == "ATR" else close * tol_percent

        def near(a, b):
            return (not isna(a)) and (not isna(b)) and abs(a - b) <= tol_abs()

        def volume_passes():
            if not P["use_vol"]:
                return True
            if isna(volume):
                return True
            return volume > VSMA[bar_index] * P["vol_mult"]

        def body_bottom(lvl):
            return (not P["use_body"]) or min(opn, close) < lvl

        def body_top(lvl):
            return (not P["use_body"]) or max(opn, close) > lvl

        def breaks_down(lvl):
            return (not isna(lvl)) and close < lvl - atr * P["conf_atr"] and prev_close >= lvl - atr * P["conf_atr"] and body_bottom(lvl) and volume_passes()

        def breaks_up(lvl):
            return (not isna(lvl)) and close > lvl + atr * P["conf_atr"] and prev_close <= lvl + atr * P["conf_atr"] and body_top(lvl) and volume_passes()

        def valid(entry, stop, target, start_x):
            gap_ok = bar_index - prev_signal_index >= P["cooldown"]
            span = bar_index - start_x
            span_ok = span >= P["min_bars"] and span <= P["max_bars"]
            height_ok = abs(entry - stop) >= atr * P["min_height"] * 0.5 and abs(target - entry) >= atr * P["min_height"]
            risk = abs(entry - stop)
            den = max(risk, P["mintick"])
            num = abs(target - entry)
            rr = (num / den) if den != 0.0 else (NAN if num == 0.0 else float("inf"))
            return gap_ok and span_ok and height_ok and rr + 0.15 >= P["min_rr"]

        pat = {k: False for k in ("DT", "DB", "TT", "TB", "HS", "IHS", "WR", "WF")}
        lev = {}       # pattern -> (entry, stop, target, bear)

        # double top
        if P["show_dt"] and near(hi_px(0), hi_px(1)) and not isna(lo_px(0)) and lo_px(0) < min(hi_px(0), hi_px(1)) and lo_bar(0) > hi_bar(1) and lo_bar(0) < hi_bar(0):
            neck = lo_px(0)
            top = max(hi_px(0), hi_px(1))
            h = (hi_px(0) + hi_px(1)) / 2.0 - neck
            if breaks_down(neck) and valid(neck, top, neck - h, hi_bar(1)):
                pat["DT"] = True
                lev["DT"] = (neck, top, neck - h, True)
        # double bottom
        if P["show_dt"] and near(lo_px(0), lo_px(1)) and not isna(hi_px(0)) and hi_px(0) > max(lo_px(0), lo_px(1)) and hi_bar(0) > lo_bar(1) and hi_bar(0) < lo_bar(0):
            neck = hi_px(0)
            bot = min(lo_px(0), lo_px(1))
            h = neck - (lo_px(0) + lo_px(1)) / 2.0
            if breaks_up(neck) and valid(neck, bot, neck + h, lo_bar(1)):
                pat["DB"] = True
                lev["DB"] = (neck, bot, neck + h, False)
        # triple top
        if P["show_tt"] and near(hi_px(0), hi_px(1)) and near(hi_px(1), hi_px(2)) and not isna(lo_px(0)) and not isna(lo_px(1)):
            neck = min(lo_px(0), lo_px(1))
            top = max(hi_px(0), max(hi_px(1), hi_px(2)))
            h = (hi_px(0) + hi_px(1)) / 2.0 - neck
            if breaks_down(neck) and valid(neck, top, neck - h, hi_bar(2)):
                pat["TT"] = True
                lev["TT"] = (neck, top, neck - h, True)
        # triple bottom
        if P["show_tt"] and near(lo_px(0), lo_px(1)) and near(lo_px(1), lo_px(2)) and not isna(hi_px(0)) and not isna(hi_px(1)):
            neck = max(hi_px(0), hi_px(1))
            bot = min(lo_px(0), min(lo_px(1), lo_px(2)))
            h = neck - (lo_px(0) + lo_px(1)) / 2.0
            if breaks_up(neck) and valid(neck, bot, neck + h, lo_bar(2)):
                pat["TB"] = True
                lev["TB"] = (neck, bot, neck + h, False)
        # head and shoulders
        if P["show_hs"] and not isna(hi_px(2)) and not isna(lo_px(1)) and hi_px(1) > hi_px(0) + tol_abs() and hi_px(1) > hi_px(2) + tol_abs() and near(hi_px(0), hi_px(2)):
            neck = (lo_px(0) + lo_px(1)) / 2.0
            h = hi_px(1) - neck
            if breaks_down(neck) and valid(neck, hi_px(1), neck - h, hi_bar(2)):
                pat["HS"] = True
                lev["HS"] = (neck, hi_px(1), neck - h, True)
        # inverse head and shoulders
        if P["show_hs"] and not isna(lo_px(2)) and not isna(hi_px(1)) and lo_px(1) < lo_px(0) - tol_abs() and lo_px(1) < lo_px(2) - tol_abs() and near(lo_px(0), lo_px(2)):
            neck = (hi_px(0) + hi_px(1)) / 2.0
            h = neck - lo_px(1)
            if breaks_up(neck) and valid(neck, lo_px(1), neck + h, lo_bar(2)):
                pat["IHS"] = True
                lev["IHS"] = (neck, lo_px(1), neck + h, False)
        # wedges
        if P["show_wedge"] and not isna(hi_px(2)) and not isna(lo_px(2)):
            r2 = hi_px(2) - lo_px(2)
            r0 = hi_px(0) - lo_px(0)
            converging = r0 < r2 * 0.7 and r2 > atr * P["min_height"]
            up_slope = hi_px(0) > hi_px(1) and hi_px(1) > hi_px(2) and lo_px(0) > lo_px(1) and lo_px(1) > lo_px(2)
            down_slope = hi_px(0) < hi_px(1) and hi_px(1) < hi_px(2) and lo_px(0) < lo_px(1) and lo_px(1) < lo_px(2)
            xs = min(hi_bar(2), lo_bar(2))
            if converging and up_slope and breaks_down(lo_px(0)):
                if valid(lo_px(0), hi_px(0), lo_px(0) - r2, xs):
                    pat["WR"] = True
                    lev["WR"] = (lo_px(0), hi_px(0), lo_px(0) - r2, True)
            if converging and down_slope and breaks_up(hi_px(0)):
                if valid(hi_px(0), lo_px(0), hi_px(0) + r2, xs):
                    pat["WF"] = True
                    lev["WF"] = (hi_px(0), lo_px(0), hi_px(0) + r2, False)

        down_signal = pat["DT"] or pat["TT"] or pat["HS"] or pat["WR"]
        up_signal = pat["DB"] or pat["TB"] or pat["IHS"] or pat["WF"]
        if down_signal or up_signal:
            prev_signal_index = bar_index

        # level read-out (the script computes these inside its drawing routine): name picked by the alert order
        order = ["DT", "TT", "HS", "WR", "DB", "TB", "IHS", "WF"]
        code = 0
        for idx, nm in enumerate(order, 1):
            if pat[nm]:
                code = idx
                break
        levels = {k: NAN for k in keys if k.startswith(("bear_", "bull_")) and not k.endswith("signal")}
        for side_bear in (True, False):
            for nm in order:
                if pat[nm] and lev[nm][3] == side_bear:
                    entry, stop, target, bear = lev[nm]
                    pre = "bear_" if bear else "bull_"
                    buffered_stop = stop + atr * P["stop_atr"] if bear else stop - atr * P["stop_atr"]
                    retest = entry + atr * P["retest_atr"] if bear else entry - atr * P["retest_atr"]
                    height = abs(target - entry)
                    target2 = entry - height * P["tp2_mult"] if bear else entry + height * P["tp2_mult"]
                    levels[pre + "entry"] = entry
                    levels[pre + "stop"] = stop
                    levels[pre + "stop_adj"] = buffered_stop
                    levels[pre + "target"] = target
                    levels[pre + "target2"] = target2
                    levels[pre + "retest"] = retest
                    break

        res["atr"].append(atr)
        res["piv_high"].append(ph)
        res["piv_low"].append(pl)
        res["pattern_code"].append(float(code))
        res["pat_dt"].append(pat["DT"])
        res["pat_tt"].append(pat["TT"])
        res["pat_hs"].append(pat["HS"])
        res["pat_wr"].append(pat["WR"])
        res["pat_db"].append(pat["DB"])
        res["pat_tb"].append(pat["TB"])
        res["pat_ihs"].append(pat["IHS"])
        res["pat_wf"].append(pat["WF"])
        res["bear_signal"].append(down_signal)
        res["bull_signal"].append(up_signal)
        res["pivot_high_mark"].append(bool(P["show_piv"] and not isna(ph)))
        res["pivot_low_mark"].append(bool(P["show_piv"] and not isna(pl)))
        for k, val in levels.items():
            res[k].append(val)
    return {k: np.asarray(v, dtype=np.float64) for k, v in res.items()}
