# -*- coding: utf-8 -*-
"""Point-in-time reader of the stored outside data.

load_series(name, period="discovery", track="long") -> Series(dates, values, available_from)
asof(name, times, period="discovery", track="long") -> values at bar times (server-time epoch seconds)
ext_data_hash() -> SHA-256 over the sorted manifest entries (series name + file SHA-256)

Period bounds are those of research/common/dataloader.py (period_bounds, SEALED_FROM, VALIDATION_FROM); locked periods
are refused the same way (marker file written by gate.py). A row is served only if BOTH its observation date and its
available_from lie before the period's upper bound; the lower bound is not applied (older rows are past information a
rule is allowed to know). Rows with available_from 'unknown' are never served.
"""
import calendar
import datetime as dt
import os
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np

from . import rules
from .store import cache_dir, manifest_hash, read_manifest, sha256_file

_MT5 = Path(__file__).resolve().parents[1]
if str(_MT5) not in sys.path:
    sys.path.insert(0, str(_MT5))
from research.common import dataloader as _dl  # noqa: E402

Series = namedtuple("Series", "name dates values available_from meta")


def _bounds(period, track, candidate_id=None, marker_dir=None):
    """Upper bound (epoch, exclusive) for the period. Same rules as research.common.dataloader.load_bars."""
    if period not in _dl.PERIODS:
        raise ValueError("period must be one of %s" % (_dl.PERIODS,))
    if period in _dl._LOCKED:
        _dl._check_marker(candidate_id, marker_dir, period)
    if period in ("discovery", "confirmation"):
        lo, hi = _dl.period_bounds(track, period, name="ext data")
        return hi
    if period == "validation":
        return _dl.SEALED_FROM
    raise PermissionError("period %r is not available for outside data (research uses discovery; confirmation and "
                          "validation only through gate.py markers)" % period)


def _split_name(name):
    if name.startswith("cftc."):
        parts = name.split(".")
        if len(parts) != 4:
            raise KeyError("CFTC series names look like cftc.<disagg|fin>.<code>.<field>: %r" % name)
        return "cftc", "%s.%s.%s" % tuple(parts[:3]), parts[3]
    return "fred", name, None


def _file_of(cache, kind, base):
    if kind == "fred":
        return Path(cache) / "fred" / (base + ".tsv")
    _, rep, code = base.split(".")
    return Path(cache) / "cftc" / ("%s_%s.tsv" % (rep, code))


def _read_rows(path, field):
    L = Path(path).read_text(encoding="utf-8").splitlines()
    head = L[0].split("\t")
    if field is None:
        i_v = head.index("value")
    else:
        if field not in head[4:]:
            raise KeyError("no field %r in %s (fields: %s)" % (field, Path(path).name, head[4:]))
        i_v = head.index(field)
    i_d, i_a = head.index("date"), head.index("available_from")
    dates, vals, af = [], [], []
    for ln in L[1:]:
        if not ln:
            continue
        p = ln.split("\t")
        d = dt.date.fromisoformat(p[i_d])
        if d >= rules.SEALED_DATE:
            raise ValueError("%s holds a row dated %s at or after the sealed cut: refusing to load" % (Path(path).name, d))
        dates.append(d)
        vals.append(float("nan") if p[i_v] == "" else float(p[i_v]))
        af.append(-1 if p[i_a] == "unknown" else int(p[i_a]))
    return dates, np.array(vals, float), np.array(af, np.int64)


def load_series(name, period="discovery", track="long", candidate_id=None, marker_dir=None, cache=None):
    """Series for the period: rows with a known available_from, observation date and available_from both before the
    upper bound of the period. Missing source values stay NaN (no filling here)."""
    hi = _bounds(period, track, candidate_id, marker_dir)
    kind, base, field = _split_name(name)
    path = _file_of(cache_dir(cache), kind, base)
    if not path.is_file():
        raise FileNotFoundError("series %s not in the cache (%s); run python3 -m extdata.fetch" % (name, path))
    dates, vals, af = _read_rows(path, field)
    d64 = np.array(dates, dtype="datetime64[D]")
    obs_epoch = d64.astype("datetime64[s]").astype(np.int64)
    ok = (af >= 0) & (af < hi) & (obs_epoch < hi)
    meta = {"hi": hi, "n_unknown_release": int((af < 0).sum()), "period": period, "track": track}
    return Series(name, d64[ok], vals[ok], af[ok], meta)


def asof(name, times, period="discovery", track="long", return_dates=False, candidate_id=None, marker_dir=None, cache=None):
    """For each time t (server-time epoch seconds) the value of the observation with the latest observation date among
    those with available_from <= t and a non-missing value (forward in time only; NaN if none yet). A value is NEVER
    returned for t < its available_from. Times at or after the period's upper bound are refused (ValueError)."""
    t = np.asarray(times, dtype=np.int64)
    s = load_series(name, period, track, candidate_id, marker_dir, cache)
    hi = s.meta["hi"]
    if t.size and int(t.max()) >= hi:
        raise ValueError("time %d is at or after the %s bound %d for track %s" % (int(t.max()), period, hi, track))
    keep = ~np.isnan(s.values)
    af, vals, dts = s.available_from[keep], s.values[keep], s.dates[keep]
    out = np.full(t.shape, np.nan)
    odates = np.full(t.shape, np.datetime64("NaT", "D"), dtype="datetime64[D]")
    if af.size and t.size:
        order = np.argsort(af, kind="stable")
        af_s, v_s, d_s = af[order], vals[order], dts[order]
        # among rows with af <= t take the one with the latest observation date: running argmax of date in af order
        n = len(d_s)
        key = d_s.astype(np.int64) * (n + 1) + np.arange(n)
        run_best = np.maximum.accumulate(key) % (n + 1)
        pos = np.searchsorted(af_s, t, side="right") - 1
        has = pos >= 0
        sel = run_best[pos[has]]
        out[has] = v_s[sel]
        odates[has] = d_s[sel]
    return (out, odates) if return_dates else out


def list_series(cache=None):
    return sorted(read_manifest(cache_dir(cache)))


def ext_data_hash(cache=None, verify=True):
    """SHA-256 over the sorted manifest entries (series name + file SHA-256). With verify the stored files are
    re-hashed and a mismatch with the manifest raises."""
    c = cache_dir(cache)
    entries = read_manifest(c)
    if not entries:
        raise FileNotFoundError("no manifest in %s" % c)
    if verify:
        for k, e in entries.items():
            p = c / e["file"]
            if not p.is_file() or sha256_file(p) != e["sha256"]:
                raise ValueError("stored file for %s does not match the manifest" % k)
    return manifest_hash(entries)


def unknown_release_report(cache=None):
    """[(report_date_iso, series)] of CFTC rows whose release date could not be established (not served)."""
    c = cache_dir(cache)
    seen = {}
    for p in sorted((c / "cftc").glob("*_*.tsv")) if (c / "cftc").is_dir() else []:
        L = p.read_text(encoding="utf-8").splitlines()
        head = L[0].split("\t")
        if "available_from" not in head:
            continue
        ia = head.index("available_from")
        for ln in L[1:]:
            q = ln.split("\t")
            if q[ia] == "unknown":
                seen.setdefault(q[0], set()).add(p.stem)
    return sorted((d, sorted(s)) for d, s in seen.items())
