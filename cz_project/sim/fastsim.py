"""fastsim: numba simulator for the CZ v3.4 strategy family (P2-0002).

Behavioural spec = sim/replica.py (bar-by-bar replica of reference/cz_v3_4.pine).  At the default
Config (zero_vol_mode = 0) the trade list equals the replica's; every other field is a search-space
dimension of PREREG section 7 or an indicator-registry module (M1, M2, M4).

Scope
-----
* Output is a trade array only: one row per unit, gross R = signed (exit - entry fill) / risk.
  NO costs, NO equity, NO sizing (applied afterwards by other scripts).
* Timestamps are bar OPEN times in int64 ns for both entry and HTF bars.  An HTF bar j is visible to
  entry bar i iff j = k-1 where k is the last HTF bar with open <= entry open, i.e. the HTF bar j has
  closed (its close time = open of j+1 <= entry open <= entry close).  Same one-bar offset as the
  script's request.security(expr[1], lookahead_on).
* Execution model identical to the replica: market orders fill at the next bar open; the stop order
  is first active on the bar after the first bar with an open position (no stop on the entry bar);
  gap-through stops fill at the open; entries/closes at an open are processed before the stop test;
  `close_all` (exit on flip) fills at the next open.  Open trades at the end of data are not output.

Known, deliberate deviation from the replica (position size is not simulated)
----------------------------------------------------------------------------
The script's average entry price `avgEp` (used for the break-even spring and the higher-low trail
test `confPL > avgEp`) is quantity weighted.  Quantities depend on equity and lot rounding, which are
not simulated here; the weights are therefore NOMINAL (qty = risk% / risk distance at constant
equity, REF risk tiers, pyramid unit = riskPctB * pyr_ratio).  Single-unit trades are unaffected.

Semantics of the toggles that the script does not have (all documented in Config)
-------------------------------------------------------------------------------
see the comments in `Config`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, fields

import numpy as np
from numba import njit

from . import indicators as ind

NAN = float("nan")


# =========================================================================== configuration
@dataclass
class Config:
    """Every field is one entry of the flat float64 parameter vector (order = field order).
    Defaults equal the script defaults.  NaN default = "use the instrument-profile value"."""
    # ---- core component switches (S/R layer, EMA regime, %R exhaustion)
    use_sr: float = 1          # 0: HTF zones ignored (no inSup/inRes/BOS-from-zone, zones not built)
    use_ema: float = 1         # 0: EMA regime gate dropped; EMA touch still counts as a core component
    use_pctr: float = 1        # 0: %R exhaustion forced false (does not count in the core)
    direction: float = 0       # 0 both, 1 long only, 2 short only (flip signals still computed)
    # ---- S/R zones
    htf_pivot_left: float = 3
    htf_pivot_right: float = 2
    sr_mult: float = NAN       # zone half-width mult of HTF ATR; NaN -> profile baseSr
    max_zones: float = 16
    # ---- calibration
    atr_len: float = 14
    scale: float = 1.0         # manualScale
    # ---- EMA
    ema_fast: float = 50
    ema_slow: float = 200
    ema_band_mult: float = NAN  # NaN -> profile baseEma
    # ---- chop filter: 0 tight box only, 1 box OR (CHOP>=thr AND ADX<adx_thr) [REF],
    #                    2 box OR (CHOP>=thr OR ADX<adx_thr), 3 off
    chop_mode: float = 1
    chop_thr: float = 61.5
    chop_adx_thr: float = 20.0
    box_mult: float = 2.5
    # ---- %R
    r_fast_len: float = 21
    r_slow_len: float = 112
    r_thr: float = 20
    r_fast_smooth: float = 7
    r_slow_smooth: float = 3
    # ---- volume / proxy
    vol_on: float = 1          # 0: volume test ignored (risingVol = True)
    vol_factor: float = 0.85   # volume >= factor*sma(vol,20); proxy: range >= factor*sma(range,20)
    zero_vol_mode: float = 0   # 0 REF (zero volume passes); 1 BASE (range-expansion proxy)
    # ---- swing structure
    bos_lookback: float = 10   # swingHigh/Low lookback (bars, previous bars only)
    conf_pivot: float = 2      # entry-TF confirmed pivot left=right (2..4)
    # ---- previous day / week high-low (UTC day, Mon-based week) as extra core condition
    pdw_mode: float = 0        # 0 off, 1 OR-ed into the S/R layer, 2 required (AND gate)
    pdw_tol: float = 0.3       # ATR
    pdw_day: float = 1
    pdw_week: float = 1
    # ---- price-reaction levels (round number / prior-pivot cluster)
    lvl_mode: float = 0        # 0 off, 1 OR-ed into the S/R layer, 2 required (AND gate)
    lvl_type: float = 2        # 0 round number, 1 pivot cluster (>=2 pivots within tol), 2 either
    lvl_tol: float = 0.3       # ATR
    # ---- grades traded
    g_c: float = 1
    g_b: float = 1
    g_a: float = 1
    g_ap: float = 1
    adx_floor_c: float = 20.0
    # ---- entry
    cooldown: float = 10
    rej_scale: float = 1.0     # scales all four rejection-bar thresholds
    # ---- stop: 0 structure + buffer (REF), 1 ATR multiple of the signal close
    stop_mode: float = 0
    sl_mult: float = NAN       # structure buffer mult; NaN -> profile baseSl
    sl_atr_mult: float = 2.0
    # ---- trail
    tr2: float = 1             # BE spring
    tr3: float = 1             # BOS / S-R flip trail
    tr4: float = 1             # higher-low / lower-high trail
    tr5: float = 1             # climax lock (script: climaxTighten)
    wick_tol: float = 0.65
    be_trigger: float = 0.70   # R that arms the BE spring
    climax_atr: float = 3.2
    exit_flip: float = 1
    # ---- pyramiding
    pyr_on: float = 1
    max_units: float = 3
    pyr_ratio: float = 0.75    # only the nominal avgEp weights use it
    pyr_gap: float = 6         # min bars between adds
    # ---- registry modules; role 0 off, 1 filter, 2 confirmation (+-1 grade)
    m1_role: float = 0
    m1_L: float = 250
    m1_lo: float = 20
    m1_hi: float = 85
    m2_role: float = 0
    m2_N: float = 20
    m2_tf: float = 0           # 0 signal (HTF) series, 1 weekly series (needs htf2)
    m4_role: float = 0
    m4_k: float = 3
    # ---- P2-0003 variant parameters (APPENDED at the end of the vector; all default OFF = old behaviour;
    #      NOT in the optimiser search space / Sobol set -- tested later as explicit registered variants)
    pyr_min_stop_atr: float = 0.45  # H2: pyramid add only if (close - safe stop)[long] / (safe stop - close)[short]
                                    #     >= this x ATR; <= 0.45 = off (the script floors the add's risk at 0.45 ATR
                                    #     and still takes the add); > 0.45: the add is skipped (bosReady stays armed)
    min_init_stop_atr: float = 0.0  # H3: skip an initial entry whose stop distance (signal close to initial stop)
                                    #     < this x ATR; 0 = off.  A skipped signal STILL consumes the cooldown
                                    #     (lastBullBar/lastBearBar are set on every raw signal, before this filter,
                                    #     exactly like the grade filter / registry vetoes).
    lock_after_r: float = 0.0       # H7: once MFE (running max of curR, h/l based) >= this many R, the unified stop is
                                    #     floored at entry +- lock_frac x MFE (price), ratcheting; 0 = off
    lock_frac: float = 0.5          # H7: fraction of the MFE locked.  Exit reason code 7 = stop hit at the lock level
    # ---- P2-0004 gates (appended after the P2-0003 block; all default OFF; vector length 65 -> 69 -> 75)
    sig_mom_thr: float = 0.0        # G1: initial entry in direction d only if d*(close_sig[j]-close_sig[j-sig_mom_n])
                                    #     / ATR14_sig[j] >= thr, j = last CLOSED signal-TF bar visible at the signal bar
                                    #     (same visibility map as the S/R layer); not computable -> blocked; 0 = off.
                                    #     A blocked signal still consumes the cooldown (gate sits after cooldown update).
    sig_mom_n: float = 50           # G1 lookback in signal-TF bars (int)
    ema200_slope_thr: float = 0.0   # G2: initial entry only if d*(emaSlow[i]-emaSlow[i-20])/ATR[i] >= thr (entry TF,
                                    #     configured slow EMA and ATR length); NaN -> blocked; 0 = off; consumes cooldown
    pyr_gate: float = 0             # G3: 1 = pyramid add only if d*(emaSlow[i]-emaSlow[i-20])/ATR[i] >= pyr_gate_slope_thr
                                    #     AND ATR14[i]/ATR100[i] <= pyr_gate_atr_ratio (ATR100 = RMA, entry TF);
                                    #     a blocked add leaves bosReady armed (same as H2 skip)
    pyr_gate_slope_thr: float = 0.98
    pyr_gate_atr_ratio: float = 0.88
    # ---- P2-0005 entry sources / R3 stop / exit modes (appended after the P2-0004 block; vector 75 -> 90).
    #      All defaults reproduce the previous behaviour bit for bit (script trigger only, script stop/trail).
    #      New entry types (R3-0001 study, long and short symmetric, ATR = ATR14 of the entry timeframe):
    #        E3 squeeze breakout, E4 pullback continuation, E8 NR7 continuation.  They need: flat (like script
    #        unit 1), the shared cooldown, the direction parameter, G1 (sig_mom_thr, if > 0; part of the event for
    #        E4/E8, applied after the spacing for E3, as in research/entries_r3.py), G2 (ema200_slope_thr).
    #        They do NOT need the chop lockout / regime / rejection bar / grade.  Every event passing the cooldown
    #        consumes it (lastBull/lastBear shared with the script), even if blocked afterwards by direction/G2.
    #        Priority on one bar: E3 > E4 > E8 > script.  Trade row: grade 0 and entry_type 1/2/3 = E3/E4/E8
    #        (script trades: entry_type 0); pyramid units inherit the entry_type; nominal risk weight 1.0.
    script_entry_on: float = 1      # 0 disables the v3.4 trigger (its A/A+ signals still drive exit-on-flip)
    e3_on: float = 0
    e4_on: float = 0
    e8_on: float = 0
    e3_rank_max: float = 20         # percent-rank (previous 250 values) of the 20/100-bar range ratio, bar i-1, <= this
    e3_break_n: float = 20          # close beyond the highest high / lowest low of bars i-n..i-1
    e3_min_gap: float = 5           # min bars between same-direction raw E3 events (pre-G1, as in the study)
    e4_min_depth_atr: float = 1.0   # prior 20-bar extreme minus extreme of bars i-3..i-1, in ATR(i-1)  (range 1-4)
    e4_band_tol_atr: float = 0.25   # pullback extreme within [min(EMA20,EMA_fast)-tol*ATR, max(EMA20,EMA_fast)]
    e8_min_range_atr: float = 0.1   # NR7 bar range must exceed this x ATR
    r3_stop_bar_buf: float = 0.5    # stop_mode 2: signal-bar extreme -/+ buf x ATR14 ...
    r3_stop_min_atr: float = 1.5    # ... or min_atr x ATR14 from the signal close, whichever is FURTHER from entry
    exit_mode: float = 0            # 0 script 5-stage trail | 1 chandelier (initial stop until best excursion >= +1R,
                                    # then stop = max(stop, best close since entry -/+ chand_atr x ATR14); no BE/BOS/HL/
                                    # climax stages; max hold; pyramid beLocked := best excursion >= +1R)
                                    # | 2 hybrid: 5-stage trail AND chandelier floor (tighter of the two), no time cap
    chand_atr: float = 3.0
    chand_max_bars: float = 120     # exit_mode 1 only: close at the next open after this many bars (reason 9)


PARAM_NAMES = [f.name for f in fields(Config)]
N_EXT = 25                                  # number of appended variant parameters (P2-0003: 4, P2-0004: 6, P2-0005: 15)
LEGACY_PARAM_NAMES = PARAM_NAMES[:-N_EXT]   # vector layout before P2-0003 (what the optimiser persists/searches)
N_LEGACY = len(LEGACY_PARAM_NAMES)
IDX = {n: i for i, n in enumerate(PARAM_NAMES)}
for _n, _i in IDX.items():          # compile-time constants for the njit core
    globals()["I_" + _n] = _i
del _n, _i

# (lo, hi, kind) : kind b bool, i int, f float, c categorical int.  Bounds from PREREG sec. 7 / registry.
BOUNDS = {
    "use_sr": (0, 1, "b"), "use_ema": (0, 1, "b"), "use_pctr": (0, 1, "b"), "direction": (0, 2, "c"),
    "htf_pivot_left": (2, 8, "i"), "htf_pivot_right": (1, 5, "i"), "sr_mult": (0.15, 0.45, "f"),
    "max_zones": (8, 32, "i"), "atr_len": (7, 30, "i"), "scale": (0.5, 2.0, "f"),
    "ema_fast": (20, 100, "i"), "ema_slow": (100, 300, "i"), "ema_band_mult": (0.15, 0.45, "f"),
    "chop_mode": (0, 3, "c"), "chop_thr": (55, 68, "f"), "chop_adx_thr": (15, 25, "f"), "box_mult": (2.0, 3.5, "f"),
    "r_fast_len": (10, 34, "i"), "r_slow_len": (60, 160, "i"), "r_thr": (10, 30, "i"),
    "r_fast_smooth": (1, 9, "i"), "r_slow_smooth": (1, 9, "i"),
    "vol_on": (0, 1, "b"), "vol_factor": (0.7, 1.3, "f"), "zero_vol_mode": (0, 1, "c"),
    "bos_lookback": (5, 20, "i"), "conf_pivot": (2, 4, "i"),
    "pdw_mode": (0, 2, "c"), "pdw_tol": (0.1, 0.5, "f"), "pdw_day": (0, 1, "b"), "pdw_week": (0, 1, "b"),
    "lvl_mode": (0, 2, "c"), "lvl_type": (0, 2, "c"), "lvl_tol": (0.1, 0.5, "f"),
    "g_c": (0, 1, "b"), "g_b": (0, 1, "b"), "g_a": (0, 1, "b"), "g_ap": (0, 1, "b"), "adx_floor_c": (15, 30, "f"),
    "cooldown": (3, 30, "i"), "rej_scale": (0.75, 1.25, "f"),
    "stop_mode": (0, 1, "c"), "sl_mult": (0.3, 1.2, "f"), "sl_atr_mult": (1.0, 3.5, "f"),
    "tr2": (0, 1, "b"), "tr3": (0, 1, "b"), "tr4": (0, 1, "b"), "tr5": (0, 1, "b"),
    "wick_tol": (0.3, 1.2, "f"), "be_trigger": (0.5, 1.2, "f"), "climax_atr": (2.5, 4.0, "f"), "exit_flip": (0, 1, "b"),
    "pyr_on": (0, 1, "b"), "max_units": (1, 3, "i"), "pyr_ratio": (0.5, 1.0, "f"), "pyr_gap": (3, 12, "i"),
    "m1_role": (0, 2, "c"), "m1_L": (250, 1000, "i"), "m1_lo": (20, 35, "f"), "m1_hi": (70, 85, "f"),
    "m2_role": (0, 2, "c"), "m2_N": (20, 50, "i"), "m2_tf": (0, 1, "c"),
    "m4_role": (0, 2, "c"), "m4_k": (3, 6, "i"),
}
assert set(BOUNDS) == set(LEGACY_PARAM_NAMES), set(BOUNDS) ^ set(LEGACY_PARAM_NAMES)
# ranges of the appended variant parameters (kept OUT of BOUNDS on purpose: BOUNDS = search space)
EXT_BOUNDS = {"pyr_min_stop_atr": (0.45, 2.0, "f"), "min_init_stop_atr": (0.0, 2.5, "f"),
              "lock_after_r": (0.0, 3.0, "f"),      # 0 = off, otherwise 1.5..3.0
              "lock_frac": (0.3, 0.7, "f"),
              "sig_mom_thr": (0.0, 10.0, "f"), "sig_mom_n": (20, 100, "i"), "ema200_slope_thr": (0.0, 3.0, "f"),
              "pyr_gate": (0, 1, "b"), "pyr_gate_slope_thr": (0.0, 3.0, "f"), "pyr_gate_atr_ratio": (0.5, 1.5, "f"),
              "script_entry_on": (0, 1, "b"), "e3_on": (0, 1, "b"), "e4_on": (0, 1, "b"), "e8_on": (0, 1, "b"),
              "e3_rank_max": (5, 40, "f"), "e3_break_n": (10, 40, "i"), "e3_min_gap": (1, 20, "i"),
              "e4_min_depth_atr": (1.0, 4.0, "f"), "e4_band_tol_atr": (0.0, 0.5, "f"), "e8_min_range_atr": (0.0, 0.5, "f"),
              "r3_stop_bar_buf": (0.0, 1.0, "f"), "r3_stop_min_atr": (1.0, 3.0, "f"),
              "exit_mode": (0, 2, "c"), "chand_atr": (2.0, 4.5, "f"), "chand_max_bars": (30, 300, "i")}
assert set(EXT_BOUNDS) == set(PARAM_NAMES[N_LEGACY:])


def default_vector() -> np.ndarray:
    return np.array([float(getattr(Config(), n)) for n in PARAM_NAMES], dtype=np.float64)


def pad_vector(v) -> np.ndarray:
    """The single place that handles vector length: a vector of the pre-P2-0003 length (or any length
    >= N_LEGACY and <= len(PARAM_NAMES)) is padded with the defaults of the appended parameters."""
    v = np.asarray(v, dtype=np.float64)
    n = len(PARAM_NAMES)
    if len(v) == n:
        return v
    if len(v) < N_LEGACY or len(v) > n:
        raise ValueError(f"parameter vector has length {len(v)}; expected {N_LEGACY} (legacy) .. {n}")
    return np.concatenate([v, default_vector()[len(v):]])


def to_vector(cfg: Config) -> np.ndarray:
    return np.array([float(getattr(cfg, n)) for n in PARAM_NAMES], dtype=np.float64)


def from_vector(v) -> Config:
    v = pad_vector(v)
    return Config(**{n: float(v[i]) for i, n in enumerate(PARAM_NAMES)})


def random_config(rng: np.random.Generator, weekly: bool = False) -> Config:
    """Uniform draw inside BOUNDS (ints rounded); keeps ema_fast < ema_slow by construction."""
    kw = {}
    for n, (lo, hi, kind) in BOUNDS.items():
        if kind == "f":
            kw[n] = float(rng.uniform(lo, hi))
        else:
            kw[n] = float(rng.integers(lo, hi + 1))
    if not weekly:
        kw["m2_tf"] = 0.0
    return Config(**kw)


# =========================================================================== profiles
PROFILE_MULTS = {
    "Gold / Silver (XAU, XAG)": (0.25, 0.28, 0.60),
    "Soft Commodities (Cocoa, Coffee)": (0.28, 0.32, 0.72),
    "Energy (WTI, Brent, NatGas)": (0.26, 0.30, 0.65),
    "US Indices (NAS100, US500, US30, JP225)": (0.28, 0.30, 0.62),
    "Crypto (BTC, ETH, Alts)": (0.30, 0.35, 0.78),
    "Major Forex (EURUSD, USDCAD)": (0.22, 0.25, 0.48),
}
DEFAULT_PROFILE = (0.25, 0.28, 0.58)   # "Manual Custom"


def profile_mults(name: str):
    return PROFILE_MULTS.get(name, DEFAULT_PROFILE)


# =========================================================================== njit helpers
@njit(cache=True)
def _pmin(a, b):
    if a != a or b != b:
        return np.nan
    return a if a < b else b


@njit(cache=True)
def _pmax(a, b):
    if a != a or b != b:
        return np.nan
    return a if a > b else b


@njit(cache=True)
def _nz(x, d):
    return d if x != x else x


@njit(cache=True)
def percentrank(x, n):
    """ta.percentrank: share (0-100) of the previous n values <= current."""
    m = len(x)
    out = np.full(m, np.nan)
    for i in range(n, m):
        cur = x[i]
        if cur != cur:
            continue
        cnt = 0
        ok = True
        for j in range(i - n, i):
            w = x[j]
            if w != w:
                ok = False
                break
            if w <= cur:
                cnt += 1
        if ok:
            out[i] = 100.0 * cnt / n
    return out


@njit(cache=True)
def prev_levels(ts, h, l):
    """Previous completed UTC day / Mon-based week high-low, visible from the first bar of the next
    period (all of the previous period's bars have closed by then).  NaN until one period exists."""
    n = len(ts)
    pdh = np.full(n, np.nan)
    pdl = np.full(n, np.nan)
    pwh = np.full(n, np.nan)
    pwl = np.full(n, np.nan)
    day_ns = 86400 * 1000000000
    cdh = np.nan
    cdl = np.nan
    cwh = np.nan
    cwl = np.nan
    ph_ = np.nan
    pl_ = np.nan
    qh_ = np.nan
    ql_ = np.nan
    cur_d = -1
    cur_w = -1
    for i in range(n):
        d = ts[i] // day_ns
        w = (d + 3) // 7
        if d != cur_d:
            if cur_d >= 0:
                ph_ = cdh
                pl_ = cdl
            cdh = h[i]
            cdl = l[i]
            cur_d = d
        else:
            if h[i] > cdh:
                cdh = h[i]
            if l[i] < cdl:
                cdl = l[i]
        if w != cur_w:
            if cur_w >= 0:
                qh_ = cwh
                ql_ = cwl
            cwh = h[i]
            cwl = l[i]
            cur_w = w
        else:
            if h[i] > cwh:
                cwh = h[i]
            if l[i] < cwl:
                cwl = l[i]
        pdh[i] = ph_
        pdl[i] = pl_
        pwh[i] = qh_
        pwl[i] = ql_
    return pdh, pdl, pwh, pwl


@njit(cache=True)
def _register(zt, zb, zm, zs, zw, nzn, level, halfW, c, atr, mintick, maxz):
    nTop = level + halfW
    nBot = level - halfW
    for k in range(nzn):
        if nBot <= zt[k] + halfW * 0.65 and nTop >= zb[k] - halfW * 0.65:
            newMid = (zm[k] * zs[k] + level) / (zs[k] + 1.0)
            zm[k] = newMid
            zt[k] = newMid + halfW * 1.15
            zb[k] = newMid - halfW * 1.15
            zs[k] += 2.0
            return nzn
    if nzn >= maxz:
        removeIdx = 0
        worst = 1e12
        for k in range(nzn):
            if atr == atr:
                distPen = abs(c - zm[k]) / max(atr, mintick)
            else:
                distPen = np.nan
            keep = zs[k] * 20.0 - distPen * 0.15
            if keep < worst:
                worst = keep
                removeIdx = k
        for k in range(removeIdx, nzn - 1):
            zt[k] = zt[k + 1]
            zb[k] = zb[k + 1]
            zm[k] = zm[k + 1]
            zs[k] = zs[k + 1]
            zw[k] = zw[k + 1]
        nzn -= 1
    zt[nzn] = nTop
    zb[nzn] = nBot
    zm[nzn] = level
    zs[nzn] = 2.0
    zw[nzn] = False
    return nzn + 1


@njit(cache=True)
def _push(tr, k, sig, ei, xi, d, g, unit, epx, xpx, risk, reason, et):
    if k >= tr.shape[0]:
        big = np.empty((tr.shape[0] * 2, tr.shape[1]))
        big[:k] = tr[:k]
        tr = big
    r = np.nan
    if risk == risk and risk > 0:
        r = d * (xpx - epx) / risk
    tr[k, 0] = sig
    tr[k, 1] = ei
    tr[k, 2] = xi
    tr[k, 3] = d
    tr[k, 4] = g
    tr[k, 5] = unit
    tr[k, 6] = epx
    tr[k, 7] = xpx
    tr[k, 8] = risk
    tr[k, 9] = reason
    tr[k, 10] = r
    tr[k, 11] = et
    return tr


@njit(cache=True)
def _round_hit(lowhigh, c, atr, tol, bull):
    """Round-number level (multiple of a tenth of the price's leading decade) within tol*ATR."""
    if not (atr == atr) or c <= 0:
        return False
    step = 10.0 ** math.floor(math.log10(c)) / 10.0
    lvl = np.rint(lowhigh / step) * step
    if abs(lowhigh - lvl) <= tol * atr:
        if bull:
            return c > lvl
        return c < lvl
    return False


@njit(cache=True)
def _cluster_hit(piv, npv, lowhigh, c, atr, tol, bull):
    """Prior confirmed pivots (last <=8): touched pivot with >=1 other pivot within tol*ATR."""
    if not (atr == atr):
        return False
    band = tol * atr
    for a in range(npv):
        pa = piv[a]
        if abs(lowhigh - pa) <= band and ((c > pa) if bull else (c < pa)):
            for b in range(npv):
                if b != a and abs(piv[b] - pa) <= band:
                    return True
    return False


# =========================================================================== the state machine
@njit(cache=True)
def _core(p, o, h, l, c, v, atr_a, emaF_a, emaS_a, chop_a, boxH_a, adx_a, sR_a, lR_a,
          swH_a, swL_a, rLo_a, rHi_a, cPL_a, cPH_a, volSma_a, rngSma_a,
          hph_a, hpl_a, hatr_a, htph_a, htpl_a, pdh_a, pdl_a, pwh_a, pwl_a,
          atrp_a, m2c_a, m2e_a, m2e3_a, adxsl_a, mom_a, atr14_a, atr100_a, ev_a, mintick, base_sr, base_ema, base_sl,
          last_i, want_log):
    n = len(c)
    # ---------------- parameters
    use_sr = p[I_use_sr] > 0.5
    use_ema = p[I_use_ema] > 0.5
    use_pctr = p[I_use_pctr] > 0.5
    direction = int(p[I_direction] + 0.5)
    max_zones = int(p[I_max_zones] + 0.5)
    scale = p[I_scale]
    sr_mult = base_sr if p[I_sr_mult] != p[I_sr_mult] else p[I_sr_mult]
    ema_mult = base_ema if p[I_ema_band_mult] != p[I_ema_band_mult] else p[I_ema_band_mult]
    sl_mult = base_sl if p[I_sl_mult] != p[I_sl_mult] else p[I_sl_mult]
    chop_mode = int(p[I_chop_mode] + 0.5)
    chop_thr = p[I_chop_thr]
    chop_adx_thr = p[I_chop_adx_thr]
    box_mult = p[I_box_mult]
    ex = int(p[I_r_thr] + 0.5)
    vol_on = p[I_vol_on] > 0.5
    vol_factor = p[I_vol_factor]
    zero_vol_base = p[I_zero_vol_mode] > 0.5
    pdw_mode = int(p[I_pdw_mode] + 0.5)
    pdw_tol = p[I_pdw_tol]
    pdw_day = p[I_pdw_day] > 0.5
    pdw_week = p[I_pdw_week] > 0.5
    lvl_mode = int(p[I_lvl_mode] + 0.5)
    lvl_type = int(p[I_lvl_type] + 0.5)
    lvl_tol = p[I_lvl_tol]
    allow_g = np.zeros(5, dtype=np.bool_)
    allow_g[1] = p[I_g_c] > 0.5
    allow_g[2] = p[I_g_b] > 0.5
    allow_g[3] = p[I_g_a] > 0.5
    allow_g[4] = p[I_g_ap] > 0.5
    adx_floor_c = p[I_adx_floor_c]
    cooldown = int(p[I_cooldown] + 0.5)
    rs = p[I_rej_scale]
    stop_mode = int(p[I_stop_mode] + 0.5)
    sl_atr_mult = p[I_sl_atr_mult]
    tr2 = p[I_tr2] > 0.5
    tr3 = p[I_tr3] > 0.5
    tr4 = p[I_tr4] > 0.5
    tr5 = p[I_tr5] > 0.5
    if int(p[I_exit_mode] + 0.5) == 1:     # chandelier mode: no BE / BOS / HL / climax stops
        tr2 = False
        tr3 = False
        tr4 = False
        tr5 = False
    wick_tol = p[I_wick_tol]
    be_trigger = p[I_be_trigger]
    climax_atr = p[I_climax_atr]
    exit_flip = p[I_exit_flip] > 0.5
    pyr_on = p[I_pyr_on] > 0.5
    max_units = int(p[I_max_units] + 0.5)
    pyr_ratio = p[I_pyr_ratio]
    pyr_gap = int(p[I_pyr_gap] + 0.5)
    m1_role = int(p[I_m1_role] + 0.5)
    m1_lo = p[I_m1_lo]
    m1_hi = p[I_m1_hi]
    m2_role = int(p[I_m2_role] + 0.5)
    m4_role = int(p[I_m4_role] + 0.5)
    pyr_min_stop_atr = p[I_pyr_min_stop_atr]
    min_init_stop_atr = p[I_min_init_stop_atr]
    lock_after_r = p[I_lock_after_r]
    lock_frac = p[I_lock_frac]
    lock_on = lock_after_r > 0.0
    script_on = p[I_script_entry_on] > 0.5
    e3_on = p[I_e3_on] > 0.5
    e4_on = p[I_e4_on] > 0.5
    e8_on = p[I_e8_on] > 0.5
    e3_min_gap = int(p[I_e3_min_gap] + 0.5)
    r3_buf = p[I_r3_stop_bar_buf]
    r3_min = p[I_r3_stop_min_atr]
    exit_mode = int(p[I_exit_mode] + 0.5)
    chand_atr = p[I_chand_atr]
    chand_max = int(p[I_chand_max_bars] + 0.5)
    new_on = e3_on or e4_on or e8_on
    ev_gap = 5                   # study spacing of E4 / E8 events (same-direction, bars)
    sig_mom_thr = p[I_sig_mom_thr]
    ema200_slope_thr = p[I_ema200_slope_thr]
    pyr_gate = p[I_pyr_gate] > 0.5
    pyr_gate_slope_thr = p[I_pyr_gate_slope_thr]
    pyr_gate_atr_ratio = p[I_pyr_gate_atr_ratio]
    risk_tier = np.array([0.0, 0.40, 0.75, 1.00, 1.25])   # nominal weights only (REF tiers C,B,A,A+)

    # ---------------- state
    ZC = 64
    zt = np.zeros(ZC)
    zb = np.zeros(ZC)
    zm = np.zeros(ZC)
    zs = np.zeros(ZC)
    zw = np.zeros(ZC, dtype=np.bool_)
    nzn = 0
    lastPh = -1
    lastPl = -1
    lastBullBar = -999
    lastBearBar = -999
    trDir = 0
    trEntryPrice = np.nan
    trInitRisk = np.nan
    unifiedStop = np.nan
    stage = 0                    # 0 flat, 1 initial, 2 BE spring, 3 BOS, 4 HL trail, 5 climax
    pushedInitial = False
    pulledBack = False
    beLocked = False
    bosReady = False
    structAnchor = np.nan
    lastPyrBar = -999
    trPeak = np.nan
    mfeR = 0.0                   # running max of curR (H7 lock rule)
    lockLvl = np.nan             # current H7 lock level (log only)
    lastDualOB = -1
    lastDualOS = -1
    lastFastOB = -1
    lastFastOS = -1
    # open units (<=3)
    nu = 0
    udir = 0
    u_ep = np.zeros(4)
    u_risk = np.zeros(4)
    u_sig = np.zeros(4)
    u_ei = np.zeros(4)
    u_g = np.zeros(4)
    u_unit = np.zeros(4)
    u_qty = np.zeros(4)
    u_et = np.zeros(4)
    pe_et = 0
    pca_reason = 6
    lastBullScr = -999
    lastBearScr = -999
    lastE3U = -1000000000
    lastE3D = -1000000000
    lastE4U = -1000000000
    lastE4D = -1000000000
    lastE8U = -1000000000
    lastE8D = -1000000000
    chBest = np.nan              # best close since entry (exit_mode 1/2 chandelier)
    # pending orders (entry first, then close_all, as in the script)
    pe = False
    pe_dir = 0
    pe_g = 0
    pe_risk = 0.0
    pe_sig = 0
    pe_unit = 0
    pe_qty = 0.0
    pca = False
    # exit order
    eo_on = False
    eo_stop = np.nan
    eo_stage = 1
    # pivot cluster buffers
    pivL = np.zeros(8)
    pivH = np.zeros(8)
    npL = 0
    npH = 0
    iL = 0
    iH = 0

    tr = np.empty((1024, 12))
    ntr = 0
    logn = n if want_log else 1
    lg = np.full((logn, 10), np.nan)

    for i in range(last_i + 1):
        o_, h_, l_, c_, v_ = o[i], h[i], l[i], c[i], v[i]
        # ============ BROKER ============
        if pe or pca:
            if pe:
                if (nu == 0 or udir == pe_dir) and nu < 3:
                    u_ep[nu] = o_
                    u_risk[nu] = pe_risk
                    u_sig[nu] = pe_sig
                    u_ei[nu] = i
                    u_g[nu] = pe_g
                    u_unit[nu] = pe_unit
                    u_qty[nu] = pe_qty
                    u_et[nu] = pe_et
                    udir = pe_dir
                    nu += 1
            if pca:
                for k in range(nu):
                    tr = _push(tr, ntr, u_sig[k], u_ei[k], i, udir, u_g[k], u_unit[k], u_ep[k], o_, u_risk[k], pca_reason, u_et[k])
                    ntr += 1
                nu = 0
                eo_on = False
            pe = False
            pca = False
            pca_reason = 6
        if nu > 0 and eo_on and eo_stop == eo_stop:
            fill = np.nan
            hit = False
            if udir > 0:
                if o_ <= eo_stop:
                    fill = o_
                    hit = True
                elif l_ <= eo_stop:
                    fill = eo_stop
                    hit = True
            else:
                if o_ >= eo_stop:
                    fill = o_
                    hit = True
                elif h_ >= eo_stop:
                    fill = eo_stop
                    hit = True
            if hit:
                for k in range(nu):
                    tr = _push(tr, ntr, u_sig[k], u_ei[k], i, udir, u_g[k], u_unit[k], u_ep[k], fill, u_risk[k], eo_stage, u_et[k])
                    ntr += 1
                nu = 0
                eo_on = False
        if nu == 0:
            eo_on = False

        # ============ SCRIPT at bar close ============
        atr = atr_a[i]
        emaF = emaF_a[i]
        emaS = emaS_a[i]
        c1 = c[i - 1] if i > 0 else np.nan
        h1 = h[i - 1] if i > 0 else np.nan
        l1 = l[i - 1] if i > 0 else np.nan
        v1 = v[i - 1] if i > 0 else np.nan
        psize_pos = nu > 0 and udir > 0
        psize_neg = nu > 0 and udir < 0
        opentr = nu
        avgEp = np.nan
        if nu > 0:
            sw = 0.0
            sq = 0.0
            for k in range(nu):
                sw += u_ep[k] * u_qty[k]
                sq += u_qty[k]
            avgEp = sw / sq

        effHtfAtr = _nz(hatr_a[i], atr * 2.5)
        srHalfW = _pmin(effHtfAtr * sr_mult * scale, atr * 1.45 * scale)
        emaHalfW = atr * ema_mult * scale
        slBuf = atr * sl_mult * scale

        # ---- LAYER 1: zones
        inSup = False
        inRes = False
        brokeResUp = False
        brokeSupDn = False
        actSupBot = np.nan
        actResTop = np.nan
        brokenFloor = np.nan
        brokenCeil = np.nan
        if use_sr:
            htfPh = hph_a[i]
            htfPl = hpl_a[i]
            tph = htph_a[i]
            tpl = htpl_a[i]
            if htfPh == htfPh and tph != -1 and tph != lastPh and srHalfW == srHalfW:
                lastPh = tph
                nzn = _register(zt, zb, zm, zs, zw, nzn, htfPh, srHalfW, c_, atr, mintick, max_zones)
            if htfPl == htfPl and tpl != -1 and tpl != lastPl and srHalfW == srHalfW:
                lastPl = tpl
                nzn = _register(zt, zb, zm, zs, zw, nzn, htfPl, srHalfW, c_, atr, mintick, max_zones)
            for k in range(nzn):
                touched = h_ >= zb[k] and l_ <= zt[k]
                if touched and not zw[k]:
                    zs[k] += 1.0
                    zw[k] = True
                elif not touched:
                    zw[k] = False
                if touched and c_ > zb[k] and l_ <= zt[k]:
                    inSup = True
                    actSupBot = zb[k] if actSupBot != actSupBot else _pmin(actSupBot, zb[k])
                if touched and c_ < zt[k] and h_ >= zb[k]:
                    inRes = True
                    actResTop = zt[k] if actResTop != actResTop else _pmax(actResTop, zt[k])
                if c_ > zt[k] and c1 <= zt[k]:
                    brokeResUp = True
                    brokenFloor = zb[k]
                if c_ < zb[k] and c1 >= zb[k]:
                    brokeSupDn = True
                    brokenCeil = zt[k]

        # ---- LAYER 2: EMA regime / chop
        emaFU = emaF + emaHalfW
        emaFL = emaF - emaHalfW
        emaSU = emaS + emaHalfW * 1.15
        emaSL = emaS - emaHalfW * 1.15
        chop = chop_a[i]
        adx = adx_a[i]
        tightBox = boxH_a[i] < (atr * box_mult)
        if chop_mode == 0:
            isChop = tightBox
        elif chop_mode == 1:
            isChop = tightBox or (chop >= chop_thr and adx < chop_adx_thr)
        elif chop_mode == 2:
            isChop = tightBox or (chop >= chop_thr or adx < chop_adx_thr)
        else:
            isChop = False
        emaSlowSlope = emaS - emaS_a[i - 5] if i >= 5 else np.nan
        strictBull = emaF > emaS and emaSlowSlope >= -atr * 0.05 and c_ >= emaSL
        strictBear = emaF < emaS and emaSlowSlope <= atr * 0.05 and c_ <= emaSU
        touchFast = h_ >= emaFL and l_ <= emaFU
        touchSlow = h_ >= emaSL and l_ <= emaSU
        if use_ema:
            bullEMA = (not isChop) and strictBull and ((touchFast and c_ > emaF) or (touchSlow and c_ > emaS))
            bearEMA = (not isChop) and strictBear and ((touchFast and c_ < emaF) or (touchSlow and c_ < emaS))
            gBull = strictBull
            gBear = strictBear
        else:   # regime gate dropped; EMA touch is just a core contributor
            bullEMA = (touchFast and c_ > emaF) or (touchSlow and c_ > emaS)
            bearEMA = (touchFast and c_ < emaF) or (touchSlow and c_ < emaS)
            gBull = True
            gBear = True

        # ---- LAYER 3: %R exhaustion
        sR = sR_a[i]
        lR = lR_a[i]
        sR1 = sR_a[i - 1] if i > 0 else np.nan
        fastOB = sR >= -ex
        fastOS = sR <= -100 + ex
        dualOB = fastOB and (lR >= -ex)
        dualOS = fastOS and (lR <= -100 + ex)
        if dualOB:
            lastDualOB = i
        if dualOS:
            lastDualOS = i
        if fastOB:
            lastFastOB = i
        if fastOS:
            lastFastOS = i
        bsDOB = (i - lastDualOB) if lastDualOB >= 0 else 1000000000
        bsDOS = (i - lastDualOS) if lastDualOS >= 0 else 1000000000
        bsFOB = (i - lastFastOB) if lastFastOB >= 0 else 1000000000
        bsFOS = (i - lastFastOS) if lastFastOS >= 0 else 1000000000
        hookUp = sR > sR1
        hookDn = sR < sR1
        if use_pctr:
            bullExh = ((dualOS or bsDOS <= 3) and hookUp) or (gBull and (sR <= -100 + ex or bsFOS <= 2) and hookUp)
            bearExh = ((dualOB or bsDOB <= 3) and hookDn) or (gBear and (sR >= -ex or bsFOB <= 2) and hookDn)
        else:
            bullExh = False
            bearExh = False

        # ---- LAYER 4: rejection bar
        candleRange = max(h_ - l_, mintick)
        body = abs(c_ - o_)
        lowerWick = min(o_, c_) - l_
        upperWick = h_ - max(o_, c_)
        meaningful = candleRange >= atr * 0.38 * rs
        bullRej = meaningful and c_ >= l_ + candleRange * 0.56 * rs and \
            ((c_ > o_ and body >= candleRange * 0.28 * rs) or lowerWick >= candleRange * 0.45 * rs) and c_ > c1
        bearRej = meaningful and c_ <= h_ - candleRange * 0.56 * rs and \
            ((c_ < o_ and body >= candleRange * 0.28 * rs) or upperWick >= candleRange * 0.45 * rs) and c_ < c1
        hasVol = (v_ == v_) and v_ > 0
        if not vol_on:
            risingVol = True
        elif hasVol or not zero_vol_base:
            risingVol = (not hasVol) or (v_ > v1 and v_ >= volSma_a[i] * vol_factor)
        else:
            rg1 = (h[i - 1] - l[i - 1]) if i > 0 else np.nan
            risingVol = ((h_ - l_) > rg1) and ((h_ - l_) >= vol_factor * rngSma_a[i])
        bullVolSurge = risingVol and bullRej
        bearVolSurge = risingVol and bearRej

        # ---- extra core conditions (prev day/week H-L, price-reaction levels)
        exBull = False
        exBear = False
        if pdw_mode > 0 and atr == atr:
            tl = pdw_tol * atr
            if pdw_day:
                if l_ <= pdl_a[i] + tl and h_ >= pdl_a[i] - tl and c_ > pdl_a[i]:
                    exBull = True
                if h_ >= pdh_a[i] - tl and l_ <= pdh_a[i] + tl and c_ < pdh_a[i]:
                    exBear = True
            if pdw_week:
                if l_ <= pwl_a[i] + tl and h_ >= pwl_a[i] - tl and c_ > pwl_a[i]:
                    exBull = True
                if h_ >= pwh_a[i] - tl and l_ <= pwh_a[i] + tl and c_ < pwh_a[i]:
                    exBear = True
        lvBull = False
        lvBear = False
        if lvl_mode > 0:
            if lvl_type == 0 or lvl_type == 2:
                if _round_hit(l_, c_, atr, lvl_tol, True):
                    lvBull = True
                if _round_hit(h_, c_, atr, lvl_tol, False):
                    lvBear = True
            if lvl_type == 1 or lvl_type == 2:
                if _cluster_hit(pivL, npL, l_, c_, atr, lvl_tol, True):
                    lvBull = True
                if _cluster_hit(pivH, npH, h_, c_, atr, lvl_tol, False):
                    lvBear = True
        supBull = inSup
        supBear = inRes
        reqBull = True
        reqBear = True
        if pdw_mode == 1:
            supBull = supBull or exBull
            supBear = supBear or exBear
        elif pdw_mode == 2:
            reqBull = reqBull and exBull
            reqBear = reqBear and exBear
        if lvl_mode == 1:
            supBull = supBull or lvBull
            supBear = supBear or lvBear
        elif lvl_mode == 2:
            reqBull = reqBull and lvBull
            reqBear = reqBear and lvBear

        # ---- grading
        bullCore = int(supBull) + int(bullEMA) + int(bullExh)
        bearCore = int(supBear) + int(bearEMA) + int(bearExh)
        rawBull = 0
        if (not isChop) and gBull and bullRej and (bullEMA or not use_ema) and reqBull:
            if bullCore == 3 and (c_ > emaF or not use_ema):
                rawBull = 4 if bullVolSurge else 3
            elif bullCore == 2:
                rawBull = 2
            elif bullCore == 1 and adx >= adx_floor_c:
                rawBull = 1
        rawBear = 0
        if (not isChop) and gBear and bearRej and (bearEMA or not use_ema) and reqBear:
            if bearCore == 3 and (c_ < emaF or not use_ema):
                rawBear = 4 if bearVolSurge else 3
            elif bearCore == 2:
                rawBear = 2
            elif bearCore == 1 and adx >= adx_floor_c:
                rawBear = 1
        pLB = lastBullBar            # cooldown state before this bar (new entry types compare against it)
        pLS = lastBearBar
        finalBull = 0
        if rawBull > 0 and (i - (lastBullBar if script_on else lastBullScr) >= cooldown):
            finalBull = rawBull
            lastBullScr = i
            if script_on:
                lastBullBar = i
        finalBear = 0
        if rawBear > 0 and (i - (lastBearBar if script_on else lastBearScr) >= cooldown):
            finalBear = rawBear
            lastBearScr = i
            if script_on:
                lastBearBar = i

        # ---- registry modules M1 / M2 / M4  (role 1 filter: veto the entry; role 2: +-1 grade)
        adjBull = 0
        adjBear = 0
        blkBull = False
        blkBear = False
        if m1_role > 0:
            ap = atrp_a[i]
            s1 = 0
            b1 = False
            if ap == ap:
                if ap < m1_lo:
                    b1 = True
                elif ap > m1_hi:
                    s1 = -1
                    b1 = True
                else:
                    s1 = 1
            if m1_role == 1:
                blkBull = blkBull or b1
                blkBear = blkBear or b1
            else:
                adjBull += s1
                adjBear += s1
        if m4_role > 0:
            slp = adxsl_a[i]
            rising = slp > 0
            fading = adx > 30 and slp < 0
            s4 = 1 if rising else (-1 if fading else 0)
            if m4_role == 1:
                blkBull = blkBull or fading
                blkBear = blkBear or fading
            else:
                adjBull += s4
                adjBear += s4
        if m2_role > 0:
            cc = m2c_a[i]
            ee = m2e_a[i]
            e3 = m2e3_a[i]
            alBull = cc > ee and ee > e3
            alBear = cc < ee and ee < e3
            if m2_role == 1:
                blkBull = blkBull or (not alBull)
                blkBear = blkBear or (not alBear)
            else:
                adjBull += 1 if alBull else (-1 if alBear else 0)
                adjBear += 1 if alBear else (-1 if alBull else 0)
        gB = finalBull
        gS = finalBear
        if gB > 0 and adjBull != 0:
            gB = min(4, max(0, gB + adjBull))
        if gS > 0 and adjBear != 0:
            gS = min(4, max(0, gS + adjBear))
        allowBull = gB > 0 and allow_g[gB] and direction != 2 and not blkBull
        allowBear = gS > 0 and allow_g[gS] and direction != 1 and not blkBear
        # ---- G1 / G2 entry gates (after the cooldown update: a blocked signal consumes the cooldown)
        slope20 = np.nan
        if (ema200_slope_thr > 0.0 or pyr_gate) and i >= 20 and atr > 0.0:
            slope20 = (emaS - emaS_a[i - 20]) / atr
        if sig_mom_thr > 0.0:
            mom = mom_a[i]
            allowBull = allowBull and (mom >= sig_mom_thr)
            allowBear = allowBear and (-mom >= sig_mom_thr)
        if ema200_slope_thr > 0.0:
            allowBull = allowBull and (slope20 >= ema200_slope_thr)
            allowBear = allowBear and (-slope20 >= ema200_slope_thr)

        # ---- structure / stop
        swH10 = swH_a[i]
        swL10 = swL_a[i]
        recLow = rLo_a[i]
        recHi = rHi_a[i]
        confPL = cPL_a[i]
        confPH = cPH_a[i]
        bullBOS = c_ > swH10 or brokeResUp
        bearBOS = c_ < swL10 or brokeSupDn
        bullSL = np.nan
        bearSL = np.nan
        if allowBull:
            if stop_mode == 0:
                bullSL = _pmin(recLow, _nz(actSupBot, recLow)) - slBuf * (1.05 if gB <= 2 else 1.0)
            elif stop_mode == 1:
                bullSL = c_ - sl_atr_mult * atr
            else:
                bullSL = _pmin(l_ - r3_buf * atr14_a[i], c_ - r3_min * atr14_a[i])
        if allowBear:
            if stop_mode == 0:
                bearSL = _pmax(recHi, _nz(actResTop, recHi)) + slBuf * (1.05 if gS <= 2 else 1.0)
            elif stop_mode == 1:
                bearSL = c_ + sl_atr_mult * atr
            else:
                bearSL = _pmax(h_ + r3_buf * atr14_a[i], c_ + r3_min * atr14_a[i])

        # ---- ledger reset
        if trDir != 0 and nu == 0:
            trDir = 0
            trEntryPrice = np.nan
            trInitRisk = np.nan
            unifiedStop = np.nan
            structAnchor = np.nan
            trPeak = np.nan
            mfeR = 0.0
            chBest = np.nan
            stage = 0
            pushedInitial = False
            pulledBack = False
            beLocked = False
            bosReady = False

        new_exit = False
        lockLvl = np.nan
        # ---- LONG manager
        if psize_pos:
            trPeak = h_ if trPeak != trPeak else max(trPeak, h_)
            curR = (h_ - trEntryPrice) / trInitRisk if (trInitRisk == trInitRisk and trInitRisk > 0) else 0.0
            if exit_mode > 0:
                mfeR = max(mfeR, curR)
                chBest = c_ if chBest != chBest else max(chBest, c_)
            if not beLocked:
                if curR >= be_trigger:
                    pushedInitial = True
                if pushedInitial and (l_ <= trPeak - atr * 0.35 or l_ <= emaFU) and l_ > unifiedStop:
                    pulledBack = True
                bullSpring = pulledBack and c_ > o_ and (c_ > h1 or c_ >= l_ + candleRange * 0.65) and c_ > trEntryPrice + atr * 0.15
                if bullSpring and tr2:
                    springFloor = _pmin(l1, l_) - atr * 0.25
                    unifiedStop = _pmax(avgEp + mintick * 2, _pmin(springFloor, c_ - atr * 0.35))
                    beLocked = True
                    stage = 2
            if bullBOS and curR >= 0.80:
                bosReady = True
                brokenRef = brokenFloor if not (brokenFloor != brokenFloor) else swL10
                structAnchor = brokenRef if structAnchor != structAnchor else _pmax(structAnchor, brokenRef)
                bosTrail = _pmax(structAnchor - atr * wick_tol, emaFL - atr * (wick_tol * 0.75))
                if tr3 and bosTrail > unifiedStop:
                    unifiedStop = bosTrail
                    stage = 3
            if tr4 and beLocked and not (confPL != confPL) and confPL > avgEp and c_ > emaF:
                hlTrail = _pmin(confPL, emaFL) - atr * wick_tol
                if hlTrail > unifiedStop:
                    unifiedStop = hlTrail
                    stage = 4
            if tr5 and beLocked and curR >= 2.5 and dualOB and (h_ - emaF) > atr * climax_atr:
                climaxTrail = _pmax(emaFL, _pmin(l1, l_) - atr * 0.30)
                if climaxTrail > unifiedStop:
                    unifiedStop = climaxTrail
                    stage = 5
            if exit_mode > 0 and mfeR >= 1.0 and atr14_a[i] == atr14_a[i]:   # chandelier floor (exit_mode 1 / 2)
                chTrail = chBest - chand_atr * atr14_a[i]
                if chTrail > unifiedStop:
                    unifiedStop = chTrail
                    stage = 8
            if lock_on:   # H7: ratcheting profit lock (uses MFE up to this bar's high only; active from next bar)
                mfeR = max(mfeR, curR)
                if mfeR >= lock_after_r:
                    lockLvl = trEntryPrice + lock_frac * mfeR * trInitRisk
                    if lockLvl > unifiedStop:
                        unifiedStop = lockLvl
                        stage = 7
                    else:
                        lockLvl = unifiedStop
            retest = (touchFast or inSup) and bullRej and (not isChop)
            if pyr_on and opentr < max_units and (beLocked or (exit_mode == 1 and mfeR >= 1.0)) and bosReady and retest and (i - lastPyrBar >= pyr_gap):
                pyrAnchor = _pmin(recLow, _nz(structAnchor, recLow)) - atr * wick_tol
                safeStop = _pmax(unifiedStop, pyrAnchor)
                g3_block = pyr_gate and not (slope20 >= pyr_gate_slope_thr and atr100_a[i] > 0.0 and atr14_a[i] <= pyr_gate_atr_ratio * atr100_a[i])   # G3
                if not (g3_block or (pyr_min_stop_atr > 0.45 and (c_ - safeStop) < pyr_min_stop_atr * atr)):   # H2
                    pyrRisk = _pmax(c_ - safeStop, atr * 0.45)
                    pe = True
                    pe_dir = 1
                    pe_g = int(u_g[0])
                    pe_et = int(u_et[0])
                    pe_risk = pyrRisk
                    pe_sig = i
                    pe_unit = opentr + 1
                    pe_qty = (0.75 * pyr_ratio) / pyrRisk if pyrRisk > 0 else 0.0
                    unifiedStop = safeStop
                    bosReady = False
                    lastPyrBar = i
            if exit_flip and gS >= 3:
                pca = True
                pca_reason = 6
            elif exit_mode == 1 and nu > 0 and i - u_ei[0] + 1 >= chand_max:
                pca = True
                pca_reason = 9
            new_exit = True
        # ---- SHORT manager
        if psize_neg:
            trPeak = l_ if trPeak != trPeak else min(trPeak, l_)
            curR = (trEntryPrice - l_) / trInitRisk if (trInitRisk == trInitRisk and trInitRisk > 0) else 0.0
            if exit_mode > 0:
                mfeR = max(mfeR, curR)
                chBest = c_ if chBest != chBest else min(chBest, c_)
            if not beLocked:
                if curR >= be_trigger:
                    pushedInitial = True
                if pushedInitial and (h_ >= trPeak + atr * 0.35 or h_ >= emaFL) and h_ < unifiedStop:
                    pulledBack = True
                bearSpring = pulledBack and c_ < o_ and (c_ < l1 or c_ <= h_ - candleRange * 0.65) and c_ < trEntryPrice - atr * 0.15
                if bearSpring and tr2:
                    springCeil = _pmax(h1, h_) + atr * 0.25
                    unifiedStop = _pmin(avgEp - mintick * 2, _pmax(springCeil, c_ + atr * 0.35))
                    beLocked = True
                    stage = 2
            if bearBOS and curR >= 0.80:
                bosReady = True
                brokenRef = brokenCeil if not (brokenCeil != brokenCeil) else swH10
                structAnchor = brokenRef if structAnchor != structAnchor else _pmin(structAnchor, brokenRef)
                bosTrail = _pmin(structAnchor + atr * wick_tol, emaFU + atr * (wick_tol * 0.75))
                if tr3 and bosTrail < unifiedStop:
                    unifiedStop = bosTrail
                    stage = 3
            if tr4 and beLocked and not (confPH != confPH) and confPH < avgEp and c_ < emaF:
                lhTrail = _pmax(confPH, emaFU) + atr * wick_tol
                if lhTrail < unifiedStop:
                    unifiedStop = lhTrail
                    stage = 4
            if tr5 and beLocked and curR >= 2.5 and dualOS and (emaF - l_) > atr * climax_atr:
                climaxTrail = _pmin(emaFU, _pmax(h1, h_) + atr * 0.30)
                if climaxTrail < unifiedStop:
                    unifiedStop = climaxTrail
                    stage = 5
            if exit_mode > 0 and mfeR >= 1.0 and atr14_a[i] == atr14_a[i]:   # chandelier floor (exit_mode 1 / 2)
                chTrail = chBest + chand_atr * atr14_a[i]
                if chTrail < unifiedStop:
                    unifiedStop = chTrail
                    stage = 8
            if lock_on:   # H7 (short)
                mfeR = max(mfeR, curR)
                if mfeR >= lock_after_r:
                    lockLvl = trEntryPrice - lock_frac * mfeR * trInitRisk
                    if lockLvl < unifiedStop:
                        unifiedStop = lockLvl
                        stage = 7
                    else:
                        lockLvl = unifiedStop
            retest = (touchFast or inRes) and bearRej and (not isChop)
            if pyr_on and opentr < max_units and (beLocked or (exit_mode == 1 and mfeR >= 1.0)) and bosReady and retest and (i - lastPyrBar >= pyr_gap):
                pyrAnchor = _pmax(recHi, _nz(structAnchor, recHi)) + atr * wick_tol
                safeStop = _pmin(unifiedStop, pyrAnchor)
                g3_block = pyr_gate and not (-slope20 >= pyr_gate_slope_thr and atr100_a[i] > 0.0 and atr14_a[i] <= pyr_gate_atr_ratio * atr100_a[i])   # G3
                if not (g3_block or (pyr_min_stop_atr > 0.45 and (safeStop - c_) < pyr_min_stop_atr * atr)):   # H2
                    pyrRisk = _pmax(safeStop - c_, atr * 0.45)
                    pe = True
                    pe_dir = -1
                    pe_g = int(u_g[0])
                    pe_et = int(u_et[0])
                    pe_risk = pyrRisk
                    pe_sig = i
                    pe_unit = opentr + 1
                    pe_qty = (0.75 * pyr_ratio) / pyrRisk if pyrRisk > 0 else 0.0
                    unifiedStop = safeStop
                    bosReady = False
                    lastPyrBar = i
            if exit_flip and gB >= 3:
                pca = True
                pca_reason = 6
            elif exit_mode == 1 and nu > 0 and i - u_ei[0] + 1 >= chand_max:
                pca = True
                pca_reason = 9
            new_exit = True

        if new_exit:
            st = unifiedStop
            if st == st:
                st = np.rint(st / mintick) * mintick
            eo_on = True
            eo_stop = st
            eo_stage = stage if (beLocked or stage == 7 or stage == 8) else 1

        # ---- new entry types E3 / E4 / E8 (events are evaluated on every bar so spacing and cooldown stay causal)
        ntype = 0
        ndir = 0
        nSL = np.nan
        evcode = 0.0
        if new_on:
            evb = int(ev_a[i])
            a14 = atr14_a[i]
            evalid = a14 == a14 and a14 > 0.0 and emaS == emaS
            mom = mom_a[i]
            g1u = sig_mom_thr <= 0.0 or mom >= sig_mom_thr
            g1d = sig_mom_thr <= 0.0 or -mom >= sig_mom_thr
            e3u = False
            e3d = False
            e4u = False
            e4d = False
            e8u = False
            e8d = False
            if evalid:
                if e3_on:
                    if (evb & 1) != 0 and i - lastE3U >= e3_min_gap:
                        lastE3U = i
                        e3u = g1u
                    if (evb & 2) != 0 and i - lastE3D >= e3_min_gap:
                        lastE3D = i
                        e3d = g1d
                if e4_on:
                    if (evb & 4) != 0 and g1u and i - lastE4U >= ev_gap:
                        lastE4U = i
                        e4u = True
                    if (evb & 8) != 0 and g1d and i - lastE4D >= ev_gap:
                        lastE4D = i
                        e4d = True
                if e8_on:
                    if (evb & 16) != 0 and g1u and i - lastE8U >= ev_gap:
                        lastE8U = i
                        e8u = True
                    if (evb & 32) != 0 and g1d and i - lastE8D >= ev_gap:
                        lastE8D = i
                        e8d = True
            evcode = (1.0 if e3u else 0.0) + (2.0 if e3d else 0.0) + (4.0 if e4u else 0.0) + (8.0 if e4d else 0.0) \
                + (16.0 if e8u else 0.0) + (32.0 if e8d else 0.0)      # events after spacing / G1, before cooldown
            for t in range(1, 4):
                for kk in range(2):
                    dd = 1 if kk == 0 else -1
                    if t == 1:
                        fire = e3u if dd > 0 else e3d
                    elif t == 2:
                        fire = e4u if dd > 0 else e4d
                    else:
                        fire = e8u if dd > 0 else e8d
                    if not fire:
                        continue
                    if dd > 0:
                        if i - pLB < cooldown:
                            continue
                        lastBullBar = i
                    else:
                        if i - pLS < cooldown:
                            continue
                        lastBearBar = i
                    if ntype != 0 or nu != 0 or trDir != 0:
                        continue
                    if (dd > 0 and direction == 2) or (dd < 0 and direction == 1):
                        continue
                    if ema200_slope_thr > 0.0 and not (dd * slope20 >= ema200_slope_thr):
                        continue
                    if stop_mode == 0:
                        sl_n = (_pmin(recLow, _nz(actSupBot, recLow)) - slBuf) if dd > 0 else (_pmax(recHi, _nz(actResTop, recHi)) + slBuf)
                    elif stop_mode == 1:
                        sl_n = c_ - dd * sl_atr_mult * atr
                    elif dd > 0:
                        sl_n = _pmin(l_ - r3_buf * a14, c_ - r3_min * a14)
                    else:
                        sl_n = _pmax(h_ + r3_buf * a14, c_ + r3_min * a14)
                    if not (sl_n == sl_n and dd * (c_ - sl_n) > 0.0):
                        continue
                    if min_init_stop_atr > 0.0 and not (dd * (c_ - sl_n) >= min_init_stop_atr * atr):
                        continue
                    ntype = t
                    ndir = dd
                    nSL = sl_n

        # ---- initial entry
        if nu == 0 and trDir == 0:
            if ntype != 0:
                rpu = ndir * (c_ - nSL)
                pe = True
                pe_dir = ndir
                pe_g = 0
                pe_et = ntype
                pe_risk = rpu
                pe_sig = i
                pe_unit = 1
                pe_qty = 1.0 / rpu
                trDir = ndir
                trEntryPrice = c_
                trInitRisk = rpu
                unifiedStop = nSL
                stage = 1
                trPeak = c_
                mfeR = 0.0
                chBest = np.nan
            elif script_on and allowBull and bullSL == bullSL and bullSL < c_ and (min_init_stop_atr <= 0.0 or (c_ - bullSL) >= min_init_stop_atr * atr):   # H3
                rpu = c_ - bullSL
                pe = True
                pe_dir = 1
                pe_g = gB
                pe_et = 0
                pe_risk = rpu
                pe_sig = i
                pe_unit = 1
                pe_qty = risk_tier[gB] / rpu
                trDir = 1
                trEntryPrice = c_
                trInitRisk = rpu
                unifiedStop = bullSL
                stage = 1
                trPeak = c_
            elif script_on and allowBear and bearSL == bearSL and bearSL > c_ and (min_init_stop_atr <= 0.0 or (bearSL - c_) >= min_init_stop_atr * atr):   # H3
                rpu = bearSL - c_
                pe = True
                pe_dir = -1
                pe_g = gS
                pe_et = 0
                pe_risk = rpu
                pe_sig = i
                pe_unit = 1
                pe_qty = risk_tier[gS] / rpu
                trDir = -1
                trEntryPrice = c_
                trInitRisk = rpu
                unifiedStop = bearSL
                stage = 1
                trPeak = c_

        # ---- confirmed pivots become known levels (after this bar's use)
        if confPL == confPL:
            pivL[iL] = confPL
            iL = (iL + 1) % 8
            if npL < 8:
                npL += 1
        if confPH == confPH:
            pivH[iH] = confPH
            iH = (iH + 1) % 8
            if npH < 8:
                npH += 1

        if want_log:
            lg[i, 0] = gB
            lg[i, 1] = gS
            lg[i, 2] = 1.0 if allowBull else 0.0
            lg[i, 3] = 1.0 if allowBear else 0.0
            lg[i, 4] = unifiedStop
            lg[i, 5] = nzn
            lg[i, 6] = (1.0 if pe else 0.0) + (1.0 if pca else 0.0)
            ssum = 0.0
            for k in range(nzn):
                ssum += zt[k] + zb[k] + zm[k] + zs[k]
            lg[i, 7] = ssum
            lg[i, 8] = lockLvl
            lg[i, 9] = evcode
    return tr[:ntr], lg


# =========================================================================== python wrapper
TRADE_COLS = ["sig_idx", "entry_idx", "exit_idx", "direction", "grade", "unit", "entry_px", "exit_px",
              "risk", "reason", "r_gross", "entry_type"]
# entry_type (P2-0005): 0 script v3.4 trigger, 1 E3 squeeze breakout, 2 E4 pullback, 3 E8 NR7 (grade = 0 for 1-3).
# reason 8 = chandelier stop hit (exit_mode 1/2), 9 = max-hold close (exit_mode 1).
# reason: 1 stopped at initial stop, 2 BE spring, 3 BOS trail, 4 HL/LH trail, 5 climax lock (= stage of
# the stop that was hit), 6 close on opposite A/A+ signal (exit on flip), 7 stop hit at the H7 profit-lock
# level (lock_after_r > 0; the binding stop was the lock floor entry +- lock_frac x MFE).
# grade: 1 C, 2 B, 3 A, 4 A+ (pyramid units carry the grade of the initial unit; unit = 2, 3).


def _j_map(ht, t, leak=False):
    k = np.searchsorted(ht, t, side="right") - 1
    j = k - 1
    if leak:
        j = k.copy()
    j = np.where(k < 0, -1, j)
    return np.where(j < 0, -1, j)


def _gather(arr, j, fill=np.nan):
    out = np.full(len(j), fill, dtype=np.float64)
    ok = j >= 0
    out[ok] = arr[j[ok]]
    return out


class Series:
    """One instrument/timeframe pair.  `htf`/`htf2` = (ts_open_ns, o, h, l, c) arrays; htf2 is the
    optional weekly series for module M2 with m2_tf = 1.  Indicator arrays are memoised per
    parameter value, so a sweep over many configs on the same series only recomputes what changed."""

    def __init__(self, ts, o, h, l, c, v, htf, tick, profile=DEFAULT_PROFILE, htf2=None, htf_leak=False):
        self.ts = np.ascontiguousarray(ts, dtype=np.int64)
        self.o, self.h, self.l, self.c = (np.ascontiguousarray(x, dtype=np.float64) for x in (o, h, l, c))
        self.v = np.ascontiguousarray(v, dtype=np.float64)
        self.htf = tuple(np.ascontiguousarray(x, dtype=np.int64 if k == 0 else np.float64) for k, x in enumerate(htf))
        self.htf2 = None if htf2 is None else tuple(
            np.ascontiguousarray(x, dtype=np.int64 if k == 0 else np.float64) for k, x in enumerate(htf2))
        self.tick = float(tick)
        self.profile = tuple(float(x) for x in profile)
        self.htf_leak = htf_leak     # NEGATIVE CONTROL ONLY (leakage tests)
        self.n = len(self.c)
        self._cache = {}

    def _get(self, key, fn):
        d = self._cache
        if key in d:
            return d[key]
        if len(d) > 300:
            d.clear()
        d[key] = val = fn()
        return val

    # ---- feature builders (all vectorised / njit)
    def _htf_block(self, L, R, atr_len):
        def build():
            ht, _, hh, hl, hc = self.htf
            ph = ind.pivot_high(hh, L, R, 0)
            pl = ind.pivot_low(hl, L, R, 0)
            ha = ind.atr(hh, hl, hc, atr_len)
            j = _j_map(ht, self.ts, self.htf_leak)
            jj = np.maximum(j, 0)
            vph = np.where(j >= 0, ph[jj], np.nan)
            vpl = np.where(j >= 0, pl[jj], np.nan)
            va = np.where(j >= 0, ha[jj], np.nan)
            tph = np.where((j >= 0) & ~np.isnan(vph), j - R, -1).astype(np.int64)
            tpl = np.where((j >= 0) & ~np.isnan(vpl), j - R, -1).astype(np.int64)
            return j, vph, vpl, va, tph, tpl
        return self._get(("htf", L, R, atr_len, self.htf_leak), build)

    def _m2_block(self, N, tf):
        def build():
            src = self.htf if tf == 0 else self.htf2
            if src is None:
                raise ValueError("m2_tf=1 needs a weekly series (htf2)")
            ht, _, _, _, hc = src
            em = ind.ema(hc, N)
            j = _j_map(ht, self.ts, self.htf_leak)
            e3src = np.full(len(em), np.nan)
            e3src[3:] = em[:-3]
            return _gather(hc, j), _gather(em, j), _gather(e3src, j)
        return self._get(("m2", N, tf, self.htf_leak), build)

    def htf_index(self, cfg: Config):
        """HTF bar index visible at each entry bar (-1 = none); for the leakage tests."""
        return self._htf_block(int(cfg.htf_pivot_left), int(cfg.htf_pivot_right), int(cfg.atr_len))[0]

    def _features(self, q):
        g = lambda n: q[IDX[n]]
        ts, h, l, c, v = self.ts, self.h, self.l, self.c, self.v
        atr_len = int(g("atr_len"))
        f = {}
        f["atr"] = self._get(("atr", atr_len), lambda: ind.atr(h, l, c, atr_len))
        f["emaF"] = self._get(("ema", int(g("ema_fast"))), lambda: ind.ema(c, int(g("ema_fast"))))
        f["emaS"] = self._get(("ema", int(g("ema_slow"))), lambda: ind.ema(c, int(g("ema_slow"))))

        def chop_box():
            sumtr = ind.rsum(ind.tr(h, l, c, True), 14)
            rng14 = np.maximum(ind.highest(h, 14) - ind.lowest(l, 14), self.tick)
            with np.errstate(divide="ignore", invalid="ignore"):
                chop = 100.0 * np.log10(sumtr / rng14) / math.log10(14.0)
            return chop, ind.highest(h, 20) - ind.lowest(l, 20), ind.dmi(h, l, c, 14, 14)[2]
        f["chop"], f["boxH"], f["adx"] = self._get(("chopbox",), chop_box)
        sl_, ss_ = int(g("r_fast_len")), int(g("r_fast_smooth"))
        ll_, ls_ = int(g("r_slow_len")), int(g("r_slow_smooth"))
        f["sR"] = self._get(("pr", sl_, ss_), lambda: ind.percent_r(h, l, c, sl_, ss_, False))
        f["lR"] = self._get(("pr", ll_, ls_), lambda: ind.percent_r(h, l, c, ll_, ls_, False))
        bl = int(g("bos_lookback"))
        f["swH"] = self._get(("swH", bl), lambda: ind.highest(ind.shift(h, 1), bl))
        f["swL"] = self._get(("swL", bl), lambda: ind.lowest(ind.shift(l, 1), bl))
        f["rLo"] = self._get(("lo6",), lambda: ind.lowest(l, 6))
        f["rHi"] = self._get(("hi6",), lambda: ind.highest(h, 6))
        cp = int(g("conf_pivot"))
        f["cPL"] = self._get(("cpl", cp), lambda: ind.pivot_low(l, cp, cp, 0))
        f["cPH"] = self._get(("cph", cp), lambda: ind.pivot_high(h, cp, cp, 0))
        f["volSma"] = self._get(("vsma",), lambda: ind.sma(v, 20))
        f["rngSma"] = self._get(("rsma",), lambda: ind.sma(h - l, 20))
        j, f["hph"], f["hpl"], f["hatr"], f["htph"], f["htpl"] = self._htf_block(
            int(g("htf_pivot_left")), int(g("htf_pivot_right")), atr_len)
        if g("pdw_mode") > 0.5:
            f["pdh"], f["pdl"], f["pwh"], f["pwl"] = self._get(("prevlv",), lambda: prev_levels(ts, h, l)[0:4])
        else:
            f["pdh"] = f["pdl"] = f["pwh"] = f["pwl"] = self._get(("nan",), lambda: np.full(self.n, np.nan))
        nanv = self._get(("nan",), lambda: np.full(self.n, np.nan))
        if g("m1_role") > 0.5:
            L = int(g("m1_L"))
            f["atrp"] = self._get(("atrp", L), lambda: percentrank(ind.atr(h, l, c, 14), L))
        else:
            f["atrp"] = nanv
        if g("m2_role") > 0.5:
            f["m2c"], f["m2e"], f["m2e3"] = self._m2_block(int(g("m2_N")), int(g("m2_tf")))
        else:
            f["m2c"] = f["m2e"] = f["m2e3"] = nanv
        if g("m4_role") > 0.5:
            k = int(g("m4_k"))
            f["adxsl"] = self._get(("adxsl", k), lambda: f["adx"] - ind.shift(f["adx"], k))
        else:
            f["adxsl"] = nanv
        nanv2 = nanv
        if g("sig_mom_thr") > 0.0:
            f["mom"] = self._mom_block(int(g("sig_mom_n")))
        else:
            f["mom"] = nanv2
        f["atr14"] = self._get(("atr", 14), lambda: ind.atr(h, l, c, 14))
        if g("pyr_gate") > 0.5:
            f["atr100"] = self._get(("atr", 100), lambda: ind.atr(h, l, c, 100))
        else:
            f["atr100"] = nanv2
        f["ev"] = self._events(q, f["atr14"]) if (g("e3_on") + g("e4_on") + g("e8_on")) > 0.5 else self._get(
            ("ev0",), lambda: np.zeros(self.n, dtype=np.int8))
        return f

    def _events(self, q, atr14):
        """Raw (pre-G1, pre-spacing, pre-cooldown) E3 / E4 / E8 event bits, mirrored from research/entries_r3.py.
        bit 1/2 = E3 long/short, 4/8 = E4 long/short, 16/32 = E8 long/short.  Everything uses bars <= i only."""
        g = lambda n: q[IDX[n]]
        h, l, c, n = self.h, self.l, self.c, self.n
        key = ("ev", g("e3_on") > 0.5, g("e4_on") > 0.5, g("e8_on") > 0.5, g("e3_rank_max"), int(g("e3_break_n")),
               g("e4_min_depth_atr"), g("e4_band_tol_atr"), g("e8_min_range_atr"), int(g("ema_fast")))

        def build():
            ev = np.zeros(n, dtype=np.int8)
            sh = lambda x, k=1: np.concatenate([np.full(k, np.nan), x[:-k]])      # value of bar i-k at bar i
            h1, l1, c1 = sh(h), sh(l), sh(c)
            with np.errstate(invalid="ignore", divide="ignore"):
                if g("e3_on") > 0.5:
                    r20 = ind.highest(h, 20) - ind.lowest(l, 20)
                    r100 = ind.highest(h, 100) - ind.lowest(l, 100)
                    rk = percentrank(np.nan_to_num(r20 / r100, nan=1e9), 250)
                    sq = np.concatenate([[False], rk[:-1] <= g("e3_rank_max")])
                    bn = int(g("e3_break_n"))
                    hp, lp = sh(ind.highest(h, bn)), sh(ind.lowest(l, bn))
                    ev |= ((sq & (c > hp)).astype(np.int8) * 1) | ((sq & (c < lp)).astype(np.int8) * 2)
                if g("e4_on") > 0.5:
                    ema20, emaF = ind.ema(c, 20), ind.ema(c, int(g("ema_fast")))
                    hh20p, ll20p = sh(ind.highest(h, 20)), sh(ind.lowest(l, 20))
                    pbl = np.concatenate([np.full(3, np.nan), ind.lowest(l, 3)[2:-1]])     # lowest low of bars i-3..i-1
                    pbh = np.concatenate([np.full(3, np.nan), ind.highest(h, 3)[2:-1]])
                    bhp, blp = sh(np.maximum(ema20, emaF)), sh(np.minimum(ema20, emaF))
                    a1 = sh(atr14)
                    h2, l2 = sh(h, 2), sh(l, 2)
                    tol = g("e4_band_tol_atr")
                    dep = g("e4_min_depth_atr")
                    e4L = ((hh20p - pbl) / a1 >= dep) & (pbl <= bhp) & (pbl >= blp - tol * atr14) & (c > h1) & (c1 <= h2)
                    e4S = ((pbh - ll20p) / a1 >= dep) & (pbh >= blp) & (pbh <= bhp + tol * atr14) & (c < l1) & (c1 >= l2)
                    ev |= e4L.astype(np.int8) * 4 | e4S.astype(np.int8) * 8
                if g("e8_on") > 0.5:
                    rng_ = h - l
                    nr7 = np.concatenate([[False], ((rng_ <= ind.lowest(rng_, 7)) & (rng_ > g("e8_min_range_atr") * atr14))[:-1]])
                    ev |= (nr7 & (c > h1)).astype(np.int8) * 16 | (nr7 & (c < l1)).astype(np.int8) * 32
            return ev
        return self._get(key, build)

    def _mom_block(self, N):
        """G1: (close_sig[j] - close_sig[j-N]) / ATR14_sig[j] at the visible closed signal-TF bar j."""
        def build():
            ht, _, hh, hl, hc = self.htf
            ha = ind.atr(hh, hl, hc, 14)
            m = np.full(len(hc), np.nan)
            if N < len(hc):
                with np.errstate(divide="ignore", invalid="ignore"):
                    m[N:] = (hc[N:] - hc[:-N]) / ha[N:]
            return _gather(m, _j_map(ht, self.ts, self.htf_leak))
        return self._get(("mom", N, self.htf_leak), build)

    def run(self, cfg, last_i=None, want_log=False):
        """cfg: Config or a float64 parameter vector.  Returns the trade array (ntr x 11, columns
        TRADE_COLS), sorted by (exit_idx, entry_idx, unit); with want_log also the per-bar log."""
        q = to_vector(cfg) if isinstance(cfg, Config) else pad_vector(cfg)
        f = self._features(q)
        li = self.n - 1 if last_i is None else min(self.n - 1, int(last_i))
        tr, lg = _core(q, self.o, self.h, self.l, self.c, self.v, f["atr"], f["emaF"], f["emaS"], f["chop"],
                       f["boxH"], f["adx"], f["sR"], f["lR"], f["swH"], f["swL"], f["rLo"], f["rHi"],
                       f["cPL"], f["cPH"], f["volSma"], f["rngSma"], f["hph"], f["hpl"], f["hatr"],
                       f["htph"], f["htpl"], f["pdh"], f["pdl"], f["pwh"], f["pwl"], f["atrp"],
                       f["m2c"], f["m2e"], f["m2e3"], f["adxsl"], f["mom"], f["atr14"], f["atr100"], f["ev"], self.tick, self.profile[0],
                       self.profile[1], self.profile[2], li, bool(want_log))
        if len(tr):
            order = np.lexsort((tr[:, 5], tr[:, 1], tr[:, 2]))
            tr = tr[order]
        return (tr, lg) if want_log else tr


def trades_df(tr):
    import pandas as pd
    return pd.DataFrame(tr, columns=TRADE_COLS)
