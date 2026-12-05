# -*- coding: utf-8 -*-
"""s3ax: a second, plain-python port of the indicator's logic, written object by object in the order of the Pine source (lists with unshift / pop, the copied lists of
handleFVGsFinal / handleOrderBlocksFinal, the nested loops of the unicorn block with no break). Slow; used by the tests and by the run script on a slice to compare with unicorn.py."""
from __future__ import annotations

import math


def _atr(h, l, c, n):
    out = [math.nan] * len(c)
    tr = []
    for i in range(len(c)):
        tr.append(h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    for i in range(n - 1, len(c)):
        out[i] = sum(tr[:n]) / n if i == n - 1 else (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def run(o, h, l, c, swing=10, atr_len=10, ob_mult=3.5, sens=1.5, max_ob=40, use_ob=20, max_fvg=20, del_after=200, sl_len=100, atr_sl=50, sl_off=4.75, rr=0.57):
    n = len(c)
    atr = _atr(h, l, c, atr_len)
    atr_u = _atr(h, l, c, atr_sl)
    bull_obs, bear_obs, fvgs = [], [], []              # newest first
    all_ob, all_fvg = [], []
    swing_type, prev_type = 0, 0
    top = {"x": None, "y": math.nan, "crossed": False}
    btm = {"x": None, "y": math.nan, "crossed": False}
    trades = []
    cur = None                                         # the unicorn: dict
    for i in range(n):
        # swings
        prev_type = swing_type
        if i >= swing:
            upper = max(h[i - swing + 1:i + 1])
            lower = min(l[i - swing + 1:i + 1])
            swing_type = 0 if h[i - swing] > upper else (1 if l[i - swing] < lower else swing_type)
            if swing_type == 0 and prev_type != 0:
                top = {"x": i - swing, "y": h[i - swing], "crossed": False}
            if swing_type == 1 and prev_type != 1:
                btm = {"x": i - swing, "y": l[i - swing], "crossed": False}
        # order blocks
        for lst, bull in ((bull_obs, True), (bear_obs, False)):
            for k in range(len(lst) - 1, -1, -1):
                ob = lst[k]
                if not ob["breaker"]:
                    if (bull and min(o[i], c[i]) < ob["bottom"]) or ((not bull) and max(o[i], c[i]) > ob["top"]):
                        ob["breaker"] = True
                        ob["break"] = i
                else:
                    if (bull and c[i] > ob["top"]) or ((not bull) and c[i] < ob["bottom"]):
                        del lst[k]
            sw = top if bull else btm
            if sw["x"] is not None and ((bull and c[i] > sw["y"]) or ((not bull) and c[i] < sw["y"])) and not sw["crossed"]:
                sw["crossed"] = True
                if bull:
                    bb, bt, bl = l[i - 1], l[i - 1], i - 1
                    for k in range(1, i - sw["x"]):
                        bb = min(l[i - k], bb)
                        if bb == l[i - k]:
                            bt, bl = h[i - k], i - k
                    z = {"top": bt, "bottom": bb}
                else:
                    tt, tb, bl = h[i - 1], l[i - 1], i - 1
                    tt = h[i - 1]
                    for k in range(1, i - sw["x"]):
                        tt = max(h[i - k], tt)
                        if tt == h[i - k]:
                            tb, bl = l[i - k], i - k
                    z = {"top": tt, "bottom": tb}
                if abs(z["top"] - z["bottom"]) <= atr[i] * ob_mult:
                    z.update(breaker=False, bull=bull, born=i)
                    lst.insert(0, z)
                    if len(lst) > max_ob:
                        lst.pop()
        # fair value gaps
        if i >= 2 and atr[i] == atr[i]:
            a = atr[i]
            ssum = abs(o[i] - c[i]) + abs(o[i - 1] - c[i - 1]) + abs(o[i - 2] - c[i - 2])
            same = (o[i] > c[i] and o[i - 1] > c[i - 1] and o[i - 2] > c[i - 2]) or (o[i] <= c[i] and o[i - 1] <= c[i - 1] and o[i - 2] <= c[i - 2])
            cond = same and (ssum * sens > a / 1.5) and (max(abs(c[i - 2] - o[i - 1]), abs(c[i - 1] - o[i])) <= a)
            bear = h[i] < l[i - 2] and c[i - 1] < l[i - 2] and cond
            bull = l[i] > h[i - 2] and c[i - 1] > h[i - 2] and cond
            if bear or bull:
                size = abs(l[i - 2] - h[i]) if bear else abs(l[i] - h[i - 2])
                if size * sens > a:
                    f = {"bull": bull, "max": l[i - 2] if bear else l[i], "min": h[i] if bear else h[i - 2], "start": i, "last": i, "ended": False}
                    fvgs.insert(0, f)
                    while len(fvgs) > max_fvg:
                        fvgs.pop()
        for f in fvgs:
            if (f["bull"] and l[i] <= f["max"]) or ((not f["bull"]) and h[i] >= f["min"]):
                f["last"] = i
            if (f["bull"] and c[i] < f["min"]) or ((not f["bull"]) and c[i] > f["max"]):
                f["ended"] = True
        fvgs[:] = [f for f in fvgs if not f["ended"] and not (i - f["last"]) > del_after]
        # copies as handled by the final routines: newest first; bullish OB entries (first use_ob) then bearish ones
        all_fvg = [dict(f) for f in fvgs]
        all_ob = [dict(x) for x in bull_obs[:use_ob]] + [dict(x) for x in bear_obs[:use_ob]]
        # unicorn
        if cur is None or cur.get("exit") is not None:
            cur = {"state": "wait", "exit": None}
        if cur["state"] == "wait":
            for f in all_fvg:
                for ob in all_ob:
                    if ob["breaker"] and ((not ob["bull"] and f["bull"]) or (ob["bull"] and not f["bull"])):
                        inter = min(ob["top"], f["max"]) - max(ob["bottom"], f["min"])
                        if inter > 0 and (i == f["start"] or i == ob["break"]):
                            cur.update(state="overlap", dir=1 if f["bull"] else -1, bar=i)
            if cur["state"] == "overlap":
                cur["state"] = "enter"
        if cur["state"] == "enter" and i >= cur["bar"] + 1:
            hi_ = max(h[i - sl_len + 1:i + 1]) if i >= sl_len - 1 else math.nan
            lo_ = min(l[i - sl_len + 1:i + 1]) if i >= sl_len - 1 else math.nan
            if atr_u[i] == atr_u[i] and hi_ == hi_:
                px = c[i]
                if cur["dir"] > 0:
                    sl = lo_ - atr_u[i] * sl_off
                    tp = px + abs(px - sl) * rr
                else:
                    sl = hi_ + atr_u[i] * sl_off
                    tp = px - abs(px - sl) * rr
                cur.update(state="taken", ie=i, entry=px, sl=sl, tp=tp)
                trades.append(cur)
            else:
                cur = {"state": "wait", "exit": None}
        elif cur["state"] == "taken" and i > cur["ie"]:
            d = cur["dir"]
            tp_hit = (h[i] >= cur["tp"]) if d > 0 else (l[i] <= cur["tp"])
            sl_hit = (l[i] <= cur["sl"]) if d > 0 else (h[i] >= cur["sl"])
            px = None
            if tp_hit:
                px = cur["tp"]
                if (o[i] >= cur["tp"]) if d > 0 else (o[i] <= cur["tp"]):
                    px = o[i]
            if sl_hit:
                px = cur["sl"]
                if (o[i] <= cur["sl"]) if d > 0 else (o[i] >= cur["sl"]):
                    px = o[i]
            if px is not None:
                cur["exit"], cur["ix"] = px, i
    return trades
