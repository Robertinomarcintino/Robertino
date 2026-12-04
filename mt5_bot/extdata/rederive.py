# -*- coding: utf-8 -*-
"""Re-derive `available_from` (and the CFTC release columns) of the stored files from the current rules, without any
download, and check that stored files agree with the rules. Values are never touched."""
import datetime as dt
from pathlib import Path

from . import rules
from .store import atomic_write, read_manifest, sha256_file, write_manifest, write_series_tsv


def _expected(path, kind):
    """(header, rows as lists of text, expected rows) for one stored file."""
    L = Path(path).read_text(encoding="utf-8").splitlines()
    head = L[0].split("\t")
    rows = [ln.split("\t") for ln in L[1:] if ln.strip()]
    exp = []
    if kind == "fred":
        name = Path(path).stem
        for r in rows:
            e = list(r)
            e[head.index("available_from")] = str(rules.fred_available_from(name, dt.date.fromisoformat(r[0])))
            exp.append(e)
    else:
        for r in rows:
            d = dt.date.fromisoformat(r[0])
            rel, basis = rules.cftc_release_date(d)
            af = rules.cftc_available_from(d)
            e = list(r)
            e[head.index("available_from")] = "unknown" if af is None else str(af)
            e[head.index("release_date")] = "" if rel is None else rel.isoformat()
            e[head.index("release_basis")] = basis
            exp.append(e)
    return head, rows, exp


def _files(cache):
    cache = Path(cache)
    for p in sorted((cache / "fred").glob("*.tsv")) if (cache / "fred").is_dir() else []:
        if p.stem in rules.FRED_SERIES:
            yield p, "fred"
    for p in sorted((cache / "cftc").glob("*_*.tsv")) if (cache / "cftc").is_dir() else []:
        if not p.name.startswith("codes_"):
            yield p, "cftc"


def check(cache):
    """Names of stored files whose available_from / release columns differ from the current rules."""
    return [p.name for p, k in _files(cache) if _expected(p, k)[1] != _expected(p, k)[2]]


def rederive(cache):
    """Rewrite available_from (and CFTC release columns) where they differ from the rules; update manifest hashes.
    Returns the number of files rewritten."""
    cache = Path(cache)
    man = read_manifest(cache)
    n = 0
    for p, kind in _files(cache):
        head, rows, exp = _expected(p, kind)
        if rows == exp:
            continue
        write_series_tsv(p, head, exp)
        n += 1
        key = p.stem if kind == "fred" else "cftc.%s.%s" % tuple(p.stem.split("_"))
        if key in man:
            man[key]["sha256"] = sha256_file(p)
    if n:
        write_manifest(cache, man)
    return n
