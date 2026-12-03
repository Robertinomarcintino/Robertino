# -*- coding: utf-8 -*-
"""s3w: buying large gaps down. 15 counted definitions per D1 cell (band B3 / B4 / B34 x entry E0, E0x3, E0x5, E1, E2), 3 not-counted controls (the same
entries on days without a gap). Long only, any location and trend."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_gaps import gaps as G
from research.p3_gaps import kernel_w as KW
from research.p3_gaps import lib as L
from research.p3_search2 import conv as V
from research.p3_setups.sim import core
from research.p3_setups.sim.pipeline import TRADE_KEYS, CellRaw, cell_dir, def_arrays, safe, stats_pf
from research.p3_setups.sim import stats

BANDS = ("B3", "B4", "B34")
ENTRIES = ("E0", "E0x3", "E0x5", "E1", "E2")
SPREAD_MULT = {"E0": 1.0, "E0x3": 3.0, "E0x5": 5.0}
CONTROLS = ("E0", "E1", "E2")
STATUS_N = len(core.STATUS_NAMES)


def definitions() -> list:
    """(band, entry) x 15, then the controls ('CTL', entry) x 3. Index = definition id."""
    return [(b, e) for b in BANDS for e in ENTRIES] + [("CTL", e) for e in CONTROLS]


N_COUNTED = 15


def variant_id(d, tf, track, group) -> str:
    return "GAPW-%s-%s-%s-%s:%s" % (d[0], d[1], tf, track, group)


def rules_text(d) -> str:
    band, e = d
    ent = {"E0": "D1 open + spread of the entry hour", "E0x3": "D1 open + 3 x the spread", "E0x5": "D1 open + 5 x the spread",
           "E1": "open of the second H4 bar of the gap day + spread, only if that open is below the previous D1 close",
           "E2": "close of the gap day + spread of the gap day, first bar = the next D1 bar, no target, held one bar"}[e]
    return ("S3w buying gaps down | long | gap down band %s (B3 1-2 A, B4 >= 2 A, B34 both) any location and trend | entry %s | stop 1 D1-ATR(14 at t-1) below the entry | "
            "target previous D1 close (E2: none) | rest closed at the close of the gap day (E2: close of the next bar) | one position per instrument | D-046, D-034, D-035, "
            "loader rules, eligibility file (instrument-years with >= 20%% open == previous close excluded) | cm-mt5-0.1" % (band, ent))


def h4_day_index(t4: np.ndarray, t_d1: np.ndarray):
    """For each D1 bar: index of the first H4 bar of the same server day, number of H4 bars of that day, index of the last one (-1 if none).
    Mapping: an H4 bar belongs to the D1 bar when t // 86400 is equal (both timestamps are broker server time)."""
    day4 = t4 // 86400
    dd = t_d1 // 86400
    lo = np.searchsorted(day4, dd, side="left")
    hi = np.searchsorted(day4, dd, side="right")
    cnt = hi - lo
    return lo, cnt, np.where(cnt > 0, hi - 1, -1)


def _cols():
    return {k: [] for k in TRADE_KEYS}


def _append(cols, d, k, res, u_t, side_arr, A_arr, comm, u_o, u_h, u_l, u_c):
    tk = np.nonzero(res.status == core.ST_OK)[0]
    if not len(tk):
        return 0
    dist = res.dist[tk]
    gross = (res.exit_px[tk] - res.fill[tk]) / dist
    ix = res.i_exit[tk]
    ie = res.i_ent[tk]
    cols["d"].append(np.full(len(tk), k, np.int16))
    cols["side"].append(np.ones(len(tk), np.int8))
    cols["i_entry"].append(ie.astype(np.int32))
    cols["t_entry"].append(u_t[ie])
    cols["t_exit"].append(u_t[ix])
    cols["r"].append(gross - comm / dist)
    cols["r_gross"].append(gross.astype(np.float32))
    cols["stop_a"].append((dist / A_arr[tk]).astype(np.float32))
    cols["tgt_a"].append((np.abs(res.tgt_px[tk] - res.fill[tk]) / A_arr[tk]).astype(np.float32))
    cols["floor"].append(res.floored[tk])
    cols["reason"].append(res.reason[tk].astype(np.int8))
    cols["bars"].append((ix - ie + 1).astype(np.int16))
    cols["etype"].append(np.zeros(len(tk), np.int8))
    return len(tk)


def build_signals(d, ev, ctl_ev, u, u4, h4lo, h4cnt, h4last):
    """Arrays for one definition: (target unit 'd1' / 'h4', start, fillp, nt, A, maxb) or None."""
    band, e = d
    if band == "CTL":
        rows = ctl_ev
    else:
        want = {"B3": (3,), "B4": (4,), "B34": (3, 4)}[band]
        rows = ev[(ev["dir"] == -1) & ev["band"].isin(want)]
    if not len(rows):
        return None
    j = rows["j"].to_numpy(np.int64)
    A = rows["A"].to_numpy(float)
    cprev = rows["cprev"].to_numpy(float)
    if e in SPREAD_MULT:
        m = SPREAD_MULT[e]
        return {"unit": "d1", "start": j, "fillp": u.o[j] + m * u.sp[j], "nt": cprev if band != "CTL" else np.full(len(j), np.nan), "A": A, "maxb": np.ones(len(j), np.int64)}
    if e == "E2":
        s = j + 1
        s_ok = s < len(u.t)
        return {"unit": "d1", "start": s[s_ok], "fillp": (u.c[j] + u.sp[j])[s_ok], "nt": np.full(int(s_ok.sum()), np.nan), "A": A[s_ok], "maxb": np.ones(int(s_ok.sum()), np.int64)}
    # E1: second H4 bar of the gap day
    if u4 is None:
        return None
    has = h4cnt[j] >= 2
    j, A, cprev = j[has], A[has], cprev[has]
    s = h4lo[j] + 1
    last = h4last[j]
    if band != "CTL":
        below = u4.o[s] < cprev                                          # price still below the previous close (bid open of that bar)
        j, A, cprev, s, last = j[below], A[below], cprev[below], s[below], last[below]
    return {"unit": "h4", "start": s, "fillp": u4.o[s] + u4.sp[s], "nt": cprev if band != "CTL" else np.full(len(s), np.nan), "A": A, "maxb": (last - s + 1).astype(np.int64)}


def inst_worker(task: dict) -> dict:
    core.warmup()
    track, group, row = task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], "D1", track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    elig = pd.read_csv(task["elig_path"])
    try:
        u = V.prep_unit(row, "D1", st)
        years_ok, ytab = G.eligible_mask(u.t, row["symbol"], elig)
        ev, ga = L.d1_events(u, years_ok)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": "D1", "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}, "years": []}
    u4, h4_err = None, []
    if task.get("h4_row"):
        try:
            u4 = V.prep_unit(task["h4_row"], "H4", st)
        except Exception as e:                                      # noqa: BLE001 - E1 not run for this instrument, listed
            h4_err = [{"tf": "H4", "track": track, "group": group, "symbol": row["symbol"], "error": "H4 unit unusable, E1 not run: %s: %s" % (type(e).__name__, e)}]
    if task.get("zero_cost"):
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
        if u4 is not None:
            u4.sp = np.zeros_like(u4.sp)
            u4.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    n = len(u.t)
    if u4 is not None:
        h4lo, h4cnt, h4last = h4_day_index(u4.t, u.t)
    else:
        h4lo = h4cnt = h4last = np.zeros(n, np.int64)
    # controls: eligible bars without a gap (|g| < 0.1 A) in instrument-years that have a gap down of B3 or B4
    big = ev[(ev["dir"] == -1) & ev["band"].isin((3, 4))]
    yrs = set(pd.to_datetime(u.t[big["j"].to_numpy(np.int64)], unit="s").year) if len(big) else set()
    yr_all = pd.to_datetime(u.t, unit="s").year.to_numpy()
    cm = (ga["dir"] == 0) & years_ok & np.isfinite(ga["r"]) & (ga["A_prev"] > 0) & (np.arange(n) >= 7) & np.isin(yr_all, list(yrs))
    ci = np.nonzero(cm)[0]
    ctl_ev = pd.DataFrame({"j": ci, "dir": 0, "band": -1, "A": ga["A_prev"][ci], "cprev": ga["c_prev"][ci]})
    deflist = task["defs"]
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = _cols()
    sim_s = 0.0
    for k, dd in enumerate(deflist):
        sg = build_signals(dd, ev, ctl_ev, u, u4, h4lo, h4cnt, h4last)
        if sg is None or not len(sg["start"]):
            continue
        order = np.argsort(sg["start"], kind="stable")
        sg = {kk: (v[order] if isinstance(v, np.ndarray) else v) for kk, v in sg.items()}
        funnel[k, 0] = len(sg["start"])
        t0 = time.perf_counter()
        uu = u if sg["unit"] == "d1" else u4
        res = KW.run_w(uu.o, uu.h, uu.l, uu.c, uu.sp, uu.ok, sg["start"], sg["fillp"], sg["nt"], sg["A"], sg["maxb"])
        sim_s += time.perf_counter() - t0
        funnel[k, 1] = len(sg["start"])
        funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
        _append(cols, dd, k, res, uu.t, None, sg["A"], uu.comm, uu.o, uu.h, uu.l, uu.c)
    out = {kk: (np.concatenate(v) if v else np.zeros(0)) for kk, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **out)
    # opening effect (real-cost pass only has meaning; the numbers do not depend on costs) and the H4-to-D1 mapping check
    extra = {}
    if u4 is not None and not task.get("zero_cost"):
        okd = years_ok & (np.arange(n) >= 7) & np.isfinite(ga["A_prev"]) & (ga["A_prev"] > 0) & (h4cnt > 0)
        di = np.nonzero(okd)[0]
        f = h4lo[di]
        move = (u4.c[f] - u.o[di]) / ga["A_prev"][di]
        kind = np.where((ga["dir"][di] == -1) & (ga["band"][di] == 3), 3, np.where((ga["dir"][di] == -1) & (ga["band"][di] == 4), 4,
                        np.where(ga["dir"][di] == 0, 0, -1)))
        same_open = np.isclose(u4.o[f], u.o[di], rtol=1e-9, atol=0.0)
        same_close = np.isclose(u4.c[h4last[di]], u.c[di], rtol=1e-9, atol=0.0)
        extra = {"t": u.t[di], "kind": kind, "move": move, "same_open": same_open, "same_close": same_close, "n_h4": h4cnt[di]}
        np.savez(d / (name + ".open.npz"), **extra)
    ytab = ytab.assign(symbol=row["symbol"], tf="D1", track=track, group=group)
    return {"errors": h4_err, "name": name, "years": ytab.to_dict("records"), "has_h4": u4 is not None,
            "info": {"tf": "D1", "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(n), "has_h4": u4 is not None,
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_trades": int(len(out["r"])), "sim_seconds": sim_s}}


def cell_stats_worker(task: dict) -> dict:
    track, group = task["track"], task["group"]
    cr = CellRaw(task["raw"], "D1", track, group, task["names"])
    bnd, share, how = __import__("research.p3_search.harness", fromlist=["x"]).cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, trades = [], [], [], []
    for k, dd in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        vid = variant_id(dd, "D1", track, group)
        head = {"tf": "D1", "track": track, "group": group, "cell": cell, "setup": "GAPW-" + dd[0], "filter": dd[0], "exit": dd[1], "variant_id": vid, "d": k}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": stats_pf(rr),
                    "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]), **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
        if len(rr):
            trades.append(pd.DataFrame({"cell": cell, "track": track, "group": group, "d": k, "t_entry": a["t_entry"], "r": rr, "inst": a["inst"], "part_A": a["t_entry"] < bnd}))
    openrows = []
    for nm in task["names"]:
        p = cr.dir / (nm + ".open.npz")
        if p.exists():
            with np.load(p) as z:
                openrows.append(pd.DataFrame({"t": z["t"], "kind": z["kind"], "move": z["move"], "same_open": z["same_open"], "same_close": z["same_close"]}))
    od = pd.concat(openrows, ignore_index=True) if openrows else pd.DataFrame(columns=["t", "kind", "move", "same_open", "same_close"])
    od["part_A"] = od["t"] < bnd
    od["cell"] = cell
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "trades": pd.concat(trades, ignore_index=True) if trades else pd.DataFrame(),
            "open": od, "info": {"tf": "D1", "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]), "boundary_epoch": int(bnd), "boundary_rule": how,
                                 "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def bench_def(dd):
    """Definition tuple for lib.bench_worker (long only; natural exit = target at the previous close; G1 = one bar)."""
    return ("FADE", dd[0], "any", "any", "G1")
