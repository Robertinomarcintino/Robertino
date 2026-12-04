# -*- coding: utf-8 -*-
"""Reference implementation (pure python, no market data) of the decision logic of Mt5BotCloseVolume.mq5 1.2.0.

Input: arrays of M1 bars (time, open, high, low, close, tick_volume), oldest first, one entry per EXISTING bar
(minutes without ticks have no bar). `time` is the raw server-time epoch in seconds, exactly as the exported
bars and the EA's sessions.tsv use it. Lists or numpy arrays both work.

What is mirrored line by line (function in the EA in brackets):
  * session closes from the trade sessions of a symbol (AddDayCloses / CloseList): `closes_for_day`;
  * the scan of the window: spike rules, baseline, session / window lows and highs (ScanWindow):
    `scan_window`; direction by rule (DirectionFromScan): `direction_from_scan`;
  * entry timing for one close, completed bars only (HandleCloseLogic, EvalFirstSpike, DecideAtWindowEnd,
    ProcessEntry): `decide_for_close`;
  * the stop price (TryEnter): `stop_price`; sizing distance: `sizing_distance`;
  * exit time inside the next session (ExitTimeForSession): `exit_time`;
  * ENTRY_NEXT_OPEN (behaviour of 1.0.0, now through the same scan): `next_open_signal`, `sessions_table`;
  * 1.2.0 default mode (SPIKE_PEAK_BEFORE_CLOSE, DIR_SPIKE_CLUSTER / CANDLE / HELD, ENTRY_AT_SESSION_END,
    STOP_BEHIND_LAST_SWING; ScanSpikePeak, DecideAtSessionEnd, PickSwingLevel): `peak_signal`, `last_swing`.
    Written to the frozen definition of section 3as of library/00_phase3_programme_addendum10.md.

  * 1.3.0 options: stop without buffer (`stop_price(..., atr_uses_buffer=False)`), minimum stop distance in spreads
    (`min_stop_distance`), target in fractions of the day's range (`target_distance`), the risk guard
    (`risk_guard_skips`), and the path of one trade over the following M1 bars with stop, target, the two
    break-even triggers and the gap fill (`trade_path`, mirror of TrackBar / TryBreakEven / the server).

Conventions that must match the EA (MQL5):
  * entry window = [close - window_minutes*60, close - last_entry_minutes*60). A completed bar is evaluated when
    its open time t1 is inside it; the evaluation happens at the first tick of the NEXT existing bar (bt = open
    time of that forming bar, never used for the signal);
  * ENTRY_AFTER_FIRST_SPIKE enters at that first tick only if bt <= close - last_entry_minutes*60 and bt < close;
  * ENTRY_AT_WINDOW_END enters at the first existing bar with open >= close - last_entry_minutes*60 and < close;
    the scan covers the completed bars before it;
  * spike candle direction: sign(close - open); equal gives 0 = no direction (such a spike is counted, but
    cannot decide; the first spike with a direction decides for ENTRY_AFTER_FIRST_SPIKE);
  * history copied by the scan: bars with open time >= window_start - need*480 s (need = baseline bars for
    "mult", lookback bars for "lookback", 0 for "session") and back to the session start when it is known.
"""
from __future__ import annotations

NO_SIGNAL = "no_signal"
SPIKE_RULES = ("mult", "lookback", "session")
DIRECTION_RULES = ("spike_net", "biggest_spike", "window_move")
TIMINGS = ("after_first_spike", "at_window_end", "next_open")
STOP_RULES = ("spike_candle", "window", "session", "atr", "points", "last_swing")
PEAK_DIRECTION_RULES = ("cluster", "candle", "held")
EXIT_RULES = ("after_next_open", "before_next_close", "fixed_time")


def _sgn(x):
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def _median(vals):
    v = sorted(vals)
    n = len(v)
    if n % 2 == 1:
        return float(v[n // 2])
    return (float(v[n // 2 - 1]) + float(v[n // 2])) / 2.0


def find_session_starts(times, break_minutes=45):
    """Indices i >= 1 with times[i] - times[i-1] >= break_minutes*60."""
    brk = int(break_minutes) * 60
    return [i for i in range(1, len(times)) if int(times[i]) - int(times[i - 1]) >= brk]


def dow_of(t):
    """0 = Sunday ... 5 = Friday, 6 = Saturday (1970-01-01 was a Thursday)."""
    return ((int(t) // 86400) + 4) % 7


# --------------------------------------------------------------------------------------------- session closes
def closes_for_day(sessions, day_start, break_minutes=45):
    """Closes of the server day starting at `day_start`, and of the day after it.

    `sessions` maps day of week (0 = Sunday) to a list of (from_seconds, to_seconds) as SymbolInfoSessionTrade
    returns them. Returns a list of (close_time, session_start) in ascending order. Mirrors AddDayCloses and the
    union done by CloseList: the sessions of the day before, of the day and of the day after are merged when
    they are separated by less than the break; the end of a merged session is a close; ends in (00:00, 24:00]
    of the day belong to the day, so a session that ends at 24:00 and goes on at 00:00 has no close at midnight.
    """
    out = []
    for d0 in (int(day_start), int(day_start) + 86400):
        out.extend(_add_day_closes(sessions, d0, break_minutes))
    return out


def _add_day_closes(sessions, day_start, break_minutes):
    brk = int(break_minutes) * 60
    sf, st = [], []
    for off in (-1, 0, 1):
        dow = dow_of(day_start + off * 86400)
        for (fs, te) in sessions.get(dow, [])[:16]:
            fs, te = int(fs), int(te)
            if te == fs:
                continue
            if te < fs:
                te = 86400 if te == 0 else te + 86400
            if len(sf) >= 64:
                break
            sf.append(fs + off * 86400)
            st.append(te + off * 86400)
    if not sf:
        return []
    order = sorted(range(len(sf)), key=lambda k: sf[k])     # stable, like the insertion sort of the EA
    sf = [sf[k] for k in order]
    st = [st[k] for k in order]
    res = []
    cur_s, cur_e = sf[0], st[0]
    n = len(sf)
    for i in range(1, n + 1):
        flush = (i == n) or (sf[i] - cur_e >= brk)
        if not flush:
            if st[i] > cur_e:
                cur_e = st[i]
            continue
        if 0 < cur_e <= 86400:
            res.append((day_start + cur_e, day_start + cur_s))
        if i < n:
            cur_s, cur_e = sf[i], st[i]
    return res


def is_friday_close(close_time):
    """The last close before a weekend: a close on a Friday (a close at 24:00 of a Friday counts as Friday)."""
    return dow_of(int(close_time) - 1) == 5


# --------------------------------------------------------------------------------------------- the scan
def _body_ok(o, h, l, c, min_body_fraction):
    if min_body_fraction <= 0.0:
        return True
    rng = float(h) - float(l)
    if rng <= 0.0:
        return False
    return abs(float(c) - float(o)) >= min_body_fraction * rng


def scan_window(times, opens, highs, lows, closes, vols, ws, last_index, ss=0, spike_rule="lookback",
                baseline_bars=240, spike_mult=3.0, baseline_same_session=True, lookback_bars=60,
                min_body_fraction=0.0, point=1.0):
    """Scan of the bars with open time >= ws (and >= ss when ss > 0) up to bar `last_index` (a COMPLETED bar).

    Returns a dict. ok False = data problem (`why`). Otherwise: n_window_bars, baseline_median, n_spikes,
    max_rel_volume, spike_net_signed_volume, biggest_spike_sign, window_move_points, window_move_sign,
    win_low, win_high, ses_low, ses_high and `cands` = [first with direction, highest volume, highest up,
    highest down], each None or a dict(time, volume, low, high, ref, sign).
    """
    if spike_rule not in SPIKE_RULES:
        raise ValueError("unknown spike_rule %r" % (spike_rule,))
    out = {"ok": True, "why": NO_SIGNAL, "n_window_bars": 0, "baseline_median": 0.0, "n_spikes": 0,
           "max_rel_volume": 0.0, "spike_net_signed_volume": 0, "biggest_spike_sign": 0,
           "window_move_points": 0.0, "window_move_sign": 0, "win_low": 0.0, "win_high": 0.0,
           "ses_low": 0.0, "ses_high": 0.0, "cands": [None, None, None, None]}
    ws = int(ws)
    ss = int(ss)
    need = 0
    if spike_rule == "mult":
        need = int(baseline_bars)
    if spike_rule == "lookback":
        need = int(lookback_bars)
    t_from = ws - need * 480
    if ss > 0 and ss < t_from:
        t_from = ss
    last = int(last_index)
    lo = last
    while lo > 0 and int(times[lo - 1]) >= t_from:
        lo -= 1
    wlo = ws
    if ss > 0 and ss > wlo:
        wlo = ss
    first = None
    for i in range(lo, last + 1):
        if int(times[i]) >= wlo:
            first = i
            break
    if first is None:
        return out
    sidx = first
    if ss > 0:
        sidx = last + 1
        for i in range(lo, last + 1):
            if int(times[i]) >= ss:
                sidx = i
                break
        if sidx > first:
            sidx = first
    out["n_window_bars"] = last - first + 1

    base = 0.0
    if spike_rule == "mult":
        vals = []
        j = first - 1
        while j >= lo and len(vals) < baseline_bars:
            if baseline_same_session and ss > 0 and int(times[j]) < ss:
                break
            vals.append(float(vols[j]))
            j -= 1
        if len(vals) < baseline_bars / 2.0:
            out["ok"] = False
            out["why"] = "skipped_baseline_too_short"
            return out
        base = _median(vals)
        out["baseline_median"] = base
    if point > 0:
        out["window_move_points"] = (float(closes[last]) - float(opens[first])) / point
    out["window_move_sign"] = _sgn(float(closes[last]) - float(opens[first]))

    runmax = 0.0
    have_run = False
    if spike_rule == "session":
        for j in range(sidx, first):
            v = float(vols[j])
            if (not have_run) or v > runmax:
                runmax = v
            have_run = True

    big = {"any": 0, "up": 0, "dn": 0}
    win_low = float(lows[first])
    win_high = float(highs[first])
    cands = out["cands"]
    for k in range(first, last + 1):
        win_low = min(win_low, float(lows[k]))
        win_high = max(win_high, float(highs[k]))
        vol = int(vols[k])
        spike = False
        refv = 0.0
        if spike_rule == "mult":
            refv = base
            if base > 0.0:
                spike = vol >= spike_mult * base
        if spike_rule == "lookback":
            idx_in_copy = k - lo
            if idx_in_copy >= lookback_bars:
                mx = 0.0
                for j in range(k - lookback_bars, k):
                    mx = max(mx, float(vols[j]))
                refv = mx
                spike = float(vol) > mx
        if spike_rule == "session":
            if have_run:
                refv = runmax
                spike = float(vol) > runmax
            if (not have_run) or float(vol) > runmax:
                runmax = float(vol)
            have_run = True
        if refv > 0.0:
            out["max_rel_volume"] = max(out["max_rel_volume"], vol / refv)
        if spike and not _body_ok(opens[k], highs[k], lows[k], closes[k], min_body_fraction):
            spike = False
        if not spike:
            continue
        s = _sgn(float(closes[k]) - float(opens[k]))
        cand = {"time": int(times[k]), "volume": vol, "low": float(lows[k]), "high": float(highs[k]),
                "ref": refv, "sign": s}
        out["n_spikes"] += 1
        out["spike_net_signed_volume"] += vol * s
        if s != 0 and cands[0] is None:
            cands[0] = cand
        if vol > big["any"]:
            big["any"] = vol
            cands[1] = cand
            out["biggest_spike_sign"] = s
        if s > 0 and vol > big["up"]:
            big["up"] = vol
            cands[2] = cand
        if s < 0 and vol > big["dn"]:
            big["dn"] = vol
            cands[3] = cand
    out["win_low"], out["win_high"] = win_low, win_high
    ses_low = float(lows[sidx])
    ses_high = float(highs[sidx])
    for k in range(sidx, last + 1):
        ses_low = min(ses_low, float(lows[k]))
        ses_high = max(ses_high, float(highs[k]))
    out["ses_low"], out["ses_high"] = ses_low, ses_high
    return out


def direction_from_scan(scan, direction_rule="spike_net", min_spikes=1):
    """(direction before `follow`, slot of the deciding spike candle). (0, -1) = no signal."""
    if direction_rule not in DIRECTION_RULES:
        raise ValueError("unknown direction_rule %r" % (direction_rule,))
    if scan["n_spikes"] < min_spikes:
        return 0, -1
    if direction_rule == "spike_net":
        d = _sgn(scan["spike_net_signed_volume"])
    elif direction_rule == "biggest_spike":
        d = scan["biggest_spike_sign"]
    else:
        d = scan["window_move_sign"]
    if d == 0:
        return 0, -1
    slot = 1
    if d > 0 and scan["cands"][2] is not None:
        slot = 2
    if d < 0 and scan["cands"][3] is not None:
        slot = 3
    return d, slot


# --------------------------------------------------------------------------------------------- one close
def decide_for_close(times, opens, highs, lows, closes, vols, close_time, ss=0, window_minutes=15,
                     last_entry_minutes=1, entry_timing="after_first_spike", spike_rule="lookback",
                     direction_rule="spike_net", min_spikes=1, follow=True, allow_long=True, allow_short=True,
                     trade_on_fridays=True, **scan_kw):
    """What the EA does for one session close with ENTRY_AFTER_FIRST_SPIKE or ENTRY_AT_WINDOW_END.

    Only bars up to the last completed bar before the decision are given to the scan; the bar whose first tick
    is the decision moment (the forming bar) is used only for its open time. Returns a dict: action
    ("enter_long", "enter_short", "no_signal", "skipped_<reason>"), direction (after follow), entry_bar_time,
    entry_price (open of that bar, a stand-in for the first tick), slot, cand (deciding spike candle), scan.
    """
    if entry_timing not in ("after_first_spike", "at_window_end"):
        raise ValueError("entry_timing must be after_first_spike or at_window_end, got %r" % (entry_timing,))
    n = len(times)
    close_time = int(close_time)
    ws = close_time - int(window_minutes) * 60
    we = close_time - int(last_entry_minutes) * 60
    res = {"action": NO_SIGNAL, "direction": 0, "direction_raw": 0, "entry_bar_time": None, "entry_price": None,
           "slot": -1, "cand": None, "scan": None}
    if not trade_on_fridays and is_friday_close(close_time):
        res["action"] = "skipped_friday"
        return res
    kw = dict(spike_rule=spike_rule, **scan_kw)

    def _finish(scan, d_raw, slot, entry_index):
        d = d_raw if follow else -d_raw
        res.update(scan=scan, direction_raw=d_raw, direction=d, slot=slot, cand=scan["cands"][slot])
        if d > 0 and not allow_long:
            res["action"] = "skipped_long_not_allowed"
            return res
        if d < 0 and not allow_short:
            res["action"] = "skipped_short_not_allowed"
            return res
        res["action"] = "enter_long" if d > 0 else "enter_short"
        res["entry_bar_time"] = int(times[entry_index])
        res["entry_price"] = float(opens[entry_index])
        return res

    if entry_timing == "after_first_spike":
        for i in range(n - 1):
            t1 = int(times[i])
            if t1 < ws or t1 >= we:
                continue
            bt = int(times[i + 1])
            if bt >= close_time:
                break
            scan = scan_window(times, opens, highs, lows, closes, vols, ws, i, ss, **kw)
            res["scan"] = scan
            if not scan["ok"]:
                res["action"] = scan["why"]
                return res
            c0 = scan["cands"][0]
            if c0 is None:
                continue
            if bt > we:
                res["action"] = "skipped_entry_window_over"
                res["scan"] = scan
                return res
            return _finish(scan, c0["sign"], 0, i + 1)
        return res

    # ENTRY_AT_WINDOW_END
    j = None
    for k in range(n):
        if we <= int(times[k]) < close_time:
            j = k
            break
    if j is None:
        res["action"] = "skipped_no_tick_at_window_end"
        return res
    if j == 0 or int(times[j - 1]) < ws:
        res["action"] = "skipped_no_bars_in_window"
        return res
    scan = scan_window(times, opens, highs, lows, closes, vols, ws, j - 1, ss, **kw)
    res["scan"] = scan
    if not scan["ok"]:
        res["action"] = scan["why"]
        return res
    d_raw, slot = direction_from_scan(scan, direction_rule, min_spikes)
    if d_raw == 0:
        return res
    return _finish(scan, d_raw, slot, j)


# --------------------------------------------------------------------------------------------- stop and size
def _floor_tick(price, tick):
    import math
    return round(math.floor(price / tick + 1e-9) * tick, 10)


def _ceil_tick(price, tick):
    import math
    return round(math.ceil(price / tick - 1e-9) * tick, 10)


def stop_price(stop_rule, direction, entry, scan=None, cand=None, atr=0.0, buffer_points=0,
               buffer_atr_frac=0.0, stop_atr_mult=0.5, stop_points=0, point=1.0, tick=None, bid=None, ask=None,
               stops_level_points=0, swing_level=None, atr_uses_buffer=True):
    """Stop price like TryEnter. `swing_level` = the level found by `last_swing` (rule "last_swing"). Returns None when the EA skips the trade (reference missing, price already
    beyond the reference level, distance not positive)."""
    if stop_rule not in STOP_RULES:
        raise ValueError("unknown stop_rule %r" % (stop_rule,))
    tick = tick or point
    bid = entry if bid is None else bid
    ask = entry if ask is None else ask
    is_buy = direction > 0
    buf = buffer_points * point + buffer_atr_frac * atr
    if stop_rule in ("atr", "points"):
        dist = stop_points * point
        if stop_rule == "atr":
            dist = stop_atr_mult * atr
        if dist <= 0:
            return None
        if stop_rule != "atr" or atr_uses_buffer:
            dist += buf          # STOP_ATR with InpAtrStopUsesBuffer = false: exactly stop_atr_mult x ATR
        raw = entry - dist if is_buy else entry + dist
    else:
        if stop_rule == "spike_candle":
            if cand is None:
                return None
            lvl = cand["low"] if is_buy else cand["high"]
        elif stop_rule == "window":
            lvl = scan["win_low"] if is_buy else scan["win_high"]
        elif stop_rule == "last_swing":
            if swing_level is None:
                return None
            lvl = swing_level
        else:
            lvl = scan["ses_low"] if is_buy else scan["ses_high"]
        if lvl <= 0:
            return None
        raw = lvl - buf if is_buy else lvl + buf
        if (is_buy and raw >= bid) or ((not is_buy) and raw <= ask):
            return None
    minlvl = stops_level_points * point
    if is_buy:
        sl = _floor_tick(raw, tick)
        if bid - sl < minlvl:
            sl = _floor_tick(bid - minlvl - tick, tick)
    else:
        sl = _ceil_tick(raw, tick)
        if sl - ask < minlvl:
            sl = _ceil_tick(ask + minlvl + tick, tick)
    if sl <= 0 or abs(entry - sl) <= 0:
        return None
    return sl


def sizing_distance(stop_distance, atr, min_risk_distance_atr_frac=0.10):
    """For sizing only: the stop distance, but at least min_risk_distance_atr_frac x ATR."""
    d = float(stop_distance)
    if min_risk_distance_atr_frac > 0.0:
        d = max(d, min_risk_distance_atr_frac * atr)
    return d


# --------------------------------------------------------------------------------------------- 1.2.0 default mode
def last_swing(highs, lows, last_index, entry, is_buy, swing_bars=5):
    """The most recent swing of the session that lies beyond the entry price (PickSwingLevel in the EA).

    A swing high is a completed bar i whose high is strictly above the highs of the `swing_bars` bars before it
    and of the `swing_bars` bars after it (all at or before `last_index`, the last completed bar); a swing low is
    the mirror. For a short (is_buy False) the most recent swing HIGH above the entry price is returned, for a
    long the most recent swing LOW below it. Returns (index, price) or None. The arrays hold one session."""
    S = int(swing_bars)
    for i in range(int(last_index) - S, S - 1, -1):
        if is_buy:
            ok = all(float(lows[i]) < float(lows[i - m]) and float(lows[i]) < float(lows[i + m])
                     for m in range(1, S + 1))
            if ok and float(lows[i]) < float(entry):
                return i, float(lows[i])
        else:
            ok = all(float(highs[i]) > float(highs[i - m]) and float(highs[i]) > float(highs[i + m])
                     for m in range(1, S + 1))
            if ok and float(highs[i]) > float(entry):
                return i, float(highs[i])
    return None


def peak_signal(times, opens, highs, lows, closes, vols, close_time, from_min=150, to_min=20, min_ratio=0.0,
                lookback_bars=60, cluster_minutes=1, last_entry_minutes=2, swing_bars=5, atr=0.0,
                buffer_atr_frac=0.05, buffer_points=0, stop_atr_mult=0.5, point=1.0, tick=None,
                direction_rule="cluster", stop_rule="last_swing", follow=True, allow_long=True,
                allow_short=True, trade_on_fridays=True, break_minutes=45, max_late_seconds=60):
    """The 1.2.0 default mode for ONE session: arrays of the M1 bars of one session (oldest first) and its close.

    Spike bar P = the bar with the highest tick volume among the bars whose open time lies from
    close - from_min to close - to_min (inclusive), the earliest if tied. RV = its volume / median volume of the
    `lookback_bars` bars before it in the session (None when fewer exist). Directions (+1 / -1; 0 = zero
    difference = no trade; None = cannot be computed):
      cluster = close of bar P+k minus open of bar P-k  (k = cluster_minutes; neighbours in the array of bars);
      candle  = close minus open of bar P;
      held    = close of the bar that opens at close - 3 minutes minus open of bar P-k.
    Entry = the first existing bar whose open time is in [close - last_entry_minutes, close); the EA enters at
    its first tick, so the bar open is the stand-in price. The EA does not enter when that first tick is more
    than `max_late_seconds` (60) after close - last_entry_minutes; max_late_seconds=None is the research
    definition (the next existing bar before the close is taken whatever its time). Only bars BEFORE the entry
    bar are used for the signal (the forming bar is never used).
    Stops (for the chosen direction after `follow`), all with buffer = buffer_points * point +
    buffer_atr_frac * atr: "last_swing" (see `last_swing`; the session's extreme when there is none), "session"
    (the session's high / low), "atr" (stop_atr_mult * atr from the entry, plus the buffer as the EA does).
    Returns a dict, `action` as in the EA: "enter_long", "enter_short", "no_signal", "skipped_<reason>".
    """
    if direction_rule not in PEAK_DIRECTION_RULES:
        raise ValueError("unknown direction_rule %r" % (direction_rule,))
    if stop_rule not in ("last_swing", "session", "atr"):
        raise ValueError("unknown stop_rule %r" % (stop_rule,))
    n = len(times)
    close_time = int(close_time)
    we = close_time - int(last_entry_minutes) * 60
    res = {"action": NO_SIGNAL, "p_index": None, "p_time": None, "p_volume": None, "median": None, "ratio": None,
           "cluster_move_points": None, "dirs": {"cluster": None, "candle": None, "held": None},
           "direction_raw": 0, "direction": 0, "entry_index": None, "entry_bar_time": None, "entry_price": None,
           "swing": None, "session_high": None, "session_low": None, "stops": {}, "stop": None}
    if not trade_on_fridays and is_friday_close(close_time):
        res["action"] = "skipped_friday"
        return res
    j = None
    for k in range(n):
        if we <= int(times[k]) < close_time:
            j = k
            break
    if j is None or (max_late_seconds is not None and int(times[j]) - we > int(max_late_seconds)):
        res["action"] = "skipped_no_tick_at_session_end"
        return res
    res["entry_index"] = j
    res["entry_bar_time"] = int(times[j])
    res["entry_price"] = float(opens[j])
    last = j - 1                                   # the last completed bar; the entry bar is never used
    if last < 0:
        res["action"] = "skipped_no_m1_history"
        return res
    if close_time - int(times[last]) > int(break_minutes) * 60:
        res["action"] = "skipped_no_bars_near_close"
        return res
    res["session_high"] = max(float(highs[i]) for i in range(last + 1))
    res["session_low"] = min(float(lows[i]) for i in range(last + 1))
    lo_t = close_time - int(from_min) * 60
    hi_t = close_time - int(to_min) * 60
    p = None
    for i in range(last + 1):
        if int(times[i]) < lo_t or int(times[i]) > hi_t:
            continue
        if p is None or int(vols[i]) > int(vols[p]):          # strictly higher only: the earliest if tied
            p = i
    if p is None:
        res["action"] = "skipped_no_bars_in_search_window"
        return res
    res.update(p_index=p, p_time=int(times[p]), p_volume=int(vols[p]))
    before = [float(vols[i]) for i in range(max(0, p - int(lookback_bars)), p)]
    if len(before) >= int(lookback_bars):
        med = _median(before)
        res["median"] = med
        if med > 0:
            res["ratio"] = float(vols[p]) / med
    k = int(cluster_minutes)
    ia, ib = p - k, p + k
    a_ok, b_ok = ia >= 0, ib <= last
    if a_ok and b_ok and point > 0:
        res["cluster_move_points"] = (float(closes[ib]) - float(opens[ia])) / point
    dirs = res["dirs"]
    if a_ok and b_ok:
        dirs["cluster"] = _sgn(float(closes[ib]) - float(opens[ia]))
    dirs["candle"] = _sgn(float(closes[p]) - float(opens[p]))
    h = None
    for i in range(last, -1, -1):
        if int(times[i]) == close_time - 180:
            h = i
            break
        if int(times[i]) < close_time - 180:
            break
    if a_ok and h is not None:
        dirs["held"] = _sgn(float(closes[h]) - float(opens[ia]))
    if min_ratio > 0.0:
        if res["ratio"] is None:
            res["action"] = "skipped_ratio_unknown"
            return res
        if res["ratio"] < min_ratio:
            res["action"] = "skipped_ratio_below_min"
            return res
    d_raw = dirs[direction_rule]
    if d_raw is None:
        if direction_rule == "held" and a_ok:
            res["action"] = "skipped_held_bar_missing"
        else:
            res["action"] = "skipped_cluster_outside_session"
        return res
    res["direction_raw"] = d_raw
    if d_raw == 0:
        return res                                  # zero difference = no trade
    d = d_raw if follow else -d_raw
    res["direction"] = d
    if d > 0 and not allow_long:
        res["action"] = "skipped_long_not_allowed"
        return res
    if d < 0 and not allow_short:
        res["action"] = "skipped_short_not_allowed"
        return res
    entry = float(opens[j])
    sw = last_swing(highs, lows, last, entry, d > 0, swing_bars)
    if sw is not None:
        res["swing"] = {"index": sw[0], "time": int(times[sw[0]]), "price": sw[1]}
    swing_level = sw[1] if sw is not None else (res["session_low"] if d > 0 else res["session_high"])
    scan = {"ses_low": res["session_low"], "ses_high": res["session_high"]}
    kw = dict(atr=atr, buffer_points=buffer_points, buffer_atr_frac=buffer_atr_frac, stop_atr_mult=stop_atr_mult,
              point=point, tick=tick or point)
    res["stops"] = {"last_swing": stop_price("last_swing", d, entry, scan=scan, swing_level=swing_level, **kw),
                    "session": stop_price("session", d, entry, scan=scan, **kw),
                    "atr": stop_price("atr", d, entry, **kw)}
    res["stop"] = res["stops"]["last_swing" if stop_rule == "last_swing" else stop_rule]
    res["action"] = "enter_long" if d > 0 else "enter_short"
    return res


# --------------------------------------------------------------------------------------------- exit
def exit_time(exit_rule, session_start, close_after=None, minutes_after_open=0, minutes_before_close=5,
              fixed_tod=0):
    """Exit time inside the next session that starts with the bar `session_start`; None = cannot be determined
    (the EA then closes the position at the session start). `close_after` = the first close after the start."""
    if exit_rule not in EXIT_RULES:
        raise ValueError("unknown exit_rule %r" % (exit_rule,))
    start = int(session_start)
    if exit_rule == "after_next_open":
        return start + int(minutes_after_open) * 60
    if exit_rule == "fixed_time":
        return max(start - start % 86400 + int(fixed_tod), start)
    if close_after is None:
        return None
    return max(int(close_after) - int(minutes_before_close) * 60, start)


def exit_time_of_day(prev_last_time, exit_minutes_before_close=5, override_hhmm=""):
    """ENTRY_NEXT_OPEN: seconds since midnight of the automatic exit time (or the HH:MM override)."""
    if override_hhmm:
        hh, mm = override_hhmm.split(":")
        return int(hh) * 3600 + int(mm) * 60
    tod = int(prev_last_time) % 86400 - int(exit_minutes_before_close) * 60
    while tod < 0:
        tod += 86400
    return tod


def exit_time_for(entry_time, exit_tod):
    """Next moment after entry_time whose time of day is exit_tod (mirror of ExitTimeFor in the EA)."""
    cand = int(entry_time) - int(entry_time) % 86400 + int(exit_tod)
    if cand <= int(entry_time):
        cand += 86400
    return cand


# --------------------------------------------------------------------------------------------- ENTRY_NEXT_OPEN
def next_open_signal(times, opens, highs, lows, closes, vols, prev_index, break_minutes=45, window_minutes=15,
                     spike_rule="mult", direction_rule="spike_net", min_spikes=1, follow=True, point=1.0,
                     **scan_kw):
    """Signal for the session that starts right after the bar `prev_index` (the previous session's last bar):
    window = the window_minutes bars up to and including prev, session start found from gaps (FindSessionAt)."""
    brk = int(break_minutes) * 60
    prev = int(times[prev_index])
    ws = prev - (int(window_minutes) - 1) * 60
    ss = 0
    lo = prev_index
    while lo > 0 and int(times[lo - 1]) >= prev - 10 * 86400:
        lo -= 1
    i = prev_index
    while i > lo:
        if int(times[i]) - int(times[i - 1]) >= brk:
            break
        i -= 1
    if i > lo:
        ss = int(times[i])
    scan = scan_window(times, opens, highs, lows, closes, vols, ws, prev_index, ss, spike_rule=spike_rule,
                       point=point, **scan_kw)
    out = {"scan": scan, "signal": False, "direction": 0, "direction_rule_raw": 0, "action": NO_SIGNAL}
    if not scan["ok"]:
        out["action"] = scan["why"]
        return out
    d, slot = direction_from_scan(scan, direction_rule, min_spikes)
    if d == 0:
        return out
    out["signal"] = True
    out["direction_rule_raw"] = d
    out["direction"] = d if follow else -d
    out["slot"] = slot
    return out


def sessions_table(times, opens, highs, lows, closes, vols, allow_long=True, allow_short=True, **params):
    """ENTRY_NEXT_OPEN: one dict per detected session start with the signal and the signal-level action."""
    brk = params.get("break_minutes", 45)
    rows = []
    for i in find_session_starts(times, brk):
        sig = next_open_signal(times, opens, highs, lows, closes, vols, i - 1, **params)
        row = {"new_session_bar_time": int(times[i]), "prev_last_bar_time": int(times[i - 1]),
               "gap_minutes": (int(times[i]) - int(times[i - 1])) // 60}
        row.update(sig)
        if sig["signal"]:
            d = sig["direction"]
            if d > 0:
                row["action"] = "enter_long" if allow_long else "skipped_long_not_allowed"
            else:
                row["action"] = "enter_short" if allow_short else "skipped_short_not_allowed"
        rows.append(row)
    return rows


# --------------------------------------------------------------------------------------------- 1.3.0 options
def min_stop_distance(eff, spread, min_stop_spreads, action="skip"):
    """InpMinStopSpreads / InpTightStopAction (TryEnter). eff = stop distance (price), spread = ask - bid.
    Returns (distance, action_taken) with action_taken in "none" / "widened" / "skipped" (distance None)."""
    if min_stop_spreads > 0.0 and spread > 0.0 and eff < min_stop_spreads * spread - 1e-9:
        if action == "skip":
            return None, "skipped"
        return min_stop_spreads * spread, "widened"
    return eff, "none"


def target_distance(eff, atr, take_profit_r=0.0, take_profit_atr_frac=0.0):
    """InpTakeProfitR x stop distance and InpTakeProfitAtrFrac x ATR; the nearer one. 0.0 = no target."""
    d = 0.0
    if take_profit_r > 0.0:
        d = take_profit_r * eff
    if take_profit_atr_frac > 0.0:
        a = take_profit_atr_frac * atr
        if d <= 0.0 or a < d:
            d = a
    return d


def risk_guard_skips(max_risk_overrun, vmin, loss_per_lot_at_stop, risk_money):
    """InpMaxRiskOverrun: True = skipped_risk_above_limit (0 = guard off)."""
    return max_risk_overrun > 0.0 and vmin * loss_per_lot_at_stop > max_risk_overrun * risk_money


def trade_path(is_buy, entry, sl, bars, tp=None, atr=0.0, be_atr_frac=0.0, be_r=0.0, lock=0.0, stops_level=0.0,
               tick=0.0, time_exit_index=None):
    """Path of one trade over the M1 bars that follow the entry (mirror of TrackBar / TryBreakEven in the EA and
    of the trade server). bars = [(open, high, low, close), ...] of the EXISTING bars from the bar that was
    forming at the entry on; bar 0 starts at the entry. The prices are the ones that trigger the orders (bid for a
    long; the caller supplies the ask-based series for a short when it wants the spread in).

    Rules (per bar k, in this order):
      1. gap: if the open of bar k is at or beyond the current stop, the position closes AT THE OPEN (worse than
         the stop). Kind "stop", or "break-even stop" when the stop has been moved to break-even.
      2. the break-even stop armed at the close of an earlier completed bar is set now, at the first tick of
         bar k (price = the open): only if it tightens the stop, lies on the right side of the open and is at
         least stops_level away from it; otherwise it is tried again at the next bar.
      3. time exit: bar k = time_exit_index closes at the open ("time").
      4. inside the bar: the stop is hit first (price = the stop), then the target (price = tp), also when both
         lie inside the same bar.
      5. the bar completed with the position open: largest favourable / adverse move (from its high / low), and
         the break-even trigger on its CLOSE: profit >= min(be_atr_frac x atr, be_r x |entry - sl0|) arms the
         break-even stop (the first reached of the two); a bar in which the position closed is not counted.
    The new stop is entry + lock (long) / entry - lock (short), rounded toward the entry to `tick` (0 = none).
    Returns a dict: kind ("stop", "break-even stop", "target", "time", "open"), exit_price, exit_index, be_index
    (bar at whose open the break-even stop was set, None), stop (stop at the end), mfe, mae (price units).
    """
    sign = 1.0 if is_buy else -1.0
    sl0 = float(sl)
    cur = float(sl)
    r_dist = abs(entry - sl0)
    be_dist = 0.0
    if be_atr_frac > 0.0:
        be_dist = be_atr_frac * atr
    if be_r > 0.0:
        d = be_r * r_dist
        if be_dist <= 0.0 or d < be_dist:
            be_dist = d
    armed = False
    done = False
    be_index = None
    mfe = 0.0
    mae = 0.0

    def _out(kind, price, k):
        return {"kind": kind, "exit_price": price, "exit_index": k, "be_index": be_index, "stop": cur,
                "mfe": mfe, "mae": mae}

    for k, (o, h, l, c) in enumerate(bars):
        stop_kind = "break-even stop" if be_index is not None else "stop"
        if sign * (o - cur) <= 0.0:
            return _out(stop_kind, o, k)
        if armed and not done:
            nsl = entry + sign * lock
            if tick:
                nsl = _floor_tick(nsl, tick) if is_buy else _ceil_tick(nsl, tick)
            if not (sign * (nsl - cur) > 0.0):
                done = True                      # does not tighten: nothing to do, ever
            elif sign * (o - nsl) > 0.0 and sign * (o - nsl) >= stops_level:
                cur = nsl
                done = True
                be_index = k
                stop_kind = "break-even stop"
        if time_exit_index is not None and k == time_exit_index:
            return _out("time", o, k)
        if sign * (l if is_buy else h) <= sign * cur:
            return _out(stop_kind, cur, k)
        if tp is not None and sign * ((h if is_buy else l) - tp) >= 0.0:
            return _out("target", tp, k)
        fav = sign * ((h if is_buy else l) - entry)
        adv = -sign * ((l if is_buy else h) - entry)
        mfe = max(mfe, fav)
        mae = max(mae, adv)
        if not done and be_dist > 0.0 and not armed and sign * (c - entry) + 1e-10 >= be_dist:
            armed = True
    return _out("open", None, None)
