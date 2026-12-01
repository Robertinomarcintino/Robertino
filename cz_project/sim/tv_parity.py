"""TradingView parity (PREREG sec. 12c).  Run:  python -m sim.tv_parity

Reads ONLY files saved from TradingView MCP tool results under cz_project/tv_bars/:
  <SYMBOL>_<tf>_ohlcv[_pN].json     chart bars (get_ohlcv, any number of pages)
  <SYMBOL>_<htf>_ohlcv[_pN].json    HTF bars   (240 for 15m charts, D for 60m charts)
  <SYMBOL>_<tf>_backtest.json       run_pine_backtest result of reference/cz_v3_4.pine
  <SYMBOL>_syminfo.json             mintick / mincontract / pointvalue / type (from the indicator run)
and writes runs/P2-0001/parity_report.md and parity_results.json.
Nothing is generated or filled: bars are used exactly as delivered.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim.replica import Config, SymInfo, run_replica
from sim.tvdata import load_ohlcv, TV_BARS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "runs", "P2-0001")

CELLS = [(s, tf) for s in ("OANDA:EURUSD", "PEPPERSTONE:NAS100", "OANDA:XAUUSD") for tf in ("60", "15")]
HTF_OF = {"15": "240", "60": "D"}   # script: tfSec<=1800 -> 240, tfSec<=14400 -> D
TV_INTERVAL = {"60": "1h", "15": "15m", "240": "4h", "D": "1D"}


def stem(sym: str, tf: str) -> str:
    return sym.replace(":", "_") + "_" + tf


def load_syminfo(sym: str) -> SymInfo:
    p = os.path.join(TV_BARS, sym.replace(":", "_") + "_syminfo.json")
    d = json.load(open(p))
    return SymInfo(ticker=sym.split(":")[1], type=d["type"], description=d.get("description", ""),
                   mintick=d["mintick"], mincontract=(float("nan") if d["mincontract"] is None else d["mincontract"]),
                   pointvalue=(float("nan") if d["pointvalue"] is None else d["pointvalue"]))


def load_cell(sym: str, tf: str):
    bars, meta_c = load_ohlcv(stem(sym, tf))
    htf, meta_h = load_ohlcv(stem(sym, HTF_OF[tf]))
    return bars, htf, load_syminfo(sym), {"chart": meta_c, "htf": meta_h}


# --------------------------------------------------------------------------- TV backtest parsing
def parse_tv_backtest(path: str) -> dict:
    raise NotImplementedError("filled in once the raw backtest JSON layout has been inspected")


# --------------------------------------------------------------------------- comparison
def _multiset_match(a: list, b: list) -> int:
    ca, cb = Counter(a), Counter(b)
    return int(sum((ca & cb).values()))


def compare(tv: pd.DataFrame, rep: pd.DataFrame) -> dict:
    """tv / rep: columns direction, entry_time, exit_time, pnl, qty, entry_price, exit_price."""
    n_tv, n_rep = len(tv), len(rep)
    ent_tv = list(zip(tv.entry_time, tv.direction))
    ent_rp = list(zip(rep.entry_time, rep.direction))
    ex_tv = list(zip(tv.exit_time, tv.direction))
    ex_rp = list(zip(rep.exit_time, rep.direction))
    me, mx = _multiset_match(ent_tv, ent_rp), _multiset_match(ex_tv, ex_rp)
    denom = max(n_tv, n_rep, 1)
    pnl_tv, pnl_rp = float(tv.pnl.sum()), float(rep.pnl.sum())
    pct = (pnl_rp - pnl_tv) / abs(pnl_tv) * 100 if pnl_tv else float("nan")
    r = dict(tv_trades=n_tv, replica_trades=n_rep, entry_match_pct=100.0 * me / denom,
             exit_match_pct=100.0 * mx / denom, pnl_tv=pnl_tv, pnl_replica=pnl_rp, pnl_diff_pct=pct)
    r["pass_count"] = n_tv == n_rep
    r["pass_entry"] = r["entry_match_pct"] >= 98.0
    r["pass_exit"] = r["exit_match_pct"] >= 98.0
    r["pass_pnl"] = bool(abs(pct) <= 2.0) if pct == pct else False
    r["pass"] = bool(r["pass_count"] and r["pass_entry"] and r["pass_exit"] and r["pass_pnl"])
    return r


def list_mismatches(tv: pd.DataFrame, rep: pd.DataFrame, bar_times: np.ndarray) -> list[dict]:
    """Pairs trades by (direction, entry_time); leftovers are reported as missing/extra."""
    out = []
    rep_left = rep.copy()
    rep_left["used"] = False
    for _, r in tv.iterrows():
        m = rep_left[(~rep_left.used) & (rep_left.entry_time == r.entry_time) & (rep_left.direction == r.direction)]
        if m.empty:
            out.append(dict(kind="tv_only", entry_time=int(r.entry_time), exit_time=int(r.exit_time),
                            direction=r.direction, tv_pnl=float(r.pnl), detail="no replica trade with this entry time/direction"))
            continue
        k = m.index[0]
        rep_left.loc[k, "used"] = True
        rr = rep_left.loc[k]
        diffs = []
        if int(rr.exit_time) != int(r.exit_time):
            diffs.append(f"exit_time tv={int(r.exit_time)} rep={int(rr.exit_time)}")
        if abs(rr.qty - r.qty) > 1e-9 * max(1, abs(r.qty)):
            diffs.append(f"qty tv={r.qty} rep={rr.qty}")
        if abs(rr.exit_price - r.exit_price) > 1e-9 * max(1, abs(r.exit_price)):
            diffs.append(f"exit_price tv={r.exit_price} rep={rr.exit_price}")
        if diffs:
            out.append(dict(kind="differs", entry_time=int(r.entry_time), direction=r.direction,
                            detail="; ".join(diffs), tv_pnl=float(r.pnl), rep_pnl=float(rr.pnl)))
    for _, rr in rep_left[~rep_left.used].iterrows():
        out.append(dict(kind="replica_only", entry_time=int(rr.entry_time), exit_time=int(rr.exit_time),
                        direction=rr.direction, rep_pnl=float(rr.pnl), detail="no TV trade with this entry time/direction"))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    results = []
    for sym, tf in CELLS:
        rec = {"symbol": sym, "tf": tf}
        try:
            bars, htf, symi, meta = load_cell(sym, tf)
            tvb = parse_tv_backtest(os.path.join(TV_BARS, stem(sym, tf) + "_backtest.json"))
        except (FileNotFoundError, NotImplementedError) as e:
            rec["status"] = f"{type(e).__name__}: {e}"
            results.append(rec)
            continue
        # tvb = {"trades": DataFrame(direction, entry_time, exit_time, pnl, qty, entry_price, exit_price), ...}
        tv = tvb["trades"]
        t_end = int(bars["time"].iloc[-1])
        cfg = Config()
        rep, info = run_replica(bars, htf, cfg, symi)
        rep = rep[rep.exit_time <= t_end].copy()
        rec.update(bars=len(bars), t0=int(bars["time"].iloc[0]), t1=t_end, htf_audit=info["htf_audit"],
                   compare=compare(tv, rep), mismatches=list_mismatches(tv, rep, bars["time"].to_numpy()))
        rep.to_csv(os.path.join(OUT, f"replica_trades_{stem(sym, tf).replace(':', '_')}.csv"), index=False)
        results.append(rec)
    json.dump(results, open(os.path.join(OUT, "parity_results.json"), "w"), indent=1, default=str)
    write_report(results, os.path.join(OUT, "parity_report.md"))
    return results


# --------------------------------------------------------------------------- report
def _ts(t):
    return pd.to_datetime(int(t), unit="s", utc=True).strftime("%Y-%m-%d %H:%M")


def write_report(results: list[dict], path: str):
    L = ["# P2-0001 TradingView parity report", "",
         "Reference: `reference/cz_v3_4.pine` (unmodified, compiled by TradingView validate-pine-script with 0 errors / 0 warnings).",
         "Every number below is computed from files in `tv_bars/` (raw TradingView MCP results) by `sim/tv_parity.py`;",
         "the machine-readable twin is `runs/P2-0001/parity_results.json`.",
         "Criteria (PREREG 12c): identical trade count, >=98% entry and >=98% exit timestamps matching, net PnL within 2%.",
         "", ("**PHASE 2 GATE: NOT PASSED - no cell could be run.** TradingView MCP daily quota was exhausted "
              "(see `runs/P2-0001/tv_tool_log.md` for the verbatim error); no backtest or bar pull for the 6 cells exists. "
              "No number in this report is estimated." if not any('compare' in r for r in results) else
              "Gate = every listed cell PASS."),
         "", "| Symbol | TF | Bars | Date range (UTC) | TV trades | Replica trades | Entry match % | Exit match % | TV net PnL | Replica net PnL | PnL diff % | Result |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        if "compare" not in r:
            L.append(f"| {r['symbol']} | {r['tf']} | - | - | - | - | - | - | - | - | - | NOT RUN ({r.get('status')}) |")
            continue
        c = r["compare"]
        L.append(f"| {r['symbol']} | {r['tf']} | {r['bars']} | {_ts(r['t0'])} .. {_ts(r['t1'])} | {c['tv_trades']} | {c['replica_trades']} | "
                 f"{c['entry_match_pct']:.1f} | {c['exit_match_pct']:.1f} | {c['pnl_tv']:.2f} | {c['pnl_replica']:.2f} | {c['pnl_diff_pct']:.2f} | "
                 f"{'PASS' if c['pass'] else 'FAIL'} |")
    L.append("")
    for r in results:
        L.append(f"## {r['symbol']} {r['tf']}")
        if "compare" not in r:
            L += [f"Not run: {r.get('status')}", ""]
            continue
        c = r["compare"]
        L.append(f"- count identical: {c['pass_count']}; entry >=98%: {c['pass_entry']}; exit >=98%: {c['pass_exit']}; PnL within 2%: {c['pass_pnl']}")
        for k in ("notes",):
            for n in r.get(k, []):
                L.append(f"- {n}")
        mm = r.get("mismatches", [])
        L.append(f"- mismatching trades: {len(mm)}")
        if mm:
            L += ["", "| kind | entry time | direction | detail | diagnosed cause |", "|---|---|---|---|---|"]
            for m in mm:
                L.append(f"| {m['kind']} | {_ts(m['entry_time'])} | {m['direction']} | {m['detail']} | {m.get('cause', 'undiagnosed')} |")
        L.append("")
    open(path, "w").write("\n".join(L))


if __name__ == "__main__":
    main()
