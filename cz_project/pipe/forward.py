"""PREREG 18.4 selection (no validation is run here): per study, the 10 best DISTINCT trials that pass the
train gates (net R > 0 and PF >= 1.15 at base cost, valid score > -1), plus BASE, BASE long-only and BASE
short-only.  Writes forward_configs.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sim import fastsim as fs

from . import configs as cfgmod


def select(trials: pd.DataFrame, k=10):
    pcols = ["p_" + n for n in fs.LEGACY_PARAM_NAMES]
    base = {c[1]: c[2] for c in cfgmod.load_configs("runs/P1-0002/stage1_configs.json")}
    out = {}
    for study, g in trials.groupby("study"):
        g = g[(g.score > -1) & (g.net_r_train > 0) & (g.pf_train >= 1.15)].sort_values(
            ["score", "trial"], ascending=[False, True])
        g = g.drop_duplicates(subset=pcols)
        chosen = []
        for _, r in g.head(k).iterrows():
            v = {n: (None if pd.isna(r["p_" + n]) else float(r["p_" + n])) for n in fs.LEGACY_PARAM_NAMES}
            for n in fs.PARAM_NAMES[fs.N_LEGACY:]:      # appended P2-0003 parameters: absent/NaN in old rows -> default
                if "p_" + n in r and not pd.isna(r["p_" + n]):
                    v[n] = float(r["p_" + n])
            chosen.append(dict(name=f"{study}#t{int(r.trial)}", trial=int(r.trial), params=v))
        refs = [dict(name=n, trial=None, params=cfgmod._vec_to_dict(base[n]))
                for n in ("BASE", "BASE_LONG", "BASE_SHORT")]
        out[study] = dict(n_passing_selected=len(chosen), configs=chosen + refs)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/S2-0001")
    a = ap.parse_args()
    t = pd.read_parquet(Path(a.runs) / "trials.parquet")
    doc = dict(rule="PREREG 18.4", param_names=fs.LEGACY_PARAM_NAMES, studies=select(t))
    (Path(a.runs) / "forward_configs.json").write_text(json.dumps(doc, indent=1))
    print(f"{len(doc['studies'])} studies; forwarded trials: {sum(s['n_passing_selected'] for s in doc['studies'].values())}")


if __name__ == "__main__":
    main()
