"""Behaviour summary of a Trading 212 CFD history export (owner's own manual trades).

Privacy and data rules (run-log I-020):
- the export stays OUTSIDE the repository (it holds deposits, withdrawals and card fragments);
- only ratios and counts are printed, no money amounts, no result per instrument;
- no market data is loaded: everything comes from the file itself, so trades inside locked
  periods (validation, sealed) can be summarised without touching locked price data.

Usage: python -I t212_summary.py <export.csv> [<out.json>]
"""
import hashlib
import json
import sys

import pandas as pd


def summarise(path):
    raw = open(path, "rb").read()
    d = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    c = d[d["Record Type"] == "Closed position"].copy()
    c["res"] = c["Total result (account currency)"].astype(float)
    c["o"] = pd.to_datetime(c["Date opened (UTC)"], utc=True)
    c["cl"] = pd.to_datetime(c["Date closed (UTC)"], utc=True)
    c["hold_h"] = (c.cl - c.o).dt.total_seconds() / 3600
    w, l = c[c.res > 0], c[c.res < 0]
    gp, gl = w.res.sum(), -l.res.sum()
    ls = (-l.res).sort_values(ascending=False)
    o = d[d["Record Type"] == "Order"]
    with_stop = set(o[o["Order type"].isin(["STOP LOSS", "TRAILING STOP"])]["Position ID"].dropna())
    c["had_stop"] = c["Position ID"].isin(with_stop)
    months = c.groupby(c.cl.dt.strftime("%Y-%m")).res.sum()
    ex = o[(o.Status == "EXECUTED") & (o.Intent == "CLOSE")]
    edges = [0, 1, 4, 24, 72, 168, 1e9]
    labels = ["<1h", "1-4h", "4-24h", "1-3d", "3-7d", ">7d"]
    b = pd.cut(c.hold_h, edges, labels=labels)
    buckets = {}
    for lab in labels:
        s = c[b == lab]
        buckets[lab] = {
            "n": int(len(s)),
            "win_rate": round(float((s.res > 0).mean()), 3) if len(s) else None,
            "share_gross_loss": round(float(-s[s.res < 0].res.sum() / gl), 3),
            "share_gross_profit": round(float(s[s.res > 0].res.sum() / gp), 3),
        }
    return {
        "file_sha256": hashlib.sha256(raw).hexdigest(),
        "closed_positions": int(len(c)),
        "first_open": str(c.o.min().date()),
        "last_close": str(c.cl.max().date()),
        "win_rate": round(len(w) / len(c), 3),
        "avg_win_over_avg_loss": round(float(w.res.mean() / -l.res.mean()), 2),
        "median_win_over_median_loss": round(float(w.res.median() / -l.res.median()), 2),
        "profit_factor": round(float(gp / gl), 2),
        "months": int(len(months)),
        "profitable_months": int((months > 0).sum()),
        "hold_h_median_winners": round(float(w.hold_h.median()), 1),
        "hold_h_median_losers": round(float(l.hold_h.median()), 1),
        "share_loss_top10": round(float(ls.head(10).sum() / gl), 3),
        "share_loss_top20": round(float(ls.head(20).sum() / gl), 3),
        "profit_factor_without_top20_losers_hindsight": round(float(gp / (gl - ls.head(20).sum())), 2),
        "largest_loss_over_median_win": round(float(ls.iloc[0] / w.res.median()), 0),
        "share_positions_with_stop_order": round(float(c.had_stop.mean()), 3),
        "share_gross_loss_from_positions_without_stop": round(
            float(-c[(~c.had_stop) & (c.res < 0)].res.sum() / gl), 3),
        "closing_orders_executed": ex["Order type"].value_counts().to_dict(),
        "direction": c.Direction.value_counts().to_dict(),
        "open_hour_utc_top6": {int(k): int(v) for k, v in c.o.dt.hour.value_counts().head(6).items()},
        "positions_by_instrument_top15": c.groupby("Instrument").size().sort_values(ascending=False).head(15).to_dict(),
        "hold_buckets": buckets,
    }


if __name__ == "__main__":
    out = summarise(sys.argv[1])
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w", encoding="utf-8").write(text)
    print(text)
