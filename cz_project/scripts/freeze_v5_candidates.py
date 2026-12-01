#!/usr/bin/env python3
"""Freeze the V5 champion candidates (PREREG 24/25): risk fraction f from train+validation under portfolio
rule v2, validation metrics, per-instrument and per-month tables. Train and validation only."""
import json, sys
import numpy as np, pandas as pd
from pipe import evalcore, optimize, portfolio as pf, validate, configs as cfgmod, run_stage, data, costs
SPL = "runs/P1-0002/splits.parquet"; OUT = "runs/C6-0001"
CANDS = {"C4:V5b:METALS-4H": dict(cfg="runs/C5-0001/v5_configs_H4.json", name="V5b_new_only_chand", studies=["1D-4H__commodity"]),
         "C4:V5b:TREND-D": dict(cfg="runs/C5-0001/v5_configs_D.json", name="V5b_new_only_chand",
                                studies=["1W-1D__commodity", "1W-1D__crypto", "1W-1D__fx", "1W-1D__index"])}
sts = {s["key"]: s for s in optimize.list_studies(SPL)}
frozen, rows, pis, pms = {}, [], [], []
for cid, c in CANDS.items():
    params = [x for x in json.load(open(c["cfg"]))["configs"] if x["name"] == c["name"]][0]["params"]
    parts, rr = [], []
    for k in c["studies"]:
        st = sts[k]; uni = evalcore.Universe(st["rows"], "validation", jobs=4)
        try: df = uni.trades(validate.vec_of(params))
        finally: uni.close()
        df["inst"] = st["pair"] + ":" + df.symbol; df["study"] = k; parts.append(df); rr += st["rows"]
    df = pd.concat(parts, ignore_index=True)
    tw0 = int(min(r["t_warm"] for r in rr)); tw1 = int(max(r["t_train_end"] for r in rr))
    vw0 = int(min(r["t_train_end"] for r in rr)); vw1 = int(max(r["t_val_end"] for r in rr))
    t_d0, t_d1 = pf.day_range(tw0, tw1); v_d0, v_d1 = pf.day_range(vw0, vw1)
    adm = pf.admit_v2(df.inst.to_numpy(), df.entry_ts.to_numpy(), df.exit_ts.to_numpy(), df.unit.to_numpy())
    both = df[adm & (df.in_train | df.in_win)]
    fe = pf.estimate_f(both.entry_ts.to_numpy(), both.exit_ts.to_numpy(), t_d0, v_d1); f = fe["f"]
    T, V = df[adm & df.in_train], df[adm & df.in_win]
    t, v = pf.run_v2(T, t_d0, t_d1, f), pf.run_v2(V, v_d0, v_d1, f)
    row = dict(cand_id=cid, studies="|".join(c["studies"]), f_pct=f * 100, conc_p50=fe["p50"], conc_p95=fe["p95"], conc_max=fe["max"],
               val_start=str(pd.Timestamp(vw0).date()), val_end=str(pd.Timestamp(vw1).date()), n_instruments_val=int(V.inst.nunique()))
    row.update({"t_" + k: x for k, x in t.items()}); row.update({"v_" + k: x for k, x in v.items()})
    row["v_net_r_long"] = float(V.loc[V.direction > 0, "r0"].sum()); row["v_net_r_short"] = float(V.loc[V.direction < 0, "r0"].sum())
    row["v_trades_long"] = int((V.direction > 0).sum()); row["v_trades_short"] = int((V.direction < 0).sum())
    rows.append(row)
    pi = V.groupby(["study", "symbol"]).r0.agg(trades="size", net_r="sum", win_rate=lambda s: (s > 0).mean()).reset_index(); pi["cand_id"] = cid; pis.append(pi)
    m = V.assign(month=pd.to_datetime(V.exit_ts).dt.to_period("M").astype(str)).groupby("month").r0.agg(trades="size", net_r="sum").reset_index(); m["ret_pct"] = m.net_r * f * 100; m["cand_id"] = cid; pms.append(m)
    frozen[cid] = dict(cand_id=cid, f=f, conc=fe, studies=c["studies"], params={k: params for k in c["studies"]}, variant=c["name"])
pd.DataFrame(rows).to_csv(f"{OUT}/candidates_validation.csv", index=False)
pd.concat(pis).to_csv(f"{OUT}/per_instrument_validation.csv", index=False); pd.concat(pms).to_csv(f"{OUT}/per_month_validation.csv", index=False)
json.dump(dict(rule="PREREG 22.1 portfolio v2, f frozen from train+validation; PREREG 24/25 candidates", param_names=list(cfgmod.fs.PARAM_NAMES), candidates=frozen), open(f"{OUT}/frozen.json", "w"), indent=1)
json.dump(dict(run_id="C6-0001", git_commit=run_stage.git_info(), data_hashes={s: data.archive_hashes(s) for s in data.STEMS}, cost_model_version=costs.COST_MODEL_VERSION), open(f"{OUT}/run_meta.json", "w"), indent=1)
pd.set_option("display.width", 200)
print(pd.DataFrame(rows).T.to_string())
