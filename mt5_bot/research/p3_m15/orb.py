# -*- coding: utf-8 -*-
"""Part 2 of the M15 work (programme v1.15 s3k): opening-range breakout and failed breakout.

Definition = (code, filter, exit). code = "O<B|F>-<HHMM>-<N>": reading B (breakout, OCO stop entries) or F (failed breakout), session
start HHMM server time, N bars of range. Filters none / trend; exits E1 and ED. Everything about orders, fills, floor, skip and costs is
the stage-3f machinery (``_core3`` = ``_core2`` with the ED limit, ``_position`` unchanged); see the module notes of ``orb_kernel``.

Decisions (numbered in findings.md): range bars must be consecutive M15 bars from T (a day with a missing bar has no range);
A = ATR(20) at the bar where the order is placed (breakout: last range bar; failed breakout: the confirming bar); trend flag of the
bar where the order is placed; failed-breakout candidates are every pattern (bar beyond the range, then the first close back inside
[low, high] within 4 bars), the first candidate of the day that survives the filter is the trade (one per session and day); ED exits
at the open of the first bar at or after 22:45 of the same server day (the 22:45 bar when it exists), at the close of the last bar of
the day when there is none; an entry in or after the last bar before that exit is not a trade."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_setups.sim import core
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir, safe

from . import common as M
from .orb_kernel import ST_LATE, STATUS_EXTRA, _core3

STATUS_NAMES = K.STATUS_NAMES + STATUS_EXTRA
STATUS_N = len(STATUS_NAMES)
SESSIONS = {"1000": 10 * 3600, "1630": 16 * 3600 + 1800}
NS = (2, 4)
READINGS = ("B", "F")
FILTERS = ("none", "trend")
EXITS = ("E1", "ED")
ED_TOD = 22 * 3600 + 45 * 60
EXPIRE = 16
FAKE_WAIT = 4
BREAK_OFF_A = 0.1
FAKE_OFF_A = 0.25
BIG = 1 << 40
# index sessions (s3k part 2): NAS100, US30, US2000 at 16:30, FRA40 at 10:00; HK50 left out
INDEX_SESSION = {"NAS100": "1630", "US30": "1630", "US2000": "1630", "FRA40": "1000"}
INDEX_LEFT_OUT = {"HK50": "cash open moves against server time (s3k part 2)"}
SETUP_NAMES = {}
for _s in SESSIONS:
    for _n in NS:
        SETUP_NAMES["OB-%s-%d" % (_s, _n)] = "Opening-range breakout, T %s:%s, %d bars" % (_s[:2], _s[2:], _n)
        SETUP_NAMES["OF-%s-%d" % (_s, _n)] = "Failed opening-range breakout, T %s:%s, %d bars" % (_s[:2], _s[2:], _n)


def codes_for(group: str) -> list:
    return ["O%s-%s-%d" % (r, s, n) for s in SESSIONS for n in NS for r in READINGS] if group != "index" else \
        ["O%s-%s-%d" % (r, s, n) for s in SESSIONS for n in NS for r in READINGS]


def definitions(codes) -> list:
    return [(c, f, e) for c in codes for f in FILTERS for e in EXITS]


def variant_id(code, filt, exit_, track, group) -> str:
    return "%s-%s-%s-M15-%s:%s" % (code, filt, exit_, track, group)


def parse(code: str) -> tuple:
    r, s, n = code[1], code[3:7], int(code[8:])
    return r, s, n


def instrument_sessions(symbol: str, group: str) -> tuple:
    """Sessions an instrument takes part in."""
    if group == "index":
        return (INDEX_SESSION[symbol],) if symbol in INDEX_SESSION else ()
    return tuple(SESSIONS)


# ------------------------------------------------------------------------------------------ signals
def _ranges(t, h, l, A, tod, n_bars):
    """Per server day with a complete range from ``tod``: (r_end index, high, low). Needs consecutive M15 bars from T."""
    day0 = (t // 86400) * 86400
    want = day0 + tod
    j0 = np.searchsorted(t, want)
    n = len(t)
    out = []
    seen = set()
    for d, j in zip(day0, j0):
        if d in seen or j >= n or t[j] != d + tod:
            seen.add(d)
            continue
        seen.add(d)
        je = j + n_bars - 1
        if je >= n or t[je] != t[j] + 900 * (n_bars - 1):
            continue
        a = A[je]
        if not (np.isfinite(a) and a > 0):
            continue
        out.append((je, float(h[j:je + 1].max()), float(l[j:je + 1].min())))
    return out


def build(u, code: str, up: np.ndarray, dn: np.ndarray) -> pd.DataFrame:
    """Signal table (``kernel.SIGNAL_COLUMNS``) of one definition code on one instrument; all candidates, before the filter."""
    reading, sess, nb_ = parse(code)
    t, h, l, c, A = u.t, u.h, u.l, u.c, u.A
    rg = _ranges(t, h, l, A, SESSIONS[sess], nb_)
    rows = []
    n = len(t)
    for je, hi, lo in rg:
        a = float(A[je])
        if reading == "B":
            for side, price, stop in ((1, hi + BREAK_OFF_A * a, lo), (-1, lo - BREAK_OFF_A * a, hi)):
                rows.append((je, side, "stop", price, stop, float(EXPIRE), a, bool((up if side > 0 else dn)[je]), 1))
        else:
            last = min(je + EXPIRE, n - 1)
            seen_q = set()
            for side in (1, -1):
                beyond = (c[je + 1:last + 1] > hi) if side < 0 else (c[je + 1:last + 1] < lo)     # side = trade side: short after an up-break
                for r in np.nonzero(beyond)[0] + je + 1:
                    for q in range(r + 1, min(r + FAKE_WAIT, n - 2) + 1):
                        if lo <= c[q] <= hi:
                            if (q, side) not in seen_q:
                                seen_q.add((q, side))
                                aq = float(A[q])
                                if np.isfinite(aq) and aq > 0:
                                    if side < 0:
                                        stop = float(h[je + 1:q + 1].max()) + FAKE_OFF_A * aq
                                    else:
                                        stop = float(l[je + 1:q + 1].min()) - FAKE_OFF_A * aq
                                    rows.append((q, side, "market", np.nan, stop, 0.0, aq, bool((up if side > 0 else dn)[q]), 0))
                            break
    cols = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "A", "trend_ok", "oco"]
    df = pd.DataFrame(rows, columns=cols)
    if len(df):
        df = df.sort_values(["i_sig", "side"], ascending=[True, False], kind="stable").reset_index(drop=True)
    n_ = len(df)
    df["cancel_level"] = np.full(n_, np.nan)
    df["cancel_side"] = np.zeros(n_, np.int8)
    df["natural_target"] = np.full(n_, np.nan)
    df["session_ok"] = np.ones(n_, bool)
    df["uses_entry_open"] = np.zeros(n_, bool)
    df["setup"] = code
    df["sdist_a"] = np.full(n_, np.nan)
    df["side"] = df["side"].astype(np.int8)
    df["oco"] = df["oco"].astype(np.int64)
    df["i_sig"] = df["i_sig"].astype(np.int64)
    return df


def apply_filter(sig: pd.DataFrame, filt: str, t: np.ndarray, reading: str) -> pd.DataFrame:
    """none / trend, then (failed breakout only) the first surviving candidate of each server day: one trade per session and day."""
    sf = sig if filt == "none" else sig[sig["trend_ok"].to_numpy(bool)]
    if reading == "F" and len(sf):
        day = t[sf["i_sig"].to_numpy(np.int64)] // 86400
        sf = sf[~pd.Series(day, index=sf.index).duplicated(keep="first")]
    return sf


# ------------------------------------------------------------------------------------------ running
def ed_bar(t: np.ndarray, i_sig: np.ndarray) -> tuple:
    """For every signal bar: index x of the first bar at or after 22:45 of its server day (exit bar), and whether it exists the same day."""
    day0 = (t[i_sig] // 86400) * 86400
    x = np.searchsorted(t, day0 + ED_TOD)
    n = len(t)
    xs = np.minimum(x, n - 1)
    ok = (x < n) & (t[xs] < day0 + 86400)
    # no such bar: the position may use the whole day, i.e. up to the first bar of the next day minus one
    nxt = np.searchsorted(t, day0 + 86400)
    last = np.where(ok, x - 1, nxt - 1)
    return xs, ok, last


def run_defs(u, sig: pd.DataFrame, reading: str, filt: str, ex: str, swh, swl) -> tuple:
    """(sa, res, ed_info) of one definition on one instrument."""
    sf = apply_filter(sig, filt, u.t, reading)
    sa = K.signal_arrays(sf)
    m = len(sf)
    n = len(u.t)
    ecl = np.full(n, np.nan)
    ech = np.full(n, np.nan)
    if ex == "E1":
        spec = K.EXITS["E1"]
        kabs = np.full(m, BIG, np.int64)
        info = None
    else:
        spec = K.XSpec("ED", max_bars=BIG // 4)
        xs, okx, last = ed_bar(u.t, sa["i_sig"]) if m else (np.zeros(0, np.int64), np.zeros(0, bool), np.zeros(0, np.int64))
        kabs = np.ascontiguousarray(last, np.int64)
        info = (xs, okx)
    st = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    nanf = lambda: np.full(m, np.nan)           # noqa: E731
    fill, stop0, dist, xpx, tgt = nanf(), nanf(), nanf(), nanf(), nanf()
    rs = np.zeros(m, np.int8)
    fl = np.zeros(m, np.bool_)
    wr = np.zeros(m, np.bool_)
    w = core.writable
    s = {k: w(v) for k, v in sa.items()}
    _core3(w(u.o), w(u.h), w(u.l), w(u.c), w(u.sp), w(u.ok, np.bool_), w(swh), w(swl), ecl, ech, s["i_sig"], s["side"], s["etype"],
           s["entry_price"], s["stop_price"], s["expire_bars"], s["cancel_level"], s["cancel_side"], s["natural_target"], s["A"],
           s["sdist_a"], s["oco"], np.nan if spec.target_r is None else float(spec.target_r), np.nan, False, False,
           int(spec.max_bars), kabs, False, core.FLOOR_A, core.SKIP_A, core.TRAIL_OFFSET_A,
           st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    if ex == "ED" and m:
        # a time exit is the ED exit: at the open of the exit bar (ask for a short) instead of the close of the bar before it
        xs, okx = info
        tm = (st == core.ST_OK) & (rs == core.RS_TIME) & okx
        if tm.any():
            xi = xs[tm]
            xpx[tm] = u.o[xi] + np.where(sa["side"][tm] < 0, u.sp[xi], 0.0)
    return sa, core.RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)


def inst_worker(task: dict) -> dict:
    core.warmup()
    track, group, row = task["track"], task["group"], task["row"]
    tf = "M15"
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st_, _ = C.cost_tables()
    u = M.prep_unit_m15(row, st_)
    if task.get("zero_cost"):
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    h1 = M.load_h1(row["file_name"])
    up, dn = M.h1_trend_arrays(h1, u.t)
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    my_sessions = instrument_sessions(row["symbol"], group)
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    errors = []
    sim_s, n_runs, n_days = 0.0, 0, {}
    for code in dict.fromkeys(c for c, _, _ in deflist):
        reading, sess, nb_ = parse(code)
        if sess not in my_sessions:
            continue
        try:
            sig = build(u, code, up, dn)
        except Exception as e:                        # noqa: BLE001 - recorded (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "signals %s: %s: %s" % (code, type(e).__name__, e)})
            continue
        n_days[code] = int(len(sig) // (2 if reading == "B" else 1))
        for filt in FILTERS:
            for ex in EXITS:
                k = didx[(code, filt, ex)]
                t0 = time.perf_counter()
                sa, res = run_defs(u, sig, reading, filt, ex, swh, swl)
                sim_s += time.perf_counter() - t0
                n_runs += 1
                funnel[k, 0], funnel[k, 1] = len(sig), len(sa["i_sig"])
                funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
                tk = np.nonzero(res.status == core.ST_OK)[0]
                if not len(tk):
                    continue
                s_ = sa["side"][tk]
                dist = res.dist[tk]
                gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
                A_ = sa["A"][tk]
                cols["d"].append(np.full(len(tk), k, np.int16))
                cols["side"].append(s_.astype(np.int8))
                cols["i_entry"].append(res.i_ent[tk].astype(np.int32))
                cols["t_entry"].append(u.t[res.i_ent[tk]])
                cols["t_exit"].append(u.t[res.i_exit[tk]])
                cols["r"].append(gross - u.comm / dist)
                cols["r_gross"].append(gross.astype(np.float32))
                cols["stop_a"].append((dist / A_).astype(np.float32))
                cols["tgt_a"].append((np.abs(res.tgt_px[tk] - res.fill[tk]) / A_).astype(np.float32))
                cols["floor"].append(res.floored[tk])
                cols["reason"].append(res.reason[tk].astype(np.int8))
                cols["bars"].append((res.i_exit[tk] - res.i_ent[tk] + 1).astype(np.int16))
                cols["etype"].append(sa["etype"][tk].astype(np.int8))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **out)
    return {"errors": errors, "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "first_year": int(row.get("first_year", 0)),
                     "sessions": ",".join(my_sessions), "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm),
                     "n_trades": int(len(out["r"])), "sim_seconds": sim_s, "definition_runs": int(n_runs)}}
