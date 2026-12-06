# -*- coding: utf-8 -*-
"""Second port of the "Pro Scalper AI" indicator, written from the Pine source text, plain Python, bar by bar, built-ins from pine_ref only. Not derived from ind_pro_scalper.py.

Layout: first the built-in based series (lists), then ONE loop over the bars in which every scalar expression of the script is evaluated in the script's order with explicit na checks.
"""
from __future__ import annotations

import math

from . import pine_ref as R
from .ind_pro_scalper import META          # same keys / defaults (only the metadata is shared, no computation)

NAN = float("nan")


def na(x):
    return x != x


def pmax(a, b):
    return NAN if (na(a) or na(b)) else (a if a > b else b)


def pmin(a, b):
    return NAN if (na(a) or na(b)) else (a if a < b else b)


def prnd(x):
    return math.floor(x + 0.5) if x >= 0 else -math.floor(-x + 0.5)


def compute(bars: dict, **params) -> dict:
    P = dict(META["defaults"])
    bad = set(params) - set(P)
    if bad:
        raise TypeError("unknown parameters %s" % sorted(bad))
    P.update(params)
    if P["use_htf"]:
        raise NotImplementedError("higher-timeframe filter not ported")
    if P["momentum_mode"] not in ("Stochastic RSI", "Fisher RSI", "Williams %R"):
        raise ValueError("momentum_mode")
    if P["base_upper"] <= P["base_lower"]:
        raise ValueError("base upper <= base lower")
    capw = (P["w_trend"] * P["max_trend_factor"] + P["w_momentum"] + P["w_volume"]) if P["use_dynamic_w"] else (P["w_trend"] + P["w_momentum"] + P["w_volume"])
    if capw <= 0.0:
        raise ValueError("no positive weight")

    O = [float(x) for x in bars["o"]]
    H = [float(x) for x in bars["h"]]
    L = [float(x) for x in bars["l"]]
    C = [float(x) for x in bars["c"]]
    V = [float(x) for x in bars["v"]]
    N = len(C)

    # ---- series that come straight from built-ins on the confirmed bars (identity on history)
    # true range as the script's helper writes it
    TR = []
    for i in range(N):
        pc = C[i - 1] if i > 0 else NAN
        TR.append(H[i] - L[i] if na(pc) else max(H[i] - L[i], max(abs(H[i] - pc), abs(L[i] - pc))))
    high_change = R.change(H)
    low_change = R.change(L)
    PDM, MDM = [], []
    for i in range(N):
        up = high_change[i]
        dn = -low_change[i]
        PDM.append(NAN if na(up) else (up if (up > dn and up > 0.0) else 0.0))
        MDM.append(NAN if na(dn) else (dn if (dn > up and dn > 0.0) else 0.0))
    smooth_tr = R.rma(TR, P["di_len"])
    smooth_plus_dm = R.rma(PDM, P["di_len"])
    smooth_minus_dm = R.rma(MDM, P["di_len"])
    DIP, DIM = [], []
    for i in range(N):
        if na(smooth_tr[i]):
            DIP.append(NAN)
            DIM.append(NAN)
        elif smooth_tr[i] > 0.0:
            DIP.append(100.0 * smooth_plus_dm[i] / smooth_tr[i])
            DIM.append(100.0 * smooth_minus_dm[i] / smooth_tr[i])
        else:
            DIP.append(0.0)
            DIM.append(0.0)
    DX = []
    for i in range(N):
        s = DIP[i] + DIM[i]
        if na(s):
            DX.append(NAN)
        elif s > 0.0:
            DX.append(100.0 * abs(DIP[i] - DIM[i]) / s)
        else:
            DX.append(0.0)
    ADX = R.rma(DX, P["adx_len"])
    ATRV = R.rma(TR, P["atr_len"])

    # momentum
    RS = R.rsi(C, P["stoch_rsi_len"])
    SLo = R.lowest(RS, P["stoch_rsi_len"])
    SHi = R.highest(RS, P["stoch_rsi_len"])
    STV = []
    for i in range(N):
        rg = SHi[i] - SLo[i]
        STV.append(NAN if na(rg) else ((RS[i] - SLo[i]) / rg if rg > 0.0 else 0.5))
    KV = R.sma(STV, P["stoch_k_len"])
    DV = R.sma(KV, P["stoch_d_len"])
    FR = R.rsi(C, P["fisher_rsi_len"])
    HHw = R.highest(H, P["wpr_len"])
    LLw = R.lowest(L, P["wpr_len"])
    TDR = R.rsi(C, P["tdi_rsi_len"])
    TDS = R.ema(TDR, P["tdi_signal_len"])
    ML, MS, _h = R.macd(C, 12, 26, 9)

    # volume side: the running balance is a script variable with state
    OBV = []
    for i in range(N):
        if (not na(V[i])) and (not na(C[i])) and i > 0 and (not na(C[i - 1])):
            stp = V[i] if C[i] > C[i - 1] else (-V[i] if C[i] < C[i - 1] else 0.0)
        else:
            stp = 0.0
        OBV.append((OBV[i - 1] if i > 0 else 0.0) + stp)
    OMin = R.lowest(OBV, P["volume_lookback"])
    OMax = R.highest(OBV, P["volume_lookback"])

    # hull (own helper in the script)
    hl = max(1, int(prnd(P["hma_len"] / 2.0)))
    rl = max(1, int(prnd(math.sqrt(P["hma_len"]))))
    Wf = R.wma(C, P["hma_len"])
    Wh = R.wma(C, hl)
    HULL = R.wma([2.0 * Wh[i] - Wf[i] for i in range(N)], rl)

    # AI helper series
    AV = R.linreg(C, P["ai_length"], 0)
    AV1 = R.linreg(C, P["ai_length"], 1)
    APRED = []
    for i in range(N):
        sl = AV[i] - AV1[i]
        APRED.append(AV[i] + sl * P["ai_future"])
    APS = R.sma(APRED, 2)
    APSM = APS if P["ai_smoothing"] else APRED
    ALo = R.lowest(APSM, P["ai_length"])
    AHi = R.highest(APSM, P["ai_length"])

    fish_lim = 0.5 * math.log((1.0 + 0.999) / (1.0 - 0.999))

    # series that depend on the oscillator are built inside the loop; windows are taken from lists grown bar by bar
    OSC, OCH = [], []
    res = {k: [] for k in META["outputs"]}
    a_bb = a_sb = a_bs = a_ss = False
    stored = "Neutral"
    prev_sig = "No Signal"
    sig_names = {"Strong Buy": 2.0, "Strong Sell": -2.0, "Early Buy": 1.0, "Early Sell": -1.0, "No Signal": 0.0}
    st_names = {"Long": 2.0, "Short": -2.0, "EarlyBuy": 1.0, "EarlySell": -1.0, "Neutral": 0.0}

    def win_std(lst, i, n):
        if i - n + 1 < 0:
            return NAN
        w = lst[i - n + 1:i + 1]
        if any(na(t) for t in w):
            return NAN
        m = sum(w) / n
        return math.sqrt(sum((t - m) ** 2 for t in w) / n)

    def win_ext(lst, i, n, hi):
        if i - n + 1 < 0:
            return NAN
        w = lst[i - n + 1:i + 1]
        if any(na(t) for t in w):
            return NAN
        return max(w) if hi else min(w)

    for i in range(N):
        # trend component
        td = 1.0 if DIP[i] > DIM[i] else (-1.0 if DIM[i] > DIP[i] else 0.0)
        ntr = td * pmin(pmax((ADX[i] - 20.0) / 20.0, 0.0), 1.0)
        # volatility
        if (not na(ATRV[i])) and (not na(C[i])):
            nat = ATRV[i] / max(abs(C[i]), P["mintick"])
        else:
            nat = NAN
        # momentum
        if P["momentum_mode"] == "Stochastic RSI":
            mom = (DV[i] - 0.5) * 2.0
        elif P["momentum_mode"] == "Fisher RSI":
            nr = (FR[i] / 100.0) * 2.0 - 1.0
            cl = pmax(pmin(nr, 0.999), -0.999)
            mom = (0.5 * (NAN if na(cl) else math.log((1.0 + cl) / (1.0 - cl)))) / fish_lim
        else:
            pr = HHw[i] - LLw[i]
            if na(pr):
                wv = NAN
            elif pr > 0.0:
                wv = -100.0 * (HHw[i] - C[i]) / pr
            else:
                wv = -50.0
            mom = (wv + 50.0) / 50.0
        # filters
        mb = ML[i] > MS[i]
        ms_ = ML[i] < MS[i]
        rng = H[i] - L[i]
        body = abs(C[i] - O[i])
        upw = H[i] - max(O[i], C[i])
        low = min(O[i], C[i]) - L[i]
        cloc = (C[i] - L[i]) / rng if (not na(rng) and rng > 0.0) else 0.5
        bpin = rng > 0.0 and body > 0.0 and low >= body * 2.0 and upw <= body and cloc >= 0.65
        spin = rng > 0.0 and body > 0.0 and upw >= body * 2.0 and low <= body and cloc <= 0.35
        buy_ok = ((not P["use_macd_filter"]) or mb) and ((not P["use_pinbar_filter"]) or bpin)
        sell_ok = ((not P["use_macd_filter"]) or ms_) and ((not P["use_pinbar_filter"]) or spin)
        # volume normalisation
        orng = OMax[i] - OMin[i]
        if na(V[i]):
            vn = NAN
        elif (not na(orng)) and orng > 0.0:
            vn = ((OBV[i] - OMin[i]) / orng) * 2.0 - 1.0
        else:
            vn = 0.0
        # dynamic factors
        vf = 1.0
        tf = 1.0
        if P["use_dynamic_w"]:
            rv = nat / 0.005 if not na(nat) else 1.0
            ra = ADX[i] / 25.0 if not na(ADX[i]) else 1.0
            vf = min(max(rv, 0.0), P["max_vol_factor"])
            tf = min(max(ra, 0.0), P["max_trend_factor"])
        ewt = P["w_trend"] * tf
        ewv = P["w_volatility"] * vf
        ewm = P["w_momentum"]
        ewvol = P["w_volume"]
        av_t = (not na(ntr)) and ewt > 0.0
        av_m = (not na(mom)) and ewm > 0.0
        av_v = (not na(nat)) and ewv > 0.0
        av_o = (not na(vn)) and ewvol > 0.0
        aw = (ewt if av_t else 0.0) + (ewm if av_m else 0.0) + (ewv if av_v else 0.0) + (ewvol if av_o else 0.0)
        ws = (ewt * ntr if av_t else 0.0) + (ewm * mom if av_m else 0.0) + (ewvol * vn if av_o else 0.0)
        raw = ws / aw if aw > 0.0 else 0.0
        osc = raw * 100.0
        OSC.append(osc)
        sd = win_std(OSC, i, P["osc_lookback"])
        up_t = P["base_upper"] + sd * P["dyn_multiplier"]
        lo_t = P["base_lower"] - sd * P["dyn_multiplier"]
        # AI
        olo = win_ext(OSC, i, P["ai_length"], False)
        ohi = win_ext(OSC, i, P["ai_length"], True)
        orange = pmax(ohi - olo, 0.001)
        arange = AHi[i] - ALo[i]
        omid = (P["base_upper"] + P["base_lower"]) / 2.0
        if (not na(arange)) and arange > 0.0:
            aosc = ((APSM[i] - ALo[i]) / arange) * orange + olo
        else:
            aosc = omid
        abias = (aosc - omid) if P["use_ai"] else 0.0
        if P["use_ai"]:
            adu = up_t + (P["ai_adjustment"] if abias > 0.0 else 0.0)
            adl = lo_t - (P["ai_adjustment"] if abias < 0.0 else 0.0)
        else:
            adu, adl = up_t, lo_t
        # trend
        thma = 1.0 if C[i] > HULL[i] else (-1.0 if C[i] < HULL[i] else 0.0)
        # hysteresis
        OCH.append(osc - OSC[i - 1] if i > 0 else NAN)
        ocv = win_std(OCH, i, P["osc_lookback"])
        gap = (P["base_hyst_gap"] + (0.0 if na(ocv) else ocv) * P["hyst_multiplier"]) if P["use_hysteresis"] else 0.0
        bbe, bbr = P["base_upper"] + gap, P["base_upper"] - gap
        sbe, sbr = P["base_lower"] - gap, P["base_lower"] + gap
        bse, bsr = adu + gap, adu - gap
        sse, ssr = adl - gap, adl + gap
        if P["use_hysteresis"]:
            if not a_bb and osc > bbe:
                a_bb = True
            elif a_bb and osc < bbr:
                a_bb = False
            if not a_sb and osc < sbe:
                a_sb = True
            elif a_sb and osc > sbr:
                a_sb = False
            if not a_bs and osc > bse:
                a_bs = True
            elif a_bs and osc < bsr:
                a_bs = False
            if not a_ss and osc < sse:
                a_ss = True
            elif a_ss and osc > ssr:
                a_ss = False
        else:
            a_bb = osc > P["base_upper"]
            a_sb = osc < P["base_lower"]
            a_bs = osc > adu
            a_ss = osc < adl
        c_sb = a_bs and thma > 0.0 and ADX[i] > 20.0 and buy_ok
        c_ss = a_ss and thma < 0.0 and ADX[i] > 20.0 and sell_ok
        c_eb = a_bb and not a_bs and buy_ok
        c_es = a_sb and not a_ss and sell_ok
        imm = "No Signal"
        if c_sb:
            imm = "Strong Buy"
        elif c_ss:
            imm = "Strong Sell"
        elif c_eb:
            imm = "Early Buy"
        elif c_es:
            imm = "Early Sell"
        if P["use_latching"]:
            if stored == "Neutral":
                if c_eb:
                    stored = "EarlyBuy"
                elif c_es:
                    stored = "EarlySell"
                elif c_sb:
                    stored = "Long"
                elif c_ss:
                    stored = "Short"
            elif stored == "EarlyBuy":
                if c_sb:
                    stored = "Long"
                elif not c_eb:
                    stored = "Neutral"
            elif stored == "Long":
                if c_ss:
                    stored = "Short"
                elif c_es:
                    stored = "EarlySell"
            elif stored == "EarlySell":
                if c_ss:
                    stored = "Short"
                elif not c_es:
                    stored = "Neutral"
            elif stored == "Short":
                if c_sb:
                    stored = "Long"
                elif c_eb:
                    stored = "EarlyBuy"
        sname = {"Long": "Strong Buy", "Short": "Strong Sell", "EarlyBuy": "Early Buy", "EarlySell": "Early Sell"}.get(stored, "No Signal")
        sig = sname if P["use_latching"] else imm
        lat = P["use_latching"]

        r = res
        r["osc"].append(osc)
        r["dyn_upper"].append(bse)
        r["dyn_lower"].append(sse)
        r["ai_bias"].append(abias if P["use_ai"] else NAN)
        r["adx"].append(ADX[i])
        r["di_plus"].append(DIP[i])
        r["di_minus"].append(DIM[i])
        r["momentum"].append(mom)
        r["tdi_rsi"].append(TDR[i])
        r["tdi_signal"].append(TDS[i])
        r["vol_norm"].append(vn)
        r["macd_line"].append(ML[i])
        r["macd_signal"].append(MS[i])
        r["hyst_gap"].append(gap)
        r["adj_upper"].append(adu)
        r["adj_lower"].append(adl)
        r["norm_trend"].append(ntr)
        r["norm_atr"].append(nat)
        r["vol_factor"].append(vf)
        r["trend_factor"].append(tf)
        r["state_code"].append(st_names[stored] if lat else 0.0)
        r["signal_code"].append(sig_names[sig])
        r["active_mask"].append((1 if a_bb else 0) + (2 if a_sb else 0) + (4 if a_bs else 0) + (8 if a_ss else 0))
        r["trend_hma"].append(thma)
        r["htf_trend"].append(0.0)
        r["signal_side"].append(1.0 if sig in ("Strong Buy", "Early Buy") else (-1.0 if sig in ("Strong Sell", "Early Sell") else 0.0))
        r["strong_side"].append(1.0 if sig == "Strong Buy" else (-1.0 if sig == "Strong Sell" else 0.0))
        r["imm_strong_buy"].append((not lat) and imm == "Strong Buy")
        r["imm_strong_sell"].append((not lat) and imm == "Strong Sell")
        r["imm_early_buy"].append((not lat) and imm == "Early Buy")
        r["imm_early_sell"].append((not lat) and imm == "Early Sell")
        r["lat_strong_buy"].append(lat and stored == "Long")
        r["lat_strong_sell"].append(lat and stored == "Short")
        r["lat_early_buy"].append(lat and stored == "EarlyBuy")
        r["lat_early_sell"].append(lat and stored == "EarlySell")
        r["cond_strong_buy"].append(bool(c_sb))
        r["cond_strong_sell"].append(bool(c_ss))
        r["cond_early_buy"].append(bool(c_eb))
        r["cond_early_sell"].append(bool(c_es))
        r["strong_buy_start"].append(sig == "Strong Buy" and prev_sig != "Strong Buy")
        r["strong_sell_start"].append(sig == "Strong Sell" and prev_sig != "Strong Sell")
        r["early_buy_start"].append(sig == "Early Buy" and prev_sig != "Early Buy")
        r["early_sell_start"].append(sig == "Early Sell" and prev_sig != "Early Sell")
        prev_sig = sig

    import numpy as np
    return {k: np.asarray(v, dtype=np.float64) for k, v in res.items()}
