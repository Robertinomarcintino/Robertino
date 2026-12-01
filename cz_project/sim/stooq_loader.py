"""Read-only helpers: deterministic series selection from the Stooq zips and resampling of the
signal-timeframe (HTF) bars from the entry bars.  Nothing here edits or writes market data."""
from __future__ import annotations

import io
import os
import zipfile

import numpy as np
import pandas as pd

CACHE = "/home/user/stooq_cache"
COLS = ["ticker", "per", "date", "time", "open", "high", "low", "close", "vol", "openint"]

# (class label, archive, path fragments in alphabetical member order, n picked)
CLASSES = {
    "hourly": [
        ("currencies", "data-4.zip", ["/currencies/major/", "/currencies/other/"], 4, "forex"),
        ("crypto", "data-4.zip", ["/cryptocurrencies/"], 4, "crypto"),
        ("indices", "data-4.zip", ["/indices/"], 2, "index"),          # 2 indices + 2 index cfds
        ("indices_cfd", "data-4.zip", ["/indices cfds/"], 2, "index"),
        ("us_stocks", "h_us_txt.zip", ["/nasdaq stocks/", "/nyse stocks/"], 4, "stock"),
    ],
    "5min": [
        ("currencies", "data-5.zip", ["/currencies/major/", "/currencies/other/"], 4, "forex"),
        ("crypto", "data-5.zip", ["/cryptocurrencies/"], 4, "crypto"),
        ("indices", "data-5.zip", ["/indices/"], 2, "index"),
        ("indices_cfd", "data-5.zip", ["/indices cfds/"], 2, "index"),
        ("us_stocks", "data.zip", ["/nasdaq stocks/", "/nyse stocks/"], 4, "stock"),
    ],
}


def members(zname):
    with zipfile.ZipFile(os.path.join(CACHE, zname)) as z:
        return sorted(m for m in z.namelist() if "__MACOSX" not in m and m.endswith(".txt"))


def read_member(zname, member):
    with zipfile.ZipFile(os.path.join(CACHE, zname)) as z:
        raw = z.read(member)
    df = pd.read_csv(io.BytesIO(raw), header=0, names=COLS, dtype={"ticker": str, "per": str, "date": str, "time": str})
    ts = pd.to_datetime(df["date"] + df["time"].str.zfill(6), format="%Y%m%d%H%M%S")
    out = pd.DataFrame({"ts": ts, "open": df["open"].astype(float), "high": df["high"].astype(float),
                        "low": df["low"].astype(float), "close": df["close"].astype(float),
                        "volume": df["vol"].astype(float)})
    out = out.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    return out, str(df["ticker"].iloc[0]), raw


def tick_from_raw(raw: bytes):
    """Tick = 10**-d, d = largest number of decimals (trailing zeros stripped) in any O/H/L/C field of
    the file (clipped to 1..8).  Derived from the file's own price grid; no data is altered."""
    px = pd.read_csv(io.BytesIO(raw), header=0, usecols=[4, 5, 6, 7], dtype=str)
    d = 1
    for col in px.columns:
        s = px[col].str.rstrip("0")
        dec = s.str.len() - s.str.find(".") - 1
        dec = dec[s.str.contains(".", regex=False)]
        if len(dec):
            d = max(d, int(dec.max()))
    return 10.0 ** -min(d, 8)


def pick(freq, min_bars=3000):
    """Alphabetical first N members per class with >= min_bars bars (decided before looking at any result)."""
    picks = []
    for label, zname, frags, n, typ in CLASSES[freq]:
        mem = members(zname)
        got = 0
        for frag in frags:
            for m in [x for x in mem if frag in x.lower() or frag in x]:
                if got >= n:
                    break
                df, tkr, raw = read_member(zname, m)
                if len(df) >= min_bars:
                    picks.append(dict(freq=freq, cls=label, zip=zname, member=m, ticker=tkr, type=typ, bars=len(df)))
                    got += 1
            if got >= n:
                break
    return picks


def resample(df, rule):
    """Resample entry bars to a coarser timeframe: open time = start of the period."""
    if rule == "W":
        key = df["ts"].dt.to_period("W").dt.start_time
    else:
        key = df["ts"].dt.floor(rule)
    g = df.groupby(key, sort=True)
    out = pd.DataFrame({"ts": g["ts"].first().index.values,
                        "open": g["open"].first().values, "high": g["high"].max().values,
                        "low": g["low"].min().values, "close": g["close"].last().values})
    return out.reset_index(drop=True)


def to_ns(ts):
    return ts.values.astype("datetime64[ns]").astype(np.int64)


def build_case(p, cap=None):
    """Entry bars, signal-timeframe bars (daily from hourly, hourly from 5m), weekly bars, tick."""
    df, tkr, raw = read_member(p["zip"], p["member"])
    if cap:
        df = df.iloc[:cap].reset_index(drop=True)
    tick = tick_from_raw(raw)
    htf = resample(df, "D" if p["freq"] == "hourly" else "h")
    wk = resample(df, "W")
    return dict(df=df, htf=htf, weekly=wk, tick=tick, ticker=tkr, type=p["type"])


def fast_series(case, fastsim, replica_mod=None, **kw):
    """fastsim.Series from a case; profile resolved with the replica's own auto-detect table."""
    from sim.replica import Config as RC, SymInfo, resolve_profile
    sym = SymInfo(ticker=case["ticker"], type=case["type"], mintick=case["tick"])
    prof = fastsim.profile_mults(resolve_profile(RC(), sym))
    df, h, w = case["df"], case["htf"], case["weekly"]
    return fastsim.Series(to_ns(df.ts), df.open, df.high, df.low, df.close, df.volume,
                          (to_ns(h.ts), h.open, h.high, h.low, h.close), case["tick"], prof,
                          htf2=(to_ns(w.ts), w.open, w.high, w.low, w.close), **kw)
