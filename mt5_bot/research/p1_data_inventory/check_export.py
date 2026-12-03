#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase-1 acceptance check for an uploaded MT5 export (quick test or full export).

    python check_export.py --repo /home/user/robertino-mt5-data --export mt5bot_export_quicktest

Structural checks only: no price-derived number is printed. Exit code 0 = no FAIL (WARN allowed),
1 = at least one FAIL.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))        # mt5_bot/

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402

SPREAD_CAP = 5000
MIN_MAXBARS = 5000000
MAX_ITEMS = 10
TFS_CORE_BULK = ("M15", "H1", "D1")

INV_COLS = ("symbol file_name tier tf status n_total n_presealed n_sealed first_time first_time_text "
            "last_presealed_time last_presealed_time_text bars_per_year largest_gap_s "
            "server_first_date_m1 load_code load_seconds n_blocks n_float_blocks dest_folder error").split()
SPREAD_M1_COLS = "symbol year hour n_bars spread_min spread_median spread_mean spread_p90 spread_max".split()
SPREAD_TICK_COLS = ("symbol weekday hour n_ticks n_days spread_min p25 median p75 p90 p99 max "
                    "mean_tickweighted mean_timeweighted point digits").split()
TICKDAY_COLS = "symbol day n_ticks n_valid first_time_msc last_time_msc".split()
TICKDEPTH_COLS = "symbol first_tick_time_msc first_tick_text error".split()
SESSIONS_COLS = "symbol kind day_of_week session_index from_seconds to_seconds".split()
DEALS_COLS = "time symbol type entry volume commission fee swap price".split()
KV_COLS = ["key", "value"]

# file -> (expected header or None, key columns or None)
SMALL = {
    "account.tsv": KV_COLS, "terminal.tsv": KV_COLS, "server_time.tsv": KV_COLS,
    "symbols_static.tsv": None, "sessions.tsv": SESSIONS_COLS, "deals_costs.tsv": DEALS_COLS,
    "inventory_bars.tsv": INV_COLS, "spread_by_year_hour_m1.tsv": SPREAD_M1_COLS,
    "spread_by_hour_ticks.tsv": SPREAD_TICK_COLS, "ticks_by_day.tsv": TICKDAY_COLS,
    "tick_depth.tsv": TICKDEPTH_COLS,
}
TEXT_FILES = ("summary.txt", "export_log.txt")
STATIC_NEED = ["name", "tier", "top_group", "file_name", "SYMBOL_POINT", "SYMBOL_DIGITS", "SYMBOL_PATH",
               "SYMBOL_TRADE_CALC_MODE", "SYMBOL_TRADE_MODE", "SYMBOL_CUSTOM"]
SEALED_ONLY_FILES = ("specs_snapshot.tsv", "calc_checks.tsv")
FORBIDDEN_EXACT = {"bid", "ask", "last", "balance", "equity", "login", "name", "tick_value", "tickvalue"}
FORBIDDEN_SUB = ("symbol_bid", "symbol_ask", "symbol_last", "tick_value", "balance", "equity", "login")
PRIVACY_KEYS = ("ACCOUNT_LOGIN", "ACCOUNT_NAME", "ACCOUNT_BALANCE", "ACCOUNT_EQUITY", "ACCOUNT_PROFIT",
                "ACCOUNT_MARGIN_FREE")
MARGIN_MODE = {0: "RETAIL_NETTING", 1: "EXCHANGE", 2: "RETAIL_HEDGING"}
CALC_MODE = {0: "FOREX", 1: "FUTURES", 2: "CFD", 3: "CFD_INDEX", 4: "CFD_LEVERAGE", 5: "FOREX_NO_LEVERAGE",
             32: "EXCH_STOCKS", 33: "EXCH_FUTURES", 34: "EXCH_FUTURES_FORTS", 35: "EXCH_BONDS",
             36: "EXCH_STOCKS_MOEX", 37: "EXCH_BONDS_MOEX", 38: "SERV_COLLATERAL"}
EXPECTED_UNITS = {"core": ("M1", "M5", "M15", "H1", "D1"), "bulk": ("H1", "D1")}


# ---------------------------------------------------------------------------------------------
class Checks:
    def __init__(self):
        self.rows = []

    def add(self, section, name, status, detail="", count=None, items=None):
        assert status in ("PASS", "FAIL", "WARN", "INFO")
        self.rows.append({"section": section, "check": name, "status": status, "detail": detail,
                          "count": count, "items": [str(i) for i in (items or [])[:MAX_ITEMS]]})

    def n(self, status):
        return sum(1 for r in self.rows if r["status"] == status)


def sanitize_error(msg):
    """Decoder messages can quote prices; keep structure only."""
    return re.sub(r"\((open|high|low|close).*?\)", "", str(msg)).strip()


def head_of(path):
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.readline().rstrip("\r\n").split("\t")


def num(s, default=None):
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def forbidden_column(col, file_name):
    c = col.strip().lower()
    if c == "name" and file_name == "symbols_static.tsv":
        return False          # the symbol's own name column
    if c in FORBIDDEN_EXACT:
        return True
    return any(s in c for s in FORBIDDEN_SUB)


# ---------------------------------------------------------------------------------------------
# worker: one bars file, structure only (runs in a process pool)
# ---------------------------------------------------------------------------------------------
def unit_job(path):
    out = {"path": str(path)}
    try:
        size, sha = dl.file_digest(path)
        out.update(size=size, sha=sha)
    except Exception as e:  # corrupt gzip etc.
        out["digest_error"] = sanitize_error(e)
    try:
        s = dl.read_structure(path, enforce_seal=False)
        t = s["time"]
        pre = t[t < dl.SEALED_FROM]
        yrs = pre.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int64) + 1970
        u, c = np.unique(yrs, return_counts=True)
        out.update(n=int(len(t)), n_pre=int(len(pre)), n_sealed=int(len(t) - len(pre)),
                   first=int(t[0]), last_pre=int(pre[-1]) if len(pre) else None,
                   max_gap=int(np.diff(pre).max()) if len(pre) > 1 else 0,
                   bpy={int(a): int(b) for a, b in zip(u, c)},
                   blocks=s["meta"]["blocks"], float_blocks=int(sum(1 for e in s["meta"]["encodings"] if e == 2)))
    except Exception as e:
        out["decode_error"] = sanitize_error(e)
    return out


# ---------------------------------------------------------------------------------------------
def read_manifest(root):
    p = root / "manifest_sha256.tsv"
    if not p.is_file():
        return None, "manifest_sha256.tsv missing"
    try:
        m = dl.read_tsv(p)
        if list(m.columns) != ["path", "bytes", "sha256"]:
            return None, "unexpected manifest header %s" % list(m.columns)
        m["path"] = m["path"].str.replace("\\", "/", regex=False)
        return m, None
    except Exception as e:
        return None, "manifest unreadable: %s" % e


def bpy_parse(s):
    out = {}
    if not s:
        return out
    for part in s.split(";"):
        y, c = part.split(":")
        out[int(y)] = int(c)
    return out


def source_script_version():
    try:
        txt = (dl.MT5_ROOT / "export" / "Mt5BotExport.mq5").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'#define\s+SCRIPT_VERSION\s+"([^"]+)"', txt)
        return m.group(1) if m else None
    except OSError:
        return None


def dist(series):
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) == 0:
        return {}
    q = s.quantile([0, .25, .5, .75, .9, 1.0])
    return {"n": int(len(s)), "min": float(q[0]), "p25": float(q[.25]), "median": float(q[.5]),
            "p75": float(q[.75]), "p90": float(q[.9]), "max": float(q[1.0]), "sum": float(s.sum()),
            "mean": float(s.mean())}


# ---------------------------------------------------------------------------------------------
def run_checks(repo, export_name, workers=1):
    """Returns (checks, tables, info). Nothing is written here."""
    C = Checks()
    T = {}
    info = {"date_range": "n/a", "quick": export_name.endswith("quicktest")}
    root = dl.export_root(repo, export_name)
    small = root / "small"
    if not root.is_dir():
        C.add("files", "export folder", "FAIL", "%s does not exist" % root)
        return C, T, info
    C.add("files", "export folder", "PASS", str(root))

    manifest, merr = read_manifest(root)
    if manifest is None:
        C.add("files", "manifest_sha256.tsv", "FAIL", merr)
        mf = {}
    else:
        dup = manifest[manifest.duplicated("path", keep=False)]
        mf = {r.path: (r.bytes, r.sha256) for r in manifest.itertuples()}
        C.add("files", "manifest_sha256.tsv", "FAIL" if len(dup) else "PASS",
              "%d entries, %d duplicated paths" % (len(manifest), len(dup)), len(manifest),
              list(dup["path"]))
    info["data_hash"] = dl.data_hash(repo, export_name)

    # ---- required small files, parseable, exact headers -----------------------------------
    tdict = {}
    term = {}
    tpath = small / "terminal.tsv"
    if tpath.is_file():
        try:
            term = dict(zip(*[dl.read_tsv(tpath)[c] for c in KV_COLS]))
        except Exception:
            term = {}
    do_costs = str(term.get("InpDoCoreCosts", "true")).lower() == "true" or \
        str(term.get("InpDoBulkCosts", "true")).lower() == "true"
    do_depth = str(term.get("InpDoTickDepth", "true")).lower() == "true"
    optional = set()
    if not do_costs:
        optional |= {"spread_by_hour_ticks.tsv", "ticks_by_day.tsv"}
    if not do_depth:
        optional.add("tick_depth.tsv")
    missing, badhdr, partial = [], [], []
    for fn, cols in SMALL.items():
        p = small / fn
        if not p.is_file():
            if fn not in optional:
                missing.append(fn)
            continue
        try:
            df = dl.read_tsv(p, dl.KEYS.get(fn))
        except Exception as e:
            badhdr.append("%s unreadable: %s" % (fn, e))
            continue
        if cols is not None and list(df.columns) != cols:
            badhdr.append("%s header %s" % (fn, list(df.columns)[:6]))
            continue
        if cols is None and not all(c in df.columns for c in STATIC_NEED):
            badhdr.append("%s lacks %s" % (fn, [c for c in STATIC_NEED if c not in df.columns]))
            continue
        if df.attrs["n_bad"]:
            partial.append("%s: %d malformed row(s) dropped (lines %s)" % (fn, len(df.attrs["n_bad"]),
                                                                         df.attrs["n_bad"][:5]))
        tdict[fn] = df
    for fn in TEXT_FILES:
        if not (small / fn).is_file():
            missing.append(fn)
    C.add("files", "required small files present", "FAIL" if missing else "PASS",
          "%d missing" % len(missing), len(missing), missing)
    C.add("files", "small files parse with the exact MQL5 header", "FAIL" if badhdr else "PASS",
          "%d problem(s)" % len(badhdr), len(badhdr), badhdr)
    C.add("files", "malformed rows (interrupted appends)", "WARN" if partial else "PASS",
          "%d file(s) with dropped rows" % len(partial), len(partial), partial)
    dups = {fn: tdict[fn].attrs["n_dup_removed"] for fn in dl.KEYS if fn in tdict}
    C.add("files", "repeated keys (kept last row)", "INFO",
          ", ".join("%s: %d" % (k, v) for k, v in dups.items() if v) or "none", sum(dups.values()))

    # ---- summary.txt ----------------------------------------------------------------------
    summ = ""
    if (small / "summary.txt").is_file():
        summ = (small / "summary.txt").read_text(encoding="utf-8", errors="replace")
    info["summary_txt"] = summ
    if summ:
        stopped = "RUN WAS STOPPED EARLY" in summ
        warn_lines = []
        in_w = False
        miss_lines = []
        in_m = False
        for ln in summ.splitlines():
            if ln.startswith("warnings:"):
                in_w, in_m = True, False
            elif ln.startswith("still missing"):
                in_w, in_m = False, True
            elif ln.startswith("- "):
                if in_w and ln != "- none":
                    warn_lines.append(ln)
                if in_m and not ln.startswith("- nothing"):
                    miss_lines.append(ln)
        C.add("summary", "run completed (summary.txt)", "FAIL" if stopped else "PASS",
              "RUN WAS STOPPED EARLY" if stopped else "not stopped early")
        C.add("summary", "script warnings", "WARN" if warn_lines else "PASS", "%d" % len(warn_lines),
              len(warn_lines), warn_lines)
        C.add("summary", "units still missing", "WARN" if miss_lines else "PASS", "%d listed" % len(miss_lines),
              len(miss_lines), miss_lines)

    # ---- terminal / server time --------------------------------------------------------------
    if term:
        mb = num(term.get("TERMINAL_MAXBARS"))
        C.add("terminal", "terminal maxbars", "PASS" if (mb is not None and mb >= MIN_MAXBARS) else "FAIL",
              "TERMINAL_MAXBARS=%s (needs >= %d), build %s" % (term.get("TERMINAL_MAXBARS"), MIN_MAXBARS,
                                                              term.get("TERMINAL_BUILD")))
        sv = term.get("script_version", "")
        src = source_script_version()
        st = "PASS" if sv.startswith("Mt5BotExport") else "FAIL"
        if st == "PASS" and src and sv != src:
            st = "WARN"
        C.add("terminal", "script version", st, "export says %r, repository source says %r" % (sv, src))
        ep = num(term.get("sealed_from_epoch"))
        C.add("terminal", "sealed cut", "PASS" if ep == dl.SEALED_FROM else "FAIL",
              "sealed_from_epoch=%s (%s), required %d" % (term.get("sealed_from_epoch"),
                                                          term.get("sealed_from_text"), dl.SEALED_FROM))
        C.add("terminal", "mode", "INFO", "InpMode=%s" % term.get("InpMode"))
        if "QUICK" in str(term.get("InpMode", "")).upper():
            info["quick"] = True
        elif term.get("InpMode"):
            info["quick"] = False
    else:
        C.add("terminal", "terminal.tsv", "FAIL", "missing or unreadable")
    stp = small / "server_time.tsv"
    if stp.is_file():
        st_ = dict(zip(*[dl.read_tsv(stp)[c] for c in KV_COLS]))
        off = num(st_.get("server_minus_gmt_seconds"))
        if off is None:
            C.add("terminal", "server time offset", "FAIL", "server_minus_gmt_seconds missing")
        else:
            ok = (off % 900 == 0) and abs(off) <= 14 * 3600
            C.add("terminal", "server time offset", "PASS" if ok else "WARN",
                  "server minus GMT = %+.2f h at export time (a snapshot; history follows the broker's "
                  "own DST rules, not this number)" % (off / 3600.0))
    # ---- units -----------------------------------------------------------------------------
    inv = None
    if "inventory_bars.tsv" in tdict:
        inv = dl.numeric(tdict["inventory_bars.tsv"], dl.INV_INT + ["load_seconds"])
    units_info = {}
    if inv is not None:
        done = inv[inv["status"] == "done"]
        failed = inv[inv["status"] != "done"]
        info["date_range"] = dl.date_range_text(inv)
        info["inv"] = inv
        # inventory internal consistency
        bad_sum = done[(done["n_total"] != done["n_presealed"] + done["n_sealed"])]
        C.add("bars", "inventory: n_total = n_presealed + n_sealed", "FAIL" if len(bad_sum) else "PASS",
              "%d unit(s) inconsistent" % len(bad_sum), len(bad_sum),
              ["%s %s" % (a, b) for a, b in zip(bad_sum["symbol"], bad_sum["tf"])])
        # summary vs inventory
        m = re.search(r"bar units failed:\s*(\d+)", summ)
        if m and int(m.group(1)) != len(failed):
            C.add("summary", "failed-unit count agrees with inventory", "WARN",
                  "summary says %s, inventory has %d" % (m.group(1), len(failed)))
        # files in repo
        found = {}
        for sub in ("bulk", "local"):
            base = root / sub / "bars"
            if base.is_dir():
                for p in sorted(base.rglob("*")):
                    if p.is_file() and (p.name.endswith(".bars.gz") or p.name.endswith(".bars")):
                        found[str(p.relative_to(root))] = p
        need = done[done["n_presealed"] > 0]
        jobs, miss, unit_of = [], [], {}
        for r in need.itertuples():
            fn = r.file_name
            rel_b = "bulk/bars/%s/%s.bars.gz" % (r.tf, fn)
            rel_l = "local/bars/%s/%s.bars.gz" % (r.tf, fn)
            if rel_b in found:
                unit_of[rel_b] = r
            elif rel_l in found:
                unit_of[rel_l] = r
            elif r.dest_folder == "2_send_bulk":
                miss.append("%s %s (%s)" % (r.symbol, r.tf, rel_b))
        C.add("bars", "every done 2_send_bulk unit has its .bars.gz", "FAIL" if miss else "PASS",
              "%d of %d missing" % (len(miss), int((need["dest_folder"] == "2_send_bulk").sum())),
              len(miss), miss)
        n_local = int((need["dest_folder"] == "3_keep_local").sum())
        C.add("bars", "3_keep_local units (not expected in the repository)", "INFO",
              "%d done units kept local; %d local files present" % (n_local,
                                                                    sum(1 for k in found if k.startswith("local/"))))
        orphans = [k for k in found if k not in unit_of]
        C.add("bars", "bars files without an inventory row", "WARN" if orphans else "PASS",
              "%d" % len(orphans), len(orphans), orphans)
        paths = [str(found[k]) for k in found]
        if workers > 1 and len(paths) > 1:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                res = list(ex.map(unit_job, paths, chunksize=4))
        else:
            res = [unit_job(p) for p in paths]
        by_rel = {k: r for k, r in zip(found.keys(), res)}
        decode_bad, cnt_bad, first_bad, last_bad, bpy_bad, gap_bad = [], [], [], [], [], []
        sealed_bad, hash_bad, nohash, digest_bad = [], [], [], []
        sealed_shas = {v[1]: k for k, v in mf.items() if k.startswith("4_SEALED_do_not_send/")}
        sealed_hit = []
        float_units = []
        for rel, r in by_rel.items():
            u = unit_of.get(rel)
            label = "%s %s" % (u.symbol, u.tf) if u is not None else rel
            if "digest_error" in r:
                digest_bad.append("%s: %s" % (label, r["digest_error"]))
            if r.get("sha") in sealed_shas:
                sealed_hit.append("%s equals sealed file %s" % (rel, sealed_shas[r["sha"]]))
            if "decode_error" in r:
                decode_bad.append("%s: %s" % (label, r["decode_error"]))
                continue
            if r["n_sealed"] > 0:
                sealed_bad.append("%s: %d bar(s) >= %d" % (label, r["n_sealed"], dl.SEALED_FROM))
            if r["float_blocks"] > 0:
                float_units.append("%s: %d float block(s)" % (label, r["float_blocks"]))
            if u is not None:
                if r["n"] != u.n_presealed:
                    cnt_bad.append("%s: file %d bars, inventory n_presealed %s" % (label, r["n_pre"],
                                                                                   int(u.n_presealed)))
                if r["first"] != u.first_time:
                    first_bad.append("%s: file %s, inventory %s" % (label, r["first"], u.first_time))
                if r["last_pre"] != u.last_presealed_time:
                    last_bad.append("%s: file %s, inventory %s" % (label, r["last_pre"], u.last_presealed_time))
                if r["bpy"] != bpy_parse(u.bars_per_year):
                    bpy_bad.append("%s: file %s vs inventory %s" % (label, r["bpy"], u.bars_per_year))
                if not pd.isna(u.largest_gap_s) and r["max_gap"] != u.largest_gap_s:
                    gap_bad.append("%s: file %s vs inventory %s" % (label, r["max_gap"], u.largest_gap_s))
                sub = "2_send_bulk" if rel.startswith("bulk/") else "3_keep_local"
                mrel = "%s/bars/%s/%s.bars" % (sub, u.tf, u.file_name)
                if mrel not in mf:
                    nohash.append(label)
                elif "sha" in r and (str(r["size"]) != str(mf[mrel][0]) or r["sha"] != mf[mrel][1]):
                    hash_bad.append("%s: decompressed %d bytes %s.. vs manifest %s bytes %s.." % (
                        label, r["size"], r["sha"][:12], mf[mrel][0], mf[mrel][1][:12]))
        add = C.add
        add("bars", "every .bars.gz decodes (format validator)", "FAIL" if (decode_bad or digest_bad) else "PASS",
            "%d of %d files failed" % (len(decode_bad) + len(digest_bad), len(res)),
            len(decode_bad) + len(digest_bad), decode_bad + digest_bad)
        add("bars", "n == n_presealed", "FAIL" if cnt_bad else "PASS", "%d mismatch" % len(cnt_bad),
            len(cnt_bad), cnt_bad)
        add("bars", "first time matches inventory", "FAIL" if first_bad else "PASS",
            "%d mismatch" % len(first_bad), len(first_bad), first_bad)
        add("bars", "last pre-sealed time matches inventory", "FAIL" if last_bad else "PASS",
            "%d mismatch" % len(last_bad), len(last_bad), last_bad)
        add("bars", "bars_per_year sums match", "FAIL" if bpy_bad else "PASS", "%d mismatch" % len(bpy_bad),
            len(bpy_bad), bpy_bad)
        add("bars", "largest_gap_s matches", "FAIL" if gap_bad else "PASS", "%d mismatch" % len(gap_bad),
            len(gap_bad), gap_bad)
        add("bars", "all bar times < sealed cut %d" % dl.SEALED_FROM, "FAIL" if sealed_bad else "PASS",
            "%d file(s) hold sealed bars" % len(sealed_bad), len(sealed_bad), sealed_bad)
        add("bars", "decompressed size and sha256 equal the manifest entry", "FAIL" if hash_bad else "PASS",
            "%d mismatch" % len(hash_bad), len(hash_bad), hash_bad)
        add("bars", "bars files listed in the manifest", "FAIL" if (nohash and manifest is not None) else "PASS",
            "%d not listed" % len(nohash), len(nohash), nohash)
        info["n_files_decoded"] = len(res)

        # ---- history loading ----------------------------------------------------------------
        T["load_code"] = inv.groupby(["tier", "tf", "status", "load_code"]).size().reset_index(name="n")
        lc = inv.groupby("load_code").size()
        C.add("history", "load_code counts (all units)", "INFO",
              ", ".join("%s=%d" % (k or "(empty)", v) for k, v in lc.items()))
        bad_lc = inv[(inv["status"] == "done") & ~inv["load_code"].isin(["loaded", "already_enough"])]
        C.add("history", "done units whose history load did not complete", "WARN" if len(bad_lc) else "PASS",
              "%d unit(s): load_code time_budget/stalled/maxbars/no_server_first_date" % len(bad_lc), len(bad_lc),
              ["%s %s %s" % (a, b, c) for a, b, c in zip(bad_lc["symbol"], bad_lc["tf"], bad_lc["load_code"])])
        T["load_seconds"] = pd.DataFrame({k: dist(g["load_seconds"]) for k, g in inv.groupby("tf")}).T
        ls = dist(inv["load_seconds"])
        C.add("history", "load_seconds distribution", "INFO",
              "n=%(n)d median=%(median).1f p90=%(p90).1f max=%(max).1f sum=%(sum).0f s" % ls if ls else "no values")
        step = {"M1": 60, "M5": 300, "M15": 900, "H1": 3600, "D1": 86400 * 2}
        late = []
        for r in done[done["server_first_date_m1"].notna() & done["first_time"].notna()].itertuples():
            if r.first_time - r.server_first_date_m1 > step[r.tf]:
                late.append("%s %s: first bar %s, server first M1 %s" % (
                    r.symbol, r.tf, dl.epoch_text(r.first_time, True), dl.epoch_text(r.server_first_date_m1, True)))
        C.add("history", "first bar later than server_first_date_m1 by more than one bar (D1: +1 day)",
              "WARN" if late else "PASS", "%d unit(s)" % len(late), len(late), late)
        inc = []
        for sym, g in done[done["first_time"].notna()].groupby("symbol"):
            if len(g) > 1 and g["first_time"].max() - g["first_time"].min() > 7 * 86400:
                inc.append("%s: " % sym + ", ".join("%s %s" % (a, dl.epoch_text(b, True))
                                                     for a, b in zip(g["tf"], g["first_time"])))
        C.add("history", "first dates consistent across the timeframes of a symbol (spread <= 7 days)",
              "WARN" if inc else "PASS", "%d symbol(s) differ by more than 7 days" % len(inc), len(inc), inc)
        C.add("history", "failed units", "WARN" if len(failed) else "PASS", "%d failed" % len(failed),
              len(failed), ["%s %s: %s" % (a, b, c) for a, b, c in zip(failed["symbol"], failed["tf"],
                                                                      failed["error"])])
        fb = done[done["n_float_blocks"] > 0]
        C.add("history", "units with n_float_blocks > 0 (prices not on the point grid)",
              "WARN" if len(fb) else "PASS", "%d unit(s)" % len(fb), len(fb),
              ["%s %s: %d" % (a, b, c) for a, b, c in zip(fb["symbol"], fb["tf"], fb["n_float_blocks"])])
        # unexpected tier/tf combinations
        odd = [("%s %s %s" % (r.symbol, r.tf, r.tier)) for r in inv.itertuples()
               if r.tier in EXPECTED_UNITS and r.tf not in EXPECTED_UNITS[r.tier]]
        C.add("history", "units outside the documented tier/timeframe plan", "WARN" if odd else "PASS",
              "%d" % len(odd), len(odd), odd)

    # ---- sealing audit -------------------------------------------------------------------
    bad_dirs = [str(p.relative_to(root)) for p in root.rglob("*")
                if p.is_dir() and p.name in ("3_keep_local", "4_SEALED_do_not_send")]
    C.add("sealing", "no 3_keep_local / 4_SEALED_do_not_send folder in the repository",
          "FAIL" if bad_dirs else "PASS", "%d found" % len(bad_dirs), len(bad_dirs), bad_dirs)
    sealed_files = [str(p.relative_to(root)) for p in root.rglob("*")
                    if p.is_file() and p.name in SEALED_ONLY_FILES]
    C.add("sealing", "no specs_snapshot.tsv / calc_checks.tsv in the repository",
          "FAIL" if sealed_files else "PASS", "%d found" % len(sealed_files), len(sealed_files), sealed_files)
    top = sorted(p.name for p in root.iterdir())
    odd_top = [t for t in top if t not in ("small", "bulk", "local", "manifest_sha256.tsv")]
    C.add("sealing", "repository layout (only small, bulk, local, manifest)", "WARN" if odd_top else "PASS",
          "unexpected: %s" % odd_top if odd_top else "as documented", len(odd_top), odd_top)
    if (root / "local").is_dir():
        loc = [p for p in (root / "local").rglob("*") if p.is_file()]
        notm = []
        for p in loc:
            rel = str(p.relative_to(root / "local"))
            mrel = "3_keep_local/" + (rel[:-3] if rel.endswith(".gz") else rel)
            if manifest is not None and mrel not in mf:
                notm.append(rel)
            tfd = rel.split("/")[1] if rel.startswith("bars/") and rel.count("/") >= 2 else None
            if tfd not in ("M1", "M5", "M15"):
                notm.append("%s (timeframe not M1/M5/M15)" % rel)
        C.add("sealing", "explicit local/ folder", "FAIL" if notm else "WARN",
              "present with %d file(s) (allowed only when requested with --also-local); %d not traceable "
              "to a 3_keep_local manifest entry or not M1/M5/M15" % (len(loc), len(notm)), len(notm), notm)
    else:
        C.add("sealing", "no local/ folder", "PASS", "absent")
    if manifest is not None:
        sealed_m = [k for k in mf if k.startswith("4_SEALED_do_not_send/")]
        bad_sha = [k for k in sealed_m if not re.fullmatch(r"[0-9a-f]{64}", mf[k][1])]
        C.add("sealing", "manifest lists sealed files by hash only", "FAIL" if bad_sha else
              ("PASS" if sealed_m else "WARN"),
              "%d sealed entries (path, bytes, sha256 only; no content)%s" % (
                  len(sealed_m), "" if sealed_m else " - none listed, unexpected" ), len(sealed_m), bad_sha)
        if inv is not None:
            C.add("sealing", "no repository bars file is byte-identical to a sealed file", "FAIL" if sealed_hit
                  else "PASS", "%d identical" % len(sealed_hit), len(sealed_hit), sealed_hit)
    forb, priv = [], []
    for p in sorted(small.rglob("*.tsv")) if small.is_dir() else []:
        try:
            h = head_of(p)
        except OSError:
            continue
        for c in h:
            if forbidden_column(c, p.name):
                forb.append("%s: column %r" % (p.name, c))
        if h == KV_COLS:
            try:
                for k in dl.read_tsv(p)["key"]:
                    if k.strip().upper() in PRIVACY_KEYS or any(
                            s in k.lower() for s in ("balance", "equity", "login")):
                        priv.append("%s: key %s" % (p.name, k))
            except Exception:
                pass
    C.add("sealing", "no forbidden column names in small tsv files (bid, ask, last, tick value, balance, "
          "equity, login, name)", "FAIL" if forb else "PASS", "%d found" % len(forb), len(forb), forb)
    C.add("sealing", "no privacy keys (ACCOUNT_LOGIN / ACCOUNT_NAME / ACCOUNT_BALANCE ...)",
          "FAIL" if priv else "PASS", "%d found" % len(priv), len(priv), priv)
    if "deals_costs.tsv" in tdict:
        d = dl.numeric(tdict["deals_costs.tsv"], ["time"])
        leak = d[(d["time"] >= dl.SEALED_FROM) & (d["price"] != "")]
        C.add("sealing", "deals at or after the sealed cut carry no price", "FAIL" if len(leak) else "PASS",
              "%d deal(s) with a price after the cut" % len(leak), len(leak))
        C.add("sealing", "deals_costs.tsv content (needed for commission, open issue I-002)",
              "PASS" if len(d) else "WARN", "%d deal row(s)" % len(d), len(d))
    # small files against the manifest
    if manifest is not None and small.is_dir():
        bad, notin = [], []
        listed = {k for k in mf if k.startswith("1_send_now_small/")}
        seen = set()
        for p in sorted(small.rglob("*")):
            if not p.is_file():
                continue
            rel = "1_send_now_small/" + str(p.relative_to(small)).replace("\\", "/")
            seen.add(rel)
            if rel not in mf:
                notin.append(rel)
                continue
            size, sha = dl.file_digest(p)
            if str(size) != str(mf[rel][0]) or sha != mf[rel][1]:
                bad.append("%s: %d bytes %s.. vs manifest %s bytes %s.." % (rel, size, sha[:12], mf[rel][0],
                                                                           mf[rel][1][:12]))
        gone = sorted(listed - seen)
        C.add("files", "small files equal their manifest entries (bytes, sha256)", "FAIL" if (bad or gone)
              else "PASS", "%d mismatch, %d listed but absent" % (len(bad), len(gone)), len(bad) + len(gone),
              bad + gone)
        C.add("files", "small files not listed in the manifest", "WARN" if notin else "PASS",
              "%d" % len(notin), len(notin), notin)

    # ---- tick statistics ---------------------------------------------------------------------
    if "spread_by_hour_ticks.tsv" in tdict:
        s = dl.numeric(tdict["spread_by_hour_ticks.tsv"], SPREAD_TICK_COLS[1:])
        syms = set(s["symbol"])
        core_done = set(inv[(inv["tier"] == "core") & (inv["status"] == "done")]["symbol"]) if inv is not None else set()
        nocov = sorted(core_done - syms)
        C.add("ticks", "symbols with tick statistics", "INFO", "%d symbol(s), %d bucket rows" % (len(syms), len(s)),
              len(syms))
        C.add("ticks", "every core symbol with bars has tick statistics", "WARN" if nocov else "PASS",
              "%d without" % len(nocov), len(nocov), nocov)
        rng = s[(s["weekday"] < 0) | (s["weekday"] > 6) | (s["hour"] < 0) | (s["hour"] > 23) |
                s[["weekday", "hour", "n_ticks", "n_days"]].isna().any(axis=1) | (s["n_days"] < 1)]
        C.add("ticks", "weekday 0-6, hour 0-23, n_days >= 1, numeric", "FAIL" if len(rng) else "PASS",
              "%d row(s) invalid" % len(rng), len(rng), ["%s %s %s" % (a, b, c) for a, b, c in
                                                          zip(rng["symbol"], rng["weekday"], rng["hour"])])
        low = s[s["n_ticks"] < 30]
        C.add("ticks", "buckets with n_ticks < 30 (flagged, not removed)", "WARN" if len(low) else "PASS",
              "%d of %d buckets" % (len(low), len(s)), len(low),
              ["%s wd%d h%d n=%d" % (a, b, c, d) for a, b, c, d in zip(low["symbol"], low["weekday"],
                                                                      low["hour"], low["n_ticks"])])
        order = ["spread_min", "p25", "median", "p75", "p90", "p99", "max"]
        viol = pd.Series(False, index=s.index)
        for a, b in zip(order[:-1], order[1:]):
            viol |= s[a] > s[b]
        viol |= (s["mean_tickweighted"] < s["spread_min"] - 1e-6) | (s["mean_tickweighted"] > s["max"] + 1e-6)
        tw = s["mean_timeweighted"].notna()
        viol |= tw & ((s["mean_timeweighted"] < s["spread_min"] - 1e-6) | (s["mean_timeweighted"] > s["max"] + 1e-6))
        viol |= s[order].isna().any(axis=1)
        v = s[viol]
        C.add("ticks", "quantile ordering min <= p25 <= median <= p75 <= p90 <= p99 <= max, mean within [min, max]",
              "FAIL" if len(v) else "PASS", "%d bucket(s) violate" % len(v), len(v),
              ["%s wd%d h%d" % (a, b, c) for a, b, c in zip(v["symbol"], v["weekday"], v["hour"])])
        cl = s[(s["p99"] >= SPREAD_CAP) | (s["max"] >= SPREAD_CAP)]
        C.add("ticks", "values clamped at %d points (quantiles use a clamped histogram)" % SPREAD_CAP,
              "WARN" if len(cl) else "PASS", "%d bucket(s) at or above the clamp" % len(cl), len(cl),
              ["%s wd%d h%d max=%d" % (a, b, c, d) for a, b, c, d in zip(cl["symbol"], cl["weekday"], cl["hour"],
                                                                         cl["max"])])
        if "symbols_static.tsv" in tdict:
            st = dl.numeric(tdict["symbols_static.tsv"], ["SYMBOL_POINT", "SYMBOL_DIGITS"]).set_index("name")
            pm = s.groupby("symbol")[["point", "digits"]].first()
            mis = [sym for sym, r in pm.iterrows() if sym in st.index and (
                abs(st.at[sym, "SYMBOL_POINT"] - r["point"]) > 1e-9 or st.at[sym, "SYMBOL_DIGITS"] != r["digits"])]
            C.add("ticks", "point and digits agree with symbols_static", "WARN" if mis else "PASS",
                  "%d symbol(s) differ" % len(mis), len(mis), mis)
    elif "spread_by_hour_ticks.tsv" not in optional:
        pass
    if "ticks_by_day.tsv" in tdict:
        d = dl.numeric(tdict["ticks_by_day.tsv"], ["n_ticks", "n_valid"])
        d["dow"] = pd.to_datetime(d["day"], errors="coerce").dt.dayofweek
        z = d[d["n_ticks"] == 0]
        zw = z[z["dow"] < 5]
        C.add("ticks", "tick days covered", "INFO", "%d symbol-days over %d symbols" % (len(d), d["symbol"].nunique()),
              len(d))
        C.add("ticks", "days with zero ticks", "WARN" if len(zw) else "PASS",
              "%d zero-tick day(s) on Monday-Friday (holidays or missing data), %d on weekends" % (
                  len(zw), len(z) - len(zw)), len(zw), ["%s %s" % (a, b) for a, b in zip(zw["symbol"], zw["day"])])
        nv = d[d["n_valid"] > d["n_ticks"]]
        C.add("ticks", "n_valid <= n_ticks", "FAIL" if len(nv) else "PASS", "%d" % len(nv), len(nv))
    if "spread_by_year_hour_m1.tsv" in tdict:
        m = dl.numeric(tdict["spread_by_year_hour_m1.tsv"], SPREAD_M1_COLS[1:])
        bad = m[(m["spread_min"] > m["spread_median"]) | (m["spread_median"] > m["spread_p90"]) |
                (m["spread_p90"] > m["spread_max"]) | m[SPREAD_M1_COLS[1:]].isna().any(axis=1) |
                (m["spread_mean"] < m["spread_min"] - 1e-6) | (m["spread_mean"] > m["spread_max"] + 1e-6)]
        # The exporter takes median and p90 from a histogram clamped at 5000 points while min, mean
        # and max are exact, so rows whose spread exceeds the clamp break the ordering by
        # construction. They are reported separately as a WARN (quantiles understated), not a FAIL.
        clamped = bad[bad["spread_max"] > 5000]
        bad = bad[bad["spread_max"] <= 5000]
        C.add("ticks", "M1-bar spread rows above the 5000-point clamp (median and p90 understated)",
              "WARN" if len(clamped) else "PASS", "%d row(s) in %d symbol(s)" % (
                  len(clamped), clamped["symbol"].nunique()), len(clamped),
              sorted(clamped["symbol"].unique().tolist()))
        C.add("ticks", "M1-bar spread quantile ordering", "FAIL" if len(bad) else "PASS",
              "%d row(s) violate" % len(bad), len(bad))
    if "ticks_by_day.tsv" not in tdict and "ticks_by_day.tsv" in optional:
        C.add("ticks", "tick stage", "INFO", "cost stages disabled in this run (terminal.tsv); skipped")

    # ---- sessions / specs ----------------------------------------------------------------------
    if "symbols_static.tsv" in tdict:
        st = dl.numeric(tdict["symbols_static.tsv"], ["SYMBOL_POINT", "SYMBOL_TRADE_MODE", "SYMBOL_CUSTOM",
                                                       "SYMBOL_TRADE_CALC_MODE"])
        sess_syms = set()
        if "sessions.tsv" in tdict:
            ss = tdict["sessions.tsv"]
            sess_syms = set(ss[ss["kind"] == "trade"]["symbol"])
        no_sess = st[~st["name"].isin(sess_syms)]
        active = no_sess[(no_sess["SYMBOL_TRADE_MODE"] != 0) & (no_sess["SYMBOL_CUSTOM"] != 1)]
        C.add("specs", "symbols without any trade session", "WARN" if len(active) else "PASS",
              "%d of %d symbols (%d of them with trade mode disabled or custom)" % (
                  len(no_sess), len(st), len(no_sess) - len(active)), len(no_sess), list(active["name"]))
        badp = st[~(st["SYMBOL_POINT"] > 0)]
        done_syms = set(inv[inv["status"] == "done"]["symbol"]) if inv is not None else set()
        badp_done = [n for n in badp["name"] if n in done_syms]
        C.add("specs", "symbols with point <= 0", "FAIL" if badp_done else ("WARN" if len(badp) else "PASS"),
              "%d symbol(s), %d of them with exported bars" % (len(badp), len(badp_done)), len(badp),
              list(badp["name"]))
        tier = st.groupby(["top_group", "tier"]).size().unstack(fill_value=0)
        for c in ("core", "bulk"):
            if c not in tier.columns:
                tier[c] = 0
        tier["total"] = tier["core"] + tier["bulk"]
        T["tier_by_group"] = tier.sort_values("total", ascending=False)
        C.add("specs", "tier counts by top_group", "INFO", "%d core, %d bulk, %d groups (table below)" % (
            int((st["tier"] == "core").sum()), int((st["tier"] == "bulk").sum()), len(tier)), len(st))
        cm = st["SYMBOL_TRADE_CALC_MODE"].value_counts()
        C.add("specs", "calc modes present", "INFO", ", ".join(
            "%s=%d" % (CALC_MODE.get(int(k), "code %d" % k) if pd.notna(k) else "n/a", v) for k, v in cm.items()))
        if inv is not None:
            tmap = dict(zip(st["name"], st["tier"]))
            dis = [s_ for s_, t_ in zip(inv["symbol"], inv["tier"]) if s_ in tmap and tmap[s_] != t_]
            C.add("specs", "inventory tier agrees with symbols_static", "WARN" if dis else "PASS",
                  "%d" % len(dis), len(dis), sorted(set(dis)))
    if "account.tsv" in tdict:
        acc = dict(zip(tdict["account.tsv"]["key"], tdict["account.tsv"]["value"]))
        cur = acc.get("ACCOUNT_CURRENCY", "")
        mm = num(acc.get("ACCOUNT_MARGIN_MODE"))
        C.add("specs", "account currency", "PASS" if cur else "FAIL", cur or "missing")
        C.add("specs", "margin mode", "INFO" if mm is not None else "WARN",
              "ACCOUNT_MARGIN_MODE=%s (%s), leverage %s, hedging allowed %s" % (
                  acc.get("ACCOUNT_MARGIN_MODE"), MARGIN_MODE.get(int(mm), "?") if mm is not None else "?",
                  acc.get("ACCOUNT_LEVERAGE"), acc.get("ACCOUNT_HEDGE_ALLOWED")))

    # ---- projection (quick test only) ---------------------------------------------------------------
    if info["quick"] and inv is not None and "symbols_static.tsv" in tdict:
        st = dl.numeric(tdict["symbols_static.tsv"], ["SYMBOL_TRADE_MODE", "SYMBOL_CUSTOM"])
        elig = st[(st["SYMBOL_CUSTOM"] != 1) & (st["SYMBOL_TRADE_MODE"] != 0)]
        n_core, n_bulk = int((elig["tier"] == "core").sum()), int((elig["tier"] == "bulk").sum())
        rows = []
        tot = {"mean": 0.0, "median": 0.0, "max": 0.0}
        for tier_name, n_sym, tfs in (("core", n_core, EXPECTED_UNITS["core"]), ("bulk", n_bulk, EXPECTED_UNITS["bulk"])):
            for tf in tfs:
                g = inv[(inv["tier"] == tier_name) & (inv["tf"] == tf)]["load_seconds"].dropna()
                if len(g) == 0:
                    rows.append({"tier": tier_name, "tf": tf, "units_in_quick_test": 0, "symbols_in_full_run": n_sym,
                                 "mean_s": None, "median_s": None, "max_s": None, "projected_s": None})
                    continue
                rows.append({"tier": tier_name, "tf": tf, "units_in_quick_test": int(len(g)),
                             "symbols_in_full_run": n_sym, "mean_s": float(g.mean()), "median_s": float(g.median()),
                             "max_s": float(g.max()), "projected_s": float(g.mean() * n_sym)})
                tot["mean"] += g.mean() * n_sym
                tot["median"] += g.median() * n_sym
                tot["max"] += g.max() * n_sym
        T["projection"] = pd.DataFrame(rows)
        gaps = [r for r in rows if r["units_in_quick_test"] == 0]
        info["projection"] = {"n_core_eligible": n_core, "n_bulk_eligible": n_bulk, "hours_mean": tot["mean"] / 3600,
                              "hours_median": tot["median"] / 3600, "hours_max": tot["max"] / 3600,
                              "missing_rows": len(gaps)}
        C.add("projection", "history-loading time for the full run (PROJECTION)", "INFO",
              "%.1f h from mean load_seconds per tier and timeframe x %d core / %d bulk eligible symbols "
              "(median-based %.1f h, max-based %.1f h); %d tier/timeframe cell(s) have no quick-test sample" % (
                  tot["mean"] / 3600, n_core, n_bulk, tot["median"] / 3600, tot["max"] / 3600, len(gaps)))
    return C, T, info


# ---------------------------------------------------------------------------------------------
def md_table(df, floatfmt="%.1f", index=False):
    if df is None or len(df) == 0:
        return "(empty)\n"
    d = df.reset_index() if index else df
    cols = list(d.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, float):
                if pd.isna(v):
                    cells.append("")
                elif not np.isfinite(v):
                    cells.append("inf" if v > 0 else "-inf")
                else:
                    cells.append(floatfmt % v if v != int(v) or abs(v) > 1e9 else "%d" % v)
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def render_report(run, export_name, C, T, info):
    footer = runlog.figure_footer(run.run_id, info.get("data_hash"), info["date_range"])
    overall = "FAIL" if C.n("FAIL") else "PASS"
    L = ["# Acceptance report - %s" % export_name, "",
         "**Result: %s** (%d PASS, %d WARN, %d FAIL, %d INFO)" % (overall, C.n("PASS"), C.n("WARN"),
                                                                   C.n("FAIL"), C.n("INFO")), "",
         "- run ID: %s" % run.run_id, "- data hash (sha256 of manifest_sha256.tsv): %s" % info.get("data_hash"),
         "- date range of the data described: %s (raw server time)" % info["date_range"],
         "- cost model version: %s" % dl.COST_MODEL,
         "- structural checks only: no price-derived number appears in this report", "",
         "| status | section | check | detail |", "|---|---|---|---|"]
    for r in C.rows:
        L.append("| %s | %s | %s | %s |" % (r["status"], r["section"], r["check"].replace("|", "/"),
                                            r["detail"].replace("|", "/").replace("\n", " ")))
    L.append("")
    L.append("## First offending items")
    anyi = False
    for r in C.rows:
        if r["items"] and r["status"] in ("FAIL", "WARN"):
            anyi = True
            L.append("")
            L.append("**%s - %s** (%s, count %s)" % (r["section"], r["check"], r["status"], r["count"]))
            L.extend("- %s" % i for i in r["items"])
    if not anyi:
        L.append("(none)")
    for name, title in (("tier_by_group", "Tier counts by top_group (symbols_static.tsv)"),
                        ("load_code", "History-load result by tier, timeframe, status and load_code"),
                        ("load_seconds", "load_seconds distribution by timeframe"),
                        ("projection", "Projection of the full run (arithmetic, inputs shown)")):
        if name in T:
            L += ["", "## " + title, "", md_table(T[name], index=name in ("tier_by_group", "load_seconds"))]
    if "projection" in info:
        p = info["projection"]
        L += ["", "Projection statement: this is an arithmetic projection, not a measurement. Sum over tier and "
              "timeframe of (mean load_seconds of the quick-test units) x (number of non-custom, non-disabled "
              "symbols of that tier in symbols_static.tsv: %d core, %d bulk) = %.1f h; with medians %.1f h; "
              "with the maximum observed %.1f h. It covers only history loading; tick-day copying, file "
              "writing and cached history on the owner's terminal are not included." % (
                  p["n_core_eligible"], p["n_bulk_eligible"], p["hours_mean"], p["hours_median"], p["hours_max"])]
    L += ["", "## summary.txt (as exported)", "", "```", (info.get("summary_txt") or "(missing)").rstrip(), "```",
          "", "---", footer, ""]
    return "\n".join(L), footer


def run_acceptance(repo, export_name, runs_root=None, workers=1):
    """Run all checks, write acceptance_report.md and acceptance.json in a new run folder.
    Returns (run, checks, overall)."""
    run = runlog.new_run("P1", script="research/p1_data_inventory/check_export.py",
                         args=["--repo", str(repo), "--export", export_name],
                         data_hash=dl.data_hash(repo, export_name), export_name=export_name,
                         runs_root=runs_root)
    try:
        C, T, info = run_checks(repo, export_name, workers=workers)
    except Exception as e:                       # a bug must never read as PASS
        C = Checks()
        C.add("internal", "acceptance check crashed", "FAIL", "%s: %s" % (type(e).__name__, e))
        T, info = {}, {"date_range": "n/a", "data_hash": run["data_hash"], "quick": False}
    md, footer = render_report(run, export_name, C, T, info)
    (run.dir / "acceptance_report.md").write_text(md, encoding="utf-8")
    overall = "FAIL" if C.n("FAIL") else "PASS"
    js = {"run_id": run.run_id, "export": export_name, "overall": overall, "data_hash": info.get("data_hash"),
          "date_range": info["date_range"], "cost_model": dl.COST_MODEL, "footer": footer,
          "counts": {s: C.n(s) for s in ("PASS", "WARN", "FAIL", "INFO")}, "checks": C.rows,
          "projection": info.get("projection")}
    (run.dir / "acceptance.json").write_text(json.dumps(js, indent=2, default=str), encoding="utf-8")
    runlog.finish_run(run, ["acceptance_report.md", "acceptance.json"], status="ok" if overall == "PASS" else "fail")
    return run, C, overall


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=dl.DEFAULT_REPO)
    ap.add_argument("--export", default="mt5bot_export_quicktest")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(argv)
    run, C, overall = run_acceptance(a.repo, a.export, a.runs_root, a.workers)
    print("acceptance %s: %s  (%d PASS, %d WARN, %d FAIL)  run %s -> %s" % (
        a.export, overall, C.n("PASS"), C.n("WARN"), C.n("FAIL"), run.run_id, run.dir / "acceptance_report.md"))
    for r in C.rows:
        if r["status"] == "FAIL":
            print("  FAIL %s / %s: %s" % (r["section"], r["check"], r["detail"]))
            for i in r["items"][:3]:
                print("       - %s" % i)
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
