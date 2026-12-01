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


def main(argv=None, evaluator=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--window", required=True, choices=["vault", "test", "holdout"])
    ap.add_argument("--forward", default="runs/S2-0001/forward_configs.json")
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--spent-dir", default="runs/spent")
    ap.add_argument("--out", default="runs/gate")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    doc = json.loads(Path(a.forward).read_text())
    hit = [(k, c) for k, s in doc["studies"].items() for c in s["configs"] if validate.cand_id(k, c["name"]) == a.candidate]
    if not hit:
        raise SystemExit("REFUSED: candidate not in the frozen forward file")
    key, c = hit[0]
    st = {s["key"]: s for s in optimize.list_studies(a.splits)}[key]
    track = st["track"]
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
    vec = validate.vec_of(c["params"])
    info = dict(candidate=a.candidate, window=a.window, study=key,
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"), git_commit=run_stage.git_info(),
                data_hashes={s: data.archive_hashes(s) for s in data.STEMS},
                config_sha256=cfgmod.file_sha256(a.forward), params=c["params"])
    with open(marker, "x") as fh:           # exclusive create: marker exists before any bar is read
        json.dump(info, fh, indent=1)
    ev = evaluator or (lambda rows, w, v: default_evaluator(rows, w, v, a.jobs))
    df, meta = ev(st["rows"], a.window, vec)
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
               marker=str(marker), cost_model_version=costs.COST_MODEL_VERSION, **{"git_commit": info["git_commit"]})
    (out / f"{safe(a.candidate)}__{a.window}_result.json").write_text(json.dumps(res, indent=1))
    lines = [f"# Gate {a.window}: {a.candidate} -> {status.upper()}", "", "| gate | value | threshold | pass |", "|---|---|---|---|"]
    lines += [f"| {k} | {v['value']:.4g} | {v['threshold']} | {v['passed']} |" for k, v in res["gates"].items()]
    (out / f"{safe(a.candidate)}__{a.window}_gate.md").write_text("\n".join(lines))
    print(f"{a.candidate} {a.window}: {status}")
    return res


if __name__ == "__main__":
    main()
