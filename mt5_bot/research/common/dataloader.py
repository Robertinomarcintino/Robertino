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
VALIDATION_FROM = 1669852800      # 2022-12-01 00:00:00 (development ends 2022-11-30 23:59:59)
COST_MODEL = "cm-mt5-0.1"
DEFAULT_REPO = "/home/user/robertino-mt5-data"
DEFAULT_MARKER_DIR = MT5_ROOT / "reports" / "gate" / "markers"
PERIODS = ("discovery", "confirmation", "development", "validation", "structure")
_LOCKED = ("confirmation", "validation")
TF_SECONDS = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600, "H4": 14400, "D1": 86400}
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
    """Locked bars (`kind` = 'validation' or 'confirmation') are released only while gate.py's marker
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


def _decode(path):
    raw = barsbin.load_bars_bin(str(path))
    t = raw["time"]
    n_sealed = int(np.count_nonzero(t >= SEALED_FROM))
    if n_sealed:
        raise ValueError("%s holds %d bar(s) at or after the sealed cut %d; sealed data must never "
                         "be in the repository" % (Path(path).name, n_sealed, SEALED_FROM))
    return raw


def load_bars(repo, export_name, tf, file_name, period="discovery", candidate_id=None,
              marker_dir=None):
    """Bars of one unit restricted to `period` (see module doc). `marker_dir` is injectable for tests."""
    if period not in PERIODS:
        raise ValueError("period must be one of %s" % (PERIODS,))
    if period in _LOCKED:
        _check_marker(candidate_id, marker_dir, period)
    path = find_bars_file(repo, export_name, tf, file_name)
    if path is None:
        raise FileNotFoundError("no bars file for %s %s in %s/%s" % (file_name, tf, repo, export_name))
    raw = _decode(path)
    t = raw["time"]
    if period == "structure":
        df = pd.DataFrame({"time": t})
        df.attrs.update(period=period, n=int(len(t)), source=str(path))
        return df
    if period == "discovery":
        m = t < DISCOVERY_END
    elif period == "confirmation":
        m = (t >= DISCOVERY_END) & (t < VALIDATION_FROM)
    elif period == "development":
        m = t < VALIDATION_FROM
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
