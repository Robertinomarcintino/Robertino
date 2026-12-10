# -*- coding: utf-8 -*-
"""Position kernel of the exact-indicator track (PLAN section 11, mechanics M1 to M7, M10). Numba, one pass over the bars of one unit.

Price conventions are those of research/p3_videoset/kernel.py (and sim/outcomes.py for the stress slippage): bars are bid prices; a long fills at open + spread of the entry bar (the ask) and exits
at bid prices; a short fills at the bid open and its stop / target / exit prices are asks (price + spread of the bar). Inside a bar the stop is checked before the target; a bar that opens beyond
the stop exits at its open (gap) at the bar's open price, otherwise at the stop price; a target fills at the target price (a favourable gap is not credited). Stress slippage ``slip[k]`` (price units)
worsens every fill, entry and exit, stops included, by the value of the bar of the fill (sim/outcomes.py). Commission is charged by the caller (in R: comm / dist).

Order inside the loop, bar k (fill_at "next_open", the lead's M1; fill_at "signal_close", the owner's definition C10, fills every event at the CLOSE of its bar, see run()):
  1. open of bar k: a position with an exit scheduled for k exits at the open (opposite event or own exit event of bar k-1).
  2. a pending entry (signal bar k-1) is taken at the open of bar k if the checks pass (bad ATR, entry-hour spread test, own stop / target level missing or on the wrong side are skipped and counted).
  3. the open position is evaluated inside bar k: gap through the stop, stop, target, bar limit (close of bar ie + max_bars - 1); then an own trailing level is re-read (effective from bar k + 1).
  4. events at the close of bar k: flat -> the event becomes the pending entry; in position -> a same-direction entry event is ignored (counted), an opposite entry event schedules the exit for the open
     of bar k + 1 and, if the unit trades that side, is the pending entry at that same open; an own exit event of the side schedules the exit. If a long and a short event fall on one bar both are ignored
     (counted as a conflict).
A position still open when the data end is not recorded (counted as incomplete). The entry decision at the close of bar k sees the state AFTER bar k (a position stopped inside bar k is flat).
"""
from __future__ import annotations

import numba as nb
import numpy as np

# exit reason codes (the numbers of research/p3_videoset/defs.py where they exist)
R_STOP, R_GAP, R_TIME, R_TRAIL, R_XC, R_TARGET, R_OWN, R_XCC, R_OWNC, R_STRUCT = 1, 2, 4, 5, 6, 8, 9, 10, 11, 12
REASONS = {R_STOP: "stop", R_GAP: "gap_stop", R_TIME: "bar_limit", R_TRAIL: "trailing_stop", R_XC: "opposite_signal_at_open", R_TARGET: "target", R_OWN: "own_exit_at_open",
           R_XCC: "opposite_signal_at_close", R_OWNC: "own_exit_at_close", R_STRUCT: "structure_exit_at_close"}

# stop / target modes
STOP_ATR, STOP_OWN_FIXED, STOP_OWN_TRAILING, STOP_BREAKEVEN, STOP_TRAIL_BAND = 0, 1, 2, 3, 4
TGT_NONE, TGT_OWN_FIXED, TGT_R_MULTIPLE = 0, 1, 2
STOP_MODES = {"atr": STOP_ATR, "own_fixed": STOP_OWN_FIXED, "own_trailing": STOP_OWN_TRAILING, "breakeven": STOP_BREAKEVEN, "trail_band": STOP_TRAIL_BAND}
PB_MODES = {"none": 0, "close_back": 1, "touch": 2}
TARGET_MODES = {"none": TGT_NONE, "own_fixed": TGT_OWN_FIXED, "r_multiple": TGT_R_MULTIPLE}

# counters of what the engine does not trade (nothing is dropped silently)
SK_IGNORED_SAME, SK_NO_ENTRY_BAR, SK_BAD_ATR, SK_SPREAD, SK_STOP_MISSING, SK_STOP_WRONG, SK_TGT_MISSING, SK_TGT_WRONG, SK_CONFLICT, SK_SIDE_OFF, SK_OPP_IGNORED, SK_INCOMPLETE, SK_REVERSALS = range(13)
SK_PB_STARTED, SK_PB_MISSED, SK_PB_CANCELLED, SK_PB_RESTARTED, SK_PB_OPEN_END = range(13, 18)           # Part P (pullback entry); written to the counts only when the unit has a pullback entry
SKIP_NAMES = {SK_IGNORED_SAME: "ignored_same_direction_in_position", SK_NO_ENTRY_BAR: "no_entry_bar_signal_on_last_bar", SK_BAD_ATR: "atr_undefined", SK_SPREAD: "entry_hour_fails_spread_test",
              SK_STOP_MISSING: "own_stop_level_missing", SK_STOP_WRONG: "own_stop_level_wrong_side", SK_TGT_MISSING: "own_target_level_missing", SK_TGT_WRONG: "own_target_level_wrong_side",
              SK_CONFLICT: "long_and_short_event_on_one_bar", SK_SIDE_OFF: "side_not_traded", SK_OPP_IGNORED: "opposite_event_ignored_in_position", SK_INCOMPLETE: "incomplete_open_at_data_end",
              SK_REVERSALS: "reversal_entries_taken_at_exit_open", SK_PB_STARTED: "pullback_waits_started", SK_PB_MISSED: "pullback_missed", SK_PB_CANCELLED: "pullback_cancelled",
              SK_PB_RESTARTED: "pullback_restarted", SK_PB_OPEN_END: "pullback_wait_open_at_data_end"}
N_SK = 18
N_SK_BASE = 13                                   # counters every run reports; the pullback counters are added when the entry mode is a pullback


@nb.njit(cache=True)
def _atr_like(stop_mode):
    """Stop modes whose first stop is ATR x mult of the signal bar (the others read an own level)."""
    return stop_mode == STOP_ATR or stop_mode == STOP_BREAKEVEN or stop_mode == STOP_TRAIL_BAND


@nb.njit(cache=True)
def _band_stop(pos, lv, cl, stop):
    """E3: the line's value at the close of a bar becomes the stop for the later bars when it is defined, on the protective side of that close (long: below it, short: above it) and better than the
    current stop (long: higher, short: lower); otherwise the stop stays. Never moved back."""
    if np.isfinite(lv):
        if pos > 0:
            if lv < cl and lv > stop:
                return lv
        elif lv > cl and lv < stop:
            return lv
    return stop


@nb.njit(cache=True)
def _entry(d, i, f, okv, a, stop_mode, stop_mult, sl_l, sl_s, tgt_mode, tg_l, tg_s, tgt_r, skips):
    """Checks and stop / target of an entry of side d on signal bar i filled at price f. okv = the entry-hour spread test at the fill time. Returns (good, stop distance, stop price, target price)."""
    if _atr_like(stop_mode):
        if not (a > 0.0) or not np.isfinite(a):
            skips[SK_BAD_ATR] += 1
            return False, 0.0, 0.0, np.nan
    if not okv:
        skips[SK_SPREAD] += 1
        return False, 0.0, 0.0, np.nan
    if _atr_like(stop_mode):
        sdist = stop_mult * a
        sstop = f - d * sdist
    else:
        lv = sl_l[i] if d > 0 else sl_s[i]
        if not np.isfinite(lv):
            skips[SK_STOP_MISSING] += 1
            return False, 0.0, 0.0, np.nan
        sdist = d * (f - lv)
        if not (sdist > 0.0):
            skips[SK_STOP_WRONG] += 1
            return False, 0.0, 0.0, np.nan
        sstop = lv
    tg = np.nan
    if tgt_mode == TGT_R_MULTIPLE:
        tg = f + d * tgt_r * sdist
    elif tgt_mode == TGT_OWN_FIXED:
        tv = tg_l[i] if d > 0 else tg_s[i]
        if not np.isfinite(tv):
            skips[SK_TGT_MISSING] += 1
            return False, 0.0, 0.0, np.nan
        elif not (d * (tv - f) > 0.0):
            skips[SK_TGT_WRONG] += 1
            return False, 0.0, 0.0, np.nan
        else:
            tg = tv
    return True, sdist, sstop, tg


@nb.njit(cache=True)
def _run(o, h, l, c, sp, slip, ok, fc, sp_c, slip_c, ok_c, atr, ev_l, ev_s, xo_l, xo_s, allow_l, allow_s, opp_exits, stop_mode, stop_mult, sl_l, sl_s, trail_as_is, tgt_mode, tg_l, tg_s, trig_r, tgt_r,
         lock_r, max_bars, hold, use_hold, xq_l, xq_s, pb_mode, pb_f, pb_w, t_sig, t_side, t_ie, t_ix, t_fill, t_dist, t_exit, t_reason, t_mae, t_mfe, skips):
    n = len(o)
    pos = 0
    fill = 0.0
    stop = 0.0
    dist = 0.0
    tgt = np.nan
    kind = R_STOP
    moved = False
    ie = -1
    sig = -1
    xe = -1
    xr = 0
    mae = 0.0
    mfe = 0.0
    pend = 0
    nt = 0
    mb = max_bars
    wd = 0                       # Part P: side of the pullback wait (0 = none), its signal bar, level and whether the level was touched since
    ws = -1
    wL = np.nan
    wt = False
    for k in range(n):
        if pos == 0 and pend == 0 and wd == 0 and not ev_l[k] and not ev_s[k]:      # flat, nothing pending, no event at this close: nothing in the loop body can act on this bar (speed only)
            continue
        reversal_now = False
        # 1. exit scheduled at this open (next_open mode only)
        if pos != 0 and xe == k:
            if pos > 0:
                px = o[k] - slip[k]
            else:
                px = o[k] + sp[k] + slip[k]
            t_sig[nt] = sig
            t_side[nt] = pos
            t_ie[nt] = ie
            t_ix[nt] = k
            t_fill[nt] = fill
            t_dist[nt] = dist
            t_exit[nt] = px
            t_reason[nt] = xr
            t_mae[nt] = mae
            t_mfe[nt] = mfe
            nt += 1
            pos = 0
            xe = -1
            reversal_now = True
        # 2. pending entry (signal bar k - 1) at this open (next_open mode only)
        if pend != 0:
            d = pend
            i = k - 1
            pend = 0
            if d > 0:
                f = o[k] + sp[k] + slip[k]
            else:
                f = o[k] - slip[k]
            good, sdist, sstop, tg = _entry(d, i, f, ok[k], atr[i], stop_mode, stop_mult, sl_l, sl_s, tgt_mode, tg_l, tg_s, tgt_r, skips)
            if good:
                pos = d
                fill = f
                dist = sdist
                stop = sstop
                tgt = tg
                kind = R_STOP
                moved = False
                ie = k
                sig = i
                mb = hold[i] if use_hold else max_bars
                xe = -1
                xr = 0
                mae = 0.0
                mfe = 0.0
                if reversal_now:
                    skips[SK_REVERSALS] += 1
        # 3. the open position inside bar k
        if pos != 0:
            done = False
            px = 0.0
            rs = 0
            if pos > 0:
                if fill - l[k] > mae:
                    mae = fill - l[k]
                if o[k] <= stop:
                    px = o[k] - slip[k]
                    rs = R_GAP
                    done = True
                elif l[k] <= stop:
                    px = stop - slip[k]
                    rs = kind
                    done = True
                else:
                    if h[k] - fill > mfe:
                        mfe = h[k] - fill
                    if tgt_mode != TGT_NONE and h[k] >= tgt:
                        px = tgt - slip[k]
                        rs = R_TARGET
                        done = True
                    elif mb > 0 and k == ie + (mb if fc else mb - 1):
                        px = c[k] - slip[k]
                        rs = R_TIME
                        done = True
            else:
                if h[k] + sp[k] - fill > mae:
                    mae = h[k] + sp[k] - fill
                if o[k] + sp[k] >= stop:
                    px = o[k] + sp[k] + slip[k]
                    rs = R_GAP
                    done = True
                elif h[k] + sp[k] >= stop:
                    px = stop + slip[k]
                    rs = kind
                    done = True
                else:
                    if fill - (l[k] + sp[k]) > mfe:
                        mfe = fill - (l[k] + sp[k])
                    if tgt_mode != TGT_NONE and l[k] + sp[k] <= tgt:
                        px = tgt + slip[k]
                        rs = R_TARGET
                        done = True
                    elif mb > 0 and k == ie + (mb if fc else mb - 1):
                        px = c[k] + sp[k] + slip[k]
                        rs = R_TIME
                        done = True
            if done:
                t_sig[nt] = sig
                t_side[nt] = pos
                t_ie[nt] = ie
                t_ix[nt] = k
                t_fill[nt] = fill
                t_dist[nt] = dist
                t_exit[nt] = px
                t_reason[nt] = rs
                t_mae[nt] = mae
                t_mfe[nt] = mfe
                nt += 1
                pos = 0
                xe = -1
            elif stop_mode == STOP_BREAKEVEN:
                # E2: once the bar's high (long) / low (short) has reached fill +/- trigger_r x R the stop is the fill price FROM THE NEXT BAR on (this bar kept the first stop);
                # DEV-2: with lock_r > 0 the new stop is fill +/- lock_r x R instead of the fill (a locked profit; lock_r = 0 is the fill, unchanged)
                if not moved:
                    if (pos > 0 and h[k] >= fill + trig_r * dist) or (pos < 0 and l[k] <= fill - trig_r * dist):
                        moved = True
                        stop = fill + lock_r * dist if pos > 0 else fill - lock_r * dist
                        kind = R_TRAIL
            elif stop_mode == STOP_TRAIL_BAND:
                ns = _band_stop(pos, sl_l[k] if pos > 0 else sl_s[k], c[k], stop)
                if ns != stop:
                    stop = ns
                    kind = R_TRAIL
            elif stop_mode == STOP_OWN_TRAILING:
                lv = sl_l[k] if pos > 0 else sl_s[k]
                if np.isfinite(lv):
                    if trail_as_is:
                        if lv != stop:
                            stop = lv
                            kind = R_TRAIL
                    elif pos > 0 and lv > stop:
                        stop = lv
                        kind = R_TRAIL
                    elif pos < 0 and lv < stop:
                        stop = lv
                        kind = R_TRAIL
        # 3b. pullback wait (Part P, signal_close only): touch of the level inside bar k. Trigger "touch" (pb_mode 2) fills at the level, or at the open when the bar opens beyond it. LEAD'S values (round five):
        #     the stop distance (ATR) and any own stop / target level are read at bar k - 1, the last bar closed before the fill (no look-ahead); the stop IS tested on bar k itself (the stop lies beyond the level
        #     and the price passed the level first, a gap fill included): a long is stopped when the bid low of k reaches it, a short when the ask high does, exit at the stop price. Targets, break-even and
        #     trailing lines are NOT tested on bar k (their order against the fill is unknown). Trigger "close_back" (pb_mode 1) only remembers the touch; the entry is decided at the close (step 4).
        if wd != 0 and pos == 0:
            if wd > 0:
                tch = l[k] <= wL
            else:
                tch = h[k] + sp[k] >= wL
            if tch:
                wt = True
                if pb_mode == 2 and k == n - 1:                              # R5 (round six): no pullback entry on the last candle of the data, counted as in the default mode
                    skips[SK_NO_ENTRY_BAR] += 1
                    wd = 0
                elif pb_mode == 2:
                    d = wd
                    if d > 0:
                        if o[k] <= wL:
                            f = o[k] + sp[k] + slip[k]
                        else:
                            f = wL + sp[k] + slip[k]
                    else:
                        if o[k] + sp[k] >= wL:
                            f = o[k] - slip[k]
                        else:
                            f = wL - slip[k]
                    good, sdist, sstop, tg = _entry(d, k - 1, f, ok[k], atr[k - 1], stop_mode, stop_mult, sl_l, sl_s, tgt_mode, tg_l, tg_s, tgt_r, skips)
                    if good:
                        pos = d
                        fill = f
                        dist = sdist
                        stop = sstop
                        tgt = tg
                        kind = R_STOP
                        moved = False
                        ie = k
                        sig = ws
                        mb = max_bars
                        xe = -1
                        xr = 0
                        mae = 0.0
                        mfe = 0.0
                        wd = 0
                        if (pos > 0 and l[k] <= stop) or (pos < 0 and h[k] + sp[k] >= stop):          # the stop acts on the entry bar itself
                            t_sig[nt] = sig
                            t_side[nt] = pos
                            t_ie[nt] = k
                            t_ix[nt] = k
                            t_fill[nt] = fill
                            t_dist[nt] = dist
                            t_exit[nt] = (stop - slip[k]) if pos > 0 else (stop + slip[k])
                            t_reason[nt] = R_STOP
                            t_mae[nt] = dist
                            t_mfe[nt] = 0.0
                            nt += 1
                            pos = 0
                        elif stop_mode == STOP_TRAIL_BAND:                  # the line of bar k is read at its close, effective from bar k + 1
                            ns = _band_stop(pos, sl_l[k] if pos > 0 else sl_s[k], c[k], stop)
                            if ns != stop:
                                stop = ns
                                kind = R_TRAIL
        # 4. events at the close of bar k
        el = ev_l[k]
        es = ev_s[k]
        if el and es:
            skips[SK_CONFLICT] += 1
            el = False
            es = False
        if fc:
            # signal_close: everything an event triggers happens at this close (C10)
            d_new = 0
            if pb_mode > 0 and wd != 0 and pos == 0 and k > ws:        # R4 (round six, the lead's rule): the wait is cancelled by every event that would close a trade of the waiting side at this close if it were open: the indicator's
                if (wd > 0 and (xo_l[k] or xq_l[k])) or (wd < 0 and (xo_s[k] or xq_s[k])):       # own exit mark (state exits and the opposite mark of B in a pair are own exits), the structure exit; the opposite entry mark follows below
                    skips[SK_PB_CANCELLED] += 1
                    wd = 0
            if pos == 0:
                if el or es:
                    d = 1 if el else -1
                    if pb_mode > 0 and wd != 0 and d != wd:                 # Part P: a mark of the other side cancels the wait
                        skips[SK_PB_CANCELLED] += 1
                        wd = 0
                    if (d > 0 and not allow_l) or (d < 0 and not allow_s):
                        skips[SK_SIDE_OFF] += 1
                    elif k == n - 1:
                        skips[SK_NO_ENTRY_BAR] += 1
                    else:
                        d_new = d
            else:
                close_it = False
                rs_c = 0
                if (el and pos > 0) or (es and pos < 0):
                    skips[SK_IGNORED_SAME] += 1
                elif el or es:
                    d = 1 if el else -1
                    if opp_exits:
                        close_it = True
                        rs_c = R_XCC
                        if (d > 0 and allow_l) or (d < 0 and allow_s):
                            if k == n - 1:
                                skips[SK_NO_ENTRY_BAR] += 1
                            else:
                                d_new = d
                        else:
                            skips[SK_SIDE_OFF] += 1
                    else:
                        skips[SK_OPP_IGNORED] += 1
                if (not close_it) and ((pos > 0 and xo_l[k]) or (pos < 0 and xo_s[k])):
                    close_it = True
                    rs_c = R_OWNC
                if (not close_it) and ((pos > 0 and xq_l[k]) or (pos < 0 and xq_s[k])):         # Part S: structure exit at the close (after the stop inside the bar)
                    close_it = True
                    rs_c = R_STRUCT
                if close_it:
                    if pos > 0:
                        px = c[k] - slip_c[k]
                    else:
                        px = c[k] + sp_c[k] + slip_c[k]
                    t_sig[nt] = sig
                    t_side[nt] = pos
                    t_ie[nt] = ie
                    t_ix[nt] = k
                    t_fill[nt] = fill
                    t_dist[nt] = dist
                    t_exit[nt] = px
                    t_reason[nt] = rs_c
                    t_mae[nt] = mae
                    t_mfe[nt] = mfe
                    nt += 1
                    pos = 0
                    reversal_now = d_new != 0 and pb_mode == 0
            d_fill = 0
            if pb_mode == 0:
                d_fill = d_new
            else:
                if d_new != 0:                                              # Part P: the mark starts a wait (a reversal from an open trade too); a new mark of the same side restarts it
                    if wd != 0:
                        skips[SK_PB_RESTARTED] += 1
                    skips[SK_PB_STARTED] += 1
                    wd = d_new
                    ws = k
                    wt = False
                    rng = h[k] - l[k]
                    if wd > 0:
                        wL = h[k] - pb_f * rng
                    else:
                        wL = l[k] + pb_f * rng
                if pb_mode == 1 and wd != 0 and pos == 0 and ws < k and wt:       # trigger close_back: touched since the signal and the close is back on the right side of the level (LEAD'S rule: the marks of this close were handled above, so a restart or a cancel leaves no entry from the old wait)
                    if (wd > 0 and c[k] > wL) or (wd < 0 and c[k] < wL):
                        if k == n - 1:                                      # R5: no pullback entry on the last candle of the data
                            skips[SK_NO_ENTRY_BAR] += 1
                            wd = 0
                        else:
                            d_fill = wd
            if d_fill != 0:
                d = d_fill
                if d > 0:
                    f = c[k] + sp_c[k] + slip_c[k]
                else:
                    f = c[k] - slip_c[k]
                good, sdist, sstop, tg = _entry(d, k, f, ok_c[k], atr[k], stop_mode, stop_mult, sl_l, sl_s, tgt_mode, tg_l, tg_s, tgt_r, skips)
                if good:
                    pos = d
                    fill = f
                    dist = sdist
                    stop = sstop
                    tgt = tg
                    kind = R_STOP
                    moved = False
                    ie = k
                    sig = ws if pb_mode > 0 else k
                    mb = hold[k] if use_hold else max_bars
                    if stop_mode == STOP_TRAIL_BAND:                    # E3: the line of the fill bar itself is read at its close, the fill
                        ns = _band_stop(pos, sl_l[k] if pos > 0 else sl_s[k], c[k], stop)
                        if ns != stop:
                            stop = ns
                            kind = R_TRAIL
                    xe = -1
                    xr = 0
                    mae = 0.0
                    mfe = 0.0
                    if reversal_now:
                        skips[SK_REVERSALS] += 1
                    wd = 0
        elif pos == 0:
            if el or es:
                d = 1 if el else -1
                if (d > 0 and not allow_l) or (d < 0 and not allow_s):
                    skips[SK_SIDE_OFF] += 1
                elif k == n - 1:
                    skips[SK_NO_ENTRY_BAR] += 1
                else:
                    pend = d
        else:
            if (el and pos > 0) or (es and pos < 0):
                skips[SK_IGNORED_SAME] += 1
            elif el or es:
                d = 1 if el else -1
                if opp_exits:
                    if xe < 0:
                        xe = k + 1
                        xr = R_XC
                    if (d > 0 and allow_l) or (d < 0 and allow_s):
                        if k == n - 1:
                            skips[SK_NO_ENTRY_BAR] += 1
                        else:
                            pend = d
                    else:
                        skips[SK_SIDE_OFF] += 1
                else:
                    skips[SK_OPP_IGNORED] += 1
            if (pos > 0 and xo_l[k]) or (pos < 0 and xo_s[k]):
                if xe < 0:
                    xe = k + 1
                    xr = R_OWN
        if wd != 0 and k >= ws + pb_w:                                       # Part P: the window ws + 1 .. ws + W is over without an entry
            skips[SK_PB_MISSED] += 1
            wd = 0
    if wd != 0:
        skips[SK_PB_OPEN_END] += 1
    if pos != 0:
        skips[SK_INCOMPLETE] += 1
    return nt


def run(o, h, l, c, sp, ok, atr, long_ev, short_ev, exit_long, exit_short, *, slip=None, comm=0.0, allow_long=True, allow_short=True, opposite_exits=True, stop_mode="atr", stop_mult=1.5,
        stop_long=None, stop_short=None, trail_as_is=False, target_mode="none", target_long=None, target_short=None, trigger_r=1.0, target_r=0.0, max_bars=0, hold=None, use_hold=False, fill_at="next_open", sp_close=None, ok_close=None,
        slip_close=None, lock_r=0.0, xq_long=None, xq_short=None, pb_mode="none", pb_level=0.5, pb_wait=5) -> dict:
    """One unit through the kernel. All per-bar arrays have the length of o. exit_long / exit_short: own exit events that close a long / a short at the open of the next bar. ``slip``: per-bar stress
    slippage in price units (None = base case). Returns the trade arrays (taken trades in exit order, which is also entry order: one position at a time), the skip counters by name and the R columns.
    r = side * (exit - fill) / dist - comm / dist. mae_r / mfe_r >= 0 in R.

    fill_at "next_open" (the lead's M1): an event at the close of bar i is filled at the open of bar i + 1 (an exit event at the open of the next bar). fill_at "signal_close" (the owner's definition,
    C10): an event is filled AT THE CLOSE of bar i (long at close + spread, short at the bid close), a reversal opens at that same close, own / state exits and opposite events close at the close of
    their bar; the first bar on which the stop, the target or a gap can act is bar i + 1. sp_close / ok_close / slip_close: spread, entry-hour test and stress slippage evaluated at the TIME of that close
    (per bar i); when not given they are the values of bar i + 1 (the bar that opens at that time; the last bar takes its own values, it never gets an entry). In this mode a trade's ``ie`` is the signal
    bar (the bar whose close is the fill) and ``ix`` the bar of the exit; max_bars counts bars after the fill bar."""
    n = len(o)
    f64 = lambda x: np.ascontiguousarray(x, dtype=np.float64)       # noqa: E731
    b8 = lambda x: np.ascontiguousarray(x, dtype=np.bool_)          # noqa: E731
    nanv = np.full(n, np.nan)
    slipv = np.zeros(n) if slip is None else f64(slip)
    cap = n + 1
    t_sig = np.full(cap, -1, np.int64)
    t_side = np.zeros(cap, np.int64)
    t_ie = np.full(cap, -1, np.int64)
    t_ix = np.full(cap, -1, np.int64)
    t_fill, t_dist, t_exit, t_mae, t_mfe = (np.full(cap, np.nan) for _ in range(5))
    t_reason = np.zeros(cap, np.int64)
    skips = np.zeros(N_SK, np.int64)
    if fill_at not in ("next_open", "signal_close"):
        raise ValueError("fill_at must be next_open or signal_close, got %r" % (fill_at,))
    fc = fill_at == "signal_close"
    if pb_mode not in PB_MODES:
        raise ValueError("pb_mode must be one of %s, got %r" % (sorted(PB_MODES), pb_mode))
    if PB_MODES[pb_mode] > 0 and not fc:
        raise ValueError("a pullback entry needs fill_at signal_close")

    def _shift(x, dt):
        x = np.ascontiguousarray(x, dtype=dt)
        return np.concatenate([x[1:], x[-1:]]) if len(x) else x
    spc = f64(sp_close) if sp_close is not None else _shift(sp, np.float64)
    okc = b8(ok_close) if ok_close is not None else _shift(ok, np.bool_)
    slc = f64(slip_close) if slip_close is not None else _shift(slipv, np.float64)
    nt = _run(f64(o), f64(h), f64(l), f64(c), f64(sp), slipv, b8(ok), bool(fc), spc, slc, okc, f64(atr), b8(long_ev), b8(short_ev), b8(exit_long), b8(exit_short), bool(allow_long), bool(allow_short),
              bool(opposite_exits), int(STOP_MODES[stop_mode]), float(stop_mult), f64(nanv if stop_long is None else stop_long), f64(nanv if stop_short is None else stop_short), bool(trail_as_is),
              int(TARGET_MODES[target_mode]), f64(nanv if target_long is None else target_long), f64(nanv if target_short is None else target_short), float(trigger_r), float(target_r), float(lock_r), int(max_bars), np.zeros(n, np.int64) if hold is None else np.ascontiguousarray(hold, np.int64), bool(use_hold),
              b8(np.zeros(n, bool) if xq_long is None else xq_long), b8(np.zeros(n, bool) if xq_short is None else xq_short), int(PB_MODES[pb_mode]), float(pb_level), int(pb_wait),
              t_sig, t_side, t_ie, t_ix, t_fill, t_dist, t_exit, t_reason, t_mae, t_mfe, skips)
    s = slice(0, nt)
    side, fill, dist = t_side[s].astype(np.int8), t_fill[s], t_dist[s]
    r = side * (t_exit[s] - fill) / dist - float(comm) / dist
    rsn = t_reason[s]
    if fc:
        held = (t_ix[s] - t_ie[s]) - np.where(rsn == R_GAP, 1, 0)             # bars lived after the fill bar (a gap at the open of bar ix lived through bars ie + 1 .. ix - 1)
    else:
        held = (t_ix[s] - t_ie[s]) + np.where((rsn == R_XC) | (rsn == R_OWN) | (rsn == R_GAP), 0, 1)      # bars the position lived through (as research/p3_videoset/kernel.run: an exit at an open or a gap counts no bar for the exit bar)
    return {"sig_i": t_sig[s], "side": side, "ie": t_ie[s], "ix": t_ix[s], "fill": fill, "dist": dist, "exit_px": t_exit[s], "reason": t_reason[s].astype(np.int8), "r": r,
            "mae_r": t_mae[s] / dist, "mfe_r": t_mfe[s] / dist, "held": held, "skips": {SKIP_NAMES[i]: int(skips[i]) for i in range(N_SK if PB_MODES[pb_mode] > 0 else N_SK_BASE)}}
