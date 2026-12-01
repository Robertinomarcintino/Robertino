"""Universe evaluation core shared by validate / plateau / gate: build window-truncated Series, run a config,
return trades with every cost variant.  A sealed window can only be loaded with allow_sealed=True (gate.py)."""
from __future__ import annotations

import multiprocessing as mp
import os

import numpy as np
import pandas as pd

from sim import fastsim as fs
from sim import indicators as ind

from . import costs, data, pairs as pr, run_stage, windows
from .resample import visibility_ts


def window_series(sp: dict, window: str, allow_sealed=False):
    b = windows.bounds(sp, window)
    if b["sealed"] and not allow_sealed:
        raise PermissionError(f"window '{window}' is sealed: read only through gate.py")
    stem = sp["stem"]
    ixrow = data.load_index(stem).iloc[int(sp["row"])]
    arrs = data.row_arrays(stem, ixrow, b["end_ts"])
    if b["end_ts"] is not None:
        assert int(arrs[0][-1]) < b["end_ts"], "leakage guard"
    entry, sig = pr.build_pair(arrs, stem, ixrow["region"], ixrow["asset_class"], pr.PAIRS[sp["pair"]])
    assert len(entry) == b["hi"], "entry bars do not match the split boundary"
    spec = costs.make_spec(ixrow["region"], ixrow["asset_class"], ixrow["symbol"], ixrow["min_tick_obs"],
                           sp["t_warm"], sp["t_train_end"])
    S = fs.Series(entry.ts, entry.o, entry.h, entry.l, entry.c, entry.v,
                  (visibility_ts(sig.close_ts), sig.o, sig.h, sig.l, sig.c), spec.tick,
                  run_stage.profile_for(spec.cls, ixrow["symbol"]))
    b.update(spec=spec, atr14=ind.atr(entry.h, entry.l, entry.c, 14), i_warm=int(sp["i_warm"]),
             i_train_end=int(sp["i_train_end"]), max_loaded=int(arrs[0][-1]), symbol=ixrow["symbol"],
             region=ixrow["region"], asset_class=ixrow["asset_class"])
    return S, b


def series_trades(S, b, vec, sid):
    tr = S.run(vec)
    S._cache.clear()
    if len(tr) == 0:
        return None
    ei = tr[:, 1].astype(np.int64)
    ets = S.ts[ei]
    m = (ei >= b["prev_lo"]) & (ei < b["hi"])
    if not m.any():
        return None
    tr, ei, ets = tr[m], ei[m], ets[m]
    in_win = (ei >= b["lo"]) & (ei < b["hi"]) & (ets >= b["emb"])
    spec = b["spec"]
    si, xi = tr[:, 0].astype(np.int64), tr[:, 2].astype(np.int64)
    epx, risk, rg = tr[:, 6], tr[:, 8], tr[:, 10]
    at = b["atr14"][si]
    out = dict(sid=np.full(len(tr), sid, np.int32), sig_idx=si, entry_idx=ei, exit_idx=xi, entry_ts=ets,
               exit_ts=S.ts[xi], direction=tr[:, 3].astype(np.int8), grade=tr[:, 4].astype(np.int8),
               unit=tr[:, 5].astype(np.int8), entry_px=epx, risk=risk, r_gross=rg)
    out["r0"] = costs.net_r(rg, risk, epx, spec)[0]
    out["r1"] = costs.net_r(rg, risk, epx, spec, slip_ticks=1)[0]
    out["r2"] = costs.net_r(rg, risk, epx, spec, slip_ticks=2)[0]
    out["ratr"] = costs.net_r(rg, risk, epx, spec, atr=at, slip_atr=0.1)[0]
    out["rsp2"] = costs.net_r(rg, risk, epx, spec, spread_mult=2.0)[0]
    out["rsp3"] = costs.net_r(rg, risk, epx, spec, spread_mult=3.0)[0]
    out["in_win"] = in_win
    out["in_train"] = (ei >= b["i_warm"]) & (ei < b["i_train_end"]) if b["window"] != "train" else in_win
    out["pos"] = (ei - b["i_warm"]) / max(b["hi"] - b["i_warm"], 1)
    return out


def _worker(conn, allow_sealed):
    series = []
    while True:
        msg = conn.recv()
        if msg[0] == "quit":
            return
        if msg[0] == "load":
            series, metas, nfail = [], [], 0
            for sid, sp, window in msg[1]:
                try:
                    S, b = window_series(sp, window, allow_sealed)
                    series.append((sid, S, b))
                    metas.append((sid, b["symbol"], b["region"], b["asset_class"], b["spec"].cls, b["spec"].dv,
                                  b["w0"], b["w1"], b["max_loaded"], b["end_ts"]))
                except PermissionError:
                    raise
                except Exception:
                    nfail += 1
            conn.send((metas, nfail))
        elif msg[0] == "run":
            res = []
            for sid, S, b in series:
                try:
                    r = series_trades(S, b, msg[1], sid)
                    if r is not None:
                        res.append(r)
                except Exception:
                    res.append(("fail", sid))
            conn.send(res)


class Universe:
    """Loads one study's series for one window once; `trades(vec)` -> DataFrame.  jobs<=1 runs inline."""

    def __init__(self, rows, window, jobs=1, allow_sealed=False):
        self.window, self.jobs = window, jobs
        items = [(i, sp, window) for i, sp in enumerate(rows)]
        if jobs <= 1:
            self.local = []
            metas, nfail = [], 0
            for sid, sp, w in items:
                try:
                    S, b = window_series(sp, w, allow_sealed)
                except PermissionError:
                    raise
                except Exception:
                    nfail += 1
                    continue
                self.local.append((sid, S, b))
                metas.append((sid, b["symbol"], b["region"], b["asset_class"], b["spec"].cls, b["spec"].dv,
                              b["w0"], b["w1"], b["max_loaded"], b["end_ts"]))
            self.conns = None
        else:
            ctx = mp.get_context("fork")
            self.conns, self.procs = [], []
            shards = [[] for _ in range(jobs)]
            load = [0] * jobs
            for it in sorted(items, key=lambda x: -x[1]["i_train_end"]):
                k = int(np.argmin(load))
                shards[k].append(it)
                load[k] += it[1]["i_train_end"]
            for _ in range(jobs):
                a, b_ = ctx.Pipe()
                p = ctx.Process(target=_worker, args=(b_, allow_sealed), daemon=True)
                p.start()
                self.conns.append(a)
                self.procs.append(p)
            for c, s in zip(self.conns, shards):
                c.send(("load", s))
            metas, nfail = [], 0
            for c in self.conns:
                m, f = c.recv()
                metas += m
                nfail += f
        self.meta = pd.DataFrame(metas, columns=["sid", "symbol", "region", "asset_class", "cost_class", "dv",
                                                  "w0", "w1", "max_loaded", "end_ts"]).sort_values("sid").reset_index(drop=True)
        self.n_load_failed = nfail
        self.n_failed_runs = 0

    def trades(self, vec) -> pd.DataFrame:
        vec = np.asarray(vec, np.float64)
        if self.conns is None:
            res = []
            for sid, S, b in self.local:
                try:
                    r = series_trades(S, b, vec, sid)
                    if r is not None:
                        res.append(r)
                except Exception:
                    res.append(("fail", sid))
        else:
            for c in self.conns:
                c.send(("run", vec))
            res = [x for c in self.conns for x in c.recv()]
        fails = [x for x in res if isinstance(x, tuple)]
        self.n_failed_runs = len(fails)
        res = [x for x in res if not isinstance(x, tuple)]
        if not res:
            return pd.DataFrame({k: [] for k in ["sid", "entry_ts", "exit_ts", "unit", "direction", "grade", "r0",
                                                 "r1", "r2", "ratr", "rsp2", "rsp3", "in_win", "in_train", "pos"]})
        df = pd.concat([pd.DataFrame(x) for x in res], ignore_index=True)
        df = df.merge(self.meta[["sid", "symbol"]], on="sid")
        return df

    def close(self):
        if self.conns:
            for c in self.conns:
                try:
                    c.send(("quit",))
                except Exception:
                    pass
            for p in self.procs:
                p.join(timeout=5)
            self.conns = None
