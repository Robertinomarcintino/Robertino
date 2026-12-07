# -*- coding: utf-8 -*-
"""Second port of the unicorn tracker: plain Python, bar by bar, objects and string states, millisecond bar times and the script's own overlap-area arithmetic, list operations (insert at front,
remove by index, copy / rebuild of the lists every bar) in the order the script uses them. Written from the source, not from ind_ict_unicorn.py. Same compute() signature and keys.
Built-ins from pine_ref only."""
from __future__ import annotations

import math

from . import pine_ref as R
from .ind_ict_unicorn import META  # contract only

NAN = float("nan")


class FVGInfo:
    def __init__(self, mx, mn, bull, t):
        self.max, self.min, self.is_bull, self.t = mx, mn, bull, t
        self.start_bar_index = None
        self.end_bar_index = None
        self.start_time = None
        self.end_time = None
        self.last_touched = None
        self.is_inverse = False

    def copy(self):
        c = FVGInfo(self.max, self.min, self.is_bull, self.t)
        c.__dict__.update(self.__dict__)
        return c


class OBInfo:
    def __init__(self, top, bottom, ob_type, start_time):
        self.top, self.bottom, self.ob_type, self.start_time = top, bottom, ob_type, start_time
        self.breaker = False
        self.break_time = None

    def copy(self):
        c = OBInfo(self.top, self.bottom, self.ob_type, self.start_time)
        c.__dict__.update(self.__dict__)
        return c


class Swing:
    def __init__(self, x=None, y=NAN):
        self.x, self.y, self.crossed = x, y, False


class Uni:
    def __init__(self, state, start_time):
        self.state = state
        self.start_time = start_time
        self.direction = None
        self.retrace_to = NAN
        self.enter_bar = None
        self.fvg = None
        self.ob = None
        self.sl = NAN
        self.tp = NAN
        self.entry_type = None
        self.entry_time = None
        self.exit_time = None
        self.entry_price = NAN
        self.exit_price = NAN


def _pine_for(a, b):
    """Pine for-loop index sequence: counts down when b < a."""
    return range(a, b + 1) if b >= a else range(a, b - 1, -1)


def _overlap_touch(ob, f, now):
    """Breaker block against FVG, area overlap in (time ms, price) > 0."""
    if not ob.breaker:
        return False
    xa1, xa2, ya1, ya2 = float(ob.break_time), float(now + 1), ob.top, ob.bottom
    xb1 = float(f.start_time)
    xb2 = float(now + 1) if f.end_time is None else float(f.end_time)
    yb1, yb2 = f.max, f.min
    inter = max(0.0, min(xa2, xb2) - max(xa1, xb1)) * max(0.0, min(ya1, yb1) - max(ya2, yb2))
    a_bb = math.sqrt((xa2 - xa1) * (xa2 - xa1) + 0.0) * math.sqrt(0.0 + (ya2 - ya1) * (ya2 - ya1))
    xf2 = float(now + 1) if f.end_time is None else float(f.end_time)
    a_fvg = math.sqrt((xf2 - xb1) * (xf2 - xb1) + 0.0) * math.sqrt(0.0 + (yb2 - yb1) * (yb2 - yb1))
    union = a_bb + a_fvg - inter
    if union == 0:
        return False
    return (inter / union) * 100.0 > 0


def compute(bars: dict, swing_len: int = 10, fvg_sensitivity: str = "Normal", require_retracement: bool = False, tpsl_method: str = "Unicorn",
            risk: str = "Normal", tp_percent: float = 0.3, sl_percent: float = 0.4, atr_len: int = 10, unicorn_atr_len: int = 50, tpsl_len: int = 100,
            entry_wait: int = 1, unicorn_rr: float = 0.57, dynamic_rr: float = 0.86, unicorn_sl_offset: float = 4.75, max_atr_mult: float = 3.5,
            max_obs: int = 40, max_fvgs: int = 20, ob_zone_count: int = 20, untouched_bars: int = 200, window_bars: int = 3000,
            from_bar0: bool = False, window_from: str = "published") -> dict:
    TT = [int(v) * 1000 for v in bars["t"]]            # bar times in milliseconds, as the script's time
    O, H, L, C = ([float(v) for v in bars[k]] for k in ("o", "h", "l", "c"))
    n = len(C)
    last_bar_index = n - 1
    sens = {"Extreme": 6, "High": 2, "Normal": 1.5, "Low": 1}[fvg_sensitivity]
    sl_mult = {"Highest": 9.5, "High": 6, "Normal": 5, "Low": 4, "Lowest": 1.5}[risk]
    atr = R.atr(H, L, C, atr_len)
    atr_u = R.atr(H, L, C, unicorn_atr_len)
    upper_s, lower_s = R.highest(H, swing_len), R.lowest(L, swing_len)
    hi_t, lo_t = R.highest(H, tpsl_len), R.lowest(L, tpsl_len)

    if window_from not in ("published", "first_ready"):
        raise ValueError("window_from must be 'published' or 'first_ready'")
    ready_from = None
    if window_from == "first_ready":          # test setting: first bar on which swing, ATRs, third gap bar and the stop / target history are all defined
        ready_from = swing_len
        for v in ((atr_len - 1, 2) + ((tpsl_len - 1, unicorn_atr_len - 1) if tpsl_method == "Unicorn" else (unicorn_atr_len - 1,) if tpsl_method == "Dynamic" else ())):
            ready_from = max(ready_from, v)
    swing_type = 0
    swing_hist = []          # swing state history (previous-bar value)
    top, bottom = Swing(), Swing()
    bull_list, bear_list = [], []
    info_list = []           # FVG info list
    all_fvg, all_ob = [], []
    unis = None
    last = None

    keys = list(META["outputs"])
    out = {k: [] for k in keys}
    for i in range(n):
        time = TT[i]
        row = {k: False for k in keys if META["outputs"][k]["kind"] == "event"}
        # ---- swings
        hb = R.back(H, i, swing_len)
        lb = R.back(L, i, swing_len)
        if hb > upper_s[i]:
            swing_type = 0
        elif lb < lower_s[i]:
            swing_type = 1
        prev = swing_hist[i - 1] if i >= 1 else None
        if swing_type == 0 and (prev is not None and prev != 0):
            top = Swing(i - swing_len, hb)
        if swing_type == 1 and (prev is not None and prev != 1):
            bottom = Swing(i - swing_len, lb)
        swing_hist.append(swing_type)

        in_window = (i >= ready_from) if ready_from is not None else (True if from_bar0 else (i > last_bar_index - window_bars))
        buy = sell = tpt = slt = False
        if in_window:
            # ---- bullish order blocks
            if len(bull_list) > 0:
                for k in range(len(bull_list) - 1, -1, -1):
                    ob = bull_list[k]
                    if not ob.breaker:
                        if min(O[i], C[i]) < ob.bottom:
                            ob.breaker = True
                            ob.break_time = time
                            row["bb_bear_new"] = True
                    else:
                        if C[i] > ob.top:
                            del bull_list[k]
            if C[i] > top.y and not top.crossed:
                top.crossed = True
                bb = H[i - 1] if i >= 1 else NAN        # box variables as the script initialises them
                bt = L[i - 1] if i >= 1 else NAN
                for q in _pine_for(1, (i - top.x) - 1):
                    lq = R.back(L, i, q)
                    bb = NAN if (lq != lq or bb != bb) else min(lq, bb)
                    if bb == lq:
                        bt = R.back(H, i, q)
                # (the box top above is the high of the candle holding the lowest low; ties go to the older candle)
                size = abs(bt - bb)
                if size <= atr[i] * max_atr_mult:
                    bull_list.insert(0, OBInfo(bt, bb, "bull", None))
                    if len(bull_list) > max_obs:
                        bull_list.pop()
            # ---- bearish order blocks
            if len(bear_list) > 0:
                for k in range(len(bear_list) - 1, -1, -1):
                    ob = bear_list[k]
                    if not ob.breaker:
                        if max(O[i], C[i]) > ob.top:
                            ob.breaker = True
                            ob.break_time = time
                            row["bb_bull_new"] = True
                    else:
                        if C[i] < ob.bottom:
                            del bear_list[k]
            if C[i] < bottom.y and not bottom.crossed:
                bottom.crossed = True
                tb = H[i - 1] if i >= 1 else NAN
                bb2 = L[i - 1] if i >= 1 else NAN
                for q in _pine_for(1, (i - bottom.x) - 1):
                    hq = R.back(H, i, q)
                    tb = NAN if (hq != hq or tb != tb) else max(hq, tb)
                    if tb == hq:
                        bb2 = R.back(L, i, q)
                size = abs(tb - bb2)
                if size <= atr[i] * max_atr_mult:
                    bear_list.insert(0, OBInfo(tb, bb2, "bear", None))
                    if len(bear_list) > max_obs:
                        bear_list.pop()

            # ---- FVG detection
            fo = abs(O[i] - C[i])
            so = abs(R.back(O, i, 1) - R.back(C, i, 1))
            to = abs(R.back(O, i, 2) - R.back(C, i, 2))
            size_sum = fo + so + to
            o1, o2, c1, c2 = R.back(O, i, 1), R.back(O, i, 2), R.back(C, i, 1), R.back(C, i, 2)
            bars_check = (O[i] > C[i] and o1 > c1 and o2 > c2) or (O[i] <= C[i] and o1 <= c1 and o2 <= c2)
            bear_c = bull_c = False
            if bars_check:
                max_co = max(abs(c2 - o1), abs(c1 - O[i]))
                bear_c = (size_sum * sens > atr[i] / 1.5) and (max_co <= atr[i])
                bull_c = bear_c
            l2, h2 = R.back(L, i, 2), R.back(H, i, 2)
            bear_f = H[i] < l2 and c1 < l2 and bear_c
            bull_f = L[i] > h2 and c1 > h2 and bull_c
            new = None
            size = 0.0
            if bear_f:
                new = FVGInfo(l2, H[i], False, time)
                size = abs(l2 - H[i])
            elif bull_f:
                new = FVGInfo(L[i], h2, True, time)
                size = abs(L[i] - h2)
            if size * sens > atr[i]:
                if new is not None:
                    new.start_time = time
                    new.start_bar_index = i
                    new.last_touched = i
                    info_list.insert(0, new)
                    row["fvg_bull_new" if new.is_bull else "fvg_bear_new"] = True
                    while len(info_list) > max_fvgs:
                        info_list.pop()
            for f in info_list:
                if (f.is_bull and L[i] <= f.max) or ((not f.is_bull) and H[i] >= f.min):
                    f.last_touched = i
                if f.end_bar_index is None:
                    if f.is_bull and C[i] < f.min:
                        f.end_bar_index, f.end_time, f.is_inverse = i, time, True
                    if (not f.is_bull) and C[i] > f.max:
                        f.end_bar_index, f.end_time, f.is_inverse = i, time, True
            to_remove = []
            for k in range(len(info_list)):
                idx = len(info_list) - 1 - k
                f = info_list[idx]
                if not f.is_inverse:
                    if f.end_bar_index is None and (i - f.last_touched) > untouched_bars:
                        to_remove.append(idx)
                else:
                    to_remove.append(idx)        # inverse gaps are switched off in the script's settings
            for idx in to_remove:
                del info_list[idx]

            # ---- rebuild the working lists (as the script does every bar)
            to_add = []
            for j in range(len(info_list)):
                to_add.insert(0, info_list[j].copy())
            all_fvg = []
            for j in range(len(to_add)):
                all_fvg.insert(0, to_add[j])
            ob_add = []
            for j in range(min(len(bull_list) - 1, ob_zone_count - 1) + 1):
                ob_add.insert(0, bull_list[j].copy())
            for j in range(min(len(bear_list) - 1, ob_zone_count - 1) + 1):
                ob_add.insert(0, bear_list[j].copy())
            all_ob = []
            for j in range(len(ob_add)):
                all_ob.insert(0, ob_add[j])

            # ---- unicorn state machine
            create = True
            if last is not None and R.isn(last.exit_price):
                create = False
            if create:
                last = Uni("w_overlap", time)
            if last is not None:
                if last.state == "w_overlap":
                    for f in all_fvg:
                        for ob in all_ob:
                            if ob.breaker:
                                if (ob.ob_type == "bear" and f.is_bull) or (ob.ob_type == "bull" and not f.is_bull):
                                    if _overlap_touch(ob, f, time) and (time == f.start_time or time == ob.break_time):
                                        last.state = "overlap"
                                        last.direction = "bull" if f.is_bull else "bear"
                                        last.retrace_to = f.max if f.is_bull else f.min
                                        last.fvg = f
                                        last.ob = ob
                    if last.state == "overlap":
                        row["overlap_bull" if last.direction == "bull" else "overlap_bear"] = True
                if last.state == "overlap":
                    if not require_retracement:
                        last.state = "enter"
                        last.enter_bar = i
                    else:
                        last.state = "w_retrace"
            if last is not None and last.state == "w_retrace":
                if last.direction == "bull" and L[i] < last.retrace_to:
                    last.state = "enter"
                    last.enter_bar = i
                if last.direction == "bear" and H[i] > last.retrace_to:
                    last.state = "enter"
                    last.enter_bar = i
            if last is not None and last.state == "enter" and i >= last.enter_bar + entry_wait:
                last.state = "in_trade"
                last.entry_time = time
                last.entry_price = C[i]
                e = last.entry_price
                if last.direction == "bull":
                    last.entry_type = "long"
                    buy = True
                    if tpsl_method == "Fixed":
                        last.sl = e * (1 - sl_percent / 100.0)
                        last.tp = e * (1 + tp_percent / 100.0)
                    elif tpsl_method == "Dynamic":
                        last.sl = e - atr_u[i] * sl_mult
                        last.tp = e + (abs(e - last.sl) * dynamic_rr)
                    else:
                        last.sl = lo_t[i] - atr_u[i] * unicorn_sl_offset
                        last.tp = e + (abs(e - last.sl) * unicorn_rr)
                else:
                    last.entry_type = "short"
                    sell = True
                    if tpsl_method == "Fixed":
                        last.sl = e * (1 + sl_percent / 100.0)
                        last.tp = e * (1 - tp_percent / 100.0)
                    elif tpsl_method == "Dynamic":
                        last.sl = e + atr_u[i] * sl_mult
                        last.tp = e - (abs(e - last.sl) * dynamic_rr)
                    else:
                        last.sl = hi_t[i] + atr_u[i] * unicorn_sl_offset
                        last.tp = e - (abs(e - last.sl) * unicorn_rr)
            if last is not None and last.state == "in_trade" and time > last.entry_time:
                e = last.entry_price
                if tpsl_method == "Fixed":
                    if last.entry_type == "long" and ((H[i] / e) - 1) * 100 >= tp_percent:
                        tpt = True
                        last.exit_price = e * (1 + tp_percent / 100.0)
                        last.exit_time = time
                        last.state = "tp_hit"
                    if last.entry_type == "short" and ((L[i] / e) - 1) * 100 <= -tp_percent:
                        tpt = True
                        last.exit_price = e * (1 - tp_percent / 100.0)
                        last.exit_time = time
                        last.state = "tp_hit"
                    if last.entry_type == "long" and ((L[i] / e) - 1) * 100 <= -sl_percent:
                        slt = True
                        last.exit_price = e * (1 - sl_percent / 100.0)
                        last.exit_time = time
                        last.state = "sl_hit"
                    if last.entry_type == "short" and ((H[i] / e) - 1) * 100 >= sl_percent:
                        slt = True
                        last.exit_price = e * (1 + sl_percent / 100.0)
                        last.exit_time = time
                        last.state = "sl_hit"
                else:
                    if last.entry_type == "long" and H[i] >= last.tp:
                        tpt = True
                        last.exit_price = last.tp
                        last.exit_time = time
                        last.state = "tp_hit"
                    if last.entry_type == "short" and L[i] <= last.tp:
                        tpt = True
                        last.exit_price = last.tp
                        last.exit_time = time
                        last.state = "tp_hit"
                    if last.entry_type == "long" and L[i] <= last.sl:
                        slt = True
                        last.exit_price = last.sl
                        last.exit_time = time
                        last.state = "sl_hit"
                    if last.entry_type == "short" and H[i] >= last.sl:
                        slt = True
                        last.exit_price = last.sl
                        last.exit_time = time
                        last.state = "sl_hit"
        # ---- render block (every bar)
        if last is not None:
            if last.state == "sl_hit" and time >= last.exit_time:
                row["mark_sl_bottom" if last.entry_type == "long" else "mark_sl_top"] = True
                last.state = "closed"
            if last.state == "tp_hit":
                row["mark_tp_top" if last.entry_type == "long" else "mark_tp_bottom"] = True
                last.state = "closed"
        row["buy"], row["sell"], row["tp_tick"], row["sl_tick"] = buy, sell, tpt, slt
        sc = {"w_overlap": 1, "overlap": 2, "w_retrace": 3, "enter": 4, "in_trade": 5, "closed": 6}
        sgn = lambda d: 1.0 if d in ("bull", "long") else -1.0   # noqa: E731
        row["fvg_active_n"] = float(len(info_list)) if in_window else 0.0
        if last is None:
            row.update(state_code=0.0, pos_side=0.0, plan_side=0.0)
            for k in ("fvg_top", "fvg_bottom", "bb_top", "bb_bottom", "retrace_level", "entry_price", "sl_level", "tp_level", "exit_price"):
                row[k] = NAN
        else:
            row["state_code"] = float(sc[last.state])
            row["pos_side"] = sgn(last.entry_type) if last.state == "in_trade" else 0.0
            row["plan_side"] = sgn(last.direction) if last.state in ("w_retrace", "enter", "in_trade") else 0.0
            if last.fvg is not None:
                row["fvg_top"], row["fvg_bottom"] = last.fvg.max, last.fvg.min
                row["bb_top"], row["bb_bottom"] = last.ob.top, last.ob.bottom
                row["retrace_level"] = last.retrace_to
            else:
                row["fvg_top"] = row["fvg_bottom"] = row["bb_top"] = row["bb_bottom"] = row["retrace_level"] = NAN
            if last.entry_time is not None:
                row["entry_price"], row["sl_level"], row["tp_level"] = last.entry_price, last.sl, last.tp
            else:
                row["entry_price"] = row["sl_level"] = row["tp_level"] = NAN
            row["exit_price"] = last.exit_price
        for k in keys:
            out[k].append(row[k])
    return out
