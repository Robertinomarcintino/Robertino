# -*- coding: utf-8 -*-
"""Workers of location map 2 (programme s3v). PART A ONLY: every series (signal timeframe, D1) is cut at the cell's A/B boundary right after loading
and ``assert_part_a`` runs before any statistic. Same bases, cost passes and trade simulation as p3_location (s3q); only the class arrays differ."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_context import s14 as S14
from research.p3_exhaustion import kernel as KX
from research.p3_exhaustion import lib as XL
from research.p3_location import features as F
from research.p3_location import lib as L1
from research.p3_location2 import features2 as F2
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups import signals as SS
from research.p3_setups.sim import core
from research.p3_setups.sim.pipeline import cell_dir, safe

BASES = L1.BASES
FEATS = F2.FEATS
NF = len(FEATS)
SET_CODES = 8
TRADE_COLS = ["base", "side", "i_map", "t_entry", "r"] + ["c_" + f for f in FEATS]
LOADER_PREFIX = "loader rules v5"
assert_part_a, cut_unit, cut_htf, times_worker = L1.assert_part_a, L1.cut_unit, L1.cut_htf, L1.times_worker


def assert_loader_v5(frame: pd.DataFrame, what: str) -> None:
    pr = frame.attrs.get("price_rule", {})
    ver = str(pr.get("rules_version", ""))
    if not ver.startswith(LOADER_PREFIX):
        raise AssertionError("%s: loader rules %r, expected %s" % (what, ver, LOADER_PREFIX))


def map_classes2(u, d1: pd.DataFrame | None, tf: str, atr_n: int = 20) -> tuple:
    """atr_n: length of the A used for feature distances and the control (20 = the project's A, run P3-0119; 14 = as the frozen s3v text, run loc2a)."""
    frame = u.frame
    v = frame["tick_volume"].to_numpy(np.float64) if "tick_volume" in frame.columns else np.full(len(u.t), np.nan)
    if tf == "D1":
        wk = F.weekly_bars(frame[["time", "open", "high", "low", "close"]])
        d1x = None
    else:
        d1x = d1[["time", "open", "high", "low", "close"]]
        wk = F.weekly_bars(d1x)
    A = u.A if atr_n == 20 else F2.atr(u.h, u.l, u.c, atr_n)
    return F2.bar_classes2({"t": u.t, "h": u.h, "l": u.l, "c": u.c, "A": A, "v": v}, d1x, wk, tf), A


def control_sums2(cl_long, cl_short, c, A) -> dict:
    """Per feature x code: n, sum, sum of squares of the forward 32-bar move in A (long reading +move, short reading -move)."""
    mv = F.forward_move(c, A)
    fin = np.isfinite(mv)
    out = {}
    for side, cl, sgn in (("long", cl_long, 1.0), ("short", cl_short, -1.0)):
        n = np.zeros((NF, SET_CODES))
        s = np.zeros_like(n)
        q = np.zeros_like(n)
        for si, f in enumerate(FEATS):
            code = cl[f].astype(np.int64)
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
    for f in FEATS:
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
        assert_loader_v5(u0.frame, "signal series " + row["symbol"])
        u = cut_unit(u0, bnd)                                         # PART A ONLY from here on
        del u0
        assert_part_a(u.t, bnd, "signal series")
        if len(u.t) < 120:
            return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "fewer than 120 part-A bars"}], "name": None, "info": {}}
        d1 = None
        if tf != "D1":
            d1f = H.load_unit(row["file_name"], "D1")
            assert_loader_v5(d1f, "D1 series " + row["symbol"])
            d1 = cut_htf(d1f, bnd)
            assert_part_a(d1["time"], bnd, "HTF series")
        (cl_long, cl_short), A_feat = map_classes2(u, d1, tf, int(task.get("atr_n", 20)))
        ctl = control_sums2(cl_long, cl_short, u.c, A_feat)
        swh, swl = core.swing_known(u.h, u.l)
        sigs = {}
        s15, ema20 = XL.instrument_arrays(u, tf, None)
        for n in L1.S15_ENTRIES:
            sigs[n] = XL.select(s15, "D2", "V0", n, "none")
        for b in ("S14", "S4", "S11"):
            sigs[b] = S14.build(u.frame, tf) if b == "S14" else SS.build(u.frame, tf, b)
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
    np.savez(d / (name + ".control.npz"), long=np.stack(ctl["long"]), short=np.stack(ctl["short"]))
    return {"errors": [], "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars_A": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "boundary": bnd, "n_trades_net": n_trades["net"], "n_trades_zero": n_trades["zero"]}}
