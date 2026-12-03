# -*- coding: utf-8 -*-
"""Definitions and workers of the context run (programme v1.18 s3n).

Counted definitions per cell: bases S14, S1, S4, S11, S13 x grade (C, B, A, A+) x exit (E1, E2, E3) = 60, plus S14 ungraded x 3 = 63.
Reported, NOT counted (descriptive; the same signals filtered differently, run in the same pass): every base ungraded (``ALL``; S14 ungraded
is counted) and every base with each single condition true / false (``K1T``, ``K1F`` ... ``K6F``).

ONE-POSITION RULE (decision C-1): every subset, graded or not, is a FILTER of the base's signal list that is applied BEFORE the stage-3
one-position rule, exactly as the stage-3 filters (none / trend) are. So each grade and each single-condition subset is its own
strategy that holds one position at a time and may take a signal that the ungraded run skipped because it was busy. The grades partition
the base's SIGNALS (C + B + A + A+ = all signals, tested); they do not partition the TRADES of the ungraded run."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_context import context as X
from research.p3_context import s14 as S14
from research.p3_search import harness as H
from research.p3_setups import signals as SS
from research.p3_setups.sim import core, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, CellRaw, cell_dir, def_arrays, safe, stats_pf
from research.p3_search2 import conv as V
from research.p3_m15 import common as M

BASES = ("S14", "S1", "S4", "S11", "S13")
EXITS = ("E1", "E2", "E3")
GRADES = X.GRADES
SUBS = list(GRADES) + ["ALL"] + ["%s%s" % (k, x) for k in X.KS for x in "TF"]
STATUS_N = len(core.STATUS_NAMES)
NAMES = {"S14": "EMA cluster rejection", "S1": "EMA break and retest", "S4": "Liquidity sweep (swing)", "S11": "Support bounce",
         "S13": "Trend pullback"}
EXIT_TEXT = {"E1": "target 2 R, at most 64 bars", "E2": "target 3 R, break-even stop after a 1 R close, at most 64 bars",
             "E3": "swing trail 0.25 A, at most 256 bars"}
COMMON_TEXT = ("context setups (programme v1.18 s3n) | D-046, M15 history rule, D-034 unit loading, D-035 spread test, effective spread + published "
               "commission, no financing | structural stop floor 0.5 A, skip beyond 4 A | grade = number of true conditions K1-K6, subset filters "
               "the signals before the one-position rule | cm-mt5-0.1")


def is_counted(base: str, sub: str) -> bool:
    return sub in GRADES or (base == "S14" and sub == "ALL")


def definitions() -> list:
    """[(base, subset, exit)]; the index is the definition id inside a cell. Counted and descriptive together."""
    return [(b, s, e) for b in BASES for s in SUBS for e in EXITS]


def variant_id(base, sub, ex, tf, track, group) -> str:
    return "CTX-%s-%s-%s-%s-%s:%s" % (base, sub, ex, tf, track, group)


def rules_text(base: str, sub: str, ex: str, tf: str) -> str:
    what = {"ALL": "ungraded"}.get(sub, "grade " + sub)
    return "S3n | %s %s | %s | exit %s: %s | %s | %s" % (base, NAMES[base], what, ex, EXIT_TEXT[ex], tf, COMMON_TEXT)


def subset_mask(sig: pd.DataFrame, sub: str) -> np.ndarray:
    if sub in GRADES:
        return (sig["grade"] == sub).to_numpy(bool)
    if sub == "ALL":
        return np.ones(len(sig), bool)
    return sig[sub[:2]].to_numpy(bool) if sub[2] == "T" else ~sig[sub[:2]].to_numpy(bool)


def base_signals(frame: pd.DataFrame, tf: str, up_dn=None) -> dict:
    """{base: annotated signal table} of one instrument. M15: the library is called with the label "H1" and ``trend_ok`` is replaced by
    the H1 trend (``up_dn`` = (up, down) per M15 bar from ``p3_m15.common.h1_trend_arrays``), as in s3k."""
    tfl = "H1" if tf == "M15" else tf
    raw = {}
    for b in BASES:
        s = S14.build(frame, tfl) if b == "S14" else SS.build(frame, tfl, b)
        if up_dn is not None and len(s):
            i = s["i_sig"].to_numpy(np.int64)
            s = s.copy()
            s["trend_ok"] = np.where(s["side"].to_numpy() > 0, up_dn[0][i], up_dn[1][i])
        raw[b] = s
    s4 = raw["S4"]
    return {b: X.annotate(frame, raw[b], s4) for b in BASES}


def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    if tf == "M15":
        u = M.prep_unit_m15(row, st)
        assert u.frame.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s M15" % row["symbol"]
        assert u.frame.attrs.get("history_rule") not in (None, "none"), "M15 history start rule not applied to %s" % row["symbol"]
        up_dn = M.h1_trend_arrays(M.load_h1(row["file_name"]), u.t)
    else:
        u = V.prep_unit(row, tf, st)                                 # asserts D-046
        up_dn = None
    if task.get("zero_cost"):                                       # zero-cost pass: spread 0 and commission 0, nothing else changed
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    errors = []
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    try:
        sigs = base_signals(u.frame, tf, up_dn)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                            "error": "signals: %s: %s" % (type(e).__name__, e)}], "name": None,
                "info": {}}
    for b in BASES:
        sig = sigs[b]
        for sub in SUBS:
            sf = sig[subset_mask(sig, sub)] if len(sig) else sig
            sa = core.signal_arrays(sf) if len(sf) else None
            for ex in EXITS:
                k = didx[(b, sub, ex)]
                funnel[k, 0], funnel[k, 1] = len(sig), len(sf)
                if sa is None:
                    continue
                t0 = time.perf_counter()
                res = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, core.EXITS[ex])
                sim_s += time.perf_counter() - t0
                sig_proc += len(sf)
                n_runs += 1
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
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm),
                     "n_trades": int(len(out["r"])), "sim_seconds": sim_s, "signals_processed": int(sig_proc), "definition_runs": int(n_runs)}}


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows = [], [], []
    for k, (b, sub, ex) in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        vid = variant_id(b, sub, ex, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": b, "filter": sub, "exit": ex, "variant_id": vid,
                "counted": is_counted(b, sub)}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
    return {"rows": rows, "reg": reg, "funnel": funnel_rows,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}
