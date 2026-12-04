# -*- coding: utf-8 -*-
"""Study 3av: one instrument, all counted definitions (3 entries x 5 exits) at real cost and at zero cost, as compact trade tables."""
from __future__ import annotations

import collections
import ctypes
import gc

import numpy as np
import pandas as pd

from research.p3_cz34 import av_strategy as AVS
from research.p3_cz34 import runner as RN

ENTRY_CODE = {"E1": 1, "E2": 2, "E3": 3}
EXIT_CODE = {x: i + 1 for i, x in enumerate(AVS.EXITS)}
CODE_ENTRY = {v: k for k, v in ENTRY_CODE.items()}
CODE_EXIT = {v: k for k, v in EXIT_CODE.items()}


def release():
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:
        pass


def simulate(cz, tf, conv, exit_, entries, zero, detail=False):
    """Episode table (compact) of one definition. ``entries`` None = E1. Episodes still open at the end are dropped (3u). detail: price R, favourable move, stage, exit reason."""
    s = AVS.AV({cz.unit.symbol: cz}, exit_, None if entries is None else {cz.unit.symbol: entries})
    ep, res, s = RN.run(cz, tf, None, conv, zero_cost=zero, strat=s)
    decl = dict(s.decl)
    cnt = dict(s.cnt)
    u = cz.unit
    ep = ep[ep["exit_reason"] != "end"].reset_index(drop=True) if len(ep) else ep
    out = pd.DataFrame()
    if len(ep):
        ix = np.searchsorted(u.t, ep["t_exit"].to_numpy(np.int64), side="right") - 1
        bars = ix - ep["fill_bar"].to_numpy() + 1
        out = pd.DataFrame({"sig_bar": ep["sig_bar"].to_numpy(np.int32), "fill_bar": ep["fill_bar"].to_numpy(np.int32), "t_entry": ep["t_entry"].to_numpy(np.int64),
                            "t_exit": ep["t_exit"].to_numpy(np.int64), "r": ep["r"].to_numpy(float), "side": ep["side"].to_numpy(np.int8),
                            "stop_a": ep["stop_a"].to_numpy(float), "bars": bars.astype(np.int32), "grade": ep["grade"].to_numpy(np.int8)})
        if detail:
            tk = res.tickets
            last = tk.sort_values(["group_id", "exit_time", "ticket"]).groupby("group_id").tail(1).set_index("group_id")["exit_price"]
            xp = last.loc[ep["gid"]].to_numpy(float)
            side = ep["side"].to_numpy(float)
            ec = ep["dist"].to_numpy(float)
            meta = {m["gid"]: m for m in s.episodes}
            c0 = np.array([meta[g]["entry_close"] for g in ep["gid"]])
            out["price_r"] = side * (xp - c0) / ec
            mfe = np.empty(len(ep))
            for k in range(len(ep)):
                a, b = int(ep["fill_bar"].iloc[k]), int(ix[k])
                if ep["side"].iloc[k] > 0:
                    mfe[k] = (u.h[a:b + 1].max() - c0[k]) / ec[k]
                else:
                    mfe[k] = (c0[k] - u.l[a:b + 1].min()) / ec[k]
            out["mfe_r"] = mfe
            out["stage"] = ep["stage"].astype(str).to_numpy()
            out["exit_reason"] = ep["exit_reason"].astype(str).to_numpy()
    info = {"orders_unit1": cnt.get("orders_unit1", 0), "filled": int(len(ep)),
            "decl_min_lot": sum(v for (g, why), v in decl.items() if why == "below_minimum_lot"),
            "decl_beyond_stop": sum(v for (g, why), v in decl.items() if why == "fill_beyond_stop"),
            "decl_hour": sum(v for (g, why), v in decl.items() if why == "entry_hour_fails_D035")}
    del res, s
    release()
    return out, info


def tag(df, entry, exit_, draw, zero):
    if not len(df):
        return df
    df = df.copy()
    df.insert(0, "zero", np.bool_(zero))
    df.insert(0, "draw", np.int8(draw))
    df.insert(0, "exit", np.int8(EXIT_CODE[exit_]))
    df.insert(0, "entry", np.int8(ENTRY_CODE[entry]))
    return df


def run_instrument(cz, tf, conv, boundary, n_draws=AVS.N_DRAWS):
    """(trades DataFrame of every definition and cost pass, info DataFrame, detail DataFrame of E1 x T1 / T3 / T4 for part 1)."""
    f, u = cz.f, cz.unit
    frames, infos, details = [], [], []

    def one(entry, exit_, entries, draw, zero, detail=False):
        df, inf = simulate(cz, tf, conv, exit_, entries, zero, detail=detail)
        frames.append(tag(df.drop(columns=[c for c in ("price_r", "mfe_r", "stage", "exit_reason") if c in df.columns]), entry, exit_, draw, zero))
        infos.append({"entry": ENTRY_CODE[entry], "exit": EXIT_CODE[exit_], "draw": draw, "zero": zero, **inf})
        if detail and len(df):
            details.append(tag(df, entry, exit_, draw, zero))
        return df

    n_part, l_part = {}, {}
    for x in AVS.EXITS:
        for zero in (False, True):
            df = one("E1", x, None, -1, zero, detail=(not zero and x == "T1"))
            if x == "T1" and not zero:
                for part, m in (("A", df["t_entry"].to_numpy() < boundary), ("B", df["t_entry"].to_numpy() >= boundary)) if len(df) else ():
                    n_part[part] = int(m.sum())
                    l_part[part] = int((df["side"].to_numpy()[m] > 0).sum())
    e3 = AVS.breakout_entries(f)
    for x in AVS.EXITS:
        for zero in (False, True):
            one("E3", x, e3, -1, zero)
    for d in range(n_draws):
        e2 = AVS.random_entries(cz, tf, boundary, n_part, l_part, d)
        for x in AVS.EXITS:
            for zero in (False, True):
                one("E2", x, e2, d, zero)
    sym = u.symbol
    trades = pd.concat([x for x in frames if len(x)], ignore_index=True) if frames else pd.DataFrame()
    info = pd.DataFrame(infos)
    info["symbol"] = sym
    det = pd.concat(details, ignore_index=True) if details else pd.DataFrame()
    meta = {"symbol": sym, "n_part": n_part, "l_part": l_part, "n_e3_signals": len(e3), "n_eligible": int(len(AVS.eligible_bars(cz)))}
    return trades, info, det, meta
