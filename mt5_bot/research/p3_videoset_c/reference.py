# -*- coding: utf-8 -*-
"""Slow reference of the AlphaTrend line and labels (plain Python loops, no numpy, no numba), written from the publication's own evaluation order: line by the two ternaries, cross by the
crossover / crossunder definition, labels by the bars-since counters (barssince of the cross series and of the same series shifted by one bar). Same readings T1, T2 as alphatrend.py."""
from __future__ import annotations

NAN = float("nan")


def ref_alphatrend(h, l, c, tv, period=14, mult=1.0):
    n = len(c)
    tr = []
    for i in range(n):
        tr.append(h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    tp = [(h[i] + l[i] + c[i]) / 3.0 for i in range(n)]
    rng = [NAN] * n
    for i in range(period - 1, n):
        s = 0.0
        for j in range(i - period + 1, i + 1):
            s += tr[j]
        rng[i] = s / period
    line = [NAN] * n
    for i in range(period, n):
        upper = lower = 0.0
        for j in range(i - period + 1, i + 1):
            d = tp[j] - tp[j - 1]
            if d > 0:
                upper += tv[j] * tp[j]
            if d < 0:
                lower += tv[j] * tp[j]
        if lower == 0:
            test = upper > 0
        else:
            test = 100.0 - 100.0 / (1.0 + upper / lower) >= 50.0
        prev = line[i - 1] if i - 1 >= period else 0.0
        upT, downT = l[i] - mult * rng[i], h[i] + mult * rng[i]
        if test:
            line[i] = prev if upT < prev else upT
        else:
            line[i] = prev if downT > prev else downT

    def at(i):
        return line[i] if i >= 0 else NAN

    def ok(*xs):
        return all(x == x for x in xs)

    cu = [False] * n
    cd = [False] * n
    for i in range(n):
        a, b, p, q = at(i), at(i - 2), at(i - 1), at(i - 3)
        if ok(a, b, p, q):
            cu[i] = a > b and p <= q
            cd[i] = a < b and p >= q

    def barssince(series, i):
        """bars since the series was last true at or before bar i (None = never)."""
        for k in range(i, -1, -1):
            if series[k]:
                return i - k
        return None

    def shifted(series):
        return [False] + series[:-1]
    cu1, cd1 = shifted(cu), shifted(cd)
    buy = [False] * n
    sell = [False] * n
    for i in range(n):
        k1, k2 = barssince(cu, i), barssince(cd, i)
        o1, o2 = barssince(cu1, i), barssince(cd1, i)
        if cu[i] and o1 is not None and k2 is not None and o1 > k2:
            buy[i] = True
        if cd[i] and o2 is not None and k1 is not None and o2 > k1:
            sell[i] = True
    return {"rng": rng, "line": line, "cross_up": cu, "cross_dn": cd, "buy": buy, "sell": sell}
