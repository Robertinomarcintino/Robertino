import gzip
import json
import shutil

import pytest

import barsbin
import fixture_export as fx
from research.common import dataloader as dl
from research.p1_data_inventory import check_export as ce

EXP = fx.EXPORT_NAME


def run(repo, runs, workers=1):
    r, C, overall = ce.run_acceptance(repo, EXP, runs_root=runs, workers=workers)
    return r, C, overall


def status(C, needle):
    rows = [r for r in C.rows if needle in r["check"]]
    assert rows, "no check containing %r" % needle
    return rows[0]["status"]


def test_clean_fixture_passes(repo, runs):
    r, C, overall = run(repo, runs)
    assert overall == "PASS", [x for x in C.rows if x["status"] == "FAIL"]
    assert C.n("FAIL") == 0
    assert (r.dir / "acceptance_report.md").is_file() and (r.dir / "acceptance.json").is_file()
    js = json.loads((r.dir / "acceptance.json").read_text())
    assert js["overall"] == "PASS" and js["cost_model"] == "cm-mt5-0.1" and js["data_hash"] == dl.data_hash(repo, EXP)
    md = (r.dir / "acceptance_report.md").read_text()
    assert r.run_id in md and dl.data_hash(repo, EXP)[:16] in md and "cm-mt5-0.1" in md
    assert "Mt5BotExport summary" in md                      # summary.txt shown
    assert "PROJECTION" in md or "Projection" in md          # quick-test projection, stated as such
    # the expected WARNs of the fixture (a failed unit, a core symbol without ticks, a thin bucket)
    assert status(C, "failed units") == "WARN"
    assert status(C, "every core symbol with bars has tick statistics") == "WARN"
    assert status(C, "n_ticks < 30") == "WARN"


def test_main_exit_codes(repo, runs, capsys):
    assert ce.main(["--repo", str(repo), "--export", EXP, "--runs-root", str(runs)]) == 0
    assert "PASS" in capsys.readouterr().out
    (repo / EXP / "bulk" / "bars" / "H1" / "EURUSD.bars.gz").unlink()
    assert ce.main(["--repo", str(repo), "--export", EXP, "--runs-root", str(runs)]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_workers_give_same_result(repo, runs):
    _, C1, _ = run(repo, runs, 1)
    _, C2, _ = run(repo, runs, 2)
    assert [(r["check"], r["status"], r["count"]) for r in C1.rows] == [(r["check"], r["status"], r["count"]) for r in C2.rows]


def test_fail_missing_bars_file(repo, runs):
    (repo / EXP / "bulk" / "bars" / "D1" / "US500.bars.gz").unlink()
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "has its .bars.gz") == "FAIL"
    assert "US500" in [r for r in C.rows if "has its .bars.gz" in r["check"]][0]["items"][0]


def test_fail_hash_mismatch(repo, runs):
    # a different but perfectly valid file: decodes, same name, hash differs from the manifest
    spec = fx.SYMS[1]
    arr = fx.make_bars("D1", spec, 777)
    arr = {k: v[arr["time"] < fx.SEALED] for k, v in arr.items()}
    p = repo / EXP / "bulk" / "bars" / "D1" / "US500.bars.gz"
    barsbin.write_bars_bin(str(p), arr, spec["point"], spec["digits"])
    _, C, overall = run(repo, runs)
    assert overall == "FAIL"
    assert status(C, "equal the manifest entry") == "FAIL"
    assert status(C, "every .bars.gz decodes") == "PASS"


def test_fail_corrupt_file(repo, runs):
    p = repo / EXP / "bulk" / "bars" / "H1" / "XAUUSD.bars.gz"
    raw = gzip.decompress(p.read_bytes())
    p.write_bytes(gzip.compress(raw[: len(raw) // 2]))
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "every .bars.gz decodes") == "FAIL"


def test_fail_sealed_bar_smuggled(repo, runs):
    spec = fx.SYMS[0]
    arr = fx.make_bars("D1", spec, 5)
    assert arr["time"].max() >= fx.SEALED
    barsbin.write_bars_bin(str(repo / EXP / "bulk" / "bars" / "D1" / "EURUSD.bars.gz"), arr, spec["point"], spec["digits"])
    _, C, overall = run(repo, runs)
    assert overall == "FAIL"
    assert status(C, "all bar times < sealed cut") == "FAIL"
    # structural check output carries no prices
    md = ""
    for r in C.rows:
        md += " ".join(r["items"]) + r["detail"]
    assert "open" not in md.lower().replace("opened", "")


def test_fail_forbidden_column(repo, runs):
    (repo / EXP / "small" / "extra.tsv").write_text("symbol\tbid\task\nEURUSD\t1.1\t1.2\n")
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "no forbidden column names") == "FAIL"


def test_fail_privacy_key(repo, runs):
    p = repo / EXP / "small" / "account.tsv"
    p.write_text(p.read_text() + "ACCOUNT_LOGIN\t12345\n")
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "no privacy keys") == "FAIL"


def test_symbols_static_name_column_is_allowed(repo, runs):
    _, C, _ = run(repo, runs)
    assert status(C, "no forbidden column names") == "PASS"


def test_fail_count_mismatch(repo, runs):
    p = repo / EXP / "small" / "inventory_bars.tsv"
    lines = p.read_text().split("\n")
    out = []
    for ln in lines:
        f = ln.split("\t")
        if len(f) > 6 and f[0] == "FLATSYM" and f[3] == "D1":
            f[5], f[6] = str(int(f[5]) + 1), str(int(f[6]) + 1)
            ln = "\t".join(f)
        out.append(ln)
    p.write_text("\n".join(out))
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "n == n_presealed") == "FAIL"
    assert status(C, "bars_per_year sums match") == "FAIL" or status(C, "n == n_presealed") == "FAIL"


def test_fail_sealed_folder_and_file_in_repo(repo, runs):
    (repo / EXP / "4_SEALED_do_not_send").mkdir()
    (repo / EXP / "small" / "specs_snapshot.tsv").write_text("symbol\nEURUSD\n")
    _, C, overall = run(repo, runs)
    assert overall == "FAIL"
    assert status(C, "no 3_keep_local / 4_SEALED_do_not_send folder") == "FAIL"
    assert status(C, "no specs_snapshot.tsv") == "FAIL"


def test_sealed_file_copy_detected_by_hash(repo, fixture_a, runs):
    sealed = fixture_a["src"] / "4_SEALED_do_not_send" / "bars" / "D1" / "EURUSD.bars"
    assert sealed.is_file()
    dst = repo / EXP / "bulk" / "bars" / "D1" / "EURUSD.bars.gz"
    dst.write_bytes(gzip.compress(sealed.read_bytes()))
    _, C, overall = run(repo, runs)
    assert overall == "FAIL"
    assert status(C, "byte-identical to a sealed file") == "FAIL"


def test_fail_wrong_sealed_cut_and_maxbars(repo, runs):
    p = repo / EXP / "small" / "terminal.tsv"
    t = p.read_text().replace("sealed_from_epoch\t1764547200", "sealed_from_epoch\t1764547201").replace(
        "TERMINAL_MAXBARS\t2147483647", "TERMINAL_MAXBARS\t100000")
    p.write_text(t)
    _, C, overall = run(repo, runs)
    assert status(C, "sealed cut") == "FAIL" and status(C, "terminal maxbars") == "FAIL" and overall == "FAIL"


def test_fail_missing_small_file_and_manifest(repo, runs):
    (repo / EXP / "small" / "sessions.tsv").unlink()
    (repo / EXP / "manifest_sha256.tsv").unlink()
    _, C, overall = run(repo, runs)
    assert overall == "FAIL"
    assert status(C, "required small files present") == "FAIL" and status(C, "manifest_sha256.tsv") == "FAIL"


def test_fail_header_and_quantile_order(repo, runs):
    p = repo / EXP / "small" / "spread_by_hour_ticks.tsv"
    lines = p.read_text().split("\n")
    f = lines[-3].split("\t")
    f[7], f[5] = "1", "50"            # median < spread_min
    lines[-3] = "\t".join(f)
    p.write_text("\n".join(lines))
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "quantile ordering min") == "FAIL"


def test_deal_price_after_cut_fails(repo, runs):
    p = repo / EXP / "small" / "deals_costs.tsv"
    p.write_text(p.read_text().replace("0.00000000\t\n", "0.00000000\t1.2\n"))
    _, C, overall = run(repo, runs)
    assert overall == "FAIL" and status(C, "deals at or after the sealed cut") == "FAIL"


def test_report_has_no_price_numbers_for_clean(repo, runs):
    r, C, _ = run(repo, runs)
    assert "SYMBOL_BID" not in (r.dir / "acceptance_report.md").read_text()


def test_projection_arithmetic(repo, runs):
    _, C, _ = run(repo, runs)
    # build the same numbers independently from the files
    inv = dl.list_units(repo, EXP)
    st = dl.read_small(repo, EXP, "symbols_static.tsv")
    n_core = int(((st.tier == "core") & (st.SYMBOL_TRADE_MODE != "0")).sum())
    n_bulk = int(((st.tier == "bulk") & (st.SYMBOL_TRADE_MODE != "0")).sum())
    tot = 0.0
    for tier, n, tfs in (("core", n_core, ("M1", "M5", "M15", "H1", "D1")), ("bulk", n_bulk, ("H1", "D1"))):
        for tf in tfs:
            g = inv[(inv.tier == tier) & (inv.tf == tf)]["load_seconds"].dropna()
            if len(g):
                tot += g.mean() * n
    row = [r for r in C.rows if r["section"] == "projection"][0]
    assert "%.1f h" % (tot / 3600) in row["detail"]
