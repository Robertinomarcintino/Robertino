# -*- coding: utf-8 -*-
"""Reference port of the 'Machine Learning Neural Network Engine' indicator, written bar by bar from the Pine v6 source in plain Python (lists as Pine arrays, helper functions as in the script;
built-ins from pine_ref). Independent of ind_ml_nn_engine.py. Same keyword arguments and output keys."""
from __future__ import annotations

import math

import numpy as np

from . import pine_ref as P

NAN = float("nan")
RMS_DECAY = 0.99
EPSILON = 0.000001
REGULARIZATION = 0.0002
INPUT_COUNT = 6
HIDDEN_COUNT = 5


def _isn(v):
    return v != v


def _mx(a, b):
    return NAN if (_isn(a) or _isn(b)) else (a if a >= b else b)


def _mn(a, b):
    return NAN if (_isn(a) or _isn(b)) else (a if a <= b else b)


def f_clamp(value, floor, ceiling):
    return _mx(floor, _mn(ceiling, value))


def f_safe_ratio(num, den, fallback):
    if _isn(num) or _isn(den) or abs(den) <= 0.0000000001:
        return fallback
    return num / den


def f_tanh(value):
    bounded = f_clamp(value, -10.0, 10.0)
    return 2.0 / (1.0 + P._exp(-2.0 * bounded)) - 1.0


def f_sigmoid(value):
    return 1.0 / (1.0 + P._exp(-f_clamp(value, -30.0, 30.0)))


def f_rms_update(weights, moments, index, gradient, rate, penalty):
    previous_moment = moments[index]
    next_moment = RMS_DECAY * previous_moment + (1.0 - RMS_DECAY) * gradient * gradient
    previous_weight = weights[index]
    next_weight = previous_weight + rate * gradient / math.sqrt(next_moment + EPSILON) - rate * penalty * previous_weight
    moments[index] = next_moment
    weights[index] = next_weight


def compute(bars, response="Balanced", selectivity="Balanced", enforce_daily=True, audit_start_ms=1420070400000, cost_pct=0.07, mintick=0.0, is_daily=None):
    if response not in ("Fast", "Balanced", "Smooth") or selectivity not in ("Responsive", "Balanced", "Selective"):
        raise ValueError("bad response / selectivity")
    tlist = [int(x) for x in bars["t"]]
    if is_daily is None:
        diffs = sorted(tlist[i] - tlist[i - 1] for i in range(1, len(tlist)))
        if not diffs:
            daily = False
        else:
            k = len(diffs)
            med = float(diffs[k // 2]) if k % 2 == 1 else (diffs[k // 2 - 1] + diffs[k // 2]) / 2.0
            daily = 82800.0 <= med <= 90000.0
    else:
        daily = bool(is_daily)
    if enforce_daily and not daily:
        raise RuntimeError("designed for confirmed 1D bars only (enforce_daily=True)")

    norm_len = 60 if response == "Fast" else 160 if response == "Smooth" else 100
    horizon = 5 if response == "Fast" else 13 if response == "Smooth" else 8
    rate = 0.0045 if response == "Fast" else 0.0018 if response == "Smooth" else 0.0030
    warm = 100 if response == "Fast" else 220 if response == "Smooth" else 150
    entry_thr = 0.51 if selectivity == "Responsive" else 0.59 if selectivity == "Selective" else 0.55
    exit_thr = 0.43 if selectivity == "Responsive" else 0.35 if selectivity == "Selective" else 0.39
    entry_n = 2 if response == "Fast" else 5 if response == "Smooth" else 3
    exit_n = 1 if response == "Fast" else 3 if response == "Smooth" else 2

    O = [float(x) for x in bars["o"]]
    H = [float(x) for x in bars["h"]]
    L = [float(x) for x in bars["l"]]
    C = [float(x) for x in bars["c"]]
    V = [float(x) for x in bars["v"]]
    n = len(C)

    atr14 = P.atr(H, L, C, 14)
    ema21, ema34, ema55 = P.ema(C, 21), P.ema(C, 34), P.ema(C, 55)
    ema120, ema250 = P.ema(C, 120), P.ema(C, 250)
    rsi14 = P.rsi(C, 14)
    reg = P.linreg(C, 20, 0)
    chg = P.change(C)
    abs_path = P.msum([abs(x) for x in chg], 10)
    atr_avg = P.sma(atr14, norm_len)
    usable = [1.0 if _isn(x) else x for x in V]
    vol_avg = P.sma(usable, 50)
    hi63 = P.highest(C, 63)
    atr_avg100 = P.sma(atr14, 100)

    f_level, f_slope, f_curve, f_trend, f_vol, f_press = [], [], [], [], [], []
    for i in range(n):
        f_level.append(f_clamp(f_safe_ratio(ema21[i] - ema55[i], atr14[i], 0.0) / 3.0, -1.0, 1.0))
        f_slope.append(f_clamp((rsi14[i] - 50.0) / 50.0, -1.0, 1.0))
        f_curve.append(f_clamp(f_safe_ratio(C[i] - reg[i], atr14[i], 0.0) / 2.0, -1.0, 1.0))
        c10 = C[i - 10] if i >= 10 else NAN
        f_trend.append(f_clamp(f_safe_ratio(C[i] - c10, abs_path[i], 0.0), -1.0, 1.0))
        f_vol.append(f_clamp(f_safe_ratio(atr14[i], atr_avg[i], 1.0) - 1.0, -1.0, 1.0))
        rel = f_clamp(f_safe_ratio(usable[i], vol_avg[i], 1.0), 0.0, 3.0)
        f_press.append(f_clamp(f_safe_ratio(C[i] - O[i], H[i] - L[i], 0.0) * rel / 2.0, -1.0, 1.0))

    input_w = [0.0] * (INPUT_COUNT * HIDDEN_COUNT)
    hidden_b = [0.0] * HIDDEN_COUNT
    output_w = [0.0] * HIDDEN_COUNT
    output_b = 0.0
    input_m = [0.0] * (INPUT_COUNT * HIDDEN_COUNT)
    hidden_bm = [0.0] * HIDDEN_COUNT
    output_m = [0.0] * HIDDEN_COUNT
    output_bm = 0.0
    for index in range(INPUT_COUNT * HIDDEN_COUNT):
        input_w[index] = math.sin((index + 1) * 12.9898) * 0.10
    for hidden in range(HIDDEN_COUNT):
        output_w[hidden] = math.sin((hidden + 1) * 7.233) * 0.08

    def f_feature(index, a, b, c, d, e, f):
        return a if index == 0 else b if index == 1 else c if index == 2 else d if index == 3 else e if index == 4 else f

    def f_predict(a, b, c, d, e, f):
        hv = [0.0] * HIDDEN_COUNT
        for hidden in range(HIDDEN_COUNT):
            activation = hidden_b[hidden]
            for feature in range(INPUT_COUNT):
                activation += input_w[hidden * INPUT_COUNT + feature] * f_feature(feature, a, b, c, d, e, f)
            hv[hidden] = f_tanh(activation)
        activation = output_b
        for hidden in range(HIDDEN_COUNT):
            activation += output_w[hidden] * hv[hidden]
        return f_tanh(activation)

    neural, structural_l, bull_l, risk_l, combined_l, skill_l, infl_l, resolved_l, conf_l = [], [], [], [], [], [], [], [], []
    ret10_l, dd63_l, vr_l, fthr_l = [], [], [], []
    crisis_l, leg1_l, leg2_l, rawx_l, rawe_l = [], [], [], [], []
    model_long_l, ec_l, xc_l, tl_l, tc_l, watch_l, disp_l = [], [], [], [], [], [], []
    width_l = []
    model_error = NAN
    baseline_error = NAN
    resolved = 0
    model_long = True
    entry_count = 0
    exit_count = 0
    for i in range(n):
        ready = not (_isn(f_level[i]) or _isn(f_slope[i]) or _isn(f_curve[i]) or _isn(f_trend[i]) or _isn(f_vol[i]) or _isn(f_press[i]))
        can_resolve = i > norm_len + horizon + 60 and ready
        atr_h = atr14[i - horizon] if i - horizon >= 0 else NAN
        c_h = C[i - horizon] if i - horizon >= 0 else NAN
        if can_resolve:
            resolved_target = f_clamp(f_safe_ratio(C[i] - c_h, _mx(atr_h, mintick * 4), 0.0), -1.0, 1.0)
        else:
            resolved_target = NAN
        if can_resolve:
            j = i - horizon
            tA, tB, tC, tD, tE, tF = f_level[j], f_slope[j], f_curve[j], f_trend[j], f_vol[j], f_press[j]
            train_hidden = [0.0] * HIDDEN_COUNT
            for hidden in range(HIDDEN_COUNT):
                activation = hidden_b[hidden]
                for feature in range(INPUT_COUNT):
                    activation += input_w[hidden * INPUT_COUNT + feature] * f_feature(feature, tA, tB, tC, tD, tE, tF)
                train_hidden[hidden] = f_tanh(activation)
            train_act = output_b
            for hidden in range(HIDDEN_COUNT):
                train_act += output_w[hidden] * train_hidden[hidden]
            train_out = f_tanh(train_act)
            clipped = f_clamp(resolved_target - train_out, -0.50, 0.50)
            out_grad = clipped * (1.0 - train_out * train_out)
            hidden_grads = [0.0] * HIDDEN_COUNT
            for hidden in range(HIDDEN_COUNT):
                hv = train_hidden[hidden]
                old_ow = output_w[hidden]
                hidden_grads[hidden] = out_grad * old_ow * (1.0 - hv * hv)
            for hidden in range(HIDDEN_COUNT):
                f_rms_update(output_w, output_m, hidden, out_grad * train_hidden[hidden], rate, REGULARIZATION)
            output_bm = RMS_DECAY * output_bm + (1.0 - RMS_DECAY) * out_grad * out_grad
            output_b = output_b + rate * out_grad / math.sqrt(output_bm + EPSILON)
            for hidden in range(HIDDEN_COUNT):
                hg = hidden_grads[hidden]
                for feature in range(INPUT_COUNT):
                    f_rms_update(input_w, input_m, hidden * INPUT_COUNT + feature, hg * f_feature(feature, tA, tB, tC, tD, tE, tF), rate, REGULARIZATION)
                f_rms_update(hidden_b, hidden_bm, hidden, hg, rate, 0.0)
        nout = f_predict(f_level[i], f_slope[i], f_curve[i], f_trend[i], f_vol[i], f_press[i]) if ready else 0.0
        sscore = f_clamp(f_level[i] * 0.32 + f_slope[i] * 0.13 + f_curve[i] * 0.10 + f_trend[i] * 0.35 - f_vol[i] * 0.10, -1.0, 1.0)
        neural.append(nout)
        structural_l.append(sscore)
        past_pred = neural[i - horizon] if i - horizon >= 0 else NAN
        past_base = structural_l[i - horizon] if i - horizon >= 0 else NAN
        if can_resolve and not _isn(past_pred) and not _isn(past_base):
            cur_m = abs(resolved_target - past_pred)
            cur_b = abs(resolved_target - past_base)
            model_error = cur_m if _isn(model_error) else model_error * 0.98 + cur_m * 0.02
            baseline_error = cur_b if _isn(baseline_error) else baseline_error * 0.98 + cur_b * 0.02
            resolved += 1
        live_skill = NAN if (_isn(model_error) or _isn(baseline_error) or baseline_error <= EPSILON) else 1.0 - model_error / baseline_error
        warmed = resolved >= warm
        if not warmed:
            infl = _mn(0.30, resolved * 0.30 / warm)
        elif (not _isn(live_skill)) and live_skill > 0.0:
            infl = f_clamp(0.45 + live_skill, 0.35, 0.70)
        else:
            infl = 0.20
        combined = f_clamp(nout * infl + sscore * (1.0 - infl), -1.0, 1.0)
        bull = f_sigmoid(combined * 2.60)

        c10 = C[i - 10] if i >= 10 else NAN
        ret10 = f_safe_ratio(C[i], c10, 1.0) - 1.0
        dd63 = f_safe_ratio(C[i], hi63[i], 1.0) - 1.0
        vr = f_safe_ratio(atr14[i], atr_avg100[i], 1.0)
        fast_thr = _mx(0.06, f_safe_ratio(atr14[i], C[i], 0.01) * 6.0)
        drop_s = f_clamp(-ret10 / fast_thr, 0.0, 1.0)
        dd_s = f_clamp(-dd63 / 0.14, 0.0, 1.0)
        vol_s = f_clamp((vr - 1.0) / 1.20, 0.0, 1.0)
        risk = f_clamp((1.0 - bull) * 0.45 + drop_s * 0.25 + dd_s * 0.15 + vol_s * 0.15, 0.0, 1.0)
        leg1 = bool(ret10 <= -fast_thr and vr >= 1.45)
        leg2 = bool(dd63 <= -0.14 and C[i] < ema120[i] and vr >= 1.25)
        crisis = leg1 or leg2
        raw_exit = bool(crisis or (bull <= exit_thr and C[i] < ema120[i] and C[i] < ema250[i]))
        c20 = C[i - 20] if i >= 20 else NAN
        raw_entry = bool(bull >= entry_thr and C[i] > ema34[i] and (C[i] > c20 or C[i] > ema120[i]))

        previous_long = model_long
        if ready:
            if model_long:
                exit_count = exit_count + 1 if raw_exit else 0
                entry_count = 0
                if crisis or exit_count >= exit_n:
                    model_long = False
                    exit_count = 0
            else:
                entry_count = entry_count + 1 if (raw_entry and not crisis) else 0
                exit_count = 0
                if entry_count >= entry_n:
                    model_long = True
                    entry_count = 0
        transition_long = model_long and not previous_long
        transition_cash = (not model_long) and previous_long
        watch_state = model_long and (raw_exit or risk >= 0.55)
        display = (1 if watch_state else 2) if model_long else 0
        confidence = abs(bull - 0.50) * 2.0
        hw = atr14[i] * (0.10 + confidence * 0.32 + risk * 0.18)

        bull_l.append(bull); risk_l.append(risk); combined_l.append(combined); skill_l.append(live_skill); infl_l.append(infl)
        resolved_l.append(float(resolved)); conf_l.append(confidence)
        ret10_l.append(ret10); dd63_l.append(dd63); vr_l.append(vr); fthr_l.append(fast_thr)
        crisis_l.append(crisis); leg1_l.append(leg1); leg2_l.append(leg2); rawx_l.append(raw_exit); rawe_l.append(raw_entry)
        model_long_l.append(1.0 if model_long else 0.0); ec_l.append(float(entry_count)); xc_l.append(float(exit_count))
        tl_l.append(bool(transition_long)); tc_l.append(bool(transition_cash)); watch_l.append(1.0 if watch_state else 0.0); disp_l.append(float(display))
        width_l.append(hw)

    # honest long / cash comparison of the script (its own display)
    one_way = cost_pct / 100.0
    model_eq = hold_eq = model_peak = hold_peak = 1.0
    model_dd = hold_dd = 0.0
    meq, heq, mdd, hdd = [], [], [], []
    for i in range(n):
        cur = (model_long_l[i - 1] == 1.0) if i > 0 else True
        pre = (model_long_l[i - 2] == 1.0) if i > 1 else True
        c1 = C[i - 1] if i > 0 else NAN
        overnight = f_safe_ratio(O[i], c1, 1.0) - 1.0 if pre else 0.0
        intraday = f_safe_ratio(C[i], O[i], 1.0) - 1.0 if cur else 0.0
        gross = (1.0 + overnight) * (1.0 + intraday) - 1.0
        tcost = one_way if cur != pre else 0.0
        net = _mx(-0.999, gross - tcost)
        hold = f_safe_ratio(C[i], c1, 1.0) - 1.0
        tnow = tlist[i] * 1000
        tprev = tlist[i - 1] * 1000 if i > 0 else 0
        begins = tnow >= audit_start_ms and tprev < audit_start_ms
        active = tnow >= audit_start_ms and not _isn(c1)
        if begins:
            model_eq = hold_eq = model_peak = hold_peak = 1.0
            model_dd = hold_dd = 0.0
        elif active:
            model_eq *= 1.0 + net
            hold_eq *= 1.0 + hold
            model_peak = _mx(model_peak, model_eq)
            hold_peak = _mx(hold_peak, hold_eq)
            model_dd = _mx(model_dd, 1.0 - model_eq / model_peak)
            hold_dd = _mx(hold_dd, 1.0 - hold_eq / hold_peak)
        meq.append(model_eq); heq.append(hold_eq); mdd.append(model_dd); hdd.append(hold_dd)

    crisis_alert = [bool(crisis_l[i] and not (crisis_l[i - 1] if i > 0 else False)) for i in range(n)]
    h_up = [ema34[i] + width_l[i] for i in range(n)]
    h_lo = [ema34[i] - width_l[i] for i in range(n)]
    out = {
        "model_long": model_long_l, "watch": watch_l, "display_state": disp_l,
        "long_entry": tl_l, "cash_exit": tc_l, "crisis_alarm": crisis_l, "crisis_alert": crisis_alert, "crisis_fast_leg": leg1_l, "crisis_slow_leg": leg2_l,
        "raw_entry": rawe_l, "raw_exit": rawx_l,
        "axis": ema34, "halo_upper": h_up, "halo_lower": h_lo,
        "long_pulse_level": [h_lo[i] if tl_l[i] else NAN for i in range(n)], "cash_pulse_level": [h_up[i] if tc_l[i] else NAN for i in range(n)],
        "ema120": ema120, "ema250": ema250,
        "bull_prob": bull_l, "neural_risk": risk_l, "neural_out": neural, "combined": combined_l, "structural": structural_l, "live_skill": skill_l, "neural_influence": infl_l,
        "resolved_samples": resolved_l, "confidence": conf_l, "entry_count": ec_l, "exit_count": xc_l,
        "entry_threshold": [entry_thr] * n, "exit_threshold": [exit_thr] * n, "entry_confirm_n": [float(entry_n)] * n, "exit_confirm_n": [float(exit_n)] * n,
        "return10": ret10_l, "drawdown63": dd63_l, "vol_ratio": vr_l, "fast_drop_thr": fthr_l, "f_pressure": f_press,
        "model_equity": meq, "hold_equity": heq, "model_max_dd": mdd, "hold_max_dd": hdd,
    }
    ev = {"long_entry", "cash_exit", "crisis_alarm", "crisis_alert", "crisis_fast_leg", "crisis_slow_leg", "raw_entry", "raw_exit"}
    return {k: (np.asarray(v, dtype=bool) if k in ev else np.asarray(v, dtype=np.float64)) for k, v in out.items()}
