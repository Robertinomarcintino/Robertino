# -*- coding: utf-8 -*-
"""Workers of addendum 3 (s3af London sweep, s3ag gold overnight, s3ah index cash open): instrument worker (all definitions of the section, two passes: real costs and zero cost), cell statistics
(stage-3 statistics, survivor rule), random benchmark of part-A passers. Counted definitions only; descriptive extras are returned beside them."""
from __future__ import annotations

import time

import numba as nb
import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_search import harness as H
from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_segments import segments as SG
from research.p3_sessions import sessions as SS
from research.p3_setups.sim import core, randbench, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir, safe, stats_pf
from research.p3_trend import libz as Z
from research.p3_trend import trend as T
from research.p3_windows import windows as W

STATUS_N = len(core.STATUS_NAMES)
EXTRA = ("nights", "cost_r", "days", "a_abs", "fillp", "xpx", "comm_px")
KEYS = TRADE_KEYS + EXTRA
_core_ses = SS._core_ses


# ------------------------------------------------------------------------------------------ definitions of the sections
def defs_af() -> list:
    """(setup, filter, exit): 9 real, 9 phantom, 2 time controls = 20 counted definitions per cell."""
    d = [("SWEEP", f, e) for f in SS.FILTERS for e in SS.EXITS]
    d += [("PHANTOM", f, e) for f in SS.FILTERS for e in SS.EXITS]
    d += [("TIME", "WITH", "2R"), ("TIME", "AGAINST", "2R")]
    return d


def defs_ah() -> list:
    return [(n.split("-")[0] + "-" + n.split("-")[1], f, n.split("-", 2)[2] if n.count("-") >= 2 else "HALF") for n, f in SS.IB_DEFS]


def defs_ag() -> list:
    return [("GOLD-NIGHT", "MON-THU", "OPEN"), ("GOLD-NIGHT", "SUN-THU", "OPEN")]


PREFIX = {"af": "LSW", "ah": "IBO", "ag": "GOV", "am": "OCS"}
DEFS_EXTRA = {}          # sections registered by other modules (addendum 4): sec -> callable returning the definition list
RULES_EXTRA = {}


def variant_id(sec, d, tf, track, group) -> str:
    return "%s-%s-%s-%s-%s-%s:%s" % (PREFIX[sec], d[0], d[1], d[2], tf, track, group)


def defs_of(sec) -> list:
    if sec in DEFS_EXTRA:
        return DEFS_EXTRA[sec]()
    return {"af": defs_af, "ah": defs_ah, "ag": defs_ag}[sec]()


def rules_text(sec, d) -> str:
    if sec in RULES_EXTRA:
        return RULES_EXTRA[sec](d)
    base = "addendum 3 | cost model cm-mt5-0.1 | D-046, D-034, D-035, loader rules v5 | one position per instrument and definition | kernel floor 0.5 A and skip 4 A (s3ag: none, stop is 3 D)"
    if sec == "af":
        return ("S3af | %s | filter %s | exit %s | Asian range 00:00-06:45 UTC (>=20 of 28 bars, W>=2A); London window 07:00-09:45 UTC; sweep = first bar closing back inside after trading beyond the edge; "
                "first signal of the day; stop E+-0.25 A; OPP / MID / 2R; open positions closed at the open of the 20:00 UTC bar; phantom edge 0.5 W outward; TIME: 08:00 UTC bar, stop 0.5 W, 2R | %s" % (d[0], d[1], d[2], base))
    if sec == "ah":
        return ("S3ah | %s | filter %s | first four M15 bars of the cash session (NY 09:30-16:00 / Frankfurt 09:00-17:30), c = close of the fourth bar, UP above the middle; NARROW below 0.58 x mean IBW of 20 previous "
                "sessions | HALF: market at the next open, target IBH (IBL), stop IBL (IBH); BREAK: stop order at IBH+1 point (IBL-1) valid until two hours before the close, stop IBM, 2R or none; OTHER: control on the other side | "
                "closed at the open of the last M15 bar | %s" % (d[0], d[1], base))
    return ("S3ag | %s | buy at the open of the first H1 bar at or after 18:00 New York, sell at the open of the first H1 bar at or after 03:00 New York next day | stop 3 D below the entry | %s" % (d[1], base))


# ------------------------------------------------------------------------------------------ prep
def times_worker(task: dict) -> dict:
    u = H.load_unit(task["row"]["file_name"], task["tf"])
    return {"t": u["time"].to_numpy(np.int64)}


def prep_m15(row: dict):
    st, _ = C.cost_tables()
    from research.p3_m15 import common as M15
    u = M15.prep_unit_m15(row, st)
    Z.assert_loader_v5(u.frame, "M15 series " + row["symbol"])
    return u, st


def daily_state(u_t, row: dict):
    d1 = H.load_unit(row["file_name"], "D1")
    Z.assert_loader_v5(d1, "D1 series " + row["symbol"])
    dr = T.daily_arrays(d1)
    kd = T.completed_index(u_t, dr["time"])
    return SG.entry_daily(u_t, dr, kd)


def prep_af(row: dict, defs=None) -> dict:
    u, st = prep_m15(row)
    A = T.atr14(u.h, u.l, u.c)
    D, ta = daily_state(u.t, row)
    real = SS.sweep_signals(u.t, u.o, u.h, u.l, u.c, A, ta, False)
    ph = SS.sweep_signals(u.t, u.o, u.h, u.l, u.c, A, ta, True)
    sigs = []
    for setup, f, e in defs_af():
        if setup == "SWEEP":
            sigs.append(SS.sweep_defs(real, f, e))
        elif setup == "PHANTOM":
            sigs.append(SS.sweep_defs(ph, f, e))
        else:
            sigs.append(SS.time_defs(u.t, u.o, u.h, u.l, u.c, A, ta, f == "WITH"))
    ex = {}
    for nm, b in (("real", real), ("phantom", ph)):
        n_sig = len(b["i"])
        ex[nm + "_signals"] = n_sig
        ex[nm + "_days_range"] = b["counts"]["days_with_range"]
        ex[nm + "_days_range_ok"] = b["counts"]["days_range_ok"]
        ex[nm + "_days_signal"] = b["counts"]["days_signal"]
        ex[nm + "_both_same_bar"] = b["counts"]["days_both_same_bar"]
        ex[nm + "_next_bar_gap"] = b["counts"]["next_bar_gap"]
        if n_sig:
            ex[nm + "_with_trend"] = int((b["side"] * b["state"] < 0).sum())       # sold after an upper sweep in a down state / bought after a lower sweep in an up state
            ex[nm + "_against_trend"] = int((b["side"] * b["state"] > 0).sum())
            ex[nm + "_no_state"] = int((b["state"] == 0).sum())
            rm = ro = 0
            for q in range(n_sig):
                d = int(b["side"][q])
                stop = b["E"][q] + 0.25 * b["A"][q] if d < 0 else b["E"][q] - 0.25 * b["A"][q]
                mid = 0.5 * (b["AH"][q] + b["AL"][q])
                opp = b["AL"][q] if d < 0 else b["AH"][q]
                a, bb = SS.reach_levels(u.o, u.h, u.l, u.c, u.sp, int(b["i"][q]), d, stop, mid, opp, int(b["xbar"][q]))
                rm += int(a)
                ro += int(bb)
            ex[nm + "_reach_mid"] = rm
            ex[nm + "_reach_opp"] = ro
    return {"u": u, "A": A, "sigs": sigs, "extras": ex, "floor": core.FLOOR_A, "skip": core.SKIP_A}


def prep_ah(row: dict, defs=None) -> dict:
    u, st = prep_m15(row)
    A = T.atr14(u.h, u.l, u.c)
    tz = row["tz"]
    ses = SS.ib_sessions(u.t, u.h, u.l, u.c, tz)
    point = float(st.points[row["symbol"]])
    sigs = [SS.ib_defs(ses, A, point, tz, n, f) for n, f in SS.IB_DEFS]
    fb = SS.ib_first_break(u.h, u.l, ses)
    fb["symbol"] = row["symbol"]
    fb["tz"] = tz
    ex = {"sessions": int(len(ses["day"])), "point": point}
    return {"u": u, "A": A, "sigs": sigs, "extras": ex, "fb": fb, "floor": core.FLOOR_A, "skip": core.SKIP_A}


def prep_ag(row: dict, defs=None) -> dict:
    st, _ = C.cost_tables()
    u = V.prep_unit(row, "H1", st)
    Z.assert_loader_v5(u.frame, "H1 series " + row["symbol"])
    D, ta = daily_state(u.t, row)
    ent = SS.overnight_entries(u.t)
    sigs = [SS.overnight_defs(u.o, ent, D, n) for n in ("MON-THU", "SUN-THU")]
    return {"u": u, "A": D, "sigs": sigs, "extras": {"entries": int(len(ent["j"]))}, "floor": 0.0, "skip": 1e18}


PREP = {"af": prep_af, "ah": prep_ah, "ag": prep_ag}


# ------------------------------------------------------------------------------------------ one instrument
def inst_worker(task: dict) -> dict:
    core.warmup()
    sec, tf, track, group, row = task["sec"], task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    defs = task.get("defs") or defs_of(sec)
    try:
        P = PREP[sec](row, defs)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    u = P["u"]
    n = len(u.t)
    M_ = np.asarray(u.t, np.int64) // 86400
    zero_i = np.zeros(0, np.int64)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, sp=u.sp, ok=u.ok, Dbar=P["A"], dayidx=zero_i, last_of_day=zero_i, comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    funnel = np.zeros((len(defs), 1 + STATUS_N), np.int64)
    n_pass, sim_s = {}, 0.0
    for pas in ("net", "zero"):
        sp = u.sp if pas == "net" else np.zeros_like(u.sp)
        comm = u.comm if pas == "net" else 0.0
        cols = {k: [] for k in KEYS}
        for k, sg in enumerate(P["sigs"]):
            funnel[k, 0] = len(sg["i"])
            if not len(sg["i"]):
                continue
            t0 = time.perf_counter()
            r = SS.run_ses(u.o, u.h, u.l, u.c, sp, u.ok, sg, P["floor"], P["skip"])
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
            cols["a_abs"].append(a_.astype(np.float64))
            cols["fillp"].append(fill.astype(np.float64))
            cols["xpx"].append(r["exit_px"][tk].astype(np.float64))
            cols["comm_px"].append(np.full(len(tk), comm))
        out = {kk: (np.concatenate(v) if v else np.zeros(0)) for kk, v in cols.items()}
        out["d"] = out["d"].astype(np.int16)
        np.savez(d / ("%s.trades_%s.npz" % (name, pas)), funnel=funnel, **out)
        n_pass[pas] = int(len(out["r"]))
    res = {"errors": [], "name": name, "extras": {"symbol": row["symbol"], **P["extras"]},
           "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(n), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                    "n_trades_net": n_pass["net"], "n_trades_zero": n_pass["zero"], "sim_seconds": sim_s, "tz": row.get("tz", "")}}
    if "fb" in P:
        res["fb"] = P["fb"]
    return res


# ------------------------------------------------------------------------------------------ raw access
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
                         "share_target": float((a["reason"][m] == core.RS_TARGET).mean()) if m.any() else np.nan, "share_time": float((a["reason"][m] == core.RS_TIME).mean()) if m.any() else np.nan,
                         "mean_net_bp": _mean(a["side"][m] * (a["xpx"][m] - a["fillp"][m]) / a["fillp"][m] * 1e4 - a["comm_px"][m] / a["fillp"][m] * 1e4)})
    return rows


def cell_stats_worker(task: dict) -> dict:
    sec, tf, track, group = task["sec"], task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"], task.get("pas", "net"))
    if task.get("boundary"):
        bnd, share, how = int(task["boundary"]), np.nan, task.get("boundary_rule", "given")
    else:
        bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, ext, by_inst, by_year = [], [], [], [], [], []
    syms = task["symbols"]
    defs = task.get("defs") or defs_of(sec)
    for k, dd in enumerate(defs):
        a = def_arrays(allt, k)
        vid = variant_id(sec, dd, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": dd[0], "filter": dd[1], "exit": dd[2], "variant_id": vid, "d": k, "counted": True}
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


def trades_frame(raw, tf, track, group, names, symbols, sec, pas="net") -> pd.DataFrame:
    """All trades of a cell as a frame (for the descriptive tables of s3ag): definition, symbol, entry / exit time, side, r, basis points gross and net."""
    cr = CellRaw(raw, tf, track, group, names, pas)
    a = cr.trades_all()
    d = pd.DataFrame({"d": a["d"], "symbol": [symbols[i] for i in a["inst"]], "t_entry": a["t_entry"], "t_exit": a["t_exit"], "side": a["side"], "r": a["r"], "nights": a["nights"],
                      "fill": a["fillp"], "xpx": a["xpx"], "comm_px": a["comm_px"], "cost_r": a["cost_r"]})
    d["bp_net"] = d["side"] * (d["xpx"] - d["fill"]) / d["fill"] * 1e4 - d["comm_px"] / d["fill"] * 1e4
    return d


# ------------------------------------------------------------------------------------------ random benchmark
@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, Abar, bar_week, bar_part, poolA, poolB, trip, nlA, nsA, nlB, nsB, comm, floor_a, skip_a, n_sets, over, seed, SA, NA, SB, NB):
    """Random market entries at any eligible bar; side with the real long share; stop distance (A), target distance (A, none if not finite) and holding length (bars, closed at the close of the last
    bar) drawn jointly from the definition's realised trades; the same kernel."""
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
        tv = np.empty(m)
        tm = np.zeros(m, np.int64)
        xb = np.empty(m, np.int64)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            d = 1 if np.random.random() < pl else -1
            side[q] = d
            sig[q] = j - 1
            Am[q] = Abar[j - 1]
            t_ = trip[np.random.randint(0, nt)]
            spr[q] = o[j] - d * t_[0] * Am[q]
            if np.isfinite(t_[1]):
                tv[q] = o[j] + d * t_[1] * Am[q]
                tm[q] = 1
            else:
                tv[q] = np.nan
            xb[q] = min(j + int(t_[2]) - 1, len(o) - 1)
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
        xm = np.ones(m, np.int64)
        _core_ses(o, h, l, c, sp, ok, sig, side, et, tv, spr, ex, tm, tv, Am, xb, xm, floor_a, skip_a, status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, fl, tg)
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


def run_benchmark(units, real, trip, boundary, n_sets, seed_key, floor_a, skip_a, over=randbench.OVERSAMPLE) -> dict:
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    Wn = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, Wn)), np.zeros((n_sets, Wn))
    NA, NB = np.zeros((n_sets, Wn), np.int32), np.zeros((n_sets, Wn), np.int32)
    for ii, (u, rl) in enumerate(zip(units, real)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0 or len(trip) == 0:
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
                    bar_week, bar_part, pA, pB, np.ascontiguousarray(trip, np.float64), int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), float(u["comm"]), float(floor_a), float(skip_a),
                    int(n_sets), int(over), seed, SA, NA, SB, NB)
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
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd_ = a["side"][m]
            real.append({"nlA": int(((sd_ > 0) & tA).sum()), "nsA": int(((sd_ < 0) & tA).sum()), "nlB": int(((sd_ > 0) & ~tA).sum()), "nsB": int(((sd_ < 0) & ~tA).sum())})
        tg = a["tgt_a"].astype(float)
        trip = np.c_[a["stop_a"].astype(float), tg, np.maximum(a["bars"].astype(float), 1.0)]
        rb = run_benchmark(units, real, trip, bnd, task["n_sets"], (task["cell_id"], p["def_id"]), task["floor"], task["skip"])
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
