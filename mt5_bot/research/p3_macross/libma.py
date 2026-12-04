# -*- coding: utf-8 -*-
"""Workers of section 3ar: phase 1 per instrument (signals of 72 length set x variation, 216 definitions, real costs and zero cost, compact trades under raw/),
phase 2 per cell and chunk of definitions (statistics, financing three ways, holding, years), phase 3 random benchmark and always-long comparison.
Trades are stored as one .npy per column and instrument (memory-mappable, sorted by definition); a cell is read definition by definition."""
from __future__ import annotations

import re
import time
from pathlib import Path

import numba as nb
import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_search import mining as M
from research.p3_setups.sim import randbench, stats
from research.p3_setups.sim.pipeline import stats_pf
from research.p3_trend import libz as Z
from research.p3_trend import trend as T

from . import common_ma as CM
from . import ma

COLS_NET = ("side", "ie", "ix", "r", "reason", "held", "nights", "wn", "ft", "fp", "cost")
COLS_ZERO = ("side", "ie", "ix", "r", "reason", "held")
DTYPES = {"side": np.int8, "ie": np.int32, "ix": np.int32, "r": np.float64, "reason": np.int8, "held": np.int16, "nights": np.int16, "wn": np.float32, "ft": np.float32,
          "fp": np.float32, "cost": np.float32}
NST = 10


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", s)


def cell_dir(raw, tf, track, group) -> Path:
    return Path(raw) / tf / ("%s__%s" % (track, group))


# ------------------------------------------------------------------------------------------ one instrument
def prep(task: dict):
    """(unit, up, dn): the unit as the common loader and cost tables give it (D-034, D-035, D-046) and the higher-timeframe trend arrays."""
    tf, row = task["tf"], task["row"]
    st, _ = C.cost_tables()
    if tf == "M15":
        from research.p3_m15 import common as M15
        u = M15.prep_unit_m15(row, st)
        CM.assert_frame(u.frame, "chart series " + row["symbol"])
        h1 = M15.load_h1(row["file_name"])
        CM.assert_frame(h1, "H1 series " + row["symbol"])
        up, dn = M15.h1_trend_arrays(h1, u.t)
    else:
        from research.p3_search2 import conv as V
        u = V.prep_unit(row, tf, st)
        CM.assert_frame(u.frame, "chart series " + row["symbol"])
        up, dn = ma.htf_trend(u.frame, ma.STEP[tf])
    return u, up, dn


def fin_index(ix, reason, t, step):
    """Index at which the nights of a trade are counted: the open time of the exit bar, except a time exit at a close, which is counted at the open of the next bar when that bar follows
    without a break (the close of bar x is the open of bar x + 1)."""
    n = len(t)
    nx = np.minimum(ix + 1, n - 1)
    contiguous = (ix + 1 <= n - 1) & ((t[nx] - t[ix]) == step)
    return np.where((reason == ma.R_TIME) & contiguous, ix + 1, ix)


def inst_worker(task: dict) -> dict:
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    cdir = cell_dir(task["raw"], tf, track, group)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    passes = task.get("passes", ("net", "zero"))
    d074 = int(task.get("d074", 0))
    didx = list(task["didx"])
    alld = ma.definitions()
    try:
        u, up, dn = prep(task)
        fs = Z.finance_spec(row["symbol"])
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    errors = []
    if fs is None:
        errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "no row in symbols_static.tsv: financing not calculated"})
    step = ma.STEP[tf]
    n = len(u.t)
    (cdir / "units").mkdir(parents=True, exist_ok=True)
    np.savez(cdir / "units" / (name + ".npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, sp=u.sp, ok=u.ok, A=u.A, comm=np.float64(u.comm))
    brk = ma.break_flags(u.t, step)
    ratios = fs["ratios"] if fs else [0.0] * 7
    M_, W_, CP_ = T.bar_cumulatives(u.t, u.c, ratios)
    bank_l = ma.ema_bank(u.c)
    bank_s = ma.mirror_bank(bank_l)
    sets = {s[0]: s for s in ma.LENGTH_SETS}
    want = {}
    for pos, k in enumerate(didx):
        s, v, e = alld[k]
        want.setdefault((s, v), []).append((pos, k, e))
    out = {p: {c: [] for c in (COLS_NET if p == "net" else COLS_ZERO)} for p in passes}
    dcol = {p: [] for p in passes}
    funnel = np.zeros((len(didx), 2 + NST), np.int64)
    sim_s = 0.0
    for (sname, var), items in want.items():
        _, kind, lens = sets[sname]
        F, S, S3 = ma.set_arrays(kind, lens, u.c, bank_l)
        st = ma.state_sign(F, S)
        sg = ma.build_signals(var, kind, lens, u.o, u.h, u.l, u.c, bank_l, bank_s, up, dn)
        si, sd = sg["i"], sg["side"]
        A_ = u.A[si] if len(si) else np.zeros(0)
        for pos, k, ex in items:
            funnel[pos, 0] = len(si)
            if not len(si):
                continue
            for pas in passes:
                sp = u.sp if pas == "net" else np.zeros_like(u.sp)
                comm = u.comm if pas == "net" else 0.0
                t0 = time.perf_counter()
                res = ma.run(u.o, u.h, u.l, u.c, sp, u.ok, st, brk, si, sd, A_, ma.MAX_BARS[ex], ma.EXIT_MODE[ex], d074)
                sim_s += time.perf_counter() - t0
                if pas == "net":
                    funnel[pos, 1] = len(si)
                    funnel[pos, 2:] = np.bincount(res["status"], minlength=NST)
                tk = np.nonzero(res["status"] == 0)[0]
                if not len(tk):
                    continue
                s_ = sd[tk].astype(np.int64)
                ie_, ix_, dist_, fill_ = res["i_ent"][tk], res["i_exit"][tk], res["dist"][tk], res["fill"][tk]
                gross = s_ * (res["exit_px"][tk] - fill_) / dist_
                col = out[pas]
                dcol[pas].append(np.full(len(tk), pos, np.int16))
                col["side"].append(s_.astype(np.int8))
                col["ie"].append(ie_.astype(np.int32))
                col["ix"].append(ix_.astype(np.int32))
                col["r"].append(gross - comm / dist_)
                col["reason"].append(res["reason"][tk].astype(np.int8))
                col["held"].append(np.maximum(res["held"][tk], 1).astype(np.int16))
                if pas == "net":
                    rs = res["reason"][tk]
                    fx = fin_index(ix_, rs, u.t, step)
                    if fs:
                        fin = T.financing_price(s_, ie_, fx, fill_, M_, W_, CP_, fs)
                    else:
                        fin = {"nights": M_[fx] - M_[ie_], "wn": np.full(len(tk), np.nan), "tab": np.full(len(tk), np.nan), "pct": np.full(len(tk), np.nan)}
                    col["nights"].append(np.asarray(fin["nights"]).astype(np.int16))
                    col["wn"].append(np.asarray(fin["wn"], np.float32))
                    col["ft"].append((np.asarray(fin["tab"], np.float64) / dist_).astype(np.float32))
                    col["fp"].append((np.asarray(fin["pct"], np.float64) / dist_).astype(np.float32))
                    col["cost"].append(((u.sp[ie_] + u.comm) / dist_).astype(np.float32))
    counts = {}
    for pas in passes:
        pd_ = cdir / pas / name
        pd_.mkdir(parents=True, exist_ok=True)
        cols = COLS_NET if pas == "net" else COLS_ZERO
        d = np.concatenate(dcol[pas]) if dcol[pas] else np.zeros(0, np.int16)
        # signals were run per (set, variation) group, so rows are grouped by definition position, not sorted: sort stably by position
        order = np.argsort(d, kind="stable")
        for c_ in cols:
            v = np.concatenate(out[pas][c_]) if out[pas][c_] else np.zeros(0, DTYPES[c_])
            np.save(pd_ / (c_ + ".npy"), np.ascontiguousarray(v[order], dtype=DTYPES[c_]))
        np.save(pd_ / "off.npy", np.searchsorted(d[order], np.arange(len(didx) + 1)).astype(np.int64))
        np.save(pd_ / "didx.npy", np.asarray(didx, np.int64))
        counts[pas] = int(len(d))
        out[pas] = None
    return {"errors": errors, "name": name, "funnel": funnel,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(n), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                     "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm), "n_trades_net": counts.get("net", 0), "n_trades_zero": counts.get("zero", 0),
                     "swap_mode": fs["swap_mode"] if fs else -1, "financing_pct_available": bool(fs and np.isfinite(fs["f_long"])), "sim_seconds": sim_s}}


# ------------------------------------------------------------------------------------------ reading a cell
class CellRaw:
    """Trades of one cell and pass, read definition by definition from the memory-mapped column files."""

    def __init__(self, raw, tf, track, group, names, pas="net"):
        self.dir = cell_dir(raw, tf, track, group)
        self.names = list(names)
        self.pas = pas
        self.tf = tf
        self.cols = COLS_NET if pas == "net" else COLS_ZERO
        self._u, self._m, self._off, self._pos = {}, {}, {}, {}

    def unit(self, ii) -> dict:
        if ii not in self._u:
            with np.load(self.dir / "units" / (self.names[ii] + ".npz")) as z:
                self._u[ii] = {k: z[k] for k in ("t", "o", "h", "l", "c", "sp", "ok", "A")} | {"comm": float(z["comm"])}
        return self._u[ii]

    def times(self) -> list:
        return [self.unit(i)["t"] for i in range(len(self.names))]

    def _open(self, ii):
        if ii not in self._m:
            d = self.dir / self.pas / self.names[ii]
            self._m[ii] = {c: np.load(d / (c + ".npy"), mmap_mode="r") for c in self.cols}
            self._off[ii] = np.load(d / "off.npy")
            dd = np.load(d / "didx.npy")
            self._pos[ii] = {int(k): p for p, k in enumerate(dd)}
        return self._m[ii]

    def def_arrays(self, k: int) -> dict:
        """Arrays of definition k (global index) over all instruments of the cell: the columns, inst, t_entry, t_exit, stop_a, floor."""
        parts = {c: [] for c in self.cols}
        parts["inst"] = []
        parts["t_entry"] = []
        parts["t_exit"] = []
        parts["t_exit_moment"] = []
        parts["entry_break"] = []
        parts["exit_break"] = []
        for ii in range(len(self.names)):
            m = self._open(ii)
            pos = self._pos[ii].get(k)
            if pos is None:
                continue
            lo, hi = self._off[ii][pos], self._off[ii][pos + 1]
            if hi <= lo:
                continue
            u = self.unit(ii)
            ie = np.asarray(m["ie"][lo:hi]).astype(np.int64)
            ix = np.asarray(m["ix"][lo:hi]).astype(np.int64)
            for c in self.cols:
                parts[c].append(np.asarray(m[c][lo:hi]))
            parts["inst"].append(np.full(hi - lo, ii, np.int32))
            t = u["t"]
            parts["t_entry"].append(t[ie])
            parts["t_exit"].append(t[ix])
            rs = np.asarray(m["reason"][lo:hi])
            parts["t_exit_moment"].append(t[ix] + np.where(rs == ma.R_TIME, ma.STEP[self.tf], 0))
            ba, bb = ma.break_flags(t, ma.STEP[self.tf])
            parts["entry_break"].append(ba[ie])
            parts["exit_break"].append(bb[ix] & (rs == ma.R_TIME))
        out = {c: (np.concatenate(v) if v else np.zeros(0, DTYPES.get(c, np.int64))) for c, v in parts.items()}
        n = len(out["r"])
        out["stop_a"] = np.full(n, ma.STOP_A)
        out["floor"] = np.zeros(n, bool)
        return out


# ------------------------------------------------------------------------------------------ phase 2: statistics
def _mean(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if len(x) else np.nan


def ext_rows(a: dict, bnd: int, head: dict) -> list:
    """Financing three ways, nights, holding time, cost per trade in R, exit reasons, shares at a break: per part (A, B, all) x side x subset (all trades, trades held at least one night)."""
    rows = []
    pm, sm = stats.part_masks(a["t_entry"], bnd), stats.side_masks(a["side"])
    nights = a["nights"].astype(np.int64)
    days = (a["t_exit_moment"] - a["t_entry"]) / 86400.0
    for p in stats.PARTS:
        for s in stats.SIDES:
            for sub in ("all", "overnight"):
                m = pm[p] & sm[s]
                if sub == "overnight":
                    m = m & (nights >= 1)
                r = a["r"][m].astype(float)
                ft, fp = a["ft"][m].astype(float), a["fp"][m].astype(float)
                rs = a["reason"][m]
                row = {**head, "part": p, "side": s, "subset": sub, "n": int(m.sum()), "mean_r_nofin": _mean(r), "mean_r_fin_table": _mean(r - ft), "mean_r_fin_pct": _mean(r - fp),
                       "n_fin_table_ok": int(np.isfinite(ft).sum()), "n_fin_pct_ok": int(np.isfinite(fp).sum()), "mean_fin_table_R": _mean(ft), "mean_fin_pct_R": _mean(fp),
                       "mean_nights": _mean(nights[m]), "mean_weighted_nights": _mean(a["wn"][m]), "mean_days_held": _mean(days[m]),
                       "median_days_held": float(np.median(days[m])) if m.any() else np.nan, "mean_bars_held": _mean(a["held"][m]),
                       "median_bars_held": float(np.median(a["held"][m])) if m.any() else np.nan, "mean_cost_R": _mean(a["cost"][m]),
                       "share_held_overnight": float((nights[m] >= 1).mean()) if m.any() else np.nan}
                for nm, code in (("stop", ma.R_STOP), ("gap", ma.R_GAP), ("target", ma.R_TARGET), ("time", ma.R_TIME), ("trail", ma.R_TRAIL), ("opposite_cross", ma.R_XC)):
                    row["share_" + nm] = float((rs == code).mean()) if m.any() else np.nan
                if sub == "all":
                    row["share_entry_first_bar_after_break"] = float(a["entry_break"][m].mean()) if m.any() else np.nan
                    row["share_time_exit_last_bar_before_break"] = float(a["exit_break"][m].mean()) if m.any() else np.nan
                rows.append(row)
    return rows


def year_rows(a: dict, a0: dict, head: dict) -> list:
    """Per entry year and side: n, sum of R after costs, at zero cost, and the financed versions (net pass only)."""
    rows = []
    for tag, x in (("net", a), ("zero", a0)):
        if not len(x["r"]):
            continue
        yr = pd.to_datetime(x["t_entry"], unit="s").year
        df = pd.DataFrame({"year": yr, "side": x["side"].astype(int), "r": x["r"].astype(float)})
        if tag == "net":
            df["rft"] = df["r"] - x["ft"].astype(float)
            df["rfp"] = df["r"] - x["fp"].astype(float)
        g = df.groupby(["year", "side"])
        agg = {"n": ("r", "size"), "sum_r": ("r", "sum")}
        if tag == "net":
            agg |= {"sum_r_fin_table": ("rft", "sum"), "sum_r_fin_pct": ("rfp", "sum")}
        t = g.agg(**agg).reset_index()
        t["pass"] = tag
        for k_, v_ in head.items():
            t[k_] = v_
        rows.append(t)
    return rows


def cell_stats_worker(task: dict) -> dict:
    """Statistics of a chunk of definitions of one cell: rows (A / B / all x long / short / both) for the net and the zero-cost pass, ext rows, year rows, instrument rows."""
    tf, track, group = task["tf"], task["track"], task["group"]
    crn = CellRaw(task["raw"], tf, track, group, task["names"], "net")
    crz = CellRaw(task["raw"], tf, track, group, task["names"], "zero") if task.get("zero", True) else None
    bnd = int(task["boundary"])
    alld = ma.definitions()
    cell = "%s:%s" % (track, group)
    rows, rows0, ext, years, byinst, reg = [], [], [], [], [], []
    suffix = task.get("suffix", "")
    for k in task["defs"]:
        s, v, e = alld[k]
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": s, "filter": v, "exit": e, "variant_id": ma.variant_id(alld[k], tf, track, group) + suffix, "d": k,
                "length_kind": task["kinds"][s]}
        a = crn.def_arrays(k)
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        if crz is not None:
            a0 = crz.def_arrays(k)
            for r in stats.definition_rows(a0, bnd):
                rows0.append({**head, **r})
        else:
            a0 = None
        if task.get("ext", True):
            ext += ext_rows(a, bnd, head)
            if a0 is not None:
                years += year_rows(a, a0, head)
        if task.get("by_instrument") and len(a["r"]):
            for tag, x in (("net", a), ("zero", a0)):
                if x is None or not len(x["r"]):
                    continue
                df = pd.DataFrame({"inst": x["inst"], "part": np.where(x["t_entry"] < bnd, "A", "B"), "side": x["side"].astype(int), "r": x["r"].astype(float)})
                g = df.groupby(["inst", "part", "side"]).agg(n=("r", "size"), sum_r=("r", "sum")).reset_index()
                g["symbol"] = [task["symbols"][i] for i in g["inst"]]
                g["pass"] = tag
                for k_, v_ in head.items():
                    g[k_] = v_
                byinst.append(g.drop(columns=["inst"]))
    cat = lambda x: pd.concat(x, ignore_index=True) if x else pd.DataFrame()      # noqa: E731
    return {"rows": rows, "rows0": rows0, "ext": ext, "years": cat(years), "byinst": cat(byinst), "reg": reg}


# ------------------------------------------------------------------------------------------ phase 3: random benchmark
@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, A, st, ba, bb, bar_week, bar_part, poolA, poolB, nlA, nsA, nlB, nsB, hpool, mode, maxb, comm, n_sets, over, seed, SA, NA, SB, NB):
    np.random.seed(seed)
    nA = nlA + nsA
    nB = nlB + nsB
    plA = nlA / nA if nA > 0 else 0.5
    plB = nlB / nB if nB > 0 else 0.5
    for s in range(n_sets):
        mA = 0
        mB = 0
        if nA > 0 and len(poolA) > 0:
            mA = min(len(poolA), over * nA)
        if nB > 0 and len(poolB) > 0:
            mB = min(len(poolB), over * nB)
        if mA + mB == 0:
            continue
        cand = np.empty(mA + mB, np.int64)
        for q in range(mA):
            cand[q] = poolA[np.random.randint(0, len(poolA))]
        for q in range(mB):
            cand[mA + q] = poolB[np.random.randint(0, len(poolB))]
        cand = np.unique(cand)
        m = len(cand)
        side = np.empty(m, np.int64)
        sig = np.empty(m, np.int64)
        Am = np.empty(m)
        mb = np.empty(m, np.int64)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            side[q] = 1 if np.random.random() < pl else -1
            sig[q] = j - 1
            Am[q] = A[j - 1]
            if mode == 3:
                mb[q] = hpool[np.random.randint(0, len(hpool))]
            else:
                mb[q] = maxb
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        dist = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        reason = np.zeros(m, np.int8)
        ma._core(o, h, l, c, sp, ok, st, ba, bb, sig, side, Am, mb, mode, 0, status, i_ent, i_exit, fill_px, dist, exit_px, reason)
        accA = np.empty(m, np.int64)
        accB = np.empty(m, np.int64)
        ca = 0
        cb = 0
        for q in range(m):
            if status[q] == 0:
                if bar_part[i_ent[q]] == 0:
                    accA[ca] = q
                    ca += 1
                else:
                    accB[cb] = q
                    cb += 1
        takeA = min(ca, nA)
        for q in range(takeA):
            r_ = q + np.random.randint(0, ca - q)
            tmp = accA[q]
            accA[q] = accA[r_]
            accA[r_] = tmp
            k = accA[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
            w = bar_week[i_ent[k]]
            SA[s, w] += rr
            NA[s, w] += 1
        takeB = min(cb, nB)
        for q in range(takeB):
            r_ = q + np.random.randint(0, cb - q)
            tmp = accB[q]
            accB[q] = accB[r_]
            accB[r_] = tmp
            k = accB[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
            w = bar_week[i_ent[k]]
            SB[s, w] += rr
            NB[s, w] += 1


def run_benchmark(units: list, real: list, boundary: int, exit_: str, hpool: np.ndarray, n_sets: int, seed_key, over: int = randbench.OVERSAMPLE) -> dict:
    """Random entries with the definition's own side mix and counts per instrument and part, stop 2 A of the bar before the entry bar, the same exit; for XC the holding time (bars) is
    drawn with replacement from the definition's own trades and the exit is the time exit after that many bars (stop kept), for E1 and XT the exit itself."""
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    W = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, W)), np.zeros((n_sets, W))
    NA, NB = np.zeros((n_sets, W), np.int32), np.zeros((n_sets, W), np.int32)
    mode = ma.EXIT_MODE["XH"] if exit_ == "XC" else ma.EXIT_MODE[exit_]
    maxb = ma.MAX_BARS[exit_]
    hp = np.ascontiguousarray(hpool if len(hpool) else np.ones(1), np.int64)
    for ii, (u, rl) in enumerate(zip(units, real)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        n = len(t)
        j = np.arange(1, n - 1)
        good = u["ok"][j] & np.isfinite(u["A"][j - 1]) & (u["A"][j - 1] > 0)
        j = j[good]
        pA = j[t[j] < boundary].astype(np.int64)
        pB = j[t[j] >= boundary].astype(np.int64)
        bar_week = np.ascontiguousarray(M.week_index(t) - w0, np.int64)
        bar_part = np.ascontiguousarray((t >= boundary).astype(np.int64))
        seed = int((int(seed_key[0]) * 1000003 + int(seed_key[1]) * 10007 + ii * 101 + randbench.SEED) % (2 ** 31 - 1))
        z = np.zeros(n, np.bool_)
        _bench_inst(_w(u["o"], np.float64), _w(u["h"], np.float64), _w(u["l"], np.float64), _w(u["c"], np.float64), _w(u["sp"], np.float64), _w(u["ok"], np.bool_),
                    _w(u["A"], np.float64), np.zeros(n, np.int8), z, z, bar_week, bar_part, pA, pB, int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), hp, int(mode),
                    int(maxb), float(u["comm"]), int(n_sets), int(over), seed, SA, NA, SB, NB)
    out = {}
    for p, S, N in (("A", SA, NA), ("B", SB, NB)):
        tot = N.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S, N)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out


def _w(x, dt):
    return np.ascontiguousarray(x, dtype=dt)


def _real_counts(a: dict, n_inst: int, bnd: int, long_only: bool) -> list:
    real = []
    for ii in range(n_inst):
        m = a["inst"] == ii
        tA = a["t_entry"][m] < bnd
        sd = a["side"][m]
        real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": 0 if long_only else int(((sd < 0) & tA).sum()),
                     "nlB": int(((sd > 0) & ~tA).sum()), "nsB": 0 if long_only else int(((sd < 0) & ~tA).sum())})
    return real


def bench_worker(task: dict) -> dict:
    """Random benchmark (side mix of the definition) and, when ``long_only``, the always-long comparison (the definition's long trades against random long entries)."""
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"], "net")
    units = [cr.unit(i) for i in range(len(task["names"]))]
    bnd = int(task["boundary"])
    alld = ma.definitions()
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = cr.def_arrays(k)
        long_only = bool(task.get("long_only"))
        e = alld[k][2]
        real = _real_counts(a, len(units), bnd, long_only)
        if long_only:
            ml = a["side"] > 0
            a_l = {kk: (vv[ml] if isinstance(vv, np.ndarray) and len(vv) == len(ml) else vv) for kk, vv in a.items()}
            hp = a_l["held"].astype(np.int64)
            tA = a_l["t_entry"] < bnd
            obs = {}
            for part, mk in (("A", tA), ("B", ~tA)):
                b = stats.block(a_l["r"][mk], a_l["t_entry"][mk], a_l["inst"][mk], a_l["stop_a"][mk], a_l["floor"][mk])
                obs["mean_" + part], obs["t_" + part], obs["n_long_" + part] = b["mean_r"], b["t_weekly"], b["n"]
        else:
            hp = a["held"].astype(np.int64)
            obs = p["obs"]
        rb = run_benchmark(units, real, bnd, e, hp, task["n_sets"], (task["cell_id"], k))
        row = randbench.percentile_row({kk: obs[kk] for kk in ("mean_A", "t_A", "mean_B", "t_B")}, rb)
        row["variant_id"] = p["variant_id"]
        row["d"] = k
        row["seed"] = int(randbench.SEED)
        if long_only:
            row["n_long_A"], row["n_long_B"] = obs["n_long_A"], obs["n_long_B"]
            row["obs_long_mean_A"], row["obs_long_t_A"], row["obs_long_mean_B"], row["obs_long_t_B"] = obs["mean_A"], obs["t_A"], obs["mean_B"], obs["t_B"]
        rows.append(row)
    return {"rows": rows}


# ------------------------------------------------------------------------------------------ part 0
def part0_worker(task: dict) -> dict:
    """Description (part A, not counted), per instrument, length set and calendar month (the part A boundary is a month start): bars with fast above / below slow, the mean next-bar
    move in A (close of the next bar minus close, and open to close of the next bar, both divided by A of the bar) at zero cost, crosses, and the cost of one round trip in R (2 A)."""
    tf, row = task["tf"], task["row"]
    try:
        u, up, dn = prep(task)
    except Exception as e:                                          # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}
    t = u.t
    n = len(t)
    ym = (pd.to_datetime(t, unit="s").year.to_numpy() - 1970) * 12 + pd.to_datetime(t, unit="s").month.to_numpy() - 1
    bank = ma.ema_bank(u.c)
    c, o, A = u.c, u.o, u.A
    nxt_cc = np.full(n, np.nan)
    nxt_oc = np.full(n, np.nan)
    nxt_cc[:-1] = (c[1:] - c[:-1]) / A[:-1]
    nxt_oc[:-1] = (c[1:] - o[1:]) / A[:-1]
    cost = np.full(n, np.nan)
    cost[:-1] = np.where(u.ok[1:], (u.sp[1:] + u.comm) / (ma.STOP_A * A[:-1]), np.nan)
    rows = []
    for sname, kind, lens in ma.LENGTH_SETS:
        F, S, S3 = ma.set_arrays(kind, lens, c, bank)
        valid = np.isfinite(F) & np.isfinite(S) & np.isfinite(A) & (A > 0)
        st = ma.state_sign(F, S)
        up_x = ma.cross_up(F, S, S3)                       # V1 up crosses
        dn_x = ma.cross_up(-F, -S, None if S3 is None else -S3)
        base = valid & np.isfinite(nxt_cc)
        for y in np.unique(ym[valid]):
            my = ym == y
            row_ = {"symbol": row["symbol"], "set": sname, "ym": int(y), "n_valid": int((valid & my).sum()), "n_up_cross": int((up_x & my & valid).sum()),
                    "n_down_cross": int((dn_x & my & valid).sum())}
            for tag, sm in (("above", st > 0), ("below", st < 0)):
                m = base & my & sm
                row_["n_" + tag] = int(m.sum())
                row_["sum_cc_" + tag] = float(nxt_cc[m].sum())
                row_["sum_oc_" + tag] = float(nxt_oc[m].sum())
            mc = base & my & np.isfinite(cost)
            row_["n_cost"] = int(mc.sum())
            row_["sum_cost_R"] = float(cost[mc].sum())
            rows.append(row_)
    return {"rows": rows, "t_first": int(t[0]), "t_last": int(t[-1]), "n_bars": int(n), "t": t.copy()}
