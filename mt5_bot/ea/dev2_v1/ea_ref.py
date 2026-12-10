# -*- coding: utf-8 -*-
"""Pure-Python reference of the decision logic of Mt5BotDev2.mq5 (DEV-2 V2: USDJPY H1 buys).

Independent of research/ and sim/: only numpy and the standard library.
Bar times are epoch seconds that ARE server time written as if UTC.
"""
import math

import numpy as np

TOP_EXTRA = 1  # window is i = 0 .. TOP_EXTRA + start_bar (27 terms for start_bar = 25)


def _weights(bandwidth, rel_weight, top):
    """w_i = (1 + i*i / (h*h*2*r)) ** (-r) for i = 0..top; returns (list of w, sum in order i = 0,1,2,...)."""
    w = []
    den = 0.0
    for i in range(top + 1):
        wi = math.pow(1.0 + (float(i) * float(i)) / (bandwidth * bandwidth * 2.0 * rel_weight), -rel_weight)
        w.append(wi)
        den += wi
    return w, den


def _kernel(c, bandwidth, rel_weight, top):
    n = len(c)
    w, den = _weights(bandwidth, rel_weight, top)
    out = np.full(n, np.nan)
    for t in range(top, n):
        num = 0.0
        bad = False
        for i in range(top + 1):
            x = c[t - i]
            if not np.isfinite(x):
                bad = True
                break
            num += x * w[i]
        if not bad:
            out[t] = num / den
    return out


def nw_rqk(c, bandwidth=16.0, rel_weight=8.0, start_bar=25, lag=2):
    """Returns (yhat1, yhat2); yhat2 uses bandwidth - lag. NaN where fewer than start_bar+2 closes or a NaN close."""
    c = np.asarray(c, dtype=np.float64)
    top = TOP_EXTRA + start_bar
    return _kernel(c, bandwidth, rel_weight, top), _kernel(c, bandwidth - lag, rel_weight, top)


def crosses(yhat1, yhat2):
    """bull[t] = y2[t] > y1[t] and y2[t-1] <= y1[t-1]; bear[t] = y2[t] < y1[t] and y2[t-1] >= y1[t-1].
    False where any of the four values is NaN (and at t = 0)."""
    y1 = np.asarray(yhat1, dtype=np.float64)
    y2 = np.asarray(yhat2, dtype=np.float64)
    n = len(y1)
    bull = np.zeros(n, dtype=bool)
    bear = np.zeros(n, dtype=bool)
    for t in range(1, n):
        v = (y1[t], y2[t], y1[t - 1], y2[t - 1])
        if any(math.isnan(x) for x in v):
            continue
        bull[t] = (y2[t] > y1[t]) and (y2[t - 1] <= y1[t - 1])
        bear[t] = (y2[t] < y1[t]) and (y2[t - 1] >= y1[t - 1])
    return bull, bear


def wilder_atr(h, l, c, n=14):
    """Wilder ATR (RMA of the true range). TR[0] = h-l. First value at index n-1 = simple mean of TR[0..n-1];
    then ATR = (TR + (n-1)*ATR_prev)/n. NaN before."""
    h = np.asarray(h, dtype=np.float64)
    l = np.asarray(l, dtype=np.float64)
    c = np.asarray(c, dtype=np.float64)
    m = len(h)
    tr = np.empty(m)
    for i in range(m):
        if i == 0:
            tr[i] = h[i] - l[i]
        else:
            tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    atr = np.full(m, np.nan)
    if m >= n:
        atr[n - 1] = float(np.sum(tr[:n])) / n
        for i in range(n, m):
            atr[i] = (tr[i] + (n - 1) * atr[i - 1]) / n
    return atr


def entry_blocked(close_time_epoch_seconds):
    """True when the bar CLOSE time is 00:00 Monday..Friday or 23:00 Friday (epoch read as UTC, server time)."""
    t = int(close_time_epoch_seconds)
    days = t // 86400
    wd = (days + 3) % 7            # 0 = Monday ... 6 = Sunday (1970-01-01 was a Thursday = 3)
    sec = t % 86400
    hour = sec // 3600
    minute = (sec % 3600) // 60
    if wd <= 4 and hour == 0 and minute == 0:
        return True
    if wd == 4 and hour == 23 and minute == 0:
        return True
    return False


def simulate(t, o, h, l, c, sp_close, sp_bar, comm, stop_mult=1.5, trigger_r=1.0, lock_r=0.5, atr_len=14,
             bar_seconds=3600, bull=None, bear=None, atr=None):
    """Bar-by-bar accounting of the rule (long only), mirroring the EA's order of operations.

    bull / bear / atr may be passed in (used by the tests with hand-made bars); when None they are computed with
    nw_rqk / crosses / wilder_atr at the default parameters. sp_bar is accepted for symmetry and unused (longs).
    Returns a list of trade dicts: i_signal, i_exit, fill, exit_price, dist, reason, moved, r."""
    n = len(c)
    if bull is None or bear is None:
        y1, y2 = nw_rqk(c)
        b, s = crosses(y1, y2)
        bull = b if bull is None else bull
        bear = s if bear is None else bear
    if atr is None:
        atr = wilder_atr(h, l, c, atr_len)
    trades = []
    pos = None
    for j in range(n):
        if pos is not None:
            done = False
            if o[j] <= pos["stop"]:
                pos["exit_price"] = o[j]
                pos["reason"] = "gap"
                done = True
            elif l[j] <= pos["stop"]:
                pos["exit_price"] = pos["stop"]
                pos["reason"] = "moved_stop" if pos["moved"] else "stop"
                done = True
            else:
                if (not pos["moved"]) and h[j] >= pos["fill"] + trigger_r * pos["dist"]:
                    pos["moved"] = True
                    pos["stop"] = pos["fill"] + lock_r * pos["dist"]      # applies from bar j+1
                if bear[j]:
                    pos["exit_price"] = c[j]
                    pos["reason"] = "cross_under"
                    done = True
            if done:
                d = pos["dist"]
                trades.append({
                    "i_signal": pos["i_signal"], "i_exit": j, "fill": pos["fill"],
                    "exit_price": pos["exit_price"], "dist": d, "reason": pos["reason"], "moved": pos["moved"],
                    "r": (pos["exit_price"] - pos["fill"]) / d - comm / d,
                })
                pos = None
        if pos is None and bull[j] and (not entry_blocked(t[j] + bar_seconds)):
            a = atr[j]
            if math.isfinite(a) and a > 0.0:
                fill = c[j] + sp_close[j]
                dist = stop_mult * a
                pos = {"i_signal": j, "fill": fill, "dist": dist, "stop": fill - dist, "moved": False}
    return trades
