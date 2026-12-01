#!/usr/bin/env python3
"""Loading bars for where the project is. Run from cz_project: python3 scripts/status.py
Stage-2 percentage is weighted by work (series x trials), read live from the manifest and trial log."""
import json, time
from pathlib import Path

def bar(p, w=30):
    p = max(0.0, min(1.0, p)); n = int(round(p * w))
    return "[" + "#" * n + "-" * (w - n) + f"] {p*100:5.1f}%"

lines = []
mp = Path("runs/S2-0001/manifest.json")
s2 = 0.0
if mp.exists():
    m = json.loads(mp.read_text()); st = m["studies"]
    done_per = {}
    tj = Path("runs/S2-0001/trials.jsonl")
    if tj.exists():
        for ln in tj.open():
            try: k = json.loads(ln).get("study")
            except Exception: continue
            done_per[k] = done_per.get(k, 0) + 1
    tot = sum(v["n_series"] * v["target"] for v in st.values())
    done = sum(v["n_series"] * min(v["target"], max(v.get("trials_done", 0), done_per.get(k, 0))) for k, v in st.items())
    s2 = done / tot
    nd = sum(v.get("status") == "done" for v in st.values())
    cur = [k for k, v in st.items() if v.get("status") not in ("done", None, "pending")]
    lines.append(f"  optimisation groups finished: {nd} of {len(st)}; trials logged: {sum(done_per.values()):,} of {sum(v['target'] for v in st.values()):,}"
                 + (f"; now on: {cur[0]}" if cur else ""))
phases = [("Phase 0  inventory + pre-registration", 1.0), ("Phase 1  bar cache + resampling", 1.0),
          ("Phase 2  simulator + leakage tests", 1.0), ("Phase 3a first pass, 18 configs (train)", 1.0),
          ("Phase 3b optimisation (train)", s2),
          ("Phase 3c trade-anatomy study (train)", 1.0 if Path("runs/R1-0001/findings.md").exists() else (0.5 if Path("runs/R1-0001").exists() else 0.0)),
          ("Phase 3d validation of forwarded configs", 1.0 if Path("runs/S3-0001/candidates.parquet").exists() else 0.0),
          ("Phase 4  vault + test for champion", 0.0), ("Phase 5  red team, Pine, final report", 0.0)]
print(time.strftime("Status at %H:%M:%S"))
for name, p in phases:
    print(f"{name:42s} {bar(p)}")
print(*lines, sep="\n")
w = [1, 1, 2, 1, 4, 1, 2, 1, 2]
print(f"{'OVERALL (rough, weighted by effort)':42s} {bar(sum(a*b[1] for a, b in zip(w, phases)) / sum(w))}")
