# -*- coding: utf-8 -*-
"""s3ba: entry at the settlement spike by the colour of its candle, held within the session (addendum 20, section 3ba).
Definition file: library/00_phase3_programme_addendum20.md.  Readings: research/p3_settle/readings_3ba.txt (item numbers are quoted as [n]).

What this file does, in plain words:
  * session table: one row per session of the stored 1-minute bars (window, spike candle P, RV, colour, levels, next session);
  * structure arrays: for every 1-minute bar the last swing low / high that was already confirmed when the bar opens (1-minute
    swings and 15-minute swings), so the trade loop only looks a number up;
  * the trade engine for one definition = (G2|G4, SN|SF, X0|X1|X15, Z0|Z1, H1|H2), with a side multiplier (the mirror) and an
    option to hand over the side of every session (random benchmark);
  * benchmark, counts and small helpers shared by ba_part1.py and run_ba.py.
Reused from the earlier sections (not rewritten): common_st.Sym (bars, cost-model spread, commission, financing inputs, D),
trend.financing_price (financing per night), part1lib.moments, au_lib.percentile_row, stats.* (weekly t, survivor rule), mining.week_index.
Bars are bid bars. Prices of an exit on the ask side (sell exits) are bid + the cost-model spread of the bar."""
from __future__ import annotations

import hashlib
import itertools
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple, Optional

import numba as nb
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from research.common import dataloader as _dl
from research.common import m1loader

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
ADDENDUM20 = MT5 / "library" / "00_phase3_programme_addendum20.md"
ADDENDUM20_SHA = "df6a6a6cfebe56003c3a667399e2558d25892e8cd5e875732340c89029a1df36"
READINGS = HERE / "readings_3ba.txt"
FAMILY = "s3ba_spike_candle_colour"

MIN_BARS = 300                      # [1]
BOUNDARY = 1577836800               # 2020-01-01 [1]
NPREV_RV = 60                       # [4]
STOP_FRAC = 0.022                   # 1 R = 2.2 % of the fill [9]
EARLY = (18 * 60 + 44, 18 * 60 + 54)    # window, minute of the day of the bar's open time [2]
LATE = (19 * 60 + 44, 19 * 60 + 54)
LATE_FIRST = (12 * 60 + 30, 13 * 60 + 29)
SW1 = 5                             # 1-minute swing: bars on each side [11]
SW15 = 2                            # 15-minute swing: bars on each side [12]
SEC15 = 900
GS, STOPS, XS, ZS, HS = (2, 4), ("SN", "SF"), ("X0", "X1", "X15"), ("Z0", "Z1"), ("H1", "H2")
XMODE = {"X0": 0, "X1": 1, "X15": 15}
# exit reasons
R_NONE, R_STOP, R_STOPGAP, R_ZONE, R_ZONEGAP, R_STRUCT, R_HORIZON = 0, 1, 2, 3, 4, 5, 6
REASON = {R_STOP: "stop", R_STOPGAP: "stop_gap", R_ZONE: "zone", R_ZONEGAP: "zone_gap", R_STRUCT: "structure", R_HORIZON: "horizon"}
REASON_NAMES = ("stop", "stop_gap", "zone", "zone_gap", "structure", "horizon")


class Defn(NamedTuple):
    g: int
    stop: str
    x: str
    z: str
    h: str


def vid(d: Defn, mirror: bool = False) -> str:
    return "%s-G%d-%s-%s-%s-%s-M1-cocoa" % ("SBAM" if mirror else "SBA", d.g, d.stop, d.x, d.z, d.h)


def counted_definitions() -> list:
    """the 48 counted definitions [17]."""
    return [Defn(g, s, x, z, h) for g, s, x, z, h in itertools.product(GS, STOPS, XS, ZS, HS)]


def cost_model_name() -> str:
    return _dl.COST_MODEL


def sha256_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------ data container
@dataclass
class BaData:
    """Everything the engine needs from the bars: arrays (t = epoch seconds of the bar's open, bid o/h/l/c, tick volume v), the cost-model spread per bar in price
    units, the round-trip commission in price units, the financing inputs (M, W, CP, fs as common_st.Sym builds them) and D per session (index = session number
    from m1loader.sessions; nan where there is none)."""
    t: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    sp: np.ndarray
    comm: float
    fs: Optional[dict]
    M: np.ndarray
    W: np.ndarray
    CP: np.ndarray
    D_q: np.ndarray
    sym: str = "Cocoa"
    meta: dict = field(default_factory=dict)

    @property
    def zero(self):
        return np.zeros(len(self.t))


def from_sym(sd) -> BaData:
    """container from a common_st.Sym (its bars come from m1loader.load_m1_bars(..., period='discovery'))."""
    D_q = sd.tab["D"].to_numpy(float)
    return BaData(t=sd.t, o=sd.o, h=sd.h, l=sd.l, c=sd.c, v=sd.v, sp=sd.sp, comm=float(sd.comm), fs=sd.fs, M=sd.M, W=sd.W, CP=sd.CP, D_q=D_q, sym=sd.sym,
                  meta={"point": sd.point, "df_attrs": getattr(sd, "df_attrs", {})})


# ------------------------------------------------------------------------------------------ session table
def _sign(x) -> int:
    return 0 if (x != x or x == 0) else (1 if x > 0 else -1)


def window_of(first_min: int) -> tuple:
    """(kind, lo, hi) of the window by the minute of the day at which the session's first bar opens [2]."""
    if LATE_FIRST[0] <= first_min <= LATE_FIRST[1]:
        return "late", LATE[0], LATE[1]
    return "early", EARLY[0], EARLY[1]


def build_session_table(d: BaData) -> pd.DataFrame:
    """One row per session (all sizes). status: short (< 300 bars) / no_window_bar / no_colour (close = open) / rv_undefined / ok.
    p = index of the spike bar P (-1 if none), rv, colour (+1 up, -1 down, 0 equal), g2 / g4 = tradable at that spike size.
    Levels known at the entry: prev_hi / prev_lo (session q-1, any size, nan for the first), cur_hi / cur_lo (bars S .. P-1)."""
    t, h, l, o, c, v = d.t, d.h, d.l, d.o, d.c, d.v
    _sid, first, last = m1loader.sessions(t)
    ns = len(first)
    rows = []
    for q in range(ns):
        S, E = int(first[q]), int(last[q])
        n = E - S + 1
        fm = int((t[S] % 86400) // 60)
        kind, lo, hi = window_of(fm)
        r = {"q": q, "S": S, "E": E, "n": n, "first_min": fm, "kind": kind, "status": "ok", "p": -1, "rv": np.nan, "colour": 0, "busiest_min": -1,
             "nS": -1, "nE": -1, "prev_hi": np.nan, "prev_lo": np.nan, "cur_hi": np.nan, "cur_lo": np.nan, "D": float(d.D_q[q]) if q < len(d.D_q) else np.nan}
        if q > 0:
            Sp, Ep = int(first[q - 1]), int(last[q - 1])
            r["prev_hi"], r["prev_lo"] = float(h[Sp:Ep + 1].max()), float(l[Sp:Ep + 1].min())
        if q + 1 < ns:
            r["nS"], r["nE"] = int(first[q + 1]), int(last[q + 1])
        if n < MIN_BARS:
            r["status"] = "short"
            rows.append(r)
            continue
        mins = (t[S:E + 1] % 86400) // 60
        idx = np.flatnonzero((mins >= lo) & (mins <= hi))
        bi = np.flatnonzero((mins >= 18 * 60 + 30) & (mins <= 20 * 60 + 10))         # part 1 (a): the busiest bar of 18:30 .. 20:10 [31]
        if len(bi):
            r["busiest_min"] = int(mins[bi[int(np.argmax(v[S + bi]))]])
        if not len(idx):
            r["status"] = "no_window_bar"
            rows.append(r)
            continue
        p = S + int(idx[int(np.argmax(v[S + idx]))])
        r["p"] = p
        r["colour"] = _sign(c[p] - o[p])
        if p - S >= NPREV_RV:
            m = float(np.median(v[p - NPREV_RV:p]))
            r["rv"] = float(v[p] / m) if m > 0 else np.nan
        if p > S:
            r["cur_hi"], r["cur_lo"] = float(h[S:p].max()), float(l[S:p].min())
        if r["colour"] == 0:
            r["status"] = "no_colour"
        elif not np.isfinite(r["rv"]):
            r["status"] = "rv_undefined"
        rows.append(r)
    st = pd.DataFrame(rows)
    tp = np.where(st["p"].to_numpy() >= 0, t[np.maximum(st["p"].to_numpy(), 0)], -1)
    st["t_p"] = tp
    st["part"] = np.where(tp < BOUNDARY, "A", "B")
    st["year"] = np.where(tp >= 0, pd.to_datetime(np.maximum(tp, 0), unit="s").year, 0)
    st["month"] = np.where(tp >= 0, pd.to_datetime(np.maximum(tp, 0), unit="s").month, 0)
    st["g2"] = (st["status"] == "ok") & (st["rv"] >= 2.0)
    st["g4"] = (st["status"] == "ok") & (st["rv"] >= 4.0)
    return st


# ------------------------------------------------------------------------------------------ swings and 15-minute bars
def swing_flags(x: np.ndarray, w: int, low: bool) -> np.ndarray:
    """True at bar i when x[i] is strictly below (low=True) / above (low=False) the w values before and the w values after it (neighbours in the array)."""
    n = len(x)
    f = np.zeros(n, bool)
    if n < 2 * w + 1:
        return f
    m = sliding_window_view(x, w)
    agg = m.min(axis=1) if low else m.max(axis=1)           # agg[a] = extreme of x[a .. a+w-1]
    i = np.arange(w, n - w)
    before, after = agg[i - w], agg[i + 1]
    f[i] = (x[i] < np.minimum(before, after)) if low else (x[i] > np.maximum(before, after))
    return f


def _last_confirmed(flag: np.ndarray, price: np.ndarray, lag: int) -> np.ndarray:
    """out[k] = price of the greatest flagged i with i + lag <= k (nan if none): a swing at i is usable from index i + lag on."""
    n = len(flag)
    arr = np.full(n, np.nan)
    ii = np.flatnonzero(flag)
    ii = ii[ii + lag < n]
    arr[ii + lag] = price[ii]
    pos = np.where(np.isfinite(arr), np.arange(n), 0)
    pos = np.maximum.accumulate(pos)
    return arr[pos]


@dataclass
class Structure:
    sl1: np.ndarray        # per 1-minute bar j: last swing low confirmed strictly before bar j opens (5 bars each side)
    sh1: np.ndarray
    last15: np.ndarray     # True where bar j is the last stored 1-minute bar of its 15-minute bucket
    sl15: np.ndarray       # per bar j: last 15-minute swing low confirmed before the 15-minute bar of j started (use where last15)
    sh15: np.ndarray


def build_structure(d: BaData) -> Structure:
    t, h, l, c = d.t, d.h, d.l, d.c
    n = len(t)
    sl1 = _last_confirmed(swing_flags(l, SW1, True), l, SW1 + 1)               # swing at i confirmed when bar i+5 is complete: usable at bar j >= i + 6 [11]
    sh1 = _last_confirmed(swing_flags(h, SW1, False), h, SW1 + 1)
    key = t // SEC15
    new = np.concatenate(([True], key[1:] != key[:-1]))
    first = np.flatnonzero(new)
    kof = np.cumsum(new) - 1
    h15 = np.maximum.reduceat(h, first)
    l15 = np.minimum.reduceat(l, first)
    last15 = np.concatenate((key[1:] != key[:-1], [True]))
    # a 15-minute swing at bar i is confirmed when bar i+2 is complete; bar k is judged with swings i <= k-3 [12]
    s15l = _last_confirmed(swing_flags(l15, SW15, True), l15, SW15 + 1)
    s15h = _last_confirmed(swing_flags(h15, SW15, False), h15, SW15 + 1)
    return Structure(sl1=sl1, sh1=sh1, last15=last15, sl15=s15l[kof], sh15=s15h[kof])


# ------------------------------------------------------------------------------------------ the trade loop
@nb.njit(cache=True)
def _trade(o, h, l, c, sp, last15, sl1, sh1, sl15, sh15, p, x, side, fill, stop, zone, xmode):
    """Bars p+1 .. x. In every bar: stop, then zone exit, then the structure exit at the close, then the horizon (bar x) [14].
    Returns (exit index, exit price, reason, largest move against, largest move for) in price units, the moves from the fill over the bars up to and including the exit bar [22]."""
    mae = 0.0
    mfe = 0.0
    has_s = stop == stop
    has_z = zone == zone
    for j in range(p + 1, x + 1):
        if side > 0:
            a = fill - l[j]
            f = h[j] - fill
        else:
            a = h[j] + sp[j] - fill
            f = fill - (l[j] + sp[j])
        if a > mae:
            mae = a
        if f > mfe:
            mfe = f
        if side > 0:
            if has_s and l[j] <= stop:
                if o[j] <= stop:
                    return j, o[j], 2, mae, mfe
                return j, stop, 1, mae, mfe
            if has_z and h[j] >= zone:
                if o[j] >= zone:
                    return j, o[j], 4, mae, mfe
                return j, zone, 3, mae, mfe
        else:
            ao = o[j] + sp[j]
            if has_s and h[j] + sp[j] >= stop:
                if ao >= stop:
                    return j, ao, 2, mae, mfe
                return j, stop, 1, mae, mfe
            if has_z and l[j] + sp[j] <= zone:
                if ao <= zone:
                    return j, ao, 4, mae, mfe
                return j, zone, 3, mae, mfe
        if xmode == 1 or (xmode == 15 and last15[j]):
            if xmode == 1:
                s = sl1[j] if side > 0 else sh1[j]
            else:
                s = sl15[j] if side > 0 else sh15[j]
            if s == s:
                if side > 0 and c[j] < s:
                    return j, c[j], 5, mae, mfe
                if side < 0 and c[j] > s:
                    return j, c[j] + sp[j], 5, mae, mfe
        if j == x:
            if side > 0:
                return j, c[j], 6, mae, mfe
            return j, c[j] + sp[j], 6, mae, mfe
    return -1, np.nan, 0, mae, mfe


def zone_level(side: int, fill: float, row) -> float:
    """Z1 [13]: buy: the lowest of the four levels strictly above the fill; sell: the highest strictly below it; nan if none."""
    lv = [row.prev_hi, row.prev_lo, row.cur_hi, row.cur_lo]
    lv = [x for x in lv if x == x]
    if side > 0:
        a = [x for x in lv if x > fill]
        return min(a) if a else float("nan")
    a = [x for x in lv if x < fill]
    return max(a) if a else float("nan")


def eligible_mask(st: pd.DataFrame, g: int) -> np.ndarray:
    return (st["g2"] if g == 2 else st["g4"]).to_numpy(bool)


def no_trade_counts(st: pd.DataFrame, g: int, h: str) -> dict:
    """how many sessions drop out at each step for spike size g and horizon h (counts only) [15]."""
    valid = st["status"] != "short"
    el = eligible_mask(st, g)
    p = st["p"].to_numpy()
    x = st["E"].to_numpy() if h == "H1" else st["nE"].to_numpy()
    no_next = el & (x < 0)
    no_bar = el & (x >= 0) & (x <= p)
    return {"sessions": len(st), "short_lt300": int((~valid).sum()), "no_window_bar": int((st["status"] == "no_window_bar").sum()), "no_colour": int((st["status"] == "no_colour").sum()),
            "rv_undefined": int((st["status"] == "rv_undefined").sum()), "rv_below_G": int(((st["status"] == "ok") & ~el).sum()), "signal_sessions": int(el.sum()),
            "no_next_session": int(no_next.sum()) if h == "H2" else 0, "no_bar_after_P": int(no_bar.sum()), "trades": int((el & (x > p)).sum())}


# ------------------------------------------------------------------------------------------ the engine for one definition
TRADE_COLS = ["session_date", "q", "part", "year", "t_p", "rv", "colour", "side", "entry_time", "fill", "one_R", "exit_bar_time", "exit_price", "exit_reason", "nights", "gross", "net",
              "R", "pct", "Dres", "spread_cost", "comm_cost", "fin_cost", "mae_pct", "mfe_pct", "D", "stop_level", "zone_level", "gap_R", "gap_gt_1min", "p", "ix", "reason_code"]


def simulate(d: BaData, st: pd.DataFrame, sx: Structure, df: Defn, side_mult: int = 1, sides: Optional[np.ndarray] = None, cost: str = "net") -> pd.DataFrame:
    """Trades of one definition, one row per tradable session.
    side_mult = +1 colour of P, -1 the mirror [16]. sides = array (one value +1 / -1 per row of `st`) that replaces the colour (random benchmark [20]); the sessions
    stay those of the colour rule. cost 'net' = cost-model spread, commission and financing; 'zero' = none of them [7]."""
    from research.p3_trend import trend as T
    net = cost == "net"
    sp = d.sp if net else d.zero
    comm = d.comm if net else 0.0
    el = eligible_mask(st, df.g)
    x_all = st["E"].to_numpy() if df.h == "H1" else st["nE"].to_numpy()
    recs = []
    idx_el = np.flatnonzero(el)
    for i, row in zip(idx_el, st.iloc[idx_el].itertuples(index=False)):
        p, x = int(row.p), int(x_all[i])
        if x < 0 or x <= p:
            continue
        side = int(row.colour) * side_mult if sides is None else int(sides[i])
        if side == 0:
            continue
        fill = float(d.c[p] + sp[p]) if side > 0 else float(d.c[p])
        one_R = STOP_FRAC * fill
        if df.stop == "SF":
            stop = fill * (1 - STOP_FRAC) if side > 0 else fill * (1 + STOP_FRAC)
        else:
            stop = float("nan")
        zone = zone_level(side, fill, row) if df.z == "Z1" else float("nan")
        ix, px, rc, mae, mfe = _trade(d.o, d.h, d.l, d.c, sp, sx.last15, sx.sl1, sx.sh1, sx.sl15, sx.sh15, p, x, side, fill, stop, zone, XMODE[df.x])
        bid_exit = px if side > 0 else px - sp[ix]
        gross = side * (bid_exit - float(d.c[p]))
        spread_cost = float(sp[p]) if side > 0 else float(sp[ix])
        Dq = float(row.D)
        gap = abs(float(d.o[p + 1]) - float(d.c[p])) / one_R if p + 1 < len(d.t) else float("nan")
        gap_flag = bool(d.t[p + 1] - d.t[p] > 60) if p + 1 < len(d.t) else False
        recs.append({"i": i, "session_date": str(pd.Timestamp(int(d.t[p]), unit="s").date()), "q": int(row.q), "part": row.part, "year": int(row.year), "t_p": int(d.t[p]),
                     "rv": float(row.rv), "colour": int(row.colour), "side": side, "entry_time": int(d.t[p]) + 60, "fill": fill, "one_R": one_R, "exit_bar_time": int(d.t[ix]),
                     "exit_price": float(px), "exit_reason": REASON[int(rc)], "reason_code": int(rc), "gross": gross, "spread_cost": spread_cost, "comm_cost": comm, "mae_pct": mae / fill * 100.0,
                     "mfe_pct": mfe / fill * 100.0, "D": Dq, "stop_level": stop, "zone_level": zone, "gap_R": gap, "gap_gt_1min": gap_flag, "p": p, "ix": int(ix)})
    if not recs:
        return pd.DataFrame(columns=["i"] + TRADE_COLS)
    f = pd.DataFrame(recs)
    ip, ixa = f["p"].to_numpy(np.int64), f["ix"].to_numpy(np.int64)
    f["nights"] = (d.M[ixa] - d.M[ip]).astype(np.int64)
    if net and d.fs is not None:
        fp = T.financing_price(f["side"].to_numpy(), ip, ixa, f["fill"].to_numpy(), d.M, d.W, d.CP, d.fs)
        f["fin_cost"] = np.asarray(fp["tab"], float)
    else:
        f["fin_cost"] = 0.0
    f["net"] = f["gross"] - f["spread_cost"] - f["comm_cost"] - f["fin_cost"]
    f["R"] = f["net"] / f["one_R"]
    f["pct"] = f["net"] / f["fill"] * 100.0
    with np.errstate(invalid="ignore", divide="ignore"):
        f["Dres"] = np.where(np.isfinite(f["D"]) & (f["D"] > 0), f["net"] / f["D"], np.nan)
    return f[["i"] + TRADE_COLS]


def simulate_pair(d, st, sx, df, side_mult=1, sides=None) -> pd.DataFrame:
    """net pass with the zero-cost pass beside it (columns *_zero) [21]; rows kept only when both passes have a trade (the same sessions)."""
    a = simulate(d, st, sx, df, side_mult, sides, "net")
    z = simulate(d, st, sx, df, side_mult, sides, "zero")
    assert len(a) == len(z) and (a["q"].to_numpy() == z["q"].to_numpy()).all()
    for k in ("fill", "one_R", "exit_price", "exit_reason", "gross", "net", "R", "pct", "Dres", "nights", "ix"):
        a[k + "_zero"] = z[k].to_numpy()
    return a


# ------------------------------------------------------------------------------------------ random benchmark (the s3au procedure, one instrument)
def alt_columns(colour_pair: pd.DataFrame, mirror_pair: pd.DataFrame) -> pd.DataFrame:
    """the colour trades with the result of the same session on the other side: R_altL = R if traded long, R_altS = R if traded short (net and zero cost)."""
    m = mirror_pair.set_index("q")
    out = colour_pair.copy()
    for suffix in ("", "_zero"):
        rc = out["R" + suffix].to_numpy()
        rm = m["R" + suffix].reindex(out["q"]).to_numpy()
        long_ = out["side"].to_numpy() > 0
        out["R_altL" + suffix] = np.where(long_, rc, rm)
        out["R_altS" + suffix] = np.where(long_, rm, rc)
    return out


def benchmark_one(trades: pd.DataFrame, n_sets: int, seed: int, col: str = "R") -> dict:
    """the same sessions of the definition, each with a random side; 'share' = P(buy) of the definition's own buy share in that part, 'half' = 0.5; result per part: mean and weekly t of
    n_sets sets. Same procedure as au_lib.benchmark_one (one instrument)."""
    from research.p3_search import mining as M
    rng = np.random.default_rng(seed)
    cl, cs = "R_altL" + ("" if col == "R" else "_zero"), "R_altS" + ("" if col == "R" else "_zero")
    plan = []
    for part in ("A", "B"):
        h = trades[trades["part"] == part]
        hv = h[np.isfinite(h[cl]) & np.isfinite(h[cs])]
        if not len(hv):
            continue
        plan.append((part, float((h["side"] > 0).mean()), M.week_index(hv["entry_time"].to_numpy()), hv[cl].to_numpy(), hv[cs].to_numpy()))
    res = {v: {p: {"mean": np.full(n_sets, np.nan), "t": np.full(n_sets, np.nan)} for p in ("A", "B")} for v in ("share", "half")}
    for s in range(n_sets):
        for v in ("share", "half"):
            acc = {"A": ([], []), "B": ([], [])}
            for part, pl, wk, rl, rs in plan:
                u = rng.random(len(wk)) < (pl if v == "share" else 0.5)
                acc[part][0].append(wk)
                acc[part][1].append(np.where(u, rl, rs))
            for p in ("A", "B"):
                if acc[p][0]:
                    t_, w_, m_ = M.weekly_t_events(np.concatenate(acc[p][0]), np.concatenate(acc[p][1]))
                    res[v][p]["mean"][s], res[v][p]["t"][s] = m_, t_
    return res
