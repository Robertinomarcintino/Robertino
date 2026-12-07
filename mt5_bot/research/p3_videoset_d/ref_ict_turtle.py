# -*- coding: utf-8 -*-
"""Second port of the turtle-soup tracker: plain Python, one setup object with string states, times compared as the script does (written from the source, not from ind_ict_turtle.py).
Same compute() signature and keys. Built-ins from pine_ref only."""
from __future__ import annotations

import math

from . import pine_ref as R
from .ind_ict_turtle import META  # contract only

NAN = float("nan")


class Setup:
    def __init__(self, state, start_time):
        self.state = state
        self.start_time = start_time
        self.hi = NAN
        self.lo = NAN
        self.sweep = None            # (side string, price, end_time)
        self.sl = NAN
        self.tp = NAN
        self.entry_type = None
        self.entry_time = None
        self.exit_time = None
        self.entry_price = NAN
        self.exit_price = NAN


def _bar_len(tf_min, htf_min, cast):
    if tf_min is None or tf_min <= 0:
        raise ValueError("tf_minutes is required")
    if htf_min * 60 <= tf_min * 60:
        raise ValueError("higher timeframe must be above the chart timeframe")
    q = htf_min / tf_min
    return int(math.trunc(q)) if cast == "trunc" else int(math.floor(q + 0.5))


def compute(bars: dict, tf_minutes=None, mss_len: int = 10, higher_tf_minutes: float = 60, breakout: str = "Wick", entry_method: str = "Classic",
            tpsl_method: str = "Dynamic", risk: str = "Low", tp_percent: float = 0.3, sl_percent: float = 0.4, atr_len: int = 5, rr: float = 0.9,
            max_tp_last_hour: bool = False, window_bars: int = 4900, from_bar0: bool = False, bar_len_cast: str = "trunc", window_from: str = "published") -> dict:
    TT = [int(v) for v in bars["t"]]
    H, L, C = ([float(v) for v in bars[k]] for k in ("h", "l", "c"))
    n = len(C)
    last_bar_index = n - 1
    blen = _bar_len(tf_minutes, higher_tf_minutes, bar_len_cast)
    mult = {"Highest": 10.0, "High": 6.5, "Normal": 5.5, "Low": 3.5, "Lowest": 1.15}[risk]
    atr = R.atr(H, L, C, atr_len)
    high12, low12 = R.highest(H, blen), R.lowest(L, blen)
    high_mss, low_mss = R.highest(H, mss_len), R.lowest(L, mss_len)
    max_dist = None if from_bar0 else window_bars
    if window_from not in ("published", "first_ready"):
        raise ValueError("window_from must be 'published' or 'first_ready'")
    ready_from = max(blen - 1, mss_len, atr_len - 1) if window_from == "first_ready" else None      # test setting: first bar on which range, swing extreme and ATR are all defined

    keys = list(META["outputs"])
    out = {k: [] for k in keys}
    last = None
    high_breaks = 0
    low_breaks = 0
    for i in range(n):
        time = TT[i]
        buy = sell = tpt = slt = False
        grab_buy = grab_sell = False
        r_top_sl = r_bot_sl = r_top_tp = r_bot_tp = False
        in_window = (i >= ready_from) if ready_from is not None else (True if max_dist is None else (i > last_bar_index - max_dist))
        if in_window:
            create = True
            if last is not None and R.isn(last.exit_price):
                create = False
            if create:
                ts = Setup("w_break", time)
                ts.hi, ts.lo = high12[i], low12[i]
                last = ts
            if last is not None:
                if last.state == "w_break":
                    if time > last.start_time:
                        if (C[i] if breakout == "Close" else L[i]) < last.lo:
                            if entry_method == "Classic" or high_breaks > low_breaks:
                                last.sweep = ("low_side", last.lo, time)
                                last.entry_type = "long"
                            elif high_breaks <= low_breaks:
                                last.sweep = ("low_side", last.lo, time)
                                last.entry_type = "short"
                            last.state = "w_exec"
                            grab_sell = True
                        elif (C[i] if breakout == "Close" else H[i]) > last.hi:
                            if entry_method == "Classic" or high_breaks <= low_breaks:
                                last.sweep = ("high_side", last.hi, time)
                                last.entry_type = "short"
                            elif high_breaks > low_breaks:
                                last.sweep = ("high_side", last.hi, time)
                                last.entry_type = "long"
                            last.state = "w_exec"
                            grab_buy = True
                if last.state == "w_exec":
                    if time > last.sweep[2]:
                        if last.entry_type == "short":
                            if (C[i] if breakout == "Close" else L[i]) < R.back(low_mss, i, 1):
                                sell = True
                                last.state = "in_trade"
                                last.entry_time = time
                                last.entry_price = C[i] if breakout == "Close" else R.back(low_mss, i, 1)
                                if tpsl_method == "Fixed":
                                    last.sl = last.entry_price * (1 + sl_percent / 100.0)
                                    last.tp = last.entry_price * (1 - tp_percent / 100.0)
                                else:
                                    last.sl = high_mss[i] + atr[i] * mult
                                    last.tp = last.entry_price - (abs(last.entry_price - last.sl) * rr)
                        else:
                            if (C[i] if breakout == "Close" else H[i]) > R.back(high_mss, i, 1):
                                buy = True
                                last.state = "in_trade"
                                last.entry_time = time
                                last.entry_price = C[i] if breakout == "Close" else R.back(high_mss, i, 1)
                                if tpsl_method == "Fixed":
                                    last.sl = last.entry_price * (1 - sl_percent / 100.0)
                                    last.tp = last.entry_price * (1 + tp_percent / 100.0)
                                else:
                                    last.sl = low_mss[i] - atr[i] * mult
                                    last.tp = last.entry_price + (abs(last.entry_price - last.sl) * rr)
            if last is not None and last.state == "in_trade":
                e = last.entry_price
                if tpsl_method == "Fixed":
                    if last.entry_type == "long" and ((H[i] / e) - 1) * 100 >= tp_percent:
                        tpt = True
                        last.exit_price = e * (1 + tp_percent / 100.0)
                        last.exit_time = time
                        last.state = "tp_hit"
                        high_breaks += 1
                    if last.entry_type == "short" and ((L[i] / e) - 1) * 100 <= -tp_percent:
                        tpt = True
                        last.exit_price = e * (1 - tp_percent / 100.0)
                        last.exit_time = time
                        last.state = "tp_hit"
                        low_breaks += 1
                    if last.entry_type == "long" and ((L[i] / e) - 1) * 100 <= -sl_percent:
                        slt = True
                        last.exit_price = e * (1 - sl_percent / 100.0)
                        last.exit_time = time
                        last.state = "sl_hit"
                        high_breaks -= 1
                    if last.entry_type == "short" and ((H[i] / e) - 1) * 100 >= sl_percent:
                        slt = True
                        last.exit_price = e * (1 + sl_percent / 100.0)
                        last.exit_time = time
                        last.state = "sl_hit"
                        low_breaks -= 1
                else:
                    if last.entry_type == "long" and ((max_tp_last_hour and H[i] >= last.hi) or H[i] >= last.tp):
                        tpt = True
                        top = max(last.hi, last.tp)
                        last.exit_price = top if H[i] >= top else min(last.hi, last.tp)
                        last.exit_time = time
                        last.state = "tp_hit"
                        high_breaks += 1
                    if last.entry_type == "short" and ((max_tp_last_hour and L[i] <= last.lo) or L[i] <= last.tp):
                        tpt = True
                        bot = min(last.lo, last.tp)
                        last.exit_price = bot if L[i] <= bot else max(last.lo, last.tp)
                        last.exit_time = time
                        last.state = "tp_hit"
                        low_breaks += 1
                    if last.entry_type == "long" and L[i] <= last.sl:
                        slt = True
                        last.exit_price = last.sl
                        last.exit_time = time
                        last.state = "sl_hit"
                        high_breaks -= 1
                    if last.entry_type == "short" and H[i] >= last.sl:
                        slt = True
                        last.exit_price = last.sl
                        last.exit_time = time
                        last.state = "sl_hit"
                        low_breaks -= 1
        # render block: runs on every bar
        if last is not None:
            if last.state == "sl_hit" and time >= last.exit_time:
                if last.entry_type == "long":
                    r_bot_sl = True
                else:
                    r_top_sl = True
                last.state = "closed"
            if last.state == "tp_hit":
                if last.entry_type == "long":
                    r_top_tp = True
                else:
                    r_bot_tp = True
                last.state = "closed"
        row = {"buy": buy, "sell": sell, "tp_tick": tpt, "sl_tick": slt, "grab_buyside": grab_buy, "grab_sellside": grab_sell,
               "mark_sl_top": r_top_sl, "mark_sl_bottom": r_bot_sl, "mark_tp_top": r_top_tp, "mark_tp_bottom": r_bot_tp}
        sc = {"w_break": 1, "w_exec": 2, "in_trade": 3, "closed": 4}
        sign = lambda s: 1.0 if s == "long" else -1.0   # noqa: E731
        if last is None:
            row.update(state_code=0.0, pos_side=0.0, plan_side=0.0)
            for k in ("range_high", "range_low", "liq_level", "liq_top", "liq_bottom", "entry_price", "sl_level", "tp_level", "exit_price"):
                row[k] = NAN
        else:
            row["state_code"] = float(sc[last.state])
            row["pos_side"] = sign(last.entry_type) if last.state == "in_trade" else 0.0
            row["plan_side"] = sign(last.entry_type) if last.state in ("w_exec", "in_trade") else 0.0
            row["range_high"], row["range_low"] = last.hi, last.lo
            if last.sweep is not None:
                lv = last.sweep[1]
                row["liq_level"], row["liq_top"], row["liq_bottom"] = lv, lv + atr[i] / 3.0, lv - atr[i] / 3.0
            else:
                row["liq_level"] = row["liq_top"] = row["liq_bottom"] = NAN
            if last.entry_time is not None:
                row["entry_price"], row["sl_level"], row["tp_level"] = last.entry_price, last.sl, last.tp
            else:
                row["entry_price"] = row["sl_level"] = row["tp_level"] = NAN
            row["exit_price"] = last.exit_price
        row["high_breaks"], row["low_breaks"] = float(high_breaks), float(low_breaks)
        for k in keys:
            out[k].append(row[k])
    return out
