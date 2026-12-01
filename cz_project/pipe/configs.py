"""Stage-1 configuration set (PREREG 8, 15.4 + owner addition): 18 configurations.
#0 REF, #1 BASE, #2-#15 scrambled Sobol (seed 20261201) over fastsim.BOUNDS, #16 BASE long-only,
#17 BASE short-only.  Integer / toggle / categorical dimensions: floor(lo + u*(hi-lo+1)) (uniform over the
integers).  Drawn configs use zero_vol_mode = 1 (the project rule), m2_tf = 0 (weekly series not supplied)
and ema_slow = ema_fast + 1 if the draw would give ema_fast >= ema_slow.  M3/M5 are absent."""
from __future__ import annotations

import hashlib
import json
import math
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import qmc

from sim import fastsim as fs

SEED = 20261201
N_SOBOL = 14


def _vec_to_dict(v):
    """Legacy-layout names always; the P2-0003 appended parameters only if they differ from the default
    (so config files written before the extension are reproduced byte for byte)."""
    v = fs.pad_vector(v)
    dflt = fs.default_vector()
    names = list(fs.LEGACY_PARAM_NAMES) + [n for n in fs.PARAM_NAMES[fs.N_LEGACY:] if v[fs.IDX[n]] != dflt[fs.IDX[n]]]
    return {n: (None if math.isnan(float(v[fs.IDX[n]])) else float(v[fs.IDX[n]])) for n in names}


def dict_to_vec(d):
    """Missing (appended, P2-0003) parameters take their defaults; null = NaN."""
    dflt = fs.default_vector()
    return np.array([(float("nan") if d[n] is None else float(d[n])) if n in d else dflt[i]
                     for i, n in enumerate(fs.PARAM_NAMES)], np.float64)


def build_configs():
    ref = fs.default_vector()
    ref[fs.IDX["zero_vol_mode"]] = 0
    base = ref.copy()
    base[fs.IDX["zero_vol_mode"]] = 1
    out = [("REF", ref), ("BASE", base)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        u = qmc.Sobol(d=fs.N_LEGACY, scramble=True, seed=SEED).random(N_SOBOL)   # search space only
    for k in range(N_SOBOL):
        v = ref.copy()      # appended variant parameters stay at their (off) defaults
        for j, n in enumerate(fs.LEGACY_PARAM_NAMES):
            lo, hi, kind = fs.BOUNDS[n]
            if kind == "f":
                v[j] = lo + u[k, j] * (hi - lo)
            else:
                v[j] = min(hi, math.floor(lo + u[k, j] * (hi - lo + 1)))
        v[fs.IDX["zero_vol_mode"]] = 1
        v[fs.IDX["m2_tf"]] = 0
        if v[fs.IDX["ema_fast"]] >= v[fs.IDX["ema_slow"]]:
            v[fs.IDX["ema_slow"]] = v[fs.IDX["ema_fast"]] + 1
        out.append((f"SOBOL{k + 2}", v))
    for nm, d in (("BASE_LONG", 1), ("BASE_SHORT", 2)):
        v = base.copy()
        v[fs.IDX["direction"]] = d
        out.append((nm, v))
    return out


def write_configs(path):
    cfgs = build_configs()
    doc = {"seed": SEED, "n": len(cfgs), "param_names": fs.LEGACY_PARAM_NAMES,
           "configs": [{"id": i, "name": n, "params": _vec_to_dict(v)} for i, (n, v) in enumerate(cfgs)]}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(doc, indent=1))
    return doc


def load_configs(path):
    """-> list of (id, name, float64 vector)"""
    doc = json.loads(Path(path).read_text())
    assert doc["param_names"] == fs.PARAM_NAMES[:len(doc["param_names"])] and len(doc["param_names"]) >= fs.N_LEGACY, \
        "config file does not match fastsim.Config"
    return [(c["id"], c["name"], dict_to_vec(c["params"])) for c in doc["configs"]]


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else "runs/P1-0002/stage1_configs.json"
    d = write_configs(p)
    print(p, len(d["configs"]), "configs, sha256", file_sha256(p))
