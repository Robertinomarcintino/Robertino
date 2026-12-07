# -*- coding: utf-8 -*-
"""Lead's reader of a finished run of the exact-indicator track: prints the summary and small tables from the run's own tables. Reads only; changes nothing.
Usage: python read_run.py <run_dir> <units.json>"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

run_dir, list_path = Path(sys.argv[1]), Path(sys.argv[2])
T = run_dir / "tables"
pass
h = json.loads(list_path.read_text(encoding="utf-8"))
meta = {}
for u in h["units"]:
    c = u["components"][0]
    own = u["exit"]["stop"]["mode"] != "atr" or u["exit"]["target"]["mode"] != "none"
    meta[u["unit_id"]] = (c["indicator"], c["role"], "OWN" if own else "STD", u["entry"].get("long_key") or u["entry"].get("comp"), json.dumps(c.get("params", {}), sort_keys=True))
z = pd.read_csv(T / "unit_zone_rows.csv", comment="#")
s = pd.read_csv(T / "unit_summary.csv", comment="#")
lk = pd.read_csv(T / "luck_by_unit.csv", comment="#")
try:
    err = pd.read_csv(T / "unit_errors.csv", comment="#")
except Exception:
    err = pd.DataFrame()
print("rows: zone", len(z), "summary", len(s), "luck", len(lk), "errors", len(err))
if len(err):
    print(err.head(20).to_string()[:3000])
z = z[z["zone"].astype(str).isin(["1", "2", "3"])].copy()
z["zone"] = z["zone"].astype(int)
for col in ("ok_mean_r_positive", "ok_min_trades", "ok_t_weekly", "zone_ok", "unit_classified"):
    z[col] = z[col].astype(str).str.lower().eq("true")
p = z.pivot(index="unit_id", columns="zone", values=["n_trades", "mean_r", "t_weekly", "zone_ok", "ok_min_trades", "ok_mean_r_positive", "ok_t_weekly"])
n_units = len(p)
g = lambda name: p[name].astype(float) if name in ("n_trades", "mean_r", "t_weekly") else p[name].astype(bool)
enough = g("ok_min_trades").all(axis=1)
pos = g("ok_mean_r_positive").all(axis=1)
strong = g("ok_t_weekly").all(axis=1)
cls = g("zone_ok").all(axis=1)
print("\nunits %d | enough trades in all three zones %d | of those: mean R > 0 in all three %d, t >= 2 in all three %d | classified %d"
      % (n_units, int(enough.sum()), int((enough & pos).sum()), int((enough & strong).sum()), int(cls.sum())))
for zz in (1, 2, 3):
    print("  zone %d: enough trades %d, mean R > 0 %d, t >= 2 %d, zone passed %d" % (zz, int(g("ok_min_trades")[zz].sum()), int((g("ok_min_trades")[zz] & g("ok_mean_r_positive")[zz]).sum()),
                                                                                   int((g("ok_min_trades")[zz] & g("ok_t_weekly")[zz]).sum()), int(g("zone_ok")[zz].sum())))
zp = g("zone_ok").sum(axis=1)
print("  zones passed per unit:", dict(zp.value_counts().sort_index()))
e = p[enough]
mr = e["mean_r"].astype(float)
print("\namong units with enough trades in all three zones (%d): mean R per zone, quartiles" % len(e))
print(mr.describe().loc[["25%", "50%", "75%"]].round(4).to_string())
print("  positive in 0/1/2/3 zones:", dict((mr > 0).sum(axis=1).value_counts().sort_index()))
tt = e["t_weekly"].astype(float)
print("  weekly t per zone, quartiles\n" + tt.describe().loc[["25%", "50%", "75%", "max"]].round(3).to_string())
# luck
print("\nexpected by luck (sum of p_zone_product) %.4f | by counting %.4f | old joint share %.4f" % (lk["p_zone_product"].sum(), lk["p_emp_product"].sum(), lk["p_luck"].sum()))
for zz in (1, 2, 3):
    c = "z%d_p_norm" % zz
    print("  zone %d: sum of chances %.2f (units with a chance > 0: %d); mean of benchmark mean t %.3f, mean spread %.3f" % (zz, lk[c].sum(), int((lk[c] > 0).sum()), lk["z%d_m_t" % zz].mean(), lk["z%d_s_t" % zz].mean()))
# zone pass counts against chance per zone
for zz in (1, 2, 3):
    print("  zone %d alone: units passed %d against expected by luck %.2f" % (zz, int(g("zone_ok")[zz].sum()), lk["z%d_p_norm" % zz].sum()))
# by indicator / role / frame
m = pd.DataFrame.from_dict(meta, orient="index", columns=["indicator", "role", "frame", "key", "params"])
d = pd.DataFrame({"enough": enough, "pos_all": enough & pos, "classified": cls, "zones_passed": zp}).join(m)
d["min_t"] = p["t_weekly"].astype(float).min(axis=1)
d["min_mean"] = p["mean_r"].astype(float).min(axis=1)
d["instrument"] = [i.split("|")[1] for i in d.index]
print("\nby indicator: units, enough trades, positive in all three, passed 2 zones, classified")
bi = d.groupby("indicator").agg(units=("enough", "size"), enough=("enough", "sum"), pos_all=("pos_all", "sum"), two=("zones_passed", lambda x: int((x >= 2).sum())), classified=("classified", "sum"))
print(bi.to_string())
print("\nby role / frame:")
print(d.groupby(["role", "frame"]).agg(units=("enough", "size"), enough=("enough", "sum"), pos_all=("pos_all", "sum"), two=("zones_passed", lambda x: int((x >= 2).sum())), classified=("classified", "sum")).to_string())
print("\nby instrument (top 12 by units positive in all three zones):")
bx = d.groupby("instrument").agg(units=("enough", "size"), enough=("enough", "sum"), pos_all=("pos_all", "sum"), classified=("classified", "sum")).sort_values("pos_all", ascending=False)
print(bx.head(12).to_string())
print("\nclassified units:")
cu = d[d.classified]
for uid, r in cu.iterrows():
    print(" ", uid, r.indicator, r.role, r.frame, r.key, "| trades", [int(x) for x in p.loc[uid]["n_trades"]], "mean R", [round(float(x), 3) for x in p.loc[uid]["mean_r"]], "t", [round(float(x), 2) for x in p.loc[uid]["t_weekly"]])
print("\nbest 25 units with enough trades in all three zones, by the lowest weekly t of the three zones:")
b = d[d.enough].sort_values("min_t", ascending=False).head(25)
for uid, r in b.iterrows():
    print("  %-34s %-16s %-9s %-3s | trades %s | mean R %s | t %s%s" % (uid, r.indicator, r.role, r.frame, [int(x) for x in p.loc[uid]["n_trades"]], [round(float(x), 3) for x in p.loc[uid]["mean_r"]],
                                                                 [round(float(x), 2) for x in p.loc[uid]["t_weekly"]], "  CLASSIFIED" if r.classified else ""))
d.to_csv(run_dir / "tables" / "lead_overview_by_unit.csv")
