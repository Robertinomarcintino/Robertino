# -*- coding: utf-8 -*-
"""Workers of the stage-3h runner. Phase 1 (per instrument): bars (stage-1 loader, D-034 / D-035), merged base signals, agree, levels,
features, every signal simulated alone with E1 (net and at zero cost: the H2 sample and the reading table), the 16 H1 definitions on the
one-position rule; files under raw/. Cell statistics and the random benchmark of H1 reuse the stage-3f workers (same file layout)."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_indicators.pipeline import bench_worker, cell_stats_worker  # noqa: F401  (same raw layout, reused as they are)
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.sim import core, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir, safe

from . import base as B, defs, features as FT, sim as SM

STATUS_N = len(K.STATUS_NAMES)
STOP_FAMILY_SNO = [B.SNO[s] for s in ("I9", "I10", "I13")]
SIG_KEYS = ["i_sig", "side", "etype", "entry_price", "stop_price", "expire_bars", "cancel_level", "cancel_side", "natural_target", "A",
            "sdist_a", "oco"]


def rule_mask(rule: str, agree: np.ndarray, levels: np.ndarray) -> np.ndarray:
    rule = rule[:2]                                  # C1b -> C1
    if rule == "C1":
        return agree >= 2
    if rule == "C2":
        return agree >= 3
    if rule == "C3":
        return levels >= 2
    if rule == "C4":
        return (agree >= 2) & (levels >= 2)
    raise ValueError(rule)


def alone_arrays(u, swh, swl, sa, exit_name="E1", zero=False):
    """(status, i_ent, r, dist) of every signal simulated alone; zero = spread 0 and commission 0."""
    sp = np.zeros_like(u.sp) if zero else u.sp
    comm = 0.0 if zero else u.comm
    res = SM.run_alone(u.o, u.h, u.l, u.c, sp, u.ok, swh, swl, sa, K.EXITS[exit_name])
    m = len(sa["i_sig"])
    r = np.full(m, np.nan)
    tk, _, rn = SM.net_r(res, sa["side"], comm)
    r[tk] = rn
    return res, r


def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    u = V.prep_unit(row, tf, st)
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm), v=u.frame["tick_volume"].to_numpy(np.float64))
    errors = []
    msgs = []
    var = task.get("variant", "")
    sig = B.merged_signals(u.frame, tf, group, msgs, exclude=defs.REMOVED_B if var == "b" else ())
    for m_ in msgs:
        errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": m_})
    n = len(u.t)
    m = len(sig)
    sim_s = 0.0
    nd1 = defs.h1_defs_of(var)
    cols = {k: [] for k in TRADE_KEYS}
    funnel = np.zeros((len(nd1), 2 + STATUS_N), np.int64)
    fsetup = np.zeros((len(nd1), B.NSET + 1, STATUS_N), np.int64)
    if m:
        sa = K.signal_arrays(sig)
        i_sig, side, sno = sa["i_sig"], sa["side"], sig["sno"].to_numpy(np.int64)
        X, agree, levels = FT.for_instrument(u.frame, tf, sig, u.sp, u.A, defs.ASSET_CLASSES.index(group))
        keep = ~np.isin(sno, STOP_FAMILY_SNO)
        agree_ex = B.agree_counts(i_sig[keep], side[keep], sno[keep], n)           # diagnostic: counts without the stop-order families
        ex_all = np.full(m, -1, np.int64)
        ex_all[keep] = agree_ex
        t0 = time.perf_counter()
        res_n, r_n = alone_arrays(u, swh, swl, sa)
        res_z, r_z = alone_arrays(u, swh, swl, sa, zero=True)
        sim_s += time.perf_counter() - t0
        t_ent = lambda res: np.where(res.i_ent >= 0, u.t[np.maximum(res.i_ent, 0)], -1)           # noqa: E731
        np.savez(d / (name + ".h2.npz"), X=X.astype(np.float32), sno=sno.astype(np.int16), agree=agree.astype(np.int16),
                 agree_ex=ex_all.astype(np.int16), levels=levels.astype(np.int16), t_sig=u.t[i_sig], trend_ok=sig["trend_ok"].to_numpy(bool),
                 status_n=res_n.status, t_ent_n=t_ent(res_n), r_n=r_n.astype(np.float32), dist_n=res_n.dist, status_z=res_z.status,
                 t_ent_z=t_ent(res_z), r_z=r_z.astype(np.float32), floor_n=res_n.floored,
                 **{("s_" + k): sa[k] for k in SIG_KEYS}, trend_flag=sig["trend_ok"].to_numpy(bool))
        didx = {x: k for k, x in enumerate(nd1)}
        tr_ok = sig["trend_ok"].to_numpy(bool)
        for rule in (defs.H1B_RULES if var == "b" else defs.H1_RULES):
            rm = rule_mask(rule, agree, levels)
            for filt in defs.H1_FILTERS:
                mk = rm & (tr_ok if filt == "trend" else True)
                sub = B.fix_oco(sig[mk].reset_index(drop=True))
                sas = K.signal_arrays(sub)
                sno_sub = sub["sno"].to_numpy(np.int64)
                for ex in defs.H1_EXITS:
                    k = didx[(rule, filt, ex)]
                    t0 = time.perf_counter()
                    res = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sas, K.EXITS[ex])
                    sim_s += time.perf_counter() - t0
                    funnel[k, 0], funnel[k, 1] = m, len(sub)
                    funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
                    for q in range(STATUS_N):
                        fsetup[k, :, q] = np.bincount(sno_sub[res.status == q], minlength=B.NSET + 1)
                    tk = np.nonzero(res.status == core.ST_OK)[0]
                    if not len(tk):
                        continue
                    s_ = sas["side"][tk]
                    dist = res.dist[tk]
                    gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
                    A_ = sas["A"][tk]
                    cols["d"].append(np.full(len(tk), k, np.int16))
                    cols["side"].append(s_.astype(np.int8))
                    cols["i_entry"].append(res.i_ent[tk].astype(np.int32))
                    cols["t_entry"].append(u.t[res.i_ent[tk]])
                    cols["t_exit"].append(u.t[res.i_exit[tk]])
                    cols["r"].append(gross - u.comm / dist)
                    cols["r_gross"].append(gross.astype(np.float32))
                    cols["stop_a"].append((dist / A_).astype(np.float32))
                    cols["tgt_a"].append((np.abs(res.tgt_px[tk] - res.fill[tk]) / A_).astype(np.float32))
                    cols["floor"].append(res.floored[tk])
                    cols["reason"].append(res.reason[tk].astype(np.int8))
                    cols["bars"].append((res.i_exit[tk] - res.i_ent[tk] + 1).astype(np.int16))
                    cols["etype"].append(sas["etype"][tk].astype(np.int8))
    else:
        np.savez(d / (name + ".h2.npz"), X=np.zeros((0, len(FT.NAMES)), np.float32))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, funnel_setup=fsetup, **out)
    return {"errors": errors, "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"],
                                       "n_bars": int(n), "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_entry_fail_bars": int(u.n_fail),
                                       "comm_known": bool(u.known_comm), "n_base_signals": int(m), "n_trades": int(len(out["r"])),
                                       "sim_seconds": sim_s},
            "name": name}


def ktrades_worker(task: dict) -> dict:
    """H2 rules K1-K3 on one instrument: predictions (saved by the runner after the model was frozen) -> signals above the threshold ->
    one-position rule, exit E1. Returns compact trade arrays per rule."""
    core.warmup()
    d = cell_dir(task["raw"], task["tf"], task["track"], task["group"])
    with np.load(d / (task["name"] + ".unit.npz")) as z:
        u = {k: z[k] for k in ("t", "o", "h", "l", "c", "A", "sp", "ok", "swh", "swl")}
        comm = float(z["comm"])
    with np.load(d / (task["name"] + ".h2.npz")) as z:
        if "s_i_sig" not in z.files:
            return {"rows": []}
        sig = {k: z["s_" + k] for k in SIG_KEYS}
        sno = z["sno"].astype(np.int64)
    pred = np.load(d / (task["name"] + ".pred.npy"))
    rows = []
    for rule, thr in task["thresholds"].items():
        mk = pred > thr
        sub = {k: v[mk] for k, v in sig.items()}
        # re-derive the OCO flags of the kept rows (a lone row must not pair with another setup's row)
        o = sub["oco"] == 1
        sn = sno[mk]
        flag = np.zeros(len(o), bool)
        if len(o) > 1:
            pair = (sub["i_sig"][1:] == sub["i_sig"][:-1]) & (sn[1:] == sn[:-1]) & (sub["side"][1:] != sub["side"][:-1]) & o[1:] & o[:-1]
            flag[:-1] |= pair
            flag[1:] |= pair
        sub["oco"] = flag.astype(np.int64)
        res = K.run_arrays(u["o"], u["h"], u["l"], u["c"], u["sp"], u["ok"], u["swh"], u["swl"], sub, K.EXITS["E1"])
        tk = np.nonzero(res.status == core.ST_OK)[0]
        dist = res.dist[tk]
        gross = sub["side"][tk] * (res.exit_px[tk] - res.fill[tk]) / dist
        rows.append({"rule": rule, "r": gross - comm / dist, "side": sub["side"][tk], "t_entry": u["t"][res.i_ent[tk]],
                     "t_sig": u["t"][sub["i_sig"][tk]], "t_exit": u["t"][res.i_exit[tk]], "stop_a": dist / sub["A"][tk],
                     "floor": res.floored[tk], "reason": res.reason[tk], "bars": res.i_exit[tk] - res.i_ent[tk] + 1,
                     "n_signals": int(mk.sum())})
    return {"rows": rows}
