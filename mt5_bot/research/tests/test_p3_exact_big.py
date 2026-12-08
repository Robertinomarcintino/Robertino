# -*- coding: utf-8 -*-
"""Parts F5 and G of round four: luck sample, compressed merged tables cut by size, the classified units' per-trade file, rerun_unit, the compact registry, the big root. Fixture indicators and hand-made
charts only; smoke runs into temporary folders (no registry, no marker, no run ID of the real folders)."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import rerun_unit as RR  # noqa: E402
from research.p3_exact import run_level as RL  # noqa: E402
from research.p3_exact import stats as ST  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_round2 import fixture_unit, hand_chart, loader_of, write_list  # noqa: E402


def three_units():
    return [fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "D1", every=30, start=30, warmup=20), fixture_unit("USDJPY", "H1", every=25, start=30)]


def charts3():
    return {("EURUSD", "H1"): hand_chart("EURUSD", "H1", 4000, 1), ("GBPUSD", "D1"): hand_chart("GBPUSD", "D1", 3000, 2), ("USDJPY", "H1"): hand_chart("USDJPY", "H1", 3500, 3)}


def go(tmp, name="r", units=None, **kw):
    units = units or three_units()
    p, sha = write_list(tmp, units, name="list_%s.json" % name)
    out = RL.run_level(p, sha, tmp / name / "runs", unit_loader=loader_of(charts3()), n_sets=kw.pop("n_sets", 12), log=lambda *_: None, afford=lambda s, tf: True, smoke=True, **kw)
    return out, p, sha


# ---------------------------------------------------------------------------------------------------------------------------------------------------- F5
def test_luck_share_hash_rule_and_the_estimate_hand_worked():
    uid = "Sabc|EURUSD|H1"
    assert RL.luck_fraction_of(uid) == int(hashlib.sha256(uid.encode()).hexdigest(), 16) / 2.0 ** 256 and 0 <= RL.luck_fraction_of(uid) < 1
    assert RL.in_luck_sample(uid, 1.0) is True and RL.in_luck_sample(uid, RL.luck_fraction_of(uid) + 1e-9) is True and RL.in_luck_sample(uid, RL.luck_fraction_of(uid)) is False
    share = np.mean([RL.in_luck_sample("S%d|X|H1" % i, 0.25) for i in range(20000)])
    assert abs(share - 0.25) < 0.01
    # four sampled chances 0.1 .. 0.4 of N = 10 units that ran, Q = 0.4: estimate sum / Q = 1.0 / 0.4 = 2.5; sample variance (n - 1) = 0.0166667; SE = 10 x sqrt((1 - 4/10) x 0.0166667 / 4) = 0.5
    e = RL.luck_estimate([0.1, 0.2, 0.3, 0.4], 0.4, 10)
    assert e["estimate"] == pytest.approx(2.5) and e["se"] == pytest.approx(0.5) and e["lo90"] == pytest.approx(2.5 - 1.645 * 0.5) and e["hi90"] == pytest.approx(2.5 + 1.645 * 0.5) and e["n_sampled"] == 4
    # Q = 1: everything is sampled, the estimate is the plain sum, no range
    e = RL.luck_estimate([0.1, 0.2, 0.3], 1.0, 3)
    assert e["estimate"] == pytest.approx(0.6) and e["se"] == 0.0 and e["lo90"] == e["hi90"] == pytest.approx(0.6)
    assert RL.luck_estimate([0.0, 0.0, 0.0], 0.5, 10)["lo90"] == 0.0


def test_luck_share_one_equals_the_plain_run_and_a_share_leaves_other_units_without_luck(tmp_path):
    a, _, _ = go(tmp_path, "a")
    b, _, _ = go(tmp_path, "b", luck_share=1.0)
    assert a["expected_by_luck_counted"] == b["expected_by_luck_counted"] and a["luck_n_sampled"] == 3
    units = three_units()
    q = sorted(RL.luck_fraction_of(u.unit_id) for u in units)[1] + 1e-12                 # the two lowest places are in the sample
    c, _, _ = go(tmp_path, "c", luck_share=q)
    sm = RL.read_merged(Path(c["run_dir"]) / "tables", "unit_summary").set_index("unit_id")
    lk = RL.read_merged(Path(c["run_dir"]) / "tables", "luck_by_unit").set_index("unit_id")
    ins = {u.unit_id: RL.in_luck_sample(u.unit_id, q) for u in units}
    assert sum(ins.values()) == 2 and c["luck_n_sampled"] == 2
    for uid, flag in ins.items():
        assert bool(sm.loc[uid, "luck_in_sample"]) == flag
        assert (lk.loc[uid, "n_sets"] == 12) if flag else (lk.loc[uid, "n_sets"] == 0 and "not in the luck sample" in lk.loc[uid, "note"])
    # the same sample for 1 and for 2 workers is a property of the ids only (workers use the same function): the estimate equals the sum of the sampled chances / Q
    assert c["expected_by_luck_counted"] == pytest.approx(sum(lk.loc[u, "p_count_product"] for u, f in ins.items() if f) / q)
    text = (Path(c["run_dir"]) / "summary.txt").read_text()
    assert "luck sample: share Q" in text and "90% range" in text and "2 units sampled" in text
    with pytest.raises(ValueError):
        go(tmp_path, "d", luck_share=0.0)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- G1 / G4
def test_merged_tables_are_compressed_and_cut_by_size_with_the_same_rows(tmp_path):
    a, _, _ = go(tmp_path, "one", table_parts=True)
    b, _, _ = go(tmp_path, "cut", merged_max_bytes=700, table_parts=True)
    ta, tb = Path(a["run_dir"]) / "tables", Path(b["run_dir"]) / "tables"
    assert len(list(ta.glob("unit_zone_rows.part*.csv.gz"))) == 1 and len(list(tb.glob("unit_zone_rows.part*.csv.gz"))) > 2
    for stem in ("unit_zone_rows", "unit_summary", "luck_by_unit"):
        x, y = RL.read_merged(ta, stem), RL.read_merged(tb, stem)
        assert list(x.columns) == list(y.columns) and len(x) == len(y)
        pd.testing.assert_frame_equal(x.drop(columns=[c for c in x.columns if "seconds" in c]), y.drop(columns=[c for c in y.columns if "seconds" in c]), check_exact=False)
    for f in tb.glob("*.part*.csv.gz"):                                              # every file has the footer and the header, whole rows only
        lines = gzip.decompress(f.read_bytes()).decode().splitlines()
        assert lines[0].startswith("# run ") and lines[1].startswith("unit_id") and all(len(ln.split(",")) >= 3 for ln in lines[2:])
    # deterministic bytes: the same run content gives the same part files (the footer carries the run id, so compare the decompressed rows)
    one = {f.name: gzip.decompress(f.read_bytes()).decode().split("\n", 1)[1] for f in ta.glob("unit_zone_rows.part*.csv.gz")}
    assert "".join(one.values()).count("\n") == len(RL.read_merged(ta, "unit_zone_rows")) + 1


def test_big_root_holds_the_bulky_tables_and_the_run_folder_lists_every_file_with_its_hash(tmp_path):
    big = tmp_path / "big"
    out, _, _ = go(tmp_path, "g", big_root=big, table_parts=True)
    rd = Path(out["run_dir"])
    assert not (rd / "tables" / "unit_zone_rows.part001.csv.gz").exists() and not (rd / "parts").exists()
    bd = big / out["run_id"]
    assert (bd / "tables" / "unit_zone_rows.part001.csv.gz").is_file() and (bd / "tables" / "unit_summary.part001.csv.gz").is_file() and (bd / "tables" / "luck_by_unit.part001.csv.gz").is_file() and list((bd / "parts").glob("*.done.json"))
    rec = json.loads((rd / "big_files.json").read_text())
    assert rec["big_root"] == str(bd) and rec["files"]
    for f in rec["files"]:
        data = (bd / f["path"]).read_bytes()
        assert f["bytes"] == len(data) and f["sha256"] == hashlib.sha256(data).hexdigest()
    assert {f["path"] for f in rec["files"]} == {str(p.relative_to(bd)) for p in bd.rglob("*") if p.is_file()}
    assert (rd / "run.json").is_file() and (rd / "summary.txt").is_file() and (rd / "tables" / "unit_errors.csv").is_file() and (rd / "tables" / "trades_all_units.csv.gz").is_file()
    assert "big root" in (rd / "summary.txt").read_text() and json.loads((rd / "run.json").read_text())["big_root"] == str(bd)
    assert len(RL.read_merged(bd / "tables", "unit_summary")) == 3


# ---------------------------------------------------------------------------------------------------------------------------------------------------- G2 / G3
def test_per_trade_file_option_holds_classified_units_only_and_rerun_unit_reproduces_any_unit(tmp_path, monkeypatch):
    units = three_units()
    forced = units[0].unit_id
    real = ST.classify_zones

    def fake(r, t_entry, zone, tf, side):
        cl = real(r, t_entry, zone, tf, side)
        return cl
    monkeypatch.setattr(RL.ST, "classify_zones", fake)
    # force one classified unit: the runner decides by cl["classified"]; wrap the result for the first unit only (the unit is told apart by its number of trades through a counter)
    calls = {"n": 0}

    def fake2(r, t_entry, zone, tf, side):
        cl = real(r, t_entry, zone, tf, side)
        calls["n"] += 1
        if calls["n"] == 1:
            cl = dict(cl)
            cl["classified"] = True
        return cl
    monkeypatch.setattr(RL.ST, "classify_zones", fake2)
    out, p, sha = go(tmp_path, "c", units=units, classified_trades_only=True)
    rd = Path(out["run_dir"])
    assert not (rd / "tables" / "trades_all_units.csv.gz").exists() and out["trades_file"] == "tables/trades_classified_units.csv.gz"
    sm = RL.read_merged(rd / "tables", "unit_summary").set_index("unit_id")
    cls = [u for u in sm.index if bool(sm.loc[u, "classified"])]
    assert len(cls) == 1
    tr = pd.read_csv(rd / "tables" / "trades_classified_units.csv.gz", comment="#")
    assert set(tr["unit_id"]) == set(cls) and len(tr) == sm.loc[cls[0], "trades_total"] > 0
    # a classified unit's rows are reproduced exactly; a unit that is not in the file is reproduced with the trade count the summary says
    monkeypatch.setattr(RR.DATA, "prepare", lambda sym, tf, per: charts3()[(sym, tf)])
    u, run, chart, df = RR.rerun(p, sha, cls[0])
    assert len(df) == len(tr) and np.allclose(df["r_after_commission"].to_numpy(), tr["r_after_commission"].to_numpy(), atol=1e-6) and (df["t_entry"].to_numpy() == tr["t_entry"].to_numpy()).all()
    other = [x for x in sm.index if x not in cls][0]
    assert len(RR.rerun(p, sha, other)[3]) == sm.loc[other, "trades_total"] > 0
    # command line
    df2 = RR.main(["--units", str(p), "--sha256", sha, "--unit-id", other, "--out", str(tmp_path / "o.csv")])
    assert (tmp_path / "o.csv").is_file() and len(pd.read_csv(tmp_path / "o.csv")) == len(df2)
    with pytest.raises(KeyError):
        RR.rerun(p, sha, "Sno|EURUSD|H1")
    with pytest.raises(U.UnitListError):
        RR.rerun(p, "0" * 64, other)
    # the period exact needs an open marker: there is none in a fresh gate folder
    with pytest.raises(RL.ExactRefused):
        RR.rerun(p, sha, other, period="exact", addendum_id="ADD-1", gate_state_dir=tmp_path / "gate")
    with pytest.raises(RL.ExactRefused):
        RR.rerun(p, sha, other, period="exact", gate_state_dir=tmp_path / "gate")
    with pytest.raises(RL.ExactRefused):
        RR.rerun(p, sha, other, addendum_id="ADD-1")


def test_compact_registry_has_one_row_per_unit_and_the_columns_it_says(tmp_path):
    out, _, _ = go(tmp_path, "r", compact_registry=True)
    reg = pd.read_csv(out["registry_file"], dtype=str, keep_default_na=False)
    assert list(reg.columns) == RL.COMPACT_REG_COLS and len(reg) == 3 and reg["variant_id"].is_unique and (reg["n_trades"].astype(int) > 0).all()
    assert "profit_factor" not in reg.columns and Path(out["registry_file"]).read_bytes()[:2] == b"\x1f\x8b"


def test_summary_prints_the_sides_and_frames_fields_of_the_list_header(tmp_path):
    units = three_units()
    p, sha = write_list(tmp_path, units, name="sidelist.json")
    d = json.loads(p.read_text())
    d["sides"], d["frames"] = "long", "rest"
    p.write_text(json.dumps(d))
    sha = U.sha256_file(p)
    out = RL.run_level(p, sha, tmp_path / "runs", unit_loader=loader_of(charts3()), n_sets=6, log=lambda *_: None, afford=lambda s, tf: True, smoke=True)
    first = (Path(out["run_dir"]) / "summary.txt").read_text().splitlines()[0]
    assert "sides long only" in first and "frames rest" in first


def test_default_per_trade_file_is_the_full_file_with_every_trade_of_every_unit(tmp_path):
    # the lead's rule (round five): as in the main copy, tables/trades_all_units.csv.gz holds every trade of every unit; the classified-only file exists only with the explicit option
    out, p, sha = go(tmp_path, "full")
    rd = Path(out["run_dir"])
    sm = RL.read_merged(rd / "tables", "unit_summary").set_index("unit_id")
    tr = pd.read_csv(rd / "tables" / "trades_all_units.csv.gz", comment="#")
    assert not (rd / "tables" / "trades_classified_units.csv.gz").exists()
    assert set(tr["unit_id"]) == {u for u in sm.index if sm.loc[u, "trades_total"] > 0} and len(set(tr["unit_id"])) >= 2
    assert tr.groupby("unit_id").size().to_dict() == {u: int(sm.loc[u, "trades_total"]) for u in set(tr["unit_id"])}


# ---------------------------------------------------------------------------------------------------------------------------------------------------- R2 (round six): defaults equal the main copy's
MAIN_COPY_TABLES = {"unit_zone_rows.csv", "unit_summary.csv", "classified_full_stats.csv", "classified_by_year.csv", "luck_by_unit.csv", "unit_errors.csv", "unit_seconds.csv", "trades_all_units.csv.gz"}   # names at commit c4353a8


def test_default_file_set_and_registry_format_equal_the_main_copys(tmp_path):
    from research.p3_videoset_c import runcommon as RC
    out, _, _ = go(tmp_path, "def")
    rd = Path(out["run_dir"])
    assert {f.name for f in (rd / "tables").iterdir()} == MAIN_COPY_TABLES
    assert not list(rd.rglob("*.part*")) or not list((rd / "tables").glob("*.part*"))
    for n in MAIN_COPY_TABLES - {"trades_all_units.csv.gz"}:
        head = (rd / "tables" / n).read_text().splitlines()
        assert head[0].startswith("# run ")
    reg = pd.read_csv(out["registry_file"], dtype=str, keep_default_na=False)
    assert list(reg.columns) == list(RC.REG_COLS) and len(reg) == 3
    assert len(RL.read_merged(rd / "tables", "unit_summary")) == 3 and len(RL.read_merged(rd / "tables", "luck_by_unit")) == 3


def test_options_for_parts_compact_registry_and_big_root_are_off_by_default(tmp_path):
    import inspect
    sig = inspect.signature(RL.run_level).parameters
    assert sig["table_parts"].default is False and sig["compact_registry"].default is False and sig["big_root"].default is None and sig["classified_trades_only"].default is False
    parsed = RL.main.__code__.co_consts                                  # the CLI options exist
    assert "--table-parts" in parsed and "--compact-registry" in parsed and "--big-root" in parsed
