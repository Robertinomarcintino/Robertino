"""P2-0005: do fastsim's E3 / E4 / E8 event bars reproduce research/entries_r3.py?  8 real series (pipe data, TRAIN
windows, 2 per pair class of the main pairs + 2 hourly), analyst events from entries_r3.series_events, simulator events from
the per-bar log (column 9 = events after spacing and G1, before cooldown/position).  -> runs/P2-0005/events.json
python -I sim/test_entry_events.py"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from sim import fastsim as fs
from sim import indicators as ind
from pipe import data, pairs as pr, costs
from pipe.run_stage import profile_for
from pipe.resample import visibility_ts
from research import entries_r3 as er

OUT = os.path.join(ROOT, "runs", "P2-0005")
BIT = {("E3", 1): 1, ("E3", -1): 2, ("E4", 1): 4, ("E4", -1): 8, ("E8", 1): 16, ("E8", -1): 32}


def pick_series():
    sp = pd.read_parquet(er.SPLITS)
    sp = sp[sp.eligible & (sp.region == "world") & sp.pair.isin(["1W-1D", "1D-4H", "1D-1H"])].copy()
    sp["grp"] = [costs.cost_class(r, a, s) for r, a, s in zip(sp.region, sp.asset_class, sp.symbol)]
    sp = sp[sp.grp.isin(er.GRPS)].sort_values(["pair", "grp", "stem", "row"])
    out = []
    for pair, k in (("1W-1D", 3), ("1D-4H", 2), ("1D-1H", 3)):
        s = sp[sp.pair == pair]
        for grp in ("fx", "commodity", "index", "crypto"):
            g = s[s.grp == grp]
            if len(g):
                out.append(g.iloc[len(g) // 2])
    # keep exactly 8: first 3 for 1W-1D, 2 for 1D-4H, 3 for 1D-1H
    res, cnt = [], {}
    for r in out:
        if cnt.get(r.pair, 0) < {"1W-1D": 3, "1D-4H": 2, "1D-1H": 3}[r.pair]:
            res.append(r)
            cnt[r.pair] = cnt.get(r.pair, 0) + 1
    return res


def main():
    rows = []
    for r in pick_series():
        ixrow = data.load_index(r.stem).iloc[int(r['row'])]
        spd = r.to_dict()
        spd["series_row"] = int(r["row"])
        thr = er.G1T[r.pair]
        ev, _ = er.series_events(ixrow, spd, r.grp, thr, np.random.default_rng(1), None)
        arrs = data.row_arrays(r.stem, ixrow, int(r.t_train_end))
        E, Sg = pr.build_pair(arrs, r.stem, ixrow["region"], ixrow["asset_class"], pr.PAIRS[r.pair])
        spec = costs.make_spec(ixrow["region"], ixrow["asset_class"], ixrow["symbol"], ixrow["min_tick_obs"], r.t_warm, r.t_train_end)
        S = fs.Series(E.ts, E.o, E.h, E.l, E.c, E.v, (visibility_ts(Sg.close_ts), Sg.o, Sg.h, Sg.l, Sg.c), spec.tick,
                      profile_for(spec.cls, ixrow["symbol"]))
        lo = int(r.i_warm)
        base = dict(e3_on=1, e4_on=1, e8_on=1, script_entry_on=0, cooldown=3)
        runs = {"rules_only(G1 off)": fs.Config(**base), "G1 on": fs.Config(sig_mom_thr=thr, **base)}
        for lab, cfg in runs.items():
            _, lg = S.run(cfg, want_log=True)
            code = np.nan_to_num(lg[:, 9]).astype(int)
            for typ in ("E3", "E4", "E8"):
                a = ev[(ev["mod"] == typ) & ((ev["var"] == "") | (ev["var"] == "nr7"))]
                if typ == "E3" and lab == "G1 on":
                    a = a[a["g1"].astype(bool)]
                if typ in ("E4", "E8") and lab != "G1 on":
                    continue         # study E4 / E8 events include G1 (and spacing among G1 events): compared with G1 on only
                for tail, start in (("from_warm", lo), ("after_500_bars", lo + 500)):
                    A = {(int(i), int(d)) for i, d in zip(a.i, a.d) if i >= start}
                    B = {(i, d) for (t, d), b in BIT.items() if t == typ for i in np.flatnonzero((code & b) != 0) if lo <= i <= len(E) - 2 and i >= start}
                    inter = len(A & B)
                    rows.append(dict(series=f"{r.stem}#{int(r["row"])}", pair=r.pair, grp=r.grp, mode=lab, type=typ, window=tail,
                                     n_analyst=len(A), n_sim=len(B), n_match=inter,
                                     only_analyst=len(A - B), only_sim=len(B - A)))
        print(r.stem, r['row'], r.pair, flush=True)
    df = pd.DataFrame(rows)
    summ = []
    for (mode, typ, win), g in df.groupby(["mode", "type", "window"]):
        na, ns, nm = g.n_analyst.sum(), g.n_sim.sum(), g.n_match.sum()
        summ.append(dict(mode=mode, type=typ, window=win, n_analyst=int(na), n_sim=int(ns), n_match=int(nm),
                         match_rate_of_analyst=float(nm / na) if na else float("nan"),
                         precision_of_sim=float(nm / ns) if ns else float("nan")))
    os.makedirs(OUT, exist_ok=True)
    json.dump(dict(n_series=int(df.series.nunique()), summary=summ, rows=rows), open(os.path.join(OUT, "events.json"), "w"), indent=1)
    print(pd.DataFrame(summ).to_string())


if __name__ == "__main__":
    main()
