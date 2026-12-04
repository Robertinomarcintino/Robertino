# -*- coding: utf-8 -*-
"""Fetch outside data into /home/user/ext_cache (never into a repository).

    cd /home/user/Robertino/mt5_bot && python3 -m extdata.fetch [--cache DIR] [--only FRED|CFTC|VIXCLS ...]

Hosts: fred.stlouisfed.org and www.cftc.gov only. Generic User-Agent, no personal or project information sent.
The sealed cut (rows dated >= 2025-12-01) is applied inside the parsers, before anything is written or printed.
A refused host/URL (403 from the proxy) is reported and NOT retried elsewhere.
"""
import argparse
import datetime as dt
import hashlib
import io
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import rules
from .coverage import write_coverage
from .parsing import ParseError, parse_cftc_text, parse_fred_csv, parse_fred_page_meta
from .store import (atomic_write, cache_dir, manifest_hash, read_manifest, sha256_file, write_manifest,
                    write_series_tsv)

UA = "Mozilla/5.0 (compatible; data-fetch)"
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s&cosd=1900-01-01&coed=2025-11-30"
FRED_PAGE = "https://fred.stlouisfed.org/series/%s"
CFTC_ANNOUNCE = "https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm"
COVERAGE_PATH = Path(__file__).resolve().parent / "coverage.tsv"


class FetchError(Exception):
    pass


def http_get(url, retries=3, timeout=180):
    """bytes of the URL, or FetchError with the exact status text. 403/404 are not retried."""
    last = None
    for k in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return f.read()
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read(300).decode("utf-8", "replace").replace("\n", " ")
            except Exception:  # noqa
                pass
            last = "HTTP %s %s %s" % (e.code, e.reason, body)
            if e.code in (400, 401, 403, 404, 407):
                break
        except Exception as e:  # noqa
            last = "%s: %s" % (type(e).__name__, e)
    raise FetchError(last)


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_fred_series(name, cache, download, entries, log, now):
    url = FRED_CSV % name
    try:
        raw = download(url)
    except FetchError as e:
        log.append((name, "FAILED", str(e)))
        return None
    try:
        rows, dropped = parse_fred_csv(raw.decode("utf-8-sig"), name)
    except (ParseError, ValueError) as e:
        log.append((name, "PARSE_FAILED", str(e)))
        return None
    if not rows:
        log.append((name, "EMPTY", "no rows before the sealed cut"))
        return None
    out = []
    for d, v in rows:
        out.append((d.isoformat(), "" if v is None else v, rules.fred_available_from(name, d)))
    path = cache / "fred" / (name + ".tsv")
    write_series_tsv(path, ["date", "value", "available_from"], out)
    entries[name] = {"series": name, "file": "fred/%s.tsv" % name, "source_url": url, "download_time_utc": now,
                     "rows_kept": len(rows), "first_date": rows[0][0].isoformat(), "last_date": rows[-1][0].isoformat(),
                     "sha256": sha256_file(path), "raw_sha256": hashlib.sha256(raw).hexdigest(), "raw_bytes": len(raw)}
    log.append((name, "OK", "rows=%d first=%s last=%s sealed_dropped=%d" % (len(rows), rows[0][0], rows[-1][0], dropped)))
    return entries[name]


def fetch_fred_meta(names, cache, download, log):
    meta = {}
    for n in names:
        try:
            html_text = download(FRED_PAGE % n).decode("utf-8", "replace")
            meta[n] = parse_fred_page_meta(html_text)
        except FetchError as e:
            log.append(("meta:" + n, "FAILED", str(e)))
    lines = ["series\ttitle\tfrequency\tunits\tsource\trelease"]
    for n in sorted(meta):
        m = meta[n]
        lines.append("\t".join([n, m["title"], m["frequency"], m["units"], m["source"], m["release"]]))
    atomic_write(cache / "fred_meta.tsv", "\n".join(lines) + "\n")
    return meta


def fetch_cftc_kind(kind, cache, download, entries, log, now):
    codes, fields = rules.CFTC_CODES[kind], rules.CFTC_FIELDS[kind]
    acc = {c: {} for c in codes}
    names = {c: set() for c in codes}
    raws = {}
    for fn in rules.CFTC_FILES[kind]:
        url = rules.CFTC_BASE + fn
        try:
            raw = download(url)
            z = zipfile.ZipFile(io.BytesIO(raw))
            mem = z.namelist()
            if len(mem) != 1:
                raise ParseError("zip holds %d members" % len(mem))
            if z.getinfo(mem[0]).file_size > 800 * 1024 * 1024:
                raise ParseError("member too large")
            text = z.read(mem[0]).decode("latin-1")
            got, nm, dropped = parse_cftc_text(text, fields, codes)
        except FetchError as e:
            log.append(("cftc.%s:%s" % (kind, fn), "FAILED", str(e)))
            log.append(("cftc.%s" % kind, "SKIPPED", "incomplete download, nothing written for this report kind"))
            return
        except (ParseError, zipfile.BadZipFile, ValueError) as e:
            log.append(("cftc.%s:%s" % (kind, fn), "PARSE_FAILED", str(e)))
            log.append(("cftc.%s" % kind, "SKIPPED", "parse failure, nothing written for this report kind"))
            return
        raws[fn] = (hashlib.sha256(raw).hexdigest(), len(raw), url)
        for c, per in got.items():
            for d, rec in per.items():
                if d in acc[c] and acc[c][d] != rec:
                    log.append(("cftc.%s" % kind, "CONFLICT", "%s %s differs between files; first kept" % (c, d)))
                    continue
                acc[c].setdefault(d, rec)
            names[c] |= nm.get(c, set())
        log.append(("cftc.%s:%s" % (kind, fn), "OK", "sealed_dropped=%d" % dropped))
    raw_hash = hashlib.sha256("".join(raws[f][0] for f in sorted(raws)).encode()).hexdigest()
    raw_bytes = sum(v[1] for v in raws.values())
    cols = ["date", "available_from", "release_date", "release_basis"] + list(fields)
    for c in sorted(codes):
        per = acc[c]
        if not per:
            log.append(("cftc.%s.%s" % (kind, c), "NO_ROWS", "code not found before the cut"))
            continue
        out = []
        for d in sorted(per):
            rel, basis = rules.cftc_release_date(d)
            af = rules.cftc_available_from(d)
            out.append([d.isoformat(), "unknown" if af is None else af, "" if rel is None else rel.isoformat(), basis]
                       + [per[d][k] for k in fields])
        name = "cftc.%s.%s" % (kind, c)
        path = cache / "cftc" / ("%s_%s.tsv" % (kind, c))
        write_series_tsv(path, cols, out)
        entries[name] = {"series": name, "file": "cftc/%s_%s.tsv" % (kind, c),
                         "source_url": rules.CFTC_BASE + "{" + ",".join(rules.CFTC_FILES[kind]) + "}",
                         "download_time_utc": now, "rows_kept": len(out), "first_date": out[0][0], "last_date": out[-1][0],
                         "sha256": sha256_file(path), "raw_sha256": raw_hash, "raw_bytes": raw_bytes}
        log.append((name, "OK", "rows=%d first=%s last=%s names=%s" % (len(out), out[0][0], out[-1][0], " | ".join(sorted(names[c])))))
    # code/name table (metadata)
    lines = ["report\tcode\tlabel\tnames_seen"]
    for c in sorted(codes):
        lines.append("\t".join([kind, c, codes[c], " | ".join(sorted(names[c]))]))
    atomic_write(cache / "cftc" / ("codes_%s.tsv" % kind), "\n".join(lines) + "\n")


def fetch_provenance(cache, download, log, now):
    """Hash of the CFTC special-announcements page (the source of RELEASE_OVERRIDES); informational only."""
    try:
        raw = download(CFTC_ANNOUNCE)
    except FetchError as e:
        log.append(("cftc.announcements", "FAILED", str(e)))
        return
    txt = raw.decode("utf-8", "replace")
    need = ["lapse in federal appropriations", "ION", "National Day of Mourning"]
    ok = all(k in txt for k in need)
    atomic_write(cache / "provenance.tsv", "doc\turl\tfetched_utc\tsha256\tmarkers_present\n%s\t%s\t%s\t%s\t%s\n" % (
        "cftc_special_announcements", CFTC_ANNOUNCE, now, hashlib.sha256(raw).hexdigest(), ok))
    log.append(("cftc.announcements", "OK" if ok else "CHANGED", "page markers present=%s" % ok))


def _have_series(cache, entries, name):
    e = entries.get(name)
    if not e:
        return False
    p = cache / e["file"]
    return p.is_file() and sha256_file(p) == e["sha256"]


def fetch_all(cache=None, download=None, only=None, coverage_path=None, force=False):
    """Fetch what is missing (or all with force=True). A stored series whose file matches the manifest is NOT downloaded
    again unless force. coverage_path=None writes no coverage file (the default: tests and library callers must never
    touch the repository's extdata/coverage.tsv; main() passes COVERAGE_PATH only for the default cache)."""
    download = download or http_get
    cache = cache_dir(cache)
    cache.mkdir(parents=True, exist_ok=True)
    now = _now()
    entries = read_manifest(cache)
    log = []
    want = None if not only else set(only)

    def sel(tag, name=None):
        return want is None or tag in want or (name is not None and name in want)

    if sel("FRED"):
        for name in rules.FRED_SERIES:
            if not force and _have_series(cache, entries, name):
                log.append((name, "PRESENT", "stored file matches the manifest; not downloaded (use --force)"))
                continue
            fetch_fred_series(name, cache, download, entries, log, now)
        if force or not (cache / "fred_meta.tsv").is_file():
            meta = fetch_fred_meta(list(rules.FRED_SERIES), cache, download, log)
        else:
            meta = {}
    else:
        meta = {}
        for name in rules.FRED_SERIES:
            if want and name in want:
                fetch_fred_series(name, cache, download, entries, log, now)
    if sel("CFTC"):
        for kind in ("disagg", "fin"):
            names_k = ["cftc.%s.%s" % (kind, c) for c in rules.CFTC_CODES[kind] if "cftc.%s.%s" % (kind, c) in entries]
            if (not force and names_k and (cache / "cftc" / ("codes_%s.tsv" % kind)).is_file()
                    and all(_have_series(cache, entries, n) for n in names_k)):
                log.append(("cftc.%s" % kind, "PRESENT", "%d stored files match the manifest; not downloaded" % len(names_k)))
                continue
            fetch_cftc_kind(kind, cache, download, entries, log, now)
        if force or not (cache / "provenance.tsv").is_file():
            fetch_provenance(cache, download, log, now)
    write_manifest(cache, entries)
    from .rederive import rederive
    n_changed = rederive(cache)          # make stored available_from agree with the current rules (no download)
    if n_changed:
        entries = read_manifest(cache)
        lf = cache / "rederive_log.tsv"
        prev = lf.read_text(encoding="utf-8") if lf.is_file() else "time_utc\tfiles_rewritten\n"
        atomic_write(lf, prev + "%s\t%d\n" % (now, n_changed))
        print("rederive: available_from rewritten in %d files (see rederive_log.tsv)" % n_changed)
    if not meta:
        mp = cache / "fred_meta.tsv"
        if mp.is_file():
            for ln in mp.read_text(encoding="utf-8").splitlines()[1:]:
                p = ln.split("\t")
                if len(p) == 6:
                    meta[p[0]] = {"title": p[1], "frequency": p[2], "units": p[3], "source": p[4], "release": p[5]}
    if coverage_path:
        write_coverage(cache, coverage_path, meta)
    if any(r[1] != "PRESENT" for r in log):      # a run that only found everything present keeps the last real log
        atomic_write(cache / "fetch_log.tsv", "item\tstatus\tdetail\n" + "\n".join("\t".join(r) for r in log) + "\n")
    return log, entries


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default=None)
    ap.add_argument("--only", nargs="*", default=None, help="FRED, CFTC, or series names")
    ap.add_argument("--force", action="store_true", help="download again even if the stored file matches the manifest")
    ap.add_argument("--no-coverage", action="store_true", help="do not rewrite extdata/coverage.tsv")
    a = ap.parse_args(argv)
    cov = COVERAGE_PATH if (a.cache is None and not a.no_coverage) else None
    log, entries = fetch_all(a.cache, only=a.only, coverage_path=cov, force=a.force)
    for item, status, detail in log:
        if True:
            print("%-34s %-12s %s" % (item, status, detail[:200]))
    ok = sum(1 for r in log if r[1] in ("OK", "PRESENT"))
    print("ok=%d problems=%d series_in_manifest=%d" % (ok, len(log) - ok, len(entries)))
    print("ext_data_hash=%s" % manifest_hash(entries))
    return 0


if __name__ == "__main__":
    sys.exit(main())
