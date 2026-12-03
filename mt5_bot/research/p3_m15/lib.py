# -*- coding: utf-8 -*-
"""Part 1 of the M15 work (programme v1.15 s3k): S1-S13 (stage-3 kernel) and I1-I16 (stage-3f kernel), unchanged, on M15 bars.

The signal modules are called with the timeframe label "H1" (their step table has no M15; the label only selects the step of the
last bar's expected next open, the 09:00-18:59 session flag by clock hour and the filters), then ``trend_ok`` is replaced by the
H1 trend of ``common.h1_trend_arrays`` (close above the EMA20 of H1 bars completed before the signal bar, and that EMA rising).
Everything else (A = ATR(20) of the M15 bars, swings of 7 M15 bars, previous server day levels, volume nodes not used) is the library as is."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import defs as IDEFS, kernel as K, signals as SI
from research.p3_setups import signals as SS
from research.p3_setups.sim import core, defs as SDEFS
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir, safe

from . import common as M

STATUS_N = len(K.STATUS_NAMES)
S_SETUPS = SS.SETUPS
I_SETUPS = SI.SETUPS
NAMES = {**SDEFS.SETUP_NAMES, **SI.NAMES}


def applicable(setup: str, group: str) -> bool:
    if setup in S_SETUPS:
        return SS.applicable(setup, "H1", group)          # S7, S8 and S10 are written for H1; run on M15 as written (decision)
    return True


def exits_of(setup: str) -> tuple:
    return SDEFS.exits_of(setup) if setup in S_SETUPS else IDEFS.exits_of(setup)


def definitions(setups) -> list:
    return [(s, f, e) for s in setups for f in core.filters_for("H1") for e in exits_of(s)]


def variant_id(setup, filt, exit_, track, group) -> str:
    return "%s-%s-%s-M15-%s:%s" % (setup, filt, exit_, track, group)


def with_h1_trend(sig: pd.DataFrame, up: np.ndarray, dn: np.ndarray) -> pd.DataFrame:
    if not len(sig):
        return sig
    i = sig["i_sig"].to_numpy(np.int64)
    sig = sig.copy()
    sig["trend_ok"] = np.where(sig["side"].to_numpy() > 0, up[i], dn[i])
    return sig


def inst_worker(task: dict) -> dict:
    core.warmup()
    track, group, row = task["track"], task["group"], task["row"]
    tf = "M15"
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    u = M.prep_unit_m15(row, st)
    if task.get("zero_cost"):                     # zero-cost pass: spread 0 and commission 0, everything else identical
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    h1 = M.load_h1(row["file_name"])
    up, dn = M.h1_trend_arrays(h1, u.t)
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    errors = []
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    for setup in dict.fromkeys(s for s, _, _ in deflist):
        try:
            mod = SS if setup in S_SETUPS else SI
            sig = with_h1_trend(mod.build(u.frame, "H1", setup), up, dn)
            ecl = ech = None
            if setup in I_SETUPS and setup in SI.EC_K:
                ecl, ech = K.channel(u.l, u.h, SI.EC_K[setup])
            if len(sig):
                K.signal_arrays(sig)
        except Exception as e:                        # noqa: BLE001 - recorded, setup skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                           "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        for filt in core.filters_for("H1"):
            sf = core.apply_filter(sig, filt, "H1")
            sa = K.signal_arrays(sf)
            for ex in exits_of(setup):
                k = didx[(setup, filt, ex)]
                t0 = time.perf_counter()
                if setup in S_SETUPS:
                    res = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, core.signal_arrays(sf), core.EXITS[ex])
                else:
                    res = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, K.EXITS[ex], ecl, ech)
                sim_s += time.perf_counter() - t0
                sig_proc += len(sf)
                n_runs += 1
                funnel[k, 0], funnel[k, 1] = len(sig), len(sf)
                funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
                tk = np.nonzero(res.status == core.ST_OK)[0]
                if not len(tk):
                    continue
                s_ = sa["side"][tk]
                dist = res.dist[tk]
                gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
                A_ = sa["A"][tk]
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
                cols["etype"].append(sa["etype"][tk].astype(np.int8))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **out)
    return {"errors": errors, "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "first_year": int(row.get("first_year", 0)),
                     "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm), "n_trades": int(len(out["r"])),
                     "sim_seconds": sim_s, "signals_processed": int(sig_proc), "definition_runs": int(n_runs)}}
