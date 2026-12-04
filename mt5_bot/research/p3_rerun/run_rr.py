# -*- coding: utf-8 -*-
"""Reruns of already counted stages on the cleaned data (loader rules v5; runs left open under I-022, I-024, I-025).
NOT counted toward N: no summary row, nothing appended to reports/registry.csv, nothing written into the published registries or tables.

    python research/p3_rerun/run_rr.py --stage s1|s2|s3|3f|3f0|3h|3hb|3i|3j|3gq2 [--nproc 2] [--limit N --out DIR]

The unchanged stage runner is called; only three things are added around it:
  * every ``harness.load_unit`` frame must carry broken_bar_rule == "D-046" and price_rule.rules_version == the v5 string (else the unit fails and is listed);
  * the programme file must hash to v1.33 (asserted before the run);
  * the stage's registry output goes to a scratch file; afterwards the rows of the OPEN cells only are written to ``reports/registry_rerun_<stage>.csv.gz``
    with the suffix ``+V5`` on the variant id (the run's own run ID in the row). ``reports/registry.csv`` is hashed before and after and must not change.
Cells are not filtered for 3f, 3h, 3hb, 3i, 3j (the full unfiltered cell list, so that random-benchmark seed keys equal those of the published run; the cells
that did not change are a control and must equal the published figures); s1, s2, s3 and 3gq2 use the runner's own pure cell selection.
"""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_rr")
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

from research.p3_atlas import registry_rows as RR  # noqa: E402
from research.p3_search import harness as H  # noqa: E402

PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
SUFFIX = "+V5"
OPEN = [("D1", "long", "index"), ("D1", "recent", "share_us"), ("H4", "recent", "share_us")]
OPEN_NAMES = {(t, "%s:%s" % (tr, g)) for t, tr, g in OPEN}
CELLSTR = ",".join("|".join(c) for c in OPEN)
CELLS3G = ",".join(":".join(c) for c in OPEN)
SUMMARY_CSV = MT5 / "reports" / "registry.csv"

STAGES = {
    "s1": dict(module="p3_search", runner="run_stage1", args=["--tfs", "H4,D1", "--cells", CELLSTR], reg="registry_mining_stage1.csv.gz"),
    "s2": dict(module="p3_search2", runner="run_stage2", args=["--mech", "M2,M3,M4", "--cells", CELLSTR], reg="registry_stage2.csv"),
    "s3": dict(module="p3_setups", runner="run_stage3", args=["--tf", "H4,D1", "--cells", CELLSTR, "--cell-order", "SETUPS_CELLS"], reg="registry_stage3.csv.gz"),
    "3f": dict(module="p3_indicators", runner="run_stage3f", args=[], reg="registry_stage3f.csv.gz"),
    "3h": dict(module="p3_combos", runner="run_stage3h", args=[], reg="registry_stage3h.csv.gz"),
    "3hb": dict(module="p3_combos", runner="run_stage3h", args=["--variant", "b"], reg="registry_stage3h.csv.gz"),
    "3i": dict(module="p3_mirror", runner="run_stage3i", args=[], reg="registry_stage3i.csv.gz"),
    "3j": dict(module="p3_stopaudit", runner="run_stage3j", args=[], reg="registry_stage3j.csv.gz"),
    "3n": dict(module="p3_context", runner="run_context", args=[], reg="registry_stage3n.csv.gz", patch_reg=True),
    "3p": dict(module="p3_exhaustion", runner="run_exhaustion", args=[], reg="registry_stage3p.csv.gz", patch_reg=True),
    "3gq5": dict(module="p3_structures", runner="run_stage3g", args=["--part", "Q5", "--cells", CELLS3G], reg="registry_stage3g.csv.gz"),
    "3gq2": dict(module="p3_structures", runner="run_stage3g", args=["--part", "Q2", "--cells", CELLS3G], reg="registry_stage3g.csv.gz"),
}
SCRIPT_TFS = {"3f": "H1,H4,D1", "3h": "H1,H4,D1", "3hb": "H1,H4,D1", "3i": "H1,H4,D1", "3j": "H1,H4,D1"}

_orig_load_unit = H.load_unit
CHECKED = {"n": 0}


def load_unit_checked(*a, **k):
    df = _orig_load_unit(*a, **k)
    assert df.attrs.get("broken_bar_rule") == "D-046", "loader assertion: broken_bar_rule is %r, not D-046" % (df.attrs.get("broken_bar_rule"),)
    pr = df.attrs.get("price_rule") or {}
    assert pr.get("rules_version") == LOADER_RULES, "loader assertion: price rules version is %r, not %r" % (pr.get("rules_version"), LOADER_RULES)
    return df


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=list(STAGES) + ["3f0"])
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--post-only", default=None, help="run IDs (comma list) of a run that finished but whose registry step failed: only the registry step is repeated")
    ap.add_argument("--source-run", default=None, help="3f0 only: the rerun (run ID) of 3f whose definitions are repeated at zero cost")
    a = ap.parse_args(argv)
    if a.nproc > 2:
        ap.error("at most 2 processes")
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs need --out")
    assert sha(PROGRAMME) == PROGRAMME_SHA, "programme hash"
    assert H.loader_rules_version() == LOADER_RULES, "loader rules string is %r" % H.loader_rules_version()
    stage = "3f" if a.stage == "3f0" else a.stage
    st = STAGES[stage]
    out = Path(a.out) if a.out else HERE / "out" / ("3f" if a.stage == "3f0" else a.stage)
    out.mkdir(parents=True, exist_ok=True)
    sum_before = SUMMARY_CSV.read_bytes()
    H.load_unit = load_unit_checked
    SKIPPED_SUMMARY = []
    RR.append = lambda rows, path=None: SKIPPED_SUMMARY.append(len(rows)) or 0      # stage 1 offers a summary row: not written (reruns are not counted); registry.csv is checked below
    import importlib
    mod = importlib.import_module("research.%s.%s" % (st["module"], st["runner"]))
    scratch = out / ("registry_scratch_" + st["reg"].replace(".csv.gz", ".csv") + (".gz" if st["reg"].endswith(".gz") else ""))
    scratch = out / ("registry_scratch" + (".csv.gz" if st["reg"].endswith(".gz") else ".csv"))
    args = ["--out", str(out), "--nproc", str(a.nproc)]
    if stage in SCRIPT_TFS:
        args += ["--tf", SCRIPT_TFS[stage]]
    extra = [str(MT5 / "research" / "p3_setups" / "tables" / "s3_cells.csv") if x == "SETUPS_CELLS" else x for x in st["args"]]
    args += extra
    if st.get("patch_reg"):           # these runners have no --registry option: their module-level paths are pointed at scratch files
        mod.REG_PATH = scratch
        sreg = out / "summary_scratch.csv"
        sreg.write_text(",".join(pd.read_csv(SUMMARY_CSV, nrows=0).columns) + "\n")
        mod.SUMMARY = sreg
    if a.stage == "3f0":
        args = ["--tf", SCRIPT_TFS["3f"], "--out", str(out), "--nproc", str(a.nproc), "--zero-cost", "--source-run", a.source_run, "--no-registry"]
    else:
        if not st.get("patch_reg"):
            args += ["--registry", str(scratch)]
        if stage in ("3gq2", "3gq5"):
            sreg = out / "summary_scratch.csv"
            sreg.write_text(",".join(pd.read_csv(SUMMARY_CSV, nrows=0).columns) + "\n")
            args += ["--summary-registry", str(sreg)]
    if a.limit:
        args += ["--limit", str(a.limit)]
    t0 = time.time()
    if a.post_only:
        run_ids = a.post_only.split(",")
    else:
        ret = mod.main(args)
        run_ids = ret if isinstance(ret, list) else [ret]
        if stage == "s2":
            run_ids = [r[1] for r in ret]
    # ---- annotate the run records
    for rid in run_ids:
        rj = (out / "runs" / rid / "run.json") if smoke else (MT5 / "runs" / rid / "run.json")
        if not rj.exists():
            continue
        d = json.load(open(rj))
        d["loader_rules"] = LOADER_RULES
        d["broken_bar_rule"] = "D-046"
        d["programme_sha256"] = PROGRAMME_SHA
        d["counted"] = False
        d["study"] = d.get("study", "") + "-RERUN-V5" + ("-zero-cost-diagnostic" if a.stage == "3f0" else "")
        d["note_rerun"] = ("Rerun on cleaned data (loader rules v5) of an already counted stage; same definitions, parameters, code and part-boundary rule; "
                           "open cells %s; not counted toward N; no summary row." % sorted(OPEN_NAMES))
        json.dump(d, open(rj, "w"), indent=2)
    for f in out.glob("tables/*skipped*"):
        assert "loader assertion" not in f.read_text(), "a loader assertion failed, see %s" % f
    sum_after = SUMMARY_CSV.read_bytes()       # other modules may append their own rows meanwhile: ours must not touch it (prefix kept, none of our run IDs in it)
    assert sum_after.startswith(sum_before), "reports/registry.csv was changed (not append-only) during a rerun"
    assert not any(r.encode() in sum_after[len(sum_before):] for r in run_ids), "a summary row of this rerun was written"
    if a.stage == "3f0" or smoke:
        print("RR-DONE", run_ids, round(time.time() - t0))
        return run_ids
    # ---- registry file of the rerun: open cells only
    new = pd.read_csv(scratch, dtype=str, keep_default_na=False)
    keep = [(t, c) in OPEN_NAMES for t, c in zip(new["timeframe"], new["instrument_group"])]
    if stage == "s2":           # M3 rows are pools ("long:pooled", "recent:pooled"); the runner already ran only the pools holding an open cell
        keep = [True] * len(new)
    new = new[keep].copy()
    assert len(new), "no registry row in the open cells"
    assert new["run_id"].isin(run_ids).all()
    new["variant_id"] = new["variant_id"] + SUFFIX
    assert new["variant_id"].is_unique
    path = MT5 / "reports" / ("registry_rerun_%s.csv.gz" % a.stage)
    assert not path.exists(), "%s exists" % path
    new.to_csv(path, index=False, lineterminator="\n", compression="gzip")
    print("RR-DONE", run_ids, "registered", len(new), "rows in", path.name, round(time.time() - t0))
    return run_ids


if __name__ == "__main__":
    main()
