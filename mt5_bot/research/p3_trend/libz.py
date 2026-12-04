# -*- coding: utf-8 -*-
"""Workers of s3z part 1 (counted): 36 definitions per cell (2 trend states x 3 entries x 2 stops x 3 exits) on H1 and H4, index cells and the commodity-and-metal
cell; for index cells also the 36 no-trend definitions (always long, always short; reported, not counted). Two passes (real costs, zero cost); the survivor
rule is judged on the real-cost screening result (no financing). Financing is reported three ways (none, today's table, today's swap as a percentage)."""
from __future__ import annotations

import time
from functools import lru_cache
from pathlib import Path

import numba as nb
import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_search import harness as H
from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_setups.sim import core, randbench, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir, safe, stats_pf
from research.p3_trend import trend as T

MT5 = Path(__file__).resolve().parents[2]
HOLDING = MT5 / "research" / "p1_data_inventory" / "tables" / "holding_costs.csv"
STATUS_N = len(core.STATUS_NAMES)
EXTRA_KEYS = ("nights", "wn", "fin_tab", "fin_pct", "cost_r", "days")
TZ_KEYS = TRADE_KEYS + EXTRA_KEYS
LOADER_PREFIX = "loader rules v5"


# ------------------------------------------------------------------------------------------ financing inputs
@lru_cache(maxsize=1)
def _static() -> pd.DataFrame:
    d = Path(C.REPO) / C.EXPORT / "small" / "symbols_static.tsv"
    st = pd.read_csv(d, sep="\t")
    return st.drop_duplicates(subset=["name"], keep="last").set_index("name")


@lru_cache(maxsize=1)
def _holding() -> pd.DataFrame:
    return pd.read_csv(HOLDING).set_index("symbol")


def finance_spec(symbol: str) -> dict | None:
    """Today's swap table of the symbol (symbols_static.tsv) and the night fractions of the holding-cost sheet (run P1-0012's table; reference price = last
    development close). None if the symbol is not in the static table."""
    st = _static()
    if symbol not in st.index:
        return None
    r = st.loc[symbol]
    ratios = [float(r["SYMBOL_SWAP_" + n]) for n in ("SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY")]
    spec = {"swap_mode": int(r["SYMBOL_SWAP_MODE"]), "swap_long": float(r["SYMBOL_SWAP_LONG"]), "swap_short": float(r["SYMBOL_SWAP_SHORT"]),
            "point": float(r["SYMBOL_POINT"]), "ratios": ratios, "f_long": np.nan, "f_short": np.nan}
    h = _holding()
    if symbol in h.index:
        hr = h.loc[symbol]
        nw = float(hr["nights_per_week"])
        spec["f_long"] = float(hr["hold_long_week_pct"]) / 100.0 / nw
        spec["f_short"] = float(hr["hold_short_week_pct"]) / 100.0 / nw
    return spec


def assert_loader_v5(frame: pd.DataFrame, what: str) -> None:
    ver = str(frame.attrs.get("price_rule", {}).get("rules_version", ""))
    if not ver.startswith(LOADER_PREFIX):
        raise AssertionError("%s: loader rules %r, expected %s" % (what, ver, LOADER_PREFIX))


def ema20_of(c: np.ndarray) -> np.ndarray:
    return pd.Series(c).ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()


# ------------------------------------------------------------------------------------------ phase 1: one instrument
def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    defs = task["defs"]
    errors = []
    try:
        u = V.prep_unit(row, tf, st)
        assert_loader_v5(u.frame, "chart series " + row["symbol"])
        d1 = H.load_unit(row["file_name"], "D1")
        assert_loader_v5(d1, "D1 series " + row["symbol"])
        dr = T.daily_arrays(d1)
        kd = T.completed_index(u.t, dr["time"])
        dayidx, last_of_day, first = T.day_structure(u.t)
        e20 = ema20_of(u.c)
        fs = finance_spec(row["symbol"])
        if fs is None:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "no row in symbols_static.tsv: financing not calculated"})
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    n = len(u.t)
    # per-bar D at the signal bar j-1 (entry j), for the random benchmark
    Dbar = np.full(n, np.nan)
    ok_k = kd >= 0
    Dd = np.where(ok_k, dr["D"][np.where(ok_k, kd, 0)], np.nan)
    Dbar[1:] = Dd[:-1]
    ratios = fs["ratios"] if fs else [0.0] * 7
    M_, W_, CP_ = T.bar_cumulatives(u.t, u.c, ratios)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, sp=u.sp, ok=u.ok, Dbar=Dbar, dayidx=dayidx, last_of_day=last_of_day,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    sigs = {}
    sim_s = 0.0
    out_passes = {}
    funnel = np.zeros((len(defs), 2 + STATUS_N), np.int64)
    for pas in ("net", "zero"):
        sp = u.sp if pas == "net" else np.zeros_like(u.sp)
        comm = u.comm if pas == "net" else 0.0
        cols = {k: [] for k in TZ_KEYS}
        for k, dd in enumerate(defs):
            state, entry, sd, ex = dd
            key = (state, entry)
            if key not in sigs:
                fixed = {"NL": 1, "NS": -1}.get(state, 0)
                sigs[key] = T.build_signals(state, entry, u.t, u.o, u.h, u.l, u.c, u.ok, dr, kd, dayidx, first, e20, fixed)
            sg = sigs[key]
            funnel[k, 0] = len(sg["start"])
            if not len(sg["start"]):
                continue
            kend = T.exit_bars(sg["start"], dayidx, last_of_day, T.EXIT_DAYS[ex])
            t0 = time.perf_counter()
            status, ie, ix, fill, dist, xpx, rs = T.run_z(u.o, u.h, u.l, u.c, sp, u.ok, sg, sd, T.EXIT_MODE[ex], kend)
            sim_s += time.perf_counter() - t0
            if pas == "net":
                funnel[k, 1] = len(sg["start"])
                funnel[k, 2:] = np.bincount(status, minlength=STATUS_N)
            tk = np.nonzero(status == K.ST_OK)[0]
            if not len(tk):
                continue
            s_ = sg["side"][tk].astype(np.int64)
            ie_, ix_, dist_, fill_ = ie[tk], ix[tk], dist[tk], fill[tk]
            gross = s_ * (xpx[tk] - fill_) / dist_
            fin = T.financing_price(s_, ie_, ix_, fill_, M_, W_, CP_, fs) if fs else {"nights": M_[ix_] - M_[ie_], "wn": np.full(len(tk), np.nan),
                                                                                   "tab": np.full(len(tk), np.nan), "pct": np.full(len(tk), np.nan)}
            cols["d"].append(np.full(len(tk), k, np.int16))
            cols["side"].append(s_.astype(np.int8))
            cols["i_entry"].append(ie_.astype(np.int32))
            cols["t_entry"].append(u.t[ie_])
            cols["t_exit"].append(u.t[ix_])
            cols["r"].append(gross - comm / dist_)
            cols["r_gross"].append(gross.astype(np.float32))
            cols["stop_a"].append(np.full(len(tk), sd, np.float32))
            cols["tgt_a"].append(np.full(len(tk), T.TARGET_R if ex == "X2" else np.nan, np.float32))
            cols["floor"].append(np.zeros(len(tk), bool))
            cols["reason"].append(rs[tk].astype(np.int8))
            cols["bars"].append((ix_ - ie_ + 1).astype(np.int16))
            cols["etype"].append(np.zeros(len(tk), np.int8))
            cols["nights"].append(fin["nights"].astype(np.int16))
            cols["wn"].append(np.asarray(fin["wn"], np.float32))
            cols["fin_tab"].append((np.asarray(fin["tab"], np.float64) / dist_).astype(np.float32))
            cols["fin_pct"].append((np.asarray(fin["pct"], np.float64) / dist_).astype(np.float32))
            cols["cost_r"].append(((sp[ie_] + comm) / dist_).astype(np.float32))
            cols["days"].append(((u.t[ix_] - u.t[ie_]) / 86400.0).astype(np.float32))
        out = {kk: (np.concatenate(v) if v else np.zeros(0)) for kk, v in cols.items()}
        out["d"] = out["d"].astype(np.int16)
        np.savez(d / ("%s.trades_%s.npz" % (name, pas)), funnel=funnel, **out)
        out_passes[pas] = int(len(out["r"]))
    return {"errors": errors, "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(n), "t_first": int(u.t[0]),
                     "t_last": int(u.t[-1]), "n_trades_net": out_passes["net"], "n_trades_zero": out_passes["zero"], "sim_seconds": sim_s,
                     "swap_mode": fs["swap_mode"] if fs else -1, "financing_pct_available": bool(fs and np.isfinite(fs["f_long"]))}}


# ------------------------------------------------------------------------------------------ reading a cell
class CellRawZ:
    def __init__(self, raw, tf, track, group, names, pas="net"):
        self.dir = cell_dir(raw, tf, track, group)
        self.names = list(names)
        self.pas = pas

    def times(self) -> list:
        out = []
        for nm in self.names:
            with np.load(self.dir / (nm + ".unit.npz")) as z:
                out.append(z["t"])
        return out

    def units(self) -> list:
        out = []
        for nm in self.names:
            with np.load(self.dir / (nm + ".unit.npz")) as z:
                out.append({k: z[k] for k in ("t", "o", "h", "l", "c", "sp", "ok", "Dbar", "dayidx", "last_of_day")} | {"comm": float(z["comm"])})
        return out

    def trades_all(self) -> dict:
        parts = {k: [] for k in TZ_KEYS + ("inst",)}
        funnel = 0
        for ii, nm in enumerate(self.names):
            with np.load(self.dir / ("%s.trades_%s.npz" % (nm, self.pas))) as z:
                for k in TZ_KEYS:
                    parts[k].append(z[k])
                parts["inst"].append(np.full(len(z["d"]), ii, np.int32))
                funnel = funnel + z["funnel"]
        out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}
        order = np.argsort(out["d"], kind="stable")
        out = {k: v[order] for k, v in out.items()}
        out["funnel"] = funnel
        return out


def def_arrays_z(allt: dict, k: int) -> dict:
    lo, hi = np.searchsorted(allt["d"], [k, k + 1])
    sl = slice(lo, hi)
    return {key: allt[key][sl] for key in TZ_KEYS + ("inst",) if key != "d"}


# ------------------------------------------------------------------------------------------ phase 2: one cell
def _mean(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if len(x) else np.nan


def _ext_rows(a: dict, bnd: int, head: dict) -> list:
    """Financing three ways, nights, holding time, cost per trade in R: per part (A, B, all) x side (long, short, both)."""
    rows = []
    pm, sm = stats.part_masks(a["t_entry"], bnd), stats.side_masks(a["side"])
    for p in stats.PARTS:
        for s in stats.SIDES:
            m = pm[p] & sm[s]
            r = a["r"][m].astype(float)
            ft, fp = a["fin_tab"][m].astype(float), a["fin_pct"][m].astype(float)
            rows.append({**head, "part": p, "side": s, "n": int(m.sum()), "mean_r_nofin": _mean(r), "mean_r_fin_table": _mean(r - ft), "mean_r_fin_pct": _mean(r - fp),
                         "n_fin_table_ok": int(np.isfinite(ft).sum()), "n_fin_pct_ok": int(np.isfinite(fp).sum()), "mean_fin_table_R": _mean(ft), "mean_fin_pct_R": _mean(fp),
                         "mean_nights": _mean(a["nights"][m]), "mean_weighted_nights": _mean(a["wn"][m]), "mean_days_held": _mean(a["days"][m]), "median_days_held": float(np.median(a["days"][m])) if m.any() else np.nan,
                         "mean_bars": _mean(a["bars"][m]), "mean_cost_R": _mean(a["cost_r"][m]), "share_stopped": float(np.isin(a["reason"][m], (T.R_STOP, T.R_GAP)).mean()) if m.any() else np.nan,
                         "share_trail": float((a["reason"][m] == T.R_TRAIL).mean()) if m.any() else np.nan, "share_target": float((a["reason"][m] == T.R_TARGET).mean()) if m.any() else np.nan,
                         "share_time": float((a["reason"][m] == T.R_TIME).mean()) if m.any() else np.nan})
    return rows


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRawZ(task["raw"], tf, track, group, task["names"], task.get("pas", "net"))
    bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, ext, by_inst, by_year = [], [], [], [], [], []
    syms = task["symbols"]
    for k, dd in enumerate(task["defs"]):
        a = def_arrays_z(allt, k)
        counted = k < task["n_counted"]
        vid = T.variant_id(dd, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": dd[0], "filter": "%s-S%g" % (dd[1], dd[2]), "exit": dd[3], "variant_id": vid,
                "d": k, "state": dd[0], "entry": dd[1], "stop": dd[2], "counted": counted}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        if counted:
            reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
            f = allt["funnel"][k]
            funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]), **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
        ext += _ext_rows(a, bnd, head)
        part = np.where(a["t_entry"] < bnd, "A", "B")
        yr = pd.to_datetime(a["t_entry"], unit="s").year if len(rr) else np.zeros(0, int)
        df = pd.DataFrame({"inst": a["inst"], "part": part, "year": yr, "side": a["side"], "r": a["r"].astype(float), "fp": a["fin_pct"].astype(float), "ft": a["fin_tab"].astype(float)})
        if len(df):
            g = df.groupby(["inst", "part"]).agg(n=("r", "size"), mean_r=("r", "mean"), sum_r=("r", "sum")).reset_index()
            g["symbol"] = [syms[i] for i in g["inst"]]
            by_inst.append(g.assign(**head).drop(columns=["inst"]))
            df["r_fin_pct"] = df["r"] - df["fp"]
            df["r_fin_tab"] = df["r"] - df["ft"]
            gy = df.groupby(["year", "side"]).agg(n=("r", "size"), mean_r=("r", "mean"), mean_r_fin_table=("r_fin_tab", "mean"), mean_r_fin_pct=("r_fin_pct", "mean")).reset_index()
            by_year.append(gy.assign(**head))
    cat = lambda x: pd.concat(x, ignore_index=True) if x else pd.DataFrame()      # noqa: E731
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "ext": ext, "by_inst": cat(by_inst), "by_year": cat(by_year),
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]), "boundary_epoch": int(bnd), "boundary_rule": how,
                     "share_bars_before_fixed_date": share, "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


# ------------------------------------------------------------------------------------------ phase 3: random benchmark
@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, Dbar, dayidx, last_of_day, bar_week, bar_part, poolA, poolB, nlA, nsA, nlB, nsB, sd, mode, ndays, comm,
                n_sets, over, seed, SA, NA, SB, NB):
    np.random.seed(seed)
    nA = nlA + nsA
    nB = nlB + nsB
    plA = nlA / nA if nA > 0 else 0.5
    plB = nlB / nB if nB > 0 else 0.5
    nl = len(last_of_day)
    for s in range(n_sets):
        mA = 0
        mB = 0
        if nA > 0 and len(poolA) > 0:
            mA = min(len(poolA), over * nA)
        if nB > 0 and len(poolB) > 0:
            mB = min(len(poolB), over * nB)
        if mA + mB == 0:
            continue
        cand = np.empty(mA + mB, np.int64)
        for q in range(mA):
            cand[q] = poolA[np.random.randint(0, len(poolA))]
        for q in range(mB):
            cand[mA + q] = poolB[np.random.randint(0, len(poolB))]
        cand = np.unique(cand)
        m = len(cand)
        side = np.empty(m, np.int64)
        Dm = np.empty(m)
        kend = np.empty(m, np.int64)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            side[q] = 1 if np.random.random() < pl else -1
            Dm[q] = Dbar[j]
            tgt_day = dayidx[j] + ndays
            kend[q] = last_of_day[tgt_day] if tgt_day < nl else -1
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        dist = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        reason = np.zeros(m, np.int8)
        T._core_z(o, h, l, c, sp, ok, cand, side, Dm, sd, mode, kend, status, i_ent, i_exit, fill_px, dist, exit_px, reason)
        accA = np.empty(m, np.int64)
        accB = np.empty(m, np.int64)
        ca = 0
        cb = 0
        for q in range(m):
            if status[q] == 0:
                if bar_part[i_ent[q]] == 0:
                    accA[ca] = q
                    ca += 1
                else:
                    accB[cb] = q
                    cb += 1
        takeA = min(ca, nA)
        for q in range(takeA):
            r_ = q + np.random.randint(0, ca - q)
            tmp = accA[q]
            accA[q] = accA[r_]
            accA[r_] = tmp
            k = accA[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
            w = bar_week[i_ent[k]]
            SA[s, w] += rr
            NA[s, w] += 1
        takeB = min(cb, nB)
        for q in range(takeB):
            r_ = q + np.random.randint(0, cb - q)
            tmp = accB[q]
            accB[q] = accB[r_]
            accB[r_] = tmp
            k = accB[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
            w = bar_week[i_ent[k]]
            SB[s, w] += rr
            NB[s, w] += 1


def run_benchmark_z(units: list, real: list, boundary: int, sd: float, mode: int, ndays: int, n_sets: int, seed_key, over: int = randbench.OVERSAMPLE) -> dict:
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    W = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, W)), np.zeros((n_sets, W))
    NA, NB = np.zeros((n_sets, W), np.int32), np.zeros((n_sets, W), np.int32)
    for ii, (u, rl) in enumerate(zip(units, real)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        n = len(t)
        j = np.arange(1, n - 1)
        good = u["ok"][j] & np.isfinite(u["Dbar"][j]) & (u["Dbar"][j] > 0)
        j = j[good]
        pA = j[t[j] < boundary].astype(np.int64)
        pB = j[t[j] >= boundary].astype(np.int64)
        bar_week = np.ascontiguousarray(M.week_index(t) - w0, np.int64)
        bar_part = np.ascontiguousarray((t >= boundary).astype(np.int64))
        seed = int((int(seed_key[0]) * 1000003 + int(seed_key[1]) * 10007 + ii * 101 + randbench.SEED) % (2 ** 31 - 1))
        w = lambda x, dt: core.writable(x, dt)      # noqa: E731
        _bench_inst(w(u["o"], np.float64), w(u["h"], np.float64), w(u["l"], np.float64), w(u["c"], np.float64), w(u["sp"], np.float64), w(u["ok"], np.bool_),
                    w(u["Dbar"], np.float64), w(u["dayidx"], np.int64), w(u["last_of_day"], np.int64), bar_week, bar_part, pA, pB,
                    int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), float(sd), int(mode), int(ndays), float(u["comm"]), int(n_sets), int(over), seed, SA, NA, SB, NB)
    out = {}
    for p, S, N in (("A", SA, NA), ("B", SB, NB)):
        tot = N.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S, N)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out


def bench_worker(task: dict) -> dict:
    cr = CellRawZ(task["raw"], task["tf"], task["track"], task["group"], task["names"], "net")
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = def_arrays_z(allt, k)
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd_ = a["side"][m]
            real.append({"nlA": int(((sd_ > 0) & tA).sum()), "nsA": int(((sd_ < 0) & tA).sum()), "nlB": int(((sd_ > 0) & ~tA).sum()), "nsB": int(((sd_ < 0) & ~tA).sum())})
        rb = run_benchmark_z(units, real, bnd, p["sd"], T.EXIT_MODE[p["exit"]], T.EXIT_DAYS[p["exit"]], task["n_sets"], (task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
