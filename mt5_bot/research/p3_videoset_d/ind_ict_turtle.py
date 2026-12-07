# -*- coding: utf-8 -*-
"""ICT "turtle soup" setup tracker (fast port). Engineering rebuild, no strategy, no statistics, no result.

How the script works (own words):
 * range: highest high / lowest low over the last N CHART bars, where N = (higher bar size in minutes) / (chart bar size in minutes). There is NO request.security call: the higher
   bar size only sets a bar count. The chart bar size is therefore an input of this port (`tf_minutes`, never inferred). The original stops with an error if the higher size is not larger than the chart size.
 * one setup object at a time (the newest). A new one is created on a bar when there is none or the previous one has an exit price; it freezes the range of its creation bar. It waits for a break of the
   frozen range (low / close under the range low is tested first, then high / close over the range high) on a LATER bar; the break bar fixes the planned side (classic: fade the break; adaptive: the
   side is chosen from the running win / loss counters). It then waits for a later bar that breaks the previous bar's `mss_len`-bar extreme in the planned direction, enters on that bar, and from the
   entry bar onward (the entry bar included) tests take profit and stop loss on every bar.
 * everything runs only for bars with bar_index > last_bar_index - 4900 (window); counters start at zero there. Default here: window = the last `window_bars` bars of the bars given; from_bar0=True
   processes from bar 0 instead.
Outputs are the state at the end of each bar.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "ICT Turtle Soup (range break and market-structure-shift entry tracker)",
    "author": "fluxchart",
    "source_file": "/home/user/owner_private/indicators/videos/ict_turtle_soup__fluxchart__v1.0_owner_paste.pine",
    "source_sha256": "47b3cd51e9f4e424f3725683db08703c3aa2514aeac3a9c31f0f3ec743589951",
    "pine_version": 5,
    "defaults": {"mss_len": 10, "higher_tf_minutes": 60, "breakout": "Wick", "entry_method": "Classic", "tpsl_method": "Dynamic", "risk": "Low",
                 "tp_percent": 0.3, "sl_percent": 0.4, "atr_len": 5, "rr": 0.9, "max_tp_last_hour": False, "window_bars": 4900,
                 "from_bar0": False, "bar_len_cast": "trunc", "window_from": "published"},
    "outputs": {
        "buy": {"kind": "event", "desc": "long entry taken on this bar (the script's buy alert tick / Buy label). Signal."},
        "sell": {"kind": "event", "desc": "short entry taken on this bar (sell alert tick / Sell label). Signal."},
        "tp_tick": {"kind": "event", "desc": "take-profit condition met on this bar (alert tick); can be true together with sl_tick on the same bar. Outcome mark."},
        "sl_tick": {"kind": "event", "desc": "stop-loss condition met on this bar (alert tick). Outcome mark."},
        "grab_buyside": {"kind": "event", "desc": "break of the frozen range HIGH registered on this bar (liquidity grab above; drawn as a circle above the bar). Signal."},
        "grab_sellside": {"kind": "event", "desc": "break of the frozen range LOW registered on this bar (liquidity grab below). Signal."},
        "mark_sl_top": {"kind": "event", "desc": "SL circle above the bar: a short trade ended on its stop on this bar (plotted mark)."},
        "mark_sl_bottom": {"kind": "event", "desc": "SL circle below the bar: a long trade ended on its stop on this bar."},
        "mark_tp_top": {"kind": "event", "desc": "TP cross above the bar: a long trade ended on its target on this bar (not drawn when the stop also hit on that bar)."},
        "mark_tp_bottom": {"kind": "event", "desc": "TP cross below the bar: a short trade ended on its target on this bar (not drawn when the stop also hit)."},
        "pos_side": {"kind": "side", "desc": "+1 long trade open (state entry taken at the end of the bar), -1 short trade open, 0 otherwise. Direction."},
        "plan_side": {"kind": "side", "desc": "+1 / -1 = side of the setup after its break (waiting for execution or trade open), 0 while waiting for the break, done or no setup. Direction."},
        "state_code": {"kind": "value", "desc": "setup state at the end of the bar: 0 no setup, 1 waiting for range break, 2 waiting for execution, 3 entry taken, 4 done (trade ended this bar)."},
        "high_breaks": {"kind": "value", "desc": "running counter used by the adaptive entry method (long wins minus long losses), zero at the window start."},
        "low_breaks": {"kind": "value", "desc": "running counter (short wins minus short losses), zero at the window start."},
        "range_high": {"kind": "zone", "desc": "frozen range high of the current setup (NaN if no setup). Zone top."},
        "range_low": {"kind": "zone", "desc": "frozen range low of the current setup. Zone bottom."},
        "liq_level": {"kind": "line", "desc": "the swept range edge after the break (NaN before the break)."},
        "liq_top": {"kind": "zone", "desc": "swept level + atr/3 using THIS bar's atr (the chart box uses the last bar's atr for every setup)."},
        "liq_bottom": {"kind": "zone", "desc": "swept level - atr/3 using this bar's atr."},
        "entry_price": {"kind": "line", "desc": "entry price of the current setup from its entry bar on (NaN before; still shown on the exit bar)."},
        "sl_level": {"kind": "line", "desc": "stop level of the current trade (entry bar to exit bar). Stop."},
        "tp_level": {"kind": "line", "desc": "target level of the current trade (entry bar to exit bar). Target."},
        "exit_price": {"kind": "line", "desc": "the script's exit price on the exit bar (NaN otherwise)."},
    },
}

_RISK = {"Highest": 10.0, "High": 6.5, "Normal": 5.5, "Low": 3.5, "Lowest": 1.15}
_W, _X, _E, _D = 1, 2, 3, 4  # waiting for break, waiting for execution, entry taken, done


def bar_length(tf_minutes: float, higher_tf_minutes: float, cast: str = "trunc") -> int:
    if tf_minutes is None or tf_minutes <= 0:
        raise ValueError("tf_minutes (chart bar size in minutes) is required")
    if higher_tf_minutes * 60 <= tf_minutes * 60:
        raise ValueError("higher timeframe must be higher than the chart timeframe (the original stops with a runtime error)")
    v = higher_tf_minutes / tf_minutes
    return int(v) if cast == "trunc" else int(np.floor(v + 0.5))


def compute(bars: dict, tf_minutes: float | None = None, mss_len: int = 10, higher_tf_minutes: float = 60, breakout: str = "Wick", entry_method: str = "Classic",
            tpsl_method: str = "Dynamic", risk: str = "Low", tp_percent: float = 0.3, sl_percent: float = 0.4, atr_len: int = 5, rr: float = 0.9,
            max_tp_last_hour: bool = False, window_bars: int = 4900, from_bar0: bool = False, bar_len_cast: str = "trunc", window_from: str = "published") -> dict:
    t = np.asarray(bars["t"])
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    m = len(c)
    nb_ = bar_length(tf_minutes, higher_tf_minutes, bar_len_cast)
    mult = _RISK[risk]
    atr = T.atr(h, l, c, atr_len)
    hi_r = T.highest(h, nb_)
    lo_r = T.lowest(l, nb_)
    hi_m = T.highest(h, mss_len)
    lo_m = T.lowest(l, mss_len)
    hi_m1 = T.shift(hi_m, 1)
    lo_m1 = T.shift(lo_m, 1)
    if window_from not in ("published", "first_ready"):
        raise ValueError("window_from must be 'published' or 'first_ready'")
    start = 0 if from_bar0 else max(0, m - window_bars)
    if window_from == "first_ready":          # test setting: the window starts on the first bar on which the range (N bars), the previous-bar swing extreme and the ATR all exist
        start = max(nb_ - 1, mss_len, atr_len - 1)
    close_mode = breakout == "Close"

    nan = np.nan
    ev = {k: np.zeros(m, dtype=bool) for k in ("buy", "sell", "tp_tick", "sl_tick", "grab_buyside", "grab_sellside", "mark_sl_top", "mark_sl_bottom", "mark_tp_top", "mark_tp_bottom")}
    pos_side, plan_side, state_code = np.zeros(m), np.zeros(m), np.zeros(m)
    hb_out, lb_out = np.zeros(m), np.zeros(m)
    z = {k: np.full(m, nan) for k in ("range_high", "range_low", "liq_level", "liq_top", "liq_bottom", "entry_price", "sl_level", "tp_level", "exit_price")}

    has = False
    state = 0
    s_i = 0
    rh = rl = nan
    sw_i = -1
    sw_price = nan
    sw_buy = False
    etype = 0
    sl = tp = ep = xp = nan
    entered = False
    hb = lb = 0
    for i in range(m):
        if i >= start:
            if (not has) or (xp == xp):
                has = True
                state, s_i, rh, rl = _W, i, hi_r[i], lo_r[i]
                sw_i, sw_price, sw_buy, etype = -1, nan, False, 0
                sl = tp = ep = xp = nan
                entered = False
            if state == _W and i > s_i:
                lo_test = c[i] if close_mode else l[i]
                hi_test = c[i] if close_mode else h[i]
                if lo_test < rl:
                    if entry_method == "Classic" or hb > lb:
                        etype = 1
                    else:
                        etype = -1
                    sw_i, sw_price, sw_buy = i, rl, False
                    state = _X
                    ev["grab_sellside"][i] = True
                elif hi_test > rh:
                    if entry_method == "Classic" or hb <= lb:
                        etype = -1
                    else:
                        etype = 1
                    sw_i, sw_price, sw_buy = i, rh, True
                    state = _X
                    ev["grab_buyside"][i] = True
            if state == _X and i > sw_i:
                if etype == -1:
                    if (c[i] if close_mode else l[i]) < lo_m1[i]:
                        ev["sell"][i] = True
                        state, entered = _E, True
                        ep = c[i] if close_mode else lo_m1[i]
                        if tpsl_method == "Fixed":
                            sl = ep * (1 + sl_percent / 100.0)
                            tp = ep * (1 - tp_percent / 100.0)
                        else:
                            sl = hi_m[i] + atr[i] * mult
                            tp = ep - abs(ep - sl) * rr
                else:
                    if (c[i] if close_mode else h[i]) > hi_m1[i]:
                        ev["buy"][i] = True
                        state, entered = _E, True
                        ep = c[i] if close_mode else hi_m1[i]
                        if tpsl_method == "Fixed":
                            sl = ep * (1 - sl_percent / 100.0)
                            tp = ep * (1 + tp_percent / 100.0)
                        else:
                            sl = lo_m[i] - atr[i] * mult
                            tp = ep + abs(ep - sl) * rr
            if state == _E:
                if tpsl_method == "Fixed":
                    if etype == 1 and ((h[i] / ep) - 1) * 100 >= tp_percent:
                        ev["tp_tick"][i] = True
                        xp, state = ep * (1 + tp_percent / 100.0), 10
                        hb += 1
                    if etype == -1 and ((l[i] / ep) - 1) * 100 <= -tp_percent:
                        ev["tp_tick"][i] = True
                        xp, state = ep * (1 - tp_percent / 100.0), 10
                        lb += 1
                    if etype == 1 and ((l[i] / ep) - 1) * 100 <= -sl_percent:
                        ev["sl_tick"][i] = True
                        xp, state = ep * (1 - sl_percent / 100.0), 11
                        hb -= 1
                    if etype == -1 and ((h[i] / ep) - 1) * 100 >= sl_percent:
                        ev["sl_tick"][i] = True
                        xp, state = ep * (1 + sl_percent / 100.0), 11
                        lb -= 1
                else:
                    if etype == 1 and ((max_tp_last_hour and h[i] >= rh) or h[i] >= tp):
                        ev["tp_tick"][i] = True
                        mx, mn = max(rh, tp), min(rh, tp)
                        xp, state = (mx if h[i] >= mx else mn), 10
                        hb += 1
                    if etype == -1 and ((max_tp_last_hour and l[i] <= rl) or l[i] <= tp):
                        ev["tp_tick"][i] = True
                        mn, mx = min(rl, tp), max(rl, tp)
                        xp, state = (mn if l[i] <= mn else mx), 10
                        lb += 1
                    if etype == 1 and l[i] <= sl:
                        ev["sl_tick"][i] = True
                        xp, state = sl, 11
                        hb -= 1
                    if etype == -1 and h[i] >= sl:
                        ev["sl_tick"][i] = True
                        xp, state = sl, 11
                        lb -= 1
            # the plotted marks (run on every bar for the newest setup)
            if has:
                if state == 11:
                    ev["mark_sl_bottom" if etype == 1 else "mark_sl_top"][i] = True
                    state = _D
                if state == 10:
                    ev["mark_tp_top" if etype == 1 else "mark_tp_bottom"][i] = True
                    state = _D
        if has:
            state_code[i] = state
            pos_side[i] = etype if state == _E else 0
            plan_side[i] = etype if state in (_X, _E) else 0
            z["range_high"][i], z["range_low"][i] = rh, rl
            if sw_i >= 0:
                z["liq_level"][i] = sw_price
                z["liq_top"][i] = sw_price + atr[i] / 3.0
                z["liq_bottom"][i] = sw_price - atr[i] / 3.0
            if entered:
                z["entry_price"][i], z["sl_level"][i], z["tp_level"][i] = ep, sl, tp
            z["exit_price"][i] = xp
        hb_out[i], lb_out[i] = hb, lb
    out = dict(ev)
    out.update(pos_side=pos_side, plan_side=plan_side, state_code=state_code, high_breaks=hb_out, low_breaks=lb_out)
    out.update(z)
    return out
