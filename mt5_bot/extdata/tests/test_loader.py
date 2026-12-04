import datetime as dt
import hashlib
import json

import numpy as np
import pytest

from extdata import fetch, loader, rates, rules, store
from extdata.tests.helpers import fake_download_factory

DISC_END = 1546300800          # 2019-01-01 server midnight (long track discovery end)
RECENT_END = 1640995200        # 2022-01-01


def ep(y, m, d, h=0):
    return int(dt.datetime(y, m, d, h, tzinfo=dt.timezone.utc).timestamp())


def put_series(cache, name, rows, kind="fred", fields=None):
    """rows: (date, value or '', available_from int or 'unknown')"""
    store.write_series_tsv(cache / "fred" / (name + ".tsv"), ["date", "value", "available_from"], rows)
    man = store.read_manifest(cache)
    man[name] = {"series": name, "file": "fred/%s.tsv" % name, "source_url": "x", "download_time_utc": "t",
                 "rows_kept": len(rows), "first_date": rows[0][0], "last_date": rows[-1][0],
                 "sha256": store.sha256_file(cache / "fred" / (name + ".tsv")), "raw_sha256": "", "raw_bytes": 0}
    store.write_manifest(cache, man)


@pytest.fixture
def cache(tmp_path):
    c = tmp_path / "cache"
    c.mkdir()
    return c


@pytest.fixture
def fetched(tmp_path, monkeypatch):
    c = tmp_path / "fetched"
    fetch.fetch_all(str(c), download=fake_download_factory(), coverage_path=None)
    return c


def test_asof_never_returns_a_value_before_its_available_from(cache):
    rng = np.random.default_rng(1)
    days = [dt.date(2018, 1, 1) + dt.timedelta(days=i) for i in range(300)]
    rows = []
    for i, d in enumerate(days):
        lag = int(rng.integers(1, 6))                      # irregular lags, can make later obs available earlier
        v = "" if i % 7 == 3 else str(round(float(rng.normal()), 4))
        rows.append((d.isoformat(), v, ep(d.year, d.month, d.day) + lag * 86400))
    put_series(cache, "T", rows)
    times = np.sort(rng.integers(ep(2018, 1, 1), ep(2018, 12, 1), 500))
    vals, odates = loader.asof("T", times, cache=str(cache), return_dates=True)
    af = {r[0]: r[2] for r in rows}
    v_by = {r[0]: r[1] for r in rows}
    for t, v, od in zip(times, vals, odates):
        # brute force reference
        cand = [(r[0], float(r[1])) for r in rows if r[1] != "" and r[2] <= t]
        if not cand:
            assert np.isnan(v)
            continue
        ref = max(cand, key=lambda c: c[0])
        assert v == ref[1] and str(od) == ref[0]
        assert af[str(od)] <= t                              # never earlier than available_from
        assert v_by[str(od)] != ""                           # a missing source value is never returned


def test_asof_exact_boundary_and_forward_fill_only_forward(cache):
    put_series(cache, "B", [("2018-01-02", "1.0", ep(2018, 1, 3)), ("2018-01-03", "", ep(2018, 1, 4)),
                            ("2018-01-04", "3.0", ep(2018, 1, 5))])
    t = np.array([ep(2018, 1, 3) - 1, ep(2018, 1, 3), ep(2018, 1, 4), ep(2018, 1, 5) - 1, ep(2018, 1, 5)])
    v = loader.asof("B", t, cache=str(cache))
    assert np.isnan(v[0]) and v[1] == 1.0 and v[2] == 1.0 and v[3] == 1.0 and v[4] == 3.0


def test_unknown_release_rows_are_not_served(cache):
    put_series(cache, "U", [("2018-01-02", "1.0", ep(2018, 1, 3)), ("2018-01-03", "2.0", "unknown"),
                            ("2018-01-04", "3.0", ep(2018, 1, 9))])
    s = loader.load_series("U", cache=str(cache))
    assert list(s.values) == [1.0, 3.0] and s.meta["n_unknown_release"] == 1
    v = loader.asof("U", [ep(2018, 1, 7)], cache=str(cache))
    assert v[0] == 1.0                                       # the unknown row (2.0) never appears


def test_cftc_unknown_rows_end_to_end(tmp_path):
    """Written by the fetcher: the 2013 shutdown report (unknown) is stored as 'unknown' and not served."""
    from extdata.tests.helpers import cftc_text, make_zip

    def dl(url):
        if url.endswith(".zip"):
            kind = "disagg" if "disagg" in url else "fin"
            code = "088691" if kind == "disagg" else "13874A"
            if "2006_2016" in url:
                recs = [(code, "2013-09-24", "130924", {"oi": "7"}), (code, "2013-10-01", "131001", {"oi": "8"}),
                        (code, "2013-11-05", "131105", {"oi": "9"})]
                return make_zip(cftc_text(kind, recs))
            return make_zip(cftc_text(kind, []))
        raise fetch.FetchError("HTTP 404 Not Found")
    c = tmp_path / "c"
    fetch.fetch_all(str(c), download=dl, only=["CFTC"], coverage_path=None)
    txt = (c / "cftc" / "disagg_088691.tsv").read_text().splitlines()
    assert any(l.startswith("2013-10-01\tunknown") for l in txt)
    s = loader.load_series("cftc.disagg.088691.oi", cache=str(c))
    assert [str(d) for d in s.dates] == ["2013-09-24", "2013-11-05"] and list(s.values) == [7.0, 9.0]
    assert loader.unknown_release_report(str(c)) == [("2013-10-01", ["disagg_088691", "fin_13874A"])]
    v = loader.asof("cftc.disagg.088691.oi", [ep(2013, 10, 20), ep(2013, 11, 20)], cache=str(c))
    assert list(v) == [7.0, 9.0]


def test_discovery_bounds_long_and_recent_and_row_must_be_available_before_end(cache):
    rows = [("2018-12-27", "1.0", ep(2018, 12, 28)),
            ("2018-12-31", "2.0", ep(2019, 1, 1)),           # observed in discovery, available_from == end -> not served
            ("2019-06-03", "3.0", ep(2019, 6, 4)),
            ("2021-12-30", "4.0", ep(2021, 12, 31)),
            ("2022-01-03", "5.0", ep(2022, 1, 4))]
    put_series(cache, "D", rows)
    s = loader.load_series("D", period="discovery", track="long", cache=str(cache))
    assert list(s.values) == [1.0]
    s = loader.load_series("D", period="discovery", track="recent", cache=str(cache))
    assert list(s.values) == [1.0, 2.0, 3.0, 4.0]
    assert all(s.available_from < RECENT_END)
    with pytest.raises(ValueError):                           # track none has no discovery period
        loader.load_series("D", track="none", cache=str(cache))
    with pytest.raises(ValueError):
        loader.asof("D", [DISC_END], track="long", cache=str(cache))            # bar time not inside discovery
    loader.asof("D", [DISC_END - 1], track="long", cache=str(cache))


def test_locked_periods_refused_like_the_bar_loader(cache, tmp_path):
    put_series(cache, "L", [("2018-12-27", "1.0", ep(2018, 12, 28)), ("2020-01-02", "2.0", ep(2020, 1, 3))])
    markers = tmp_path / "markers"
    markers.mkdir()
    with pytest.raises(PermissionError):
        loader.load_series("L", period="confirmation", cache=str(cache), marker_dir=str(markers))
    with pytest.raises(PermissionError):
        loader.load_series("L", period="validation", cache=str(cache), marker_dir=str(markers), candidate_id="c1")
    with pytest.raises(PermissionError):
        loader.load_series("L", period="development", cache=str(cache))
    with pytest.raises(PermissionError):
        loader.load_series("L", period="structure", cache=str(cache))
    with pytest.raises(ValueError):
        loader.load_series("L", period="all", cache=str(cache))
    (markers / "confirmation_open_c1.json").write_text("{}")
    s = loader.load_series("L", period="confirmation", cache=str(cache), marker_dir=str(markers), candidate_id="c1")
    assert list(s.values) == [1.0, 2.0]
    (markers / "confirmation_spent_c1.json").write_text("{}")
    with pytest.raises(PermissionError):
        loader.load_series("L", period="confirmation", cache=str(cache), marker_dir=str(markers), candidate_id="c1")


def test_loader_refuses_file_with_sealed_row(cache):
    p = cache / "fred"
    p.mkdir()
    (p / "S.tsv").write_text("date\tvalue\tavailable_from\n2025-12-03\t1\t1764900000\n")
    with pytest.raises(ValueError):
        loader.load_series("S", cache=str(cache))


def test_manifest_hash_stable_and_sensitive(fetched, tmp_path):
    h1 = loader.ext_data_hash(str(fetched))
    h2 = loader.ext_data_hash(str(fetched))
    assert h1 == h2 and len(h1) == 64
    # refetch of unchanged source -> identical hash although download times differ
    c2 = tmp_path / "again"
    fetch.fetch_all(str(c2), download=fake_download_factory(), coverage_path=None)
    assert loader.ext_data_hash(str(c2)) == h1
    # hash = sha256 over sorted 'series\tfile_sha256\n'
    man = store.read_manifest(fetched)
    ref = hashlib.sha256("".join("%s\t%s\n" % (k, man[k]["sha256"]) for k in sorted(man)).encode()).hexdigest()
    assert ref == h1
    # tampering with a stored file is detected
    (fetched / "fred" / "VIXCLS.tsv").write_text((fetched / "fred" / "VIXCLS.tsv").read_text() + "2024-01-04\t5\t1\n")
    with pytest.raises(ValueError):
        loader.ext_data_hash(str(fetched))


def test_fred_sample_with_missing_values_stored_and_loaded(fetched):
    lines = (fetched / "fred" / "VIXCLS.tsv").read_text().splitlines()
    assert lines[0] == "date\tvalue\tavailable_from"
    assert lines[1].startswith("2020-01-02\t1.5\t") and lines[2].startswith("2020-01-03\t\t")      # '.' -> empty
    s = loader.load_series("VIXCLS", period="discovery", track="recent", cache=str(fetched))
    assert np.isnan(s.values[1]) and s.values[0] == 1.5


def test_cftc_sample_parsed_and_loaded(fetched):
    first = sorted(rules.DISAGG_CODES)[0]
    head = (fetched / "cftc" / ("disagg_%s.tsv" % first)).read_text().splitlines()
    assert head[0].split("\t")[:4] == ["date", "available_from", "release_date", "release_basis"]
    s = loader.load_series("cftc.disagg.%s.oi" % first, period="discovery", track="long", cache=str(fetched))
    assert [str(d) for d in s.dates] == ["2016-12-27"] and s.values[0] == 212492.0
    mm = loader.load_series("cftc.disagg.%s.mm_long" % first, track="long", cache=str(fetched))
    assert np.isnan(mm.values[0])                              # blank in the source stays missing
    # Tuesday 2016-12-27 -> Friday 30 Dec release -> Monday 2 Jan 2017 00:00 server
    assert int(s.available_from[0]) == ep(2017, 1, 2)
    # not visible before that moment
    assert np.isnan(loader.asof("cftc.disagg.%s.oi" % first, [ep(2017, 1, 1, 23)], track="recent", cache=str(fetched))[0])
    assert loader.asof("cftc.disagg.%s.oi" % first, [ep(2017, 1, 2)], track="recent", cache=str(fetched))[0] == 212492.0


def test_usd_overnight_rate_precedence_and_limits(cache):
    day = lambda y, m, d: dt.date(y, m, d)
    put_series(cache, "DFF", [("2018-03-30", "1.5", 0), ("2018-03-31", "1.5", 0), ("2018-04-02", "1.6", 0)])
    put_series(cache, "EFFR", [("2018-03-30", "1.7", 0), ("2018-04-03", "1.7", 0), ("2018-04-04", "1.8", 0)])
    put_series(cache, "SOFR", [("2018-04-03", "1.8", 0), ("2018-04-05", "", 0), ("2018-04-06", "1.9", 0)])
    c = str(cache)
    assert rates.usd_overnight_rate(day(2018, 3, 30), cache=c) == 1.7        # EFFR before SOFR starts
    assert rates.usd_overnight_rate(day(2018, 4, 2), cache=c) == 1.7         # EFFR carried (SOFR not started)
    assert rates.usd_overnight_rate(day(2018, 4, 3), cache=c) == 1.8         # SOFR wins from its first date
    assert rates.usd_overnight_rate(day(2018, 4, 5), cache=c) == 1.8         # missing SOFR: carried forward in time only
    assert rates.usd_overnight_rate(day(2018, 4, 6), cache=c) == 1.9
    assert np.isnan(rates.usd_overnight_rate(day(2018, 6, 1), cache=c))      # older than the staleness cap: no guess
    with pytest.raises(ValueError):
        rates.usd_overnight_rate(day(2025, 12, 1), cache=c)
    with pytest.raises(KeyError):
        rates.overnight_rate("XXX", day(2018, 4, 6), cache=c)


def test_overnight_rate_other_currencies_monthly_and_daily(cache):
    put_series(cache, "IRSTCI01JPM156N", [("2020-01-01", "-0.05", 0), ("2020-02-01", "-0.04", 0)])
    put_series(cache, "IUDSOIA", [("2020-01-02", "0.7", 0), ("2020-01-03", "0.71", 0)])
    c = str(cache)
    assert rates.overnight_rate("JPY", dt.date(2020, 1, 20), cache=c) == -0.05
    assert rates.overnight_rate("JPY", dt.date(2020, 2, 3), cache=c) == -0.04
    assert rates.overnight_rate("GBP", dt.date(2020, 1, 5), cache=c) == 0.71
    assert np.isnan(rates.overnight_rate("GBP", dt.date(2020, 1, 1), cache=c))
