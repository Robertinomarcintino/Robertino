# -*- coding: utf-8 -*-
"""coverage.tsv: metadata only (no values), built from the stored files."""
import datetime as dt
from pathlib import Path

from . import rules
import os
import sys

from .store import atomic_write, cache_dir

COLS = ["series", "source", "frequency", "first_date", "last_date_kept", "observations", "missing", "lag_rule",
        "revised", "note"]
FRED_REVISED = "unknown"   # FRED page says only 'all data are subject to revision'; vintages (ALFRED) are on another host
CFTC_REVISED = "yes"       # CFTC Special Announcements document corrected/revised reports


def _read_tsv(path):
    L = Path(path).read_text(encoding="utf-8").splitlines()
    head = L[0].split("\t")
    return head, [ln.split("\t") for ln in L[1:] if ln.strip()]


def build_rows(cache, meta=None):
    cache = Path(cache)
    meta = meta or {}
    out = []
    for name in sorted(rules.FRED_SERIES):
        p = cache / "fred" / (name + ".tsv")
        if not p.is_file():
            continue
        head, rows = _read_tsv(p)
        cls, freq, desc, note = rules.FRED_SERIES[name]
        m = meta.get(name, {})
        src = "FRED fredgraph.csv"
        if m.get("source"):
            src += " / " + m["source"]
        miss = sum(1 for r in rows if r[1] == "")
        out.append([name, src, m.get("frequency") or freq, rows[0][0] if rows else "", rows[-1][0] if rows else "",
                    len(rows), miss, rules.LAG_TEXT[cls], FRED_REVISED,
                    "; ".join(x for x in (desc, note, "units: " + m["units"] if m.get("units") else "") if x)])
    for kind in ("disagg", "fin"):
        for code, label in sorted(rules.CFTC_CODES[kind].items()):
            p = cache / "cftc" / ("%s_%s.tsv" % (kind, code))
            if not p.is_file():
                continue
            head, rows = _read_tsv(p)
            iaf = head.index("available_from")
            ifirst = head.index("oi")
            miss = sum(1 for r in rows if any(x == "" for x in r[ifirst:]))
            unk = sum(1 for r in rows if r[iaf] == "unknown")
            ds = [dt.date.fromisoformat(r[0]) for r in rows]
            gaps = sum(1 for a, b in zip(ds, ds[1:]) if (b - a).days > 8)
            off = sum(1 for d in ds if d.weekday() not in (0, 1))
            out.append(["cftc.%s.%s" % (kind, code), "CFTC historical compressed (futures only, %s)" % (
                "disaggregated" if kind == "disagg" else "traders in financial futures"), "weekly (report date Tuesday)",
                rows[0][0] if rows else "", rows[-1][0] if rows else "", len(rows), miss,
                "Friday 15:30 NY release -> 00:00 server of the following Monday; release +1 open day when a closed day lies in the report week; documented delays by override; unknown if not established",
                CFTC_REVISED, "%s; code %s; reports with available_from unknown: %d; gaps > 8 days: %d; report dates not Mon/Tue: %d"
                % (label, code, unk, gaps, off)])
    return out


def write_coverage(cache, path, meta=None):
    rows = build_rows(cache, meta)
    atomic_write(path, "\n".join(["\t".join(COLS)] + ["\t".join(str(x) for x in r) for r in rows]) + "\n")
    return rows


def _load_meta(cache):
    meta = {}
    mp = Path(cache) / "fred_meta.tsv"
    if mp.is_file():
        for ln in mp.read_text(encoding="utf-8").splitlines()[1:]:
            p = ln.split("\t")
            if len(p) == 6:
                meta[p[0]] = {"title": p[1], "frequency": p[2], "units": p[3], "source": p[4], "release": p[5]}
    return meta


def main(argv=None):
    """python3 -m extdata.coverage [--cache DIR] [--out PATH]: write extdata/coverage.tsv from the cache (metadata only)."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=None)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "coverage.tsv"))
    a = ap.parse_args(argv)
    cache = cache_dir(a.cache)
    rows = write_coverage(cache, a.out, _load_meta(cache))
    os.chmod(a.out, 0o644)
    print("wrote %s: %d series" % (a.out, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
