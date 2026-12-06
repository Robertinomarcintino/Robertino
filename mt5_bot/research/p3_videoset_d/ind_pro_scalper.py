# -*- coding: utf-8 -*-
"""Fast port (numpy + pine_ta) of the "Pro Scalper AI" composite-oscillator indicator (Pine v6, source file named in META). Engineering only: no strategy, no result.

Chain of the script, in the order ported here:
  confirmed bars (identity on history) -> true range / DI / ADX -> normalised trend -> ATR / normalised ATR -> three momentum variants (one is selected) -> TDI reference (RSI and its EMA)
  -> MACD line / signal -> pinbar test and filter flags -> OBV and its range normalisation -> dynamic weights -> composite oscillator (0..100 scale) -> dynamic thresholds from its std dev
  -> AI bias (linear-regression projection, only when switched on) -> adjusted thresholds -> local Hull trend -> (higher-timeframe trend: NOT ported, see below)
  -> hysteresis gap and levels -> four activation flags (state kept bar to bar) -> strong / early conditions -> immediate signal -> latching state machine -> active signal -> plotted shapes.

Not ported: the optional higher-timeframe filter (use_htf=True) needs a request for another bar size; compute raises NotImplementedError for it. The default settings do NOT reach it.
Start-up and NaN rules come from pine_ta (see its docstrings). Every start-up value of this script (flat OBV window, missing ADX, missing DI ...) follows the source's own guards.
Volume enters the OBV component and therefore the oscillator and every signal (tick volume in our data).
"""
from __future__ import annotations

import math

import numpy as np

from . import pine_ta as ta

META = {
    "name": "Pro Scalper AI (composite oscillator with latched signal states)",
    "author": "BullByte",
    "source_file": "/home/user/owner_private/indicators/videos/pro_scalper_ai__BullByte__v1.0.1_owner_paste.pine",
    "source_sha256": "161d1aab2a6c9d121c7cbffe189b5c91c8ffbc44b013ec51428cf1aa55513b45",
    "pine_version": 6,
    "defaults": {
        "use_htf": False, "htf_tf": "15", "use_macd_filter": False, "use_pinbar_filter": False,
        "adx_len": 14, "di_len": 14, "atr_len": 14, "hma_len": 21, "momentum_mode": "Stochastic RSI",
        "stoch_rsi_len": 12, "stoch_k_len": 3, "stoch_d_len": 3, "fisher_rsi_len": 14, "wpr_len": 14,
        "tdi_rsi_len": 13, "tdi_signal_len": 7,
        "w_trend": 0.3, "w_momentum": 0.3, "w_volatility": 0.2, "w_volume": 0.2,
        "base_upper": 25.0, "base_lower": -25.0, "dyn_multiplier": 0.5, "osc_lookback": 50,
        "use_hysteresis": True, "base_hyst_gap": 1.0, "hyst_multiplier": 1.0,
        "use_dynamic_w": True, "max_vol_factor": 2.0, "max_trend_factor": 1.5, "volume_lookback": 50,
        "use_ai": False, "ai_length": 20, "ai_future": 2, "ai_adjustment": 1.5, "ai_smoothing": True,
        "use_latching": True,
        "mintick": 0.0,
    },
    "outputs": {
        # lines
        "osc": {"kind": "line", "desc": "composite oscillator (plotted, scale about -100..100); starts at 0 while no component exists"},
        "dyn_upper": {"kind": "line", "desc": "plotted upper band = strong-buy entry level (adjusted dynamic threshold + hysteresis gap)"},
        "dyn_lower": {"kind": "line", "desc": "plotted lower band = strong-sell entry level (adjusted dynamic threshold - hysteresis gap)"},
        "ai_bias": {"kind": "line", "desc": "AI bias plot (regression projection mapped to oscillator space minus the midpoint); NaN when use_ai is off"},
        "adx": {"kind": "line", "desc": "ADX from the script's own DI smoothing (strong signals need > 20)"},
        "di_plus": {"kind": "line", "desc": "plus directional index (script's own formula)"},
        "di_minus": {"kind": "line", "desc": "minus directional index (script's own formula)"},
        "momentum": {"kind": "line", "desc": "selected momentum component, scaled to -1..1 (dashboard shows it)"},
        "tdi_rsi": {"kind": "line", "desc": "RSI reference of the dashboard (does not filter signals)"},
        "tdi_signal": {"kind": "line", "desc": "EMA of the RSI reference (does not filter signals)"},
        "vol_norm": {"kind": "line", "desc": "OBV normalised into -1..1 over its rolling range (0 while the window is incomplete or flat); depends on volume"},
        "macd_line": {"kind": "line", "desc": "MACD line 12/26 of the close (used only by the optional filter)"},
        "macd_signal": {"kind": "line", "desc": "MACD signal line, 9 (used only by the optional filter)"},
        "hyst_gap": {"kind": "line", "desc": "hysteresis gap in oscillator points (0 when hysteresis is off)"},
        "adj_upper": {"kind": "line", "desc": "adjusted upper threshold before the gap: base upper + k*std (+ AI shift when AI bias > 0)"},
        "adj_lower": {"kind": "line", "desc": "adjusted lower threshold before the gap: base lower - k*std (- AI shift when AI bias < 0)"},
        # values
        "norm_trend": {"kind": "value", "desc": "directional trend component: DI sign times clipped (ADX-20)/20"},
        "norm_atr": {"kind": "value", "desc": "ATR divided by the close (volatility component, only moderates the weights)"},
        "vol_factor": {"kind": "value", "desc": "dynamic volatility-weight factor shown in the dashboard (1 when dynamic weighting is off)"},
        "trend_factor": {"kind": "value", "desc": "dynamic trend-weight factor (1 when dynamic weighting is off)"},
        "state_code": {"kind": "value", "desc": "latched stored state: 0 neutral, 1 early buy, -1 early sell, 2 long (strong buy), -2 short (strong sell); stays 0 when latching is off"},
        "signal_code": {"kind": "value", "desc": "active signal as shown in the dashboard: 0 none, 1 early buy, -1 early sell, 2 strong buy, -2 strong sell (latched or immediate, per use_latching)"},
        "active_mask": {"kind": "value", "desc": "sum of the four activation flags: buy-base 1, sell-base 2, buy-strong 4, sell-strong 8"},
        # sides
        "trend_hma": {"kind": "side", "desc": "local Hull trend: +1 close above, -1 below, 0 equal or not yet defined"},
        "htf_trend": {"kind": "side", "desc": "higher-timeframe trend; always 0 with the default (filter off)"},
        "signal_side": {"kind": "side", "desc": "direction of the active signal: +1 any buy (early or strong), -1 any sell, 0 none (lasting state)"},
        "strong_side": {"kind": "side", "desc": "+1 while the active signal is strong buy, -1 strong sell, else 0 (lasting state)"},
        # events
        "imm_strong_buy": {"kind": "event", "desc": "plotted circle: immediate strong buy (only when latching is off)"},
        "imm_strong_sell": {"kind": "event", "desc": "plotted circle: immediate strong sell (only when latching is off)"},
        "imm_early_buy": {"kind": "event", "desc": "plotted cross: immediate early buy (only when latching is off)"},
        "imm_early_sell": {"kind": "event", "desc": "plotted cross: immediate early sell (only when latching is off)"},
        "lat_strong_buy": {"kind": "event", "desc": "plotted up-triangle on every bar of the latched long state (a lasting mark)"},
        "lat_strong_sell": {"kind": "event", "desc": "plotted down-triangle on every bar of the latched short state (a lasting mark)"},
        "lat_early_buy": {"kind": "event", "desc": "plotted diamond on every bar of the latched early-buy state (a lasting mark)"},
        "lat_early_sell": {"kind": "event", "desc": "plotted diamond on every bar of the latched early-sell state (a lasting mark)"},
        "cond_strong_buy": {"kind": "event", "desc": "strong-buy condition true on this bar (before latching)"},
        "cond_strong_sell": {"kind": "event", "desc": "strong-sell condition true on this bar (before latching)"},
        "cond_early_buy": {"kind": "event", "desc": "early-buy condition true on this bar (before latching)"},
        "cond_early_sell": {"kind": "event", "desc": "early-sell condition true on this bar (before latching)"},
        "strong_buy_start": {"kind": "event", "desc": "first bar on which the active signal becomes strong buy (own derived onset, not a source mark)"},
        "strong_sell_start": {"kind": "event", "desc": "first bar on which the active signal becomes strong sell (own derived onset)"},
        "early_buy_start": {"kind": "event", "desc": "first bar on which the active signal becomes early buy (own derived onset)"},
        "early_sell_start": {"kind": "event", "desc": "first bar on which the active signal becomes early sell (own derived onset)"},
    },
}

_MODES = ("Stochastic RSI", "Fisher RSI", "Williams %R")


def _clip01(x):
    return ta.math_min(ta.math_max(x, np.zeros_like(x)), np.ones_like(x))


def _mom_stoch(c, n, k, d):
    r = ta.rsi(c, n)
    lo, hi = ta.lowest(r, n), ta.highest(r, n)
    rng = hi - lo
    with np.errstate(all="ignore"):
        st = np.where(np.isnan(rng), np.nan, np.where(rng > 0.0, (r - lo) / rng, 0.5))
    return (ta.sma(ta.sma(st, k), d) - 0.5) * 2.0


def _mom_fisher(c, n):
    r = ta.rsi(c, n)
    nr = (r / 100.0) * 2.0 - 1.0
    cl = ta.math_max(ta.math_min(nr, np.full_like(nr, 0.999)), np.full_like(nr, -0.999))
    fv = 0.5 * ta.math_log((1.0 + cl) / (1.0 - cl))
    lim = 0.5 * math.log((1.0 + 0.999) / (1.0 - 0.999))
    return fv / lim


def _mom_wpr(h, l, c, n):
    hh, ll = ta.highest(h, n), ta.lowest(l, n)
    rng = hh - ll
    with np.errstate(all="ignore"):
        w = np.where(np.isnan(rng), np.nan, np.where(rng > 0.0, -100.0 * (hh - c) / rng, -50.0))
    return (w + 50.0) / 50.0


def _hull(src, n):
    half = max(1, int(math.floor(n / 2.0 + 0.5)))
    root = max(1, int(math.floor(math.sqrt(n) + 0.5)))
    return ta.wma(2.0 * ta.wma(src, half) - ta.wma(src, n), root)


def compute(bars: dict, **params) -> dict:
    p = dict(META["defaults"])
    unknown = set(params) - set(p)
    if unknown:
        raise TypeError("unknown parameters %s" % sorted(unknown))
    p.update(params)
    if p["use_htf"]:
        raise NotImplementedError("higher-timeframe trend filter needs another bar size (security request); not in the base")
    if p["momentum_mode"] not in _MODES:
        raise ValueError("momentum_mode must be one of %s" % (_MODES,))
    if p["base_upper"] <= p["base_lower"]:
        raise ValueError("source stops with a runtime error: base upper must be greater than base lower")
    cap = (p["w_trend"] * p["max_trend_factor"] + p["w_momentum"] + p["w_volume"]) if p["use_dynamic_w"] else (p["w_trend"] + p["w_momentum"] + p["w_volume"])
    if cap <= 0.0:
        raise ValueError("source stops with a runtime error: no positive directional weight")

    o = np.asarray(bars["o"], dtype=np.float64)
    h = np.asarray(bars["h"], dtype=np.float64)
    l = np.asarray(bars["l"], dtype=np.float64)
    c = np.asarray(bars["c"], dtype=np.float64)
    v = np.asarray(bars["v"], dtype=np.float64)
    n = len(c)
    nan = np.nan
    zeros = np.zeros(n)

    # --- true range, DI, ADX
    trv = ta.tr(h, l, c, True)
    up_mv = ta.change(h)
    dn_mv = -ta.change(l)
    with np.errstate(invalid="ignore"):
        plus_dm = np.where(np.isnan(up_mv), nan, np.where((up_mv > dn_mv) & (up_mv > 0.0), up_mv, 0.0))
        minus_dm = np.where(np.isnan(dn_mv), nan, np.where((dn_mv > up_mv) & (dn_mv > 0.0), dn_mv, 0.0))
    s_tr = ta.rma(trv, p["di_len"])
    s_p = ta.rma(plus_dm, p["di_len"])
    s_m = ta.rma(minus_dm, p["di_len"])
    with np.errstate(all="ignore"):
        di_p = np.where(np.isnan(s_tr), nan, np.where(s_tr > 0.0, 100.0 * s_p / s_tr, 0.0))
        di_m = np.where(np.isnan(s_tr), nan, np.where(s_tr > 0.0, 100.0 * s_m / s_tr, 0.0))
        di_sum = di_p + di_m
        dx = np.where(np.isnan(di_sum), nan, np.where(di_sum > 0.0, 100.0 * np.abs(di_p - di_m) / di_sum, 0.0))
        adx = ta.rma(dx, p["adx_len"])
        tdir = np.where(di_p > di_m, 1.0, np.where(di_m > di_p, -1.0, 0.0))
    norm_trend = tdir * _clip01((adx - 20.0) / 20.0)

    # --- volatility
    atr_v = ta.rma(trv, p["atr_len"])
    with np.errstate(all="ignore"):
        norm_atr = np.where(~np.isnan(atr_v) & ~np.isnan(c), atr_v / np.maximum(np.abs(c), p["mintick"]), nan)

    # --- momentum (all three are computed by the script every bar; one is selected)
    mom_all = {
        "Stochastic RSI": _mom_stoch(c, p["stoch_rsi_len"], p["stoch_k_len"], p["stoch_d_len"]),
        "Fisher RSI": _mom_fisher(c, p["fisher_rsi_len"]),
        "Williams %R": _mom_wpr(h, l, c, p["wpr_len"]),
    }
    mom = mom_all[p["momentum_mode"]]

    # --- TDI reference, MACD, pinbar
    tdi_rsi = ta.rsi(c, p["tdi_rsi_len"])
    tdi_sig = ta.ema(tdi_rsi, p["tdi_signal_len"])
    m_line, m_sig, _ = ta.macd(c, 12, 26, 9)
    with np.errstate(invalid="ignore"):
        macd_bull = m_line > m_sig
        macd_bear = m_line < m_sig
    rng_c = h - l
    body = np.abs(c - o)
    up_wick = h - np.maximum(o, c)
    lo_wick = np.minimum(o, c) - l
    with np.errstate(all="ignore"):
        close_loc = np.where(~np.isnan(rng_c) & (rng_c > 0.0), (c - l) / rng_c, 0.5)
        bull_pin = (rng_c > 0.0) & (body > 0.0) & (lo_wick >= body * 2.0) & (up_wick <= body) & (close_loc >= 0.65)
        bear_pin = (rng_c > 0.0) & (body > 0.0) & (up_wick >= body * 2.0) & (lo_wick <= body) & (close_loc <= 0.35)
    buy_pass = ((not p["use_macd_filter"]) | macd_bull) & ((not p["use_pinbar_filter"]) | bull_pin)
    sell_pass = ((not p["use_macd_filter"]) | macd_bear) & ((not p["use_pinbar_filter"]) | bear_pin)

    # --- OBV and normalisation
    c1 = ta.shift(c, 1)
    with np.errstate(invalid="ignore"):
        step = np.where(~np.isnan(v) & ~np.isnan(c) & ~np.isnan(c1), np.where(c > c1, v, np.where(c < c1, -v, 0.0)), 0.0)
    obv = np.cumsum(step)
    o_min = ta.lowest(obv, p["volume_lookback"])
    o_max = ta.highest(obv, p["volume_lookback"])
    o_rng = o_max - o_min
    with np.errstate(all="ignore"):
        vol_norm = np.where(np.isnan(v), nan, np.where(~np.isnan(o_rng) & (o_rng > 0.0), ((obv - o_min) / o_rng) * 2.0 - 1.0, 0.0))

    # --- dynamic weights, oscillator
    if p["use_dynamic_w"]:
        with np.errstate(all="ignore"):
            ratio_vol = np.where(~np.isnan(norm_atr), norm_atr / 0.005, 1.0)
            ratio_adx = np.where(~np.isnan(adx), adx / 25.0, 1.0)
        vol_factor = np.minimum(np.maximum(ratio_vol, 0.0), p["max_vol_factor"])
        trend_factor = np.minimum(np.maximum(ratio_adx, 0.0), p["max_trend_factor"])
    else:
        vol_factor = np.ones(n)
        trend_factor = np.ones(n)
    w_t = p["w_trend"] * trend_factor
    w_vo = p["w_volatility"] * vol_factor
    w_m = p["w_momentum"]
    w_v = p["w_volume"]
    a_t = ~np.isnan(norm_trend) & (w_t > 0.0)
    a_m = ~np.isnan(mom) & (w_m > 0.0)
    a_vo = ~np.isnan(norm_atr) & (w_vo > 0.0)
    a_v = ~np.isnan(vol_norm) & (w_v > 0.0)
    act_w = np.where(a_t, w_t, 0.0) + np.where(a_m, w_m, 0.0) + np.where(a_vo, w_vo, 0.0) + np.where(a_v, w_v, 0.0)
    with np.errstate(all="ignore"):
        w_sum = np.where(a_t, w_t * norm_trend, 0.0) + np.where(a_m, w_m * mom, 0.0) + np.where(a_v, w_v * vol_norm, 0.0)
        osc = np.where(act_w > 0.0, w_sum / act_w, 0.0) * 100.0
    osc_std = ta.stdev(osc, p["osc_lookback"])
    thr_up = p["base_upper"] + osc_std * p["dyn_multiplier"]
    thr_lo = p["base_lower"] - osc_std * p["dyn_multiplier"]

    # --- AI bias
    ai_len = p["ai_length"]
    ai_val = ta.linreg(c, ai_len, 0)
    ai_slope = ai_val - ta.linreg(c, ai_len, 1)
    ai_pred = ai_val + ai_slope * p["ai_future"]
    ai_ps = ta.sma(ai_pred, 2) if p["ai_smoothing"] else ai_pred
    osc_lo, osc_hi = ta.lowest(osc, ai_len), ta.highest(osc, ai_len)
    ai_lo, ai_hi = ta.lowest(ai_ps, ai_len), ta.highest(ai_ps, ai_len)
    osc_rng = ta.math_max(osc_hi - osc_lo, np.full(n, 0.001))
    ai_rng = ai_hi - ai_lo
    osc_mid = (p["base_upper"] + p["base_lower"]) / 2.0
    with np.errstate(all="ignore"):
        ai_osc = np.where(~np.isnan(ai_rng) & (ai_rng > 0.0), ((ai_ps - ai_lo) / ai_rng) * osc_rng + osc_lo, osc_mid)
    ai_bias = (ai_osc - osc_mid) if p["use_ai"] else zeros.copy()
    if p["use_ai"]:
        with np.errstate(invalid="ignore"):
            adj_up = thr_up + np.where(ai_bias > 0.0, p["ai_adjustment"], 0.0)
            adj_lo = thr_lo - np.where(ai_bias < 0.0, p["ai_adjustment"], 0.0)
    else:
        adj_up, adj_lo = thr_up, thr_lo

    # --- local trend
    hull = _hull(c, p["hma_len"])
    with np.errstate(invalid="ignore"):
        trend_hma = np.where(c > hull, 1.0, np.where(c < hull, -1.0, 0.0))
    htf_trend = zeros.copy()

    # --- hysteresis levels
    d_osc = osc - ta.shift(osc, 1)
    d_vol = ta.stdev(d_osc, p["osc_lookback"])
    gap = (p["base_hyst_gap"] + ta.nz(d_vol, 0.0) * p["hyst_multiplier"]) if p["use_hysteresis"] else zeros.copy()
    b_ent, b_rel = p["base_upper"] + gap, p["base_upper"] - gap
    s_ent, s_rel = p["base_lower"] - gap, p["base_lower"] + gap
    bs_ent, bs_rel = adj_up + gap, adj_up - gap
    ss_ent, ss_rel = adj_lo - gap, adj_lo + gap

    # --- activation flags (state carried bar to bar; every history bar is confirmed)
    bb = np.zeros(n, dtype=bool)
    sb = np.zeros(n, dtype=bool)
    bs = np.zeros(n, dtype=bool)
    ss = np.zeros(n, dtype=bool)
    f_bb = f_sb = f_bs = f_ss = False
    for i in range(n):
        x = osc[i]
        if p["use_hysteresis"]:
            if (not f_bb) and x > b_ent[i]:
                f_bb = True
            elif f_bb and x < b_rel[i]:
                f_bb = False
            if (not f_sb) and x < s_ent[i]:
                f_sb = True
            elif f_sb and x > s_rel[i]:
                f_sb = False
            if (not f_bs) and x > bs_ent[i]:
                f_bs = True
            elif f_bs and x < bs_rel[i]:
                f_bs = False
            if (not f_ss) and x < ss_ent[i]:
                f_ss = True
            elif f_ss and x > ss_rel[i]:
                f_ss = False
        else:
            f_bb = bool(x > p["base_upper"])
            f_sb = bool(x < p["base_lower"])
            f_bs = bool(x > adj_up[i])
            f_ss = bool(x < adj_lo[i])
        bb[i], sb[i], bs[i], ss[i] = f_bb, f_sb, f_bs, f_ss

    with np.errstate(invalid="ignore"):
        adx_ok = adx > 20.0
    cs_buy = bs & (trend_hma > 0.0) & adx_ok & buy_pass
    cs_sell = ss & (trend_hma < 0.0) & adx_ok & sell_pass
    ce_buy = bb & ~bs & buy_pass
    ce_sell = sb & ~ss & sell_pass

    # --- immediate signal code (2 strong buy, -2 strong sell, 1 early buy, -1 early sell, 0 none), same priority as the script
    imm = np.where(cs_buy, 2, np.where(cs_sell, -2, np.where(ce_buy, 1, np.where(ce_sell, -1, 0)))).astype(np.int64)

    # --- latching machine; states: 0 neutral, 1 early buy, -1 early sell, 2 long, -2 short
    state = np.zeros(n, dtype=np.int64)
    st = 0
    if p["use_latching"]:
        for i in range(n):
            eb, es, sbuy, ssell = bool(ce_buy[i]), bool(ce_sell[i]), bool(cs_buy[i]), bool(cs_sell[i])
            if st == 0:
                if eb:
                    st = 1
                elif es:
                    st = -1
                elif sbuy:
                    st = 2
                elif ssell:
                    st = -2
            elif st == 1:
                if sbuy:
                    st = 2
                elif not eb:
                    st = 0
            elif st == 2:
                if ssell:
                    st = -2
                elif es:
                    st = -1
            elif st == -1:
                if ssell:
                    st = -2
                elif not es:
                    st = 0
            elif st == -2:
                if sbuy:
                    st = 2
                elif eb:
                    st = 1
            state[i] = st
    active = state if p["use_latching"] else imm

    lat = bool(p["use_latching"])
    prev_active = np.concatenate([[0], active[:-1]]) if n else active

    def onset(code):
        return (active == code) & (prev_active != code)

    out = {
        "osc": osc, "dyn_upper": bs_ent, "dyn_lower": ss_ent,
        "ai_bias": ai_bias if p["use_ai"] else np.full(n, nan),
        "adx": adx, "di_plus": di_p, "di_minus": di_m, "momentum": mom, "tdi_rsi": tdi_rsi, "tdi_signal": tdi_sig,
        "vol_norm": vol_norm, "macd_line": m_line, "macd_signal": m_sig, "hyst_gap": gap, "adj_upper": adj_up, "adj_lower": adj_lo,
        "norm_trend": norm_trend, "norm_atr": norm_atr, "vol_factor": vol_factor, "trend_factor": trend_factor,
        "state_code": state.astype(np.float64), "signal_code": active.astype(np.float64),
        "active_mask": (bb * 1 + sb * 2 + bs * 4 + ss * 8).astype(np.float64),
        "trend_hma": trend_hma, "htf_trend": htf_trend,
        "signal_side": np.sign(active).astype(np.float64),
        "strong_side": np.where(active == 2, 1.0, np.where(active == -2, -1.0, 0.0)),
        "imm_strong_buy": (not lat) & (imm == 2), "imm_strong_sell": (not lat) & (imm == -2),
        "imm_early_buy": (not lat) & (imm == 1), "imm_early_sell": (not lat) & (imm == -1),
        "lat_strong_buy": lat & (state == 2), "lat_strong_sell": lat & (state == -2),
        "lat_early_buy": lat & (state == 1), "lat_early_sell": lat & (state == -1),
        "cond_strong_buy": cs_buy, "cond_strong_sell": cs_sell, "cond_early_buy": ce_buy, "cond_early_sell": ce_sell,
        "strong_buy_start": onset(2), "strong_sell_start": onset(-2), "early_buy_start": onset(1), "early_sell_start": onset(-1),
    }
    return out
