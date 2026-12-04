import pytest

from extdata import fetch, rules, store
from extdata.parsing import ParseError, parse_cftc_text, parse_fred_csv
from extdata.tests.helpers import SEALED_TEXT, cftc_text, fake_download_factory


def test_fred_parser_drops_sealed_rows_and_missing_dot():
    text = ("observation_date,VIXCLS\n2025-11-26,18.1\n2025-11-27,.\n2025-11-28,17.0\n"
            "2025-12-01,99\n2025-12-02,98\n2026-03-04,97\n")
    rows, dropped = parse_fred_csv(text, "VIXCLS")
    assert dropped == 3
    assert [str(d) for d, _ in rows] == ["2025-11-26", "2025-11-27", "2025-11-28"]
    assert rows[1][1] is None and rows[0][1] == "18.1"          # '.' stays missing, text kept exactly
    assert all(d < rules.SEALED_DATE for d, _ in rows)


def test_fred_parser_rejects_wrong_header_and_bad_values():
    with pytest.raises(ParseError):
        parse_fred_csv("observation_date,OTHER\n2020-01-01,1\n", "VIXCLS")
    with pytest.raises(ValueError):
        parse_fred_csv("observation_date,VIXCLS\n2020-01-01,abc\n", "VIXCLS")
    with pytest.raises(ParseError):
        parse_fred_csv("observation_date,VIXCLS\n2020-01-01,1\n2020-01-01,2\n", "VIXCLS")


def test_cftc_parser_drops_sealed_rows_by_either_date_and_both_formats():
    fields = rules.DISAGG_FIELDS
    text = cftc_text("disagg", [
        ("088691", "2025-11-25", "251125", {"oi": "10", "mm_long": "."}),
        ("088691", "2025-12-02", "251202", {"oi": "11"}),
        ("088691", "2026-01-06", "260106", {"oi": "12"}),
        ("088691", "2025-11-18", "251201", {"oi": "13"}),        # report date fine, as-of field sealed -> dropped
        ("084691", "2020-01-07", "200107", {"oi": "14"}),
        ("999999", "2020-01-07", "200107", {"oi": "15"}),        # code not wanted
    ])
    out, names, dropped = parse_cftc_text(text, fields, rules.DISAGG_CODES)
    assert dropped == 3
    assert sorted(out) == ["084691", "088691"]
    assert [str(d) for d in out["088691"]] == ["2025-11-25"]
    assert out["088691"][list(out["088691"])[0]]["mm_long"] == ""   # '.' -> missing, not filled
    fin = cftc_text("fin", [("13874A", "12/27/2016 12:00:00 AM", "161227", {"oi": "212492.000000"}),
                            ("13874A", "12/2/2025 12:00:00 AM", "251202", {})])
    out2, _, dropped2 = parse_cftc_text(fin, rules.FIN_FIELDS, rules.FIN_CODES)
    assert dropped2 == 1 and [str(d) for d in out2["13874A"]] == ["2016-12-27"]
    assert out2["13874A"][list(out2["13874A"])[0]]["oi"] == "212492.000000"   # text kept as given


def test_cftc_parser_rejects_unparseable_date_instead_of_keeping_it():
    text = cftc_text("fin", [("13874A", "garbage", "251125", {})])
    with pytest.raises(ParseError):
        parse_cftc_text(text, rules.FIN_FIELDS, rules.FIN_CODES)


def test_conflicting_duplicate_rows_rejected():
    text = cftc_text("fin", [("13874A", "2020-01-07", "200107", {"oi": "1"}), ("13874A", "2020-01-07", "200107", {"oi": "2"})])
    with pytest.raises(ParseError):
        parse_cftc_text(text, rules.FIN_FIELDS, rules.FIN_CODES)


def test_fetch_writes_no_sealed_row_and_prints_none(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(fetch, "http_get", fake_download_factory())
    fetch.main(["--cache", str(tmp_path / "c")])
    printed = capsys.readouterr().out
    for s in SEALED_TEXT:
        assert s not in printed
    n_files = 0
    for p in (tmp_path / "c").rglob("*.tsv"):
        txt = p.read_text()
        if p.parent.name in ("fred", "cftc") and not p.name.startswith("codes_"):
            n_files += 1
            for ln in txt.splitlines()[1:]:
                assert ln.split("\t")[0] < "2025-12-01", (p, ln)
        for s in ("2025-12-01", "2026-01-02", "2025-12-02-"):
            if p.parent.name == "fred":
                assert s not in txt
    assert n_files > 20
    cov = (tmp_path / "c" / "manifest.tsv").read_text()
    assert "9.9" not in cov and "8.8" not in cov


def test_writer_refuses_a_sealed_row(tmp_path):
    with pytest.raises(ValueError):
        store.write_series_tsv(tmp_path / "x.tsv", ["date", "value"], [("2025-12-01", "1")])


def test_cache_inside_repository_refused():
    with pytest.raises(PermissionError):
        store.cache_dir(str(store.REPO_ROOT / "mt5_bot" / "extdata" / "cache_here"))


def test_sealed_epoch_matches_bar_loader():
    from research.common import dataloader
    assert rules.SEALED_EPOCH == dataloader.SEALED_FROM
