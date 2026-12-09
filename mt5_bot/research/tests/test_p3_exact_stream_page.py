# -*- coding: utf-8 -*-
"""The streamed sums and counts of the result page give the same means as the plain pandas group-by on the whole file, in any chunk size, with a unit without an instrument and a missing result."""
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact_audit import stream_stats as SS  # noqa: E402


def make(path, n=3000, seed=11):
    rng = np.random.default_rng(seed)
    units = ["S%02d|%s|H4" % (k, ["Zeta", "Alpha", "Mid"][k % 3]) for k in range(9)] + ["NoBarUnit"]
    df = pd.DataFrame({"unit_id": rng.choice(units, n), "zone": rng.choice([0, 1, 2, 3, 4], n), "side": rng.choice([-1, 1], n), "r_after_commission": np.round(rng.normal(0, 2, n), 4)})
    df.loc[df.index[::97], "r_after_commission"] = np.nan
    with gzip.open(path, "wt") as f:
        f.write("# run P3-9999 | synthetic\n")
        df.to_csv(f, index=False)
    return df


def inst(u):
    return u.split("|")[1] if u.count("|") >= 1 else None


def test_means_equal_pandas(tmp_path):
    p = tmp_path / "t.csv.gz"
    df = make(p)
    df["instrument"] = df["unit_id"].map(inst)
    for chunk in (13, 700, 100_000):
        n, s = SS.means_by_keys(p, inst, chunk=chunk)
        assert n == len(df)
        bz = s.groupby(["zone", "side"])[["r_sum", "r_n"]].sum()
        ref = df.groupby(["zone", "side"])["r_after_commission"].mean()
        assert list(bz.index) == list(ref.index)
        assert np.allclose((bz["r_sum"] / bz["r_n"]).to_numpy(), ref.to_numpy(), rtol=1e-13, atol=1e-15)
        sn = s[s["instrument"].notna()].groupby(["instrument", "side", "zone"])[["r_sum", "r_n"]].sum()
        refi = df.dropna(subset=["instrument"]).groupby(["instrument", "side", "zone"])["r_after_commission"].mean()
        assert list(sn.index) == list(refi.index)
        assert np.allclose((sn["r_sum"] / sn["r_n"]).to_numpy(), refi.to_numpy(), rtol=1e-13, atol=1e-15)
        assert s[s["instrument"].isna()]["r_n"].sum() == df[df["instrument"].isna()]["r_after_commission"].notna().sum() > 0
