#!/usr/bin/env python3
"""DT-010: effect of the loader price-step rules D-056 / D-057 (programme v1.23 data note), discovery only, one process.
Outputs reports/price_step_rules_*.csv and runs/DT-010/run.json. Nothing is changed in the data."""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl, runlog, price_rules as PR  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
R = MT5 / "reports"


def main():
    t0 = time.time()
    run = {"run_id": "DT-010", "started_utc": runlog.now_utc(), "script": "research/p3_search/scan_price_step_rules.py", "arguments": [],
           "data_hash": dl.data_hash(C.REPO, C.EXPORT), "export_name": C.EXPORT, "cost_model": dl.COST_MODEL, "git_commit": None,
           "status": "running", "outputs": [], "rules_version": H.loader_rules_version(), "d057_enabled": H.D057_ENABLED}
    rd = MT5 / "runs" / "DT-010"; rd.mkdir(parents=True, exist_ok=True)
    (rd / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    g = pd.read_csv(R / "universe_groups.csv")
    g = g[g["track"].isin(["long", "recent"])].sort_values(["group", "symbol"])
    inst, tfrows, nofile = [], [], []
    for r in g.itertuples():
        for d057 in (False, True):
            rule = H.price_rule_of(r.file_name, d057=d057)
            if rule is None or (rule == "D-056" and d057):
                continue
            info = H.price_step_info(r.file_name, d057=d057)
            if info["d1_missing"]:
                nofile.append((r.symbol, r.group))
            if info["flagged_bars"] == 0 and not info["d1_missing"]:
                continue
            row = dict(symbol=r.symbol, file_name=r.file_name, group=r.group, track=r.track, rule=rule, d057_variant=int(d057),
                       flagged_bars=info["flagged_bars"], flagged_days=";".join(info["flagged_days"]), last_flagged_day=info["last_flagged_day"],
                       d1_missing=int(info["d1_missing"]))
            inst.append(row)
            if info["flagged_bars"]:
                for tf in ("M15", "H1", "H4", "D1"):
                    try:
                        a = H.load_unit(r.file_name, tf, price_step_rules=False)
                    except Exception:      # noqa: BLE001
                        continue
                    try:
                        b = H.load_unit(r.file_name, tf, d057=d057)
                        n1, left = len(b), len(b)
                    except H.NoHistory:
                        n1, left = 0, 0
                    tfrows.append(dict(row, timeframe=tf, bars_before=len(a), bars_dropped=len(a) - n1, share_dropped=(len(a) - n1) / len(a), first_bar_after=
                                       str(pd.Timestamp(int(b["time"].iloc[0]), unit="s")) if n1 else ""))
    inst = pd.DataFrame(inst); tfd = pd.DataFrame(tfrows)
    inst.to_csv(R / "price_step_rules_instruments.csv", index=False)
    tfd.to_csv(R / "price_step_rules_by_timeframe.csv", index=False)
    # cells as run_stage1 builds them
    cells = pd.read_csv(MT5 / "research/p3_search/tables/s1_cells.csv", comment="#")
    ug = C.universe_table(); crow = []
    for d057 in (False, True):
        for tf in ("H1", "H4", "D1"):
            for tr, grp, d in C.active_groups(ug, tf):
                syms = set(d["symbol"])
                d = d[~d["symbol"].apply(lambda s: s.endswith("-24") and s[:-3] in syms)]
                m = tfd[(tfd.timeframe == tf) & (tfd.d057_variant == int(d057)) & tfd.file_name.isin(d["file_name"])] if len(tfd) else tfd
                if not len(m):
                    continue
                cr = cells[(cells.tf == tf) & (cells.track == tr) & (cells.group == grp)]
                nb = int(cr["n_bars"].iloc[0]) if len(cr) else np.nan
                crow.append(dict(d057_variant=int(d057), tf=tf, track=tr, group=grp, instruments_in_cell=len(d), touched=len(m),
                                 touched_names=";".join(m["symbol"]), bars_dropped=int(m["bars_dropped"].sum()), cell_bars_stage1=nb,
                                 share_of_cell_bars=m["bars_dropped"].sum() / nb if nb == nb else np.nan, in_stage1_cells=int(len(cr) > 0)))
    pd.DataFrame(crow).to_csv(R / "price_step_rules_cells.csv", index=False)
    pd.DataFrame(nofile, columns=["symbol", "group"]).drop_duplicates().to_csv(R / "price_step_rules_no_d1.csv", index=False)
    run.update(status="ok", finished_utc=runlog.now_utc(), outputs=[str(R / n) for n in ("price_step_rules_instruments.csv", "price_step_rules_by_timeframe.csv", "price_step_rules_cells.csv", "price_step_rules_no_d1.csv")],
               notes={"wall_seconds": round(time.time() - t0), "date_range": "discovery (long to 2018-12-31, recent to 2021-12-31); nothing from 2025-12-01"})
    (rd / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(inst.to_string()); print(pd.DataFrame(crow).to_string()); print("no D1:", nofile)

if __name__ == "__main__":
    main()
