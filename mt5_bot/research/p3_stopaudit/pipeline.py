# -*- coding: utf-8 -*-
"""Workers of the stage-3j runner (stop audit). Phase 1 per instrument: base E1 trades (research.p3_indicators.kernel, net and at zero cost) and every
variant on exactly the same entries; compact trade files under raw/ (``.trades.npz`` net, ``.z.npz`` zero cost, ``.base.npz`` base-trade inputs of part 1).
Phase 2 per cell: statistics of every definition (the stage-3f layout, definitions = setup x filter x variant). Phase 3 per set (set 0 = the real base
trades, sets 1-20 = random entries): part 1. All random draws are plain numpy (no random-benchmark kernel is used)."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_indicators import signals as SI
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups import signals as SS
from research.p3_setups.sim import core, stats
from research.p3_setups.sim.pipeline import CellRaw, TRADE_KEYS, cell_dir, def_arrays, safe, stats_pf

from . import kernel as Q

STATUS_N = len(K.STATUS_NAMES)
VARS = list(Q.VARIANTS)
NV = len(VARS)
NAMES = {"S1": "EMA break and retest", "S2": "Fair value gap", "S3": "Order block", "S4": "Liquidity sweep (swing)", "S5": "Liquidity sweep (previous day)",
         "S6": "Sweep then fair value gap", "S7": "VWAP reversion (H1)", "S8": "VWAP trend pullback (H1)", "S9": "Exhaustion",
         "S10": "Session gap fill (H1)", "S11": "Support bounce", "S12": "Resistance break and retest", "S13": "Trend pullback", **SI.NAMES}
ALL_SETUPS = list(SS.SETUPS) + list(SI.SETUPS)
WINDOW = Q.MAX_BARS
SEED_P1 = 20261218
N_SETS_P1 = 20
DEPTHS = (1.25, 1.5, 2.0, 3.0)


def applicable(setup: str, tf: str, group: str) -> bool:
    return SS.applicable(setup, tf, group) if setup.startswith("S") else True


def base_definitions(tf: str, group: str) -> list:
    """(setup, filter) of the base E1 list of s3i (same as research.p3_mirror.pipeline.definitions)."""
    return [(s, f) for s in ALL_SETUPS if applicable(s, tf, group) for f in core.filters_for(tf)]


def definitions(tf: str, group: str) -> list:
    """(setup, filter, variant): definition index = base index * NV + variant index."""
    return [(s, f, v) for s, f in base_definitions(tf, group) for v in VARS]


def variant_id(setup, filt, ex, tf, track, group) -> str:
    return "%s-%s-%s-%s-%s:%s" % (setup, filt, ex, tf, track, group)


def variant_arrays(o, h, l, c, sp, side, i_ent, fill, dd, etype):
    """Every variant on the base trades. Arrays of shape (m, NV): code, k_exit, exit_px, reason, risk, tgt."""
    m = len(side)
    code = np.zeros((m, NV), np.int64)
    kx = np.zeros((m, NV), np.int64)
    xpx = np.zeros((m, NV))
    rs = np.zeros((m, NV), np.int64)
    risk = np.zeros((m, NV))
    tgt = np.zeros((m, NV))
    kmult = np.array([Q.SPEC[v][0] for v in VARS], np.float64)
    tmode = np.array([Q.SPEC[v][1] for v in VARS], np.int64)
    Q.variants(o, h, l, c, sp, np.ascontiguousarray(side, np.int64), np.ascontiguousarray(i_ent, np.int64), np.ascontiguousarray(fill, np.float64),
               np.ascontiguousarray(dd, np.float64), np.ascontiguousarray(etype != K.ET_MARKET), np.ascontiguousarray(etype == K.ET_STOP), kmult, tmode,
               Q.MAX_BARS, code, kx, xpx, rs, risk, tgt)
    return code, kx, xpx, rs, risk, tgt


def _cols():
    return {k: [] for k in TRADE_KEYS}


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
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    bdefs = task["bdefs"]
    bidx = {x: k for k, x in enumerate(bdefs)}
    nd = len(bdefs) * NV
    funnel = np.zeros((nd, 2 + STATUS_N), np.int64)
    overlap = np.zeros((len(bdefs), NV), np.int64)
    ntr = np.zeros(len(bdefs), np.int64)
    sets = {k: _cols() for k in ("n", "z")}
    base = {k: [] for k in ("bd", "side", "i_ent", "fill", "dd", "etype", "stop_a", "t_ent")}
    errors = []
    sim_s = 0.0
    zsp = np.zeros_like(u.sp)
    mism = 0
    for setup in dict.fromkeys(s for s, _ in bdefs):
        try:
            sig = SS.build(u.frame, tf, setup) if setup.startswith("S") else SI.build(u.frame, tf, setup)
            if len(sig):
                K.signal_arrays(sig)
        except Exception as e:                        # noqa: BLE001 - recorded, setup skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        for filt in core.filters_for(tf):
            kb = bidx[(setup, filt)]
            sf = core.apply_filter(sig, filt, tf)
            sa = K.signal_arrays(sf)
            t0 = time.perf_counter()
            for zero in (False, True):
                sp = zsp if zero else u.sp
                comm = 0.0 if zero else u.comm
                orr = K.run_arrays(u.o, u.h, u.l, u.c, sp, u.ok, swh, swl, sa, K.EXITS["E1"])
                tk = np.nonzero(orr.status == core.ST_OK)[0]
                nin = np.bincount(orr.status, minlength=STATUS_N)
                if not zero:
                    for v in range(NV):
                        funnel[kb * NV + v, 0], funnel[kb * NV + v, 1] = len(sig), len(sf)
                        funnel[kb * NV + v, 2:] = nin
                if not len(tk):
                    continue
                side = sa["side"][tk]
                i_ent, fill, dd = orr.i_ent[tk], orr.fill[tk], orr.dist[tk]
                etype = sa["etype"][tk]
                A_ = sa["A"][tk]
                code, kx, xpx, rs, risk, tgt = variant_arrays(u.o, u.h, u.l, u.c, sp, side, i_ent, fill, dd, etype)
                # E1 through the variant kernel must be the base trade
                mism += int(((code[:, 0] != 0) | (kx[:, 0] != orr.i_exit[tk]) | (np.abs(xpx[:, 0] - orr.exit_px[tk]) > 1e-9 * np.abs(orr.exit_px[tk]) + 1e-12)).sum())
                for v in range(NV):
                    okv = code[:, v] == 0
                    if not zero:
                        funnel[kb * NV + v, 2 + core.ST_INCOMPLETE] += int((~okv).sum())
                    if not okv.any():
                        continue
                    x = np.nonzero(okv)[0]
                    rk = risk[x, v]
                    g = side[x] * (xpx[x, v] - fill[x]) / rk
                    cols = sets["z" if zero else "n"]
                    kd = kb * NV + v
                    cols["d"].append(np.full(len(x), kd, np.int16))
                    cols["side"].append(side[x].astype(np.int8))
                    cols["i_entry"].append(i_ent[x].astype(np.int32))
                    cols["t_entry"].append(u.t[i_ent[x]])
                    cols["t_exit"].append(u.t[kx[x, v]])
                    cols["r"].append((g - comm / rk))
                    cols["r_gross"].append(g.astype(np.float32))
                    cols["stop_a"].append((rk / A_[x]).astype(np.float32))
                    cols["tgt_a"].append((np.abs(tgt[x, v] - fill[x]) / A_[x]).astype(np.float32))
                    cols["floor"].append(orr.floored[tk][x])
                    cols["reason"].append(rs[x, v].astype(np.int8))
                    cols["bars"].append((kx[x, v] - i_ent[x] + 1).astype(np.int16))
                    cols["etype"].append(etype[x].astype(np.int8))
                if not zero:
                    ntr[kb] += len(tk)
                    nxt = np.append(i_ent[1:], np.iinfo(np.int64).max)
                    for v in range(NV):
                        overlap[kb, v] += int(((code[:, v] == 0) & (kx[:, v] >= nxt)).sum())
                    base["bd"].append(np.full(len(tk), kb, np.int16))
                    base["side"].append(side.astype(np.int8))
                    base["i_ent"].append(i_ent.astype(np.int64))
                    base["fill"].append(fill)
                    base["dd"].append(dd)
                    base["etype"].append(etype.astype(np.int8))
                    base["stop_a"].append((dd / A_).astype(np.float32))
                    base["t_ent"].append(u.t[i_ent])
            sim_s += time.perf_counter() - t0

    def fin(cols):
        out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
        out["d"] = out["d"].astype(np.int16)
        return out

    np.savez(d / (name + ".trades.npz"), funnel=funnel, **fin(sets["n"]))
    np.savez(d / (name + ".z.npz"), **fin(sets["z"]))
    b = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in base.items()}
    np.savez(d / (name + ".base.npz"), overlap=overlap, ntr=ntr, **b)
    return {"errors": errors, "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"],
                                       "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_entry_fail_bars": int(u.n_fail),
                                       "comm_known": bool(u.known_comm), "n_base_trades": int(ntr.sum()), "e1_mismatch": int(mism), "sim_seconds": sim_s,
                                       "broken_bar_rule": str(u.frame.attrs.get("broken_bar_rule")), "broken_bars": int(u.frame.attrs.get("broken_bars", 0) or 0),
                                       "broken_bars_lost": int(u.frame.attrs.get("broken_bars_lost", 0) or 0)},
            "name": name}


def cell_stats_worker(task: dict) -> dict:
    """The stage-3f statistics worker on the definition list setup x filter x variant."""
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows = [], [], []
    for k, (setup, filt, ex) in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": setup, "filter": filt, "exit": ex,
                "variant_id": variant_id(setup, filt, ex, tf, track, group)}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(K.STATUS_NAMES)}})
    ntr = 0
    ovv = np.zeros(NV, np.int64)
    for nm in task["names"]:
        with np.load(cr.dir / (nm + ".base.npz")) as z:
            ovv += z["overlap"].sum(axis=0)
            ntr += int(z["ntr"].sum())
    return {"rows": rows, "reg": reg, "funnel": funnel_rows,
            "overlap": [{"tf": tf, "cell": cell, "variant": v, "n_base_trades": ntr, "n_overlap_next_entry": int(ovv[i])} for i, v in enumerate(VARS)],
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def _load(dir_, names, suffix):
    parts = {k: [] for k in TRADE_KEYS}
    for nm in names:
        with np.load(dir_ / (nm + suffix)) as z:
            for k in TRADE_KEYS:
                parts[k].append(z[k])
    return {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}


def compare_worker(task: dict) -> dict:
    """Per cell, definition (setup, filter, variant), kind (net / zero cost) and part (A / B / all): trade count, wins, sum of winning R, losses, sum
    of losing R, sum of R, worst single trade (minimum R), sum of bars. R is always on the variant's own risk (N0: the original stop distance)."""
    d = cell_dir(task["raw"], task["tf"], task["track"], task["group"])
    bnd = int(task["boundary"])
    rows = []
    for kind, suf in (("net", ".trades.npz"), ("zero", ".z.npz")):
        a = _load(d, task["names"], suf)
        order = np.argsort(a["d"], kind="stable")
        dd = a["d"][order]
        r_all, te_all, bars_all = a["r"][order].astype(np.float64), a["t_entry"][order], a["bars"][order]
        for k, (setup, filt, ex) in enumerate(task["defs"]):
            lo, hi = np.searchsorted(dd, [k, k + 1])
            r, te, bars = r_all[lo:hi], te_all[lo:hi], bars_all[lo:hi]
            for part, pm in (("A", te < bnd), ("B", te >= bnd), ("all", np.ones(len(te), bool))):
                x = r[pm]
                w, ls = x[x > 0], x[x < 0]
                rows.append({"tf": task["tf"], "track": task["track"], "group": task["group"], "setup": setup, "filter": filt, "exit": ex, "kind": kind,
                             "part": part, "n": int(len(x)), "n_win": int(len(w)), "sum_win": float(w.sum()), "n_loss": int(len(ls)),
                             "sum_loss": float(ls.sum()), "sum_r": float(x.sum()), "min_r": float(x.min()) if len(x) else np.nan,
                             "sum_bars": float(bars[pm].sum())})
    return {"rows": rows}


# ------------------------------------------------------------------------------------------
# part 1
# ------------------------------------------------------------------------------------------
def _audit(o, h, l, c, sp, side, start, fill, dd, lim_first, stop_ent):
    m = len(side)
    ok = np.zeros(m, np.bool_)
    stopped = np.zeros(m, np.bool_)
    right = np.zeros(m, np.bool_)
    depth = np.zeros(m)
    mfe = np.zeros(m)
    mae = np.zeros(m)
    reason = np.zeros(m, np.int64)
    kx = np.zeros(m, np.int64)
    xpx = np.zeros(m)
    Q.audit(o, h, l, c, sp, np.ascontiguousarray(side, np.int64), np.ascontiguousarray(start, np.int64), np.ascontiguousarray(fill, np.float64),
            np.ascontiguousarray(dd, np.float64), np.ascontiguousarray(lim_first, np.bool_), np.ascontiguousarray(stop_ent, np.bool_), WINDOW,
            ok, stopped, right, depth, mfe, mae, reason, kx, xpx)
    return {"ok": ok, "stopped": stopped, "right": right, "depth": depth, "mfe": mfe, "mae": mae, "reason": reason, "kx": kx, "xpx": xpx}


def random_entries(u, side, stop_a, part, bnd, rng):
    """One random market entry per real trade: same instrument, same side, same stop distance in A (the real trade's own), a bar drawn uniformly
    from the eligible bars of the same part (A / B by entry time against the cell boundary). Eligible = entry bar j >= 1, D-035 hour test passed, A at
    the signal bar j - 1 positive and finite, the whole 64-bar window inside the data. Returns (start, fill, dd, valid)."""
    n = len(u["t"])
    j = np.arange(n)
    el = np.zeros(n, bool)
    el[1:] = u["ok"][1:] & np.isfinite(u["A"][:-1]) & (u["A"][:-1] > 0)
    el &= j + WINDOW - 1 <= n - 1
    partb = u["t"] >= bnd
    pools = (np.nonzero(el & ~partb)[0], np.nonzero(el & partb)[0])
    m = len(side)
    start = np.zeros(m, np.int64)
    valid = np.zeros(m, bool)
    for p in (0, 1):
        sel = np.nonzero(part == p)[0]
        if len(sel) and len(pools[p]):
            start[sel] = pools[p][rng.integers(0, len(pools[p]), len(sel))]
            valid[sel] = True
    fill = np.where(side > 0, u["o"][start] + u["sp"][start], u["o"][start])
    dd = stop_a * u["A"][np.maximum(start - 1, 0)]
    return start, fill, dd, valid


def part1_worker(task: dict) -> dict:
    """Set ``task['set']`` of part 1 over all cells: set 0 = the real base trades, sets 1.. = random entries. Returns per level and part the counts and
    quantiles (exact, computed on the pooled per-trade arrays of this set)."""
    core.warmup()
    s = int(task["set"])
    cols = {k: [] for k in ("cell", "bdef", "part", "ok", "stopped", "right", "depth", "mfe", "mae", "reason", "kx", "xpx")}
    n_invalid = 0
    for ci, cell in enumerate(task["cells"]):
        d = cell_dir(task["raw"], cell["tf"], cell["track"], cell["group"])
        bnd = int(cell["boundary"])
        for ii, nm in enumerate(cell["names"]):
            with np.load(d / (nm + ".unit.npz")) as z:
                u = {k: z[k] for k in ("t", "o", "h", "l", "c", "A", "sp", "ok")}
            with np.load(d / (nm + ".base.npz")) as z:
                b = {k: z[k] for k in ("bd", "side", "i_ent", "fill", "dd", "etype", "stop_a", "t_ent")}
            m = len(b["side"])
            if m == 0:
                continue
            part = (b["t_ent"] >= bnd).astype(np.int64)
            o, h, l, c, sp = (np.ascontiguousarray(u[k], np.float64) for k in ("o", "h", "l", "c", "sp"))
            if s == 0:
                r = _audit(o, h, l, c, sp, b["side"], b["i_ent"], b["fill"], b["dd"], b["etype"] != K.ET_MARKET, b["etype"] == K.ET_STOP)
                bd = b["bd"]
                pt = part
            else:
                rng = np.random.default_rng([SEED_P1, s, ci, ii])
                start, fill, dd, valid = random_entries(u, b["side"], b["stop_a"].astype(np.float64), part, bnd, rng)
                n_invalid += int((~valid).sum())
                r = _audit(o, h, l, c, sp, b["side"], start, fill, dd, np.zeros(m, bool), np.zeros(m, bool))
                r["ok"] &= valid
                bd, pt = b["bd"], part
            cols["cell"].append(np.full(m, ci, np.int16))
            cols["bdef"].append(bd.astype(np.int16))
            cols["part"].append(pt.astype(np.int8))
            for k in ("ok", "stopped", "right", "depth", "mfe", "mae", "reason", "kx", "xpx"):
                cols[k].append(r[k].astype(np.float32) if k in ("depth", "mfe", "mae") else r[k])
    a = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    return {"set": s, "rows": level_rows(a, task["cells"], task["cell_defs"], s), "n_trades": int(len(a["ok"])), "n_invalid": n_invalid}


LEVELS = {"cell": ["tf", "cell", "setup", "filter"], "tf_setup": ["tf", "setup", "filter"], "setup": ["setup", "filter"], "tf": ["tf", "filter"], "all": ["filter"]}


def level_rows(a: dict, cells: list, cell_defs: list, s: int) -> list:
    """Counts and quantiles per level and part (A, B, all) for one set. ``cell_defs[ci]`` is the base definition list (setup, filter) of cell ci.
    Integer codes are used for the keys (memory), mapped back to text at the end."""
    n = len(a["ok"])
    if n == 0:
        return []
    tfs = sorted({c["tf"] for c in cells})
    cell_names = ["%s:%s" % (c["track"], c["group"]) for c in cells]
    setups = sorted({x[0] for cd in cell_defs for x in cd})
    filts = sorted({x[1] for cd in cell_defs for x in cd})
    maxb = max(len(x) for x in cell_defs)
    setup_tab = np.full((len(cells), maxb), -1, np.int16)
    filt_tab = np.full((len(cells), maxb), -1, np.int16)
    for i, cd in enumerate(cell_defs):
        for j, (st, ft) in enumerate(cd):
            setup_tab[i, j], filt_tab[i, j] = setups.index(st), filts.index(ft)
    ci, bi = a["cell"].astype(np.int64), a["bdef"].astype(np.int64)
    cell_tf = np.array([tfs.index(c["tf"]) for c in cells], np.int8)
    df = pd.DataFrame({"tf": cell_tf[ci], "cell": a["cell"], "setup": setup_tab[ci, bi], "filter": filt_tab[ci, bi], "part": a["part"],
                       "ok": a["ok"].astype(bool), "stopped": a["stopped"].astype(bool) & a["ok"].astype(bool),
                       "right": a["right"].astype(bool) & a["ok"].astype(bool), "depth": a["depth"], "mfe": a["mfe"], "mae": a["mae"]})
    df = pd.concat([df, df.assign(part=np.int8(2))], ignore_index=True)           # part code 0 = A, 1 = B, 2 = all
    for dpt in DEPTHS:
        df["d%g" % dpt] = df["right"] & (df["depth"] <= dpt)
    df["incomplete"] = ~df["ok"]
    out = []
    for lev, keys in LEVELS.items():
        gk = keys + ["part"]
        agg = df.groupby(gk, sort=True).agg(n_trades=("ok", "size"), n_incomplete=("incomplete", "sum"), n_complete=("ok", "sum"), n_stopped=("stopped", "sum"),
                                            n_right=("right", "sum"), **{"n_depth_%g" % d_: ("d%g" % d_, "sum") for d_ in DEPTHS})
        dk = df[df["ok"]]
        qs = dk.groupby(gk, sort=True)[["mfe", "mae"]].quantile([0.25, 0.5, 0.75]).unstack(-1)
        qs.columns = ["%s_q%02d" % (c_, int(round(q * 100))) for c_, q in qs.columns]
        g = agg.join(qs).reset_index()
        if "tf" in g:
            g["tf"] = [tfs[i] for i in g["tf"]]
        if "cell" in g:
            g["cell"] = [cell_names[i] for i in g["cell"]]
        if "setup" in g:
            g["setup"] = [setups[i] for i in g["setup"]]
        g["filter"] = [filts[i] for i in g["filter"]]
        g["part"] = [("A", "B", "all")[i] for i in g["part"]]
        g.insert(0, "level", lev)
        g.insert(1, "set", s)
        out.append(g)
    res = pd.concat(out, ignore_index=True)
    return res.to_dict("records")


# ------------------------------------------------------------------------------------------
# details of part-A passers (net and zero cost, per instrument, per year) and the random benchmark
# ------------------------------------------------------------------------------------------
def _load_inst(dir_, names, suffix):
    parts = {k: [] for k in TRADE_KEYS + ("inst",)}
    for ii, nm in enumerate(names):
        with np.load(dir_ / (nm + suffix)) as z:
            for k in TRADE_KEYS:
                parts[k].append(z[k])
            parts["inst"].append(np.full(len(z["d"]), ii, np.int32))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}
    order = np.argsort(out["d"], kind="stable")
    return {k: v[order] for k, v in out.items()}


def _sub(a, k):
    lo, hi = np.searchsorted(a["d"], [k, k + 1])
    return {kk: v[lo:hi] for kk, v in a.items()}


def detail_worker(task: dict) -> dict:
    """Per part-A passer of a cell: per part (A, B) trades, win rate, average win / loss, mean R net and at zero cost; per instrument and per calendar year the
    number of trades and sums of R (net and zero cost)."""
    d = cell_dir(task["raw"], task["tf"], task["track"], task["group"])
    bnd = int(task["boundary"])
    an, az = _load_inst(d, task["names"], ".trades.npz"), _load_inst(d, task["names"], ".z.npz")
    stat_rows, inst_rows, year_rows = [], [], []
    for it in task["items"]:
        k = it["def_id"]
        x, z = _sub(an, k), _sub(az, k)
        for part, fx, fz in (("A", x["t_entry"] < bnd, z["t_entry"] < bnd), ("B", x["t_entry"] >= bnd, z["t_entry"] >= bnd)):
            r, rz = x["r"][fx].astype(np.float64), z["r"][fz].astype(np.float64)
            w, ls = r[r > 0], r[r < 0]
            stat_rows.append({"variant_id": it["variant_id"], "part": part, "n": int(len(r)), "win_rate": float((r > 0).mean()) if len(r) else np.nan,
                              "avg_win": float(w.mean()) if len(w) else np.nan, "avg_loss": float(ls.mean()) if len(ls) else np.nan,
                              "mean_r_net": float(r.mean()) if len(r) else np.nan, "n_zero": int(len(rz)), "mean_r_zero": float(rz.mean()) if len(rz) else np.nan,
                              "win_rate_zero": float((rz > 0).mean()) if len(rz) else np.nan})
        if it.get("survivor"):
            yr = pd.to_datetime(x["t_entry"], unit="s").year.to_numpy()
            yz = pd.to_datetime(z["t_entry"], unit="s").year.to_numpy()
            for ii, nm in enumerate(task["names"]):
                for part, fx in (("A", x["t_entry"] < bnd), ("B", x["t_entry"] >= bnd)):
                    m = (x["inst"] == ii) & fx
                    inst_rows.append({"variant_id": it["variant_id"], "instrument": nm.split("_", 1)[1], "part": part, "n": int(m.sum()), "sum_r_net": float(x["r"][m].sum())})
            for y in sorted(set(yr.tolist())):
                m, mz = yr == y, yz == y
                year_rows.append({"variant_id": it["variant_id"], "year": int(y), "part": "A" if (x["t_entry"][m] < bnd).all() else ("B" if (x["t_entry"][m] >= bnd).all() else "A+B"),
                                  "n": int(m.sum()), "sum_r_net": float(x["r"][m].sum()), "n_zero": int(mz.sum()), "sum_r_zero": float(z["r"][mz].sum())})
    return {"stats": stat_rows, "inst": inst_rows, "year": year_rows}


def bench_worker(task: dict) -> dict:
    """Section 3c random benchmark of part-A passers: market entries at random bars, side mix of the real trades, the definition's own realised stop and target
    distances in A (drawn together), at most 64 bars, same costs; exit = natural target with the variant's own stop (K.EXITS['EM']). 500 sets."""
    from research.p3_indicators import randbench
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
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
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()), "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, K.EXITS["EM"], ec_k=None, n_sets=task["n_sets"], seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
