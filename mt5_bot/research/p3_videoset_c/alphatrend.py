# -*- coding: utf-8 -*-
"""AlphaTrend line and labels (addendum 19, Definition items 1 to 5), fast version (numba), written from the addendum's words and the reading of the publication.

Readings (listed, none changes the addendum):
 T1 true range of the first bar = high - low (no previous close); range = simple average of the true range over 14 bars, defined from bar 13.
 T2 money flow index over the 14 bars ending at the bar (bars j-13..j each compared with bar j-1), defined from bar 14; the line starts at bar 14 with previous line 0.
 T3 label rule as the publication evaluates it: BUY at t = cross up at t, a previous cross up b exists, a cross down s exists, and s > b + 1 (the publication compares bars-since counts of the series
    shifted by one bar, so a cross down exactly one bar after the previous cross up does not count). The addendum's words ('since the previous cross up') would be s > b: offset 0. Offset 1 is used;
    the number of labels that differ is reported by label_difference().
"""
from __future__ import annotations

import numba as nb
import numpy as np


@nb.njit(cache=True)
def _line(h, l, c, tv, period, mult):
    n = len(c)
    rng = np.full(n, np.nan)
    line = np.full(n, np.nan)
    tr = np.empty(n)
    tp = np.empty(n)
    for i in range(n):
        tp[i] = (h[i] + l[i] + c[i]) / 3.0
        if i == 0:
            tr[i] = h[i] - l[i]
        else:
            a = h[i] - l[i]
            b = abs(h[i] - c[i - 1])
            d = abs(l[i] - c[i - 1])
            tr[i] = max(a, max(b, d))
    for i in range(period - 1, n):
        s = 0.0
        for j in range(i - period + 1, i + 1):
            s += tr[j]
        rng[i] = s / period
    first = period
    for i in range(first, n):
        up = 0.0
        lo = 0.0
        for j in range(i - period + 1, i + 1):
            if tp[j] > tp[j - 1]:
                up += tv[j] * tp[j]
            elif tp[j] < tp[j - 1]:
                lo += tv[j] * tp[j]
        if lo == 0.0:
            test = up > 0.0
        else:
            test = (100.0 - 100.0 / (1.0 + up / lo)) >= 50.0
        prev = line[i - 1] if i > first else 0.0
        if test:
            v = l[i] - mult * rng[i]
            line[i] = prev if v < prev else v
        else:
            v = h[i] + mult * rng[i]
            line[i] = prev if v > prev else v
    return rng, line


@nb.njit(cache=True)
def _labels(line, off):
    n = len(line)
    cu = np.zeros(n, np.bool_)
    cd = np.zeros(n, np.bool_)
    buy = np.zeros(n, np.bool_)
    sell = np.zeros(n, np.bool_)
    lu = -1
    ld = -1
    for i in range(3, n):
        x, y, z, w = line[i], line[i - 2], line[i - 1], line[i - 3]
        if not (x == x and y == y and z == z and w == w):
            continue
        if x > y and z <= w:
            cu[i] = True
            if lu >= 0 and ld >= 0 and ld > lu + off:
                buy[i] = True
            lu = i
        elif x < y and z >= w:
            cd[i] = True
            if ld >= 0 and lu >= 0 and lu > ld + off:
                sell[i] = True
            ld = i
    return cu, cd, buy, sell


def alphatrend(h, l, c, tv, period: int = 14, mult: float = 1.0, offset: int = 1) -> dict:
    """dict: rng (indicator's range), line, cross_up, cross_dn, buy, sell (labels). Arrays over the bars of the unit; nothing from other bars."""
    f = lambda x: np.ascontiguousarray(x, np.float64)          # noqa: E731
    rng, line = _line(f(h), f(l), f(c), f(tv), int(period), float(mult))
    cu, cd, buy, sell = _labels(line, int(offset))
    return {"rng": rng, "line": line, "cross_up": cu, "cross_dn": cd, "buy": buy, "sell": sell}


def label_difference(h, l, c, tv) -> dict:
    """Number of labels under the publication's evaluation (offset 1) and under the addendum's words (offset 0), and how many labels exist in one reading only."""
    a, b = alphatrend(h, l, c, tv, offset=1), alphatrend(h, l, c, tv, offset=0)
    return {"buy_pub": int(a["buy"].sum()), "sell_pub": int(a["sell"].sum()), "buy_words": int(b["buy"].sum()), "sell_words": int(b["sell"].sum()),
            "crosses_up": int(a["cross_up"].sum()), "crosses_dn": int(a["cross_dn"].sum()),
            "labels_in_one_reading_only": int((a["buy"] ^ b["buy"]).sum() + (a["sell"] ^ b["sell"]).sum())}
