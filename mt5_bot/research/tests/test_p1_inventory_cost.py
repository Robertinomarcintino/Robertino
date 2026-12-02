import json
from pathlib import Path

import matplotlib.figure
import numpy as np
import pandas as pd
import pytest

import barsbin
import fixture_export as fx
from research.common import dataloader as dl
from research.common import runlog
from research.p1_data_inventory import build_cost_map as bc
from research.p1_data_inventory import build_inventory as bi
from research.p1_data_inventory import run_phase1 as rp

EXP = fx.EXPORT_NAME
MONTH = bi.MONTH_S


# ---------------------------------------------------------------- depth decision arithmetic
def test_dev_months():
    assert bi.dev_months(dl.VALIDATION_FROM - 36 * MONTH, dl.SEALED_FROM - 1) == pytest.approx(36.0)
    assert bi.dev_months(dl.VALIDATION_FROM, dl.SEALED_FROM - 1) == 0.0          # no development bar
    assert bi.dev_months(float("nan"), float("nan")) == 0.0
    # a unit that ends before development ends is measured to its own last bar
    assert bi.dev_months(1000000000, 1000000000 + 10 * MONTH) == pytest.approx(10.0)


def test_short_history_decision_hand_case():
    # 4 core instruments: 40, 40, 30, 10 months -> 2 of 4 fail: exactly half is NOT "more than half"
    d = bi.short_history_decision([40, 40, 30, 10], "H1")
    assert (d["n_core_attempted"], d["n_core_ge36m"], d["n_core_fail"]) == (4, 2, 2)
    assert d["fail_share"] == 0.5 and d["short_history_rule"] is False
    # 3 of 5 fail: rule applies
    d = bi.short_history_decision([40, 36, 35.99, 0, 12], "M15")
    assert d["n_core_ge36m"] == 2 and d["n_core_fail"] == 3 and d["short_history_rule"] is True
    assert "2023-12-01" in d["validation_period"] and "2023-11-30" in d["validation_period"]
    assert bi.short_history_decision([], "D1")["short_history_rule"] is False


def test_years_below_half_hand_case():
    n, med, weak = bi.years_below_half("2019:100;2020:1000;2021:1000;2022:1000;2023:400;2024:1000;2025:900")
    assert (n, med, weak) == (5, 1000.0, [2023])
    assert bi.years_below_half("2019:10;2020:20")[0] == 0
    assert bi.years_below_half("2020:100;2021:500;2022:1000;2023:1000;2024:10")[2] == []


def test_inventory_tables_on_fixture(repo, runs, tmp_path):
    run, res = bi.run_inventory(repo, EXP, runs_root=runs, study_dir=tmp_path / "study")
    for f in res["outputs"]:
        assert (run.dir / f).is_file() and (tmp_path / "study" / "tables" / f).is_file()
    sym = pd.read_csv(run.dir / "inventory_symbols.csv")
    assert len(sym) == 7
    e = sym[sym.symbol == "EURUSD"].iloc[0]
    exp_months = (dl.VALIDATION_FROM - fx.ts(2019, 1, 1)) / MONTH
    assert e["devmonths_D1"] == pytest.approx(round(exp_months, 1))
    assert e["first_H1"] == "2019-01-01"
    assert e["tick_days_covered"] == 2                       # two days with ticks, two weekend days with none
    x = sym[sym.symbol == "XAUUSD"].iloc[0]
    assert x["trade_hours_per_week"] == pytest.approx(5 * (11 + 10))   # (43200-3600)/3600 + (82800-46800)/3600
    assert e["trade_hours_per_week"] == pytest.approx(120)
    assert e["swap_3day"] == 3 and e["point"] == pytest.approx(1e-5)
    dsum = pd.read_csv(run.dir / "inventory_depth_summary.csv")
    d1 = dsum[(dsum.tier == "core") & (dsum.tf == "D1")].iloc[0]
    # D1 core months: EURUSD 47, US500 47, FLATSYM 42 (>= 36); XAUUSD ~21, BADSYM ~4 (< 36)
    assert (d1.n_core_attempted, d1.n_core_ge36m, d1.n_core_fail) == (5, 3, 2)
    assert d1.fail_share == pytest.approx(0.4) and bool(d1.short_history_rule) is False
    h1 = dsum[(dsum.tier == "core") & (dsum.tf == "H1")].iloc[0]
    assert h1.n_core_attempted == 5 and h1.n_core_fail == 2                 # failed BADSYM H1 counts as failing
    bulk = dsum[(dsum.tier == "bulk") & (dsum.tf == "D1")].iloc[0]
    assert bulk.n_ge36 == 1 and bulk.share_ge36 == 1.0
    q = pd.read_csv(run.dir / "inventory_quality.csv")
    assert len(q) == len(dl.list_units(repo, EXP))
    row = q[(q.symbol == "EURUSD") & (q.tf == "D1")].iloc[0]
    assert row.n_full_years == 5 and row.load_code == "loaded"
    failed = q[q.status == "failed"]
    assert list(failed.symbol) == ["BADSYM"]
    md = (run.dir / "inventory_digest.md").read_text()
    assert run.run_id in md and dl.data_hash(repo, EXP)[:16] in md and "cm-mt5-0.1" in md


# ---------------------------------------------------------------- resampling
def indep_resample(t, h, l, sec):
    """independent computation: dict accumulation bar by bar"""
    hi, lo = {}, {}
    for ti, hh, ll in zip(t.tolist(), h.tolist(), l.tolist()):
        b = ti - ti % sec
        hi[b] = max(hi.get(b, -1e300), hh)
        lo[b] = min(lo.get(b, 1e300), ll)
    return hi, lo


@pytest.mark.parametrize("src,dst,sec", [("M15", "M30", 1800), ("H1", "H4", 14400)])
def test_resample_matches_independent_computation(repo, src, dst, sec):
    df = dl.load_bars(repo, EXP, src, "EURUSD")
    r = bc.resample_bars(df, sec)
    hi, lo = indep_resample(df["time"].values, df["high"].values, df["low"].values, sec)
    assert len(r) == len(hi)
    assert (r["time"].values % sec == 0).all()
    for tt, hh, ll in zip(r["time"].values[::97].tolist(), r["high"].values[::97], r["low"].values[::97]):
        assert hh == hi[tt] and ll == lo[tt]
    # open = first, close = last of each bucket
    first = df.groupby(df["time"] - df["time"] % sec).first()
    assert (r["open"].values == first["open"].values).all()
    # sub-bar counts: an aligned full bucket holds sec/src_seconds bars
    assert r["tick_volume"].sum() == df["tick_volume"].sum()


# ---------------------------------------------------------------- cost map
def cmap(repo, runs, tmp_path, commission=None):
    run, res = bc.run_cost_map(repo, EXP, runs_root=runs, study_dir=tmp_path / "study", commission_path=commission)
    return run, res, pd.read_csv(run.dir / "cost_map.csv")


def test_cost_ratio_hand_case(repo, runs, tmp_path):
    run, res, cm = cmap(repo, runs, tmp_path)
    f = cm[cm.symbol == "FLATSYM"].set_index("tf")
    # FLATSYM: every tick bucket median 6 points; bar ranges are exactly 30 (M15, M30), 40 (H1, H4), 100 (D1)
    assert f.loc["M15", "median_spread_points"] == 6 and f.loc["M15", "median_range_points"] == 30
    assert f.loc["M15", "cost_ratio"] == pytest.approx(0.2) and f.loc["M15", "not_affordable"] == "yes"
    assert f.loc["M30", "median_range_points"] == 30 and f.loc["M30", "not_affordable"] == "yes"
    assert f.loc["H1", "cost_ratio"] == pytest.approx(0.15) and f.loc["H1", "not_affordable"] == "no"   # > 0.15 is strict
    assert f.loc["H4", "median_range_points"] == 40 and f.loc["H4", "not_affordable"] == "no"
    assert f.loc["D1", "cost_ratio"] == pytest.approx(0.06) and f.loc["D1", "not_affordable"] == "no"
    assert (f["ratio_basis"] == "spread_only").all() and f["commission_points"].isna().all()
    # symbol without tick statistics: no ratio, never silently "affordable"
    b = cm[(cm.symbol == "BADSYM") & (cm.tf == "M15")].iloc[0]
    assert b.not_affordable == "no_data" and np.isnan(b.cost_ratio)
    # EURUSD median spread: 105 buckets at 6, 15 at 12 -> 6; independent range from the raw file
    e = cm[(cm.symbol == "EURUSD") & (cm.tf == "H1")].iloc[0]
    raw = barsbin.load_bars_bin(str(repo / EXP / "bulk" / "bars" / "H1" / "EURUSD.bars.gz"))
    m = raw["time"] < dl.VALIDATION_FROM
    rng = np.median(np.round((raw["high"][m] - raw["low"][m]) / 1e-5, 6))
    assert e.median_range_points == pytest.approx(rng) and e.cost_ratio == pytest.approx(6 / rng)
    assert e.n_bars_dev == m.sum()


def test_spread_summary_values(repo, runs, tmp_path):
    run, res, cm = cmap(repo, runs, tmp_path)
    s = pd.read_csv(run.dir / "cost_spread_summary.csv").set_index("symbol")
    assert s.at["EURUSD", "spread_median"] == 6
    assert s.at["EURUSD", "worst_4h_median"] == pytest.approx((6 + 12 + 12 + 12) / 4)    # 21:00 + 4h across midnight
    assert s.at["EURUSD", "best_4h_median"] == 6
    assert s.at["EURUSD", "m1_spread_median_to_2022"] == 7 and s.at["EURUSD", "m1_spread_median_2023_on"] == 5
    assert s.at["US500", "n_buckets"] == 5 * 22
    # time-weighted mean: weights = n_days (40 everywhere for EURUSD): mean of (6.7 x 105, 12.7 x 15)/120
    assert s.at["EURUSD", "spread_mean_timeweighted"] == pytest.approx((105 * 6.7 + 15 * 12.7) / 120)
    hrs = pd.read_csv(run.dir / "cost_by_hour.csv")
    assert set(["weekday_name", "top_group", "median", "n_ticks"]).issubset(hrs.columns)
    assert len(hrs[(hrs.symbol == "EURUSD")]) == 120


def test_weighted_median_and_windows():
    assert bc.weighted_median([1, 2, 3], [1, 1, 1]) == 2
    assert bc.weighted_median([1, 2, 3], [1, 1, 5]) == 3
    assert np.isnan(bc.weighted_median([], []))


def test_commission_input(repo, runs, tmp_path):
    c = tmp_path / "commission.csv"
    c.write_text("symbol,round_trip_commission_points\nFLATSYM,1.0\n")
    run, res, cm = cmap(repo, runs, tmp_path, commission=c)
    f = cm[cm.symbol == "FLATSYM"].set_index("tf")
    assert f.loc["H1", "commission_points"] == 1.0 and f.loc["H1", "cost_ratio"] == pytest.approx(7 / 40)
    assert f.loc["H1", "not_affordable"] == "yes" and f.loc["H1", "ratio_basis"] == "spread+commission"
    e = cm[(cm.symbol == "EURUSD") & (cm.tf == "H1")].iloc[0]
    assert e.ratio_basis == "spread_only"
    assert not res["spread_only"]


def test_summary_says_spread_only_first(repo, runs, tmp_path):
    run, res, cm = cmap(repo, runs, tmp_path)
    md = (run.dir / "cost_map_summary.md").read_text()
    first = md.split("\n")[0]
    assert "SPREAD ONLY" in first and "I-002" in first
    assert "Exotics" in md and "affordable" in md
    assert dl.data_hash(repo, EXP)[:16] in md and run.run_id in md


def test_figures_created_with_footer(repo, runs, tmp_path, monkeypatch):
    seen = []
    orig = matplotlib.figure.Figure.text

    def spy(self, x, y, s, *a, **k):
        seen.append(s)
        return orig(self, x, y, s, *a, **k)

    monkeypatch.setattr(matplotlib.figure.Figure, "text", spy)
    run, res, cm = cmap(repo, runs, tmp_path)
    for f in ("fig_spread_heatmap.png", "fig_cost_ratio_h1.png"):
        p = run.dir / f
        assert p.is_file() and p.stat().st_size > 5000
        assert (tmp_path / "study" / "figures" / f).is_file()
    footers = [s for s in seen if s.startswith("run %s |" % run.run_id)]
    assert len(footers) == 2
    assert dl.data_hash(repo, EXP)[:16] in footers[0] and "cm-mt5-0.1" in footers[0] and "2019-01-01" in footers[0]
    assert "2022-11-30" in footers[0]


# ---------------------------------------------------------------- no price leakage from validation / sealed era
def test_price_outputs_do_not_depend_on_bars_after_development(fixture_a, fixture_big, tmp_path):
    # precondition: the two fixtures really differ after 2022-12-01, and only there
    pa = fixture_a["repo"] / EXP / "bulk" / "bars" / "H1" / "EURUSD.bars.gz"
    pb = fixture_big["repo"] / EXP / "bulk" / "bars" / "H1" / "EURUSD.bars.gz"
    a, b = barsbin.load_bars_bin(str(pa)), barsbin.load_bars_bin(str(pb))
    late = a["time"] >= dl.VALIDATION_FROM
    assert (a["time"] == b["time"]).all()
    assert (a["high"][~late] == b["high"][~late]).all()
    assert (b["high"][late] - b["low"][late]).max() > 100 * (a["high"][late] - a["low"][late]).max() / 2
    outs = {}
    for tag, fixture in (("a", fixture_a), ("b", fixture_big)):
        root = tmp_path / tag
        ri, resi = bi.run_inventory(fixture["repo"], EXP, runs_root=root / "runs")
        rc, resc = bc.run_cost_map(fixture["repo"], EXP, runs_root=root / "runs")
        outs[tag] = {f: ((ri if f.startswith("inventory") else rc).dir / f).read_bytes()
                     for f in ("inventory_symbols.csv", "inventory_depth_summary.csv", "inventory_quality.csv",
                               "cost_map.csv", "cost_by_hour.csv", "cost_spread_summary.csv",
                               "cost_m1_spread_by_year.csv")}
    for f in outs["a"]:
        assert outs["a"][f] == outs["b"][f], f


def test_dataloader_is_the_only_bar_reader():
    root = Path(__file__).resolve().parents[1]
    for p in list((root / "p1_data_inventory").glob("*.py")):
        txt = p.read_text()
        assert "barsbin" not in txt, p.name


# ---------------------------------------------------------------- run_phase1
def test_run_phase1_clean(repo, runs, tmp_path):
    study = tmp_path / "study"
    r = rp.run_phase1(repo, EXP, runs_root=runs, study_dir=study)
    assert not r["stopped"]
    assert (r["inventory_run"], r["cost_map_run"]) == ("P1-0002", "P1-0003")
    f = (study / "findings.md").read_text()
    assert dl.data_hash(repo, EXP) in f and "P1-0001" in f and "I-002" in f and "Short-history decision" in f
    assert "Quick test" in f
    assert "Open issues" in f
    assert "Phase 1 of" in r["paragraph"] and "spread only" in r["paragraph"]
    assert (study / "acceptance_report.md").is_file()
    ids = sorted(p.name for p in runs.iterdir())
    assert ids == ["P1-0001", "P1-0002", "P1-0003"]


def test_run_phase1_stops_on_fail_unless_force(repo, runs, tmp_path):
    (repo / EXP / "bulk" / "bars" / "H1" / "EURUSD.bars.gz").unlink()
    study = tmp_path / "study"
    r = rp.run_phase1(repo, EXP, runs_root=runs, study_dir=study)
    assert r["stopped"] and sorted(p.name for p in runs.iterdir()) == ["P1-0001"]
    assert "Stopped" in (study / "findings.md").read_text()
    assert rp.main(["--repo", str(repo), "--export", EXP, "--runs-root", str(runs), "--study-dir", str(study)]) == 1
    r = rp.run_phase1(repo, EXP, runs_root=runs, study_dir=study, force=True)
    assert not r["stopped"]
    assert "FAIL" in (study / "findings.md").read_text()
