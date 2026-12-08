# -*- coding: utf-8 -*-
"""The bounded-memory reader of the per-trade file (I-067) gives the same rows and values as a plain read_csv, with sorted categories (so a group-by gives the string order), the zone filter, the instrument batches, and the
four audit computations that depend on it give what the plain pandas code gives."""
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact_audit import lean_trades as LT  # noqa: E402

COLS = ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]


def make(path, n=2500, seed=3):
    rng = np.random.default_rng(seed)
    syms = ["Zeta", "Alpha", "Mid", "Beta"]
    units = ["S%02d|%s|M15" % (k, syms[k % 4]) for k in (7, 3, 11, 0, 5, 9, 2, 10)] + ["Bad_unit_without_bar"]
    why = ["stop", "gap_stop", "opposite_signal_at_close", "own_exit_at_close"]
    t0 = 1_500_000_000
    df = pd.DataFrame({
        "unit_id": rng.choice(units, n),
        "t_signal": t0 + np.sort(rng.integers(0, 90_000_000, n)),
        "side": rng.choice([-1, 1], n),
        "fill": np.round(rng.uniform(10, 20, n), 6),
        "exit_price": np.round(rng.uniform(10, 20, n), 6),
        "stop_distance": np.round(rng.uniform(0.1, 0.5, n), 6),
        "r_before_commission": np.round(rng.normal(0, 1.5, n), 8),
        "exit_reason": rng.choice(why, n),
        "zone": rng.choice([1, 1, 2, 3, 4], n),
        "next_open_worse_r": np.round(rng.uniform(0, 0.1, n), 6),
    })
    df["t_entry"] = df["t_signal"] + 900
    df["t_exit"] = df["t_entry"] + rng.integers(900, 90_000, n)
    df["r_after_commission"] = df["r_before_commission"] - 0.01
    df = df[COLS]
    with gzip.open(path, "wt") as f:
        f.write("# run P3-9999 | synthetic\n")
        df.to_csv(f, index=False)
    return df


def test_reader_matches_read_csv(tmp_path):
    p = tmp_path / "trades_all_units.csv.gz"
    make(p)
    full = pd.read_csv(p, comment="#")
    cols = ["unit_id", "t_signal", "side", "fill", "r_after_commission", "exit_reason"]
    for zones in (None, (1,), (1, 2, 3)):
        for chunk in (7, 500, 10_000):                                 # several chunks, one chunk
            ref = full if zones is None else full[full["zone"].isin(zones)]
            got = LT.read_trades_lean(p, cols, zones=zones, cat_cols=("unit_id", "exit_reason"), chunk=chunk)
            assert list(got["unit_id"].cat.categories) == sorted(ref["unit_id"].unique())           # sorted categories: group-by order = string order
            assert list(got["exit_reason"].cat.categories) == sorted(ref["exit_reason"].unique())
            assert "zone" not in got.columns
            assert len(got) == len(ref)
            for c in cols:
                a, b = got[c].astype(object).to_numpy(), ref[c].astype(object).to_numpy()
                assert (a == b).all(), c
            for c in ("t_signal", "side", "fill", "r_after_commission"):
                assert got[c].dtype == ref[c].dtype
            g1 = [k for k, _ in got.groupby("unit_id", sort=True, observed=True)]
            g2 = [k for k, _ in ref.groupby("unit_id", sort=True)]
            assert g1 == g2


def test_unit_category_and_missing(tmp_path):
    p = tmp_path / "t.csv.gz"
    make(p)
    got = LT.read_trades_lean(p, ["unit_id", "zone"], zones=(1,), chunk=300)
    ref = pd.read_csv(p, comment="#")
    ref = ref[ref["zone"] == 1]
    inst = LT.by_unit_category(got, lambda u: u.split("|")[1] if u.count("|") >= 1 else None)
    exp = ref["unit_id"].str.split("|").str[1]
    assert list(inst.categories) == sorted(exp.dropna().unique())
    assert (pd.Series(inst).astype(object).fillna("-").to_numpy() == exp.astype(object).fillna("-").to_numpy()).all()
    assert pd.Series(inst).isna().sum() == exp.isna().sum() > 0           # the unit without a bar size gives a missing value, as the string split does


def test_prep_and_small_int(tmp_path):
    p = tmp_path / "t.csv.gz"
    make(p)
    ref = pd.read_csv(p, comment="#")
    ref = ref[ref["zone"].isin([1, 2, 3])]
    wk_ref = pd.to_datetime(ref["t_entry"], unit="s").dt.to_period("W-SUN")

    def prep(ch):
        wk = pd.to_datetime(ch["t_entry"], unit="s").dt.to_period("W-SUN")
        return pd.DataFrame({"unit_id": ch["unit_id"], "zone": LT.small_int(ch["zone"]), "r_after_commission": ch["r_after_commission"], "week": wk.array.asi8.astype("int32")})

    got = LT.read_trades_lean(p, ["unit_id", "t_entry", "zone", "r_after_commission"], zones=(1, 2, 3), prep=prep, chunk=400)
    assert list(got.columns) == ["zone", "r_after_commission", "week", "unit_id"] and got["zone"].dtype == np.int8
    assert (got["zone"].to_numpy() == ref["zone"].to_numpy()).all() and (got["week"].to_numpy() == wk_ref.array.asi8).all()
    ws_ref = ref.assign(week=wk_ref).groupby(["unit_id", "zone", "week"], sort=False)["r_after_commission"].sum()
    got["u"] = got["unit_id"].cat.codes.to_numpy()
    ws = got.groupby(["u", "zone", "week"], sort=False)["r_after_commission"].sum()
    assert ws.to_numpy().tolist() == ws_ref.to_numpy().tolist()                   # the same sums in the same order
    assert LT.small_int(pd.Series([1, 300])).dtype == np.int64                    # does not fit: unchanged


def test_instrument_batches(tmp_path):
    p = tmp_path / "t.csv.gz"
    make(p)
    ref = pd.read_csv(p, comment="#")
    ref = ref[ref["zone"] == 1]
    ref_inst = ref["unit_id"].str.split("|").str[1]
    of_unit = lambda u: u.split("|")[1] if u.count("|") >= 1 else None          # noqa: E731
    batches, ui = LT.instrument_plan(p, (1,), of_unit, budget_rows=700, chunk=500)
    flat = [s for b in batches for s in b]
    assert flat == sorted(ref_inst.dropna().unique()) and len(batches) > 1
    rows = 0
    for b in batches:
        got = LT.read_instrument_batch(p, ["unit_id", "t_signal", "r_before_commission"], (1,), ui, b, chunk=300)
        sel = ref[ref_inst.isin(b)]
        assert len(got) == len(sel) and (got["t_signal"].to_numpy() == sel["t_signal"].to_numpy()).all()       # file order kept
        assert (got["unit_id"].astype(object).to_numpy() == sel["unit_id"].to_numpy()).all()
        rows += len(got)
    assert rows == int(ref_inst.notna().sum())


def _plain_stats(p):
    from research.p3_exact_audit import run_audits as RA
    tr = pd.read_csv(p, comment="#")
    tr = tr[tr["zone"].isin([1, 2, 3])]
    tr = tr.assign(week=pd.to_datetime(tr["t_entry"], unit="s").dt.to_period("W-SUN"))
    return RA._unit_zone_stats(tr[["unit_id", "zone", "week", "r_after_commission"]])


def test_part3_blocks_equal_whole_file(tmp_path):
    from research.p3_exact_audit import run_audits as RA
    df = make(tmp_path / "x.csv.gz", n=6000)
    srt = df.sort_values("unit_id", kind="stable")                    # the runner writes the trades of one unit together
    p = tmp_path / "sorted.csv.gz"
    with gzip.open(p, "wt") as f:
        f.write("# run P3-9999\n")
        srt.to_csv(f, index=False)
    ref = _plain_stats(p).sort_values(["unit_id", "zone"]).reset_index(drop=True)
    for chunk in (13, 700, 100_000):
        got = RA._stats_by_unit_blocks(p, chunk=chunk).sort_values(["unit_id", "zone"]).reset_index(drop=True)
        assert list(got.columns) == list(ref.columns)
        assert len(got) == len(ref)
        for c in ref.columns:
            a, b = got[c].to_numpy(), ref[c].to_numpy()
            assert ((a == b) | (pd.isna(a) & pd.isna(b))).all(), c      # exact, not close
    pytest_raises = __import__("pytest").raises
    with pytest_raises(RA._NotContiguous):                            # units interleaved: the blocks method refuses, the caller falls back to the whole file
        RA._stats_by_unit_blocks(tmp_path / "x.csv.gz", chunk=700)
