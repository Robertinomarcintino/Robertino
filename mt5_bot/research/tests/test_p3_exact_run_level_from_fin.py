# -*- coding: utf-8 -*-
"""Two opt-in options of the exact-indicator runner: ``--from YYYY-MM-DD`` (``from_date``) and the extra per-trade column ``financing_r`` (with ``--include-financing``).
Fixtures only (hand-made random-walk charts and fixture indicators); smoke runs into temporary folders. With neither option the settings, the per-trade columns and the summary are as before."""
import dataclasses
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import run_level as RL  # noqa: E402
from research.p3_exact import stats as ST  # noqa: E402
from test_p3_exact_round2 import fixture_unit, hand_chart, write_list  # noqa: E402

BASE_COLS = ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]
FROM = "2020-01-01"
FROM_TS = RL.from_date_ts(FROM)


def _cut_arrays(ch, keep):
    return dataclasses.replace(ch, **{f.name: getattr(ch, f.name)[keep] for f in dataclasses.fields(ch) if isinstance(getattr(ch, f.name), np.ndarray)})


class Charts:
    """Picklable stand-in loader (workers > 1 spawn processes): hand-made charts, the same for the same (symbol, tf), with every per-candle array filled (also spread / test / slippage at the close)."""

    def __init__(self, cut_ts=None):
        self.cut_ts = cut_ts

    def __call__(self, symbol, tf, period):
        seed = {"EURUSD": 1, "GBPUSD": 2, "USDJPY": 3, "XAUUSD": 4}[symbol]
        ch = hand_chart(symbol, tf, {"H1": 4000, "D1": 3000}[tf], seed)
        n = len(ch.t)
        rng = np.random.default_rng(seed + 100)
        ch = dataclasses.replace(ch, sp_c=0.02 + rng.random(n) * 0.001, ok_c=rng.random(n) > 0.1, slip_c=0.01 + rng.random(n) * 0.001)
        if self.cut_ts is not None:
            ch = _cut_arrays(ch, ch.t >= self.cut_ts)
        return ch


class ShortGbp(Charts):
    """GBPUSD has only 100 candles (all before the test date)."""

    def __call__(self, symbol, tf, period):
        ch = super().__call__(symbol, tf, period)
        return _cut_arrays(ch, np.arange(len(ch.t)) < 100) if symbol == "GBPUSD" else ch


def units3():
    return [fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "D1", every=30, start=30, warmup=20), fixture_unit("USDJPY", "H1", every=25, start=30)]


def go(tmp, name, loader=None, units=None, **kw):
    units = units or units3()
    p, sha = write_list(tmp, units, name="list_%s.json" % name)
    out = RL.run_level(p, sha, tmp / name / "runs", unit_loader=loader or Charts(), n_sets=kw.pop("n_sets", 10), log=lambda *_: None, afford=lambda s, tf: True, smoke=True, **kw)
    return out, p, sha


def trades_of(out):
    return pd.read_csv(Path(out["run_dir"]) / "tables" / "trades_all_units.csv.gz", comment="#")


def raw_trades_body(out):
    """Decompressed per-trade file without its first (footer) line, which names the run."""
    return gzip.decompress((Path(out["run_dir"]) / "tables" / "trades_all_units.csv.gz").read_bytes()).split(b"\n", 1)[1]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- 1. default unchanged
def test_default_run_has_no_from_date_and_the_old_trade_columns(tmp_path):
    out, _, _ = go(tmp_path, "d")
    rd = Path(out["run_dir"])
    run = json.loads((rd / "run.json").read_text())
    assert "from_date" not in run["settings"] and "from_date" not in out and "from_date" not in run.get("notes", {})
    assert list(trades_of(out).columns) == BASE_COLS and len(trades_of(out)) > 0
    text = (rd / "summary.txt").read_text()
    assert "from date" not in text and "financing_r" not in text
    assert "trades_file_extra_column" not in run.get("notes", {})
    # with the financing switch and no new option the only difference is the one appended column
    outf, _, _ = go(tmp_path, "df", include_financing=True)
    assert list(trades_of(outf).columns) == BASE_COLS + ["financing_r"]
    assert "from_date" not in json.loads((Path(outf["run_dir"]) / "run.json").read_text())["settings"]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- 2. --from
def test_cut_chart_slices_every_per_candle_array_and_keeps_the_scalars():
    ch = Charts()("EURUSD", "H1", "discovery")
    n = len(ch.t)
    arrays = [f.name for f in dataclasses.fields(ch) if isinstance(getattr(ch, f.name), np.ndarray)]
    assert set(arrays) == {"t", "o", "h", "l", "c", "sp", "ok", "v", "slip", "sp_c", "ok_c", "slip_c"}      # every per-candle array of ChartData is exercised
    cut = RL.cut_chart(ch, FROM_TS)
    keep = ch.t >= FROM_TS
    assert 0 < keep.sum() < n and len(ch.t) == n                                                          # input untouched
    for nm in arrays:
        assert np.array_equal(getattr(cut, nm), getattr(ch, nm)[keep]), nm
    for nm in ("symbol", "tf", "comm", "track", "key"):
        assert getattr(cut, nm) == getattr(ch, nm)
    assert cut.t.min() >= FROM_TS and (ch.t[~keep] < FROM_TS).all()
    assert RL.cut_chart(ch, int(ch.t[0])).t.tolist() == ch.t.tolist()                                    # the open time equal to the date is kept


def test_from_date_equals_a_run_on_charts_cut_by_hand_and_no_signal_is_before_the_date(tmp_path):
    a, _, _ = go(tmp_path, "a", from_date=FROM, include_financing=True)
    b, _, _ = go(tmp_path, "b", loader=Charts(cut_ts=FROM_TS), include_financing=True)
    ta = trades_of(a)
    assert len(ta) > 0 and raw_trades_body(a) == raw_trades_body(b)                                          # same trades, same R, same financing
    assert (ta["t_signal"] >= FROM_TS).all() and (ta["t_entry"] >= FROM_TS).all()
    full, _, _ = go(tmp_path, "full", include_financing=True)
    assert len(trades_of(full)) > len(ta) and trades_of(full)["t_signal"].min() < FROM_TS                  # the date does cut something
    for stem in ("unit_summary", "unit_zone_rows", "luck_by_unit"):                                         # statistics and the random comparison are those of the cut chart
        x, y = RL.read_merged(Path(a["run_dir"]) / "tables", stem), RL.read_merged(Path(b["run_dir"]) / "tables", stem)
        assert x.equals(y), stem
    assert a["expected_by_luck_counted"] == b["expected_by_luck_counted"]


def test_from_date_is_recorded_in_settings_summary_and_run_json(tmp_path):
    out, _, _ = go(tmp_path, "rec", from_date=FROM)
    rd = Path(out["run_dir"])
    run = json.loads((rd / "run.json").read_text())
    assert run["settings"]["from_date"] == FROM and out["from_date"] == FROM and run["notes"]["from_date"] == FROM
    assert "from date %s" % FROM in (rd / "summary.txt").read_text()
    assert list(trades_of(out).columns) == BASE_COLS                                                       # no financing option: no extra column
    d, _, _ = go(tmp_path, "rec0")
    s0 = json.loads((Path(d["run_dir"]) / "run.json").read_text())["settings"]
    assert {k: v for k, v in run["settings"].items() if k != "from_date"} == s0


def test_from_date_applies_to_the_higher_bar_size_chart_too(tmp_path):
    seen = []

    class Spy(Charts):
        def __call__(self, symbol, tf, period):
            ch = super().__call__(symbol, tf, period)
            seen.append((symbol, tf, int(ch.t[0])))
            return ch

    ld = RL.cutting_loader(Spy(), FROM_TS)
    h1, d1 = ld("EURUSD", "H1", "discovery"), ld("EURUSD", "D1", "discovery")
    assert h1.t[0] >= FROM_TS and d1.t[0] >= FROM_TS and len(seen) == 2 and min(s[2] for s in seen) < FROM_TS     # the raw charts start earlier
    out, _, _ = go(tmp_path, "htf", units=[fixture_unit("EURUSD", "H1", htf="D1")], from_date=FROM)
    assert out["n_units_run"] + out["n_units_error"] == 1


def test_resume_with_another_from_date_is_refused_and_the_same_one_continues(tmp_path):
    p, sha = write_list(tmp_path, units3(), name="l.json")

    def kill(n):
        raise RuntimeError("kill")

    kw = dict(unit_loader=Charts(), n_sets=10, run_id="X-0001", afford=lambda s, tf: True, log=lambda *_: None)
    with pytest.raises(RuntimeError):
        RL.run_level(p, sha, tmp_path / "runs", after_group=kill, from_date=FROM, **kw)
    with pytest.raises(RL.ResumeRefused, match="settings differ"):
        RL.run_level(p, sha, tmp_path / "runs", from_date="2021-01-01", **kw)
    with pytest.raises(RL.ResumeRefused, match="settings differ"):
        RL.run_level(p, sha, tmp_path / "runs", **kw)                                                         # no date after a run with a date
    out = RL.run_level(p, sha, tmp_path / "runs", from_date=FROM, **kw)
    assert out["from_date"] == FROM and out["n_units_run"] == 3


@pytest.mark.parametrize("bad", ["2020-1-1", "20200101", "2020/01/01", "2020-13-01", "2020-02-30", "01-01-2020", "2020-01-01T00:00", " 2020-01-01", "", "yesterday"])
def test_a_bad_date_is_refused(tmp_path, bad):
    with pytest.raises(RL.FromDateRefused):
        RL.from_date_ts(bad)
    p, sha = write_list(tmp_path, units3(), name="l.json")
    with pytest.raises(RL.FromDateRefused):
        RL.run_level(p, sha, tmp_path / "runs", unit_loader=Charts(), n_sets=5, smoke=True, afford=lambda s, tf: True, log=lambda *_: None, from_date=bad)
    assert not (tmp_path / "runs").exists() or not list((tmp_path / "runs").iterdir())                      # nothing was started
    with pytest.raises(SystemExit):
        RL.main(["--units", str(p), "--sha256", sha, "--smoke", str(tmp_path / "s"), "--from", bad])


def test_from_date_to_epoch_is_midnight_utc():
    assert RL.from_date_ts("1970-01-02") == 86400 and RL.from_date_ts("2020-01-01") == 1577836800


def test_a_chart_left_empty_gives_an_error_row_not_a_crash(tmp_path):
    out, _, _ = go(tmp_path, "empty", from_date="2090-01-01")
    assert out["n_units_error"] == 3 and out["n_units_run"] == 0
    err = RL.read_merged(Path(out["run_dir"]) / "tables", "unit_errors")
    assert len(err) == 3 and err["error"].str.contains("NoCandlesAfterFrom").all() and err["error"].str.contains("no candle on or after 2090-01-01").all()
    # one chart left empty, the others fine: only its unit is an error row
    out2, _, _ = go(tmp_path, "empty2", loader=ShortGbp(), from_date=FROM)
    err2 = RL.read_merged(Path(out2["run_dir"]) / "tables", "unit_errors")
    assert len(err2) == 1 and "GBPUSD" in err2["unit_id"].iloc[0] and out2["n_units_run"] == 2


def test_rehearse_takes_the_from_date(tmp_path):
    p, sha = write_list(tmp_path, units3()[:1], name="l.json")
    full = RL.rehearse(p, sha, tmp_path / "r0", loader=Charts(), afford=lambda s, tf: True, log=lambda *_: None)
    cut = RL.rehearse(p, sha, tmp_path / "r1", loader=Charts(), afford=lambda s, tf: True, log=lambda *_: None, from_date=FROM)
    assert int(cut["frame"]["bars"].iloc[0]) < int(full["frame"]["bars"].iloc[0]) and cut["n_errors"] == 0
    with pytest.raises(RL.FromDateRefused):
        RL.rehearse(p, sha, tmp_path / "r2", loader=Charts(), afford=lambda s, tf: True, log=lambda *_: None, from_date="2020-1-1")


# ---------------------------------------------------------------------------------------------------------------------------------------------------- 3. financing_r
def test_financing_r_only_with_the_switch_and_equals_the_runners_financing(tmp_path):
    out, _, _ = go(tmp_path, "fin", include_financing=True)
    plain, _, _ = go(tmp_path, "nofin")
    tf_, tp = trades_of(out), trades_of(plain)
    assert list(tp.columns) == BASE_COLS and list(tf_.columns) == BASE_COLS + ["financing_r"]
    assert tf_[BASE_COLS].equals(tp[BASE_COLS])                                                              # the extra column changes nothing else
    n_finite = 0
    for u in units3():
        sub = tf_[tf_["unit_id"] == u.unit_id]
        if not len(sub):
            continue
        chart = Charts()(u.instrument, u.tf, "discovery")
        direct = RL._financing(chart, E.run_unit(u, chart, None).trades, u.tf)
        assert len(direct) == len(sub)
        got = sub["financing_r"].to_numpy(np.float64)
        assert np.array_equal(np.isnan(got), np.isnan(direct))
        np.testing.assert_allclose(got[np.isfinite(got)], direct[np.isfinite(direct)], rtol=1e-8, atol=1e-12)
        n_finite += int(np.isfinite(got).sum())
    assert n_finite > 0                                                                                       # not vacuous: some trades have a financing value


def test_net_r_recomputed_from_the_file_gives_the_reported_unit_statistics(tmp_path):
    out, _, _ = go(tmp_path, "net", include_financing=True)
    tr = trades_of(out)
    zr = RL.read_merged(Path(out["run_dir"]) / "tables", "unit_zone_rows")
    tr["net"] = tr["r_after_commission"] - tr["financing_r"].fillna(0.0)                                      # NaN counted as 0, as stats.net_r
    assert tr["financing_r"].notna().any()
    checked = 0
    for _, row in zr.iterrows():
        sub = tr[(tr["unit_id"] == row["unit_id"]) & (tr["zone"] == row["zone"])]
        assert len(sub) == row["n_trades"]
        if len(sub):
            assert sub["net"].mean() == pytest.approx(row["mean_r"], rel=1e-5, abs=1e-6)
            checked += 1
    assert checked >= 3
    for uid, sub in tr.groupby("unit_id"):                                                                    # and through the statistics' own function on the file's columns
        r = ST.net_r({"r": sub["r_after_commission"].to_numpy()}, sub["financing_r"].to_numpy(), True)
        assert np.allclose(r, sub["net"].to_numpy())


def test_classified_only_trade_file_and_empty_file_have_the_same_columns(tmp_path):
    out, _, _ = go(tmp_path, "cl", include_financing=True, classified_trades_only=True)
    f = Path(out["run_dir"]) / "tables" / "trades_classified_units.csv.gz"
    assert list(pd.read_csv(f, comment="#").columns) == BASE_COLS + ["financing_r"]
    out2, _, _ = go(tmp_path, "none", include_financing=True, from_date="2090-01-01")                         # no trades at all: the header still lists the extra column
    assert list(pd.read_csv(Path(out2["run_dir"]) / "tables" / "trades_all_units.csv.gz", comment="#").columns) == BASE_COLS + ["financing_r"]
    out3, _, _ = go(tmp_path, "none0", from_date="2090-01-01")
    assert list(pd.read_csv(Path(out3["run_dir"]) / "tables" / "trades_all_units.csv.gz", comment="#").columns) == BASE_COLS


# ---------------------------------------------------------------------------------------------------------------------------------------------------- 4. parts and workers
def test_part_files_and_merged_file_have_the_same_columns_and_rows(tmp_path):
    out, _, _ = go(tmp_path, "parts", include_financing=True, from_date=FROM)
    parts = sorted((Path(out["run_dir"]) / "parts").glob("*.trades.csv.gz"))
    assert len(parts) == 3
    merged = trades_of(out)
    rows = 0
    for f in parts:
        text = gzip.decompress(f.read_bytes()).decode()
        if not text.strip():
            continue
        head, _, body = text.partition("\n")
        assert head.split(",") == BASE_COLS + ["financing_r"]
        rows += len(body.splitlines())
    assert rows == len(merged) > 0


def test_two_workers_give_the_same_per_trade_file_as_one(tmp_path):
    res = {}
    for w in (1, 2):
        p, sha = write_list(tmp_path, units3(), name="l.json")
        res[w] = RL.run_level(p, sha, tmp_path / ("w%d" % w) / "runs", unit_loader=Charts(), n_sets=8, workers=w, smoke=True, include_financing=True, from_date=FROM, afford=lambda s, tf: True,
                              log=lambda *_: None)
    assert res[2]["workers"] == 2
    a, b = raw_trades_body(res[1]), raw_trades_body(res[2])
    assert a == b and len(a) > 100
    assert trades_of(res[2]).columns.tolist() == BASE_COLS + ["financing_r"]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- (C) --stress-trades
STRESS_FILE = "trades_stress_all_units.csv.gz"


def stress_of(out):
    return pd.read_csv(Path(out["run_dir"]) / "tables" / STRESS_FILE, comment="#")


def test_stress_trades_absent_without_the_option(tmp_path):
    out, _, _ = go(tmp_path, "nos", include_financing=True)
    rd = Path(out["run_dir"])
    assert not (rd / "tables" / STRESS_FILE).exists() and not list((rd / "parts").glob("*trades_stress*"))
    assert "stress_trades" not in json.loads((rd / "run.json").read_text())["settings"] and "stress per-trade" not in (rd / "summary.txt").read_text()


def test_stress_file_has_the_main_columns_covers_every_unit_and_is_recorded(tmp_path):
    for fin, cols in ((False, BASE_COLS), (True, BASE_COLS + ["financing_r"])):
        out, _, _ = go(tmp_path, "st%d" % fin, include_financing=fin, stress_trades=True)
        rd = Path(out["run_dir"])
        st, mn = stress_of(out), trades_of(out)
        assert list(st.columns) == cols and list(mn.columns) == cols and len(st) > 0
        assert set(st["unit_id"]) == set(mn["unit_id"])                                                     # every unit that trades, classified or not
        assert json.loads((rd / "run.json").read_text())["settings"]["stress_trades"] is True and "stress per-trade file" in (rd / "summary.txt").read_text()
        assert out["stress_trades_file_sha256"]
        assert trades_of(go(tmp_path, "m%d" % fin, include_financing=fin)[0]).equals(mn)                    # the main file is the same with and without the option
    # no trade at all: header only, same columns
    out, _, _ = go(tmp_path, "stnone", include_financing=True, stress_trades=True, from_date="2090-01-01")
    assert list(stress_of(out).columns) == BASE_COLS + ["financing_r"] and len(stress_of(out)) == 0


def test_stress_file_equals_what_the_classified_block_uses_and_nothing_is_simulated_twice(tmp_path, monkeypatch):
    seen, calls = {}, []
    real_full, real_run, real_cl = ST.full_stats, E.run_unit, ST.classify_zones

    def all_classified(*a, **k):
        d = real_cl(*a, **k)
        d["classified"] = True                                                                              # fixture random walks do not classify by themselves
        return d

    def spy_full(tr, mask, **k):
        if k.get("stress_trades") is not None and k.get("stress_mask") is not None:
            seen.setdefault(id(k["stress_trades"]), np.asarray(k["stress_trades"]["r"], np.float64).copy())
            seen["last"] = np.asarray(k["stress_trades"]["r"], np.float64).copy()
        return real_full(tr, mask, **k)

    def spy_run(unit, chart, htf=None, **k):
        if k.get("stress"):
            calls.append(unit.unit_id)
        return real_run(unit, chart, htf, **k)

    monkeypatch.setattr(ST, "classify_zones", all_classified)
    monkeypatch.setattr(ST, "full_stats", spy_full)
    monkeypatch.setattr(E, "run_unit", spy_run)
    out, _, _ = go(tmp_path, "cls", include_financing=True, stress_trades=True, units=units3()[:1])
    u = units3()[0]
    assert calls == [u.unit_id]                                                                             # one stress run for the unit, used for the statistics and the file
    st = stress_of(out)
    net = (st["r_after_commission"] - st["financing_r"].fillna(0.0)).to_numpy()
    used = seen["last"]
    assert len(used) == len(net) > 0
    np.testing.assert_allclose(net, used, rtol=1e-7, atol=1e-8)                                              # the file's net R is the stress R the classified block uses
    # the stress financing is x 1.5 on the paying side: direct recomputation
    chart = Charts()(u.instrument, u.tf, "discovery")
    s = real_run(u, chart, None, stress=True)
    sf = RL._financing(chart, s.trades, u.tf)
    adj = np.where(np.isfinite(sf), np.where(sf > 0, 1.5 * sf, sf), np.nan)
    got = st["financing_r"].to_numpy(np.float64)
    assert np.array_equal(np.isnan(got), np.isnan(adj)) and np.isfinite(adj).any()
    np.testing.assert_allclose(got[np.isfinite(got)], adj[np.isfinite(adj)], rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(st["r_after_commission"].to_numpy(), np.asarray(s.trades["r"], np.float64), rtol=1e-7, atol=1e-8)


def test_stress_trades_workers_two_equal_workers_one_and_resume_refuses_a_change(tmp_path):
    res = {}
    for w in (1, 2):
        p, sha = write_list(tmp_path, units3(), name="l.json")
        res[w] = RL.run_level(p, sha, tmp_path / ("w%d" % w) / "runs", unit_loader=Charts(), n_sets=8, workers=w, smoke=True, include_financing=True, stress_trades=True, afford=lambda s, tf: True,
                              log=lambda *_: None)
    body = lambda o: gzip.decompress((Path(o["run_dir"]) / "tables" / STRESS_FILE).read_bytes()).split(b"\n", 1)[1]
    assert body(res[1]) == body(res[2]) and len(body(res[1])) > 100
    p, sha = write_list(tmp_path, units3(), name="l.json")

    def kill(n):
        raise RuntimeError("kill")

    kw = dict(unit_loader=Charts(), n_sets=10, run_id="X-0001", afford=lambda s, tf: True, log=lambda *_: None)
    with pytest.raises(RuntimeError):
        RL.run_level(p, sha, tmp_path / "runs", after_group=kill, stress_trades=True, **kw)
    with pytest.raises(RL.ResumeRefused, match="settings differ"):
        RL.run_level(p, sha, tmp_path / "runs", **kw)
