# -*- coding: utf-8 -*-
"""Bars, costs and outcomes for stage 1 (run log D-031 conventions). DISCOVERY DATA ONLY: bars enter
through ``dataloader.load_bars(..., period="discovery")`` (via ``p3_atlas.common`` constants).

(1) History start: on every timeframe an instrument starts at the first calendar year in which its H1
    series has >= 1,000 bars (start year taken from the H1 series, also for H4 and D1).
(2) Cost on H4 / D1: every bar's spread = median spread of the first hour at or after the bar's open whose
    median is <= 2 x the instrument's all-hours median (``SpreadTable.overall``); entry price stays the bar
    open. H1: the bar's own hour spread; a signal whose ENTRY bar (i+1) sits in an hour failing the test is
    not taken (outcome NaN).
(3) Commission from commission_published.csv (NaN = spread only = 0).
Exits use the same per-bar spread array as entries (see findings: decision list).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402  (helpers only; no outputs are written through it)
from research.p3_search import mining as M  # noqa: E402
from sim import features as F  # noqa: E402
from sim.costs import weekday_hour  # noqa: E402
from sim.features import atr_wilder  # noqa: E402
from sim.outcomes import STANDARD_EXITS, simulate_outcomes, OutcomeSet  # noqa: E402

SPREAD_FACTOR = 2.0
BOUNDARY = {"long": 1356998400, "recent": 1577836800}      # 2013-01-01 / 2020-01-01 00:00 (part B starts)
PRICE_COLS = C.PRICE_COLS


def first_good_year(times, min_bars: int = F.SPARSE_MIN_BARS):
    """First calendar year with >= min_bars bars, or None."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) == 0:
        return None
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    ys, cnt = np.unique(years, return_counts=True)
    good = ys[cnt >= min_bars]
    return int(good[0]) if len(good) else None


class NoHistory(Exception):
    """No calendar year qualifies (D-034): the instrument is left out of the timeframe."""


def first_good_year_h1(times, min_bars: int = F.SPARSE_MIN_BARS, min_hourly: float = 0.5):
    """D-034 (a): first calendar year with >= min_bars bars AND at least half of the steps between
    consecutive bars of that year exactly 3,600 s; None if there is none."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) < 2:
        return None
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    for y in np.unique(years):
        tt = t[years == y]
        if len(tt) >= min_bars and len(tt) > 1 and (np.diff(tt) == 3600).mean() >= min_hourly:
            return int(y)
    return None


# M15 history start: PROPOSAL of the data module (run-log DT-006), by analogy with D-034 (a). Constants are named so
# that a decision of the lead changes them in one place. Applied by load_unit(..., "M15") unless m15_history_rule=False.
M15_MIN_BARS = 4000
M15_MIN_STEP_SHARE = 0.5
M15_RULE_NAME = "m15-proposal-DT-006"


def first_good_year_m15(times, min_bars: int = M15_MIN_BARS, min_step: float = M15_MIN_STEP_SHARE):
    """First calendar year with >= min_bars bars AND at least `min_step` of the steps between consecutive bars of
    that year exactly 900 s; None if there is none (same construction as first_good_year_h1)."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) < 2:
        return None
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    for y in np.unique(years):
        tt = t[years == y]
        if len(tt) >= min_bars and len(tt) > 1 and (np.diff(tt) == 900).mean() >= min_step:
            return int(y)
    return None


def resolve_file_name(name: str) -> str:
    """A unit given as file name or as symbol -> the file name (universe_groups.csv); unknown names are returned
    unchanged (the loader then raises as before)."""
    g = C.universe_table()
    if (g["file_name"] == name).any():
        return name
    m = g.loc[g["symbol"] == name, "file_name"]
    return str(m.iloc[0]) if len(m) else name


def first_good_year_d1(bars: pd.DataFrame, min_bars: int = 200, max_flat: float = 0.05):
    """D-034 (b): first calendar year with >= 200 D1 bars and fewer than 5% with high == low."""
    if len(bars) == 0:
        return None
    t = bars["time"].to_numpy(np.int64)
    years = pd.to_datetime(t, unit="s").year.to_numpy()
    flat = (bars["high"].to_numpy() == bars["low"].to_numpy())
    for y in np.unique(years):
        m = years == y
        if m.sum() >= min_bars and flat[m].mean() < max_flat:
            return int(y)
    return None


BROKEN_RULE_NAME = "D-046"


def broken_bar_mask(b: pd.DataFrame) -> np.ndarray:
    """D-046: True for a bar with any price (open, high, low, close) at or below zero or not finite."""
    px = b[["open", "high", "low", "close"]].to_numpy(np.float64)
    return ~np.all(np.isfinite(px) & (px > 0.0), axis=1)


def apply_broken_bar_rule(b: pd.DataFrame, name: str = "unit", tf: str = "") -> pd.DataFrame:
    """D-046: the history of the series starts after its LAST broken bar. Nothing is repaired or replaced; the bars
    after the cut are returned unchanged (row slice only). attrs: broken_bars (count in the frame given),
    broken_bar_cut (time of the last broken bar, None if there is none), broken_bar_rule, broken_bars_lost
    (bars removed by the cut). Raises NoHistory when no bar is left."""
    m = broken_bar_mask(b)
    n = int(m.sum())
    attrs = dict(b.attrs)
    if n == 0:
        b.attrs.update(broken_bars=0, broken_bar_cut=None, broken_bar_rule=BROKEN_RULE_NAME, broken_bars_lost=0)
        return b
    last = int(np.flatnonzero(m)[-1])
    cut = int(b["time"].iloc[last])
    out = b.iloc[last + 1:].reset_index(drop=True)
    if len(out) == 0:
        raise NoHistory("D-046: no bar after the last broken bar of %s %s" % (name, tf))
    out.attrs.update(attrs)
    out.attrs.update(broken_bars=n, broken_bar_cut=cut, broken_bar_rule=BROKEN_RULE_NAME, broken_bars_lost=last + 1)
    return out


# ------------------------------------------------------------------------------------------
# price-step rules D-056 / D-057 (programme v1.23 data note). Start date from the instrument's OWN D1 file only.
# ------------------------------------------------------------------------------------------
D057_ENABLED = True           # D-060: D-057 on by default (known limit: FRA40 2009-03-17 stays in the data).
D056_GROUPS_PREFIX = "share_"
D056_GROUPS = {"etf_us"}
D057_GROUPS = {"fx_major_minor", "fx_cross", "fx_exotic", "index", "commodity"}
D057_EXEMPT = {"VIX", "USDX"}      # D-061 v1.27: USDX neither judged nor used as corroboration
CONSEC_DAYS = 4
_STEP_CACHE = {}


def loader_rules_version(d057=None) -> str:
    """String a run records to say which loader rules it ran with."""
    on = D057_ENABLED if d057 is None else bool(d057)
    return "loader rules v5: D-034, D-035, M15, D-046, D-056" + (", D-057, D-061" if on else " (D-057, D-061 off)")


def _group_symbol(file_name: str):
    g = C.universe_table()
    m = g.loc[g["file_name"] == file_name]
    if not len(m):
        return None, None
    return str(m["group"].iloc[0]), str(m["symbol"].iloc[0])


def price_rules_of(file_name: str, d057=None) -> list:
    """Rules the loader applies to this instrument: ['D-056'] (share and fund), ['D-057', 'D-061'] (index except VIX),
    ['D-057'] (forex, commodity) or []. D-057 and D-061 only while enabled (``D057_ENABLED`` / ``d057``)."""
    grp, sym = _group_symbol(file_name)
    if grp is None:
        return []
    if grp.startswith(D056_GROUPS_PREFIX) or grp in D056_GROUPS:
        return ["D-056"]
    on = D057_ENABLED if d057 is None else d057
    if on and grp in D057_GROUPS and sym not in D057_EXEMPT and file_name not in D057_EXEMPT:
        return ["D-057", "D-061"] if grp == "index" else ["D-057"]
    return []


def price_rule_of(file_name: str, d057=None):
    r = price_rules_of(file_name, d057)
    return "+".join(r) if r else None


_IDX_CACHE = {}


def _period_kw(period: str = "discovery", lock: dict = None) -> dict:
    """Keyword arguments that carry a non-discovery period (research/p3_exact, period 'exact') through the preparation chain; empty for discovery, so every earlier call is unchanged.
    ``lock`` = {"candidate_id": ..., "marker_dir": ...} for dataloader.load_bars."""
    if period == "discovery":
        return {}
    return {"period": period, "lock": lock}


def index_corroboration(repo, export, period: str = "discovery", lock: dict = None) -> list:
    """[(symbol, days, returns)] of every index instrument (group index, track long or recent, VIX excluded) from its own raw D1 closes
    (discovery, D-034 and D-046 applied; no D-056/D-057/D-061 cut) so the result does not depend on evaluation order."""
    g = C.universe_table()
    g = g[(g["group"] == "index") & ~g["symbol"].isin(D057_EXEMPT) & ~g["file_name"].isin(D057_EXEMPT)]
    sig = []
    for fn in sorted(g["file_name"]):
        p = dl.find_bars_file(repo, export, "D1", fn)
        if p is not None:
            st = p.stat()
            sig.append((fn, st.st_mtime_ns, st.st_size))
    key = (str(repo), export, tuple(sig)) + (() if period == "discovery" else (period, str(sorted((lock or {}).items()))))
    if key in _IDX_CACHE:
        return _IDX_CACHE[key]
    out = []
    for fn, _, _ in sig:
        try:
            b = apply_broken_bar_rule(_load_unit_core(fn, "D1", repo, export, **_period_kw(period, lock)), fn, "D1")
        except Exception:                                # noqa: BLE001 - no usable discovery history: gives no corroboration
            continue
        c = b["close"].to_numpy(np.float64)
        r = np.full(len(c), np.nan)
        r[1:] = c[1:] / c[:-1] - 1.0
        dd = b["time"].to_numpy(np.int64) // 86400
        r[1:][np.diff(dd) > CONSEC_DAYS] = np.nan      # D-061 v1.27: a move across a data hole (> 4 calendar days) is no corroboration
        out.append((fn, b["time"].to_numpy(np.int64) // 86400, r))
    _IDX_CACHE.clear()
    _IDX_CACHE[key] = out
    return out


def price_step_info(file_name: str, repo=None, export=None, d057=None, period: str = "discovery", lock: dict = None) -> dict:
    """What the price-step rules find on the instrument's own D1 file (discovery, D-034 and D-046 applied): rule ('D-056', 'D-057',
    'D-057+D-061'), flagged_bars, last_flagged_time (epoch of the D1 bar), last_flagged_day, flagged_days, by_rule
    {rule: {flagged_bars, last_flagged_day, days}}, d1_missing, d1_no_history."""
    from research.common import price_rules as PR
    repo = repo or C.REPO
    export = export or C.EXPORT
    rules = price_rules_of(file_name, d057)
    info = {"rule": "+".join(rules) if rules else None, "flagged_bars": 0, "last_flagged_time": None, "last_flagged_day": None,
            "flagged_days": [], "by_rule": {}, "d1_missing": False, "d1_no_history": False}
    if not rules:
        return info
    p = dl.find_bars_file(repo, export, "D1", file_name)
    if p is None:
        info["d1_missing"] = True
        return info
    st = p.stat()
    key = (str(repo), export, file_name, info["rule"], st.st_mtime_ns, st.st_size,
           tuple((x[0], len(x[1])) for x in index_corroboration(repo, export, period, lock)) if "D-061" in rules else ()) + (() if period == "discovery" else (period,))
    if key in _STEP_CACHE:
        return dict(_STEP_CACHE[key])
    try:
        b = apply_broken_bar_rule(_load_unit_core(file_name, "D1", repo, export, **_period_kw(period, lock)), file_name, "D1")
    except NoHistory:
        info["d1_no_history"] = True
        _STEP_CACHE[key] = dict(info)
        return info
    o, c = b["open"].to_numpy(np.float64), b["close"].to_numpy(np.float64)
    tm = b["time"].to_numpy(np.int64)
    flagged = {}
    for rl in rules:
        if rl == "D-056":
            idx = PR.d056_bars(o, c)
        elif rl == "D-057":
            idx = PR.d057_bars(o, c)
        else:
            others = [x for x in index_corroboration(repo, export, period, lock) if x[0] != file_name]
            idx = PR.d061_bars(c, tm // 86400, others)
        flagged[rl] = idx
        if len(idx):
            info["by_rule"][rl] = {"flagged_bars": int(len(idx)), "last_flagged_day": str(pd.Timestamp(int(tm[idx[-1]]), unit="s").date()),
                                   "days": [str(pd.Timestamp(int(x), unit="s").date()) for x in tm[idx]]}
    allidx = np.unique(np.concatenate([v for v in flagged.values()])) if flagged else np.zeros(0, np.int64)
    if len(allidx):
        info.update(flagged_bars=int(len(allidx)), last_flagged_time=int(tm[allidx[-1]]),
                    last_flagged_day=str(pd.Timestamp(int(tm[allidx[-1]]), unit="s").date()),
                    flagged_days=[str(pd.Timestamp(int(x), unit="s").date()) for x in tm[allidx]])
    _STEP_CACHE[key] = dict(info)
    return info


def apply_price_step_rules(b: pd.DataFrame, file_name: str, tf: str, repo=None, export=None, d057=None, period: str = "discovery", lock: dict = None) -> pd.DataFrame:
    """History starts after the last flagged D1 bar, on every timeframe: bars with time < (flagged D1 bar time + 86,400 s) are dropped
    (the D1 bar is the whole day; H4 buckets divide 86,400, so no bucket is split). Row slice only; nothing adjusted.
    attrs['price_rule'] = dict(rule, flagged_bars, last_flagged_day, bars_dropped, tf, d1_missing, d1_no_history, rules_version)."""
    info = price_step_info(file_name, repo, export, d057, period, lock)
    attrs = dict(b.attrs)
    res = {"rule": info["rule"], "flagged_bars": info["flagged_bars"], "last_flagged_day": info["last_flagged_day"],
           "by_rule": info["by_rule"], "bars_dropped": 0, "tf": tf, "d1_missing": info["d1_missing"], "d1_no_history": info["d1_no_history"],
           "rules_version": loader_rules_version(d057)}
    if info["last_flagged_time"] is not None:
        cut = info["last_flagged_time"] + 86400
        keep = b["time"].to_numpy(np.int64) >= cut
        res["bars_dropped"] = int((~keep).sum())
        if res["bars_dropped"]:
            if not keep.any():
                raise NoHistory("%s: no bar after the last price step of %s %s" % (info["rule"], file_name, tf))
            b = b.loc[keep].reset_index(drop=True)
            b.attrs.update(attrs)
    b.attrs["price_rule"] = res
    return b


def load_unit(file_name: str, tf: str, repo=None, export=None, m15_history_rule: bool = True,
              broken_bar_rule: bool = True, price_step_rules: bool = True, d057=None, period: str = "discovery", lock: dict = None) -> pd.DataFrame:
    """Discovery bars of one unit on ``tf`` after the history-start rules (``_load_unit_core``), then the D-046
    broken-bar rule unless ``broken_bar_rule=False`` (then the frame is exactly the earlier one).

    D-046 on the frame of the requested timeframe: a bar with a price at or below zero or non-finite is broken, and
    the history starts after the last broken bar. H1 and D1 and M15 are their own native files. H4 is built from
    the H1 bars (after the D-034 start) by ``resample_h4`` (bucket = time - time % 14400, high = max, low = min); an
    H1 bar with a price <= 0 therefore makes its whole H4 bucket broken (low <= 0), so the cut falls on the bucket
    holding the last broken H1 bar and every kept H4 bar consists of H1 bars after it: no broken H1 bar leaks into
    a kept H4 bar. D1 is not built from H1 (own file), so its cut is independent of H1's.

    Then the price-step rules (``price_step_rules=True``, default): D-056 (share and fund instruments) and D-057 (forex, index, commodity
    except VIX; only while ``D057_ENABLED`` or ``d057=True``). The cut date comes from the instrument's own D1 file; the history on every
    timeframe starts after the flagged D1 day. ``df.attrs['price_rule']`` records what was done. ``price_step_rules=False`` gives the
    frame of the earlier loader.
    """
    b = _load_unit_core(file_name, tf, repo, export, m15_history_rule, **_period_kw(period, lock))
    if not broken_bar_rule:
        b.attrs.update(broken_bar_rule="off")
    else:
        b = apply_broken_bar_rule(b, file_name, tf)
    if not price_step_rules:
        b.attrs["price_rule"] = {"rule": "off", "rules_version": None}
        return b
    return apply_price_step_rules(b, resolve_file_name(file_name), tf, repo, export, d057, period, lock)


def _load_unit_core(file_name: str, tf: str, repo=None, export=None, m15_history_rule: bool = True, period: str = "discovery", lock: dict = None) -> pd.DataFrame:
    """Discovery bars of one unit on ``tf`` with the D-034 history start (H1/H4: hourly-year rule on the H1
    series; D1: rule on the D1 series). Raises NoHistory when no year qualifies.
    ``period`` (default "discovery") and ``lock`` ({"candidate_id", "marker_dir"} for dataloader.load_bars) are for research/p3_exact only (period "exact"); with the defaults the call is the earlier one.

    tf == "M15": native M15 bars from ``local/bars/M15`` (file name or symbol), the unit's track discovery cut
    (nothing after it leaves the loader, as for H1), and the M15 history start (``first_good_year_m15``, proposal
    DT-006: first year with >= 4,000 bars of which at least half follow the previous bar by 900 s) unless
    ``m15_history_rule=False``. ``df.attrs`` carries history_start_year and history_rule."""
    repo = repo or C.REPO
    export = export or C.EXPORT
    if tf == "M15":
        fn = resolve_file_name(file_name)
        b = dl.load_bars(repo, export, "M15", fn, period=period, **(lock or {}))[PRICE_COLS]
        if not m15_history_rule:
            b = b.reset_index(drop=True)
            b.attrs.update(history_start_year=None, history_rule="none")
            return b
        y0 = first_good_year_m15(b["time"].to_numpy())
        if y0 is None:
            raise NoHistory("no qualifying year for %s on M15" % fn)
        b = b.loc[pd.to_datetime(b["time"].to_numpy(np.int64), unit="s").year.to_numpy() >= y0].reset_index(drop=True)
        b.attrs.update(history_start_year=y0, history_rule=M15_RULE_NAME)
        return b
    if tf == "D1":
        b = dl.load_bars(repo, export, "D1", file_name, period=period, **(lock or {}))[PRICE_COLS]
        y0 = first_good_year_d1(b)
    else:
        b = dl.load_bars(repo, export, "H1", file_name, period=period, **(lock or {}))[PRICE_COLS]
        y0 = first_good_year_h1(b["time"].to_numpy())
    if y0 is None:
        raise NoHistory("no qualifying year for %s on %s" % (file_name, tf))
    b = b.loc[pd.to_datetime(b["time"].to_numpy(np.int64), unit="s").year.to_numpy() >= y0].reset_index(drop=True)
    return C.resample_h4(b) if tf == "H4" else b


def cell_boundary(track: str, times_list) -> tuple:
    """D-034 correction 2. times_list: bar-time arrays of the cell's instruments. Returns (boundary epoch,
    share of bars before the fixed date, 'fixed'|'quantile'). Boundary = first second of part B."""
    fixed = BOUNDARY[track]
    allt = np.concatenate([np.asarray(t, np.int64) for t in times_list])
    share = float((allt < fixed).mean())
    if 0.40 <= share <= 0.80:
        return fixed, share, "fixed"
    q = int(np.sort(allt)[int(0.6 * (len(allt) - 1))])
    ts = pd.Timestamp(q, unit="s")
    nxt = ts.normalize().replace(day=1) + pd.offsets.MonthBegin(1)
    return int(nxt.timestamp()), share, "quantile"


def hourly_table(st, symbol: str) -> tuple:
    """(168 median spreads in points by hour of week, overall median) with empty buckets = overall."""
    tab = st.tables[symbol]
    ov = st.overall[symbol]
    h = np.where(np.isfinite(tab), tab, ov).reshape(168)
    return h, float(ov)


def effective_spread_points(hourly, overall, times, tf: str, factor: float = SPREAD_FACTOR):
    """(spread in points per bar, entry_ok per bar). hourly: 168 values by weekday*24+hour."""
    wd, hr = weekday_hour(times)
    how = (wd * 24 + hr).astype(np.int64)
    ok = hourly <= factor * overall
    if tf == "H1":
        return hourly[how], ok[how]
    # first good hour at or after the open, scanning forward through the week
    nxt = np.zeros(168, np.int64)
    for k in range(168):
        for d in range(168):
            if ok[(k + d) % 168]:
                nxt[k] = (k + d) % 168
                break
        else:
            nxt[k] = k
    return hourly[nxt[how]], np.ones(len(how), bool)


def unit_outcomes(u: pd.DataFrame, symbol: str, tf: str, st, comm_price: float):
    """{exit name: OutcomeSet} on the bars u with the D-031 cost conventions applied."""
    t = u["time"].to_numpy(np.int64)
    hourly, ov = hourly_table(st, symbol)
    pts, ok = effective_spread_points(hourly, ov, t, tf)
    sp = pts * st.points[symbol]
    A = atr_wilder(u)
    o, h, l, c = (u[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    out = {}
    for e in M.EXITS:
        os_ = simulate_outcomes(o, h, l, c, A, sp, STANDARD_EXITS[e], comm_price, None, t, symbol)
        if tf == "H1":
            skip = np.zeros(len(t), bool)
            skip[:-1] = ~ok[1:]                    # signal i is skipped if bar i+1's hour fails the test
            for oc in (os_.long, os_.short):
                oc.r[skip] = np.nan
                oc.bars_held[skip] = np.nan
        out[e] = os_
    return out, int((~ok).sum())


def build_X(u: pd.DataFrame, tf: str) -> np.ndarray:
    feat = F.compute_features(u, step=C.STEP[tf])
    return M.feature_matrix(feat)


def boundary_of(track: str) -> int:
    return BOUNDARY[track]


# ------------------------------------------------------------------------------------------
# cache (npz per instrument and timeframe)
# ------------------------------------------------------------------------------------------
def write_cache(path: Path, t, X, outs: dict, meta: dict):
    d = {"t": np.asarray(t, np.int64), "X": X}
    for e, oset in outs.items():
        for dname, oc in (("long", oset.long), ("short", oset.short)):
            p = "%s_%s_" % (e, dname)
            d[p + "r"] = oc.r.astype(np.float64)
            d[p + "bh"] = oc.bars_held.astype(np.float32)
            d[p + "reason"] = oc.exit_reason.astype(np.int8)
            d[p + "mae"] = oc.mae_r.astype(np.float32)
            d[p + "mfe"] = oc.mfe_r.astype(np.float32)
    for k, v in meta.items():
        d["meta_" + k] = np.asarray(v)
    np.savez(path, **d)


def read_cache(path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def outcome_set(z: dict, e: str, symbol: str) -> OutcomeSet:
    from sim.outcomes import Outcome
    n = len(z["t"])

    def oc(d):
        p = "%s_%s_" % (e, d)
        return Outcome(z[p + "r"], z[p + "bh"].astype(np.float64), z[p + "reason"], z[p + "mae"].astype(np.float64),
                       z[p + "mfe"].astype(np.float64), np.zeros(n, np.int8))
    return OutcomeSet(z["t"], oc("long"), oc("short"), STANDARD_EXITS[e], symbol)
