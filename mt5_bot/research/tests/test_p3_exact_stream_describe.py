# -*- coding: utf-8 -*-
"""The streaming description(bounded memory: describe_against_luck.compute) gives the tables and the text of the in-memory computation it replaced (reference below: the body of the former main, unchanged), on a small
synthetic run with ties, negative and very large results, a group of one, missing results, a unit outside the list and a unit without a frame; any chunk size, and with a tiny budget for the exact medians."""
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact_audit import describe_against_luck as D  # noqa: E402
from research.p3_exact_audit import stream_stats as SS  # noqa: E402

COLS = ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]


def make_run(root, n=6000, seed=4):
    rng = np.random.default_rng(seed)
    syms = ["Zeta", "Alpha", "Mid", "Beta", "Solo"]
    units = ["S%02d|%s|H1" % (k, syms[k % 5 if k < 14 else 4]) for k in range(15)]
    listed = units[:-2]                                             # the last two units are not in the list: no frame
    why = ["stop", "gap_stop", "opposite_signal_at_close", "own_exit_at_close", "target"]
    u = rng.choice(units[:-1], n)
    u[0] = units[-1]                                                # one trade of a unit alone (a group of one)
    t_entry = 1_500_000_000 + np.sort(rng.integers(0, 90_000_000, n)) // 3600 * 3600
    dur = rng.choice([0, 0, 3600, 86400, 3 * 86400, 7 * 86400, 7 * 86400 + 3600, 30 * 86400], n)
    r = np.round(rng.normal(-0.1, 1.2, n), 1)                       # ties
    r[rng.random(n) < 0.01] = rng.choice([25.0, -31.5, 20.0, -20.0, 400.0], (rng.random(n) < 0.01).sum() or 1)[0]
    big = rng.random(n) < 0.01
    r[big] = rng.choice([25.0, -31.5, 20.0, -20.0, 400.0], big.sum())
    r[rng.random(n) < 0.004] = np.nan
    df = pd.DataFrame({"unit_id": u, "t_signal": t_entry - 3600, "t_entry": t_entry, "t_exit": t_entry + dur, "side": rng.choice([-1, 1], n), "fill": 1.0, "exit_price": 1.0, "stop_distance": 0.1,
                       "r_before_commission": r, "r_after_commission": r, "exit_reason": rng.choice(why, n, p=[.35, .1, .2, .3, .05]), "zone": rng.choice([0, 1, 1, 2, 3, 3, 4], n), "next_open_worse_r": 0.0})
    df.loc[df.index[::331], "exit_reason"] = np.nan
    tabs = root / "tables"
    tabs.mkdir(parents=True)
    with gzip.open(tabs / "trades_all_units.csv.gz", "wt") as f:
        f.write("# run P3-9999 | synthetic\n")
        df[COLS].to_csv(f, index=False)
    rows, lk = [], []
    for x in listed:
        for k in (1, 2, 3):
            rows.append({"unit_id": x, "zone": k, "ok_min_trades": True, "t_weekly": float(rng.normal(0, 1)), "ok_mean_r_positive": bool(rng.random() < .5), "zone_ok": bool(rng.random() < .2)})
    pd.DataFrame(rows).to_csv(tabs / "unit_zone_rows.csv", index=False)
    lk = pd.DataFrame({"unit_id": listed, "n_sets": 200})
    for k in (1, 2, 3):
        lk["z%d_m_t" % k] = rng.normal(0, 0.3, len(listed))
        lk["z%d_s_t" % k] = rng.uniform(0.5, 2, len(listed))
        lk["z%d_share_pass" % k] = rng.uniform(0, 0.3, len(listed))
        lk["z%d_p_norm" % k] = rng.uniform(0, 0.3, len(listed))
    lk.to_csv(tabs / "luck_by_unit.csv", index=False)
    lst = {"units": [{"unit_id": x, "exit": {"stop": {"mode": "atr" if i % 3 else "level"}, "target": {"mode": "none"}}} for i, x in enumerate(listed)]}
    (root / "units.json").write_text(json.dumps(lst))
    return df


def reference(root, footer):
    """The in-memory computation of the former main(), line for line."""
    run_dir, list_path = root, root / "units.json"
    frame_of = {}
    for u in json.loads(list_path.read_text(encoding="utf-8"))["units"]:
        own = u["exit"]["stop"]["mode"] != "atr" or u["exit"]["target"]["mode"] != "none"
        frame_of[u["unit_id"]] = "own levels" if own else "standard stop"
    T = run_dir / "tables"
    z = pd.read_csv(T / "unit_zone_rows.csv", comment="#")
    z = z[z["zone"].astype(str).isin(["1", "2", "3"])].copy()
    z["zone"] = z["zone"].astype(int)
    for col in ("ok_mean_r_positive", "ok_min_trades", "zone_ok"):
        z[col] = z[col].astype(str).str.lower().eq("true")
    lk = pd.read_csv(T / "luck_by_unit.csv", comment="#")
    a = D.part_a(z, lk)
    tr = D.read_trades(T / "trades_all_units.csv.gz")
    r = tr["r_after_commission"].astype(float)
    tr["win"] = r > 0
    tr["frame"] = D.by_unit_category(tr, frame_of.get)
    tr["side_name"] = np.where(tr["side"] > 0, "buy", "sell")
    b1 = tr.groupby(["zone", "side_name"]).agg(trades=("win", "size"), winners_share=("win", "mean"), mean_r=("r_after_commission", "mean")).reset_index()
    tot = tr.groupby("zone")["win"].size()
    b2 = tr.groupby(["zone", "exit_reason"]).agg(trades=("win", "size"), winners_share=("win", "mean"), mean_r=("r_after_commission", "mean")).reset_index()
    b2["share_of_zone_trades"] = b2["trades"] / b2["zone"].map(tot)
    b3 = tr.groupby(["zone", "side_name", "exit_reason"]).agg(trades=("win", "size"), mean_r=("r_after_commission", "mean")).reset_index()
    st = tr[tr["exit_reason"].isin(D.STOPS)].copy()
    days = (st["t_exit"] - st["t_entry"]) / 86400.0
    st["days"] = days
    c = st.groupby(["zone", "frame"]).agg(stopped_trades=("days", "size"), on_the_first_candle_after_entry=("days", lambda x: float((x == 0).mean())),
                                          within_3_days=("days", lambda x: float((x <= 3).mean())), within_7_days=("days", lambda x: float((x <= 7).mean())),
                                          median_days=("days", "median")).reset_index()
    tr["stopped"] = tr["exit_reason"].isin(D.STOPS)
    d = tr.groupby(["zone", "frame"]).agg(trades=("win", "size"), winners_share=("win", "mean"), mean_r=("r_after_commission", "mean"), stopped_share=("stopped", "mean")).reset_index()
    tr["inst"] = D.by_unit_category(tr, lambda u: u.split("|")[1])
    tr["large"] = r.abs() >= D.LARGE_R
    e1 = tr.groupby(["zone", "side_name"]).agg(trades=("win", "size"), mean_r=("r_after_commission", "mean"), median_r=("r_after_commission", "median"),
                                             large_trades=("large", "sum")).reset_index()
    small = tr[~tr["large"]].groupby(["zone", "side_name"])["r_after_commission"].mean().rename("mean_r_without_large").reset_index()
    e1 = e1.merge(small, on=["zone", "side_name"], how="left")
    e2 = tr[tr["large"]].groupby(["zone", "inst"]).agg(large_trades=("win", "size"), units=("unit_id", "nunique"), highest_r=("r_after_commission", "max"),
                                                       lowest_r=("r_after_commission", "min"), sum_r=("r_after_commission", "sum")).reset_index()
    f = tr.groupby(["inst", "zone", "side_name"]).agg(trades=("win", "size"), mean_r=("r_after_commission", "mean"), median_r=("r_after_commission", "median"),
                                                      large_trades=("large", "sum")).reset_index()
    fm = f[f["trades"] >= 1000].pivot_table(index=["inst", "side_name"], columns="zone", values="mean_r")
    if [z_ for z_ in (1, 2, 3) if z_ not in fm.columns]:                  # corrected rule of part F (a missing zone column: no group qualifies); the rest of the body is the former main's
        all_pos_txt = "none: no instrument and side has 1,000 trades or more in zone %s, so none can be positive in all three zones" % " or ".join(str(z_) for z_ in (1, 2, 3) if z_ not in fm.columns)
    else:
        fm = fm.dropna()
        all_pos_txt = fm[(fm > 0).all(axis=1)].round(4).to_string()
    txt = ["A  units against their own random comparison", a.round(4).to_string(index=False), "", "B  by side", b1.round(4).to_string(index=False), "", "B  by exit reason",
           b2.round(4).to_string(index=False), "", "B  by side and exit reason", b3.round(4).to_string(index=False), "", "C  time to stop", c.round(4).to_string(index=False), "",
           "D  by frame", d.round(4).to_string(index=False), "", "E  results of %g R and more in size, by zone and side" % D.LARGE_R, e1.round(4).to_string(index=False), "",
           "E  the same by zone and instrument (10 largest sums in size)", e2.reindex(e2["sum_r"].abs().sort_values(ascending=False).index).head(10).round(2).to_string(index=False), "",
           "F  instrument and side with a positive pooled mean R in all three zones (1,000 trades and more per zone and side; a description of all setups together, not a tested setup)",
           all_pos_txt, "", footer]
    tabs = {"_A_units_against_random.csv": a, "_B_by_side.csv": b1, "_B_by_exit_reason.csv": b2, "_B_by_side_and_exit_reason.csv": b3, "_C_time_to_stop.csv": c, "_D_by_frame.csv": d,
            "_E_large_results_by_side.csv": e1, "_E_large_results_by_instrument.csv": e2, "_F_by_instrument_and_side.csv": f}
    return tabs, "\n".join(txt) + "\n", len(tr)


def nz(text):
    """The text with a rounded negative zero written as zero and runs of blanks as one: a mean that is exactly zero in theory (decimal results that cancel) is +/-1e-17 in either computation, depending on the order of the sums. Real results do not
    cancel to the last bit; on the real runs the texts are compared byte for byte."""
    import re
    return re.sub(r"[ ]+", " ", re.sub(r"(?<![0-9.])-0\.0+(?![0-9])", lambda m: m.group(0)[1:], text))


def same_tables(ref, got):
    assert list(ref) == list(got)
    for k in ref:
        o, n = ref[k].reset_index(drop=True), got[k].reset_index(drop=True)
        assert list(o.columns) == list(n.columns), k
        assert len(o) == len(n), k
        for c in o.columns:
            if o[c].dtype.kind in "fiub":
                assert o[c].dtype == n[c].dtype, (k, c, o[c].dtype, n[c].dtype)
                ov, nv = o[c].to_numpy(float), n[c].to_numpy(float)
                assert np.array_equal(np.isnan(ov), np.isnan(nv)), (k, c)
                m = ~np.isnan(ov)
                assert np.allclose(ov[m], nv[m], rtol=1e-12, atol=1e-15), (k, c)
            else:
                assert (o[c].astype(object).where(o[c].notna(), "-").to_numpy() == n[c].astype(object).where(n[c].notna(), "-").to_numpy()).all(), (k, c)


def test_streaming_description_equals_in_memory(tmp_path):
    root = tmp_path / "P3-9998"
    make_run(root)
    rt, rtxt, rn = reference(root, "FOOT")
    assert len(rt["_E_large_results_by_instrument.csv"]) > 3 and rt["_C_time_to_stop.csv"]["median_days"].notna().all()
    for chunk, budget in ((700, 12_000_000), (4000, 12_000_000), (100_000, 12_000_000), (1111, 40)):
        old = SS.exact_group_medians
        if budget != 12_000_000:
            SS.exact_group_medians = lambda fn, g, budget=budget, old=old: old(fn, g, budget=budget, hist_cells=2000)
        try:
            tt, txt, n = D.compute(root, root / "units.json", "FOOT", spill_dir=None, chunk=chunk)
        finally:
            SS.exact_group_medians = old
        assert n == rn
        same_tables(rt, tt)
        assert nz(txt) == nz(rtxt)


def test_streaming_description_other_spill_dir_is_cleaned(tmp_path):
    root = tmp_path / "P3-9997"
    make_run(root, n=1500, seed=9)
    sd = tmp_path / "spill"
    sd.mkdir()
    D.compute(root, root / "units.json", "F", spill_dir=str(sd), chunk=500)
    assert sorted(p.suffix for p in sd.iterdir()) == [".f8", ".f8", ".i4", ".i4"]       # a given directory is the caller's: it is not removed


def _part_f(tmp_path, zones_with_trades):
    """Part F of the text of a run whose only instrument ('Zeta') has 1,100 trades on each side in the given zones, a positive mean R on the buy side everywhere and on the sell side except in zone 2."""
    root = tmp_path / "P3-9996"
    make_run(root, n=1500, seed=3)
    rows = []
    for z in zones_with_trades:
        for side in (1, -1):
            r = 0.5 if side > 0 else (-0.3 if z == 2 else 0.3)
            for i in range(1100):
                rows.append({"unit_id": "S00|Zeta|H1", "t_signal": 1_500_000_000 + i * 3600, "t_entry": 1_500_000_000 + i * 3600, "t_exit": 1_500_000_000 + i * 3600 + 3600, "side": side, "fill": 1.0,
                             "exit_price": 1.0, "stop_distance": 0.1, "r_before_commission": r, "r_after_commission": r, "exit_reason": "stop", "zone": z, "next_open_worse_r": 0.0})
    with gzip.open(root / "tables" / "trades_all_units.csv.gz", "wt") as f:
        f.write("# run P3-9999 | synthetic\n")
        pd.DataFrame(rows)[COLS].to_csv(f, index=False)
    _, txt, _ = D.compute(root, root / "units.json", "FOOT", chunk=700)
    return txt[txt.index("F  instrument and side"):]


def test_part_f_lists_groups_positive_in_all_three_zones(tmp_path):
    f = _part_f(tmp_path, (1, 2, 3))
    assert "Zeta" in f and "buy" in f and "sell" not in f.split("\n", 1)[1]
    assert "none:" not in f


def test_part_f_missing_zone_column_means_no_group_qualifies(tmp_path):
    f = _part_f(tmp_path, (1,))                                     # no group has 1,000 trades in zones 2 and 3: the pivot has no column for them
    assert "none: no instrument and side has 1,000 trades or more in zone 2 or 3" in f
    assert "Zeta" not in f
    f = _part_f(tmp_path / "b", (1, 3)) if (tmp_path / "b").mkdir() is None else None
    assert "in zone 2, so none" in f and "Zeta" not in f
