# -*- coding: utf-8 -*-
"""Runner smoke test on REAL discovery bars (through the earlier tracks' loaders) with FIXTURE units: entries on fixed calendar bars (every 40th bar, alternating sides), not strategies. The test checks
internal consistency only (row counts, zone sums equal totals, hashes present, nothing registered, the bad cases refused); it prints no performance figure."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import run_level as RL  # noqa: E402
from research.p3_exact import units as U  # noqa: E402


def assert_real_registry_files_belong_to_real_runs():
    from test_p3_exact_round2 import assert_real_registry_files_belong_to_real_runs as check
    check()


def fixture_unit(instrument, tf, htf=None, every=40, start=40, warmup=50):
    comps = [{"name": "f", "indicator": "fixture_every", "role": "signal", "keys": ["long", "short"], "params": {"every": every, "start": start}, "tf": None, "warmup": warmup}]
    entry = {"op": "marks", "comp": "f", "long_key": "long", "short_key": "short"}
    if htf:
        comps.append({"name": "g", "indicator": "fixture_every", "role": "direction", "keys": ["state"], "params": {"every": 3, "start": 3}, "tf": htf, "warmup": 20})
        entry = {"op": "gate", "events": entry, "state": {"comp": "g", "key": "state"}}
    return U.Unit.from_dict({"instrument": instrument, "tf": tf, "htf": htf, "components": comps, "entry": entry})


def write_list(tmp_path, units, name="list.json"):
    d = {"schema": U.SCHEMA, "list_id": "fixture-smoke", "level": "L0-fixture", "addendum": "none (engine test)", "n_units": len(units), "units": [u.to_dict(with_hash=True) for u in units]}
    p = tmp_path / name
    p.write_text(json.dumps(d), encoding="utf-8")
    return p, U.sha256_file(p)


@pytest.fixture(scope="module")
def smoke(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("smoke")
    units = [fixture_unit("EURUSD", "D1"), fixture_unit("EURUSD", "H1", htf="H4"), fixture_unit("NOSUCHSYMBOL", "H1")]
    p, sha = write_list(tmp, units)
    out = RL.run_level(p, sha, tmp / "runs", n_sets=20, smoke=True, log=lambda *_: None)
    return out, tmp, units, sha


def test_run_folder_record_and_hashes(smoke):
    out, tmp, units, sha = smoke
    d = Path(out["run_dir"])
    assert d.parent == tmp / "runs" and d.is_dir()
    meta = json.loads((d / "run.json").read_text())
    assert meta["run_id"] == out["run_id"] and meta["status"] in ("ok", "ok_with_unit_errors")
    assert len(meta["data_hash"]) == 64 and meta["cost_model"] == "cm-mt5-0.1" and meta["unit_list"]["sha256"] == sha and meta["smoke"] is True
    assert meta["period"] == "discovery" and meta["settings"]["n_sets_luck"] == 20
    ch = meta["code_file_sha256"]
    assert "research/p3_exact/kernel.py" in ch and "research/p3_videoset/kernel.py" in ch and all(len(v) == 64 for v in ch.values())
    assert meta["notes"]["n_units_listed"] == 3 and meta["notes"]["n_units_run"] == 2 and meta["notes"]["n_units_error"] == 1


def test_one_row_per_unit_and_zone_and_zone_sums_equal_totals(smoke):
    out, tmp, units, _ = smoke
    tabs = Path(out["run_dir"]) / "tables"
    z = RL.read_merged(tabs, "unit_zone_rows")
    s = RL.read_merged(tabs, "unit_summary")
    assert len(z) == 2 * 3 and set(z["zone"]) == {1, 2, 3} and len(s) == 2
    for uid, g in z.groupby("unit_id"):
        row = s[s["unit_id"] == uid].iloc[0]
        assert g["n_trades"].sum() == row["trades_total"] == row["trades_taken"]                  # zone sums equal the total
        assert g["n_long"].sum() + g["n_short"].sum() == g["n_trades"].sum()
        assert (g[g["zone"].isin([2, 3])]["n_trades"] == 0).all()                                   # discovery data only reaches zone 1 (zones 2 and 3 are not loaded)
        assert not g["unit_classified"].any() and not row["classified"]
    assert (s["trades_total"] > 0).all()
    # nothing the engine dropped is invisible
    for col in ("entry_events_long", "entry_events_short", "discarded_by_warmup_long", "discarded_by_warmup_short", "incomplete_open_at_data_end", "entry_hour_fails_spread_test",
                "atr_undefined", "ignored_same_direction_in_position"):
        assert col in s.columns
    assert (s["discarded_by_warmup_long"] + s["discarded_by_warmup_short"] > 0).all() and (s["warmup_end_index"] >= 50).all()
    # the higher-timeframe unit's warm-up (20 H4 bars = 80 hours of chart bars) is larger than its chart component's 50
    assert s[s["tf"] == "H1"]["warmup_end_index"].iloc[0] > 50


def test_footers_luck_and_errors(smoke):
    out, tmp, units, _ = smoke
    tabs = Path(out["run_dir"]) / "tables"
    import gzip
    first = gzip.decompress((tabs / "unit_zone_rows.part001.csv.gz").read_bytes()).decode().splitlines()[0]
    assert first.startswith("# run %s | data " % out["run_id"]) and "cost model cm-mt5-0.1" in first and "discovery" in first
    lk = RL.read_merged(tabs, "luck_by_unit")
    assert len(lk) == 2 and ((lk["p_luck"] >= 0) & (lk["p_luck"] <= 1)).all() and (lk["n_sets"] == 20).all() and (lk["seeds"].astype(str).str.len() > 0).all()
    er = pd.read_csv(tabs / "unit_errors.csv", comment="#")
    assert len(er) == 1 and "NOSUCHSYMBOL" in er["unit_id"].iloc[0]
    assert out["expected_by_luck"] == pytest.approx(lk["p_zone_product"].sum()) and out["expected_by_luck_joint_share"] == pytest.approx(lk["p_luck"].sum()) and out["n_classified"] == 0
    assert (tabs / "classified_full_stats.csv").exists()                                         # empty: no fixture unit classifies, the file is still written


def test_smoke_writes_its_registry_rows_only_under_its_root(smoke, tmp_path):
    out, tmp, _, _ = smoke
    assert [p.name for p in tmp.glob("**/registry*")] == ["registry_p3_exact_%s.csv.gz" % out["run_id"]]       # A7: smoke rows go into the temporary root
    assert Path(out["run_dir"]).is_relative_to(tmp)
    assert_real_registry_files_belong_to_real_runs()                                                           # and nothing was written into the real reports folder


def test_wrong_sha_refuses_before_any_run(tmp_path):
    p, sha = write_list(tmp_path, [fixture_unit("EURUSD", "D1")])
    with pytest.raises(U.UnitListError):
        RL.run_level(p, "f" * 64, tmp_path / "runs", smoke=True, log=lambda *_: None)
    assert not (tmp_path / "runs").exists() or list((tmp_path / "runs").iterdir()) == []
    with pytest.raises(U.UnitListError):
        RL.main(["--units", str(p), "--sha256", "0" * 64, "--smoke", str(tmp_path / "s")])


def test_other_period_is_refused_per_unit_without_touching_locks(tmp_path):
    p, sha = write_list(tmp_path, [fixture_unit("EURUSD", "D1")])
    out = RL.run_level(p, sha, tmp_path / "runs", period="development", n_sets=5, smoke=True, log=lambda *_: None)
    er = pd.read_csv(Path(out["run_dir"]) / "tables" / "unit_errors.csv", comment="#")
    assert len(er) == 1 and "PeriodNotAvailable" in er["error"].iloc[0] and out["n_units_run"] == 0


def test_cli_smoke_mode(tmp_path):
    p, sha = write_list(tmp_path, [fixture_unit("EURUSD", "D1")])
    res = RL.main(["--units", str(p), "--sha256", sha, "--smoke", str(tmp_path / "s"), "--n-sets", "10"])
    assert res["n_units_run"] == 1 and (tmp_path / "s" / "runs" / res["run_id"] / "run.json").exists()


def test_full_statistics_branch_on_real_bars_with_a_forced_classification(tmp_path, monkeypatch):
    """The branch that writes the full statistics of a classified unit is run on real fixture trades by FORCING the classified flag (a test device: no fixture unit classifies by itself).
    Only structure and sums are checked, no figure is printed."""
    real = RL.ST.classify_zones

    def forced(*a, **k):
        d = real(*a, **k)
        d["classified"] = True
        return d

    monkeypatch.setattr(RL.ST, "classify_zones", forced)
    p, sha = write_list(tmp_path, [fixture_unit("EURUSD", "D1")])
    out = RL.run_level(p, sha, tmp_path / "runs", n_sets=10, smoke=True, include_financing=True, log=lambda *_: None)
    tabs = Path(out["run_dir"]) / "tables"
    f = pd.read_csv(tabs / "classified_full_stats.csv", comment="#")
    assert len(f) == 4 and list(f["zone"].astype(str)) == ["1", "2", "3", "all"] and out["n_classified"] == 1
    tot = f[f["zone"].astype(str) == "all"].iloc[0]
    assert f[f["zone"].astype(str).isin(["1", "2", "3"])]["n"].sum() == tot["n"] and tot["n"] > 0
    z1 = f[f["zone"].astype(str) == "1"].iloc[0]
    assert z1["n"] == tot["n"]                                                  # discovery data holds zone 1 only
    for k in ("mean_r", "t_weekly", "pf_r", "reward_risk_r", "acct_max_drawdown", "acct_annual_return", "stress_mean_r", "gate_T8", "boot_ci95_mean_r_lo", "diff_to_bench_mean_r",
              "cost_financing_r_mean", "longest_under_water_days", "sharpe_annualised"):
        assert k in f.columns, k
    assert bool(tot["financing_in_net_r"]) is True
    y = pd.read_csv(tabs / "classified_by_year.csv", comment="#")
    assert y[y["zone"].astype(str) == "all"]["sum_net_r"].sum() == pytest.approx(tot["total_net_r"], rel=1e-5)   # the tables hold 6 significant digits


def test_fixed_run_id_mode_writes_the_named_folder_once(tmp_path):
    p, sha = write_list(tmp_path, [fixture_unit("EURUSD", "D1")])
    out = RL.run_level(p, sha, tmp_path / "runs", run_id="X-0001", n_sets=5, log=lambda *_: None)
    assert out["run_id"] == "X-0001" and (tmp_path / "runs" / "X-0001" / "run.json").exists()
    assert [p.parent for p in tmp_path.glob("**/registry*")] == [tmp_path]       # the rows go beside the (temporary) runs root, never into the real reports folder
    assert_real_registry_files_belong_to_real_runs()
    with pytest.raises(FileExistsError):
        RL.run_level(p, sha, tmp_path / "runs", run_id="X-0001", n_sets=5, log=lambda *_: None)
