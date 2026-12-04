# -*- coding: utf-8 -*-
"""Loader and validator for the M1 short list files as collected by mac/5_collect_m1_for_upload.command.

Layout below an export root (the repository folder `mt5bot_export_m1`):
    local/bars/M1/NAME.bars.gz                    one file per symbol, or
    local/bars/M1/NAME.part01.bars.gz, .part02... the same file cut between year blocks
    small/...                                      log and inventory of the run
    manifest_sha256.tsv                            path, bytes, sha256 (of the raw file), staged

Not wired into research/common/dataloader.py on purpose: the project's loader rules (periods, tracks,
locked data) belong there. This module only reads, reassembles and validates.
"""
import calendar
import csv
import gzip
import hashlib
import os
import re

import numpy as np

import barsbin

SEALED_FROM = calendar.timegm((2025, 12, 1, 0, 0, 0))      # raw server-time axis, like InpSealedFrom
PART_RE = re.compile(r"^(?P<stem>.+)\.part(?P<n>\d{2,3})\.bars(?:\.gz)?$")
WHOLE_RE = re.compile(r"^(?P<stem>.+)\.bars(?:\.gz)?$")


def m1_dir(root):
    return os.path.join(str(root), "local", "bars", "M1")


def find_m1_parts(root, file_name):
    """Ordered list of the files that make up one symbol's M1 history. Raises FileNotFoundError when
    there is none, ValueError when the parts are not numbered 1..N without gaps or when a whole file
    and parts exist side by side (a stale leftover)."""
    d = m1_dir(root)
    whole = [os.path.join(d, file_name + ext) for ext in (".bars.gz", ".bars")
             if os.path.isfile(os.path.join(d, file_name + ext))]
    parts = {}
    if os.path.isdir(d):
        for fn in os.listdir(d):
            m = PART_RE.match(fn)
            if m and m.group("stem") == file_name:
                parts.setdefault(int(m.group("n")), []).append(os.path.join(d, fn))
    if whole and parts:
        raise ValueError("%s: both a whole file and parts exist in %s" % (file_name, d))
    if whole:
        if len(whole) > 1:
            raise ValueError("%s: both .bars.gz and .bars exist" % file_name)
        return whole
    if not parts:
        raise FileNotFoundError("no M1 file for %s in %s" % (file_name, d))
    nums = sorted(parts)
    if nums != list(range(1, len(nums) + 1)):
        raise ValueError("%s: parts are not numbered 1..N without gaps (found %s)" % (file_name, nums))
    for n in nums:
        if len(parts[n]) != 1:
            raise ValueError("%s: part %d exists twice (.gz and plain)" % (file_name, n))
    return [parts[n][0] for n in nums]


def list_m1_symbols(root):
    """Sorted file stems that have an M1 file (whole or in parts) under `root`."""
    d = m1_dir(root)
    out = set()
    if os.path.isdir(d):
        for fn in os.listdir(d):
            m = PART_RE.match(fn) or WHOLE_RE.match(fn)
            if m:
                out.add(m.group("stem"))
    return sorted(out)


def validate_m1(raw, sealed_from=SEALED_FROM, name="M1 file"):
    """Checks on top of what barsbin.load_bars_bin already enforces (magic, sizes, strictly increasing
    time, high/low consistency). Raises ValueError, naming `name`."""
    t = raw["time"]
    if len(t) == 0:
        raise ValueError("%s: no bars" % name)
    n_sealed = int(np.count_nonzero(t >= sealed_from))
    if n_sealed:
        raise ValueError("%s: %d bar(s) at or after the sealed date %d; sealed data must never be in "
                         "the repository" % (name, n_sealed, sealed_from))
    if bool(np.any(t % 60 != 0)):
        raise ValueError("%s: a bar time is not on a whole minute (not an M1 series)" % name)
    if bool(np.any(raw["spread"] < 0)):
        raise ValueError("%s: negative spread" % name)
    if bool(np.any(raw["tick_volume"] < 0)):
        raise ValueError("%s: negative tick volume" % name)
    return True


def load_m1(root, file_name, sealed_from=SEALED_FROM, validate=True):
    """All M1 bars of one symbol (file stem `file_name`) from the collected folder `root`, parts
    reassembled. Each part must itself be a valid sequence of whole year blocks; time must increase
    across part boundaries. Returns the dict of barsbin.load_bars_bin plus meta['files'] (the files
    read) and meta['parts']."""
    files = find_m1_parts(root, file_name)
    chunks = []
    for p in files:
        chunks.append(barsbin.load_bars_bin(p))
    first = chunks[0]
    if len(chunks) == 1:
        out = first
    else:
        for i in range(1, len(chunks)):
            m, m0 = chunks[i]["meta"], first["meta"]
            if (m["point"], m["digits"]) != (m0["point"], m0["digits"]):
                raise ValueError("%s: point/digits differ between part 1 and part %d" % (file_name, i + 1))
            if int(chunks[i]["time"][0]) <= int(chunks[i - 1]["time"][-1]):
                raise ValueError("%s: time does not increase from part %d to part %d" % (file_name, i, i + 1))
        out = {}
        for k in ("time", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
            out[k] = np.concatenate([c[k] for c in chunks])
        out["meta"] = {"n": int(len(out["time"])), "blocks": sum(c["meta"]["blocks"] for c in chunks),
                       "encodings": [e for c in chunks for e in c["meta"]["encodings"]],
                       "block_n": [b for c in chunks for b in c["meta"]["block_n"]],
                       "point": first["meta"]["point"], "digits": first["meta"]["digits"]}
    out["meta"]["files"] = list(files)
    out["meta"]["parts"] = len(files)
    if validate:
        validate_m1(out, sealed_from=sealed_from, name=file_name)
    return out


def _raw_digest(files):
    """(size, sha256) of the unpacked bytes of `files` joined in order."""
    h = hashlib.sha256()
    size = 0
    for p in files:
        op = gzip.open if str(p).endswith(".gz") else open
        with op(p, "rb") as f:
            while True:
                b = f.read(1 << 20)
                if not b:
                    break
                h.update(b)
                size += len(b)
    return size, h.hexdigest()


def verify_manifest(root, check_small=False):
    """Compare every M1 row of manifest_sha256.tsv with the staged files: the unpacked staged bytes
    (parts joined) must equal the raw file the owner's Mac hashed. Returns a list of problems (empty
    list = all fine). Rows for small files are only checked for existence unless check_small."""
    mf = os.path.join(str(root), "manifest_sha256.tsv")
    if not os.path.isfile(mf):
        return ["manifest_sha256.tsv is missing"]
    problems = []
    with open(mf, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        path = r["path"]
        staged = [s for s in r["staged"].split(";") if s]
        files = [os.path.join(str(root), *s.split("/")) for s in staged]
        if "4_SEALED" in path or any("SEALED" in s for s in staged):
            problems.append("%s: a sealed path is listed" % path)
            continue
        if not files:
            problems.append("%s: no staged file listed" % path)
            continue
        missing = [p for p in files if not os.path.isfile(p)]
        if missing:
            problems.append("%s: staged file missing: %s" % (path, os.path.basename(missing[0])))
            continue
        if path.startswith("3_keep_local/bars/M1/"):
            size, sha = _raw_digest(files)
            if size != int(r["bytes"]) or sha != r["sha256"]:
                problems.append("%s: staged bytes differ from the raw file (size %d vs %s)"
                                % (path, size, r["bytes"]))
        elif check_small:
            size, sha = _raw_digest(files)
            if size != int(r["bytes"]) or sha != r["sha256"]:
                problems.append("%s: staged file differs" % path)
    return problems
