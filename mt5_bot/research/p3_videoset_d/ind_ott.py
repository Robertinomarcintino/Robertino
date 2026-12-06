# -*- coding: utf-8 -*-
"""Fast port of the 'Optimized Trend Tracker' (OTT) indicator (Pine v4, source in the private folder). Engineering rebuild only.

Logic (own words): a moving average (eight selectable types) is wrapped in a percentage trailing band (long stop below, short stop above, ratcheting), a direction flag picks one of the two, and the
OTT line is that stop pushed a little further away by the percent input. The line the script PLOTS and uses for all signals is the OTT of two bars earlier (a lag, no look-ahead). Signals:
moving average vs. that line, price vs. that line, and the colour change (that line against itself one bar earlier).
"""
from __future__ import annotations

import math

import numpy as np

from . import pine_ta as T

META = {
    "name": "Optimized Trend Tracker (OTT)",
    "author": "KivancOzbilgic",
    "source_file": "/home/user/owner_private/indicators/videos/optimized_trend_tracker__KivancOzbilgic__vNA_owner_paste.pine",
    "source_sha256": "71b89d0071a5625b1ff0650fb12aeccbf43f493d852c8842b131f36d1a85c80c",
    "pine_version": 4,
    "defaults": {"src": "close", "length": 2, "percent": 1.4, "mav": "VAR"},
    "outputs": {
        "mavg": {"kind": "line", "desc": "the selected moving average (the 'Support Line', drawn only if its input is on)."},
        "ott": {"kind": "line", "desc": "OTT of the current bar (unshifted; used for label height and the colour fill)."},
        "ott_line": {"kind": "line", "desc": "the plotted OTT line = OTT of two bars earlier, na replaced by 0 (as the script plots it). Stop / zone role."},
        "ott2": {"kind": "line", "desc": "OTT of two bars earlier with na kept (the series all signals use)."},
        "ott3": {"kind": "line", "desc": "OTT of three bars earlier with na kept."},
        "mt": {"kind": "line", "desc": "the chosen trailing stop (long stop if dir is +1, else short stop) before the percent push."},
        "dir": {"kind": "side", "desc": "+1 / -1 internal direction of the trailing band (starts +1). Direction role."},
        "ott_color": {"kind": "side", "desc": "colour state of the OTT line: +1 green when ott2 > ott3, -1 red otherwise (also when na)."},
        "fill_state": {"kind": "side", "desc": "highlight fill: +1 green when the moving average is above the current OTT, -1 red when below, 0 otherwise. Direction role."},
        "ott_up": {"kind": "event", "desc": "ott2 crosses over ott3 (OTT turns green; alert 'GREEN ALERT'; the 'Buy' mark of the colour-change group). Signal, long."},
        "ott_down": {"kind": "event", "desc": "ott2 crosses under ott3 (alert 'RED ALERT'; colour-change 'Sell'). Signal, short."},
        "ott_flip": {"kind": "event", "desc": "either colour change (alert 'Color ALARM')."},
        "line_buy": {"kind": "event", "desc": "moving average crosses over ott2 (the default 'Buy' mark and alert 'Support Line BUY SIGNAL'). Signal, long."},
        "line_sell": {"kind": "event", "desc": "moving average crosses under ott2 (default 'Sell' mark and alert). Signal, short."},
        "line_cross": {"kind": "event", "desc": "moving average crosses ott2 either way (alert 'Cross Alert')."},
        "price_buy": {"kind": "event", "desc": "source crosses over ott2 (price 'Buy' mark and alert 'PRICE OVER OTT')."},
        "price_sell": {"kind": "event", "desc": "source crosses under ott2 (price 'Sell' mark and alert)."},
        "price_cross": {"kind": "event", "desc": "source crosses ott2 either way (alert 'Price Cross Alert')."},
    },
}

_SRC = ("close", "open", "high", "low", "hl2", "hlc3", "ohlc4")
_MAV = ("SMA", "EMA", "WMA", "TMA", "VAR", "WWMA", "ZLEMA", "TSF")


def _source(bars, src):
    if not isinstance(src, str):
        return np.asarray(src, dtype=np.float64)
    if src not in _SRC:
        raise ValueError("src must be one of %s" % (_SRC,))
    if src == "hl2":
        return T.hl2(bars["h"], bars["l"])
    if src == "hlc3":
        return T.hlc3(bars["h"], bars["l"], bars["c"])
    if src == "ohlc4":
        return T.ohlc4(bars["o"], bars["h"], bars["l"], bars["c"])
    return np.asarray(bars[{"close": "c", "open": "o", "high": "h", "low": "l"}[src]], dtype=np.float64)


def _var(src, length):
    n = len(src)
    valpha = 2.0 / (length + 1)
    prev1 = T.shift(src, 1)
    up = np.where(src > prev1, src - prev1, 0.0)
    dn = np.where(src < prev1, prev1 - src, 0.0)
    vud = T.msum(up, 9)
    vdd = T.msum(dn, 9)
    cmo = T.nz(T.div(vud - vdd, vud + vdd))
    out = np.zeros(n)
    prev = 0.0
    for i in range(n):
        a = valpha * abs(cmo[i])
        t1 = a * src[i]
        v = (0.0 if t1 != t1 else t1) + (1 - a) * prev
        out[i] = v
        prev = 0.0 if v != v else v
    return out


def _wwma(src, length):
    n = len(src)
    al = 1.0 / length
    out = np.zeros(n)
    prev = 0.0
    for i in range(n):
        v = al * src[i] + (1 - al) * prev
        out[i] = v
        prev = 0.0 if v != v else v
    return out


def _zlema(src, length):
    lag = length // 2 if length % 2 == 0 else (length - 1) // 2
    return T.ema(src + (src - T.shift(src, lag)), length)


def _tsf(src, length):
    lrc = T.linreg(src, length, 0)
    lrc1 = T.linreg(src, length, 1)
    return T.linreg(src, length, 0) + (lrc - lrc1)


def moving_average(src, length, mav):
    if mav == "SMA":
        return T.sma(src, length)
    if mav == "EMA":
        return T.ema(src, length)
    if mav == "WMA":
        return T.wma(src, length)
    if mav == "TMA":
        return T.sma(T.sma(src, int(math.ceil(length / 2))), int(math.floor(length / 2)) + 1)
    if mav == "VAR":
        return _var(src, length)
    if mav == "WWMA":
        return _wwma(src, length)
    if mav == "ZLEMA":
        return _zlema(src, length)
    if mav == "TSF":
        return _tsf(src, length)
    raise ValueError("mav must be one of %s" % (_MAV,))


def compute(bars, src="close", length=2, percent=1.4, mav="VAR"):
    s = _source(bars, src)
    n = len(s)
    ma = moving_average(s, length, mav)
    band_w = ma * percent * 0.01
    ls_raw = ma - band_w
    ss_raw = ma + band_w
    ls = np.full(n, np.nan)
    ss = np.full(n, np.nan)
    d = np.ones(n)
    cur = 1.0
    for i in range(n):
        lp = ls[i - 1] if (i > 0 and ls[i - 1] == ls[i - 1]) else ls_raw[i]
        sp = ss[i - 1] if (i > 0 and ss[i - 1] == ss[i - 1]) else ss_raw[i]
        ls[i] = float(np.maximum(ls_raw[i], lp)) if ma[i] > lp else ls_raw[i]
        ss[i] = float(np.minimum(ss_raw[i], sp)) if ma[i] < sp else ss_raw[i]
        if cur == -1 and ma[i] > sp:
            cur = 1.0
        elif cur == 1 and ma[i] < lp:
            cur = -1.0
        d[i] = cur
    mt = np.where(d == 1, ls, ss)
    ott = np.where(ma > mt, mt * (200 + percent) / 200, mt * (200 - percent) / 200)
    o2, o3 = T.shift(ott, 2), T.shift(ott, 3)
    return {
        "mavg": ma, "ott": ott, "ott_line": T.nz(o2), "ott2": o2, "ott3": o3, "mt": mt, "dir": d,
        "ott_color": np.where(o2 > o3, 1.0, -1.0),
        "fill_state": np.where(ma > ott, 1.0, np.where(ma < ott, -1.0, 0.0)),
        "ott_up": T.crossover(o2, o3), "ott_down": T.crossunder(o2, o3), "ott_flip": T.cross(o2, o3),
        "line_buy": T.crossover(ma, o2), "line_sell": T.crossunder(ma, o2), "line_cross": T.cross(ma, o2),
        "price_buy": T.crossover(s, o2), "price_sell": T.crossunder(s, o2), "price_cross": T.cross(s, o2),
    }
