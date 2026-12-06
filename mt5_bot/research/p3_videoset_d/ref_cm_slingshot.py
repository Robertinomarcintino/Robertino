# -*- coding: utf-8 -*-
"""Second, independent port of the 'CM Sling Shot System' overlay: bar by bar, written from the Pine text, built-ins from pine_ref. Does not import the fast port."""
from __future__ import annotations

import numpy as np

from . import pine_ref as pr

NAN = float("nan")


def compute(bars: dict, slow_len: int = 62, fast_len: int = 38) -> dict:
    n = len(bars["t"])
    close, high, low = [float(x) for x in bars["c"]], [float(x) for x in bars["h"]], [float(x) for x in bars["l"]]
    ema_s = pr.ema(close, slow_len)
    ema_f = pr.ema(close, fast_len)
    tr_ = pr.tr(high, low, close, False)
    keys = ["ema_slow", "ema_fast", "trend", "ma_state", "pullback_up", "pullback_dn", "entry_up", "entry_dn", "letter_b_level", "letter_s_level"]
    out = {k: [] for k in keys}
    for i in range(n):
        s, f, cl = ema_s[i], ema_f[i], close[i]
        cl1 = pr.back(close, i, 1)
        # every comparison with na is false
        f_gt_s = f > s
        f_lt_s = f < s
        pb_up = f_gt_s and (cl < f)
        pb_dn = f_lt_s and (cl > f)
        en_up = f_gt_s and (cl1 < f) and (cl > f)
        en_dn = f_lt_s and (cl1 > f) and (cl < f)
        out["ema_slow"].append(s)
        out["ema_fast"].append(f)
        out["trend"].append(1.0 if (f >= s) else (-1.0 if (f < s) else 0.0))   # na on either side: neither triangle is drawn
        out["ma_state"].append(1.0 if f_gt_s else (-1.0 if f_lt_s else 0.0))
        out["pullback_up"].append(pb_up)
        out["pullback_dn"].append(pb_dn)
        out["entry_up"].append(en_up)
        out["entry_dn"].append(en_dn)
        out["letter_b_level"].append(low[i] - tr_[i] if en_up else NAN)
        out["letter_s_level"].append(high[i] + tr_[i] if en_dn else NAN)
    return {k: np.array(v, dtype=float) for k, v in out.items()}
