# -*- coding: utf-8 -*-
"""s3ax (addendum 15): the "ICT Unicorn" setup as the free indicator codes it, definition UN-1, all inputs at the defaults. Pure functions on arrays, no data access.

Written from research_notes/edge_first/ICT_three_setups_rules.md (Setup 3) and checked against the indicator's source by reading (script id PUB;cbda48fef60248c29f075c095ab23081, version 3.0).
Where the rules file and the source differ, this code follows the SOURCE (see findings.md, "Differences between the rules file and the source").
All logic runs on closed bars; the arrays are the bid bars, index = bar number (Pine bar_index).  Pine semantics used:
  ta.atr(n)       Wilder RMA of the true range, first value (bar n-1) = mean of the first n true ranges, first true range = high - low; undefined (nan) before
  ta.highest(n)   highest high of the n most recent bars, the current bar included, nan before bar n-1
  x[k]            k bars back; a comparison with nan is false (as na in Pine)
Zones are dated at the bar on which they become known (OB: the breaking close; breaker: the bar of the body close beyond the zone; FVG: its third bar).
"""
from __future__ import annotations

import numba as nb
import numpy as np

# ------------------------------------------------------------------------------------------ UN-1 constants (defaults of the indicator)
SWING = 10            # swingLength
ATR_LEN = 10          # atrLen (order block cap and FVG filter)
OB_MULT = 3.5         # maxATRMult
FVG_SENS = 1.5        # "Normal"
MAX_OB = 40           # maxOrderBlocks (per side list)
USE_OB = 20           # bullishOrderBlocks / bearishOrderBlocks, "High" zone count: newest 20 of each list are looked at
MAX_FVG = 20          # showLastXFVGs
DEL_AFTER = 200       # deleteUntouchedAfterXBars
SL_LEN = 100          # unicornTPSLLength
ATR_SL = 50           # atrLenUnicorn
SL_OFF = 4.75         # dbgUnicornSLOffset
RR = 0.57             # UnicornRR
ENTRY_WAIT = 1        # entryWaitBars

# event kinds of the optional log
EV_SWING_HIGH, EV_SWING_LOW, EV_OB_NEW, EV_OB_TOO_BIG, EV_BREAKER, EV_BREAKER_GONE, EV_FVG_NEW, EV_FVG_ENDED, EV_FVG_STALE, EV_FVG_POPPED, EV_MATCH, EV_ENTRY, EV_EXIT, EV_SKIP = range(1, 15)
# exit reasons
X_OPEN, X_STOP, X_GAP_STOP, X_TARGET, X_GAP_TARGET = 0, 1, 2, 3, 4
NAN = float("nan")


# ------------------------------------------------------------------------------------------ Pine series helpers
@nb.njit(cache=True)
def atr_wilder(h, l, c, n):
    """ta.atr(n): RMA of the true range. nan before bar n-1; value at n-1 = mean of the first n true ranges."""
    m = len(c)
    out = np.full(m, np.nan)
    tr = np.empty(m)
    for i in range(m):
        if i == 0:
            tr[i] = h[i] - l[i]
        else:
            tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    if m < n:
        return out
    s = 0.0
    for i in range(n):
        s += tr[i]
    out[n - 1] = s / n
    for i in range(n, m):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


@nb.njit(cache=True)
def highest(x, n):
    """ta.highest(n): max of x over the n most recent bars (current included); nan before bar n-1."""
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        v = x[i]
        for k in range(1, n):
            if x[i - k] > v:
                v = x[i - k]
        out[i] = v
    return out


@nb.njit(cache=True)
def lowest(x, n):
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n - 1, m):
        v = x[i]
        for k in range(1, n):
            if x[i - k] < v:
                v = x[i - k]
        out[i] = v
    return out


# ------------------------------------------------------------------------------------------ pieces
@nb.njit(cache=True)
def fvg_at(o, h, l, c, i, atr, sens, same_type, no_gap):
    """Fair value gap that completes on bar i (its third bar). Returns (+1 bullish / -1 bearish / 0, max, min) with max/min the gap edges as the source stores them
    (bullish: max = low[0], min = high[2]; bearish: max = low[2], min = high[0]).
    Filters of the source ("Average Range"): bodies sum * sens > atr / 1.5; gap size * sens > atr; Same Type (all three bars bearish (open > close) or all three open <= close);
    no gap (max(|close[2] - open[1]|, |close[1] - open[0]|) <= atr)."""
    if i < 2 or not (atr == atr):
        return 0, NAN, NAN
    b0 = abs(o[i] - c[i])
    b1 = abs(o[i - 1] - c[i - 1])
    b2 = abs(o[i - 2] - c[i - 2])
    ssum = b0 + b1 + b2
    ok_type = True
    if same_type:
        down = o[i] > c[i] and o[i - 1] > c[i - 1] and o[i - 2] > c[i - 2]
        up = o[i] <= c[i] and o[i - 1] <= c[i - 1] and o[i - 2] <= c[i - 2]
        ok_type = down or up
    if not ok_type:
        return 0, NAN, NAN
    cond = ssum * sens > atr / 1.5
    if no_gap:
        co = max(abs(c[i - 2] - o[i - 1]), abs(c[i - 1] - o[i]))
        cond = cond and (co <= atr)
    if not cond:
        return 0, NAN, NAN
    if h[i] < l[i - 2] and c[i - 1] < l[i - 2]:
        size = abs(l[i - 2] - h[i])
        if size * sens > atr:
            return -1, l[i - 2], h[i]
    elif l[i] > h[i - 2] and c[i - 1] > h[i - 2]:
        size = abs(l[i] - h[i - 2])
        if size * sens > atr:
            return 1, l[i], h[i - 2]
    return 0, NAN, NAN


@nb.njit(cache=True)
def zones_overlap(top, bottom, fmax, fmin):
    """doBBFVGTouch price part: strictly positive overlap of the breaker box [bottom, top] and the gap box [fmin, fmax] (overlapThresholdPercentage = 0).
    The time part of the source's box test is positive whenever both zones exist on the bar (end time of every listed FVG is open, the breaker starts at its break bar)."""
    return (min(top, fmax) - max(bottom, fmin)) > 0.0


@nb.njit(cache=True)
def bar_exit(o, h, l, side, stop, tgt):
    """Exit test of one bar after the entry bar (bid bars). Take profit is tested first, then stop; the stop wins when the bar touches both (source: both ifs run, the stop's assignment is last).
    A level that the bar opens beyond fills at the open (gap rule of the programme). Returns (reason, price) with reason 0 = no exit."""
    if side > 0:
        if l <= stop:
            if o <= stop:
                return X_GAP_STOP, o
            return X_STOP, stop
        if h >= tgt:
            if o >= tgt:
                return X_GAP_TARGET, o
            return X_TARGET, tgt
    else:
        if h >= stop:
            if o >= stop:
                return X_GAP_STOP, o
            return X_STOP, stop
        if l <= tgt:
            if o <= tgt:
                return X_GAP_TARGET, o
            return X_TARGET, tgt
    return 0, 0.0


@nb.njit(cache=True)
def scan_exit(o, h, l, side, stop, tgt, i0):
    """First exit from bar i0 on: (index, price, reason); (-1, nan, 0) when the data end first."""
    for j in range(i0, len(o)):
        r, px = bar_exit(o[j], h[j], l[j], side, stop, tgt)
        if r != 0:
            return j, px, r
    return -1, NAN, 0


@nb.njit(cache=True)
def _log(ev, cnt, kind, bar, a, b, c, d):
    k = cnt[0]
    if k < ev.shape[0]:
        ev[k, 0] = kind
        ev[k, 1] = bar
        ev[k, 2] = a
        ev[k, 3] = b
        ev[k, 4] = c
        ev[k, 5] = d
    cnt[0] = k + 1


# ------------------------------------------------------------------------------------------ the state machine
@nb.njit(cache=True)
def _run(o, h, l, c, atr_s, atr_l, hh, ll, up, lo, swing, ob_mult, sens, max_ob, use_ob, max_fvg, del_after, sl_off, rr, wait, same_type, no_gap, ev, cnt):
    n = len(c)
    T = max(n // 2 + 2, 8)
    t_side = np.zeros(T, np.int64)
    t_sig = np.zeros(T, np.int64)
    t_ie = np.zeros(T, np.int64)
    t_ix = np.full(T, -1, np.int64)
    t_entry = np.zeros(T)
    t_stop = np.zeros(T)
    t_tgt = np.zeros(T)
    t_exit = np.full(T, np.nan)
    t_reason = np.zeros(T, np.int64)
    t_fvg_start = np.zeros(T, np.int64)
    t_ob_brk = np.zeros(T, np.int64)
    t_ob_cre = np.zeros(T, np.int64)
    t_ob_side = np.zeros(T, np.int64)
    nt = 0
    stats = np.zeros(16, np.int64)  # 0 swing highs, 1 swing lows, 2 OB new, 3 OB too big, 4 breakers, 5 breakers removed, 6 FVG new, 7 FVG ended, 8 FVG stale, 9 FVG popped,
    #                               10 matches (pairs, all bars), 11 bars with a match while waiting, 12 entries skipped (stop undefined), 13 open at data end
    M = max_ob + 2
    O_top = np.zeros((2, M))
    O_bot = np.zeros((2, M))
    O_brk = np.full((2, M), -1, np.int64)
    O_cre = np.zeros((2, M), np.int64)
    O_cnt = np.zeros(2, np.int64)
    F = max_fvg + 2
    F_max = np.zeros(F)
    F_min = np.zeros(F)
    F_bull = np.zeros(F, np.int64)
    F_start = np.zeros(F, np.int64)
    F_last = np.zeros(F, np.int64)
    nf = 0
    swing_type = 0
    top_x = -1
    top_y = NAN
    top_cr = True
    bot_x = -1
    bot_y = NAN
    bot_cr = True
    state = 0              # 0 waiting for overlap, 1 enter position (pending), 2 entry taken, 3 exited
    enter_bar = -1
    sdir = 0
    s_fstart = -1
    s_obrk = -1
    s_ocre = -1
    s_oside = -1
    cur = -1
    for i in range(n):
        # ---- 1. swings (findOBSwings): type flips; a swing object is made only on a flip
        prev = swing_type
        if i >= swing:
            if h[i - swing] > up[i]:
                swing_type = 0
            elif l[i - swing] < lo[i]:
                swing_type = 1
            if swing_type == 0 and prev != 0:
                top_x = i - swing
                top_y = h[i - swing]
                top_cr = False
                stats[0] += 1
                _log(ev, cnt, EV_SWING_HIGH, i, top_x, top_y, 0.0, 0.0)
            if swing_type == 1 and prev != 1:
                bot_x = i - swing
                bot_y = l[i - swing]
                bot_cr = False
                stats[1] += 1
                _log(ev, cnt, EV_SWING_LOW, i, bot_x, bot_y, 0.0, 0.0)
        # ---- 2. order blocks and breakers, side 0 = bullish OB (zone under a swing high that price closed above), side 1 = bearish
        for s in range(2):
            k = O_cnt[s] - 1
            while k >= 0:
                if O_brk[s, k] < 0:
                    if s == 0:
                        br = min(o[i], c[i]) < O_bot[s, k]
                    else:
                        br = max(o[i], c[i]) > O_top[s, k]
                    if br:
                        O_brk[s, k] = i
                        stats[4] += 1
                        _log(ev, cnt, EV_BREAKER, i, s, O_top[s, k], O_bot[s, k], O_cre[s, k])
                else:
                    if s == 0:
                        gone = c[i] > O_top[s, k]
                    else:
                        gone = c[i] < O_bot[s, k]
                    if gone:
                        for q in range(k, O_cnt[s] - 1):
                            O_top[s, q] = O_top[s, q + 1]
                            O_bot[s, q] = O_bot[s, q + 1]
                            O_brk[s, q] = O_brk[s, q + 1]
                            O_cre[s, q] = O_cre[s, q + 1]
                        O_cnt[s] -= 1
                        stats[5] += 1
                        _log(ev, cnt, EV_BREAKER_GONE, i, s, 0.0, 0.0, 0.0)
                k -= 1
            create = False
            sx = -1
            if s == 0:
                if top_y == top_y and c[i] > top_y and not top_cr:
                    top_cr = True
                    create = True
                    sx = top_x
            else:
                if bot_y == bot_y and c[i] < bot_y and not bot_cr:
                    bot_cr = True
                    create = True
                    sx = bot_x
            if create:
                if s == 0:
                    btm = l[i - 1]
                    btop = l[i - 1]
                    bloc = i - 1
                    for kk in range(1, i - sx):
                        j = i - kk
                        if l[j] < btm:
                            btm = l[j]
                        if btm == l[j]:
                            btop = h[j]
                            bloc = j
                    z_top = btop
                    z_bot = btm
                else:
                    ttop = h[i - 1]
                    tbtm = h[i - 1]
                    bloc = i - 1
                    for kk in range(1, i - sx):
                        j = i - kk
                        if h[j] > ttop:
                            ttop = h[j]
                        if ttop == h[j]:
                            tbtm = l[j]
                            bloc = j
                    z_top = ttop
                    z_bot = tbtm
                if abs(z_top - z_bot) <= atr_s[i] * ob_mult:
                    for q in range(O_cnt[s], 0, -1):
                        O_top[s, q] = O_top[s, q - 1]
                        O_bot[s, q] = O_bot[s, q - 1]
                        O_brk[s, q] = O_brk[s, q - 1]
                        O_cre[s, q] = O_cre[s, q - 1]
                    O_top[s, 0] = z_top
                    O_bot[s, 0] = z_bot
                    O_brk[s, 0] = -1
                    O_cre[s, 0] = i
                    O_cnt[s] += 1
                    if O_cnt[s] > max_ob:
                        O_cnt[s] = max_ob
                    stats[2] += 1
                    _log(ev, cnt, EV_OB_NEW, i, s, z_top, z_bot, bloc)
                else:
                    stats[3] += 1
                    _log(ev, cnt, EV_OB_TOO_BIG, i, s, z_top, z_bot, bloc)
        # ---- 3. fair value gaps
        d, fmx, fmn = fvg_at(o, h, l, c, i, atr_s[i], sens, same_type, no_gap)
        if d != 0:
            for q in range(nf, 0, -1):
                F_max[q] = F_max[q - 1]
                F_min[q] = F_min[q - 1]
                F_bull[q] = F_bull[q - 1]
                F_start[q] = F_start[q - 1]
                F_last[q] = F_last[q - 1]
            F_max[0] = fmx
            F_min[0] = fmn
            F_bull[0] = 1 if d > 0 else 0
            F_start[0] = i
            F_last[0] = i
            nf += 1
            stats[6] += 1
            _log(ev, cnt, EV_FVG_NEW, i, d, fmx, fmn, 0.0)
            if nf > max_fvg:
                nf = max_fvg
                stats[9] += 1
        k = 0
        while k < nf:
            if F_bull[k] == 1:
                if l[i] <= F_max[k]:
                    F_last[k] = i
                ended = c[i] < F_min[k]
            else:
                if h[i] >= F_min[k]:
                    F_last[k] = i
                ended = c[i] > F_max[k]
            stale = (not ended) and (i - F_last[k]) > del_after
            if ended or stale:
                stats[7 if ended else 8] += 1
                _log(ev, cnt, EV_FVG_ENDED if ended else EV_FVG_STALE, i, F_bull[k], F_start[k], 0.0, 0.0)
                for q in range(k, nf - 1):
                    F_max[q] = F_max[q + 1]
                    F_min[q] = F_min[q + 1]
                    F_bull[q] = F_bull[q + 1]
                    F_start[q] = F_start[q + 1]
                    F_last[q] = F_last[q + 1]
                nf -= 1
            else:
                k += 1
        # ---- 4. the unicorn: a new waiting setup exists once the last one has an exit (bar after the exit bar)
        if state == 3:
            state = 0
        if state == 0:
            found = False
            for fi in range(nf):
                for s in range(2):
                    lim = min(O_cnt[s], use_ob)
                    for k in range(lim):
                        if O_brk[s, k] < 0:
                            continue
                        if (s == 1 and F_bull[fi] == 1) or (s == 0 and F_bull[fi] == 0):
                            if zones_overlap(O_top[s, k], O_bot[s, k], F_max[fi], F_min[fi]) and (F_start[fi] == i or O_brk[s, k] == i):
                                # no break in the source: the LAST match of the loops (FVGs outer, bullish-OB entries then bearish-OB entries inner) wins
                                found = True
                                sdir = 1 if F_bull[fi] == 1 else -1
                                s_fstart = F_start[fi]
                                s_obrk = O_brk[s, k]
                                s_ocre = O_cre[s, k]
                                s_oside = s
                                stats[10] += 1
            if found:
                stats[11] += 1
                state = 1
                enter_bar = i
                _log(ev, cnt, EV_MATCH, i, sdir, s_fstart, s_obrk, s_ocre)
        if state == 1 and i >= enter_bar + wait:
            a50 = atr_l[i]
            if (a50 == a50) and (ll[i] == ll[i]) and (hh[i] == hh[i]):
                px = c[i]
                if sdir > 0:
                    stp = ll[i] - a50 * sl_off
                    tg = px + abs(px - stp) * rr
                else:
                    stp = hh[i] + a50 * sl_off
                    tg = px - abs(px - stp) * rr
                cur = nt
                nt += 1
                t_side[cur] = sdir
                t_sig[cur] = enter_bar
                t_ie[cur] = i
                t_entry[cur] = px
                t_stop[cur] = stp
                t_tgt[cur] = tg
                t_fvg_start[cur] = s_fstart
                t_ob_brk[cur] = s_obrk
                t_ob_cre[cur] = s_ocre
                t_ob_side[cur] = s_oside
                state = 2
                _log(ev, cnt, EV_ENTRY, i, sdir, px, stp, tg)
            else:
                stats[12] += 1
                state = 0
                _log(ev, cnt, EV_SKIP, i, sdir, 0.0, 0.0, 0.0)
        elif state == 2 and i > t_ie[cur]:
            r, px = bar_exit(o[i], h[i], l[i], t_side[cur], t_stop[cur], t_tgt[cur])
            if r != 0:
                t_ix[cur] = i
                t_exit[cur] = px
                t_reason[cur] = r
                state = 3
                _log(ev, cnt, EV_EXIT, i, r, px, 0.0, 0.0)
    if state == 2:
        stats[13] += 1
    return (t_side[:nt], t_sig[:nt], t_ie[:nt], t_ix[:nt], t_entry[:nt], t_stop[:nt], t_tgt[:nt], t_exit[:nt], t_reason[:nt], t_fvg_start[:nt], t_ob_brk[:nt], t_ob_cre[:nt],
            t_ob_side[:nt], stats)


COLS = ("side", "i_sig", "i_entry", "i_exit", "entry", "stop", "target", "exit", "reason", "fvg_start", "ob_break", "ob_created", "ob_side")


def simulate(o, h, l, c, swing=SWING, atr_len=ATR_LEN, ob_mult=OB_MULT, sens=FVG_SENS, max_ob=MAX_OB, use_ob=USE_OB, max_fvg=MAX_FVG, del_after=DEL_AFTER, sl_len=SL_LEN,
             atr_sl=ATR_SL, sl_off=SL_OFF, rr=RR, wait=ENTRY_WAIT, same_type=True, no_gap=True, log_cap=0):
    """The indicator on bid bars. Defaults = UN-1; other values exist for the unit tests on short hand-made arrays only.
    Returns (dict of trade arrays (COLS), stats array, event log (rows kind, bar, a, b, c, d), series dict)."""
    o, h, l, c = (np.ascontiguousarray(x, np.float64) for x in (o, h, l, c))
    atr_s = atr_wilder(h, l, c, atr_len)
    atr_l = atr_wilder(h, l, c, atr_sl)
    hh = highest(h, sl_len)
    ll = lowest(l, sl_len)
    up = highest(h, swing)
    lo = lowest(l, swing)
    ev = np.zeros((log_cap, 6))
    cnt = np.zeros(1, np.int64)
    res = _run(o, h, l, c, atr_s, atr_l, hh, ll, up, lo, swing, ob_mult, sens, max_ob, use_ob, max_fvg, del_after, sl_off, rr, wait, same_type, no_gap, ev, cnt)
    tr = {k: v for k, v in zip(COLS, res[:-1])}
    return tr, res[-1], ev[:min(int(cnt[0]), log_cap)], {"atr_s": atr_s, "atr_l": atr_l, "hh": hh, "ll": ll}
