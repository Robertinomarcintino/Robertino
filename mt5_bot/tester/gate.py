"""gate.py - the judge. Confirmation, validation and sealed periods are opened and judged here, once each.

Implements PLAN.md v1.1 section 3.3 (discovery -> confirmation -> validation slots -> champion = highest
CONFIRMATION score among validation passers), section 4 ("Confirmation / Validation is locked by code")
and section 6 ("Checked by gate.py, not by opinion").

PLAN v1.2: a candidate has one track (long | recent); its group contains only instruments of that track
(reports/universe_tracks.csv) and its confirmation window is that of the track. Budgets are global.

Life cycle: discovery (no gate involvement) -> register -> open-confirmation -> judge-confirmation ->
open-validation -> judge-validation -> open-sealed -> judge-sealed. `leaderboard` and `status` read only.

State directory (default ``mt5_bot/reports/gate``, injectable with ``--state-dir`` / ``state_dir=``):
    registry.json                              registered candidates (the only file that is rewritten,
                                               atomically, and only by ``register``)
    markers/<kind>_open_<id>.json              written by open-<kind>   (never edited/deleted)
    markers/<kind>_spent_<id>.json             written by judge-<kind>  (= "marker is spent")
    <kind>_result_<id>.json                    written once by judge-<kind> (exclusive create)
    leaderboard.json                           written by ``leaderboard`` (a report, overwritten)
    where <kind> is confirmation | validation | sealed. The exact-indicator track (D-138) has its own list-level markers
    markers/exact_open_<addendum_id>.json (open-exact), markers/exact_spent_<addendum_id>.json (spend-exact) and the
    append-only markers/exact_starts_<addendum_id>.jsonl (written by the runner). A marker is never edited: "spent" is a second,
    new file. Nothing here deletes or overwrites a marker or a result.

Input files (CSV with header): episodes (episode_id,symbol,entry_time,exit_time,net_pnl[,direction,
risk_amount]); equity (date,equity). JSON: neighbours (list of metric dicts as produced by
``metrics.compute_all``), discovery-metrics (compute_all dict, used only for the shrinkage report),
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

from research.common import dataloader as dl   # noqa: E402
from sim import metrics as M            # noqa: E402
from sim import proof as P              # noqa: E402
from sim import score as S              # noqa: E402

DEFAULT_STATE_DIR = _MT5 / "reports" / "gate"
MAX_CONFIRMATION_MARKERS = 30     # PLAN 3.3 step 2 / s8
MAX_VALIDATION_MARKERS = 3
CONFIRMATION_WINDOW = ("2019-01-01", "2022-11-30")     # long track (PLAN v1.2: see confirmation_window)
TRACKS = ("long", "recent")
RECENT_NOTE = "11-month confirmation"
VALIDATION_WINDOW = ("2022-12-01", "2025-11-30")
DEFAULT_REGISTRY_CSV = _MT5 / "reports" / "registry.csv"
SHRINK_KEYS = ("win_rate", "profit_factor", "reward_to_risk", "max_drawdown", "annual_return",
               "return_over_dd", "profitable_month_share", "best_month_share", "n_episodes")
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


def confirmation_window(track: str) -> tuple[str, str]:
    """(first date, last date) inclusive of the confirmation window of a track, from the data loader's
    epoch bounds (single source): long 2019-01-01..2022-11-30, recent 2022-01-01..2022-11-30."""
    lo, hi = dl.period_bounds(track, "confirmation")
    return (str(pd.Timestamp(lo, unit="s").date()), str((pd.Timestamp(hi, unit="s") - pd.Timedelta(days=1)).date()))


def window_months(window: tuple[str, str]) -> int:
    """Number of calendar months spanned by a window of whole months."""
    return (pd.Period(window[1], "M") - pd.Period(window[0], "M")).n + 1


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
             rules_file: str | Path, params_file: str | Path,
             timeframes: list[str], direction: str, steps_file: str | Path | None = None,
             discovery_metrics_file: str | Path | None = None, track: str | None = None,
             tracks_csv: str | Path | None = None) -> dict[str, Any]:
    """Store a candidate (PLAN s2 "Unit of comparison": rules + parameters + instrument group
    (>= 5 instruments) + timeframe(s) + direction mode) with the sha256 of each file. PLAN v1.2: ``track``
    ('long' | 'recent') is required and EVERY instrument of the group must have that track in
    reports/universe_tracks.csv (``tracks_csv`` injectable); offenders are listed in the refusal. No metrics are
    stored at registration (PLAN v1.1); the optional discovery metrics are kept only for the
    shrinkage report. Refuses a duplicate id or an already registered rules hash."""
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
    if track not in TRACKS:
        raise GateRefusal("track is required and must be 'long' or 'recent'")
    try:
        tracks = {sym: dl.track_of(sym, tracks_csv) for sym in group}
    except (OSError, ValueError, KeyError) as exc:
        raise GateRefusal(f"universe_tracks.csv cannot be read: {exc}")
    bad = {sym: t for sym, t in tracks.items() if t != track}
    if bad:
        raise GateRefusal(f"instruments not on track {track!r}: "
                          + ", ".join(f"{sym} ({t})" for sym, t in sorted(bad.items())))
    rules_hash = _sha256(files["rules"])
    for other_id, other in reg["candidates"].items():
        if other["files"]["rules"]["sha256"] == rules_hash:
            raise GateRefusal(f"rules file hash already registered under candidate {other_id!r}")
    params = _read_json(files["params"])
    if not isinstance(params, dict):
        raise GateRefusal("params file must contain a JSON object")
    steps = _read_json(Path(steps_file)) if steps_file else {}
    disc = _read_json(Path(discovery_metrics_file)) if discovery_metrics_file else None
    if disc is not None and not isinstance(disc, dict):
        raise GateRefusal("discovery metrics file must contain a JSON object")
    reg["candidates"][cid] = {
        "id": cid, "family": family, "instrument_group": sorted(group),
        "group_sha256": hashlib.sha256("\n".join(sorted(group)).encode()).hexdigest(),
        "timeframes": list(timeframes), "direction": direction, "params": params, "steps": steps,
        "track": track,
        "files": {r: {"path": str(p.resolve()), "sha256": _sha256(p)} for r, p in files.items()},
        "discovery_metrics": disc, "registered_at": _now(), "order": len(reg["candidates"]),
    }
    st.save_registry(reg)
    return reg["candidates"][cid]


# ---------------------------------------------------------------------------------- open
def _hash_record(cand: dict[str, Any]) -> dict[str, str]:
    return {r: i["sha256"] for r, i in cand["files"].items()}


def _read_result(st: State, kind: str, cid: str) -> dict[str, Any] | None:
    p = st.result(kind, cid)
    return _read_json(p) if p.exists() else None


def confirmation_t1_t8(result: dict[str, Any]) -> tuple[bool, list[str], list[str]]:
    """Recompute T1-T8 from the metrics stored in a confirmation result (not from a stored flag).
    T9 is not required at confirmation (PLAN 3.3 step 2: "fails any gate T1-T8")."""
    rep = S.gates(result["metrics"], "confirmation", result.get("stress_metrics"))
    failed = [g for g in rep["failed"] if g != "T9"]
    return (not failed and not rep["not_evaluated"]), failed, rep["not_evaluated"]


def open_confirmation(state_dir: str | Path | None, cid: str) -> dict[str, Any]:
    """PLAN 3.3 step 2 / s8: at most 30 confirmation markers for the whole project (spent ones
    count), one per candidate, registered candidates only, files must still match their hashes."""
    st = State(state_dir)
    cand = _candidate(st, cid)
    if st.marker("confirmation", "open", cid).exists():
        raise GateRefusal(f"confirmation already opened for {cid!r} (one per candidate)")
    if len(st.markers_of("confirmation", "open")) >= MAX_CONFIRMATION_MARKERS:
        raise GateRefusal(f"all {MAX_CONFIRMATION_MARKERS} confirmation runs of the project are used")
    _check_hashes(cand)
    m = {"candidate_id": cid, "kind": "confirmation", "opened_at": _now(), "hashes": _hash_record(cand),
         "track": cand.get("track", "long"), "window": list(confirmation_window(cand.get("track", "long")))}
    _write_new(st.marker("confirmation", "open", cid), m)
    return m


def open_validation(state_dir: str | Path | None, cid: str) -> dict[str, Any]:
    """PLAN s4/s6: at most 3 validation markers for the whole project (spent ones count), one per
    candidate; only for a registered candidate whose files still match their hashes and whose
    CONFIRMATION result passes T1-T8 (recomputed here with score.gates; missing stress metrics =
    T8 not evaluated = refused; no confirmation result = refused)."""
    st = State(state_dir)
    cand = _candidate(st, cid)
    if st.marker("validation", "open", cid).exists():
        raise GateRefusal(f"validation already opened for {cid!r} (one per candidate)")
    if len(st.markers_of("validation", "open")) >= MAX_VALIDATION_MARKERS:
        raise GateRefusal(f"all {MAX_VALIDATION_MARKERS} validation slots of the project are used")
    conf = _read_result(st, "confirmation", cid)
    if conf is None:
        raise GateRefusal(f"{cid!r} has no confirmation result; confirm it first")
    ok, failed, not_eval = confirmation_t1_t8(conf)
    if not ok:
        raise GateRefusal(f"{cid!r} does not pass the confirmation gates T1-T8: failed={failed} "
                          f"not_evaluated={not_eval}")
    _check_hashes(cand)
    m = {"candidate_id": cid, "kind": "validation", "opened_at": _now(), "hashes": _hash_record(cand),
         "window": list(VALIDATION_WINDOW), "confirmation_score": conf["score"]}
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
    highest CONFIRMATION score among all validation passers (ties: earlier registration wins)."""
    st = State(state_dir)
    cand = _candidate(st, cid)
    if st.markers_of("sealed", "open"):
        raise GateRefusal("a sealed marker already exists in this project (one sealed run, ever)")
    reg = st.load_registry()["candidates"]
    passers = []
    for oid, oc in reg.items():
        rp = st.result("validation", oid)
        if rp.exists() and _read_json(rp).get("overall") == "PASS":
            passers.append(dict(oc, confirmation_score=_read_result(st, "confirmation", oid)["score"]))
    if cid not in {c["id"] for c in passers}:
        raise GateRefusal(f"{cid!r} has not passed validation")
    best = sorted(passers, key=lambda c: (-c["confirmation_score"], c["order"]))[0]
    if best["id"] != cid:
        raise GateRefusal(f"{cid!r} is not the champion: {best['id']!r} has the highest confirmation "
                          f"score ({best['confirmation_score']:.4f}) among validation passers")
    _check_hashes(cand)
    m = {"candidate_id": cid, "kind": "sealed", "opened_at": _now(), "hashes": _hash_record(cand),
         "confirmation_score": best["confirmation_score"], "start": SEALED_START}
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


def _shrinkage(conf: dict[str, Any], disc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Shrinkage per metric = confirmation value minus discovery value (negative = got worse; for
    max_drawdown and best_month_share positive = got worse). NaN where either side is undefined or
    inf - inf. Includes 'score' when both sides can be scored."""
    if not disc:
        return None
    out: dict[str, Any] = {}
    for k in SHRINK_KEYS:
        if k in conf and k in disc:
            try:
                out[k] = float(conf[k]) - float(disc[k])
            except (TypeError, ValueError):
                out[k] = math.nan
    try:
        out["score"] = S.score(conf) - S.score(disc)
    except (ValueError, KeyError):
        out["score"] = math.nan
    return out


def _try_score(m: dict[str, Any]) -> float | None:
    try:
        return S.score(m)
    except (ValueError, KeyError):
        return None


def judge(state_dir: str | Path | None, kind: str, cid: str, episodes: str | Path, equity: str | Path,
          stress_episodes: str | Path, stress_equity: str | Path, neighbours: str | Path | None = None,
          source: str = "simulator", redteam_clear: str | bool = "no",
          reproduction_ok: str | bool = "no", seed: int = DEFAULT_SEED,
          end_date: str | None = None) -> dict[str, Any]:
    """Judge one period and write the result once.

    confirmation: gates T1-T8 (T9 reported with the validation figure 200, not required), score, and
      shrinkage versus the stored discovery metrics. Overall PASS = T1-T8 passed. No P2-P7.
    validation / sealed: P1-P5 (P5 validation only), P6 (validation only), P7 as in PLAN s6.
    Everything is computed in memory first: bad input raises before any file is written, so a typo
    does not burn the marker. Then the spent marker is written, then the result.
    Validation PASS needs T1-T9, P2, P3, P4, P5, P6 (--redteam-clear yes), P7 (source 'tester' AND
    --reproduction-ok yes); sealed PASS needs P1-P4 and P7. Episodes and equity are cut to the period
    (episodes by first entry date, PLAN s4); the number dropped is recorded. Each period's equity is
    expected to start from the 10,000 starting equity.
    """
    assert kind in ("confirmation", "validation", "sealed")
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
    if kind == "confirmation":
        start, end = confirmation_window(cand.get("track", "long"))
    elif kind == "validation":
        start, end = VALIDATION_WINDOW
    else:
        start, end = SEALED_START, end_date

    def prep(ep_path: str | Path, eq_path: str | Path) -> tuple[pd.DataFrame, pd.Series, int]:
        ep_all = load_episodes_csv(ep_path)
        ep = M.episodes_in_period(ep_all, start, end)
        eq = M.equity_in_period(load_equity_csv(eq_path), start, end)
        return ep, eq, len(ep_all) - len(ep)

    ep, eq, dropped = prep(episodes, equity)
    sep, seq, sdropped = prep(stress_episodes, stress_equity)
    base = M.compute_all(ep, eq)
    stress = M.compute_all(sep, seq)
    inputs = {"episodes": episodes, "equity": equity, "stress_episodes": stress_episodes,
              "stress_equity": stress_equity}
    common = {
        "candidate_id": cid, "kind": kind, "judged_at": _now(), "window": [start, end],
        "plan": "PLAN.md v1.1", "metrics": base, "stress_metrics": stress, "source": source,
        "episodes_outside_period_dropped": {"base": dropped, "stress": sdropped},
        "candidate_hashes": _hash_record(cand),
    }

    if kind == "confirmation":
        rep = S.gates(base, "confirmation", stress)
        failed = [g for g in rep["failed"] if g != "T9"]
        ok = not failed and not rep["not_evaluated"]
        out = dict(common, **{
            "input_sha256": {k: _sha256(Path(v)) for k, v in inputs.items()},
            "track": cand.get("track", "long"), "window_months": window_months((start, end)),
            "note": RECENT_NOTE if cand.get("track", "long") == "recent" else None,
            "gates": rep, "t9_required": False, "failed": failed, "not_evaluated": rep["not_evaluated"],
            "overall": "PASS" if ok else "FAIL", "score": _try_score(base),
            "discovery_metrics": cand.get("discovery_metrics"),
            "shrinkage": _shrinkage(base, cand.get("discovery_metrics")),
        })
    else:
        if neighbours is None:
            raise GateRefusal(f"{kind} needs a neighbours file")
        inputs["neighbours"] = neighbours
        neigh = _read_json(Path(neighbours))
        if not isinstance(neigh, list):
            raise M.SchemaError("neighbours file must be a JSON list of metric dicts")
        expected = len(P.enumerate_neighbours(cand["params"], cand["steps"]))
        p1 = S.gates(base, kind, stress)
        p2 = P.walk_forward_folds(eq, kind)
        p3 = P.across_instruments(ep, cand["instrument_group"])
        p4 = P.parameter_neighbours(neigh, expected)
        p5 = (P.block_bootstrap_p(P.daily_returns(P.weekday_equity(eq)), seed) | {"applied": True}) \
            if kind == "validation" \
            else {"applied": False, "passed": None, "note": "not applied on the sealed period (PLAN 6 P5)"}
        p6 = {"redteam_clear": redteam, "applied": kind == "validation"}
        p7 = {"source": source, "reproduction_ok": repro, "passed": source == "tester" and repro}
        results = {"P1": p1["passed"], "P2": p2["passed"], "P3": p3["passed"], "P4": p4["passed"],
                   "P7": p7["passed"]}
        if kind == "validation":
            results["P5"] = p5["passed"]
            results["P6"] = redteam
        failed = sorted(k for k, v in results.items() if v is not True)
        conf = _read_result(st, "confirmation", cid)
        out = dict(common, **{
            "input_sha256": {k: _sha256(Path(v)) for k, v in inputs.items()},
            "overall": "PASS" if not failed else "FAIL", "failed": failed, "tests": results,
            "P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": p5, "P6": p6, "P7": p7,
            "seed": int(seed), "confirmation_score": conf["score"] if conf else None,
        })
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
        row = {"id": cid, "family": c["family"], "track": c.get("track", "long"),
               "n_instruments": len(c["instrument_group"])}
        for kind in ("confirmation", "validation", "sealed"):
            op, sp = st.marker(kind, "open", cid), st.marker(kind, "spent", cid)
            r = _read_result(st, kind, cid)
            row[kind] = {"marker": "none" if not op.exists() else ("spent" if sp.exists() else "unspent"),
                         "result": r["overall"] if r else None}
            if kind == "confirmation":
                row[kind]["score"] = r["score"] if r else None
        rows.append(row)
    used_c = len(st.markers_of("confirmation", "open"))
    used_v = len(st.markers_of("validation", "open"))
    return {"candidates": rows,
            "confirmation_markers_used": used_c,
            "confirmation_budget_remaining": max(0, MAX_CONFIRMATION_MARKERS - used_c),
            "validation_markers_used": used_v,
            "validation_slots_remaining": max(0, MAX_VALIDATION_MARKERS - used_v),
            "sealed_markers": len(st.markers_of("sealed", "open"))}


def count_variants(registry_csv: str | Path | None) -> int | None:
    """N = number of data rows in reports/registry.csv (PLAN s6); None if the file is missing."""
    p = Path(registry_csv) if registry_csv else DEFAULT_REGISTRY_CSV
    if not p.is_file():
        return None
    lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return max(0, len(lines) - 1)


def leaderboard(state_dir: str | Path | None, registry_csv: str | Path | None = None) -> dict[str, Any]:
    """PLAN 3.3 steps 2-4. All candidates with a confirmation result: metrics, score, T1-T8 gates,
    shrinkage vs discovery, Pareto-front flag (among those that passed T1-T8, via score.pareto_front)
    and the suggested validation slots (``choose_validation_slots`` on the T1-T8 passers, ranked by
    confirmation score, max 3; it does not account for slots already used). N is shown. Writes
    leaderboard.json (a report; overwritten each time)."""
    st = State(state_dir)
    reg = st.load_registry()["candidates"]
    rows, passers = [], []
    for cid, c in reg.items():
        r = _read_result(st, "confirmation", cid)
        if r is None:
            continue
        ok = r["overall"] == "PASS"
        trk = c.get("track", "long")
        row = {"id": cid, "family": c["family"], "instrument_group": c["instrument_group"],
               "track": trk, "note": RECENT_NOTE if trk == "recent" else None,
               "window": r["window"], "window_months": r.get("window_months"), "passed_t1_t8": ok, "failed_gates": r["failed"], "score": r["score"],
               "metrics": r["metrics"], "stress_metrics": r["stress_metrics"],
               "gates": {k: g["passed"] for k, g in r["gates"]["gates"].items()},
               "shrinkage": r["shrinkage"], "on_pareto_front": False, "suggested_slot": None}
        rows.append(row)
        if ok:
            passers.append({"id": cid, "family": c["family"], "instrument_group": c["instrument_group"],
                            "metrics": r["metrics"], "stress_metrics": r["stress_metrics"]})
    front = {c["id"] for c in S.pareto_front(passers)} if passers else set()
    slots = S.choose_validation_slots(passers) if passers else []
    for row in rows:
        row["on_pareto_front"] = row["id"] in front
        for i, sl in enumerate(slots, 1):
            if sl["id"] == row["id"]:
                row["suggested_slot"] = i
    rows.sort(key=lambda r: (-(r["score"] if r["score"] is not None else -1), r["id"]))
    out = {"generated_at": _now(), "plan": "PLAN.md v1.1", "N_variants": count_variants(registry_csv),
           "n_confirmed": len(rows), "n_passed_t1_t8": len(passers), "candidates": rows,
           "suggested_validation_slots": [s_["id"] for s_ in slots],
           "confirmation_budget_remaining": status(state_dir)["confirmation_budget_remaining"]}
    st.dir.mkdir(parents=True, exist_ok=True)
    with open(st.dir / "leaderboard.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, sort_keys=True, default=_default)
        f.write("\n")
    return out


def format_leaderboard(lb: dict[str, Any]) -> str:
    n = lb["N_variants"]
    lines = [f"N (variants tried) = {n if n is not None else 'unknown'}   confirmed = {lb['n_confirmed']}   "
             f"passed T1-T8 = {lb['n_passed_t1_t8']}   confirmation budget left = "
             f"{lb['confirmation_budget_remaining']}",
             f"{'id':<14}{'trk':<7}{'score':>7} {'gates':<6}{'PF':>6}{'WR':>6}{'RR':>6}{'MDD':>7}{'mo%':>6}"
             f"{'ret/dd':>7} {'pareto':<6}{'slot':<5}{'d_score':>8}"]
    for r in lb["candidates"]:
        m = r["metrics"]
        sc = f"{r['score']:.1f}" if r["score"] is not None else "-"
        ds = r["shrinkage"]["score"] if r["shrinkage"] else None
        lines.append(f"{r['id']:<14}{r['track']:<7}{sc:>7} {'PASS' if r['passed_t1_t8'] else 'DROP':<6}"
                     f"{m['profit_factor']:>6.2f}{m['win_rate']:>6.2f}{m['reward_to_risk']:>6.2f}"
                     f"{m['max_drawdown']:>7.3f}{m['profitable_month_share']:>6.2f}{m['return_over_dd']:>7.2f} "
                     f"{'yes' if r['on_pareto_front'] else '':<6}{r['suggested_slot'] or '':<5}"
                     f"{(f'{ds:+.1f}' if ds is not None and not math.isnan(ds) else '-'):>8}"
                     + (f"  [{r['note']}]" if r["note"] else ""))
    lines.append("suggested validation slots: " + (", ".join(lb["suggested_validation_slots"]) or "none"))
    return "\n".join(lines)


# ---------------------------------------------------------------------------------- exact-indicator track (PLAN 11.2, D-138)
EXACT_KIND = "exact"


def _count_in_text(text: str, n: int) -> bool:
    """True when the whole number ``n`` stands in ``text`` as a word of its own (plain digits, or digits with comma thousands separators)."""
    forms = {str(n), f"{n:,}"}
    import re
    return any(re.search(r"(?<![0-9A-Za-z.,])" + re.escape(f) + r"(?![0-9A-Za-z]|[.,][0-9])", text) for f in forms)


OTHER_LIST_SCHEMAS = ("p3_settle_bb_defs/1",)        # frozen lists of other sections that this gate may lock (run log D-158): a JSON object with schema, addendum, n_units, units


def _read_frozen_list(lp: Path, list_sha: str) -> tuple[int, dict[str, Any]]:
    """(number of units, header) of a frozen list. A list whose ``schema`` is one of OTHER_LIST_SCHEMAS is read here: every unit must be an object with a ``variant_id`` of its own.
    Every other list must parse with the exact-indicator engine's schema (research/p3_exact/units.py), as before."""
    raw = None
    try:
        raw = json.loads(lp.read_text(encoding="utf-8"))
    except Exception:                                          # noqa: BLE001 - not plain JSON: left to the engine's reader below
        raw = None
    if isinstance(raw, dict) and raw.get("schema") in OTHER_LIST_SCHEMAS:
        units = raw.get("units")
        if not isinstance(units, list) or not units or not all(isinstance(u, dict) and isinstance(u.get("variant_id"), str) and u["variant_id"] for u in units):
            raise GateRefusal(f"the list of schema {raw.get('schema')!r} does not hold units with a variant_id each")
        ids = [u["variant_id"] for u in units]
        if len(set(ids)) != len(ids):
            raise GateRefusal("the list names a variant_id more than once")
        return len(units), raw
    from research.p3_exact import units as U
    try:
        units, header, _ = U.load_unit_list(lp, list_sha)
    except Exception as exc:                                  # noqa: BLE001 - any parse failure is a refusal
        raise GateRefusal(f"the unit list does not parse with the engine schema: {type(exc).__name__}: {exc}")
    return len(units), header


def open_exact(state_dir: str | Path | None, addendum_id: str, addendum_file: str | Path, list_file: str | Path) -> dict[str, Any]:
    """Opens the locked period ``exact`` (all bars before the sealed period) for ONE frozen unit list: writes markers/exact_open_<addendum_id>.json. Refuses unless
    (1) the addendum file exists and is readable text; (2) it contains the unit list's SHA-256 (hex, as text, any case) and the number of units; (3) the list parses with the engine's schema
    (research/p3_exact/units.py) and its ``n_units`` and ``addendum`` fields agree (n_units = the units in the list = the count in the addendum text; addendum = ``addendum_id``);
    (4) no exact open or spent marker exists for the id. The marker stores addendum id, SHA-256 of the addendum file, SHA-256 of the list, number of units and the time written."""
    if not addendum_id or not dl._CAND_RE.match(str(addendum_id)):
        raise GateRefusal(f"addendum id {addendum_id!r} is not allowed (letters, digits, '_', '.', '-')")
    st = State(state_dir)
    if st.marker(EXACT_KIND, "open", addendum_id).exists() or st.marker(EXACT_KIND, "spent", addendum_id).exists():
        raise GateRefusal(f"an exact marker (open or spent) already exists for {addendum_id!r}: one list, one run")
    ap, lp = Path(addendum_file), Path(list_file)
    if not ap.is_file():
        raise GateRefusal(f"addendum file {ap} does not exist")
    if not lp.is_file():
        raise GateRefusal(f"unit list {lp} does not exist")
    list_sha = _sha256(lp)
    text = ap.read_text(encoding="utf-8", errors="replace")
    if list_sha not in text.lower():
        raise GateRefusal(f"the addendum does not contain the unit list's SHA-256 {list_sha}")
    n, header = _read_frozen_list(lp, list_sha)
    if header.get("n_units") is None or int(header["n_units"]) != n:
        raise GateRefusal(f"the list's n_units is {header.get('n_units')!r}, it holds {n} units")
    if header.get("addendum") != addendum_id:
        raise GateRefusal(f"the list's addendum field is {header.get('addendum')!r}, not {addendum_id!r}")
    if not _count_in_text(text.lower().replace(list_sha, " "), n):             # the count is looked for outside the hash text (digits inside it are not a count)
        raise GateRefusal(f"the addendum does not contain the number of units ({n})")
    m = {"kind": EXACT_KIND, "addendum_id": addendum_id, "addendum_sha256": _sha256(ap), "list_sha256": list_sha, "n_units": n, "written_at": _now()}
    _write_new(st.marker(EXACT_KIND, "open", addendum_id), m)
    return m


def exact_open_marker(state_dir: str | Path | None, addendum_id: str) -> dict[str, Any]:
    """The open marker's content; GateRefusal when it does not exist or is spent."""
    st = State(state_dir)
    if st.marker(EXACT_KIND, "spent", addendum_id).exists():
        raise GateRefusal(f"the exact marker for {addendum_id!r} is spent: one list, one run")
    mp = st.marker(EXACT_KIND, "open", addendum_id)
    if not mp.is_file():
        raise GateRefusal(f"no exact marker for {addendum_id!r} (gate.py open-exact writes it)")
    return _read_json(mp)


def record_exact_start(state_dir: str | Path | None, addendum_id: str, list_sha256: str, run_id: str) -> Path:
    """Appends one line (time, list hash, run id) to markers/exact_starts_<id>.jsonl before the first unit runs. Never rewritten."""
    st = State(state_dir)
    st.markers.mkdir(parents=True, exist_ok=True)
    p = st.markers / f"exact_starts_{addendum_id}.jsonl"
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": _now(), "list_sha256": list_sha256, "run_id": run_id, "addendum_id": addendum_id}, sort_keys=True) + "\n")
    return p


def spend_exact(state_dir: str | Path | None, addendum_id: str, run_id: str) -> dict[str, Any]:
    """Writes markers/exact_spent_<id>.json (exclusive create) with the run id. Needs the open marker; after this the loader's period ``exact`` is closed for the id."""
    if not run_id:
        raise GateRefusal("spend-exact needs the run id")
    om = exact_open_marker(state_dir, addendum_id)
    st = State(state_dir)
    m = {"kind": EXACT_KIND, "addendum_id": addendum_id, "list_sha256": om["list_sha256"], "run_id": run_id, "spent_at": _now()}
    _write_new(st.marker(EXACT_KIND, "spent", addendum_id), m)
    return m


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
    r.add_argument("--discovery-metrics", default=None, help="stored for the shrinkage report only")
    r.add_argument("--timeframes", required=True, help="comma separated, e.g. H1,H4")
    r.add_argument("--direction", required=True, choices=["long", "short", "both"])
    r.add_argument("--steps-file", default=None)
    r.add_argument("--track", required=True, choices=list(TRACKS), help="PLAN v1.2 section 4")
    r.add_argument("--tracks-csv", default=None, help="default mt5_bot/reports/universe_tracks.csv")
    for name in ("open-confirmation", "open-validation", "open-sealed"):
        o = sub.add_parser(name)
        o.add_argument("--id", required=True)
    for name in ("judge-confirmation", "judge-validation", "judge-sealed"):
        j = sub.add_parser(name)
        j.add_argument("--id", required=True)
        for a in ("episodes", "equity", "stress-episodes", "stress-equity"):
            j.add_argument(f"--{a}", required=True)
        if name != "judge-confirmation":
            j.add_argument("--neighbours", required=True)
        else:
            j.add_argument("--source", choices=["tester", "simulator"], default="simulator")
            continue
        j.add_argument("--source", choices=["tester", "simulator"], default="simulator")
        j.add_argument("--redteam-clear", choices=["yes", "no"], default="no")
        j.add_argument("--reproduction-ok", choices=["yes", "no"], default="no",
                       help="simulator reproduces the tester trades (P7)")
        j.add_argument("--seed", type=int, default=DEFAULT_SEED)
        if name == "judge-sealed":
            j.add_argument("--end-date", default=None, help="export date (inclusive); optional")
    oe = sub.add_parser("open-exact", help="opens the period 'exact' for ONE frozen unit list (D-138)")
    oe.add_argument("--addendum-id", required=True)
    oe.add_argument("--addendum-file", required=True)
    oe.add_argument("--units", required=True, help="the frozen unit list (JSON)")
    se = sub.add_parser("spend-exact", help="closes the period 'exact' for the id after its one run (the runner does this itself)")
    se.add_argument("--addendum-id", required=True)
    se.add_argument("--run-id", required=True)
    sub.add_parser("status")
    lb = sub.add_parser("leaderboard")
    lb.add_argument("--registry-csv", default=None, help="variant registry for N (default reports/registry.csv)")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = _build_parser().parse_args(argv)
    sd = a.state_dir
    try:
        if a.cmd == "register":
            c = register(sd, a.id, a.family, a.group_file, a.rules_file, a.params_file,
                         [t for t in a.timeframes.split(",") if t], a.direction, a.steps_file,
                         a.discovery_metrics, a.track, a.tracks_csv)
            print(f"registered {c['id']}")
        elif a.cmd == "open-confirmation":
            open_confirmation(sd, a.id)
            print(f"confirmation marker written for {a.id}")
        elif a.cmd == "open-validation":
            open_validation(sd, a.id)
            print(f"validation marker written for {a.id}")
        elif a.cmd == "open-sealed":
            open_sealed(sd, a.id)
            print(f"sealed marker written for {a.id}")
        elif a.cmd == "open-exact":
            m = open_exact(sd, a.addendum_id, a.addendum_file, a.units)
            print(f"exact marker written for {a.addendum_id} (list sha256 {m['list_sha256']}, {m['n_units']} units)")
        elif a.cmd == "spend-exact":
            spend_exact(sd, a.addendum_id, a.run_id)
            print(f"exact marker spent for {a.addendum_id} (run {a.run_id})")
        elif a.cmd in ("judge-confirmation", "judge-validation", "judge-sealed"):
            kind = a.cmd.split("-")[1]
            res = judge(sd, kind, a.id, a.episodes, a.equity, a.stress_episodes, a.stress_equity,
                        getattr(a, "neighbours", None), a.source, getattr(a, "redteam_clear", "no"),
                        getattr(a, "reproduction_ok", "no"), getattr(a, "seed", DEFAULT_SEED),
                        getattr(a, "end_date", None))
            print(f"{kind} {a.id}: {res['overall']}  failed={res['failed']}")
        elif a.cmd == "leaderboard":
            print(format_leaderboard(leaderboard(sd, a.registry_csv)))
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
