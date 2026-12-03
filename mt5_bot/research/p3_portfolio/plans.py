# -*- coding: utf-8 -*-
"""Causal signal plans of the calendar-rebalanced effects L1, L2, L4 (programme v1.20 s3o). A plan is built from closes up to the decision bar only
(decision bar i = the bar BEFORE the first bar of the period; the order fills at the open of bar i+1). No plan reads a bar after its decision bar."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Plan:
    reb: np.ndarray        # bool per bar: decision bar of a rebalance (orders fill at the next open)
    tgt: np.ndarray        # int8 per bar: direction (+1, -1, 0 = flat / no valid signal)
    nval: np.ndarray       # int16 per bar: instruments of the universe with a valid signal at that rebalance (N of the sizing rule)


def labels(t, period: str) -> np.ndarray:
    """Period label of each bar from its server time: 'M' calendar month, 'W' ISO week (Monday start), 'D' calendar day."""
    t = np.asarray(t, np.int64)
    day = t // 86400
    if period == "D":
        return day
    if period == "W":
        return (day + 3) // 7                   # 1970-01-01 was a Thursday: day 4 = Monday -> floor((day+3)/7) changes on Mondays
    dt = pd.to_datetime(t, unit="s")
    return (dt.year.to_numpy() * 12 + dt.month.to_numpy() - 1).astype(np.int64)


def first_bars(lab) -> np.ndarray:
    """Indices of the first bar of every period (bar 0 included, but it has no decision bar)."""
    return np.flatnonzero(np.r_[True, lab[1:] != lab[:-1]])


def _empty(n):
    return Plan(np.zeros(n, bool), np.zeros(n, np.int8), np.zeros(n, np.int16))


def period_returns(units, period, k, sign=None):
    """{symbol: (decision bar indices, signal returns (NaN = invalid), period label of the following bar)} - log return of the close over k bars, bar i
    being the decision bar. ``sign`` {symbol: +-1} multiplies the return (L2: pair quoted USDXXX is inverted)."""
    out = {}
    for u in units:
        lab = labels(u.t, period)
        fb = first_bars(lab)
        fb = fb[fb >= 1]
        i = fb - 1
        r = np.full(len(i), np.nan)
        ok = (i - k >= 0) & np.isfinite(u.A[i]) & (u.c[np.maximum(i - k, 0)] > 0) & (u.c[i] > 0)
        r[ok] = np.log(u.c[i[ok]] / u.c[i[ok] - k])
        if sign:
            r = r * sign[u.symbol]
        out[u.symbol] = (i, r, lab[fb])
    return out


def build_l1(units, k, period="M") -> dict:
    """L1: every instrument goes with the sign of its own return over the past k bars; N = instruments with a valid signal in that period."""
    pr = period_returns(units, period, k)
    cnt = {}
    for s, (i, r, lab) in pr.items():
        for l_, x in zip(lab, r):
            if np.isfinite(x):
                cnt[l_] = cnt.get(l_, 0) + 1
    plans = {}
    for u in units:
        i, r, lab = pr[u.symbol]
        p = _empty(len(u.t))
        p.reb[i] = True
        p.tgt[i] = np.where(np.isfinite(r), np.sign(np.nan_to_num(r)), 0).astype(np.int8)
        p.nval[i] = [cnt.get(l_, 0) for l_ in lab]
        plans[u.symbol] = p
    return plans


def l2_sign(symbol: str) -> int:
    """Currency sign: XXXUSD is the foreign currency quoted in dollars (+1); USDXXX is the dollar quoted in the foreign currency (-1, inverted)."""
    if symbol.endswith("USD"):
        return 1
    if symbol.startswith("USD"):
        return -1
    raise ValueError("%s has no USD leg" % symbol)


def build_l2(units, k) -> dict:
    """L2: each month rank the currencies (foreign against the dollar) by their return over k bars; top floor(N/3) bought, bottom floor(N/3) sold against
    the dollar. Ties broken by (return, symbol). Direction on the pair = currency direction x sign."""
    sg = {u.symbol: l2_sign(u.symbol) for u in units}
    pr = period_returns(units, "M", k, sg)
    by = {}
    for s, (i, r, lab) in pr.items():
        for j, (l_, x) in enumerate(zip(lab, r)):
            if np.isfinite(x):
                by.setdefault(l_, []).append((x, s))
    cur = {}                                    # (label, symbol) -> currency direction
    nv = {}
    for l_, lst in by.items():
        n = len(lst)
        nv[l_] = n
        m = n // 3
        lst.sort()
        if m == 0:
            continue
        for _, s in lst[:m]:
            cur[(l_, s)] = -1
        for _, s in lst[-m:]:
            cur[(l_, s)] = 1
    plans = {}
    for u in units:
        i, r, lab = pr[u.symbol]
        p = _empty(len(u.t))
        p.reb[i] = True
        p.tgt[i] = [cur.get((l_, u.symbol), 0) * sg[u.symbol] for l_ in lab]
        p.nval[i] = [nv.get(l_, 0) for l_ in lab]
        plans[u.symbol] = p
    return plans


def vol_condition(units) -> pd.Series:
    """L4 condition by calendar day: the 20-day standard deviation of the universe's equal-weighted daily return above its 250-day median (value at
    the day's close; False while the median is undefined). Equal-weighted return of a day = mean over instruments that have bars on that day and the
    previous bar."""
    rets = []
    for u in units:
        s = pd.Series(u.c, index=pd.to_datetime(u.t // 86400 * 86400, unit="s"))
        s = s[~s.index.duplicated(keep="last")]
        rets.append(s.pct_change())
    ew = pd.concat(rets, axis=1).mean(axis=1, skipna=True)
    sd = ew.rolling(20).std()
    med = sd.rolling(250).median()
    return (sd > med).fillna(False)


def build_l4(units, formation, hold, cond, cond_series=None) -> dict:
    """L4: each period (week if hold 5, day if hold 1) rank shares by their return over ``formation`` bars; with N >= 20 valid shares the bottom
    floor(N/10) are bought and the top floor(N/10) sold; N < 20: no trade that period. cond='vol': trades only when the volatility condition held
    at the decision day. Ties broken by (return, symbol)."""
    period = "W" if hold == 5 else "D"
    pr = period_returns(units, period, formation)
    by = {}
    for s, (i, r, lab) in pr.items():
        for l_, x in zip(lab, r):
            if np.isfinite(x):
                by.setdefault(l_, []).append((x, s))
    cs = cond_series if cond_series is not None else (vol_condition(units) if cond == "vol" else None)
    udt = {}
    cur, nv = {}, {}
    for l_, lst in by.items():
        n = len(lst)
        nv[l_] = n
        if n < 20:
            continue
        d = n // 10
        lst.sort()
        for _, s in lst[:d]:
            cur[(l_, s)] = 1
        for _, s in lst[-d:]:
            cur[(l_, s)] = -1
    plans = {}
    for u in units:
        i, r, lab = pr[u.symbol]
        p = _empty(len(u.t))
        p.reb[i] = True
        tg = np.array([cur.get((l_, u.symbol), 0) for l_ in lab], np.int8)
        if cs is not None and len(i):
            dts = pd.to_datetime(u.t[i] // 86400 * 86400, unit="s")
            idx = cs.index.searchsorted(dts, side="right") - 1      # latest calendar day <= the decision bar's day
            ok = np.where(idx >= 0, cs.to_numpy()[np.maximum(idx, 0)], False)
            tg = np.where(ok, tg, 0).astype(np.int8)
        p.tgt[i] = tg
        p.nval[i] = [nv.get(l_, 0) for l_ in lab]
        plans[u.symbol] = p
    return plans
