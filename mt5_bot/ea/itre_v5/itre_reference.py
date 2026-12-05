# -*- coding: utf-8 -*-
"""Pure-Python reference of the ITRE-v5 decision arithmetic (rulebook Steps 2 to 5), used only to test the
arithmetic on small hand-made arrays. It reads no market data. Direction s = +1 (long) or -1 (short).

x-space: for a long x = price; for a short x = -price, so that high and low swap roles. All detection
formulas are written once for the long case in x-space (this mirrors the MQL5 code, readings M16)."""
import math


def xo(bar, s):
    return bar["o"] if s > 0 else -bar["o"]


def xh(bar, s):
    return bar["h"] if s > 0 else -bar["l"]


def xl(bar, s):
    return bar["l"] if s > 0 else -bar["h"]


def xc(bar, s):
    return bar["c"] if s > 0 else -bar["c"]


def box_bar_inside(open_min, start_min, end_min, bar_minutes=15):
    """Reading M8: an M15 bar belongs to the box when it lies fully inside [start, end] (inclusive minutes).
    The box may wrap over midnight (start > end)."""
    last = open_min + bar_minutes - 1
    if start_min <= end_min:
        return open_min >= start_min and last <= end_min
    # wrapped box: bar is in the evening part or in the morning part
    evening = open_min >= start_min and last <= 24 * 60 - 1
    morning = open_min <= end_min and last <= end_min
    return evening or morning


def fractal_pools(m15, s, ref_x, j_last, kmin=3, kmax=38):
    """m15: list of bars, index 0 = forming bar (never used), index 1 = last completed, increasing = older.
    Returns the highest valid fractal level in x-space strictly below ref_x, or None (rulebook Pool B, reading M9/M10)."""
    best = None
    n = len(m15)
    for k in range(kmin, min(kmax, n - 3) + 1):
        lk = xl(m15[k], s)
        if not (lk < xl(m15[k - 2], s) and lk < xl(m15[k - 1], s) and lk < xl(m15[k + 1], s) and lk < xl(m15[k + 2], s)):
            continue
        if lk >= ref_x:
            continue
        if any(xc(m15[j], s) <= lk for j in range(j_last, k)):
            continue
        if best is None or lk > best:
            best = lk
    return best


def sweep_depth_ok(depth, atr, lo=0.12, hi=0.85):
    return lo * atr <= depth <= hi * atr


def volume_ok(v1, v2, sma, mult=1.30):
    return max(v1, v2) >= mult * sma


def micro_lh(m1, s, low_bars=10, lh_bars=5):
    """Step 4.1: idxLow = shift of the lowest x-low among shifts 1..10 (most recent on a tie);
    Micro_LH = highest x-high over shifts idxLow .. idxLow + 4."""
    idx = 1
    low = xl(m1[1], s)
    for i in range(2, low_bars + 1):
        v = xl(m1[i], s)
        if v < low:
            low, idx = v, i
    lh = max(xh(m1[j], s) for j in range(idx, idx + lh_bars))
    return idx, lh


def trigger_ok(m1, s, pool_x, body_frac=0.55):
    idx, lh = micro_lh(m1, s)
    b = m1[1]
    struct = xc(b, s) > lh and xc(b, s) > pool_x
    body = (xc(b, s) - xo(b, s)) >= body_frac * (xh(b, s) - xl(b, s))
    fvg = xl(m1[1], s) > xh(m1[3], s)
    return struct, body, fvg


def impulse_ok(m1, s, bars=3, body_frac=0.55):
    """Multi-bar impulse (owner left the definition to the lead, D-096): `bars` M1 bars in a row that each close in the
    trade direction and beyond the bar before, joint body (open of the oldest to close of the newest) >= body_frac
    of the joint range."""
    hi = max(xh(m1[b], s) for b in range(1, bars + 1))
    lo = min(xl(m1[b], s) for b in range(1, bars + 1))
    for b in range(1, bars + 1):
        if not xc(m1[b], s) > xo(m1[b], s):
            return False
        if b < bars and not xc(m1[b], s) > xc(m1[b + 1], s):
            return False
    return (xc(m1[1], s) - xo(m1[bars], s)) >= body_frac * (hi - lo)


def kz2_box(kz1_start_min, kz2_start_min):
    """Killzone-2 box (D-096): the session before it, from the start of killzone 1 to the minute before killzone 2."""
    return kz1_start_min, (kz2_start_min - 1) % 1440


def stretch_case(stretch, atr, a=0.75, b=1.35):
    if stretch <= a * atr:
        return "A"
    if stretch <= b * atr:
        return "B"
    return "C"


def limit_price(m1, s, frac=0.50):
    """Case B: 50% of the M1 FVG. Long: High[3] + 0.5 (Low[1] - High[3]); short: Low[3] - 0.5 (Low[3] - High[1])."""
    if s > 0:
        return m1[3]["h"] + frac * (m1[1]["l"] - m1[3]["h"])
    return m1[3]["l"] - frac * (m1[3]["l"] - m1[1]["h"])


def initial_stop(s, extreme, atr, spread, pad=0.15):
    if s > 0:
        return extreme - pad * atr
    return extreme + pad * atr + spread


def clamp(s, entry, sl, atr, lo=0.30, pad_to=0.35, hi=1.40, stops_min=0.0):
    """5.1 geometry clamp. Returns (sl, risk_dist) or None for an abort."""
    risk = abs(entry - sl)
    if s * (entry - sl) <= 0:
        return None
    if risk < lo * atr:
        risk = pad_to * atr
        sl = entry - s * risk
    elif risk > hi * atr:
        return None
    if risk < stops_min:
        risk = stops_min
        sl = entry - s * risk
    return sl, risk


def lot_size(equity, frac, risk_dist, tick_size, tick_value, step, vmin, vmax):
    """5.2: floor(Equity*Risk / ((RiskDist/TickSize)*TickValue*Step)) * Step, clamped to [vmin, vmax]."""
    per_lot = (risk_dist / tick_size) * tick_value
    raw = equity * frac / (per_lot * step)
    lots = math.floor(raw + 1e-9) * step
    lots = min(max(lots, vmin), vmax)
    return round(lots, 8)


def stage_levels(s, entry, risk, tp_r=4.5, s1_r=1.5, s2_r=3.0, be_r=0.15):
    return {"tp": entry + s * tp_r * risk, "s1": entry + s * s1_r * risk, "s2": entry + s * s2_r * risk,
            "be": entry + s * be_r * risk}


def stage2_level(s, entry, risk, opp, s2_r=3.0, opp_min_r=2.2):
    """Whichever comes first: the opposing target (only if it is at least 2.2 R away) or +3.0 R."""
    lvl = entry + s * s2_r * risk
    if opp is not None and s * (opp - entry) >= opp_min_r * risk and s * (opp - lvl) < 0:
        lvl = opp
    return lvl


def partial_volume(vol0, frac, step):
    return round(math.floor(vol0 * frac / step + 1e-9) * step, 8)


def trail_new_sl(s, entry, risk, cur_sl, price, fractal_x, chand_x, atr, point, stops_dist=0.0,
                 be_r=0.15, frac_atr=0.20, chand_atr=1.2, min_points=2):
    """Runner ratchet in x-space. fractal_x: latest confirmed M5 fractal low (x-space) or None;
    chand_x: highest x-high of M5[1..4]. Returns the new stop price or None."""
    x_be = s * entry + be_r * risk
    xsl = s * cur_sl
    xp = s * price
    cands = []
    if fractal_x is not None:
        cands.append(fractal_x - frac_atr * atr)
    cands.append(chand_x - chand_atr * atr)
    mn = xsl + min_points * point
    mx = xp - stops_dist
    valid = [c for c in cands if c > x_be and c > mn and c < mx]
    if not valid:
        return None
    return s * max(valid)
