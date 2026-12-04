# -*- coding: utf-8 -*-
"""Runs the reruns one after the other (2 processes); after each stage checks for a definition that is a survivor in the rerun and was not in the published run
(then stops at once, exit code 3) and writes a one-line record to research/p3_rerun/out/chain.log.  python research/p3_rerun/run_chain.py s3 3f 3i ..."""
import os
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_rr")
import subprocess, sys, json, time, shutil, re, ast
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent
TABLES = {
    "s1": [("p3_search", "s1a_results.csv.gz", ["tf", "track", "group", "feature", "bin", "direction", "exit"])],
    "s3": [("p3_setups", "s3_definitions.csv.gz", ["variant_id"])],
    "3f": [("p3_indicators", "i_definitions.csv.gz", ["variant_id"])],
    "3h": [("p3_combos", "h1_definitions.csv.gz", ["variant_id"]), ("p3_combos", "h2_definitions.csv.gz", None)],
    "3hb": [("p3_combos", "b_h1_definitions.csv.gz", ["variant_id"]), ("p3_combos", "b_h2_definitions.csv.gz", None)],
    "3i": [("p3_mirror", "definitions.csv.gz", ["variant_id"])],
    "3j": [("p3_stopaudit", "definitions.csv.gz", ["variant_id"])],
    "3n": [("p3_context", "ctx_definitions.csv.gz", ["variant_id"])],
    "3p": [("p3_exhaustion", "x15_definitions.csv.gz", ["variant_id"])],
    "3gq5": [("p3_structures", "s3g_Q5_definitions.csv.gz", ["variant_id"])],
    "3gq2": [("p3_structures", "s3g_Q2_definitions.csv.gz", ["variant_id"])],
}
OPEN = {("D1", "long", "index"), ("D1", "recent", "share_us"), ("H4", "recent", "share_us")}


def rd(p):
    return pd.read_csv(p, comment="#")


def surv(df, key):
    if "survivor" not in df.columns:
        return None
    if key is None:
        key = [c for c in df.columns if c in ("tf", "cell", "rule", "model", "variant_id", "definition")]
    d = df[df["survivor"].astype(bool)]
    return {tuple(map(str, r)) for r in d[key].itertuples(index=False)}


def check(stage, out):
    msgs = []
    for mod, name, key in TABLES.get(stage, []):
        p, n = RES / mod / "tables" / name, out / "tables" / name
        if not n.exists():
            msgs.append("%s missing in rerun" % name)
            continue
        a, b = surv(rd(p), key), surv(rd(n), key)
        if b is None:
            continue
        new = b - (a or set())
        msgs.append("%s: survivors published %d rerun %d new %d" % (name, len(a or ()), len(b), len(new)))
        if new:
            msgs.append("NEW SURVIVOR " + str(sorted(new)))
    return msgs


def main():
    stages = sys.argv[1:]
    log = HERE / "out" / "chain.log"
    log.parent.mkdir(exist_ok=True)
    for st in stages:
        free = shutil.disk_usage("/").free / 1e9
        if free < 4:
            msg = "STOP before %s: only %.1f GB free" % (st, free)
            open(log, "a").write(msg + "\n")
            print(msg)
            sys.exit(4)
        t0 = time.time()
        cmd = [sys.executable, str(HERE / "run_rr.py"), "--stage", st, "--nproc", "2"]
        if st == "3f0":
            cmd += ["--source-run", "P3-0147"]
        out = HERE / "out" / ("3f" if st == "3f0" else st)
        r = subprocess.run(cmd, cwd=str(HERE.parents[1]), capture_output=True, text=True)
        (HERE / "out").mkdir(exist_ok=True)
        (HERE / "out" / ("stdout_%s.txt" % st)).write_text(r.stdout + "\n--- stderr ---\n" + r.stderr[-4000:])
        line = "%s rc=%d %ds" % (st, r.returncode, time.time() - t0)
        rr = [l for l in r.stdout.splitlines() if l.startswith("RR-DONE")]
        line += " | " + (rr[-1] if rr else "no RR-DONE")
        msgs = check(st, out) if r.returncode == 0 else ["FAILED"]
        with open(log, "a") as f:
            f.write(line + " | " + " ; ".join(msgs) + "\n")
        print(line, msgs, flush=True)
        if r.returncode != 0:
            sys.exit(2)
        ids = ast.literal_eval(re.search(r"RR-DONE (\[.*?\])", rr[-1]).group(1))
        cmp_cmd = [sys.executable, str(HERE / ("rr_compare_s2.py" if st == "s2" else "rr_compare.py"))] + ([] if st == "s2" else [st])
        c = subprocess.run(cmp_cmd, cwd=str(HERE.parents[1]), capture_output=True, text=True)
        if c.returncode == 0:
            for rid in ids:                      # raw trade caches of THIS rerun only (git-ignored); never a counted original
                if rid >= "P3-0146":
                    shutil.rmtree(HERE.parents[1] / "runs" / rid / "raw", ignore_errors=True)
                    shutil.rmtree(HERE.parents[1] / "runs" / rid / "raw_zero", ignore_errors=True)
            open(log, "a").write("  compare tables written, raw of %s removed\n" % ids)
        else:
            open(log, "a").write("  compare FAILED, raw kept: %s\n" % c.stderr[-300:])
            sys.exit(5)
        if any(m.startswith("NEW SURVIVOR") for m in msgs):
            sys.exit(3)


if __name__ == "__main__":
    main()
