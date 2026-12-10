# -*- coding: utf-8 -*-
"""DEV-2B (library/exact/DEV2B.md): the PLAN section 5 neutral benchmark for DEV-2 V2 — random buy entries with V2's trade
frequency, stop, stop move, exit and costs — 1,000 sets, through the engine's own frame-exact benchmark (research/p3_exact/
luck.benchmark_frame, the same kernel as the unit), on all bars before the sealed period, under the gate's open marker.

  check     V2's trades in this run equal V2's trades in P3-0278 (signal time, entry, exit, R after commission), else stop
  numbers   per zone (1 = .. 2018, 2 = 2019-01 .. 2022-11, 3 = 2022-12 .. 2025-11) and for zones 2+3 together: V2's mean R after
            commission (financing left out on both sides: the benchmark has none) and weekly score, against the 1,000 sets
  verdict   zones 2+3: p = (1 + sets whose mean R >= V2's) / (1 + 1000); V2 adds over the benchmark when p <= 0.05
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.common import runlog                          # noqa: E402
from research.p3_exact import data as DATA                   # noqa: E402
from research.p3_exact import engine as E                    # noqa: E402
from research.p3_exact import luck as LK                     # noqa: E402
from research.p3_exact import units as U                     # noqa: E402
from research.p3_exact_audit import dev1_select as D1        # noqa: E402
from research.p3_exact_audit import recent1_select as R      # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402

SCRIPT = "research/p3_exact_audit/dev2b_bench.py"
FROZEN = ROOT / "library" / "exact" / "DEV2B.md"
FROZEN_SHA = "13f5d400f8079d9e341e30c7de717b9ebd04de78ee8c237ae33933af9f674502"  # DEV2B.md; checked at start
ADDENDUM = "DEV2B-USDJPY-H1"
V2_ID = "S8034a3e66d49|USDJPY|H1"
DEV2_RUN = "P3-0278"
N_SETS = 1000
ALPHA = 0.05


def p_upper(sets: np.ndarray, own: float) -> float:
    """(1 + number of finite sets >= own) / (1 + number of finite sets)."""
    s = np.asarray(sets, float)
    s = s[np.isfinite(s)]
    return float((1 + int((s >= own).sum())) / (1 + len(s)))


def combine(per: dict, zones=(2, 3)) -> np.ndarray:
    """Per set the mean R over several zones from the per-zone counts and means."""
    n = sum(np.asarray(per[z]["n"], float) for z in zones)
    s = sum(np.asarray(per[z]["n"], float) * np.nan_to_num(np.asarray(per[z]["mean"], float)) for z in zones)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, s / n, np.nan)


def same_as_dev2(tr: dict, t_signal: np.ndarray) -> bool:
    p = ROOT / "runs" / DEV2_RUN / "tables" / "trades_all_units.csv.gz"
    df = pd.read_csv(p, skiprows=R._footer_lines(p))
    df = df[df["unit_id"] == V2_ID].sort_values("t_signal")
    mine = pd.DataFrame({"t_signal": t_signal, "t_entry": np.asarray(tr["t_entry"], np.int64), "t_exit": np.asarray(tr["t_exit"], np.int64),
                         "r": np.asarray(tr["r"], float)}).sort_values("t_signal")
    return (len(df) == len(mine) and np.array_equal(df["t_signal"].to_numpy(np.int64), mine["t_signal"].to_numpy(np.int64))
            and np.array_equal(df["t_entry"].to_numpy(np.int64), mine["t_entry"].to_numpy(np.int64)) and np.array_equal(df["t_exit"].to_numpy(np.int64), mine["t_exit"].to_numpy(np.int64))
            and np.allclose(df["r_after_commission"].to_numpy(float), mine["r"].to_numpy(float), rtol=0, atol=1e-6))


def summarize(tr: dict, lk: dict) -> dict:
    te = np.asarray(tr["t_entry"], np.int64)
    r = np.asarray(tr["r"], float)
    z = np.asarray(tr["zone"], int)
    out = {}
    for zz in (1, 2, 3):
        m = z == zz
        pz = lk["per_zone"][zz]
        t_own, _ = D1.weekly_t(te[m], r[m])
        means = np.asarray(pz["mean"], float)
        ts = np.asarray(pz["t"], float)
        out["zone%d" % zz] = {"v2_trades": int(m.sum()), "v2_mean_r": float(r[m].mean()) if m.any() else None, "v2_weekly_t": t_own,
                              "sets_mean_r_avg": float(np.nanmean(means)), "sets_mean_r_sd": float(np.nanstd(means, ddof=1)),
                              "sets_mean_r_q95": float(np.nanquantile(means, 0.95)), "excess_r": float(r[m].mean() - np.nanmean(means)) if m.any() else None,
                              "p_mean": p_upper(means, float(r[m].mean())) if m.any() else None,
                              "sets_t_avg": float(np.nanmean(ts)), "p_t": p_upper(ts, t_own) if np.isfinite(t_own) else None,
                              "sets_trades_avg": float(np.mean(pz["n"]))}
    m = (z == 2) | (z == 3)
    comb = combine(lk["per_zone"])
    own = float(r[m].mean())
    p = p_upper(comb, own)
    out["zones23"] = {"v2_trades": int(m.sum()), "v2_mean_r": own, "sets_mean_r_avg": float(np.nanmean(comb)), "sets_mean_r_sd": float(np.nanstd(comb, ddof=1)),
                      "sets_mean_r_q95": float(np.nanquantile(comb, 0.95)), "excess_r": own - float(np.nanmean(comb)), "p_mean": p, "adds_over_benchmark": bool(p <= ALPHA)}
    out["n_sets"] = int(lk["n_sets"])
    out["seeds"] = [int(s) for s in lk["seeds"]]
    out["hold_pool"] = lk.get("hold_pool", "")
    return out, comb


def build_list() -> dict:
    """The one-unit list of DEV-2B: DEV-2 V2 exactly as in DEV-2 (same unit id)."""
    from research.p3_exact_audit import dev2_lists as D2
    u = U.Unit.from_dict(D2.unit_dict(1.0, 0.5))
    u.validate(check_indicators=True)
    if u.unit_id != V2_ID:
        raise SystemExit("not DEV-2 V2: %s" % u.unit_id)
    return {"schema": "p3_exact_units/1", "list_id": ADDENDUM, "addendum": ADDENDUM, "level": "dev2b", "group": "USDJPY", "bar_size": "H1",
            "settings": "DEV-2B benchmark of DEV-2 V2 (library/exact/DEV2B.md)", "sides": "long", "frames": "base", "history_track": "all bars of the exact period",
            "variant_names": {u.unit_id: "V2"}, "n_units": 1, "units": [u.to_dict(with_hash=True)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-list", help="write the one-unit list into this folder and stop")
    ap.add_argument("--units")
    ap.add_argument("--sha256")
    a = ap.parse_args()
    if a.make_list:
        text = json.dumps(build_list(), sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
        out = Path(a.make_list) / ("units_%s.json" % ADDENDUM)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(json.dumps({"list": str(out), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}))
        return
    if not (a.units and a.sha256):
        raise SystemExit("--units and --sha256 are needed")
    if not FROZEN_SHA or W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text missing or changed: %s" % FROZEN)
    units, header, sha = U.load_unit_list(a.units, a.sha256)
    if [u.unit_id for u in units] != [V2_ID] or header.get("addendum") != ADDENDUM:
        raise SystemExit("the list must hold exactly DEV-2 V2 under addendum %s" % ADDENDUM)
    t0 = time.time()
    run_ = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("dev2b_%s" % run_.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run_.run_id, DATA.data_hash(), "DEV-2B: DEV-2 V2 against 1,000 random-entry sets (PLAN 5); all bars before the sealed period")
    try:
        unit = units[0]
        chart = DATA.prepare(unit.instrument, unit.tf, "exact", addendum_id=ADDENDUM)
        base = E.run_unit(unit, chart, None, cache=E.ChartCache())
        tr = base.trades
        t_signal = np.asarray(chart.t, np.int64)[np.asarray(tr["sig_i"], np.int64)]
        if not same_as_dev2(tr, t_signal):
            raise SystemExit("STOP: V2's trades differ from %s" % DEV2_RUN)
        lk = LK.benchmark_frame(chart, base.extra["ev"], unit.exit, base.warmup_end, tr, unit.unit_id, unit.tf, N_SETS)
        res, comb = summarize(tr, lk)
        res["control_same_as_p3_0278"] = True
        res["list_sha256"] = sha
        res["bars"] = [str(pd.to_datetime(int(chart.t[0]), unit="s")), str(pd.to_datetime(int(chart.t[-1]), unit="s"))]
        sets = pd.DataFrame({"set": np.arange(len(comb)), "mean_r_zones23": comb, **{"z%d_%s" % (z, k): np.asarray(lk["per_zone"][z][k], float) for z in (1, 2, 3) for k in ("n", "mean", "t")}})
        R._write(sets, tab / "dev2b_sets.csv", footer)
        (tab / "result.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
        runlog.finish_run(run_, outputs=sorted(str(p) for p in tab.iterdir()), status="ok", notes={"seconds": round(time.time() - t0, 1), "p_zones23": res["zones23"]["p_mean"],
                                                                                                    "excess_r_zones23": res["zones23"]["excess_r"]})
        print(json.dumps(res, indent=1, default=str))
        print("RUN_ID", run_.run_id)
    except BaseException:
        runlog.finish_run(run_, status="error")
        raise


if __name__ == "__main__":
    main()
