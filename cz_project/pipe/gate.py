"""The ONLY code allowed to read vault, test (tracks D/H) and holdout (track M).  One read per candidate and
window: the spent marker runs/spent/<candidate>__<window>.json is created exclusively BEFORE any bar is read;
a second call is refused.  test is refused unless that candidate's vault marker exists AND its vault result
passed.  Track M has holdout only (exploratory, no champion).

Usage: python -m pipe.gate --candidate <id> --window vault|test|holdout [--forward ...] [--spent-dir runs/spent]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import configs as cfgmod
from . import costs, data, evalcore, optimize, portfolio, run_stage, validate, windows

VAULT_MIN_TRADES = 50
TEST_MIN_TRADES = 20


def safe(cid):
    return cid.replace("#", "_").replace("/", "_")


def gate_table(window, m, net_p1):
    """-> ordered dict name -> (value, threshold text, passed)"""
    g = {}
    g["trades"] = (m["trades"], f">= {VAULT_MIN_TRADES if window != 'test' else TEST_MIN_TRADES}",
                   m["trades"] >= (VAULT_MIN_TRADES if window != "test" else TEST_MIN_TRADES))
    g["net_r"] = (m["net_r"], "> 0", m["net_r"] > 0)
    if window == "test":
        g["pf"] = (m["pf"], ">= 1.00", m["pf"] >= 1.0)
        return g
    g["pf"] = (m["pf"], ">= 1.10", m["pf"] >= 1.10)
    g["max_dd_r"] = (m["max_dd_r"], "<= 20", m["max_dd_r"] <= 20)
    g["pos_months"] = (m["pos_month_share"], ">= 0.55", m["pos_month_share"] >= 0.55)
    g["best_month"] = (m["best_month_share"], "<= 0.30", m["best_month_share"] <= 0.30)
    g["net_r_p1tick"] = (net_p1, "> 0", net_p1 > 0)
    return g


def default_evaluator(rows, window, vec, jobs):
    uni = evalcore.Universe(rows, window, jobs=jobs, allow_sealed=True)
    try:
        df = uni.trades(vec)
        return df, uni.meta
    finally:
        uni.close()


def evaluate_c2(fz, study_list, window, ev):
    """cycle-2 candidate under portfolio v2 with the FROZEN f (never re-estimated on the sealed window).
    -> (metrics dict in gate_table's keys, net R at +1 tick, extra v2 outputs)"""
    parts, w0s, w1s = [], [], []
    for st in study_list:
        df, meta = ev(st["rows"], window, validate.vec_of(fz["params"][st["key"]]))
        if len(df):
            W = df[df.in_win].copy()
            W["inst"] = st["pair"] + ":" + W.symbol
            parts.append(W)
        w0s.append(int(meta.w0.min()))
        w1s.append(int(meta.w1.max()))
    d0, d1 = portfolio.day_range(min(w0s), max(w1s))
    if not parts or not sum(len(p) for p in parts):
        return dict(trades=0, net_r=0.0, pf=float("nan"), max_dd_r=0.0, pos_month_share=float("nan"),
                    best_month_share=float("nan")), 0.0, dict(f=fz["f"])
    W = pd.concat(parts, ignore_index=True)
    mask = portfolio.admit_v2(W.inst.to_numpy(), W.entry_ts.to_numpy(), W.exit_ts.to_numpy(), W.unit.to_numpy())
    v = portfolio.run_v2(W[mask], d0, d1, fz["f"])
    m = dict(trades=v["trades"], net_r=v["net_r"], pf=v["pf"], max_dd_r=v["max_dd_pct"],
             pos_month_share=v["pos_month_share"], best_month_share=v["best_month_share"])
    keep = ("f", "net_ret_pct", "cagr_pct", "max_dd_pct", "r2_logeq", "sharpe_daily", "p1_net_ret_pct", "p2_net_r")
    return m, float(v["p1_net_r"]), {k: v[k] for k in keep if k in v}


def main(argv=None, evaluator=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--window", required=True, choices=["vault", "test", "holdout"])
    ap.add_argument("--forward", default="runs/S2-0001/forward_configs.json")
    ap.add_argument("--frozen", default="runs/C4-0001/frozen.json", help="cycle-2 candidates (portfolio v2, frozen f)")
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--spent-dir", default="runs/spent")
    ap.add_argument("--out", default="runs/gate")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    c2 = a.candidate.startswith("C4:")
    sts_all = {s_["key"]: s_ for s_ in optimize.list_studies(a.splits)}
    if c2:
        fz = json.loads(Path(a.frozen).read_text())["candidates"].get(a.candidate)
        if fz is None:
            raise SystemExit("REFUSED: candidate not in the frozen cycle-2 file")
        study_list = [sts_all[k] for k in fz["studies"]]
        key, track, cfg_file, params_info = a.candidate, study_list[0]["track"], a.frozen, fz["params"]
    else:
        doc = json.loads(Path(a.forward).read_text())
        hit = [(k, c) for k, s_ in doc["studies"].items() for c in s_["configs"] if validate.cand_id(k, c["name"]) == a.candidate]
        if not hit:
            raise SystemExit("REFUSED: candidate not in the frozen forward file")
        key, c = hit[0]
        st = sts_all[key]
        track, cfg_file, params_info = st["track"], a.forward, c["params"]
    if (a.window == "holdout") != (track == "M"):
        raise SystemExit(f"REFUSED: window '{a.window}' does not exist for track {track}")
    spent, out = Path(a.spent_dir), Path(a.out)
    spent.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    marker = spent / f"{safe(a.candidate)}__{a.window}.json"
    if marker.exists():
        raise SystemExit(f"REFUSED: {marker.name} already spent (one read per candidate and window)")
    if a.window == "test":
        vm = spent / f"{safe(a.candidate)}__vault.json"
        vr = out / f"{safe(a.candidate)}__vault_result.json"
        if not vm.exists():
            raise SystemExit("REFUSED: test requires this candidate's vault to have been read")
        if not (vr.exists() and json.loads(vr.read_text()).get("passed") is True):
            raise SystemExit("REFUSED: test requires a passed vault result")
    info = dict(candidate=a.candidate, window=a.window, study=key,
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"), git_commit=run_stage.git_info(),
                data_hashes={s: data.archive_hashes(s) for s in data.STEMS},
                config_sha256=cfgmod.file_sha256(cfg_file), params=params_info, portfolio_rule="v2" if c2 else "v1")
    with open(marker, "x") as fh:           # exclusive create: marker exists before any bar is read
        json.dump(info, fh, indent=1)
    ev = evaluator or (lambda rows, w, v: default_evaluator(rows, w, v, a.jobs))
    extra = {}
    if c2:
        m, net_p1, extra = evaluate_c2(fz, study_list, a.window, ev)
    else:
        df, meta = ev(st["rows"], a.window, validate.vec_of(c["params"]))
        W = df[df.in_win] if len(df) else df
        w0, w1 = int(meta.w0.min()), int(meta.w1.max())
        if len(W):
            m, mask = portfolio.run(W, w0, w1)
            net_p1 = float(W[mask].r1.sum())
        else:
            m, net_p1 = dict(trades=0, net_r=0.0, pf=float("nan"), max_dd_r=0.0, pos_month_share=float("nan"),
                             best_month_share=float("nan")), 0.0
    tbl = gate_table(a.window, m, net_p1)
    if a.window == "test" and m["trades"] < TEST_MIN_TRADES:
        status, passed = "inconclusive", False
    else:
        passed = all(v[2] for v in tbl.values())
        status = "pass" if passed else "fail"
    res = dict(candidate=a.candidate, window=a.window, status=status, passed=bool(passed),
               exploratory=(track == "M"), gates={k: dict(value=float(v[0]), threshold=v[1], passed=bool(v[2]))
                                                   for k, v in tbl.items()},
               extra=extra, marker=str(marker), cost_model_version=costs.COST_MODEL_VERSION, **{"git_commit": info["git_commit"]})
    (out / f"{safe(a.candidate)}__{a.window}_result.json").write_text(json.dumps(res, indent=1))
    lines = [f"# Gate {a.window}: {a.candidate} -> {status.upper()}", "", "| gate | value | threshold | pass |", "|---|---|---|---|"]
    lines += [f"| {k} | {v['value']:.4g} | {v['threshold']} | {v['passed']} |" for k, v in res["gates"].items()]
    (out / f"{safe(a.candidate)}__{a.window}_gate.md").write_text("\n".join(lines))
    print(f"{a.candidate} {a.window}: {status}")
    return res


if __name__ == "__main__":
    main()
