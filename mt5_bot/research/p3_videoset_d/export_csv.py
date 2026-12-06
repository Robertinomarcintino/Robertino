# -*- coding: utf-8 -*-
"""Tolerant loader for the chart platform's "Export chart data" CSV (the real file format has not been seen yet: every reasonable variant is accepted, anything else fails with a clear message).

    data = load_export("chart.csv")            # path, or the text itself (anything containing a newline)
    data.t            int64 unix seconds (UTC)
    data.o/h/l/c      float64 arrays (bar columns `open` `high` `low` `close`, any case)
    data.volume       float64 array or None (column `Volume` / `volume`)
    data.columns      {header: float64 array} every other column, in file order; duplicate headers are kept positionally (`name`, `name#2`, `name#3`)
    data.decimals     {header: int} the largest number of decimals written in any cell of the column (the export may round: the comparison must know how precise the file is)
    data.notes        list of text notes about what the loader decided
    groups, rest = group_columns(data.columns)  # {"supertrend": {"buy": array, ...}, "p1": {...}}, rest = columns without a `<prefix>__<key>` header

Accepted: delimiter , ; or tab (decimal comma accepted with `;` / tab); UTF-8 with or without BOM; quoted cells; time as unix seconds (integer or float), unix milliseconds (median above 1e11) or ISO 8601 text
with or without offset / `Z` (naive text is taken as UTC, and noted), `YYYY-MM-DD` dates; empty cell, `NaN`, `na`, `n/a`, `null`, `none` (any case) = NaN; plain and exponent numbers; `true` / `false` = 1 / 0;
short rows are padded with empty cells (noted); rows out of time order are sorted (noted).
Refused with an `ExportFormatError`: no usable header, no time column, a missing open / high / low / close column, non-numeric time or bar cells, a row longer than the header, no data rows, duplicate times.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np

NA_TOKENS = {"", "nan", "na", "n/a", "null", "none", "#n/a"}
TIME_NAMES = ("time",)
TIME_ALIASES = ("datetime", "date", "timestamp", "t")
BAR_NAMES = ("open", "high", "low", "close")
VOLUME_NAMES = ("volume",)


class ExportFormatError(ValueError):
    """The file is not a chart-data export this loader can read (the message says why)."""


@dataclass
class ExportData:
    t: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    volume: np.ndarray | None
    columns: dict
    decimals: dict
    headers: list = field(default_factory=list)          # every header as found (after de-duplication), file order
    notes: list = field(default_factory=list)
    time_kind: str = ""


def _read_text(src) -> str:
    if isinstance(src, bytes):
        return src.decode("utf-8-sig")
    s = str(src)
    if "\n" in s or "\r" in s:                           # the text itself
        return s.lstrip("\ufeff")
    p = Path(s)
    if not p.exists():
        raise ExportFormatError("file not found: %s" % s)
    return p.read_bytes().decode("utf-8-sig")


def _delimiter(first_line: str) -> str:
    counts = {d: first_line.count(d) for d in (",", ";", "\t")}
    best = max(counts, key=lambda d: counts[d])
    if counts[best] == 0:
        raise ExportFormatError("the header line has no delimiter (comma, semicolon or tab): %r" % first_line[:80])
    return best


def dedupe_headers(headers: list) -> list:
    """`name`, `name`, `name` -> `name`, `name#2`, `name#3` (positional; nothing is dropped). A header that is already `name#2` is left, and numbering skips names that exist."""
    seen, out = {}, []
    taken = set(headers)
    for h in headers:
        if h not in seen:
            seen[h] = 1
            out.append(h)
        else:
            n = seen[h] + 1
            while "%s#%d" % (h, n) in taken:
                n += 1
            seen[h] = n
            nh = "%s#%d" % (h, n)
            taken.add(nh)
            out.append(nh)
    return out


def _decimals_of(cells: list) -> int:
    d = 0
    for s in cells:
        if "e" in s or "E" in s:
            try:
                ex = Decimal(s.replace(",", ".")).as_tuple().exponent
            except InvalidOperation:
                continue
            if isinstance(ex, int) and -ex > d:
                d = -ex
        else:
            i = s.find(".")
            if i < 0:
                i = s.find(",")
            if i >= 0:
                n = len(s) - i - 1
                if n > d:
                    d = n
    return d


def parse_numbers(cells: list, decimal_comma: bool = False):
    """cells (strings) -> (float64 array, decimals, n_bad, first_bad). Empty / NaN-like tokens are NaN; text that is no number is NaN and counted as bad."""
    txt = [c.strip() for c in cells]
    if decimal_comma:
        txt = [c.replace(",", ".") if "," in c else c for c in txt]
    try:
        arr = np.array(txt, dtype=np.float64)
        bad, first = 0, None
    except ValueError:
        arr = np.empty(len(txt))
        bad, first = 0, None
        for i, c in enumerate(txt):
            lc = c.lower()
            if lc in NA_TOKENS:
                arr[i] = np.nan
            elif lc == "true":
                arr[i] = 1.0
            elif lc == "false":
                arr[i] = 0.0
            else:
                try:
                    arr[i] = float(c)
                except ValueError:
                    arr[i] = np.nan
                    bad += 1
                    first = first or (i, c)
    nonnull = [c for c, v in zip(txt, arr) if not np.isnan(v)]
    return arr, _decimals_of(nonnull), bad, first


def parse_time(cells: list):
    """-> (int64 unix seconds UTC, kind text, notes). Raises ExportFormatError with the first offending cell."""
    notes = []
    txt = [c.strip() for c in cells]
    try:
        v = np.array([float(c) for c in txt], dtype=np.float64)
        numeric = True
    except ValueError:
        numeric = False
    if numeric:
        if np.isnan(v).any():
            raise ExportFormatError("time column has an empty / NaN cell (row %d)" % (int(np.argmax(np.isnan(v))) + 2))
        med = float(np.median(v))
        if med > 1e11:
            return np.floor(v / 1000.0).astype(np.int64), "unix milliseconds", notes
        if np.any(v != np.floor(v)):
            notes.append("time has fractional seconds; rounded to the nearest second")
            return np.rint(v).astype(np.int64), "unix seconds (float)", notes
        return v.astype(np.int64), "unix seconds", notes
    out = np.empty(len(txt), dtype=np.int64)
    naive = 0
    for i, c in enumerate(txt):
        s = c
        if s.endswith(("z", "Z")):
            s = s[:-1] + "+00:00"
        s = re.sub(r"\s*(UTC|GMT)$", "+00:00", s)
        s = re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", s) if re.search(r"T?\d\d:\d\d(?::\d\d(?:\.\d+)?)?[+-]\d{4}$", s) else s
        dt = None
        try:
            dt = datetime.fromisoformat(s)
        except ValueError:
            for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y-%m-%d"):
                try:
                    dt = datetime.strptime(s, f)
                    break
                except ValueError:
                    pass
        if dt is None:
            raise ExportFormatError("time cell %r (row %d) is neither unix seconds / milliseconds nor an ISO 8601 date-time" % (c, i + 2))
        if dt.tzinfo is None:
            naive += 1
            dt = dt.replace(tzinfo=timezone.utc)
        out[i] = int(dt.timestamp())
    if naive:
        notes.append("time text without offset (%d of %d cells): taken as UTC" % (naive, len(txt)))
    return out, "ISO 8601 text", notes


def load_export(src) -> ExportData:
    text = _read_text(src)
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), None)
    if first is None:
        raise ExportFormatError("the file is empty")
    delim = _delimiter(first)
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim, skipinitialspace=True) if r and any(x.strip() for x in r)]
    head = [h.strip().strip('"').strip() for h in rows[0]]
    body = rows[1:]
    if not body:
        raise ExportFormatError("the file has a header but no data rows")
    notes = []
    if delim != ",":
        notes.append("delimiter is %r" % delim)
    heads = dedupe_headers(head)
    if heads != head:
        notes.append("duplicate headers kept positionally: %s" % ", ".join("%s" % h for h, o in zip(heads, head) if h != o))
    n = len(heads)
    short_rows = 0
    cols = [[] for _ in range(n)]
    for ri, r in enumerate(body, 2):
        if len(r) > n:
            if any(x.strip() for x in r[n:]):
                raise ExportFormatError("row %d has %d cells but the header has %d" % (ri, len(r), n))
            r = r[:n]
        if len(r) < n:
            short_rows += 1
            r = list(r) + [""] * (n - len(r))
        for j in range(n):
            cols[j].append(r[j])
    if short_rows:
        notes.append("%d rows were shorter than the header; missing cells taken as empty" % short_rows)
    low = [h.lower() for h in heads]

    def find(names, aliases=()):
        for nm in names:
            if nm in low:
                return low.index(nm)
        for nm in aliases:
            if nm in low:
                notes.append("time column taken from header %r" % heads[low.index(nm)])
                return low.index(nm)
        return None
    ti = find(TIME_NAMES, TIME_ALIASES)
    if ti is None:
        raise ExportFormatError("no `time` column in the header: %s" % ", ".join(heads[:12]))
    t, kind, tn = parse_time(cols[ti])
    notes.extend(tn)
    used = {ti}
    bars = {}
    comma = delim != ","
    for nm in BAR_NAMES:
        j = find((nm,))
        if j is None:
            raise ExportFormatError("no `%s` column in the header (found: %s)" % (nm, ", ".join(heads[:12])))
        a, _, bad, fb = parse_numbers(cols[j], comma)
        if bad:
            raise ExportFormatError("column %r has a non-numeric cell %r (row %d)" % (heads[j], fb[1], fb[0] + 2))
        bars[nm] = a
        used.add(j)
    vol = None
    vj = find(VOLUME_NAMES)
    if vj is not None:
        vol, _, bad, fb = parse_numbers(cols[vj], comma)
        used.add(vj)
        if bad:
            notes.append("volume column: %d non-numeric cells taken as NaN (first %r, row %d)" % (bad, fb[1], fb[0] + 2))
    columns, decimals = {}, {}
    for j in range(n):
        if j in used:
            continue
        a, d, bad, fb = parse_numbers(cols[j], comma)
        if bad:
            notes.append("column %r: %d non-numeric cells taken as NaN (first %r, row %d)" % (heads[j], bad, fb[1], fb[0] + 2))
        columns[heads[j]] = a
        decimals[heads[j]] = d
    if len(t) > 1 and (np.diff(t) <= 0).any():
        if len(set(t.tolist())) != len(t):
            raise ExportFormatError("duplicate times in the file")
        order = np.argsort(t, kind="stable")
        t = t[order]
        bars = {k: v[order] for k, v in bars.items()}
        vol = vol[order] if vol is not None else None
        columns = {k: v[order] for k, v in columns.items()}
        notes.append("rows were not in time order; sorted")
    return ExportData(t=t, o=bars["open"], h=bars["high"], l=bars["low"], c=bars["close"], volume=vol, columns=columns, decimals=decimals, headers=heads, notes=notes, time_kind=kind)


def group_columns(columns: dict, sep: str = "__"):
    """`<prefix>__<key>` headers -> ({prefix: {key: array}}, rest). The split is at the FIRST double underscore; a header without one (or with an empty side) stays in `rest`, untouched."""
    groups, rest = {}, {}
    for h, a in columns.items():
        i = h.find(sep)
        if i > 0 and len(h) > i + len(sep):
            groups.setdefault(h[:i], {})[h[i + len(sep):]] = a
        else:
            rest[h] = a
    return groups, rest


def column_decimals(data: ExportData) -> dict:
    """{header: decimals actually present (largest number of decimals written in any cell)} for every column other than time / open / high / low / close / volume."""
    return dict(data.decimals)


def group_decimals(data: ExportData, sep: str = "__") -> dict:
    """Same as `group_columns` for the decimals: {prefix: {key: decimals}}."""
    groups, _ = group_columns({h: np.zeros(0) for h in data.decimals}, sep)
    return {p: {k: data.decimals[p + sep + k] for k in ks} for p, ks in groups.items()}
