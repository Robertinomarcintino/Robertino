# -*- coding: utf-8 -*-
"""Tests of bench_replay.py. ALL numbers here are test fixtures (a synthetic H1 series and a synthetic bench output made
by a small independent simulator of the EA rule with a known spread, commission and swap). They are not market data."""
import datetime as dt
import json
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import bench_replay as br
from research.common import dataloader as dl

HERE = Path(__file__).resolve().parent
EA = HERE.parents[1] / "ea" / "bench_v1" / "Mt5BotBench.mq5"
EPOCH = dt.datetime(1970, 1, 1)
POINT = 1e-5
LOTS = 1.0
COMM_PER_LOT_SIDE = 3.5          # fixture value
SWAP_LONG, SWAP_SHORT = -7.08, 1.42
PY_MULT = {0: 1.0, 1: 1.0, 2: 3.0, 3: 1.0, 4: 1.0, 5: 0.0, 6: 0.0}   # python weekday (Mon=0) of the day that ends


# ---------------------------------------------------------------------------------------------
# fixture: synthetic H1 bars (Monday-Friday, 24 h, no weekends)
# ---------------------------------------------------------------------------------------------
def make_bars(start=dt.datetime(2017, 1, 2), end=dt.datetime(2018, 6, 30), seed=5):
    rng = np.random.default_rng(seed)
    times, d = [], start
    while d < end:
        if d.weekday() < 5:
            times.append(int((d - EPOCH).total_seconds()))
        d += dt.timedelta(hours=1)
    n = len(times)
    pts = 110000 + np.cumsum(rng.integers(-15, 16, size=n))
    o = np.round(pts * POINT, 5)
    spread = np.where(np.array(times) < 1483228800 + 365 * 86400, 50, 40)      # "placeholder" bar spreads
    return pd.DataFrame({"time": np.array(times, dtype=np.int64), "open": o, "high": o + 8 * POINT,
                         "low": o - 8 * POINT, "close": o, "tick_volume": 10, "spread": spread, "real_volume": 0})


def spread_pts(t):
    return 8 + (t // 3600 % 3) * 2                  # known applied spread: 8, 10 or 12 points


def py_swap(entry_dt, exit_dt, side):
    """Independent swap: walk the calendar days between the deals."""
    total = 0.0
    day = dt.datetime(entry_dt.year, entry_dt.month, entry_dt.day) + dt.timedelta(days=1)
    while day <= exit_dt:
        total += PY_MULT[(day - dt.timedelta(days=1)).weekday()]
        day += dt.timedelta(days=1)
    return total * (SWAP_LONG if side == "buy" else SWAP_SHORT) * 1.0 * LOTS     # 1.0 USD per point per lot


def sim_ea(bars, lots=LOTS):
    """Independent simulator of the EA, producing the bench files. Returns (bars_rows, deals_rows, trades)."""
    bars_rows, deals_rows, trades = [], [], []
    ticket = 1000
    pos = None
    for t, o in zip(bars["time"].tolist(), bars["open"].tolist()):
        when = EPOCH + dt.timedelta(seconds=t)
        hours = int((when - EPOCH).total_seconds() // 3600)
        bid = o
        ask = round(o + spread_pts(t) * POINT, 5)
        msc = t * 1000 + 250
        wrote = False
        if pos is not None and when >= pos["entry_when"] + dt.timedelta(hours=30):
            sign = 1.0 if pos["side"] == "buy" else -1.0
            px = bid if pos["side"] == "buy" else ask
            ticket += 1
            prof = round(sign * (px - pos["price"]) * 100000 * lots, 2)
            sw = round(py_swap(pos["entry_when"], when, pos["side"]), 2)
            deals_rows.append([ticket, ticket, pos["id"], t, msc, "EURUSD", 1 if pos["side"] == "buy" else 0, 1, lots, px,
                               -round(COMM_PER_LOT_SIDE * lots, 2), 0.0, sw, prof, 20260303, 3, "bench close"])
            bars_rows.append([t, msc, bid, ask, spread_pts(t), "close", pos["id"], spread_pts(t)])
            trades.append({"entry_time": pos["entry_t"], "direction": pos["side"], "exit_time": t})
            pos = None
            wrote = True
        if pos is None and hours % 40 == 0:
            side = "buy" if (hours // 40) % 2 == 0 else "sell"
            px = ask if side == "buy" else bid
            ticket += 1
            deals_rows.append([ticket, ticket, ticket, t, msc, "EURUSD", 0 if side == "buy" else 1, 0, lots, px,
                               -round(COMM_PER_LOT_SIDE * lots, 2), 0.0, 0.0, 0.0, 20260303, 3, "bench open"])
            bars_rows.append([t, msc, bid, ask, spread_pts(t), "open_" + side, ticket, spread_pts(t)])
            pos = {"id": ticket, "side": side, "price": px, "entry_when": when, "entry_t": t}
            wrote = True
        if not wrote and pos is not None:
            bars_rows.append([t, msc, bid, ask, spread_pts(t), "none", pos["id"], spread_pts(t)])
    if pos is not None:
        trades.append({"entry_time": pos["entry_t"], "direction": pos["side"], "exit_time": None})
    return bars_rows, deals_rows, trades


BARS_HEAD = "bar_open_time\tfirst_tick_time_msc\tbid\task\tspread_points\taction\tposition_ticket\tsymbol_spread_prop"
DEALS_HEAD = ("ticket\torder\tposition_id\ttime\ttime_msc\tsymbol\ttype\tentry\tvolume\tprice\tcommission\tfee\tswap\t"
              "profit\tmagic\treason\tcomment")


def fmt(v):
    return ("%.8f" % v) if isinstance(v, float) else str(v)


def write_bench(folder, bars_rows, deals_rows, info):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "bars.tsv", "w", encoding="utf-8", newline="") as f:
        f.write(BARS_HEAD + "\n")
        for r in bars_rows:
            f.write("\t".join(fmt(x) for x in r) + "\n")
    with open(folder / "deals.tsv", "w", encoding="utf-8", newline="") as f:
        f.write(DEALS_HEAD + "\n")
        # the tester's initial balance deal: type 2, no symbol
        f.write("\t".join(["1", "1", "0", "1483228800", "1483228800000", "", "2", "0", "0.00000000", "0.00000000",
                           "0.00000000", "0.00000000", "0.00000000", "10000.00000000", "0", "0", ""]) + "\n")
        for r in deals_rows:
            f.write("\t".join(fmt(x) for x in r) + "\n")
    with open(folder / "run_info.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("key\tvalue\n")
        for k, v in info.items():
            f.write("%s\t%s\n" % (k, v))


def base_info(first_bar, last_bar, **over):
    info = {"script_version": "fixture", "symbol": "EURUSD", "period": "H1", "MQL_TESTER": 1, "account_currency": "USD",
            "point": POINT, "tick_size": POINT, "tick_value": 1.0, "tick_value_profit": 1.0, "tick_value_loss": 1.0,
            "contract_size": 100000.0, "swap_mode": 1, "swap_mode_text": "SYMBOL_SWAP_MODE_POINTS",
            "swap_long": SWAP_LONG, "swap_short": SWAP_SHORT, "swap_rollover3days": 3, "swap_sunday": 0.0,
            "swap_monday": 1.0, "swap_tuesday": 1.0, "swap_wednesday": 3.0, "swap_thursday": 1.0, "swap_friday": 1.0,
            "swap_saturday": 0.0, "currency_base": "EUR", "currency_profit": "USD", "lots_used": LOTS,
            "InpEntryEveryHours": 40, "InpHoldHours": 30, "first_bar_time": first_bar, "last_bar_time": last_bar}
    info.update(over)
    return info


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    root = tmp_path_factory.mktemp("bench")
    bars = make_bars()
    brows, drows, trades = sim_ea(bars)
    folder = root / "bench"
    write_bench(folder, brows, drows, base_info(int(bars["time"].iloc[0]), int(bars["time"].iloc[-1])))
    # export layout: <repo>/<export>/bulk/bars/H1/EURUSD.bars.gz
    repo = root / "repo"
    p = repo / "mt5bot_export" / "bulk" / "bars" / "H1"
    p.mkdir(parents=True)
    dl.barsbin.write_bars_bin(str(p / "EURUSD.bars.gz"), {k: bars[k].to_numpy() for k in bars.columns}, POINT, 5)
    (repo / "mt5bot_export" / "manifest_sha256.tsv").write_text("fixture\n", encoding="utf-8")
    return {"root": root, "bars": bars, "bench_rows": (brows, drows), "trades": trades, "folder": folder, "repo": repo}


def clone(world, tmp_path, bars_rows=None, deals_rows=None, info_over=None):
    folder = tmp_path / "b"
    b0, d0 = world["bench_rows"]
    bars = world["bars"]
    info = base_info(int(bars["time"].iloc[0]), int(bars["time"].iloc[-1]), **(info_over or {}))
    write_bench(folder, bars_rows if bars_rows is not None else [list(r) for r in b0],
                deals_rows if deals_rows is not None else [list(r) for r in d0], info)
    return folder


def run_compare(world, folder):
    bench = br.load_bench_run(folder)
    rep = br.replay(world["bars"], 40, 30, first_time=int(world["bars"]["time"].iloc[0]),
                    last_time=int(world["bars"]["time"].iloc[-1]))
    return br.compare(rep, bench, world["bars"], "EURUSD"), rep


# ---------------------------------------------------------------------------------------------
# replay
# ---------------------------------------------------------------------------------------------
def test_replay_equals_independent_simulator(world):
    rep = br.replay(world["bars"], 40, 30)
    exp = world["trades"]
    assert len(rep) == len(exp) > 100
    for r, e in zip(rep, exp):
        assert (r["entry_time"], r["direction"], r["exit_time"]) == (e["entry_time"], e["direction"], e["exit_time"])
    # weekend gaps push some exits later than 30 hours, and both directions occur
    assert {r["direction"] for r in rep} == {"buy", "sell"}
    assert max(r["hours_held"] for r in rep if r["exit_time"]) > 30
    assert all(r["hours_held"] >= 30 for r in rep if r["exit_time"])


def test_replay_rule_by_hand():
    # hour 0 is epoch hour 0; entry bars at h = 0 (buy), 40 (sell), 80 (buy)
    t = np.arange(0, 100) * 3600
    bars = pd.DataFrame({"time": t, "open": np.arange(100, dtype=float)})
    rep = br.replay(bars, 40, 30)
    assert [(r["entry_time"] // 3600, r["direction"], None if r["exit_time"] is None else r["exit_time"] // 3600)
         for r in rep] == \
        [(0, "buy", 30), (40, "sell", 70), (80, "buy", None)]
    # a missing entry bar skips the entry
    bars2 = bars[bars["time"] != 40 * 3600]
    assert [r["entry_time"] // 3600 for r in br.replay(bars2, 40, 30)] == [0, 80]
    with pytest.raises(ValueError):
        br.replay(pd.DataFrame({"time": [3600, 3600], "open": [1.0, 1.0]}))


# ---------------------------------------------------------------------------------------------
# comparison of a clean bench run
# ---------------------------------------------------------------------------------------------
def test_compare_clean(world, tmp_path):
    res, rep = run_compare(world, clone(world, tmp_path))
    assert res["a_actions"]["ok"], res["a_actions"]
    assert res["b_fills"]["ok"], res["b_fills"]["deal_mismatches"][:3]
    assert res["all_ok"]
    b = res["b_fills"]
    assert b["n_deals_match"] == b["n_deals_checked"] > 200
    assert b["bar_open"]["share"] == 1.0
    c = res["c_profit"]
    assert c["comparable"] and c["ok"] and c["n_within_tol_contract_size"] == c["n_closed_positions"] > 100
    d = res["d_commission"]
    assert d["charged"] == "both"
    assert d["entry_per_lot_account_ccy"]["mean"] == pytest.approx(-3.5)
    assert d["round_trip_cost_per_lot_account_ccy"] == pytest.approx(7.0)
    assert d["round_trip_cost_points"] == pytest.approx(7.0)         # 1 USD per point per lot
    assert d["per_lot_uniform_within_rounding"]
    e = res["e_swap"]
    assert e["recomputed"] and e["ok"] and e["n_within_tol"] == e["n_closed_positions"]
    assert e["n_triple_positions"] >= 5
    assert any(r["swap_deal"] != 0 for r in e["positions"])
    f = res["f_spread"]["rows"]
    assert [r["year"] for r in f] == [2017, 2018]
    assert all(r["min"] == 8 and r["max"] == 12 for r in f)
    assert f[0]["exported_bar_spread_median"] == 50 and f[1]["exported_bar_spread_median"] == 40


def test_swap_raw_mode_and_foreign_profit_currency(world, tmp_path):
    folder = clone(world, tmp_path, info_over={"swap_mode": 5, "swap_mode_text": "SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT",
                                               "currency_profit": "JPY"})
    res, _ = run_compare(world, folder)
    assert res["e_swap"]["recomputed"] is False and res["e_swap"]["ok"] is None
    assert any(r["swap_deal"] != 0 for r in res["e_swap"]["positions"])
    assert res["c_profit"]["comparable"] is False and "convert" in res["c_profit"]["note"]
    assert res["all_ok"]                                              # (a) and (b) do not depend on either


def test_swap_nights_helper():
    mults = [0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0]
    mon = int((dt.datetime(2017, 1, 2, 10) - EPOCH).total_seconds() * 1000)
    thu = int((dt.datetime(2017, 1, 5, 10) - EPOCH).total_seconds() * 1000)
    n, w, trip, edge = br.swap_nights(mon, thu, mults)
    assert (n, w, trip, edge) == (3, 5.0, True, False)               # Mon->Tue 1, Tue->Wed 1, Wed->Thu 3
    fri = int((dt.datetime(2017, 1, 6, 10) - EPOCH).total_seconds() * 1000)
    mon2 = int((dt.datetime(2017, 1, 9, 10) - EPOCH).total_seconds() * 1000)
    assert br.swap_nights(fri, mon2, mults)[:3] == (3, 1.0, False)   # Fri->Sat 1... Sat->Sun 0, Sun->Mon 0


# ---------------------------------------------------------------------------------------------
# planted defects
# ---------------------------------------------------------------------------------------------
def test_defect_deal_price_off_by_two_points(world, tmp_path):
    b0, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    d[10][9] = round(d[10][9] + 2 * POINT, 5)                         # price column
    res, _ = run_compare(world, clone(world, tmp_path, deals_rows=d))
    assert res["a_actions"]["ok"] and not res["b_fills"]["ok"] and not res["all_ok"]
    mm = res["b_fills"]["deal_mismatches"]
    assert len(mm) == 1 and mm[0]["diff_points"] == pytest.approx(2.0, abs=1e-6)
    # half a point is tolerated, 1 point is not
    d[10][9] = round(d0[10][9] + 0.4 * POINT, 6)
    res2, _ = run_compare(world, clone(world, tmp_path / "x", deals_rows=d))
    assert res2["b_fills"]["ok"]


def test_defect_bid_not_bar_open(world, tmp_path):
    b0, _ = world["bench_rows"]
    b = [list(r) for r in b0]
    b[3][2] = round(b[3][2] + 3 * POINT, 5)
    res, _ = run_compare(world, clone(world, tmp_path, bars_rows=b))
    assert not res["b_fills"]["ok"] and res["b_fills"]["bar_open"]["n_match"] == res["b_fills"]["bar_open"]["n_rows"] - 1


def test_defect_missing_action(world, tmp_path):
    b0, d0 = world["bench_rows"]
    idx = [i for i, r in enumerate(b0) if r[5] == "open_sell"][5]
    victim = b0[idx]
    b = [list(r) for i, r in enumerate(b0) if i != idx]
    d = [list(r) for r in d0 if r[0] != victim[6]]                   # its entry deal (ticket == position id)
    d = [r for r in d if r[2] != victim[6]]                           # and the matching exit deal
    res, _ = run_compare(world, clone(world, tmp_path, bars_rows=b, deals_rows=d))
    a = res["a_actions"]
    assert not a["ok"] and not res["all_ok"]
    assert (dl.epoch_text(victim[0]), "open_sell") in [tuple(x) for x in a["missing_in_bench"]]


def test_defect_wrong_bar_time_and_failed_order(world, tmp_path):
    b0, d0 = world["bench_rows"]
    b = [list(r) for r in b0]
    i = [k for k, r in enumerate(b) if r[5] == "close"][2]
    b[i][0] += 3600
    res, _ = run_compare(world, clone(world, tmp_path, bars_rows=b))
    assert not res["a_actions"]["ok"]
    b = [list(r) for r in b0]
    b.insert(7, [b[7][0], b[7][1], b[7][2], b[7][3], b[7][4], "open_failed", 0, b[7][4]])
    res, _ = run_compare(world, clone(world, tmp_path / "y", bars_rows=b))
    assert not res["a_actions"]["ok"] and res["a_actions"]["extra_in_bench"]


def test_defect_commission_changed(world, tmp_path):
    b0, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    for r in d:
        r[10] = round(r[10] * 5.0 / 3.5, 2)                           # every deal: 5.0 per lot per side
    res, _ = run_compare(world, clone(world, tmp_path, deals_rows=d))
    assert res["d_commission"]["round_trip_cost_per_lot_account_ccy"] == pytest.approx(10.0)
    assert res["d_commission"]["round_trip_cost_points"] == pytest.approx(10.0)
    assert res["all_ok"]                                              # commission is measured, not asserted
    d = [list(r) for r in d0]
    d[20][10] = -9.0                                                   # one deal differs
    res, _ = run_compare(world, clone(world, tmp_path / "z", deals_rows=d))
    assert res["d_commission"]["per_lot_uniform_within_rounding"] is False


def test_commission_exit_only(world, tmp_path):
    _, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    for r in d:
        if r[7] == 0:
            r[10] = 0.0
    res, _ = run_compare(world, clone(world, tmp_path, deals_rows=d))
    assert res["d_commission"]["charged"] == "exit only"
    assert res["d_commission"]["round_trip_cost_per_lot_account_ccy"] == pytest.approx(3.5)


def test_defect_swap_changed(world, tmp_path):
    _, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    k = [i for i, r in enumerate(d) if r[7] == 1 and r[12] != 0][0]
    d[k][12] = round(d[k][12] + 1.0, 2)
    res, _ = run_compare(world, clone(world, tmp_path, deals_rows=d))
    assert res["e_swap"]["ok"] is False
    assert res["e_swap"]["n_within_tol"] == res["e_swap"]["n_closed_positions"] - 1


def test_defect_profit_changed(world, tmp_path):
    _, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    k = [i for i, r in enumerate(d) if r[7] == 1][3]
    d[k][13] = round(d[k][13] + 0.5, 2)
    res, _ = run_compare(world, clone(world, tmp_path, deals_rows=d))
    assert res["c_profit"]["ok"] is False


def test_deal_in_2019_is_refused(world, tmp_path):
    _, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    d[-1][3] = 1546300800                                              # 2019-01-01 00:00:00 exactly
    d[-1][4] = 1546300800 * 1000
    folder = clone(world, tmp_path, deals_rows=d)
    with pytest.raises(br.BenchRefused, match="2019-01-01"):
        br.check_period(br.load_bench_run(folder))
    with pytest.raises(br.BenchRefused):
        run_compare(world, folder)
    rc = br.main(["--bench-folder", str(folder), "--repo", str(world["repo"]), "--export", "mt5bot_export",
                  "--symbol", "EURUSD", "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert not (tmp_path / "runs").exists() or not list((tmp_path / "runs").iterdir())
    # one second earlier is allowed
    d[-1][3] = 1546300799
    d[-1][4] = 1546300799 * 1000
    br.check_period(br.load_bench_run(clone(world, tmp_path / "ok", deals_rows=d)))


# ---------------------------------------------------------------------------------------------
# CLI and the commission file
# ---------------------------------------------------------------------------------------------
def test_cli_clean_run_and_commission_csv(world, tmp_path):
    runs = tmp_path / "runs"
    rc = br.main(["--bench-folder", str(world["folder"]), "--repo", str(world["repo"]), "--export", "mt5bot_export",
                  "--symbol", "EURUSD", "--runs-root", str(runs)])
    assert rc == 0
    rd = runs / "P2-0001"
    for name in ("bench_report.md", "bench_report.json", "commission_measured.csv", "run.json"):
        assert (rd / name).is_file(), name
    meta = json.loads((rd / "run.json").read_text())
    assert meta["status"] == "ok" and meta["data_hash"] and meta["export_name"] == "mt5bot_export"
    rep = json.loads((rd / "bench_report.json").read_text())
    assert rep["result"]["all_ok"] is True and rep["run_id"] == "P2-0001"
    md = (rd / "bench_report.md").read_text()
    assert "P2-0001" in md and "data " in md and dl.COST_MODEL in md
    c = pd.read_csv(rd / "commission_measured.csv")
    assert list(c.columns) == ["symbol", "round_trip_commission_account_ccy_per_lot", "round_trip_commission_points"]
    assert c["symbol"][0] == "EURUSD" and c["round_trip_commission_points"][0] == pytest.approx(7.0)
    # readable by the phase-1 cost map reader
    from research.p1_data_inventory import build_cost_map
    assert build_cost_map.read_commission(rd / "commission_measured.csv") == {"EURUSD": pytest.approx(7.0)}


def test_cli_mismatch_exit_code_1(world, tmp_path):
    _, d0 = world["bench_rows"]
    d = [list(r) for r in d0]
    d[10][9] = round(d[10][9] + 2 * POINT, 5)
    folder = clone(world, tmp_path, deals_rows=d)
    rc = br.main(["--bench-folder", str(folder), "--repo", str(world["repo"]), "--export", "mt5bot_export",
                  "--symbol", "EURUSD", "--runs-root", str(tmp_path / "runs")])
    assert rc == 1
    assert "FAIL" in (tmp_path / "runs" / "P2-0001" / "bench_report.md").read_text()


def test_open_position_at_end_and_confirmation_bars_not_loadable(world):
    rep = br.replay(world["bars"], 40, 30, last_time=int(world["bars"]["time"].iloc[500]))
    assert rep[-1]["exit_time"] is None or rep[-1]["exit_time"] <= int(world["bars"]["time"].iloc[500])
    bars = dl.load_bars(str(world["repo"]), "mt5bot_export", "H1", "EURUSD", period="discovery")
    assert bars["time"].max() < br.DISCOVERY_END


# ---------------------------------------------------------------------------------------------
# static checks of the MQL5 source (there is no compiler here)
# ---------------------------------------------------------------------------------------------
def _strip(src):
    out, i, n = [], 0, len(src)
    while i < n:
        two = src[i:i + 2]
        if two == "//":
            while i < n and src[i] != "\n":
                i += 1
        elif two == "/*":
            j = src.find("*/", i + 2)
            assert j >= 0
            i = j + 2
        elif src[i] in "\"'":
            q = src[i]
            j = i + 1
            while src[j] != q:
                if src[j] == "\\":
                    j += 1
                assert src[j] != "\n"
                j += 1
            out.append(q + q)
            i = j + 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def test_mq5_static():
    raw = EA.read_text(encoding="utf-8")
    src = _strip(raw)
    assert src.count("{") == src.count("}") and src.count("(") == src.count(")") and src.count("[") == src.count("]")
    assert "#include" not in src and not re.search(r"\b(class|template|struct)\b", src)
    assert len(re.findall(r"\bOrderSend\s*\(", src)) == 1                      # one sending point
    send = src.index("bool BenchSend")
    body = src[send:src.index("ulong FindBenchPosition")]
    assert body.index("MQL_TESTER") < body.index("OrderSend(")
    assert not re.search(r"\b(CTrade|OrderSendAsync|PositionClose|Trade\.mqh)\b", src)
    init = src[src.index("int OnInit()"):src.index("void OnTick()")]
    assert "MQL_TESTER" in init and "INIT_FAILED" in init and "PERIOD_H1" in init
    assert "This bench runs only in the Strategy Tester" in raw
    # every function call that is not a built-in or defined here would be a compile error: check user functions exist
    defined = set(re.findall(r"^(?:[A-Za-z_][\w:<>]*\s+)+([A-Za-z_]\w*)\s*\(", src, flags=re.M))
    for fn in ("FillingMode", "BenchSend", "FindBenchPosition", "BenchClose", "LogBar", "WriteDeals", "WriteRunInfo",
               "OnNewBar", "CountTick", "SpreadMedian", "TxtWrite", "TxtReplace", "TxtOpenRewrite", "Utf8Bytes", "KV",
               "KVD", "KVI", "Clean", "SafeName", "IsoText", "TwoD", "PeriodName", "OnInit", "OnTick", "OnTester",
               "OnDeinit"):
        assert fn in defined, fn
    # tabs written in header macros, files UTF-8 bytes in binary mode on the common folder
    assert "FILE_WRITE | FILE_BIN | FILE_COMMON" in raw and "CP_UTF8" in raw
    # no non-ASCII characters in the source (MetaEditor encoding safety)
    assert all(ord(ch) < 128 for ch in raw)


# ---------------------------------------------------------------------------------------------
# trade sessions ("Market closed" at bars that open outside the session) and the end-of-test close
# ---------------------------------------------------------------------------------------------
SESSIONS = [(d, 60, 86340) for d in range(1, 5)] + [(5, 60, 86100)]          # Mon-Thu, Fri (day 0 = Sunday)


def in_session(when):
    dow = (when.weekday() + 1) % 7
    sec = when.hour * 3600 + when.minute * 60 + when.second
    return any(d == dow and f <= sec < e for d, f, e in SESSIONS)


def sim_ea_sessions(bars, end_of_test=True, lots=LOTS):
    """Independent simulator with the session rule: failed orders are logged, an entry on a failed bar is skipped, a
    failed close is retried on the next bars. The last open position is closed by the 'tester' 3299 s after the last bar."""
    bars_rows, deals_rows, ticket, pos = [], [], 1000, None
    ts = bars["time"].tolist()
    for t, o in zip(ts, bars["open"].tolist()):
        when = EPOCH + dt.timedelta(seconds=t)
        hours = int((when - EPOCH).total_seconds() // 3600)
        ask = round(o + spread_pts(t) * POINT, 5)
        msc = t * 1000 + 250
        wrote = False
        failed_close = False
        if pos is not None and when >= pos["entry_when"] + dt.timedelta(hours=30):
            if in_session(when):
                px = o if pos["side"] == "buy" else ask
                sign = 1.0 if pos["side"] == "buy" else -1.0
                ticket += 1
                deals_rows.append([ticket, ticket, pos["id"], t, msc, "EURUSD", 1 if pos["side"] == "buy" else 0, 1, lots, px,
                                   -round(COMM_PER_LOT_SIDE * lots, 2), 0.0, round(py_swap(pos["entry_when"], when, pos["side"]), 2),
                                   round(sign * (px - pos["price"]) * 100000 * lots, 2), 20260303, 3, "bench close"])
                bars_rows.append([t, msc, o, ask, spread_pts(t), "close", pos["id"], spread_pts(t)])
                pos = None
            else:
                failed_close = True
                bars_rows.append([t, msc, o, ask, spread_pts(t), "close_failed", pos["id"], spread_pts(t)])
            wrote = True
        if pos is None and not failed_close and hours % 40 == 0:
            side = "buy" if (hours // 40) % 2 == 0 else "sell"
            if in_session(when):
                px = ask if side == "buy" else o
                ticket += 1
                deals_rows.append([ticket, ticket, ticket, t, msc, "EURUSD", 0 if side == "buy" else 1, 0, lots, px,
                                   -round(COMM_PER_LOT_SIDE * lots, 2), 0.0, 0.0, 0.0, 20260303, 3, "bench open"])
                bars_rows.append([t, msc, o, ask, spread_pts(t), "open_" + side, ticket, spread_pts(t)])
                pos = {"id": ticket, "side": side, "price": px, "entry_when": when}
            else:
                bars_rows.append([t, msc, o, ask, spread_pts(t), "open_failed", 0, spread_pts(t)])
            wrote = True
        if not wrote and pos is not None:
            bars_rows.append([t, msc, o, ask, spread_pts(t), "none", pos["id"], spread_pts(t)])
    if pos is not None and end_of_test:
        t = ts[-1] + 3299
        when = EPOCH + dt.timedelta(seconds=t)
        px = round(bars["open"].iloc[-1] + 0.0007, 5)                      # a price the bars cannot confirm
        sign = 1.0 if pos["side"] == "buy" else -1.0
        ticket += 1
        deals_rows.append([ticket, ticket, pos["id"], t, t * 1000, "EURUSD", 1 if pos["side"] == "buy" else 0, 1, lots, px,
                           -round(COMM_PER_LOT_SIDE * lots, 2), 0.0, round(py_swap(pos["entry_when"], when, pos["side"]), 2),
                           round(sign * (px - pos["price"]) * 100000 * lots, 2), 0, 0, "end of test"])
    return bars_rows, deals_rows


def ses_world(tmp_path, end_of_test=True, bars=None):
    bars = make_bars() if bars is None else bars
    # make the last bar fall while a position is open: cut the series at a bar inside a hold window
    brows, drows = sim_ea_sessions(bars, end_of_test)
    folder = tmp_path / "sb"
    info = base_info(int(bars["time"].iloc[0]), int(bars["time"].iloc[-1]),
                     last_error="OrderSend failed: sent=0 retcode=10018 lasterror=4756 comment=Market closed")
    write_bench(folder, brows, drows, info)
    return bars, brows, drows, folder


def ses_compare(bars, folder, sessions=SESSIONS):
    bench = br.load_bench_run(folder)
    ft, lt = int(bars["time"].iloc[0]), int(bars["time"].iloc[-1])
    rep, fails = br.replay(bars, 40, 30, first_time=ft, last_time=lt, sessions=sessions, return_failures=True)
    return br.compare(rep, bench, bars, "EURUSD", fails, sessions, "fixture sessions"), rep, fails


def cut_open_at_end(bars):
    """Bars truncated so that the final bar is inside a hold window (position open at the last bar)."""
    rep = br.replay(bars, 40, 30, sessions=SESSIONS)
    tr = rep[-5]
    n = int((bars["time"] <= tr["entry_time"] + 10 * 3600).sum())
    return bars.iloc[:n].reset_index(drop=True)


def test_session_open_helper():
    mon0 = int((dt.datetime(2017, 1, 2) - EPOCH).total_seconds())
    assert not br.session_open(SESSIONS, mon0)                       # 00:00 is before the 00:01 start
    assert br.session_open(SESSIONS, mon0 + 3600)
    assert br.session_open(SESSIONS, mon0, first_tick_offset_seconds=60)
    assert br.session_open(None, mon0)
    sat = int((dt.datetime(2017, 1, 7, 12) - EPOCH).total_seconds())
    assert not br.session_open(SESSIONS, sat)
    fri_late = int((dt.datetime(2017, 1, 6, 23, 59) - EPOCH).total_seconds())
    assert not br.session_open(SESSIONS, fri_late)                   # Friday ends at 86100 s


def test_replay_session_rule_by_hand():
    # bars every hour; epoch hour 96 is Monday 2:00?  Use datetimes instead: Monday 2017-01-02 00:00 is hour 408*... compute
    base = int((dt.datetime(2017, 1, 2) - EPOCH).total_seconds()) // 3600       # a Monday 00:00, hour index
    r = (-base) % 40
    first_entry_h = base + r                                                    # first h with h % 40 == 0 at/after Monday
    hours = np.arange(first_entry_h - 2, first_entry_h + 80)
    bars = pd.DataFrame({"time": hours * 3600, "open": np.arange(len(hours), dtype=float)})
    # no sessions: ordinary trade
    plain = br.replay(bars, 40, 30)
    assert plain[0]["entry_time"] // 3600 == first_entry_h and plain[0]["exit_time"] // 3600 == first_entry_h + 30
    # sessions: the entry bar is at 00:00 for some alignment; force it by a session that is closed in that hour only
    when = EPOCH + dt.timedelta(hours=first_entry_h)
    dow, sec = (when.weekday() + 1) % 7, when.hour * 3600
    closed_entry = [(d, 0, 86400) for d in range(7)]
    closed_entry = [x for x in closed_entry if x[0] != dow] + [(dow, sec + 3600, 86400)] + ([(dow, 0, sec)] if sec else [])
    tr, fl = br.replay(bars, 40, 30, sessions=closed_entry, return_failures=True)
    assert fl[0] == {"time": first_entry_h * 3600, "action": "open_failed"}     # entry skipped, not retried
    assert tr[0]["entry_time"] // 3600 == first_entry_h + 40                    # next entry slot
    # a closed exit bar delays the close to the next open bar and every failure is listed
    ex_h = first_entry_h + 30
    w2 = EPOCH + dt.timedelta(hours=ex_h)
    d2 = (w2.weekday() + 1) % 7
    ses = [x for x in [(d, 0, 86400) for d in range(7)] if x[0] != d2]
    s2 = w2.hour * 3600
    # closed for hours ex_h and ex_h+1 (inside the same weekday or not: only if both stay in that day)
    if w2.hour <= 21:
        ses += [(d2, 0, s2), (d2, s2 + 7200, 86400)]
        tr, fl = br.replay(bars, 40, 30, sessions=ses, return_failures=True)
        assert [f["action"] for f in fl if f["action"] == "close_failed"] == ["close_failed", "close_failed"]
        assert tr[0]["exit_time"] // 3600 == ex_h + 2


def test_sessions_fixture_matches_with_expected_failures(world, tmp_path):
    bars, brows, drows, folder = ses_world(tmp_path)
    assert sum(1 for r in brows if r[5] == "open_failed") > 10 and sum(1 for r in brows if r[5] == "close_failed") > 5
    res, rep, fails = ses_compare(bars, folder)
    a = res["a_actions"]
    assert a["ok"], (a["missing_in_bench"][:3], a["extra_in_bench"][:3], a["position_mismatches"][:2])
    assert a["n_expected_failed"] == len(fails) == sum(1 for r in brows if r[5].endswith("_failed"))
    assert res["b_fills"]["ok"] and res["all_ok"]
    g = res["g_broker_rules"]
    assert g["retcode"] == 10018 and g["retcode_comment"] == "Market closed"
    assert g["failed_bars_outside_session"] == len(fails) and g["failed_bars_inside_session"] == 0
    assert g["successful_actions_outside_session"] == 0
    # a skipped entry exists: an entry hour at 00:00 has no trade in the replay
    assert any(f["action"] == "open_failed" and f["time"] not in {t["entry_time"] for t in rep} for f in fails)
    # a delayed close exists
    assert any(r["hours_held"] > 30 for r in rep if r["exit_time"])


def test_without_sessions_the_replay_disagrees(world, tmp_path):
    bars, _, _, folder = ses_world(tmp_path)
    res, _, _ = ses_compare(bars, folder, sessions=None)
    assert not res["a_actions"]["ok"]
    assert any(x[1] == "open_failed" for x in res["a_actions"]["extra_in_bench"])


def test_missing_expected_failure_is_detected(world, tmp_path):
    bars, brows, drows, folder = ses_world(tmp_path)
    k = [i for i, r in enumerate(brows) if r[5] == "close_failed"][1]
    b = [r for i, r in enumerate(brows) if i != k]
    write_bench(folder, b, drows, base_info(int(bars["time"].iloc[0]), int(bars["time"].iloc[-1])))
    res, _, _ = ses_compare(bars, folder)
    assert not res["a_actions"]["ok"] and "close_failed" in [x[1] for x in res["a_actions"]["missing_in_bench"]]


def test_end_of_test_close(world, tmp_path):
    bars = cut_open_at_end(make_bars())
    bars, brows, drows, folder = ses_world(tmp_path, True, bars)
    assert drows[-1][-1] == "end of test"
    res, rep, _ = ses_compare(bars, folder)
    assert rep[-1]["exit_time"] is None
    a = res["a_actions"]
    assert a["ok"], a["position_mismatches"]
    assert len(a["closed_by_tester_at_end"]) == 1 and a["closed_by_tester_at_end"][0]["comment"] == "end of test"
    b = res["b_fills"]
    assert b["ok"] and len(b["excluded_end_of_test_closes"]) == 1                # bad price not counted as mismatch
    assert b["n_deals_match"] == b["n_deals_checked"]
    # without the closing deal the position is simply open: no exclusion, still fine
    bars2, brows2, drows2, folder2 = ses_world(tmp_path / "n", False, bars)
    res2, _, _ = ses_compare(bars2, folder2)
    assert res2["all_ok"] and not res2["a_actions"]["closed_by_tester_at_end"]
    # but a deal that is NOT at the end (a close row is missing in the middle) is still a mismatch
    k = [i for i, r in enumerate(brows) if r[5] == "close"][4]
    write_bench(folder, [r for i, r in enumerate(brows) if i != k], drows,
                base_info(int(bars["time"].iloc[0]), int(bars["time"].iloc[-1])))
    res3, _, _ = ses_compare(bars, folder)
    assert not res3["a_actions"]["ok"]


def test_load_sessions_and_present_spread(tmp_path):
    p = tmp_path / "sessions.tsv"
    p.write_text("symbol\tkind\tday_of_week\tsession_index\tfrom_seconds\tto_seconds\n"
                 "EURUSD\tquote\t1\t0\t0\t86400\nEURUSD\ttrade\t1\t0\t60\t86340\nEURUSD\ttrade\t5\t0\t60\t86100\n"
                 "GBPUSD\ttrade\t1\t0\t0\t3600\n", encoding="utf-8")
    ses, note = br.load_sessions(p, "EURUSD")
    assert ses == [(1, 60, 86340), (5, 60, 86100)] and "EURUSD" in note
    ses, note = br.load_sessions(p, "XXXUSD")
    assert ses is None and "always open" in note
    ses, note = br.load_sessions(tmp_path / "nope.tsv", "EURUSD")
    assert ses is None and "always open" in note
    q = tmp_path / "spread.tsv"
    q.write_text("symbol\tweekday\thour\tn_ticks\tn_days\tmedian\n" + "EURUSD\t1\t0\t5\t10\t60\nEURUSD\t1\t1\t5\t10\t1\n"
                 "EURUSD\t1\t2\t5\t30\t2\nGBPUSD\t1\t0\t5\t10\t99\n", encoding="utf-8")
    m = br.present_spread_median(q, "EURUSD")
    assert m["median_points"] == 2.0 and m["n_days_total"] == 50                  # weights 10, 30, 10: median bucket = 2
    assert br.present_spread_median(q, "ZZZ") is None


def test_cli_with_sessions_file(world, tmp_path):
    # export without sessions.tsv -> fallback "always open" is said in the report
    runs = tmp_path / "runs"
    rc = br.main(["--bench-folder", str(world["folder"]), "--repo", str(world["repo"]), "--export", "mt5bot_export",
                  "--symbol", "EURUSD", "--runs-root", str(runs)])
    assert rc == 0
    assert "always open" in (runs / "P2-0001" / "bench_report.md").read_text()
    assert "Broker rules observed" in (runs / "P2-0001" / "bench_report.md").read_text()
    # sessions file given explicitly, bench from the session simulator -> pass
    bars, brows, drows, folder = ses_world(tmp_path)
    sp = tmp_path / "ses.tsv"
    sp.write_text("symbol\tkind\tday_of_week\tsession_index\tfrom_seconds\tto_seconds\n" +
                  "".join("EURUSD\ttrade\t%d\t0\t%d\t%d\n" % x for x in SESSIONS), encoding="utf-8")
    rc = br.main(["--bench-folder", str(folder), "--repo", str(world["repo"]), "--export", "mt5bot_export",
                  "--symbol", "EURUSD", "--runs-root", str(runs), "--sessions", str(sp)])
    assert rc == 0
    md = (runs / "P2-0002" / "bench_report.md").read_text()
    assert "Market closed" in md and "trade sessions of EURUSD" in md


def test_replay_logged_offsets_and_diagnostic(world, tmp_path):
    """A 00:00 bar whose first tick arrived at 00:02 passes the session test; offsets are a diagnostic, not the verdict."""
    mon0 = int((dt.datetime(2017, 1, 2) - EPOCH).total_seconds())
    assert not br.session_open(SESSIONS, mon0, {})
    assert br.session_open(SESSIONS, mon0, {mon0: 120})
    assert not br.session_open(SESSIONS, mon0, {mon0 + 3600: 120})
    # bench made with first ticks that arrive late on some 00:00 bars: verdict (offset 0) fails, diagnostic passes
    bars = make_bars()
    ft, lt = int(bars["time"].iloc[0]), int(bars["time"].iloc[-1])
    tr0, f0 = br.replay(bars, 40, 30, sessions=SESSIONS, return_failures=True)
    first_open_fail = [f["time"] for f in f0 if f["action"] == "open_failed"][0]
    late = {first_open_fail: 120}
    tr1, f1 = br.replay(bars, 40, 30, sessions=SESSIONS, first_tick_offset_seconds=late, return_failures=True)
    assert len(tr1) > 0 and first_open_fail in {t["entry_time"] for t in tr1} and len(f1) == len(f0) - 1
