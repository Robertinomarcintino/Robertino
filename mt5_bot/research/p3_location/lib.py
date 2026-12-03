# -*- coding: utf-8 -*-
"""Workers of the location-map run (programme v1.22 s3q). PART A ONLY: every instrument series is cut at the cell's A/B boundary right after loading
(``cut_unit``) and ``assert_part_a`` is called before any statistic; part-B bars never reach a feature, a signal, a trade or a table."""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_exhaustion import kernel as KX
from research.p3_exhaustion import lib as XL
from research.p3_exhaustion import signals as SG
from research.p3_location import features as F
from research.p3_context import s14 as S14
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups import signals as SS
from research.p3_setups.sim import core
from research.p3_setups.sim.pipeline import cell_dir, safe

S15_ENTRIES = ("N0", "N2", "N3")
S15_EXITS = ("E1", "TM")
BASES = tuple("S15-%s-%s" % (n, e) for n in S15_ENTRIES for e in S15_EXITS) + ("S14-E1", "S4-E1", "S11-E1")
NF = len(F.FEATURES)
SETS = [(f,) for f in F.FEATURES] + list(F.PAIRS)          # 6 single sets + 3 pair sets
SET_CODES = 16
TRADE_COLS = ["base", "side", "i_map", "t_entry", "r"] + ["c_" + f for f in F.FEATURES]


def assert_part_a(t, boundary: int, what: str = "series") -> None:
    t = np.asarray(t, np.int64)
    if len(t) and int(t.max()) >= int(boundary):
        raise AssertionError("part-B bar in %s: time %d >= boundary %d" % (what, int(t.max()), int(boundary)))


def cut_unit(u, boundary: int):
    """Unit restricted to bars before the boundary (part A). Everything that follows sees only these bars."""
    n = int(np.searchsorted(u.t, boundary, side="left"))
    kw = {}
    for f in dataclasses.fields(u):
        v = getattr(u, f.name)
        if f.name == "frame":
            kw[f.name] = v.iloc[:n].reset_index(drop=True) if v is not None else None
        elif isinstance(v, np.ndarray) and len(v) == len(u.t):
            kw[f.name] = v[:n]
    return dataclasses.replace(u, **kw)


def cut_htf(d: pd.DataFrame, boundary: int) -> pd.DataFrame:
    return d[d["time"] < boundary].reset_index(drop=True)


def times_worker(task: dict) -> dict:
    """Phase 0: bar times of one prepared unit (the cell boundary is a calendar rule on bar times; no prices leave this function)."""
    st, _ = C.cost_tables()
    u = V.prep_unit(task["row"], task["tf"], st)
    return {"t": u.t.copy()}


def map_classes(u, d1: pd.DataFrame, tf: str) -> tuple:
    """Class arrays of the long and the short reading for every bar of the (cut) unit."""
    if tf == "D1":
        htf, kind = F.weekly_bars(u.frame[["time", "open", "high", "low", "close"]]), "W1"
    else:
        htf, kind = d1[["time", "open", "high", "low", "close"]], "D1"
    return F.bar_classes({"t": u.t, "h": u.h, "l": u.l, "c": u.c, "A": u.A}, htf, kind)


def control_sums(cl_long, cl_short, c, A) -> dict:
    """Per set x code: n, sum and sum of squares of the forward 32-bar move in A (long reading: +move, short reading: -move)."""
    mv = F.forward_move(c, A)
    fin = np.isfinite(mv)
    out = {}
    for side, cl, sgn in (("long", cl_long, 1.0), ("short", cl_short, -1.0)):
        n = np.zeros((len(SETS), SET_CODES))
        s = np.zeros_like(n)
        q = np.zeros_like(n)
        for si, st in enumerate(SETS):
            code = cl[st[0]].astype(np.int64) if len(st) == 1 else F.pair_code(cl[st[0]], cl[st[1]], 3)
            m = fin & (code >= 0)
            x = sgn * mv[m]
            cd = code[m]
            n[si] = np.bincount(cd, minlength=SET_CODES)[:SET_CODES]
            s[si] = np.bincount(cd, x, SET_CODES)[:SET_CODES]
            q[si] = np.bincount(cd, x * x, SET_CODES)[:SET_CODES]
        out[side] = (n, s, q)
    return out


def _rows(base_id, side, i_map, t, r, cl_long, cl_short):
    side = np.asarray(side)
    d = {"base": np.full(len(r), base_id, np.int8), "side": side.astype(np.int8), "i_map": np.asarray(i_map, np.int64), "t_entry": np.asarray(t, np.int64),
         "r": np.asarray(r, np.float64)}
    for f in F.FEATURES:
        d["c_" + f] = np.where(side > 0, cl_long[f][i_map], cl_short[f][i_map]).astype(np.int8)
    return d


def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row, bnd = task["tf"], task["track"], task["group"], task["row"], int(task["boundary"])
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    try:
        u0 = V.prep_unit(row, tf, st)
        u = cut_unit(u0, bnd)                                         # PART A ONLY from here on
        del u0
        assert_part_a(u.t, bnd, "signal series")
        if len(u.t) < 120:
            return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "fewer than 120 part-A bars"}], "name": None, "info": {}}
        d1 = None
        if tf != "D1":
            d1 = cut_htf(H.load_unit(row["file_name"], "D1"), bnd)
            assert_part_a(d1["time"], bnd, "HTF series")
        cl_long, cl_short = map_classes(u, d1, tf)
        ctl = control_sums(cl_long, cl_short, u.c, u.A)
        swh, swl = core.swing_known(u.h, u.l)
        sigs = {}
        s15, ema20 = XL.instrument_arrays(u, tf, None)
        for n in S15_ENTRIES:
            sigs[n] = XL.select(s15, "D2", "V0", n, "none")
        for b in ("S14", "S4", "S11"):
            sigs[b] = S14.build(u.frame, tf) if b == "S14" else SS.build(u.frame, tf, b)
        ev = SG.descriptive_events(u.frame, u.A, ema20)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    n_trades = {}
    for pas in ("net", "zero"):
        sp = u.sp if pas == "net" else np.zeros_like(u.sp)
        comm = u.comm if pas == "net" else 0.0
        parts = []
        for bi, b in enumerate(BASES):
            if b.startswith("S15"):
                _, n, ex = b.split("-")
                sf = sigs[n]
                if not len(sf):
                    continue
                sa = KX.signal_arrays(sf)
                res = KX.run_arrays(u.o, u.h, u.l, u.c, sp, u.ok, swh, swl, ema20, sa, ex)
                imap = sf["x_idx"].to_numpy(np.int64)
            else:
                sf = sigs[b.split("-")[0]]
                if not len(sf):
                    continue
                sa = core.signal_arrays(sf)
                res = core.run_arrays(u.o, u.h, u.l, u.c, sp, u.ok, swh, swl, sa, core.EXITS["E1"])
                imap = sa["i_sig"]
            tk = np.nonzero(res.status == core.ST_OK)[0]
            if not len(tk):
                continue
            s_ = sa["side"][tk]
            dist = res.dist[tk]
            r = s_ * (res.exit_px[tk] - res.fill[tk]) / dist - comm / dist
            parts.append(_rows(bi, s_, imap[tk], u.t[res.i_ent[tk]], r, cl_long, cl_short))
        out = {k: (np.concatenate([p[k] for p in parts]) if parts else np.zeros(0)) for k in TRADE_COLS}
        assert_part_a(out["t_entry"], bnd, "trades " + pas)
        np.savez(d / ("%s.trades_%s.npz" % (name, pas)), **out)
        n_trades[pas] = int(len(out["r"]))
    # S15 descriptive events by class (real series; independent of costs)
    if len(ev):
        idx = np.searchsorted(u.t, ev["t"].to_numpy(np.int64))
        side = ev["side"].to_numpy(np.int8)
        e = {"group": (ev["group"] == "X").to_numpy(bool), "hold3": ev["hold3"].to_numpy(bool), "hold32": ev["hold32"].to_numpy(bool),
             "mean_first": ev["mean_before_break"].to_numpy(bool), "t": ev["t"].to_numpy(np.int64), "side": side}
        for f in F.FEATURES:
            e["c_" + f] = np.where(side > 0, cl_long[f][idx], cl_short[f][idx]).astype(np.int8)
        assert_part_a(e["t"], bnd, "events")
    else:
        e = {k: np.zeros(0) for k in ("group", "hold3", "hold32", "mean_first", "t", "side", *["c_" + f for f in F.FEATURES])}
    np.savez(d / (name + ".events.npz"), **e)
    np.savez(d / (name + ".control.npz"), long=np.stack(ctl["long"]), short=np.stack(ctl["short"]))
    return {"errors": [], "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars_A": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "boundary": bnd, "n_trades_net": n_trades["net"], "n_trades_zero": n_trades["zero"]}}
