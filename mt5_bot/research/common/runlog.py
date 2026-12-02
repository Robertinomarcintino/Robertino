# -*- coding: utf-8 -*-
"""Run IDs and run records (PLAN section 10 rule 1): every reported number comes from a logged run."""
import datetime as _dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from .dataloader import COST_MODEL, MT5_ROOT


class Run(dict):
    """dict with run_id, dir (Path) and the run.json content."""

    @property
    def run_id(self):
        return self["run_id"]

    @property
    def dir(self):
        return Path(self["dir"])


def default_runs_root():
    return Path(os.environ.get("MT5BOT_RUNS_ROOT") or (MT5_ROOT / "runs"))


def _git_commit():
    try:
        r = subprocess.run(["git", "-C", str(MT5_ROOT), "rev-parse", "HEAD"], capture_output=True,
                           text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()
    except Exception:
        pass
    return None


def now_utc():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run(prefix, script=None, args=None, data_hash=None, export_name=None, runs_root=None):
    """Allocate the next run ID `<prefix>-NNNN` by scanning the runs root, create the folder and
    run.json (run id, UTC start, script, arguments, data hash, export name, cost model, git commit)."""
    root = Path(runs_root) if runs_root is not None else default_runs_root()
    root.mkdir(parents=True, exist_ok=True)
    pat = re.compile(r"^%s-(\d{4,})$" % re.escape(prefix))
    while True:
        nums = [int(m.group(1)) for p in root.iterdir() if (m := pat.match(p.name))]
        rid = "%s-%04d" % (prefix, (max(nums) + 1) if nums else 1)
        try:
            (root / rid).mkdir()
            break
        except FileExistsError:
            continue
    meta = {"run_id": rid, "started_utc": now_utc(),
            "script": script or (sys.argv[0] if sys.argv else None),
            "arguments": args if args is not None else sys.argv[1:],
            "data_hash": data_hash, "export_name": export_name, "cost_model": COST_MODEL,
            "git_commit": _git_commit(), "status": "running", "outputs": []}
    run = Run(meta)
    run["dir"] = str(root / rid)
    _write(run)
    return run


def _write(run):
    d = {k: v for k, v in run.items() if k != "dir"}
    (run.dir / "run.json").write_text(json.dumps(d, indent=2, default=str), encoding="utf-8")


def finish_run(run, outputs=None, status="ok", notes=None):
    """Record outputs (paths relative to the run folder or absolute) and the final status."""
    run["outputs"] = [str(o) for o in (outputs or [])]
    run["status"] = status
    run["finished_utc"] = now_utc()
    if notes is not None:
        run["notes"] = notes
    _write(run)
    return run


def figure_footer(run_id, data_hash, date_range):
    """Footer text carried by every figure and table: run ID, data hash (16 hex), date range of the
    data used, cost model version, build date."""
    h = (data_hash or "no-manifest")[:16]
    return "run %s | data %s | %s | cost model %s | %s" % (
        run_id, h, date_range, COST_MODEL, _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d"))
