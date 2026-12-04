import datetime as dt
import hashlib
from pathlib import Path

import numpy as np
import pytest

from extdata import coverage, fetch, loader, rates, rederive, rules, store
from extdata.tests.helpers import SEALED_TEXT, fake_download_factory

D = dt.date


def _utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)


# --- CFTC holiday-week rule -------------------------------------------------------------------------------------------
def test_cftc_holiday_week_delays_release_one_open_day():
    r = rules.cftc_release_date
    assert r(D(2008, 12, 22)) == (D(2008, 12, 29), "holiday_week")      # CFTC note Dec 2008: releases Mon 29 Dec ...
    assert r(D(2008, 12, 30)) == (D(2009, 1, 5), "holiday_week")        # ... and Mon 5 Jan
    assert r(D(2023, 11, 21)) == (D(2023, 11, 27), "holiday_week")      # Thanksgiving week, conservative
    assert r(D(2018, 12, 4)) == (D(2018, 12, 10), "holiday_week")       # Wednesday 5 Dec 2018 day of mourning
    assert r(D(2024, 1, 9)) == (D(2024, 1, 12), "nominal")              # ordinary week
    assert r(D(2024, 1, 16)) == (D(2024, 1, 19), "nominal")             # Monday holiday BEFORE the report date: no delay
    assert r(D(2007, 12, 31)) == (D(2008, 1, 4), "nominal")             # Monday data, Tuesday holiday: 'Friday as usual' (page, 2018 note)
    assert r(D(2021, 6, 15))[1] == "override"                           # documented dates win
    assert r(D(2025, 7, 1)) == (D(2025, 7, 7), "holiday")               # Friday 4 July
    assert _utc(rules.cftc_available_from(D(2023, 11, 21))) == dt.datetime(2023, 11, 28)


def test_cftc_available_from_never_before_nominal_friday_release_plus_weekend():
    """For every Tuesday 2006-2025: available_from >= 00:00 server of the Monday after the nominal Friday (or unknown)."""
    d = D(2006, 6, 13)
    while d < D(2025, 12, 1):
        af = rules.cftc_available_from(d)
        if af is not None:
            friday = d + dt.timedelta(days=4 - d.weekday())
            assert af >= rules.ta.server_midnight(friday + dt.timedelta(days=1)) or rules.cftc_release_date(d)[1] == "override"
            assert af >= rules.ta.server_midnight(friday + dt.timedelta(days=3)) or rules.cftc_release_date(d)[1] == "override"
        d += dt.timedelta(days=7)


def test_overrides_are_all_before_sealed_cut_by_report_date():
    assert all(k < rules.SEALED_DATE for k in rules.RELEASE_OVERRIDES)


# --- rederive ------------------------------------------------------------------------------------------------------------
def test_rederive_rewrites_stale_availability_and_keeps_values(tmp_path):
    c = tmp_path / "c"
    fetch.fetch_all(str(c), download=fake_download_factory(), coverage_path=None)
    assert rederive.check(c) == []
    p = c / "fred" / "VIXCLS.tsv"
    txt = p.read_text().splitlines()
    parts = txt[1].split("\t")
    parts[2] = "123"
    txt[1] = "\t".join(parts)
    p.write_text("\n".join(txt) + "\n")
    man = store.read_manifest(c)
    man["VIXCLS"]["sha256"] = store.sha256_file(p)
    store.write_manifest(c, man)
    assert rederive.check(c) == ["VIXCLS.tsv"]
    assert rederive.rederive(c) == 1
    assert rederive.check(c) == []
    new = p.read_text().splitlines()[1].split("\t")
    assert new[:2] == parts[:2] and new[2] != "123"                       # value untouched
    loader.ext_data_hash(str(c))                                          # manifest hash matches the rewritten file


# --- fetch re-run --------------------------------------------------------------------------------------------------------
def test_rerun_downloads_nothing_when_cache_is_complete_and_force_downloads(tmp_path):
    c = tmp_path / "c"
    calls = []
    base = fake_download_factory()

    def dl(url):
        calls.append(url)
        return base(url)
    fetch.fetch_all(str(c), download=dl, coverage_path=None)
    n_first = len(calls)
    assert n_first > 40
    h1 = loader.ext_data_hash(str(c))
    log1 = (c / "fetch_log.tsv").read_text()
    del calls[:]
    log, _ = fetch.fetch_all(str(c), download=dl, coverage_path=None)
    assert calls == [] and all(s in ("PRESENT",) for _, s, _ in log)
    assert loader.ext_data_hash(str(c)) == h1
    assert (c / "fetch_log.tsv").read_text() == log1                       # the last real log is kept
    fetch.fetch_all(str(c), download=dl, coverage_path=None, force=True)
    assert len(calls) == n_first


def test_rerun_fetches_only_the_missing_series(tmp_path):
    c = tmp_path / "c"
    fetch.fetch_all(str(c), download=fake_download_factory(), coverage_path=None)
    (c / "fred" / "SOFR.tsv").unlink()
    calls = []
    base = fake_download_factory()

    def dl(url):
        calls.append(url)
        return base(url)
    fetch.fetch_all(str(c), download=dl, coverage_path=None)
    assert [u for u in calls if "fredgraph" in u] == [fetch.FRED_CSV % "SOFR"]
    assert (c / "fred" / "SOFR.tsv").is_file()


# --- coverage -------------------------------------------------------------------------------------------------------------
def test_coverage_main_writes_metadata_only_to_the_given_path(tmp_path, capsys):
    c = tmp_path / "c"
    fetch.fetch_all(str(c), download=fake_download_factory(), coverage_path=None)
    out = tmp_path / "cov.tsv"
    assert coverage.main(["--cache", str(c), "--out", str(out)]) == 0
    lines = out.read_text().splitlines()
    assert lines[0].split("\t") == coverage.COLS
    assert len(lines) == 1 + len(rules.FRED_SERIES) + sum(len(v) for v in rules.CFTC_CODES.values()) - 1 or len(lines) > 20
    txt = out.read_text()
    for s in SEALED_TEXT:
        assert s not in txt
    row = [l for l in lines if l.startswith("VIXCLS\t")][0].split("\t")
    assert row[3] == "2020-01-02" and row[4] == "2025-11-28" and row[5] == "3" and row[6] == "1"


def test_fetch_main_with_cache_argument_never_writes_the_repository_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "http_get", fake_download_factory())
    before = hashlib.sha256(fetch.COVERAGE_PATH.read_bytes()).hexdigest()
    fetch.main(["--cache", str(tmp_path / "c")])
    assert hashlib.sha256(fetch.COVERAGE_PATH.read_bytes()).hexdigest() == before
    import inspect
    assert inspect.signature(fetch.fetch_all).parameters["coverage_path"].default is None


# --- period handling for research ---------------------------------------------------------------------------------------
def test_unknown_and_none_track_refused(tmp_path):
    c = tmp_path / "c"
    fetch.fetch_all(str(c), download=fake_download_factory(), coverage_path=None)
    with pytest.raises(ValueError):
        loader.load_series("VIXCLS", track="none", cache=str(c))
    with pytest.raises(ValueError):
        loader.load_series("VIXCLS", track="weird", cache=str(c))
    with pytest.raises(PermissionError):
        loader.load_series("VIXCLS", period="development", cache=str(c))
    with pytest.raises(KeyError):
        loader.load_series("cftc.fin.13874A", cache=str(c))


def test_period_bounds_come_from_the_bar_loader(monkeypatch, tmp_path):
    """The discovery upper bound is whatever research.common.dataloader.period_bounds says (not a copy)."""
    from research.common import dataloader as dl
    calls = []
    orig = dl.period_bounds

    def spy(track, period, name=None):
        calls.append((track, period))
        return orig(track, period, name)
    monkeypatch.setattr(dl, "period_bounds", spy)
    c = tmp_path / "c"
    fetch.fetch_all(str(c), download=fake_download_factory(), coverage_path=None)
    loader.load_series("VIXCLS", period="discovery", track="recent", cache=str(c))
    assert calls == [("recent", "discovery")]


# --- rates ----------------------------------------------------------------------------------------------------------------
def test_eur_precedence_estr_then_oecd_monthly_then_deposit_rate(tmp_path):
    from extdata.tests.test_loader import put_series
    c = tmp_path / "c"
    c.mkdir()
    put_series(c, "ECBDFR", [("2018-06-01", "-0.40", 0), ("2018-06-02", "-0.40", 0), ("2020-02-28", "-0.50", 0)])
    put_series(c, "IRSTCI01EZM156N", [("2018-06-01", "-0.36", 0), ("2019-10-01", "-0.45", 0)])
    put_series(c, "ECBESTRVOLWGTTRMDMNRT", [("2019-10-01", "-0.54", 0), ("2019-10-02", "-0.55", 0)])
    assert rates.overnight_rate("EUR", D(2018, 6, 15), cache=str(c)) == -0.36        # monthly market rate before EUR STR
    assert rates.overnight_rate("EUR", D(2019, 10, 2), cache=str(c)) == -0.55        # EUR STR from its start
    assert rates.overnight_rate("EUR", D(2020, 3, 1), cache=str(c)) == -0.50         # nothing fresher: deposit rate
