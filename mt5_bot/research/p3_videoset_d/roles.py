# -*- coding: utf-8 -*-
"""Role inventory of the 21 indicator rebuilds in this package (engineering documentation, no strategy, no result).

`ROLES[short]` states, from the rebuild's own outputs (`META["outputs"]`), its code, its open-points file and a literal reading of the original's marks and alerts:
  direction  lasting up / down states (kind side)           signal   pairs of buy / sell marks, one entry per distinct kind of mark
  zone       levels / bands / boxes where price may retest   own_levels  the script's own entry / stop / target level keys
  own_exit   the script's own exit or outcome marks          bar_sizes   which chart bar sizes the code allows with the published defaults
  warmup     where the start-up length comes from, formula, default value and the measured first-defined index per output key (see below)
  uses_volume, not_available, notes, unused (side / event outputs that no role uses, each with its reason)

Conventions
  * Every key named here exists in the indicator's META["outputs"] (checked by `check()`); no mapping is invented. Where a mapping is not obvious, a question for the lead is written into `notes` with the prefix "QUESTION".
  * Entries of `signal` and `zone` may carry the extra field "flag" (DERIVED = made by the rebuild author, not plotted by the source; EMPTY_AT_DEFAULTS; LASTING = state-like mark) and zone entries a "type"
    (trailing_band, moving_average_line, pivot_level, box, setup_level, price_band).
  * An output that is identical to another one at the published defaults is listed once; the copy is in `unused` with that reason (equality was checked bar by bar on the three standard pairs).
  * `warmup["measured_first_valid"]` = {pair: largest first-defined index over ALL keys the roles use} (events: first bar that is true). Because the first occurrence of an event is a property of the market and
    not of the start-up, `warmup["measured_first_startup"]` = {pair: largest first-defined index over `warmup["startup_keys"]`} (continuous series only) is the figure to compare with `bars_default`.
    `warmup["measured_by_key"]` has the first-defined index of EVERY output key per pair; None = never defined / never true on that pair.
    Rules of "first defined": line / value / zone = first non-NaN; side = first non-zero; event = first true. A side that the script starts at +1 from its first bar therefore shows 0 only if it is non-zero from bar 0.
  * The measurement is where values begin on the real bars (EURUSD D1, XAUUSD H4, NAS100 H1, whole available length, published defaults). It is not a test of any strategy.
  * Pairs measured with a non-default setting are named in warmup["measured_conditions"].
"""
from __future__ import annotations

import importlib
import math

PAIRS = ("EURUSD D1", "XAUUSD H4", "NAS100 H1")
_PKG = "research.p3_videoset_d"


def _d(key, long, short, flat, desc):
    return {"key": key, "long": long, "short": short, "flat": flat, "desc": desc}


def _s(name, long_key, short_key, desc, flag=None):
    e = {"name": name, "long_key": long_key, "short_key": short_key, "desc": desc}
    if flag:
        e["flag"] = flag
    return e


def _z(name, keys, events, desc, ztype, flag=None):
    e = {"name": name, "keys": list(keys), "events": dict(events), "desc": desc, "type": ztype}
    if flag:
        e["flag"] = flag
    return e


def _u(key, reason):
    return {"key": key, "reason": reason}


def _x(name, keys, desc):
    return {"name": name, "keys": list(keys), "desc": desc}


def _vol(default, outputs=(), note=""):
    return {"default": default, "outputs": list(outputs), "note": note}


def _bars(allowed, reason):
    return {"allowed": allowed, "reason": reason}


def _wu(rule, formula, default, startup_keys, agg="max", extra=None):
    w = {"rule": rule, "bars_formula": formula, "bars_default": default, "startup_keys": list(startup_keys), "startup_agg": agg, "measured_first_valid": {}}
    if extra:
        w.update(extra)
    return w


_SAME_AS_BUY = "identical to {a} at the published defaults (the show switch is on); equality checked bar by bar on the three standard pairs"
_EITHER = "either-direction event: equals buy or sell (one flag for both); not a buy / sell pair"

ROLES = {}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 1 supertrend
ROLES["supertrend"] = {
    "title": "Supertrend: two ATR bands around the mid price; the state flips when the close ends beyond the previous opposite band",
    "direction": [_d("trend", 1, -1, None, "up-trend / down-trend state; the script starts it as up-trend on the first bar (before the ATR exists)")],
    "signal": [_s("state flip (circle mark and alert)", "buy", "sell", "buy = state turns from down to up; sell = state turns from up to down")],
    "zone": [_z("trailing band", ["up_line", "dn_line"], {"flip_up": "buy", "flip_down": "sell"},
                "lower band while the state is up, upper band while it is down; the flip rule is: close beyond the previous opposite band", "trailing_band")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("both bands need the ATR, whose first value is on bar periods-1 (the built-in ATR; the plain-average variant of the ATR input starts one bar later); until then the state stays up",
                  "periods - 1", 9, ["up_band", "dn_band"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["up_band / dn_band are the same two bands on every bar; up_line / dn_line show a band only while its state holds (NaN otherwise), so their first defined bar depends on when the first down-state occurs.",
              "The direction-change alert on bar 0 is set to false by an assumption of the port (switch bar0_change)."],
    "unused": [_u("buy_label", _SAME_AS_BUY.format(a="buy")), _u("sell_label", _SAME_AS_BUY.format(a="sell")), _u("change", _EITHER)],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 2 chandelier
ROLES["chandelier"] = {
    "title": "Chandelier Exit: stops hung from the highest close / lowest close of the look-back by a multiple of the ATR",
    "direction": [_d("dir", 1, -1, None, "long state / short state; starts as long on the first bar (script's own start value)")],
    "signal": [_s("state flip (circle mark and alert)", "buy", "sell", "buy = state turns from short to long; sell = state turns from long to short")],
    "zone": [_z("trailing stop", ["long_stop_line", "short_stop_line"], {"flip_up": "buy", "flip_down": "sell"},
                "long stop (below price) drawn while the state is long, short stop (above price) while it is short; the state is decided by the close against the PREVIOUS bar's stops", "trailing_band")],
    "own_levels": {"stop": ["long_stop_line", "short_stop_line"]},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("ATR and highest / lowest of the look-back both start on bar length-1; both stops are undefined until then and the state stays long",
                  "length - 1", 21, ["long_stop", "short_stop"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["long_stop / short_stop are the stops on every bar; the *_line keys show a stop only while its state holds.",
              "The alerts carry a bar-confirmation condition that is always true on closed bars (no effect in the rebuild).",
              "The script calls the lines 'stops', so they are listed under own_levels as trailing stops; no entry or target exists."],
    "unused": [_u("buy_label", _SAME_AS_BUY.format(a="buy")), _u("sell_label", _SAME_AS_BUY.format(a="sell")), _u("change", _EITHER)],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 3 ut_bot
ROLES["ut_bot"] = {
    "title": "UT Bot: ATR trailing stop that ratchets while price stays on one side and jumps to the other side when price crosses it",
    "direction": [
        _d("pos", 1, -1, 0, "position state: set to up when the source crosses above the previous stop, to down when it crosses below, otherwise kept; stays 0 until the first real cross"),
        _d("bar_state", 1, -1, 0, "colour state of the bar: +1 while the source is above the stop, -1 while below, 0 when equal or undefined (not latched)"),
    ],
    "signal": [_s("buy / sell mark and alert", "buy", "sell", "buy = source above the stop and crossing it upward on this bar; sell = source below the stop and the stop crossing above the source")],
    "zone": [_z("ATR trailing stop", ["stop"], {"cross_up": "buy", "cross_down": "sell"}, "the trailing stop line on every bar once the ATR exists", "trailing_band")],
    "own_levels": {"stop": ["stop"]},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code on the default path"),
    "warmup": _wu("the stop needs the ATR, first value on bar atr_period-1; the previous stop is replaced by 0 before that, so the first valid stop is price minus the distance and pos stays 0 until the first real cross",
                  "atr_period - 1", 9, ["stop", "bar_state"]),
    "uses_volume": _vol(False),
    "not_available": ["heikin_ashi=True (source taken from Heikin-Ashi candles through a request for another candle type): raises NotImplementedError"],
    "notes": ["The length-one EMA used for the cross test equals the source, so the cross is simply source versus stop."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 4 pivot_st
ROLES["pivot_st"] = {
    "title": "Pivot Point SuperTrend: ATR bands around a centre line built from confirmed pivots; supertrend-style flips",
    "direction": [_d("trend", 1, -1, None, "up-trend / down-trend state; starts as up-trend; stays so until the bands exist")],
    "signal": [_s("state flip (alert; label shown by default)", "buy", "sell", "buy = state turns from down to up; sell = state turns from up to down")],
    "zone": [
        _z("trailing band", ["trail"], {"flip_up": "buy", "flip_down": "sell"}, "lower band while the state is up, upper band while it is down (tup / tdown hold the two bands on every bar)", "trailing_band"),
        _z("pivot support / resistance", ["support", "resistance"], {"resistance_born": "ph_mark", "support_born": "pl_mark"},
           "price of the last confirmed pivot low / pivot high, carried forward from the confirming bar; the script only draws them when its support / resistance switch is on (default off)", "pivot_level"),
        _z("pivot centre line", ["center"], {}, "running weighted centre of the confirmed pivots (old value weight 2, new pivot weight 1); drawn only when its switch is on (default off)", "moving_average_line"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the bands need the ATR (first value on bar atr_period-1) AND the first confirmed pivot (earliest bar 2*pivot_period, one pivot after the other kind may follow later); until both exist the trail is undefined and the state stays up",
                  "max(atr_period - 1, 2 * pivot_period + wait for the first pivot)", 9, ["trail", "tup", "tdown"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["Every pivot output is placed on the CONFIRMING bar (pivot_period bars after the pivot bar). The script draws the pivot marks and the support / resistance circles pivot_period bars earlier (display only); the rebuild does not.",
              "When a pivot high and a pivot low are confirmed on the same bar only the high enters the centre line (the script's own choice).",
              "ph / pl (pivot prices on the confirming bar) are value outputs, not events; ph_mark / pl_mark are the matching flags."],
    "unused": [_u("buy_label", _SAME_AS_BUY.format(a="buy")), _u("sell_label", _SAME_AS_BUY.format(a="sell")), _u("change", _EITHER),
               _u("line_state", "colour of the trailing line: equals the state except that it is 0 on a flip bar and on the first bar (150 bars differ from trend on EURUSD D1); colour only")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 5 ott
ROLES["ott"] = {
    "title": "Optimized Trend Tracker: a trailing line of an adaptive moving average, pushed away by a percentage; three groups of marks",
    "direction": [
        _d("dir", 1, -1, None, "internal direction of the trailing band (decides which stop is used); starts as up"),
        _d("ott_color", 1, -1, None, "colour of the OTT line: up (green) when the line is above its value one bar earlier, down (red) otherwise, also while undefined"),
        _d("fill_state", 1, -1, 0, "highlight fill: up while the moving average is above the current OTT value, down while below, 0 otherwise"),
    ],
    "signal": [
        _s("moving average crosses the OTT line (the marks drawn by default)", "line_buy", "line_sell", "buy = moving average crosses over the OTT line; sell = crosses under. The only mark group switched on by default"),
        _s("price crosses the OTT line", "price_buy", "price_sell", "buy = source crosses over the OTT line; sell = crosses under. Mark group switched off by default"),
        _s("OTT line changes colour", "ott_up", "ott_down", "buy = OTT line turns up (its value two bars old crosses over the one three bars old); sell = turns down. Mark group switched off by default"),
    ],
    "zone": [
        _z("OTT line", ["ott_line"], {"ma_cross_up": "line_buy", "ma_cross_down": "line_sell", "price_cross_up": "price_buy", "price_cross_down": "price_sell"},
           "the plotted OTT line = OTT value of two bars earlier (0 where undefined); ott2 is the same series with NaN instead of 0 and is the one all marks use", "trailing_band"),
        _z("support line (moving average)", ["mavg"], {}, "the selected moving average (default type VAR, length 2); drawn only when its switch is on", "moving_average_line"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the default adaptive average (type VAR) starts at 0 and stays 0 until its nine-bar rolling sums exist (first moving value on bar 8); after that it climbs from 0 to the price, so the first bars are an artefact of the start. OTT value is read 2 and 3 bars back by the marks",
                  "9 - 1 (nine-bar sums of the VAR average); signals read OTT 2 / 3 bars old, so add 2 / 3 for the first clean values", 8, ["fill_state"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["Marks that appear in the first bars (first colour-change mark at bar 10 on all three pairs) are produced while the average still climbs from 0; the code gives no figure for when the climb ends.",
              "The marks are exposed without their display switches; by default only the moving-average group would be visible on a chart.",
              "mt = trailing stop before the percentage push; ott = OTT of the current bar (used for label height); ott3 = OTT three bars old. Lines not listed as zones."],
    "unused": [_u("ott_flip", _EITHER), _u("line_cross", _EITHER + " (moving average crossing the OTT line)"), _u("price_cross", _EITHER + " (price crossing the OTT line)")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 6 hull_suite
ROLES["hull_suite"] = {
    "title": "Hull Suite: Hull moving average of the close drawn as two lines (now and two bars earlier) with colour by slope",
    "direction": [_d("hull_color", 1, -1, None, "line colour: up (green) while the Hull value is above its value two bars earlier, down (red) otherwise; also red while undefined")],
    "signal": [_s("Hull lines cross (alerts only, no label mark)", "up", "down", "up = the first line crosses over the second; down = the second crosses over the first")],
    "zone": [_z("Hull band", ["mhull", "shull"], {"cross_up": "up", "cross_down": "down"}, "the Hull average (mhull) and the same series two bars earlier (shull); the script fills the area between them", "moving_average_line")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no condition on the default path (the optional higher-bar-size input is not available)"),
    "warmup": _wu("nested weighted averages: length-1 bars for the first, round(sqrt(length))-1 more for the outer one; the second line is the same series shifted two bars",
                  "length - 1 + round(sqrt(length)) - 1 + 2", 62, ["mhull", "shull"]),
    "uses_volume": _vol(False),
    "not_available": ["use_htf=True (show the Hull value from a higher bar size): raises NotImplementedError"],
    "notes": ["Half-length for an odd length is taken as a cut (floor) by assumption (frac_len switch); the default length 55 is odd, so this assumption is active at the defaults (mhull differs between 27 and 28 as half length).",
              "The script has no label marks; the cross events are its alerts."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 7 ai_neural_trend
ROLES["ai_neural_trend"] = {
    "title": "AI Neural Trend Predictor: Hull average plus / minus ATR as a ratcheting line (no learning despite the name), with a dashboard rule",
    "direction": [
        _d("trend_dir", 1, -1, None, "up / down state; flips when the close ends beyond the line; starts up"),
        _d("ai_suggestion", 1, -1, 0, "dashboard suggestion: 0 (a no-trade warning) while the choppiness ratio is below 0.8, otherwise the same as trend_dir"),
    ],
    "signal": [_s("state flip (mark and alert)", "buy", "sell", "buy = state turns from down to up; sell = state turns from up to down")],
    "zone": [_z("ratcheting line", ["ai_line"], {"flip_up": "buy", "flip_down": "sell"}, "up state: line rises only, below price; down state: line falls only, above price; the flip happens when the close crosses the line", "trailing_band")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("line needs the Hull average (length ai_speed: ai_speed-1 bars plus round(sqrt(ai_speed))-1) and the ATR (bar atr_len-1); the choppiness ratio needs a 50-bar average of the true range (first value on bar 50), before that is_choppy is 0",
                  "max(ai_speed - 1 + round(sqrt(ai_speed)) - 1 [16 for the line], 50 [choppiness ratio])", 50, ["ai_line", "volatility_ratio"],
                  extra={"hull_outer_length_open_point": "OPEN (not decided here): the outer length of the Hull average at ai_speed 14 is round(sqrt(14)) = 4 (current default of the base) or floor(sqrt(14)) = 3. With the rounded-down reading the line starts one bar EARLIER (first defined bar 15 instead of 16, on every pair); the figure that decides the start-up (the 50-bar choppiness ratio, bar 50) does not change, so bars_default 50 is the same under both readings."}),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["QUESTION: ai_suggestion is trend_dir switched to 0 by the choppiness rule; is it a separate direction test or a filter on trend_dir? Listed as a direction entry (kind side).",
              "volatility_ratio / is_choppy / ai_suggestion are shown by the script only on the last bar (dashboard) but are computed on every bar and are exposed per bar.",
              "The line depends on the first bar of history only until the first flip (ratchet), then on the ATR memory only."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 8 alphatrend
ROLES["alphatrend"] = {
    "title": "AlphaTrend: stepping line placed under / over price by a multiple of the average range, side chosen by money flow (or RSI without volume)",
    "direction": [_d("trend", 1, -1, 0, "fill colour: up while the line is above its value two bars earlier (if equal, decided by the older pair), down otherwise; 0 where the fill is not drawn (line or its copy undefined)")],
    "signal": [
        _s("raw cross of the line and its two-bar-old copy", "buy_cross", "sell_cross", "buy = line crosses over its two-bar-old copy; sell = crosses under (before the script's label filter)"),
        _s("filtered label mark", "buy_label", "sell_label", "same crosses but only if the other kind of cross happened after the previous cross of the same kind (bars-since test) and the show-signals switch is on (default on); identical to the 'potential' alerts at the defaults"),
        _s("'confirmed' alert", "alert_buy_conf", "alert_sell_conf", "fires one bar after the potential alert, comparing the previous bar's counter with the CURRENT other counter (as the script writes it)"),
    ],
    "zone": [_z("AlphaTrend line", ["alphatrend", "alphatrend_lag2"],
                {"price_crosses_line": "alert_price_cross", "candle_above_line": "alert_candle_over", "candle_below_line": "alert_candle_under"},
                "the stepping line (blue) and its copy two bars later (red); the script's marks of price against the line are three alerts: close crosses it either way, a candle's low crosses over it, a candle's high crosses under it", "trailing_band")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the range is a plain average of the true range, which is undefined on bar 0, so the line first exists on bar `period`; the lagged copy and the fill state need two bars more",
                  "period + 2", 16, ["alphatrend", "alphatrend_lag2", "trend", "range_sma"]),
    "uses_volume": _vol(True, ["flow_index", "flow_up", "alphatrend", "alphatrend_lag2", "trend", "buy_cross", "sell_cross", "buy_label", "sell_label", "buy_label_level", "sell_label_level",
                               "alert_buy", "alert_sell", "alert_buy_conf", "alert_sell_conf", "alert_price_cross", "alert_candle_over", "alert_candle_under", "alert_price_cross_c", "alert_candle_over_c", "alert_candle_under_c"],
                        "the money flow index of the typical price decides the side of the line; the script's own switch for charts without volume replaces it by an RSI (no_volume=True). Tick volume differs from the platform's volume, which can flip the side on some bars and, because the line has memory, change it from there on"),
    "not_available": [],
    "notes": ["QUESTION: alert_candle_over / alert_candle_under (a candle's low crosses over the line / its high crosses under it) are an over / under pair in the script but are listed as zone events (price against the line); should they also count as a signal pair?",
              "The first buy label needs an earlier buy cross AND an earlier sell cross (counters undefined until the first event), so labels start later than the raw crosses.",
              "The line can sit at exactly 0.0 for a stretch at the start (previous value replaced by 0 and the 'keep lower' rule), see open points.",
              "At the defaults alert_buy / alert_sell equal buy_label / sell_label; alert_buy_conf equals alert_buy shifted one bar on the three standard pairs; the three '_c' alerts equal their plain versions shifted one bar (checked)."],
    "unused": [_u("alert_buy", _SAME_AS_BUY.format(a="buy_label")), _u("alert_sell", _SAME_AS_BUY.format(a="sell_label")),
               _u("alert_price_cross_c", "same test as alert_price_cross on the previous bar's values = the same event one bar later (checked equal to the shifted series)"),
               _u("alert_candle_over_c", "same as alert_candle_over one bar later (checked)"), _u("alert_candle_under_c", "same as alert_candle_under one bar later (checked)")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 9 cm_ultima
ROLES["cm_ultima"] = {
    "title": "Ultimate MA (multi-time-frame moving average, two averages, eight types)",
    "direction": [_d("ma_dir", 1, -1, 0, "slope of the first average: up if it is at or above its value `smoothing` bars back, down if below, 0 while undefined")],
    "signal": [
        _s("candle crosses the first average", "price_cross_up_1", "price_cross_dn_1", "up = open below and close above the average; down = open above and close below. The script only highlights the bar, and only if its switch is on (default off)"),
        _s("candle crosses the second average", "price_cross_up_2", "price_cross_dn_2", "same for the second average; switch default off"),
    ],
    "zone": [
        _z("first moving average", ["ma1"], {"candle_up_through": "price_cross_up_1", "candle_down_through": "price_cross_dn_1"}, "default type 1 (simple average), length 20; the thick line", "moving_average_line"),
        _z("second moving average", ["ma2"], {"candle_up_through": "price_cross_up_2", "candle_down_through": "price_cross_dn_2"}, "default type 1, length 50; drawn as circles only when its switch is on, always computed", "moving_average_line"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "default path uses the chart's own bar size (the different-time-frame setting is not available)"),
    "warmup": _wu("simple averages start on bar length-1 (20 and 50 bars); the slope state needs `smoothing` more bars; other average types start differently (EMA, RMA and the weighted average on bar length-1 like the simple one; Hull = (length - 1) + (rounded square root of length - 1); the triple EMA type 7 on bar 3 * (length - 1); the T3 type 8 on bar 6 * (length - 1); EMA-based types start where their last EMA has its first value)",
                  "max(length - 1 + smoothing, length2 - 1)", 49, ["ma1", "ma2", "ma_dir"]),
    "uses_volume": _vol(False, [], "only if an average is set to the volume-weighted type (type 5): ma1 / ma2 and everything built on them"),
    "not_available": ["use_current_res=False (use a different time frame for the averages): raises NotImplementedError"],
    "notes": ["Quirk of the original kept literally: with the second average set to type 7 it equals the FIRST average's TEMA with the first length.",
              "Quirk: the colour of the second average follows the slope of the FIRST average.",
              "The script has no version line (platform version 1); na comparisons are assumed false.",
              "QUESTION: ma_cross (the two averages cross, either direction, drawn as a cross symbol if its switch is on) has no up / down split in the code; listed in unused. Its direction could be read from ma1 versus ma2 by the lead."],
    "unused": [_u("ma_cross", "the two averages cross in either direction (one flag, drawn as a cross symbol if its switch is on); no buy / sell split in the code"),
               _u("ma1_color", "colour state of ma1: equals ma_dir at the default (colouring switch on), 0 when the switch is off"),
               _u("ma2_color", "colour of the second average, which the script takes from the FIRST average's slope: equals ma_dir at the default")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 10 cm_slingshot
ROLES["cm_slingshot"] = {
    "title": "Sling Shot: two EMAs (62 / 38, fixed), trend by their order, pullback and conservative entry marks",
    "direction": [_d("trend", 1, -1, 0, "up while the fast EMA is at or above the slow EMA, down while below, 0 if undefined")],
    "signal": [
        _s("aggressive pullback", "pullback_up", "pullback_dn", "up = fast above slow and close below the fast EMA (bar highlight, alert to a possible long); down = mirror"),
        _s("conservative entry", "entry_up", "entry_dn", "up = fast above slow, previous close below the fast EMA and this close above it (arrow, optional letter B); down = mirror (optional letter S)"),
    ],
    "zone": [
        _z("fast EMA", ["ema_fast"], {"pullback_up": "pullback_up", "pullback_dn": "pullback_dn", "entry_up": "entry_up", "entry_dn": "entry_dn"}, "all marks of the script are tests of price against this line", "moving_average_line"),
        _z("slow EMA", ["ema_slow"], {}, "the thick line; no mark of its own", "moving_average_line"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("both EMAs are empty until their length of closes exists; the first value is the plain average of those closes (fast 38: first value on bar 37; slow 62: first value on bar 61); the trend needs both, so the start is the slow length",
                  "slow_len - 1 (62 - 1; the fast EMA starts on bar 37)", 61, ["ema_slow", "ema_fast", "trend"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["The two EMA lengths are fixed in the script (not inputs).",
              "The letters B / S are off by default; letter_b_level / letter_s_level exist on every entry bar regardless.",
              "The 'only choose one' input of the script is never read."],
    "unused": [_u("ma_state", "line colour state: equals trend except on exact equality of the two EMAs, where it is 0; both are 0 while either EMA is still empty (bars 0 to 60); colour only")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 11 nw_rqk
ROLES["nw_rqk"] = {
    "title": "Nadaraya-Watson rational-quadratic kernel estimate of the close, coloured by slope or by a crossing with a second, narrower estimate",
    "direction": [
        _d("rate_state", 1, -1, 0, "colour by slope (the script's default colouring): up while the estimate is above its value one bar back, down otherwise; 0 while undefined"),
        _d("cross_state", 1, -1, 0, "colour by crossing (script option 'smooth colours', default off): up while the narrow estimate is above the main one, down otherwise; 0 while undefined"),
    ],
    "signal": [
        _s("slope turns (colour change)", "bullish_change", "bearish_change", "bullish = slope turns up (rising now, falling one bar ago); bearish = turns down. These are the script's colour-change alerts at the default colouring"),
        _s("estimate crossing (smooth-colour mode)", "bullish_cross", "bearish_cross", "bullish = narrow estimate crosses over the main one; bearish = crosses under. These are the script's colour-change alerts when 'smooth colours' is on"),
    ],
    "zone": [_z("kernel estimate", ["yhat1"], {}, "the plotted line, a smoothed price curve; the script marks nothing at it", "moving_average_line")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the estimate sums the current and the previous start_bar+1 bars; any missing bar makes it undefined, so it exists from bar start_bar+1 (index 26), independent of the loaded history length; the slope events need three consecutive values",
                  "start_bar + 1", 26, ["yhat1", "yhat2", "rate_state", "cross_state"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["The script's two alert variables are named opposite to what they hold; the keys alert_turn_bearish / alert_turn_bullish follow the alert's meaning. alert_stream (a value, not an event) has the sign reversed (-1 on the bullish alert, +1 on the bearish): do not read it as the new direction.",
              "At the default colouring alert_turn_bullish equals bullish_change and alert_turn_bearish equals bearish_change; in smooth mode they equal the cross events (checked for the default only)."],
    "unused": [_u("trend", "colour state of the chosen mode: equals rate_state at the default (smooth_colors False) and cross_state if smooth_colors is True"),
               _u("alert_turn_bearish", "identical to bearish_change at the default colouring (equals bearish_cross in smooth mode)"),
               _u("alert_turn_bullish", "identical to bullish_change at the default colouring (equals bullish_cross in smooth mode)")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 12 zlma_levels
ROLES["zlma_levels"] = {
    "title": "Zero-Lag MA Trend Levels: zero-lag average against an EMA, a box at every cross, retest arrows",
    "direction": [
        _d("zlma_dir", 1, -1, 0, "colour of the zero-lag line: up if above its value 3 bars back, down if below, 0 if equal or undefined"),
        _d("ema_state", 1, -1, None, "colour of the EMA line and fill: up while the EMA is below the zero-lag line, down otherwise (no third state)"),
        _d("box_side", 1, -1, 0, "side of the latest box: up box after an up cross, down box after a down cross, 0 before the first one"),
    ],
    "signal": [
        _s("zero-lag line crosses the EMA", "signal_up", "signal_dn", "up = zero-lag line crosses over the EMA (diamond, new box); down = crosses under"),
        _s("retest arrow", "retest_up", "retest_dn", "up = low crosses over the box top, no cross on this or the previous bar, EMA below the zero-lag line; down = high crosses under the box bottom, EMA above. Drawn on the previous bar, event kept on the creating bar"),
    ],
    "zone": [
        _z("zero-lag line", ["zlma"], {}, "the plotted line", "moving_average_line"),
        _z("EMA line", ["ema"], {}, "the plotted line", "moving_average_line"),
        _z("trend box", ["box_top", "box_bottom"], {"retest_up": "retest_up", "retest_dn": "retest_dn"},
           "up box: from zero-lag value down by ATR(200); down box: from zero-lag value up by ATR(200); held until the next cross; the script's own retest arrows are tests against these edges", "box"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the box height is ATR(200), first value on bar 199 (the slowest component); the EMA is empty until `length` values exist (first value on bar length-1 = 14, the plain average of the first 15 closes); the zero-lag average is an EMA of a series that starts on bar 14, so it starts on bar 2 * (length-1) = 28; its colour needs the value 3 bars back (bar 31); a cross before bar 199 gives a box with one undefined edge",
                  "max(atr_len - 1, 2 * (length - 1) + 3)", 199, ["zlma", "ema", "atr_level", "zlma_dir"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["Switch show_levels (default on) gates the box and the retest arrows; off gives neither.",
              "In the original the retest conditions live in a local scope; the output-only copy recomputes them (a mismatch there is first a question of the copy).",
              "Before the ATR exists a box has one undefined edge (up box: bottom; down box: top).",
              "ema_state reads -1 (down) on every bar where the EMA or the zero-lag line is still empty (bars 0 to 27 at length 15), because a comparison with an empty value is false; it is a real state only from the first bar where both exist."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 13 tma_overlay
ROLES["tma_overlay"] = {
    "title": "TMA overlay: four smoothed averages (21 / 50 / 100 / 200), trend fill by EMA(2) vs the 200, three-bar strike and engulfing marks, session shading",
    "direction": [_d("trend_fill", 1, -1, 0, "fill colour: up while EMA(2) is above the 200 average, down while below, 0 if equal or undefined")],
    "signal": [
        _s("three-bar strike", "strike_bull", "strike_bear", "bullish = three closes below their opens (3, 2, 1 bars back) and this close above the open one bar back; bearish = mirror"),
        _s("engulfing candle (also alerts)", "engulf_bull", "engulf_bear", "bullish = open at or below the previous close and below the previous open, close above the previous open; bearish = mirror"),
    ],
    "zone": [
        _z("smoothed average 21", ["smma_21"], {}, "white line", "moving_average_line"),
        _z("smoothed average 50", ["smma_50"], {}, "green line", "moving_average_line"),
        _z("smoothed average 100", ["smma_100"], {}, "yellow line (the script has a switch to hide it, default on)", "moving_average_line"),
        _z("smoothed average 200", ["smma_200"], {}, "red line", "moving_average_line"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no restriction in the code; the two session flags are only meaningful on intraday bars (on daily bars they are 0 almost everywhere)"),
    "warmup": _wu("each smoothed average starts with a simple-average seed on bar len-1, then recurses; the slowest (200) starts on bar 199 and also defines the trend fill; the invisible EMA(2) is empty on bar 0 and starts on bar 1 (plain average of the first two closes), so it does not delay the fill",
                  "len4 - 1", 199, ["smma_21", "smma_50", "smma_100", "smma_200", "trend_fill"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["session_analysis / session_main are TIME windows (kind value, 1 inside the shaded session in the local time of the chosen zone, default America/Chicago), not price levels; they are not counted as zones.",
              "QUESTION: the rebuild's own output description tags session_analysis / session_main 'zone role (time filter)'; the lead decides whether a time filter belongs in the zone count (not counted here). Also: should the four averages count as four zones or as one ribbon?",
              "The session flags need bar open times as true UTC seconds and the platform's time-zone rules; if the project's time stamps are broker time, the flags must not be used until the offset is known.",
              "ema_2 is an invisible line used only for the fill; not listed as a zone.",
              "The averages and the 21 / 50 / 100 / 200 lengths are fixed in the script."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 14 ml_adaptive_st
ROLES["ml_adaptive_st"] = {
    "title": "ML Adaptive SuperTrend: supertrend whose ATR is replaced by the nearest of three volatility centres found by clustering the last train_len ATR values",
    "direction": [_d("trend", 1, -1, None, "up-trend / down-trend (the script's own value is the reverse sign: -1 up, +1 down); never undefined")],
    "signal": [_s("trend shift (mark and alert)", "buy", "sell", "buy = up-trend begins (green mark); sell = down-trend begins (red mark)")],
    "zone": [_z("supertrend line", ["up_line", "dn_line"], {"flip_up": "buy", "flip_down": "sell"},
                "lower band in an up-trend (plotted where the close is above the line), upper band in a down-trend; st_line holds the line on every bar", "trailing_band")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the clustering window needs train_len ATR values and the ATR starts on bar atr_len-1; the highest / lowest ATR over the window is undefined until bar atr_len-1+train_len-1, so the centre, the bands and everything after are undefined before that",
                  "atr_len - 1 + train_len - 1", 108, ["atr", "atr_max", "atr_min", "assigned_centroid"]),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["The script imports a platform library under the name of the built-in namespace and calls five functions with that prefix; the rebuild treats them as the built-ins (open point; the library source is not held).",
              "The line has a ratchet memory that never forgets, so a different first loaded bar can shift the line for a long time.",
              "Volatility-regime alerts (cluster changes to high / medium / low) are listed in unused: they are regime marks, not buy / sell marks. The low-volatility alert is declared twice in the source."],
    "unused": [_u("dir_raw", "the script's own direction value: exactly the reverse sign of trend (checked)"),
               _u("vol_high_alert", "volatility-regime change (cluster became the high one); not directional"),
               _u("vol_mid_alert", "volatility-regime change (medium); not directional"),
               _u("vol_low_alert", "volatility-regime change (low); not directional")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 15 ai_st_knn
ROLES["ai_st_knn"] = {
    "title": "AI SuperTrend (k-nearest-neighbour vote on four normalised features decides which SuperTrend flips are confirmed)",
    "direction": [
        _d("major_side", 1, -1, 0, "lasting AI-confirmed state (the plotted up / down lines): changes only on a confirmed flip or a raw probability signal; 0 until the first confirmation"),
        _d("trend", 1, -1, None, "state of the built-in SuperTrend (up = its direction value -1)"),
    ],
    "signal": [
        _s("major (AI-confirmed) mark and alerts", "major_long", "major_short", "long = major_side turns above 0; short = turns below 0 (a jump from short to long gives only the long mark)"),
        _s("SuperTrend flip circle", "st_long_mark", "st_short_mark", "long = built-in SuperTrend turns up; short = turns down (circle at the line, drawn whether or not the vote confirms it)"),
    ],
    "zone": [_z("SuperTrend line (plotted by major side)", ["up_line", "dn_line"], {"st_flip_up": "st_long_mark", "st_flip_down": "st_short_mark"},
                "the built-in SuperTrend line (st_line, every bar) shown only where major_side is up (up_line) or down (dn_line)", "trailing_band")],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("features are normalised over norm_window bars twice in a row (z-score of each feature, then of the combined components), plus the lengths of the features themselves; the vote itself starts after norm_window+stride bars, but a component first exists only at 2*norm_window + 2*stride + max(rsi_len + signal_len, chop_len) (pc3 is the last one). The 101 stored samples all hold a component only about 1000 bars later (open points)",
                  "2 * norm_window + 2 * stride + max(rsi_len + signal_len, chop_len)", 2050, ["st_line", "pc1", "pc2", "pc3", "pc4"],
                  extra={"measured_first_probability": {"EURUSD D1": 2155, "XAUUSD H4": 2164, "NAS100 H1": 2151}}),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["measured_first_probability = first bar with prob_up + prob_down > 0 (the vote produced a probability), measured in the same run.",
              "QUESTION: last_signal_dir (direction of the last gated probability signal, internal gate state) and bar_bias (+1 when prob_up > prob_down, else -1: the bar-colour side) are lasting up / down states of kind side; left in unused until the lead says whether they are direction tests.",
              "QUESTION: raw_long / raw_short (probability crosses the threshold, before the gate) and long_signal / short_signal (after the gate) are internal flags that the script does not plot; left in unused. major_long / major_short are the script's alerts and marks.",
              "The up / down lines follow major_side, not the built-in SuperTrend direction, so they appear only after the first confirmation."],
    "unused": [_u("last_signal_dir", "internal gate state (direction of the last accepted probability signal): question for the lead"),
               _u("target", "training label of the bar (reverse of the SuperTrend direction, 0 if the direction was not constant over six bars): not a direction of the market"),
               _u("bar_bias", "bar-colour side from the vote (+1 if prob_up > prob_down, else -1): question for the lead"),
               _u("raw_long", "internal flag, not plotted: probability crossed the threshold before the last-direction gate"),
               _u("raw_short", "internal flag, not plotted: mirror"),
               _u("long_signal", "internal flag after the gate, not plotted by the script"),
               _u("short_signal", "internal flag after the gate, not plotted by the script")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 16 ml_nn_engine
ROLES["ml_nn_engine"] = {
    "title": "ML Neural Network Engine: online-trained small network blended with a fixed structural score gives a bull probability; a long / cash state machine",
    "direction": [_d("model_long", 1, None, 0, "confirmed position state: 1 = long, 0 = cash (flat, not short); the script's variable starts long")],
    "signal": [_s("long entry pulse", "long_entry", None, "cash to long transition (long pulse mark and alert). The script has no sell mark: the opposite transition is the move to cash, listed in own_exit")],
    "zone": [
        _z("halo band", ["halo_upper", "halo_lower"], {"long_pulse": "long_entry", "cash_pulse": "cash_exit"},
           "EMA34 plus / minus a width that grows with confidence and risk; the long pulse circle is drawn at the lower edge, the cash pulse at the upper edge", "price_band"),
        _z("neural axis (EMA 34)", ["axis"], {}, "plotted line, coloured by state", "moving_average_line"),
        _z("structure line EMA 120", ["ema120"], {}, "optional structure line; also part of the exit / entry / crisis conditions", "moving_average_line"),
        _z("structure line EMA 250", ["ema250"], {}, "optional structure line; part of the exit condition", "moving_average_line"),
    ],
    "own_levels": {},
    "own_exit": [_x("move to cash", ["cash_exit"], "long to cash transition (cash pulse mark and alert); also forced at once by a crisis alarm")],
    "bar_sizes": _bars("daily only", "the script stops with a runtime error on any chart that is not a one-day chart; the rebuild raises RuntimeError unless enforce_daily=False (then it runs on any bar size and all lengths become bar counts, not days)"),
    "warmup": _wu("the features are ready from bar 14 (the RSI slope), but the level feature (EMA21 minus EMA55 over ATR) reads 0 until EMA55 exists (bar 54); the network is trained from bar norm_len + horizon + 60 + 1 = 169 on (one step per bar, weights from fixed start values, never reset); its weight in the blend ramps with the number of resolved samples until `warm` samples (150) are resolved, so the model changes for a few hundred bars; before 169 the probability comes from the structural score only. Every EMA line is empty until its length exists: EMA34 (axis, halo) from bar 33, EMA120 from bar 119, EMA250 from bar 249; the exit rule (close below EMA120 and EMA250) can only hold from bar 249 (a crisis can force cash earlier), so the start-up end is the slowest EMA, not the network",
                  "max(norm_len + horizon + 60 + 1 [first training bar, 169], 250 - 1 [slowest EMA line, 249]); full network weight after `warm` resolved samples more", 249, ["bull_prob", "live_skill", "halo_upper", "ema120", "ema250"],
                  extra={"measured_first_resolved_150": {"EURUSD D1": 318, "XAUUSD H4": 318, "NAS100 H1": 318}}),
    "uses_volume": _vol(True, ["f_pressure", "neural_out", "combined", "bull_prob", "neural_risk", "live_skill", "neural_influence", "confidence", "raw_entry", "raw_exit", "model_long", "watch", "display_state",
                               "long_entry", "cash_exit", "entry_count", "exit_count", "halo_upper", "halo_lower", "long_pulse_level", "cash_pulse_level", "model_equity", "model_max_dd"],
                        "one of the six network features (candle pressure) is the body share times the relative volume, so everything downstream of the network depends on volume (tick volume here, the platform's volume on the chart). Not downstream: axis, ema120, ema250, return10, drawdown63, vol_ratio, fast_drop_thr, structural, the crisis legs / alarm / alert"),
    "not_available": [],
    "notes": ["Measured with enforce_daily=False on XAUUSD H4 and NAS100 H1 (daily-only refusal switched off); EURUSD D1 with the default.",
              "model_equity / hold_equity / model_max_dd / hold_max_dd are the script's own audit display (data-window plots), not a result of ours; no performance statement is made from them.",
              "QUESTION: watch (1 while long and (raw exit or risk >= 0.55)) is a lasting state of kind side but a warning, not a direction; left in unused.",
              "QUESTION: crisis_alarm / crisis_alert / crisis_fast_leg / crisis_slow_leg (stress marks that force cash) and raw_entry / raw_exit (unconfirmed conditions) are not buy / sell marks; left in unused.",
              "The learned state depends on the first bar of history (no reset), so values depend on where the data start."],
    "unused": [_u("watch", "warning flag while long (not a direction): question for the lead"),
               _u("crisis_alarm", "risk filter state (background colour; forces cash): not a buy / sell mark"),
               _u("crisis_alert", "start of a crisis stress (alert): not a buy / sell mark"),
               _u("crisis_fast_leg", "first leg of the crisis condition (fast drop with high ATR ratio): part of the filter"),
               _u("crisis_slow_leg", "second leg of the crisis condition (deep drawdown below EMA120 with high ATR ratio): part of the filter"),
               _u("raw_entry", "unconfirmed entry condition (needs several confirmations before long_entry): not a mark"),
               _u("raw_exit", "unconfirmed exit condition: not a mark")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 17 pro_scalper
ROLES["pro_scalper"] = {
    "title": "Pro Scalper: composite oscillator (trend, momentum, volatility, volume) against dynamic thresholds; early and strong buy / sell states",
    "direction": [
        _d("trend_hma", 1, -1, 0, "local Hull trend: up while the close is above the Hull average, down while below, 0 if equal or not yet defined"),
        _d("signal_side", 1, -1, 0, "side of the active signal (any buy = up, any sell = down, none = 0); a lasting state"),
        _d("strong_side", 1, -1, 0, "side of the active STRONG signal only (strong buy = up, strong sell = down, otherwise 0); a lasting state"),
    ],
    "signal": [
        _s("strong signal (latched; default mode)", "lat_strong_buy", "lat_strong_sell", "triangle drawn on EVERY bar while the latched strong state holds (a lasting mark, not a one-bar mark)", "LASTING"),
        _s("early signal (latched; default mode)", "lat_early_buy", "lat_early_sell", "diamond drawn on EVERY bar while the latched early state holds (lasting mark)", "LASTING"),
        _s("strong signal, first bar (onset of the latched state)", "strong_buy_start", "strong_sell_start", "first bar on which the active signal becomes strong buy / strong sell; made by the rebuild author, not a source mark", "DERIVED"),
        _s("early signal, first bar (onset of the latched state)", "early_buy_start", "early_sell_start", "first bar on which the active signal becomes early buy / early sell; made by the rebuild author", "DERIVED"),
        _s("strong signal, immediate (only when latching is off)", "imm_strong_buy", "imm_strong_sell", "circle on the bar where the strong condition holds; never plotted with the published defaults (latching on), so empty at the defaults", "EMPTY_AT_DEFAULTS"),
        _s("early signal, immediate (only when latching is off)", "imm_early_buy", "imm_early_sell", "cross on the bar where the early condition holds; empty at the defaults", "EMPTY_AT_DEFAULTS"),
    ],
    "zone": [],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no condition with the default settings (the optional higher-time-frame filter, which needs a chart size below its own, is off)"),
    "warmup": _wu("the dynamic thresholds use the standard deviation of the oscillator over osc_lookback bars, so they (and therefore every strong signal) start on bar osc_lookback-1; ADX and momentum start on bar 27, the Hull trend on bar 24; early signals can come from bar 27. The EMA parts start on their own bars (EMA empty until its length exists): the dashboard signal line (EMA 7 of the 13-bar RSI) on bar 19, the MACD line (EMA 12 minus EMA 26) on bar 25, the MACD signal (EMA 9 of it) on bar 33; they feed no signal at the defaults (the MACD filter is off) and all lie before bar 49",
                  "osc_lookback - 1", 49, ["dyn_upper", "dyn_lower", "adj_upper", "adj_lower", "adx", "momentum", "trend_hma"]),
    "uses_volume": _vol(True, ["vol_norm", "osc", "dyn_upper", "dyn_lower", "adj_upper", "adj_lower", "hyst_gap", "state_code", "signal_code", "active_mask", "signal_side", "strong_side",
                               "lat_strong_buy", "lat_strong_sell", "lat_early_buy", "lat_early_sell", "cond_strong_buy", "cond_strong_sell", "cond_early_buy", "cond_early_sell",
                               "strong_buy_start", "strong_sell_start", "early_buy_start", "early_sell_start", "imm_strong_buy", "imm_strong_sell", "imm_early_buy", "imm_early_sell"],
                        "the volume component (weight 0.2, on-balance volume normalised over 50 bars) enters the oscillator; thresholds, hysteresis and every signal follow. Tick volume differs from the platform's volume"),
    "not_available": ["use_htf=True (higher-time-frame trend filter for strong signals): raises NotImplementedError"],
    "notes": ["No exit or outcome mark exists in the source.",
              "The latched marks are drawn on every bar of the state; the one-bar events are the rebuild author's *_start keys (DERIVED).",
              "dyn_upper / dyn_lower / adj_* are levels on the OSCILLATOR scale (about -100..100), not price levels: no price zone exists, zone is empty.",
              "The strong / early states move between neutral, early and strong in the way described in the open points (a strong state only goes to the opposite or an early state).",
              "Buy and sell states of the same strength are paired by the script's own plot pairs (same shape, opposite colour)."],
    "unused": [_u("htf_trend", "always 0 with the defaults (higher-time-frame filter off)"),
               _u("cond_strong_buy", "strong-buy condition before latching; not plotted (the plotted marks are imm_* and lat_*)"),
               _u("cond_strong_sell", "strong-sell condition before latching; not plotted"),
               _u("cond_early_buy", "early-buy condition before latching; not plotted"),
               _u("cond_early_sell", "early-sell condition before latching; not plotted")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 18 pattern_scan
ROLES["pattern_scan"] = {
    "title": "Pattern Scanner: double / triple tops and bottoms, head and shoulders, wedges found from confirmed pivots, with entry, stop and target lines",
    "direction": [],
    "signal": [
        _s("any bullish / any bearish pattern (plotted triangles and alerts)", "bull_signal", "bear_signal", "bullish = any of the four bullish patterns completes on this bar; bearish = any of the four bearish patterns"),
        _s("double bottom / double top", "pat_db", "pat_dt", "pairing by mirror name (the script treats them as the matching bullish and bearish pattern); see question", "PAIRED_BY_NAME"),
        _s("triple bottom / triple top", "pat_tb", "pat_tt", "pairing by mirror name", "PAIRED_BY_NAME"),
        _s("inverse head and shoulders / head and shoulders", "pat_ihs", "pat_hs", "pairing by mirror name", "PAIRED_BY_NAME"),
        _s("falling wedge / rising wedge", "pat_wf", "pat_wr", "pairing by mirror name", "PAIRED_BY_NAME"),
    ],
    "zone": [
        _z("bearish neckline and retest level", ["bear_entry", "bear_retest"], {"breakout": "bear_signal"}, "neckline = breakout level on the signal bar only; retest level = neckline plus an ATR offset (drawn only if its option is on, always computed)", "setup_level"),
        _z("bullish neckline and retest level", ["bull_entry", "bull_retest"], {"breakout": "bull_signal"}, "neckline on the signal bar only; retest level = neckline minus an ATR offset", "setup_level"),
    ],
    "own_levels": {"entry": ["bear_entry", "bull_entry"], "stop": ["bear_stop_adj", "bull_stop_adj", "bear_stop", "bull_stop"], "target": ["bear_target", "bear_target2", "bull_target", "bull_target2"]},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("every test compares with the ATR(14), first value on bar 13; pivots (pivot_left bars each side) are confirmed pivot_right bars late and the pattern needs several of them, so the first pattern comes much later; the cooldown does not delay the first signal",
                  "max(14 - 1, pivot_left + pivot_right)", 13, ["atr"]),
    "uses_volume": _vol(False, [], "only with the optional volume filter (use_vol, default off)"),
    "not_available": [],
    "notes": ["Levels exist only on the signal bar (the original keeps the drawn lines for 25 bars afterwards); hold them downstream if needed.",
              "If two patterns of the same direction complete on one bar the numeric levels belong to the first in the script's alert order (an assumption of the port); all eight pattern events stay exact.",
              "QUESTION: the script pairs only 'any bearish' with 'any bullish'. The four per-pattern pairs use the mirror names (flag PAIRED_BY_NAME); the lead decides whether they count as separate signal tests or as parts of the first pair.",
              "pivot_high_mark / pivot_low_mark exist only with the show-pivots option (default off) and are empty by default; piv_high / piv_low are the pivot prices on the confirming bar."],
    "unused": [_u("pivot_high_mark", "optional pivot dots (show_piv, default off): empty at the defaults; not buy / sell marks"),
               _u("pivot_low_mark", "optional pivot dots (show_piv, default off)")],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 19 sr_logreg
ROLES["sr_logreg"] = {
    "title": "Support / Resistance by logistic regression: every confirmed pivot is scored; levels above a score threshold are tracked until broken; retest and break alerts",
    "direction": [],
    "signal": [],
    "zone": [
        _z("regression support levels (summary of the open list)", ["sup_near", "sup_far"], {"support_born": "sup_new", "support_retest": "sup_retest", "support_break": "sup_break"},
           "sup_near = highest still-open support (nearest below price), sup_far = lowest; the script keeps an unbounded list of lines, the two keys are summaries", "pivot_level", "DERIVED"),
        _z("regression resistance levels (summary of the open list)", ["res_near", "res_far"], {"resistance_born": "res_new", "resistance_retest": "res_retest", "resistance_break": "res_break"},
           "res_near = lowest still-open resistance (nearest above price), res_far = highest", "pivot_level", "DERIVED"),
    ],
    "own_levels": {},
    "own_exit": [],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("the first pivot is confirmed pivot_len bars after its bar (earliest bar 2*pivot_len); every pivot is scored by a model trained one pass in creation order on ALL pivots since the first loaded bar (weights restart for every new pivot), so scores and levels depend on how much history is loaded",
                  "2 * pivot_len", 28, ["pivot_high", "pivot_low"], agg="min"),
    "uses_volume": _vol(False),
    "not_available": [],
    "notes": ["The script has no lasting trend state and no buy / sell marks: direction and signal are empty. Its marks are retests and breaks of levels (zone role); they are listed as zone events.",
              "QUESTION: may support retest / resistance retest be read as buy / sell? No mapping is made here (signal is empty).",
              "sup_near / sup_far / res_near / res_far / sup_open_n / res_open_n are DERIVED summaries of the script's line list (the script has no fixed slots); res_score_all / sup_score_all (score of every pivot) are not available in the output-only copy.",
              "pivot_high / pivot_low carry the price of EVERY confirmed pivot on its confirming bar (the level of each potential line); the script's own retest / break marks exist only for regression pivots.",
              "A retest or break flag is true on a closed bar only; an equal close at a touched support counts as a break (strict 'close above' test).",
              "The chart hides levels more than 7 ATR from the LAST close; that rule uses the last bar and is not applied to the per-bar outputs.",
              "START-UP DISAGREEMENT (formula vs measured): bars_default 28 (= 2 * pivot_len) is the earliest bar on which a pivot can be confirmed; the first confirmed pivot of either kind was measured at bar 38 (EURUSD D1), 42 (XAUUSD H4) and 42 (NAS100 H1): first occurrence in the market, not a start-up rule. First open support / resistance level (score above threshold): see sup_open_n / res_open_n (support 378 / 573 / 71, resistance 53 / 42 / 56)."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 20 ict_turtle
ROLES["ict_turtle"] = {
    "title": "ICT Turtle Soup: range of the higher bar size frozen at a setup, break of the range (liquidity grab), structure-shift entry with stop and target, own trade tracking",
    "direction": [
        _d("pos_side", 1, -1, 0, "own trade open: long or short from the entry bar until its exit; 0 otherwise (the script's own trade state, not an independent view)"),
        _d("plan_side", 1, -1, 0, "side of the setup after its range break, from the break until the setup ends; 0 while waiting for the break or if none"),
    ],
    "signal": [_s("entry (mark and alert tick)", "buy", "sell", "long entry / short entry taken on this bar")],
    "zone": [
        _z("frozen range", ["range_high", "range_low"], {"high_break": "grab_buyside", "low_break": "grab_sellside"},
           "highest high / lowest low over the number of chart bars that make up the higher bar size, frozen when the setup is created; the script's break marks are the liquidity-grab circles", "box"),
        _z("swept level and liquidity box", ["liq_level", "liq_top", "liq_bottom"], {}, "the range edge that was broken, with a box of half height ATR/3 (the script's box is an option, off by default)", "box"),
    ],
    "own_levels": {"entry": ["entry_price"], "stop": ["sl_level"], "target": ["tp_level"]},
    "own_exit": [_x("take profit / stop loss ticks", ["tp_tick", "sl_tick"], "outcome of the own trade (can both be true on one bar; the stop then overrides)"),
                 _x("outcome marks on the chart", ["mark_tp_top", "mark_tp_bottom", "mark_sl_top", "mark_sl_bottom"], "mark_tp_top / mark_sl_bottom = a long trade ended on target / stop; mark_tp_bottom / mark_sl_top = a short trade ended on target / stop; the target mark is not drawn if the stop also hit"),
                 _x("exit price", ["exit_price"], "the script's exit price on the exit bar (line)")],
    "bar_sizes": _bars("only bar sizes below the higher bar size (60 minutes by default), i.e. below 60 minutes",
                       "the range is built from N = higher size / chart size chart bars and the original stops with a runtime error unless the chart size is below the higher size; the rebuild raises ValueError. With the default 60 minutes none of H1, H4, D1 works"),
    "warmup": _wu("(1) the range needs N = higher_tf / chart_tf bars before it exists; (2) all logic runs only on the last `window_bars` (4900) bars of the chart; the first setup freezes the range of the first window bar, so if the window starts where the range is still undefined (window covers bar 0) the setup never leaves the waiting state and NO signal ever appears; counters restart at the window start",
                  "window_bars + N - 1, where N = higher_tf_minutes / chart_tf_minutes", 4900,
                  ["state_code"], extra={"window_start_measured": {"EURUSD D1": 3518, "XAUUSD H4": 0, "NAS100 H1": 11939}, "window_start_formula": "len(bars) - window_bars (0 if the window covers bar 0)"}),
    "uses_volume": _vol(False),
    "not_available": ["higher_tf_minutes not larger than the chart bar size: raises ValueError (as the original stops)"],
    "notes": ["TEST SETTING window_from=first_ready: the window starts on the first bar on which the N-bar range, the swing extreme and the ATR exist (bar max(N-1, mss_len, atr_len-1)); nothing else of the logic changes. CAUTION: the published window with from_bar0=True (or a window that covers bar 0) freezes the undefined range of bar 0 in the first setup, which then never leaves the waiting state: nothing is ever marked.",
              "MEASURED WITH NON-DEFAULT HIGHER BAR SIZE (the default 60 minutes is not larger than any of H1, H4, D1): D1 with 10080 minutes (one week, N = 7), H4 with 1440 (one day, N = 6), H1 with 240 (4 hours, N = 4); chart size passed as tf_minutes 1440 / 240 / 60.",
              "XAUUSD H4 has only 4453 bars, fewer than the 4900-bar window: the window covers bar 0, the range is undefined there, and with the published window NO signal and no range ever appears (measured: all event keys never true, range keys never defined). A measurement with window_bars = length - 400 (NOT the default) gave first events at bar 455 (buy) and 528 (sell) on that pair; this is only to show the start-up and is not the default behaviour.",
              "EURUSD D1 and NAS100 H1 have more than 4900 bars, so their window starts at len - 4900 (3518 and 11939) and the first state appears there. bars_default (4900) is a history length (window + N - 1), the measured value is the index where the window starts.",
              "The script's alert conditions are gated by 'not the initial run'; buy / sell / tp_tick / sl_tick here are the ticks themselves (what the chart marks show).",
              "QUESTION: pos_side / plan_side are the script's own trade tracking (they follow its own entry and exit rules); listed as direction because the rebuild's own output description tags them 'Direction'. The lead decides whether they are direction tests.",
              "QUESTION: grab_buyside / grab_sellside (the range high / low is broken) are tagged 'Signal' in the rebuild's output description, but the script marks them as range breaks and the traded side after a break depends on the entry method (adaptive method: win / loss counters); listed as zone events, not as a buy / sell pair.",
              "The entry side after a range break depends on win / loss counters (high_breaks, low_breaks) in the adaptive entry method; the default method is 'Classic'."],
    "unused": [],
}

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- 21 ict_unicorn
ROLES["ict_unicorn"] = {
    "title": "ICT Unicorn: breaker block overlapping a fair value gap gives a setup; optional retracement wait; entry with stop and target; own trade tracking",
    "direction": [
        _d("pos_side", 1, -1, 0, "own trade open: long or short from the entry bar until its exit; 0 otherwise (the script's own trade state)"),
        _d("plan_side", 1, -1, 0, "direction of the setup from the overlap bar until it ends (retracement wait, enter, entry taken); 0 otherwise"),
    ],
    "signal": [
        _s("entry (mark and alert tick)", "buy", "sell", "long entry / short entry taken on this bar"),
        _s("overlap found (setup formed, earlier than the entry)", "overlap_bull", "overlap_bear", "bullish / bearish overlap of a breaker block and a fair value gap on this bar; valid for require_retracement False only"),
    ],
    "zone": [
        _z("fair value gap of the setup", ["fvg_top", "fvg_bottom"], {"gap_born_bull": "fvg_bull_new", "gap_born_bear": "fvg_bear_new"}, "edges of the gap matched by the current setup, from the overlap bar on; the script draws it only for setups that entered", "box"),
        _z("breaker block of the setup", ["bb_top", "bb_bottom"], {"block_became_breaker_bull": "bb_bull_new", "block_became_breaker_bear": "bb_bear_new"}, "edges of the matched breaker block, from the overlap bar on", "box"),
    ],
    "own_levels": {"entry": ["entry_price"], "stop": ["sl_level"], "target": ["tp_level"]},
    "own_exit": [_x("take profit / stop loss ticks", ["tp_tick", "sl_tick"], "outcome of the own trade (can both be true on one bar; the stop then overrides)"),
                 _x("outcome marks on the chart", ["mark_tp_top", "mark_tp_bottom", "mark_sl_top", "mark_sl_bottom"], "mark_tp_top / mark_sl_bottom = a long trade ended on target / stop; mark_tp_bottom / mark_sl_top = a short trade ended; the target mark is not drawn if the stop also hit"),
                 _x("exit price", ["exit_price"], "the script's exit price on the exit bar (line)")],
    "bar_sizes": _bars("any", "no time or bar-size condition in the code"),
    "warmup": _wu("all lists and the setup run only on the last `window_bars` (3000) bars of the chart; stop and target use the lowest low / highest high of tpsl_len (100) bars and a 50-bar ATR, so an entry before those exist leaves stop and target undefined and the setup never ends (stuck): the chart needs more than window_bars + tpsl_len bars",
                  "window_bars + tpsl_len", 3100, ["state_code"],
                  extra={"window_start_measured": {"EURUSD D1": 5418, "XAUUSD H4": 1453, "NAS100 H1": 13839}, "window_start_formula": "len(bars) - window_bars (0 if the window covers bar 0)"}),
    "uses_volume": _vol(False),
    "not_available": ["the script's debug-only options (inverse fair value gaps, zone-combining and other filters that its normal dialog does not offer) are fixed at their defaults and not available as switches"],
    "notes": ["TEST SETTING window_from=first_ready: the window starts on the first bar on which swing, both ATRs, the third gap bar and (stop method Unicorn / Dynamic) the stop / target history exist; nothing else of the logic changes. CAUTION: with the published window and from_bar0=True an entry before the stop history exists gets an undefined stop and target and the setup stays stuck for good.",
              "Everything runs only on the last 3000 bars of the chart, so what is marked depends on the day the data end; with at most 3000 bars given the window is the whole series.",
              "The three standard pairs all have more than 3100 bars, so the stuck case does not arise there. bars_default (3100) is a history length, the measured value is the index where the window starts (len - 3000): 5418 / 1453 / 13839; first events follow later (first overlap 5486 / 2344 / 14166).",
              "On EURUSD D1 and NAS100 H1 no stop-loss tick / mark occurred in the window (sl_tick, mark_sl_top never true); on XAUUSD H4 mark_sl_bottom first appears at 3753.",
              "bb_bull_new / bb_bear_new are list-wide events that the output-only copy cannot read (constant false there).",
              "QUESTION: pos_side / plan_side are the script's own trade tracking; listed as direction because the rebuild's own output description tags pos_side 'Direction'. The lead decides whether they are direction tests.",
              "QUESTION: overlap_bull / overlap_bear (setup found, earlier than the entry) are tagged 'Signal' in the rebuild's output description and are listed as a second signal pair; the lead decides whether they count as marks besides buy / sell."],
    "unused": [],
}


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- measured first-defined index per output key
# Measured with compute() at the published defaults on harness.real_bars(symbol, bar size, 100000) for EURUSD D1, XAUUSD H4, NAS100 H1 (whole available length); values in the order of PAIRS; None = never defined / never true.
# Non-default calls: ml_nn_engine on XAUUSD H4 and NAS100 H1 with enforce_daily=False; ict_turtle with tf_minutes 1440 / 240 / 60 and higher_tf_minutes 10080 / 1440 / 240 (the default 60 is not larger than the chart sizes).
_MEAS = {
    'supertrend': {
        'trend': [0, 0, 0],
        'up_line': [9, 9, 9],
        'dn_line': [23, 125, 100],
        'up_band': [9, 9, 9],
        'dn_band': [9, 9, 9],
        'buy': [31, 138, 104],
        'sell': [23, 125, 100],
        'buy_label': [31, 138, 104],
        'sell_label': [23, 125, 100],
        'change': [23, 125, 100],
    },
    'chandelier': {
        'dir': [0, 0, 0],
        'long_stop_line': [31, 21, 21],
        'short_stop_line': [21, 125, 24],
        'long_stop': [21, 21, 21],
        'short_stop': [21, 21, 21],
        'buy': [31, 138, 41],
        'sell': [21, 125, 24],
        'buy_label': [31, 138, 41],
        'sell_label': [21, 125, 24],
        'change': [21, 125, 24],
    },
    'ut_bot': {
        'stop': [9, 9, 9],
        'pos': [11, 30, 23],
        'bar_state': [9, 9, 9],
        'buy': [13, 33, 30],
        'sell': [11, 30, 23],
    },
    'pivot_st': {
        'trend': [0, 0, 0],
        'trail': [9, 9, 9],
        'line_state': [1, 1, 1],
        'tup': [9, 9, 9],
        'tdown': [9, 9, 9],
        'center': [7, 6, 9],
        'ph': [9, 6, 9],
        'pl': [7, 10, 11],
        'ph_mark': [9, 6, 9],
        'pl_mark': [7, 10, 11],
        'resistance': [9, 6, 9],
        'support': [7, 10, 11],
        'buy': [37, 141, 41],
        'sell': [20, 126, 25],
        'buy_label': [37, 141, 41],
        'sell_label': [20, 126, 25],
        'change': [20, 126, 25],
    },
    'ott': {
        'mavg': [0, 0, 0],
        'ott': [0, 0, 0],
        'ott_line': [0, 0, 0],
        'ott2': [2, 2, 2],
        'ott3': [3, 3, 3],
        'mt': [0, 0, 0],
        'dir': [0, 0, 0],
        'ott_color': [0, 0, 0],
        'fill_state': [8, 8, 8],
        'ott_up': [10, 10, 10],
        'ott_down': [50, 34, 28],
        'ott_flip': [10, 10, 10],
        'line_buy': [8, 8, 8],
        'line_sell': [46, 31, 25],
        'line_cross': [8, 8, 8],
        'price_buy': [65, 33, 30],
        'price_sell': [42, 30, 24],
        'price_cross': [42, 30, 24],
    },
    'hull_suite': {
        'mhull': [60, 60, 60],
        'shull': [62, 62, 62],
        'hull_color': [0, 0, 0],
        'up': [74, 81, 98],
        'down': [85, 105, 65],
    },
    'ai_neural_trend': {
        'ai_line': [16, 16, 16],
        'trend_dir': [0, 0, 0],
        'buy': [28, 113, 32],
        'sell': [23, 109, 25],
        'volatility_ratio': [50, 50, 50],
        'is_choppy': [0, 0, 0],
        'ai_suggestion': [0, 0, 0],
    },
    'alphatrend': {
        'alphatrend': [14, 14, 14],
        'alphatrend_lag2': [16, 16, 16],
        'range_sma': [14, 14, 14],
        'flow_index': [13, 13, 13],
        'flow_up': [0, 0, 0],
        'trend': [16, 16, 16],
        'buy_cross': [17, 21, 32],
        'sell_cross': [23, 111, 79],
        'buy_label': [32, 115, 98],
        'sell_label': [42, 126, 119],
        'buy_label_level': [32, 115, 98],
        'sell_label_level': [42, 126, 119],
        'alert_buy': [32, 115, 98],
        'alert_sell': [42, 126, 119],
        'alert_buy_conf': [33, 116, 99],
        'alert_sell_conf': [43, 127, 120],
        'alert_price_cross': [18, 30, 70],
        'alert_candle_over': [27, 34, 72],
        'alert_candle_under': [19, 36, 77],
        'alert_price_cross_c': [19, 31, 71],
        'alert_candle_over_c': [28, 35, 73],
        'alert_candle_under_c': [20, 37, 78],
    },
    'cm_ultima': {
        'ma1': [19, 19, 19],
        'ma2': [49, 49, 49],
        'ma_dir': [21, 21, 21],
        'ma1_color': [21, 21, 21],
        'ma2_color': [21, 21, 21],
        'price_cross_up_1': [141, 63, 19],
        'price_cross_dn_1': [27, 58, 21],
        'price_cross_up_2': [76, 75, 85],
        'price_cross_dn_2': [157, 120, 99],
        'ma_cross': [57, 126, 88],
        'ma_cross_level': [57, 126, 88],
    },
    'cm_slingshot': {
        'ema_slow': [61, 61, 61],
        'ema_fast': [37, 37, 37],
        'trend': [61, 61, 61],
        'ma_state': [61, 61, 61],
        'pullback_up': [152, 109, 78],
        'pullback_dn': [74, 185, 149],
        'entry_up': [154, 112, 80],
        'entry_dn': [80, 191, 152],
        'letter_b_level': [154, 112, 80],
        'letter_s_level': [80, 191, 152],
    },
    'nw_rqk': {
        'yhat1': [26, 26, 26],
        'yhat2': [26, 26, 26],
        'trend': [26, 26, 26],
        'rate_state': [26, 26, 26],
        'cross_state': [26, 26, 26],
        'bullish_change': [28, 63, 32],
        'bearish_change': [29, 58, 70],
        'bullish_cross': [32, 67, 35],
        'bearish_cross': [47, 60, 76],
        'alert_turn_bearish': [29, 58, 70],
        'alert_turn_bullish': [28, 63, 32],
        'alert_stream': [0, 0, 0],
    },
    'zlma_levels': {
        'zlma': [28, 28, 28],
        'ema': [14, 14, 14],
        'zlma_dir': [31, 31, 31],
        'ema_state': [0, 0, 0],
        'signal_up': [36, 114, 35],
        'signal_dn': [46, 108, 79],
        'atr_level': [199, 199, 199],
        'box_top': [36, 114, 35],
        'box_bottom': [46, 108, 79],
        'box_side': [36, 108, 35],
        'retest_dn': [313, 125, 86],
        'retest_up': [126, 149, 38],
        'retest_dn_level': [313, 125, 86],
        'retest_up_level': [126, 149, 38],
    },
    'tma_overlay': {
        'smma_21': [20, 20, 20],
        'smma_50': [49, 49, 49],
        'smma_100': [99, 99, 99],
        'smma_200': [199, 199, 199],
        'ema_2': [1, 1, 1],
        'trend_fill': [199, 199, 199],
        'strike_bull': [14, 32, 27],
        'strike_bear': [47, 18, 68],
        'engulf_bull': [63, 15, 14],
        'engulf_bear': [161, 8, 12],
        'session_analysis': [0, 0, 0],
        'session_main': [0, 0, 0],
    },
    'ml_adaptive_st': {
        'trend': [0, 0, 0],
        'dir_raw': [0, 0, 0],
        'st_line': [0, 0, 0],
        'up_line': [0, 0, 0],
        'dn_line': [108, 108, 108],
        'buy': [118, 138, 151],
        'sell': [153, 164, 196],
        'vol_high_alert': [108, 255, 172],
        'vol_mid_alert': [168, 139, 151],
        'vol_low_alert': [216, 108, 108],
        'cluster': [0, 0, 0],
        'atr': [9, 9, 9],
        'assigned_centroid': [108, 108, 108],
        'centroid_high': [108, 108, 108],
        'centroid_mid': [108, 108, 108],
        'centroid_low': [108, 108, 108],
        'size_high': [0, 0, 0],
        'size_mid': [0, 0, 0],
        'size_low': [0, 0, 0],
        'iterations': [0, 0, 0],
        'atr_max': [108, 108, 108],
        'atr_min': [108, 108, 108],
    },
    'ai_st_knn': {
        'major_side': [2210, 2255, 2183],
        'trend': [0, 0, 0],
        'last_signal_dir': [2155, 2255, 2183],
        'target': [0, 0, 0],
        'bar_bias': [0, 0, 0],
        'major_long': [2418, 2255, 2183],
        'major_short': [2210, 2297, 2861],
        'st_long_mark': [14, 17, 32],
        'st_short_mark': [19, 103, 78],
        'raw_long': [2418, 2255, 2183],
        'raw_short': [2155, 2297, 2861],
        'long_signal': [2418, 2255, 2183],
        'short_signal': [2155, 2297, 2861],
        'st_line': [9, 9, 9],
        'up_line': [2418, 2255, 2183],
        'dn_line': [2210, 2297, 2861],
        'st_long_level': [14, 17, 32],
        'st_short_level': [19, 103, 78],
        'prob_up': [0, 0, 0],
        'prob_down': [0, 0, 0],
        'bar_conf': [0, 0, 0],
        'knn_count': [0, 0, 0],
        'pc1': [2030, 2030, 2030],
        'pc2': [2040, 2040, 2040],
        'pc3': [2050, 2050, 2050],
        'pc4': [2034, 2034, 2034],
    },
    'ml_nn_engine': {
        'model_long': [0, 0, 0],
        'watch': [90, 257, 910],
        'display_state': [0, 0, 0],
        'long_entry': [659, 474, 992],
        'cash_exit': [562, 423, 911],
        'crisis_alarm': [572, None, 11549],
        'crisis_alert': [572, None, 11549],
        'crisis_fast_leg': [None, None, 11549],
        'crisis_slow_leg': [572, None, None],
        'raw_entry': [33, 33, 35],
        'raw_exit': [561, 257, 910],
        'axis': [33, 33, 33],
        'halo_upper': [33, 33, 33],
        'halo_lower': [33, 33, 33],
        'long_pulse_level': [659, 474, 992],
        'cash_pulse_level': [562, 423, 911],
        'ema120': [119, 119, 119],
        'ema250': [249, 249, 249],
        'bull_prob': [14, 14, 14],
        'neural_risk': [14, 14, 14],
        'neural_out': [0, 0, 0],
        'combined': [14, 14, 14],
        'structural': [14, 14, 14],
        'live_skill': [169, 169, 169],
        'neural_influence': [0, 0, 0],
        'resolved_samples': [0, 0, 0],
        'confidence': [14, 14, 14],
        'entry_count': [0, 0, 0],
        'exit_count': [0, 0, 0],
        'entry_threshold': [0, 0, 0],
        'exit_threshold': [0, 0, 0],
        'entry_confirm_n': [0, 0, 0],
        'exit_confirm_n': [0, 0, 0],
        'return10': [0, 0, 0],
        'drawdown63': [0, 0, 0],
        'vol_ratio': [0, 0, 0],
        'fast_drop_thr': [0, 0, 0],
        'f_pressure': [0, 0, 0],
        'model_equity': [0, 0, 0],
        'hold_equity': [0, 0, 0],
        'model_max_dd': [0, 0, 0],
        'hold_max_dd': [0, 0, 0],
    },
    'pro_scalper': {
        'osc': [0, 0, 0],
        'dyn_upper': [49, 49, 49],
        'dyn_lower': [49, 49, 49],
        'ai_bias': [None, None, None],
        'adx': [27, 27, 27],
        'di_plus': [14, 14, 14],
        'di_minus': [14, 14, 14],
        'momentum': [27, 27, 27],
        'tdi_rsi': [13, 13, 13],
        'tdi_signal': [19, 19, 19],
        'vol_norm': [0, 0, 0],
        'macd_line': [25, 25, 25],
        'macd_signal': [33, 33, 33],
        'hyst_gap': [0, 0, 0],
        'adj_upper': [49, 49, 49],
        'adj_lower': [49, 49, 49],
        'norm_trend': [27, 27, 27],
        'norm_atr': [13, 13, 13],
        'vol_factor': [0, 0, 0],
        'trend_factor': [0, 0, 0],
        'state_code': [0, 0, 0],
        'signal_code': [0, 0, 0],
        'active_mask': [0, 0, 0],
        'trend_hma': [24, 24, 24],
        'htf_trend': [None, None, None],
        'signal_side': [31, 27, 27],
        'strong_side': [52, 49, 143],
        'imm_strong_buy': [None, None, None],
        'imm_strong_sell': [None, None, None],
        'imm_early_buy': [None, None, None],
        'imm_early_sell': [None, None, None],
        'lat_strong_buy': [206, 49, 224],
        'lat_strong_sell': [52, 170, 143],
        'lat_early_buy': [31, 27, 39],
        'lat_early_sell': [45, 75, 27],
        'cond_strong_buy': [206, 49, 224],
        'cond_strong_sell': [52, 170, 143],
        'cond_early_buy': [31, 27, 39],
        'cond_early_sell': [45, 75, 27],
        'strong_buy_start': [206, 49, 224],
        'strong_sell_start': [52, 170, 143],
        'early_buy_start': [31, 27, 39],
        'early_sell_start': [45, 75, 27],
    },
    'pattern_scan': {
        'atr': [13, 13, 13],
        'piv_high': [20, 33, 25],
        'piv_low': [17, 13, 17],
        'pattern_code': [0, 0, 0],
        'pat_dt': [157, 59, 409],
        'pat_tt': [637, 402, 702],
        'pat_hs': [1787, 917, 122],
        'pat_wr': [508, 2275, 409],
        'pat_db': [37, 70, 182],
        'pat_tb': [281, 286, 366],
        'pat_ihs': [1694, 83, 483],
        'pat_wf': [832, 2103, 1111],
        'bear_signal': [157, 59, 122],
        'bull_signal': [37, 70, 182],
        'pivot_high_mark': [None, None, None],
        'pivot_low_mark': [None, None, None],
        'bear_entry': [157, 59, 122],
        'bear_stop': [157, 59, 122],
        'bear_stop_adj': [157, 59, 122],
        'bear_target': [157, 59, 122],
        'bear_target2': [157, 59, 122],
        'bear_retest': [157, 59, 122],
        'bull_entry': [37, 70, 182],
        'bull_stop': [37, 70, 182],
        'bull_stop_adj': [37, 70, 182],
        'bull_target': [37, 70, 182],
        'bull_target2': [37, 70, 182],
        'bull_retest': [37, 70, 182],
    },
    'sr_logreg': {
        'sup_retest': [6531, 806, 78],
        'sup_break': [574, 670, 119],
        'res_retest': [150, 115, 99],
        'res_break': [149, 83, 104],
        'res_new': [53, 42, 56],
        'sup_new': [378, 573, 71],
        'pivot_high': [53, 42, 56],
        'pivot_low': [38, 73, 42],
        'res_prob': [53, 42, 56],
        'sup_prob': [378, 573, 71],
        'res_score_all': [53, 42, 56],
        'sup_score_all': [38, 73, 42],
        'sup_near': [378, 573, 71],
        'sup_far': [378, 573, 71],
        'res_near': [53, 42, 56],
        'res_far': [53, 42, 56],
        'sup_open_n': [0, 0, 0],
        'res_open_n': [0, 0, 0],
    },
    'ict_turtle': {
        'buy': [4043, None, 11964],
        'sell': [3530, None, 12101],
        'tp_tick': [4030, None, 12079],
        'sl_tick': [3639, None, 12213],
        'grab_buyside': [3519, None, 12081],
        'grab_sellside': [4034, None, 11941],
        'mark_sl_top': [3639, None, 13434],
        'mark_sl_bottom': [5538, None, 12213],
        'mark_tp_top': [4064, None, 12079],
        'mark_tp_bottom': [4030, None, 12129],
        'pos_side': [3530, None, 11964],
        'plan_side': [3519, None, 11941],
        'state_code': [0, 0, 0],
        'high_breaks': [0, 0, 0],
        'low_breaks': [0, 0, 0],
        'range_high': [3518, None, 11939],
        'range_low': [3518, None, 11939],
        'liq_level': [3519, None, 11941],
        'liq_top': [3519, None, 11941],
        'liq_bottom': [3519, None, 11941],
        'entry_price': [3530, None, 11964],
        'sl_level': [3530, None, 11964],
        'tp_level': [3530, None, 11964],
        'exit_price': [3639, None, 12079],
    },
    'ict_unicorn': {
        'buy': [5643, 2345, 14167],
        'sell': [5487, 2555, 14964],
        'tp_tick': [5509, 2383, 14830],
        'sl_tick': [None, 3012, None],
        'mark_sl_top': [None, 3012, None],
        'mark_sl_bottom': [None, 3753, None],
        'mark_tp_top': [5791, 2383, 14830],
        'mark_tp_bottom': [5509, 3474, 14986],
        'overlap_bull': [5642, 2344, 14166],
        'overlap_bear': [5486, 2554, 14963],
        'fvg_bull_new': [5575, 1595, 13921],
        'fvg_bear_new': [5486, 1769, 13842],
        'bb_bull_new': [5641, 1504, 13875],
        'bb_bear_new': [5485, 1637, 13853],
        'pos_side': [5487, 2345, 14167],
        'plan_side': [5486, 2344, 14166],
        'state_code': [0, 0, 0],
        'fvg_active_n': [0, 0, 0],
        'fvg_top': [5486, 2344, 14166],
        'fvg_bottom': [5486, 2344, 14166],
        'bb_top': [5486, 2344, 14166],
        'bb_bottom': [5486, 2344, 14166],
        'retrace_level': [5486, 2344, 14166],
        'entry_price': [5487, 2345, 14167],
        'sl_level': [5487, 2345, 14167],
        'tp_level': [5487, 2345, 14167],
        'exit_price': [5509, 2383, 14830],
    },
}

_CONDITIONS = {
    "ml_nn_engine": "EURUSD D1 with the published defaults; XAUUSD H4 and NAS100 H1 with enforce_daily=False (the daily-only refusal switched off); all other values default",
    "ict_turtle": "higher_tf_minutes = 10080 (EURUSD D1, one week), 1440 (XAUUSD H4, one day), 240 (NAS100 H1, four hours) because the published 60 is not larger than the chart bar size; tf_minutes = 1440 / 240 / 60; window_bars at the published 4900 (XAUUSD H4 has only 4453 bars: the window covers bar 0, nothing is ever defined)",
}


def _used_keys(r):
    ks = set()
    for e in r["direction"]:
        ks.add(e["key"])
    for e in r["signal"]:
        ks.update(k for k in (e["long_key"], e["short_key"]) if k)
    for e in r["zone"]:
        ks.update(e["keys"])
        ks.update(e["events"].values())
    for lst in r["own_levels"].values():
        ks.update(lst)
    for e in r["own_exit"]:
        ks.update(e["keys"])
    return ks


def _agg(vals, how):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return max(vals) if how == "max" else min(vals)


def _finish():
    for name, r in ROLES.items():
        m = _MEAS[name]
        w = r["warmup"]
        w["measured_by_key"] = {k: dict(zip(PAIRS, v)) for k, v in m.items()}
        used = sorted(_used_keys(r))
        w["used_keys"] = used
        w["measured_first_valid"] = {p: _agg([m[k][i] for k in used], "max") for i, p in enumerate(PAIRS)}
        w["used_keys_never_defined"] = {p: [k for k in used if m[k][i] is None] for i, p in enumerate(PAIRS)}
        if name in _CONDITIONS:
            w["measured_conditions"] = _CONDITIONS[name]
        if "window_start_measured" in w:
            w["measured_first_startup"] = dict(w["window_start_measured"])
            w["startup_check"] = "not comparable: bars_default is a history length (window + range / stop history), measured_first_startup is the index where the window starts"
        else:
            w["measured_first_startup"] = {p: _agg([m[k][i] for k in w["startup_keys"]], w["startup_agg"]) for i, p in enumerate(PAIRS)}
            bad = {p: v for p, v in w["measured_first_startup"].items() if v != w["bars_default"]}
            w["startup_check"] = "equal on all three pairs" if not bad else "DISAGREE with bars_default %d: %s" % (w["bars_default"], bad)


_finish()


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------- bars the test engine discards
# test_warmup(short, params, tf_minutes) = the index of the LAST bar that does not count (PLAN.md 11.3: learning and warm-up bars are not counted); the engine discards every signal on a bar with index <= this value.
# Every figure is a formula of the code's own lengths (never of a result). `params` override the published defaults (META["defaults"]) inside the formula; a key that the indicator does not have raises ValueError.
# ict_turtle / ict_unicorn: the formula defaults here to window_from="first_ready" (the lead's test setting: the processing window starts on the first bar on which every input of a complete setup is defined; the figure is the last bar BEFORE that start).
# window_from="published" gives the published window: from_bar0=True -> first-defined bar of the inputs (CAUTION below), from_bar0=False -> window formula (a history length).
_TEST_DEFAULTS = {"ict_turtle": {"window_from": "first_ready"}, "ict_unicorn": {"window_from": "first_ready"}}
_STORED_TF_MINUTES = {"ict_turtle": 15}          # the stored test_bars of ict_turtle is taken at a 15-minute chart (higher size at its published 60 minutes: N = 4)


def _outer(n):
    """rounded square root of n (round half up), at least 1: the outer length of the Hull average (OPEN POINT of the base: the rounded-down reading is not used here)."""
    return max(int(math.floor(math.sqrt(n) + 0.5)), 1)


def _need_default(p, key, allowed, why):
    if p[key] not in allowed:
        raise ValueError("test_warmup: %s=%r is outside what the formula was derived for (%s)" % (key, p[key], why))


def _tw_hull_suite(p, tf):
    _need_default(p, "mode", ("Hma", "Ehma"), "Hma or Ehma")
    n = int(p["length"] * p["length_mult"])
    return n - 1 + _outer(n) - 1 + 2


def _tw_ultima(p, tf):
    _need_default(p, "ma_type", (1,), "simple average, type 1")
    _need_default(p, "ma_type2", (1,), "simple average, type 1")
    return max(p["length"] - 1 + p["smoothing"], p["length2"] - 1)


def _tw_knn(p, tf):
    _need_default(p, "ma_type", ("SMA", "EMA", "WMA"), "SMA / EMA / WMA start on bar ma_len-1")
    _need_default(p, "use_pca", (True,), "the four components")
    comp = 2 * p["norm_window"] + 2 * p["stride"] + max(p["rsi_len"] + p["signal_len"], p["chop_len"], p["ma_len"])
    return comp + p["stride"] * (p["learn_window"] // p["stride"] + 1)


def _tw_nn(p, tf):
    _need_default(p, "response", ("Fast", "Balanced", "Smooth"), "Fast / Balanced / Smooth")
    mod = importlib.import_module("%s.ind_ml_nn_engine" % _PKG)
    norm_len, hor, _lr, warm, _en, _ex = mod._RESP[p["response"]]
    return max(250 - 1, norm_len + hor + 60 + warm)


def _tw_turtle(p, tf):
    if tf is None:
        raise ValueError("test_warmup: ict_turtle needs tf_minutes (the chart bar size in minutes)")
    if p["higher_tf_minutes"] <= tf:
        raise ValueError("test_warmup: higher_tf_minutes must be larger than tf_minutes (the original stops with an error)")
    v = p["higher_tf_minutes"] / tf
    n = int(v) if p["bar_len_cast"] == "trunc" else int(math.floor(v + 0.5))
    ready = max(n - 1, p["mss_len"], p["atr_len"] - 1)
    if p["window_from"] == "first_ready":
        return ready - 1
    if p["from_bar0"]:
        return ready
    return p["window_bars"] + n - 1


def _tw_unicorn(p, tf):
    if p["window_from"] != "first_ready" and not p["from_bar0"]:
        return p["window_bars"] + p["tpsl_len"]
    need = [p["swing_len"], p["atr_len"] - 1, 2]
    if p["tpsl_method"] == "Unicorn":
        need += [p["tpsl_len"] - 1, p["unicorn_atr_len"] - 1]
    elif p["tpsl_method"] == "Dynamic":
        need += [p["unicorn_atr_len"] - 1]
    return max(need) - (1 if p["window_from"] == "first_ready" else 0)


_TW = {
    "supertrend": lambda p, tf: p["periods"] - 1,
    "chandelier": lambda p, tf: p["length"] - 1,
    "ut_bot": lambda p, tf: p["atr_period"] - 1,
    "pivot_st": lambda p, tf: max(p["atr_period"] - 1, 2 * p["pivot_period"]),
    "ott": lambda p, tf: (_need_default(p, "mav", ("VAR",), "the adaptive average VAR (nine-bar sums)"), 8)[1],
    "hull_suite": _tw_hull_suite,
    "ai_neural_trend": lambda p, tf: max(p["ai_speed"] - 1 + _outer(p["ai_speed"]) - 1, p["atr_len"] - 1, 50),
    "alphatrend": lambda p, tf: p["period"] + 2,
    "cm_ultima": _tw_ultima,
    "cm_slingshot": lambda p, tf: max(p["slow_len"], p["fast_len"]) - 1,
    "nw_rqk": lambda p, tf: p["start_bar"] + 1,
    "zlma_levels": lambda p, tf: max(p["atr_len"] - 1, 2 * (p["length"] - 1) + 3),
    "tma_overlay": lambda p, tf: max(p["len1"], p["len2"], p["len3"], p["len4"]) - 1,
    "ml_adaptive_st": lambda p, tf: p["atr_len"] - 1 + p["train_len"] - 1,
    "ai_st_knn": _tw_knn,
    "ml_nn_engine": _tw_nn,
    "pro_scalper": lambda p, tf: p["osc_lookback"] - 1,
    "pattern_scan": lambda p, tf: max(14 - 1, p["pivot_left"] + p["pivot_right"]),
    "sr_logreg": lambda p, tf: 2 * p["pivot_len"],
    "ict_turtle": _tw_turtle,
    "ict_unicorn": _tw_unicorn,
}


def test_warmup(short: str, params: dict | None = None, tf_minutes: int | None = None) -> int:
    """Index of the LAST bar that does not count for `short` (the test engine discards every signal on a bar with index <= this value). Figures come from the code's lengths, not from results.
    `params` override META["defaults"]; unknown keys, an unknown indicator, a missing tf_minutes where the formula needs it (ict_turtle) and a setting outside what the formula covers raise ValueError."""
    if short not in _TW:
        raise ValueError("test_warmup: unknown indicator %r" % (short,))
    p = dict(importlib.import_module("%s.ind_%s" % (_PKG, short)).META["defaults"])
    p.update(_TEST_DEFAULTS.get(short, {}))
    bad = [k for k in (params or {}) if k not in p]
    if bad:
        raise ValueError("test_warmup: %s has no parameter %s" % (short, bad))
    p.update(params or {})
    return int(_TW[short](p, tf_minutes))


_TB_TEXT = {
    "supertrend": "end of the start-up: ATR first value on bar periods-1",
    "chandelier": "end of the start-up: ATR and highest / lowest of the look-back on bar length-1",
    "ut_bot": "end of the start-up: ATR on bar atr_period-1",
    "pivot_st": "end of the start-up: the larger of the ATR (atr_period-1) and the first possible pivot (2 * pivot_period)",
    "ott": "end of the start-up: nine-bar sums of the VAR average, bar 8 (default average type only)",
    "hull_suite": "end of the start-up: length-1 (inner weighted average) + rounded square root of length - 1 + 2 (second line); length = int(length * length_mult)",
    "ai_neural_trend": "end of the start-up: the larger of the Hull line (ai_speed-1 + rounded sqrt(ai_speed) - 1), the ATR (atr_len-1) and the 50-bar choppiness ratio (bar 50). OPEN: rounded-down outer length of the Hull average changes the line start by -1 bar at ai_speed 14, not the figure",
    "alphatrend": "end of the start-up: period + 2",
    "cm_ultima": "end of the start-up: the larger of (length-1 + smoothing) and (length2-1), simple average types",
    "cm_slingshot": "end of the start-up: the slower EMA (62) first value on bar 61",
    "nw_rqk": "end of the start-up: start_bar + 1",
    "zlma_levels": "end of the start-up: the larger of ATR(atr_len) on bar atr_len-1 and the zero-lag line + its 3-bar colour (2*(length-1)+3)",
    "tma_overlay": "end of the start-up: the slowest smoothed average, len4-1",
    "ml_adaptive_st": "LEARNING: first bar on which the clustering window holds train_len ATR values: atr_len-1 + train_len-1",
    "ai_st_knn": "LEARNING: first bar on which the list of past samples is full: every sample position b - stride*j (j = 1 .. learn_window//stride + 1, i.e. down to b - (learn_window + stride) at stride 10) must lie at or after the first bar on which all four components exist (2*norm_window + 2*stride + max(rsi_len+signal_len, chop_len, ma_len)); so bar = that start + stride*(learn_window//stride + 1) = 2050 + 1010. Only the positions are counted; samples whose label is 0 are skipped by the code at any time",
    "ml_nn_engine": "LEARNING: the larger of the slowest EMA line (EMA250 first value on bar 249) and the bar on which `warm` samples are resolved: the first training bar norm_len + horizon + 60 + 1 resolves one sample per bar, so the warm-th sample is on bar norm_len + horizon + 60 + warm (Balanced: 100 + 8 + 60 + 150 = 318)",
    "pro_scalper": "end of the start-up: osc_lookback-1 (the dynamic thresholds)",
    "pattern_scan": "end of the start-up: the larger of the ATR (13) and pivot_left + pivot_right",
    "sr_logreg": "first bar on which a pivot can be confirmed: 2 * pivot_len. The code has NO fixed sample size: the model is trained one pass over all pivots since the first loaded bar, so scores depend on how much history exists; this figure is the earliest possible pivot, not a full sample set",
    "ict_turtle": "window_from=first_ready (test setting): the window starts on bar S = max(N-1, mss_len, atr_len-1), N = int(higher_tf_minutes / tf_minutes) (the range of N bars, the swing extreme of the previous bar and the ATR all exist); test_bars = S - 1 (the last bar before the window; the logic runs causally from S to the last bar; N = 4 at tf 15 / higher 60 gives S = 10). CAUTION (read from the code): window_from=published with from_bar0=True starts the first setup on bar 0 and freezes the range of bar 0, which is undefined for N > 1, so no setup ever leaves the waiting state and the rebuild marks nothing at all (window_from=published, from_bar0=False: window_bars + N - 1, a history length)",
    "ict_unicorn": "window_from=first_ready (test setting): the window starts on bar S = max(swing_len, atr_len-1, 2, and at the stop method Unicorn tpsl_len-1 and unicorn_atr_len-1 [Dynamic: unicorn_atr_len-1; Fixed: none]) (swing, both ATRs, third bar of a gap, stop / target history all exist); test_bars = S - 1 (the last bar before the window; S = 99 at the defaults). CAUTION: with the published window from_bar0=True an entry before the stop history exists would leave stop and target undefined and the setup stuck for good (window_from=published, from_bar0=False: window_bars + tpsl_len, a history length)",
}


def _finish_test_bars():
    for name, r in ROLES.items():
        w = r["warmup"]
        w["test_bars"] = test_warmup(name, tf_minutes=_STORED_TF_MINUTES.get(name))
        w["test_bars_formula"] = _TB_TEXT[name]


_finish_test_bars()


def counts():
    """{short: {direction, signal, zone, own_levels(bool), own_exit(bool)}} as listed in ROLES (no test is run)."""
    out = {}
    for name, r in ROLES.items():
        out[name] = {"direction": len(r["direction"]), "signal": len(r["signal"]), "zone": len(r["zone"]),
                     "own_stop_target": bool(r["own_levels"]), "own_exit": bool(r["own_exit"])}
    return out


def check():
    """Import every ind_<short> module and assert that ROLES is consistent with its META["outputs"]. Returns the totals. No data is read."""
    expected = {"supertrend", "chandelier", "ut_bot", "pivot_st", "ott", "hull_suite", "ai_neural_trend", "alphatrend", "cm_ultima", "cm_slingshot", "nw_rqk", "zlma_levels", "tma_overlay",
                "ml_adaptive_st", "ai_st_knn", "ml_nn_engine", "pro_scalper", "pattern_scan", "sr_logreg", "ict_turtle", "ict_unicorn"}
    assert set(ROLES) == expected, "ROLES names differ: %s" % (set(ROLES) ^ expected)
    tot = {"direction": 0, "signal": 0, "zone": 0}
    for name, r in ROLES.items():
        out = importlib.import_module("%s.ind_%s" % (_PKG, name)).META["outputs"]

        def need(k, where):
            assert k in out, "%s: key %r named in %s does not exist in META outputs" % (name, k, where)

        def kind(k, kinds, where):
            need(k, where)
            assert out[k]["kind"] in kinds, "%s: key %r in %s has kind %s, expected %s" % (name, k, where, out[k]["kind"], kinds)

        for e in r["direction"]:
            kind(e["key"], ("side",), "direction")
            assert e["long"] is not None and set(e) == {"key", "long", "short", "flat", "desc"}, "%s: bad direction entry %r" % (name, e)
        for e in r["signal"]:
            assert e["long_key"] or e["short_key"], "%s: signal entry %r has no key" % (name, e["name"])
            for k in (e["long_key"], e["short_key"]):
                if k:
                    kind(k, ("event",), "signal " + e["name"])
        for e in r["zone"]:
            assert e["keys"], "%s: zone entry %r without keys" % (name, e["name"])
            for k in e["keys"]:
                kind(k, ("line", "zone", "value"), "zone " + e["name"])
            for lab, k in e["events"].items():
                kind(k, ("event",), "zone events " + e["name"])
        for role, lst in r["own_levels"].items():
            assert role in ("entry", "stop", "target"), "%s: own_levels role %r" % (name, role)
            for k in lst:
                kind(k, ("line", "zone"), "own_levels")
        for e in r["own_exit"]:
            for k in e["keys"]:
                need(k, "own_exit")
        for k in r["uses_volume"]["outputs"]:
            need(k, "uses_volume")
        for k in r["warmup"]["startup_keys"]:
            need(k, "warmup.startup_keys")
        assert set(r["warmup"]["measured_by_key"]) == set(out), "%s: measured_by_key does not cover META outputs exactly" % name
        for p in PAIRS:
            assert p in r["warmup"]["measured_first_valid"]
        assert isinstance(r["warmup"]["bars_default"], int)
        # every side and event output appears in a role or in unused (and not in both)
        unused = [u["key"] for u in r["unused"]]
        assert len(unused) == len(set(unused)), "%s: duplicate unused key" % name
        for u in r["unused"]:
            need(u["key"], "unused")
            assert u["reason"], "%s: unused %r without reason" % (name, u["key"])
        used = _used_keys(r) | {k for e in r["direction"] for k in (e["key"],)}
        assert not (used & set(unused)), "%s: keys both used and unused: %s" % (name, sorted(used & set(unused)))
        for k, o in out.items():
            if o["kind"] in ("side", "event"):
                assert k in used or k in unused, "%s: %s output %r is neither used by a role nor listed in unused" % (name, o["kind"], k)
        tot["direction"] += len(r["direction"])
        tot["signal"] += len(r["signal"])
        tot["zone"] += len(r["zone"])
    return tot


if __name__ == "__main__":
    print(check())
