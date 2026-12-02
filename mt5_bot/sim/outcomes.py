"""Outcome library: for every bar i and direction, the result of entering at the OPEN of bar i+1
under a fixed exit rule, vectorised across all entries (the loop is over holding steps).

Price conventions (bars are BID; ``spread`` per bar in price units from costs.py):
  long : enters at open[j] + spread[j]  (j = i+1), exits at bid.
         stop hit when low <= stop; target hit when high >= target.
  short: enters at bid open[j], exits at ask = bid + spread[k] of the exit bar.
         stop hit when high + spread >= stop; target hit when low + spread <= target.
  Stop level = actual entry fill -/+ stop distance D = stop_atr * A(i) (A known at the signal bar).
  R unit = D. A stop gap (open already beyond the stop) fills at that bar's open (worse than the stop).
  If a stop and any other exit are possible in one bar the stop is taken.
  Target fills at the target price (a favourable gap is not credited). Time exit: at the CLOSE of the
  ``time_bars``-th bar counting the entry bar as bar 1 (long exits at bid close, short at close+spread).
  Trail (chandelier): level = highest high (long; lowest ask-low for short) since entry minus
  trail_atr * A(i), updated at each bar's close, effective from the next bar, never loosened.
  Breakeven: once a bar's extreme reached entry +/- be_r * D, the stop moves to the entry fill,
  effective from the next bar. Trail is applied before breakeven; the higher stop wins.
  Optional stress slippage ``slip`` (price units per bar): every fill (entry and exit incl. stops)
  is worsened by slip[bar of the fill]. Commission (price units per round trip) is charged in R.
  mae_r / mfe_r: worst / best excursion from the entry fill in R (>= 0) over the bars held, on the
  same bid/ask conventions; the exit bar counts fully for MAE, and for MFE except when the exit is a
  stop (then the stop bar's favourable excursion is ignored: order inside the bar unknown).

Implementation: the short side is simulated as a long on mirrored prices (p -> -ask), so there is one
code path; tests/test_outcomes.py checks it against an independent explicit long/short brute force.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import costs as _costs
from .features import atr_wilder, bars_to_frame

# exit reason codes
REASON_NONE, REASON_STOP, REASON_TARGET, REASON_TIME, REASON_TRAIL, REASON_BE = 0, 1, 2, 3, 4, 5
REASON_NAMES = {0: "none", 1: "stop", 2: "target", 3: "time", 4: "trail", 5: "breakeven"}


@dataclass(frozen=True)
class ExitRule:
    stop_atr: float = 2.0
    time_bars: int = 32
    target_r: float | None = None
    trail_atr: float | None = None
    be_r: float | None = None
    name: str = ""

    def label(self) -> str:
        if self.name:
            return self.name
        parts = [f"S{self.stop_atr:g}A", f"T{self.time_bars}"]
        if self.target_r is not None:
            parts.append(f"TG{self.target_r:g}R")
        if self.trail_atr is not None:
            parts.append(f"CH{self.trail_atr:g}A")
        if self.be_r is not None:
            parts.append(f"BE{self.be_r:g}R")
        return "_".join(parts)


STANDARD_EXITS = {
    "T8": ExitRule(2.0, 8, name="T8"),
    "T32": ExitRule(2.0, 32, name="T32"),
    "T128": ExitRule(2.0, 128, name="T128"),
    "CH3": ExitRule(2.0, 256, trail_atr=3.0, name="CH3"),
    "TG2R": ExitRule(2.0, 64, target_r=2.0, name="TG2R"),
}


@dataclass
class Outcome:
    """Per signal bar i (entry at open of i+1) results for one direction; NaN / 0 where undefined."""
    r: np.ndarray
    bars_held: np.ndarray        # float64, NaN where undefined (exit bar index = i + bars_held)
    exit_reason: np.ndarray      # int8
    mae_r: np.ndarray
    mfe_r: np.ndarray
    gap: np.ndarray              # int8: 1 if a stop filled at a gap open


@dataclass
class OutcomeSet:
    time: np.ndarray             # bar open time per bar index (raw server time)
    long: Outcome
    short: Outcome
    rule: ExitRule
    symbol: str = ""
    meta: dict = field(default_factory=dict)

    def get(self, direction) -> Outcome:
        return self.long if direction in (1, "long") else self.short


def _empty(n) -> Outcome:
    return Outcome(np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, np.int8),
                   np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, np.int8))


def _simulate_long(entry_px, O, H, L, C, slip, A, rule: ExitRule, comm) -> Outcome:
    """Core: long on (possibly mirrored) arrays. entry_px[j] = price paid when entering at open of bar j
    (before slip). O,H,L,C: prices at which a long exits (bid; or mirrored ask). Returns Outcome(n)."""
    n = len(O)
    out = _empty(n)
    T = int(rule.time_bars)
    if T < 1:
        raise ValueError("time_bars must be >= 1")
    ii = np.arange(0, max(n - T, 0))                       # need i + T <= n - 1
    ok = (np.isfinite(A[ii]) & (A[ii] > 0) & np.isfinite(entry_px[ii + 1]) if len(ii) else
          np.zeros(0, bool))
    ii = ii[ok]
    m = len(ii)
    if m == 0:
        return out
    j = ii + 1
    E = entry_px[j] + slip[j]
    D = rule.stop_atr * A[ii]
    S = E - D
    kind = np.full(m, REASON_STOP, np.int8)
    tgt = E + rule.target_r * D if rule.target_r is not None else None
    trail_d = rule.trail_atr * A[ii] if rule.trail_atr is not None else None
    be_lvl = E + rule.be_r * D if rule.be_r is not None else None
    hh = np.full(m, -np.inf)
    armed = np.zeros(m, bool)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, np.int8)
    bars = np.zeros(m)
    mae = np.zeros(m)
    mfe = np.zeros(m)
    gap = np.zeros(m, np.int8)
    act = np.arange(m)
    for h in range(T):
        if len(act) == 0:
            break
        k = j[act] + h
        o, hi, lo, cl = O[k], H[k], L[k], C[k]
        e, s = E[act], S[act]
        mae[act] = np.maximum(mae[act], e - lo)
        gp = o <= s
        stop_hit = gp | (lo <= s)
        if tgt is not None:
            tg_hit = ~stop_hit & (hi >= tgt[act])
        else:
            tg_hit = np.zeros(len(act), bool)
        time_hit = ~stop_hit & ~tg_hit & (h == T - 1)
        # favourable excursion: ignore the bar if the exit is a stop
        mfe[act] = np.where(stop_hit, mfe[act], np.maximum(mfe[act], hi - e))
        done = stop_hit | tg_hit | time_hit
        if done.any():
            d_idx = act[done]
            fill = np.where(stop_hit, np.where(gp, o, s), np.where(tg_hit, tgt[act] if tgt is not None else 0.0, cl))
            exit_px[d_idx] = fill[done] - slip[k[done]]
            reason[d_idx] = np.where(stop_hit[done], kind[d_idx],
                                     np.where(tg_hit[done], REASON_TARGET, REASON_TIME))
            bars[d_idx] = h + 1
            gap[d_idx] = (stop_hit & gp)[done]
        keep = ~done
        act = act[keep]
        if len(act) == 0:
            break
        hi_k = hi[keep]
        if trail_d is not None:
            hh[act] = np.maximum(hh[act], hi_k)
            cand = hh[act] - trail_d[act]
            raise_ = cand > S[act]
            S[act] = np.where(raise_, cand, S[act])
            kind[act] = np.where(raise_, REASON_TRAIL, kind[act])
        if be_lvl is not None:
            armed[act] |= hi_k >= be_lvl[act]
            raise_ = armed[act] & (E[act] > S[act])
            S[act] = np.where(raise_, E[act], S[act])
            kind[act] = np.where(raise_, REASON_BE, kind[act])
    r = (exit_px - E) / D - comm / D
    out.r[ii] = r
    out.bars_held[ii] = bars
    out.exit_reason[ii] = reason
    out.mae_r[ii] = mae / D
    out.mfe_r[ii] = mfe / D
    out.gap[ii] = gap
    return out


def simulate_outcomes(o, h, l, c, atr, spread, rule: ExitRule, commission: float = 0.0, slip=None,
                      time=None, symbol: str = "") -> OutcomeSet:
    """Array-level entry point. All price arrays are BID, float64, length n. atr[i] = A at signal bar i."""
    o, h, l, c, atr, spread = (np.asarray(a, dtype=np.float64) for a in (o, h, l, c, atr, spread))
    n = len(o)
    slip = np.zeros(n) if slip is None else np.asarray(slip, dtype=np.float64)
    long_ = _simulate_long(o + spread, o, h, l, c, slip, atr, rule, commission)
    # short on mirrored ask prices: entry at bid open -> -open; exits at ask -> -(price + spread)
    short_ = _simulate_long(-o, -(o + spread), -(l + spread), -(h + spread), -(c + spread), slip, atr,
                            rule, commission)
    t = np.arange(n, dtype=np.int64) if time is None else np.asarray(time, dtype=np.int64)
    return OutcomeSet(t, long_, short_, rule, symbol)


def outcomes_for_bars(bars, rule: ExitRule, symbol: str = "", spread_table=None, point=None,
                      commission_table=None, stress: bool = False, atr=None) -> OutcomeSet:
    """Outcomes for a bar DataFrame. spread_table: costs.SpreadTable (None -> zero spread, NO cost model).
    stress=True applies costs.stress_slip_price to every fill."""
    df = bars_to_frame(bars)
    t = df["time"].to_numpy(np.int64)
    n = len(df)
    A = atr_wilder(df) if atr is None else np.asarray(atr, dtype=np.float64)
    if spread_table is None:
        sp, slip = np.zeros(n), None
    else:
        sp = spread_table.spread_price(symbol, t, point)
        slip = spread_table.stress_slip_price(symbol, t, point) if stress else None
    comm = _costs.commission_price(symbol, commission_table)
    res = simulate_outcomes(df["open"].to_numpy(), df["high"].to_numpy(), df["low"].to_numpy(),
                            df["close"].to_numpy(), A, sp, rule, comm, slip, t, symbol)
    res.meta.update({"cost_model": _costs.COST_MODEL_VERSION, "stress": bool(stress),
                     "commission_notice": _costs.commission_notice(),
                     "spread_costs": spread_table is not None})
    return res
