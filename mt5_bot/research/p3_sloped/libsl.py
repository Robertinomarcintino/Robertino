# -*- coding: utf-8 -*-
"""Workers of s3ae. Part 1 (descriptive, part A only, not counted): structures, endings, measured move against the control, line touches. Part 2 (counted): 40 definitions per cell, two passes (real
costs, zero cost), survivor rule of s3c on the real-cost screening result, random benchmark of part-A passers."""
from __future__ import annotations

import time

import numba as nb
import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_location import lib as L1
from research.p3_search import mining as M
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.sim import core, randbench, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir, safe, stats_pf
from research.p3_sloped import sloped as SL
from research.p3_trend import libz as Z
from research.p3_trend import trend as T

STATUS_N = len(core.STATUS_NAMES)
EXTRA = ("nights", "cost_r", "days", "smax", "a_abs")
KEYS = TRADE_KEYS + EXTRA
DEFS = SL.definitions()
_core_sl = SL._core_sl


def prep(row: dict, tf: str):
    st, _ = C.cost_tables()
    u = V.prep_unit(row, tf, st)
    Z.assert_loader_v5(u.frame, "chart series " + row["symbol"])
    return u


def structures(u):
    A = T.atr14(u.h, u.l, u.c)
    return A, SL.detect(u.h, u.l, u.c, A)


# ------------------------------------------------------------------------------------------ part 1
def part1_worker(task: dict) -> dict:
    row, tf, boundary = task["row"], task["tf"], int(task["boundary"])
    try:
        u = prep(row, tf)
        u = L1.cut_unit(u, boundary)
        if len(u.t) < 200:
            return {"skip": "no part-A bars: %s %s has %d bars before the boundary" % (tf, row["symbol"], len(u.t))}
        L1.assert_part_a(u.t, boundary, "chart " + row["symbol"])
        A, st = structures(u)
        n = len(u.t)
        h, l, c = (np.ascontiguousarray(x, np.float64) for x in (u.h, u.l, u.c))
        years = (int(u.t[-1]) - int(u.t[0])) / (365.25 * 86400)
        ns = len(st["k0"])
        ev = {d: SL.control_events(h, l, c, A, d, 0.25) for d in (1, -1)}
        ev0 = {d: SL.control_events(h, l, c, A, d, 0.0) for d in (1, -1)}
        srows, trows = [], []
        for s in range(ns):
            k0, S, a, rs = int(st["k0"][s]), int(st["S"][s]), st["A"][s], int(st["reason"][s])
            row_ = {"symbol": row["symbol"], "tf": tf, "group": task["group"], "class": SL.CLASSES[int(st["cls"][s]) - 1], "t_conf": int(u.t[k0]), "year": int(pd.Timestamp(int(u.t[k0]), unit="s").year),
                    "S": S, "A": a, "u": st["u"][s], "l": st["l"][s], "r": st["r"][s], "W1_A": st["W1"][s] / a, "end_reason": SL.END_NAMES[rs], "bars_live": (int(st["end"][s]) - k0) if rs else n - 1 - k0,
                    "mm": "", "mm_A": np.nan, "ctrl_lit": np.nan, "ctrl_alt": np.nan, "n_ctrl": 0}
            if rs in (1, 2):
                e = int(st["end"][s])
                d = 1 if rs == 1 else -1
                Ue, Le = SL.line_vals(st, s, e)
                line0 = st["U0"][s] if d > 0 else st["L0"][s]
                slope = st["su"][s] if d > 0 else st["sl"][s]
                tgt = (Ue + st["W1"][s]) if d > 0 else (Le - st["W1"][s])
                code = SL.scan_break(h, l, c, e, d, k0, line0, slope, tgt, S)
                row_["mm"] = {1: "reached", 2: "back_inside", 3: "time", 4: "unresolved"}[code]
                m_a = st["W1"][s] / a
                row_["mm_A"] = m_a
                if code != 4:
                    b_, exc, cb, av = ev[d]
                    row_["ctrl_lit"], row_["n_ctrl"] = SL.control_share(exc, cb, av, m_a, S)
                    b0, exc0, cb0, av0 = ev0[d]
                    row_["ctrl_alt"], _ = SL.control_share(exc0, cb0, av0, m_a, S)
            # touches
            bars, side, nboth = SL.touches(h, l, c, st, s, n)
            prev = {1: -2, -1: -2}
            nt = {1: 0, -1: 0}
            for b, d in zip(bars, side):
                first = prev[int(d)] != b - 1
                prev[int(d)] = int(b)
                if not first:
                    continue
                rm, ro, fl, rv = SL.scan_touch(h, l, c, int(b), int(d), k0, st["U0"][s], st["su"][s], st["L0"][s], st["sl"][s], a, S)
                trows.append({"symbol": row["symbol"], "tf": tf, "group": task["group"], "class": row_["class"], "side": int(d), "reach_mid": bool(rm), "reach_opp": bool(ro), "failed": bool(fl), "resolved": bool(rv)})
                nt[int(d)] += 1
            row_["n_touch_lower"], row_["n_touch_upper"], row_["n_both"] = nt[1], nt[-1], nboth
            srows.append(row_)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped
        return {"error": "%s: %s" % (type(e).__name__, e)}
    return {"structs": pd.DataFrame(srows), "touch": pd.DataFrame(trows), "years": years, "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_bars": n}


# ------------------------------------------------------------------------------------------ part 2, one instrument
def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    bnd = int(task["boundary"])
    try:
        u = prep(row, tf)
        A, st = structures(u)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    n = len(u.t)
    M_ = np.asarray(u.t, np.int64) // 86400
    zero_i = np.zeros(0, np.int64)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, sp=u.sp, ok=u.ok, Dbar=A, dayidx=zero_i, last_of_day=zero_i, comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    cls_idx = {c: i + 1 for i, c in enumerate(SL.CLASSES)}
    sigs = {dd: SL.build_signals(u.h, u.l, u.c, st, cls_idx[dd[0]], dd[1]) for dd in DEFS}
    funnel = np.zeros((len(DEFS), 1 + STATUS_N), np.int64)
    out_passes, sim_s = {}, 0.0
    for pas in ("net", "zero"):
        sp = u.sp if pas == "net" else np.zeros_like(u.sp)
        comm = u.comm if pas == "net" else 0.0
        cols = {k: [] for k in KEYS}
        for k, dd in enumerate(DEFS):
            sg = sigs[dd]
            funnel[k, 0] = len(sg["i"])
            if not len(sg["i"]):
                continue
            t0 = time.perf_counter()
            r = SL.run_sl(u.o, u.h, u.l, u.c, sp, u.ok, sg)
            sim_s += time.perf_counter() - t0
            if pas == "net":
                funnel[k, 1:] = np.bincount(r["status"], minlength=STATUS_N)
            tk = np.nonzero(r["status"] == K.ST_OK)[0]
            if not len(tk):
                continue
            s_ = sg["side"][tk]
            ie, ix, dist, fill, a_ = r["i_ent"][tk], r["i_exit"][tk], r["dist"][tk], r["fill"][tk], sg["A"][tk]
            gross = s_ * (r["exit_px"][tk] - fill) / dist
            cost_sp = np.where(s_ > 0, sp[ie], sp[ix])
            cols["d"].append(np.full(len(tk), k, np.int16))
            cols["side"].append(s_.astype(np.int8))
            cols["i_entry"].append(ie.astype(np.int32))
            cols["t_entry"].append(u.t[ie])
            cols["t_exit"].append(u.t[ix])
            cols["r"].append(gross - comm / dist)
            cols["r_gross"].append(gross.astype(np.float32))
            cols["stop_a"].append((dist / a_).astype(np.float32))
            cols["tgt_a"].append((np.abs(r["tgt_px"][tk] - fill) / a_).astype(np.float32))
            cols["floor"].append(r["floored"][tk])
            cols["reason"].append(r["reason"][tk].astype(np.int8))
            cols["bars"].append((ix - ie + 1).astype(np.int16))
            cols["etype"].append(sg["etype"][tk].astype(np.int8))
            cols["nights"].append((M_[ix] - M_[ie]).astype(np.int16))
            cols["cost_r"].append(((cost_sp + comm) / dist).astype(np.float32))
            cols["days"].append(((u.t[ix] - u.t[ie]) / 86400.0).astype(np.float32))
            cols["smax"].append(sg["maxb"][tk].astype(np.int16))
            cols["a_abs"].append(a_.astype(np.float64))
        out = {kk: (np.concatenate(v) if v else np.zeros(0)) for kk, v in cols.items()}
        out["d"] = out["d"].astype(np.int16)
        np.savez(d / ("%s.trades_%s.npz" % (name, pas)), funnel=funnel, **out)
        out_passes[pas] = int(len(out["r"]))
    # structure endings by class, part (by confirmation time) and reason
    srows = []
    part = np.where(u.t[st["k0"]] < bnd, "A", "B") if len(st["k0"]) else np.array([])
    for ci, cn in enumerate(SL.CLASSES):
        for p in ("A", "B"):
            m = (st["cls"] == ci + 1) & (part == p)
            for rc, rn in SL.END_NAMES.items():
                srows.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "class": cn, "part": p, "end_reason": rn, "n": int((m & (st["reason"] == rc)).sum())})
    return {"errors": [], "name": name, "ends": srows,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(n), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                     "n_structures": int(len(st["k0"])), "n_trades_net": out_passes["net"], "n_trades_zero": out_passes["zero"], "sim_seconds": sim_s}}


class CellRaw:
    def __init__(self, raw, tf, track, group, names, pas="net"):
        self.dir = cell_dir(raw, tf, track, group)
        self.names = list(names)
        self.pas = pas

    def times(self) -> list:
        out = []
        for nm in self.names:
            with np.load(self.dir / (nm + ".unit.npz")) as z:
                out.append(z["t"])
        return out

    def units(self) -> list:
        out = []
        for nm in self.names:
            with np.load(self.dir / (nm + ".unit.npz")) as z:
                out.append({k: z[k] for k in ("t", "o", "h", "l", "c", "sp", "ok", "Dbar")} | {"comm": float(z["comm"])})
        return out

    def trades_all(self) -> dict:
        parts = {k: [] for k in KEYS + ("inst",)}
        funnel = 0
        for ii, nm in enumerate(self.names):
            with np.load(self.dir / ("%s.trades_%s.npz" % (nm, self.pas))) as z:
                for k in KEYS:
                    parts[k].append(z[k])
                parts["inst"].append(np.full(len(z["d"]), ii, np.int32))
                funnel = funnel + z["funnel"]
        out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}
        order = np.argsort(out["d"], kind="stable")
        out = {k: v[order] for k, v in out.items()}
        out["funnel"] = funnel
        return out


def def_arrays(allt: dict, k: int) -> dict:
    lo, hi = np.searchsorted(allt["d"], [k, k + 1])
    return {key: allt[key][lo:hi] for key in KEYS + ("inst",) if key != "d"}


def _mean(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if len(x) else np.nan


def ext_rows(a: dict, bnd: int, head: dict) -> list:
    rows = []
    pm, sm = stats.part_masks(a["t_entry"], bnd), stats.side_masks(a["side"])
    for p in stats.PARTS:
        for s in stats.SIDES:
            m = pm[p] & sm[s]
            rows.append({**head, "part": p, "side": s, "n": int(m.sum()), "mean_r": _mean(a["r"][m]), "mean_cost_R": _mean(a["cost_r"][m]), "mean_days_held": _mean(a["days"][m]), "mean_bars": _mean(a["bars"][m]),
                         "share_open_at_rollover": float((a["nights"][m] > 0).mean()) if m.any() else np.nan, "share_stopped": float(np.isin(a["reason"][m], (core.RS_STOP, core.RS_GAP)).mean()) if m.any() else np.nan,
                         "share_target": float((a["reason"][m] == core.RS_TARGET).mean()) if m.any() else np.nan, "share_time": float((a["reason"][m] == core.RS_TIME).mean()) if m.any() else np.nan})
    return rows


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"], task.get("pas", "net"))
    bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, ext, by_inst, by_year = [], [], [], [], [], []
    syms = task["symbols"]
    for k, dd in enumerate(DEFS):
        a = def_arrays(allt, k)
        vid = SL.variant_id(dd, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": dd[0], "filter": dd[1], "exit": "SLP", "variant_id": vid, "d": k, "class": dd[0], "trade": dd[1], "counted": True}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals": int(f[0]), **{"n_" + nm: int(f[1 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
        ext += ext_rows(a, bnd, head)
        if len(rr):
            part = np.where(a["t_entry"] < bnd, "A", "B")
            df = pd.DataFrame({"inst": a["inst"], "part": part, "year": pd.to_datetime(a["t_entry"], unit="s").year, "r": a["r"].astype(float)})
            g = df.groupby(["inst", "part"]).agg(n=("r", "size"), mean_r=("r", "mean"), sum_r=("r", "sum")).reset_index()
            g["symbol"] = [syms[i] for i in g["inst"]]
            by_inst.append(g.assign(**head).drop(columns=["inst"]))
            gy = df.groupby(["part", "year"]).agg(n=("r", "size"), mean_r=("r", "mean")).reset_index()
            by_year.append(gy.assign(**head))
    cat = lambda x: pd.concat(x, ignore_index=True) if x else pd.DataFrame()      # noqa: E731
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "ext": ext, "by_inst": cat(by_inst), "by_year": cat(by_year),
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]), "boundary_epoch": int(bnd), "boundary_rule": how,
                     "share_bars_before_fixed_date": share, "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


# ------------------------------------------------------------------------------------------ random benchmark
@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, Abar, bar_week, bar_part, poolA, poolB, trip, nlA, nsA, nlB, nsB, comm, n_sets, over, seed, SA, NA, SB, NB):
    """Random market entries at any eligible bar; side with the real long share; stop distance (A), target distance (A) and maximum bars drawn jointly from the definition's realised trades."""
    np.random.seed(seed)
    nA = nlA + nsA
    nB = nlB + nsB
    plA = nlA / nA if nA > 0 else 0.5
    plB = nlB / nB if nB > 0 else 0.5
    nt = trip.shape[0]
    for s in range(n_sets):
        mA = 0
        mB = 0
        if nA > 0 and len(poolA) > 0:
            mA = min(len(poolA), over * nA)
        if nB > 0 and len(poolB) > 0:
            mB = min(len(poolB), over * nB)
        if mA + mB == 0 or nt == 0:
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
        spr = np.empty(m)
        ntg = np.empty(m)
        mb = np.empty(m, np.int64)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            d = 1 if np.random.random() < pl else -1
            side[q] = d
            sig[q] = j - 1
            Am[q] = Abar[j - 1]
            t_ = trip[np.random.randint(0, nt)]
            spr[q] = o[j] - d * t_[0] * Am[q]
            ntg[q] = o[j] + d * t_[1] * Am[q]
            mb[q] = int(t_[2])
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        stop0 = np.full(m, np.nan)
        dist = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        reason = np.zeros(m, np.int8)
        fl = np.zeros(m, np.bool_)
        tg = np.full(m, np.nan)
        et = np.zeros(m, np.int64)
        ex = np.zeros(m, np.int64)
        tm = np.ones(m, np.int64)
        _core_sl(o, h, l, c, sp, ok, sig, side, et, ntg, spr, ex, ntg, tm, Am, mb, 0.5, 4.0, status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, fl, tg)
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
        for part in range(2):
            acc = accA if part == 0 else accB
            cn = ca if part == 0 else cb
            tgt_n = nA if part == 0 else nB
            take = min(cn, tgt_n)
            for q in range(take):
                r_ = q + np.random.randint(0, cn - q)
                tmp = acc[q]
                acc[q] = acc[r_]
                acc[r_] = tmp
                k = acc[q]
                rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
                w = bar_week[i_ent[k]]
                if part == 0:
                    SA[s, w] += rr
                    NA[s, w] += 1
                else:
                    SB[s, w] += rr
                    NB[s, w] += 1


def run_benchmark(units: list, real: list, trips: list, boundary: int, n_sets: int, seed_key, over: int = randbench.OVERSAMPLE) -> dict:
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    Wn = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, Wn)), np.zeros((n_sets, Wn))
    NA, NB = np.zeros((n_sets, Wn), np.int32), np.zeros((n_sets, Wn), np.int32)
    for ii, (u, rl, tr) in enumerate(zip(units, real, trips)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0 or len(tr) == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        n = len(t)
        j = np.arange(2, n - 1)
        good = u["ok"][j] & np.isfinite(u["Dbar"][j - 1]) & (u["Dbar"][j - 1] > 0)
        j = j[good]
        pA = j[t[j] < boundary].astype(np.int64)
        pB = j[t[j] >= boundary].astype(np.int64)
        bar_week = np.ascontiguousarray(M.week_index(t) - w0, np.int64)
        bar_part = np.ascontiguousarray((t >= boundary).astype(np.int64))
        seed = int((int(seed_key[0]) * 1000003 + int(seed_key[1]) * 10007 + ii * 101 + randbench.SEED) % (2 ** 31 - 1))
        w = lambda x, dt: core.writable(x, dt)      # noqa: E731
        _bench_inst(w(u["o"], np.float64), w(u["h"], np.float64), w(u["l"], np.float64), w(u["c"], np.float64), w(u["sp"], np.float64), w(u["ok"], np.bool_), w(u["Dbar"], np.float64),
                    bar_week, bar_part, pA, pB, np.ascontiguousarray(tr, np.float64), int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), float(u["comm"]), int(n_sets), int(over), seed, SA, NA, SB, NB)
    out = {}
    for p, S_, N_ in (("A", SA, NA), ("B", SB, NB)):
        tot = N_.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S_.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S_, N_)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out


def bench_worker(task: dict) -> dict:
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"], "net")
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        a = def_arrays(allt, p["def_id"])
        real, trips = [], []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd_ = a["side"][m]
            real.append({"nlA": int(((sd_ > 0) & tA).sum()), "nsA": int(((sd_ < 0) & tA).sum()), "nlB": int(((sd_ > 0) & ~tA).sum()), "nsB": int(((sd_ < 0) & ~tA).sum())})
        trip = np.c_[a["stop_a"].astype(float), a["tgt_a"].astype(float), a["smax"].astype(float)]
        trips = [trip] * len(units)           # drawn from all instruments, parts and sides of the definition in the cell, as stage 3
        rb = run_benchmark(units, real, trips, bnd, task["n_sets"], (task["cell_id"], p["def_id"]))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
