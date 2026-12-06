# -*- coding: utf-8 -*-
"""Fast port of the 'CM Ultimate MA MTF V2' overlay (Pine version 1 on the platform, no version line): one or two moving averages of the close (8 types), a colour state by their slope, marks where the
price candle crosses an average and where the two averages cross. Engineering rebuild only: no strategy, no result.

Only the chart's own bar size is ported (the script's default). The setting "use a different time frame" needs `security` and raises NotImplementedError.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as ta

META = {
    "name": "CM Ultimate MA MTF V2",
    "author": "ChrisMoody (publication handle)",
    "source_file": "/home/user/owner_private/indicators/videos/cm_ultimate_ma_mtf_v2__ChrisMoody__vNA.pine",
    "source_sha256": "70dfa1242855f9129a2aaf97609982da6b2ad83f073ecde1061611dea67eafdc",
    "pine_version": 1,
    "defaults": {
        "use_current_res": True, "length": 20, "t3_factor": 7, "ma_type": 1, "smoothing": 2, "length2": 50, "t3_factor2": 7, "ma_type2": 1,
        "colour_by_direction": True, "colour_by_direction2": True, "half": "floor",
    },
    "outputs": {
        "ma1": {"kind": "line", "desc": "first moving average (the thick plotted line); type chosen by ma_type (1 SMA, 2 EMA, 3 WMA, 4 Hull, 5 VWMA, 6 RMA, 7 TEMA, 8 Tilson T3); zone role (dynamic level)"},
        "ma2": {"kind": "line", "desc": "second moving average (plotted as circles only when the optional switch is on; always computed); type chosen by ma_type2; quirk: type 7 is the FIRST average's TEMA (see open points)"},
        "ma_dir": {"kind": "side", "desc": "slope of ma1: +1 if ma1 >= ma1 `smoothing` bars back, -1 if below, 0 while na; direction role"},
        "ma1_color": {"kind": "side", "desc": "colour state of ma1: +1 green (rising), -1 red (falling), 0 aqua (flat-na, or colouring switched off)"},
        "ma2_color": {"kind": "side", "desc": "colour state of ma2 circles: the script uses the slope of ma1 (not ma2): +1 green, -1 red, 0 white/aqua (na, or switch off)"},
        "price_cross_up_1": {"kind": "event", "desc": "candle crosses up through ma1: open < ma1 and close > ma1 (bar highlight when the switch is on); signal role"},
        "price_cross_dn_1": {"kind": "event", "desc": "candle crosses down through ma1: open > ma1 and close < ma1; signal role"},
        "price_cross_up_2": {"kind": "event", "desc": "candle crosses up through ma2: open < ma2 and close > ma2; signal role"},
        "price_cross_dn_2": {"kind": "event", "desc": "candle crosses down through ma2; signal role"},
        "ma_cross": {"kind": "event", "desc": "ma1 and ma2 cross in either direction (cross symbol when the dots switch is on); signal role"},
        "ma_cross_level": {"kind": "line", "desc": "price at which the cross symbol is drawn (ma2) on an ma_cross bar, else NaN"},
    },
}


def _hull(x, n, half):
    h = max(n // 2 if half == "floor" else int(np.floor(n / 2.0 + 0.5)), 1)
    r = max(int(np.floor(np.sqrt(n) + 0.5)), 1)
    return ta.wma(2.0 * ta.wma(x, h) - ta.wma(x, n), r)


def _t3(x, n, factor):
    y = x
    for _ in range(3):
        e1 = ta.ema(y, n)
        y = e1 * (1.0 + factor) - ta.ema(e1, n) * factor
    return y


def _tema(x, n):
    e1 = ta.ema(x, n)
    e2 = ta.ema(e1, n)
    e3 = ta.ema(e2, n)
    return 3.0 * (e1 - e2) + e3


def _ma(x, v, n, kind, t3_factor, half):
    if kind == 1:
        return ta.sma(x, n)
    if kind == 2:
        return ta.ema(x, n)
    if kind == 3:
        return ta.wma(x, n)
    if kind == 4:
        return _hull(x, n, half)
    if kind == 5:
        return ta.vwma(x, v, n)
    if kind == 6:
        return ta.rma(x, n)
    if kind == 7:
        return _tema(x, n)
    if kind == 8:
        return _t3(x, n, t3_factor * 0.10)
    raise ValueError("ma type must be 1..8")


def compute(bars: dict, use_current_res: bool = True, length: int = 20, t3_factor: int = 7, ma_type: int = 1, smoothing: int = 2, length2: int = 50, t3_factor2: int = 7, ma_type2: int = 1,
            colour_by_direction: bool = True, colour_by_direction2: bool = True, half: str = "floor", cross_tie: str = "le") -> dict:
    """cross_tie: 'le' (default, ASSUMED) = a cross needs previous a <= b (or >=), the modern definition; 'strict' = previous a < b (or >) only."""
    if not use_current_res:
        raise NotImplementedError("the 'different time frame' setting needs security(), which is not in the base")
    o = np.asarray(bars["o"], dtype=np.float64)
    c = np.asarray(bars["c"], dtype=np.float64)
    v = np.asarray(bars["v"], dtype=np.float64)
    out1 = _ma(c, v, length, ma_type, t3_factor, half)
    if ma_type2 == 7:
        out2 = _tema(c, length)                      # the script's second average of type 7 reuses the FIRST average's TEMA (its own length)
    else:
        out2 = _ma(c, v, length2, ma_type2, t3_factor2, half)
    prev = ta.shift(out1, smoothing)
    with np.errstate(invalid="ignore"):
        up = out1 >= prev
        dn = out1 < prev
        cu1 = (o < out1) & (c > out1)
        cd1 = (o > out1) & (c < out1)
        cu2 = (o < out2) & (c > out2)
        cd2 = (o > out2) & (c < out2)
    if cross_tie == "le":
        mx = ta.cross(out1, out2)
    else:
        a1, b1 = ta.shift(out1), ta.shift(out2)
        with np.errstate(invalid="ignore"):
            mx = ((out1 > out2) & (a1 < b1)) | ((out1 < out2) & (a1 > b1))
    d = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    return {
        "ma1": out1, "ma2": out2, "ma_dir": d,
        "ma1_color": d if colour_by_direction else np.zeros(len(c)),
        "ma2_color": d if colour_by_direction2 else np.zeros(len(c)),
        "price_cross_up_1": cu1, "price_cross_dn_1": cd1, "price_cross_up_2": cu2, "price_cross_dn_2": cd2,
        "ma_cross": mx, "ma_cross_level": np.where(mx, out2, np.nan),
    }
