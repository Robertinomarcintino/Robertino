"""gate.py - the judge. Validation and sealed periods are opened and judged here, once each.

Implements PLAN.md v1.0 section 4 ("Validation is locked by code"), section 6 ("Checked by gate.py,
not by opinion") and section 3.3 step 5 (champion = highest DEVELOPMENT score among validation
passers; validation and sealed only say pass or fail).

State directory (default ``mt5_bot/reports/gate``, injectable with ``--state-dir`` / ``state_dir=``):
    registry.json                              registered candidates (the only file that is rewritten,
                                               atomically, and only by ``register``)
    markers/validation_open_<id>.json          written by open-validation       (never edited/deleted)
    markers/validation_spent_<id>.json         written by judge-validation      (= "marker is spent")
    markers/sealed_open_<id>.json              written by open-sealed
    markers/sealed_spent_<id>.json             written by judge-sealed
    validation_result_<id>.json, sealed_result_<id>.json     written once (exclusive create)
A marker is never edited: "spent" is recorded by creating a second, new file next to it. Nothing here
deletes or overwrites a marker or a result; every such write uses exclusive create.

Input files (CSV with header): episodes (episode_id,symbol,entry_time,exit_time,net_pnl[,direction,
risk_amount]); equity (date,equity). JSON: neighbours (list of metric dicts as produced by
``metrics.compute_all``), dev-metrics (compute_all dict, optionally with a "stress_metrics" key),
params (dict), steps (name -> {"rel": x} | {"abs": x}), group (JSON list or one symbol per line).
Refusals print "REFUSED: ..." to stderr and exit 2; bad input exits 1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

_MT5 = Path(__file__).resolve().parent.parent
if str(_MT5) not in sys.path:
    sys.path.insert(0, str(_MT5))

from sim import metrics as M            # noqa: E402
from sim import proof as P              # noqa: E402
from sim import score as S              # noqa: E402

DEFAULT_STATE_DIR = _MT5 / "reports" / "gate"
MAX_VALIDATION_MARKERS = 3
VALIDATION_WINDOW = ("2022-12-01", "2025-11-30")
SEALED_START = "2025-12-01"
DEFAULT_SEED = 20261202


class GateRefusal(Exception):
    """The judge refuses the request (plain message)."""


# ---------------------------------------------------------------------------------- io helpers
def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _default(o: Any) -> Any:
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp,)):
        return str(o)
    raise TypeError(f"not JSON serialisable: {type(o)}")


def _write_new(path: Path, obj: Any) -> None:
    """Exclusive create: refuses to overwrite. NaN/Infinity are written as JSON extensions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "x", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, sort_keys=True, default=_default)
            f.write("\n")
    except FileExistsError:
        raise GateRefusal(f"{path.name} already exists; markers and results are never overwritten")


def _read_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class State:
    """Paths of one state directory."""

    def __init__(self, state_dir: str | Path | None = None):
        self.dir = Path(state_dir) if state_dir else DEFAULT_STATE_DIR
        self.markers = self.dir / "markers"

    @property
    def registry_path(self) -> Path:
        return self.dir / "registry.json"

    def marker(self, kind: str, state: str, cid: str) -> Path:
        return self.markers / f"{kind}_{state}_{cid}.json"

    def result(self, kind: str, cid: str) -> Path:
        return self.dir / f"{kind}_result_{cid}.json"

    def load_registry(self) -> dict[str, Any]:
        if not self.registry_path.exists():
            return {"candidates": {}}
        return _read_json(self.registry_path)

    def save_registry(self, reg: dict[str, Any]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.dir, prefix=".registry.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(reg, f, indent=2, sort_keys=True, default=_default)
            f.write("\n")
        os.replace(tmp, self.registry_path)

    def markers_of(self, kind: str, state: str) -> list[Path]:
        if not self.markers.exists():
            return []
        return sorted(self.markers.glob(f"{kind}_{state}_*.json"))


def _candidate(st: State, cid: str) -> dict[str, Any]:
    reg = st.load_registry()["candidates"]
    if cid not in reg:
        raise GateRefusal(f"candidate {cid!r} is not registered")
    return reg[cid]


def _check_hashes(cand: dict[str, Any]) -> None:
    for role, info in cand["files"].items():
        p = Path(info["path"])
        if not p.exists():
            raise GateRefusal(f"{role} file {p} is missing; it must match its registered hash")
        if _sha256(p) != info["sha256"]:
            raise GateRefusal(f"{role} file {p} no longer matches its registered sha256 (changed after registration)")


def _read_group(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    try:
        g = json.loads(text)
        if not isinstance(g, list):
            raise ValueError
    except ValueError:
        g = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return [str(s) for s in g]


# ---------------------------------------------------------------------------------- register
def register(state_dir: str | Path | None, cid: str, family: str, group_file: str | Path,
             rules_file: str | Path, params_file: str | Path, dev_metrics_file: str | Path,
             timeframes: list[str], direction: str, steps_file: str | Path | None = None) -> dict[str, Any]:
    """Store a candidate (PLAN s2 "Unit of comparison": rules + parameters + instrument group
    (>= 5 instruments) + timeframe(s) + direction mode) with the sha256 of each file and its
    development score. Refuses a duplicate id or an already registered rules hash."""
    st = State(state_dir)
    reg = st.load_registry()
    if cid in reg["candidates"]:
        raise GateRefusal(f"candidate id {cid!r} is already registered")
    if not cid or any(ch in cid for ch in "/\\ "):
        raise GateRefusal("candidate id must be non-empty and contain no spaces or slashes")
    if direction not in ("long", "short", "both"):
        raise GateRefusal("direction must be long, short or both")
    if not timeframes:
        raise GateRefusal("at least one timeframe is required")
    files = {"rules": Path(rules_file), "group": Path(group_file), "params": Path(params_file)}
    for role, p in files.items():
        if not p.is_file():
            raise GateRefusal(f"{role} file {p} not found")
    group = _read_group(files["group"])
    if len(set(group)) != len(group):
        raise GateRefusal("instrument group has duplicate symbols")
    if len(group) < P.P3_MIN_INSTRUMENTS:
        raise GateRefusal(f"instrument group has {len(group)} instruments; at least {P.P3_MIN_INSTRUMENTS} required")
    rules_hash = _sha256(files["rules"])
    for other_id, other in reg["candidates"].items():
        if other["files"]["rules"]["sha256"] == rules_hash:
            raise GateRefusal(f"rules file hash already registered under candidate {other_id!r}")
    params = _read_json(files["params"])
    if not isinstance(params, dict):
        raise GateRefusal("params file must contain a JSON object")
    steps = _read_json(Path(steps_file)) if steps_file else {}
    dev = _read_json(Path(dev_metrics_file))
    dev_stress = dev.pop("stress_metrics", None) if isinstance(dev, dict) else None
    try:
        dev_score = S.score(dev)
    except (ValueError, KeyError) as exc:
        raise GateRefusal(f"dev metrics cannot be scored: {exc}")
    dev_gates = S.gates(dev, "development", dev_stress)
    reg["candidates"][cid] = {
        "id": cid, "family": family, "instrument_group": sorted(group),
        "group_sha256": hashlib.sha256("\n".join(sorted(group)).encode()).hexdigest(),
        "timeframes": list(timeframes), "direction": direction, "params": params, "steps": steps,
        "files": {r: {"path": str(p.resolve()), "sha256": _sha256(p)} for r, p in files.items()},
        "dev_metrics": dev, "dev_stress_metrics": dev_stress, "dev_score": dev_score,
        "dev_gates_passed": dev_gates["passed"], "dev_gates_failed": dev_gates["failed"],
        "dev_gates_not_evaluated": dev_gates["not_evaluated"],
        "registered_at": _now(), "order": len(reg["candidates"]),
    }
    st.save_registry(reg)
    return reg["candidates"][cid]


# ---------------------------------------------------------------------------------- open
def _hash_record(cand: dict[str, Any]) -> dict[str, str]:
    return {r: i["sha256"] for r, i in cand["files"].items()}


def open_validation(state_dir: str | Path | None, cid: str) -> dict[str, Any]:
    """PLAN s4/s6: at most 3 validation markers for the whole project (spent ones count), one per
    candidate, only for a registered candidate whose files still match their hashes and whose stored development
    metrics pass T1-T8 (recomputed here with score.gates; missing stress metrics = T8 not evaluated = refused)."""
    st = State(state_dir)
    cand = _candidate(st, cid)
    existing = st.markers_of("validation", "open")
    if st.marker("validation", "open", cid).exists():
        raise GateRefusal(f"validation already opened for {cid!r} (one per candidate)")
    if len(existing) >= MAX_VALIDATION_MARKERS:
        raise GateRefusal(f"all {MAX_VALIDATION_MARKERS} validation slots of the project are used")
    _check_hashes(cand)
    dev_rep = S.gates(cand["dev_metrics"], "development", cand.get("dev_stress_metrics"))
    dev_failed = [g for g in dev_rep["failed"] if g != "T9"]      # PLAN 3.3 step 2: T1-T8
    if dev_failed or dev_rep["not_evaluated"]:
        raise GateRefusal(f"{cid!r} does not pass the development gates T1-T8: failed={dev_failed} "
                          f"not_evaluated={dev_rep['not_evaluated']}")
    m = {"candidate_id": cid, "kind": "validation", "opened_at": _now(), "hashes": _hash_record(cand),
         "window": list(VALIDATION_WINDOW)}
    _write_new(st.marker("validation", "open", cid), m)
    return m


def is_validation_open(state_dir: str | Path | None, cid: str) -> bool:
    """What the data loader checks (PLAN s4): an unspent validation marker exists for a registered
    candidate whose files still match their registered hashes."""
    st = State(state_dir)
    try:
        cand = _candidate(st, cid)
        _check_hashes(cand)
    except GateRefusal:
        return False
    return st.marker("validation", "open", cid).exists() and not st.marker("validation", "spent", cid).exists()


def open_sealed(state_dir: str | Path | None, cid: str) -> dict[str, Any]:
    """PLAN s4/s6/3.3: one sealed run, ever; only for a candidate that passed validation and has the
    highest DEVELOPMENT score among all validation passers (ties: earlier registration wins)."""
    st = State(state_dir)
    cand = _candidate(st, cid)
    if st.markers_of("sealed", "open"):
        raise GateRefusal("a sealed marker already exists in this project (one sealed run, ever)")
    reg = st.load_registry()["candidates"]
    passers = []
    for oid, oc in reg.items():
        rp = st.result("validation", oid)
        if rp.exists() and _read_json(rp).get("overall") == "PASS":
            passers.append(oc)
    if cid not in {c["id"] for c in passers}:
        raise GateRefusal(f"{cid!r} has not passed validation")
    best = sorted(passers, key=lambda c: (-c["dev_score"], c["order"]))[0]
    if best["id"] != cid:
        raise GateRefusal(f"{cid!r} is not the champion: {best['id']!r} has the highest development "
                          f"score ({best['dev_score']:.4f}) among validation passers")
    _check_hashes(cand)
    m = {"candidate_id": cid, "kind": "sealed", "opened_at": _now(), "hashes": _hash_record(cand),
         "dev_score": cand["dev_score"], "start": SEALED_START}
    _write_new(st.marker("sealed", "open", cid), m)
    return m


# ---------------------------------------------------------------------------------- judge
def load_episodes_csv(path: str | Path) -> pd.DataFrame:
    return M.validate_episodes(pd.read_csv(path))


def load_equity_csv(path: str | Path) -> pd.Series:
    df = pd.read_csv(path)
    if not {"date", "equity"} <= set(df.columns):
        raise M.SchemaError("equity CSV needs columns 'date' and 'equity'")
    return M.validate_equity(pd.Series(df["equity"].to_numpy(), index=pd.to_datetime(df["date"])))


def _yes_no(v: str | bool) -> bool:
    if isinstance(v, bool):
        return v
    if str(v).lower() in ("yes", "y", "true", "1"):
        return True
    if str(v).lower() in ("no", "n", "false", "0"):
        return False
    raise GateRefusal(f"expected yes/no, got {v!r}")


def judge(state_dir: str | Path | None, kind: str, cid: str, episodes: str | Path, equity: str | Path,
          stress_episodes: str | Path, stress_equity: str | Path, neighbours: str | Path,
          source: str = "simulator", redteam_clear: str | bool = "no",
          reproduction_ok: str | bool = "no", seed: int = DEFAULT_SEED,
          end_date: str | None = None) -> dict[str, Any]:
    """Compute P1-P5 (validation) or P1-P4 + P7 (sealed) and write the result once.

    Everything is computed in memory first: bad input raises before any file is written, so a typo
    does not burn the marker. Then the spent marker is written, then the result.
    Overall PASS needs: all gates T1-T9 (T8 from the stress run), P2, P3, P4, and for validation P5
    and P6 (--redteam-clear yes); both periods need P7: source == 'tester' AND --reproduction-ok yes.
    Episodes and equity are cut to the period (episodes by first entry date, PLAN s4); the number
    dropped is recorded. Each period's equity is expected to start from the 10,000 starting equity.
    """
    assert kind in ("validation", "sealed")
    st = State(state_dir)
    cand = _candidate(st, cid)
    if not st.marker(kind, "open", cid).exists():
        raise GateRefusal(f"no {kind} marker for {cid!r}; run open-{kind} first")
    if st.marker(kind, "spent", cid).exists() or st.result(kind, cid).exists():
        raise GateRefusal(f"{kind} for {cid!r} was already judged; results are never overwritten")
    _check_hashes(cand)
    if source not in ("tester", "simulator"):
        raise GateRefusal("source must be 'tester' or 'simulator'")
    redteam = _yes_no(redteam_clear)
    repro = _yes_no(reproduction_ok)
    start, end = (VALIDATION_WINDOW if kind == "validation" else (SEALED_START, end_date))

    def prep(ep_path: str | Path, eq_path: str | Path) -> tuple[pd.DataFrame, pd.Series, int]:
        ep_all = load_episodes_csv(ep_path)
        ep = M.episodes_in_period(ep_all, start, end)
        eq = M.equity_in_period(load_equity_csv(eq_path), start, end)
        return ep, eq, len(ep_all) - len(ep)

    ep, eq, dropped = prep(episodes, equity)
    sep, seq, sdropped = prep(stress_episodes, stress_equity)
    base = M.compute_all(ep, eq)
    stress = M.compute_all(sep, seq)
    neigh = _read_json(Path(neighbours))
    if not isinstance(neigh, list):
        raise M.SchemaError("neighbours file must be a JSON list of metric dicts")
    expected = len(P.enumerate_neighbours(cand["params"], cand["steps"]))

    p1 = S.gates(base, kind, stress)
    p2 = P.walk_forward_folds(eq, kind)
    p3 = P.across_instruments(ep, cand["instrument_group"])
    p4 = P.parameter_neighbours(neigh, expected)
    p5 = (P.block_bootstrap_p(P.daily_returns(P.weekday_equity(eq)), seed) | {"applied": True}) if kind == "validation" \
        else {"applied": False, "passed": None, "note": "not applied on the sealed period (PLAN 6 P5)"}
    p6 = {"redteam_clear": redteam, "applied": kind == "validation"}
    p7 = {"source": source, "reproduction_ok": repro, "passed": source == "tester" and repro}

    results = {"P1": p1["passed"], "P2": p2["passed"], "P3": p3["passed"], "P4": p4["passed"],
               "P7": p7["passed"]}
    if kind == "validation":
        results["P5"] = p5["passed"]
        results["P6"] = redteam
    failed = sorted(k for k, v in results.items() if v is not True)
    out = {
        "candidate_id": cid, "kind": kind, "judged_at": _now(), "window": [start, end],
        "plan": "PLAN.md v1.0", "overall": "PASS" if not failed else "FAIL", "failed": failed,
        "tests": results, "metrics": base, "stress_metrics": stress,
        "P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": p5, "P6": p6, "P7": p7,
        "episodes_outside_period_dropped": {"base": dropped, "stress": sdropped},
        "input_sha256": {k: _sha256(Path(v)) for k, v in
                         {"episodes": episodes, "equity": equity, "stress_episodes": stress_episodes,
                          "stress_equity": stress_equity, "neighbours": neighbours}.items()},
        "candidate_hashes": _hash_record(cand), "dev_score": cand["dev_score"], "seed": int(seed),
    }
    _write_new(st.marker(kind, "spent", cid),
               {"candidate_id": cid, "kind": kind, "spent_at": out["judged_at"]})
    _write_new(st.result(kind, cid), out)
    return out


# ---------------------------------------------------------------------------------- status
def status(state_dir: str | Path | None) -> dict[str, Any]:
    st = State(state_dir)
    reg = st.load_registry()["candidates"]
    rows = []
    for cid, c in reg.items():
        row = {"id": cid, "family": c["family"], "n_instruments": len(c["instrument_group"]),
               "dev_score": c["dev_score"], "dev_gates_passed": c["dev_gates_passed"]}
        for kind in ("validation", "sealed"):
            op, sp, rp = (st.marker(kind, "open", cid), st.marker(kind, "spent", cid), st.result(kind, cid))
            row[kind] = {"marker": "none" if not op.exists() else ("spent" if sp.exists() else "unspent"),
                         "result": (_read_json(rp)["overall"] if rp.exists() else None)}
        rows.append(row)
    used = len(st.markers_of("validation", "open"))
    return {"candidates": rows, "validation_markers_used": used,
            "validation_slots_remaining": max(0, MAX_VALIDATION_MARKERS - used),
            "sealed_markers": len(st.markers_of("sealed", "open"))}


# ---------------------------------------------------------------------------------- CLI
def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="gate.py", description=__doc__.split("\n")[0])
    ap.add_argument("--state-dir", default=None, help="state directory (default mt5_bot/reports/gate)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("register")
    r.add_argument("--id", required=True)
    r.add_argument("--family", required=True)
    r.add_argument("--group-file", required=True)
    r.add_argument("--rules-file", required=True)
    r.add_argument("--params-file", required=True)
    r.add_argument("--dev-metrics", required=True)
    r.add_argument("--timeframes", required=True, help="comma separated, e.g. H1,H4")
    r.add_argument("--direction", required=True, choices=["long", "short", "both"])
    r.add_argument("--steps-file", default=None)
    for name in ("open-validation", "open-sealed"):
        o = sub.add_parser(name)
        o.add_argument("--id", required=True)
    for name in ("judge-validation", "judge-sealed"):
        j = sub.add_parser(name)
        j.add_argument("--id", required=True)
        for a in ("episodes", "equity", "stress-episodes", "stress-equity", "neighbours"):
            j.add_argument(f"--{a}", required=True)
        j.add_argument("--source", choices=["tester", "simulator"], default="simulator")
        j.add_argument("--redteam-clear", choices=["yes", "no"], default="no")
        j.add_argument("--reproduction-ok", choices=["yes", "no"], default="no",
                       help="simulator reproduces the tester trades (P7)")
        j.add_argument("--seed", type=int, default=DEFAULT_SEED)
        if name == "judge-sealed":
            j.add_argument("--end-date", default=None, help="export date (inclusive); optional")
    sub.add_parser("status")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = _build_parser().parse_args(argv)
    sd = a.state_dir
    try:
        if a.cmd == "register":
            c = register(sd, a.id, a.family, a.group_file, a.rules_file, a.params_file, a.dev_metrics,
                         [t for t in a.timeframes.split(",") if t], a.direction, a.steps_file)
            print(f"registered {c['id']} dev_score={c['dev_score']:.4f} dev_gates_passed={c['dev_gates_passed']}")
        elif a.cmd == "open-validation":
            open_validation(sd, a.id)
            print(f"validation marker written for {a.id}")
        elif a.cmd == "open-sealed":
            open_sealed(sd, a.id)
            print(f"sealed marker written for {a.id}")
        elif a.cmd in ("judge-validation", "judge-sealed"):
            kind = a.cmd.split("-")[1]
            res = judge(sd, kind, a.id, a.episodes, a.equity, a.stress_episodes, a.stress_equity,
                        a.neighbours, a.source, a.redteam_clear, a.reproduction_ok, a.seed,
                        getattr(a, "end_date", None))
            print(f"{kind} {a.id}: {res['overall']}  failed={res['failed']}")
        elif a.cmd == "status":
            print(json.dumps(status(sd), indent=2, default=_default))
    except GateRefusal as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    except (M.SchemaError, ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
