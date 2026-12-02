# -*- coding: utf-8 -*-
"""TEST FIXTURE ONLY. Builds a small SYNTHETIC export in exactly the uploaded layout:

    <repo>/<export_name>/small|bulk|local, manifest_sha256.tsv

Everything here is invented numbers for testing the pipeline. It is generated at test time under a
temporary directory, is never written under mt5_bot/ and must never be reported as a result.
The uploaded layout is made the way mac/2_collect_for_upload.command makes it: a source tree
(1_send_now_small, 2_send_bulk, 3_keep_local, 4_SEALED_do_not_send) is staged into the repository
(small copied, bulk gzipped), and manifest_sha256.tsv lists the RAW files of all four folders.
"""
import gzip
import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5 / "export"))
import barsbin  # noqa: E402

SEALED = 1764547200
VAL = 1669852800
EXPORT_NAME = "mt5bot_export_quicktest"
DAY = 86400
SEC = {"M1": 60, "M5": 300, "M15": 900, "H1": 3600, "D1": 86400}


def ts(y, m, d=1):
    return int(np.datetime64("%04d-%02d-%02d" % (y, m, d), "s").astype(np.int64))


INV_HEADER = ("symbol\tfile_name\ttier\ttf\tstatus\tn_total\tn_presealed\tn_sealed\tfirst_time\tfirst_time_text\t"
              "last_presealed_time\tlast_presealed_time_text\tbars_per_year\tlargest_gap_s\tserver_first_date_m1\t"
              "load_code\tload_seconds\tn_blocks\tn_float_blocks\tdest_folder\terror")
SPREAD_M1_HEADER = "symbol\tyear\thour\tn_bars\tspread_min\tspread_median\tspread_mean\tspread_p90\tspread_max"
SPREAD_TICK_HEADER = ("symbol\tweekday\thour\tn_ticks\tn_days\tspread_min\tp25\tmedian\tp75\tp90\tp99\tmax\t"
                      "mean_tickweighted\tmean_timeweighted\tpoint\tdigits")
TICKDAY_HEADER = "symbol\tday\tn_ticks\tn_valid\tfirst_time_msc\tlast_time_msc"
TICKDEPTH_HEADER = "symbol\tfirst_tick_time_msc\tfirst_tick_text\terror"
SESSIONS_HEADER = "symbol\tkind\tday_of_week\tsession_index\tfrom_seconds\tto_seconds"
DEALS_HEADER = "time\tsymbol\ttype\tentry\tvolume\tcommission\tfee\tswap\tprice"
IP = ("SYMBOL_CUSTOM SYMBOL_SECTOR SYMBOL_INDUSTRY SYMBOL_SELECT SYMBOL_VISIBLE SYMBOL_DIGITS SYMBOL_SPREAD_FLOAT "
      "SYMBOL_SPREAD SYMBOL_TICKS_BOOKDEPTH SYMBOL_TRADE_CALC_MODE SYMBOL_TRADE_MODE SYMBOL_START_TIME "
      "SYMBOL_EXPIRATION_TIME SYMBOL_TRADE_STOPS_LEVEL SYMBOL_TRADE_FREEZE_LEVEL SYMBOL_TRADE_EXEMODE "
      "SYMBOL_SWAP_MODE SYMBOL_SWAP_ROLLOVER3DAYS SYMBOL_MARGIN_HEDGED_USE_LEG SYMBOL_EXPIRATION_MODE "
      "SYMBOL_FILLING_MODE SYMBOL_ORDER_MODE SYMBOL_ORDER_GTC_MODE SYMBOL_CHART_MODE").split()
DP = ("SYMBOL_POINT SYMBOL_TRADE_TICK_SIZE SYMBOL_TRADE_CONTRACT_SIZE SYMBOL_VOLUME_MIN SYMBOL_VOLUME_MAX "
      "SYMBOL_VOLUME_STEP SYMBOL_VOLUME_LIMIT SYMBOL_SWAP_LONG SYMBOL_SWAP_SHORT SYMBOL_SWAP_SUNDAY "
      "SYMBOL_SWAP_MONDAY SYMBOL_SWAP_TUESDAY SYMBOL_SWAP_WEDNESDAY SYMBOL_SWAP_THURSDAY SYMBOL_SWAP_FRIDAY "
      "SYMBOL_SWAP_SATURDAY SYMBOL_MARGIN_INITIAL SYMBOL_MARGIN_MAINTENANCE SYMBOL_MARGIN_HEDGED "
      "SYMBOL_TRADE_LIQUIDITY_RATE SYMBOL_TRADE_FACE_VALUE SYMBOL_TRADE_ACCRUED_INTEREST").split()
SP = ("SYMBOL_PATH SYMBOL_DESCRIPTION SYMBOL_CURRENCY_BASE SYMBOL_CURRENCY_PROFIT SYMBOL_CURRENCY_MARGIN "
      "SYMBOL_BASIS SYMBOL_ISIN SYMBOL_EXCHANGE SYMBOL_CATEGORY SYMBOL_COUNTRY SYMBOL_SECTOR_NAME "
      "SYMBOL_INDUSTRY_NAME").split()

# name, tier, group, point, digits, base price in points, step vol (points), wick (points), start (y, m), calc mode,
# trade mode, trade sessions per weekday [(from, to)], timeframes with data, kind
SYMS = [
    dict(name="EURUSD", tier="core", group="Forex", point=1e-5, digits=5, base=110000, vol=6, wick=8,
         start=(2019, 1), calc=0, mode=4, sess=[(0, 86400)], tfs=["M15", "H1", "D1"]),
    dict(name="US500", tier="core", group="Indices", point=0.01, digits=2, base=300000, vol=40, wick=50,
         start=(2019, 1), calc=3, mode=4, sess=[(0, 86400)], tfs=["M15", "H1", "D1"]),
    dict(name="XAUUSD", tier="core", group="Metals", point=0.01, digits=2, base=190000, vol=30, wick=40,
         start=(2021, 3), calc=2, mode=4, sess=[(3600, 43200), (46800, 82800)], tfs=["M15", "H1", "D1"]),
    dict(name="FLATSYM", tier="core", group="Exotics", point=1e-5, digits=5, base=100000, vol=0, wick=0,
         start=(2019, 6), calc=0, mode=4, sess=[(0, 86400)], tfs=["M15", "H1", "D1"], flat={"M15": 30, "H1": 40, "D1": 100}),
    dict(name="BADSYM", tier="core", group="Forex", point=1e-4, digits=4, base=10000, vol=3, wick=4,
         start=(2022, 8), calc=0, mode=4, sess=[(0, 86400)], tfs=["M15", "D1"], failed_tfs=["H1"]),
    dict(name="AAPL.US", tier="bulk", group="Shares", point=0.01, digits=2, base=15000, vol=20, wick=25,
         start=(2019, 6), calc=32, mode=4, sess=[(52200, 75600)], tfs=["H1", "D1"]),
    dict(name="DISABLED.X", tier="core", group="Forex", point=1e-5, digits=5, base=100000, vol=1, wick=1,
         start=(2019, 1), calc=0, mode=0, sess=[], tfs=[]),
]


def make_bars(tf, spec, seed, post_scale=1.0, end=ts(2026, 1, 20)):
    """Synthetic bars (integer-point prices) for one unit, through `end`. post_scale multiplies the wick
    length of every bar at or after the validation start (absurd ranges for the leak test)."""
    start = ts(*spec["start"])
    t = np.arange(start, end, SEC[tf], dtype=np.int64)
    t = t[((t // DAY + 3) % 7) < 5]
    n = len(t)
    pt = spec["point"]
    if "flat" in spec:
        r = spec["flat"][tf]
        o = np.full(n, spec["base"], dtype=np.int64)
        c = o.copy()
        h = o + r // 2
        l = o - r // 2
    else:
        rng = np.random.default_rng(seed)
        step = rng.normal(0.0, spec["vol"], n)
        wh = np.abs(rng.normal(0.0, spec["wick"], n))
        wl = np.abs(rng.normal(0.0, spec["wick"], n))
        scale = np.where(t >= VAL, post_scale, 1.0)
        c = np.round(spec["base"] + np.cumsum(step)).astype(np.int64)
        o = np.concatenate([[c[0] - int(round(step[0]))], c[:-1]])
        h = np.maximum(o, c) + np.round(wh * scale).astype(np.int64) + 1
        l = np.minimum(o, c) - np.round(wl * scale).astype(np.int64) - 1
    d = spec["digits"]
    arr = {"time": t, "open": np.round(o * pt, d), "high": np.round(h * pt, d), "low": np.round(l * pt, d),
           "close": np.round(c * pt, d), "tick_volume": (np.arange(n) % 500 + 10).astype(np.int64),
           "spread": np.full(n, 7, dtype=np.int32), "real_volume": np.zeros(n, dtype=np.int64)}
    return arr


def wbars(path, arr, point, digits):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    barsbin.write_bars_bin(str(path), arr, point, digits)


def take(arr, m):
    return {k: v[m] for k, v in arr.items()}


def tsv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(header + "\n")
        for r in rows:
            f.write(("\t".join(str(x) for x in r) if not isinstance(r, str) else r) + "\n")


def iso(t):
    return str(np.datetime64(int(t), "s")).replace("T", " ")


def tick_row(sym, wd, h, med, ticks, ndays, point, digits):
    return [sym, wd, h, ticks, ndays, max(med - 2, 0), max(med - 1, 0), med, med + 1, med + 3, med + 8,
            med + 30, "%.6f" % (med + 0.5), "%.6f" % (med + 0.7), "%.10f" % point, digits]


def build_fixture(root, post_scale=1.0, export_name=EXPORT_NAME, seed=11):
    """Returns dict(repo, src, export, root_dir, units). `root` must be an empty directory."""
    root = Path(root)
    src = root / "src" / export_name
    repo = root / "repo"
    small, bulk, keep, sealed = (src / "1_send_now_small", src / "2_send_bulk", src / "3_keep_local",
                                 src / "4_SEALED_do_not_send")
    inv_rows, units = [], {}
    stale = ["EURUSD\tEURUSD\tcore\tH1\tfailed\t\t\t\t\t\t\t\t\t\t\tstalled\t61.0\t\t\t\tno bars copied (load: stalled)"]
    for si, spec in enumerate(SYMS):
        name = spec["name"]
        for k, tf in enumerate(spec["tfs"]):
            arr = make_bars(tf, spec, seed + 31 * si + k, post_scale)
            pre = arr["time"] < SEALED
            a_pre, a_sea = take(arr, pre), take(arr, ~pre)
            leaf = Path("bars") / tf / (name + ".bars")
            dest = "2_send_bulk"
            wbars(bulk / leaf, a_pre, spec["point"], spec["digits"])
            if len(a_sea["time"]):
                wbars(sealed / leaf, a_sea, spec["point"], spec["digits"])
            t = a_pre["time"]
            yrs = t.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int64) + 1970
            u, c = np.unique(yrs, return_counts=True)
            bpy = ";".join("%d:%d" % (a, b) for a, b in zip(u, c))
            nb = len(u) + (len(np.unique(a_sea["time"].astype("datetime64[s]").astype("datetime64[Y]"))) if len(a_sea["time"]) else 0)
            inv_rows.append([name, name, spec["tier"], tf, "done", len(arr["time"]), len(t), len(a_sea["time"]),
                             int(t[0]), iso(t[0]), int(t[-1]), iso(t[-1]), bpy, int(np.diff(t).max()),
                             int(t[0]), "loaded", "%.1f" % (3.0 + k), nb, 0, dest, ""])
            units[(name, tf)] = {"n_pre": len(t), "first": int(t[0]), "last": int(t[-1])}
        for tf in spec.get("failed_tfs", []):
            inv_rows.append([name, name, spec["tier"], tf, "failed", "", "", "", "", "", "", "", "", "",
                             int(ts(*spec["start"])), "stalled", "62.0", "", "", "", "no bars copied (load: stalled)"])
    # M1 / M5 for EURUSD, kept local (3_keep_local), one week only
    e = SYMS[0]
    for tf in ("M1", "M5"):
        t = np.arange(ts(2019, 1, 7), ts(2019, 1, 12), SEC[tf], dtype=np.int64)
        spec1 = dict(e, start=(2019, 1))
        arr = make_bars(tf, spec1, seed + 99, 1.0, end=ts(2019, 1, 12))
        arr = take(arr, arr["time"] >= ts(2019, 1, 7))
        wbars(keep / "bars" / tf / "EURUSD.bars", arr, e["point"], e["digits"])
        t = arr["time"]
        inv_rows.append(["EURUSD", "EURUSD", "core", tf, "done", len(t), len(t), 0, int(t[0]), iso(t[0]), int(t[-1]),
                         iso(t[-1]), "2019:%d" % len(t), int(np.diff(t).max()), int(t[0]), "loaded", "2.0", 1, 0,
                         "3_keep_local", ""])
    # sealed-only extras that must never be in the repository
    tsv(sealed / "specs_snapshot.tsv", "symbol\tSYMBOL_BID\tSYMBOL_ASK", [["EURUSD", "1.1", "1.10002"]])
    tsv(sealed / "calc_checks.tsv", "symbol\tvolume_min\task", [["EURUSD", "0.01", "1.1"]])
    # --- small files -------------------------------------------------------------------------
    # interrupted-run duplicate: a stale failed row for EURUSD H1 comes first, the done row later wins
    real = ["\t".join(str(x) for x in r) for r in inv_rows]
    ordered = []
    for r in real:
        if r.startswith("EURUSD\tEURUSD\tcore\tH1\tdone"):
            ordered.extend(stale)
        ordered.append(r)
    tsv(small / "inventory_bars.tsv", INV_HEADER, ordered)
    hdr = "name\ttier\ttop_group\tfile_name\t" + "\t".join(IP + DP + SP) + "\t" + "\t".join(
        ["margin_rate_initial_buy", "margin_rate_maintenance_buy", "margin_rate_initial_sell",
         "margin_rate_maintenance_sell"])
    rows = []
    for spec in SYMS:
        ip = {k: "0" for k in IP}
        ip.update(SYMBOL_DIGITS=spec["digits"], SYMBOL_TRADE_CALC_MODE=spec["calc"], SYMBOL_TRADE_MODE=spec["mode"],
                  SYMBOL_SWAP_MODE=1, SYMBOL_SWAP_ROLLOVER3DAYS=3, SYMBOL_TRADE_STOPS_LEVEL=0)
        dp = {k: "0.0000000000" for k in DP}
        dp.update(SYMBOL_POINT="%.10f" % spec["point"], SYMBOL_TRADE_TICK_SIZE="%.10f" % spec["point"],
                  SYMBOL_TRADE_CONTRACT_SIZE="100000.0000000000", SYMBOL_VOLUME_MIN="0.0100000000",
                  SYMBOL_VOLUME_STEP="0.0100000000", SYMBOL_VOLUME_MAX="100.0000000000",
                  SYMBOL_SWAP_LONG="-5.0000000000", SYMBOL_SWAP_SHORT="1.5000000000")
        sp = {k: "" for k in SP}
        sp.update(SYMBOL_PATH="%s\\%s" % (spec["group"], spec["name"]), SYMBOL_DESCRIPTION="Test fixture %s" % spec["name"],
                  SYMBOL_CURRENCY_BASE="EUR", SYMBOL_CURRENCY_PROFIT="USD", SYMBOL_CURRENCY_MARGIN="EUR")
        rows.append([spec["name"], spec["tier"], spec["group"], spec["name"]] + [ip[k] for k in IP] +
                    [dp[k] for k in DP] + [sp[k] for k in SP] + ["1.0", "1.0", "1.0", "1.0"])
    tsv(small / "symbols_static.tsv", hdr, rows)
    srows = []
    for spec in SYMS:
        for d in range(1, 6):
            for kind in ("quote", "trade"):
                for i, (a, b) in enumerate(spec["sess"]):
                    srows.append([spec["name"], kind, d, i, a, b])
    tsv(small / "sessions.tsv", SESSIONS_HEADER, srows)
    tsv(small / "account.tsv", "key\tvalue", [["ACCOUNT_SERVER", "Test-Server"], ["ACCOUNT_COMPANY", "Test Co"],
                                               ["ACCOUNT_CURRENCY", "USD"], ["ACCOUNT_LEVERAGE", "500"],
                                               ["ACCOUNT_TRADE_MODE", "0"], ["ACCOUNT_MARGIN_MODE", "2"],
                                               ["ACCOUNT_HEDGE_ALLOWED", "1"], ["ACCOUNT_CURRENCY_DIGITS", "2"]])
    tsv(small / "terminal.tsv", "key\tvalue", [
        ["TERMINAL_BUILD", "4500"], ["TERMINAL_MAXBARS", "2147483647"], ["TERMINAL_COMPANY", "Test"],
        ["TERMINAL_NAME", "MetaTrader 5"], ["script_version", "Mt5BotExport 1.0.1"], ["InpMode", "QUICK_TEST"],
        ["sealed_from_epoch", SEALED], ["sealed_from_text", "2025-12-01 00:00:00"], ["InpDoSpecs", "true"],
        ["InpDoCoreCosts", "true"], ["InpDoBulkCosts", "true"], ["InpDoTickDepth", "true"]])
    tsv(small / "server_time.tsv", "key\tvalue", [["TimeTradeServer", ts(2026, 12, 1)], ["TimeGMT", ts(2026, 12, 1) - 7200],
                                                   ["server_minus_gmt_seconds", 7200]])
    tsv(small / "deals_costs.tsv", DEALS_HEADER, [
        [ts(2024, 5, 6, ), "EURUSD", 0, 0, "0.10000000", "-0.35000000", "0.00000000", "0.00000000", "1.0800000000"],
        [ts(2024, 5, 7, ), "EURUSD", 1, 1, "0.10000000", "-0.35000000", "0.00000000", "-0.10000000", "1.0850000000"],
        [ts(2026, 3, 2), "EURUSD", 0, 0, "0.10000000", "-0.35000000", "0.00000000", "0.00000000", ""]])
    # spreads (points)
    trows = []
    trows.append(tick_row("EURUSD", 0, 0, 99, 5000, 40, 1e-5, 5))          # stale duplicate, later row wins
    for spec, med_of, hours in (
            ("EURUSD", lambda h: 12 if h in (22, 23, 0) else 6, range(24)),
            ("US500", lambda h: 10 if 14 <= h <= 21 else 20, range(1, 23)),
            ("XAUUSD", lambda h: 35, range(1, 23)),
            ("FLATSYM", lambda h: 6, range(24)),
            ("AAPL.US", lambda h: 4, range(14, 21))):
        s = next(x for x in SYMS if x["name"] == spec)
        nd, nt = (10, 900) if spec == "AAPL.US" else (40, 5000) if spec == "EURUSD" else (20, 400)
        for wd in range(5):
            for h in hours:
                n_t = 12 if (spec == "US500" and wd == 2 and h == 3) else nt
                trows.append(tick_row(spec, wd, h, med_of(h), n_t, nd, s["point"], s["digits"]))
    tsv(small / "spread_by_hour_ticks.tsv", SPREAD_TICK_HEADER, trows)
    drows = []
    for spec in ("EURUSD", "US500", "XAUUSD", "FLATSYM", "AAPL.US"):
        for i, day in enumerate(("2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29")):
            n = 0 if i >= 2 else 40000 + 1000 * i
            drows.append([spec, day, n, n, (1790000000000 + i) if n else "", (1790000009999 + i) if n else ""])
    drows.insert(0, ["EURUSD", "2026-11-26", 1, 1, 1, 2])       # stale duplicate, later row wins
    tsv(small / "ticks_by_day.tsv", TICKDAY_HEADER, drows)
    td = [["EURUSD", 1700000000123, "2023-11-14 22:13:20.123", ""], ["US500", 1700000000123, "2023-11-14 22:13:20.123", ""],
          ["XAUUSD", 1700000000123, "2023-11-14 22:13:20.123", ""], ["FLATSYM", 1700000000123, "2023-11-14 22:13:20.123", ""],
          ["BADSYM", "", "", "no ticks available"]]
    tsv(small / "tick_depth.tsv", TICKDEPTH_HEADER, td)
    mrows = []
    for yr in range(2019, 2026):
        for h in range(24):
            m = 7 if yr <= 2022 else 5
            mrows.append(["EURUSD", yr, h, 1000, m - 1, m, "%.6f" % (m + 0.2), m + 2, m + 20])
    tsv(small / "spread_by_year_hour_m1.tsv", SPREAD_M1_HEADER, mrows)
    (small / "summary.txt").write_text(
        "Mt5BotExport summary\nversion: Mt5BotExport 1.0.1\nmode: QUICK_TEST\nsealed from (server time): 2025-12-01 00:00:00\n"
        "stages run: specs core bars core costs bulk bars bulk costs tick depth \nsymbols on server: 7\n"
        "bar units done: %d\nbar units failed: 1\nelapsed seconds this run: 321\nwarnings:\n- none\n"
        "still missing (not done, bar stages):\n- nothing\n" % (len([r for r in inv_rows if r[4] == "done"])), encoding="utf-8")
    (small / "export_log.txt").write_text("log line 1\nlog line 2\n", encoding="utf-8")
    stage(src, repo, export_name)
    return {"repo": repo, "src": src, "export": export_name, "root": root, "units": units}


def stage(src, repo, export_name):
    """What 2_collect_for_upload.command does: small copied, bulk gzipped, manifest of the raw files."""
    dst = Path(repo) / export_name
    for f in sorted((src / "1_send_now_small").rglob("*")):
        if f.is_file():
            t = dst / "small" / f.relative_to(src / "1_send_now_small")
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
    for f in sorted((src / "2_send_bulk" / "bars").rglob("*.bars")):
        t = dst / "bulk" / "bars" / f.relative_to(src / "2_send_bulk" / "bars")
        t = t.with_name(t.name + ".gz")
        t.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "rb") as fi, open(t, "wb") as fo:
            with gzip.GzipFile(fileobj=fo, mode="wb", mtime=0, compresslevel=6) as g:
                g.write(fi.read())
    lines = ["path\tbytes\tsha256"]
    for top in ("1_send_now_small", "2_send_bulk", "3_keep_local", "4_SEALED_do_not_send"):
        for f in sorted((src / top).rglob("*")):
            if f.is_file():
                b = f.read_bytes()
                lines.append("%s\t%d\t%s" % (f.relative_to(src).as_posix(), len(b), hashlib.sha256(b).hexdigest()))
    (dst / "manifest_sha256.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def restage_manifest(src, repo, export_name):
    stage(src, repo, export_name)
