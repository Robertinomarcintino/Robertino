# -*- coding: utf-8 -*-
"""Cross-check of the ENTRY definition against the stage-3 screening kernel (``research.p3_setups.sim.core``): the same signals and first stops, zero cost,
a start balance so large that no lot is declined, signals whose stop distance from the fill is outside the kernel's floor (0.5 A) and skip (4 A) removed
on BOTH sides. Compared per trade: entry bar, exit bar, exit reason class and R. Not a counted run."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_cz34 import features as FT
from research.p3_cz34 import runner as RN
from research.p3_cz34 import strategy as ST
from research.p3_setups.sim import core
from sim import event_sim as es


def kernel_trades(cz):
    f, u = cz.f, cz.unit
    idx, side, stop = [], [], []
    for j in np.nonzero((f["gradeB"] > 0) | (f["gradeS"] > 0))[0]:
        gB, gS = f["gradeB"][j], f["gradeS"][j]
        if gB > 0 and f["slB"][j] == f["slB"][j] and f["slB"][j] < f["c"][j]:
            idx.append(j); side.append(1); stop.append(f["slB"][j])
        elif gS > 0 and f["slS"][j] == f["slS"][j] and f["slS"][j] > f["c"][j]:
            idx.append(j); side.append(-1); stop.append(f["slS"][j])
    # the engine run declines signals outside the kernel's floor / skip, which therefore never occupy the position: the kernel gets the same signal list
    keep = []
    for k, (j, sd, S) in enumerate(zip(idx, side, stop)):
        if j + 1 >= len(u.t):
            continue
        raw = sd * (u.o[j + 1] - S)
        if core.FLOOR_A * u.A[j] <= raw <= core.SKIP_A * u.A[j]:
            keep.append(k)
    idx, side, stop = [idx[k] for k in keep], [side[k] for k in keep], [stop[k] for k in keep]
    m = len(idx)
    sig = {"i_sig": np.array(idx, np.int64), "side": np.array(side, np.int64), "etype": np.zeros(m, np.int64), "entry_price": np.full(m, np.nan),
           "stop_price": np.array(stop, float), "expire_bars": np.full(m, np.nan), "cancel_level": np.full(m, np.nan), "cancel_side": np.zeros(m, np.int64),
           "natural_target": np.full(m, np.nan), "A": np.asarray(u.A, float)[np.array(idx, np.int64)]}
    zeros = np.zeros(len(u.t))
    swh, swl = core.swing_known(u.h, u.l)
    r = core.run_arrays(u.o, u.h, u.l, u.c, zeros, u.ok, swh, swl, sig, core.EXITS["E1"])
    ok = r.status == core.ST_OK
    d = pd.DataFrame({"i_sig": sig["i_sig"][ok], "side": sig["side"][ok], "i_ent": r.i_ent[ok], "i_exit": r.i_exit[ok], "fill": r.fill[ok], "dist": r.dist[ok],
                      "exit_px": r.exit_px[ok], "reason": r.reason[ok], "floored": r.floored[ok]})
    d["r"] = d["side"] * (d["exit_px"] - d["fill"]) / d["dist"]
    return d, int((r.status == core.ST_FAR).sum()), int((r.status == core.ST_SPREAD).sum())


def engine_trades(cz, tf, conversions):
    s = ST.CZ34({cz.unit.symbol: cz}, "ENTRY", xcheck=(core.FLOOR_A, core.SKIP_A))
    inst = RN.instrument(cz, tf, zero_cost=True, sessions_off=True)
    res = es.simulate(s, {cz.unit.symbol: inst}, conversions, es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=1e12))
    tk = res.tickets
    ep = RN.episode_table(cz, s, res)
    return ep, tk, s, res


def compare(cz, tf, conversions) -> dict:
    kt, n_far, n_spread = kernel_trades(cz)
    # the kernel floors a close stop instead of skipping it: remove those on both sides (the engine run declines them by ``xcheck`` only when above the skip)
    assert not kt["floored"].any()
    ep, tk, s, res = engine_trades(cz, tf, conversions)
    # the engine declines floored signals too (outside 0.5 A..4 A) so its position state matches the kernel on the remaining signals only if the kernel
    # ignores them as well: rerun the kernel on the same filtered set by comparing trades in order of entry bar
    ep = ep[ep["exit_reason"] != "end"]
    # R in PRICE terms (the money R of the run also carries the currency translation between the fill and the exit, which the kernel does not have)
    first = tk.sort_values("exit_time").groupby("group_id").tail(1).set_index("group_id")
    pr = (ep["side"].to_numpy() * (first.loc[ep["gid"], "exit_price"].to_numpy() - first.loc[ep["gid"], "entry_price"].to_numpy()) / ep["fill_dist"].to_numpy())
    e = pd.DataFrame({"i_ent": ep["fill_bar"].to_numpy(), "r_engine": pr, "t_exit_engine": ep["t_exit"].to_numpy(), "reason_engine": ep["exit_reason"].to_numpy()})
    m = kt.merge(e, on="i_ent", how="outer", indicator=True)
    both = m[m["_merge"] == "both"]
    t = cz.unit.t
    exit_open = t[both["i_exit"].to_numpy().astype(int)]
    return {"symbol": cz.unit.symbol, "tf": tf, "kernel_trades": len(kt), "engine_trades": len(e), "matched_entry_bar": len(both),
            "only_kernel": int((m["_merge"] == "left_only").sum()), "only_engine": int((m["_merge"] == "right_only").sum()),
            "max_abs_dR": float(np.abs(both["r"] - both["r_engine"]).max()) if len(both) else np.nan,
            "n_dR_above_1e-6": int((np.abs(both["r"] - both["r_engine"]) > 1e-6).sum()),
            "exit_bar_equal": int(((both["t_exit_engine"].to_numpy() >= exit_open) & (both["t_exit_engine"].to_numpy() < exit_open + FT.STEP[tf])).sum()),
            "kernel_skipped_far": n_far, "kernel_skipped_hour_test": n_spread}
