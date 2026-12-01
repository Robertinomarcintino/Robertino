"""Per series x pair split boundaries and eligibility (PREREG 3.4, 4, 16.1-16.2).
Indices refer to the FULL entry-bar array of the pair.  Windows (entry-bar index ranges, half-open):
  warm-up [0, i_warm)   train [i_warm, i_train_end)   validation [i_train_end, i_val_end)
  tracks D/H: vault [i_val_end, i_vault_end)  test [i_vault_end, n)   (test = last 3 calendar months)
  track M   : holdout [i_val_end, n)  (i_vault_end = n; no test)
Pre-test bars (after warm-up) are cut by bar count: train floor(55%), validation floor(25%), vault the rest
(track M: 50/25/25 of all post-warm-up bars).  Embargo: no entries within one signal-bar duration after a
boundary (stored as t_*_embargo_until)."""
from __future__ import annotations

import argparse
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from numba import njit

from . import data, pairs as pr

WARM = 600
SPLIT_COLS = ["stem", "row", "symbol", "region", "asset_class", "pair", "track"]


@njit(cache=True)
def _quality(o, h, l, c, ts):
    n = len(c)
    bad = 0
    jumps = 0
    for i in range(n):
        if h[i] < l[i] or h[i] < max(o[i], c[i]) - 1e-12 or l[i] > min(o[i], c[i]) + 1e-12:
            bad += 1
        elif o[i] <= 0 or h[i] <= 0 or l[i] <= 0 or c[i] <= 0:
            bad += 1
        if i > 0:
            if ts[i] <= ts[i - 1]:
                bad += 1
            elif c[i] > 0 and c[i - 1] > 0 and abs(np.log(c[i] / c[i - 1])) > 0.40:
                jumps += 1
    return bad, jumps


def compute_split(entry_ts, n_sig, pair, last_ts_native, first_ts_native, bad_frac, n_jump):
    """-> dict of boundaries/eligibility for one series x pair."""
    n = len(entry_ts)
    r = dict(n_entry=n, n_signal=int(n_sig), n_jump=int(n_jump), bad_frac=float(bad_frac))
    reasons = []
    first = pd.Timestamp(int(entry_ts[0])) if n else None
    last = pd.Timestamp(int(entry_ts[-1])) if n else None
    span_ok = n > 0 and first + pd.DateOffset(months=15) <= last
    r["span_months"] = float((last - first).days / 30.4375) if n else 0.0
    if pair.track in ("D", "H"):
        if not span_ok:
            reasons.append("span<15mo")
        if n - WARM < 1000:
            reasons.append("entry_bars<1000")
    else:
        if n - WARM < 3000:
            reasons.append("entry_bars<3000")
    if n_sig < 120:
        reasons.append("signal_bars<120")
    if bad_frac > 0.01:
        reasons.append("data_quality")
    nan = -1
    b = dict(i_warm=nan, i_train_end=nan, i_val_end=nan, i_vault_end=nan)
    if True:
        if n > WARM:
            if pair.track in ("D", "H"):
                tstart = last - pd.DateOffset(months=3)
                i_test = int(np.searchsorted(entry_ts, tstart.value, "left"))
                m = i_test - WARM
                if m >= 3:
                    a = WARM + int(m * 0.55)
                    bb = a + int(m * 0.25)
                    b = dict(i_warm=WARM, i_train_end=a, i_val_end=bb, i_vault_end=i_test)
                    if min(a - WARM, bb - a, i_test - bb) < 1:
                        reasons.append("empty_window")
                else:
                    reasons.append("empty_window")
            else:
                m = n - WARM
                a = WARM + int(m * 0.50)
                bb = a + int(m * 0.25)
                b = dict(i_warm=WARM, i_train_end=a, i_val_end=bb, i_vault_end=n)
                if min(a - WARM, bb - a, n - bb) < 1:
                    reasons.append("empty_window")
        else:
            reasons.append("empty_window")
    r.update(b)
    sig = pr.signal_ns(pair)
    for k in ("i_warm", "i_train_end", "i_val_end", "i_vault_end"):
        i = b[k]
        r["t" + k[1:]] = int(entry_ts[i]) if 0 <= i < n else -1
    r["t_train_end_embargo_until"] = r["t_train_end"] + sig if r["t_train_end"] >= 0 else -1
    r["t_val_end_embargo_until"] = r["t_val_end"] + sig if r["t_val_end"] >= 0 else -1
    r["first_ts"] = int(entry_ts[0]) if n else -1
    r["last_ts"] = int(entry_ts[-1]) if n else -1
    r["eligible"] = len(reasons) == 0
    r["reason"] = ";".join(reasons)
    r["reason1"] = reasons[0] if reasons else "eligible"
    return r


def _chunk(stem, rows):
    ix = data.load_index(stem)
    out = []
    for ri in rows:
        row = ix.iloc[ri]
        arrs = data.row_arrays(stem, row)
        bad, jumps = _quality(arrs[1], arrs[2], arrs[3], arrs[4], arrs[0])
        bf = bad / max(len(arrs[0]), 1)
        for p in pr.pairs_for_stem(stem):
            try:
                e, s = pr.build_pair(arrs, stem, row["region"], row["asset_class"], p)
                d = compute_split(e.ts, len(s), p, arrs[0][-1], arrs[0][0], bf, jumps)
            except Exception as ex:      # logged, never dropped
                d = dict(eligible=False, reason="error:" + repr(ex)[:80], reason1="error")
            d.update(stem=stem, row=int(ri), symbol=row["symbol"], region=row["region"],
                     asset_class=row["asset_class"], pair=p.name, track=p.track)
            out.append(d)
    return out


def build_splits(stems=None, jobs=4, chunk=200):
    stems = stems or data.STEMS
    tasks = []
    for st in stems:
        n = len(data.load_index(st))
        tasks += [(st, list(range(a, min(a + chunk, n)))) for a in range(0, n, chunk)]
    res = Parallel(n_jobs=jobs)(delayed(_chunk)(s, r) for s, r in tasks)
    df = pd.DataFrame([d for r in res for d in r])
    for c in [c for c in df.columns if c.startswith("t_") and "embargo" not in c or c in ("first_ts", "last_ts")]:
        df[c.replace("t_", "dt_", 1) if c.startswith("t_") else "dt_" + c] = pd.to_datetime(
            df[c].where(df[c] >= 0), unit="ns")
    return df.sort_values(["stem", "row", "pair"]).reset_index(drop=True)


def eligibility_table(df, path):
    lines = ["# Eligibility by pair x asset class", "",
             "Counts of series (series x pair). Each excluded series is counted under its FIRST failing rule "
             "(order: span, entry bars, signal bars, data quality, empty window). Source: splits.parquet.", ""]
    df = df.assign(cls=df.region + "/" + df.asset_class)
    for pair in pr.ALL_PAIRS:
        d = df[df.pair == pair]
        if d.empty:
            continue
        lines += [f"## {pair} (track {pr.PAIRS[pair].track}) -- eligible {int(d.eligible.sum())} / {len(d)}", "",
                  "| asset class | eligible | excluded | " + " | ".join(sorted(d[~d.eligible].reason1.unique())) + " |",
                  "|---|---|---|" + "---|" * d[~d.eligible].reason1.nunique()]
        rs_ = sorted(d[~d.eligible].reason1.unique())
        for cls, g in d.groupby("cls"):
            cnt = Counter(g[~g.eligible].reason1)
            lines.append(f"| {cls} | {int(g.eligible.sum())} | {int((~g.eligible).sum())} | "
                         + " | ".join(str(cnt.get(r, 0)) for r in rs_) + " |")
        lines.append("")
    Path(path).write_text("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/P1-0002")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--stems", nargs="*")
    a = ap.parse_args()
    t = time.time()
    df = build_splits(a.stems, a.jobs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / "splits.parquet", index=False)
    eligibility_table(df, out / "eligibility_by_pair.md")
    print(f"splits: {len(df)} rows, eligible {int(df.eligible.sum())}, {time.time() - t:.0f}s")
    print(df.groupby("pair").eligible.agg(["sum", "count"]).to_string())


if __name__ == "__main__":
    main()
