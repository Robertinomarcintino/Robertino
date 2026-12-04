# -*- coding: utf-8 -*-
"""Pure parsers. Text is parsed as data only (csv module / fixed text); nothing from a download is executed.
The sealed cut (rows dated on/after 2025-12-01) is applied HERE, inside the parser, so a sealed row never leaves
this module: not to disk, not to a print, not to a summary."""
import csv
import datetime as dt
import io
import re

from .rules import SEALED_DATE

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ParseError(ValueError):
    pass


def _date(s):
    s = s.strip()
    if not _ISO.match(s):
        raise ParseError("not an ISO date: %r" % s[:20])
    return dt.date.fromisoformat(s)


_US_DT = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4}) 12:00:00 AM$")


def _report_date(s):
    """ISO yyyy-mm-dd, or the 'm/d/yyyy 12:00:00 AM' form used by the 2006-2016 financial-futures history file."""
    s = s.strip()
    m = _US_DT.match(s)
    if m:
        return dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
    return _date(s)


def _asof_yymmdd(s):
    s = s.strip()
    if re.match(r"^\d{6}$", s):
        return dt.date(2000 + int(s[:2]), int(s[2:4]), int(s[4:6]))
    return None


def parse_fred_csv(text, series):
    """FRED fredgraph.csv text -> (rows, n_sealed_dropped).  rows = [(date, value_text or None)] sorted by date.
    Header must be `observation_date,<series>` (older form `DATE,<series>` accepted). '.' or empty = missing (None).
    Value text is kept exactly as the source gives it (no float round-trip) but must parse as a number."""
    rd = csv.reader(io.StringIO(text.replace("\r\n", "\n").replace("\r", "\n")))
    try:
        head = next(rd)
    except StopIteration:
        raise ParseError("empty file")
    head = [h.strip().lstrip("\ufeff") for h in head]
    if len(head) != 2 or head[0] not in ("observation_date", "DATE") or head[1] != series:
        raise ParseError("unexpected FRED header %r for %s" % (head[:3], series))
    rows, dropped, seen = [], 0, set()
    for row in rd:
        if not row or all(not c.strip() for c in row):
            continue
        if len(row) != 2:
            raise ParseError("bad row width %d" % len(row))
        d = _date(row[0])
        if d >= SEALED_DATE:            # sealed cut: drop before anything else happens to the row
            dropped += 1
            continue
        if d in seen:
            raise ParseError("duplicate date %s in %s" % (d, series))
        seen.add(d)
        v = row[1].strip()
        if v in ("", ".") or v.lower() in ("nan", "na"):
            rows.append((d, None))
        else:
            float(v)                    # must be numeric, else ParseError via ValueError below
            rows.append((d, v))
    rows.sort(key=lambda r: r[0])
    return rows, dropped


def parse_cftc_text(text, kind_fields, codes):
    """CFTC historical-compressed text (one file inside a zip) -> ({code: {date: {field: text}}}, names, n_sealed).
    kind_fields: stored name -> source column; codes: wanted CFTC_Contract_Market_Code values (exact match).
    Only wanted codes are kept; rows dated on/after the sealed cut are dropped here. `names` = {code: set of
    Market_and_Exchange_Names seen}. Values stay text exactly as the source gives them ('.' or empty -> '')."""
    rd = csv.reader(io.StringIO(text.replace("\r\n", "\n").replace("\r", "\n")))
    try:
        head = [h.strip().lstrip("\ufeff") for h in next(rd)]
    except StopIteration:
        raise ParseError("empty file")
    ix = {h: i for i, h in enumerate(head)}
    need = ["Market_and_Exchange_Names", "Report_Date_as_YYYY-MM-DD", "CFTC_Contract_Market_Code"] + list(kind_fields.values())
    miss = [c for c in need if c not in ix]
    if miss:
        raise ParseError("CFTC header lacks columns %s" % miss)
    i_name, i_date, i_code = ix["Market_and_Exchange_Names"], ix["Report_Date_as_YYYY-MM-DD"], ix["CFTC_Contract_Market_Code"]
    i_asof = ix.get("As_of_Date_In_Form_YYMMDD")
    cols = {k: ix[v] for k, v in kind_fields.items()}
    out, names, dropped = {}, {}, 0
    for row in rd:
        if len(row) < len(head) - 5:
            continue
        code = row[i_code].strip()
        if code not in codes:
            # cheap sealed pre-check is unnecessary: unwanted rows are never kept or counted
            continue
        d = _report_date(row[i_date])
        asof_d = _asof_yymmdd(row[i_asof]) if i_asof is not None else None
        if d >= SEALED_DATE or (asof_d is not None and asof_d >= SEALED_DATE):   # either date on/after the cut
            dropped += 1
            continue
        rec = {}
        for k, i in cols.items():
            v = row[i].strip()
            if v in (".", ""):
                v = ""
            else:
                float(v)
            rec[k] = v
        per = out.setdefault(code, {})
        if d in per:
            if per[d] != rec:
                raise ParseError("conflicting duplicate rows for %s on %s" % (code, d))
            continue
        per[d] = rec
        names.setdefault(code, set()).add(row[i_name].strip())
    return out, names, dropped


_META_RE = {k: re.compile(r"\n%s:\n([^\n]+)" % k) for k in ("Frequency", "Units", "Source", "Release")}


def parse_fred_page_meta(html_text):
    """Metadata only (title, frequency, units, source, release) from a FRED series page. Observation values on the
    page are never read or kept."""
    import html as _h
    m = re.search(r"<title>(.*?)</title>", html_text, flags=re.S)
    title = _h.unescape(m.group(1)).strip() if m else ""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", html_text, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t)
    t = _h.unescape(t)
    t = re.sub(r"[ \t]*\n\s*", "\n", t)
    meta = {"title": title}
    for k, rx in _META_RE.items():
        mm = rx.search(t)
        meta[k.lower()] = mm.group(1).strip().rstrip(" ,") if mm else ""
    return meta
