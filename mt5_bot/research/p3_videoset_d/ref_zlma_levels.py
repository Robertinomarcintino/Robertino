# -*- coding: utf-8 -*-
"""Second, independent port of the 'Zero-Lag MA Trend Levels' overlay (Pine version 5), bar by bar from the Pine text; the box object is modelled as a pair of held numbers. Does not import the fast port."""
from __future__ import annotations

import numpy as np

from . import pine_ref as pr

NAN = float("nan")


def compute(bars: dict, length: int = 15, show_levels: bool = True, atr_len: int = 200) -> dict:
    n = len(bars["t"])
    hi = [float(x) for x in bars["h"]]
    lo = [float(x) for x in bars["l"]]
    cl = [float(x) for x in bars["c"]]
    atr = pr.atr(hi, lo, cl, atr_len)
    ema = pr.ema(cl, length)
    corr = [cl[i] + (cl[i] - ema[i]) for i in range(n)]
    zl = pr.ema(corr, length)
    keys = ["zlma", "ema", "zlma_dir", "ema_state", "signal_up", "signal_dn", "atr_level", "box_top", "box_bottom", "box_side", "retest_dn", "retest_up", "retest_dn_level", "retest_up_level"]
    out = {k: [] for k in keys}
    box_top, box_bot, box_side = [], [], []      # what box1.get_top() / get_bottom() return on each bar (na while there is no box)
    chk_hist = []
    cur_t, cur_b, cur_s = NAN, NAN, 0.0
    for i in range(n):
        z, e = zl[i], ema[i]
        zp, ep = pr.back(zl, i, 1), pr.back(ema, i, 1)
        sup = bool(z > e and zp <= ep)
        sdn = bool(z < e and zp >= ep)
        z3 = pr.back(zl, i, 3)
        chk = sup or sdn
        if show_levels:
            if sup:
                cur_t, cur_b, cur_s = z, z - atr[i], 1.0
            elif sdn:
                cur_t, cur_b, cur_s = z + atr[i], z, -1.0
        box_top.append(cur_t); box_bot.append(cur_b); box_side.append(cur_s)
        chk_prev = chk_hist[i - 1] if i >= 1 else False
        chk_hist.append(chk)
        bot_p = box_bot[i - 1] if i >= 1 else NAN
        top_p = box_top[i - 1] if i >= 1 else NAN
        hp, lp = pr.back(hi, i, 1), pr.back(lo, i, 1)
        rdn = rup = False
        if show_levels:
            # first switch case; the second case is only looked at when the first is false
            if hi[i] < cur_b and hp >= bot_p and (not chk_prev) and (not chk) and e > z:
                rdn = True
            elif lo[i] > cur_t and lp <= top_p and (not chk) and (not chk_prev) and e < z:
                rup = True
        out["zlma"].append(z)
        out["ema"].append(e)
        out["zlma_dir"].append(1.0 if z > z3 else (-1.0 if z < z3 else 0.0))
        out["ema_state"].append(1.0 if e < z else -1.0)
        out["signal_up"].append(sup)
        out["signal_dn"].append(sdn)
        out["atr_level"].append(atr[i])
        out["box_top"].append(cur_t if show_levels else NAN)
        out["box_bottom"].append(cur_b if show_levels else NAN)
        out["box_side"].append(cur_s if show_levels else 0.0)
        out["retest_dn"].append(rdn)
        out["retest_up"].append(rup)
        out["retest_dn_level"].append(hp if rdn else NAN)
        out["retest_up_level"].append(lp if rup else NAN)
    return {k: np.array(v, dtype=float) for k, v in out.items()}
