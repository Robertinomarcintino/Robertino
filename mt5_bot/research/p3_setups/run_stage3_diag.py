# -*- coding: utf-8 -*-
"""Stage-3 DIAGNOSTICS (separate logged run). Defines no new variant, changes no rule, writes nothing to the registry, adds nothing to N.

    python research/p3_setups/run_stage3_diag.py [--source-run P3-0028] [--n-sets 200] [--nproc 3] [--out DIR] [--runs-root DIR]

D1 costs: every definition x cell of the source run re-run with spread = 0 and commission = 0 (signals rebuilt by the same code; the D-035
   entry-hour test, stops, floors, exits and the one-position rule unchanged). Zero spread changes which limit orders fill (the ask reaches the
   limit earlier), which stops are hit (the ask-side stop of shorts is hit later, the bid-side stop of longs unchanged) and so the trade set; n differs.
D2 timing value: random benchmark (200 sets) of every filter-none definition in nine named cells, on the source run's cached bars (real costs).
D3 anatomy: exit reasons, win rate, winner/loser R, floor share, per setup x timeframe, definitions and the random sets of D2."""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import adapter, defs, diag, figs, pipeline, randbench, stats  # noqa: E402

D2_CELLS = [("H1", "long", "fx_major_minor"), ("H1", "long", "fx_cross"), ("H1", "long", "index"), ("H4", "long", "fx_major_minor"),
            ("H4", "long", "index"), ("D1", "long", "fx_major_minor"), ("D1", "long", "index"), ("D1", "long", "share_us"),
            ("D1", "recent", "share_us")]
SEED = randbench.SEED


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-run", default="P3-0028")
    ap.add_argument("--tf", default="H1,H4,D1")
    ap.add_argument("--n-sets", type=int, default=200)
    ap.add_argument("--nproc", type=int, default=3)
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--source-raw-root", default=None, help="folder holding <source-run>/raw (default mt5_bot/runs)")
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    tfs = a.tf.split(",")
    src = adapter.get("real")
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_setups/run_stage3_diag.py", args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT,
                         runs_root=a.runs_root)
    run["study"] = "S3-diagnostics"
    run["source_run"] = a.source_run
    outputs = []
    src_raw = Path(a.source_raw_root or (MT5 / "runs")) / a.source_run / "raw"
    cells_src = pd.read_csv(tabs / "s3_cells.csv", comment="#")
    assert open(tabs / "s3_cells.csv").readline().split()[2] == a.source_run, "tables/ do not belong to the source run"
    wide_src = pd.read_csv(tabs / "s3_definitions.csv.gz", comment="#")
    res_src = pd.read_csv(tabs / "s3_results.csv.gz", comment="#")
    date_range = "%s .. %s (discovery)" % (dl.epoch_text(int(cells_src["t_first"].min()), True), dl.epoch_text(int(cells_src["t_last"].max()), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | diagnostic of %s" % a.source_run

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    # ------------------------------------------------------------------ D1: zero costs
    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    ns = type("NS", (), {"smoke_toy": False})()
    cells = R3.build_cells(ns, src, tfs)
    tasks = []
    for ci, c in enumerate(cells):
        for ii, r in enumerate(c["rows"]):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "source": "real",
                          "defs": c["defs"], "cell_i": ci, "zero_cost": True})
    w = {"H1": 12, "H4": 3, "D1": 1}
    order = sorted(range(len(tasks)), key=lambda k: -w[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(pipeline.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, errors = {}, []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append((tk["tf"], tk["track"], tk["group"], tk["row"]["symbol"], r["error"]))
            continue
        errors += [(e["tf"], e["track"], e["group"], e["symbol"], e["error"]) for e in r["errors"]]
        names.setdefault(tk["cell_i"], []).append(r["name"])
    keep = [(ci, c) for ci, c in enumerate(cells) if len(names.get(ci, [])) >= C.MIN_GROUP]
    t2 = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "defs": c["defs"]} for ci, c in keep]
    r2 = C.pool_map(pipeline.cell_stats_worker, t2, nproc=a.nproc)
    gross = pd.DataFrame([x for r in r2 for x in r["rows"]])
    gross_funnel = pd.DataFrame([x for r in r2 for x in r["funnel"]])
    # same cell set and boundaries as the source run
    assert set(gross["variant_id"]) == set(wide_src["variant_id"]), "definition x cell set differs from the source run"
    bnd_new = {(r["info"]["tf"], r["info"]["track"], r["info"]["group"]): r["info"]["boundary_epoch"] for r in r2}
    for r in cells_src.itertuples():
        assert bnd_new[(r.tf, r.track, r.group)] == r.boundary_epoch
    sf = pd.read_csv(tabs / "s3_signal_funnel.csv.gz", comment="#")
    chk = sf.merge(gross_funnel, on="variant_id", suffixes=("_src", "_zero"))
    assert (chk["signals_before_filter_src"] == chk["signals_before_filter_zero"]).all(), "signals differ from the source run"
    g = gross[gross["side"] == "both"][["variant_id", "tf", "track", "group", "cell", "setup", "filter", "exit", "part", "n", "mean_r", "mean_stop_A"]]
    nres = res_src[res_src["side"] == "both"][["variant_id", "part", "n", "mean_r", "mean_stop_A"]]
    d1 = g.merge(nres, on=["variant_id", "part"], suffixes=("_gross", "_net"))
    d1["cost_r_per_trade"] = d1["mean_r_gross"] - d1["mean_r_net"]
    d1 = d1.rename(columns={"mean_r_gross": "mean_r_zero_cost"})
    table(d1, "d1_costs_by_definition.csv.gz")

    def pooled(df, keys):
        rows = []
        for k, d in df.groupby(keys, sort=True):
            k = k if isinstance(k, tuple) else (k,)
            ng, nn = d["n_gross"].fillna(0), d["n_net"].fillna(0)
            row = dict(zip(keys, k))
            row.update({"definitions": len(d), "n_net": int(nn.sum()), "n_zero_cost": int(ng.sum()),
                        "mean_r_zero_cost": float((ng * d["mean_r_zero_cost"].fillna(0)).sum() / ng.sum()) if ng.sum() else np.nan,
                        "mean_r_net": float((nn * d["mean_r_net"].fillna(0)).sum() / nn.sum()) if nn.sum() else np.nan,
                        "mean_stop_A_net": float((nn * d["mean_stop_A_net"].fillna(0)).sum() / nn.sum()) if nn.sum() else np.nan,
                        "mean_stop_A_zero_cost": float((ng * d["mean_stop_A_gross"].fillna(0)).sum() / ng.sum()) if ng.sum() else np.nan})
            row["cost_r_per_trade"] = row["mean_r_zero_cost"] - row["mean_r_net"]
            rows.append(row)
        return pd.DataFrame(rows)

    d1["family"] = d1["group"].map(lambda g: "forex" if g.startswith("fx") else ("shares" if g.startswith("share") else g))
    p_fam = pooled(d1, ["setup", "tf", "family", "part"])
    p_fam["group"] = "FAMILY"
    p_tf = pooled(d1, ["setup", "tf", "part"])
    p_tf["group"] = "ALL"
    p_grp = pooled(d1, ["setup", "tf", "group", "part"])
    table(pd.concat([p_tf, p_fam, p_grp], ignore_index=True), "d1_costs_by_setup_tf.csv")
    print("D1 done %.0fs" % (time.time() - t0), flush=True)
    # ------------------------------------------------------------------ source cell lists / names
    cell_defs, cell_names = {}, {}
    for r in cells_src.itertuples():
        d = pipeline.cell_dir(src_raw, r.tf, r.track, r.group)
        cell_names[(r.tf, r.track, r.group)] = sorted(p.name.replace(".unit.npz", "") for p in d.glob("*.unit.npz"))
        setups = [s for s in src.SETUPS if src.applicable(s, r.tf, r.group)]
        cell_defs[(r.tf, r.track, r.group)] = defs.definitions(setups, r.tf)
        assert len(cell_defs[(r.tf, r.track, r.group)]) == r.n_definitions
    # ------------------------------------------------------------------ D3 anatomy of the definitions (all cells)
    t3 = [{"tf": k[0], "track": k[1], "group": k[2], "raw": str(src_raw), "names": cell_names[k], "defs": cell_defs[k]} for k in cell_defs]
    anat = pd.DataFrame([x for r in C.pool_map(diag.anatomy_worker, t3, nproc=a.nproc) for x in r["rows"]])
    # ------------------------------------------------------------------ D2 timing value
    tasks_d2 = []
    for cid, k in enumerate(D2_CELLS):
        if k not in cell_defs:
            errors.append((k[0], k[1], k[2], "(cell)", "D2 cell not in the source run"))
            continue
        brow = cells_src[(cells_src["tf"] == k[0]) & (cells_src["track"] == k[1]) & (cells_src["group"] == k[2])].iloc[0]
        cell = "%s:%s" % (k[1], k[2])
        items = []
        for di, (setup, filt, ex) in enumerate(cell_defs[k]):
            if filt != "none":
                continue
            vid = defs.variant_id(setup, filt, ex, k[0], k[1], k[2])
            w_ = wide_src[wide_src["variant_id"] == vid].iloc[0]
            if not (w_["n_A"] > 0 and w_["n_B"] > 0):
                continue
            items.append({"def_id": di, "exit": ex, "variant_id": vid,
                          "obs": {"mean_A": w_["mean_r_A"], "t_A": w_["t_weekly_A"], "mean_B": w_["mean_r_B"], "t_B": w_["t_weekly_B"]}})
        for q in range(0, len(items), 3):
            tasks_d2.append({"tf": k[0], "track": k[1], "group": k[2], "raw": str(src_raw), "names": cell_names[k], "boundary": int(brow["boundary_epoch"]),
                             "cell_id": cid, "items": items[q:q + 3], "n_sets": a.n_sets})
    r3 = C.pool_map(diag.timing_worker, tasks_d2, nproc=a.nproc)
    rows = []
    for tk, r in zip(tasks_d2, r3):
        if "error" in r:
            errors.append((tk["tf"], tk["track"], tk["group"], "(D2)", r["error"]))
            continue
        rows += r["rows"]
    d2 = pd.DataFrame(rows)
    d2 = d2[d2["note"] == ""].drop(columns=["note"])
    d2 = wide_src[["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "n_B", "mean_r_B"]].merge(d2, on="variant_id")
    d2["family"] = d2["cell"].str.split(":").str[1].map(lambda g: "forex" if g.startswith("fx") else ("shares" if g.startswith("share") else g))
    d2["above95_both"] = (d2["pct_mean_A"] > 95) & (d2["pct_mean_B"] > 95)
    d2["below5_both"] = (d2["pct_mean_A"] < 5) & (d2["pct_mean_B"] < 5)
    table(d2, "d2_timing_by_definition.csv")
    sset = d2.groupby("setup").agg(definitions=("variant_id", "size"), above95_both=("above95_both", "sum"), below5_both=("below5_both", "sum"),
                                   mean_pct_A=("pct_mean_A", "mean"), mean_pct_B=("pct_mean_B", "mean"),
                                   mean_r_A=("mean_r_A", "mean"), rand_mean_A=("rand_mean_mean_A", "mean"),
                                   mean_r_B=("mean_r_B", "mean"), rand_mean_B=("rand_mean_mean_B", "mean")).reset_index()
    table(sset, "d2_timing_by_setup.csv")
    # ------------------------------------------------------------------ D3 tables
    d2cells = {"%s:%s" % (k[1], k[2]) + "|" + k[0] for k in D2_CELLS}
    fam = lambda g: "forex" if g.startswith("fx") else ("shares" if g.startswith("share") else g)
    anat["family"] = anat["group"].map(fam)
    anat["in_d2"] = [("%s|%s" % (c, tf)) in d2cells for c, tf in zip(anat["cell"], anat["tf"])]
    cnt = [c for c in anat.columns if c.startswith("n") and c not in ("n_inst",)] + ["sum_win", "sum_loss", "sum_r"]
    cnt = [c for c in cnt if c in anat.columns]

    def anat_table(df, keys):
        s = df.groupby(keys)[cnt].sum().reset_index()
        n = s["n"].where(s["n"] > 0)
        o = s[keys].copy()
        o["n_trades"] = s["n"]
        for k in diag.REASONS:
            o["share_" + k] = s["n_" + k] / n
        o["win_rate"] = s["n_win"] / n
        o["mean_r_winners"] = s["sum_win"] / s["n_win"].where(s["n_win"] > 0)
        o["mean_r_losers"] = s["sum_loss"] / s["n_loss"].where(s["n_loss"] > 0)
        o["floor_share"] = s["n_floor"] / n
        o["mean_r"] = s["sum_r"] / n if "sum_r" in s else np.nan
        return o

    a_all = anat_table(anat, ["setup", "tf", "family", "exit"])
    a_all["scope"] = "definitions, all cells"
    a_d2 = anat_table(anat[anat["in_d2"]], ["setup", "tf", "family", "exit"])
    a_d2["scope"] = "definitions, D2 cells"
    rnd = d2.copy()
    for c in ("n", "n_win", "sum_win", "n_loss", "sum_loss", "n_floor") + tuple("n_" + k for k in diag.REASONS):
        rnd["x_" + c] = rnd["rand_" + c]
    rr = rnd.groupby(["setup", "tf", "family", "exit"])[[c for c in rnd.columns if c.startswith("x_")]].sum().reset_index()
    rr = rr.rename(columns={c: c[2:] for c in rr.columns if c.startswith("x_")})
    rr["sum_r"] = rr["sum_win"] + rr["sum_loss"]
    a_r = anat_table(rr, ["setup", "tf", "family", "exit"])
    a_r["scope"] = "random sets, D2 cells"
    table(pd.concat([a_all, a_d2, a_r], ignore_index=True), "d3_anatomy.csv")
    # ------------------------------------------------------------------ figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pa = p_tf[p_tf["part"] == "all"]
    fig, axes = plt.subplots(len(tfs), 1, figsize=(10, 3.4 * len(tfs)), squeeze=False, sharey=True)
    for ax, tf in zip(axes[:, 0], tfs):
        d = pa[pa["tf"] == tf].set_index("setup")
        x = np.arange(len(d))
        ax.bar(x - 0.2, d["mean_r_zero_cost"], 0.4, label="zero cost", color="#2a9d5c")
        ax.bar(x + 0.2, d["mean_r_net"], 0.4, label="net (%s)" % a.source_run, color="#c0392b")
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels(d.index)
        ax.set_ylabel("mean R, %s" % tf)
        ax.legend(fontsize=7)
    fig.suptitle("Diagnostic D1: mean R with zero costs and net, per setup (all definitions pooled)", fontsize=10)
    fig.text(0.005, 0.004, footer, fontsize=6, color="#444444")
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fp = out / "figures" / "d1_zero_cost_vs_net.png"
    fp.parent.mkdir(exist_ok=True)
    fig.savefig(fp, dpi=110)
    outputs.append(str(fp))
    from research.p3_setups import make_findings
    outputs.append(str(make_findings.append_diag(out, run.run_id, a.source_run, a.n_sets, SEED)))
    pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]).to_csv(tabs / "d_skipped.csv", index=False)
    wall = round(time.time() - t0, 1)
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips",
                      notes={"wall_seconds": wall, "diagnostic": True, "source_run": a.source_run, "n_sets": a.n_sets, "seed": SEED,
                             "n_definitions_x_cells_rerun": int(len(wide_src)), "n_d2_definitions": int(len(d2)), "registry": None,
                             "note": "diagnostic; no variant defined, nothing added to the registry or N"})
    print("RESULT %s wall %.0fs" % (run.run_id, wall))
    return run.run_id


if __name__ == "__main__":
    main()
