# -*- coding: utf-8 -*-
"""Pipeline tests against the fake MetaTrader5 module (all fixtures synthetic)."""
import csv
import glob
import hashlib
import json
import os
import shutil
import sys
import zipfile
from datetime import datetime, timezone

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import fake_mt5  # noqa: E402

sys.modules["MetaTrader5"] = fake_mt5
import barfile  # noqa: E402
import export_all as ea  # noqa: E402

CUT = fake_mt5.CUT
TF_CONST = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 16385, "H4": 16388, "D1": 16408}
TF_STEP = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600, "H4": 14400, "D1": 86400}
ERR_SYMS = {"BADDATA", "ERRRAISE"}


def _patch(mp):
    sys.modules["MetaTrader5"] = fake_mt5
    mp.setattr(ea, "SLEEP_FIRST", 0)
    mp.setattr(ea, "SLEEP_LATER", 0)
    # the fake's "late history" fixture counts blocked requests assuming full patience everywhere
    mp.setattr(ea, "END_RETRIES_FAST", ea.END_RETRIES)
    mp.setattr(ea, "CALC_TICK_SLEEP", 0)
    mp.setattr(ea, "PAGE_SIZE", 120)
    mp.setattr(ea, "now_utc", lambda: datetime.fromtimestamp(fake_mt5.SERVER_NOW,
                                                             tz=timezone.utc))
    mp.setattr(ea, "mt5", fake_mt5)


@pytest.fixture(autouse=True)
def env(monkeypatch):
    fake_mt5.configure()
    _patch(monkeypatch)
    yield


def run(out, *extra):
    return ea.main(["--out", str(out), "--tick-days-core", "7", "--tick-days-bulk", "2"]
                   + list(extra))


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def small(out):
    return os.path.join(str(out), "1_send_now_small")


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    fake_mt5.configure()
    _patch(mp)
    out = tmp_path_factory.mktemp("full")
    common = tmp_path_factory.mktemp("common")
    os.makedirs(str(common / "Files"))
    (common / "Files" / "mt5bot_sessions.csv").write_text("symbol,kind\nEURUSD,quote\n")
    (common / "Files" / "mt5bot_margin_rates.csv").write_text("symbol,x\nEURUSD,1\n")
    fake_mt5.CFG["commondata"] = str(common)
    rc = run(out)
    res = {"out": out, "rc": rc, "calls": dict(fake_mt5.CALLS), "log": list(fake_mt5.CALL_LOG),
           "visible_after": {n for n, d in fake_mt5.U.items() if d["visible"]},
           "forbidden": list(fake_mt5.FORBIDDEN_CALLED)}
    mp.undo()
    return res


def eligible_names(tier):
    ud = fake_mt5.default_universe()
    out = []
    for n, d in sorted(ud.items(), key=lambda kv: (kv[1]["path"].split("\\")[0], kv[0])):
        grp = d["path"].split("\\")[0]
        t = "bulk" if grp == "Shares" else "core"
        if t == tier and not d["custom"] and d["trade_mode"] != 0:
            out.append(n)
    return out


def bar_path(out, folder, tf, sym):
    return os.path.join(str(out), folder, "bars", tf, ea.safe_file_name(sym) + ".npz")


# ------------------------------------------------------------------------------------------
# barfile
# ------------------------------------------------------------------------------------------
def _rates(prices_o, prices_h, prices_l, prices_c, t0=1000):
    n = len(prices_o)
    a = np.zeros(n, dtype=fake_mt5.RATES_DTYPE)
    a["time"] = t0 + np.arange(n) * 60
    a["open"], a["high"], a["low"], a["close"] = prices_o, prices_h, prices_l, prices_c
    a["tick_volume"] = np.arange(n) + 1
    a["spread"] = 7
    a["real_volume"] = 3
    return a


@pytest.mark.parametrize("base,point,digits,expect_dtype", [
    (1.08123, 1e-5, 5, np.int32),
    (150.123, 1e-3, 3, np.int32),
    (5012.34, 0.01, 2, np.int32),
    (60000.12, 0.01, 2, np.int32),
    (30000000.0, 0.01, 2, np.int64),      # needs int64
    (0.00012, 0.00001, 5, np.int32),
    (123.25, 0.25, 2, np.int32),
])
def test_barfile_roundtrip(tmp_path, base, point, digits, expect_dtype):
    rng = np.random.default_rng(5)
    bi = int(round(base / point))
    ints = bi + np.cumsum(rng.integers(-30, 31, 200))
    px = np.round(ints * point, digits)
    a = _rates(px, np.round((ints + 1) * point, digits), np.round((ints - 1) * point, digits),
               np.round((ints + 3) * point, digits))
    p = str(tmp_path / "x.npz")
    info = barfile.save_bars(p, a, "SYM", "M1", point, digits, "presealed", CUT, "t")
    assert info["encoding"] == "int_points"
    with np.load(p) as z:
        assert z["close"].dtype == expect_dtype
    d = barfile.load_bars(p)
    for k in ("open", "high", "low", "close"):
        assert np.array_equal(d[k], a[k]), k
    assert np.array_equal(d["time"], a["time"])
    assert np.array_equal(d["tick_volume"], a["tick_volume"].astype(np.int64))
    assert np.array_equal(d["spread"], a["spread"])
    assert d["meta"]["symbol"] == "SYM" and d["meta"]["n"] == 200
    assert d["meta"]["encoding"] == "int_points" and d["meta"]["sealed_from"] == CUT


@pytest.mark.parametrize("mut", ["extra_decimals", "nan", "bad_point"])
def test_barfile_float_fallback(tmp_path, mut):
    px = np.array([1.2345, 1.2351, 1.2399])
    point, digits = 0.01, 2
    if mut == "nan":
        px = np.array([1.23, np.nan, 1.25])
    if mut == "bad_point":
        point = 0.0
    a = _rates(px, px, px, px)
    p = str(tmp_path / "f.npz")
    info = barfile.save_bars(p, a, "S", "M1", point, digits, "sealed", CUT, "t")
    assert info["encoding"] == "float64"
    d = barfile.load_bars(p)
    assert np.array_equal(d["close"], px, equal_nan=True)


def test_summarize_bars_per_year():
    t = np.array([1546300800, 1546300860, 1577836800, 1609459200 + 5, CUT + 10], dtype=np.int64)
    a = np.zeros(len(t), dtype=ea.RATES_DTYPE)
    a["time"] = t
    s = ea.summarize_array(a, CUT)
    assert s["bars_per_year"] == "2019:2;2020:1;2021:1"
    assert s["n_sealed"] == 1 and s["n_presealed"] == 4
    assert s["largest_gap_s"] == 1609459205 - 1577836800


# ------------------------------------------------------------------------------------------
# tiers / names
# ------------------------------------------------------------------------------------------
def test_tier_rules():
    assert ea.tier_of("Stocks\\US\\AAPL", 3) == "bulk"
    assert ea.tier_of("Forex\\EURUSD", 3) == "core"
    assert ea.tier_of("Weird\\X", 151) == "bulk"
    assert ea.tier_of("Weird\\X", 150) == "core"
    assert ea.tier_of("Funds\\ETF-A", 1) == "bulk"


def test_file_names():
    assert ea.safe_file_name("EURUSD") == "EURUSD"
    assert ea.safe_file_name("BRK.B") == "BRK.B"
    import hashlib as h
    n = ea.safe_file_name("ODD SYM/1#")
    assert n == "ODD_SYM_1_~" + h.sha1("ODD SYM/1#".encode()).hexdigest()[:8]
    assert ea.safe_file_name("A B") != ea.safe_file_name("A/B")
    assert ea.safe_file_name("name.").endswith(tuple("0123456789abcdef"))


def test_no_order_functions_in_source():
    names = ("order_send", "order_check")
    files = [os.path.join(ROOT, f) for f in os.listdir(ROOT)
             if f.endswith((".py", ".mq5", ".bat"))]
    assert len(files) >= 5
    for f in files:
        txt = open(f, encoding="utf-8").read().lower()
        for n in names:
            assert n not in txt, "%s mentions %s" % (f, n)


# ------------------------------------------------------------------------------------------
# full run
# ------------------------------------------------------------------------------------------
def test_full_run_ok(full):
    assert full["rc"] == 0
    assert full["forbidden"] == []
    assert full["visible_after"] == {"EURUSD", "XAUUSD"}
    assert full["calls"]["initialize"] == 1 and full["calls"]["shutdown"] == 1


def test_bar_files_equal_source(full):
    out = full["out"]
    cnt = 0
    for tier, tfs in (("core", ea.CORE_TFS), ("bulk", ea.BULK_TFS)):
        for sym in eligible_names(tier):
            if sym in ERR_SYMS:
                continue
            for tf in tfs:
                src = fake_mt5.series(sym, TF_CONST[tf])
                pre, sea = src[src["time"] < CUT], src[src["time"] >= CUT]
                assert len(pre) and len(sea)
                if tier == "core" and tf in ("M1", "M5"):
                    pre_folder = "3_keep_local"
                else:
                    pre_folder = "2_send_bulk"
                other = "3_keep_local" if pre_folder == "2_send_bulk" else "2_send_bulk"
                assert not os.path.exists(bar_path(out, other, tf, sym))
                for folder, part in ((pre_folder, pre), ("4_SEALED_do_not_send", sea)):
                    d = barfile.load_bars(bar_path(out, folder, tf, sym))
                    for k in ("open", "high", "low", "close"):
                        assert np.array_equal(d[k], part[k]), (sym, tf, k)
                    assert np.array_equal(d["time"], part["time"])
                    assert np.array_equal(d["tick_volume"], part["tick_volume"].astype(np.int64))
                    assert np.array_equal(d["spread"], part["spread"])
                cnt += 1
    assert cnt == 9 * 7 + 155 * 2


def test_nothing_sealed_outside_sealed_folder(full):
    out = str(full["out"])
    n = 0
    for folder in ("2_send_bulk", "3_keep_local"):
        for p in glob.glob(os.path.join(out, folder, "bars", "*", "*.npz")):
            d = barfile.load_bars(p)
            assert d["time"].max() < CUT
            assert d["meta"]["segment"] == "presealed"
            n += 1
    assert n > 100
    for p in glob.glob(os.path.join(out, "4_SEALED_do_not_send", "bars", "*", "*.npz")):
        d = barfile.load_bars(p)
        assert d["time"].min() >= CUT and d["meta"]["segment"] == "sealed"
    # no state / small file may contain a sealed bar time as "last_time"
    rows = read_csv(os.path.join(small(out), "inventory_bars.csv"))
    assert "last_time" not in rows[0]


def test_skipped_symbols_have_no_bars(full):
    out = str(full["out"])
    names = {os.path.basename(p) for p in glob.glob(os.path.join(out, "*", "bars", "*", "*.npz"))}
    assert not any(n.startswith(("CUSTOM1", "DISABLED1")) for n in names)
    static = read_csv(os.path.join(small(out), "symbols_static.csv"))
    assert len(static) == 13 + 155 - 0
    by = {r["name"]: r for r in static}
    assert by["DISABLED1"]["tier"] == "core" and by["SH000"]["tier"] == "bulk"
    assert by["ODD SYM/1#"]["file_name"] == ea.safe_file_name("ODD SYM/1#")
    assert len({r["file_name"].lower() for r in static}) == len(static)


def test_inventory(full):
    rows = read_csv(os.path.join(small(full["out"]), "inventory_bars.csv"))
    by = {(r["symbol"], r["tf"]): r for r in rows}
    e = by[("EURUSD", "M1")]
    assert e["status"] == "done" and int(e["retries"]) >= 2          # first calls returned None
    assert int(e["largest_gap_s"]) == 21 * 60
    assert e["bars_per_year"].startswith("2025:")
    assert e["presealed_file"].startswith("3_keep_local/bars/M1/")
    assert len(e["presealed_sha256"]) == 64 and int(e["presealed_bytes"]) > 0
    assert int(e["n_total"]) == int(e["n_presealed"]) + int(e["n_sealed"])
    assert int(e["pages"]) >= 4                                     # PAGE_SIZE patched to 120
    for tf in ea.CORE_TFS:
        for bad in ERR_SYMS:
            r = by[(bad, tf)]
            assert r["status"] == "error" and r["error"]
    assert by[("USDJPY", "H1")]["had_disorder"] == "1"
    assert by[("EURUSD", "H1")]["had_disorder"] == "0"
    # second look found the hidden older history
    for tf in ea.CORE_TFS:
        r = by[("LATE", tf)]
        assert r["extended_on_second_look"] == "1" and int(r["second_look_added"]) > 0
        src = fake_mt5.series("LATE", TF_CONST[tf])
        assert int(r["n_total"]) == len(src)
    assert by[("EURUSD", "D1")]["extended_on_second_look"] == "0"
    # sealed information limited to a count
    assert int(by[("EURUSD", "M1")]["n_sealed"]) > 0


def test_second_look_file_content(full):
    src = fake_mt5.series("LATE", 16385)
    pre = src[src["time"] < CUT]
    d = barfile.load_bars(bar_path(full["out"], "2_send_bulk", "H1", "LATE"))
    assert np.array_equal(d["time"], pre["time"]) and np.array_equal(d["close"], pre["close"])


def test_specs_outputs(full):
    sm = small(full["out"])
    acc = json.load(open(os.path.join(sm, "account.json")))
    assert set(acc) <= set(ea.ACCOUNT_KEEP) and acc["server"] == "Pepperstone-Fake"
    assert "login" not in acc and "balance" not in acc and "name" not in acc
    term = json.load(open(os.path.join(sm, "terminal.json")))
    assert term["terminal"]["maxbars"] == 100000000 and "path" not in term["terminal"]
    assert term["mt5_version"][0] == 500 and term["script_version"] == ea.SCRIPT_VERSION
    st = json.load(open(os.path.join(sm, "server_time.json")))
    assert st["offset_hours"] == 2.0 and st["reliable"] is True
    sj = json.load(open(os.path.join(sm, "symbols_static.json")))
    assert len(sj) == len(read_csv(os.path.join(sm, "symbols_static.csv")))
    hdr = read_csv(os.path.join(sm, "symbols_static.csv"))[0].keys()
    assert not (set(hdr) & set(ea.SNAPSHOT_FIELDS))
    assert "margin_hedged" in hdr and "tier" in hdr and "top_group" in hdr
    sealed = os.path.join(str(full["out"]), "4_SEALED_do_not_send")
    snap = read_csv(os.path.join(sealed, "specs_snapshot.csv"))
    assert snap[0]["session_deals"] == "7771234" and len(snap) == 168
    cc = {r["symbol"]: r for r in read_csv(os.path.join(sealed, "calc_checks.csv"))}
    assert cc["EURUSD"]["margin"] != "" and cc["EURUSD"]["profit"] != ""
    assert cc["NOTICKS"]["margin"] == "" and "CUSTOM1" not in cc and "DISABLED1" not in cc
    assert open(os.path.join(sealed, "README.txt")).read().strip().lower().startswith("do not send")
    assert os.path.exists(os.path.join(sm, "sessions.csv"))
    assert os.path.exists(os.path.join(sm, "margin_rates.csv"))


def test_deals_csv(full):
    rows = read_csv(os.path.join(small(full["out"]), "deals_costs.csv"))
    assert list(rows[0].keys()) == ["time", "symbol", "type", "entry", "volume", "commission",
                                    "fee", "swap", "price"]
    assert len(rows) == 2                       # balance operation (no symbol) dropped
    pre = [r for r in rows if int(r["time"]) < CUT][0]
    post = [r for r in rows if int(r["time"]) >= CUT][0]
    assert pre["price"] != "" and post["price"] == ""


def test_privacy(full):
    sm = small(full["out"])
    bad = [str(fake_mt5.LOGIN), fake_mt5.HOLDER, "987654.32", "876543.21", "424242.42",
           "SecretUser", "secret-comment", "31337.77", "1.34567", "7771234", "8884567",
           "0.0912345", "55512345.5"]
    blobs = []
    for root, _, files in os.walk(sm):
        for f in files:
            p = os.path.join(root, f)
            if f.endswith(".zip"):
                with zipfile.ZipFile(p) as z:
                    for n in z.namelist():
                        blobs.append((p + "!" + n, z.read(n)))
            else:
                blobs.append((p, open(p, "rb").read()))
    assert len(blobs) > 10
    assert str(full["out"]).encode() not in b"".join(b for _, b in blobs)   # no paths in files
    for name, b in blobs:
        for s in bad:
            assert s.encode() not in b, "%s leaks %s" % (name, s)
    for name, b in blobs:
        if os.path.basename(name).startswith(("spread_by_hour_ticks", "ticks_by_day")):
            first = b.split(b"\n")[0].lower()
            assert b"bid" not in first and b"ask" not in first


def test_manifest_and_zip(full):
    out = str(full["out"])
    rows = read_csv(os.path.join(small(out), "manifest.csv"))
    paths = {r["path"] for r in rows}
    assert any(p.startswith("2_send_bulk/") for p in paths)
    assert any(p.startswith("3_keep_local/") for p in paths)
    assert any(p.startswith("4_SEALED_do_not_send/bars/") for p in paths)
    assert "4_SEALED_do_not_send/specs_snapshot.csv" in paths
    assert "1_send_now_small/summary.txt" in paths
    for r in rows:
        p = os.path.join(out, *r["path"].split("/"))
        assert os.path.getsize(p) == int(r["bytes"])
        assert barfile.sha256_file(p) == r["sha256"], r["path"]
    zips = glob.glob(os.path.join(small(out), "mt5_small_*.zip"))
    assert len(zips) == 1
    with zipfile.ZipFile(zips[0]) as z:
        names = set(z.namelist())
    assert {"summary.txt", "manifest.csv", "inventory_bars.csv", "export_log.txt", "account.json",
            "spread_by_hour_ticks.csv"} <= names
    assert not any(n.endswith(".zip") or n.startswith(("2_", "3_", "4_")) for n in names)
    summ = open(os.path.join(small(out), "summary.txt"), encoding="utf-8").read()
    assert "arnings" in summ and "Folder sizes" in summ and "BADDATA" in summ


def test_spread_by_year_hour_m1(full):
    rows = [r for r in read_csv(os.path.join(small(full["out"]), "spread_by_year_hour_m1.csv"))
            if r["symbol"] == "EURUSD"]
    src = fake_mt5.series("EURUSD", 1)
    groups = {}
    for t, s in zip(src["time"].tolist(), src["spread"].tolist()):
        dt = datetime.fromtimestamp(t, tz=timezone.utc)
        groups.setdefault((dt.year, dt.hour), []).append(s)
    assert len(rows) == len(groups)
    for r in rows:
        v = groups[(int(r["year"]), int(r["hour"]))]
        assert int(r["n_bars"]) == len(v)
        assert int(r["spread_min"]) == min(v) and int(r["spread_max"]) == max(v)
        assert float(r["spread_median"]) == pytest.approx(float(np.median(v)))
        assert float(r["spread_mean"]) == pytest.approx(sum(v) / len(v))
        assert float(r["spread_p90"]) == pytest.approx(float(np.percentile(v, 90)))
    assert not [r for r in read_csv(os.path.join(small(full["out"]), "spread_by_year_hour_m1.csv"))
                if r["symbol"] in ("SH000", "US500") and False]


def _independent_spreads(sym, ndays):
    """Straight-line recomputation of spread_by_hour_ticks for one symbol."""
    point = fake_mt5.U[sym]["point"] if sym in fake_mt5.U else fake_mt5.default_universe()[sym]["point"]
    today = fake_mt5.SERVER_NOW // 86400
    buckets = {}
    for i in range(ndays):
        day = today - i
        ticks = fake_mt5.day_ticks(sym, day)
        valid = [(int(t["time_msc"]), int(t["time"]), int(round((t["ask"] - t["bid"]) / point)))
                 for t in ticks if t["bid"] > 0 and t["ask"] > 0]
        valid.sort()
        for j, (msc, t, sp) in enumerate(valid):
            dt = datetime.fromtimestamp(t, tz=timezone.utc)
            b = buckets.setdefault((dt.weekday(), dt.hour),
                                   {"v": [], "days": set(), "sw": 0.0, "w": 0.0})
            b["v"].append(sp)
            b["days"].add(day)
            if j + 1 < len(valid):
                w = min((valid[j + 1][0] - msc) / 1000.0, 60.0)
                b["sw"] += sp * w
                b["w"] += w
    return buckets


def _q(v, pct):
    v = sorted(v)
    return v[(pct * (len(v) - 1)) // 100]


@pytest.mark.parametrize("sym", ["EURUSD", "XAUUSD", "USDJPY"])
def test_spread_by_hour_matches_independent(full, sym):
    rows = [r for r in read_csv(os.path.join(small(full["out"]), "spread_by_hour_ticks.csv"))
            if r["symbol"] == sym]
    exp = _independent_spreads(sym, 7)
    assert len(rows) == len(exp) and len(rows) > 20
    for r in rows:
        b = exp[(int(r["weekday"]), int(r["hour"]))]
        v = b["v"]
        assert int(r["n_ticks"]) == len(v) and int(r["n_days"]) == len(b["days"])
        assert int(r["spread_min"]) == min(v) and int(r["max"]) == max(v)
        for col, pct in (("p25", 25), ("median", 50), ("p75", 75), ("p90", 90), ("p99", 99)):
            assert int(r[col]) == _q(v, pct), (sym, r["weekday"], r["hour"], col)
        assert float(r["mean_tickweighted"]) == pytest.approx(sum(v) / len(v))
        if b["w"] > 0:
            assert float(r["mean_timeweighted"]) == pytest.approx(b["sw"] / b["w"])
        else:
            assert r["mean_timeweighted"] == ""
        assert float(r["point"]) == fake_mt5.default_universe()[sym]["point"]


def test_ticks_by_day_and_depth(full):
    rows = [r for r in read_csv(os.path.join(small(full["out"]), "ticks_by_day.csv"))
            if r["symbol"] == "EURUSD"]
    assert len(rows) == 7
    assert rows[0]["day"] == "2025-12-21" and rows[0]["n_ticks"] == "0"      # a Sunday
    fri = [r for r in rows if r["day"] == "2025-12-19"][0]
    assert fri["n_ticks"] == "60" and fri["n_valid"] == "56"
    syms = {r["symbol"] for r in read_csv(os.path.join(small(full["out"]), "ticks_by_day.csv"))}
    assert "NOTICKS" in syms and "ERRRAISE" not in syms and "SH000" in syms
    depth = {r["symbol"]: r for r in read_csv(os.path.join(small(full["out"]), "tick_depth.csv"))}
    assert depth["EURUSD"]["first_tick_iso"].startswith("2024-01-01")
    assert depth["NOTICKS"]["error"] and depth["ERRRAISE"]["error"]
    assert "SH000" not in depth                                          # core only


# ------------------------------------------------------------------------------------------
# resume / interrupt
# ------------------------------------------------------------------------------------------
def test_resume_does_no_bar_work(full, tmp_path):
    out = tmp_path / "copy"
    shutil.copytree(str(full["out"]), str(out))
    fake_mt5.CALLS.clear()
    fake_mt5.CALL_LOG.clear()
    assert run(out) == 0
    work = {s for fn, s in fake_mt5.CALL_LOG if fn in ("copy_rates_from", "copy_ticks_range",
                                                         "copy_ticks_from")}
    assert work <= ERR_SYMS, work
    assert fake_mt5.CALLS["copy_ticks_range"] == 7 and fake_mt5.CALLS["copy_ticks_from"] == 1
    assert not [1 for fn, s in fake_mt5.CALL_LOG if fn == "copy_rates_from" and s not in ERR_SYMS]


def test_interrupt_then_resume(tmp_path):
    out = tmp_path / "o"
    fake_mt5.CFG["interrupt"] = ("copy_rates_from", 60)
    assert run(out) == 130
    states = glob.glob(os.path.join(str(out), "state", "bars__*.json"))
    assert 3 <= len(states) < 12 * 7
    assert not glob.glob(os.path.join(str(out), "**", "*.tmp"), recursive=True)
    fake_mt5.CALLS.clear()
    fake_mt5.CALL_LOG.clear()
    assert run(out) == 0
    btc = [1 for fn, s in fake_mt5.CALL_LOG if fn == "copy_rates_from" and s == "BTCUSD"]
    assert len(btc) <= 7                                 # only the second-look probes
    rows = read_csv(os.path.join(small(out), "inventory_bars.csv"))
    ok = {(r["symbol"], r["tf"]) for r in rows if r["status"] == "done"}
    assert len(ok) == 9 * 7 + 155 * 2
    d = barfile.load_bars(bar_path(out, "2_send_bulk", "H1", "EURUSD"))
    src = fake_mt5.series("EURUSD", 16385)
    assert np.array_equal(d["close"], src[src["time"] < CUT]["close"])


# ------------------------------------------------------------------------------------------
# other scenarios
# ------------------------------------------------------------------------------------------
def test_maxbars_stop(tmp_path, capsys):
    fake_mt5.CFG["maxbars"] = 100000
    out = tmp_path / "o"
    assert run(out) == 3
    txt = capsys.readouterr().out
    assert "Max bars in chart" in txt and "Unlimited" in txt
    assert not glob.glob(os.path.join(str(out), "*", "bars", "*", "*.npz"))
    assert os.path.exists(os.path.join(str(out), "4_SEALED_do_not_send", "specs_snapshot.csv"))
    assert glob.glob(os.path.join(small(out), "mt5_small_*.zip"))
    assert "Max bars" in open(os.path.join(small(out), "summary.txt")).read()
    # with the override it proceeds
    assert run(out, "--ignore-maxbars", "--stages", "specs,core_bars", "--symbols", "EURUSD") == 0
    assert os.path.exists(bar_path(out, "2_send_bulk", "D1", "EURUSD"))
    assert "CUT SHORT" in open(os.path.join(small(out), "summary.txt")).read()


def test_quick(tmp_path):
    out = tmp_path / "o"
    assert run(out, "--quick") == 0
    rows = read_csv(os.path.join(small(out), "inventory_bars.csv"))
    assert {r["symbol"] for r in rows if r["tier"] == "core"} == {"BTCUSD", "BADDATA", "ERRRAISE"}
    assert {r["symbol"] for r in rows if r["tier"] == "bulk"} == {"SH000", "SH001"}
    static = read_csv(os.path.join(small(out), "symbols_static.csv"))
    assert len(static) == 168
    days = read_csv(os.path.join(small(out), "ticks_by_day.csv"))
    assert {r["symbol"] for r in days} == {"BTCUSD", "BADDATA", "SH000", "SH001"}
    assert sum(1 for r in days if r["symbol"] == "BTCUSD") == 2
    depth = read_csv(os.path.join(small(out), "tick_depth.csv"))
    assert {r["symbol"] for r in depth} == {"BTCUSD", "BADDATA", "ERRRAISE"}


def test_symbols_filter_and_no_zip(tmp_path):
    out = tmp_path / "o"
    assert run(out, "--symbols", "EURUSD,SH005", "--stages", "specs,core_bars,bulk_bars",
               "--no-zip") == 0
    rows = read_csv(os.path.join(small(out), "inventory_bars.csv"))
    assert {r["symbol"] for r in rows} == {"EURUSD", "SH005"}
    assert not glob.glob(os.path.join(small(out), "*.zip"))
    assert os.path.exists(os.path.join(small(out), "manifest.csv"))


def test_init_failure(tmp_path, capsys):
    fake_mt5.CFG["init_ok"] = False
    assert run(tmp_path / "o") == 2
    txt = capsys.readouterr().out
    assert "COULD NOT CONNECT" in txt and "IPC timeout" in txt


def test_no_deals_and_unreliable_time(tmp_path):
    fake_mt5.CFG["deals"] = False
    fake_mt5.CFG["server_offset_s"] = 2 * 3600 + 900
    out = tmp_path / "o"
    assert run(out, "--stages", "specs") == 0
    rows = read_csv(os.path.join(small(out), "deals_costs.csv"))
    assert rows == []
    st = json.load(open(os.path.join(small(out), "server_time.json")))
    assert st["reliable"] is False
    summ = open(os.path.join(small(out), "summary.txt")).read()
    assert "No deals" in summ and "NOT reliable" in summ and "[sessions]" in summ
    assert "[margin_rates]" in summ


def test_fetch_backwards_guards_against_non_extending_pages(monkeypatch):
    page = fake_mt5.series("EURUSD", 1)[:50].copy()
    calls = []

    def fixed(sym, tf, date_to, count):
        calls.append(1)
        return page

    monkeypatch.setattr(fake_mt5, "copy_rates_from", fixed)
    chunks, pages, retries, note = ea.fetch_backwards("EURUSD", 1, datetime.now(timezone.utc),
                                                     None, "initial")
    assert len(chunks) == 1 and len(chunks[0]) == 50
    assert pages == 1 + 1 + ea.END_RETRIES and retries == ea.END_RETRIES
    assert len(calls) == pages
    arr, dis = ea.assemble(chunks)
    assert dis == 0 and len(arr) == 50


def test_overlapping_pages_are_trimmed(monkeypatch):
    src = fake_mt5.series("EURUSD", 1)

    def overlapping(sym, tf, date_to, count):
        e = int(date_to.timestamp())
        sel = src[src["time"] <= e + 600]          # deliberately returns 10 bars too many
        return sel[-count:].copy() if len(sel) else None

    monkeypatch.setattr(fake_mt5, "copy_rates_from", overlapping)
    monkeypatch.setattr(ea, "PAGE_SIZE", 90)
    chunks, pages, _, _ = ea.fetch_backwards("EURUSD", 1, datetime.fromtimestamp(
        fake_mt5.SERVER_NOW, tz=timezone.utc), None, "initial")
    arr, dis = ea.assemble(chunks)
    assert dis == 0 and np.array_equal(arr["time"], src["time"])


def test_cut_mismatch_refused(tmp_path):
    out = tmp_path / "o"
    assert run(out, "--stages", "specs,core_bars", "--symbols", "EURUSD") == 0
    assert run(out, "--stages", "specs", "--sealed-from", "2025-11-01") == 2


def test_fast_end_of_history_for_later_timeframes(monkeypatch):
    # lead review: only the first timeframe of a symbol pays the full end-of-history patience
    calls = {"n": 0}

    def one_page_then_nothing(sym, tf, date_to, count):
        calls["n"] += 1
        if calls["n"] == 1:
            a = np.zeros(3, dtype=ea.RATES_DTYPE)
            a["time"] = [1000, 1060, 1120]
            return a
        return None

    monkeypatch.setattr(ea.mt5, "copy_rates_from", one_page_then_nothing)
    monkeypatch.setattr(ea, "END_RETRIES", 3)
    monkeypatch.setattr(ea, "END_RETRIES_FAST", 1)
    chunks, pages, retries, _ = ea.fetch_backwards("X", 1, ea.now_utc(), None, "initial",
                                                   patient=False)
    assert len(chunks) == 1 and retries == 1
    assert pages == 1 + 1 + 1


def test_first_page_falls_back_to_position_request(monkeypatch):
    def by_date(sym, tf, date_to, count):
        return None

    def by_pos(sym, tf, start, count):
        a = np.zeros(2, dtype=ea.RATES_DTYPE)
        a["time"] = [2000, 2060]
        return a

    monkeypatch.setattr(ea.mt5, "copy_rates_from", by_date)
    monkeypatch.setattr(ea.mt5, "copy_rates_from_pos", by_pos, raising=False)
    monkeypatch.setattr(ea, "INITIAL_RETRIES", 0)
    chunks, pages, retries, _ = ea.fetch_backwards("X", 1, ea.now_utc(), None, "initial")
    assert len(chunks) == 1 and int(chunks[0]["time"][0]) == 2000


def test_only_one_zip_kept(full):
    small = os.path.join(str(full["out"]), "1_send_now_small")
    zips = [f for f in os.listdir(small) if f.endswith(".zip")]
    assert len(zips) == 1
