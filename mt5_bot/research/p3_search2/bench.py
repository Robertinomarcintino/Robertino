# -*- coding: utf-8 -*-
"""Random benchmarks for M1 and M2: for each trade a list of candidate R values (M1: the same entry in either
direction; M2: every entry day of the same month with the same direction and holding length). One candidate per trade is
drawn at random in each set; the set's mean R and the t of the sums per key (weekend / month) are recorded."""
from __future__ import annotations

import numpy as np


def random_sets(cand, counts, key, n_sets: int, seed, chunk_cells: int = 3_000_000):
    """cand: flat candidate R (all finite); counts: candidates per trade (>= 1); key: group id per trade (any ints).
    Returns (means, ts) arrays of length n_sets. Deterministic for ``seed`` (int or sequence)."""
    counts = np.asarray(counts, np.int64)
    m = len(counts)
    if m == 0:
        return np.full(n_sets, np.nan), np.full(n_sets, np.nan)
    key = np.asarray(key)
    order = np.argsort(key, kind="stable")
    offs_all = np.concatenate(([0], np.cumsum(counts)[:-1]))
    counts_o, offs_o, key_o = counts[order], offs_all[order], key[order]
    starts = np.concatenate(([0], np.nonzero(np.diff(key_o) != 0)[0] + 1))
    G = len(starts)
    rng = np.random.default_rng(seed)
    cand = np.asarray(cand, np.float64)
    means = np.empty(n_sets)
    ts = np.full(n_sets, np.nan)
    c = max(1, min(n_sets, chunk_cells // max(m, 1)))
    done = 0
    while done < n_sets:
        b = min(c, n_sets - done)
        u = rng.random((b, m))
        idx = offs_o[None, :] + np.minimum((u * counts_o[None, :]).astype(np.int64), counts_o[None, :] - 1)
        R = cand[idx]
        means[done:done + b] = R.mean(axis=1)
        if G >= 10:
            S = np.add.reduceat(R, starts, axis=1)
            sd = S.std(axis=1, ddof=1)
            with np.errstate(all="ignore"):
                t = S.mean(axis=1) / (sd / np.sqrt(G))
            ts[done:done + b] = np.where(sd > 1e-12, t, np.nan)
        done += b
    return means, ts
