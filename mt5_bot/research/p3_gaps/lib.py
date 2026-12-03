# -*- coding: utf-8 -*-
"""Part 2 of s3t (counted): definitions, signals, instrument / cell / benchmark workers. 144 definitions per cell and timeframe:
FADE / FOLLOW x B1-B4 x location any / INSIDE / OUTSIDE x trend any / WITH / AGAINST x G1 / G5."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_gaps import gaps as G
from research.p3_gaps import kernel as KG
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.sim import core, randbench, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, CellRaw, cell_dir, def_arrays, safe, stats_pf

KINDS = ("FADE", "FOLLOW")
BANDS = ("B1", "B2", "B3", "B4")
LOCS = ("any", "INSIDE", "OUTSIDE")
RELS = ("any", "WITH", "AGAINST")
EXITS = ("G1", "G5")
H1_BREAK = 6 * 3600
H1_G5 = 32
STATUS_N = len(core.STATUS_NAMES)
EXTRA = ("runin", "dow", "amb")


def definitions() -> list:
    return [(k, b, lo, re, ex) for k in KINDS for b in BANDS for lo in LOCS for re in RELS for ex in EXITS]


def variant_id(d, tf, track, group) -> str:
    return "GAP-%s-%s-%s-%s-%s-%s-%s:%s" % (d[0], d[1], d[2], d[3], d[4], tf, track, group)


def rules_text(d, tf) -> str:
    kind, band, loc, rel, ex = d
    side = "toward close[t-1] (target = close[t-1], stop 1 A beyond the entry)" if kind == "FADE" else "with the gap (stop at close[t-1], floor 0.5 A, cap 4 A, no target)"
    hold = {"G1": "closed at the close of the gap day", "G5": "held at most %s" % ("5 bars" if tf == "D1" else "32 bars")}[ex]
    return ("S3t gaps | %s %s | size band %s | location %s | trend relation %s | exit %s: %s | gap = open - previous close, A = D1 ATR(14) at t-1, "
            "bands B1 0.25-0.5, B2 0.5-1, B3 1-2, B4 >= 2 A | entry at the open (H1: second bar after the break) with the entry-hour spread | one position per "
            "instrument | D-046, D-034, D-035, loader rules, instrument-years with >= 20%% open == previous close excluded | cm-mt5-0.1" % (
                tf, kind, band, loc, rel, ex, hold))


def server_day(t):
    return np.asarray(t, np.int64) // 86400


def weekday(t):
    return ((server_day(t) + 3) % 7).astype(np.int8)               # Monday 0


# ------------------------------------------------------------------------------------------ event tables
def d1_events(u, elig_ok, bars_lo: int = 7) -> pd.DataFrame:
    """Gap events of a D1 unit: one row per bar with a gap >= 0.1 A on an eligible bar."""
    A14 = G.atr14(u.h, u.l, u.c)
    e50, e200 = G.emas(u.c)
    ga = G.gap_arrays(u.o, u.h, u.l, u.c, A14, e50, e200)
    idx = np.nonzero((ga["dir"] != 0) & elig_ok & (np.arange(len(u.c)) >= bars_lo))[0]
    return pd.DataFrame({"j": idx, "dir": ga["dir"][idx], "band": ga["band"][idx], "loc": ga["loc"][idx], "rel": ga["rel"][idx], "runin": ga["runin"][idx],
                         "A": ga["A_prev"][idx], "cprev": ga["c_prev"][idx]}), ga


def h1_events(u, d1: pd.DataFrame, tick: float):
    """Gap events of an H1 unit: first bar after a break of more than 6 hours (j0); entry bar j = j0 + 1 (same session, continuous).
    A, trend, R5 from the last COMPLETED D1 bar before j0 (D1 bar end = start + 86400 <= open of j0). Location vs the range of bar j0 - 1.
    Returns (events table, per-event open-equals-previous-close flag for all breaks, year array of breaks)."""
    t = u.t
    brk = np.nonzero(np.diff(t) > H1_BREAK)[0] + 1                       # j0
    if len(brk) == 0:
        return pd.DataFrame(), np.zeros(0, bool), np.zeros(0, np.int64)
    d1t = d1["time"].to_numpy(np.int64)
    k = np.searchsorted(d1t + 86400, t[brk], side="right")               # completed D1 bars at the break bar
    A14 = G.atr14(d1["high"].to_numpy(float), d1["low"].to_numpy(float), d1["close"].to_numpy(float))
    dc = d1["close"].to_numpy(float)
    e50, e200 = G.emas(dc)
    ts = G.trend_state(dc, e50, e200)
    good = k >= 7
    kk = np.maximum(k - 1, 0)
    a = np.where(good, A14[kk], np.nan)
    r5 = np.where(good, dc[kk] - dc[np.maximum(k - 6, 0)], np.nan)
    cprev = u.c[brk - 1]
    r = np.round((u.o[brk] - cprev) / a, 10)
    same = np.abs(u.o[brk] - cprev) <= tick + 1e-12
    direction = np.where(np.isfinite(r) & (a > 0) & (r >= G.EDGE), 1, np.where(np.isfinite(r) & (a > 0) & (r <= -G.EDGE), -1, 0)).astype(np.int8)
    band = np.where(direction != 0, G.band_of(np.abs(np.where(np.isfinite(r), r, 0.0))), -1).astype(np.int8)
    loc = np.where((u.o[brk] >= u.l[brk - 1]) & (u.o[brk] <= u.h[brk - 1]), 0, 1).astype(np.int8)
    tr = np.where(good, ts[kk], 0)
    rel = np.where(direction * tr > 0, 0, np.where(direction * tr < 0, 1, 2)).astype(np.int8)
    with np.errstate(invalid="ignore"):
        big = np.abs(r5) >= a
        sm = np.sign(r5) == direction
    runin = np.where(big & sm, 0, np.where(big & ~sm & np.isfinite(r5), 1, 2)).astype(np.int8)
    years = pd.to_datetime(t[brk], unit="s").year.to_numpy()
    ev = pd.DataFrame({"j0": brk, "dir": direction, "band": band, "loc": loc, "rel": rel, "runin": runin, "A": a, "cprev": cprev, "year": years, "r": r})
    return ev, same, years


# ------------------------------------------------------------------------------------------ signals of a definition
def select_rows(ev: pd.DataFrame, d: tuple) -> pd.DataFrame:
    kind, band, loc, rel, ex = d
    m = (ev["band"] == BANDS.index(band) + 1).to_numpy().copy()
    if loc != "any":
        m &= (ev["loc"] == (0 if loc == "INSIDE" else 1)).to_numpy()
    if rel != "any":
        m &= (ev["rel"] == (0 if rel == "WITH" else 1)).to_numpy()
    return ev[m]


def signal_args(rows: pd.DataFrame, d: tuple, tf: str, day_end_bars=None) -> dict:
    """Arrays for the kernel from event rows (column ``j`` = entry bar). Side: gap up FADE = short, FOLLOW = long."""
    kind, band, loc, rel, ex = d
    gdir = rows["dir"].to_numpy(np.int64)
    side = -gdir if kind == "FADE" else gdir
    j = rows["j"].to_numpy(np.int64)
    if ex == "G5":
        maxb = np.full(len(j), 5 if tf == "D1" else H1_G5, np.int64)
    else:
        maxb = np.ones(len(j), np.int64) if tf == "D1" else (day_end_bars[j] - j + 1).astype(np.int64)
    return {"j": j, "side": side, "kind": np.full(len(j), 0 if kind == "FADE" else 1, np.int64), "A": rows["A"].to_numpy(float),
            "cprev": rows["cprev"].to_numpy(float), "maxb": maxb}


def day_end_index(t: np.ndarray) -> np.ndarray:
    """For each bar the index of the last bar of its server day (H1 gap day = the same server day)."""
    day = server_day(t)
    last = np.r_[np.nonzero(np.diff(day) != 0)[0], len(t) - 1]
    first = np.r_[0, last[:-1] + 1]
    out = np.empty(len(t), np.int64)
    for a, b in zip(first, last):
        out[a:b + 1] = b
    return out


# ------------------------------------------------------------------------------------------ workers
def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    elig = pd.read_csv(task["elig_path"])
    try:
        u = V.prep_unit(row, tf, st)
        if tf == "D1":
            years_ok, ytab = G.eligible_mask(u.t, row["symbol"], elig)
            ev, _ = d1_events(u, years_ok)
            day_end = None
            ev = ev.rename(columns={"j": "j"})
        else:
            tick = float(elig[elig["symbol"] == row["symbol"]]["tick_used"].iloc[0]) if (elig["symbol"] == row["symbol"]).any() else float(u.frame.attrs.get("point", 0.0))
            d1 = H.load_unit(row["file_name"], "D1")
            ev0, same, yrs = h1_events(u, d1, tick)
            ys = np.unique(yrs)
            ytab = pd.DataFrame({"year": ys, "bars": [int((yrs == y).sum()) for y in ys],
                                 "share_open_eq_prev_close": [float(same[yrs == y].mean()) for y in ys]})
            ytab["used"] = ytab["share_open_eq_prev_close"] < G.ELIG_MAX_SHARE
            good_years = set(ytab.loc[ytab["used"], "year"])
            ev = ev0[(ev0["dir"] != 0) & ev0["year"].isin(good_years) & (ev0["j0"] + 1 < len(u.t))].copy() if len(ev0) else ev0
            if len(ev):
                cont = (u.t[ev["j0"].to_numpy() + 1] - u.t[ev["j0"].to_numpy()]) <= H1_BREAK
                ev = ev[cont].copy()
                ev["j"] = ev["j0"] + 1
            day_end = day_end_index(u.t)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}, "years": []}
    if task.get("zero_cost"):
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS + EXTRA}
    sim_s, n_runs = 0.0, 0
    dow = weekday(u.t)
    for k, dd in enumerate(deflist):
        if not len(ev):
            continue
        sr = select_rows(ev, dd).sort_values("j")
        funnel[k, 0] = int((ev["band"] >= 1).sum())
        funnel[k, 1] = len(sr)
        if not len(sr):
            continue
        a = signal_args(sr, dd, tf, day_end)
        t0 = time.perf_counter()
        res = KG.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, a["j"], a["side"], a["kind"], a["A"], a["cprev"], a["maxb"])
        sim_s += time.perf_counter() - t0
        n_runs += 1
        funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
        tk = np.nonzero(res.status == core.ST_OK)[0]
        if not len(tk):
            continue
        s_ = a["side"][tk]
        dist = res.dist[tk]
        gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
        Ae = u.A[a["j"][tk] - 1]                                     # the unit's A (stage-3 benchmark units)
        ix = res.i_exit[tk]
        amb = np.zeros(len(tk), np.int8)
        if dd[0] == "FADE":
            tg = res.tgt_px[tk]
            stopped = res.reason[tk] == core.RS_STOP
            reach = np.where(s_ > 0, u.h[ix] >= tg, u.l[ix] + u.sp[ix] <= tg)
            amb = (stopped & reach).astype(np.int8)
        cols["d"].append(np.full(len(tk), k, np.int16))
        cols["side"].append(s_.astype(np.int8))
        cols["i_entry"].append(res.i_ent[tk].astype(np.int32))
        cols["t_entry"].append(u.t[res.i_ent[tk]])
        cols["t_exit"].append(u.t[ix])
        cols["r"].append(gross - u.comm / dist)
        cols["r_gross"].append(gross.astype(np.float32))
        cols["stop_a"].append((dist / Ae).astype(np.float32))
        cols["tgt_a"].append((np.abs(res.tgt_px[tk] - res.fill[tk]) / Ae).astype(np.float32))
        cols["floor"].append(res.floored[tk])
        cols["reason"].append(res.reason[tk].astype(np.int8))
        cols["bars"].append((ix - res.i_ent[tk] + 1).astype(np.int16))
        cols["etype"].append(np.zeros(len(tk), np.int8))
        cols["runin"].append(sr["runin"].to_numpy()[tk].astype(np.int8))
        cols["dow"].append(dow[res.i_ent[tk]])
        cols["amb"].append(amb)
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **out)
    ytab = ytab.assign(symbol=row["symbol"], tf=tf, track=track, group=group)
    return {"errors": [], "name": name, "years": ytab.to_dict("records"),
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_events": int(len(ev)), "n_trades": int(len(out["r"])), "sim_seconds": sim_s,
                     "definition_runs": int(n_runs)}}


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, tag = [], [], [], []
    extra = {k: [] for k in EXTRA + ("d",)}
    for nm in task["names"]:
        with np.load(cr.dir / (nm + ".trades.npz")) as z:
            for k in extra:
                extra[k].append(z[k])
    extra = {k: np.concatenate(v) if v else np.zeros(0) for k, v in extra.items()}
    for k, dd in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        vid = variant_id(dd, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": "GAP-" + dd[0], "filter": "%s-%s-%s" % (dd[1], dd[2], dd[3]), "exit": dd[4],
                "variant_id": vid}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
    # reported, not counted: run-in type, day of week, ambiguous bars (tallies per definition; trades sorted by definition inside CellRaw, extras are
    # read in file order, so rebuild the same order)
    order = np.argsort(extra["d"], kind="stable")
    for k in ("runin", "dow", "amb", "d"):
        extra[k] = extra[k][order]
    lo = np.searchsorted(extra["d"], np.arange(len(task["defs"])))
    hi = np.searchsorted(extra["d"], np.arange(len(task["defs"])) + 1)
    for k, dd in enumerate(task["defs"]):
        sl = slice(lo[k], hi[k])
        r_all = allt["r"][sl]
        if not len(r_all):
            continue
        t_ent = allt["t_entry"][sl]
        pa = t_ent < bnd
        for grp, key, nlev in (("runin", "runin", 3), ("dow", "dow", 5)):
            lev = extra[key][sl]
            for part, pm in (("A", pa), ("B", ~pa)):
                for v in range(nlev):
                    m = pm & (lev == v)
                    if m.any():
                        tag.append({"tf": tf, "cell": cell, "d": k, "by": grp, "level": v, "part": part, "n": int(m.sum()), "sum_r": float(r_all[m].sum()),
                                    "n_amb": int(extra["amb"][sl][m].sum())})
        tag.append({"tf": tf, "cell": cell, "d": k, "by": "amb", "level": 0, "part": "all", "n": int(len(r_all)), "sum_r": float(r_all.sum()),
                    "n_amb": int(extra["amb"][sl].sum())})
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "tags": tag,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]), "boundary_epoch": int(bnd),
                     "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def bench_exit(dd: tuple, tf: str, mean_bars: float):
    mb = (1 if dd[4] == "G1" else 5) if tf == "D1" else (max(1, int(round(mean_bars))) if dd[4] == "G1" else H1_G5)
    return core.ExitSpec("%s-%s" % (dd[0], dd[4]), max_bars=int(mb), natural=(dd[0] == "FADE"))


def bench_worker(task: dict) -> dict:
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"])
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = def_arrays(allt, k)
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd = a["side"][m]
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()), "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        ex = bench_exit(p["def"], task["tf"], float(a["bars"].mean()) if len(a["bars"]) else 1.0)
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, ex, n_sets=task["n_sets"], seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
