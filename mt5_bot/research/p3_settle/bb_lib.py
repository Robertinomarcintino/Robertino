# -*- coding: utf-8 -*-
"""s3bb: cocoa, entry at the settlement spike, second version (definition: research/p3_settle/readings_3bb.txt, items quoted as [n]; builder's items 18 onward in the same file).
Plain words:
  * P = the FIRST window bar whose RV reaches g (known at its own close, nothing later is used) [3]; colour of P = direction [4]; entry at the close of P [5];
  * stop 2.2% of the fill in every definition [6]; the trade is held until the last bar of the NEXT session that opens before that session's own window [7];
  * exactly one extra exit per definition: none, a fixed target (1.0 / 1.5 / 2.0 stops), a trailing stop that takes over at break-even (0.5 / 1.0 stops), or a structure exit
    on 1-minute swings of 5 / 50 bars [8]; order inside a bar [9];
  * periods by the date of P [12], pass rule per period [14], the counted random comparison [15] (luck_share, random_sets);
  * the gated loader for bars from 2022-01-01 on (only with the open marker of the frozen addendum) [16].
Reused from the s3ba code (same reading): ba_lib.BaData, from_sym, window_of, swing_flags, _last_confirmed, alt_columns, STOP_FRAC, cost_model_name, sha256_file.
New here: P, the session table per spike size, the time exit, targets, trailing, swing length L, the order inside a bar, the engine, the random sets, the gated loader."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import NamedTuple, Optional

import numba as nb
import numpy as np
import pandas as pd

from research.common import dataloader as dl
from research.common import m1loader
from research.p3_settle import ba_lib as BL
from research.p3_settle.ba_lib import BaData, STOP_FRAC, from_sym, window_of  # noqa: F401 (re-exported)

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
READINGS = HERE / "readings_3bb.txt"
FAMILY = "s3bb_spike_causal_overnight"
ADDENDUM_FILE = MT5 / "library" / "00_phase3_programme_addendum21.md"
ADDENDUM_SHA256 = "6262fcc8c6e3c5ef727e1c14d058de6cd4bcf4421f37d51a5b7b9809834f05ca"            # set by the lead when addendum 21 was frozen; None makes the real run refuse
LIST_SCHEMA = "p3_settle_bb_defs/1"
ADDENDUM_ID = "S3BB-COCOA-M1"     # id of the frozen addendum 21; the list carries it so that the gate can tie list and addendum together (lead)

MIN_BARS = 300
NPREV_RV = 60
WIN_START = {"early": 18 * 60 + 44, "late": 19 * 60 + 44}          # first minute of the window [2]
GS = (2, 4)
EXITS = ("E0", "TG10", "TG15", "TG20", "TR05", "TR10", "X5", "X50")
TARGET_K = {"TG10": 1.0, "TG15": 1.5, "TG20": 2.0}
TRAIL_K = {"TR05": 0.5, "TR10": 1.0}
STRUCT_L = {"X5": 5, "X50": 50}
PERIOD_BOUNDS = (dl.RECENT_DISCOVERY_END, dl.VALIDATION_FROM)       # P < 2022-01-01 -> 1; < 2022-12-01 -> 2; else 3 (until the sealed cut) [12]
# exit codes
C_STOP, C_STOPGAP, C_TRAIL, C_TRAILGAP, C_TARGET, C_TARGETGAP, C_STRUCT, C_TIME = 1, 2, 3, 4, 5, 6, 7, 8
REASON = {C_STOP: "stop", C_STOPGAP: "stop_gap", C_TRAIL: "trail", C_TRAILGAP: "trail_gap", C_TARGET: "target", C_TARGETGAP: "target_gap", C_STRUCT: "structure", C_TIME: "time"}
REASON_NAMES = tuple(REASON[k] for k in sorted(REASON))
MIN_TRADES, MIN_T, N_SETS = 60, 2.0, 1000                           # [14] [15]


class Defn(NamedTuple):
    g: int
    exit: str


def vid(d: Defn, mirror: bool = False) -> str:
    return "%s-G%d-%s-M1-cocoa" % ("SBBM" if mirror else "SBB", d.g, d.exit)


def counted_definitions() -> list:
    return [Defn(g, e) for g in GS for e in EXITS]


def make_list() -> dict:
    """the 16 definitions and their 16 mirrors in a stable order (counted first) [10]."""
    units = []
    for mirror in (False, True):
        for d in counted_definitions():
            units.append({"variant_id": vid(d, mirror), "g": d.g, "exit": d.exit, "mirror": mirror, "counted": not mirror})
    return {"schema": LIST_SCHEMA, "list_id": "s3bb-cocoa-1", "addendum": ADDENDUM_ID, "n_units": len(units), "n_counted": 16, "units": units}


def list_bytes(lst: dict) -> bytes:
    return (json.dumps(lst, sort_keys=True, indent=1) + "\n").encode("utf-8")


def period_of(t_p) -> np.ndarray:
    t = np.asarray(t_p, np.int64)
    return np.where(t < PERIOD_BOUNDS[0], 1, np.where(t < PERIOD_BOUNDS[1], 2, 3))


# ------------------------------------------------------------------------------------------ data
def data_from_df(df: pd.DataFrame, sym: str = "Cocoa") -> BaData:
    """BaData from a frame of M1 bars (columns as m1loader.load_m1_bars gives them), by the same steps as common_st.Sym (cost-model spread, commission, financing inputs, D per session).
    Used for the gated path; for bars before 2022-01-01 the result equals ba_lib.from_sym (checked in the rehearsal)."""
    from research.p3_atlas import common as C
    from research.p3_search import harness as H
    from research.p3_search2 import conv as V
    from research.p3_settle import settle as ST
    from research.p3_trend import libz
    from research.p3_trend import trend as T
    t = np.array(df["time"], dtype=np.int64, copy=True, order="C")
    o, h, l, c, v = (ST.wr(df[k]) for k in ("open", "high", "low", "close", "tick_volume"))
    point = float(df.attrs["point"])
    st, _ = C.cost_tables()
    hourly, ov = H.hourly_table(st, sym)
    pts, _ok = V.effective_spread_d035(hourly, ov, t, "M1")
    assert abs(float(st.points[sym]) - point) < 1e-12, "point differs between the loader and the cost table"
    sp = ST.wr(pts * float(st.points[sym]))
    comm, _known = C.commission_price_table(sym)
    tab = ST.build_sessions(t, o, h, l, c, v, T.atr14)
    fs = libz.finance_spec(sym)
    ratios = fs["ratios"] if fs else [0.0] * 7
    M, W, CP = T.bar_cumulatives(t, c, ratios)
    return BaData(t=t, o=o, h=h, l=l, c=c, v=v, sp=sp, comm=float(comm[sym]), fs=fs, M=M, W=W, CP=CP, D_q=tab["D"].to_numpy(float), sym=sym, meta={"point": point})


def load_m1_gated(symbol: str, addendum_id: str, marker_dir=None) -> pd.DataFrame:
    """M1 bars of every day before the sealed cut (2025-12-01), released ONLY by the open marker of a frozen addendum (`exact_open_<id>.json`, not spent), the same check as the exact-indicator
    track (dataloader._check_marker, kind 'exact'). Raises PermissionError otherwise. m1loader itself is not changed: its refusals stay. `marker_dir` is for tests only."""
    dl._check_marker(addendum_id, marker_dir, dl.EXACT_PERIOD)
    raw = m1loader.m1files.load_m1(Path(dl.DEFAULT_REPO) / m1loader.M1_EXPORT_NAME, symbol, sealed_from=m1loader.SEALED_FROM, validate=True)
    t = raw["time"]
    if int(np.count_nonzero(t >= m1loader.SEALED_FROM)):
        raise ValueError("%s: sealed bars present" % symbol)
    files = [Path(p).name for p in raw["meta"]["files"]]
    m = t < m1loader.SEALED_FROM
    df = pd.DataFrame({"time": t[m]})
    df["dt"] = pd.to_datetime(df["time"], unit="s")
    for k in ("open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        df[k] = raw[k][m]
    df.attrs.update(period="exact", point=raw["meta"]["point"], digits=raw["meta"]["digits"], files=files, tf="M1", file_name=symbol)
    return df


# ------------------------------------------------------------------------------------------ sessions per spike size
def build_sessions_bb(d: BaData, g: int) -> pd.DataFrame:
    """One row per session. status: short / no_window_bar / no_spike (no window bar with RV >= g) / no_colour / no_next_session / no_bar_before_next_window / ok.
    p = the FIRST window bar (time order) whose RV >= g, with RV(j) = volume(j) / median volume of the 60 array neighbours before j (all in the same session, median > 0) [3].
    Tx = index of the time-exit bar: the last bar of session q+1 that opens before that session's own window start [7]."""
    t, h, l, c, o, v = d.t, d.h, d.l, d.c, d.o, d.v
    _sid, first, last = m1loader.sessions(t)
    ns = len(first)
    rows = []
    for q in range(ns):
        S, E = int(first[q]), int(last[q])
        n = E - S + 1
        fm = int((t[S] % 86400) // 60)
        kind, lo, hi = window_of(fm)
        r = {"q": q, "S": S, "E": E, "n": n, "first_min": fm, "kind": kind, "status": "ok", "p": -1, "rv": np.nan, "colour": 0, "nS": -1, "nE": -1, "Tx": -1,
             "D": float(d.D_q[q]) if q < len(d.D_q) else np.nan}
        if q + 1 < ns:
            r["nS"], r["nE"] = int(first[q + 1]), int(last[q + 1])
        if n < MIN_BARS:
            r["status"] = "short"
            rows.append(r)
            continue
        mins = (t[S:E + 1] % 86400) // 60
        idx = np.flatnonzero((mins >= lo) & (mins <= hi))
        if not len(idx):
            r["status"] = "no_window_bar"
            rows.append(r)
            continue
        p = -1
        for k in idx:
            j = S + int(k)
            if j - S < NPREV_RV:
                continue
            m = float(np.median(v[j - NPREV_RV:j]))
            if not m > 0:
                continue
            if v[j] / m >= g:
                p, r["rv"] = j, float(v[j] / m)
                break
        if p < 0:
            r["status"] = "no_spike"
            rows.append(r)
            continue
        r["p"] = p
        r["colour"] = BL._sign(c[p] - o[p])
        if r["colour"] == 0:
            r["status"] = "no_colour"
        elif q + 1 >= ns:
            r["status"] = "no_next_session"
        else:
            nS, nE = r["nS"], r["nE"]
            nkind, nlo, _nhi = window_of(int((t[nS] % 86400) // 60))
            cutoff = (int(t[nS]) // 86400) * 86400 + WIN_START[nkind] * 60
            k = int(np.searchsorted(t[nS:nE + 1], cutoff, side="left")) - 1          # last bar with open time < cutoff
            if k < 0:
                r["status"] = "no_bar_before_next_window"
            else:
                r["Tx"] = nS + k
        rows.append(r)
    st = pd.DataFrame(rows)
    tp = np.where(st["p"].to_numpy() >= 0, t[np.maximum(st["p"].to_numpy(), 0)], -1)
    st["t_p"] = tp
    st["period"] = np.where(tp >= 0, period_of(tp), 0)
    st["year"] = np.where(tp >= 0, pd.to_datetime(np.maximum(tp, 0), unit="s").year, 0)
    return st


def build_structure_bb(d: BaData) -> dict:
    """{L: (last confirmed swing low per bar, last confirmed swing high per bar)} for L = 5 and 50 [8]: swing at i confirmed when bar i+L has completed, usable at bar j >= i+L+1."""
    out = {}
    for L in sorted(set(STRUCT_L.values())):
        out[L] = (BL._last_confirmed(BL.swing_flags(d.l, L, True), d.l, L + 1), BL._last_confirmed(BL.swing_flags(d.h, L, False), d.h, L + 1))
    return out


# ------------------------------------------------------------------------------------------ the trade loop
@nb.njit(cache=True)
def _trade_bb(o, h, l, c, sp, sl, sh, p, T, side, fill, stop, tgt, trd, use_struct):
    """Bars p+1 .. T [9]. In each bar: the protective level (the stop, or the trailing level once active), then the target, then the structure exit at the close, then the time exit (bar T).
    Trailing: best = best bid high (buy) / lowest ask low (sell) of bars p+1 .. j-1 (the fill before the first bar); active from the first bar with best - d >= fill (buy) / best + d <= fill (sell), for ever after.
    Returns (exit index, exit price, exit code)."""
    has_t = tgt == tgt
    first = True
    best = fill
    active = False
    for j in range(p + 1, T + 1):
        if trd > 0.0 and not active:
            if side > 0:
                if best - trd >= fill:
                    active = True
            else:
                if best + trd <= fill:
                    active = True
        if side > 0:
            prot = best - trd if active else stop
            if l[j] <= prot:
                if o[j] <= prot:
                    return j, o[j], (4 if active else 2)
                return j, prot, (3 if active else 1)
            if has_t and h[j] >= tgt:
                if o[j] >= tgt:
                    return j, o[j], 6
                return j, tgt, 5
        else:
            prot = best + trd if active else stop
            ao = o[j] + sp[j]
            if h[j] + sp[j] >= prot:
                if ao >= prot:
                    return j, ao, (4 if active else 2)
                return j, prot, (3 if active else 1)
            if has_t and l[j] + sp[j] <= tgt:
                if ao <= tgt:
                    return j, ao, 6
                return j, tgt, 5
        if use_struct:
            s = sl[j] if side > 0 else sh[j]
            if s == s:
                if side > 0 and c[j] < s:
                    return j, c[j], 7
                if side < 0 and c[j] > s:
                    return j, c[j] + sp[j], 7
        if j == T:
            if side > 0:
                return j, c[j], 8
            return j, c[j] + sp[j], 8
        if side > 0:
            if first or h[j] > best:
                best = h[j]
        else:
            a = l[j] + sp[j]
            if first or a < best:
                best = a
        first = False
    return -1, np.nan, 0


TRADE_COLS = ["session_date", "q", "period", "year", "t_p", "rv", "colour", "side", "entry_time", "fill", "one_R", "exit_bar_time", "exit_price", "exit_reason", "nights", "hold_h", "gross",
              "net", "R", "pct", "Dres", "spread_cost", "comm_cost", "fin_cost", "D", "stop_level", "target_level", "p", "ix", "reason_code"]


def simulate(d: BaData, st: pd.DataFrame, sx: dict, df: Defn, side_mult: int = 1, sides: Optional[np.ndarray] = None, cost: str = "net") -> pd.DataFrame:
    """Trades of one definition (one row per tradable session). side_mult +1 = colour of P, -1 = the mirror. sides = one +1 / -1 per row of `st` (replaces the colour; the sessions stay those of
    the colour rule). cost 'net': spread, commission, financing; 'zero': none."""
    from research.p3_trend import trend as T
    net = cost == "net"
    sp = d.sp if net else d.zero
    comm = d.comm if net else 0.0
    ok = (st["status"] == "ok").to_numpy()
    L = STRUCT_L.get(df.exit)
    sl, sh = sx[L] if L else (np.zeros(1), np.zeros(1))
    recs = []
    idx_ok = np.flatnonzero(ok)
    for i, row in zip(idx_ok, st.iloc[idx_ok].itertuples(index=False)):
        p, Tx = int(row.p), int(row.Tx)
        side = int(row.colour) * side_mult if sides is None else int(sides[i])
        if side == 0 or Tx <= p:
            continue
        fill = float(d.c[p] + sp[p]) if side > 0 else float(d.c[p])
        one_R = STOP_FRAC * fill
        stop = fill * (1 - STOP_FRAC) if side > 0 else fill * (1 + STOP_FRAC)
        tgt = fill + side * TARGET_K[df.exit] * STOP_FRAC * fill if df.exit in TARGET_K else float("nan")
        trd = TRAIL_K[df.exit] * STOP_FRAC * fill if df.exit in TRAIL_K else 0.0
        ix, px, rc = _trade_bb(d.o, d.h, d.l, d.c, sp, sl, sh, p, Tx, side, fill, stop, tgt, trd, L is not None)
        bid_exit = px if side > 0 else px - sp[ix]
        gross = side * (bid_exit - float(d.c[p]))
        spread_cost = float(sp[p]) if side > 0 else float(sp[ix])
        recs.append({"i": i, "session_date": str(pd.Timestamp(int(d.t[p]), unit="s").date()), "q": int(row.q), "period": int(row.period), "year": int(row.year), "t_p": int(d.t[p]),
                     "rv": float(row.rv), "colour": int(row.colour), "side": side, "entry_time": int(d.t[p]) + 60, "fill": fill, "one_R": one_R, "exit_bar_time": int(d.t[ix]),
                     "exit_price": float(px), "exit_reason": REASON[int(rc)], "reason_code": int(rc), "gross": gross, "spread_cost": spread_cost, "comm_cost": comm,
                     "hold_h": (int(d.t[ix]) - int(d.t[p]) - 60) / 3600.0, "D": float(row.D), "stop_level": stop, "target_level": tgt, "p": p, "ix": int(ix)})
    if not recs:
        return pd.DataFrame(columns=["i"] + TRADE_COLS)
    f = pd.DataFrame(recs)
    ip, ixa = f["p"].to_numpy(np.int64), f["ix"].to_numpy(np.int64)
    f["nights"] = (d.M[ixa] - d.M[ip]).astype(np.int64)
    if net and d.fs is not None:
        f["fin_cost"] = np.asarray(T.financing_price(f["side"].to_numpy(), ip, ixa, f["fill"].to_numpy(), d.M, d.W, d.CP, d.fs)["tab"], float)
    else:
        f["fin_cost"] = 0.0
    f["net"] = f["gross"] - f["spread_cost"] - f["comm_cost"] - f["fin_cost"]
    f["R"] = f["net"] / f["one_R"]
    f["pct"] = f["net"] / f["fill"] * 100.0
    with np.errstate(invalid="ignore", divide="ignore"):
        f["Dres"] = np.where(np.isfinite(f["D"]) & (f["D"] > 0), f["net"] / f["D"], np.nan)
    return f[["i"] + TRADE_COLS]


def simulate_pair(d, st, sx, df, side_mult=1, sides=None) -> pd.DataFrame:
    """net pass with the zero-cost pass beside it (columns *_zero), same sessions."""
    a = simulate(d, st, sx, df, side_mult, sides, "net")
    z = simulate(d, st, sx, df, side_mult, sides, "zero")
    assert len(a) == len(z) and (a["q"].to_numpy() == z["q"].to_numpy()).all()
    for k in ("fill", "one_R", "exit_price", "exit_reason", "gross", "net", "R", "pct", "Dres", "nights", "ix"):
        a[k + "_zero"] = z[k].to_numpy()
    return a


def no_trade_counts(st: pd.DataFrame) -> dict:
    vc = st["status"].value_counts()
    return {k: int(vc.get(k, 0)) for k in ("short", "no_window_bar", "no_spike", "no_colour", "no_next_session", "no_bar_before_next_window", "ok")} | {"sessions": len(st)}


# ------------------------------------------------------------------------------------------ pass rule, counted random comparison
def weekly_t_mean(entry_time, r) -> tuple:
    """(weekly t, mean R) as the earlier sections compute them (weeks Monday to Sunday of the entry, at least 10 weeks, else nan)."""
    from research.p3_search import mining as M
    r = np.asarray(r, float)
    if not len(r):
        return float("nan"), float("nan")
    t, _w, m = M.weekly_t_events(M.week_index(np.asarray(entry_time, np.int64)), r)
    return float(t), float(m)


def period_passes(n: int, mean: float, t: float) -> bool:
    """PLAN section 11 rule of one period [14]: mean R > 0 net of costs, at least 60 trades, weekly t >= 2."""
    return bool(n >= MIN_TRADES and mean > 0 and np.isfinite(t) and t >= MIN_T)


def luck_share(passes: int, sets: int, n_own: int) -> float:
    """share of random sets that pass a period, (passes + 1) / (sets + 2); 0 where the definition's own trades are below 60 [15]."""
    if n_own < MIN_TRADES:
        return 0.0
    return (passes + 1.0) / (sets + 2.0)


def seed_of(variant_id: str) -> int:
    return int(hashlib.sha256(variant_id.encode()).hexdigest()[:8], 16)


def random_sets(trades: pd.DataFrame, variant_id: str, n_sets: int = N_SETS) -> dict:
    """[15] per period: the sessions stay, the sides are a random reordering of the definition's own sides inside the period (same number of buys and sells); the result of each session on its
    random side is read from the two given-side passes (R_altL / R_altS). Returns {period: passes (sets passing the period rule), n, own_pass, seed}."""
    rng = np.random.default_rng(seed_of(variant_id))
    out = {}
    for per in (1, 2, 3):
        h = trades[trades["period"] == per]
        n = len(h)
        if n == 0:
            out[per] = {"n": 0, "passes": 0, "own_pass": False}
            continue
        et = h["entry_time"].to_numpy(np.int64)
        rl, rs = h["R_altL"].to_numpy(float), h["R_altS"].to_numpy(float)
        side = h["side"].to_numpy()
        t0, m0 = weekly_t_mean(et, h["R"])
        passes = 0
        for _ in range(n_sets):
            sd = rng.permutation(side)
            r = np.where(sd > 0, rl, rs)
            t, m = weekly_t_mean(et, r)
            passes += period_passes(n, m, t)
        out[per] = {"n": n, "passes": passes, "own_pass": period_passes(n, m0, t0)}
    return out


def luck_of_definition(rs: dict, must: tuple, n_sets: int = N_SETS) -> float:
    """product over the periods that must pass of the period shares [15]."""
    p = 1.0
    for per in must:
        p *= luck_share(rs[per]["passes"], n_sets, rs[per]["n"])
    return p
