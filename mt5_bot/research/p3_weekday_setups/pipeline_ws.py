# -*- coding: utf-8 -*-
"""Workers of the weekday run. ``inst_worker_ws`` is the phase-1 worker of research/p3_setups/sim/pipeline.py (inst_worker) with one addition: a
definition whose setup is written 'S1@MON' takes only the signal rows whose signal bar opens on that weekday (after the definition's trend /
session filter, before the one-position rule). Definitions without '@' are run exactly as the original code does (the filter-off path).
Statistics, survivor rule and random benchmark are the unchanged workers of research/p3_setups/sim/pipeline.py (CellRaw, cell_stats_worker, bench_worker)."""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import numpy as np

from research.p3_atlas import common as C
from research.p3_search2 import conv as V
from research.p3_setups.sim import adapter, core, defs, pipeline
from research.p3_setups.sim.pipeline import STATUS_N, TRADE_KEYS, cell_dir, safe, toy_unit

from . import ws

AUDIT_COLS = ["setup", "filter", "signals_before_filter", "signals_after_filter"] + ["n_" + w.lower() for w in ws.WD_ALL]


def _load_unit(task):
    row = task["row"]
    if row.get("toy"):
        return toy_unit(task["tf"], task["track"], row["symbol"], row["seed"])
    st, _ = C.cost_tables()
    return V.prep_unit(row, task["tf"], st)


def inst_worker_ws(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    src = adapter.get(task["source"])
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    u = _load_unit(task)
    if task.get("zero_cost"):                     # spread = 0 and commission = 0, everything else as the run (as run_stage3_diag D1)
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    by_setup = {}
    for k, (setup, filt, ex) in enumerate(deflist):
        base, w = ws.split_setup(setup)
        by_setup.setdefault(base, []).append((filt, w, ex, k))
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    errors, audit = [], []
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    for base, items in by_setup.items():
        try:
            sig = src.build(u.frame, tf, base)
            if len(sig):
                core.signal_arrays(sig)
        except Exception as e:                        # noqa: BLE001 - recorded, setup skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                           "error": "signals %s: %s: %s" % (base, type(e).__name__, e)})
            continue
        for filt in dict.fromkeys(f for f, _, _, _ in items):
            sf = core.apply_filter(sig, filt, tf)
            wk = ws.signal_weekday(u.t, sf)
            cnt = np.bincount(wk, minlength=7)
            audit.append({"cell": "%s:%s" % (track, group), "symbol": row["symbol"], "setup": base, "filter": filt,
                          "signals_before_filter": int(len(sig)), "signals_after_filter": int(len(sf)),
                          **{"n_" + n.lower(): int(cnt[q]) for q, n in enumerate(ws.WD_ALL)}})
            for (f2, w, ex, k) in [x for x in items if x[0] == filt]:
                sfw = sf if w is None else sf.iloc[np.nonzero(wk == w)[0]]
                sa = core.signal_arrays(sfw)
                t0 = time.perf_counter()
                res = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, core.EXITS[ex])
                sim_s += time.perf_counter() - t0
                sig_proc += len(sfw)
                n_runs += 1
                funnel[k, 0], funnel[k, 1] = len(sig), len(sfw)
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
    return {"errors": errors, "audit": audit,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"],
                     "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                     "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm),
                     "n_trades": int(len(out["r"])), "sim_seconds": sim_s, "signals_processed": int(sig_proc),
                     "definition_runs": int(n_runs)},
            "name": name}


# ------------------------------------------------------------------------------------------
# condition (b): filter off == unchanged code
# ------------------------------------------------------------------------------------------
def _digest(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes() + str(a.dtype).encode() + str(a.shape).encode()).hexdigest()


def _record_calls(fn, task, log: list):
    """Run fn(task) with core.run_arrays wrapped: appends one digest list per kernel call (inputs: the signal arrays and the bar arrays; outputs: every field of
    the RawResult) to ``log``. The wrapper changes nothing it passes on."""
    orig = core.run_arrays

    def rec(o, h, l, c, sp, ok, swh, swl, sig, exit_, *a, **k):
        r = orig(o, h, l, c, sp, ok, swh, swl, sig, exit_, *a, **k)
        ins = [_digest(np.asarray(x)) for x in (o, h, l, c, sp, ok, swh, swl)] + [_digest(np.asarray(sig[q])) for q in sorted(sig)]
        outs = [_digest(np.asarray(getattr(r, q))) for q in ("status", "i_ent", "i_exit", "fill", "stop0", "dist", "exit_px", "reason", "floored", "wrong", "tgt_px")]
        log.append((exit_.name, ins, outs))
        return r

    core.run_arrays = rec
    try:
        return fn(task)
    finally:
        core.run_arrays = orig


def npz_equal(p, q, keys=None) -> tuple:
    """(equal, mismatching keys) of two npz files, bitwise on every array."""
    with np.load(p) as a, np.load(q) as b:
        ks = sorted(a.files) if keys is None else list(keys)
        bad = [k for k in ks if k not in b.files or a[k].dtype != b[k].dtype or a[k].shape != b[k].shape or a[k].tobytes() != b[k].tobytes()]
        bad += [k for k in b.files if k not in a.files]
    return (not bad), bad


def compare_worker(task: dict) -> dict:
    """One instrument: the UNCHANGED stage-3 phase-1 worker and the weekday worker with the filter off, same loader, same definitions, in this
    process; the kernel calls (inputs and every output field) and the saved unit / trade files are compared bitwise."""
    from research.p3_setups.sim import pipeline as P
    core.warmup()                                   # so that the one-off warm-up kernel call is not recorded
    ref_task = {k: v for k, v in task.items() if k != "raw_ref"} | {"raw": task["raw_ref"]}
    log_ref, log_ws = [], []
    r_ref = _record_calls(P.inst_worker, ref_task, log_ref)
    r_ws = _record_calls(inst_worker_ws, task, log_ws)
    if "error" in r_ref or "error" in r_ws:
        return {"error": "compare: ref=%s ws=%s" % (r_ref.get("error"), r_ws.get("error"))}
    d1, d2 = cell_dir(task["raw_ref"], task["tf"], task["track"], task["group"]), cell_dir(task["raw"], task["tf"], task["track"], task["group"])
    n1, n2 = r_ref["name"], r_ws["name"]
    ok_unit, bad_unit = npz_equal(d1 / (n1 + ".unit.npz"), d2 / (n2 + ".unit.npz"))
    ok_tr, bad_tr = npz_equal(d1 / (n1 + ".trades.npz"), d2 / (n2 + ".trades.npz"))
    calls_equal = log_ref == log_ws
    n_trades = int(r_ref["info"]["n_trades"])
    return {"symbol": task["row"]["symbol"], "cell": "%s:%s" % (task["track"], task["group"]), "kernel_calls_ref": len(log_ref), "kernel_calls_ws": len(log_ws),
            "kernel_calls_identical": bool(calls_equal), "unit_files_identical": bool(ok_unit), "trade_files_identical": bool(ok_tr),
            "mismatch_keys": ",".join(bad_unit + bad_tr), "n_trades_ref": n_trades, "n_trades_ws": int(r_ws["info"]["n_trades"]),
            "errors_ref": len(r_ref["errors"]), "errors_ws": len(r_ws["errors"]), "errors_equal": r_ref["errors"] == r_ws["errors"],
            "name": n2, "info": r_ws["info"], "audit": r_ws["audit"], "errors": r_ws["errors"]}


# ------------------------------------------------------------------------------------------
# union test (addendum 8 step 1 / 2)
# ------------------------------------------------------------------------------------------
FIELDS = ("i_ent", "i_exit", "fill", "stop0", "dist", "exit_px", "reason")


def compare_union(n_rows: int, idx_w: dict, res_u, res_w: dict, sa_u: dict) -> dict:
    """Union of the five weekday versions against the unfiltered definition for ONE definition on ONE instrument. Trades are identified by their
    signal row (a signal's outcome does not depend on the book, only whether it is reached). idx_w: weekday -> positions in the unfiltered signal
    table ('weekend' = positions of signals on Saturday / Sunday, in no weekday version); res_u: RawResult of the unfiltered run; res_w: weekday
    -> RawResult of that weekday's run (rows in the order of idx_w[w]). Returns counts and the list of weekend signals taken by the unfiltered run."""
    taken_u = res_u.status == core.ST_OK
    taken_row_u = np.nonzero(taken_u)[0]
    # per weekday: row in unfiltered table -> (status in the weekday run, fields)
    st_w = np.full(n_rows, -1, np.int16)             # status of the row in its weekday run (-1: weekend row, no weekday run)
    taken_w = np.zeros(n_rows, bool)
    mism = 0
    both = 0
    for w in range(5):
        pos = idx_w[w]
        r = res_w[w]
        st_w[pos] = r.status
        tw = r.status == core.ST_OK
        taken_w[pos[tw]] = True
        # trades in both: compare every field exactly
        common = tw & taken_u[pos]
        if common.any():
            both += int(common.sum())
            pu = pos[common]
            for f in FIELDS:
                a, b = getattr(r, f)[common], getattr(res_u, f)[pu]
                same = (a == b) | (np.isnan(a) & np.isnan(b)) if a.dtype.kind == "f" else (a == b)
                mism += int((~same).sum())
    weekend = np.zeros(n_rows, bool)
    weekend[idx_w["weekend"]] = True
    only_u = taken_u & ~taken_w
    only_w = taken_w & ~taken_u
    u_weekend = only_u & weekend
    u_blocked = only_u & ~weekend & (st_w == core.ST_BLOCKED)
    u_other = only_u & ~weekend & ~(st_w == core.ST_BLOCKED)
    w_blocked = only_w & (res_u.status == core.ST_BLOCKED)
    w_other = only_w & ~(res_u.status == core.ST_BLOCKED)
    # blocker chain (WS-5): for every union-only trade, was a position of the unfiltered run open at its signal bar? (a taken trade p before it in
    # signal order with exit bar >= the signal bar; else a still-pending limit order of an earlier unfilled signal; else: not found)
    isg, exp_ = sa_u["i_sig"], sa_u["expire_bars"]
    ch_pos = ch_ord = ch_none = ch_inc = 0
    for s_ in np.nonzero(only_w)[0]:
        prev = taken_row_u[taken_row_u < s_]
        if len(prev) and (res_u.i_exit[prev] >= isg[s_]).any():
            ch_pos += 1
            continue
        if (res_u.status[:s_] == core.ST_INCOMPLETE).any():          # a position that never exited before the data end (not reported as a trade)
            ch_pos += 1
            ch_inc += 1
            continue
        nf = np.nonzero((res_u.status[:s_] == core.ST_NOFILL) & (isg[:s_] + np.nan_to_num(exp_[:s_]) >= isg[s_]))[0]
        if len(nf):
            ch_ord += 1
        else:
            ch_none += 1
    return {"chain_position_open": ch_pos, "chain_pending_order_only": ch_ord, "chain_not_found": ch_none, "chain_open_position_unfinished_at_data_end": ch_inc,
            "trades_unfiltered": int(taken_u.sum()), "trades_union": int(taken_w.sum()), "trades_in_both": both, "common_field_mismatches": int(mism),
            "only_unfiltered": int(only_u.sum()), "only_unfiltered_weekend_signal": int(u_weekend.sum()),
            "only_unfiltered_weekday_blocked_in_weekday_version": int(u_blocked.sum()), "only_unfiltered_other": int(u_other.sum()),
            "only_union": int(only_w.sum()), "only_union_blocked_in_unfiltered": int(w_blocked.sum()), "only_union_other": int(w_other.sum()),
            "identical": bool(not only_u.any() and not only_w.any() and mism == 0),
            "weekend_rows_taken": np.nonzero(u_weekend)[0]}


def union_worker(task: dict) -> dict:
    """One instrument, every base definition of the cell: partition of the signal rows (condition a), unfiltered run, five weekday runs, comparison."""
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    src = adapter.get(task["source"])
    u = _load_unit(task)
    swh, swl = core.swing_known(u.h, u.l)
    cell = "%s:%s" % (track, group)
    base = task["defs"]                              # base definitions (setup, filter, exit)
    bset = set(map(tuple, base))
    rows, part_rows, wk_rows, errors = [], [], [], []
    for setup in dict.fromkeys(s for s, _, _ in base):
        try:
            sig = src.build(u.frame, tf, setup)
            if len(sig):
                core.signal_arrays(sig)
        except Exception as e:                        # noqa: BLE001
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        for filt in dict.fromkeys(f for s, f, _ in base if s == setup):
            sf = core.apply_filter(sig, filt, tf)
            n = len(sf)
            idx = ws.partition(u.t, sf)
            allpos = np.concatenate([idx[w] for w in range(5)] + [idx["weekend"]]) if n else np.zeros(0, np.int64)
            disjoint = len(np.unique(allpos)) == len(allpos)
            covers = bool(np.array_equal(np.sort(allpos), np.arange(n)))
            part_rows.append({"cell": cell, "symbol": row["symbol"], "setup": setup, "filter": filt, "signals_before_filter": int(len(sig)), "signals_filtered": int(n),
                              **{"n_" + ws.WD_ALL[w].lower(): int(len(idx[w])) for w in range(5)}, "n_weekend": int(len(idx["weekend"])),
                              "n_sat": int((ws.signal_weekday(u.t, sf) == 5).sum()), "n_sun": int((ws.signal_weekday(u.t, sf) == 6).sum()),
                              "weekday_sets_disjoint": bool(disjoint), "union_plus_weekend_equals_unfiltered": covers})
            sa_u = core.signal_arrays(sf)
            sub = {w: sf.iloc[idx[w]] for w in range(5)}
            sa_w = {w: core.signal_arrays(sub[w]) for w in range(5)}
            for ex in defs.exits_of(setup):
                if (setup, filt, ex) not in bset:
                    continue
                res_u = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa_u, core.EXITS[ex])
                res_w = {w: core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa_w[w], core.EXITS[ex]) for w in range(5)}
                c = compare_union(n, idx, res_u, res_w, sa_u)
                wr = c.pop("weekend_rows_taken")
                for q in wr:
                    wk_rows.append({"cell": cell, "symbol": row["symbol"], "setup": setup, "filter": filt, "exit": ex,
                                    "t_signal_bar": int(u.t[int(sf["i_sig"].iloc[q])]), "weekday": ws.WD_ALL[int(ws.weekday_of_epoch(u.t[int(sf["i_sig"].iloc[q])]))],
                                    "side": int(sa_u["side"][q]), "t_entry": int(u.t[res_u.i_ent[q]]), "t_exit": int(u.t[res_u.i_exit[q]])})
                rows.append({"cell": cell, "symbol": row["symbol"], "setup": setup, "filter": filt, "exit": ex, "signals_filtered": int(n), **c})
    return {"rows": rows, "partition": part_rows, "weekend_trades": wk_rows, "errors": errors, "symbol": row["symbol"], "cell": cell}

