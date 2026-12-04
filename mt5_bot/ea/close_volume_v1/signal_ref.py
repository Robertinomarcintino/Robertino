# -*- coding: utf-8 -*-
"""Reference implementation (pure python, no market data) of the decision logic of Mt5BotCloseVolume.mq5 1.1.0.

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
  * ENTRY_NEXT_OPEN (behaviour of 1.0.0, now through the same scan): `next_open_signal`, `sessions_table`.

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
STOP_RULES = ("spike_candle", "window", "session", "atr", "points")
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
               stops_level_points=0):
    """Stop price like TryEnter. Returns None when the EA skips the trade (reference missing, price already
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
        dist += buf
        raw = entry - dist if is_buy else entry + dist
    else:
        if stop_rule == "spike_candle":
            if cand is None:
                return None
            lvl = cand["low"] if is_buy else cand["high"]
        elif stop_rule == "window":
            lvl = scan["win_low"] if is_buy else scan["win_high"]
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
