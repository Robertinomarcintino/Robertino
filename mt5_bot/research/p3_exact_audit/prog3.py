# -*- coding: utf-8 -*-
"""PROG-3 (D-191, O-250; frozen text library/exact/PROG3.md): one list per track, ONE run under the gate's open marker.

  1. every unit of the list on all bars before the sealed period: engine run_unit, the financing estimate of the earlier tracks
     (today's swap table), the PLAN 5 stress run (stress financing x 1.5 on the paying side)
  2. CHOICE ON ZONE 1 ONLY: among the list's candidates whose zone-1 trades are at least zones.min_trades(bar size) (60, daily
     30) and whose zone-1 mean net R is above 0, the best zone-1 weekly score (ties: list order). DEV-3 also needs a score above
     the control's (V2) zone-1 score. No eligible candidate: the track ends without a choice (all numbers still reported).
  3. THE CHOSEN CANDIDATE, judged once:
       E1  PLAN 5 benchmark, zones 2+3: its mean R after commission against 1,000 random-entry sets of the engine's frame benchmark
           (luck.benchmark_frame; financing left out on both sides): p = (1 + sets >= own) / 1001 <= 0.05 / 3
       E2  zones 2+3 net (financing included): mean R > 0 and weekly score >= 2.0
       P1  T1..T9 on the validation window 2022-12-01 .. 2025-11-30 (account at 0.5 % risk; T8 on the stress run; T9 >= 200)
       P2  >= 4 of 6 half-years of that window net profitable
       P4  every neighbour of the chosen candidate on that window: net profit > 0 and profit factor >= 1.15
       P5  block bootstrap of the daily net returns of that window: p <= 0.05 / 3 (seed 20261211)
     "beats random entries" = E1 and E2;  "proven on validation (PLAN 6 P1, P2, P4, P5)" = all six.
     DEV-3 only: the chosen filter REPLACES V2 when it beats random entries and on the validation window its profit factor and
     its return / max drawdown are both at least V2's; else V2 stays.
Per-trade rows (prices) go OUTSIDE the repository (--trades-root); the repository gets per-unit summaries and result.json.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.common import runlog                          # noqa: E402
from research.p3_exact import data as DATA                   # noqa: E402
from research.p3_exact import engine as E                    # noqa: E402
from research.p3_exact import luck as LK                     # noqa: E402
from research.p3_exact import run_level as RL                # noqa: E402
from research.p3_exact import units as U                     # noqa: E402
from research.p3_exact import zones as Z                     # noqa: E402
from research.p3_exact_audit import dev1_select as D1        # noqa: E402
from research.p3_exact_audit import dev2b_bench as B         # noqa: E402
from research.p3_exact_audit import dev2n_select as DN       # noqa: E402
from research.p3_exact_audit import recent1_select as R      # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402
from sim import proof as PR                                  # noqa: E402
from sim import score as SC                                  # noqa: E402

SCRIPT = "research/p3_exact_audit/prog3.py"
FROZEN = ROOT / "library" / "exact" / "PROG3.md"
FROZEN_SHA = "13af112f5fcb2d219a657183890d7e82b81585ecb7028f09eb6ed2f1f74dde39"                    # PROG3.md, written in after the text is final; checked at start
TRACKS = ("DEV3-USDJPY-H1", "GOLD1-XAUUSD", "COCOA1-D1", "DEV3B-USDJPY-H1", "GOLD1B-XAUUSD", "COCOA1B-D1")
FIXED = {"DEV3B-USDJPY-H1": "DEV3-USDJPY-H1", "GOLD1B-XAUUSD": "GOLD1-XAUUSD", "COCOA1B-D1": "COCOA1-D1"}     # PROG-3B (D-193): the exit-fixed lists
FROZEN_B = ROOT / "library" / "exact" / "PROG3B.md"
FROZEN_B_SHA = "a21667789043479c17a3e1edac4ff47a8639dd39f44f515571f8fe4f9aa288a6"                  # PROG3B.md; checked at start for the B tracks
TWINS = {"DEV3B-USDJPY-H1": [("F%d" % i, "C0") for i in range(1, 7)], "GOLD1B-XAUUSD": [("G2", "G1")]}   # gated buys-only candidate, its ungated twin
V2_ID = "S8034a3e66d49|USDJPY|H1"
N_SETS = 1000
ALPHA = 0.05 / 3
E2_T = 2.0
VALID = (R._ts("2022-12-01"), R._ts("2025-12-01"))
DEV = (R._ts("2019-12-01"), R._ts("2025-12-01"))
P5_SEED = 20261211


# ------------------------------------------------------------------------------------------------------------------ pure parts (tested)
def zone_stats(te, net, zone, zz) -> dict:
    m = np.isin(zone, zz)
    t, w = D1.weekly_t(te[m], net[m]) if m.any() else (np.nan, 0)
    return {"n": int(m.sum()), "mean": float(net[m].mean()) if m.any() else np.nan, "sum": float(net[m].sum()) if m.any() else 0.0, "weekly_t": t, "weeks": w}


def choose(rows: pd.DataFrame, track: str) -> dict:
    """rows: one per candidate/control with name, role, tf, z1_n, z1_mean, z1_t (list order). Returns {"chosen": name or None,
    "eligible": [...], "reasons": {name: text}}."""
    ctrl = rows[rows["role"] == "control"]
    c_t = float(ctrl["z1_t"].iloc[0]) if len(ctrl) else -np.inf
    elig, why = [], {}
    for _, r in rows[rows["role"] == "candidate"].iterrows():
        need = Z.min_trades(r["tf"])
        bad = []
        if r["z1_n"] < need:
            bad.append("zone-1 trades %d < %d" % (r["z1_n"], need))
        if not (r["z1_mean"] > 0):
            bad.append("zone-1 mean net R not above 0")
        if not np.isfinite(r["z1_t"]):
            bad.append("no zone-1 score")
        if track == "DEV3-USDJPY-H1" and not (r["z1_t"] > c_t):
            bad.append("zone-1 score %.2f not above V2's %.2f" % (r["z1_t"], c_t))
        why[r["name"]] = "; ".join(bad) if bad else "eligible"
        if not bad:
            elig.append((float(r["z1_t"]), r["name"]))
    best = None
    for t, name in elig:                       # list order; strictly greater replaces, so ties keep the earlier one
        if best is None or t > best[0]:
            best = (t, name)
    return {"chosen": None if best is None else best[1], "eligible": [n for _, n in elig], "reasons": why}


def twin_subset(g: dict, tw: dict) -> bool:
    """Every trade of g (signal index, entry, exit, R) is also a trade of tw."""
    key = lambda t: set(zip(np.asarray(t["sig_i"], np.int64).tolist(), np.asarray(t["t_entry"], np.int64).tolist(), np.asarray(t["t_exit"], np.int64).tolist(),
                            np.round(np.asarray(t["r"], float), 9).tolist()))
    return key(g) <= key(tw)


def account(te, tx, net, win) -> dict:
    m = (te >= win[0]) & (te < win[1])
    if not m.any():
        return {}
    return R.account_metrics(te[m], tx[m], net[m], win)


def verdict(ev: dict, track: str) -> dict:
    """ev: E1_p, E2_mean, E2_t, P1_pass, P2_pass, P4_pass, P5_p (and for DEV-3 pf, ret_dd of chosen and of V2)."""
    e1 = ev["E1_p"] is not None and ev["E1_p"] <= ALPHA
    e2 = bool(np.isfinite(ev["E2_mean"]) and ev["E2_mean"] > 0 and np.isfinite(ev["E2_t"]) and ev["E2_t"] >= E2_T)
    p5 = ev["P5_p"] is not None and ev["P5_p"] <= ALPHA
    out = {"E1": bool(e1), "E2": e2, "P1": bool(ev["P1_pass"]), "P2": bool(ev["P2_pass"]), "P4": bool(ev["P4_pass"]), "P5": bool(p5)}
    out["beats_random_entries"] = bool(e1 and e2)
    out["proven_on_validation"] = bool(all(out[k] for k in ("E1", "E2", "P1", "P2", "P4", "P5")))
    if track == "DEV3-USDJPY-H1":
        out["replaces_v2"] = bool(out["beats_random_entries"] and ev["pf"] >= ev["v2_pf"] and ev["ret_dd"] >= ev["v2_ret_dd"])
    return out


# ------------------------------------------------------------------------------------------------------------------ run
def simulate(units, add_id: str, say) -> tuple:
    charts, caches, sims = {}, {}, {}
    for u in units:
        t0 = time.time()
        ck = (u.instrument, u.tf)
        if ck not in charts:
            charts[ck] = DATA.prepare(u.instrument, u.tf, "exact", addendum_id=add_id)
        htf = None
        if u.htf:
            hk = (u.instrument, u.htf)
            if hk not in charts:
                charts[hk] = DATA.prepare(u.instrument, u.htf, "exact", addendum_id=add_id)
            htf = charts[hk]
        chart = charts[ck]
        cache = caches.setdefault(ck + (u.htf,), E.ChartCache())
        base = E.run_unit(u, chart, htf, cache=cache)
        tr = base.trades
        fin = RL._financing(chart, tr, u.tf)
        stress = E.run_unit(u, chart, htf, stress=True, cache=cache)
        sf = RL._financing(chart, stress.trades, u.tf)
        sf = np.where(np.isfinite(sf), np.where(sf > 0, 1.5 * sf, sf), np.nan) if len(sf) else sf
        sims[u.unit_id] = {"unit": u, "chart": chart, "base": base, "fin": fin, "stress": stress, "sfin": sf}
        say("  %s: %d trades (%.1fs)" % (u.unit_id, len(tr["r"]), time.time() - t0))
    return charts, sims


def arrays(s: dict, stress: bool = False) -> tuple:
    run = s["stress"] if stress else s["base"]
    tr = run.trades
    f = s["sfin"] if stress else s["fin"]
    r = np.asarray(tr["r"], float)
    net = r - (np.where(np.isfinite(f), f, 0.0) if len(r) else 0.0)
    return np.asarray(tr["t_entry"], np.int64), np.asarray(tr["t_exit"], np.int64), net, np.asarray(tr["zone"], int), r


def unit_row(uid: str, s: dict, names: dict, roles: dict) -> dict:
    te, tx, net, zone, r = arrays(s)
    row = {"unit_id": uid, "name": names[uid], "role": roles[uid]["role"], "candidate": roles[uid]["candidate"], "tf": s["unit"].tf, "trades": int(len(te))}
    for key, zz in (("z1", [1]), ("z2", [2]), ("z3", [3]), ("z23", [2, 3])):
        st = zone_stats(te, net, zone, zz)
        row.update({"%s_%s" % (key, k): v for k, v in st.items()})
    for key, win in (("valid", VALID), ("dev", DEV)):
        am = account(te, tx, net, win)
        for k in ("total_net_profit", "profit_factor", "win_rate", "reward_to_risk", "max_drawdown", "return_over_dd", "profitable_month_share", "best_month_share", "n_episodes", "annual_return"):
            row["%s_%s" % (key, k)] = am.get(k, np.nan)
    return row


def judge(track: str, chosen: str, sims: dict, names: dict, roles: dict, by_name: dict, footer: str, tab: Path) -> dict:
    uid = by_name[chosen]
    s = sims[uid]
    te, tx, net, zone, r = arrays(s)
    ste, stx, snet, szone, _ = arrays(s, stress=True)
    u = s["unit"]
    lk = LK.benchmark_frame(s["chart"], s["base"].extra["ev"], u.exit, s["base"].warmup_end, s["base"].trades, uid, u.tf, N_SETS)
    comb = B.combine(lk["per_zone"])
    m23 = np.isin(zone, [2, 3])
    own = float(r[m23].mean()) if m23.any() else np.nan
    e1_p = B.p_upper(comb, own) if np.isfinite(own) else None
    z23 = zone_stats(te, net, zone, [2, 3])
    am = account(te, tx, net, VALID)
    sm = account(ste, stx, snet, VALID)
    g = SC.gates(am, "validation", sm if sm else None) if am else {"passed": False, "failed": ["no trades"], "gates": {}}
    mv = (te >= VALID[0]) & (te < VALID[1])
    if mv.any():
        eq = DN.equity(te[mv], tx[mv], net[mv], VALID)
        p2 = PR.walk_forward_folds(eq, "validation")
        p5 = PR.block_bootstrap_p(PR.daily_returns(PR.weekday_equity(eq)), seed=P5_SEED)
    else:
        p2, p5 = {"passed": False, "note": "no trade in the window"}, {"p_value": None, "passed": False}
    nb_rows = []
    for nid, ro in roles.items():
        if ro["role"] == "neighbour" and ro["candidate"] == chosen:
            nte, ntx, nnet, _, _ = arrays(sims[nid])
            na = account(nte, ntx, nnet, VALID)
            nb_rows.append({"label": names[nid], "profit_factor": na.get("profit_factor", np.nan), "total_net_profit": na.get("total_net_profit", np.nan)})
    p4 = PR.parameter_neighbours(nb_rows, expected=len(nb_rows))
    ev = {"E1_p": e1_p, "E2_mean": z23["mean"], "E2_t": z23["weekly_t"], "P1_pass": bool(g["passed"]), "P2_pass": bool(p2["passed"]), "P4_pass": bool(p4["passed"]), "P5_p": p5["p_value"]}
    res = {"chosen": chosen, "unit_id": uid,
           "E1": {"p": e1_p, "own_mean_r_after_commission": own, "sets_mean_avg": float(np.nanmean(comb)), "sets_mean_q95": float(np.nanquantile(comb, 0.95)), "excess_r": own - float(np.nanmean(comb)),
                  "n_sets": int(lk["n_sets"]), "seeds": [int(x) for x in lk["seeds"]], "hold_pool": lk.get("hold_pool", ""),
                  "per_zone": {str(zz): {"own_mean": float(r[zone == zz].mean()) if (zone == zz).any() else None, "sets_mean_avg": float(np.nanmean(np.asarray(lk["per_zone"][zz]["mean"], float))),
                                         "p": B.p_upper(np.asarray(lk["per_zone"][zz]["mean"], float), float(r[zone == zz].mean())) if (zone == zz).any() else None} for zz in (1, 2, 3)}},
           "E2": z23, "P1": {"passed": bool(g["passed"]), "failed": g.get("failed", []), "metrics": am, "stress": {k: sm.get(k) for k in ("profit_factor", "total_net_profit")} if sm else None},
           "P2": p2, "P4": p4, "P5": p5}
    if track == "DEV3-USDJPY-H1":
        vte, vtx, vnet, _, _ = arrays(sims[V2_ID])
        va = account(vte, vtx, vnet, VALID)
        ev.update({"pf": am.get("profit_factor", np.nan), "ret_dd": am.get("return_over_dd", np.nan), "v2_pf": va.get("profit_factor", np.nan), "v2_ret_dd": va.get("return_over_dd", np.nan)})
        res["v2_validation"] = va
    res["verdict"] = verdict(ev, track)
    sets = pd.DataFrame({"set": np.arange(len(comb)), "mean_r_zones23": comb, **{"z%d_%s" % (zz, k): np.asarray(lk["per_zone"][zz][k], float) for zz in (1, 2, 3) for k in ("n", "mean", "t")}})
    R._write(sets, tab / "bench_sets.csv", footer)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--trades-root", default="/home/user/run_tables")
    a = ap.parse_args()
    units, header, sha = U.load_unit_list(a.units, a.sha256)
    track = header.get("addendum")
    if track not in TRACKS or header.get("list_id") != track:
        raise SystemExit("unknown track %r" % track)
    ftext, fsha = (FROZEN_B, FROZEN_B_SHA) if track in FIXED else (FROZEN, FROZEN_SHA)
    if not fsha or W1.sha256(ftext) != fsha:
        raise SystemExit("frozen text missing or changed: %s" % ftext)
    bt = FIXED.get(track, track)          # the rules of the base track (DEV-3 control rule etc.)
    full = json.loads(Path(a.units).read_text(encoding="utf-8"))         # the same bytes whose SHA-256 load_unit_list just checked
    names, roles = full["variant_names"], full["roles"]
    by_name = {v: k for k, v in names.items()}
    t0 = time.time()
    run_ = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("prog3_%s_%s" % (track, run_.run_id))
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run_.run_id, DATA.data_hash(), "PROG-3 %s; all bars before the sealed period; choice on zone 1, judged on zones 2+3 and 2022-12..2025-11" % track)
    try:
        charts, sims = simulate(units, track, print)
        for g, tw in TWINS.get(track, []):              # D-193 check: a gated buys-only candidate's trades are a subset of its ungated twin's (same signal, entry, exit, R)
            if not twin_subset(sims[by_name[g]]["base"].trades, sims[by_name[tw]]["base"].trades):
                raise SystemExit("STOP: %s's trades are not a subset of %s's" % (g, tw))
        if bt == "DEV3-USDJPY-H1":
            s = sims[V2_ID]
            t_signal = np.asarray(s["chart"].t, np.int64)[np.asarray(s["base"].trades["sig_i"], np.int64)]
            if not B.same_as_dev2(s["base"].trades, t_signal):
                raise SystemExit("STOP: C0's trades differ from P3-0278's V2")
        rows = pd.DataFrame([unit_row(u.unit_id, sims[u.unit_id], names, roles) for u in units])
        R._write(rows, tab / "units.csv", footer)
        cands = rows[rows["role"] != "neighbour"].rename(columns={"z1_n": "z1_n", "z1_mean": "z1_mean", "z1_weekly_t": "z1_t"})
        ch = choose(cands[["name", "role", "tf", "z1_n", "z1_mean", "z1_t"]].reset_index(drop=True), bt)
        res = {"track": track, "list_sha256": sha, "choice": ch, "n_units": len(units)}
        if ch["chosen"]:
            res["judged"] = judge(bt, ch["chosen"], sims, names, roles, by_name, footer, tab)
        res["bars"] = {"%s %s" % k: [str(pd.to_datetime(int(c.t[0]), unit="s")), str(pd.to_datetime(int(c.t[-1]), unit="s"))] for k, c in charts.items()}
        tdir = Path(a.trades_root) / ("prog3_%s" % run_.run_id)
        tdir.mkdir(parents=True, exist_ok=True)
        for kind in ("base", "stress"):
            frames = [RL._trade_frame(s["unit"], s[kind], s["chart"], s["fin"] if kind == "base" else s["sfin"]) for s in sims.values()]
            df = pd.concat([f for f in frames if len(f)], ignore_index=True)
            p = tdir / ("trades_%s.csv.gz" % kind)
            df.to_csv(p, index=False, compression={"method": "gzip", "mtime": 0})
            res["trades_%s_sha256" % kind] = hashlib.sha256(p.read_bytes()).hexdigest()
            res["trades_%s_path" % kind] = str(p)
        (tab / "result.json").write_text(json.dumps(res, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)) + "\n", encoding="utf-8")
        notes = {"seconds": round(time.time() - t0, 1), "chosen": ch["chosen"]}
        if ch["chosen"]:
            notes.update(res["judged"]["verdict"])
        runlog.finish_run(run_, outputs=sorted(str(p) for p in tab.iterdir()), status="ok", notes=notes)
        print(json.dumps({"choice": ch, "verdict": res.get("judged", {}).get("verdict")}, indent=1, default=str))
        print("RUN_ID", run_.run_id)
    except BaseException:
        runlog.finish_run(run_, status="error")
        raise


if __name__ == "__main__":
    main()
