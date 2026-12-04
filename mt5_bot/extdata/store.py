# -*- coding: utf-8 -*-
"""Cache directory, stored series files, manifest, data hash. Nothing here ever writes into a repository."""
import hashlib
import os
import tempfile
from pathlib import Path

from .rules import SEALED_DATE

DEFAULT_CACHE = "/home/user/ext_cache"
REPO_ROOT = Path(__file__).resolve().parents[2]          # /home/user/Robertino
MANIFEST_COLS = ["series", "file", "source_url", "download_time_utc", "rows_kept", "first_date", "last_date",
                 "sha256", "raw_sha256", "raw_bytes"]


def cache_dir(path=None):
    p = Path(path or os.environ.get("EXT_CACHE") or DEFAULT_CACHE).resolve()
    assert_outside_repos(p)
    return p


def assert_outside_repos(p):
    p = Path(p).resolve()
    if p == REPO_ROOT or REPO_ROOT in p.parents:
        raise PermissionError("cache dir %s is inside the repository %s: refused" % (p, REPO_ROOT))
    for q in [p] + list(p.parents):
        if (q / ".git").exists():
            raise PermissionError("cache dir %s is inside a git working tree (%s): refused" % (p, q))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_series_tsv(path, columns, rows):
    """rows: list of tuples of text. Refuses a sealed date in column 0 (belt and braces after the parser)."""
    lines = ["\t".join(columns)]
    for r in rows:
        if str(r[0]) >= SEALED_DATE.isoformat():
            raise ValueError("refusing to write a sealed row (%s)" % (r[0],))
        lines.append("\t".join(str(x) for x in r))
    atomic_write(path, "\n".join(lines) + "\n")


def read_manifest(cache):
    p = Path(cache) / "manifest.tsv"
    if not p.is_file():
        return {}
    L = p.read_text(encoding="utf-8").splitlines()
    head = L[0].split("\t")
    out = {}
    for ln in L[1:]:
        if ln.strip():
            rec = dict(zip(head, ln.split("\t")))
            out[rec["series"]] = rec
    return out


def write_manifest(cache, entries):
    L = ["\t".join(MANIFEST_COLS)]
    for k in sorted(entries):
        e = entries[k]
        L.append("\t".join(str(e.get(c, "")) for c in MANIFEST_COLS))
    atomic_write(Path(cache) / "manifest.tsv", "\n".join(L) + "\n")


def manifest_hash(entries):
    """SHA-256 over the sorted manifest entries: lines 'series<TAB>file_sha256\\n'."""
    h = hashlib.sha256()
    for k in sorted(entries):
        h.update(("%s\t%s\n" % (k, entries[k]["sha256"])).encode("utf-8"))
    return h.hexdigest()
