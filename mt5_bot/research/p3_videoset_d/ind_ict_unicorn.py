# -*- coding: utf-8 -*-
"""ICT "unicorn" setup tracker: fair value gap overlapping a breaker block (fast port). Engineering rebuild, no strategy, no statistics, no result.

How the script works (own words), default settings:
 * swing detection (window `swing_len`): a swing high is registered when the bar `swing_len` back is higher than the last `swing_len` bars (state switch from "low side" to "high side"), a swing low the
   mirror; each swing remembers its price and bar and whether price has already closed through it.
 * order blocks: when a close goes through the latest uncrossed swing high, a bullish block is created = the candle with the lowest low between that swing bar (exclusive) and the previous bar, kept if its
   height is at most atr(10) * 3.5; mirror for a close under the swing low (bearish block = candle with the highest high). At most 40 per side, newest first. A block becomes a "breaker" when the body
   extreme (open / close) goes through its far edge; a breaker is deleted when a close goes through its other edge. Only the newest 20 per side are visible to the setup logic.
 * fair value gaps: three same-colour candles, gap between candle 1 and 3, closed 2 not entering it, body size sum and gap size large enough against atr(10); list of at most 20, newest first;
   an FVG ends (and is deleted at once, because inverse gaps are switched off) when a close goes through its far edge, and is deleted if untouched for more than 200 bars.
 * setup (one at a time, same replace rule as the turtle script): waits until a breaker block of the opposite block type overlaps (price-wise) an FVG of the matching direction, tested only on a bar where
   the FVG was just created or the block just turned breaker; the LAST matching pair in list order is kept. Then "enter position" (or wait for a retracement into the gap edge if required), and the entry
   is taken one bar later at the close. Take profit / stop loss are tested from the bar after the entry.
 * everything inside a window of the last `window_bars` bars of the bars given (default 3000); the swing detection itself runs from bar 0. `from_bar0=True` processes all bars.
Outputs are the state at the end of each bar. Volume is not used by any default path.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "ICT Unicorn (breaker block overlapping a fair value gap)",
    "author": "fluxchart",
    "source_file": "/home/user/owner_private/indicators/videos/ict_unicorn__fluxchart__v3.0.pine",
    "source_sha256": "a253199b1015e731ed25c8b84fee0214b2d8a387d890a58a550bf277cefe9bbf",
    "pine_version": 5,
    "defaults": {"swing_len": 10, "fvg_sensitivity": "Normal", "require_retracement": False, "tpsl_method": "Unicorn", "risk": "Normal",
                 "tp_percent": 0.3, "sl_percent": 0.4, "atr_len": 10, "unicorn_atr_len": 50, "tpsl_len": 100, "entry_wait": 1,
                 "unicorn_rr": 0.57, "dynamic_rr": 0.86, "unicorn_sl_offset": 4.75, "max_atr_mult": 3.5, "max_obs": 40, "max_fvgs": 20,
                 "ob_zone_count": 20, "untouched_bars": 200, "window_bars": 3000, "from_bar0": False, "window_from": "published"},
    "outputs": {
        "buy": {"kind": "event", "desc": "long entry taken on this bar (Buy label / buy alert tick). Signal."},
        "sell": {"kind": "event", "desc": "short entry taken on this bar (Sell label / sell alert tick). Signal."},
        "tp_tick": {"kind": "event", "desc": "take-profit condition met on this bar (alert tick); can coincide with sl_tick. Outcome mark."},
        "sl_tick": {"kind": "event", "desc": "stop-loss condition met on this bar (alert tick). Outcome mark."},
        "mark_sl_top": {"kind": "event", "desc": "SL circle above the bar (a short trade ended on its stop)."},
        "mark_sl_bottom": {"kind": "event", "desc": "SL circle below the bar (a long trade ended on its stop)."},
        "mark_tp_top": {"kind": "event", "desc": "TP cross above the bar (a long trade reached its target; not drawn if the stop also hit)."},
        "mark_tp_bottom": {"kind": "event", "desc": "TP cross below the bar (a short trade reached its target; not drawn if the stop also hit)."},
        "overlap_bull": {"kind": "event", "desc": "the setup found a bullish overlap (breaker block + bullish FVG) on this bar (confirming bar). Signal (earlier than the entry)."},
        "overlap_bear": {"kind": "event", "desc": "the setup found a bearish overlap on this bar. Signal."},
        "fvg_bull_new": {"kind": "event", "desc": "a bullish fair value gap was registered on this bar (confirming bar = third candle)."},
        "fvg_bear_new": {"kind": "event", "desc": "a bearish fair value gap was registered on this bar."},
        "bb_bull_new": {"kind": "event", "desc": "a bearish order block turned into a (bullish) breaker block on this bar. Not available in the output-only copy."},
        "bb_bear_new": {"kind": "event", "desc": "a bullish order block turned into a (bearish) breaker block on this bar. Not available in the output-only copy."},
        "pos_side": {"kind": "side", "desc": "+1 long trade open / -1 short trade open at the end of the bar (state entry taken), else 0. Direction."},
        "plan_side": {"kind": "side", "desc": "+1 / -1 = direction of the setup from the overlap bar until its end (retracement wait, enter, entry taken), else 0."},
        "state_code": {"kind": "value", "desc": "setup state at the end of the bar: 0 none, 1 waiting for overlap, 3 waiting for retracement, 4 enter position (entry next bar), 5 entry taken, 6 done (trade ended this bar)."},
        "fvg_active_n": {"kind": "value", "desc": "number of fair value gaps in the script's list after this bar."},
        "fvg_top": {"kind": "zone", "desc": "upper edge of the FVG matched by the current setup (from the overlap bar on; the script draws it only for setups that entered)."},
        "fvg_bottom": {"kind": "zone", "desc": "lower edge of the matched FVG."},
        "bb_top": {"kind": "zone", "desc": "upper edge of the matched breaker block (from the overlap bar on)."},
        "bb_bottom": {"kind": "zone", "desc": "lower edge of the matched breaker block."},
        "retrace_level": {"kind": "line", "desc": "level the retracement must reach (gap top for long, gap bottom for short); only used when a retracement is required."},
        "entry_price": {"kind": "line", "desc": "entry price (close of the entry bar) from the entry bar on."},
        "sl_level": {"kind": "line", "desc": "stop level of the current trade (entry bar to exit bar). Stop."},
        "tp_level": {"kind": "line", "desc": "target level of the current trade (entry bar to exit bar). Target."},
        "exit_price": {"kind": "line", "desc": "the script's exit price on the exit bar (NaN otherwise)."},
    },
}

_SENS = {"Extreme": 6.0, "High": 2.0, "Normal": 1.5, "Low": 1.0}
_RISK = {"Highest": 9.5, "High": 6.0, "Normal": 5.0, "Low": 4.0, "Lowest": 1.5}
WAIT, OVL, RETR, ENTER, ENTRY, DONE, TPX, SLX = 1, 2, 3, 4, 5, 6, 7, 8


def _ob_box(lo, hi, x, i, bull):
    """Candle chosen as order block between swing bar x (excluded) and bar i-1 (included): bull = lowest low (oldest bar wins a tie) -> (top, bottom); bear = highest high -> (top, bottom)."""
    if x is None or i - x - 1 < 1:
        return np.nan, np.nan
    if bull:
        seg = lo[x + 1:i]
        if np.isnan(seg).any():
            return np.nan, np.nan
        k = int(np.argmin(seg))
        return hi[x + 1 + k], seg[k]
    seg = hi[x + 1:i]
    if np.isnan(seg).any():
        return np.nan, np.nan
    k = int(np.argmax(seg))
    return seg[k], lo[x + 1 + k]


def compute(bars: dict, swing_len: int = 10, fvg_sensitivity: str = "Normal", require_retracement: bool = False, tpsl_method: str = "Unicorn",
            risk: str = "Normal", tp_percent: float = 0.3, sl_percent: float = 0.4, atr_len: int = 10, unicorn_atr_len: int = 50, tpsl_len: int = 100,
            entry_wait: int = 1, unicorn_rr: float = 0.57, dynamic_rr: float = 0.86, unicorn_sl_offset: float = 4.75, max_atr_mult: float = 3.5,
            max_obs: int = 40, max_fvgs: int = 20, ob_zone_count: int = 20, untouched_bars: int = 200, window_bars: int = 3000,
            from_bar0: bool = False, window_from: str = "published") -> dict:
    o, h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("o", "h", "l", "c"))
    m = len(c)
    sens = _SENS[fvg_sensitivity]
    sl_mult = _RISK[risk]
    atr = T.atr(h, l, c, atr_len)
    atr_u = T.atr(h, l, c, unicorn_atr_len)
    hi_s, lo_s = T.highest(h, swing_len), T.lowest(l, swing_len)
    h_back, l_back = T.shift(h, swing_len), T.shift(l, swing_len)
    hi_t, lo_t = T.highest(h, tpsl_len), T.lowest(l, tpsl_len)
    if window_from not in ("published", "first_ready"):
        raise ValueError("window_from must be 'published' or 'first_ready'")
    start = 0 if from_bar0 else max(0, m - window_bars)
    if window_from == "first_ready":          # test setting: the first bar on which swing, ATRs, the third bar of a gap and (stop methods Unicorn / Dynamic) the stop / target history all exist
        need = [swing_len, atr_len - 1, 2]
        if tpsl_method == "Unicorn":
            need += [tpsl_len - 1, unicorn_atr_len - 1]
        elif tpsl_method == "Dynamic":
            need += [unicorn_atr_len - 1]
        start = max(need)
    nan = np.nan

    names_b = ("buy", "sell", "tp_tick", "sl_tick", "mark_sl_top", "mark_sl_bottom", "mark_tp_top", "mark_tp_bottom", "overlap_bull", "overlap_bear",
               "fvg_bull_new", "fvg_bear_new", "bb_bull_new", "bb_bear_new")
    ev = {k: np.zeros(m, dtype=bool) for k in names_b}
    pos_side, plan_side, state_code, fvg_n = np.zeros(m), np.zeros(m), np.zeros(m), np.zeros(m)
    z = {k: np.full(m, nan) for k in ("fvg_top", "fvg_bottom", "bb_top", "bb_bottom", "retrace_level", "entry_price", "sl_level", "tp_level", "exit_price")}

    sw_type = 0
    prev_sw = None
    top = [None, nan, False]     # bar, price, crossed
    bot = [None, nan, False]
    bulls, bears = [], []        # order blocks, newest first: [top, bottom, breaker, break_bar]
    fvgs = []                    # [max, min, is_bull, start_bar, last_touched]

    has = False
    st = 0
    u_dir = 0
    u_fvg = u_ob = (nan, nan)
    u_retr = nan
    u_enter = -1
    u_entry_bar = -1
    u_etype = 0
    sl = tp = ep = xp = nan

    for i in range(m):
        # swing state machine (all bars)
        if h_back[i] > hi_s[i]:
            sw_type = 0
        elif l_back[i] < lo_s[i]:
            sw_type = 1
        if prev_sw is not None:
            if sw_type == 0 and prev_sw != 0:
                top = [i - swing_len, h_back[i], False]
            if sw_type == 1 and prev_sw != 1:
                bot = [i - swing_len, l_back[i], False]
        prev_sw = sw_type
        if i < start:
            continue

        # order blocks
        for lst, bull in ((bulls, True), (bears, False)):
            for idx in range(len(lst) - 1, -1, -1):
                ob = lst[idx]
                if not ob[2]:
                    hit = (min(o[i], c[i]) < ob[1]) if bull else (max(o[i], c[i]) > ob[0])
                    if hit:
                        ob[2], ob[3] = True, i
                        ev["bb_bear_new" if bull else "bb_bull_new"][i] = True
                else:
                    if (c[i] > ob[0]) if bull else (c[i] < ob[1]):
                        del lst[idx]
            sw = top if bull else bot
            if (c[i] > sw[1] if bull else c[i] < sw[1]) and not sw[2]:
                sw[2] = True
                t_, b_ = _ob_box(l, h, sw[0], i, bull)
                if abs(t_ - b_) <= atr[i] * max_atr_mult:
                    lst.insert(0, [t_, b_, False, -1])
                    if len(lst) > max_obs:
                        lst.pop()

        # fair value gaps
        bar_ok = False
        if i >= 2:
            same = (o[i] > c[i] and o[i - 1] > c[i - 1] and o[i - 2] > c[i - 2]) or (o[i] <= c[i] and o[i - 1] <= c[i - 1] and o[i - 2] <= c[i - 2])
            size_sum = abs(o[i] - c[i]) + abs(o[i - 1] - c[i - 1]) + abs(o[i - 2] - c[i - 2])
            max_co = max(abs(c[i - 2] - o[i - 1]), abs(c[i - 1] - o[i]))
            cond = same and (size_sum * sens > atr[i] / 1.5) and (max_co <= atr[i])
            bear_f = h[i] < l[i - 2] and c[i - 1] < l[i - 2] and cond
            bull_f = l[i] > h[i - 2] and c[i - 1] > h[i - 2] and cond
            if bear_f:
                new, sz = [l[i - 2], h[i], False, i, i], abs(l[i - 2] - h[i])
            elif bull_f:
                new, sz = [l[i], h[i - 2], True, i, i], abs(l[i] - h[i - 2])
            else:
                new, sz = None, 0.0
            if sz * sens > atr[i] and new is not None:
                fvgs.insert(0, new)
                ev["fvg_bull_new" if new[2] else "fvg_bear_new"][i] = True
                while len(fvgs) > max_fvgs:
                    fvgs.pop()
        keep = []
        for f in fvgs:
            if (f[2] and l[i] <= f[0]) or ((not f[2]) and h[i] >= f[1]):
                f[4] = i
            ended = (c[i] < f[1]) if f[2] else (c[i] > f[0])
            if ended:
                continue                       # an ended gap becomes inverse and is dropped at once (inverse gaps are off)
            if (i - f[4]) > untouched_bars:
                continue
            keep.append(f)
        fvgs = keep
        fvg_n[i] = len(fvgs)
        all_ob = bulls[:ob_zone_count] + bears[:ob_zone_count]
        all_ob_type = [True] * len(bulls[:ob_zone_count]) + [False] * len(bears[:ob_zone_count])

        # setup
        if (not has) or (xp == xp):
            has, st, u_dir = True, WAIT, 0
            u_fvg = u_ob = (nan, nan)
            u_retr, u_enter, u_entry_bar, u_etype = nan, -1, -1, 0
            sl = tp = ep = xp = nan
        if st == WAIT:
            for f in fvgs:
                for ob, ob_bull in zip(all_ob, all_ob_type):
                    if not ob[2]:
                        continue
                    if (not ob_bull and f[2]) or (ob_bull and not f[2]):
                        if min(ob[0], f[0]) - max(ob[1], f[1]) > 0 and (i == f[3] or i == ob[3]):
                            st = OVL
                            u_dir = 1 if f[2] else -1
                            u_retr = f[0] if f[2] else f[1]
                            u_fvg, u_ob = (f[0], f[1]), (ob[0], ob[1])
            if st == OVL:
                ev["overlap_bull" if u_dir == 1 else "overlap_bear"][i] = True
        if st == OVL:
            if not require_retracement:
                st, u_enter = ENTER, i
            else:
                st = RETR
        if st == RETR:
            if u_dir == 1 and l[i] < u_retr:
                st, u_enter = ENTER, i
            if u_dir == -1 and h[i] > u_retr:
                st, u_enter = ENTER, i
        if st == ENTER and i >= u_enter + entry_wait:
            st, u_entry_bar, ep = ENTRY, i, c[i]
            if u_dir == 1:
                u_etype = 1
                ev["buy"][i] = True
                if tpsl_method == "Fixed":
                    sl, tp = ep * (1 - sl_percent / 100.0), ep * (1 + tp_percent / 100.0)
                elif tpsl_method == "Dynamic":
                    sl = ep - atr_u[i] * sl_mult
                    tp = ep + abs(ep - sl) * dynamic_rr
                else:
                    sl = lo_t[i] - atr_u[i] * unicorn_sl_offset
                    tp = ep + abs(ep - sl) * unicorn_rr
            else:
                u_etype = -1
                ev["sell"][i] = True
                if tpsl_method == "Fixed":
                    sl, tp = ep * (1 + sl_percent / 100.0), ep * (1 - tp_percent / 100.0)
                elif tpsl_method == "Dynamic":
                    sl = ep + atr_u[i] * sl_mult
                    tp = ep - abs(ep - sl) * dynamic_rr
                else:
                    sl = hi_t[i] + atr_u[i] * unicorn_sl_offset
                    tp = ep - abs(ep - sl) * unicorn_rr
        if st == ENTRY and i > u_entry_bar:
            if tpsl_method == "Fixed":
                if u_etype == 1 and ((h[i] / ep) - 1) * 100 >= tp_percent:
                    ev["tp_tick"][i] = True
                    xp, st = ep * (1 + tp_percent / 100.0), TPX
                if u_etype == -1 and ((l[i] / ep) - 1) * 100 <= -tp_percent:
                    ev["tp_tick"][i] = True
                    xp, st = ep * (1 - tp_percent / 100.0), TPX
                if u_etype == 1 and ((l[i] / ep) - 1) * 100 <= -sl_percent:
                    ev["sl_tick"][i] = True
                    xp, st = ep * (1 - sl_percent / 100.0), SLX
                if u_etype == -1 and ((h[i] / ep) - 1) * 100 >= sl_percent:
                    ev["sl_tick"][i] = True
                    xp, st = ep * (1 + sl_percent / 100.0), SLX
            else:
                if u_etype == 1 and h[i] >= tp:
                    ev["tp_tick"][i] = True
                    xp, st = tp, TPX
                if u_etype == -1 and l[i] <= tp:
                    ev["tp_tick"][i] = True
                    xp, st = tp, TPX
                if u_etype == 1 and l[i] <= sl:
                    ev["sl_tick"][i] = True
                    xp, st = sl, SLX
                if u_etype == -1 and h[i] >= sl:
                    ev["sl_tick"][i] = True
                    xp, st = sl, SLX
        if st == SLX:
            ev["mark_sl_bottom" if u_etype == 1 else "mark_sl_top"][i] = True
            st = DONE
        if st == TPX:
            ev["mark_tp_top" if u_etype == 1 else "mark_tp_bottom"][i] = True
            st = DONE

        state_code[i] = st
        pos_side[i] = u_etype if st == ENTRY else 0
        plan_side[i] = u_dir if st in (RETR, ENTER, ENTRY) else 0
        if u_dir != 0:
            z["fvg_top"][i], z["fvg_bottom"][i] = u_fvg
            z["bb_top"][i], z["bb_bottom"][i] = u_ob
            z["retrace_level"][i] = u_retr
        if u_entry_bar >= 0:
            z["entry_price"][i], z["sl_level"][i], z["tp_level"][i] = ep, sl, tp
        z["exit_price"][i] = xp
    out = dict(ev)
    out.update(pos_side=pos_side, plan_side=plan_side, state_code=state_code, fvg_active_n=fvg_n)
    out.update(z)
    return out
