# -*- coding: utf-8 -*-
"""Fast port of the 'Machine Learning Neural Network Engine' indicator (Pine v6, source in the private folder). Engineering rebuild only.

Logic (own words): six scale-free features per bar (EMA level vs ATR, RSI slope, deviation from a regression line, efficiency of the last 10 moves, relative ATR, volume-weighted candle pressure) feed a
small network (6 inputs, 5 tanh hidden units, 1 tanh output). On every closed bar from bar (norm_len + horizon + 60) on, one RMS-normalised gradient step with weight decay is taken on the feature vector
of `horizon` bars ago against the now-known clipped price-move target; the weights start from fixed sine-based values, so the whole state depends on the first bar given. The network output is blended with
a fixed structural score (weight from a running comparison of both against realised targets), turned into a bull probability by a logistic function, and combined with a crash-stress measure. A position
state (long / cash, starting long) changes after confirmation counts of raw exit / entry conditions; a crisis alarm with fixed thresholds forces cash immediately. A warning state marks long with an
exit condition or high risk. The script's own lagged long/cash vs buy-and-hold equity comparison (data-window plots, dashboard) is reproduced as value outputs; it is the script's display, not a result.
The script refuses charts that are not daily (runtime error on the first bar); `enforce_daily` reproduces that (default as published), `enforce_daily=False` runs on any bar size.
"""
from __future__ import annotations

import math

import numba as nb
import numpy as np

from . import pine_ta as T

META = {
    "name": "Machine Learning Neural Network Engine (online 6-5-1 network, long / cash state)",
    "author": "Julien_Exe",
    "source_file": "/home/user/owner_private/indicators/videos/ml_neural_network_engine__Julien_Exe__vNA_owner_paste.pine",
    "source_sha256": "d41d99588750a81df89271f9d366ba2ad595a46cb31b44774df0e9ffb9f046f1",
    "pine_version": 6,
    "defaults": {"response": "Balanced", "selectivity": "Balanced", "enforce_daily": True, "audit_start_ms": 1420070400000, "cost_pct": 0.07},
    "outputs": {
        "model_long": {"kind": "side", "desc": "confirmed position state: +1 long, 0 cash (script variable starts long; never na). Direction role."},
        "watch": {"kind": "side", "desc": "warning state: 1 while long and (raw exit condition or neural risk >= 0.55), else 0. Direction / filter role."},
        "display_state": {"kind": "value", "desc": "colour state: 2 long, 1 watch (long with warning), 0 cash."},
        "long_entry": {"kind": "event", "desc": "confirmed transition cash -> long on this bar (LONG pulse, alert 'LONG'). Signal role, long."},
        "cash_exit": {"kind": "event", "desc": "confirmed transition long -> cash on this bar (CASH pulse, alert 'CASH'). Signal role, exit / flat."},
        "crisis_alarm": {"kind": "event", "desc": "crisis stress condition holds on this bar (background colour; forces cash). Signal / filter role."},
        "crisis_alert": {"kind": "event", "desc": "crisis stress starts on this bar (alert 'crisis stress')."},
        "crisis_fast_leg": {"kind": "event", "desc": "first crisis leg: 10-bar return <= minus fast-drop threshold and ATR ratio >= 1.45."},
        "crisis_slow_leg": {"kind": "event", "desc": "second crisis leg: drawdown from 63-bar high <= -0.14, close below EMA120 and ATR ratio >= 1.25."},
        "raw_entry": {"kind": "event", "desc": "unconfirmed entry condition: bull probability >= entry threshold, close > EMA34 and (close > close[20] or close > EMA120)."},
        "raw_exit": {"kind": "event", "desc": "unconfirmed exit condition: crisis alarm, or bull probability <= exit threshold with close below EMA120 and EMA250."},
        "axis": {"kind": "line", "desc": "plotted 'Neural axis' = EMA 34 of close, coloured by state."},
        "halo_upper": {"kind": "line", "desc": "EMA34 + halo width (ATR based, grows with confidence and risk); band edge. Zone role."},
        "halo_lower": {"kind": "line", "desc": "EMA34 - halo width. Zone role."},
        "long_pulse_level": {"kind": "line", "desc": "halo_lower on bars with long_entry, else NaN (circle position)."},
        "cash_pulse_level": {"kind": "line", "desc": "halo_upper on bars with cash_exit, else NaN (circle position)."},
        "ema120": {"kind": "line", "desc": "EMA 120 (structure line, used in the exit / entry / crisis conditions)."},
        "ema250": {"kind": "line", "desc": "EMA 250 (structure line, used in the exit condition)."},
        "bull_prob": {"kind": "value", "desc": "bull probability = logistic(2.6 * combined score). The model's score. Direction role (compare with thresholds)."},
        "neural_risk": {"kind": "value", "desc": "risk 0..1 from (1 - bull probability), fast drop, drawdown and ATR ratio stress."},
        "neural_out": {"kind": "value", "desc": "raw network output in (-1, 1) (0.0 while the features are not ready)."},
        "combined": {"kind": "value", "desc": "blended score of network and structural score, clamped to [-1, 1]."},
        "structural": {"kind": "value", "desc": "fixed-weight structural score of the features, clamped to [-1, 1] (the baseline)."},
        "live_skill": {"kind": "value", "desc": "1 - model error / baseline error of the running audit; NaN while unresolved."},
        "neural_influence": {"kind": "value", "desc": "weight of the network in the blend (0.2 .. 0.7, ramp while learning)."},
        "resolved_samples": {"kind": "value", "desc": "number of resolved audit samples so far (compared with the warm-up count)."},
        "confidence": {"kind": "value", "desc": "abs(bull probability - 0.5) * 2."},
        "entry_count": {"kind": "value", "desc": "confirmation counter of entry conditions while in cash (end of bar)."},
        "exit_count": {"kind": "value", "desc": "confirmation counter of exit conditions while long (end of bar)."},
        "entry_threshold": {"kind": "value", "desc": "entry probability threshold of the chosen selectivity (0.51 / 0.55 / 0.59)."},
        "exit_threshold": {"kind": "value", "desc": "exit probability threshold of the chosen selectivity (0.43 / 0.39 / 0.35)."},
        "entry_confirm_n": {"kind": "value", "desc": "confirmations needed to enter (2 / 3 / 5 by response)."},
        "exit_confirm_n": {"kind": "value", "desc": "confirmations needed to exit (1 / 2 / 3 by response)."},
        "return10": {"kind": "value", "desc": "close / close[10] - 1 (0 while unavailable)."},
        "drawdown63": {"kind": "value", "desc": "close / highest close of 63 bars - 1."},
        "vol_ratio": {"kind": "value", "desc": "ATR14 / SMA(ATR14, 100) (1 while unavailable)."},
        "fast_drop_thr": {"kind": "value", "desc": "max(0.06, 6 * ATR14 / close): the fast-drop threshold of the first crisis leg."},
        "f_pressure": {"kind": "value", "desc": "feature 6: candle body share of the range times relative volume / 2, clamped (volume dependent)."},
        "model_equity": {"kind": "value", "desc": "the script's lagged long/cash equity of its own audit (data-window plot); display of the script, not a result of ours."},
        "hold_equity": {"kind": "value", "desc": "the script's buy-and-hold equity of its own audit (data-window plot)."},
        "model_max_dd": {"kind": "value", "desc": "the script's audit maximum drawdown of the lagged long/cash equity (dashboard)."},
        "hold_max_dd": {"kind": "value", "desc": "the script's audit maximum drawdown of buy-and-hold (dashboard)."},
    },
}

RMS_DECAY = 0.99
EPSILON = 0.000001
REGULARIZATION = 0.0002
N_IN = 6
N_HID = 5
_RESP = {"Fast": (60, 5, 0.0045, 100, 2, 1), "Balanced": (100, 8, 0.0030, 150, 3, 2), "Smooth": (160, 13, 0.0018, 220, 5, 3)}
_SEL = {"Responsive": (0.51, 0.43), "Balanced": (0.55, 0.39), "Selective": (0.59, 0.35)}


def _clamp(v, lo, hi):
    return T.math_max(np.full(len(v), lo), T.math_min(np.full(len(v), hi), v))


def _safe(num, den, fb):
    num = np.asarray(num, dtype=np.float64)
    den = np.asarray(den, dtype=np.float64)
    bad = np.isnan(num) | np.isnan(den) | (np.abs(den) <= 0.0000000001)
    with np.errstate(all="ignore"):
        return np.where(bad, fb, num / np.where(bad, 1.0, den))


@nb.njit(cache=True)
def _tanh(v):
    b = max(-10.0, min(10.0, v)) if v == v else v
    return 2.0 / (1.0 + math.exp(-2.0 * b)) - 1.0


@nb.njit(cache=True)
def _upd(w, m, idx, g, rate, pen):
    pm = m[idx]
    nm = RMS_DECAY * pm + (1.0 - RMS_DECAY) * g * g
    pw = w[idx]
    nw = pw + rate * g / math.sqrt(nm + EPSILON) - rate * pen * pw
    m[idx] = nm
    w[idx] = nw


@nb.njit(cache=True)
def _predict(iw, hb, ow, ob, f):
    hid = np.zeros(N_HID)
    for h in range(N_HID):
        act = hb[h]
        for k in range(N_IN):
            act += iw[h * N_IN + k] * f[k]
        hid[h] = _tanh(act)
    act = ob
    for h in range(N_HID):
        act += ow[h] * hid[h]
    return _tanh(act)


@nb.njit(cache=True)
def _learn(F, ready, can, tgt, structural, horizon, rate):
    n = F.shape[0]
    iw = np.zeros(N_IN * N_HID)
    hb = np.zeros(N_HID)
    ow = np.zeros(N_HID)
    ob = 0.0
    im = np.zeros(N_IN * N_HID)
    hbm = np.zeros(N_HID)
    om = np.zeros(N_HID)
    obm = 0.0
    for i in range(N_IN * N_HID):
        iw[i] = math.sin((i + 1) * 12.9898) * 0.10
    for i in range(N_HID):
        ow[i] = math.sin((i + 1) * 7.233) * 0.08
    out = np.zeros(n)
    resolved = np.zeros(n)
    me = np.full(n, np.nan)
    be = np.full(n, np.nan)
    cnt = 0
    mod_err = np.nan
    base_err = np.nan
    th = np.zeros(N_HID)
    hg = np.zeros(N_HID)
    for i in range(n):
        if can[i]:
            f = F[i - horizon]
            for h in range(N_HID):
                act = hb[h]
                for k in range(N_IN):
                    act += iw[h * N_IN + k] * f[k]
                th[h] = _tanh(act)
            tact = ob
            for h in range(N_HID):
                tact += ow[h] * th[h]
            tout = _tanh(tact)
            err = tgt[i] - tout
            err = max(-0.50, min(0.50, err)) if err == err else err
            og = err * (1.0 - tout * tout)
            for h in range(N_HID):
                hg[h] = og * ow[h] * (1.0 - th[h] * th[h])
            for h in range(N_HID):
                _upd(ow, om, h, og * th[h], rate, REGULARIZATION)
            obm = RMS_DECAY * obm + (1.0 - RMS_DECAY) * og * og
            ob = ob + rate * og / math.sqrt(obm + EPSILON)
            for h in range(N_HID):
                g = hg[h]
                for k in range(N_IN):
                    _upd(iw, im, h * N_IN + k, g * f[k], rate, REGULARIZATION)
                _upd(hb, hbm, h, g, rate, 0.0)
        out[i] = _predict(iw, hb, ow, ob, F[i]) if ready[i] else 0.0
        if can[i]:
            pp = out[i - horizon]
            pb = structural[i - horizon]
            if pp == pp and pb == pb:
                cm = abs(tgt[i] - pp)
                cb = abs(tgt[i] - pb)
                mod_err = cm if mod_err != mod_err else mod_err * 0.98 + cm * 0.02
                base_err = cb if base_err != base_err else base_err * 0.98 + cb * 0.02
                cnt += 1
        resolved[i] = cnt
        me[i] = mod_err
        be[i] = base_err
    return out, resolved, me, be


def _infer_daily(t):
    t = np.asarray(t, dtype=np.int64)
    if len(t) < 2:
        return False
    med = float(np.median(np.diff(t)))
    return 82800.0 <= med <= 90000.0


def compute(bars, response="Balanced", selectivity="Balanced", enforce_daily=True, audit_start_ms=1420070400000, cost_pct=0.07, mintick=0.0, is_daily=None):
    """enforce_daily (published default True): raise RuntimeError on a chart that is not 1D, as the script's runtime error on the first bar; False = run on any bar size.
    is_daily (default None = decided from the bar spacing: median spacing between 23 h and 25 h): override of the platform's own 1D flag.
    mintick (ASSUMED 0.0): the symbol's minimum price step; it enters only as a floor, 4 * mintick, under the ATR of the target scaling. Pass the instrument's real value to reproduce the platform.
    audit_start_ms / cost_pct: the script's audit inputs (start time in ms, one-way cost in percent); they change only the equity / drawdown value outputs."""
    if response not in _RESP or selectivity not in _SEL:
        raise ValueError("response must be Fast / Balanced / Smooth and selectivity Responsive / Balanced / Selective")
    daily = _infer_daily(bars["t"]) if is_daily is None else bool(is_daily)
    if enforce_daily and not daily:
        raise RuntimeError("designed for confirmed 1D bars only (enforce_daily=True)")
    norm_len, hor, lr, warm, entry_n, exit_n = _RESP[response]
    entry_thr, exit_thr = _SEL[selectivity]
    o, h, l, c, v = (np.asarray(bars[x], dtype=np.float64) for x in ("o", "h", "l", "c", "v"))
    tms = np.asarray(bars["t"], dtype=np.int64) * 1000
    n = len(c)
    idx = np.arange(n)

    atr14 = T.atr(h, l, c, 14)
    ema21, ema34, ema55, ema120, ema250 = (T.ema(c, k) for k in (21, 34, 55, 120, 250))
    f_level = _clamp(_safe(ema21 - ema55, atr14, 0.0) / 3.0, -1.0, 1.0)
    f_slope = _clamp((T.rsi(c, 14) - 50.0) / 50.0, -1.0, 1.0)
    f_curve = _clamp(_safe(c - T.linreg(c, 20, 0), atr14, 0.0) / 2.0, -1.0, 1.0)
    abs_path = T.msum(np.abs(T.change(c)), 10)
    f_trend = _clamp(_safe(c - T.shift(c, 10), abs_path, 0.0), -1.0, 1.0)
    f_vol = _clamp(_safe(atr14, T.sma(atr14, norm_len), 1.0) - 1.0, -1.0, 1.0)
    usable = np.where(np.isnan(v), 1.0, v)
    rel_vol = _clamp(_safe(usable, T.sma(usable, 50), 1.0), 0.0, 3.0)
    f_press = _clamp(_safe(c - o, h - l, 0.0) * rel_vol / 2.0, -1.0, 1.0)
    F = np.ascontiguousarray(np.column_stack([f_level, f_slope, f_curve, f_trend, f_vol, f_press]))
    ready = ~(np.isnan(F).any(axis=1))
    can = (idx > norm_len + hor + 60) & ready
    tgt = np.full(n, np.nan)
    if can.any():
        den = T.math_max(T.shift(atr14, hor), np.full(n, mintick * 4))
        t_all = _clamp(_safe(c - T.shift(c, hor), den, 0.0), -1.0, 1.0)
        tgt = np.where(can, t_all, np.nan)
    structural = _clamp(f_level * 0.32 + f_slope * 0.13 + f_curve * 0.10 + f_trend * 0.35 - f_vol * 0.10, -1.0, 1.0)
    neural, resolved, me, be = _learn(F, ready, can, tgt, structural, hor, lr)

    with np.errstate(invalid="ignore", divide="ignore"):
        live_skill = np.where(np.isnan(me) | np.isnan(be) | (be <= EPSILON), np.nan, 1.0 - me / be)
        warmed = resolved >= warm
        ramp = np.minimum(0.30, resolved * 0.30 / warm)
        infl = np.where(~warmed, ramp, np.where(~np.isnan(live_skill) & (live_skill > 0.0), _clamp(0.45 + live_skill, 0.35, 0.70), 0.20))
    combined = _clamp(neural * infl + structural * (1.0 - infl), -1.0, 1.0)
    with np.errstate(all="ignore"):
        bull = 1.0 / (1.0 + np.exp(-_clamp(combined * 2.60, -30.0, 30.0)))
    ret10 = _safe(c, T.shift(c, 10), 1.0) - 1.0
    dd63 = _safe(c, T.highest(c, 63), 1.0) - 1.0
    vr = _safe(atr14, T.sma(atr14, 100), 1.0)
    fast_thr = T.math_max(np.full(n, 0.06), _safe(atr14, c, 0.01) * 6.0)
    drop_s = _clamp(-ret10 / fast_thr, 0.0, 1.0)
    dd_s = _clamp(-dd63 / 0.14, 0.0, 1.0)
    vol_s = _clamp((vr - 1.0) / 1.20, 0.0, 1.0)
    risk = _clamp((1.0 - bull) * 0.45 + drop_s * 0.25 + dd_s * 0.15 + vol_s * 0.15, 0.0, 1.0)
    with np.errstate(invalid="ignore"):
        leg1 = (ret10 <= -fast_thr) & (vr >= 1.45)
        leg2 = (dd63 <= -0.14) & (c < ema120) & (vr >= 1.25)
        crisis = leg1 | leg2
        raw_exit = crisis | ((bull <= exit_thr) & (c < ema120) & (c < ema250))
        raw_entry = (bull >= entry_thr) & (c > ema34) & ((c > T.shift(c, 20)) | (c > ema120))

    model_long = np.zeros(n)
    ec_a = np.zeros(n)
    xc_a = np.zeros(n)
    t_long = np.zeros(n, dtype=bool)
    t_cash = np.zeros(n, dtype=bool)
    ml, ec, xc = True, 0, 0
    for i in range(n):
        prev = ml
        if ready[i]:
            if ml:
                xc = xc + 1 if raw_exit[i] else 0
                ec = 0
                if crisis[i] or xc >= exit_n:
                    ml = False
                    xc = 0
            else:
                ec = ec + 1 if (raw_entry[i] and not crisis[i]) else 0
                xc = 0
                if ec >= entry_n:
                    ml = True
                    ec = 0
        model_long[i] = 1.0 if ml else 0.0
        ec_a[i], xc_a[i] = ec, xc
        t_long[i] = ml and not prev
        t_cash[i] = (not ml) and prev
    with np.errstate(invalid="ignore"):
        watch = (model_long == 1.0) & (raw_exit | (risk >= 0.55))
    display = np.where(model_long == 1.0, np.where(watch, 1.0, 2.0), 0.0)
    conf = np.abs(bull - 0.50) * 2.0
    width = atr14 * (0.10 + conf * 0.32 + risk * 0.18)
    h_up = ema34 + width
    h_lo = ema34 - width

    cost = cost_pct / 100.0
    meq = np.ones(n)
    heq = np.ones(n)
    mdd = np.zeros(n)
    hdd = np.zeros(n)
    me_, he_, mp, hp, md, hd = 1.0, 1.0, 1.0, 1.0, 0.0, 0.0
    for i in range(n):
        cur = model_long[i - 1] == 1.0 if i > 0 else True
        pre = model_long[i - 2] == 1.0 if i > 1 else True
        c1 = c[i - 1] if i > 0 else np.nan
        sr = lambda a, b, fb: fb if (a != a or b != b or abs(b) <= 0.0000000001) else a / b       # noqa: E731
        overnight = sr(o[i], c1, 1.0) - 1.0 if pre else 0.0
        intraday = sr(c[i], o[i], 1.0) - 1.0 if cur else 0.0
        gross = (1.0 + overnight) * (1.0 + intraday) - 1.0
        tcost = cost if cur != pre else 0.0
        net = max(-0.999, gross - tcost)
        hold = sr(c[i], c1, 1.0) - 1.0
        tprev = tms[i - 1] if i > 0 else 0
        begins = tms[i] >= audit_start_ms and tprev < audit_start_ms
        active = tms[i] >= audit_start_ms and not np.isnan(c1)
        if begins:
            me_, he_, mp, hp, md, hd = 1.0, 1.0, 1.0, 1.0, 0.0, 0.0
        elif active:
            me_ *= 1.0 + net
            he_ *= 1.0 + hold
            mp = max(mp, me_)
            hp = max(hp, he_)
            md = max(md, 1.0 - me_ / mp)
            hd = max(hd, 1.0 - he_ / hp)
        meq[i], heq[i], mdd[i], hdd[i] = me_, he_, md, hd

    return {
        "model_long": model_long, "watch": watch.astype(np.float64), "display_state": display,
        "long_entry": t_long, "cash_exit": t_cash, "crisis_alarm": crisis, "crisis_alert": crisis & ~np.r_[False, crisis[:-1]],
        "crisis_fast_leg": leg1, "crisis_slow_leg": leg2, "raw_entry": raw_entry, "raw_exit": raw_exit,
        "axis": ema34, "halo_upper": h_up, "halo_lower": h_lo, "long_pulse_level": np.where(t_long, h_lo, np.nan), "cash_pulse_level": np.where(t_cash, h_up, np.nan),
        "ema120": ema120, "ema250": ema250,
        "bull_prob": bull, "neural_risk": risk, "neural_out": neural, "combined": combined, "structural": structural, "live_skill": live_skill, "neural_influence": infl,
        "resolved_samples": resolved, "confidence": conf, "entry_count": ec_a, "exit_count": xc_a,
        "entry_threshold": np.full(n, entry_thr), "exit_threshold": np.full(n, exit_thr), "entry_confirm_n": np.full(n, float(entry_n)), "exit_confirm_n": np.full(n, float(exit_n)),
        "return10": ret10, "drawdown63": dd63, "vol_ratio": vr, "fast_drop_thr": fast_thr, "f_pressure": f_press,
        "model_equity": meq, "hold_equity": heq, "model_max_dd": mdd, "hold_max_dd": hdd,
    }
