# -*- coding: utf-8 -*-
"""Second port of the Optimized Trend Tracker (Pine v4), written bar by bar from the source with pine_ref. Independent of ind_ott.py."""
from __future__ import annotations

import math

import numpy as np

from . import pine_ref as R

NAN = float("nan")


def _nz(x, r=0.0):
    return r if x != x else x


def _mx(a, b):
    return NAN if (a != a or b != b) else max(a, b)


def _mn(a, b):
    return NAN if (a != a or b != b) else min(a, b)


def _series_src(bars, src):
    if not isinstance(src, str):
        return list(map(float, src))
    n = len(bars["c"])
    O, H, L, C = (list(map(float, bars[k])) for k in ("o", "h", "l", "c"))
    f = {"close": lambda i: C[i], "open": lambda i: O[i], "high": lambda i: H[i], "low": lambda i: L[i], "hl2": lambda i: (H[i] + L[i]) / 2.0,
         "hlc3": lambda i: (H[i] + L[i] + C[i]) / 3.0, "ohlc4": lambda i: (O[i] + H[i] + L[i] + C[i]) / 4.0}[src]
    return [f(i) for i in range(n)]


def _var_func(S, length):
    out = []
    ud1, dd1 = [], []
    for i in range(len(S)):
        p = R.back(S, i, 1)
        ud1.append(S[i] - p if S[i] > p else 0.0)
        dd1.append(p - S[i] if S[i] < p else 0.0)
    up_sum, down_sum = R.msum(ud1, 9), R.msum(dd1, 9)
    valpha = 2 / (length + 1)
    for i in range(len(S)):
        num, den = up_sum[i] - down_sum[i], up_sum[i] + down_sum[i]
        q = NAN if den == 0 else num / den
        cmo = _nz(q)
        prev = _nz(R.back(out, i, 1))
        out.append(_nz(valpha * abs(cmo) * S[i]) + (1 - valpha * abs(cmo)) * prev)
    return out


def _wwma_func(S, length):
    out = []
    wa = 1 / length
    for i in range(len(S)):
        out.append(wa * S[i] + (1 - wa) * _nz(R.back(out, i, 1)))
    return out


def _zlema_func(S, length):
    lag = length / 2 if length / 2 == R.math_round([length / 2])[0] else (length - 1) / 2
    lag = int(lag)
    data = [S[i] + (S[i] - R.back(S, i, lag)) for i in range(len(S))]
    return R.ema(data, length)


def _tsf_func(S, length):
    a, b = R.linreg(S, length, 0), R.linreg(S, length, 1)
    c = R.linreg(S, length, 0)
    return [c[i] + (a[i] - b[i]) for i in range(len(S))]


def _get_ma(S, length, mav):
    if mav == "SMA":
        return R.sma(S, length)
    if mav == "EMA":
        return R.ema(S, length)
    if mav == "WMA":
        return R.wma(S, length)
    if mav == "TMA":
        return R.sma(R.sma(S, int(math.ceil(length / 2))), int(math.floor(length / 2)) + 1)
    if mav == "VAR":
        return _var_func(S, length)
    if mav == "WWMA":
        return _wwma_func(S, length)
    if mav == "ZLEMA":
        return _zlema_func(S, length)
    if mav == "TSF":
        return _tsf_func(S, length)
    raise ValueError("unknown moving average type")


def compute(bars, src="close", length=2, percent=1.4, mav="VAR"):
    S = _series_src(bars, src)
    n = len(S)
    MA = _get_ma(S, length, mav)
    LS, SS, DR, OTT = [], [], [], []
    for i in range(n):
        band_w = MA[i] * percent * 0.01
        ls = MA[i] - band_w
        lsp = _nz(R.back(LS, i, 1), ls)
        if MA[i] > lsp:
            ls = _mx(ls, lsp)
        LS.append(ls)
        ss = MA[i] + band_w
        ssp = _nz(R.back(SS, i, 1), ss)
        if MA[i] < ssp:
            ss = _mn(ss, ssp)
        SS.append(ss)
        d = _nz(R.back(DR, i, 1), 1.0)
        if d == -1 and MA[i] > ssp:
            d = 1.0
        elif d == 1 and MA[i] < lsp:
            d = -1.0
        DR.append(d)
        mt = ls if d == 1 else ss
        OTT.append(mt * (200 + percent) / 200 if MA[i] > mt else mt * (200 - percent) / 200)
    MT = [LS[i] if DR[i] == 1 else SS[i] for i in range(n)]
    O2 = [R.back(OTT, i, 2) for i in range(n)]
    O3 = [R.back(OTT, i, 3) for i in range(n)]
    out = {
        "mavg": MA, "ott": OTT, "ott_line": [_nz(v) for v in O2], "ott2": O2, "ott3": O3, "mt": MT, "dir": DR,
        "ott_color": [1.0 if O2[i] > O3[i] else -1.0 for i in range(n)],
        "fill_state": [1.0 if MA[i] > OTT[i] else (-1.0 if MA[i] < OTT[i] else 0.0) for i in range(n)],
        "ott_up": R.crossover(O2, O3), "ott_down": R.crossunder(O2, O3), "ott_flip": R.cross(O2, O3),
        "line_buy": R.crossover(MA, O2), "line_sell": R.crossunder(MA, O2), "line_cross": R.cross(MA, O2),
        "price_buy": R.crossover(S, O2), "price_sell": R.crossunder(S, O2), "price_cross": R.cross(S, O2),
    }
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}
