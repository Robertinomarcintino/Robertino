# -*- coding: utf-8 -*-
"""Description of a finished run of the exact-indicator track against its own random comparison, as one logged run. Nothing is counted toward N: no setup is tested, no candle is read; only the stored
tables of the described run are read (trades, unit-zone rows, luck table) and the frozen unit list.
Question answered (owner, O-215): did the setups do better or worse than random entries with the same direction mix, stop sizes and holding times, and where do the trades end?
Tables written (research/p3_exact_audit/tables/describe_<RUN>_of_<DESCRIBED>_*.csv):
  A  per zone: every unit with enough trades, its weekly t against the mean and spread of the weekly t of its own random sets
  B  per zone and side: trades, winners, mean R; per zone and exit reason: share and mean R
  C  stopped trades: how soon after the entry the stop was hit
  D  per zone and exit frame (standard stop / the indicator's own levels)
  E  very large single results (|R| of 20 and more): how many, on which instruments, and the pooled mean R per zone and side with and without them
  F  per instrument, zone and side: trades, mean R, median R
Usage: python -m research.p3_exact_audit.describe_against_luck <described run dir> <units.json> <list sha256>"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import union_categoricals

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402
from research.p3_exact_audit import stream_stats as SS   # noqa: E402

SCRIPT = "research/p3_exact_audit/describe_against_luck.py"
STOPS = ("stop", "gap_stop")
LARGE_R = 20.0          # a description threshold only; no rule of any list uses it


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


TRADE_USECOLS = ["unit_id", "t_entry", "t_exit", "side", "r_after_commission", "exit_reason", "zone"]


def read_trades(path, chunk: int = 2_000_000) -> pd.DataFrame:
    """The per-trade file of a run, zones 1 to 3 only, read in chunks: only the columns this description uses, unit ids and exit reasons held as categories
    (categories sorted, so a group-by gives the same order as on the strings). The same rows and values as reading the whole file and keeping zones 1 to 3
    (I-067: a list of 27.8 million trades does not fit in memory as strings)."""
    frames, uid, why = [], [], []
    for ch in pd.read_csv(path, comment="#", usecols=TRADE_USECOLS, chunksize=chunk):
        ch = ch[ch["zone"].isin([1, 2, 3])]
        uid.append(pd.Categorical(ch["unit_id"].astype(object)))
        why.append(pd.Categorical(ch["exit_reason"].astype(object)))
        frames.append(ch.drop(columns=["unit_id", "exit_reason"]))
    if not frames:
        return pd.DataFrame(columns=TRADE_USECOLS)
    tr = pd.concat(frames, ignore_index=True)
    tr["unit_id"] = union_categoricals(uid, sort_categories=True)
    tr["exit_reason"] = union_categoricals(why, sort_categories=True)
    return tr


def by_unit_category(tr: pd.DataFrame, of_unit) -> pd.Categorical:
    """A per-trade category from a function of the unit id, computed once per distinct unit (sorted categories; a unit without a value gives a missing value)."""
    cats = tr["unit_id"].cat.categories
    vals = [of_unit(u) for u in cats]
    names = sorted({v for v in vals if v is not None})
    pos = {v: i for i, v in enumerate(names)}
    code_of_cat = np.array([pos[v] if v is not None else -1 for v in vals] + [-1], dtype=np.int64)
    codes = tr["unit_id"].cat.codes.to_numpy()
    return pd.Categorical.from_codes(code_of_cat[np.where(codes < 0, len(cats), codes)], categories=names)


def part_a(z: pd.DataFrame, lk: pd.DataFrame) -> pd.DataFrame:
    rows = []
    z = z.merge(lk, on="unit_id", how="left")
    for k in (1, 2, 3):
        d = z[(z["zone"] == k) & z["ok_min_trades"] & z["t_weekly"].notna()].copy()
        m, s = d["z%d_m_t" % k].astype(float), d["z%d_s_t" % k].astype(float)
        ok = m.notna() & (s > 0) & (s < 10)                     # a spread of 10 and more comes from sets with very few weeks; such units are counted apart
        d, m, s = d[ok], m[ok], s[ok]
        dist = (d["t_weekly"].astype(float) - m) / s
        rows.append({"zone": k, "units_with_enough_trades": int(ok.size), "units_compared": int(ok.sum()), "not_compared_spread_10_or_more_or_missing": int((~ok).sum()),
                     "median_weekly_t_of_units": float(d["t_weekly"].median()), "median_of_random_mean_t": float(m.median()),
                     "share_units_above_their_random_mean": float((dist > 0).mean()), "median_distance_in_spreads": float(dist.median()),
                     "quartile_25": float(dist.quantile(0.25)), "quartile_75": float(dist.quantile(0.75)),
                     "share_2_spreads_above": float((dist >= 2).mean()), "share_2_spreads_below": float((dist <= -2).mean()),
                     "units_mean_r_positive": int(d["ok_mean_r_positive"].sum()), "units_zone_passed": int(d["zone_ok"].sum()),
                     "passes_expected_by_luck_counted": float(((d["z%d_share_pass" % k].astype(float) * d["n_sets"] + 1.0) / (d["n_sets"] + 2.0)).sum()),
                     "passes_expected_by_luck_bell": float(d["z%d_p_norm" % k].astype(float).sum())})
    return pd.DataFrame(rows)


_SUM_COLS = ["n", "n_win", "n_r", "sum_r", "n_large", "n_small", "sum_small", "sum_large", "n_d0", "n_d3", "n_d7"]
_NEX = 256                  # exit reasons per key; code 255 is a missing exit reason


def _merge_base(parts):
    d = pd.concat(parts)
    g = d.groupby(level=0)
    out = g[_SUM_COLS].sum()
    out["max_large"] = g["max_large"].max()
    out["min_large"] = g["min_large"].min()
    return out


def stream_trades(path, frame_of, spill_dir, chunk: int = 2_000_000):
    """One pass over the per-trade file (zones 1 to 3). Returns the per-group sums and counts (group: instrument, frame, zone, side, exit reason; the same rows and values as `read_trades` followed by the
    group-bys of the description), the values that the exact medians need (written to two spill files), the (zone, unit) pairs with a large result, and the names of the codes."""
    frames, insts, exits, unit_info = {}, {}, {}, {}
    inst_names, frame_names, exit_names = [], [], []
    sp_r, sp_d = SS.Spill(spill_dir, "r"), SS.Spill(spill_dir, "days")
    parts, acc, large_pairs, n_rows = [], None, set(), 0
    for ch in SS.read_chunks(path, TRADE_USECOLS, chunk):
        ch = ch[ch["zone"].isin([1, 2, 3])]
        if not len(ch):
            continue
        n_rows += len(ch)
        r = ch["r_after_commission"].to_numpy(dtype=np.float64)
        zi = ch["zone"].to_numpy().astype(np.int64) - 1
        sb = (ch["side"].to_numpy() > 0).astype(np.int64)
        codes, uniq = pd.factorize(ch["unit_id"])
        fid_u = np.full(len(uniq) + 1, -1, dtype=np.int64)       # the last entry is for code -1 (missing unit id)
        iid_u = np.full(len(uniq) + 1, -1, dtype=np.int64)
        for j, name in enumerate(uniq):
            info = unit_info.get(name)
            if info is None:
                fr = frame_of.get(name)
                it = name.split("|")[1]                         # as before: a unit id without "|" is an error
                if fr is not None and fr not in frames:
                    frames[fr] = len(frame_names)
                    frame_names.append(fr)
                if it not in insts:
                    insts[it] = len(inst_names)
                    inst_names.append(it)
                info = unit_info[name] = (frames[fr] if fr is not None else -1, insts[it])
            fid_u[j], iid_u[j] = info
        fid, iid = fid_u[codes], iid_u[codes]
        ecodes, euniq = pd.factorize(ch["exit_reason"])
        eid_u = np.full(len(euniq) + 1, _NEX - 1, dtype=np.int64)
        for j, name in enumerate(euniq):
            if name not in exits:
                if len(exit_names) >= _NEX - 1:
                    raise RuntimeError("more than %d exit reasons" % (_NEX - 1))
                exits[name] = len(exit_names)
                exit_names.append(name)
            eid_u[j] = exits[name]
        eid = eid_u[ecodes]
        if len(frame_names) >= 63 or len(inst_names) >= 100_000:
            raise RuntimeError("too many frames or instruments for the group key")
        days = (ch["t_exit"].to_numpy() - ch["t_entry"].to_numpy()) / 86400.0
        large = np.abs(r) >= LARGE_R
        stop_ids = np.array([nm in STOPS for nm in exit_names] + [False] * (_NEX - len(exit_names)))
        stopped = stop_ids[eid]
        key = ((((iid + 1) * 64 + (fid + 1)) * 3 + zi) * 2 + sb) * _NEX + eid
        d = pd.DataFrame({"k": key, "r": r, "win": r > 0, "large": large, "rs": np.where(large, np.nan, r), "rl": np.where(large, r, np.nan),
                          "d0": days == 0, "d3": days <= 3, "d7": days <= 7})
        g = d.groupby("k")
        parts.append(pd.DataFrame({"n": g["r"].size(), "n_win": g["win"].sum(), "n_r": g["r"].count(), "sum_r": g["r"].sum(), "n_large": g["large"].sum(),
                                   "n_small": g["rs"].count(), "sum_small": g["rs"].sum(), "sum_large": g["rl"].sum(), "max_large": g["rl"].max(), "min_large": g["rl"].min(),
                                   "n_d0": g["d0"].sum(), "n_d3": g["d3"].sum(), "n_d7": g["d7"].sum()}))
        if len(parts) >= 8:
            acc = _merge_base(([acc] if acc is not None else []) + parts)
            parts = []
        ge = zi * 2 + sb
        ok = ~np.isnan(r)
        sp_r.append(r[ok], np.where(iid >= 0, iid * 6 + ge, -(ge + 1))[ok])
        sel = stopped & (fid >= 0) & ~np.isnan(days)
        sp_d.append(days[sel], (fid * 3 + zi)[sel])
        if large.any():
            for kk in np.unique(codes[large & (codes >= 0)] * 3 + zi[large & (codes >= 0)]):
                large_pairs.add((int(kk % 3) + 1, uniq[int(kk // 3)]))
    if parts:
        acc = _merge_base(([acc] if acc is not None else []) + parts)
    sp_r.close()
    sp_d.close()
    return {"base": acc, "spill_r": sp_r, "spill_days": sp_d, "large_pairs": large_pairs, "inst_names": inst_names, "frame_names": frame_names, "exit_names": exit_names, "n_rows": n_rows}


def _decode(base, st):
    """The group table with its key decoded: zone, side name, exit reason name (None when missing), frame name (None), instrument name, and the integer codes."""
    k = base.index.to_numpy().astype(np.int64)
    eid = k % _NEX
    k = k // _NEX
    sb = k % 2
    k = k // 2
    zi = k % 3
    k = k // 3
    fid = k % 64 - 1
    iid = k // 64 - 1
    b = base.copy()
    b["zone"] = zi + 1
    b["side_name"] = np.where(sb == 1, "buy", "sell")
    en = np.array(st["exit_names"] + [None], dtype=object)
    b["exit_reason"] = np.where(eid == _NEX - 1, None, en[np.minimum(eid, len(st["exit_names"]))])
    fn = np.array(st["frame_names"] + [None], dtype=object)
    b["frame"] = fn[fid]                                         # -1 indexes the last entry: None
    inn = np.array(st["inst_names"] + [None], dtype=object)
    b["inst"] = inn[iid]
    b["eid"], b["fid"], b["iid"], b["zi"], b["sb"] = eid, fid, iid, zi, sb
    return b


def _mean(num, den):
    return num / den.where(den > 0)


def compute(run_dir, list_path, footer, spill_dir=None, chunk: int = 2_000_000):
    """The tables A to F and the summary text of the description of `run_dir`, with `footer` as last line of the text. Allocates no run ID. Returns (tables {file suffix: frame} in the order of writing, text,
    trades read (zones 1 to 3)). The per-trade file is read once in chunks; memory stays bounded whatever its size."""
    run_dir, list_path = Path(run_dir), Path(list_path)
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
    a = part_a(z, lk)
    own_dir = spill_dir is None
    sdir = SS.make_spill_dir() if own_dir else spill_dir
    try:
        st = stream_trades(T / "trades_all_units.csv.gz", frame_of, sdir, chunk)
        b = _decode(st["base"], st) if st["base"] is not None else None
        if b is None:
            raise SystemExit("no trade of zones 1 to 3 in the per-trade file")
        n_frames = len(st["frame_names"])
        med_e = SS.exact_group_medians(lambda: ((v, np.where(g >= 0, g % 6, -g - 1)) for v, g in st["spill_r"].chunks()), 6)
        med_f = SS.exact_group_medians(lambda: ((v, g) for v, g in st["spill_r"].chunks()), 6 * len(st["inst_names"]))
        med_c = SS.exact_group_medians(lambda: st["spill_days"].chunks(), 3 * n_frames) if n_frames else np.array([])
    finally:
        if own_dir:
            SS.remove_spill_dir(sdir)
    sums = ["n", "n_win", "n_r", "sum_r", "n_large", "n_small", "sum_small", "sum_large", "n_d0", "n_d3", "n_d7"]

    def roll(df, keys):
        return df.groupby(keys)[sums].sum().reset_index()

    def stats(df, keys, cols):
        """group-by result with the columns of the description: trades, winners_share, mean_r."""
        s = roll(df, keys)
        s["trades"] = s["n"]
        s["winners_share"] = s["n_win"] / s["n"]
        s["mean_r"] = _mean(s["sum_r"], s["n_r"])
        return s

    ex_ok = b["eid"] != _NEX - 1
    b1 = stats(b, ["zone", "side_name"], None)[["zone", "side_name", "trades", "winners_share", "mean_r"]]
    tot = b.groupby("zone")["n"].sum()
    b2 = stats(b[ex_ok], ["zone", "exit_reason"], None)[["zone", "exit_reason", "trades", "winners_share", "mean_r"]]
    b2["share_of_zone_trades"] = b2["trades"] / b2["zone"].map(tot)
    b3 = stats(b[ex_ok], ["zone", "side_name", "exit_reason"], None)[["zone", "side_name", "exit_reason", "trades", "mean_r"]]
    stop_mask = b["exit_reason"].isin(STOPS) & (b["fid"] >= 0)
    c = roll(b[stop_mask], ["zone", "frame"])
    c["stopped_trades"] = c["n"]
    c["on_the_first_candle_after_entry"] = c["n_d0"] / c["n"]
    c["within_3_days"] = c["n_d3"] / c["n"]
    c["within_7_days"] = c["n_d7"] / c["n"]
    fidx = {nm: i for i, nm in enumerate(st["frame_names"])}
    c["median_days"] = [med_c[fidx[f] * 3 + zz - 1] for f, zz in zip(c["frame"], c["zone"])]
    c = c[["zone", "frame", "stopped_trades", "on_the_first_candle_after_entry", "within_3_days", "within_7_days", "median_days"]]
    bf = b[b["fid"] >= 0].copy()
    bf["n_stopped"] = np.where(bf["exit_reason"].isin(STOPS), bf["n"], 0)
    dd = bf.groupby(["zone", "frame"])[sums + ["n_stopped"]].sum().reset_index()
    dd["trades"] = dd["n"]
    dd["winners_share"] = dd["n_win"] / dd["n"]
    dd["mean_r"] = _mean(dd["sum_r"], dd["n_r"])
    dd["stopped_share"] = dd["n_stopped"] / dd["n"]
    d = dd[["zone", "frame", "trades", "winners_share", "mean_r", "stopped_share"]]
    e1 = roll(b, ["zone", "side_name"])
    e1["trades"] = e1["n"]
    e1["mean_r"] = _mean(e1["sum_r"], e1["n_r"])
    e1["median_r"] = [med_e[(zz - 1) * 2 + (1 if sn == "buy" else 0)] for zz, sn in zip(e1["zone"], e1["side_name"])]
    e1["large_trades"] = e1["n_large"]
    e1["mean_r_without_large"] = _mean(e1["sum_small"], e1["n_small"])
    e1 = e1[["zone", "side_name", "trades", "mean_r", "median_r", "large_trades", "mean_r_without_large"]]
    bl = b[(b["n_large"] > 0) & b["inst"].notna()]
    e2 = bl.groupby(["zone", "inst"]).agg(large_trades=("n_large", "sum"), highest_r=("max_large", "max"), lowest_r=("min_large", "min"), sum_r=("sum_large", "sum")).reset_index()
    pairs = pd.DataFrame([(zz, nm.split("|")[1]) for zz, nm in st["large_pairs"]], columns=["zone", "inst"])
    nun = pairs.groupby(["zone", "inst"]).size()
    e2["units"] = [int(nun.get((zz, it), 0)) for zz, it in zip(e2["zone"], e2["inst"])]
    e2 = e2[["zone", "inst", "large_trades", "units", "highest_r", "lowest_r", "sum_r"]]
    bi = b[b["iid"] >= 0]
    f = roll(bi, ["inst", "zone", "side_name"])
    f["trades"] = f["n"]
    f["mean_r"] = _mean(f["sum_r"], f["n_r"])
    iidx = {nm: i for i, nm in enumerate(st["inst_names"])}
    f["median_r"] = [med_f[iidx[it] * 6 + (zz - 1) * 2 + (1 if sn == "buy" else 0)] for it, zz, sn in zip(f["inst"], f["zone"], f["side_name"])]
    f["large_trades"] = f["n_large"]
    f = f[["inst", "zone", "side_name", "trades", "mean_r", "median_r", "large_trades"]]
    fm = f[f["trades"] >= 1000].pivot_table(index=["inst", "side_name"], columns="zone", values="mean_r")
    missing_zones = [z for z in (1, 2, 3) if z not in fm.columns]          # no group has 1,000 trades in that zone: the pivot has no column for it, and no group can qualify (dropna alone would keep groups with zone 1 only)
    if missing_zones:
        all_pos_txt = "none: no instrument and side has 1,000 trades or more in zone %s, so none can be positive in all three zones" % " or ".join(str(z) for z in missing_zones)
    else:
        fm = fm.dropna()
        all_pos = fm[(fm > 0).all(axis=1)]
        all_pos_txt = all_pos.round(4).to_string()
    txt = ["A  units against their own random comparison", a.round(4).to_string(index=False), "", "B  by side", b1.round(4).to_string(index=False), "", "B  by exit reason",
           b2.round(4).to_string(index=False), "", "B  by side and exit reason", b3.round(4).to_string(index=False), "", "C  time to stop", c.round(4).to_string(index=False), "",
           "D  by frame", d.round(4).to_string(index=False), "", "E  results of %g R and more in size, by zone and side" % LARGE_R, e1.round(4).to_string(index=False), "",
           "E  the same by zone and instrument (10 largest sums in size)", e2.reindex(e2["sum_r"].abs().sort_values(ascending=False).index).head(10).round(2).to_string(index=False), "",
           "F  instrument and side with a positive pooled mean R in all three zones (1,000 trades and more per zone and side; a description of all setups together, not a tested setup)",
           all_pos_txt, "", footer]
    tables = {"_A_units_against_random.csv": a, "_B_by_side.csv": b1, "_B_by_exit_reason.csv": b2, "_B_by_side_and_exit_reason.csv": b3, "_C_time_to_stop.csv": c, "_D_by_frame.csv": d,
              "_E_large_results_by_side.csv": e1, "_E_large_results_by_instrument.csv": e2, "_F_by_instrument_and_side.csv": f}
    return tables, "\n".join(txt) + "\n", st["n_rows"]


WRITE_ORDER = ["_A_units_against_random.csv", "_B_by_side.csv", "_B_by_exit_reason.csv", "_B_by_side_and_exit_reason.csv", "_C_time_to_stop.csv", "_D_by_frame.csv",
               "_E_large_results_by_side.csv", "_E_large_results_by_instrument.csv", "_F_by_instrument_and_side.csv"]


def main():
    run_dir, list_path, list_sha = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    if sha(list_path) != list_sha:
        raise SystemExit("unit list does not have the given sha256")
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tabs = HERE / "tables"
    tag = "describe_%s_of_%s" % (run.run_id, run_dir.name)
    outputs, notes = [], {"described_run": run_dir.name, "counted": False, "candles_read": False, "unit_list_sha256": list_sha,
                          "trades_file_sha256": sha(run_dir / "tables" / "trades_all_units.csv.gz")}
    try:
        footer = runlog.figure_footer(run.run_id, dh, "stored tables of %s only, zones 1 to 3; no candle read" % run_dir.name)
        tables, text, n_read = compute(run_dir, list_path, footer)
        for suffix in WRITE_ORDER:
            tables[suffix].to_csv(tabs / (tag + suffix), index=False)
            outputs.append(str(tabs / (tag + suffix)))
        notes["wall_seconds"] = round(time.time() - t0, 1)
        notes["trades_read"] = int(n_read)
        notes["large_r_threshold"] = LARGE_R
        (tabs / (tag + "_summary.txt")).write_text(text, encoding="utf-8")
        outputs.append(str(tabs / (tag + "_summary.txt")))
        runlog.finish_run(run, outputs, "ok", notes=notes)
        print(run.run_id)
        print(text.rstrip("\n"))
    except Exception:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
