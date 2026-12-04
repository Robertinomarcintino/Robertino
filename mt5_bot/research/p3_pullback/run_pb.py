# -*- coding: utf-8 -*-
"""Addendum 3 (frozen, decision D-073): section 3ai (pullback in a daily trend by depth, H1, 36 definitions per cell) and section 3aj (breakout from the trend template, D1, 4 per cell).
One counted run per section.     python research/p3_pullback/run_pb.py --section ai|aj [--out DIR] [--limit N] [--n-sets 500] [--no-registry] [--bench-all]

Two passes (real costs, zero cost). The survivor rule of s3c is judged on the real-cost result; the random benchmark runs only for part-A passers. Parts by entry time (stage convention).
Cost per trade in R = (spread of the entry bar + commission) / stop distance; rollover share = trades with at least one server midnight between entry and exit.
3ak (opening range of US shares, M15) is not run: the harness has no M15 cell (see the report)."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_pb_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_pullback import pb  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import core, randbench, stats  # noqa: E402
from research.p3_trend import libz as Z  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_windows import windows as W  # noqa: E402

PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM3 = MT5 / "library" / "00_phase3_programme_addendum3.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
ADDENDUM3_SHA = "bfa1481dba943f078058c70e58549205fd7539d4c4e9e3d3cef827d6cd4aca8b"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
CM_H1 = MT5 / "research" / "p3_trend" / "cm_group_H1.txt"
REG_COLS = R3.REG_COLS
SUMMARY = MT5 / "reports" / "registry.csv"
COST_MODEL = "cm-mt5-0.1"
SEC = {"ai": {"tf": "H1", "family": "s3ai_pullback", "reg": "registry_stage3ai.csv.gz", "tag": "PBK-S3AI", "study": "S3ai-pullback-depth", "groups": ("fx_major_minor", "fx_cross", "index")},
       "aj": {"tf": "D1", "family": "s3aj_template_breakout", "reg": "registry_stage3aj.csv.gz", "tag": "TPL-S3AJ", "study": "S3aj-template-breakout", "groups": ("share_us", "etf_us", "index")}}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_pins(smoke: bool = False) -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM3)
    assert a == PROGRAMME_SHA, "programme hash %s" % a
    assert b == ADDENDUM3_SHA, "addendum 3 hash %s" % b
    assert H.loader_rules_version() == LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    return {"programme_sha256": a, "addendum3_sha256": b, "loader_rules": LOADER_RULES}


def cm_cell() -> dict:
    g = C.universe_table().set_index("symbol")
    rows = []
    for line in CM_H1.read_text().splitlines():
        sym, fn, track, sub = line.split("\t")
        rows.append({"symbol": sym, "file_name": fn, "group": "commodity", "track": "mixed", "sub_class": sub, "asset_class": g.loc[sym, "asset_class"]})
    return {"tf": "H1", "track": "mixed", "group": "commodity_metal", "rows": rows, "dropped": []}


def cells_of(section: str) -> list:
    s = SEC[section]
    cells = [c for c in V.cell_rows(s["tf"]) if c["group"] in s["groups"]]
    if section == "ai":
        cells.append(cm_cell())
    return cells


def prep_cell(cell: dict, limit: int = 0):
    """Units of the cell (instruments without history are listed, rule 7); a cell with fewer than 5 instruments is not run and not counted."""
    st, _ = C.cost_tables()
    tf = cell["tf"]
    units, rows, errors = [], [], list(cell.get("dropped", []))
    for r in (cell["rows"][:limit] if limit else cell["rows"]):
        try:
            u = V.prep_unit(r, tf, st)
            Z.assert_loader_v5(u.frame, "chart series " + r["symbol"])
            units.append(u)
            rows.append(r)
        except Exception as e:                                      # noqa: BLE001
            errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": r["symbol"], "error": "%s: %s" % (type(e).__name__, str(e)[:120])})
    if len(units) < (1 if limit else C.MIN_GROUP):
        errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": "(cell)", "error": "cell not run, not counted: %d instruments with history, minimum %d" % (len(units), C.MIN_GROUP)})
        return [], [], errors, None, None
    bnd, share, how = H.cell_boundary("recent" if cell["track"] == "mixed" else cell["track"], [u.t for u in units])
    return units, rows, errors, int(bnd), how


# ------------------------------------------------------------------------------------------ signals per instrument
def ai_inputs(u, row) -> dict:
    d1 = H.load_unit(row["file_name"], "D1")
    Z.assert_loader_v5(d1, "D1 series " + row["symbol"])
    dg = pb.daily_gates(d1["high"].to_numpy(np.float64), d1["low"].to_numpy(np.float64), d1["close"].to_numpy(np.float64))
    kd = T.completed_index(u.t, d1["time"].to_numpy(np.int64))
    n = len(u.t)
    gates = {"G0": (np.ones(n, bool), np.ones(n, bool))}
    for g in ("GM", "GA"):
        gates[g] = (pb.gate_at_bars(dg[g][0], kd), pb.gate_at_bars(dg[g][1], kd))
    A = T.atr14(u.h, u.l, u.c)
    winok = W.in_window_minutes(W.utc_minute_of_day(u.t), pb.WIN_MIN)
    tv = u.frame["tick_volume"].to_numpy(np.float64)
    vol1 = pb.volume_ratio_ok(tv)
    cu = pb.candidates(u.o, u.h, u.l, u.c, A, winok, vol1, False)
    cd = pb.candidates(u.o, u.h, u.l, u.c, A, winok, vol1, True)
    return {"A": A, "gates": gates, "cu": cu, "cd": cd, "flag": np.zeros(n, bool)}


def aj_inputs(u, row) -> dict:
    A = T.atr14(u.h, u.l, u.c)
    gm = pb.daily_gates(u.h, u.l, u.c)["GM"][0]
    return {"A": A, "gm": gm, "tv": u.frame["tick_volume"].to_numpy(np.float64), "flag": pb.exit_flag_aj(u.c)}


def signals_for(section, d, inp, u) -> dict:
    if section == "ai":
        g, z, t, v = d
        gu, gd = inp["gates"][g]
        return pb.build_signals_ai(inp["cu"], inp["cd"], gu, gd, pb.ZNAMES.index(z) + 1, v, t)
    g, v = d
    return pb.build_signals_aj(u.h, u.c, inp["tv"], inp["A"], inp["gm"], g, v)


def exit_spec_of(section, d):
    if section == "ai":
        return core.ExitSpec("PB", target_r=2.0, max_bars=pb.MAX_LEG_BARS) if d[2] == "T2" else core.ExitSpec("PB", natural=True, max_bars=pb.MAX_LEG_BARS)
    return None


# ------------------------------------------------------------------------------------------ benchmark for 3aj (own kernel: the flag exit is not in randbench)
def bench_aj(units, inputs, real, boundary, d, n_sets, seed_key, over=randbench.OVERSAMPLE):
    t_all = [u.t for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    Wk = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, Wk)), np.zeros((n_sets, Wk))
    NA, NB = np.zeros((n_sets, Wk), np.int32), np.zeros((n_sets, Wk), np.int32)
    for ii, (u, inp, rl) in enumerate(zip(units, inputs, real)):
        nA, nB = rl["nA"], rl["nB"]
        if nA + nB == 0:
            continue
        n = len(u.t)
        j = np.arange(1, n - 1)
        good = u.ok[j] & np.isfinite(inp["A"][j - 1]) & (inp["A"][j - 1] > 0)
        j = j[good]
        pools = {"A": j[u.t[j] < boundary], "B": j[u.t[j] >= boundary]}
        wk = M.week_index(u.t) - w0
        rng = np.random.default_rng((int(seed_key[0]) * 1000003 + int(seed_key[1]) * 10007 + ii * 101 + randbench.SEED) % (2 ** 31 - 1))
        for s in range(n_sets):
            for pn, want, S_, N_ in (("A", nA, SA, NA), ("B", nB, SB, NB)):
                pool = pools[pn]
                if want == 0 or len(pool) == 0:
                    continue
                cand = np.unique(rng.choice(pool, size=min(len(pool), over * want)))
                m = len(cand)
                a_ = inp["A"][cand - 1]
                sg = {"i": cand - 1, "side": np.ones(m, np.int64), "sprice": np.full(m, np.nan), "sdist": 2.0 * a_, "A": a_, "tmode": np.full(m, 2, np.int64), "tval": np.full(m, 3.0),
                      "ntgt": np.full(m, np.nan), "maxb": np.full(m, 10 ** 9, np.int64), "xmode": np.full(m, 2, np.int64)}
                r = pb.run_pb(u.o, u.h, u.l, u.c, u.sp, u.ok, inp["flag"], sg)
                acc = np.nonzero(r["status"] == core.ST_OK)[0]
                if not len(acc):
                    continue
                take = rng.permutation(acc)[:want]
                rr = (r["exit_px"][take] - r["fill"][take]) / r["dist"][take] - u.comm / r["dist"][take]
                np.add.at(S_[s], wk[r["i_ent"][take]], rr)
                np.add.at(N_[s], wk[r["i_ent"][take]], 1)
    out = {}
    for p, S, N in (("A", SA, NA), ("B", SB, NB)):
        tot = N.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S, N)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out


def cat(x):
    return pd.concat(x, ignore_index=True) if len(x) else pd.DataFrame()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--section", required=True, choices=sorted(SEC))
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--bench-all", action="store_true", help="smoke only: benchmark every definition with part-A trades (code path test, judges nothing)")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    sec = a.section
    S_ = SEC[sec]
    tf = S_["tf"]
    pins = assert_pins()
    out = Path(a.out or HERE)
    tabs = out / "tables" / sec
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_pullback/run_pb.py", args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = S_["study"]
    run["source"] = "real"
    run.update(pins)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    defs = pb.definitions_ai() if sec == "ai" else pb.definitions_aj()
    vid_f = pb.variant_id_ai if sec == "ai" else pb.variant_id_aj
    rules_f = pb.rules_text_ai if sec == "ai" else pb.rules_text_aj
    outputs, errors = [], []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + LOADER_RULES   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))
    res, res0, extra, byinst, cinfo = [], [], [], [], []
    bench_store = {}
    tmin = tmax = None
    for ci, cell in enumerate(cells_of(sec)):
        tc = time.time()
        units, rows, errs, bnd, how = prep_cell(cell, a.limit)
        errors += errs
        if not units:
            continue
        cname = "%s:%s" % (cell["track"], cell["group"])
        tmin = min([int(u.t[0]) for u in units] + ([tmin] if tmin else []))
        tmax = max([int(u.t[-1]) for u in units] + ([tmax] if tmax else []))
        syms = [u.symbol for u in units]
        inputs = [(ai_inputs if sec == "ai" else aj_inputs)(u, r) for u, r in zip(units, rows)]
        acc = {(k, p): [] for k in range(len(defs)) for p in ("net", "zero")}
        nsig = np.zeros(len(defs), np.int64)
        stat = np.zeros((len(defs), len(core.STATUS_NAMES) + 1), np.int64)
        for ii, (u, inp) in enumerate(zip(units, inputs)):
            Mday = np.asarray(u.t, np.int64) // 86400
            for k, d in enumerate(defs):
                sg = signals_for(sec, d, inp, u)
                nsig[k] += len(sg["i"])
                if not len(sg["i"]):
                    continue
                for pas in ("net", "zero"):
                    sp = u.sp if pas == "net" else np.zeros_like(u.sp)
                    comm = u.comm if pas == "net" else 0.0
                    r = pb.run_pb(u.o, u.h, u.l, u.c, sp, u.ok, inp["flag"], sg)
                    if pas == "net":
                        stat[k] += np.bincount(r["status"], minlength=stat.shape[1])[:stat.shape[1]]
                    tk = np.nonzero(r["status"] == core.ST_OK)[0]
                    if not len(tk):
                        continue
                    s_ = sg["side"][tk]
                    ie, ix, dist, fill = r["i_ent"][tk], r["i_exit"][tk], r["dist"][tk], r["fill"][tk]
                    a_ = sg["A"][tk]
                    acc[(k, pas)].append({"side": s_.astype(np.int8), "t_entry": u.t[ie], "t_exit": u.t[ix], "r": s_ * (r["exit_px"][tk] - fill) / dist - comm / dist,
                                          "inst": np.full(len(tk), ii, np.int32), "stop_a": dist / a_, "floor": r["floored"][tk], "reason": r["reason"][tk], "bars": ix - ie + 1,
                                          "cost_r": (sp[ie] + comm) / dist, "roll": (Mday[ix] - Mday[ie]) > 0, "tgt_a": np.abs(r["tgt_px"][tk] - fill) / a_})
        for pas, dst in (("net", res), ("zero", res0)):
            for k, d in enumerate(defs):
                parts = acc[(k, pas)]
                tr = {key: (np.concatenate([p[key] for p in parts]) if parts else np.zeros(0)) for key in ("side", "t_entry", "t_exit", "r", "inst", "stop_a", "floor", "reason", "bars", "cost_r", "roll", "tgt_a")}
                acc[(k, pas)] = tr
                head = {"tf": tf, "track": cell["track"], "group": cell["group"], "cell": cname, "setup": d[0], "filter": "-".join(d[1:-1]) if sec == "ai" else d[1],
                        "exit": d[2] if sec == "ai" else "FLAG", "variant_id": vid_f(d, tf, cell["track"], cell["group"])}
                if sec == "ai":
                    head["filter"] = "%s-%s" % (d[1], d[3])
                    head["gate"], head["zone"], head["target"], head["volume"] = d
                else:
                    head["gate"], head["volume"] = d
                for r_ in stats.definition_rows(tr, bnd):
                    dst.append({**head, **r_})
                if pas == "net":
                    pm = stats.part_masks(tr["t_entry"], bnd)
                    ex = {**head, "n_signals": int(nsig[k]), **{"status_%s" % nm: int(stat[k][q]) for q, nm in enumerate(core.STATUS_NAMES)}}
                    for pn in ("A", "B"):
                        m = pm[pn]
                        ex["cost_R_%s" % pn] = float(tr["cost_r"][m].mean()) if m.any() else np.nan
                        ex["rollover_share_%s" % pn] = float(tr["roll"][m].mean()) if m.any() else np.nan
                        ex["mean_bars_%s" % pn] = float(tr["bars"][m].mean()) if m.any() else np.nan
                        ex["share_target_%s" % pn] = float((tr["reason"][m] == core.RS_TARGET).mean()) if m.any() else np.nan
                        ex["share_stop_%s" % pn] = float(np.isin(tr["reason"][m], (core.RS_STOP, core.RS_GAP)).mean()) if m.any() else np.nan
                        for ii in range(len(units)):
                            mi = m & (tr["inst"] == ii)
                            if mi.any():
                                byinst.append({**head, "part": pn, "symbol": syms[ii], "n": int(mi.sum()), "mean_r": float(tr["r"][mi].mean())})
                    extra.append(ex)
        cinfo.append({"tf": tf, "cell": cname, "n_instruments": len(units), "boundary_epoch": bnd, "boundary_date": str(pd.Timestamp(bnd, unit="s").date()), "boundary_rule": how,
                      "t_first": int(min(u.t[0] for u in units)), "t_last": int(max(u.t[-1] for u in units))})
        # keep what the benchmark needs
        bench_store[cname] = {"units": units, "inputs": inputs, "bnd": bnd, "ci": len(cinfo) - 1, "acc": {k: acc[(k, "net")] for k in range(len(defs))}, "cell": cell}
        print("cell %s done: %d instruments, %.0fs" % (cname, len(units), time.time() - tc), flush=True)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" % (dl.epoch_text(tmin, True), dl.epoch_text(tmax, True))) if tmin else "no data"
    results, results0 = pd.DataFrame(res), pd.DataFrame(res0)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(results0)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B"]].rename(
        columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    meta_cols = [c_ for c_ in ("gate", "zone", "target", "volume") if c_ in results.columns]
    wide = wide.merge(results[["variant_id"] + meta_cols].drop_duplicates("variant_id"), on="variant_id", how="left")
    ex = pd.DataFrame(extra)
    wide = wide.merge(ex.drop(columns=["tf", "track", "group", "cell", "setup", "filter", "exit"] + meta_cols), on="variant_id", how="left")
    counts = stats.counts_table(wide)
    print("stats done: %d definitions x cells counted" % len(wide), flush=True)
    # ---- random benchmark of part-A passers
    passers = wide[wide["pass_A"]]
    if a.bench_all:
        assert smoke
        passers = wide[wide["n_A"].fillna(0) > 0]
    brows = []
    didx = {vid_f(d, tf, "T", "G"): k for k, d in enumerate(defs)}
    for r in passers.itertuples(index=False):
        bs = bench_store[r.cell]
        k = [i for i, d in enumerate(defs) if vid_f(d, tf, bs["cell"]["track"], bs["cell"]["group"]) == r.variant_id][0]
        tr = bs["acc"][k]
        bnd = bs["bnd"]
        if sec == "ai":
            real = []
            for ii in range(len(bs["units"])):
                m = tr["inst"] == ii
                A_, B_ = m & (tr["t_entry"] < bnd), m & (tr["t_entry"] >= bnd)
                real.append({"nlA": int(((tr["side"] > 0) & A_).sum()), "nsA": int(((tr["side"] < 0) & A_).sum()), "nlB": int(((tr["side"] > 0) & B_).sum()), "nsB": int(((tr["side"] < 0) & B_).sum())})
            ub = [{"t": u.t, "o": u.o, "h": u.h, "l": u.l, "c": u.c, "A": inp["A"], "sp": u.sp, "ok": u.ok, "swh": core.swing_known(u.h, u.l)[0], "swl": core.swing_known(u.h, u.l)[1], "comm": u.comm}
                  for u, inp in zip(bs["units"], bs["inputs"])]
            rb = randbench.run_benchmark(ub, real, tr["stop_a"], tr["tgt_a"], bnd, exit_spec_of(sec, defs[k]), a.n_sets, (bs["ci"], k))
        else:
            real = []
            for ii in range(len(bs["units"])):
                m = tr["inst"] == ii
                real.append({"nA": int((m & (tr["t_entry"] < bnd)).sum()), "nB": int((m & (tr["t_entry"] >= bnd)).sum())})
            rb = bench_aj(bs["units"], bs["inputs"], real, bnd, defs[k], a.n_sets, (bs["ci"], k))
        row = randbench.percentile_row({"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}, rb)
        row["variant_id"] = r.variant_id
        row["seed"] = int(randbench.SEED)
        brows.append(row)
    bench = pd.DataFrame(brows)
    surv = wide[wide["survivor"]]
    if len(surv) and len(bench):
        surv = surv.merge(bench, on="variant_id", how="left")
    print("benchmark done: %d part-A passers, %d survivors" % (len(passers), len(surv)), flush=True)
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "mean_r_A_zero", "mean_r_B_zero",
            "pass_B", "survivor"]
    pb_ = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep].copy()
    # ---- by-axis summaries (trade-weighted means over the definitions and cells of the axis; information, the judgement is per definition)
    axes = []
    ax_cols = ("gate", "zone", "target", "volume") if sec == "ai" else ("gate", "volume")
    for cols in [(c_,) for c_ in ax_cols] + ([("gate", "zone")] if sec == "ai" else [("gate", "volume")]) + [("cell",) + (("gate", "zone") if sec == "ai" else ("gate",))]:
        g = wide.groupby(list(cols))
        for key, d in g:
            row = dict(zip(cols, key if isinstance(key, tuple) else (key,)))
            row["axis"] = "+".join(cols)
            row["n_definitions"] = len(d)
            for p in ("A", "B"):
                for suf, lab in (("", "net"), ("_zero", "zero")):
                    n_ = d["n_%s%s" % (p, suf)].fillna(0)
                    mm = d["mean_r_%s%s" % (p, suf)].fillna(0)
                    row["n_%s_%s" % (p, lab)] = int(n_.sum())
                    row["mean_r_%s_%s" % (p, lab)] = float((n_ * mm).sum() / n_.sum()) if n_.sum() > 0 else np.nan
                for sd in ("long", "short"):
                    n_ = d["n_%s_%s" % (sd, p)].fillna(0)
                    mm = d["mean_r_%s_%s" % (sd, p)].fillna(0)
                    row["n_%s_%s" % (sd, p)] = int(n_.sum())
                    row["mean_r_%s_%s_net" % (sd, p)] = float((n_ * mm).sum() / n_.sum()) if n_.sum() > 0 else np.nan
                nn = d["n_%s" % p].fillna(0)
                row["cost_R_%s" % p] = float((nn * d["cost_R_%s" % p].fillna(0)).sum() / nn.sum()) if nn.sum() > 0 else np.nan
                row["rollover_share_%s" % p] = float((nn * d["rollover_share_%s" % p].fillna(0)).sum() / nn.sum()) if nn.sum() > 0 else np.nan
            row["passed_A"] = int(d["pass_A"].sum())
            row["survivors"] = int(d["survivor"].sum())
            axes.append(row)
    axis_df = pd.DataFrame(axes)
    table(results, "r_results_long.csv.gz")
    table(results0, "r_results_zero_cost_long.csv.gz")
    table(wide, "r_definitions.csv.gz")
    table(counts, "r_counts.csv")
    table(surv, "r_survivors.csv")
    table(pb_, "r_partA_passers_benchmark.csv")
    table(axis_df, "r_by_axis.csv")
    table(pd.DataFrame(byinst), "r_by_instrument.csv.gz")
    table(pd.DataFrame(cinfo), "r_cells.csv")
    table(pd.DataFrame([{"variant_id": vid_f(d, tf, "-", "-"), "rule_text": rules_f(d)} for d in defs]), "r_rules_text.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "r_skipped_units.csv")
    # ---- registry (one row per definition x cell)
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    reg = []
    rt = {vid_f(d, tf, "-", "-"): rules_f(d) for d in defs}
    for r in wide.itertuples(index=False):
        d_key = r.variant_id
        dd = defs[[i for i, d in enumerate(defs) if r.variant_id.startswith(vid_f(d, tf, "", "").rsplit(":", 1)[0])][0]]
        tr_all = res_rr = None
        n_all = int(r.n_all) if np.isfinite(r.n_all) else 0
        reg.append({"variant_id": r.variant_id, "run_id": run.run_id, "date": date, "phase": "3", "family": S_["family"], "rules_hash": hashlib.sha256(rules_f(dd).encode()).hexdigest(),
                    "instrument_group": r.cell, "timeframe": tf, "direction": "both" if sec == "ai" else "long", "period": "discovery", "data_hash": dh[:16], "cost_model": COST_MODEL, "n_trades": n_all,
                    "win_rate": f(r.win_rate_all), "profit_factor": f(r.pf_all), "reward_risk": "", "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide)
    reg_path = None
    if not a.no_registry:
        reg_path = MT5 / "reports" / S_["reg"] if not smoke else out / S_["reg"]
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    notes = {"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, **pins, "n_definitions_x_cells_counted": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None, "counted": True}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        rh = hashlib.sha256("".join(sorted(rules_f(d) for d in defs)).encode()).hexdigest()
        cols = {"variant_id": "%s:%s" % (S_["tag"], run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": S_["family"], "rules_hash": rh, "instrument_group": "all", "timeframe": tf,
                "direction": "both" if sec == "ai" else "long", "period": "discovery", "data_hash": dh[:16], "cost_model": COST_MODEL, "n_trades": str(int(len(wide)))}
        line = ",".join(cols.get(k, "") for k in header)
        assert len(line.split(",")) == 21 == len(header), "summary row has %d fields" % len(line.split(","))
        with open(SUMMARY, "ab") as fh:
            fh.write((line + "\n").encode("utf-8"))
    print("RESULT %s section=%s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, sec, len(wide), len(passers), len(surv), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
