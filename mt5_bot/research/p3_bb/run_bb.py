# -*- coding: utf-8 -*-
"""Broken-bar reruns (programme v1.16 section 3l, I-022): the unchanged stage runners are executed for the three cells touched by rule D-046
(D1 long:fx_major_minor, D1 recent:share_us, H4 recent:share_us) as NEW logged runs, with the D-046 loader (default), a fresh raw cache and a private numba cache.

    python research/p3_bb/run_bb.py --stage 3f|3h|3hb|3i [--nproc 2] [--limit N --out DIR]    (smoke: --limit needs --out; no registry, no summary row)

The only things added around the runners:
  * ``conv.cell_rows`` is wrapped as a pure selection (stages 3f and 3i): the rows of a kept cell are exactly those of the unfiltered call (tested).
    Stage 3h keeps its H2 model per timeframe on ALL cells together as written (programme 3h), so it runs every H4 / D1 cell; only the three cells are registered.
  * ``harness.load_unit`` is wrapped with an assertion that the frame carries ``broken_bar_rule == "D-046"``; any violation lands in skipped_units and fails the wrapper.
  * registry: the new rows (variant id + '+D046', the run's own run ID) are appended to the stage's registry file, and ONE summary row ``<STAGE>-BB:<run>``
    (n_trades = number of definitions x cells registered) is appended to reports/registry.csv in one write.
"""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_bb")       # private cache (run-log I-019)
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402

CELLS = {("D1", "long", "fx_major_minor"), ("D1", "recent", "share_us"), ("H4", "recent", "share_us")}
CELL_NAMES = {("D1", "long:fx_major_minor"), ("D1", "recent:share_us"), ("H4", "recent:share_us")}
TFS = "H4,D1"
SUFFIX = "+D046"
STAGES = {
    "3f": dict(module="p3_indicators", runner="run_stage3f", registry="registry_stage3f.csv.gz", summary="INDICATORS-BB", filter_cells=True, extra=[]),
    "3h": dict(module="p3_combos", runner="run_stage3h", registry="registry_stage3h.csv.gz", summary="COMBOS-BB", filter_cells=False, extra=[]),
    "3hb": dict(module="p3_combos", runner="run_stage3h", registry="registry_stage3h.csv.gz", summary="COMBOSB-BB", filter_cells=False, extra=["--variant", "b"]),
    "3i": dict(module="p3_mirror", runner="run_stage3i", registry="registry_stage3i.csv.gz", summary="MIRROR-BB", filter_cells=True, extra=[]),
}

_orig_cell_rows = V.cell_rows
_orig_load_unit = H.load_unit


def cell_rows_filtered(tf, only=None):
    """Pure selection: the unfiltered function restricted to the three cells."""
    return _orig_cell_rows(tf, only=CELLS if only is None else only)


def load_unit_checked(*a, **k):
    df = _orig_load_unit(*a, **k)
    assert df.attrs.get("broken_bar_rule") == "D-046", "broken_bar_rule attribute is %r, not D-046" % (df.attrs.get("broken_bar_rule"),)
    return df


def install(filter_cells: bool):
    V.cell_rows = cell_rows_filtered if filter_cells else _orig_cell_rows
    H.load_unit = load_unit_checked


def three_cell_mask(df, tf_col="timeframe", cell_col="instrument_group"):
    return pd.Series([(t, c) in CELL_NAMES for t, c in zip(df[tf_col], df[cell_col])], index=df.index)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=list(STAGES))
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--zero-cost-of", default=None, help="stage 3f only: run the zero-cost diagnostic of this rerun (run ID)")
    a = ap.parse_args(argv)
    if a.nproc > 2:
        ap.error("at most 2 processes")
    st = STAGES[a.stage]
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs need --out")
    out = Path(a.out) if a.out else HERE.parent / st["module"] / "bb_run"
    install(st["filter_cells"])
    import importlib
    mod = importlib.import_module("research.%s.%s" % (st["module"], st["runner"]))
    scratch_reg = out / ("registry_bb_%s.csv.gz" % a.stage)
    out.mkdir(parents=True, exist_ok=True)
    args = ["--tf", TFS, "--out", str(out), "--nproc", str(a.nproc), "--registry", str(scratch_reg)] + st["extra"]
    if a.limit:
        args += ["--limit", str(a.limit)]
    if a.zero_cost_of:
        assert a.stage == "3f"
        args = ["--tf", TFS, "--out", str(out), "--nproc", str(a.nproc), "--zero-cost", "--source-run", a.zero_cost_of, "--no-registry"]
    t0 = time.time()
    run_id = mod.main(args)
    # ---- run.json: loader state and what this run is
    rj = MT5 / "runs" / run_id / "run.json"
    if smoke:
        rj = out / "runs" / run_id / "run.json"
    d = json.load(open(rj))
    d["broken_bar_rule"] = "D-046"
    d["study"] = d.get("study", "") + "-BB" + ("-zero-cost-diagnostic" if a.zero_cost_of else "")
    d["note_bb"] = ("Broken-bar rerun (programme v1.16 section 3l, I-022) of the cells %s under rule D-046; stage runner unchanged; cell selection %s." % (
        sorted("%s %s:%s" % c for c in CELLS), "by wrapping conv.cell_rows" if st["filter_cells"] else "none (H2 model per timeframe on all cells, as written; only the three cells registered)"))
    json.dump(d, open(rj, "w"), indent=2)
    # ---- assertion check: no unit failed the D-046 attribute assertion
    for f in (out / "tables").glob("*skipped_units.csv"):
        txt = f.read_text()
        assert "broken_bar_rule attribute" not in txt, "D-046 assertion failed for a unit, see %s" % f
    if a.zero_cost_of or smoke:
        print("BB-DONE", run_id, round(time.time() - t0))
        return run_id
    # ---- registry: three cells only, new variant ids, appended to the stage registry; one summary row
    new = pd.read_csv(scratch_reg, dtype=str, keep_default_na=False)
    new = new[three_cell_mask(new)].copy()
    assert (new["run_id"] == run_id).all() and len(new)
    new["variant_id"] = new["variant_id"] + SUFFIX
    path = MT5 / "reports" / st["registry"]
    old = pd.read_csv(path, dtype=str, keep_default_na=False)
    both = pd.concat([old, new[old.columns]], ignore_index=True)
    assert both["variant_id"].is_unique
    both.to_csv(path, index=False, lineterminator="\n", compression="gzip")
    rules_hash = hashlib.sha256("".join(sorted(new["rules_hash"].unique())).encode()).hexdigest()
    cols = {"variant_id": "%s:%s" % (st["summary"], run_id), "run_id": run_id, "date": time.strftime("%Y-%m-%d", time.gmtime()), "phase": "3", "family": new["family"].iloc[0],
            "rules_hash": rules_hash, "instrument_group": "three D-046 cells", "timeframe": "H4;D1", "direction": "both", "period": "discovery",
            "data_hash": new["data_hash"].iloc[0], "cost_model": "cm-mt5-0.1", "n_trades": str(len(new))}
    sp = MT5 / "reports" / "registry.csv"
    header = pd.read_csv(sp, nrows=0).columns.tolist()
    line = ",".join(cols.get(k, "") for k in header) + "\n"
    with open(sp, "ab") as fh:
        fh.write(line.encode("utf-8"))
    print("BB-DONE", run_id, "registered", len(new), "rows; summary", cols["variant_id"], round(time.time() - t0))
    return run_id


if __name__ == "__main__":
    main()
