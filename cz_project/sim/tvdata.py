"""Loaders for raw TradingView MCP results saved under cz_project/tv_bars/.
Raw files are copied byte-for-byte from the tool results; nothing is edited."""
from __future__ import annotations
import glob, json, os
import numpy as np
import pandas as pd

TV_BARS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tv_bars")


def _bars_to_df(d):
    b = d["bars"]
    if isinstance(b, dict):  # columns format
        df = pd.DataFrame({"time": b["t"], "open": b["o"], "high": b["h"], "low": b["l"],
                           "close": b["c"], "volume": b["v"]})
    else:
        df = pd.DataFrame(b).rename(columns={"t": "time", "o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    return df


def load_ohlcv(stem: str, tv_dir: str = TV_BARS):
    """stem e.g. 'OANDA_EURUSD_60' -> merges <stem>_ohlcv.json and <stem>_ohlcv_p*.json pages.
    Duplicated timestamps across pages must carry identical values (else error)."""
    files = sorted(glob.glob(os.path.join(tv_dir, f"{stem}_ohlcv.json")) + glob.glob(os.path.join(tv_dir, f"{stem}_ohlcv_p*.json")))
    if not files:
        raise FileNotFoundError(stem)
    dfs, meta = [], []
    for f in files:
        d = json.load(open(f))
        dfs.append(_bars_to_df(d))
        meta.append({k: d.get(k) for k in ("symbol", "interval", "count", "has_more", "next_date_to")} | {"file": os.path.basename(f)})
    df = pd.concat(dfs, ignore_index=True).sort_values("time")
    dup = df[df.duplicated("time", keep=False)]
    if len(dup):
        chk = dup.groupby("time").nunique()
        if (chk.drop(columns=[]) > 1).any().any():
            raise ValueError(f"{stem}: conflicting duplicate bars across pages")
    df = df.drop_duplicates("time").reset_index(drop=True)
    return df, meta
