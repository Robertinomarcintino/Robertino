"""Stage-2 optimiser (PREREG 18.1-18.3).  One Optuna TPE study per pair x universe (cost class: fx, commodity,
crypto, index, us_stock, us_etf), TRAIN window only, same hard truncation as run_stage (bars at/after the
train end are never read).  Objective: each series' own train window [t_warm, t_train_end) is split into three
equal calendar thirds (by fill-bar time); pooled expectancy (R/trade, +1 tick, cm-0.3) in each third;
score = min(thirds) * min(1, sqrt(trades/3000)); invalid (-1): < 300 trades, or fewer than 10 series trading
(3 if the universe has < 30 series), or a third without a trade.

Persistence under --out: studies/<pair>__<universe>.db (optuna sqlite), trials.jsonl (appended per trial,
authoritative log), trials.parquet (rebuilt every few trials and at study end), manifest.json.
Resume = run the same command again: finished studies are skipped, unfinished continue (the TPE sampler is
re-seeded with seed + trials_done on resume)."""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
import pandas as pd

from sim import fastsim as fs

from . import costs, data, pairs as pr, run_stage
from .resample import visibility_ts

SEED = 20261201
N_STARTUP = 40
TRIALS = {"D": 300, "H": 300, "M": 100}
UNIVERSES = ["fx", "commodity", "crypto", "index", "us_stock", "us_etf"]
FIXED = {"zero_vol_mode": 1.0, "m2_tf": 0.0}     # as for the Sobol set
SEARCHED = [n for n in fs.LEGACY_PARAM_NAMES if n not in FIXED]   # appended P2-0003 variants are NOT searched
NSTAT = 12   # n0 n1 n2 | s0 s1 s2 | base_net gw gl | n_trades | trading | failed


# ----------------------------------------------------------------------------- universes
def universe_of(region, asset_class, symbol):
    c = costs.cost_class(region, asset_class, symbol)
    if c == "us_stock" and "etf" in asset_class:
        return "us_etf"
    return c


def list_studies(splits_path):
    sp = pd.read_parquet(splits_path)
    sp = sp[sp.eligible].copy()
    sp["universe"] = [universe_of(r, a, s) for r, a, s in zip(sp.region, sp.asset_class, sp.symbol)]
    out = []
    for (pair, u), g in sp.groupby(["pair", "universe"]):
        if u not in UNIVERSES:
            continue
        out.append(dict(key=f"{pair}__{u}", pair=pair, universe=u, track=pr.PAIRS[pair].track,
                        n_series=len(g), bars=int(g.i_train_end.sum()), target=TRIALS[pr.PAIRS[pair].track],
                        rows=g.sort_values(["stem", "row"]).to_dict("records")))
    out.sort(key=lambda s: (s["n_series"], pr.ALL_PAIRS.index(s["pair"]), s["universe"]))
    return out


# ----------------------------------------------------------------------------- one series (train only)
def train_series(sp):
    """Build the fastsim Series for sp's TRAIN window.  Returns (Series, meta).  Never reads a bar at/after
    the train end."""
    stem = sp["stem"]
    ixrow = data.load_index(stem).iloc[int(sp["row"])]
    lo, hi, end_ts, _, w0, w1 = run_stage.window_bounds(sp, "train")
    arrs = data.row_arrays(stem, ixrow, end_ts)
    max_loaded = int(arrs[0][-1])
    assert max_loaded < end_ts, "leakage guard"
    entry, sig = pr.build_pair(arrs, stem, ixrow["region"], ixrow["asset_class"], pr.PAIRS[sp["pair"]])
    assert len(entry) == hi and int(entry.ts[-1]) < end_ts
    spec = costs.make_spec(ixrow["region"], ixrow["asset_class"], ixrow["symbol"], ixrow["min_tick_obs"], w0, w1)
    S = fs.Series(entry.ts, entry.o, entry.h, entry.l, entry.c, entry.v,
                  (visibility_ts(sig.close_ts), sig.o, sig.h, sig.l, sig.c), spec.tick,
                  run_stage.profile_for(spec.cls, ixrow["symbol"]))
    c1 = w0 + (w1 - w0) // 3
    c2 = w0 + 2 * ((w1 - w0) // 3)
    return S, dict(lo=int(lo), hi=int(hi), c1=int(c1), c2=int(c2), spec=spec, max_loaded=max_loaded,
                   end_ts=int(end_ts))


def series_stats(S, meta, vec):
    """-> float64[NSTAT] for one series"""
    out = np.zeros(NSTAT)
    tr = S.run(vec)
    S._cache.clear()
    if len(tr) == 0:
        return out
    ei = tr[:, 1].astype(np.int64)
    m = (ei >= meta["lo"]) & (ei < meta["hi"])
    tr = tr[m]
    if len(tr) == 0:
        return out
    ei = ei[m]
    spec = meta["spec"]
    epx, risk, rg = tr[:, 6], tr[:, 8], tr[:, 10]
    r0, _ = costs.net_r(rg, risk, epx, spec)
    r1, _ = costs.net_r(rg, risk, epx, spec, slip_ticks=1)
    ets = S.ts[ei]
    th = (ets >= meta["c1"]).astype(int) + (ets >= meta["c2"]).astype(int)
    for k in range(3):
        mk = th == k
        out[k] = mk.sum()
        out[3 + k] = r1[mk].sum()
    out[6] = r0.sum()
    out[7] = r0[r0 > 0].sum()
    out[8] = -r0[r0 < 0].sum()
    out[9] = len(r0)
    out[10] = 1.0
    return out


def score_from_stats(st, n_universe):
    """Pure objective.  st = summed stats over the universe.  -> (score, per-third expectancy[3])"""
    n, s = st[0:3], st[3:6]
    trades, trading = n.sum(), st[10]
    need_series = 3 if n_universe < 30 else 10
    exps = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    if trades < 300 or trading < need_series or (n == 0).any():
        return -1.0, exps
    return float(np.nanmin(exps) * min(1.0, math.sqrt(trades / 3000.0))), exps


# ----------------------------------------------------------------------------- persistent worker pool
def _worker(conn):
    series = []
    nfail = 0
    while True:
        msg = conn.recv()
        if msg[0] == "quit":
            return
        if msg[0] == "load":
            series, nfail = [], 0
            for sp in msg[1]:
                try:
                    series.append(train_series(sp))
                except Exception:
                    nfail += 1
            conn.send(("ok", len(series), nfail, max([m["max_loaded"] for _, m in series], default=-1),
                       all(m["max_loaded"] < m["end_ts"] for _, m in series)))
        elif msg[0] == "eval":
            tot = np.zeros(NSTAT)
            for S, m in series:
                try:
                    tot += series_stats(S, m, msg[1])
                except Exception:
                    tot[11] += 1
            conn.send(tot)


class Pool:
    def __init__(self, jobs):
        ctx = mp.get_context("fork")
        self.conns, self.procs = [], []
        for _ in range(jobs):
            a, b = ctx.Pipe()
            p = ctx.Process(target=_worker, args=(b,), daemon=True)
            p.start()
            self.conns.append(a)
            self.procs.append(p)

    def load(self, rows):
        """balanced (longest-first) sharding of the study's series over the workers"""
        order = sorted(rows, key=lambda r: -r["i_train_end"])
        shards = [[] for _ in self.conns]
        load = [0] * len(self.conns)
        for r in order:
            k = int(np.argmin(load))
            shards[k].append(r)
            load[k] += r["i_train_end"]
        for c, s in zip(self.conns, shards):
            c.send(("load", s))
        res = [c.recv() for c in self.conns]
        return sum(r[1] for r in res), sum(r[2] for r in res), all(r[4] for r in res)

    def evaluate(self, vec):
        for c in self.conns:
            c.send(("eval", vec))
        return sum(c.recv() for c in self.conns)

    def close(self):
        for c in self.conns:
            try:
                c.send(("quit",))
            except Exception:
                pass
        for p in self.procs:
            p.join(timeout=5)


# ----------------------------------------------------------------------------- search space
def repair(v):
    v = v.copy()
    for k, x in FIXED.items():
        v[fs.IDX[k]] = x
    if v[fs.IDX["ema_fast"]] >= v[fs.IDX["ema_slow"]]:
        v[fs.IDX["ema_slow"]] = v[fs.IDX["ema_fast"]] + 1
    return v


def suggest_vector(trial):
    v = fs.default_vector()
    for n in SEARCHED:
        lo, hi, kind = fs.BOUNDS[n]
        v[fs.IDX[n]] = trial.suggest_float(n, lo, hi) if kind == "f" else float(trial.suggest_int(n, int(lo), int(hi)))
    return repair(v)


# ----------------------------------------------------------------------------- persistence helpers
def _git():
    return run_stage.git_info()


def read_jsonl(path):
    rows = {}
    if Path(path).exists():
        for line in open(path):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[(r["study"], r["trial"])] = r
    return rows


def rebuild_parquet(out):
    rows = list(read_jsonl(out / "trials.jsonl").values())
    if not rows:
        return
    recs = []
    for r in rows:
        d = {k: v for k, v in r.items() if k != "params"}
        for n, x in zip(fs.PARAM_NAMES, r["params"]):   # zip: legacy-length rows simply stop early
            d["p_" + n] = float("nan") if x is None else x
        recs.append(d)
    pd.DataFrame(recs).sort_values(["study", "trial"]).to_parquet(out / "trials.parquet", index=False)


def write_manifest(out, meta, studies_state):
    m = dict(meta)
    m["studies"] = studies_state
    m["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = out / "manifest.json.tmp"
    tmp.write_text(json.dumps(m, indent=1))
    tmp.replace(out / "manifest.json")


def run_study(st, out, evaluator, max_trials=0, log=print, flush_every=5, state=None):
    """Run / resume one study.  `evaluator(vec) -> stats[NSTAT]`.  Returns trials done."""
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    (out / "studies").mkdir(parents=True, exist_ok=True)
    url = f"sqlite:///{(out / 'studies' / (st['key'] + '.db')).resolve()}"
    target = min(st["target"], max_trials) if max_trials else st["target"]
    jl = out / "trials.jsonl"
    try:
        study = optuna.load_study(study_name=st["key"], storage=url)
        n_done = sum(t.state == optuna.trial.TrialState.COMPLETE for t in study.trials)
        logged = read_jsonl(jl)
        for t in study.trials:       # trials left RUNNING by a crash: recover from the log or fail them
            if t.state == optuna.trial.TrialState.RUNNING:
                r = logged.get((st["key"], t.number))
                if r is not None:
                    study.tell(t.number, r["score"])
                else:
                    study.tell(t.number, state=optuna.trial.TrialState.FAIL)
        n_done = sum(t.state == optuna.trial.TrialState.COMPLETE for t in study.trials)
        study.sampler = optuna.samplers.TPESampler(seed=SEED + n_done, n_startup_trials=N_STARTUP)
    except KeyError:
        study = optuna.create_study(study_name=st["key"], storage=url, direction="maximize",
                                    sampler=optuna.samplers.TPESampler(seed=SEED, n_startup_trials=N_STARTUP))
        n_done = 0
    while n_done < target:
        t0 = time.perf_counter()
        trial = study.ask()
        vec = suggest_vector(trial)
        stat = evaluator(vec)
        score, exps = score_from_stats(stat, st["n_series"])
        pf = float(stat[7] / stat[8]) if stat[8] > 0 else (float("inf") if stat[7] > 0 else float("nan"))
        row = dict(study=st["key"], pair=st["pair"], universe=st["universe"], trial=trial.number, score=score,
                   trades=int(stat[9]), series_trading=int(stat[10]), n_series=st["n_series"],
                   exp_third1=float(exps[0]), exp_third2=float(exps[1]), exp_third3=float(exps[2]),
                   trades_third1=int(stat[0]), trades_third2=int(stat[1]), trades_third3=int(stat[2]),
                   net_r_train=float(stat[6]), pf_train=pf, n_failed=int(stat[11]),
                   wall_seconds=time.perf_counter() - t0,
                   params=[None if math.isnan(x) else float(x) for x in vec])
        with open(jl, "a") as fh:
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        study.tell(trial.number, score)
        n_done += 1
        if state is not None:
            state[st["key"]]["trials_done"] = n_done
        if n_done % flush_every == 0 or n_done == target:
            rebuild_parquet(out)
    return n_done


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/S2-0001")
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*", help="study keys (pair__universe)")
    ap.add_argument("--max-trials", type=int, default=0, help="cap per study (smoke tests only)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    studies = list_studies(a.splits)
    if a.only:
        studies = [s for s in studies if s["key"] in a.only]
    run_stage.warmup()
    pool = Pool(a.jobs)
    meta = dict(run_id="S2-0001", seed=SEED, n_startup=N_STARTUP, window="train",
                data_hashes={s: data.archive_hashes(s) for s in data.STEMS},
                cost_model_version=costs.COST_MODEL_VERSION, cost_model_sha256=costs.COST_MODEL_SHA256,
                git_commit=_git(), splits_sha256=run_stage.cfgmod.file_sha256(a.splits), jobs=a.jobs,
                n_studies=len(studies), max_trials_cap=a.max_trials)
    prior = {}
    if (out / "manifest.json").exists():
        prior = json.loads((out / "manifest.json").read_text()).get("studies", {})
    state = {s["key"]: dict(pair=s["pair"], universe=s["universe"], n_series=s["n_series"], target=s["target"],
                            trials_done=prior.get(s["key"], {}).get("trials_done", 0), status="pending")
             for s in studies}
    write_manifest(out, meta, state)
    t_all = time.time()
    try:
        for st in studies:
            tgt = min(st["target"], a.max_trials) if a.max_trials else st["target"]
            if state[st["key"]]["trials_done"] >= tgt and prior.get(st["key"], {}).get("status") == "done":
                state[st["key"]]["status"] = "done"
                continue
            if st["n_series"] < 3:
                state[st["key"]]["status"] = "infeasible(n_series<3)"
                continue
            t0 = time.time()
            n_ok, n_fail, guard_ok = pool.load(st["rows"])
            state[st["key"]].update(status="running", n_loaded=n_ok, n_load_failed=n_fail, truncation_guard_ok=guard_ok)
            write_manifest(out, meta, state)
            print(f"[{time.strftime('%H:%M:%S')}] {st['key']}: {n_ok}/{st['n_series']} series loaded in "
                  f"{time.time() - t0:.0f}s ({n_fail} failed)", flush=True)
            done = run_study(st, out, pool.evaluate, a.max_trials, state=state)
            state[st["key"]].update(trials_done=done, status="done", wall_seconds=round(time.time() - t0, 1))
            write_manifest(out, meta, state)
            print(f"[{time.strftime('%H:%M:%S')}] {st['key']} done: {done} trials, {time.time() - t0:.0f}s", flush=True)
    finally:
        pool.close()
        rebuild_parquet(out)
        write_manifest(out, meta, state)
    print(f"all studies finished in {(time.time() - t_all) / 3600:.2f} h", flush=True)


if __name__ == "__main__":
    main()
