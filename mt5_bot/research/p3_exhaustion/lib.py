# -*- coding: utf-8 -*-
"""Definitions and workers of the S15 run (programme v1.21 s3p): stretch (D2, D3) x volume (V0, V1) x entry (N0-N3) x exit (TM, E1, E2, E3) x
filter (none, trend) = 128 per cell, all counted. Same machinery as the context run (cells, loader, costs, statistics, benchmark)."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_exhaustion import kernel as KX
from research.p3_exhaustion import signals as SG
from research.p3_m15 import common as M
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.signals import api as SA
from research.p3_setups.sim import core, randbench, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, CellRaw, cell_dir, def_arrays, safe, stats_pf

STRETCHES, VOLS, ENTRIES, EXITS, FILTERS = ("D2", "D3"), ("V0", "V1"), SG.ENTRIES, ("TM", "E1", "E2", "E3"), ("none", "trend")
STATUS_N = len(KX.STATUS_NAMES)
EXIT_TEXT = {"TM": "target at the EMA20 of the last closed bar before the entry (fixed), at most 32 bars, skipped under 0.5 R",
             "E1": "target 2 R, at most 64 bars", "E2": "target 3 R, break-even stop after a 1 R close, at most 64 bars",
             "E3": "swing trail 0.25 A, at most 256 bars"}
ENTRY_TEXT = {"N0": "next open after X", "N1": "buy stop high X + 0.1 A, 3 bars, cancelled after a trade below low X",
              "N2": "close above high X + 0.1 A within 3 bars, no break of low X, next open",
              "N3": "after N2, limit at high X for 6 bars, cancelled by a trade below low X"}
COMMON_TEXT = ("S15 confirmed exhaustion (programme v1.21 s3p) | D-046, M15 history rule, D-034 unit loading, D-035 spread test, effective spread + "
               "published commission, no financing | stop low X - 0.25 A, floor 0.5 A, skip beyond 4 A from the entry reference | cm-mt5-0.1")
BENCH_EXITS = {"TM": core.ExitSpec("TM", max_bars=KX.TM_MAX_BARS, natural=True), **{k: core.EXITS[k] for k in ("E1", "E2", "E3")}}


def definitions() -> list:
    """[(stretch, vol, entry, filter, exit)] in a fixed order; the index is the definition id inside a cell."""
    return [(d, v, n, f, e) for d in STRETCHES for v in VOLS for n in ENTRIES for f in FILTERS for e in EXITS]


def filt_label(d, v, n, f) -> str:
    return "%s-%s-%s-%s" % (d, v, n, f)


def variant_id(d, v, n, f, ex, tf, track, group) -> str:
    return "S15-%s-%s-%s-%s-%s-%s-%s:%s" % (d, v, n, f, ex, tf, track, group)


def rules_text(d, v, n, f, ex) -> str:
    st = "stretch EMA20 - low >= %d A" % (2 if d == "D2" else 3)
    vol = "no volume condition" if v == "V0" else "tick volume >= 2 x mean of the 20 bars before X"
    return "S3p S15 | %s | candle: range >= 1.5 A, 20-bar low, close in upper half | %s | entry %s: %s | filter %s | exit %s: %s | %s" % (
        st, vol, n, ENTRY_TEXT[n], "none" if f == "none" else "higher-timeframe trend", ex, EXIT_TEXT[ex], COMMON_TEXT)


def select(sig: pd.DataFrame, d, v, n, f) -> pd.DataFrame:
    if not len(sig):
        return sig
    m = (sig["entry"] == n).to_numpy().copy()
    if d == "D3":
        m &= sig["d3"].to_numpy(bool)
    if v == "V1":
        m &= sig["v1"].to_numpy(bool)
    if f == "trend":
        m &= sig["trend_ok"].to_numpy(bool)
    return sig[m]


def instrument_arrays(u, tf, up_dn):
    """(sig, ema20, A) of one unit."""
    frame = u.frame
    ema20 = pd.Series(frame["close"].to_numpy(np.float64)).ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()
    if up_dn is None:
        x = SA._inputs_cached(frame, tf)
        up, dn = x.trend_long, x.trend_short
    else:
        up, dn = up_dn
    return SG.build(frame, u.A, ema20, up, dn), ema20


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
    if task.get("zero_cost"):
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    try:
        sig, ema20 = instrument_arrays(u, tf, up_dn)
        if not task.get("zero_cost"):
            ev = SG.descriptive_events(u.frame, u.A, ema20)
            np.savez(d / (name + ".desc.npz"), t=ev["t"].to_numpy(np.int64), side=ev["side"].to_numpy(np.int8),
                     group=(ev["group"] == "X").to_numpy(bool), hold3=ev["hold3"].to_numpy(bool), hold32=ev["hold32"].to_numpy(bool),
                     mean_before_break=ev["mean_before_break"].to_numpy(bool), n2=ev["n2"].to_numpy(bool))
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                            "error": "signals: %s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    cache = {}
    for k, (dd, vv, nn, ff, ex) in enumerate(deflist):
        key = (dd, vv, nn, ff)
        if key not in cache:
            sf = select(sig, dd, vv, nn, ff)
            cache[key] = (sf, KX.signal_arrays(sf) if len(sf) else None)
        sf, sa = cache[key]
        funnel[k, 0] = int((sig["entry"] == nn).sum()) if len(sig) else 0
        funnel[k, 1] = len(sf)
        if sa is None:
            continue
        t0 = time.perf_counter()
        res = KX.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, ema20, sa, ex)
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
    return {"errors": [], "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm),
                     "n_trades": int(len(out["r"])), "sim_seconds": sim_s, "signals_processed": int(sig_proc), "definition_runs": int(n_runs)}}


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, wl = [], [], [], []
    for k, (dd, vv, nn, ff, ex) in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        vid = variant_id(dd, vv, nn, ff, ex, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": "S15", "filter": filt_label(dd, vv, nn, ff), "exit": ex,
                "variant_id": vid}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(KX.STATUS_NAMES)}})
        for part, m in (("A", a["t_entry"] < bnd), ("B", a["t_entry"] >= bnd)):
            x = rr[m]
            wl.append({"variant_id": vid, "part": part, "n_pos": int((x > 0).sum()), "sum_pos": float(x[x > 0].sum()),
                       "n_neg": int((x < 0).sum()), "sum_neg": float(x[x < 0].sum())})
    desc = []
    ev = {"t": [], "group": [], "hold3": [], "hold32": [], "mean_before_break": [], "n2": []}
    for nm in task["names"]:
        try:
            with np.load(cr.dir / (nm + ".desc.npz")) as z:
                for kk in ev:
                    ev[kk].append(z[kk])
        except FileNotFoundError:
            pass
    if ev["t"]:
        e = {k: np.concatenate(v) for k, v in ev.items()}
        for part, m in (("A", e["t"] < bnd), ("B", e["t"] >= bnd)):
            for grp, gm in (("X", e["group"]), ("comparison", ~e["group"])):
                s = m & gm
                nn_ = int(s.sum())
                desc.append({"tf": tf, "track": track, "group": group, "cell": cell, "part": part, "candles": grp, "n": nn_,
                             "hold3": int(e["hold3"][s].sum()), "hold32": int(e["hold32"][s].sum()),
                             "mean_before_break": int(e["mean_before_break"][s].sum()), "n2": int(e["n2"][s].sum())})
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "wl": wl, "desc": desc,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def bench_worker(task: dict) -> dict:
    """Random benchmark of part-A passers (500 sets, the s3c routine); TM runs as a natural-target exit with the realised target distances."""
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"])
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = def_arrays(allt, k)
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd = a["side"][m]
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()),
                         "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, BENCH_EXITS[p["exit"]], n_sets=task["n_sets"],
                                     seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
