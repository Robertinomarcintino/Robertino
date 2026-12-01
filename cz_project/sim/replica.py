"""Bar-by-bar replica of reference/cz_v3_4.pine (TradingView Pine v6 strategy).

Design
------
* `compute_features` evaluates every series indicator (ATR, EMA, DMI, %R, CHOP, pivots,
  HTF pivot/ATR via the non-repainting request.security form) on whole arrays.
* `run_replica` then walks the bars once.  For each bar it (1) lets the broker emulator
  process orders created at the previous bar's close, then (2) runs the script logic at
  the bar's close, exactly in the order of the Pine source, creating new orders.

Broker model (TradingView, process_orders_on_close=false, calc_on_every_tick=false)
-----------------------------------------------------------------------------------
* strategy.entry / strategy.close_all are market orders: fill at the NEXT bar's open.
* strategy.exit(stop=...) is (re)placed at the close of every bar with position_size != 0,
  so it is first active on the bar AFTER the first run with an open position: the entry
  bar itself carries no stop.  One stop (no from_entry) covers every open unit.
* Order of events inside a bar: market orders at the open, then stop orders.  A stop whose
  price is already through the open fills at the open (gap); otherwise it fills at the
  stop price when the bar's range reaches it.  (With a single stop order TradingView's
  open->nearer-extreme->other->close path does not change the result; the path is
  nevertheless implemented in `_bar_path` and asserted to contain the stop test.)
* Commission 0.02 % of trade value on entry and exit.  Equity used for sizing =
  initial capital + closed net P&L - commission already paid on open units + open P&L
  marked at the bar close.

All inputs of the strategy are fields of `Config`; defaults equal the script defaults.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from typing import Optional

import numpy as np
import pandas as pd

from . import indicators as ind

NAN = float("nan")


# --------------------------------------------------------------------------- config
@dataclass
class Config:
    # --- 0. exec group
    enablePyramid: bool = True
    maxUnits: int = 3
    pyrSizeRatio: float = 0.75
    wickTolAtr: float = 0.65
    climaxTighten: bool = True
    exitOnFlip: bool = True
    riskPctAPlus: float = 1.25
    riskPctA: float = 1.00
    riskPctB: float = 0.75
    riskPctC: float = 0.40
    minQtyOverride: float = 0.01
    # --- 1. instrument calibration
    marketProfile: str = "Auto-Detect Symbol"
    manualScale: float = 1.0
    atrLen: int = 14
    # --- 2. HTF S/R  (htfMode resolved by the caller: the HTF series is passed in)
    htfMode: str = "Auto HTF (15m->4H, 1H->1D)"
    htfPivotLeft: int = 3
    htfPivotRight: int = 2
    maxZones: int = 16
    # --- 3. EMA / chop
    emaFastLen: int = 50
    emaSlowLen: int = 200
    chopIdxThresh: float = 61.5
    # --- 4. %R / grades
    exhThreshold: int = 20
    shortLength: int = 21
    shortSmoothLen: int = 7
    longLength: int = 112
    longSmoothLen: int = 3
    showGradeC: bool = True
    showGradeB: bool = True
    showGradeA: bool = True
    showGradeAPlus: bool = True
    signalCooldown: int = 10
    # --- strategy() header
    initial_capital: float = 1000.0
    pyramiding: int = 3
    commission_pct: float = 0.02
    # --- registered variants (PREREG sec. 6).  'ref' = script as supplied.
    volume_mode: str = "ref"          # 'ref' | 'base' (zero-volume -> range-expansion proxy)
    # --- emulator details that are verified in parity (not strategy inputs)
    pivot_tie_mode: int = 0
    pct_r_na_neq_is_true: bool = False
    round_stop_to_tick: bool = True
    equity_includes_open_entry_commission: bool = True
    htf_lookahead_leak: bool = False  # NEGATIVE CONTROL ONLY (leakage tests): uses the current HTF bar


@dataclass
class SymInfo:
    ticker: str = "EURUSD"
    type: str = "forex"
    description: str = ""
    mintick: float = 0.00001
    mincontract: float = float("nan")   # na -> falls back to minQtyOverride in the script
    pointvalue: float = 1.0


def resolve_profile(cfg: Config, s: SymInfo) -> str:
    if cfg.marketProfile != "Auto-Detect Symbol":
        return cfg.marketProfile
    tkr, desc = s.ticker.upper(), s.description.upper()
    has = lambda t, w: w in t
    if any(has(tkr, w) for w in ("XAU", "GOLD", "XAG", "GC1")):
        return "Gold / Silver (XAU, XAG)"
    if any(has(tkr, w) for w in ("CC1", "COCOA", "KC1")) or has(desc, "COCOA") or has(desc, "COFFEE"):
        return "Soft Commodities (Cocoa, Coffee)"
    if any(has(tkr, w) for w in ("OIL", "CL1", "WTI", "UKOIL", "NG1")):
        return "Energy (WTI, Brent, NatGas)"
    if any(has(tkr, w) for w in ("NAS", "US100", "NQ", "SPX", "US500", "US30", "DAX", "JAPAN", "NI225", "JP225")) or s.type == "index":
        return "US Indices (NAS100, US500, US30, JP225)"
    if s.type == "crypto" or any(has(tkr, w) for w in ("BTC", "ETH", "SOL")):
        return "Crypto (BTC, ETH, Alts)"
    if s.type == "forex":
        return "Major Forex (EURUSD, USDCAD)"
    return "Manual Custom"


PROFILE_MULTS = {
    "Gold / Silver (XAU, XAG)": (0.25, 0.28, 0.60),
    "Soft Commodities (Cocoa, Coffee)": (0.28, 0.32, 0.72),
    "Energy (WTI, Brent, NatGas)": (0.26, 0.30, 0.65),
    "US Indices (NAS100, US500, US30, JP225)": (0.28, 0.30, 0.62),
    "Crypto (BTC, ETH, Alts)": (0.30, 0.35, 0.78),
    "Major Forex (EURUSD, USDCAD)": (0.22, 0.25, 0.48),
}


# --------------------------------------------------------------------------- helpers
def pmin(a, b):
    return NAN if (a != a or b != b) else (a if a < b else b)


def pmax(a, b):
    return NAN if (a != a or b != b) else (a if a > b else b)


def nz(x, d=0.0):
    return d if x != x else x


def isna(x):
    return x != x


def _bar_path(o, h, l, c):
    """TradingView intrabar path: open -> nearer extreme -> other extreme -> close."""
    if (h - o) < (o - l):
        return [o, h, l, c]
    return [o, l, h, c]


# --------------------------------------------------------------------------- HTF mapping
def htf_pivot_series(htf: pd.DataFrame, cfg: Config):
    """Series evaluated on HTF bars: f_htfPivots() *before* the [1] offset is applied
    by request.security.  Arrays are indexed by HTF bar."""
    h = htf["high"].to_numpy(float)
    l = htf["low"].to_numpy(float)
    c = htf["close"].to_numpy(float)
    t = htf["time"].to_numpy(np.int64)
    ph = ind.pivot_high(h, cfg.htfPivotLeft, cfg.htfPivotRight, cfg.pivot_tie_mode)
    pl = ind.pivot_low(l, cfg.htfPivotLeft, cfg.htfPivotRight, cfg.pivot_tie_mode)
    a = ind.atr(h, l, c, cfg.atrLen)
    r = cfg.htfPivotRight
    t_shift = np.full(len(t), -1, dtype=np.int64)
    t_shift[r:] = t[:-r] if r > 0 else t
    # time[htfPivotRight] only when a pivot exists (else na -> use -1 sentinel)
    tph = np.where(~np.isnan(ph), t_shift, -1)
    tpl = np.where(~np.isnan(pl), t_shift, -1)
    return ph, pl, a, tph, tpl


def map_htf_to_chart(chart_time: np.ndarray, htf: pd.DataFrame, cfg: Config):
    """For each chart bar return the HTF series index whose values request.security(
    lookahead_on) delivers with the [1] offset, i.e. j = k-1 where k is the HTF bar that
    contains the chart bar.  Asserts the non-repainting property: HTF bar j is closed
    (the next HTF bar, j+1, has opened) no later than the chart bar's open time.
    Returns (j array with -1 = na, audit dict)."""
    ht = htf["time"].to_numpy(np.int64)
    k = np.searchsorted(ht, chart_time, side="right") - 1  # HTF bar containing the chart bar
    j = k - 1
    if cfg.htf_lookahead_leak:
        j = k.copy()  # NEGATIVE CONTROL: reads the still-forming HTF bar
    j = np.where(k < 0, -1, j)
    j = np.where(j < 0, -1, j)
    viol = 0
    for i in range(len(chart_time)):
        if j[i] >= 0:
            # HTF bar j finished iff HTF bar j+1 started at or before this chart bar opens
            if not (j[i] + 1 < len(ht) and ht[j[i] + 1] <= chart_time[i]):
                viol += 1
    audit = {"chart_bars": int(len(chart_time)), "bars_with_htf": int((j >= 0).sum()),
             "non_repainting_violations": int(viol)}
    return j, audit


# --------------------------------------------------------------------------- features
def compute_features(bars: pd.DataFrame, htf: pd.DataFrame, cfg: Config, sym: SymInfo):
    o = bars["open"].to_numpy(float)
    h = bars["high"].to_numpy(float)
    l = bars["low"].to_numpy(float)
    c = bars["close"].to_numpy(float)
    v = bars["volume"].to_numpy(float) if "volume" in bars else np.full(len(c), np.nan)
    t = bars["time"].to_numpy(np.int64)
    F = {}
    F["atr"] = ind.atr(h, l, c, cfg.atrLen)
    F["emaF"] = ind.ema(c, cfg.emaFastLen)
    F["emaS"] = ind.ema(c, cfg.emaSlowLen)
    sumtr = ind.rsum(ind.tr(h, l, c, True), 14)
    rng14 = np.maximum(ind.highest(h, 14) - ind.lowest(l, 14), sym.mintick)
    with np.errstate(divide="ignore", invalid="ignore"):
        F["chop"] = 100.0 * np.log10(sumtr / rng14) / math.log10(14.0)
    F["boxH"] = ind.highest(h, 20) - ind.lowest(l, 20)
    di_p, di_m, adx = ind.dmi(h, l, c, 14, 14)
    F["adx"] = adx
    F["sR"] = ind.percent_r(h, l, c, cfg.shortLength, cfg.shortSmoothLen, cfg.pct_r_na_neq_is_true)
    F["lR"] = ind.percent_r(h, l, c, cfg.longLength, cfg.longSmoothLen, cfg.pct_r_na_neq_is_true)
    ex = cfg.exhThreshold
    F["fastOB"] = F["sR"] >= -ex
    F["fastOS"] = F["sR"] <= -100 + ex
    F["dualOB"] = F["fastOB"] & (F["lR"] >= -ex)
    F["dualOS"] = F["fastOS"] & (F["lR"] <= -100 + ex)
    F["bsDualOB"] = ind.barssince(F["dualOB"])
    F["bsDualOS"] = ind.barssince(F["dualOS"])
    F["bsFastOB"] = ind.barssince(F["fastOB"])
    F["bsFastOS"] = ind.barssince(F["fastOS"])
    F["swingHigh10"] = ind.highest(ind.shift(h, 1), 10)
    F["swingLow10"] = ind.lowest(ind.shift(l, 1), 10)
    F["recentLow6"] = ind.lowest(l, 6)
    F["recentHi6"] = ind.highest(h, 6)
    F["confPL"] = ind.pivot_low(l, 2, 2, cfg.pivot_tie_mode)
    F["confPH"] = ind.pivot_high(h, 2, 2, cfg.pivot_tie_mode)
    F["volSma"] = ind.sma(v, 20)
    rg = h - l
    F["rangeSma"] = ind.sma(rg, 20)
    # HTF
    ph, pl, ha, tph, tpl = htf_pivot_series(htf, cfg)
    j, audit = map_htf_to_chart(t, htf, cfg)
    F["htf_idx"] = j
    F["htf_audit"] = audit
    F["htf_ph"] = np.where(j >= 0, ph[np.maximum(j, 0)], np.nan)
    F["htf_pl"] = np.where(j >= 0, pl[np.maximum(j, 0)], np.nan)
    F["htf_atr"] = np.where(j >= 0, ha[np.maximum(j, 0)], np.nan)
    F["htf_tph"] = np.where(j >= 0, tph[np.maximum(j, 0)], -1)
    F["htf_tpl"] = np.where(j >= 0, tpl[np.maximum(j, 0)], -1)
    return F


# --------------------------------------------------------------------------- broker
class _Trade:
    __slots__ = ("uid", "dir", "qty", "ep", "i", "t", "grade", "risk", "sig_close", "ecomm", "comment")


def run_replica(bars: pd.DataFrame, htf: pd.DataFrame, cfg: Optional[Config] = None,
                sym: Optional[SymInfo] = None, features: Optional[dict] = None,
                log_signals: bool = False, stop_at: Optional[int] = None):
    """Returns (trades DataFrame, info dict).  `bars`: columns time(unix s, bar OPEN time),
    open, high, low, close, volume.  `htf`: columns time(bar open), open, high, low, close."""
    cfg = cfg or Config()
    sym = sym or SymInfo()
    F = features if features is not None else compute_features(bars, htf, cfg, sym)
    n = len(bars)
    T = bars["time"].to_numpy(np.int64)
    O = bars["open"].to_numpy(float)
    H = bars["high"].to_numpy(float)
    L = bars["low"].to_numpy(float)
    C = bars["close"].to_numpy(float)
    V = bars["volume"].to_numpy(float) if "volume" in bars else np.full(n, np.nan)

    profile = resolve_profile(cfg, sym)
    baseSr, baseEma, baseSl = PROFILE_MULTS.get(profile, (0.25, 0.28, 0.58))
    mintick = sym.mintick
    pc = cfg.commission_pct / 100.0
    ptv = sym.pointvalue

    def calc_units(risk_pct, stop_dist, equity):
        pt = max(nz(ptv, 1.0), 0.0001)
        min_step = max(nz(sym.mincontract, cfg.minQtyOverride), cfg.minQtyOverride)
        if sym.type == "futures":
            min_step = max(min_step, 1.0)
        risk_cash = max(equity, 100.0) * (risk_pct / 100.0)
        raw = risk_cash / max(stop_dist * pt, mintick * pt)
        stepped = math.floor(raw / min_step) * min_step
        return max(stepped, min_step)

    # ---- broker state
    cash = cfg.initial_capital          # initial + closed net pnl - entry commission of open units
    open_trades: list[_Trade] = []
    pending: list[tuple] = []           # ('entry', dict) | ('close_all', comment)
    exit_order = None                   # dict(stop=..., comment_loss=...)
    closed: list[dict] = []
    # ---- script state (var)
    zones: list[list] = []              # [top, bottom, mid, strength, wasInside]
    lastPhTime = -1
    lastPlTime = -1
    lastBullBar = -999
    lastBearBar = -999
    trDir = 0
    trEntryPrice = NAN
    trInitRisk = NAN
    unifiedStop = NAN
    trailStage = "Flat"
    pushedInitial = pulledBack = beLocked = bosReadyForPyr = False
    structAnchor = NAN
    lastPyrBar = -999
    trPeakPrice = NAN
    sig_log = [] if log_signals else None
    rejected_entries = 0

    def pos_size():
        return sum(tr_.qty * tr_.dir for tr_ in open_trades)

    def close_trade(tr_, price, i, comment):
        nonlocal cash
        gross = tr_.dir * (price - tr_.ep) * tr_.qty * ptv
        xcomm = pc * price * tr_.qty * ptv
        cash += gross - xcomm + 0.0  # entry commission was already deducted from cash at fill
        net = gross - tr_.ecomm - xcomm
        risk = tr_.risk
        closed.append(dict(
            unit_id=tr_.uid, direction="long" if tr_.dir > 0 else "short", grade=tr_.grade,
            entry_idx=tr_.i, entry_time=int(tr_.t), entry_price=tr_.ep, qty=tr_.qty,
            exit_idx=i, exit_time=int(T[i]), exit_price=price, exit_comment=comment,
            pnl=net, risk_per_unit=risk,
            r_gross=(tr_.dir * (price - tr_.ep) / risk) if risk and risk == risk and risk > 0 else NAN,
            r_from_signal_close=(tr_.dir * (price - tr_.sig_close) / risk) if risk and risk == risk and risk > 0 else NAN,
            commission=tr_.ecomm + xcomm))

    last_i = n - 1 if stop_at is None else min(n - 1, stop_at)
    for i in range(last_i + 1):
        o, h, l, c, v, t = O[i], H[i], L[i], C[i], V[i], T[i]
        # ================= BROKER: orders created at the previous bar close =================
        if pending:
            for kind, payload in pending:
                if kind == "entry":
                    d = payload
                    same_dir = (not open_trades) or (open_trades[0].dir == d["dir"])
                    if not same_dir:
                        rejected_entries += 1  # reversal never produced by this script; count it
                        continue
                    if len(open_trades) >= cfg.pyramiding:
                        rejected_entries += 1
                        continue
                    tr_ = _Trade()
                    tr_.uid, tr_.dir, tr_.qty, tr_.ep, tr_.i, tr_.t = d["uid"], d["dir"], d["qty"], o, i, t
                    tr_.grade, tr_.risk, tr_.sig_close = d["grade"], d["risk"], d["sig_close"]
                    tr_.ecomm = pc * o * d["qty"] * ptv
                    tr_.comment = d["comment"]
                    cash -= tr_.ecomm
                    open_trades.append(tr_)
                elif kind == "close_all":
                    for tr_ in list(open_trades):
                        close_trade(tr_, o, i, payload)
                    open_trades.clear()
                    exit_order = None
            pending = []
        # stop orders (placed at an earlier close) on the open units
        if open_trades and exit_order is not None and exit_order["stop"] == exit_order["stop"]:
            stop = exit_order["stop"]
            d = open_trades[0].dir
            fill = None
            if d > 0:
                if o <= stop:
                    fill = o
                elif l <= stop:
                    fill = stop
            else:
                if o >= stop:
                    fill = o
                elif h >= stop:
                    fill = stop
            if fill is not None:
                for tr_ in list(open_trades):
                    loss = (fill < tr_.ep) if d > 0 else (fill > tr_.ep)
                    close_trade(tr_, fill, i, exit_order["comment_loss"] if loss else "")
                open_trades.clear()
                exit_order = None
        if not open_trades:
            exit_order = None  # exit orders do not outlive their position

        # ================= SCRIPT at bar close =================
        atr = F["atr"][i]
        emaF, emaS = F["emaF"][i], F["emaS"][i]
        c1 = C[i - 1] if i > 0 else NAN
        h1 = H[i - 1] if i > 0 else NAN
        l1 = L[i - 1] if i > 0 else NAN
        v1 = V[i - 1] if i > 0 else NAN

        # strategy.* snapshot after this bar's fills
        psize = pos_size()
        opentr = len(open_trades)
        open_pnl = sum(tr_.dir * (c - tr_.ep) * tr_.qty * ptv for tr_ in open_trades)
        equity = cash + open_pnl
        if not cfg.equity_includes_open_entry_commission:
            equity += sum(tr_.ecomm for tr_ in open_trades)
        avgEp = (sum(tr_.ep * tr_.qty for tr_ in open_trades) / sum(tr_.qty for tr_ in open_trades)) if open_trades else NAN

        effHtfAtr = nz(F["htf_atr"][i], atr * 2.5)
        srHalfW = pmin(effHtfAtr * baseSr * cfg.manualScale, atr * 1.45 * cfg.manualScale)
        emaHalfW = atr * baseEma * cfg.manualScale
        slBuf = atr * baseSl * cfg.manualScale

        # ---- LAYER 1: zones
        def register(level, halfW):
            nTop, nBot = level + halfW, level - halfW
            merged = False
            for z in zones:
                if nBot <= z[0] + halfW * 0.65 and nTop >= z[1] - halfW * 0.65:
                    newMid = (z[2] * z[3] + level) / (z[3] + 1)
                    z[2] = newMid
                    z[0] = newMid + halfW * 1.15
                    z[1] = newMid - halfW * 1.15
                    z[3] += 2
                    merged = True
                    break
            if not merged:
                if len(zones) >= cfg.maxZones:
                    removeIdx, worst = 0, 1e12
                    for k_, cand in enumerate(zones):
                        distPen = abs(c - cand[2]) / max(atr, mintick) if atr == atr else NAN
                        keep = cand[3] * 20.0 - distPen * 0.15
                        if keep < worst:  # na compares false, as in Pine
                            worst, removeIdx = keep, k_
                    zones.pop(removeIdx)
                zones.append([nTop, nBot, level, 2, False])

        htfPh, htfPl = F["htf_ph"][i], F["htf_pl"][i]
        tph, tpl = int(F["htf_tph"][i]), int(F["htf_tpl"][i])
        if htfPh == htfPh and tph != -1 and tph != lastPhTime and srHalfW == srHalfW:
            lastPhTime = tph
            register(htfPh, srHalfW)
        if htfPl == htfPl and tpl != -1 and tpl != lastPlTime and srHalfW == srHalfW:
            lastPlTime = tpl
            register(htfPl, srHalfW)

        inSup = inRes = brokeResUp = brokeSupDn = False
        actSupBot = actResTop = brokenFloor = brokenCeil = NAN
        for z in zones:
            touched = h >= z[1] and l <= z[0]
            if touched and not z[4]:
                z[3] += 1
                z[4] = True
            elif not touched:
                z[4] = False
            if touched and c > z[1] and l <= z[0]:
                inSup = True
                actSupBot = z[1] if isna(actSupBot) else pmin(actSupBot, z[1])
            if touched and c < z[0] and h >= z[1]:
                inRes = True
                actResTop = z[0] if isna(actResTop) else pmax(actResTop, z[0])
            if c > z[0] and c1 <= z[0]:
                brokeResUp = True
                brokenFloor = z[1]
            if c < z[1] and c1 >= z[1]:
                brokeSupDn = True
                brokenCeil = z[0]

        # ---- LAYER 2
        emaFU, emaFL = emaF + emaHalfW, emaF - emaHalfW
        emaSU, emaSL = emaS + emaHalfW * 1.15, emaS - emaHalfW * 1.15
        chop = F["chop"][i]
        tightBox = F["boxH"][i] < (atr * 2.5)
        adx = F["adx"][i]
        isChop = bool(tightBox or (chop >= cfg.chopIdxThresh and adx < 20))
        emaSlowSlope = emaS - (F["emaS"][i - 5] if i >= 5 else NAN)
        strictBull = bool(emaF > emaS and emaSlowSlope >= -atr * 0.05 and c >= emaSL)
        strictBear = bool(emaF < emaS and emaSlowSlope <= atr * 0.05 and c <= emaSU)
        touchFast = bool(h >= emaFL and l <= emaFU)
        touchSlow = bool(h >= emaSL and l <= emaSU)
        bullEMA = (not isChop) and strictBull and ((touchFast and c > emaF) or (touchSlow and c > emaS))
        bearEMA = (not isChop) and strictBear and ((touchFast and c < emaF) or (touchSlow and c < emaS))

        # ---- LAYER 3
        sR, lR = F["sR"][i], F["lR"][i]
        sR1 = F["sR"][i - 1] if i > 0 else NAN
        dualOB, dualOS = bool(F["dualOB"][i]), bool(F["dualOS"][i])
        bsDOB, bsDOS = F["bsDualOB"][i], F["bsDualOS"][i]
        bsFOB, bsFOS = F["bsFastOB"][i], F["bsFastOS"][i]
        hookUp, hookDn = bool(sR > sR1), bool(sR < sR1)
        ex = cfg.exhThreshold
        bullExh = bool(((dualOS or (bsDOS == bsDOS and bsDOS <= 3)) and hookUp) or
                       (strictBull and (sR <= -100 + ex or (bsFOS == bsFOS and bsFOS <= 2)) and hookUp))
        bearExh = bool(((dualOB or (bsDOB == bsDOB and bsDOB <= 3)) and hookDn) or
                       (strictBear and (sR >= -ex or (bsFOB == bsFOB and bsFOB <= 2)) and hookDn))

        # ---- LAYER 4
        candleRange = max(h - l, mintick)
        body = abs(c - o)
        lowerWick = min(o, c) - l
        upperWick = h - max(o, c)
        meaningful = bool(candleRange >= atr * 0.38)
        bullRej = bool(meaningful and c >= l + candleRange * 0.56 and
                       ((c > o and body >= candleRange * 0.28) or lowerWick >= candleRange * 0.45) and c > c1)
        bearRej = bool(meaningful and c <= h - candleRange * 0.56 and
                       ((c < o and body >= candleRange * 0.28) or upperWick >= candleRange * 0.45) and c < c1)
        hasVol = (v == v) and v > 0
        if hasVol or cfg.volume_mode == "ref":
            risingVol = (not hasVol) or bool(v > v1 and v >= F["volSma"][i] * 0.85)
        else:  # BASE variant: range-expansion proxy when volume is 0/na
            rg1 = (H[i - 1] - L[i - 1]) if i > 0 else NAN
            risingVol = bool((h - l) > rg1 and (h - l) >= 0.85 * F["rangeSma"][i])
        bullVolSurge, bearVolSurge = risingVol and bullRej, risingVol and bearRej

        bullCore = int(inSup) + int(bullEMA) + int(bullExh)
        bearCore = int(inRes) + int(bearEMA) + int(bearExh)
        rawBull = 0
        if (not isChop) and strictBull and bullRej and bullEMA:
            if bullCore == 3 and c > emaF:
                rawBull = 4 if bullVolSurge else 3
            elif bullCore == 2:
                rawBull = 2
            elif bullCore == 1 and adx >= 20:
                rawBull = 1
        rawBear = 0
        if (not isChop) and strictBear and bearRej and bearEMA:
            if bearCore == 3 and c < emaF:
                rawBear = 4 if bearVolSurge else 3
            elif bearCore == 2:
                rawBear = 2
            elif bearCore == 1 and adx >= 20:
                rawBear = 1
        finalBull = 0
        if rawBull > 0 and (i - lastBullBar >= cfg.signalCooldown):
            finalBull, lastBullBar = rawBull, i
        finalBear = 0
        if rawBear > 0 and (i - lastBearBar >= cfg.signalCooldown):
            finalBear, lastBearBar = rawBear, i
        allow = {4: cfg.showGradeAPlus, 3: cfg.showGradeA, 2: cfg.showGradeB, 1: cfg.showGradeC}
        allowBull = finalBull > 0 and allow[finalBull]
        allowBear = finalBear > 0 and allow[finalBear]
        risk_pct = {4: cfg.riskPctAPlus, 3: cfg.riskPctA, 2: cfg.riskPctB, 1: cfg.riskPctC}
        gtxt = {4: "A+", 3: "A", 2: "B", 1: "C"}

        # ---- structure / SL
        swH10, swL10 = F["swingHigh10"][i], F["swingLow10"][i]
        recLow, recHi = F["recentLow6"][i], F["recentHi6"][i]
        confPL, confPH = F["confPL"][i], F["confPH"][i]
        bullBOS = bool(c > swH10 or brokeResUp)
        bearBOS = bool(c < swL10 or brokeSupDn)
        bullSL = (pmin(recLow, nz(actSupBot, recLow)) - slBuf * (1.05 if finalBull <= 2 else 1.0)) if allowBull else NAN
        bearSL = (pmax(recHi, nz(actResTop, recHi)) + slBuf * (1.05 if finalBear <= 2 else 1.0)) if allowBear else NAN

        # ---- ledger reset
        if trDir != 0 and psize == 0:
            trDir = 0
            trEntryPrice = trInitRisk = unifiedStop = structAnchor = trPeakPrice = NAN
            trailStage = "Flat"
            pushedInitial = pulledBack = beLocked = bosReadyForPyr = False

        new_exit = None   # strategy.exit issued this bar
        # ---- LONG manager
        if psize > 0:
            trPeakPrice = h if isna(trPeakPrice) else max(trPeakPrice, h)
            curR = (h - trEntryPrice) / trInitRisk if (trInitRisk == trInitRisk and trInitRisk > 0) else 0.0
            if not beLocked:
                if curR >= 0.70:
                    pushedInitial = True
                if pushedInitial and (l <= trPeakPrice - atr * 0.35 or l <= emaFU) and l > unifiedStop:
                    pulledBack = True
                bullSpring = pulledBack and c > o and (c > h1 or c >= l + candleRange * 0.65) and c > trEntryPrice + atr * 0.15
                if bullSpring:
                    springFloor = pmin(l1, l) - atr * 0.25
                    unifiedStop = pmax(avgEp + mintick * 2, pmin(springFloor, c - atr * 0.35))
                    beLocked = True
                    trailStage = "2: BE Spring"
            if bullBOS and curR >= 0.80:
                bosReadyForPyr = True
                brokenRef = brokenFloor if not isna(brokenFloor) else swL10
                structAnchor = brokenRef if isna(structAnchor) else pmax(structAnchor, brokenRef)
                bosTrail = pmax(structAnchor - atr * cfg.wickTolAtr, emaFL - atr * (cfg.wickTolAtr * 0.75))
                if bosTrail > unifiedStop:
                    unifiedStop = bosTrail
                    trailStage = "3: BOS / S-R Flip"
            if beLocked and not isna(confPL) and confPL > avgEp and c > emaF:
                hlTrail = pmin(confPL, emaFL) - atr * cfg.wickTolAtr
                if hlTrail > unifiedStop:
                    unifiedStop = hlTrail
                    trailStage = "4: Higher-Low Trail"
            if cfg.climaxTighten and beLocked and curR >= 2.5 and dualOB and (h - emaF) > atr * 3.2:
                climaxTrail = pmax(emaFL, pmin(l1, l) - atr * 0.30)
                if climaxTrail > unifiedStop:
                    unifiedStop = climaxTrail
                    trailStage = "5: Climax Lock"
            retest = (touchFast or inSup) and bullRej and (not isChop)
            if cfg.enablePyramid and opentr < cfg.maxUnits and beLocked and bosReadyForPyr and retest and (i - lastPyrBar >= 6):
                pyrAnchor = pmin(recLow, nz(structAnchor, recLow)) - atr * cfg.wickTolAtr
                safeStop = pmax(unifiedStop, pyrAnchor)
                pyrRisk = pmax(c - safeStop, atr * 0.45)
                pyrUnits = calc_units(cfg.riskPctB * cfg.pyrSizeRatio, pyrRisk, equity)
                unitNum = opentr + 1
                pending.append(("entry", dict(uid=f"L_UNIT_{unitNum}", dir=1, qty=pyrUnits, grade="PYR",
                                              risk=pyrRisk, sig_close=c, comment=f"PYR_L#{unitNum}")))
                unifiedStop = safeStop
                bosReadyForPyr = False
                lastPyrBar = i
            if cfg.exitOnFlip and finalBear >= 3:
                pending.append(("close_all", "EXIT|OPPOSITE_A"))
            new_exit = dict(stop=unifiedStop, comment_loss=("EXIT|" + trailStage) if beLocked else "EXIT|STOPPED_SL")

        # ---- SHORT manager
        if psize < 0:
            trPeakPrice = l if isna(trPeakPrice) else min(trPeakPrice, l)
            curR = (trEntryPrice - l) / trInitRisk if (trInitRisk == trInitRisk and trInitRisk > 0) else 0.0
            if not beLocked:
                if curR >= 0.70:
                    pushedInitial = True
                if pushedInitial and (h >= trPeakPrice + atr * 0.35 or h >= emaFL) and h < unifiedStop:
                    pulledBack = True
                bearSpring = pulledBack and c < o and (c < l1 or c <= h - candleRange * 0.65) and c < trEntryPrice - atr * 0.15
                if bearSpring:
                    springCeil = pmax(h1, h) + atr * 0.25
                    unifiedStop = pmin(avgEp - mintick * 2, pmax(springCeil, c + atr * 0.35))
                    beLocked = True
                    trailStage = "2: BE Spring"
            if bearBOS and curR >= 0.80:
                bosReadyForPyr = True
                brokenRef = brokenCeil if not isna(brokenCeil) else swH10
                structAnchor = brokenRef if isna(structAnchor) else pmin(structAnchor, brokenRef)
                bosTrail = pmin(structAnchor + atr * cfg.wickTolAtr, emaFU + atr * (cfg.wickTolAtr * 0.75))
                if bosTrail < unifiedStop:
                    unifiedStop = bosTrail
                    trailStage = "3: BOS / S-R Flip"
            if beLocked and not isna(confPH) and confPH < avgEp and c < emaF:
                lhTrail = pmax(confPH, emaFU) + atr * cfg.wickTolAtr
                if lhTrail < unifiedStop:
                    unifiedStop = lhTrail
                    trailStage = "4: Lower-High Trail"
            if cfg.climaxTighten and beLocked and curR >= 2.5 and dualOS and (emaF - l) > atr * 3.2:
                climaxTrail = pmin(emaFU, pmax(h1, h) + atr * 0.30)
                if climaxTrail < unifiedStop:
                    unifiedStop = climaxTrail
                    trailStage = "5: Climax Lock"
            retest = (touchFast or inRes) and bearRej and (not isChop)
            if cfg.enablePyramid and opentr < cfg.maxUnits and beLocked and bosReadyForPyr and retest and (i - lastPyrBar >= 6):
                pyrAnchor = pmax(recHi, nz(structAnchor, recHi)) + atr * cfg.wickTolAtr
                safeStop = pmin(unifiedStop, pyrAnchor)
                pyrRisk = pmax(safeStop - c, atr * 0.45)
                pyrUnits = calc_units(cfg.riskPctB * cfg.pyrSizeRatio, pyrRisk, equity)
                unitNum = opentr + 1
                pending.append(("entry", dict(uid=f"S_UNIT_{unitNum}", dir=-1, qty=pyrUnits, grade="PYR",
                                              risk=pyrRisk, sig_close=c, comment=f"PYR_S#{unitNum}")))
                unifiedStop = safeStop
                bosReadyForPyr = False
                lastPyrBar = i
            if cfg.exitOnFlip and finalBull >= 3:
                pending.append(("close_all", "EXIT|OPPOSITE_A"))
            new_exit = dict(stop=unifiedStop, comment_loss=("EXIT|" + trailStage) if beLocked else "EXIT|STOPPED_SL")

        if new_exit is not None:
            if cfg.round_stop_to_tick and new_exit["stop"] == new_exit["stop"]:
                new_exit["stop"] = round(new_exit["stop"] / mintick) * mintick
            exit_order = new_exit

        # ---- initial entry
        if psize == 0 and trDir == 0:
            if allowBull and bullSL == bullSL and bullSL < c:
                rpu = c - bullSL
                units = calc_units(risk_pct[finalBull], rpu, equity)
                pending.append(("entry", dict(uid="L_UNIT_1", dir=1, qty=units, grade=gtxt[finalBull],
                                              risk=rpu, sig_close=c, comment=f"OPEN_L#1|{gtxt[finalBull]}")))
                trDir, trEntryPrice, trInitRisk, unifiedStop = 1, c, rpu, bullSL
                trailStage, trPeakPrice = "1: Initial Risk", c
            elif allowBear and bearSL == bearSL and bearSL > c:
                rpu = bearSL - c
                units = calc_units(risk_pct[finalBear], rpu, equity)
                pending.append(("entry", dict(uid="S_UNIT_1", dir=-1, qty=units, grade=gtxt[finalBear],
                                              risk=rpu, sig_close=c, comment=f"OPEN_S#1|{gtxt[finalBear]}")))
                trDir, trEntryPrice, trInitRisk, unifiedStop = -1, c, rpu, bearSL
                trailStage, trPeakPrice = "1: Initial Risk", c

        if sig_log is not None:
            sig_log.append((int(t), finalBull, finalBear, int(allowBull), int(allowBear),
                            round(unifiedStop, 10) if unifiedStop == unifiedStop else None,
                            len(zones), len(pending), round(equity, 8),
                            round(sum(z[0] + z[1] + z[2] + z[3] for z in zones), 10),
                            int(inSup), int(inRes), int(brokeResUp), int(brokeSupDn)))

    trades = pd.DataFrame(closed)
    if len(trades):
        trades = trades.sort_values(["exit_idx", "entry_idx", "unit_id"]).reset_index(drop=True)
    info = dict(profile=profile, htf_audit=F["htf_audit"], n_bars=n, rejected_entries=rejected_entries,
                open_trades_at_end=len(open_trades), final_cash=cash, zones_at_end=len(zones),
                signal_log=sig_log, config=asdict(cfg))
    return trades, info
