# -*- coding: utf-8 -*-
"""Round seven (memory): the bounded chart cache and the blocked window reductions change no result. Hand-made charts and fixture indicators only."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_videoset_d import pine_ta as T  # noqa: E402
from test_p3_exact_round2 import fixture_unit, hand_chart  # noqa: E402


def test_event_entries_are_evicted_least_recently_used_first_and_other_entries_stay():
    c = E.ChartCache(event_cap=3000)
    a = np.zeros(1000, bool)
    c[("k", "atr", 14)] = np.zeros(10)
    for i in range(4):
        c[("k", "ev", i)] = (a, a, a)                       # 3000 bytes each: the cap holds one
    assert ("k", "atr", 14) in c and len(c) == 2 and ("k", "ev", 3) in c and ("k", "ev", 0) not in c and c.evictions == 3 and c.event_bytes == 3000
    c2 = E.ChartCache(event_cap=6000)
    c2[("k", "ev", 0)] = (a, a, a)
    c2[("k", "xo", 1)] = (a, a)
    _ = c2[("k", "ev", 0)]                                  # touched: now the newest
    c2[("k", "ev", 2)] = (a, a, a)
    assert ("k", "ev", 0) in c2 and ("k", "xo", 1) not in c2


def test_unit_events_are_the_same_with_a_tiny_cache_an_unbounded_one_and_none():
    ch = hand_chart("EURUSD", "H1", 1500, 7)
    units = [fixture_unit("EURUSD", "H1", every=e, start=40) for e in (30, 40, 30, 55, 40, 30)]      # equal specs come back after others
    ref = [E.unit_events(u, ch) for u in units]
    for cache in (E.ChartCache(event_cap=1), E.ChartCache(), {}):
        for u, r in zip(units, ref):
            got = E.unit_events(u, ch, cache=cache)
            for k in ("lo", "sh", "xl", "xs", "atr"):
                assert np.array_equal(np.asarray(got[k]), np.asarray(r[k]), equal_nan=True), k
            assert got["warmup"] == r["warmup"]
    tiny = E.ChartCache(event_cap=1)
    for u in units:
        E.unit_events(u, ch, cache=tiny)
    assert tiny.evictions > 0


def test_blocked_window_reductions_equal_the_one_matrix_formulas_bit_for_bit(monkeypatch):
    r = np.random.default_rng(3)
    x = 100 + np.cumsum(r.normal(0, 1, 6000))
    x[2500:2503] = np.nan

    def one_matrix(f, x, n, off=0):
        w = T._win(x, n)
        if f == "sma":
            v = w.mean(axis=1)
        elif f == "msum":
            v = w.sum(axis=1)
        elif f == "wma":
            v = (w @ np.arange(1, n + 1, dtype=np.float64)) / (n * (n + 1) / 2.0)
        elif f == "stdev":
            d = w - w.mean(axis=1, keepdims=True)
            v = np.sqrt((d * d).sum(axis=1) / n)
        else:
            k = np.arange(n, dtype=np.float64)
            sx, sxx = k.sum(), (k * k).sum()
            sy, sxy = w.sum(axis=1), w @ k
            slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
            v = (sy - slope * sx) / n + slope * (n - 1 - off)
        return T._lead(x, n, v)
    monkeypatch.setattr(T, "_BLOCK_ELEMS", 1 << 12)
    for n in (2, 5, 14, 100, 500):
        for f in ("sma", "msum", "wma", "stdev", "linreg"):
            got = getattr(T, f)(x, n)
            assert np.array_equal(got, one_matrix(f, x, n), equal_nan=True), (f, n)


def test_streamed_trade_file_and_chunked_parts_are_byte_for_byte_the_old_ones(tmp_path):
    import gzip as gz
    import pandas as pd
    from research.p3_exact import run_level as RL
    r = np.random.default_rng(5)

    def frame(uid, n):
        return pd.DataFrame({"unit_id": uid, "t_signal": np.arange(n) * 900 + 1_600_000_000, "t_entry": np.arange(n) * 900 + 1_600_000_900, "t_exit": np.arange(n) * 900 + 1_600_002_000, "side": r.choice([-1, 1], n),
                             "fill": 1.0 + r.random(n), "exit_price": 1.0 + r.random(n), "stop_distance": r.random(n) / 100, "r_before_commission": r.normal(0, 1, n), "r_after_commission": r.normal(0, 1, n),
                             "exit_reason": r.choice(["stop", "target", "opposite_signal_at_close"], n), "zone": r.choice([1, 2, 3], n), "next_open_worse_r": np.where(r.random(n) < 0.3, np.nan, r.normal(0, 1, n))})
    groups = [(0, ("AAA", "M15", ""), []), (1, ("BBB", "M15", ""), []), (2, ("CCC", "M15", ""), [])]
    per_group = {0: [frame("u1", 50), frame("u2", 7)], 1: [], 2: [frame("u3", 123)]}
    parts = tmp_path / "parts"
    parts.mkdir()
    for gi, key, _ in groups:
        tc = RL.TradeChunks()
        for f in per_group[gi]:
            tc.add(f)
        fr = [f for f in per_group[gi] if len(f)]
        old_text = RL._csv_text(pd.concat(fr, ignore_index=True), "%.9g") if fr else ""
        assert tc.gz_bytes() == RL._gz_bytes(old_text)                                  # the group's part file: same bytes as the concatenated frame gave
        (parts / ("%s.trades.csv.gz" % RL.group_stem(gi, key))).write_bytes(tc.gz_bytes())
    allf = [f for g in per_group.values() for f in g]
    sha_old = RL.write_trade_file([f.astype(str) if False else f for f in allf], tmp_path / "old.csv.gz", "FOOT")
    sha_new = RL.stream_trade_file(parts, groups, tmp_path / "new.csv.gz", "FOOT")
    assert (tmp_path / "old.csv.gz").read_bytes() == (tmp_path / "new.csv.gz").read_bytes() and sha_old == sha_new
    # no trades at all: the same file as before
    empty = tmp_path / "e"
    empty.mkdir()
    for gi, key, _ in groups:
        (empty / ("%s.trades.csv.gz" % RL.group_stem(gi, key))).write_bytes(RL.TradeChunks().gz_bytes())
    RL.stream_trade_file(empty, groups, tmp_path / "e.csv.gz", "FOOT")
    RL.write_trade_file([], tmp_path / "e2.csv.gz", "FOOT")
    assert (tmp_path / "e.csv.gz").read_bytes() == (tmp_path / "e2.csv.gz").read_bytes()
