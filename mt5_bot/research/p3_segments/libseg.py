# -*- coding: utf-8 -*-
"""Workers of s3ac. Part 1 (descriptive, part A only): raw hold of every segment instance. Part 2 (counted): 16 definitions per cell (segment x side x filter), two passes (real costs, zero cost),
survivor rule of s3c on the real-cost screening result, financing three ways beside it, random benchmark of part-A passers."""
from __future__ import annotations

import time

import numba as nb
import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_location import lib as L1
from research.p3_search import harness as H
from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_segments import segments as SG
from research.p3_setups.sim import core, randbench, stats
from research.p3_setups.sim.pipeline import cell_dir, safe, stats_pf
from research.p3_trend import libz as Z
from research.p3_trend import trend as T
from research.p3_windows import windows as W

STATUS_N = Z.STATUS_N
TZ_KEYS = Z.TZ_KEYS


def prep(row: dict, tf: str = "H1"):
    """Unit, D1 daily arrays, bar-level D and TA state at each bar's open, instances (all under loader rules v5)."""
    st, _ = C.cost_tables()
    u = V.prep_unit(row, tf, st)
    Z.assert_loader_v5(u.frame, "chart series " + row["symbol"])
    d1 = H.load_unit(row["file_name"], "D1")
    Z.assert_loader_v5(d1, "D1 series " + row["symbol"])
    return u, d1


def day_state(u_t, d1):
    dr = T.daily_arrays(d1)
    kd = T.completed_index(u_t, dr["time"])
    D, ta = SG.entry_daily(u_t, dr, kd)
    return dr, D, ta


# ------------------------------------------------------------------------------------------ part 1
def part1_worker(task: dict) -> dict:
    """Raw hold of every eligible instance of one instrument, part A only: the chart bars and the daily bars are cut at the boundary before anything is computed."""
    row, boundary = task["row"], int(task["boundary"])
    try:
        u, d1 = prep(row)
        u = L1.cut_unit(u, boundary)
        d1 = L1.cut_htf(d1, boundary)
        if len(u.t) < 50:
            return {"skip": "no part-A bars: H1 history of %s starts at or after the boundary (%d bars before it)" % (row["symbol"], len(u.t))}
        L1.assert_part_a(u.t, boundary, "chart " + row["symbol"])
        L1.assert_part_a(d1["time"].to_numpy(np.int64), boundary, "daily " + row["symbol"])
        dr, D, ta = day_state(u.t, d1)
        inst = SG.instances(u.t)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped
        return {"error": "%s: %s" % (type(e).__name__, e)}
    parts = []
    skip = []
    for seg in SG.SEGS:
        k = SG.ORDER[seg]
        allk = np.nonzero((inst["label"] == k) & (inst["xbar"] >= 0))[0]
        n_short = int(inst["short"][allk].sum())
        el = SG.eligible(inst, seg)
        j, x = inst["start"][el], inst["xbar"][el]
        good = u.ok[j] & np.isfinite(D[j]) & (D[j] > 0)
        skip.append({"symbol": row["symbol"], "segment": seg, "instances": int(len(allk)), "skipped_few_bars": n_short, "skipped_spread_test": int((~u.ok[j]).sum()),
                     "skipped_no_D": int((~(np.isfinite(D[j]) & (D[j] > 0))).sum()), "kept": int(good.sum()), "usual_bars": float(np.median(inst["nbars"][inst["label"] == k])) if (inst["label"] == k).any() else np.nan})
        j, x = j[good], x[good]
        h = SG.hold_returns(u.o, u.sp, u.comm, j, x, D[j])
        t_e = u.t[j]
        dayn = W.utc_epoch(t_e) // 86400
        parts.append(pd.DataFrame({"symbol": row["symbol"], "segment": seg, "t_entry": t_e, "t_exit": u.t[x], "dow": ((dayn + 3) % 7).astype(np.int8), "year": pd.to_datetime(W.utc_epoch(t_e), unit="s").year,
                                   "ta": ta[j].astype(np.int8), "nbars": inst["nbars"][el][good], **h}))
    return {"frame": pd.concat(parts, ignore_index=True), "skipped": skip, "comm": float(u.comm), "t_last": int(u.t[-1]), "t_first": int(u.t[0])}


# ------------------------------------------------------------------------------------------ part 2, one instrument
def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    defs = task["defs"]
    errors = []
    try:
        u, d1 = prep(row, tf)
        dr, D, ta = day_state(u.t, d1)
        inst = SG.instances(u.t)
        fs = Z.finance_spec(row["symbol"])
        if fs is None:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "no row in symbols_static.tsv: financing not calculated"})
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    n = len(u.t)
    ratios = fs["ratios"] if fs else [0.0] * 7
    M_, W_, CP_ = T.bar_cumulatives(u.t, u.c, ratios)
    zero_i = np.zeros(0, np.int64)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, sp=u.sp, ok=u.ok, Dbar=D, dayidx=zero_i, last_of_day=zero_i, comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    funnel = np.zeros((len(defs), 3 + STATUS_N), np.int64)       # eligible instances, after the filter, (skipped for few bars), then the kernel statuses
    out_passes = {}
    sim_s = 0.0
    for pas in ("net", "zero"):
        sp = u.sp if pas == "net" else np.zeros_like(u.sp)
        comm = u.comm if pas == "net" else 0.0
        cols = {k: [] for k in TZ_KEYS}
        for k, (seg, side, filt) in enumerate(defs):
            kk = SG.ORDER[seg]
            allk = np.nonzero((inst["label"] == kk) & (inst["xbar"] >= 0))[0]
            el = SG.eligible(inst, seg)
            start, xbar = inst["start"][el], inst["xbar"][el]
            funnel[k, 0] = len(el)
            funnel[k, 2] = int(inst["short"][allk].sum())
            if filt == "TA":
                keep = ta[start] * side > 0
                start, xbar = start[keep], xbar[keep]
            funnel[k, 1] = len(start)
            if not len(start):
                continue
            sd_arr = np.full(len(start), side, np.int64)
            t0 = time.perf_counter()
            status, ie, ix, fill, dist, xpx, rs = SG.run_seg(u.o, u.h, u.l, u.c, sp, u.ok, start, xbar, sd_arr, D[start], 1.0)
            sim_s += time.perf_counter() - t0
            if pas == "net":
                funnel[k, 3:] = np.bincount(status, minlength=STATUS_N)
            tk = np.nonzero(status == K.ST_OK)[0]
            if not len(tk):
                continue
            s_ = sd_arr[tk].astype(np.int64)
            ie_, ix_, dist_, fill_ = ie[tk], ix[tk], dist[tk], fill[tk]
            gross = s_ * (xpx[tk] - fill_) / dist_
            fin = T.financing_price(s_, ie_, ix_, fill_, M_, W_, CP_, fs) if fs else {"nights": M_[ix_] - M_[ie_], "wn": np.full(len(tk), np.nan), "tab": np.full(len(tk), np.nan),
                                                                                   "pct": np.full(len(tk), np.nan)}
            cost_sp = np.where(s_ > 0, sp[ie_], sp[xbar[tk]])
            cols["d"].append(np.full(len(tk), k, np.int16))
            cols["side"].append(s_.astype(np.int8))
            cols["i_entry"].append(ie_.astype(np.int32))
            cols["t_entry"].append(u.t[ie_])
            cols["t_exit"].append(u.t[ix_])
            cols["r"].append(gross - comm / dist_)
            cols["r_gross"].append(gross.astype(np.float32))
            cols["stop_a"].append(np.full(len(tk), 1.0, np.float32))
            cols["tgt_a"].append(np.full(len(tk), np.nan, np.float32))
            cols["floor"].append(np.zeros(len(tk), bool))
            cols["reason"].append(rs[tk].astype(np.int8))
            cols["bars"].append((ix_ - ie_ + 1).astype(np.int16))
            cols["etype"].append(np.zeros(len(tk), np.int8))
            cols["nights"].append(fin["nights"].astype(np.int16))
            cols["wn"].append(np.asarray(fin["wn"], np.float32))
            cols["fin_tab"].append((np.asarray(fin["tab"], np.float64) / dist_).astype(np.float32))
            cols["fin_pct"].append((np.asarray(fin["pct"], np.float64) / dist_).astype(np.float32))
            cols["cost_r"].append(((cost_sp + comm) / dist_).astype(np.float32))
            cols["days"].append(((u.t[ix_] - u.t[ie_]) / 86400.0).astype(np.float32))
        out = {kk_: (np.concatenate(v) if v else np.zeros(0)) for kk_, v in cols.items()}
        out["d"] = out["d"].astype(np.int16)
        np.savez(d / ("%s.trades_%s.npz" % (name, pas)), funnel=funnel, **out)
        out_passes[pas] = int(len(out["r"]))
    return {"errors": errors, "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(n), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                     "n_trades_net": out_passes["net"], "n_trades_zero": out_passes["zero"], "sim_seconds": sim_s, "swap_mode": fs["swap_mode"] if fs else -1,
                     "financing_pct_available": bool(fs and np.isfinite(fs["f_long"]))}}


# ------------------------------------------------------------------------------------------ part 2, one cell
def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = Z.CellRawZ(task["raw"], tf, track, group, task["names"], task.get("pas", "net"))
    bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, ext, by_inst, by_year = [], [], [], [], [], []
    syms = task["symbols"]
    for k, dd in enumerate(task["defs"]):
        a = Z.def_arrays_z(allt, k)
        vid = SG.variant_id(dd, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": dd[0], "filter": "%s-%s" % ("L" if dd[1] > 0 else "S", dd[2]), "exit": "SEG", "variant_id": vid, "d": k,
                "segment": dd[0], "side_def": "long" if dd[1] > 0 else "short", "trend_filter": dd[2], "counted": True}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "instances_eligible": int(f[0]), "instances_after_filter": int(f[1]), "instances_skipped_few_bars": int(f[2]),
                            **{"n_" + nm: int(f[3 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
        ext += Z._ext_rows(a, bnd, head)
        part = np.where(a["t_entry"] < bnd, "A", "B")
        yr = pd.to_datetime(a["t_entry"], unit="s").year if len(rr) else np.zeros(0, int)
        df = pd.DataFrame({"inst": a["inst"], "part": part, "year": yr, "side": a["side"], "r": a["r"].astype(float), "fp": a["fin_pct"].astype(float), "ft": a["fin_tab"].astype(float),
                           "cost_r": a["cost_r"].astype(float), "reason": a["reason"]})
        if len(df):
            g = df.groupby(["inst", "part"]).agg(n=("r", "size"), mean_r=("r", "mean"), sum_r=("r", "sum"), mean_cost_r=("cost_r", "mean")).reset_index()
            g["symbol"] = [syms[i] for i in g["inst"]]
            by_inst.append(g.assign(**head).drop(columns=["inst"]))
            df["r_fin_pct"] = df["r"] - df["fp"]
            df["r_fin_tab"] = df["r"] - df["ft"]
            gy = df.groupby(["part", "year"]).agg(n=("r", "size"), mean_r=("r", "mean"), mean_r_fin_table=("r_fin_tab", "mean"), mean_r_fin_pct=("r_fin_pct", "mean")).reset_index()
            by_year.append(gy.assign(**head))
    cat = lambda x: pd.concat(x, ignore_index=True) if x else pd.DataFrame()      # noqa: E731
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "ext": ext, "by_inst": cat(by_inst), "by_year": cat(by_year),
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]), "boundary_epoch": int(bnd), "boundary_rule": how,
                     "share_bars_before_fixed_date": share, "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


# ------------------------------------------------------------------------------------------ random benchmark
@nb.njit(cache=True)
def _bench_seg_inst(o, h, l, c, sp, ok, Dbar, bar_week, bar_part, poolA, poolB, Ls, nlA, nsA, nlB, nsB, comm, n_sets, over, seed, SA, NA, SB, NB):
    """Random entries at any eligible bar of the instrument, the stop 1 D, the holding length drawn from the lengths (in bars) of the instrument's real segment instances."""
    np.random.seed(seed)
    n = len(o)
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
        Dm = np.empty(m)
        xb = np.empty(m, np.int64)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            side[q] = 1 if np.random.random() < pl else -1
            Dm[q] = Dbar[j]
            xb[q] = j + Ls[np.random.randint(0, len(Ls))]
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        dist = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        reason = np.zeros(m, np.int8)
        SG._core_seg(o, h, l, c, sp, ok, cand, xb, side, Dm, 1.0, status, i_ent, i_exit, fill_px, dist, exit_px, reason)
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


def run_benchmark_seg(units: list, real: list, lens: list, boundary: int, n_sets: int, seed_key, over: int = randbench.OVERSAMPLE) -> dict:
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    Wn = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, Wn)), np.zeros((n_sets, Wn))
    NA, NB = np.zeros((n_sets, Wn), np.int32), np.zeros((n_sets, Wn), np.int32)
    for ii, (u, rl, Ls) in enumerate(zip(units, real, lens)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0 or len(Ls) == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        n = len(t)
        j = np.arange(1, n - 1)
        good = u["ok"][j] & np.isfinite(u["Dbar"][j]) & (u["Dbar"][j] > 0) & (j + int(Ls.max()) < n)
        j = j[good]
        pA = j[t[j] < boundary].astype(np.int64)
        pB = j[t[j] >= boundary].astype(np.int64)
        bar_week = np.ascontiguousarray(M.week_index(t) - w0, np.int64)
        bar_part = np.ascontiguousarray((t >= boundary).astype(np.int64))
        seed = int((int(seed_key[0]) * 1000003 + int(seed_key[1]) * 10007 + ii * 101 + randbench.SEED) % (2 ** 31 - 1))
        w = lambda x, dt: core.writable(x, dt)      # noqa: E731
        _bench_seg_inst(w(u["o"], np.float64), w(u["h"], np.float64), w(u["l"], np.float64), w(u["c"], np.float64), w(u["sp"], np.float64), w(u["ok"], np.bool_),
                        w(u["Dbar"], np.float64), bar_week, bar_part, pA, pB, w(np.asarray(Ls, np.int64), np.int64), int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]),
                        float(u["comm"]), int(n_sets), int(over), seed, SA, NA, SB, NB)
    out = {}
    for p, S, N in (("A", SA, NA), ("B", SB, NB)):
        tot = N.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S, N)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out


def bench_worker(task: dict) -> dict:
    cr = Z.CellRawZ(task["raw"], task["tf"], task["track"], task["group"], task["names"], "net")
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    inst_cache = [SG.instances(u["t"]) for u in units]
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        seg = p["segment"]
        a = Z.def_arrays_z(allt, k)
        real, lens = [], []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd_ = a["side"][m]
            real.append({"nlA": int(((sd_ > 0) & tA).sum()), "nsA": int(((sd_ < 0) & tA).sum()), "nlB": int(((sd_ > 0) & ~tA).sum()), "nsB": int(((sd_ < 0) & ~tA).sum())})
            ins = inst_cache[ii]
            el = SG.eligible(ins, seg)
            lens.append((ins["xbar"][el] - ins["start"][el]).astype(np.int64))
        rb = run_benchmark_seg(units, real, lens, bnd, task["n_sets"], (task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
