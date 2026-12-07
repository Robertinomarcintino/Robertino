# -*- coding: utf-8 -*-
"""The ONLY way project code reads bars (PLAN section 4).

Periods (raw server-time axis, epoch of the naive datetime as UTC):
  discovery    time <  1546300800 (2019-01-01 00:00)                      [default of load_bars]
  confirmation 1546300800 <= time < 1669852800; needs the marker file
               mt5_bot/reports/gate/markers/confirmation_open_<candidate_id>.json written by gate.py
               (and no confirmation_spent_<id>.json)
  development  time <  1669852800 (2022-12-01 00:00) = discovery + confirmation; kept ONLY for
               structural/inventory code. Never for research (PLAN v1.1 section 4).
  validation   1669852800 <= time < 1764547200; needs the marker file
               mt5_bot/reports/gate/markers/validation_open_<candidate_id>.json written by gate.py
  structure    all rows, but ONLY the `time` column is returned (structural checks, counts)
  exact        time < 1764547200 (every bar before the sealed period, all three zones of the exact-indicator track, PLAN section 11.2); needs the marker file
               mt5_bot/reports/gate/markers/exact_open_<addendum_id>.json written by gate.py (subcommand open-exact; the id is the addendum's id, same character rule as a
               candidate_id) and no exact_spent_<addendum_id>.json (written by gate.py spend-exact after the one run of that list). Used only by research/p3_exact.
PLAN v1.2: discovery and confirmation are per TRACK of the unit (reports/universe_tracks.csv, looked up by
file_name, then symbol; a unit not in the table is track "none" and raises):
  long    discovery time < 1546300800 (2019-01-01)   confirmation 1546300800 <= time < 1669852800
  recent  discovery time < 1640995200 (2022-01-01)   confirmation 1640995200 <= time < 1669852800
  none    neither (ValueError naming the unit)
Validation, sealed, development and structure limits do not depend on the track.
Sealed data (time >= 1764547200) must never be in the repository: a single such bar raises ValueError.
"""
import gzip
import hashlib
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MT5_ROOT = Path(__file__).resolve().parents[2]
if str(MT5_ROOT / "export") not in sys.path:
    sys.path.insert(0, str(MT5_ROOT / "export"))
import barsbin  # noqa: E402

SEALED_FROM = 1764547200          # 2025-12-01 00:00:00
DISCOVERY_END = 1546300800        # 2019-01-01 00:00:00 (discovery ends 2018-12-31 23:59:59)
RECENT_DISCOVERY_END = 1640995200  # 2022-01-01 00:00:00 (recent track: discovery ends 2021-12-31 23:59:59)
VALIDATION_FROM = 1669852800      # 2022-12-01 00:00:00 (development ends 2022-11-30 23:59:59)
COST_MODEL = "cm-mt5-0.1"
DEFAULT_REPO = "/home/user/robertino-mt5-data"
DEFAULT_MARKER_DIR = MT5_ROOT / "reports" / "gate" / "markers"
PERIODS = ("discovery", "confirmation", "development", "validation", "structure")
EXACT_PERIOD = "exact"            # the exact-indicator track's locked period (module text); not in PERIODS so that m1loader (which imports PERIODS) is unchanged
_LOCKED = ("confirmation", "validation", EXACT_PERIOD)
TF_SECONDS = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600, "H4": 14400, "D1": 86400}
TRACKS = ("long", "recent", "none")
DEFAULT_TRACKS_CSV = MT5_ROOT / "reports" / "universe_tracks.csv"
# PLAN v1.2 section 4: [lo, hi) per track and period; lo None = start of history
TRACK_BOUNDS = {
    "long": {"discovery": (None, DISCOVERY_END), "confirmation": (DISCOVERY_END, VALIDATION_FROM)},
    "recent": {"discovery": (None, RECENT_DISCOVERY_END), "confirmation": (RECENT_DISCOVERY_END, VALIDATION_FROM)},
}
_TRACK_CACHE = {}
_CAND_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")


def export_root(repo, export_name):
    return Path(repo) / export_name


def epoch_text(t, date_only=False):
    """UTC rendering of a raw server-time epoch, no timezone conversion."""
    s = pd.Timestamp(int(t), unit="s").strftime("%Y-%m-%d" if date_only else "%Y-%m-%d %H:%M:%S")
    return s


# ---------------------------------------------------------------------------------------------
# bars
# ---------------------------------------------------------------------------------------------
def find_bars_file(repo, export_name, tf, file_name):
    """bulk/ first, then local/. Returns a Path or None."""
    base = export_root(repo, export_name)
    for sub in ("bulk", "local"):
        for ext in (".bars.gz", ".bars"):
            p = base / sub / "bars" / tf / (file_name + ext)
            if p.is_file():
                return p
    return None


def _check_marker(candidate_id, marker_dir, kind="validation"):
    """Locked bars (`kind` = 'validation', 'confirmation' or 'exact'; for 'exact' the id is the addendum id) are released only while gate.py's marker
    for this candidate is open: `<kind>_open_<id>.json` exists and `<kind>_spent_<id>.json` does not
    (the judge writes the spent file; after that the period is closed again for this candidate)."""
    if kind not in _LOCKED:
        raise ValueError("kind must be one of %s" % (_LOCKED,))
    if not candidate_id or not _CAND_RE.match(str(candidate_id)):
        raise PermissionError("%s period needs a registered candidate_id" % kind)
    d = Path(marker_dir) if marker_dir is not None else DEFAULT_MARKER_DIR
    m = d / ("%s_open_%s.json" % (kind, candidate_id))
    if not m.is_file():
        raise PermissionError("%s is locked: no marker %s (written by gate.py)" % (kind, m.name))
    spent = d / ("%s_spent_%s.json" % (kind, candidate_id))
    if spent.is_file():
        raise PermissionError("%s is closed: marker for %s is spent" % (kind, candidate_id))


def _load_tracks(tracks_csv=None):
    """{name: track} from universe_tracks.csv, read once per path (file_name and symbol both keys;
    file_name wins on a clash)."""
    key = str(Path(tracks_csv) if tracks_csv is not None else DEFAULT_TRACKS_CSV)
    if key not in _TRACK_CACHE:
        df = read_tsv_csv(key)
        m = {}
        for sym, fn, tr in zip(df["symbol"], df["file_name"], df["track"]):
            if tr not in TRACKS:
                raise ValueError("universe_tracks.csv: unknown track %r for %s" % (tr, sym))
            m.setdefault(sym, tr)
        for fn, tr in zip(df["file_name"], df["track"]):
            m[fn] = tr
        _TRACK_CACHE[key] = m
    return _TRACK_CACHE[key]


def read_tsv_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def track_of(symbol_or_file_name, tracks_csv=None):
    """'long' | 'recent' | 'none' for a unit (file_name first, then symbol). A unit that is not in the
    table is 'none'."""
    return _load_tracks(tracks_csv).get(str(symbol_or_file_name), "none")


def period_bounds(track, period, name=None):
    """(lo, hi) epoch bounds, lo <= time < hi (lo None = no lower bound) of 'discovery' or
    'confirmation' for a track. Track 'none' has no discovery or confirmation: ValueError (naming
    `name` if given)."""
    if period not in ("discovery", "confirmation"):
        raise ValueError("period must be 'discovery' or 'confirmation'")
    if track not in TRACKS:
        raise ValueError("unknown track %r" % (track,))
    if track == "none":
        raise ValueError("%s has track none: it has no %s data (PLAN v1.2 section 4)"
                         % (name if name is not None else "unit", period))
    return TRACK_BOUNDS[track][period]


def _decode(path):
    raw = barsbin.load_bars_bin(str(path))
    t = raw["time"]
    n_sealed = int(np.count_nonzero(t >= SEALED_FROM))
    if n_sealed:
        raise ValueError("%s holds %d bar(s) at or after the sealed cut %d; sealed data must never "
                         "be in the repository" % (Path(path).name, n_sealed, SEALED_FROM))
    return raw


def load_bars(repo, export_name, tf, file_name, period="discovery", candidate_id=None,
              marker_dir=None, tracks_csv=None):
    """Bars of one unit restricted to `period` (see module doc). `marker_dir` and `tracks_csv` are
    injectable for tests. discovery / confirmation use the bounds of the unit's track."""
    if period not in PERIODS and period != EXACT_PERIOD:
        raise ValueError("period must be one of %s" % (PERIODS,))
    if period in _LOCKED:
        _check_marker(candidate_id, marker_dir, period)
    bounds = None
    if period in ("discovery", "confirmation"):
        bounds = period_bounds(track_of(file_name, tracks_csv), period, name=file_name)
    path = find_bars_file(repo, export_name, tf, file_name)
    if path is None:
        raise FileNotFoundError("no bars file for %s %s in %s/%s" % (file_name, tf, repo, export_name))
    raw = _decode(path)
    t = raw["time"]
    if period == "structure":
        df = pd.DataFrame({"time": t})
        df.attrs.update(period=period, n=int(len(t)), source=str(path))
        return df
    if bounds is not None:
        lo, hi = bounds
        m = (t < hi) if lo is None else ((t >= lo) & (t < hi))
    elif period == "development":
        m = t < VALIDATION_FROM
    elif period == "exact":
        m = t < SEALED_FROM
    else:
        m = (t >= VALIDATION_FROM) & (t < SEALED_FROM)
    df = pd.DataFrame({"time": t[m]})
    df["dt"] = pd.to_datetime(df["time"], unit="s")
    for k in ("open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        df[k] = raw[k][m]
    df.attrs.update(period=period, point=raw["meta"]["point"], digits=raw["meta"]["digits"],
                    source=str(path), tf=tf, file_name=file_name)
    return df


def read_structure(path, enforce_seal=True):
    """Structural read: decode (validates the format) and return times and meta, NO prices."""
    raw = _decode(path) if enforce_seal else barsbin.load_bars_bin(str(path))
    return {"time": raw["time"], "meta": raw["meta"]}


def file_digest(path):
    """(decompressed size, sha256 hex) of a .bars or .bars.gz file, streamed."""
    h = hashlib.sha256()
    size = 0
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
            size += len(b)
    return size, h.hexdigest()


# ---------------------------------------------------------------------------------------------
# tsv
# ---------------------------------------------------------------------------------------------
def read_tsv(path, key_cols=None):
    """Read a tab-separated export file as strings. Rows whose field count differs from the header
    (an interrupted append) are dropped and counted. With key_cols, the LAST row per key is kept.
    attrs: n_raw, n_bad (list of line numbers), n_dup_removed, header_repeats."""
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        text = f.read()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines:
        df = pd.DataFrame()
        df.attrs.update(n_raw=0, n_bad=[], n_dup_removed=0, header_repeats=0)
        return df
    head = lines[0].rstrip("\r").split("\t")
    rows, bad, rep = [], [], 0
    for i, ln in enumerate(lines[1:], start=2):
        ln = ln.rstrip("\r")
        if ln == "":
            continue
        parts = ln.split("\t")
        if parts == head:
            rep += 1
            continue
        if len(parts) != len(head):
            bad.append(i)
            continue
        rows.append(parts)
    df = pd.DataFrame(rows, columns=head, dtype=str)
    n_raw = len(df)
    dup = 0
    if key_cols:
        missing = [c for c in key_cols if c not in df.columns]
        if missing:
            raise KeyError("key columns %s not in %s" % (missing, Path(path).name))
        before = len(df)
        df = df.drop_duplicates(subset=list(key_cols), keep="last").reset_index(drop=True)
        dup = before - len(df)
    df.attrs.update(n_raw=n_raw, n_bad=bad, n_dup_removed=dup, header_repeats=rep)
    return df


def numeric(df, cols):
    """Convert string columns to float (empty/invalid -> NaN), in place on a copy."""
    out = df.copy()
    for c in cols:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


KEYS = {
    "inventory_bars.tsv": ["symbol", "tf"],
    "spread_by_hour_ticks.tsv": ["symbol", "weekday", "hour"],
    "ticks_by_day.tsv": ["symbol", "day"],
    "spread_by_year_hour_m1.tsv": ["symbol", "year", "hour"],
    "tick_depth.tsv": ["symbol"],
}
INV_INT = ["n_total", "n_presealed", "n_sealed", "first_time", "last_presealed_time", "largest_gap_s",
           "server_first_date_m1", "n_blocks", "n_float_blocks"]


def small_dir(repo, export_name):
    return export_root(repo, export_name) / "small"


def read_small(repo, export_name, name):
    """A small tsv with the documented key (last row per key)."""
    return read_tsv(small_dir(repo, export_name) / name, KEYS.get(name))


def list_units(repo, export_name):
    """Inventory (last row per symbol+tf) with numeric columns parsed (NaN when empty) and `path`,
    the bars file found in the repository ('' if none)."""
    inv = read_small(repo, export_name, "inventory_bars.tsv")
    inv = numeric(inv, INV_INT + ["load_seconds"])
    paths = []
    for sym_file, tf in zip(inv["file_name"], inv["tf"]):
        p = find_bars_file(repo, export_name, tf, sym_file)
        paths.append(str(p) if p else "")
    inv["path"] = paths
    return inv


def data_hash(repo, export_name):
    """sha256 (full hex) of manifest_sha256.tsv, or None if there is no manifest."""
    p = export_root(repo, export_name) / "manifest_sha256.tsv"
    if not p.is_file():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_against_manifest(repo, export_name, tf, file_name):
    """(ok, size, sha256, manifest_size, manifest_sha256) of one uploaded bars file against manifest_sha256.tsv
    (size and SHA-256 of the UNCOMPRESSED .bars). The manifest lists bulk files under 2_send_bulk and local files
    (M15) under 3_keep_local. manifest values are None when the file is not listed."""
    path = find_bars_file(repo, export_name, tf, file_name)
    if path is None:
        raise FileNotFoundError("no bars file for %s %s" % (file_name, tf))
    folder = "3_keep_local" if path.parent.parent.parent.name == "local" else "2_send_bulk"
    want = "%s/bars/%s/%s.bars" % (folder, tf, file_name)
    man = export_root(repo, export_name) / "manifest_sha256.tsv"
    exp = None
    with open(man, "r", encoding="utf-8") as f:
        for ln in f:
            p = ln.rstrip("\r\n").split("\t")
            if p and p[0] == want and len(p) >= 3:
                exp = (int(p[1]), p[2])
                break
    size, sha = file_digest(path)
    return (exp is not None and exp == (size, sha), size, sha, exp[0] if exp else None, exp[1] if exp else None)


def date_range_text(inv, upto=None):
    """'first .. last' (dates) over the inventory's done units; `upto` caps the last date (epoch,
    exclusive), e.g. VALIDATION_FROM for development-only outputs."""
    d = inv[(inv["status"] == "done") & inv["first_time"].notna()]
    if len(d) == 0:
        return "no data"
    first = int(d["first_time"].min())
    last = int(d["last_presealed_time"].max())
    if upto is not None and last >= upto:
        last = upto - 1
    return "%s .. %s" % (epoch_text(first, True), epoch_text(last, True))
