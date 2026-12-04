import io
import zipfile

from extdata import rules

SEALED_TEXT = ("2025-12-01", "2025-12-02", "2026-01-02", "2026-01-06")


def fred_csv(series, rows):
    return ("observation_date,%s\n" % series + "".join("%s,%s\n" % r for r in rows)).encode()


def cftc_text(kind, recs):
    """recs: list of (code, report_date_text, yymmdd, {field: value})"""
    fields = rules.CFTC_FIELDS[kind]
    head = ["Market_and_Exchange_Names", "As_of_Date_In_Form_YYMMDD", "Report_Date_as_YYYY-MM-DD",
            "CFTC_Contract_Market_Code", "CFTC_Market_Code"] + list(fields.values())
    out = [",".join('"%s"' % h if "," in h else h for h in head)]
    for code, d, yy, vals in recs:
        row = ['"GOLD, TEST - COMMODITY EXCHANGE INC."', yy, d, code, "CMX"] + [str(vals.get(k, "1")) for k in fields]
        out.append(",".join(row))
    return "\r\n".join(out) + "\r\n"


def make_zip(text, name="f.txt"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(name, text)
    return b.getvalue()


def fake_download_factory():
    """Serves, for every URL the fetcher asks, small samples that contain sealed rows."""
    def dl(url):
        if "fredgraph.csv" in url:
            sid = url.split("id=")[1].split("&")[0]
            rows = [("2020-01-02", "1.5"), ("2020-01-03", "."), ("2025-11-28", "2.5"), ("2025-12-01", "9.9"), ("2026-01-02", "8.8")]
            if sid.startswith("IRST"):
                rows = [("2020-01-01", "1.0"), ("2025-11-01", "2.0"), ("2025-12-01", "7.7")]
            return fred_csv(sid, rows)
        if "/series/" in url:
            return (b"<html><head><title>Test Series (X) | FRED | St. Louis Fed</title></head><body>"
                    b"<p>Frequency:</p>\n</body></html>")
        if "HistoricalSpecialAnnouncements" in url:
            return b"lapse in federal appropriations ION National Day of Mourning"
        if url.endswith(".zip"):
            kind = "disagg" if "disagg" in url else "fin"
            code = sorted(rules.CFTC_CODES[kind])[0]
            recs = []
            if url.endswith("_2025.zip"):
                recs = [(code, "2025-11-25" if kind == "disagg" else "11/25/2025 12:00:00 AM", "251125", {"oi": "5"}),
                        (code, "2025-12-02", "251202", {"oi": "6"}),
                        (code, "2026-01-06", "260106", {"oi": "7"}),
                        ("999999", "2025-11-25", "251125", {})]
            elif "2006_2016" in url:
                recs = [(code, "2016-12-27" if kind == "disagg" else "12/27/2016 12:00:00 AM", "161227", {"oi": "212492.000000", "mm_long": ""} if kind == "disagg" else {"oi": "3"})]
            return make_zip(cftc_text(kind, recs))
        raise AssertionError("unexpected url " + url)
    return dl
