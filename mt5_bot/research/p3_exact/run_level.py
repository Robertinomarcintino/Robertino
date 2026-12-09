# -*- coding: utf-8 -*-
"""Runner of one level of the exact-indicator track (PLAN 11.6): a frozen unit list -> one row per unit and zone, the classified units' full statistics, the luck expectation.

    python -m research.p3_exact.run_level --units LIST.json --sha256 HEX [--period discovery|exact] [--addendum-id ID] [--run-id ID | --run-prefix P3] [--n-sets 1000] [--include-financing]
                                          [--workers N] [--smoke DIR]
    python -m research.p3_exact.run_level --units LIST.json --sha256 HEX --rehearse DIR          (technical rehearsal, discovery only, no trade simulated)

* Round four. Luck (F1): every unit's benchmark sets run through the unit's OWN exit frame with the same kernel (luck.benchmark_frame; signal_close units; next_open units keep the earlier benchmark). ``--n-sets``
  stays 1,000 by default. ``--luck-share Q`` (F5): the benchmark is computed only for the units whose SHA-256 of the unit id falls in the lowest share Q, plus every classified unit; expected by luck = sum over the
  sample / Q with a 90% range. G1: the per-unit tables (zone rows, summary, luck, timing) are written compressed, in one or several ``<name>.partNNN.csv.gz`` files cut by ``--merged-max-mb``
  (``read_merged`` reads them). G2: the per-trade file is, as in the main copy, the FULL file ``tables/trades_all_units.csv.gz`` with every trade of every unit (the audits read it); only with the explicit option ``--classified-trades-only`` (off by default)
  it holds the classified units only (``tables/trades_classified_units.csv.gz``); ``python -m research.p3_exact.rerun_unit`` recomputes any unit.
  G3: the registry rows are the compact table (``COMPACT_REG_COLS``). G4: ``--big-root DIR`` puts the bulky tables and the part files under DIR/<run_id>/; runs/<run_id>/ keeps run.json, summary.txt, the
  classified units' tables and ``big_files.json`` (size and SHA-256 of every file under the big root).

* Real size (round three). The units are processed in GROUPS (instrument, bar size, higher bar size), groups in sorted order. After a group its rows are written to ``runs/<run_id>/parts/`` (one
  gz CSV per table kind, temporary name then rename; a ``<group>.done.json`` record is written last with the list SHA-256, the group key, the unit ids, the code hashes of the run and the SHA-256 of
  each part), then the chart, the indicator cache and the trades are freed. The final tables are merged from the parts in sorted group order, so they do not depend on the order of completion.
  ``--workers N`` runs the groups in N processes (spawned, each with its own numba cache folder ``<run>/numba_cache/w<k>``). The same command with the same ``--run-id`` continues an unfinished run:
  groups whose done record and part files check out are reused; a different list hash, data hash, setting or code hash refuses (then only a new run ID is possible).
  Timings are in tables/unit_seconds.csv (the only table that is not reproducible byte for byte).

* The list's SHA-256 (of the file's bytes) must equal --sha256, else nothing runs.
* Before any unit runs: every instrument and bar size of the list is checked with research/p3_videoset_c/pipeline.affordable; one "not affordable" refuses the whole list (NotAffordable names them all).
* Data only through data.prepare (the earlier tracks' loaders). Period ``discovery``: discovery bars. Period ``exact`` (zones 1 to 3, PLAN 11.2 / D-138): needs ``--addendum-id``; the runner reads the
  gate's marker ``exact_open_<id>.json`` (written by ``python -m tester.gate open-exact``), refuses a list whose SHA-256 is not the marker's, appends the start (time, list hash, run ID) to
  ``exact_starts_<id>.jsonl`` beside the markers, runs, writes the tables, and only then writes ``exact_spent_<id>.json`` through gate.spend_exact. A crash leaves the marker open and the start recorded;
  a spent marker refuses any further run (one list, one run). There is NO command-line option for the marker folder, and ``--smoke`` cannot be combined with period ``exact``.
* Writes under runs/<run_id>/: run record run.json (run ID, data hash, cost model version, code hashes, list hash, trade file SHA-256), tables/*.csv with the run footer, one compressed per-trade file
  tables/trades_all_units.csv.gz, summary.txt (one screen). A REAL run (not --smoke) also writes one registry row per unit, ``reports/registry_p3_exact_<run_id>.csv.gz`` (columns of
  research/p3_videoset_c/runcommon.REG_COLS, rows by p3_videoset_c/pipeline.registry_row); in smoke mode the file goes to DIR next to runs/. It writes no log line (that is the lead's).
  ``--smoke DIR`` writes everything under DIR and registers nothing in the real registry (as research/p3_videoset_c).
* Every unit that fails (bad data, missing key, volume missing) is written to tables/unit_errors.csv and the run goes on (rule 7).
"""
from __future__ import annotations

import argparse
import calendar
import dataclasses
import datetime as _dt
import gzip
import hashlib
import io
import json
import multiprocessing as mp
import os
import re
import sys
import time
import zlib
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_videoset import pipeline as PL0  # noqa: E402
from tester import gate as G  # noqa: E402

from . import data as DATA  # noqa: E402
from . import engine as E  # noqa: E402
from . import luck as LK  # noqa: E402
from . import stats as ST  # noqa: E402
from . import units as U  # noqa: E402
from . import zones as Z  # noqa: E402

SCRIPT = "research/p3_exact/run_level.py"
REGISTRY_PREFIX = "registry_p3_exact_"
PERIOD_LABEL = "zones123:%s"


class NotAffordable(RuntimeError):
    """The list names an instrument and bar size that the programme's own affordability flag marks as not affordable (PLAN section 5)."""


class ExactRefused(RuntimeError):
    """The period 'exact' may not run with these arguments (no addendum id, wrong list, smoke on the real data, spent marker)."""


def affordable_flag(symbol: str, tf: str):
    """research/p3_videoset_c/pipeline.affordable: True / False. M15 has no flag of its own: an M15 unit takes the H1 flag of its instrument (LEAD'S value, round three C7). None = the symbol is not in
    the universe (the unit then fails on its own, per unit) or the table has no flag for the bar size."""
    from research.p3_videoset_c import pipeline as VC
    try:
        return VC.affordable(symbol, "H1" if tf == "M15" else tf)
    except KeyError:
        return None


def check_affordable(units, flag=None) -> list:
    """Every (instrument, bar size) of the list, the higher timeframe included. Returns the not-affordable ones as a sorted list of (symbol, tf); raises NotAffordable naming all of them."""
    flag = flag or affordable_flag
    seen = sorted({(u.instrument, tf) for u in units for tf in ((u.tf, u.htf) if u.htf else (u.tf,))})
    bad = [(s, tf) for s, tf in seen if flag(s, tf) is False]
    if bad:
        raise NotAffordable("not affordable (PLAN section 5), the whole list is refused: " + ", ".join("%s %s" % x for x in bad))
    return bad


def _trade_frame(unit, run, chart, fin_r=None) -> pd.DataFrame:
    """Every taken trade of one unit (base case): bar times of signal, entry and exit, side, fill, exit price, stop distance, R before and after commission, exit reason, zone.
    ``fin_r`` (only with --include-financing; the array ``_financing`` returned for these trades, the one ``stats.net_r`` subtracts): appended as the LAST column ``financing_r`` (NaN where not computable).
    None (the default): the columns are as before."""
    from . import kernel as K
    tr = run.trades
    n = len(tr["r"])
    if n == 0:
        return pd.DataFrame()
    t = np.asarray(chart.t, np.int64)
    dist = np.asarray(tr["dist"], np.float64)
    r_after = np.asarray(tr["r"], np.float64)
    df = pd.DataFrame({"unit_id": unit.unit_id, "t_signal": t[tr["sig_i"]], "t_entry": np.asarray(tr["t_entry"], np.int64), "t_exit": np.asarray(tr["t_exit"], np.int64), "side": np.asarray(tr["side"], np.int64), "fill": tr["fill"],
                         "exit_price": tr["exit_px"], "stop_distance": dist, "r_before_commission": r_after + float(chart.comm) / dist, "r_after_commission": r_after,
                         "exit_reason": [K.REASONS.get(int(x), str(int(x))) for x in tr["reason"]], "zone": np.asarray(tr["zone"], np.int64),
                         "next_open_worse_r": np.asarray(tr["next_open_worse_r"], np.float64)})
    if fin_r is not None:
        f = np.asarray(fin_r, np.float64)
        if len(f) != n:
            raise ValueError("financing has %d values for %d trades" % (len(f), n))
        df["financing_r"] = f
    return df


FROM_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class FromDateRefused(ValueError):
    """--from is not a date written YYYY-MM-DD."""


class NoCandlesAfterFrom(RuntimeError):
    """A chart has no candle left on or after the --from date (the unit becomes an error row)."""


def from_date_ts(from_date) -> int:
    """Epoch seconds of 00:00 UTC of ``from_date`` (a string YYYY-MM-DD, nothing else). Raises FromDateRefused."""
    if not isinstance(from_date, str) or not FROM_DATE_RE.match(from_date):
        raise FromDateRefused("--from must be a UTC date written YYYY-MM-DD, got %r" % (from_date,))
    try:
        d = _dt.datetime.strptime(from_date, "%Y-%m-%d")
    except ValueError:
        raise FromDateRefused("--from %r is not a real calendar date (YYYY-MM-DD)" % (from_date,))
    return int(calendar.timegm(d.timetuple()))


def cut_chart(chart, from_ts: int):
    """Every candle whose open time is before ``from_ts`` is dropped: EVERY per-candle array of the ChartData (every dataclass field that is an array with one value per candle: t, o, h, l, c, sp, ok, v, slip,
    sp_c, ok_c, slip_c; found by field, so none is missed) is sliced the same way; scalar fields (symbol, tf, comm, track, key) are kept. Returns a new ChartData; the input is not changed."""
    t = np.asarray(chart.t, np.int64)
    keep = t >= int(from_ts)
    n = len(t)
    kw = {}
    for f in dataclasses.fields(chart):
        val = getattr(chart, f.name)
        if isinstance(val, np.ndarray) and val.ndim >= 1 and len(val) == n:
            kw[f.name] = val[keep]
    return dataclasses.replace(chart, **kw)


def cutting_loader(loader, from_ts):
    """The unit loader seen through the --from cut (also for the higher bar size chart of a unit). A chart with no candle left raises NoCandlesAfterFrom. from_ts None: the loader itself."""
    if from_ts is None:
        return loader

    def load(symbol, tf, period):
        ch = cut_chart(loader(symbol, tf, period), from_ts)
        if len(ch.t) == 0:
            raise NoCandlesAfterFrom("%s %s (%s): no candle on or after %s 00:00 UTC" % (symbol, tf, period, dl.epoch_text(int(from_ts), True)[:10]))
        return ch
    return load


def luck_fraction_of(unit_id: str) -> float:
    """F5: the unit's place in [0, 1): the SHA-256 of the unit id read as a number, divided by 2^256 (it depends on nothing but the id, so it is the same in every run and with any number of workers)."""
    return int(hashlib.sha256(unit_id.encode("utf-8")).hexdigest(), 16) / float(1 << 256)


def in_luck_sample(unit_id: str, share: float) -> bool:
    """F5: a unit is in the luck sample when its place is in the lowest share Q (Q = 1: every unit)."""
    return share >= 1.0 or luck_fraction_of(unit_id) < share


def luck_estimate(p_sample: list, share: float, n_units_run: int) -> dict:
    """F5: expected by luck for the list = (sum of the counted per-unit chances over the sampled units) / Q. 90% range: the sampled units are a simple random sample (their place is the hash of the id) of the
    ``n_units_run`` units that ran; with n sampled, mean p-bar and sample variance s2 of their chances, the standard error of the estimated total N x p-bar is N x sqrt((1 - n / N) x s2 / n); the range is the
    estimate +/- 1.645 standard errors, cut at 0. With Q = 1 every unit is sampled, n = N, the standard error is 0 and the estimate is the plain sum."""
    n = len(p_sample)
    tot = float(sum(p_sample))
    est = tot / share if share > 0 else float("nan")
    if n >= 2 and n_units_run > n:
        N = float(n_units_run)
        se = N * float(np.sqrt((1.0 - n / N) * float(np.var(np.asarray(p_sample, np.float64), ddof=1)) / n))
    else:
        se = 0.0
    return {"estimate": est, "se": se, "lo90": max(0.0, est - 1.645 * se), "hi90": est + 1.645 * se, "n_sampled": n}


COMPACT_REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe", "direction", "period", "data_hash", "cost_model", "n_trades", "passes_gates"]


def registry_rows(units, summary_by_unit: dict, r_by_unit: dict, run_id: str, dh: str, date: str, period: str, compact: bool = False) -> pd.DataFrame:
    """R2 (round six): by default the registry in the main copy's FULL format (runcommon.REG_COLS, built as at c4353a8 by p3_videoset_c/pipeline.registry_row, with the fields that name the earlier track
    replaced). The compact table of G3 only with ``compact=True`` (option ``--compact-registry``, off by default).
    G3 compact table: the COMPACT registry table, one row per unit of the list (every unit counts in N, also one that failed: n_trades empty, passes_gates empty). Columns kept: variant_id (= unit id), run_id, date,
    phase, family, rules_hash (the unit's), instrument_group (the instrument), timeframe, direction (the unit's sides), period, data_hash, cost_model, n_trades, passes_gates (= classified, zones 1 to 3
    together). Left out against runcommon.REG_COLS (all empty or recomputable from the per-trade file of a classified unit): win_rate, profit_factor, reward_risk, max_dd_pct, ann_return_pct,
    profitable_months_pct, score. The rows the gate counts for N (one per unit) are all there."""
    if not compact:
        from research.p3_videoset_c import pipeline as VC
        from research.p3_videoset_c import runcommon as RC
        rows = []
        for u in units:
            r = r_by_unit.get(u.unit_id)
            row = VC.registry_row({"variant_id": u.unit_id}, {"r": r if r is not None else np.zeros(0)}, run_id, dh or "no-manifest", date, u.instrument, u.tf)
            row.update({"family": "p3_exact", "rules_hash": u.rules_hash, "direction": u.exit["sides"], "period": PERIOD_LABEL % period, "cost_model": dl.COST_MODEL,
                        "passes_gates": "" if u.unit_id not in summary_by_unit else bool(summary_by_unit[u.unit_id]["classified"])})
            if r is None:
                row.update({"n_trades": "", "win_rate": "", "profit_factor": "", "reward_risk": ""})
            rows.append(row)
        df = pd.DataFrame(rows, columns=RC.REG_COLS)
        assert df["variant_id"].is_unique
        return df
    rows = []
    for u in units:
        sm = summary_by_unit.get(u.unit_id)
        rows.append({"variant_id": u.unit_id, "run_id": run_id, "date": date, "phase": "3", "family": "p3_exact", "rules_hash": u.rules_hash, "instrument_group": u.instrument, "timeframe": u.tf,
                     "direction": u.exit["sides"], "period": PERIOD_LABEL % period, "data_hash": (dh or "no-manifest")[:16], "cost_model": dl.COST_MODEL,
                     "n_trades": "" if sm is None else int(sm["trades_total"]), "passes_gates": "" if sm is None else bool(sm["classified"])})
    df = pd.DataFrame(rows, columns=COMPACT_REG_COLS)
    assert df["variant_id"].is_unique
    return df


def write_registry(df: pd.DataFrame, path: Path) -> str:
    """gz CSV as the newest earlier track writes it (reg_df.to_csv(..., compression='gzip')); exclusive: an existing file is never overwritten."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError("%s exists: registry rows of a run are written once" % path)
    buf = io.BytesIO()                                                       # the same gzip CSV, with no time stamp in the header (byte-identical for equal rows)
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(df.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    path.write_bytes(buf.getvalue())
    return str(path)


def summary_text(notes: dict, run_id: str, period: str, list_sha: str, trades_sha: str, registry_path) -> str:
    """The one-screen summary (fewer than 30 lines)."""
    n = notes
    head = "run %s   period %s   smoke %s   workers %s" % (run_id, period, n["smoke"], n.get("workers", 1))
    if n.get("header_sides"):
        head += "   sides %s only" % n["header_sides"]
    if n.get("header_frames"):
        head += "   frames %s" % n["header_frames"]
    if n.get("header_entry"):
        head += "   entry %s" % n["header_entry"]
    q = n.get("luck_share", 1.0)
    lines = [head,
             "unit list sha256 %s" % list_sha, "data hash %s | cost model %s" % ((n["data_hash_full"] or "no-manifest")[:16], n["cost_model"]), "data %s" % n["date_range"]] + (["from date %s (UTC, --from): every candle opened before 00:00 of that date is dropped right after loading, before indicators, warm-up, events, trades and the random comparison" % n["from_date"]] if n.get("from_date") else []) + [
             "",
             "units listed      %d   (charts: %d)" % (n["n_units_listed"], n["n_groups"]), "units run         %d" % n["n_units_run"], "units with error  %d (tables/unit_errors.csv)" % n["n_units_error"],
             "",
             "units classified  %d" % n["n_classified"],
             "expected by luck  %.3f   (D-153, by counting: per unit the product over the three zones of (sets that pass the zone + 1) / (sets + 2), %d benchmark sets per unit; sum over units)" % (
                 n["expected_by_luck_counted"], n["n_sets"]),
             "classified minus expected  %+.3f" % (n["n_classified"] - n["expected_by_luck_counted"]),
             "  bell-shape estimate of D-146, beside it, not the first number (normal shape of the sets' weekly t, I-059): %.3f; counted product of shares %.3f; old joint share %.3f" % (
                 n["expected_by_luck"], n["expected_by_luck_emp_product"], n["expected_by_luck_joint_share"]),
             "  random entries by unit: %d units of the earlier exit frames (standard stop, own levels, direction and zone exits, entry at the close) keep the earlier benchmark (random candles, the unit's own"
             % (n["n_units_run"] - n.get("n_units_frame_benchmark", 0)),
             "  stop distances in ATR and holding times); %d units of a new exit frame or a pullback entry run their random entries through their OWN exit frame with the same kernel, a signal-path exit"
             % n.get("n_units_frame_benchmark", 0),
             "  (opposite signal, state exit, own exit mark) replaced by a bar limit drawn from the unit's own holding times of such exits (all its holding times if it has none; no limit where the frame",
             "  has no such exit); a zone counts 0 where the unit has too few trades; the zones are taken as independent; the bell-shape number also assumes normal weekly t and leans to the high side with few sets"]
    if q < 1.0:
        lines += ["luck sample: share Q = %g, %d units sampled (lowest SHA-256 of the unit id) plus %d classified units outside it (rows only); expected = sum over the sample / Q; 90%% range %.3f .. %.3f"
                  " (simple random sample of the %d units that ran: N x mean p +/- 1.645 x N x sqrt((1 - n/N) s2 / n), cut at 0)" % (q, n["luck_n_sampled"], n["luck_n_classified_outside_sample"], n["luck_lo90"], n["luck_hi90"], n["n_units_run"])]
    lines += ["benchmark shortfall share  mean %.4f  max %.4f   (share of benchmark sets with fewer random trades than the unit made; units with trades only)" % (
        n["luck_shortfall_share_mean"], n["luck_shortfall_share_max"])]
    if period == dl.EXACT_PERIOD:
        lines += ["history start: charts whose first prepared bar differs from the discovery preparation: %d; units with no zone-1 bar after the warm-up: %d" % (
            n["n_charts_history_start_differs"], n["n_units_zone1_empty_after_warmup"])]
    lines += ["zone of a trade: the zone of its fill time (the close time of the signal bar)"]
    lines += ["fill at the signal close: pooled over all taken trades (%d), mean of (next open minus fill close) in R, positive = worse for the trade: %.4f; share of entries whose next bar does not open at the close time: %.4f" % (
        n["next_open_trades"], n["next_open_worse_r_mean"], n["next_bar_not_at_close_share"])]
    lines += ["",
              "per-trade file%s  %s  sha256 %s" % (" (classified units only)" if n.get("classified_trades_only") else "", n.get("trades_file", "tables/trades_all_units.csv.gz"), trades_sha), "registry rows%s  %s" % (" (compact)" if n.get("compact_registry") else "", registry_path or "none")]
    if n.get("stress_trades"):
        lines += ["stress per-trade file (--stress-trades, every unit)  %s  sha256 %s" % (n["stress_trades_file"], n["stress_trades_file_sha256"])]
    if n.get("big_root"):
        lines += ["big root %s   %d files, %d bytes (SHA-256 of each in big_files.json)" % (n["big_root"], n.get("big_files", 0), n.get("big_bytes", 0))]
    lines += ["wall time %.0f s" % n["wall_seconds"]]
    return "\n".join(lines) + "\n"


def _gz_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(text.encode("utf-8"))
    return buf.getvalue()


def _atomic_write(path: Path, data: bytes) -> str:
    """Write to a temporary name, then rename: a file that exists under its final name is complete. Returns the SHA-256 of the bytes."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return hashlib.sha256(data).hexdigest()


class TradeChunks:
    """Round seven (memory): the trades of one chart group kept as one compressed CSV body per unit (about a twentieth of the DataFrame) instead of one DataFrame per unit. ``header`` = the CSV header line;
    ``chunks`` = zlib-compressed row text of each unit with trades, in unit order. The text written to the group's part file is header + the rows, the same text pandas gave for the concatenated frames."""

    def __init__(self):
        self.header = None
        self.chunks = []
        self.rows = 0

    def add(self, df: pd.DataFrame):
        if not len(df):
            return
        text = df.to_csv(index=False, lineterminator="\n", float_format="%.9g")
        head, _, body = text.partition("\n")
        if self.header is None:
            self.header = head
        elif head != self.header:
            raise RuntimeError("trade frames of one group have other columns")
        self.chunks.append(zlib.compress(body.encode("utf-8"), 1))
        self.rows += len(df)

    def gz_bytes(self) -> bytes:
        buf = io.BytesIO()
        with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
            if self.header is not None:
                gz.write((self.header + "\n").encode("utf-8"))
                for c in self.chunks:
                    gz.write(zlib.decompress(c))
        return buf.getvalue()


def _csv_text(df: pd.DataFrame, float_format="%.6g") -> str:
    return df.to_csv(index=False, lineterminator="\n", float_format=float_format) if len(df.columns) else ""


def _read_part(path: Path) -> pd.DataFrame:
    text = gzip.decompress(Path(path).read_bytes()).decode("utf-8")
    if not text.strip():
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)


def write_trade_file(frames, path: Path, footer: str, cols=None) -> str:
    """One gzip CSV (footer as first comment line, deterministic bytes: no time stamp in the header). ``frames``: DataFrames (floats or strings). Returns its SHA-256."""
    cols = list(cols) if cols is not None else ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]
    fr = [f for f in frames if len(f)]
    df = pd.concat(fr, ignore_index=True) if fr else pd.DataFrame(columns=cols)
    text = "# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.9g")
    return _atomic_write(Path(path), _gz_bytes(text))


TRADE_COLS = ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]


TRADE_COLS_FIN = TRADE_COLS + ["financing_r"]       # with --include-financing: one extra column, appended at the end


def stream_trade_file(parts_dir: Path, groups, path: Path, footer: str, cols=None, kind: str = "trades") -> str:
    """Round seven: the same file as write_trade_file([every group's rows]) but written line by line from the part files in sorted group order (the rows of a part are copied unchanged), so the memory
    does not grow with the number of trades. Returns its SHA-256. Checked equal to write_trade_file in tests/test_p3_exact_cache.py."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    header = None
    with open(tmp, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            gz.write(("# %s\n" % footer).encode("utf-8"))
            started = False
            for gi, key, units in groups:
                f = Path(parts_dir) / ("%s.%s.csv.gz" % (group_stem(gi, key), kind))
                with gzip.open(f, "rb") as src:
                    first = src.readline()
                    if not first.strip():
                        continue
                    if header is None:
                        header = first
                    elif first != header:
                        raise RuntimeError("part %s has other columns than the earlier parts of the trades" % f.name)
                    if not started:
                        gz.write(header)
                        started = True
                    while True:
                        blk = src.read(1 << 22)
                        if not blk:
                            break
                        gz.write(blk)
            if not started:
                gz.write((",".join(cols if cols is not None else TRADE_COLS) + "\n").encode("utf-8"))
    sha = hashlib.sha256()
    with open(tmp, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 22), b""):
            sha.update(blk)
    os.replace(tmp, path)
    return sha.hexdigest()


def _financing(chart, tr, tf):
    """(fin_r array or None): nights and the financing estimate in R by the earlier tracks' function (today's swap table); NaN where not available."""
    from research.p3_trend import libz as Zl
    from research.p3_videoset import sim as SM
    from research.p3_videoset import defs as D0
    from . import kernel as K
    if len(tr["r"]) == 0:
        return np.zeros(0)
    spec = Zl.finance_spec(chart.symbol)
    ie, ix, reason = np.asarray(tr["ie"]), np.asarray(tr["ix"]), np.asarray(tr["reason"])
    if "next_bar_not_at_close" in tr and np.isfinite(np.asarray(tr["next_bar_not_at_close"], np.float64)).any():     # signal_close fills (C10): the fill is the close of bar ie, the exit at a close likewise
        step = U.TF_SECONDS[tf]
        t_ = np.asarray(chart.t, np.int64)
        nxt = np.minimum(ie + 1, len(t_) - 1)
        ie = np.where(t_[nxt] - t_[ie] == step, nxt, ie)                 # counted from the bar that opens at the fill time; after a break from the signal bar's open
        reason = np.where((reason == K.R_XCC) | (reason == K.R_OWNC), D0.R_TIME, reason)       # an exit at a close is counted as the earlier tracks count a bar-limit exit
    t = SM.financing({"side": tr["side"].astype(np.int64), "ie": ie, "ix": ix, "reason": reason, "fill": tr["fill"], "dist": tr["dist"]},
                     chart.t, chart.c, U.TF_SECONDS[tf], spec)
    return np.asarray(t["fin_r"], np.float64)


def _next_open_columns(tr: dict, mask) -> dict:
    """C10d: mean over the trades of (open of the next bar minus the fill close) in R, positive = the next open was worse for the trade, and the share of entries whose next bar does not open at the
    close time. Empty (NaN) with fill_at next_open or no trade."""
    w = np.asarray(tr["next_open_worse_r"], np.float64)[np.asarray(mask)]
    c = np.asarray(tr["next_bar_not_at_close"], np.float64)[np.asarray(mask)]
    w, c = w[np.isfinite(w)], c[np.isfinite(c)]
    return {"mean_next_open_worse_r": float(w.mean()) if len(w) else np.nan, "share_next_bar_not_at_close": float(c.mean()) if len(c) else np.nan}


def _zone_rows(unit: U.Unit, run: E.UnitRun, cl: dict, fin_info: dict) -> list:
    rows = []
    tr = run.trades
    for z in Z.ZONES:
        b = cl["zones"][z]
        nx = _next_open_columns(tr, np.asarray(tr["zone"]) == z)
        rows.append({"unit_id": unit.unit_id, "setup_id": unit.setup_id, "instrument": unit.instrument, "tf": unit.tf, "htf": unit.htf or "", "rules_hash": unit.rules_hash, "zone": z,
                     "n_trades": b["n"], "n_long": b["n_long"], "n_short": b["n_short"], "mean_r": b["mean_r"], "t_weekly": b["t_weekly"], "n_weeks": b["n_weeks"], "min_trades": b["min_trades"],
                     "ok_mean_r_positive": b["ok_mean"], "ok_min_trades": b["ok_n"], "ok_t_weekly": b["ok_t"], "zone_ok": b["ok"], "unit_classified": cl["classified"], "fill_at": unit.fill_at, **nx, **fin_info})
    return rows


def _summary_row(unit: U.Unit, run: E.UnitRun, cl: dict, luckres: dict, hist: dict) -> dict:
    c = run.counts
    row = {"unit_id": unit.unit_id, "setup_id": unit.setup_id, "instrument": unit.instrument, "tf": unit.tf, "htf": unit.htf or "", "rules_hash": unit.rules_hash, "n_bars": run.n_bars,
           "warmup_end_index": run.warmup_end, "classified": cl["classified"], "trades_total": int(len(run.trades["r"])), "fill_at": unit.fill_at}
    row.update(_next_open_columns(run.trades, np.ones(len(run.trades["r"]), bool)))
    row.update(c)
    row.update({"luck_in_sample": luckres.get("in_sample", ""), "luck_p": luckres["p_luck"], "luck_p_zone_product": luckres["p_zone_product"], "luck_p_count_product": luckres["p_count_product"], "luck_n_sets": luckres["n_sets"], "luck_shortfall_share": luckres["shortfall_share"],
                "luck_note": luckres["reason"]})
    row.update(hist)
    return row


# ---------------------------------------------------------------------------------------------------------------------------------------------------- groups (C1)
KINDS = ("zone_rows", "summary", "luck", "errors", "full", "years", "trades", "registry", "timing")
TABLE_NAMES = {"zone_rows": "unit_zone_rows.csv", "summary": "unit_summary.csv", "full": "classified_full_stats.csv", "years": "classified_by_year.csv", "luck": "luck_by_unit.csv", "errors": "unit_errors.csv", "timing": "unit_seconds.csv"}      # R2: the main copy's names


class ResumeRefused(RuntimeError):
    """An unfinished run cannot be continued by this command (other list, data, settings or code)."""


def group_key(u: U.Unit) -> tuple:
    return (u.instrument, u.tf, u.htf or "")


def make_groups(units) -> list:
    """[(index, key, [units])] with keys in sorted order; units keep the order of the list inside a group."""
    by = {}
    for u in units:
        by.setdefault(group_key(u), []).append(u)
    return [(i, k, by[k]) for i, k in enumerate(sorted(by))]


def group_stem(gi: int, key: tuple) -> str:
    return "g%05d__%s__%s__%s" % (gi, key[0].replace("/", "_"), key[1], key[2] or "none")


def _hist_columns(chart, loader, unit: U.Unit, warm: int, period: str, cache: dict = None) -> dict:
    """C5 (period exact only): first bar of the prepared series, first bar of the discovery preparation of the same chart, whether they differ, bars of zone 1 after the warm-up."""
    if period != dl.EXACT_PERIOD:
        return {}
    first = int(chart.t[0])
    ck = (unit.instrument, unit.tf)
    if cache is not None and ck in cache:                                  # the discovery preparation of a chart is read once per chart, not once per unit
        dfirst = cache[ck]
    else:
        try:
            d = loader(unit.instrument, unit.tf, "discovery")
            dfirst = int(d.t[0])
        except Exception:                                                  # noqa: BLE001 - recorded as unknown
            dfirst = None
        if cache is not None:
            cache[ck] = dfirst
    zone = Z.zone_of_times(chart.t, chart.track)
    idx = np.arange(len(chart.t))
    n1 = int(((zone == 1) & (idx > warm)).sum())
    return {"first_bar_prepared": first, "first_bar_discovery": "" if dfirst is None else dfirst, "history_start_differs": "" if dfirst is None else bool(dfirst != first),
            "zone1_bars_after_warmup": n1, "zone1_empty_after_warmup": n1 == 0}


def compute_group(S: dict, gi: int, key: tuple, units, loader, say=None) -> dict:
    """All units of one chart. Returns {"parts": {kind: DataFrame}, "meta": {...}} (nothing is kept after the call)."""
    t_g = time.time()
    n_sets, include_financing, period, luck_share = S["n_sets"], S["include_financing"], S["period"], S.get("luck_share", 1.0)
    charts, indcache, histcache = {}, {}, {}
    loader = cutting_loader(loader, S.get("from_ts"))                             # --from: the cut is applied right after every chart is loaded (also the higher bar size and the discovery chart of the history-start columns)
    zone_rows, summary, errors, full_rows, year_rows, luck_rows, timing, trade_frames, luck_exact = [], [], [], [], [], [], [], TradeChunks(), []
    stress_frames = TradeChunks()
    r_by_unit, summary_by_unit = {}, {}
    first_last = [None, None]
    nx_sum, nx_n, nxc_sum, nxc_n = 0.0, 0, 0.0, 0
    for unit in units:
        t0 = time.time()
        try:
            ck = (unit.instrument, unit.tf)
            if ck not in charts:
                charts[ck] = loader(unit.instrument, unit.tf, period)
            chart = charts[ck]
            htf = None
            if unit.htf:
                hk = (unit.instrument, unit.htf)
                if hk not in charts:
                    charts[hk] = loader(unit.instrument, unit.htf, period)
                htf = charts[hk]
            first_last[0] = int(chart.t[0]) if first_last[0] is None else min(first_last[0], int(chart.t[0]))
            first_last[1] = int(chart.t[-1]) if first_last[1] is None else max(first_last[1], int(chart.t[-1]))
            cache = indcache.setdefault(ck + (unit.htf,), E.ChartCache())
            base = E.run_unit(unit, chart, htf, cache=cache)
            hist = _hist_columns(chart, loader, unit, base.warmup_end, period, histcache) if period == dl.EXACT_PERIOD else {}
            tr = base.trades
            _w_, _c_ = np.asarray(tr["next_open_worse_r"], np.float64), np.asarray(tr["next_bar_not_at_close"], np.float64)
            nx_sum += float(_w_[np.isfinite(_w_)].sum())
            nx_n += int(np.isfinite(_w_).sum())
            nxc_sum += float(_c_[np.isfinite(_c_)].sum())
            nxc_n += int(np.isfinite(_c_).sum())
            fin = _financing(chart, tr, unit.tf) if include_financing else None
            r = ST.net_r(tr, fin, include_financing)
            cl = ST.classify_zones(r, tr["t_entry"], tr["zone"], unit.tf, tr["side"])
            samp = in_luck_sample(unit.unit_id, luck_share)
            if samp or cl["classified"]:                                           # F5: the benchmark for the sample and for EVERY unit that classifies
                if unit.fill_at == "signal_close" and LK.needs_frame_benchmark(unit):     # F1 / R1: units of a new frame or a pullback entry: through the unit's own exit frame, same kernel; old units keep benchmark_unit
                    lk = LK.benchmark_frame(chart, base.extra["ev"], unit.exit, base.warmup_end, tr, unit.unit_id, unit.tf, n_sets)
                else:
                    lk = LK.benchmark_unit(chart, base.extra["ev"]["atr"], base.warmup_end, tr, unit.unit_id, unit.tf, n_sets, fill_at=unit.fill_at)
            else:
                lk = {"p_luck": "", "n_sets": 0, "shortfall_share": "", "p_zone_product": "", "p_emp_product": "", "p_count_product": "", "per_zone": {}, "seeds": [], "hold_pool": "", "seconds": 0.0,
                      "reason": "not in the luck sample (share %g)" % luck_share}
            if samp or cl["classified"]:
                luck_exact.append([unit.unit_id, lk["p_luck"], lk["n_sets"], lk["shortfall_share"], lk["p_zone_product"], lk["p_emp_product"], lk["p_count_product"], bool(samp)])
            fin_info = {"financing_in_net_r": bool(include_financing)}
            if cl["classified"] or not S.get("classified_trades_only"):             # G2: by default every trade of every unit; with the explicit option the classified units only (the others are reproducible: rerun_unit)
                trade_frames.add(_trade_frame(unit, base, chart, fin if include_financing else None))
            r_by_unit[unit.unit_id] = np.asarray(r, np.float64)
            zone_rows += _zone_rows(unit, base, cl, fin_info)
            lk["in_sample"] = bool(samp)
            srow = _summary_row(unit, base, cl, lk, hist)
            summary.append(srow)
            summary_by_unit[unit.unit_id] = srow
            _lz = {}
            for _z in Z.ZONES:
                _pz = lk["per_zone"].get(_z, {})
                _lz.update({"z%d_m_t" % _z: _pz.get("m_t", ""), "z%d_s_t" % _z: _pz.get("s_t", ""), "z%d_p_norm" % _z: _pz.get("p_norm", ""), "z%d_share_pass" % _z: _pz.get("emp", ""), "z%d_p_count" % _z: _pz.get("p_count", ""),
                            "z%d_sets_with_t" % _z: _pz.get("n_t", "")})
            lk.setdefault("hold_pool", "")
            luck_rows.append({"unit_id": unit.unit_id, "p_count_product": lk["p_count_product"], "p_zone_product": lk["p_zone_product"], "p_emp_product": lk["p_emp_product"], **_lz, "hold_pool": lk["hold_pool"], "p_luck": lk["p_luck"], "n_sets": lk["n_sets"], "seeds": ";".join(str(s) for s in lk["seeds"]), "shortfall_share": lk["shortfall_share"],
                              "note": lk["reason"]})
            if cl["classified"] or S.get("stress_trades"):               # (C) --stress-trades: the PLAN 5 stress case of EVERY unit; the classified units' statistics use this same run (nothing is simulated twice)
                stress = E.run_unit(unit, chart, htf, stress=True, cache=cache)
                sf_adj = None
                if include_financing and len(stress.trades["r"]):         # PLAN 5 stress case: swap x 1.5 on the paying side (a positive estimate is paid), received swap as it is
                    sf = _financing(chart, stress.trades, unit.tf)
                    sf_adj = np.where(np.isfinite(sf), np.where(sf > 0, 1.5 * sf, sf), np.nan)       # NaN where not computable (subtracted as 0)
                if S.get("stress_trades"):                                # the frame is taken BEFORE the financing is subtracted from r: r_after_commission minus financing_r = the stress net R
                    stress_frames.add(_trade_frame(unit, stress, chart, sf_adj if include_financing else None))
                if cl["classified"] and sf_adj is not None:
                    stress.trades["r"] = stress.trades["r"] - np.where(np.isfinite(sf_adj), sf_adj, 0.0)
            if cl["classified"]:
                fin_all = fin if fin is not None else _financing(chart, tr, unit.tf)
                spans = ST.zone_spans(chart)
                seed = ST.seed_from_text(unit.unit_id, 1)
                for z in (1, 2, 3, 0):
                    mask = (tr["zone"] == z) if z else np.ones(len(tr["r"]), bool)
                    smask = (stress.trades["zone"] == z) if z else np.ones(len(stress.trades["r"]), bool)
                    bench = {"mean_r": lk["per_zone"][z]["mean"]} if (z and lk["n_sets"]) else None
                    fs = ST.full_stats(tr, mask, chart=chart, tf=unit.tf, seed=seed + z, fin_r=fin_all, include_financing=include_financing, stress_trades=stress.trades, stress_mask=smask,
                                       bench=bench, span=spans.get(z))
                    by_year = fs.pop("by_year_entry_r", {})
                    full_rows.append({"unit_id": unit.unit_id, "instrument": unit.instrument, "tf": unit.tf, "zone": ("all" if z == 0 else z), **fs})
                    for y, v in by_year.items():
                        year_rows.append({"unit_id": unit.unit_id, "zone": ("all" if z == 0 else z), "year": y, "sum_net_r": v})
            timing.append({"unit_id": unit.unit_id, "seconds": round(time.time() - t0, 3), "luck_seconds": round(lk["seconds"], 3)})
            base.extra.pop("ev", None)
            if say:
                say("  %s: trades %d, classified %s, luck p %s (%.1fs)" % (unit.unit_id, len(tr["r"]), cl["classified"], ("%.6f" % lk["p_count_product"]) if lk["p_count_product"] != "" else "-", time.time() - t0))
        except Exception as e:                      # noqa: BLE001 - recorded, the unit is skipped, the run goes on (rule 7)
            errors.append({"unit_id": unit.unit_id, "error": "%s: %s" % (type(e).__name__, e)})
            timing.append({"unit_id": unit.unit_id, "seconds": round(time.time() - t0, 3), "luck_seconds": ""})
            if say:
                say("  %s: ERROR %s: %s" % (unit.unit_id, type(e).__name__, e))
    reg = registry_rows(units, summary_by_unit, r_by_unit, "RUNID", S["dh"], S["date"], period, bool(S.get("compact_registry")))
    parts = {"zone_rows": pd.DataFrame(zone_rows), "summary": pd.DataFrame(summary), "luck": pd.DataFrame(luck_rows), "errors": pd.DataFrame(errors), "full": pd.DataFrame(full_rows),
             "years": pd.DataFrame(year_rows), "trades": trade_frames,
             **({"trades_stress": stress_frames} if S.get("stress_trades") else {}),
             "registry": reg, "timing": pd.DataFrame(timing)}
    meta = {"first_bar": first_last[0], "last_bar": first_last[1], "luck": luck_exact, "n_units": len(units), "n_run": len(summary), "n_error": len(errors),
            "n_classified": int(sum(1 for s_ in summary if s_["classified"])), "seconds": round(time.time() - t_g, 2),
            "history_start_differs": bool(any(s_.get("history_start_differs") is True for s_ in summary)), "n_zone1_empty": int(sum(1 for s_ in summary if s_.get("zone1_empty_after_warmup") is True)),
            "nx_sum": nx_sum, "nx_n": nx_n, "nxc_sum": nxc_sum, "nxc_n": nxc_n}
    return {"parts": parts, "meta": meta}


def _done_record(S, gi, key, units, files, meta) -> dict:
    return {"list_sha256": S["list_sha"], "group_index": gi, "group_key": list(key), "unit_ids": [u.unit_id for u in units], "code_sha256": S["code_sha"], "files": files, "meta": meta}


def group_complete(S, parts_dir: Path, gi, key, units):
    """The done record of a group if it checks out against this run (list, key, unit ids, code hashes, part file hashes), else None."""
    stem = group_stem(gi, key)
    dp = Path(parts_dir) / (stem + ".done.json")
    if not dp.is_file():
        return None
    try:
        d = json.loads(dp.read_text(encoding="utf-8"))
        if (d["list_sha256"] != S["list_sha"] or d["group_key"] != list(key) or d["unit_ids"] != [u.unit_id for u in units] or d["code_sha256"] != S["code_sha"]):
            return None
        for kind, sha in d["files"].items():
            f = Path(parts_dir) / ("%s.%s.csv.gz" % (stem, kind))
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != sha:
                return None
        return d
    except Exception:                                                      # noqa: BLE001 - unreadable = not complete
        return None


def write_group(S, parts_dir: Path, gi, key, units, res: dict) -> dict:
    stem = group_stem(gi, key)
    for old in Path(parts_dir).glob(stem + ".*"):                           # stale or half-written leftovers of this group
        old.unlink()
    files = {}
    for kind in KINDS + (("trades_stress",) if S.get("stress_trades") else ()):
        df = res["parts"][kind]
        data = df.gz_bytes() if isinstance(df, TradeChunks) else _gz_bytes(_csv_text(df, "%.9g" if kind == "trades" else "%.6g"))
        files[kind] = _atomic_write(Path(parts_dir) / ("%s.%s.csv.gz" % (stem, kind)), data)
    rec = _done_record(S, gi, key, units, files, res["meta"])
    _atomic_write(Path(parts_dir) / (stem + ".done.json"), json.dumps(rec, sort_keys=True).encode("utf-8"))      # last: the group counts as done only now
    return rec


def run_group_task(S: dict, gi: int, key: tuple, unit_dicts: list, loader, say=None) -> dict:
    units = [U.Unit.from_dict(d) for d in unit_dicts]
    res = compute_group(S, gi, key, units, loader, say)
    return write_group(S, Path(S["parts_dir"]), gi, key, units, res)


def _make_loader(S):
    if S.get("loader") is not None:
        return S["loader"]
    if S["period"] == dl.EXACT_PERIOD:
        return lambda sym, tf, per: DATA.prepare(sym, tf, per, S["addendum_id"], S["marker_dir"]) if per == dl.EXACT_PERIOD else DATA.prepare(sym, tf, per)
    return DATA.prepare


def _worker_main(k: int, S: dict, task_q, result_q):
    """Worker process (its NUMBA_CACHE_DIR was set in the environment the parent started it with), then groups from the queue until the stop sentinel."""
    loader = _make_loader(S)
    while True:
        task = task_q.get()
        if task is None:
            break
        gi, key, unit_dicts = task
        try:
            rec = run_group_task(S, gi, tuple(key), unit_dicts, loader)
            result_q.put((gi, rec, None))
        except Exception as e:                                             # noqa: BLE001
            result_q.put((gi, None, "%s: %s" % (type(e).__name__, e)))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- merge and summary
MERGE_MAX_BYTES = 128 * 1024 * 1024          # G1: a merged table is cut into files of at most this many bytes of uncompressed text (cut between rows; every file has the footer and the header)
BULKY = ("zone_rows", "summary", "luck", "timing")      # G1 / G4: per-unit tables of every unit; they go to the big root when one is given
TABLE_STEMS = {"zone_rows": "unit_zone_rows", "summary": "unit_summary", "luck": "luck_by_unit", "timing": "unit_seconds"}
TABLE_NAMES_BY_STEM = {stem: TABLE_NAMES[k] for k, stem in TABLE_STEMS.items()}


def _stream_merged(parts_dir: Path, groups, kind: str, out_dir: Path, stem: str, footer: str, max_bytes: int, plain: bool = False) -> list:
    """G1: the merged table of one kind from the part files, in sorted group order, as one or several gz CSV files ``<stem>.partNNN.csv.gz`` (deterministic bytes). Streams the rows (no table is
    held in memory); a new file starts when the next row would take the current one past ``max_bytes`` of uncompressed text. Returns [(path, sha256, rows)]."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if plain:                                                                 # R2 (default): one plain ``<stem>.csv`` as the main copy writes it, "# footer" line first
        max_bytes = 1 << 62
    files, cur, header, nbytes, nrows = [], None, None, 0, 0

    def close():
        nonlocal cur
        if cur is not None:
            p, lines = cur
            sha = _atomic_write(p, "".join(lines).encode("utf-8") if plain else _gz_bytes("".join(lines)))
            files.append((str(p), sha, nrows))
            cur = None

    def open_new():
        nonlocal cur, nbytes, nrows
        cur = (out_dir / (TABLE_NAMES_BY_STEM[stem] if plain else "%s.part%03d.csv.gz" % (stem, len(files) + 1)), ["# %s\n" % footer, header])
        nbytes = len(cur[1][0]) + len(header)
        nrows = 0

    for gi, key, units in groups:
        f = Path(parts_dir) / ("%s.%s.csv.gz" % (group_stem(gi, key), kind))
        text = gzip.decompress(f.read_bytes()).decode("utf-8")
        if not text.strip():
            continue
        lines = text.splitlines(keepends=True)
        if header is None:
            header = lines[0]
        elif lines[0] != header:
            raise RuntimeError("part %s has other columns than the earlier parts of table %s" % (f.name, stem))
        for ln in lines[1:]:
            if cur is None:
                open_new()
            elif nbytes + len(ln) > max_bytes and nrows > 0:
                close()
                open_new()
            cur[1].append(ln)
            nbytes += len(ln)
            nrows += 1
    if cur is None:
        header = header or "\n"
        open_new()
    close()
    return files


def merge_tables(parts_dir: Path, groups, recs: dict, tabs: Path, footer: str, big_dir: Path = None, max_bytes: int = MERGE_MAX_BYTES, trades_name: str = "trades_all_units.csv.gz", table_parts: bool = False, trade_cols=None, stress_trades: bool = False) -> dict:
    """Final tables from the part files in sorted group order. R2: by default every table is a plain csv with the main copy's name; with ``table_parts`` the bulky per-unit tables (zone rows, summary,
    luck, timing) are written compressed in one or several files (G1) to ``big_dir`` (the big
    root's run folder, G4) or to ``tabs``; the small tables (errors, classified units' statistics and years, the classified units' trades) stay plain in ``tabs``. Returns {"outputs": [...],
    "trades_sha": str, "registry_df": DataFrame, "bulky_files": [(path, sha256, rows)]}."""
    outputs, bulky = [], []
    registry = None
    trades_sha = None
    bdir = Path(big_dir) if big_dir is not None else Path(tabs)
    for kind in KINDS + (("trades_stress",) if stress_trades else ()):
        if kind == "trades_stress":                                # (C) the second per-trade file, same columns as the main one
            p = tabs / "trades_stress_all_units.csv.gz"
            stress_sha = stream_trade_file(parts_dir, groups, p, footer, trade_cols, "trades_stress")
            outputs.append(str(p))
            continue
        if kind in BULKY:
            for p, sha, nr in _stream_merged(parts_dir, groups, kind, bdir, TABLE_STEMS[kind], footer, max_bytes, plain=not table_parts):
                outputs.append(p)
                bulky.append((p, sha, nr))
            continue
        if kind == "trades":                                       # round seven: streamed, never held whole (the rows of a part are copied as they are: pandas gave the same text back for strings)
            p = tabs / trades_name
            trades_sha = stream_trade_file(parts_dir, groups, p, footer, trade_cols)
            outputs.append(str(p))
            continue
        frames = []
        for gi, key, units in groups:
            f = Path(parts_dir) / ("%s.%s.csv.gz" % (group_stem(gi, key), kind))
            df = _read_part(f)
            if len(df.columns):
                frames.append(df)
        df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        if kind == "trades":
            p = tabs / trades_name
            trades_sha = write_trade_file([df], p, footer, trade_cols)
            outputs.append(str(p))
        elif kind == "registry":
            registry = df
        else:
            text = "# %s\n" % footer + (df.to_csv(index=False, lineterminator="\n") if len(df.columns) else "")
            p = tabs / TABLE_NAMES[kind]
            _atomic_write(p, text.encode("utf-8"))
            outputs.append(str(p))
    out = {"outputs": outputs, "trades_sha": trades_sha, "registry_df": registry, "bulky_files": bulky}
    if stress_trades:
        out["stress_trades_sha"] = stress_sha
    return out


def read_merged(folder, stem: str) -> pd.DataFrame:
    """The merged table ``stem`` (e.g. 'unit_zone_rows') of a run: every ``<stem>.partNNN.csv.gz`` in ``folder`` in order, footer lines skipped, all values as read by pandas."""
    folder = Path(folder)
    fr = []
    for f in sorted(folder.glob(stem + ".part*.csv.gz")):
        try:
            fr.append(pd.read_csv(f, comment="#"))
        except pd.errors.EmptyDataError:
            pass
    if not fr and (folder / (stem + ".csv")).exists():                        # R2: the default plain csv of the main copy
        try:
            fr.append(pd.read_csv(folder / (stem + ".csv"), comment="#"))
        except pd.errors.EmptyDataError:
            pass
    fr = [f for f in fr if len(f.columns)]
    return pd.concat(fr, ignore_index=True) if fr else pd.DataFrame()


def tree_files(root: Path) -> list:
    """G4: [(relative path, size, sha256)] of every file under ``root`` in sorted order."""
    root = Path(root)
    out = []
    for f in sorted(x for x in root.rglob("*") if x.is_file()):
        out.append((str(f.relative_to(root)), f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


def _settings_of(n_sets, include_financing, period, luck_share=1.0, classified_trades_only=False, from_date=None, stress_trades=False) -> dict:
    d = {"n_sets_luck": int(n_sets), "include_financing": bool(include_financing), "boot_resamples": ST.BOOT_RESAMPLES, "sharpe_days": ST.SHARPE_DAYS, "risk_fraction": ST.RISK_FRACTION,
         "luck_seed_base": LK.LUCK_SEED, "period": period}
    if luck_share < 1.0:
        d["luck_share"] = float(luck_share)                      # absent at 1.0: the settings of earlier runs stay comparable
    if classified_trades_only:
        d["classified_trades_only"] = True                       # absent by default: the settings of earlier runs stay comparable
    if from_date is not None:
        d["from_date"] = str(from_date)                          # absent when not given: the settings of earlier runs stay comparable
    if stress_trades:
        d["stress_trades"] = True                                # absent when not given
    return d


def run_level(list_path, sha256: str, out_root=None, *, period: str = "discovery", run_id: str = None, run_prefix: str = "P3", n_sets: int = LK.N_SETS, include_financing: bool = False,
              luck_share: float = 1.0, big_root=None, merged_max_bytes: int = MERGE_MAX_BYTES, classified_trades_only: bool = False, table_parts: bool = False, compact_registry: bool = False, smoke: bool = False, unit_loader=None, argv=None, log=print, addendum_id: str = None, gate_state_dir=None, afford=None, registry_dir=None, workers: int = 1,
              after_group=None, from_date: str = None, stress_trades: bool = False) -> dict:
    """The whole level. out_root: runs root (default runlog.default_runs_root(); in smoke mode DIR/runs). unit_loader(symbol, tf, period) -> ChartData (default: data.prepare, which gets the addendum id
    and the gate's marker folder for period exact; with workers > 1 it must be picklable). Returns a summary dict.
    TEST HOOKS (the command line has none of them): ``gate_state_dir`` (a temporary gate folder instead of mt5_bot/reports/gate), ``afford`` (flag function), ``registry_dir`` (default: mt5_bot/reports for a
    real run with the default out_root, else the folder that holds out_root), ``after_group(n_done)`` (called in the parent after each finished group when workers == 1; raise to simulate a kill)."""
    t_start = time.time()
    units, header, list_sha = U.load_unit_list(list_path, sha256)                  # refuses a wrong hash before anything else
    exact = period == dl.EXACT_PERIOD
    if exact:
        if smoke and unit_loader is None:
            raise ExactRefused("--smoke cannot be combined with period 'exact' on the real data folder")
        if not addendum_id:
            raise ExactRefused("period 'exact' needs --addendum-id")
        try:
            om = G.exact_open_marker(gate_state_dir, addendum_id)
        except G.GateRefusal as e:
            raise ExactRefused(str(e))
        if om["list_sha256"] != list_sha:
            raise ExactRefused("the unit list's SHA-256 %s is not the one of the exact marker for %s (%s)" % (list_sha, addendum_id, om["list_sha256"]))
    elif addendum_id:
        raise ExactRefused("--addendum-id belongs to period 'exact'")
    try:
        raw_header = json.loads(Path(list_path).read_text(encoding="utf-8"))
    except Exception:                                                              # noqa: BLE001
        raw_header = {}
    raw_header = {k: raw_header[k] for k in ("sides", "frames", "entry_mode") if k in raw_header}      # only the small fields are kept
    check_affordable(units, afford)                                                # refuses the whole list before any unit runs
    marker_dir = G.State(gate_state_dir).markers
    dh = DATA.data_hash()
    root = Path(out_root) if out_root is not None else runlog.default_runs_root()
    if registry_dir is not None:
        reg_dir = Path(registry_dir)
    elif out_root is None and not smoke:
        reg_dir = MT5 / "reports"
    else:
        reg_dir = root.parent
    code = DATA.code_hashes(extra_code_files(units))
    code_sha = hashlib.sha256(json.dumps(code, sort_keys=True).encode()).hexdigest()
    if not (0.0 < float(luck_share) <= 1.0):
        raise ValueError("--luck-share must be in (0, 1]")
    from_ts = from_date_ts(from_date) if from_date is not None else None          # refuses a date that is not YYYY-MM-DD before anything is written
    settings = _settings_of(n_sets, include_financing, period, float(luck_share), bool(classified_trades_only), from_date, bool(stress_trades))
    resume = False
    if run_id and (root / run_id / "run.json").is_file():
        old = json.loads((root / run_id / "run.json").read_text(encoding="utf-8"))
        if old.get("status") == "running":
            why = []
            if old.get("unit_list", {}).get("sha256") != list_sha:
                why.append("the unit list differs")
            if old.get("data_hash") != dh:
                why.append("the data hash differs")
            if old.get("settings") != settings:
                why.append("the settings differ")
            if old.get("code_file_sha256") != code:
                why.append("code hashes differ: " + ", ".join(sorted(k for k in set(code) | set(old.get("code_file_sha256", {})) if code.get(k) != old.get("code_file_sha256", {}).get(k))))
            if why:
                raise ResumeRefused("run %s cannot be continued (%s); only a full new run under a new run ID is possible" % (run_id, "; ".join(why)))
            run = runlog.Run({k: v for k, v in old.items()})
            run["dir"] = str(root / run_id)
            resume = True
    if not resume:
        if run_id and not smoke:
            run = PL0.new_fixed_run(run_id, SCRIPT, list(argv or sys.argv[1:]), dh, runs_root=root)
        else:
            run = runlog.new_run(run_prefix, script=SCRIPT, args=list(argv or sys.argv[1:]), data_hash=dh, export_name=DATA.C.EXPORT, runs_root=str(root))
        run["study"] = "exact-indicator track (PLAN section 11)"
        run["source"] = "real"
        run["smoke"] = bool(smoke)
        run["period"] = period
        run["cost_model"] = dl.COST_MODEL
        run["unit_list"] = {"path": str(list_path), "sha256": list_sha, **header}
        run["settings"] = settings
        run["code_file_sha256"] = code
        run["date"] = time.strftime("%Y-%m-%d", time.gmtime())
        if exact:
            run["exact"] = {"addendum_id": addendum_id, "marker_list_sha256": om["list_sha256"], "marker_addendum_sha256": om.get("addendum_sha256"), "marker_n_units": om.get("n_units")}
    run["workers"] = int(workers)
    run.setdefault("starts", [])
    run["starts"].append({"time": runlog.now_utc(), "resumed": resume, "workers": int(workers)})
    runlog._write(run)
    tabs = run.dir / "tables"
    tabs.mkdir(exist_ok=True)
    big_dir = None
    if big_root is not None:                                                  # G4: the bulky per-unit tables and the part files go under the big root, one folder per run
        big_dir = Path(big_root) / run.run_id
        big_dir.mkdir(parents=True, exist_ok=True)
        run["big_root"] = str(big_dir)
        parts_dir = big_dir / "parts"
    else:
        parts_dir = run.dir / "parts"
    parts_dir.mkdir(exist_ok=True)

    def say(msg):
        log("%s %s" % (time.strftime("%H:%M:%S"), msg))
        with open(run.dir / "progress.log", "a") as f:
            f.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))

    if exact:
        starts = G.record_exact_start(gate_state_dir, addendum_id, list_sha, run.run_id)      # recorded before the first unit runs (also at every continuation)
        run["exact"]["starts_file"] = str(starts)
        runlog._write(run)
    groups = make_groups(units)
    S = {"n_sets": int(n_sets), "luck_share": float(luck_share), "classified_trades_only": bool(classified_trades_only), "compact_registry": bool(compact_registry), "include_financing": bool(include_financing), "from_ts": from_ts, "stress_trades": bool(stress_trades), "period": period, "addendum_id": addendum_id, "marker_dir": marker_dir, "loader": unit_loader,
         "list_sha": list_sha, "code_sha": code_sha, "dh": dh, "date": run["date"], "parts_dir": str(parts_dir), "run_dir": str(run.dir)}
    say("run %s %s (smoke=%s), %d units in %d groups, workers %d, list %s" % (run.run_id, "CONTINUED" if resume else "started", smoke, len(units), len(groups), workers, list_sha[:16]))
    recs, todo = {}, []
    for gi, key, us in groups:
        d = group_complete(S, parts_dir, gi, key, us)
        if d is not None:
            recs[gi] = d
        else:
            todo.append((gi, key, us))
    if recs:
        say("reusing %d complete group(s), %d to compute" % (len(recs), len(todo)))
    n_units_total = len(units)
    done_units = sum(len(us) for gi, k, us in groups if gi in recs)
    t_comp = time.time()
    done_now = 0

    def finished(gi, key, us, rec):
        nonlocal done_units, done_now
        recs[gi] = rec
        done_units += len(us)
        done_now += len(us)
        left = n_units_total - done_units
        eta = (time.time() - t_comp) / max(done_now, 1) * left
        say("group %d/%d %s %s %s done: %d units (%d classified, %d errors, %.0fs); units done %d/%d, about %.0f s left" % (
            len(recs), len(groups), key[0], key[1], key[2] or "-", len(us), rec["meta"]["n_classified"], rec["meta"]["n_error"], rec["meta"]["seconds"], done_units, n_units_total, eta))
        if after_group is not None:
            after_group(len(recs))

    if workers <= 1 or len(todo) <= 1:
        loader = _make_loader(S)
        for gi, key, us in todo:
            rec = run_group_task(S, gi, key, [u.to_dict(with_hash=True) for u in us], loader)
            finished(gi, key, us, rec)
    else:
        ctx = mp.get_context("spawn")
        task_q, result_q = ctx.Queue(), ctx.Queue()
        nw = min(int(workers), len(todo))
        procs = [ctx.Process(target=_worker_main, args=(k, S, task_q, result_q)) for k in range(nw)]
        saved = os.environ.get("NUMBA_CACHE_DIR")
        for k, p in enumerate(procs):                                       # each worker starts with its own numba cache folder in its environment (set before numba is imported there)
            cd = Path(run.dir) / "numba_cache" / ("w%d" % k)
            cd.mkdir(parents=True, exist_ok=True)
            os.environ["NUMBA_CACHE_DIR"] = str(cd)
            p.start()
        if saved is None:
            os.environ.pop("NUMBA_CACHE_DIR", None)
        else:
            os.environ["NUMBA_CACHE_DIR"] = saved
        for gi, key, us in todo:
            task_q.put((gi, list(key), [u.to_dict(with_hash=True) for u in us]))
        for _ in procs:
            task_q.put(None)
        by_gi = {gi: (key, us) for gi, key, us in todo}
        err = None
        for _ in range(len(todo)):
            gi, rec, e = result_q.get()
            if e:
                err = "group %d: %s" % (gi, e)
                break
            finished(gi, by_gi[gi][0], by_gi[gi][1], rec)
        for p in procs:
            if err:
                p.terminate()
            p.join()
        if err:
            raise RuntimeError("a worker failed (%s); finished groups are kept, the same command continues" % err)
    # ---- merge
    metas = [recs[gi]["meta"] for gi, _, _ in groups]
    fl = [(m["first_bar"], m["last_bar"]) for m in metas if m["first_bar"] is not None]
    date_range = ("%s .. %s (%s)" % (dl.epoch_text(min(a for a, _ in fl), True), dl.epoch_text(max(b for _, b in fl), True), period)) if fl else "no data loaded"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | unit list sha256 " + list_sha
    mg = merge_tables(parts_dir, groups, recs, tabs, footer, (big_dir / "tables") if big_dir is not None else None, merged_max_bytes,
                      "trades_classified_units.csv.gz" if classified_trades_only else "trades_all_units.csv.gz", bool(table_parts),
                      TRADE_COLS_FIN if include_financing else None, bool(stress_trades))
    outputs = list(mg["outputs"])
    trades_sha = mg["trades_sha"]
    reg = mg["registry_df"]
    reg["run_id"] = run.run_id
    reg_path = write_registry(reg, reg_dir / (REGISTRY_PREFIX + run.run_id + ".csv.gz"))
    outputs.append(reg_path)
    luck_all = [x for m in metas for x in m["luck"]]
    samp = [x for x in luck_all if x[7]]                                           # F5: the units whose place in the hash order is within the share (the classified units outside it are only extra rows)
    n_run_total = int(sum(m["n_run"] for m in metas))
    est = luck_estimate([x[6] for x in samp], float(luck_share), n_run_total)
    exp_cnt = est["estimate"]                                                      # D-153: the counted estimate is the number shown first (F5: sum over the sample / Q)
    exp = float(sum(x[4] for x in samp)) / float(luck_share)                       # D-146 bell-shape estimate, beside it
    exp_joint = float(sum(x[1] for x in samp)) / float(luck_share)
    exp_emp = float(sum(x[5] for x in samp)) / float(luck_share)
    sf = [x[3] for x in luck_all if x[2] and x[3] == x[3]]
    n_class = int(sum(m["n_classified"] for m in metas))
    notes = {"n_units_listed": len(units), "n_groups": len(groups), "n_units_run": int(sum(m["n_run"] for m in metas)), "n_units_error": int(sum(m["n_error"] for m in metas)), "n_classified": n_class,
             "expected_by_luck": exp, "expected_by_luck_counted": exp_cnt, "classified_minus_expected_counted": n_class - exp_cnt, "expected_by_luck_joint_share": exp_joint, "expected_by_luck_emp_product": exp_emp, "classified_minus_expected": n_class - exp, "luck_shortfall_share_mean": float(np.mean(sf)) if sf else float("nan"),
             "luck_shortfall_share_max": float(np.max(sf)) if sf else float("nan"), "n_units_with_benchmark": len(sf), "compact_registry": bool(compact_registry),
             "n_units_frame_benchmark": int(sum(1 for u in units if u.fill_at == "signal_close" and LK.needs_frame_benchmark(u))), "n_sets": int(n_sets), "date_range": date_range,
             "luck_share": float(luck_share), "luck_n_sampled": est["n_sampled"], "luck_n_classified_outside_sample": int(sum(1 for x in luck_all if not x[7])), "luck_se": est["se"], "luck_lo90": est["lo90"], "luck_hi90": est["hi90"],
             "big_root": str(big_dir) if big_dir is not None else "", "merged_max_bytes": int(merged_max_bytes), "header_sides": raw_header.get("sides", ""), "header_frames": raw_header.get("frames", ""),
             "header_entry": ("pullback level %g wait %d trigger %s" % (raw_header["entry_mode"]["level"], raw_header["entry_mode"]["wait"], raw_header["entry_mode"]["trigger"])) if raw_header.get("entry_mode") else "",
             "wall_seconds": round(time.time() - t_start, 1), "smoke": bool(smoke), "data_hash_full": dh, "cost_model": dl.COST_MODEL, "unit_list_sha256": list_sha,
             "trades_file": "tables/trades_classified_units.csv.gz" if classified_trades_only else "tables/trades_all_units.csv.gz", "classified_trades_only": bool(classified_trades_only), "trades_file_sha256": trades_sha, "registry_file": reg_path, "registry_rows": len(units), "workers": int(workers),
             "n_charts_history_start_differs": int(sum(1 for m in metas if m["history_start_differs"])), "n_units_zone1_empty_after_warmup": int(sum(m["n_zone1_empty"] for m in metas)),
             "next_open_trades": int(sum(m["nx_n"] for m in metas)), "next_open_worse_r_mean": (sum(m["nx_sum"] for m in metas) / sum(m["nx_n"] for m in metas)) if sum(m["nx_n"] for m in metas) else float("nan"),
             "next_bar_not_at_close_share": (sum(m["nxc_sum"] for m in metas) / sum(m["nxc_n"] for m in metas)) if sum(m["nxc_n"] for m in metas) else float("nan")}
    if from_date is not None:
        notes["from_date"] = str(from_date)                                          # only when given: earlier runs' notes stay as they were
    if stress_trades:
        notes["stress_trades"] = True
        notes["stress_trades_file"] = "tables/trades_stress_all_units.csv.gz"
        notes["stress_trades_file_sha256"] = mg["stress_trades_sha"]
    if include_financing:
        notes["trades_file_extra_column"] = "financing_r"
    bf = tree_files(big_dir) if big_dir is not None else []
    if big_dir is not None:                                                         # G4: runs/<run_id>/ keeps the SHA-256 and size of every file under the big root
        (run.dir / "big_files.json").write_text(json.dumps({"big_root": str(big_dir), "files": [{"path": p_, "bytes": sz, "sha256": sh} for p_, sz, sh in bf]}, indent=1) + "\n", encoding="utf-8")
        outputs.append(str(run.dir / "big_files.json"))
        notes["big_files"] = len(bf)
        notes["big_bytes"] = int(sum(sz for _, sz, _ in bf))
    text = summary_text(notes, run.run_id, period, list_sha, trades_sha, reg_path)
    (run.dir / "summary.txt").write_text(text, encoding="utf-8")
    outputs.append(str(run.dir / "summary.txt"))
    runlog.finish_run(run, outputs, "ok" if not notes["n_units_error"] else "ok_with_unit_errors", notes=notes)
    if exact:
        G.spend_exact(gate_state_dir, addendum_id, run.run_id)                      # only now: all units have run and the tables are written
    say("done: %d units run, %d classified, expected by luck %.3f (counted; bell-shape %.3f), %d errors (%.0fs)" % (notes["n_units_run"], n_class, exp_cnt, exp, notes["n_units_error"], time.time() - t_start))
    return {"run_id": run.run_id, "run_dir": str(run.dir), **notes}


def extra_code_files(units) -> list:
    """C6: every indicator module the list uses, and pine_ta.py."""
    shorts = sorted({c.indicator for u in units for c in u.components})
    out = ["research/p3_videoset_d/pine_ta.py", "research/p3_videoset_d/roles.py"]
    for s_ in shorts:
        out.append(("research/p3_exact/ind_%s.py" if s_.startswith("fixture_") else "research/p3_videoset_d/ind_%s.py") % s_)
    return sorted(set(out))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- technical rehearsal (C4)
def rehearse(list_path, sha256: str, out_dir, *, loader=None, afford=None, log=print, from_date: str = None) -> dict:
    """Discovery period only. For every unit: indicators, entry and exit events, warm-up; writes ONE csv (unit id, bars, warm-up end index, long and short entry events after the warm-up, bars on which an
    own stop / target level is missing at an event, error text, seconds). No trade is simulated, no R, no statistic, no luck, nothing registered, no run ID."""
    t0 = time.time()
    units, header, list_sha = U.load_unit_list(list_path, sha256)
    flag = afford or affordable_flag
    loader = loader or DATA.prepare
    if from_date is not None:
        loader = cutting_loader(loader, from_date_ts(from_date))
    rows, pair_rows, overlap_rows = [], [], []
    try:
        raw_header = json.loads(Path(list_path).read_text(encoding="utf-8"))
    except Exception:                                                      # noqa: BLE001
        raw_header = {}
    pairs = raw_header.get("same_as_pairs") or []
    groups = make_groups(units)
    for gi, key, us in groups:
        charts, caches = {}, {}
        for u in us:
            t1 = time.time()
            row = {"unit_id": u.unit_id, "bars": "", "warmup_end_index": "", "entry_events_long_after_warmup": "", "entry_events_short_after_warmup": "", "level_missing_at_event": "", "both_marks_candles_after_warmup": "", "error": ""}
            try:
                bad = [(u.instrument, tf) for tf in ((u.tf, u.htf) if u.htf else (u.tf,)) if flag(u.instrument, tf) is False]
                if bad:
                    raise NotAffordable("not affordable: %s" % bad)
                ck = (u.instrument, u.tf)
                if ck not in charts:
                    charts[ck] = loader(u.instrument, u.tf, "discovery")
                chart, htf = charts[ck], None
                if u.htf:
                    if (u.instrument, u.htf) not in charts:
                        charts[(u.instrument, u.htf)] = loader(u.instrument, u.htf, "discovery")
                    htf = charts[(u.instrument, u.htf)]
                ev = E.unit_events(u, chart, htf, cache=caches.setdefault((u.instrument, u.tf, u.htf), E.ChartCache()))
                w = ev["warmup"]
                lo, sh = ev["lo"].copy(), ev["sh"].copy()
                lo[: w + 1] = False
                sh[: w + 1] = False
                miss = 0
                for lv_l, lv_s in ((ev["stop_l"], ev["stop_s"]), (ev["tgt_l"], ev["tgt_s"])):
                    if lv_l is not None:
                        miss += int((lo & ~np.isfinite(np.asarray(lv_l, np.float64))).sum() + (sh & ~np.isfinite(np.asarray(lv_s, np.float64))).sum())
                bm = ev.get("both_marks")
                if bm is not None:
                    bm = np.asarray(bm, bool).copy()
                    bm[: w + 1] = False
                    row["both_marks_candles_after_warmup"] = int(bm.sum())
                row.update({"bars": len(chart.t), "warmup_end_index": w, "entry_events_long_after_warmup": int(lo.sum()), "entry_events_short_after_warmup": int(sh.sum()),
                            "level_missing_at_event": miss})
            except Exception as e:                      # noqa: BLE001
                row["error"] = "%s: %s" % (type(e).__name__, e)
            row["seconds"] = round(time.time() - t1, 3)
            rows.append(row)
        # H3 / H4: the pairs of the list's header on this chart, and the pattern overlap counts (discovery bars, counts only)
        ck = (key[0], key[1])
        if ck in charts and not key[2]:
            try:
                from . import make_level as ML
                cch = caches.setdefault((key[0], key[1], None), E.ChartCache())
                if pairs:
                    pair_rows += ML.check_same_as_pairs_on_chart(pairs, charts[ck], cch)
                pu = [u for u in us if any(c.indicator == "pattern_scan" for c in u.components)]
                if pu:
                    overlap_rows.append({"instrument": key[0], "tf": key[1], **ML.pattern_overlap_on_chart(charts[ck], cch, pu[0])})
            except Exception as e:                  # noqa: BLE001 - recorded as a row of the pair file, the rehearsal goes on
                pair_rows.append({"instrument": key[0], "tf": key[1], "direction_dropped": "", "same_as_signal": "", "difference": "check failed: %s: %s" % (type(e).__name__, e)})
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    p = out / "rehearsal.csv"
    p.write_text("# technical rehearsal (no trade simulated) | unit list sha256 %s | discovery period%s\n" % (list_sha, "" if from_date is None else " | from %s" % from_date) + df.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    total = time.time() - t0
    dfp = pd.DataFrame(pair_rows, columns=["instrument", "tf", "direction_dropped", "same_as_signal", "difference"])
    (out / "rehearsal_same_as.csv").write_text("# same-as pairs of the list header that differ on a chart (%d pairs in the header) | unit list sha256 %s\n" % (len(pairs), list_sha) + dfp.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    dfo = pd.DataFrame(overlap_rows)
    (out / "rehearsal_pattern_overlap.csv").write_text("# pattern_scan: bars after the warm-up with more than one bullish / bearish per-pattern mark (counts only) | unit list sha256 %s\n" % list_sha + dfo.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    log("rehearsal: %d units, %d with an error, %d same-as pair rows that differ, total %.1f s -> %s" % (len(df), int((df["error"] != "").sum()), len(dfp), total, p))
    return {"path": str(p), "n_units": len(df), "n_errors": int((df["error"] != "").sum()), "seconds": total, "frame": df, "pair_frame": dfp, "overlap_frame": dfo, "n_pairs_in_header": len(pairs)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--units", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--period", default="discovery", choices=["discovery", "exact"])
    ap.add_argument("--addendum-id", default=None, help="period exact only: the addendum id of gate.py open-exact")
    ap.add_argument("--run-id", default=None, help="a run folder that exists and is not finished is continued")
    ap.add_argument("--run-prefix", default="P3")
    ap.add_argument("--n-sets", type=int, default=LK.N_SETS)
    ap.add_argument("--luck-share", type=float, default=1.0, help="F5: benchmark only for the units whose SHA-256 of the unit id falls in the lowest share Q (plus every classified unit); expected = sum / Q with a 90%% range")
    ap.add_argument("--big-root", default=None, help="G4: folder for the bulky per-unit tables and the part files (one subfolder per run); runs/<run_id>/ keeps run.json, summary.txt, the classified units' tables and big_files.json")
    ap.add_argument("--classified-trades-only", action="store_true", help="G2 (off by default): the per-trade file holds the classified units only (tables/trades_classified_units.csv.gz); by default it is the full tables/trades_all_units.csv.gz")
    ap.add_argument("--table-parts", action="store_true", help="G1 (off by default): the bulky per-unit tables are written as compressed part files <stem>.partNNN.csv.gz; by default they are plain csv with the main copy's names")
    ap.add_argument("--compact-registry", action="store_true", help="G3 (off by default): the registry rows have the compact columns; by default the main copy's full runcommon.REG_COLS")
    ap.add_argument("--merged-max-mb", type=int, default=MERGE_MAX_BYTES // (1024 * 1024), help="G1, with --table-parts: a merged table is cut into files of at most this many MB of uncompressed text")
    ap.add_argument("--include-financing", action="store_true")
    ap.add_argument("--from", dest="from_date", default=None, metavar="YYYY-MM-DD", help="opt-in: drop every candle opened before 00:00 UTC of this date right after each chart is loaded (before indicators, warm-up, events, trades, luck); recorded in the settings only when given")
    ap.add_argument("--stress-trades", action="store_true", help="opt-in: the PLAN 5 stress case is run for EVERY unit and its trades written to tables/trades_stress_all_units.csv.gz (same columns as the main per-trade file)")
    ap.add_argument("--workers", type=int, default=1, help="processes; the groups (chart = instrument, bar size, higher bar size) are spread over them")
    ap.add_argument("--rehearse", default=None, help="technical rehearsal into DIR: indicators and events only, no trade; discovery period only")
    ap.add_argument("--smoke", default=None, help="scratch root: runs go to DIR/runs, registry rows to DIR, nothing is registered for real; not with --period exact")
    a = ap.parse_args(argv)
    smoke = a.smoke is not None
    if a.from_date is not None:
        try:
            from_date_ts(a.from_date)
        except FromDateRefused as e:
            ap.error(str(e))
    if smoke and a.period == dl.EXACT_PERIOD:
        ap.error("--smoke cannot be combined with --period exact")
    if a.rehearse is not None:
        if a.period == dl.EXACT_PERIOD or a.addendum_id or smoke or a.run_id:
            ap.error("--rehearse is discovery only and takes no addendum id, run id or smoke root")
        res = rehearse(a.units, a.sha256, a.rehearse, from_date=a.from_date)
        print("REHEARSAL units=%d errors=%d seconds=%.1f" % (res["n_units"], res["n_errors"], res["seconds"]))
        return res
    out_root = (Path(a.smoke) / "runs") if smoke else None
    res = run_level(a.units, a.sha256, out_root, period=a.period, run_id=a.run_id, run_prefix=a.run_prefix, n_sets=a.n_sets, include_financing=a.include_financing, luck_share=a.luck_share, big_root=a.big_root,
                    merged_max_bytes=a.merged_max_mb * 1024 * 1024, smoke=smoke, argv=argv, addendum_id=a.addendum_id, workers=a.workers, classified_trades_only=a.classified_trades_only, table_parts=a.table_parts, compact_registry=a.compact_registry, from_date=a.from_date, stress_trades=a.stress_trades)
    print("RESULT %s units=%d classified=%d expected_by_luck_counted=%.3f expected_by_luck_bell=%.3f" % (res["run_id"], res["n_units_run"], res["n_classified"], res["expected_by_luck_counted"], res["expected_by_luck"]))
    return res


if __name__ == "__main__":
    main()
