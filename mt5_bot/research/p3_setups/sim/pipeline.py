# -*- coding: utf-8 -*-
"""Workers of the stage-3 runner. Phase 1 (per instrument): load bars (stage-1 loader, D-034 / D-035), build the signals of every
applicable setup, run every definition (filter x exit), write bars, signals and compact trades under ``raw/``. Phase 2 (per
cell): statistics of every definition. Phase 3 (per cell and chunk of part-A passers): random benchmark."""
from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from sim.features import atr_wilder

from . import adapter, core, defs, randbench, stats, toy

STATUS_N = len(core.STATUS_NAMES)
TRADE_KEYS = ("d", "side", "i_entry", "t_entry", "t_exit", "r", "r_gross", "stop_a", "tgt_a", "floor", "reason", "bars", "etype")
UNIT_KEYS = ("t", "o", "h", "l", "c", "A", "sp", "ok", "swh", "swl")


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", s)


def cell_dir(raw: Path, tf: str, track: str, group: str) -> Path:
    return Path(raw) / tf / ("%s__%s" % (track, group))


# ------------------------------------------------------------------------------------------
# toy units (smoke mode / tests): synthetic bars, never market data
# ------------------------------------------------------------------------------------------
TOY_STEP = {"H1": 3600, "H4": 14400, "D1": 86400}
TOY_N = {"H1": 12000, "H4": 4000, "D1": 1800}
TOY_T0 = {"long": 1325548800, "recent": 1546300800 - 86400 * 365}      # 2012-01-03 (Tue) / 2018-01-01 (Mon)


def toy_unit(tf: str, track: str, sym: str, seed: int) -> V.Unit:
    b = toy.synthetic_bars(TOY_N[tf], seed=seed, step=TOY_STEP[tf], t0=TOY_T0[track], vol=0.004 * (1 + (tf != "H1")))
    t = b["time"].to_numpy(np.int64)
    hr = (t // 3600) % 24
    sp = 0.00004 * b["close"].to_numpy() * (1.0 + 0.3 * (hr % 5))
    ok = ~((tf == "H1") & (hr == 22))
    A = atr_wilder(b)
    return V.Unit(sym, tf, t, *(b[k].to_numpy(np.float64) for k in ("open", "high", "low", "close")), A, sp,
                  np.asarray(ok, bool), 0.0002, True, int((~ok).sum()), b)


def toy_cells(tfs, per_cell: int = 5) -> list:
    cells = []
    for tf in tfs:
        for track, group in (("long", "toy_a"), ("long", "toy_b")) if tf != "D1" else (("long", "toy_a"), ("recent", "toy_c")):
            rows = [{"symbol": "%s%d" % (group.upper(), k), "file_name": "toy", "toy": True, "seed": 1000 * len(cells) + k}
                    for k in range(per_cell)]
            cells.append({"tf": tf, "track": track, "group": group, "rows": rows, "dropped": []})
    return cells


# ------------------------------------------------------------------------------------------
# phase 1: one instrument
# ------------------------------------------------------------------------------------------
def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    src = adapter.get(task["source"])
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    if row.get("toy"):
        u = toy_unit(tf, track, row["symbol"], row["seed"])
    else:
        st, _ = C.cost_tables()
        u = V.prep_unit(row, tf, st)
    if task.get("zero_cost"):                     # diagnostic D1 only: spread = 0 and commission = 0, everything else as stage 3
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)       # n_signals_before_filter, n_after_filter, status counts
    cols = {k: [] for k in TRADE_KEYS}
    errors = []
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    setups = list(dict.fromkeys(s for s, _, _ in deflist))
    for setup in setups:
        try:
            sig = src.build(u.frame, tf, setup)
            if len(sig):
                core.signal_arrays(sig)               # validation: columns, sorted, side values
        except Exception as e:                        # noqa: BLE001 - recorded, setup skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                           "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        np.savez(d / ("%s.sig_%s.npz" % (name, setup)),
                 **{k: sig[k].to_numpy() for k in ("i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars",
                                                   "cancel_level", "cancel_side", "natural_target", "A")})
        for filt in core.filters_for(tf):
            sf = core.apply_filter(sig, filt, tf)
            sa = core.signal_arrays(sf)
            for ex in defs.exits_of(setup):
                k = didx[(setup, filt, ex)]
                t0 = time.perf_counter()
                res = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, core.EXITS[ex])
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
    return {"errors": errors, "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"],
                                       "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                                       "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm),
                                       "n_trades": int(len(out["r"])), "sim_seconds": sim_s, "signals_processed": int(sig_proc),
                                       "definition_runs": int(n_runs)},
            "name": name}


# ------------------------------------------------------------------------------------------
# reading a cell back
# ------------------------------------------------------------------------------------------
class CellRaw:
    def __init__(self, raw, tf, track, group, names):
        self.dir = cell_dir(raw, tf, track, group)
        self.names = list(names)
        self._units = None

    def units(self) -> list:
        if self._units is None:
            out = []
            for nm in self.names:
                with np.load(self.dir / (nm + ".unit.npz")) as z:
                    u = {k: z[k] for k in UNIT_KEYS}
                    u["comm"] = float(z["comm"])
                out.append(u)
            self._units = out
        return self._units

    def times(self) -> list:
        if self._units is not None:
            return [u["t"] for u in self._units]
        out = []
        for nm in self.names:
            with np.load(self.dir / (nm + ".unit.npz")) as z:
                out.append(z["t"])
        return out

    def trades_all(self) -> dict:
        """Concatenated trade arrays of the cell with an instrument index."""
        parts = {k: [] for k in TRADE_KEYS + ("inst",)}
        funnel = 0
        for ii, nm in enumerate(self.names):
            with np.load(self.dir / (nm + ".trades.npz")) as z:
                for k in TRADE_KEYS:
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
    sl = slice(lo, hi)
    return {"t_entry": allt["t_entry"][sl], "t_exit": allt["t_exit"][sl], "r": allt["r"][sl], "side": allt["side"][sl],
            "inst": allt["inst"][sl], "stop_a": allt["stop_a"][sl], "tgt_a": allt["tgt_a"][sl], "floor": allt["floor"][sl],
            "reason": allt["reason"][sl], "bars": allt["bars"][sl]}


# ------------------------------------------------------------------------------------------
# phase 2: statistics of one cell
# ------------------------------------------------------------------------------------------
def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    deflist = task["defs"]
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows = [], [], []
    for k, (setup, filt, ex) in enumerate(deflist):
        a = def_arrays(allt, k)
        vid = defs.variant_id(setup, filt, ex, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": setup, "filter": filt, "exit": ex, "variant_id": vid}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
    # exit reasons of all trades of the cell
    reasons = []
    for k, (setup, filt, ex) in enumerate(deflist):
        a = def_arrays(allt, k)
        if len(a["reason"]):
            cnt = np.bincount(a["reason"], minlength=len(core.REASON_NAMES))
            reasons.append({"tf": tf, "track": track, "group": group, "setup": setup, "filter": filt, "exit": ex,
                            **{"n_" + nm.replace("-", "_"): int(cnt[q]) for q, nm in enumerate(core.REASON_NAMES) if q}})
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "reasons": reasons,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def stats_pf(r):
    from research.p3_search2 import conv
    return conv.profit_factor(r) if len(r) else np.nan


# ------------------------------------------------------------------------------------------
# phase 3: random benchmark of part-A passers
# ------------------------------------------------------------------------------------------
def bench_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = def_arrays(allt, k)
        ex = core.EXITS[p["exit"]]
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd = a["side"][m]
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()),
                         "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, ex, n_sets=task["n_sets"],
                                     seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
