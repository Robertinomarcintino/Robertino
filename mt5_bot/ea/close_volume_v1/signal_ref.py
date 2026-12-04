# -*- coding: utf-8 -*-
"""Reference implementation of the SIGNAL part (rules 1 and 2) of Mt5BotCloseVolume.mq5.

Input: arrays of M1 bars (time, open, high, low, close, tick_volume), oldest first, one entry per EXISTING
bar (minutes without ticks have no bar). `time` is the raw server-time epoch in seconds, exactly as the
exported bars and the EA's sessions.tsv use it.

It reproduces, for every new session found in the bars, the columns of sessions.tsv that come from the signal:
new_session_bar_time, prev_last_bar_time, gap_minutes, n_window_bars, baseline_median, n_spikes,
max_rel_volume, spike_net_signed_volume, biggest_spike_sign, window_move_points, direction and a signal-level
action. The EA may later turn "enter_long"/"enter_short" into a "skipped_<reason>" (spread, ATR, margin,
confirmation, open position ...); those steps are not modelled here.

Conventions that must match the EA (MQL5) line by line:
  * session start = a bar whose time minus the previous existing bar's time is >= break_minutes*60;
    prev = that previous bar (the last bar of the previous session);
  * window = bars with time > prev - window_minutes*60 and <= prev, walking back from prev and stopping at a
    session break (gap >= break_minutes*60);
  * baseline = the baseline_bars bars immediately before the window (walking back, stopping at a session break
    when baseline_same_session is True); only bars whose time >= prev - (window_minutes+baseline_bars)*480 s
    are available (the EA copies that much history); fewer than baseline_bars/2 bars -> no signal;
  * baseline median = median of their tick volumes (mean of the two middle values when the count is even);
  * spike bar: tick_volume >= spike_mult * baseline; at least min_spikes spike bars are needed;
  * direction rules: "spike_net" sign(sum(volume*sign(close-open)) over spike bars), "biggest_spike"
    sign(close-open) of the highest-volume spike bar (earliest on ties), "window_move"
    sign(close of last window bar - open of first window bar); zero = no signal;
  * direction column = rule direction, negated when follow is False.
"""
from __future__ import annotations

NO_SIGNAL = "no_signal"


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


def compute_signal(times, opens, highs, lows, closes, vols, prev_index, break_minutes=45, window_minutes=15,
                   baseline_bars=240, spike_mult=3.0, min_spikes=1, direction_rule="spike_net", follow=True,
                   baseline_same_session=True, point=1.0):
    """Signal for the session that starts right after the bar `prev_index` (the previous session's last bar).

    Returns a dict with the sessions.tsv signal columns plus `signal` (bool) and `direction_rule_raw`.
    `highs` and `lows` are accepted for symmetry with the exported bars but are not used by the rule.
    """
    if direction_rule not in ("spike_net", "biggest_spike", "window_move"):
        raise ValueError("unknown direction_rule %r" % (direction_rule,))
    brk = int(break_minutes) * 60
    prev = int(times[prev_index])
    out = {"n_window_bars": 0, "baseline_median": 0.0, "n_spikes": 0, "max_rel_volume": 0.0,
           "spike_net_signed_volume": 0, "biggest_spike_sign": 0, "window_move_points": 0.0,
           "direction": 0, "direction_rule_raw": 0, "signal": False, "action": NO_SIGNAL}

    # the EA copies only this much history before prev
    t_from = prev - (int(window_minutes) + int(baseline_bars)) * 480
    lo = prev_index
    while lo > 0 and int(times[lo - 1]) >= t_from:
        lo -= 1
    last = prev_index
    wstart = prev - int(window_minutes) * 60

    first = last
    while first > lo:
        if int(times[first - 1]) <= wstart:
            break
        if int(times[first]) - int(times[first - 1]) >= brk:
            break
        first -= 1
    out["n_window_bars"] = last - first + 1

    base_vals = []
    j = first - 1
    while j >= lo and len(base_vals) < baseline_bars:
        if baseline_same_session and int(times[j + 1]) - int(times[j]) >= brk:
            break
        base_vals.append(float(vols[j]))
        j -= 1
    if len(base_vals) < baseline_bars / 2.0:
        return out
    base = _median(base_vals)
    out["baseline_median"] = base
    if point > 0:
        out["window_move_points"] = (float(closes[last]) - float(opens[first])) / point
    if base <= 0:
        return out

    big_vol = 0
    net = 0
    maxrel = 0.0
    nspk = 0
    bigsign = 0
    for k in range(first, last + 1):
        vol = int(vols[k])
        rel = vol / base
        if rel > maxrel:
            maxrel = rel
        if vol >= spike_mult * base:
            s = _sgn(float(closes[k]) - float(opens[k]))
            nspk += 1
            net += vol * s
            if vol > big_vol:
                big_vol = vol
                bigsign = s
    out["n_spikes"] = nspk
    out["max_rel_volume"] = maxrel
    out["spike_net_signed_volume"] = net
    out["biggest_spike_sign"] = bigsign
    if nspk < min_spikes:
        return out

    if direction_rule == "spike_net":
        d = _sgn(net)
    elif direction_rule == "biggest_spike":
        d = bigsign
    else:
        d = _sgn(float(closes[last]) - float(opens[first]))
    if d == 0:
        return out
    out["signal"] = True
    out["direction_rule_raw"] = d
    out["direction"] = d if follow else -d
    return out


def sessions_table(times, opens, highs, lows, closes, vols, allow_long=True, allow_short=True, **params):
    """One dict per detected session start, with the signal columns and the signal-level action."""
    brk = params.get("break_minutes", 45)
    rows = []
    for i in find_session_starts(times, brk):
        sig = compute_signal(times, opens, highs, lows, closes, vols, i - 1, **params)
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


def exit_time_of_day(prev_last_time, exit_minutes_before_close=5, override_hhmm=""):
    """Seconds since midnight of the automatic exit time (or the HH:MM override)."""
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
