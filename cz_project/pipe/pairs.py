"""The nine timeframe pairs (PREREG 5 + 16.1).  Entry and signal bars both derive from the pair's source
archive (entry bars are native when entry tf == archive tf)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import resample as rs
from .data import STEM_NS


@dataclass(frozen=True)
class Pair:
    name: str
    track: str     # D, H, M
    signal: str
    entry: str
    stems: tuple


PAIRS = {p.name: p for p in [
    Pair("1W-1D", "D", "1W", "1D", ("data-3", "data-6")),
    Pair("1D-1H", "H", "1D", "1H", ("data-4", "h_us_txt")),
    Pair("4H-1H", "H", "4H", "1H", ("data-4", "h_us_txt")),
    Pair("1D-4H", "H", "1D", "4H", ("data-4", "h_us_txt")),
    Pair("1D-15m", "M", "1D", "15m", ("data-5", "data")),
    Pair("4H-15m", "M", "4H", "15m", ("data-5", "data")),
    Pair("1H-15m", "M", "1H", "15m", ("data-5", "data")),
    Pair("1H-5m", "M", "1H", "5m", ("data-5", "data")),
    Pair("15m-5m", "M", "15m", "5m", ("data-5", "data")),
]}
ALL_PAIRS = list(PAIRS)


def pairs_for_stem(stem: str):
    return [p for p in PAIRS.values() if stem in p.stems]


def build_pair(arrs, stem: str, region: str, asset_class: str, pair: Pair):
    """arrs = (ts, o, h, l, c, v) of the (possibly truncated) source series.  Returns (entry, signal) Bars."""
    ts, o, h, l, c, v = arrs
    src = STEM_NS[stem]
    sess = rs.is_session(region, asset_class)
    cry = rs.is_crypto(asset_class)
    entry = rs.resample(ts, o, h, l, c, v, src, pair.entry, sess, cry)
    signal = rs.resample(ts, o, h, l, c, v, src, pair.signal, sess, cry)
    return entry, signal


def signal_ns(pair: Pair) -> int:
    return rs.TF_NS[pair.signal]
