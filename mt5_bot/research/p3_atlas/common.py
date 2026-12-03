# -*- coding: utf-8 -*-
"""Shared helpers of the phase-3 market behaviour atlas and the yardsticks (batch 1).

DISCOVERY DATA ONLY: bars enter exclusively through ``dataloader.load_bars(..., period="discovery")``
(per-track clip, refuses instruments without a track). Nothing is generated, filled or altered; H4 is a
resampling of real H1 bars. Every table file starts with a ``# run ... | data ...`` line.
"""
from __future__ import annotations

import hashlib
import multiprocessing as mp
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from sim import costs as _costs  # noqa: E402
from sim import features as F  # noqa: E402

REPO = os.environ.get("P3_REPO", dl.DEFAULT_REPO)
EXPORT = os.environ.get("P3_EXPORT", "mt5bot_export")
OUT = Path(os.environ.get("P3_ATLAS_OUT", str(HERE)))          # dev runs may redirect outputs
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
UNIVERSE_CSV = MT5 / "reports" / "universe_groups.csv"
COMMISSION_CSV = MT5 / "research" / "p1_data_inventory" / "commission_published.csv"
SPREAD_TSV = Path(REPO) / EXPORT / "small" / "spread_by_hour_ticks.tsv"
TFS = ("H1", "H4", "D1")
MIN_GROUP = 5
PRICE_COLS = ["time", "open", "high", "low", "close", "tick_volume"]
H4_SECONDS = 14400
STEP = {"H1": 3600, "H4": 14400, "D1": 86400}
NPROC = int(os.environ.get("P3_NPROC", "4"))
LIMIT = int(os.environ.get("P3_LIMIT", "0"))      # smoke runs only: keep first N instruments per group


# ------------------------------------------------------------------------------------------
# universe
# ------------------------------------------------------------------------------------------
def select_universe(g: pd.DataFrame, tf: str) -> pd.DataFrame:
    """Rows usable on timeframe ``tf``: track long/recent, not a duplicate contract, affordable on tf.
    H1 is long track only (brief: recent track D1 and H4 only)."""
    g = g[g["track"].isin(["long", "recent"]) & (g["group"] != "duplicate_contract")]
    g = g[pd.to_numeric(g["affordable_" + tf], errors="coerce") == 1]
    if tf == "H1":
        g = g[g["track"] == "long"]
    return g.reset_index(drop=True)


def active_groups(g: pd.DataFrame, tf: str, min_n: int = MIN_GROUP) -> list:
    """[(track, group, DataFrame of its instruments)] with at least ``min_n`` instruments on tf."""
    u = select_universe(g, tf)
    out = []
    for (tr, grp), d in u.groupby(["track", "group"], sort=True):
        if len(d) >= min_n:
            out.append((tr, grp, d.sort_values("symbol").reset_index(drop=True)))
    return out


def universe_table() -> pd.DataFrame:
    return pd.read_csv(UNIVERSE_CSV)


def all_tasks(tfs=TFS):
    """[(tf, track, group, row dict)] for every instrument of every active group."""
    g = universe_table()
    out = []
    for tf in tfs:
        for tr, grp, d in active_groups(g, tf):
            if LIMIT:
                d = d.head(LIMIT)
            for r in d.to_dict("records"):
                out.append((tf, tr, grp, r))
    return out


# ------------------------------------------------------------------------------------------
# bars
# ------------------------------------------------------------------------------------------
def resample_h4(h1: pd.DataFrame) -> pd.DataFrame:
    """H4 bars from real H1 bars on the raw server-time axis: bucket = time - time % 14400.
    open = first open, high = max, low = min, close = last close, tick_volume = sum. Only COMPLETED
    buckets are kept: every bucket followed by a later bucket is complete (hours the market was closed
    simply have no H1 bar); the last bucket is kept only if it holds the bucket's last hour."""
    t = h1["time"].to_numpy(np.int64)
    if len(t) == 0:
        return h1.iloc[:0].copy()
    key = t - t % H4_SECONDS
    first = np.concatenate(([0], np.nonzero(np.diff(key) != 0)[0] + 1))
    last = np.concatenate((first[1:] - 1, [len(t) - 1]))
    out = pd.DataFrame({
        "time": key[first],
        "open": h1["open"].to_numpy()[first],
        "high": np.maximum.reduceat(h1["high"].to_numpy(), first),
        "low": np.minimum.reduceat(h1["low"].to_numpy(), first),
        "close": h1["close"].to_numpy()[last],
        "tick_volume": np.add.reduceat(h1["tick_volume"].to_numpy().astype(np.int64), first)})
    if t[-1] != key[-1] + H4_SECONDS - 3600:          # final bucket lacks its last hour: not completed
        out = out.iloc[:-1]
    return out.reset_index(drop=True)


def load_unit(file_name: str, tf: str) -> pd.DataFrame:
    """Discovery bars of one unit on tf (H4 = resampled H1), sparse early history trimmed."""
    base = "D1" if tf == "D1" else "H1"
    b = dl.load_bars(REPO, EXPORT, base, file_name, period="discovery")
    b = F.trim_sparse_history(b[PRICE_COLS])
    if tf == "H4":
        b = resample_h4(b)
    return b.reset_index(drop=True)


# ------------------------------------------------------------------------------------------
# costs
# ------------------------------------------------------------------------------------------
_COST = {}


def cost_tables():
    """(SpreadTable, {symbol: round-trip commission in POINTS (NaN = not established)})."""
    if "s" not in _COST:
        _COST["s"] = _costs.SpreadTable.from_tsv(SPREAD_TSV)
        c = pd.read_csv(COMMISSION_CSV)
        _COST["c"] = dict(zip(c["symbol"], pd.to_numeric(c["round_trip_commission_points"], errors="coerce")))
    return _COST["s"], _COST["c"]


def commission_price_table(symbol: str):
    """({symbol: price units per round trip}, known?) ; NaN commission is treated as 0 (spread only)."""
    st, ct = cost_tables()
    pts = ct.get(symbol, np.nan)
    known = bool(np.isfinite(pts))
    return {symbol: (float(pts) * st.points[symbol] if known else 0.0)}, known


def spread_only_symbols(symbols) -> list:
    st, ct = cost_tables()
    return sorted(s for s in symbols if not np.isfinite(ct.get(s, np.nan)))


# ------------------------------------------------------------------------------------------
# statistics helpers
# ------------------------------------------------------------------------------------------
def auc_from_ranks(ranks: np.ndarray, pos: np.ndarray) -> float:
    """Rank-based AUC (Mann-Whitney) = P(x_pos > x_neg) + 0.5 P(tie); ranks are average ranks of x."""
    n1 = int(pos.sum())
    n0 = len(pos) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return float((ranks[pos].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def auc(x, y) -> float:
    """AUC of feature x for separating y (True) from the rest; non-finite x dropped."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=bool)
    m = np.isfinite(x)
    x, y = x[m], y[m]
    if len(x) == 0:
        return float("nan")
    return auc_from_ranks(rankdata(x), y)


def auc_directional(a: float) -> tuple:
    """(max(AUC, 1-AUC), sign) ; sign '+' when high values of the feature go with the positive class."""
    if not np.isfinite(a):
        return float("nan"), ""
    return max(a, 1.0 - a), ("+" if a >= 0.5 else "-")


def variance_ratio(close, q: int) -> float:
    """VR(q) = Var(overlapping q-bar log returns) / (q Var(1-bar log returns)). NaN if prices <= 0."""
    c = np.asarray(close, dtype=np.float64)
    if len(c) <= q + 2 or not np.all(c > 0):
        return float("nan")
    lp = np.log(c)
    v1 = np.var(np.diff(lp), ddof=1)
    if v1 <= 0:
        return float("nan")
    sq = lp[q:] - lp[:-q]
    return float(np.var(sq, ddof=1) / (q * v1))


def sign_autocorr(close, q: int) -> float:
    """Lag-1 autocorrelation of the sign of NON-overlapping q-bar returns (blocks start at bar 0)."""
    c = np.asarray(close, dtype=np.float64)
    if not np.all(c > 0) or len(c) < 4 * q:
        return float("nan")
    lp = np.log(c[::q])
    s = np.sign(np.diff(lp))
    a, b = s[:-1], s[1:]
    m = (a != 0) & (b != 0)
    a, b = a[m], b[m]
    if len(a) < 10 or a.std() == 0 or b.std() == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def tercile_persistence(x, h: int = 40) -> dict:
    """P(top third at t+h | top third at t) and the same for the bottom third. Thirds are the instrument's
    own full-discovery terciles of x (description, not a signal). Pairs need both values finite."""
    x = np.asarray(x, dtype=np.float64)
    ok = np.isfinite(x)
    out = dict(n_top=0, n_top_stay=0, n_bot=0, n_bot_stay=0, share_top=np.nan, share_bot=np.nan)
    if ok.sum() < 3 * h or len(x) <= h:
        return out
    lo, hi = np.quantile(x[ok], [1 / 3, 2 / 3])
    top, bot = x > hi, x < lo
    out["share_top"], out["share_bot"] = float(top[ok].mean()), float(bot[ok].mean())
    pair = ok[:-h] & ok[h:]
    for nm, m in (("top", top), ("bot", bot)):
        a, b = m[:-h][pair], m[h:][pair]
        out["n_" + nm] = int(a.sum())
        out["n_%s_stay" % nm] = int((a & b).sum())
    return out


# --- time buckets ---------------------------------------------------------------------------
def hour_of_week(t) -> np.ndarray:
    wd, hr = _costs.weekday_hour(t)
    return (wd * 24 + hr).astype(np.int64)


def weekday_of(t) -> np.ndarray:
    return _costs.weekday_hour(t)[0].astype(np.int64)


def tom_bucket(t) -> np.ndarray:
    """D1 turn-of-month bucket: 0 first 3 trading days of the calendar month (bars present), 1 last 3
    (bars present, not already in the first 3), 2 the rest; -1 for the first calendar month of the
    series (it may be incomplete)."""
    t = np.asarray(t, dtype=np.int64)
    ym = pd.to_datetime(t, unit="s").to_period("M").astype("int64").to_numpy()
    s = pd.Series(np.arange(len(t)))
    pos = s.groupby(ym).cumcount().to_numpy()
    rev = s.groupby(ym).cumcount(ascending=False).to_numpy()
    b = np.where(pos < 3, 0, np.where(rev < 3, 1, 2))
    if len(t):
        b = np.where(ym == ym[0], -1, b)
    return b.astype(np.int64)


def half_index(t) -> np.ndarray:
    """0 = first half, 1 = second half of the instrument's discovery period (midpoint in time)."""
    t = np.asarray(t, dtype=np.int64)
    mid = t.min() + (t.max() - t.min()) / 2.0
    return (t >= mid).astype(np.int64)


def bucket_sums(bucket, x, nb: int):
    """Per bucket (0..nb-1): n, sum, sum of squares, sum of |x| over finite x and bucket >= 0."""
    bucket = np.asarray(bucket, dtype=np.int64)
    x = np.asarray(x, dtype=np.float64)
    m = np.isfinite(x) & (bucket >= 0)
    b, v = bucket[m], x[m]
    n = np.bincount(b, minlength=nb).astype(np.float64)
    return n, np.bincount(b, v, nb), np.bincount(b, v * v, nb), np.bincount(b, np.abs(v), nb)


def t_from_sums(n, s, ss, min_n: int = 30):
    """t statistic of the mean from sums (NaN when n < min_n or zero variance)."""
    n, s, ss = (np.asarray(a, dtype=np.float64) for a in (n, s, ss))
    with np.errstate(all="ignore"):
        mean = s / n
        var = (ss - n * mean ** 2) / (n - 1)
        t = mean / np.sqrt(var / n)
    t = np.where((n >= min_n) & (var > 0), t, np.nan)
    return t


def flag_both_halves(t1, t2, thr: float = 3.0):
    """|t| > thr in BOTH halves with the same sign."""
    t1, t2 = np.asarray(t1, dtype=np.float64), np.asarray(t2, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        return (np.abs(t1) > thr) & (np.abs(t2) > thr) & (np.sign(t1) == np.sign(t2))


def corr_or_nan(a, b) -> float:
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 3 or a[m].std() == 0 or b[m].std() == 0:
        return float("nan")
    return float(np.corrcoef(a[m], b[m])[0, 1])


def quartiles(x) -> dict:
    x = np.asarray(x, dtype=np.float64)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return dict(q25=np.nan, q50=np.nan, q75=np.nan, p90=np.nan)
    q = np.quantile(x, [0.25, 0.5, 0.75, 0.9])
    return dict(q25=float(q[0]), q50=float(q[1]), q75=float(q[2]), p90=float(q[3]))


# ------------------------------------------------------------------------------------------
# parallel map, context, output
# ------------------------------------------------------------------------------------------
def _safe(fn_args):
    fn, arg = fn_args
    try:
        return fn(arg)
    except FileNotFoundError as e:
        return {"error": "FileNotFoundError: %s" % e, "skipped": True}
    except Exception as e:          # noqa: BLE001 - recorded, step skipped for that unit (rule 7)
        return {"error": "%s: %s" % (type(e).__name__, e), "trace": traceback.format_exc(limit=3)}


def pool_map(fn, tasks, nproc: int = None):
    """Map fn over tasks in forked workers (single-threaded numpy each); results in task order."""
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    nproc = nproc or NPROC
    items = [(fn, a) for a in tasks]
    if nproc <= 1 or len(items) <= 1:
        return [_safe(it) for it in items]
    ctx = mp.get_context("fork")
    with ctx.Pool(nproc) as p:
        return list(p.imap(_safe, items, chunksize=1))


class Ctx:
    """One study = one run. Holds the run, the footer and the output helpers."""

    def __init__(self, study: str, script: str, args=None, runs_root=None):
        self.study = study
        self.t0 = time.time()
        self.dh = dl.data_hash(REPO, EXPORT)
        self.run = runlog.new_run("P3", script=script, args=args if args is not None else sys.argv[1:],
                                  data_hash=self.dh, export_name=EXPORT, runs_root=runs_root)
        self.run["study"] = study
        self.date_range = "pending"
        self.outputs = []
        self.errors = []
        TABLES.mkdir(parents=True, exist_ok=True)
        FIGURES.mkdir(parents=True, exist_ok=True)

    @property
    def run_id(self):
        return self.run.run_id

    def set_range(self, t0, t1):
        self.date_range = "%s .. %s (discovery)" % (dl.epoch_text(t0, True), dl.epoch_text(t1, True))

    @property
    def footer(self):
        return runlog.figure_footer(self.run_id, self.dh, self.date_range)

    def table(self, df: pd.DataFrame, name: str):
        p = TABLES / name
        write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p

    def figure(self, fig, name: str):
        fig.text(0.005, 0.004, self.footer, fontsize=6, color="#444444", ha="left", va="bottom")
        p = FIGURES / name
        fig.savefig(p, dpi=110)
        self.outputs.append(str(p))
        return p

    def finish(self, extra=None):
        runlog.finish_run(self.run, self.outputs, "ok" if not self.errors else "ok_with_skips",
                          notes={"wall_seconds": round(time.time() - self.t0, 1), "n_unit_errors": len(self.errors),
                                 "date_range": self.date_range, **(extra or {})})
        return self.run_id


def write_table(df: pd.DataFrame, path, footer: str):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# %s\n" % footer)
        df.to_csv(f, index=False, lineterminator="\n", float_format="%.6g")


def read_table(path) -> pd.DataFrame:
    return pd.read_csv(path, comment="#")


def collect(results, tasks, ctx: Ctx):
    """Split worker results into ok dicts and recorded errors (kept in ctx.errors)."""
    ok = []
    for r, tk in zip(results, tasks):
        if isinstance(r, dict) and "error" in r:
            ctx.errors.append({"tf": tk[0], "track": tk[1], "group": tk[2], "symbol": tk[3]["symbol"],
                               "error": r["error"]})
        else:
            ok.append(r)
    return ok


def write_errors(ctx: Ctx):
    df = pd.DataFrame(ctx.errors if ctx.errors else [], columns=["tf", "track", "group", "symbol", "error"])
    ctx.table(df, "%s_skipped_units.csv" % ctx.study.lower())


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def unit_meta(row, tf, tr, grp, u: pd.DataFrame) -> dict:
    return {"symbol": row["symbol"], "file_name": row["file_name"], "track": tr, "group": grp, "tf": tf,
            "n_bars": int(len(u)), "t_first": int(u["time"].iloc[0]) if len(u) else 0,
            "t_last": int(u["time"].iloc[-1]) if len(u) else 0}


def range_of(oks):
    t0 = min(o["meta"]["t_first"] for o in oks if o["meta"]["n_bars"])
    t1 = max(o["meta"]["t_last"] for o in oks if o["meta"]["n_bars"])
    return t0, t1
