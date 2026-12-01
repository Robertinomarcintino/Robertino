"""Guarded stage runner (P1-0002).  Windows train | validation only; vault, test and holdout are refused
here and belong to the separate gate script.

LEAKAGE GUARD: for window W the source bars are cut at the END of W (first bar of the next window) when they
are read from the cache -- no later bar is ever loaded, resampled or handed to the simulator.  Validation
runs load history from the series start (indicator state) up to the validation end, keep only trades whose
entry (fill) bar lies in the validation window and whose fill time is >= boundary + 1 signal bar (embargo).
Trades still open at the cut are not output by the simulator (right-censoring; see README of limitations).

Usage: python -m pipe.run_stage --window train --pairs all --configs runs/P1-0002/stage1_configs.json
          --out runs/P1-0002/dryrun --jobs 4 [--limit 25]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from sim import fastsim as fs
from sim import indicators as ind

from . import configs as cfgmod
from . import costs, data, metrics, pairs as pr

REFUSED = {"vault", "test", "holdout"}
ALLOWED = {"train", "validation"}


def profile_for(cls: str, symbol: str):
    s = symbol.lower()
    if cls == "commodity" and s.startswith(("xau", "xag")):
        name = "Gold / Silver (XAU, XAG)"
    elif cls == "index":
        name = "US Indices (NAS100, US500, US30, JP225)"
    elif cls == "crypto":
        name = "Crypto (BTC, ETH, Alts)"
    elif cls == "fx":
        name = "Major Forex (EURUSD, USDCAD)"
    else:
        name = "Manual Custom"
    return fs.profile_mults(name)


def window_bounds(sp: dict, window: str):
    """-> lo, hi (entry idx range), end_ts (cut), embargo_ts, win_start_ts, win_end_ts"""
    if window == "train":
        return sp["i_warm"], sp["i_train_end"], sp["t_train_end"], -1, sp["t_warm"], sp["t_train_end"]
    return (sp["i_train_end"], sp["i_val_end"], sp["t_val_end"], sp["t_train_end_embargo_until"],
            sp["t_train_end"], sp["t_val_end"])


def _series_pair(stem, ixrow, sp, window, cfgs):
    lo, hi, end_ts, emb_ts, w0, w1 = window_bounds(sp, window)
    pair = pr.PAIRS[sp["pair"]]
    arrs = data.row_arrays(stem, ixrow, end_ts)
    max_loaded = int(arrs[0][-1]) if len(arrs[0]) else -1
    assert max_loaded < end_ts
    entry, sig = pr.build_pair(arrs, stem, ixrow["region"], ixrow["asset_class"], pair)
    assert len(entry) == hi and int(entry.ts[-1]) < end_ts, "entry bars do not match the split boundary"
    spec = costs.make_spec(ixrow["region"], ixrow["asset_class"], ixrow["symbol"], ixrow["min_tick_obs"],
                           sp["t_warm"], sp["t_train_end"])
    from .resample import visibility_ts
    S = fs.Series(entry.ts, entry.o, entry.h, entry.l, entry.c, entry.v,
                  (visibility_ts(sig.close_ts), sig.o, sig.h, sig.l, sig.c), spec.tick,
                  profile_for(spec.cls, ixrow["symbol"]))
    atr14 = ind.atr(entry.h, entry.l, entry.c, 14)
    cells, trades = [], {}
    t_sim = 0.0
    for cid, cname, vec in cfgs:
        t = time.perf_counter()
        tr = S.run(vec)
        t_sim += time.perf_counter() - t
        if len(tr):
            ei = tr[:, 1].astype(np.int64)
            m = (ei >= lo) & (ei < hi) & (entry.ts[ei] >= emb_ts)
            tr = tr[m]
        k = len(tr)
        if k:
            si, ei, xi = (tr[:, j].astype(np.int64) for j in (0, 1, 2))
            epx, risk, rg = tr[:, 6], tr[:, 8], tr[:, 10]
            at = atr14[si]
            rn0, cost = costs.net_r(rg, risk, epx, spec)
            rn1, _ = costs.net_r(rg, risk, epx, spec, slip_ticks=1)
            rn2, _ = costs.net_r(rg, risk, epx, spec, slip_ticks=2)
            xts = entry.ts[xi]
            d = tr[:, 3]
            trades[(sp["pair"], cid)] = pd.DataFrame({
                "series_row": ixrow["row"], "symbol": ixrow["symbol"], "sig_idx": si, "entry_idx": ei,
                "exit_idx": xi, "entry_ts": entry.ts[ei], "exit_ts": xts, "direction": d.astype(np.int8),
                "grade": tr[:, 4].astype(np.int8), "unit": tr[:, 5].astype(np.int8), "entry_px": epx,
                "exit_px": tr[:, 7], "risk": risk, "reason": tr[:, 9].astype(np.int8), "atr14": at,
                "r_gross": rg, "cost": cost, "r_net": rn0, "r_net_p1": rn1, "r_net_p2": rn2})
            mt = metrics.compute(xts, rn0, w0, w1)
            lg, sh = d > 0, d < 0
            extra = dict(net_r_p1=float(rn1.sum()), net_r_p2=float(rn2.sum()), n_long=int(lg.sum()),
                         n_short=int(sh.sum()), net_r_long=float(rn0[lg].sum()), net_r_short=float(rn0[sh].sum()))
        else:
            mt = metrics._empty()
            extra = dict(net_r_p1=0.0, net_r_p2=0.0, n_long=0, n_short=0, net_r_long=0.0, net_r_short=0.0)
        cells.append(dict(stem=stem, series_row=int(ixrow["row"]), symbol=ixrow["symbol"], region=ixrow["region"],
                          asset_class=ixrow["asset_class"], cost_class=spec.cls, pair=sp["pair"],
                          track=sp["track"], config_id=cid, config_name=cname, window=window,
                          n_entry_bars_window=int(hi - lo), n_signal_bars_loaded=len(sig), tick=spec.tick,
                          dv_usd=spec.dv if spec.dv is not None else np.nan, window_start_ts=int(w0),
                          window_end_ts=int(w1), max_loaded_ts=max_loaded, **mt, **extra))
    return cells, trades, t_sim


def run_chunk(cid, stem, items, window, cfg_path, out_dir, max_configs):
    cfgs = cfgmod.load_configs(cfg_path)
    if max_configs:
        cfgs = cfgs[:max_configs]
    ix = data.load_index(stem)
    t0 = time.perf_counter()
    cells, fails, tbuf = [], [], {}
    sim_t = 0.0
    for row, sps in items:
        ixrow = ix.iloc[row]
        for sp in sps:
            try:
                c, t, ts_ = _series_pair(stem, ixrow, sp, window, cfgs)
                cells += c
                sim_t += ts_
                for k, df in t.items():
                    tbuf.setdefault(k, []).append(df)
            except Exception as ex:
                fails.append(dict(stem=stem, row=int(row), symbol=ixrow["symbol"], pair=sp["pair"],
                                  error=repr(ex)[:300], tb=traceback.format_exc()[-600:]))
    ntr = 0
    for (pair, cfg_id), dfs in tbuf.items():
        d = Path(out_dir) / "trades" / f"pair={pair}" / f"config={cfg_id:02d}"
        d.mkdir(parents=True, exist_ok=True)
        df = pd.concat(dfs, ignore_index=True)
        ntr += len(df)
        df.to_parquet(d / f"part-{stem}-{cid:05d}.parquet", index=False, compression="zstd")
    return dict(cells=pd.DataFrame(cells), fails=fails, n_trades=ntr, wall=time.perf_counter() - t0,
                sim=sim_t, n_series=len(items))


def warmup():
    rng = np.random.default_rng(1)
    n = 3000
    c = 100 * np.exp(np.cumsum(rng.normal(0, .003, n)))
    ts = np.arange(n, dtype=np.int64) * 3600 * 10**9 + 10**18
    h, l = c * 1.002, c * .998
    m = 150
    S = fs.Series(ts, c, h, l, c, np.ones(n), (ts[::20][:m] + 1, c[::20][:m], h[::20][:m], l[::20][:m], c[::20][:m]), 0.01)
    S.run(fs.default_vector())


def git_info():
    try:
        h = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=Path(__file__).parent).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True, cwd=Path(__file__).parent).strip())
        return h + ("+dirty" if dirty else "")
    except Exception:
        return "unknown"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", required=True)
    ap.add_argument("--pairs", nargs="+", default=["all"])
    ap.add_argument("--configs", default="runs/P1-0002/stage1_configs.json")
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--chunk", type=int, default=100)
    ap.add_argument("--max-configs", type=int, default=0)
    ap.add_argument("--run-id", default="P1-0002")
    a = ap.parse_args(argv)
    if a.window in REFUSED:
        sys.exit(f"REFUSED: window '{a.window}' is read only by the gate script (one read per candidate).")
    if a.window not in ALLOWED:
        sys.exit(f"unknown window '{a.window}' (allowed: train, validation)")
    t_start = time.time()
    names = pr.ALL_PAIRS if a.pairs == ["all"] else a.pairs
    for p in names:
        if p not in pr.PAIRS:
            sys.exit(f"unknown pair {p}")
    cfgs = cfgmod.load_configs(a.configs)
    ncfg = len(cfgs[:a.max_configs] if a.max_configs else cfgs)
    sp = pd.read_parquet(a.splits)
    sp = sp[sp.eligible & sp.pair.isin(names)].sort_values(["stem", "row", "pair"])
    if a.limit:
        sp = sp.groupby(["stem", "pair"], sort=False).head(a.limit)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs = sp.to_dict("records")
    byser: dict = {}
    for r in recs:
        byser.setdefault((r["stem"], r["row"]), []).append(r)
    tasks, cid = [], 0
    for stem in data.STEMS:
        keys = sorted(k for k in byser if k[0] == stem)
        for i in range(0, len(keys), a.chunk):
            tasks.append((cid, stem, [(k[1], byser[k]) for k in keys[i:i + a.chunk]]))
            cid += 1
    warmup()
    res = Parallel(n_jobs=a.jobs)(delayed(run_chunk)(c, s, it, a.window, a.configs, str(out), a.max_configs)
                                  for c, s, it in tasks)
    cells = pd.concat([r["cells"] for r in res if len(r["cells"])], ignore_index=True) if res else pd.DataFrame()
    cells.to_parquet(out / "cells.parquet", index=False)
    fails = [f for r in res for f in r["fails"]]
    with open(out / "failures.jsonl", "w") as fh:
        for f in fails:
            fh.write(json.dumps(f) + "\n")
    n_ser_pairs = len(recs)
    meta = dict(
        run_id=a.run_id, window=a.window, dry_run=bool(a.limit), limit=a.limit, pairs=names,
        n_configs=ncfg, configs_file=a.configs, configs_sha256=cfgmod.file_sha256(a.configs),
        splits_file=a.splits, splits_sha256=cfgmod.file_sha256(a.splits),
        data_hashes={s: data.archive_hashes(s) for s in data.STEMS},
        cost_model_version=costs.COST_MODEL_VERSION, cost_model_sha256=costs.COST_MODEL_SHA256,
        git_commit=git_info(), jobs=a.jobs, wall_seconds=round(time.time() - t_start, 1),
        sim_seconds_total=round(sum(r["sim"] for r in res), 1),
        chunk_wall_seconds_total=round(sum(r["wall"] for r in res), 1),
        series_pairs_requested=n_ser_pairs, series_pairs_failed=len(fails),
        cells_expected=n_ser_pairs * ncfg, cells_run=int(len(cells)),
        cells_lost_to_failures=len(fails) * ncfg, trades_total=int(sum(r["n_trades"] for r in res)),
        n_variants_pair_x_config=len(names) * ncfg,
        max_loaded_ts_le_window_end=bool((cells.max_loaded_ts < cells.window_end_ts).all()) if len(cells) else True)
    assert meta["cells_run"] + meta["cells_lost_to_failures"] == meta["cells_expected"], "cells unaccounted for"
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ("cells_expected", "cells_run", "series_pairs_failed", "trades_total",
                                           "wall_seconds", "max_loaded_ts_le_window_end")}))


if __name__ == "__main__":
    main()
