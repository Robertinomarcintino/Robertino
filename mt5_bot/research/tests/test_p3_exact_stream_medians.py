# -*- coding: utf-8 -*-
"""The exact median of the streaming statistics equals pandas' median for every group: even and odd sizes, ties, a group of one, negative values, values at the edge of a bin, several selection rounds
(forced by a tiny memory budget and tiny histograms), and the spill files give the values back as written."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact_audit import stream_stats as SS  # noqa: E402


def chunks_of(vals, gids, size):
    def fn():
        for a in range(0, len(vals), size):
            yield vals[a:a + size], gids[a:a + size]
    return fn


def reference(vals, gids, G):
    s = pd.Series(vals).groupby(gids).median()
    out = np.full(G, np.nan)
    out[s.index.to_numpy()] = s.to_numpy()
    return out


def check(vals, gids, G, size=37, **kw):
    got = SS.exact_group_medians(chunks_of(vals, gids, size), G, **kw)
    ref = reference(vals, gids, G)
    assert np.array_equal(np.isnan(got), np.isnan(ref))
    m = ~np.isnan(ref)
    assert np.array_equal(got[m], ref[m]), (got[m], ref[m])


def test_keys_are_order_preserving_and_invertible():
    v = np.array([-np.inf, -1e300, -2.5, -1.0, -1e-300, -0.0, 0.0, 5e-324, 1e-300, 1.0, np.nextafter(1.0, 2), 2.5, 1e300, np.inf])
    k = SS.sortable_keys(v)
    assert (np.diff(k.astype(object)) >= 0).all() and len(set(k.tolist())) == len(v) - 1        # -0.0 and 0.0 are the same key
    for x, kk in zip(v, k):
        assert SS.key_to_float(int(kk)) == x


def test_medians_random_groups_even_odd_ties_negative():
    rng = np.random.default_rng(1)
    sizes = [1, 2, 3, 4, 5, 6, 7, 10, 11, 50, 51, 400, 401, 0, 1]             # a group of one, empty group, even and odd sizes
    gids = np.repeat(np.arange(len(sizes)), sizes)
    vals = np.concatenate([rng.normal(-0.3 * (i % 3), 1.5, n) for i, n in enumerate(sizes)])
    vals[::3] = np.round(vals[::3], 1)                                          # many ties
    p = rng.permutation(len(vals))
    vals, gids = vals[p], gids[p]
    for budget, cells in ((12_000_000, 6_000_000), (60, 400), (7, 100), (1, 64)):
        check(vals, gids, len(sizes) + 1, budget=budget, hist_cells=cells)


def test_all_equal_values_and_two_values():
    vals = np.array([-1.02] * 311 + [3.0] * 2 + [0.0, 0.0, 0.0, 0.0])
    gids = np.array([0] * 311 + [1] * 2 + [2] * 4)
    check(vals, gids, 3, budget=5, hist_cells=64)


def test_median_at_a_bin_edge():
    # values placed exactly on the edges of the histogram bins of the first rounds (powers of two and their neighbours), with the middle ranks at the edge
    base = np.array([2.0 ** e for e in range(-8, 9)])
    vals = np.concatenate([base, np.nextafter(base, 0), np.nextafter(base, 1e9), -base, -np.nextafter(base, 0)])
    rng = np.random.default_rng(5)
    for take in range(1, len(vals) + 1, 7):
        v = rng.permutation(vals)[:take]
        g = np.zeros(len(v), dtype=np.int32)
        for budget, cells in ((3, 16), (1, 4), (20, 64)):
            check(v, g, 1, size=5, budget=budget, hist_cells=cells)
    v = np.array([1.0, 1.0, np.nextafter(1.0, 2), np.nextafter(1.0, 2)])        # the two middle values sit on both sides of an edge between two keys
    check(v, np.zeros(4, dtype=np.int32), 1, budget=1, hist_cells=4)


def test_spill_roundtrip_and_ignored_ids(tmp_path):
    d = SS.make_spill_dir(str(tmp_path))
    sp = SS.Spill(d, "x")
    v = np.array([1.5, -2.0, 7.0, 0.25, 9.0])
    g = np.array([0, 1, -1, 1, 5])
    sp.append(v[:3], g[:3])
    sp.append(v[3:], g[3:])
    got = list(sp.chunks(2))
    assert np.array_equal(np.concatenate([a for a, _ in got]), v) and np.array_equal(np.concatenate([b for _, b in got]), g)
    out = SS.exact_group_medians(lambda: sp.chunks(2), 3)                        # id -1 and id 5 are outside the groups
    assert out[0] == 1.5 and out[1] == (-2.0 + 0.25) / 2 and np.isnan(out[2])
    sp.remove()
    SS.remove_spill_dir(d)
    assert not Path(d).exists()
