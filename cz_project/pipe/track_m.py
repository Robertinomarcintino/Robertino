"""Track M arms (PREREG 22.4): exploratory, train and validation of the 50/25/25 split only (holdout never read).
Arms: BASE, G1, G1+H3, V4, H3, H2, G3 with the 1H thresholds (sig_mom_thr 5.2, ema200_slope_thr 0.98) taken from
the 1D-1H entries of the focus forward file.  Pooled, uncapped, base cost; +1 tick PF reported too.
Usage: python -m pipe.track_m --out runs/M2-0001 --jobs 4"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import configs as cfgmod
from . import costs, data, evalcore, optimize, run_stage, windows

ARMS = {"BASE": "BASE", "G1": "BASE+G1_mom", "G1+H3": "BASE+G1_H3", "V4": "BASE+V4", "H3": "BASE+H3_min_stop",
        "H2": "BASE+H2_add_stop_floor", "G3": "BASE+G3_add_gate"}
M_PAIRS = ["1D-15m", "4H-15m", "1H-15m", "1H-5m", "15m-5m"]
SRC_STUDY = "1D-1H__index"      # 1H thresholds


def arm_vectors(doc):
    cf = {c["name"]: c["params"] for c in doc["studies"][SRC_STUDY]["configs"]}
    return {a: cfgmod.dict_to_vec(cf[n]) for a, n in ARMS.items()}


def pooled(df, label_cols):
    rows = []
    for wname, col in (("train", "in_train"), ("validation", "in_win")):
        d = df[df[col]] if len(df) else df
        r = d.r0.to_numpy() if len(d) else np.array([])
        r1 = d.r1.to_numpy() if len(d) else np.array([])

        def pf(x):
            gw, gl = x[x > 0].sum(), -x[x < 0].sum()
            return float(gw / gl) if gl > 0 else (float("inf") if gw > 0 else float("nan"))
        inst = d.groupby("symbol").r0.agg(["size", "sum"]) if len(d) else pd.DataFrame(columns=["size", "sum"])
        n30 = inst[inst["size"] >= 30]
        rows.append(dict(**label_cols, window=wname, trades=len(r), net_r=float(r.sum()), pf=pf(r),
                         expectancy=float(r.mean()) if len(r) else np.nan, win_rate=float((r > 0).mean()) if len(r) else np.nan,
                         net_r_p1=float(r1.sum()), pf_p1=pf(r1), n_inst_trading=len(inst), n_inst_ge30=len(n30),
                         share_inst_ge30_positive=float((n30["sum"] > 0).mean()) if len(n30) else np.nan))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--forward", default="runs/S3-0001/focus_forward_configs.json")
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--out", default="runs/M2-0001")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--window", default="validation")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    if a.window in windows.SEALED:
        raise SystemExit("REFUSED: holdout is read once, by gate.py")
    t0 = time.time()
    arms = arm_vectors(json.loads(Path(a.forward).read_text()))
    studies = [s for s in optimize.list_studies(a.splits) if s["pair"] in M_PAIRS and (not a.only or s["key"] in a.only)]
    rows, fails = [], []
    for st in studies:
        ts = time.time()
        uni = evalcore.Universe(st["rows"], a.window, jobs=a.jobs)
        try:
            for arm, vec in arms.items():
                df = uni.trades(vec)
                lab = dict(pair=st["pair"], universe=st["universe"], arm=arm, n_series=st["n_series"],
                           n_load_failed=uni.n_load_failed, n_failed_runs=uni.n_failed_runs)
                rows += pooled(df, lab)
        finally:
            uni.close()
        print(f"{st['key']}: {st['n_series']} series, {len(arms)} arms, {time.time() - ts:.0f}s", flush=True)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(out / "track_m_arms.csv", index=False)
    meta = dict(run_id=Path(a.out).name, window=a.window, arms=ARMS, thresholds="1H (sig_mom_thr 5.2, ema200_slope_thr 0.98)",
                data_hashes={s: data.archive_hashes(s) for s in data.STEMS}, cost_model_version=costs.COST_MODEL_VERSION,
                git_commit=run_stage.git_info(), wall_seconds=round(time.time() - t0, 1), n_variants=len(studies) * len(arms),
                note="exploratory; train + validation of the 50/25/25 split; holdout unread")
    (Path(a.out) / "run_meta.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
