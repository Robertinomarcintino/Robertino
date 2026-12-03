#!/usr/bin/env python3
"""Task 1b: every file of the old manifest that is present in the repository (small, bulk H1/D1) against its
manifest size and SHA-256; and git proof that nothing but M15 files was added since 6b2db4b."""
import gzip, hashlib, subprocess, sys
from pathlib import Path
import pandas as pd

repo = Path(sys.argv[1] if len(sys.argv) > 1 else "/home/user/robertino-mt5-data")
base = repo / "mt5bot_export"
man = pd.read_csv(base / "manifest_sha256.tsv", sep="\t", dtype=str)
ok = bad = missing = notsent = 0
bad_list = []
for r in man.itertuples():
    top = r.path.split("/")[0]
    if top == "1_send_now_small":
        p = base / "small" / r.path.split("/", 1)[1]
    elif top == "2_send_bulk":
        p = base / "bulk" / r.path.split("/", 1)[1]
        p = p.with_name(p.name + ".gz")
    elif r.path.startswith("3_keep_local/bars/M15/"):
        continue
    else:
        notsent += 1
        continue
    if not p.is_file():
        p0 = p.with_name(p.name[:-3]) if p.name.endswith(".gz") else p
        if p0.is_file():
            p = p0
        else:
            missing += 1
            bad_list.append(("missing", r.path))
            continue
    h = hashlib.sha256(); n = 0
    op = gzip.open if p.name.endswith(".gz") else open
    with op(p, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b: break
            h.update(b); n += len(b)
    if n == int(r.bytes) and h.hexdigest() == r.sha256: ok += 1
    else:
        bad += 1; bad_list.append(("differs", r.path))
print("checked ok", ok, "differs", bad, "missing", missing, "entries not sent by design (3_keep_local M5, 4_SEALED)", notsent)
print(bad_list[:20])
d = subprocess.run(["git", "-C", str(repo), "diff", "--name-status", "6b2db4b", "d790f89"], capture_output=True, text=True).stdout.splitlines()
non = [x for x in d if "bars/M15/" not in x]
print("git changes since 6b2db4b: %d, of which not M15 bar files: %s" % (len(d), non))
print("status letters:", sorted({x[0] for x in d}))
