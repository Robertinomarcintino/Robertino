# -*- coding: utf-8 -*-
"""MT5 data export (Phase 1). Strictly read-only against the terminal.

Run via run_export.bat (or: python export_all.py --help).  Resumable: every finished unit of work
writes a small file under <out>/state; a rerun skips finished units.  Ctrl+C is safe (all files
are written to a temporary name and renamed).
"""
import argparse
import calendar
import csv
import getpass
import hashlib
import json
import os
import re
import shutil
import sys
import time
import traceback
import zipfile
from collections import Counter
from datetime import datetime, timedelta, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import barfile  # noqa: E402

SCRIPT_VERSION = "mt5export 1.0.1"
mt5 = None  # the MetaTrader5 module, bound in main()

# ----------------------------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------------------------
# symbol_info fields that are a market SNAPSHOT: they go ONLY to 4_SEALED_do_not_send/specs_snapshot.csv
SNAPSHOT_FIELDS = [
    "bid", "bidhigh", "bidlow", "ask", "askhigh", "asklow", "last", "lasthigh", "lastlow",
    "time", "volume", "volumehigh", "volumelow", "volume_real", "volumehigh_real",
    "volumelow_real", "session_deals", "session_buy_orders", "session_sell_orders",
    "session_volume", "session_turnover", "session_interest", "session_buy_orders_volume",
    "session_sell_orders_volume", "session_open", "session_close", "session_aw",
    "session_price_settlement", "session_price_limit_min", "session_price_limit_max",
    "price_change", "price_volatility", "price_theoretical", "price_greeks_delta",
    "price_greeks_theta", "price_greeks_gamma", "price_greeks_vega", "price_greeks_rho",
    "price_greeks_omega", "price_sensitivity", "trade_tick_value", "trade_tick_value_profit",
    "trade_tick_value_loss",
]  # margin_hedged is deliberately NOT here: it stays in the static table.
SNAPSHOT_SET = set(SNAPSHOT_FIELDS)

ACCOUNT_KEEP = ["server", "company", "currency", "leverage", "trade_mode", "margin_mode",
                "margin_so_mode", "margin_so_call", "margin_so_so", "limit_orders", "fifo_close",
                "currency_digits", "trade_allowed", "trade_expert"]
TERMINAL_KEEP = ["build", "maxbars", "company", "name", "connected", "codepage", "ping_last",
                 "language"]

STAGES = ["specs", "core_bars", "core_costs", "bulk_bars", "bulk_costs", "tick_depth"]
BAR_STAGES = ("core_bars", "bulk_bars")
CORE_TFS = ["M1", "M5", "M15", "M30", "H1", "H4", "D1"]
BULK_TFS = ["H1", "D1"]
LOCAL_ONLY_CORE_TFS = ("M1", "M5")

DIR_SMALL = "1_send_now_small"
DIR_BULK = "2_send_bulk"
DIR_LOCAL = "3_keep_local"
DIR_SEALED = "4_SEALED_do_not_send"

PAGE_SIZE = 50000          # bars per copy_rates_from page
INITIAL_RETRIES = 12       # first page: retries while history downloads
SLEEP_FIRST = 1.5          # seconds between those retries
END_RETRIES = 3            # later pages: retries before accepting "start of history"
SLEEP_LATER = 3.0          # seconds between those retries (tests set 0)
END_RETRIES_FAST = 1       # same, for the 2nd+ timeframe of a symbol (its history is already local)
SLEEP_LATER_FAST = 1.0
SECOND_LOOK_RETRIES = 0    # the second-look probe is a single request
MAX_PAGES = 100000         # infinite-loop guard
CALC_TICK_TRIES = 3
CALC_TICK_SLEEP = 0.3
MIN_MAXBARS = 5000000
TICK_WEIGHT_CAP_S = 60.0
BULK_GROUP_THRESHOLD = 150
BULK_PATH_RE = re.compile(r"(?i)(share|stock|equit|etf)")
CRYPTO_PATH_RE = re.compile(r"(?i)crypto")

RATES_DTYPE = np.dtype([("time", "<i8"), ("open", "<f8"), ("high", "<f8"), ("low", "<f8"),
                        ("close", "<f8"), ("tick_volume", "<u8"), ("spread", "<i4"),
                        ("real_volume", "<u8")])

INV_COLS = ["symbol", "file_name", "tier", "tf", "status", "n_total", "n_presealed", "n_sealed",
            "first_time", "first_time_iso", "last_presealed_time", "last_presealed_time_iso",
            "bars_per_year", "largest_gap_s", "pages", "retries", "had_disorder",
            "extended_on_second_look", "second_look_added", "error", "dest_folder",
            "presealed_file", "presealed_encoding", "presealed_bytes", "presealed_sha256",
            "sealed_file", "sealed_encoding", "sealed_bytes", "sealed_sha256"]


def now_utc():
    return datetime.now(timezone.utc)


def epoch_to_dt(e):
    return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=int(e))


def iso(e):
    if e is None or e == "":
        return ""
    return epoch_to_dt(e).strftime("%Y-%m-%dT%H:%M:%S")


def _sleep(sec):
    if sec and sec > 0:
        time.sleep(sec)


# ----------------------------------------------------------------------------------------------
# Small file helpers (all writes atomic)
# ----------------------------------------------------------------------------------------------
def atomic_write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def write_json(path, obj):
    atomic_write_text(path, json.dumps(obj, indent=1, sort_keys=False, default=str) + "\n")


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            if isinstance(r, dict):
                w.writerow([_cell(r.get(h)) for h in header])
            else:
                w.writerow([_cell(v) for v in r])
    os.replace(tmp, path)


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    return v


def fmt_int(n):
    return "{:,}".format(int(n))


def human_bytes(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return "%.1f %s" % (n, u) if u != "B" else "%d B" % n
        n /= 1024.0


def safe_file_name(sym, force_hash=False):
    s = re.sub(r"[^A-Za-z0-9._-]", "_", sym)
    changed = (s != sym) or force_hash
    if s.endswith("."):
        s = s[:-1] + "_"
        changed = True
    if s.split(".")[0].upper() in ("CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "LPT1",
                                   "LPT2", "LPT3", ""):
        changed = True
    if changed:
        s += "~" + hashlib.sha1(sym.encode("utf-8")).hexdigest()[:8]
    return s


def last_error_text():
    try:
        return str(mt5.last_error())
    except Exception as e:  # noqa
        return "last_error unavailable (%s)" % type(e).__name__


# ----------------------------------------------------------------------------------------------
# Context: paths, logging, state
# ----------------------------------------------------------------------------------------------
class Ctx(object):
    def __init__(self, args):
        self.args = args
        self.out = os.path.abspath(args.out)
        self.small = os.path.join(self.out, DIR_SMALL)
        self.state = os.path.join(self.out, "state")
        self.sealed_dir = os.path.join(self.out, DIR_SEALED)
        for d in (self.small, self.state, self.sealed_dir,
                  os.path.join(self.out, DIR_BULK), os.path.join(self.out, DIR_LOCAL)):
            os.makedirs(d, exist_ok=True)
        self.cut_dt = parse_cut(args.sealed_from)
        self.cut = calendar.timegm(self.cut_dt.timetuple())
        self.log_path = os.path.join(self.small, "export_log.txt")
        names = set()
        for getter in (getpass.getuser, lambda: os.environ.get("USERNAME", ""),
                       lambda: os.environ.get("USER", "")):
            try:
                n = getter()
            except Exception:  # noqa
                n = ""
            if n and len(n) >= 3:
                names.add(n)
        self.scrub_res = [re.compile(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", re.I)
                          for n in names]
        self.warnings = read_json(os.path.join(self.state, "warnings.json")) or {}
        self.stage_errors = []
        self.exit_code = 0

    # logging ------------------------------------------------------------------------------
    def scrub(self, text):
        text = str(text)
        for r in self.scrub_res:
            text = r.sub("<user>", text)
        return text

    def log(self, msg):
        line = "%s  %s\n" % (now_utc().strftime("%Y-%m-%d %H:%M:%S"), self.scrub(msg))
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass

    def say(self, msg, console=True, to_log=True):
        if to_log:
            self.log(msg)
        if console:
            try:
                print(msg)
                sys.stdout.flush()
            except Exception:  # noqa
                try:
                    print(msg.encode("ascii", "replace").decode("ascii"))
                except Exception:  # noqa
                    pass

    # warnings (persisted, keyed so reruns replace them) -----------------------------------
    def set_warning(self, key, text):
        self.warnings[key] = self.scrub(text)
        write_json(os.path.join(self.state, "warnings.json"), self.warnings)

    def clear_warning(self, key):
        if key in self.warnings:
            del self.warnings[key]
            write_json(os.path.join(self.state, "warnings.json"), self.warnings)

    # state ---------------------------------------------------------------------------------
    def state_path(self, kind, *parts):
        return os.path.join(self.state, "__".join((kind,) + tuple(parts)) + ".json")

    def collect_state(self, kind):
        out = []
        try:
            names = sorted(os.listdir(self.state))
        except OSError:
            return out
        for n in names:
            if n.startswith(kind + "__") and n.endswith(".json"):
                d = read_json(os.path.join(self.state, n))
                if isinstance(d, dict):
                    out.append(d)
        return out


def parse_cut(text):
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError("--sealed-from must look like 2025-12-01 (got %r)" % text)


# ----------------------------------------------------------------------------------------------
# Universe (symbols, tiers, file names)
# ----------------------------------------------------------------------------------------------
def build_universe():
    """Returns list of records sorted by (top_group, name) or None if the terminal gave no symbols."""
    infos = mt5.symbols_get()
    if infos is None or len(infos) == 0:
        return None
    recs = []
    seen = set()
    for info in infos:
        try:
            d = info._asdict()
        except Exception:  # noqa
            continue
        name = str(d.get("name", "") or "")
        if not name or name in seen:
            continue
        seen.add(name)
        path = str(d.get("path", "") or "")
        recs.append({"name": name, "path": path, "top_group": path.split("\\")[0], "info": d})
    group_counts = Counter(r["top_group"] for r in recs)
    used = {}
    for r in recs:
        r["tier"] = tier_of(r["path"], group_counts[r["top_group"]])
        d = r["info"]
        r["custom"] = bool(d.get("custom", False))
        try:
            r["trade_mode"] = int(d.get("trade_mode", 4))
        except (TypeError, ValueError):
            r["trade_mode"] = 4
        r["visible"] = bool(d.get("visible", False) or d.get("select", False))
        try:
            r["point"] = float(d.get("point", 0.0) or 0.0)
        except (TypeError, ValueError):
            r["point"] = 0.0
        try:
            r["digits"] = int(d.get("digits", 0) or 0)
        except (TypeError, ValueError):
            r["digits"] = 0
    recs.sort(key=lambda r: (r["top_group"], r["name"]))
    for r in recs:
        fn = safe_file_name(r["name"])
        if fn.lower() in used and used[fn.lower()] != r["name"]:
            fn = safe_file_name(r["name"], force_hash=True)
        used[fn.lower()] = r["name"]
        r["file_name"] = fn
    return recs


def tier_of(path, group_count):
    if BULK_PATH_RE.search(path or "") or group_count > BULK_GROUP_THRESHOLD:
        return "bulk"
    return "core"


def tier_report(uni):
    groups = {}
    for r in uni:
        g = groups.setdefault(r["top_group"], {"core": 0, "bulk": 0})
        g[r["tier"]] += 1
    lines = []
    for g in sorted(groups):
        lines.append("  %-24s core %6d   bulk %6d" % (g or "(no path)", groups[g]["core"],
                                                      groups[g]["bulk"]))
    return lines


def eligible(ctx, uni, tier):
    lst = [r for r in uni if r["tier"] == tier and not r["custom"] and r["trade_mode"] != 0]
    if ctx.args.symbols:
        wanted = set(ctx.args.symbols)
        lst = [r for r in lst if r["name"] in wanted]
    if ctx.args.quick:
        lst = lst[:3] if tier == "core" else lst[:2]
    return lst


class SelectGuard(object):
    """symbol_select(sym, True) on entry; deselect on exit if it was not visible before."""

    def __init__(self, rec):
        self.rec = rec
        self.was_visible = rec["visible"]

    def __enter__(self):
        try:
            info = mt5.symbol_info(self.rec["name"])
            if info is not None:
                self.was_visible = bool(getattr(info, "visible", False) or
                                        getattr(info, "select", False))
        except Exception:  # noqa
            pass
        try:
            mt5.symbol_select(self.rec["name"], True)
        except Exception:  # noqa
            pass
        return self

    def __exit__(self, *exc):
        if not self.was_visible:
            try:
                mt5.symbol_select(self.rec["name"], False)
            except Exception:  # noqa
                pass
        return False


# ----------------------------------------------------------------------------------------------
# Bar paging
# ----------------------------------------------------------------------------------------------
def _valid_rates(a):
    names = getattr(getattr(a, "dtype", None), "names", None)
    return a is not None and names is not None and "time" in names and len(a) > 0


def canon(a):
    """Return `a` as RATES_DTYPE (copy only if the dtype differs)."""
    if a.dtype == RATES_DTYPE:
        return a
    out = np.zeros(len(a), dtype=RATES_DTYPE)
    for name in RATES_DTYPE.names:
        if name in a.dtype.names:
            out[name] = a[name]
    return out


def fetch_backwards(sym, tf_const, start_to, earliest, mode, patient=True):
    """Page backwards with copy_rates_from. Returns (chunks newest-first, pages, retries, note).

    earliest: epoch of the oldest bar already held (None = nothing yet).
    mode 'initial': first page retried INITIAL_RETRIES times (history may be downloading).
    mode 'second' : single probe for bars older than `earliest`.
    patient: full end-of-history patience (first timeframe of a symbol, while the terminal may
             still be downloading); False = one short retry (later timeframes of the same symbol).
    """
    chunks = []
    pages = 0
    retries = 0
    note = ""
    date_to = start_to
    first = True
    while pages < MAX_PAGES:
        if first:
            max_try = INITIAL_RETRIES if mode == "initial" else SECOND_LOOK_RETRIES
            wait = SLEEP_FIRST
        elif patient:
            max_try = END_RETRIES
            wait = SLEEP_LATER
        else:
            max_try = END_RETRIES_FAST
            wait = min(SLEEP_LATER, SLEEP_LATER_FAST)
        got = None
        for attempt in range(max_try + 1):
            pages += 1
            exc = None
            try:
                page = mt5.copy_rates_from(sym, tf_const, date_to, PAGE_SIZE)
            except Exception as e:  # noqa
                page = None
                exc = "%s: %s" % (type(e).__name__, e)
            if first and mode == "initial" and not _valid_rates(page):
                # fallback for the newest page only: ask by position instead of by date
                try:
                    alt = mt5.copy_rates_from_pos(sym, tf_const, 0, PAGE_SIZE)
                    if _valid_rates(alt):
                        page = alt
                        exc = None
                except Exception:  # noqa
                    pass
            usable = None
            if _valid_rates(page):
                t = np.asarray(page["time"])
                if earliest is None:
                    usable = page
                else:
                    m = t < earliest
                    if m.any():
                        usable = page[m]
            if usable is not None:
                got = usable
                break
            note = exc or ("no older bars; last_error=" + last_error_text())
            if attempt < max_try:
                retries += 1
                _sleep(wait)
        if got is None:
            break
        chunks.append(got)
        earliest = int(np.min(got["time"]))
        first = False
        date_to = epoch_to_dt(earliest - 1)
    else:
        note = "stopped by MAX_PAGES guard"
    return chunks, pages, retries, note


def assemble(chunks):
    """chunks newest-first -> one array oldest->newest, strictly increasing times."""
    arr = np.concatenate([canon(c) for c in reversed(chunks)])
    return finalize_array(arr)


def finalize_array(arr):
    disorder = 0
    t = arr["time"]
    if len(t) > 1 and not bool(np.all(np.diff(t) > 0)):
        disorder = 1
        order = np.argsort(t, kind="stable")
        arr = arr[order]
        _, idx = np.unique(arr["time"], return_index=True)
        arr = arr[np.sort(idx)]
    return arr, disorder


def summarize_array(arr, cut):
    t = arr["time"]
    pre = t[t < cut]
    s = {"n_total": int(len(t)), "n_presealed": int(len(pre)), "n_sealed": int(len(t) - len(pre)),
         "first_time": int(t[0]) if len(t) else None}
    if len(pre):
        yrs = pre.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int64) + 1970
        uy, cnt = np.unique(yrs, return_counts=True)
        s["bars_per_year"] = ";".join("%d:%d" % (y, c) for y, c in zip(uy.tolist(), cnt.tolist()))
        s["largest_gap_s"] = int(np.max(np.diff(pre))) if len(pre) > 1 else 0
        s["last_presealed_time"] = int(pre[-1])
    else:
        s["bars_per_year"] = ""
        s["largest_gap_s"] = ""
        s["last_presealed_time"] = None
    return s


def spread_rows_m1(arr):
    """Spread (points) statistics by calendar year and hour from the raw time axis."""
    if len(arr) == 0:
        return []
    t = np.asarray(arr["time"], dtype=np.int64)
    sp = np.asarray(arr["spread"]).astype(np.int64)
    yrs = t.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int64) + 1970
    key = (yrs - 1970) * 24 + (t // 3600) % 24
    order = np.argsort(key, kind="stable")
    ks, sps = key[order], sp[order]
    cuts = np.flatnonzero(np.diff(ks)) + 1
    starts = np.concatenate([[0], cuts])
    ends = np.concatenate([cuts, [len(ks)]])
    rows = []
    for a, b in zip(starts.tolist(), ends.tolist()):
        seg = sps[a:b]
        k = int(ks[a])
        rows.append({"year": k // 24 + 1970, "hour": k % 24, "n_bars": int(b - a),
                     "spread_min": int(seg.min()), "spread_median": float(np.median(seg)),
                     "spread_mean": float(seg.mean()), "spread_p90": float(np.percentile(seg, 90)),
                     "spread_max": int(seg.max())})
    return rows


def write_split(ctx, rec, tf, arr):
    """Split at the sealed cut and write both segments. Returns dict of file info per segment."""
    t = arr["time"]
    m = t < ctx.cut
    parts = [("presealed", arr[m], None), ("sealed", arr[~m], DIR_SEALED)]
    if rec["tier"] == "core" and tf in LOCAL_ONLY_CORE_TFS:
        pre_dir = DIR_LOCAL
    else:
        pre_dir = DIR_BULK
    parts[0] = ("presealed", parts[0][1], pre_dir)
    res = {"dest_folder": pre_dir}
    stamp = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    for seg, part, folder in parts:
        rel = "/".join([folder, "bars", tf, rec["file_name"] + ".npz"])
        absp = os.path.join(ctx.out, *rel.split("/"))
        if len(part) == 0:
            if os.path.exists(absp):
                try:
                    os.remove(absp)
                except OSError:
                    pass
            res[seg] = None
            continue
        info = barfile.save_bars(absp, part, rec["name"], tf, rec["point"], rec["digits"], seg,
                                 ctx.cut, SCRIPT_VERSION, stamp)
        info["rel"] = rel
        res[seg] = info
    return res


def make_row(rec, tf, summ, files, pages, retries, disorder, ext, added, err=""):
    row = {"symbol": rec["name"], "file_name": rec["file_name"], "tier": rec["tier"], "tf": tf,
           "status": "error" if err else "done"}
    row.update(summ)
    row["first_time_iso"] = iso(summ.get("first_time"))
    row["last_presealed_time_iso"] = iso(summ.get("last_presealed_time"))
    row.update({"pages": pages, "retries": retries, "had_disorder": disorder,
                "extended_on_second_look": ext, "second_look_added": added, "error": err,
                "dest_folder": files.get("dest_folder", "") if files else ""})
    for seg in ("presealed", "sealed"):
        f = files.get(seg) if files else None
        row[seg + "_file"] = f["rel"] if f else ""
        row[seg + "_encoding"] = f["encoding"] if f else ""
        row[seg + "_bytes"] = f["bytes"] if f else ""
        row[seg + "_sha256"] = f["sha256"] if f else ""
    return row


def unit_state(ctx, rec, tf):
    return read_json(ctx.state_path("bars", rec["file_name"], tf))


def process_bar_unit(ctx, rec, tf, patient=True):
    """Returns (ok, message)."""
    path = ctx.state_path("bars", rec["file_name"], tf)
    tf_const = getattr(mt5, "TIMEFRAME_" + tf)
    start_to = now_utc() + timedelta(days=2)
    try:
        chunks, pages, retries, note = fetch_backwards(rec["name"], tf_const, start_to, None,
                                                       "initial", patient)
        if not chunks:
            err = "no bars returned after %d request(s): %s" % (pages, note)
            row = make_row(rec, tf, {"n_total": 0, "n_presealed": 0, "n_sealed": 0,
                                     "first_time": None, "bars_per_year": "",
                                     "largest_gap_s": "", "last_presealed_time": None},
                           None, pages, retries, 0, 0, 0, ctx.scrub(err))
            row["done"] = False
            write_json(path, row)
            return False, err
        arr, disorder = assemble(chunks)
        del chunks
        summ = summarize_array(arr, ctx.cut)
        files = write_split(ctx, rec, tf, arr)
        row = make_row(rec, tf, summ, files, pages, retries, disorder, 0, 0, "")
        if rec["tier"] == "core" and tf == "M1":
            row["spread_rows"] = spread_rows_m1(arr)
        row["done"] = True
        row["second_look_done"] = False
        del arr
        write_json(path, row)
        first = row["first_time_iso"][:10]
        return True, "%s bars from %s" % (fmt_int(row["n_total"]), first)
    except Exception as e:  # noqa
        ctx.log(traceback.format_exc())
        err = "%s: %s" % (type(e).__name__, e)
        row = make_row(rec, tf, {"n_total": 0, "n_presealed": 0, "n_sealed": 0, "first_time": None,
                                 "bars_per_year": "", "largest_gap_s": "",
                                 "last_presealed_time": None},
                       None, 0, 0, 0, 0, 0, ctx.scrub(err))
        row["done"] = False
        write_json(path, row)
        return False, err


def rates_from_loaded(d):
    n = len(d["time"])
    out = np.zeros(n, dtype=RATES_DTYPE)
    for k in ("time", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        out[k] = d[k]
    return out


def second_look_unit(ctx, rec, tf):
    path = ctx.state_path("bars", rec["file_name"], tf)
    st = read_json(path)
    if not st or not st.get("done") or st.get("second_look_done"):
        return None
    if st.get("first_time") is None:
        return None
    tf_const = getattr(mt5, "TIMEFRAME_" + tf)
    first_time = int(st["first_time"])
    try:
        chunks, pages, retries, note = fetch_backwards(rec["name"], tf_const,
                                                       epoch_to_dt(first_time - 1), first_time,
                                                       "second")
        added = sum(len(c) for c in chunks)
        if added == 0:
            st["second_look_done"] = True
            st["extended_on_second_look"] = 0
            st["second_look_added"] = 0
            write_json(path, st)
            return 0
        new, dis_new = assemble(chunks)
        del chunks
        olds = []
        for seg in ("presealed", "sealed"):
            rel = st.get(seg + "_file")
            if rel:
                olds.append(rates_from_loaded(barfile.load_bars(os.path.join(ctx.out,
                                                                             *rel.split("/")))))
        full = np.concatenate([new] + olds)
        full, dis_all = finalize_array(full)
        summ = summarize_array(full, ctx.cut)
        files = write_split(ctx, rec, tf, full)
        row = make_row(rec, tf, summ, files, st.get("pages", 0) + pages,
                       st.get("retries", 0) + retries,
                       int(bool(st.get("had_disorder")) or bool(dis_new) or bool(dis_all)),
                       1, added, "")
        if rec["tier"] == "core" and tf == "M1":
            row["spread_rows"] = spread_rows_m1(full)
        row["done"] = True
        row["second_look_done"] = True
        write_json(path, row)
        return added
    except Exception as e:  # noqa
        ctx.log(traceback.format_exc())
        ctx.log("second look failed for %s %s: %s" % (rec["name"], tf, e))
        return None


def run_bar_stage(ctx, uni, tier):
    stage = tier + "_bars"
    tfs = CORE_TFS if tier == "core" else BULK_TFS
    syms = eligible(ctx, uni, tier)
    n = len(syms)
    ctx.say("== %s: %d symbols x %d timeframes ==" % (stage, n, len(tfs)))
    nfail = 0
    for i, rec in enumerate(syms, 1):
        pending = []
        for tf in tfs:
            st = unit_state(ctx, rec, tf)
            if not (st and st.get("done")):
                pending.append(tf)
        if not pending:
            ctx.say("[%s %d/%d] %s already done, skipped" % (stage, i, n, rec["name"]),
                    console=(i % 25 == 0 or n < 40))
            continue
        with SelectGuard(rec):
            for j, tf in enumerate(pending):
                ok, msg = process_bar_unit(ctx, rec, tf, patient=(j == 0))
                if ok:
                    ctx.say("[%s %d/%d] %s %s ... %s" % (stage, i, n, rec["name"], tf, msg))
                else:
                    nfail += 1
                    ctx.say("[%s %d/%d] %s %s ... FAILED (%s) - will retry on the next run"
                            % (stage, i, n, rec["name"], tf, ctx.scrub(msg)[:150]))
    # second look
    ctx.say("== %s: second look (checking whether older history has appeared) ==" % stage)
    ext = 0
    for i, rec in enumerate(syms, 1):
        todo = []
        for tf in tfs:
            st = unit_state(ctx, rec, tf)
            if st and st.get("done") and not st.get("second_look_done"):
                todo.append(tf)
        if not todo:
            continue
        with SelectGuard(rec):
            for tf in todo:
                added = second_look_unit(ctx, rec, tf)
                if added:
                    ext += 1
                    ctx.say("[%s second look %d/%d] %s %s ... %s older bars found, file rewritten"
                            % (stage, i, n, rec["name"], tf, fmt_int(added)))
    ctx.say("%s finished: %d unit(s) failed, %d extended on second look" % (stage, nfail, ext))
    return nfail


# ----------------------------------------------------------------------------------------------
# Cost stages (spread by hour from ticks)
# ----------------------------------------------------------------------------------------------
def new_bucket():
    return {"hist": Counter(), "n": 0, "days": set(), "ssum": 0, "sw": 0.0, "w": 0.0}


def accumulate_day(buckets, day_key, ticks, point, day_start, day_end):
    """Fold one day of ticks into buckets. Returns (n_in_day, n_valid, first_msc, last_msc)."""
    if ticks is None or len(ticks) == 0:
        return 0, 0, None, None
    msc = np.asarray(ticks["time_msc"]).astype(np.int64)
    inday = (msc >= day_start * 1000) & (msc < day_end * 1000)
    if not bool(inday.all()):
        ticks = ticks[inday]
        msc = msc[inday]
    n_in = int(len(ticks))
    if n_in == 0:
        return 0, 0, None, None
    first_msc, last_msc = int(msc.min()), int(msc.max())
    if n_in > 1 and not bool(np.all(np.diff(msc) >= 0)):
        order = np.argsort(msc, kind="stable")
        ticks = ticks[order]
        msc = msc[order]
    bid = np.asarray(ticks["bid"], dtype=np.float64)
    ask = np.asarray(ticks["ask"], dtype=np.float64)
    valid = (bid > 0) & (ask > 0) & np.isfinite(bid) & np.isfinite(ask)
    nv = int(valid.sum())
    if nv == 0:
        return n_in, 0, first_msc, last_msc
    bid, ask, msc_v = bid[valid], ask[valid], msc[valid]
    t = np.asarray(ticks["time"]).astype(np.int64)[valid]
    spread = np.rint((ask - bid) / point).astype(np.int64)
    key = ((t // 86400) + 3) % 7 * 24 + (t // 3600) % 24
    w = np.zeros(nv, dtype=np.float64)
    if nv > 1:
        w[:-1] = np.minimum(np.diff(msc_v) / 1000.0, TICK_WEIGHT_CAP_S)
    nb = 7 * 24
    cnt = np.bincount(key, minlength=nb)
    ssum = np.bincount(key, weights=spread.astype(np.float64), minlength=nb)
    sw = np.bincount(key, weights=spread * w, minlength=nb)
    ww = np.bincount(key, weights=w, minlength=nb)
    smin = int(spread.min())
    span = int(spread.max()) - smin + 1
    comb = key * span + (spread - smin)
    uv, uc = np.unique(comb, return_counts=True)
    for k in np.flatnonzero(cnt).tolist():
        b = buckets.setdefault(k, new_bucket())
        b["n"] += int(cnt[k])
        b["days"].add(day_key)
        b["ssum"] += int(round(float(ssum[k])))
        b["sw"] += float(sw[k])
        b["w"] += float(ww[k])
    for v, c in zip(uv.tolist(), uc.tolist()):
        k, s = divmod(v, span)
        buckets[k]["hist"][s + smin] += c
    return n_in, nv, first_msc, last_msc


def hist_quantile(pairs, pct):
    """'lower' quantile of the distribution described by sorted (value, count) pairs."""
    n = sum(c for _, c in pairs)
    idx = (pct * (n - 1)) // 100
    cum = 0
    for v, c in pairs:
        cum += c
        if cum > idx:
            return v
    return pairs[-1][0]


def process_cost_symbol(ctx, rec, ndays):
    path = ctx.state_path("costs", rec["file_name"])
    today = now_utc().replace(hour=0, minute=0, second=0, microsecond=0)
    buckets = {}
    day_rows = []
    errors = []
    total_ticks = 0
    for i in range(ndays):
        ds = today - timedelta(days=i)
        de = ds + timedelta(days=1)
        ds_e = calendar.timegm(ds.timetuple())
        de_e = ds_e + 86400
        try:
            ticks = mt5.copy_ticks_range(rec["name"], ds, de, mt5.COPY_TICKS_INFO)
        except Exception as e:  # noqa
            errors.append("%s: %s" % (ds.strftime("%Y-%m-%d"), "%s: %s" % (type(e).__name__, e)))
            continue
        if ticks is not None and getattr(getattr(ticks, "dtype", None), "names", None) is None:
            ticks = None
        n_in, nv, f_msc, l_msc = accumulate_day(buckets, ds_e // 86400, ticks, rec["point"],
                                                ds_e, de_e)
        total_ticks += n_in
        day_rows.append({"symbol": rec["name"], "day": ds.strftime("%Y-%m-%d"), "n_ticks": n_in,
                         "n_valid": nv, "first_time_msc": f_msc, "last_time_msc": l_msc})
        del ticks
    st = {"symbol": rec["name"], "file_name": rec["file_name"], "tier": rec["tier"],
          "point": rec["point"], "digits": rec["digits"], "tick_days": ndays,
          "done": not errors, "errors": [ctx.scrub(e) for e in errors[:5]],
          "total_ticks": total_ticks, "days": day_rows,
          "buckets": {str(k): {"hist": sorted([int(a), int(b)] for a, b in b_["hist"].items()),
                               "n": b_["n"], "days": sorted(b_["days"]), "ssum": b_["ssum"],
                               "sw": b_["sw"], "w": b_["w"]} for k, b_ in buckets.items()}}
    if not errors and total_ticks == 0:
        st["note"] = "no ticks returned for any day"
    write_json(path, st)
    return st


def run_cost_stage(ctx, uni, tier):
    stage = tier + "_costs"
    if ctx.args.quick:
        ndays = 2
    else:
        ndays = ctx.args.tick_days_core if tier == "core" else ctx.args.tick_days_bulk
    syms = eligible(ctx, uni, tier)
    n = len(syms)
    ctx.say("== %s: %d symbols, last %d days of ticks ==" % (stage, n, ndays))
    nfail = 0
    for i, rec in enumerate(syms, 1):
        st = read_json(ctx.state_path("costs", rec["file_name"]))
        if st and st.get("done") and st.get("tick_days") == ndays:
            ctx.say("[%s %d/%d] %s already done, skipped" % (stage, i, n, rec["name"]),
                    console=(i % 25 == 0 or n < 40))
            continue
        with SelectGuard(rec):
            try:
                st = process_cost_symbol(ctx, rec, ndays)
            except Exception as e:  # noqa
                ctx.log(traceback.format_exc())
                nfail += 1
                ctx.say("[%s %d/%d] %s ... FAILED (%s)" % (stage, i, n, rec["name"],
                                                           ctx.scrub(e)[:150]))
                continue
        if st["done"]:
            ctx.say("[%s %d/%d] %s ... %d days, %s ticks%s" % (
                stage, i, n, rec["name"], ndays, fmt_int(st["total_ticks"]),
                "  (no ticks at all)" if st.get("note") else ""))
        else:
            nfail += 1
            ctx.say("[%s %d/%d] %s ... FAILED (%s) - will retry on the next run" % (
                stage, i, n, rec["name"], "; ".join(st["errors"])[:150]))
    ctx.say("%s finished: %d symbol(s) failed" % (stage, nfail))
    return nfail


def run_tick_depth(ctx, uni):
    syms = eligible(ctx, uni, "core")
    n = len(syms)
    ctx.say("== tick_depth: %d core symbols (can be slow) ==" % n)
    start = datetime(2005, 1, 1, tzinfo=timezone.utc)
    nfail = 0
    for i, rec in enumerate(syms, 1):
        path = ctx.state_path("tickdepth", rec["file_name"])
        st = read_json(path)
        if st and st.get("done"):
            ctx.say("[tick_depth %d/%d] %s already done, skipped" % (i, n, rec["name"]),
                    console=(i % 25 == 0 or n < 40))
            continue
        row = {"symbol": rec["name"], "file_name": rec["file_name"], "first_tick_time_msc": None,
               "first_tick_iso": "", "error": "", "done": False}
        with SelectGuard(rec):
            try:
                t = mt5.copy_ticks_from(rec["name"], start, 1, mt5.COPY_TICKS_ALL)
                if t is None:
                    row["error"] = "None returned; last_error=" + last_error_text()
                elif len(t) == 0:
                    row["error"] = "no ticks available"
                    row["done"] = True
                else:
                    msc = int(t["time_msc"][0])
                    if msc // 1000 >= ctx.cut:
                        row["error"] = "first tick is inside the sealed period"
                    else:
                        row["first_tick_time_msc"] = msc
                        row["first_tick_iso"] = iso(msc // 1000)
                    row["done"] = True
            except Exception as e:  # noqa
                row["error"] = "%s: %s" % (type(e).__name__, e)
        row["error"] = ctx.scrub(row["error"])
        write_json(path, row)
        if row["done"] and not row["error"]:
            ctx.say("[tick_depth %d/%d] %s ... first tick %s" % (i, n, rec["name"],
                                                                  row["first_tick_iso"][:10]))
        else:
            if not row["done"]:
                nfail += 1
            ctx.say("[tick_depth %d/%d] %s ... %s" % (i, n, rec["name"], row["error"][:120]))
    return nfail


# ----------------------------------------------------------------------------------------------
# Specs stage
# ----------------------------------------------------------------------------------------------
def _as_dict(obj):
    try:
        return obj._asdict()
    except Exception:  # noqa
        return None


def maxbars_value():
    try:
        ti = mt5.terminal_info()
        if ti is None:
            return None
        return int(ti.maxbars)
    except Exception:  # noqa
        return None


def check_maxbars(ctx):
    """Returns True if bar stages may run."""
    v = maxbars_value()
    if v is None:
        ctx.set_warning("maxbars", "Could not read the terminal's 'Max bars in chart' setting. "
                        "Make sure it is set to Unlimited, otherwise old history will be missing.")
        return True
    if v >= MIN_MAXBARS:
        ctx.clear_warning("maxbars")
        return True
    if ctx.args.ignore_maxbars:
        ctx.set_warning("maxbars", "Max bars in chart is %s (below 5,000,000) but --ignore-maxbars "
                        "was used: the M1 history is probably CUT SHORT." % fmt_int(v))
        return True
    ctx.set_warning("maxbars", "Max bars in chart is %s (below 5,000,000): bar export was NOT "
                    "started." % fmt_int(v))
    return False


MAXBARS_HELP = """
************************************************************************
  STOP: the terminal limits the history it will hand out.
  'Max bars in chart' is too small (needs to be Unlimited).

  How to fix it (2 minutes):
    1. In MetaTrader 5 open  Tools > Options > Charts
    2. Set  'Max bars in chart'  to  Unlimited  (also 'Max bars in history')
    3. Click OK, then CLOSE MetaTrader 5 completely and start it again.
    4. Double-click run_export.bat again (it continues where it stopped).

  The specs files were written and zipped; no bar data was exported yet.
************************************************************************
"""


def specs_stage(ctx, uni):
    sm = ctx.small
    # --- account / terminal ---
    acc = None
    try:
        ai = mt5.account_info()
        acc = _as_dict(ai) if ai is not None else None
    except Exception:  # noqa
        acc = None
    if acc is None:
        ctx.set_warning("account", "account_info() returned nothing (not logged in?). account.json is empty.")
        acc_out = {}
    else:
        ctx.clear_warning("account")
        acc_out = {k: acc[k] for k in ACCOUNT_KEEP if k in acc}
    write_json(os.path.join(sm, "account.json"), acc_out)

    term = None
    try:
        ti = mt5.terminal_info()
        term = _as_dict(ti) if ti is not None else None
    except Exception:  # noqa
        term = None
    try:
        ver = mt5.version()
        ver = list(ver) if ver is not None else None
    except Exception:  # noqa
        ver = None
    term_out = {"terminal": {k: term[k] for k in TERMINAL_KEEP if k in term} if term else {},
                "mt5_version": ver, "python_version": sys.version.split()[0],
                "metatrader5_package_version": getattr(mt5, "__version__", None),
                "numpy_version": np.__version__, "script_version": SCRIPT_VERSION,
                "sealed_from_epoch": ctx.cut,
                "sealed_from_text": ctx.cut_dt.strftime("%Y-%m-%d %H:%M:%S") + " (raw server-time axis)"}
    write_json(os.path.join(sm, "terminal.json"), term_out)

    # --- server time offset ---
    ctx.say("Measuring the broker server-time offset ...")
    server_time_stage(ctx, uni)

    # --- tiers ---
    ctx.say("Symbols found: %d.  By top-level group:" % len(uni))
    for line in tier_report(uni):
        ctx.say(line)
    ncore = sum(1 for r in uni if r["tier"] == "core")
    ctx.say("Tier totals: core %d, bulk %d, custom %d, trading disabled %d" % (
        ncore, len(uni) - ncore, sum(1 for r in uni if r["custom"]),
        sum(1 for r in uni if r["trade_mode"] == 0)))

    # --- static / snapshot tables ---
    static_rows, snap_rows = [], []
    static_cols, snap_cols_seen = [], set()
    for r in uni:
        d = r["info"]
        srow = {k: v for k, v in d.items() if k not in SNAPSHOT_SET}
        srow["tier"] = r["tier"]
        srow["top_group"] = r["top_group"]
        srow["file_name"] = r["file_name"]
        static_rows.append(srow)
        for k in srow:
            if k not in static_cols:
                static_cols.append(k)
        snap = {k: d[k] for k in SNAPSHOT_FIELDS if k in d}
        snap["symbol"] = r["name"]
        snap_rows.append(snap)
        snap_cols_seen.update(snap)
    write_csv(os.path.join(sm, "symbols_static.csv"), static_cols, static_rows)
    write_json(os.path.join(sm, "symbols_static.json"), static_rows)
    snap_cols = ["symbol"] + [k for k in SNAPSHOT_FIELDS if k in snap_cols_seen]
    write_csv(os.path.join(ctx.sealed_dir, "specs_snapshot.csv"), snap_cols, snap_rows)
    atomic_write_text(os.path.join(ctx.sealed_dir, "README.txt"),
                      "Do not send this folder until asked.\n")

    calc_checks(ctx, uni)
    deals_export(ctx)
    copy_common_files(ctx)
    check_maxbars(ctx)  # records a warning; the stop itself happens in main() before a bar stage


def server_time_stage(ctx, uni):
    best = None
    best_sym = None
    n_ticks = 0

    def tick_time(name):
        try:
            t = mt5.symbol_info_tick(name)
            if t is None:
                return None
            return int(t.time)
        except Exception:  # noqa
            return None

    for r in uni:
        if r["visible"]:
            tt = tick_time(r["name"])
            if tt:
                n_ticks += 1
                if best is None or tt > best:
                    best, best_sym = tt, r["name"]
    crypto = [r for r in uni if not r["visible"] and CRYPTO_PATH_RE.search(r["path"])
              and not r["custom"]][:5]
    for r in crypto:
        with SelectGuard(r):
            tt = tick_time(r["name"])
            if not tt:
                _sleep(0.3)
                tt = tick_time(r["name"])
        if tt:
            n_ticks += 1
            if best is None or tt > best:
                best, best_sym = tt, r["name"]
    now_e = now_utc().timestamp()
    out = {"measured_utc_epoch": int(now_e), "max_tick_time_raw": best, "max_tick_symbol": best_sym,
           "symbols_with_tick": n_ticks}
    if best is None:
        out.update({"diff_seconds": None, "offset_hours": None, "reliable": False,
                    "note": "no tick time available"})
        ctx.set_warning("server_time", "Could not measure the server-time offset (no ticks).")
    else:
        diff = best - now_e
        off = round(diff / 1800.0) / 2.0
        reliable = abs(diff - off * 3600.0) <= 120
        out.update({"diff_seconds": round(diff, 1), "offset_hours": off, "reliable": bool(reliable)})
        if reliable:
            ctx.clear_warning("server_time")
        else:
            ctx.set_warning("server_time", "Server-time offset measurement is NOT reliable "
                            "(market closed / stale ticks?). Run specs again while markets are open.")
    write_json(os.path.join(ctx.small, "server_time.json"), out)
    ctx.say("Server time offset: %s hours (reliable=%s)" % (out["offset_hours"], out["reliable"]))


def calc_checks(ctx, uni):
    path = os.path.join(ctx.state, "calc_checks.json")
    st = read_json(path) or {}
    rows = st.get("rows", {})
    todo = [r for r in uni if not r["custom"] and r["trade_mode"] != 0 and r["name"] not in rows]
    ctx.say("Margin/profit calculation checks: %d symbols to do" % len(todo))
    done_now = 0
    for r in todo:
        d = r["info"]
        vol = d.get("volume_min")
        tick_size = d.get("trade_tick_size")
        row = {"symbol": r["name"], "volume_min": vol, "ask": None, "tick_size": tick_size,
               "price_close": None, "margin": None, "profit": None, "note": ""}
        with SelectGuard(r):
            ask = None
            for k in range(CALC_TICK_TRIES):
                try:
                    t = mt5.symbol_info_tick(r["name"])
                    if t is not None and float(t.ask) > 0:
                        ask = float(t.ask)
                        break
                except Exception:  # noqa
                    pass
                _sleep(CALC_TICK_SLEEP)
            row["ask"] = ask
            if ask is None or not vol or not tick_size:
                row["note"] = "no usable tick or specs"
            else:
                row["price_close"] = ask + float(tick_size)
                try:
                    row["margin"] = mt5.order_calc_margin(mt5.ORDER_TYPE_BUY, r["name"], vol, ask)
                    if row["margin"] is None:
                        row["note"] = "margin None " + last_error_text()
                except Exception as e:  # noqa
                    row["note"] = "margin error %s" % type(e).__name__
                try:
                    row["profit"] = mt5.order_calc_profit(mt5.ORDER_TYPE_BUY, r["name"], vol, ask,
                                                          row["price_close"])
                    if row["profit"] is None:
                        row["note"] += " profit None " + last_error_text()
                except Exception as e:  # noqa
                    row["note"] += " profit error %s" % type(e).__name__
        row["note"] = ctx.scrub(row["note"]).strip()
        rows[r["name"]] = row
        done_now += 1
        if done_now % 50 == 0:
            write_json(path, {"rows": rows})
    write_json(path, {"rows": rows})
    cols = ["symbol", "volume_min", "ask", "tick_size", "price_close", "margin", "profit", "note"]
    ordered = [rows[r["name"]] for r in uni if r["name"] in rows]
    write_csv(os.path.join(ctx.sealed_dir, "calc_checks.csv"), cols, ordered)


def deals_export(ctx):
    cols = ["time", "symbol", "type", "entry", "volume", "commission", "fee", "swap", "price"]
    rows = []
    try:
        deals = mt5.history_deals_get(datetime(2015, 1, 1, tzinfo=timezone.utc),
                                      now_utc() + timedelta(days=2))
    except Exception as e:  # noqa
        deals = None
        ctx.log("history_deals_get raised %s" % e)
    if deals:
        for d in deals:
            sym = getattr(d, "symbol", "")
            if not sym:
                continue  # balance/credit operations: not wanted
            tm = int(getattr(d, "time", 0))
            rows.append({"time": tm, "symbol": sym, "type": getattr(d, "type", ""),
                         "entry": getattr(d, "entry", ""), "volume": getattr(d, "volume", ""),
                         "commission": getattr(d, "commission", ""), "fee": getattr(d, "fee", ""),
                         "swap": getattr(d, "swap", ""),
                         "price": "" if tm >= ctx.cut else getattr(d, "price", "")})
    write_csv(os.path.join(ctx.small, "deals_costs.csv"), cols, rows)
    if rows:
        ctx.clear_warning("deals")
        ctx.say("Deal history: %d deals written (for commission measurement)." % len(rows))
    else:
        ctx.set_warning("deals", "No deals found in the account history: deals_costs.csv has only "
                        "a header. Commission cannot be measured until some trades exist.")
        ctx.say("Deal history: no deals found (header-only file written).")


def copy_common_files(ctx):
    cdp = None
    try:
        cdp = mt5.terminal_info().commondata_path
    except Exception:  # noqa
        cdp = None
    found_s = False
    if cdp:
        for src_name, dst_name, key in (("mt5bot_sessions.csv", "sessions.csv", "sessions"),
                                        ("mt5bot_margin_rates.csv", "margin_rates.csv",
                                         "margin_rates")):
            src = os.path.join(cdp, "Files", src_name)
            if os.path.isfile(src):
                try:
                    shutil.copyfile(src, os.path.join(ctx.small, dst_name + ".tmp"))
                    os.replace(os.path.join(ctx.small, dst_name + ".tmp"),
                               os.path.join(ctx.small, dst_name))
                    ctx.clear_warning(key)
                    ctx.say("Copied %s -> %s" % (src_name, dst_name))
                    if key == "sessions":
                        found_s = True
                    continue
                except OSError as e:
                    ctx.log("copy failed: %s" % e)
            ctx.set_warning(key, "%s not found: run the MQL5 script ExportSessions in MetaTrader "
                            "first (see README), then run the specs stage again." % src_name)
    else:
        ctx.set_warning("sessions", "Terminal common-data folder unknown: sessions file not copied.")
        ctx.set_warning("margin_rates", "Terminal common-data folder unknown: margin rates file "
                        "not copied.")
    return found_s


# ----------------------------------------------------------------------------------------------
# Derived outputs, manifest, summary, zip
# ----------------------------------------------------------------------------------------------
def rebuild_outputs(ctx):
    sm = ctx.small
    bars = ctx.collect_state("bars")
    if bars:
        bars.sort(key=lambda r: (r.get("tier", ""), r.get("symbol", ""),
                                 CORE_TFS.index(r["tf"]) if r.get("tf") in CORE_TFS else 99))
        write_csv(os.path.join(sm, "inventory_bars.csv"), INV_COLS, bars)
        spread_rows = []
        for b in bars:
            for s in b.get("spread_rows", []) or []:
                spread_rows.append([b["symbol"], s["year"], s["hour"], s["n_bars"],
                                    s["spread_min"], s["spread_median"], s["spread_mean"],
                                    s["spread_p90"], s["spread_max"]])
        if spread_rows:
            write_csv(os.path.join(sm, "spread_by_year_hour_m1.csv"),
                      ["symbol", "year", "hour", "n_bars", "spread_min", "spread_median",
                       "spread_mean", "spread_p90", "spread_max"], spread_rows)
    costs = [c for c in ctx.collect_state("costs") if c.get("done")]
    if costs:
        costs.sort(key=lambda c: (c.get("tier", ""), c["symbol"]))
        rows, drows = [], []
        for c in costs:
            for k in sorted(c["buckets"], key=int):
                b = c["buckets"][k]
                pairs = [(int(a), int(n)) for a, n in b["hist"]]
                n = b["n"]
                k = int(k)
                rows.append([c["symbol"], k // 24, k % 24, n, len(b["days"]), pairs[0][0],
                             hist_quantile(pairs, 25), hist_quantile(pairs, 50),
                             hist_quantile(pairs, 75), hist_quantile(pairs, 90),
                             hist_quantile(pairs, 99), pairs[-1][0],
                             b["ssum"] / float(n), (b["sw"] / b["w"]) if b["w"] > 0 else None,
                             c["point"], c["digits"]])
            for d in c["days"]:
                drows.append([d["symbol"], d["day"], d["n_ticks"], d["n_valid"],
                              d["first_time_msc"], d["last_time_msc"]])
        write_csv(os.path.join(sm, "spread_by_hour_ticks.csv"),
                  ["symbol", "weekday", "hour", "n_ticks", "n_days", "spread_min", "p25", "median",
                   "p75", "p90", "p99", "max", "mean_tickweighted", "mean_timeweighted", "point",
                   "digits"], rows)
        write_csv(os.path.join(sm, "ticks_by_day.csv"),
                  ["symbol", "day", "n_ticks", "n_valid", "first_time_msc", "last_time_msc"], drows)
    depth = ctx.collect_state("tickdepth")
    if depth:
        write_csv(os.path.join(sm, "tick_depth.csv"),
                  ["symbol", "first_tick_time_msc", "first_tick_iso", "error"], depth)
    return bars, costs, depth


def write_manifest(ctx, bars):
    rows = []
    for b in bars:
        if not b.get("done"):
            continue
        for seg in ("presealed", "sealed"):
            rel = b.get(seg + "_file")
            if not rel:
                continue
            if not os.path.isfile(os.path.join(ctx.out, *rel.split("/"))):
                ctx.log("manifest: file listed in state is missing on disk: " + rel)
                continue
            rows.append([rel, b[seg + "_bytes"], b[seg + "_sha256"]])
    skip_top = {"bars"}
    for root, dirs, files in os.walk(ctx.sealed_dir):
        if root == ctx.sealed_dir:
            dirs[:] = [d for d in dirs if d not in skip_top]
        for f in files:
            if f.endswith(".tmp"):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, ctx.out).replace(os.sep, "/")
            rows.append([rel, os.path.getsize(p), barfile.sha256_file(p)])
    for f in sorted(os.listdir(ctx.small)):
        p = os.path.join(ctx.small, f)
        if (not os.path.isfile(p) or f.endswith(".zip") or f.endswith(".tmp")
                or f in ("manifest.csv", "export_log.txt")):
            continue
        rows.append([DIR_SMALL + "/" + f, os.path.getsize(p), barfile.sha256_file(p)])
    rows.sort(key=lambda r: r[0])
    write_csv(os.path.join(ctx.small, "manifest.csv"), ["path", "bytes", "sha256"], rows)
    return len(rows)


def folder_size(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def write_summary(ctx, stage, uni, bars, costs, depth, completed):
    L = []
    L.append("MT5 EXPORT SUMMARY   (%s UTC, %s)" % (now_utc().strftime("%Y-%m-%d %H:%M"),
                                                     SCRIPT_VERSION))
    L.append("")
    done_stages = [s for s in STAGES if read_json(ctx.state_path("stage", s))]
    todo_stages = [s for s in STAGES if s not in done_stages]
    L.append("Stage just run: %s (%s)" % (stage, "completed" if completed else "stopped early"))
    L.append("Stages finished so far: %s" % (", ".join(done_stages) or "none"))
    L.append("Stages still to do:     %s" % (", ".join(todo_stages) or "none"))
    L.append("")
    if uni:
        L.append("Symbols on the server: %d  (core %d, bulk %d, custom %d, trading disabled %d)" % (
            len(uni), sum(1 for r in uni if r["tier"] == "core"),
            sum(1 for r in uni if r["tier"] == "bulk"), sum(1 for r in uni if r["custom"]),
            sum(1 for r in uni if r["trade_mode"] == 0)))
    ok_b = [b for b in bars if b.get("done")]
    bad_b = [b for b in bars if not b.get("done")]
    L.append("Bar files: %d symbol/timeframe units finished, %d failed, %s bars in total "
             "(%s before the sealed cut, %s sealed)." % (
                 len(ok_b), len(bad_b), fmt_int(sum(b.get("n_total", 0) for b in ok_b)),
                 fmt_int(sum(b.get("n_presealed", 0) for b in ok_b)),
                 fmt_int(sum(b.get("n_sealed", 0) for b in ok_b))))
    ext = [b for b in ok_b if b.get("extended_on_second_look")]
    fb = [b for b in ok_b if "float64" in (b.get("presealed_encoding"), b.get("sealed_encoding"))]
    dis = [b for b in ok_b if b.get("had_disorder")]
    L.append("  extended on second look: %d,  stored as float64 (not integer points): %d,  "
             "needed re-ordering: %d" % (len(ext), len(fb), len(dis)))
    all_c = ctx.collect_state("costs")
    L.append("Tick cost files: %d symbols finished, %d failed." % (
        sum(1 for c in all_c if c.get("done")), sum(1 for c in all_c if not c.get("done"))))
    L.append("Tick depth: %d symbols recorded." % len(depth))
    L.append("")
    warn = dict(ctx.warnings)
    L.append("WARNINGS:" if warn else "Warnings: none")
    for k in sorted(warn):
        L.append("  - [%s] %s" % (k, warn[k]))
    L.append("")
    L.append("STILL MISSING / FAILED (they are retried automatically on the next run):")
    miss = ["bars %s %s: %s" % (b.get("symbol"), b.get("tf"), (b.get("error") or "")[:100])
            for b in bad_b]
    miss += ["costs %s: %s" % (c.get("symbol"), "; ".join(c.get("errors", []))[:100])
             for c in all_c if not c.get("done")]
    if todo_stages:
        miss.append("stages not yet run: " + ", ".join(todo_stages))
    if not miss:
        L.append("  nothing")
    for m in miss[:40]:
        L.append("  - " + ctx.scrub(m))
    if len(miss) > 40:
        L.append("  ... and %d more (see inventory_bars.csv / export_log.txt)" % (len(miss) - 40))
    L.append("")
    L.append("Folder sizes:")
    for d in (DIR_SMALL, DIR_BULK, DIR_LOCAL, DIR_SEALED):
        L.append("  %-24s %s" % (d, human_bytes(folder_size(os.path.join(ctx.out, d)))))
    atomic_write_text(os.path.join(ctx.small, "summary.txt"), "\n".join(L) + "\n")


def make_zip(ctx):
    name = "mt5_small_%s.zip" % datetime.now().strftime("%Y%m%d")
    final = os.path.join(ctx.small, name)
    tmp = final + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(ctx.small):
            for f in sorted(files):
                if f.endswith(".zip") or f.endswith(".tmp"):
                    continue
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, ctx.small).replace(os.sep, "/"))
    os.replace(tmp, final)
    for f in os.listdir(ctx.small):  # keep exactly one zip (a run can span midnight)
        if f.startswith("mt5_small_") and f.endswith(".zip") and f != name:
            try:
                os.remove(os.path.join(ctx.small, f))
            except OSError:
                pass
    return final


def finish_stage(ctx, stage, uni, completed=True):
    if completed:
        write_json(ctx.state_path("stage", stage), {"stage": stage, "finished_utc":
                                                    now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")})
    bars, costs, depth = rebuild_outputs(ctx)
    ctx.log("stage %s ended (completed=%s)" % (stage, completed))
    write_summary(ctx, stage, uni, bars, costs, depth, completed)
    n = write_manifest(ctx, bars)
    ctx.log("manifest written: %d files" % n)
    if ctx.args.no_zip:
        ctx.say("(zip skipped: --no-zip)")
        return None
    z = make_zip(ctx)
    ctx.say("Small-files zip updated: %s" % os.path.basename(z))
    return z


# ----------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------
def parse_args(argv):
    p = argparse.ArgumentParser(description="Read-only MetaTrader 5 data export (Phase 1).")
    p.add_argument("--out", default=r"C:\mt5_bot_data")
    p.add_argument("--stages", default=",".join(STAGES))
    p.add_argument("--terminal-path", default=None, help="full path of terminal64.exe")
    p.add_argument("--symbols", default=None, help="comma list: restrict bar/cost/tick stages")
    p.add_argument("--quick", action="store_true")
    p.add_argument("--tick-days-core", type=int, default=40)
    p.add_argument("--tick-days-bulk", type=int, default=10)
    p.add_argument("--sealed-from", default="2025-12-01")
    p.add_argument("--ignore-maxbars", action="store_true")
    p.add_argument("--no-zip", action="store_true")
    p.add_argument("--end-wait", type=float, default=None,
                   help="seconds to wait between end-of-history retries (default 3)")
    a = p.parse_args(argv)
    a.symbols = [s.strip() for s in a.symbols.split(",") if s.strip()] if a.symbols else None
    req = [s.strip() for s in a.stages.split(",") if s.strip()]
    bad = [s for s in req if s not in STAGES]
    if bad:
        p.error("unknown stage(s): %s (valid: %s)" % (",".join(bad), ",".join(STAGES)))
    a.stage_list = [s for s in STAGES if s in req]
    return a


def main(argv=None):
    global mt5, SLEEP_LATER
    args = parse_args(argv)
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:  # noqa
        pass
    if args.end_wait is not None:
        SLEEP_LATER = max(0.0, args.end_wait)
    try:
        import MetaTrader5 as _mt5
        mt5 = _mt5
    except ImportError:
        print("The Python package 'MetaTrader5' is not installed. Please double-click "
              "run_export.bat (it installs it), or run:  pip install MetaTrader5 numpy")
        return 2
    try:
        ctx = Ctx(args)
    except Exception as e:  # noqa
        print("Cannot create the output folder: %s" % e)
        return 2
    cfg_path = os.path.join(ctx.state, "config.json")
    old_cfg = read_json(cfg_path)
    if old_cfg and old_cfg.get("sealed_from_epoch") != ctx.cut and ctx.collect_state("bars"):
        print("This output folder already holds bar files made with a different --sealed-from "
              "date (%s). Mixing two cut dates would corrupt the data split. Use the same date, "
              "or a new --out folder." % iso(old_cfg.get("sealed_from_epoch")))
        return 2
    write_json(cfg_path, {"sealed_from_epoch": ctx.cut, "script_version": SCRIPT_VERSION})
    ctx.say("MT5 export %s" % SCRIPT_VERSION)
    ctx.say("Output folder: %s" % ctx.out, to_log=False)  # paths are never written to files
    ctx.say("Stages: %s%s" % (",".join(args.stage_list), "   [QUICK TEST MODE]" if args.quick else ""))
    ctx.say("Sealed cut (raw server time): %s" % ctx.cut_dt.strftime("%Y-%m-%d %H:%M:%S"))

    init_ok, init_err = False, None
    try:
        init_ok = mt5.initialize(path=args.terminal_path) if args.terminal_path else mt5.initialize()
    except Exception as e:  # noqa
        init_err = "%s: %s" % (type(e).__name__, e)
    if not init_ok:
        ctx.say("")
        ctx.say("COULD NOT CONNECT TO METATRADER 5.")
        ctx.say("  Details: %s" % ctx.scrub(init_err or last_error_text()))
        ctx.say("  What to do: 1) start MetaTrader 5 and log in to the Pepperstone account,")
        ctx.say("              2) wait until prices are moving, 3) run this again.")
        ctx.say("  If you have several MT5 installs, give the path of the right one with")
        ctx.say("  --terminal-path \"C:\\...\\terminal64.exe\".")
        return 2

    zip_path = None
    uni = None
    try:
        uni = build_universe()
        if uni is None:
            ctx.say("The terminal returned no symbols. Open the Market Watch window, wait a minute "
                    "and try again. Last error: %s" % last_error_text())
            return 4
        for stage in args.stage_list:
            if stage in BAR_STAGES and not check_maxbars(ctx):
                ctx.say(MAXBARS_HELP)
                zip_path = finish_stage(ctx, stage, uni, completed=False) or zip_path
                ctx.exit_code = 3
                break
            ctx.say("")
            ctx.say("######## stage: %s ########" % stage)
            completed = True
            try:
                if stage == "specs":
                    specs_stage(ctx, uni)
                elif stage == "core_bars":
                    run_bar_stage(ctx, uni, "core")
                elif stage == "bulk_bars":
                    run_bar_stage(ctx, uni, "bulk")
                elif stage == "core_costs":
                    run_cost_stage(ctx, uni, "core")
                elif stage == "bulk_costs":
                    run_cost_stage(ctx, uni, "bulk")
                elif stage == "tick_depth":
                    run_tick_depth(ctx, uni)
            except Exception as e:  # noqa
                completed = False
                ctx.log(traceback.format_exc())
                ctx.say("Stage %s hit an unexpected problem: %s: %s" % (stage, type(e).__name__,
                                                                         ctx.scrub(e)))
                ctx.say("The run continues with the next stage; rerun later to retry.")
                ctx.stage_errors.append(stage)
                if ctx.exit_code == 0:
                    ctx.exit_code = 1
            zip_path = finish_stage(ctx, stage, uni, completed=completed) or zip_path
    except KeyboardInterrupt:
        ctx.say("")
        ctx.say("Interrupted (Ctrl+C). Nothing is damaged. Run the same command again to continue.")
        return 130
    finally:
        try:
            mt5.shutdown()
        except Exception:  # noqa
            pass
    ctx.say("")
    ctx.say("=" * 64)
    n_bad = (sum(1 for b in ctx.collect_state("bars") if not b.get("done")) +
             sum(1 for c in ctx.collect_state("costs") if not c.get("done")) +
             sum(1 for c in ctx.collect_state("tickdepth") if not c.get("done")))
    if ctx.exit_code == 3:
        ctx.say("STOPPED EARLY (see the instructions above).")
    else:
        ctx.say("DONE." if ctx.exit_code == 0 else "FINISHED WITH PROBLEMS (see summary.txt).")
    if n_bad and ctx.exit_code != 3:
        ctx.say("%d item(s) could not be exported (listed in summary.txt). They are retried "
                "automatically if you run this again." % n_bad)
    if zip_path:
        ctx.say("Please send me this one file:")
        ctx.say("    %s" % zip_path, to_log=False)
    ctx.say("Do NOT send the folders 3_keep_local or 4_SEALED_do_not_send.")
    ctx.say("(2_send_bulk is big: I will tell you separately how to send it.)")
    ctx.say("=" * 64)
    return ctx.exit_code


if __name__ == "__main__":
    sys.exit(main())
